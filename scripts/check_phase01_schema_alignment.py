from __future__ import annotations

import sys

import charlotte.persistence.models  # noqa: F401
from charlotte.persistence.db import Base, engine
from charlotte.persistence.schema_contract import diff_against_database, diff_against_sqlalchemy_metadata


def main() -> int:
    failures: list[str] = []
    if engine.dialect.name != "postgresql":
        failures.append(
            f"DATABASE_URL must target PostgreSQL for Phase 01 runtime checks, got {engine.dialect.name!r}."
        )

    failures.extend(diff_against_sqlalchemy_metadata(Base.metadata))
    if engine.dialect.name == "postgresql":
        failures.extend(diff_against_database(engine))

    if failures:
        print("Phase 01 schema alignment check failed:")
        for failure in failures:
            print(f" - {failure}")
        return 1

    print("Phase 01 schema alignment check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
