# Phase 08 - Sandbox local, Tools/Capabilities, Repo/GitHub integration et Prototype Tasks

## Intention

Phase 08 rend executable la couche d'outils de Charlotte.

Le PRD cible Docker Sandboxes comme provider V1, mais la decision utilisateur est prioritaire : Phase 08 livre `LocalSandboxProvider` comme provider operationnel V1. L'interface `SandboxProvider` reste provider-agnostic pour brancher Docker Sandboxes plus tard sans changer les agents, le Tool Registry, le dashboard ou les schemas.

Phase 08 doit permettre a un agent de demander une exploration repo, une exploration PR/diff ou un prototype sandbox, avec capabilities explicites, execution observable, artifacts recuperables et garde-fous GitHub.

## Perimetre

Phase 08 couvre :

- `LocalSandboxProvider` V1 complet :
  - `create_session` ;
  - `run_command` ;
  - `read_file` ;
  - `write_file` ;
  - `list_files` ;
  - `get_artifacts` ;
  - `snapshot` ;
  - `destroy` ;
- `SandboxManager` provider-agnostic ;
- capabilities dynamiques, presets et grants persistants ;
- Tool Registry et Tool Executor observables ;
- `tool_calls` enrichis avec causalite, input summary, output summary, status et duration ;
- repo exploration locale ;
- PR/diff exploration locale et GitHub ;
- GitHub API V1 bornee :
  - lire repo/PR/diff ;
  - creer branche dediee ;
  - commit ;
  - push branche dediee ;
  - ouvrir ou mettre a jour une PR ;
  - commenter une PR ;
- `prototype_task` executable via sandbox locale ;
- Prototype Agent ou executor specialise rattache au CTO ;
- integration `goal_control_plane_run`, Goal Engine, triggers et workflow actions ;
- integration Context Broker / Second Brain local Phase 07 pour invariants repo et contexte compresse ;
- schema Prisma additif et mirror SQLAlchemy ;
- dashboard `/runs/[runId]/sandboxes` enrichi ;
- vues ou panneaux tool calls, capability grants, repo tasks et prototype artifacts ;
- tests unitaires, integration, API, dashboard et E2E avec OpenRouter mocke ;
- validation manuelle avec OpenRouter reel via Model Router quand un agent demande une task sandbox/repo.

## Hors Perimetre

Phase 08 ne couvre pas :

- Docker Sandboxes operationnel ;
- provider distant de sandbox ;
- isolation OS forte equivalente a Docker ;
- acces secrets agentique ;
- deploy ;
- merge PR ;
- force push ;
- push direct sur `main` ou `master` ;
- suppression destructive ;
- reseau libre depuis sandbox ;
- web research libre depuis sandbox ;
- exports finaux complets JSON/Markdown/CSV ;
- `07_final_report.md` complet et valide ;
- run finalization complete ;
- comparaison avancee entre runs ;
- Validation Manager complet ;
- production deployment ;
- remplacement de Prisma ;
- appels OpenRouter directs hors Model Router ;
- Obsidian ou MCP Obsidian.

## Pre-Requis Et Dependances Phase 07

Phase 08 depend de :

- `goal_control_plane_run` comme graph principal ;
- `bootstrap_observable_run` conserve comme smoke technique ;
- Goal Engine ;
- triggers et workflow actions idempotents ;
- Run Coordinator ;
- Work Sessions Product, CTO, Marketing et Review ;
- Artifact Manager ;
- Review, Discussion et Arbitration ;
- Second Brain local Charlotte ;
- Context Compressor ;
- Context Broker source-aware ;
- State Digest courant ;
- role snapshots supersedes ;
- Event Store append-only ;
- Prisma canonique ;
- SQLAlchemy mirror ;
- Model Router ;
- OpenRouter comme provider reel via Model Router ;
- dashboard runs, goals, agents, reports, artifacts, reviews, discussions, decisions, timeline, Second Brain et Context.

