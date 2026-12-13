#!/usr/bin/env python3
"""Manage a project-local, Git-ignored cache of mathematical sources.

Exit status: 0 success; 1 the cache is invalid (``verify`` only); 2 a usage or
cache error; 3 an unexpected internal failure.
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager, ExitStack
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

CACHE_ROOT = Path(".research-cache")
CACHE_RELATIVE = CACHE_ROOT / "literature"
SCHEMA_VERSION = 1
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
ARXIV_VERSION_RE = re.compile(r"^(.*?)(v\d+)?$", re.IGNORECASE)

EXIT_OK = 0
EXIT_INVALID = 1
EXIT_ERROR = 2
EXIT_INTERNAL = 3


class CacheError(RuntimeError):
    """A safe, user-facing cache failure."""


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def utc_today() -> str:
    return dt.datetime.now(dt.timezone.utc).date().isoformat()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def readable_digest(path: Path) -> str | None:
    try:
        return sha256_file(path)
    except OSError:
        return None


def git_run(root: Path, *args: str, stdin: bytes | None = None) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(
            ["git", "-C", str(root), *args], input=stdin,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise CacheError(f"cannot verify Git ignore coverage: {error}") from error


def has_git_marker(root: Path) -> bool:
    for candidate in (root, *root.parents):
        marker = candidate / ".git"
        if not os.path.lexists(marker):
            continue
        if candidate == root or marker.is_symlink() or not marker.is_dir():
            return True
        # An empty placeholder in an ancestor such as a temporary filesystem
        # cannot contain a worktree's index or configuration.
        try:
            if any(marker.iterdir()):
                return True
        except OSError:
            return True
    return False


def git_toplevel(root: Path) -> Path | None:
    try:
        result = git_run(root, "rev-parse", "--show-toplevel")
    except CacheError:
        if has_git_marker(root):
            raise
        return None
    if result.returncode:
        if has_git_marker(root):
            raise CacheError("cannot verify Git ignore coverage for the literature cache")
        return None
    top = Path(os.fsdecode(result.stdout).removesuffix("\n")).resolve()
    if not root.is_relative_to(top):
        raise CacheError("cache directory is outside the containing Git repository")
    return top


def ignore_query(root: Path, path: Path) -> bytes:
    # check-ignore interprets leading colons as pathspec magic even on NUL
    # input, and rejects --literal-pathspecs. Keep each argument relative.
    return b"./" + os.fsencode(path.relative_to(root).as_posix())


def git_ignore_source(root: Path, path: Path) -> str | None:
    """Describe the directory rule even when individual files are tracked."""
    name = ignore_query(root, path)
    result = git_run(root, "check-ignore", "--no-index", "-v", "-z", "--stdin", stdin=name + b"\0")
    if result.returncode == 1 and not result.stdout:
        return None
    fields = result.stdout.split(b"\0")
    if result.returncode or len(fields) != 5 or not fields[2] or fields[3] != name:
        raise CacheError(f"cannot verify Git ignore coverage for {path}")
    return None if fields[2].startswith(b"!") else os.fsdecode(fields[0])


def indexed_coverage(root: Path, cache: Path, source: str | None) -> tuple[bool, int]:
    """Match research-init's directory check without relying on another installed skill."""
    relative = cache.relative_to(root)
    rules = [(parent / ".gitignore").as_posix() for parent in relative.parents]
    staged = git_run(root, "--literal-pathspecs", "ls-files", "--stage", "-z", "--",
                     *rules, relative.as_posix())
    if staged.returncode:
        raise CacheError(f"cannot inspect the Git index for {cache}")
    blobs = {}
    count = 0
    for entry in filter(None, os.fsdecode(staged.stdout).split("\0")):
        meta, _, name = entry.partition("\t")
        if name in rules:
            _, digest, stage = meta.split()
            blobs[name] = digest if stage == "0" else None
        else:
            count += 1
    # A tracked ancestor rule that changed locally could hide a different
    # checkout's exception. Verify every applicable tracked rule against its blob.
    if source not in blobs or any((root / name).is_symlink() or not (root / name).is_file()
                                  for name in blobs):
        return False, count
    hashes = git_run(root, "hash-object", "--", *blobs)
    if hashes.returncode:
        raise CacheError("cannot check project ignore files against the Git index")
    return os.fsdecode(hashes.stdout).split() == list(blobs.values()), count


