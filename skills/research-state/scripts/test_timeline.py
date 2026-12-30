"""Exercise the standalone timeline tool and the boundary with ordinary state reads."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import BytesIO, StringIO, TextIOWrapper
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

    def run_tool(self, *args, data=None, **options):
        result = subprocess.run(
            [sys.executable, "-I", "-S", str(self.tool), "--root", str(self.root), *args],
            input=json.dumps(data) if isinstance(data, dict) else data,
            capture_output=True, encoding="utf-8", check=False, **options,
        )
        self.assertNotIn("Traceback", result.stderr)
        return result

    def cli(self, *args, data=None, code=0):
        result = self.run_tool(*args, data=data)
        self.assertEqual(result.returncode, code, result.stderr)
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
        self.assertEqual([e["part"] for e in json.loads(self.cli("show", "--json", code=1))], [2])
        self.cli("check", code=1)
        self.assertEqual(path.read_text(), "invalid")
        self.assertEqual(len(list(self.directory.iterdir())), 2)

    def test_selected_session_works_even_with_unrelated_malformed_records(self):
        alias = "sabcdef0123456789"
        self.cli("add", data=checkpoint(session=alias, part=1))
        (self.directory / "s1111111111111111-1.json").write_text("unreadable")
        self.cli("check", code=1)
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
        self.assertEqual(len(json.loads(self.cli("show", "--json", code=1))), 1)
        alternate.unlink()
        path.rename(alternate)
        self.assertIn("0 valid checkpoint(s), 1 malformed", self.cli("check", code=1))

    def test_unavailable_directory_primitives_fail_before_creating_history(self):
        with patch.object(timeline, "DIRECTORY_IO", False):
            with self.assertRaisesRegex(ValueError, "no-follow"):
                timeline.add(self.directory, checkpoint())
            with self.assertRaisesRegex(ValueError, "no-follow"):
                timeline.read(self.directory)
        self.assertFalse(self.directory.exists())

    def test_archive_replaced_during_input_cannot_redirect_a_checkpoint(self):
        elsewhere = self.root.parent / "other"
        elsewhere.mkdir()
        directory = self.directory
        directory.mkdir()

        class SwappingInput(BytesIO):
            def read(self, *args):
                directory.rename(directory.with_name("original"))
                directory.symlink_to(elsewhere, target_is_directory=True)
                return super().read(*args)

        argv = ["timeline.py", "--root", str(self.root), "add"]
        with (TextIOWrapper(SwappingInput(json.dumps(checkpoint()).encode())) as stream,
              patch.object(sys, "argv", argv), patch.object(sys, "stdin", stream),
              tempfile.TemporaryFile(mode="w+") as output, redirect_stdout(output),
              redirect_stderr(StringIO())):
            self.assertEqual(timeline.main(), 2)
            self.assertEqual(output.tell(), 0)
        self.assertFalse(any(elsewhere.iterdir()))

    def test_publication_and_cleanup_stay_in_the_open_archive(self):
        original = self.root / "original"
        elsewhere = self.root.parent / "other"
        elsewhere.mkdir()
        link = os.link

        def swap(staged, name, **kwargs):
            self.directory.rename(original)
            self.directory.symlink_to(elsewhere, target_is_directory=True)
            (elsewhere / Path(staged).name).write_text("another writer")
            return link(staged, name, **kwargs)

        with patch.object(os, "link", swap), self.assertRaises(OSError):
            timeline.add(self.directory, checkpoint())
        self.assertFalse(list(original.glob("*.tmp")))
        self.assertFalse(list(elsewhere.glob("*.json")))
        self.assertEqual([p.read_text() for p in elsewhere.iterdir()], ["another writer"])

    def test_staging_collision_preserves_the_other_writers_file(self):
        self.directory.mkdir()
        token = "a" * 32
        existing = self.directory / f".{token}.tmp"
        existing.write_bytes(b"other writer")
        entry = checkpoint(session="s1234567890abcdef", part=1)
        with patch.object(timeline.secrets, "token_hex", return_value=token), self.assertRaises(FileExistsError):
            timeline.add(self.directory, entry)
        self.assertEqual(existing.read_bytes(), b"other writer")
        self.assertEqual(list(self.directory.iterdir()), [existing])

    def test_cleanup_ignores_a_replacement_at_the_staging_name(self):
        link = os.link

        def replace(staged, name, **kwargs):
            link(staged, name, **kwargs)
            path = self.directory / staged
            path.unlink()
            path.write_bytes(b"other writer")

        with patch.object(os, "link", replace):
            name = timeline.add(self.directory, checkpoint())
        self.assertTrue((self.directory / name).is_file())
        self.assertEqual([p.read_bytes() for p in self.directory.glob("*.tmp")], [b"other writer"])
        self.cli("check")

    def test_substituted_staging_file_fails_publication(self):
        elsewhere = self.root.parent / "other.json"
        elsewhere.write_bytes(b"other writer")
        link = os.link

        def substitute(staged, name, **kwargs):
            path = self.directory / staged
            path.rename(self.directory / "moved")
            path.symlink_to(elsewhere)
            link(staged, name, **kwargs)

        with patch.object(os, "link", substitute), self.assertRaisesRegex(OSError, "publication"):
            timeline.add(self.directory, checkpoint())
        self.assertEqual(elsewhere.read_bytes(), b"other writer")
        self.assertTrue(next(self.directory.glob("*.tmp")).is_symlink())

    def test_archive_replaced_during_listing_cannot_redirect_reads(self):
        path = self.root / self.cli("add", data=checkpoint())
        elsewhere = self.root.parent / "other"
        elsewhere.mkdir()
        (elsewhere / path.name).write_text("private data")
        real_listdir = os.listdir
        real_load = json.load

        def swap(fd):
            names = real_listdir(fd)
            self.directory.rename(self.root / "original")
            self.directory.symlink_to(elsewhere, target_is_directory=True)
            return names

        def observe(stream, **kwargs):
            self.assertTrue(os.path.samestat(os.fstat(stream.fileno()),
                                            (self.root / "original" / path.name).stat()))
            return real_load(stream, **kwargs)

        with (patch.object(os, "listdir", swap), patch.object(json, "load", observe),
              self.assertRaisesRegex(OSError, "directory changed")):
            timeline.read(self.directory)

    def test_entry_replaced_after_stat_is_never_followed(self):
        path = self.root / self.cli("add", data=checkpoint())
        elsewhere = self.root.parent / "other.json"
        elsewhere.write_bytes(path.read_bytes())
        original_stat = os.stat

        def swap(name, **kwargs):
            info = original_stat(name, **kwargs)
            if Path(name).name == path.name and not kwargs.get("follow_symlinks", True):
                path.unlink()
                path.symlink_to(elsewhere)
            return info

        with patch.object(os, "stat", swap):
            entries, malformed, failures = timeline.read(self.directory)
        self.assertTrue(path.is_symlink())
        self.assertEqual(entries, [])
        self.assertEqual(malformed, [])
        self.assertIn(path.name, failures[0])

    @unittest.skipUnless(os.name == "posix" and os.geteuid() != 0, "needs ordinary POSIX permissions")
    def test_io_errors_take_precedence_and_leave_valid_results_visible(self):
        data = checkpoint(session="s1234567890abcdef", part=1)
        path = self.root / self.cli("add", data=data)
        self.cli("add", data={**data, "part": 2})
        path.chmod(0)
        self.addCleanup(path.chmod, 0o600)
        self.cli("check", code=2)
        bad = path.with_name(path.name.replace("-1.", "-3."))
        bad.write_text("{")
        for args in (["check"], ["show", "--json"], ["show", "--ref", "missing"]):
            with self.subTest(args=args):
                result = self.run_tool(*args)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn(path.name, result.stderr)
                self.assertIn(bad.name, result.stderr)
                if args == ["check"]:
                    self.assertIn("1 valid checkpoint(s), 1 malformed, 1 unreadable", result.stdout)
                elif "--json" in args:
                    self.assertEqual([entry["part"] for entry in json.loads(result.stdout)], [2])
                else:
                    self.assertIn("in the readable files", result.stdout)

    @unittest.skipUnless(os.name == "posix" and os.geteuid() != 0, "needs ordinary POSIX permissions")
    def test_unsearchable_project_cannot_report_empty_success(self):
        self.cli("add", data=checkpoint())
        self.root.chmod(0o600)
        self.addCleanup(self.root.chmod, 0o700)
        for args in (["check"], ["show", "--json"]):
            result = self.run_tool(*args)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertFalse(result.stdout)

    def test_malformed_files_are_all_named_without_hiding_valid_ones(self):
        self.cli("add", data=checkpoint(outputs=["proofs/parity.md"]))
        valid = json.loads(self.cli("show", "--json"))
        null_targets = {**valid[0], "session": "s" + "1" * 16, "targets": None}
        nameless = {**valid[0], "session": "s" + "2" * 16,
                    "steps": [{**checkpoint()["steps"][0], "by": None}]}
        for entry in (null_targets, nameless):
            (self.directory / timeline.filename(entry)).write_text(json.dumps(entry))
        nested = self.directory / ("s" + "3" * 16 + "-1.json")
        nested.write_text("[" * 200_000)
        bad = [timeline.filename(null_targets), timeline.filename(nameless), nested.name]
        for args in (["check"], ["show"], ["show", "--steps"], ["show", "--ref", "proofs/parity.md"]):
            with self.subTest(args=args):
                result = self.run_tool(*args)
                self.assertEqual(result.returncode, 1, result.stderr)
                skipped = result.stderr.splitlines()
                self.assertEqual(len(skipped), len(bad))
                for name, line in zip(bad, skipped):
                    self.assertIn(name, line)
                self.assertIn(valid[0]["session"] if args != ["check"] else "1 valid", result.stdout)
        self.assertEqual(json.loads(self.cli("show", "--ref", "proofs/parity.md", "--json", code=1)), valid)
        self.assertIn("in the readable files", self.cli("show", "--ref", "absent", code=1))

    def test_coarse_times_keep_the_order_within_a_checkpoint(self):
        def order(*times):
            entry = checkpoint(session="s" + "a" * 16, part=1, steps=[
                {"at": at, "by": "agent", "action": "Acted.", "basis": "exchange"} for at in times])
            return [row["step"] for row in timeline.ordered_steps([entry])]

        day = "2026-04-08T"
        self.assertEqual(order(day + "10:16:30Z", day + "10:16Z"), [1, 2])
        self.assertEqual(order(day + "10:16:30.5Z", day + "10:16:30Z", day + "10:16Z"), [1, 2, 3])
        self.assertEqual(order(day + "10:16:30Z", None, day + "10:16Z", day + "10:17Z"), [1, 3, 4, 2])
        # Contradictory times stay sorted as dated, including around a coarse one.
        self.assertEqual(order(day + "10:16:30Z", day + "10:15Z", day + "10:16Z"), [2, 1, 3])
        steps = [dict(checkpoint()["steps"][0], at=day + at) for at in ("10:16:30Z", "10:16Z")]
        self.cli("add", data=checkpoint(steps=steps))
        rows = json.loads(self.cli("show", "--steps", "--json"))
        self.assertEqual([row["at"] for row in rows], [step["at"] for step in steps])

    def test_typographic_text_is_kept_and_line_breaks_are_named(self):
        prose = "La formule\u00a0: vraie pour n\u202f\u2265\u202f0, co\u00adfibration."
        name = self.cli("add", data=checkpoint(outcome=prose))
        self.assertEqual(json.loads((self.root / name).read_bytes())["outcome"], prose)
        self.assertIn(prose, self.cli("show"))
        for char in ("\n", "\t", "\x1b", "\x85", "\u2028", "\u2029", "\ud800"):
            with self.subTest(char=ascii(char)):
                result = self.run_tool("add", data=checkpoint(outcome=f"One{char}two."))
                self.assertEqual(result.returncode, 2)
                self.assertIn(f"outcome must be single-line text without U+{ord(char):04X}", result.stderr)
        for change in ({"outcome": "\u200b\u00a0"}, {"model_id": "example\u200b-v1"}):
            with self.subTest(change=ascii(change)):
                self.cli("add", data=checkpoint(**change), code=2)

    def test_output_is_utf8_whatever_the_host_encoding(self):
        self.cli("add", data=checkpoint(outcome="True over \u2124 for n \u2265 0."))
        for args in (["show"], ["show", "--steps"], ["show", "--json"]):
            for encoding in ("cp1252", "ascii"):
                with self.subTest(args=args, encoding=encoding):
                    result = subprocess.run(
                        [sys.executable, str(self.tool), "--root", str(self.root), *args],
                        env={**os.environ, "PYTHONIOENCODING": encoding}, capture_output=True, check=False)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout.decode("utf-8").splitlines(), self.cli(*args).splitlines())

    def test_reference_spellings_match_when_filed_or_written_by_hand(self):
        name = self.cli("add", data=checkpoint(
            base="./notes/base.md", inputs=["https://example.org//a/./b", "E000042"],
            outputs=["./proofs//parity.md", r"proofs\odd.md"]))
        entry = json.loads((self.root / name).read_bytes())
        self.assertEqual(entry["base"], "notes/base.md")
        self.assertEqual(entry["inputs"], ["https://example.org//a/./b", "E000042"])
        self.assertEqual(entry["outputs"], ["proofs/parity.md", "proofs/odd.md"])
        self.assertEqual(entry["targets"], ["C", "R"])
        manual = {**entry, "session": "s" + "f" * 16, "base": None, "outputs": ["./proofs//parity.md"]}
        (self.directory / timeline.filename(manual)).write_text(json.dumps(manual))
        for ref in ("proofs/parity.md", "./proofs/parity.md", "proofs//parity.md", r"proofs\parity.md"):
            with self.subTest(ref=ref):
                self.assertEqual(len(json.loads(self.cli("show", "--ref", ref, "--json"))), 2)
        self.assertEqual(self.cli("show", "--ref", "parity.md", "--json"), "[]")

    def test_machine_paths_are_refused_but_similar_names_are_not(self):
        for ref in ("file:///home/user/goal.md", "FILE:/home/user/goal.md", "~user/goal.md", "./~/goal.md",
                    "$HOME/goal.md", "${HOME}/goal.md", r"$env:USERPROFILE\goal.md", r"%USERPROFILE%\goal.md"):
            with self.subTest(ref=ref), self.assertRaisesRegex(ValueError, "project-relative"):
                timeline.reference(ref, "inputs")
        for change in ({"base": "~user/a.md"}, {"inputs": ["$HOME/a.md"]}, {"outputs": ["file:///a.md"]}):
            with self.subTest(change=change):
                self.cli("add", data=checkpoint(**change), code=2)
        self.assertFalse(self.directory.exists())
        self.cli("add", data=checkpoint(inputs=["notes/~draft.md", "$x$-notes.md", "profile:v1", "100%/a.md"]))

    def test_manual_and_filed_references_obey_the_same_normalization_rules(self):
        data = checkpoint(session="s1234567890abcdef", part=1)
        for ref in ("./  ", r".\C:\Users\Example\notes.md", "././d:notes", "${HOME}-work/draft.md",
                    r".\%TEMP%.bak\log.md", "$HOME-work/a", "$env:TEMP.bak/log.md"):
            for key in ("base", "inputs", "outputs", "targets"):
                with self.subTest(ref=ref, key=key):
                    entry = {**data, key: ref if key == "base" else [ref]}
                    with self.assertRaises(ValueError):
                        timeline.add(self.directory, entry.copy())
                    self.assertFalse(self.directory.exists())
                    with self.assertRaises(ValueError):
                        timeline.validate({**entry, "schema_version": 1, "recorded_at": None})
        # A rejected entry must not occupy the requested part.
        refs = ["./notes//proof.md", r"notes\.\draft.md", "$x$-notes.md", "https://example.org//x"]
        self.cli("add", data={**data, "inputs": refs})
        self.cli("check")
        for ref in refs:
            with self.subTest(ref=ref):
                entries = json.loads(self.cli("show", "--ref", ref, "--json"))
                self.assertEqual([entry["part"] for entry in entries], [1])
                self.assertIn(timeline.canonical(ref), entries[0]["inputs"])

    @unittest.skipUnless(os.name == "posix", "POSIX permission bits")
    def test_new_files_follow_the_umask_and_leave_no_staged_copy(self):
        data = checkpoint(session="s" + "c" * 16, part=1)
        for umask, directory_mode, file_mode in ((0o002, 0o775, 0o664), (0o077, 0o700, 0o600)):
            with self.subTest(umask=oct(umask)):
                shutil.rmtree(self.directory, ignore_errors=True)
                self.assertEqual(self.run_tool("add", data=data, umask=umask).returncode, 0)
                self.assertEqual(self.run_tool("add", data=data, umask=umask).returncode, 2)
                files = list(self.directory.iterdir())
                self.assertEqual([path.name for path in files], [f"{data['session']}-1.json"])
                self.assertEqual(self.directory.stat().st_mode & 0o777, directory_mode)
                self.assertEqual(files[0].stat().st_mode & 0o777, file_mode)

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
