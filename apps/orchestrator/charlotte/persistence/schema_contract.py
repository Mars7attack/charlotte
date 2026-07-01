from __future__ import annotations

from collections.abc import Iterable

from sqlalchemy import inspect
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeMeta


EXPECTED_SCHEMA: dict[str, set[str]] = {
    "runs": {
        "id",
        "title",
        "initial_prompt",
        "mode",
        "status",
        "global_goal",
        "config",
        "started_at",
        "ended_at",
        "budget_tokens",
        "budget_cost",
        "budget_time_seconds",
        "final_summary",
        "stop_reason",
        "created_at",
        "updated_at",
    },
    "agents": {"id", "slug", "label", "role", "is_active", "config", "created_at", "updated_at"},
    "agent_sessions": {
        "id",
        "run_id",
        "agent_id",
        "status",
        "started_at",
        "completed_at",
        "summary",
        "created_at",
        "updated_at",
    },
    "goals": {
        "id",
        "run_id",
        "parent_goal_id",
        "title",
        "description",
        "status",
        "priority",
        "owner_agent_id",
        "participants",
        "validation_criteria",
        "blockers",
        "created_by",
        "created_at",
        "updated_at",
        "validated_at",
    },
    "goal_status_history": {
        "id",
        "goal_id",
        "previous_status",
        "new_status",
        "reason",
        "changed_by",
        "created_at",
    },
    "events": {"id", "run_id", "source_type", "source_id", "event_type", "summary", "payload", "created_at"},
    "context_packs": {
        "id",
        "run_id",
        "agent_id",
        "goal_id",
        "context_type",
        "input_sources",
        "content",
        "token_estimate",
        "created_by",
        "created_at",
    },
    "model_calls": {
        "id",
        "run_id",
        "agent_session_id",
        "provider",
        "model",
        "input_tokens",
        "output_tokens",
        "cost_estimate",
        "latency_ms",
        "params",
        "status",
        "created_at",
    },
    "metrics_snapshots": {
        "id",
        "run_id",
        "tokens_in",
        "tokens_out",
        "cost_estimate",
        "latency_ms",
        "payload",
        "created_at",
    },
    "sandbox_sessions": {
        "id",
        "run_id",
        "agent_session_id",
        "provider",
        "status",
        "capabilities",
        "config",
        "started_at",
        "ended_at",
    },
    "sandbox_commands": {
        "id",
        "sandbox_session_id",
        "command",
        "status",
        "exit_code",
        "stdout_preview",
        "stderr_preview",
        "files_changed",
        "artifacts_created",
        "duration_ms",
        "created_at",
    },
    "capability_grants": {
        "id",
        "run_id",
        "agent_session_id",
        "workflow_action_id",
        "requested_capabilities",
        "granted_capabilities",
        "denied_capabilities",
        "reason",
        "status",
        "created_at",
    },
    "knowledge_atoms": {
        "id",
        "run_id",
        "source_type",
        "source_id",
        "atom_type",
        "title",
        "summary",
        "status",
        "tags",
        "payload",
        "created_by_agent_id",
        "created_at",
    },
    "second_brain_updates": {
        "id",
        "run_id",
        "status",
        "input_atoms",
        "created_notes",
        "updated_notes",
        "skipped_duplicates",
        "warnings",
        "created_at",
    },
}


def diff_against_database(engine: Engine) -> list[str]:
    inspector = inspect(engine)
    failures: list[str] = []
    database_tables = set(inspector.get_table_names())

    for table_name, columns in EXPECTED_SCHEMA.items():
        if table_name not in database_tables:
            failures.append(f"Missing PostgreSQL table: {table_name}")
            continue

        database_columns = {column["name"] for column in inspector.get_columns(table_name)}
        for column in sorted(columns - database_columns):
            failures.append(f"Missing PostgreSQL column: {table_name}.{column}")

    return failures


def diff_against_sqlalchemy_metadata(metadata: DeclarativeMeta | Iterable[object]) -> list[str]:
    if hasattr(metadata, "tables"):
        tables = metadata.tables
    else:
        tables = {table.name: table for table in metadata}

    failures: list[str] = []
    for table_name, columns in EXPECTED_SCHEMA.items():
        table = tables.get(table_name)
        if table is None:
            failures.append(f"Missing SQLAlchemy mirror table: {table_name}")
            continue
        metadata_columns = {column.name for column in table.columns}
        for column in sorted(columns - metadata_columns):
            failures.append(f"Missing SQLAlchemy mirror column: {table_name}.{column}")
    return failures
