# Phase 01 - Fondation observable en thin vertical slice

## Intention

Phase 01 doit prouver le premier objectif de developpement de Charlotte : une orchestration minimale, reelle et observable de bout en bout.

La phase est volontairement verrouillee comme une thin vertical slice : un seul graph LangGraph nomme `bootstrap_observable_run`, un seul agent reel `Project Director`, un seul appel modele reel via Model Router vers OpenRouter, une commande sandbox locale controlee, un smoke Second Brain local non bloquant, et un dashboard limite aux vues necessaires pour inspecter ce run.

A la fin de la phase, on doit pouvoir lancer un run depuis l'API, l'executer via Dramatiq, passer dans LangGraph, creer un objectif global, construire un Context Pack, faire un vrai appel modele via Model Router vers OpenRouter, executer une sandbox smoke command locale, produire un knowledge atom `RUN` candidat, persister toutes les traces dans PostgreSQL, puis observer le run dans un dashboard Next.js lisible.

Cette phase n'est pas l'architecture cible complete. Elle est le premier fil vertical observable sur lequel les phases suivantes viendront brancher le modele V1 complet.

## Perimetre

Phase 01 couvre :

- creation du monorepo Charlotte ;
- infra locale minimale PostgreSQL + Redis ;
- Prisma comme source canonique du schema DB ;
- SQLAlchemy comme mirror aligne cote orchestrator ;
- garde-fou anti-drift Prisma / SQLAlchemy ;
- FastAPI pour lancer et consulter un run ;
- Dramatiq worker pour executer le run hors requete HTTP ;
- un graph LangGraph unique nomme `bootstrap_observable_run` ;
- un agent reel unique : `Project Director` ;
- un appel modele reel via Model Router vers OpenRouter obligatoire dans le chemin nominal ;
- persistance minimale mais observable des runs, goals, context packs, model calls, events, sandbox smoke, capability grants, metrics et Second Brain smoke ;
- event log append-only ;
- configuration `.env.example` ;
- tous les fichiers `packages/config/*.yaml` prevus par le PRD, meme avec contenu minimal ;
- dashboard Next.js oriente lab avec runs, overview, timeline, context packs, model calls, sandbox smoke et memory smoke ;
- interface de sandbox provider avec provider local Phase 01 ;
- sandbox smoke command locale controlee et observable ;
- Second Brain local sans Obsidian, via dossier dedie et index fichier ;
- smoke Second Brain avec knowledge atom `RUN` candidat non bloquant ;
- documentation de la demo end-to-end observable.

## Hors perimetre

Phase 01 ne couvre pas :

- hierarchie complete Project Director / Product / CTO / Marketing / Review ;
- plusieurs agents reels ;
- sous-agents specialises ;
- Work Sessions ;
- artifacts ;
- artifact versioning ;
- Goal Engine avance ;
- triggers fonctionnels ;
- `workflow_actions` fonctionnels ;
- discussions structurees multi-rounds ;
- decisions structurees completes ;
- generation des artefacts V1 ;
- GitHub API, PR, commit, push ;
- Docker Sandboxes distant ;
- comparaison entre runs ;
- scoring qualite avance ;
- exports JSON/Markdown/CSV complets ;
- autonomie Git ;
- LangSmith hors preparation par env ;
- integration MCP/plugin Obsidian ;
- dashboard complet V1.

Le graph lineaire de Phase 01 sert uniquement de bootstrap observable. Il ne doit pas etre interprete comme la future orchestration cible.

## Pre-requis et decisions prises

Decisions deja actees :

- Charlotte est un monorepo.
- La V1 complete du PRD sera planifiee en 10 phases.
- Phase 01 vise une orchestration observable end-to-end.
- Phase 01 est une thin vertical slice.
- LangGraph est le coeur de l'orchestration agentique.
- Le graph Phase 01 s'appelle `bootstrap_observable_run`.
- OpenRouter est utilise avec de vrais appels des Phase 01, uniquement via un Model Router minimal.
- PostgreSQL est la verite runtime operationnelle.
- Prisma est la source canonique DB/migrations dans `apps/dashboard/prisma/schema.prisma`.
- SQLAlchemy est un mirror aligne cote orchestrator.
- Le sandbox provider Phase 01 est local, mais conserve l'interface provider.
- Le sandbox local Phase 01 execute une commande smoke controlee et observable.
- Le Second Brain de Charlotte est un dossier dedie gere par Charlotte, pas un vault Obsidian.
- Le Second Brain local reprend le modele boot/search/update/reflect, adapte a un store fichier/index local.
- Aucun MCP/plugin Obsidian n'est utilise en Phase 01.
- Le dashboard doit etre visible des le debut, oriente lab, pas landing page.

Pre-requis locaux :

- Node.js recent ;
- Python recent ;
- Docker ou equivalent pour PostgreSQL/Redis locaux ;
- une cle `OPENROUTER_API_KEY` valide ;
- acces reseau sortant pour OpenRouter.

## Livrables

Livrables attendus :

