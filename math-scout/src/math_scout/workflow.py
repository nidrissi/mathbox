"""One offline review plan shared by inspection, remote estimates and generation."""

from __future__ import annotations

import json
import re
from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from pathlib import Path
from uuid import uuid4

from . import runs
from .payloads import (
    FINAL_SECTIONS,
    Task,
    assignment,
    collect,
    final_request,
    format_report,
    input_blocks,
    make_coverage,
    request_for,
    request_key,
    tasks_for,
)
from .providers import (
    FATAL_PROVIDER_ERRORS,
    ConfigurationError,
    GenerationResult,
    ProviderError,
    provider_type,
)
from .referee_core import assemble_review as assembler
from .referee_core import prepare_manuscript as prep
from .referee_core import review_artifacts as artifacts
from .referee_core.review_artifacts import fingerprint
from .reviewer import (
    RESPONSE_METADATA_FILE,
    LoadedPrompts,
    PipelineResult,
    ReviewerFailure,
    _confirm,
    generate,
    load_prompts,
    print_costs,
    print_usage,
)
from .runs import encoded, legacy_guard, save

EVIDENCE_ERRORS = (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError)
REUSE_REASON = "Matching request, scope, dependencies and verified provider return."


@dataclass
class PlannedPass:
    task: Task
    scope_key: str
    reason: str = "No matching stored pass."
    raw: dict | None = None
    origin: Path | None = None
    conditional: list[Path] = field(default_factory=list)

    @property
    def decision(self):
        if self.raw is not None:
            return "reused"
        return "conditional" if self.conditional else "definite"


@dataclass
class Plan:
    base: Path
    target: Path
    key: str
    snapshot: tuple
    context: str
    leads: dict
    prior_path: Path | None
    prompts: LoadedPrompts
    limits: dict
    passes: list[PlannedPass]
    synthesis_reason: str
    publication: tuple[Path, str] | None = None
    completed: PipelineResult | None = None
    warnings: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)

    @property
    def manifest(self):
        return self.snapshot[0]

    def request(self, item, section_issues):
        return request_for(
            item.task,
            self.context,
            self.prompts.review_protocol,
            section_issues if item.task.paper else [],
            self.limits,
        )

    def synthesis(self, findings):
        return final_request(
            self.prompts,
            self.context,
            self.manifest,
            self.snapshot[1],
            findings,
            self.leads,
            self.limits,
        )

    def models(self, *, include_conditional):
        if self.completed:
            return []
        required = {self.prompts.final_model}
        for item in self.passes:
            if item.decision == "definite" or (include_conditional and item.conditional):
                required.add(item.task.reviewer.model)
        return sorted(required)

    def describe(self):
        """Stable, JSON-safe explanation. No source, prompt or provider response text."""
        calls = []
        sources = [s["path"] for s in self.manifest["sources"]]
        local_pending = False
        for item in self.passes:
            task = item.task
            evidence = ["manuscript context", "source map"]
            evidence += ["full source", "section findings"] if task.paper else ["unit source"]
            calls.append(
                {
                    "pass_id": task.pid,
                    "lane": task.lane,
                    "scope": task.scope,
                    "location": None if task.paper else task.units[0]["location"],
                    "direct_source_paths": sorted({s["path"] for s in task.spans if s["path"]}),
                    "model": task.reviewer.model.qualified,
                    "decision": item.decision,
                    "reason": item.reason,
                    "origin": str(item.origin) if item.origin else None,
                    "evidence": evidence,
                    "projection": item.raw is None and task.paper and local_pending,
                }
            )
            if not task.paper and not item.raw:
                local_pending = True
        final_evidence = [
            "manuscript context",
            "source map",
            "full source",
            "findings",
            "coverage",
            "model assignments and digests",
        ]
        if self.leads:
            final_evidence.append("prior leads")
        calls.append(
            {
                "pass_id": "final-referee",
                "lane": "final-referee",
                "scope": "whole paper",
                "location": None,
                "direct_source_paths": sources,
                "model": self.prompts.final_model.qualified,
                "decision": "reused" if self.completed else "definite",
                "reason": self.synthesis_reason,
                "origin": str(self.target) if self.completed else None,
                "evidence": final_evidence,
                "projection": any(p.raw is None for p in self.passes),
            }
        )
        recipients = {}
        for call in calls:
            if call["decision"] == "reused":
                continue
            recipient = recipients.setdefault(
                call["model"], {"definite": 0, "conditional": 0, "evidence": []}
            )
            recipient[call["decision"]] += 1
            recipient["evidence"] = sorted(set(recipient["evidence"]) | set(call["evidence"]))
        counts = Counter(c["decision"] for c in calls)
        return {
            "schema_version": 1,
            "run_key": self.key,
            "run": str(self.target),
            "report": str(self.completed.report_path) if self.completed else None,
            "sources": sources,
            "context": ["preamble", "title", "abstracts", "statement index"],
            "context_may_include_all_sources": True,
            "prior_leads": str(self.prior_path) if self.prior_path else None,
            "skipped_units": [
                {"unit_id": u["id"], "title": u["title"], "reason": u["skip_reason"]}
                for u in self.manifest["units"]
                if not u["reviewable"]
            ],
            "removed_passes": self.removed,
            "summary": {k: counts[k] for k in ("definite", "conditional", "reused")},
            "recipients": recipients,
            "calls": calls,
            "warnings": self.warnings,
        }


