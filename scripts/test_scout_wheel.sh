#!/usr/bin/env bash
# Run from math-scout/ after uv sync and uv build.
set -eu
project=$PWD
python=$project/.venv/bin/python
uv pip install --python "$python" --no-deps --reinstall dist/*.whl
cd "${RUNNER_TEMP:-/tmp}"
"$python" -I -c '
from importlib.metadata import version
from pathlib import Path
import math_scout
from math_scout.referee_core import ROOT
assert math_scout.__version__ == version("math-scout"), "wheel version mismatch"
assert ROOT == Path(math_scout.__file__).parent / "_referee", "wheel lacks referee resources"
'
"$python" -I -m pytest "$project/tests/test_workflow.py"
