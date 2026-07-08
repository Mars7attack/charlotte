from __future__ import annotations

from typing import Any

import pytest

from charlotte.llm.openrouter import OpenRouterClient, OpenRouterProviderError


class FakeSettings:
    openrouter_api_key = "test-key"
    openrouter_base_url = "https://openrouter.test"

    def require_openrouter_api_key(self) -> None:
        return None


class SlowChunkResponse:
    is_error = False
    status_code = 200

    def iter_bytes(self):
        yield b'{"choices":[{"message":{"content":"partial"}}],'
        yield b'"usage":{}}'


class SlowChunkStream:
    def __enter__(self) -> SlowChunkResponse:
        return SlowChunkResponse()

    def __exit__(self, *args: object) -> None:
        return None


class FakeHttpxClient:
    seen_timeout: Any = None

    def __init__(self, **kwargs: object) -> None:
        self.__class__.seen_timeout = kwargs.get("timeout")

    def __enter__(self) -> "FakeHttpxClient":
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def stream(self, *_: object, **__: object) -> SlowChunkStream:
        return SlowChunkStream()


def test_openrouter_client_enforces_total_deadline_for_chunked_response(monkeypatch) -> None:
    ticks = iter([100.0, 100.5, 101.5])
    monkeypatch.setattr("charlotte.llm.openrouter.perf_counter", lambda: next(ticks))
    monkeypatch.setattr("charlotte.llm.openrouter.httpx.Client", FakeHttpxClient)

    client = OpenRouterClient(FakeSettings())  # type: ignore[arg-type]

    with pytest.raises(OpenRouterProviderError) as exc_info:
        client.chat_completion(
            model="openai/gpt-oss-120b",
            messages=[{"role": "user", "content": "hello"}],
            temperature=0.1,
            max_tokens=20,
            timeout_seconds=1,
        )

    assert exc_info.value.payload["error_type"] == "OpenRouterTimeout"
    assert exc_info.value.payload["timeout_seconds"] == 1
    assert exc_info.value.latency_ms == 1500
    assert FakeHttpxClient.seen_timeout.read == 1
