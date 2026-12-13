from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from math_scout.providers import (
    AnthropicProvider,
    GenerationRequest,
    GenerationResult,
    GenerationUsage,
    ModelRef,
    Pricing,
    Provider,
    ProviderAuthenticationError,
    ProviderConnectionError,
    ProviderMissingCredentialsError,
    ProviderModelError,
    ProviderPermissionError,
    ProviderRateLimitError,
    ProviderRegistry,
    ProviderRequestError,
    ProviderServerError,
    ProviderTimeoutError,
    provider_type,
)
from math_scout.reviewer import (
    DEFAULT_EFFORT,
    DEFAULT_MAX_TOKENS,
    DEFAULT_MODEL_FAST,
    DEFAULT_MODEL_STRONG,
    EFFORT_LEVELS,
    MAX_OUTPUT_TOKENS,
    REVIEWER_SPECS,
    ConfigurationError,
    Review,
    ReviewerScope,
    check_access,
    generate,
    load_prompts,
    print_costs,
    print_usage,
    validate_settings,
)


class FakeProvider(Provider):
    """Provider-neutral test double used by all orchestration tests."""

    name = "anthropic"
    display_name = "Anthropic"
    credentials_help = "No usable Anthropic credentials. Export ANTHROPIC_API_KEY."
    models_url = "https://example.test/models"

    def __init__(self, error: Exception | None = None):
        self.error = error
        self.models_probed: list[str] = []

    @classmethod
    def validate_request(cls, model, *, reasoning, effort, output_limit):
        return None

    @classmethod
    def pricing(cls, model):
        return None

    def preflight(self, model: str) -> None:
        self.models_probed.append(model)
        if self.error is not None:
            raise self.error

    def count_tokens(self, request: GenerationRequest) -> int:
        raise AssertionError("Unexpected token count during configuration test")

    def generate(self, request):
        raise AssertionError("Unexpected generation during configuration test")


class FakeOpenAIProvider(FakeProvider):
    name = "openai"
    display_name = "OpenAI"
    credentials_help = "No usable OpenAI credentials. Export OPENAI_API_KEY."


def registry(*providers: Provider) -> ProviderRegistry:
    return ProviderRegistry({provider.name: provider for provider in providers})


@pytest.fixture
def backoff(monkeypatch):
    delays = []
    monkeypatch.setattr("math_scout.reviewer.time.sleep", delays.append)
    return delays


def test_check_access_probes_each_distinct_model_once():
    provider = FakeProvider()
    check_access(
        registry(provider),
        [
            ModelRef.parse(name)
            for name in (
                "anthropic:strong",
                "anthropic:fast",
                "anthropic:strong",
                "anthropic:fast",
            )
        ],
    )
    assert provider.models_probed == ["fast", "strong"]


def test_check_access_routes_distinct_models_to_each_provider_without_generation():
    anthropic_provider = FakeProvider()
    openai_provider = FakeOpenAIProvider()
    providers = registry(anthropic_provider, openai_provider)

    check_access(
        providers,
        [
            ModelRef.parse("anthropic:claude-opus-5"),
            ModelRef.parse("openai:gpt-5.6-sol"),
        ],
    )

    assert anthropic_provider.models_probed == ["claude-opus-5"]
    assert openai_provider.models_probed == ["gpt-5.6-sol"]


def test_check_access_reports_missing_credentials():
    client = FakeProvider(
        ProviderMissingCredentialsError("Could not resolve authentication method.")
    )
    with pytest.raises(ConfigurationError, match="ANTHROPIC_API_KEY") as caught:
        check_access(registry(client), [ModelRef.parse("anthropic:strong")])
    # Nothing was found, so nothing can have been rejected.
    assert "rejected" not in str(caught.value)


def test_check_access_reports_rejected_credentials():
    client = FakeProvider(ProviderAuthenticationError("invalid x-api-key"))
    with pytest.raises(ConfigurationError, match="rejected"):
        check_access(registry(client), [ModelRef.parse("anthropic:strong")])


def test_check_access_reports_openai_credentials_help():
    provider = FakeOpenAIProvider(ProviderAuthenticationError("bad key"))
    with pytest.raises(ConfigurationError, match="OPENAI_API_KEY"):
        check_access(registry(provider), [ModelRef.parse("openai:gpt-5.6-sol")])


