# Phase 10 Evidence

Date: 2026-07-08

## Implemented Proof

- Validation Manager evaluates run readiness for finalization with explicit statuses: `not_ready`, `needs_review`, `needs_arbitration`, `blocked`, `ready_with_gaps`, `ready`, `finalized`, `failed`.
- `run_finalization` is executed through the existing workflow-action dispatcher, not directly from the API route.
- `07_final_report.md` is generated as a V1 artifact from persisted Charlotte sources only.
- Finalization writes dedicated events: `run_finalization_requested`, `run_finalization_started`, `run_finalization_completed`, `run_finalization_failed`, `run_finalization_skipped`.
- Final metrics snapshots include `finalization_metrics`.
- Final exports are exposed: artifact bundle, metrics CSV, run JSON, plus the existing metrics/timeline/decision/Second Brain exports.
- Dashboard cockpit exposes validation/finalization status, final report access, and final export links.

## Checks Run

```bash
PYTHONPATH=apps/orchestrator uv run --project apps/orchestrator pytest apps/orchestrator/tests/test_phase10_finalization.py apps/orchestrator/tests/test_goal_engine.py apps/orchestrator/tests/test_control_plane.py -q
```

Result: `15 passed, 1 warning`.

```bash
PYTHONPATH=apps/orchestrator uv run --project apps/orchestrator pytest apps/orchestrator/tests/test_graph.py -q
```

Result: `9 passed, 1 warning`.

```bash
npm run db:validate
```

Result: Prisma schema valid.

```bash
npm run test
```

Result: dashboard `16 passed`; orchestrator `98 passed, 1 warning`.

## Check Blocked By Local Infra

```bash
npm run schema:check
```

Result: blocked by PostgreSQL connection refusal on `127.0.0.1:55432`.

This did not reach a schema-diff failure; it failed before database introspection because the configured PostgreSQL service was unavailable.

## Review Fixes Applied

- Final report source hashing strips volatile `generated_at` fields so repeated source resolution is stable when persisted run data is unchanged.
- `all_required_goals_validated` trigger dedupe now includes Validation Manager source hash, allowing finalization to retrigger after readiness changes.
- Phase 10 indexes are declared in Prisma as canonical schema, mirrored in SQLAlchemy, and present in the migration.
