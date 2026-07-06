from __future__ import annotations

import importlib.util
import pytest
from sqlalchemy import select

from charlotte.agents.registry import AgentRegistry
from charlotte.artifacts.contracts import artifact_spec_by_key
from charlotte.artifacts.manager import ArtifactManager
from charlotte.artifacts.revisions import ArtifactRevisionService
from charlotte.artifacts.review import ArtifactReviewService
from charlotte.config.settings import get_settings
from charlotte.context.broker import ContextBroker
from charlotte.llm.openrouter import OpenRouterProviderError
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    Agent,
    AgentSession,
    AgentSessionStatus,
    Artifact,
    ArtifactContentFormat,
    ArtifactType,
    ArtifactVersion,
    ArtifactStatus,
    Decision,
    DecisionStatus,
    DecisionType,
    Goal,
    GoalPriority,
    GoalStatus,
    RoleSnapshot,
    RoleSnapshotRole,
    Run,
    RunStatus,
    Trigger,
    TriggerStatus,
    TriggerType,
    ValidationStatus,
    WorkflowAction,
    WorkflowActionStatus,
    WorkflowActionType,
    WorkSession,
    WorkSessionStatus,
)
from charlotte.second_brain.store import SecondBrainStore
from charlotte.goals.engine import GoalEngine

_MIGRATION_SCRIPT_PATH = get_settings().repo_root / "scripts" / "apply_phase04_migration.py"
_MIGRATION_SPEC = importlib.util.spec_from_file_location("apply_phase04_migration", _MIGRATION_SCRIPT_PATH)
assert _MIGRATION_SPEC is not None
assert _MIGRATION_SPEC.loader is not None
_MIGRATION_MODULE = importlib.util.module_from_spec(_MIGRATION_SPEC)
_MIGRATION_SPEC.loader.exec_module(_MIGRATION_MODULE)
split_sql = _MIGRATION_MODULE.split_sql


