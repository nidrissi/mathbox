#!/usr/bin/env python3
"""Replay a small homology or rank witness against separately pinned JSON data."""
import argparse
from dataclasses import dataclass
from fractions import Fraction
import hashlib
import json
from math import isqrt
from pathlib import Path
import re
import sys


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def read(path):
    path = path.absolute()
    require(path.is_file() and not any(p.is_symlink() for p in (path, *path.parents)),
            "expected a regular file without symbolic links")
    with path.open("rb") as stream:
        raw = stream.read(1024 * 1024 + 1)
    require(len(raw) <= 1024 * 1024, "file exceeds the 1 MiB replay limit")
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    require(isinstance(data, dict), "expected a JSON object")
    return data, hashlib.sha256(raw).hexdigest()


def fields(data, *names):
    require(isinstance(data, dict) and set(data) == set(names),
            "expected exactly these fields: " + ", ".join(names))


class Field:
    def __init__(self, spec):
        self.p = None
        if spec != "QQ":
            fields(spec, "prime")
            p = spec["prime"]
            require(type(p) is int and 2 <= p <= 2**31 - 1
                    and all(p % i for i in range(2, isqrt(p) + 1)),
                    "expected QQ or a prime from 2 through 2^31-1")
            self.p = p

    def scalar(self, x):
        if type(x) is int and x.bit_length() <= 256:
            return x % self.p if self.p else Fraction(x)
        if not self.p and isinstance(x, str) and re.fullmatch(r"-?[0-9]{1,76}/[1-9][0-9]{0,75}", x):
            return Fraction(x)
        raise ValueError("use exact integers or, over QQ, fraction strings within the replay limits")

    def vector(self, xs, n):
        require(isinstance(xs, list) and len(xs) == n, "wrong vector or row length")
        return [self.scalar(x) for x in xs]

    def reduce(self, x):
        if self.p:
            return x % self.p
        require(max(x.numerator.bit_length(), x.denominator.bit_length()) <= 8192,
                "rational intermediate exceeds the replay limit")
        return x

    def dot(self, a, b):
        # A small final value can hide much larger partial sums.
        total = 0
        for x, y in zip(a, b, strict=True):
            total = self.reduce(total + self.reduce(x * y))
        return total

    def nonsingular(self, a):
        # Eliminate on a copy of the proposed square minor. The empty minor has determinant 1.
        for j in range(len(a)):
            pivot = next((i for i in range(j, len(a)) if a[i][j]), None)
            require(pivot is not None, "singular proposed minor")
            a[j], a[pivot] = a[pivot], a[j]
            inv = pow(a[j][j], -1, self.p) if self.p else 1 / a[j][j]
            for i in range(j + 1, len(a)):
                if a[i][j]:
                    factor = self.reduce(a[i][j] * inv)
                    a[i] = [self.reduce(x - self.reduce(factor * y))
                            for x, y in zip(a[i], a[j], strict=True)]


def basis(names):
    require(isinstance(names, list) and len(names) <= 64
            and all(isinstance(s, str) and s.strip() and s == s.strip() for s in names)
            and len(set(names)) == len(names), "expected at most 64 distinct ordered basis labels")
    return names


@dataclass
class Matrix:
    rows: list
    columns: list
    entries: list

    def vectors(self):
        # When there are no rows, each explicitly named column is still present.
        if not self.rows:
            return [()] * len(self.columns)
        return list(zip(*self.entries, strict=True))

    def product(self, right, field):
        require(self.columns == right.rows, "incoherent intermediate basis or order")
        columns = right.vectors()
        return [[field.dot(row, col) for col in columns] for row in self.entries]


def matrix(data, field, degree=None):
    names = ("rows", "columns", "entries")
    if degree is None:
        fields(data, *names)
    else:
        fields(data, *names, "source_degree", "target_degree")
        for key, expected in (("source_degree", degree), ("target_degree", degree - 1)):
            require(type(data[key]) is int and data[key] == expected, "wrong adjacent degree")
    rows, columns = basis(data["rows"]), basis(data["columns"])
    entries = data["entries"]
    require(isinstance(entries, list) and len(entries) == len(rows), "wrong number of matrix rows")
    return Matrix(rows, columns, [field.vector(row, len(columns)) for row in entries])


def homology(data, witness, field):
    fields(data, "kind", "field", "degree", "outgoing", "incoming")
    fields(witness, "input_sha256", "degree", "basis", "cycle", "cocycle")
    i = data["degree"]
    require(type(i) is int and type(witness["degree"]) is int and witness["degree"] == i,
            "wrong homological degree")
    outgoing = matrix(data["outgoing"], field, i)
    incoming = matrix(data["incoming"], field, i + 1)
    names = basis(witness["basis"])
    require(names == outgoing.columns == incoming.rows, "incoherent middle basis or order")
    z = field.vector(witness["cycle"], len(names))
    ell = field.vector(witness["cocycle"], len(names))
    require(not any(any(row) for row in outgoing.product(incoming, field)), "differentials do not compose to zero")
    require(all(field.dot(row, z) == 0 for row in outgoing.entries), "the proposed cycle has nonzero boundary")
    require(all(field.dot(ell, col) == 0 for col in incoming.vectors()), "functional does not kill every boundary")
    require(field.dot(ell, z) == 1, "cycle and cocycle do not pair to one")
    return {"degree": i, "homology_dimension_lower_bound": 1}


def rank(data, witness, field):
    fields(data, "kind", "field", "matrix")
    fields(witness, "input_sha256", "rank", "minor", "left", "right")
    a = matrix(data["matrix"], field)
    r = witness["rank"]
    require(type(r) is int and 0 <= r <= min(len(a.rows), len(a.columns)), "invalid rank")
    minor = witness["minor"]
    fields(minor, "rows", "columns")
    rows, cols = basis(minor["rows"]), basis(minor["columns"])
    require(len(rows) == len(cols) == r and set(rows) <= set(a.rows) and set(cols) <= set(a.columns),
            "minor must select r rows and r columns from the matrix")
    field.nonsingular([[a.entries[a.rows.index(x)][a.columns.index(y)] for y in cols] for x in rows])
    left, right = matrix(witness["left"], field), matrix(witness["right"], field)
    require(left.rows == a.rows and right.columns == a.columns and len(left.columns) == r,
            "wrong outer bases or factorization dimension")
    require(left.product(right, field) == a.entries, "matrix product disagrees with input")
    return {"rank": r}


def check(input_path, witness_path, expected_sha256=None):
    data, digest = read(input_path)
    witness, witness_digest = read(witness_path)
    if expected_sha256 is not None:
        require(expected_sha256 == digest, "input disagrees with the separate source pin")
    require(witness.get("input_sha256") == digest, "witness belongs to different input bytes")
    kind = data.get("kind")
    require(kind in ("homology", "rank"), "expected homology or rank data")
    field = Field(data.get("field"))
    result = (homology if kind == "homology" else rank)(data, witness, field)
    return {"kind": kind, "field": data["field"], "input_sha256": digest,
            "witness_sha256": witness_digest, **result,
            "scope": "Supplied matrices only. Check construction and coverage separately."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("witness", type=Path)
    parser.add_argument("--expected-sha256", help="independently recorded SHA-256 of input bytes")
    args = parser.parse_args()
    try:
        print(json.dumps(check(args.input, args.witness, args.expected_sha256), indent=2))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"witness not verified: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
