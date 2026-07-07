from __future__ import annotations

from charlotte.agents.project_director import ensure_project_director_agent
from charlotte.config.settings import get_settings
from charlotte.goals.engine import GoalEngine
from charlotte.goals.triggers import TriggerEngine
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import GoalPriority, GoalStatus, Run, RunStatus


def seed_run(db_session) -> str:
    settings = get_settings()
    event_store = EventStore(db_session)
    project_director = ensure_project_director_agent(db_session, settings)
    run = Run(
        title="Control API",
        initial_prompt="Prompt",
        mode="goal_control_plane",
        status=RunStatus.CREATED,
        global_goal="Goal",
        config={"graph_mode": "goal_control_plane"},
    )
    db_session.add(run)
    db_session.flush()
    goal_engine = GoalEngine(session=db_session, settings=settings, event_store=event_store)
    goal = goal_engine.create_goal(
        run_id=run.id,
        title="Global goal",
        description="Goal",
        created_by="test",
        priority=GoalPriority.REQUIRED,
        owner_agent_id=project_director.id,
    )
    child = goal_engine.create_goal(
        run_id=run.id,
        parent_goal_id=goal.id,
        title="Review goal",
        description="Review goal",
        created_by="test",
        priority=GoalPriority.RECOMMENDED,
        validation_criteria={"checklist": ["outline"], "completed_checklist": ["outline"]},
        owner_agent_id=project_director.id,
        initial_status=GoalStatus.IN_PROGRESS,
    )
    goal_engine.evaluate_goal(child.id, changed_by="test")
    TriggerEngine(session=db_session, settings=settings, event_store=event_store).derive_for_run(run.id)
    db_session.commit()
    return run.id


def test_control_plane_routes_expose_phase02_entities(client, db_session) -> None:
    run_id = seed_run(db_session)

    assert client.get(f"/runs/{run_id}/goals").status_code == 200
    assert client.get(f"/runs/{run_id}/triggers").status_code == 200
    assert client.get(f"/runs/{run_id}/workflow-actions").status_code == 200
    assert client.get(f"/runs/{run_id}/work-sessions").status_code == 200
    assert client.get(f"/runs/{run_id}/decisions").status_code == 200

    aggregate = client.get(f"/runs/{run_id}/control-plane")
    assert aggregate.status_code == 200
    payload = aggregate.json()
    assert payload["counts"]["goals"] >= 2
    assert payload["counts"]["triggers"] >= 1


def test_control_plane_post_goal_uses_goal_engine(client, db_session) -> None:
    run_id = seed_run(db_session)

    response = client.post(
        f"/runs/{run_id}/goals",
        json={
            "title": "Internal child goal",
            "description": "Created from the internal API",
            "priority": "optional",
        },
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["goal"]["title"] == "Internal child goal"


def test_control_plane_post_goal_returns_404_for_missing_run(client) -> None:
    response = client.post(
        "/runs/00000000-0000-0000-0000-000000000000/goals",
        json={
            "title": "Internal child goal",
            "description": "Created from the internal API",
        },
    )

    assert response.status_code == 404


def test_control_plane_phase07_internal_requests_create_actions(client, db_session) -> None:
    run_id = seed_run(db_session)

    compression_response = client.post(
        f"/runs/{run_id}/context/compress",
        json={"mode": "state_digest"},
    )
    assert compression_response.status_code == 201
    assert compression_response.json()["workflow_actions"][0]["action_type"] == "context_compression"

    second_brain_response = client.post(
        f"/runs/{run_id}/second-brain/update",
        json={"update_kind": "reflect"},
    )
    assert second_brain_response.status_code == 201
    assert second_brain_response.json()["workflow_actions"][0]["action_type"] == "second_brain_update"


def test_control_plane_phase07_internal_requests_are_idempotent(client, db_session) -> None:
    run_id = seed_run(db_session)

    first = client.post(
        f"/runs/{run_id}/context/compress",
        json={"mode": "state_digest"},
    )
    second = client.post(
        f"/runs/{run_id}/context/compress",
        json={"mode": "state_digest"},
    )

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["trigger"]["id"] == second.json()["trigger"]["id"]
    assert first.json()["workflow_actions"][0]["id"] == second.json()["workflow_actions"][0]["id"]
