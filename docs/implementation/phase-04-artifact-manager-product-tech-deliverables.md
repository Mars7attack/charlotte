# Phase 04 - Artifact Manager et premiers livrables Product/Tech

## Intention

Phase 04 fait passer Charlotte de rapports agents valides a des artifacts versionnes, consultables et utilisables.

Phase 03 a stabilise les agents de domaine, les Work Sessions Product/CTO, les `Supervisor Rollup Report`, les `Decision Packet`, les role snapshots et la validation des output contracts. Phase 04 ne doit pas re-inventer ces sorties. Elle doit les consommer comme sources de verite de travail pour produire les premiers livrables exploitables du run.

A la fin de la phase, Charlotte doit pouvoir produire, versionner et afficher dans le dashboard :

- `01_project_brief.md` ;
- `02_product_scope_mvp.md` ;
- `03_technical_architecture_brief.md` ;
- `04_test_strategy_draft.md` ;
- `05_decision_log.md`.

Ces artifacts Phase 04 sont les premiers livrables Product/Tech versionnes. Ils ne remplacent pas encore les artifacts V1 finaux `02_prd.md`, `03_tech_spec.md`, `05_backlog.md`, `06_risk_review.md`, `07_final_report.md` ou les exports JSON. Ils prepareront leur generation dans les phases suivantes.

Ces artifacts sont generes par des goals et des workflow actions, pas par une pipeline fixe. Le Control Plane decide qu'un livrable est necessaire, l'Artifact Manager orchestre la generation et la persistence, et les agents de domaine apportent le fond via les rapports Phase 03.

## Perimetre

Phase 04 couvre :

- Artifact Manager V1 cote orchestrator ;
- tables `artifacts` et `artifact_versions` si elles ne sont pas encore implementees ;
- extensions additives necessaires sur `workflow_actions`, `events`, `decisions`, `work_sessions` ou `agent_sessions` ;
- migration Prisma canonique ;
- mirror SQLAlchemy aligne ;
- check anti-drift Prisma / SQLAlchemy Phase 04 ;
- contrats Pydantic et JSON Schema des livrables Product/Tech ;
- generation des premiers artifacts markdown exploitables ;
- versioning d'artifacts ;
- idempotence de generation ;
- liens causaux entre goal, workflow action, context pack, reports sources, decisions, artifact et artifact version ;
- endpoints API de consultation artifacts ;
- dashboard `/runs/[runId]/artifacts` ;
- affichage versions, sources, contenu markdown et liens vers decisions/reports ;
- evolution legere du Review Supervisor pour verifier la coherence des artifacts produits ;
- events et metrics lies aux artifacts ;
- tests unitaires, integration et E2E avec OpenRouter mocke ;
- validation manuelle avec OpenRouter reel via Model Router.

## Hors perimetre

Phase 04 ne couvre pas :

- Marketing Supervisor complet ;
- marketing plan complet ;
- Second Brain complet ;
- ecriture finale dans Second Brain autre que candidats deja supportes ;
- sandbox avancee ;
- prototypes ;
- repo exploration complete ;
- GitHub API ;
- commit, push, PR automation ;
- discussions multi-rounds completes ;
- comparaison avancee entre runs ;
- exports JSON/Markdown/CSV complets du run ;
- scoring qualite numerique avance ;
- seuils automatiques de qualite ;
- validation finale automatique du run ;
- Final Report V1 complet ;
- backlog complet ;
- PRD complet final.

Review Supervisor peut signaler incoherences, manques et risques dans les artifacts Phase 04, mais ne doit pas encore devenir un systeme de scoring final.

## Pre-requis et dependances Phase 03

Phase 04 depend de :

- `bootstrap_observable_run` conserve comme smoke technique ;
- `goal_control_plane_run` comme graph principal ;
- Goal Engine ;
- triggers et workflow actions idempotents ;
- Work Sessions specialisees Product et CTO ;
- Product Supervisor actif ;
- CTO Supervisor actif ;
- Review Supervisor minimal ;
- Agent Registry V1 ;
- Model Router par role ;
- OpenRouter comme provider reel ;
- output contracts Phase 03 :
  - `Subagent Report` ;
  - `Supervisor Rollup Report` ;
  - `Decision Packet` ;
  - `Review Report` minimal ;
