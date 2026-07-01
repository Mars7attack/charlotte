# Phase 02 - Control Plane et Goal Engine V1

## Intention

Phase 02 transforme la thin vertical slice de Phase 01 en premier noyau solide de pilotage goal-driven.

L'objectif n'est pas encore de construire toute l'organisation multi-agents Charlotte. L'objectif est de rendre le run pilotable, observable et extensible autour d'une boucle claire :

1. des objectifs sont crees ou mis a jour ;
2. le Goal Engine evalue leur etat ;
3. des triggers sont derives ;
4. le Run Coordinator cree des `workflow_actions` ;
5. l'action dispatcher execute un petit nombre d'actions autorisees ;
6. le dashboard permet de comprendre pourquoi chaque action a eu lieu.

Phase 02 doit conserver `bootstrap_observable_run` comme smoke technique Phase 01, tout en ajoutant un graph LangGraph oriente `goal/action` qui prepare les phases suivantes sans les anticiper trop tot.

Le resultat attendu est un Control Plane V1 minimal mais reel : pas une simulation en memoire, pas une pipeline figee, mais une boucle persistee en PostgreSQL, tracable dans `events`, inspectable dans le dashboard, et couverte par des tests end-to-end.

## Perimetre

Phase 02 couvre :

- extension du schema Prisma canonique avec les tables critiques restantes pour piloter un run ;
- extension du mirror SQLAlchemy ;
- extension du check anti-drift Prisma / SQLAlchemy ;
- implementation d'un Goal Engine reel mais borne ;
- statuts complets d'objectifs V1 ;
- priorites d'objectifs V1 ;
- parent/child goals ;
- blockers ;
- validation criteria ;
- historique de statut robuste ;
- triggers derives depuis les changements d'etat ;
- Run Coordinator initial ;
- action dispatcher initial ;
- `workflow_actions` reelles mais limitees ;
- triggers fonctionnels minimum :
  - `goal_blocked` ;
  - `goal_ready_for_review` ;
  - `goal_needs_arbitration` ;
  - `decision_proposed` ;
  - `all_required_goals_validated` en stub controle ;
- Work Sessions minimales ;
- Decision Packets minimaux ;
- `role_snapshots` minimaux ;
- `tool_calls` comme trace generique d'outils internes ou externes ;
- nouveau graph LangGraph oriente goal/action ;
- endpoints API de consultation Control Plane ;
- dashboard Goals ;
- timeline enrichie avec triggers/actions/work sessions/decisions ;
- vues minimales Actions, Triggers, Work Sessions et Decisions ;
- validation end-to-end d'un run qui :
  - cree des sous-objectifs ;
  - declenche une action ;
  - ouvre une Work Session minimale ;
  - propose une decision ;
  - expose toute la chaine dans le dashboard.

## Hors perimetre

Phase 02 ne couvre pas :

- hierarchie complete Product / CTO / Marketing / Review ;
- sous-agents specialises reels ;
- discussions structurees multi-rounds ;
- artifacts et artifact versioning ;
- generation complete des livrables V1 ;
- Review Supervisor complet ;
- scoring qualite avance ;
- GitHub API ;
- commit, push, PR ;
- migration vers un provider Docker Sandboxes distant ;
- migration hors sandbox locale Phase 01 ;
- Second Brain complet type Obsidian ;
- Context Compressor complet ;
- exports JSON/Markdown/CSV complets ;
- comparaison entre runs ;
- autonomie Git ;
- validation humaine interactive ;
- workflow final de cloture V1 complet.

Phase 02 peut preparer les contrats necessaires pour ces sujets, mais ne doit pas les implementer au-dela de stubs controles et observables.

## Pre-requis et dependances Phase 01

Phase 02 depend de la livraison Phase 01 suivante :

- monorepo Charlotte ;
- infra locale PostgreSQL + Redis ;
- Prisma canonique dans `apps/dashboard/prisma/schema.prisma` ;
- SQLAlchemy mirror dans `apps/orchestrator/charlotte/persistence/models.py` ;
- check anti-drift Phase 01 ;
- FastAPI ;
- Dramatiq ;
- graph LangGraph `bootstrap_observable_run` ;
- agent reel `Project Director` ;
- Model Router minimal ;
- OpenRouter reel via Model Router ;
- Event Store append-only ;
- tables Phase 01 :
  - `runs` ;
  - `agents` ;
  - `agent_sessions` ;
  - `goals` ;
  - `goal_status_history` ;
  - `events` ;
  - `context_packs` ;
  - `model_calls` ;
  - `metrics_snapshots` ;
  - `sandbox_sessions` ;
  - `sandbox_commands` ;
  - `capability_grants` ;
  - `knowledge_atoms` ;
  - `second_brain_updates` ;
- sandbox provider local ;
- Second Brain local smoke ;
- dashboard `/runs` et `/runs/[runId]`.

Contraintes heritees :