def test_artifact_manager_is_idempotent_for_identical_sources(db_session) -> None:
    settings = get_settings()
    event_store = EventStore(db_session)
    registry = AgentRegistry(session=db_session, settings=settings, event_store=event_store)
    registry.load_and_sync()

    run = Run(
        title="Phase 04 Artifact Idempotence",
        initial_prompt="Creer un mini-SaaS pour transformer des cours en fiches de revision.",
        mode="goal_control_plane",
        status=RunStatus.RUNNING,
        global_goal="Artifact smoke",
        config={"phase": "04"},
    )
    db_session.add(run)
    db_session.flush()

    project_director = db_session.scalar(select(Agent).where(Agent.slug == "project_director"))
    product_supervisor = db_session.scalar(select(Agent).where(Agent.slug == "product_supervisor"))
    cto_supervisor = db_session.scalar(select(Agent).where(Agent.slug == "cto_supervisor"))
    assert project_director is not None
    assert product_supervisor is not None
    assert cto_supervisor is not None

    goal = Goal(
        run_id=run.id,
        title="Artifact generation for 01 Project Brief",
        description="Generate the first project brief artifact.",
        status=GoalStatus.BLOCKED,
        priority=GoalPriority.REQUIRED,
        owner_agent_id=project_director.id,
        participants=["project_director", "product_supervisor", "cto_supervisor"],
        validation_criteria={
            "manual_review_required": True,
            "phase04_artifact": {
                "artifact_key": "01_project_brief",
                "artifact_type": "project_brief",
                "contract_name": "project_brief_artifact",
                "owner_role": "project_director",
                "contract_version": "1.0",
            },
        },
        blockers=[{"label": "Artifact generation pending", "critical": True}],
        created_by="test",
    )
    db_session.add(goal)
    db_session.flush()

    action = WorkflowAction(
        run_id=run.id,
        trigger_id=None,
        dedupe_key="artifact-action-1",
        action_type=WorkflowActionType.ARTIFACT_GENERATION,
        requested_by="test",
        assigned_to="project_director",
        status=WorkflowActionStatus.RUNNING,
        reason="Generate artifact",
        input_payload={"source_type": "goal", "source_id": goal.id},
    )
    db_session.add(action)
    db_session.flush()

    decision = Decision(
        run_id=run.id,
        workflow_action_id=None,
        goal_id=goal.id,
        source_agent_session_id=None,
        source_work_session_id=None,
        title="Constrain MVP scope",
        description="Keep the MVP narrow.",
        status=DecisionStatus.PROPOSED,
        decision_type=DecisionType.PRODUCT,
        owner_agent_id=project_director.id,
        rationale="Current product signal favors a narrow first release.",
        alternatives_considered=[],
        payload={
            "schema_name": "decision_packet",
            "schema_version": "1.0",
            "contract_version": "1.0",
            "owner": "project_director",
            "risks": ["Scope drift."],
            "impacted_artifacts": [],
            "impacted_goals": [goal.id],
        },
        supersedes_decision_id=None,
    )
    db_session.add(decision)
    db_session.flush()

    product_rollup_id = "11111111-1111-1111-1111-111111111111"
    newer_running_product_rollup_id = "22222222-2222-2222-2222-222222222222"
    db_session.add_all(
        [
            WorkSession(
                id=product_rollup_id,
                run_id=run.id,
                workflow_action_id=None,
                owner_agent_id=product_supervisor.id,
                goal_id=goal.id,
                title="Product rollup",
                status=WorkSessionStatus.COMPLETED,
                session_type="product_discovery_scope",
                domain="product",
                input_context_pack_id=None,
                summary="Product rollup",
                started_at=None,
                ended_at=None,
                rollup_report={
                    "schema_name": "supervisor_rollup_report",
                    "schema_version": "1.0",
                    "contract_version": "1.0",
                    "supervisor": "product_supervisor",
                    "phase": "phase03",
                    "subagents_used": [],
                    "synthesis": "Students need a focused study assistant with flashcards, quizzes, and planning.",
                    "validated_findings": [
                        {
                            "title": "Primary user",
                            "detail": "A student wants to convert notes into study assets quickly.",
                            "confidence": 0.82,
                            "evidence": ["prompt"],
                        }
                    ],
                    "decisions_proposed": [],
                    "decisions_to_arbitrate": [],
                    "risks": ["Scope could expand into a full LMS."],
                    "blockers": [],
                    "open_questions": ["How much import fidelity is needed in the first release?"],
                    "artifacts_created": [],
                    "second_brain_candidates": [],
                    "recommended_next_action": "review_task",
                },
            ),
            WorkSession(
                id=newer_running_product_rollup_id,
                run_id=run.id,
                workflow_action_id=None,
                owner_agent_id=product_supervisor.id,
                goal_id=goal.id,
                title="Product rollup still running",
                status=WorkSessionStatus.RUNNING,
                session_type="product_discovery_scope",
                domain="product",
                input_context_pack_id=None,
                summary="Running product rollup",
                started_at=None,
                ended_at=None,
                rollup_report={},
            ),
            WorkSession(
                run_id=run.id,
                workflow_action_id=None,
                owner_agent_id=cto_supervisor.id,
                goal_id=goal.id,
                title="CTO rollup",
                status=WorkSessionStatus.COMPLETED,
                session_type="cto_architecture_feasibility",
                domain="cto",
                input_context_pack_id=None,
                summary="CTO rollup",
                started_at=None,
                ended_at=None,
                rollup_report={
                    "schema_name": "supervisor_rollup_report",
                    "schema_version": "1.0",
                    "contract_version": "1.0",
                    "supervisor": "cto_supervisor",
                    "phase": "phase03",
                    "subagents_used": [],
                    "synthesis": "A web MVP backed by asynchronous generation and observable jobs is feasible.",
                    "validated_findings": [
                        {
                            "title": "Architecture baseline",
                            "detail": "Keep generation asynchronous and observable.",
                            "confidence": 0.81,
                            "evidence": ["prompt"],
                        }
                    ],
                    "decisions_proposed": [],
                    "decisions_to_arbitrate": [],
                    "risks": ["Generation latency can hurt UX without progress feedback."],
                    "blockers": [],
                    "open_questions": ["Should pasted text be the only MVP ingestion path?"],
                    "artifacts_created": [],
                    "second_brain_candidates": [],
                    "recommended_next_action": "review_task",
                },
            ),
            RoleSnapshot(
                run_id=run.id,
                role=RoleSnapshotRole.PROJECT_DIRECTOR,
                content={"constraints": ["Prisma is canonical.", "Model Router is mandatory."]},
                token_estimate=12,
                supersedes_snapshot_id=None,
            ),
        ]
    )
    db_session.commit()

    manager = ArtifactManager(
        session=db_session,
        event_store=event_store,
        context_broker=ContextBroker(db_session, event_store, SecondBrainStore(settings.second_brain_path)),
    )
    spec = artifact_spec_by_key("01_project_brief")
    second_action = WorkflowAction(
        run_id=run.id,
        trigger_id=None,
        dedupe_key="artifact-action-2",
        action_type=WorkflowActionType.ARTIFACT_GENERATION,
        requested_by="test",
        assigned_to="project_director",
        status=WorkflowActionStatus.RUNNING,
        reason="Generate decision log",
        input_payload={"source_type": "goal", "source_id": goal.id},
    )
    db_session.add(second_action)
    db_session.flush()
    third_action = WorkflowAction(
        run_id=run.id,
        trigger_id=None,
        dedupe_key="artifact-action-3",
        action_type=WorkflowActionType.ARTIFACT_GENERATION,
        requested_by="test",
        assigned_to="project_director",
        status=WorkflowActionStatus.RUNNING,
        reason="Generate artifact again with a different workflow action",
        input_payload={"source_type": "goal", "source_id": goal.id},
    )
    db_session.add(third_action)
    db_session.flush()
    second_spec = artifact_spec_by_key("05_decision_log")

    first = manager.generate_for_goal(run=run, goal=goal, workflow_action=action, spec=spec)
    second = manager.generate_for_goal(run=run, goal=goal, workflow_action=third_action, spec=spec)
    manager.generate_for_goal(run=run, goal=goal, workflow_action=second_action, spec=second_spec)
    db_session.commit()

    assert first.skipped is False
    assert second.skipped is True
    assert first.artifact.status == ArtifactStatus.NEEDS_REVIEW
    versions = manager.list_versions(first.artifact.id)
    assert len(versions) == 1
    assert first.artifact.current_version_id == versions[0].id
    assert versions[0].content_format.value == "markdown"
    assert versions[0].source_refs
    assert any(
        source_ref["source_type"] == "work_session" and source_ref["source_id"] == product_rollup_id
        for source_ref in versions[0].source_refs
    )
    assert all(
        not (source_ref["source_type"] == "work_session" and source_ref["source_id"] == newer_running_product_rollup_id)
        for source_ref in versions[0].source_refs
    )
    assert any(event.event_type.value == "artifact_generation_skipped" for event in run.events)


