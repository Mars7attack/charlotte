from __future__ import annotations

import pytest

from charlotte.agents.project_director import ensure_project_director_agent
from charlotte.config.settings import get_settings
from charlotte.llm.model_router import ModelRouter
from charlotte.llm.openrouter import ChatCompletionResult, OpenRouterProviderError
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import AgentSession, AgentSessionStatus, ModelCallStatus, Run, RunStatus


class SuccessfulClient:
    def __init__(self) -> None:
        self.seen_models: list[str] = []

    def chat_completion(self, **_: object) -> ChatCompletionResult:
        model = str(_.get("model"))
        self.seen_models.append(model)
        return ChatCompletionResult(
            model=f"{model}-resolved",
            content="Summary\n- one\n- two\n- three",
            input_tokens=120,
            output_tokens=60,
            latency_ms=321,
            payload={},
        )


class FailingClient:
    def __init__(self, *, status_code: int = 429) -> None:
        self.status_code = status_code
        self.seen_models: list[str] = []

    def chat_completion(self, **_: object) -> ChatCompletionResult:
        self.seen_models.append(str(_.get("model")))
        raise OpenRouterProviderError(
            "boom",
            payload={"message": "boom", "status_code": self.status_code},
            latency_ms=123,
        )


class RetryThenSuccessClient:
    def __init__(self) -> None:
        self.seen_models: list[str] = []

    def chat_completion(self, **kwargs: object) -> ChatCompletionResult:
        model = str(kwargs.get("model"))
        self.seen_models.append(model)
        if len(self.seen_models) <= 2:
            raise OpenRouterProviderError(
                "rate limited",
                payload={"message": "rate limited", "status_code": 429},
                latency_ms=50,
            )
        return ChatCompletionResult(
            model=f"{model}-resolved",
            content="Summary\n- fallback worked",
            input_tokens=111,
            output_tokens=44,
            latency_ms=222,
            payload={},
        )


class RetrySameModelThenSuccessClient:
    def __init__(self) -> None:
        self.seen_models: list[str] = []

    def chat_completion(self, **kwargs: object) -> ChatCompletionResult:
        model = str(kwargs.get("model"))
        self.seen_models.append(model)
        if len(self.seen_models) == 1:
            raise OpenRouterProviderError(
                "rate limited",
                payload={"message": "rate limited", "status_code": 429},
                latency_ms=50,
            )
        return ChatCompletionResult(
            model=f"{model}-resolved",
            content="Summary\n- retry on same model worked",
            input_tokens=111,
            output_tokens=44,
            latency_ms=222,
            payload={},
        )


class RuntimeFailingClient:
    def chat_completion(self, **_: object) -> ChatCompletionResult:
        raise RuntimeError("OPENROUTER_API_KEY is required for live OpenRouter calls.")


def create_session_stack(db_session):
    settings = get_settings()
    run = Run(
        title="Smoke Charlotte",
        initial_prompt="Creer un mini-SaaS pour transformer des cours.",
        mode="lab",
        status=RunStatus.RUNNING,
        global_goal="Bootstrap observable run",
        config={},
    )
    db_session.add(run)
    db_session.flush()
    agent = ensure_project_director_agent(db_session, settings)
    agent_session = AgentSession(
        run_id=run.id,
        agent_id=agent.id,
        status=AgentSessionStatus.RUNNING,
    )
    db_session.add(agent_session)
    db_session.commit()
    return settings, run, agent, agent_session


def test_model_router_persists_successful_call(db_session) -> None:
    settings, run, agent, agent_session = create_session_stack(db_session)
    client = SuccessfulClient()
    router = ModelRouter(
        session=db_session,
        settings=settings,
        event_store=EventStore(db_session),
        client=client,
    )

    result = router.chat_for_agent(
        run_id=run.id,
        agent_id=agent.id,
        agent_session_id=agent_session.id,
        role="project_director",
        messages=[{"role": "user", "content": "hello"}],
    )
    db_session.commit()

    assert result.model_call_id
    route = settings.models_config["routes"]["project_director"]
    assert client.seen_models == [route.get("primary") or route.get("primary_model")]
    assert db_session.get(type(run).model_calls.property.mapper.class_, result.model_call_id).status == ModelCallStatus.COMPLETED


