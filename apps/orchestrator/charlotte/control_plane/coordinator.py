from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from charlotte.artifacts.contracts import artifact_spec_by_key
from charlotte.artifacts.idempotency import stable_hash
from charlotte.config.settings import Settings
from charlotte.goals.engine import GoalEngine
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import EventType, Trigger, TriggerStatus, TriggerType, WorkflowAction, WorkflowActionStatus, WorkflowActionType
from charlotte.persistence.repositories import GoalRepository, TriggerRepository, WorkflowActionRepository


@dataclass(slots=True)
class CoordinationResult:
    created_actions: list[WorkflowAction]
    ignored_triggers: list[str]


@dataclass(slots=True)
class ActionBlueprint:
    action_type: WorkflowActionType
    dedupe_key: str
    assigned_to: str | None
    reason: str
    input_payload: dict[str, Any]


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
            action_types = self._action_types_for_trigger(trigger)
            if not action_types:
                self._resolve_trigger(trigger, status=TriggerStatus.IGNORED, reason="dashboard_observation_only")
                ignored_triggers.append(trigger.id)
                continue

            goal = None
            phase03 = None
            if trigger.source_type == "goal":
                goal = self.goal_repository.get_required(trigger.source_id)
                raw_phase03 = goal.validation_criteria.get("phase03")
                phase03 = raw_phase03 if isinstance(raw_phase03, dict) else None
            blueprints = self._action_blueprints_for_trigger(
                trigger,
                action_types=action_types,
                goal=goal,
                phase03=phase03,
            )
            if not blueprints:
                ignored_reason = (
                    "no_concrete_revision_requests"
                    if trigger.trigger_type == TriggerType.ARTIFACT_NEEDS_REVISION
                    else "dashboard_observation_only"
                )
                self._resolve_trigger(trigger, status=TriggerStatus.IGNORED, reason=ignored_reason)
                ignored_triggers.append(trigger.id)
                continue

            created_for_trigger = False
            all_existing = True
            for blueprint in blueprints:
                existing = self.workflow_action_repository.find_equivalent(
                    trigger_id=trigger.id,
                    action_type=blueprint.action_type.value,
                    dedupe_key=blueprint.dedupe_key,
                )
                if existing is not None:
                    continue
                all_existing = False
                action = WorkflowAction(
                    run_id=trigger.run_id,
                    trigger_id=trigger.id,
                    dedupe_key=blueprint.dedupe_key,
                    action_type=blueprint.action_type,
                    requested_by="control_plane.coordinator",
                    assigned_to=blueprint.assigned_to,
                    status=WorkflowActionStatus.PENDING,
                    reason=blueprint.reason,
                    input_payload=blueprint.input_payload,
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
                created_actions.append(action)
                created_for_trigger = True

            if created_for_trigger:
                self._resolve_trigger(
                    trigger,
                    status=TriggerStatus.RESOLVED,
                    reason="action_created:" + ",".join(action_type.value for action_type in action_types),
                )
            elif all_existing:
                self._resolve_trigger(trigger, status=TriggerStatus.RESOLVED, reason="equivalent_action_exists")

        return CoordinationResult(created_actions=created_actions, ignored_triggers=ignored_triggers)

    def _action_types_for_trigger(self, trigger: Trigger) -> list[WorkflowActionType]:
        if trigger.trigger_type == TriggerType.GOAL_BLOCKED:
            goal = self.goal_repository.get_required(trigger.source_id)
            artifact_payload = self._artifact_payload(goal)
            if isinstance(artifact_payload, dict):
                return [WorkflowActionType.ARTIFACT_GENERATION]
            work_session_payload = self._work_session_payload(goal)
            if isinstance(work_session_payload, dict):
                return [WorkflowActionType.WORK_SESSION]
            if self.goal_engine.blocker_requires_arbitration(goal):
                return [WorkflowActionType.DECISION_ARBITRATION]
            return [WorkflowActionType.WORK_SESSION]
        if trigger.trigger_type == TriggerType.GOAL_READY_FOR_REVIEW:
            return [WorkflowActionType.REVIEW_TASK]
        if trigger.trigger_type == TriggerType.GOAL_NEEDS_ARBITRATION:
            return [WorkflowActionType.DECISION_ARBITRATION]
        if trigger.trigger_type == TriggerType.WORK_SESSION_COMPLETED:
            return [WorkflowActionType.CONTEXT_COMPRESSION]
        if trigger.trigger_type == TriggerType.DECISION_VALIDATED:
            return [WorkflowActionType.SECOND_BRAIN_UPDATE]
        if trigger.trigger_type == TriggerType.DECISION_SUPERSEDED:
            return [WorkflowActionType.SECOND_BRAIN_UPDATE]
        if trigger.trigger_type == TriggerType.ARTIFACT_VERSION_CREATED:
            return [WorkflowActionType.CONTEXT_COMPRESSION, WorkflowActionType.SECOND_BRAIN_UPDATE]
        if trigger.trigger_type == TriggerType.REVIEW_REPORT_CREATED:
            return [WorkflowActionType.SECOND_BRAIN_UPDATE]
        if trigger.trigger_type == TriggerType.DISCUSSION_COMPLETED:
            return [WorkflowActionType.CONTEXT_COMPRESSION, WorkflowActionType.SECOND_BRAIN_UPDATE]
        if trigger.trigger_type == TriggerType.ARBITRATION_COMPLETED:
            return [WorkflowActionType.CONTEXT_COMPRESSION, WorkflowActionType.SECOND_BRAIN_UPDATE]
        if trigger.trigger_type == TriggerType.FINAL_REPORT_READINESS_CREATED:
            return [WorkflowActionType.CONTEXT_COMPRESSION, WorkflowActionType.SECOND_BRAIN_UPDATE]
        if trigger.trigger_type == TriggerType.SECOND_BRAIN_UPDATE_REQUESTED:
            return [WorkflowActionType.SECOND_BRAIN_UPDATE]
        if trigger.trigger_type in {TriggerType.CONTEXT_COMPRESSION_REQUESTED, TriggerType.CONTEXT_BUDGET_PRESSURE}:
            return [WorkflowActionType.CONTEXT_COMPRESSION]
        if trigger.trigger_type in {TriggerType.GOAL_NEEDS_REPO_CONTEXT, TriggerType.GOAL_NEEDS_PR_CONTEXT}:
            return [WorkflowActionType.REPO_EXPLORATION]
        if trigger.trigger_type == TriggerType.TECHNICAL_UNKNOWN_REQUIRES_PROTOTYPE:
            return [WorkflowActionType.PROTOTYPE_TASK]
        if trigger.trigger_type in {
            TriggerType.PROTOTYPE_COMPLETED,
            TriggerType.PROTOTYPE_FAILED,
            TriggerType.REPO_EXPLORATION_COMPLETED,
        }:
            return [WorkflowActionType.CONTEXT_COMPRESSION, WorkflowActionType.SECOND_BRAIN_UPDATE]
        if trigger.trigger_type == TriggerType.CONTRADICTION_DETECTED:
            if bool(trigger.payload.get("needs_arbitration")) and not bool(trigger.payload.get("needs_discussion")):
                return [WorkflowActionType.DECISION_ARBITRATION]
            return [WorkflowActionType.CROSS_TEAM_DISCUSSION]
        if trigger.trigger_type == TriggerType.DECISION_NEEDS_ARBITRATION:
            return [WorkflowActionType.DECISION_ARBITRATION]
        if trigger.trigger_type == TriggerType.ARTIFACT_NEEDS_REVISION:
            return [WorkflowActionType.ARTIFACT_REVISION]
        if trigger.trigger_type == TriggerType.QUALITY_SCORE_BELOW_THRESHOLD:
            return [WorkflowActionType.REVIEW_TASK]
        if trigger.trigger_type == TriggerType.ALL_REQUIRED_GOALS_VALIDATED:
            return [WorkflowActionType.RUN_FINALIZATION]
        return []

    def _action_reason(
        self,
        trigger: Trigger,
        action_type: WorkflowActionType,
        *,
        goal,
        artifact_key: str | None = None,
    ) -> str:
        if goal is not None:
            phase03 = self._work_session_payload(goal)
            phase04 = self._artifact_payload(goal)
            if isinstance(phase04, dict) and action_type == WorkflowActionType.ARTIFACT_GENERATION:
                return (
                    f"Coordinator requested artifact generation for {phase04.get('artifact_key')} "
                    f"because goal '{goal.title}' is blocked pending an artifact deliverable."
                )
            if isinstance(phase03, dict) and action_type == WorkflowActionType.WORK_SESSION:
                return (
                    f"Coordinator requested {phase03.get('session_type')} because goal '{goal.title}' "
                    f"is blocked and requires domain work."
                )
        if trigger.trigger_type == TriggerType.CONTRADICTION_DETECTED:
            return "Coordinator requested a bounded cross-team discussion after a review contradiction."
        if trigger.trigger_type == TriggerType.DECISION_NEEDS_ARBITRATION:
            return "Coordinator requested Project Director arbitration for a pending decision conflict."
        if trigger.trigger_type == TriggerType.ARTIFACT_NEEDS_REVISION:
            if artifact_key:
                return f"Coordinator requested an artifact revision for {artifact_key} after a quality signal."
            return "Coordinator requested an artifact revision after a quality signal."
        if action_type == WorkflowActionType.CONTEXT_COMPRESSION:
            return f"Coordinator requested context compression after trigger {trigger.trigger_type.value}."
        if action_type == WorkflowActionType.SECOND_BRAIN_UPDATE:
            return f"Coordinator requested a Second Brain update after trigger {trigger.trigger_type.value}."
        return f"Coordinator created {action_type.value} from trigger {trigger.trigger_type.value}."

    def _assigned_role_for_trigger(self, trigger: Trigger, goal) -> str | None:
        if goal is not None:
            phase03 = self._work_session_payload(goal)
            phase04 = self._artifact_payload(goal)
            if isinstance(phase04, dict):
                if trigger.trigger_type == TriggerType.ARTIFACT_NEEDS_REVISION:
                    return str(phase04.get("owner_role") or "").strip() or "project_director"
                return str(phase04.get("owner_role") or "").strip() or "project_director"
            if isinstance(phase03, dict):
                return str(phase03.get("owner_role") or "").strip() or "project_director"
        if trigger.trigger_type == TriggerType.GOAL_READY_FOR_REVIEW:
            return "review_supervisor"
        if trigger.trigger_type == TriggerType.ARTIFACT_NEEDS_REVISION:
            requests = trigger.payload.get("artifact_revision_requests")
            if isinstance(requests, list):
                for request in requests:
                    if not isinstance(request, dict):
                        continue
                    artifact_key = str(request.get("target_artifact_key") or "").strip()
                    if not artifact_key:
                        continue
                    try:
                        return artifact_spec_by_key(artifact_key).owner_role
                    except KeyError:
                        continue
        if trigger.trigger_type == TriggerType.CONTRADICTION_DETECTED:
            return "project_director"
        return "project_director"

    def _assigned_role_for_revision_request(self, request: dict[str, Any], goal) -> str | None:
        artifact_key = str(request.get("target_artifact_key") or "").strip()
        if artifact_key:
            try:
                return artifact_spec_by_key(artifact_key).owner_role
            except KeyError:
                pass
        if goal is not None:
            phase04 = self._artifact_payload(goal)
            if isinstance(phase04, dict):
                return str(phase04.get("owner_role") or "").strip() or "project_director"
        return "project_director"

    def _work_session_payload(self, goal) -> dict[str, object] | None:
        for key in ("phase06_work_session", "phase03"):
            payload = goal.validation_criteria.get(key)
            if isinstance(payload, dict):
                return payload
        return None

    def _artifact_payload(self, goal) -> dict[str, object] | None:
        for key in ("phase06_artifact", "phase04_artifact"):
            payload = goal.validation_criteria.get(key)
            if isinstance(payload, dict):
                return payload
        return None

    def _action_blueprints_for_trigger(
        self,
        trigger: Trigger,
        *,
        action_types: list[WorkflowActionType],
        goal,
        phase03: dict[str, object] | None,
    ) -> list[ActionBlueprint]:
        base_payload = {
            "trigger_id": trigger.id,
            "trigger_type": trigger.trigger_type.value,
            "source_type": trigger.source_type,
            "source_id": trigger.source_id,
            "trigger_payload": trigger.payload,
            "phase03": phase03,
        }
        if trigger.trigger_type != TriggerType.ARTIFACT_NEEDS_REVISION:
            return [
                ActionBlueprint(
                    action_type=action_type,
                    dedupe_key=f"trigger:{trigger.id}:{action_type.value}",
                    assigned_to=self._assigned_role_for_trigger(trigger, goal),
                    reason=self._action_reason(trigger, action_type, goal=goal),
                    input_payload={
                        **base_payload,
                        **self._phase07_payload_for_action(trigger=trigger, action_type=action_type),
                    },
                )
                for action_type in action_types
            ]

        return self._artifact_revision_blueprints(trigger, goal=goal, base_payload=base_payload)

    def _phase07_payload_for_action(
        self,
        *,
        trigger: Trigger,
        action_type: WorkflowActionType,
    ) -> dict[str, Any]:
        if action_type == WorkflowActionType.CONTEXT_COMPRESSION:
            if trigger.trigger_type == TriggerType.WORK_SESSION_COMPLETED:
                return {"mode": "work_session_summary", "source_type": "work_session", "source_id": trigger.source_id}
            if trigger.trigger_type == TriggerType.ARTIFACT_VERSION_CREATED:
                return {"mode": "artifact_summary", "source_type": "artifact_version", "source_id": trigger.source_id}
            if trigger.trigger_type == TriggerType.DISCUSSION_COMPLETED:
                return {"mode": "discussion_summary", "source_type": "discussion", "source_id": trigger.source_id}
            if trigger.trigger_type == TriggerType.CONTEXT_COMPRESSION_REQUESTED:
                requested_mode = str(trigger.payload.get("mode") or "state_digest")
                return {"mode": requested_mode, "source_type": trigger.source_type, "source_id": trigger.source_id}
            return {"mode": "state_digest", "source_type": trigger.source_type, "source_id": trigger.source_id}
        if action_type == WorkflowActionType.SECOND_BRAIN_UPDATE:
            requested_kind = "reflect" if str(trigger.payload.get("update_kind") or "") == "reflect" else "update"
            return {"update_kind": requested_kind, "source_type": trigger.source_type, "source_id": trigger.source_id}
        if action_type == WorkflowActionType.REPO_EXPLORATION:
            return {
                "target": str(trigger.payload.get("target") or "."),
                "target_type": "github_pr" if trigger.trigger_type == TriggerType.GOAL_NEEDS_PR_CONTEXT else "local_repo",
                "query": str(trigger.payload.get("query") or trigger.reason),
                "include_diff": trigger.trigger_type == TriggerType.GOAL_NEEDS_PR_CONTEXT,
                "source_refs": trigger.payload.get("source_refs") or [],
            }
        if action_type == WorkflowActionType.PROTOTYPE_TASK:
            return {
                "objective": str(trigger.payload.get("objective") or trigger.reason),
                "hypotheses": trigger.payload.get("hypotheses") or [],
                "source_refs": trigger.payload.get("source_refs") or [],
            }
        return {}

    def _artifact_revision_blueprints(
        self,
        trigger: Trigger,
        *,
        goal,
        base_payload: dict[str, Any],
    ) -> list[ActionBlueprint]:
        requests: list[dict[str, Any]] = []
        raw_requests = trigger.payload.get("artifact_revision_requests")
        if isinstance(raw_requests, list):
            for request in raw_requests:
                if not isinstance(request, dict):
                    continue
                artifact_key = str(request.get("target_artifact_key") or "").strip()
                if not artifact_key:
                    continue
                requests.append(request)

        if not requests and goal is not None:
            artifact_payload = self._artifact_payload(goal)
            if isinstance(artifact_payload, dict):
                artifact_key = str(artifact_payload.get("artifact_key") or "").strip()
                if artifact_key:
                    requests.append(
                        {
                            "target_artifact_key": artifact_key,
                            "target_artifact_id": None,
                            "source_artifact_version_id": None,
                            "requested_changes": ["Address the issues surfaced by the latest review report."],
                            "reason": str(trigger.reason or "Artifact revision requested by the control plane.")[:1200],
                            "severity": "high",
                            "related_decision_ids": [],
                            "source_refs": [],
                        }
                    )

        blueprints: list[ActionBlueprint] = []
        for request in requests:
            artifact_key = str(request.get("target_artifact_key") or "").strip()
            artifact_goal = self.goal_repository.find_by_run_and_artifact_key(trigger.run_id, artifact_key)
            request_key = stable_hash(
                {
                    "target_artifact_key": artifact_key,
                    "source_artifact_version_id": request.get("source_artifact_version_id"),
                    "requested_changes": request.get("requested_changes", []),
                }
            )
            input_payload = {
                **base_payload,
                **request,
                "artifact_revision_requests": [request],
            }
            if artifact_goal is not None:
                input_payload["goal_id"] = artifact_goal.id
                input_payload["source_type"] = "goal"
                input_payload["source_id"] = artifact_goal.id
                input_payload["trigger_source_type"] = trigger.source_type
                input_payload["trigger_source_id"] = trigger.source_id
            blueprints.append(
                ActionBlueprint(
                    action_type=WorkflowActionType.ARTIFACT_REVISION,
                    dedupe_key=f"trigger:{trigger.id}:artifact_revision:{request_key}",
                    assigned_to=self._assigned_role_for_revision_request(request, goal),
                    reason=self._action_reason(
                        trigger,
                        WorkflowActionType.ARTIFACT_REVISION,
                        goal=goal,
                        artifact_key=artifact_key,
                    ),
                    input_payload=input_payload,
                )
            )
        return blueprints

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
