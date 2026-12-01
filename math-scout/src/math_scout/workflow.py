"""Plan and execute provider calls against an immutable referee snapshot."""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import stat
from collections import Counter, defaultdict
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from uuid import uuid4

from markdown_it import MarkdownIt
from rich import print
from rich.markup import escape

from .providers import (
    FATAL_PROVIDER_ERRORS,
    ConfigurationError,
    GenerationRequest,
    PromptBlock,
    ProviderError,
)
from .referee_core import prepare_manuscript as prep
from .referee_core import review_artifacts as artifacts
from .reviewer import (
    RESPONSE_METADATA_FILE,
    REVIEWER_SPECS,
    PipelineResult,
    Review,
    ReviewerConfig,
    ReviewerFailure,
    ReviewerScope,
    Synthesis,
    _confirm,
    generate,
    load_prompts,
    print_costs,
)

LEGACY = {"chunks", "reviews", "state.json", "issues.jsonl", "all_issues.json", "final_report.md"}
LANE_BRIEF = (
    "Use the structured return channel. The runner supplies finding IDs, lane, reviewer and "
    "model metadata. Copy the relevant unit_id from the scope inventory, or use null for a "
    "whole-paper finding in the preamble outside all units. State actual checks, "
    "any missing dependencies and unreviewed portions. Mark self_contained only if every check "
    "and the unit's conclusions depend entirely on the supplied text and indexed context. "
    "Name the checked dependencies in checks. No external tools are available."
)
FINAL_BRIEF = (
    "Return entries, concerns and the Markdown report through the structured response channel. "
    "Recheck from the supplied full source. No external sources or specialist executions are "
    "available. Disposition every issue and supplied prior lead. "
    "Use the ordered sections in the output contract. "
    "The runner inserts the report author's Model ID from provider metadata."
)
FINAL_SECTIONS = [
    "Summary",
    "Main mathematical concerns",
    "Other mathematical concerns",
    "Exposition and organization",
    "Claim and scope assessment",
    "Questions for the authors",
    "Suggested revisions",
    "Overall assessment",
]


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


def fingerprint(value):
    return prep.digest(encoded(value))


def save(path, value):
    """Replace one complete artifact atomically; the old inode is never opened for writing."""
    if path.is_symlink():
        raise ValueError(f"Symbolic link in output: {path}")
    with NamedTemporaryFile(dir=path.parent, delete=False) as temp:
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
    root = root.parent.resolve() / root.name
    if any(part.casefold().rstrip(". ") == ".mathbox" for part in root.parts):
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
        save(staged / "scout.json", {"run_key": key})
        try:
            staged.rename(run)
        except OSError:
            if (
                not (run / "scout.json").is_file()
                or artifacts.read_json(run / "scout.json").get("run_key") != key
            ):
                raise


@dataclass
class Task:
    pid: str
    lane: str
    reviewer: ReviewerConfig
    units: list
    target: str
    scope: str
    paper: bool
    spans: list
    preamble_end: int


def clip_spans(source_map, tex, start, stop):
    """Source locators for tex[start:stop], trimmed at both ends."""
    spans = []
    for s in source_map:
        if s["expanded_end"] <= start or s["expanded_start"] >= stop:
            continue
        head = max(0, start - s["expanded_start"])
        tail = max(0, s["expanded_end"] - stop)
        span = dict(
            s, expanded_start=s["expanded_start"] + head, expanded_end=s["expanded_end"] - tail
        )
        if s["source_start"] is not None:
            span["source_start"] = s["source_start"] + head
            span["source_end"] = s["source_end"] - tail
            span["source_line"] = s["source_line"] + tex.count(
                "\n", s["expanded_start"], span["expanded_start"]
            )
        spans.append(span)
    return spans


def tasks_for(manifest, tex, prompts, preamble_end):
    units = manifest["units"]
    for reviewer in prompts.reviewers.values():
        lane = Path(REVIEWER_SPECS[reviewer.name].prompt).stem
        paper = reviewer.scope == ReviewerScope.PAPER
        scopes = [units] if paper else [[u] for u in units if u["reviewable"]]
        for scope in scopes:
            first = scope[0]
            pid = (
                lane
                if paper
                else lane + "-" + first["id"].removeprefix("sha256:").replace(":", "-")
            )
            start, stop = (
                (0, len(tex)) if paper else (first["expanded_start"], first["expanded_end"])
            )
            yield Task(
                pid,
                lane,
                reviewer,
                scope,
                tex[start:stop],
                "whole paper" if paper else first["title"],
                paper,
                # Whole-paper targets include the preamble, so they get every span.
                clip_spans(manifest["source_map"], tex, start, stop),
                preamble_end,
            )


