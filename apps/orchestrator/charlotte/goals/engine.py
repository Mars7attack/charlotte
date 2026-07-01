from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from charlotte.config.settings import Settings
from charlotte.goals.status import DEFAULT_ALLOWED_TRANSITIONS, allowed_transitions_from_config
from charlotte.goals.validators import (
    blocker_requires_arbitration,
    criteria_ready_for_review,
    criteria_require_arbitration,
    has_critical_blocker,
    normalize_blockers,
)
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import Event, EventType, Goal, GoalPriority, GoalStatus, GoalStatusHistory
from charlotte.persistence.repositories import GoalRepository


@dataclass(slots=True)
class GoalTransitionResult:
    goal: Goal
    history: GoalStatusHistory | None
    event: Event | None


@dataclass(slots=True)
class GoalCreationSpec:
    title: str
    description: str
    priority: GoalPriority = GoalPriority.RECOMMENDED
    participants: list[str] | None = None
    validation_criteria: dict[str, Any] | None = None
    blockers: list[dict[str, Any]] | None = None
    owner_agent_id: str | None = None
    initial_status: GoalStatus = GoalStatus.NOT_STARTED


class GoalTransitionError(RuntimeError):
    pass


class GoalEngine:
    def __init__(
        self,
        *,
        session: Session,
        settings: Settings,
        event_store: EventStore,
        repository: GoalRepository | None = None,
    ) -> None:
        self.session = session
        self.settings = settings
        self.event_store = event_store
        self.repository = repository or GoalRepository(session)
        self.allowed_transitions = allowed_transitions_from_config(settings.goals_config) or DEFAULT_ALLOWED_TRANSITIONS

    def create_goal(
        self,
        *,
        run_id: str,
        title: str,
        description: str,
        created_by: str,
        parent_goal_id: str | None = None,
        priority: GoalPriority = GoalPriority.RECOMMENDED,
        participants: list[str] | None = None,
        validation_criteria: dict[str, Any] | None = None,
        blockers: list[dict[str, Any]] | None = None,
        owner_agent_id: str | None = None,
        initial_status: GoalStatus = GoalStatus.NOT_STARTED,
    ) -> Goal:
        goal = Goal(
            run_id=run_id,
            parent_goal_id=parent_goal_id,
            title=title,
            description=description,
            status=initial_status,
            priority=priority,
            owner_agent_id=owner_agent_id,
            participants=participants or [],
            validation_criteria=validation_criteria or {},
            blockers=normalize_blockers(blockers or []),
            created_by=created_by,
        )
        self.session.add(goal)
        self.session.flush()

        history = GoalStatusHistory(
            goal_id=goal.id,
            previous_status=None,
            new_status=initial_status,
            reason="goal created",
            changed_by=created_by,
        )
        self.session.add(history)
        self.session.flush()

        self.event_store.append_event(
            run_id=run_id,
            source_type="goal",
            source_id=goal.id,
            event_type=EventType.GOAL_CREATED,
            summary=f"Goal created: {title}.",
            payload={
                "goal_id": goal.id,
                "parent_goal_id": parent_goal_id,
                "status": initial_status.value,
                "priority": priority.value,
            },
        )
        if parent_goal_id:
            self.event_store.append_event(
                run_id=run_id,
                source_type="goal",
                source_id=goal.id,
                event_type=EventType.GOAL_CHILD_CREATED,
                summary=f"Child goal created for parent {parent_goal_id}.",
                payload={"goal_id": goal.id, "parent_goal_id": parent_goal_id},
            )
        return goal

    def create_child_goals(
        self,
        *,
        parent_goal_id: str,
        specs: list[GoalCreationSpec],
        created_by: str,
    ) -> list[Goal]:
        parent_goal = self.repository.get_required(parent_goal_id)
        created: list[Goal] = []
        existing_titles = {goal.title for goal in self.repository.list_children(parent_goal_id)}
        for spec in specs:
            if spec.title in existing_titles:
                continue
            goal = self.create_goal(
                run_id=parent_goal.run_id,
                parent_goal_id=parent_goal_id,
                title=spec.title,
                description=spec.description,
                created_by=created_by,
                priority=spec.priority,
                participants=spec.participants,
                validation_criteria=spec.validation_criteria,
                blockers=spec.blockers,
                owner_agent_id=spec.owner_agent_id,
                initial_status=spec.initial_status,
            )
            created.append(goal)
            existing_titles.add(spec.title)
        return created

    def transition_goal(
        self,
        *,
        goal_id: str,
        new_status: GoalStatus,
        reason: str,
        changed_by: str,
    ) -> GoalTransitionResult:
        goal = self.repository.get_required(goal_id)
        if goal.status == new_status:
            return GoalTransitionResult(goal=goal, history=None, event=None)

        allowed = self.allowed_transitions.get(goal.status.value, set())
        if new_status.value not in allowed:
            raise GoalTransitionError(f"Invalid goal transition {goal.status.value} -> {new_status.value} for {goal.id}")

        previous_status = goal.status
        goal.status = new_status
        if new_status == GoalStatus.VALIDATED:
            goal.validated_at = goal.validated_at or datetime.now(UTC)
        history = GoalStatusHistory(
            goal_id=goal.id,
            previous_status=previous_status,
            new_status=new_status,
            reason=reason,
            changed_by=changed_by,
        )
        self.session.add(history)
        self.session.flush()
        event = self.event_store.append_event(
            run_id=goal.run_id,
            source_type="goal",
            source_id=goal.id,
            event_type=EventType.GOAL_STATUS_CHANGED,
            summary=f"Goal {goal.title} moved to {new_status.value}.",
            payload={
                "goal_id": goal.id,
                "previous_status": previous_status.value,
                "new_status": new_status.value,
                "reason": reason,
                "history_id": history.id,
            },
        )
        return GoalTransitionResult(goal=goal, history=history, event=event)

    def add_blocker(self, *, goal_id: str, blocker: dict[str, Any], changed_by: str) -> Goal:
        goal = self.repository.get_required(goal_id)
        blockers = normalize_blockers(goal.blockers)
        blockers.append(blocker)
        goal.blockers = blockers
        self.event_store.append_event(
            run_id=goal.run_id,
            source_type="goal",
            source_id=goal.id,
            event_type=EventType.GOAL_BLOCKER_ADDED,
            summary=f"Blocker added to goal {goal.title}.",
            payload={"goal_id": goal.id, "blocker": blocker, "changed_by": changed_by},
        )
        if blocker.get("critical", False):
            self.block_goal(
                goal_id=goal.id,
                reason=f"critical blocker added: {blocker.get('label', 'unknown blocker')}",
                changed_by=changed_by,
            )
        return goal

    def block_goal(self, *, goal_id: str, reason: str, changed_by: str) -> GoalTransitionResult:
        goal = self.repository.get_required(goal_id)
        if goal.status == GoalStatus.BLOCKED:
            return GoalTransitionResult(goal=goal, history=None, event=None)
        if goal.status == GoalStatus.NOT_STARTED:
            self.transition_goal(
                goal_id=goal.id,
                new_status=GoalStatus.IN_PROGRESS,
                reason="goal entered control loop before block",
                changed_by=changed_by,
            )
        return self.transition_goal(
            goal_id=goal.id,
            new_status=GoalStatus.BLOCKED,
            reason=reason,
            changed_by=changed_by,
        )

    def evaluate_goal(self, goal_id: str, *, changed_by: str) -> GoalTransitionResult | None:
        goal = self.repository.get_required(goal_id)
        if goal.status in {GoalStatus.VALIDATED, GoalStatus.REJECTED, GoalStatus.SUPERSEDED, GoalStatus.CANCELLED}:
            return None

        blockers = normalize_blockers(goal.blockers)
        if has_critical_blocker(blockers):
            if goal.status != GoalStatus.BLOCKED:
                return self.block_goal(
                    goal_id=goal.id,
                    reason="critical blocker present",
                    changed_by=changed_by,
                )
            return None

        if criteria_require_arbitration(goal.validation_criteria):
            if goal.status != GoalStatus.NEEDS_ARBITRATION:
                return self.transition_goal(
                    goal_id=goal.id,
                    new_status=GoalStatus.NEEDS_ARBITRATION,
                    reason="validation criteria require arbitration",
                    changed_by=changed_by,
                )
            return None

        if criteria_ready_for_review(goal.validation_criteria):
            if goal.status != GoalStatus.NEEDS_REVIEW:
                return self.transition_goal(
                    goal_id=goal.id,
                    new_status=GoalStatus.NEEDS_REVIEW,
                    reason="validation criteria satisfied",
                    changed_by=changed_by,
                )
            return None

        if goal.status == GoalStatus.NOT_STARTED:
            return self.transition_goal(
                goal_id=goal.id,
                new_status=GoalStatus.IN_PROGRESS,
                reason="goal entered control loop",
                changed_by=changed_by,
            )

        if goal.status == GoalStatus.BLOCKED:
            return self.transition_goal(
                goal_id=goal.id,
                new_status=GoalStatus.IN_PROGRESS,
                reason="critical blocker cleared",
                changed_by=changed_by,
            )

        return None

    def evaluate_parent_goal(self, parent_goal_id: str, *, changed_by: str) -> GoalTransitionResult | None:
        parent = self.repository.get_required(parent_goal_id)
        children = self.repository.list_children(parent_goal_id)
        if not children:
            return None

        child_statuses = {child.status for child in children}
        if all(status == GoalStatus.VALIDATED for status in child_statuses) and parent.status == GoalStatus.IN_PROGRESS:
            return self.transition_goal(
                goal_id=parent.id,
                new_status=GoalStatus.NEEDS_REVIEW,
                reason="all child goals validated",
                changed_by=changed_by,
            )

        if parent.status == GoalStatus.NOT_STARTED:
            return self.transition_goal(
                goal_id=parent.id,
                new_status=GoalStatus.IN_PROGRESS,
                reason="child goals created",
                changed_by=changed_by,
            )
        return None

    def evaluate_run_goals(self, run_id: str, *, changed_by: str) -> list[GoalTransitionResult]:
        transitions: list[GoalTransitionResult] = []
        goals = self.repository.list_by_run(run_id)
        for goal in goals:
            if goal.parent_goal_id is None:
                continue
            result = self.evaluate_goal(goal.id, changed_by=changed_by)
            if result is not None and result.history is not None:
                transitions.append(result)

        for goal in goals:
            if goal.parent_goal_id is not None:
                continue
            result = self.evaluate_parent_goal(goal.id, changed_by=changed_by)
            if result is not None and result.history is not None:
                transitions.append(result)
        return transitions

    def blocker_requires_arbitration(self, goal: Goal) -> bool:
        return blocker_requires_arbitration(goal.blockers)
