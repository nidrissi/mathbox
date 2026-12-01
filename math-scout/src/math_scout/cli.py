"""Command-line entry point for math-scout."""

from __future__ import annotations

import argparse
import builtins
import sys

from rich import print
from rich.markup import escape

from . import __version__
from .providers import ProviderRegistry
from .reviewer import (
    DEFAULT_EFFORT,
    DEFAULT_MAX_TOKENS,
    DEFAULT_MODEL_FAST,
    DEFAULT_MODEL_STRONG,
    EFFORT_LEVELS,
    MAX_OUTPUT_TOKENS,
    ConfigurationError,
    SplitLevel,
    check_access,
    load_prompts,
    run_dry_run,
    run_pipeline,
    validate_settings,
)
from .workflow import legacy_guard

EXIT_OK = 0
EXIT_INCOMPLETE = 1
EXIT_CONFIG = 2

MODEL_PRESETS: dict[str, tuple[str, str, str | None]] = {
    "opus-sonnet": ("anthropic:claude-opus-5-5", "anthropic:claude-sonnet-5-5", None),
    "sol-luna": ("openai:gpt-6.1-sol", "openai:gpt-6-luna", None),
    "astra-sol-luna": (
        "openai:gpt-6.1-sol",
        "openai:gpt-6-luna",
        "openai:gpt-6-astra",
    ),
}


def resolve_model_selection(
    *,
    preset: str | None,
    strong_model: str | None,
    fast_model: str | None,
    final_model: str | None,
) -> tuple[str, str, str]:
    """Resolve a preset and per-tier overrides to the concrete model IDs used by a run."""
    preset_strong, preset_fast, preset_final = (
        MODEL_PRESETS[preset]
        if preset is not None
        else (DEFAULT_MODEL_STRONG, DEFAULT_MODEL_FAST, None)
    )
    resolved_strong = strong_model or preset_strong
    resolved_fast = fast_model or preset_fast
    resolved_final = final_model or preset_final or resolved_strong
    return resolved_strong, resolved_fast, resolved_final


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="math-scout",
        description=(
            "Run multiple LLM-based reviewers on a LaTeX document, aggregating their "
            "feedback into a final report."
        ),
    )
    parser.add_argument("input", help="Path to the input .tex file to review.")
    parser.add_argument(
        "--output",
        default=None,
        help="Output directory (default: <input_dir>/review/)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help=(
            "Count tokens and estimate input cost without sending generation requests. "
            "Reviews already stored in the output directory are counted as reused."
        ),
    )
    parser.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="Skip the confirmation prompt. Required when stdin is not a terminal.",
    )
    parser.add_argument(
        "--preset",
        choices=tuple(MODEL_PRESETS),
        default=None,
        metavar="NAME",
        help=(
            "Select a model combination: opus-sonnet, sol-luna, or astra-sol-luna. "
            "Explicit model flags override the corresponding preset model."
        ),
    )
    parser.add_argument(
        "--strong-model",
        default=None,
        metavar="PROVIDER:MODEL",
        help=(
            "Model for FormalVerifier, AdversarialSkeptic, and ClaimAuditor. Explicit "
            "models must use provider:model "
            f"(default without a preset: {DEFAULT_MODEL_STRONG})"
        ),
    )
    parser.add_argument(
        "--fast-model",
        default=None,
        metavar="PROVIDER:MODEL",
        help=(
            "Model for NotationAuditor and ExpositionReferee. Explicit models must use "
            f"provider:model (default without a preset: {DEFAULT_MODEL_FAST})"
        ),
    )
    parser.add_argument(
        "--final-model",
        default=None,
        metavar="PROVIDER:MODEL",
        help=(
            "Model for the final referee synthesis. Explicit models must use "
            "provider:model (default: the resolved strong model)"
        ),
    )
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=DEFAULT_MAX_TOKENS,
        metavar="N",
        help=(
            "Output token limit per call, covering thinking and response text together "
            f"(default: {DEFAULT_MAX_TOKENS}, maximum {MAX_OUTPUT_TOKENS})"
        ),
    )
    parser.add_argument(
        "--effort",
        default=DEFAULT_EFFORT,
        choices=EFFORT_LEVELS,
        help=(
            "How hard the models work. The main cost and latency lever: lower spends "
            f"fewer tokens, higher reasons more (default: {DEFAULT_EFFORT}). "
            "The default Sonnet fast model accepts at most high; use another fast "
            "model, such as openai:gpt-6-luna, for xhigh or max."
        ),
    )
    parser.add_argument(
        "--split",
        type=SplitLevel,
        default=SplitLevel.SECTION,
        choices=list(SplitLevel),
        help=(
            "Heading level at which the paper is cut for the section-scoped reviewers. "
            "subsection gives each call a smaller slice, at the cost of more calls and "
            f"less surrounding text in each (default: {SplitLevel.SECTION})"
        ),
    )
    parser.add_argument(
        "--prior-leads",
        metavar="FILE",
        help="Preserve a supplied lead verbatim for final reconciliation.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        legacy_guard(args.input, args.output, sys.argv[1:] if argv is None else argv)
    except ConfigurationError as exc:
        builtins.print(exc, file=sys.stderr)
        return EXIT_CONFIG

    try:
        strong_model, fast_model, final_model = resolve_model_selection(
            preset=args.preset,
            strong_model=args.strong_model,
            fast_model=args.fast_model,
            final_model=args.final_model,
        )
        prompts = load_prompts(
            strong_model=strong_model,
            fast_model=fast_model,
            final_model=final_model,
        )
        validate_settings(prompts, max_tokens=args.max_tokens, effort=args.effort)
    except ConfigurationError as exc:
        print(f"[red]{escape(str(exc))}[/red]")
        return EXIT_CONFIG

    models = [r.model for r in prompts.reviewers.values()]
    models.append(prompts.final_model)
    try:
        providers = ProviderRegistry.from_models(models)
    except ConfigurationError as exc:
        print(f"[red]{escape(str(exc))}[/red]")
        return EXIT_CONFIG

    try:
        # Free pre-flight: proves the credentials work and the model IDs are real
        # before the run writes anything or asks the user to approve spending.
        check_access(providers, models)
    except ConfigurationError as exc:
        print(f"[red]{escape(str(exc))}[/red]")
        return EXIT_CONFIG

    try:
        if args.dry_run:
            run_dry_run(
                providers,
                args.input,
                args.output,
                prompts=prompts,
                max_tokens=args.max_tokens,
                effort=args.effort,
                split=args.split,
                prior_leads=args.prior_leads,
            )
            return EXIT_OK

        result = run_pipeline(
            providers,
            args.input,
            args.output,
            prompts=prompts,
            max_tokens=args.max_tokens,
            effort=args.effort,
            assume_yes=args.yes,
            split=args.split,
            prior_leads=args.prior_leads,
        )
    except ConfigurationError as exc:
        print(f"[red]{escape(str(exc))}[/red]")
        return EXIT_CONFIG
    except KeyboardInterrupt:
        print("\n[yellow]Interrupted. Re-run the same command to resume.[/yellow]")
        return EXIT_INCOMPLETE

    if result.aborted:
        return EXIT_OK
    if result.fatal_error is not None:
        return EXIT_CONFIG
    if result.failures:
        print(
            f"[yellow]Finished with {len(result.failures)} incomplete review or synthesis call(s). "
            "Re-run the same command to retry and reconcile the available evidence.[/yellow]"
        )
        return EXIT_INCOMPLETE
    return EXIT_OK


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
