from __future__ import annotations

from sqlalchemy.orm import Session

from charlotte.metrics.calculators import MetricsCalculator
from charlotte.metrics.contracts import SUPPORTED_METRIC_SCOPES, MetricsSnapshotPayload
from charlotte.metrics.snapshots import MetricsSnapshotStore, SnapshotWriteResult
from charlotte.persistence.event_store import EventStore


class MetricsCollector:
    def __init__(self, session: Session, event_store: EventStore | None = None) -> None:
        self.session = session
        self.calculator = MetricsCalculator(session)
        self.snapshots = MetricsSnapshotStore(session, event_store=event_store)

    def collect_run(self, run_id: str) -> MetricsSnapshotPayload:
        return self.calculator.collect_run(run_id)

    def collect_scope(self, run_id: str, scope_type: str, scope_id: str) -> MetricsSnapshotPayload:
        if scope_type not in SUPPORTED_METRIC_SCOPES:
            raise ValueError(f"Unsupported metrics scope: {scope_type}")
        return self.calculator.collect_scope(run_id, scope_type, scope_id)

    def materialize_run_snapshot(
        self,
        run_id: str,
        *,
        generated_by: str = "metrics_collector",
        emit_events: bool = False,
    ) -> SnapshotWriteResult:
        payload = self.collect_run(run_id)
        return self.snapshots.get_or_create_current(payload, generated_by=generated_by, emit_events=emit_events)

    def materialize_scope_snapshot(
        self,
        run_id: str,
        scope_type: str,
        scope_id: str,
        *,
        generated_by: str = "metrics_collector",
        emit_events: bool = False,
    ) -> SnapshotWriteResult:
        payload = self.collect_scope(run_id, scope_type, scope_id)
        return self.snapshots.get_or_create_current(payload, generated_by=generated_by, emit_events=emit_events)