Contraintes heritees :

- aucune pipeline fixe ;
- les agents ne recoivent pas tout l'historique ;
- toute action a une causalite tracee ;
- le Control Plane ne decide pas du fond ;
- les tools sont appeles via Tool Registry ;
- les actions sensibles sont refusees par defaut ;
- le Second Brain reste local Charlotte, pas Obsidian.

## Livrables

Sandbox :

- `apps/orchestrator/charlotte/sandbox/providers/base.py` renforce ;
- `apps/orchestrator/charlotte/sandbox/providers/local.py` V1 complet ;
- `apps/orchestrator/charlotte/sandbox/manager.py` provider-agnostic ;
- `apps/orchestrator/charlotte/sandbox/capabilities.py` ;
- `apps/orchestrator/charlotte/sandbox/policy.py` ;
- `apps/orchestrator/charlotte/sandbox/artifacts.py` ;
- `apps/orchestrator/charlotte/sandbox/snapshots.py`.

Tools :

- `apps/orchestrator/charlotte/tools/registry.py` ;
- `apps/orchestrator/charlotte/tools/executor.py` ;
- `apps/orchestrator/charlotte/tools/tool_context.py` ;
- `apps/orchestrator/charlotte/tools/sandbox_tools.py` ;
- `apps/orchestrator/charlotte/tools/repo_tools.py` ;
- `apps/orchestrator/charlotte/tools/github_tools.py` ;
- `apps/orchestrator/charlotte/tools/web_tools.py`.

Repo / GitHub :

- `apps/orchestrator/charlotte/repo/explorer.py` ;
- `apps/orchestrator/charlotte/repo/diff.py` ;
- `apps/orchestrator/charlotte/repo/git.py` ;
- `apps/orchestrator/charlotte/repo/reports.py` ;
- `apps/orchestrator/charlotte/github/client.py` ;
- `apps/orchestrator/charlotte/github/policy.py`.

Prototype :

- `apps/orchestrator/charlotte/agents/cto/prototype_agent.py` ou executor equivalent ;
- `apps/orchestrator/charlotte/prototypes/task.py` ;
- `apps/orchestrator/charlotte/prototypes/reports.py`.

Schemas et config :

- migration Prisma Phase 08 additive ;
- SQLAlchemy mirror aligne ;
- `scripts/check_phase08_schema_alignment.py` ;
- `packages/config/capabilities.yaml` enrichi ;
- `packages/config/sandbox.yaml` avec `provider: local` ;
- `packages/config/autonomy.yaml` pour GitHub safety ;
- `packages/config/triggers.yaml` enrichi ;
- JSON Schemas pour `repo_exploration_report`, `prototype_report`, `sandbox_artifact_manifest`.

Dashboard / API :

- API lecture sandboxes, commands, artifacts, tool calls, grants, repo tasks ;
- dashboard `/runs/[runId]/sandboxes` ;
- composants Tool Calls ;
- composants Capability Grants ;
- panneaux Repo Tasks ;
- panneaux Prototype Artifacts.

## Plan D'Implementation

1. Verifier le schema existant :
   - `sandbox_sessions` ;
   - `sandbox_commands` ;
   - `tool_calls` ;
   - `capability_grants` ;
   - `workflow_actions` ;
   - `events`.

2. Ajouter uniquement des migrations additives.

3. Definir `SandboxProvider` comme contrat stable :
   - `create_session(request)` ;
   - `run_command(session_id, command)` ;
   - `read_file(session_id, path)` ;
   - `write_file(session_id, path, content)` ;
   - `list_files(session_id, path)` ;
   - `get_artifacts(session_id)` ;
   - `snapshot(session_id)` ;
   - `destroy(session_id)`.

4. Implementer `LocalSandboxProvider` sous `SANDBOX_ROOT`, par defaut `.charlotte/sandboxes`.

5. Garantir un path jail :
   - aucun chemin hors session root ;
   - resolution symlink controlee ;
   - refus chemins absolus non autorises ;
   - refus traversal `..`.

