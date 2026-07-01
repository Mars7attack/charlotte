from __future__ import annotations

from sqlalchemy.orm import Session

from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import ContextPack, ContextPackType, Goal, Run, EventType
from charlotte.second_brain.store import SecondBrainStore


class ContextBroker:
    def __init__(self, session: Session, event_store: EventStore, second_brain: SecondBrainStore) -> None:
        self.session = session
        self.event_store = event_store
        self.second_brain = second_brain

    def build_task_context_pack(self, *, run: Run, goal: Goal, agent_id: str) -> ContextPack:
        memory_hits = self.second_brain.search(run.initial_prompt, limit=3)
        memory_excerpt = "\n".join(f"- {item['title']}: {item['summary']}" for item in memory_hits)
        content = (
            "Charlotte Phase 01 bootstrap observable run.\n\n"
            f"Global goal: {goal.title}\n"
            f"Initial prompt: {run.initial_prompt}\n"
            "Constraints: single LangGraph, Project Director only, OpenRouter via Model Router, "
            "local sandbox smoke, local Second Brain smoke.\n"
        )
        if memory_excerpt:
            content += f"\nSecond Brain excerpt:\n{memory_excerpt}\n"

        token_estimate = max(1, len(content) // 4)
        input_sources = ["global_goal", "initial_prompt", "phase_01_constraints"]
        if memory_hits:
            input_sources.append("second_brain")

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
            summary="Context Pack Phase 01 created.",
            payload={
                "context_pack_id": pack.id,
                "token_estimate": pack.token_estimate,
                "sources": input_sources,
            },
        )
        return pack