- PostgreSQL reste la verite runtime ;
- Prisma reste la source canonique du schema ;
- SQLAlchemy reste un mirror ;
- OpenRouter reste reel dans le chemin de validation manuel via Model Router ;
- `bootstrap_observable_run` ne doit pas etre supprime ;
- l'observabilite maison PostgreSQL + dashboard reste prioritaire ;
- le Second Brain reste dans un dossier dedie hors Obsidian.

## Livrables

Livrables schema et persistence :

- `apps/dashboard/prisma/schema.prisma` etendu ;
- nouvelle migration Prisma Phase 02 ;
- `apps/orchestrator/charlotte/persistence/models.py` etendu ;
- `scripts/check_phase02_schema_alignment.py` ;
- tests de schema alignment Phase 02 ;
- repositories SQLAlchemy sous `apps/orchestrator/charlotte/persistence/repositories/`.

Livrables Goal Engine et Control Plane :

- `apps/orchestrator/charlotte/goals/engine.py` ;
- `apps/orchestrator/charlotte/goals/status.py` ;
- `apps/orchestrator/charlotte/goals/validators.py` ;
- `apps/orchestrator/charlotte/goals/triggers.py` ;
- `apps/orchestrator/charlotte/control_plane/coordinator.py` ;
- `apps/orchestrator/charlotte/control_plane/actions.py` ;
- `apps/orchestrator/charlotte/control_plane/dispatcher.py` ;
- `apps/orchestrator/charlotte/control_plane/work_sessions.py` ;
- `apps/orchestrator/charlotte/control_plane/decisions.py`.

Livrables LangGraph et workers :

- `apps/orchestrator/charlotte/graph/goal_control_plane_run.py` ;
- extension de `apps/orchestrator/charlotte/graph/state.py` ;
- extension de `apps/orchestrator/charlotte/workers/jobs.py` ;
- job `continue_run` ;
- job `run_work_session` minimal.

Livrables API :

- `apps/orchestrator/charlotte/api/routes_control.py` ;
- endpoints pour goals, triggers, actions, work sessions et decisions ;
- OpenAPI mis a jour si genere en Phase 01.

Livrables config et contrats :

- `packages/config/goals.yaml` etendu ;
- `packages/config/triggers.yaml` etendu ;
- `packages/config/observability.yaml` etendu ;
- `packages/config/dashboard.yaml` etendu ;
- `packages/shared-schemas/json-schema/decision.schema.json` ;
- `packages/shared-schemas/json-schema/workflow_action.schema.json` ;
- `packages/shared-schemas/json-schema/work_session.schema.json`.

Livrables dashboard :

- `apps/dashboard/app/runs/[runId]/goals/page.tsx` ;
- `apps/dashboard/app/runs/[runId]/timeline/page.tsx` enrichi ;
- composants sous `apps/dashboard/components/goals/` ;
- composants sous `apps/dashboard/components/timeline/` ;
- composants sous `apps/dashboard/components/control-plane/` ;
- sections Actions, Triggers, Work Sessions et Decisions dans le detail run.

Livrables documentation :

- `docs/implementation/phase-02-control-plane-goal-engine.md` ;
- mise a jour de `docs/implementation/local_dev.md` si necessaire ;
- `docs/implementation/phase-02-e2e.md`.

## Plan d'implementation

1. Auditer le resultat Phase 01 :
   - verifier que `bootstrap_observable_run` fonctionne toujours ;
   - verifier que `schema:check` Phase 01 passe ;
   - verifier qu'un run Phase 01 produit bien events, goals, context packs, model calls, sandbox smoke et memory smoke ;
   - figer les noms de tables et enums existants avant migration Phase 02.

2. Etendre le schema Prisma canonique :
   - ajouter `workflow_actions` ;
   - ajouter `triggers` ;
   - ajouter `work_sessions` ;
   - ajouter `decisions` ;
   - ajouter `role_snapshots` ;
   - ajouter `tool_calls` ;
   - completer les enums Goal, Trigger, WorkflowAction, Decision, WorkSession et ToolCall ;
   - conserver les champs Phase 01 sans rename destructif.

3. Generer une migration Prisma Phase 02 :
   - migration additive ;
   - aucune perte de donnees Phase 01 ;
   - index sur `run_id`, `goal_id`, `trigger_id`, `status`, `created_at` ;
   - contraintes FK lorsque le modele est stable ;
   - champs JSONB pour payloads structures.

4. Etendre le mirror SQLAlchemy :
   - refleter strictement les nouvelles tables ;
   - aligner noms de colonnes, nullabilite et enums ;
   - utiliser JSONB cote PostgreSQL ;
   - ajouter relations utiles sans faire dependre la logique metier de lazy loading implicite.

5. Remplacer ou completer le check anti-drift :
   - creer `scripts/check_phase02_schema_alignment.py` ;
   - verifier toutes les tables Phase 01 + Phase 02 ;
   - verifier les colonnes minimales ;
   - verifier les enums critiques si faisable ;
   - faire echouer le script en cas d'ecart non documente.