- validation Pydantic des outputs agents ;
- role snapshots Product, CTO et Project Director ;
- dashboard Agents / Sessions / Reports ;
- Event Store append-only ;
- Prisma canonique et SQLAlchemy mirror.

Contraintes heritees :

- Prisma reste la source canonique du schema et des migrations ;
- SQLAlchemy est un mirror applicatif strictement aligne ;
- PostgreSQL reste la verite operationnelle runtime ;
- les agents ne bypassent pas le Model Router ;
- les appels modeles passent par OpenRouter ;
- le Control Plane ne decide pas du fond produit ou technique ;
- les artifacts ne sont pas produits par une sequence codee en dur.

## Livrables

Schema et persistence :

- `apps/dashboard/prisma/schema.prisma` etendu ;
- migration Prisma Phase 04 ;
- `apps/orchestrator/charlotte/persistence/models.py` etendu ;
- repositories artifacts ;
- `scripts/check_phase04_schema_alignment.py` ;
- tests de schema alignment Phase 04.

Artifact Manager :

- `apps/orchestrator/charlotte/artifacts/manager.py` ;
- `apps/orchestrator/charlotte/artifacts/contracts.py` ;
- `apps/orchestrator/charlotte/artifacts/generator.py` ;
- `apps/orchestrator/charlotte/artifacts/renderers.py` ;
- `apps/orchestrator/charlotte/artifacts/repositories.py` ;
- `apps/orchestrator/charlotte/artifacts/sources.py` ;
- `apps/orchestrator/charlotte/artifacts/idempotency.py`.

Contrats et schemas :

- `packages/shared-schemas/json-schema/artifact.schema.json` ;
- `packages/shared-schemas/json-schema/artifact_version.schema.json` ;
- `packages/shared-schemas/json-schema/project_brief_artifact.schema.json` ;
- `packages/shared-schemas/json-schema/product_scope_mvp_artifact.schema.json` ;
- `packages/shared-schemas/json-schema/technical_architecture_brief_artifact.schema.json` ;
- `packages/shared-schemas/json-schema/test_strategy_draft_artifact.schema.json` ;
- `packages/shared-schemas/json-schema/decision_log_artifact.schema.json`.

Prompts :

- `packages/prompts/artifacts/project_brief.md` ;
- `packages/prompts/artifacts/product_scope_mvp.md` ;
- `packages/prompts/artifacts/technical_architecture_brief.md` ;
- `packages/prompts/artifacts/test_strategy_draft.md` ;
- `packages/prompts/artifacts/decision_log.md` ;
- `packages/prompts/review/artifact_coherence_review.md`.

API :

- `GET /runs/{run_id}/artifacts` ;
- `GET /runs/{run_id}/artifacts/{artifact_id}` ;
- `GET /runs/{run_id}/artifacts/{artifact_id}/versions` ;
- `GET /runs/{run_id}/artifacts/{artifact_id}/versions/{version_id}` ;
- `POST /runs/{run_id}/artifacts/request` en endpoint interne si necessaire ;
- agregat artifacts dans `GET /runs/{run_id}` ou `GET /runs/{run_id}/control-plane`.

Dashboard :

- `apps/dashboard/app/runs/[runId]/artifacts/page.tsx` ;
- composants `apps/dashboard/components/artifacts/` ;
- liens depuis overview, goals, timeline, reports et decisions ;
- rendu markdown securise ;
- vue versions et sources.

Documentation :

- `docs/implementation/phase-04-e2e.md` ;
- mise a jour locale si les commandes changent.

## Plan d'implementation

1. Auditer l'etat Phase 03 :
   - verifier que `bootstrap_observable_run` passe encore ;
   - verifier que `goal_control_plane_run` produit Product et CTO Work Sessions ;
   - verifier que les rollups Product/CTO sont valides ;
   - verifier que les Decision Packets sont persistants ;
   - verifier que les role snapshots existent ;
   - verifier que `schema:check` Phase 03 passe.

