"""Immutable publication, interruption, damage, coverage and migration across both producers."""

import json
import shutil
import subprocess
import sys
from dataclasses import replace

import pytest

from math_scout import cli, reviewer, runs, workflow
from math_scout.payloads import FINAL_SECTIONS
from math_scout.referee_core import ROOT
from math_scout.referee_core import review_artifacts as reader
from math_scout.reviewer import Review, Synthesis, run_dry_run, run_pipeline
from scout_fixture import Stub, contents


def test_refresh_is_staged_and_only_published_after_success(paper):
    base = paper.parent / "review"
    first = run_pipeline(Stub(), paper, assume_yes=True)
    pointer = base / "latest.json"
    assert runs.selected_run(base) == first.output_dir
    before, initial = contents(first.output_dir), pointer.read_bytes()
    options = dict(assume_yes=True, refresh_synthesis=True)
    bad = Stub(bad_synthesis=True)
    broken = run_pipeline(bad, paper, **options)
    assert broken.failures and not broken.report_path
    assert [r.output_schema for r in bad.calls] == [Synthesis]
    assert pointer.read_bytes() == initial
    assert runs.verify(broken.output_dir)["status"] == "incomplete"
    assert runs.verify(base)["report"] == str(first.report_path)
    with pytest.raises(KeyboardInterrupt):
        run_pipeline(Stub(interrupt_at=1), paper, **options)
    assert pointer.read_bytes() == initial
    assert contents(first.output_dir) == before
    assert runs.verify(base)["run"] == str(first.output_dir)
    cached = Stub()
    assert run_pipeline(cached, paper, assume_yes=True).report_path == first.report_path
    assert not cached.calls and not cached.counts
    replacement = Stub()
    completed = run_pipeline(replacement, paper, **options)
    assert [r.output_schema for r in replacement.calls] == [Synthesis]
    assert completed.output_dir != first.output_dir
    assert runs.selected_run(base) == completed.output_dir
    assert pointer.read_bytes() != initial
    assert contents(first.output_dir) == before
    assert runs.verify(first.output_dir)["status"] == "complete"
    assert runs.verify(base)["report"] == str(completed.report_path)
    assert run_pipeline(cached, paper, assume_yes=True).report_path == completed.report_path
    assert not cached.calls and not cached.counts


def test_interrupted_publication_preserves_predecessor(paper, monkeypatch):
    base = paper.parent / "review"
    first = run_pipeline(Stub(), paper, assume_yes=True)

    def interrupt(*args):
        raise KeyboardInterrupt

    monkeypatch.setattr(runs, "publish", interrupt)
    with pytest.raises(KeyboardInterrupt):
        run_pipeline(Stub(), paper, assume_yes=True, refresh_synthesis=True)
    assert runs.verify(base)["report"] == str(first.report_path)
    for path in runs.history(base):
        assert runs.verify(path)["status"] == "complete"
    # An interrupted explicit refresh must not replace the same-key publication.
    cached = Stub()
    assert run_pipeline(cached, paper, assume_yes=True).report_path == first.report_path
    assert not cached.calls and not cached.counts


@pytest.mark.parametrize("reason", ["revert", "missing report", "missing metadata"])
def test_review_republishes_verified_older_attempt_offline(paper, reason):
    base = paper.parent / "review"
    claim = paper.with_name("claim.tex")
    original = claim.read_bytes()
    first = run_pipeline(Stub(), paper, assume_yes=True)
    if reason == "revert":
        claim.write_bytes(original + b"Additional case.\n")
    second = run_pipeline(Stub(), paper, assume_yes=True, refresh_synthesis=reason != "revert")
    assert runs.selected_run(base) == second.output_dir != first.output_dir
    if reason == "revert":
        claim.write_bytes(original)
    elif reason == "missing report":
        second.report_path.unlink()
    else:
        (second.output_dir / "scout.json").unlink()

    before = contents(base)
    assert cli.main(["plan", str(paper)]) == cli.EXIT_OK
    cached = Stub()
    assert run_dry_run(cached, paper).report_path == first.report_path
    assert contents(base) == before
    revisions = contents(base / "revisions")
    result = run_pipeline(cached, paper, assume_yes=True)
    assert not cached.calls and not cached.counts
    assert result.report_path == first.report_path
    assert runs.verify(base)["report"] == str(first.report_path)
    assert contents(base / "revisions") == revisions


