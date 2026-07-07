from __future__ import annotations

from charlotte.agents.project_director import ensure_project_director_agent
from charlotte.config.settings import get_settings
from charlotte.control_plane import ActionDispatcher, RunCoordinator
from charlotte.goals import GoalEngine, TriggerEngine
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    Decision,
    DecisionStatus,
    DecisionType,
    GoalPriority,
    GoalStatus,
    Run,
    RunStatus,
    SecondBrainNote,
    StateDigest,
    Trigger,
    TriggerStatus,
    TriggerType,
    WorkflowAction,
    WorkflowActionStatus,
    WorkflowActionType,
    WorkSession,
    WorkSessionStatus,
)
from charlotte.review.revision_planner import RevisionPlanner


def seed_control_plane(db_session):
    settings = get_settings()
    event_store = EventStore(db_session)
    project_director = ensure_project_director_agent(db_session, settings)
    run = Run(
        title="Control Plane",
        initial_prompt="Creer un mini-SaaS pour transformer des cours.",
        mode="goal_control_plane",
        status=RunStatus.CREATED,
        global_goal="Control plane goal",
        config={"graph_mode": "goal_control_plane"},
    )
    db_session.add(run)
    db_session.flush()
    goal_engine = GoalEngine(session=db_session, settings=settings, event_store=event_store)
    parent = goal_engine.create_goal(
        run_id=run.id,
        title="Global goal",
        description="Global goal",
        created_by="test",
        priority=GoalPriority.REQUIRED,
        owner_agent_id=project_director.id,
    )
    work_goal = goal_engine.create_goal(
        run_id=run.id,
        parent_goal_id=parent.id,
        title="Blocked but workable",
        description="Blocked goal",
        created_by="test",
        priority=GoalPriority.REQUIRED,
        blockers=[{"label": "Need implementation pass", "critical": True}],
        owner_agent_id=project_director.id,
        initial_status=GoalStatus.IN_PROGRESS,
    )
    arbitration_goal = goal_engine.create_goal(
        run_id=run.id,
        parent_goal_id=parent.id,
        title="Blocked and needs arbitration",
        description="Blocked goal",
        created_by="test",
        priority=GoalPriority.REQUIRED,
        blockers=[{"label": "Need decision", "critical": True, "requires_arbitration": True}],
        owner_agent_id=project_director.id,
        initial_status=GoalStatus.IN_PROGRESS,
    )
    review_goal = goal_engine.create_goal(
        run_id=run.id,
        parent_goal_id=parent.id,
        title="Review ready",
        description="Review goal",
        created_by="test",
        priority=GoalPriority.RECOMMENDED,
        validation_criteria={"checklist": ["outline"], "completed_checklist": ["outline"]},
        owner_agent_id=project_director.id,
        initial_status=GoalStatus.IN_PROGRESS,
    )
    goal_engine.evaluate_goal(work_goal.id, changed_by="test.evaluate")
    goal_engine.evaluate_goal(arbitration_goal.id, changed_by="test.evaluate")
    goal_engine.evaluate_goal(review_goal.id, changed_by="test.evaluate")
    db_session.commit()
    return settings, event_store, run


def test_trigger_engine_and_coordinator_are_idempotent(db_session) -> None:
    settings, event_store, run = seed_control_plane(db_session)
    trigger_engine = TriggerEngine(session=db_session, settings=settings, event_store=event_store)

    first = trigger_engine.derive_for_run(run.id)
    second = trigger_engine.derive_for_run(run.id)
    db_session.commit()

    assert len(first.created) == 3
    assert second.created == []

    coordinator = RunCoordinator(
        session=db_session,
        settings=settings,
        event_store=event_store,
        goal_engine=GoalEngine(session=db_session, settings=settings, event_store=event_store),
    )
    first_actions = coordinator.coordinate_run(run.id)
    second_actions = coordinator.coordinate_run(run.id)
    db_session.commit()

    action_types = {action.action_type for action in first_actions.created_actions}
    assert WorkflowActionType.WORK_SESSION in action_types
    assert WorkflowActionType.DECISION_ARBITRATION in action_types
    assert WorkflowActionType.REVIEW_TASK in action_types
    assert second_actions.created_actions == []
    assert all(trigger.status != TriggerStatus.OPEN for trigger in run.triggers)