2. Etendre Prisma de facon additive :
   - ajouter `artifacts` si absent ;
   - ajouter `artifact_versions` si absent ;
   - ajouter les enums ArtifactType, ArtifactStatus et ArtifactContentFormat si le schema les encode en enums ;
   - ajouter `artifact_generation` a `WorkflowActionType` si les action types sont enums ;
   - ajouter les champs de causalite manquants sur `artifact_versions` ;
   - ne pas renommer ni supprimer de champs Phase 01/02/03.

3. Generer la migration Prisma Phase 04 :
   - migration additive uniquement ;
   - aucune perte de donnees ;
   - index sur `run_id`, `goal_id`, `artifact_type`, `status`, `current_version_id`, `created_at` ;
   - index sur `artifact_id`, `version_number`, `content_hash`, `created_at` ;
   - unicite logique par run et artifact key ;
   - JSONB pour metadata, sources, validation payloads et provenance.

4. Etendre SQLAlchemy :
   - mirror strict des nouvelles tables et colonnes ;
   - relations utiles vers run, goal, workflow action, work session, agent session et decisions ;
   - pas de divergence volontaire non documentee ;
   - adapter les repositories sans contourner Prisma comme source canonique.

5. Mettre a jour le check anti-drift :
   - creer `scripts/check_phase04_schema_alignment.py` ;
   - couvrir toutes les tables Phase 01/02/03/04 ;
   - verifier colonnes minimales ;
   - verifier index ou contraintes critiques quand faisable ;
   - echouer si Prisma et SQLAlchemy divergent.

6. Definir le modele Artifact Manager V1 :
   - `ensure_artifact` ;
   - `create_version` ;
   - `get_current_version` ;
   - `list_versions` ;
   - `resolve_sources` ;
   - `validate_artifact_payload` ;
   - `render_markdown` ;
   - `mark_current_version` ;
   - `skip_if_idempotent`.

7. Definir les types d'artifacts Phase 04 :
   - `project_brief` ;
   - `product_scope_mvp` ;
   - `technical_architecture_brief` ;
   - `test_strategy_draft` ;
   - `decision_log`.

8. Definir les statuts artifacts :
   - `draft` ;
   - `needs_review` ;
   - `reviewed` ;
   - `needs_revision` ;
   - `superseded` ;
   - `failed`.

9. Definir les formats de contenu :
   - `markdown` pour les livrables Phase 04 ;
   - `json` reserve aux payloads structures internes ;
   - pas de PDF, DOCX ou export final en Phase 04.

10. Implementer l'idempotence :
    - chaque demande de generation porte un `dedupe_key` stable ;
    - le `dedupe_key` inclut `run_id`, `artifact_type`, `goal_id`, `workflow_action_id`, `contract_version` et les hashes des sources principales ;
    - une relance identique ne cree pas de nouvel artifact ni de nouvelle version ;
    - si les sources changent, creer une nouvelle version ;
    - si une version existe mais a echoue, autoriser un retry explicite ;
    - ecrire un event `artifact_generation_skipped` quand une generation est dedupliquee.

11. Implementer la resolution des sources :
    - consommer les `Supervisor Rollup Report` Product et CTO ;
    - consommer les `Decision Packet` proposes ou valides ;
    - consommer les role snapshots Product, CTO, Review et Project Director ;
    - consommer les Review Reports minimaux disponibles ;
    - consommer les goals pertinents et leurs validation criteria ;
    - ne creer aucun modele ni table `reports` en Phase 04 ;
    - representer les reports dans `source_report_refs` par `source_type`, `source_id`, `output_contract`, `validation_status` et `content_hash` ;
    - utiliser `source_type=work_session` pour `Supervisor Rollup Report` ;
    - utiliser `source_type=agent_session` pour `Subagent Report` et `Review Report` ;
    - utiliser `source_type=decision` pour `Decision Packet` ;
    - ne pas relire tout l'event log ;
    - ne pas demander aux agents de recreer les memes faits si les reports Phase 03 sont valides.

