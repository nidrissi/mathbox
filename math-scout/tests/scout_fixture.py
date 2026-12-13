"""Offline provider and file snapshots for CLI and workflow tests."""

import json

from math_scout.payloads import FINAL_SECTIONS
from math_scout.providers import GenerationResult, ProviderRequestError
from math_scout.reviewer import Review, Synthesis


class Stub:
    def __init__(self, *, fail_lane=None, bad_synthesis=False, interrupt_at=None):
        self.calls = []
        self.counts = []
        self.fail_lane = fail_lane
        self.bad_synthesis = bad_synthesis
        self.interrupt_at = interrupt_at
        self.partial = False
        self.truncate_once = False

    def for_model(self, model):
        return self

    def count_tokens(self, request):
        self.counts.append(request)
        return 100

    def retry_effort(self, request):
        return "medium" if request.effort == "high" else None

    def generate(self, req):
        self.calls.append(req)
        if len(self.calls) == self.interrupt_at:
            raise KeyboardInterrupt
        if self.truncate_once:
            self.truncate_once = False
            return GenerationResult(text='{"issues":[', truncated=True, completed=False)
        payload = json.loads(req.blocks[-2].text)
        prompt = req.blocks[2].text
        if req.output_schema is Review:
            if self.fail_lane and self.fail_lane in prompt.splitlines()[0]:
                raise ProviderRequestError("stub failure")
            unit = payload["units"][0]
            issues = []
            if prompt.startswith("# Correctness") and unit["title"] == "Application":
                issues.append(
                    {
                        "unit_id": unit["id"],
                        "title": "Applicability of the cited theorem",
                        "severity": "major",
                        "type": "citation-drift",
                        "location": "claim.tex:2",
                        "quote": "By the cited theorem, the sequence converges.",
                        "analysis": "The hypothesis in the cited source is unavailable.",
                        "suggested_fix": "Check the cited theorem's convergence hypothesis.",
                        "confidence": 0.6,
                    }
                )
            partial = self.partial and prompt.startswith("# Exposition")
            parsed = Review(
                issues=issues,
                checks=["Read the supplied unit and its context."],
                status="partial" if partial else "complete",
                unchecked_scopes=["Last paragraph not reviewed."] if partial else [],
                conditional_dependencies=[],
                self_contained=not issues,
            )
        else:
            assert req.output_schema is Synthesis
            entries = []
            concerns = []
            for idx, issue in enumerate(payload["findings"]["issues"], 1):
                cid = f"C{idx}"
                entries.append(
                    dict(
                        finding_id=issue["id"],
                        disposition="conditional",
                        reason=issue["analysis"],
                        checked_locations=["claim.tex:2"],
                        specialist_artifacts=[],
                        final_concern_id=cid,
                    )
                )
                concerns.append(
                    dict(
                        id=cid,
                        title=issue["title"],
                        lane=issue["lane"],
                        severity="major",
                        confidence=0.6,
                        evidence_status="conditional",
                        location=issue["location"],
                        quote=issue["quote"],
                        analysis=issue["analysis"],
                        suggested_fix=issue["suggested_fix"],
                        finding_ids=[issue["id"]],
                        provenance={
                            "executor": "stub-final",
                            "method": "reread",
                            "checked_artifacts": ["full-source.tex"],
                        },
                    )
                )
            for lead in payload["prior_leads"]:
                entries.append(
                    dict(
                        finding_id=lead,
                        disposition="dismissed",
                        reason="Setup fixes the positive domain.",
                        checked_locations=["setup.tex:3"],
                        specialist_artifacts=[],
                        final_concern_id=None,
                    )
                )
            parsed = Synthesis(
                entries=[] if self.bad_synthesis else entries,
                concerns=concerns,
                report="\n\n".join("# " + title + "\n\nChecked." for title in FINAL_SECTIONS),
            )
        return GenerationResult(
            parsed=parsed,
            text=parsed.model_dump_json(),
            response_metadata={
                "model": "stub-final" if req.output_schema is Synthesis else "stub-lane",
                "reasoning": {"effort": req.effort},
            },
        )


def contents(path):
    return {
        p.relative_to(path): (p.read_bytes(), p.stat().st_mtime_ns)
        for p in path.rglob("*")
        if p.is_file()
    }