def test_dispatcher_creates_work_session_and_decision_once(db_session) -> None:
    settings, event_store, run = seed_control_plane(db_session)
    trigger_engine = TriggerEngine(session=db_session, settings=settings, event_store=event_store)
    trigger_engine.derive_for_run(run.id)
    coordinator = RunCoordinator(
        session=db_session,
        settings=settings,
        event_store=event_store,
        goal_engine=GoalEngine(session=db_session, settings=settings, event_store=event_store),
    )
    coordinator.coordinate_run(run.id)

    dispatcher = ActionDispatcher(
        session=db_session,
        event_store=event_store,
        goal_engine=GoalEngine(session=db_session, settings=settings, event_store=event_store),
    )
    for action in run.workflow_actions:
        dispatcher.dispatch_action(action.id)
        dispatcher.dispatch_action(action.id)
    trigger_engine.derive_for_run(run.id)
    db_session.commit()

    assert len(run.work_sessions) == 1
    assert run.work_sessions[0].status.value == "completed"
    assert len(run.decisions) == 1
    assert run.decisions[0].status == DecisionStatus.PROPOSED
    assert any(trigger.trigger_type == TriggerType.DECISION_PROPOSED for trigger in run.triggers)
    assert all(action.status in {WorkflowActionStatus.COMPLETED, WorkflowActionStatus.SKIPPED} for action in run.workflow_actions)
    assert len(run.tool_calls) >= 2
    review_actions = [action for action in run.workflow_actions if action.action_type == WorkflowActionType.REVIEW_TASK]
    assert len(review_actions) == 1
    assert review_actions[0].output_payload["review_mode"] == "phase02_fallback"


def test_dispatcher_finalizes_phase03_goal_after_domain_work(db_session) -> None:
    settings = get_settings()
    event_store = EventStore(db_session)
    project_director = ensure_project_director_agent(db_session, settings)
    run = Run(
        title="Phase 03 Goal Finalization",
        initial_prompt="Creer un mini-SaaS pour transformer des cours.",
        mode="goal_control_plane",
        status=RunStatus.RUNNING,
        global_goal="Control plane goal",
        config={"graph_mode": "goal_control_plane"},
    )
    db_session.add(run)
    db_session.flush()
    goal_engine = GoalEngine(session=db_session, settings=settings, event_store=event_store)
    goal = goal_engine.create_goal(
        run_id=run.id,
        title="Product discovery scope",
        description="Run the Product work session.",
        created_by="test",
        priority=GoalPriority.REQUIRED,
        owner_agent_id=project_director.id,
        validation_criteria={"manual_review_required": True, "phase03": {"domain": "product"}},
        blockers=[{"label": "Phase 03 product domain session required", "critical": True}],
        initial_status=GoalStatus.BLOCKED,
    )
    db_session.commit()

    dispatcher = ActionDispatcher(
        session=db_session,
        event_store=event_store,
        goal_engine=goal_engine,
    )
    dispatcher._finalize_phase03_goal(goal)
    db_session.commit()

    assert goal.status == GoalStatus.VALIDATED
    assert goal.blockers == []


