#!/usr/bin/env bash
# Run from math-scout/ after uv sync and uv build.
set -eu
shopt -s nullglob
wheels=(dist/*.whl)
if [ "${#wheels[@]}" -ne 1 ]; then
  echo "Expected exactly one wheel in dist/, found ${#wheels[@]}" >&2
  exit 1
fi
project=$PWD
wheel=$project/${wheels[0]}
base_python=$project/.venv/bin/python
tmpdir=$(mktemp -d "${RUNNER_TEMP:-/tmp}/scout-wheel.XXXXXX")
trap 'rm -rf "$tmpdir"' EXIT
"$base_python" -m venv --without-pip "$tmpdir/venv"
"$base_python" - "$tmpdir/venv/bin/python" <<'PY'
from pathlib import Path
import subprocess
import sys
import sysconfig

base_purelib = Path(sysconfig.get_path("purelib")).resolve()
target_purelib = Path(
    subprocess.check_output(
        [sys.argv[1], "-c", "import sysconfig; print(sysconfig.get_path('purelib'))"],
        text=True,
    ).strip()
)
(target_purelib / "_base_deps.pth").write_text(f"{base_purelib}\n", encoding="utf-8")
PY
python=$tmpdir/venv/bin/python
uv pip install --python "$python" --no-deps "$wheel"
cd "$tmpdir"
"$python" -I -c '
from importlib.metadata import version
from pathlib import Path
import sys
import math_scout
from math_scout.referee_core import ROOT
pkg = Path(math_scout.__file__).resolve()
assert pkg.is_relative_to(Path(sys.prefix).resolve()), f"imported outside wheel venv: {pkg}"
assert math_scout.__version__ == version("math-scout"), "wheel version mismatch"
assert ROOT == Path(math_scout.__file__).parent / "_referee", "wheel lacks referee resources"
'
"$python" -I -m pytest "$project/tests/test_workflow.py"