6. Ajouter les repositories persistence :
   - `GoalRepository` ;
   - `TriggerRepository` ;
   - `WorkflowActionRepository` ;
   - `WorkSessionRepository` ;
   - `DecisionRepository` ;
   - `RoleSnapshotRepository` ;
   - `ToolCallRepository` ;
   - garder `EventStore` comme unique chemin d'ecriture d'events.

7. Implementer `GoalEngine` :
   - creation de sous-objectifs ;
   - changement de statut ;
   - validation des transitions autorisees ;
   - ecriture obligatoire dans `goal_status_history` ;
   - ecriture obligatoire d'un event `goal_status_changed` ;
   - gestion `parent_goal_id` ;
   - gestion `priority` ;
   - gestion `blockers` ;
   - gestion `validation_criteria` ;
   - calcul du statut agrege simple d'un parent.

8. Implementer les statuts V1 :
   - `not_started` ;
   - `in_progress` ;
   - `blocked` ;
   - `needs_input` ;
   - `needs_review` ;
   - `needs_arbitration` ;
   - `validated` ;
   - `rejected` ;
   - `superseded` ;
   - `cancelled`.

9. Implementer les priorites V1 :
   - `required` ;
   - `recommended` ;
   - `optional` ;
   - `experimental`.

10. Implementer les validation criteria minimaux :
    - criteres stockes en JSON ;
    - evaluation deterministe simple ;
    - statut `needs_review` si les criteres sont remplis mais non valides ;
    - statut `blocked` si un blocker critique est present ;
    - pas de scoring qualite avance.

11. Implementer le trigger engine :
    - deriver `goal_blocked` quand un objectif passe a `blocked` ;
    - deriver `goal_ready_for_review` quand un objectif passe a `needs_review` ;
    - deriver `goal_needs_arbitration` quand un objectif passe a `needs_arbitration` ;
    - deriver `decision_proposed` quand une decision est creee en `proposed` ;
    - deriver `all_required_goals_validated` seulement comme stub controle ;
    - utiliser un `dedupe_key` stable par transition ou source pour eviter les triggers dupliques ;
    - persister chaque trigger dans `triggers` ;
    - ecrire un event `trigger_created`.

12. Implementer le Run Coordinator initial :
    - charger l'etat courant du run ;
    - lire les triggers ouverts ;
    - decider uniquement des actions operationnelles ;
    - ne pas decider du fond produit, tech ou marketing ;
    - creer des `workflow_actions` depuis les triggers ;
    - utiliser un `dedupe_key` stable par trigger/action pour eviter les actions equivalentes ;
    - ecrire un event `workflow_action_created`.

13. Implementer les `workflow_actions` limitees :
    - `work_session` reel minimal ;
    - `review_task` comme action persistee et observable, execution limitee ;
    - `decision_arbitration` minimal via Decision Packet propose ;
    - `run_finalization` stub controle pour `all_required_goals_validated` ;
    - tout autre action type reste declare mais non executable.

14. Implementer l'action dispatcher :
    - dispatcher idempotent ;
    - refus explicite des action types non supportes ;
    - transitions `pending -> running -> completed` ou `failed` ;
    - payload d'entree et de sortie persiste ;
    - ne pas creer deux Work Sessions, Decisions ou Tool Calls pour la meme `workflow_action` ;
    - events `workflow_action_started`, `workflow_action_completed`, `workflow_action_failed`.

15. Implementer Work Sessions minimales :
    - creation depuis une action `work_session` ;
    - `owner_agent_id` obligatoire ;
    - `goal_id` obligatoire ;
    - `title` ;
    - `status` ;
    - `summary` ;
    - `rollup_report` placeholder ;
    - events `work_session_started` et `work_session_completed`.

16. Implementer Decision Packets minimaux :
    - creation d'une decision en `proposed` ;
    - lien optionnel a un goal ;
    - enum decision type alignee PRD ;
    - types effectivement produits en Phase 02 limites a `workflow`, `product`, `technical`, `context`, `second_brain` ;
    - `rationale` obligatoire ;
    - `alternatives_considered` nullable ou vide ;
    - pas de validation automatique de fond par le Control Plane ;
    - event `decision_proposed`.

17. Ajouter Role Snapshots minimaux :
    - creer au moins `project_director_snapshot` ;
    - stocker un contenu compact en JSON ;
    - remplacer par supersession via `supersedes_snapshot_id` ;
    - integrer le dernier snapshot pertinent dans les Context Packs Phase 02.

18. Ajouter Tool Calls :
    - tracer les appels internes structurants comme tool calls si pertinents ;
    - inclure au minimum les appels du dispatcher a un outil interne ou sandbox ;
    - tracer `tool_name`, input, output summary, status, duration ;
    - ecrire l'event `tool_called`.

19. Creer le graph LangGraph `goal_control_plane_run` :
    - conserver `bootstrap_observable_run` comme smoke ;
    - ajouter un graph oriente Goal Engine ;
    - utiliser `Project Director` comme seul agent de fond reel ;
    - utiliser le Run Coordinator comme composant de controle, pas comme agent de fond ;
    - borner le nombre d'iterations pour eviter les boucles infinies.

