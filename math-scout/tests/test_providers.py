"""Contract tests for the native Anthropic and OpenAI adapters."""

from __future__ import annotations

import inspect
import json
import os
from dataclasses import replace
from types import SimpleNamespace
from typing import cast

import anthropic
import httpx2
import openai
import pytest
from anthropic.resources.messages import Messages
from anthropic.types import ParsedMessage
from openai.resources.responses.input_tokens import InputTokens
from openai.resources.responses.responses import Responses
from openai.types.responses import ParsedResponse

from math_scout.payloads import FINAL_SECTIONS, assignment
from math_scout.providers import (
    EFFORT_LEVELS,
    AnthropicProvider,
    ConfigurationError,
    GenerationRequest,
    ModelRef,
    OpenAIProvider,
    Pricing,
    PromptBlock,
    ProviderAuthenticationError,
    ProviderEmptyOutputError,
    ProviderMissingCredentialsError,
    ProviderRateLimitError,
    ProviderRefusalError,
    ProviderRegistry,
    ProviderRequestError,
    ProviderStreamError,
)
from math_scout.reviewer import Review, Synthesis, generate, load_prompts, run_pipeline


def empty_review():
    return Review(
        issues=[],
        checks=["read"],
        status="complete",
        unchecked_scopes=[],
        conditional_dependencies=[],
        self_contained=True,
    )


def request(
    model: str,
    *,
    schema: bool = True,
    reasoning: bool = True,
    effort: str = "high",
) -> GenerationRequest:
    return GenerationRequest(
        model=ModelRef.parse(model),
        blocks=(
            PromptBlock("system", "global", cacheable=True),
            PromptBlock("system", "protocol", cacheable=True),
            PromptBlock("system", "lane", cacheable=True),
            PromptBlock("user", "issues"),
            PromptBlock("user", "paper"),
        ),
        reasoning=reasoning,
        effort=effort,
        output_limit=12_345,
        output_schema=Review if schema else None,
        prompt_cache_key="math-scout:paper-hash",
    )


class StreamManager:
    """Hands back a finished response; the real-SDK tests below cover event handling."""

    request_id = None

    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error

    def __enter__(self):
        if self.error is not None:
            raise self.error
        return self

    def __exit__(self, *exc_info):
        return False

    def __iter__(self):
        return iter(())

    def get_final_message(self):
        return self.result

    def get_final_response(self):
        return self.result


class FakeAnthropicMessages:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.stream_calls = []
        self.count_calls = []

    def stream(self, **kwargs):
        self.stream_calls.append(kwargs)
        return StreamManager(self.result, self.error)

    def count_tokens(self, **kwargs):
        self.count_calls.append(kwargs)
        if self.error is not None:
            raise self.error
        return SimpleNamespace(input_tokens=321)


class FakeAnthropicClient:
    def __init__(self, result=None, error=None):
        self.messages = FakeAnthropicMessages(result, error)


class FakeOpenAIInputTokens:
    def __init__(self, owner):
        self.owner = owner

    def count(self, **kwargs):
        self.owner.count_calls.append(kwargs)
        if self.owner.error is not None:
            raise self.owner.error
        return SimpleNamespace(input_tokens=654)


class FakeOpenAIResponses:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.stream_calls = []
        self.count_calls = []
        self.input_tokens = FakeOpenAIInputTokens(self)

    def stream(self, **kwargs):
        self.stream_calls.append(kwargs)
        return StreamManager(self.result, self.error)


class FakeOpenAIClient:
    def __init__(self, result=None, error=None):
        self.responses = FakeOpenAIResponses(result, error)


def anthropic_provider(client: FakeAnthropicClient) -> AnthropicProvider:
    """The fakes stand in structurally; the SDK client parameters are nominal types."""
    return AnthropicProvider(cast(anthropic.Anthropic, client))


def openai_provider(client: FakeOpenAIClient) -> OpenAIProvider:
    return OpenAIProvider(cast(openai.OpenAI, client))


def anthropic_response(*, parsed=None, text=None, stop_reason="end_turn"):
    content = []
    if text is not None or parsed is not None:
        content = [
            {"type": "text", "text": text or parsed.model_dump_json(), "parsed_output": parsed}
        ]
    return ParsedMessage[Review](
        id="msg_test",
        model="claude-opus-5-5",
        role="assistant",
        type="message",
        content=content,
        stop_reason=stop_reason,
        usage=dict(
            input_tokens=10,
            output_tokens=20,
            cache_read_input_tokens=3,
            cache_creation_input_tokens=4,
            cache_creation={"ephemeral_5m_input_tokens": 4, "ephemeral_1h_input_tokens": 0},
            future_token_details={"thinking": 12},
        ),
        future_response_field={"native": True},
    )


def openai_response(*, parsed=None, text=None, status="completed", reason=None, output=None):
    if output is None:
        output = []
        if text is not None or parsed is not None:
            output = [
                dict(
                    id="msg_test",
                    type="message",
                    role="assistant",
                    status="completed",
                    content=[
                        dict(
                            type="output_text",
                            text=text or parsed.model_dump_json(),
                            annotations=[],
                            parsed=parsed,
                        )
                    ],
                )
            ]
    return ParsedResponse(
        id="resp_test",
        created_at=123.0,
        model="gpt-6.1-sol",
        object="response",
        parallel_tool_calls=True,
        tool_choice="auto",
        tools=[],
        status=status,
        incomplete_details=None if reason is None else {"reason": reason},
        output=output,
        usage=dict(
            input_tokens=11,
            output_tokens=22,
            total_tokens=33,
            input_tokens_details={"cached_tokens": 5, "cache_write_tokens": 6},
            output_tokens_details={"reasoning_tokens": 17, "future_detail": 9},
        ),
        future_response_field={"native": True},
    )


def test_model_ref_parses_provider_qualified_ids():
    anthropic_model = ModelRef.parse("anthropic:claude-opus-5")
    openai_model = ModelRef.parse("openai:gpt-5.6-sol")

    assert anthropic_model == ModelRef("anthropic", "claude-opus-5")
    assert anthropic_model.qualified == "anthropic:claude-opus-5"
    assert openai_model.qualified == "openai:gpt-5.6-sol"


