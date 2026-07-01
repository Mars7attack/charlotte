from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from charlotte.agents.project_director import ensure_project_director_agent
from charlotte.config.settings import get_settings
from charlotte.goals.engine import GoalEngine
from charlotte.persistence.db import get_db_session
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    Agent,
    AgentSession,
    CapabilityGrant,
    ContextPack,
    Decision,
    Event,
    EventType,
    Goal,
    GoalPriority,
    KnowledgeAtom,
    ModelCall,
    RoleSnapshot,
    Run,
    RunStatus,
    SandboxSession,
    SecondBrainUpdate,
    ToolCall,
    Trigger,
    WorkflowAction,
    WorkSession,
)
from charlotte.workers.jobs import start_run

router = APIRouter(prefix="/runs", tags=["runs"])


class RunCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    initial_prompt: str = Field(min_length=10)
    mode: str = "goal_control_plane"
    budget_tokens: int | None = None
    budget_cost: Decimal | None = None
    budget_time_seconds: int | None = None


class RunCreateResponse(BaseModel):
    run_id: str
    status: str


def now_utc() -> datetime:
    return datetime.now(UTC)


def model_to_dict(model: Any) -> dict[str, Any]:
    return jsonable_encoder({column.name: getattr(model, column.name) for column in model.__table__.columns})


@router.post("", response_model=RunCreateResponse, status_code=status.HTTP_202_ACCEPTED)
def create_run(payload: RunCreateRequest, session: Session = Depends(get_db_session)) -> RunCreateResponse:
    settings = get_settings()
    event_store = EventStore(session)
    project_director = ensure_project_director_agent(session, settings)
    is_bootstrap = payload.mode == "bootstrap_observable"
    global_goal = (
        f"Bootstrap an observable Charlotte run for '{payload.title}'."
        if is_bootstrap
        else f"Drive a goal-oriented Charlotte control-plane run for '{payload.title}'."
    )
    run = Run(
        title=payload.title,
        initial_prompt=payload.initial_prompt,
        mode=payload.mode,
        status=RunStatus.CREATED,
        global_goal=global_goal,
        config={
            "phase": "03",
            "graph_mode": "bootstrap_observable" if is_bootstrap else "goal_control_plane",
        },
        budget_tokens=payload.budget_tokens,
        budget_cost=payload.budget_cost,
        budget_time_seconds=payload.budget_time_seconds,
    )
    session.add(run)
    session.flush()

    goal_engine = GoalEngine(session=session, settings=settings, event_store=event_store)
    goal = goal_engine.create_goal(
        run_id=run.id,
        title="Bootstrap observable run" if is_bootstrap else "Global goal",
        description=global_goal,
        created_by="api.post_runs",
        priority=GoalPriority.REQUIRED,
        participants=["project_director"],
        validation_criteria={
            "must_observe": ["timeline", "model_call", "sandbox_smoke", "memory_smoke"],
            "manual_review_required": not is_bootstrap,
        },
        blockers=[],
        owner_agent_id=project_director.id,
    )
    event_store.append_event(
        run_id=run.id,
        source_type="run",
        source_id=run.id,
        event_type=EventType.RUN_CREATED,
        summary="Run created and enqueued.",
        payload={"run_id": run.id, "title": run.title},
    )
    session.commit()

    start_run.send(run.id)
    return RunCreateResponse(run_id=run.id, status=run.status.value)


