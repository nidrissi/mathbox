"""Executable checks for reader decisions, including negative and mixed scopes."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import unittest
from unittest.mock import patch

import research_state as rs
import test_research_state as fixtures


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.f = fixtures.ResearchStateTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.root, self.ledger = self.f.root, self.f.ledger

    def cli(self, *args, code=0):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(rs.main(["--root", str(self.root), *args]), code, err.getvalue())
        return out.getvalue()

    def compact(self, goal="A", *args, code=0):
        return json.loads(self.cli("handoff", "--compact", "--goal", goal, *args, code=code))

    def test_statement_locator_follows_archived_bytes_after_original_is_reused(self):
        event = self.f.claim(statement_artifact={"path": "proof.md", "locator": "Thm 2"})
        self.f.archive()
        self.ledger.record(self.f.relocation(event, "statement_artifact", release_original=True))
        (self.root / "proof.md").write_text("A different theorem.")
        expected = {"path": "archive/proof.md", "locator": "Thm 2"}
        self.assertEqual(self.compact("A", "--check")["claims"][0]["statement_artifact"], expected)
        for flags in ([], ["--full"]):
            report = self.cli("handoff", "--goal", "A", "--check", *flags)
            self.assertIn("Statement in archive/proof.md at Thm 2", report)
            self.assertNotIn("Statement in proof.md at Thm 2", report)

    def test_exact_goal_precedes_an_alphabetically_earlier_sample(self):
        deps = [f"A{i:02}" for i in range(12)]
        for dep in deps:
            self.f.claim(dep)
        self.f.claim("Z", deps, statement_artifact={"path": "proof.md", "locator": "Thm 2"})
        for supported in (False, True):
            with self.subTest(supported=supported):
                if supported:
                    for key in [*deps, "Z"]:
                        self.f.evidence(key)
                first = self.compact("Z")
                goal = first["claims"][0]
                self.assertEqual(goal["id"], "Z")
                self.assertEqual(goal["statement"], "Exact quantified assertion Z")
                self.assertEqual((goal["hypotheses"], goal["level"], goal["regime"]),
                                 (["finite type"], "chain", "Z"))
                self.assertEqual(goal["statement_artifact"]["locator"], "Thm 2")
                self.assertEqual(goal["dependencies"], deps)
                self.assertEqual(first["claims_omitted"], 3)
                expected = "proof-recorded" if supported else "conjectural"
                self.assertEqual(goal["status"], expected)
                report = self.cli("handoff", "--goal", "Z")
                self.assertTrue(report.startswith(f"# Goal Z · revision 1 · {expected}"))
                self.assertIn("3 more claims", report)
                self.assertIn("Mandatory dependencies: " + ", ".join(deps), report)
                self.assertLess(report.index("Exact quantified assertion Z"), report.index("A00"))
                self.assertIn("No open route recorded", report)

    def test_finite_review_does_not_transfer_to_proof(self):
        self.f.claim()
        bounded = self.f.evidence(kind="computation", assertion="Parity holds", bounds="0 to 20",
                                  non_claims=["Universal parity"])
        passed = self.f.review(bounded)
        proof = self.f.evidence()
        result = self.compact()
        detail = {e["event_id"]: e for e in result["claims"][0]["evidence"]}
        self.assertTrue(detail[bounded]["independent_pass"])
        self.assertEqual(detail[bounded]["reviews"][0]["event_id"], passed)
        self.assertEqual(detail[bounded]["non_claims"], ["Universal parity"])
        self.assertFalse(detail[proof]["independent_pass"])
        self.assertEqual(detail[proof]["reviews"], [])
        self.assertNotIn("review", result["claims"][0])
        for flags in ([], ["--full"]):
            report = self.cli("handoff", "--goal", "A", *flags)
            self.assertIn(f"Review {passed} (pass, independent) of {bounded}", report)
            self.assertIn("0 to 20", report)
            self.assertIn("no current independent pass", next(
                line for line in report.splitlines() if f"Proof {proof}" in line))
            self.assertNotIn("independent-pass-recorded", report)
        # Existing JSON clients still get the aggregate and the complete review objects.
        full = self.f.json_command("handoff", "--goal", "A")["state"]["claims"]["A"]
        self.assertEqual(full["review"], "independent-pass-recorded")
        self.assertEqual(full["reviews"][passed]["evidence"], bounded)

    def test_conflicts_and_a_missing_negative_report_survive_a_direct_proof(self):
        self.f.claim()
        first = self.f.evidence()
        good = self.f.review(first)
        fail = self.f.review(first, "fail")
        alternative = self.f.evidence()
        uncertain = self.f.review(alternative, "conditional")
        for _ in range(7):
            self.f.evidence()
        result = self.compact()["claims"][0]
        self.assertEqual(result["status"], "proof-recorded")
        self.assertEqual(result["evidence_omitted"], 3)
        self.assertFalse(result["challenges_omitted"])
        (self.root / "review.md").unlink()
        by_eid = {e["event_id"]: e for e in self.compact()["claims"][0]["evidence"]}
        self.assertEqual({r["event_id"] for r in by_eid[first]["reviews"]}, {fail, good})
        self.assertFalse(by_eid[first]["independent_pass"])
        for review in by_eid[first]["reviews"]:
            self.assertTrue(review["issues"])
        self.assertEqual(by_eid[alternative]["reviews"][0]["event_id"], uncertain)
        report = self.cli("handoff", "--goal", "A")
        self.assertIn(f"Review {fail} (fail, independent, stale report) of {first}", report)
        self.assertIn(f"Review {uncertain} (conditional, independent, stale report) of {alternative}", report)

    def test_sample_preserves_a_surviving_proof_among_many_challenges(self):
        self.f.claim()
        surviving = self.f.evidence()
        checked = self.f.review(surviving)
        for _ in range(8):
            self.f.review(self.f.evidence(), "fail")
        goal = self.compact()["claims"][0]
        self.assertEqual(goal["status"], "proof-recorded")
        self.assertEqual(goal["challenges_omitted"], 3)
        self.assertEqual(goal["evidence_omitted"], 3)
        proof = next(e for e in goal["evidence"] if e["event_id"] == surviving)
        self.assertTrue(proof["independent_pass"])
        self.assertEqual(proof["reviews"][0]["event_id"], checked)
        full = self.f.json_command("handoff", "--goal", "A")["state"]["claims"]["A"]
        self.assertEqual(len(full["reviews"]), 9)

    def test_empty_lookups_avoid_materializing_all_transitive_dependencies(self):
        self.f.claim()
        self.f.claim("B", ["A"])
        with patch.object(rs, "dependency_map", side_effect=AssertionError):
            self.assertEqual(self.compact("B")["routes"], [])
            self.assertEqual(self.f.pins("untracked.md")["dependent_claims"], [])
            self.assertEqual(self.cli("handoff", "--goal", "UNKNOWN", code=2), "")

    def test_one_projection_checks_everything_without_leaking_unrelated_detail(self):
        self.f.claim()
        self.f.claim("OTHER")
        self.f.evidence("OTHER")
        (self.root / "proof.md").unlink()
        before = self.f.tree_snapshot()
        with patch.object(rs.Ledger, "read", autospec=True, side_effect=rs.Ledger.read) as read, \
                patch.object(rs, "project", wraps=rs.project) as project:
            compact = self.compact("A", "--check", code=1)
        self.assertEqual((read.call_count, project.call_count), (1, 1))
        self.assertEqual(compact["check"], {"scope_issues": 0, "global_issues": 1})
        self.assertEqual(compact["issues"], [])
        self.assertNotIn("proof.md", json.dumps(compact))
        full = self.f.json_command("handoff", "--goal", "A", "--check", code=1)
        self.assertEqual(full["check"], compact["check"])
        self.assertEqual(full["state"]["issues"], [])
        self.assertEqual(self.compact()["check"], compact["check"])
        self.assertEqual(before, self.f.tree_snapshot())
        for flags in ([], ["--full"]):
            report = self.cli("handoff", "--goal", "A", "--check", *flags, code=1)
            self.assertIn("Project-wide: 1", report)
            self.assertNotIn("proof.md", report)
        (self.root / "proof.md").write_text("A complete argument under the registered contract.")
        self.assertEqual(self.compact("A", "--check")["check"]["global_issues"], 0)
        self.assertEqual(self.cli("handoff", "--goal", "UNKNOWN", "--check", code=2), "")

    def test_pins_use_one_read_and_graph_with_no_hashing(self):
        self.f.claim()
        eid = self.f.evidence()
        self.f.review(eid)
        self.f.claim("B", ["A"])
        self.f.archive()
        first = self.ledger.record(self.f.relocation(eid))["event_id"]
        paths = ["./proof.md", "archive//proof.md", "untracked.txt", "review.md", "proof.md"]
        expectations = [self.f.pins(path) for path in paths]
        with patch.object(rs.Ledger, "read", autospec=True, side_effect=rs.Ledger.read) as read, \
                patch.object(rs, "dependency_map", wraps=rs.dependency_map) as graph, \
                patch.object(rs, "active_pin_references", wraps=rs.active_pin_references) as scan, \
                patch.object(rs, "file_hash", side_effect=AssertionError):
            detailed = self.f.json_command("pin-impact", *paths)
        self.assertEqual([read.call_count, graph.call_count, scan.call_count], [1, 1, 1])
        self.assertEqual(detailed["paths"], expectations)
        self.assertEqual(detailed["paths"][1]["dependent_claims"], ["B"])
        self.assertEqual(self.compact()["claims"][0]["evidence"][0]["artifacts"],
                         [{"path": "proof.md", "effective_path": "archive/proof.md"}])
        (self.root / "proof.md").write_text("New bytes at the released path")
        self.ledger.record(self.f.relocation(eid, replaces=first, release_original=True))
        summary = json.loads(self.cli("pin-impact", *paths))["paths"]
        self.assertEqual([s["counts"]["references"] for s in summary], [0, 1, 0, 1, 0])
        self.assertEqual(json.loads(self.cli("pin-impact", "review.md")), summary[3])
        self.assertEqual(summary[1]["samples"]["evidence_events"], [eid])

    def test_invalid_last_path_has_no_partial_result_or_replay(self):
        (self.root / "alias").symlink_to(self.root / "proof.md")
        with patch.object(rs.Ledger, "read", side_effect=AssertionError):
            for bad in ("alias", "../outside", "/tmp/file", ".", ".mathbox/config.json"):
                with self.subTest(path=bad):
                    self.assertEqual(self.cli("pin-impact", "proof.md", bad, code=2), "")

    def test_cycle_check_is_required_on_revisions_only(self):
        proposals = [{"type": "claim", "actor": "author", "payload": {
            "id": f"C{i}", "statement": str(i), "hypotheses": [], "regime": "Z", "level": "chain",
            "dependencies": [f"C{i-1}"] if i else []}} for i in range(100)]
        self.ledger.record_many(proposals)
        with patch.object(rs, "topological", wraps=rs.topological) as topo:
            self.ledger.read()
            self.assertEqual(topo.call_count, 0)
            for dep in ("C0", "C99"):
                with self.assertRaisesRegex(rs.LedgerError, "circular claim dependencies"):
                    self.f.claim("C0", [dep], reason="Expose cycle")
            self.assertGreaterEqual(topo.call_count, 2)
        self.assertEqual(len(self.ledger.read()["claims"]), 100)

    def start_runs(self, *runs):
        self.f.claim()
        self.f.claim("Narrow")
        route = self.f.route()
        base = self.f.record("program", dict(id="P", goal="A", objective="Resolve A",
                                             base_event=route, base_revision="s1"))
        for run in runs:
            self.f.record("route-run", dict(id=run, program="P", route="R", base_event=base,
                                            base_revision="s1", executor=run, work_scope=[run]))
        return base

    def finish(self, run, **extra):
        return self.f.record("run-result", dict(run=run, outcome="succeeded", reason="Finite case",
                             next_question="Can the argument extend?", result_revision="s2",
                             artifacts=[{"path": "proof.md"}], **extra))

    def test_legacy_hints_require_both_path_and_hash_and_never_promote_the_target(self):
        self.start_runs("ONE")
        a = self.f.evidence("Narrow")
        result = self.finish("ONE")
        (self.root / "other.md").write_bytes((self.root / "proof.md").read_bytes())
        self.f.record("evidence", dict(claim="Narrow", kind="proof", summary="Same bytes, other path",
                                      artifacts=[{"path": "other.md"}]))
        b = self.f.evidence("Narrow")
        (self.root / "proof.md").write_text("Same path, other bytes")
        self.f.evidence("Narrow")
        handoff = self.f.json_command("handoff", "--goal", "A")
        self.assertEqual(list(handoff["state"]["claims"]), ["A"])
        self.assertEqual(handoff["state"]["route_context"], {})
        self.assertEqual(handoff["state"]["claims"]["A"]["status"], "conjectural")
        output = handoff["run_evidence"][result]
        self.assertEqual(output["relation"], "matching-artifact")
        self.assertEqual([(e["event_id"], e["activity"]) for e in output["evidence"]],
                         [(a, "stale"), (b, "stale")])
        self.assertIn("navigation only", self.cli("handoff", "--goal", "A"))
        self.assertEqual(self.compact()["run_evidence"][result]["evidence_omitted"], 0)

    def test_explicit_links_survive_migration_and_reconcile_parallel_returns(self):
        base = self.start_runs("LEGACY", "ONE", "TWO", "PENDING", "UNLINKED", "LIVE")
        prior = self.f.evidence("Narrow")
        old_result = self.finish("LEGACY")
        self.ledger.migrate(apply_change=True, expect_preview=self.ledger.migrate())
        new_evidence = self.f.evidence("Narrow", requires=[])
        result = self.finish("ONE", evidence=[new_evidence])
        self.f.record("route-reconcile", dict(
            route="R", results=[result], base_event=base, base_revision="s1", current_revision="s2",
            decision="continue", reason="Small case only", next_question="What about the middle case?",
            conflicts=["Earlier calculation used a weaker condition"]))
        two = self.finish("TWO", evidence=[])
        latest = self.f.record("route-reconcile", dict(
            route="R", results=[two], base_event=base, base_revision="s1", current_revision="s3",
            decision="continue", reason="Middle case is also covered", next_question="Check the endpoint",
            conflicts=[]))
        pending = self.finish("PENDING", evidence=[new_evidence])
        unlinked = self.finish("UNLINKED", evidence=[])
        compact = self.compact()
        self.assertEqual(compact["goal"], "A")
        self.assertEqual(compact["claims"][0]["status"], "conjectural")
        self.assertEqual(compact["claims"][0]["dependencies"], [])
        self.assertEqual(compact["progress"][0]["event_id"], latest)
        self.assertEqual(compact["progress"][0]["next_question"], "Check the endpoint")
        self.assertEqual(compact["conflicts"][0]["conflicts"], ["Earlier calculation used a weaker condition"])
        self.assertEqual({row["id"] for row in compact["attention"]}, {"LEGACY", "LIVE", "PENDING", "UNLINKED"})
        links = compact["run_evidence"]
        self.assertEqual(links[old_result]["relation"], "matching-artifact")
        self.assertIn(prior, {e["event_id"] for e in links[old_result]["evidence"]})
        for rid in (result, pending):
            self.assertEqual(links[rid]["relation"], "recorded")
            self.assertEqual([e["event_id"] for e in links[rid]["evidence"]], [new_evidence])
        self.assertNotIn(unlinked, links)
        self.assertNotIn(two, links)
        md = self.cli("handoff", "--goal", "A")
        self.assertIn("Earlier calculation used a weaker condition", md)
        self.assertIn(f"{result} (recorded output) → {new_evidence}", md)
        self.assertIn(f"result {pending} unreconciled", md)
        self.assertIn("Middle case is also covered", md)
        self.f.record("retract", dict(target=new_evidence, reason="Invalid step"))
        self.assertEqual(self.compact()["run_evidence"][result]["evidence"][0]["activity"], "retracted")

    def test_a_proof_input_remains_visible_when_an_alternative_still_works(self):
        self.f.claim()
        self.f.claim("Lemma")
        self.ledger.migrate(apply_change=True, expect_preview=self.ledger.migrate())
        (self.root / "lemma.md").write_text("Proof of the auxiliary lemma")
        lemma = self.f.record("evidence", dict(claim="Lemma", kind="proof", summary="Auxiliary proof",
                              artifacts=[{"path": "lemma.md"}], requires=[]))
        dependent = self.f.evidence(requires=[lemma])
        review = self.f.review(dependent)
        direct = self.f.evidence(requires=[])
        (self.root / "lemma.md").write_text("Changed argument")
        result = self.compact("A", "--check", code=1)
        self.assertEqual([c["id"] for c in result["claims"]], ["A", "Lemma"])
        goal = result["claims"][0]
        self.assertEqual(goal["dependencies"], [])
        self.assertEqual(goal["status"], "proof-recorded")
        proofs = {e["event_id"]: e for e in goal["evidence"]}
        self.assertEqual(proofs[dependent]["blocked_by_evidence"], [lemma])
        self.assertFalse(proofs[dependent]["independent_pass"])
        self.assertEqual(proofs[dependent]["reviews"][0]["event_id"], review)
        self.assertEqual(proofs[direct]["blocked_by_evidence"], [])
        self.assertEqual(self.f.pins("lemma.md")["dependent_claims"], ["A"])
        self.assertEqual(self.f.json_command("impact", "Lemma")["dependents"], ["A"])
        self.assertIn(f"blocked by {lemma}", self.cli("handoff", "--goal", "A"))

    def test_outdated_target_kept_as_context_only(self):
        self.f.claim("Old")
        self.f.claim("A", ["Old"])
        self.f.route(resolves=["Old"])
        self.f.claim("A", reason="New approach")
        full = self.f.json_command("handoff", "--goal", "A")
        self.assertEqual(list(full["state"]["route_context"]), ["Old"])
        self.assertEqual(list(full["state"]["claims"]), ["A"])
        self.assertEqual(self.compact()["routes"][0]["outdated_targets"], ["Old"])
        self.assertIn("Reassess outdated targets Old", self.cli("handoff", "--goal", "A"))

    def test_removing_an_input_does_not_hide_existing_program_runs(self):
        self.f.claim()
        self.f.claim("B")
        self.ledger.migrate(apply_change=True, expect_preview=self.ledger.migrate())
        first = self.f.evidence(requires=[])
        self.f.evidence("B", requires=[first])
        route = self.f.route()
        base = self.f.record("program", dict(id="P", goal="B", objective="Resolve B",
                                            base_event=route, base_revision="s1"))
        for key in ("LIVE", "RETURNED", "DONE"):
            self.f.record("route-run", dict(id=key, program="P", route="R", base_event=base,
                                            base_revision="s1", executor=key, work_scope=[key]))
        self.finish("RETURNED", evidence=[])
        done = self.finish("DONE", evidence=[])
        resolution = self.f.record("route-reconcile", dict(
            route="R", results=[done], base_event=base, base_revision="s1", current_revision="s2",
            decision="continue", reason="Only one case checked", next_question="Check the other case",
            conflicts=[]))
        self.f.evidence(requires=[], supersedes=[first])
        result = self.f.json_command("handoff", "--goal", "B")
        self.assertEqual(result["routes"], [])
        self.assertEqual(list(result["state"]["claims"]), ["B"])
        self.assertEqual(list(result["state"]["route_context"]), ["A"])
        self.assertEqual(set(result["state"]["runs"]), {"LIVE", "RETURNED", "DONE"})
        self.assertEqual(result["state"]["reconciliations"][0]["event_id"], resolution)
        self.assertEqual({r["id"] for r in self.compact("B")["attention"]}, {"LIVE", "RETURNED"})

    def test_a_linked_auxiliary_claim_can_be_disputed(self):
        self.start_runs("ONE")
        self.ledger.migrate(apply_change=True, expect_preview=self.ledger.migrate())
        proof = self.f.evidence("Narrow", requires=[])
        result = self.finish("ONE", evidence=[proof])
        self.f.evidence("Narrow", kind="counterexample", hypothesis_check="Verified witness")
        row = self.compact()["run_evidence"][result]["evidence"][0]
        self.assertEqual(row["claim_status"], "disputed")
        self.assertEqual(row["activity"], "active")
        self.assertIn("disputed", self.cli("handoff", "--goal", "A"))


if __name__ == "__main__":
    unittest.main()
