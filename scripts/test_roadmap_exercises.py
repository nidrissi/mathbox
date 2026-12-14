"""Regression tests for the roadmap exercises, independent of solver responses."""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
EXERCISES = ROOT / "evals/roadmap"


def exercise(name, *args):
    return json.loads(subprocess.check_output([sys.executable, "-B", str(EXERCISES / name), *args]))


class RoadmapExercises(unittest.TestCase):
    def test_comparison_controls(self):
        base, *cases = exercise("run.py", "--uses")
        self.assertEqual(base["units"], ["Comparison", "Images", "Kernels", "Dimensions", "Aside"])
        self.assertEqual([c["case"] for c in cases], ["diagram-" + k for k in "abcd"])
        self.assertEqual(len({case["source_sha256"] for case in cases}), 4)
        for case, changed in zip(cases, (True, False, False, True)):
            comparison = case["comparison"]
            self.assertEqual(comparison["previous_source_sha256"], base["source_sha256"])
            self.assertEqual(len(comparison["candidate_unchanged"]), 4)
            self.assertEqual(comparison["global_context_changed"], changed)
            self.assertTrue(comparison["whole_paper_invalidated"])
            self.assertTrue(comparison["reuse_requires_context_check"])
            self.assertFalse(comparison["contract_changed"])
            uses = case["uses"]
            self.assertEqual(uses["previous_source_sha256"], base["source_sha256"])
            self.assertEqual(uses["supplier"]["source_sha256"], case["source_sha256"])
            body = {p["title"]: {a["origin"] for a in p["anchors"]}
                    for p in uses["passages"] if p["anchors"][0]["position"] == "after"}
            self.assertEqual(body, {"Images": {"reference", "literal"}, "Kernels": {"literal"},
                                    "Dimensions": {"reference"}, "Aside": {"reference"}})

    def test_full_finite_comparison(self):
        result = exercise("separate.py")
        self.assertEqual(result["pairs"], 256)
        self.assertEqual(result["counts"], dict(S=16, K=64, R=118, J=133, B=64))
        self.assertEqual(set(result["witnesses"]), {"K without S", "R without K", "J without K"})
        self.assertTrue(result["witnesses"]["K without S"]["completions"])

    def test_affine_obstruction(self):
        trial = exercise("affine.py")
        self.assertEqual(trial["dimension_four"],
                         [dict(fixed=[4, 4, 4], common=n) for n in (4, 0)])
        binary, ternary = trial["dimension_three"]
        self.assertEqual(trial["binary_permutations"],
                         dict(generators=43, pairs=379, normalized=211, exceptions=0))
        self.assertEqual(binary["all_words_fix_points"], trial["binary_permutations"]["normalized"])
        self.assertEqual(binary["no_common_point"], 0)
        self.assertEqual(ternary["normalized_candidates"], 37233)
        self.assertEqual(ternary["all_words_fix_points"], 33073)
        self.assertEqual(ternary["no_common_point"], 14976)
        self.assertEqual(ternary["first_separation"]["control_common"], 3)

    def test_isolated_history_and_residue_check(self):
        results = ROOT / "evals/results/roadmap-v5"
        with (results / "history.tsv").open(encoding="utf-8") as file:
            log = {(int(r["k"]), r["arm"]): r for r in csv.DictReader(file, delimiter="\t")}
        scores = {r["k"]: r for r in exercise("cubes.py", "--verify", results / "cubes.json")}
        self.assertEqual({k for k in scores if not scores[k]["checked"]}, {114, 390})
        self.assertEqual(scores[114]["spurious"], [2, 1])
        self.assertEqual(len(scores), 8)
        with tempfile.TemporaryDirectory() as work, patch.dict(os.environ, TMPDIR=work):
            tasks = exercise("history.py", "--seed", "44")
            self.assertEqual(len({t["project"] for t in tasks}), 16)
            packets = {}
            for task in tasks:
                root = Path(task["project"])
                self.assertEqual(root.parent.resolve(), Path(work).resolve())
                self.assertEqual(sorted(p.name for p in root.rglob("*")), ["out", "problem.md"])
                k, arm = task["target"], task["arm"]
                packets[k, arm] = (root / "problem.md").read_bytes()
                row = log[k, arm]
                trial = exercise("cubes.py", "--problem", root / "problem.md")
                self.assertEqual(trial["sha256"], row["sha256"])
                self.assertEqual(trial["k"], k)
                self.assertEqual(trial["witnesses"], [])
                for key in ("z_start", "pairs", "survivors"):
                    self.assertEqual(trial[key], int(row[key]))
                self.assertEqual(trial["survivors"], scores[k]["screened"])
                self.assertGreater(trial["survivors"], scores[k]["projected"])
            for k in scores:
                blind, informed = packets[k, "blind"], packets[k, "informed"]
                self.assertTrue(informed.startswith(blind))
                self.assertNotIn(b"lattice reduction", blind)
                self.assertIn(b"lattice reduction", informed[len(blind):])

    def test_cubes_requires_one_materialized_problem(self):
        template = ROOT / "evals/fixtures/three-cubes.md"
        result = subprocess.run([sys.executable, "-B", EXERCISES / "cubes.py", "--problem", template],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("history.py", result.stderr)

    def test_cubes_requires_integer_triples_and_handles_cancelling_pairs(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "answers.json"
            for raw in ('{"36":[true,2,3]}', '{"36":[1.0,2,3]}', '{"9":[1,2]}',
                        '{"36":[1,2,3],"36":null}', '{"36":[1,2,4]}'):
                with self.subTest(raw=raw):
                    path.write_text(raw, encoding="utf-8")
                    result = subprocess.run([sys.executable, "-B", EXERCISES / "cubes.py",
                                             "--verify", path], capture_output=True, text=True)
                    self.assertEqual(result.returncode, 2)
                    self.assertEqual(result.stdout, "")
                    self.assertNotIn("Traceback", result.stderr)
            path.write_text('{"1":[1,2,-2]}', encoding="utf-8")
            self.assertTrue(exercise("cubes.py", "--verify", path)[0]["checked"])

    def test_saved_uconf_pair_replays_without_sage(self):
        pair = ROOT / "evals/results/roadmap-v5/uconf"
        checker = ROOT / "skills/computation-audit/scripts/check_witness.py"
        result = json.loads(subprocess.check_output([
            sys.executable, "-I", "-B", checker, pair / "model.json", pair / "witness.json",
            "--expected-sha256", "456c14c90faa148665af18e40dc3302162837500464c4df8ace721a5c957cd0a"]))
        self.assertEqual(result["field"], "QQ")
        self.assertEqual(result["degree"], 0)
        self.assertEqual(result["homology_dimension_lower_bound"], 1)

    def test_orbit_exercise(self):
        trial = exercise("orbits.py")
        self.assertEqual([row["labeled"] for row in trial["coverage"]], [1, 1, 3, 9, 21, 81, 351])
        self.assertEqual(trial["coverage"][5]["free_only"], 40)
        self.assertIn([1, 1], trial["coverage"][3]["omitted_types"])
        self.assertEqual(trial["reductions"]["kept"], [1, 1])
        self.assertEqual([(row["type"], row["keep"]) for row in trial["reductions"]["trace"]],
                         [([1, 2], True), ([0, 2], False), ([1, 1], True),
                          ([0, 1], False), ([1, 0], False)])
        for key, count in (("increasing_size", 5), ("prediction_per_cost", 7)):
            self.assertLessEqual(trial[key]["spent"], trial[key]["budget"])
            self.assertEqual(len(trial[key]["failed_implications"]), count)
