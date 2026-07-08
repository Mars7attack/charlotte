from __future__ import annotations

from collections import Counter, defaultdict
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from charlotte.artifacts.idempotency import stable_hash
from charlotte.metrics.contracts import AUDIT_EVENT_TYPES, METRICS_CONTRACT_VERSION, MetricsSnapshotPayload
from charlotte.persistence.models import (
    Agent,
    AgentSession,
    Artifact,
    ArtifactVersion,
    CapabilityGrant,
    ContextPack,
    Decision,
    Discussion,
    Event,
    EventType,
    Goal,
    GoalStatusHistory,
    KnowledgeAtom,
    MetricsSnapshot,
    ModelCall,
    RepoTask,
    RoleSnapshot,
    Run,
    SandboxArtifact,
    SandboxCommand,
    SandboxSession,
    SecondBrainLink,
    SecondBrainNote,
    SecondBrainUpdate,
    StateDigest,
    ToolCall,
    Trigger,
    WorkflowAction,
    WorkSession,
)


def now_utc() -> datetime:
    return datetime.now(UTC)


def status_value(value: Any) -> str:
    return str(getattr(value, "value", value))


def decimal_to_float(value: Decimal | int | float | str | None) -> float:
    if value is None:
        return 0.0
    try:
        return float(Decimal(str(value)))
    except (InvalidOperation, TypeError, ValueError):
        return 0.0


def model_call_cost(call: ModelCall) -> Decimal:
    raw_cost = call.params.get("response_cost") if isinstance(call.params, dict) else None
    if raw_cost is not None:
        try:
            return Decimal(str(raw_cost))
        except (InvalidOperation, TypeError, ValueError):
            pass
    return Decimal(str(call.cost_estimate or 0))


def duration_ms(start: datetime | None, end: datetime | None) -> int | None:
    if start is None or end is None:
        return None
    return max(0, int((end - start).total_seconds() * 1000))


def percentile_95(values: Iterable[int]) -> int | None:
    sorted_values = sorted(value for value in values if value is not None)
    if not sorted_values:
        return None
    index = max(0, min(len(sorted_values) - 1, int((len(sorted_values) - 1) * 0.95)))
    return sorted_values[index]


def count_by_status(items: Iterable[Any], attr_name: str = "status") -> dict[str, int]:
    counts: Counter[str] = Counter()
    for item in items:
        counts[status_value(getattr(item, attr_name, "unknown"))] += 1
    return dict(sorted(counts.items()))


def count_by_value(values: Iterable[Any]) -> dict[str, int]:
    counts: Counter[str] = Counter(status_value(value) for value in values)
    return dict(sorted(counts.items()))


def _dt(value: Any) -> str | None:
    if isinstance(value, datetime):
        return value.isoformat()
    return None


def _source_record(source_type: str, source_id: str, *timestamps: datetime | None) -> dict[str, Any]:
    return {
        "source_type": source_type,
        "source_id": str(source_id),
        "timestamps": sorted(_dt(timestamp) for timestamp in timestamps if timestamp is not None),
    }


def _safe_list_len(value: Any) -> int:
    return len(value) if isinstance(value, list) else 0


