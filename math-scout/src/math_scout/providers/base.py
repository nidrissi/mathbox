"""Provider-neutral request, result, capability, and error contracts."""

from __future__ import annotations

import warnings
from abc import ABC, abstractmethod
from collections.abc import Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel, ValidationError

EFFORT_LEVELS = ("low", "medium", "high", "xhigh", "max")


class ConfigurationError(Exception):
    """A problem with the input, environment, or invocation."""


@dataclass(frozen=True, order=True)
class ModelRef:
    """A model identifier together with the native API provider that serves it."""

    provider: str
    model: str

    @classmethod
    def parse(cls, value: str | ModelRef) -> ModelRef:
        if isinstance(value, cls):
            return value
        provider, separator, model = value.partition(":")
        if not separator:
            raise ConfigurationError(
                f"Invalid model {value!r}; expected PROVIDER:MODEL. "
                "Use --preset opus-sonnet, sol-luna, or astra-sol-luna for a known "
                "model combination."
            )
        provider = provider.strip().lower()
        model = model.strip()
        if not provider or not model:
            raise ConfigurationError(f"Invalid model {value!r}; expected PROVIDER:MODEL.")
        return cls(provider=provider, model=model)

    @property
    def qualified(self) -> str:
        return f"{self.provider}:{self.model}"

    def __str__(self) -> str:
        return self.qualified


@dataclass(frozen=True)
class PromptBlock:
    """One ordered text block in a generation request."""

    role: Literal["system", "user"]
    text: str
    cacheable: bool = False


@dataclass(frozen=True)
class GenerationRequest:
    """Everything a provider needs to perform one text generation."""

    model: ModelRef
    blocks: tuple[PromptBlock, ...]
    reasoning: bool
    effort: str
    output_limit: int
    output_schema: type[BaseModel] | None = None
    prompt_cache_key: str | None = None


@dataclass(frozen=True)
class GenerationUsage:
    """Total input includes both cache reads and writes for both adapters."""

    input_tokens: int | None = None
    output_tokens: int | None = None
    cached_input_tokens: int | None = None
    cache_write_input_tokens: int | None = None

    @classmethod
    def from_counts(
        cls, inputs, outputs, reads, writes, *, includes_cache: bool
    ) -> GenerationUsage | None:
        """Ignore invalid counters instead of charging an invented amount."""
        for value in (inputs, outputs, reads, writes):
            if value is not None and (type(value) is not int or value < 0):
                return None
        cached = (reads or 0) + (writes or 0)
        if inputs is not None:
            if not includes_cache:
                inputs += cached
            elif cached > inputs:
                return None
        return cls(inputs, outputs, reads, writes)


@dataclass(frozen=True)
class GenerationResult:
    """A normalized completed or truncated provider response."""

    parsed: BaseModel | None = None
    text: str | None = None
    completed: bool = True
    truncated: bool = False
    usage: GenerationUsage | None = None
    response_metadata: dict[str, Any] | None = None


@contextmanager
def suppress_sdk_payload_warnings():
    """Keep raw provider values out of warnings during SDK snapshot serialization."""
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore", message="Pydantic serializer warnings:", module=r"pydantic\.main"
        )
        yield


def native_response_metadata(
    response: BaseModel | None, *, request_id: str | None = None
) -> dict[str, Any]:
    """Keep native response fields, including future usage details, without content.

    Dumped as the SDKs' own `to_dict` does: API field names (`schema`, not pydantic's
    `schema_`), and only fields the API sent, so an absent field is not mistaken for a
    returned null. `to_dict` itself cannot exclude content, and serializing content is
    both wasted work and a source of SDK union warnings. Streamed responses carry no
    `_request_id`, so callers pass the ID from the stream's HTTP response.
    """
    if response is None:
        # A connection can close before the provider sends its first event.
        return {"request_id": request_id} if request_id else {}
    metadata = response.model_dump(
        mode="json",
        by_alias=True,
        exclude_unset=True,
        warnings=False,
        exclude={"output", "content", "parsed_output", "output_parsed", "instructions"},
    )
    # Error messages can echo credentials or manuscript text. Retain the native
    # diagnostic category, even in receipts that never reach synthesis.
    error = metadata.get("error")
    if isinstance(error, dict):
        error.pop("message", None)
    elif error is not None:
        metadata.pop("error")
    request_id = request_id or getattr(response, "_request_id", None)
    if request_id is not None:
        metadata["request_id"] = request_id
    return metadata