12. Etendre le Context Broker :
    - ajouter un `artifact_generation Context Pack` ou etendre `task` avec `context_type=artifact_generation` si enum existant ;
    - inclure seulement les sources utiles ;
    - inclure les decisions validees en priorite ;
    - inclure les decisions proposees avec statut explicite ;
    - inclure les rollups Product/CTO ;
    - inclure les snapshots courants ;
    - tracer toutes les sources dans `context_packs.input_sources`.

13. Brancher les artifacts au Goal Engine :
    - creer ou detecter des goals de production de livrables ;
    - ne pas imposer un ordre fixe ;
    - considerer un artifact produisible quand ses sources minimales sont disponibles ;
    - si une source manque, passer le goal en `needs_input` ou creer une action de Work Session appropriee ;
    - lier chaque artifact a un goal.

14. Brancher les artifacts au Run Coordinator :
    - detecter les goals qui demandent un livrable ;
    - creer des workflow actions `artifact_generation` si supporte ;
    - sinon creer une action `work_session` avec `action_kind=artifact_generation` dans le payload ;
    - garder une causalite claire trigger -> workflow action -> artifact ;
    - ne pas coder une sequence Product puis Tech puis Test en dur.

15. Brancher le dispatcher :
    - executer l'action de generation artifact ;
    - refuser les artifact types non supportes ;
    - appeler l'Artifact Manager ;
    - marquer l'action completed, failed ou skipped ;
    - ne pas creer deux artifacts pour la meme action ;
    - ecrire les events de debut, succes, skip ou echec.

16. Implementer le contrat `ProjectBriefArtifact` :
    - problem statement ;
    - target users ;
    - value proposition ;
    - product hypothesis ;
    - MVP summary ;
    - key technical assumptions ;
    - key decisions ;
    - open questions ;
    - risks ;
    - source references.

17. Implementer le contrat `ProductScopeMvpArtifact` :
    - target persona ;
    - user problems ;
    - must-have features ;
    - should-have features ;
    - nice-to-have features ;
    - non-goals ;
    - user stories ;
    - acceptance criteria ;
    - product risks ;
    - decisions and open questions.

18. Implementer le contrat `TechnicalArchitectureBriefArtifact` :
    - architecture summary ;
    - proposed stack ;
    - main components ;
    - data model assumptions ;
    - integration assumptions ;
    - operational constraints ;
    - security constraints ;
    - technical risks ;
    - technical decisions ;
    - open questions.

19. Implementer le contrat `TestStrategyDraftArtifact` :
    - test goals ;
    - unit test scope ;
    - integration test scope ;
    - E2E test scope ;
    - mocked OpenRouter strategy ;
    - manual real OpenRouter validation ;
    - dashboard verification ;
    - data and migration checks ;
    - known gaps ;
    - risks.

20. Implementer le contrat `DecisionLogArtifact` :
    - decisions grouped by type ;
    - status per decision ;
    - owner ;
    - rationale ;
    - alternatives considered ;
    - risks ;
    - impacted goals ;
    - impacted artifacts ;
    - supersession links ;
    - source decision IDs.

21. Generer les schemas JSON :
    - depuis les modeles Pydantic ;
    - stocker dans `packages/shared-schemas/json-schema/` ;
    - versionner `schema_version` et `contract_version` ;
    - tester que les schemas sont synchronises.

22. Implementer le rendu markdown :
    - chaque artifact est stocke en markdown dans `artifact_versions.content` ;
    - le payload structure peut etre stocke dans `artifact_versions.metadata` ou `validation_payload` si necessaire ;
    - le markdown doit etre lisible sans dashboard ;
    - inclure une section `Sources` avec IDs DB utiles ;
    - inclure une section `Open Questions` quand applicable ;
    - ne pas masquer les incertitudes.