20. Definir les nodes du graph Phase 02 :
    - `load_run_state` ;
    - `create_or_load_global_goal` ;
    - `project_director_decompose_goals` ;
    - `persist_child_goals` ;
    - `evaluate_goals` ;
    - `derive_triggers` ;
    - `coordinate_actions` ;
    - `dispatch_next_action` ;
    - `open_minimal_work_session` ;
    - `propose_minimal_decision` ;
    - `update_role_snapshot` ;
    - `persist_metrics` ;
    - `finish_or_pause_control_loop`.

21. Etendre Dramatiq :
    - garder `start_run` ;
    - `start_run(run_id)` lit `runs.mode` ou `runs.config.graph_mode` pour choisir le graph ;
    - en Phase 02, le mode par defaut est `goal_control_plane` ;
    - `bootstrap_observable_run` reste executable via `mode=bootstrap_observable` pour smoke technique ;
    - ajouter `continue_run(run_id)` ;
    - ajouter `run_work_session(work_session_id)` si utile ;
    - assurer que les jobs ecrivent erreurs et stop reasons ;
    - ne jamais laisser un run bloque sans event explicite.

22. Etendre FastAPI :
    - `GET /runs/{run_id}/goals` ;
    - `POST /runs/{run_id}/goals` pour usage interne ou test controle, toujours via `GoalEngine` ;
    - `GET /runs/{run_id}/triggers` ;
    - `GET /runs/{run_id}/workflow-actions` ;
    - `GET /runs/{run_id}/work-sessions` ;
    - `GET /runs/{run_id}/decisions` ;
    - `GET /runs/{run_id}/control-plane` ;
    - endpoints de mutation reserves aux tests ou a l'orchestrator si l'API publique n'est pas encore prete ;
    - endpoints de mutation desactives par defaut ou proteges par `ENABLE_INTERNAL_CONTROL_API=true` ;
    - aucun endpoint ne modifie directement `goals.status`.

23. Etendre le Context Broker :
    - inclure objectifs actifs ;
    - inclure decisions proposees ou validees pertinentes ;
    - inclure role snapshot le plus recent ;
    - inclure events recents utiles ;
    - exclure les details bruts non necessaires ;
    - tracer toutes les sources dans `context_packs.input_sources`.

24. Etendre les configs :
    - `packages/config/goals.yaml` avec statuts, priorites, transitions autorisees ;
    - `packages/config/triggers.yaml` avec triggers actifs Phase 02 ;
    - `packages/config/observability.yaml` avec nouveaux event types ;
    - `packages/config/dashboard.yaml` avec vues Phase 02 activees ;
    - `packages/config/autonomy.yaml` avec actions dangereuses desactivees.

25. Etendre le dashboard :
    - ajouter page Goals ;
    - enrichir timeline avec triggers et workflow actions ;
    - ajouter blocs Actions, Triggers, Work Sessions, Decisions dans le detail run ;
    - afficher les liens de causalite trigger -> action -> work session ou decision ;
    - afficher payload JSON repliable ;
    - afficher erreurs et actions refusees.

26. Ajouter tests unitaires orchestrator :
    - transitions Goal Engine ;
    - creation parent/child goals ;
    - blockers ;
    - validation criteria ;
    - historique de statut ;
    - derivation de triggers ;
    - creation de workflow actions ;
    - dispatcher idempotent ;
    - relancer deux fois le trigger engine ne cree pas deux triggers pour la meme transition ;
    - relancer deux fois le Run Coordinator ne cree pas deux workflow actions equivalentes ;
    - relancer deux fois le dispatcher ne cree pas deux Work Sessions ou Decisions pour la meme action ;
    - Work Session minimale ;
    - Decision Packet minimal ;
    - Role Snapshot ;
    - Tool Call ;
    - schema alignment Phase 02.

27. Ajouter tests graph :
    - `bootstrap_observable_run` continue de passer ;
    - `goal_control_plane_run` avec OpenRouter mocke ;
    - graph cree des sous-objectifs ;
    - graph derive un trigger ;
    - graph cree une workflow action ;
    - graph ouvre une Work Session ;
    - graph propose une decision ;
    - graph ecrit les events attendus.

28. Ajouter tests API :
    - consultation goals ;
    - consultation triggers ;
    - consultation workflow actions ;
    - consultation work sessions ;
    - consultation decisions ;
    - consultation control plane aggregate.

29. Ajouter tests dashboard :
    - `/runs/[runId]/goals` rend sans crash ;
    - timeline affiche events, triggers et actions ;
    - detail run affiche Work Sessions ;
    - detail run affiche Decisions ;
    - payloads JSON invalides ou vides ne cassent pas l'UI ;
    - etats `failed` et `blocked` sont visibles.

30. Realiser la validation end-to-end Phase 02 :
    - demarrer PostgreSQL/Redis ;
    - appliquer migrations ;
    - executer `schema:check` Phase 02 ;
    - lancer FastAPI ;
    - lancer worker Dramatiq ;
    - lancer dashboard ;
    - creer un run ;
    - verifier un vrai appel OpenRouter via Model Router ;
    - verifier creation de sous-objectifs ;
    - forcer ou obtenir un objectif `needs_review` ou `blocked` ;
    - verifier trigger ;
    - verifier workflow action ;
    - verifier Work Session ;
    - verifier Decision Packet ;
    - verifier timeline dashboard complete.