def test_missing_metadata_reserves_revision_number(paper):
    base = paper.parent / "review"
    first = run_pipeline(Stub(), paper, assume_yes=True)
    (first.output_dir / "scout.json").unlink()
    before = contents(first.output_dir)
    recovered = run_pipeline(Stub(), paper, assume_yes=True)
    assert recovered.output_dir.name.startswith("000002-")
    assert contents(first.output_dir) == before
    assert runs.verify(base)["report"] == str(recovered.report_path)


def test_stale_cached_plan_cannot_undo_a_successful_refresh(paper):
    base = paper.parent / "review"
    first = run_pipeline(Stub(), paper, assume_yes=True)
    plan = workflow.prepare_plan(
        paper,
        None,
        None,
        reviewer.DEFAULT_MAX_TOKENS,
        reviewer.DEFAULT_EFFORT,
        reviewer.SplitLevel.SECTION,
        None,
    )
    assert plan.completed.report_path == first.report_path
    refreshed = run_pipeline(Stub(), paper, assume_yes=True, refresh_synthesis=True)
    with pytest.raises(cli.ConfigurationError, match="Another review"):
        workflow.review(plan, None)
    assert runs.verify(base)["report"] == str(refreshed.report_path)


@pytest.mark.parametrize("damage", ["report", "receipt", "raw", "reconciliation", "prior"])
def test_damage_is_offline_visible_and_invalidates_synthesis_only(paper, damage, capsys):
    leads = paper.with_name("lead.md")
    leads.write_text("Question about the domain.\r\n")
    base = paper.parent / "review"
    first = run_pipeline(Stub(), paper, prior_leads=leads, assume_yes=True)
    root = first.output_dir
    rec = reader.read_json(root / "reconciliation.json")
    receipt = root / rec["receipt"]
    if damage == "report":
        first.report_path.write_text("**Model ID:** Unrelated author\n")
    elif damage == "receipt":
        receipt.unlink()
    elif damage == "raw":
        attempt = reader.read_json(receipt)
        attempt["parsed"]["report"] += "Changed"
        receipt.write_text(json.dumps(attempt))
    elif damage == "reconciliation":
        (root / "reconciliation.json").unlink()
    else:
        (root / "prior-leads.md").write_text("L001: changed.")
    before = contents(base)
    capsys.readouterr()
    assert cli.main(["verify", str(base), "--json"]) == cli.EXIT_CONFIG
    assert json.loads(capsys.readouterr().out)["status"] == "damaged"
    assert contents(base) == before
    retry = Stub()
    run_dry_run(retry, paper, prior_leads=leads)
    assert [r.output_schema for r in retry.counts] == [Synthesis]
    complete = run_pipeline(retry, paper, prior_leads=leads, assume_yes=True)
    assert [r.output_schema for r in retry.calls] == [Synthesis]
    assert retry.counts == retry.calls * 2
    assert runs.verify(base)["report"] == str(complete.report_path)
    assert complete.output_dir != root


