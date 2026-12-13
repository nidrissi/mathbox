"""Regression tests for the roadmap exercises, independent of solver responses."""
import json
from pathlib import Path
import subprocess
import sys
import unittest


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