23. Utiliser OpenRouter de facon controlee :
    - passer par Model Router ;
    - role recommande : Project Director pour Project Brief et Decision Log ;
    - role recommande : Product Supervisor pour Product Scope/MVP ;
    - role recommande : CTO Supervisor pour Technical Architecture Brief et Test Strategy Draft ;
    - Review Supervisor seulement pour coherence review ;
    - chaque generation cree une `agent_session` ou reutilise le modele etabli Phase 03 ;
    - chaque appel modele est trace dans `model_calls`.

24. Eviter la sur-generation :
    - si un rollup valide suffit a produire un livrable deterministe, autoriser un rendu sans nouvel appel LLM ;
    - si un appel LLM est utilise, il doit synthetiser les sources et non inventer de nouveaux faits ;
    - toute hypothese nouvelle doit etre marquee comme hypothese ;
    - toute contradiction doit etre conservee ou remontee a Review.

25. Faire evoluer Review Supervisor legerement :
    - ajouter une action `artifact_coherence_review` ou un mode de `review_task` ;
    - relire les artifacts Phase 04 et leurs sources ;
    - produire un `Review Report` minimal enrichi ;
    - signaler contradictions entre Project Brief, Product Scope, Tech Brief, Test Strategy et Decision Log ;
    - signaler sources manquantes ;
    - recommander `needs_revision` si necessaire ;
    - ne pas produire de score numerique ;
    - ne pas valider automatiquement le run final.

26. Mettre a jour les decisions impactees :
    - quand un artifact reference une decision, enregistrer le lien dans payload ou champ JSON ;
    - mettre a jour `impacted_artifacts` dans les decisions si le modele Phase 03 le supporte ;
    - ne pas changer le statut de fond d'une decision sans Project Director ou mecanisme d'arbitrage existant.

27. Ajouter les events Phase 04 :
    - `artifact_generation_requested` ;
    - `artifact_generation_started` ;
    - `artifact_created` ;
    - `artifact_version_created` ;
    - `artifact_generation_skipped` ;
    - `artifact_generation_failed` ;
    - `artifact_validated` ;
    - `artifact_validation_failed` ;
    - `artifact_review_requested` ;
    - `artifact_review_completed`.

28. Renforcer la causalite Event Store :
    - chaque event artifact porte les IDs disponibles ;
    - `run_id` ;
    - `goal_id` ;
    - `trigger_id` ;
    - `workflow_action_id` ;
    - `work_session_id` ;
    - `agent_session_id` ;
    - `context_pack_id` ;
    - `model_call_id` ;
    - `artifact_id` ;
    - `artifact_version_id` ;
    - `source_report_refs` ;
    - `source_decision_ids`.

29. Etendre les metrics :
    - nombre d'artifacts crees ;
    - nombre de versions ;
    - generations dedupliquees ;
    - generations echouees ;
    - cout par artifact ;
    - tokens par artifact ;
    - artifacts avec review signal `risk` ou `blocked` ;
    - temps de generation par artifact type.

30. Etendre FastAPI :
    - endpoints de liste et detail artifacts ;
    - endpoint detail version ;
    - endpoint interne de demande de generation si necessaire ;
    - payloads avec metadata, sources, current version et versions precedentes ;
    - aucun endpoint public ne modifie directement `artifact_versions.content`.

31. Etendre le dashboard :
    - page Artifacts par run ;
    - liste des artifacts avec type, statut, version courante, owner, date, sources ;
    - detail artifact avec rendu markdown ;
    - selecteur de versions ;
    - panneau sources ;
    - liens vers reports, decisions, goals et timeline ;
    - affichage erreurs de generation ou validation ;
    - pas de landing page.

32. Ajouter tests unitaires :
    - contracts Pydantic des artifacts ;
    - markdown renderer ;
    - source resolver ;
    - idempotency key stable ;
    - creation artifact ;
    - creation version ;
    - current version update ;
    - skip sur relance identique ;
    - nouvelle version si source hash change ;
    - validation failure visible.

33. Ajouter tests integration :
    - schema alignment Phase 04 ;
    - migration Phase 04 applicable apres Phase 03 ;
    - Artifact Manager avec DB de test ;
    - dispatcher idempotent pour artifact generation ;
    - Context Pack artifact_generation contient les sources attendues ;
    - events artifact portent la causalite attendue ;
    - Review Supervisor coherence review sans score numerique.

