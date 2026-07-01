from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from charlotte.config.settings import Settings
from charlotte.llm.openrouter import ChatCompletionResult, OpenRouterClient, OpenRouterProviderError
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import EventType, ModelCall, ModelCallStatus


@dataclass(slots=True)
class RoutedChatResult:
    model_call_id: str
    content: str
    model: str
    input_tokens: int | None
    output_tokens: int | None
    latency_ms: int


class ModelRouter:
    def __init__(
        self,
        *,
        session: Session,
        settings: Settings,
        event_store: EventStore,
        client: OpenRouterClient,
    ) -> None:
        self.session = session
        self.settings = settings
        self.event_store = event_store
        self.client = client

    def chat_for_agent(
        self,
        *,
        run_id: str,
        agent_id: str,
        agent_session_id: str,
        role: str,
        messages: list[dict[str, Any]],
    ) -> RoutedChatResult:
        routes = self.settings.models_config.get("routes", {})
        route = routes.get(role)
        agents = self.settings.agents_config.get("agents", {})
        agent_config = agents.get(role)
        if not route or not agent_config:
            raise RuntimeError(f"Model route or agent config not declared for role {role}.")
        if not agent_config.get("enabled", False):
            raise RuntimeError(f"Agent role {role} is disabled for Phase 01.")

        primary_model = str(route.get("primary_model") or self.settings.openrouter_default_model).strip()
        fallback_model = str(route.get("fallback_model") or "").strip() or None
        if not primary_model:
            raise RuntimeError(f"No OpenRouter primary model configured for role {role}.")

        timeout_seconds = int(route.get("timeout_seconds", 45))
        max_tokens = int(route.get("max_tokens", 500))
        temperature = float(route.get("temperature", 0.2))
        candidate_models = [primary_model]
        if fallback_model and fallback_model != primary_model:
            candidate_models.append(fallback_model)

        last_error: OpenRouterProviderError | None = None
        for attempt_number, model in enumerate(candidate_models, start=1):
            fallback_used = attempt_number > 1
            self.event_store.append_event(
                run_id=run_id,
                source_type="model_router",
                source_id=agent_session_id,
                event_type=EventType.MODEL_ROUTED,
                summary=f"Model routed for {role}.",
                payload={
                    "agent_id": agent_id,
                    "agent_session_id": agent_session_id,
                    "role": role,
                    "model": model,
                    "primary_model": primary_model,
                    "fallback_model": fallback_model,
                    "fallback_used": fallback_used,
                    "attempt_number": attempt_number,
                },
            )

            model_call = self._create_model_call(
                run_id=run_id,
                agent_session_id=agent_session_id,
                role=role,
                model=model,
                timeout_seconds=timeout_seconds,
                message_count=len(messages),
                attempt_number=attempt_number,
                fallback_used=fallback_used,
                primary_model=primary_model,
                fallback_model=fallback_model,
            )

            self.event_store.append_event(
                run_id=run_id,
                source_type="model_router",
                source_id=model_call.id,
                event_type=EventType.MODEL_CALL_STARTED,
                summary="OpenRouter model call started.",
                payload={
                    "model_call_id": model_call.id,
                    "provider": "openrouter",
                    "model": model,
                    "attempt_number": attempt_number,
                    "fallback_used": fallback_used,
                },
            )

            try:
                result = self.client.chat_completion(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    timeout_seconds=timeout_seconds,
                )
            except OpenRouterProviderError as exc:
                should_retry = attempt_number < len(candidate_models) and self._should_retry_with_fallback(exc)
                model_call.status = ModelCallStatus.FAILED
                model_call.latency_ms = exc.latency_ms
                model_call.params = {
                    **model_call.params,
                    "error": exc.payload,
                    "fallback_triggered": should_retry,
                }
                self.event_store.append_event(
                    run_id=run_id,
                    source_type="model_router",
                    source_id=model_call.id,
                    event_type=EventType.MODEL_CALL_FAILED,
                    summary="OpenRouter model call failed.",
                    payload={
                        "model_call_id": model_call.id,
                        "error": exc.payload,
                        "latency_ms": exc.latency_ms,
                        "attempt_number": attempt_number,
                        "fallback_triggered": should_retry,
                    },
                )
                if should_retry:
                    last_error = exc
                    continue
                raise
            except Exception as exc:
                payload = {
                    "error_type": exc.__class__.__name__,
                    "message": str(exc),
                }
                model_call.status = ModelCallStatus.FAILED
                model_call.params = {
                    **model_call.params,
                    "error": payload,
                    "fallback_triggered": False,
                }
                self.event_store.append_event(
                    run_id=run_id,
                    source_type="model_router",
                    source_id=model_call.id,
                    event_type=EventType.MODEL_CALL_FAILED,
                    summary="OpenRouter model call failed before provider response.",
                    payload={
                        "model_call_id": model_call.id,
                        "error": payload,
                        "latency_ms": None,
                        "attempt_number": attempt_number,
                        "fallback_triggered": False,
                    },
                )
                raise OpenRouterProviderError(
                    "OpenRouter model call failed before provider response.",
                    payload=payload,
                    latency_ms=None,
                ) from exc

            self._finalize_successful_call(model_call=model_call, result=result, run_id=run_id)
            return RoutedChatResult(
                model_call_id=model_call.id,
                content=result.content,
                model=result.model,
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                latency_ms=result.latency_ms,
            )

        if last_error is not None:
            raise last_error
        raise RuntimeError(f"Model Router could not produce a model call for role {role}.")

    def _create_model_call(
        self,
        *,
        run_id: str,
        agent_session_id: str,
        role: str,
        model: str,
        timeout_seconds: int,
        message_count: int,
        attempt_number: int,
        fallback_used: bool,
        primary_model: str,
        fallback_model: str | None,
    ) -> ModelCall:
        model_call = ModelCall(
            run_id=run_id,
            agent_session_id=agent_session_id,
            provider="openrouter",
            model=model,
            params={
                "role": role,
                "route": role,
                "model": model,
                "primary_model": primary_model,
                "fallback_model": fallback_model,
                "fallback_used": fallback_used,
                "attempt_number": attempt_number,
                "timeout_seconds": timeout_seconds,
                "message_count": message_count,
            },
            status=ModelCallStatus.PENDING,
        )
        self.session.add(model_call)
        self.session.flush()
        return model_call

    def _should_retry_with_fallback(self, exc: OpenRouterProviderError) -> bool:
        status_code = exc.payload.get("status_code")
        if status_code is None:
            return True
        if status_code in {408, 409, 425, 429}:
            return True
        return 500 <= int(status_code) < 600

    def _finalize_successful_call(
        self, *, model_call: ModelCall, result: ChatCompletionResult, run_id: str
    ) -> None:
        model_call.status = ModelCallStatus.COMPLETED
        model_call.input_tokens = result.input_tokens
        model_call.output_tokens = result.output_tokens
        model_call.latency_ms = result.latency_ms
        model_call.response_text = result.content
        model_call.params = {
            **model_call.params,
            "response_model": result.model,
        }
        self.event_store.append_event(
            run_id=run_id,
            source_type="model_router",
            source_id=model_call.id,
            event_type=EventType.MODEL_CALL_COMPLETED,
            summary="OpenRouter model call completed.",
            payload={
                "model_call_id": model_call.id,
                "input_tokens": result.input_tokens,
                "output_tokens": result.output_tokens,
                "latency_ms": result.latency_ms,
                "attempt_number": model_call.params.get("attempt_number"),
                "fallback_used": model_call.params.get("fallback_used", False),
            },
        )
