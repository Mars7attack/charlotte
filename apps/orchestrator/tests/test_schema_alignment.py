from __future__ import annotations

from charlotte.persistence.db import Base, engine
from charlotte.persistence.models import (
    ArtifactStatus,
    ArtifactType,
    EventType,
    KnowledgeAtomStatus,
    RoleSnapshotRole,
    SandboxCommandStatus,
    ToolCallStatus,
    TriggerType,
)
from charlotte.persistence.schema_contract import diff_against_database, diff_against_sqlalchemy_metadata


def test_schema_alignment_contract_matches_sqlalchemy_metadata() -> None:
    failures = diff_against_sqlalchemy_metadata(Base.metadata)
    assert failures == []


def test_schema_alignment_contract_matches_database() -> None:
    Base.metadata.create_all(bind=engine)
    failures = diff_against_database(engine)
    assert failures == []


def test_phase06_schema_alignment_metadata_extensions_are_present() -> None:
    expected_columns = {
        "agent_sessions": {"artifact_key", "source_refs"},
        "work_sessions": {"source_refs", "dedupe_key"},
        "decisions": {"impacted_artifacts", "impacted_goals"},
        "artifacts": {"canonical_key", "artifact_family"},
        "artifact_versions": {"readiness_payload", "gap_payload"},
    }

    for table_name, required_columns in expected_columns.items():
        actual_columns = set(Base.metadata.tables[table_name].columns.keys())
        assert required_columns <= actual_columns


def test_phase06_schema_alignment_enums_include_v1_extensions() -> None:
    assert {
        "prd",
        "tech_spec",
        "marketing_plan",
        "backlog",
        "risk_review",
        "final_report_readiness",
    } <= {item.value for item in ArtifactType}
    assert {"ready_for_finalization", "blocked"} <= {item.value for item in ArtifactStatus}
    assert {"marketing_supervisor"} <= {item.value for item in RoleSnapshotRole}


def test_phase07_schema_alignment_metadata_extensions_are_present() -> None:
    expected_columns = {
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
        "second_brain_notes": {"note_key", "note_type", "write_status", "content_markdown", "linked_moc_keys"},
        "second_brain_links": {"source_note_id", "target_note_id", "target_note_key", "link_type"},
        "state_digests": {"digest_type", "source_hash", "is_current", "supersedes_digest_id", "superseded_at"},
        "role_snapshots": {"source_refs", "source_hash", "contract_version", "is_current", "superseded_at"},
    }

    for table_name, required_columns in expected_columns.items():
        actual_columns = set(Base.metadata.tables[table_name].columns.keys())
        assert required_columns <= actual_columns


def test_phase07_schema_alignment_enums_include_memory_and_context_extensions() -> None:
    assert {"accepted", "written", "duplicate", "skipped", "superseded", "failed"} <= {
        item.value for item in KnowledgeAtomStatus
    }
    assert {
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
    } <= {item.value for item in TriggerType}
    assert {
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
    } <= {item.value for item in EventType}


def test_phase08_schema_alignment_metadata_extensions_are_present() -> None:
    expected_columns = {
        "sandbox_sessions": {"workflow_action_id", "goal_id", "workspace_path", "artifacts_path", "snapshot_path", "status_reason"},
        "sandbox_commands": {"tool_call_id", "cwd", "timeout_ms", "env_summary", "started_at", "ended_at"},
        "capability_grants": {"preset", "policy_version", "expires_at"},
        "tool_calls": {"capability_grant_id", "sandbox_session_id", "parent_tool_call_id", "input_summary", "error_summary"},
        "repo_tasks": {"target_type", "target_ref", "report_payload", "files_inspected", "diff_summary", "github_pr_url"},
        "sandbox_artifacts": {"sandbox_session_id", "sandbox_command_id", "artifact_type", "relative_path", "content_hash"},
    }

    for table_name, required_columns in expected_columns.items():
        actual_columns = set(Base.metadata.tables[table_name].columns.keys())
        assert required_columns <= actual_columns


def test_phase08_schema_alignment_enums_include_sandbox_tool_extensions() -> None:
    assert {"timed_out", "denied"} <= {item.value for item in SandboxCommandStatus}
    assert {"skipped", "denied"} <= {item.value for item in ToolCallStatus}
    assert {
        "goal_needs_repo_context",
        "goal_needs_pr_context",
        "technical_unknown_requires_prototype",
        "prototype_completed",
        "prototype_failed",
        "repo_exploration_completed",
    } <= {item.value for item in TriggerType}
    assert {
        "sandbox_session_created",
        "sandbox_snapshot_created",
        "sandbox_artifact_created",
        "repo_exploration_started",
        "repo_exploration_completed",
        "prototype_task_started",
        "prototype_task_completed",
        "github_operation_completed",
    } <= {item.value for item in EventType}


def test_phase09_schema_alignment_metrics_snapshot_extensions_are_present() -> None:
    expected_columns = {
        "metrics_snapshots": {
            "scope_type",
            "scope_id",
            "metrics",
            "dedupe_key",
            "source_hash",
            "generated_by",
            "contract_version",
            "supersedes_snapshot_id",
            "is_current",
        },
    }

    for table_name, required_columns in expected_columns.items():
        actual_columns = set(Base.metadata.tables[table_name].columns.keys())
        assert required_columns <= actual_columns


def test_phase09_schema_alignment_enums_include_metrics_export_events() -> None:
    assert {
        "metrics_snapshot_requested",
        "metrics_snapshot_created",
        "metrics_snapshot_reused",
        "metrics_snapshot_superseded",
        "metrics_snapshot_failed",
        "run_export_created",
        "run_comparison_created",
    } <= {item.value for item in EventType}


def test_phase10_schema_alignment_enums_include_finalization_extensions() -> None:
    assert {"final_report"} <= {item.value for item in ArtifactType}
    assert {
        "run_finalization_requested",
        "run_finalization_started",
        "run_finalization_completed",
        "run_finalization_failed",
        "run_finalization_skipped",
    } <= {item.value for item in EventType}
