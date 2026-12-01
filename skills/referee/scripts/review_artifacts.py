"""Read and validate a prepared referee run with the Python standard library."""

import argparse
from collections import Counter
import hashlib
from itertools import islice
import json
import re
import stat
import sys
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


def valid_confidence(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value <= 1


def require(condition, message):
    if not condition:
        raise ValueError(message)


def regular_path(path, directory=False):
    """Check existing path components before opening manuscript-supplied artifacts."""
    path = Path(path).absolute()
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


def identities(manifest):
    return {
        "schema_version": 1,
        "manuscript_sha256": manifest["source_sha256"],
        "source_files_sha256": manifest["source_files_sha256"],
        "contract_sha256": manifest["contract_sha256"],
    }


def check_identity(record, manifest):
    require(
        all(record.get(k) == v for k, v in identities(manifest).items()),
        "Artifact belongs to a different snapshot or review contract",
    )


def run_directory(run):
    # Preparation permits caller-selected parent aliases (e.g. macOS /var).
    # Resolve that parent once. The run itself and every managed child must be real.
    run = Path(run).absolute()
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


def valid_check(check):
    if isinstance(check, str):
        return bool(check.strip())
    return isinstance(check, dict) and all(
        isinstance(check.get(key), str) and check[key].strip() for key in ("location", "analysis")
    )


def validate_pass(raw, coverage, units):
    status = coverage["status"]
    # Reused historical artifacts need not be rewritten; absent fields stay unknown.
    reused = status == "reused"
    if not reused or "model_assignment" in coverage:
        check_assignment(coverage)
    if "model_assignment" in raw or status not in {"not_reviewed", "reused"}:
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
    context = coverage.get("context", []) if reused else coverage["context"]
    notes = coverage.get("notes", []) if reused else coverage["notes"]
    blind = coverage.get("blind") if reused else coverage["blind"]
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


def source_line_ranges(tex, spans, path, line):
    """Find every expansion of an original source line, including repeated inputs."""
    for span in spans:
        if span["path"] != path or span["source_line"] > line:
            continue
        start, stop = span["expanded_start"], span["expanded_end"]
        breaks = NEWLINE.finditer(tex, start, stop)
        skip = line - span["source_line"]
        if skip:
            previous = next(islice(breaks, skip - 1, skip), None)
            if previous is None:
                continue
            start = previous.end()
        if start < stop:
            following = next(breaks, None)
            yield start, following.end() if following else stop


def locate_finding_unit(issue, tex, units, spans, preamble_end):
    """Resolve missing attribution from the original source. None denotes the preamble."""
    paths = sorted({s["path"] for s in spans if s["path"]}, key=len, reverse=True)
    pattern = "|".join(re.escape(path) for path in paths)
    locator = re.search(r"(?<![\w./-])(" + pattern + r"):(\d+)\b", issue["location"])
    quote = issue["quote"]
    has_quote = bool(quote.strip())
    require(has_quote or locator, f"Missing quote or source line for {issue['id']}")
    lines = list(source_line_ranges(tex, spans, locator[1], int(locator[2]))) if locator else []

    regions = [(None, 0, preamble_end)]
    regions.extend((u["id"], u["expanded_start"], u["expanded_end"]) for u in units)
    matches = [
        uid for uid, start, stop in regions
        if start < stop and (not has_quote or tex.find(quote, start, stop) >= 0)
        and (locator is None or any(left < stop and start < right for left, right in lines))
    ]
    require(len(matches) == 1, f"Cannot locate {issue['id']} in one unit or the preamble")
    return matches[0]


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


def validate_reconciliation(rec, findings):
    leads = findings.get("prior_lead_ids", [])
    require(
        isinstance(leads, list) and all(isinstance(k, str) and SAFE_ID.fullmatch(k) for k in leads),
        "Invalid prior lead IDs",
    )
    expected = set(indexed(findings["issues"], "id"))
    require(
        len(set(leads)) == len(leads) and not expected.intersection(leads), "Duplicate prior lead"
    )
    entries = indexed(rec["entries"], "finding_id")
    require(
        set(entries) == expected.union(leads), "Every finding and prior lead needs one disposition"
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
        if coordinator and not reused and original.get("model_assignment") != row["model_assignment"]:
            # Only actual settings can differ between pass and launch evidence.
            check_assignment(original)
            require(any(n.strip() and n not in original_notes for n in notes), message)
            expected["model_assignment"] = dict(original["model_assignment"])
            for field in ("actual_model", "actual_reasoning"):
                expected["model_assignment"][field] = row["model_assignment"][field]
    require(expected == row, message)


def read_review(run):
    run = run_directory(run)
    manifest, tex, context = _read_snapshot(run)
    findings = read_json(run / "findings.json")
    check_identity(findings, manifest)
    coverage = indexed(findings["coverage"], "pass_id")
    coordinator = findings.get("method") != "deterministic assembly"
    if coordinator:
        check_assignment(findings)
    else:
        require(findings.get("executor"), "Missing assembly runner")
    units = {u["id"] for u in manifest["units"]}
    all_issues = []
    accounted = {lane: set() for lane in LANES}
    pass_dir = regular_path(run / "passes", directory=True)
    for pid, row in coverage.items():
        path = pass_dir / (pid + ".json")
        if row["status"] == "not_reviewed" and not path.exists():
            raw = {"pass_id": pid, "issues": []}
        else:
            raw = read_json(path)
        validate_pass(raw, row, units)
        if isinstance(raw.get("coverage"), dict):
            check_embedded_coverage(raw, row, coordinator)
        if row["status"] == "reused" and WHOLE_PAPER_LANES.intersection(row["lanes"]):
            check_identity(raw.get("snapshot", raw), manifest)
        elif "snapshot" in raw and row["status"] != "reused":
            check_identity(raw["snapshot"], manifest)
        for issue in raw["issues"]:
            if issue["unit_id"] is None:
                uid = locate_finding_unit(
                    issue, tex, manifest["units"], manifest["source_map"], len(context["preamble"])
                )
                require(uid is None, f"Body finding requires its prepared unit: {issue['id']}")
        all_issues.extend(raw["issues"])
        for lane in row["lanes"]:
            accounted[lane].update(row["unit_ids"])
    require({p.stem for p in pass_dir.glob("*.json")} <= coverage.keys(), "Unaccounted pass file")
    substantive = {u["id"] for u in manifest["units"] if u["reviewable"]}
    require(all(substantive <= ids for ids in accounted.values()), "Missing lane/unit coverage")
    require(indexed(all_issues, "id") == indexed(findings["issues"], "id"), "Raw findings disagree")
    if findings.get("prior_lead_ids"):
        prior = read_text(run / "prior-leads.md")
        require(
            all(
                re.search(r"(?<![\w.-])" + re.escape(lead) + r"(?![\w.-])", prior)
                for lead in findings["prior_lead_ids"]
            ),
            "Missing prior lead text",
        )
    rec = read_json(run / "reconciliation.json")
    check_identity(rec, manifest)
    check_assignment(rec)
    require(rec.get("executor") and rec.get("method"), "Missing synthesis provenance")
    if "findings_sha256" in rec:
        require(
            prep.digest(json.dumps(findings, ensure_ascii=False, sort_keys=True))
            == rec["findings_sha256"],
            "Reconciliation refers to an earlier findings inventory",
        )
    validate_reconciliation(rec, findings)
    report = read_text(run / "report.md")
    require(re.search(r"^\*\*Model ID:\*\* \S", report, re.M), "Missing report author")
    return manifest, findings, rec, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--snapshot-only", action="store_true")
    args = parser.parse_args()
    try:
        (read_snapshot if args.snapshot_only else read_review)(args.run)
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as exc:
        print(f"Invalid review: {exc}", file=sys.stderr)
        return 2
    print(f"Validated {args.run}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
