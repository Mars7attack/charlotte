from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.artifacts.idempotency import stable_hash
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    AgentSession,
    Artifact,
    ArtifactVersion,
    Decision,
    EventType,
    KnowledgeAtom,
    KnowledgeAtomStatus,
    KnowledgeAtomType,
    SecondBrainLink,
    SecondBrainNote,
    SecondBrainUpdate,
    SecondBrainUpdateStatus,
    WorkSession,
    WorkflowAction,
)
from charlotte.second_brain.contracts import SecondBrainNoteRecord, SecondBrainUpdateReport, SourceRef
from charlotte.second_brain.idempotency import (
    build_second_brain_dedupe_key,
    build_second_brain_source_hash,
    moc_key_for_name,
    note_key_for_type,
)
from charlotte.second_brain.notes import relative_note_path
from charlotte.second_brain.store import SecondBrainStore


MOC_MAP: dict[str, tuple[str, str]] = {
    "decision": (moc_key_for_name("product-decisions"), "Product Decisions"),
    "invariant": (moc_key_for_name("repo-invariants"), "Repo Invariants"),
    "brainstorm": (moc_key_for_name("context-management"), "Context Management"),
    "gotcha": (moc_key_for_name("metrics-observability"), "Metrics and Observability"),
    "pattern": (moc_key_for_name("context-management"), "Context Management"),
    "run_summary": (moc_key_for_name("runs"), "Runs"),
    "agent_playbook": (moc_key_for_name("agent-orchestration"), "Agent Orchestration"),
    "handoff": (moc_key_for_name("handoffs"), "Handoffs"),
}


def now_utc() -> datetime:
    return datetime.now(UTC)


@dataclass(slots=True)
class AtomCandidate:
    atom_type: KnowledgeAtomType
    note_type: str
    title: str
    summary: str
    tags: list[str]
    source_refs: list[dict[str, Any]]
    linked_decisions: list[dict[str, Any]]
    linked_artifacts: list[dict[str, Any]]
    linked_goals: list[dict[str, Any]]


