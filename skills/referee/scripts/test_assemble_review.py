"""Offline v2 producer/consumer tests using synthetic observations."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import assemble_review as writer
import prepare_manuscript as prep
import review_artifacts as reader
from test_review_artifacts import blank_assignment


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def synthesis():
    return {
        "executor": "coordinator",
        "method": "self-review",
        "model_assignment": blank_assignment(None),
        "entries": [],
        "concerns": [],
    }


def report(author="unknown"):
    return "\n\n".join(
        "# " + heading + "\n\n" + (f"**Model ID:** {author}\n\nSimulation." if i == 0 else "None.")
        for i, heading in enumerate(reader.REPORT_SECTIONS)
    )


def cli(script, run, *args, status=0):
    proc = subprocess.run(
        [sys.executable, "-B", script, str(run), *args],
        capture_output=True, text=True, check=False,
    )
    if proc.returncode != status:
        raise AssertionError((proc.returncode, proc.stdout, proc.stderr))
    return proc.stdout


class ReviewAssemblyTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.paper = self.root / "paper.tex"
        self.tex = ("\\title{All integers}\n\\begin{document}\n"
                    "\\section{Setup}\nLet $n>0$.\n"
                    "\\section{Application}\nSuppose $n>0$.\n\\end{document}\n")
        self.run = self.root / "first"
        self.manifest = self.prepare(self.run, self.tex)
        self.units = [u["id"] for u in self.manifest["units"]]

    def prepare(self, run, tex):
        self.paper.write_text(tex, encoding="utf-8")
        snapshot = prep.prepare(self.paper)
        prep.write_snapshot(run, *snapshot)
        return snapshot[0]

    def observation(self, lane="correctness", units=None, **changes):
        return {
            "pass_id": lane,
            "model_assignment": blank_assignment(None),
            "checks": ["Compared the assumptions in Setup with the argument."],
            "issues": [],
            "unchecked_scopes": [],
            "conditional_dependencies": [],
            "coverage": {
                "lanes": [lane], "scope": "Assigned sections", "unit_ids": units or self.units,
                "context": ["full-source.tex"], "executor": "coordinator", "method": "self-review",
                "blind": False, "status": "complete",
                "notes": ["Saw L1. Actual model settings unavailable."],
            },
            **changes,
        }

    def body_issue(self):
        return {
            "id": "correctness-F001", "lane": "correctness", "reviewer": "correctness",
            "title": "Domain", "severity": "minor", "type": "other", "confidence": 0.6,
            "location": "paper.tex:4", "unit_id": self.units[0], "quote": "Let $n>0$.",
            "analysis": "The setup omits a diagram.", "suggested_fix": "Add the diagram.",
        }

    def test_copied_skill_native_cli_and_repeated_whole_paper_reuse(self):
        skill = self.root / "skill"
        shutil.copytree(Path(reader.__file__).resolve().parents[1], skill)
        assembler = skill / "scripts/assemble_review.py"
        checker = skill / "scripts/review_artifacts.py"
        (self.run / "passes").mkdir()
        for lane in sorted(reader.LANES):
            write_json(self.run / "passes" / f"{lane}.json", self.observation(lane))
        raw = (self.run / "passes/notation.json").read_bytes()
        cli(assembler, self.run)
        write_json(self.run / "synthesis.json", synthesis())
        (self.run / "report-draft.md").write_text(report(), encoding="utf-8")
        cli(assembler, self.run, "--finalize")
        summary = json.loads(cli(checker, self.run, "--json", "--require-complete"))
        self.assertTrue(summary["complete"])
        self.assertEqual(summary["reusable"], sorted(reader.LANES))
        self.assertEqual((self.run / "passes/notation.json").read_bytes(), raw)
        receipt = (self.run / "receipts/notation.json").read_bytes()

        origin = self.run
        for label in ("second", "third"):
            new = self.root / label
            cli(skill / "scripts/prepare_manuscript.py", self.paper, "--output", new,
                "--previous", origin / "manifest.json")
            cli(assembler, new, "--reuse", origin, "notation", "All inputs match.")
            row = reader.read_progress(new)[1]["coverage"][0]
            self.assertEqual(row["status"], "reused")
            self.assertEqual(row["reuse"]["unit_ids"], self.units)
            self.assertFalse(row["blind"])
            self.assertIsNone(row["model_assignment"]["actual_model"])
            self.assertEqual(row["notes"][0], self.observation()["coverage"]["notes"][0])
            self.assertEqual((new / "passes/notation.json").read_bytes(), raw)
            self.assertEqual((new / "receipts/notation.json").read_bytes(), receipt)
            origin = new

    def test_interrupted_and_unassigned_are_incomplete(self):
        first = json.loads(cli(reader.__file__, self.run, "--json", "--require-complete", status=1))
        self.assertEqual(first["stage"], "interrupted")
        self.assertEqual(len(first["missing"]), 10)
        findings = writer.assemble_native(self.run)
        self.assertTrue(all(r["status"] == "not_reviewed" for r in findings["coverage"]))
        writer.finalize(self.run, synthesis(), report())
        self.assertIn("**Incomplete coverage.**", reader.read_review(self.run)[-1])
        summary = json.loads(cli(reader.__file__, self.run, "--json"))
        self.assertTrue(summary["valid"])
        self.assertFalse(summary["complete"])
        self.assertEqual(summary["reusable"], [])
        cli(reader.__file__, self.run, "--require-complete", status=1)
        with self.assertRaisesRegex(ValueError, "finalized"):
            writer.write_pass(self.run, self.observation())

    def test_legacy_observation_and_snapshot_cannot_be_promoted(self):
        raw = self.observation()
        del raw["unchecked_scopes"], raw["conditional_dependencies"]
        with self.assertRaisesRegex(ValueError, "unchecked_scopes"):
            writer.write_pass(self.run, raw)
        write_json(self.run / "manifest.json", dict(self.manifest, preparation_version=1))
        with self.assertRaisesRegex(ValueError, "fresh snapshot"):
            writer.assemble_native(self.run)
        self.assertFalse((self.run / "findings.json").exists())

    def test_incomplete_whole_paper_pass_cannot_issue_complete_receipt(self):
        raw = self.observation("notation", units=self.units[:1])
        with self.assertRaisesRegex(ValueError, "Incomplete whole-paper scope"):
            writer.write_pass(self.run, raw)
        self.assertFalse((self.run / "receipts/notation.json").exists())
        self.assertIsNone(reader.reusable_pass(self.run, "notation", self.manifest))

    def test_blank_or_missing_context_cannot_count_as_inspected(self):
        for context in ([], [""], [None], ["full-source.tex", "   "]):
            raw = self.observation()
            raw["coverage"]["context"] = context
            with self.subTest(context=context), self.assertRaisesRegex(ValueError, "context"):
                writer.write_pass(self.run, raw)
        self.assertEqual(reader.read_progress(self.run)[1]["coverage"], [])

    def test_unreported_leads_and_unordered_report_cannot_publish(self):
        (self.run / "prior-leads.md").write_text("# L1\nThe sum is undefined.\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Unaccounted prior leads"):
            writer.assemble_native(self.run)
        writer.assemble_native(self.run, prior_lead_ids=["L1"])
        rec = synthesis()
        rec["entries"].append({"finding_id": "L1", "disposition": "dismissed",
                               "reason": "The setup gives the definition.", "checked_locations": ["Setup"],
                               "specialist_artifacts": [], "final_concern_id": None})
        with self.assertRaisesRegex(ValueError, "out-of-order"):
            writer.finalize(self.run, rec, "**Model ID:** unknown\n\nA report.")
        self.assertFalse((self.run / "report.md").exists())
        self.assertFalse((self.run / "reconciliation.json").exists())

    def test_unchecked_scopes_override_complete_and_stay_unreusable(self):
        raw = self.observation(unchecked_scopes=["Application unchecked."])
        row = writer.write_pass(self.run, raw)
        self.assertEqual(row["status"], "partial")
        self.assertEqual(raw["coverage"]["status"], "complete")
        self.assertIn("Application unchecked.", row["notes"])
        manifest, pending = reader.read_progress(self.run)
        self.assertEqual(pending["coverage"], [row])
        self.assertIsNone(reader.reusable_pass(self.run, "correctness", manifest))
        new = self.root / "revision"
        self.prepare(new, self.tex)
        with self.assertRaisesRegex(ValueError, "Cannot reuse"):
            writer.reuse_pass(self.run, new, "correctness", reason="Identical text.")
        for forged in (dict(row, status="complete"), reader.reused_coverage(row, "Looks good.")):
            with self.assertRaisesRegex(ValueError, "receipt|Ineligible reuse"):
                writer.assemble_findings(self.run, [forged])
        writer.assemble_findings(self.run, [row])
        writer.finalize(self.run, synthesis(), report())
        self.assertFalse(reader.coverage_summary(*reader.read_review(self.run)[:2])["complete"])

    def test_fresh_no_review_and_altered_scope_rejected(self):
        raw = self.observation(checks=[])
        raw["coverage"].update(status="not_reviewed", context=[], blind=None, notes=["Launch failed."])
        row = writer.write_pass(self.run, raw, failure_category="launch_failed")
        self.assertEqual(row["failure_category"], "launch_failed")
        self.assertEqual(reader.read_progress(self.run)[1]["coverage"][0], row)
        with self.assertRaisesRegex(ValueError, "disagrees with receipt"):
            writer.assemble_findings(self.run, [dict(row, unit_ids=self.units[:1])])
        self.assertIsNone(reader.reusable_pass(self.run, "correctness", self.manifest))

    def test_external_dependencies_are_distinct_from_unchecked_scope(self):
        raw = self.observation(units=self.units[:1], self_contained=True,
                               conditional_dependencies=["Need exact external theorem."])
        row = writer.write_pass(self.run, raw)
        self.assertEqual(row["status"], "complete")
        self.assertEqual(reader.reusable_pass(self.run, "correctness", self.manifest), raw)
        changed = self.prepare(self.root / "revision", self.tex.replace("Suppose", "Assume"))
        self.assertIsNone(reader.reusable_pass(self.run, "correctness", changed))
        self.assertEqual(reader.coverage_summary(*reader.read_progress(self.run))["conditional"],
                         ["correctness"])

    def test_local_reuse_needs_exact_unit_and_context(self):
        raw = self.observation(units=self.units[:1], self_contained=True)
        for observation in (raw, self.observation("claims"), self.observation("exposition", self.units[:1])):
            writer.write_pass(self.run, observation)
        revision = self.root / "revision"
        changed = self.prepare(revision, self.tex.replace("Suppose", "Assume"))
        self.assertIsNone(reader.reusable_pass(self.run, "claims", changed))
        self.assertIsNone(reader.reusable_pass(self.run, "exposition", changed))
        self.assertEqual(reader.reusable_pass(self.run, "correctness", changed), raw)
        row = writer.reuse_pass(self.run, revision, "correctness", reason="Only Application changed.")
        writer.assemble_findings(revision, [row])
        reader.read_progress(revision)
        for i, text in enumerate((
            self.tex.replace("All integers", "Positive integers"),
            self.tex.replace("Let", "Assume"),
            self.tex.replace("\\section{Application}", "\\section{Setup}\nLet $n>0$.\n\\section{Application}"),
        )):
            updated = self.prepare(self.root / str(i), text)
            self.assertIsNone(reader.reusable_pass(self.run, "correctness", updated))

    def test_identical_nested_input_with_different_filename_invalidates_issue_locator(self):
        for name in ("first.tex", "second.tex"):
            (self.root / name).write_text("Let $n>0$.\n", encoding="utf-8")
        original, revised = self.root / "original", self.root / "revised"
        tex = "\\begin{document}\n\\section{Setup}\n\\input{first}\n\\end{document}\n"
        first = self.prepare(original, tex)
        second = self.prepare(revised, tex.replace("{first}", "{second}"))
        self.assertEqual(first["units"], second["units"])
        uid = first["units"][0]["id"]
        issue = dict(self.body_issue(), location="first.tex:1", unit_id=uid)
        raw = self.observation(units=[uid], issues=[issue], self_contained=True)
        writer.write_pass(original, raw)
        self.assertEqual(reader.reusable_pass(original, "correctness", first), raw)
        self.assertIsNone(reader.reusable_pass(original, "correctness", second))
        with self.assertRaisesRegex(ValueError, "Cannot reuse"):
            writer.reuse_pass(original, revised, "correctness", reason="Identical unit text.")

    def test_native_byline_and_assignment_round_trip(self):
        for index, (author, exact) in enumerate((
            ("observed-v1", "observed-v1"),
            ("GPT-6 (exact ID unavailable)", None),
            ("Codex (model unspecified)", None),
            ("unknown", None),
        )):
            with self.subTest(author=author):
                run = self.root / f"review-{index}"
                self.prepare(run, self.tex)
                assignment = dict(blank_assignment(exact), requested_model="requested-v2")
                raw = self.observation(model_assignment=assignment)
                raw["coverage"]["notes"] = [f"Saw L1. Reviewer reported {author}."]
                row = writer.write_pass(run, raw)
                writer.assemble_findings(run, [row])
                writer.finalize(run, dict(synthesis(), model_assignment=assignment), report(author))
                _, findings, rec, saved = reader.read_review(run)
                self.assertEqual(reader.read_sealed(run, "correctness")[0], raw)
                self.assertEqual(findings["coverage"][0]["notes"], raw["coverage"]["notes"])
                self.assertEqual(rec["model_assignment"], assignment)
                self.assertIn(f"**Model ID:** {author}\n\n**Incomplete coverage.**", saved)
                self.assertNotIn("requested-v2", saved)

    def test_markdown_fallbacks_cannot_fill_fresh_actual_model_fields(self):
        for label in ("unknown", "Unknown.", "", "GPT-6 (exact ID unavailable)",
                      "GPT-6 (exact ID unavailable).", "GPT-6 (exact ID unavailable; host Codex)",
                      "GPT-6, exact ID unavailable", "Codex (model unspecified)",
                      " observed-v1 ", "observed-v1\n", "observed-v1\x00"):
            assignment = blank_assignment(label)
            with self.subTest(label=label), self.assertRaisesRegex(ValueError, "actual_model"):
                writer.write_pass(self.run, self.observation(model_assignment=assignment))
            with self.subTest(label=label), self.assertRaisesRegex(ValueError, "actual_model"):
                writer.finalize(self.run, dict(synthesis(), model_assignment=assignment), report(label))
        self.assertFalse((self.run / "passes").exists())

    def test_provider_receipt_rejects_malformed_model_even_when_actual_is_null(self):
        record = {"model_assignment": blank_assignment(None)}
        for model in (123, "gpt-5.4\n", "observed-v1\x00"):
            attempt = {"completed": True, "parsed": {}, "response_metadata": {"model": model}}
            with self.subTest(model=model), self.assertRaisesRegex(ValueError, "Execution settings disagree"):
                reader.check_provider(attempt, record, "correctness")

    def test_coverage_override_recovers_a_pass_reported_fallback_label(self):
        label = "GPT-6 (exact ID unavailable)"
        raw = self.observation(model_assignment=blank_assignment(label))
        with self.assertRaisesRegex(ValueError, "correct it with --coverage: correctness"):
            writer.write_pass(self.run, raw)
        evidence = dict(raw["coverage"], pass_id="correctness", model_assignment=blank_assignment(label))
        with self.assertRaisesRegex(ValueError, "actual_model"):
            writer.write_pass(self.run, raw, coverage=evidence)
        evidence["model_assignment"] = blank_assignment(None)
        with self.assertRaisesRegex(ValueError, "Coverage disagrees"):
            writer.write_pass(self.run, raw, coverage=evidence)
        evidence["notes"] = [*evidence["notes"], f"Reviewer reported {label}; no exact ID was exposed."]
        row = writer.write_pass(self.run, raw, coverage=evidence)
        self.assertIsNone(row["model_assignment"]["actual_model"])
        self.assertEqual(reader.read_sealed(self.run, "correctness")[0], raw)

    def test_native_attribution_override_needs_conflict_notes_and_preserves_exposure(self):
        raw = self.observation()
        evidence = dict(raw["coverage"], pass_id="correctness", model_assignment=blank_assignment("host"))
        with self.assertRaisesRegex(ValueError, "Coverage disagrees"):
            writer.write_pass(self.run, raw, coverage=evidence)
        evidence["notes"] = [*evidence["notes"], "Host confirmed the model ID."]
        row = writer.write_pass(self.run, raw, coverage=evidence)
        self.assertEqual(row["model_assignment"]["actual_model"], "host")
        self.assertIsNone(reader.read_sealed(self.run, "correctness")[0]["model_assignment"]["actual_model"])
        with self.assertRaisesRegex(ValueError, "Coverage disagrees"):
            writer.write_pass(self.run, raw, coverage=dict(evidence, blind=True))

    def test_quotes_require_unit_and_source_or_explicit_manual_locator(self):
        issue = self.body_issue()
        args = (self.tex, self.manifest["units"], self.manifest["source_map"], 21)
        self.assertTrue(reader.check_quote(issue, *args))
        for lines in ("3-4", "3,4", "3–4", "4"):
            self.assertTrue(reader.check_quote(dict(issue, location=f"paper.tex:{lines}"), *args))
        for lines in ("3", "3-3", "3-2", "3-999", "3,4,999", "0-4"):
            with self.subTest(lines=lines), self.assertRaises(ValueError):
                reader.check_quote(dict(issue, location=f"paper.tex:{lines}"), *args)
        self.assertFalse(reader.check_quote(dict(issue, location="missing.tex:88"), *args))
        for change in ({"quote": "Imaginary text."}, {"quote": "Suppose $n>0$."},
                       {"location": "paper.tex:6"}, {"location": "paper.tex:999"}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "scope"):
                reader.check_quote(dict(issue, **change), *args)
        issue.update(quote="", location="Setup, omitted diagram")
        row = writer.write_pass(self.run, self.observation(issues=[issue]))
        findings = writer.assemble_findings(self.run, [row])
        self.assertEqual(findings["unresolved_quotes"], [issue["id"]])
        rec = synthesis()
        rec["entries"].append({"finding_id": issue["id"], "disposition": "conditional",
                               "reason": "Diagram source unavailable.", "checked_locations": ["Setup"],
                               "specialist_artifacts": [], "final_concern_id": "C1"})
        rec["concerns"].append(dict(issue, id="C1", finding_ids=[issue["id"]],
                                    evidence_status="question", provenance={"executor": "self-review"}))
        rec["concerns"][0]["quote"] = "Fabricated"
        with self.assertRaisesRegex(ValueError, "quotation"):
            writer.finalize(self.run, rec, report())
        rec["concerns"][0]["quote"] = ""
        writer.finalize(self.run, rec, report())
        self.assertEqual(reader.read_review(self.run)[2]["unresolved_quotes"], ["C1"])

    def test_each_explicit_source_locator_is_checked(self):
        issue = self.body_issue()
        args = (self.tex, self.manifest["units"], self.manifest["source_map"], 21)
        valid = dict(issue, location="paper.tex:3–4 and paper.tex:4")
        self.assertTrue(reader.check_quote(valid, *args))
        for location in ("paper.tex:4 and paper.tex:9999", "paper.tex:4, paper.tex:6",
                         "missing.tex:100, paper.tex:4 and paper.tex:4-9999",
                         "paper.tex:4 and paper.tex:3"):
            with self.subTest(location=location), self.assertRaises(ValueError):
                reader.check_quote(dict(issue, location=location), *args)
        for location in ("paper.tex:4, missing.tex:100", "missing.tex:100 and paper.tex:4",
                         "paper.tex:4 and other/paper.tex:4"):
            with self.subTest(location=location):
                self.assertFalse(reader.check_quote(dict(issue, location=location), *args))
        issue["location"] = "paper.tex:4, missing.tex:100"
        row = writer.write_pass(self.run, self.observation(issues=[issue]))
        findings = writer.assemble_findings(self.run, [row])
        self.assertEqual(findings["unresolved_quotes"], [issue["id"]])

    def test_numeric_filename_after_a_comma_starts_a_new_locator(self):
        (self.root / "2024.tex").write_text("Let $n>0$.\n")
        self.paper.write_text(self.tex.replace("Let $n>0$.", "Let $n>0$.\n\\input{2024}"))
        manifest, tex, context = prep.prepare(self.paper)
        args = (tex, manifest["units"], manifest["source_map"], len(json.loads(context)["preamble"]))
        issue = dict(self.body_issue(), location="paper.tex:4, 2024.tex:1",
                     unit_id=manifest["units"][0]["id"])
        self.assertTrue(reader.check_quote(issue, *args))
        self.assertEqual(reader.locate_finding_unit(issue, *args), issue["unit_id"])
        issue["location"] = "paper.tex:4, 2024.tex:9999"
        with self.assertRaisesRegex(ValueError, "scope"):
            reader.check_quote(issue, *args)
        with self.assertRaisesRegex(ValueError, "Cannot locate"):
            reader.locate_finding_unit(issue, *args)

    def test_tampering_with_each_bound_artifact_is_detected(self):
        row = writer.write_pass(self.run, self.observation())
        (self.run / "prior-leads.md").write_text("# L1\nOriginal text.\n", encoding="utf-8")
        writer.assemble_findings(self.run, [row], prior_lead_ids=["L1"])
        rec = synthesis()
        rec["entries"].append({"finding_id": "L1", "disposition": "dismissed",
                               "reason": "Setup specifies the domain.", "checked_locations": ["paper.tex:4"],
                               "specialist_artifacts": [], "final_concern_id": None})
        writer.finalize(self.run, rec, report())
        reader.read_review(self.run)
        for name in ("passes/correctness.json", "receipts/correctness.json", "prior-leads.md",
                     "findings.json", "report.md", "reconciliation.json"):
            with self.subTest(name=name):
                path = self.run / name
                original = path.read_bytes()
                if name == "report.md":
                    path.write_text("# Unrelated\n\n**Model ID:** unknown\n", encoding="utf-8")
                elif name == "reconciliation.json":
                    write_json(path, dict(reader.read_json(path), executor="other"))
                else:
                    path.write_bytes(original + b"\n")
                with self.assertRaises(ValueError):
                    reader.read_review(self.run)
                path.write_bytes(original)
        reader.read_review(self.run)

    def test_runner_attempts_and_synthesis_are_pinned_to_exact_bytes(self):
        (self.run / "attempts").mkdir()
        raw = self.observation(self_contained=True)
        raw["coverage"]["method"] = "provider review"
        attempt = {"pass_id": "correctness", "completed": True, "response_metadata": {},
                   "parsed": dict(raw, status="complete")}
        name = "attempts/correctness-" + "a" * 32 + ".json"
        write_json(self.run / name, attempt)
        raw.update(receipt=name, receipt_sha256=reader.fingerprint(attempt))
        row = writer.write_pass(self.run, raw)
        writer.assemble_findings(self.run, [row])
        receipt = "attempts/final-referee-" + "b" * 32 + ".json"
        write_json(self.run / receipt, {"pass_id": "final-referee", "completed": True,
                                       "response_metadata": {}, "parsed": dict(synthesis(), report=report())})
        rec = dict(synthesis(), method="provider synthesis", receipt=receipt)
        with self.assertRaisesRegex(ValueError, "differs from provider"):
            writer.finalize(self.run, rec, report().replace("Simulation.", "Unrelated."))
        writer.finalize(self.run, rec, report())
        reader.read_review(self.run)
        for attempt_file in (name, receipt):
            path = self.run / attempt_file
            original = path.read_bytes()
            path.write_bytes(original + b"\n")
            with self.assertRaises(ValueError):
                reader.read_review(self.run)
            path.unlink()
            with self.assertRaises(OSError):
                reader.read_review(self.run)
            path.write_bytes(original)

    def test_provider_issue_content_survives_normalization_and_reuse(self):
        (self.run / "attempts").mkdir()
        issue = dict(self.body_issue(), severity="critical")
        original = {k: v for k, v in issue.items() if k not in {"id", "reviewer", "lane"}}
        raw = self.observation(units=self.units[:1], issues=[issue], self_contained=True)
        raw["coverage"]["method"] = "provider review"
        attempt = {
            "pass_id": "correctness", "completed": True, "response_metadata": {},
            "parsed": {"checks": raw["checks"], "self_contained": True, "status": "complete",
                       "unchecked_scopes": [], "conditional_dependencies": [], "issues": [original]},
        }
        name = "attempts/correctness-" + "a" * 32 + ".json"
        write_json(self.run / name, attempt)
        raw.update(receipt=name, receipt_sha256=reader.fingerprint(attempt))
        writer.write_pass(self.run, raw)
        self.assertEqual(reader.reusable_pass(self.run, "correctness", self.manifest), raw)
        # Even if the observation digest is refreshed, the provider's return is unchanged.
        path = self.run / "passes/correctness.json"
        receipt_path = self.run / "receipts/correctness.json"
        receipt = reader.read_json(receipt_path)
        for change in ({"severity": "minor"}, {"analysis": "No problem."}):
            write_json(path, dict(raw, issues=[dict(issue, **change)]))
            receipt["observation_sha256"] = reader.file_hash(path)
            write_json(receipt_path, receipt)
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "provider receipt"):
                reader.reusable_pass(self.run, "correctness", self.manifest)

    def test_paths_and_overwrites(self):
        outside = self.root / "elsewhere"
        outside.mkdir()
        (self.run / "passes").symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "Unexpected file type"):
            writer.write_pass(self.run, self.observation())
        self.assertEqual(list(outside.iterdir()), [])
        (self.run / "passes").unlink()
        for pid in ("../escape", "/absolute"):
            with self.assertRaisesRegex(ValueError, "Invalid pass ID"):
                writer.write_pass(self.run, self.observation(pass_id=pid))
        writer.write_pass(self.run, self.observation())
        with self.assertRaisesRegex(ValueError, "rewrite"):
            writer.write_pass(self.run, self.observation(checks=["Replacement."]))


if __name__ == "__main__":
    unittest.main()
