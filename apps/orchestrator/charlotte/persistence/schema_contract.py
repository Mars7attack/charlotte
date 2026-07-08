from __future__ import annotations

import subprocess
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from sqlalchemy import UniqueConstraint, inspect
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeMeta
from sqlalchemy.sql.schema import ForeignKeyConstraint, Index, Table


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
        "work_session_id",
        "workflow_action_id",
        "context_pack_id",
        "status",
        "started_at",
        "completed_at",
        "summary",
        "output_contract",
        "review_kind",
        "quality_signal",
        "reviewed_artifact_id",
        "reviewed_artifact_version_id",
        "source_hash",
        "dedupe_key",
        "output_payload",
        "validation_status",
        "validation_errors",
        "repair_attempts",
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
        "response_text",
        "created_at",
    },
    "metrics_snapshots": {
        "id",
        "run_id",
        "scope_type",
        "scope_id",
        "tokens_in",
        "tokens_out",
        "cost_estimate",
        "latency_ms",
        "payload",
        "metrics",
        "dedupe_key",
        "source_hash",
        "generated_by",
        "contract_version",
        "supersedes_snapshot_id",
        "is_current",
        "created_at",
    },
    "sandbox_sessions": {
        "id",
        "run_id",
        "workflow_action_id",
        "goal_id",
        "agent_session_id",
        "provider",
        "status",
        "capabilities",
        "workspace_path",
        "artifacts_path",
        "snapshot_path",
        "status_reason",
        "config",
        "started_at",
        "ended_at",
    },
    "sandbox_commands": {
        "id",
        "sandbox_session_id",
        "tool_call_id",
        "command",
        "cwd",
        "timeout_ms",
        "env_summary",
        "status",
        "exit_code",
        "stdout_preview",
        "stderr_preview",
        "files_changed",
        "artifacts_created",
        "duration_ms",
        "started_at",
        "ended_at",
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
        "preset",
        "policy_version",
        "expires_at",
        "reason",
        "status",
        "created_at",
    },
    "repo_tasks": {
        "id",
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
        "id",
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
    "triggers": {
        "id",
        "run_id",
        "source_event_id",
        "trigger_type",
        "source_type",
        "source_id",
        "dedupe_key",
        "status",
        "reason",
        "payload",
        "created_at",
        "resolved_at",
    },
    "workflow_actions": {
        "id",
        "run_id",
        "trigger_id",
        "dedupe_key",
        "action_type",
        "requested_by",
        "assigned_to",
        "status",
        "reason",
        "input_payload",
        "output_payload",
        "started_at",
        "ended_at",
        "created_at",
    },
    "work_sessions": {
        "id",
        "run_id",
        "workflow_action_id",
        "owner_agent_id",
        "goal_id",
        "title",
        "status",
        "session_type",
        "domain",
        "input_context_pack_id",
        "summary",
        "started_at",
        "ended_at",
        "rollup_report",
        "created_at",
    },
    "decisions": {
        "id",
        "run_id",
        "workflow_action_id",
        "goal_id",
        "source_agent_session_id",
        "source_work_session_id",
        "source_arbitration_agent_session_id",
        "source_discussion_id",
        "title",
        "description",
        "status",
        "decision_type",
        "owner_agent_id",
        "rationale",
        "alternatives_considered",
        "payload",
        "arbitration_payload",
        "supersedes_decision_id",
        "created_at",
        "validated_at",
    },
    "artifacts": {
        "id",
        "run_id",
        "goal_id",
        "workflow_action_id",
        "name",
        "artifact_key",
        "artifact_type",
        "status",
        "owner_agent_id",
        "current_version_id",
        "metadata",
        "created_at",
        "updated_at",
    },
    "artifact_versions": {
        "id",
        "artifact_id",
        "version_number",
        "title",
        "content",
        "content_format",
        "content_hash",
        "dedupe_key",
        "source_hash",
        "contract_version",
        "summary",
        "source_refs",
        "structured_payload",
        "validation_payload",
        "validation_status",
        "validation_errors",
        "created_by_agent_id",
        "source_workflow_action_id",
        "source_work_session_id",
        "source_agent_session_id",
        "source_context_pack_id",
        "source_model_call_id",
        "revised_from_version_id",
        "revision_request",
        "revision_reason",
        "created_at",
    },
    "discussions": {
        "id",
        "run_id",
        "goal_id",
        "trigger_id",
        "workflow_action_id",
        "title",
        "objective",
        "status",
        "participants",
        "budget_tokens",
        "max_rounds",
        "rounds_completed",
        "summary",
        "decision_output",
        "source_refs",
        "dedupe_key",
        "started_at",
        "ended_at",
        "created_at",
    },
    "discussion_rounds": {
        "id",
        "discussion_id",
        "round_number",
        "round_type",
        "status",
        "facilitator_role",
        "payload",
        "messages",
        "summary",
        "source_agent_session_ids",
        "source_model_call_ids",
        "source_refs",
        "started_at",
        "completed_at",
        "created_at",
    },
    "role_snapshots": {
        "id",
        "run_id",
        "role",
        "content",
        "token_estimate",
        "created_at",
        "supersedes_snapshot_id",
    },
    "tool_calls": {
        "id",
        "run_id",
        "workflow_action_id",
        "agent_session_id",
        "capability_grant_id",
        "sandbox_session_id",
        "parent_tool_call_id",
        "tool_name",
        "input_summary",
        "input_payload",
        "output_summary",
        "error_summary",
        "output_payload",
        "status",
        "started_at",
        "ended_at",
        "duration_ms",
        "created_at",
    },
    "graph_checkpoints": {
        "id",
        "run_id",
        "graph_name",
        "node_name",
        "resume_node_name",
        "sequence_number",
        "checkpoint_status",
        "state_payload",
        "error_payload",
        "created_at",
        "consumed_at",
    },
}

