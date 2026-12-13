"""Native OpenAI Responses API adapter."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import openai as openai_sdk
from openai.lib._pydantic import to_strict_json_schema

from .base import (
    EFFORT_LEVELS,
    ConfigurationError,
    GenerationRequest,
    GenerationResult,
    GenerationUsage,
    Pricing,
    Provider,
    ProviderAuthenticationError,
    ProviderConnectionError,
    ProviderError,
    ProviderMissingCredentialsError,
    ProviderModelError,
    ProviderPermissionError,
    ProviderRateLimitError,
    ProviderRefusalError,
    ProviderRequestError,
    ProviderServerError,
    ProviderStreamError,
    ProviderTimeoutError,
    input_token_count,
    native_response_metadata,
    parse_response_text,
    suppress_sdk_payload_warnings,
)

_ALL_EFFORTS = frozenset(("none", *EFFORT_LEVELS))


class OpenAIProvider(Provider):
    name = "openai"
    display_name = "OpenAI"
    credentials_help = "No usable OpenAI credentials. Export OPENAI_API_KEY and try again."
    models_url = "https://developers.openai.com/api/docs/models"

    # efforts (None means non-reasoning), max output, explicit cache breakpoints
    _CAPABILITIES: dict[str, tuple[frozenset[str] | None, int, bool]] = {
        "gpt-6-astra": (frozenset(EFFORT_LEVELS), 128_000, True),
        "gpt-6.1-sol": (frozenset(EFFORT_LEVELS), 128_000, True),
        "gpt-6.1-terra": (_ALL_EFFORTS, 128_000, True),
        "gpt-6-luna": (_ALL_EFFORTS, 128_000, True),
        "gpt-5.6": (_ALL_EFFORTS, 128_000, True),
        "gpt-5.6-sol": (_ALL_EFFORTS, 128_000, True),
        "gpt-5.6-terra": (_ALL_EFFORTS, 128_000, True),
        "gpt-5.6-luna": (_ALL_EFFORTS, 128_000, True),
        "gpt-4o": (None, 16_384, False),
        "gpt-4o-2024-08-06": (None, 16_384, False),
        "gpt-4o-2024-11-20": (None, 16_384, False),
        "gpt-4.1": (None, 32_768, False),
    }

    _LONG_CONTEXT = {
        "long_context_threshold": 272_000,
        "long_context_input_multiplier": 2.0,
        "long_context_output_multiplier": 1.5,
    }
    # Standard rates: https://developers.openai.com/api/docs/pricing
    # GPT-5.6 Sol's $4/$20 promotional rate lasts at least through 2026-11-21.
    _PRICING = {
        "gpt-6-astra": Pricing(
            input=10.0, output=50.0, cache_read=1.0, cache_write=12.5, **_LONG_CONTEXT
        ),
        "gpt-6.1-sol": Pricing(
            input=2.0, output=10.0, cache_read=0.1, cache_write=2.5, **_LONG_CONTEXT
        ),
        "gpt-6.1-terra": Pricing(
            input=1.0, output=5.0, cache_read=0.05, cache_write=1.25, **_LONG_CONTEXT
        ),
        "gpt-6-luna": Pricing(
            input=0.1, output=0.5, cache_read=0.01, cache_write=0.125, **_LONG_CONTEXT
        ),
        "gpt-5.6": Pricing(
            input=4.0, output=20.0, cache_read=0.4, cache_write=5.0, **_LONG_CONTEXT
        ),
        "gpt-5.6-sol": Pricing(
            input=4.0, output=20.0, cache_read=0.4, cache_write=5.0, **_LONG_CONTEXT
        ),
        "gpt-5.6-terra": Pricing(
            input=2.0, output=12.0, cache_read=0.2, cache_write=2.5, **_LONG_CONTEXT
        ),
        "gpt-5.6-luna": Pricing(
            input=0.2, output=1.2, cache_read=0.02, cache_write=0.25, **_LONG_CONTEXT
        ),
    }

    def __init__(self, client: openai_sdk.OpenAI | None = None):
        self._client_instance = client

    @property
    def client(self) -> openai_sdk.OpenAI:
        if self._client_instance is None:
            try:
                self._client_instance = openai_sdk.OpenAI()
            except Exception as exc:
                raise self._normalize(exc) from exc
        return self._client_instance

    @classmethod
    def validate_request(
        cls, model: str, *, reasoning: bool, effort: str, output_limit: int
    ) -> None:
        support = cls._CAPABILITIES.get(model)
        if support is None:
            return
        efforts, max_output, _ = support
        if reasoning and efforts is None:
            raise ConfigurationError(
                f"openai:{model} is a non-reasoning model and cannot run a reviewer "
                "whose task requires reasoning. Choose a reasoning model for that tier."
            )
        effective_effort = effort if reasoning else "none"
        if efforts is not None and effective_effort not in efforts:
            allowed = ", ".join(level for level in ("none", *EFFORT_LEVELS) if level in efforts)
            raise ConfigurationError(
                f"openai:{model} does not support reasoning effort {effective_effort}. "
                f"It accepts: {allowed}."
            )
        if output_limit > max_output:
            raise ConfigurationError(
                f"openai:{model} accepts at most {max_output:,} output tokens; "
                f"got {output_limit:,}."
            )

    @classmethod
    def _support(cls, model: str) -> tuple[frozenset[str] | None, int, bool] | None:
        return cls._CAPABILITIES.get(model)

    def _normalize(self, exc: Exception) -> Exception:
        if isinstance(exc, ProviderError):
            return exc
        if isinstance(exc, openai_sdk.AuthenticationError):
            return ProviderAuthenticationError(str(exc))
        if isinstance(exc, openai_sdk.PermissionDeniedError):
            return ProviderPermissionError(str(exc))
        if isinstance(exc, openai_sdk.NotFoundError):
            return ProviderModelError(str(exc))
        if isinstance(exc, openai_sdk.RateLimitError):
            return ProviderRateLimitError(str(exc))
        if isinstance(exc, openai_sdk.APITimeoutError):
            return ProviderTimeoutError(str(exc))
        if isinstance(exc, openai_sdk.APIConnectionError):
            return ProviderConnectionError(str(exc))
        if isinstance(exc, openai_sdk.APIStatusError):
            if exc.status_code >= 500:
                return ProviderServerError(str(exc), status_code=exc.status_code)
            return ProviderRequestError(str(exc))
        if isinstance(exc, openai_sdk.OpenAIError):
            # Missing OPENAI_API_KEY is raised while constructing the client, before an
            # HTTP status exists. Other request errors have already matched above.
            if "api_key" in str(exc).lower():
                return ProviderMissingCredentialsError(str(exc))
            return ProviderRequestError(str(exc))
        return exc

    def _invoke(self, fn: Callable[[], Any]) -> Any:
        try:
            return fn()
        except Exception as exc:
            normalized = self._normalize(exc)
            if normalized is exc:
                raise
            raise normalized from exc

    @classmethod
    def _supports_explicit_cache(cls, model: str) -> bool:
        support = cls._support(model)
        return bool(support and support[2])

    @classmethod
    def _input(cls, request: GenerationRequest) -> list[dict[str, Any]]:
        system_content = []
        user_content = []
        explicit = cls._supports_explicit_cache(request.model.model)
        for block in request.blocks:
            item: dict[str, Any] = {"type": "input_text", "text": block.text}
            if block.cacheable and explicit:
                item["prompt_cache_breakpoint"] = {"mode": "explicit"}
            (system_content if block.role == "system" else user_content).append(item)
        messages: list[dict[str, Any]] = []
        if system_content:
            messages.append({"type": "message", "role": "developer", "content": system_content})
        if user_content:
            messages.append({"type": "message", "role": "user", "content": user_content})
        return messages

    @classmethod
    def _reasoning(cls, request: GenerationRequest) -> dict[str, str] | None:
        support = cls._support(request.model.model)
        if request.reasoning:
            return {"effort": request.effort}
        if support is not None and support[0] is None:
            return None
        return {"effort": "none"}

    @staticmethod
    def _text_format(request: GenerationRequest) -> dict[str, Any] | None:
        if request.output_schema is None:
            return None
        return {
            "format": {
                "type": "json_schema",
                "name": request.output_schema.__name__,
                "strict": True,
                "schema": to_strict_json_schema(request.output_schema),
            }
        }

    def _common_kwargs(self, request: GenerationRequest) -> dict[str, Any]:
        kwargs: dict[str, Any] = {
            "model": request.model.model,
            "input": self._input(request),
        }
        reasoning = self._reasoning(request)
        if reasoning is not None:
            kwargs["reasoning"] = reasoning
        if request.prompt_cache_key is not None:
            kwargs["prompt_cache_key"] = request.prompt_cache_key
        if self._supports_explicit_cache(request.model.model):
            kwargs["prompt_cache_options"] = {"mode": "explicit"}
        return kwargs

    def _generation_kwargs(self, request: GenerationRequest) -> dict[str, Any]:
        kwargs = self._common_kwargs(request)
        kwargs["max_output_tokens"] = request.output_limit
        # Send the same wire schema as token counting, without enabling SDK parsing
        # at output_text.done. The terminal event holds the final usage and status.
        text = self._text_format(request)
        if text is not None:
            kwargs["text"] = text
        return kwargs

    def preflight(self, model: str) -> None:
        response = self._invoke(
            lambda: self.client.responses.input_tokens.count(
                model=model,
                input=[{"role": "user", "content": "ping"}],
            )
        )
        input_token_count(response)

    @staticmethod
    def _refusal(response: Any) -> str | None:
        for output in getattr(response, "output", []) or []:
            for content in getattr(output, "content", []) or []:
                if getattr(content, "type", None) == "refusal":
                    return getattr(content, "refusal", None) or ""
        return None

    @staticmethod
    def _request_id(stream: Any) -> str | None:
        # The SDK sets `_request_id` only on non-streamed responses, and ResponseStream
        # exposes its HTTP response only privately.
        headers = getattr(getattr(stream, "_response", None), "headers", None)
        return None if headers is None else headers.get("x-request-id")

    @staticmethod
    def _capture_partial(parts: dict[tuple[int, int], str], event: Any) -> None:
        """Recover text on EOF, replacing each part with its latest usable snapshot."""

        def remember(index, value, *, append=False):
            if not isinstance(value, str) or not value:
                return
            if type(event.output_index) is not int or type(index) is not int:
                return
            key = event.output_index, index
            parts[key] = parts.get(key, "") + value if append else value

        def content(index, part):
            if getattr(part, "type", None) == "output_text":
                remember(index, getattr(part, "text", None))
            elif getattr(part, "type", None) == "refusal":
                remember(index, getattr(part, "refusal", None))

        if event.type in ("response.output_item.added", "response.output_item.done"):
            if getattr(event.item, "type", None) == "message":
                for index, part in enumerate(getattr(event.item, "content", None) or []):
                    content(index, part)
        elif event.type in ("response.content_part.added", "response.content_part.done"):
            content(event.content_index, event.part)
        elif event.type in ("response.output_text.delta", "response.output_text.done"):
            # The SDK provides cumulative text snapshots but incremental refusals.
            field = "snapshot" if event.type.endswith(".delta") else "text"
            remember(event.content_index, getattr(event, field, None))
        elif event.type == "response.refusal.delta":
            remember(event.content_index, getattr(event, "delta", None), append=True)
        elif event.type == "response.refusal.done":
            remember(event.content_index, getattr(event, "refusal", None))

    @staticmethod
    def _answer_text(response: Any, metadata: dict[str, Any], raw_text: str | None) -> str:
        # SDK output_text combines commentary and answers. Keep it in the receipt,
        # but only a final answer (or an unphased legacy reply) can supply evidence.
        messages = [
            item
            for item in getattr(response, "output", None) or []
            if getattr(item, "type", None) == "message"
            and getattr(item, "role", None) == "assistant"
        ]
        answers = [m for m in messages if getattr(m, "phase", None) == "final_answer"]
        if not answers:
            answers = [m for m in messages if getattr(m, "phase", None) is None]
        # The SDK exposes an absent legacy status as None, just like an explicit
        # null. Check only fields the provider actually sent.
        if any("status" in m.model_fields_set and m.status != "completed" for m in answers):
            raise ProviderStreamError(
                "OpenAI response contains an unfinished answer.",
                response_metadata=metadata,
                raw_text=raw_text,
            )
        return "".join(
            part.text
            for message in answers
            for part in getattr(message, "content", None) or []
            if getattr(part, "type", None) == "output_text"
            and isinstance(getattr(part, "text", None), str)
        )

    def generate(self, request: GenerationRequest) -> GenerationResult:
        def call():
            with (
                suppress_sdk_payload_warnings(),
                self.client.responses.stream(**self._generation_kwargs(request)) as stream,
            ):
                request_id = self._request_id(stream)
                latest = None
                parts = {}

                def partial_text():
                    return "".join(parts[key] for key in sorted(parts))

                try:
                    for event in stream:
                        if event.type in (
                            "response.completed",
                            "response.incomplete",
                            "response.failed",
                        ):
                            latest = event.response
                            if getattr(latest, "status", None) != event.type.removeprefix(
                                "response."
                            ):
                                raise RuntimeError("Inconsistent terminal status")
                            return latest, request_id, partial_text()
                        if event.type in (
                            "response.created",
                            "response.queued",
                            "response.in_progress",
                        ):
                            latest = event.response
                        else:
                            self._capture_partial(parts, event)
                    # The SDK raises RuntimeError here on an abrupt EOF.
                    return stream.get_final_response(), request_id, partial_text()
                except Exception as exc:
                    # A stream has opened. Preserve what arrived and let the user
                    # resume, even when the SDK cannot assemble a final response.
                    raise ProviderStreamError(
                        "OpenAI stream ended without a final response.",
                        response_metadata=native_response_metadata(latest, request_id=request_id),
                        raw_text=partial_text() or None,
                    ) from exc

        response, request_id, partial_text = self._invoke(call)
        metadata = native_response_metadata(response, request_id=request_id)
        try:
            final_text = getattr(response, "output_text", None)
        except TypeError as exc:
            # The SDK aggregates output_text lazily over the terminal content.
            raise ProviderStreamError(
                "OpenAI returned malformed terminal content.",
                response_metadata=metadata,
                raw_text=partial_text or None,
            ) from exc
        text = final_text or partial_text or None
        refusal = self._refusal(response)
        if refusal is not None:
            raise ProviderRefusalError(
                refusal or "OpenAI refused the request.",
                response_metadata=metadata,
                raw_text=text or refusal or None,
            )

        status = getattr(response, "status", None)
        details = getattr(response, "incomplete_details", None)
        truncated = status == "incomplete" and getattr(details, "reason", None) == (
            "max_output_tokens"
        )
        if status == "incomplete" and not truncated:
            reason = getattr(details, "reason", None) or "unknown reason"
            if reason == "content_filter":
                raise ProviderRefusalError(
                    "OpenAI stopped the response because of content filtering.",
                    response_metadata=metadata,
                    raw_text=text,
                )
            raise ProviderRequestError(
                "OpenAI response was incomplete.", response_metadata=metadata, raw_text=text
            )
        if not truncated and status != "completed":
            raise ProviderRequestError(
                "OpenAI response did not complete.", response_metadata=metadata, raw_text=text
            )
        if status == "completed" and not final_text and partial_text:
            raise ProviderStreamError(
                "OpenAI returned provisional text without a final answer.",
                response_metadata=metadata,
                raw_text=partial_text,
            )

        parsed = None
        if not truncated:
            answer = self._answer_text(response, metadata, text)
            parsed = parse_response_text(request, answer, metadata, raw_text=text)
        return GenerationResult(
            parsed=parsed,
            text=text,
            completed=status == "completed",
            truncated=truncated,
            usage=self.usage(metadata),
            response_metadata=metadata,
        )

    @staticmethod
    def usage(metadata: dict[str, Any]) -> GenerationUsage | None:
        usage = metadata.get("usage")
        if not isinstance(usage, dict):
            return None
        details = usage.get("input_tokens_details") or {}
        if not isinstance(details, dict):
            return None
        return GenerationUsage.from_counts(
            usage.get("input_tokens"),
            usage.get("output_tokens"),
            details.get("cached_tokens"),
            details.get("cache_write_tokens"),
            includes_cache=True,
        )

    def count_tokens(self, request: GenerationRequest) -> int:
        kwargs: dict[str, Any] = {
            "model": request.model.model,
            "input": self._input(request),
        }
        reasoning = self._reasoning(request)
        if reasoning is not None:
            kwargs["reasoning"] = reasoning
        text = self._text_format(request)
        if text is not None:
            kwargs["text"] = text
        response = self._invoke(lambda: self.client.responses.input_tokens.count(**kwargs))
        return input_token_count(response)

    @classmethod
    def retry_effort(cls, request: GenerationRequest) -> str | None:
        if not request.reasoning:
            # Known non-reasoning models omit the field; reasoning models receive
            # effort=none. Either way lowering the CLI effort would send the same call.
            return None
        return super().retry_effort(request)

    @classmethod
    def pricing(cls, model: str) -> Pricing | None:
        return cls._PRICING.get(model)