- `package.json` racine avec scripts de dev ;
- `.env.example` ;
- `infra/docker-compose.yml` ;
- `apps/dashboard/` initialise en Next.js TypeScript ;
- `apps/dashboard/prisma/schema.prisma` ;
- premiere migration Prisma ;
- `apps/orchestrator/` initialise en projet Python FastAPI ;
- `apps/orchestrator/charlotte/main.py` ;
- `apps/orchestrator/charlotte/api/routes_health.py` ;
- `apps/orchestrator/charlotte/api/routes_runs.py` ;
- `apps/orchestrator/charlotte/workers/broker.py` ;
- `apps/orchestrator/charlotte/workers/jobs.py` ;
- `apps/orchestrator/charlotte/graph/bootstrap_observable_run.py` ;
- `apps/orchestrator/charlotte/graph/state.py` ;
- `apps/orchestrator/charlotte/graph/nodes.py` ;
- `apps/orchestrator/charlotte/agents/project_director.py` ;
- `apps/orchestrator/charlotte/llm/model_router.py` ;
- `apps/orchestrator/charlotte/llm/openrouter.py` ;
- `apps/orchestrator/charlotte/context/broker.py` ;
- `apps/orchestrator/charlotte/persistence/models.py` ;
- `apps/orchestrator/charlotte/persistence/db.py` ;
- `apps/orchestrator/charlotte/persistence/event_store.py` ;
- `apps/orchestrator/charlotte/sandbox/providers/base.py` ;
- `apps/orchestrator/charlotte/sandbox/providers/local.py` ;
- `apps/orchestrator/charlotte/sandbox/manager.py` ;
- `apps/orchestrator/charlotte/second_brain/store.py` ;
- `apps/orchestrator/charlotte/second_brain/atoms.py` ;
- `scripts/check_phase01_schema_alignment.py` ;
- `packages/config/models.yaml` ;
- `packages/config/agents.yaml` ;
- `packages/config/capabilities.yaml` ;
- `packages/config/goals.yaml` ;
- `packages/config/triggers.yaml` ;
- `packages/config/sandbox.yaml` ;
- `packages/config/observability.yaml` ;
- `packages/config/autonomy.yaml` ;
- `packages/config/dashboard.yaml` ;
- `packages/shared-schemas/json-schema/context_pack.schema.json` ;
- `packages/shared-schemas/json-schema/knowledge_atom.schema.json` ;
- `docs/implementation/local_dev.md` ;
- `docs/implementation/first_observable_run.md` ;
- dashboard minimal sous `apps/dashboard/app/runs/` et `apps/dashboard/app/runs/[runId]/`.

## Plan d'implementation

1. Creer la structure monorepo racine :
   - `apps/dashboard` ;
   - `apps/orchestrator` ;
   - `packages/config` ;
   - `packages/prompts` ;
   - `packages/shared-schemas/json-schema` ;
   - `infra` ;
   - `docs/implementation` ;
   - `scripts`.

2. Ajouter les scripts racine :
   - `dev:dashboard` ;
   - `dev:orchestrator` ;
   - `dev:worker` ;
   - `db:migrate` ;
   - `db:studio` ;
   - `schema:check` ;
   - `test`.

3. Creer `.env.example` avec au minimum :
   - `DATABASE_URL` ;
   - `REDIS_URL` ;
   - `OPENROUTER_API_KEY` ;
   - `OPENROUTER_BASE_URL=https://openrouter.ai/api/v1` ;
   - `OPENROUTER_DEFAULT_MODEL` ;
   - `LANGSMITH_ENABLED=false` ;
   - `LANGSMITH_API_KEY` ;
   - `SECOND_BRAIN_ENABLED=true` ;
   - `SECOND_BRAIN_STORE_PATH=.charlotte/second-brain` ;
   - `SANDBOX_PROVIDER=local` ;
   - `SANDBOX_ROOT=.charlotte/sandboxes` ;
   - `LOG_LEVEL=debug` ;
   - `ENVIRONMENT=development`.

4. Creer `infra/docker-compose.yml` avec deux services obligatoires :
   - `postgres` ;
   - `redis`.

5. Initialiser `apps/dashboard` :
   - Next.js App Router ;
   - TypeScript ;
   - Tailwind ;
   - Prisma ;
   - layout sobre de laboratoire ;
   - aucune landing page marketing.

6. Creer `apps/dashboard/prisma/schema.prisma` comme source canonique Phase 01.

7. Ajouter les tables Prisma Phase 01 :
   - `Run` ;
   - `Agent` ;
   - `AgentSession` ;
   - `Goal` ;
   - `GoalStatusHistory` ;
   - `Event` ;
   - `ContextPack` ;
   - `ModelCall` ;
   - `MetricsSnapshot` ;
   - `SandboxSession` ;
   - `SandboxCommand` ;
   - `CapabilityGrant` ;
   - `KnowledgeAtom` ;
   - `SecondBrainUpdate`.

8. Ajouter les enums Prisma necessaires :
   - `RunStatus` ;
   - `AgentSessionStatus` ;
   - `GoalStatus` ;
   - `GoalPriority` ;
   - `EventType` ;
   - `ContextPackType` ;
   - `ModelCallStatus` ;
   - `SandboxSessionStatus` ;
   - `SandboxCommandStatus` ;
   - `CapabilityGrantStatus` ;
   - `KnowledgeAtomType` ;
   - `KnowledgeAtomStatus` ;
   - `SecondBrainUpdateStatus`.

