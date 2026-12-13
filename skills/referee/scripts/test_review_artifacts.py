import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import prepare_manuscript as prep
import review_artifacts as reader


def blank_assignment(actual_model="model-test"):
    return {
        "assignment_source": None,
        "requested_model": None,
        "requested_reasoning": None,
        "actual_model": actual_model,
        "actual_reasoning": None,
        "fallback_reason": None,
    }


class ReviewArtifactsTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.paper = self.root / "paper.tex"
        self.paper.write_text(
            "\\documentclass{article}\n"
            "\\title{Universal Claim}\n"
            "\\begin{document}\n"
            "\\section{Setup}\nLet $n > 0$.\n"
            "\\section{Main}\nSuppose $n > 0$.\n"
            "\\end{document}\n",
            encoding="utf-8",
        )
        self.run_dir = self.root / "run"
        manifest, tex, context = prep.prepare(self.paper)
        prep.write_snapshot(self.run_dir, manifest, tex, context)
        (self.run_dir / "passes").mkdir()
        self.manifest = manifest

    def write_complete_run(self, *, coordinator=True, preamble_issue=False):
        ids = reader.identities(self.manifest)
        unit_ids = [u["id"] for u in self.manifest["units"]]
        coverage = []
        issues = []
        for lane in sorted(reader.LANES):
            pid = f"{lane}-pass"
            pass_issues = []
            if preamble_issue and lane == "claims":
                issue = {
                    "id": f"{pid}-F001",
                    "lane": "claims",
                    "title": "Title promises more than proved",
                    "severity": "major",
                    "type": "overclaiming",
                    "confidence": 0.9,
                    "location": "paper.tex:2 (\\title)",
                    "quote": "\\title{Universal Claim}",
                    "analysis": "The title is unrestricted while Main assumes n > 0.",
                    "suggested_fix": "Qualify the title to positive integers.",
                    "unit_id": None,
                    "reviewer": pid,
                }
                pass_issues.append(issue)
                issues.append(issue)
            row = {
                "pass_id": pid,
                "lanes": [lane],
                "scope": "whole paper",
                "unit_ids": unit_ids,
                "context": ["context.json", "full-source.tex"],
                "executor": "subagent",
                "method": "delegated pass",
                "blind": True,
                "status": "complete",
                "model_assignment": blank_assignment("lane-model"),
                "notes": [],
            }
            raw = {
                "pass_id": pid,
                "model_assignment": blank_assignment("lane-model"),
                "checks": ["Checked all reviewable units and preamble."],
                "issues": pass_issues,
                "coverage": copy.deepcopy(row),
                "snapshot": ids,
            }
            (self.run_dir / "passes" / f"{pid}.json").write_text(
                json.dumps(raw), encoding="utf-8"
            )
            coverage.append(row)

        findings = {
            **ids,
            "coverage": coverage,
            "issues": issues,
        }
        if coordinator:
            findings["model_assignment"] = blank_assignment("coord-model")
        else:
            findings["executor"] = "math-scout"
            findings["method"] = "deterministic assembly"
        entries = [
            {
                "finding_id": issue["id"],
                "disposition": "retained",
                "reason": "Verified against line 2 and Section 2.",
                "checked_locations": ["paper.tex:2", "paper.tex:5"],
                "specialist_artifacts": [],
                "final_concern_id": "C1",
            }
            for issue in issues
        ]
        concerns = (
            [
                {
                    "id": "C1",
                    "title": issues[0]["title"],
                    "lane": "claims",
                    "severity": "major",
                    "confidence": 0.9,
                    "evidence_status": "gap",
                    "location": issues[0]["location"],
                    "quote": issues[0]["quote"],
                    "analysis": issues[0]["analysis"],
                    "suggested_fix": issues[0]["suggested_fix"],
                    "finding_ids": [issues[0]["id"]],
                    "provenance": {"executor": "coordinator", "method": "self-review"},
                }
            ]
            if issues
            else []
        )
        rec = {
            **ids,
            "executor": "coordinator",
            "method": "self-review",
            "model_assignment": blank_assignment("coord-model"),
            "entries": entries,
            "concerns": concerns,
        }
        self.save_inventory(findings, rec)
        (self.run_dir / "report.md").write_text(
            "# Summary\n\n**Model ID:** coord-model\n\nChecked.\n", encoding="utf-8"
        )
        return findings, rec

    def test_accepts_whole_paper_preamble_finding_and_cli_modes(self):
        self.write_complete_run(preamble_issue=True)
        script = Path(reader.__file__).resolve()
        for extra in (["--snapshot-only"], []):
            completed = subprocess.run(
                [sys.executable, str(script), str(self.run_dir), *extra],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_v1_missing_execution_evidence_remains_unknown_and_read_only(self):
        findings, rec = self.write_complete_run()
        del findings["model_assignment"], rec["model_assignment"]
        row = findings["coverage"][0]
        path = self.run_dir / "passes" / f"{row['pass_id']}.json"
        raw = reader.read_json(path)
        del raw["model_assignment"], raw["coverage"], raw["snapshot"]
        del row["model_assignment"], row["blind"]
        path.write_text(json.dumps(raw), encoding="utf-8")
        self.save_inventory(findings, rec)
        original = path.read_bytes()
        manifest, saved, _, _ = reader.read_review(self.run_dir)
        self.assertNotIn("model_assignment", saved["coverage"][0])
        self.assertIsNone(reader.reusable_pass(self.run_dir, row["pass_id"], manifest))
        result = subprocess.run(
            [sys.executable, reader.__file__, self.run_dir, "--require-complete", "--json"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        summary = json.loads(result.stdout)
        self.assertTrue(summary["historical"])
        self.assertEqual(summary["reusable"], [])
        self.assertFalse(summary["complete"])
        self.assertEqual(path.read_bytes(), original)

    def test_v1_stale_locators_remain_historical_leads(self):
        findings, rec = self.write_complete_run(preamble_issue=True)
        rec["concerns"][0]["location"] = "paper.tex:1 (title page)"
        self.save_inventory(findings, rec)
        result = subprocess.run(
            [sys.executable, reader.__file__, self.run_dir, "--require-complete", "--json"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 1, (result.stderr, result.stdout))
        self.assertTrue(json.loads(result.stdout)["historical"])
        path = self.run_dir / "passes/claims-pass.json"
        raw = reader.read_json(path)
        raw["issues"][0].update(unit_id=self.manifest["units"][0]["id"],
                                location="paper.tex:4", quote="Historical wording.")
        path.write_text(json.dumps(raw), encoding="utf-8")
        findings["issues"] = raw["issues"]
        self.save_inventory(findings, rec)
        self.assertEqual(reader.read_review(self.run_dir)[1], findings)

    def test_rejects_null_unit_id_on_local_lane(self):
        findings, rec = self.write_complete_run()
        pid = "correctness-pass"
        raw = reader.read_json(self.run_dir / "passes" / f"{pid}.json")
        raw["issues"] = [
            {
                "id": f"{pid}-F001",
                "lane": "correctness",
                "title": "Local defect without unit",
                "severity": "major",
                "type": "gap",
                "confidence": 0.8,
                "location": "paper.tex:4",
                "quote": "Let $n > 0$.",
                "analysis": "Missing justification.",
                "suggested_fix": "Add proof.",
                "unit_id": None,
                "reviewer": pid,
            }
        ]
        (self.run_dir / "passes" / f"{pid}.json").write_text(json.dumps(raw), encoding="utf-8")
        findings["issues"] = raw["issues"]
        (self.run_dir / "findings.json").write_text(
            json.dumps(findings, ensure_ascii=False, sort_keys=True), encoding="utf-8"
        )
        with self.assertRaisesRegex(ValueError, "Misattributed finding"):
            reader.read_review(self.run_dir)

    def save_inventory(self, findings, rec):
        encoded = json.dumps(findings, ensure_ascii=False, sort_keys=True)
        (self.run_dir / "findings.json").write_text(encoded, encoding="utf-8")
        rec["findings_sha256"] = prep.digest(encoded)
        (self.run_dir / "reconciliation.json").write_text(json.dumps(rec), encoding="utf-8")

    def test_reused_pass_preserves_historical_coverage_and_checks(self):
        findings, rec = self.write_complete_run(coordinator=False)
        row = next(r for r in findings["coverage"] if r["lanes"] == ["correctness"])
        path = self.run_dir / "passes" / (row["pass_id"] + ".json")
        raw = reader.read_json(path)
        raw["checks"] = [{"location": "paper.tex:5", "analysis": "Checked the domain."}]
        raw["snapshot"]["source_files_sha256"] = "0" * 64
        path.write_text(json.dumps(raw), encoding="utf-8")
        historical = path.read_bytes()
        row.update(status="reused", notes=["Rechecked dependencies of these units."])
        self.save_inventory(findings, rec)
        reader.read_review(self.run_dir)
        self.assertEqual(path.read_bytes(), historical)

        for change in (
            {"unit_ids": row["unit_ids"][:1]},
            {"lanes": ["claims"]},
            {"status": "partial"},
            {"status": "not_reviewed"},
        ):
            with self.subTest(change=change):
                changed = dict(raw, coverage={**raw["coverage"], **change})
                path.write_text(json.dumps(changed), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "Coverage disagrees"):
                    reader.read_review(self.run_dir)

        for invalid in ({}, {"location": "paper.tex:5", "analysis": "   "}):
            with self.subTest(invalid=invalid):
                path.write_text(json.dumps(dict(raw, checks=[invalid])), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "Missing reviewed units/checks"):
                    reader.read_review(self.run_dir)

    def test_whole_paper_reuse_requires_matching_snapshot(self):
        findings, rec = self.write_complete_run()
        row = next(r for r in findings["coverage"] if r["lanes"] == ["notation"])
        row.update(status="reused", notes=["Same source and contract."])
        self.save_inventory(findings, rec)
        path = self.run_dir / "passes" / (row["pass_id"] + ".json")
        raw = reader.read_json(path)
        reader.read_review(self.run_dir)
        for key in ("manuscript_sha256", "source_files_sha256", "contract_sha256"):
            with self.subTest(key=key):
                changed = dict(raw, snapshot={**raw["snapshot"], key: "0" * 64})
                path.write_text(json.dumps(changed), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "different snapshot or review contract"):
                    reader.read_review(self.run_dir)

    def test_coordinator_can_disclose_attribution_but_must_preserve_exposure(self):
        findings, rec = self.write_complete_run()
        row = next(r for r in findings["coverage"] if r["lanes"] == ["correctness"])
        path = self.run_dir / "passes" / (row["pass_id"] + ".json")
        raw = reader.read_json(path)
        exposure = "The reviewer saw L001."
        raw["coverage"].update(blind=False, notes=[exposure])
        path.write_text(json.dumps(raw), encoding="utf-8")
        historical = path.read_bytes()
        row["model_assignment"]["actual_model"] = "host-confirmed-model"
        conflict = "Launch confirmed host-confirmed-model. Pass reported lane-model."
        row.update(blind=False, notes=[exposure, conflict])
        self.save_inventory(findings, rec)
        reader.read_review(self.run_dir)
        self.assertEqual(path.read_bytes(), historical)

        for change in (
            {"blind": True}, {"notes": [conflict]}, {"notes": [exposure]},
            {"model_assignment": {**row["model_assignment"], "requested_model": "different"}},
            {"method": "independent review"},
        ):
            with self.subTest(change=change):
                original = row.copy()
                row.update(change)
                self.save_inventory(findings, rec)
                with self.assertRaisesRegex(ValueError, "Coverage disagrees"):
                    reader.read_review(self.run_dir)
                row.update(original)

    def test_rejects_null_unit_for_body_quote_or_line(self):
        findings, rec = self.write_complete_run(preamble_issue=True)
        path = self.run_dir / "passes/claims-pass.json"
        raw = reader.read_json(path)
        issue = raw["issues"][0]
        for location, quote in (("Main theorem", "Suppose $n > 0$."), ("paper.tex:7", "")):
            with self.subTest(location=location):
                issue.update(location=location, quote=quote)
                path.write_text(json.dumps(raw), encoding="utf-8")
                findings["issues"] = [issue]
                self.save_inventory(findings, rec)
                with self.assertRaisesRegex(ValueError, "Body finding requires"):
                    reader.read_review(self.run_dir)

    def test_repeated_quote_and_repeated_input_need_unambiguous_evidence(self):
        (self.root / "shared.tex").write_bytes(b"First line.\r\nShared text.\r\n")
        self.paper.write_text(
            "\\title{Shared text.}\n\\begin{document}\n"
            "\\section{One}\n\\input{shared}\n\\section{Two}\n\\input{shared}\n"
            "\\end{document}\n", encoding="utf-8"
        )
        manifest, tex, context = prep.prepare(self.paper)
        ranges = reader.source_line_ranges(tex, manifest["source_map"], "shared.tex", 2)
        self.assertEqual([tex[a:b].rstrip("\r\n") for a, b in ranges], ["Shared text."] * 2)
        args = (tex, manifest["units"], manifest["source_map"], len(json.loads(context)["preamble"]))
        issue = {"id": "claims-F001", "quote": "Shared text.", "location": "paper.tex:1"}
        self.assertIsNone(reader.locate_finding_unit(issue, *args))
        for location in ("shared.tex:2", "in the manuscript", "paper.tex:100"):
            with self.subTest(location=location), self.assertRaisesRegex(ValueError, "Cannot locate"):
                reader.locate_finding_unit(dict(issue, location=location), *args)

    def test_rejects_boolean_confidence_and_blank_checks(self):
        findings, rec = self.write_complete_run(preamble_issue=True)
        raw_path = self.run_dir / "passes" / "claims-pass.json"
        raw = reader.read_json(raw_path)
        raw["issues"][0]["confidence"] = True
        raw_path.write_text(json.dumps(raw), encoding="utf-8")
        findings["issues"] = raw["issues"]
        (self.run_dir / "findings.json").write_text(
            json.dumps(findings, ensure_ascii=False, sort_keys=True), encoding="utf-8"
        )
        with self.assertRaisesRegex(ValueError, "Invalid grading"):
            reader.read_review(self.run_dir)

        raw["issues"][0]["confidence"] = 0.9
        raw["checks"] = ["   "]
        raw_path.write_text(json.dumps(raw), encoding="utf-8")
        findings["issues"] = raw["issues"]
        (self.run_dir / "findings.json").write_text(
            json.dumps(findings, ensure_ascii=False, sort_keys=True), encoding="utf-8"
        )
        with self.assertRaisesRegex(ValueError, "Missing reviewed units/checks"):
            reader.read_review(self.run_dir)


if __name__ == "__main__":
    unittest.main()
