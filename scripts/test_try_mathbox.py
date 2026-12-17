"""Offline harness regressions. The executable double never contacts a model."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "evals/try_mathbox.py"
STUDY = ROOT / "evals/roadmap/corpus/study.py"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def available(ref):
    return (
        subprocess.run(
            ["git", "rev-parse", "--verify", "--quiet", ref + "^{commit}"],
            check=False,
            cwd=ROOT,
            capture_output=True,
        ).returncode
        == 0
    )


@unittest.skipUnless((ROOT / ".git").exists(), "harness exercises need a Git checkout")
class Trials(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.parent = Path(temp.name).resolve()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env["PATH"] = str(self.parent) + os.pathsep + os.environ["PATH"]
        # Never let a test call the user's installed Codex.
        (self.parent / "codex").write_text(FAKE_CODEX, encoding="utf-8")
        (self.parent / "codex").chmod(0o700)

    def cli(self, *args, status=0, answer=b""):
        proc = subprocess.run(
            [sys.executable, "-B", TOOL, *args],
            input=answer,
            cwd=self.parent,
            capture_output=True,
            env=self.env,
            check=False,
        )
        self.assertEqual(proc.returncode, status, proc.stderr.decode())
        self.assertNotIn(b"Traceback", proc.stderr)
        return (proc.stderr if status else proc.stdout).decode().strip()

    def prepare(self, *args):
        return Path(self.cli("prepare", "--parent", self.parent, *args))

    def test_paired_projects_and_grading_copies(self):
        if not available("v4.7.0"):
            self.skipTest("release tag unavailable")
        work = self.prepare("--compare")
        data = read(work / "private.json")
        jobs = data["jobs"]
        self.assertEqual(len(jobs), 4)
        self.assertEqual(len({j["input_sha256"] for j in jobs}), 2)
        self.assertEqual(data["builds"]["release"]["version"], "4.7.0")
        for build in data["builds"].values():
            plugin = Path(build["plugin"])
            self.assertEqual(build["version"], read(plugin / ".codex-plugin/plugin.json")["version"])
            self.assertTrue((plugin / "skills/proof-audit/references/revision.md").is_file())
            self.assertFalse((plugin / "AGENTS.md").exists())
            self.assertFalse(list(plugin.rglob("evals")) + list(plugin.rglob("test_*.py")))
        for a, b in zip(jobs[::2], jobs[1::2]):
            self.assertEqual({a["arm"], b["arm"]}, {"release", "candidate"})
            self.assertEqual(a["request"], b["request"])
            self.assertEqual(read(work / a["id"] / "entry.json"), read(work / b["id"] / "entry.json"))
        self.cli("review", work, status=2)
        self.cli("record", work, jobs[-1]["id"], status=2, answer=b"wrong assignment")
        for job in jobs:
            packet = json.loads(self.cli("next", work, "--json"))
            self.assertEqual(set(packet), {"id", "project", "request", "plugin", "skill"})
            self.assertEqual(packet["id"], job["id"])
            self.assertEqual({p.name for p in Path(packet["project"]).iterdir()}, {".git", "paper.tex"})
            answer = "raw answer π\r\n".encode()
            self.cli("record", work, job["id"], answer=answer)
            folder = work / job["id"]
            self.assertEqual(read(folder / "entry.json"), read(folder / "exit-state.json"))
            self.assertEqual(read(folder / "receipt.json")["answer_sha256"], sha256(answer).hexdigest())
            self.cli("record", work, job["id"], answer=b"overwrite", status=2)
            self.assertEqual((folder / "answer.md").read_bytes(), answer)
        self.cli("review", work)
        self.assertEqual(set(read(work / "review/order.json")), {j["id"] for j in jobs})
        notes = (work / "review/notes.md").read_text(encoding="utf-8")
        self.assertNotRegex(notes, "candidate|release|diagram-[bc]")
        for job in jobs:
            packet = work / "review" / job["id"]
            self.assertEqual({p.name for p in packet.iterdir()}, {"project", "answer.md", "request.txt"})
            self.assertIn(job["id"] + "/answer.md", notes)
            self.assertIn(job["id"], (work / "key.md").read_text(encoding="utf-8"))

    def test_changes_stop_collection_and_preserve_evidence(self):
        work = self.prepare()
        packet = json.loads(self.cli("next", work, "--json"))
        (Path(packet["project"]) / "extra").write_bytes(b"unexpected")
        self.assertIn("project changed", self.cli("record", work, packet["id"], status=2, answer=b"raw"))
        self.assertEqual((work / packet["id"] / "answer.md").read_bytes(), b"raw")
        self.assertIn("stopped", self.cli("next", work, status=2))
        work = self.prepare()
        packet = json.loads(self.cli("next", work, "--json"))
        (Path(packet["plugin"]) / "skills/proof-audit/SKILL.md").write_bytes(b"wrong version")
        self.assertIn("plugin changed", self.cli("next", work, status=2))

    def test_mock_codex_and_failed_call(self):
        self.env["FAKE_VERSION"] = "0.0.0"
        self.assertIn("Codex reported 0.0.0", self.cli("prepare", "--codex", status=2))
        del self.env["FAKE_VERSION"]
        work = self.prepare("--codex", "--case", "completion", "--case", "diagram-b")
        first, second = read(work / "private.json")["jobs"]
        self.cli("run", work, "--model", "test")
        folder = work / first["id"]
        self.assertEqual(
            (folder / "answer.md").read_bytes(), f"$mathbox:{first['skill']} {first['request']}".encode()
        )
        self.assertIn("mathbox:" + first["skill"], read(folder / "launch.json")["advertised"])
        self.assertEqual(read(folder / "exit.json")["exit_code"], 0)
        self.assertIn("settings changed", self.cli("run", work, "--model", "other", status=2))
        self.env["FAKE_FAIL"] = "1"
        self.cli("run", work, "--model", "test", status=2)
        self.assertEqual(read(work / second["id"] / "exit.json")["exit_code"], 5)
        self.assertIn("stopped", self.cli("next", work, status=2))

    def test_offline_request_and_modified_answer(self):
        work = self.prepare("--case", "offline-sources")
        self.assertIn("offline task", self.cli("run", work, "--model", "test", status=2))
        packet = json.loads(self.cli("next", work, "--json"))
        self.cli("record", work, packet["id"], answer=b"raw")
        (work / packet["id"] / "answer.md").write_bytes(b"changed")
        self.assertIn("answer changed", self.cli("review", work, status=2))
        self.assertFalse((work / "review").exists())

    def test_study_plan_matches_observed_projects(self):
        plan = self.parent / "plan.json"
        if not STUDY.is_file():
            self.assertNotIn("--plan", self.cli("prepare", "--help"))
            self.assertIn("optional offline study", self.cli("prepare", "--plan", plan, status=2))
            return
        plan.write_bytes(subprocess.check_output([sys.executable, "-B", STUDY, "plan", "--seed", "44"]))
        if any(not available(ref.split("@")[1]) for ref in read(plan)["conditions"].values()):
            self.skipTest("pinned study commits unavailable")
        work = self.prepare("--plan", plan)
        self.assertEqual(len(read(work / "forms.json")["grades"]), 48)
        job = read(plan)["runs"][0]
        self.assertEqual(json.loads(self.cli("next", work, "--json"))["id"], job["id"])
        self.assertIn("offline task", self.cli("run", work, "--model", "test", status=2))
        self.cli("record", work, job["id"], answer=b"dry run")
        self.assertEqual(read(work / job["id"] / "exit-state.json")["input_sha256"], job["input_sha256"])


FAKE_CODEX = """#!/usr/bin/env python3
import json, os, shutil, sys
from pathlib import Path
home = Path(os.environ["CODEX_HOME"])
assert home.name == "codex" and home.parent.parent.name.startswith("mathbox-")
cache = home / "cache"
args = sys.argv[1:]
if args[0] == "--version":
    print("fake offline CLI")
elif args[:2] == ["plugin", "marketplace"]:
    print("{}")
elif args[:2] == ["plugin", "add"]:
    shutil.copytree(home.parent / "plugin", cache)
    version = json.loads((cache / ".codex-plugin/plugin.json").read_text())["version"]
    print(json.dumps({"installedPath": str(cache), "pluginId": "mathbox@mathbox",
                      "version": os.getenv("FAKE_VERSION", version)}))
elif args[0] == "app-server":
    skills = [{"name": "mathbox:" + p.parent.name, "enabled": True, "path": str(p)}
              for p in cache.glob("skills/*/SKILL.md")]
    for line in sys.stdin:
        request = json.loads(line)
        if "id" in request:
            print(json.dumps({"id": request["id"], "result": {"data": [{"skills": skills}]}}), flush=True)
else:
    assert args[:3] == ["-a", "never", "exec"]
    assert "read-only" in args and "--ephemeral" in args and Path(".git").is_dir()
    if "FAKE_FAIL" in os.environ:
        sys.exit(5)
    Path(args[args.index("--output-last-message")+1]).write_bytes(sys.stdin.buffer.read())
"""


if __name__ == "__main__":
    unittest.main()
