"""Cross-runner acceptance tests, using structured provider returns without credentials."""

import json
import shlex
import shutil
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from math_scout import cli, runs
from math_scout.payloads import FINAL_SECTIONS
from math_scout.providers import ConfigurationError
from math_scout.referee_core import ROOT
from math_scout.referee_core import review_artifacts as reader
from math_scout.reviewer import Issue, Review, Synthesis, load_prompts, run_dry_run, run_pipeline
from scout_fixture import Stub, contents


def test_candidate_reader_is_bundled(tmp_path):
    paper = tmp_path / "paper.tex"
    paper.write_text(r"\begin{lemma}\label{key}A.\end{lemma}" "\n" r"By \ref{key}, B.")
    run = tmp_path / "snapshot"
    subprocess.run(
        [sys.executable, ROOT / "scripts/prepare_manuscript.py", paper, "--output", run],
        check=True,
    )
    result = subprocess.check_output(
        [sys.executable, ROOT / "scripts/proof_uses.py", run, "--label", "key"]
    )
    assert json.loads(result)["passages"][0]["anchors"][0]["quote"] == r"\ref{key}"
    module = subprocess.check_output(
        [sys.executable, "-m", "math_scout.referee_core.proof_uses", run, "--label", "key"],
        cwd=tmp_path,
    )
    assert module == result


def test_standalone_and_cli_interchange(paper, tmp_path, monkeypatch):
    skill = tmp_path / "copied-skill"
    shutil.copytree(ROOT, skill)
    native = tmp_path / "native"
    subprocess.run(
        [
            sys.executable,
            skill / "scripts/prepare_manuscript.py",
            str(paper),
            "--split-level",
            "subsection",
            "--output",
            native,
        ],
        check=True,
    )
    lead = tmp_path / "prior.md"
    lead.write_text("The domain of n is missing.\n")
    provider = Stub(fail_lane="Adversarial")
    monkeypatch.setattr(cli.ProviderRegistry, "from_models", lambda models: provider)
    monkeypatch.setattr(cli, "check_access", lambda *args: None)
    assert cli.main([str(paper), "--yes", "--split", "subsection", "--prior-leads", str(lead)]) == 1
    output = runs.selected_run(tmp_path / "review")
    m, findings, rec, report = reader.read_review(output)
    assert m == reader.read_snapshot(native)
    for name in ["full-source.tex", "context.json", *[u["file"] for u in m["units"]]]:
        assert (native / name).read_bytes() == (output / name).read_bytes()
    for call in provider.calls:
        assert call.blocks[1].text == (skill / "references/review-protocol.md").read_text()
    sent = {call.blocks[2].text for call in provider.calls}
    assert sent == {
        p.read_text()
        for p in [*skill.glob("references/reviewers/*.md"), skill / "references/final-referee.md"]
    }
    assert {"conditional", "dismissed"} == {e["disposition"] for e in rec["entries"]}
    assert any(row["status"] == "not_reviewed" for row in findings["coverage"])
    assert any(row["blind"] is False and row["notes"] for row in findings["coverage"])
    assert any(not reader.read_json(path)["issues"] for path in (output / "passes").glob("*.json"))
    assert "model_assignment" not in findings and findings["executor"] == "math-scout"
    assert "**Model ID:** stub-final" in report
    assert rec["model_assignment"]["actual_model"] == "stub-final"
    assert lead.read_text() in (output / "prior-leads.md").read_text()
    subprocess.run([sys.executable, skill / "scripts/review_artifacts.py", output], check=True)
    # Read the review against an independently created native snapshot.
    for name in ("findings.json", "reconciliation.json", "report.md", "prior-leads.md"):
        shutil.copyfile(output / name, native / name)
    for name in ("passes", "receipts", "attempts"):
        shutil.copytree(output / name, native / name)
    assert reader.read_review(native) == reader.read_review(output)