34. Ajouter tests API :
    - liste artifacts ;
    - detail artifact ;
    - liste versions ;
    - detail version ;
    - artifact absent retourne une erreur propre ;
    - run sans artifacts retourne liste vide.

35. Ajouter tests dashboard :
    - page `/runs/[runId]/artifacts` rend sans crash ;
    - rendu markdown fonctionne ;
    - versions visibles ;
    - sources visibles ;
    - erreurs de generation visibles ;
    - liens vers decisions et reports presents ;
    - contenu long ne casse pas le layout.

36. Ajouter test E2E avec OpenRouter mocke :
    - creer un run `goal_control_plane` ;
    - simuler ou produire Product/CTO rollups valides ;
    - produire Decision Packets ;
    - declencher generation artifacts ;
    - verifier les 5 artifacts Phase 04 ;
    - verifier au moins une review coherence ;
    - verifier dashboard artifacts ;
    - verifier idempotence en relancant la generation.

37. Realiser la validation manuelle avec OpenRouter reel via Model Router :
    - lancer PostgreSQL/Redis ;
    - appliquer migrations ;
    - executer `schema:check` ;
    - lancer orchestrator, worker et dashboard ;
    - creer un run ;
    - laisser Product/CTO produire les reports ;
    - laisser Artifact Manager produire les livrables ;
    - verifier que les model calls OpenRouter reels passent par Model Router ;
    - verifier les artifacts dans le dashboard ;
    - relancer une generation identique et verifier le skip idempotent.

## Modele de donnees concerne

Tables ajoutees ou activees Phase 04 :

- `artifacts` ;
- `artifact_versions`.

Tables utilisees :

- `runs` ;
- `goals` ;
- `workflow_actions` ;
- `triggers` ;
- `events` ;
- `agents` ;
- `agent_sessions` ;
- `work_sessions` ;
- `context_packs` ;
- `model_calls` ;
- `decisions` ;
- `role_snapshots` ;
- `metrics_snapshots`.

`artifacts` doit contenir au minimum :

- `id` ;
- `run_id` ;
- `goal_id` nullable ;
- `workflow_action_id` nullable ;
- `name` ;
- `artifact_key` ;
- `artifact_type` ;
- `status` ;
- `owner_agent_id` nullable ;
- `current_version_id` nullable ;
- `metadata` JSONB ;
- `created_at` ;
- `updated_at`.

`artifact_versions` doit contenir au minimum :

- `id` ;
- `artifact_id` ;
- `version_number` ;
- `title` ;
- `content` ;
- `content_format` ;
- `content_hash` ;
- `dedupe_key` ;
- `source_hash` ;
- `contract_version` ;
- `summary` ;
- `source_refs` JSONB ;
- `structured_payload` JSONB nullable ;
- `validation_payload` JSONB nullable ;
- `validation_status` nullable ;
- `validation_errors` JSONB nullable ;
- `created_by_agent_id` nullable ;
- `source_workflow_action_id` nullable ;
- `source_work_session_id` nullable ;
- `source_agent_session_id` nullable ;
- `source_context_pack_id` nullable ;
- `source_model_call_id` nullable ;
- `created_at`.

Contraintes recommandees :

- unicite `(run_id, artifact_key)` sur `artifacts` ;
- unicite `(artifact_id, version_number)` sur `artifact_versions` ;
- unicite `(artifact_id, dedupe_key)` quand `dedupe_key` est non null ;
- index `(artifact_id, content_hash)` ;
- index `(artifact_id, source_hash, contract_version)` ;
- `current_version_id` pointe vers une version du meme artifact si la contrainte est simple a exprimer ;
- les suppressions physiques sont evitees en Phase 04.

Artifact keys Phase 04 :

- `01_project_brief` ;
- `02_product_scope_mvp` ;
- `03_technical_architecture_brief` ;
- `04_test_strategy_draft` ;
- `05_decision_log`.