def test_coordinator_fans_out_artifact_revision_requests_per_artifact(db_session) -> None:
    settings = get_settings()
    event_store = EventStore(db_session)
    project_director = ensure_project_director_agent(db_session, settings)

    run = Run(
        title="Artifact revision fan-out",
        initial_prompt="Creer un mini-SaaS pour transformer des cours.",
        mode="goal_control_plane",
        status=RunStatus.RUNNING,
        global_goal="Fan out revision requests",
        config={"graph_mode": "goal_control_plane"},
    )
    db_session.add(run)
    db_session.flush()
    product_goal = GoalEngine(session=db_session, settings=settings, event_store=event_store).create_goal(
        run_id=run.id,
        title="Artifact generation for 02 Product Scope MVP",
        description="Revise the product scope artifact.",
        created_by="test",
        priority=GoalPriority.REQUIRED,
        owner_agent_id=project_director.id,
        validation_criteria={
            "phase04_artifact": {
                "artifact_key": "02_product_scope_mvp",
                "artifact_type": "product_scope_mvp",
                "contract_name": "product_scope_mvp_artifact",
                "owner_role": "product_supervisor",
                "contract_version": "1.0",
            }
        },
        initial_status=GoalStatus.NEEDS_REVIEW,
    )
    tech_goal = GoalEngine(session=db_session, settings=settings, event_store=event_store).create_goal(
        run_id=run.id,
        title="Artifact generation for 03 Tech Spec",
        description="Revise the tech spec artifact.",
        created_by="test",
        priority=GoalPriority.REQUIRED,
        owner_agent_id=project_director.id,
        validation_criteria={
            "phase06_artifact": {
                "artifact_key": "03_tech_spec",
                "artifact_type": "tech_spec",
                "contract_name": "tech_spec_artifact",
                "owner_role": "cto_supervisor",
                "contract_version": "1.0",
            }
        },
        initial_status=GoalStatus.NEEDS_REVIEW,
    )
    trigger = Trigger(
        run_id=run.id,
        source_event_id=None,
        trigger_type=TriggerType.ARTIFACT_NEEDS_REVISION,
        source_type="agent_session",
        source_id="review-session-1",
        dedupe_key="trigger-artifact-revision-fanout",
        status=TriggerStatus.OPEN,
        reason="Review requested multiple artifact revisions.",
        payload={
            "goal_id": "global-goal",
            "artifact_revision_requests": [
                {
                    "target_artifact_key": "02_product_scope_mvp",
                    "requested_changes": ["Add explicit non-goals."],
                    "reason": "Product scope is missing non-goals.",
                    "severity": "high",
                    "related_decision_ids": [],
                    "source_refs": [],
                },
                {
                    "target_artifact_key": "03_tech_spec",
                    "requested_changes": ["Add bounded contexts and sequence diagrams."],
                    "reason": "Tech spec is missing architecture detail.",
                    "severity": "high",
                    "related_decision_ids": [],
                    "source_refs": [],
                },
                {
                    "requested_changes": ["Ignore incomplete request."],
                    "reason": "This request is malformed.",
                    "severity": "medium",
                    "related_decision_ids": [],
                    "source_refs": [],
                },
            ],
        },
    )
    db_session.add(trigger)
    db_session.commit()

    coordinator = RunCoordinator(
        session=db_session,
        settings=settings,
        event_store=event_store,
        goal_engine=GoalEngine(session=db_session, settings=settings, event_store=event_store),
    )
    result = coordinator.coordinate_run(run.id)
    db_session.commit()

    assert len(result.created_actions) == 2
    created_by_key = {
        action.input_payload["target_artifact_key"]: action
        for action in result.created_actions
    }
    assert set(created_by_key) == {"02_product_scope_mvp", "03_tech_spec"}
    assert created_by_key["02_product_scope_mvp"].assigned_to == "product_supervisor"
    assert created_by_key["03_tech_spec"].assigned_to == "cto_supervisor"
    assert created_by_key["02_product_scope_mvp"].input_payload["source_type"] == "goal"
    assert created_by_key["02_product_scope_mvp"].input_payload["source_id"] == product_goal.id
    assert created_by_key["03_tech_spec"].input_payload["source_type"] == "goal"
    assert created_by_key["03_tech_spec"].input_payload["source_id"] == tech_goal.id
    for action in result.created_actions:
        assert action.action_type == WorkflowActionType.ARTIFACT_REVISION
        assert action.status == WorkflowActionStatus.PENDING
        assert len(action.input_payload["artifact_revision_requests"]) == 1
        assert action.input_payload["artifact_revision_requests"][0]["target_artifact_key"] == action.input_payload["target_artifact_key"]

    stored_actions = db_session.query(WorkflowAction).filter(WorkflowAction.run_id == run.id).all()
    assert len(stored_actions) == 2
    assert trigger.status == TriggerStatus.RESOLVED