def test_unchecked_scopes_override_complete_and_retry(paper, capsys):
    class Gap(Stub):
        def generate(self, req):
            result = super().generate(req)
            if req.output_schema is Review and req.blocks[2].text.startswith("# Exposition"):
                parsed = result.parsed.model_copy(
                    update={
                        "unchecked_scopes": ["Second paragraph unchecked."],
                        "status": "complete",
                    }
                )
                return replace(result, parsed=parsed, text=parsed.model_dump_json())
            return result

    base = paper.parent / "review"
    first = run_pipeline(Gap(), paper, assume_yes=True)
    assert first.report_path and "Incomplete coverage" in first.report_path.read_text()
    assert len(first.failures) == 2 and not (base / "latest.json").exists()
    rows = reader.read_review(first.output_dir)[1]["coverage"]
    for row in rows:
        if row["lanes"] == ["exposition"]:
            assert row["status"] == "partial"
            assert row["unchecked_scopes"] == ["Second paragraph unchecked."]
            raw = reader.read_json(first.output_dir / "passes" / (row["pass_id"] + ".json"))
            receipt = reader.read_json(first.output_dir / raw["receipt"])
            assert receipt["parsed"]["status"] == "complete"
    capsys.readouterr()
    assert cli.main(["verify", str(base), "--json"]) == cli.EXIT_INCOMPLETE
    state = json.loads(capsys.readouterr().out)
    assert state["status"] == "incomplete" and len(state["coverage"]["missing"]) == 2
    retry = Stub()
    result = run_pipeline(retry, paper, assume_yes=True)
    assert not result.failures and result.report_path
    assert len(retry.calls) == 3
    assert all(r.blocks[2].text.startswith("# Exposition") for r in retry.calls[:2])
    assert runs.verify(base)["status"] == "complete"


def test_conditional_dependency_is_visible_and_blocks_cross_source_reuse(paper):
    class Conditional(Stub):
        def generate(self, req):
            result = super().generate(req)
            if req.output_schema is Review and req.blocks[2].text.startswith("# Exposition"):
                parsed = result.parsed.model_copy(
                    update={"conditional_dependencies": ["Assumed cited theorem as stated."]}
                )
                return replace(result, parsed=parsed, text=parsed.model_dump_json())
            return result

    first = run_pipeline(Conditional(), paper, assume_yes=True)
    summary = runs.verify(first.output_dir)["coverage"]
    assert summary["complete"] and len(summary["conditional"]) == 2
    repeat = Stub()
    assert run_pipeline(repeat, paper, assume_yes=True).report_path == first.report_path
    assert not repeat.calls and not repeat.counts
    claim = paper.with_name("claim.tex")
    claim.write_text(claim.read_text() + "\nMore evidence.\n")
    result = run_pipeline(repeat, paper, assume_yes=True)
    assert result.report_path
    assert sum(r.blocks[2].text.startswith("# Exposition") for r in repeat.calls) == 2


def test_damage_to_provider_return_is_local_to_its_pass(paper):
    root = run_pipeline(Stub(), paper, assume_yes=True).output_dir
    raw = reader.read_json(next((root / "passes").glob("adversarial-*.json")))
    attempt = root / raw["receipt"]
    data = reader.read_json(attempt)
    data["input_blocks"][0]["role"] = "user"
    attempt.write_text(json.dumps(data))
    assert cli.main(["verify", str(root)]) == cli.EXIT_CONFIG
    retry = Stub()
    result = run_pipeline(retry, paper, assume_yes=True)
    assert result.report_path
    assert [r.output_schema for r in retry.calls] == [Review, Synthesis]
    assert retry.calls[0].blocks[2].text.startswith("# Adversarial")


def test_out_of_scope_final_pointer_refused(paper, tmp_path):
    run_pipeline(Stub(), paper, assume_yes=True)
    base = tmp_path / "review"
    pointer = base / "latest.json"
    pointer.write_text(json.dumps({"run": "revisions/../../private", "run_key": "unknown"}))
    assert cli.main(["verify", str(base)]) == cli.EXIT_CONFIG