6. Creer une session sandbox avec :
   - `run_id` ;
   - `workflow_action_id` nullable ;
   - `agent_session_id` nullable ;
   - provider `local` ;
   - capabilities accordees ;
   - workspace ;
   - artifacts dir ;
   - config effective.

7. Supporter deux modes workspace :
   - workspace vide pour prototype pur ;
   - copie ou checkout controle du repo pour repo/prototype.

8. Implementer `run_command` avec :
   - cwd borne ;
   - execution par argv ou templates autorises par defaut ;
   - shell libre seulement avec `run_shell` explicite et raison tracee ;
   - environnement allowliste ;
   - aucun secret herite de l'environnement hote ;
   - `HOME`, caches et temp dirs rediriges dans la session sandbox ;
   - timeout ;
   - output truncation ;
   - capture stdout/stderr ;
   - exit code ;
   - files changed ;
   - artifacts created ;
   - process cleanup ;
   - kill du process tree complet a la fin ou en timeout ;
   - detection testable des tentatives d'ecriture hors sandbox.

9. Interdire shell libre sans capability `run_shell`.

10. Interdire tests sans capability `run_tests`.

11. Interdire installation de packages sans capability `install_packages`.

12. Exiger un scope reseau explicite pour toute installation distante.

13. Bloquer le reseau par defaut :
   - aucun network libre en Phase 08 ;
   - `github_api` passe par le client serveur observable ;
   - `package_registry` exige allowlist de domaines/registries et capability `install_packages` ;
   - toute tentative hors scope est refusee et tracee.

14. Implementer `read_file`, `write_file`, `list_files` avec limites taille, binary skip et preview.

15. Implementer `get_artifacts` avec manifest JSON :
   - path relatif ;
   - size ;
   - content hash ;
   - mime guessed ;
   - source command id ;
   - quotas nombre, taille par fichier et taille totale ;
   - refus symlink artifact ;
   - preview bornee ;
   - manifest seulement pour les gros contenus.

16. Implementer `snapshot` comme archive ou copie immutable locale avec hash.

17. Implementer `destroy` :
   - kill process restant ;
   - cleanup workspace selon config ;
   - preservation artifacts selon config ;
   - status final persiste.

18. Construire `SandboxManager` :
   - choisit provider depuis run config ;
   - applique policy capabilities ;
   - ecrit DB ;
   - ecrit events ;
   - expose erreurs normalisees.

19. Mettre `SANDBOX_PROVIDER=local` dans la configuration Phase 08.

20. Garder `DockerSandboxesProvider` hors execution Phase 08, mais compatible avec l'interface.

21. Implementer capabilities dynamiques :
   - `read_artifacts` ;
   - `write_artifacts` ;
   - `read_repo` ;
   - `write_workspace` ;
   - `run_shell` ;
   - `run_tests` ;
   - `install_packages` ;
   - `web_search` ;
   - `network_access` ;
   - `git_commit` ;
   - `git_push` ;
   - `get_state_digest` ;
   - `get_recent_events` ;
   - `get_metrics_snapshot`.

22. Desactiver par defaut :
   - `access_secrets` ;
   - `deploy` ;
   - push direct `main` / `master` ;
   - merge PR ;
   - force push ;
   - deletion destructive ;
   - reseau libre ;
   - ecriture filesystem hote hors sandbox.

23. Implementer presets :
   - `context_only` ;
   - `research` ;
   - `repo_review` ;
   - `prototype` ;
   - `dev_exec` limite ;
   - `dangerous_manual_only` declare mais refuse automatiquement.

24. Persister chaque grant dans `capability_grants`.

25. Ajouter une policy de grant :
   - basee sur action type ;
   - agent ;
   - run config ;
   - requested capabilities ;
   - preset ;
   - denylist sensible ;
   - reason obligatoire.