def test_coordinator_ignores_global_revision_trigger_without_concrete_requests(db_session) -> None:
    settings = get_settings()
    event_store = EventStore(db_session)
    ensure_project_director_agent(db_session, settings)

    run = Run(
        title="Artifact revision ignored",
        initial_prompt="Creer un mini-SaaS pour transformer des cours.",
        mode="goal_control_plane",
        status=RunStatus.RUNNING,
        global_goal="Ignore ambiguous revisions",
        config={"graph_mode": "goal_control_plane"},
    )
    db_session.add(run)
    db_session.flush()
    trigger = Trigger(
        run_id=run.id,
        source_event_id=None,
        trigger_type=TriggerType.ARTIFACT_NEEDS_REVISION,
        source_type="agent_session",
        source_id="review-session-2",
        dedupe_key="trigger-artifact-revision-empty",
        status=TriggerStatus.OPEN,
        reason="Review requested a revision but did not name a concrete artifact.",
        payload={"goal_id": "global-goal", "artifact_revision_requests": []},
    )
    db_session.add(trigger)
    db_session.commit()

    coordinator = RunCoordinator(
        session=db_session,
        settings=settings,
        event_store=event_store,
        goal_engine=GoalEngine(session=db_session, settings=settings, event_store=event_store),
    )
    result = coordinator.coordinate_run(run.id)
    db_session.commit()

    assert result.created_actions == []
    assert result.ignored_triggers == [trigger.id]
    assert trigger.status == TriggerStatus.IGNORED
    assert db_session.query(WorkflowAction).filter(WorkflowAction.run_id == run.id).count() == 0


def test_revision_planner_does_not_infer_global_cross_artifact_revisions() -> None:
    planner = RevisionPlanner()

    review_report = {
        "review_kind": "cross_artifact_consistency_review",
        "overall_signal": "needs_revision",
        "reviewed_sources": [
            {
                "source_type": "artifact",
                "source_id": "artifact-1",
                "output_contract": "artifact",
                "validation_status": "reviewed",
                "content_hash": "hash-0001",
                "label": "01_project_brief",
                "summary": "Project brief (reviewed)",
            }
        ],
        "recommended_iterations": ["Delay finalization until the artifact set is aligned."],
        "missing_elements": [],
        "final_recommendation": "Delay finalization until the artifact set is aligned.",
        "rationale": "Cross-artifact review should route through discussion before issuing concrete revisions.",
    }

    assert planner.revision_requests_from_review(review_report) == []


def test_revision_planner_still_infers_single_artifact_revision_for_artifact_review() -> None:
    planner = RevisionPlanner()

    review_report = {
        "review_kind": "artifact_quality_review",
        "overall_signal": "needs_revision",
        "reviewed_sources": [
            {
                "source_type": "artifact",
                "source_id": "artifact-2",
                "output_contract": "artifact",
                "validation_status": "ready_for_finalization",
                "content_hash": "hash-0002",
                "label": "02_prd",
                "summary": "PRD (ready_for_finalization)",
            },
            {
                "source_type": "artifact",
                "source_id": "version-2",
                "output_contract": "artifact_version",
                "validation_status": "valid",
                "content_hash": "hash-0002-version",
                "label": "02 PRD",
                "summary": "PRD version 2",
            },
        ],
        "recommended_iterations": ["Add acceptance criteria and explicit success metrics."],
        "missing_elements": [],
        "final_recommendation": "Revise the PRD before finalization.",
        "rationale": "The PRD still lacks acceptance criteria.",
    }

    requests = planner.revision_requests_from_review(review_report)
    assert len(requests) == 1
    assert requests[0]["target_artifact_key"] == "02_prd"
    assert requests[0]["source_artifact_version_id"] == "version-2"