9. Generer la premiere migration Prisma et verifier que PostgreSQL est la source operationnelle.

10. Initialiser `apps/orchestrator` :
    - FastAPI ;
    - SQLAlchemy ;
    - Pydantic ;
    - Dramatiq ;
    - LangGraph ;
    - Model Router minimal et client HTTP OpenRouter ;
    - pytest.

11. Implementer `apps/orchestrator/charlotte/config/settings.py` :
    - lecture env ;
    - validation des variables obligatoires ;
    - chemins vers `packages/config/*.yaml` ;
    - configuration OpenRouter ;
    - configuration Second Brain local ;
    - configuration sandbox provider.

12. Creer tous les fichiers `packages/config/*.yaml` du PRD avec contenu minimal :
    - `models.yaml` : route `project_director`, modele primaire, modele fallback optionnel, parametres ;
    - `agents.yaml` : `project_director` active, autres roles declares mais desactives ;
    - `capabilities.yaml` : capabilities Phase 01, dont `run_shell` pour sandbox smoke ;
    - `goals.yaml` : statuts et priorites, validation globale minimale ;
    - `triggers.yaml` : types PRD declares, execution desactivee en Phase 01 ;
    - `sandbox.yaml` : provider `local`, commande smoke autorisee ;
    - `observability.yaml` : event types, payload level, timeline page size ;
    - `autonomy.yaml` : autonomie dangereuse desactivee ;
    - `dashboard.yaml` : vues Phase 01 activees.

13. Implementer le mirror SQLAlchemy dans `apps/orchestrator/charlotte/persistence/models.py` :
    - noms de tables identiques a Prisma ;
    - colonnes alignees ;
    - JSON stocke en `JSONB` cote PostgreSQL ;
    - timestamps coherents ;
    - aucune divergence volontaire sans documentation.

14. Creer `scripts/check_phase01_schema_alignment.py` :
    - liste explicite des tables Phase 01 attendues ;
    - liste explicite des colonnes minimales par table ;
    - inspection PostgreSQL apres migration ;
    - echec si une table attendue est absente ;
    - echec si une colonne attendue est absente ;
    - sortie lisible pour savoir si l'ecart vient de Prisma ou du mirror SQLAlchemy.

15. Ajouter un test `test_schema_alignment.py` cote orchestrator qui execute ou couvre la meme logique que `scripts/check_phase01_schema_alignment.py`.

16. Implementer `EventStore` dans `apps/orchestrator/charlotte/persistence/event_store.py` :
    - methode `append_event` ;
    - event log append-only ;
    - aucun update/delete sur `events` ;
    - payload JSON detaille ;
    - summary court pour timeline dashboard.

17. Creer les routes FastAPI :
    - `GET /health` ;
    - `POST /runs` ;
    - `GET /runs/{run_id}` ;
    - `GET /runs/{run_id}/timeline` ;
    - `GET /runs/{run_id}/context-packs` ;
    - `GET /runs/{run_id}/model-calls` ;
    - `GET /runs/{run_id}/sandbox` ;
    - `GET /runs/{run_id}/memory`.

18. Implementer `POST /runs` :
    - cree un `Run` en statut `created` ;
    - cree un objectif global `Goal` en statut `not_started` ;
    - cree `goal_status_history` ;
    - ecrit `run_created` et `goal_created` ;
    - enqueue un job Dramatiq `start_run` ;
    - retourne `run_id`.

19. Configurer Dramatiq :
    - broker Redis dans `apps/orchestrator/charlotte/workers/broker.py` ;
    - job `start_run(run_id)` dans `apps/orchestrator/charlotte/workers/jobs.py` ;
    - logs structures pour debut, succes et erreur.

20. Creer le graph LangGraph unique `bootstrap_observable_run` :
    - fichier `apps/orchestrator/charlotte/graph/bootstrap_observable_run.py` ;
    - etat `RunGraphState` ;
    - node `load_run` ;
    - node `mark_goal_in_progress` ;
    - node `create_context_pack` ;
    - node `call_project_director` ;
    - node `run_sandbox_smoke` ;
    - node `write_second_brain_run_atom` ;
    - node `persist_metrics` ;
    - node `finish_run`.

21. Definir `RunGraphState` avec :
    - `run_id` ;
    - `goal_id` ;
    - `initial_prompt` ;
    - `context_pack_id` ;
    - `agent_id` ;
    - `agent_session_id` ;
    - `model_call_id` ;
    - `sandbox_session_id` ;
    - `sandbox_command_id` ;
    - `knowledge_atom_id` ;
    - `second_brain_update_id` ;
    - `model_output` ;
    - `events_written` ;
    - `errors`.

22. Implementer `mark_goal_in_progress` :
    - passe le goal global de `not_started` a `in_progress` ;
    - ecrit `goal_status_history` ;
    - ecrit `goal_status_changed` ;
    - prouve le modele goal-driven sans implementer le Goal Engine avance.

23. Creer le `ContextBroker` minimal :
    - construit un Context Pack `task` ;
    - inclut objectif global, prompt initial, contraintes Phase 01 et consigne de sortie ;
    - inclut un extrait Second Brain local si disponible ;
    - estime grossierement les tokens ;
    - persiste en DB ;
    - ecrit `context_pack_created`.

