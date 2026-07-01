# First Observable Run - Charlotte Phase 01

## Commandes

```bash
docker compose -f infra/docker-compose.yml up -d postgres redis
npm install
uv sync --project apps/orchestrator
npm run db:migrate
npm --workspace dashboard run prisma:generate
npm run schema:check
npm run dev:orchestrator
npm run dev:worker
npm run dev:dashboard
```

## Smoke API

```bash
curl -X POST http://localhost:8000/runs \
  -H "Content-Type: application/json" \
  -d '{"title":"Smoke Charlotte","initial_prompt":"Creer un mini-SaaS pour transformer des cours en fiches de revision."}'
```

## Ce qu’on doit observer

- `runs.status` passe de `created` a `running`, puis `completed` ou `failed`
- le graph `bootstrap_observable_run` ecrit une timeline append-only
- un `context_pack` de type `task` existe
- un `agent_session` Project Director existe
- un `model_call` OpenRouter existe avec latence et statut
- une `sandbox_session`, une `capability_grant` et une `sandbox_command` existent
- un `knowledge_atom` `RUN` candidat ou un `second_brain_update` skipped justifie existe
- `runs.final_summary` est rempli en succes

## Dashboard

- liste des runs: [apps/dashboard/app/runs/page.tsx](/Users/mars/projet-perso/Charlotte/apps/dashboard/app/runs/page.tsx)
- detail run: [apps/dashboard/app/runs/[runId]/page.tsx](/Users/mars/projet-perso/Charlotte/apps/dashboard/app/runs/[runId]/page.tsx)

## Erreurs frequentes

- `OPENROUTER_API_KEY` absent: le run echoue avec `stop_reason=openrouter_error`
- PostgreSQL non demarre: API et migration echouent avant le run
- Redis non demarre: `POST /runs` cree la ligne DB mais l’enqueue Dramatiq echoue
