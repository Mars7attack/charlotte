from __future__ import annotations

from sqlalchemy import select
from fastapi.testclient import TestClient

from charlotte.agents.project_director import ensure_project_director_agent
from charlotte.artifacts.final_report_sources import FinalReportSourceResolver
from charlotte.config.settings import get_settings
from charlotte.control_plane.dispatcher import ActionDispatcher
from charlotte.control_plane.coordinator import RunCoordinator
from charlotte.goals.engine import GoalEngine
from charlotte.goals.triggers import TriggerEngine
from charlotte.metrics.collector import MetricsCollector
from charlotte.metrics.exports import RunExportService
from charlotte.main import app
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    Agent,
    Artifact,
    ArtifactContentFormat,
    ArtifactStatus,
    ArtifactType,
    ArtifactVersion,
    Event,
    EventType,
    Goal,
    GoalPriority,
    GoalStatus,
    Run,
    RunStatus,
    TriggerStatus,
    ValidationStatus,
    WorkflowAction,
    WorkflowActionStatus,
    WorkflowActionType,
)
from charlotte.validation.manager import ValidationManager


CORE_ARTIFACTS = [
    ("01_project_brief", ArtifactType.PROJECT_BRIEF, {"problem_statement": "Learners need a concise revision SaaS.", "mvp_summary": ["Generate revision cards."], "assumptions": ["Sources are persisted."]}),
    ("02_prd", ArtifactType.PRD, {"problem_statement": "Students need structured revision help.", "mvp_scope": ["Import course notes.", "Generate cards."]}),
    ("03_tech_spec", ArtifactType.TECH_SPEC, {"components": ["API orchestrator", "Dashboard cockpit"], "proposed_stack": ["FastAPI", "Next.js"]}),
    ("04_marketing_plan", ArtifactType.MARKETING_PLAN, {"messaging_pillars": ["Save study time"], "acquisition_channels": ["Student communities"]}),
    ("05_backlog", ArtifactType.BACKLOG, {"user_stories": ["As a student, I generate revision cards."], "epics": ["Course import"]}),
    ("06_risk_review", ArtifactType.RISK_REVIEW, {"technical_risks": ["Source quality"], "product_risks": ["Retention"]}),
]


def _create_core_artifact(db_session, *, run: Run, goal: Goal, owner: Agent, artifact_key: str, artifact_type: ArtifactType, payload: dict) -> Artifact:
    artifact = Artifact(
        run_id=run.id,
        goal_id=goal.id,
        workflow_action_id=None,
        name=artifact_key.replace("_", " ").title(),
        artifact_key=artifact_key,
        artifact_type=artifact_type,
        canonical_key=artifact_key,
        artifact_family="v1",
        status=ArtifactStatus.READY_FOR_FINALIZATION,
        owner_agent_id=owner.id,
        current_version_id=None,
        metadata_payload={"artifact_key": artifact_key, "contract_version": "phase10.v1"},
    )
    db_session.add(artifact)
    db_session.flush()
    version = ArtifactVersion(
        artifact_id=artifact.id,
        version_number=1,
        title=artifact.name,
        content=f"# {artifact.name}\n\nReady for finalization.\n",
        content_format=ArtifactContentFormat.MARKDOWN,
        content_hash=f"hash-{artifact_key}",
        dedupe_key=f"dedupe-{artifact_key}",
        source_hash=f"source-{artifact_key}",
        contract_version="phase10.v1",
        summary=f"{artifact_key} summary",
        source_refs=[
            {
                "source_type": "goal",
                "source_id": goal.id,
                "content_hash": f"goal-hash-{artifact_key}",
                "label": goal.title,
            }
        ],
        structured_payload=payload,
        validation_payload=payload,
        validation_status=ValidationStatus.VALID,
        validation_errors=[],
        readiness_payload={"readiness_status": "ready_for_finalization", "known_gaps": [], "readiness_blockers": []},
        gap_payload={"known_gaps": []},
        created_by_agent_id=owner.id,
        source_workflow_action_id=None,
        source_work_session_id=None,
        source_agent_session_id=None,
        source_context_pack_id=None,
        source_model_call_id=None,
    )
    db_session.add(version)
    db_session.flush()
    artifact.current_version_id = version.id
    return artifact


