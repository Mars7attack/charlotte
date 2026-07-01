from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from charlotte.config.settings import Settings
from charlotte.goals.engine import GoalEngine
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import EventType, Trigger, TriggerStatus, TriggerType, WorkflowAction, WorkflowActionStatus, WorkflowActionType
from charlotte.persistence.repositories import GoalRepository, TriggerRepository, WorkflowActionRepository


@dataclass(slots=True)
class CoordinationResult:
    created_actions: list[WorkflowAction]
    ignored_triggers: list[str]


class RunCoordinator:
    def __init__(
        self,
        *,
        session: Session,
        settings: Settings,
        event_store: EventStore,
        goal_engine: GoalEngine,
        goal_repository: GoalRepository | None = None,
        trigger_repository: TriggerRepository | None = None,
        workflow_action_repository: WorkflowActionRepository | None = None,
    ) -> None:
        self.session = session
        self.settings = settings
        self.event_store = event_store
        self.goal_engine = goal_engine
        self.goal_repository = goal_repository or GoalRepository(session)
        self.trigger_repository = trigger_repository or TriggerRepository(session)
        self.workflow_action_repository = workflow_action_repository or WorkflowActionRepository(session)

    def coordinate_run(self, run_id: str) -> CoordinationResult:
        created_actions: list[WorkflowAction] = []
        ignored_triggers: list[str] = []
        for trigger in self.trigger_repository.list_by_run(run_id, status=TriggerStatus.OPEN):
            action_type = self._action_type_for_trigger(trigger)
            if action_type is None:
                self._resolve_trigger(trigger, status=TriggerStatus.IGNORED, reason="dashboard_observation_only")
                ignored_triggers.append(trigger.id)
                continue

            dedupe_key = f"trigger:{trigger.id}:{action_type.value}"
            existing = self.workflow_action_repository.find_equivalent(
                trigger_id=trigger.id,
                action_type=action_type.value,
                dedupe_key=dedupe_key,
            )
            if existing is not None:
                self._resolve_trigger(trigger, status=TriggerStatus.RESOLVED, reason="equivalent_action_exists")
                continue

            action = WorkflowAction(
                run_id=trigger.run_id,
                trigger_id=trigger.id,
                dedupe_key=dedupe_key,
                action_type=action_type,
                requested_by="control_plane.coordinator",
                assigned_to="project_director",
                status=WorkflowActionStatus.PENDING,
                reason=self._action_reason(trigger, action_type),
                input_payload={
                    "trigger_id": trigger.id,
                    "trigger_type": trigger.trigger_type.value,
                    "source_type": trigger.source_type,
                    "source_id": trigger.source_id,
                    "trigger_payload": trigger.payload,
                },
            )
            self.session.add(action)
            self.session.flush()
            self.event_store.append_event(
                run_id=trigger.run_id,
                source_type="workflow_action",
                source_id=action.id,
                event_type=EventType.WORKFLOW_ACTION_CREATED,
                summary=action.reason,
                payload={
                    "workflow_action_id": action.id,
                    "trigger_id": trigger.id,
                    "action_type": action.action_type.value,
                    "dedupe_key": action.dedupe_key,
                },
            )
            self._resolve_trigger(trigger, status=TriggerStatus.RESOLVED, reason=f"action_created:{action.action_type.value}")
            created_actions.append(action)

        return CoordinationResult(created_actions=created_actions, ignored_triggers=ignored_triggers)

    def _action_type_for_trigger(self, trigger: Trigger) -> WorkflowActionType | None:
        if trigger.trigger_type == TriggerType.GOAL_BLOCKED:
            goal = self.goal_repository.get_required(trigger.source_id)
            if self.goal_engine.blocker_requires_arbitration(goal):
                return WorkflowActionType.DECISION_ARBITRATION
            return WorkflowActionType.WORK_SESSION
        if trigger.trigger_type == TriggerType.GOAL_READY_FOR_REVIEW:
            return WorkflowActionType.REVIEW_TASK
        if trigger.trigger_type == TriggerType.GOAL_NEEDS_ARBITRATION:
            return WorkflowActionType.DECISION_ARBITRATION
        if trigger.trigger_type == TriggerType.ALL_REQUIRED_GOALS_VALIDATED:
            return WorkflowActionType.RUN_FINALIZATION
        return None

    def _action_reason(self, trigger: Trigger, action_type: WorkflowActionType) -> str:
        return f"Coordinator created {action_type.value} from trigger {trigger.trigger_type.value}."

    def _resolve_trigger(self, trigger: Trigger, *, status: TriggerStatus, reason: str) -> None:
        trigger.status = status
        trigger.resolved_at = trigger.resolved_at or datetime.now(UTC)
        self.event_store.append_event(
            run_id=trigger.run_id,
            source_type="trigger",
            source_id=trigger.id,
            event_type=EventType.TRIGGER_RESOLVED,
            summary=f"Trigger {trigger.trigger_type.value} marked {status.value}.",
            payload={"trigger_id": trigger.id, "status": status.value, "reason": reason},
        )
