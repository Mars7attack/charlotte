from __future__ import annotations

import json

import pytest
from sqlalchemy import select

from charlotte.agents.base import StructuredAgentRunner
from charlotte.agents.registry import AgentRegistry
from charlotte.config.settings import get_settings
from charlotte.contracts.validation import CONTRACT_SCHEMA_FILES, OutputContractValidator
from charlotte.goals.engine import GoalEngine
from charlotte.llm.model_router import ModelRouter
from charlotte.llm.openrouter import ChatCompletionResult
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    Agent,
    ContextPack,
    ContextPackType,
    Goal,
    GoalPriority,
    GoalStatus,
    Run,
    RunStatus,
    WorkSession,
    WorkSessionStatus,
)


def test_output_contract_validator_accepts_and_rejects_reports() -> None:
    validator = OutputContractValidator()
    valid_report = {
        "schema_name": "subagent_report",
        "schema_version": "1.0",
        "contract_version": "1.0",
        "agent": "product_scope_agent",
        "task": "Scope the user problem.",
        "summary": "The MVP should stay focused on study assets and planning.",
        "findings": [],
        "recommendations": ["Start narrow."],
        "decisions_proposed": [],
        "risks": ["Scope creep."],
        "blockers": [],
        "artifacts_created": [],
        "evidence": ["brief"],
        "second_brain_candidates": [],
    }
    result = validator.validate(contract_name="subagent_report", raw_output=json.dumps(valid_report))
    assert result.valid is True

    invalid_report = {
        "schema_name": "subagent_report",
        "schema_version": "1.0",
        "contract_version": "1.0",
        "agent": "product_scope_agent",
    }
    invalid = validator.validate(contract_name="subagent_report", raw_output=json.dumps(invalid_report))
    assert invalid.valid is False
    assert invalid.errors


def test_phase03_json_schemas_are_synchronized() -> None:
    settings = get_settings()
    validator = OutputContractValidator()
    schemas_root = settings.repo_root / "packages" / "shared-schemas" / "json-schema"

    for contract_name, file_name in CONTRACT_SCHEMA_FILES.items():
        on_disk = json.loads((schemas_root / file_name).read_text(encoding="utf-8"))
        assert on_disk == validator.schema_for_contract(contract_name)


class RepairClient:
    def __init__(self) -> None:
        self.calls = 0

    def chat_completion(self, **_: object) -> ChatCompletionResult:
        self.calls += 1
        if self.calls == 1:
            content = json.dumps({"schema_name": "subagent_report"})
        else:
            content = json.dumps(
                {
                    "schema_name": "subagent_report",
                    "schema_version": "1.0",
                    "contract_version": "1.0",
                    "agent": "product_scope_agent",
                    "task": "Scope the user problem.",
                    "summary": "Repair succeeded and returned a complete structured report.",
                    "findings": [],
                    "recommendations": ["Proceed with the focused MVP."],
                    "decisions_proposed": [],
                    "risks": ["Users may ask for broad collaboration features."],
                    "blockers": [],
                    "artifacts_created": [],
                    "evidence": ["repair"],
                    "second_brain_candidates": [],
                }
            )
        return ChatCompletionResult(
            model="openai/gpt-4.1-mini",
            content=content,
            input_tokens=64,
            output_tokens=32,
            latency_ms=50,
            payload={},
        )


class TextThenRepairRateLimitedClient:
    def __init__(self) -> None:
        self.calls = 0

    def chat_completion(self, **_: object) -> ChatCompletionResult:
        from charlotte.llm.openrouter import OpenRouterProviderError

        self.calls += 1
        if self.calls == 1:
            return ChatCompletionResult(
                model="openrouter/free",
                content=(
                    "Students need an MVP that turns course material into flashcards, quizzes, "
                    "and revision plans without building a full LMS."
                ),
                input_tokens=64,
                output_tokens=32,
                latency_ms=50,
                payload={},
            )
        raise OpenRouterProviderError(
            "repair failed",
            payload={"message": "repair failed", "status_code": 429},
            latency_ms=50,
        )