@pytest.mark.parametrize("metadata", [{}, {"model": ""}, {"model": "GPT-6 (exact ID unavailable)"}])
def test_unconfirmed_provider_model_does_not_promote_request_or_generated_byline(paper, metadata):
    class Unconfirmed(Stub):
        def generate(self, req):
            result = super().generate(req)
            if req.output_schema is Synthesis:
                report = result.parsed.report.replace(
                    "# Summary", "# Summary\n\n**Model ID:** GPT-6 (exact ID unavailable)"
                )
                parsed = result.parsed.model_copy(update={"report": report})
                result = replace(result, parsed=parsed, text=parsed.model_dump_json())
            return replace(result, response_metadata=metadata)

    result = run_pipeline(Unconfirmed(), paper, assume_yes=True)
    assert result.report_path and not result.failures
    _, findings, rec, report = reader.read_review(result.output_dir)
    for record in [*findings["coverage"], rec]:
        assert record["model_assignment"]["requested_model"]
        assert record["model_assignment"]["actual_model"] is None
    assert "**Model ID:** unknown" in report
    assert "GPT-6" not in report


def test_interruption_failed_synthesis_and_retry(paper):
    provider = Stub(interrupt_at=2)
    with pytest.raises(KeyboardInterrupt):
        run_pipeline(provider, paper, assume_yes=True)
    base = paper.parent / "review"
    root = runs.selected_run(base)
    assert len(list((root / "passes").iterdir())) == 1
    provider = Stub(bad_synthesis=True)
    failed = run_pipeline(provider, paper, assume_yes=True)
    assert failed.failures and not (failed.output_dir / "report.md").exists()
    assert failed.output_dir != root
    assert len(provider.calls) == 8
    assert runs.verify(base)["status"] == "incomplete"
    receipts = contents(failed.output_dir / "attempts")
    assert (
        json.loads((root / "response_metadata.jsonl").read_text().splitlines()[1])["error_type"]
        == "KeyboardInterrupt"
    )
    retry = Stub()
    before = contents(base)
    run_dry_run(retry, paper)
    assert contents(base) == before
    assert [r.output_schema for r in retry.counts] == [Synthesis]
    completed = run_pipeline(retry, paper, assume_yes=True)
    assert completed.report_path
    assert [r.output_schema for r in retry.calls] == [Synthesis]
    assert retry.counts == retry.calls * 2
    assert contents(failed.output_dir / "attempts") == receipts
    assert reader.read_review(completed.output_dir)[2]["entries"]


def test_changed_source_contract_and_settings(paper):
    root = run_pipeline(Stub(), paper, assume_yes=True).output_dir
    old = contents(root)
    application = paper.with_name("claim.tex")
    application.write_text(application.read_text() + "The additional case is immediate.\n")
    stub = Stub()
    run_dry_run(stub, paper)
    assert contents(root) == old
    assert len(stub.counts) == 6
    stub.counts.clear()
    result = run_pipeline(stub, paper, assume_yes=True)
    assert result.output_dir.parent == root.parent
    assert len(stub.calls) == 6
    assert stub.counts == stub.calls[-3:]
    _, findings, _, _ = reader.read_review(result.output_dir)
    assert sum(row["status"] == "reused" for row in findings["coverage"]) == 3
    for p in (result.output_dir / "passes").glob("*.json"):
        raw = reader.read_json(p)
        assert (result.output_dir / raw["receipt"]).exists()
    assert contents(root).items() >= old.items()
    prompts = load_prompts()
    reviewers = dict(prompts.reviewers)
    r = reviewers["FormalVerifier"]
    reviewers[r.name] = replace(r, prompt_text=r.prompt_text + "\nCheck indexing.\n")
    changed = replace(prompts, reviewers=reviewers)
    stub = Stub()
    run_dry_run(stub, paper, prompts=changed)
    projected = list(stub.counts)
    stub.counts.clear()
    revised = run_pipeline(stub, paper, assume_yes=True, prompts=changed)
    assert revised.output_dir != result.output_dir
    # Unchanged section findings let both whole-paper passes carry forward after the dry run.
    assert len(projected) == len(stub.calls) + 2
    assert stub.counts == stub.calls[-1:]
    assert not any(call.blocks[2].text.startswith(("# Notation", "# Claim")) for call in stub.calls)
    assert any(call.blocks[2].text.endswith("Check indexing.\n") for call in stub.calls)
    stub = Stub()
    run_pipeline(stub, paper, assume_yes=True, effort="medium")
    assert len(stub.calls) == 9


