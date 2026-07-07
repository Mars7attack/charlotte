# Phase 08 Evidence - Local Sandbox, Tools, Repo, Prototypes

## Scope

Phase 08 implements the executable tool layer for Charlotte:

- LocalSandboxProvider as the active V1 sandbox provider.
- Capability policy, capability grants, tool registry and observable tool executor.
- Local repo exploration, bounded Git/GitHub helpers, and prototype task execution.
- Additive Prisma schema, SQLAlchemy mirror and Phase 08 schema drift check.
- Control-plane triggers/actions for repo exploration, prototype tasks and observable research tasks.
- API and dashboard cockpit for sandboxes, commands, artifacts, tool calls, grants and repo tasks.

`docs/implementation/evidence/phase-07.md` was not present when this phase started.

## Files changed

Primary Phase 08 files:

- `apps/dashboard/prisma/schema.prisma`
- `apps/dashboard/prisma/migrations/20260706160000_phase08_local_sandbox_tools_repo_prototypes/migration.sql`
- `scripts/apply_phase08_migration.py`
- `scripts/check_phase08_schema_alignment.py`
- `scripts/apply_phase07_migration.py`
- `package.json`
- `apps/orchestrator/charlotte/persistence/models.py`
- `apps/orchestrator/charlotte/persistence/schema_contract.py`
- `apps/orchestrator/charlotte/config/settings.py`
- `apps/orchestrator/charlotte/sandbox/providers/base.py`
- `apps/orchestrator/charlotte/sandbox/providers/local.py`
- `apps/orchestrator/charlotte/sandbox/manager.py`
- `apps/orchestrator/charlotte/sandbox/artifacts.py`
- `apps/orchestrator/charlotte/sandbox/snapshots.py`
- `apps/orchestrator/charlotte/sandbox/capabilities.py`
- `apps/orchestrator/charlotte/sandbox/policy.py`
- `apps/orchestrator/charlotte/tools/*`
- `apps/orchestrator/charlotte/repo/*`
- `apps/orchestrator/charlotte/github/*`
- `apps/orchestrator/charlotte/prototypes/*`
- `apps/orchestrator/charlotte/control_plane/actions.py`
- `apps/orchestrator/charlotte/control_plane/coordinator.py`
- `apps/orchestrator/charlotte/control_plane/dispatcher.py`
- `apps/orchestrator/charlotte/goals/triggers.py`
- `apps/orchestrator/charlotte/api/routes_runs.py`
- `apps/orchestrator/charlotte/workers/jobs.py`
- `apps/dashboard/lib/queries.ts`
- `apps/dashboard/app/runs/[runId]/run-detail-page-view.tsx`
- `apps/dashboard/app/runs/[runId]/sandboxes/page.tsx`
- `packages/config/autonomy.yaml`
- `packages/config/capabilities.yaml`
- `packages/config/sandbox.yaml`
- `packages/config/triggers.yaml`
- `packages/shared-schemas/json-schema/repo_exploration_report.schema.json`
- `packages/shared-schemas/json-schema/prototype_report.schema.json`
- `packages/shared-schemas/json-schema/sandbox_artifact_manifest.schema.json`
- `apps/orchestrator/tests/test_sandbox.py`
- `apps/orchestrator/tests/test_phase08_tools.py`
- `apps/orchestrator/tests/test_routes_runs.py`
- `apps/orchestrator/tests/test_schema_alignment.py`
- `apps/dashboard/test/run-detail-page-view.test.tsx`
- `apps/dashboard/test/sandboxes-page.test.tsx`

The worktree already contained Phase 07 changes before Phase 08. They were not reverted.

## Commands

Checks run during implementation:

