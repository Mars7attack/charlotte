from __future__ import annotations

from charlotte.persistence.db import Base, engine
from charlotte.persistence.models import ArtifactStatus, ArtifactType, RoleSnapshotRole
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