def test_partial_and_truncation_preserve_native_returns(paper):
    stub = Stub()
    stub.truncate_once = stub.partial = True
    result = run_pipeline(stub, paper, assume_yes=True)
    assert result.report_path and result.failures
    rows = reader.read_review(result.output_dir)[1]["coverage"]
    assert rows[0]["model_assignment"]["actual_reasoning"] == "medium"
    assert "retry" in rows[0]["model_assignment"]["fallback_reason"]
    assert any(row["status"] == "partial" for row in rows)
    receipts = [reader.read_json(p) for p in (result.output_dir / "attempts").iterdir()]
    assert any(r["truncated"] and r["text"] == '{"issues":[' for r in receipts)


def test_legacy_guidance_before_credentials(paper, monkeypatch, capsys):
    root = paper.parent / "old run"
    root.mkdir()
    (root / "final_report.md").write_text("historical")
    before = contents(root)

    def unexpected(*args):
        pytest.fail("Legacy detection must precede credential access")

    monkeypatch.setattr(cli.ProviderRegistry, "from_models", unexpected)
    assert cli.main([str(paper), "--output", str(root), "--dry-run"]) == cli.EXIT_CONFIG
    command = shlex.split(capsys.readouterr().err.splitlines()[-1])
    assert command == ["math-scout", str(paper), "--dry-run", "--output", str(root) + "-new"]

    from math_scout.workflow import legacy_guard

    with pytest.raises(ConfigurationError) as error:
        legacy_guard(paper, root, [str(paper), "--output", str(root), "--preset", "sol-luna"])
    args = cli.build_parser().parse_args(shlex.split(str(error.value).splitlines()[-1])[1:])
    assert (
        args.preset == "sol-luna" and Path(args.output) != root and not Path(args.output).exists()
    )
    assert contents(root) == before


@pytest.mark.parametrize("mode", ["input", "root", "pass", "receipt"])
def test_symlink_confinement_in_both_plans(paper, tmp_path, mode):
    outside = tmp_path.parent / (tmp_path.name + "-private")
    outside.mkdir()
    secret = outside / "private.tex"
    secret.write_text("private")
    root = tmp_path / "review"
    if mode == "input":
        paper.with_name("setup.tex").unlink()
        paper.with_name("setup.tex").symlink_to(secret)
    elif mode == "root":
        root.symlink_to(outside, target_is_directory=True)
    else:
        run = run_pipeline(Stub(), paper, assume_yes=True).output_dir
        leaf = next((run / ("passes" if mode == "pass" else "attempts")).glob("*.json"))
        leaf.unlink()
        leaf.symlink_to(secret)
    for runner, kwargs in [(run_pipeline, {"assume_yes": True}), (run_dry_run, {})]:
        stub = Stub()
        with pytest.raises(ConfigurationError):
            runner(stub, paper, root, **kwargs)
        assert not stub.calls and not stub.counts
    assert contents(outside).keys() == {Path("private.tex")} and secret.read_text() == "private"


def test_dry_run_and_decline_create_nothing(paper, monkeypatch):
    stub = Stub()
    run_dry_run(stub, paper)
    assert len(stub.counts) == 9
    assert not (paper.parent / "review").exists()
    monkeypatch.setattr("math_scout.workflow._confirm", lambda _: False)
    assert run_pipeline(stub, paper).aborted
    assert not stub.calls and not (paper.parent / "review").exists()