Prisma reste canonique. SQLAlchemy doit suivre la migration Prisma et ne doit pas definir un schema divergent pour faciliter l'orchestrator.

## Artifact Manager V1

L'Artifact Manager est un service applicatif, pas un agent autonome.

Responsabilites :

- recevoir une demande depuis une workflow action ;
- resoudre les sources valides ;
- construire le Context Pack adapte ;
- choisir le generateur ou agent responsable ;
- valider le payload structure ;
- rendre le markdown ;
- creer ou mettre a jour l'artifact ;
- creer une version ;
- mettre a jour la version courante ;
- ecrire les events ;
- exposer les donnees au dashboard.

Il ne doit pas :

- choisir le fond produit ;
- choisir la stack technique ;
- masquer les contradictions ;
- valider finalement le run ;
- remplacer Product Supervisor, CTO Supervisor ou Project Director.

## Contrats des livrables

Tous les artifacts Phase 04 doivent inclure :

- `schema_name` ;
- `schema_version` ;
- `contract_version` ;
- `artifact_type` ;
- `title` ;
- `summary` ;
- sections propres au type ;
- `source_refs` ;
- `decisions_referenced` ;
- `open_questions` ;
- `risks` ;
- `generated_at`.

Les sources doivent etre explicites. Un artifact sans sources valides doit echouer ou passer en `needs_revision`, pas etre invente.

## Dashboard et API

La page Artifacts doit permettre de comprendre :

- quels artifacts existent ;
- quelle est leur version courante ;
- pourquoi ils ont ete produits ;
- quelles sources ils utilisent ;
- quel agent ou role les a produits ;
- quelles decisions ils reference ;
- quelles erreurs de validation existent ;
- quelles versions precedentes existent.

La timeline doit permettre de suivre :

`goal -> trigger -> workflow_action -> context_pack -> agent_session/model_call -> artifact_version -> review`

L'API doit rester principalement en lecture. Les mutations de generation sont internes ou protegees par flag de developpement.

## Tests et verifications

Tests automatises minimum :

- migration Prisma Phase 04 sur DB Phase 03 ;
- SQLAlchemy aligne avec Prisma ;
- `schema:check` Phase 04 ;
- creation artifact ;
- creation artifact version ;
- unicite artifact key par run ;
- incrementation version ;
- skip idempotent ;
- nouvelle version quand source hash change ;
- validation Pydantic des 5 contracts ;
- JSON Schema synchronise ;
- rendu markdown des 5 livrables ;
- source resolver consomme rollups, decisions et snapshots ;
- Artifact Manager refuse une source manquante critique ;
- workflow action artifact generation idempotente ;
- events causalement complets ;
- metrics artifacts ;
- Review Supervisor coherence review sans score numerique ;
- endpoints API artifacts ;
- dashboard artifacts.

Validation manuelle obligatoire :

```bash
docker compose -f infra/docker-compose.yml up -d postgres redis
npm run db:migrate
npm run schema:check
npm run dev:orchestrator
npm run dev:worker
npm run dev:dashboard
```

Creer un run :

```bash
curl -X POST http://localhost:8000/runs \
  -H "Content-Type: application/json" \
  -d '{"title":"Phase 04 Artifact Manager Smoke","mode":"goal_control_plane","initial_prompt":"Creer un mini-SaaS qui aide les etudiants a transformer leurs cours en fiches de revision, quiz et plans de revision."}'
```

Verifications DB attendues :

- 5 lignes `artifacts` existent pour le run ;
- chaque artifact a au moins une version ;
- `current_version_id` est renseigne ;
- chaque version a `content_format=markdown` ;
- chaque version a des `source_refs` ;
- les events artifact existent ;
- les workflow actions sont completees ou skipped explicitement ;
- relancer la generation identique ne duplique pas les versions ;
- au moins une generation d'artifact ou une coherence review Phase 04 passe par `ModelRouter -> OpenRouterClient` avec OpenRouter reel via Model Router ;
- les autres artifacts peuvent etre rendus deterministiquement si les sources valides suffisent.

Verifications dashboard attendues :

