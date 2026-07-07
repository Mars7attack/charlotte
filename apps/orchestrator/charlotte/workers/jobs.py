from __future__ import annotations

import logging
from datetime import UTC, datetime

import dramatiq

from charlotte.config.settings import get_settings
from charlotte.graph.bootstrap_observable_run import build_bootstrap_observable_run_graph
from charlotte.graph.goal_control_plane_run import build_goal_control_plane_run_graph
from charlotte.graph.nodes import BootstrapObservableNodes, GoalControlPlaneNodes
from charlotte.persistence.db import SessionLocal
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import EventType, Run, RunStatus, WorkSession, WorkSessionStatus
from charlotte.workers.broker import broker

logger = logging.getLogger(__name__)
settings = get_settings()
worker_config = settings.autonomy_config.get("workers", {})
RUN_ACTOR_TIME_LIMIT_MS = int(worker_config.get("run_time_limit_ms", 3_600_000))
WORK_SESSION_ACTOR_TIME_LIMIT_MS = int(
    worker_config.get("work_session_time_limit_ms", RUN_ACTOR_TIME_LIMIT_MS)
)


def now_utc() -> datetime:
    return datetime.now(UTC)


def _select_graph(run: Run, session) -> tuple[str, object, object]:
    graph_mode = str(run.config.get("graph_mode") or run.mode or "goal_control_plane").strip()
    if graph_mode == "bootstrap_observable":
        nodes = BootstrapObservableNodes(session=session, settings=settings)
        return "bootstrap_observable_run", nodes, build_bootstrap_observable_run_graph(nodes)

    nodes = GoalControlPlaneNodes(session=session, settings=settings)
    return "goal_control_plane_run", nodes, build_goal_control_plane_run_graph(nodes)


def _invoke_run_graph(run_id: str, *, resume: bool = False) -> None:
    with SessionLocal() as session:
        run = session.get(Run, run_id)
        if run is None:
            raise RuntimeError(f"Run {run_id} not found.")
        graph_name, nodes, graph = _select_graph(run, session)
        invoke_state: dict[str, object] = {"run_id": run_id, "graph_mode": run.mode}
        if resume:
            resume_target = nodes.checkpoints.latest_resume_target(run_id=run_id, graph_name=graph_name)
            if resume_target is None:
                logger.info("continue_run.noop", extra={"run_id": run_id, "graph_name": graph_name})
                return
            run.status = RunStatus.RUNNING
            run.stop_reason = None
            run.ended_at = None
            session.commit()
            invoke_state = resume_target.state_payload
        try:
            graph.invoke(invoke_state)
        except Exception as exc:
            logger.exception("run_graph.error", extra={"run_id": run_id})
            if not session.is_active:
                session.rollback()
            run = session.get(Run, run_id)
            if not run or run.status != RunStatus.FAILED:
                nodes.fail_run(
                    run_id=run_id,
                    goal_id=None,
                    reason="worker_error",
                    error_payload={"message": str(exc)},
                )
            return


def _maybe_schedule_continue_run(run_id: str) -> bool:
    with SessionLocal() as session:
        run = session.get(Run, run_id)
        if run is None:
            return False
        if run.status != RunStatus.RUNNING:
            return False
        if str(run.stop_reason or "").strip() != "iteration_limit_reached":
            return False
    continue_run.send(run_id)
    logger.info("continue_run.scheduled", extra={"run_id": run_id, "reason": "iteration_limit_reached"})
    return True


def _run_graph_job(run_id: str, *, resume: bool = False) -> None:
    _invoke_run_graph(run_id, resume=resume)
    _maybe_schedule_continue_run(run_id)


@dramatiq.actor(
    broker=broker,
    queue_name="runs",
    max_retries=0,
    time_limit=RUN_ACTOR_TIME_LIMIT_MS,
)
def start_run(run_id: str) -> None:
    logger.info("start_run.begin", extra={"run_id": run_id})
    _run_graph_job(run_id)
    logger.info("start_run.success", extra={"run_id": run_id})


@dramatiq.actor(
    broker=broker,
    queue_name="runs",
    max_retries=0,
    time_limit=RUN_ACTOR_TIME_LIMIT_MS,
)
def continue_run(run_id: str) -> None:
    logger.info("continue_run.begin", extra={"run_id": run_id})
    _run_graph_job(run_id, resume=True)
    logger.info("continue_run.success", extra={"run_id": run_id})


@dramatiq.actor(
    broker=broker,
    queue_name="work-sessions",
    max_retries=0,
    time_limit=WORK_SESSION_ACTOR_TIME_LIMIT_MS,
)
def run_work_session(work_session_id: str) -> None:
    logger.info("run_work_session.begin", extra={"work_session_id": work_session_id})
    with SessionLocal() as session:
        work_session = session.get(WorkSession, work_session_id)
        if work_session is None:
            raise RuntimeError(f"Work session {work_session_id} not found.")
        if work_session.status in {WorkSessionStatus.COMPLETED, WorkSessionStatus.CANCELLED, WorkSessionStatus.FAILED}:
            return

        event_store = EventStore(session)
        if work_session.status == WorkSessionStatus.CREATED:
            work_session.status = WorkSessionStatus.RUNNING
            work_session.started_at = work_session.started_at or now_utc()
            event_store.append_event(
                run_id=work_session.run_id,
                source_type="work_session",
                source_id=work_session.id,
                event_type=EventType.WORK_SESSION_STARTED,
                summary=f"Work session {work_session.id} started by worker.",
                payload={"work_session_id": work_session.id},
            )

        work_session.status = WorkSessionStatus.COMPLETED
        work_session.summary = work_session.summary or "Phase 02 worker completed the minimal work session."
        work_session.ended_at = now_utc()
        work_session.rollup_report = work_session.rollup_report or {
            "owner": "project_director",
            "goal_id": work_session.goal_id,
            "summary": work_session.summary,
            "findings": [],
            "blockers": [],
            "decisions_proposed": [],
            "recommended_next_action": "review_task",
            "phase_02_placeholder": True,
        }
        event_store.append_event(
            run_id=work_session.run_id,
            source_type="work_session",
            source_id=work_session.id,
            event_type=EventType.WORK_SESSION_COMPLETED,
            summary=f"Work session {work_session.id} completed by worker.",
            payload={"work_session_id": work_session.id},
        )
        session.commit()
    logger.info("run_work_session.success", extra={"work_session_id": work_session_id})
