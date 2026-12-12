from __future__ import annotations

import json
import os
import sys
import time
from collections import defaultdict
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict
from rich import print
from rich.markup import escape

from .providers import (
    EFFORT_LEVELS,
    PROVIDER_TYPES,
    TRANSIENT_PROVIDER_ERRORS,
    ConfigurationError,
    GenerationRequest,
    GenerationResult,
    GenerationUsage,
    ModelRef,
    Provider,
    ProviderAuthenticationError,
    ProviderConnectionError,
    ProviderError,
    ProviderMissingCredentialsError,
    ProviderModelError,
    ProviderPermissionError,
    ProviderRateLimitError,
    ProviderRegistry,
    ProviderRequestError,
    ProviderServerError,
    ProviderStreamError,
    ProviderTimeoutError,
    provider_type,
)
from .referee_core import ROOT

DEFAULT_MODEL_STRONG = "anthropic:claude-opus-5-5"
DEFAULT_MODEL_FAST = "anthropic:claude-sonnet-5-5"

# Every call streams, so `max_tokens` is bounded by provider model capabilities rather
# than an SDK's non-streaming timeout. This application ceiling remains a typo guard;
# adapters may impose a lower known model-specific limit during settings validation.
MAX_OUTPUT_TOKENS = 64_000

# Thinking shares this budget with the response. Reviewers reading a 20k-character
# section routinely spent all of a 16_000 budget thinking and were cut off before the
# JSON began, which bills the full budget and returns nothing. Headroom is close to free:
# an unused budget costs nothing, an exhausted one costs everything and yields no review.
DEFAULT_MAX_TOKENS = 32_000

DEFAULT_EFFORT = "high"

PROMPTS = ROOT / "references"
FINAL_REFEREE_PROMPT = "final-referee.md"
REVIEW_PROTOCOL_PROMPT = "review-protocol.md"
RESPONSE_METADATA_FILE = "response_metadata.jsonl"


class SplitLevel(StrEnum):
    """Which heading level the document is cut at for the section-scoped reviewers."""

    SECTION = "section"
    SUBSECTION = "subsection"


class SeverityLevel(StrEnum):
    CRITICAL = "critical"
    MAJOR = "major"
    MODERATE = "moderate"
    MINOR = "minor"


class Issue(BaseModel):
    title: str
    severity: SeverityLevel
    type: str
    location: str
    quote: str
    analysis: str
    suggested_fix: str
    confidence: float

    unit_id: str | None


class Review(BaseModel):
    model_config = ConfigDict(extra="forbid")

    issues: list[Issue]
    checks: list[str]
    self_contained: bool
    status: Literal["complete", "partial"]
    unchecked_scopes: list[str]
    conditional_dependencies: list[str]

    @property
    def effective_status(self) -> Literal["complete", "partial"]:
        """Keep the original claim in the receipt even when coverage contradicts it."""
        return "partial" if self.unchecked_scopes else self.status

    @property
    def coverage_notes(self) -> list[str]:
        # The shared assembler also records each gap verbatim in coverage notes.
        notes = list(self.unchecked_scopes)
        if self.status == "partial" and not self.unchecked_scopes:
            notes.append("Provider marked the pass partial without naming the gap.")
        notes.extend(f"Conditional dependency: {item}" for item in self.conditional_dependencies)
        return notes


class Disposition(BaseModel):
    finding_id: str
    disposition: Literal["retained", "conditional", "dismissed", "merged", "stale"]
    reason: str
    checked_locations: list[str]
    specialist_artifacts: list[str]
    final_concern_id: str | None


class Provenance(BaseModel):
    executor: str
    method: str
    checked_artifacts: list[str]


class Concern(BaseModel):
    id: str
    title: str
    lane: str
    severity: SeverityLevel
    confidence: float
    evidence_status: Literal["refuted", "gap", "conditional", "question", "presentation"]
    location: str
    quote: str
    analysis: str
    suggested_fix: str
    finding_ids: list[str]
    provenance: Provenance


class Synthesis(BaseModel):
    entries: list[Disposition]
    concerns: list[Concern]
    report: str


class ReviewerScope(StrEnum):
    """How much of the document a reviewer is shown at once."""

    SECTION = "section"  # one chunk per call, once per section
    PAPER = "paper"  # the whole source, in a single call


