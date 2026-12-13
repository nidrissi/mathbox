"""Public command contracts against real Scout request building and offline providers."""

import json
import socket
from dataclasses import replace
from pathlib import Path

import pytest

from math_scout import cli, runs, workflow
from math_scout.providers import AnthropicProvider, OpenAIProvider, ProviderRequestError
from math_scout.referee_core import review_artifacts as reader
from math_scout.reviewer import Synthesis, load_prompts, run_dry_run, run_pipeline
from scout_fixture import Stub, contents

FAST = "openai:gpt-6-luna"
STRONG = "anthropic:claude-opus-5-5"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("No network, credential lookup or undisclosed provider call is allowed")

    for key in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(cli.ProviderRegistry, "from_models", forbidden)


def json_command(capsys, argv, code=0):
    capsys.readouterr()
    assert cli.main([*argv, "--json"]) == code
    return json.loads(capsys.readouterr().out)


@pytest.mark.parametrize("flag", ["--strong-model", "--fast-model", "--final-model"])
@pytest.mark.parametrize("value", ["", "  \t "])
def test_explicit_blank_models_cannot_redirect_private_inputs(paper, capsys, flag, value):
    lead = paper.with_name("lead.txt")
    lead.write_text("A private conjecture")
    options = [str(paper), "--yes", flag, value, "--prior-leads", str(lead)]
    for command in (["review"], ["estimate", "--remote", "--preset", "astra-sol-luna"]):
        assert cli.main([*command, *options]) == cli.EXIT_CONFIG
        message = capsys.readouterr().out
        assert "PROVIDER:MODEL" in message and "private conjecture" not in message
    assert not (paper.parent / "review").exists()


def test_plan_and_legacy_dry_run_are_identical_and_offline(paper, capsys):
    leads = paper.with_name("prior.md")
    leads.write_text("A private conjecture")
    args = [str(paper), "--fast-model", FAST, "--split", "subsection", "--prior-leads", str(leads)]
    plan = json_command(capsys, ["plan", *args])
    for command in ([], ["review"]):
        assert json_command(capsys, [*command, *args, "--dry-run", "--yes"]) == plan
    assert plan["sources"] == ["claim.tex", "paper.tex", "setup.tex"]
    assert plan["skipped_units"][0]["title"] == "Setup"
    assert plan["summary"] == {"definite": 9, "conditional": 0, "reused": 0}
    assert [row["lane"] for row in plan["calls"] if row["projection"]] == [
        "notation",
        "claims",
        "final-referee",
    ]
    assert plan["prior_leads"] == str(leads)
    assert "prior leads" in plan["recipients"][STRONG]["evidence"]
    assert "prior leads" not in plan["recipients"][FAST]["evidence"]
    assert "model assignments and digests" in plan["recipients"][STRONG]["evidence"]
    assert "model assignments and digests" not in plan["recipients"][FAST]["evidence"]
    assert "private conjecture" not in json.dumps(plan)
    assert not (paper.parent / "review").exists()


@pytest.mark.parametrize("command", [["estimate", "--remote"], ["review"]])
def test_confirmation_before_credentials_and_writes(paper, command, capsys, monkeypatch):
    def decline(yes):
        prompt = capsys.readouterr().out
        assert not yes and FAST in prompt and STRONG in prompt
        assert "claim.tex" in prompt and "full source" in prompt
        assert "any source file" in prompt
        return False

    monkeypatch.setattr(cli, "_confirm", decline)
    assert cli.main([*command, str(paper), "--fast-model", FAST]) == 0
    assert not (paper.parent / "review").exists()


def test_estimate_requires_remote_and_confirmation(paper, monkeypatch):
    with pytest.raises(SystemExit) as error:
        cli.main(["estimate", str(paper), "--yes"])
    assert error.value.code == 2
    monkeypatch.setattr("sys.stdin.isatty", lambda: False)
    assert cli.main(["estimate", str(paper), "--remote"]) == cli.EXIT_CONFIG
    assert not (paper.parent / "review").exists()


class Probed(Stub):
    def __init__(self):
        super().__init__()
        self.probes = []

    def preflight(self, model):
        self.probes.append((model, len(self.calls)))


def test_completed_run_is_offline_even_for_estimate(paper, capsys):
    completed = run_pipeline(Stub(), paper, assume_yes=True, prompts=load_prompts(fast_model=FAST))
    base = paper.parent / "review"
    before = contents(base)
    args = [str(paper), "--fast-model", FAST]
    for command in ([], ["review"], ["estimate", "--remote"]):
        assert cli.main([*command, *args]) == cli.EXIT_OK
    plan = json_command(capsys, ["plan", *args])
    assert plan["report"] == str(completed.report_path)
    assert plan["summary"] == {"definite": 0, "conditional": 0, "reused": 9}
    assert plan["recipients"] == {}
    status = json_command(capsys, ["verify", str(base)])
    assert status["status"] == "complete" and status["coverage"]["complete"]
    assert contents(base) == before


