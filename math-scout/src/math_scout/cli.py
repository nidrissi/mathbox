"""Command-line entry point for math-scout."""

from __future__ import annotations

import argparse
import json
import sys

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
    _confirm,
    check_access,
    load_prompts,
    validate_settings,
)
from .runs import legacy_guard, verify
from .workflow import configuration_errors, estimate, prepare_plan, print_plan, review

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
    # An explicit empty value must reach model validation. Falling back could
    # send manuscript text or prior leads to an unintended provider.
    resolved_strong = preset_strong if strong_model is None else strong_model
    resolved_fast = preset_fast if fast_model is None else fast_model
    resolved_final = (preset_final or resolved_strong) if final_model is None else final_model
    return resolved_strong, resolved_fast, resolved_final


COMMANDS = {
    "plan": "Inspect scope, recipients and reuse offline.",
    "estimate": "Send text for remote token counts with confirmation.",
    "review": "Run the planned review with confirmation.",
    "verify": "Check a stored review offline.",
}


class ScoutParser(argparse.ArgumentParser):
    def parse_args(self, args=None, namespace=None):
        argv = list(sys.argv[1:] if args is None else args)
        if argv and argv[0] not in {*COMMANDS, "--version", "-h", "--help"}:
            argv.insert(0, "review")
        options = argv[: argv.index("--")] if "--" in argv else argv
        if argv[:1] == ["review"] and "--dry-run" in options:
            argv[0] = "plan"
        return super().parse_args(argv, namespace)


def build_parser() -> argparse.ArgumentParser:
    parser = ScoutParser(
        prog="math-scout",
        allow_abbrev=False,
        description="Review a LaTeX manuscript. Start with an offline plan.",
        epilog="A bare input runs review. --dry-run is an offline alias for plan. "
        "For token counts use estimate --remote.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, description in COMMANDS.items():
        cmd = commands.add_parser(
            name, help=description, description=description, allow_abbrev=False
        )
        if name in {"plan", "verify"}:
            cmd.add_argument("--json", action="store_true", help="Print machine-readable JSON.")
        if name == "verify":
            cmd.add_argument("input", help="Review directory or individual attempt.")
            continue
        if name == "estimate":
            cmd.add_argument(
                "--remote",
                required=True,
                action="store_true",
                help="Allow token-count requests containing your manuscript.",
            )
        else:
            cmd.add_argument(
                "--dry-run",
                action="store_true",
                help="Inspect offline, even with --yes." if name == "review" else argparse.SUPPRESS,
            )
        add_review_options(cmd)
    return parser


def add_review_options(parser):
    parser.add_argument("input", help="Path to the input .tex file to review.")
    parser.add_argument(
        "--output",
        default=None,
        help="Output directory (default: <input_dir>/review/)",
    )
    parser.add_argument(
        "--refresh-synthesis",
        action="store_true",
        help="Plan a fresh report even when a verified complete one exists.",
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


class Clients:
    """Open and preflight only required models. Conditional passes resolve at execution."""

    def __init__(self, models):
        self.by_provider = {}
        self.checked = set()
        self.require(models)

    def require(self, models):
        missing = [m for m in models if m.provider not in self.by_provider]
        if missing:
            registry = ProviderRegistry.from_models(missing)
            self.by_provider.update({m.provider: registry for m in missing})
        self.checked.update(models)
        try:
            check_access(self, models)
        except ConfigurationError:
            self.checked.difference_update(models)
            raise

    def for_model(self, model):
        if model not in self.checked:
            self.require([model])
        return self.by_provider[model.provider].for_model(model)


def inspect_run(args):
    with configuration_errors():
        data = verify(args.input)
    data["notice"] = (
        "Validation checks records and coverage. Mathematical correctness remains open."
    )
    if args.json:
        print(json.dumps(data, ensure_ascii=False))
    else:
        summary = data["coverage"]
        print(f"{data['status'].capitalize()} review at {data['run']}")
        if summary["historical"]:
            print("Historical records lack sealed coverage. Keep them as leads.")
        print(
            f"{len(summary['reusable'])} reusable passes, "
            f"{len(summary['missing'])} unchecked cells."
        )
        if summary["incomplete"]:
            print("Incomplete passes: " + ", ".join(summary["incomplete"]))
        if summary["conditional"]:
            print("Conditional dependencies: " + ", ".join(summary["conditional"]))
        if summary["unsealed"]:
            print("Unsealed observations: " + ", ".join(summary["unsealed"]))
        manual = summary["unresolved_quotes"] + data["unresolved_concerns"]
        if manual:
            print("Source locations needing manual review: " + ", ".join(manual))
        if data["report"]:
            print(f"Report: {data['report']}")
        print(data["notice"])
    return EXIT_OK if data["status"] == "complete" else EXIT_INCOMPLETE


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "verify":
            return inspect_run(args)
        try:
            legacy_guard(args.input, args.output, sys.argv[1:] if argv is None else argv)
        except ConfigurationError as exc:
            if getattr(args, "json", False):
                raise
            print(exc, file=sys.stderr)
            return EXIT_CONFIG

        strong_model, fast_model, final_model = resolve_model_selection(
            preset=args.preset,
            strong_model=args.strong_model,
            fast_model=args.fast_model,
            final_model=args.final_model,
        )
        prompts = load_prompts(
            strong_model=strong_model, fast_model=fast_model, final_model=final_model
        )
        validate_settings(prompts, max_tokens=args.max_tokens, effort=args.effort)
        with configuration_errors():
            plan = prepare_plan(
                args.input,
                args.output,
                prompts,
                args.max_tokens,
                args.effort,
                args.split,
                args.prior_leads,
                refresh_synthesis=args.refresh_synthesis,
            )
            if args.command == "plan" and args.json:
                print(json.dumps(plan.describe(), ensure_ascii=False))
                return EXIT_OK
            if args.command == "plan":
                print("Offline plan. No files written or transmitted.")
            print_plan(plan)
            if args.command == "plan":
                return EXIT_OK
            if plan.completed:
                if args.command == "review":
                    review(plan, None)
                return EXIT_OK
            counting = args.command == "estimate"
            if counting:
                print(
                    "Token counting sends the listed evidence, including conditional projections."
                )
            else:
                print("Paid review sends the listed evidence and counts dependent inputs remotely.")
            if not _confirm(args.yes):
                return EXIT_OK
            clients = Clients(plan.models(include_conditional=counting))
            if counting:
                estimate(plan, clients)
                return EXIT_OK
            result = review(plan, clients)
    except ConfigurationError as exc:
        if getattr(args, "json", False):
            status = "damaged" if args.command == "verify" else "error"
            print(json.dumps({"status": status, "error": str(exc)}, ensure_ascii=False))
        else:
            print(f"Invalid review: {exc}" if args.command == "verify" else str(exc))
        return EXIT_CONFIG
    except KeyboardInterrupt:
        print("\nInterrupted. Re-run the same command to resume.")
        return EXIT_INCOMPLETE
    if result.fatal_error is not None:
        return EXIT_CONFIG
    if result.failures:
        print(
            f"Finished with {len(result.failures)} incomplete review or synthesis call(s). "
            "Re-run the same command to retry and reconcile the available evidence."
        )
        return EXIT_INCOMPLETE
    return EXIT_OK


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