@dataclass(frozen=True)
class ReviewerSpec:
    """Static description of a reviewer, independent of which models are in use."""

    prompt: str  # path relative to the shared references directory
    tier: str  # "strong" or "fast"
    thinking: bool  # whether this reviewer's task benefits from extended thinking
    scope: ReviewerScope = ReviewerScope.SECTION


@dataclass(frozen=True)
class ReviewerConfig:
    """A reviewer resolved against a concrete model, with its prompt text loaded."""

    name: str
    model: ModelRef
    prompt_text: str
    thinking: bool
    scope: ReviewerScope = ReviewerScope.SECTION


@dataclass(frozen=True)
class LoadedPrompts:
    """All prompt text the pipeline needs, read and validated before any spending."""

    reviewers: dict[str, ReviewerConfig]
    final_referee: str
    output_contract: str
    review_protocol: str
    # Retain the effective tier selection without coupling it to a reviewer name.
    strong_model: ModelRef
    # Presets may dedicate a separate model to synthesis; legacy selection resolves this
    # to strong_model in load_prompts.
    final_model: ModelRef

    def scoped(self, scope: ReviewerScope) -> dict[str, ReviewerConfig]:
        """The reviewers that run at *scope*, in their declared order."""
        return {name: r for name, r in self.reviewers.items() if r.scope is scope}


@dataclass
class ReviewerFailure:
    """One reviewer call that failed, recorded so the run can report its own gaps."""

    section: str
    reviewer: str
    error: str


@dataclass
class PipelineResult:
    output_dir: Path
    issues: list[dict] = field(default_factory=list)
    failures: list[ReviewerFailure] = field(default_factory=list)
    report_path: Path | None = None
    aborted: bool = False
    # Set when the run stopped early because every remaining call would fail the same way.
    fatal_error: str | None = None


# The tier is resolved to a concrete model ID by load_prompts().
#
# Thinking is decided per reviewer, on the shape of its task rather than its tier:
# judging whether a proof step follows, or building a counterexample, is multi-step
# reasoning; reading one section for passages that will not land is a single judgement
# per passage, and gains nothing from thinking but costs tokens and latency for it.
#
# Scope follows the shape of the question. Whether an inference holds is decidable from
# the argument in front of you; whether a symbol means the same thing on page 4 as on
# page 19, or whether the abstract promises what Theorem 1.1 delivers, is not decidable
# from any one section, and asking a section-scoped reviewer for it only produces guesses
# the final referee then has to discard. Paper-scoped reviewers run last, so they see
# every section finding.
#
# Scope can move a reviewer across the thinking line, and it did: NotationAuditor thinks
# because whole-paper consistency is not the lookup that per-section consistency was.
# Tracing the order in which results are actually established, and collapsing every
# occurrence of one symbol into a single finding, are both multi-step over a long
# document. It stays on the fast tier — the work is bookkeeping, not mathematics.
#
# Insertion order is the order reviewers run in.
REVIEWER_SPECS: dict[str, ReviewerSpec] = {
    "FormalVerifier": ReviewerSpec("reviewers/correctness.md", "strong", thinking=True),
    "AdversarialSkeptic": ReviewerSpec("reviewers/adversarial.md", "strong", thinking=True),
    "ExpositionReferee": ReviewerSpec("reviewers/exposition.md", "fast", thinking=False),
    "NotationAuditor": ReviewerSpec(
        "reviewers/notation.md", "fast", thinking=True, scope=ReviewerScope.PAPER
    ),
    "ClaimAuditor": ReviewerSpec(
        "reviewers/claims.md", "strong", thinking=True, scope=ReviewerScope.PAPER
    ),
}


def _read_prompt(filename: str) -> str:
    path = PROMPTS / filename
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ConfigurationError(f"Cannot read prompt file {path}: {exc}") from exc


def load_prompts(
    strong_model: str | ModelRef = DEFAULT_MODEL_STRONG,
    fast_model: str | ModelRef = DEFAULT_MODEL_FAST,
    final_model: str | ModelRef | None = None,
) -> LoadedPrompts:
    """Read every prompt file up front so a missing one fails before any API spending."""
    models = {"strong": ModelRef.parse(strong_model), "fast": ModelRef.parse(fast_model)}
    resolved_final_model = models["strong"] if final_model is None else ModelRef.parse(final_model)
    reviewers = {
        name: ReviewerConfig(
            name=name,
            model=models[spec.tier],
            prompt_text=_read_prompt(spec.prompt),
            thinking=spec.thinking,
            scope=spec.scope,
        )
        for name, spec in REVIEWER_SPECS.items()
    }
    return LoadedPrompts(
        reviewers=reviewers,
        final_referee=_read_prompt(FINAL_REFEREE_PROMPT),
        output_contract=_read_prompt("output-contract.md"),
        review_protocol=_read_prompt(REVIEW_PROTOCOL_PROMPT),
        strong_model=models["strong"],
        final_model=resolved_final_model,
    )