def test_check_access_reports_an_unknown_model():
    client = FakeProvider(ProviderModelError("model not found"))
    with pytest.raises(ConfigurationError, match="anthropic:made-up-model.*not available"):
        check_access(registry(client), [ModelRef.parse("anthropic:made-up-model")])


def test_check_access_reports_an_unreachable_api(backoff):
    client = FakeProvider(ProviderConnectionError("offline"))
    with pytest.raises(ConfigurationError, match="Cannot reach"):
        check_access(registry(client), [ModelRef.parse("anthropic:strong")])
    assert backoff == [2.0]


def test_load_prompts_reads_every_prompt_including_the_final_referee():
    prompts = load_prompts(strong_model="anthropic:strong-x", fast_model="anthropic:fast-y")
    assert set(prompts.reviewers) == {
        "FormalVerifier",
        "AdversarialSkeptic",
        "NotationAuditor",
        "ExpositionReferee",
        "ClaimAuditor",
    }
    assert prompts.final_referee.strip()
    assert prompts.review_protocol.strip()
    assert all(r.prompt_text.strip() for r in prompts.reviewers.values())


def test_load_prompts_applies_the_requested_models():
    prompts = load_prompts(strong_model="anthropic:strong-x", fast_model="anthropic:fast-y")
    assert prompts.reviewers["FormalVerifier"].model == ModelRef.parse("anthropic:strong-x")
    assert prompts.reviewers["AdversarialSkeptic"].model == ModelRef.parse("anthropic:strong-x")
    assert prompts.reviewers["ClaimAuditor"].model == ModelRef.parse("anthropic:strong-x")
    assert prompts.reviewers["NotationAuditor"].model == ModelRef.parse("anthropic:fast-y")
    assert prompts.reviewers["ExpositionReferee"].model == ModelRef.parse("anthropic:fast-y")
    assert prompts.strong_model == ModelRef.parse("anthropic:strong-x")
    assert prompts.final_model == ModelRef.parse("anthropic:strong-x")


def test_load_prompts_can_resolve_a_dedicated_final_model():
    prompts = load_prompts(
        strong_model="openai:gpt-5.6-sol",
        fast_model="openai:gpt-5.6-luna",
        final_model="openai:gpt-6-astra",
    )

    assert prompts.strong_model == ModelRef.parse("openai:gpt-5.6-sol")
    assert prompts.final_model == ModelRef.parse("openai:gpt-6-astra")
    assert all(r.model.model != "gpt-6-astra" for r in prompts.reviewers.values())


def test_load_prompts_rejects_unqualified_programmatic_model():
    with pytest.raises(ConfigurationError, match="PROVIDER:MODEL.*--preset"):
        load_prompts(strong_model="strong-x")


def test_load_prompts_accepts_mixed_provider_models():
    prompts = load_prompts(
        strong_model="openai:gpt-5.6-sol", fast_model="anthropic:claude-sonnet-5"
    )
    assert prompts.reviewers["FormalVerifier"].model == ModelRef("openai", "gpt-5.6-sol")
    assert prompts.reviewers["ExpositionReferee"].model == ModelRef("anthropic", "claude-sonnet-5")
    assert prompts.strong_model == ModelRef("openai", "gpt-5.6-sol")
    assert prompts.final_model == prompts.strong_model


def test_cross_section_reviewers_read_the_whole_paper():
    scopes = {name: spec.scope for name, spec in REVIEWER_SPECS.items()}
    assert scopes == {
        "FormalVerifier": ReviewerScope.SECTION,
        "AdversarialSkeptic": ReviewerScope.SECTION,
        "ExpositionReferee": ReviewerScope.SECTION,
        # Consistency and overclaiming are both properties of two places in the
        # document, so neither is decidable from a single section.
        "NotationAuditor": ReviewerScope.PAPER,
        "ClaimAuditor": ReviewerScope.PAPER,
    }


def test_default_models_are_priced():
    """Cost estimation silently degrades if a default model has no pricing entry."""
    for value in (DEFAULT_MODEL_STRONG, DEFAULT_MODEL_FAST):
        model = ModelRef.parse(value)
        assert provider_type(model.provider).pricing(model.model) is not None


def test_default_max_tokens_stays_under_the_non_streaming_ceiling():
    """Above this the SDK raises ValueError instead of making the call."""
    assert 0 < DEFAULT_MAX_TOKENS <= MAX_OUTPUT_TOKENS


