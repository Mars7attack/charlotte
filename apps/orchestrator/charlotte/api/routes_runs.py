from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from charlotte.persistence.db import get_db_session
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    CapabilityGrant,
    ContextPack,
    Event,
    EventType,
    Goal,
    GoalPriority,
    GoalStatus,
    GoalStatusHistory,
    KnowledgeAtom,
    ModelCall,
    Run,
    RunStatus,
    SandboxSession,
    SecondBrainUpdate,
)
from charlotte.workers.jobs import start_run

router = APIRouter(prefix="/runs", tags=["runs"])


class RunCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    initial_prompt: str = Field(min_length=10)
    mode: str = "lab"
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
    event_store = EventStore(session)
    global_goal = f"Bootstrap an observable Charlotte run for '{payload.title}'."
    run = Run(
        title=payload.title,
        initial_prompt=payload.initial_prompt,
        mode=payload.mode,
        status=RunStatus.CREATED,
        global_goal=global_goal,
        config={"phase": "01", "graph": "bootstrap_observable_run"},
        budget_tokens=payload.budget_tokens,
        budget_cost=payload.budget_cost,
        budget_time_seconds=payload.budget_time_seconds,
    )
    session.add(run)
    session.flush()

    goal = Goal(
        run_id=run.id,
        title="Bootstrap observable run",
        description=global_goal,
        status=GoalStatus.NOT_STARTED,
        priority=GoalPriority.HIGH,
        participants=["project_director"],
        validation_criteria={"must_observe": ["timeline", "model_call", "sandbox_smoke", "memory_smoke"]},
        blockers=[],
        created_by="api.post_runs",
    )
    session.add(goal)
    session.flush()

    history = GoalStatusHistory(
        goal_id=goal.id,
        previous_status=None,
        new_status=GoalStatus.NOT_STARTED,
        reason="global goal created",
        changed_by="api.post_runs",
    )
    session.add(history)
    event_store.append_event(
        run_id=run.id,
        source_type="run",
        source_id=run.id,
        event_type=EventType.RUN_CREATED,
        summary="Run created and enqueued.",
        payload={"run_id": run.id, "title": run.title},
    )
    event_store.append_event(
        run_id=run.id,
        source_type="goal",
        source_id=goal.id,
        event_type=EventType.GOAL_CREATED,
        summary="Global goal created.",
        payload={"goal_id": goal.id, "status": goal.status.value},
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