def validate_settings(prompts: LoadedPrompts, max_tokens: int, effort: str) -> None:
    """Reject invocations the API would refuse, before any request is made."""
    if max_tokens < 1:
        raise ConfigurationError("--max-tokens must be a positive integer.")
    if max_tokens > MAX_OUTPUT_TOKENS:
        raise ConfigurationError(
            f"--max-tokens is capped at {MAX_OUTPUT_TOKENS:,} here. A model's own output "
            "limit may be lower still, in which case the API rejects the request."
        )
    if effort not in EFFORT_LEVELS:
        raise ConfigurationError(
            f"--effort must be one of {', '.join(EFFORT_LEVELS)}; got {effort!r}."
        )

    requests = [
        (reviewer.name, reviewer.model, reviewer.thinking)
        for reviewer in prompts.reviewers.values()
    ]
    requests.append(("FinalReferee", prompts.final_model, True))
    for reviewer_name, model, reasoning in sorted(requests, key=lambda item: item[0]):
        try:
            adapter = provider_type(model.provider)
            adapter.validate_request(
                model.model,
                reasoning=reasoning,
                effort=effort,
                output_limit=max_tokens,
            )
        except ConfigurationError as exc:
            message = str(exc)
            if reviewer_name not in message:
                message += f" (used by {reviewer_name})"
            raise ConfigurationError(message) from exc


def check_access(providers: ProviderRegistry, models: list[ModelRef]) -> None:
    """Verify credentials and every model ID before the run spends anything.

    Token counting is free, so this costs one round trip per distinct model and turns
    what would otherwise be dozens of identical mid-run failures into one clear message.
    """
    for model in sorted(set(models)):
        provider = providers.for_model(model)
        try:
            # Retry briefly so a rate limit or a momentary 5xx is a short wait rather
            # than a failed pre-flight.
            _call_with_retry(
                lambda model=model, provider=provider: provider.preflight(model.model),
                retries=1,
                base_delay=2.0,
            )
        except ProviderMissingCredentialsError as exc:
            raise ConfigurationError(provider.credentials_help) from exc
        except ProviderAuthenticationError as exc:
            raise ConfigurationError(
                f"{provider.credentials_help} The credential that was found was rejected."
            ) from exc
        except ProviderPermissionError as exc:
            raise ConfigurationError(
                f"These {provider.display_name} credentials are not allowed to use "
                f"{model.qualified!r}."
            ) from exc
        except ProviderModelError as exc:
            raise ConfigurationError(
                f"Model {model.qualified!r} is not available to this account. Check the ID "
                f"against {provider.models_url}."
            ) from exc
        except ProviderConnectionError as exc:
            raise ConfigurationError(f"Cannot reach the {provider.display_name} API.") from exc
        except ProviderTimeoutError as exc:
            raise ConfigurationError(f"Timed out while checking {model.qualified!r}.") from exc
        except ProviderRateLimitError as exc:
            raise ConfigurationError(
                f"Rate limited while checking access to {model.qualified!r}. Try again shortly."
            ) from exc
        except ProviderServerError as exc:
            status = exc.status_code if exc.status_code is not None else "a server error"
            raise ConfigurationError(
                f"The {provider.display_name} API returned {status} while checking access "
                f"to {model.qualified!r}."
            ) from exc
        except ProviderRequestError as exc:
            raise ConfigurationError(
                f"The {provider.display_name} API rejected the access check for "
                f"{model.qualified!r}."
            ) from exc