def cache_paths(root: Path) -> tuple[Path, Path]:
    root = root.expanduser().resolve()
    if not root.is_dir():
        raise CacheError(f"project root is not a directory: {root}")
    cache = root / CACHE_RELATIVE
    for directory in (cache.parent, cache, cache / "pdf", cache / "text", cache / "records"):
        if directory.is_symlink() or os.path.lexists(directory / ".git"):
            raise CacheError(f"refusing a symlink or nested repository in the cache: {directory}")
    return root, cache


def ignore_status(git_root: Path | None, cache: Path) -> dict:
    """Report directory-wide protection separately from exact write checks."""
    if git_root is None:
        return {"git_root": None, "ignored": None, "rule_source": None,
                "repository_rule": None, "tracked_entries": None}
    source = git_ignore_source(git_root, cache)
    tracked, count = indexed_coverage(git_root, cache, source)
    verified = source is not None or cache.is_dir()
    return {"git_root": git_root, "ignored": bool(source) if verified else None,
            "rule_source": source, "repository_rule": tracked if verified else None,
            "tracked_entries": count}


def ignore_fields(status: dict) -> dict:
    fields = {
        "git_repository": status["git_root"] is not None,
        "git_ignored": status["ignored"],
        "git_ignore_source": status["rule_source"],
        "git_ignore_repository_rule": status["repository_rule"],
        "git_tracked_entries": status["tracked_entries"],
    }
    warnings = []
    if "error" in status:
        fields["git_repository"] = None
        warnings.append(status["error"])
    if status["ignored"] is not None and not status["repository_rule"]:
        reason = (f"only local coverage from {status['rule_source']}" if status["ignored"]
                  else "no directory-wide Git ignore rule")
        warnings.append(f"{reason} for {CACHE_RELATIVE.as_posix()}. "
                        f"If authorized, add /{CACHE_ROOT.name}/ to the tracked project .gitignore")
    if status["tracked_entries"]:
        noun = "entry" if status["tracked_entries"] == 1 else "entries"
        warnings.append(f"Git already tracks {status['tracked_entries']} cache {noun}. "
                        "Review the index before sharing the repository")
    if warnings:
        fields["warnings"] = warnings
    return fields


def assert_ignored(git_root: Path | None, destinations: list[Path]) -> None:
    """Require Git to exclude the exact names, consulting both rules and index."""
    for path in destinations:
        if path.is_symlink():
            raise CacheError(f"refusing a symlinked cache artifact: {path}")
    if git_root is None:
        return
    names = [ignore_query(git_root, path) for path in destinations]
    # Non-verbose output lists only ignored names. Verbose mode also reports
    # negations as successful matches. --no-index would hide force-added files.
    result = git_run(git_root, "check-ignore", "-z", "--stdin", stdin=b"\0".join(names) + b"\0")
    if result.returncode not in (0, 1):
        raise CacheError("cannot verify Git ignore coverage for cache destinations")
    ignored = set(result.stdout.split(b"\0"))
    for name in names:
        if name not in ignored:
            path = os.fsdecode(name)
            indexed = git_run(git_root, "--literal-pathspecs", "ls-files", "-z", "--", path)
            if indexed.returncode:
                raise CacheError(f"cannot inspect the Git index for {path}")
            reason = ("The path is already tracked in the Git index" if indexed.stdout
                      else "Review the applicable ignore rules and any negations")
            raise CacheError(
                f"refusing to write {path} because Git does not ignore it. {reason}"
            )


@contextmanager
def staged_files(git_root: Path | None, destinations: list[Path]):
    """Check all empty staging files before any retained bytes are written."""
    with ExitStack() as cleanup:
        staged = {}
        for destination in destinations:
            handle = tempfile.NamedTemporaryFile(prefix=f".{destination.name}.",
                                                 dir=destination.parent, delete=False)
            cleanup.callback(Path(handle.name).unlink, missing_ok=True)
            staged[destination] = cleanup.enter_context(handle)
        assert_ignored(git_root, [Path(handle.name) for handle in staged.values()])
        yield staged
        for handle in staged.values():
            handle.flush()
            os.fsync(handle.fileno())
            handle.close()
        assert_ignored(git_root, list(staged))
        for destination, handle in staged.items():
            os.replace(handle.name, destination)