def verify_return(origin, pid, raw, request):
    """Match the receipt to the exact rendered request, including truncation fallback."""
    path = raw["receipt"]
    if not isinstance(path, str) or not re.fullmatch(
        rf"attempts/{re.escape(pid)}-[a-f0-9]{{32}}\.json", path
    ):
        raise ValueError(f"Invalid receipt for {pid}")
    receipt = artifacts.read_json(origin / path)
    actual = replace(request, effort=receipt["effort"])
    if actual.effort != request.effort and (
        actual.effort != provider_type(request.model.provider).retry_effort(request)
    ):
        raise ValueError(f"Invalid retry for {pid}")
    if (
        receipt["pass_id"] != pid
        or not receipt["completed"]
        or receipt["truncated"]
        or receipt["model"] != request.model.qualified
        or receipt["reasoning"] != request.reasoning
        or receipt["output_limit"] != request.output_limit
        or receipt["input_blocks"] != input_blocks(actual)
        or receipt["request_sha256"] != request_key(actual)
    ):
        raise ValueError(f"Stored request disagrees with {pid}")
    result = GenerationResult(response_metadata=receipt["response_metadata"])
    if raw["model_assignment"] != assignment(request, actual, result):
        raise ValueError(f"Stored attribution disagrees with {pid}")
    return request.output_schema.model_validate(receipt["parsed"])


def matching_pass(origin, item, manifest, request):
    """A shared receipt establishes scope. Scout also requires the same API request."""
    task = item.task
    raw = artifacts.reusable_pass(origin, task.pid, manifest)
    if not raw:
        receipt = origin / "receipts" / (task.pid + ".json")
        if not receipt.exists():
            if (origin / "passes" / (task.pid + ".json")).exists():
                return None, "No sealed receipt for this observation."
            return None, "No stored observation for this unit."
        status = artifacts.read_json(receipt)["coverage"]["status"]
        if status != "complete":
            return None, f"Previous coverage was {status}."
        if task.paper:
            return None, "Whole-paper source or contract changed."
        return None, "Changed context, contract or source dependencies."
    if raw.get("scope_key") != item.scope_key:
        return None, "Scope, context, prompt or settings changed."
    if task.paper and raw["snapshot"] != artifacts.identities(manifest):
        return None, "Whole-paper source or contract changed."
    if request is None:
        # A compatible whole-paper return exists. Its exact input depends on local results.
        return raw, "Recheck once the pending section findings are known."
    coverage = raw["coverage"]
    if coverage["request_sha256"] != request_key(request):
        return None, "The findings supplied to this pass changed."
    parsed = verify_return(origin, task.pid, raw, request)
    if parsed.effective_status != "complete" or not parsed.checks:
        return None, "The provider reported incomplete checks."
    if (not parsed.self_contained or parsed.conditional_dependencies) and manifest[
        "source_files_sha256"
    ] != raw["snapshot"]["source_files_sha256"]:
        return None, "The original checks relied on a different source inventory."
    issues, _, withheld = collect(parsed.model_dump(mode="json")["issues"], task)
    if (
        withheld
        or raw["issues"] != issues
        or raw["checks"] != parsed.checks
        or coverage["model_assignment"] != raw["model_assignment"]
        or coverage["lanes"] != [task.lane]
        or coverage["unit_ids"] != [u["id"] for u in task.units]
    ):
        raise ValueError(f"Scope or checks disagree with the returned pass {task.pid}")
    return raw, REUSE_REASON