@dataclass(frozen=True)
class Pricing:
    """USD per million tokens. Missing metadata never prevents a request."""

    input: float
    output: float
    cache_read: float | None = None
    cache_write: float | None = None
    long_context_threshold: int | None = None
    long_context_input_multiplier: float = 1.0
    long_context_output_multiplier: float = 1.0

    def uses_long_context_pricing(self, input_tokens: int) -> bool:
        return (
            self.long_context_threshold is not None and input_tokens > self.long_context_threshold
        )

    def input_rate(self, input_tokens: int) -> float:
        multiplier = (
            self.long_context_input_multiplier
            if self.uses_long_context_pricing(input_tokens)
            else 1.0
        )
        return self.input * multiplier

    def output_rate(self, input_tokens: int) -> float:
        multiplier = (
            self.long_context_output_multiplier
            if self.uses_long_context_pricing(input_tokens)
            else 1.0
        )
        return self.output * multiplier

    def cache_read_rate(self, input_tokens: int) -> float | None:
        if self.cache_read is None:
            return None
        multiplier = (
            self.long_context_input_multiplier
            if self.uses_long_context_pricing(input_tokens)
            else 1.0
        )
        return self.cache_read * multiplier

    def cache_write_rate(self, input_tokens: int) -> float | None:
        if self.cache_write is None:
            return None
        multiplier = (
            self.long_context_input_multiplier
            if self.uses_long_context_pricing(input_tokens)
            else 1.0
        )
        return self.cache_write * multiplier

    def cost(self, usage: GenerationUsage) -> float | None:
        """Standard-rate USD for one attempt, applying the threshold to all input."""
        inputs, outputs = usage.input_tokens, usage.output_tokens
        if inputs is None or outputs is None:
            return None
        reads, writes = usage.cached_input_tokens or 0, usage.cache_write_input_tokens or 0
        plain = inputs - reads - writes
        read_rate = self.cache_read_rate(inputs)
        write_rate = self.cache_write_rate(inputs)
        if plain < 0 or (reads and read_rate is None) or (writes and write_rate is None):
            return None
        return (
            plain * self.input_rate(inputs)
            + reads * (read_rate or 0)
            + writes * (write_rate or 0)
            + outputs * self.output_rate(inputs)
        ) / 1e6


class ProviderError(Exception):
    """Base class for errors normalized across native provider SDKs."""

    def __init__(
        self,
        message: str,
        *,
        response_metadata: dict[str, Any] | None = None,
        raw_text: str | None = None,
    ):
        super().__init__(message)
        self.response_metadata = response_metadata
        self.raw_text = raw_text


class ProviderAuthenticationError(ProviderError):
    pass


class ProviderMissingCredentialsError(ProviderAuthenticationError):
    """No credential could be resolved at all, as opposed to one the API rejected."""


class ProviderPermissionError(ProviderError):
    pass


class ProviderModelError(ProviderError):
    pass


class ProviderRateLimitError(ProviderError):
    pass


class ProviderConnectionError(ProviderError):
    pass


class ProviderTimeoutError(ProviderError):
    pass


class ProviderRefusalError(ProviderError):
    pass


class ProviderServerError(ProviderError):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class ProviderRequestError(ProviderError):
    pass


class ProviderStreamError(ProviderRequestError):
    """The stream ended without a reliable final response or usage record."""


class ProviderEmptyOutputError(ProviderError):
    pass


