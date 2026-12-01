"""Import the portable referee scripts from a checkout or the installed distribution."""

from pathlib import Path

_package = Path(__file__).resolve().parent.parent
_checkout = _package.parents[2] / "skills" / "referee"
ROOT = _package / "_referee"
if not ROOT.is_dir():
    ROOT = _checkout
__path__.append(str(ROOT / "scripts"))