def inventory(units):
    return [
        {k: u[k] for k in ("id", "file", "location", "title", "expanded_start", "expanded_end")}
        for u in units
    ]


def request_for(task, context, protocol, leads, limits):
    reviewer = task.reviewer
    scope = inventory(task.units)
    blocks = [
        PromptBlock("system", context, True),
        PromptBlock("system", protocol, True),
        PromptBlock("system", reviewer.prompt_text, True),
        PromptBlock("user", LANE_BRIEF),
        PromptBlock(
            "user", encoded({"units": scope, "source_map": task.spans, "prior_findings": leads})
        ),
        PromptBlock("user", task.target),
    ]
    return GenerationRequest(
        reviewer.model,
        tuple(blocks),
        reviewer.thinking,
        limits["effort"],
        limits["max_tokens"],
        Review,
        limits["cache"],
    )


def final_request(prompts, context, manifest, tex, findings, leads, limits):
    blocks = [
        PromptBlock("system", context, True),
        PromptBlock("system", prompts.review_protocol, True),
        PromptBlock("system", prompts.final_referee, True),
        PromptBlock("user", prompts.output_contract),
        PromptBlock("user", FINAL_BRIEF),
        PromptBlock(
            "user",
            encoded(
                {
                    "units": inventory(manifest["units"]),
                    "source_map": manifest["source_map"],
                    "limitations": manifest["limitations"],
                    "findings": findings,
                    "prior_leads": leads,
                }
            ),
        ),
        PromptBlock("user", tex),
    ]
    return GenerationRequest(
        prompts.final_model,
        tuple(blocks),
        True,
        limits["effort"],
        limits["max_tokens"],
        Synthesis,
        limits["cache"],
    )


def request_key(request):
    return fingerprint(
        [
            request.model.qualified,
            request.effort,
            request.reasoning,
            request.output_limit,
            request.output_schema.model_json_schema(),
            [asdict(b) for b in request.blocks],
        ]
    )


def assignment(request, actual=None, response=None):
    metadata = (response.response_metadata or {}) if response else {}
    reasoning = metadata.get("reasoning") or {}
    return {
        "assignment_source": "Math Scout resolved CLI settings",
        "requested_model": request.model.qualified,
        "requested_reasoning": request.effort if request.reasoning else "disabled",
        "actual_model": metadata.get("model"),
        "actual_reasoning": reasoning.get("effort") if isinstance(reasoning, dict) else None,
        "fallback_reason": f"Truncation retry at {actual.effort}"
        if actual and actual.effort != request.effort
        else None,
    }


def make_coverage(task, request, leads, model, status, notes):
    return {
        "pass_id": task.pid,
        "lanes": [task.lane],
        "scope": task.scope,
        "unit_ids": [u["id"] for u in task.units],
        "context": ["context.json", "full-source.tex" if task.paper else task.units[0]["file"]],
        "executor": request.model.provider,
        "method": "provider review",
        "blind": not leads,
        "status": status,
        "model_assignment": model,
        "notes": [*notes, *["Visible finding " + i["id"] for i in leads]],
        "request_sha256": request_key(request),
    }


def collect(issues, task):
    """Assign stable IDs; return kept issues and notes on repaired or withheld ones.

    A single-unit scope fixes a mis-copied unit_id. Whole-paper scopes accept null
    for preamble findings outside all units. An issue that still fails validation
    is withheld (its receipt keeps it) instead of discarding the pass.
    """
    kept, repaired, withheld = [], [], []
    unit_ids = [u["id"] for u in task.units]
    for i, issue in enumerate(issues, 1):
        issue = dict(issue, id=f"{task.pid}-F{i:03d}", lane=task.lane, reviewer=task.pid)
        uid = issue.get("unit_id")
        if not task.paper and len(unit_ids) == 1 and uid != unit_ids[0]:
            issue["unit_id"] = unit_ids[0]
            repaired.append(f"Set unit_id of {issue['id']} from the single-unit scope.")
        try:
            if task.paper and (
                uid is None or isinstance(uid, str) and uid.strip().lower() in ("", "preamble")
            ):
                located = artifacts.locate_finding_unit(
                    issue, task.target, task.units, task.spans, task.preamble_end
                )
                if uid != located:
                    issue["unit_id"] = located
                    repaired.append(f"Set unit_id of {issue['id']} from its source evidence.")
            artifacts.validate_issue(issue, task.pid, [task.lane], unit_ids)
        except (ValueError, KeyError, TypeError) as exc:
            withheld.append(f"Withheld invalid returned issue {issue['id']}: {exc}")
            continue
        kept.append(issue)
    return kept, repaired, withheld


