"""Calls an LLM provider through its OpenAI-compatible chat completions API.

Kept deliberately small: one request, no retries, no fallback, no logging.
Those belong to the caller, which gets everything it needs back:
    success      -> LLMResponse                     (LogStatus.SUCCEEDED)
    LLMTimeout   -> our timeout expired             (LogStatus.TIMEOUT)
    LLMError     -> provider error, see http_status (LogStatus.FAILED)
"""

import time
from dataclasses import dataclass

import requests

from app.models import Provider


@dataclass
class LLMResponse:
    content: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms: int
    http_status: int


class LLMError(Exception):
    """The provider answered with an error, or the request could not be made."""

    def __init__(self, message: str, http_status: int | None = None, latency_ms: int | None = None):
        super().__init__(message)
        self.http_status = http_status
        self.latency_ms = latency_ms


class LLMTimeout(LLMError):
    """The provider did not answer within our timeout."""


def chat_completion(
    provider: Provider,
    messages: list[dict],
    *,
    timeout: float,
    max_tokens: int | None = None,
) -> LLMResponse:
    """Send `messages` ([{"role": "user", "content": "..."}]) to `provider`.

    `timeout` is in seconds (preferences.time_limit); `max_tokens` caps the
    reply (preferences.max_cost_estimation).
    """
    body = {"model": provider.model, "messages": messages}
    if max_tokens is not None:
        body["max_tokens"] = max_tokens

    started = time.monotonic()
    elapsed_ms = lambda: int((time.monotonic() - started) * 1000)  # noqa: E731
    try:
        response = requests.post(
            f"{provider.base_url.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {provider.get_api_key()}"},
            json=body,
            timeout=timeout,
        )
    except requests.Timeout as exc:
        raise LLMTimeout(f"{provider.name} timed out after {timeout}s", latency_ms=elapsed_ms()) from exc
    except requests.RequestException as exc:
        raise LLMError(f"{provider.name} request failed: {exc}", latency_ms=elapsed_ms()) from exc
    latency_ms = elapsed_ms()

    if not response.ok:
        raise LLMError(
            f"{provider.name} returned {response.status_code}: {response.text[:500]}",
            http_status=response.status_code,
            latency_ms=latency_ms,
        )

    try:
        data = response.json()
        content = data["choices"][0]["message"]["content"] or ""
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise LLMError(
            f"{provider.name} returned an unexpected response: {response.text[:500]}",
            http_status=response.status_code,
            latency_ms=latency_ms,
        ) from exc

    usage = data.get("usage") or {}
    return LLMResponse(
        content=content,
        prompt_tokens=usage.get("prompt_tokens", 0),
        completion_tokens=usage.get("completion_tokens", 0),
        latency_ms=latency_ms,
        http_status=response.status_code,
    )