@pytest.mark.parametrize("value", ["claude-opus-5", "gpt-5.6-sol", "synthetic-model"])
def test_model_ref_rejects_every_unqualified_id(value):
    with pytest.raises(ConfigurationError, match="PROVIDER:MODEL.*--preset"):
        ModelRef.parse(value)


def test_registry_instantiates_only_referenced_providers():
    registry = ProviderRegistry.from_models([ModelRef.parse("openai:gpt-5.6-sol")])
    assert isinstance(registry.for_model(ModelRef.parse("openai:gpt-5.6-sol")), OpenAIProvider)
    with pytest.raises(ConfigurationError, match="No 'anthropic' provider"):
        registry.for_model(ModelRef.parse("anthropic:claude-opus-5"))


@pytest.mark.parametrize("adapter", [AnthropicProvider, OpenAIProvider])
@pytest.mark.parametrize("reasoning", [False, True])
def test_retry_selects_the_closest_valid_distinct_native_request(adapter, reasoning):
    provider = adapter()
    for model in adapter._CAPABILITIES:
        valid = []
        for effort in EFFORT_LEVELS:
            req = request(f"{adapter.name}:{model}", reasoning=reasoning, effort=effort)
            try:
                adapter.validate_request(
                    model, reasoning=reasoning, effort=effort, output_limit=req.output_limit
                )
            except ConfigurationError:
                continue
            native = provider._generation_kwargs(req)
            expected = next((e for e, payload in reversed(valid) if payload != native), None)
            assert adapter.retry_effort(req) == expected, (model, reasoning, effort)
            valid.append((effort, native))
    assert adapter.retry_effort(request(f"{adapter.name}:unregistered")) is None


@pytest.mark.parametrize("model", ["claude-opus-4-6", "claude-sonnet-4-6"])
def test_truncation_retry_skips_unsupported_xhigh(model):
    assert AnthropicProvider.retry_effort(request(f"anthropic:{model}", effort="max")) == "high"


@pytest.mark.parametrize(
    ("model", "input_rate", "output_rate", "cache_read", "cache_write"),
    [
        ("gpt-6-astra", 10.0, 50.0, 1.0, 12.5),
        ("gpt-6.1-sol", 2.0, 10.0, 0.1, 2.5),
        ("gpt-6.1-terra", 1.0, 5.0, 0.05, 1.25),
        ("gpt-6-luna", 0.1, 0.5, 0.01, 0.125),
        ("gpt-5.6", 4.0, 20.0, 0.4, 5.0),
        ("gpt-5.6-sol", 4.0, 20.0, 0.4, 5.0),
        ("gpt-5.6-terra", 2.0, 12.0, 0.2, 2.5),
        ("gpt-5.6-luna", 0.2, 1.2, 0.02, 0.25),
    ],
)
def test_openai_pricing_matches_current_provider_rates(
    model, input_rate, output_rate, cache_read, cache_write
):
    pricing = OpenAIProvider.pricing(model)
    assert pricing == Pricing(
        input=input_rate,
        output=output_rate,
        cache_read=cache_read,
        cache_write=cache_write,
        long_context_threshold=272_000,
        long_context_input_multiplier=2.0,
        long_context_output_multiplier=1.5,
    )
    assert pricing is not None
    assert pricing.input_rate(272_000) == input_rate
    assert pricing.input_rate(272_001) == input_rate * 2
    assert pricing.output_rate(272_001) == output_rate * 1.5
    assert pricing.cache_read_rate(272_001) == cache_read * 2
    assert pricing.cache_write_rate(272_001) == cache_write * 2


@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh", "max"])
@pytest.mark.parametrize("model", ["gpt-6-astra", "gpt-6.1-sol", "gpt-6.1-terra", "gpt-6-luna"])
def test_gpt_6_models_accept_every_supported_reasoning_effort(model, effort):
    OpenAIProvider.validate_request(model, reasoning=True, effort=effort, output_limit=128_000)


@pytest.mark.parametrize("model", ["gpt-6-astra", "gpt-6.1-sol"])
def test_reasoning_only_openai_models_reject_disabled_reasoning(model):
    with pytest.raises(ConfigurationError, match="does not support reasoning effort none"):
        OpenAIProvider.validate_request(model, reasoning=False, effort="high", output_limit=64_000)


@pytest.mark.parametrize("model", ["gpt-6-astra", "gpt-6.1-sol", "gpt-6.1-terra", "gpt-6-luna"])
def test_gpt_6_models_enforce_their_output_limit(model):
    with pytest.raises(ConfigurationError, match="at most 128,000 output tokens"):
        OpenAIProvider.validate_request(model, reasoning=True, effort="high", output_limit=128_001)


@pytest.mark.parametrize(
    ("model", "input_rate", "output_rate", "cache_read", "cache_write"),
    [
        ("claude-opus-5-5", 4.0, 20.0, 0.2, 5.0),
        ("claude-sonnet-5-5", 2.0, 10.0, 0.1, 2.5),
        ("claude-fable-5-1", 10.0, 50.0, 0.25, 12.5),
    ],
)
def test_current_claude_pricing(model, input_rate, output_rate, cache_read, cache_write):
    assert AnthropicProvider.pricing(model) == Pricing(
        input=input_rate, output=output_rate, cache_read=cache_read, cache_write=cache_write
    )


def test_haiku_5_5_pricing_changes_only_above_100k_input_tokens():
    pricing = AnthropicProvider.pricing("claude-haiku-5-5")
    assert pricing is not None
    assert pricing.input_rate(100_000) == 0.1
    assert pricing.output_rate(100_000) == 0.5
    assert pricing.cache_read_rate(100_000) == 0.01
    assert pricing.cache_write_rate(100_000) == 0.125
    assert pricing.input_rate(100_001) == 0.5
    assert pricing.output_rate(100_001) == 2.5
    assert pricing.cache_read_rate(100_001) == 0.05
    assert pricing.cache_write_rate(100_001) == 0.625


