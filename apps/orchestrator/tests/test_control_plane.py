from __future__ import annotations

from charlotte.agents.project_director import ensure_project_director_agent
from charlotte.config.settings import get_settings
from charlotte.control_plane import ActionDispatcher, RunCoordinator
from charlotte.goals import GoalEngine, TriggerEngine
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    DecisionStatus,
    GoalPriority,
    GoalStatus,
    Run,
    RunStatus,
    TriggerStatus,
    TriggerType,
    WorkflowActionStatus,
    WorkflowActionType,
)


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
