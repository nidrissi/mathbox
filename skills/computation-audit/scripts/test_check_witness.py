"""Independent arithmetic controls for the small witness reader."""
from copy import deepcopy
from fractions import Fraction
import hashlib
from itertools import product
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

import check_witness as cw


def matrix(rows, columns, entries, degree=None):
    data = dict(rows=list(rows), columns=list(columns), entries=entries)
    if degree is not None:
        data.update(source_degree=degree, target_degree=degree - 1)
    return data


def complex_pair():
    model = dict(kind="homology", field={"prime": 3}, degree=1,
                 outgoing=matrix("x", "uvw", [[1, 1, 0]], 1),
                 incoming=matrix("uvw", "y", [[1], [2], [0]], 2))
    witness = dict(input_sha256="", degree=1, basis=list("uvw"),
                   cycle=[0, 0, 1], cocycle=[1, 1, 1])
    return model, witness


def rank_pair():
    model = dict(kind="rank", field="QQ", matrix=matrix("ab", "xyz", [[1, 2, 0], [3, 6, 0]]))
    witness = dict(input_sha256="", rank=1, minor=dict(rows=["b"], columns=["y"]),
                   left=matrix("ab", "p", [["1/2"], ["3/2"]]), right=matrix("p", "xyz", [[2, 4, 0]]))
    return model, witness