@pytest.mark.parametrize("model", ["claude-opus-5-5", "claude-fable-5-1"])
@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh", "max"])
def test_reasoning_only_claude_models_reject_disabled_thinking(model, effort):
    with pytest.raises(ConfigurationError, match="always uses adaptive thinking"):
        AnthropicProvider.validate_request(
            model, reasoning=False, effort=effort, output_limit=32_000
        )


@pytest.mark.parametrize("model", ["claude-sonnet-5-5", "claude-haiku-5-5"])
@pytest.mark.parametrize("effort", ["xhigh", "max"])
def test_current_fast_claude_models_reject_high_effort_without_thinking(model, effort):
    with pytest.raises(ConfigurationError, match="above high"):
        AnthropicProvider.validate_request(
            model, reasoning=False, effort=effort, output_limit=32_000
        )


@pytest.mark.parametrize(
    "model", ["claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5", "claude-fable-5-1"]
)
@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh", "max"])
def test_current_claude_models_accept_reasoning_and_enforce_output_limits(model, effort):
    AnthropicProvider.validate_request(model, reasoning=True, effort=effort, output_limit=128_000)
    with pytest.raises(ConfigurationError, match="at most 128,000"):
        AnthropicProvider.validate_request(
            model, reasoning=True, effort=effort, output_limit=128_001
        )


def test_sonnet_5_pricing_matches_current_provider_rates():
    assert AnthropicProvider.pricing("claude-sonnet-5") == Pricing(
        input=2.0,
        output=10.0,
        cache_read=0.2,
        cache_write=2.5,
    )


@pytest.mark.parametrize(
    "model",
    [
        "claude-opus-5",
        "claude-opus-5-5",
        "claude-sonnet-5-5",
        "claude-fable-5-1",
        "claude-haiku-5-5",
    ],
)
def test_anthropic_structured_stream_shape_binds_to_installed_sdk(model):
    native = FakeAnthropicClient(anthropic_response(parsed=empty_review()))
    provider = anthropic_provider(native)

    result = provider.generate(request(f"anthropic:{model}"))

    assert result.parsed == empty_review()
    (sent,) = native.messages.stream_calls
    inspect.signature(Messages.stream).bind(None, **sent)
    assert sent["model"] == model
    assert sent["thinking"] == {"type": "adaptive"}
    assert sent["output_config"] == {
        "effort": "high",
        "format": {"type": "json_schema", "schema": anthropic.transform_schema(Review)},
    }
    assert "output_format" not in sent  # the SDK would parse before the stop reason
    assert all(block["cache_control"] == {"type": "ephemeral"} for block in sent["system"])


@pytest.mark.parametrize(
    ("model", "thinking"),
    [
        ("claude-opus-5", "disabled"),
        ("claude-sonnet-5-5", "between_tools"),
        ("claude-haiku-5-5", "disabled"),
    ],
)
@pytest.mark.parametrize("schema", [False, True])
def test_anthropic_without_thinking_stream_and_token_count_bind_to_sdk(model, thinking, schema):
    body = empty_review().model_dump_json() if schema else "# Report"
    native = FakeAnthropicClient(anthropic_response(text=body))
    provider = anthropic_provider(native)
    text_request = request(f"anthropic:{model}", schema=schema, reasoning=False)
    provider.validate_request(model, reasoning=False, effort="high", output_limit=12_345)

    assert provider.generate(text_request).text == body
    assert provider.count_tokens(text_request) == 321

    (stream_call,) = native.messages.stream_calls
    (count_call,) = native.messages.count_calls
    inspect.signature(Messages.stream).bind(None, **stream_call)
    inspect.signature(Messages.count_tokens).bind(None, **count_call)
    assert stream_call["thinking"] == {"type": thinking}
    if schema:
        assert stream_call["output_config"]["format"] == count_call["output_config"]["format"]
        assert stream_call["output_config"]["format"]["type"] == "json_schema"
    else:
        assert "format" not in stream_call["output_config"]
        assert "format" not in count_call["output_config"]
    assert count_call == {k: v for k, v in stream_call.items() if k != "max_tokens"}


def test_anthropic_truncation_and_native_errors_are_normalized():
    truncated = anthropic_provider(
        FakeAnthropicClient(anthropic_response(stop_reason="max_tokens"))
    ).generate(request("anthropic:claude-opus-5"))
    assert truncated.truncated is True
    assert truncated.completed is False

    response = httpx2.Response(401, request=httpx2.Request("POST", "https://example.test"))
    error = anthropic.AuthenticationError("bad key", response=response, body=None)
    provider = anthropic_provider(FakeAnthropicClient(error=error))
    with pytest.raises(ProviderAuthenticationError):
        provider.generate(request("anthropic:claude-opus-5"))


@pytest.mark.parametrize("model", ["gpt-5.6-sol", "gpt-6.1-sol", "gpt-6.1-terra", "gpt-6-luna"])
def test_openai_structured_stream_uses_developer_blocks_breakpoints_and_cache_key(model):
    native = FakeOpenAIClient(openai_response(parsed=empty_review()))
    provider = openai_provider(native)

    result = provider.generate(request(f"openai:{model}"))

    assert result.parsed == empty_review()
    (sent,) = native.responses.stream_calls
    inspect.signature(Responses.stream).bind(None, **sent)
    assert sent["model"] == model
    assert "text_format" not in sent  # otherwise the SDK parses before receiving final usage
    assert sent["text"] == provider._text_format(request(f"openai:{model}"))
    assert sent["reasoning"] == {"effort": "high"}
    assert sent["max_output_tokens"] == 12_345
    assert sent["prompt_cache_key"] == "math-scout:paper-hash"
    assert sent["prompt_cache_options"] == {"mode": "explicit"}
    developer, user = sent["input"]
    assert developer["role"] == "developer"
    assert user["role"] == "user"
    assert all(
        block["prompt_cache_breakpoint"] == {"mode": "explicit"} for block in developer["content"]
    )
    assert all(block["type"] == "input_text" for block in user["content"])


