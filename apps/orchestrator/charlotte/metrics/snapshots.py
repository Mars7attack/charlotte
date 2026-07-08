from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.artifacts.idempotency import stable_hash
from charlotte.metrics.contracts import METRICS_CONTRACT_VERSION, MetricsSnapshotPayload
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import EventType, MetricsSnapshot, Run


SnapshotAction = Literal["created", "reused", "superseded"]


@dataclass(frozen=True)
class SnapshotWriteResult:
    snapshot: MetricsSnapshot
    action: SnapshotAction
    previous_snapshot_id: str | None = None


class MetricsSnapshotStore:
    def __init__(self, session: Session, event_store: EventStore | None = None) -> None:
        self.session = session
        self.event_store = event_store

    @staticmethod
    def dedupe_key(*, run_id: str, scope_type: str, scope_id: str, source_hash: str, contract_version: str) -> str:
        return stable_hash(
            {
                "run_id": run_id,
                "scope_type": scope_type,
                "scope_id": scope_id,
                "source_hash": source_hash,
                "contract_version": contract_version,
            }
        )

    def get_current(self, *, run_id: str, scope_type: str = "run", scope_id: str | None = None) -> MetricsSnapshot | None:
        normalized_scope_id = scope_id or run_id
        return self.session.scalar(
            select(MetricsSnapshot)
            .where(
                MetricsSnapshot.run_id == run_id,
                MetricsSnapshot.scope_type == scope_type,
                MetricsSnapshot.scope_id == normalized_scope_id,
                MetricsSnapshot.contract_version == METRICS_CONTRACT_VERSION,
                MetricsSnapshot.is_current.is_(True),
            )
            .order_by(MetricsSnapshot.created_at.desc())
        )

    def list_current(self, *, run_id: str) -> list[MetricsSnapshot]:
        return self.session.scalars(
            select(MetricsSnapshot)
            .where(
                MetricsSnapshot.run_id == run_id,
                MetricsSnapshot.contract_version == METRICS_CONTRACT_VERSION,
                MetricsSnapshot.is_current.is_(True),
            )
            .order_by(MetricsSnapshot.scope_type.asc(), MetricsSnapshot.scope_id.asc(), MetricsSnapshot.created_at.desc())
        ).all()

    def get_or_create_current(
        self,
        payload: MetricsSnapshotPayload,
        *,
        generated_by: str = "metrics_collector",
        emit_events: bool = False,
    ) -> SnapshotWriteResult:
        scope_id = payload.scope_id or payload.run_id
        dedupe_key = self.dedupe_key(
            run_id=payload.run_id,
            scope_type=payload.scope_type,
            scope_id=scope_id,
            source_hash=payload.source_hash,
            contract_version=payload.schema_version,
        )
        self.session.execute(select(Run.id).where(Run.id == payload.run_id).with_for_update()).scalar_one_or_none()
        if emit_events:
            self._append_event(
                run_id=payload.run_id,
                source_id=None,
                event_type=EventType.METRICS_SNAPSHOT_REQUESTED,
                summary=f"Metrics snapshot requested for {payload.scope_type}.",
                payload={
                    "scope_type": payload.scope_type,
                    "scope_id": scope_id,
                    "source_hash": payload.source_hash,
                    "contract_version": payload.schema_version,
                },
            )

        existing = self.session.scalar(
            select(MetricsSnapshot)
            .where(
                MetricsSnapshot.run_id == payload.run_id,
                MetricsSnapshot.scope_type == payload.scope_type,
                MetricsSnapshot.scope_id == scope_id,
                MetricsSnapshot.source_hash == payload.source_hash,
                MetricsSnapshot.contract_version == payload.schema_version,
            )
            .with_for_update()
        )
        current = self.get_current(run_id=payload.run_id, scope_type=payload.scope_type, scope_id=scope_id)

        if existing is not None:
            if current is not None and current.id != existing.id:
                current.is_current = False
                self.session.flush()
            existing.is_current = True
            existing.dedupe_key = existing.dedupe_key or dedupe_key
            self.session.flush()
            if emit_events:
                self._append_event(
                    run_id=payload.run_id,
                    source_id=existing.id,
                    event_type=EventType.METRICS_SNAPSHOT_REUSED,
                    summary=f"Metrics snapshot reused for {payload.scope_type}.",
                    payload={
                        "metrics_snapshot_id": existing.id,
                        "scope_type": payload.scope_type,
                        "scope_id": scope_id,
                        "source_hash": payload.source_hash,
                    },
                )
            return SnapshotWriteResult(snapshot=existing, action="reused", previous_snapshot_id=current.id if current else None)

        previous_snapshot_id = current.id if current is not None else None
        if current is not None:
            current.is_current = False
            self.session.flush()
            if emit_events:
                self._append_event(
                    run_id=payload.run_id,
                    source_id=current.id,
                    event_type=EventType.METRICS_SNAPSHOT_SUPERSEDED,
                    summary=f"Metrics snapshot superseded for {payload.scope_type}.",
                    payload={
                        "metrics_snapshot_id": current.id,
                        "scope_type": payload.scope_type,
                        "scope_id": scope_id,
                    },
                )

        snapshot = MetricsSnapshot(
            run_id=payload.run_id,
            scope_type=payload.scope_type,
            scope_id=scope_id,
            tokens_in=int(payload.totals.get("input_tokens") or 0),
            tokens_out=int(payload.totals.get("output_tokens") or 0),
            cost_estimate=Decimal(str(payload.totals.get("cost_estimate") or 0)),
            latency_ms=payload.model_metrics.get("latency_ms", {}).get("avg") if isinstance(payload.model_metrics.get("latency_ms"), dict) else None,
            payload=payload.model_dump(mode="json"),
            metrics=payload.model_dump(mode="json"),
            dedupe_key=dedupe_key,
            source_hash=payload.source_hash,
            generated_by=generated_by,
            contract_version=payload.schema_version,
            supersedes_snapshot_id=previous_snapshot_id,
            is_current=True,
        )
        self.session.add(snapshot)
        self.session.flush()
        if emit_events:
            self._append_event(
                run_id=payload.run_id,
                source_id=snapshot.id,
                event_type=EventType.METRICS_SNAPSHOT_CREATED,
                summary=f"Metrics snapshot created for {payload.scope_type}.",
                payload={
                    "metrics_snapshot_id": snapshot.id,
                    "scope_type": payload.scope_type,
                    "scope_id": scope_id,
                    "source_hash": payload.source_hash,
                    "contract_version": payload.schema_version,
                    "supersedes_snapshot_id": previous_snapshot_id,
                },
            )
        return SnapshotWriteResult(snapshot=snapshot, action="created" if previous_snapshot_id is None else "superseded", previous_snapshot_id=previous_snapshot_id)

    def _append_event(
        self,
        *,
        run_id: str,
        source_id: str | None,
        event_type: EventType,
        summary: str,
        payload: dict[str, object],
    ) -> None:
        if self.event_store is None:
            return
        self.event_store.append_event(
            run_id=run_id,
            source_type="metrics",
            source_id=source_id,
            event_type=event_type,
            summary=summary,
            payload=payload,
        )
