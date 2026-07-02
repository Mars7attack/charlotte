from __future__ import annotations

from sqlalchemy.orm import Session

from charlotte.artifacts.contracts import ArtifactTypeSpec
from charlotte.artifacts.sources import ArtifactSourceBundle
from charlotte.context.domain_packs import DomainContextBuilder
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import Artifact, ContextPack, Goal, Run, WorkSession
from charlotte.second_brain.store import SecondBrainStore


class ContextBroker:
    def __init__(self, session: Session, event_store: EventStore, second_brain: SecondBrainStore) -> None:
        self.session = session
        self.event_store = event_store
        self.second_brain = second_brain
        self.builder = DomainContextBuilder(session, event_store, second_brain)

    def build_task_context_pack(
        self,
        *,
        run: Run,
        goal: Goal,
        agent_id: str,
        role: str = "project_director",
        output_contract: str = "task",
    ) -> ContextPack:
        return self.builder.build_task_pack(
            run=run,
            goal=goal,
            agent_id=agent_id,
            role=role,
            output_contract=output_contract,
        )

    def build_continuation_context_pack(
        self,
        *,
        run: Run,
        goal: Goal,
        agent_id: str,
        role: str,
        output_contract: str,
        previous_work_session: WorkSession,
    ) -> ContextPack:
        return self.builder.build_continuation_pack(
            run=run,
            goal=goal,
            agent_id=agent_id,
            role=role,
            output_contract=output_contract,
            previous_work_session=previous_work_session,
        )

    def build_supervisor_review_context_pack(
        self,
        *,
        run: Run,
        goal: Goal,
        agent_id: str,
        role: str,
        product_rollup: dict[str, object] | None,
        cto_rollup: dict[str, object] | None,
        subagent_reports: list[dict[str, object]],
        proposed_decisions,
    ) -> ContextPack:
        return self.builder.build_supervisor_review_pack(
            run=run,
            goal=goal,
            agent_id=agent_id,
            role=role,
            product_rollup=product_rollup,
            cto_rollup=cto_rollup,
            subagent_reports=subagent_reports,
            proposed_decisions=proposed_decisions,
        )

    def build_artifact_generation_context_pack(
        self,
        *,
        run: Run,
        goal: Goal,
        agent_id: str,
        spec: ArtifactTypeSpec,
        source_bundle: ArtifactSourceBundle,
    ) -> ContextPack:
        return self.builder.build_artifact_generation_pack(
            run=run,
            goal=goal,
            agent_id=agent_id,
            spec=spec,
            source_bundle=source_bundle,
        )

    def build_artifact_review_context_pack(
        self,
        *,
        run: Run,
        goal: Goal,
        agent_id: str,
        artifact: Artifact,
        version,
        spec: ArtifactTypeSpec,
    ) -> ContextPack:
        return self.builder.build_artifact_review_pack(
            run=run,
            goal=goal,
            agent_id=agent_id,
            artifact=artifact,
            version=version,
            spec=spec,
        )

    def build_custom_context_pack(
        self,
        *,
        run: Run,
        goal: Goal,
        agent_id: str,
        context_type: str,
        input_sources: list[str],
        payload: dict[str, object],
    ) -> ContextPack:
        return self.builder.build_custom_pack(
            run=run,
            goal=goal,
            agent_id=agent_id,
            context_type=context_type,
            input_sources=input_sources,
            payload=payload,
        )
