from __future__ import annotations

import json
from datetime import UTC, datetime
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from charlotte.graph.state import RunGraphState
from charlotte.persistence.models import GraphCheckpoint, GraphCheckpointStatus

GRAPH_END_NODE = "__end__"

INTERNAL_STATE_KEYS = {
    "resume_from_node",
    "graph_checkpoint_id",
    "checkpoint_resume_from_node",
    "checkpoint_resume_state",
}


@dataclass(slots=True)
class ResumeTarget:
    node_name: str
    state_payload: dict[str, Any]
    checkpoint_id: str


class GraphCheckpointManager:
    def __init__(self, session: Session) -> None:
        self.session = session

    def wrap_node(
        self,
        *,
        graph_name: str,
        node_name: str,
        next_node_name: str | None,
        handler: Callable[[RunGraphState], RunGraphState],
    ) -> Callable[[RunGraphState], RunGraphState]:
        def wrapped(state: RunGraphState) -> RunGraphState:
            run_id = state["run_id"]
            entry_state = self._sanitize_state(state)
            self._create_checkpoint(
                run_id=run_id,
                graph_name=graph_name,
                node_name=node_name,
                resume_node_name=node_name,
                checkpoint_status=GraphCheckpointStatus.ENTERED,
                state_payload=entry_state,
                error_payload=None,
            )

            try:
                result = handler(state)
            except Exception as exc:
                if not self.session.is_active:
                    self.session.rollback()
                self._create_checkpoint(
                    run_id=run_id,
                    graph_name=graph_name,
                    node_name=node_name,
                    resume_node_name=node_name,
                    checkpoint_status=GraphCheckpointStatus.FAILED,
                    state_payload=entry_state,
                    error_payload={
                        "error_type": exc.__class__.__name__,
                        "message": str(exc),
                    },
                )
                self.session.commit()
                raise

            merged_state: RunGraphState = {**state, **(result or {})}
            resume_override = merged_state.pop("checkpoint_resume_from_node", None)
            state_override = merged_state.pop("checkpoint_resume_state", None)
            completed_state = self._sanitize_state(state_override or merged_state)
            self._create_checkpoint(
                run_id=run_id,
                graph_name=graph_name,
                node_name=node_name,
                resume_node_name=resume_override or next_node_name or GRAPH_END_NODE,
                checkpoint_status=GraphCheckpointStatus.COMPLETED,
                state_payload=completed_state,
                error_payload=None,
            )
            self.session.commit()
            return merged_state

        return wrapped

    def latest_resume_target(self, *, run_id: str, graph_name: str) -> ResumeTarget | None:
        latest_sequence = select(func.max(GraphCheckpoint.sequence_number)).where(
            GraphCheckpoint.run_id == run_id,
            GraphCheckpoint.graph_name == graph_name,
        )
        checkpoint = self.session.scalar(
            select(GraphCheckpoint)
            .where(
                GraphCheckpoint.run_id == run_id,
                GraphCheckpoint.graph_name == graph_name,
                GraphCheckpoint.sequence_number == latest_sequence.scalar_subquery(),
            )
            .with_for_update(skip_locked=True)
        )
        if checkpoint is None:
            return None

        if checkpoint.resume_node_name == GRAPH_END_NODE and checkpoint.checkpoint_status == GraphCheckpointStatus.COMPLETED:
            return None
        if checkpoint.consumed_at is not None:
            return None

        resume_node_name = checkpoint.resume_node_name
        state_payload = dict(checkpoint.state_payload or {})
        state_payload["run_id"] = run_id
        state_payload["resume_from_node"] = resume_node_name
        state_payload["graph_checkpoint_id"] = checkpoint.id
        checkpoint.consumed_at = checkpoint.consumed_at or datetime.now(UTC)
        self.session.commit()
        return ResumeTarget(
            node_name=resume_node_name,
            state_payload=state_payload,
            checkpoint_id=checkpoint.id,
        )

    def resume_router(self, *, default_node_name: str, node_names: set[str]) -> Callable[[RunGraphState], str]:
        def route(state: RunGraphState) -> str:
            candidate = state.get("resume_from_node")
            if isinstance(candidate, str) and candidate in node_names:
                return candidate
            return default_node_name

        return route

    def _create_checkpoint(
        self,
        *,
        run_id: str,
        graph_name: str,
        node_name: str,
        resume_node_name: str,
        checkpoint_status: GraphCheckpointStatus,
        state_payload: dict[str, Any],
        error_payload: dict[str, Any] | None,
    ) -> GraphCheckpoint:
        sequence_number = self._next_sequence_number(run_id=run_id, graph_name=graph_name)
        checkpoint = GraphCheckpoint(
            run_id=run_id,
            graph_name=graph_name,
            node_name=node_name,
            resume_node_name=resume_node_name,
            sequence_number=sequence_number,
            checkpoint_status=checkpoint_status,
            state_payload=state_payload,
            error_payload=error_payload,
        )
        self.session.add(checkpoint)
        self.session.flush()
        return checkpoint

    def _next_sequence_number(self, *, run_id: str, graph_name: str) -> int:
        current_max = self.session.scalar(
            select(func.max(GraphCheckpoint.sequence_number)).where(
                GraphCheckpoint.run_id == run_id,
                GraphCheckpoint.graph_name == graph_name,
            )
        )
        return int(current_max or 0) + 1

    def _sanitize_state(self, state: dict[str, Any] | RunGraphState) -> dict[str, Any]:
        filtered = {
            key: value
            for key, value in dict(state).items()
            if key not in INTERNAL_STATE_KEYS
        }
        return json.loads(json.dumps(filtered, default=str))
