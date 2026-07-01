from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from charlotte.persistence.models import Event, EventType


class EventStore:
    def __init__(self, session: Session) -> None:
        self.session = session

    def append_event(
        self,
        *,
        run_id: str,
        source_type: str,
        source_id: str | None,
        event_type: EventType | str,
        summary: str,
        payload: dict[str, Any] | None = None,
    ) -> Event:
        event = Event(
            run_id=run_id,
            source_type=source_type,
            source_id=source_id,
            event_type=EventType(event_type),
            summary=summary,
            payload=payload or {},
        )
        self.session.add(event)
        self.session.flush()
        return event
