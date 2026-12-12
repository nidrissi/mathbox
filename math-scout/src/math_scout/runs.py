"""Scout run storage. Each invocation writes one new attempt, never an old snapshot."""

from __future__ import annotations

import json
import os
import re
import shlex
import stat
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory

from .providers import ConfigurationError
from .referee_core import prepare_manuscript as prep
from .referee_core import review_artifacts as artifacts
from .reviewer import RESPONSE_METADATA_FILE

LEGACY = {"chunks", "reviews", "state.json", "issues.jsonl", "all_issues.json", "final_report.md"}
REVISION = re.compile(r"[0-9]{6,}-[0-9a-f]{16}")


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def save(path, value):
    """Replace one complete artifact atomically; the old inode is never opened for writing."""
    if path.is_symlink():
        raise ValueError(f"Symbolic link in output: {path}")
    with NamedTemporaryFile(dir=path.parent, prefix=".scout-stage-", delete=False) as temp:
        staged = Path(temp.name)
        try:
            os.chmod(temp.fileno() if os.chmod in os.supports_fd else staged, 0o666 & ~umask())
            temp.write((value if isinstance(value, str) else encoded(value) + "\n").encode())
            temp.flush()
            os.fsync(temp.fileno())
        except BaseException:
            staged.unlink(missing_ok=True)
            raise
    try:
        staged.replace(path)
    finally:
        staged.unlink(missing_ok=True)


def umask():
    current = os.umask(0o022)
    os.umask(current)
    return current


def safe_tree(root):
    """Refuse links and special files before opening any stored evidence for a provider."""
    root = Path(root).absolute()
    if root.is_symlink():
        raise ValueError(f"Refusing review output symbolic link {root}")
    # Existing parents are the caller's environment and may be links (macOS /tmp,
    # a synced folder). Resolve them once, as the shared reader does; the output
    # directory and everything below it must be real.
    requested = root
    root = root.parent.resolve() / root.name
    if any(part.casefold().rstrip(". ") == ".mathbox" for part in (*requested.parts, *root.parts)):
        raise ValueError(f"Refusing review output path {root}")
    if root.exists():
        artifacts.regular_path(root, directory=True)
        for directory, dirs, files in os.walk(root, onerror=raise_oserror):
            for name in dirs:
                artifacts.regular_path(Path(directory) / name, directory=True)
            for name in files:
                artifacts.regular_path(Path(directory) / name)
    return root


def raise_oserror(exc):
    raise exc


def legacy_guard(tex_path, output, argv=None):
    if output is not None and not str(output).strip():
        raise ConfigurationError("--output must not be empty.")
    base = (
        Path(os.path.abspath(output))
        if output is not None
        else Path(tex_path).absolute().parent / "review"
    )
    if base.is_dir() and (
        any((base / name).exists() for name in LEGACY)
        or ((base / RESPONSE_METADATA_FILE).exists() and not (base / "manifest.json").exists())
    ):
        dest = base.parent / ((base.name or "review") + "-new")
        while dest.exists() or dest.is_symlink():
            dest = dest.with_name(dest.name + "-new")
        args = list(argv) if argv is not None else [str(tex_path)]
        # Insert the override before an explicit end-of-options marker.
        end = args.index("--") if "--" in args else len(args)
        options = []
        arguments = iter(args[:end])
        for arg in arguments:
            if arg == "--output":
                next(arguments)
            elif not arg.startswith("--output="):
                options.append(arg)
        cmd = shlex.join(["math-scout", *options, "--output", str(dest), *args[end:]])
        raise ConfigurationError(
            f"Legacy Math Scout output in {base}. Start a fresh run with\n{cmd}"
        )
    return base


@contextmanager
def exclusive(run):
    """An OS-held lock is released on interruption, including process death."""
    path = run / ".scout.lock"
    fd = os.open(path, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise ConfigurationError(f"Another Scout run holds {path}") from exc
        yield
    finally:
        os.close(fd)


def install_snapshot(run, snapshot, key):
    run.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=run.parent) as staging:
        staged = Path(staging) / "run"
        prep.write_snapshot(staged, *snapshot)
        (staged / "passes").mkdir()
        (staged / "attempts").mkdir()
        save(staged / "scout.json", {"run_key": key, "version": 2})
        staged.rename(run)


