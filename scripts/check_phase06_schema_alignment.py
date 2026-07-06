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


PHASE06_EXPECTED_COLUMNS: dict[str, set[str]] = {
    "agent_sessions": {"artifact_key", "source_refs"},
    "work_sessions": {"source_refs", "dedupe_key"},
    "decisions": {"impacted_artifacts", "impacted_goals"},
    "artifacts": {"canonical_key", "artifact_family"},
    "artifact_versions": {"readiness_payload", "gap_payload"},
}

PHASE06_EXPECTED_ENUMS: dict[str, set[str]] = {
    "ArtifactType": {
        "prd",
        "tech_spec",
        "marketing_plan",
        "backlog",
        "risk_review",
        "final_report_readiness",
    },
    "ArtifactStatus": {"ready_for_finalization", "blocked"},
    "RoleSnapshotRole": {"marketing_supervisor"},
}


def _metadata_tables(metadata: Any) -> dict[str, Table]:
    if hasattr(metadata, "tables"):
        return dict(metadata.tables)
    if isinstance(metadata, Iterable):
        return {table.name: table for table in metadata if isinstance(table, Table)}
    raise TypeError(f"Unsupported metadata object: {type(metadata)!r}")


def _enum_values(enum_cls: type[Enum]) -> set[str]:
    return {str(item.value) for item in enum_cls}


def diff_phase06_against_sqlalchemy_metadata(metadata: Any) -> list[str]:
    tables = _metadata_tables(metadata)
    failures: list[str] = []

    for table_name, expected_columns in PHASE06_EXPECTED_COLUMNS.items():
        table = tables.get(table_name)
        if table is None:
            failures.append(f"Missing Phase 06 SQLAlchemy mirror table: {table_name}")
            continue
        actual_columns = {column.name for column in table.columns}
        for column_name in sorted(expected_columns - actual_columns):
            failures.append(f"Missing Phase 06 SQLAlchemy mirror column: {table_name}.{column_name}")

    actual_enums = {
        "ArtifactType": _enum_values(models.ArtifactType),
        "ArtifactStatus": _enum_values(models.ArtifactStatus),
        "RoleSnapshotRole": _enum_values(models.RoleSnapshotRole),
    }
    for enum_name, expected_values in PHASE06_EXPECTED_ENUMS.items():
        for value in sorted(expected_values - actual_enums[enum_name]):
            failures.append(f"Missing Phase 06 SQLAlchemy enum value: {enum_name}.{value}")

    return failures


def diff_phase06_against_database(engine: Engine) -> list[str]:
    inspector = inspect(engine)
    failures: list[str] = []

    for table_name, expected_columns in PHASE06_EXPECTED_COLUMNS.items():
        database_columns = {column["name"] for column in inspector.get_columns(table_name)}
        for column_name in sorted(expected_columns - database_columns):
            failures.append(f"Missing Phase 06 PostgreSQL column: {table_name}.{column_name}")

    if hasattr(inspector, "get_enums"):
        database_enums = {item["name"]: set(item.get("labels", [])) for item in inspector.get_enums()}
        for enum_name, expected_values in PHASE06_EXPECTED_ENUMS.items():
            actual_values = database_enums.get(enum_name)
            if actual_values is None:
                failures.append(f"Missing Phase 06 PostgreSQL enum: {enum_name}")
                continue
            for value in sorted(expected_values - actual_values):
                failures.append(f"Missing Phase 06 PostgreSQL enum value: {enum_name}.{value}")

    return failures


def main() -> int:
    settings = get_settings()
    failures: list[str] = []
    if engine.dialect.name != "postgresql":
        failures.append(
            f"DATABASE_URL must target PostgreSQL for Phase 06 runtime checks, got {engine.dialect.name!r}."
        )

    failures.extend(diff_against_sqlalchemy_metadata(Base.metadata))
    failures.extend(diff_phase06_against_sqlalchemy_metadata(Base.metadata))
    if engine.dialect.name == "postgresql":
        failures.extend(diff_against_database(engine))
        failures.extend(diff_phase06_against_database(engine))
        failures.extend(diff_sqlalchemy_metadata_against_database(Base.metadata, engine))
        failures.extend(
            diff_prisma_schema_against_database(
                repo_root=settings.repo_root,
                prisma_schema_path=settings.repo_root / "apps" / "dashboard" / "prisma" / "schema.prisma",
                database_url=settings.database_url,
            )
        )

    if failures:
        print("Phase 06 schema alignment check failed:")
        for failure in failures:
            print(f" - {failure}")
        return 1

    print("Phase 06 schema alignment check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
