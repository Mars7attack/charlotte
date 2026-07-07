# Phase 07 E2E

## Objectif

Verifier qu'un run `goal_control_plane` peut produire :

- des workflow actions `context_compression` et `second_brain_update` ;
- au moins un State Digest courant ;
- des notes locales indexees sous `.charlotte/second-brain` ;
- des events causaux consultables via l'API et le dashboard.

## Preconditions

```bash
docker compose -f infra/docker-compose.yml up -d postgres redis
npm run db:migrate
npm run schema:check
npm run dev:orchestrator
npm run dev:worker
npm run dev:dashboard
```

## Run Smoke

```bash
curl -X POST http://localhost:8000/runs \
  -H "Content-Type: application/json" \
  -d '{"title":"Phase 07 Second Brain Context Smoke","mode":"goal_control_plane","initial_prompt":"Creer un mini-SaaS qui aide les etudiants a transformer leurs cours en fiches de revision, quiz et plans de revision."}'
```

## Verifications API

Remplacer `<run_id>` par l'identifiant retourne.

```bash
curl http://localhost:8000/runs/<run_id>/second-brain
curl http://localhost:8000/runs/<run_id>/context/state-digest
curl http://localhost:8000/runs/<run_id>/context/compressions
curl http://localhost:8000/runs/<run_id>/context/summaries
curl http://localhost:8000/runs/<run_id>/second-brain/search?q=architecture
```

## Verifications Fichiers

- `.charlotte/second-brain/system/` existe ;
- `.charlotte/second-brain/notes/` existe ;
- `.charlotte/second-brain/mocs/` existe ;
- `.charlotte/second-brain/handoffs/` existe ;
- `.charlotte/second-brain/index/notes.json` et `.charlotte/second-brain/index/links.json` existent ;
- les chemins retournes par `created_notes` existent bien sur disque.

## Verifications Dashboard

- le detail du run expose une section `Second Brain Local` ;
- le detail du run expose une section `Context Compression` ;
- la timeline montre les events `second_brain_*` et `context_compression_*` ;
- les role snapshots restent visibles dans les panneaux control plane.

## Rejouer les Actions Internes

```bash
curl -X POST http://localhost:8000/runs/<run_id>/context/compress \
  -H "Content-Type: application/json" \
  -d '{"mode":"state_digest"}'

curl -X POST http://localhost:8000/runs/<run_id>/second-brain/update \
  -H "Content-Type: application/json" \
  -d '{"update_kind":"reflect"}'
```

## Resultat Attendu

- les relances equivalentes produisent soit un skip observable, soit un output reuse ;
- le run garde PostgreSQL comme verite runtime ;
- le Second Brain reste local, borne et sans dependance Obsidian/MCP.