def initialize(root: Path, *, for_add: bool = False) -> tuple[Path, dict]:
    """Create the cache. Only init and add may call this."""
    root, cache = cache_paths(root)
    git_root = git_toplevel(root)
    cache.parent.mkdir(parents=True, exist_ok=True)
    ignore_file = cache.parent / ".gitignore"
    if ignore_file.is_symlink():
        raise CacheError(f"refusing a symlinked cache ignore file: {ignore_file}")
    if not ignore_file.exists():
        if git_root is not None:
            indexed = git_run(git_root, "--literal-pathspecs", "ls-files", "-z", "--",
                              ignore_file.relative_to(git_root).as_posix())
            if indexed.returncode or indexed.stdout:
                raise CacheError(f"cannot safely create a local cache ignore file: {ignore_file}")
        with ignore_file.open("x", encoding="utf-8") as stream:
            stream.write("*\n")
    cache.mkdir(parents=True, exist_ok=True)
    status = ignore_status(git_root, cache)
    # init has no actual files to test. add can also honor narrower file rules
    # when every specific destination and staging file passes its own check.
    if not for_add and status["ignored"] is False:
        raise CacheError(f"refusing to store sources without directory-wide Git coverage of {cache}")
    for name in ("pdf", "text", "records"):
        (cache / name).mkdir(exist_ok=True)
    return cache, status


def open_cache(root: Path) -> tuple[Path, dict, bool]:
    """Locate an existing cache without creating or writing anything."""
    root, cache = cache_paths(root)
    try:
        status = ignore_status(git_toplevel(root), cache)
    except CacheError as error:
        # A Git failure blocks retention but does not prevent a read-only audit.
        status = dict(ignore_status(None, cache), error=str(error))
    return cache, status, (cache / "records").is_dir()


def normalize_identifier(raw: str) -> str:
    value = raw.strip()
    if not value or ":" not in value:
        raise CacheError(f"identifier must have the form scheme:value: {raw!r}")
    scheme, body = value.split(":", 1)
    scheme = scheme.strip().lower()
    body = body.strip()
    if not scheme or not body:
        raise CacheError(f"identifier must have the form scheme:value: {raw!r}")

    if scheme == "doi":
        body = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", body, flags=re.I)
        body = body.lower()
    elif scheme == "arxiv":
        body = re.sub(r"^https?://arxiv\.org/(?:abs|pdf)/", "", body, flags=re.I)
        body = re.sub(r"\.pdf$", "", body, flags=re.I).lower()
    elif scheme == "isbn":
        body = re.sub(r"[\s-]", "", body).upper()
    elif scheme == "url":
        parsed = urlsplit(body)
        if parsed.scheme and parsed.netloc:
            body = urlunsplit((parsed.scheme.lower(), parsed.netloc.lower(), parsed.path, parsed.query, ""))
    return f"{scheme}:{body}"


def arxiv_base(identifier: str) -> str | None:
    if not identifier.startswith("arxiv:"):
        return None
    match = ARXIV_VERSION_RE.fullmatch(identifier.removeprefix("arxiv:"))
    return match.group(1).lower() if match else None


def arxiv_version(identifier: str) -> str | None:
    """Return the normalized version suffix of an arXiv identifier, if present."""
    if not identifier.startswith("arxiv:"):
        return None
    match = ARXIV_VERSION_RE.fullmatch(identifier.removeprefix("arxiv:"))
    return match.group(2).lower() if match and match.group(2) else None


def metadata_arxiv_version(value: str | None) -> str | None:
    """Compare numeric version labels; revision dates and other labels remain free text."""
    match = re.fullmatch(r"v?(\d+)", value, re.I) if value else None
    return f"v{match[1]}" if match else None


