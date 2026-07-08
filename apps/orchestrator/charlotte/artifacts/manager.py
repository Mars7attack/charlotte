from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.artifacts.contracts import ArtifactTypeSpec
from charlotte.artifacts.generator import ArtifactGenerator
from charlotte.artifacts.idempotency import build_dedupe_key, stable_hash
from charlotte.artifacts.renderers import render_markdown
from charlotte.artifacts.repositories import ArtifactRepository, ArtifactVersionRepository
from charlotte.artifacts.sources import ArtifactSourceResolver
from charlotte.context.broker import ContextBroker
from charlotte.contracts.validation import OutputContractValidator
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    Agent,
    Artifact,
    ArtifactContentFormat,
    ArtifactStatus,
    ArtifactType,
    ArtifactVersion,
    EventType,
    Goal,
    Run,
    ValidationStatus,
    WorkflowAction,
)


def now_utc() -> datetime:
    return datetime.now(UTC)


@dataclass(slots=True)
class ArtifactManagerResult:
    artifact: Artifact
    version: ArtifactVersion | None
    context_pack_id: str
    dedupe_key: str
    source_hash: str
    skipped: bool
    created_artifact: bool


class ArtifactManager:
    def __init__(
        self,
        *,
        session: Session,
        event_store: EventStore,
        context_broker: ContextBroker,
        validator: OutputContractValidator | None = None,
        artifact_repository: ArtifactRepository | None = None,
        artifact_version_repository: ArtifactVersionRepository | None = None,
        source_resolver: ArtifactSourceResolver | None = None,
        generator: ArtifactGenerator | None = None,
    ) -> None:
        self.session = session
        self.event_store = event_store
        self.context_broker = context_broker
        self.validator = validator or OutputContractValidator()
        self.artifact_repository = artifact_repository or ArtifactRepository(session)
        self.artifact_version_repository = artifact_version_repository or ArtifactVersionRepository(session)
        self.source_resolver = source_resolver or ArtifactSourceResolver(session)
        self.generator = generator or ArtifactGenerator()

    def generate_for_goal(
        self,
        *,
        run: Run,
        goal: Goal,
        workflow_action: WorkflowAction,
        spec: ArtifactTypeSpec,
        force_retry_failed: bool = False,
    ) -> ArtifactManagerResult:
        owner_agent = self._require_agent(spec.owner_role)
        artifact, created_artifact = self.ensure_artifact(
            run_id=run.id,
            goal_id=goal.id,
            workflow_action_id=workflow_action.id,
            spec=spec,
            owner_agent_id=owner_agent.id,
        )
        bundle = self.source_resolver.resolve(run=run, goal=goal, spec=spec)
        context_pack = self.context_broker.build_artifact_generation_context_pack(
            run=run,
            goal=goal,
            agent_id=owner_agent.id,
            spec=spec,
            source_bundle=bundle,
        )
        dedupe_key = build_dedupe_key(
            run_id=run.id,
            artifact_type=spec.artifact_type,
            goal_id=goal.id,
            workflow_action_id=workflow_action.id,
            contract_version="1.0",
            source_hash=bundle.source_hash,
        )
        if force_retry_failed and artifact.status == ArtifactStatus.FAILED:
            dedupe_key = f"{dedupe_key}:retry"

        causal_payload = self._causal_payload(
            run_id=run.id,
            goal_id=goal.id,
            workflow_action_id=workflow_action.id,
            context_pack_id=context_pack.id,
            artifact_id=artifact.id,
            source_refs=bundle.source_ref_payloads(),
            source_decision_ids=[decision.id for decision in bundle.decisions],
        )
        self.event_store.append_event(
            run_id=run.id,
            source_type="artifact",
            source_id=artifact.id,
            event_type=EventType.ARTIFACT_GENERATION_REQUESTED,
            summary=f"Artifact generation requested for {spec.artifact_key}.",
            payload={**causal_payload, "artifact_key": spec.artifact_key, "artifact_type": spec.artifact_type},
        )

        existing_version = self.artifact_version_repository.find_by_dedupe_key(artifact.id, dedupe_key)
        if existing_version is None:
            existing_version = self.artifact_version_repository.find_by_source_signature(
                artifact.id,
                source_hash=bundle.source_hash,
                contract_version="1.0",
            )
        if existing_version is not None:
            artifact.current_version_id = existing_version.id
            artifact.status = self._artifact_status_from_payload(
                existing_version.structured_payload or {},
                fallback=artifact.status,
            )
            self.event_store.append_event(
                run_id=run.id,
                source_type="artifact",
                source_id=artifact.id,
                event_type=EventType.ARTIFACT_GENERATION_SKIPPED,
                summary=f"Artifact generation skipped for {spec.artifact_key}; identical sources already exist.",
                payload={
                    **causal_payload,
                    "artifact_version_id": existing_version.id,
                    "dedupe_key": dedupe_key,
                    "source_hash": bundle.source_hash,
                },
            )
            artifact.metadata_payload = {
                **(artifact.metadata_payload or {}),
                "last_context_pack_id": context_pack.id,
                "last_source_hash": bundle.source_hash,
                "last_dedupe_key": dedupe_key,
                "last_skip_at": now_utc().isoformat(),
            }
            return ArtifactManagerResult(
                artifact=artifact,
                version=existing_version,
                context_pack_id=context_pack.id,
                dedupe_key=dedupe_key,
                source_hash=bundle.source_hash,
                skipped=True,
                created_artifact=created_artifact,
            )

        self.event_store.append_event(
            run_id=run.id,
            source_type="artifact",
            source_id=artifact.id,
            event_type=EventType.ARTIFACT_GENERATION_STARTED,
            summary=f"Artifact generation started for {spec.artifact_key}.",
            payload={**causal_payload, "dedupe_key": dedupe_key, "source_hash": bundle.source_hash},
        )

        try:
            structured_payload = self.generator.generate(bundle)
            if self._supports_phase06_payload(spec.contract_name):
                structured_payload["generated_from_workflow_action_id"] = workflow_action.id
                structured_payload["generated_from_context_pack_id"] = context_pack.id
            validation = self.validator.validate(
                contract_name=spec.contract_name,
                raw_output=json.dumps(structured_payload, ensure_ascii=True),
            )
            if not validation.valid or validation.payload is None:
                artifact.status = ArtifactStatus.FAILED
                artifact.metadata_payload = {
                    **(artifact.metadata_payload or {}),
                    "last_context_pack_id": context_pack.id,
                    "last_validation_errors": validation.errors,
                    "last_source_hash": bundle.source_hash,
                }
                self.event_store.append_event(
                    run_id=run.id,
                    source_type="artifact",
                    source_id=artifact.id,
                    event_type=EventType.ARTIFACT_VALIDATION_FAILED,
                    summary=f"Artifact validation failed for {spec.artifact_key}.",
                    payload={**causal_payload, "validation_errors": validation.errors},
                )
                raise RuntimeError(f"Artifact payload validation failed for {spec.artifact_key}.")

            markdown = render_markdown(validation.payload)
            version = self.create_version(
                artifact=artifact,
                workflow_action=workflow_action,
                context_pack_id=context_pack.id,
                structured_payload=validation.payload,
                markdown=markdown,
                source_refs=bundle.source_ref_payloads(),
                source_hash=bundle.source_hash,
                dedupe_key=dedupe_key,
                created_by_agent_id=owner_agent.id,
                readiness_payload=self._readiness_payload(validation.payload) if self._supports_phase06_payload(spec.contract_name) else None,
                gap_payload=self._gap_payload(validation.payload) if self._supports_phase06_payload(spec.contract_name) else None,
            )
            artifact.current_version_id = version.id
            artifact.status = self._artifact_status_from_payload(validation.payload)
            artifact.canonical_key = spec.canonical_key
            artifact.artifact_family = spec.artifact_family
            artifact.metadata_payload = {
                **(artifact.metadata_payload or {}),
                "contract_name": spec.contract_name,
                "contract_version": "1.0",
                "canonical_key": spec.canonical_key,
                "artifact_family": spec.artifact_family,
                "last_context_pack_id": context_pack.id,
                "last_source_hash": bundle.source_hash,
                "last_dedupe_key": dedupe_key,
                "last_generated_at": now_utc().isoformat(),
                "source_report_refs": bundle.source_ref_payloads(),
                "source_decision_ids": [decision.id for decision in bundle.decisions],
                "source_gaps": bundle.source_gaps,
                "source_coverage": bundle.source_coverage,
                "readiness_status": validation.payload.get("readiness_status"),
                "readiness_blockers": validation.payload.get("readiness_blockers", []),
                "known_gaps": validation.payload.get("known_gaps", []),
            }
            self._update_decision_impacts(
                artifact_key=spec.artifact_key,
                goal_id=goal.id,
                decisions=bundle.decisions,
            )
            if created_artifact:
                self.event_store.append_event(
                    run_id=run.id,
                    source_type="artifact",
                    source_id=artifact.id,
                    event_type=EventType.ARTIFACT_CREATED,
                    summary=f"Artifact {spec.artifact_key} created.",
                    payload={**causal_payload, "artifact_key": spec.artifact_key, "artifact_type": spec.artifact_type},
                )
            self.event_store.append_event(
                run_id=run.id,
                source_type="artifact_version",
                source_id=version.id,
                event_type=EventType.ARTIFACT_VERSION_CREATED,
                summary=f"Artifact version {version.version_number} created for {spec.artifact_key}.",
                payload={
                    **causal_payload,
                    "artifact_version_id": version.id,
                    "version_number": version.version_number,
                    "dedupe_key": dedupe_key,
                    "source_hash": bundle.source_hash,
                },
            )
            self.event_store.append_event(
                run_id=run.id,
                source_type="artifact_version",
                source_id=version.id,
                event_type=EventType.ARTIFACT_VALIDATED,
                summary=f"Artifact payload validated for {spec.artifact_key}.",
                payload={**causal_payload, "artifact_version_id": version.id, "validation_status": "valid"},
            )
        except Exception as exc:
            artifact.status = ArtifactStatus.FAILED
            artifact.metadata_payload = {
                **(artifact.metadata_payload or {}),
                "last_context_pack_id": context_pack.id,
                "last_source_hash": bundle.source_hash,
                "last_error": str(exc),
                "failed_at": now_utc().isoformat(),
            }
            self.event_store.append_event(
                run_id=run.id,
                source_type="artifact",
                source_id=artifact.id,
                event_type=EventType.ARTIFACT_GENERATION_FAILED,
                summary=f"Artifact generation failed for {spec.artifact_key}.",
                payload={**causal_payload, "error": str(exc)},
            )
            raise

        return ArtifactManagerResult(
            artifact=artifact,
            version=version,
            context_pack_id=context_pack.id,
            dedupe_key=dedupe_key,
            source_hash=bundle.source_hash,
            skipped=False,
            created_artifact=created_artifact,
        )

    def ensure_artifact(
        self,
        *,
        run_id: str,
        goal_id: str | None,
        workflow_action_id: str | None,
        spec: ArtifactTypeSpec,
        owner_agent_id: str | None,
    ) -> tuple[Artifact, bool]:
        existing = self.artifact_repository.find_by_run_and_key(run_id, spec.artifact_key)
        if existing is not None:
            existing.goal_id = goal_id
            existing.workflow_action_id = workflow_action_id
            if owner_agent_id:
                existing.owner_agent_id = owner_agent_id
            return existing, False

        artifact = Artifact(
            run_id=run_id,
            goal_id=goal_id,
            workflow_action_id=workflow_action_id,
            name=spec.display_name,
            artifact_key=spec.artifact_key,
            canonical_key=spec.canonical_key,
            artifact_family=spec.artifact_family,
            artifact_type=ArtifactType(spec.artifact_type),
            status=ArtifactStatus.DRAFT,
            owner_agent_id=owner_agent_id,
            current_version_id=None,
            metadata_payload={
                "artifact_type": spec.artifact_type,
                "artifact_key": spec.artifact_key,
                "canonical_key": spec.canonical_key,
                "artifact_family": spec.artifact_family,
                "rendered_filename": spec.rendered_filename,
            },
        )
        self.session.add(artifact)
        self.session.flush()
        return artifact, True

    def create_version(
        self,
        *,
        artifact: Artifact,
        workflow_action: WorkflowAction,
        context_pack_id: str | None,
        structured_payload: dict[str, Any],
        markdown: str,
        source_refs: list[dict[str, Any]],
        source_hash: str,
        dedupe_key: str,
        created_by_agent_id: str | None,
        readiness_payload: dict[str, Any] | None = None,
        gap_payload: dict[str, Any] | None = None,
        source_work_session_id: str | None = None,
        source_agent_session_id: str | None = None,
        source_model_call_id: str | None = None,
        revised_from_version_id: str | None = None,
        revision_request: dict[str, Any] | None = None,
        revision_reason: str | None = None,
    ) -> ArtifactVersion:
        version = ArtifactVersion(
            artifact_id=artifact.id,
            version_number=self.artifact_version_repository.next_version_number(artifact.id),
            title=str(structured_payload.get("title") or artifact.name),
            content=markdown,
            content_format=ArtifactContentFormat.MARKDOWN,
            content_hash=stable_hash(markdown),
            dedupe_key=dedupe_key,
            source_hash=source_hash,
            contract_version=str(structured_payload.get("contract_version") or "1.0"),
            summary=str(structured_payload.get("summary") or artifact.name),
            source_refs=source_refs,
            structured_payload=structured_payload,
            validation_payload=structured_payload,
            validation_status=ValidationStatus.VALID,
            validation_errors=[],
            readiness_payload=readiness_payload,
            gap_payload=gap_payload,
            created_by_agent_id=created_by_agent_id,
            source_workflow_action_id=workflow_action.id,
            source_work_session_id=source_work_session_id,
            source_agent_session_id=source_agent_session_id,
            source_context_pack_id=context_pack_id,
            source_model_call_id=source_model_call_id,
            revised_from_version_id=revised_from_version_id,
            revision_request=revision_request,
            revision_reason=revision_reason,
        )
        self.session.add(version)
        self.session.flush()
        return version

    def get_current_version(self, artifact_id: str) -> ArtifactVersion | None:
        artifact = self.artifact_repository.get_required(artifact_id)
        if artifact.current_version_id is None:
            return None
        return self.artifact_version_repository.get(artifact.current_version_id)

    def list_versions(self, artifact_id: str) -> list[ArtifactVersion]:
        return self.artifact_version_repository.list_for_artifact(artifact_id)

    def _require_agent(self, role: str) -> Agent:
        agent = self.session.scalar(select(Agent).where(Agent.slug == role))
        if agent is None:
            raise RuntimeError(f"Agent {role} is not synchronized in the database.")
        return agent

    def _update_decision_impacts(self, *, artifact_key: str, goal_id: str | None, decisions) -> None:
        for decision in decisions:
            payload = dict(decision.payload or {})
            impacted_artifacts = list(payload.get("impacted_artifacts") or [])
            if artifact_key not in impacted_artifacts:
                impacted_artifacts.append(artifact_key)
            payload["impacted_artifacts"] = impacted_artifacts
            impacted_goals = list(payload.get("impacted_goals") or [])
            if goal_id and goal_id not in impacted_goals:
                impacted_goals.append(goal_id)
            payload["impacted_goals"] = impacted_goals
            decision.payload = payload
            decision.impacted_artifacts = impacted_artifacts
            decision.impacted_goals = impacted_goals

    def _artifact_status_from_payload(
        self,
        payload: dict[str, Any],
        fallback: ArtifactStatus = ArtifactStatus.NEEDS_REVIEW,
    ) -> ArtifactStatus:
        readiness_status = str(payload.get("readiness_status") or "").strip()
        if readiness_status == "ready_for_finalization":
            return ArtifactStatus.READY_FOR_FINALIZATION
        if readiness_status == "blocked":
            return ArtifactStatus.BLOCKED
        if readiness_status == "reviewed":
            return ArtifactStatus.REVIEWED
        if readiness_status == "needs_revision":
            return ArtifactStatus.NEEDS_REVISION
        if readiness_status == "failed":
            return ArtifactStatus.FAILED
        return fallback

    def _readiness_payload(self, payload: dict[str, Any]) -> dict[str, Any] | None:
        readiness_status = payload.get("readiness_status")
        if readiness_status is None:
            return None
        return {
            "artifact_key": payload.get("artifact_key"),
            "artifact_family": payload.get("artifact_family"),
            "readiness_status": readiness_status,
            "readiness_blockers": payload.get("readiness_blockers", []),
            "known_gaps": payload.get("known_gaps", []),
        }

    def _gap_payload(self, payload: dict[str, Any]) -> dict[str, Any] | None:
        known_gaps = list(payload.get("known_gaps") or [])
        if not known_gaps:
            return None
        return {
            "artifact_key": payload.get("artifact_key"),
            "known_gaps": known_gaps,
            "assumptions": payload.get("assumptions", []),
            "open_questions": payload.get("open_questions", []),
        }

    def _supports_phase06_payload(self, contract_name: str) -> bool:
        return contract_name in {
            "prd_artifact",
            "tech_spec_artifact",
            "marketing_plan_artifact",
            "backlog_artifact",
            "risk_review_artifact",
            "final_report_readiness",
            "final_report_artifact",
        }

    def _causal_payload(
        self,
        *,
        run_id: str,
        goal_id: str | None,
        workflow_action_id: str | None,
        context_pack_id: str | None,
        artifact_id: str,
        source_refs: list[dict[str, Any]],
        source_decision_ids: list[str],
    ) -> dict[str, Any]:
        return {
            "run_id": run_id,
            "goal_id": goal_id,
            "trigger_id": None,
            "workflow_action_id": workflow_action_id,
            "work_session_id": None,
            "agent_session_id": None,
            "context_pack_id": context_pack_id,
            "model_call_id": None,
            "artifact_id": artifact_id,
            "source_report_refs": source_refs,
            "source_decision_ids": source_decision_ids,
        }
