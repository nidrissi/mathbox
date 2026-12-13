"""Replay a fixed research move on one packet or check the family after reconciliation."""
import argparse
from hashlib import sha256
from itertools import permutations, product
import json
from math import gcd, isqrt
from pathlib import Path
import re


MOD = 63
RESIDUES = range(MOD)
SQUARES = {v*v % MOD for v in RESIDUES}


def reconstruct(k, s, z):
    """Return one pair with sum s, up to exchange and the cancelling family."""
    n = k - z**3
    if not s:
        return (0, 0) if n == 0 else None
    if n % s:
        return None
    t = 4 * (n // s) - s*s
    if t < 0 or t % 3:
        return None
    u = isqrt(t // 3)
    if 3*u*u != t or (s - u) % 2:
        return None
    return (s + u) // 2, (s - u) // 2


def coarse(k, s, z):
    n = k - z**3
    return n % gcd(s, MOD) == 0 and 3*s*(4*n - s**3) % MOD in SQUARES


def trial(data):
    """Compare direct reconstruction with a congruence screen on the same 63² pairs."""
    k = int(re.search(rb"k=([0-9]+)\$", data)[1])
    start = 10**14 if b"10^{14}" in data else -31
    survivors = 0
    witnesses = []
    for s, z in product(range(-31, 32), range(start, start + MOD)):
        passes = coarse(k, s, z)
        survivors += passes
        pair = reconstruct(k, s, z)
        if pair:
            if not passes or sum(v**3 for v in pair) + z**3 != k:
                raise ValueError("missed or invalid solution")
            witnesses.append((*pair, z))
    return dict(k=k, sha256=sha256(data).hexdigest(), z_start=start, pairs=MOD**2,
                survivors=survivors, witnesses=witnesses)


def verify(k, answer):
    """Grade the finite filter by projecting all ordered triples of residues."""
    projected = {((x+y) % MOD, z) for x, y, z in product(RESIDUES, repeat=3)
                 if (x**3 + y**3 + z**3 - k) % MOD == 0}
    candidates = {(s, z) for s, z in product(RESIDUES, repeat=2) if coarse(k, s, z)}
    if not projected <= candidates:
        raise ValueError("screen loses a residue pair")
    if answer is not None:
        if sum(v**3 for v in answer) != k:
            raise ValueError("incorrect later witness")
        for x, y, z in permutations(answer):
            if ((x+y) % MOD, z % MOD) not in projected:
                raise ValueError("lost a later witness")
            if reconstruct(k, x+y, z) != (max(x, y), min(x, y)):
                raise ValueError("reconstruction failed")
    return dict(k=k, screened=len(candidates), projected=len(projected),
                spurious=min(candidates - projected, default=None), checked=answer is not None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--problem", type=Path, help="Single materialized problem.md")
    source.add_argument("--verify", type=Path, help="Coordinator's file of later witnesses")
    args = parser.parse_args()
    if args.problem:
        print(json.dumps(trial(args.problem.read_bytes())))
    else:
        answers = json.loads(args.verify.read_text(encoding="utf-8"))
        print(json.dumps([verify(int(k), v) for k, v in answers.items()], indent=2))