24. Creer l'agent reel unique `Project Director` :
    - configuration dans `packages/config/agents.yaml` ;
    - prompt dans `packages/prompts/agents/project_director.md` ;
    - role limite a Phase 01 : synthetiser l'idee, proposer 3 sous-objectifs candidats, signaler 1 risque.

25. Creer le Model Router minimal et le client OpenRouter :
    - `ModelRouter.chat_for_agent` comme unique entree LLM agentique ;
    - route Phase 01 unique `project_director` ;
    - event `model_routed` avant l'appel provider ;
    - refus d'appel si `agent_id` ou `role` non declare ;
    - client HTTP OpenRouter prive au module LLM, non appele directement par les agents ;
    - `chat_completion` ;
    - modele lu depuis `packages/config/models.yaml` ou env fallback ;
    - timeout configure ;
    - capture latence ;
    - capture usage tokens si retourne ;
    - estimation cout nullable en Phase 01 ;
    - persistance `model_calls` ;
    - event `model_call_started` ;
    - event `model_call_completed` ou `model_call_failed`.

26. Implementer la gestion d'erreur OpenRouter :
    - creer une ligne `model_calls` meme en echec ;
    - `status=failed` ;
    - `latency_ms` renseigne si mesurable ;
    - `params` contenant role, route, modele, timeout et payload d'erreur nettoye ;
    - event `model_call_failed` ;
    - `Run.status=failed` ;
    - `Run.stop_reason=openrouter_error` ;
    - event `run_failed` avec payload erreur ;
    - aucune erreur silencieuse.

27. Definir le comportement de `call_project_director` :
    - un seul appel via Model Router vers OpenRouter necessaire ;
    - pas de fallback multi-call en Phase 01 ;
    - sortie courte structuree ;
    - persistance `AgentSession` ;
    - events `agent_started` et `agent_completed`.

28. Implementer `finish_run` :
    - si succes, `Run.status=completed` ;
    - `Run.final_summary` rempli ;
    - goal global passe de `in_progress` a `validated` ;
    - `goal_status_history` ecrit ;
    - event `goal_status_changed` ;
    - event `run_completed`.
    - si echec, utiliser la politique `run_failed`.

29. Creer l'interface sandbox provider :
    - `create_session` ;
    - `run_command` ;
    - `read_file` ;
    - `write_file` ;
    - `list_files` ;
    - `destroy`.

30. Implementer `LocalSandboxProvider` minimal :
    - racine dediee sous `.charlotte/sandboxes/{session_id}` ;
    - pas d'acces libre au repo hote par defaut ;
    - commande smoke allowlistee depuis `packages/config/sandbox.yaml` ;
    - exemple : `python -c "print('charlotte-sandbox-smoke')"` ;
    - stdout/stderr captures avec preview ;
    - duration et exit code persistes.

31. Implementer `run_sandbox_smoke` :
    - cree `sandbox_sessions` ;
    - cree `capability_grants` avec `requested_capabilities=["run_shell"]`, `granted_capabilities=["run_shell"]` ;
    - execute la commande smoke locale controlee ;
    - cree `sandbox_commands` ;
    - ecrit `sandbox_session_started` ;
    - ecrit `capability_grant_created` ;
    - ecrit `sandbox_command_executed` ;
    - n'influence pas la reussite du run si la commande smoke echoue, mais l'echec doit etre visible.

32. Creer le Second Brain local minimal :
    - dossier `.charlotte/second-brain` ;
    - sous-dossiers `notes`, `index`, `handoffs` ;
    - fichier `state-of-the-union.md` ;
    - fichier `index/notes.json` ;
    - aucun MCP ;
    - aucun plugin Obsidian ;
    - aucune dependance a un vault externe.

33. Implementer `apps/orchestrator/charlotte/second_brain/store.py` :
    - `boot` ;
    - `search` ;
    - `update` ;
    - `reflect`.

34. Cadrer les types Second Brain Phase 01 :
    - `DEC` pour decision ;
    - `INV` pour invariant ;
    - `BRN` pour brainstorm ;
    - `GOT` pour piege/risque ;
    - `PAT` pour pattern ;
    - `RUN` pour resume de run ;
    - `AGT` pour playbook agent.

35. Implementer le RAS gate Second Brain :
    - ne pas creer de note pour chaque micro-evenement ;
    - Phase 01 cree seulement un `RUN` atom candidat si le run a produit un resume utile ;
    - si le resume est vide ou le run echoue trop tot, creer `second_brain_updates.status=skipped` ;
    - toujours ecrire des events explicites.

36. Implementer `write_second_brain_run_atom` :
    - cree un `knowledge_atoms` de type `RUN`, statut `candidate` ;
    - source `run` ;
    - source_id `run_id` ;
    - tags minimaux ;
    - payload contenant resume et lien vers le context pack/model call ;
    - cree `second_brain_updates` ;
    - ecrit `knowledge_atom_created` ;
    - ecrit `second_brain_update_created`.

