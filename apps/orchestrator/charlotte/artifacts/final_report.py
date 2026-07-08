from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.artifacts.contracts import artifact_spec_by_key
from charlotte.artifacts.final_report_sources import FinalReportSourceBundle, FinalReportSourceResolver
from charlotte.artifacts.idempotency import build_dedupe_key, stable_hash
from charlotte.artifacts.manager import ArtifactManager
from charlotte.artifacts.renderers import render_markdown
from charlotte.contracts.validation import OutputContractValidator
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import Agent, ArtifactStatus, EventType, Goal, Run, WorkflowAction
from charlotte.validation.contracts import ValidationReadiness
from charlotte.validation.recommendations import final_report_review_payload, project_director_validation_payload


def now_utc() -> datetime:
    return datetime.now(UTC)


@dataclass(slots=True)
class FinalReportGenerationResult:
    artifact_id: str
    artifact_version_id: str
    source_hash: str
    dedupe_key: str
    skipped: bool
    markdown: str
    payload: dict[str, Any]


class FinalReportService:
    def __init__(
        self,
        *,
        session: Session,
        event_store: EventStore,
        artifact_manager: ArtifactManager,
        validator: OutputContractValidator | None = None,
        source_resolver: FinalReportSourceResolver | None = None,
    ) -> None:
        self.session = session
        self.event_store = event_store
        self.artifact_manager = artifact_manager
        self.validator = validator or OutputContractValidator()
        self.source_resolver = source_resolver or FinalReportSourceResolver(session)

    def generate(
        self,
        *,
        run: Run,
        workflow_action: WorkflowAction,
        readiness: ValidationReadiness,
    ) -> FinalReportGenerationResult:
        if not readiness.can_finalize:
            raise RuntimeError(f"Run {run.id} cannot be finalized while readiness is {readiness.readiness_status}.")

        spec = artifact_spec_by_key("07_final_report")
        owner = self._require_agent("project_director")
        goal = self._global_goal(run.id)
        bundle = self.source_resolver.resolve(run.id)
        context_pack = self.artifact_manager.context_broker.build_custom_context_pack(
            run=run,
            goal=goal,
            agent_id=owner.id,
            context_type="artifact_generation",
            input_sources=[
                f"{ref['source_type']}:{ref['source_id']}"
                for ref in bundle.source_refs
                if ref.get("source_type") and ref.get("source_id")
            ],
            payload={
                "schema_name": "final_report_context",
                "schema_version": "phase10.v1",
                "role": "project_director",
                "run_id": run.id,
                "readiness": readiness.model_dump(mode="json"),
                "source_hash": bundle.source_hash,
            },
        )
        artifact, created_artifact = self.artifact_manager.ensure_artifact(
            run_id=run.id,
            goal_id=goal.id,
            workflow_action_id=workflow_action.id,
            spec=spec,
            owner_agent_id=owner.id,
        )
        source_hash = stable_hash(
            {
                "source_hash": bundle.source_hash,
                "readiness_source_hash": readiness.source_hash,
                "contract_version": "phase10.v1",
            }
        )
        dedupe_key = build_dedupe_key(
            run_id=run.id,
            artifact_type=spec.artifact_type,
            goal_id=goal.id,
            workflow_action_id=workflow_action.id,
            contract_version="phase10.v1",
            source_hash=source_hash,
        )
        causal_payload = {
            "run_id": run.id,
            "goal_id": goal.id,
            "workflow_action_id": workflow_action.id,
            "context_pack_id": context_pack.id,
            "artifact_id": artifact.id,
            "artifact_key": spec.artifact_key,
            "source_hash": source_hash,
            "readiness_source_hash": readiness.source_hash,
        }
        self.event_store.append_event(
            run_id=run.id,
            source_type="artifact",
            source_id=artifact.id,
            event_type=EventType.ARTIFACT_GENERATION_REQUESTED,
            summary="Final report generation requested.",
            payload=causal_payload,
        )
        existing = self.artifact_manager.artifact_version_repository.find_by_source_signature(
            artifact.id,
            source_hash=source_hash,
            contract_version="phase10.v1",
        )
        if existing is not None:
            artifact.current_version_id = existing.id
            artifact.status = ArtifactStatus.READY_FOR_FINALIZATION
            artifact.metadata_payload = {
                **(artifact.metadata_payload or {}),
                "contract_name": spec.contract_name,
                "contract_version": "phase10.v1",
                "last_context_pack_id": context_pack.id,
                "last_source_hash": source_hash,
                "last_dedupe_key": dedupe_key,
                "last_skip_at": now_utc().isoformat(),
                "readiness_source_hash": readiness.source_hash,
            }
            self.event_store.append_event(
                run_id=run.id,
                source_type="artifact",
                source_id=artifact.id,
                event_type=EventType.ARTIFACT_GENERATION_SKIPPED,
                summary="Final report generation skipped; identical source signature already exists.",
                payload={**causal_payload, "artifact_version_id": existing.id, "dedupe_key": dedupe_key},
            )
            return FinalReportGenerationResult(
                artifact_id=artifact.id,
                artifact_version_id=existing.id,
                source_hash=source_hash,
                dedupe_key=dedupe_key,
                skipped=True,
                markdown=existing.content,
                payload=existing.structured_payload or {},
            )

        self.event_store.append_event(
            run_id=run.id,
            source_type="artifact",
            source_id=artifact.id,
            event_type=EventType.ARTIFACT_GENERATION_STARTED,
            summary="Final report generation started.",
            payload={**causal_payload, "dedupe_key": dedupe_key},
        )
        payload = self._build_payload(
            run=run,
            readiness=readiness,
            bundle=bundle,
            source_hash=source_hash,
            workflow_action_id=workflow_action.id,
            context_pack_id=context_pack.id,
        )
        validation = self.validator.validate(
            contract_name=spec.contract_name,
            raw_output=json.dumps(payload, ensure_ascii=True),
        )
        if not validation.valid or validation.payload is None:
            artifact.status = ArtifactStatus.FAILED
            self.event_store.append_event(
                run_id=run.id,
                source_type="artifact",
                source_id=artifact.id,
                event_type=EventType.ARTIFACT_VALIDATION_FAILED,
                summary="Final report validation failed.",
                payload={**causal_payload, "validation_errors": validation.errors},
            )
            raise RuntimeError("Final report payload validation failed.")

        markdown = render_markdown(validation.payload)
        version = self.artifact_manager.create_version(
            artifact=artifact,
            workflow_action=workflow_action,
            context_pack_id=context_pack.id,
            structured_payload=validation.payload,
            markdown=markdown,
            source_refs=bundle.source_refs,
            source_hash=source_hash,
            dedupe_key=dedupe_key,
            created_by_agent_id=owner.id,
            readiness_payload={
                "artifact_key": spec.artifact_key,
                "artifact_family": spec.artifact_family,
                "readiness_status": validation.payload.get("readiness_status"),
                "readiness_blockers": validation.payload.get("readiness_blockers", []),
                "known_gaps": validation.payload.get("known_gaps", []),
            },
            gap_payload={
                "artifact_key": spec.artifact_key,
                "known_gaps": validation.payload.get("known_gaps", []),
                "limitations": validation.payload.get("limitations", []),
            },
        )
        artifact.current_version_id = version.id
        artifact.status = ArtifactStatus.READY_FOR_FINALIZATION
        artifact.metadata_payload = {
            **(artifact.metadata_payload or {}),
            "contract_name": spec.contract_name,
            "contract_version": "phase10.v1",
            "canonical_key": spec.canonical_key,
            "artifact_family": spec.artifact_family,
            "last_context_pack_id": context_pack.id,
            "last_source_hash": source_hash,
            "last_dedupe_key": dedupe_key,
            "last_generated_at": now_utc().isoformat(),
            "readiness_source_hash": readiness.source_hash,
            "readiness_status": validation.payload.get("readiness_status"),
            "known_gaps": validation.payload.get("known_gaps", []),
        }
        if created_artifact:
            self.event_store.append_event(
                run_id=run.id,
                source_type="artifact",
                source_id=artifact.id,
                event_type=EventType.ARTIFACT_CREATED,
                summary="Final report artifact created.",
                payload=causal_payload,
            )
        self.event_store.append_event(
            run_id=run.id,
            source_type="artifact_version",
            source_id=version.id,
            event_type=EventType.ARTIFACT_VERSION_CREATED,
            summary="Final report artifact version created.",
            payload={**causal_payload, "artifact_version_id": version.id, "version_number": version.version_number},
        )
        self.event_store.append_event(
            run_id=run.id,
            source_type="artifact_version",
            source_id=version.id,
            event_type=EventType.ARTIFACT_VALIDATED,
            summary="Final report payload validated.",
            payload={**causal_payload, "artifact_version_id": version.id, "validation_status": "valid"},
        )
        return FinalReportGenerationResult(
            artifact_id=artifact.id,
            artifact_version_id=version.id,
            source_hash=source_hash,
            dedupe_key=dedupe_key,
            skipped=False,
            markdown=markdown,
            payload=validation.payload,
        )

    def _build_payload(
        self,
        *,
        run: Run,
        readiness: ValidationReadiness,
        bundle: FinalReportSourceBundle,
        source_hash: str,
        workflow_action_id: str,
        context_pack_id: str,
    ) -> dict[str, Any]:
        source = bundle.payload
        artifact_payloads = {
            str(item.get("artifact_key")): item.get("structured_payload") or {}
            for item in source.get("artifacts", [])
            if isinstance(item, dict)
        }
        metrics_report = source.get("metrics_report") if isinstance(source.get("metrics_report"), dict) else {}
        timeline_export = source.get("timeline_export") if isinstance(source.get("timeline_export"), dict) else {}
        second_brain = source.get("second_brain_candidates") if isinstance(source.get("second_brain_candidates"), dict) else {}
        decisions = source.get("decisions") if isinstance(source.get("decisions"), list) else []
        artifacts = source.get("artifacts") if isinstance(source.get("artifacts"), list) else []

        prd = artifact_payloads.get("02_prd", {})
        tech_spec = artifact_payloads.get("03_tech_spec", {})
        marketing_plan = artifact_payloads.get("04_marketing_plan", {})
        backlog = artifact_payloads.get("05_backlog", {})
        risk_review = artifact_payloads.get("06_risk_review", {})
        project_brief = artifact_payloads.get("01_project_brief", {})
        totals = metrics_report.get("totals") if isinstance(metrics_report.get("totals"), dict) else {}

        limitations = [
            *[warning for warning in readiness.warnings if warning != "final_report_not_yet_generated"],
            *[str(item) for item in readiness.missing_artifacts],
            *[str(item.get("artifact_key")) + ": " + ", ".join(str(gap) for gap in item.get("gaps", [])) for item in readiness.artifact_gaps],
        ]
        if not limitations:
            limitations = ["No blocking V1 limitation was detected by Validation Manager."]

        final_review = final_report_review_payload(
            recommendation="approve",
            rationale="The final report is generated from current source-bound artifacts, metrics, timeline, decisions, and explicit limitations.",
        )
        director_validation = project_director_validation_payload(
            decision="finalize",
            rationale="Validation Manager marked the run finalizable and the final report contract validated.",
        )
        return {
            "schema_name": "final_report_artifact",
            "schema_version": "phase10.v1",
            "contract_version": "phase10.v1",
            "artifact_key": "07_final_report",
            "artifact_family": "v1",
            "artifact_type": "final_report",
            "rendered_filename": "07_final_report.md",
            "title": "07 Final Report",
            "summary": f"Final V1 report for {run.title}, generated from source-bound Charlotte run evidence.",
            "source_refs": bundle.source_refs,
            "source_hash": source_hash,
            "decisions_referenced": [str(item.get("decision_id")) for item in decisions if isinstance(item, dict) and item.get("decision_id")][:32],
            "assumptions": self._list_values(project_brief, "assumptions") or ["Claims are limited to persisted Charlotte sources available at finalization time."],
            "open_questions": self._collect_open_questions(artifact_payloads),
            "known_gaps": sorted(set(limitations))[:16],
            "readiness_status": "ready_for_finalization",
            "readiness_blockers": [],
            "generated_from_workflow_action_id": workflow_action_id,
            "generated_from_context_pack_id": context_pack_id,
            "generated_at": now_utc().isoformat(),
            "concept": self._first_text(
                prd.get("problem_statement"),
                project_brief.get("problem_statement"),
                run.global_goal,
            ),
            "mvp_and_scope": self._list_values(prd, "mvp_scope")
            or self._list_values(project_brief, "mvp_summary")
            or ["MVP scope is bounded by the current PRD and product artifacts."],
            "architecture": self._list_values(tech_spec, "components")
            or self._list_values(tech_spec, "proposed_stack")
            or ["Architecture evidence is captured in the current technical specification artifact."],
            "marketing": self._list_values(marketing_plan, "messaging_pillars")
            or self._list_values(marketing_plan, "acquisition_channels")
            or ["Marketing evidence is captured in the current marketing plan artifact."],
            "backlog": self._list_values(backlog, "user_stories")
            or self._list_values(backlog, "epics")
            or ["Backlog evidence is captured in the current backlog artifact."],
            "risks": self._list_values(risk_review, "technical_risks")
            + self._list_values(risk_review, "product_risks")
            or ["Risk evidence is captured in the current risk review artifact."],
            "decisions": [
                f"{item.get('title', 'Decision')} [{item.get('status', 'unknown')}]: {item.get('rationale', '')}"
                for item in decisions
                if isinstance(item, dict)
            ][:32]
            or ["No persisted decision was required for finalization."],
            "metrics": [
                f"Total tokens: {totals.get('total_tokens', 'n/a')}",
                f"Model calls: {totals.get('model_call_count', 'n/a')}",
                f"Tool calls: {totals.get('tool_call_count', 'n/a')}",
                f"Estimated cost: {totals.get('cost_estimate', 'n/a')}",
                f"Quality signal: {metrics_report.get('quality_signal', {}).get('signal', totals.get('quality_signal', 'unknown')) if isinstance(metrics_report.get('quality_signal'), dict) else totals.get('quality_signal', 'unknown')}",
            ],
            "timeline": [
                f"{event.get('timestamp', 'unknown')}: {event.get('event_type', 'event')} - {event.get('summary', '')}"
                for event in timeline_export.get("events", [])
                if isinstance(event, dict)
            ][:24]
            or ["Timeline export was available but contained no events in the bounded preview."],
            "prototypes_and_github": self._prototype_and_github_lines(source),
            "second_brain_candidates": [
                f"{atom.get('title', atom.get('knowledge_atom_id', 'atom'))}: {atom.get('status', 'candidate')}"
                for atom in second_brain.get("knowledge_atoms", [])
                if isinstance(atom, dict)
            ][:24]
            or ["No Second Brain candidate required final report action."],
            "limitations": sorted(set(limitations))[:24],
            "final_review": final_review,
            "project_director_validation": director_validation,
        }

    def _list_values(self, payload: Any, key: str) -> list[str]:
        if isinstance(payload, str):
            return [payload]
        if not isinstance(payload, dict):
            return []
        value = payload.get(key)
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()][:24]
        if isinstance(value, str) and value.strip():
            return [value.strip()]
        return []

    def _first_text(self, *values: Any) -> str:
        for value in values:
            text = str(value or "").strip()
            if len(text) >= 12:
                return text[:3200]
        return "The final report is source-bound to the persisted Charlotte run evidence."

    def _collect_open_questions(self, artifact_payloads: dict[str, Any]) -> list[str]:
        questions: list[str] = []
        for payload in artifact_payloads.values():
            questions.extend(self._list_values(payload, "open_questions"))
        return questions[:16] or ["No open question was promoted as blocking by Validation Manager."]

    def _prototype_and_github_lines(self, source: dict[str, Any]) -> list[str]:
        lines: list[str] = []
        for session in source.get("sandbox_sessions", []):
            if isinstance(session, dict):
                lines.append(f"Sandbox {session.get('id')}: provider={session.get('provider')}, status={session.get('status')}")
        for task in source.get("repo_tasks", []):
            if isinstance(task, dict):
                lines.append(f"Repo task {task.get('id')}: {task.get('target_type')} {task.get('status')}")
        return lines[:16] or ["No prototype or GitHub output was configured for this run."]

    def _require_agent(self, slug: str) -> Agent:
        agent = self.session.scalar(select(Agent).where(Agent.slug == slug))
        if agent is None:
            raise RuntimeError(f"Agent {slug} is not synchronized in the database.")
        return agent

    def _global_goal(self, run_id: str) -> Goal:
        goal = self.session.scalar(select(Goal).where(Goal.run_id == run_id, Goal.parent_goal_id.is_(None)).order_by(Goal.created_at.asc()))
        if goal is None:
            raise RuntimeError(f"Run {run_id} has no global goal.")
        return goal