@router.get("/{run_id}")
def get_run(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    run = session.scalar(
        select(Run)
        .where(Run.id == run_id)
        .options(
            selectinload(Run.goals),
            selectinload(Run.events),
            selectinload(Run.context_packs),
            selectinload(Run.model_calls),
            selectinload(Run.sandbox_sessions).selectinload(SandboxSession.commands),
            selectinload(Run.capability_grants),
            selectinload(Run.knowledge_atoms),
            selectinload(Run.second_brain_updates),
            selectinload(Run.triggers),
            selectinload(Run.workflow_actions),
            selectinload(Run.work_sessions),
            selectinload(Run.decisions),
            selectinload(Run.role_snapshots),
            selectinload(Run.tool_calls),
        )
    )
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    return {
        "run": model_to_dict(run),
        "goals": [model_to_dict(goal) for goal in run.goals],
        "event_count": len(run.events),
        "context_pack_count": len(run.context_packs),
        "model_call_count": len(run.model_calls),
        "sandbox_session_count": len(run.sandbox_sessions),
        "knowledge_atom_count": len(run.knowledge_atoms),
        "trigger_count": len(run.triggers),
        "workflow_action_count": len(run.workflow_actions),
        "work_session_count": len(run.work_sessions),
        "decision_count": len(run.decisions),
        "role_snapshot_count": len(run.role_snapshots),
        "tool_call_count": len(run.tool_calls),
    }


@router.get("/{run_id}/agents")
def get_run_agents(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, list[dict[str, Any]]]:
    active_agents = session.scalars(select(Agent).where(Agent.is_active.is_(True)).order_by(Agent.slug.asc())).all()
    agent_sessions = session.scalars(
        select(AgentSession)
        .where(AgentSession.run_id == run_id)
        .options(selectinload(AgentSession.agent), selectinload(AgentSession.model_calls))
        .order_by(AgentSession.created_at.asc())
    ).all()

    sessions_by_agent: dict[str, list[AgentSession]] = {}
    for agent_session in agent_sessions:
        sessions_by_agent.setdefault(agent_session.agent_id, []).append(agent_session)

    payload: list[dict[str, Any]] = []
    for agent in active_agents:
        sessions = sessions_by_agent.get(agent.id, [])
        tokens_in = sum(model_call.input_tokens or 0 for session_item in sessions for model_call in session_item.model_calls)
        tokens_out = sum(model_call.output_tokens or 0 for session_item in sessions for model_call in session_item.model_calls)
        payload.append(
            {
                "agent": model_to_dict(agent),
                "session_count": len(sessions),
                "tokens_in": tokens_in,
                "tokens_out": tokens_out,
                "estimated_cost": float(
                    sum(float(model_call.cost_estimate or 0) for session_item in sessions for model_call in session_item.model_calls)
                ),
                "latest_session_id": sessions[-1].id if sessions else None,
                "validation_failures": sum(
                    1
                    for session_item in sessions
                    if session_item.validation_status and session_item.validation_status.value == "invalid"
                ),
            }
        )
    return {"agents": payload}


@router.get("/{run_id}/agent-sessions")
def get_run_agent_sessions(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, list[dict[str, Any]]]:
    agent_sessions = session.scalars(
        select(AgentSession)
        .where(AgentSession.run_id == run_id)
        .options(selectinload(AgentSession.agent), selectinload(AgentSession.model_calls))
        .order_by(AgentSession.created_at.asc())
    ).all()
    return {
        "agent_sessions": [
            {
                **model_to_dict(agent_session),
                "agent": model_to_dict(agent_session.agent) if agent_session.agent is not None else None,
                "model_call_ids": [model_call.id for model_call in agent_session.model_calls],
            }
            for agent_session in agent_sessions
        ]
    }


@router.get("/{run_id}/timeline")
def get_run_timeline(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, list[dict[str, Any]]]:
    events = session.scalars(select(Event).where(Event.run_id == run_id).order_by(Event.created_at.asc())).all()
    return {"events": [model_to_dict(event) for event in events]}


@router.get("/{run_id}/context-packs")
def get_context_packs(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, list[dict[str, Any]]]:
    packs = session.scalars(select(ContextPack).where(ContextPack.run_id == run_id).order_by(ContextPack.created_at.asc())).all()
    return {"context_packs": [model_to_dict(pack) for pack in packs]}


@router.get("/{run_id}/model-calls")
def get_model_calls(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, list[dict[str, Any]]]:
    calls = session.scalars(select(ModelCall).where(ModelCall.run_id == run_id).order_by(ModelCall.created_at.asc())).all()
    return {"model_calls": [model_to_dict(call) for call in calls]}


@router.get("/{run_id}/work-sessions/{work_session_id}")
def get_work_session_detail(
    run_id: str,
    work_session_id: str,
    session: Session = Depends(get_db_session),
) -> dict[str, Any]:
    work_session = session.scalar(
        select(WorkSession)
        .where(WorkSession.run_id == run_id, WorkSession.id == work_session_id)
        .options(selectinload(WorkSession.owner_agent), selectinload(WorkSession.goal))
    )
    if work_session is None:
        raise HTTPException(status_code=404, detail="Work session not found")

    agent_sessions = session.scalars(
        select(AgentSession)
        .where(AgentSession.run_id == run_id, AgentSession.work_session_id == work_session_id)
        .options(selectinload(AgentSession.agent))
        .order_by(AgentSession.created_at.asc())
    ).all()
    decisions = session.scalars(
        select(Decision).where(Decision.run_id == run_id, Decision.source_work_session_id == work_session_id).order_by(Decision.created_at.asc())
    ).all()
    return {
        "work_session": model_to_dict(work_session),
        "agent_sessions": [
            {**model_to_dict(agent_session), "agent": model_to_dict(agent_session.agent) if agent_session.agent else None}
            for agent_session in agent_sessions
        ],
        "decisions": [model_to_dict(decision) for decision in decisions],
    }


@router.get("/{run_id}/reports")
def get_run_reports(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    agent_sessions = session.scalars(
        select(AgentSession)
        .where(AgentSession.run_id == run_id, AgentSession.output_payload.is_not(None))
        .options(selectinload(AgentSession.agent))
        .order_by(AgentSession.created_at.asc())
    ).all()
    work_sessions = session.scalars(
        select(WorkSession)
        .where(WorkSession.run_id == run_id)
        .options(selectinload(WorkSession.owner_agent))
        .order_by(WorkSession.created_at.asc())
    ).all()
    decisions = session.scalars(select(Decision).where(Decision.run_id == run_id).order_by(Decision.created_at.asc())).all()

    reports = [
        {
            "source_type": "agent_session",
            "source_id": agent_session.id,
            "contract": agent_session.output_contract,
            "validation_status": agent_session.validation_status.value if agent_session.validation_status else None,
            "validation_errors": agent_session.validation_errors,
            "payload": agent_session.output_payload,
            "agent_role": agent_session.agent.role if agent_session.agent else None,
            "work_session_id": agent_session.work_session_id,
            "context_pack_id": agent_session.context_pack_id,
        }
        for agent_session in agent_sessions
    ]
    reports.extend(
        {
            "source_type": "work_session",
            "source_id": work_session.id,
            "contract": "supervisor_rollup_report",
            "validation_status": "valid" if work_session.rollup_report else None,
            "validation_errors": [],
            "payload": work_session.rollup_report,
            "agent_role": work_session.owner_agent.role if work_session.owner_agent else None,
            "work_session_id": work_session.id,
            "context_pack_id": work_session.input_context_pack_id,
        }
        for work_session in work_sessions
        if work_session.rollup_report
    )
    return {"reports": reports, "decisions": [model_to_dict(decision) for decision in decisions]}


@router.get("/{run_id}/reports/{source_type}/{source_id}")
def get_run_report_detail(
    run_id: str,
    source_type: str,
    source_id: str,
    session: Session = Depends(get_db_session),
) -> dict[str, Any]:
    if source_type == "agent_session":
        agent_session = session.scalar(
            select(AgentSession)
            .where(AgentSession.run_id == run_id, AgentSession.id == source_id)
            .options(selectinload(AgentSession.agent))
        )
        if agent_session is None:
            raise HTTPException(status_code=404, detail="Agent session report not found")
        return {
            "source_type": source_type,
            "source_id": source_id,
            "contract": agent_session.output_contract,
            "validation_status": agent_session.validation_status.value if agent_session.validation_status else None,
            "validation_errors": agent_session.validation_errors,
            "payload": agent_session.output_payload,
        }
    if source_type == "work_session":
        work_session = session.scalar(select(WorkSession).where(WorkSession.run_id == run_id, WorkSession.id == source_id))
        if work_session is None:
            raise HTTPException(status_code=404, detail="Work session report not found")
        return {
            "source_type": source_type,
            "source_id": source_id,
            "contract": "supervisor_rollup_report",
            "validation_status": "valid" if work_session.rollup_report else None,
            "validation_errors": [],
            "payload": work_session.rollup_report,
        }
    raise HTTPException(status_code=400, detail="source_type must be agent_session or work_session")


@router.get("/{run_id}/role-snapshots")
def get_role_snapshots(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, list[dict[str, Any]]]:
    snapshots = session.scalars(
        select(RoleSnapshot).where(RoleSnapshot.run_id == run_id).order_by(RoleSnapshot.created_at.asc())
    ).all()
    return {"role_snapshots": [model_to_dict(snapshot) for snapshot in snapshots]}


@router.get("/{run_id}/sandbox")
def get_sandbox(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    sessions = session.scalars(
        select(SandboxSession)
        .where(SandboxSession.run_id == run_id)
        .options(selectinload(SandboxSession.commands))
        .order_by(SandboxSession.started_at.asc())
    ).all()
    grants = session.scalars(
        select(CapabilityGrant).where(CapabilityGrant.run_id == run_id).order_by(CapabilityGrant.created_at.asc())
    ).all()
    return {
        "sandbox_sessions": [
            {**model_to_dict(sandbox), "commands": [model_to_dict(command) for command in sandbox.commands]}
            for sandbox in sessions
        ],
        "capability_grants": [model_to_dict(grant) for grant in grants],
    }


@router.get("/{run_id}/memory")
def get_memory(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    atoms = session.scalars(
        select(KnowledgeAtom).where(KnowledgeAtom.run_id == run_id).order_by(KnowledgeAtom.created_at.asc())
    ).all()
    updates = session.scalars(
        select(SecondBrainUpdate).where(SecondBrainUpdate.run_id == run_id).order_by(SecondBrainUpdate.created_at.asc())
    ).all()
    return {
        "knowledge_atoms": [model_to_dict(atom) for atom in atoms],
        "second_brain_updates": [model_to_dict(update) for update in updates],
    }