def find_reuse(item, candidates, manifest, request):
    for index, origin in enumerate(candidates):
        try:
            raw, reason = matching_pass(origin, item, manifest, request)
        except EVIDENCE_ERRORS:
            raw, reason = None, "Stored pass or receipt failed validation."
        if raw is not None and request is None:
            item.conditional.append(origin)
        elif raw is not None:
            item.raw, item.origin, item.reason = raw, origin, reason
            return
        if index == 0 or raw is not None:
            item.reason = reason


def complete_result(plan, origin):
    """Validate all executions, including the final request, before skipping paid work."""
    _, findings, rec, report = artifacts.read_review(origin)
    if not artifacts.coverage_summary(plan.manifest, findings)["complete"]:
        return None
    if {r["pass_id"] for r in findings["coverage"]} != {p.task.pid for p in plan.passes}:
        raise ValueError("Coverage does not match the requested passes")
    if plan.leads and artifacts.read_text(origin / "prior-leads.md") != prior_text(plan.leads):
        raise ValueError("Saved prior leads disagree with the input")
    section_issues = []
    reused = []
    for item in plan.passes:
        request = plan.request(item, section_issues)
        raw, reason = matching_pass(origin, item, plan.manifest, request)
        if not raw:
            raise ValueError(reason)
        reused.append(replace(item, origin=origin, raw=raw, reason=reason))
        if not item.task.paper:
            section_issues.extend(raw["issues"])
    request = plan.synthesis(findings)
    if rec["request_sha256"] != request_key(request):
        raise ValueError("Synthesis request changed")
    synthesis = verify_return(origin, "final-referee", rec, request)
    formatted = format_report(synthesis.report, rec["model_assignment"]["actual_model"])
    if report != formatted.rstrip("\r\n") + "\n\n" + artifacts.report_binding(rec) + "\n":
        raise ValueError("Report differs from provider synthesis")
    plan.passes = reused
    return PipelineResult(
        output_dir=origin, report_path=origin / "report.md", issues=findings["issues"]
    )


