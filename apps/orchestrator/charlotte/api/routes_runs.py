from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from sqlalchemy.inspection import inspect as sa_inspect
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from charlotte.agents.project_director import ensure_project_director_agent
from charlotte.artifacts.contracts import artifact_spec_by_key
from charlotte.config.settings import get_settings
from charlotte.control_plane.dispatcher import ActionDispatcher
from charlotte.goals.engine import GoalEngine
from charlotte.metrics.collector import MetricsCollector
from charlotte.metrics.comparison import RunComparisonService
from charlotte.metrics.exports import RunExportService
from charlotte.metrics.snapshots import MetricsSnapshotStore
from charlotte.persistence.db import get_db_session
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    Agent,
    AgentSession,
    Artifact,
    ArtifactVersion,
    CapabilityGrant,
    ContextPack,
    Decision,
    Discussion,
    DiscussionRound,
    Event,
    EventType,
    Goal,
    GoalPriority,
    KnowledgeAtom,
    MetricsSnapshot,
    ModelCall,
    RepoTask,
    RoleSnapshot,
    Run,
    RunStatus,
    SandboxArtifact,
    SandboxCommand,
    SandboxSession,
    SecondBrainLink,
    SecondBrainNote,
    SecondBrainUpdate,
    StateDigest,
    ToolCall,
    Trigger,
    WorkflowAction,
    WorkflowActionStatus,
    WorkflowActionType,
    WorkSession,
)
from charlotte.second_brain.store import SecondBrainStore
from charlotte.validation.manager import ValidationManager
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


class ArtifactRequestPayload(BaseModel):
    artifact_key: str = Field(min_length=3, max_length=120)
    force_retry_failed: bool = False


class ReviewRequestPayload(BaseModel):
    goal_id: str
    review_kind: str = "cross_artifact_consistency_review"
    artifact_key: str | None = None
    force_retry: bool = False


class DiscussionRequestPayload(BaseModel):
    goal_id: str
    objective: str = Field(min_length=8, max_length=800)
    participants: list[str] = Field(default_factory=lambda: ["product_supervisor", "cto_supervisor", "review_supervisor", "project_director"])
    budget_tokens: int | None = None
    max_rounds: int = 4
    source_refs: list[dict[str, Any]] = Field(default_factory=list)


class ArbitrationRequestPayload(BaseModel):
    goal_id: str
    decision_question: str = Field(min_length=8, max_length=1200)
    source_refs: list[dict[str, Any]] = Field(default_factory=list)
    artifact_revision_requests: list[dict[str, Any]] = Field(default_factory=list)


class MetricsSnapshotRecalculatePayload(BaseModel):
    scope_type: str = "run"
    scope_id: str | None = None
    generated_by: str = "api.internal.metrics_recalculate"


def now_utc() -> datetime:
    return datetime.now(UTC)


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


def _normalize_run_ids(run_ids: list[str]) -> list[str]:
    normalized: list[str] = []
    for entry in run_ids:
        normalized.extend(item.strip() for item in entry.split(",") if item.strip())
    return list(dict.fromkeys(normalized))


def _snapshot_to_payload(snapshot: MetricsSnapshot) -> dict[str, Any]:
    return {
        **model_to_dict(snapshot),
        "metrics": snapshot.metrics if isinstance(snapshot.metrics, dict) else snapshot.payload,
    }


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
            "phase": "10",
            "graph_mode": "bootstrap_observable" if is_bootstrap else "goal_control_plane",
            "sandbox_provider": settings.sandbox_provider,
            "network_access": "none",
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


@router.get("/compare")
def compare_runs(
    run_ids: list[str] = Query(...),
    session: Session = Depends(get_db_session),
) -> dict[str, Any]:
    normalized_run_ids = _normalize_run_ids(run_ids)
    try:
        return RunComparisonService(session).compare(normalized_run_ids)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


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
            selectinload(Run.sandbox_artifacts),
            selectinload(Run.capability_grants),
            selectinload(Run.repo_tasks),
            selectinload(Run.knowledge_atoms),
            selectinload(Run.second_brain_updates),
            selectinload(Run.second_brain_notes),
            selectinload(Run.state_digests),
            selectinload(Run.triggers),
            selectinload(Run.workflow_actions),
            selectinload(Run.work_sessions),
            selectinload(Run.decisions),
            selectinload(Run.artifacts).selectinload(Artifact.versions),
            selectinload(Run.discussions).selectinload(Discussion.rounds),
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
        "sandbox_artifact_count": len(run.sandbox_artifacts),
        "repo_task_count": len(run.repo_tasks),
        "knowledge_atom_count": len(run.knowledge_atoms),
        "second_brain_note_count": len(run.second_brain_notes),
        "trigger_count": len(run.triggers),
        "workflow_action_count": len(run.workflow_actions),
        "work_session_count": len(run.work_sessions),
        "decision_count": len(run.decisions),
        "artifact_count": len(run.artifacts),
        "artifact_version_count": sum(len(artifact.versions) for artifact in run.artifacts),
        "discussion_count": len(run.discussions),
        "review_count": sum(1 for agent_session in run.agent_sessions if agent_session.output_contract == "review_report"),
        "arbitration_count": sum(1 for agent_session in run.agent_sessions if agent_session.output_contract == "arbitration_result"),
        "artifact_revision_count": sum(
            1 for artifact in run.artifacts for version in artifact.versions if getattr(version, "revised_from_version_id", None)
        ),
        "state_digest_count": len(run.state_digests),
        "role_snapshot_count": len(run.role_snapshots),
        "tool_call_count": len(run.tool_calls),
    }


