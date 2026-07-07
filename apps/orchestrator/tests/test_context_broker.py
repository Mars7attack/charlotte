from __future__ import annotations

from charlotte.agents.project_director import ensure_project_director_agent
from charlotte.config.settings import get_settings
from charlotte.context.broker import ContextBroker
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import Goal, GoalPriority, GoalStatus, Run, RunStatus
from charlotte.second_brain.store import SecondBrainStore


def test_context_broker_builds_task_pack(db_session) -> None:
    settings = get_settings()
    run = Run(
        title="Smoke Charlotte",
        initial_prompt="Creer un mini-SaaS pour transformer des cours.",
        mode="goal_control_plane",
        status=RunStatus.CREATED,
        global_goal="Bootstrap observable run",
        config={},
    )
    db_session.add(run)
    db_session.flush()
    goal = Goal(
        run_id=run.id,
        title="Bootstrap observable run",
        description="Goal",
        status=GoalStatus.NOT_STARTED,
        priority=GoalPriority.REQUIRED,
        participants=["project_director"],
        validation_criteria={},
        blockers=[],
        created_by="test",
    )
    db_session.add(goal)
    agent = ensure_project_director_agent(db_session, settings)
    db_session.commit()

    broker = ContextBroker(db_session, EventStore(db_session), SecondBrainStore(settings.second_brain_path))
    pack = broker.build_task_context_pack(run=run, goal=goal, agent_id=agent.id)
    db_session.commit()

    assert pack.context_type.value == "task"
    assert '"initial_prompt"' in pack.content
    assert '"second_brain_refs"' in pack.content
    assert '"compression_refs"' in pack.content
    assert any(event.event_type.value == "context_pack_created" for event in run.events)
