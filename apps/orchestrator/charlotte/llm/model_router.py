from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from time import sleep
from typing import Any

from sqlalchemy.orm import Session

from charlotte.config.settings import Settings
from charlotte.llm.openrouter import ChatCompletionResult, OpenRouterClient, OpenRouterProviderError
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import EventType, ModelCall, ModelCallStatus, Run


@dataclass(slots=True)
class RoutedChatResult:
    model_call_id: str
    content: str
    model: str
    input_tokens: int | None
    output_tokens: int | None
    cost: Decimal | None
    latency_ms: int


@dataclass(slots=True)
class ModelCandidate:
    model: str
    provider: dict[str, Any] | None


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
        goal_id: str | None = None,
        workflow_action_id: str | None = None,
        work_session_id: str | None = None,
        context_pack_id: str | None = None,
        agent_id: str,
        agent_session_id: str,
        role: str,
        messages: list[dict[str, Any]],
        response_format: dict[str, Any] | None = None,
        plugins: list[dict[str, Any]] | None = None,
        structured_outputs: bool | None = None,
        force_primary_model: str | None = None,
        force_fallback_model: str | None = None,
        force_allow_fallback: bool | None = None,
    ) -> RoutedChatResult:
        routes = self.settings.models_config.get("routes", {})
        route = dict(routes.get(role) or {})
        agents = self.settings.agents_config.get("agents", {})
        agent_config = agents.get(role)
        if not route or not agent_config:
            raise RuntimeError(f"Model route or agent config not declared for role {role}.")
        if not agent_config.get("enabled", False):
            raise RuntimeError(f"Agent role {role} is disabled.")

        run = self.session.get(Run, run_id)
        run_override = self._load_run_override(run=run, role=role)
        if run_override:
            route.update(run_override)

        primary_model = str(
            force_primary_model or route.get("primary") or route.get("primary_model") or self.settings.openrouter_default_model
        ).strip()
        fallback_model = str(force_fallback_model or route.get("fallback") or route.get("fallback_model") or "").strip() or None
        if not primary_model:
            raise RuntimeError(f"No OpenRouter primary model configured for role {role}.")
        primary_provider = self._provider_preferences(route.get("provider"))

        retry_policy = route.get("retry_policy") or {}
        allow_fallback = (
            bool(force_allow_fallback)
            if force_allow_fallback is not None
            else bool(retry_policy.get("allow_fallback", bool(fallback_model)))
        )
        retriable_status_codes = {
            int(code)
            for code in retry_policy.get("retriable_status_codes", [408, 409, 425, 429, 500, 502, 503, 504])
        }
        max_attempts_per_model = max(1, int(retry_policy.get("max_attempts_per_model", 1)))
        backoff_ms = max(0, int(retry_policy.get("backoff_ms", 0)))
        timeout_seconds = int(route.get("timeout_seconds", 45))
        max_tokens = int(route.get("max_tokens", 500))
        temperature = float(route.get("temperature", 0.2))
        candidate_models = self._build_candidate_models(
            primary_model=primary_model,
            primary_provider=primary_provider,
            fallback_model=fallback_model,
            route=route,
            allow_fallback=allow_fallback,
        )

        last_error: OpenRouterProviderError | None = None
        global_attempt = 0
        for candidate_index, candidate in enumerate(candidate_models, start=1):
            model = candidate.model
            fallback_used = candidate_index > 1
            fallback_reason = last_error.payload if fallback_used and last_error is not None else None
            for model_attempt in range(1, max_attempts_per_model + 1):
                global_attempt += 1
                self.event_store.append_event(
                    run_id=run_id,
                    source_type="model_router",
                    source_id=agent_session_id,
                    event_type=EventType.MODEL_ROUTED,
                    summary=f"Model routed for {role}.",
                    payload={
                        "run_id": run_id,
                        "goal_id": goal_id,
                        "workflow_action_id": workflow_action_id,
                        "work_session_id": work_session_id,
                        "agent_session_id": agent_session_id,
                        "context_pack_id": context_pack_id,
                        "agent_id": agent_id,
                        "role": role,
                        "primary_model": primary_model,
                        "chosen_model": model,
                        "fallback_model": fallback_model,
                        "fallback_used": fallback_used,
                        "fallback_reason": fallback_reason,
                        "attempt_number": global_attempt,
                        "model_attempt_number": model_attempt,
                        "run_config_override": run_override,
                        "provider": candidate.provider,
                    },
                )

                model_call = self._create_model_call(
                    run_id=run_id,
                    goal_id=goal_id,
                    workflow_action_id=workflow_action_id,
                    work_session_id=work_session_id,
                    context_pack_id=context_pack_id,
                    agent_session_id=agent_session_id,
                    role=role,
                    model=model,
                    timeout_seconds=timeout_seconds,
                    message_count=len(messages),
                    attempt_number=global_attempt,
                    model_attempt_number=model_attempt,
                    fallback_used=fallback_used,
                    primary_model=primary_model,
                    fallback_model=fallback_model,
                    run_config_override=run_override,
                    provider=candidate.provider,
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
                        "role": role,
                        "attempt_number": global_attempt,
                        "model_attempt_number": model_attempt,
                        "fallback_used": fallback_used,
                        "provider_preferences": candidate.provider,
                    },
                )

                try:
                    result = self.client.chat_completion(
                        model=model,
                        messages=messages,
                        temperature=temperature,
                        max_tokens=max_tokens,
                        timeout_seconds=timeout_seconds,
                        response_format=response_format,
                        plugins=plugins,
                        structured_outputs=structured_outputs,
                        provider=candidate.provider,
                    )
                except OpenRouterProviderError as exc:
                    retriable = self._should_retry_with_fallback(exc, retriable_status_codes=retriable_status_codes)
                    retry_same_model = retriable and model_attempt < max_attempts_per_model
                    fallback_after_retry = retriable and not retry_same_model and candidate_index < len(candidate_models)
                    model_call.status = ModelCallStatus.FAILED
                    model_call.latency_ms = exc.latency_ms
                    model_call.params = {
                        **model_call.params,
                        "error": exc.payload,
                        "retry_same_model": retry_same_model,
                        "fallback_triggered": fallback_after_retry,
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
                            "attempt_number": global_attempt,
                            "model_attempt_number": model_attempt,
                            "retry_same_model": retry_same_model,
                            "fallback_triggered": fallback_after_retry,
                            "fallback_reason": exc.payload if fallback_after_retry else None,
                        },
                    )
                    if retry_same_model:
                        if backoff_ms > 0:
                            sleep((backoff_ms * model_attempt) / 1000)
                        last_error = exc
                        continue
                    if fallback_after_retry:
                        last_error = exc
                        break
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
                        "retry_same_model": False,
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
                            "attempt_number": global_attempt,
                            "model_attempt_number": model_attempt,
                            "retry_same_model": False,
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
                    cost=result.cost,
                    latency_ms=result.latency_ms,
                )

        if last_error is not None:
            raise last_error
        raise RuntimeError(f"Model Router could not produce a model call for role {role}.")

    def _create_model_call(
        self,
        *,
        run_id: str,
        goal_id: str | None,
        workflow_action_id: str | None,
        work_session_id: str | None,
        context_pack_id: str | None,
        agent_session_id: str,
        role: str,
        model: str,
        timeout_seconds: int,
        message_count: int,
        attempt_number: int,
        model_attempt_number: int,
        fallback_used: bool,
        primary_model: str,
        fallback_model: str | None,
        run_config_override: dict[str, Any] | None,
        provider: dict[str, Any] | None,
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
                "goal_id": goal_id,
                "workflow_action_id": workflow_action_id,
                "work_session_id": work_session_id,
                "context_pack_id": context_pack_id,
                "attempt_number": attempt_number,
                "model_attempt_number": model_attempt_number,
                "timeout_seconds": timeout_seconds,
                "message_count": message_count,
                "run_config_override": run_config_override,
                "provider_preferences": provider,
            },
            status=ModelCallStatus.PENDING,
        )
        self.session.add(model_call)
        self.session.flush()
        return model_call

    def _should_retry_with_fallback(
        self,
        exc: OpenRouterProviderError,
        *,
        retriable_status_codes: set[int],
    ) -> bool:
        status_code = exc.payload.get("status_code")
        if status_code is None:
            return True
        return int(status_code) in retriable_status_codes

    def _finalize_successful_call(
        self, *, model_call: ModelCall, result: ChatCompletionResult, run_id: str
    ) -> None:
        model_call.status = ModelCallStatus.COMPLETED
        model_call.input_tokens = result.input_tokens
        model_call.output_tokens = result.output_tokens
        model_call.cost_estimate = result.cost
        model_call.latency_ms = result.latency_ms
        model_call.response_text = result.content
        model_call.params = {
            **model_call.params,
            "response_model": result.model,
            "response_cost": str(result.cost) if result.cost is not None else None,
        }
        self.event_store.append_event(
            run_id=run_id,
            source_type="model_router",
            source_id=model_call.id,
            event_type=EventType.MODEL_CALL_COMPLETED,
            summary="OpenRouter model call completed.",
            payload={
                "model_call_id": model_call.id,
                "role": model_call.params.get("role"),
                "input_tokens": result.input_tokens,
                "output_tokens": result.output_tokens,
                "cost_estimate": float(result.cost) if result.cost is not None else None,
                "latency_ms": result.latency_ms,
                "attempt_number": model_call.params.get("attempt_number"),
                "fallback_used": model_call.params.get("fallback_used", False),
            },
        )

    def _load_run_override(self, *, run: Run | None, role: str) -> dict[str, Any] | None:
        if run is None or not isinstance(run.config, dict):
            return None
        models_override = run.config.get("models")
        if isinstance(models_override, dict):
            payload = models_override.get(role)
            if isinstance(payload, dict):
                return payload
        role_override = run.config.get("model_overrides")
        if isinstance(role_override, dict):
            payload = role_override.get(role)
            if isinstance(payload, dict):
                return payload
        return None

    def _build_candidate_models(
        self,
        *,
        primary_model: str,
        primary_provider: dict[str, Any] | None,
        fallback_model: str | None,
        route: dict[str, Any],
        allow_fallback: bool,
    ) -> list[ModelCandidate]:
        candidates = [ModelCandidate(model=primary_model, provider=primary_provider)]
        if not allow_fallback:
            return candidates

        if fallback_model and fallback_model != primary_model:
            candidates.append(
                ModelCandidate(
                    model=fallback_model,
                    provider=self._provider_preferences(route.get("fallback_provider")),
                )
            )

        raw_fallbacks = route.get("fallbacks")
        if not isinstance(raw_fallbacks, list):
            return candidates

        for item in raw_fallbacks:
            if isinstance(item, str):
                model = item.strip()
                provider = None
            elif isinstance(item, dict):
                model = str(item.get("model") or "").strip()
                provider = self._provider_preferences(item.get("provider"))
            else:
                continue
            if not model:
                continue
            if any(candidate.model == model and candidate.provider == provider for candidate in candidates):
                continue
            candidates.append(ModelCandidate(model=model, provider=provider))
        return candidates

    def _provider_preferences(self, value: Any) -> dict[str, Any] | None:
        if not isinstance(value, dict):
            return None
        return {key: item for key, item in value.items() if item is not None}
