"""Optional SageMath development exercise. Export one actual degree-zero representative."""
import argparse
import hashlib
import json
from pathlib import Path


def scalar(q):
    return int(q) if q.denominator() == 1 else f"{q.numerator()}/{q.denominator()}"


def export():
    from sage.all import QQ
    from uconf import Surjection
    from uconf.homology import compute_chain_complex, homology_basis

    module = Surjection(2, QQ)
    maps = compute_chain_complex(module, degrees=range(5), n_jobs=1).differential()
    bases = {i: [tuple(map(int, x.leading_support())) for x in module.graded_basis(i)]
             for i in (-1, 0, 1)}
    # Independent tiny model check. The only words in these degrees alternate.
    if bases != {-1: [], 0: [(1, 2), (2, 1)], 1: [(1, 2, 1), (2, 1, 2)]}:
        raise ValueError("unexpected word basis or order")

    def labels(i):
        return [str(key) for key in bases[i]]

    def differential(i):
        if i not in maps:
            raise ValueError(f"missing differential in degree {i}")
        d = maps[i]
        if d.dimensions() != (len(bases[i - 1]), len(bases[i])):
            raise ValueError("differential dimensions do not match the word bases")
        entries = [[scalar(d[r, c]) for c in range(d.ncols())] for r in range(d.nrows())]
        return dict(source_degree=i, target_degree=i - 1, rows=labels(i - 1),
                    columns=labels(i), entries=entries)

    model = dict(kind="homology", field="QQ", degree=0,
                 outgoing=differential(0), incoming=differential(1))
    # Deleting the two repeated endpoints with opposite signs leaves 21-12 and 12-21.
    if model["incoming"]["entries"] != [[-1, 1], [1, -1]]:
        raise ValueError("boundary columns disagree with endpoint deletion")
    z = homology_basis(module, 0, degrees=range(5))[0].monomial_coefficients()
    if not set(z) <= set(bases[0]):
        raise ValueError("unknown basis word in cycle")
    coordinates = [z.get(k, QQ.zero()) for k in bases[0]]
    scale = sum(coordinates)
    if not scale:
        raise ValueError("augmentation does not separate this cycle")
    data = (json.dumps(model, indent=2) + "\n").encode()
    witness = dict(input_sha256=hashlib.sha256(data).hexdigest(), degree=0, basis=labels(0),
                   cycle=list(map(scalar, coordinates)), cocycle=[scalar(1 / scale)] * 2)
    return data, (json.dumps(witness, indent=2) + "\n").encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for the two JSON files")
    args = parser.parse_args()
    model, witness = export()
    args.output.mkdir()
    (args.output / "model.json").write_bytes(model)
    (args.output / "witness.json").write_bytes(witness)