class SecondBrainUpdateService:
    def __init__(self, *, session: Session, event_store: EventStore, store: SecondBrainStore) -> None:
        self.session = session
        self.event_store = event_store
        self.store = store

    def execute(self, action: WorkflowAction) -> dict[str, Any]:
        run_id = action.run_id
        update_kind = str(action.input_payload.get("update_kind") or "update")
        if update_kind == "reflect":
            return self._execute_reflect(action)

        source_refs = self._collect_sources(action)
        source_hash = build_second_brain_source_hash(source_refs)
        semantic_atom_type = str(action.input_payload.get("source_type") or "update")
        dedupe_key = build_second_brain_dedupe_key(
            run_id=run_id,
            update_kind=update_kind,
            atom_type=semantic_atom_type,
            contract_version="phase07.v1",
            source_hash=source_hash,
        )

        existing_update = self.session.scalar(
            select(SecondBrainUpdate).where(
                SecondBrainUpdate.run_id == run_id,
                SecondBrainUpdate.update_kind == update_kind,
                SecondBrainUpdate.dedupe_key == dedupe_key,
            )
        )
        if existing_update is not None and existing_update.status in {
            SecondBrainUpdateStatus.CREATED,
            SecondBrainUpdateStatus.SKIPPED,
        }:
            self.event_store.append_event(
                run_id=run_id,
                source_type="second_brain",
                source_id=existing_update.id,
                event_type=EventType.SECOND_BRAIN_UPDATE_SKIPPED,
                summary="Second Brain update skipped because an equivalent semantic update already exists.",
                payload={"second_brain_update_id": existing_update.id, "reason": "semantic_dedupe"},
            )
            return {
                "status": "skipped",
                "reused_update_id": existing_update.id,
                "dedupe_key": dedupe_key,
                "source_hash": source_hash,
            }

        candidates = self._build_candidates(action=action, source_refs=source_refs)
        update = SecondBrainUpdate(
            run_id=run_id,
            workflow_action_id=action.id,
            trigger_id=action.trigger_id,
            context_pack_id=str(action.input_payload.get("context_pack_id")) if action.input_payload.get("context_pack_id") else None,
            status=SecondBrainUpdateStatus.CREATED,
            update_kind=update_kind,
            dedupe_key=dedupe_key,
            source_hash=source_hash,
            input_atoms=[],
            created_notes=[],
            updated_notes=[],
            created_links=[],
            updated_mocs=[],
            skipped_duplicates=[],
            warnings=[],
            started_at=now_utc(),
        )
        self.session.add(update)
        self.session.flush()
        self.event_store.append_event(
            run_id=run_id,
            source_type="second_brain",
            source_id=update.id,
            event_type=EventType.SECOND_BRAIN_UPDATE_STARTED,
            summary="Second Brain update started.",
            payload={"second_brain_update_id": update.id, "workflow_action_id": action.id, "update_kind": update_kind},
        )

        accepted_atoms: list[str] = []
        skipped_atoms: list[str] = []
        warnings: list[str] = []
        created_notes: list[str] = []
        updated_notes: list[str] = []
        created_links: list[str] = []
        updated_mocs: list[str] = []

        for candidate in candidates:
            atom = self._create_atom(action=action, candidate=candidate)
            update.input_atoms.append(atom.id)
            self.event_store.append_event(
                run_id=run_id,
                source_type="knowledge_atom",
                source_id=atom.id,
                event_type=EventType.KNOWLEDGE_ATOM_CANDIDATE_CREATED,
                summary=f"Knowledge atom candidate created for {candidate.title}.",
                payload={"knowledge_atom_id": atom.id, "atom_type": atom.atom_type.value},
            )
            if not self._passes_ras_gate(candidate):
                atom.status = KnowledgeAtomStatus.SKIPPED
                skipped_atoms.append(atom.id)
                self.event_store.append_event(
                    run_id=run_id,
                    source_type="knowledge_atom",
                    source_id=atom.id,
                    event_type=EventType.KNOWLEDGE_ATOM_SKIPPED,
                    summary="Knowledge atom skipped by the RAS gate.",
                    payload={"knowledge_atom_id": atom.id, "reason": "ras_gate"},
                )
                continue

            atom.status = KnowledgeAtomStatus.ACCEPTED
            accepted_atoms.append(atom.id)
            self.event_store.append_event(
                run_id=run_id,
                source_type="knowledge_atom",
                source_id=atom.id,
                event_type=EventType.KNOWLEDGE_ATOM_ACCEPTED,
                summary="Knowledge atom accepted for note writing.",
                payload={"knowledge_atom_id": atom.id, "atom_type": atom.atom_type.value},
            )

            note_path, note_id, note_was_updated = self._write_candidate_note(run_id=run_id, atom=atom, candidate=candidate)
            atom.note_id = note_id
            atom.status = KnowledgeAtomStatus.WRITTEN
            if note_was_updated:
                updated_notes.append(note_path)
                self.event_store.append_event(
                    run_id=run_id,
                    source_type="second_brain_note",
                    source_id=note_id,
                    event_type=EventType.SECOND_BRAIN_NOTE_UPDATED,
                    summary=f"Second Brain note updated for {candidate.title}.",
                    payload={"second_brain_note_id": note_id, "path": note_path},
                )
            else:
                created_notes.append(note_path)
                self.event_store.append_event(
                    run_id=run_id,
                    source_type="second_brain_note",
                    source_id=note_id,
                    event_type=EventType.SECOND_BRAIN_NOTE_WRITTEN,
                    summary=f"Second Brain note written for {candidate.title}.",
                    payload={"second_brain_note_id": note_id, "path": note_path},
                )

            moc_updates = self._update_candidate_moc(run_id=run_id, note_id=note_id, note_path=note_path, candidate=candidate)
            updated_mocs.extend(moc_updates["updated_mocs"])
            created_links.extend(moc_updates["created_links"])

            if candidate.note_type in {"run_summary", "handoff"}:
                handoff_path = self.store.write_handoff(
                    title=candidate.title,
                    handoff_lines=[
                        f"# {candidate.title}",
                        "",
                        "## Fait",
                        f"- {candidate.summary}",
                        "",
                        "## En suspens",
                        "- Review the next workflow action from the current run state.",
                        "",
                        "## Signal",
                        f"- run_id: {run_id}",
                    ],
                )
                if handoff_path not in created_notes:
                    created_notes.append(handoff_path)

        update.created_notes = created_notes
        update.updated_notes = updated_notes
        update.created_links = created_links
        update.updated_mocs = updated_mocs
        update.skipped_duplicates = sorted(set(skipped_atoms))
        update.warnings = warnings
        update.ras_result = {
            "accepted_atoms": accepted_atoms,
            "skipped_atoms": skipped_atoms,
        }
        update.dedupe_report = {
            "dedupe_key": dedupe_key,
            "source_hash": source_hash,
        }
        report = SecondBrainUpdateReport(
            run_id=run_id,
            update_kind=update_kind,
            status="created" if accepted_atoms else "skipped",
            dedupe_key=dedupe_key,
            source_hash=source_hash,
            accepted_atoms=accepted_atoms,
            skipped_atoms=skipped_atoms,
            created_notes=created_notes,
            updated_notes=updated_notes,
            created_links=created_links,
            updated_mocs=updated_mocs,
            warnings=warnings,
            source_refs=[SourceRef.model_validate(item) for item in source_refs],
        ).model_dump(mode="json")
        update.write_report = report
        update.ended_at = now_utc()
        update.status = SecondBrainUpdateStatus.CREATED if accepted_atoms else SecondBrainUpdateStatus.SKIPPED
        self.event_store.append_event(
            run_id=run_id,
            source_type="second_brain",
            source_id=update.id,
            event_type=(
                EventType.SECOND_BRAIN_UPDATE_COMPLETED
                if accepted_atoms
                else EventType.SECOND_BRAIN_UPDATE_SKIPPED
            ),
            summary="Second Brain update completed." if accepted_atoms else "Second Brain update skipped.",
            payload={"second_brain_update_id": update.id, "report": report},
        )
        return report

    def _execute_reflect(self, action: WorkflowAction) -> dict[str, Any]:
        report = self.store.reflect()
        update = SecondBrainUpdate(
            run_id=action.run_id,
            workflow_action_id=action.id,
            trigger_id=action.trigger_id,
            context_pack_id=str(action.input_payload.get("context_pack_id")) if action.input_payload.get("context_pack_id") else None,
            status=SecondBrainUpdateStatus.CREATED,
            update_kind="reflect",
            dedupe_key=stable_hash({"run_id": action.run_id, "mode": "reflect", "path": str(self.store.reflect_log_file)}),
            source_hash=stable_hash({"notes": report.get("notes_count"), "links": report.get("links_count")}),
            input_atoms=[],
            created_notes=[],
            updated_notes=[],
            created_links=[],
            updated_mocs=[],
            skipped_duplicates=[],
            warnings=[],
            write_report=report,
            started_at=now_utc(),
            ended_at=now_utc(),
        )
        self.session.add(update)
        self.session.flush()
        self.event_store.append_event(
            run_id=action.run_id,
            source_type="second_brain",
            source_id=update.id,
            event_type=EventType.SECOND_BRAIN_REFLECT_COMPLETED,
            summary="Second Brain reflect report completed.",
            payload={"second_brain_update_id": update.id, "report": report},
        )
        return report

    def _collect_sources(self, action: WorkflowAction) -> list[dict[str, Any]]:
        payload = action.input_payload or {}
        refs = payload.get("source_refs")
        if isinstance(refs, list) and refs:
            normalized: list[dict[str, Any]] = []
            for item in refs:
                if not isinstance(item, dict):
                    continue
                normalized.append(
                    {
                        "source_type": str(item.get("source_type") or ""),
                        "source_id": str(item.get("source_id") or ""),
                        "title": item.get("title"),
                        "status": item.get("status"),
                        "content_hash": item.get("content_hash"),
                    }
                )
            return normalized

        source_type = str(payload.get("source_type") or payload.get("trigger_payload", {}).get("source_type") or "")
        source_id = str(payload.get("source_id") or payload.get("trigger_payload", {}).get("source_id") or "")
        if source_type and source_id:
            entity = self._entity_for_source(source_type, source_id)
            if entity is not None:
                return [self._source_ref_dict(source_type, entity)]
        return [{"source_type": "workflow_action", "source_id": action.id, "title": action.reason, "status": action.status.value}]

    def _build_candidates(self, *, action: WorkflowAction, source_refs: list[dict[str, Any]]) -> list[AtomCandidate]:
        candidates: list[AtomCandidate] = []
        for ref in source_refs:
            source_type = str(ref.get("source_type") or "")
            source_id = str(ref.get("source_id") or "")
            entity = self._entity_for_source(source_type, source_id)
            candidate = self._candidate_from_entity(source_type, entity, ref)
            if candidate is not None:
                candidates.append(candidate)
        if candidates:
            return candidates
        return [
            AtomCandidate(
                atom_type=KnowledgeAtomType.RUN,
                note_type="run_summary",
                title=f"Run action {action.action_type.value}",
                summary=action.reason,
                tags=[action.action_type.value, "phase-07"],
                source_refs=source_refs,
                linked_decisions=[],
                linked_artifacts=[],
                linked_goals=[],
            )
        ]

    def _entity_for_source(self, source_type: str, source_id: str) -> Any | None:
        model_map: dict[str, Any] = {
            "work_session": WorkSession,
            "decision": Decision,
            "artifact_version": ArtifactVersion,
            "agent_session": AgentSession,
            "discussion": __import__("charlotte.persistence.models", fromlist=["Discussion"]).Discussion,
            "artifact": Artifact,
        }
        model = model_map.get(source_type)
        if model is None:
            return None
        return self.session.get(model, source_id)

    def _source_ref_dict(self, source_type: str, entity: Any) -> dict[str, Any]:
        status = getattr(getattr(entity, "status", None), "value", None) or getattr(entity, "status", None)
        summary = (
            getattr(entity, "summary", None)
            or getattr(entity, "title", None)
            or getattr(entity, "name", None)
            or getattr(entity, "objective", None)
            or getattr(entity, "reason", None)
            or ""
        )
        return {
            "source_type": source_type,
            "source_id": getattr(entity, "id"),
            "title": summary[:180] if isinstance(summary, str) else None,
            "status": str(status) if status else None,
            "content_hash": stable_hash({"source_type": source_type, "id": getattr(entity, "id"), "summary": summary}),
        }

    def _candidate_from_entity(self, source_type: str, entity: Any | None, ref: dict[str, Any]) -> AtomCandidate | None:
        if entity is None:
            return None
        source_refs = [ref]
        if source_type == "work_session":
            return AtomCandidate(
                atom_type=KnowledgeAtomType.RUN,
                note_type="run_summary",
                title=f"Work Session {entity.title}",
                summary=str(entity.summary or entity.rollup_report.get("summary") or entity.title),
                tags=[str(entity.domain or "work"), str(entity.session_type or "session"), "phase-07"],
                source_refs=source_refs,
                linked_decisions=[],
                linked_artifacts=[],
                linked_goals=[{"goal_id": entity.goal_id}],
            )
        if source_type == "decision":
            return AtomCandidate(
                atom_type=KnowledgeAtomType.DEC,
                note_type="decision",
                title=entity.title,
                summary=str(entity.rationale or entity.description or entity.title),
                tags=[entity.decision_type.value, entity.status.value, "phase-07"],
                source_refs=source_refs,
                linked_decisions=[{"decision_id": entity.id, "status": entity.status.value}],
                linked_artifacts=list(entity.impacted_artifacts or []),
                linked_goals=list(entity.impacted_goals or []),
            )
        if source_type == "artifact_version":
            artifact = self.session.get(Artifact, entity.artifact_id)
            title = artifact.name if artifact else entity.title
            return AtomCandidate(
                atom_type=KnowledgeAtomType.PAT,
                note_type="pattern",
                title=f"Artifact {title}",
                summary=str(entity.summary or entity.title),
                tags=[artifact.artifact_type.value if artifact else "artifact", "phase-07"],
                source_refs=source_refs,
                linked_decisions=[],
                linked_artifacts=[{"artifact_id": entity.artifact_id, "artifact_version_id": entity.id}],
                linked_goals=[],
            )
        if source_type == "agent_session":
            output_contract = str(entity.output_contract or "")
            note_type = "gotcha" if output_contract == "review_report" else "agent_playbook"
            atom_type = KnowledgeAtomType.GOT if note_type == "gotcha" else KnowledgeAtomType.AGT
            summary = str(entity.summary or (entity.output_payload or {}).get("rationale") or output_contract or "Agent session")
            return AtomCandidate(
                atom_type=atom_type,
                note_type=note_type,
                title=f"Agent Session {entity.id[:8]}",
                summary=summary,
                tags=[str(entity.agent.role) if entity.agent else "agent", output_contract or "session", "phase-07"],
                source_refs=source_refs,
                linked_decisions=[],
                linked_artifacts=[],
                linked_goals=[],
            )
        if source_type == "discussion":
            return AtomCandidate(
                atom_type=KnowledgeAtomType.BRN,
                note_type="brainstorm",
                title=entity.title,
                summary=str(entity.summary or entity.objective or entity.title),
                tags=["discussion", entity.status.value, "phase-07"],
                source_refs=source_refs,
                linked_decisions=[{"decision_id": decision.id} for decision in entity.decisions],
                linked_artifacts=[],
                linked_goals=[{"goal_id": entity.goal_id}] if entity.goal_id else [],
            )
        if source_type == "artifact":
            return AtomCandidate(
                atom_type=KnowledgeAtomType.RUN,
                note_type="run_summary",
                title=entity.name,
                summary=str(entity.metadata_payload.get("summary") or entity.name),
                tags=[entity.artifact_type.value, entity.status.value, "phase-07"],
                source_refs=source_refs,
                linked_decisions=[],
                linked_artifacts=[{"artifact_id": entity.id}],
                linked_goals=[{"goal_id": entity.goal_id}] if entity.goal_id else [],
            )
        return None

    def _passes_ras_gate(self, candidate: AtomCandidate) -> bool:
        summary = candidate.summary.strip()
        if len(summary.split()) < 5:
            return False
        if candidate.note_type == "run_summary" and summary.lower().startswith("minimal work session opened"):
            return False
        return True

    def _create_atom(self, *, action: WorkflowAction, candidate: AtomCandidate) -> KnowledgeAtom:
        source_hash = build_second_brain_source_hash(candidate.source_refs)
        dedupe_key = build_second_brain_dedupe_key(
            run_id=action.run_id,
            update_kind="update",
            atom_type=candidate.atom_type.value,
            contract_version="phase07.v1",
            source_hash=source_hash,
        )
        atom = KnowledgeAtom(
            run_id=action.run_id,
            source_type=candidate.source_refs[0]["source_type"],
            source_id=candidate.source_refs[0]["source_id"],
            atom_key=note_key_for_type(candidate.note_type, candidate.title, run_id=action.run_id),
            atom_type=candidate.atom_type,
            title=candidate.title,
            summary=candidate.summary,
            status=KnowledgeAtomStatus.CANDIDATE,
            tags=candidate.tags,
            payload={"title": candidate.title, "summary": candidate.summary},
            dedupe_key=dedupe_key,
            source_hash=source_hash,
            linked_goals=candidate.linked_goals,
            linked_artifacts=candidate.linked_artifacts,
            linked_decisions=candidate.linked_decisions,
            source_refs=candidate.source_refs,
            contract_version="phase07.v1",
        )
        self.session.add(atom)
        self.session.flush()
        return atom

    def _write_candidate_note(self, *, run_id: str, atom: KnowledgeAtom, candidate: AtomCandidate) -> tuple[str, str, bool]:
        note_key = note_key_for_type(candidate.note_type, candidate.title, run_id=run_id)
        existing = self.session.scalar(select(SecondBrainNote).where(SecondBrainNote.note_key == note_key))
        content_hash = stable_hash(
            {
                "title": candidate.title,
                "summary": candidate.summary,
                "note_type": candidate.note_type,
                "source_hash": atom.source_hash,
            }
        )
        record = SecondBrainNoteRecord(
            note_key=note_key,
            note_type=candidate.note_type,
            title=candidate.title,
            status="active" if atom.status != KnowledgeAtomStatus.SUPERSEDED else "superseded",
            file_path=relative_note_path(root=self.store.root, note_key=note_key, note_type=candidate.note_type),
            frontmatter={},
            content_markdown=candidate.summary,
            summary=candidate.summary,
            tags=candidate.tags,
            source_atom_ids=[atom.id],
            source_refs=[SourceRef.model_validate(item) for item in candidate.source_refs],
            content_hash=content_hash,
            linked_moc_keys=[],
        )
        payload = self.store.write_note(record)
        note_row = existing or SecondBrainNote(
            run_id=run_id,
            note_key=note_key,
            note_type=candidate.note_type,
            status="active",
            write_status="pending",
            title=candidate.title,
            file_path=str(payload["path"]),
            frontmatter=record.frontmatter,
            content_markdown=candidate.summary,
            summary=candidate.summary,
            tags=candidate.tags,
            source_atom_ids=[atom.id],
            source_refs=candidate.source_refs,
            linked_moc_keys=[],
            content_hash=content_hash,
        )
        if existing is None:
            self.session.add(note_row)
        note_row.title = candidate.title
        note_row.status = "active"
        note_row.write_status = "indexed"
        note_row.file_path = str(payload["path"])
        note_row.frontmatter = record.frontmatter
        note_row.content_markdown = candidate.summary
        note_row.summary = candidate.summary
        note_row.tags = candidate.tags
        note_row.source_atom_ids = [atom.id]
        note_row.source_refs = candidate.source_refs
        note_row.content_hash = content_hash
        note_row.last_indexed_at = now_utc()
        note_row.last_verified_at = now_utc()
        note_row.recovery_error = None
        self.session.flush()
        return str(payload["path"]), note_row.id, existing is not None

    def _update_candidate_moc(self, *, run_id: str, note_id: str, note_path: str, candidate: AtomCandidate) -> dict[str, list[str]]:
        if candidate.note_type not in MOC_MAP:
            return {"updated_mocs": [], "created_links": []}
        moc_key, moc_title = MOC_MAP[candidate.note_type]
        moc_row = self.session.scalar(select(SecondBrainNote).where(SecondBrainNote.note_key == moc_key))
        if moc_row is None:
            moc_row = SecondBrainNote(
                run_id=run_id,
                note_key=moc_key,
                note_type="moc",
                status="active",
                write_status="indexed",
                title=moc_title,
                file_path=relative_note_path(root=self.store.root, note_key=moc_key, note_type="moc"),
                frontmatter={},
                content_markdown=f"Auto-maintained MOC for {candidate.note_type} notes.",
                summary=f"Auto-maintained MOC for {candidate.note_type} notes.",
                tags=["moc", candidate.note_type],
                source_atom_ids=[],
                source_refs=[],
                linked_moc_keys=[],
                content_hash=stable_hash({"moc_key": moc_key, "candidate_type": candidate.note_type}),
                last_indexed_at=now_utc(),
                last_verified_at=now_utc(),
            )
            self.session.add(moc_row)
            self.session.flush()
        existing_note_keys = [
            link.target_note_key
            for link in self.session.scalars(
                select(SecondBrainLink).where(SecondBrainLink.source_note_id == moc_row.id)
            ).all()
        ]
        moc_note_keys = sorted(
            set(existing_note_keys + [note_key_for_type(candidate.note_type, candidate.title, run_id=run_id)])
        )
        moc_path = self.store.update_moc(
            moc_key=moc_key,
            title=moc_title,
            summary=f"Auto-maintained MOC for {candidate.note_type} notes.",
            note_keys=moc_note_keys,
        )
        moc_row.file_path = moc_path
        moc_row.content_markdown = f"Auto-maintained MOC for {candidate.note_type} notes."
        moc_row.summary = f"Auto-maintained MOC for {candidate.note_type} notes."
        moc_row.tags = ["moc", candidate.note_type]
        moc_row.content_hash = stable_hash({"moc_key": moc_key, "note_keys": moc_note_keys})
        moc_row.last_indexed_at = now_utc()
        moc_row.last_verified_at = now_utc()
        source_note = self.session.get(SecondBrainNote, note_id)
        created_links: list[str] = []
        for source_row, target_row in ((source_note, moc_row), (moc_row, source_note)):
            existing_link = self.session.scalar(
                select(SecondBrainLink).where(
                    SecondBrainLink.source_note_id == source_row.id,
                    SecondBrainLink.target_note_key == target_row.note_key,
                    SecondBrainLink.link_type == "related_to",
                )
            )
            if existing_link is not None:
                continue
            link = SecondBrainLink(
                run_id=run_id,
                source_note_id=source_row.id,
                target_note_id=target_row.id,
                target_note_key=target_row.note_key,
                link_type="related_to",
                source_refs=candidate.source_refs,
            )
            self.session.add(link)
            self.session.flush()
            created_links.append(f"{source_row.note_key}->{target_row.note_key}")
            self.event_store.append_event(
                run_id=run_id,
                source_type="second_brain_link",
                source_id=link.id,
                event_type=EventType.SECOND_BRAIN_LINK_CREATED,
                summary=f"Second Brain link created between {source_row.note_key} and {target_row.note_key}.",
                payload={"second_brain_link_id": link.id, "source_note_key": source_row.note_key, "target_note_key": target_row.note_key},
            )
        self.store.write_links(
            source_note_key=note_key_for_type(candidate.note_type, candidate.title, run_id=run_id),
            links=[{"target_note_key": moc_key, "link_type": "related_to", "source_refs": candidate.source_refs}],
        )
        self.event_store.append_event(
            run_id=run_id,
            source_type="second_brain_note",
            source_id=moc_row.id,
            event_type=EventType.SECOND_BRAIN_MOC_UPDATED,
            summary=f"Second Brain MOC updated for {candidate.note_type}.",
            payload={"second_brain_note_id": moc_row.id, "moc_key": moc_key},
        )
        return {"updated_mocs": [moc_path], "created_links": created_links}
