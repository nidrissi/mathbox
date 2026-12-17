"""Seal reviewer observations, assemble coverage, then bind a report to the review."""

import argparse
import json
import os
import re
import sys
from pathlib import Path
from uuid import uuid4

if __package__:
    from . import review_artifacts as reader
else:
    import review_artifacts as reader

require = reader.require


def writable_run(run):
    requested = Path(run).absolute()
    run = reader.run_directory(run)
    require(not any(p.casefold().rstrip(". ") == ".mathbox"
                    for p in (*requested.parts, *run.parts)),
            "Review output cannot be under .mathbox")
    marker = run / "reconciliation.json"
    require(not marker.exists() and not marker.is_symlink(), "Already finalized. Use a fresh run.")
    return run


def current_snapshot(run):
    snapshot = reader._read_snapshot(run)
    manifest = snapshot[0]
    require(manifest.get("preparation_version") == reader.prep.PREPARATION_VERSION
            and manifest["contract_sha256"] == reader.prep.contract_digest(),
            "The review contract changed. Prepare a fresh snapshot before assembly.")
    return snapshot


def folder(run, name):
    path = run / name
    path.mkdir(exist_ok=True)
    return reader.regular_path(path, directory=True)


def save(path, value):
    """Publish a complete file without following links or replacing old evidence."""
    if not isinstance(value, bytes):
        value = (json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n").encode()
    staged = path.with_name(f".{uuid4().hex}.tmp")
    with staged.open("xb") as file:
        try:
            file.write(value)
            file.flush()
            os.fsync(file.fileno())
        except BaseException:
            staged.unlink(missing_ok=True)
            raise
    try:
        os.link(staged, path)
    except FileExistsError:
        require(reader.regular_path(path).read_bytes() == value, f"Refusing to overwrite {path}")
    finally:
        staged.unlink(missing_ok=True)


def check_new_assignment(record, hint=""):
    """Keep Markdown fallback labels out of fresh assignments without regrading old runs."""
    reader.check_assignment(record)
    model = record["model_assignment"]["actual_model"]
    require(model is None or reader.exact_model_id(model) is not None,
            "actual_model must be an exact model ID or null" + hint)


def write_pass(run, raw, *, coverage=None, failure_category=None):
    """Save a fresh runner return or seal an existing native file byte-for-byte."""
    run = writable_run(run)
    row = reader.observation_coverage(raw, coverage, failure_category)
    # The sealed pass stays as returned. A launch-evidence row replaces a mislabelled
    # pass-reported model, and observation_coverage requires a note disclosing the change.
    check_new_assignment(row, "" if coverage is not None else
                         f". Keep the pass and correct it with --coverage: {row['pass_id']}")
    pid = row["pass_id"]
    require(isinstance(pid, str) and reader.SAFE_ID.fullmatch(pid), "Invalid pass ID")
    manifest = reader.read_json(run / "manifest.json")
    path = folder(run, "passes") / f"{pid}.json"
    if path.exists():
        require(reader.read_json(path) == raw, f"Refusing to rewrite observation: {pid}")
    else:
        save(path, raw)
    receipt = reader.pass_receipt(run, manifest, raw, row)
    sealed = folder(run, "receipts") / path.name
    save(sealed, receipt)
    return dict(row, receipt_sha256=reader.file_hash(sealed))


def reuse_pass(origin, run, pid, *, reason):
    """Keep the original observation and receipt intact. Only the decision is new."""
    run = writable_run(run)
    origin = reader.run_directory(origin)
    require(reader.nonblank(reason), "Reuse needs a justification")
    manifest = reader.read_json(run / "manifest.json")
    raw = reader.reusable_pass(origin, pid, manifest)
    require(raw is not None, f"Cannot reuse {pid}. Retain as a lead and rerun the scope.")
    if raw.get("receipt"):
        attempt = reader.regular_path(origin / raw["receipt"])
        save(folder(run, "attempts") / attempt.name, attempt.read_bytes())
    for directory in ("passes", "receipts"):
        path = reader.regular_path(origin / directory / f"{pid}.json")
        save(folder(run, directory) / path.name, path.read_bytes())
    _, _, row = reader.read_sealed(run, pid)
    return reader.reused_coverage(row, reason)


def unassigned(lane, unit_ids):
    return {
        "pass_id": f"unassigned-{lane}", "lanes": [lane], "scope": "unassigned",
        "unit_ids": unit_ids, "context": [], "blind": None, "status": "not_reviewed",
        "method": "no pass", "executor": "none", "failure_category": "not_assigned",
        "notes": ["No observation was supplied for this scope."],
        "model_assignment": dict.fromkeys(("assignment_source", "requested_model",
                                           "requested_reasoning", "actual_model",
                                           "actual_reasoning", "fallback_reason")),
    }


def build_findings(manifest, coverage, issues, *, executor="native", prior_lead_ids=()):
    """Derive the coverage matrix, including every unassigned substantive unit."""
    rows = list(coverage)
    for lane in sorted(reader.LANES):
        assigned = {uid for row in rows if lane in row["lanes"] for uid in row["unit_ids"]}
        missing = [u["id"] for u in manifest["units"] if u["reviewable"] and u["id"] not in assigned]
        if missing:
            rows.append(unassigned(lane, missing))
    return {
        **reader.review_identity(manifest), "executor": executor, "method": "deterministic assembly",
        "coverage": rows, "issues": list(issues), "skipped_units": reader.skipped_units(manifest),
        "prior_lead_ids": list(prior_lead_ids), "prior_leads_sha256": None, "unresolved_quotes": [],
    }


def assemble_findings(run, coverage, *, executor="native", prior_lead_ids=()):
    run = writable_run(run)
    snapshot = current_snapshot(run)
    manifest, tex, context = snapshot
    rows = list(coverage)
    issues = []
    for pid in reader.indexed(rows, "pass_id"):
        issues.extend(reader.read_json(run / "passes" / f"{pid}.json")["issues"])
    findings = build_findings(manifest, rows, issues, executor=executor, prior_lead_ids=prior_lead_ids)
    if findings["prior_lead_ids"]:
        findings["prior_leads_sha256"] = reader.file_hash(run / "prior-leads.md")
    findings["unresolved_quotes"] = reader.unresolved_quotes(issues, manifest, tex, context)
    reader.validate_findings(run, snapshot, findings)
    save(run / "findings.json", findings)
    return findings


def finalize(run, synthesis, report):
    """Validate synthesis and bind both directions before publishing the completion marker."""
    run = writable_run(run)
    check_new_assignment(synthesis)
    snapshot = current_snapshot(run)
    manifest, tex, context = snapshot
    findings = reader.read_json(run / "findings.json")
    reader.validate_findings(run, snapshot, findings)
    require(findings["schema_version"] == reader.REVIEW_VERSION, "Cannot finalize a historical inventory")
    if "schema_version" in synthesis:
        reader.check_identity(synthesis, manifest)
    if "findings_sha256" in synthesis:
        require(synthesis["findings_sha256"] in (reader.fingerprint(findings),
                reader.file_hash(run / "findings.json")), "Synthesis used a different inventory")
    rec = {
        **synthesis, **reader.review_identity(manifest),
        "findings_sha256": reader.file_hash(run / "findings.json"),
        "receipt_sha256": reader.check_synthesis(run, synthesis, report),
        "unresolved_quotes": reader.unresolved_quotes(synthesis["concerns"], manifest, tex, context),
    }
    summary = reader.coverage_summary(manifest, findings)
    if not summary["complete"]:
        notice = (f"**Incomplete coverage.** {len(summary['missing'])} unchecked lane/unit cells. "
                  "See findings.json for unfinished scopes.")
        report = re.sub(r"^\*\*Model ID:\*\* .+$", lambda m: m[0] + "\n\n" + notice,
                        report, count=1, flags=re.MULTILINE)
    report = report.rstrip("\r\n") + "\n\n" + reader.report_binding(rec) + "\n"
    rec["report_sha256"] = reader.prep.digest(report)
    reader.validate_final(run, snapshot, findings, rec, report)
    save(run / "report.md", report.encode())
    save(run / "reconciliation.json", rec)
    return rec


def assemble_native(run, reuse=(), prior_lead_ids=(), coverage=()):
    """Seal native passes written in place and preserve launch evidence supplied by the coordinator."""
    run = writable_run(run)
    current_snapshot(run)
    overrides = reader.indexed(list(coverage), "pass_id")
    rows = [reuse_pass(origin, run, pid, reason=reason) for origin, pid, reason in reuse]
    reused = reader.indexed(rows, "pass_id")
    for pid in sorted(reader.pass_ids(run, "passes") - reused.keys()):
        raw = reader.read_json(run / "passes" / f"{pid}.json")
        require(raw["pass_id"] == pid, f"Pass ID does not match filename: {pid}")
        rows.append(write_pass(run, raw, coverage=overrides.pop(pid, None)))
    require(not overrides, "Launch evidence without a fresh observation")
    return assemble_findings(run, rows, prior_lead_ids=prior_lead_ids)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--reuse", action="append", default=[], nargs=3,
                        metavar=("ORIGIN", "PASS_ID", "REASON"))
    parser.add_argument("--prior-lead", action="append", default=[], metavar="ID")
    parser.add_argument("--coverage", type=Path, help="Optional native launch attribution overrides")
    parser.add_argument("--finalize", action="store_true", help="Read synthesis.json and report-draft.md")
    args = parser.parse_args()
    try:
        run = writable_run(args.run)
        if args.finalize:
            require(not (args.reuse or args.prior_lead or args.coverage),
                    "Supply reuse, lead and launch evidence during initial assembly")
            finalize(run, reader.read_json(run / "synthesis.json"), reader.read_text(run / "report-draft.md"))
            manifest, findings, _, _ = reader.read_review(run)
            output = run / "report.md"
        else:
            coverage = reader.read_json(args.coverage)["coverage"] if args.coverage else []
            findings = assemble_native(run, args.reuse, args.prior_lead, coverage)
            manifest = reader.read_snapshot(run)
            output = run / "findings.json"
        summary = reader.coverage_summary(manifest, findings)
        print(f"Wrote {output}. Coverage {'complete' if summary['complete'] else 'incomplete'}. "
              f"{len(summary['missing'])} unchecked cells.")
        return 0
    except reader.INVALID as exc:
        print(f"Cannot assemble review: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