def test_mixed_resume_only_preflights_required_model(paper, monkeypatch, capsys):
    first = run_pipeline(
        Stub(bad_synthesis=True), paper, assume_yes=True, prompts=load_prompts(fast_model=FAST)
    )
    assert first.failures
    args = [str(paper), "--fast-model", FAST, "--yes"]
    stub = Probed()
    monkeypatch.setattr(cli.ProviderRegistry, "from_models", lambda models: stub)
    assert cli.main(["estimate", "--remote", *args]) == 0
    assert len(stub.counts) == 1 and not stub.calls
    assert "Measured" in capsys.readouterr().out
    assert cli.main(["review", *args]) == 0
    assert stub.probes == [("claude-opus-5-5", 0)] * 2
    assert [r.output_schema for r in stub.calls] == [Synthesis]
    assert stub.counts == stub.calls * 2


@pytest.mark.parametrize("failed,changed", [("Adversarial", False), ("Correctness", True)])
def test_conditional_preflight_waits_for_section_findings(
    paper, monkeypatch, capsys, failed, changed
):
    first = run_pipeline(
        Stub(fail_lane=failed), paper, assume_yes=True, prompts=load_prompts(fast_model=FAST)
    )
    assert first.failures
    args = [str(paper), "--fast-model", FAST, "--yes"]
    plan = json_command(capsys, ["plan", *args])
    assert plan["summary"] == {"definite": 3, "conditional": 2, "reused": 4}
    assert plan["recipients"][FAST]["definite"] == 0
    assert plan["recipients"][FAST]["conditional"] == 1
    assert all(c["reason"] for c in plan["calls"])
    stub = Probed()
    monkeypatch.setattr(cli.ProviderRegistry, "from_models", lambda models: stub)
    assert cli.main(["estimate", "--remote", *args]) == 0
    assert len(stub.counts) == 5 and not stub.calls
    assert "Projected" in capsys.readouterr().out
    stub = Probed()
    assert cli.main(["review", *args]) == 0
    assert stub.probes == [("claude-opus-5-5", 0)] + ([("gpt-6-luna", 2)] if changed else [])
    assert len(stub.calls) == (5 if changed else 3)
    assert stub.counts == stub.calls[2:]
    assert runs.verify(paper.parent / "review")["status"] == "complete"


def test_conditional_preflight_identifies_the_recipient_without_diagnostics(
    paper, monkeypatch, capsys
):
    class Denied(Probed):
        def preflight(self, model):
            super().preflight(model)
            if model == "gpt-6-luna":
                raise cli.ConfigurationError("PRIVATE-ERROR-WITH-CREDENTIAL")

    first = run_pipeline(
        Stub(fail_lane="Correctness"),
        paper,
        prompts=load_prompts(fast_model=FAST),
        assume_yes=True,
    )
    assert first.failures
    stub = Denied()
    monkeypatch.setattr(cli.ProviderRegistry, "from_models", lambda models: stub)
    capsys.readouterr()
    assert cli.main(["review", str(paper), "--fast-model", FAST, "--yes"]) == cli.EXIT_CONFIG
    assert stub.probes == [("claude-opus-5-5", 0), ("gpt-6-luna", 2)]
    assert len(stub.calls) == 2
    output = capsys.readouterr()
    assert f"Access check failed for {FAST}." in output.out
    assert "PRIVATE-ERROR" not in output.out + output.err
    stage = runs.history(paper.parent / "review")[0]
    assert all(b"PRIVATE-ERROR" not in body for body, _ in contents(stage).values())
    rows = reader.read_progress(stage)[1]["coverage"]
    assert next(r for r in rows if r["pass_id"] == "notation")["failure_category"] == (
        "access_check_failed"
    )


def test_projection_has_known_coverage_fields_and_recounts_actual_inputs(paper, monkeypatch):
    stub = Probed()
    monkeypatch.setattr(cli.ProviderRegistry, "from_models", lambda models: stub)
    args = [str(paper), "--yes", "--preset", "astra-sol-luna"]
    assert cli.main(["estimate", *args, "--remote"]) == 0
    estimate = list(stub.counts)
    assert len(estimate) == 9 and not stub.calls and not (paper.parent / "review").exists()
    stub.counts.clear()
    assert cli.main(["review", *args]) == 0
    assert estimate[:6] == stub.calls[:6]
    assert stub.counts == stub.calls[-3:]
    projected = json.loads(estimate[-1].blocks[-2].text)["findings"]
    actual = json.loads(stub.calls[-1].blocks[-2].text)["findings"]
    assert len(projected["coverage"]) == len(actual["coverage"]) == 8
    for future, row in zip(projected["coverage"], actual["coverage"], strict=True):
        assert future["status"] == "pending"
        assert not future["model_assignment"]["actual_model"]
        for key in ("pass_id", "lanes", "scope", "unit_ids", "context", "executor", "method"):
            assert future[key] == row[key]
        for key in ("requested_model", "requested_reasoning"):
            assert future["model_assignment"][key] == row["model_assignment"][key]
    assert not projected["issues"] and actual["issues"]