26. Implementer Tool Registry :
   - nom tool ;
   - input schema ;
   - output contract ;
   - required capabilities ;
   - timeout ;
   - executor ;
   - redaction policy.

27. Implementer Tool Executor observable :
   - cree `tool_calls` au start ;
   - stocke input summary ;
   - stocke output summary ;
   - stocke output payload redacted ;
   - status `running`, `completed`, `failed`, `skipped`, `denied` ;
   - duration ;
   - causalite run/action/agent/sandbox/grant.

28. Tous les tools sandbox, repo, GitHub et web passent par Tool Executor.

29. La recherche web passe par `web_search` tool observable, jamais par network libre dans sandbox.

30. Implementer repo tools locaux :
   - list files ;
   - search text ;
   - read file ;
   - inspect tree ;
   - inspect git status ;
   - inspect diff ;
   - summarize conventions.

31. Implementer `repo_exploration` workflow action executable.

32. Produire `repo_exploration_report` avec :
   - target ;
   - source refs ;
   - files inspected ;
   - conventions ;
   - invariants candidats ;
   - risks ;
   - diff summary ;
   - gaps ;
   - recommendations.

33. Integrer Second Brain Phase 07 :
   - lire invariants repo existants ;
   - injecter contexte compresse ;
   - proposer atoms/invariants candidats sans validation automatique.

34. Implementer GitHub client V1 :
   - lecture repo metadata ;
   - lecture PR ;
   - lecture files changed ;
   - lecture diff ;
   - commentaires PR ;
   - branche dediee ;
   - commit ;
   - push ;
   - open/update PR.

35. Les credentials GitHub restent cote serveur. Aucun agent ne recoit de secret.

36. Appliquer GitHub policy :
   - branche dediee obligatoire ;
   - nom type `charlotte/run-{run_id}/{slug}` ;
   - pas de push sur `main` ou `master` ;
   - pas de force push ;
   - pas de merge ;
   - pas de suppression branche protegee ;
   - dry-run ou fail clair si token absent ;
   - les commits/push viennent d'un checkout sandbox ou des API GitHub serveur, jamais du working tree hote.

37. Implementer `prototype_task` :
   - cree session sandbox locale ;
   - prepare workspace temporaire ;
   - ecrit fichiers prototypes ;
   - installe deps si autorise ;
   - execute tests si autorise ;
   - collecte artifacts ;
   - snapshot ;
   - produit rapport technique.

38. Le Prototype Agent passe par Model Router pour toute decision LLM.

39. Le Prototype Agent ne modifie pas directement le repo hote.

40. Les prototypes restent temporaires sauf promotion explicite via artifact/report.

41. Etendre `goal_control_plane_run` avec nodes bornes :
   - resolve capabilities ;
   - run repo exploration ;
   - run prototype task ;
   - execute observable tool ;
   - record sandbox result ;
   - update context digest si demande.

42. Ajouter triggers utiles :
   - `goal_needs_repo_context` ;
   - `goal_needs_pr_context` ;
   - `technical_unknown_requires_prototype` ;
   - `prototype_completed` ;
   - `prototype_failed` ;
   - `repo_exploration_completed`.

43. Les actions Phase 08 executables sont :
   - `repo_exploration` ;
   - `prototype_task` ;
   - `research_task` limite via tool observable.

44. Ajouter events :
   - `capability_grant_created` ;
   - `tool_called` ;
   - `sandbox_session_created` ;
   - `sandbox_command_executed` ;
   - `sandbox_snapshot_created` ;
   - `sandbox_artifact_created` ;
   - `repo_exploration_started` ;
   - `repo_exploration_completed` ;
   - `prototype_task_started` ;
   - `prototype_task_completed` ;
   - `github_operation_completed`.

45. Construire API lecture :
   - sandboxes par run ;
   - commands par session ;
   - artifacts par session ;
   - tool calls par run ;
   - capability grants par run ;
   - repo tasks par run.