@router.get("/{run_id}/overview")
def get_run_overview(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    run = session.get(Run, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    snapshot_store = MetricsSnapshotStore(session)
    current_snapshot = snapshot_store.get_current(run_id=run_id, scope_type="run", scope_id=run_id)
    metrics = MetricsCollector(session).collect_run(run_id).model_dump(mode="json")
    return {
        "run": model_to_dict(run),
        "overview": metrics["totals"],
        "quality_signal": metrics["quality_signal"],
        "source_snapshot_id": current_snapshot.id if current_snapshot is not None else None,
        "exports": {
            "metrics_report": f"/runs/{run_id}/exports/metrics-report",
            "timeline": f"/runs/{run_id}/exports/timeline",
            "decision_log": f"/runs/{run_id}/exports/decision-log",
            "second_brain_candidates": f"/runs/{run_id}/exports/second-brain-candidates",
            "artifact_bundle_manifest": f"/runs/{run_id}/exports/artifact-bundle-manifest",
            "artifact_bundle": f"/runs/{run_id}/exports/artifact-bundle",
            "metrics_csv": f"/runs/{run_id}/exports/metrics-csv",
            "run_json": f"/runs/{run_id}/exports/run-json",
        },
    }


@router.get("/{run_id}/metrics")
def get_run_metrics(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    if session.get(Run, run_id) is None:
        raise HTTPException(status_code=404, detail="Run not found")
    snapshot = MetricsSnapshotStore(session).get_current(run_id=run_id, scope_type="run", scope_id=run_id)
    metrics = MetricsCollector(session).collect_run(run_id).model_dump(mode="json")
    return {
        "metrics": metrics,
        "source_snapshot_id": snapshot.id if snapshot is not None else None,
    }


@router.get("/{run_id}/metrics/snapshots")
def get_run_metric_snapshots(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    if session.get(Run, run_id) is None:
        raise HTTPException(status_code=404, detail="Run not found")
    snapshots = session.scalars(
        select(MetricsSnapshot)
        .where(MetricsSnapshot.run_id == run_id)
        .order_by(MetricsSnapshot.scope_type.asc(), MetricsSnapshot.scope_id.asc(), MetricsSnapshot.created_at.desc())
    ).all()
    return {"metrics_snapshots": [_snapshot_to_payload(snapshot) for snapshot in snapshots]}


@router.post("/{run_id}/metrics/snapshots/recalculate")
def recalculate_metrics_snapshot(
    run_id: str,
    payload: MetricsSnapshotRecalculatePayload,
    session: Session = Depends(get_db_session),
) -> dict[str, Any]:
    _internal_api_enabled()
    if session.get(Run, run_id) is None:
        raise HTTPException(status_code=404, detail="Run not found")
    collector = MetricsCollector(session, event_store=EventStore(session))
    try:
        if payload.scope_type == "run":
            result = collector.materialize_run_snapshot(
                run_id,
                generated_by=payload.generated_by,
                emit_events=True,
            )
        else:
            result = collector.materialize_scope_snapshot(
                run_id,
                payload.scope_type,
                payload.scope_id or run_id,
                generated_by=payload.generated_by,
                emit_events=True,
            )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    session.commit()
    return {
        "snapshot": _snapshot_to_payload(result.snapshot),
        "action": result.action,
        "previous_snapshot_id": result.previous_snapshot_id,
    }


@router.get("/{run_id}/exports/metrics-report")
def export_metrics_report(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    if session.get(Run, run_id) is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return RunExportService(session).metrics_report(run_id)


@router.get("/{run_id}/exports/timeline")
def export_timeline(
    run_id: str,
    include_audit_events: bool = False,
    session: Session = Depends(get_db_session),
) -> dict[str, Any]:
    if session.get(Run, run_id) is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return RunExportService(session).timeline_export(run_id, include_audit_events=include_audit_events)


@router.get("/{run_id}/exports/decision-log")
def export_decision_log(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    if session.get(Run, run_id) is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return RunExportService(session).decision_log(run_id)


@router.get("/{run_id}/exports/second-brain-candidates")
def export_second_brain_candidates(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    if session.get(Run, run_id) is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return RunExportService(session).second_brain_candidates(run_id)


@router.get("/{run_id}/exports/artifact-bundle-manifest")
def export_artifact_bundle_manifest(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    if session.get(Run, run_id) is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return RunExportService(session).artifact_bundle_manifest(run_id)


@router.get("/{run_id}/exports/artifact-bundle")
def export_artifact_bundle(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    if session.get(Run, run_id) is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return RunExportService(session).artifact_bundle(run_id)


@router.get("/{run_id}/exports/run-json")
def export_run_json(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    if session.get(Run, run_id) is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return RunExportService(session).run_json(run_id)


@router.get("/{run_id}/exports/metrics-csv", response_class=PlainTextResponse)
def export_metrics_csv(run_id: str, session: Session = Depends(get_db_session)) -> PlainTextResponse:
    if session.get(Run, run_id) is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return PlainTextResponse(RunExportService(session).metrics_csv(run_id), media_type="text/csv")


@router.get("/{run_id}/validation/readiness")
def get_validation_readiness(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    if session.get(Run, run_id) is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return ValidationManager(session).evaluate_run(run_id).model_dump(mode="json")


@router.get("/{run_id}/validation/checks")
def get_validation_checks(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    if session.get(Run, run_id) is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return ValidationManager(session).checks_for_run(run_id)


@router.post("/{run_id}/finalize", status_code=status.HTTP_202_ACCEPTED)
def finalize_run(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    _internal_api_enabled()
    settings = get_settings()
    run = session.get(Run, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    event_store = EventStore(session)
    readiness = ValidationManager(session).evaluate_run(run_id)
    dedupe_key = f"manual-run-finalization:{run_id}:{readiness.source_hash}:phase10.v1"
    action = session.scalar(
        select(WorkflowAction).where(WorkflowAction.run_id == run_id, WorkflowAction.dedupe_key == dedupe_key)
    )
    if action is None:
        action = WorkflowAction(
            run_id=run_id,
            trigger_id=None,
            dedupe_key=dedupe_key,
            action_type=WorkflowActionType.RUN_FINALIZATION,
            requested_by="api.post_runs_finalize",
            assigned_to="project_director",
            status=WorkflowActionStatus.PENDING,
            reason="Manual run finalization request.",
            input_payload={
                "source_type": "run",
                "source_id": run_id,
                "manual_request": True,
                "readiness_status": readiness.readiness_status,
                "source_hash": readiness.source_hash,
            },
        )
        session.add(action)
        session.flush()
        event_store.append_event(
            run_id=run_id,
            source_type="workflow_action",
            source_id=action.id,
            event_type=EventType.WORKFLOW_ACTION_CREATED,
            summary=action.reason,
            payload={
                "workflow_action_id": action.id,
                "action_type": action.action_type.value,
                "dedupe_key": action.dedupe_key,
                "manual_request": True,
                "readiness_status": readiness.readiness_status,
            },
        )
    if action.status == WorkflowActionStatus.PENDING:
        dispatcher = ActionDispatcher(
            session=session,
            event_store=event_store,
            goal_engine=GoalEngine(session=session, settings=settings, event_store=event_store),
            settings=settings,
        )
        try:
            action = dispatcher.dispatch_action(action.id)
        except Exception:
            if session.is_active:
                session.commit()
            raise
    session.commit()
    return {
        "workflow_action": model_to_dict(action),
        "readiness": readiness.model_dump(mode="json"),
        "output_payload": action.output_payload,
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


@router.get("/{run_id}/reviews")
def get_reviews(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, list[dict[str, Any]]]:
    reviews = session.scalars(
        select(AgentSession)
        .where(AgentSession.run_id == run_id, AgentSession.output_contract == "review_report")
        .options(
            selectinload(AgentSession.agent),
            selectinload(AgentSession.model_calls),
            selectinload(AgentSession.reviewed_artifact),
            selectinload(AgentSession.reviewed_artifact_version),
        )
        .order_by(AgentSession.created_at.asc())
    ).all()
    return {
        "reviews": [
            {
                **model_to_dict(review),
                "review_id": review.id,
                "agent": model_to_dict(review.agent) if review.agent else None,
                "model_call_ids": [call.id for call in review.model_calls],
                "reviewed_artifact": model_to_dict(review.reviewed_artifact) if review.reviewed_artifact else None,
                "reviewed_artifact_version": (
                    model_to_dict(review.reviewed_artifact_version) if review.reviewed_artifact_version else None
                ),
            }
            for review in reviews
        ]
    }


@router.get("/{run_id}/reviews/{review_id}")
def get_review_detail(run_id: str, review_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    review = session.scalar(
        select(AgentSession)
        .where(AgentSession.run_id == run_id, AgentSession.id == review_id, AgentSession.output_contract == "review_report")
        .options(
            selectinload(AgentSession.agent),
            selectinload(AgentSession.model_calls),
            selectinload(AgentSession.reviewed_artifact),
            selectinload(AgentSession.reviewed_artifact_version),
        )
    )
    if review is None:
        raise HTTPException(status_code=404, detail="Review not found")
    return {
        "review": {
            **model_to_dict(review),
            "agent": model_to_dict(review.agent) if review.agent else None,
            "model_calls": [model_to_dict(call) for call in review.model_calls],
            "reviewed_artifact": model_to_dict(review.reviewed_artifact) if review.reviewed_artifact else None,
            "reviewed_artifact_version": (
                model_to_dict(review.reviewed_artifact_version) if review.reviewed_artifact_version else None
            ),
        }
    }


@router.get("/{run_id}/discussions")
def get_discussions(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, list[dict[str, Any]]]:
    discussions = session.scalars(
        select(Discussion)
        .where(Discussion.run_id == run_id)
        .options(selectinload(Discussion.rounds))
        .order_by(Discussion.created_at.asc())
    ).all()
    return {
        "discussions": [
            {
                **model_to_dict(discussion),
                "round_count": len(discussion.rounds),
            }
            for discussion in discussions
        ]
    }


@router.get("/{run_id}/discussions/{discussion_id}")
def get_discussion_detail(run_id: str, discussion_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    discussion = session.scalar(
        select(Discussion)
        .where(Discussion.run_id == run_id, Discussion.id == discussion_id)
        .options(selectinload(Discussion.rounds))
    )
    if discussion is None:
        raise HTTPException(status_code=404, detail="Discussion not found")
    return {
        "discussion": model_to_dict(discussion),
        "rounds": [model_to_dict(round_item) for round_item in discussion.rounds],
    }


@router.get("/{run_id}/discussions/{discussion_id}/rounds")
def get_discussion_rounds(run_id: str, discussion_id: str, session: Session = Depends(get_db_session)) -> dict[str, list[dict[str, Any]]]:
    discussion = session.scalar(select(Discussion).where(Discussion.run_id == run_id, Discussion.id == discussion_id))
    if discussion is None:
        raise HTTPException(status_code=404, detail="Discussion not found")
    rounds = session.scalars(
        select(DiscussionRound)
        .where(DiscussionRound.discussion_id == discussion_id)
        .order_by(DiscussionRound.round_number.asc(), DiscussionRound.created_at.asc())
    ).all()
    return {"rounds": [model_to_dict(round_item) for round_item in rounds]}


@router.get("/{run_id}/arbitrations")
def get_arbitrations(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, list[dict[str, Any]]]:
    arbitrations = session.scalars(
        select(AgentSession)
        .where(AgentSession.run_id == run_id, AgentSession.output_contract == "arbitration_result")
        .options(selectinload(AgentSession.agent), selectinload(AgentSession.model_calls))
        .order_by(AgentSession.created_at.asc())
    ).all()
    return {
        "arbitrations": [
            {
                **model_to_dict(arbitration),
                "arbitration_id": arbitration.id,
                "agent": model_to_dict(arbitration.agent) if arbitration.agent else None,
                "model_calls": [model_to_dict(call) for call in arbitration.model_calls],
            }
            for arbitration in arbitrations
        ]
    }


@router.get("/{run_id}/artifact-revisions")
def get_artifact_revisions(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, list[dict[str, Any]]]:
    revisions = session.scalars(
        select(ArtifactVersion)
        .join(Artifact, Artifact.id == ArtifactVersion.artifact_id)
        .where(Artifact.run_id == run_id, ArtifactVersion.revised_from_version_id.is_not(None))
        .options(selectinload(ArtifactVersion.artifact), selectinload(ArtifactVersion.revised_from_version))
        .order_by(ArtifactVersion.created_at.asc())
    ).all()
    return {
        "artifact_revisions": [
            {
                **model_to_dict(revision),
                "artifact": model_to_dict(revision.artifact),
                "revised_from_version": (
                    model_to_dict(revision.revised_from_version) if revision.revised_from_version else None
                ),
            }
            for revision in revisions
        ]
    }


@router.get("/{run_id}/marketing")
def get_marketing(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    work_sessions = session.scalars(
        select(WorkSession)
        .where(WorkSession.run_id == run_id, WorkSession.domain == "marketing")
        .options(selectinload(WorkSession.owner_agent))
        .order_by(WorkSession.created_at.asc())
    ).all()
    agent_sessions = session.scalars(
        select(AgentSession)
        .join(Agent, Agent.id == AgentSession.agent_id)
        .where(AgentSession.run_id == run_id, Agent.slug == "marketing_supervisor")
        .options(selectinload(AgentSession.agent), selectinload(AgentSession.model_calls))
        .order_by(AgentSession.created_at.asc())
    ).all()
    return {
        "marketing_work_sessions": [
            {
                **model_to_dict(work_session),
                "owner_agent": model_to_dict(work_session.owner_agent) if work_session.owner_agent else None,
            }
            for work_session in work_sessions
        ],
        "marketing_agent_sessions": [
            {
                **model_to_dict(agent_session),
                "agent": model_to_dict(agent_session.agent) if agent_session.agent else None,
                "model_call_ids": [model_call.id for model_call in agent_session.model_calls],
            }
            for agent_session in agent_sessions
        ],
    }


@router.get("/{run_id}/v1-artifacts")
def get_v1_artifacts(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, list[dict[str, Any]]]:
    artifacts = session.scalars(
        select(Artifact)
        .where(Artifact.run_id == run_id, Artifact.artifact_family == "v1")
        .options(selectinload(Artifact.current_version), selectinload(Artifact.versions))
        .order_by(Artifact.created_at.asc())
    ).all()
    return {
        "artifacts": [
            {
                **model_to_dict(artifact),
                "current_version": model_to_dict(artifact.current_version) if artifact.current_version is not None else None,
                "version_count": len(artifact.versions),
            }
            for artifact in artifacts
        ]
    }


@router.get("/{run_id}/v1-artifacts/readiness")
def get_v1_artifact_readiness(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, list[dict[str, Any]]]:
    artifacts = session.scalars(
        select(Artifact)
        .where(Artifact.run_id == run_id, Artifact.artifact_family == "v1")
        .options(selectinload(Artifact.current_version))
        .order_by(Artifact.created_at.asc())
    ).all()
    return {
        "readiness": [
            {
                "artifact_id": artifact.id,
                "artifact_key": artifact.artifact_key,
                "canonical_key": artifact.canonical_key,
                "artifact_family": artifact.artifact_family,
                "status": artifact.status.value,
                "readiness_payload": (
                    artifact.current_version.readiness_payload if artifact.current_version is not None else None
                ),
                "current_version_id": artifact.current_version_id,
            }
            for artifact in artifacts
        ]
    }


@router.get("/{run_id}/v1-artifacts/gaps")
def get_v1_artifact_gaps(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, list[dict[str, Any]]]:
    artifacts = session.scalars(
        select(Artifact)
        .where(Artifact.run_id == run_id, Artifact.artifact_family == "v1")
        .options(selectinload(Artifact.current_version))
        .order_by(Artifact.created_at.asc())
    ).all()
    return {
        "gaps": [
            {
                "artifact_id": artifact.id,
                "artifact_key": artifact.artifact_key,
                "status": artifact.status.value,
                "gap_payload": artifact.current_version.gap_payload if artifact.current_version is not None else None,
            }
            for artifact in artifacts
        ]
    }


@router.get("/{run_id}/decision-log")
def get_decision_log(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    decision_log_artifact = session.scalar(
        select(Artifact)
        .where(Artifact.run_id == run_id, Artifact.artifact_key == "05_decision_log")
        .options(selectinload(Artifact.current_version))
    )
    decisions = session.scalars(select(Decision).where(Decision.run_id == run_id).order_by(Decision.created_at.asc())).all()
    return {
        "artifact": model_to_dict(decision_log_artifact) if decision_log_artifact is not None else None,
        "current_version": (
            model_to_dict(decision_log_artifact.current_version)
            if decision_log_artifact is not None and decision_log_artifact.current_version is not None
            else None
        ),
        "decisions": [model_to_dict(decision) for decision in decisions],
    }


@router.get("/{run_id}/final-report-readiness")
def get_final_report_readiness(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    artifact = session.scalar(
        select(Artifact)
        .where(Artifact.run_id == run_id, Artifact.artifact_key == "final_report_readiness")
        .options(selectinload(Artifact.current_version), selectinload(Artifact.versions))
    )
    return {
        "artifact": model_to_dict(artifact) if artifact is not None else None,
        "current_version": model_to_dict(artifact.current_version) if artifact is not None and artifact.current_version is not None else None,
        "versions": [model_to_dict(version) for version in artifact.versions] if artifact is not None else [],
    }


@router.get("/{run_id}/final-report")
def get_final_report(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    artifact = session.scalar(
        select(Artifact)
        .where(Artifact.run_id == run_id, Artifact.artifact_key == "07_final_report")
        .options(selectinload(Artifact.current_version), selectinload(Artifact.versions))
    )
    if artifact is None or artifact.current_version is None:
        raise HTTPException(status_code=404, detail="Final report not found")
    return {
        "artifact": model_to_dict(artifact),
        "current_version": {
            **model_to_dict(artifact.current_version),
            "structured_content": artifact.current_version.structured_payload,
            "content_markdown": artifact.current_version.content,
        },
        "version_count": len(artifact.versions),
    }


@router.get("/{run_id}/artifacts")
def get_artifacts(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, list[dict[str, Any]]]:
    artifacts = session.scalars(
        select(Artifact)
        .where(Artifact.run_id == run_id)
        .options(selectinload(Artifact.current_version), selectinload(Artifact.versions))
        .order_by(Artifact.created_at.asc())
    ).all()
    return {
        "artifacts": [
            {
                **model_to_dict(artifact),
                "current_version": model_to_dict(artifact.current_version) if artifact.current_version is not None else None,
                "version_count": len(artifact.versions),
            }
            for artifact in artifacts
        ]
    }


@router.get("/{run_id}/artifacts/{artifact_id}")
def get_artifact_detail(run_id: str, artifact_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    artifact = session.scalar(
        select(Artifact)
        .where(Artifact.run_id == run_id, Artifact.id == artifact_id)
        .options(selectinload(Artifact.current_version), selectinload(Artifact.versions))
    )
    if artifact is None:
        raise HTTPException(status_code=404, detail="Artifact not found")
    return {
        "artifact": model_to_dict(artifact),
        "current_version": model_to_dict(artifact.current_version) if artifact.current_version is not None else None,
        "versions": [model_to_dict(version) for version in artifact.versions],
    }


@router.get("/{run_id}/artifacts/{artifact_id}/versions")
def get_artifact_versions(run_id: str, artifact_id: str, session: Session = Depends(get_db_session)) -> dict[str, list[dict[str, Any]]]:
    artifact = session.scalar(select(Artifact).where(Artifact.run_id == run_id, Artifact.id == artifact_id))
    if artifact is None:
        raise HTTPException(status_code=404, detail="Artifact not found")
    versions = session.scalars(
        select(ArtifactVersion)
        .where(ArtifactVersion.artifact_id == artifact_id)
        .order_by(ArtifactVersion.version_number.asc(), ArtifactVersion.created_at.asc())
    ).all()
    return {"versions": [model_to_dict(version) for version in versions]}


@router.get("/{run_id}/artifacts/{artifact_id}/versions/{version_id}")
def get_artifact_version_detail(
    run_id: str,
    artifact_id: str,
    version_id: str,
    session: Session = Depends(get_db_session),
) -> dict[str, Any]:
    version = session.scalar(
        select(ArtifactVersion)
        .join(Artifact, Artifact.id == ArtifactVersion.artifact_id)
        .where(Artifact.run_id == run_id, Artifact.id == artifact_id, ArtifactVersion.id == version_id)
    )
    if version is None:
        raise HTTPException(status_code=404, detail="Artifact version not found")
    return {"version": model_to_dict(version)}


@router.post("/{run_id}/artifacts/request", status_code=status.HTTP_202_ACCEPTED)
def request_artifact_generation(
    run_id: str,
    payload: ArtifactRequestPayload,
    session: Session = Depends(get_db_session),
) -> dict[str, Any]:
    _internal_api_enabled()
    run = session.get(Run, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    try:
        spec = artifact_spec_by_key(payload.artifact_key)
    except KeyError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    goal = next(
        (
            goal_item
            for goal_item in session.scalars(select(Goal).where(Goal.run_id == run_id).order_by(Goal.created_at.asc())).all()
            if isinstance(goal_item.validation_criteria.get("phase04_artifact"), dict)
            and goal_item.validation_criteria["phase04_artifact"].get("artifact_key") == payload.artifact_key
        ),
        None,
    )
    if goal is None:
        raise HTTPException(status_code=409, detail="Artifact goal is not available yet for this run")
    action = WorkflowAction(
        run_id=run_id,
        trigger_id=None,
        dedupe_key=f"manual-artifact-request:{payload.artifact_key}:{uuid4()}",
        action_type=WorkflowActionType.ARTIFACT_GENERATION,
        requested_by="api.post_runs_artifact_request",
        assigned_to=spec.owner_role,
        status=WorkflowActionStatus.PENDING,
        reason=f"Manual artifact generation request for {payload.artifact_key}.",
        input_payload={
            "source_type": "goal",
            "source_id": goal.id,
            "artifact_key": payload.artifact_key,
            "force_retry_failed": payload.force_retry_failed,
            "manual_request": True,
        },
    )
    session.add(action)
    session.flush()
    EventStore(session).append_event(
        run_id=run_id,
        source_type="workflow_action",
        source_id=action.id,
        event_type=EventType.WORKFLOW_ACTION_CREATED,
        summary=action.reason,
        payload={
            "workflow_action_id": action.id,
            "action_type": action.action_type.value,
            "dedupe_key": action.dedupe_key,
            "manual_request": True,
        },
    )
    session.commit()
    return {"workflow_action": model_to_dict(action)}


@router.post("/{run_id}/reviews/request", status_code=status.HTTP_202_ACCEPTED)
def request_review(
    run_id: str,
    payload: ReviewRequestPayload,
    session: Session = Depends(get_db_session),
) -> dict[str, Any]:
    _internal_api_enabled()
    run = session.get(Run, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    goal = session.get(Goal, payload.goal_id)
    if goal is None or goal.run_id != run_id:
        raise HTTPException(status_code=404, detail="Goal not found")
    action = WorkflowAction(
        run_id=run_id,
        trigger_id=None,
        dedupe_key=f"manual-review-request:{payload.goal_id}:{uuid4()}",
        action_type=WorkflowActionType.REVIEW_TASK,
        requested_by="api.post_runs_review_request",
        assigned_to="review_supervisor",
        status=WorkflowActionStatus.PENDING,
        reason=f"Manual review request for goal {goal.title}.",
        input_payload={
            "source_type": "goal",
            "source_id": payload.goal_id,
            "goal_id": payload.goal_id,
            "review_kind": payload.review_kind,
            "artifact_key": payload.artifact_key,
            "force_retry": payload.force_retry,
            "manual_request": True,
        },
    )
    session.add(action)
    session.flush()
    EventStore(session).append_event(
        run_id=run_id,
        source_type="workflow_action",
        source_id=action.id,
        event_type=EventType.WORKFLOW_ACTION_CREATED,
        summary=action.reason,
        payload={"workflow_action_id": action.id, "action_type": action.action_type.value, "dedupe_key": action.dedupe_key},
    )
    session.commit()
    return {"workflow_action": model_to_dict(action)}


@router.post("/{run_id}/discussions/request", status_code=status.HTTP_202_ACCEPTED)
def request_discussion(
    run_id: str,
    payload: DiscussionRequestPayload,
    session: Session = Depends(get_db_session),
) -> dict[str, Any]:
    _internal_api_enabled()
    run = session.get(Run, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    goal = session.get(Goal, payload.goal_id)
    if goal is None or goal.run_id != run_id:
        raise HTTPException(status_code=404, detail="Goal not found")
    action = WorkflowAction(
        run_id=run_id,
        trigger_id=None,
        dedupe_key=f"manual-discussion-request:{payload.goal_id}:{uuid4()}",
        action_type=WorkflowActionType.CROSS_TEAM_DISCUSSION,
        requested_by="api.post_runs_discussion_request",
        assigned_to="project_director",
        status=WorkflowActionStatus.PENDING,
        reason=f"Manual cross-team discussion request for goal {goal.title}.",
        input_payload={
            "source_type": "goal",
            "source_id": payload.goal_id,
            "goal_id": payload.goal_id,
            "objective": payload.objective,
            "participants": payload.participants,
            "budget_tokens": payload.budget_tokens,
            "max_rounds": payload.max_rounds,
            "source_refs": payload.source_refs,
            "manual_request": True,
        },
    )
    session.add(action)
    session.flush()
    EventStore(session).append_event(
        run_id=run_id,
        source_type="workflow_action",
        source_id=action.id,
        event_type=EventType.WORKFLOW_ACTION_CREATED,
        summary=action.reason,
        payload={"workflow_action_id": action.id, "action_type": action.action_type.value, "dedupe_key": action.dedupe_key},
    )
    session.commit()
    return {"workflow_action": model_to_dict(action)}


@router.post("/{run_id}/arbitrations/request", status_code=status.HTTP_202_ACCEPTED)
def request_arbitration(
    run_id: str,
    payload: ArbitrationRequestPayload,
    session: Session = Depends(get_db_session),
) -> dict[str, Any]:
    _internal_api_enabled()
    run = session.get(Run, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    goal = session.get(Goal, payload.goal_id)
    if goal is None or goal.run_id != run_id:
        raise HTTPException(status_code=404, detail="Goal not found")
    action = WorkflowAction(
        run_id=run_id,
        trigger_id=None,
        dedupe_key=f"manual-arbitration-request:{payload.goal_id}:{uuid4()}",
        action_type=WorkflowActionType.DECISION_ARBITRATION,
        requested_by="api.post_runs_arbitration_request",
        assigned_to="project_director",
        status=WorkflowActionStatus.PENDING,
        reason=f"Manual arbitration request for goal {goal.title}.",
        input_payload={
            "source_type": "goal",
            "source_id": payload.goal_id,
            "goal_id": payload.goal_id,
            "decision_question": payload.decision_question,
            "source_refs": payload.source_refs,
            "artifact_revision_requests": payload.artifact_revision_requests,
            "manual_request": True,
        },
    )
    session.add(action)
    session.flush()
    EventStore(session).append_event(
        run_id=run_id,
        source_type="workflow_action",
        source_id=action.id,
        event_type=EventType.WORKFLOW_ACTION_CREATED,
        summary=action.reason,
        payload={"workflow_action_id": action.id, "action_type": action.action_type.value, "dedupe_key": action.dedupe_key},
    )
    session.commit()
    return {"workflow_action": model_to_dict(action)}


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


@router.get("/{run_id}/sandboxes")
def get_sandboxes(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    sessions = session.scalars(
        select(SandboxSession)
        .where(SandboxSession.run_id == run_id)
        .options(
            selectinload(SandboxSession.commands),
            selectinload(SandboxSession.artifacts),
            selectinload(SandboxSession.tool_calls),
        )
        .order_by(SandboxSession.started_at.asc(), SandboxSession.id.asc())
    ).all()
    return {
        "sandbox_sessions": [
            {
                **model_to_dict(sandbox),
                "commands": [model_to_dict(command) for command in sandbox.commands],
                "artifacts": [model_to_dict(artifact) for artifact in sandbox.artifacts],
                "tool_call_ids": [tool_call.id for tool_call in sandbox.tool_calls],
            }
            for sandbox in sessions
        ]
    }


@router.get("/{run_id}/sandboxes/{sandbox_session_id}/commands")
def get_sandbox_commands(
    run_id: str,
    sandbox_session_id: str,
    session: Session = Depends(get_db_session),
) -> dict[str, Any]:
    sandbox = session.scalar(select(SandboxSession).where(SandboxSession.run_id == run_id, SandboxSession.id == sandbox_session_id))
    if sandbox is None:
        raise HTTPException(status_code=404, detail="Sandbox session not found")
    commands = session.scalars(
        select(SandboxCommand)
        .where(SandboxCommand.sandbox_session_id == sandbox_session_id)
        .order_by(SandboxCommand.created_at.asc())
    ).all()
    return {"commands": [model_to_dict(command) for command in commands]}


@router.get("/{run_id}/sandboxes/{sandbox_session_id}/artifacts")
def get_sandbox_artifacts(
    run_id: str,
    sandbox_session_id: str,
    session: Session = Depends(get_db_session),
) -> dict[str, Any]:
    sandbox = session.scalar(select(SandboxSession).where(SandboxSession.run_id == run_id, SandboxSession.id == sandbox_session_id))
    if sandbox is None:
        raise HTTPException(status_code=404, detail="Sandbox session not found")
    artifacts = session.scalars(
        select(SandboxArtifact)
        .where(SandboxArtifact.sandbox_session_id == sandbox_session_id)
        .order_by(SandboxArtifact.created_at.asc())
    ).all()
    return {"artifacts": [model_to_dict(artifact) for artifact in artifacts]}


@router.get("/{run_id}/tool-calls")
def get_tool_calls(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    calls = session.scalars(select(ToolCall).where(ToolCall.run_id == run_id).order_by(ToolCall.created_at.asc())).all()
    return {"tool_calls": [model_to_dict(call) for call in calls]}


@router.get("/{run_id}/capability-grants")
def get_capability_grants(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    grants = session.scalars(
        select(CapabilityGrant).where(CapabilityGrant.run_id == run_id).order_by(CapabilityGrant.created_at.asc())
    ).all()
    return {"capability_grants": [model_to_dict(grant) for grant in grants]}


@router.get("/{run_id}/repo-tasks")
def get_repo_tasks(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    tasks = session.scalars(select(RepoTask).where(RepoTask.run_id == run_id).order_by(RepoTask.created_at.asc())).all()
    return {"repo_tasks": [model_to_dict(task) for task in tasks]}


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


@router.get("/{run_id}/second-brain")
def get_second_brain(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    atoms = session.scalars(
        select(KnowledgeAtom).where(KnowledgeAtom.run_id == run_id).order_by(KnowledgeAtom.created_at.asc())
    ).all()
    updates = session.scalars(
        select(SecondBrainUpdate).where(SecondBrainUpdate.run_id == run_id).order_by(SecondBrainUpdate.created_at.asc())
    ).all()
    notes = session.scalars(
        select(SecondBrainNote).where(SecondBrainNote.run_id == run_id).order_by(SecondBrainNote.created_at.asc())
    ).all()
    links = session.scalars(
        select(SecondBrainLink).where(SecondBrainLink.run_id == run_id).order_by(SecondBrainLink.created_at.asc())
    ).all()
    store = SecondBrainStore(get_settings().second_brain_path)
    return {
        "store_status": store.verify_store(),
        "knowledge_atoms": [model_to_dict(atom) for atom in atoms],
        "second_brain_updates": [model_to_dict(update) for update in updates],
        "second_brain_notes": [model_to_dict(note) for note in notes],
        "second_brain_links": [model_to_dict(link) for link in links],
    }


@router.get("/{run_id}/second-brain/atoms")
def get_second_brain_atoms(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    atoms = session.scalars(
        select(KnowledgeAtom).where(KnowledgeAtom.run_id == run_id).order_by(KnowledgeAtom.created_at.asc())
    ).all()
    return {"knowledge_atoms": [model_to_dict(atom) for atom in atoms]}


@router.get("/{run_id}/second-brain/updates")
def get_second_brain_updates(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    updates = session.scalars(
        select(SecondBrainUpdate).where(SecondBrainUpdate.run_id == run_id).order_by(SecondBrainUpdate.created_at.asc())
    ).all()
    return {"second_brain_updates": [model_to_dict(update) for update in updates]}


@router.get("/{run_id}/second-brain/notes")
def get_second_brain_notes(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    notes = session.scalars(
        select(SecondBrainNote).where(SecondBrainNote.run_id == run_id).order_by(SecondBrainNote.created_at.asc())
    ).all()
    return {"second_brain_notes": [model_to_dict(note) for note in notes]}


@router.get("/{run_id}/second-brain/notes/{note_id}")
def get_second_brain_note(run_id: str, note_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    note = session.scalar(select(SecondBrainNote).where(SecondBrainNote.run_id == run_id, SecondBrainNote.id == note_id))
    if note is None:
        raise HTTPException(status_code=404, detail="Second Brain note not found")
    return {"second_brain_note": model_to_dict(note)}


@router.get("/{run_id}/second-brain/search")
def search_second_brain(
    run_id: str,
    q: str,
    limit: int = 5,
    scope: str = "run",
    session: Session = Depends(get_db_session),
) -> dict[str, Any]:
    run = session.get(Run, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    if scope not in {"run", "global"}:
        raise HTTPException(status_code=422, detail="scope must be 'run' or 'global'")
    store = SecondBrainStore(get_settings().second_brain_path)
    allowed_note_keys: set[str] | None = None
    if scope == "run":
        allowed_note_keys = {
            note_key
            for note_key in session.scalars(
                select(SecondBrainNote.note_key).where(SecondBrainNote.run_id == run_id)
            ).all()
        }
    return {
        "results": store.search(
            q,
            limit=limit,
            link_depth=1,
            allowed_note_keys=allowed_note_keys,
        ),
        "scope": scope,
    }


@router.get("/{run_id}/second-brain/reflect")
def get_second_brain_reflect(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    updates = session.scalars(
        select(SecondBrainUpdate)
        .where(SecondBrainUpdate.run_id == run_id, SecondBrainUpdate.update_kind == "reflect")
        .order_by(SecondBrainUpdate.created_at.desc())
    ).all()
    return {"reflect_reports": [model_to_dict(update) for update in updates]}


@router.get("/{run_id}/context/state-digest")
def get_state_digest(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    digests = session.scalars(select(StateDigest).where(StateDigest.run_id == run_id).order_by(StateDigest.created_at.asc())).all()
    current = next((digest for digest in reversed(digests) if digest.is_current), None)
    return {
        "current_state_digest": model_to_dict(current) if current else None,
        "state_digests": [model_to_dict(digest) for digest in digests],
    }


@router.get("/{run_id}/context/compressions")
def get_context_compressions(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    actions = session.scalars(
        select(WorkflowAction)
        .where(WorkflowAction.run_id == run_id, WorkflowAction.action_type == WorkflowActionType.CONTEXT_COMPRESSION)
        .order_by(WorkflowAction.created_at.asc())
    ).all()
    return {"context_compressions": [model_to_dict(action) for action in actions]}


@router.get("/{run_id}/context/summaries")
def get_context_summaries(run_id: str, session: Session = Depends(get_db_session)) -> dict[str, Any]:
    work_sessions = session.scalars(
        select(WorkSession).where(WorkSession.run_id == run_id).order_by(WorkSession.created_at.asc())
    ).all()
    discussions = session.scalars(
        select(Discussion).where(Discussion.run_id == run_id).order_by(Discussion.created_at.asc())
    ).all()
    artifacts = session.scalars(
        select(Artifact).where(Artifact.run_id == run_id).options(selectinload(Artifact.versions)).order_by(Artifact.created_at.asc())
    ).all()
    return {
        "work_session_summaries": [
            {"work_session_id": work_session.id, "summary": work_session.summary, "domain": work_session.domain}
            for work_session in work_sessions
            if work_session.summary
        ],
        "discussion_summaries": [
            {"discussion_id": discussion.id, "summary": discussion.summary, "status": discussion.status.value}
            for discussion in discussions
            if discussion.summary
        ],
        "artifact_summaries": [
            {
                "artifact_id": artifact.id,
                "artifact_key": artifact.artifact_key,
                "current_version_id": artifact.current_version_id,
                "summary": artifact.current_version.summary if artifact.current_version else None,
            }
            for artifact in artifacts
            if artifact.current_version is not None and artifact.current_version.summary
        ],
    }
