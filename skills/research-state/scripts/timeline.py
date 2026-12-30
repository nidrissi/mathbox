#!/usr/bin/env python3
"""File or inspect project-local checkpoint timelines, independently of any ledger."""

import argparse
import json
import os
import re
import secrets
import stat
import sys
import unicodedata
from contextlib import contextmanager, suppress
from datetime import datetime, timezone
from pathlib import Path, PureWindowsPath

DIRECTORY = ".mathbox-timeline"
SESSION = r"s[0-9a-f]{16}"
REFERENCES = ("inputs", "outputs", "targets")
TIME = r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:\.[0-9]{1,6})?)?Z"
DIRECTORY_IO = (
    hasattr(os, "O_DIRECTORY") and hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_NONBLOCK")
    and {os.open, os.mkdir, os.stat, os.link, os.unlink} <= os.supports_dir_fd
    and os.listdir in os.supports_fd and os.stat in os.supports_follow_symlinks
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_keys(pairs):
    result = dict(pairs)
    require(len(pairs) == len(result), "duplicate JSON key")
    return result


def fields(obj, required, optional=()):
    require(isinstance(obj, dict), "expected a JSON object")
    missing = set(required) - obj.keys()
    require(not missing, "missing fields: " + ", ".join(sorted(missing)))
    require(obj.keys() <= set(required) | set(optional), "unexpected fields")


def text(value, field):
    require(isinstance(value, str) and any(c.isprintable() and not c.isspace() for c in value),
            f"{field} must be nonempty text")
    # Typographic spaces and format characters are ordinary prose, unlike str.isprintable().
    for char in value:
        require(unicodedata.category(char) not in ("Cc", "Cs", "Zl", "Zp"),
                f"{field} must be single-line text without U+{ord(char):04X}")
    if field == "model_id":
        require(value.isprintable(), "model_id must contain only printable characters")
        # Match the attribution forms used by authored computation manifests.
        partial = re.fullmatch(r"([^()\s]+(?: [^()\s]+)*) \((?:exact ID unavailable|model unspecified)\)", value)
        name = partial[1] if partial else value
        require((partial or re.fullmatch(r"[^()\s]+", value)) and name.rstrip(".,;:!").lower() != "unknown",
                "model_id must be an exact ID, a qualified family or host, or null")


def timestamp(value, latest=False):
    """Return the first or last instant that a UTC time of any precision can denote."""
    if value is None:
        return datetime.max
    require(isinstance(value, str) and re.fullmatch(TIME, value), "expected a UTC timestamp or null")
    whole, _, fraction = value[:-1].partition(".")
    if whole.count(":") == 1:
        whole += ":59" if latest else ":00"
    # Python 3.10 accepts only three or six fractional digits in fromisoformat.
    return datetime.fromisoformat(whole + "." + fraction.ljust(6, "9" if latest else "0"))


def filename(entry):
    return f"{entry['session']}-{entry['part']}.json"


def reference(value, field):
    """Check project-relative names on any host without opening the referenced file."""
    text(value, field)
    path = PureWindowsPath(value)
    first = path.parts[0] if path.parts else ""
    # A drive after a dot component need not set path.anchor. Keep math such as $x$-notes.md.
    machine = re.match(r"~|file:|[a-z]:|\$\{(?:env:)?\w+\}|%\w+%|\$(?:env:)?\w+(?![\w$])",
                       first, re.IGNORECASE)
    require(not path.anchor and ".." not in path.parts and not machine,
            f"{field} must use project-relative references")
    text(canonical(value), field)


def canonical(value):
    """Use one spelling per path. IDs have no separators, and URLs keep theirs."""
    return value if "://" in value else PureWindowsPath(value).as_posix()


def references(entry):
    base = [] if entry["base"] is None else [entry["base"]]
    return base + [ref for key in REFERENCES for ref in entry.get(key, [])]


def validate(entry):
    metadata = ("client", "model_id")
    optional = ("effort", "requested_protocol", "exposure", "limits")
    fields(entry, ("schema_version", "session", "part", "started_at", "recorded_at",
                   "skill", "request", "base", "inputs", "outputs", "steps", "outcome",
                   *metadata), (*optional, "targets"))
    require(type(entry["schema_version"]) is int and entry["schema_version"] == 1,
            "unsupported timeline schema")
    text(entry["session"], "session")
    require(re.fullmatch(SESSION, entry["session"]), "expected a local session alias")
    require(type(entry["part"]) is int and entry["part"] > 0, "part must be a positive integer")
    for key in ("started_at", "recorded_at"):
        timestamp(entry[key])
    for key in (*metadata, *optional):
        if entry.get(key) is not None:
            text(entry[key], key)
    for key in ("skill", "request", "outcome"):
        text(entry[key], key)
    if entry["base"] is not None:
        reference(entry["base"], "base")
    for key in REFERENCES:
        refs = entry.get(key, [])
        require(isinstance(refs, list), f"{key} must be an array")
        for ref in refs:
            reference(ref, key)
    require(entry["outputs"], "expected at least one output")
    require(isinstance(entry["steps"], list) and entry["steps"], "expected at least one step")
    for step in entry["steps"]:
        fields(step, ("at", "by", "action", "basis"), ("parent", "client", "model_id", "effort"))
        timestamp(step["at"])
        for key in ("by", "action", "basis"):
            text(step[key], key)
        for key in ("parent", "client", "model_id", "effort"):
            if step.get(key) is not None:
                text(step[key], key)


@contextmanager
def open_directory(path, *, parent=None, listing=False, create=False):
    """Anchor child operations to one directory, even if the name is replaced."""
    require(DIRECTORY_IO, "timeline requires directory-relative I/O with no-follow support")
    if create:
        with suppress(FileExistsError):
            os.mkdir(path, dir_fd=parent)
    flags = os.O_DIRECTORY | os.O_NOFOLLOW
    # Filing needs search and write access, not permission to list previous entries.
    flags |= os.O_RDONLY if listing else getattr(os, "O_PATH", os.O_RDONLY)
    try:
        fd = os.open(path, flags, dir_fd=parent)
    except FileNotFoundError:
        if not listing:
            raise
        yield None
        return
    try:
        yield fd
        if not os.path.samestat(os.fstat(fd), os.stat(path, dir_fd=parent, follow_symlinks=False)):
            raise OSError(f"directory changed during timeline access: {path}")
    finally:
        os.close(fd)


def child_opener(directory_fd):
    def opener(name, flags):
        return os.open(name, flags | os.O_NOFOLLOW | os.O_NONBLOCK, 0o666, dir_fd=directory_fd)
    return opener


def publish(fd, name, data):
    """Keep the original file open through publication and cleanup to identify its inode."""
    staged = f".{secrets.token_hex(16)}.tmp"
    with open(staged, "xb", opener=child_opener(fd)) as stream:
        owned = os.fstat(stream.fileno())

        def ours(child):
            return os.path.samestat(owned, os.stat(child, dir_fd=fd, follow_symlinks=False))

        try:
            stream.write(data)
            stream.flush()
            if not ours(staged):
                raise OSError("timeline staging file changed before publication")
            os.link(staged, name, src_dir_fd=fd, dst_dir_fd=fd, follow_symlinks=False)
            if not ours(name):
                raise OSError("timeline file changed during publication")
        finally:
            with suppress(FileNotFoundError):
                if ours(staged):
                    os.unlink(staged, dir_fd=fd)


def add(directory, entry, *, root_fd=None):
    """Publish a complete new file without reading or replacing earlier entries."""
    require(isinstance(entry, dict), "expected a JSON object")
    require("recorded_at" not in entry, "omit recorded_at when filing")
    entry = entry.copy()
    entry.setdefault("schema_version", 1)
    if "session" not in entry and "part" not in entry:
        entry.update(session="s" + secrets.token_hex(8), part=1)
    entry["recorded_at"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    validate(entry)
    if entry["base"] is not None:
        entry["base"] = canonical(entry["base"])
    for key in REFERENCES:
        if key in entry:
            entry[key] = [canonical(ref) for ref in entry[key]]
    data = (json.dumps(entry, indent=2, ensure_ascii=False) + "\n").encode()
    name = filename(entry)
    # As for the ledger, the umask sets the mode so collaborators can share the files.
    with open_directory(directory, parent=root_fd, create=True) as fd:
        publish(fd, name, data)
    return name


def read_entry(fd, name):
    require(re.fullmatch(SESSION + r"-[1-9][0-9]*\.json", name), "invalid timeline filename")
    info = os.stat(name, dir_fd=fd, follow_symlinks=False)
    require(stat.S_ISREG(info.st_mode), "expected a regular file")
    with open(name, encoding="utf-8", opener=child_opener(fd)) as stream:
        opened = os.fstat(stream.fileno())
        if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(info, opened):
            raise OSError("checkpoint changed while opening")
        entry = json.load(stream, object_pairs_hook=unique_keys)
    validate(entry)
    require(name == filename(entry), "session or part differs from filename")
    return entry


def read(directory, session=None, *, root_fd=None):
    """Return sorted entries, malformed records and I/O failures separately."""
    if session is not None:
        require(re.fullmatch(SESSION, session), "expected a local session alias")
    entries, problems, failures = [], [], []
    with open_directory(directory, parent=root_fd, listing=True) as fd:
        if fd is None:
            return entries, problems, failures
        for name in sorted(os.listdir(fd)):
            if not name.endswith(".json") or (session and not name.startswith(session + "-")):
                continue
            try:
                entries.append(read_entry(fd, name))
            except OSError as exc:
                failures.append(f"{name}: {exc}")
            except (ValueError, RecursionError) as exc:
                problems.append(f"{name}: {exc}")
    if session is not None:
        entries.sort(key=lambda e: e["part"])
    else:
        entries.sort(key=lambda e: (timestamp(e["started_at"]), timestamp(e["recorded_at"]),
                                    e["session"], e["part"]))
    return entries, problems, failures


def ordered_steps(entries):
    """Interleave observations across checkpoints, keeping source positions even without times."""
    rows = []
    for entry in entries:
        reached = datetime.min
        for number, step in enumerate(entry["steps"], 1):
            at = timestamp(step["at"])
            if step["at"] is not None:
                # A coarse time that could follow the earlier steps must not sort before them.
                if at < reached <= timestamp(step["at"], latest=True):
                    at = reached
                reached = max(reached, at)
            rows.append((at, entry["session"], entry["part"], number, step))
    rows.sort(key=lambda row: row[:4])
    return [{"session": session, "part": part, "step": number, **step}
            for _, session, part, number, step in rows]


def describe_step(step):
    details = [f"{key}={step[key] or '?'}" for key in ("parent", "client", "model_id", "effort")
               if key in step]
    actor = ", ".join([step["by"], *details])
    return f"{step['at'] or '?'}  {actor} — {step['action']} [{step['basis']}]"


def render(entry):
    print(f"{filename(entry)}  started {entry['started_at'] or '?'}  filed {entry['recorded_at'] or '?'}")
    for key in ("skill", "client", "model_id", "effort", "request", "base", "targets",
                "inputs", "requested_protocol", "exposure"):
        value = entry.get(key)
        if value:
            print(f"  {key}  {', '.join(value) if isinstance(value, list) else value}")
    for number, step in enumerate(entry["steps"], 1):
        print(f"  {number}. {describe_step(step)}")
    print(f"  outcome  {entry['outcome']}")
    print(f"  outputs  {', '.join(entry['outputs'])}")
    if entry.get("limits"):
        print(f"  limits  {entry['limits']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="project root")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("add", help="file one JSON checkpoint from stdin, stamping filing time")
    commands.add_parser("check", help="check timeline structure only")
    show = commands.add_parser("show", help="list checkpoints by observed start, unknown starts last")
    show.add_argument("--ref", help="whole base, input, output or target, in any path spelling")
    show.add_argument("--session", help="project-local conversation alias")
    show.add_argument("--steps", action="store_true", help="interleave steps by UTC, undated steps last")
    show.add_argument("--json", action="store_true", help="return a JSON array of checkpoints or steps")
    args = parser.parse_args()
    # Captured output may default to a legacy code page without mathematical symbols.
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        with open_directory(args.root.resolve(strict=True)) as root_fd:
            if args.command == "add":
                entry = json.loads(sys.stdin.buffer.read().decode("utf-8"), object_pairs_hook=unique_keys)
                name = add(DIRECTORY, entry, root_fd=root_fd)
            else:
                entries, problems, failures = read(DIRECTORY, getattr(args, "session", None), root_fd=root_fd)
        if args.command == "add":
            print(f"{DIRECTORY}/{name}")
            return 0
        for problem in problems:
            print(f"timeline: skipped {problem}", file=sys.stderr)
        for failure in failures:
            print(f"timeline: could not read {failure}", file=sys.stderr)
        code = 2 if failures else 1 if problems else 0
        if args.command == "check":
            unreadable = f", {len(failures)} unreadable" if failures else ""
            print(f"{len(entries)} valid checkpoint(s), {len(problems)} malformed{unreadable}. Structure only.")
            return code
        if args.ref is not None:
            wanted = canonical(args.ref)
            entries = [e for e in entries if wanted in map(canonical, references(e))]
        if args.steps:
            entries = ordered_steps(entries)
        if args.json:
            print(json.dumps(entries, indent=2, ensure_ascii=False))
        elif not entries:
            print("No matching checkpoints" + (" in the readable files." if code else " recorded."))
        elif args.steps:
            undated = False
            for step in entries:
                if step["at"] is None and not undated:
                    print("Undated steps (see original sequence numbers)")
                    undated = True
                print(f"{filename(step)} #{step['step']}  {describe_step(step)}")
        else:
            for entry in entries:
                render(entry)
        return code
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"timeline: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