def _call_with_retry(fn, retries: int = 3, base_delay: float = 5.0):
    """Call *fn* with exponential backoff on normalized transient provider errors."""
    for attempt in range(retries + 1):
        try:
            return fn()
        except TRANSIENT_PROVIDER_ERRORS as exc:
            if attempt == retries:
                raise
            delay = base_delay * (2**attempt)
            if isinstance(exc, ProviderServerError):
                detail = (
                    f"server error {exc.status_code}"
                    if exc.status_code is not None
                    else "server error"
                )
            else:
                detail = exc.__class__.__name__
            print(f"[yellow]Transient error ({detail}), retrying in {delay:.0f}s…[/yellow]")
            time.sleep(delay)
    raise RuntimeError("unreachable")


def _generate_with_metadata(
    provider: Provider,
    request: GenerationRequest,
    metadata_file: Path | None,
    reviewer_name: str,
    pass_id: str,
    counted_input_tokens: int | None = None,
) -> GenerationResult:
    """Record each attempt before parsing/retry decisions discard response details."""
    started = time.monotonic()
    record = {
        "timestamp": datetime.now(UTC).isoformat(),
        "reviewer": reviewer_name,
        "pass_id": pass_id,
        "provider": request.model.provider,
        "model": request.model.model,
        "effort": request.effort,
        "reasoning": request.reasoning,
        "max_tokens": request.output_limit,
        "counted_input_tokens": counted_input_tokens,
    }
    try:
        response = provider.generate(request)
    except BaseException as exc:
        # A transport or parsing failure can still have partial or final metadata.
        # Record the error type, not an exception string that might contain credentials.
        # BaseException, so an interrupted attempt says so instead of logging a bare record.
        record.update(
            error_type=type(exc).__name__,
            response=getattr(exc, "response_metadata", None),
        )
        _append_metadata_record(metadata_file, record, started)
        raise
    record.update(
        completed=response.completed,
        truncated=response.truncated,
        response=response.response_metadata,
    )
    _append_metadata_record(metadata_file, record, started)
    return response


def _open_nofollow(path: Path, flags: int) -> int:
    """Open a pipeline-managed file, refusing a symlink at *path*.

    O_NOFOLLOW refuses a symlink planted after the pre-flight check, atomically. Windows
    lacks it, and is left with the pre-flight check alone.
    """
    return os.open(path, flags | getattr(os, "O_NOFOLLOW", 0), 0o644)


def _append_metadata_record(metadata_file: Path | None, record: dict, started: float) -> None:
    """Append one attempt to the debugging log, never at the cost of the attempt itself.

    By the time this runs the generation is paid for. A log that cannot be written is
    worth a warning, not the review it describes or the error a retry decision needs.
    """
    if metadata_file is None:
        return
    record["elapsed_seconds"] = time.monotonic() - started
    try:
        line = json.dumps(record, ensure_ascii=False) + "\n"
        fd = _open_nofollow(metadata_file, os.O_WRONLY | os.O_APPEND | os.O_CREAT)
        with os.fdopen(fd, "a", encoding="utf-8") as log:
            log.write(line)
    except (OSError, TypeError, ValueError) as exc:
        print(
            f"[yellow]Could not append to {escape(str(metadata_file))}: {escape(str(exc))}[/yellow]"
        )


def _confirm(assume_yes: bool) -> bool:
    """Ask the user to confirm the run, or fail loudly when there is nobody to ask."""
    if assume_yes:
        return True
    if not sys.stdin.isatty():
        raise ConfigurationError(
            "Refusing to send a remote request without confirmation. Stdin is not a terminal. "
            "Pass --yes to run non-interactively."
        )
    print("Continue? (y/N)")
    return input().strip().lower() in ("y", "yes")


def generate(
    provider, request, pass_id, metadata_file, save_response, *, counted_input_tokens=None
):
    """Keep every provider return, including a truncated attempt before retrying."""

    def attempt(actual):
        try:
            response = _generate_with_metadata(
                provider,
                actual,
                metadata_file,
                request.output_schema.__name__,
                pass_id,
                # The retry uses a different effort. Its payload was never measured.
                counted_input_tokens if actual == request else None,
            )
        except ProviderError as exc:
            if exc.raw_text is not None or exc.response_metadata is not None:
                save_response(
                    actual,
                    GenerationResult(
                        text=exc.raw_text, completed=False, response_metadata=exc.response_metadata
                    ),
                )
            raise
        receipt = save_response(actual, response)
        return response, receipt

    actual = request
    response, receipt = _call_with_retry(lambda: attempt(actual))
    if response.truncated and (lower := provider.retry_effort(actual)) is not None:
        actual = replace(actual, effort=lower)
        response, receipt = _call_with_retry(lambda: attempt(actual))
    if (
        not response.completed
        or response.truncated
        or not isinstance(response.parsed, request.output_schema)
    ):
        raise ValueError(f"Incomplete {request.output_schema.__name__} response for {pass_id}")
    return response, actual, receipt