## Modele de donnees concerne

Phase 02 ajoute les tables critiques qui etaient explicitement hors Phase 01.

Tables ajoutees :

- `workflow_actions` ;
- `triggers` ;
- `work_sessions` ;
- `decisions` ;
- `role_snapshots` ;
- `tool_calls`.

Tables Phase 01 etendues ou utilisees :

- `runs` ;
- `agents` ;
- `agent_sessions` ;
- `goals` ;
- `goal_status_history` ;
- `events` ;
- `context_packs` ;
- `model_calls` ;
- `metrics_snapshots` ;
- `sandbox_sessions` ;
- `sandbox_commands` ;
- `capability_grants`.

`workflow_actions` doit contenir au minimum :

- `id` ;
- `run_id` ;
- `trigger_id` nullable ;
- `dedupe_key` ;
- `action_type` ;
- `requested_by` ;
- `assigned_to` nullable ;
- `status` ;
- `reason` ;
- `input_payload` ;
- `output_payload` ;
- `started_at` ;
- `ended_at` ;
- `created_at`.

Contraintes d'idempotence :

- `dedupe_key` est obligatoire pour toute action creee par le Run Coordinator ;
- une action equivalente depuis le meme trigger ne doit pas etre creee deux fois ;
- si `trigger_id` est non nullable, viser une unicite logique `(trigger_id, action_type, dedupe_key)`.

Statuts minimum :

- `pending` ;
- `running` ;
- `completed` ;
- `failed` ;
- `cancelled` ;
- `skipped`.

Action types Phase 02 executables :

- `work_session` ;
- `review_task` limite ;
- `decision_arbitration` minimal ;
- `run_finalization` stub controle.

Action types declares mais non executables :

- `subagent_task` ;
- `cross_team_discussion` ;
- `research_task` ;
- `repo_exploration` ;
- `prototype_task` ;
- `context_compression` ;
- `second_brain_update`.

`triggers` doit contenir au minimum :

- `id` ;
- `run_id` ;
- `source_event_id` nullable ;
- `trigger_type` ;
- `source_type` ;
- `source_id` ;
- `dedupe_key` ;
- `status` ;
- `reason` ;
- `payload` ;
- `created_at` ;
- `resolved_at`.

Contraintes d'idempotence :

- `dedupe_key` identifie la transition ou la source ayant produit le trigger ;
- viser une unicite logique `(run_id, trigger_type, source_type, source_id, dedupe_key)` ;
- relancer le trigger engine ne doit pas recreer un trigger deja ouvert/resolu pour la meme transition.

Statuts minimum :

- `open` ;
- `resolved` ;
- `ignored` ;
- `failed`.

Triggers Phase 02 fonctionnels :

- `goal_blocked` ;
- `goal_ready_for_review` ;
- `goal_needs_arbitration` ;
- `decision_proposed`.

Trigger Phase 02 stub :

- `all_required_goals_validated`.

`work_sessions` doit contenir au minimum :

- `id` ;
- `run_id` ;
- `workflow_action_id` nullable ;
- `owner_agent_id` ;
- `goal_id` ;
- `title` ;
- `status` ;
- `summary` ;
- `started_at` ;
- `ended_at` ;
- `rollup_report`.

Statuts minimum :

- `created` ;
- `running` ;
- `completed` ;
- `failed` ;
- `cancelled`.

`decisions` doit contenir au minimum :

- `id` ;
- `run_id` ;
- `workflow_action_id` nullable ;
- `goal_id` nullable ;
- `title` ;
- `description` ;
- `status` ;
- `decision_type` ;
- `owner_agent_id` ;
- `rationale` ;
- `alternatives_considered` ;
- `supersedes_decision_id` nullable ;
- `created_at` ;
- `validated_at` nullable.

Statuts minimum :

- `proposed` ;
- `validated` ;
- `rejected` ;
- `superseded` ;
- `deprecated`.

Types declares :

- `product` ;
- `technical` ;
- `marketing` ;
- `architecture` ;
- `workflow` ;
- `sandbox` ;
- `context` ;
- `second_brain`.

Types produits en Phase 02 :

- `workflow` ;
- `product` ;
- `technical` ;
- `context` ;
- `second_brain`.

`role_snapshots` doit contenir au minimum :

- `id` ;
- `run_id` ;
- `role` ;
- `content` ;
- `token_estimate` ;
- `created_at` ;
- `supersedes_snapshot_id`.

Roles Phase 02 :

- `project_director` ;
- `control_plane`.

`tool_calls` doit contenir au minimum :

- `id` ;
- `run_id` ;
- `workflow_action_id` nullable ;
- `agent_session_id` nullable ;
- `tool_name` ;
- `input_payload` ;
- `output_summary` ;
- `output_payload` ;
- `status` ;
- `started_at` ;
- `ended_at` ;
- `duration_ms`.

