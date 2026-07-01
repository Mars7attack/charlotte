# Local Dev - Charlotte Phase 01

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

## Notes

- PostgreSQL est la verite runtime de Phase 01.
- Prisma sous `apps/dashboard/prisma/schema.prisma` reste la source canonique du schema.
- `scripts/check_phase01_schema_alignment.py` echoue si le mirror SQLAlchemy ou la DB migrée divergent.
