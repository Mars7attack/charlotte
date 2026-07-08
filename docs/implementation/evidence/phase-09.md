# Phase 09 Evidence - Dashboard Metrics, Exports, Run Comparison

## Scope

Phase 09 implements the reporting layer over the observable Charlotte pipeline:

- deterministic Metrics Collector from PostgreSQL-backed domain tables;
- current and historical `metrics_snapshots` by run and by scope;
- bounded JSON exports for metrics, timeline, decisions, Second Brain candidates and artifact bundle manifests;
- API endpoints for metrics, snapshots, recalculation, exports, overview and run comparison;
- dashboard surfaces for the dense runs cockpit, run metrics cockpit and simple run comparison;
- Prisma canonical schema, SQLAlchemy mirror and Phase 09 schema-alignment checks;
- graph integration so control-plane runs materialize Phase 09 snapshots instead of the older inline snapshot payload.

Phase 08 was treated as implemented and available.

## Files changed

Primary Phase 09 files:

- `apps/dashboard/prisma/schema.prisma`
- `apps/dashboard/prisma/migrations/20260707100000_phase09_dashboard_metrics_exports_run_comparison/migration.sql`
- `scripts/apply_phase09_migration.py`
- `scripts/check_phase09_schema_alignment.py`
- `scripts/apply_phase07_migration.py`
- `package.json`
- `apps/orchestrator/charlotte/persistence/models.py`
- `apps/orchestrator/charlotte/persistence/schema_contract.py`
- `apps/orchestrator/charlotte/metrics/*`
- `apps/orchestrator/charlotte/api/routes_runs.py`
- `apps/orchestrator/charlotte/graph/nodes.py`
- `apps/orchestrator/charlotte/llm/openrouter.py`
- `apps/dashboard/lib/queries.ts`
- `apps/dashboard/app/runs/runs-page-view.tsx`
- `apps/dashboard/app/runs/[runId]/run-detail-page-view.tsx`
- `apps/dashboard/app/runs/[runId]/metrics/page.tsx`
- `apps/dashboard/app/runs/compare/page.tsx`
- `packages/config/observability.yaml`
- `packages/config/dashboard.yaml`
- `packages/shared-schemas/json-schema/metrics.schema.json`
- `packages/shared-schemas/json-schema/metrics_report.schema.json`
- `packages/shared-schemas/json-schema/timeline_export.schema.json`
- `packages/shared-schemas/json-schema/run_comparison.schema.json`
- `packages/shared-schemas/json-schema/second_brain_candidates.schema.json`
- `packages/shared-schemas/json-schema/artifact_bundle_manifest.schema.json`
- `packages/shared-schemas/json-schema/decision_log_export.schema.json`
- `apps/orchestrator/tests/test_phase09_metrics.py`
- `apps/orchestrator/tests/test_openrouter_client.py`
- `apps/orchestrator/tests/test_routes_runs.py`
- `apps/orchestrator/tests/test_schema_alignment.py`
- `apps/dashboard/test/runs-page-view.test.tsx`
- `apps/dashboard/test/run-detail-page-view.test.tsx`
- `apps/dashboard/test/metrics-page.test.tsx`
- `apps/dashboard/test/compare-page.test.tsx`

## Commands

Checks run during implementation:

```bash
npm run db:generate
npm run db:validate
PYTHONPATH=apps/orchestrator uv run --project apps/orchestrator pytest apps/orchestrator/tests/test_schema_alignment.py -q
PYTHONPATH=apps/orchestrator uv run --project apps/orchestrator pytest apps/orchestrator/tests/test_phase09_metrics.py -q
PYTHONPATH=apps/orchestrator uv run --project apps/orchestrator pytest apps/orchestrator/tests/test_routes_runs.py apps/orchestrator/tests/test_phase09_metrics.py -q
PYTHONPATH=apps/orchestrator uv run --project apps/orchestrator pytest apps/orchestrator/tests/test_openrouter_client.py apps/orchestrator/tests/test_model_router.py -q
npm run test --workspace dashboard -- runs-page-view run-detail-page-view metrics-page compare-page
npm run test --workspace dashboard
npm run lint --workspace dashboard
npm run build --workspace dashboard
npm test
npm run db:migrate
npm run schema:check
docker info --format '{{.ServerVersion}}'
```

## Checks passed