def test_model_router_persists_failed_call(db_session) -> None:
    settings, run, agent, agent_session = create_session_stack(db_session)
    client = FailingClient(status_code=401)
    router = ModelRouter(
        session=db_session,
        settings=settings,
        event_store=EventStore(db_session),
        client=client,
    )

    with pytest.raises(OpenRouterProviderError):
        router.chat_for_agent(
            run_id=run.id,
            agent_id=agent.id,
            agent_session_id=agent_session.id,
            role="project_director",
            messages=[{"role": "user", "content": "hello"}],
        )
    db_session.commit()

    model_call = run.model_calls[0]
    route = settings.models_config["routes"]["project_director"]
    assert client.seen_models == [route.get("primary") or route.get("primary_model")]
    assert model_call.status == ModelCallStatus.FAILED
    assert model_call.params["fallback_triggered"] is False


def test_model_router_retries_with_fallback_model_on_retriable_error(db_session) -> None:
    settings, run, agent, agent_session = create_session_stack(db_session)
    client = RetryThenSuccessClient()
    router = ModelRouter(
        session=db_session,
        settings=settings,
        event_store=EventStore(db_session),
        client=client,
    )

    result = router.chat_for_agent(
        run_id=run.id,
        agent_id=agent.id,
        agent_session_id=agent_session.id,
        role="project_director",
        messages=[{"role": "user", "content": "hello"}],
    )
    db_session.commit()

    route = settings.models_config["routes"]["project_director"]
    assert client.seen_models == [
        route.get("primary") or route.get("primary_model"),
        route.get("primary") or route.get("primary_model"),
        route.get("fallback") or route.get("fallback_model"),
    ]
    assert result.model.endswith("-resolved")
    assert len(run.model_calls) == 3
    assert run.model_calls[0].status == ModelCallStatus.FAILED
    assert run.model_calls[0].params["retry_same_model"] is True
    assert run.model_calls[1].status == ModelCallStatus.FAILED
    assert run.model_calls[1].params["fallback_triggered"] is True
    assert run.model_calls[2].status == ModelCallStatus.COMPLETED
    assert run.model_calls[2].params["fallback_used"] is True


def test_model_router_retries_same_model_before_fallback(db_session) -> None:
    settings, run, agent, agent_session = create_session_stack(db_session)
    client = RetrySameModelThenSuccessClient()
    router = ModelRouter(
        session=db_session,
        settings=settings,
        event_store=EventStore(db_session),
        client=client,
    )

    result = router.chat_for_agent(
        run_id=run.id,
        agent_id=agent.id,
        agent_session_id=agent_session.id,
        role="project_director",
        messages=[{"role": "user", "content": "hello"}],
    )
    db_session.commit()

    route = settings.models_config["routes"]["project_director"]
    expected_model = route.get("primary") or route.get("primary_model")
    assert client.seen_models == [expected_model, expected_model]
    assert result.model.endswith("-resolved")
    assert len(run.model_calls) == 2
    assert run.model_calls[0].status == ModelCallStatus.FAILED
    assert run.model_calls[0].params["retry_same_model"] is True
    assert run.model_calls[1].status == ModelCallStatus.COMPLETED
    assert run.model_calls[1].params["fallback_used"] is False


def test_model_router_marks_call_failed_when_client_raises_runtime_error(db_session) -> None:
    settings, run, agent, agent_session = create_session_stack(db_session)
    client = RuntimeFailingClient()
    router = ModelRouter(
        session=db_session,
        settings=settings,
        event_store=EventStore(db_session),
        client=client,
    )

    with pytest.raises(OpenRouterProviderError):
        router.chat_for_agent(
            run_id=run.id,
            agent_id=agent.id,
            agent_session_id=agent_session.id,
            role="project_director",
            messages=[{"role": "user", "content": "hello"}],
        )
    db_session.commit()

    model_call = run.model_calls[0]
    assert model_call.status == ModelCallStatus.FAILED
    assert model_call.params["fallback_triggered"] is False
    assert model_call.params["error"]["error_type"] == "RuntimeError"
