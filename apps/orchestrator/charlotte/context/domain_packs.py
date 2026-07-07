from __future__ import annotations

import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.artifacts.contracts import ArtifactTypeSpec
from charlotte.artifacts.sources import ArtifactSourceBundle
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    Artifact,
    AgentSession,
    ContextPack,
    ContextPackType,
    Decision,
    Event,
    EventType,
    Goal,
    RoleSnapshot,
    Run,
    StateDigest,
    WorkSession,
)
from charlotte.context.source_packs import build_source_aware_ref, with_source_awareness
from charlotte.context.retrieval import SecondBrainRetrieval
from charlotte.second_brain.store import SecondBrainStore


def _serialize_payload(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=True, indent=2, sort_keys=True)


class DomainContextBuilder:
    def __init__(self, session: Session, event_store: EventStore, second_brain: SecondBrainStore) -> None:
        self.session = session
        self.event_store = event_store
        self.second_brain = second_brain
        self.retrieval = SecondBrainRetrieval(session=session, store=second_brain)

    def build_task_pack(
        self,
        *,
        run: Run,
        goal: Goal,
        agent_id: str,
        role: str,
        output_contract: str,
    ) -> ContextPack:
        recent_rollups = self.session.scalars(
            select(WorkSession)
            .where(WorkSession.run_id == run.id, WorkSession.rollup_report.is_not(None))
            .order_by(WorkSession.created_at.desc())
            .limit(3)
        ).all()
        recent_decisions = self.session.scalars(
            select(Decision).where(Decision.run_id == run.id).order_by(Decision.created_at.desc()).limit(5)
        ).all()
        latest_snapshot = self.session.scalar(
            select(RoleSnapshot)
            .where(RoleSnapshot.run_id == run.id)
            .order_by(RoleSnapshot.created_at.desc(), RoleSnapshot.id.desc())
        )
        recent_events = self.session.scalars(
            select(Event).where(Event.run_id == run.id).order_by(Event.created_at.desc()).limit(6)
        ).all()
        memory_hits = self.second_brain.search(run.initial_prompt, limit=3)
        boot_context = self.second_brain.build_boot_context(max_handoffs=2)
        self.event_store.append_event(
            run_id=run.id,
            source_type="second_brain",
            source_id=run.id,
            event_type=EventType.SECOND_BRAIN_SEARCH_EXECUTED,
            summary="Second Brain search executed while building a task pack.",
            payload={"query": run.initial_prompt[:240], "results": len(memory_hits)},
        )

        payload = {
            "schema_name": "context_pack",
            "schema_version": "phase03.v1",
            "contract_version": "1.0",
            "type": "task",
            "role": role,
            "output_contract": output_contract,
            "global_goal": run.global_goal,
            "initial_prompt": run.initial_prompt,
            "goal": {
                "id": goal.id,
                "title": goal.title,
                "description": goal.description,
                "status": goal.status.value,
                "validation_criteria": goal.validation_criteria,
                "blockers": goal.blockers,
            },
            "decisions_validated": [
                {
                    "id": decision.id,
                    "title": decision.title,
                    "status": decision.status.value,
                    "decision_type": decision.decision_type.value,
                    "payload": decision.payload,
                }
                for decision in recent_decisions
                if decision.status.value == "validated"
            ],
            "decisions_proposed": [
                {
                    "id": decision.id,
                    "title": decision.title,
                    "status": decision.status.value,
                    "decision_type": decision.decision_type.value,
                    "payload": decision.payload,
                }
                for decision in recent_decisions
                if decision.status.value == "proposed"
            ],
            "rollup_reports": [work_session.rollup_report for work_session in reversed(recent_rollups)],
            "role_snapshot": latest_snapshot.content if latest_snapshot else None,
            "constraints": [
                "Prisma is canonical.",
                "SQLAlchemy mirrors Prisma.",
                "LangGraph stays central.",
                "Goal Engine owns goal transitions.",
                "Model Router is the only OpenRouter path.",
                "LocalSandboxProvider stays active.",
                "Second Brain runtime is local to the project.",
            ],
            "recent_events": [
                {
                    "event_type": event.event_type.value,
                    "summary": event.summary,
                    "payload": event.payload,
                }
                for event in reversed(recent_events)
            ],
            "boot_context": boot_context,
            "memory_hits": memory_hits,
        }
        input_sources = [
            f"run:{run.id}",
            f"goal:{goal.id}",
            *[f"decision:{decision.id}" for decision in recent_decisions],
            *[f"work_session:{work_session.id}" for work_session in recent_rollups],
            *(["role_snapshot:latest"] if latest_snapshot else []),
            *[f"memory:{item['title']}" for item in memory_hits],
        ]
        return self._persist_pack(
            run_id=run.id,
            goal_id=goal.id,
            agent_id=agent_id,
            context_type=ContextPackType.TASK,
            input_sources=input_sources,
            payload=payload,
        )

    def build_continuation_pack(
        self,
        *,
        run: Run,
        goal: Goal,
        agent_id: str,
        role: str,
        output_contract: str,
        previous_work_session: WorkSession,
    ) -> ContextPack:
        payload = {
            "schema_name": "context_pack",
            "schema_version": "phase03.v1",
            "contract_version": "1.0",
            "type": "continuation",
            "role": role,
            "output_contract": output_contract,
            "resume_goal": goal.title,
            "previous_work_session": {
                "id": previous_work_session.id,
                "session_type": previous_work_session.session_type,
                "summary": previous_work_session.summary,
                "rollup_report": previous_work_session.rollup_report,
            },
            "decisions_since": [
                {
                    "id": decision.id,
                    "title": decision.title,
                    "status": decision.status.value,
                    "payload": decision.payload,
                }
                for decision in self.session.scalars(
                    select(Decision).where(Decision.run_id == run.id).order_by(Decision.created_at.desc()).limit(5)
                ).all()
            ],
            "new_blockers": goal.blockers,
            "obsolete_context_to_ignore": [],
        }
        return self._persist_pack(
            run_id=run.id,
            goal_id=goal.id,
            agent_id=agent_id,
            context_type=ContextPackType.CONTINUATION,
            input_sources=[f"work_session:{previous_work_session.id}", f"goal:{goal.id}", f"run:{run.id}"],
            payload=payload,
        )

    def build_supervisor_review_pack(
        self,
        *,
        run: Run,
        goal: Goal,
        agent_id: str,
        role: str,
        product_rollup: dict[str, Any] | None,
        cto_rollup: dict[str, Any] | None,
        subagent_reports: list[dict[str, Any]],
        proposed_decisions: list[Decision],
    ) -> ContextPack:
        payload = {
            "schema_name": "context_pack",
            "schema_version": "phase03.v1",
            "contract_version": "1.0",
            "type": "supervisor_review",
            "role": role,
            "goal": {
                "id": goal.id,
                "title": goal.title,
                "description": goal.description,
            },
            "product_rollup": product_rollup,
            "cto_rollup": cto_rollup,
            "subagent_reports": subagent_reports,
            "decisions_proposed": [
                {
                    "id": decision.id,
                    "title": decision.title,
                    "decision_type": decision.decision_type.value,
                    "payload": decision.payload,
                }
                for decision in proposed_decisions
            ],
            "risks": self._merge_list_values(product_rollup, cto_rollup, key="risks"),
            "contradiction_candidates": [],
            "open_questions": self._merge_list_values(product_rollup, cto_rollup, key="open_questions"),
            "second_brain_candidates": self._merge_list_values(product_rollup, cto_rollup, key="second_brain_candidates"),
        }
        input_sources = [
            f"goal:{goal.id}",
            *(["rollup:product"] if product_rollup else []),
            *(["rollup:cto"] if cto_rollup else []),
            *[f"decision:{decision.id}" for decision in proposed_decisions],
        ]
        return self._persist_pack(
            run_id=run.id,
            goal_id=goal.id,
            agent_id=agent_id,
            context_type=ContextPackType.SUPERVISOR_REVIEW,
            input_sources=input_sources,
            payload=payload,
        )

    def build_artifact_generation_pack(
        self,
        *,
        run: Run,
        goal: Goal,
        agent_id: str,
        spec: ArtifactTypeSpec,
        source_bundle: ArtifactSourceBundle,
    ) -> ContextPack:
        payload = {
            "schema_name": "context_pack",
            "schema_version": "phase06.v1" if spec.artifact_family != "phase04" else "phase04.v1",
            "contract_version": "1.0",
            "type": "artifact_generation",
            "artifact": {
                "artifact_key": spec.artifact_key,
                "canonical_key": spec.canonical_key,
                "artifact_family": spec.artifact_family,
                "artifact_type": spec.artifact_type,
                "contract_name": spec.contract_name,
                "owner_role": spec.owner_role,
                "rendered_filename": spec.rendered_filename,
            },
            "global_goal": run.global_goal,
            "initial_prompt": run.initial_prompt,
            "goal": {
                "id": goal.id,
                "title": goal.title,
                "description": goal.description,
                "status": goal.status.value,
                "validation_criteria": goal.validation_criteria,
            },
            "product_rollup": source_bundle.product_work_session.rollup_report if source_bundle.product_work_session else None,
            "cto_rollup": source_bundle.cto_work_session.rollup_report if source_bundle.cto_work_session else None,
            "marketing_rollup": (
                source_bundle.marketing_work_session.rollup_report if source_bundle.marketing_work_session else None
            ),
            "decisions": [
                {
                    "id": decision.id,
                    "title": decision.title,
                    "status": decision.status.value,
                    "decision_type": decision.decision_type.value,
                    "payload": decision.payload,
                    "rationale": decision.rationale,
                }
                for decision in source_bundle.decisions
            ],
            "role_snapshots": [
                {
                    "id": snapshot.id,
                    "role": snapshot.role.value,
                    "content": snapshot.content,
                }
                for snapshot in source_bundle.role_snapshots
            ],
            "review_reports": [session.output_payload for session in source_bundle.review_reports if session.output_payload],
            "discussions": [
                {
                    "id": discussion.id,
                    "objective": discussion.objective,
                    "status": discussion.status,
                    "summary": discussion.summary,
                    "decision_output": discussion.decision_output,
                }
                for discussion in source_bundle.discussions
            ],
            "source_gaps": source_bundle.source_gaps,
            "source_coverage": source_bundle.source_coverage,
            "input_sources": source_bundle.source_ref_payloads(),
        }
        input_sources = [f"{ref.source_type}:{ref.source_id}" for ref in source_bundle.source_refs]
        return self._persist_pack(
            run_id=run.id,
            goal_id=goal.id,
            agent_id=agent_id,
            context_type=ContextPackType.ARTIFACT_GENERATION,
            input_sources=input_sources,
            payload=payload,
        )

    def build_artifact_review_pack(
        self,
        *,
        run: Run,
        goal: Goal,
        agent_id: str,
        artifact: Artifact,
        version,
        spec: ArtifactTypeSpec,
    ) -> ContextPack:
        current_artifacts = self.session.scalars(
            select(Artifact).where(Artifact.run_id == run.id).order_by(Artifact.created_at.asc())
        ).all()
        review_reports = self.session.scalars(
            select(AgentSession)
            .where(AgentSession.run_id == run.id, AgentSession.output_contract == "review_report")
            .order_by(AgentSession.created_at.asc())
        ).all()
        payload = {
            "schema_name": "context_pack",
            "schema_version": "phase04.v1",
            "contract_version": "1.0",
            "type": "artifact_review",
            "artifact": {
                "artifact_id": artifact.id,
                "artifact_key": artifact.artifact_key,
                "artifact_type": spec.artifact_type,
                "artifact_status": artifact.status.value,
                "current_version_id": version.id,
                "structured_payload": version.structured_payload,
                "markdown": version.content,
                "source_refs": version.source_refs,
            },
            "other_current_artifacts": [
                {
                    "artifact_id": item.id,
                    "artifact_key": item.artifact_key,
                    "artifact_type": item.artifact_type.value,
                    "status": item.status.value,
                    "current_version_id": item.current_version_id,
                }
                for item in current_artifacts
                if item.id != artifact.id
            ],
            "goal": {
                "id": goal.id,
                "title": goal.title,
                "description": goal.description,
                "validation_criteria": goal.validation_criteria,
            },
            "latest_review_reports": [session.output_payload for session in review_reports if session.output_payload],
        }
        input_sources = [f"artifact:{artifact.id}", f"artifact_version:{version.id}"]
        input_sources.extend(
            f"{ref['source_type']}:{ref['source_id']}"
            for ref in (version.source_refs or [])
            if isinstance(ref, dict) and ref.get("source_type") and ref.get("source_id")
        )
        return self._persist_pack(
            run_id=run.id,
            goal_id=goal.id,
            agent_id=agent_id,
            context_type=ContextPackType.ARTIFACT_REVIEW,
            input_sources=input_sources,
            payload=payload,
        )

    def build_custom_pack(
        self,
        *,
        run: Run,
        goal: Goal,
        agent_id: str,
        context_type: str,
        input_sources: list[str],
        payload: dict[str, Any],
    ) -> ContextPack:
        return self._persist_pack(
            run_id=run.id,
            goal_id=goal.id,
            agent_id=agent_id,
            context_type=ContextPackType(context_type),
            input_sources=input_sources,
            payload=payload,
        )

    def _persist_pack(
        self,
        *,
        run_id: str,
        goal_id: str,
        agent_id: str,
        context_type: ContextPackType,
        input_sources: list[str],
        payload: dict[str, Any],
    ) -> ContextPack:
        latest_digest = self.session.scalar(
            select(StateDigest)
            .where(StateDigest.run_id == run_id, StateDigest.is_current.is_(True))
            .order_by(StateDigest.created_at.desc(), StateDigest.id.desc())
        )
        retrieval = self.retrieval.retrieve(
            run_id=run_id,
            role=str(payload.get("role") or "project_director"),
            task=str(payload.get("initial_prompt") or payload.get("goal", {}).get("title") or context_type.value),
            goal_id=goal_id,
            source_refs=input_sources,
            limit=3,
        )
        payload = with_source_awareness(
            payload,
            second_brain_refs=[
                build_source_aware_ref(
                    source_type="second_brain_note",
                    source_id=str(note.get("note_key") or ""),
                    hash_value=str(note.get("content_hash") or ""),
                    status=str(note.get("status") or ""),
                    priority=3,
                )
                for note in retrieval["second_brain_notes"]
            ],
            compression_refs=(
                [
                    build_source_aware_ref(
                        source_type="state_digest",
                        source_id=latest_digest.id,
                        version=latest_digest.contract_version,
                        hash_value=latest_digest.source_hash,
                        status="current",
                        priority=1,
                    )
                ]
                if latest_digest is not None
                else []
            ),
            stale_context_warnings=retrieval["stale_context_warnings"],
        )
        content = _serialize_payload(payload)
        pack = ContextPack(
            run_id=run_id,
            goal_id=goal_id,
            agent_id=agent_id,
            context_type=context_type,
            input_sources=input_sources,
            content=content,
            token_estimate=max(1, len(content) // 4),
            created_by=f"context_broker.{context_type.value}",
        )
        self.session.add(pack)
        self.session.flush()
        self.event_store.append_event(
            run_id=run_id,
            source_type="context_pack",
            source_id=pack.id,
            event_type=EventType.CONTEXT_PACK_CREATED,
            summary=f"{context_type.value} context pack created.",
            payload={
                "context_pack_id": pack.id,
                "context_type": context_type.value,
                "input_sources": input_sources,
                "token_estimate": pack.token_estimate,
            },
        )
        if payload.get("boot_context"):
            self.event_store.append_event(
                run_id=run_id,
                source_type="second_brain",
                source_id=pack.id,
                event_type=EventType.SECOND_BRAIN_BOOT_CONTEXT_CREATED,
                summary="Second Brain boot context created for a context pack.",
                payload={"context_pack_id": pack.id, "context_type": context_type.value},
            )
        return pack

    def _merge_list_values(self, *reports: dict[str, Any] | None, key: str) -> list[Any]:
        values: list[Any] = []
        for report in reports:
            if not report:
                continue
            current = report.get(key)
            if isinstance(current, list):
                values.extend(current)
        return values