def test_split_sql_preserves_do_blocks() -> None:
    script = """
DO $$
BEGIN
  CREATE TYPE "ArtifactType" AS ENUM ('project_brief');
EXCEPTION
  WHEN duplicate_object THEN NULL;
END $$;

CREATE TABLE "artifacts" ("id" UUID NOT NULL);
""".strip()
    statements = split_sql(script)
    assert len(statements) == 2
    assert statements[0].startswith("DO $$")
    assert statements[0].endswith("END $$;")
    assert statements[1].startswith('CREATE TABLE "artifacts"')


class FailingModelRouter:
    def chat_for_agent(self, **_: object):
        raise OpenRouterProviderError(
            "provider failed",
            payload={"message": "provider failed", "status_code": 429},
            latency_ms=25,
        )


def test_artifact_review_failure_marks_agent_session_failed(db_session) -> None:
    settings = get_settings()
    event_store = EventStore(db_session)
    registry = AgentRegistry(session=db_session, settings=settings, event_store=event_store)
    registry.load_and_sync()

    review_agent = db_session.scalar(select(Agent).where(Agent.slug == "review_supervisor"))
    owner_agent = db_session.scalar(select(Agent).where(Agent.slug == "project_director"))
    assert review_agent is not None
    assert owner_agent is not None

    run = Run(
        title="Phase 04 Artifact Review Failure",
        initial_prompt="Creer un mini-SaaS pour transformer des cours.",
        mode="goal_control_plane",
        status=RunStatus.RUNNING,
        global_goal="Artifact review failure smoke",
        config={"phase": "04"},
    )
    db_session.add(run)
    db_session.flush()
    goal = Goal(
        run_id=run.id,
        title="Artifact review goal",
        description="Review the project brief artifact.",
        status=GoalStatus.NEEDS_REVIEW,
        priority=GoalPriority.REQUIRED,
        owner_agent_id=owner_agent.id,
        participants=["project_director", "review_supervisor"],
        validation_criteria={
            "phase04_artifact": {
                "artifact_key": "01_project_brief",
                "artifact_type": "project_brief",
                "contract_name": "project_brief_artifact",
                "owner_role": "project_director",
                "contract_version": "1.0",
            }
        },
        blockers=[],
        created_by="test",
    )
    db_session.add(goal)
    db_session.flush()
    action = WorkflowAction(
        run_id=run.id,
        trigger_id=None,
        dedupe_key="artifact-review-action",
        action_type=WorkflowActionType.REVIEW_TASK,
        requested_by="test",
        assigned_to="review_supervisor",
        status=WorkflowActionStatus.RUNNING,
        reason="Review artifact coherence",
        input_payload={"source_type": "goal", "source_id": goal.id},
    )
    db_session.add(action)
    db_session.flush()
    artifact = Artifact(
        run_id=run.id,
        goal_id=goal.id,
        workflow_action_id=action.id,
        name="01 Project Brief",
        artifact_key="01_project_brief",
        artifact_type=ArtifactType.PROJECT_BRIEF,
        status=ArtifactStatus.NEEDS_REVIEW,
        owner_agent_id=owner_agent.id,
        current_version_id=None,
        metadata_payload={},
    )
    db_session.add(artifact)
    db_session.flush()
    version = ArtifactVersion(
        artifact_id=artifact.id,
        version_number=1,
        title="01 Project Brief",
        content="# 01 Project Brief\n\nSummary\n",
        content_format=ArtifactContentFormat.MARKDOWN,
        content_hash="hash-1",
        dedupe_key="dedupe-1",
        source_hash="source-1",
        contract_version="1.0",
        summary="Summary",
        source_refs=[],
        structured_payload={"artifact_type": "project_brief"},
        validation_payload={"artifact_type": "project_brief"},
        validation_status=ValidationStatus.VALID,
        validation_errors=[],
        created_by_agent_id=owner_agent.id,
        source_workflow_action_id=action.id,
        source_work_session_id=None,
        source_agent_session_id=None,
        source_context_pack_id=None,
        source_model_call_id=None,
    )
    db_session.add(version)
    db_session.flush()
    artifact.current_version_id = version.id
    db_session.commit()

    service = ArtifactReviewService(
        session=db_session,
        event_store=event_store,
        context_broker=ContextBroker(db_session, event_store, SecondBrainStore(settings.second_brain_path)),
        model_router=FailingModelRouter(),
        repo_root=settings.repo_root,
    )

    with pytest.raises(OpenRouterProviderError):
        service.review_current_artifact(
            run=run,
            goal=goal,
            workflow_action=action,
            artifact=artifact,
            version=version,
            spec=artifact_spec_by_key("01_project_brief"),
        )
    db_session.commit()

    failed_session = db_session.scalar(
        select(AgentSession)
        .where(AgentSession.run_id == run.id, AgentSession.agent_id == review_agent.id)
        .order_by(AgentSession.created_at.desc())
    )
    assert failed_session is not None
    assert failed_session.status == AgentSessionStatus.FAILED
    event_types = [event.event_type.value for event in run.events]
    assert "agent_session_failed" in event_types
    assert "artifact_review_completed" in event_types


