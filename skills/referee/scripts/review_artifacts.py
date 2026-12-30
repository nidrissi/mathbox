"""Read and validate a prepared referee run with the Python standard library."""

import argparse
import hashlib
import json
import re
import stat
import sys
from collections import Counter
from itertools import islice
from pathlib import Path

if __package__:
    from . import prepare_manuscript as prep
else:
    import prepare_manuscript as prep

LANES = {"correctness", "adversarial", "exposition", "notation", "claims"}
WHOLE_PAPER_LANES = {"notation", "claims"}
STATUSES = {"complete", "partial", "not_reviewed", "reused"}
SAFE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
NEWLINE = re.compile(r"\r\n?|\n")
REVIEW_VERSION = 2
REPORT_SECTIONS = [
    "Summary",
    "Main mathematical concerns",
    "Other mathematical concerns",
    "Exposition and organization",
    "Claim and scope assessment",
    "Questions for the authors",
    "Suggested revisions",
    "Overall assessment",
]
INVALID = (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError)


def valid_confidence(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value <= 1


def require(condition, message):
    if not condition:
        raise ValueError(message)


def regular_path(path, directory=False):
    """Check existing path components before opening manuscript-supplied artifacts."""
    path = Path(path).absolute()
    prep.exclude_timeline(path)
    for parent in reversed(path.parents):
        require(not parent.is_symlink(), f"Symbolic link in review path: {parent}")
    mode = path.lstat().st_mode
    require((stat.S_ISDIR if directory else stat.S_ISREG)(mode), f"Unexpected file type: {path}")
    return path


def read_text(path):
    return regular_path(path).read_bytes().decode("utf-8")


def read_json(path):
    result = json.loads(read_text(path))
    require(isinstance(result, dict), f"Expected a JSON object: {path}")
    return result


def fingerprint(value):
    return prep.digest(json.dumps(value, ensure_ascii=False, sort_keys=True))


def file_hash(path):
    return hashlib.sha256(regular_path(path).read_bytes()).hexdigest()


def identities(manifest):
    return {
        "schema_version": 1,
        "manuscript_sha256": manifest["source_sha256"],
        "source_files_sha256": manifest["source_files_sha256"],
        "contract_sha256": manifest["contract_sha256"],
    }


def review_identity(manifest):
    # A comparison describes the previous run. It is not part of this snapshot.
    return {
        **identities(manifest),
        "schema_version": REVIEW_VERSION,
        "snapshot_sha256": fingerprint({k: v for k, v in manifest.items() if k != "comparison"}),
    }


def check_identity(record, manifest):
    identity = review_identity(manifest) if record.get("schema_version") == REVIEW_VERSION else identities(manifest)
    require(
        type(record.get("schema_version")) is int
        and all(record.get(k) == v for k, v in identity.items()),
        "Artifact belongs to a different snapshot or review contract",
    )


def run_directory(run):
    # Preparation permits caller-selected parent aliases (e.g. macOS /var).
    # Resolve that parent once. The run itself and every managed child must be real.
    run = Path(run).absolute()
    prep.exclude_timeline(run)
    return regular_path(run.parent.resolve() / run.name, directory=True)


def read_snapshot(run):
    manifest, _, _ = _read_snapshot(run)
    return manifest


def _read_snapshot(run):
    run = run_directory(run)
    m = read_json(run / "manifest.json")
    tex = read_text(run / "full-source.tex")
    require(
        m["schema_version"] == 1 and prep.digest(tex) == m["source_sha256"],
        "Invalid manuscript snapshot identity",
    )
    require(
        prep.digest(json.dumps(m["sources"], sort_keys=True)) == m["source_files_sha256"],
        "Invalid source inventory identity",
    )
    require(
        isinstance(m["contract_files"], dict)
        and all(
            prep.HASH_RE.fullmatch(h) for h in [m["contract_sha256"], *m["contract_files"].values()]
        ),
        "Invalid contract fingerprints",
    )
    sources = {source["path"] for source in m["sources"]}
    require(
        m["main"] in sources and len(sources) == len(m["sources"]),
        "Invalid main or duplicate source",
    )
    end = 0
    for span in m["source_map"]:
        start, stop = span["expanded_start"], span["expanded_end"]
        require(start == end and start < stop <= len(tex), "Invalid expanded source span")
        if span["path"] is None:
            require(
                span.get("synthetic") == "input-boundary-newline" and tex[start:stop] == "\n",
                "Invalid synthetic source span",
            )
        else:
            require(
                span["path"] in sources
                and span["source_line"] >= 1
                and span["source_start"] >= 0
                and span["source_end"] - span["source_start"] == stop - start,
                "Invalid original source locator",
            )
        end = stop
    require(end == len(tex), "Incomplete source map")
    require(m["split_level"] in prep.SPLIT_LEVELS, "Invalid split level")
    context = read_json(run / "context.json")
    require(
        prep.digest(prep.context_identity(context)) == m["global_context_sha256"],
        "Invalid context snapshot",
    )
    units = m["units"]
    # Old snapshots retain the boundaries of the preparation helper that created them.
    helper = hashlib.sha256(Path(prep.__file__).read_bytes()).hexdigest()
    if helper == m["contract_files"].get("scripts/prepare_manuscript.py"):
        extracted, index = prep.extract(tex, m["source_map"], m["split_level"])
        require(extracted == units and context == index, "Snapshot disagrees with preparation")
    occurrences = Counter()
    paths = set()
    previous_end = 0
    for unit in units:
        start, stop = unit["expanded_start"], unit["expanded_end"]
        require(previous_end <= start <= stop <= len(tex), "Invalid unit span")
        previous_end = stop
        relative = unit["file"]
        require(
            re.fullmatch(r"sections/[A-Za-z0-9_-]+\.tex", relative) and relative not in paths,
            "Invalid or duplicate unit file",
        )
        paths.add(relative)
        content = read_text(run / relative)
        identity = prep.digest(unit["kind"] + "\0" + unit["title"] + "\0" + content)
        occurrences[identity] += 1
        require(
            content == tex[start:stop]
            and prep.digest(content) == unit["sha256"]
            and unit["identity_sha256"] == identity
            and unit["id"] == f"sha256:{identity}:{occurrences[identity]}"
            and unit["location"] == prep.locate(m["source_map"], tex, start),
            f"Unit snapshot mismatch: {relative}",
        )
    return m, tex, context


def indexed(records, field):
    require(isinstance(records, list), f"Expected an array indexed by {field}")
    result = {}
    for record in records:
        require(isinstance(record, dict), f"Expected an object indexed by {field}")
        key = record[field]
        require(
            isinstance(key, str) and SAFE_ID.fullmatch(key) and key not in result,
            f"Invalid or duplicate {field}: {key!r}",
        )
        result[key] = record
    return result


def check_assignment(record):
    fields = {
        "assignment_source",
        "requested_model",
        "requested_reasoning",
        "actual_model",
        "actual_reasoning",
        "fallback_reason",
    }
    assignment = record.get("model_assignment")
    require(
        isinstance(assignment, dict)
        and fields <= assignment.keys()
        and all(assignment[k] is None or isinstance(assignment[k], str) for k in fields),
        "Missing or invalid model assignment",
    )


def exact_model_id(value):
    """Return value when it can be an exact model ID, otherwise None.

    Markdown fallbacks such as "unknown", "GPT-6 (exact ID unavailable)" and their
    variants never qualify: an exact ID has no whitespace or parentheses. A bare
    family name cannot be told apart from an ID here; only its producer can authenticate it.
    """
    if not nonblank(value) or not value.isprintable():
        return None
    if any(c.isspace() or c in "()" for c in value) or value.rstrip(".,;:!").lower() == "unknown":
        return None
    return value


def valid_check(check):
    if isinstance(check, str):
        return bool(check.strip())
    return isinstance(check, dict) and all(
        isinstance(check.get(key), str) and check[key].strip() for key in ("location", "analysis")
    )


def validate_pass(raw, coverage, units, *, historical=False):
    status = coverage["status"]
    # Reused historical artifacts need not be rewritten; absent fields stay unknown.
    reused = status == "reused"
    if "model_assignment" in coverage or not (reused or historical):
        check_assignment(coverage)
    if "model_assignment" in raw or not historical and status not in {"not_reviewed", "reused"}:
        check_assignment(raw)
    pid = coverage["pass_id"]
    require(raw.get("pass_id") == pid and SAFE_ID.fullmatch(pid), "Pass identity mismatch")
    lanes = coverage["lanes"]
    require(isinstance(lanes, list) and lanes and set(lanes) <= LANES, f"Invalid lanes: {pid}")
    require(
        status in STATUSES
        and isinstance(coverage["unit_ids"], list)
        and set(coverage["unit_ids"]) <= units,
        f"Invalid coverage: {pid}",
    )
    context = coverage.get("context", []) if reused or historical else coverage["context"]
    notes = coverage.get("notes", []) if reused or historical else coverage["notes"]
    blind = coverage.get("blind") if reused or historical else coverage["blind"]
    require(
        isinstance(context, list)
        and isinstance(notes, list)
        and all(isinstance(n, str) for n in notes),
        f"Missing evidence inventory: {pid}",
    )
    require(blind is None or isinstance(blind, bool), f"Invalid blindness: {pid}")
    if status in {"complete", "reused"}:
        checks = raw.get("checks")
        require(
            coverage["unit_ids"]
            and isinstance(checks, list)
            and checks
            and all(valid_check(check) for check in checks),
            f"Missing reviewed units/checks: {pid}",
        )
    if status in {"partial", "not_reviewed"} or blind is False:
        require(
            notes and all(isinstance(n, str) and n.strip() for n in notes),
            f"Missing coverage limitation or exposure note: {pid}",
        )
    for issue in indexed(raw["issues"], "id").values():
        validate_issue(issue, pid, lanes, coverage["unit_ids"])


def mapped_lines(tex, spans, path, first, last):
    """Yield the original line number and its expanded interval, including repeated inputs."""
    for span in spans:
        if span["path"] != path or span["source_line"] > last:
            continue
        start, stop = span["expanded_start"], span["expanded_end"]
        breaks = NEWLINE.finditer(tex, start, stop)
        line = max(first, span["source_line"])
        skip = line - span["source_line"]
        if skip >= stop - start:
            continue
        if skip:
            previous = next(islice(breaks, skip - 1, skip), None)
            if previous is None:
                continue
            start = previous.end()
        while start < stop and line <= last:
            following = next(breaks, None)
            end = following.end() if following else stop
            yield line, start, end
            start = end
            line += 1


def source_line_ranges(tex, spans, path, line):
    for _, start, stop in mapped_lines(tex, spans, path, line, line):
        yield start, stop


def source_locators(issue, spans):
    """Prefer mapped paths. An unavailable file reference has a line but no mapped path."""
    paths = sorted({s["path"] for s in spans if s["path"]}, key=len, reverse=True)
    pattern = "|".join(re.escape(path) for path in paths) or r"(?!)"
    return re.finditer(rf"(?:(?<![\w./-])(?P<path>{pattern})|\.[\w-]+):(?P<line>\d+)\b",
                       issue["location"])


def check_cited_lines(issue, tex, spans, locator, start, stop):
    """Check each endpoint and require the quote to overlap a mapped line of the cited file."""
    location = issue["location"]
    quote = issue["quote"]
    hit = not quote
    offset = locator.start("line")
    while True:
        segment = re.match(r"(\d+)(?:\s*[-–—]\s*(\d+))?", location[offset:])
        first = int(segment[1])
        last = int(segment[2]) if segment[2] else first
        require(1 <= first <= last, f"Invalid source line range: {issue['id']}")
        ends = {first, last}
        for line, left, right in mapped_lines(tex, spans, locator["path"], first, last):
            if left >= stop or right <= start:
                continue
            ends.discard(line)
            if not hit:
                # The quote may start on a preceding line or continue beyond this one.
                hit = tex.find(quote, max(start, left - len(quote) + 1),
                               min(stop, right + len(quote) - 1)) >= 0
        require(not ends, f"Source line outside its scope: {issue['id']}")
        offset += segment.end()
        # A filename such as 2024.tex:1 starts a new citation, not another line number.
        separator = re.match(r"\s*,\s*(?=\d)(?![\w./-]+:\d)", location[offset:])
        if not separator:
            break
        offset += separator.end()
    require(hit, f"Quotation does not touch the cited line: {issue['id']}")


def locate_finding_unit(issue, tex, units, spans, preamble_end):
    """Resolve missing attribution from the original source. None denotes the preamble."""
    lines = [list(source_line_ranges(tex, spans, match["path"], int(match["line"])))
             for match in source_locators(issue, spans) if match["path"]]
    quote = issue["quote"]
    has_quote = bool(quote.strip())
    require(has_quote or lines, f"Missing quote or source line for {issue['id']}")

    regions = [(None, 0, preamble_end)]
    regions.extend((u["id"], u["expanded_start"], u["expanded_end"]) for u in units)
    matches = [
        uid for uid, start, stop in regions
        if start < stop and (not has_quote or tex.find(quote, start, stop) >= 0)
        and all(any(left < stop and start < right for left, right in ranges) for ranges in lines)
    ]
    require(len(matches) == 1, f"Cannot locate {issue['id']} in one unit or the preamble")
    return matches[0]


def check_quote(issue, tex, units, spans, preamble_end):
    """Check verbatim evidence in its stated scope. False means a manual locator only."""
    start, stop = 0, len(tex)
    if "unit_id" in issue and issue["unit_id"] is None:
        uid = locate_finding_unit(issue, tex, units, spans, preamble_end)
        require(uid is None, f"Body finding requires its prepared unit: {issue['id']}")
        stop = preamble_end
    elif "unit_id" in issue:
        unit = next((u for u in units if u["id"] == issue["unit_id"]), None)
        require(unit, f"Unknown unit: {issue['id']}")
        start, stop = unit["expanded_start"], unit["expanded_end"]

    quote = issue["quote"]
    require(not quote or (quote.strip() and tex.find(quote, start, stop) >= 0),
            f"Cannot locate quotation in its source scope: {issue['id']}")
    locators = list(source_locators(issue, spans))
    for locator in locators:
        if locator["path"]:
            check_cited_lines(issue, tex, spans, locator, start, stop)
    # Check every known reference even when another needs manual inspection.
    return bool(quote or locators) and all(locator["path"] for locator in locators)


def validate_issue(issue, pid, lanes, unit_ids):
    unit_ok = issue["unit_id"] in unit_ids or (
        issue["unit_id"] is None and issue["lane"] in WHOLE_PAPER_LANES
    )
    require(
        issue["reviewer"] == pid and issue["lane"] in lanes and unit_ok,
        f"Misattributed finding: {issue['id']}",
    )
    require(
        issue["severity"] in {"critical", "major", "moderate", "minor"}
        and valid_confidence(issue["confidence"]),
        f"Invalid grading: {issue['id']}",
    )
    # The protocol permits an empty quote when no exact text applies.
    require(
        all(
            isinstance(issue[k], str) and issue[k].strip()
            for k in ("title", "type", "location", "analysis", "suggested_fix")
        )
        and isinstance(issue["quote"], str),
        f"Incomplete textual finding: {issue['id']}",
    )


def disposition_ids(findings):
    leads = findings.get("prior_lead_ids", [])
    require(
        isinstance(leads, list) and all(isinstance(k, str) and SAFE_ID.fullmatch(k) for k in leads),
        "Invalid prior lead IDs",
    )
    expected = set(indexed(findings["issues"], "id"))
    require(
        len(set(leads)) == len(leads) and not expected.intersection(leads), "Duplicate prior lead"
    )
    return expected.union(leads)


def validate_reconciliation(rec, findings):
    entries = indexed(rec["entries"], "finding_id")
    require(
        set(entries) == disposition_ids(findings), "Every finding and prior lead needs one disposition"
    )
    concerns = indexed(rec["concerns"], "id")
    links = {key: set() for key in concerns}
    for fid, entry in entries.items():
        state, cid = entry["disposition"], entry["final_concern_id"]
        require(
            entry["reason"].strip()
            and isinstance(entry["checked_locations"], list)
            and isinstance(entry["specialist_artifacts"], list),
            f"Missing disposition evidence: {fid}",
        )
        if state in {"retained", "conditional", "merged"}:
            require(cid in concerns, f"Dangling concern for {fid}")
            if state == "conditional":
                require(
                    concerns[cid]["evidence_status"] in {"conditional", "question"},
                    f"Conditional finding marked as established: {fid}",
                )
            links[cid].add(fid)
        else:
            require(state in {"dismissed", "stale"} and cid is None, f"Invalid disposition: {fid}")
    for cid, concern in concerns.items():
        if links[cid]:
            require(
                any(entries[fid]["disposition"] != "merged" for fid in links[cid]),
                f"Merged findings lack a canonical disposition: {cid}",
            )
        require(
            concern["lane"] in LANES | {"final-referee"}
            and concern["severity"] in {"critical", "major", "moderate", "minor"}
            and valid_confidence(concern["confidence"]),
            f"Invalid concern grade: {cid}",
        )
        require(
            all(
                isinstance(concern[k], str) and concern[k].strip()
                for k in ("title", "location", "analysis", "suggested_fix")
            )
            and isinstance(concern["quote"], str),
            f"Incomplete concern: {cid}",
        )
        require(
            isinstance(concern["finding_ids"], list)
            and len(concern["finding_ids"]) == len(links[cid])
            and set(concern["finding_ids"]) == links[cid],
            f"Finding references disagree: {cid}",
        )
        require(
            concern["evidence_status"]
            in {"refuted", "gap", "conditional", "question", "presentation"}
            and concern["provenance"],
            f"Missing concern evidence: {cid}",
        )


def check_embedded_coverage(raw, row, coordinator):
    """Compare the returned coverage with the coordinator's account of the same work."""
    message = f"Coverage disagrees with raw pass: {row['pass_id']}"
    reused = row["status"] == "reused"
    original = raw["coverage"]
    expected = dict(original)
    if reused:
        require(original["status"] in {"complete", "reused"}, message)
        expected["status"] = "reused"
        # Older schema-1 passes may omit fields that the new row records as unknown.
        for field, unknown in (("blind", None), ("context", [])):
            if field not in expected and row.get(field) == unknown and field in row:
                expected[field] = unknown
        if "model_assignment" not in original and "model_assignment" in row:
            reported = row["model_assignment"]
            require(reported == raw.get("model_assignment", dict.fromkeys(reported)), message)
            expected["model_assignment"] = reported
    if reused or coordinator:
        original_notes = original.get("notes", [])
        notes = row.get("notes", [])
        require(isinstance(original_notes, list) and all(n in notes for n in original_notes), message)
        if "notes" in row:
            expected["notes"] = notes
        if coordinator and not reused and original.get("model_assignment") != row.get("model_assignment"):
            # Only actual settings can differ between pass and launch evidence.
            check_assignment(original)
            require(any(n.strip() and n not in original_notes for n in notes), message)
            expected["model_assignment"] = dict(original["model_assignment"])
            for field in ("actual_model", "actual_reasoning"):
                expected["model_assignment"][field] = row["model_assignment"][field]
    require(expected == row, message)


def nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def read_attempt(run, record, pid):
    """Only follow an explicitly named runner receipt within the run."""
    name = record.get("receipt")
    if name is None:
        require(record.get("receipt_sha256") is None, f"Missing named provider receipt: {pid}")
        return None, None
    require(
        isinstance(name, str) and re.fullmatch(rf"attempts/{re.escape(pid)}-[a-f0-9]{{32}}\.json", name),
        f"Invalid provider receipt path: {pid}",
    )
    path = run / name
    attempt = read_json(path)
    require(attempt["pass_id"] == pid, f"Provider receipt belongs to a different pass: {pid}")
    return attempt, file_hash(path)


def check_provider(attempt, record, pid):
    require(attempt["completed"] is True and not attempt.get("truncated")
            and isinstance(attempt["parsed"], dict),
            f"Missing completed provider return: {pid}")
    metadata = attempt.get("response_metadata") or {}
    reasoning = metadata.get("reasoning") or {}
    actual = record["model_assignment"]
    # Runners record a blank or label-like response model as null. Older runs copied it.
    reported = metadata.get("model")
    require((reported is None or (isinstance(reported, str) and reported.isprintable()))
            and actual["actual_model"] in (reported, exact_model_id(reported))
            and actual["actual_reasoning"] == (reasoning.get("effort") if isinstance(reasoning, dict) else None),
            f"Execution settings disagree with provider receipt: {pid}")
    return attempt["parsed"]


def observation_coverage(raw, coverage=None, failure_category=None):
    """Normalize one observation. The reviewer owns its scope, checks and limitations."""
    pid = raw["pass_id"]
    embedded = raw.get("coverage")
    require(isinstance(embedded, dict), f"Invalid observation coverage: {pid}")
    original = {"pass_id": pid, "model_assignment": raw["model_assignment"], **embedded}
    require(original["pass_id"] == pid and original["model_assignment"] == raw["model_assignment"],
            f"Observation disagrees with its own coverage: {pid}")
    require(raw.get("status", original["status"]) == original["status"]
            and isinstance(raw.get("self_contained", False), bool),
            f"Conflicting observation status or invalid dependency declaration: {pid}")
    require(not raw.get("limitations") and not original.get("limitations"),
            f"Separate unchecked scopes from conditional dependencies: {pid}")
    row = dict(original)
    if coverage is not None:
        row.update(coverage)
    require(row["pass_id"] == pid and row["status"] != "reused", f"Expected a fresh pass: {pid}")
    require("receipt_sha256" not in row and "reuse" not in row, f"Unexpected receipt fields: {pid}")
    check_assignment(row)
    for field in ("unchecked_scopes", "conditional_dependencies"):
        # A legacy omission cannot be taken as confirmation that a list is empty.
        values = raw.get(field, original.get(field))
        require(isinstance(values, list) and all(nonblank(v) for v in values)
                and original.get(field, values) == row.get(field, values) == values,
                f"Invalid {field}: {pid}")
        original[field] = row[field] = values
    if row["unchecked_scopes"]:
        for item in (original, row):
            require(isinstance(item.get("notes"), list), f"Invalid notes: {pid}")
            if item["status"] == "complete":
                item["status"] = "partial"
            item["notes"] = list(item["notes"]) + [
                gap for gap in row["unchecked_scopes"] if gap not in item["notes"]
            ]
    category = failure_category or raw.get("failure_category") or original.get("failure_category")
    if row["status"] == "not_reviewed" and category is None:
        category = "not_reviewed"
    require(category is None or (nonblank(category) and row["status"] != "complete"
            and SAFE_ID.fullmatch(category)), f"Invalid failure category: {pid}")
    require(raw.get("failure_category", category) == original.get("failure_category", category)
            == row.get("failure_category", category) == category, f"Failure category changed: {pid}")
    original["failure_category"] = row["failure_category"] = category
    check_embedded_coverage(dict(raw, coverage=original), row, coordinator=True)
    require(all(nonblank(row.get(k)) for k in ("method", "executor", "scope"))
            and row["unit_ids"] and len(set(row["unit_ids"])) == len(row["unit_ids"])
            and len(set(row["lanes"])) == len(row["lanes"]), f"Invalid scope: {pid}")
    if row["status"] == "not_reviewed":
        require(not raw["issues"] and not raw.get("checks") and not row["context"]
                and row["blind"] is None, f"Unreviewed pass claims evidence: {pid}")
    else:
        require(isinstance(row["context"], list) and row["context"]
                and all(nonblank(item) for item in row["context"]) and isinstance(row["blind"], bool)
                and isinstance(raw.get("checks"), list) and raw["checks"]
                and all(valid_check(c) for c in raw["checks"]), f"Missing context or checks: {pid}")
    return row


def check_returned_issues(run, raw, row, returned):
    """Reconstruct the only allowed edits to a provider's indexed findings."""
    pid = row["pass_id"]
    require(len(row["lanes"]) == 1 and isinstance(returned, list), f"Invalid provider scope: {pid}")
    lane = row["lanes"][0]
    kept = iter(raw["issues"])
    current = next(kept, None)
    for index, source in enumerate(returned, 1):
        fid = f"{pid}-F{index:03d}"
        disclosed = any(fid in note for note in row["notes"])
        if current is None or current["id"] != fid:
            require(row["status"] == "partial" and disclosed, f"Unreported provider issue: {fid}")
            continue
        expected = dict(source, id=fid, reviewer=pid, lane=lane)
        uid = source["unit_id"]
        if uid != current["unit_id"]:
            require(disclosed, f"Undisclosed unit repair: {fid}")
            if lane in WHOLE_PAPER_LANES:
                require(uid is None or uid.strip().lower() in {"", "preamble"},
                        f"Reassigned provider issue: {fid}")
                manifest = read_json(run / "manifest.json")
                expected["unit_id"] = locate_finding_unit(
                    expected, read_text(run / "full-source.tex"), manifest["units"],
                    manifest["source_map"], len(read_json(run / "context.json")["preamble"]),
                )
            else:
                require(len(row["unit_ids"]) == 1, f"Ambiguous unit repair: {fid}")
                expected["unit_id"] = row["unit_ids"][0]
        require(current == expected, f"Finding differs from provider receipt: {fid}")
        current = next(kept, None)
    require(current is None, f"Unexpected finding outside provider receipt: {pid}")


def verify_observation(run, raw, row):
    """Bind the normalized pass to the original attempt where one exists."""
    pid = row["pass_id"]
    attempt, digest = read_attempt(run, raw, pid)
    if row["method"] == "provider review" and row["status"] != "not_reviewed":
        require(attempt is not None, f"Missing provider receipt: {pid}")
    if attempt is not None:
        require(raw.get("receipt_sha256") == fingerprint(attempt), f"Changed provider receipt: {pid}")
        require(raw["model_assignment"] == row["model_assignment"],
                f"Provider attribution changed: {pid}")
        if row["status"] != "not_reviewed":
            data = check_provider(attempt, raw, pid)
            require(data["checks"] == raw["checks"] and data["self_contained"] == raw.get("self_contained")
                    and data["unchecked_scopes"] == row["unchecked_scopes"]
                    and data["conditional_dependencies"] == row["conditional_dependencies"],
                    f"Provider evidence disagrees: {pid}")
            check_returned_issues(run, raw, row, data["issues"])
            if row["status"] == "complete":
                require(data["status"] == "complete" and not data.get("limitations"),
                        f"Incomplete provider return: {pid}")
    return digest


def unit_locators(manifest, unit):
    """Keep the original file coordinates of every fragment, including nested inputs."""
    start, stop = unit["expanded_start"], unit["expanded_end"]
    fragments = []
    for span in manifest["source_map"]:
        left, right = max(start, span["expanded_start"]), min(stop, span["expanded_end"])
        if left < right and span["path"] is not None:
            offset = span["source_start"] + left - span["expanded_start"]
            line = unit["location"]["line"] if left == start else span["source_line"]
            fragments.append((span["path"], offset, line, left - start, right - start))
    return unit["location"], fragments


def receipt_snapshot(manifest, row):
    counts = Counter(unit["identity_sha256"] for unit in manifest["units"])
    inspected = set(row["unit_ids"])
    return {
        **review_identity(manifest),
        "main": manifest["main"],
        "global_context_sha256": manifest["global_context_sha256"],
        "locations_sha256": fingerprint({u["id"]: unit_locators(manifest, u) for u in manifest["units"]
                                          if u["id"] in inspected}),
        "ambiguous": any(counts[uid.split(":")[1]] > 1 for uid in row["unit_ids"]),
    }


def pass_receipt(run, manifest, raw, row):
    pid = row["pass_id"]
    units = {u["id"] for u in manifest["units"]}
    validate_pass(raw, row, units)
    if row["status"] == "complete" and WHOLE_PAPER_LANES.intersection(row["lanes"]):
        require(set(row["unit_ids"]) == units, f"Incomplete whole-paper scope: {pid}")
    snapshot = receipt_snapshot(manifest, row)
    if "snapshot" in raw:
        check_identity(raw["snapshot"], manifest)
    if raw["issues"]:
        unresolved_quotes(raw["issues"], manifest, read_text(run / "full-source.tex"),
                          read_json(run / "context.json"))
    return {
        "schema_version": REVIEW_VERSION,
        "snapshot": snapshot,
        "coverage": row,
        "observation_sha256": file_hash(run / "passes" / f"{pid}.json"),
        "attempt_sha256": verify_observation(run, raw, row),
    }


def can_reuse(receipt, raw, manifest):
    """Check a complete original observation against the proposed destination."""
    row = receipt["coverage"]
    if row["status"] != "complete" or row["unchecked_scopes"]:
        return False
    units = {u["id"] for u in manifest["units"]}
    if not set(row["unit_ids"]) <= units:
        return False
    old = receipt["snapshot"]
    new = receipt_snapshot(manifest, row)
    if WHOLE_PAPER_LANES.intersection(row["lanes"]):
        return old == new and set(row["unit_ids"]) == units
    if old == new:
        return True
    # Across revisions, stable unit IDs map byte-identical text, title and kind.
    # An occurrence number does not disambiguate duplicated material.
    return (raw.get("self_contained") is True
            and not row["conditional_dependencies"]
            and not old["ambiguous"] and not new["ambiguous"]
            and (not raw["issues"] or old["locations_sha256"] == new["locations_sha256"])
            and all(old[key] == new[key] for key in ("main", "contract_sha256", "global_context_sha256")))


def reused_coverage(row, reason):
    require(nonblank(reason), "Reuse needs a justification")
    return dict(row, status="reused", notes=[*row["notes"], reason],
                reuse={"reason": reason, "unit_ids": row["unit_ids"]})


def read_sealed(run, pid):
    """Validate the original receipt without editing or relocating any evidence."""
    require(isinstance(pid, str) and SAFE_ID.fullmatch(pid), "Invalid pass ID")
    path = run / "receipts" / f"{pid}.json"
    receipt = read_json(path)
    raw_path = run / "passes" / f"{pid}.json"
    raw = read_json(raw_path)
    require(receipt["schema_version"] == REVIEW_VERSION
            and receipt["observation_sha256"] == file_hash(raw_path)
            and raw["pass_id"] == pid, f"Observation disagrees with receipt: {pid}")
    row = receipt["coverage"]
    require(row == observation_coverage(raw, row, row["failure_category"]),
            f"Invalid receipt coverage: {pid}")
    validate_pass(raw, row, set(row["unit_ids"]))
    require(receipt["attempt_sha256"] == verify_observation(run, raw, row),
            f"Provider attempt bytes changed: {pid}")
    snapshot = receipt["snapshot"]
    require(snapshot["schema_version"] == REVIEW_VERSION and isinstance(snapshot["ambiguous"], bool)
            and nonblank(snapshot["main"]) and all(prep.HASH_RE.fullmatch(snapshot[key]) for key in (
                "manuscript_sha256", "source_files_sha256", "contract_sha256",
                "snapshot_sha256", "locations_sha256", "global_context_sha256",
            )), f"Invalid receipt snapshot: {pid}")
    if "snapshot" in raw:
        require(all(raw["snapshot"][k] == snapshot[k]
                    for k in ("manuscript_sha256", "source_files_sha256", "contract_sha256")),
                f"Pass and receipt snapshots disagree: {pid}")
    return raw, receipt, dict(row, receipt_sha256=file_hash(path))


def reusable_pass(origin, pid, manifest):
    """Return original bytes as a decoded object, or None for ineligible evidence."""
    origin = run_directory(origin)
    require(isinstance(pid, str) and SAFE_ID.fullmatch(pid), "Invalid pass ID")
    if not (origin / "receipts" / f"{pid}.json").exists():
        return None
    raw, receipt, row = read_sealed(origin, pid)
    if not can_reuse(receipt, raw, manifest):
        return None
    if (origin / "findings.json").exists():
        findings = read_json(origin / "findings.json")
        if findings["schema_version"] != REVIEW_VERSION:
            return None
        original = indexed(findings["coverage"], "pass_id")[pid]
        if original["status"] == "reused":
            row = reused_coverage(row, original["reuse"]["reason"])
        require(row == original, f"Original coverage disagrees with receipt: {pid}")
    return raw


def coverage_summary(manifest, findings):
    """Describe checked cells separately from bookkeeping and mathematical validity."""
    required = {(lane, u["id"]) for lane in LANES for u in manifest["units"] if u["reviewable"]}
    covered = set()
    incomplete, reusable, conditional = [], [], []
    historical = findings["schema_version"] == 1
    for row in findings["coverage"]:
        pid = row["pass_id"]
        if row.get("conditional_dependencies"):
            conditional.append(pid)
        if historical or row["status"] not in {"complete", "reused"}:
            incomplete.append(pid)
            continue
        reusable.append(pid)
        covered.update((lane, uid) for lane in row["lanes"] for uid in row["unit_ids"])
    missing = [{"lane": lane, "unit_id": uid} for lane, uid in sorted(required - covered)]
    return {"complete": bool(required) and not missing and not incomplete,
            "historical": historical, "missing": missing, "incomplete": incomplete,
            "reusable": reusable, "conditional": conditional,
            "unsealed": findings.get("unsealed", []),
            "unresolved_quotes": findings.get("unresolved_quotes", [])}


def skipped_units(manifest):
    return [{"unit_id": u["id"], "reason": u["skip_reason"]}
            for u in manifest["units"] if not u["reviewable"]]


def pass_ids(run, directory):
    path = run / directory
    if not path.exists() and not path.is_symlink():
        return set()
    regular_path(path, directory=True)
    return {regular_path(p).stem for p in path.glob("*.json")}


def legacy_pass(run, manifest, row, coordinator):
    """Read v1 in place. Never convert reported coverage into a receipt."""
    pid = row["pass_id"]
    path = run / "passes" / f"{pid}.json"
    if row["status"] == "not_reviewed" and not path.exists():
        raw = {"pass_id": pid, "issues": []}
    else:
        raw = read_json(path)
    validate_pass(raw, row, {u["id"] for u in manifest["units"]}, historical=True)
    if "coverage" in raw:
        require(isinstance(raw["coverage"], dict), f"Invalid embedded coverage: {pid}")
        check_embedded_coverage(raw, row, coordinator)
    if row["status"] == "reused" and WHOLE_PAPER_LANES.intersection(row["lanes"]):
        check_identity(raw.get("snapshot", raw), manifest)
    elif "snapshot" in raw and row["status"] != "reused":
        check_identity(raw["snapshot"], manifest)
    return raw


def check_leads(run, findings):
    leads = findings.get("prior_lead_ids", [])
    disposition_ids(findings)
    path = run / "prior-leads.md"
    if leads:
        prior = read_text(path)
        require(all(re.search(r"(?<![\w.-])" + re.escape(lead) + r"(?![\w.-])", prior)
                    for lead in leads), "Missing prior lead text")
    if findings["schema_version"] == REVIEW_VERSION:
        require(bool(leads) == (path.exists() or path.is_symlink()), "Unaccounted prior leads")
        require(findings["prior_leads_sha256"] == (file_hash(path) if leads else None),
                "Prior leads changed")


def unresolved_quotes(records, manifest, tex, context):
    return [i["id"] for i in records
            if not check_quote(i, tex, manifest["units"], manifest["source_map"], len(context["preamble"]))]


def validate_findings(run, snapshot, findings):
    manifest, tex, context = snapshot
    check_identity(findings, manifest)
    coverage = indexed(findings["coverage"], "pass_id")
    historical = findings["schema_version"] == 1
    coordinator = findings.get("method") != "deterministic assembly"
    if coordinator:
        require(historical, "Version 2 requires deterministic assembly")
        if "model_assignment" in findings:
            check_assignment(findings)
    else:
        require(nonblank(findings.get("executor")), "Missing assembly runner")
    units = {u["id"] for u in manifest["units"]}
    all_issues = []
    accounted = {lane: set() for lane in LANES}
    passes = pass_ids(run, "passes")
    if not historical:
        require(passes == pass_ids(run, "receipts"), "Unaccounted receipt or unsealed pass")
        require(findings["skipped_units"] == skipped_units(manifest), "Incorrect skipped units")
    for pid, row in coverage.items():
        if historical:
            raw = legacy_pass(run, manifest, row, coordinator)
        elif row["status"] == "not_reviewed" and pid not in passes:
            raw = {"pass_id": pid, "issues": []}
            validate_pass(raw, row, units)
            require(row.get("receipt_sha256") is None and not row["context"]
                    and row["blind"] is None and row["failure_category"] == "not_assigned",
                    f"Missing receipt for an assigned pass: {pid}")
        else:
            raw, receipt, expected = read_sealed(run, pid)
            require(set(row["unit_ids"]) <= units, f"Units outside the manuscript: {pid}")
            if row["status"] == "reused":
                require(can_reuse(receipt, raw, manifest), f"Ineligible reuse: {pid}")
                expected = reused_coverage(expected, row["reuse"]["reason"])
            else:
                require(receipt["snapshot"] == receipt_snapshot(manifest, expected),
                        f"Different snapshot for pass: {pid}")
            require(row == expected, f"Coverage disagrees with receipt: {pid}")
            if row["status"] in {"complete", "reused"} and WHOLE_PAPER_LANES.intersection(row["lanes"]):
                require(set(row["unit_ids"]) == units, f"Incomplete whole-paper scope: {pid}")
        all_issues.extend(raw["issues"])
        for lane in row["lanes"]:
            accounted[lane].update(row["unit_ids"])
    require(passes <= coverage.keys(), "Unaccounted pass file")
    substantive = {u["id"] for u in manifest["units"] if u["reviewable"]}
    require(all(substantive <= ids for ids in accounted.values()), "Missing lane/unit coverage")
    require(indexed(all_issues, "id") == indexed(findings["issues"], "id"), "Raw findings disagree")
    if historical:
        # Version 1 checked preamble attribution only. Preserve historical body
        # observations as unverified leads even where a locator has gone stale.
        for issue in all_issues:
            if issue["unit_id"] is None:
                uid = locate_finding_unit(
                    issue, tex, manifest["units"], manifest["source_map"], len(context["preamble"])
                )
                require(uid is None, f"Body finding requires its prepared unit: {issue['id']}")
    else:
        unresolved = unresolved_quotes(findings["issues"], manifest, tex, context)
        require(findings["unresolved_quotes"] == unresolved, "Incorrect unresolved quote list")
    check_leads(run, findings)


def read_progress(run):
    """Verify an inventory or inspect a stage interrupted before assembly."""
    run = run_directory(run)
    snapshot = _read_snapshot(run)
    manifest, tex, context = snapshot
    if (run / "findings.json").exists():
        findings = read_json(run / "findings.json")
        validate_findings(run, snapshot, findings)
    else:
        require(not (run / "reconciliation.json").exists(), "Missing findings inventory")
        rows, issues = [], []
        passes = pass_ids(run, "passes")
        receipts = pass_ids(run, "receipts")
        for pid in sorted(receipts):
            raw, receipt, row = read_sealed(run, pid)
            if receipt["snapshot"] != receipt_snapshot(manifest, row):
                require(can_reuse(receipt, raw, manifest), f"Stale staged pass: {pid}")
                # Reuse needs a coordinator's decision in findings.json.
                continue
            rows.append(row)
            issues.extend(raw["issues"])
        findings = {**review_identity(manifest), "coverage": rows, "issues": issues,
                    "unsealed": sorted(passes - receipts),
                    "unresolved_quotes": unresolved_quotes(issues, manifest, tex, context)}
    return manifest, findings


def report_binding(rec):
    core = {k: v for k, v in rec.items() if k != "report_sha256"}
    return f"<!-- referee-v2 reconciliation {fingerprint(core)} -->"


def check_synthesis(run, rec, draft=None):
    attempt, digest = read_attempt(run, rec, "final-referee")
    if rec.get("method") == "provider synthesis":
        require(attempt is not None, "Missing synthesis receipt")
    if attempt is not None:
        data = check_provider(attempt, rec, "final-referee")
        require(data["entries"] == rec["entries"] and data["concerns"] == rec["concerns"],
                "Synthesis differs from provider receipt")
        if draft is not None:
            # Scout adds a confirmed byline and normalizes newlines before assembly.
            def content(text):
                return [line for line in text.splitlines()
                        if line.strip() and not line.startswith("**Model ID:**")]

            author = rec["model_assignment"]["actual_model"] or "unknown"
            require(content(draft) == content(data["report"])
                    and f"**Model ID:** {author}" in draft.splitlines(),
                    "Report differs from provider receipt")
    return digest


def validate_final(run, snapshot, findings, rec, report):
    manifest, tex, context = snapshot
    check_identity(rec, manifest)
    require(rec["schema_version"] == findings["schema_version"], "Mixed review versions")
    if rec["schema_version"] == REVIEW_VERSION or "model_assignment" in rec:
        check_assignment(rec)
    require(nonblank(rec.get("executor")) and nonblank(rec.get("method")), "Missing synthesis provenance")
    validate_reconciliation(rec, findings)
    require(re.search(r"^\*\*Model ID:\*\* \S", report, re.MULTILINE), "Missing report author")
    if rec["schema_version"] == 1:
        if "findings_sha256" in rec:
            require(fingerprint(findings) == rec["findings_sha256"],
                    "Reconciliation refers to an earlier findings inventory")
        return
    unresolved = unresolved_quotes(rec["concerns"], manifest, tex, context)
    if rec.get("receipt") is None and not nonblank(rec.get("report_format")):
        headings = [line.strip()[2:].rstrip("# ") for line in report.splitlines()
                    if line.strip().startswith("# ")]
        require([h for h in headings if h in REPORT_SECTIONS] == REPORT_SECTIONS,
                "Missing or out-of-order report sections")
    require(rec["unresolved_quotes"] == unresolved, "Incorrect unresolved concern quotations")
    require(rec["findings_sha256"] == file_hash(run / "findings.json"),
            "Reconciliation refers to an earlier findings inventory")
    require(rec["receipt_sha256"] == check_synthesis(run, rec), "Synthesis receipt changed")
    require(rec["report_sha256"] == prep.digest(report) and report.endswith(report_binding(rec) + "\n"),
            "Report does not belong to this reconciliation")


def read_review(run):
    run = run_directory(run)
    snapshot = _read_snapshot(run)
    findings = read_json(run / "findings.json")
    validate_findings(run, snapshot, findings)
    rec = read_json(run / "reconciliation.json")
    report = read_text(run / "report.md")
    validate_final(run, snapshot, findings, rec, report)
    return snapshot[0], findings, rec, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--snapshot-only", action="store_true")
    modes.add_argument("--require-complete", action="store_true", help="Exit 1 on unfinished coverage or synthesis")
    parser.add_argument("--json", action="store_true", help="Show missing cells and reusable pass IDs")
    args = parser.parse_args()
    try:
        run = run_directory(args.run)
        if args.snapshot_only:
            read_snapshot(run)
            summary = {"valid": True, "stage": "snapshot"}
        else:
            final = (run / "reconciliation.json").exists()
            if final:
                manifest, findings, rec, _ = read_review(run)
            else:
                manifest, findings = read_progress(run)
            summary = coverage_summary(manifest, findings)
            summary.update(valid=True, stage="review" if final else "interrupted",
                           schema_version=findings["schema_version"],
                           coverage_complete=summary["complete"],
                           complete=final and summary["complete"],
                           unresolved_concerns=rec.get("unresolved_quotes", []) if final else [])
    except INVALID as exc:
        if args.json:
            print(json.dumps({"valid": False, "error": str(exc)}))
        else:
            print(f"Invalid review: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(summary, sort_keys=True))
    elif args.snapshot_only:
        print(f"Valid snapshot: {args.run}")
    else:
        verdict = "complete" if summary["coverage_complete"] else "incomplete"
        if summary["historical"]:
            verdict = "historical v1, coverage unverified"
        stage = "review" if final else "partial run awaiting synthesis"
        print(f"Valid {stage} at {args.run}. Coverage {verdict}. "
              f"{len(summary['missing'])} unverified cells. {len(summary['reusable'])} reusable passes.")
    return int(args.require_complete and not summary["complete"])


if __name__ == "__main__":
    raise SystemExit(main())
