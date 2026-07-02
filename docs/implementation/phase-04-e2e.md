# Phase 04 E2E and Manual Validation

## Automated path

Expected mocked path:

1. Start from a `goal_control_plane` run.
2. Let Product and CTO work sessions complete.
3. Let the control plane create the five Phase 04 artifact goals.
4. Let `artifact_generation` workflow actions persist the five artifacts and their first versions.
5. Let at least one `review_task` run in `artifact_coherence_review` mode.
6. Verify that a second identical artifact request does not create a new version.

Core checks:

- five `artifacts` rows exist for the run;
- each artifact has at least one `artifact_versions` row;
- each current version has `content_format=markdown`;
- each version has `source_refs`;
- artifact events appear in the timeline;
- at least one coherence review creates a `review_report`.

## Manual path

```bash
docker compose -f infra/docker-compose.yml up -d postgres redis
npm run db:migrate
npm run schema:check
npm run dev:orchestrator
npm run dev:worker
npm run dev:dashboard
```

Create a run:

```bash
curl -X POST http://localhost:8000/runs \
  -H "Content-Type: application/json" \
  -d '{"title":"Phase 04 Artifact Manager Smoke","mode":"goal_control_plane","initial_prompt":"Creer un mini-SaaS qui aide les etudiants a transformer leurs cours en fiches de revision, quiz et plans de revision."}'
```

Then verify:

- `/runs/[runId]/artifacts` shows the five artifact keys;
- each artifact exposes at least one version and readable markdown;
- the sources panel is populated;
- timeline events include `artifact_generation_*` and `artifact_review_*`;
- at least one review call traverses `ModelRouter -> OpenRouterClient`;
- a repeated `POST /runs/{run_id}/artifacts/request` with the same `artifact_key` does not create a duplicate version.