@pytest.mark.parametrize("model", ["gpt-5.6-sol", "gpt-6.1-sol", "gpt-6.1-terra", "gpt-6-luna"])
def test_openai_count_is_exact_request_shape_and_never_generates(model):
    native = FakeOpenAIClient(openai_response(parsed=empty_review()))
    provider = openai_provider(native)

    assert provider.count_tokens(request(f"openai:{model}")) == 654

    assert native.responses.stream_calls == []
    (sent,) = native.responses.count_calls
    inspect.signature(InputTokens.count).bind(None, **sent)
    assert sent["reasoning"] == {"effort": "high"}
    assert sent["text"]["format"]["type"] == "json_schema"
    assert sent["text"]["format"]["strict"] is True
    assert sent["text"]["format"]["schema"]["additionalProperties"] is False
    assert "prompt_cache_key" not in sent  # routing metadata is not a count-endpoint field


@pytest.mark.parametrize("provider_name", ["openai", "anthropic"])
def test_user_context_can_be_cached_without_elevating_it(provider_name):
    if provider_name == "openai":
        client = FakeOpenAIClient(openai_response(parsed=empty_review()))
        provider, endpoint = openai_provider(client), client.responses
        req = request("openai:gpt-6.1-sol")
    else:
        client = FakeAnthropicClient(anthropic_response(parsed=empty_review()))
        provider, endpoint = anthropic_provider(client), client.messages
        req = request("anthropic:claude-opus-5-5")
    req = replace(
        req, blocks=(*req.blocks[:3], PromptBlock("user", "context", True), *req.blocks[3:])
    )
    provider.count_tokens(req)
    provider.generate(req)

    for sent in [*endpoint.count_calls, *endpoint.stream_calls]:
        if provider_name == "openai":
            privileged, user = sent["input"]
            assert privileged["role"] == "developer"
            key = "prompt_cache_breakpoint"
        else:
            privileged = sent["system"]
            (user,) = sent["messages"]
            key = "cache_control"
        assert "context" not in json.dumps(privileged)
        assert user["role"] == "user"
        assert [b["text"] for b in user["content"]] == ["context", "issues", "paper"]
        assert [key in b for b in user["content"]] == [True, False, False]


@pytest.mark.parametrize("provider_name", ["openai", "anthropic"])
@pytest.mark.parametrize("count", [None, "17", -1, True])
def test_malformed_remote_count_does_not_authorize_an_estimate(provider_name, count):
    if provider_name == "openai":
        client = FakeOpenAIClient()
        client.responses.input_tokens.count = lambda **_: SimpleNamespace(input_tokens=count)
        provider, model = openai_provider(client), "openai:gpt-6.1-sol"
    else:
        client = FakeAnthropicClient()
        client.messages.count_tokens = lambda **_: SimpleNamespace(input_tokens=count)
        provider, model = anthropic_provider(client), "anthropic:claude-opus-5-5"
    with pytest.raises(ProviderRequestError, match="input token count"):
        provider.count_tokens(request(model))
    with pytest.raises(ProviderRequestError, match="input token count"):
        provider.preflight(ModelRef.parse(model).model)


@pytest.mark.parametrize("model", ["gpt-5.6-sol", "gpt-6.1-terra", "gpt-6-luna"])
def test_openai_non_reasoning_uses_none_and_has_no_duplicate_retry_request(model):
    native = FakeOpenAIClient(openai_response(parsed=empty_review()))
    provider = openai_provider(native)
    non_reasoning = request(f"openai:{model}", reasoning=False)
    provider.validate_request(model, reasoning=False, effort="high", output_limit=12_345)

    provider.generate(non_reasoning)

    assert native.responses.stream_calls[0]["reasoning"] == {"effort": "none"}
    assert provider.retry_effort(non_reasoning) is None


def test_openai_known_non_reasoning_model_omits_reasoning_and_rejects_reasoning_task():
    native = FakeOpenAIClient(openai_response(parsed=empty_review()))
    provider = openai_provider(native)
    non_reasoning = request("openai:gpt-4o", reasoning=False)

    provider.generate(non_reasoning)
    assert "reasoning" not in native.responses.stream_calls[0]
    with pytest.raises(ConfigurationError, match="non-reasoning model"):
        OpenAIProvider.validate_request(
            "gpt-4o", reasoning=True, effort="high", output_limit=10_000
        )


def test_openai_text_truncation_refusal_empty_output_and_usage_are_normalized():
    truncated = openai_provider(
        FakeOpenAIClient(openai_response(status="incomplete", reason="max_output_tokens"))
    ).generate(request("openai:gpt-5.6-sol", schema=False))
    assert truncated.truncated is True

    refusal = dict(
        id="msg_refused",
        type="message",
        role="assistant",
        status="completed",
        content=[{"type": "refusal", "refusal": "cannot comply"}],
    )
    with pytest.raises(ProviderRefusalError, match="cannot comply"):
        openai_provider(FakeOpenAIClient(openai_response(output=[refusal]))).generate(
            request("openai:gpt-5.6-sol", schema=False)
        )

    with pytest.raises(ProviderEmptyOutputError):
        openai_provider(FakeOpenAIClient(openai_response())).generate(
            request("openai:gpt-5.6-sol", schema=False)
        )

    complete = openai_provider(FakeOpenAIClient(openai_response(text="# Report"))).generate(
        request("openai:gpt-5.6-sol", schema=False)
    )
    assert complete.text == "# Report"
    assert complete.usage is not None
    assert complete.usage.cached_input_tokens == 5
    assert complete.usage.cache_write_input_tokens == 6


def test_openai_native_rate_limit_is_normalized():
    response = httpx2.Response(429, request=httpx2.Request("POST", "https://example.test"))
    error = openai.RateLimitError("slow down", response=response, body=None)
    provider = openai_provider(FakeOpenAIClient(error=error))

    with pytest.raises(ProviderRateLimitError):
        provider.generate(request("openai:gpt-5.6-sol"))