EXPECTED_ENUMS: dict[str, set[str]] = {
    "RunStatus": {"created", "running", "completed", "failed"},
    "AgentSessionStatus": {"pending", "running", "completed", "failed"},
    "ValidationStatus": {"valid", "invalid"},
    "GoalStatus": {
        "not_started",
        "in_progress",
        "blocked",
        "needs_input",
        "needs_review",
        "needs_arbitration",
        "validated",
        "rejected",
        "superseded",
        "cancelled",
    },
    "GoalPriority": {"required", "recommended", "optional", "experimental"},
    "EventType": {
        "run_created",
        "agent_registry_loaded",
        "goal_created",
        "goal_child_created",
        "run_started",
        "goal_status_changed",
        "goal_blocker_added",
        "context_pack_created",
        "model_routed",
        "agent_started",
        "agent_session_started",
        "model_call_started",
        "model_call_completed",
        "model_call_failed",
        "agent_completed",
        "agent_session_completed",
        "agent_session_failed",
        "agent_output_validated",
        "agent_output_validation_failed",
        "sandbox_session_started",
        "capability_grant_created",
        "sandbox_command_executed",
        "knowledge_atom_created",
        "second_brain_update_created",
        "second_brain_update_skipped",
        "trigger_created",
        "trigger_resolved",
        "workflow_action_created",
        "workflow_action_started",
        "workflow_action_completed",
        "workflow_action_failed",
        "workflow_action_skipped",
        "work_session_started",
        "work_session_completed",
        "domain_work_session_started",
        "domain_work_session_completed",
        "decision_proposed",
        "subagent_report_created",
        "supervisor_rollup_created",
        "review_report_created",
        "role_snapshot_created",
        "artifact_generation_requested",
        "artifact_generation_started",
        "artifact_created",
        "artifact_version_created",
        "artifact_generation_skipped",
        "artifact_generation_failed",
        "artifact_validated",
        "artifact_validation_failed",
        "artifact_review_requested",
        "artifact_review_completed",
        "review_requested",
        "review_started",
        "review_skipped",
        "quality_signal_recorded",
        "contradiction_detected",
        "discussion_requested",
        "discussion_started",
        "discussion_round_started",
        "discussion_round_completed",
        "discussion_completed",
        "decision_arbitration_requested",
        "decision_arbitration_started",
        "decision_arbitration_completed",
        "decision_validated",
        "decision_rejected",
        "decision_superseded",
        "artifact_revision_requested",
        "artifact_revision_started",
        "artifact_revision_completed",
        "artifact_revision_skipped",
        "tool_called",
        "sandbox_session_created",
        "sandbox_snapshot_created",
        "sandbox_artifact_created",
        "repo_exploration_started",
        "repo_exploration_completed",
        "prototype_task_started",
        "prototype_task_completed",
        "github_operation_completed",
        "control_loop_completed",
        "control_loop_paused",
        "metrics_snapshot_requested",
        "metrics_snapshot_created",
        "metrics_snapshot_reused",
        "metrics_snapshot_superseded",
        "metrics_snapshot_failed",
        "run_export_created",
        "run_comparison_created",
        "run_completed",
        "run_failed",
    },
    "ContextPackType": {
        "task",
        "continuation",
        "supervisor_review",
        "artifact_generation",
        "artifact_review",
        "discussion",
        "arbitration",
        "artifact_revision",
        "memory",
    },
    "ModelCallStatus": {"pending", "completed", "failed"},
    "SandboxSessionStatus": {"created", "running", "completed", "failed"},
    "SandboxCommandStatus": {"completed", "failed", "timed_out", "denied"},
    "CapabilityGrantStatus": {"granted", "denied"},
    "KnowledgeAtomType": {"DEC", "INV", "BRN", "GOT", "PAT", "RUN", "AGT"},
    "KnowledgeAtomStatus": {"candidate", "curated", "rejected"},
    "SecondBrainUpdateStatus": {"created", "skipped", "failed"},
    "TriggerType": {
        "goal_blocked",
        "goal_ready_for_review",
        "goal_needs_arbitration",
        "decision_proposed",
        "goal_needs_repo_context",
        "goal_needs_pr_context",
        "technical_unknown_requires_prototype",
        "prototype_completed",
        "prototype_failed",
        "repo_exploration_completed",
        "contradiction_detected",
        "quality_score_below_threshold",
        "decision_needs_arbitration",
        "artifact_needs_revision",
        "all_required_goals_validated",
    },
    "TriggerStatus": {"open", "resolved", "ignored", "failed"},
    "WorkflowActionType": {
        "work_session",
        "artifact_generation",
        "review_task",
        "decision_arbitration",
        "artifact_revision",
        "run_finalization",
        "subagent_task",
        "cross_team_discussion",
        "research_task",
        "repo_exploration",
        "prototype_task",
        "context_compression",
        "second_brain_update",
    },
    "WorkflowActionStatus": {"pending", "running", "completed", "failed", "cancelled", "skipped"},
    "ArtifactType": {
        "project_brief",
        "product_scope_mvp",
        "technical_architecture_brief",
        "test_strategy_draft",
        "decision_log",
    },
    "ArtifactStatus": {"draft", "needs_review", "reviewed", "needs_revision", "superseded", "failed"},
    "ArtifactContentFormat": {"markdown", "json"},
    "WorkSessionStatus": {"created", "running", "completed", "failed", "cancelled"},
    "DecisionStatus": {"proposed", "validated", "rejected", "superseded", "deprecated"},
    "DecisionType": {
        "product",
        "technical",
        "marketing",
        "architecture",
        "workflow",
        "sandbox",
        "context",
        "second_brain",
    },
    "RoleSnapshotRole": {
        "project_director",
        "product_supervisor",
        "cto_supervisor",
        "review_supervisor",
        "control_plane",
    },
    "ToolCallStatus": {"running", "completed", "failed", "skipped", "denied"},
    "GraphCheckpointStatus": {"entered", "completed", "failed"},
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

    if hasattr(inspector, "get_enums"):
        database_enums = {item["name"]: set(item.get("labels", [])) for item in inspector.get_enums()}
        for enum_name, values in EXPECTED_ENUMS.items():
            actual_values = database_enums.get(enum_name)
            if actual_values is None:
                failures.append(f"Missing PostgreSQL enum: {enum_name}")
                continue
            for value in sorted(values - actual_values):
                failures.append(f"Missing PostgreSQL enum value: {enum_name}.{value}")

    return failures


def diff_against_sqlalchemy_metadata(metadata: DeclarativeMeta | Iterable[object]) -> list[str]:
    tables = _metadata_tables(metadata)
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


def diff_sqlalchemy_metadata_against_database(
    metadata: DeclarativeMeta | Iterable[object],
    engine: Engine,
) -> list[str]:
    tables = _metadata_tables(metadata)
    inspector = inspect(engine)
    failures: list[str] = []

    for table_name, table in tables.items():
        if table_name not in EXPECTED_SCHEMA:
            continue
        if table_name not in inspector.get_table_names():
            failures.append(f"SQLAlchemy table missing in PostgreSQL: {table_name}")
            continue

        database_columns = {column["name"]: column for column in inspector.get_columns(table_name)}
        for column in table.columns:
            database_column = database_columns.get(column.name)
            if database_column is None:
                continue

            expected_type = _canonical_type_name(column.type, engine=engine)
            actual_type = _canonical_type_name(database_column["type"], engine=None)
            if expected_type != actual_type:
                failures.append(
                    f"Type drift on {table_name}.{column.name}: SQLAlchemy={expected_type}, PostgreSQL={actual_type}"
                )

            expected_length, expected_precision, expected_scale = _type_shape(column.type, engine=engine)
            actual_length, actual_precision, actual_scale = _type_shape(database_column["type"], engine=None)
            is_enum_type = expected_type == "enum" or actual_type == "enum"
            if is_enum_type:
                expected_enum_name = _enum_type_name(column.type)
                actual_enum_name = _enum_type_name(database_column["type"])
                if expected_enum_name and actual_enum_name and expected_enum_name != actual_enum_name:
                    failures.append(
                        f"Enum type drift on {table_name}.{column.name}: SQLAlchemy={expected_enum_name}, PostgreSQL={actual_enum_name}"
                    )
            if not is_enum_type and expected_length is not None and expected_length != actual_length:
                failures.append(
                    f"Length drift on {table_name}.{column.name}: SQLAlchemy={expected_length}, PostgreSQL={actual_length}"
                )
            if not is_enum_type and expected_precision is not None and expected_precision != actual_precision:
                failures.append(
                    f"Precision drift on {table_name}.{column.name}: SQLAlchemy={expected_precision}, PostgreSQL={actual_precision}"
                )
            if not is_enum_type and expected_scale is not None and expected_scale != actual_scale:
                failures.append(
                    f"Scale drift on {table_name}.{column.name}: SQLAlchemy={expected_scale}, PostgreSQL={actual_scale}"
                )

            if not column.primary_key and bool(column.nullable) != bool(database_column["nullable"]):
                failures.append(
                    f"Nullability drift on {table_name}.{column.name}: SQLAlchemy={column.nullable}, PostgreSQL={database_column['nullable']}"
                )

        expected_uniques = _metadata_unique_constraints(table)
        actual_uniques = _database_unique_constraints(inspector, table_name)
        for columns in sorted(expected_uniques - actual_uniques):
            failures.append(f"Missing PostgreSQL unique constraint on {table_name}{columns}")

        expected_indexes = _metadata_indexes(table)
        actual_indexes = _database_indexes(inspector, table_name)
        for columns in sorted(expected_indexes - actual_indexes):
            failures.append(f"Missing PostgreSQL index on {table_name}{columns}")

        expected_fks = _metadata_foreign_keys(table)
        actual_fks = _database_foreign_keys(inspector, table_name)
        for fk in sorted(expected_fks - actual_fks):
            failures.append(
                "Missing PostgreSQL foreign key on "
                f"{table_name}{fk[0]} -> {fk[1]}{fk[2]} (ondelete={fk[3]})"
            )

    return failures


def diff_prisma_schema_against_database(
    *,
    repo_root: Path,
    prisma_schema_path: Path,
    database_url: str,
) -> list[str]:
    command = [
        "npm",
        "exec",
        "--workspace",
        "dashboard",
        "--",
        "prisma",
        "migrate",
        "diff",
        "--exit-code",
        f"--from-schema-datamodel={prisma_schema_path}",
        f"--to-url={database_url}",
    ]
    result = subprocess.run(
        command,
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode == 0:
        return []

    output = (result.stdout or result.stderr or "").strip()
    if result.returncode == 2:
        retained_lines = _meaningful_prisma_diff_lines(output)
        if not retained_lines:
            return []
        excerpt = "\n".join(retained_lines[:12])
        return [f"Prisma schema drift detected:\n{excerpt}"]

    excerpt = "\n".join(output.splitlines()[:12]) if output else "No output from prisma migrate diff."
    return [f"Prisma migrate diff failed:\n{excerpt}"]


def _metadata_tables(metadata: DeclarativeMeta | Iterable[object]) -> dict[str, Table]:
    if hasattr(metadata, "tables"):
        return metadata.tables
    return {table.name: table for table in metadata}


def _canonical_type_name(column_type: Any, *, engine: Engine | None) -> str:
    if engine is not None and hasattr(column_type, "compile"):
        raw_name = engine.dialect.type_compiler.process(column_type).upper()
    else:
        raw_name = type(column_type).__name__.upper()
    raw_name = raw_name.strip('"')
    if "UUID" in raw_name:
        return "uuid"
    if raw_name in {name.upper() for name in EXPECTED_ENUMS}:
        return "enum"
    if "JSONB" in raw_name:
        return "jsonb"
    if raw_name.endswith("JSON") or "JSON" in raw_name:
        return "json"
    if "TIMESTAMP" in raw_name or "DATETIME" in raw_name:
        return "timestamp"
    if "NUMERIC" in raw_name or "DECIMAL" in raw_name:
        return "numeric"
    if "INTEGER" in raw_name or raw_name.endswith("INT"):
        return "integer"
    if "BOOLEAN" in raw_name or raw_name.endswith("BOOL"):
        return "boolean"
    if "VARCHAR" in raw_name or "STRING" in raw_name:
        return "varchar"
    if raw_name.endswith("ENUM") or "ENUM" in raw_name:
        return "enum"
    if "TEXT" in raw_name:
        return "text"
    return raw_name.lower()


def _type_shape(column_type: Any, *, engine: Engine | None) -> tuple[int | None, int | None, int | None]:
    type_obj = column_type.dialect_impl(engine.dialect) if engine is not None and hasattr(column_type, "dialect_impl") else column_type
    return (
        getattr(type_obj, "length", None),
        getattr(type_obj, "precision", None),
        getattr(type_obj, "scale", None),
    )


def _enum_type_name(column_type: Any) -> str | None:
    return getattr(column_type, "name", None)


def _metadata_unique_constraints(table: Table) -> set[tuple[str, ...]]:
    unique_constraints = {
        tuple(column.name for column in constraint.columns)
        for constraint in table.constraints
        if isinstance(constraint, UniqueConstraint)
    }
    unique_constraints.update((column.name,) for column in table.columns if column.unique)
    unique_constraints.update(tuple(index.columns.keys()) for index in table.indexes if index.unique)
    return unique_constraints


def _database_unique_constraints(inspector: Any, table_name: str) -> set[tuple[str, ...]]:
    unique_constraints = {
        tuple(constraint["column_names"])
        for constraint in inspector.get_unique_constraints(table_name)
        if constraint.get("column_names")
    }
    unique_constraints.update(
        tuple(index["column_names"])
        for index in inspector.get_indexes(table_name)
        if index.get("unique") and index.get("column_names")
    )
    return unique_constraints


def _metadata_indexes(table: Table) -> set[tuple[str, ...]]:
    return {
        tuple(index.columns.keys())
        for index in table.indexes
        if not index.unique
    }


def _database_indexes(inspector: Any, table_name: str) -> set[tuple[str, ...]]:
    return {
        tuple(index["column_names"])
        for index in inspector.get_indexes(table_name)
        if not index.get("unique") and index.get("column_names")
    }


def _metadata_foreign_keys(table: Table) -> set[tuple[tuple[str, ...], str, tuple[str, ...], str | None]]:
    foreign_keys: set[tuple[tuple[str, ...], str, tuple[str, ...], str | None]] = set()
    for constraint in table.constraints:
        if not isinstance(constraint, ForeignKeyConstraint):
            continue
        referred_columns = tuple(element.column.name for element in constraint.elements)
        referred_table = constraint.elements[0].column.table.name
        foreign_keys.add(
            (
                tuple(constraint.column_keys),
                referred_table,
                referred_columns,
                _normalize_ondelete(constraint.ondelete),
            )
        )
    return foreign_keys


def _database_foreign_keys(inspector: Any, table_name: str) -> set[tuple[tuple[str, ...], str, tuple[str, ...], str | None]]:
    foreign_keys: set[tuple[tuple[str, ...], str, tuple[str, ...], str | None]] = set()
    for foreign_key in inspector.get_foreign_keys(table_name):
        constrained = tuple(foreign_key.get("constrained_columns") or [])
        referred_table = str(foreign_key.get("referred_table"))
        referred_columns = tuple(foreign_key.get("referred_columns") or [])
        options = foreign_key.get("options") or {}
        foreign_keys.add((constrained, referred_table, referred_columns, _normalize_ondelete(options.get("ondelete"))))
    return foreign_keys


def _normalize_ondelete(value: str | None) -> str:
    return (value or "RESTRICT").upper()


def _meaningful_prisma_diff_lines(output: str) -> list[str]:
    retained: list[str] = []
    current_section: str | None = None
    for line in output.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped == "[+] Added tables":
            current_section = "added_tables"
            continue
        if stripped == "[-] Removed tables":
            current_section = "removed_tables"
            continue
        if stripped == "[+] Added enums":
            current_section = "added_enums"
            continue
        if stripped.startswith("[*] Changed the"):
            current_section = "changed_table"
            continue

        if current_section in {"added_tables", "removed_tables"} and stripped.startswith("- "):
            if "_charlotte_applied_migrations" in stripped:
                continue
            retained.append(line)
            continue

        if current_section == "changed_table" and (
            "[+] Added column" in stripped
            or "[-] Removed column" in stripped
        ):
            retained.append(line)
            continue
    return retained
