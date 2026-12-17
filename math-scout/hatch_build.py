"""Place the canonical skill resources in both distribution formats."""

from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface


class RefereeResources(BuildHookInterface):
    def initialize(self, version, build_data):
        if version == "editable":
            return
        root = Path(self.root)
        bundled = root / "src/math_scout/_referee"
        if bundled.is_dir():
            # A wheel rebuilt from the sdist already includes the bundled package data.
            return
        skill = root.parent / "skills/referee"
        if not (skill / "SKILL.md").is_file():
            raise FileNotFoundError("Build Math Scout from the Mathbox checkout or its sdist")
        prefix = "src/math_scout/_referee" if self.target_name == "sdist" else "math_scout/_referee"
        paths = [
            skill / "SKILL.md",
            skill / "scripts/prepare_manuscript.py",
            skill / "scripts/codex_model.py",
            skill / "scripts/review_artifacts.py",
            skill / "scripts/proof_uses.py",
            skill / "scripts/assemble_review.py",
            *sorted((skill / "references").rglob("*")),
        ]
        for path in paths:
            if path.is_file():
                build_data["force_include"][str(path)] = f"{prefix}/{path.relative_to(skill)}"
