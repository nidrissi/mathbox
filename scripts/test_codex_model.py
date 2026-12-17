"""Exercise the standalone command against synthetic Codex homes only."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "skills/proof-audit/scripts/codex_model.py"
FIXTURE = ROOT / "evals/fixtures/codex-turn.jsonl"


class CodexModelTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.home = self.root / ".codex"
        self.records = [json.loads(line) for line in FIXTURE.read_text().splitlines()]
        self.thread = self.records[0]["payload"]["id"]
        self.env = dict(os.environ, HOME=str(self.root), CODEX_HOME=str(self.home),
                        CODEX_THREAD_ID=self.thread)
        self.log = (self.home / "sessions/2026/12/17" /
                    f"rollout-2026-12-17T14-51-12-{self.thread}.jsonl")
        self.log.parent.mkdir(parents=True)
        self.write_log()

    def write_log(self, tail=""):
        self.log.write_text("".join(json.dumps(r) + "\n" for r in self.records) + tail)

    def check_output(self, model=None):
        run = subprocess.run([sys.executable, "-I", "-S", HELPER], env=self.env, cwd=self.root,
                             capture_output=True, text=True, check=True)
        self.assertEqual(run.stderr, "")
        self.assertEqual(run.stdout, model + "\n" if model else "")

    def test_only_current_turn_despite_late_usage_and_newer_neighbor(self):
        other = self.log.with_name(self.log.name.replace(self.thread, "0" * 36))
        other.write_text(self.log.read_text().replace("fixture-current-v2", "neighbor"))
        (self.home / "config.toml").write_text('model = "configured"')
        before = self.log.read_bytes()
        self.check_output("fixture-current-v2")
        del self.env["CODEX_HOME"]
        self.check_output("fixture-current-v2")
        self.assertEqual(self.log.read_bytes(), before)

    def test_new_turn_clears_previous_and_requires_execution(self):
        for event in ("task_complete", "turn_aborted", "task_started"):
            self.write_log(json.dumps({"type": "event_msg",
                                       "payload": {"type": event, "turn_id": "active"}}))
            self.check_output()
        self.records = [r for r in self.records if not (
            r["type"] == "token_usage_record" and r["payload"]["turn_id"] == "active")]
        self.write_log()
        self.check_output()

    def test_conflicts_wrong_thread_and_invalid_models(self):
        usage = next(r for r in self.records if r["type"] == "token_usage_record"
                     and r["payload"]["turn_id"] == "active")
        self.write_log(json.dumps(usage))
        self.check_output("fixture-current-v2")
        for change in ({"thread_id": "other"}, {"model": "other-model"}):
            with self.subTest(change=change):
                self.write_log(json.dumps(dict(usage, payload=dict(usage["payload"], **change))))
                self.check_output()
        for value in (None, {}, "", "unknown", "family (exact ID unavailable)", "x\ny"):
            with self.subTest(value=value):
                for record in self.records:
                    if record["type"] in ("turn_context", "token_usage_record"):
                        record["payload"]["model"] = value
                self.write_log()
                self.check_output()

    def test_no_best_guess_from_incomplete_or_ambiguous_logs(self):
        self.write_log('{"type":"event_msg","payload":')
        self.check_output()
        self.records[0]["payload"]["id"] = "wrong-thread"
        self.write_log()
        self.check_output()
        self.records[0]["payload"]["id"] = self.thread
        self.write_log()
        duplicate = self.log.with_name("rollout-copy-" + self.thread + ".jsonl")
        duplicate.write_bytes(self.log.read_bytes())
        self.check_output()
        duplicate.unlink()
        target = self.log.rename(self.root / "other.jsonl")
        self.check_output()
        self.log.symlink_to(target)
        self.check_output()

    def test_no_wildcard_or_missing_thread_lookup(self):
        self.env["CODEX_THREAD_ID"] = "*"
        self.check_output()
        del self.env["CODEX_THREAD_ID"]
        self.check_output()
