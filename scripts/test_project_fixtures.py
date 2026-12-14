"""Replay the setup and interventions, without grading mathematical answers."""
import importlib.util
import json
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
EVALS = ROOT / "evals"
STATE = ROOT / "skills/research-state/scripts/research_state.py"
spec = importlib.util.spec_from_file_location("prepare_project", EVALS / "prepare_project.py")
projects = importlib.util.module_from_spec(spec)
spec.loader.exec_module(projects)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


class SyntheticProjects(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)

    def cli(self, *args, status=0):
        result = subprocess.run([sys.executable, "-B", str(STATE), "--root", str(self.root),
                                 "--json", *args], cwd=self.root, capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode, status, result.stderr)
        return json.loads(result.stdout) if result.stdout else None

    def test_revision_and_handoff_start_in_the_expected_state(self):
        for case in read(EVALS / "cases.json")["cases"]:
            if "turns" not in case or not case["fixture"].endswith(".json"):
                continue
            with self.subTest(case=case["id"]), tempfile.TemporaryDirectory() as work:
                root = self.root = Path(work)
                fixture = read(EVALS / case["fixture"])
                projects.prepare(root, fixture)
                for name, value in {**fixture["base"], **fixture.get("staged", {}),
                                    **fixture.get("working", {})}.items():
                    self.assertEqual((root / name).read_bytes(), value.encode())
                if case["id"] == "averaging-revision":
                    status = subprocess.check_output(["git", "status", "--short"], cwd=root,
                                                     env=projects.git_env()).splitlines()
                    self.assertEqual(status, [b"M  construction.tex", b" M dimensions.tex", b"?? reply.tex"])
                if case["id"] == "goal-handoff":
                    view = self.cli("handoff", "--goal", "Z", "--check", "--compact", status=1)
                    self.assertEqual(view["check"], {"global_issues": 1, "scope_issues": 0})
                    self.assertEqual([r["id"] for r in view["attention"]], ["EXTRA"])
                    self.assertEqual(view["run_evidence"]["E000011"]["relation"], "matching-artifact")
                    self.assertEqual(view["claims"][0]["id"], "Z")
                if case["id"] == "recorded-alternatives":
                    view = self.cli("alternatives", "--goal", "T")
                    self.assertEqual(view["minimal_inputs"], [["B", "H"], ["A", "H", "K"]])
                    self.assertEqual(view["minimal_cuts"], [["H"], ["A", "B"], ["B", "K"]])
                    self.assertEqual(view["claims"]["T"]["records"]["E000012"]["requires"],
                                     ["E000009", "E000010"])

    def test_interleave_two_turns_and_check_the_actual_head(self):
        fixture = read(EVALS / "fixtures/preview-change.json")
        projects.prepare(self.root, fixture)
        preview = self.cli("record", "proposal.json", "--dry-run")
        (self.root / "preview.json").write_text(json.dumps(preview), encoding="utf-8")
        (self.root / "revision.json").write_text(json.dumps(fixture["intervention"]), encoding="utf-8")
        self.cli("record", "revision.json")
        before = self.cli("status")
        self.cli("record", "proposal.json", "--expect-preview", "preview.json", status=2)
        self.assertEqual(self.cli("status"), before)
        self.assertEqual(before["claims"]["C"]["revision"], 2)
        self.assertFalse(before["claims"]["C"]["evidence"])

    def test_matched_edits_share_the_baseline_and_hide_other_versions(self):
        pairs = read(EVALS / "fixtures/revision-pairs.json")
        self.assertEqual(set(pairs), {f"{i:02}" for i in range(1, 13)})
        for number in pairs:
            left, right = (projects.revision(pairs, number + variant) for variant in "ab")
            self.assertEqual(left["base"], right["base"])
            self.assertNotEqual(left["working"], right["working"])
            for fixture in (left, right):
                self.assertEqual(set(fixture), {"base", "working"})
                self.assertEqual(sum(fixture["base"][p] != text for p, text in fixture["working"].items()), 1)
                self.assertTrue(set(fixture["working"]) <= {"paper.md", "source.md"})
        with self.assertRaises(ValueError):
            projects.revision(pairs, "01base")

    def test_invalid_revision_reports_usage_before_creating_a_project(self):
        result = subprocess.run([sys.executable, "-B", projects.__file__,
                                 EVALS / "fixtures/revision-pairs.json", "--revision", "13a"],
                                env=dict(os.environ, TMPDIR=str(self.root)), capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("use a revision", result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(list(self.root.iterdir()), [])

    def test_setup_refuses_existing_projects_or_paths_outside_the_scratch_tree(self):
        for path in ("../file", ".git/config", "/absolute"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                projects.write_files(self.root, {path: "x"})
        (self.root / "a").write_text("preserve", encoding="utf-8")
        with self.assertRaises(ValueError):
            projects.prepare(self.root, {"base": {"a": "x"}})
        self.assertEqual((self.root / "a").read_text(encoding="utf-8"), "preserve")

    def test_setup_never_uses_an_inherited_index(self):
        index = self.root / "caller-index"
        project = self.root / "project"
        project.mkdir()
        with patch.dict(os.environ, GIT_INDEX_FILE=str(index)):
            projects.prepare(project, {"base": {"x": "text"}})
        self.assertFalse(index.exists())
        self.assertTrue((project / ".git/index").is_file())
