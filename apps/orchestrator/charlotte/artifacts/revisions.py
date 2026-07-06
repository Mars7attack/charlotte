from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.artifacts.contracts import ArtifactSourceRef, artifact_spec_by_key
from charlotte.artifacts.generator import ArtifactGenerator
from charlotte.artifacts.idempotency import build_source_hash, stable_hash
from charlotte.artifacts.manager import ArtifactManager
from charlotte.artifacts.renderers import render_markdown
from charlotte.artifacts.repositories import ArtifactRepository, ArtifactVersionRepository
from charlotte.artifacts.sources import ArtifactSourceResolver
from charlotte.context.broker import ContextBroker
from charlotte.contracts.validation import OutputContractValidator
from charlotte.goals.engine import GoalEngine
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import Agent, ArtifactStatus, EventType, Goal, GoalStatus, Run, Trigger, TriggerStatus, TriggerType, WorkflowAction


@dataclass(slots=True)
class ArtifactRevisionResult:
    artifact_id: str
    artifact_version_id: str | None
    context_pack_id: str
    dedupe_key: str
    source_hash: str
    skipped: bool


class ArtifactRevisionService:
    def __init__(
        self,
        *,
        session: Session,
        event_store: EventStore,
        context_broker: ContextBroker,
        goal_engine: GoalEngine,
        validator: OutputContractValidator | None = None,
        artifact_repository: ArtifactRepository | None = None,
        artifact_version_repository: ArtifactVersionRepository | None = None,
        source_resolver: ArtifactSourceResolver | None = None,
        generator: ArtifactGenerator | None = None,
        artifact_manager: ArtifactManager | None = None,
    ) -> None:
        self.session = session
        self.event_store = event_store
        self.context_broker = context_broker
        self.goal_engine = goal_engine
        self.validator = validator or OutputContractValidator()
        self.artifact_repository = artifact_repository or ArtifactRepository(session)
        self.artifact_version_repository = artifact_version_repository or ArtifactVersionRepository(session)
        self.source_resolver = source_resolver or ArtifactSourceResolver(session)
        self.generator = generator or ArtifactGenerator()
        self.artifact_manager = artifact_manager or ArtifactManager(
            session=session,
            event_store=event_store,
            context_broker=context_broker,
        )

    def revise_artifact(
        self,
        *,
        run: Run,
        goal: Goal,
        workflow_action: WorkflowAction,
        revision_payload: dict[str, Any],
    ) -> ArtifactRevisionResult:
        artifact_key = self._resolve_artifact_key(goal=goal, revision_payload=revision_payload)
        if not artifact_key:
            raise RuntimeError("Artifact revision requires a target_artifact_key.")
        spec = artifact_spec_by_key(artifact_key)
        artifact = self.artifact_repository.find_by_run_and_key(run.id, artifact_key)
        if artifact is None:
            raise RuntimeError(f"Artifact {artifact_key} does not exist for run {run.id}.")
        current_version = self.artifact_manager.get_current_version(artifact.id)
        if current_version is None:
            raise RuntimeError(f"Artifact {artifact_key} has no current version to revise.")

        bundle = self.source_resolver.resolve(run=run, goal=goal, spec=spec)
        revision_requests = list(revision_payload.get("artifact_revision_requests") or [])
        revision_refs: list[ArtifactSourceRef] = [
            ArtifactSourceRef(
                source_type="artifact",
                source_id=current_version.id,
                output_contract="artifact_version",
                validation_status=current_version.validation_status.value if current_version.validation_status else None,
                content_hash=current_version.content_hash,
                label=current_version.title,
                summary=current_version.summary[:400],
            )
        ]
        for request in revision_requests:
            if not isinstance(request, dict):
                continue
            for source_ref in request.get("source_refs", []):
                if isinstance(source_ref, dict):
                    revision_refs.append(ArtifactSourceRef.model_validate(source_ref))
        bundle.source_refs = [*bundle.source_refs, *revision_refs]
        bundle.source_hash = build_source_hash([ref.model_dump(mode="json") for ref in bundle.source_refs])

        revision_request_hash = stable_hash(revision_requests)
        dedupe_key = stable_hash(
            {
                "artifact_id": artifact.id,
                "artifact_version_id": current_version.id,
                "source_hash": bundle.source_hash,
                "revision_request_hash": revision_request_hash,
                "contract_version": "1.0",
            }
        )
        existing_version = self.artifact_version_repository.find_by_dedupe_key(artifact.id, dedupe_key)
        if existing_version is not None:
            self.event_store.append_event(
                run_id=run.id,
                source_type="artifact",
                source_id=artifact.id,
                event_type=EventType.ARTIFACT_REVISION_SKIPPED,
                summary=f"Artifact revision skipped for {artifact_key}; identical revision already exists.",
                payload={
                    "goal_id": goal.id,
                    "workflow_action_id": workflow_action.id,
                    "artifact_id": artifact.id,
                    "artifact_version_id": existing_version.id,
                    "source_hash": bundle.source_hash,
                    "dedupe_key": dedupe_key,
                },
            )
            return ArtifactRevisionResult(
                artifact_id=artifact.id,
                artifact_version_id=existing_version.id,
                context_pack_id="",
                dedupe_key=dedupe_key,
                source_hash=bundle.source_hash,
                skipped=True,
            )

        context_pack = self.context_broker.build_custom_context_pack(
            run=run,
            goal=goal,
            agent_id=self._context_agent_id(goal=goal, artifact_owner_agent_id=artifact.owner_agent_id),
            context_type="artifact_revision",
            input_sources=[f"{ref.source_type}:{ref.source_id}" for ref in bundle.source_refs],
            payload={
                "schema_name": "context_pack",
                "schema_version": "phase05.v1",
                "contract_version": "1.0",
                "type": "artifact_revision",
                "artifact_key": artifact_key,
                "previous_version_id": current_version.id,
                "revision_requests": revision_requests,
                "source_refs": [ref.model_dump(mode="json") for ref in bundle.source_refs],
            },
        )
        self.event_store.append_event(
            run_id=run.id,
            source_type="artifact",
            source_id=artifact.id,
            event_type=EventType.ARTIFACT_REVISION_REQUESTED,
            summary=f"Artifact revision requested for {artifact_key}.",
            payload={
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "artifact_id": artifact.id,
                "artifact_version_id": current_version.id,
                "context_pack_id": context_pack.id,
                "source_hash": bundle.source_hash,
                "dedupe_key": dedupe_key,
            },
        )
        self.event_store.append_event(
            run_id=run.id,
            source_type="artifact",
            source_id=artifact.id,
            event_type=EventType.ARTIFACT_REVISION_STARTED,
            summary=f"Artifact revision started for {artifact_key}.",
            payload={
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "artifact_id": artifact.id,
                "artifact_version_id": current_version.id,
                "context_pack_id": context_pack.id,
            },
        )

        structured_payload = self.generator.generate(bundle)
        validation = self.validator.validate(
            contract_name=spec.contract_name,
            raw_output=__import__("json").dumps(structured_payload, ensure_ascii=True),
        )
        if not validation.valid or validation.payload is None:
            raise RuntimeError(f"Artifact revision payload validation failed for {artifact_key}.")
        markdown = render_markdown(validation.payload)
        if stable_hash(markdown) == current_version.content_hash:
            self.event_store.append_event(
                run_id=run.id,
                source_type="artifact",
                source_id=artifact.id,
                event_type=EventType.ARTIFACT_REVISION_SKIPPED,
                summary=f"Artifact revision skipped for {artifact_key}; generated content did not change.",
                payload={
                    "goal_id": goal.id,
                    "workflow_action_id": workflow_action.id,
                    "artifact_id": artifact.id,
                    "artifact_version_id": current_version.id,
                    "context_pack_id": context_pack.id,
                },
            )
            return ArtifactRevisionResult(
                artifact_id=artifact.id,
                artifact_version_id=current_version.id,
                context_pack_id=context_pack.id,
                dedupe_key=dedupe_key,
                source_hash=bundle.source_hash,
                skipped=True,
            )

        version = self.artifact_manager.create_version(
            artifact=artifact,
            workflow_action=workflow_action,
            context_pack_id=context_pack.id,
            structured_payload=validation.payload,
            markdown=markdown,
            source_refs=[ref.model_dump(mode="json") for ref in bundle.source_refs],
            source_hash=bundle.source_hash,
            dedupe_key=dedupe_key,
            created_by_agent_id=artifact.owner_agent_id,
            source_work_session_id=None,
            source_agent_session_id=None,
            source_model_call_id=None,
            revised_from_version_id=current_version.id,
            revision_request={"artifact_revision_requests": revision_requests},
            revision_reason=str(revision_payload.get("reason") or "Artifact revision requested.")[:1200],
        )
        artifact.current_version_id = version.id
        artifact.status = ArtifactStatus.NEEDS_REVIEW
        artifact.metadata_payload = {
            **(artifact.metadata_payload or {}),
            "last_revision_context_pack_id": context_pack.id,
            "last_revision_request": revision_requests,
            "last_revision_source_hash": bundle.source_hash,
            "last_revision_dedupe_key": dedupe_key,
        }
        if goal.status == GoalStatus.VALIDATED:
            self.goal_engine.transition_goal(
                goal_id=goal.id,
                new_status=GoalStatus.IN_PROGRESS,
                reason="artifact revision reopened the goal",
                changed_by="artifacts.revisions",
            )
        if goal.status != GoalStatus.NEEDS_REVIEW:
            self.goal_engine.transition_goal(
                goal_id=goal.id,
                new_status=GoalStatus.NEEDS_REVIEW,
                reason="artifact revision produced a new version",
                changed_by="artifacts.revisions",
            )
        self._create_review_followup_trigger(
            run=run,
            goal=goal,
            workflow_action=workflow_action,
            artifact_id=artifact.id,
            artifact_version_id=version.id,
        )
        self.event_store.append_event(
            run_id=run.id,
            source_type="artifact_version",
            source_id=version.id,
            event_type=EventType.ARTIFACT_REVISION_COMPLETED,
            summary=f"Artifact revision completed for {artifact_key}.",
            payload={
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "artifact_id": artifact.id,
                "artifact_version_id": version.id,
                "previous_artifact_version_id": current_version.id,
                "context_pack_id": context_pack.id,
                "source_hash": bundle.source_hash,
                "dedupe_key": dedupe_key,
            },
        )
        return ArtifactRevisionResult(
            artifact_id=artifact.id,
            artifact_version_id=version.id,
            context_pack_id=context_pack.id,
            dedupe_key=dedupe_key,
            source_hash=bundle.source_hash,
            skipped=False,
        )

    def _resolve_artifact_key(self, *, goal: Goal, revision_payload: dict[str, Any]) -> str:
        artifact_key = str(revision_payload.get("target_artifact_key") or revision_payload.get("artifact_key") or "").strip()
        if artifact_key:
            return artifact_key

        revision_requests = revision_payload.get("artifact_revision_requests")
        if isinstance(revision_requests, list):
            for request in revision_requests:
                if not isinstance(request, dict):
                    continue
                artifact_key = str(request.get("target_artifact_key") or "").strip()
                if artifact_key:
                    return artifact_key

        for key in ("phase06_artifact", "phase04_artifact"):
            payload = goal.validation_criteria.get(key)
            if isinstance(payload, dict):
                artifact_key = str(payload.get("artifact_key") or "").strip()
                if artifact_key:
                    return artifact_key
        return ""

    def _create_review_followup_trigger(
        self,
        *,
        run: Run,
        goal: Goal,
        workflow_action: WorkflowAction,
        artifact_id: str,
        artifact_version_id: str,
    ) -> None:
        dedupe_key = stable_hash(
            {
                "goal_id": goal.id,
                "artifact_id": artifact_id,
                "artifact_version_id": artifact_version_id,
                "trigger_type": TriggerType.GOAL_READY_FOR_REVIEW.value,
            }
        )
        existing = self.session.scalar(
            select(Trigger).where(
                Trigger.run_id == run.id,
                Trigger.trigger_type == TriggerType.GOAL_READY_FOR_REVIEW,
                Trigger.source_type == "artifact_version",
                Trigger.source_id == artifact_version_id,
                Trigger.dedupe_key == dedupe_key,
            )
        )
        if existing is not None:
            return
        trigger = Trigger(
            run_id=run.id,
            source_event_id=None,
            trigger_type=TriggerType.GOAL_READY_FOR_REVIEW,
            source_type="artifact_version",
            source_id=artifact_version_id,
            dedupe_key=dedupe_key,
            status=TriggerStatus.OPEN,
            reason=f"Artifact revision produced a new version for {goal.title}; follow-up review required.",
            payload={
                "goal_id": goal.id,
                "goal_title": goal.title,
                "goal_status": GoalStatus.NEEDS_REVIEW.value,
                "workflow_action_id": workflow_action.id,
                "artifact_id": artifact_id,
                "artifact_version_id": artifact_version_id,
            },
        )
        self.session.add(trigger)
        self.session.flush()
        self.event_store.append_event(
            run_id=run.id,
            source_type="trigger",
            source_id=trigger.id,
            event_type=EventType.TRIGGER_CREATED,
            summary=trigger.reason,
            payload={
                "trigger_id": trigger.id,
                "trigger_type": trigger.trigger_type.value,
                "source_type": trigger.source_type,
                "source_id": trigger.source_id,
                "dedupe_key": trigger.dedupe_key,
            },
        )

    def _context_agent_id(self, *, goal: Goal, artifact_owner_agent_id: str | None) -> str:
        if artifact_owner_agent_id:
            return artifact_owner_agent_id
        if goal.owner_agent_id:
            return goal.owner_agent_id
        project_director = self.session.scalar(select(Agent).where(Agent.slug == "project_director"))
        if project_director is None:
            raise RuntimeError("Project Director agent must exist before artifact revision execution.")
        return project_director.id
