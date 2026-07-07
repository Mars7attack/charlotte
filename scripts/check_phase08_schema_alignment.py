from __future__ import annotations

from collections.abc import Iterable
from enum import Enum
from pathlib import Path
import sys
from typing import Any

from sqlalchemy import inspect
from sqlalchemy.engine import Engine
from sqlalchemy.sql.schema import Table

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import charlotte.persistence.models as models
from charlotte.config.settings import get_settings
from charlotte.persistence.db import Base, engine
from charlotte.persistence.schema_contract import (
    diff_against_database,
    diff_against_sqlalchemy_metadata,
    diff_prisma_schema_against_database,
    diff_sqlalchemy_metadata_against_database,
)
from scripts.check_phase07_schema_alignment import (
    diff_phase07_against_database,
    diff_phase07_against_sqlalchemy_metadata,
)


PHASE08_EXPECTED_COLUMNS: dict[str, set[str]] = {
    "sandbox_sessions": {
        "workflow_action_id",
        "goal_id",
        "workspace_path",
        "artifacts_path",
        "snapshot_path",
        "status_reason",
    },
    "sandbox_commands": {
        "tool_call_id",
        "cwd",
        "timeout_ms",
        "env_summary",
        "started_at",
        "ended_at",
    },
    "capability_grants": {"preset", "policy_version", "expires_at"},
    "tool_calls": {
        "capability_grant_id",
        "sandbox_session_id",
        "parent_tool_call_id",
        "input_summary",
        "error_summary",
    },
    "repo_tasks": {
        "run_id",
        "workflow_action_id",
        "agent_session_id",
        "target_type",
        "target_ref",
        "status",
        "input_payload",
        "report_payload",
        "files_inspected",
        "diff_summary",
        "github_pr_url",
        "started_at",
        "ended_at",
        "created_at",
    },
    "sandbox_artifacts": {
        "run_id",
        "sandbox_session_id",
        "sandbox_command_id",
        "artifact_type",
        "relative_path",
        "size_bytes",
        "content_hash",
        "summary",
        "created_at",
    },
}

PHASE08_EXPECTED_ENUMS: dict[str, set[str]] = {
    "EventType": {
        "sandbox_session_created",
        "sandbox_snapshot_created",
        "sandbox_artifact_created",
        "repo_exploration_started",
        "repo_exploration_completed",
        "prototype_task_started",
        "prototype_task_completed",
        "github_operation_completed",
    },
    "SandboxCommandStatus": {"timed_out", "denied"},
    "TriggerType": {
        "goal_needs_repo_context",
        "goal_needs_pr_context",
        "technical_unknown_requires_prototype",
        "prototype_completed",
        "prototype_failed",
        "repo_exploration_completed",
    },
    "ToolCallStatus": {"skipped", "denied"},
}


def _metadata_tables(metadata: Any) -> dict[str, Table]:
    if hasattr(metadata, "tables"):
        return dict(metadata.tables)
    if isinstance(metadata, Iterable):
        return {table.name: table for table in metadata if isinstance(table, Table)}
    raise TypeError(f"Unsupported metadata object: {type(metadata)!r}")


def _enum_values(enum_cls: type[Enum]) -> set[str]:
    return {str(item.value) for item in enum_cls}


def diff_phase08_against_sqlalchemy_metadata(metadata: Any) -> list[str]:
    tables = _metadata_tables(metadata)
    failures: list[str] = []
    for table_name, expected_columns in PHASE08_EXPECTED_COLUMNS.items():
        table = tables.get(table_name)
        if table is None:
            failures.append(f"Missing Phase 08 SQLAlchemy mirror table: {table_name}")
            continue
        actual_columns = {column.name for column in table.columns}
        for column_name in sorted(expected_columns - actual_columns):
            failures.append(f"Missing Phase 08 SQLAlchemy mirror column: {table_name}.{column_name}")

    actual_enums = {
        "EventType": _enum_values(models.EventType),
        "SandboxCommandStatus": _enum_values(models.SandboxCommandStatus),
        "TriggerType": _enum_values(models.TriggerType),
        "ToolCallStatus": _enum_values(models.ToolCallStatus),
    }
    for enum_name, expected_values in PHASE08_EXPECTED_ENUMS.items():
        for value in sorted(expected_values - actual_enums[enum_name]):
            failures.append(f"Missing Phase 08 SQLAlchemy enum value: {enum_name}.{value}")
    return failures


def diff_phase08_against_database(engine: Engine) -> list[str]:
    inspector = inspect(engine)
    failures: list[str] = []
    for table_name, expected_columns in PHASE08_EXPECTED_COLUMNS.items():
        if table_name not in inspector.get_table_names():
            failures.append(f"Missing Phase 08 PostgreSQL table: {table_name}")
            continue
        database_columns = {column["name"] for column in inspector.get_columns(table_name)}
        for column_name in sorted(expected_columns - database_columns):
            failures.append(f"Missing Phase 08 PostgreSQL column: {table_name}.{column_name}")

    if hasattr(inspector, "get_enums"):
        database_enums = {item["name"]: set(item.get("labels", [])) for item in inspector.get_enums()}
        for enum_name, expected_values in PHASE08_EXPECTED_ENUMS.items():
            actual_values = database_enums.get(enum_name)
            if actual_values is None:
                failures.append(f"Missing Phase 08 PostgreSQL enum: {enum_name}")
                continue
            for value in sorted(expected_values - actual_values):
                failures.append(f"Missing Phase 08 PostgreSQL enum value: {enum_name}.{value}")
    return failures


def main() -> int:
    settings = get_settings()
    failures: list[str] = []
    if engine.dialect.name != "postgresql":
        failures.append(f"DATABASE_URL must target PostgreSQL for Phase 08 runtime checks, got {engine.dialect.name!r}.")

    failures.extend(diff_against_sqlalchemy_metadata(Base.metadata))
    failures.extend(diff_phase07_against_sqlalchemy_metadata(Base.metadata))
    failures.extend(diff_phase08_against_sqlalchemy_metadata(Base.metadata))
    if engine.dialect.name == "postgresql":
        failures.extend(diff_against_database(engine))
        failures.extend(diff_phase07_against_database(engine))
        failures.extend(diff_phase08_against_database(engine))
        failures.extend(diff_sqlalchemy_metadata_against_database(Base.metadata, engine))
        failures.extend(
            diff_prisma_schema_against_database(
                repo_root=settings.repo_root,
                prisma_schema_path=settings.repo_root / "apps" / "dashboard" / "prisma" / "schema.prisma",
                database_url=settings.database_url,
            )
        )

    if failures:
        print("Phase 08 schema alignment check failed:")
        for failure in failures:
            print(f" - {failure}")
        return 1

    print("Phase 08 schema alignment check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