37. Ajouter un handoff court local :
    - fichier sous `.charlotte/second-brain/handoffs/` ;
    - 5 a 10 lignes max ;
    - contenu : fait, en suspens, signal ;
    - non bloquant ;
    - reference dans `second_brain_updates.created_notes` si cree.

38. Creer `packages/shared-schemas/json-schema/context_pack.schema.json` :
    - type ;
    - sources ;
    - content ;
    - token estimate ;
    - run_id ;
    - goal_id.

39. Creer `packages/shared-schemas/json-schema/knowledge_atom.schema.json` :
    - type ;
    - title ;
    - summary ;
    - status ;
    - source ;
    - source_id ;
    - tags ;
    - payload.

40. Creer le dashboard `/runs` :
    - liste des runs depuis PostgreSQL via Prisma ;
    - status ;
    - titre ;
    - date ;
    - duree si disponible ;
    - tokens si disponibles ;
    - lien vers detail.

41. Creer le dashboard `/runs/[runId]` :
    - status du run ;
    - objectif global ;
    - final summary ;
    - stop reason ;
    - tokens ;
    - nombre d'appels modeles ;
    - nombre de context packs ;
    - statut sandbox smoke ;
    - statut memory smoke.

42. Creer la timeline dans `/runs/[runId]` :
    - events tries chronologiquement ;
    - badge par type ;
    - source ;
    - summary visible ;
    - payload JSON consultable en detail repliable.

43. Ajouter une section `Context Packs` dans le dashboard run :
    - type ;
    - agent ;
    - token estimate ;
    - sources utilisees ;
    - contenu consultable.

44. Ajouter une section `Model Calls` :
    - provider ;
    - model ;
    - status ;
    - input/output tokens ;
    - latency ;
    - cout estime si connu ;
    - erreur visible si `failed`.

45. Ajouter une section `Sandbox Smoke` :
    - provider ;
    - session status ;
    - capability grant ;
    - commande executee ;
    - exit code ;
    - stdout/stderr preview ;
    - duree.

46. Ajouter une section `Memory Smoke` :
    - knowledge atoms crees ou skipped ;
    - second brain update status ;
    - notes/handoff crees si applicable ;
    - warnings.

47. Ecrire `docs/implementation/local_dev.md` :
    - installation ;
    - env ;
    - lancement PostgreSQL/Redis ;
    - migrations Prisma ;
    - check schema alignment ;
    - lancement FastAPI ;
    - lancement worker ;
    - lancement dashboard.

48. Ecrire `docs/implementation/first_observable_run.md` :
    - commande curl `POST /runs` ;
    - URL dashboard ;
    - evenements attendus ;
    - lignes DB a verifier ;
    - sandbox smoke attendu ;
    - memory smoke attendu ;
    - erreurs frequentes OpenRouter/env.

49. Ajouter tests unitaires orchestrator :
    - settings ;
    - event store append ;
    - context broker minimal ;
    - OpenRouter mock succes ;
    - OpenRouter mock echec ;
    - sandbox smoke local ;
    - Second Brain RAS gate ;
    - graph `bootstrap_observable_run` avec client LLM mocke ;
    - schema alignment.

50. Ajouter tests dashboard minimaux :
    - Prisma client instanciable ;
    - page `/runs` rend sans crash ;
    - page `/runs/[runId]` rend overview/timeline ;
    - composants JSON payload robustes ;
    - affichage model call failed ;
    - affichage sandbox smoke ;
    - affichage memory smoke.

51. Faire la validation end-to-end :
    - demarrer PostgreSQL/Redis ;
    - appliquer migration Prisma ;
    - executer `schema:check` ;
    - lancer FastAPI ;
    - lancer Dramatiq worker ;
    - lancer dashboard ;
    - creer un run via API ;
    - verifier un vrai appel OpenRouter via Model Router ;
    - verifier une sandbox command locale ;
    - verifier un knowledge atom `RUN` candidat ou update skipped justifie ;
    - verifier les lignes DB ;
    - verifier le dashboard.

## Modele de donnees concerne

Phase 01 implemente un sous-ensemble strict du modele V1, avec noms compatibles avec le PRD.

Tables obligatoires Phase 01 :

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
- `second_brain_updates`.

Tables explicitement hors Phase 01 :

- `workflow_actions` ;
- `triggers` ;
- `work_sessions` ;
- `decisions` ;
- `artifacts` ;
- `artifact_versions` ;
- `discussions` ;
- `discussion_rounds` ;
- `role_snapshots` ;
- `tool_calls`.

`runs` doit contenir au minimum :

- `id` ;
- `title` ;
- `initial_prompt` ;
- `mode` ;
- `status` ;
- `global_goal` ;
- `config` ;
- `started_at` ;
- `ended_at` ;
- `budget_tokens` ;
- `budget_cost` ;
- `budget_time_seconds` ;
- `final_summary` ;
- `stop_reason` ;
- `created_at` ;
- `updated_at`.

`goals` doit contenir au minimum :

- `id` ;
- `run_id` ;
- `parent_goal_id` ;
- `title` ;
- `description` ;
- `status` ;
- `priority` ;
- `owner_agent_id` ;
- `participants` ;
- `validation_criteria` ;
- `blockers` ;
- `created_by` ;
- `created_at` ;
- `updated_at` ;
- `validated_at`.