def test_default_effort_is_a_valid_level():
    assert DEFAULT_EFFORT in EFFORT_LEVELS


def test_only_the_single_pass_reviewer_runs_without_thinking():
    """Thinking follows the shape of the task. Everything here is multi-step except
    reading one section for passages that will not land, which is one call per passage."""
    thinking = {name: spec.thinking for name, spec in REVIEWER_SPECS.items()}
    assert thinking == {
        "FormalVerifier": True,
        "AdversarialSkeptic": True,
        "ClaimAuditor": True,
        # Whole-paper consistency is not the lookup that per-section consistency was.
        "NotationAuditor": True,
        "ExpositionReferee": False,
    }


@pytest.mark.parametrize("effort", ["low", "medium", "high"])
def test_validate_settings_accepts_the_default_configuration(effort):
    validate_settings(load_prompts(), max_tokens=DEFAULT_MAX_TOKENS, effort=effort)


@pytest.mark.parametrize("effort", ["xhigh", "max"])
def test_validate_settings_rejects_default_sonnet_without_up_front_thinking(effort):
    with pytest.raises(ConfigurationError, match="above high.*ExpositionReferee"):
        validate_settings(load_prompts(), max_tokens=DEFAULT_MAX_TOKENS, effort=effort)


@pytest.mark.parametrize("effort", EFFORT_LEVELS)
def test_validate_settings_allows_all_efforts_with_luna_fast(effort):
    prompts = load_prompts(fast_model="openai:gpt-6-luna")
    validate_settings(prompts, max_tokens=DEFAULT_MAX_TOKENS, effort=effort)


def test_validate_settings_rejects_max_tokens_above_the_ceiling():
    with pytest.raises(ConfigurationError, match="capped at"):
        validate_settings(load_prompts(), max_tokens=MAX_OUTPUT_TOKENS + 1, effort="high")


def test_validate_settings_rejects_non_positive_max_tokens():
    with pytest.raises(ConfigurationError, match="positive integer"):
        validate_settings(load_prompts(), max_tokens=0, effort="high")


def test_validate_settings_rejects_an_unknown_effort_level():
    with pytest.raises(ConfigurationError, match="--effort must be one of"):
        validate_settings(load_prompts(), max_tokens=DEFAULT_MAX_TOKENS, effort="turbo")


@pytest.mark.parametrize("effort", ["xhigh", "max"])
def test_validate_settings_rejects_disabled_thinking_on_a_capped_model(effort):
    """Opus 5 refuses thinking:disabled above `high` for the exposition reviewer."""
    prompts = load_prompts(fast_model="anthropic:claude-opus-5")
    with pytest.raises(ConfigurationError, match="runs without thinking"):
        validate_settings(prompts, max_tokens=DEFAULT_MAX_TOKENS, effort=effort)


@pytest.mark.parametrize("effort", ["low", "medium", "high"])
def test_validate_settings_allows_a_capped_model_at_lower_effort(effort):
    prompts = load_prompts(fast_model="anthropic:claude-opus-5")
    validate_settings(prompts, max_tokens=DEFAULT_MAX_TOKENS, effort=effort)


def test_validate_settings_rejects_a_model_that_cannot_take_effort_at_all():
    prompts = load_prompts(fast_model="anthropic:claude-haiku-4-5")
    with pytest.raises(ConfigurationError, match="cannot be used here"):
        validate_settings(prompts, max_tokens=DEFAULT_MAX_TOKENS, effort="high")


def test_validate_settings_rejects_astra_on_the_fast_tier():
    prompts = load_prompts(fast_model="openai:gpt-6-astra")
    with pytest.raises(ConfigurationError, match="reasoning effort none.*ExpositionReferee"):
        validate_settings(prompts, max_tokens=DEFAULT_MAX_TOKENS, effort="high")


def test_validate_settings_rejects_an_effort_the_model_lacks():
    """xhigh arrived with Opus 4.7; 4.6 accepts only low/medium/high/max."""
    prompts = load_prompts(strong_model="anthropic:claude-opus-4-6")
    with pytest.raises(ConfigurationError, match="does not support --effort xhigh"):
        validate_settings(prompts, max_tokens=DEFAULT_MAX_TOKENS, effort="xhigh")


