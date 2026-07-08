from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from charlotte.metrics.collector import MetricsCollector
from charlotte.metrics.contracts import RunComparisonExport
from charlotte.metrics.snapshots import MetricsSnapshotStore


def now_utc() -> datetime:
    return datetime.now(UTC)


QUALITY_SIGNAL_RANK = {
    "failed": 0,
    "blocked": 1,
    "watch": 2,
    "unknown": 3,
    "healthy": 4,
}

COMPARISON_METRICS = [
    ("cost_estimate", "Cost", "lower"),
    ("duration_ms", "Duration", "lower"),
    ("total_tokens", "Tokens", "lower"),
    ("agent_session_count", "Agent sessions", "neutral"),
    ("tool_call_count", "Tool calls", "neutral"),
    ("model_call_count", "Model calls", "neutral"),
    ("sandbox_session_count", "Sandbox sessions", "neutral"),
    ("sandbox_command_count", "Sandbox commands", "neutral"),
    ("goals_validated", "Goals validated", "higher"),
    ("goals_blocked", "Goals blocked", "lower"),
    ("decisions_validated", "Decisions validated", "neutral"),
    ("decisions_superseded", "Decisions superseded", "lower"),
    ("contradiction_count", "Contradictions", "lower"),
    ("quality_signal", "Quality signal", "higher_quality"),
]


class RunComparisonService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.snapshots = MetricsSnapshotStore(session)
        self.collector = MetricsCollector(session)

    def compare(self, run_ids: list[str]) -> dict[str, Any]:
        normalized_ids = list(dict.fromkeys(run_ids))
        if len(normalized_ids) < 2:
            raise ValueError("Run comparison requires at least two run ids.")
        metrics_by_run: dict[str, dict[str, Any]] = {}
        source_snapshot_ids: dict[str, str | None] = {}
        warnings: list[str] = []
        for run_id in normalized_ids:
            snapshot = self.snapshots.get_current(run_id=run_id, scope_type="run", scope_id=run_id)
            if snapshot is not None:
                metrics = snapshot.metrics if isinstance(snapshot.metrics, dict) else snapshot.payload
                source_snapshot_ids[run_id] = snapshot.id
            else:
                metrics = self.collector.collect_run(run_id).model_dump(mode="json")
                source_snapshot_ids[run_id] = None
                warnings.append(f"snapshot_missing:{run_id}")
            metrics_by_run[run_id] = metrics

        rows = [
            self._comparison_row(
                metric_key=metric_key,
                label=label,
                direction=direction,
                run_ids=normalized_ids,
                metrics_by_run=metrics_by_run,
            )
            for metric_key, label, direction in COMPARISON_METRICS
        ]
        export = RunComparisonExport(
            generated_at=now_utc(),
            run_ids=normalized_ids,
            source_snapshot_ids=source_snapshot_ids,
            rows=rows,
            warnings=warnings,
        )
        return export.model_dump(mode="json")

    def _comparison_row(
        self,
        *,
        metric_key: str,
        label: str,
        direction: str,
        run_ids: list[str],
        metrics_by_run: dict[str, dict[str, Any]],
    ) -> dict[str, Any]:
        values = {run_id: self._metric_value(metrics_by_run[run_id], metric_key) for run_id in run_ids}
        base_run_id = run_ids[0]
        base_value = values[base_run_id]
        deltas: dict[str, dict[str, Any]] = {}
        for run_id in run_ids[1:]:
            value = values[run_id]
            deltas[run_id] = self._delta(base_value, value, direction)
        return {
            "metric": metric_key,
            "label": label,
            "direction": direction,
            "base_run_id": base_run_id,
            "values": values,
            "deltas": deltas,
        }

    def _metric_value(self, metrics: dict[str, Any], metric_key: str) -> Any:
        totals = metrics.get("totals", {}) if isinstance(metrics.get("totals"), dict) else {}
        if metric_key == "quality_signal":
            quality = metrics.get("quality_signal", {}) if isinstance(metrics.get("quality_signal"), dict) else {}
            return quality.get("signal") or totals.get("quality_signal") or "unknown"
        return totals.get(metric_key)

    def _delta(self, base_value: Any, value: Any, direction: str) -> dict[str, Any]:
        if direction == "higher_quality":
            base_rank = QUALITY_SIGNAL_RANK.get(str(base_value), QUALITY_SIGNAL_RANK["unknown"])
            value_rank = QUALITY_SIGNAL_RANK.get(str(value), QUALITY_SIGNAL_RANK["unknown"])
            return {
                "absolute": value_rank - base_rank,
                "relative": None,
                "trend": self._trend(value_rank - base_rank, "higher"),
            }
        if not isinstance(base_value, (int, float)) or not isinstance(value, (int, float)):
            return {"absolute": None, "relative": None, "trend": "unknown"}
        absolute = value - base_value
        relative = absolute / base_value if base_value not in (0, None) else None
        return {
            "absolute": absolute,
            "relative": relative,
            "trend": self._trend(absolute, direction),
        }

    def _trend(self, absolute_delta: float | int, direction: str) -> str:
        if absolute_delta == 0 or direction == "neutral":
            return "neutral"
        if direction == "lower":
            return "better" if absolute_delta < 0 else "worse"
        if direction == "higher":
            return "better" if absolute_delta > 0 else "worse"
        return "unknown"
