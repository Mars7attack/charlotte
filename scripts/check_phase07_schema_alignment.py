from __future__ import annotations

from collections.abc import Iterable
from enum import Enum
from typing import Any

from sqlalchemy import inspect
from sqlalchemy.engine import Engine
from sqlalchemy.sql.schema import Table

import charlotte.persistence.models as models  # noqa: F401
from charlotte.config.settings import get_settings
from charlotte.persistence.db import Base, engine
from charlotte.persistence.schema_contract import (
    diff_against_database,
    diff_against_sqlalchemy_metadata,
    diff_prisma_schema_against_database,
    diff_sqlalchemy_metadata_against_database,
)


PHASE07_EXPECTED_COLUMNS: dict[str, set[str]] = {
    "knowledge_atoms": {
        "atom_key",
        "dedupe_key",
        "source_hash",
        "note_id",
        "confidence",
        "linked_goals",
        "linked_artifacts",
        "linked_decisions",
        "source_refs",
        "contract_version",
    },
    "second_brain_updates": {
        "workflow_action_id",
        "trigger_id",
        "context_pack_id",
        "update_kind",
        "dedupe_key",
        "source_hash",
        "ras_result",
        "dedupe_report",
        "write_report",
        "created_links",
        "updated_mocs",
        "started_at",
        "ended_at",
    },
    "second_brain_notes": {
        "run_id",
        "note_key",
        "note_type",
        "status",
        "write_status",
        "title",
        "file_path",
        "frontmatter",
        "content_markdown",
        "summary",
        "tags",
        "source_atom_ids",
        "source_refs",
        "linked_moc_keys",
        "content_hash",
        "last_indexed_at",
        "last_verified_at",
        "recovery_error",
        "created_at",
        "updated_at",
    },
    "second_brain_links": {
        "run_id",
        "source_note_id",
        "target_note_id",
        "target_note_key",
        "link_type",
        "source_refs",
        "created_at",
    },
    "state_digests": {
        "run_id",
        "workflow_action_id",
        "trigger_id",
        "goal_id",
        "digest_type",
        "summary",
        "content",
        "source_refs",
        "source_hash",
        "contract_version",
        "is_current",
        "supersedes_digest_id",
        "superseded_at",
        "created_at",
    },
    "role_snapshots": {
        "source_refs",
        "source_hash",
        "contract_version",
        "is_current",
        "superseded_at",
    },
}

PHASE07_EXPECTED_ENUMS: dict[str, set[str]] = {
    "KnowledgeAtomStatus": {"accepted", "written", "duplicate", "skipped", "superseded", "failed"},
    "TriggerType": {
        "work_session_completed",
        "decision_validated",
        "decision_superseded",
        "artifact_version_created",
        "review_report_created",
        "discussion_completed",
        "arbitration_completed",
        "final_report_readiness_created",
        "second_brain_update_requested",
        "context_compression_requested",
        "context_budget_pressure",
    },
    "EventType": {
        "knowledge_atom_candidate_created",
        "knowledge_atom_accepted",
        "knowledge_atom_skipped",
        "second_brain_boot_context_created",
        "second_brain_search_executed",
        "second_brain_update_requested",
        "second_brain_update_started",
        "second_brain_update_completed",
        "second_brain_update_failed",
        "second_brain_note_written",
        "second_brain_note_updated",
        "second_brain_link_created",
        "second_brain_moc_updated",
        "second_brain_reflect_started",
        "second_brain_reflect_completed",
        "second_brain_reflect_skipped",
        "second_brain_reflect_failed",
        "context_compression_requested",
        "context_compression_started",
        "context_compression_completed",
        "context_compression_skipped",
        "context_compression_failed",
        "state_digest_created",
        "state_digest_superseded",
        "role_snapshot_superseded",
        "work_session_summary_created",
        "discussion_summary_created",
        "artifact_summary_created",
    },
}


def _metadata_tables(metadata: Any) -> dict[str, Table]:
    if hasattr(metadata, "tables"):
        return dict(metadata.tables)
    if isinstance(metadata, Iterable):
        return {table.name: table for table in metadata if isinstance(table, Table)}
    raise TypeError(f"Unsupported metadata object: {type(metadata)!r}")


def _enum_values(enum_cls: type[Enum]) -> set[str]:
    return {str(item.value) for item in enum_cls}


def diff_phase07_against_sqlalchemy_metadata(metadata: Any) -> list[str]:
    tables = _metadata_tables(metadata)
    failures: list[str] = []

    for table_name, expected_columns in PHASE07_EXPECTED_COLUMNS.items():
        table = tables.get(table_name)
        if table is None:
            failures.append(f"Missing Phase 07 SQLAlchemy mirror table: {table_name}")
            continue
        actual_columns = {column.name for column in table.columns}
        for column_name in sorted(expected_columns - actual_columns):
            failures.append(f"Missing Phase 07 SQLAlchemy mirror column: {table_name}.{column_name}")

    actual_enums = {
        "KnowledgeAtomStatus": _enum_values(models.KnowledgeAtomStatus),
        "TriggerType": _enum_values(models.TriggerType),
        "EventType": _enum_values(models.EventType),
    }
    for enum_name, expected_values in PHASE07_EXPECTED_ENUMS.items():
        for value in sorted(expected_values - actual_enums[enum_name]):
            failures.append(f"Missing Phase 07 SQLAlchemy enum value: {enum_name}.{value}")

    return failures


def diff_phase07_against_database(engine: Engine) -> list[str]:
    inspector = inspect(engine)
    failures: list[str] = []

    for table_name, expected_columns in PHASE07_EXPECTED_COLUMNS.items():
        database_columns = {column["name"] for column in inspector.get_columns(table_name)}
        for column_name in sorted(expected_columns - database_columns):
            failures.append(f"Missing Phase 07 PostgreSQL column: {table_name}.{column_name}")

    if hasattr(inspector, "get_enums"):
        database_enums = {item["name"]: set(item.get("labels", [])) for item in inspector.get_enums()}
        for enum_name, expected_values in PHASE07_EXPECTED_ENUMS.items():
            actual_values = database_enums.get(enum_name)
            if actual_values is None:
                failures.append(f"Missing Phase 07 PostgreSQL enum: {enum_name}")
                continue
            for value in sorted(expected_values - actual_values):
                failures.append(f"Missing Phase 07 PostgreSQL enum value: {enum_name}.{value}")

    return failures


def main() -> int:
    settings = get_settings()
    failures: list[str] = []
    if engine.dialect.name != "postgresql":
        failures.append(
            f"DATABASE_URL must target PostgreSQL for Phase 07 runtime checks, got {engine.dialect.name!r}."
        )

    failures.extend(diff_against_sqlalchemy_metadata(Base.metadata))
    failures.extend(diff_phase07_against_sqlalchemy_metadata(Base.metadata))
    if engine.dialect.name == "postgresql":
        failures.extend(diff_against_database(engine))
        failures.extend(diff_phase07_against_database(engine))
        failures.extend(diff_sqlalchemy_metadata_against_database(Base.metadata, engine))
        failures.extend(
            diff_prisma_schema_against_database(
                repo_root=settings.repo_root,
                prisma_schema_path=settings.repo_root / "apps" / "dashboard" / "prisma" / "schema.prisma",
                database_url=settings.database_url,
            )
        )

    if failures:
        print("Phase 07 schema alignment check failed:")
        for failure in failures:
            print(f" - {failure}")
        return 1

    print("Phase 07 schema alignment check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