def _create_finalizable_run(db_session) -> Run:
    settings = get_settings()
    owner = ensure_project_director_agent(db_session, settings)
    run = Run(
        title="Phase 10 Finalization Smoke",
        initial_prompt="Creer un mini-SaaS observable puis produire son rapport final.",
        mode="goal_control_plane",
        status=RunStatus.RUNNING,
        global_goal="Finalize Charlotte V1 with source-bound artifacts.",
        config={"phase": "10"},
    )
    db_session.add(run)
    db_session.flush()
    goal = Goal(
        run_id=run.id,
        title="Global goal",
        description="Global finalization goal",
        status=GoalStatus.VALIDATED,
        priority=GoalPriority.REQUIRED,
        owner_agent_id=owner.id,
        participants=["project_director"],
        validation_criteria={"finalizable": True},
        blockers=[],
        created_by="test",
    )
    db_session.add(goal)
    db_session.flush()
    for artifact_key, artifact_type, payload in CORE_ARTIFACTS:
        _create_core_artifact(
            db_session,
            run=run,
            goal=goal,
            owner=owner,
            artifact_key=artifact_key,
            artifact_type=artifact_type,
            payload=payload,
        )
    event_store = EventStore(db_session)
    event_store.append_event(
        run_id=run.id,
        source_type="run",
        source_id=run.id,
        event_type=EventType.RUN_STARTED,
        summary="Run started.",
        payload={"run_id": run.id},
    )
    MetricsCollector(db_session, event_store=event_store).materialize_run_snapshot(
        run.id,
        generated_by="test.phase10",
        emit_events=True,
    )
    db_session.commit()
    return run


def test_phase10_validation_finalization_creates_final_report_and_exports(client, db_session) -> None:
    run = _create_finalizable_run(db_session)
    readiness = ValidationManager(db_session).evaluate_run(run.id)

    assert readiness.readiness_status == "ready", {
        "missing_artifacts": readiness.missing_artifacts,
        "missing_metrics": readiness.missing_metrics,
        "missing_exports": readiness.missing_exports,
        "warnings": readiness.warnings,
        "checks": [check.model_dump(mode="json") for check in readiness.checks],
    }
    assert readiness.can_finalize is True
    assert readiness.missing_artifacts == []
    assert readiness.missing_exports == []
    resolver = FinalReportSourceResolver(db_session)
    bundle = resolver.resolve(run.id)
    assert bundle.source_hash == resolver.resolve(run.id).source_hash
    assert all(len(str(source_ref.get("summary") or "")) <= 600 for source_ref in bundle.source_refs)

    readiness_response = client.get(f"/runs/{run.id}/validation/readiness")
    assert readiness_response.status_code == 200
    assert readiness_response.json()["readiness_status"] == "ready"

    checks_response = client.get(f"/runs/{run.id}/validation/checks")
    assert checks_response.status_code == 200
    assert checks_response.json()["readiness_status"] == "ready"

    finalize_response = client.post(f"/runs/{run.id}/finalize")
    assert finalize_response.status_code == 202
    assert finalize_response.json()["output_payload"]["status"] == "finalized"

    action = db_session.scalar(
        select(WorkflowAction)
        .where(WorkflowAction.run_id == run.id, WorkflowAction.action_type == WorkflowActionType.RUN_FINALIZATION)
        .order_by(WorkflowAction.created_at.desc())
    )
    assert action is not None
    db_session.refresh(run)
    db_session.refresh(action)

    assert run.status == RunStatus.COMPLETED
    assert run.stop_reason == "finalized"
    assert action.status == WorkflowActionStatus.COMPLETED
    assert action.output_payload["status"] == "finalized"

    final_report = db_session.scalar(
        select(Artifact).where(Artifact.run_id == run.id, Artifact.artifact_key == "07_final_report")
    )
    assert final_report is not None
    assert final_report.current_version_id is not None
    assert final_report.current_version.structured_payload["schema_name"] == "final_report_artifact"
    assert final_report.current_version.structured_payload["generated_from_workflow_action_id"] == action.id
    assert final_report.current_version.structured_payload["generated_from_context_pack_id"]
    assert "source-bound" in final_report.current_version.content

    event_types = {
        event.event_type
        for event in db_session.scalars(select(Event).where(Event.run_id == run.id)).all()
    }
    assert EventType.RUN_FINALIZATION_REQUESTED in event_types
    assert EventType.RUN_FINALIZATION_STARTED in event_types
    assert EventType.RUN_FINALIZATION_COMPLETED in event_types
    assert EventType.RUN_COMPLETED in event_types

    exports = RunExportService(db_session)
    bundle_manifest = exports.artifact_bundle_manifest(run.id)
    assert "07_final_report" in {artifact["artifact_key"] for artifact in bundle_manifest["artifacts"]}
    assert exports.artifact_bundle(run.id)["schema_name"] == "artifact_bundle"
    assert "finalization_status" in exports.metrics_csv(run.id)
    assert exports.run_json(run.id)["schema_name"] == "run_json_export"

    current_metrics = MetricsCollector(db_session).collect_run(run.id)
    assert current_metrics.finalization_metrics["latest_status"] == "finalized"
    assert current_metrics.finalization_metrics["final_report_present"] is True