```bash
npm run db:validate
npm run db:generate
npm run db:migrate
npm run schema:check
npm run test --workspace dashboard -- run-detail-page-view
npm run test --workspace dashboard
PYTHONPATH=apps/orchestrator uv run --project apps/orchestrator pytest apps/orchestrator/tests/test_phase08_tools.py
PYTHONPATH=apps/orchestrator uv run --project apps/orchestrator pytest apps/orchestrator/tests/test_sandbox.py apps/orchestrator/tests/test_phase08_tools.py
PYTHONPATH=apps/orchestrator uv run --project apps/orchestrator pytest apps/orchestrator/tests/test_routes_runs.py apps/orchestrator/tests/test_phase08_tools.py
PYTHONPATH=apps/orchestrator uv run --project apps/orchestrator pytest apps/orchestrator/tests
PYTHONPATH=apps/orchestrator uv run --project apps/orchestrator pytest apps/orchestrator/tests/test_graph.py -q
npm run test --workspace dashboard -- sandboxes-page run-detail-page-view
npm test
npm run lint --workspace dashboard
npm run build --workspace dashboard
```

Manual live validation commands:

```bash
docker compose -f infra/docker-compose.yml up -d postgres redis
npm run db:migrate
npm run schema:check
npm run dev:orchestrator
npm run dev:dashboard
curl -X POST http://127.0.0.1:8000/runs ...
curl -X POST http://127.0.0.1:8000/runs/{run_id}/goals ...
PYTHONPATH=apps/orchestrator uv run --project apps/orchestrator python -c '... patch run.config models override ...'
npm run dev:worker
PYTHONPATH=apps/orchestrator uv run --project apps/orchestrator python - <<'PY'
# direct ModelRouter GPT-OSS candidate smoke
PY
PYTHONPATH=apps/orchestrator uv run --project apps/orchestrator python - <<'PY'
# direct ActionDispatcher dispatch for repo_exploration and prototype_task
PY
curl http://127.0.0.1:8000/runs/{run_id}
curl http://127.0.0.1:8000/runs/{run_id}/timeline
curl http://127.0.0.1:8000/runs/{run_id}/tool-calls
curl http://127.0.0.1:8000/runs/{run_id}/capability-grants
curl http://127.0.0.1:8000/runs/{run_id}/repo-tasks
curl http://127.0.0.1:8000/runs/{run_id}/sandboxes
curl http://127.0.0.1:3000/runs/{run_id}/sandboxes
```

## Checks passed

- Prisma schema validation passed.
- Prisma client generation passed.
- Phase 08 migration applied locally.
- Phase 08 migration was re-run successfully as an idempotence smoke.
- Phase 08 schema alignment check passed against Prisma, SQLAlchemy metadata and local DB.
- Dashboard Vitest suite passed: 13 files, 13 tests.
- Orchestrator pytest suite passed: 86 tests.
- Worker/checkpoint tests passed after time-limit fix: `9 passed`.
- Standard repo test command passed: `npm test`.
- Dashboard ESLint passed.
- Dashboard production build passed and included `/runs/[runId]/sandboxes`.

## Checks skipped

- Manual OpenRouter real-provider validation was not run in this implementation pass. It requires starting Postgres, Redis, orchestrator, worker and dashboard services with live OpenRouter credentials. The validation command sequence remains documented in the Phase 08 plan.
- Browser screenshot QA of the dashboard cockpit was not run. The page was covered by Vitest and Next production build, but not visually inspected in-browser.
- GitHub API write flows were implemented with server-side policy and dry-run/no-token behavior, but no real GitHub write was executed. Dangerous writes remain blocked by policy and should be validated with API mocks or a disposable repo before enabling real write credentials.

## Run ids

Live validation ids:

- Failed free-route smoke run: `bcf41cdc-ac50-4e6c-b6ee-8ddf5c07e3b4`
- Successful Phase 08 GPT-OSS 120B run: `6f1c2040-c0a4-4018-a74d-8959cf6fd89c`
- Direct successful GPT-OSS ModelRouter model call: `7c11d350-fd7e-401d-8fde-d1b869b26bf9`
- Ordered secondary full-pipeline test run: `65caa08f-e873-44a0-9146-e2c80d7b9bde`

