"""Materialize a synthetic project in a new temporary Git repository.

Only give solvers the project and the current task. Keep the fixture map,
answer key, and any later turns outside their working directory.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def write_files(root, files):
    for name, content in files.items():
        path = Path(name)
        if (not path.parts or path.is_absolute() or ".." in path.parts
                or any(part.lower() == ".git" for part in path.parts)):
            raise ValueError(f"unsafe project path {name!r}")
        target = root / path
        if content is None:
            target.unlink()
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content.encode("utf-8"))


def git_env():
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_AUTHOR_DATE="2001-01-01T00:00:00Z", GIT_COMMITTER_DATE="2001-01-01T00:00:00Z")
    return env


def prepare(root, fixture):
    """Build the base, index and working copy in that order. Never run fixture code."""
    if any(root.iterdir()):
        raise ValueError("use a new empty directory")
    env = git_env()

    def git(*args):
        subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                        *args], cwd=root, env=env, check=True, stdout=subprocess.DEVNULL)

    git("init", "--quiet")
    write_files(root, fixture["base"])
    if "events" in fixture:
        helper = Path(__file__).resolve().parents[1] / "skills/research-state/scripts/research_state.py"
        cmd = [sys.executable, "-B", str(helper), "--root", str(root)]
        with tempfile.TemporaryDirectory() as work:
            proposals = Path(work) / "proposals.json"
            proposals.write_text(json.dumps(fixture["events"]), encoding="utf-8")
            subprocess.run([*cmd, "init"], cwd=root, check=True, stdout=subprocess.DEVNULL)
            if fixture.get("semantics") == "recorded-evidence-v2":
                preview = Path(work) / "comparison.json"
                preview.write_bytes(subprocess.check_output([*cmd, "--json", "migrate"], cwd=root))
                subprocess.run([*cmd, "migrate", "--apply", "--expect-preview", preview],
                               cwd=root, check=True, stdout=subprocess.DEVNULL)
            elif "semantics" in fixture:
                raise ValueError("unknown fixture projection")
            subprocess.run([*cmd, "record-batch", str(proposals)], cwd=root, check=True,
                           stdout=subprocess.DEVNULL)
    git("add", "--all")
    git("commit", "--quiet", "-m", "Synthetic baseline")
    write_files(root, fixture.get("staged", {}))
    git("add", "--all")
    write_files(root, fixture.get("working", {}))


def revision(fixture, choice):
    """Keep the other pairs and the alternative change out of the project."""
    number, version = choice[:-1], choice[-1:]
    if number not in fixture or version not in ("a", "b"):
        raise ValueError("use a revision such as 01a or 01b")
    row = fixture[number]
    if sum(text.count("@@") for text in row["files"].values()) != 1:
        raise ValueError("a paired edit must have exactly one substitution")

    def render(key):
        return {name: text.replace("@@", row[key]) for name, text in row["files"].items()}

    return {"base": render("base"), "working": render(version)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path, help="project JSON file")
    parser.add_argument("--revision", help="materialize one edit from revision-pairs.json")
    args = parser.parse_args()
    try:
        fixture = json.loads(args.fixture.read_text(encoding="utf-8"))
        if not isinstance(fixture, dict):
            raise ValueError("expected a project or a map of paired edits")
        if args.revision is not None:
            fixture = revision(fixture, args.revision)
        elif "base" not in fixture:
            raise ValueError("supply a project with a base file map or select a paired edit with --revision")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.error(str(exc))
    root = Path(tempfile.mkdtemp(prefix="mathbox-project-"))
    prepare(root, fixture)
    print(root)


if __name__ == "__main__":
    main()
