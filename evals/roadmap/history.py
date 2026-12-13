"""Materialize paired, single-file research checkpoints. Coordinator use only."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import random
import tempfile


TEMPLATE = Path(__file__).resolve().parents[1] / "fixtures/three-cubes.md"
TARGETS = (33, 42, 74, 114, 165, 390, 579, 906)
HISTORY = r"""
An earlier search used lattice reduction near a plane curve to seek many
small values of $k$ at once. Its authors report no witness for this target
at height below $10^{14}$. This is an observation about a search. No
certificate of completeness is available here.
"""


def problem(k, informed):
    text = TEMPLATE.read_text(encoding="utf-8").replace("TARGET", str(k))
    return (text + (HISTORY if informed else "")).encode()


def prepare(seed):
    tasks = [(k, arm) for k in TARGETS for arm in ("blind", "informed")]
    random.Random(seed).shuffle(tasks)
    rows = []
    for k, arm in tasks:
        root = Path(tempfile.mkdtemp(prefix="project-"))
        data = problem(k, arm == "informed")
        (root / "problem.md").write_bytes(data)
        (root / "out").mkdir()
        rows.append(dict(target=k, arm=arm, project=str(root), size=len(data),
                         sha256=sha256(data).hexdigest()))
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, required=True, help="Record this with the private run order")
    args = parser.parse_args()
    print(json.dumps(prepare(args.seed), indent=2))
