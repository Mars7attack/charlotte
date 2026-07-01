from __future__ import annotations

import pytest

from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import EventType, GoalStatus, Run, RunStatus


def create_run(db_session):
    run = Run(
        title="Smoke Charlotte",
        initial_prompt="Creer un mini-SaaS pour transformer des cours en fiches.",
        mode="lab",
        status=RunStatus.CREATED,
        global_goal="Bootstrap observable run",
        config={},
    )
    db_session.add(run)
    db_session.commit()
    return run


def test_event_store_appends_event(db_session) -> None:
    run = create_run(db_session)
    store = EventStore(db_session)

    event = store.append_event(
        run_id=run.id,
        source_type="test",
        source_id=run.id,
        event_type=EventType.RUN_CREATED,
        summary="Run created",
        payload={"status": RunStatus.CREATED.value},
    )
    db_session.commit()

    assert event.id is not None
    assert run.events[0].event_type == EventType.RUN_CREATED


def test_events_are_append_only(db_session) -> None:
    run = create_run(db_session)
    store = EventStore(db_session)
    event = store.append_event(
        run_id=run.id,
        source_type="test",
        source_id=run.id,
        event_type=EventType.GOAL_CREATED,
        summary="Goal created",
        payload={"status": GoalStatus.NOT_STARTED.value},
    )
    db_session.commit()

    event.summary = "Changed"
    with pytest.raises(RuntimeError, match="append-only"):
        db_session.commit()