def _usd(value: float) -> str:
    if 0 < value < 0.01:
        return f"${value:.8f}".rstrip("0")
    return f"${value:,.2f}"


def _print_total(label: str, amount: float, priced: int, total: int) -> None:
    if priced == total:
        print(f"[bold]{label}: {_usd(amount)}[/bold]")
    elif priced:
        print(f"[bold]{label} unknown.[/bold] Priced subtotal for {priced}/{total}: {_usd(amount)}")
    else:
        print(f"[bold]{label} unknown.[/bold] No priced attempts.")


def print_costs(requests: list[tuple[GenerationRequest, int, bool]]) -> None:
    """Break down measured payloads and provisional downstream requests separately."""
    if not requests:
        print("No pending requests.")
        return
    groups = defaultdict(list)
    for request, tokens, projected in requests:
        groups[projected, request.model].append((request, tokens))

    print("\n[bold]Remote input token counts[/bold]")
    priced = eligible = priced_retries = 0
    inputs = outputs = cache_writes = cache_reads = retries = 0.0
    known_reads = known_writes = True
    for (projected, model), calls in sorted(groups.items()):
        adapter = provider_type(model.provider)
        rates = adapter.pricing(model.model)
        tokens = sum(count for _, count in calls)
        label = "Projected" if projected else "Measured"
        count_label = "1 call" if len(calls) == 1 else f"{len(calls)} calls"
        print(
            f"  {label} {escape(model.qualified)}: {count_label}, {tokens:,} tokens"
            + (" [yellow](pricing unknown)[/yellow]" if rates is None else "")
        )
        if rates and rates.long_context_threshold is not None:
            over = sum(rates.uses_long_context_pricing(count) for _, count in calls)
            print(
                f"    {over} above {rates.long_context_threshold:,} tokens "
                f"({rates.long_context_input_multiplier:g}x input and cache, "
                f"{rates.long_context_output_multiplier:g}x output)"
            )
        for request, count in calls:
            retry = adapter.retry_effort(request) is not None
            eligible += retry
            if rates is None:
                continue
            priced += 1
            base = count * rates.input_rate(count) / 1e6
            output = request.output_limit * rates.output_rate(count) / 1e6
            inputs += base
            outputs += output
            read_rate, write_rate = rates.cache_read_rate(count), rates.cache_write_rate(count)
            if read_rate is None:
                known_reads = False
            else:
                cache_reads += count * read_rate / 1e6
            if write_rate is None:
                known_writes = False
            else:
                cache_writes += count * write_rate / 1e6
            if retry:
                retries += base + output
                priced_retries += 1

    print(f"Eligible for one truncation retry: {eligible}/{len(requests)}.")
    if priced:
        print("[bold]Standard-rate scenarios for priced calls, excluding transport retries[/bold]")
        print(f"  Uncached input: {_usd(inputs)}")
        print(f"  All input at cache read rates: {_usd(cache_reads) if known_reads else 'unknown'}")
        print(
            f"  All input at cache write rates: {_usd(cache_writes) if known_writes else 'unknown'}"
        )
        print(f"  Output at requested token limits: {_usd(outputs)}")
        if priced_retries:
            print(
                f"  Extra for priced retries ({priced_retries}) at the same input counts "
                f"and output limits, uncached: {_usd(retries)}"
            )
    _print_total("Uncached total at output limits", inputs + outputs, priced, len(requests))
    if eligible:
        _print_total(
            "Total including eligible retries",
            inputs + outputs + retries,
            priced + priced_retries,
            len(requests) + eligible,
        )


