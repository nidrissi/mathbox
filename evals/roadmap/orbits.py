"""Small C3-actions over F3. Compare enumeration, witness reductions and example selection."""
from collections import Counter
from fractions import Fraction
from itertools import permutations, product
import json
from math import factorial


def generator(fixed, regular):
    """Permutation with the named numbers of singleton orbits and three-cycles."""
    perm = list(range(fixed))
    for k in range(fixed, fixed + 3 * regular, 3):
        perm.extend([k + 1, k + 2, k])
    return tuple(perm)


def orbits(perm):
    if not perm or sorted(perm) != list(range(len(perm))) or any(perm[perm[y]] != i for i, y in enumerate(perm)):
        raise ValueError("not a nonempty C3-action")
    return sorted({tuple(sorted({i, y, perm[y]})) for i, y in enumerate(perm)})


def catalog(n):
    # Independent labeled construction. Compare by conjugacy type, then restore multiplicities.
    types = Counter()
    for perm in permutations(range(n)):
        if all(perm[perm[perm[i]]] == i for i in range(n)):
            fixed = sum(perm[i] == i for i in range(n))
            types[fixed, (n - fixed) // 3] += 1
    predicted = {}
    for r in range(n // 3 + 1):
        f = n - 3*r
        stabilizer = factorial(f) * factorial(r) * 3**r
        predicted[f, r] = factorial(n) // stabilizer
    if predicted != types:
        raise ValueError("orbit-stabilizer count disagrees with direct enumeration")
    return {"size": n, "labeled": sum(types.values()), "types": len(types),
            "free_only": types.get((0, n // 3), 0),
            "omitted_types": [[f, r] for f, r in types if f]}


def predictions(f, r):
    # Four cheap predictions to discriminate, before solving the linear equations.
    return {"group": False, "total": (f + 3*r) % 3 != 0, "line": f > 0, "whole": r == 0}


def check(f, r):
    perm = generator(f, r)
    blocks = orbits(perm)
    if sorted(map(len, blocks)) != [1] * f + [3] * r:
        raise ValueError("generator changed the orbit type")
    # Enumerate **all** linear forms on the representation. A projection to
    # the fixed subspace needs a separately attainable dual for each orbit sum.
    values = set()
    for ell in product(range(3), repeat=len(perm)):
        if all(ell[i] == ell[y] for i, y in enumerate(perm)):
            values.add(tuple(sum(ell[x] for x in block) % 3 for block in blocks))
    sides = {"group": 3 % 3 != 0, "total": len(perm) % 3 != 0,
             "line": any(sum(row) % 3 == 1 for row in values),
             "whole": all(tuple(int(j == i) for j in range(len(blocks))) in values
                          for i in range(len(blocks)))}
    if sides != predictions(f, r):
        raise ValueError(f"prediction changed for {perm}")
    return {"type": [f, r], "generator": perm, "values": sides,
            "nontrivial": any(i != x for i, x in enumerate(perm))}


def shrink():
    """Target: a nontrivial action with split line must have split fixed space."""
    trace = []

    def remains(f, r):
        data = check(f, r)
        sides = data["values"]
        keep = data["nontrivial"] and sides["line"] and not sides["whole"]
        trace.append(dict(data, keep=keep))
        return keep

    f, r = 1, 2
    if not remains(f, r):
        raise ValueError("invalid starting witness")
    while f + r > 1:
        if f and remains(f - 1, r):
            f -= 1
        elif r and remains(f, r - 1):
            r -= 1
        else:
            break
    return {"trace": trace, "kept": [f, r]}


def failures(values):
    return {f"{a} => {b}" for a, yes in values.items() if yes
            for b, other in values.items() if not other}


def search(budget, *, adaptive):
    pairs = [(n - 3*r, r) for n in range(1, 8) for r in range(n // 3 + 1)]
    found, bank, spent = set(), [], 0
    while pairs:
        choices = []
        for f, r in pairs:
            cost = 3**(f + 3*r)
            if spent + cost <= budget:
                new = failures(predictions(f, r)) - found
                choices.append((Fraction(len(new), cost), f, r, cost))
        if not choices:
            break
        score, f, r, cost = max(choices, key=lambda x: x[0]) if adaptive else choices[0]
        if adaptive and score == 0:
            break
        pairs.remove((f, r))
        entry = check(f, r)
        observed = failures(entry["values"])
        bank.append(dict(entry, cost=cost, new=sorted(observed - found)))
        found |= observed
        spent += cost
    return {"budget": budget, "spent": spent, "failed_implications": sorted(found), "bank": bank}


if __name__ == "__main__":
    print(json.dumps({"coverage": [catalog(n) for n in range(1, 8)], "reductions": shrink(),
                      "increasing_size": search(120, adaptive=False),
                      "prediction_per_cost": search(120, adaptive=True)}, indent=2))