def prior_pass(candidate, task, key, current, manifest, request):
    path = candidate / "passes" / (task.pid + ".json")
    if not path.exists():
        return None
    raw = artifacts.read_json(path)
    if raw.get("reuse_key") != key:
        return None
    if task.paper and raw.get("snapshot") != artifacts.identities(manifest):
        return None
    if raw["coverage"]["status"] not in {"complete", "reused"}:
        return None
    receipt_path = raw.get("receipt", "")
    if not isinstance(receipt_path, str) or not re.fullmatch(
        rf"attempts/{re.escape(task.pid)}-[a-f0-9]{{32}}\.json", receipt_path
    ):
        raise ValueError(f"Invalid receipt for {task.pid}")
    if not (candidate / receipt_path).exists():
        return None
    receipt = artifacts.read_json(candidate / receipt_path)
    if fingerprint(receipt) != raw.get("receipt_sha256") or receipt["pass_id"] != task.pid:
        raise ValueError(f"Stored provider return disagrees with {task.pid}")
    parsed = receipt["parsed"]
    if not (receipt["completed"] and parsed and parsed["status"] == "complete"):
        return None
    if (not parsed["self_contained"] or not parsed["checks"] or parsed["limitations"]) and manifest[
        "source_files_sha256"
    ] != raw["snapshot"]["source_files_sha256"]:
        return None
    if parsed["checks"] != raw.get("checks") or raw["issues"] != collect(parsed["issues"], task)[0]:
        raise ValueError(f"Stored pass differs from the provider return: {path}")
    old = raw["coverage"]
    returned = receipt["response_metadata"] or {}
    if (
        raw["model_assignment"]["actual_model"] != returned.get("model")
        or raw["model_assignment"] != old["model_assignment"]
    ):
        raise ValueError(f"Stored model attribution disagrees with {task.pid}")
    if old["request_sha256"] != request_key(request):
        return None
    artifacts.validate_pass(raw, old, {u["id"] for u in task.units})
    if (
        old["pass_id"] != task.pid
        or old["lanes"] != [task.lane]
        or old["unit_ids"] != [u["id"] for u in task.units]
    ):
        raise ValueError(f"Stored pass has incorrect scope: {path}")
    if not current:
        raw["coverage"] = dict(
            old,
            status="reused",
            notes=[*old["notes"], f"Reused from {candidate.name}/passes/{path.name}"],
        )
    return raw


def read_candidates(base):
    if not base.exists() or not any(base.iterdir()):
        return []
    if not (base / "manifest.json").is_file():
        raise ValueError(
            f"Output contains unrelated or incomplete files: {base}. Choose a fresh --output."
        )
    revisions = base / "revisions"
    paths = [base]
    if revisions.exists():
        paths += sorted(
            (p for p in revisions.iterdir() if (p / "scout.json").is_file()),
            key=lambda p: p.stat().st_mtime_ns,
            reverse=True,
        )
    return paths


@dataclass
class PlannedPass:
    task: Task
    raw: dict | None
    origin: Path | None
    # Whole-paper passes deferred behind pending local passes are rechecked in execute.
    deferred: list | None = None


def plan(tasks, candidates, target, manifest, context, protocol, limits, common):
    result = []
    known = []
    local_pending = False
    for task in tasks:
        raw, origin = None, None
        request = request_for(task, context, protocol, known if task.paper else [], limits)
        key = reuse_key(request, common, task, manifest)
        deferred = None
        if task.paper and local_pending:
            deferred = list(candidates)
        else:
            raw, origin = reuse(candidates, task, key, target, manifest, request)
        result.append(PlannedPass(task, raw, origin, deferred))
        if not task.paper:
            if raw:
                known.extend(raw["issues"])
            else:
                local_pending = True
    return result