def test_context_source_findings_and_prior_lead_stay_in_user_messages(paper):
    paper.write_text("% PRIVATE-PREAMBLE\n" + paper.read_text())
    lead = paper.with_name("leads.txt")
    lead.write_text("PRIVATE-PRIOR")
    stub = Stub()
    run_dry_run(stub, paper, prior_leads=lead)
    result = run_pipeline(stub, paper, prior_leads=lead, assume_yes=True)
    context = reader.read_json(result.output_dir / "context.json")
    for req in [*stub.calls, *stub.counts]:
        user = [b for b in req.blocks if b.role == "user"]
        assert json.loads(user[0].text) == {"manuscript_context": context}
        assert user[0].cacheable and "\n" not in user[0].text
        lead_visible = "PRIVATE-PRIOR" in "".join(b.text for b in user)
        assert lead_visible == (req.output_schema is Synthesis)
        native = OpenAIProvider._input(req)
        privileged = json.dumps(
            [AnthropicProvider._system(req), [m for m in native if m["role"] == "developer"]]
        )
        for private in ("PRIVATE-PREAMBLE", "PRIVATE-PRIOR", "By the cited theorem", "claim.tex:2"):
            assert private not in privileged
        for api_user in (
            AnthropicProvider._messages(req),
            [m for m in native if m["role"] == "user"],
        ):
            assert "PRIVATE-PREAMBLE" in json.dumps(api_user)
    for req in stub.calls[:6]:
        assert not json.loads(req.blocks[-2].text)["prior_findings"]
    assert all(json.loads(r.blocks[-2].text)["prior_findings"] for r in stub.calls[6:8])


def test_provider_diagnostics_never_reach_synthesis_or_console(paper, capsys):
    class PrivateFailure(Stub):
        def generate(self, req):
            if req.blocks[2].text.startswith("# Exposition"):
                raise ProviderRequestError(
                    "PRIVATE-EXCEPTION",
                    raw_text="PRIVATE-RAW-RESPONSE",
                    response_metadata={"detail": "PRIVATE-LOCAL-METADATA"},
                )
            return super().generate(req)

    stub = PrivateFailure()
    result = run_pipeline(stub, paper, prompts=load_prompts(fast_model=FAST), assume_yes=True)
    assert result.failures and result.report_path
    assert stub.calls[-1].model.provider == "anthropic"
    payload = "".join(b.text for b in stub.calls[-1].blocks)
    assert "ProviderRequestError" in payload and "exposition" in payload
    assert "PRIVATE-" not in payload and "PRIVATE-" not in capsys.readouterr().out
    files = [body for body, _ in contents(result.output_dir).values()]
    assert not any(b"PRIVATE-EXCEPTION" in b for b in files)
    assert any(b"PRIVATE-RAW-RESPONSE" in b for b in files)
    assert any(b"PRIVATE-LOCAL-METADATA" in b for b in files)


def test_role_only_change_invalidates_revision_and_exact_pass(paper, monkeypatch, capsys):
    result = run_pipeline(Stub(), paper, assume_yes=True)
    original = workflow.request_for

    def change_role(*args):
        req = original(*args)
        if args[0].lane != "correctness":
            return req
        return replace(req, blocks=(replace(req.blocks[0], role="user"), *req.blocks[1:]))

    monkeypatch.setattr(workflow, "request_for", change_role)
    plan = json_command(capsys, ["plan", str(paper)])
    assert plan["run_key"] != reader.read_json(result.output_dir / "scout.json")["run_key"]
    assert plan["summary"]["definite"] == 3
    assert {c["lane"] for c in plan["calls"] if c["decision"] == "definite"} == {
        "correctness",
        "final-referee",
    }


def test_changed_lead_or_final_model_invalidates_only_synthesis(paper, capsys):
    lead = paper.with_name("lead.md")
    lead.write_text("A lead")
    first = run_pipeline(Stub(), paper, prior_leads=lead, assume_yes=True)
    lead.write_text("A changed lead")
    for options in (["--prior-leads", str(lead)], ["--final-model", "openai:gpt-6-astra"]):
        plan = json_command(capsys, ["plan", str(paper), *options])
        assert Path(plan["run"]) != first.output_dir
        assert [c["lane"] for c in plan["calls"] if c["decision"] != "reused"] == ["final-referee"]


