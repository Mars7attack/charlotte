# Phase 05 E2E

## But

Verifier la boucle qualite Phase 05 de bout en bout :

- review d'artifact ou cross-artifact ;
- discussion bornee ;
- arbitration Project Director ;
- revision d'artifact ;
- visibilite API + dashboard + timeline.

## Preparation

1. Exporter les variables `.env` attendues pour PostgreSQL, Redis et OpenRouter.
2. Appliquer les migrations :
   - `npm run db:migrate`
3. Verifier l'alignement de schema :
   - `npm run schema:check`
4. Lancer les services :
   - `npm run dev:orchestrator`
   - `npm run dev:worker`
   - `npm run dev:dashboard`

## Scenario minimum

1. Creer un run `goal_control_plane`.
2. Laisser Product et CTO produire leurs rollups.
3. Produire les artifacts courants.
4. Demander une review interne :
   - `POST /runs/{run_id}/reviews/request`
5. Verifier qu'un `review_report` valide apparait.
6. Si la review detecte une contradiction, laisser le coordinator ouvrir une `cross_team_discussion`.
7. Verifier qu'une `discussion_summary` valide apparait avec rounds traces.
8. Si la discussion ou la review demande une arbitration, laisser le coordinator ouvrir `decision_arbitration`.
9. Verifier qu'un `arbitration_result` valide apparait et que les decisions sont mises a jour.
10. Verifier qu'une `artifact_revision` cree soit une nouvelle version, soit un skip idempotent observable.

## Preuves attendues

- events `review_*`, `discussion_*`, `decision_arbitration_*`, `artifact_revision_*` visibles en timeline ;
- `GET /runs/{run_id}/reviews` retourne au moins une review ;
- `GET /runs/{run_id}/discussions` retourne la discussion et ses rounds ;
- `GET /runs/{run_id}/arbitrations` retourne l'arbitration si elle a eu lieu ;
- `GET /runs/{run_id}/artifact-revisions` retourne la nouvelle version revisee ou le skip dedupe ;
- dashboard :
  - page `Reviews` ;
  - page `Discussions` ;
  - pages `Run Detail` et `Artifacts` avec les liens et signaux Phase 05.

## Idempotence a verifier

1. Relancer une meme review : pas de duplication silencieuse.
2. Relancer une meme discussion : reuse ou skip observable.
3. Relancer une meme arbitration : reuse observable si la source ne change pas.
4. Relancer une meme revision : nouvelle version seulement si le contenu ou la demande change.
