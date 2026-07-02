from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field
from sqlalchemy.inspection import inspect as sa_inspect
from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.agents.project_director import ensure_project_director_agent
from charlotte.config.settings import get_settings
from charlotte.goals.engine import GoalEngine
from charlotte.persistence.db import get_db_session
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    Artifact,
    Decision,
    Goal,
    GoalPriority,
    GoalStatus,
    RoleSnapshot,
    Run,
    Trigger,
    WorkflowAction,
    WorkSession,
)

router = APIRouter(prefix="/runs", tags=["control-plane"])


class GoalCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    description: str = Field(min_length=3)
    parent_goal_id: str | None = None
    priority: GoalPriority = GoalPriority.RECOMMENDED
    participants: list[str] = Field(default_factory=list)
    validation_criteria: dict[str, Any] = Field(default_factory=dict)
    blockers: list[dict[str, Any]] = Field(default_factory=list)
    initial_status: GoalStatus = GoalStatus.NOT_STARTED


def model_to_dict(model: Any) -> dict[str, Any]:
    return jsonable_encoder(
        {
            attr.columns[0].name: getattr(model, attr.key)
            for attr in sa_inspect(model.__class__).column_attrs
        }
    )


def _internal_api_enabled() -> None:
    if not get_settings().enable_internal_control_api:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Internal control API is disabled.")


@router.get("/{run_id}/goals")
def get_goals(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, list[dict[str, Any]]]:
    goals = session.scalars(select(Goal).where(Goal.run_id == run_id).order_by(Goal.created_at.asc())).all()
    return {"goals": [model_to_dict(goal) for goal in goals]}


@router.post("/{run_id}/goals", status_code=status.HTTP_201_CREATED)
def create_goal(
    run_id: str,
    payload: GoalCreateRequest,
    session: Session = Depends(get_db_session),
) -> dict[str, Any]:
    _internal_api_enabled()
    run = session.get(Run, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    settings = get_settings()
    event_store = EventStore(session)
    owner_agent = ensure_project_director_agent(session, settings)
    goal_engine = GoalEngine(session=session, settings=settings, event_store=event_store)
    goal = goal_engine.create_goal(
        run_id=run_id,
        title=payload.title,
        description=payload.description,
        created_by="api.post_control_goal",
        parent_goal_id=payload.parent_goal_id,
        priority=payload.priority,
        participants=payload.participants,
        validation_criteria=payload.validation_criteria,
        blockers=payload.blockers,
        owner_agent_id=owner_agent.id,
        initial_status=payload.initial_status,
    )
    session.commit()
    return {"goal": model_to_dict(goal)}


@router.get("/{run_id}/triggers")
def get_triggers(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, list[dict[str, Any]]]:
    triggers = session.scalars(select(Trigger).where(Trigger.run_id == run_id).order_by(Trigger.created_at.asc())).all()
    return {"triggers": [model_to_dict(trigger) for trigger in triggers]}


@router.get("/{run_id}/workflow-actions")
def get_workflow_actions(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, list[dict[str, Any]]]:
    actions = session.scalars(
        select(WorkflowAction).where(WorkflowAction.run_id == run_id).order_by(WorkflowAction.created_at.asc())
    ).all()
    return {"workflow_actions": [model_to_dict(action) for action in actions]}


@router.get("/{run_id}/work-sessions")
def get_work_sessions(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, list[dict[str, Any]]]:
    work_sessions = session.scalars(
        select(WorkSession).where(WorkSession.run_id == run_id).order_by(WorkSession.created_at.asc())
    ).all()
    return {"work_sessions": [model_to_dict(work_session) for work_session in work_sessions]}


@router.get("/{run_id}/decisions")
def get_decisions(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, list[dict[str, Any]]]:
    decisions = session.scalars(select(Decision).where(Decision.run_id == run_id).order_by(Decision.created_at.asc())).all()
    return {"decisions": [model_to_dict(decision) for decision in decisions]}


@router.get("/{run_id}/control-plane")
def get_control_plane(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    goals = session.scalars(select(Goal).where(Goal.run_id == run_id).order_by(Goal.created_at.asc())).all()
    triggers = session.scalars(select(Trigger).where(Trigger.run_id == run_id).order_by(Trigger.created_at.asc())).all()
    actions = session.scalars(
        select(WorkflowAction).where(WorkflowAction.run_id == run_id).order_by(WorkflowAction.created_at.asc())
    ).all()
    work_sessions = session.scalars(
        select(WorkSession).where(WorkSession.run_id == run_id).order_by(WorkSession.created_at.asc())
    ).all()
    decisions = session.scalars(select(Decision).where(Decision.run_id == run_id).order_by(Decision.created_at.asc())).all()
    artifacts = session.scalars(select(Artifact).where(Artifact.run_id == run_id).order_by(Artifact.created_at.asc())).all()
    role_snapshots = session.scalars(
        select(RoleSnapshot).where(RoleSnapshot.run_id == run_id).order_by(RoleSnapshot.created_at.asc())
    ).all()

    return {
        "counts": {
            "goals": len(goals),
            "triggers": len(triggers),
            "workflow_actions": len(actions),
            "work_sessions": len(work_sessions),
            "decisions": len(decisions),
            "artifacts": len(artifacts),
            "role_snapshots": len(role_snapshots),
        },
        "goals": [model_to_dict(goal) for goal in goals],
        "triggers": [model_to_dict(trigger) for trigger in triggers],
        "workflow_actions": [model_to_dict(action) for action in actions],
        "work_sessions": [model_to_dict(work_session) for work_session in work_sessions],
        "decisions": [model_to_dict(decision) for decision in decisions],
        "artifacts": [model_to_dict(artifact) for artifact in artifacts],
        "role_snapshots": [model_to_dict(snapshot) for snapshot in role_snapshots],
    }
