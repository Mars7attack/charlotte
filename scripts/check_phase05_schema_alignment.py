from __future__ import annotations

import sys

import charlotte.persistence.models  # noqa: F401
from charlotte.config.settings import get_settings
from charlotte.persistence.db import Base, engine
from charlotte.persistence.schema_contract import (
    diff_against_database,
    diff_against_sqlalchemy_metadata,
    diff_prisma_schema_against_database,
    diff_sqlalchemy_metadata_against_database,
)


def main() -> int:
    settings = get_settings()
    failures: list[str] = []
    if engine.dialect.name != "postgresql":
        failures.append(
            f"DATABASE_URL must target PostgreSQL for Phase 05 runtime checks, got {engine.dialect.name!r}."
        )

    failures.extend(diff_against_sqlalchemy_metadata(Base.metadata))
    if engine.dialect.name == "postgresql":
        failures.extend(diff_against_database(engine))
        failures.extend(diff_sqlalchemy_metadata_against_database(Base.metadata, engine))
        failures.extend(
            diff_prisma_schema_against_database(
                repo_root=settings.repo_root,
                prisma_schema_path=settings.repo_root / "apps" / "dashboard" / "prisma" / "schema.prisma",
                database_url=settings.database_url,
            )
        )

    if failures:
        print("Phase 05 schema alignment check failed:")
        for failure in failures:
            print(f" - {failure}")
        return 1

    print("Phase 05 schema alignment check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