def prepare_plan(
    tex_path,
    output_dir,
    prompts,
    max_tokens,
    effort,
    split,
    prior_leads,
    *,
    refresh_synthesis=False,
):
    """Resolve the entire dependency graph offline, before constructing any client."""
    base = runs.safe_tree(legacy_guard(tex_path, output_dir))
    snapshot = prep.prepare(Path(tex_path), split_level=split)
    manifest, tex, context_text = snapshot
    if not any(
        u["reviewable"] and tex[u["expanded_start"] : u["expanded_end"]].strip()
        for u in manifest["units"]
    ):
        raise ValueError("No reviewable manuscript units")
    leads = runs.read_prior_leads(prior_leads)
    context = json.loads(context_text)
    prompts = prompts or load_prompts()
    limits = {
        "max_tokens": max_tokens,
        "effort": effort,
        "cache": "math-scout:" + manifest["source_sha256"][:32],
    }
    # Keep every context field. The reader and shared snapshot retain the original bytes.
    compact = encoded({"manuscript_context": context})
    tasks = tasks_for(manifest, tex, prompts, len(context["preamble"]))
    common = {
        name: value
        for name, value in manifest["contract_files"].items()
        if not name.startswith("references/reviewers/") and name != "references/final-referee.md"
    }
    passes = []
    for task in tasks:
        baseline = request_for(task, compact, prompts.review_protocol, [], limits)
        scope_key = fingerprint([manifest["main"], common, request_key(baseline)])
        passes.append(PlannedPass(task, scope_key))
    # Fingerprint actual block roles as well as payloads, schemas, models and settings.
    final = final_request(prompts, compact, manifest, tex, {}, leads, limits)
    key = fingerprint(
        [
            artifacts.identities(manifest),
            split,
            [p.scope_key for p in passes],
            request_key(final),
            FINAL_SECTIONS,
        ]
    )
    plan = Plan(
        base,
        runs.next_run(base, key),
        key,
        snapshot,
        compact,
        leads,
        Path(prior_leads) if prior_leads is not None else None,
        prompts,
        limits,
        passes,
        "Explicit synthesis refresh." if refresh_synthesis else "No matching complete report.",
        publication=runs.publication(base),
    )
    paths = runs.history(base)
    # A process killed between finalization and publication may leave a fully
    # written refresh. The existing publication remains authoritative for its key.
    if not refresh_synthesis and plan.publication:
        published, published_key = plan.publication
        try:
            runs.validate_revision(published, published_key)
            if published_key == key:
                paths.remove(published)
                paths.insert(0, published)
        except EVIDENCE_ERRORS:
            plan.warnings.append("The latest publication pointer is invalid.")
    candidates = []
    for origin in paths:
        try:
            previous = artifacts.read_snapshot(origin)
            scout = origin / "scout.json"
            same = scout.exists() and artifacts.read_json(scout)["run_key"] == key
            if same and any(previous[k] != manifest[k] for k in manifest if k != "comparison"):
                raise ValueError("Saved snapshot disagrees with input")
        except EVIDENCE_ERRORS:
            plan.warnings.append(f"Skipped invalid snapshot {origin}.")
            continue
        if same and not refresh_synthesis and (origin / "reconciliation.json").exists():
            try:
                result = complete_result(plan, origin)
            except EVIDENCE_ERRORS:
                plan.warnings.append(f"Stored report or receipts failed validation at {origin}.")
            else:
                if result:
                    plan.completed, plan.target, plan.synthesis_reason = (
                        result,
                        origin,
                        REUSE_REASON,
                    )
                    return plan
        # Receipt eligibility handles duplicate units across snapshots. A lead
        # or final-model change alone leaves the snapshot and its locators intact.
        candidates.append(origin)
    if (
        runs.REVISION.fullmatch(base.name)
        and base.parent.name == "revisions"
        and (base / "scout.json").is_file()
    ):
        raise ConfigurationError(
            f"Keep this attempt immutable. Use --output {base.parent.parent} for new work."
        )
    if candidates:
        recent = candidates[0]
        manifest["comparison"] = prep.compare_previous(manifest, recent / "manifest.json")
        current = {item.task.pid for item in passes}
        plan.removed = sorted(
            path.stem for path in (recent / "passes").glob("*.json") if path.stem not in current
        )
    known = []
    local_pending = False
    for item in passes:
        task = item.task
        request = None if task.paper and local_pending else plan.request(item, known)
        find_reuse(item, candidates, manifest, request)
        if not task.paper:
            if item.raw is None:
                local_pending = True
            else:
                known.extend(item.raw["issues"])
    return plan


