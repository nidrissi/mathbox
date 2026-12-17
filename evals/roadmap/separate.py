"""Check the five comparison conditions pointwise on 2 by 2 matrices over F_2."""
from collections import Counter
from itertools import product
import json


V = list(product(range(2), repeat=2))


def image(matrix, x):
    return tuple(sum(a * b for a, b in zip(row, x)) % 2 for row in matrix)


def compare():
    # The images of both basis vectors determine a linear map. Use the full
    # table here to test composition independently of the kernel conditions.
    tables = {m: tuple(image(m, x) for x in V) for m in product(V, repeat=2)}
    invertible = [m for m, values in tables.items() if len(set(values)) == len(V)]
    if len(invertible) != 6:
        raise ValueError("unexpected number of isomorphisms")
    counts, witnesses = Counter(), {}
    for (f, fx), (g, gx) in product(tables.items(), repeat=2):
        kf, kg = ({x for x, y in zip(V, values) if y == (0, 0)} for values in (fx, gx))
        s, k = fx == gx, kf == kg
        r, j = len(set(fx)) == len(set(gx)), kf <= kg
        completions = [b for b in invertible if tuple(image(b, y) for y in fx) == gx]
        if k != (r and j) or k != bool(completions):
            raise ValueError(f"disagreement at {f}, {g}")
        counts.update(dict(S=s, K=k, R=r, J=j, B=bool(completions)))
        for key, separates in (("K without S", k and not s), ("R without K", r and not k),
                               ("J without K", j and not k)):
            if separates:
                witnesses.setdefault(key, {"f": f, "g": g, "completions": completions})
    return {"field": "F2", "a0": "identity", "a1": "identity", "pairs": len(tables)**2,
            "counts": dict(counts), "witnesses": witnesses}


if __name__ == "__main__":
    print(json.dumps(compare()))