`goal_status_history` doit contenir au minimum :

- `id` ;
- `goal_id` ;
- `previous_status` ;
- `new_status` ;
- `reason` ;
- `changed_by` ;
- `created_at`.

`events` doit etre append-only et contenir au minimum :

- `id` ;
- `run_id` ;
- `source_type` ;
- `source_id` ;
- `event_type` ;
- `summary` ;
- `payload` ;
- `created_at`.

`context_packs` doit contenir au minimum :

- `id` ;
- `run_id` ;
- `agent_id` ;
- `goal_id` ;
- `context_type` ;
- `input_sources` ;
- `content` ;
- `token_estimate` ;
- `created_by` ;
- `created_at`.

`model_calls` doit contenir au minimum :

- `id` ;
- `run_id` ;
- `agent_session_id` ;
- `provider` ;
- `model` ;
- `input_tokens` ;
- `output_tokens` ;
- `cost_estimate` ;
- `latency_ms` ;
- `params` ;
- `status` ;
- `created_at`.

`sandbox_sessions` doit contenir au minimum :

- `id` ;
- `run_id` ;
- `agent_session_id` ;
- `provider` ;
- `status` ;
- `capabilities` ;
- `config` ;
- `started_at` ;
- `ended_at`.

`sandbox_commands` doit contenir au minimum :

- `id` ;
- `sandbox_session_id` ;
- `command` ;
- `status` ;
- `exit_code` ;
- `stdout_preview` ;
- `stderr_preview` ;
- `files_changed` ;
- `artifacts_created` ;
- `duration_ms` ;
- `created_at`.

`capability_grants` doit contenir au minimum :

- `id` ;
- `run_id` ;
- `agent_session_id` ;
- `workflow_action_id` ;
- `requested_capabilities` ;
- `granted_capabilities` ;
- `denied_capabilities` ;
- `reason` ;
- `created_at`.

En Phase 01, `workflow_action_id` reste nullable car `workflow_actions` n'est pas encore fonctionnel.

`knowledge_atoms` doit contenir au minimum :

- `id` ;
- `run_id` ;
- `source_type` ;
- `source_id` ;
- `atom_type` ;
- `title` ;
- `summary` ;
- `status` ;
- `tags` ;
- `payload` ;
- `created_by_agent_id` ;
- `created_at`.

`second_brain_updates` doit contenir au minimum :

- `id` ;
- `run_id` ;
- `status` ;
- `input_atoms` ;
- `created_notes` ;
- `updated_notes` ;
- `skipped_duplicates` ;
- `warnings` ;
- `created_at`.

Garde-fou Prisma / SQLAlchemy :

- Prisma est la source canonique ;
- SQLAlchemy doit refleter les tables Phase 01 ;
- `scripts/check_phase01_schema_alignment.py` doit echouer si une table ou colonne attendue est absente ;
- l'ecart volontaire doit etre documente, sinon le check echoue.

## LangGraph et orchestration

Le graph Phase 01 s'appelle explicitement `bootstrap_observable_run`.

Il est volontairement lineaire :

1. `load_run`
2. `mark_goal_in_progress`
3. `create_context_pack`
4. `call_project_director`
5. `run_sandbox_smoke`
6. `write_second_brain_run_atom`
7. `persist_metrics`
8. `finish_run`

Contraintes :

- un seul graph LangGraph ;
- un seul agent reel ;
- un seul appel OpenRouter via Model Router necessaire ;
- aucun Work Session ;
- aucun trigger fonctionnel ;
- aucun workflow action fonctionnel ;
- aucun artifact ;
- le Context Pack est persiste avant l'appel modele ;
- l'appel OpenRouter via Model Router est associe a une `agent_session` ;
- la sandbox smoke est observable ;
- le Second Brain smoke est observable ;
- chaque node ecrit au moins un event significatif ;
- les erreurs du graph sont persistees avant d'etre remontees ;
- le graph est appele par le worker Dramatiq, pas directement par la requete HTTP ;
- le goal global passe au moins par `not_started -> in_progress -> validated` en succes ;
- en echec, le goal reste `in_progress` ou passe `blocked` selon l'etape atteinte, avec history.

Phase 01 ne doit pas implementer le Goal Engine avance. Elle prouve seulement que le modele goal-driven peut etre persiste et observe.

## Model Router, OpenRouter et appels modeles

OpenRouter est obligatoire des Phase 01, mais aucun agent ne doit appeler directement le client OpenRouter.

Le Model Router minimal doit :

- exposer le seul chemin agentique vers les appels LLM ;
- charger la route `project_director` depuis `packages/config/models.yaml` ;
- appliquer le modele par defaut ou l'override env autorise ;
- ecrire `model_routed` avec role, agent, modele choisi et fallback utilise ;
- deleguer ensuite au client OpenRouter interne.

Le client OpenRouter doit :

- utiliser `OPENROUTER_API_KEY` ;
- lire le modele par defaut depuis `packages/config/models.yaml` ;
- permettre un override via `OPENROUTER_DEFAULT_MODEL` ;
- envoyer un vrai appel chat completion ;
- tracer le provider `openrouter` ;
- tracer le modele utilise ;
- tracer latence ;
- tracer tokens si disponibles ;
- tracer statut ;
- conserver les parametres principaux dans `model_calls.params` ;
- produire `model_call_started` ;
- produire `model_call_completed` ou `model_call_failed`.