def test_phase10_finalization_trigger_rekeys_when_readiness_changes(db_session) -> None:
    settings = get_settings()
    owner = ensure_project_director_agent(db_session, settings)
    run = Run(
        title="Phase 10 Trigger Recheck",
        initial_prompt="Verifier que la finalisation peut se relancer apres readiness.",
        mode="goal_control_plane",
        status=RunStatus.RUNNING,
        global_goal="Validate retrigger behavior.",
        config={"phase": "10"},
    )
    db_session.add(run)
    db_session.flush()
    goal = Goal(
        run_id=run.id,
        title="Global goal",
        description="Validated goal before artifacts are ready",
        status=GoalStatus.VALIDATED,
        priority=GoalPriority.REQUIRED,
        owner_agent_id=owner.id,
        participants=["project_director"],
        validation_criteria={"finalizable": True},
        blockers=[],
        created_by="test",
    )
    db_session.add(goal)
    db_session.commit()

    event_store = EventStore(db_session)
    trigger_engine = TriggerEngine(session=db_session, settings=settings, event_store=event_store)
    coordinator = RunCoordinator(
        session=db_session,
        settings=settings,
        event_store=event_store,
        goal_engine=GoalEngine(session=db_session, settings=settings, event_store=event_store),
    )

    first = trigger_engine.derive_for_run(run.id).created
    assert len(first) == 1
    first_dedupe_key = first[0].dedupe_key
    coordinator.coordinate_run(run.id)
    db_session.commit()

    for artifact_key, artifact_type, payload in CORE_ARTIFACTS:
        _create_core_artifact(
            db_session,
            run=run,
            goal=goal,
            owner=owner,
            artifact_key=artifact_key,
            artifact_type=artifact_type,
            payload=payload,
        )
    MetricsCollector(db_session, event_store=event_store).materialize_run_snapshot(
        run.id,
        generated_by="test.phase10.retrigger",
        emit_events=True,
    )
    db_session.commit()

    second = [
        trigger
        for trigger in trigger_engine.derive_for_run(run.id).created
        if trigger.trigger_type.value == "all_required_goals_validated"
    ]
    assert len(second) == 1
    assert second[0].dedupe_key != first_dedupe_key
    assert second[0].payload["can_finalize"] is True