def test_phase07_control_plane_derives_and_executes_context_compression_and_second_brain_update(db_session) -> None:
    settings = get_settings()
    event_store = EventStore(db_session)
    project_director = ensure_project_director_agent(db_session, settings)
    run = Run(
        title="Phase 07 Control Plane",
        initial_prompt="Creer un mini-SaaS pour transformer des cours.",
        mode="goal_control_plane",
        status=RunStatus.RUNNING,
        global_goal="Phase 07 control plane goal",
        config={"graph_mode": "goal_control_plane", "phase": "07"},
    )
    db_session.add(run)
    db_session.flush()
    goal_engine = GoalEngine(session=db_session, settings=settings, event_store=event_store)
    goal = goal_engine.create_goal(
        run_id=run.id,
        title="Phase 07 goal",
        description="Create persistent memory and compressed context.",
        created_by="test",
        priority=GoalPriority.REQUIRED,
        owner_agent_id=project_director.id,
        initial_status=GoalStatus.VALIDATED,
    )
    work_session = WorkSession(
        run_id=run.id,
        workflow_action_id=None,
        owner_agent_id=project_director.id,
        goal_id=goal.id,
        title="Product handoff",
        status=WorkSessionStatus.COMPLETED,
        session_type="product_discovery_scope",
        domain="product",
        input_context_pack_id=None,
        summary="Reusable product scope summary with clear assumptions and open questions.",
        started_at=None,
        ended_at=None,
        rollup_report={"summary": "Reusable product scope summary with clear assumptions and open questions.", "blockers": []},
        source_refs=[],
        dedupe_key="phase07-work-session",
    )
    db_session.add(work_session)
    db_session.flush()
    decision = Decision(
        run_id=run.id,
        workflow_action_id=None,
        goal_id=goal.id,
        source_agent_session_id=None,
        source_work_session_id=work_session.id,
        source_arbitration_agent_session_id=None,
        source_discussion_id=None,
        title="Prisma remains canonical",
        description="Use Prisma as the canonical schema source.",
        status=DecisionStatus.VALIDATED,
        decision_type=DecisionType.ARCHITECTURE,
        owner_agent_id=project_director.id,
        rationale="Phase 07 must preserve the Phase 06 persistence contract.",
        alternatives_considered=[],
        payload={"decision": "prisma_canonical"},
        arbitration_payload=None,
        impacted_artifacts=[],
        impacted_goals=[],
        supersedes_decision_id=None,
        validated_at=None,
    )
    db_session.add(decision)
    db_session.commit()

    trigger_engine = TriggerEngine(session=db_session, settings=settings, event_store=event_store)
    result = trigger_engine.derive_for_run(run.id)
    trigger_types = {trigger.trigger_type for trigger in result.created}
    assert TriggerType.WORK_SESSION_COMPLETED in trigger_types
    assert TriggerType.DECISION_VALIDATED in trigger_types

    coordinator = RunCoordinator(
        session=db_session,
        settings=settings,
        event_store=event_store,
        goal_engine=GoalEngine(session=db_session, settings=settings, event_store=event_store),
    )
    coordination = coordinator.coordinate_run(run.id)
    action_types = {action.action_type for action in coordination.created_actions}
    assert WorkflowActionType.CONTEXT_COMPRESSION in action_types
    assert WorkflowActionType.SECOND_BRAIN_UPDATE in action_types

    dispatcher = ActionDispatcher(
        session=db_session,
        event_store=event_store,
        goal_engine=GoalEngine(session=db_session, settings=settings, event_store=event_store),
    )
    for action in run.workflow_actions:
        dispatcher.dispatch_action(action.id)
    db_session.commit()

    assert db_session.query(SecondBrainNote).filter(SecondBrainNote.run_id == run.id).count() >= 1
    assert any(
        action.action_type == WorkflowActionType.CONTEXT_COMPRESSION and action.output_payload
        for action in run.workflow_actions
    )
    assert any(action.status in {WorkflowActionStatus.COMPLETED, WorkflowActionStatus.SKIPPED} for action in run.workflow_actions)


