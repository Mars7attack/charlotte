from __future__ import annotations

import pytest

from charlotte.agents.project_director import ensure_project_director_agent
from charlotte.config.settings import get_settings
from charlotte.goals.engine import GoalCreationSpec, GoalEngine, GoalTransitionError
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import GoalPriority, GoalStatus, Run, RunStatus


def test_goal_engine_creates_child_goal_and_marks_review_ready(db_session) -> None:
    settings = get_settings()
    event_store = EventStore(db_session)
    project_director = ensure_project_director_agent(db_session, settings)
    run = Run(
        title="Phase 02",
        initial_prompt="Creer un mini-SaaS pour transformer des cours.",
        mode="goal_control_plane",
        status=RunStatus.CREATED,
        global_goal="Goal control plane",
        config={"graph_mode": "goal_control_plane"},
    )
    db_session.add(run)
    db_session.flush()

    engine = GoalEngine(session=db_session, settings=settings, event_store=event_store)
    parent = engine.create_goal(
        run_id=run.id,
        title="Global goal",
        description="Global goal",
        created_by="test",
        priority=GoalPriority.REQUIRED,
        owner_agent_id=project_director.id,
    )
    created = engine.create_child_goals(
        parent_goal_id=parent.id,
        created_by="test",
        specs=[
            GoalCreationSpec(
                title="Review child",
                description="Review child",
                priority=GoalPriority.REQUIRED,
                validation_criteria={"checklist": ["outline"], "completed_checklist": ["outline"]},
                owner_agent_id=project_director.id,
                initial_status=GoalStatus.IN_PROGRESS,
            )
        ],
    )

    result = engine.evaluate_goal(created[0].id, changed_by="test.evaluate")
    db_session.commit()

    assert result is not None
    assert created[0].status == GoalStatus.NEEDS_REVIEW
    assert len(created[0].status_history) == 2
    event_types = [event.event_type.value for event in run.events]
    assert "goal_child_created" in event_types
    assert "goal_status_changed" in event_types


def test_goal_engine_rejects_invalid_transition(db_session) -> None:
    settings = get_settings()
    event_store = EventStore(db_session)
    project_director = ensure_project_director_agent(db_session, settings)
    run = Run(
        title="Phase 02",
        initial_prompt="Prompt de test",
        mode="goal_control_plane",
        status=RunStatus.CREATED,
        global_goal="Goal control plane",
        config={},
    )
    db_session.add(run)
    db_session.flush()
    engine = GoalEngine(session=db_session, settings=settings, event_store=event_store)
    goal = engine.create_goal(
        run_id=run.id,
        title="Invalid transition goal",
        description="Goal",
        created_by="test",
        priority=GoalPriority.REQUIRED,
        owner_agent_id=project_director.id,
    )

    with pytest.raises(GoalTransitionError):
        engine.transition_goal(
            goal_id=goal.id,
            new_status=GoalStatus.VALIDATED,
            reason="invalid",
            changed_by="test",
        )


def test_goal_engine_marks_blocked_when_critical_blocker_present(db_session) -> None:
    settings = get_settings()
    event_store = EventStore(db_session)
    project_director = ensure_project_director_agent(db_session, settings)
    run = Run(
        title="Phase 02",
        initial_prompt="Prompt de test",
        mode="goal_control_plane",
        status=RunStatus.CREATED,
        global_goal="Goal control plane",
        config={},
    )
    db_session.add(run)
    db_session.flush()
    engine = GoalEngine(session=db_session, settings=settings, event_store=event_store)
    goal = engine.create_goal(
        run_id=run.id,
        title="Blocked child",
        description="Blocked child",
        created_by="test",
        priority=GoalPriority.REQUIRED,
        blockers=[{"label": "Need decision", "critical": True}],
        owner_agent_id=project_director.id,
        initial_status=GoalStatus.IN_PROGRESS,
    )

    result = engine.evaluate_goal(goal.id, changed_by="test.evaluate")
    db_session.commit()

    assert result is not None
    assert goal.status == GoalStatus.BLOCKED


def test_add_blocker_transitions_goal_and_writes_history(db_session) -> None:
    settings = get_settings()
    event_store = EventStore(db_session)
    project_director = ensure_project_director_agent(db_session, settings)
    run = Run(
        title="Phase 02",
        initial_prompt="Prompt de test",
        mode="goal_control_plane",
        status=RunStatus.CREATED,
        global_goal="Goal control plane",
        config={},
    )
    db_session.add(run)
    db_session.flush()
    engine = GoalEngine(session=db_session, settings=settings, event_store=event_store)
    goal = engine.create_goal(
        run_id=run.id,
        title="Goal with blocker",
        description="Goal",
        created_by="test",
        priority=GoalPriority.RECOMMENDED,
        owner_agent_id=project_director.id,
        initial_status=GoalStatus.IN_PROGRESS,
    )

    engine.add_blocker(
        goal_id=goal.id,
        blocker={"label": "Critical blocker", "critical": True},
        changed_by="test.blocker",
    )
    db_session.commit()

    assert goal.status == GoalStatus.BLOCKED
    assert len(goal.status_history) >= 2
    event_types = [event.event_type.value for event in run.events]
    assert "goal_blocker_added" in event_types
    assert "goal_status_changed" in event_types