def test_validate_settings_ignores_models_it_has_no_table_entry_for():
    prompts = load_prompts(
        strong_model="anthropic:some-future-model", fast_model="anthropic:future-fast"
    )
    validate_settings(prompts, max_tokens=DEFAULT_MAX_TOKENS, effort="max")


def test_validate_settings_rejects_unknown_provider():
    prompts = load_prompts(strong_model="other:model")
    with pytest.raises(ConfigurationError, match="Unknown model provider 'other'"):
        validate_settings(prompts, max_tokens=DEFAULT_MAX_TOKENS, effort="high")


def test_default_priced_models_can_actually_be_driven():
    """The default priced models accept the request shape the pipeline sends."""
    validate_settings(load_prompts(), max_tokens=DEFAULT_MAX_TOKENS, effort="high")


def test_check_access_reports_a_rate_limit_instead_of_raising_it(backoff):
    client = FakeProvider(ProviderRateLimitError("slow down"))
    with pytest.raises(ConfigurationError, match="Rate limited"):
        check_access(registry(client), [ModelRef.parse("anthropic:strong")])
    assert backoff == [2.0]


def test_check_access_reports_a_server_error_instead_of_raising_it(backoff):
    client = FakeProvider(ProviderServerError("boom", status_code=500))
    with pytest.raises(ConfigurationError, match="returned 500"):
        check_access(registry(client), [ModelRef.parse("anthropic:strong")])
    assert backoff == [2.0]


@pytest.mark.parametrize(
    "error",
    [
        ProviderMissingCredentialsError,
        ProviderAuthenticationError,
        ProviderConnectionError,
        ProviderModelError,
        ProviderPermissionError,
        ProviderRateLimitError,
        ProviderRequestError,
        ProviderServerError,
        ProviderTimeoutError,
    ],
)
def test_preflight_hides_provider_diagnostics(error, backoff, capsys):
    with pytest.raises(ConfigurationError) as caught:
        check_access(
            registry(FakeProvider(error("private diagnostic"))), [ModelRef.parse("anthropic:m")]
        )
    assert "private diagnostic" not in str(caught.value) + capsys.readouterr().out


def review(**fields):
    data = dict(
        issues=[],
        checks=["Read the argument in §1."],
        status="complete",
        unchecked_scopes=[],
        conditional_dependencies=[],
        self_contained=True,
    )
    return Review(**(data | fields))


def test_review_distinguishes_unchecked_work_from_conditional_dependencies():
    pending = review(unchecked_scopes=["Second paragraph"])
    assert pending.model_dump()["status"] == "complete"
    assert pending.effective_status == "partial"
    assert pending.coverage_notes == ["Second paragraph"]
    conditional = review(conditional_dependencies=["The cited lemma is assumed."])
    assert conditional.effective_status == "complete"
    assert conditional.coverage_notes == ["Conditional dependency: The cited lemma is assumed."]
    partial = review(status="partial", conditional_dependencies=["Lemma 2.3"])
    assert partial.effective_status == "partial"
    assert "without naming" in partial.coverage_notes[0]
    with pytest.raises(ValidationError):
        review(limitations=["Second paragraph unchecked."])


def request(model, *, effort="high", reasoning=True):
    return GenerationRequest(
        model=ModelRef.parse(model),
        blocks=(),
        reasoning=reasoning,
        effort=effort,
        output_limit=10_000,
        output_schema=Review,
    )


def test_generation_records_each_attempt_and_recounts_only_the_measured_payload(tmp_path):
    class Truncated(AnthropicProvider):
        def generate(self, request):
            truncated = request.effort == "max"
            usage = {
                "input_tokens": 100_000,
                "cache_read_input_tokens": 100_000,
                "cache_creation_input_tokens": 100_000,
                "output_tokens": 10_000 if truncated else 1_000,
            }
            return GenerationResult(
                parsed=None if truncated else review(),
                text="cut" if truncated else review().model_dump_json(),
                response_metadata={"usage": usage, "model": "claude-opus-4-6"},
                truncated=truncated,
                completed=not truncated,
            )

    log = tmp_path / "attempts.jsonl"
    receipts = []
    _, actual, _ = generate(
        Truncated(),
        request("anthropic:claude-opus-4-6", effort="max"),
        "p1",
        log,
        lambda req, res: receipts.append((req, res)),
        counted_input_tokens=300_001,
    )
    assert actual.effort == "high"
    assert [req.effort for req, _ in receipts] == ["max", "high"]
    assert receipts[0][1].text == "cut"
    records = [json.loads(line) for line in log.read_text().splitlines()]
    assert [row["counted_input_tokens"] for row in records] == [300_001, None]


