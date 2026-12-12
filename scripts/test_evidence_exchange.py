"""Exercise independently installed helpers through their public CLIs."""

import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"


class HelperTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.base = Path(work.name).resolve()
        self.root = self.base / "project"
        self.root.mkdir()
        self.env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                        GIT_CEILING_DIRECTORIES=str(self.base), PYTHONPATH="")

    def install(self, skill):
        directory = Path(tempfile.mkdtemp(dir=self.base)) / "scripts"
        return shutil.copytree(SKILLS / skill / "scripts", directory,
                               ignore=shutil.ignore_patterns("__pycache__", "test_*.py"))

    def call(self, script, *args, expected=0):
        result = subprocess.run([sys.executable, "-B", script, *args], env=self.env, cwd=self.root,
                                text=True, capture_output=True, timeout=20)
        self.assertEqual(result.returncode, expected, result.stderr or result.stdout)
        return result


class ComputationExchangeTests(HelperTests):
    def setUp(self):
        super().setUp()
        computation = self.install("computation-audit")
        self.validator = computation / "validate_manifest.py"
        self.ledger = self.install("research-state") / "research_state.py"
        self.table = "runs/.manifest.json.tmp"
        self.manifest = "runs/manifest.json"
        contract = {
            "claim_id": "A", "execution_artifacts": ["run.py"],
            "software": [{"name": "Python", "version": sys.version.split()[0]}],
            "mathematics": {
                "assertion_tested": "n(n+1) is even", "coefficient_domain": "Z",
                "conventions": "exact integer arithmetic", "inputs": ["n=0 through 20"],
                "bounds": {"n": [0, 20]}, "non_claims": ["No claim outside that range"],
            },
        }
        (self.root / "contract.json").write_text(json.dumps(contract))
        (self.root / "run.py").write_text(
            "import json, pathlib, sys\n"
            "remainders = [n*(n+1)%2 for n in range(21)]\n"
            "assert not any(remainders)\n"
            "pathlib.Path(sys.argv[1]).write_text(json.dumps(remainders))\n"
        )
        run = self.call(computation / "run_experiment.py", "--root", self.root,
                        "--contract", "contract.json", "--input", "run.py", "--output", "runs",
                        "--result", self.table, "--", sys.executable, "run.py", self.table)
        self.assertEqual(json.loads(run.stdout)["status"], "completed")
        self.assertEqual(json.loads((self.root / self.table).read_text()), [0] * 21)
        self.call(self.validator, self.manifest, "--root", self.root)
        self.call(self.ledger, "--root", self.root, "init")
        self.record("claim", id="A", statement="n(n+1) is even", regime="Z", level="divisibility",
                    hypotheses=["n is an integer from 0 to 20"], dependencies=[])
        self.evidence = {
            "claim": "A", "kind": "computation", "summary": "All 21 remainders are zero",
            "artifacts": [], "manifest": {"path": self.manifest}, "assertion": "n(n+1) is even",
            "bounds": "0 to 20", "non_claims": ["No claim outside that range"],
        }

    def record(self, event_type, *, expected=0, **payload):
        proposal = {"type": event_type, "actor": "tester", "payload": payload}
        (self.root / "proposal.json").write_text(json.dumps(proposal))
        return self.call(self.ledger, "--root", self.root, "record", "proposal.json", expected=expected)

    def test_published_run_is_pinned_and_changed_output_invalidates_both_checks(self):
        receipt = json.loads(self.record("evidence", **self.evidence).stdout)
        self.assertEqual({pin["path"] for pin in receipt["pins"]},
                         {"run.py", self.manifest, self.table, "runs/stdout.txt", "runs/stderr.txt"})
        check = [self.ledger, "--root", self.root, "check", "--summary"]
        self.assertEqual(json.loads(self.call(*check).stdout)["issue_count"], 0)
        (self.root / self.table).write_text("[1]")
        self.call(self.validator, self.manifest, "--root", self.root, expected=1)
        self.assertGreater(json.loads(self.call(*check, expected=1).stdout)["issue_count"], 0)

    def test_ledger_and_validator_agree_on_shared_fields(self):
        path = self.root / self.manifest
        initial = json.loads(path.read_text())
        for case in ("boolean exit", "duplicate log", "duplicate declaration", "absent declaration"):
            with self.subTest(case=case):
                manifest = copy.deepcopy(initial)
                if case == "boolean exit":
                    manifest["run"]["exit_status"] = False
                elif case == "duplicate log":
                    log = next(entry for entry in manifest["outputs"] if entry["kind"] == "log")
                    manifest["outputs"].append(dict(log, path=log["path"].replace("runs/", "runs/./")))
                elif case == "duplicate declaration":
                    manifest["declared_results"].append("./" + self.table)
                else:
                    del manifest["declared_results"]
                path.write_text(json.dumps(manifest))
                self.call(self.validator, self.manifest, "--root", self.root, expected=1)
                self.record("evidence", **self.evidence, expected=2)
        initial["declared_results"] = ["./" + self.table]
        path.write_text(json.dumps(initial))
        self.call(self.validator, self.manifest, "--root", self.root)
        self.record("evidence", **self.evidence)

    def test_hard_linked_results_fail_even_with_matching_hashes(self):
        manifest = self.root / self.manifest
        data = json.loads(manifest.read_text())
        result = next(entry for entry in data["outputs"] if entry["kind"] == "result")
        log = next(entry for entry in data["outputs"] if entry["kind"] == "log")
        table = self.root / self.table
        for source in (data["input_artifacts"][0], log):
            with self.subTest(source=source["path"]):
                result["sha256"] = source["sha256"]
                manifest.write_text(json.dumps(data))
                table.unlink()
                os.link(self.root / source["path"], table)
                rejected = self.call(self.validator, self.manifest, "--root", self.root, expected=1)
                self.assertIn("same file", rejected.stderr)
                self.assertIn("same file", self.record("evidence", **self.evidence, expected=2).stderr)
        # A separate copy has the same bytes. Replacing it with a link after
        # registration must still make the ledger report a problem.
        table.unlink()
        shutil.copyfile(self.root / log["path"], table)
        self.call(self.validator, self.manifest, "--root", self.root)
        self.record("evidence", **self.evidence)
        table.unlink()
        os.link(self.root / log["path"], table)
        self.call(self.ledger, "--root", self.root, "check", "--summary", expected=1)

    def test_manifest_on_proof_cannot_silently_drop_computation_pins(self):
        (self.root / "proof.md").write_text("The loop exhausts the interval. See the table.")
        rejected = self.record("evidence", claim="A", kind="proof", summary="Enumeration",
                               artifacts=[{"path": "proof.md"}], manifest={"path": self.manifest},
                               expected=2)
        self.assertIn("manifest", rejected.stderr)
        self.assertEqual(len(list((self.root / ".mathbox/events").glob("*.json"))), 1)

    @unittest.skipUnless(os.name == "posix", "requires symlinks")
    def test_manifest_aliases_are_rejected_but_direct_external_copy_can_be_checked(self):
        source = self.root / self.manifest
        external = self.base / "copy.json"
        shutil.copyfile(source, external)
        self.call(self.validator, external, "--root", self.root)
        self.call(self.validator, "../copy.json", "--root", self.root)
        (self.root / "alias.json").symlink_to(self.manifest)
        (self.root / "link-parent").symlink_to("runs", target_is_directory=True)
        (self.root / "out.json").symlink_to(external)
        for alias in ("alias.json", "link-parent/manifest.json", "out.json"):
            with self.subTest(alias=alias):
                result = self.call(self.validator, alias, "--root", self.root, expected=1)
                self.assertIn("symlink", result.stderr)
                evidence = dict(self.evidence, manifest={"path": alias})
                rejected = self.record("evidence", **evidence, expected=2)
                self.assertIn("symlink", rejected.stderr)