`goals` doit etre verifie et complete si Phase 01 ne contient pas encore tous les champs necessaires :

- `parent_goal_id` ;
- `participants` ;
- `validation_criteria` ;
- `blockers` ;
- `validated_at`.

`goal_status_history` devient obligatoire pour toute transition, y compris les transitions creees par tests ou API interne.

`events` reste append-only. Toute creation ou transition significative doit avoir un event lisible dans le dashboard.

## LangGraph et Control Plane

Phase 02 conserve deux graphes :

- `bootstrap_observable_run` ;
- `goal_control_plane_run`.

`bootstrap_observable_run` reste le smoke technique herite de Phase 01. Il doit continuer a prouver :

- FastAPI -> Dramatiq -> LangGraph ;
- OpenRouter reel via Model Router ;
- sandbox smoke ;
- memory smoke ;
- event timeline minimale.

`goal_control_plane_run` devient le graph principal de Phase 02.

Responsabilites du nouveau graph :

- charger l'etat persistant du run ;
- creer ou completer les sous-objectifs initiaux ;
- evaluer les objectifs ;
- deriver des triggers ;
- creer des workflow actions ;
- dispatcher une action supportee ;
- ouvrir une Work Session minimale ;
- proposer une Decision Packet minimale ;
- ecrire role snapshot et metrics ;
- terminer ou mettre en pause la boucle de controle avec une raison explicite.

Le Run Coordinator :

- observe l'etat ;
- lit les goals et triggers ;
- cree des actions operationnelles ;
- ne valide pas les decisions de fond ;
- ne remplace pas Project Director ;
- ecrit ses decisions operationnelles dans `workflow_actions.reason`.

L'action dispatcher :

- execute uniquement les actions autorisees Phase 02 ;
- refuse explicitement les actions non supportees ;
- est idempotent ;
- ecrit les transitions de statut ;
- ecrit les events correspondants.

Conditions de boucle :

- nombre d'iterations borne par config ;
- pas de boucle infinie trigger/action ;
- chaque trigger traite passe a `resolved`, `ignored` ou `failed` ;
- chaque action creee finit en `completed`, `failed`, `skipped` ou `cancelled`.

## Goal Engine, triggers et actions

Le Goal Engine Phase 02 doit devenir le point unique pour modifier les objectifs.

Regles :

- aucune transition de statut directe hors Goal Engine ;
- toute transition ecrit `goal_status_history` ;
- toute transition ecrit un event ;
- les blockers sont persistes dans `goals.blockers` ;
- les validation criteria sont persistes dans `goals.validation_criteria` ;
- les sous-objectifs heritent du `run_id` du parent ;
- un goal parent peut etre evalue a partir de ses enfants, mais ne doit pas etre valide automatiquement pour les decisions de fond.

Transitions autorisees minimum :

- `not_started -> in_progress` ;
- `in_progress -> needs_review` ;
- `in_progress -> blocked` ;
- `in_progress -> needs_input` ;
- `blocked -> in_progress` ;
- `blocked -> needs_input` ;
- `needs_input -> in_progress` ;
- `needs_input -> cancelled` ;
- `needs_review -> validated` ;
- `needs_review -> needs_arbitration` ;
- `needs_arbitration -> in_progress` ;
- `needs_arbitration -> validated` ;
- `not_started -> cancelled` ;
- `in_progress -> cancelled` ;
- `needs_review -> rejected` ;
- `validated -> superseded`.

Triggers :

- `goal_blocked` :
  - source : goal ;
  - condition : status devient `blocked` ;
  - action attendue : `work_session` ou `decision_arbitration` selon blocker.

- `goal_ready_for_review` :
  - source : goal ;
  - condition : status devient `needs_review` ;
  - action attendue : `review_task` limite ou Work Session de review minimale.

- `goal_needs_arbitration` :
  - source : goal ;
  - condition : status devient `needs_arbitration` ;
  - action attendue : `decision_arbitration`.

- `decision_proposed` :
  - source : decision ;
  - condition : decision creee en `proposed` ;
  - action attendue : observation dashboard et eventuelle arbitration ulterieure.

- `all_required_goals_validated` :
  - source : run ;
  - condition : tous les goals `required` sont `validated` ;
  - action Phase 02 : creer `run_finalization` en `skipped`, avec reason `phase_02_stub`, sans cloture finale V1 complete.

Actions Phase 02 :

- `work_session` :
  - cree une Work Session ;
  - associe owner et goal ;
  - produit un summary minimal ;
  - produit un rollup placeholder.

- `review_task` :
  - cree une action observable ;
  - ecrit uniquement `output_payload`, events et une recommandation operationnelle ;
  - peut proposer via Goal Engine un retour `in_progress` ou une transition vers `needs_arbitration` ;
  - ne valide ni ne rejette automatiquement le fond ;
  - ne produit pas encore de Review Report complet.

- `decision_arbitration` :
  - cree ou relie une Decision Packet ;
  - ne valide pas automatiquement la decision de fond.