def test_phase07_second_brain_update_skips_semantic_duplicate_actions(db_session) -> None:
    settings = get_settings()
    event_store = EventStore(db_session)
    project_director = ensure_project_director_agent(db_session, settings)
    run = Run(
        title="Phase 07 Second Brain Semantic Dedupe",
        initial_prompt="Valider le skip semantique du Second Brain.",
        mode="goal_control_plane",
        status=RunStatus.RUNNING,
        global_goal="Semantic dedupe validation",
        config={"graph_mode": "goal_control_plane", "phase": "07"},
    )
    db_session.add(run)
    db_session.flush()
    goal_engine = GoalEngine(session=db_session, settings=settings, event_store=event_store)
    goal = goal_engine.create_goal(
        run_id=run.id,
        title="Semantic dedupe goal",
        description="Skip equivalent second brain updates.",
        created_by="test",
        priority=GoalPriority.REQUIRED,
        owner_agent_id=project_director.id,
        initial_status=GoalStatus.VALIDATED,
    )
    decision = Decision(
        run_id=run.id,
        workflow_action_id=None,
        goal_id=goal.id,
        source_agent_session_id=None,
        source_work_session_id=None,
        source_arbitration_agent_session_id=None,
        source_discussion_id=None,
        title="Prisma canonical semantic dedupe",
        description="Use Prisma as the canonical schema source.",
        status=DecisionStatus.VALIDATED,
        decision_type=DecisionType.ARCHITECTURE,
        owner_agent_id=project_director.id,
        rationale="Equivalent second brain updates should skip cleanly.",
        alternatives_considered=[],
        payload={"decision": "prisma_canonical_semantic_dedupe"},
        arbitration_payload=None,
        impacted_artifacts=[],
        impacted_goals=[{"goal_id": goal.id}],
        supersedes_decision_id=None,
        validated_at=None,
    )
    db_session.add(decision)
    db_session.flush()
    first = WorkflowAction(
        run_id=run.id,
        trigger_id=None,
        dedupe_key="semantic-dedupe-first",
        action_type=WorkflowActionType.SECOND_BRAIN_UPDATE,
        requested_by="test",
        assigned_to="project_director",
        status=WorkflowActionStatus.PENDING,
        reason="First second brain update action.",
        input_payload={"update_kind": "update", "source_type": "decision", "source_id": decision.id},
    )
    second = WorkflowAction(
        run_id=run.id,
        trigger_id=None,
        dedupe_key="semantic-dedupe-second",
        action_type=WorkflowActionType.SECOND_BRAIN_UPDATE,
        requested_by="test",
        assigned_to="project_director",
        status=WorkflowActionStatus.PENDING,
        reason="Second equivalent second brain update action.",
        input_payload={"update_kind": "update", "source_type": "decision", "source_id": decision.id},
    )
    db_session.add_all([first, second])
    db_session.commit()

    dispatcher = ActionDispatcher(
        session=db_session,
        event_store=event_store,
        goal_engine=GoalEngine(session=db_session, settings=settings, event_store=event_store),
    )
    first_result = dispatcher.dispatch_action(first.id)
    db_session.commit()
    second_result = dispatcher.dispatch_action(second.id)
    db_session.commit()

    assert first_result.status == WorkflowActionStatus.COMPLETED
    assert second_result.status == WorkflowActionStatus.SKIPPED
    assert second_result.output_payload["status"] == "skipped"
    assert "reused_update_id" in second_result.output_payload
