# Phase 03 E2E

## Objectif

Valider qu'un run `goal_control_plane` Phase 03 :

- cree une Product Work Session ;
- cree une CTO Work Session ;
- produit des `Supervisor Rollup Report` valides ;
- persiste des `Decision Packet` en `proposed` ;
- cree des `role_snapshots` Product, CTO et Project Director ;
- expose la chaine dans l'API et le dashboard.

## Commandes

```bash
docker compose -f infra/docker-compose.yml up -d postgres redis
npm run db:migrate
npm run schema:check
npm run dev:orchestrator
npm run dev:worker
npm run dev:dashboard
```

## Creation du run

```bash
curl -X POST http://localhost:8000/runs \
  -H "Content-Type: application/json" \
  -d '{"title":"Phase 03 Domain Agents Smoke","mode":"goal_control_plane","initial_prompt":"Creer un mini-SaaS qui aide les etudiants a transformer leurs cours en fiches de revision, quiz et plans de revision."}'
```

## Verifications attendues

- `GET /runs/{run_id}/agents` retourne `product_supervisor`, `cto_supervisor`, `review_supervisor` et `project_director`.
- `GET /runs/{run_id}/agent-sessions` retourne des sessions avec `output_contract`, `validation_status`, `work_session_id` et `context_pack_id`.
- `GET /runs/{run_id}/reports` retourne des rapports `subagent_report`, `supervisor_rollup_report` et les decisions liees.
- `GET /runs/{run_id}/role-snapshots` retourne au minimum `product_supervisor`, `cto_supervisor` et `project_director`.
- la timeline contient `agent_registry_loaded`, `agent_session_started`, `agent_output_validated`, `supervisor_rollup_created`, `domain_work_session_completed` et `decision_proposed`.
- le dashboard `/runs/[runId]/agents`, `/runs/[runId]/sessions` et `/runs/[runId]/reports` rend sans crash.

## Notes

- La validation reelle OpenRouter n'est consideree terminee qu'avec une cle active et un environnement PostgreSQL/Redis lance.
- Les tests locaux de cette implementation couvrent la chaine mockee et la synchronisation des schemas, pas le fournisseur OpenRouter reel.