def test_compact_context_retains_cross_section_statement_and_location(paper, capsys):
    paper.write_text(
        "\\documentclass{article}\n\\title{A note}\n\\begin{document}\n"
        "\\begin{abstract}A note.\\end{abstract}\n"
        "\\input{setup}\n\\input{claim}\n\\end{document}\n"
    )
    paper.with_name("setup.tex").write_text(
        "\\section{Setup}\n\\begin{theorem}\\label{domain}Let $n>0$.\\end{theorem}\n"
    )
    paper.with_name("claim.tex").write_text(
        "\\section{Use}\nBy Theorem~\\ref{domain} the case $n=0$ follows.\n"
    )
    plan = json_command(capsys, ["plan", str(paper)])
    unit = next(row for row in plan["calls"] if row["scope"] == "Use")
    assert "setup.tex" not in unit["direct_source_paths"]
    assert "manuscript context" in unit["evidence"]
    assert plan["context_may_include_all_sources"] and "setup.tex" in plan["sources"]
    stub = Stub()
    run_dry_run(stub, paper)
    downstream = next(r for r in stub.counts if r.blocks[-1].text.startswith(r"\section{Use}"))
    ctx = json.loads(downstream.blocks[3].text)["manuscript_context"]
    assert ctx["title"] == "A note"
    assert ctx["abstracts"][0]["text"] == "A note."
    assert ctx["statements"][0]["label"] == "domain"
    assert ctx["statements"][0]["location"] == {"path": "setup.tex", "line": 2}
    assert "$n>0$" in ctx["statements"][0]["text"]
    assert "$n=0$" in downstream.blocks[-1].text
    assert "$n>0$" not in downstream.blocks[-1].text
    assert all("$n>0$" in req.blocks[-1].text for req in stub.counts[-3:])


@pytest.mark.parametrize("change", ["lead", "final_model", "source", "context"])
def test_duplicate_units_reuse_only_on_the_same_snapshot(paper, capsys, change):
    body = "\\section{Example}\nBody.\n" * 2
    tex = "\\begin{document}\n" + body + "\\end{document}\n"
    paper.write_text(tex)
    lead = paper.with_name("lead.md")
    lead.write_text("A prior question.")
    first = run_pipeline(Stub(), paper, prior_leads=lead, assume_yes=True)
    units = reader.read_snapshot(first.output_dir)["units"]
    assert [u["location"]["line"] for u in units] == [2, 4]
    assert units[0]["identity_sha256"] == units[1]["identity_sha256"]

    args = ["plan", str(paper), "--prior-leads", str(lead)]
    kwargs = {"prior_leads": lead}
    if change == "lead":
        lead.write_text("A revised question.")
    elif change == "final_model":
        final = "openai:gpt-6-astra"
        args.extend(["--final-model", final])
        kwargs["prompts"] = load_prompts(final_model=final)
    elif change == "source":
        # Neither the local text nor its locators change. The source inventory does.
        paper.write_text(tex + "% New source revision.\n")
    else:
        paper.write_text("\\title{Revised context}" + tex)
    changed_snapshot = change in {"source", "context"}
    expected = 9 if changed_snapshot else 1
    plan = json_command(capsys, args)
    assert plan["summary"] == {"definite": expected, "conditional": 0, "reused": 9 - expected}
    stub = Stub()
    run_dry_run(stub, paper, **kwargs)
    assert len(stub.counts) == expected
    result = run_pipeline(stub, paper, assume_yes=True, **kwargs)
    assert result.report_path and not result.failures and len(stub.calls) == expected
    saved, findings, _, _ = reader.read_review(result.output_dir)
    assert [u["id"] for u in saved["units"]] == [u["id"] for u in units]
    assert sum(row["status"] == "reused" for row in findings["coverage"]) == 9 - expected
    if not changed_snapshot:
        assert stub.counts == stub.calls * 2


@pytest.mark.parametrize("heading", [r"\section{}", r"\section*{ }"])
def test_untitled_sections_have_a_stable_display_scope(paper, capsys, heading):
    paper.write_text("\\begin{document}\n" + heading + "\nBody.\n\\end{document}\n")
    plan = json_command(capsys, ["plan", str(paper)])
    stub = Stub()
    first = run_pipeline(stub, paper, assume_yes=True)
    assert first.report_path and not first.failures
    manifest, findings, _, _ = reader.read_review(first.output_dir)
    unit = manifest["units"][0]
    assert not unit["title"].strip()
    assert all(c["scope"] == unit["file"] for c in plan["calls"][:3])
    assert all(r["scope"] == unit["file"] for r in findings["coverage"][:3])
    again = Stub()
    assert run_pipeline(again, paper, assume_yes=True).report_path == first.report_path
    assert not again.calls and not again.counts