46. Enrichir dashboard `/runs/[runId]/sandboxes` :
   - sessions ;
   - provider ;
   - capabilities ;
   - commands ;
   - stdout/stderr preview ;
   - files changed ;
   - artifacts ;
   - snapshots ;
   - exit codes ;
   - durations ;
   - errors.

47. Ajouter panneaux dashboard :
   - Tool Calls ;
   - Capability Grants ;
   - Repo Tasks ;
   - Prototype Artifacts.

48. Mettre a jour metrics :
   - tool calls count ;
   - sandbox duration ;
   - command failures ;
   - artifacts count ;
   - repo files inspected ;
   - GitHub operations count.

49. Verifier que `bootstrap_observable_run` fonctionne encore.

50. Ajouter documentation de validation manuelle Phase 08.

## Modele De Donnees Concerne

Tables utilisees :

- `runs` ;
- `goals` ;
- `workflow_actions` ;
- `triggers` ;
- `events` ;
- `agents` ;
- `agent_sessions` ;
- `context_packs` ;
- `model_calls` ;
- `tool_calls` ;
- `sandbox_sessions` ;
- `sandbox_commands` ;
- `capability_grants` ;
- `artifacts` ;
- `artifact_versions` ;
- `knowledge_atoms` ;
- `second_brain_updates` ;
- `metrics_snapshots`.

Extensions recommandees si absentes :

- `tool_calls.workflow_action_id` nullable ;
- `tool_calls.capability_grant_id` nullable ;
- `tool_calls.sandbox_session_id` nullable ;
- `tool_calls.input_summary` nullable ;
- `tool_calls.error_summary` nullable ;
- `tool_calls.parent_tool_call_id` nullable ;
- `sandbox_sessions.workflow_action_id` nullable ;
- `sandbox_sessions.goal_id` nullable ;
- `sandbox_sessions.workspace_path` nullable ;
- `sandbox_sessions.artifacts_path` nullable ;
- `sandbox_sessions.snapshot_path` nullable ;
- `sandbox_sessions.status_reason` nullable ;
- `sandbox_commands.tool_call_id` nullable ;
- `sandbox_commands.cwd` nullable ;
- `sandbox_commands.timeout_ms` nullable ;
- `sandbox_commands.env_summary` JSONB nullable ;
- `sandbox_commands.started_at` nullable ;
- `sandbox_commands.ended_at` nullable ;
- `capability_grants.preset` nullable ;
- `capability_grants.policy_version` nullable ;
- `capability_grants.expires_at` nullable.

Nouvelles tables possibles si necessaire :

- `repo_tasks` ;
- `sandbox_artifacts`.

`repo_tasks` minimal :

- `id` ;
- `run_id` ;
- `workflow_action_id` ;
- `agent_session_id` nullable ;
- `target_type` ;
- `target_ref` ;
- `status` ;
- `input_payload` ;
- `report_payload` ;
- `files_inspected` JSONB ;
- `diff_summary` JSONB nullable ;
- `github_pr_url` nullable ;
- `started_at` ;
- `ended_at` ;
- `created_at`.

`sandbox_artifacts` minimal :

- `id` ;
- `run_id` ;
- `sandbox_session_id` ;
- `sandbox_command_id` nullable ;
- `artifact_type` ;
- `relative_path` ;
- `size_bytes` ;
- `content_hash` ;
- `summary` ;
- `created_at`.

Contraintes :

- Prisma reste canonique ;
- SQLAlchemy suit Prisma ;
- aucune table mirror divergente ;
- toutes les relations causales disponibles sont persistantes ;
- les payloads volumineux sont bornes ou stockes en artifacts ;
- stdout/stderr DB restent previews, pas logs infinis.

## Capabilities Et Grants

Regles :

- aucune capability sensible n'est accordee implicitement ;
- chaque workflow action demande ses capabilities ;
- le policy engine accorde, refuse ou reduit ;
- chaque refus est observable ;
- un grant est lie a un run et si possible a une workflow action ;
- un agent ne peut pas elargir son grant en cours d'execution.

