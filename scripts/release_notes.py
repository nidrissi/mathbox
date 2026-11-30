#!/usr/bin/env python3
"""Validate a product tag, write its changelog section, and print the release title."""
import argparse
from datetime import date
import json
from pathlib import Path
import re


def release_notes(root, product, tag):
    if product == "mathbox":
        manifest = root / ".claude-plugin/plugin.json"
        version = json.loads(manifest.read_text(encoding="utf-8"))["version"]
        prefix = "v"
        changelog = root / "docs/CHANGELOG.md"
        theme = r" — (\S.*)"
    else:
        import tomllib  # Scout requires Python 3.11+.

        scout = root / "math-scout"
        project = tomllib.loads((scout / "pyproject.toml").read_text(encoding="utf-8"))
        version = project["project"]["version"]
        prefix = "math-scout-v"
        changelog = scout / "CHANGELOG.md"
        theme = ""

    if tag != prefix + version:
        raise ValueError(f"expected tag {prefix}{version}, got {tag}")

    sections = re.split(r"^## ", changelog.read_text(encoding="utf-8"), flags=re.M)[1:]
    section = next((s for s in sections if s.partition("\n")[0] != "[Unreleased]"), "")
    heading, _, body = section.partition("\n")
    match = re.fullmatch(rf"\[{re.escape(version)}\] — (\d{{4}}-\d{{2}}-\d{{2}}){theme}", heading)
    if not match:
        raise ValueError(f"expected the latest dated section in {changelog} to match {tag}")
    date.fromisoformat(match[1])
    notes = re.split(r"^\[Unreleased\]:", body, maxsplit=1, flags=re.M)[0].strip()
    if not notes:
        raise ValueError(f"no release notes for {tag} in {changelog}")
    title = f"{tag} — {match[2]}" if product == "mathbox" else f"Math Scout {version}"
    return title, notes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("product", choices=("mathbox", "math-scout"))
    parser.add_argument("tag")
    parser.add_argument("notes_file", type=Path)
    args = parser.parse_args()
    try:
        title, notes = release_notes(Path(__file__).resolve().parents[1], args.product, args.tag)
        args.notes_file.write_text(notes + "\n", encoding="utf-8")
    except (ValueError, OSError, KeyError) as error:
        parser.exit(1, f"{error}\n")
    print(title)


if __name__ == "__main__":
    main()