@pytest.mark.parametrize("defect", ["unit", "coverage", "reference", "disposition", "attribution"])
def test_invalid_public_evidence_is_rejected(paper, defect):
    result = run_pipeline(Stub(), paper, assume_yes=True)
    root = result.output_dir
    manifest, findings, rec, report = reader.read_review(root)
    if defect == "unit":
        (root / manifest["units"][0]["file"]).write_text("different text")
    elif defect == "attribution":
        (root / "report.md").write_text(report.replace("**Model ID:** stub-final", ""))
    elif defect == "coverage":
        findings["coverage"].pop()
        (root / "findings.json").write_text(json.dumps(findings))
    else:
        if defect == "reference":
            rec["entries"][0]["final_concern_id"] = "missing"
        else:
            rec["entries"].clear()
        (root / "reconciliation.json").write_text(json.dumps(rec))
    with pytest.raises(ValueError):
        reader.read_review(root)


def test_corrupt_pass_is_archived_and_retried(paper):
    root = run_pipeline(Stub(), paper, assume_yes=True).output_dir
    path = next((root / "passes").glob("correctness-*.json"))
    path.write_text("incomplete JSON")
    before = contents(root)
    stub = Stub()
    run_dry_run(stub, paper)
    assert contents(root) == before
    assert len(stub.counts) == 4
    recovered = run_pipeline(stub, paper, assume_yes=True)
    assert recovered.report_path and recovered.output_dir != root
    assert len(stub.calls) == 2
    assert contents(root) == before and path.read_text() == "incomplete JSON"


def test_transient_failure_and_retry_synthesis(paper, monkeypatch):
    from math_scout.providers import ProviderRateLimitError

    class Transient(Stub):
        def generate(self, req):
            if not self.calls:
                self.calls.append(req)
                raise ProviderRateLimitError("try again")
            if req.output_schema is Synthesis and req.effort == "high":
                self.truncate_once = True
            return super().generate(req)

    monkeypatch.setattr("math_scout.reviewer.time.sleep", lambda _: None)
    result = run_pipeline(Transient(), paper, assume_yes=True)
    assert result.report_path
    records = [
        json.loads(line)
        for line in (result.output_dir / "response_metadata.jsonl").read_text().splitlines()
    ]
    assert records[0]["error_type"] == "ProviderRateLimitError"
    assert records[-2]["truncated"] and records[-1]["effort"] == "medium"
    assert (
        reader.read_review(result.output_dir)[2]["model_assignment"]["actual_reasoning"] == "medium"
    )


def test_fatal_provider_error_preserves_coverage(paper):
    from math_scout.providers import ProviderAuthenticationError

    class Denied(Stub):
        def generate(self, req):
            self.calls.append(req)
            raise ProviderAuthenticationError("unavailable")

    provider = Denied()
    result = run_pipeline(provider, paper, assume_yes=True)
    assert result.fatal_error and len(provider.calls) == 1
    rows = reader.read_json(result.output_dir / "findings.json")["coverage"]
    assert len(rows) == 8
    assert all(r["status"] == "not_reviewed" and not r["context"] for r in rows)


def test_empty_manuscript_refused_before_generation(paper):
    paper.write_text("\\begin{document}  \\end{document}")
    provider = Stub()
    with pytest.raises(ConfigurationError, match="No reviewable"):
        run_pipeline(provider, paper, assume_yes=True)
    assert not provider.calls and not (paper.parent / "review").exists()