## Dashboard evidence

Dashboard evidence available from build/test:

- Run detail page exposes sandbox/tool metrics and a link to the sandbox cockpit.
- `/runs/[runId]/sandboxes` compiled in the production Next build.
- The cockpit query returns sandboxes, commands, artifacts, tool calls, capability grants and repo tasks.
- Dashboard tests render the updated run detail fixture with sandbox artifacts, grants and repo tasks.
- Dashboard tests render the `/runs/[runId]/sandboxes` cockpit with commands, artifacts, grants, repo tasks and tool calls.
- Live dashboard SSR on `/runs/6f1c2040-c0a4-4018-a74d-8959cf6fd89c/sandboxes` rendered:
  `Sandbox Cockpit`, `Capability Grants`, `Repo Tasks`, `Tool Calls`, `prototype.run`, `prototype-result.txt`, and `charlotte prototype ok`.

## OpenRouter evidence

Live OpenRouter evidence was produced.

- First attempt with `openai/gpt-oss-120b:free` through the full run failed upstream with `HTTP 429` on OpenRouter; the failure was observable as `stop_reason=openrouter_error` on run `bcf41cdc-ac50-4e6c-b6ee-8ddf5c07e3b4`.
- Direct `ModelRouter` smoke succeeded on `openai/gpt-oss-120b` with response model `openai/gpt-oss-120b`.
- Run `6f1c2040-c0a4-4018-a74d-8959cf6fd89c` completed a real `project_director` OpenRouter call through `ModelRouter` with:
  - `chosen_model=openai/gpt-oss-120b`
  - `fallback_used=false`
  - `input_tokens=1983`
  - `output_tokens=445`
  - `latency_ms=13716`
  - `response_cost=0.0002104`
- Run `6f1c2040-c0a4-4018-a74d-8959cf6fd89c` later reached terminal state with:
  - `status=completed`
  - `stop_reason=actions_drained`
  - all required goals terminal, including product, CTO, marketing, artifact generation and readiness goals
  - `tool_call_count=50`
  - `artifact_count=11`
  - `artifact_version_count=11`
  - `review_count=14`

Static guardrail preserved:

- Phase 08 implementation does not add direct OpenRouter calls.
- Prototype decisions remain outside direct LLM calls; any future LLM decision path must continue through the Model Router.

## Instrumentation evidence

Persisted observability added or verified:

- New events: capability grant creation, tool calls, sandbox session creation, sandbox command execution, sandbox snapshot creation, sandbox artifact creation, repo exploration start/completion, prototype task start/completion and GitHub operation completion.
- `capability_grants` persists requested/granted/denied capabilities, preset, policy version, reason and status.
- `tool_calls` persists input summary, redacted input payload, output summary, redacted output payload, status, duration and causal links to run/action/agent/sandbox/grant.
- `sandbox_sessions` persists provider, capabilities, workspace path, artifacts path, snapshot path, status and causal links.
- `sandbox_commands` persists command, cwd, timeout, env summary, stdout/stderr previews, exit code, files changed, artifacts created and duration.
- `sandbox_artifacts` persists relative path, size, hash, summary and command/session/run links.
- `repo_tasks` persists target, input payload, report payload, inspected files, diff summary and PR URL.
- API endpoints expose sandboxes, commands, artifacts, tool calls, capability grants and repo tasks for dashboard inspection.
- Capability grants are authoritative at Tool Executor level: any denied requested capability blocks execution and records a denied tool call.
- Prototype and sandbox tools receive runtime capabilities from the persisted grant context, not from agent-supplied payload widening.
- Python sandbox commands get a runtime guard that denies host reads/writes outside sandbox roots and denies socket operations when `network_scope=none`.
- GitHub write tools use server-side settings credentials only; without `GITHUB_TOKEN` they produce dry-run operations, and protected branch writes are refused by policy.
- GitHub tools require `network_access=github_api`; other network scopes are refused at tool runtime.
- Live Phase 08 runtime evidence on run `6f1c2040-c0a4-4018-a74d-8959cf6fd89c` includes:
  - `goal_needs_repo_context` trigger created and resolved
  - `technical_unknown_requires_prototype` trigger created and resolved
  - `repo_exploration` workflow action created and completed
  - `prototype_task` workflow action created and completed
  - `repo.explore` tool call completed
  - `prototype.run` tool call completed
  - `capability_grants` persisted with `repo_review` and `prototype` presets
  - `sandbox_sessions.provider=local`
  - `sandbox_commands[0].command=python3 prototype_task.py`
  - `sandbox_commands[0].stdout_preview=\"charlotte prototype ok\\n\"`
  - `sandbox_artifacts[0].relative_path=prototype-result.txt`
  - sandbox snapshot persisted at `snapshots/workspace.tar.gz`
  - full control-plane completion event `control_loop_completed`

