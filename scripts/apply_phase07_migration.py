from __future__ import annotations

import re
from pathlib import Path

import psycopg

from charlotte.config.settings import get_settings


def split_sql(script: str) -> list[str]:
    statements: list[str] = []
    current: list[str] = []
    in_single_quote = False
    in_double_quote = False
    in_line_comment = False
    in_block_comment = False
    dollar_tag: str | None = None
    index = 0
    while index < len(script):
        char = script[index]
        next_char = script[index + 1] if index + 1 < len(script) else ""

        if in_line_comment:
            current.append(char)
            if char == "\n":
                in_line_comment = False
            index += 1
            continue

        if in_block_comment:
            current.append(char)
            if char == "*" and next_char == "/":
                current.append(next_char)
                in_block_comment = False
                index += 2
                continue
            index += 1
            continue

        if dollar_tag is not None:
            if script.startswith(dollar_tag, index):
                current.append(dollar_tag)
                index += len(dollar_tag)
                dollar_tag = None
                continue
            current.append(char)
            index += 1
            continue

        if not in_single_quote and not in_double_quote:
            if char == "-" and next_char == "-":
                current.extend([char, next_char])
                in_line_comment = True
                index += 2
                continue
            if char == "/" and next_char == "*":
                current.extend([char, next_char])
                in_block_comment = True
                index += 2
                continue
            if char == "$":
                match = re.match(r"\$[A-Za-z_][A-Za-z0-9_]*\$|\$\$", script[index:])
                if match is not None:
                    dollar_tag = match.group(0)
                    current.append(dollar_tag)
                    index += len(dollar_tag)
                    continue

        current.append(char)
        if char == "'" and not in_double_quote:
            if in_single_quote and next_char == "'":
                current.append(next_char)
                index += 2
                continue
            in_single_quote = not in_single_quote
        elif char == '"' and not in_single_quote:
            if in_double_quote and next_char == '"':
                current.append(next_char)
                index += 2
                continue
            in_double_quote = not in_double_quote
        elif char == ";" and not in_single_quote and not in_double_quote:
            statement = "".join(current).strip()
            if statement:
                statements.append(statement)
            current = []
        index += 1

    trailing = "".join(current).strip()
    if trailing:
        statements.append(trailing)
    return statements


def migration_directories(migrations_root: Path) -> list[Path]:
    return sorted(path for path in migrations_root.iterdir() if path.is_dir())


def _table_exists(cursor, table_name: str) -> bool:
    cursor.execute("SELECT to_regclass(%s)", (f"public.{table_name}",))
    row = cursor.fetchone()
    return bool(row and row[0])


def _column_exists(cursor, table_name: str, column_name: str) -> bool:
    cursor.execute(
        """
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = %s
          AND column_name = %s
        """,
        (table_name, column_name),
    )
    return cursor.fetchone() is not None


def _enum_value_exists(cursor, enum_name: str, enum_value: str) -> bool:
    cursor.execute(
        """
        SELECT 1
        FROM pg_type type_item
        JOIN pg_enum enum_item ON enum_item.enumtypid = type_item.oid
        WHERE type_item.typname = %s
          AND enum_item.enumlabel = %s
        """,
        (enum_name, enum_value),
    )
    return cursor.fetchone() is not None


def mark_existing_bootstrap_migrations(cursor, migration_dirs: list[Path], applied: set[str]) -> set[str]:
    checks = {
        "20260701201000_phase01_bootstrap": lambda: _table_exists(cursor, "runs"),
        "20260701223000_phase02_control_plane": lambda: _table_exists(cursor, "triggers"),
        "20260701230000_phase02_graph_checkpoints": lambda: _table_exists(cursor, "graph_checkpoints"),
        "20260702000000_phase03_domain_agents": lambda: _table_exists(cursor, "role_snapshots"),
        "20260702001000_phase03_enum_type_alignment": lambda: _table_exists(cursor, "role_snapshots"),
        "20260702110000_phase04_artifact_manager": lambda: _table_exists(cursor, "artifact_versions"),
        "20260702170000_phase05_review_discussions_arbitration": lambda: _table_exists(cursor, "discussions"),
        "20260702183000_phase06_marketing_v1_artifacts": lambda: _column_exists(cursor, "artifacts", "artifact_family"),
        "20260706110000_phase07_second_brain_context_compression": lambda: _table_exists(cursor, "second_brain_notes"),
        "20260706160000_phase08_local_sandbox_tools_repo_prototypes": lambda: _table_exists(cursor, "repo_tasks"),
        "20260707100000_phase09_dashboard_metrics_exports_run_comparison": lambda: _column_exists(cursor, "metrics_snapshots", "source_hash"),
        "20260708100000_phase10_final_report_validation_finalization": lambda: _enum_value_exists(cursor, "ArtifactType", "final_report"),
    }
    updated = set(applied)
    for migration_dir in migration_dirs:
        if migration_dir.name in updated:
            continue
        checker = checks.get(migration_dir.name)
        if checker is None or not checker():
            continue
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