Reseau :

- `web_search` utilise un tool observable ;
- `network_access=none` par defaut ;
- `network_access=github_api` autorise le client GitHub serveur ;
- `network_access=package_registry` peut etre accorde avec `install_packages` ;
- `network_access=free` est refuse en Phase 08.

Git :

- `git_commit` autorise commit sur branche dediee ;
- `git_push` autorise push sur branche dediee ;
- push `main` / `master` refuse ;
- force push refuse ;
- merge refuse.

## LocalSandboxProvider V1

`LocalSandboxProvider` est le provider operationnel Phase 08.

Il doit etre suffisant pour :

- executer commandes locales bornees ;
- lire/ecrire fichiers sandbox ;
- tester un prototype ;
- collecter artifacts ;
- snapshotter l'etat ;
- detruire proprement une session ;
- tracer chaque operation.

Limite explicite :

- l'isolation locale n'est pas equivalente a Docker ;
- la securite Phase 08 repose sur path jail, capabilities, env allowlist, HOME/cache temporaires, timeouts, process tree kill, redaction, config et audit ;
- l'isolation forte pourra etre livree par un provider Docker compatible plus tard.

Contrat d'execution local :

- pas de shell libre par defaut ;
- commandes sous forme argv ou templates autorises ;
- env minimal allowliste ;
- aucun secret hote transmis ;
- `HOME`, caches, temp dirs et package caches dans la session ;
- reseau bloque sauf scope controle ;
- working tree hote jamais utilise pour write/commit/push ;
- test obligatoire d'une commande qui tente de lire un secret hote ;
- test obligatoire d'une commande qui tente d'ecrire hors sandbox.

## Repo Et GitHub Integration

Repo exploration locale :

- read-only par defaut ;
- ecriture uniquement dans sandbox ;
- max file size ;
- binary skip ;
- ignore patterns configures ;
- source refs obligatoires.

PR/diff exploration :

- diff local `base..head` ;
- diff GitHub PR ;
- files changed ;
- hunks summarises ;
- risks ;
- invariants candidats.

GitHub API V1 :

- lecture disponible sans autonomie Git dangereuse ;
- operations write uniquement avec grants explicites ;
- credentials jamais exposes aux agents ;
- write via checkout sandbox ou API GitHub serveur uniquement ;
- working tree hote inchange apres operations GitHub write ;
- idempotence pour branch/PR update ;
- commentaire PR trace en `tool_calls`.

## Prototype Task

Un `prototype_task` produit :

- session sandbox ;
- fichiers temporaires ;
- commandes executees ;
- tests ou checks ;
- artifacts ;
- snapshot ;
- rapport technique.

Le rapport technique contient :

- objectif ;
- hypotheses ;
- fichiers crees/modifies ;
- deps installees ;
- commandes ;
- resultats tests ;
- limitations ;
- risques ;
- suite recommandee ;
- source refs ;
- artifact refs.

Un prototype ne produit pas :

- final report complet ;
- export final ;
- merge ;
- deploy ;
- modification directe de la branche principale.

## LangGraph Et Orchestration

LangGraph reste le moteur central.

Le graph principal reste `goal_control_plane_run`.

Phase 08 ajoute des nodes ou sous-graphes pour :

- resolution capabilities ;
- execution tool observable ;
- repo exploration ;
- PR/diff exploration ;
- prototype task ;
- sandbox lifecycle ;
- GitHub operation bornee ;
- artifact collection ;
- context refresh si demande.

Contraintes :

- pas de pipeline fixe ;
- actions idempotentes ;
- boucles bornees ;
- stop reason explicite ;
- erreurs visibles ;
- `bootstrap_observable_run` reste executable ;
- OpenRouter reel passe uniquement par Model Router.

## Dashboard Et API

Le dashboard reste un cockpit lab.