def test_historical_flat_scout_and_revision_remain_readable_without_reuse(paper, tmp_path):
    root = run_pipeline(Stub(), paper, assume_yes=True).output_dir
    legacy = tmp_path / "historical"
    shutil.copytree(root, legacy, ignore=shutil.ignore_patterns("receipts"))
    findings = reader.read_json(legacy / "findings.json")
    rec = reader.read_json(legacy / "reconciliation.json")
    for item in (findings, rec):
        item["schema_version"] = 1
        item.pop("snapshot_sha256")
        item.pop("unresolved_quotes")
    findings["coverage"] = [
        reader.read_json(legacy / "passes" / (r["pass_id"] + ".json"))["coverage"]
        for r in findings["coverage"]
    ]
    rec["findings_sha256"] = reader.fingerprint(findings)
    (legacy / "findings.json").write_text(json.dumps(findings))
    (legacy / "reconciliation.json").write_text(json.dumps(rec))
    (legacy / "scout.json").write_text(json.dumps({"run_key": "a" * 64}))
    old_revision = legacy / "revisions" / ("b" * 64)
    shutil.copytree(root, old_revision)
    (old_revision / "scout.json").write_text(json.dumps({"run_key": "b" * 64}))
    # Keep both the old hash naming convention and old metadata with no v2 receipts.
    for path in (old_revision / "receipts").glob("*.json"):
        path.unlink()
    for name in ("findings.json", "reconciliation.json"):
        shutil.copyfile(legacy / name, old_revision / name)
    assert runs.verify(legacy)["coverage"]["historical"]
    assert cli.main(["verify", str(old_revision)]) == cli.EXIT_INCOMPLETE
    before = contents(legacy)
    retry = Stub()
    result = run_pipeline(retry, paper, legacy, assume_yes=True)
    assert len(retry.calls) == 9
    assert result.output_dir.parent == legacy / "revisions"
    assert before.items() <= contents(legacy).items()
    assert runs.verify(legacy)["status"] == "complete"


def native(script, *args):
    subprocess.run([sys.executable, "-B", script, *args], check=True)


def test_native_cli_scout_and_native_reuse_roundtrip(tmp_path):
    paper = tmp_path / "paper.tex"
    paper.write_text(r"\begin{document}\section{Statement}Let $n>0$.\end{document}")
    skill = tmp_path / "copied"
    shutil.copytree(ROOT, skill)
    prepare = skill / "scripts/prepare_manuscript.py"
    assemble = skill / "scripts/assemble_review.py"
    verify = skill / "scripts/review_artifacts.py"
    original = tmp_path / "native"
    native(prepare, paper, "--output", original)
    unit = reader.read_snapshot(original)["units"][0]["id"]
    (original / "passes").mkdir()
    assignment = dict.fromkeys(
        (
            "assignment_source",
            "requested_model",
            "requested_reasoning",
            "actual_model",
            "actual_reasoning",
            "fallback_reason",
        )
    )
    for lane in sorted(reader.LANES):
        raw = {
            "pass_id": lane,
            "model_assignment": assignment,
            "checks": ["Read the domain statement."],
            "issues": [],
            "unchecked_scopes": [],
            "conditional_dependencies": [],
            "coverage": {
                "lanes": [lane],
                "scope": "Statement",
                "unit_ids": [unit],
                "context": ["full-source.tex"],
                "executor": "author",
                "method": "self-review",
                "blind": True,
                "status": "complete",
                "notes": [],
            },
        }
        (original / "passes" / f"{lane}.json").write_text(json.dumps(raw))

    def finalize(run):
        rec = {
            "executor": "author",
            "method": "self-review",
            "model_assignment": assignment,
            "entries": [],
            "concerns": [],
        }
        (run / "synthesis.json").write_text(json.dumps(rec))
        report = "\n\n".join(f"# {title}\n\nChecked." for title in FINAL_SECTIONS)
        (run / "report-draft.md").write_text(
            report.replace("# Summary", "# Summary\n\n**Model ID:** unknown")
        )
        native(assemble, run, "--finalize")
        native(verify, run, "--require-complete")
        assert cli.main(["verify", str(run)]) == cli.EXIT_OK

    native(assemble, original)
    finalize(original)
    # Native checks have no matching Scout request. They remain readable as evidence.
    stub = Stub()
    scout = run_pipeline(stub, paper, original, assume_yes=True).output_dir
    assert len(stub.calls) == 6
    native(verify, scout, "--require-complete")
    copied = tmp_path / "native-reuse"
    native(prepare, paper, "--output", copied)
    options = []
    for path in sorted((scout / "passes").glob("*.json")):
        options.extend(["--reuse", scout, path.stem, "Same text and inspection scope."])
    native(assemble, copied, *options)
    finalize(copied)
    assert all(row["status"] == "reused" for row in reader.read_review(copied)[1]["coverage"])
    again = Stub()
    refreshed = run_pipeline(again, paper, copied, assume_yes=True)
    assert [req.output_schema for req in again.calls] == [Synthesis]
    native(verify, refreshed.output_dir, "--require-complete")