class MetricsCalculator:
    def __init__(self, session: Session) -> None:
        self.session = session

    def collect_run(self, run_id: str) -> MetricsSnapshotPayload:
        data = self._load_run_sources(run_id)
        run = data["run"]
        manifest = self.build_source_manifest(run_id, data=data)
        source_hash = stable_hash(manifest["sources"])
        model_metrics = self._model_metrics(data["model_calls"])
        tool_metrics = self._tool_metrics(data["tool_calls"])
        sandbox_metrics = self._sandbox_metrics(
            data["sandbox_sessions"],
            data["sandbox_commands"],
            data["sandbox_artifacts"],
            data["capability_grants"],
            data["repo_tasks"],
        )
        agent_metrics = self._agent_metrics(data["agents"], data["agent_sessions"], data["model_calls"], data["tool_calls"])
        goal_metrics = self._goal_metrics(data["goals"], data["goal_status_history"], data["workflow_actions"], data["decisions"], data["artifacts"])
        discussion_metrics = self._discussion_metrics(data["discussions"], data["model_calls"], data["tool_calls"])
        artifact_metrics = self._artifact_metrics(data["artifacts"], data["artifact_versions"], data["agent_sessions"])
        decision_metrics = self._decision_metrics(data["decisions"])
        contradiction_metrics = self._contradiction_metrics(data["events"], data["agent_sessions"], data["discussions"], data["decisions"])
        second_brain_metrics = self._second_brain_metrics(
            data["knowledge_atoms"],
            data["second_brain_updates"],
            data["second_brain_notes"],
            data["second_brain_links"],
        )
        context_metrics = self._context_metrics(
            data["context_packs"],
            data["state_digests"],
            data["role_snapshots"],
            data["workflow_actions"],
            data["work_sessions"],
            data["discussions"],
            data["artifact_versions"],
        )
        finalization_metrics = self._finalization_metrics(
            data["workflow_actions"],
            data["events"],
            data["artifacts"],
            data["artifact_versions"],
        )
        quality_signal = self._quality_signal(
            run=run,
            model_metrics=model_metrics,
            tool_metrics=tool_metrics,
            sandbox_metrics=sandbox_metrics,
            goal_metrics=goal_metrics,
            contradiction_metrics=contradiction_metrics,
            agent_sessions=data["agent_sessions"],
            second_brain_metrics=second_brain_metrics,
            context_metrics=context_metrics,
            finalization_metrics=finalization_metrics,
        )
        totals = self._totals(
            run=run,
            model_metrics=model_metrics,
            tool_metrics=tool_metrics,
            sandbox_metrics=sandbox_metrics,
            agent_metrics=agent_metrics,
            goal_metrics=goal_metrics,
            discussion_metrics=discussion_metrics,
            artifact_metrics=artifact_metrics,
            decision_metrics=decision_metrics,
            contradiction_metrics=contradiction_metrics,
            second_brain_metrics=second_brain_metrics,
            context_metrics=context_metrics,
            finalization_metrics=finalization_metrics,
            quality_signal=quality_signal,
        )
        return MetricsSnapshotPayload(
            run_id=run_id,
            scope_type="run",
            scope_id=run_id,
            source_hash=source_hash,
            generated_at=now_utc(),
            totals=totals,
            model_metrics=model_metrics,
            tool_metrics=tool_metrics,
            sandbox_metrics=sandbox_metrics,
            agent_metrics=agent_metrics,
            goal_metrics=goal_metrics,
            discussion_metrics=discussion_metrics,
            artifact_metrics=artifact_metrics,
            decision_metrics=decision_metrics,
            contradiction_metrics=contradiction_metrics,
            second_brain_metrics=second_brain_metrics,
            context_metrics=context_metrics,
            finalization_metrics=finalization_metrics,
            quality_signal=quality_signal,
            source_manifest=manifest,
            warnings=manifest["warnings"],
        )

    def collect_scope(self, run_id: str, scope_type: str, scope_id: str) -> MetricsSnapshotPayload:
        run_payload = self.collect_run(run_id)
        scope_metrics = self._scope_metrics(run_id, scope_type, scope_id)
        source_hash = stable_hash(scope_metrics["source_refs"])
        return MetricsSnapshotPayload(
            run_id=run_id,
            scope_type=scope_type,
            scope_id=scope_id,
            source_hash=source_hash,
            generated_at=now_utc(),
            totals=scope_metrics["totals"],
            model_metrics=scope_metrics.get("model_metrics", {}),
            tool_metrics=scope_metrics.get("tool_metrics", {}),
            sandbox_metrics=scope_metrics.get("sandbox_metrics", {}),
            agent_metrics=scope_metrics.get("agent_metrics", {}),
            goal_metrics=scope_metrics.get("goal_metrics", {}),
            discussion_metrics=scope_metrics.get("discussion_metrics", {}),
            artifact_metrics=scope_metrics.get("artifact_metrics", {}),
            decision_metrics=scope_metrics.get("decision_metrics", {}),
            contradiction_metrics=scope_metrics.get("contradiction_metrics", {}),
            second_brain_metrics=scope_metrics.get("second_brain_metrics", {}),
            context_metrics=scope_metrics.get("context_metrics", {}),
            finalization_metrics=scope_metrics.get("finalization_metrics", {}),
            quality_signal=scope_metrics.get("quality_signal", {"signal": "unknown", "reasons": []}),
            source_manifest={
                "contract_version": METRICS_CONTRACT_VERSION,
                "scope_type": scope_type,
                "scope_id": scope_id,
                "sources": scope_metrics["source_refs"],
                "parent_run_source_hash": run_payload.source_hash,
                "warnings": scope_metrics["warnings"],
            },
            warnings=scope_metrics["warnings"],
        )

    def build_source_manifest(self, run_id: str, *, data: dict[str, Any] | None = None) -> dict[str, Any]:
        loaded = data or self._load_run_sources(run_id)
        sources: list[dict[str, Any]] = []
        for table_name, items in loaded.items():
            if table_name == "run":
                run = items
                sources.append(_source_record("runs", run.id, run.created_at, run.updated_at, run.started_at, run.ended_at))
                continue
            if table_name == "metrics_snapshots":
                continue
            if not isinstance(items, list):
                continue
            for item in items:
                if table_name == "events" and status_value(item.event_type) in AUDIT_EVENT_TYPES:
                    continue
                source_id = getattr(item, "id", None)
                if source_id is None:
                    continue
                sources.append(
                    _source_record(
                        table_name,
                        source_id,
                        getattr(item, "created_at", None),
                        getattr(item, "updated_at", None),
                        getattr(item, "started_at", None),
                        getattr(item, "completed_at", None),
                        getattr(item, "ended_at", None),
                        getattr(item, "validated_at", None),
                        getattr(item, "resolved_at", None),
                    )
                )
        sources.sort(key=lambda item: (item["source_type"], item["source_id"], item["timestamps"]))
        return {
            "contract_version": METRICS_CONTRACT_VERSION,
            "run_id": run_id,
            "sources": sources,
            "excluded_event_types": sorted(AUDIT_EVENT_TYPES),
            "warnings": [],
        }

    def _load_run_sources(self, run_id: str) -> dict[str, Any]:
        run = self.session.get(Run, run_id)
        if run is None:
            raise ValueError(f"Run not found: {run_id}")
        return {
            "run": run,
            "agents": self.session.scalars(select(Agent).order_by(Agent.slug.asc())).all(),
            "agent_sessions": self.session.scalars(
                select(AgentSession)
                .where(AgentSession.run_id == run_id)
                .options(selectinload(AgentSession.agent))
                .order_by(AgentSession.created_at.asc())
            ).all(),
            "goals": self.session.scalars(select(Goal).where(Goal.run_id == run_id).order_by(Goal.created_at.asc())).all(),
            "goal_status_history": self.session.scalars(
                select(GoalStatusHistory).join(Goal, Goal.id == GoalStatusHistory.goal_id).where(Goal.run_id == run_id)
            ).all(),
            "events": self.session.scalars(select(Event).where(Event.run_id == run_id).order_by(Event.created_at.asc(), Event.id.asc())).all(),
            "context_packs": self.session.scalars(select(ContextPack).where(ContextPack.run_id == run_id).order_by(ContextPack.created_at.asc())).all(),
            "model_calls": self.session.scalars(
                select(ModelCall)
                .where(ModelCall.run_id == run_id)
                .options(selectinload(ModelCall.agent_session).selectinload(AgentSession.agent))
                .order_by(ModelCall.created_at.asc())
            ).all(),
            "metrics_snapshots": self.session.scalars(
                select(MetricsSnapshot).where(MetricsSnapshot.run_id == run_id).order_by(MetricsSnapshot.created_at.asc())
            ).all(),
            "sandbox_sessions": self.session.scalars(select(SandboxSession).where(SandboxSession.run_id == run_id).order_by(SandboxSession.started_at.asc(), SandboxSession.id.asc())).all(),
            "sandbox_commands": self.session.scalars(
                select(SandboxCommand)
                .join(SandboxSession, SandboxSession.id == SandboxCommand.sandbox_session_id)
                .where(SandboxSession.run_id == run_id)
                .order_by(SandboxCommand.created_at.asc())
            ).all(),
            "sandbox_artifacts": self.session.scalars(select(SandboxArtifact).where(SandboxArtifact.run_id == run_id).order_by(SandboxArtifact.created_at.asc())).all(),
            "capability_grants": self.session.scalars(select(CapabilityGrant).where(CapabilityGrant.run_id == run_id).order_by(CapabilityGrant.created_at.asc())).all(),
            "repo_tasks": self.session.scalars(select(RepoTask).where(RepoTask.run_id == run_id).order_by(RepoTask.created_at.asc())).all(),
            "knowledge_atoms": self.session.scalars(select(KnowledgeAtom).where(KnowledgeAtom.run_id == run_id).order_by(KnowledgeAtom.created_at.asc())).all(),
            "second_brain_updates": self.session.scalars(select(SecondBrainUpdate).where(SecondBrainUpdate.run_id == run_id).order_by(SecondBrainUpdate.created_at.asc())).all(),
            "second_brain_notes": self.session.scalars(select(SecondBrainNote).where(SecondBrainNote.run_id == run_id).order_by(SecondBrainNote.created_at.asc())).all(),
            "second_brain_links": self.session.scalars(select(SecondBrainLink).where(SecondBrainLink.run_id == run_id).order_by(SecondBrainLink.created_at.asc())).all(),
            "state_digests": self.session.scalars(select(StateDigest).where(StateDigest.run_id == run_id).order_by(StateDigest.created_at.asc())).all(),
            "triggers": self.session.scalars(select(Trigger).where(Trigger.run_id == run_id).order_by(Trigger.created_at.asc())).all(),
            "workflow_actions": self.session.scalars(select(WorkflowAction).where(WorkflowAction.run_id == run_id).order_by(WorkflowAction.created_at.asc())).all(),
            "work_sessions": self.session.scalars(
                select(WorkSession)
                .where(WorkSession.run_id == run_id)
                .options(selectinload(WorkSession.owner_agent))
                .order_by(WorkSession.created_at.asc())
            ).all(),
            "decisions": self.session.scalars(
                select(Decision)
                .where(Decision.run_id == run_id)
                .options(selectinload(Decision.owner_agent))
                .order_by(Decision.created_at.asc())
            ).all(),
            "artifacts": self.session.scalars(
                select(Artifact)
                .where(Artifact.run_id == run_id)
                .options(selectinload(Artifact.current_version))
                .order_by(Artifact.created_at.asc())
            ).all(),
            "artifact_versions": self.session.scalars(
                select(ArtifactVersion)
                .join(Artifact, Artifact.id == ArtifactVersion.artifact_id)
                .where(Artifact.run_id == run_id)
                .options(selectinload(ArtifactVersion.artifact))
                .order_by(ArtifactVersion.created_at.asc())
            ).all(),
            "role_snapshots": self.session.scalars(select(RoleSnapshot).where(RoleSnapshot.run_id == run_id).order_by(RoleSnapshot.created_at.asc())).all(),
            "tool_calls": self.session.scalars(select(ToolCall).where(ToolCall.run_id == run_id).order_by(ToolCall.created_at.asc())).all(),
            "discussions": self.session.scalars(
                select(Discussion)
                .where(Discussion.run_id == run_id)
                .options(selectinload(Discussion.rounds))
                .order_by(Discussion.created_at.asc())
            ).all(),
        }

    def _model_metrics(self, calls: list[ModelCall]) -> dict[str, Any]:
        latencies = [call.latency_ms for call in calls if call.latency_ms is not None]
        by_status = count_by_status(calls)
        by_provider = count_by_value(call.provider for call in calls)
        by_model = count_by_value(call.model for call in calls)
        total_cost = sum((model_call_cost(call) for call in calls), start=Decimal("0"))
        return {
            "call_count": len(calls),
            "by_status": by_status,
            "by_provider": by_provider,
            "by_model": by_model,
            "input_tokens": sum(call.input_tokens or 0 for call in calls),
            "output_tokens": sum(call.output_tokens or 0 for call in calls),
            "total_tokens": sum((call.input_tokens or 0) + (call.output_tokens or 0) for call in calls),
            "cost_estimate": decimal_to_float(total_cost),
            "latency_ms": {
                "avg": int(sum(latencies) / len(latencies)) if latencies else None,
                "min": min(latencies) if latencies else None,
                "max": max(latencies) if latencies else None,
                "p95": percentile_95(latencies),
            },
            "failed_count": by_status.get("failed", 0),
        }

    def _tool_metrics(self, tool_calls: list[ToolCall]) -> dict[str, Any]:
        durations = [call.duration_ms for call in tool_calls if call.duration_ms is not None]
        by_name: dict[str, dict[str, Any]] = defaultdict(lambda: {"count": 0, "by_status": Counter(), "duration_ms": 0})
        for call in tool_calls:
            entry = by_name[call.tool_name]
            entry["count"] += 1
            entry["by_status"][status_value(call.status)] += 1
            entry["duration_ms"] += call.duration_ms or 0
        return {
            "call_count": len(tool_calls),
            "by_status": count_by_status(tool_calls),
            "by_name": {
                name: {**value, "by_status": dict(sorted(value["by_status"].items()))}
                for name, value in sorted(by_name.items())
            },
            "duration_ms": {
                "avg": int(sum(durations) / len(durations)) if durations else None,
                "min": min(durations) if durations else None,
                "max": max(durations) if durations else None,
                "p95": percentile_95(durations),
            },
            "denied_count": sum(1 for call in tool_calls if status_value(call.status) == "denied"),
            "skipped_count": sum(1 for call in tool_calls if status_value(call.status) == "skipped"),
            "failed_count": sum(1 for call in tool_calls if status_value(call.status) == "failed"),
            "completed_count": sum(1 for call in tool_calls if status_value(call.status) == "completed"),
        }

    def _sandbox_metrics(
        self,
        sessions: list[SandboxSession],
        commands: list[SandboxCommand],
        artifacts: list[SandboxArtifact],
        grants: list[CapabilityGrant],
        repo_tasks: list[RepoTask],
    ) -> dict[str, Any]:
        command_durations = [command.duration_ms for command in commands if command.duration_ms is not None]
        changed_files = sum(_safe_list_len(command.files_changed) for command in commands)
        artifacts_created = sum(_safe_list_len(command.artifacts_created) for command in commands)
        return {
            "session_count": len(sessions),
            "provider_counts": count_by_value(session.provider for session in sessions),
            "session_by_status": count_by_status(sessions),
            "command_count": len(commands),
            "command_by_status": count_by_status(commands),
            "command_failures": sum(1 for command in commands if status_value(command.status) in {"failed", "timed_out", "denied"}),
            "exit_codes": count_by_value(command.exit_code if command.exit_code is not None else "n/a" for command in commands),
            "command_duration_ms": {
                "avg": int(sum(command_durations) / len(command_durations)) if command_durations else None,
                "min": min(command_durations) if command_durations else None,
                "max": max(command_durations) if command_durations else None,
                "p95": percentile_95(command_durations),
            },
            "files_changed_count": changed_files,
            "command_artifacts_created_count": artifacts_created,
            "sandbox_artifact_count": len(artifacts),
            "capability_grant_count": len(grants),
            "capability_grants_by_status": count_by_status(grants),
            "grants_denied": sum(1 for grant in grants if status_value(grant.status) == "denied"),
            "repo_task_count": len(repo_tasks),
            "repo_tasks_by_status": count_by_value(task.status for task in repo_tasks),
            "github_operation_count": sum(1 for task in repo_tasks if task.github_pr_url),
            "prototype_artifact_count": sum(1 for artifact in artifacts if artifact.artifact_type == "prototype"),
        }

    def _agent_metrics(
        self,
        agents: list[Agent],
        sessions: list[AgentSession],
        model_calls: list[ModelCall],
        tool_calls: list[ToolCall],
    ) -> dict[str, Any]:
        by_agent: dict[str, dict[str, Any]] = {
            agent.id: {
                "agent_id": agent.id,
                "slug": agent.slug,
                "role": agent.role,
                "label": agent.label,
                "is_active": agent.is_active,
                "session_count": 0,
                "model_call_count": 0,
                "tool_call_count": 0,
                "input_tokens": 0,
                "output_tokens": 0,
                "cost_estimate": 0.0,
                "errors": 0,
                "valid_outputs": 0,
                "invalid_outputs": 0,
                "artifacts_produced": 0,
                "decisions_proposed": 0,
            }
            for agent in agents
        }
        for session in sessions:
            entry = by_agent.setdefault(
                session.agent_id,
                {
                    "agent_id": session.agent_id,
                    "slug": session.agent.slug if session.agent else "unknown",
                    "role": session.agent.role if session.agent else "unknown",
                    "label": session.agent.label if session.agent else "unknown",
                    "is_active": False,
                    "session_count": 0,
                    "model_call_count": 0,
                    "tool_call_count": 0,
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "cost_estimate": 0.0,
                    "errors": 0,
                    "valid_outputs": 0,
                    "invalid_outputs": 0,
                    "artifacts_produced": 0,
                    "decisions_proposed": 0,
                },
            )
            entry["session_count"] += 1
            entry["errors"] += 1 if status_value(session.status) == "failed" else 0
            entry["valid_outputs"] += 1 if status_value(session.validation_status) == "valid" else 0
            entry["invalid_outputs"] += 1 if status_value(session.validation_status) == "invalid" else 0
        session_agent_lookup = {session.id: session.agent_id for session in sessions}
        for call in model_calls:
            entry = by_agent.get(session_agent_lookup.get(call.agent_session_id))
            if entry is None:
                continue
            entry["model_call_count"] += 1
            entry["input_tokens"] += call.input_tokens or 0
            entry["output_tokens"] += call.output_tokens or 0
            entry["cost_estimate"] += decimal_to_float(model_call_cost(call))
            entry["errors"] += 1 if status_value(call.status) == "failed" else 0
        for call in tool_calls:
            entry = by_agent.get(call.agent_session_id)
            if entry is not None:
                entry["tool_call_count"] += 1
        return {
            "active_agent_count": sum(1 for agent in agents if agent.is_active),
            "session_count": len(sessions),
            "sessions_by_status": count_by_status(sessions),
            "validation_by_status": count_by_value(status_value(session.validation_status) for session in sessions if session.validation_status),
            "by_agent": list(sorted(by_agent.values(), key=lambda item: item["slug"])),
        }

    def _goal_metrics(
        self,
        goals: list[Goal],
        history: list[GoalStatusHistory],
        actions: list[WorkflowAction],
        decisions: list[Decision],
        artifacts: list[Artifact],
    ) -> dict[str, Any]:
        by_goal = []
        actions_by_goal: Counter[str] = Counter()
        decisions_by_goal: Counter[str] = Counter()
        artifacts_by_goal: Counter[str] = Counter()
        for action in actions:
            payload = action.input_payload if isinstance(action.input_payload, dict) else {}
            goal_id = payload.get("goal_id")
            if not goal_id and payload.get("source_type") == "goal":
                goal_id = payload.get("source_id")
            if isinstance(goal_id, str):
                actions_by_goal[goal_id] += 1
        for decision in decisions:
            if decision.goal_id:
                decisions_by_goal[decision.goal_id] += 1
        for artifact in artifacts:
            if artifact.goal_id:
                artifacts_by_goal[artifact.goal_id] += 1
        for goal in goals:
            by_goal.append(
                {
                    "goal_id": goal.id,
                    "title": goal.title,
                    "status": status_value(goal.status),
                    "priority": status_value(goal.priority),
                    "owner_agent_id": goal.owner_agent_id,
                    "participants": goal.participants,
                    "blocker_count": _safe_list_len(goal.blockers),
                    "validation_criteria_count": len(goal.validation_criteria) if isinstance(goal.validation_criteria, dict) else 0,
                    "transition_count": sum(1 for item in history if item.goal_id == goal.id),
                    "actions_linked": actions_by_goal[goal.id],
                    "decisions_linked": decisions_by_goal[goal.id],
                    "artifacts_linked": artifacts_by_goal[goal.id],
                    "validated_at": _dt(goal.validated_at),
                }
            )
        return {
            "goal_count": len(goals),
            "by_status": count_by_status(goals),
            "by_priority": count_by_value(goal.priority for goal in goals),
            "validated": sum(1 for goal in goals if status_value(goal.status) == "validated"),
            "blocked": sum(1 for goal in goals if status_value(goal.status) == "blocked"),
            "required_validated": sum(1 for goal in goals if status_value(goal.priority) == "required" and status_value(goal.status) == "validated"),
            "required_blocked": sum(1 for goal in goals if status_value(goal.priority) == "required" and status_value(goal.status) == "blocked"),
            "transition_count": len(history),
            "blocker_count": sum(_safe_list_len(goal.blockers) for goal in goals),
            "by_goal": by_goal,
        }

    def _discussion_metrics(
        self,
        discussions: list[Discussion],
        model_calls: list[ModelCall],
        tool_calls: list[ToolCall],
    ) -> dict[str, Any]:
        by_discussion = []
        for discussion in discussions:
            summary = discussion.summary if isinstance(discussion.summary, dict) else {}
            by_discussion.append(
                {
                    "discussion_id": discussion.id,
                    "title": discussion.title,
                    "status": discussion.status,
                    "participants": discussion.participants,
                    "rounds_completed": discussion.rounds_completed,
                    "round_count": len(discussion.rounds),
                    "decisions_recommended": _safe_list_len(summary.get("decisions_recommended")),
                    "disagreement_count": _safe_list_len(summary.get("disagreements")),
                    "open_question_count": _safe_list_len(summary.get("open_questions")),
                }
            )
        return {
            "discussion_count": len(discussions),
            "by_status": count_by_value(discussion.status for discussion in discussions),
            "round_count": sum(len(discussion.rounds) for discussion in discussions),
            "rounds_completed": sum(discussion.rounds_completed for discussion in discussions),
            "participant_counts": count_by_value(participant for discussion in discussions for participant in discussion.participants),
            "model_call_count": len([call for call in model_calls if call.agent_session and call.agent_session.output_contract == "discussion_round"]),
            "tool_call_count": len([call for call in tool_calls if call.workflow_action_id]),
            "by_discussion": by_discussion,
        }

    def _artifact_metrics(
        self,
        artifacts: list[Artifact],
        versions: list[ArtifactVersion],
        agent_sessions: list[AgentSession],
    ) -> dict[str, Any]:
        readiness_counts: Counter[str] = Counter()
        gap_count = 0
        validation_errors = 0
        source_ref_count = 0
        for version in versions:
            readiness = version.readiness_payload if isinstance(version.readiness_payload, dict) else {}
            readiness_status = readiness.get("readiness_status")
            if isinstance(readiness_status, str):
                readiness_counts[readiness_status] += 1
            if version.gap_payload:
                gap_count += 1
            if version.validation_errors:
                validation_errors += _safe_list_len(version.validation_errors)
            source_ref_count += _safe_list_len(version.source_refs)
        return {
            "artifact_count": len(artifacts),
            "by_type": count_by_value(artifact.artifact_type for artifact in artifacts),
            "by_status": count_by_status(artifacts),
            "version_count": len(versions),
            "readiness": dict(sorted(readiness_counts.items())),
            "gap_count": gap_count,
            "revision_count": sum(1 for version in versions if version.revised_from_version_id or version.revision_reason),
            "validation_error_count": validation_errors,
            "source_ref_count": source_ref_count,
            "review_sessions": sum(1 for session in agent_sessions if session.output_contract == "review_report"),
        }

    def _decision_metrics(self, decisions: list[Decision]) -> dict[str, Any]:
        return {
            "decision_count": len(decisions),
            "by_status": count_by_status(decisions),
            "by_type": count_by_value(decision.decision_type for decision in decisions),
            "validated": sum(1 for decision in decisions if status_value(decision.status) == "validated"),
            "rejected": sum(1 for decision in decisions if status_value(decision.status) == "rejected"),
            "superseded": sum(1 for decision in decisions if status_value(decision.status) == "superseded"),
            "deprecated": sum(1 for decision in decisions if status_value(decision.status) == "deprecated"),
        }

    def _contradiction_metrics(
        self,
        events: list[Event],
        agent_sessions: list[AgentSession],
        discussions: list[Discussion],
        decisions: list[Decision],
    ) -> dict[str, Any]:
        event_count = sum(1 for event in events if status_value(event.event_type) == EventType.CONTRADICTION_DETECTED.value)
        review_count = 0
        for session in agent_sessions:
            payload = session.output_payload if isinstance(session.output_payload, dict) else {}
            review_count += _safe_list_len(payload.get("contradictions"))
        discussion_count = 0
        for discussion in discussions:
            summary = discussion.summary if isinstance(discussion.summary, dict) else {}
            discussion_count += _safe_list_len(summary.get("disagreements"))
        arbitration_count = 0
        for decision in decisions:
            payload = decision.arbitration_payload if isinstance(decision.arbitration_payload, dict) else {}
            arbitration_count += _safe_list_len(payload.get("contradictions"))
        return {
            "contradiction_count": event_count + review_count + discussion_count + arbitration_count,
            "from_events": event_count,
            "from_review_reports": review_count,
            "from_discussion_summaries": discussion_count,
            "from_arbitration_payloads": arbitration_count,
        }

    def _second_brain_metrics(
        self,
        atoms: list[KnowledgeAtom],
        updates: list[SecondBrainUpdate],
        notes: list[SecondBrainNote],
        links: list[SecondBrainLink],
    ) -> dict[str, Any]:
        ras_skips = 0
        dedupe_skips = 0
        warnings = 0
        for update in updates:
            ras = update.ras_result if isinstance(update.ras_result, dict) else {}
            if ras.get("status") == "skipped" or ras.get("skipped") is True:
                ras_skips += 1
            dedupe_skips += _safe_list_len(update.skipped_duplicates)
            report = update.dedupe_report if isinstance(update.dedupe_report, dict) else {}
            dedupe_skips += _safe_list_len(report.get("skipped_duplicates"))
            warnings += _safe_list_len(update.warnings)
        return {
            "candidate_atoms": sum(1 for atom in atoms if status_value(atom.status) == "candidate"),
            "accepted_atoms": sum(1 for atom in atoms if status_value(atom.status) in {"accepted", "written", "curated"}),
            "skipped_atoms": sum(1 for atom in atoms if status_value(atom.status) in {"skipped", "duplicate", "rejected", "failed"}),
            "atoms_by_status": count_by_status(atoms),
            "update_count": len(updates),
            "updates_by_status": count_by_status(updates),
            "updates_by_kind": count_by_value(update.update_kind for update in updates),
            "ras_skips": ras_skips,
            "dedupe_skips": dedupe_skips,
            "notes_created_or_indexed": len(notes),
            "links_created": len(links),
            "moc_updates": sum(_safe_list_len(update.updated_mocs) for update in updates),
            "reflect_reports": sum(1 for update in updates if update.update_kind == "reflect"),
            "warnings": warnings,
        }

    def _context_metrics(
        self,
        packs: list[ContextPack],
        digests: list[StateDigest],
        role_snapshots: list[RoleSnapshot],
        actions: list[WorkflowAction],
        work_sessions: list[WorkSession],
        discussions: list[Discussion],
        artifact_versions: list[ArtifactVersion],
    ) -> dict[str, Any]:
        compression_actions = [action for action in actions if status_value(action.action_type) == "context_compression"]
        token_reduction = 0
        stale_warnings = 0
        for action in compression_actions:
            output = action.output_payload if isinstance(action.output_payload, dict) else {}
            token_reduction += int(output.get("token_reduction_estimate") or output.get("tokens_saved") or 0)
            stale_warnings += _safe_list_len(output.get("stale_context_warnings"))
        return {
            "context_pack_count": len(packs),
            "context_packs_by_type": count_by_value(pack.context_type for pack in packs),
            "context_pack_tokens": sum(pack.token_estimate for pack in packs),
            "state_digest_count": len(digests),
            "current_state_digest": sum(1 for digest in digests if digest.is_current),
            "role_snapshot_count": len(role_snapshots),
            "current_role_snapshots": sum(1 for snapshot in role_snapshots if snapshot.is_current),
            "summaries": {
                "work_sessions": sum(1 for session in work_sessions if session.summary),
                "discussions": sum(1 for discussion in discussions if discussion.summary),
                "artifacts": sum(1 for version in artifact_versions if version.summary),
            },
            "context_compressions": len(compression_actions),
            "compression_by_status": count_by_status(compression_actions),
            "token_reduction_estimate": token_reduction,
            "stale_context_warnings": stale_warnings,
        }

    def _finalization_metrics(
        self,
        actions: list[WorkflowAction],
        events: list[Event],
        artifacts: list[Artifact],
        artifact_versions: list[ArtifactVersion],
    ) -> dict[str, Any]:
        finalization_actions = [action for action in actions if status_value(action.action_type) == "run_finalization"]
        finalization_events = [
            event
            for event in events
            if status_value(event.event_type)
            in {
                "run_finalization_requested",
                "run_finalization_started",
                "run_finalization_completed",
                "run_finalization_failed",
                "run_finalization_skipped",
            }
        ]
        final_report_artifacts = [artifact for artifact in artifacts if artifact.artifact_key == "07_final_report"]
        final_report_versions = [
            version
            for version in artifact_versions
            if version.artifact is not None and version.artifact.artifact_key == "07_final_report"
        ]
        latest_action = finalization_actions[-1] if finalization_actions else None
        latest_payload = latest_action.output_payload if latest_action is not None and isinstance(latest_action.output_payload, dict) else {}
        return {
            "action_count": len(finalization_actions),
            "actions_by_status": count_by_status(finalization_actions),
            "event_count": len(finalization_events),
            "events_by_type": count_by_value(event.event_type for event in finalization_events),
            "latest_status": latest_payload.get("status") or (status_value(latest_action.status) if latest_action else None),
            "latest_stop_reason": latest_payload.get("stop_reason"),
            "final_report_present": bool(final_report_artifacts and final_report_artifacts[-1].current_version_id),
            "final_report_artifact_id": final_report_artifacts[-1].id if final_report_artifacts else None,
            "final_report_version_count": len(final_report_versions),
            "finalized": latest_payload.get("status") == "finalized",
        }

    def _quality_signal(
        self,
        *,
        run: Run,
        model_metrics: dict[str, Any],
        tool_metrics: dict[str, Any],
        sandbox_metrics: dict[str, Any],
        goal_metrics: dict[str, Any],
        contradiction_metrics: dict[str, Any],
        agent_sessions: list[AgentSession],
        second_brain_metrics: dict[str, Any],
        context_metrics: dict[str, Any],
        finalization_metrics: dict[str, Any],
    ) -> dict[str, Any]:
        reasons: list[str] = []
        if status_value(run.status) == "failed":
            reasons.append("run_failed")
            return {"signal": "failed", "reasons": reasons}
        if finalization_metrics.get("latest_status") in {"blocked", "failed"}:
            reasons.append("finalization_not_successful")
        if goal_metrics["required_blocked"] > 0:
            reasons.append("required_goal_blocked")
        if model_metrics["failed_count"] > 0:
            reasons.append("model_call_failed")
        if sandbox_metrics["command_failures"] > 0:
            reasons.append("sandbox_command_failure")
        if tool_metrics["denied_count"] > 0 or tool_metrics["failed_count"] > 0:
            reasons.append("tool_call_issue")
        if contradiction_metrics["contradiction_count"] > 0:
            reasons.append("contradictions_present")
        review_signals = {session.quality_signal for session in agent_sessions if session.quality_signal}
        if review_signals & {"blocked", "failed", "critical"}:
            reasons.append("critical_review_signal")
        elif review_signals & {"needs_revision", "needs_arbitration", "watch"}:
            reasons.append("review_signal_watch")
        if second_brain_metrics["warnings"] > 0:
            reasons.append("second_brain_warnings")
        if context_metrics["stale_context_warnings"] > 0:
            reasons.append("context_warnings")
        if not reasons and status_value(run.status) == "completed":
            return {"signal": "healthy", "reasons": []}
        if "required_goal_blocked" in reasons or "critical_review_signal" in reasons:
            return {"signal": "blocked", "reasons": reasons}
        if reasons:
            return {"signal": "watch", "reasons": reasons}
        return {"signal": "unknown", "reasons": []}

    def _totals(self, **kwargs: Any) -> dict[str, Any]:
        run: Run = kwargs["run"]
        model_metrics = kwargs["model_metrics"]
        tool_metrics = kwargs["tool_metrics"]
        sandbox_metrics = kwargs["sandbox_metrics"]
        goal_metrics = kwargs["goal_metrics"]
        discussion_metrics = kwargs["discussion_metrics"]
        artifact_metrics = kwargs["artifact_metrics"]
        decision_metrics = kwargs["decision_metrics"]
        contradiction_metrics = kwargs["contradiction_metrics"]
        second_brain_metrics = kwargs["second_brain_metrics"]
        context_metrics = kwargs["context_metrics"]
        finalization_metrics = kwargs["finalization_metrics"]
        quality_signal = kwargs["quality_signal"]
        return {
            "status": status_value(run.status),
            "mode": run.mode,
            "global_goal": run.global_goal,
            "cost_estimate": model_metrics["cost_estimate"],
            "input_tokens": model_metrics["input_tokens"],
            "output_tokens": model_metrics["output_tokens"],
            "total_tokens": model_metrics["total_tokens"],
            "duration_ms": duration_ms(run.started_at, run.ended_at),
            "model_call_count": model_metrics["call_count"],
            "tool_call_count": tool_metrics["call_count"],
            "sandbox_session_count": sandbox_metrics["session_count"],
            "sandbox_command_count": sandbox_metrics["command_count"],
            "command_failure_count": sandbox_metrics["command_failures"],
            "agent_session_count": kwargs["agent_metrics"]["session_count"],
            "artifact_count": artifact_metrics["artifact_count"],
            "artifact_version_count": artifact_metrics["version_count"],
            "decision_count": decision_metrics["decision_count"],
            "decisions_validated": decision_metrics["validated"],
            "decisions_superseded": decision_metrics["superseded"],
            "contradiction_count": contradiction_metrics["contradiction_count"],
            "discussion_count": discussion_metrics["discussion_count"],
            "discussion_round_count": discussion_metrics["round_count"],
            "goals_validated": goal_metrics["validated"],
            "goals_blocked": goal_metrics["blocked"],
            "second_brain_updates": second_brain_metrics["update_count"],
            "context_compressions": context_metrics["context_compressions"],
            "finalization_status": finalization_metrics.get("latest_status"),
            "finalization_action_count": finalization_metrics.get("action_count", 0),
            "final_report_present": finalization_metrics.get("final_report_present", False),
            "stop_reason": run.stop_reason,
            "quality_signal": quality_signal["signal"],
            "last_activity_at": _dt(run.updated_at),
        }

    def _scope_metrics(self, run_id: str, scope_type: str, scope_id: str) -> dict[str, Any]:
        data = self._load_run_sources(run_id)
        source_refs = [{"source_type": scope_type, "source_id": scope_id}]
        warnings: list[str] = []
        totals: dict[str, Any] = {"scope_type": scope_type, "scope_id": scope_id}
        if scope_type == "agent":
            agent = next(
                (
                    item
                    for item in data["agents"]
                    if item.id == scope_id or item.slug == scope_id or item.role == scope_id
                ),
                None,
            )
            if agent is None:
                warnings.append("agent_not_found")
                return {"totals": totals, "agent_metrics": {}, "source_refs": source_refs, "warnings": warnings}
            sessions = [item for item in data["agent_sessions"] if item.agent_id == agent.id]
            session_ids = {item.id for item in sessions}
            calls = [item for item in data["model_calls"] if item.agent_session_id in session_ids]
            tool_calls = [item for item in data["tool_calls"] if item.agent_session_id in session_ids]
            source_refs.append(_source_record("agents", agent.id, agent.created_at, agent.updated_at))
            source_refs.extend(_source_record("agent_sessions", item.id, item.created_at, item.updated_at) for item in sessions)
            source_refs.extend(_source_record("model_calls", item.id, item.created_at) for item in calls)
            source_refs.extend(_source_record("tool_calls", item.id, item.created_at, item.started_at, item.ended_at) for item in tool_calls)
            model_metrics = self._model_metrics(calls)
            tool_metrics = self._tool_metrics(tool_calls)
            agent_metrics = self._agent_metrics([agent], sessions, calls, tool_calls)
            totals.update(
                {
                    "session_count": len(sessions),
                    "model_call_count": model_metrics["call_count"],
                    "tool_call_count": tool_metrics["call_count"],
                    "input_tokens": model_metrics["input_tokens"],
                    "output_tokens": model_metrics["output_tokens"],
                    "total_tokens": model_metrics["total_tokens"],
                    "cost_estimate": model_metrics["cost_estimate"],
                }
            )
            return {
                "totals": totals,
                "agent_metrics": agent_metrics,
                "model_metrics": model_metrics,
                "tool_metrics": tool_metrics,
                "source_refs": source_refs,
                "warnings": warnings,
            }
        if scope_type == "goal":
            goal = next((item for item in data["goals"] if item.id == scope_id), None)
            if goal is None or goal.run_id != run_id:
                warnings.append("goal_not_found")
            else:
                history = [item for item in data["goal_status_history"] if item.goal_id == scope_id]
                actions = [
                    item
                    for item in data["workflow_actions"]
                    if self._action_goal_id(item) == scope_id
                ]
                decisions = [item for item in data["decisions"] if item.goal_id == scope_id]
                artifacts = [item for item in data["artifacts"] if item.goal_id == scope_id]
                source_refs.append(_source_record("goals", goal.id, goal.created_at, goal.updated_at, goal.validated_at))
                source_refs.extend(_source_record("goal_status_history", item.id, item.created_at) for item in history)
                source_refs.extend(_source_record("workflow_actions", item.id, item.created_at, item.started_at, item.ended_at) for item in actions)
                source_refs.extend(_source_record("decisions", item.id, item.created_at, item.validated_at) for item in decisions)
                source_refs.extend(_source_record("artifacts", item.id, item.created_at, item.updated_at) for item in artifacts)
                goal_metrics = self._goal_metrics([goal], history, actions, decisions, artifacts)
                decision_metrics = self._decision_metrics(decisions)
                artifact_versions = [item for item in data["artifact_versions"] if item.artifact_id in {artifact.id for artifact in artifacts}]
                artifact_metrics = self._artifact_metrics(artifacts, artifact_versions, [])
                totals.update(
                    {
                        "status": status_value(goal.status),
                        "priority": status_value(goal.priority),
                        "transition_count": len(history),
                        "blocker_count": _safe_list_len(goal.blockers),
                        "action_count": len(actions),
                        "decision_count": len(decisions),
                        "artifact_count": len(artifacts),
                    }
                )
                return {
                    "totals": totals,
                    "goal_metrics": goal_metrics,
                    "decision_metrics": decision_metrics,
                    "artifact_metrics": artifact_metrics,
                    "source_refs": source_refs,
                    "warnings": warnings,
                }
            return {"totals": totals, "goal_metrics": {}, "source_refs": source_refs, "warnings": warnings}
        if scope_type == "work_session":
            work_session = next((item for item in data["work_sessions"] if item.id == scope_id), None)
            if work_session is None:
                warnings.append("work_session_not_found")
                return {"totals": totals, "source_refs": source_refs, "warnings": warnings}
            sessions = [item for item in data["agent_sessions"] if item.work_session_id == scope_id]
            session_ids = {item.id for item in sessions}
            model_calls = [item for item in data["model_calls"] if item.agent_session_id in session_ids]
            decisions = [item for item in data["decisions"] if item.source_work_session_id == scope_id]
            artifact_versions = [item for item in data["artifact_versions"] if item.source_work_session_id == scope_id]
            artifacts = [item.artifact for item in artifact_versions if item.artifact is not None]
            source_refs.append(_source_record("work_sessions", work_session.id, work_session.created_at, work_session.started_at, work_session.ended_at))
            source_refs.extend(_source_record("agent_sessions", item.id, item.created_at, item.updated_at) for item in sessions)
            source_refs.extend(_source_record("model_calls", item.id, item.created_at) for item in model_calls)
            totals.update(
                {
                    "status": status_value(work_session.status),
                    "duration_ms": duration_ms(work_session.started_at, work_session.ended_at),
                    "agent_session_count": len(sessions),
                    "model_call_count": len(model_calls),
                    "decision_count": len(decisions),
                    "artifact_version_count": len(artifact_versions),
                }
            )
            return {
                "totals": totals,
                "model_metrics": self._model_metrics(model_calls),
                "decision_metrics": self._decision_metrics(decisions),
                "artifact_metrics": self._artifact_metrics(artifacts, artifact_versions, sessions),
                "source_refs": source_refs,
                "warnings": warnings,
            }
        if scope_type == "artifact":
            artifact = next((item for item in data["artifacts"] if item.id == scope_id or item.artifact_key == scope_id), None)
            if artifact is None:
                warnings.append("artifact_not_found")
                return {"totals": totals, "source_refs": source_refs, "warnings": warnings}
            versions = [item for item in data["artifact_versions"] if item.artifact_id == artifact.id]
            reviews = [item for item in data["agent_sessions"] if item.reviewed_artifact_id == artifact.id]
            source_refs.append(_source_record("artifacts", artifact.id, artifact.created_at, artifact.updated_at))
            source_refs.extend(_source_record("artifact_versions", item.id, item.created_at) for item in versions)
            source_refs.extend(_source_record("agent_sessions", item.id, item.created_at, item.updated_at) for item in reviews)
            totals.update(
                {
                    "artifact_key": artifact.artifact_key,
                    "status": status_value(artifact.status),
                    "version_count": len(versions),
                    "review_count": len(reviews),
                    "revision_count": sum(1 for item in versions if item.revised_from_version_id or item.revision_reason),
                }
            )
            return {
                "totals": totals,
                "artifact_metrics": self._artifact_metrics([artifact], versions, reviews),
                "source_refs": source_refs,
                "warnings": warnings,
            }
        if scope_type == "discussion":
            discussion = next((item for item in data["discussions"] if item.id == scope_id), None)
            if discussion is None:
                warnings.append("discussion_not_found")
                return {"totals": totals, "source_refs": source_refs, "warnings": warnings}
            round_model_ids = {
                str(model_call_id)
                for round_item in discussion.rounds
                for model_call_id in (round_item.source_model_call_ids if isinstance(round_item.source_model_call_ids, list) else [])
            }
            model_calls = [item for item in data["model_calls"] if item.id in round_model_ids]
            decisions = [item for item in data["decisions"] if item.source_discussion_id == discussion.id]
            tool_calls = [item for item in data["tool_calls"] if item.workflow_action_id == discussion.workflow_action_id and discussion.workflow_action_id]
            source_refs.append(_source_record("discussions", discussion.id, discussion.created_at, discussion.started_at, discussion.ended_at))
            source_refs.extend(_source_record("discussion_rounds", item.id, item.created_at, item.started_at, item.completed_at) for item in discussion.rounds)
            source_refs.extend(_source_record("model_calls", item.id, item.created_at) for item in model_calls)
            totals.update(
                {
                    "status": discussion.status,
                    "round_count": len(discussion.rounds),
                    "rounds_completed": discussion.rounds_completed,
                    "decision_count": len(decisions),
                    "model_call_count": len(model_calls),
                }
            )
            return {
                "totals": totals,
                "discussion_metrics": self._discussion_metrics([discussion], model_calls, tool_calls),
                "model_metrics": self._model_metrics(model_calls),
                "tool_metrics": self._tool_metrics(tool_calls),
                "decision_metrics": self._decision_metrics(decisions),
                "source_refs": source_refs,
                "warnings": warnings,
            }
        if scope_type == "sandbox":
            sessions = [item for item in data["sandbox_sessions"] if item.id == scope_id or item.provider == scope_id]
            if not sessions:
                warnings.append("sandbox_not_found")
            session_ids = {item.id for item in sessions}
            commands = [item for item in data["sandbox_commands"] if item.sandbox_session_id in session_ids]
            artifacts = [item for item in data["sandbox_artifacts"] if item.sandbox_session_id in session_ids]
            tool_calls = [item for item in data["tool_calls"] if item.sandbox_session_id in session_ids]
            grants = [item for item in data["capability_grants"] if item.workflow_action_id in {session.workflow_action_id for session in sessions}]
            repo_tasks = [item for item in data["repo_tasks"] if item.workflow_action_id in {session.workflow_action_id for session in sessions}]
            source_refs.extend(_source_record("sandbox_sessions", item.id, item.started_at, item.ended_at) for item in sessions)
            source_refs.extend(_source_record("sandbox_commands", item.id, item.created_at, item.started_at, item.ended_at) for item in commands)
            source_refs.extend(_source_record("sandbox_artifacts", item.id, item.created_at) for item in artifacts)
            sandbox_metrics = self._sandbox_metrics(sessions, commands, artifacts, grants, repo_tasks)
            totals.update(
                {
                    "session_count": len(sessions),
                    "command_count": len(commands),
                    "artifact_count": len(artifacts),
                    "tool_call_count": len(tool_calls),
                    "command_failures": sandbox_metrics["command_failures"],
                }
            )
            return {"totals": totals, "sandbox_metrics": sandbox_metrics, "tool_metrics": self._tool_metrics(tool_calls), "source_refs": source_refs, "warnings": warnings}
        if scope_type == "tool":
            calls = [item for item in data["tool_calls"] if item.id == scope_id or item.tool_name == scope_id]
            if not calls:
                warnings.append("tool_not_found")
            source_refs.extend(_source_record("tool_calls", item.id, item.created_at, item.started_at, item.ended_at) for item in calls)
            tool_metrics = self._tool_metrics(calls)
            totals.update({"tool_call_count": len(calls), "failed_count": tool_metrics["failed_count"], "denied_count": tool_metrics["denied_count"]})
            return {"totals": totals, "tool_metrics": tool_metrics, "source_refs": source_refs, "warnings": warnings}
        if scope_type == "model":
            calls = [item for item in data["model_calls"] if item.id == scope_id or item.model == scope_id or item.provider == scope_id]
            if not calls:
                warnings.append("model_not_found")
            source_refs.extend(_source_record("model_calls", item.id, item.created_at) for item in calls)
            model_metrics = self._model_metrics(calls)
            totals.update(
                {
                    "model_call_count": len(calls),
                    "input_tokens": model_metrics["input_tokens"],
                    "output_tokens": model_metrics["output_tokens"],
                    "total_tokens": model_metrics["total_tokens"],
                    "cost_estimate": model_metrics["cost_estimate"],
                }
            )
            return {"totals": totals, "model_metrics": model_metrics, "source_refs": source_refs, "warnings": warnings}
        if scope_type == "second_brain":
            if scope_id in {run_id, "run", "all"}:
                atoms = data["knowledge_atoms"]
                updates = data["second_brain_updates"]
                notes = data["second_brain_notes"]
                links = data["second_brain_links"]
            else:
                atoms = [item for item in data["knowledge_atoms"] if item.id == scope_id or item.atom_key == scope_id]
                updates = [item for item in data["second_brain_updates"] if item.id == scope_id or item.update_kind == scope_id]
                notes = [item for item in data["second_brain_notes"] if item.id == scope_id or item.note_key == scope_id]
                links = [item for item in data["second_brain_links"] if item.id == scope_id or item.target_note_key == scope_id]
            if not any([atoms, updates, notes, links]):
                warnings.append("second_brain_scope_not_found")
            source_refs.extend(_source_record("knowledge_atoms", item.id, item.created_at) for item in atoms)
            source_refs.extend(_source_record("second_brain_updates", item.id, item.created_at, item.started_at, item.ended_at) for item in updates)
            source_refs.extend(_source_record("second_brain_notes", item.id, item.created_at, item.updated_at) for item in notes)
            source_refs.extend(_source_record("second_brain_links", item.id, item.created_at) for item in links)
            second_brain_metrics = self._second_brain_metrics(atoms, updates, notes, links)
            totals.update({"atom_count": len(atoms), "update_count": len(updates), "note_count": len(notes), "link_count": len(links)})
            return {"totals": totals, "second_brain_metrics": second_brain_metrics, "source_refs": source_refs, "warnings": warnings}
        if scope_type == "context":
            if scope_id in {run_id, "run", "all"}:
                packs = data["context_packs"]
                digests = data["state_digests"]
                role_snapshots = data["role_snapshots"]
                actions = [item for item in data["workflow_actions"] if status_value(item.action_type) == "context_compression"]
            else:
                packs = [item for item in data["context_packs"] if item.id == scope_id or status_value(item.context_type) == scope_id]
                digests = [item for item in data["state_digests"] if item.id == scope_id or item.digest_type == scope_id]
                role_snapshots = [item for item in data["role_snapshots"] if item.id == scope_id or status_value(item.role) == scope_id]
                actions = [item for item in data["workflow_actions"] if item.id == scope_id and status_value(item.action_type) == "context_compression"]
            if not any([packs, digests, role_snapshots, actions]):
                warnings.append("context_scope_not_found")
            source_refs.extend(_source_record("context_packs", item.id, item.created_at) for item in packs)
            source_refs.extend(_source_record("state_digests", item.id, item.created_at) for item in digests)
            source_refs.extend(_source_record("role_snapshots", item.id, item.created_at) for item in role_snapshots)
            source_refs.extend(_source_record("workflow_actions", item.id, item.created_at, item.started_at, item.ended_at) for item in actions)
            context_metrics = self._context_metrics(packs, digests, role_snapshots, actions, data["work_sessions"], data["discussions"], data["artifact_versions"])
            totals.update({"context_pack_count": len(packs), "state_digest_count": len(digests), "role_snapshot_count": len(role_snapshots), "context_compressions": len(actions)})
            return {"totals": totals, "context_metrics": context_metrics, "source_refs": source_refs, "warnings": warnings}
        warnings.append("unsupported_scope")
        return {"totals": totals, "source_refs": source_refs, "warnings": warnings}

    def _action_goal_id(self, action: WorkflowAction) -> str | None:
        payload = action.input_payload if isinstance(action.input_payload, dict) else {}
        goal_id = payload.get("goal_id")
        if not goal_id and payload.get("source_type") == "goal":
            goal_id = payload.get("source_id")
        return goal_id if isinstance(goal_id, str) else None