def test_linked_parent_directory_is_accepted(paper, tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    link = tmp_path / "link"
    link.symlink_to(real, target_is_directory=True)
    result = run_pipeline(Stub(), paper, link / "review", assume_yes=True)
    assert result.report_path and result.output_dir.parent == real / "review" / "revisions"
    reader.read_review(link / result.output_dir.relative_to(real))
    assert runs.verify(link / "review")["status"] == "complete"


def test_recoverable_issue_defects_keep_the_pass(paper):
    class Sloppy(Stub):
        def generate(self, req):
            result = super().generate(req)
            if req.output_schema is Review and req.blocks[2].text.startswith("# Correctness"):
                issues = [issue.model_copy() for issue in result.parsed.issues]
                if issues:
                    base = issues[0]
                    issues = [
                        base.model_copy(update={"unit_id": "mis-copied", "quote": ""}),
                        base.model_copy(update={"title": "Out of range", "confidence": 1.5}),
                    ]
                parsed = result.parsed.model_copy(update={"issues": issues})
                result = replace(result, parsed=parsed, text=parsed.model_dump_json())
            return result

    result = run_pipeline(Sloppy(), paper, assume_yes=True)
    assert result.report_path
    _, findings, _, _ = reader.read_review(result.output_dir)
    kept = [i for i in findings["issues"] if i["lane"] == "correctness"]
    assert len(kept) == 1 and kept[0]["quote"] == "" and kept[0]["id"].endswith("-F001")
    row = next(r for r in findings["coverage"] if r["pass_id"] == kept[0]["reviewer"])
    assert row["status"] == "partial"
    assert any("Withheld" in note and "-F002" in note for note in row["notes"])
    assert any("unit_id" in note for note in row["notes"])


def test_partial_return_without_limitations_is_kept(paper):
    class Terse(Stub):
        def generate(self, req):
            result = super().generate(req)
            if req.output_schema is Review and req.blocks[2].text.startswith("# Exposition"):
                parsed = result.parsed.model_copy(
                    update={"status": "partial", "unchecked_scopes": []}
                )
                result = replace(result, parsed=parsed, text=parsed.model_dump_json())
            return result

    rows = reader.read_review(run_pipeline(Terse(), paper, assume_yes=True).output_dir)[1]
    exposition = [r for r in rows["coverage"] if r["lanes"] == ["exposition"]]
    assert exposition and all(r["status"] == "partial" and r["notes"] for r in exposition)


def test_dot_output_with_legacy_files(paper, monkeypatch, capsys):
    monkeypatch.chdir(paper.parent)
    (paper.parent / "final_report.md").write_text("historical")
    assert cli.main([str(paper), "--output", ".", "--yes", "--dry-run"]) == cli.EXIT_CONFIG
    command = shlex.split(capsys.readouterr().err.splitlines()[-1])
    assert "--dry-run" in command
    assert command[-1] == str(paper.parent.parent / (paper.parent.name + "-new"))


def test_revision_comparison_uses_latest_snapshot(paper):
    run_pipeline(Stub(), paper, assume_yes=True)
    claim = paper.with_name("claim.tex")
    claim.write_text(claim.read_text() + "Second revision.\n")
    second = run_pipeline(Stub(), paper, assume_yes=True).output_dir
    claim.write_text(claim.read_text() + "Third revision.\n")
    third = run_pipeline(Stub(), paper, assume_yes=True).output_dir
    assert second != third
    previous = reader.read_json(second / "manifest.json")["source_sha256"]
    comparison = reader.read_json(third / "manifest.json")["comparison"]
    assert comparison["previous_source_sha256"] == previous


def test_local_spans_start_at_the_unit(paper):
    stub = Stub()
    run_dry_run(stub, paper)
    for req in stub.counts:
        if req.output_schema is not Review:
            continue
        payload = json.loads(req.blocks[-2].text)
        unit = payload["units"][0]
        spans = payload["source_map"]
        if len(payload["units"]) > 1:
            assert spans[0]["expanded_start"] == 0 and spans[0]["path"] == "paper.tex"
            continue
        assert spans[0]["expanded_start"] == unit["expanded_start"]
        assert spans[-1]["expanded_end"] == unit["expanded_end"]
        first = next(s for s in spans if s["path"])
        assert unit["location"]["line"] == first["source_line"]


def test_saved_artifacts_follow_umask(paper):
    import os

    old = os.umask(0o022)
    try:
        root = run_pipeline(Stub(), paper, assume_yes=True).output_dir
    finally:
        os.umask(old)
    for name in ("findings.json", "report.md", "reconciliation.json"):
        assert (root / name).stat().st_mode & 0o777 == 0o644


def test_reader_accepts_reused_historical_pass(paper):
    root = run_pipeline(Stub(), paper, assume_yes=True).output_dir
    findings = reader.read_json(root / "findings.json")
    # Keep a version 1 inventory. Historical observations lacked sealed coverage.
    findings["schema_version"] = 1
    findings["coverage"] = [
        reader.read_json(root / "passes" / (row["pass_id"] + ".json"))["coverage"]
        for row in findings["coverage"]
    ]
    row = findings["coverage"][0]
    path = root / "passes" / (row["pass_id"] + ".json")
    raw = reader.read_json(path)
    # First check an unmodified Math Scout pass (retaining embedded coverage and snapshot).
    findings["coverage"][0] = dict(
        row, status="reused", notes=[*row["notes"], "Reused verbatim from Scout."]
    )
    (root / "findings.json").write_text(json.dumps(findings, ensure_ascii=False, sort_keys=True))
    rec = reader.read_json(root / "reconciliation.json")
    rec["schema_version"] = 1
    rec["findings_sha256"] = reader.prep.digest(
        json.dumps(findings, ensure_ascii=False, sort_keys=True)
    )
    (root / "reconciliation.json").write_text(json.dumps(rec))
    reader.read_review(root)

    # Also check a minimal historical pass without additive schema-1 fields.
    historical = {"pass_id": raw["pass_id"], "issues": raw["issues"], "checks": raw["checks"]}
    path.write_text(json.dumps(historical))
    reused = {k: v for k, v in row.items() if k not in {"blind", "context", "model_assignment"}}
    findings["coverage"][0] = dict(reused, status="reused", notes=["Copied from an older run."])
    (root / "findings.json").write_text(json.dumps(findings, ensure_ascii=False, sort_keys=True))
    rec["findings_sha256"] = reader.prep.digest(
        json.dumps(findings, ensure_ascii=False, sort_keys=True)
    )
    (root / "reconciliation.json").write_text(json.dumps(rec))
    reader.read_review(root)


@pytest.mark.parametrize("newline", ["\n", "\r", "\r\n"])
def test_single_file_spans_report_unit_lines(tmp_path, newline):
    paper = tmp_path / "single.tex"
    paper.write_text(
        "\\begin{document}\nIntro.\n\n\\section{First}\nText.\n\n\\section{Second}\nMore.\n"
        "\\end{document}\n",
        newline=newline,
    )
    stub = Stub()
    run_dry_run(stub, paper)
    lines = {}
    for req in stub.counts:
        payload = json.loads(req.blocks[-2].text)
        if req.output_schema is Review and len(payload["units"]) == 1:
            unit, span = payload["units"][0], payload["source_map"][0]
            assert span["expanded_start"] == unit["expanded_start"]
            assert span["source_start"] == unit["expanded_start"]
            lines[unit["title"]] = span["source_line"]
    assert lines == {"Front matter": 1, "First": 4, "Second": 7}


def test_whole_paper_preamble_findings_and_disabled_reasoning(tmp_path):
    paper = tmp_path / "titled.tex"
    paper.write_text(
        "\\documentclass{article}\n"
        "\\title{All Integers Converge}\n"
        "\\newcommand{\\bad}{x}\n"
        "\\begin{document}\n"
        "\\section{Setup}\nLet $n > 0$.\n"
        "\\section{Proof}\nSuppose $n > 0$.\n"
        "\\end{document}\n"
    )

    class PreambleStub(Stub):
        def generate(self, req):
            result = super().generate(req)
            if req.output_schema is Review and req.blocks[2].text.startswith("# Claim"):
                issues = [
                    Issue(
                        unit_id=None,
                        title="Title omits positivity restriction",
                        severity="major",
                        type="overclaiming",
                        location="titled.tex:2",
                        quote="\\title{All Integers Converge}",
                        analysis="The title claims all integers while Setup restricts to n > 0.",
                        suggested_fix="Restrict the title to positive integers.",
                        confidence=0.9,
                    ),
                    Issue(
                        unit_id="preamble",
                        title="Secondary preamble promise",
                        severity="minor",
                        type="overclaiming",
                        location="titled.tex:3",
                        quote="\\newcommand{\\bad}{x}",
                        analysis="Macro note in preamble.",
                        suggested_fix="Document macro domain.",
                        confidence=0.7,
                    ),
                ]
                body = issues[0].model_copy(
                    update={"unit_id": "", "location": "Proof", "quote": "Suppose $n > 0$."}
                )
                by_line = issues[0].model_copy(
                    update={"unit_id": None, "location": "titled.tex:6", "quote": ""}
                )
                issues.extend([body, by_line])
                parsed = result.parsed.model_copy(update={"issues": issues})
                return replace(result, parsed=parsed, text=parsed.model_dump_json())
            return result

    result = run_pipeline(PreambleStub(), paper, assume_yes=True)
    assert result.report_path and not result.failures
    manifest, findings, _, _ = reader.read_review(result.output_dir)
    claim_issues = [i for i in findings["issues"] if i["lane"] == "claims"]
    units = {u["title"]: u["id"] for u in manifest["units"]}
    assert [i["unit_id"] for i in claim_issues] == [None, None, units["Proof"], units["Setup"]]
    for row in findings["coverage"]:
        expected = "disabled" if row["lanes"] == ["exposition"] else "high"
        assert row["model_assignment"]["requested_reasoning"] == expected


def test_report_with_fenced_code_comments_and_trailing_heading_spaces(paper):
    examples = (
        "\n\n**Model ID:** guessed\n\n"
        "```python\n# Check n = 0 boundary\n**Model ID:** quoted\n```\n\n"
        "- ```tex\n  # Sample comment\n  ```\n\n"
        "```x``` denotes the variable.\n"
    )

    class FencedReport(Stub):
        def generate(self, req):
            result = super().generate(req)
            if req.output_schema is Synthesis:
                sections = []
                for title in FINAL_SECTIONS:
                    extra = examples if title == "Summary" else ""
                    sections.append(f"# {title}   \n\nChecked.{extra}")
                parsed = result.parsed.model_copy(update={"report": "\n\n".join(sections)})
                return replace(result, parsed=parsed, text=parsed.model_dump_json())
            return result

    result = run_pipeline(FencedReport(), paper, assume_yes=True)
    assert result.report_path and not result.failures
    _, _, _, report = reader.read_review(result.output_dir)
    assert examples.split("guessed\n\n")[1] in report
    assert "guessed" not in report and report.count("**Model ID:** stub-final") == 1


def test_unreferenced_checkpoint_is_absent_from_every_review_request(paper):
    history = paper.parent / ".mathbox-timeline"
    history.mkdir()
    marker = "private checkpoint marker"
    (history / "s1234567890abcdef-1.json").write_text(json.dumps({"request": marker}))
    stub = Stub()
    result = run_pipeline(stub, paper, assume_yes=True)
    assert result.report_path
    assert {request.output_schema for request in stub.calls} == {Review, Synthesis}
    for request in stub.calls + stub.counts:
        assert all(marker not in block.text for block in request.blocks)
    assert marker not in (result.output_dir / "full-source.tex").read_text()


@pytest.mark.parametrize("source", ["include", "leads", "alias", "outbound", "output"])
def test_timeline_is_rejected_before_provider_access(paper, source):
    history = paper.parent / ".mathbox-timeline"
    history.mkdir()
    checkpoint = history / "s1234567890abcdef-1.json"
    checkpoint.write_text(json.dumps({"request": "private checkpoint marker"}))
    options = {}
    if source == "include":
        claim = paper.with_name("claim.tex")
        claim.write_text(claim.read_text() + "\\input{.mathbox-timeline/" + checkpoint.name + "}\n")
    elif source == "output":
        options["output_dir"] = history / "review"
    else:
        leads = checkpoint
        if source == "alias":
            leads = paper.with_name("leads.md")
            leads.symlink_to(checkpoint)
        if source == "outbound":
            leads = history / "leads.md"
            leads.symlink_to(paper)
        options["prior_leads"] = leads
    stub = Stub()
    with pytest.raises(ConfigurationError, match="timeline"):
        run_dry_run(stub, paper, **options)
    with pytest.raises(ConfigurationError, match="timeline"):
        run_pipeline(stub, paper, assume_yes=True, **options)
    assert not stub.counts and not stub.calls
    assert not (paper.parent / "review").exists()
    assert not (history / "review").exists()


def test_empty_and_non_regular_cli_paths_rejected(paper, tmp_path):
    import os

    assert cli.main([str(paper), "--output", "", "--dry-run"]) == cli.EXIT_CONFIG
    with pytest.raises(ConfigurationError, match="must not be empty"):
        run_dry_run(Stub(), paper, prior_leads="")
    with pytest.raises(ConfigurationError, match="Unexpected file type"):
        run_dry_run(Stub(), paper, prior_leads=tmp_path)
    if hasattr(os, "mkfifo"):
        fifo = tmp_path / "leads.fifo"
        os.mkfifo(fifo)
        with pytest.raises(ConfigurationError, match="Unexpected file type"):
            run_dry_run(Stub(), paper, prior_leads=fifo)


def review_with_changed_evidence(paper, change):
    class ChangedEvidence(Stub):
        def generate(self, req):
            result = super().generate(req)
            if req.output_schema is Review and result.parsed.issues:
                issue = result.parsed.issues[0].model_copy(update=change)
                parsed = result.parsed.model_copy(update={"issues": [issue]})
                return replace(result, parsed=parsed, text=parsed.model_dump_json())
            return result

    return run_pipeline(ChangedEvidence(), paper, assume_yes=True)


def test_unavailable_second_locator_needs_manual_review_in_both_inventories(paper):
    location = "claim.tex:2 and missing.tex:100"
    result = review_with_changed_evidence(paper, {"location": location})
    _, findings, rec, _ = reader.read_review(result.output_dir)
    assert findings["issues"][0]["location"] == location
    assert findings["unresolved_quotes"] == [findings["issues"][0]["id"]]
    assert rec["unresolved_quotes"] == ["C1"]
    assert runs.verify(result.output_dir)["unresolved_concerns"] == ["C1"]


@pytest.mark.parametrize(
    "change",
    [
        {"location": "setup.tex:2"},
        {"location": "claim.tex:300"},
        {"location": "claim.tex:2 and claim.tex:300"},
        {"location": "claim.tex:2, setup.tex:2"},
        {"quote": "This quotation is absent."},
    ],
)
def test_conflicting_local_evidence_is_withheld_before_assembly(paper, change):
    result = review_with_changed_evidence(paper, change)
    assert result.report_path and len(result.failures) == 1
    _, findings, _, report = reader.read_review(result.output_dir)
    assert "Incomplete coverage" in report and not findings["issues"]
    rows = [r for r in findings["coverage"] if r["status"] == "partial"]
    assert len(rows) == 1 and rows[0]["lanes"] == ["correctness"]
    raw = reader.read_json(result.output_dir / "passes" / (rows[0]["pass_id"] + ".json"))
    original = reader.read_json(result.output_dir / raw["receipt"])["parsed"]["issues"][0]
    assert change.items() <= original.items()