def estimate(plan, providers):
    """Count potential requests, separating actual inputs from projected dependencies."""
    if plan.completed:
        return plan.completed
    rows, issues, section_issues, counts = [], [], [], []
    locals_pending = False

    def count(request, projected):
        tokens = providers.for_model(request.model).count_tokens(request)
        counts.append((request, tokens, projected))

    for item in plan.passes:
        task = item.task
        if item.raw is not None:
            _, _, original = artifacts.read_sealed(item.origin, task.pid)
            rows.append(artifacts.reused_coverage(original, REUSE_REASON))
            issues.extend(item.raw["issues"])
            if not task.paper:
                section_issues.extend(item.raw["issues"])
            continue
        request = plan.request(item, section_issues)
        count(request, task.paper and locals_pending)
        row = make_coverage(
            task, request, section_issues if task.paper else [], assignment(request), "pending", []
        )
        # Known scope, settings and dependencies belong in every projection. There are
        # no invented receipt identities, model confirmations, findings or checks.
        row.update(unchecked_scopes=[], conditional_dependencies=[], failure_category=None)
        if task.paper and locals_pending and not section_issues:
            row["blind"] = None
        rows.append(row)
        locals_pending |= not task.paper
    findings = assembler.build_findings(
        plan.manifest, rows, issues, executor="math-scout", prior_lead_ids=list(plan.leads)
    )
    if plan.leads:
        findings["prior_leads_sha256"] = prep.digest(prior_text(plan.leads))
    findings["unresolved_quotes"] = artifacts.unresolved_quotes(
        issues, plan.manifest, plan.snapshot[1], json.loads(plan.snapshot[2])
    )
    count(plan.synthesis(findings), any(p.raw is None for p in plan.passes))
    if any(projected for _, _, projected in counts):
        print(
            "Projections include pending coverage and known findings. New findings may "
            "change token counts. Matching whole-paper passes can still be reused."
        )
    print_costs(counts)
    return PipelineResult(output_dir=plan.target)


def prior_text(leads):
    return (
        "# L001\n\n**Model ID:** unknown\n\n**Extracted by:** math-scout (verbatim)\n\n"
        + leads["L001"]
    )