@pytest.mark.parametrize("prior", [False, True])
def test_review_recovers_unpublished_revision_offline(paper, monkeypatch, prior):
    base = paper.parent / "review"
    pointer = base / "latest.json"
    if prior:
        first = run_pipeline(Stub(), paper, assume_yes=True)
        claim = paper.with_name("claim.tex")
        claim.write_text(claim.read_text() + "Additional case.\n")

    def interrupt(*args):
        raise KeyboardInterrupt

    with monkeypatch.context() as patch:
        patch.setattr(runs, "publish", interrupt)
        with pytest.raises(KeyboardInterrupt):
            run_pipeline(Stub(), paper, assume_yes=True)
    newer = runs.history(base)[0]
    assert runs.verify(newer)["status"] == "complete"
    if prior:
        assert runs.selected_run(base) == first.output_dir
    else:
        assert not pointer.exists()

    def offline(*args):
        pytest.fail("A valid staged completion must publish without provider access")

    monkeypatch.setattr(cli.ProviderRegistry, "from_models", offline)
    before = contents(base)
    assert cli.main(["plan", str(paper)]) == 0
    assert cli.main(["estimate", str(paper), "--remote"]) == 0
    assert before == contents(base)
    if prior:
        assert cli.main(["review", str(paper)]) == 0
    else:
        retry = Stub()
        result = run_pipeline(retry, paper, assume_yes=True)
        assert not retry.calls and not retry.counts and result.output_dir == newer
    assert pointer.exists() and runs.selected_run(base) == newer
    assert runs.verify(base)["report"] == str(newer / "report.md")


def test_interruption_between_report_and_completion_marker(paper, monkeypatch):
    from math_scout.referee_core import assemble_review

    save = assemble_review.save

    def stop_before_marker(path, value):
        if path.name == "reconciliation.json":
            raise KeyboardInterrupt
        save(path, value)

    base = paper.parent / "review"
    with monkeypatch.context() as patch:
        patch.setattr(assemble_review, "save", stop_before_marker)
        with pytest.raises(KeyboardInterrupt):
            run_pipeline(Stub(), paper, assume_yes=True)
    attempt = runs.history(base)[0]
    assert (attempt / "report.md").exists()
    assert not (attempt / "reconciliation.json").exists()
    assert not (base / "latest.json").exists()
    status = runs.verify(attempt)
    assert status["status"] == "incomplete" and status["report"] is None
    assert cli.main(["verify", str(attempt)]) == cli.EXIT_INCOMPLETE
    shared = subprocess.run(
        [sys.executable, ROOT / "scripts/review_artifacts.py", attempt, "--require-complete"],
        check=False,
    )
    assert shared.returncode == cli.EXIT_INCOMPLETE
    retry = Stub()
    completed = run_pipeline(retry, paper, assume_yes=True)
    assert [r.output_schema for r in retry.calls] == [Synthesis]
    assert completed.output_dir == runs.selected_run(base)
    (completed.output_dir / "reconciliation.json").unlink()
    assert cli.main(["verify", str(base)]) == cli.EXIT_CONFIG


def test_unrelated_publication_never_overwritten(paper):
    base = paper.parent / "review"
    base.mkdir()
    (base / "latest.json").write_text('{"important":"unrelated work"}')
    before = contents(base)
    stub = Stub()
    with pytest.raises(cli.ConfigurationError, match="Unrecognized publication"):
        run_pipeline(stub, paper, assume_yes=True)
    assert contents(base) == before and not stub.calls and not stub.counts


def test_output_cannot_nest_new_work_inside_an_immutable_attempt(paper):
    run = run_pipeline(Stub(), paper, assume_yes=True).output_dir
    before = contents(run)
    stub = Stub()
    with pytest.raises(cli.ConfigurationError, match="immutable"):
        run_pipeline(stub, paper, run, assume_yes=True, refresh_synthesis=True)
    assert contents(run) == before and not stub.calls and not stub.counts
