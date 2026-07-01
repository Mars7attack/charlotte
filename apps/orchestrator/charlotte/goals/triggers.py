from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from charlotte.config.settings import Settings
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    Decision,
    DecisionStatus,
    EventType,
    Goal,
    GoalPriority,
    GoalStatus,
    Trigger,
    TriggerStatus,
    TriggerType,
)
from charlotte.persistence.repositories import DecisionRepository, GoalRepository, TriggerRepository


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
        created.extend(self._derive_decision_triggers(run_id))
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

    def _derive_run_triggers(self, run_id: str) -> list[Trigger]:
        if not self._trigger_enabled(TriggerType.ALL_REQUIRED_GOALS_VALIDATED.value):
            return []

        goals = self.goal_repository.list_by_run(run_id)
        required_goals = [goal for goal in goals if goal.priority == GoalPriority.REQUIRED]
        if not required_goals:
            return []
        if any(goal.status != GoalStatus.VALIDATED for goal in required_goals):
            return []

        trigger = self._create_trigger_if_missing(
            run_id=run_id,
            trigger_type=TriggerType.ALL_REQUIRED_GOALS_VALIDATED,
            source_type="run",
            source_id=run_id,
            dedupe_key=f"run:{run_id}:all_required_goals_validated:v1",
            reason="All required goals are validated.",
            payload={"goal_ids": [goal.id for goal in required_goals]},
        )
        return [trigger] if trigger is not None else []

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