- Prisma schema validation passed.
- Prisma client generation passed.
- Dashboard targeted Vitest checks passed.
- Dashboard full Vitest suite passed: 15 files, 16 tests.
- Orchestrator full Pytest suite passed: 95 tests.
- Standard repo test command passed: `npm test`.
- Dashboard ESLint passed.
- Dashboard production build passed and included `/runs/[runId]/metrics` and `/runs/compare`.
- Phase 09 unit/API/schema tests passed through the full test suite.
- Post-review targeted graph/routes/Phase 09 tests passed: 22 tests.

## Checks blocked

- Browser screenshot QA was not run. Dashboard SSR was validated with live HTTP requests against the local Next server.

## Live validation

Live validation on 2026-07-07:

- Docker Desktop was started locally and `charlotte-postgres` / `charlotte-redis` reached healthy state.
- `npm run db:migrate` applied the Phase 09 migration to the live database.
- Re-running `npm run db:migrate` was idempotent.
- `npm run schema:check` passed against Prisma, SQLAlchemy metadata and live PostgreSQL.
- Orchestrator health passed with database, Redis and local Second Brain checks.
- Dashboard dev server rendered `/runs`, `/runs/[runId]/metrics` and `/runs/compare` against live data.

Live run:

- Run id: `5d67a3fd-df7c-4d9b-8e51-60fdb427ce14`
- Title: `Phase 09 live GPT-OSS120B validation`
- Runtime override: `run.config.models.*.primary=openai/gpt-oss-120b`, fallback disabled.
- Verified persisted model call:
  - provider: `openrouter`
  - model: `openai/gpt-oss-120b`
  - fallback_used: `false`
  - input_tokens: `1929`
  - output_tokens: `611`
  - cost_estimate: `0.00065595`
  - latency_ms: `1854`
- The first Project Director call succeeded through the Model Router.
- The run created child goals, triggers and pending work-session actions.
- A subsequent `product_supervisor` GPT-OSS120B call stayed blocked while reading the OpenRouter HTTP response body. The dispatch was manually interrupted to avoid leaving an active process blocked indefinitely.
- Resulting run status: `running`, quality signal `blocked`, with two required child goals blocked.

Follow-up investigation and fix:

- Cause: `httpx.Client(timeout=timeout_seconds)` was only a per-phase socket timeout, not a hard wall-clock budget for the whole OpenRouter response. A provider response that stayed open while dribbling body chunks could keep a worker occupied beyond the route budget.
- Fix: `OpenRouterClient` now reads OpenRouter responses through an explicit stream loop with a Charlotte-side deadline. If the body exceeds `timeout_seconds`, the provider raises `OpenRouterProviderError` with `error_type=OpenRouterTimeout`, allowing the Model Router to persist a failed model call and continue fallback/error handling instead of blocking indefinitely.
- Regression test: `test_openrouter_client_enforces_total_deadline_for_chunked_response` simulates a chunked response crossing the deadline without sleeping.
- Live direct GPT-OSS120B validation after the fix succeeded through OpenRouter with model `openai/gpt-oss-120b`, latency `2520 ms`, input tokens `76`, output tokens `40`.
- Re-dispatching the pending product work-session action completed instead of blocking:
  - action id: `23fe06c2-1064-400c-89ca-afaa3d4e5ada`
  - work session id: `dcb556c3-c618-4dc3-9a50-9bdcdde3e1c5`
  - status: `completed`
  - duration: `84742 ms`
  - model calls added: `4`
  - all model calls used provider `openrouter`, model `openai/gpt-oss-120b`, fallback disabled.
- New current snapshot after re-dispatch: `3ff99cd1-251b-450a-9137-f7bf6aa5645e`.
- Updated metrics report now references snapshot `3ff99cd1-251b-450a-9137-f7bf6aa5645e`.

Live Phase 09 observability evidence:

- Recalculate snapshot endpoint first created snapshot `6426be52-a47b-4b66-9a19-d5ee46103b5c`.
- Re-running recalculation returned `action=reused` with the same `source_hash`.
- After the OpenRouter timeout fix and product work-session completion, recalculation superseded the old snapshot with `3ff99cd1-251b-450a-9137-f7bf6aa5645e`.
- Metrics API reported:
  - model_call_count: `5`
  - by_model: `openai/gpt-oss-120b: 5`
  - total_tokens: `21334`
  - goals_blocked: `1`
  - goals_validated: `1`
  - quality_signal: `blocked`
