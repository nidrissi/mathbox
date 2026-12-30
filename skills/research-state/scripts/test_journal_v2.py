"""Exercise the changeover, preview guards and exact proof paths in temporary projects."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from research_state import (Ledger, LedgerError, V1, V2, digest, file_hash, head,
                            main, next_routes, pin_impact, project, receipt, topological)


def proposal(event, **payload):
    return {"type": event, "actor": "researcher", "payload": payload}


def claim(cid="A", *deps, **changes):
    return proposal("claim", id=cid, statement=f"Exact statement {cid}", hypotheses=[],
                    regime="integers", level="lemma", dependencies=list(deps), **changes)


def proof(cid="A", path="proof.md", **fields):
    return proposal("evidence", claim=cid, kind="proof", summary="Parity argument",
                    artifacts=[{"path": path}], **fields)


def computation(cid="A", **fields):
    return proposal("evidence", claim=cid, kind="computation", summary="Finite residue check",
                    assertion="The product is even", bounds="n=0 through 20",
                    non_claims=["No larger arguments checked"], **fields)


def review(target, outcome):
    return dict(proposal("review", evidence=target, outcome=outcome, independent=True,
                         summary="Checked the indicated argument", artifact={"path": "report.md"}),
                actor="reviewer")


def result(**fields):
    return proposal("run-result", run="X", outcome="succeeded", reason="Identified a lemma",
                    next_question="Can it be extended?", result_revision="rev2", **fields)


class JournalTests(unittest.TestCase):
    def setUp(self):
        project_dir = tempfile.TemporaryDirectory()
        self.addCleanup(project_dir.cleanup)
        self.root = Path(project_dir.name)
        self.ledger = Ledger(self.root)
        self.ledger.initialize()
        self.config = self.ledger.base / "config.json"
        for path in ("proof.md", "report.md", "lemma.md", "bridge.md", "table.txt"):
            (self.root / path).write_text(f"Original {path}\n", encoding="utf-8")

    def post(self, event):
        return self.ledger.record(event)["event_id"]

    def save(self, path, value):
        file = self.root / path
        file.write_text(json.dumps(value), encoding="utf-8")
        return str(file)

    def cli(self, *args, error=None):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(["--root", str(self.root), "--json", *args])
        self.assertEqual(code, 2 if error else 0, err.getvalue())
        if error:
            self.assertRegex(err.getvalue(), error)
            self.assertEqual(out.getvalue(), "")
        else:
            return json.loads(out.getvalue())

    def view(self):
        return project(self.root, self.ledger.read())["claims"]

    def upgrade(self):
        report = self.ledger.migrate()
        self.ledger.migrate(apply_change=True, expect_preview=report)
        return report

    def launch(self, *, goal="A", target="A"):
        route = self.post(proposal("route", id="R", claim=goal, resolves=[target],
                                   mechanism="parity", question="Which residues occur?",
                                   discriminator="Check the parity classes", prerequisites=[],
                                   success="Both classes covered", failure="Counterexample",
                                   gain=3, cost=1))
        program = self.post(proposal("program", id="P", goal=goal, objective="Settle the target",
                                     base_event=route, base_revision="rev1"))
        return proposal("route-run", id="X", route="R", program="P", executor="worker",
                        work_scope=["derive a lemma"], base_event=program, base_revision="rev1")

    def test_direct_and_deferred_pins_cannot_use_existing_checkpoints(self):
        name = ".mathbox-timeline/s1234567890abcdef-1.json"
        (self.root / name).parent.mkdir()
        self.save(name, {"outcome": "A proof was proposed."})
        original_open = Path.open

        def guarded(path, *args, **kwargs):
            self.assertNotIn(".mathbox-timeline", path.parts)
            return original_open(path, *args, **kwargs)

        with patch.object(Path, "open", guarded):
            alias = self.root / "packet.json"
            alias.symlink_to(self.root / name)
            for path in (str(self.root / name), str(alias)):
                for args in (["record", path], ["record-batch", path], ["ingest", path],
                             ["migrate", "--apply", "--expect-preview", path]):
                    with self.subTest(args=args):
                        self.cli(*args, error="timeline")
            for version in (1, 2):
                if version == 2:
                    self.upgrade()
                fields = {"requires": []} if version == 2 else {}
                packet = {"format": f"mathbox-deferred-v{version}", "base": head(self.ledger.read()),
                          "artifacts": [], "index_append": None, "proposals": [claim(), proof(**fields)]}
                preview = self.ledger.ingest(packet, dry_run=True, report=True)
                self.assertEqual(len(preview["events"]), 2)
                packet["proposals"][1] = proof(path=name, **fields)
                for operation, request in ((self.ledger.ingest, packet),
                                           (self.ledger.record_many, packet["proposals"])):
                    for options in ({"dry_run": True}, {"expect_preview": preview}, {}):
                        with self.subTest(version=version, operation=operation.__name__, options=list(options)):
                            with self.assertRaisesRegex(LedgerError, "timeline"):
                                operation(request, **options)
                            self.assertFalse(self.ledger.read()["events"])
                with self.assertRaisesRegex(LedgerError, "timeline"):
                    self.post(claim(statement_artifact={"path": name, "locator": "claim"}))

    def test_changeover_compares_before_config_only_commit(self):
        config = self.ledger.config()
        config["deferred"] = {"artifact_roots": ["notes"]}
        self.save(self.config, config)
        self.post(claim())
        self.post(claim("B", "A"))
        positive = self.post(proof())
        negative = self.post(proposal("evidence", claim="A", kind="counterexample",
                                      summary="Witness", hypothesis_check="All hypotheses",
                                      artifacts=[{"path": "lemma.md"}]))
        rid = self.post(review(positive, "conditional"))
        pin = {"event": positive, "slot": "artifacts/0", "path": "proof.md",
               "sha256": file_hash(self.root / "proof.md")}
        (self.root / "proof.md").rename(self.root / "archive.md")
        self.post(proposal("artifact-relocation", destination={"path": "archive.md"},
                           pins=[pin], reason="Archive the argument unchanged"))
        self.launch(goal="B")
        (self.root / "report.md").unlink()
        original = {p: p.read_bytes() for p in self.ledger.events.iterdir()}
        old_config = self.config.read_bytes()
        with patch.object(Ledger, "lock", side_effect=AssertionError("read-only comparison")):
            report = self.cli("migrate")
        self.assertEqual(self.config.read_bytes(), old_config)
        self.assertEqual(report[V1], report[V2])
        self.assertEqual(report[V2]["disputes"], ["A"])
        self.assertIn(negative, report[V2]["claims"]["A"]["evidence"])
        self.assertEqual(report[V2]["reviews"][rid]["evidence"], positive)
        self.assertEqual(report[V2]["issues"][0]["event"], rid)
        self.assertEqual(report[V2]["relocations"][0]["verification"], "verified")
        self.assertTrue(report[V2]["routes"]["R"]["ready"])
        self.cli("migrate", "--apply", error="expect-preview")
        self.cli("migrate", "--apply", "--expect-preview", self.save("compare.json", report))
        self.assertEqual(self.ledger.config()["projection"],
                         {"semantics": V2, "legacy_head": report["base"]})
        self.assertEqual(self.ledger.config()["deferred"], config["deferred"])
        self.assertEqual({p: p.read_bytes() for p in self.ledger.events.iterdir()}, original)
        self.assertEqual(self.view()["A"]["status"], "disputed")
        self.cli("migrate", error="already using")

    def test_migration_guard_refuses_head_config_and_freshness_changes(self):
        self.post(claim())
        self.post(proof())
        report = self.ledger.migrate()
        (self.root / "proof.md").write_text("Edited after comparison")
        with self.assertRaisesRegex(LedgerError, "stale migration"):
            self.ledger.migrate(apply_change=True, expect_preview=report)
        report = self.ledger.migrate()
        self.save(self.config, dict(self.ledger.config(), deferred={}))
        with self.assertRaisesRegex(LedgerError, "stale migration"):
            self.ledger.migrate(apply_change=True, expect_preview=report)
        report = self.ledger.migrate()
        self.post(claim("B"))
        with self.assertRaisesRegex(LedgerError, "stale migration"):
            self.ledger.migrate(apply_change=True, expect_preview=report)
        self.assertEqual(self.ledger.read()["semantics"], V1)

    def test_boundary_validated_and_old_unknown_fields_inert(self):
        self.post(claim())
        eid = self.post(proof())
        path = self.ledger.events / "000002.json"
        raw = json.loads(path.read_text())
        raw["payload"].update(requires=["E099999"], coverage="Unknown metadata",
                              manifest={"path": "untracked"}, blocked_by_evidence=True)
        del raw["sha256"]
        raw["sha256"] = digest(raw)
        self.save(path, raw)
        self.upgrade()
        self.assertEqual(self.view()["A"]["status"], "proof-recorded")
        self.assertFalse({"coverage", "requires", "blocked_by_evidence"} &
                         self.view()["A"]["evidence"][eid].keys())
        self.assertEqual(self.ledger.read()["evidence"][eid], raw)
        self.post(proof(requires=[]))
        config = self.ledger.config()
        config["projection"]["legacy_head"]["event_sha256"] = "f" * 64
        self.save(self.config, config)
        with self.assertRaisesRegex(LedgerError, "migration boundary|legacy head"):
            self.ledger.read()
        for semantics in (V1, "future-format"):
            self.save(self.config, {"schema_version": 1, "projection": {"semantics": semantics}})
            with self.assertRaisesRegex(LedgerError, "semantics"):
                self.ledger.read()

    def test_record_guard_catches_stale_head_before_any_prefix(self):
        self.post(claim())
        plan = self.save("plan.json", [claim("B"), proof()])
        preview = self.cli("record-batch", plan, "--dry-run")
        self.assertEqual(preview["base"], head(self.ledger.read()))
        self.assertEqual(preview["bindings"], {"proof.md": file_hash(self.root / "proof.md")})
        self.post(claim("A", reason="Stronger divisibility"))
        with patch.object(Ledger, "write_event", side_effect=AssertionError("unexpected prefix")):
            self.cli("record-batch", plan, "--expect-preview", self.save("preview.json", preview),
                     error="ledger head")
        self.assertEqual(set(self.view()), {"A"})

    def test_guard_does_not_trust_a_changed_pin_request_or_preview(self):
        batch = [claim(), proof()]
        path = self.save("batch.json", batch)
        report = self.cli("record-batch", path, "--dry-run")
        self.assertEqual(report["base"], {"event_id": None, "event_sha256": None})
        saved = self.save("preview.json", report)
        (self.root / "proof.md").write_text("Substitute")
        self.cli("record-batch", path, "--expect-preview", saved, error="bindings")
        self.assertEqual(self.view(), {})
        current = self.cli("record-batch", path, "--dry-run")
        saved = self.save("preview.json", current)
        batch[1]["actor"] = "someone else"
        self.cli("record-batch", self.save("edited.json", batch), "--expect-preview", saved,
                 error="request changed")
        current["events"][0]["payload"]["statement"] = "Changed in receipt"
        self.cli("record-batch", path, "--expect-preview", self.save("edited.json", current),
                 error="prepared events")
        self.cli("record-batch", path, "--expect-preview", self.save("edited.json", None),
                 error="preview object")
        self.assertEqual(self.view(), {})
        self.cli("record-batch", path, "--expect-preview", saved)
        self.assertEqual(self.view()["A"]["status"], "proof-recorded")

    def test_guard_detects_same_head_migration_and_runs_inside_lock(self):
        path = self.save("claim.json", claim())
        preview = self.save("preview.json", self.cli("record", path, "--dry-run"))
        self.upgrade()
        self.cli("record", path, "--expect-preview", preview, error="semantics")
        preview = self.save("preview.json", self.cli("record", path, "--dry-run"))
        prepare = self.ledger.prepare_guarded

        def guarded(*args, **kwargs):
            self.assertTrue((self.ledger.base / "write.lock").is_dir())
            return prepare(*args, **kwargs)

        with patch.object(Ledger, "prepare_guarded", side_effect=guarded):
            recorded = self.cli("record", path, "--expect-preview", preview)
        self.assertEqual(recorded["event_id"], "E000001")
        self.assertEqual(recorded["semantics"], V2)

    def test_preview_includes_resolved_statement_and_transitive_archived_inputs(self):
        self.post(claim(statement_artifact={"path": "lemma.md", "locator": "Statement"}))
        existing = self.post(proof())
        (self.root / "proof.md").rename(self.root / "archive.md")
        self.post(proposal("artifact-relocation", destination={"path": "archive.md"},
                           pins=[{"event": existing, "slot": "artifacts/0", "path": "proof.md",
                                  "sha256": file_hash(self.root / "archive.md")}],
                           reason="Archive the argument unchanged"))
        self.upgrade()
        self.post(claim("B"))
        bridge = self.post(proof("B", "bridge.md", requires=[existing]))
        request = review(bridge, "pass")
        preview = self.ledger.record(request, dry_run=True, report=True)
        expected = {"archive.md", "bridge.md", "report.md", "lemma.md"}
        self.assertEqual(preview["bindings"], {path: file_hash(self.root / path) for path in expected})
        (self.root / "archive.md").write_text("Wrong bytes")
        with self.assertRaisesRegex(LedgerError, "stale proof input"):
            self.ledger.record(request, expect_preview=preview)
        self.assertEqual(self.ledger.read()["reviews"], {})

    def test_guarded_packet_checks_whole_index_even_when_tail_matches(self):
        self.save(self.config, dict(self.ledger.config(), deferred={"index_files": ["index.md"]}))
        index = self.root / "index.md"
        index.write_text("Old introduction\nLast item\n")
        packet = {"format": "mathbox-deferred-v1", "base": head(self.ledger.read()),
                  "index_append": {"path": "index.md", "expected_tail": "Last item\n",
                                   "content": "New item\n"},
                  "artifacts": [], "proposals": [claim()]}
        preview = self.ledger.ingest(packet, dry_run=True, report=True)
        index.write_text("New introduction\nLast item\n")
        with self.assertRaisesRegex(LedgerError, "bindings changed"):
            self.ledger.ingest(packet, expect_preview=preview)
        self.assertEqual(index.read_text(), "New introduction\nLast item\n")
        self.assertEqual(self.ledger.read()["events"], {})

    def test_v2_packet_aliases_and_guard_before_staged_writes(self):
        self.post(claim())
        self.save(self.config, dict(self.ledger.config(), deferred={"artifact_roots": ["notes"]}))
        packet = {"format": "mathbox-deferred-v1", "base": head(self.ledger.read()),
                  "index_append": None,
                  "artifacts": [{"path": "notes/proof.md", "content": "The bridge."}],
                  "proposals": [dict(computation(artifacts=[{"path": "table.txt"}]), alias="finite"),
                                proof("A", "notes/proof.md", requires=[{"$event": "finite"}],
                                      coverage="The table exhausts the declared interval.")]}
        self.upgrade()
        with self.assertRaisesRegex(LedgerError, "deferred-v2"):
            self.ledger.ingest(packet)
        packet["format"] = "mathbox-deferred-v2"
        path = self.save("packet.json", packet)
        preview = self.save("preview.json", self.cli("ingest", path, "--dry-run"))
        (self.root / "table.txt").write_text("Unexpected bytes")
        self.cli("ingest", path, "--expect-preview", preview, error="bindings")
        self.assertFalse((self.root / "notes").exists())
        self.assertEqual(len(self.ledger.read()["events"]), 1)
        preview = self.save("preview.json", self.cli("ingest", path, "--dry-run"))
        self.cli("ingest", path, "--expect-preview", preview)
        self.assertEqual(self.view()["A"]["evidence"]["E000003"]["requires"], ["E000002"])

    def test_inherited_premises_remain_mandatory_until_revision_and_revalidation(self):
        self.post(claim())
        self.post(claim("B", "A"))
        inherited = self.post(proof("B"))
        self.upgrade()
        direct = self.post(proof("B", requires=[]))
        current = self.view()["B"]
        self.assertEqual(current["status"], "conditional")
        self.assertEqual(current["blocked_by"], ["A"])
        for eid in (inherited, direct):
            self.assertEqual(current["evidence"][eid]["snapshot"], {"A": 1, "B": 1})
        self.post(claim("B", reason="Remove the redundant premise after comparing contracts"))
        self.assertEqual(self.view()["B"]["status"], "stale")
        self.post(proof("B", requires=[], supersedes=[inherited, direct]))
        self.assertEqual(self.view()["B"]["status"], "proof-recorded")

    def test_alternate_proof_cannot_substitute_for_an_exact_input(self):
        self.upgrade()
        for name in "ABC":
            self.post(claim(name))
        first = self.post(proof("A", "lemma.md", requires=[]))
        self.post(proof("A", requires=[]))
        via = self.post(proof("B", "bridge.md", requires=[first]))
        direct = self.post(proof("B", requires=[]))
        consumer = self.post(proof("C", requires=[via]))
        self.assertEqual(self.view()["C"]["status"], "proof-recorded")
        (self.root / "lemma.md").write_text("A different argument")
        view = self.view()
        self.assertEqual(view["A"]["status"], "proof-recorded")
        self.assertEqual(view["B"]["status"], "proof-recorded")
        self.assertEqual(view["B"]["dependencies"], [])
        self.assertEqual(view["B"]["evidence"][direct]["blocked_by_evidence"], [])
        self.assertEqual(view["B"]["evidence"][via]["blocked_by_evidence"], [first])
        self.assertEqual(view["C"]["status"], "conditional")
        self.assertEqual(view["C"]["evidence"][consumer]["blocked_by_evidence"], [via])
        self.assertEqual(pin_impact(self.ledger.read(), "lemma.md")["dependent_claims"], ["B", "C"])
        with self.assertRaisesRegex(LedgerError, "stale proof input"):
            self.post(proof("B", requires=[first]))
        with self.assertRaisesRegex(LedgerError, "stale proof input"):
            self.post(review(consumer, "pass"))
        self.post(proof("A", "lemma.md", requires=[], supersedes=[first]))
        self.assertEqual(self.view()["B"]["evidence"][via]["blocked_by_evidence"], [first])
        self.post(claim("A", reason="New statement"))
        self.assertEqual(self.view()["B"]["status"], "proof-recorded")
        self.assertEqual(self.view()["B"]["evidence"][direct]["issues"], [])

    def test_live_challenges_survive_an_independent_argument(self):
        self.upgrade()
        self.post(claim())
        self.post(claim("B"))
        one = self.post(proof(requires=[]))
        other = self.post(proof("A", "lemma.md", requires=[]))
        self.post(proof("B", "bridge.md", requires=[one]))
        self.post(review(one, "pass"))
        failed = self.post(review(one, "fail"))
        self.assertEqual(self.view()["A"]["review"], "conflicting-reviews-recorded")
        (self.root / "report.md").unlink()
        current = self.view()
        self.assertEqual(current["A"]["review"], "failed-review-recorded")
        self.assertEqual(current["A"]["status"], "proof-recorded")
        self.assertEqual(current["B"]["status"], "conditional")
        self.assertTrue(current["A"]["reviews"][failed]["issues"])
        self.post(proof("B", requires=[other]))
        self.assertEqual(self.view()["B"]["status"], "proof-recorded")
        witness = self.post(proposal("evidence", claim="A", kind="counterexample",
                                     summary="Check witness", hypothesis_check="All hypotheses",
                                     artifacts=[{"path": "table.txt"}]))
        self.assertEqual(self.view()["A"]["status"], "disputed")
        self.assertEqual(self.view()["B"]["status"], "conditional")
        with self.assertRaisesRegex(LedgerError, "same evidence kind"):
            self.post(proof(requires=[], supersedes=[witness]))
        with self.assertRaisesRegex(LedgerError, "counterexample"):
            self.post(proof("B", requires=[witness]))
        self.post(proposal("retract", target=witness, reason="Invalid input domain"))
        self.assertEqual(self.view()["B"]["status"], "proof-recorded")

    def test_computation_bridge_can_fail_without_losing_direct_proof(self):
        self.upgrade()
        self.post(claim())
        self.post(claim("B", "A"))
        finite = self.post(computation(artifacts=[{"path": "table.txt"}]))
        self.post(proof("B", requires=[]))
        self.assertEqual(self.view()["A"]["status"], "computation-recorded")
        self.assertEqual(self.view()["B"]["status"], "conditional")
        for fields in ({"requires": [finite]}, {"requires": [finite], "coverage": " "},
                       {"requires": [], "coverage": "No computation"}):
            with self.assertRaisesRegex(LedgerError, "coverage"):
                self.post(proof(**fields))
        bridge = self.post(proof("A", "bridge.md", requires=[finite],
                                 coverage="Each integer in the stated interval is represented once."))
        self.assertEqual(self.view()["B"]["status"], "proof-recorded")
        challenge = self.post(review(finite, "conditional"))
        self.assertEqual(self.view()["B"]["status"], "conditional")
        self.post(proposal("retract", target=challenge, reason="Range check supplied"))
        self.assertEqual(self.view()["B"]["status"], "proof-recorded")
        (self.root / "table.txt").write_text("Changed output")
        self.assertEqual(self.view()["A"]["status"], "conditional")
        self.post(proof(requires=[]))
        self.assertEqual(self.view()["B"]["status"], "proof-recorded")
        self.assertEqual(self.view()["A"]["evidence"][bridge]["blocked_by_evidence"], [finite])
        self.post(proposal("retract", target=finite, reason="Discard the invalid run"))
        self.assertEqual(self.view()["A"]["evidence"][bridge]["blocked_by_evidence"], [finite])

    def test_claim_and_proof_edges_cannot_introduce_circular_support(self):
        self.upgrade()
        self.post(claim())
        self.post(claim("B"))
        self.post(claim("C", "A"))
        direct = self.post(proof(requires=[]))
        via = self.post(proof("B", requires=[direct]))
        mixed = self.post(proof("C", requires=[]))
        for candidate in (proof(requires=[direct]), proof(requires=[via]),
                          proof(requires=[mixed]), claim("A", "B", reason="Reverse premise")):
            with self.assertRaisesRegex(LedgerError, "circular"):
                self.post(candidate)
        for candidate in (proof(), proof(requires=["E099999"]), proof(requires=[direct, direct])):
            with self.assertRaisesRegex(LedgerError, "requires"):
                self.post(candidate)
        self.assertEqual(len(self.ledger.read()["events"]), 6)

    def test_disputed_computation_blocks_both_own_and_other_claim_bridges(self):
        self.upgrade()
        self.post(claim())
        self.post(claim("B"))
        finite = self.post(computation(artifacts=[{"path": "table.txt"}]))
        inputs = {"requires": [finite], "coverage": "The finite table exhausts the stated domain."}
        own = self.post(proof("A", "bridge.md", **inputs))
        other = self.post(proof("B", **inputs))
        rid = self.post(review(own, "pass"))
        self.assertEqual(self.view()["A"]["review"], "independent-pass-recorded")
        witness = self.post(proposal("evidence", claim="A", kind="counterexample",
                                     summary="Check witness", hypothesis_check="All hypotheses",
                                     artifacts=[{"path": "lemma.md"}]))
        view = self.view()
        self.assertEqual(view["A"]["status"], "disputed")
        self.assertEqual(view["B"]["status"], "conditional")
        for key, eid in (("A", own), ("B", other)):
            self.assertEqual(view[key]["evidence"][eid]["blocked_by_evidence"], [finite])
        self.assertIn(rid, view["A"]["reviews"])
        self.assertEqual(view["A"]["review"], "no-independent-pass-recorded")
        self.post(proposal("retract", target=witness, reason="Invalid witness"))
        self.assertEqual(self.view()["A"]["review"], "independent-pass-recorded")

    def test_batch_pin_resolutions_are_local_and_final_guard_rehashes(self):
        self.upgrade()
        n = 20
        rows = [claim(f"C{i}") for i in range(n)]
        for i in range(n):
            inputs = [{"$event": f"proof{i-1}"}] if i else []
            rows.append(dict(proof(f"C{i}", requires=inputs), alias=f"proof{i}"))
        with patch("research_state.file_hash", wraps=file_hash) as hashes:
            preview = self.ledger.record_many(rows, dry_run=True, report=True)
            self.assertLessEqual(hashes.call_count, n * 2)

        prepare = self.ledger.prepare_many

        def mutate_after_check(*args):
            events = prepare(*args)
            (self.root / "proof.md").write_text("Edited after prevalidation")
            return events

        for options in ({"expect_preview": preview}, {"dry_run": True}, {}):
            (self.root / "proof.md").write_text("Original proof.md\n")
            with patch.object(self.ledger, "prepare_many", side_effect=mutate_after_check):
                with self.assertRaisesRegex(LedgerError, "artifact changed during batch"):
                    self.ledger.record_many(rows, **options)
            self.assertEqual(self.ledger.read()["events"], {})
        current = self.ledger.record_many(rows, dry_run=True, report=True)
        self.assertNotEqual(current["bindings"], preview["bindings"])

    def test_batch_revalidates_inputs_after_relocation_and_revision(self):
        self.upgrade()
        for name in "ABC":
            self.post(claim(name))
        source = self.post(proof(requires=[]))
        (self.root / "archive.md").write_bytes((self.root / "proof.md").read_bytes())
        relocation = proposal("artifact-relocation", destination={"path": "archive.md"},
                              pins=[{"event": source, "slot": "artifacts/0", "path": "proof.md",
                                     "sha256": file_hash(self.root / "proof.md")}], reason="Archive")
        earlier = proof("B", "bridge.md", requires=[source])
        later = proof("C", "lemma.md", requires=[source])
        with patch("research_state.file_hash", wraps=file_hash) as hashes:
            self.ledger.record_many([earlier, relocation, later], dry_run=True)
            # Registration and subsequent resolution must both inspect the archive.
            archived = [c for c in hashes.call_args_list if c.args[0].name == "archive.md"]
            self.assertGreaterEqual(len(archived), 2)
        with self.assertRaisesRegex(LedgerError, "stale proof input"):
            self.ledger.record_many([earlier, claim("A", reason="Revised"), later])
        self.assertEqual(self.view()["B"]["evidence"], {})
        self.post(relocation)
        (self.root / "proof.md").unlink()
        prepare = self.ledger.prepare_event

        def reintroduce_conflicting_original(*args):
            event = prepare(*args)
            if event["payload"]["claim"] == "B":
                (self.root / "proof.md").write_text("Conflicting original")
            return event

        with patch.object(self.ledger, "prepare_event", side_effect=reintroduce_conflicting_original):
            with self.assertRaisesRegex(LedgerError, "relocation original"):
                self.ledger.record_many([earlier, later])
        self.assertEqual(self.view()["B"]["evidence"], {})

    def test_dependency_layers_keep_lexical_order(self):
        parents = {"B": ["E"], "C": ["D"], "D": [], "A": ["B", "C"], "E": [], "F": ["B"]}
        graph = {key: {"dependencies": deps} for key, deps in parents.items()}
        self.assertEqual(topological(graph), ["D", "E", "B", "C", "A", "F"])

    def test_run_links_need_chronology_exact_pins_and_explicit_empty_lists(self):
        self.upgrade()
        self.post(claim())
        unrelated = self.post(proof(requires=[]))
        self.post(self.launch())
        self.post(claim("Restricted"))
        produced = self.post(proof("Restricted", "lemma.md", requires=[]))
        for bad in (result(), result(evidence=["E099999"]),
                    result(evidence=[unrelated], artifacts=[{"path": "proof.md"}]),
                    result(evidence=[produced], artifacts=[{"path": "proof.md"}]),
                    result(evidence=[produced, produced], artifacts=[{"path": "lemma.md"}])):
            with self.assertRaises(LedgerError):
                self.post(bad)
        (self.root / "lemma.md").write_text("Modified after posting")
        with self.assertRaisesRegex(LedgerError, "matching artifact"):
            self.post(result(evidence=[produced], artifacts=[{"path": "lemma.md"}]))
        (self.root / "lemma.md").write_text("Original lemma.md\n")
        terminal = self.post(result(evidence=[produced], artifacts=[{"path": "./lemma.md"}]))
        self.assertEqual(self.ledger.read()["run_evidence"], {terminal: [produced]})
        self.assertEqual(receipt(self.ledger.read()["events"][terminal])["subject"], "X")
        view = self.cli("status")
        self.assertEqual(view["runs"]["X"]["terminal"]["evidence"], [produced])
        self.assertEqual(view["claims"]["A"]["dependencies"], [])
        self.assertEqual(list(view["claims"]["A"]["evidence"]), [unrelated])

    def computation_with_repeated_input(self, artifact="./proof.md"):
        self.post(claim())
        self.post(self.launch())
        source = file_hash(self.root / "proof.md")
        self.save("manifest.json", {
            "schema_version": 2, "claim_id": "A", "run": {"status": "completed", "exit_status": 0},
            "input_artifacts": [{"path": "proof.md", "sha256": source, "sha256_after": source}],
            "outputs": [{"path": "table.txt", "kind": "result", "sha256": file_hash(self.root / "table.txt")}],
            "declared_results": ["table.txt"]})
        return self.post(computation(artifacts=[{"path": artifact}], manifest={"path": "manifest.json"}))

    def test_hard_link_cannot_disguise_a_manifest_input_as_produced_evidence(self):
        self.upgrade()
        (self.root / "alias.txt").hardlink_to(self.root / "proof.md")
        with self.assertRaisesRegex(LedgerError, "same file"):
            self.computation_with_repeated_input("alias.txt")

    def test_run_link_rechecks_input_identity_after_recording_the_computation(self):
        self.upgrade()
        table, source = self.root / "table.txt", self.root / "proof.md"
        table.write_bytes(source.read_bytes())
        eid = self.computation_with_repeated_input()
        table.unlink()
        table.hardlink_to(source)
        with self.assertRaisesRegex(LedgerError, "same file"):
            self.post(result(evidence=[eid], artifacts=[{"path": "table.txt"}]))

    def test_repeated_manifest_input_cannot_suggest_legacy_output(self):
        self.computation_with_repeated_input()
        self.post(result(artifacts=[{"path": "proof.md"}]))
        self.assertEqual(self.cli("handoff", "--goal", "A")["run_evidence"], {})
        self.upgrade()
        self.assertEqual(self.cli("handoff", "--goal", "A")["run_evidence"], {})

    def test_repeated_manifest_input_cannot_establish_v2_output(self):
        self.upgrade()
        eid = self.computation_with_repeated_input()
        with self.assertRaisesRegex(LedgerError, "matching artifact"):
            self.post(result(evidence=[eid], artifacts=[{"path": "proof.md"}]))
        terminal = self.post(result(evidence=[eid], artifacts=[{"path": "./table.txt"}]))
        link = self.cli("handoff", "--goal", "A")["run_evidence"][terminal]
        self.assertEqual(link["relation"], "recorded")
        self.assertEqual([item["event_id"] for item in link["evidence"]], [eid])

    def test_migration_does_not_infer_explicit_links_from_legacy_extension_fields(self):
        self.post(claim())
        self.post(self.launch())
        self.post(proof())
        terminal = self.post(result())
        path = self.ledger.events / (terminal[1:] + ".json")
        old = json.loads(path.read_text())
        old["payload"]["evidence"] = ["E099999"]
        del old["sha256"]
        old["sha256"] = digest(old)
        self.save(path, old)
        self.upgrade()
        self.assertEqual(self.ledger.read()["run_evidence"], {})
        self.assertNotIn("evidence", self.cli("status")["runs"]["X"]["terminal"])

    def test_outdated_target_blocks_start_without_breaking_historical_replay(self):
        self.post(claim())
        self.post(claim("B", "A"))
        run = self.launch(goal="B")
        self.post(claim("B", reason="No longer relies on A"))
        state = self.ledger.read()
        route = next_routes(state, project(self.root, state), "B")[0]
        self.assertEqual(route["outdated_targets"], ["A"])
        self.assertFalse(route["ready"])
        with self.assertRaisesRegex(LedgerError, "outdated route"):
            self.post(run)
        # Older writers allowed this run even after the owner's revision.
        with patch("research_state.outdated_targets", return_value=[]):
            self.post(run)
        report = self.upgrade()
        self.assertFalse(report[V2]["routes"]["R"]["ready"])
        with self.assertRaisesRegex(LedgerError, "outdated route"):
            self.post(dict(run, payload=dict(run["payload"], id="Y")))
        self.post(result(evidence=[]))
        self.assertEqual(self.cli("status")["runs"]["X"]["terminal"]["evidence"], [])

    def test_evidence_specific_keys_and_manifest_types_checked_on_new_writes(self):
        self.post(claim())
        for wrong in (proof(manifest={"path": "ignored"}), proof(bounds="one"),
                      proof(identifier="not-a-source"), proof(hypothesis_check="none"),
                      proof(requires=[]), computation(translation="not a theorem")):
            with self.assertRaisesRegex(LedgerError, "unknown evidence payload fields"):
                self.post(wrong)
        source = file_hash(self.root / "proof.md")
        manifest = {"schema_version": 2, "claim_id": "A",
                    "input_artifacts": [{"path": "proof.md", "sha256": source, "sha256_after": source}],
                    "outputs": [{"path": "table.txt", "kind": "result",
                                 "sha256": file_hash(self.root / "table.txt")}],
                    "declared_results": ["./table.txt"]}
        candidate = computation(manifest={"path": "manifest.json"})
        for code in (False, 0.0, "0"):
            manifest["run"] = {"status": "completed", "exit_status": code}
            self.save("manifest.json", manifest)
            with self.assertRaisesRegex(LedgerError, "zero-exit"):
                self.post(candidate)
        manifest["run"]["exit_status"] = 0
        self.save("manifest.json", manifest)
        finite = self.post(candidate)
        with self.assertRaisesRegex(LedgerError, "same evidence kind"):
            self.post(proof(supersedes=[finite]))
        manifest["outputs"].append(dict(manifest["outputs"][0], path="./table.txt"))
        self.save("manifest.json", manifest)
        with self.assertRaisesRegex(LedgerError, "unique"):
            self.post(candidate)


if __name__ == "__main__":
    unittest.main()