class Execution:
    """One generation attempt, including the receipts of incomplete provider calls."""

    def __init__(self, plan, providers):
        self.plan = plan
        self.providers = providers
        self.result = PipelineResult(output_dir=plan.target)
        self.metadata = plan.target / RESPONSE_METADATA_FILE
        self.receipt = None

    def call(self, request, pid, *, downstream):
        self.receipt = None

        def record(actual, response):
            path = self.plan.target / "attempts" / f"{pid}-{uuid4().hex}.json"
            save(
                path,
                {
                    "pass_id": pid,
                    "request_sha256": request_key(actual),
                    "effort": actual.effort,
                    "model": actual.model.qualified,
                    "reasoning": actual.reasoning,
                    "output_limit": actual.output_limit,
                    "input_blocks": input_blocks(actual),
                    "response_metadata": response.response_metadata,
                    "text": response.text,
                    "parsed": response.parsed.model_dump(mode="json") if response.parsed else None,
                    "completed": response.completed,
                    "truncated": response.truncated,
                },
            )
            self.receipt = path.relative_to(self.plan.target).as_posix()
            return self.receipt

        provider = self.providers.for_model(request.model)
        tokens = None
        if downstream:
            # Use the actual findings and coverage before each dependent call.
            tokens = provider.count_tokens(request)
            pricing = provider_type(request.model.provider).pricing(request.model.model)
            rate = (
                " (long-context rates)"
                if pricing and pricing.uses_long_context_pricing(tokens)
                else ""
            )
            print(f"{pid} · {request.model.qualified} · {tokens:,} input tokens{rate}")
        return generate(
            provider,
            request,
            pid,
            self.metadata,
            record,
            counted_input_tokens=tokens,
        )

    def failure(self, exc, scope, lane, model):
        # Exception messages may contain unpublished material, SDK diagnostics or
        # credentials. The local telemetry records error types. Only a category can
        # enter a later request, even when both calls use the same provider.
        category = type(exc).__name__ if isinstance(exc, ProviderError) else "invalid_response"
        if isinstance(exc, ConfigurationError):
            category = "access_check_failed"
            self.result.fatal_error = (
                f"Access check failed for {model.qualified}. Check credentials and model access."
            )
        elif isinstance(exc, FATAL_PROVIDER_ERRORS):
            self.result.fatal_error = f"{category} for {model.qualified}."
        self.result.failures.append(ReviewerFailure(scope, lane, category))
        return category

    def fresh_pass(self, item, request, visible):
        task = item.task
        model = assignment(request)
        parsed = category = self.receipt = None
        issues, checks, notes = [], [], []
        status = "not_reviewed"
        if self.result.fatal_error:
            category = "stopped"
        else:
            try:
                response, actual, _ = self.call(request, task.pid, downstream=task.paper)
                model = assignment(request, actual, response)
                parsed = response.parsed
                checks = parsed.checks
                status, notes = parsed.effective_status, parsed.coverage_notes
                issues, repaired, withheld = collect(parsed.model_dump(mode="json")["issues"], task)
                notes += repaired + withheld
                if withheld:
                    status = "partial"
                trial = make_coverage(task, request, visible, model, status, notes)
                provisional = {
                    "pass_id": task.pid,
                    "issues": issues,
                    "checks": checks,
                    "model_assignment": model,
                    "coverage": trial,
                    "unchecked_scopes": parsed.unchecked_scopes,
                    "conditional_dependencies": parsed.conditional_dependencies,
                }
                artifacts.observation_coverage(provisional)
                artifacts.validate_pass(provisional, trial, set(trial["unit_ids"]))
                if status == "partial":
                    self.result.failures.append(
                        ReviewerFailure(task.scope, task.lane, "partial coverage")
                    )
            except (ProviderError, ConfigurationError, ValueError, TypeError, KeyError) as exc:
                category = self.failure(exc, task.scope, task.lane, request.model)
                parsed, issues, checks, status = None, [], [], "not_reviewed"
        if category:
            notes = [f"Review unavailable ({category})."]
        if model["actual_model"] is None or model["actual_reasoning"] is None:
            notes.append("Provider did not confirm all actual execution settings.")
        coverage = make_coverage(task, request, visible, model, status, notes)
        if status == "not_reviewed":
            coverage.update(context=[], blind=None, notes=notes)
        raw = {
            "pass_id": task.pid,
            "model_assignment": model,
            "checks": checks,
            "issues": issues,
            "coverage": coverage,
            "scope_key": item.scope_key,
            "receipt": self.receipt,
            "receipt_sha256": fingerprint(artifacts.read_json(self.plan.target / self.receipt))
            if self.receipt
            else None,
            "snapshot": artifacts.identities(self.plan.manifest),
            "unchecked_scopes": parsed.unchecked_scopes if parsed else [],
            "conditional_dependencies": parsed.conditional_dependencies if parsed else [],
            "self_contained": parsed.self_contained if parsed else False,
        }
        row = assembler.write_pass(self.plan.target, raw, failure_category=category)
        return row, issues

    def execute(self):
        plan = self.plan
        if plan.leads:
            save(plan.target / "prior-leads.md", prior_text(plan.leads))
        coverage, section_issues = [], []
        for original in plan.passes:
            item = original
            request = plan.request(item, section_issues)
            if item.conditional:
                item = replace(item, conditional=[])
                find_reuse(item, original.conditional, plan.manifest, request)
            if item.raw is not None:
                row = assembler.reuse_pass(
                    item.origin, plan.target, item.task.pid, reason=REUSE_REASON
                )
                issues = item.raw["issues"]
            else:
                visible = section_issues if item.task.paper else []
                row, issues = self.fresh_pass(item, request, visible)
            coverage.append(row)
            if not item.task.paper:
                section_issues.extend(issues)
        findings = assembler.assemble_findings(
            plan.target, coverage, executor="math-scout", prior_lead_ids=list(plan.leads)
        )
        self.result.issues = findings["issues"]
        if self.result.fatal_error:
            print(f"Review stopped. {self.result.fatal_error}")
            return self.result
        request = plan.synthesis(findings)
        try:
            response, actual, receipt = self.call(request, "final-referee", downstream=True)
            model = assignment(request, actual, response)
            data = response.parsed.model_dump(mode="json")
            report = format_report(data.pop("report"), model["actual_model"])
            reconciliation = {
                **data,
                "executor": request.model.provider,
                "method": "provider synthesis",
                "model_assignment": model,
                "receipt": receipt,
                "request_sha256": request_key(request),
            }
            assembler.finalize(plan.target, reconciliation, report)
            # Verify the serialized evidence before making this attempt visible as latest.
            _, saved, _, _ = artifacts.read_review(plan.target)
        except (ProviderError, ConfigurationError, *EVIDENCE_ERRORS) as exc:
            category = self.failure(exc, "whole paper", "final-referee", request.model)
            print(self.result.fatal_error or f"Final synthesis failed ({category}).")
            return self.result
        self.result.report_path = plan.target / "report.md"
        if artifacts.coverage_summary(plan.manifest, saved)["complete"]:
            runs.publish(plan.base, plan.target, plan.key)
            print(f"Report: {self.result.report_path}")
        else:
            if not self.result.failures:
                self.result.failures.append(
                    ReviewerFailure("whole paper", "coverage", "Unfinished scopes")
                )
            print(f"Incomplete report: {self.result.report_path}")
        return self.result