## Debts

- LocalSandboxProvider is not strong OS isolation. Phase 08 relies on path jail, Python runtime guards, env allowlist, capability policy, output limits, timeouts, artifact quotas and audit traces. Docker remains a future provider behind the same interface.
- The Python guard protects Python prototype commands; non-Python commands are still controlled through command allowlists, package/network command refusal and explicit capabilities, not OS-level sandboxing.
- `web.search` is observable but intentionally returns a skipped result because no unrestricted web backend is enabled from the sandbox layer.
- Real GitHub writes should stay dry-run or test-repo-only until branch/PR idempotence and host working-tree invariants are validated against a disposable remote.
- The successful live run was not allowed to converge end-to-end through the full Phase 03/05/06 control loop; to keep the Phase 08 proof bounded, `repo_exploration` and `prototype_task` were dispatched directly after the run had already created the correct triggers/actions. The OpenRouter path, control-plane derivation, tool execution, sandbox execution and dashboard visibility were all proved, but final run convergence was not the validation target here.

Additional operational fix after live validation:

- Automatic `continue_run` could be killed by Dramatiq's default `TimeLimit` middleware (`600000 ms`) during long review/artifact loops.
- Phase 08 now sets explicit actor time limits to `3600000 ms` for `start_run`, `continue_run`, and `run_work_session`, driven from `packages/config/autonomy.yaml`.
- After that change, the resumed run `6f1c2040-c0a4-4018-a74d-8959cf6fd89c` progressed past the previous timeout point and completed naturally.

## Reviewer verdict

Initial review: changes requested for sandbox enforcement, authoritative grants, GitHub tool/credential boundary and missing risk tests.

Follow-up review after fixes: approve with residual risks. The remaining accepted risk is that LocalSandboxProvider is best-effort process isolation, not OS isolation. The GitHub network-scope residual raised by review was closed after follow-up by requiring `network_access=github_api` at GitHub tool runtime and adding a regression test.

## Fix summary

- Updated default run config and tests from Phase 07 to Phase 08.
- Fixed Phase 08 migration/schema-check wrapper imports so npm scripts can run from the repo root.
- Added targeted prototype tool executor coverage.
- Added targeted Phase 08 API cockpit coverage.
- Made capability grants authoritative and blocked partial-denial execution.
- Removed default `run_shell` from prototype task dispatch.
- Added LocalSandboxProvider Python guard tests for host secret read, host write and network denial.
- Added package-network and artifact-quota sandbox tests.
- Added GitHub create branch, commit files and open/update PR tools using server-side credentials.
- Added GitHub dry-run/protected-branch tests.
- Added GitHub network-scope guard and regression test.
- Added dashboard `/runs/[runId]/sandboxes` render test.
- Added explicit worker actor time limits (`1h`) for `start_run`, `continue_run`, and `run_work_session`, with regression coverage in `test_graph.py`.
