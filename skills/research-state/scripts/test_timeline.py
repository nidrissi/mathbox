"""Exercise the standalone timeline tool and the boundary with ordinary state reads."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import research_state
import timeline

SKILL = Path(__file__).resolve().parents[1]


def checkpoint(**changes):
    return {
        "started_at": "2026-03-16T08:22Z", "client": "agy", "model_id": "agy (model unspecified)",
        "skill": "research-attempt", "base": None, "targets": ["C", "R"],
        "request": "Test whether the formula works over the integers.",
        "inputs": ["goal.md"], "outputs": ["notes/test.md"],
        "steps": [
            {"at": None, "by": "agent", "action": "Proposed dividing by two.", "basis": "exchange"},
            {"at": "2026-03-16T08:25:31Z", "by": "researcher",
             "action": "Asked about odd inputs.", "basis": "exchange"},
            {"at": None, "by": "worker A", "parent": "agent", "client": "agy",
             "model_id": "example-v1", "effort": None, "action": "Tested n = 1.",
             "basis": "worker return"},
        ],
        "outcome": "Rejected the general formula. The even case remains open.",
        **changes,
    }


class TimelineTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "project"
        self.root.mkdir()
        self.directory = self.root / timeline.DIRECTORY
        self.tool = Path(tmp.name) / "timeline.py"
        shutil.copyfile(SKILL / "scripts/timeline.py", self.tool)

    def cli(self, *args, data=None, code=0):
        result = subprocess.run(
            [sys.executable, "-I", "-S", str(self.tool), "--root", str(self.root), *args],
            input=json.dumps(data) if isinstance(data, dict) else data,
            capture_output=True, encoding="utf-8", check=False,
        )
        self.assertEqual(result.returncode, code, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout.strip()

    def test_examples_are_interoperable_and_need_no_other_skill_or_ledger(self):
        self.assertEqual(self.cli("show", "--json"), "[]")
        self.cli("check")
        self.assertFalse(any(self.root.iterdir()))
        manual = (SKILL / "references/timeline.md").read_text(encoding="utf-8")
        entry = json.loads(manual.split("```json\n")[1].split("\n```")[0])
        self.directory.mkdir()
        (self.directory / timeline.filename(entry)).write_text(json.dumps(entry))
        self.assertEqual(json.loads(self.cli("show", "--json")), [entry])
        guide = (SKILL / "references/timeline-tool.md").read_text(encoding="utf-8")
        example = guide.split("<<'JSON'\n")[1].split("\nJSON\n")[0]
        self.cli("add", data=example)
        self.cli("check")
        self.assertFalse((self.root / ".mathbox").exists())

    def test_linked_checkpoints_and_overlapping_sessions(self):
        name = self.cli("add", data=checkpoint())
        self.assertRegex(name, r"^\.mathbox-timeline/s[a-f0-9]{16}-1\.json$")
        first = json.loads((self.root / name).read_bytes())
        alias = first["session"]
        self.assertTrue(first["recorded_at"].endswith("Z"))
        self.assertEqual(first["steps"], checkpoint()["steps"])
        follow = checkpoint(session=alias, part=2, started_at=None,
                            inputs=["notes/test.md"], outputs=["E000042"],
                            requested_protocol="Fresh attempt", exposure="Saw the earlier result.")
        self.cli("add", data=follow)
        self.cli("add", data=checkpoint(started_at="2026-03-16T08:18:32.7Z",
                                      client="Claude Code", model_id="other-v1", outputs=["notes/test.md.bak"]))
        entries = json.loads(self.cli("show", "--json"))
        self.assertEqual([e["client"] for e in entries], ["Claude Code", "agy", "agy"])
        self.assertEqual([e["part"] for e in entries], [1, 1, 2])
        self.assertEqual(json.loads(self.cli("show", "--ref", "notes/test.md", "--json")), entries[1:])
        self.assertEqual(json.loads(self.cli("show", "--ref", "E000042", "--json")), entries[2:])
        self.assertEqual(json.loads(self.cli("show", "--ref", "C", "--session", alias, "--json")),
                         entries[1:])
        self.assertIsNone(entries[2]["started_at"])
        self.assertNotEqual(entries[0]["session"], alias)
        self.assertIn("worker A, parent=agent", self.cli("show", "--session", alias))
        self.assertEqual(self.cli("show", "--ref", "E00004", "--json"), "[]")

    def test_interleave_steps_without_dating_them_by_filing_or_inheriting_credit(self):
        a = "saaaaaaaaaaaaaaaa"
        b = "sbbbbbbbbbbbbbbbb"
        early, late, undated = checkpoint()["steps"]
        self.cli("add", data=checkpoint(
            session=b, part=1, base="E000041", started_at="2026-03-16T08:24Z",
            steps=[dict(early, at="2026-03-16T08:25:30.98Z"), undated]))
        self.cli("add", data=checkpoint(
            session=a, part=1, model_id="other-v2", started_at=None,
            steps=[dict(early, at="2026-03-16T08:23Z"), late]))
        self.cli("add", data=checkpoint(session=a, part=2, started_at="2026-03-16T09:18Z",
                                       steps=[dict(early, at="2026-03-16T09:19Z")]))
        rows = json.loads(self.cli("show", "--steps", "--json"))
        self.assertEqual([(r["session"], r["part"], r["step"]) for r in rows],
                         [(a, 1, 1), (b, 1, 1), (a, 1, 2), (a, 2, 1), (b, 1, 2)])
        self.assertIsNone(rows[-1]["at"])
        self.assertEqual(rows[-1]["model_id"], "example-v1")
        self.assertNotIn("model_id", rows[2])
        self.assertEqual([e["part"] for e in json.loads(self.cli("show", "--session", a, "--json"))],
                         [1, 2])
        self.assertIn(f"{b}-1.json #2  ?", self.cli("show", "--steps", "--ref", "E000041"))

    def test_append_never_reads_or_overwrites_an_earlier_part(self):
        data = checkpoint(session="s1234567890abcdef", part=1)
        path = self.root / self.cli("add", data=data)
        original = path.read_bytes()
        self.cli("add", data={**data, "outcome": "Replaced."}, code=2)
        self.assertEqual(path.read_bytes(), original)
        path.write_text("invalid")
        self.cli("add", data={**data, "part": 2})
        self.assertEqual(self.cli("show", "--json", code=2), "")
        self.cli("check", code=2)
        self.assertEqual(path.read_text(), "invalid")
        self.assertEqual(len(list(self.directory.iterdir())), 2)

    def test_selected_session_works_even_with_unrelated_malformed_records(self):
        alias = "sabcdef0123456789"
        self.cli("add", data=checkpoint(session=alias, part=1))
        (self.directory / "s1111111111111111-1.json").write_text("unreadable")
        self.cli("check", code=2)
        records = json.loads(self.cli("show", "--session", alias, "--json"))
        self.assertEqual([e["session"] for e in records], [alias])
        self.cli("show", "--session", "../private", code=2)

    def test_bad_input_leaves_no_timeline(self):
        for change in (
            {"schema_version": True}, {"session": "s1234567890abcdef"}, {"part": 1},
            {"session": "../outside", "part": 1}, {"session": "s1234567890abcdef", "part": True},
            {"recorded_at": "2025-01-01T00:00Z"}, {"started_at": "2026-03-16T11:30:00"},
            {"started_at": "2026-02-29T11:30Z"}, {"model_id": ["unknown"]},
            {"model_id": "Unknown."}, {"model_id": " model-v1"},
            {"steps": [{**checkpoint()["steps"][0], "model_id": "unknown (model unspecified)"}]},
            {"transcript": "private"}, {"skill": None}, {"request": None}, {"outcome": " "},
            {"base": "/home/user/repo"}, {"targets": ["~/notes"]}, {"inputs": "goal.md"},
            {"outputs": []}, {"inputs": ["../outside"]}, {"inputs": ["/home/user/goal.md"]},
            {"outputs": [r"C:\path\report.md"]}, {"steps": []}, {"steps": [{"action": "Halt."}]},
            {"steps": [{**checkpoint()["steps"][0], "thread_id": "private"}]},
        ):
            with self.subTest(change=change):
                self.cli("add", data=checkpoint(**change), code=2)
                self.assertFalse(self.directory.exists())
        self.cli("add", data='{"request": "first", "request": "second"}', code=2)
        self.assertFalse(self.directory.exists())

    def test_refuses_symlinks_and_mismatched_names(self):
        elsewhere = self.root.parent / "other"
        elsewhere.mkdir()
        self.directory.symlink_to(elsewhere, target_is_directory=True)
        self.cli("add", data=checkpoint(), code=2)
        self.cli("show", code=2)
        self.assertFalse(any(elsewhere.iterdir()))
        self.directory.unlink()
        name = self.cli("add", data=checkpoint())
        path = self.root / name
        alternate = path.with_name("s1111111111111111-3.json")
        alternate.symlink_to(path)
        self.cli("show", code=2)
        alternate.unlink()
        path.rename(alternate)
        self.cli("check", code=2)

    def test_no_interaction_with_ledger_or_normal_workflow(self):
        ledger = research_state.Ledger(self.root)
        ledger.initialize()
        claim = {"type": "claim", "actor": "researcher", "payload": {
            "id": "C", "statement": "A test.", "hypotheses": [], "regime": "Z",
            "level": "integer", "dependencies": []}}
        event = ledger.record(claim)
        before = ledger.read()
        name = self.cli("add", data=checkpoint(outputs=[event["event_id"]]))
        self.cli("show", "--ref", event["event_id"])
        self.assertEqual(ledger.read(), before)
        (self.root / name).write_text("deliberately malformed")
        original_open, original_iterdir = Path.open, Path.iterdir

        def guard(operation):
            def checked(path, *args, **kwargs):
                self.assertNotIn(timeline.DIRECTORY, path.parts)
                return operation(path, *args, **kwargs)
            return checked

        with (patch.object(Path, "open", guard(original_open)),
              patch.object(Path, "iterdir", guard(original_iterdir)),
              redirect_stdout(StringIO())):
            for cmd in (["status"], ["check"], ["handoff", "--goal", "C", "--check"],
                        ["next"], ["impact", "C"], ["pin-impact", "notes/test.md"]):
                self.assertEqual(research_state.main(["--root", str(self.root), *cmd]), 0)
            claim["payload"]["id"] = "D"
            preview = ledger.record(claim, dry_run=True, report=True)
            ledger.record(claim, expect_preview=preview)
        self.assertEqual((self.root / name).read_text(), "deliberately malformed")


if __name__ == "__main__":
    unittest.main()