def input_token_count(response: Any) -> int:
    count = getattr(response, "input_tokens", None)
    if type(count) is not int or count < 0:
        raise ProviderRequestError("Provider did not return a valid input token count.")
    return count


def parse_response_text(
    request: GenerationRequest,
    text: str | None,
    metadata: dict[str, Any],
    *,
    raw_text: str | None = None,
) -> BaseModel | None:
    """Parse only after preserving the terminal response and checking truncation."""
    if raw_text is None:
        raw_text = text
    # SDK streams construct response objects without validating every field.
    # Missing attribution stays unknown, but malformed values cannot be copied
    # into coverage or credited as an actual execution setting.
    model = metadata.get("model")
    reasoning = metadata.get("reasoning")
    effort = reasoning.get("effort") if isinstance(reasoning, dict) else None
    if (
        (reasoning is not None and not isinstance(reasoning, dict))
        or (model is not None and (not isinstance(model, str) or not model.isprintable()))
        or (
            effort is not None
            and (not isinstance(effort, str) or not effort.strip() or not effort.isprintable())
        )
    ):
        raise ProviderRequestError(
            "Provider returned invalid model or reasoning metadata.",
            response_metadata=metadata,
            raw_text=raw_text,
        )
    if not text:
        raise ProviderEmptyOutputError(
            "Provider returned no answer text.", response_metadata=metadata, raw_text=raw_text
        )
    if request.output_schema is None:
        return None
    try:
        return request.output_schema.model_validate_json(text)
    except ValidationError as exc:
        raise ProviderEmptyOutputError(
            "Provider returned structured output that does not match the schema.",
            response_metadata=metadata,
            raw_text=raw_text,
        ) from exc


FATAL_PROVIDER_ERRORS = (
    ProviderAuthenticationError,
    ProviderPermissionError,
    ProviderModelError,
)

TRANSIENT_PROVIDER_ERRORS = (
    ProviderRateLimitError,
    ProviderConnectionError,
    ProviderTimeoutError,
    ProviderServerError,
)


def next_lower_effort(effort: str) -> str | None:
    """Return the next application effort level down, if there is one."""
    index = EFFORT_LEVELS.index(effort)
    return EFFORT_LEVELS[index - 1] if index > 0 else None


class Provider(ABC):
    """Native-provider adapter used by the provider-neutral orchestration."""

    name: str
    display_name: str
    credentials_help: str
    models_url: str
    _CAPABILITIES: Mapping[str, object] = {}

    @classmethod
    @abstractmethod
    def validate_request(
        cls, model: str, *, reasoning: bool, effort: str, output_limit: int
    ) -> None:
        """Reject a known-incompatible request before any paid generation."""

    @abstractmethod
    def preflight(self, model: str) -> None:
        """Verify credentials and model access without generating output."""

    @abstractmethod
    def generate(self, request: GenerationRequest) -> GenerationResult:
        """Stream one structured or text response and return its final result."""

    @abstractmethod
    def count_tokens(self, request: GenerationRequest) -> int:
        """Return the provider's exact input-token count for *request*."""

    @staticmethod
    def usage(metadata: dict[str, Any]) -> GenerationUsage | None:
        """Convert native metadata from a return or a recorded failure to counters."""
        return None

    @classmethod
    def retry_effort(cls, request: GenerationRequest) -> str | None:
        """Find the nearest lower supported effort, skipping holes in the model table."""
        if request.model.model not in cls._CAPABILITIES:
            # Unknown models may be used, but have no confirmed fallback settings.
            return None
        candidate = next_lower_effort(request.effort)
        while candidate is not None:
            try:
                cls.validate_request(
                    request.model.model,
                    reasoning=request.reasoning,
                    effort=candidate,
                    output_limit=request.output_limit,
                )
            except ConfigurationError:
                candidate = next_lower_effort(candidate)
                continue
            return candidate
        return None

    @classmethod
    @abstractmethod
    def pricing(cls, model: str) -> Pricing | None:
        """Return trustworthy current pricing metadata when it is known."""