`/runs/[runId]/sandboxes` affiche :

- sessions ;
- provider `local` ;
- status ;
- capabilities ;
- config ;
- commands ;
- stdout/stderr previews ;
- exit codes ;
- files changed ;
- artifacts ;
- snapshots ;
- durations ;
- errors ;
- action et agent sources.

Les tool calls affichent :

- tool name ;
- status ;
- input summary ;
- output summary ;
- duration ;
- causality ;
- error summary.

Les capability grants affichent :

- requested ;
- granted ;
- denied ;
- reason ;
- preset ;
- action ;
- agent.

Les repo tasks affichent :

- target ;
- mode local/GitHub ;
- files inspected ;
- diff summary ;
- PR link ;
- report ;
- gaps.

Les prototype artifacts affichent :

- report ;
- artifacts ;
- tests ;
- commands ;
- snapshot ;
- warnings.

## Tests Et Verifications

Tests unitaires minimum :

- path jail local sandbox ;
- symlink escape refuse ;
- command timeout ;
- output truncation ;
- file read size limit ;
- write hors workspace refuse ;
- commande qui tente d'ecrire hors sandbox refusee ou detectee ;
- commande qui tente de lire un secret hote ne recoit aucun secret ;
- env hote non allowliste non transmis ;
- `HOME` et caches rediriges dans la sandbox ;
- process tree tue au timeout ;
- `run_shell` requis ;
- `run_tests` requis ;
- `install_packages` requis ;
- network free refuse ;
- capability deny sensible ;
- grant persiste ;
- Tool Executor start/success/failure ;
- input/output summaries ;
- redaction secrets ;
- GitHub main/master push refuse ;
- force push refuse ;
- merge refuse ;
- branch dediee valide.

Tests integration :

- create session -> write file -> run command -> collect artifact -> snapshot -> destroy ;
- repo exploration locale produit report ;
- diff exploration locale produit report ;
- GitHub PR read avec API mockee ;
- GitHub branch/commit/push/PR avec API mockee ;
- GitHub write laisse le working tree hote inchange ;
- prototype task avec tests qui passent ;
- prototype task avec tests qui echouent mais report produit ;
- Context Broker injecte invariants Second Brain pertinents ;
- events causalite complete.

Tests API :

- lister sandboxes run ;
- lister commands session ;
- lister artifacts session ;
- lister tool calls run ;
- lister capability grants run ;
- lister repo tasks run.

Tests dashboard :

- `/runs/[runId]/sandboxes` rend sans crash ;
- commands longues restent lisibles ;
- errors visibles ;
- artifacts visibles ;
- artifact symlink refuse ;
- artifact quotas appliques ;
- grants visibles ;
- tool calls filtres ;
- repo tasks visibles ;
- prototype report visible.

E2E avec OpenRouter mocke :

- un run cree une action `repo_exploration` ;
- un agent demande un Context Pack ;
- Model Router est appele ;
- capabilities sont resolues ;
- tools repo sont executes ;
- report repo est persiste ;
- un trigger cree `prototype_task` ;
- sandbox locale execute commandes ;
- artifacts sont collectes ;
- dashboard montre la chaine causale.

Validation manuelle obligatoire avec OpenRouter reel via Model Router :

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
  -d '{"title":"Phase 08 Sandbox Repo Prototype Smoke","mode":"goal_control_plane","initial_prompt":"Analyse le repo local, identifie les invariants techniques utiles, puis realise un petit prototype sandbox pour valider une idee de task runner observable."}'