def _recorded_usage(
    line: str,
) -> tuple[GenerationUsage, float | None, int | None, float | None] | None:
    """Keep unknown or provisional attempts out of every measured subtotal."""
    try:
        record = json.loads(line)
    except ValueError:
        return None
    if not isinstance(record, dict) or record.get("error_type") == ProviderStreamError.__name__:
        return None
    metadata = record.get("response")
    provider = record.get("provider")
    if not isinstance(metadata, dict) or not isinstance(provider, str):
        return None
    adapter = PROVIDER_TYPES.get(provider)
    if adapter is None:
        return None
    usage = adapter.usage(metadata)
    if usage is None or usage.input_tokens is None or usage.output_tokens is None:
        return None
    # Only the confirmed model can price the return. The requested model prices
    # the pre-call scenario, which can differ even when the token counts agree.
    actual, requested = metadata.get("model"), record.get("model")
    rates = adapter.pricing(actual) if isinstance(actual, str) else None
    cost = rates.cost(usage) if rates else None
    count, limit = record.get("counted_input_tokens"), record.get("max_tokens")
    count = count if type(count) is int and count >= 0 else None
    planned = adapter.pricing(requested) if isinstance(requested, str) else None
    estimate = None
    if planned and count is not None and type(limit) is int and limit > 0:
        estimate = planned.cost(GenerationUsage(count, limit))
    return usage, cost, count, estimate


def print_usage(metadata_file: Path) -> None:
    """Compare exact recounts with provider usage, including failed and retried attempts."""
    attempts = known = priced = matched = compared = 0
    inputs = outputs = reads = writes = counted = reported = 0
    subtotal = estimated = observed = 0.0
    assumed_cache = False
    try:
        fd = _open_nofollow(metadata_file, os.O_RDONLY)
        with os.fdopen(fd, encoding="utf-8") as log:
            for line in log:
                attempts += 1
                counters = _recorded_usage(line)
                if not counters:
                    continue
                usage, cost, count, estimate = counters
                known += 1
                inputs += usage.input_tokens
                outputs += usage.output_tokens
                reads += usage.cached_input_tokens or 0
                writes += usage.cache_write_input_tokens or 0
                assumed_cache |= None in (usage.cached_input_tokens, usage.cache_write_input_tokens)
                if count is not None:
                    matched += 1
                    counted += count
                    reported += usage.input_tokens
                if cost is not None:
                    subtotal += cost
                    priced += 1
                    if estimate is not None:
                        compared += 1
                        estimated += estimate
                        observed += cost
    except (OSError, UnicodeError, OverflowError, RecursionError):
        print("[yellow]Recorded usage unavailable. Total unknown.[/yellow]")
        return
    if not attempts:
        return
    if known:
        print(
            f"Recorded usage ({known}/{attempts}): {inputs:,} input "
            f"({reads:,} cache reads, {writes:,} writes), {outputs:,} output tokens."
        )
    else:
        print(f"Final usage unavailable for all attempts ({attempts}).")
    if assumed_cache:
        print("Unreported cache counts are assumed to be zero.")
    if matched:
        print(
            f"Input recounts ({matched} matched): {counted:,} counted, "
            f"{reported:,} recorded ({reported - counted:+,})."
        )
    if compared:
        print(
            f"Matched cost comparison ({compared}/{matched} priced): {_usd(estimated)} "
            f"uncached at output limits, {_usd(observed)} at recorded usage."
        )
    _print_total("Recorded standard-rate total", subtotal, priced, attempts)


def run_pipeline(
    providers,
    tex_path,
    output_dir=None,
    prompts=None,
    max_tokens=DEFAULT_MAX_TOKENS,
    effort=DEFAULT_EFFORT,
    assume_yes=False,
    split=SplitLevel.SECTION,
    prior_leads=None,
    refresh_synthesis=False,
):
    from .workflow import configuration_errors, run

    with configuration_errors():
        return run(
            providers,
            tex_path,
            output_dir,
            prompts,
            max_tokens,
            effort,
            split,
            assume_yes,
            False,
            prior_leads,
            refresh_synthesis=refresh_synthesis,
        )


def run_dry_run(
    providers,
    tex_path,
    output_dir=None,
    prompts=None,
    max_tokens=DEFAULT_MAX_TOKENS,
    effort=DEFAULT_EFFORT,
    split=SplitLevel.SECTION,
    prior_leads=None,
    refresh_synthesis=False,
):
    """Request remote counts via the supplied providers. The CLI's --dry-run is offline."""
    from .workflow import configuration_errors, run

    with configuration_errors():
        return run(
            providers,
            tex_path,
            output_dir,
            prompts,
            max_tokens,
            effort,
            split,
            False,
            True,
            prior_leads,
            refresh_synthesis=refresh_synthesis,
        )