def reuse(candidates, task, key, target, manifest, request):
    for candidate, ambiguous in candidates.items():
        if candidate != target and not task.paper and task.units[0]["identity_sha256"] in ambiguous:
            continue
        try:
            raw = prior_pass(candidate, task, key, candidate == target, manifest, request)
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            # Keep the original in history and retry an unreadable pass.
            print(f"Cannot reuse {escape(task.pid)}: {escape(str(exc))}")
            continue
        if raw:
            return raw, candidate
    return None, None


def reuse_key(request, common, task, manifest):
    return fingerprint(
        [request_key(request), common, manifest["source_files_sha256"] if task.paper else None]
    )


def read_prior_leads(path):
    if path is None:
        return {}
    if not str(path).strip():
        raise ValueError("--prior-leads must not be empty.")
    resolved = Path(path).resolve()
    if any(part.casefold().rstrip(". ") == ".mathbox" for part in resolved.parts):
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


def format_report(report, actual_model):
    lines = report.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    tokens = MarkdownIt("commonmark").parse(report)
    headings = []
    author_lines = set()
    for index, token in enumerate(tokens):
        if token.level != 0 or token.map is None:
            continue
        if token.type == "heading_open" and token.tag == "h1":
            headings.append((tokens[index + 1].content, token.map[1]))
        elif token.type == "paragraph_open":
            start, end = token.map
            author_lines.update(
                i for i in range(start, end) if lines[i].startswith("**Model ID:**")
            )
    if [title for title, _ in headings] != FINAL_SECTIONS:
        raise ValueError("Final report does not contain the ordered report sections")
    output = []
    for i, line in enumerate(lines):
        if i not in author_lines:
            output.append(line)
        if i + 1 == headings[0][1]:
            output.extend(["", "**Model ID:** " + (actual_model or "unknown")])
    return "\n".join(output).removesuffix("\n") + "\n"


def run(
    providers,
    tex_path,
    output_dir,
    prompts,
    max_tokens,
    effort,
    split,
    assume_yes,
    dry,
    prior_leads,
):
    base = safe_tree(legacy_guard(tex_path, output_dir))
    manifest, tex, context = prep.prepare(Path(tex_path), split_level=split)
    prompts = prompts or load_prompts()
    if not any(
        u["reviewable"] and tex[u["expanded_start"] : u["expanded_end"]].strip()
        for u in manifest["units"]
    ):
        raise ValueError("No reviewable manuscript units")
    leads = read_prior_leads(prior_leads)
    limits = {
        "max_tokens": max_tokens,
        "effort": effort,
        "cache": "math-scout:" + manifest["source_sha256"][:32],
    }
    tasks = list(tasks_for(manifest, tex, prompts, len(json.loads(context)["preamble"])))
    contracts = manifest["contract_files"]
    # Every local request contains the actual unit, source locators and context.
    common = [
        manifest["main"],
        {
            name: value
            for name, value in contracts.items()
            if not name.startswith("references/reviewers/")
            and name != "references/final-referee.md"
        },
    ]
    settings = [
        limits,
        [
            (t.pid, t.reviewer.model.qualified, t.reviewer.thinking, t.reviewer.prompt_text)
            for t in tasks
        ],
        prompts.review_protocol,
        prompts.final_referee,
        prompts.output_contract,
        prompts.final_model.qualified,
        LANE_BRIEF,
        FINAL_BRIEF,
        FINAL_SECTIONS,
        Review.model_json_schema(),
        Synthesis.model_json_schema(),
    ]
    key = fingerprint([artifacts.identities(manifest), manifest["main"], split, settings, leads])
    candidates = read_candidates(base)
    target = base
    if candidates and (
        not (base / "scout.json").exists()
        or artifacts.read_json(base / "scout.json")["run_key"] != key
    ):
        target = base / "revisions" / key
    existing = target in candidates
    if existing and artifacts.read_json(target / "scout.json")["run_key"] != key:
        raise ValueError("Revision directory identity mismatch")
    previous = [p for p in candidates if p != target]
    candidates = ([target] if existing else []) + previous
    current_counts = Counter(u["identity_sha256"] for u in manifest["units"])
    ambiguous = {}
    for path in candidates:
        m = artifacts.read_snapshot(path)
        if (path / "scout.json").exists():
            for name in ("passes", "attempts"):
                artifacts.regular_path(path / name, directory=True)
            for name in (
                RESPONSE_METADATA_FILE,
                ".scout.lock",
                "findings.json",
                "reconciliation.json",
                "prior-leads.md",
                "report.md",
            ):
                if (path / name).exists():
                    artifacts.regular_path(path / name)
        counts = Counter(u["identity_sha256"] for u in m["units"]) | current_counts
        ambiguous[path] = {identity for identity, count in counts.items() if count > 1}
        if path == target and any(m[k] != manifest[k] for k in manifest if k != "comparison"):
            raise ValueError("Saved snapshot disagrees with input")
    if previous and not existing:
        latest = max(previous, key=lambda p: (p / "manifest.json").stat().st_mtime_ns)
        manifest["comparison"] = prep.compare_previous(manifest, latest / "manifest.json")
    result = PipelineResult(output_dir=target)
    planned = plan(
        tasks, ambiguous, target, manifest, context, prompts.review_protocol, limits, common
    )
    pending = sum(p.raw is None for p in planned)
    print(f"Review directory: {escape(str(target))}")
    print(
        f"{pending} pending reviewer calls, {len(tasks) - pending} reusable passes, one synthesis."
    )
    if dry:
        return execute(
            providers,
            target,
            manifest,
            tex,
            context,
            planned,
            prompts,
            limits,
            common,
            result,
            leads,
            dry=True,
        )
    if not _confirm(assume_yes):
        result.aborted = True
        return result
    if not existing:
        install_snapshot(target, (manifest, tex, context), key)
    with exclusive(target):
        # Another process may have finished during confirmation.
        if any((target / "passes").iterdir()):
            planned = plan(
                tasks,
                {target: set(), **ambiguous},
                target,
                manifest,
                context,
                prompts.review_protocol,
                limits,
                common,
            )
        return execute(
            providers,
            target,
            manifest,
            tex,
            context,
            planned,
            prompts,
            limits,
            common,
            result,
            leads,
            dry=False,
        )