def test_structured_agent_runner_allows_single_repair_attempt(db_session) -> None:
    settings = get_settings()
    event_store = EventStore(db_session)
    registry = AgentRegistry(session=db_session, settings=settings, event_store=event_store)
    registry.load_and_sync()

    run = Run(
        title="Repair Smoke",
        initial_prompt="Creer un mini-SaaS pour transformer des cours.",
        mode="goal_control_plane",
        status=RunStatus.RUNNING,
        global_goal="Repair smoke",
        config={},
    )
    db_session.add(run)
    db_session.flush()

    product_supervisor = db_session.scalar(select(Agent).where(Agent.slug == "product_supervisor"))
    assert product_supervisor is not None
    goal = Goal(
        run_id=run.id,
        title="Product discovery scope",
        description="Goal",
        status=GoalStatus.IN_PROGRESS,
        priority=GoalPriority.REQUIRED,
        participants=["product_supervisor"],
        validation_criteria={},
        blockers=[],
        created_by="test",
        owner_agent_id=product_supervisor.id,
    )
    db_session.add(goal)
    db_session.flush()

    context_pack = ContextPack(
        run_id=run.id,
        agent_id=product_supervisor.id,
        goal_id=goal.id,
        context_type=ContextPackType.TASK,
        input_sources=["test"],
        content="{}",
        token_estimate=1,
        created_by="test",
    )
    db_session.add(context_pack)
    db_session.flush()

    work_session = WorkSession(
        run_id=run.id,
        workflow_action_id=None,
        owner_agent_id=product_supervisor.id,
        goal_id=goal.id,
        title="Work Session",
        status=WorkSessionStatus.RUNNING,
        session_type="product_discovery_scope",
        domain="product",
        input_context_pack_id=context_pack.id,
        summary="",
        started_at=None,
        ended_at=None,
        rollup_report={},
    )
    db_session.add(work_session)
    db_session.flush()

    model_router = ModelRouter(
        session=db_session,
        settings=settings,
        event_store=event_store,
        client=RepairClient(),
    )
    runner = StructuredAgentRunner(
        session=db_session,
        settings=settings,
        registry=registry,
        event_store=event_store,
        model_router=model_router,
        validator=OutputContractValidator(),
    )

    result = runner.execute(
        run_id=run.id,
        goal_id=goal.id,
        agent_role="product_scope_agent",
        work_session_id=work_session.id,
        workflow_action_id=None,
        context_pack_id=context_pack.id,
        contract_name="subagent_report",
        user_task="Scope the problem.",
        additional_payload={"session_type": "product_discovery_scope", "context_pack": "{}", "initial_prompt": run.initial_prompt},
        supervisor_role="product_supervisor",
    )
    db_session.commit()

    assert result.validation_status == "valid"
    assert result.repair_attempts == 1
    assert len(result.model_call_ids) == 2
    assert result.payload["summary"].startswith("Repair succeeded")


def test_structured_agent_runner_salvages_text_output_when_repair_fails(db_session) -> None:
    settings = get_settings()
    event_store = EventStore(db_session)
    registry = AgentRegistry(session=db_session, settings=settings, event_store=event_store)
    registry.load_and_sync()

    run = Run(
        title="Salvage Smoke",
        initial_prompt="Creer un mini-SaaS pour transformer des cours.",
        mode="goal_control_plane",
        status=RunStatus.RUNNING,
        global_goal="Salvage smoke",
        config={},
    )
    db_session.add(run)
    db_session.flush()

    product_scope_agent = db_session.scalar(select(Agent).where(Agent.slug == "product_scope_agent"))
    assert product_scope_agent is not None
    goal = Goal(
        run_id=run.id,
        title="Product discovery scope",
        description="Goal",
        status=GoalStatus.IN_PROGRESS,
        priority=GoalPriority.REQUIRED,
        participants=["product_scope_agent"],
        validation_criteria={},
        blockers=[],
        created_by="test",
        owner_agent_id=product_scope_agent.id,
    )
    db_session.add(goal)
    db_session.flush()

    context_pack = ContextPack(
        run_id=run.id,
        agent_id=product_scope_agent.id,
        goal_id=goal.id,
        context_type=ContextPackType.TASK,
        input_sources=["test"],
        content="{}",
        token_estimate=1,
        created_by="test",
    )
    db_session.add(context_pack)
    db_session.flush()

    work_session = WorkSession(
        run_id=run.id,
        workflow_action_id=None,
        owner_agent_id=product_scope_agent.id,
        goal_id=goal.id,
        title="Work Session",
        status=WorkSessionStatus.RUNNING,
        session_type="product_discovery_scope",
        domain="product",
        input_context_pack_id=context_pack.id,
        summary="",
        started_at=None,
        ended_at=None,
        rollup_report={},
    )
    db_session.add(work_session)
    db_session.flush()

    model_router = ModelRouter(
        session=db_session,
        settings=settings,
        event_store=event_store,
        client=TextThenRepairRateLimitedClient(),
    )
    runner = StructuredAgentRunner(
        session=db_session,
        settings=settings,
        registry=registry,
        event_store=event_store,
        model_router=model_router,
        validator=OutputContractValidator(),
    )

    result = runner.execute(
        run_id=run.id,
        goal_id=goal.id,
        agent_role="product_scope_agent",
        work_session_id=work_session.id,
        workflow_action_id=None,
        context_pack_id=context_pack.id,
        contract_name="subagent_report",
        user_task="Extract user problem framing, MVP scope boundaries, non-goals, and product risks.",
        additional_payload={"session_type": "product_discovery_scope"},
        supervisor_role="product_supervisor",
    )
    db_session.commit()

    assert result.validation_status == "valid"
    assert result.repair_attempts == 1
    assert "flashcards" in result.payload["summary"]
