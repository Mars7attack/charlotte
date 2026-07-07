from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.persistence.models import (
    Decision,
    Goal,
    GoalStatusHistory,
    RoleSnapshot,
    ToolCall,
    Trigger,
    TriggerStatus,
    WorkflowAction,
    WorkflowActionStatus,
    WorkSession,
)


class GoalRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, goal_id: str) -> Goal | None:
        return self.session.get(Goal, goal_id)

    def get_required(self, goal_id: str) -> Goal:
        goal = self.get(goal_id)
        if goal is None:
            raise RuntimeError(f"Goal {goal_id} not found.")
        return goal

    def get_global_goal(self, run_id: str) -> Goal | None:
        return self.session.scalar(
            select(Goal).where(Goal.run_id == run_id, Goal.parent_goal_id.is_(None)).order_by(Goal.created_at.asc())
        )

    def list_by_run(self, run_id: str) -> list[Goal]:
        return list(self.session.scalars(select(Goal).where(Goal.run_id == run_id).order_by(Goal.created_at.asc())).all())

    def list_children(self, parent_goal_id: str) -> list[Goal]:
        return list(
            self.session.scalars(select(Goal).where(Goal.parent_goal_id == parent_goal_id).order_by(Goal.created_at.asc())).all()
        )

    def find_by_run_and_artifact_key(self, run_id: str, artifact_key: str) -> Goal | None:
        for goal in self.list_by_run(run_id):
            for key in ("phase06_artifact", "phase04_artifact"):
                payload = goal.validation_criteria.get(key)
                if not isinstance(payload, dict):
                    continue
                if str(payload.get("artifact_key") or "").strip() == artifact_key:
                    return goal
        return None

    def latest_history_for_goal(self, goal_id: str) -> GoalStatusHistory | None:
        return self.session.scalar(
            select(GoalStatusHistory)
            .where(GoalStatusHistory.goal_id == goal_id)
            .order_by(GoalStatusHistory.created_at.desc(), GoalStatusHistory.id.desc())
        )


class TriggerRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list_by_run(self, run_id: str, *, status: TriggerStatus | None = None) -> list[Trigger]:
        stmt = select(Trigger).where(Trigger.run_id == run_id)
        if status is not None:
            stmt = stmt.where(Trigger.status == status)
        stmt = stmt.order_by(Trigger.created_at.asc())
        return list(self.session.scalars(stmt).all())

    def find_existing(
        self,
        *,
        run_id: str,
        source_type: str,
        source_id: str,
        trigger_type: str,
        dedupe_key: str,
    ) -> Trigger | None:
        return self.session.scalar(
            select(Trigger).where(
                Trigger.run_id == run_id,
                Trigger.source_type == source_type,
                Trigger.source_id == source_id,
                Trigger.trigger_type == trigger_type,
                Trigger.dedupe_key == dedupe_key,
            )
        )


class WorkflowActionRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list_by_run(self, run_id: str, *, status: WorkflowActionStatus | None = None) -> list[WorkflowAction]:
        stmt = select(WorkflowAction).where(WorkflowAction.run_id == run_id)
        if status is not None:
            stmt = stmt.where(WorkflowAction.status == status)
        stmt = stmt.order_by(WorkflowAction.created_at.asc())
        return list(self.session.scalars(stmt).all())

    def get(self, action_id: str) -> WorkflowAction | None:
        return self.session.get(WorkflowAction, action_id)

    def get_required(self, action_id: str) -> WorkflowAction:
        action = self.get(action_id)
        if action is None:
            raise RuntimeError(f"Workflow action {action_id} not found.")
        return action

    def find_equivalent(
        self,
        *,
        trigger_id: str | None,
        action_type: str,
        dedupe_key: str,
    ) -> WorkflowAction | None:
        return self.session.scalar(
            select(WorkflowAction).where(
                WorkflowAction.trigger_id == trigger_id,
                WorkflowAction.action_type == action_type,
                WorkflowAction.dedupe_key == dedupe_key,
            )
        )

    def first_pending(self, run_id: str) -> WorkflowAction | None:
        return self.session.scalar(
            select(WorkflowAction)
            .where(WorkflowAction.run_id == run_id, WorkflowAction.status == WorkflowActionStatus.PENDING)
            .order_by(WorkflowAction.created_at.asc())
        )


class WorkSessionRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list_by_run(self, run_id: str) -> list[WorkSession]:
        return list(
            self.session.scalars(select(WorkSession).where(WorkSession.run_id == run_id).order_by(WorkSession.created_at.asc())).all()
        )

    def find_by_workflow_action(self, workflow_action_id: str) -> WorkSession | None:
        return self.session.scalar(select(WorkSession).where(WorkSession.workflow_action_id == workflow_action_id))

    def find_by_workflow_action_and_session_type(
        self,
        workflow_action_id: str,
        session_type: str | None,
    ) -> WorkSession | None:
        stmt = select(WorkSession).where(WorkSession.workflow_action_id == workflow_action_id)
        if session_type is None:
            stmt = stmt.where(WorkSession.session_type.is_(None))
        else:
            stmt = stmt.where(WorkSession.session_type == session_type)
        return self.session.scalar(stmt)


class DecisionRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list_by_run(self, run_id: str) -> list[Decision]:
        return list(self.session.scalars(select(Decision).where(Decision.run_id == run_id).order_by(Decision.created_at.asc())).all())

    def find_by_workflow_action(self, workflow_action_id: str) -> Decision | None:
        return self.session.scalar(select(Decision).where(Decision.workflow_action_id == workflow_action_id))


class RoleSnapshotRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list_by_run(self, run_id: str) -> list[RoleSnapshot]:
        return list(
            self.session.scalars(select(RoleSnapshot).where(RoleSnapshot.run_id == run_id).order_by(RoleSnapshot.created_at.asc())).all()
        )

    def latest_for_role(self, run_id: str, role: str) -> RoleSnapshot | None:
        return self.session.scalar(
            select(RoleSnapshot)
            .where(RoleSnapshot.run_id == run_id, RoleSnapshot.role == role)
            .order_by(RoleSnapshot.is_current.desc(), RoleSnapshot.created_at.desc(), RoleSnapshot.id.desc())
        )


class ToolCallRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list_by_run(self, run_id: str) -> list[ToolCall]:
        return list(self.session.scalars(select(ToolCall).where(ToolCall.run_id == run_id).order_by(ToolCall.created_at.asc())).all())
