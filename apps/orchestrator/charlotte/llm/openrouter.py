from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
import json
from time import perf_counter
from typing import Any

import httpx

from charlotte.config.settings import Settings


class OpenRouterProviderError(RuntimeError):
    def __init__(self, message: str, *, payload: dict[str, Any], latency_ms: int | None) -> None:
        super().__init__(message)
        self.payload = payload
        self.latency_ms = latency_ms


@dataclass(slots=True)
class ChatCompletionResult:
    model: str
    content: str
    input_tokens: int | None
    output_tokens: int | None
    cost: Decimal | None
    latency_ms: int
    payload: dict[str, Any]


class OpenRouterClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def chat_completion(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        temperature: float,
        max_tokens: int,
        timeout_seconds: int,
        response_format: dict[str, Any] | None = None,
        plugins: list[dict[str, Any]] | None = None,
        structured_outputs: bool | None = None,
        provider: dict[str, Any] | None = None,
    ) -> ChatCompletionResult:
        self.settings.require_openrouter_api_key()

        request_payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if response_format is not None:
            request_payload["response_format"] = response_format
        if plugins:
            request_payload["plugins"] = plugins
        if structured_outputs is not None:
            request_payload["structured_outputs"] = structured_outputs
        if provider is not None:
            request_payload["provider"] = provider

        started = perf_counter()
        try:
            with httpx.Client(
                base_url=self.settings.openrouter_base_url,
                timeout=self._http_timeout(timeout_seconds),
                headers={
                    "Authorization": f"Bearer {self.settings.openrouter_api_key}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "https://charlotte.local",
                    "X-Title": "Charlotte Phase 01",
                },
            ) as client:
                with client.stream("POST", "/chat/completions", json=request_payload) as response:
                    body = self._read_response_body(
                        response=response,
                        started=started,
                        timeout_seconds=timeout_seconds,
                    )
                    if response.is_error:
                        self._raise_status_error(response=response, body=body, started=started)
                    payload = self._decode_json_body(body=body, started=started)
        except OpenRouterProviderError:
            raise
        except httpx.HTTPError as exc:
            latency_ms = int((perf_counter() - started) * 1000)
            payload = {
                "error_type": exc.__class__.__name__,
                "message": str(exc),
            }
            if isinstance(exc, httpx.HTTPStatusError):
                payload["status_code"] = exc.response.status_code
                try:
                    payload["provider_payload"] = exc.response.json()
                except ValueError:
                    payload["provider_payload"] = exc.response.text[:1000]
            raise OpenRouterProviderError(
                "OpenRouter chat completion failed.",
                payload=payload,
                latency_ms=latency_ms,
            ) from exc

        latency_ms = int((perf_counter() - started) * 1000)
        choice = (payload.get("choices") or [{}])[0]
        message = choice.get("message") or {}
        content = message.get("content", "")
        if isinstance(content, list):
            content = "\n".join(part.get("text", "") for part in content if isinstance(part, dict))

        usage = payload.get("usage") or {}
        cost_value = usage.get("cost")
        if cost_value is None:
            cost_details = usage.get("cost_details") or {}
            cost_value = cost_details.get("upstream_inference_cost")
        return ChatCompletionResult(
            model=payload.get("model", model),
            content=str(content).strip(),
            input_tokens=usage.get("prompt_tokens"),
            output_tokens=usage.get("completion_tokens"),
            cost=Decimal(str(cost_value)) if cost_value is not None else None,
            latency_ms=latency_ms,
            payload=payload,
        )

    def _http_timeout(self, timeout_seconds: int) -> httpx.Timeout:
        timeout = max(1.0, float(timeout_seconds))
        short_phase_timeout = min(10.0, timeout)
        return httpx.Timeout(
            timeout=timeout,
            connect=short_phase_timeout,
            write=short_phase_timeout,
            pool=short_phase_timeout,
            read=timeout,
        )

    def _read_response_body(
        self,
        *,
        response: httpx.Response,
        started: float,
        timeout_seconds: int,
    ) -> bytes:
        chunks: list[bytes] = []
        for chunk in response.iter_bytes():
            if chunk:
                chunks.append(chunk)
            elapsed_seconds = perf_counter() - started
            if elapsed_seconds > timeout_seconds:
                raise OpenRouterProviderError(
                    "OpenRouter chat completion exceeded the route timeout.",
                    payload={
                        "error_type": "OpenRouterTimeout",
                        "message": "OpenRouter response body exceeded the configured route timeout.",
                        "timeout_seconds": timeout_seconds,
                    },
                    latency_ms=int(elapsed_seconds * 1000),
                )
        return b"".join(chunks)

    def _decode_json_body(self, *, body: bytes, started: float) -> dict[str, Any]:
        try:
            payload = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            latency_ms = int((perf_counter() - started) * 1000)
            raise OpenRouterProviderError(
                "OpenRouter returned an invalid JSON response.",
                payload={
                    "error_type": exc.__class__.__name__,
                    "message": str(exc),
                    "body_preview": body[:1000].decode("utf-8", errors="replace"),
                },
                latency_ms=latency_ms,
            ) from exc
        if not isinstance(payload, dict):
            latency_ms = int((perf_counter() - started) * 1000)
            raise OpenRouterProviderError(
                "OpenRouter returned an invalid JSON response.",
                payload={
                    "error_type": "InvalidJSONPayload",
                    "message": "OpenRouter response JSON was not an object.",
                    "body_preview": body[:1000].decode("utf-8", errors="replace"),
                },
                latency_ms=latency_ms,
            )
        return payload

    def _raise_status_error(self, *, response: httpx.Response, body: bytes, started: float) -> None:
        latency_ms = int((perf_counter() - started) * 1000)
        try:
            provider_payload: Any = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            provider_payload = body[:1000].decode("utf-8", errors="replace")
        raise OpenRouterProviderError(
            "OpenRouter chat completion failed.",
            payload={
                "error_type": "HTTPStatusError",
                "message": f"OpenRouter returned HTTP {response.status_code}.",
                "status_code": response.status_code,
                "provider_payload": provider_payload,
            },
            latency_ms=latency_ms,
        )