- `run_finalization` :
  - stub controle ;
  - prouve que la condition est detectee ;
  - ne remplace pas la finalisation complete des phases futures.

## Work Sessions et decisions

Work Sessions Phase 02 :

- sont minimales ;
- sont liees a un goal ;
- ont un owner ;
- peuvent etre ouvertes par une workflow action ;
- produisent un summary ;
- produisent un `rollup_report` placeholder en JSON ;
- n'orchestrent pas encore des sous-agents specialises ;
- n'ont pas encore de contexte long persistant complexe.

Champs attendus dans `rollup_report` Phase 02 :

- `owner` ;
- `goal_id` ;
- `summary` ;
- `findings` ;
- `blockers` ;
- `decisions_proposed` ;
- `recommended_next_action` ;
- `phase_02_placeholder=true`.

Decision Packets Phase 02 :

- structurent une decision proposee ;
- restent minimaux ;
- peuvent etre crees par Project Director ou par une action `decision_arbitration` ;
- sont visibles dans timeline et dashboard ;
- ne declenchent pas encore de discussion multi-round ;
- ne generent pas encore d'artifacts.

Champs attendus dans le payload decisionnel :

- `title` ;
- `description` ;
- `decision_type` ;
- `status` ;
- `owner_agent_id` ;
- `rationale` ;
- `alternatives_considered` ;
- `risks` dans payload si non represente en colonne ;
- `impacted_goals` dans payload si utile ;
- `supersedes_decision_id` si applicable.

## Observabilite et dashboard

L'observabilite reste le produit principal.

Events minimum ajoutes en Phase 02 :

- `goal_child_created` ;
- `goal_status_changed` ;
- `goal_blocker_added` ;
- `trigger_created` ;
- `trigger_resolved` ;
- `workflow_action_created` ;
- `workflow_action_started` ;
- `workflow_action_completed` ;
- `workflow_action_failed` ;
- `workflow_action_skipped` ;
- `work_session_started` ;
- `work_session_completed` ;
- `decision_proposed` ;
- `role_snapshot_created` ;
- `tool_called` ;
- `control_loop_completed` ;
- `control_loop_paused`.

Dashboard Phase 02 :

- `/runs` reste la premiere vue ;
- `/runs/[runId]` affiche un resume Control Plane ;
- `/runs/[runId]/goals` affiche objectifs, parente, statuts, priorites, owners, blockers, validation criteria ;
- `/runs/[runId]/timeline` affiche events, triggers, workflow actions et decisions ;
- les sections suivantes peuvent etre dans l'overview ou en composants dedies :
  - Actions ;
  - Triggers ;
  - Work Sessions ;
  - Decisions.

La timeline doit permettre de suivre la chaine :

`goal_status_changed -> trigger_created -> workflow_action_created -> workflow_action_started -> work_session_started -> work_session_completed -> workflow_action_completed`

Le dashboard doit afficher :

- raison du trigger ;
- source du trigger ;
- action creee ;
- statut de l'action ;
- payload input/output ;
- Work Session liee ;
- Decision Packet lie ;
- erreur eventuelle ;
- timestamps.

Le dashboard ne doit pas devenir une landing page et ne doit pas introduire de vues marketing.

## Tests et verifications

Tests automatises minimum :

- schema alignment Phase 02 ;
- migration Prisma applicable sur DB vide ;
- migration Prisma applicable apres Phase 01 ;
- mirror SQLAlchemy aligne ;
- Goal Engine cree un child goal ;
- Goal Engine refuse une transition invalide ;
- Goal Engine ecrit `goal_status_history` ;
- Goal Engine ecrit event ;
- blocker declenche `goal_blocked` ;
- validation criteria remplis declenchent `goal_ready_for_review` ;
- transition vers `needs_arbitration` declenche `goal_needs_arbitration` ;
- Decision Packet declenche `decision_proposed` ;
- `all_required_goals_validated` cree seulement un stub controle ;
- Run Coordinator cree une workflow action depuis un trigger ;
- relancer deux fois le trigger engine ne cree pas deux triggers pour la meme transition ;
- relancer deux fois le Run Coordinator ne cree pas deux workflow actions equivalentes ;
- relancer deux fois le dispatcher ne cree pas deux Work Sessions ou Decisions pour la meme action ;
- dispatcher execute `work_session` ;
- dispatcher refuse une action non supportee ;
- dispatcher est idempotent ;
- Work Session minimale est persistee ;
- Decision Packet minimal est persiste ;
- Role Snapshot est persiste et supersede le precedent ;
- Tool Call est persiste ;
- graph `bootstrap_observable_run` passe toujours ;
- graph `goal_control_plane_run` passe avec OpenRouter mocke ;
- FastAPI expose les nouvelles consultations ;
- dashboard Goals rend sans crash ;
- dashboard timeline enrichie rend sans crash ;
- dashboard affiche les erreurs action/trigger.

Validation manuelle end-to-end obligatoire :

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
  -d '{"title":"Phase 02 Control Plane Smoke","mode":"goal_control_plane","initial_prompt":"Creer un mini-SaaS qui transforme des cours en fiches de revision."}'