```

Verifications attendues :

- Model Router contient les appels OpenRouter reels ;
- aucun appel direct OpenRouter n'existe ;
- `workflow_actions` contient `repo_exploration` et/ou `prototype_task` ;
- `capability_grants` contient demandes, grants et refus ;
- `tool_calls` contient repo/sandbox/GitHub tools ;
- `sandbox_sessions.provider=local` ;
- `sandbox_commands` contient commandes et previews ;
- artifacts prototype visibles ;
- events retracent la causalite ;
- dashboard sandboxes affiche tout ;
- aucune action Git dangereuse n'est executee.

## Criteres D'Acceptation

Phase 08 est acceptee si :

- `LocalSandboxProvider` est le provider operationnel V1 ;
- l'interface `SandboxProvider` reste compatible avec Docker Sandboxes futur ;
- `SANDBOX_PROVIDER=local` fonctionne ;
- Prisma contient les ajouts Phase 08 ;
- SQLAlchemy est aligne ;
- `schema:check` Phase 08 passe ;
- `bootstrap_observable_run` fonctionne encore ;
- `goal_control_plane_run` reste le graph principal ;
- Tool Registry execute les tools via Tool Executor ;
- tous les tool calls sont observables ;
- capabilities et grants sont persistants ;
- capabilities sensibles sont refusees par defaut ;
- reseau libre est refuse ;
- web search passe par tool observable ;
- repo exploration locale fonctionne ;
- PR/diff exploration fonctionne ;
- GitHub lecture PR/diff fonctionne avec API mockee ;
- GitHub commit/push/PR fonctionne uniquement sur branche dediee ;
- push main/master est impossible ;
- force push est impossible ;
- merge PR est impossible ;
- `prototype_task` execute une sandbox locale ;
- deps ne s'installent que si autorise ;
- tests ne se lancent que si autorise ;
- artifacts et snapshot sont recuperables ;
- artifacts respectent quotas, symlink policy et previews bornees ;
- host repo reste inchange apres prototype et GitHub write ;
- prototype report est structure ;
- Context Broker utilise Second Brain local et contexte compresse ;
- OpenRouter reel passe uniquement par Model Router en validation manuelle ;
- aucun agent ne bypass le Model Router ;
- dashboard affiche sandboxes, tools, grants, repo tasks et prototype artifacts ;
- test E2E avec OpenRouter mocke passe ;
- validation manuelle avec OpenRouter reel via Model Router est documentee et executable ;
- aucun export final complet, final report complet, run finalization complete ou comparaison avancee n'est introduit.

## Risques Et Arbitrages

Risque : conflit avec le PRD qui cible Docker Sandboxes.

Arbitrage : decision utilisateur prioritaire. Phase 08 livre `LocalSandboxProvider` V1 complet, tout en gardant l'interface provider-agnostic.

Risque : sandbox locale moins isolee que Docker.

Arbitrage : path jail, capabilities, timeouts, output caps, redaction, workspace dedie et audit explicite. L'isolation forte reste branchable via provider futur.

Risque : autonomie Git dangereuse.

Arbitrage : branche dediee obligatoire, refus main/master, refus force push, refus merge, grants explicites.

Risque : tools non observables.

Arbitrage : aucun tool ne s'execute hors Tool Executor.

Risque : reseau libre ou fuite secrets.

Arbitrage : credentials serveur jamais exposes aux agents, `access_secrets` refuse, web search via tool, network scopes bornes.

Risque : prototype devient implementation produit.

Arbitrage : prototype temporaire, artifacts et rapport technique uniquement, promotion explicite ulterieure.

## Preparation Phase 09

Phase 09 pourra s'appuyer sur Phase 08 pour finaliser des sorties plus exploitables.

Preparations attendues en fin de Phase 08 :

- sandbox locale V1 complete ;
- Tool Registry observable ;
- capabilities dynamiques ;
- repo exploration operationnelle ;
- GitHub V1 borne ;
- prototype tasks operationnelles ;
- dashboard sandbox/tools/grants/repo/prototype visible ;
- OpenRouter via Model Router prouve ;
- Second Brain local utilise pour invariants repo.

Phase 09 pourra couvrir :

- exports finaux bornes ;
- metrics plus exploitables ;
- run comparison simple ;
- hardening final report readiness ;
- run finalization controlee ;
- event store/reporting plus complet.