- `metrics_report.json` referenced snapshot `3ff99cd1-251b-450a-9137-f7bf6aa5645e`.
- `metrics_report.json` keeps numeric token counters visible while retaining secret-field redaction.
- `timeline_export.json` exported `25` events.
- `decision_log.json` exported a valid empty decision log.
- `run_comparison` produced `14` rows comparing the Phase 09 run with Phase 08 run `6f1c2040-c0a4-4018-a74d-8959cf6fd89c`.
- Dashboard `/runs/[runId]/metrics` rendered the current snapshot, model metrics, export links and blocked quality signal.
- Dashboard export links now point to the FastAPI export URLs, not to missing Next routes.

## Dashboard evidence

Dashboard evidence available from build/test:

- `/runs` renders a dense cockpit with status, mode, cost, tokens, duration, goal status, quality signal, stop reason and last activity.
- `/runs/[runId]` exposes metrics snapshot status and export links alongside the existing control-plane cockpit.
- `/runs/[runId]/metrics` renders current metrics, snapshot history, export/download entry points and Phase 07/08 reporting sections.
- `/runs/compare` renders a simple side-by-side comparison for multiple runs.
- Production build includes all Phase 09 dashboard routes plus the existing Phase 07/08 routes.

## API and export evidence

Observable API surface added or verified:

- `GET /runs/{run_id}/overview`
- `GET /runs/{run_id}/metrics`
- `GET /runs/{run_id}/metrics/snapshots`
- `POST /runs/{run_id}/metrics/snapshots/recalculate`
- `GET /runs/{run_id}/exports/metrics-report`
- `GET /runs/{run_id}/exports/timeline`
- `GET /runs/{run_id}/exports/decision-log`
- `GET /runs/{run_id}/exports/second-brain-candidates`
- `GET /runs/{run_id}/exports/artifact-bundle-manifest`
- `GET /runs/compare?run_ids=...`

Exports are deterministic JSON payloads with bounded rows and redacted payload previews. Timeline, decision log and candidate exports expose truncation warnings when the limit is reached.

## Instrumentation evidence

Persisted observability added or verified:

- `metrics_snapshots` now tracks scope type/id, metric payload, source hash, dedupe key, generator, contract version, supersession and current-state markers.
- Snapshot materialization is idempotent for unchanged source data and supersedes current snapshots when source data changes.
- Snapshot recalculation uses a run-level database lock before deciding whether to reuse or supersede a current snapshot.
- Metrics source hashing excludes prior metrics snapshots and audit-only metric events, which prevents self-churn.
- Graph completion now materializes metrics through the Phase 09 collector.
- New event types cover metrics snapshot requests, creation, reuse, supersession, failure, export creation and comparison creation.
- Metrics cover cost, tokens, latency, model calls, tool calls, sandbox usage, discussions, rounds, goals, contradictions, decisions, artifacts, Second Brain and context compression.

## Review evidence

An implementation review initially requested changes on scoped metric coverage, export bounding, dashboard comparison fallback, schema uniqueness drift and recalculation concurrency. The implementation was updated to:

- compute real scoped aggregates for agent, goal, work session, artifact, discussion, sandbox, tool, model, Second Brain and context scopes;
- bound export rows globally;
- make dashboard comparison work from current snapshots with relation-based fallback;
- align Prisma, SQLAlchemy and migration uniqueness semantics;
- lock the run row during snapshot recalculation.

A follow-up review requested three additional fixes. The implementation was updated to:

- derive dashboard comparison fallback `contradiction_count` and `quality_signal` from loaded review, decision, discussion, model, tool, sandbox and goal data instead of hardcoded fallback values;
- stop mutating metrics snapshot payloads after idempotent graph materialization, so reused snapshots stay reproducible;
- redact and bound every `metrics_report.json` section, with explicit warnings for truncated metric sections.

## Debts

- Full control-plane convergence is still not complete in this live run because the CTO work-session action remains pending and the global run is still `running`.
- GPT-OSS120B through OpenRouter remains content-variable: some live responses returned `None` or minimal schema payloads, even though transport, persistence and metrics completed correctly.
- Browser screenshot QA should still be run if visual proof is required.
- The comparison is intentionally V1/simple. It compares deterministic metrics and quality signals, not semantic artifact quality.