def test_manual_finalize_failure_persists_action_and_event(db_session, monkeypatch) -> None:
    run = _create_finalizable_run(db_session)

    def fail_generate(*_, **__):
        raise RuntimeError("synthetic final report failure")

    monkeypatch.setattr("charlotte.artifacts.final_report.FinalReportService.generate", fail_generate)
    failing_client = TestClient(app, raise_server_exceptions=False)

    response = failing_client.post(f"/runs/{run.id}/finalize")
    assert response.status_code == 500

    action = db_session.scalar(
        select(WorkflowAction)
        .where(WorkflowAction.run_id == run.id, WorkflowAction.action_type == WorkflowActionType.RUN_FINALIZATION)
        .order_by(WorkflowAction.created_at.desc())
    )
    assert action is not None
    db_session.refresh(run)
    db_session.refresh(action)

    assert run.status == RunStatus.RUNNING
    assert run.stop_reason == "technical_blocker"
    assert action.status == WorkflowActionStatus.FAILED
    assert "synthetic final report failure" in (action.output_payload or {}).get("error", "")

    retry_response = failing_client.post(f"/runs/{run.id}/finalize")
    assert retry_response.status_code == 500
    actions = db_session.scalars(
        select(WorkflowAction)
        .where(WorkflowAction.run_id == run.id, WorkflowAction.action_type == WorkflowActionType.RUN_FINALIZATION)
        .order_by(WorkflowAction.created_at.asc())
    ).all()
    assert len(actions) == 2

    event_types = {
        event.event_type
        for event in db_session.scalars(select(Event).where(Event.run_id == run.id)).all()
    }
    assert EventType.RUN_FINALIZATION_FAILED in event_types


def test_failed_finalization_reopens_trigger_and_allows_new_action(db_session, monkeypatch) -> None:
    run = _create_finalizable_run(db_session)
    settings = get_settings()
    event_store = EventStore(db_session)
    trigger_engine = TriggerEngine(session=db_session, settings=settings, event_store=event_store)
    coordinator = RunCoordinator(
        session=db_session,
        settings=settings,
        event_store=event_store,
        goal_engine=GoalEngine(session=db_session, settings=settings, event_store=event_store),
    )
    dispatcher = ActionDispatcher(
        session=db_session,
        event_store=event_store,
        goal_engine=GoalEngine(session=db_session, settings=settings, event_store=event_store),
        settings=settings,
    )

    created_triggers = [
        trigger
        for trigger in trigger_engine.derive_for_run(run.id).created
        if trigger.trigger_type.value == "all_required_goals_validated"
    ]
    assert len(created_triggers) == 1
    trigger = created_triggers[0]
    created_actions = [
        action
        for action in coordinator.coordinate_run(run.id).created_actions
        if action.action_type == WorkflowActionType.RUN_FINALIZATION
    ]
    assert len(created_actions) == 1
    action = created_actions[0]

    def fail_generate(*_, **__):
        raise RuntimeError("synthetic final report failure")

    monkeypatch.setattr("charlotte.artifacts.final_report.FinalReportService.generate", fail_generate)

    try:
        dispatcher.dispatch_action(action.id)
    except RuntimeError as exc:
        assert "synthetic final report failure" in str(exc)
    else:
        raise AssertionError("Expected synthetic final report failure.")
    db_session.commit()

    db_session.refresh(trigger)
    db_session.refresh(action)
    assert trigger.status == TriggerStatus.OPEN
    assert action.status == WorkflowActionStatus.FAILED

    retried_actions = [
        retried
        for retried in coordinator.coordinate_run(run.id).created_actions
        if retried.action_type == WorkflowActionType.RUN_FINALIZATION
    ]
    db_session.commit()
    assert len(retried_actions) == 1
    assert retried_actions[0].id != action.id