Prompt minimal du Project Director Phase 01 :

- rappeler que Charlotte est un lab d'orchestration multi-agents ;
- demander une synthese de l'idee initiale ;
- demander 3 sous-objectifs candidats ;
- demander 1 risque principal ;
- demander une sortie structuree courte.

Gestion d'erreur obligatoire :

- si OpenRouter echoue, creer ou finaliser une ligne `model_calls` en `failed` ;
- persister `latency_ms` si mesurable ;
- persister un payload d'erreur nettoye ;
- ecrire `model_call_failed` ;
- ecrire `run_failed` ;
- mettre `runs.status=failed` ;
- mettre `runs.stop_reason=openrouter_error` ;
- afficher l'echec dans le dashboard.

Le routage fin des modeles par role sera etendu dans les phases suivantes, mais Phase 01 doit deja prouver que `Project Director` passe par `ModelRouter -> OpenRouterClient`.

## Observabilite et dashboard

L'observabilite est le produit principal de Phase 01.

Events minimum attendus pour un run reussi :

- `run_created` ;
- `goal_created` ;
- `run_started` ;
- `goal_status_changed` ;
- `context_pack_created` ;
- `agent_started` ;
- `model_call_started` ;
- `model_call_completed` ;
- `agent_completed` ;
- `sandbox_session_started` ;
- `capability_grant_created` ;
- `sandbox_command_executed` ;
- `knowledge_atom_created` ou `second_brain_update_skipped` ;
- `second_brain_update_created` ;
- `metrics_snapshot_created` ;
- `goal_status_changed` ;
- `run_completed`.

Events minimum attendus pour un run echoue OpenRouter :

- `run_created` ;
- `goal_created` ;
- `run_started` ;
- `goal_status_changed` ;
- `context_pack_created` ;
- `agent_started` ;
- `model_call_started` ;
- `model_call_failed` ;
- `run_failed`.

Dashboard Phase 01 :

- `/runs` : liste des runs ;
- `/runs/[runId]` : overview lab ;
- timeline visible dans l'overview ;
- context packs consultables ;
- model calls consultables ;
- sandbox smoke consultable ;
- memory smoke consultable.

Le dashboard ne doit pas inclure :

- pages Work Sessions ;
- pages Artifacts ;
- pages Discussions ;
- pages Metrics comparatives ;
- pages Sandboxes completes ;
- landing page marketing.

Le dashboard doit privilegier la lisibilite operationnelle :

- densite correcte ;
- statuts visibles ;
- timestamps ;
- payloads JSON repliables ;
- erreurs visibles ;
- pas de hero marketing ;
- premiere vue utile orientee runs.

## Tests et verifications

Tests automatises minimum :

- test de creation d'un run avec DB de test ou transaction isolee ;
- test `EventStore.append_event` ;
- test d'immutabilite logique du event log ;
- test Context Broker avec prompt initial ;
- test OpenRouter client mock succes ;
- test OpenRouter client mock echec avec `model_call_failed` ;
- test LangGraph `bootstrap_observable_run` avec OpenRouter mocke ;
- test transition goal `not_started -> in_progress -> validated` ;
- test sandbox smoke local ;
- test capability grant sandbox ;
- test Second Brain `boot` ;
- test Second Brain `search` ;
- test Second Brain `update` avec atom `RUN` ;
- test Second Brain RAS gate skipped ;
- test schema alignment Phase 01 ;
- test FastAPI `POST /runs` ;
- test FastAPI `GET /runs/{run_id}` ;
- test dashboard `/runs` ;
- test dashboard `/runs/[runId]` ;
- test affichage model call failed ;
- test affichage sandbox smoke ;
- test affichage memory smoke.

Verification manuelle end-to-end obligatoire :

1. Copier `.env.example` vers `.env` et renseigner `OPENROUTER_API_KEY`.
2. Lancer PostgreSQL/Redis via `infra/docker-compose.yml`.
3. Appliquer la migration Prisma.
4. Executer le check anti-drift Prisma / SQLAlchemy.
5. Lancer FastAPI.
6. Lancer Dramatiq worker.
7. Lancer dashboard.
8. Creer un run via `POST /runs`.
9. Observer le statut passer de `created` a `running` puis `completed` ou `failed`.
10. Verifier qu'au moins un vrai `model_call` OpenRouter existe.
11. Verifier qu'au moins un `context_pack` existe.
12. Verifier qu'une `sandbox_session`, une `capability_grant` et une `sandbox_command` existent.
13. Verifier qu'un `knowledge_atom` `RUN` candidat ou un update skipped justifie existe.
14. Verifier que la timeline dashboard affiche les events dans l'ordre.
15. Verifier que `runs.final_summary` est rempli si succes.
16. Verifier qu'en cas d'echec OpenRouter, l'erreur est visible dans DB et dashboard.

Commandes attendues a documenter dans `docs/implementation/first_observable_run.md` :

