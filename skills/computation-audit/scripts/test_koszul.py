from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import koszul


def example():
    return dict(characteristic=3, variables={"x": "p", "y": "q"},
                source=["x", "y"], target=["y", "x"],
                reference=dict(shifts={"x": 1, "y": 0}, swaps=[0], negative=False),
                submitted=dict(shifts={"x": 0, "y": 0}, swaps=[0], negative=False))


def evaluate(poly, values):
    return sum(all(values[x] for x in term) for term in poly) % 2


class KoszulTests(unittest.TestCase):
    def test_relative_sign_and_characteristic(self):
        data = example()
        for p in (0, 2, 3):
            data["characteristic"] = p
            result = koszul.compare(data)
            self.assertEqual(result["relative_exponent"], [["q"]])
            self.assertEqual(result["distinguishing_parities"], {"p": 0, "q": 1})
            self.assertEqual(result["same_coefficient_sign"], p == 2)
            self.assertEqual(result["total_degree_change"], -1)

    def test_shift_by_two_and_canceling_shifts(self):
        data = example()
        data["submitted"]["shifts"]["x"] = 3
        result = koszul.compare(data)
        self.assertEqual(result["shift_changes"], {"x": 2})
        self.assertEqual(result["relative_exponent"], [])
        self.assertIsNone(result["distinguishing_parities"])
        data["submitted"]["shifts"]["y"] = -2
        result = koszul.compare(data)
        self.assertEqual(result["total_degree_change"], 0)
        self.assertEqual(result["shift_changes"], {"x": 2, "y": -2})

    def test_repeated_variable_and_constant(self):
        data = example()
        data["variables"]["y"] = "p"
        result = koszul.compare(data)
        self.assertEqual(result["reference"]["exponent"], [])
        self.assertEqual(result["submitted"]["exponent"], [["p"]])
        data["variables"]["y"] = None
        data["submitted"]["negative"] = True
        result = koszul.compare(data)
        self.assertEqual(result["relative_exponent"], [[]])
        self.assertEqual(result["distinguishing_parities"], {"p": 0})

    def test_braid_and_independent_inversion_count(self):
        for a, b, c in product(range(-1, 2), repeat=3):
            left = dict(shifts={"x": a, "y": b, "z": c}, swaps=[0, 1, 0], negative=False)
            right = dict(shifts={"x": a, "y": b, "z": c}, swaps=[1, 0, 1], negative=False)
            data = dict(source=list("xyz"), target=list("zyx"), characteristic=0,
                        variables={"x": "p", "y": "q", "z": "r"}, reference=left, submitted=right)
            result = koszul.compare(data)
            self.assertEqual(result["relative_exponent"], [])
            for p, q, r in product(range(2), repeat=3):
                x, y, z = p + a, q + b, r + c
                self.assertEqual(evaluate(result["reference"]["exponent"], dict(p=p, q=q, r=r)),
                                 (x*y + x*z + y*z) % 2)
            right["shifts"] = dict.fromkeys("xyz", 0)
            changed = koszul.compare(data)
            if changed["relative_exponent"]:
                self.assertEqual(evaluate(changed["relative_exponent"], changed["distinguishing_parities"]), 1)

    def test_ill_typed_traces(self):
        for apply in (lambda d: d.update(characteristic=4), lambda d: d.update(target=["y", "z"]),
                      lambda d: d.update(source=["x", "x"]), lambda d: d.update(variables={"x": "p"}),
                      lambda d: d["submitted"].update(swaps=[True]),
                      lambda d: d["submitted"].update(swaps=[1]),
                      lambda d: d["reference"].update(swaps=[]),
                      lambda d: d["reference"].update(shifts={"x": 0.5, "y": 0})):
            data = example()
            apply(data)
            with self.assertRaises(ValueError):
                koszul.compare(data)

    def test_expanded_names_are_bounded(self):
        data = example()
        data["variables"]["x"] = "p" * 129
        with self.assertRaisesRegex(ValueError, "128 characters"):
            koszul.compare(data)
        data = example()
        data["source"][0] = data["target"][1] = "x" * 129
        with self.assertRaisesRegex(ValueError, "128 characters"):
            koszul.compare(data)

    def test_standalone_entry(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "trace.json"
            path.write_text(json.dumps(example()))
            result = subprocess.check_output([sys.executable, "-I", "-B", koszul.__file__, path],
                                             cwd=work)
            report = json.loads(result)
            self.assertEqual(report["source"], ["x", "y"])
            self.assertEqual(report["target"], ["y", "x"])
            self.assertEqual(report["relative_exponent"], [["q"]])
