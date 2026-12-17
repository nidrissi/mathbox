"""Reproduce the diagram comparison with a standalone referee installation."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile


EVALS = Path(__file__).resolve().parents[1]


def comparisons(referee, uses=False):
    helper = referee.resolve() / "scripts/prepare_manuscript.py"
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        paper = root / "paper.tex"

        def run(name, text, *args):
            paper.write_bytes(text.encode())
            target = root / name
            subprocess.run([sys.executable, "-B", str(helper), "paper.tex", "--output",
                            name, *args], cwd=root, stdout=subprocess.DEVNULL, check=True)
            return json.loads((target / "manifest.json").read_text(encoding="utf-8"))

        base = None
        for path in sorted((EVALS / "fixtures").glob("diagram-?.json")):
            fixture = json.loads(path.read_text(encoding="utf-8"))
            if base is None:
                base = fixture["base"]["paper.tex"]
                original = run("base", base)
                yield {"case": "base", "source_sha256": original["source_sha256"],
                       "contract_sha256": original["contract_sha256"],
                       "units": [unit["title"] for unit in original["units"]]}
            if base != fixture["base"]["paper.tex"]:
                raise ValueError(f"{path.name} uses a different base")
            result = run(path.stem, fixture["working"]["paper.tex"],
                         "--previous", "base/manifest.json")
            row = {"case": path.stem, "source_sha256": result["source_sha256"],
                   "comparison": result["comparison"]}
            if uses:
                data = subprocess.check_output(
                    [sys.executable, "-B", helper.with_name("proof_uses.py"), path.stem,
                     "--label", "compare", "--previous", "base", "--term", "a_0"], cwd=root)
                row["uses"] = json.loads(data)
            yield row


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--referee", type=Path, default=EVALS.parent / "skills/referee")
    parser.add_argument("--uses", action="store_true", help="Also inspect candidate uses")
    args = parser.parse_args()
    print(json.dumps(list(comparisons(args.referee, args.uses)), indent=2))
