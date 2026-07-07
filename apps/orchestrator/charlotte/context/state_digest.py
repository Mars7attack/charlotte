from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.artifacts.idempotency import stable_hash
from charlotte.context.contracts import StateDigestPayload
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    AgentSession,
    Artifact,
    Decision,
    EventType,
    Goal,
    GoalStatus,
    RoleSnapshot,
    Run,
    SecondBrainUpdate,
    StateDigest,
)
from charlotte.second_brain.contracts import SourceRef


def now_utc() -> datetime:
    return datetime.now(UTC)


class StateDigestService:
    def __init__(self, *, session: Session, event_store: EventStore) -> None:
        self.session = session
        self.event_store = event_store

    def latest_current(self, run_id: str, *, digest_type: str = "run_state") -> StateDigest | None:
        return self.session.scalar(
            select(StateDigest)
            .where(StateDigest.run_id == run_id, StateDigest.digest_type == digest_type, StateDigest.is_current.is_(True))
            .order_by(StateDigest.created_at.desc(), StateDigest.id.desc())
        )

    def create_or_supersede(
        self,
        *,
        run: Run,
        workflow_action_id: str | None,
        trigger_id: str | None,
        goal_id: str | None,
        digest_type: str = "run_state",
    ) -> tuple[StateDigest, bool]:
        current_goal = self._select_current_goal(run)
        decisions = [decision for decision in run.decisions if decision.status.value == "validated"][-5:]
        open_questions = self._open_questions(run)
        blockers = self._blockers(run)
        current_artifacts = [artifact for artifact in run.artifacts if artifact.status.value not in {"superseded", "failed"}][-5:]
        current_discussions = [discussion for discussion in run.discussions if discussion.status.value != "failed"][-4:]
        current_reviews = [
            session.output_payload
            for session in run.agent_sessions
            if session.output_contract == "review_report" and session.output_payload
        ][-3:]
        second_brain_signals = [update.write_report or {"status": update.status.value} for update in run.second_brain_updates][-3:]
        source_refs = self._build_source_refs(
            current_goal=current_goal,
            decisions=decisions,
            artifacts=current_artifacts,
            discussions=current_discussions,
            reviews=run.agent_sessions,
            second_brain_updates=run.second_brain_updates,
            role_snapshots=run.role_snapshots,
        )
        source_hash = stable_hash(source_refs)
        current = self.latest_current(run.id, digest_type=digest_type)
        if current is not None and current.source_hash == source_hash:
            return current, True

        payload = StateDigestPayload(
            run_id=run.id,
            current_goal={
                "id": current_goal.id,
                "title": current_goal.title,
                "status": current_goal.status.value,
            }
            if current_goal
            else None,
            current_phase=str(run.config.get("phase") or run.config.get("graph_mode") or "phase-07"),
            key_decisions=[
                {"decision_id": decision.id, "title": decision.title, "type": decision.decision_type.value}
                for decision in decisions
            ],
            active_blockers=blockers,
            open_questions=open_questions,
            current_artifacts=[
                {"artifact_id": artifact.id, "artifact_key": artifact.artifact_key, "status": artifact.status.value}
                for artifact in current_artifacts
            ],
            current_discussions=[
                {"discussion_id": discussion.id, "title": discussion.title, "status": discussion.status.value}
                for discussion in current_discussions
            ],
            current_reviews=current_reviews,
            second_brain_signals=second_brain_signals,
            next_expected_actions=self._next_expected_actions(run),
            deprecated_context=self._deprecated_context(run),
            source_refs=[SourceRef.model_validate(item) for item in source_refs],
        ).model_dump(mode="json")
        if current is not None:
            current.is_current = False
            current.superseded_at = now_utc()
            self.event_store.append_event(
                run_id=run.id,
                source_type="state_digest",
                source_id=current.id,
                event_type=EventType.STATE_DIGEST_SUPERSEDED,
                summary="State digest superseded.",
                payload={"state_digest_id": current.id, "digest_type": current.digest_type},
            )

        digest = StateDigest(
            run_id=run.id,
            workflow_action_id=workflow_action_id,
            trigger_id=trigger_id,
            goal_id=goal_id,
            digest_type=digest_type,
            summary=self._summary_line(payload),
            content=payload,
            source_refs=source_refs,
            source_hash=source_hash,
            contract_version="phase07.v1",
            is_current=True,
            supersedes_digest_id=current.id if current else None,
        )
        self.session.add(digest)
        self.session.flush()
        self.event_store.append_event(
            run_id=run.id,
            source_type="state_digest",
            source_id=digest.id,
            event_type=EventType.STATE_DIGEST_CREATED,
            summary="State digest created.",
            payload={"state_digest_id": digest.id, "digest_type": digest.digest_type},
        )
        return digest, False

    def _select_current_goal(self, run: Run) -> Goal | None:
        priorities = (
            GoalStatus.IN_PROGRESS,
            GoalStatus.BLOCKED,
            GoalStatus.NEEDS_REVIEW,
            GoalStatus.NEEDS_ARBITRATION,
        )
        for status in priorities:
            for goal in run.goals:
                if goal.status == status:
                    return goal
        return run.goals[0] if run.goals else None

    def _blockers(self, run: Run) -> list[dict[str, Any]]:
        blockers: list[dict[str, Any]] = []
        for goal in run.goals:
            if not goal.blockers:
                continue
            blockers.extend(goal.blockers[:4])
        return blockers[:8]

    def _open_questions(self, run: Run) -> list[str]:
        values: list[str] = []
        for snapshot in run.role_snapshots[-6:]:
            questions = snapshot.content.get("open_questions")
            if isinstance(questions, list):
                values.extend(str(item) for item in questions if item)
        return values[:8]

    def _next_expected_actions(self, run: Run) -> list[str]:
        return [action.action_type.value for action in run.workflow_actions if action.status.value == "pending"][:8]

    def _deprecated_context(self, run: Run) -> list[str]:
        values = [
            f"decision:{decision.id}"
            for decision in run.decisions
            if decision.status.value in {"superseded", "deprecated"}
        ]
        return values[:8]

    def _build_source_refs(
        self,
        *,
        current_goal: Goal | None,
        decisions: list[Decision],
        artifacts: list[Artifact],
        discussions: list[Any],
        reviews: list[AgentSession],
        second_brain_updates: list[SecondBrainUpdate],
        role_snapshots: list[RoleSnapshot],
    ) -> list[dict[str, Any]]:
        refs: list[dict[str, Any]] = []
        if current_goal is not None:
            refs.append({"source_type": "goal", "source_id": current_goal.id, "title": current_goal.title, "status": current_goal.status.value})
        refs.extend({"source_type": "decision", "source_id": decision.id, "title": decision.title, "status": decision.status.value} for decision in decisions)
        refs.extend({"source_type": "artifact", "source_id": artifact.id, "title": artifact.name, "status": artifact.status.value} for artifact in artifacts)
        refs.extend({"source_type": "discussion", "source_id": discussion.id, "title": discussion.title, "status": discussion.status.value} for discussion in discussions)
        refs.extend(
            {"source_type": "agent_session", "source_id": review.id, "title": review.summary, "status": review.status.value}
            for review in reviews
            if review.output_contract == "review_report"
        )
        refs.extend(
            {"source_type": "second_brain_update", "source_id": update.id, "title": update.update_kind, "status": update.status.value}
            for update in second_brain_updates[-3:]
        )
        refs.extend(
            {"source_type": "role_snapshot", "source_id": snapshot.id, "title": snapshot.role.value, "status": "current" if snapshot.is_current else "superseded"}
            for snapshot in role_snapshots[-4:]
        )
        return refs[:24]

    def _summary_line(self, payload: dict[str, Any]) -> str:
        goal = payload.get("current_goal") or {}
        blockers = payload.get("active_blockers") or []
        decisions = payload.get("key_decisions") or []
        return (
            f"Current goal: {goal.get('title', 'n/a')} | "
            f"validated decisions: {len(decisions)} | blockers: {len(blockers)}"
        )