@pytest.mark.parametrize("provider_name", ["openai", "anthropic"])
def test_native_response_metadata_keeps_nested_usage_and_unknown_fields(provider_name):
    if provider_name == "openai":
        response = openai_response(parsed=empty_review())
        provider = openai_provider(FakeOpenAIClient(response))
        model = "openai:gpt-6.1-sol"
    else:
        response = anthropic_response(parsed=empty_review())
        provider = anthropic_provider(FakeAnthropicClient(response))
        model = "anthropic:claude-opus-5-5"
    response._request_id = "request_test"

    result = provider.generate(request(model))
    metadata = result.response_metadata
    assert metadata["usage"] == response.usage.to_dict(mode="json")
    assert metadata["future_response_field"] == {"native": True}
    assert metadata["id"] == response.id
    assert metadata["model"] == response.model
    assert metadata["request_id"] == "request_test"
    assert "content" not in metadata
    assert "output" not in metadata
    assert "parsed_output" not in metadata
    if provider_name == "openai":
        assert metadata["usage"]["output_tokens_details"]["reasoning_tokens"] == 17
        assert metadata["usage"]["output_tokens_details"]["future_detail"] == 9
    else:
        assert metadata["usage"]["cache_creation"]["ephemeral_5m_input_tokens"] == 4
        assert metadata["usage"]["future_token_details"] == {"thinking": 12}


@pytest.mark.parametrize("provider_name", ["openai", "anthropic"])
def test_failed_and_truncated_responses_retain_native_metadata(provider_name):
    if provider_name == "openai":
        truncated = openai_response(status="incomplete", reason="max_output_tokens")
        failed = openai_response(status="incomplete", reason="content_filter")
        build, client_type = openai_provider, FakeOpenAIClient
        model = "openai:gpt-6.1-sol"
    else:
        truncated = anthropic_response(stop_reason="max_tokens")
        failed = anthropic_response(stop_reason="refusal")
        build, client_type = anthropic_provider, FakeAnthropicClient
        model = "anthropic:claude-opus-5-5"
    result = build(client_type(truncated)).generate(request(model))
    assert result.truncated
    assert result.response_metadata["usage"] == truncated.usage.to_dict(mode="json")
    with pytest.raises(ProviderRefusalError) as caught:
        build(client_type(failed)).generate(request(model))
    assert caught.value.response_metadata["usage"] == failed.usage.to_dict(mode="json")


# The stubs above hand the adapters a finished response. These run the installed SDKs'
# own stream accumulation over a mock transport, which is where truncation and request
# IDs are actually decided.


def sse(events: list[dict]) -> bytes:
    return "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events).encode()


def mock_http(body: bytes, request_id_header: str) -> httpx2.Client:
    def handler(_request):
        headers = {"content-type": "text/event-stream", request_id_header: "req_stream"}
        return httpx2.Response(200, headers=headers, content=body)

    return httpx2.Client(transport=httpx2.MockTransport(handler))


def anthropic_stream(stop_reason: str, text: str) -> bytes:
    start_usage = {"input_tokens": 10, "output_tokens": 1, "cache_read_input_tokens": 3}
    return sse(
        [
            {
                "type": "message_start",
                "message": {
                    "id": "msg_stream",
                    "type": "message",
                    "role": "assistant",
                    "model": "claude-opus-5-5",
                    "content": [],
                    "stop_reason": None,
                    "stop_sequence": None,
                    "usage": start_usage,
                },
            },
            {
                "type": "content_block_start",
                "index": 0,
                "content_block": {"type": "text", "text": ""},
            },
            {
                "type": "content_block_delta",
                "index": 0,
                "delta": {"type": "text_delta", "text": text},
            },
            {"type": "content_block_stop", "index": 0},
            {
                "type": "message_delta",
                "delta": {"stop_reason": stop_reason, "stop_sequence": None},
                "usage": {"output_tokens": 99, "future_delta_usage": {"thinking": 5}},
            },
            {"type": "message_stop"},
        ]
    )


@pytest.mark.parametrize(
    ("stop_reason", "text"),
    [
        ("end_turn", empty_review().model_dump_json()),
        ("max_tokens", '{"issues": [{"title": "cut'),
    ],
)
def test_anthropic_sdk_stream_reports_truncation_and_keeps_stream_metadata(stop_reason, text):
    client = anthropic.Anthropic(
        api_key="test",
        http_client=mock_http(anthropic_stream(stop_reason, text), "request-id"),
        max_retries=0,
    )

    result = AnthropicProvider(client).generate(request("anthropic:claude-opus-5-5"))

    # Partial JSON used to raise a ValidationError inside the SDK before the stop
    # reason arrived, so a truncation was never retried.
    assert result.truncated is (stop_reason == "max_tokens")
    assert result.parsed == (None if result.truncated else empty_review())
    metadata = result.response_metadata
    assert metadata["request_id"] == "req_stream"
    assert metadata["stop_reason"] == stop_reason
    # The final delta's unknown field survives, and unsent fields stay absent, not null.
    assert metadata["usage"] == {
        "input_tokens": 10,
        "output_tokens": 99,
        "cache_read_input_tokens": 3,
        "future_delta_usage": {"thinking": 5},
    }


@pytest.fixture
def no_credentials(monkeypatch, tmp_path):
    """Hide every credential the SDKs could discover, in the environment or on disk."""
    for name in list(os.environ):
        if name.startswith(("ANTHROPIC_", "OPENAI_")):
            monkeypatch.delenv(name)
    # Stored `ant auth login` profiles live under the home or application-data directory.
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path))


def test_anthropic_sdk_without_credentials_reports_them_missing(no_credentials):
    def unreachable(_request):
        raise AssertionError("no request should be sent without credentials")

    client = anthropic.Anthropic(
        http_client=httpx2.Client(transport=httpx2.MockTransport(unreachable)),
        max_retries=0,
    )
    provider = AnthropicProvider(client)

    # The SDK constructs the client anyway and raises a bare TypeError only once a
    # request is built, which used to escape check_access as a traceback.
    with pytest.raises(ProviderMissingCredentialsError):
        provider.preflight("claude-opus-5-5")
    with pytest.raises(ProviderMissingCredentialsError):
        provider.generate(request("anthropic:claude-opus-5-5"))


