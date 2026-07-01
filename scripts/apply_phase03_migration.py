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


def migration_directories(migrations_root: Path) -> list[Path]:
    return sorted(path for path in migrations_root.iterdir() if path.is_dir())


def mark_existing_bootstrap_migrations(cursor, migration_dirs: list[Path], applied: set[str]) -> set[str]:
    sentinels = {
        "20260701201000_phase01_bootstrap": "runs",
        "20260701223000_phase02_control_plane": "triggers",
        "20260701230000_phase02_graph_checkpoints": "graph_checkpoints",
    }
    updated = set(applied)
    for migration_dir in migration_dirs:
        if migration_dir.name in updated:
            continue
        sentinel = sentinels.get(migration_dir.name)
        if sentinel is None:
            continue
        cursor.execute("SELECT to_regclass(%s)", (f"public.{sentinel}",))
        row = cursor.fetchone()
        if row and row[0]:
            cursor.execute(
                'INSERT INTO "_charlotte_applied_migrations" (name) VALUES (%s) ON CONFLICT (name) DO NOTHING',
                (migration_dir.name,),
            )
            updated.add(migration_dir.name)
    return updated


def main() -> int:
    settings = get_settings()
    migrations_root = settings.repo_root / "apps" / "dashboard" / "prisma" / "migrations"
    migration_dirs = migration_directories(migrations_root)
    if not migration_dirs:
        raise RuntimeError("No Prisma migration directory found.")

    with psycopg.connect(settings.psycopg_database_url) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS "_charlotte_applied_migrations" (
                  name TEXT PRIMARY KEY,
                  applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
                """
            )
            cursor.execute('SELECT name FROM "_charlotte_applied_migrations"')
            applied = {row[0] for row in cursor.fetchall()}
            applied = mark_existing_bootstrap_migrations(cursor, migration_dirs, applied)

            for migration_dir in migration_dirs:
                migration_name = migration_dir.name
                if migration_name in applied:
                    continue

                migration_file = migration_dir / "migration.sql"
                sql_script = migration_file.read_text(encoding="utf-8")
                for statement in split_sql(sql_script):
                    cursor.execute(statement)
                cursor.execute(
                    'INSERT INTO "_charlotte_applied_migrations" (name) VALUES (%s)',
                    (migration_name,),
                )
                print(f"Applied Prisma migration: {migration_file.relative_to(settings.repo_root)}")
        connection.commit()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
