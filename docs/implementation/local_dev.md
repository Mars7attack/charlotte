# Local Dev - Charlotte

## Prerequis

- Node.js recent et `npm`
- Python recent et `uv`
- Docker ou equivalent local
- Une cle `OPENROUTER_API_KEY`

## Setup

1. Copier `.env.example` vers `.env`
2. Renseigner au minimum `OPENROUTER_API_KEY`

## Infrastructure locale

```bash
docker compose -f infra/docker-compose.yml up -d postgres redis
```

## Dependances

```bash
npm install
uv sync --project apps/orchestrator
```

## Base de donnees

```bash
npm run db:migrate
npm --workspace dashboard run prisma:generate
npm run schema:check
```

`npm run db:migrate` applique la migration SQL Prisma versionnee sous `apps/dashboard/prisma/migrations/`.
`npm run schema:check` execute le check Phase 10 et inclut les contrats de schema des phases precedentes.

## Lancer les services

```bash
npm run dev:orchestrator
npm run dev:worker
npm run dev:dashboard
```

## Tests

```bash
npm run test
```

## Finalisation Phase 10

```bash
curl http://127.0.0.1:8000/runs/{run_id}/validation/readiness
curl -X POST http://127.0.0.1:8000/runs/{run_id}/finalize
curl http://127.0.0.1:8000/runs/{run_id}/final-report
curl http://127.0.0.1:8000/runs/{run_id}/exports/artifact-bundle
```

## Notes

- PostgreSQL est la verite runtime.
- Prisma sous `apps/dashboard/prisma/schema.prisma` reste la source canonique du schema.
- `scripts/check_phase10_schema_alignment.py` echoue si le mirror SQLAlchemy ou la DB migree divergent.
