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
from scripts.check_phase08_schema_alignment import (
    diff_phase08_against_database,
    diff_phase08_against_sqlalchemy_metadata,
)


PHASE09_EXPECTED_COLUMNS: dict[str, set[str]] = {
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

PHASE09_EXPECTED_ENUMS: dict[str, set[str]] = {
    "EventType": {
        "metrics_snapshot_requested",
        "metrics_snapshot_created",
        "metrics_snapshot_reused",
        "metrics_snapshot_superseded",
        "metrics_snapshot_failed",
        "run_export_created",
        "run_comparison_created",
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


def diff_phase09_against_sqlalchemy_metadata(metadata: Any) -> list[str]:
    tables = _metadata_tables(metadata)
    failures: list[str] = []
    for table_name, expected_columns in PHASE09_EXPECTED_COLUMNS.items():
        table = tables.get(table_name)
        if table is None:
            failures.append(f"Missing Phase 09 SQLAlchemy mirror table: {table_name}")
            continue
        actual_columns = {column.name for column in table.columns}
        for column_name in sorted(expected_columns - actual_columns):
            failures.append(f"Missing Phase 09 SQLAlchemy mirror column: {table_name}.{column_name}")

    actual_enums = {"EventType": _enum_values(models.EventType)}
    for enum_name, expected_values in PHASE09_EXPECTED_ENUMS.items():
        for value in sorted(expected_values - actual_enums[enum_name]):
            failures.append(f"Missing Phase 09 SQLAlchemy enum value: {enum_name}.{value}")
    return failures


def diff_phase09_against_database(engine: Engine) -> list[str]:
    inspector = inspect(engine)
    failures: list[str] = []
    for table_name, expected_columns in PHASE09_EXPECTED_COLUMNS.items():
        if table_name not in inspector.get_table_names():
            failures.append(f"Missing Phase 09 PostgreSQL table: {table_name}")
            continue
        database_columns = {column["name"] for column in inspector.get_columns(table_name)}
        for column_name in sorted(expected_columns - database_columns):
            failures.append(f"Missing Phase 09 PostgreSQL column: {table_name}.{column_name}")

    if hasattr(inspector, "get_enums"):
        database_enums = {item["name"]: set(item.get("labels", [])) for item in inspector.get_enums()}
        for enum_name, expected_values in PHASE09_EXPECTED_ENUMS.items():
            actual_values = database_enums.get(enum_name)
            if actual_values is None:
                failures.append(f"Missing Phase 09 PostgreSQL enum: {enum_name}")
                continue
            for value in sorted(expected_values - actual_values):
                failures.append(f"Missing Phase 09 PostgreSQL enum value: {enum_name}.{value}")
    return failures


def main() -> int:
    settings = get_settings()
    failures: list[str] = []
    if engine.dialect.name != "postgresql":
        failures.append(f"DATABASE_URL must target PostgreSQL for Phase 09 runtime checks, got {engine.dialect.name!r}.")

    failures.extend(diff_against_sqlalchemy_metadata(Base.metadata))
    failures.extend(diff_phase07_against_sqlalchemy_metadata(Base.metadata))
    failures.extend(diff_phase08_against_sqlalchemy_metadata(Base.metadata))
    failures.extend(diff_phase09_against_sqlalchemy_metadata(Base.metadata))
    if engine.dialect.name == "postgresql":
        failures.extend(diff_against_database(engine))
        failures.extend(diff_phase07_against_database(engine))
        failures.extend(diff_phase08_against_database(engine))
        failures.extend(diff_phase09_against_database(engine))
        failures.extend(diff_sqlalchemy_metadata_against_database(Base.metadata, engine))
        failures.extend(
            diff_prisma_schema_against_database(
                repo_root=settings.repo_root,
                prisma_schema_path=settings.repo_root / "apps" / "dashboard" / "prisma" / "schema.prisma",
                database_url=settings.database_url,
            )
        )

    if failures:
        print("Phase 09 schema alignment check failed:")
        for failure in failures:
            print(f" - {failure}")
        return 1

    print("Phase 09 schema alignment check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
