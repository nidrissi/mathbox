"""Falsify the conditional support calculation with truth tables and actual journals."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from itertools import combinations, product
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import research_state as rs
from research_support import explain
from test_journal_v2 import claim, computation, proof, proposal, review


def subsets(names):
    return [frozenset(s) for n in range(len(names) + 1) for s in combinations(names, n)]


def generated(left, right, extra, failed=frozenset()):
    """Two competing arguments for I. One T proof pins the first, another uses either.

    Each record named in failed carries an issue, like a stale or rejected proof.
    """
    claims = {}

    def add(cid, mandatory=(), **proofs):
        claims[cid] = dict(event_id="claim_" + cid, revision=1, dependencies=list(mandatory),
                           status="synthetic", reviews={}, evidence={
                               eid: dict(kind="proof", issues=["synthetic"] if eid in failed else [],
                                         requires=sorted(pins))
                               for eid, pins in proofs.items()})

    for name in "ABCH":
        add(name)
    for name in "ABC":
        add("L" + name, [name], **{"input_" + name: []})
    add("I", left=["input_" + k for k in left], right=["input_" + k for k in right])
    add("J", ["I"], any_I=[])
    add("T", ["H"], pinned=["left"], free=["any_I", *("input_" + k for k in extra)],
        longer=["left", "input_A", "input_B", "input_C"])
    return dict(claims=claims, issues=[], base={}, semantics=rs.V2)


class TruthTables(unittest.TestCase):
    def check_specification(self, left, right, extra, failed=frozenset()):
        def ok(eid):
            return eid not in failed

        def supplied(keys, enabled):
            return all(key in enabled and ok("input_" + key) for key in keys)

        # I is supposed only if no recorded argument for it survives before
        # any withdrawal. Losing A never lets I stand in for A's argument.
        proved = any(ok(side) and all(ok("input_" + key) for key in keys)
                     for side, keys in (("left", left), ("right", right)))
        names = frozenset("ABCH") | (frozenset() if proved else frozenset("I"))
        assignments = subsets(sorted(names))
        table = {}
        for enabled in assignments:
            h = "H" in enabled
            first = ok("left") and supplied(left, enabled)
            either = first or ok("right") and supplied(right, enabled)
            i = either or not proved and "I" in enabled
            table[enabled] = {"pinned": ok("pinned") and h and first,
                              "free": ok("free") and ok("any_I") and h and i
                              and supplied(extra, enabled),
                              "longer": ok("longer") and h and first and supplied("ABC", enabled)}

        # Evaluate the Boolean specification directly on every assignment.
        # Remove one member at a time to test minimality, independently of
        # any operations on sufficient sets or hitting sets in the solver.
        def satisfied(allowed):
            return any(table[allowed].values())

        def boundary(predicate):
            return {s for s in assignments if predicate(s)
                    and all(not predicate(s - {x}) for x in s)}

        view = generated(left, right, extra, failed)
        order = list(view["claims"])
        report = explain(view, order, set(), "T", [], [], 10000)
        self.assertTrue(report["complete"])
        self.assertEqual(report["claims"]["I"].get("open_assumption", False), not proved)
        self.assertEqual(set(map(frozenset, report["minimal_inputs"])), boundary(satisfied))
        self.assertEqual(set(map(frozenset, report["minimal_cuts"])),
                         boundary(lambda losses: not satisfied(names - losses)))
        for enabled, expected in table.items():
            direct = explain(view, order, set(), "T", names - enabled, [], 10000)
            self.assertEqual(bool(direct["minimal_inputs"]), satisfied(enabled))
            for eid, ok_now in expected.items():
                inputs = report["claims"]["T"]["records"][eid]["inputs"]
                self.assertEqual(any(set(row) <= enabled for row in inputs), ok_now)
                self.assertEqual(bool(direct["claims"]["T"]["records"][eid]["inputs"]), ok_now)

    def test_every_enabled_subset_on_512_dags(self):
        for left, right, extra in product(subsets("ABC"), repeat=3):
            self.check_specification(left, right, extra)

    def test_failed_support_supposes_the_premise_on_every_withdrawal(self):
        records = ["input_A", "left", "right", "any_I", "pinned"]
        for failed in subsets(records):
            for left, right in product(subsets("AB"), repeat=2):
                for extra in [frozenset(), frozenset("B")]:
                    with self.subTest(failed=sorted(failed), left=sorted(left), right=sorted(right),
                                      extra=sorted(extra)):
                        self.check_specification(left, right, extra, failed)

    def test_unresolved_pins_rejected(self):
        view = generated([], [], [])
        view["claims"]["T"]["evidence"]["pinned"]["requires"] = ["missing"]
        with self.assertRaisesRegex(ValueError, "unresolved"):
            explain(view, list(view["claims"]), set(), "T", [], [], 10000)


class SupportJournalTests(unittest.TestCase):
    def setUp(self):
        project = tempfile.TemporaryDirectory()
        self.addCleanup(project.cleanup)
        self.root = Path(project.name)
        self.ledger = rs.Ledger(self.root)
        self.ledger.initialize()
        for name in ["proof.md", "report.md", "input.md", "table.txt"]:
            (self.root / name).write_text(name, encoding="utf-8")

    def record(self, event):
        return self.ledger.record(event)["event_id"]

    def upgrade(self):
        self.ledger.migrate(apply_change=True, expect_preview=self.ledger.migrate())

    def call(self, *args, exit_code=0, human=False):
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        out, err = StringIO(), StringIO()
        command = ["--root", str(self.root)]
        if not human:
            command.append("--json")
        with redirect_stdout(out), redirect_stderr(err), \
                patch.object(rs.Ledger, "lock", side_effect=AssertionError("unexpected write lock")):
            code = rs.main([*command, "alternatives", "--goal", "T", *args])
        self.assertEqual(code, exit_code, err.getvalue())
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()})
        if code == 2:
            self.assertEqual(out.getvalue(), "")
            return err.getvalue()
        return out.getvalue() if human else json.loads(out.getvalue())

    def diamond(self):
        self.upgrade()
        for name in "HAKB":
            self.record(claim(name))
        ids = {}
        for name in "AKB":
            self.record(claim("L" + name, name))
            ids[name] = self.record(proof("L" + name, requires=[]))
        self.record(claim("T", "H"))
        p = self.record(proof("T", requires=[ids["A"], ids["K"]]))
        q = self.record(proof("T", requires=[ids["B"]]))
        return p, q, ids

    def test_roadmap_diamond(self):
        p, q, ids = self.diamond()
        initial = self.call()
        self.assertEqual(initial["minimal_inputs"], [["B", "H"], ["A", "H", "K"]])
        self.assertEqual(initial["minimal_cuts"], [["H"], ["A", "B"], ["B", "K"]])
        self.assertEqual(initial["claims"]["T"]["records"][p]["requires"], [ids["A"], ids["K"]])
        after = self.call("--withdraw", "K")
        self.assertEqual(after["minimal_inputs"], [["B", "H"]])
        self.assertEqual(after["claims"]["T"]["records"][q]["inputs"], [["B", "H"]])
        self.assertIn(f"unavailable exact evidence {ids['K']}",
                      after["claims"]["T"]["records"][p]["blockers"])
        self.assertEqual(after["minimal_cuts"], [["B"], ["H"]])
        for options in [("--withdraw", "H"), ("--withdraw", "K", "--withdraw", "B")]:
            result = self.call(*options)
            self.assertEqual(result["minimal_inputs"], [])
            self.assertEqual(result["minimal_cuts"], [[]])
        text = self.call("--withdraw-evidence", ids["K"], human=True)
        self.assertIn(p + " proof: none", text)
        self.assertIn(q + " proof: {B, H}", text)
        self.assertIn("withdrawn evidence", text)
        self.assertEqual(self.call(), initial)

    def test_stale_review_and_retracted_exact_input_never_replaced(self):
        self.upgrade()
        self.record(claim("A"))
        self.record(claim("T"))
        pinned = self.record(proof("A", "input.md", requires=[]))
        other = self.record(proof("A", requires=[]))
        submitted = self.record(proof("T", requires=[pinned]))
        alternate = self.record(proof("T", requires=[other]))
        rid = self.record(review(pinned, "conditional"))
        (self.root / "report.md").unlink()
        after = self.call(exit_code=1)
        self.assertTrue(after["complete"])
        self.assertIn(f"conditional review {rid}", after["claims"]["A"]["records"][pinned]["blockers"])
        self.assertEqual(after["claims"]["T"]["records"][submitted]["inputs"], [])
        self.assertEqual(after["claims"]["T"]["records"][alternate]["inputs"], [[]])
        self.assertEqual(after["minimal_cuts"], [])
        self.record(proposal("retract", target=pinned, reason="Invalid inference"))
        result = self.call()
        self.assertEqual(result["minimal_inputs"], [[]])
        self.assertIn(f"inactive evidence {pinned}", result["claims"]["T"]["records"][submitted]["blockers"])
        self.assertEqual(self.call("--withdraw-evidence", other)["minimal_inputs"], [])

    def test_stale_artifact_and_live_adverse_record_are_distinct(self):
        self.upgrade()
        self.record(claim("A"))
        self.record(claim("T", "A"))
        p = self.record(proof("A", "input.md", requires=[]))
        self.record(proof("T", requires=[]))
        path = self.root / "input.md"
        path.write_text("changed")
        stale = self.call(exit_code=1)
        self.assertEqual(stale["minimal_inputs"], [["A"]])
        self.assertEqual(stale["claims"]["A"]["recorded_status"], "stale")
        self.assertTrue(stale["claims"]["A"]["open_assumption"])
        self.assertEqual(stale["claims"]["A"]["unavailable_support"], [p])
        self.assertTrue(stale["claims"]["A"]["records"][p]["blockers"])
        path.write_text("input.md")
        witness = self.record(proposal("evidence", claim="A", kind="counterexample",
                                       summary="Witness", hypothesis_check="All assumptions",
                                       artifacts=[{"path": "input.md"}]))
        disputed = self.call()
        self.assertEqual(disputed["minimal_inputs"], [])
        self.assertIn("counterexample record " + witness, disputed["claims"]["A"]["blockers"])
        self.call("--withdraw-evidence", witness, exit_code=2)
        self.record(review(witness, "conditional"))
        self.assertEqual(self.call()["minimal_inputs"], [])
        self.record(review(witness, "fail"))
        self.assertEqual(self.call()["minimal_inputs"], [[]])

    def test_unavailable_support_leaves_the_premise_open(self):
        self.upgrade()
        self.record(claim("A"))
        self.record(claim("T", "A"))
        p = self.record(proof("A", requires=[]))
        pinned = self.record(proof("T", requires=[p]))
        free = self.record(proof("T", requires=[]))
        self.assertEqual(self.call()["minimal_inputs"], [[]])
        supposed = self.call("--withdraw-evidence", p)
        self.assertEqual(supposed["minimal_inputs"], [["A"]])
        self.assertEqual(supposed["claims"]["A"]["unavailable_support"], [p])
        self.assertEqual(supposed["claims"]["T"]["records"][pinned]["inputs"], [])
        rid = self.record(review(p, "fail"))
        failed = self.call()
        self.assertEqual(failed["minimal_inputs"], [["A"]])
        self.assertEqual(failed["minimal_cuts"], [["A"]])
        self.assertIn(f"fail review {rid}", failed["claims"]["A"]["records"][p]["blockers"])
        self.assertEqual(failed["claims"]["T"]["records"][free]["inputs"], [["A"]])
        self.assertIn(f"unavailable exact evidence {p}",
                      failed["claims"]["T"]["records"][pinned]["blockers"])
        text = self.call(human=True)
        self.assertIn(f"Open assumptions despite recorded support: A ({p} unavailable)", text)
        self.assertIn(f"A r1 (open assumption, unavailable support {p}): {{A}}", text)
        self.assertIn(f"  {p} proof: none (fail review {rid})", text)
        lost = self.call("--withdraw", "A")
        self.assertEqual(lost["minimal_inputs"], [])
        self.assertNotIn("open_assumption", lost["claims"]["A"])

    def test_same_claim_computation_supplies_only_a_bridge(self):
        self.upgrade()
        self.record(claim("A"))
        self.record(claim("T", "A"))
        check = self.record(computation("A", artifacts=[{"path": "table.txt"}]))
        self.record(proof("T", requires=[check], coverage="Finite range argument"))
        self.assertEqual(self.call()["minimal_inputs"], [["A"]])
        bridge = self.record(proof("A", requires=[check], coverage="All residues tested"))
        report = self.call()
        self.assertEqual(report["minimal_inputs"], [[]])
        self.assertIn("coverage", report["claims"]["A"]["records"][bridge])
        blocked = self.call("--withdraw-evidence", check)
        self.assertEqual(blocked["minimal_inputs"], [])
        self.assertEqual(blocked["claims"]["A"]["records"][bridge]["inputs"], [])

    def test_joint_alternatives_and_budget_on_cross_product(self):
        self.upgrade()
        for key in "ABCD":
            self.record(claim(key))
            self.record(claim("L" + key, key))
        for name, pair in [("X", "AB"), ("Y", "CD")]:
            self.record(claim(name))
            for key in pair:
                supplier = self.record(proof("L" + key, requires=[]))
                self.record(proof(name, requires=[supplier]))
        self.record(claim("T", "X", "Y"))
        p = self.record(proof("T", requires=[]))
        expected = [["A", "C"], ["A", "D"], ["B", "C"], ["B", "D"]]
        result = self.call()
        self.assertEqual(result["claims"]["T"]["records"][p]["inputs"], expected)
        self.assertEqual(result["minimal_inputs"], expected)
        self.assertEqual(result["minimal_cuts"], [["A", "B"], ["C", "D"]])
        self.assertEqual(self.call("--withdraw", "C")["minimal_inputs"], [["A", "D"], ["B", "D"]])
        partial = self.call("--limit", "60", exit_code=1)
        self.assertFalse(partial["complete"])
        self.assertIsNone(partial["minimal_cuts"])

    def test_source_can_supply_a_claim_but_cannot_replace_an_exact_proof(self):
        self.upgrade()
        self.record(claim("A"))
        self.record(claim("T", "A"))
        p = self.record(proof("A", requires=[]))
        self.record(proposal("evidence", claim="A", kind="source", summary="Prior theorem",
                             artifacts=[{"path": "input.md"}], identifier="Theorem A",
                             version="1", locator="Section 2", translation="Same statement"))
        self.record(proof("T", requires=[p]))
        self.record(review(p, "fail"))
        result = self.call()
        self.assertEqual(result["claims"]["A"]["inputs"], [[]])
        self.assertEqual(result["minimal_inputs"], [])
        self.record(proof("T", requires=[]))
        self.assertEqual(self.call()["minimal_inputs"], [[]])

    def test_unresolved_and_truncated_results_are_not_clearances(self):
        self.diamond()
        result = self.call("--limit", "3", exit_code=1)
        self.assertFalse(result["complete"])
        self.assertIsNone(result["minimal_cuts"])
        self.assertIsNone(result["minimal_inputs"])
        self.assertIn("INCOMPLETE", self.call("--limit", "1", human=True, exit_code=1))
        for args in [("--limit", "0"), ("--limit", "50001"), ("--withdraw", "T"),
                     ("--withdraw", "Z"), ("--goal", "Z"), ("--withdraw-evidence", "E999999")]:
            self.call(*args, exit_code=2)

    def test_v1_and_legacy_proof_in_v2(self):
        self.record(claim("T"))
        old = self.record(proof("T"))
        self.assertIn("recorded-evidence-v2", self.call(exit_code=2))
        self.upgrade()
        new = self.record(proof("T", requires=[]))
        result = self.call(exit_code=1)
        self.assertFalse(result["complete"])
        self.assertEqual(result["legacy_proofs"], [old])
        self.assertIsNone(result["minimal_cuts"])
        self.assertEqual(result["claims"]["T"]["records"][new]["inputs"], [[]])

    def test_edited_contract_and_changed_revision_block_proofs(self):
        self.upgrade()
        self.record(claim("A", statement_artifact=dict(path="input.md", locator="A")))
        self.record(claim("T", "A"))
        self.record(proof("T", requires=[]))
        self.assertEqual(self.call()["minimal_inputs"], [["A"]])
        (self.root / "input.md").write_text("different")
        self.assertEqual(self.call(exit_code=1)["minimal_inputs"], [])
        self.record(claim("A", reason="New version"))
        self.assertEqual(self.call(exit_code=1)["minimal_inputs"], [])

    def test_cycle_rejected_and_route_scores_unchanged(self):
        self.diamond()
        self.record(proposal("route", id="R", claim="K", gain=2, cost=2,
                             mechanism="extend", question="When?", discriminator="At zero",
                             prerequisites=[], success="Extension", failure="No extension"))
        state = self.ledger.read()
        before = rs.next_routes(state, rs.project(self.root, state), "T")
        self.assertEqual(before[0]["score"], 2)
        self.call("--withdraw", "K")
        self.assertEqual(rs.next_routes(state, rs.project(self.root, state), "T"), before)
        with self.assertRaisesRegex(rs.LedgerError, "circular"):
            self.record(claim("K", "T", reason="Cycle"))