def read_prior_leads(path):
    if path is None:
        return {}
    if not str(path).strip():
        raise ValueError("--prior-leads must not be empty.")
    requested = Path(path).absolute()
    resolved = requested.resolve()
    if any(
        part.casefold().rstrip(". ") == ".mathbox" for part in (*requested.parts, *resolved.parts)
    ):
        raise ValueError(f"Refusing prior leads path {path}")
    fd = os.open(resolved, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError(f"Unexpected file type: {path}")
        with os.fdopen(fd, "rb") as handle:
            fd = None
            return {"L001": handle.read().decode("utf-8")}
    finally:
        if fd is not None:
            os.close(fd)


def history(base):
    """Newest first. Accept the original flat snapshot and its hash-named revisions."""
    if not base.exists():
        return []
    revisions = base / "revisions"
    if (base / "latest.json").exists():
        # Never claim an unrelated file as our publication pointer.
        publication(base)
    if not (base / "manifest.json").is_file() and any(
        p.name not in {"revisions", ".scout.lock", "latest.json"}
        and not p.name.startswith(".scout-stage-")
        for p in base.iterdir()
    ):
        raise ValueError(
            f"Output contains unrelated or incomplete files: {base}. Choose a fresh --output."
        )
    paths = [base] if (base / "manifest.json").is_file() else []
    if revisions.exists():
        artifacts.regular_path(revisions, directory=True)
        paths.extend(p for p in revisions.iterdir() if (p / "scout.json").is_file())
    return sorted(paths, key=run_order, reverse=True)


def run_order(path):
    if REVISION.fullmatch(path.name):
        return 1, int(path.name.split("-")[0])
    return 0, (path / "manifest.json").stat().st_mtime_ns


def next_run(base, paths, key):
    ordinal = 1 + max((run_order(p)[1] for p in paths if REVISION.fullmatch(p.name)), default=0)
    return base / "revisions" / f"{ordinal:06d}-{key[:16]}"


def publication(base):
    record = artifacts.read_json(base / "latest.json")
    relative, key = record.get("run"), record.get("run_key")
    if not (
        isinstance(relative, str)
        and re.fullmatch("revisions/" + REVISION.pattern, relative)
        and isinstance(key, str)
        and prep.HASH_RE.fullmatch(key)
        and relative.endswith("-" + key[:16])
    ):
        raise ValueError(
            f"Unrecognized publication in {base / 'latest.json'}. Choose a fresh --output."
        )
    return base / relative, key


def publish(base, run, key):
    if (base / "latest.json").exists():
        publication(base)
    save(base / "latest.json", {"run": run.relative_to(base).as_posix(), "run_key": key})


def selected_run(base):
    """Resolve the last *successful* publication. Pending attempts have direct paths."""
    if (base / "latest.json").exists():
        selected, key = publication(base)
        if artifacts.read_json(selected / "scout.json")["run_key"] != key:
            raise ValueError("The published run disagrees with latest.json")
        return selected
    if (base / "manifest.json").is_file():
        return base
    runs = history(base)
    if not runs:
        raise ValueError(f"No stored review at {base}")
    return runs[0]


def unpublished(base, run):
    """Recognize a fully staged publication left behind by a crash."""
    if run.parent != base / "revisions" or not REVISION.fullmatch(run.name):
        return False
    if not (base / "latest.json").exists():
        return True
    published = selected_run(base)
    return run_order(run) > run_order(published)


def verify(path):
    """Validate a direct shared snapshot or follow a Scout publication, entirely offline."""
    base = safe_tree(path)
    run = selected_run(base)
    complete_report = (run / "reconciliation.json").exists()
    rec = {}
    if complete_report:
        manifest, findings, rec, _ = artifacts.read_review(run)
    else:
        # A stop after writing the report but before its completion marker
        # leaves inspectable progress, with no report to return to the caller.
        manifest, findings = artifacts.read_progress(run)
    summary = artifacts.coverage_summary(manifest, findings)
    complete = summary["complete"] and complete_report
    if (base / "latest.json").exists() and not complete:
        raise ValueError("The published review is incomplete")
    return {
        "status": "complete" if complete else "incomplete",
        "stage": "review" if complete_report else "interrupted",
        "schema_version": findings["schema_version"],
        "unresolved_concerns": rec.get("unresolved_quotes", []),
        "run": str(run),
        "report": str(run / "report.md") if complete_report else None,
        "coverage": summary,
    }
