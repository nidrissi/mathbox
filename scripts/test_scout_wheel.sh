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
constraints=$tmpdir/constraints.txt
uv export --locked --format requirements-txt --no-emit-project --no-hashes --output-file "$constraints" >/dev/null
python=$tmpdir/venv/bin/python
cd "$tmpdir"
unset PYTHONPATH PYTHONHOME
uv pip install --python "$python" --constraint "$constraints" "$wheel"
"$python" -I -c '
from importlib.metadata import version
from pathlib import Path
import subprocess
import sys
import math_scout
from math_scout.referee_core import ROOT
pkg = Path(math_scout.__file__).resolve()
assert pkg.is_relative_to(Path(sys.prefix).resolve()), f"imported outside wheel venv: {pkg}"
assert math_scout.__version__ == version("math-scout"), "wheel version mismatch"
assert ROOT == Path(math_scout.__file__).parent / "_referee", "wheel lacks referee resources"
cli = Path(sys.executable).with_name("math-scout")
output = subprocess.check_output([cli, "--version"], text=True).strip()
assert output == f"math-scout {math_scout.__version__}", f"unexpected CLI version: {output}"
'
uv pip install --python "$python" --constraint "$constraints" pytest
"$python" -I -m pytest "$project/tests/test_workflow.py"