def test_costs_apply_threshold_per_call_and_allow_only_eligible_retries(capsys):
    model = "openai:gpt-6-astra"
    print_costs([(request(model), 272_000, False), (request(model, effort="low"), 300_000, True)])
    output = " ".join(capsys.readouterr().out.split())
    assert "Measured openai:gpt-6-astra: 1 call, 272,000 tokens" in output
    assert "Projected openai:gpt-6-astra: 1 call, 300,000 tokens" in output
    assert "0 above 272,000" in output and "1 above 272,000" in output
    assert "Uncached input: $8.72" in output
    assert "All input at cache read rates: $0.87" in output
    assert "All input at cache write rates: $10.90" in output
    assert "Output at requested token limits: $1.25" in output
    assert "Eligible for one truncation retry: 1/2" in output
    assert "Uncached total at output limits: $9.97" in output
    assert "Total including eligible retries: $13.19" in output


def test_unknown_prices_do_not_turn_into_zero_or_a_priced_total(capsys):
    unknown = (request("openai:unknown"), 99, False)
    print_costs([unknown])
    output = capsys.readouterr().out
    assert "pricing unknown" in output
    assert "unknown" in output.splitlines()[-1]
    assert "$" not in output
    print_costs([unknown, (request("openai:gpt-6.1-terra", reasoning=False), 100_000, False)])
    output = " ".join(capsys.readouterr().out.split())
    assert "Eligible for one truncation retry: 0/2" in output
    assert "Uncached total at output limits unknown. Priced subtotal for 1/2: $0.15" in output
    assert "Max total" not in output


def test_usage_reconciliation_normalizes_cache_conventions_and_confirmed_models(tmp_path, capsys):
    records = [
        {
            "provider": "anthropic",
            "model": "claude-opus-4-6",
            "max_tokens": 32_000,
            "counted_input_tokens": 299_990,
            "response": {
                "model": "claude-opus-5-5",
                "usage": {
                    "input_tokens": 100_000,
                    "cache_read_input_tokens": 100_000,
                    "cache_creation_input_tokens": 100_000,
                    "output_tokens": 10_000,
                },
            },
        },
        {
            "provider": "openai",
            "error_type": "ProviderEmptyOutputError",
            "response": {
                "model": "gpt-6.1-sol",
                "usage": {
                    "input_tokens": 300_000,
                    "output_tokens": 10_000,
                    "input_tokens_details": {
                        "cached_tokens": 100_000,
                        "cache_write_tokens": 100_000,
                    },
                },
            },
        },
    ]
    log = tmp_path / "attempts.jsonl"
    log.write_text("".join(json.dumps(row) + "\n" for row in records))
    print_usage(log)
    output = " ".join(capsys.readouterr().out.split())
    assert "600,000 input (200,000 cache reads, 200,000 writes), 20,000 output" in output
    assert "299,990 counted, 300,000 recorded (+10)" in output
    assert "$2.30 uncached at output limits, $1.12 at recorded usage" in output
    assert "Recorded standard-rate total: $2.19" in output

    # Missing model confirmation, unfinished streams, and unusable counters
    # must leave a subtotal rather than attributing an invented final price.
    records[0]["model"] = "claude-opus-5-5"
    records[0]["response"].pop("model")
    records.append(dict(records[1], error_type="ProviderStreamError"))
    log.write_text("".join(json.dumps(row) + "\n" for row in records) + "{unfinished\n")
    print_usage(log)
    output = " ".join(capsys.readouterr().out.split())
    assert "Recorded usage (2/4)" in output
    assert "Recorded standard-rate total unknown. Priced subtotal for 1/4: $1.07" in output


def test_unpriced_cache_and_inconsistent_provider_counters_never_imply_a_free_call():
    prices = Pricing(input=1, output=2)
    assert prices.cost(GenerationUsage(10, 10, cached_input_tokens=4)) is None
    assert prices.cost(GenerationUsage(10, 10, cache_write_input_tokens=4)) is None
    assert prices.cost(GenerationUsage(10)) is None
    assert GenerationUsage.from_counts(10, 2, 8, 3, includes_cache=True) is None
    assert GenerationUsage.from_counts("10", 2, 0, 0, includes_cache=True) is None