def test_openai_sdk_without_credentials_reports_them_missing(no_credentials):
    with pytest.raises(ProviderMissingCredentialsError):
        OpenAIProvider().preflight("gpt-6.1-sol")


def test_anthropic_sdk_stream_rejects_complete_output_that_misses_the_schema():
    client = anthropic.Anthropic(
        api_key="test",
        http_client=mock_http(anthropic_stream("end_turn", '{"issues": [{'), "request-id"),
        max_retries=0,
    )

    with pytest.raises(ProviderEmptyOutputError, match="does not match") as caught:
        AnthropicProvider(client).generate(request("anthropic:claude-opus-5-5"))
    assert caught.value.response_metadata["request_id"] == "req_stream"


def openai_stream(terminal: str, status: str, text: str, reason: str | None = None) -> bytes:
    def response(state: str, output: list) -> dict:
        return {
            "id": "resp_stream",
            "object": "response",
            "created_at": 1,
            "model": "gpt-6.1-sol",
            "status": state,
            "output": output,
            "parallel_tool_calls": True,
            "tool_choice": "auto",
            "tools": [],
            "incomplete_details": None if reason is None else {"reason": reason},
            "error": {"code": "server_error", "message": "boom"} if state == "failed" else None,
            "usage": {
                "input_tokens": 11,
                "output_tokens": 22,
                "total_tokens": 33,
                "input_tokens_details": {"cached_tokens": 5},
                "output_tokens_details": {"reasoning_tokens": 17, "future_detail": 9},
            },
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": "Review",
                    "strict": True,
                    "schema": {"type": "object"},
                }
            },
        }

    item = {"id": "msg_1", "type": "message", "role": "assistant", "status": "in_progress"}
    part = {"type": "output_text", "text": "", "annotations": []}
    done = dict(item, status=status, content=[dict(part, text=text)])
    where = {"output_index": 0, "item_id": "msg_1", "content_index": 0}
    events = [
        {"type": "response.created", "response": response("in_progress", [])},
        {"type": "response.output_item.added", "output_index": 0, "item": dict(item, content=[])},
        {"type": "response.content_part.added", **where, "part": part},
        {"type": "response.output_text.delta", **where, "delta": text, "logprobs": []},
    ]
    if status == "completed":
        events += [
            {"type": "response.output_text.done", **where, "text": text, "logprobs": []},
            {"type": "response.output_item.done", "output_index": 0, "item": done},
        ]
    events.append({"type": terminal, "response": response(status, [done])})
    return sse([dict(event, sequence_number=n) for n, event in enumerate(events)])


def completed_openai_events(text):
    stream = openai_stream("response.completed", "completed", text)
    return [json.loads(line[6:]) for line in stream.splitlines() if line.startswith(b"data: ")]


def openai_receipts(events, receipts):
    client = openai.OpenAI(
        api_key="test", http_client=mock_http(sse(events), "x-request-id"), max_retries=0
    )
    generate(
        OpenAIProvider(client),
        request("openai:gpt-6.1-sol"),
        "example",
        None,
        lambda _, result: receipts.append(result),
    )


@pytest.mark.parametrize("source", ["item", "part", "refusal_delta", "refusal_done"])
def test_openai_eof_recovers_message_and_refusal_text_once(source):
    text = "first second"
    original = completed_openai_events(text)
    events = original[:1]
    item = original[-2]
    where = {"output_index": 0, "content_index": 0, "item_id": "msg_1"}
    if source == "item":
        events.append(item)
    elif source == "part":
        events.append(
            dict(where, type="response.content_part.done", part=item["item"]["content"][0])
        )
    else:
        events.extend(
            dict(where, type="response.refusal.delta", delta=piece)
            for piece in ("first ", "second")
        )
        if source == "refusal_done":
            events.append(dict(where, type="response.refusal.done", refusal=text))
            item["item"]["content"] = [{"type": "refusal", "refusal": text}]
            events.append(item)
    receipts = []
    with pytest.raises(ProviderStreamError):
        openai_receipts([dict(e, sequence_number=i) for i, e in enumerate(events)], receipts)
    (receipt,) = receipts
    assert not receipt.completed and receipt.parsed is None
    assert receipt.text == text
    assert receipt.response_metadata["request_id"] == "req_stream"
    assert receipt.response_metadata["status"] == "in_progress"


@pytest.mark.parametrize("done_text", ["missing", None, ""])
@pytest.mark.parametrize("interrupted", [False, True])
def test_missing_done_text_preserves_every_available_delta(done_text, interrupted):
    text = empty_review().model_dump_json()
    events = completed_openai_events(text)
    done = next(e for e in events if e["type"] == "response.output_text.done")
    if done_text == "missing":
        del done["text"]
    else:
        done["text"] = done_text
    receipts = []
    if interrupted:
        with pytest.raises(ProviderStreamError):
            openai_receipts(events[: events.index(done) + 1], receipts)
    else:
        openai_receipts(events, receipts)
    (receipt,) = receipts
    assert receipt.text == text
    assert receipt.response_metadata["request_id"] == "req_stream"
    assert receipt.response_metadata["model"] == "gpt-6.1-sol"
    assert receipt.completed is not interrupted
    assert receipt.parsed == (None if interrupted else empty_review())


@pytest.mark.parametrize("status", ["incomplete", "in_progress", None])
def test_completed_response_with_an_unfinished_answer_is_unreviewed(status):
    text = empty_review().model_dump_json()
    events = completed_openai_events(text)
    events[-1]["response"]["output"][0]["status"] = status
    receipts = []
    with pytest.raises(ProviderStreamError):
        openai_receipts(events, receipts)
    (receipt,) = receipts
    assert not receipt.completed and receipt.parsed is None
    assert receipt.text == text
    assert receipt.response_metadata["status"] == "completed"


def test_legacy_unphased_answer_without_message_status_is_still_accepted():
    events = completed_openai_events(empty_review().model_dump_json())
    del events[-1]["response"]["output"][0]["status"]
    receipts = []
    openai_receipts(events, receipts)
    (receipt,) = receipts
    assert receipt.completed and receipt.parsed == empty_review()