def existing_review(plan):
    """Make verify follow the cached revision returned by review, regardless of age."""
    if plan.target.parent != plan.base / "revisions" or not runs.REVISION.fullmatch(
        plan.target.name
    ):
        return plan.completed
    selected = (plan.target, plan.key)
    if runs.publication(plan.base) == selected:
        return plan.completed
    with runs.exclusive(plan.base):
        current = runs.publication(plan.base)
        if current == selected:
            return plan.completed
        if current != plan.publication:
            raise ConfigurationError("Another review changed the plan. Run again to check reuse.")
        if complete_result(plan, plan.target) is None:
            raise ConfigurationError("Saved review is no longer complete.")
        runs.publish(plan.base, plan.target, plan.key)
        print(f"Restored latest report · {plan.completed.report_path}")
    return plan.completed


def review(plan, providers):
    if plan.completed:
        return existing_review(plan)
    runs.safe_tree(plan.base)
    plan.base.mkdir(exist_ok=True, parents=True)
    with runs.exclusive(plan.base):
        if (
            runs.next_run(plan.base, plan.key) != plan.target
            or runs.publication(plan.base) != plan.publication
        ):
            raise ConfigurationError("Another review changed the plan. Run again to check reuse.")
        runs.install_snapshot(plan.target, plan.snapshot, plan.key)
        execution = Execution(plan, providers)
        try:
            return execution.execute()
        finally:
            print_usage(execution.metadata)


def print_plan(plan):
    data = plan.describe()
    print(
        "Calls including synthesis · " + ", ".join(f"{n} {k}" for k, n in data["summary"].items())
    )
    print(f"Review directory · {plan.target}")
    print("Source files · " + ", ".join(data["sources"]))
    if plan.prior_path:
        print(f"Prior lead for synthesis only · {plan.prior_path}")
    if data["recipients"]:
        print("Context can come from any source file · " + ", ".join(data["context"]))
        for model, info in data["recipients"].items():
            print(
                f"{model} ({info['definite']} definite, {info['conditional']} conditional) "
                + "can receive "
                + ", ".join(info["evidence"])
            )
    for warning in plan.warnings:
        print(warning)
    for skipped in data["skipped_units"]:
        print(f"Skipped {skipped['title']} · {skipped['reason']}")
    for pid in plan.removed:
        print(f"Removed {pid} · no longer in scope")
    groups = {}
    for call in data["calls"]:
        key = (call["decision"], call["lane"], call["model"], call["reason"])
        scope = call["scope"]
        if where := call["location"]:
            scope += f" ({where['path']}:{where['line']})"
        groups.setdefault(key, []).append(scope)
    for (decision, lane, model, reason), scopes in groups.items():
        print(f"{decision:11} {lane} · {model} · {reason}")
        print("  " + ", ".join(scopes))
    if plan.completed:
        print(
            f"Verified existing report · {plan.completed.report_path}. No provider access required."
        )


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
    *,
    refresh_synthesis=False,
):
    """Programmatic entry points have an explicitly supplied remote client."""
    plan = prepare_plan(
        tex_path,
        output_dir,
        prompts,
        max_tokens,
        effort,
        split,
        prior_leads,
        refresh_synthesis=refresh_synthesis,
    )
    print_plan(plan)
    if dry:
        return estimate(plan, providers)
    if not plan.completed and not _confirm(assume_yes):
        return PipelineResult(output_dir=plan.target, aborted=True)
    return review(plan, providers)


@contextmanager
def configuration_errors():
    try:
        yield
    except ProviderError as exc:
        raise ConfigurationError(f"Provider request failed ({type(exc).__name__}).") from exc
    except EVIDENCE_ERRORS as exc:
        raise ConfigurationError(str(exc)) from exc