def execute(
    providers, target, manifest, tex, context, planned, prompts, limits, common, result, leads, dry
):
    counts = defaultdict(list)
    findings = {
        **artifacts.identities(manifest),
        "executor": "math-scout",
        "method": "deterministic assembly",
        "coverage": [],
        "issues": [],
        "prior_lead_ids": list(leads),
        "skipped_units": [
            {"unit_id": u["id"], "reason": u["skip_reason"]}
            for u in manifest["units"]
            if not u["reviewable"]
        ],
    }
    section_issues = []
    metadata = target / RESPONSE_METADATA_FILE

    def count(request):
        counts[request.model].append(providers.for_model(request.model).count_tokens(request))

    def call(request, pid):
        def record(actual, response):
            path = target / "attempts" / f"{pid}-{uuid4().hex}.json"
            save(
                path,
                {
                    "pass_id": pid,
                    "request_sha256": request_key(actual),
                    "effort": actual.effort,
                    "model": actual.model.qualified,
                    "reasoning": actual.reasoning,
                    "output_limit": actual.output_limit,
                    "input_blocks": [
                        {"role": b.role, "sha256": prep.digest(b.text)} for b in actual.blocks
                    ],
                    "response_metadata": response.response_metadata,
                    "text": response.text,
                    "parsed": response.parsed.model_dump(mode="json") if response.parsed else None,
                    "completed": response.completed,
                    "truncated": response.truncated,
                },
            )
            return path.relative_to(target).as_posix()

        return generate(providers.for_model(request.model), request, pid, metadata, record)

    if not dry:
        # Move the completion marker first. A crash leaves old reports in history and
        # completed pass files in place to resume. Keep their exact prior coverage.
        names = ("reconciliation.json", "report.md", "findings.json")
        if any((target / name).exists() for name in names) or any((target / "passes").iterdir()):
            history = target / "history" / uuid4().hex
            history.mkdir(parents=True)
            for name in names:
                if (target / name).exists():
                    (target / name).rename(history / name)
            shutil.copytree(target / "passes", history / "passes")

    if leads and not dry:
        save(
            target / "prior-leads.md",
            "# L001\n\n**Model ID:** unknown\n\n**Extracted by:** math-scout (verbatim)\n\n"
            + leads["L001"],
        )

    for item in planned:
        task, raw, origin = item.task, item.raw, item.origin
        visible = section_issues if task.paper else []
        req = request_for(task, context, prompts.review_protocol, visible, limits)
        key = reuse_key(req, common, task, manifest)
        if raw is None and item.deferred and not dry:
            # Section findings are now known; an unchanged whole-paper request is reusable.
            raw, origin = reuse({c: set() for c in item.deferred}, task, key, target, manifest, req)
        if raw and not dry and origin != target:
            save(target / raw["receipt"], artifacts.read_json(origin / raw["receipt"]))
        if raw is None:
            if dry:
                count(req)
                continue
            model = assignment(req)
            issues, checks, notes, receipt = [], [], [], None
            status = "not_reviewed"
            if result.fatal_error is None:
                try:
                    response, actual, receipt = call(req, task.pid)
                    model = assignment(req, actual, response)
                    parsed = response.parsed
                    notes = list(parsed.limitations)
                    checks = parsed.checks
                    status = parsed.status
                    if status == "partial" and not notes:
                        notes.append("Provider marked the pass partial without naming the gap.")
                    issues, repaired, withheld = collect(
                        parsed.model_dump(mode="json")["issues"], task
                    )
                    notes += repaired + withheld
                    if withheld:
                        status = "partial"
                    trial = make_coverage(task, req, visible, model, status, notes)
                    artifacts.validate_pass(
                        {
                            "pass_id": task.pid,
                            "issues": issues,
                            "checks": checks,
                            "model_assignment": model,
                        },
                        trial,
                        set(trial["unit_ids"]),
                    )
                    if status == "partial":
                        result.failures.append(
                            ReviewerFailure(task.scope, task.lane, "partial coverage")
                        )
                except (ProviderError, ValueError, TypeError, KeyError) as exc:
                    issues, checks, notes, status = [], [], [str(exc)], "not_reviewed"
                    result.failures.append(ReviewerFailure(task.scope, task.lane, str(exc)))
                    if isinstance(exc, FATAL_PROVIDER_ERRORS):
                        result.fatal_error = str(exc)
            else:
                notes = ["Stopped after fatal provider error"]
            if model["actual_model"] is None or model["actual_reasoning"] is None:
                notes.append("Provider did not confirm all actual execution settings.")
            coverage = make_coverage(task, req, visible, model, status, notes)
            if status == "not_reviewed":
                coverage["context"] = []
                coverage["blind"] = None
                coverage["notes"] = [*notes, "No reviewed evidence confirmed for this scope."]
            raw = {
                "pass_id": task.pid,
                "model_assignment": model,
                "checks": checks,
                "issues": issues,
                "coverage": coverage,
                "reuse_key": key,
                "receipt": receipt,
                "receipt_sha256": fingerprint(artifacts.read_json(target / receipt))
                if receipt
                else None,
                "snapshot": artifacts.identities(manifest),
            }
        if not dry and origin != target:
            save(target / "passes" / (task.pid + ".json"), raw)
        findings["coverage"].append(raw["coverage"])
        findings["issues"].extend(raw["issues"])
        if not task.paper:
            section_issues.extend(raw["issues"])
    req = final_request(prompts, context, manifest, tex, findings, leads, limits)
    if dry:
        count(req)
        print(
            f"{sum(map(len, counts.values())) - 1} pending reviewer calls and one synthesis. "
            "Counts exclude findings from pending calls. A whole-paper pass counted here "
            "is reused instead if the section findings it receives turn out unchanged."
        )
        print_costs(counts, limits["max_tokens"], prompts)
        return result
    save(target / "findings.json", findings)
    result.issues = findings["issues"]
    if result.fatal_error:
        print(escape(result.fatal_error))
        return result
    try:
        response, actual, receipt = call(req, "final-referee")
        model = assignment(req, actual, response)
        data = response.parsed.model_dump(mode="json")
        formatted = format_report(data.pop("report"), model["actual_model"])
        rec = {
            **artifacts.identities(manifest),
            **data,
            "executor": req.model.provider,
            "method": "provider synthesis",
            "model_assignment": model,
            "receipt": receipt,
            "findings_sha256": fingerprint(findings),
        }
        artifacts.validate_reconciliation(rec, findings)
        save(target / "report.md", formatted)
        save(target / "reconciliation.json", rec)
        artifacts.read_review(target)
        result.report_path = target / "report.md"
        print(f"Report: {escape(str(result.report_path))}")
    except (ProviderError, ValueError, KeyError, TypeError) as exc:
        result.failures.append(ReviewerFailure("whole paper", "final-referee", str(exc)))
        print(f"Final synthesis failed: {escape(str(exc))}")
        if isinstance(exc, FATAL_PROVIDER_ERRORS):
            result.fatal_error = str(exc)
    return result


@contextmanager
def configuration_errors():
    try:
        yield
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        IndexError,
        AttributeError,
        ProviderError,
    ) as exc:
        raise ConfigurationError(str(exc)) from exc