def test_artifact_revision_creates_followup_review_trigger(db_session) -> None:
    settings = get_settings()
    event_store = EventStore(db_session)
    goal_engine = GoalEngine(session=db_session, settings=settings, event_store=event_store)
    registry = AgentRegistry(session=db_session, settings=settings, event_store=event_store)
    registry.load_and_sync()

    owner_agent = db_session.scalar(select(Agent).where(Agent.slug == "project_director"))
    assert owner_agent is not None

    run = Run(
        title="Phase 05 Artifact Revision Follow-up",
        initial_prompt="Creer un mini-SaaS pour transformer des cours.",
        mode="goal_control_plane",
        status=RunStatus.RUNNING,
        global_goal="Artifact revision smoke",
        config={"phase": "05"},
    )
    db_session.add(run)
    db_session.flush()
    goal = Goal(
        run_id=run.id,
        title="Artifact generation for 02 Product Scope MVP",
        description="Revise and review the product scope artifact.",
        status=GoalStatus.NEEDS_REVIEW,
        priority=GoalPriority.REQUIRED,
        owner_agent_id=owner_agent.id,
        participants=["project_director", "review_supervisor"],
        validation_criteria={
            "phase04_artifact": {
                "artifact_key": "02_product_scope_mvp",
                "artifact_type": "product_scope_mvp",
                "contract_name": "product_scope_mvp_artifact",
                "owner_role": "product_supervisor",
                "contract_version": "1.0",
            }
        },
        blockers=[],
        created_by="test",
    )
    db_session.add(goal)
    db_session.flush()
    action = WorkflowAction(
        run_id=run.id,
        trigger_id=None,
        dedupe_key="artifact-revision-action",
        action_type=WorkflowActionType.ARTIFACT_REVISION,
        requested_by="test",
        assigned_to="product_supervisor",
        status=WorkflowActionStatus.RUNNING,
        reason="Revise artifact after a quality signal",
        input_payload={"source_type": "goal", "source_id": goal.id},
    )
    db_session.add(action)
    db_session.commit()

    service = ArtifactRevisionService(
        session=db_session,
        event_store=event_store,
        context_broker=ContextBroker(db_session, event_store, SecondBrainStore(settings.second_brain_path)),
        goal_engine=goal_engine,
    )
    service._create_review_followup_trigger(
        run=run,
        goal=goal,
        workflow_action=action,
        artifact_id="artifact-1",
        artifact_version_id="artifact-version-2",
    )
    db_session.commit()

    trigger = db_session.scalar(
        select(Trigger)
        .where(
            Trigger.run_id == run.id,
            Trigger.trigger_type == TriggerType.GOAL_READY_FOR_REVIEW,
            Trigger.source_type == "artifact_version",
            Trigger.source_id == "artifact-version-2",
        )
        .order_by(Trigger.created_at.desc())
    )
    assert trigger is not None
    assert trigger.status == TriggerStatus.OPEN
    assert trigger.payload["goal_id"] == goal.id
    assert trigger.payload["workflow_action_id"] == action.id