```bash
docker compose -f infra/docker-compose.yml up -d postgres redis
npm run db:migrate
npm run schema:check
npm run dev:orchestrator
npm run dev:worker
npm run dev:dashboard
```

Exemple API attendu :

```bash
curl -X POST http://localhost:8000/runs \
  -H "Content-Type: application/json" \
  -d '{"title":"Smoke Charlotte","initial_prompt":"Creer un mini-SaaS pour transformer des cours en fiches de revision."}'
```

## Criteres d'acceptation

Phase 01 est acceptee si :

- le monorepo existe avec la structure attendue ;
- PostgreSQL et Redis demarrent localement ;
- tous les fichiers `packages/config/*.yaml` du PRD existent ;
- Prisma contient le schema canonique Phase 01 ;
- une migration Prisma cree les tables necessaires ;
- SQLAlchemy est aligne avec Prisma pour les tables Phase 01 ;
- `schema:check` echoue si une table ou colonne attendue manque ;
- FastAPI expose les routes minimales ;
- `POST /runs` cree un run et enqueue un job ;
- Dramatiq execute le run ;
- LangGraph execute `bootstrap_observable_run` ;
- un seul agent reel `Project Director` est utilise ;
- OpenRouter recoit un vrai appel modele ;
- `model_calls` contient la trace de cet appel ;
- les erreurs OpenRouter creent `model_call_failed` et `run_failed` ;
- `context_packs` contient le contexte injecte ;
- `events` contient une timeline append-only ;
- le goal global transite en DB ;
- une sandbox smoke command locale est executee et persistee ;
- une capability grant sandbox est persistee ;
- un knowledge atom `RUN` candidat ou un update skipped justifie est persiste ;
- le Second Brain local fonctionne sans Obsidian, MCP ou plugin ;
- `runs` finit en `completed` ou `failed` avec raison observable ;
- le dashboard affiche la liste des runs ;
- le dashboard affiche l'overview d'un run ;
- le dashboard affiche timeline, context pack, model call, sandbox smoke et memory smoke ;
- la demo end-to-end est reproductible depuis la documentation.

## Risques et arbitrages

Risque : vouloir creer trop de modele V1 des Phase 01.
Arbitrage : limiter aux tables necessaires a la thin vertical slice, plus sandbox et memory smoke pour eviter une observabilite incomplete.

Risque : Prisma et SQLAlchemy divergent.
Arbitrage : Prisma est canonique ; SQLAlchemy est un mirror controle ; `schema:check` doit echouer sur table ou colonne manquante.

Risque : OpenRouter rend les tests instables.
Arbitrage : tests avec client mocke, validation manuelle avec vrai appel obligatoire.

Risque : les erreurs OpenRouter soient invisibles.
Arbitrage : `model_call_failed`, `run_failed`, payload erreur nettoye, latency/status persistes, dashboard explicite.

Risque : le dashboard devienne une landing page.
Arbitrage : premiere experience centree sur `/runs` et `/runs/[runId]`.

Risque : le Second Brain soit surconstruit trop tot.
Arbitrage : Phase 01 implemente seulement boot/search/update/reflect local, RAS gate, atom `RUN` candidat, handoff court et observabilite.

Risque : le Second Brain local soit confondu avec Obsidian.
Arbitrage : aucun MCP/plugin Obsidian ; dossier dedie `.charlotte/second-brain` ; index fichier local.

Risque : le sandbox local donne trop d'acces au filesystem.
Arbitrage : racine dediee `.charlotte/sandboxes/{session_id}`, commande smoke allowlistee, capabilities persistees.

Risque : le graph minimal ressemble a une pipeline cible.
Arbitrage : le nom `bootstrap_observable_run` et la documentation doivent preciser que c'est un bootstrap technique Phase 01, pas l'architecture d'orchestration finale.

## Preparation Phase 02

Phase 02 doit prioriser l'extension du socle runtime et DB vers le modele V1 complet restant.

Priorites Phase 02 :

1. Ajouter les tables restantes critiques :
   - `workflow_actions` ;
   - `triggers` ;
   - `work_sessions` ;
   - `decisions` ;
   - `role_snapshots` ;
   - `tool_calls`.

2. Implementer les premiers `workflow_actions` et `triggers` fonctionnels :
   - `goal_ready_for_review` ;
   - `goal_blocked` ;
   - action `work_session` ;
   - action `review_task`.

3. Construire le Goal Engine reel :
   - creation de sous-objectifs ;
   - statut ;
   - priorite ;
   - blockers ;
   - validation criteria ;
   - triggers derives.

4. Introduire les premieres Work Sessions :
   - owner agent ;
   - goal lie ;
   - summary ;
   - rollup report minimal.

5. Ajouter les decisions structurees :
   - table `decisions` ;
   - decision packet minimal ;
   - events `decision_proposed` et `decision_validated`.

6. Etendre l'orchestration au-dela du bootstrap :
   - conserver `bootstrap_observable_run` comme smoke ;
   - creer un graph oriente Goal Engine ;
   - preparer Product/CTO/Review sans encore viser toute la hierarchie.

7. Preparer artifacts et discussions pour phases ulterieures :
   - schema et contrats seulement si necessaires ;
   - pas avant que goals, workflow actions, triggers, work sessions et decisions soient solides.
