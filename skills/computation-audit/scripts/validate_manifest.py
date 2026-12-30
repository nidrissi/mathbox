#!/usr/bin/env python3
"""Validate computation evidence, or explicitly check an unfilled template."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys

TIMELINE = ".mathbox-timeline"
REQUIRED_TOP = {
    "schema_version",
    "claim_id",
    "repository",
    "command",
    "environment",
    "mathematics",
    "randomness",
    "run",
    "outputs",
    "checks",
    "result",
    "residual_risks",
}
REQUIRED_MATH = {
    "assertion_tested",
    "coefficient_domain",
    "conventions",
    "inputs",
    "bounds",
    "non_claims",
}

RUN_STATUSES_V2 = {
    "completed",
    "failed",
    "timeout",
    "output-limit",
    "launch-failed",
    "inputs-changed",
    "resource-limit",
    "result-missing",
    "result-invalid",
}


def file_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def file_identity(path):
    """Compare names for the same on-disk file, independently of its bytes."""
    info = path.stat()
    return info.st_dev, info.st_ino


def in_timeline(path):
    return any(part.casefold().rstrip(". ") == TIMELINE for part in path.parts)


def computation_file(path):
    """Keep contracts and manifests separate from checkpoint history, including aliases."""
    path = Path(path).absolute()
    resolved = path.resolve()
    if in_timeline(path) or in_timeline(resolved):
        raise ValueError(f"computation files must be outside {TIMELINE}: {path}")
    return resolved


def safe_project_path(root, name, *, allow_symlinks=False):
    """Resolve a relative artifact path without allowing it to escape root."""
    if not safe_relative_name(name) or in_timeline(root / name):
        return None
    try:
        resolved_root = root.resolve()
        candidate = resolved_root
        for part in Path(name).parts:
            candidate /= part
            if not allow_symlinks and candidate.is_symlink():
                return None
        candidate = candidate.resolve()
    except (OSError, RuntimeError):
        return None
    return candidate if candidate.is_relative_to(resolved_root) and not in_timeline(candidate) else None


def safe_relative_name(name):
    if not isinstance(name, str) or not name.strip() or "\0" in name:
        return False
    path = Path(name)
    return bool(path.parts) and not path.anchor and ".." not in path.parts


def checked_manifest_path(root, name):
    """Check each supplied component before resolution, including links out of the project."""
    project = Path(root).absolute()
    path = project / name
    # A directly supplied external copy can still describe project artifacts.
    # Within the project trust the specified root, just as for artifact checks.
    current = project if path.is_relative_to(project) else Path(path.anchor)
    for part in path.relative_to(current).parts:
        current /= part
        if current.is_symlink():
            raise ValueError(f"symlinked manifest path: {path}")
    return computation_file(path)


def resolve_output_path(schema_version, root, manifest_path, name):
    """Resolve an output, with an ambiguity-safe v1 manifest-relative fallback."""
    project_candidate = safe_project_path(root, name, allow_symlinks=schema_version == 1)
    if project_candidate is None:
        return None, "escape"
    if schema_version != 1 or manifest_path is None:
        return project_candidate, "project"
    manifest_directory = Path(manifest_path).resolve().parent
    resolved_root = root.resolve()
    if not manifest_directory.is_relative_to(resolved_root):
        return project_candidate, "project"
    local_candidate = safe_project_path(manifest_directory, name, allow_symlinks=True)
    if local_candidate is None or not local_candidate.is_relative_to(resolved_root):
        return project_candidate, "project"
    if local_candidate == project_candidate:
        return project_candidate, "project"
    project_exists = project_candidate.is_file()
    local_exists = local_candidate.is_file()
    if project_exists and local_exists:
        return None, "ambiguous"
    if not project_exists and local_exists:
        return local_candidate, "manifest"
    return project_candidate, "project"


def legacy_limits(obj, root=None, manifest_path=None):
    """Return limitations inherent in a valid version 1 evidence record."""
    if isinstance(obj, dict) and obj.get("schema_version") == 1:
        limits = [
            "schema version 1 does not require hashes of execution inputs",
            "schema version 1 does not record machine-checkable resource limits or declared result files",
            "schema version 1 output paths may be project-root- or manifest-relative; ambiguous paths are rejected",
        ]
        repository = obj.get("repository")
        commit = repository.get("commit") if isinstance(repository, dict) else None
        if not isinstance(commit, str) or not commit.strip() or commit.strip().lower() == "unavailable":
            limits.append("the legacy record does not identify a repository revision")
        if root is not None and manifest_path is not None:
            for output in obj.get("outputs", []) if isinstance(obj.get("outputs"), list) else []:
                if not isinstance(output, dict) or not isinstance(output.get("path"), str):
                    continue
                _, mode = resolve_output_path(1, Path(root), Path(manifest_path), output["path"])
                if mode == "manifest":
                    limits.append("at least one output was resolved relative to the manifest directory")
                    break
        return limits
    return []


def validate_path_roles(obj, root, manifest_path):
    """Check normalized v2 paths and, when available, the files they identify."""
    errors = []

    def paths(values, label):
        if not isinstance(values, list) or not all(safe_relative_name(name) for name in values):
            errors.append(f"{label} must be an array of project-relative paths")
            return set()
        names = set()
        for value in values:
            path = Path(value)
            if path in names:
                errors.append(f"{label} paths must be unique after normalization: {path}")
            names.add(path)
        return names

    def artifacts(entries, label):
        return paths([entry.get("path") for entry in entries if isinstance(entry, dict)], label)

    outputs = artifacts(obj["outputs"], "output")
    results = artifacts([entry for entry in obj["outputs"]
                         if isinstance(entry, dict) and entry.get("kind") == "result"], "result")
    inputs = obj.get("input_artifacts")
    pinned = artifacts(inputs, "input artifact") if isinstance(inputs, list) else set()
    if "execution_artifacts" in obj and paths(obj["execution_artifacts"], "execution_artifacts") != pinned:
        errors.append("execution_artifacts must match pinned input_artifacts")

    run = obj["run"]
    declared = paths(obj.get("declared_results", []), "declared_results")
    if results - declared:
        errors.append("result outputs require matching declared_results")
    if run.get("status") == "completed" and declared - results:
        errors.append("completed run must hash every declared result")
    if "missing_results" in run or "invalid_results" in run:
        missing = paths(run.get("missing_results"), "run.missing_results")
        invalid = paths(run.get("invalid_results"), "run.invalid_results")
        if missing & invalid or (missing | invalid) != declared - results:
            errors.append("missing/invalid result records must account for each unhashed declared result once")
    if run.get("status") == "result-missing" and not run.get("missing_results"):
        errors.append("result-missing status needs at least one missing result")
    if run.get("status") == "result-invalid" and not run.get("invalid_results"):
        errors.append("result-invalid status needs at least one invalid result")

    for path in sorted(pinned & (outputs | declared)):
        errors.append(f"input artifacts cannot also be outputs or declared results: {path}")
    for path in sorted(declared & (outputs - results)):
        errors.append(f"declared results cannot also be logs or unclassified outputs: {path}")
    files = outputs | declared | pinned
    identities = {}
    if manifest_path is not None and root is not None:
        project = Path(root).resolve()
        try:
            manifest = checked_manifest_path(root, manifest_path)
        except ValueError as exc:
            return errors + [str(exc)]
        if manifest.is_file():
            identities[file_identity(manifest)] = manifest
        if manifest.is_relative_to(project):
            name = manifest.relative_to(project)
            if name in files:
                errors.append("manifest path cannot also be an artifact")
            files.add(name)
    for name in sorted(files):
        if any(parent in files for parent in name.parents):
            errors.append(f"artifact cannot be below another file: {name}")
    if root is not None:
        # A failed run can describe an invalid result without pinning it as output.
        for name in sorted(pinned | outputs):
            path = safe_project_path(Path(root), str(name))
            if path is None or not path.is_file():
                continue  # Reported by the hash checks.
            other = identities.setdefault(file_identity(path), name)
            if other != name:
                errors.append(f"artifacts refer to the same file: {other} and {name}")

    directory = obj.get("output_directory")
    if directory is not None:
        if not safe_relative_name(directory):
            errors.append("output_directory must be a nonempty project-relative directory")
        else:
            directory = Path(directory)
            for name in sorted(outputs | declared):
                if directory not in name.parents:
                    errors.append(f"output must be below output_directory: {name}")
            for name in sorted(pinned):
                if name.is_relative_to(directory):
                    errors.append(f"input artifact cannot be inside output_directory: {name}")
    return errors


def valid_model_id(value):
    """Check attribution syntax. Only the author can verify the identity."""
    if value is None:
        return True
    if not isinstance(value, str) or not value.isprintable():
        return False
    label = value
    partial = re.fullmatch(
        r"([^()\s]+(?: [^()\s]+)*) \((?:exact ID unavailable|model unspecified)\)", label
    )
    if partial:
        label = partial.group(1)
    elif not re.fullmatch(r"[^()\s]+", label):
        return False
    return label.rstrip(".,;:!").lower() != "unknown"


def validate(obj, template=False, root=None, manifest_path=None):
    errors = []

    def check(condition, message):
        if not condition:
            errors.append(message)

    if not isinstance(obj, dict):
        return ["top level must be an object"]
    missing = REQUIRED_TOP - obj.keys()
    check(not missing, "missing required top-level fields: " + ", ".join(sorted(missing)))
    schema_version = obj.get("schema_version")
    check(type(schema_version) is int and schema_version in {1, 2}, "unsupported schema_version")
    maths = obj.get("mathematics")
    if not isinstance(maths, dict):
        return errors + ["mathematics must be an object"]
    missing = REQUIRED_MATH - maths.keys()
    check(not missing, "missing mathematics fields: " + ", ".join(sorted(missing)))
    for key in ("repository", "environment", "randomness", "run"):
        check(isinstance(obj.get(key), dict), f"{key} must be an object")
    for key in ("outputs", "checks", "residual_risks"):
        check(isinstance(obj.get(key), list), f"{key} must be an array")
    if errors or template:
        return errors

    def nonempty(value):
        return isinstance(value, str) and bool(value.strip())

    for key in ("claim_id", "result"):
        check(nonempty(obj.get(key)), f"{key} must be nonempty")
    # Runner manifests and older records may omit model_id.
    check(valid_model_id(obj.get("model_id")),
          "model_id must be an exact ID, a qualified family or host, or null")
    command = obj.get("command")
    check(nonempty(command) or (isinstance(command, list) and bool(command) and all(nonempty(x) for x in command)),
          "command must be nonempty text or an argv array")
    for key in ("assertion_tested", "coefficient_domain", "conventions"):
        check(nonempty(maths.get(key)), f"mathematics.{key} must be nonempty")
    check(isinstance(maths.get("inputs"), list), "mathematics.inputs must be an array")
    check(isinstance(maths.get("bounds"), dict) and bool(maths["bounds"]), "mathematics.bounds must state the tested range")
    check(isinstance(maths.get("non_claims"), list) and bool(maths["non_claims"]) and all(nonempty(x) for x in maths["non_claims"]),
          "mathematics.non_claims must state the limits")
    check(type(obj["repository"].get("dirty")) is bool, "repository.dirty must be boolean")
    commit = obj["repository"].get("commit")
    if schema_version == 1:
        check(commit is None or isinstance(commit, str), "legacy repository.commit must be text, null, or absent")
    else:
        check(nonempty(commit), "repository.commit must be recorded (or explicitly unavailable)")
    software = obj["environment"].get("software")
    check(isinstance(software, list) and bool(software), "environment.software must record versions")
    for i, entry in enumerate(software if isinstance(software, list) else []):
        if schema_version == 1:
            # Historical v1 records allowed one nonempty, human-readable version
            # string per program. Structured records were also valid and remain so.
            valid = nonempty(entry) or (
                isinstance(entry, dict)
                and nonempty(entry.get("name"))
                and nonempty(entry.get("version"))
            )
            check(valid, f"environment.software[{i}] needs a nonempty version string or a name/version object")
        else:
            check(isinstance(entry, dict) and nonempty(entry.get("name")) and nonempty(entry.get("version")),
                  f"environment.software[{i}] needs a name and a version")
    randomness = obj["randomness"]
    check(type(randomness.get("used")) is bool, "randomness.used must be boolean")
    if randomness.get("used"):
        check(nonempty(randomness.get("generator")) and randomness.get("seed") is not None, "random runs need generator and seed")
    run = obj["run"]
    check(nonempty(run.get("started_at")), "run.started_at must be recorded")
    runtime = run.get("runtime_seconds")
    check(type(runtime) in {float, int} and math.isfinite(runtime) and runtime >= 0, "runtime must be finite and nonnegative")
    check(type(run.get("exit_status")) is int, "run.exit_status must be an integer")
    check(bool(obj["outputs"]), "outputs must include hashed artifacts")
    for i, output in enumerate(obj["outputs"]):
        if not isinstance(output, dict):
            errors.append(f"outputs[{i}] must be an object")
            continue
        path, checksum = output.get("path"), output.get("sha256")
        check(nonempty(path), f"outputs[{i}].path must be nonempty")
        if schema_version == 2:
            check(safe_relative_name(path), f"outputs[{i}].path must be project-relative")
        if schema_version == 2 and "kind" in output:
            check(output.get("kind") in ("log", "result"), f"outputs[{i}].kind must be log or result")
        valid_hash = isinstance(checksum, str) and bool(re.fullmatch(r"[0-9a-f]{64}", checksum))
        check(valid_hash, f"outputs[{i}].sha256 must be SHA-256")
        if root is not None and nonempty(path) and valid_hash:
            source, mode = resolve_output_path(schema_version, Path(root), manifest_path, path)
            if mode == "escape":
                errors.append(f"unsafe or symlinked output path: {path}")
            elif mode == "ambiguous":
                errors.append(f"ambiguous legacy output path exists relative to both project and manifest: {path}")
            elif source is None or not source.is_file():
                errors.append(f"output missing: {path}")
            elif file_hash(source) != checksum:
                errors.append(f"output changed: {path}")
    if schema_version == 2:
        errors.extend(validate_path_roles(obj, root, manifest_path))
        check(isinstance(run.get("status"), str) and run["status"] in RUN_STATUSES_V2, "invalid run.status")
        if run.get("status") == "completed":
            check(run.get("exit_status") == 0, "completed run must have zero exit status")
        if run.get("status") in ("inputs-changed", "result-missing", "result-invalid"):
            check(run.get("exit_status") == 0, f"{run.get('status')} run must have zero process exit status")
        check(isinstance(obj.get("input_artifacts"), list) and bool(obj["input_artifacts"]), "v2 needs input_artifacts")
        for artifact in obj.get("input_artifacts", []) if isinstance(obj.get("input_artifacts"), list) else []:
            if not isinstance(artifact, dict):
                errors.append("input artifact must be an object")
                continue
            path, before, after = artifact.get("path"), artifact.get("sha256"), artifact.get("sha256_after")
            check(nonempty(path), "input artifact needs a path")
            check(safe_relative_name(path), "input artifact path must be project-relative")
            valid_before = isinstance(before, str) and bool(re.fullmatch(r"[0-9a-f]{64}", before))
            valid_after = after is None or (isinstance(after, str) and bool(re.fullmatch(r"[0-9a-f]{64}", after)))
            check(valid_before and valid_after and "sha256_after" in artifact, "input artifact needs before/after hashes")
            if run.get("status") == "completed":
                check(before == after and after is not None, "completed run cannot have changed input hashes")
            if root is not None and nonempty(path):
                source = safe_project_path(Path(root), path)
                if source is None:
                    errors.append(f"unsafe or symlinked input path: {path}")
                elif not source.is_file():
                    errors.append(f"pinned input is missing: {path}")
                else:
                    check(file_hash(source) == after, f"input changed since the run: {path}")
        limits = run.get("resource_limits")
        if limits is not None:
            check(isinstance(limits, dict), "run.resource_limits must be an object")
            if isinstance(limits, dict):
                missing_limits = {"memory_bytes", "cpu_seconds", "max_cores", "max_threads"} - limits.keys()
                check(not missing_limits, "run.resource_limits is missing: " + ", ".join(sorted(missing_limits)))
            for key in ("memory_bytes", "cpu_seconds", "max_cores", "max_threads"):
                value = limits.get(key) if isinstance(limits, dict) else None
                check(value is None or (type(value) is int and value > 0),
                      f"run.resource_limits.{key} must be null or a positive integer")
    return errors


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--template", action="store_true", help="allow deliberately unfilled scaffold fields")
    parser.add_argument(
        "--root", type=Path,
        help="verify artifacts in this project (v1 may fall back to the manifest directory)",
    )
    args = parser.parse_args(argv)
    obj = None
    try:
        manifest_path = args.manifest.absolute()
        if args.root is not None and not args.template:
            manifest_path = checked_manifest_path(args.root, manifest_path)
        else:
            manifest_path = computation_file(manifest_path)
        obj = json.loads(manifest_path.read_text(encoding="utf-8"))
        errors = validate(obj, args.template, args.root, manifest_path)
    except (OSError, ValueError, TypeError) as exc:
        errors = [str(exc)]
    if errors:
        print("invalid manifest: " + "; ".join(errors), file=sys.stderr)
        return 1
    if args.template:
        print("valid template")
    elif legacy_limits(obj, args.root, args.manifest):
        print("valid legacy version 1 evidence record; "
              + "; ".join(legacy_limits(obj, args.root, args.manifest))
              + "; mathematical interpretation requires review")
    else:
        print(f"valid evidence record (run status: {obj['run']['status']}); "
              "mathematical interpretation requires review")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