class CacheExchangeTests(HelperTests):
    def setUp(self):
        super().setUp()
        self.cache = self.install("literature-check") / "literature_cache.py"
        self.inspector = self.install("research-init") / "inspect_repo.py"
        self.pdf = self.base / "sample.pdf"
        self.pdf.write_bytes(b"%PDF-1.4\nsynthetic public fixture\n%%EOF\n")
        self.add = self.add_args(self.root)

    def add_args(self, project):
        return [self.cache, "add", "--root", project, "--format", "json", "--pdf", self.pdf,
                "--id", "local:fixture", "--retention-basis", "synthetic fixture", "--no-extract"]

    def git(self, *args):
        return subprocess.check_output(["git", *args], env=self.env, cwd=self.root)

    def compare_coverage(self, ignored, tracked, count):
        cache = json.loads(self.call(self.cache, "verify", "--root", self.root, "--format", "json").stdout)
        inventory = json.loads(self.call(self.inspector, "--root", self.root, "--format", "json").stdout)
        inspector = inventory["literature_cache"]
        self.assertEqual((cache["git_ignored"], cache["git_ignore_repository_rule"],
                          cache["git_tracked_entries"]), (ignored, tracked, count))
        self.assertEqual((inspector["git_ignored"], inspector["repository_ignore_rule"],
                          inspector["tracked_entries"]), (ignored, tracked, count))
        self.assertEqual(cache["git_ignore_source"], inspector["ignore_rule_source"])

    def test_non_git_project_does_not_claim_verified_git_coverage(self):
        self.call(*self.add)
        self.compare_coverage(None, None, None)

    def test_local_and_indexed_directory_rules_and_tracked_exception(self):
        self.git("init", "-q")
        self.call(*self.add)
        self.compare_coverage(True, False, 0)
        (self.root / ".git/info/exclude").write_text("/.research-cache/\n")
        self.compare_coverage(True, False, 0)
        rule = self.root / ".gitignore"
        rule.write_text("/.research-cache/\n")
        self.compare_coverage(True, False, 0)
        self.git("add", "--", ".gitignore")
        self.compare_coverage(True, True, 0)
        rule.write_text("/.research-cache/\n*.tmp\n")
        self.compare_coverage(True, False, 0)
        rule.write_text("/.research-cache/\n")
        record = next((self.root / ".research-cache/literature/records").glob("*.json"))
        self.git("add", "-f", "--", record)
        self.compare_coverage(True, True, 1)
        self.call(*self.add, "--title", "amended", expected=2)

    def test_nested_exception_keeps_a_pdf_out_of_the_worktree(self):
        self.git("init", "-q")
        cache = self.root / ".research-cache"
        cache.mkdir()
        (cache / ".gitignore").write_text("*.pdf\n!*.pdf\n*.json\n")
        self.call(*self.add, expected=2)
        self.compare_coverage(False, False, 0)
        self.assertFalse(any(cache.rglob("*.pdf")))
        self.assertEqual(self.git("ls-files", "--others", "--exclude-standard",
                                  "--", ".research-cache/literature"), b"")

    @unittest.skipUnless(os.name == "posix", "requires a colon in a directory name")
    def test_leading_colon_is_a_literal_directory_in_both_tools(self):
        self.git("init", "-q")
        project = self.root / ":folder"
        cache = project / ".research-cache"
        cache.mkdir(parents=True)
        (cache / ".gitignore").write_text("")
        rule = self.root / ".gitignore"
        rule.write_text("/folder/.research-cache/\n")
        self.git("add", "--", ".gitignore")
        add = self.add_args(project)
        self.call(*add, expected=2)
        self.assertEqual([p for p in (cache / "literature").rglob("*") if p.is_file()], [])
        status = json.loads(self.call(self.cache, "verify", "--root", project, "--format", "json").stdout)
        self.assertFalse(status["git_ignored"])
        self.assertFalse(status["git_ignore_repository_rule"])
        path = ":folder/.research-cache/literature"
        report = self.call(self.inspector, "--root", self.root, "--cache-dir", path, "--format", "json")
        coverage = next(c for c in json.loads(report.stdout)["source_cache_conventions"] if c["path"] == path)
        self.assertFalse(coverage["git_ignored"])
        self.assertFalse(coverage["repository_ignore_rule"])
        rule.write_text(".research-cache/\n")
        self.git("add", "--", ".gitignore")
        self.call(*add)
        record = next((cache / "literature/records").glob("*.json"))
        self.git("--literal-pathspecs", "add", "-f", "--", record)
        before = record.read_bytes()
        rejected = self.call(*add, "--title", "amended", expected=2)
        self.assertIn("already tracked", rejected.stdout)
        self.assertEqual(record.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
