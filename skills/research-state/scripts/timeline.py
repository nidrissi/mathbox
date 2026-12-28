#!/usr/bin/env python3
"""File or inspect project-local checkpoint timelines, independently of any ledger."""

import argparse
import json
import os
import re
import secrets
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path, PureWindowsPath

DIRECTORY = ".mathbox-timeline"
SESSION = r"s[0-9a-f]{16}"
TIME = r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:\.[0-9]{1,6})?)?Z"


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
    require(isinstance(value, str) and value.strip() and value.isprintable(),
            f"{field} must be nonempty, single-line text")
    if field == "model_id":
        # Match the attribution forms used by authored computation manifests.
        partial = re.fullmatch(r"([^()\s]+(?: [^()\s]+)*) \((?:exact ID unavailable|model unspecified)\)", value)
        name = partial[1] if partial else value
        require((partial or re.fullmatch(r"[^()\s]+", value)) and name.rstrip(".,;:!").lower() != "unknown",
                "model_id must be an exact ID, a qualified family or host, or null")


def timestamp(value):
    if value is None:
        return datetime.max
    require(isinstance(value, str) and re.fullmatch(TIME, value), "expected a UTC timestamp or null")
    # Python 3.10 accepts only three or six fractional digits in fromisoformat.
    whole, _, fraction = value[:-1].partition(".")
    return datetime.fromisoformat(whole + ("." + fraction.ljust(6, "0") if fraction else ""))


def filename(entry):
    return f"{entry['session']}-{entry['part']}.json"


def reference(value, field):
    """Check project-relative names on any host without opening the referenced file."""
    text(value, field)
    path = PureWindowsPath(value)
    require(not path.anchor and ".." not in path.parts and path.parts[:1] != ("~",),
            "use project-relative references")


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
    for key in ("inputs", "outputs", "targets"):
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


def add(directory, entry):
    """Publish a complete new file without reading or replacing earlier entries."""
    require(isinstance(entry, dict), "expected a JSON object")
    require("recorded_at" not in entry, "omit recorded_at when filing")
    entry.setdefault("schema_version", 1)
    if "session" not in entry and "part" not in entry:
        entry.update(session="s" + secrets.token_hex(8), part=1)
    entry["recorded_at"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    validate(entry)
    data = (json.dumps(entry, indent=2, ensure_ascii=False) + "\n").encode()
    directory.mkdir(mode=0o700, exist_ok=True)
    name = filename(entry)
    with tempfile.NamedTemporaryFile(dir=directory) as staged:
        staged.write(data)
        staged.flush()
        os.link(staged.name, directory / name)
    return name


def read(directory, session=None):
    if session is not None:
        require(re.fullmatch(SESSION, session), "expected a local session alias")
    if not directory.exists():
        return []
    entries = []
    for path in directory.iterdir():
        if path.suffix != ".json" or (session and not path.name.startswith(session + "-")):
            continue
        try:
            require(re.fullmatch(SESSION + r"-[1-9][0-9]*\.json", path.name),
                    "invalid timeline filename")
            require(not path.is_symlink() and path.is_file(), "expected a regular file")
            entry = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
            validate(entry)
            require(path.name == filename(entry), "session or part differs from filename")
        except (OSError, ValueError) as exc:
            raise ValueError(f"{path.name}: {exc}") from None
        entries.append(entry)
    if session is not None:
        return sorted(entries, key=lambda e: e["part"])
    return sorted(entries, key=lambda e: (timestamp(e["started_at"]), timestamp(e["recorded_at"]),
                                          e["session"], e["part"]))


def ordered_steps(entries):
    """Interleave observations across checkpoints, keeping source positions even without times."""
    rows = [{"session": entry["session"], "part": entry["part"], "step": number, **step}
            for entry in entries for number, step in enumerate(entry["steps"], 1)]
    return sorted(rows, key=lambda row: (timestamp(row["at"]), row["session"], row["part"], row["step"]))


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
    show.add_argument("--ref", help="exact base, input, output or target")
    show.add_argument("--session", help="project-local conversation alias")
    show.add_argument("--steps", action="store_true", help="interleave steps by UTC, undated steps last")
    show.add_argument("--json", action="store_true", help="return a JSON array of checkpoints or steps")
    args = parser.parse_args()
    try:
        require(args.root.is_dir(), "project root does not exist")
        directory = args.root.resolve() / DIRECTORY
        require(not directory.is_symlink(), "timeline directory cannot be a symlink")
        if args.command == "add":
            entry = json.loads(sys.stdin.buffer.read().decode("utf-8"), object_pairs_hook=unique_keys)
            print(f"{DIRECTORY}/{add(directory, entry)}")
            return 0
        entries = read(directory, getattr(args, "session", None))
        if args.command == "check":
            print(f"{len(entries)} checkpoint(s). Structure only.")
            return 0
        if args.ref is not None:
            entries = [e for e in entries if args.ref == e["base"] or
                       any(args.ref in e.get(key, []) for key in ("inputs", "outputs", "targets"))]
        if args.steps:
            entries = ordered_steps(entries)
        if args.json:
            print(json.dumps(entries, indent=2, ensure_ascii=False))
        elif not entries:
            print("No matching checkpoints recorded.")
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
        return 0
    except (OSError, ValueError, RecursionError) as exc:
        print(f"timeline: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