def test_explicit_commentary_is_recorded_but_only_the_final_answer_is_parsed():
    text = empty_review().model_dump_json()
    events = completed_openai_events(text)
    output = events[-1]["response"]["output"]
    output[0]["phase"] = "final_answer"
    comment = "Checking the lemma."
    output.insert(
        0,
        dict(
            output[0],
            id="comment",
            phase="commentary",
            content=[dict(output[0]["content"][0], text=comment)],
        ),
    )
    receipts = []
    openai_receipts(events, receipts)
    (receipt,) = receipts
    assert receipt.text == comment + text
    assert receipt.completed and receipt.parsed == empty_review()


def test_commentary_alone_cannot_complete_a_structured_review():
    text = empty_review().model_dump_json()
    events = completed_openai_events(text)
    events[-1]["response"]["output"][0]["phase"] = "commentary"
    receipts = []
    with pytest.raises(ProviderEmptyOutputError):
        openai_receipts(events, receipts)
    (receipt,) = receipts
    assert not receipt.completed and receipt.parsed is None
    assert receipt.text == text


@pytest.mark.parametrize(
    ("terminal", "status", "reason", "error"),
    [
        ("response.completed", "completed", None, None),
        ("response.incomplete", "incomplete", "max_output_tokens", None),
        ("response.incomplete", "incomplete", "content_filter", ProviderRefusalError),
        ("response.failed", "failed", None, ProviderRequestError),
    ],
)
def test_openai_sdk_stream_keeps_every_terminal_response(terminal, status, reason, error):
    text = empty_review().model_dump_json() if status == "completed" else '{"issues": [{"ti'
    client = openai.OpenAI(
        api_key="test",
        http_client=mock_http(openai_stream(terminal, status, text, reason), "x-request-id"),
        max_retries=0,
    )
    provider = OpenAIProvider(client)

    # get_final_response() alone raised a bare RuntimeError for anything but completed.
    if error is None:
        result = provider.generate(request("openai:gpt-6.1-sol"))
        assert result.truncated is (status == "incomplete")
        assert result.parsed == (empty_review() if status == "completed" else None)
        metadata = result.response_metadata
    else:
        with pytest.raises(error) as caught:
            provider.generate(request("openai:gpt-6.1-sol"))
        metadata = caught.value.response_metadata
    assert metadata["request_id"] == "req_stream"
    assert metadata["status"] == status
    assert metadata["usage"]["output_tokens_details"] == {
        "reasoning_tokens": 17,
        "future_detail": 9,
    }
    assert "cache_write_tokens" not in metadata["usage"]["input_tokens_details"]
    assert metadata["text"]["format"]["schema"] == {"type": "object"}  # API name, not schema_


@pytest.mark.parametrize("provider_name", ["openai", "anthropic"])
@pytest.mark.parametrize("case", ["empty", "abrupt", "broken_sse", "bad_json", "wrong_schema"])
def test_interrupted_and_malformed_sdk_streams_leave_receipts(provider_name, case, tmp_path):
    text = {"bad_json": '{"issues":[{', "wrong_schema": '{"issues":[]}'}.get(
        case, empty_review().model_dump_json()
    )
    if provider_name == "openai":
        stream = openai_stream("response.completed", "completed", text)
        terminal = b"event: response.completed"
        model = "openai:gpt-6.1-sol"
    else:
        stream = anthropic_stream("end_turn", text)
        terminal = b"event: message_stop"
        model = "anthropic:claude-opus-5-5"
    if case == "empty":
        stream = b""
    elif case in {"abrupt", "broken_sse"}:
        stream = stream.split(terminal)[0]
        if case == "broken_sse":
            stream += b"event: invalid\ndata: {\n\n"
    if provider_name == "openai":
        provider = OpenAIProvider(
            openai.OpenAI(
                api_key="test", http_client=mock_http(stream, "x-request-id"), max_retries=0
            )
        )
    else:
        provider = AnthropicProvider(
            anthropic.Anthropic(
                api_key="test", http_client=mock_http(stream, "request-id"), max_retries=0
            )
        )
    receipts = []
    log = tmp_path / "attempts.jsonl"
    failure = (
        ProviderEmptyOutputError if case in {"bad_json", "wrong_schema"} else ProviderStreamError
    )
    with pytest.raises(failure):
        generate(
            provider, request(model), "example", log, lambda _, result: receipts.append(result)
        )

    (receipt,) = receipts
    assert not receipt.completed and not receipt.truncated and receipt.parsed is None
    assert receipt.text == (None if case == "empty" else text)
    metadata = receipt.response_metadata
    assert metadata["request_id"] == "req_stream"
    if case != "empty":
        assert metadata["model"] == ModelRef.parse(model).model
        assert metadata["usage"]["output_tokens"] in (22, 99)
    event = json.loads(log.read_text())
    assert event["response"] == metadata
    assert event["error_type"] == failure.__name__
    assert text not in log.read_text()


def test_failed_stream_keeps_raw_text_and_error_code_without_native_diagnostic():
    stream = openai_stream("response.failed", "failed", "partial output")
    client = openai.OpenAI(
        api_key="test", http_client=mock_http(stream, "x-request-id"), max_retries=0
    )
    with pytest.raises(ProviderRequestError) as caught:
        OpenAIProvider(client).generate(request("openai:gpt-6.1-sol"))
    assert caught.value.raw_text == "partial output"
    assert caught.value.response_metadata["error"] == {"code": "server_error"}
    assert "boom" not in str(caught.value)


@pytest.mark.parametrize("terminal", ["response.failed", "response.completed"])
def test_openai_does_not_credit_an_unconfirmed_provisional_answer(terminal):
    text = empty_review().model_dump_json()
    stream = openai_stream(terminal, "completed", text)
    if terminal == "response.completed":
        # An explicit empty output contradicts the preceding deltas.
        prefix, event = stream.rsplit(b"data: ", 1)
        record = json.loads(event)
        record["response"]["output"] = []
        stream = prefix + b"data: " + json.dumps(record).encode() + b"\n\n"
    client = openai.OpenAI(
        api_key="test", http_client=mock_http(stream, "x-request-id"), max_retries=0
    )
    with pytest.raises(ProviderStreamError) as caught:
        OpenAIProvider(client).generate(request("openai:gpt-6.1-sol"))
    assert caught.value.raw_text == text
    assert caught.value.response_metadata["model"] == "gpt-6.1-sol"