def read_record(path: Path) -> dict:
    if path.is_symlink():
        raise CacheError(f"refusing a symlinked cache record: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise CacheError(f"cannot read cache record {path}: {error}") from error
    if not isinstance(data, dict):
        raise CacheError(f"cache record is not a JSON object: {path}")
    return data


def load_records(cache: Path) -> tuple[list[dict], list[dict]]:
    """Read every record, isolating the unreadable ones instead of failing the query."""
    loaded: list[dict] = []
    unreadable: list[dict] = []
    for path in sorted((cache / "records").glob("*.json")):
        try:
            loaded.append(read_record(path))
        except CacheError as error:
            unreadable.append({"record": path.name, "issue": str(error)})
    return loaded, unreadable


def artifact_path(cache: Path, value: object, directory: str, filename: str | None = None) -> Path:
    if not isinstance(value, str):
        raise CacheError(f"invalid {directory} artifact path in cache record")
    path = (cache / value).resolve()
    expected_parent = (cache / directory).resolve()
    if path.parent != expected_parent or (filename is not None and path.name != filename):
        raise CacheError(f"unsafe {directory} artifact path in cache record: {value!r}")
    return path


def entry_path(cache: Path, entry: object, directory: str, filename: str) -> Path:
    if not isinstance(entry, dict):
        raise CacheError(f"invalid {directory} entry in cache record")
    return artifact_path(cache, entry.get("path"), directory, filename)


def pdf_is_plausible(path: Path) -> bool:
    try:
        with path.open("rb") as stream:
            return b"%PDF-" in stream.read(1024)
    except OSError:
        return False


def command_version(executable: str) -> str | None:
    try:
        process = subprocess.run(
            [executable, "-v"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, errors="replace", timeout=10, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    output = process.stdout.strip().splitlines()
    return output[0][:300] if output else None


def extract_text(executable: str, pdf: Path, output) -> dict:
    """Direct extraction into an already checked, private cache staging file."""
    provenance = {
        "status": "failed", "tool": "pdftotext", "tool_version": command_version(executable),
        "command": ["pdftotext", "-layout", "<pdf>", "-"],
    }
    try:
        process = subprocess.run(
            [executable, "-layout", str(pdf), "-"], stdout=output,
            stderr=subprocess.PIPE, text=True, errors="replace", timeout=300, check=False,
        )
        if process.returncode == 0:
            provenance["status"] = "available"
        else:
            provenance["error"] = (process.stderr.strip() or f"exit status {process.returncode}")[:500]
    except (OSError, subprocess.TimeoutExpired) as error:
        provenance["error"] = str(error)[:500]
    return provenance


def copy_source(source: Path, output) -> None:
    with source.open("rb") as stream:
        shutil.copyfileobj(stream, output)
    output.flush()


def merge_scalar(record: dict, key: str, new_value: str | None, replace: bool = False) -> None:
    if not new_value:
        return
    old_value = record.get(key)
    if old_value and old_value != new_value and not replace:
        raise CacheError(
            f"same PDF has conflicting {key}: {old_value!r} versus {new_value!r}; "
            "pass --replace-metadata to overwrite the stored value"
        )
    record[key] = new_value


def ingest(args: argparse.Namespace) -> dict:
    if args.text_tool and not args.text:
        raise CacheError("--text-tool requires --text")

    identifiers = sorted({normalize_identifier(item) for item in args.identifier})
    if not identifiers:
        raise CacheError("add requires at least one --id")
    if args.date_checked:
        try:
            parsed_date = dt.date.fromisoformat(args.date_checked)
        except ValueError:
            raise CacheError("--date-checked must be an ISO date YYYY-MM-DD") from None
        if parsed_date.isoformat() != args.date_checked:
            raise CacheError("--date-checked must be an ISO date YYYY-MM-DD")
    versions = {version for item in identifiers if (version := arxiv_version(item))}
    supplied_version = metadata_arxiv_version(args.version)
    if len(versions) > 1 or (versions and supplied_version and supplied_version not in versions):
        raise CacheError("conflicting arXiv identifier and --version")

    root = Path(args.root)
    cache, status = initialize(root, for_add=True)
    pdf = Path(args.pdf).expanduser().resolve()
    if not pdf.is_file():
        raise CacheError(f"PDF is not a file: {pdf}")
    if not pdf_is_plausible(pdf):
        raise CacheError(f"file does not appear to be a PDF: {pdf}")

    digest = sha256_file(pdf)
    record_path = cache / "records" / f"{digest}.json"
    destination_pdf = cache / "pdf" / f"{digest}.pdf"
    destination_text = cache / "text" / f"{digest}.txt"
    git_root = status["git_root"]
    assert_ignored(git_root, [record_path, destination_pdf])
    existed = record_path.exists()
    if existed:
        record = read_record(record_path)
    else:
        record = {
            "schema_version": SCHEMA_VERSION,
            "sha256": digest,
            "identifiers": [],
            "authors": [],
            "locators": [],
            "created_at": utc_now(),
        }

    stored_identifiers = set(record.get("identifiers", []))
    if args.replace_metadata:
        replacements = {arxiv_base(item): arxiv_version(item) for item in identifiers
                        if arxiv_version(item)}
        stored_identifiers = {item for item in stored_identifiers
                              if not arxiv_version(item) or arxiv_base(item) not in replacements
                              or arxiv_version(item) == replacements[arxiv_base(item)]}
        # Correct a numeric version field along with an explicitly corrected ID.
        if (versions and not args.version
                and metadata_arxiv_version(record.get("version"))):
            record["version"] = next(iter(versions))
    record["identifiers"] = sorted(stored_identifiers | set(identifiers))
    record["authors"] = list(dict.fromkeys(record.get("authors", []) + (args.author or [])))
    record["locators"] = list(dict.fromkeys(record.get("locators", []) + (args.source_url or [])))
    merge_scalar(record, "title", args.title, args.replace_metadata)
    combined_versions = {version for item in record["identifiers"] if (version := arxiv_version(item))}
    effective_version = metadata_arxiv_version(args.version or record.get("version"))
    if len(combined_versions) > 1 or (combined_versions and effective_version
                                     and effective_version not in combined_versions):
        raise CacheError("conflicting cached arXiv identifiers and version; "
                         "pass the corrected --id and --replace-metadata to replace a stored version")
    merge_scalar(record, "version", args.version, args.replace_metadata)
    prior_bases = record.pop("retention_basis", None)
    bases = record.get("retention_bases", [])
    if prior_bases:
        bases.append(prior_bases)
    record["retention_bases"] = list(dict.fromkeys(bases + [args.retention_basis]))
    record["date_checked"] = args.date_checked or utc_today()

    new_pdf = not destination_pdf.exists()
    if not new_pdf and sha256_file(destination_pdf) != digest:
        raise CacheError(f"cached PDF has unexpected content: {destination_pdf}")
    record["pdf"] = {"path": str(destination_pdf.relative_to(cache)), "sha256": digest}

    supplied = Path(args.text).expanduser().resolve() if args.text else None
    if supplied and not supplied.is_file():
        raise CacheError(f"supplied text is not a file: {supplied}")
    existing = record.get("text")
    extractor = None if supplied or existing or args.no_extract else shutil.which("pdftotext")
    if existing or supplied or extractor:
        assert_ignored(git_root, [destination_text])

    # Preflight the entire operation, then publish the metadata last.
    destinations = [destination_pdf] if new_pdf else []
    if supplied or extractor:
        destinations.append(destination_text)
    destinations.append(record_path)
    with staged_files(git_root, destinations) as staged:
        if new_pdf:
            copy_source(pdf, staged[destination_pdf])
            if sha256_file(Path(staged[destination_pdf].name)) != digest:
                raise CacheError("PDF changed while being cached")
        if supplied:
            copy_source(supplied, staged[destination_text])
            provenance = {"status": "available", "tool": args.text_tool or "supplied", "command": None}
        elif existing:
            provenance = record.get("extraction", {"status": "available"})
        elif args.no_extract:
            provenance = {"status": "not-requested", "tool": None, "command": None}
        elif extractor:
            retained = Path(staged[destination_pdf].name) if new_pdf else destination_pdf
            provenance = extract_text(extractor, retained, staged[destination_text])
            if provenance["status"] != "available":
                del staged[destination_text]  # discard partial output on extraction failure
        else:
            provenance = {"status": "unavailable", "tool": "pdftotext", "command": ["pdftotext", "-layout"]}
        if destination_text in staged:
            record["text"] = {
                "path": str(destination_text.relative_to(cache)),
                "sha256": sha256_file(Path(staged[destination_text].name)),
            }
        record["extraction"] = provenance
        record["updated_at"] = utc_now()
        staged[record_path].write((json.dumps(record, indent=2, ensure_ascii=False,
                                               sort_keys=True) + "\n").encode("utf-8"))

    return {
        "action": "updated" if existed else "added",
        "cache": str(cache),
        **ignore_fields(status),
        "record": record,
    }


def record_summary(record: dict, cache: Path, match: str | None = None, snippet: str | None = None) -> dict:
    """Summarize one record without letting a malformed field abort the whole query."""
    digest = record.get("sha256")
    extraction = record.get("extraction")
    summary = {
        "sha256": digest,
        "title": record.get("title"),
        "authors": record.get("authors", []),
        "identifiers": record.get("identifiers", []),
        "version": record.get("version"),
        "pdf_path": None,
        "text_path": None,
        "extraction_status": extraction.get("status") if isinstance(extraction, dict) else None,
    }
    issues: list[str] = []
    for key, suffix in (("pdf", "pdf"), ("text", "txt")):
        if record.get(key) is None:
            continue
        try:
            summary[f"{key}_path"] = str(entry_path(cache, record[key], key, f"{digest}.{suffix}"))
        except CacheError as error:
            issues.append(str(error))
    if issues:
        summary["issues"] = issues
    if match:
        summary["match"] = match
    if snippet:
        summary["snippet"] = snippet
    return summary


def bounded_snippet(text: str, query: str, width: int = 240) -> str | None:
    """Window whitespace-normalized text/query, showing the match and eliding a long one."""
    position = text.casefold().find(query.casefold())
    if position < 0:
        return None
    context = width // 3
    start = max(0, position - context)
    end = min(len(text), position + len(query) + context)
    snippet = text[start:end].strip()
    if len(snippet) > width:
        head = width // 2
        snippet = f"{snippet[:head].rstrip()} … {snippet[-(width - head - 3):].lstrip()}"
    return ("…" if start else "") + snippet + ("…" if end < len(text) else "")


def searchable_metadata(record: dict) -> str:
    values = [record.get("title"), record.get("version")]
    for key in ("authors", "identifiers", "locators"):
        value = record.get(key)
        if isinstance(value, list):
            values.extend(value)
    return "\n".join(value for value in values if isinstance(value, str))


def find_records(args: argparse.Namespace) -> dict:
    cache, status, present = open_cache(Path(args.root))
    result = {"cache": str(cache), "cache_present": present, **ignore_fields(status)}
    if not present:
        result.update({"count": 0, "matches": [], "unreadable_records": []})
        return result

    all_records, unreadable = load_records(cache)
    matches: list[dict] = []
    if args.identifier:
        wanted = normalize_identifier(args.identifier)
        wanted_base = arxiv_base(wanted)
        for record in all_records:
            identifiers = record.get("identifiers")
            if not isinstance(identifiers, list):
                continue
            if wanted in identifiers:
                label = "arxiv-version-candidate" if wanted_base and not arxiv_version(wanted) else "exact-identifier"
                matches.append(record_summary(record, cache, label))
            elif wanted_base and any(
                arxiv_base(item) == wanted_base for item in identifiers if isinstance(item, str)
            ):
                matches.append(record_summary(record, cache, "arxiv-version-candidate"))
            if len(matches) >= args.limit:
                break
    else:
        query = " ".join(args.query.split())
        if not query:
            raise CacheError("search query must not be empty")
        for record in all_records:
            metadata = " ".join(searchable_metadata(record).split())
            match = "metadata" if query.casefold() in metadata.casefold() else None
            snippet = bounded_snippet(metadata, query) if match else None
            if not match and record.get("text") is not None:
                try:
                    text_path = entry_path(
                        cache, record["text"], "text", f"{record.get('sha256')}.txt"
                    )
                    text_value = text_path.read_text(encoding="utf-8", errors="replace")
                except (OSError, CacheError):
                    text_value = None
                if text_value is not None:
                    text_value = " ".join(text_value.split())
                    snippet = bounded_snippet(text_value, query)
                    match = "text" if snippet else None
            if match:
                matches.append(record_summary(record, cache, match, snippet))
            if len(matches) >= args.limit:
                break

    result.update({"count": len(matches), "matches": matches, "unreadable_records": unreadable})
    return result


def resolve_digest(cache: Path, value: str) -> Path:
    value = value.lower()
    if not re.fullmatch(r"[0-9a-f]{8,64}", value):
        raise CacheError("content hash must be 8 to 64 hexadecimal characters")
    candidates = sorted((cache / "records").glob(f"{value}*.json"))
    if not candidates:
        raise CacheError(f"no record matches content hash {value}")
    if len(candidates) > 1:
        raise CacheError(f"content hash prefix is ambiguous: {value}")
    return candidates[0]


def show_record(args: argparse.Namespace) -> dict:
    cache, status, present = open_cache(Path(args.root))
    if not present:
        raise CacheError(f"no literature cache at {cache}")
    record = read_record(resolve_digest(cache, args.sha256))
    return {"cache": str(cache), "cache_present": True, **ignore_fields(status), "record": record}


def verify_cache(args: argparse.Namespace) -> tuple[dict, bool]:
    cache, status, present = open_cache(Path(args.root))
    issues: list[dict] = []
    seen_pdf: set[str] = set()
    seen_text: set[str] = set()
    checked = 0

    for path in sorted((cache / "records").glob("*.json")) if present else []:
        checked += 1
        try:
            record = read_record(path)
        except CacheError as error:
            issues.append({"record": path.name, "issue": str(error)})
            continue

        digest = record.get("sha256")
        if record.get("schema_version") != SCHEMA_VERSION:
            issues.append({"record": path.name, "issue": "unsupported schema version"})
        if not isinstance(digest, str) or not SHA256_RE.fullmatch(digest) or path.stem != digest:
            issues.append({"record": path.name, "issue": "invalid or mismatched content hash"})
            continue

        # Reserve the artifact names this record owns before validating its
        # metadata, so a malformed field never turns a live file into an orphan.
        seen_pdf.add(f"{digest}.pdf")
        pdf_entry = record.get("pdf")
        try:
            pdf_path = entry_path(cache, pdf_entry, "pdf", f"{digest}.pdf")
        except CacheError as error:
            issues.append({"record": path.name, "issue": str(error)})
        else:
            if not pdf_path.is_file():
                issues.append({"record": path.name, "issue": "missing PDF"})
            elif readable_digest(pdf_path) != digest:
                issues.append({"record": path.name, "issue": "PDF hash mismatch or unreadable"})

        text_entry = record.get("text")
        if text_entry is not None:
            seen_text.add(f"{digest}.txt")
            try:
                text_path = entry_path(cache, text_entry, "text", f"{digest}.txt")
            except CacheError as error:
                issues.append({"record": path.name, "issue": str(error)})
            else:
                if not text_path.is_file():
                    issues.append({"record": path.name, "issue": "missing extracted text"})
                elif readable_digest(text_path) != text_entry.get("sha256"):
                    issues.append(
                        {"record": path.name, "issue": "text hash mismatch or unreadable"}
                    )

    for directory, seen in (("pdf", seen_pdf), ("text", seen_text)):
        target = cache / directory
        if not target.is_dir():
            continue
        for path in sorted(target.iterdir()):
            if path.is_file() and path.name != ".gitignore" and path.name not in seen:
                issues.append({"path": str(path.relative_to(cache)), "issue": "orphaned artifact"})

    result = {
        "cache": str(cache), "cache_present": present, **ignore_fields(status),
        "records_checked": checked, "valid": not issues, "issues": issues,
    }
    return result, not issues


def init_result(args: argparse.Namespace) -> dict:
    cache, status = initialize(Path(args.root))
    return {
        "cache": str(cache), "cache_present": True, **ignore_fields(status),
        "schema_version": SCHEMA_VERSION,
    }


def print_warnings(result: dict) -> None:
    for warning in result.get("warnings", []):
        print(f"warning: {warning}", file=sys.stderr)


def print_human(result: dict) -> None:
    if "matches" in result:
        if not result.get("cache_present", True):
            print(f"no literature cache at {result['cache']}")
        print(f"{result['count']} match(es) in {result['cache']}")
        for item in result["matches"]:
            label = item.get("title") or item["sha256"]
            print(f"- {label} [{item.get('match', 'match')}] {item['sha256']}")
            if item.get("identifiers"):
                print(f"  identifiers: {', '.join(item['identifiers'])}")
            if item.get("snippet"):
                print(f"  {item['snippet']}")
            for issue in item.get("issues", []):
                print(f"  ! {issue}")
        for entry in result.get("unreadable_records", []):
            print(f"! skipped {entry['record']}: {entry['issue']}")
    elif "valid" in result:
        print(f"checked {result['records_checked']} record(s): {'valid' if result['valid'] else 'invalid'}")
        for issue in result["issues"]:
            print(f"- {issue.get('record') or issue.get('path')}: {issue['issue']}")
    elif "record" in result:
        record = result["record"]
        print(f"{result.get('action', 'record')}: {record.get('title') or record['sha256']}")
        print(f"sha256: {record['sha256']}")
        print(f"identifiers: {', '.join(record.get('identifiers', [])) or '(none)'}")
        print(f"extraction: {record.get('extraction', {}).get('status', 'unknown')}")
    else:
        coverage = "directory ignored by Git" if result["git_ignored"] else "outside Git"
        print(f"initialized {result['cache']} ({coverage})")
    print_warnings(result)


def add_common_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--root", default=".", help="research repository root (default: current directory)")
    parser.add_argument("--format", choices=("text", "json"), default="text")


def parser() -> argparse.ArgumentParser:
    main = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = main.add_subparsers(dest="command", required=True)

    init = commands.add_parser("init", help="create and verify the ignored cache")
    add_common_options(init)

    add = commands.add_parser("add", help="ingest a local PDF")
    add_common_options(add)
    add.add_argument("--pdf", required=True)
    add.add_argument("--id", dest="identifier", action="append", required=True, help="repeatable scheme:value identifier (at least one required)")
    add.add_argument("--title")
    add.add_argument("--author", action="append")
    add.add_argument("--version", help="version label or revision date; numeric arXiv labels must agree with --id")
    add.add_argument("--source-url", action="append")
    add.add_argument("--date-checked", help="ingest date YYYY-MM-DD (default: current UTC date; refreshed on re-ingest)")
    add.add_argument("--retention-basis", required=True, help="why local retention is authorized")
    add.add_argument("--text", help="pre-extracted plaintext to cache")
    add.add_argument("--text-tool", help="tool that produced supplied --text")
    add.add_argument("--no-extract", action="store_true", help="do not invoke pdftotext")
    add.add_argument(
        "--replace-metadata", action="store_true",
        help="overwrite a stored title or version instead of reporting a conflict",
    )

    find = commands.add_parser("find", help="search identifiers, metadata, or cached text")
    add_common_options(find)
    selector = find.add_mutually_exclusive_group(required=True)
    selector.add_argument("--id", dest="identifier")
    selector.add_argument("--query")
    find.add_argument("--limit", type=int, default=20)

    show = commands.add_parser("show", help="show one record by hash or hash prefix")
    add_common_options(show)
    show.add_argument("sha256")

    verify = commands.add_parser("verify", help="verify records and cached artifact hashes")
    add_common_options(verify)
    return main


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "init":
            result, success = init_result(args), True
        elif args.command == "add":
            result, success = ingest(args), True
        elif args.command == "find":
            if not 1 <= args.limit <= 100:
                raise CacheError("--limit must be between 1 and 100")
            result, success = find_records(args), True
        elif args.command == "show":
            result, success = show_record(args), True
        else:
            result, success = verify_cache(args)
        if args.format == "json":
            print(json.dumps(result, indent=2, ensure_ascii=False, sort_keys=True))
            print_warnings(result)
        else:
            print_human(result)
        return EXIT_OK if success else EXIT_INVALID
    except (CacheError, OSError) as error:
        if getattr(args, "format", "text") == "json":
            print(json.dumps({"error": str(error)}, ensure_ascii=False))
        else:
            print(f"error: {error}", file=sys.stderr)
        return EXIT_ERROR
    except Exception as error:  # noqa: BLE001 - keep a crash distinguishable from a verdict
        message = f"internal error: {type(error).__name__}: {error}"
        if getattr(args, "format", "text") == "json":
            print(json.dumps({"error": message}, ensure_ascii=False))
        else:
            print(message, file=sys.stderr)
        return EXIT_INTERNAL


if __name__ == "__main__":
    raise SystemExit(main())
