"""Deferred writes must respect existing pins and any published event prefix."""

from pathlib import Path
import unittest
from unittest.mock import patch

import research_state as rs
import test_research_state as fixtures


class DeferredPathTests(unittest.TestCase):
    def setUp(self):
        self.f = fixtures.ResearchStateTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.root, self.ledger = self.f.root, self.f.ledger
        self.ledger.migrate(apply_change=True, expect_preview=self.ledger.migrate())

    def test_missing_original_is_reserved_as_a_parent_until_released(self):
        self.f.allow_deferred(roots=("proofs",), indexes=())
        original, archive = "proofs/a.md", "proofs/archive/a.md"
        (self.root / "proofs").mkdir()
        (self.root / "proof.md").rename(self.root / original)
        self.f.claim()
        eid = self.f.record("evidence", dict(claim="A", kind="proof", summary="Argument",
                            artifacts=[{"path": original}], requires=[]))
        self.f.archive(original, archive)
        first = self.ledger.record(self.f.relocation(eid, destination=archive))["event_id"]

        def packet(parent):
            name = parent + "/notes/new.md"
            return {"format": "mathbox-deferred-v2", "base": rs.head(self.ledger.read()),
                    "artifacts": [{"path": name, "content": "New argument"}], "index_append": None,
                    "proposals": [{"type": "evidence", "actor": "author", "payload": {
                        "claim": "A", "kind": "proof", "summary": "Alternative", "requires": [],
                        "artifacts": [{"path": name}]}}]}

        before = rs.head(self.ledger.read())
        for parent in (original, "proofs/A.md"):
            for dry_run in (True, False):
                with self.subTest(parent=parent, dry_run=dry_run):
                    with self.assertRaisesRegex(rs.LedgerError, "current pins depend on.*" + eid):
                        self.ledger.ingest(packet(parent), dry_run=dry_run)
                    self.assertFalse((self.root / parent).exists())
                    self.assertEqual(rs.head(self.ledger.read()), before)
                    self.assertEqual(self.f.view()["issues"], [])

        self.ledger.record(self.f.relocation(eid, destination=archive, replaces=first,
                                              release_original=True))
        request = packet(original)
        preview = self.ledger.ingest(request, dry_run=True, report=True)
        self.ledger.ingest(request, expect_preview=preview)
        self.assertTrue((self.root / original / "notes/new.md").is_file())
        self.assertEqual(self.f.view()["issues"], [])

    def packet_with_index(self):
        packet = self.f.deferred_setup()
        packet["format"] = "mathbox-deferred-v2"
        packet["proposals"][0]["payload"]["requires"] = []
        return packet

    def test_cleanup_error_after_publication_keeps_files_and_reports_prefix(self):
        packet = self.packet_with_index()
        preview = self.ledger.ingest(packet, dry_run=True, report=True)
        unlink = Path.unlink

        def fail_event_cleanup(path, *args, **kwargs):
            if path.parent == self.ledger.base and path.name.startswith("pending-"):
                raise OSError("cleanup after event rename failed")
            return unlink(path, *args, **kwargs)

        with patch.object(Path, "unlink", fail_event_cleanup):
            with self.assertRaisesRegex(rs.LedgerError, "after 1 of 2 events.*valid event prefix"):
                self.ledger.ingest(packet, expect_preview=preview)
        self.assertEqual(len(self.ledger.read()["events"]), 2)
        self.assertEqual(self.f.view()["issues"], [])
        for item in packet["artifacts"]:
            self.assertEqual((self.root / item["path"]).read_text(), item["content"])
        self.assertTrue((self.root / "research/index.md").read_text().endswith(
            packet["index_append"]["content"]))
        with self.assertRaisesRegex(rs.LedgerError, "stale deferred base"):
            self.ledger.ingest(packet)

    def test_unreadable_head_prevents_rollback(self):
        packet = self.packet_with_index()
        with patch.object(self.ledger, "read", side_effect=[self.ledger.read(), OSError("read failed")]), \
                patch.object(self.ledger, "write_event", side_effect=OSError("write failed")):
            with self.assertRaisesRegex(rs.LedgerError, "Cannot verify the journal head.*left in place"):
                self.ledger.ingest(packet)
        self.assertEqual(rs.head(self.ledger.read()), packet["base"])
        self.assertTrue((self.root / "proofs/new.md").is_file())
        self.assertIn("New route", (self.root / "research/index.md").read_text())

    def test_index_replace_error_before_first_event_restores_original(self):
        packet = self.packet_with_index()
        index = self.root / "research/index.md"
        original = index.read_bytes()
        replace = rs.replace_file

        def fail_after_append(path, data):
            replace(path, data)
            if path == index and data != original:
                raise OSError("index cleanup failed")

        with patch.object(rs, "replace_file", fail_after_append):
            with self.assertRaisesRegex(rs.LedgerError, "no events.*index cleanup failed"):
                self.ledger.ingest(packet)
        self.f.assert_deferred_untouched()


if __name__ == "__main__":
    unittest.main()
