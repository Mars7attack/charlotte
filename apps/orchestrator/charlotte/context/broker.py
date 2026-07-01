from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import ContextPack, ContextPackType, Decision, Event, EventType, Goal, GoalStatus, RoleSnapshot, Run
from charlotte.second_brain.store import SecondBrainStore


class ContextBroker:
    def __init__(self, session: Session, event_store: EventStore, second_brain: SecondBrainStore) -> None:
        self.session = session
        self.event_store = event_store
        self.second_brain = second_brain

    def build_task_context_pack(self, *, run: Run, goal: Goal, agent_id: str) -> ContextPack:
        memory_hits = self.second_brain.search(run.initial_prompt, limit=3)
        memory_excerpt = "\n".join(f"- {item['title']}: {item['summary']}" for item in memory_hits)
        active_goals = self.session.scalars(
            select(Goal)
            .where(Goal.run_id == run.id, Goal.status.in_([GoalStatus.IN_PROGRESS, GoalStatus.BLOCKED, GoalStatus.NEEDS_REVIEW, GoalStatus.NEEDS_ARBITRATION]))
            .order_by(Goal.created_at.asc())
        ).all()
        recent_decisions = self.session.scalars(
            select(Decision).where(Decision.run_id == run.id).order_by(Decision.created_at.desc()).limit(3)
        ).all()
        latest_snapshot = self.session.scalar(
            select(RoleSnapshot).where(RoleSnapshot.run_id == run.id).order_by(RoleSnapshot.created_at.desc())
        )
        recent_events = self.session.scalars(
            select(Event).where(Event.run_id == run.id).order_by(Event.created_at.desc()).limit(5)
        ).all()
        content = (
            "Charlotte control-plane context pack.\n\n"
            f"Global goal: {goal.title}\n"
            f"Initial prompt: {run.initial_prompt}\n"
            "Constraints: LangGraph central, Goal Engine for transitions, Project Director as the only real domain agent, "
            "OpenRouter via Model Router, local sandbox, local Second Brain.\n"
        )
        if memory_excerpt:
            content += f"\nSecond Brain excerpt:\n{memory_excerpt}\n"
        if active_goals:
            content += "\nActive goals:\n"
            content += "\n".join(f"- {item.title} [{item.status.value}]" for item in active_goals[:5])
            content += "\n"
        if recent_decisions:
            content += "\nRecent decisions:\n"
            content += "\n".join(f"- {item.title} [{item.status.value}]" for item in recent_decisions)
            content += "\n"
        if latest_snapshot:
            content += f"\nLatest role snapshot: {latest_snapshot.role.value}\n"
        if recent_events:
            content += "\nRecent events:\n"
            content += "\n".join(f"- {item.event_type.value}: {item.summary}" for item in reversed(recent_events))
            content += "\n"

        token_estimate = max(1, len(content) // 4)
        input_sources = ["global_goal", "initial_prompt", "phase_02_constraints", "active_goals", "recent_events"]
        if memory_hits:
            input_sources.append("second_brain")
        if recent_decisions:
            input_sources.append("recent_decisions")
        if latest_snapshot:
            input_sources.append("role_snapshot")

        pack = ContextPack(
            run_id=run.id,
            agent_id=agent_id,
            goal_id=goal.id,
            context_type=ContextPackType.TASK,
            input_sources=input_sources,
            content=content,
            token_estimate=token_estimate,
            created_by="context_broker",
        )
        self.session.add(pack)
        self.session.flush()
        self.event_store.append_event(
            run_id=run.id,
            source_type="context_broker",
            source_id=pack.id,
            event_type=EventType.CONTEXT_PACK_CREATED,
            summary="Context Pack created.",
            payload={
                "context_pack_id": pack.id,
                "token_estimate": pack.token_estimate,
                "sources": input_sources,
            },
        )
        return pack
