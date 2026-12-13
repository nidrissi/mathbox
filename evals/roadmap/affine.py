"""Test the frozen affine obstruction on all normalized lifts in two small cells."""
from itertools import permutations, product
import json


def soluble(a, b, d, p):
    """Gaussian elimination on (I-A)w=0 and (I-B)w=d, independent of fixed-point counts."""
    rows = []
    for matrix, shift in [(a, [0] * len(d)), (b, d)]:
        for i, row in enumerate(matrix):
            rows.append([(int(i == j) - x) % p for j, x in enumerate(row)] + [shift[i]])
    k = 0
    for j in range(len(d)):
        pivot = next((i for i in range(k, len(rows)) if rows[i][j]), None)
        if pivot is None:
            continue
        rows[pivot], rows[k] = rows[k], rows[pivot]
        inv = pow(rows[k][j], -1, p)
        for i in range(k + 1, len(rows)):
            factor = inv * rows[i][j] % p
            if factor:
                rows[i] = [(x - factor * y) % p for x, y in zip(rows[i], rows[k])]
        k += 1
    return all(not row[-1] for row in rows[k:])


def compose(s, t):
    return tuple(s[i] for i in t)


def powers(s, p):
    items = [tuple(range(len(s)))]
    for _ in range(p):
        items.append(compose(s, items[-1]))
    return items[:-1] if items[-1] == items[0] else None


def fixed(s):
    return [i for i, j in enumerate(s) if i == j]


def enumerate_cell(p):
    # Three coordinates, numbered by lexicographic position. Include the identity.
    points = list(product(range(p), repeat=3))
    number = {v: i for i, v in enumerate(points)}
    addition = [[number[tuple((x+y) % p for x, y in zip(u, v))] for v in points] for u in points]
    negative = [number[tuple(-x % p for x in v)] for v in points]
    forms = {row: [sum(x*y for x, y in zip(row, v)) % p for v in points] for row in points}
    linear = []
    for rows in product(points, repeat=3):
        action = tuple(number[v] for v in zip(*(forms[row] for row in rows)))
        ps = powers(action, p)
        if ps:
            shifts = {addition[i][negative[j]] for i, j in enumerate(action)}
            linear.append((rows, action, ps, shifts))

    counts = dict(prime=p, matrices=p**9, linear_parts=len(linear), commuting_pairs=0,
                  normalized_candidates=0, all_words_fix_points=0, no_common_point=0)
    example = None
    for a, s, sp, _ in linear:
        fixed_s = set(fixed(s))
        for b, t0, tp0, shifts in linear:
            if compose(s, t0) != compose(t0, s):
                continue
            counts["commuting_pairs"] += 1
            # t fixes a point iff d is in im(I-B). With c=0, commutation also needs A d=d.
            for d in sorted(fixed_s & shifts):
                counts["normalized_candidates"] += 1
                t = tuple(addition[d][y] for y in t0)
                tp = powers(t, p)
                if not tp or compose(s, t) != compose(t, s):
                    raise ValueError("invalid group relations")
                actual = len(fixed_s.intersection(fixed(t)))
                if soluble(a, b, points[d], p) != bool(actual):
                    raise ValueError("obstruction disagrees with direct fixed points")
                profile = [len(fixed(compose(x, y))) for x in sp for y in tp]
                if not all(profile):
                    continue
                counts["all_words_fix_points"] += 1
                if not actual:
                    counts["no_common_point"] += 1
                    control = [len(fixed(compose(x, y))) for x in sp for y in tp0]
                    if profile != control or not fixed_s.intersection(fixed(t0)):
                        raise ValueError("old data do not agree")
                    if example is None:
                        example = dict(A=a, B=b, d=points[d], profile=profile,
                                       common=actual, control_common=len(fixed_s.intersection(fixed(t0))))
    return dict(counts, first_separation=example)


def binary_pair():
    points = list(product(range(2), repeat=4))
    profile = []
    for b in (0, 1):
        s, t = [], []
        for u, v, x, y in points:
            s.append(points.index((u, v, x ^ u, y ^ v)))
            t.append(points.index((u, v, x ^ v ^ b, y ^ u ^ v)))
        if not powers(s, 2) or not powers(t, 2) or compose(s, t) != compose(t, s):
            raise ValueError("invalid binary example")
        profile.append(dict(fixed=[len(fixed(w)) for w in [s, t, compose(s, t)]],
                            common=len(set(fixed(s)) & set(fixed(t)))))
    return profile


def binary_crosscheck():
    """Start from every bijection of eight points, without choosing an origin for s."""
    def affine(g):
        return all(g[x ^ y] ^ g[0] == g[x] ^ g[y] for x in range(8) for y in range(8))

    identity = tuple(range(8))
    parts = [g for g in permutations(identity)
             if fixed(g) and compose(g, g) == identity and affine(g)]
    valid = [(g, h) for g in parts for h in parts
             if compose(g, h) == compose(h, g) and fixed(compose(g, h))]
    return dict(generators=len(parts), pairs=len(valid),
                normalized=sum(g[0] == 0 for g, _ in valid),
                exceptions=sum(not set(fixed(g)).intersection(fixed(h)) for g, h in valid))


if __name__ == "__main__":
    print(json.dumps({"dimension_four": binary_pair(),
                      "binary_permutations": binary_crosscheck(),
                      "dimension_three": [enumerate_cell(p) for p in (2, 3)]}, indent=2))
