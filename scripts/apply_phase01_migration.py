from __future__ import annotations

from pathlib import Path

import psycopg

from charlotte.config.settings import get_settings


def split_sql(script: str) -> list[str]:
    statements: list[str] = []
    current: list[str] = []
    for line in script.splitlines():
        current.append(line)
        if line.strip().endswith(";"):
            statement = "\n".join(current).strip()
            if statement:
                statements.append(statement)
            current = []
    trailing = "\n".join(current).strip()
    if trailing:
        statements.append(trailing)
    return statements


def main() -> int:
    settings = get_settings()
    migrations_root = settings.repo_root / "apps" / "dashboard" / "prisma" / "migrations"
    migration_dirs = sorted(path for path in migrations_root.iterdir() if path.is_dir())
    if not migration_dirs:
        raise RuntimeError("No Prisma migration directory found for Phase 01.")

    migration_file = migration_dirs[-1] / "migration.sql"
    sql_script = migration_file.read_text(encoding="utf-8")

    with psycopg.connect(settings.psycopg_database_url) as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT to_regclass('public.runs')")
            runs_table = cursor.fetchone()
            if runs_table and runs_table[0]:
                print(f"Phase 01 migration already applied: {migration_file.relative_to(settings.repo_root)}")
                return 0

            for statement in split_sql(sql_script):
                cursor.execute(statement)
        connection.commit()

    print(f"Applied Phase 01 migration: {migration_file.relative_to(settings.repo_root)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