- `/runs/[runId]/artifacts` affiche les 5 artifacts ;
- chaque artifact affiche sa version courante ;
- le markdown est lisible ;
- les sources sont visibles ;
- les decisions liees sont visibles ;
- la timeline montre la chaine causale ;
- les erreurs ou warnings sont visibles.

## Criteres d'acceptation

Phase 04 est acceptee si :

- Prisma contient `artifacts` et `artifact_versions` ;
- une migration Phase 04 existe ;
- SQLAlchemy est aligne ;
- `schema:check` Phase 04 passe ;
- Artifact Manager V1 existe ;
- les artifacts sont produits via goals et workflow actions ;
- aucune pipeline fixe de livrables n'est codee en dur ;
- les 5 artifact types Phase 04 sont supportes ;
- les 5 contracts Pydantic sont valides ;
- les JSON Schema sont generes ;
- chaque artifact est versionne ;
- la relance identique est idempotente ;
- une source modifiee produit une nouvelle version ;
- les artifacts consomment les rollups, decisions et snapshots Phase 03 ;
- les artifacts ne reinventent pas les outputs Phase 03 ;
- chaque artifact version porte ses sources ;
- chaque event artifact porte une causalite exploitable ;
- Review Supervisor peut signaler incoherences sans scoring numerique ;
- au moins une generation d'artifact ou coherence review Phase 04 utilise OpenRouter reel via Model Router ;
- aucun Final Report complet n'est introduit ;
- aucun Marketing Plan complet n'est introduit ;
- aucun Second Brain complet n'est introduit ;
- aucun sandbox/prototype/GitHub automation n'est introduit ;
- l'API expose les artifacts et leurs versions ;
- le dashboard affiche artifacts, versions, markdown, sources et erreurs ;
- le test E2E avec OpenRouter mocke passe ;
- une validation manuelle avec OpenRouter reel via Model Router est documentee et executable.

## Risques et arbitrages

Risque : reconstruire les rapports Phase 03 au lieu de les consommer.
Arbitrage : Artifact Manager lit les rollups, decisions et snapshots valides. Il ne relance les agents que si une source critique manque ou est invalide.

Risque : creer une pipeline fixe de documents.
Arbitrage : les artifacts sont demandes par goals et workflow actions. L'ordre peut varier selon sources disponibles, blockers et decisions.

Risque : surconstruire un CMS d'artifacts.
Arbitrage : versioning markdown, metadata JSONB et dashboard lab suffisent en Phase 04.

Risque : drift Prisma / SQLAlchemy.
Arbitrage : Prisma canonique, SQLAlchemy mirror, check Phase 04 obligatoire.

Risque : generation LLM invente du fond.
Arbitrage : prompts bases sur sources, source refs obligatoires, hypotheses marquees, review coherence.

Risque : Review Supervisor devient juge final trop tot.
Arbitrage : review de coherence seulement, signal qualitatif sans score numerique et sans validation finale automatique.

Risque : artifacts dupliques a chaque relance.
Arbitrage : dedupe key, content hash, contraintes DB et tests d'idempotence.

Risque : dashboard trop large.
Arbitrage : page Artifacts centree sur liste, detail, versions, sources et timeline.

## Preparation Phase 05

Phase 05 pourra s'appuyer sur Phase 04 pour enrichir la qualite et la coordination autour des artifacts.

Preparations attendues en fin de Phase 04 :

- Artifact Manager stable ;
- artifacts Product/Tech versionnes ;
- contrats de livrables valides ;
- causalite complete entre goals, actions, reports et artifacts ;
- dashboard Artifacts utilisable ;
- Review Supervisor capable de signaler les incoherences sans score avance ;
- idempotence prouvee.

Phase 05 pourra couvrir :

- Review Supervisor plus complet ;
- validation qualitative plus structuree ;
- discussions simples entre Product, CTO et Review ;
- iteration d'artifacts apres review ;
- preparation Marketing Supervisor ;
- premiers livrables Marketing bornes ;
- Decision Arbitration plus riche par Project Director ;
- export run plus complet ;
- eventuelle preparation du Final Report V1.