class WitnessReplay(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.data = self.root / "input.json"
        self.proof = self.root / "proof.json"

    def bind(self, pair):
        data, proof = pair
        self.data.write_bytes((json.dumps(data) + "\n").encode())
        digest = hashlib.sha256(self.data.read_bytes()).hexdigest()
        self.proof.write_bytes(json.dumps(dict(proof, input_sha256=digest)).encode())
        return digest

    def replay(self, pair):
        self.bind(pair)
        return cw.check(self.data, self.proof)

    def cli(self, *args, valid=False):
        before = {p: p.read_bytes() for p in self.root.iterdir() if p.is_file()}
        result = subprocess.run([sys.executable, "-I", "-B", cw.__file__, self.data, self.proof, *args],
                                text=True, capture_output=True, cwd=self.root)
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.iterdir() if p.is_file()})
        self.assertEqual(result.returncode, 0 if valid else 1, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        if valid:
            return json.loads(result.stdout)
        self.assertEqual(result.stdout, "")
        return result.stderr

    def test_f3_homology_and_rational_change(self):
        pair = complex_pair()
        result = self.replay(pair)
        self.assertEqual(result["homology_dimension_lower_bound"], 1)
        self.assertNotIn("rank", result)
        model, proof = pair
        model["field"] = "QQ"
        with self.assertRaisesRegex(ValueError, "compose"):
            self.replay(pair)
        model["incoming"]["entries"][1] = [-1]
        proof["cycle"] = [0, 0, "2/3"]
        proof["cocycle"] = [1, 1, "3/2"]
        self.assertEqual(self.replay(pair)["field"], "QQ")

    def test_documented_examples_have_replayable_input_bytes(self):
        guide = Path(cw.__file__).resolve().parents[1] / "references/witnesses.md"
        blocks = re.findall(r"\x60{3}json\n(.*?)\x60{3}", guide.read_text(encoding="utf-8"), re.S)
        self.assertEqual(len(blocks), 4)
        for kind, data, proof in zip(["homology", "rank"], blocks[::2], blocks[1::2]):
            self.data.write_bytes(data.encode())
            self.proof.write_bytes(proof.encode())
            self.assertEqual(self.cli(valid=True)["kind"], kind)

    def test_corruptions_fail_even_with_recomputed_hash(self):
        for reason, corrupt in [
            ("incoming", lambda m, w: m.pop("incoming")),
            ("outgoing", lambda m, w: m.pop("outgoing")),
            ("middle basis", lambda m, w: m["incoming"]["rows"].reverse()),
            ("middle basis", lambda m, w: w["basis"].reverse()),
            ("distinct", lambda m, w: m["outgoing"].update(columns=["u", "u", "w"])),
            ("degree", lambda m, w: m["incoming"].update(target_degree=0)),
            ("degree", lambda m, w: w.update(degree=True)),
            ("compose", lambda m, w: m["incoming"].update(entries=[[1], [0], [0]])),
            ("nonzero boundary", lambda m, w: w.update(cycle=[1, 0, 0])),
            ("kill every boundary", lambda m, w: w.update(cocycle=[1, 2, 1])),
            ("pair to one", lambda m, w: w.update(cycle=[1, 2, 0])),
            ("pair to one", lambda m, w: w.update(cycle=[0, 0, 2])),
            ("length", lambda m, w: w.update(cocycle=[1, 1])),
            ("number", lambda m, w: m["incoming"].update(entries=[])),
            ("exact", lambda m, w: w.update(cycle=[0, 0, True])),
            ("exact", lambda m, w: w.update(cycle=[0, 0, 1.0])),
            ("exact", lambda m, w: w.update(cycle=[0, 0, "1/1"])),
            ("expected", lambda m, w: m["incoming"].update(shape=[3, 1])),
        ]:
            with self.subTest(reason=reason):
                pair = complex_pair()
                corrupt(*pair)
                with self.assertRaisesRegex(ValueError, reason):
                    self.replay(pair)

    def test_explicit_zero_maps(self):
        data = dict(kind="homology", degree=-1, field="QQ",
                    outgoing=matrix("", "u", [], -1), incoming=matrix("u", "", [[]], 0))
        proof = dict(degree=-1, basis=["u"], cycle=[1], cocycle=[1])
        self.assertEqual(self.replay((data, proof))["degree"], -1)
        data["incoming"]["entries"] = []
        with self.assertRaisesRegex(ValueError, "rows"):
            self.replay((data, proof))

    def test_strict_files_and_two_pins(self):
        pair = complex_pair()
        pin = self.bind(pair)
        result = self.cli("--expected-sha256", pin, valid=True)
        self.assertEqual(result["input_sha256"], pin)
        self.data.write_bytes(self.data.read_bytes() + b" ")
        self.assertIn("different input", self.cli())
        pair[0]["incoming"]["columns"] = ["other"]
        self.bind(pair)
        self.assertIn("source pin", self.cli("--expected-sha256", pin))
        self.proof.write_text('{"degree":1,"degree":1}')
        self.assertIn("duplicate", self.cli())
        self.proof.write_bytes(b"[" * 2000 + b"]" * 2000)
        self.cli()
        self.proof.write_bytes(b" " * (1024 * 1024 + 1))
        self.assertIn("1 MiB", self.cli())
        self.proof.unlink()
        self.proof.symlink_to(self.data)
        self.assertIn("symbolic", self.cli())

    def test_field_and_scalar_limits(self):
        for field in [None, "Q", "Z", {"prime": 1}, {"prime": 4}, {"prime": True},
                      {"prime": 2**31}, {"prime": -3}, {"prime": 3, "extension": 2}]:
            with self.assertRaises(ValueError):
                cw.Field(field)
        for scalar in [1.0, False, None, "1/0", "1.5", "1/-2", "1", 2**256, [1]]:
            with self.assertRaises(ValueError):
                cw.Field("QQ").scalar(scalar)
        with self.assertRaises(ValueError):
            cw.basis([str(i) for i in range(65)])

    def test_cancellation_cannot_hide_oversized_rational_intermediates(self):
        # All entries fit in 76 digits. The first 18 products give a large
        # denominator before the remaining 18 cancel them exactly.
        factors = [f"1/{10**75 + i}" for i in range(36)]
        left, right = factors[::2], factors[1::2]
        partial = sum(Fraction(x) * Fraction(y) for x, y in zip(left, right))
        self.assertGreater(partial.denominator.bit_length(), 8192)
        names = [str(i) for i in range(37)]
        row = left + ["-" + x for x in left] + [0]
        model = dict(kind="homology", degree=1, field="QQ",
                     outgoing=matrix("x", names, [row], 1),
                     incoming=matrix(names, "", [[] for _ in names], 2))
        proof = dict(degree=1, basis=names, cycle=right * 2 + [1], cocycle=[0] * 36 + [1])
        self.bind((model, proof))
        self.assertIn("rational intermediate", self.cli())

        # An elimination product can likewise exceed the limit even when
        # subtracting it leaves a value within the limit.
        large = Fraction(2**8191)
        with self.assertRaisesRegex(ValueError, "rational intermediate"):
            cw.Field("QQ").nonsingular([[Fraction(1), large], [Fraction(2), large]])

    def test_rank_needs_both_bounds(self):
        pair = rank_pair()
        self.assertEqual(self.replay(pair)["rank"], 1)
        for reason, corrupt in [
            ("expected", lambda m, w: w.pop("right")),
            ("expected", lambda m, w: w.pop("minor")),
            ("product", lambda m, w: m["matrix"].update(entries=[[1, 2, 1], [3, 6, 0]])),
            ("singular", lambda m, w: w["minor"].update(columns=["z"])),
            ("select", lambda m, w: w["minor"].update(rows=["X"])),
            ("select", lambda m, w: w["minor"].update(rows=["a", "b"])),
            ("incoherent", lambda m, w: w["left"].update(columns=["q"])),
            ("dimension", lambda m, w: w["left"]["rows"].reverse()),
            ("invalid rank", lambda m, w: w.update(rank=True)),
        ]:
            broken = deepcopy(pair)
            corrupt(*broken)
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                self.replay(broken)

    def test_characteristic_change_and_zero_rank(self):
        model = dict(kind="rank", field="QQ", matrix=matrix("u", "v", [[2]]))
        proof = dict(rank=1, minor=dict(rows=["u"], columns=["v"]),
                     left=matrix("u", "x", [[2]]), right=matrix("x", "v", [[1]]))
        self.assertEqual(self.replay((model, proof))["rank"], 1)
        model["field"] = {"prime": 2}
        with self.assertRaisesRegex(ValueError, "singular"):
            self.replay((model, proof))
        zero = dict(rank=0, minor=dict(rows=[], columns=[]),
                    left=matrix("u", "", [[]]), right=matrix("", "v", []))
        self.assertEqual(self.replay((model, zero))["rank"], 0)
        model["field"] = "QQ"
        with self.assertRaisesRegex(ValueError, "product"):
            self.replay((model, zero))
        model["matrix"] = matrix("", "v", [])
        zero["left"] = matrix("", "", [])
        self.assertEqual(self.replay((model, zero))["rank"], 0)

    def test_nonsingular_minor_vs_exhaustive_kernel(self):
        for p in (2, 3, 5):
            field = cw.Field({"prime": p})
            for a, b, c, d in product(range(p), repeat=4):
                singular = any((x or y) and not (a*x + b*y) % p and not (c*x + d*y) % p
                               for x, y in product(range(p), repeat=2))
                try:
                    field.nonsingular([[a, b], [c, d]])
                except ValueError:
                    self.assertTrue(singular)
                else:
                    self.assertFalse(singular)

    def test_homology_acceptance_vs_all_small_f3_boundaries(self):
        # C_2 -> C_1 -> C_0 of dimensions 1, 2, 1. Check all cycles and functionals.
        field = cw.Field({"prime": 3})
        pairs = list(product(range(3), repeat=2))
        for (a, b), (c, d), (x, y), (u, v) in product(pairs, repeat=4):
            data = dict(kind="homology", field={"prime": 3}, degree=1,
                        outgoing=matrix("t", "xy", [[a, b]], 1),
                        incoming=matrix("xy", "s", [[c], [d]], 2))
            proof = dict(input_sha256="", degree=1, basis=["x", "y"],
                         cycle=[x, y], cocycle=[u, v])
            boundaries = {(c*r % 3, d*r % 3) for r in range(3)}
            cycles = {(i, j) for i, j in pairs if (a*i + b*j) % 3 == 0}
            ok = (boundaries <= cycles and (x, y) in cycles - boundaries
                  and all((u*i + v*j) % 3 == 0 for i, j in boundaries)
                  and (u*x + v*y) % 3 == 1)
            try:
                cw.homology(data, proof, field)
            except ValueError:
                self.assertFalse(ok)
            else:
                self.assertTrue(ok)