```

Verifications DB attendues :

- un `run` existe ;
- un goal global existe ;
- plusieurs sous-objectifs existent ;
- au moins une ligne `goal_status_history` existe par transition ;
- au moins un trigger Phase 02 existe ;
- au moins une `workflow_action` existe ;
- au moins une `work_session` existe ;
- au moins une `decision` en `proposed` existe ;
- au moins un `role_snapshot` existe ;
- les events retracent la chaine causale ;
- les metrics snapshots restent crees.

Verifications dashboard attendues :

- `/runs` affiche le run ;
- `/runs/[runId]` affiche le resume ;
- `/runs/[runId]/goals` affiche la hierarchie d'objectifs ;
- timeline affiche trigger et action ;
- Work Session visible ;
- Decision Packet visible ;
- erreurs visibles si une action echoue.

## Criteres d'acceptation

Phase 02 est acceptee si :

- Prisma contient toutes les tables Phase 02 ;
- une migration Phase 02 existe ;
- SQLAlchemy reflete le schema Phase 02 ;
- `schema:check` couvre Phase 01 + Phase 02 ;
- `bootstrap_observable_run` fonctionne encore ;
- `goal_control_plane_run` existe et est utilise dans la validation Phase 02 ;
- le Goal Engine est le chemin unique de transition des goals ;
- les sous-objectifs parent/child sont persistes ;
- les statuts V1 sont supportes ;
- les priorites V1 sont supportees ;
- les blockers sont persistes ;
- les validation criteria sont persistes ;
- `goal_status_history` est ecrit a chaque transition ;
- `goal_blocked` fonctionne ;
- `goal_ready_for_review` fonctionne ;
- `goal_needs_arbitration` fonctionne ;
- `decision_proposed` fonctionne ;
- `all_required_goals_validated` existe en stub controle ;
- le Run Coordinator cree des workflow actions ;
- les triggers et workflow actions sont deduplicables via des cles persistantes ;
- les objets produits par action portent un lien causal vers `workflow_actions` quand applicable ;
- le dispatcher execute au moins `work_session` ;
- les actions non supportees sont refusees proprement ;
- une Work Session minimale peut etre creee et terminee ;
- une Decision Packet minimale peut etre proposee ;
- un Role Snapshot minimal est persiste ;
- les tool calls sont tracables ;
- les endpoints API de consultation existent ;
- le dashboard affiche goals, triggers, actions, work sessions et decisions ;
- la timeline permet de comprendre pourquoi une action a ete lancee ;
- le run end-to-end Phase 02 est reproductible depuis la documentation ;
- OpenRouter reel reste valide manuellement via Model Router ;
- aucune fonctionnalite Phase 03+ majeure n'est surconstruite.

## Risques et arbitrages

Risque : transformer Phase 02 en implementation complete de la hierarchie agents.
Arbitrage : garder Project Director comme seul agent de fond reel et introduire le Control Plane comme orchestration operationnelle.

Risque : le Control Plane decide du fond.
Arbitrage : le Run Coordinator peut declencher des actions, mais ne valide pas les choix produit, tech ou marketing.

Risque : boucle infinie triggers/actions.
Arbitrage : dispatcher idempotent, triggers resolus, limite d'iterations configurable, events explicites.

Risque : drift Prisma / SQLAlchemy.
Arbitrage : Prisma canonique, SQLAlchemy mirror, check Phase 02 obligatoire.

Risque : multiplication des actions non implementees.
Arbitrage : action types declares mais refuses explicitement tant qu'ils ne sont pas supportes.

Risque : Work Sessions trop ambitieuses.
Arbitrage : owner, goal, summary et rollup placeholder uniquement.

Risque : Decision Packets trop proches d'un systeme complet d'arbitrage.
Arbitrage : decision proposee et observable, validation de fond repoussee.

Risque : dashboard trop large.
Arbitrage : enrichir les vues run/timeline/goals avant d'ajouter des pages profondes.

Risque : Second Brain surconstruit.
Arbitrage : conserver le smoke local Phase 01 et ne pas reimplementer le systeme Obsidian complet.

## Preparation Phase 03

Phase 03 pourra s'appuyer sur Phase 02 pour introduire les premiers agents de domaine sans casser le socle.

Preparations attendues en fin de Phase 02 :

- Goal Engine stable ;
- triggers/actions observables ;
- Work Sessions minimales pretes a etre specialisees ;
- Decision Packets prets a etre consommes par Project Director ;
- Role Snapshots prets pour Product/CTO/Marketing/Review ;
- tool calls prets pour repo tools, web tools et sandbox tools ;
- dashboard capable de montrer la causalite du run.

Phase 03 devrait probablement couvrir :

- premiers supervisors Product et CTO ;
- vrais output contracts de reports ;
- Work Sessions specialisees par domaine ;
- Context Packs plus riches ;
- premieres reviews limitees ;
- preparation des artifacts sans encore viser tout le systeme de versioning final.