@pytest.mark.parametrize("reason", [None, "pause_turn", "tool_use"])
def test_anthropic_unfinished_message_is_not_a_completed_review(reason):
    text = empty_review().model_dump_json()
    provider = anthropic_provider(
        FakeAnthropicClient(anthropic_response(text=text, stop_reason=reason))
    )
    with pytest.raises(ProviderRequestError) as caught:
        provider.generate(request("anthropic:claude-opus-5-5"))
    assert caught.value.raw_text == text
    assert caught.value.response_metadata["stop_reason"] == reason


@pytest.mark.parametrize(
    "field,value",
    [
        ("model", 123),
        ("model", "gpt-5.4\n"),
        ("reasoning", {"effort": []}),
        ("reasoning", {"effort": ""}),
    ],
)
def test_malformed_anthropic_attribution_is_local_to_the_failed_receipt(field, value):
    text = empty_review().model_dump_json()
    stream = anthropic_stream("end_turn", text)
    events = [json.loads(line[6:]) for line in stream.splitlines() if line.startswith(b"data: ")]
    events[0]["message"][field] = value
    client = anthropic.Anthropic(
        api_key="test", http_client=mock_http(sse(events), "request-id"), max_retries=0
    )
    with pytest.raises(ProviderRequestError) as caught:
        AnthropicProvider(client).generate(request("anthropic:claude-opus-5-5"))
    assert caught.value.response_metadata[field] == value
    assert caught.value.raw_text == text


@pytest.mark.parametrize("model", ["", "   ", "GPT-6 (exact ID unavailable)"])
def test_blank_or_label_provider_model_is_unconfirmed_not_a_failed_pass(model):
    text = empty_review().model_dump_json()
    stream = anthropic_stream("end_turn", text)
    events = [json.loads(line[6:]) for line in stream.splitlines() if line.startswith(b"data: ")]
    events[0]["message"]["model"] = model
    client = anthropic.Anthropic(
        api_key="test", http_client=mock_http(sse(events), "request-id"), max_retries=0
    )
    req = request("anthropic:claude-opus-5-5")
    result = AnthropicProvider(client).generate(req)
    assert result.completed and result.parsed == empty_review()
    assert result.response_metadata["model"] == model
    assert assignment(req, response=result)["actual_model"] is None


@pytest.mark.parametrize(
    "failure,error",
    [
        ("abrupt", "ProviderStreamError"),
        ("bad_json", "ProviderEmptyOutputError"),
        ("bad_model", "ProviderRequestError"),
        ("bad_effort", "ProviderRequestError"),
    ],
)
def test_failed_sdk_stream_is_unreviewed_and_resumable(tmp_path, failure, error):
    """Run a complete Scout review through the SDK with only the HTTP layer stubbed."""
    generations = []
    invalid_metadata = {
        "bad_model": {"model": 123},
        "bad_effort": {"reasoning": {"effort": []}},
    }.get(failure, {})
    first_text = (
        empty_review().model_dump_json()
        if invalid_metadata
        else '{"issues":[{"title":"private incomplete fragment'
    )
    synthesis = Synthesis(
        entries=[],
        concerns=[],
        report="\n\n".join(f"# {title}\n\nChecked." for title in FINAL_SECTIONS),
    )

    def handler(http_request):
        body = json.loads(http_request.content)
        assert "private incomplete fragment" not in json.dumps(body)
        if http_request.url.path.endswith("/input_tokens"):
            return httpx2.Response(
                200, json={"object": "response.input_tokens", "input_tokens": 11}
            )
        name = body["text"]["format"]["name"]
        generations.append(name)
        answer = empty_review() if name == "Review" else synthesis
        text = first_text if len(generations) == 1 else answer.model_dump_json()
        events = completed_openai_events(text)
        if len(generations) == 1:
            events[-1]["response"].update(invalid_metadata)
            if failure == "abrupt":
                events.pop()
        return httpx2.Response(
            200,
            headers={"content-type": "text/event-stream", "x-request-id": "req_stream"},
            content=sse(events),
        )

    client = openai.OpenAI(
        api_key="test",
        http_client=httpx2.Client(transport=httpx2.MockTransport(handler)),
        max_retries=0,
    )
    providers = ProviderRegistry({"openai": OpenAIProvider(client)})
    prompts = load_prompts(strong_model="openai:gpt-6.1-sol", fast_model="openai:gpt-6-luna")
    paper = tmp_path / "paper.tex"
    paper.write_text(r"\begin{document}\section{A}Example.\end{document}")
    result = run_pipeline(providers, paper, prompts=prompts, assume_yes=True)
    assert len(result.failures) == 1 and result.report_path
    findings = json.loads((result.output_dir / "findings.json").read_text())
    (failed,) = [row for row in findings["coverage"] if row["status"] == "not_reviewed"]
    assert failed["failure_category"] == error
    assert failed["model_assignment"]["actual_model"] is None
    assert failed["model_assignment"]["actual_reasoning"] is None
    (path,) = (result.output_dir / "attempts").glob(f"{failed['pass_id']}-*.json")
    original = path.read_bytes()
    receipt = json.loads(original)
    assert receipt["text"] == first_text and receipt["completed"] is False
    assert receipt["response_metadata"]["request_id"] == "req_stream"
    assert receipt["response_metadata"]["model"] == invalid_metadata.get("model", "gpt-6.1-sol")
    assert invalid_metadata.items() <= receipt["response_metadata"].items()
    assert "private incomplete fragment" not in json.dumps(findings)

    generations_before = len(generations)
    resumed = run_pipeline(providers, paper, prompts=prompts, assume_yes=True)
    assert not resumed.failures and resumed.report_path
    assert generations[generations_before:] == ["Review", "Synthesis"]
    assert path.read_bytes() == original
