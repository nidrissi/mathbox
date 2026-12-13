#!/usr/bin/env python3
"""Compare two adjacent-swap traces with declared integer shifts and Koszul exponents."""
import argparse
import json
from pathlib import Path
import sys

# Isolated mode (-I) leaves the script's own directory off the import path.
# The shared reader belongs to this skill, so load it from here explicitly.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_witness import Field, basis, fields, read, require  # noqa: E402


def degree(variable, shift):
    """Terms of the affine degree modulo two. None denotes a fixed integer degree."""
    terms = [frozenset([variable])] if variable is not None else []
    if shift % 2:
        terms.append(frozenset())
    return terms


def trace(data, variables, source, target):
    fields(data, "shifts", "swaps", "negative")
    shifts, swaps = data["shifts"], data["swaps"]
    fields(shifts, *source)
    require(all(type(s) is int for s in shifts.values()), "integer shifts required for every occurrence")
    require(type(data["negative"]) is bool, "negative must be a boolean")
    require(isinstance(swaps, list) and len(swaps) <= 4096, "expected up to 4096 adjacent swaps")
    sign = {frozenset()} if data["negative"] else set()
    order = source.copy()
    crossings = []
    for i in swaps:
        require(type(i) is int and 0 <= i < len(order) - 1, "invalid adjacent swap index")
        x, y = order[i:i+2]
        crossings.append([x, y])
        for a in degree(variables[x], shifts[x]):
            for b in degree(variables[y], shifts[y]):
                # XOR adds coefficients mod two, union imposes p^2 = p on parity bits.
                sign.symmetric_difference_update([a | b])
        order[i], order[i + 1] = y, x
    require(order == target, "trace does not reach the declared order")
    return sign, {"shifts": shifts, "crossings": crossings, "negative": data["negative"],
                  "exponent": polynomial(sign)}


def polynomial(terms):
    return sorted(map(sorted, terms), key=lambda term: (len(term), term))


def compare(data):
    fields(data, "characteristic", "variables", "source", "target", "reference", "submitted")
    char = data["characteristic"]
    require(type(char) is int, "expected characteristic zero or a prime")
    if char:
        Field({"prime": char})
    source, target = basis(data["source"]), basis(data["target"])
    require(set(source) == set(target), "the two orders must contain the same occurrences")
    # A name may be printed at every crossing. Bound the expanded trace as well as the input.
    require(all(len(x) <= 128 for x in source), "occurrence names exceed 128 characters")
    variables = data["variables"]
    fields(variables, *source)
    names = set()
    for var in variables.values():
        if var is not None:
            require(isinstance(var, str) and 1 <= len(var) <= 128 and var == var.strip(),
                    "expected a degree variable of up to 128 characters")
            names.add(var)
    reference, left = trace(data["reference"], variables, source, target)
    submitted, right = trace(data["submitted"], variables, source, target)
    change = {x: right["shifts"][x] - left["shifts"][x] for x in source
              if right["shifts"][x] != left["shifts"][x]}
    difference = polynomial(reference ^ submitted)
    witness = None
    if difference:
        # A least-degree term has no proper subterm in the difference.
        # Setting exactly its variables to one therefore evaluates to one.
        witness = {name: int(name in difference[0]) for name in sorted(names)}
    return {"characteristic": char, "variables": variables, "source": source, "target": target,
            "reference": left, "submitted": right,
            "shift_changes": change, "total_degree_change": sum(change.values()),
            "relative_exponent": difference, "distinguishing_parities": witness,
            "same_coefficient_sign": char == 2 or not difference,
            "scope": "Only the supplied crossings, signs and shifts. Check admissible degrees separately."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        data, digest = read(args.input)
        print(json.dumps({"input_sha256": digest, **compare(data)}, indent=2))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"cannot compare signs: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
