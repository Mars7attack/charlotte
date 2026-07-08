from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.config.settings import Settings
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    AgentSession,
    Artifact,
    ArtifactType,
    ArtifactVersion,
    Decision,
    DecisionStatus,
    Discussion,
    EventType,
    Goal,
    GoalPriority,
    GoalStatus,
    Trigger,
    TriggerStatus,
    TriggerType,
    WorkSession,
    WorkSessionStatus,
)
from charlotte.persistence.repositories import DecisionRepository, GoalRepository, TriggerRepository
from charlotte.validation.manager import ValidationManager


@dataclass(slots=True)
class TriggerDerivationResult:
    created: list[Trigger]


class TriggerEngine:
    def __init__(
        self,
        *,
        session: Session,
        settings: Settings,
        event_store: EventStore,
        goal_repository: GoalRepository | None = None,
        trigger_repository: TriggerRepository | None = None,
        decision_repository: DecisionRepository | None = None,
    ) -> None:
        self.session = session
        self.settings = settings
        self.event_store = event_store
        self.goal_repository = goal_repository or GoalRepository(session)
        self.trigger_repository = trigger_repository or TriggerRepository(session)
        self.decision_repository = decision_repository or DecisionRepository(session)

    def derive_for_run(self, run_id: str) -> TriggerDerivationResult:
        created: list[Trigger] = []
        created.extend(self._derive_goal_triggers(run_id))
        created.extend(self._derive_phase08_goal_triggers(run_id))
        created.extend(self._derive_decision_triggers(run_id))
        created.extend(self._derive_phase07_entity_triggers(run_id))
        created.extend(self._derive_run_triggers(run_id))
        return TriggerDerivationResult(created=created)

    def _derive_goal_triggers(self, run_id: str) -> list[Trigger]:
        derived: list[Trigger] = []
        for goal in self.goal_repository.list_by_run(run_id):
            history = self.goal_repository.latest_history_for_goal(goal.id)
            if history is None:
                continue
            trigger_type: TriggerType | None = None
            if goal.status == GoalStatus.BLOCKED:
                trigger_type = TriggerType.GOAL_BLOCKED
            elif goal.status == GoalStatus.NEEDS_REVIEW:
                trigger_type = TriggerType.GOAL_READY_FOR_REVIEW
            elif goal.status == GoalStatus.NEEDS_ARBITRATION:
                trigger_type = TriggerType.GOAL_NEEDS_ARBITRATION

            if trigger_type is None or not self._trigger_enabled(trigger_type.value):
                continue

            dedupe_key = f"goal-status:{goal.id}:{history.id}:{goal.status.value}"
            trigger = self._create_trigger_if_missing(
                run_id=run_id,
                trigger_type=trigger_type,
                source_type="goal",
                source_id=goal.id,
                dedupe_key=dedupe_key,
                reason=f"Goal {goal.title} entered {goal.status.value}.",
                payload={
                    "goal_id": goal.id,
                    "goal_title": goal.title,
                    "goal_status": goal.status.value,
                    "priority": goal.priority.value,
                    "history_id": history.id,
                    "blockers": goal.blockers,
                    "validation_criteria": goal.validation_criteria,
                },
            )
            if trigger is not None:
                derived.append(trigger)
        return derived

    def _derive_decision_triggers(self, run_id: str) -> list[Trigger]:
        derived: list[Trigger] = []
        if not self._trigger_enabled(TriggerType.DECISION_PROPOSED.value):
            return derived

        for decision in self.decision_repository.list_by_run(run_id):
            if decision.status != DecisionStatus.PROPOSED:
                continue
            dedupe_key = f"decision:{decision.id}:{decision.status.value}"
            trigger = self._create_trigger_if_missing(
                run_id=run_id,
                trigger_type=TriggerType.DECISION_PROPOSED,
                source_type="decision",
                source_id=decision.id,
                dedupe_key=dedupe_key,
                reason=f"Decision {decision.title} is proposed.",
                payload={
                    "decision_id": decision.id,
                    "decision_type": decision.decision_type.value,
                    "goal_id": decision.goal_id,
                    "status": decision.status.value,
                },
            )
            if trigger is not None:
                derived.append(trigger)
        return derived

    def _derive_phase08_goal_triggers(self, run_id: str) -> list[Trigger]:
        derived: list[Trigger] = []
        for goal in self.goal_repository.list_by_run(run_id):
            criteria = goal.validation_criteria or {}
            mappings = [
                ("phase08_repo_context", TriggerType.GOAL_NEEDS_REPO_CONTEXT),
                ("phase08_pr_context", TriggerType.GOAL_NEEDS_PR_CONTEXT),
                ("phase08_prototype", TriggerType.TECHNICAL_UNKNOWN_REQUIRES_PROTOTYPE),
            ]
            for criteria_key, trigger_type in mappings:
                payload = criteria.get(criteria_key)
                if not isinstance(payload, dict) or not bool(payload.get("enabled", True)):
                    continue
                if not self._trigger_enabled(trigger_type.value):
                    continue
                dedupe_key = f"phase08:{criteria_key}:{goal.id}:{payload.get('dedupe_key') or 'v1'}"
                trigger = self._create_trigger_if_missing(
                    run_id=run_id,
                    trigger_type=trigger_type,
                    source_type="goal",
                    source_id=goal.id,
                    dedupe_key=dedupe_key,
                    reason=str(payload.get("reason") or f"Goal {goal.title} requires {criteria_key}."),
                    payload={
                        "goal_id": goal.id,
                        "goal_title": goal.title,
                        "target": payload.get("target") or ".",
                        "query": payload.get("query") or goal.title,
                        "objective": payload.get("objective") or goal.title,
                        "hypotheses": payload.get("hypotheses") or [],
                        "source_refs": payload.get("source_refs") or [],
                    },
                )
                if trigger is not None:
                    derived.append(trigger)
        return derived

    def _derive_run_triggers(self, run_id: str) -> list[Trigger]:
        if not self._trigger_enabled(TriggerType.ALL_REQUIRED_GOALS_VALIDATED.value):
            return []

        goals = self.goal_repository.list_by_run(run_id)
        required_goals = [goal for goal in goals if goal.priority == GoalPriority.REQUIRED]
        if not required_goals:
            return []
        if any(goal.status != GoalStatus.VALIDATED for goal in required_goals):
            return []

        readiness = ValidationManager(self.session).evaluate_run(run_id)
        trigger = self._create_trigger_if_missing(
            run_id=run_id,
            trigger_type=TriggerType.ALL_REQUIRED_GOALS_VALIDATED,
            source_type="run",
            source_id=run_id,
            dedupe_key=f"run:{run_id}:all_required_goals_validated:{readiness.source_hash}:phase10.v1",
            reason="All required goals are validated.",
            payload={
                "goal_ids": [goal.id for goal in required_goals],
                "readiness_status": readiness.readiness_status,
                "readiness_source_hash": readiness.source_hash,
                "can_finalize": readiness.can_finalize,
            },
        )
        return [trigger] if trigger is not None else []

    def _derive_phase07_entity_triggers(self, run_id: str) -> list[Trigger]:
        derived: list[Trigger] = []

        if self._trigger_enabled(TriggerType.WORK_SESSION_COMPLETED.value):
            work_sessions = self.session.scalars(
                select(WorkSession).where(WorkSession.run_id == run_id, WorkSession.status == WorkSessionStatus.COMPLETED)
            ).all()
            for work_session in work_sessions:
                dedupe_key = f"work_session:{work_session.id}:{work_session.status.value}:{work_session.dedupe_key or 'v1'}"
                trigger = self._create_trigger_if_missing(
                    run_id=run_id,
                    trigger_type=TriggerType.WORK_SESSION_COMPLETED,
                    source_type="work_session",
                    source_id=work_session.id,
                    dedupe_key=dedupe_key,
                    reason=f"Work session {work_session.title} completed.",
                    payload={
                        "work_session_id": work_session.id,
                        "goal_id": work_session.goal_id,
                        "domain": work_session.domain,
                        "session_type": work_session.session_type,
                    },
                )
                if trigger is not None:
                    derived.append(trigger)

        if self._trigger_enabled(TriggerType.DECISION_VALIDATED.value):
            for decision in self.decision_repository.list_by_run(run_id):
                if decision.status != DecisionStatus.VALIDATED:
                    continue
                dedupe_key = f"decision:{decision.id}:validated:{decision.validated_at.isoformat() if decision.validated_at else decision.created_at.isoformat()}"
                trigger = self._create_trigger_if_missing(
                    run_id=run_id,
                    trigger_type=TriggerType.DECISION_VALIDATED,
                    source_type="decision",
                    source_id=decision.id,
                    dedupe_key=dedupe_key,
                    reason=f"Decision {decision.title} validated.",
                    payload={"decision_id": decision.id, "goal_id": decision.goal_id, "decision_type": decision.decision_type.value},
                )
                if trigger is not None:
                    derived.append(trigger)

        if self._trigger_enabled(TriggerType.DECISION_SUPERSEDED.value):
            for decision in self.decision_repository.list_by_run(run_id):
                if decision.status != DecisionStatus.SUPERSEDED:
                    continue
                dedupe_key = f"decision:{decision.id}:superseded"
                trigger = self._create_trigger_if_missing(
                    run_id=run_id,
                    trigger_type=TriggerType.DECISION_SUPERSEDED,
                    source_type="decision",
                    source_id=decision.id,
                    dedupe_key=dedupe_key,
                    reason=f"Decision {decision.title} superseded.",
                    payload={"decision_id": decision.id, "goal_id": decision.goal_id, "decision_type": decision.decision_type.value},
                )
                if trigger is not None:
                    derived.append(trigger)

        if self._trigger_enabled(TriggerType.ARTIFACT_VERSION_CREATED.value):
            artifact_version_rows = self.session.execute(
                select(ArtifactVersion, Artifact)
                .join(Artifact, ArtifactVersion.artifact_id == Artifact.id)
                .where(Artifact.run_id == run_id)
            ).all()
            for version, artifact in artifact_version_rows:
                if artifact.artifact_family != "v1" and artifact.artifact_type != ArtifactType.FINAL_REPORT_READINESS:
                    continue
                dedupe_key = f"artifact_version:{version.id}:{version.source_hash}:{version.contract_version}"
                trigger = self._create_trigger_if_missing(
                    run_id=run_id,
                    trigger_type=TriggerType.ARTIFACT_VERSION_CREATED,
                    source_type="artifact_version",
                    source_id=version.id,
                    dedupe_key=dedupe_key,
                    reason=f"Artifact version {version.title} created.",
                    payload={"artifact_version_id": version.id, "artifact_id": version.artifact_id, "goal_id": None},
                )
                if trigger is not None:
                    derived.append(trigger)

        if self._trigger_enabled(TriggerType.REVIEW_REPORT_CREATED.value):
            review_sessions = self.session.scalars(
                select(AgentSession).where(AgentSession.run_id == run_id, AgentSession.output_contract == "review_report")
            ).all()
            for session in review_sessions:
                if not session.output_payload:
                    continue
                has_memory_signal = bool(session.output_payload.get("second_brain_candidates")) or bool(
                    session.output_payload.get("contradictions")
                ) or bool(session.output_payload.get("risks"))
                if not has_memory_signal:
                    continue
                dedupe_key = f"review_report:{session.id}:{session.source_hash or session.updated_at.isoformat()}"
                trigger = self._create_trigger_if_missing(
                    run_id=run_id,
                    trigger_type=TriggerType.REVIEW_REPORT_CREATED,
                    source_type="agent_session",
                    source_id=session.id,
                    dedupe_key=dedupe_key,
                    reason="Review report created.",
                    payload={"agent_session_id": session.id, "workflow_action_id": session.workflow_action_id},
                )
                if trigger is not None:
                    derived.append(trigger)

        if self._trigger_enabled(TriggerType.DISCUSSION_COMPLETED.value):
            discussions = self.session.scalars(select(Discussion).where(Discussion.run_id == run_id)).all()
            for discussion in discussions:
                if discussion.status.value != "completed":
                    continue
                dedupe_key = f"discussion:{discussion.id}:{discussion.rounds_completed}"
                trigger = self._create_trigger_if_missing(
                    run_id=run_id,
                    trigger_type=TriggerType.DISCUSSION_COMPLETED,
                    source_type="discussion",
                    source_id=discussion.id,
                    dedupe_key=dedupe_key,
                    reason=f"Discussion {discussion.title} completed.",
                    payload={"discussion_id": discussion.id, "goal_id": discussion.goal_id},
                )
                if trigger is not None:
                    derived.append(trigger)

        if self._trigger_enabled(TriggerType.ARBITRATION_COMPLETED.value):
            arbitration_sessions = self.session.scalars(
                select(AgentSession).where(AgentSession.run_id == run_id, AgentSession.output_contract == "arbitration_result")
            ).all()
            for session in arbitration_sessions:
                if not session.output_payload:
                    continue
                dedupe_key = f"arbitration:{session.id}:{session.source_hash or session.updated_at.isoformat()}"
                trigger = self._create_trigger_if_missing(
                    run_id=run_id,
                    trigger_type=TriggerType.ARBITRATION_COMPLETED,
                    source_type="agent_session",
                    source_id=session.id,
                    dedupe_key=dedupe_key,
                    reason="Arbitration result created.",
                    payload={"agent_session_id": session.id, "workflow_action_id": session.workflow_action_id},
                )
                if trigger is not None:
                    derived.append(trigger)

        if self._trigger_enabled(TriggerType.FINAL_REPORT_READINESS_CREATED.value):
            readiness_artifacts = self.session.scalars(
                select(Artifact).where(Artifact.run_id == run_id, Artifact.artifact_type == ArtifactType.FINAL_REPORT_READINESS)
            ).all()
            for artifact in readiness_artifacts:
                dedupe_key = f"final_report_readiness:{artifact.id}:{artifact.current_version_id or 'v1'}"
                trigger = self._create_trigger_if_missing(
                    run_id=run_id,
                    trigger_type=TriggerType.FINAL_REPORT_READINESS_CREATED,
                    source_type="artifact",
                    source_id=artifact.id,
                    dedupe_key=dedupe_key,
                    reason=f"Final report readiness artifact {artifact.name} available.",
                    payload={"artifact_id": artifact.id, "goal_id": artifact.goal_id},
                )
                if trigger is not None:
                    derived.append(trigger)

        return derived

    def _create_trigger_if_missing(
        self,
        *,
        run_id: str,
        trigger_type: TriggerType,
        source_type: str,
        source_id: str,
        dedupe_key: str,
        reason: str,
        payload: dict[str, object],
    ) -> Trigger | None:
        existing = self.trigger_repository.find_existing(
            run_id=run_id,
            source_type=source_type,
            source_id=source_id,
            trigger_type=trigger_type.value,
            dedupe_key=dedupe_key,
        )
        if existing is not None:
            return None

        trigger = Trigger(
            run_id=run_id,
            source_event_id=None,
            trigger_type=trigger_type,
            source_type=source_type,
            source_id=source_id,
            dedupe_key=dedupe_key,
            status=TriggerStatus.OPEN,
            reason=reason,
            payload=payload,
        )
        self.session.add(trigger)
        self.session.flush()
        self.event_store.append_event(
            run_id=run_id,
            source_type="trigger",
            source_id=trigger.id,
            event_type=EventType.TRIGGER_CREATED,
            summary=reason,
            payload={
                "trigger_id": trigger.id,
                "trigger_type": trigger.trigger_type.value,
                "source_type": source_type,
                "source_id": source_id,
                "dedupe_key": dedupe_key,
            },
        )
        return trigger

    def _trigger_enabled(self, trigger_name: str) -> bool:
        config = self.settings.triggers_config.get("triggers", {})
        if not isinstance(config, dict):
            return False
        payload = config.get(trigger_name, {})
        if not isinstance(payload, dict):
            return False
        return bool(payload.get("enabled", False))