def test_artifact_revision_resolves_target_key_from_revision_requests(db_session) -> None:
    settings = get_settings()
    event_store = EventStore(db_session)
    goal_engine = GoalEngine(session=db_session, settings=settings, event_store=event_store)
    registry = AgentRegistry(session=db_session, settings=settings, event_store=event_store)
    registry.load_and_sync()

    owner_agent = db_session.scalar(select(Agent).where(Agent.slug == "product_supervisor"))
    assert owner_agent is not None

    run = Run(
        title="Phase 06 Revision Target Resolution",
        initial_prompt="Creer un mini-SaaS pour transformer des cours.",
        mode="goal_control_plane",
        status=RunStatus.RUNNING,
        global_goal="Resolve artifact revision target key",
        config={"phase": "06"},
    )
    db_session.add(run)
    db_session.flush()
    goal = Goal(
        run_id=run.id,
        title="Artifact generation for 02 PRD",
        description="Revise the PRD artifact.",
        status=GoalStatus.NEEDS_REVIEW,
        priority=GoalPriority.REQUIRED,
        owner_agent_id=owner_agent.id,
        participants=["product_supervisor", "review_supervisor"],
        validation_criteria={
            "phase06_artifact": {
                "artifact_key": "02_prd",
                "artifact_type": "prd",
                "contract_name": "prd_artifact",
                "owner_role": "product_supervisor",
                "contract_version": "1.0",
            }
        },
        blockers=[],
        created_by="test",
    )
    db_session.add(goal)
    db_session.commit()

    service = ArtifactRevisionService(
        session=db_session,
        event_store=event_store,
        context_broker=ContextBroker(db_session, event_store, SecondBrainStore(settings.second_brain_path)),
        goal_engine=goal_engine,
    )

    assert (
        service._resolve_artifact_key(
            goal=goal,
            revision_payload={
                "artifact_revision_requests": [
                    {
                        "target_artifact_key": "03_tech_spec",
                        "requested_changes": ["Add architecture diagrams."],
                        "reason": "Tech spec is incomplete.",
                        "severity": "high",
                        "related_decision_ids": [],
                        "source_refs": [],
                    }
                ]
            },
        )
        == "03_tech_spec"
    )
    assert service._resolve_artifact_key(goal=goal, revision_payload={}) == "02_prd"
