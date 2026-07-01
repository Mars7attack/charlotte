# Phase 09 - Dashboard complet, Metrics Collector, exports observables et Run Comparison simple

## Intention

Phase 09 transforme l'observabilite accumulee depuis Phase 01 en cockpit V1 complet et exploitable.

Les phases 01 a 08 ont livre le socle observable, le Control Plane, les agents de domaine, les artifacts versionnes, la boucle review/discussion/arbitration, les artifacts V1 etendus, le Second Brain local, le Context Compressor, puis le sandbox provider local avec tools, grants, repo tasks et prototypes.

Phase 09 doit maintenant rendre tout cela lisible, comparable et exportable :

- Metrics Collector complet ;
- `metrics_snapshots` fiables par run et par scope ;
- dashboard V1 complet des pages PRD ;
- exports JSON bornes ;
- timeline robuste depuis Event Store ;
- comparaison simple entre au moins deux runs.

La phase reste une phase d'observabilite et de reporting. Elle ne finalise pas le run, ne produit pas `07_final_report.md`, ne remplace pas le Validation Manager, et ne declare pas l'acceptance finale V1.

## Perimetre

Phase 09 couvre :

- Metrics Collector V1 complet :
  - couts ;
  - tokens ;
  - latences ;
  - model calls ;
  - tool calls ;
  - sandbox usage ;
  - discussions ;
  - rounds ;
  - goals ;
  - contradictions ;
  - decisions ;
  - artifacts ;
  - Second Brain ;
  - context compression ;
- aggregation deterministe depuis PostgreSQL ;
- `metrics_snapshots` par run et par scope ;
- idempotence des snapshots ;
- recalcul safe des snapshots ;
- API lecture metrics, agregats, timeline, exports et comparaison ;
- dashboard `/runs` complet ;
- dashboard `/runs/[runId]` complet ;
- dashboard `/runs/[runId]/goals` complet ;
- dashboard `/runs/[runId]/agents` complet ;
- dashboard `/runs/[runId]/timeline` complet ;
- dashboard `/runs/[runId]/artifacts` complet ;
- dashboard `/runs/[runId]/discussions` complet ;
- dashboard `/runs/[runId]/metrics` complet avec comparaison simple ;
- dashboard `/runs/[runId]/sandboxes` complet ;
- integration visible des vues Phase 07 :
  - Second Brain ;
  - knowledge atoms ;
  - updates ;
  - notes ;
  - State Digest ;
  - role snapshots ;
  - context compression ;
  - Context Packs source-aware ;
- integration visible des vues Phase 08 :
  - Tool Calls ;
  - Capability Grants ;
  - repo tasks ;
  - GitHub operations bornees ;
  - prototype tasks ;
  - sandbox artifacts ;
- run overview enrichi :
  - status ;
  - objectif global ;
  - cout ;
  - tokens ;
  - duree ;
  - goals validated/blocked ;
  - agents actifs ;
  - dernieres actions ;
  - stop reason ;
  - quality signal ;
- exports V1 bornes :
  - `metrics_report.json` ;
  - `timeline_export.json` ;
  - `decision_log.json` ;
  - `second_brain_candidates.json` ;
  - optionnel : `artifact_bundle_manifest.json` ;
- comparaison simple entre runs sur :
  - cout ;
  - duree ;
  - tokens ;
  - nombre appels agents ;
  - nombre appels tools ;
  - model calls ;
  - sandbox usage ;
  - goals ;
  - decisions ;
  - contradictions ;
  - quality signals ;
- tests unitaires, integration, API, dashboard et E2E avec OpenRouter mocke ;
- validation manuelle avec OpenRouter reel via Model Router si le scenario produit des model calls.

## Hors Perimetre

Phase 09 ne couvre pas :

- `07_final_report.md` complet ;
- rapport final Markdown complet ;
- run finalization complete ;
- Validation Manager complet ;
- acceptance finale V1 ;
- hardening final de production ;
- scoring qualite final automatique ;
- agent comparison report avance ;
- benchmark avance entre strategies d'orchestration ;
- comparaison semantique profonde entre artifacts ;
- nouveau moteur de detection de contradictions ;
- pipeline fixe de finalisation ;
- mutations publiques de metrics ou exports ;
- suppression ou re-ecriture destructive d'events ;
- remplacement de Prisma ;
- divergence SQLAlchemy ;
- appels OpenRouter directs hors Model Router ;
- Obsidian, MCP Obsidian ou vault externe ;
- provider sandbox distant ;
- deploy, merge PR, force push ou autonomie Git dangereuse.

La phase peut preparer Phase 10 avec des signaux de readiness, mais elle ne cloture pas le run.

## Pre-Requis Et Dependances Phase 08

Phase 09 depend de :

- `bootstrap_observable_run` conserve comme smoke technique ;
- `goal_control_plane_run` comme graph principal ;
- LangGraph comme moteur central ;
- Goal Engine ;
- Run Coordinator ;
- triggers et workflow actions idempotents ;
- Event Store append-only ;
- Agent Registry ;
- Model Router ;
- OpenRouter reel uniquement via Model Router ;
- Artifact Manager ;
- Review, Discussion et Arbitration ;
- artifacts V1 Phase 06 ;
- Final Report readiness Phase 06 si present ;
- Second Brain local Charlotte Phase 07 ;
- Context Compressor Phase 07 ;
- State Digest courant ;
- role snapshots supersedes ;
- LocalSandboxProvider operationnel Phase 08 ;
- Tool Registry et Tool Executor observables ;
- capabilities et grants persistants ;
- repo tasks, GitHub operations bornees et prototype tasks ;
- Prisma canonique ;
- SQLAlchemy mirror ;
- dashboard lab existant.

Contraintes heritees :

- aucune pipeline fixe ;
- toute action a une causalite tracee ;
- le dashboard observe depuis PostgreSQL ;
- les payloads volumineux restent bornes ;
- les exports doivent etre reproductibles ;
- les snapshots doivent etre recalculables ;
- les erreurs doivent etre visibles ;
- Second Brain reste local Charlotte, pas Obsidian.

## Livrables

Metrics :

- `apps/orchestrator/charlotte/metrics/collector.py` V1 complet ;
- `apps/orchestrator/charlotte/metrics/calculators.py` enrichi ;
- `apps/orchestrator/charlotte/metrics/snapshots.py` idempotent ;
- contrats Pydantic metrics ;
- JSON Schema `metrics.schema.json` mis a jour ;
- agregats run, agent, goal, artifact, discussion, sandbox, Second Brain et context.

Exports :

- service `RunExportService` ou equivalent ;
- export `metrics_report.json` ;
- export `timeline_export.json` ;
- export `decision_log.json` ;
- export `second_brain_candidates.json` ;
- manifest optionnel `artifact_bundle_manifest.json` ;
- redaction et bornage des payloads ;
- tests de stabilite des exports.

API :

- `GET /runs/{run_id}/overview` ;
- `GET /runs/{run_id}/metrics` ;
- `GET /runs/{run_id}/metrics/snapshots` ;
- `GET /runs/{run_id}/timeline` ;
- `GET /runs/{run_id}/exports/metrics-report` ;
- `GET /runs/{run_id}/exports/timeline` ;
- `GET /runs/{run_id}/exports/decision-log` ;
- `GET /runs/{run_id}/exports/second-brain-candidates` ;
- `GET /runs/{run_id}/exports/artifact-bundle-manifest` si retenu ;
- `GET /runs/compare?run_ids=...` ;
- endpoint interne protege pour recalculer un snapshot si necessaire.

Dashboard :

- pages PRD completes ;
- composants metrics ;
- composants comparison ;
- composants export/download ;
- run overview dense ;
- timeline filtree ;
- panels Phase 07 Second Brain/Context ;
- panels Phase 08 Tools/Grants/Repo/Prototype ;
- etats empty/error/loading lisibles ;
- aucune landing page.

Config :

- `packages/config/observability.yaml` enrichi ;
- `packages/config/dashboard.yaml` enrichi ;
- budgets et seuils d'affichage configurables ;
- redaction config pour payloads exports ;
- feature flags pour mutations internes.

Documentation :

- procedure de validation Phase 09 ;
- liste des exports et schemas ;
- limites explicites Phase 10.

## Plan D'Implementation

1. Auditer l'etat Phase 08 :
   - `schema:check` passe ;
   - `goal_control_plane_run` fonctionne ;
   - dashboard sandbox/tools/grants/repo/prototype visible ;
   - events append-only presents ;
   - model calls, tool calls, sandbox commands et grants persistants.

2. Verifier le schema `metrics_snapshots` :
   - `id` ;
   - `run_id` ;
   - `scope_type` ;
   - `scope_id` ;
   - `metrics` JSONB ;
   - `created_at`.

3. Ajouter seulement des migrations additives si necessaire :
   - `metrics_snapshots.dedupe_key` nullable pour backfill, requis pour tout snapshot cree en Phase 09 ;
   - `metrics_snapshots.source_hash` nullable pour backfill, requis pour tout snapshot cree en Phase 09 ;
   - `metrics_snapshots.generated_by` nullable ;
   - `metrics_snapshots.contract_version` nullable pour backfill, requis pour tout snapshot cree en Phase 09 ;
   - `metrics_snapshots.supersedes_snapshot_id` nullable ;
   - `metrics_snapshots.is_current` nullable pour backfill, requis pour tout snapshot cree en Phase 09.

4. Ne pas creer de schema mirror divergent cote SQLAlchemy.

5. Definir les scopes metrics supportes :
   - `run` ;
   - `agent` ;
   - `goal` ;
   - `work_session` ;
   - `artifact` ;
   - `discussion` ;
   - `sandbox` ;
   - `tool` ;
   - `model` ;
   - `second_brain` ;
   - `context` ;
   - `comparison` optionnel.

6. Definir une cle d'idempotence par snapshot :
   - `run_id` ;
   - `scope_type` ;
   - `scope_id` ;
   - `source_hash` ;
   - `contract_version`.

7. Implementer le calcul du `source_hash` a partir des IDs et timestamps sources, pas a partir d'un payload instable.

8. Exclure par defaut les events purement audit de metrics/export/comparison du manifest source metrics :
   - `metrics_snapshot_requested` ;
   - `metrics_snapshot_created` ;
   - `metrics_snapshot_reused` ;
   - `metrics_snapshot_superseded` ;
   - `metrics_snapshot_failed` ;
   - `run_export_created` ;
   - `run_comparison_created`.

9. Garantir qu'une relance identique cree un skip ou retourne le snapshot courant, pas un doublon.

10. Garantir une seule ligne `is_current=true` par `run_id`, `scope_type`, `scope_id`, `contract_version` via supersession transactionnelle.

11. Implementer aggregation run globale :
   - cout total ;
   - input tokens ;
   - output tokens ;
   - total tokens ;
   - latence moyenne, min, max, p95 si simple ;
   - duree run ;
   - model calls par status ;
   - tool calls par status ;
   - sandbox sessions ;
   - sandbox commands ;
   - command failures ;
   - artifacts count ;
   - decisions count ;
   - contradictions count ;
   - discussions count ;
   - rounds count ;
   - goals par status ;
   - Second Brain updates ;
   - context compressions ;
   - stop reason ;
   - quality signal summary.

12. Implementer aggregation agent :
    - sessions ;
    - model calls ;
    - cout ;
    - tokens ;
    - latence ;
    - erreurs ;
    - outputs valides/invalides ;
    - tool calls ;
    - artifacts produits ;
    - decisions proposees.

13. Implementer aggregation goals :
    - status ;
    - validation criteria ;
    - blockers ;
    - transitions ;
    - actions liees ;
    - decisions liees ;
    - artifacts lies ;
    - cout/tokens imputables si causalite disponible.

14. Implementer aggregation discussions :
    - participants ;
    - rounds ;
    - cout ;
    - tokens ;
    - decisions proposees ;
    - tool calls ;
    - contradictions liees ;
    - summary status.

15. Implementer aggregation artifacts :
    - artifacts par type ;
    - versions ;
    - readiness ;
    - gaps ;
    - revisions ;
    - validation errors ;
    - source refs ;
    - cout/tokens source si disponible.

16. Implementer aggregation sandbox :
    - sessions ;
    - provider `local` ;
    - capabilities ;
    - commands ;
    - exit codes ;
    - duration ;
    - files changed ;
    - artifacts ;
    - failures ;
    - grants denied.

17. Implementer aggregation tools/grants :
    - tool call count ;
    - denied/skipped/failed/completed ;
    - durations ;
    - capability requests ;
    - granted/denied capabilities ;
    - risky requests refused.

18. Implementer aggregation Second Brain :
    - candidate atoms ;
    - accepted/skipped atoms ;
    - RAS skips ;
    - dedupe skips ;
    - notes created/updated ;
    - links/MOCs updates ;
    - reflect reports ;
    - warnings.

19. Implementer aggregation Context Compression :
    - State Digest current ;
    - role snapshots current ;
    - summaries ;
    - token reduction estimee ;
    - stale/deprecated context warnings ;
    - context packs by type.

20. Construire un `quality_signal_summary` borne :
    - derive des review reports, readiness, blockers, contradictions, failures et warnings existants ;
    - valeurs recommandees : `unknown`, `healthy`, `watch`, `blocked`, `failed` ;
    - ne pas en faire une validation finale automatique.

21. Construire un `contradiction_count` depuis les sources existantes :
    - Review Reports ;
    - discussion summaries ;
    - decision arbitration payloads ;
    - events typant contradiction si presents ;
    - ne pas introduire un nouveau juge LLM global.

22. Ajouter events metrics internes et proteges :
    - `metrics_snapshot_requested` ;
    - `metrics_snapshot_created` ;
    - `metrics_snapshot_reused` ;
    - `metrics_snapshot_superseded` ;
    - `metrics_snapshot_failed` ;
    - `run_export_created` ;
    - `run_comparison_created`.

23. Les events metrics doivent porter les IDs sources disponibles.

24. Les endpoints `GET` de lecture, export et comparaison ne doivent pas ecrire dans `events`.

25. Seuls les jobs internes de recalcul/materialisation peuvent ecrire les events metrics/export/comparison.

26. `timeline_export.json` exclut les events metrics/export/comparison par defaut, avec option interne `include_audit_events=true` si necessaire.

27. Implementer `MetricsCollector.collect_run(run_id)`.

28. Implementer `MetricsCollector.collect_scope(run_id, scope_type, scope_id)`.

29. Implementer `MetricsSnapshotStore.get_or_create_current(...)`.

30. Implementer recalcul protege :
    - interne ;
    - flagge ;
    - journalise ;
    - non destructif.

31. Implementer `metrics_report.json` :
    - `schema_name` ;
    - `schema_version` ;
    - `run_id` ;
    - `generated_at` ;
    - `source_snapshot_id` ;
    - totals ;
    - model metrics ;
    - tool metrics ;
    - sandbox metrics ;
    - agent metrics ;
    - goal metrics ;
    - discussion metrics ;
    - artifact metrics ;
    - decision metrics ;
    - contradiction metrics ;
    - Second Brain metrics ;
    - context metrics ;
    - quality signal ;
    - warnings.

32. Implementer `timeline_export.json` depuis Event Store :
    - ordre strict par `created_at`, puis `id` ;
    - event id ;
    - event type ;
    - summary ;
    - source type/id ;
    - linked IDs extraits du payload ;
    - timestamp ;
    - payload summary redacted ;
    - payload full borne ou omis selon config ;
    - pagination interne si necessaire pour gros runs.

33. Garantir que `timeline_export.json` ne reconstruit pas la timeline depuis les tables metier en contournant `events`.

34. Implementer `decision_log.json` :
    - decisions proposed/validated/rejected/superseded/deprecated ;
    - type ;
    - owner ;
    - rationale ;
    - alternatives ;
    - supersession ;
    - linked goals ;
    - linked artifacts ;
    - linked discussions ;
    - validation timestamps ;
    - source refs.

35. Implementer `second_brain_candidates.json` :
    - knowledge atoms candidats ;
    - atoms accepted/skipped ;
    - update reports ;
    - RAS result ;
    - dedupe report ;
    - created/updated notes refs ;
    - warnings ;
    - source refs ;
    - ne pas ecrire dans le store local pendant l'export.

36. Implementer `artifact_bundle_manifest.json` optionnel :
    - artifact key ;
    - current version ;
    - status/readiness ;
    - content hash ;
    - source hash ;
    - source refs ;
    - summary ;
    - path ou API ref ;
    - ne pas inclure `07_final_report.md`.

37. Ajouter validation Pydantic pour chaque export.

38. Ajouter JSON Schema pour chaque export sous `packages/shared-schemas/json-schema/`.

39. Ajouter API lecture et export.

40. Proteger les mutations internes :
    - recalcul snapshot ;
    - refresh export cache si retenu ;
    - aucune mutation publique par defaut.

41. Implementer run comparison simple :
    - au moins deux run IDs ;
    - lecture des snapshots courants si disponibles ;
    - fallback calcul direct si snapshot absent ;
    - comparaison table par metric ;
    - delta absolu ;
    - delta relatif si denominateur non nul ;
    - indication `better/worse/neutral/unknown` seulement pour metrics simples.

42. Metrics comparees minimum :
    - cout ;
    - duree ;
    - tokens ;
    - agent session count ;
    - tool call count ;
    - model call count ;
    - sandbox session count ;
    - sandbox command count ;
    - goals validated ;
    - goals blocked ;
    - decisions validated ;
    - decisions superseded ;
    - contradictions ;
    - quality signal.

43. Ne pas introduire d'agent comparison report avance.

44. Enrichir `/runs` :
    - liste dense ;
    - status ;
    - title ;
    - mode ;
    - cout ;
    - tokens ;
    - duree ;
    - goals validated/blocked ;
    - quality signal ;
    - stop reason ;
    - derniere activite ;
    - selection de runs pour comparaison.

45. Enrichir `/runs/[runId]` overview :
    - status du run ;
    - objectif global ;
    - cout ;
    - tokens ;
    - duree ;
    - agents actifs ;
    - dernieres actions ;
    - goals validated/blocked ;
    - stop reason ;
    - quality signal ;
    - liens vers exports ;
    - liens vers timeline, metrics, artifacts, discussions, sandboxes.

46. Completer `/runs/[runId]/goals` :
    - objectifs ;
    - statuts ;
    - priorites ;
    - owners ;
    - participants ;
    - blockers ;
    - validation criteria ;
    - decisions liees ;
    - artifacts lies ;
    - timeline locale.

47. Completer `/runs/[runId]/agents` :
    - agents disponibles ;
    - agents actives ;
    - sessions ;
    - couts par agent ;
    - tokens par agent ;
    - model calls ;
    - outputs ;
    - validation status ;
    - taux d'erreurs ;
    - actions declenchees.

48. Completer `/runs/[runId]/timeline` :
    - event log ;
    - filtres par type/source ;
    - triggers ;
    - workflow actions ;
    - decisions ;
    - artifacts ;
    - discussions ;
    - sandbox events ;
    - model calls ;
    - Second Brain events ;
    - context compression events ;
    - export timeline.

49. Completer `/runs/[runId]/artifacts` :
    - artifacts ;
    - versions ;
    - auteurs ;
    - summaries ;
    - contenu ;
    - readiness ;
    - gaps ;
    - sources ;
    - liens decisions ;
    - manifest export si retenu.

50. Completer `/runs/[runId]/discussions` :
    - discussions ;
    - participants ;
    - rounds ;
    - summaries ;
    - decisions proposees ;
    - tool calls ;
    - couts ;
    - contradictions ;
    - arbitration links.

51. Completer `/runs/[runId]/metrics` :
    - cout total ;
    - tokens ;
    - model calls ;
    - tool calls ;
    - temps ;
    - agents couteux ;
    - contradictions ;
    - decisions ;
    - objectifs ;
    - scores/signaux ;
    - snapshots ;
    - exports ;
    - comparaison entre runs.

52. Completer `/runs/[runId]/sandboxes` :
    - sessions ;
    - provider ;
    - capabilities ;
    - commands ;
    - stdout/stderr previews ;
    - fichiers modifies ;
    - artifacts ;
    - exit codes ;
    - duree ;
    - tool calls ;
    - grants ;
    - repo tasks ;
    - prototype reports.

53. Ajouter vues Phase 07 dans le dashboard :
    - section Second Brain dans overview ou page dediee si route deja prevue ;
    - atoms ;
    - updates ;
    - notes ;
    - skips ;
    - State Digest ;
    - role snapshots ;
    - compression reports ;
    - Context Packs sources.

54. Ajouter vues Phase 08 dans le dashboard :
    - Tool Calls ;
    - Capability Grants ;
    - Repo Tasks ;
    - Prototype Artifacts ;
    - GitHub operations bornees.

55. Garder le dashboard dense, operationnel et lab :
    - pas de hero ;
    - pas de landing page ;
    - payloads JSON repliables ;
    - erreurs visibles ;
    - filtres utiles ;
    - layout stable mobile/desktop ;
    - textes courts ;
    - tableaux lisibles.

56. Ajouter tests unitaires Metrics Collector.

57. Ajouter tests unitaires exports.

58. Ajouter tests unitaires comparison.

59. Ajouter tests integration DB :
    - snapshots idempotents ;
    - aggregation depuis tables Phase 01 a 08 ;
    - exports stables ;
    - timeline depuis Event Store ;
    - SQLAlchemy aligne ;
    - `schema:check` Phase 09.

60. Ajouter tests API :
    - overview ;
    - metrics ;
    - snapshots ;
    - timeline ;
    - exports ;
    - comparison ;
    - empty run ;
    - failed run ;
    - gros payload redacted.

61. Ajouter tests dashboard :
    - toutes les pages PRD rendent sans crash ;
    - run overview affiche les metrics ;
    - timeline filtree ;
    - exports visibles ;
    - comparison selection fonctionne ;
    - panels Second Brain/Context visibles ;
    - panels Tools/Grants/Repo/Prototype visibles ;
    - erreurs et empty states propres.

62. Ajouter E2E avec OpenRouter mocke :
    - creer deux runs fixtures ;
    - produire model calls mockes ;
    - produire tool calls ;
    - produire sandbox usage ;
    - produire discussions et decisions ;
    - produire Second Brain candidates ;
    - generer snapshots ;
    - ouvrir dashboard ;
    - comparer les deux runs ;
    - telecharger exports.

63. Ajouter validation manuelle avec OpenRouter reel via Model Router si le run de validation produit des model calls.

64. Documenter que Phase 09 ne lance pas de finalization complete.

65. Documenter les frontieres Phase 10, y compris les exports PRD non encore finalises : markdown final, JSON complet borne du run si retenu, CSV metrics si requis, et bundle final.

## Modele De Donnees Concerne

Tables principalement utilisees :

- `runs` ;
- `goals` ;
- `goal_status_history` ;
- `events` ;
- `workflow_actions` ;
- `triggers` ;
- `agents` ;
- `agent_sessions` ;
- `work_sessions` ;
- `context_packs` ;
- `role_snapshots` ;
- `model_calls` ;
- `tool_calls` ;
- `sandbox_sessions` ;
- `sandbox_commands` ;
- `capability_grants` ;
- `repo_tasks` si creee en Phase 08 ;
- `sandbox_artifacts` si creee en Phase 08 ;
- `decisions` ;
- `artifacts` ;
- `artifact_versions` ;
- `discussions` ;
- `discussion_rounds` ;
- `knowledge_atoms` ;
- `second_brain_updates` ;
- `metrics_snapshots`.

Extensions recommandees si absentes :

- `metrics_snapshots.dedupe_key` ;
- `metrics_snapshots.source_hash` ;
- `metrics_snapshots.contract_version` ;
- `metrics_snapshots.is_current` ;
- `metrics_snapshots.supersedes_snapshot_id` ;
- `metrics_snapshots.generated_by` ;
- index `(run_id, scope_type, scope_id)` ;
- index `(run_id, scope_type, is_current)` si `is_current` existe ;
- unicite logique `(run_id, scope_type, scope_id, source_hash, contract_version)`.
- unicite d'un current par `(run_id, scope_type, scope_id, contract_version)` pour les snapshots Phase 09.

Les champs `dedupe_key`, `source_hash`, `contract_version` et `is_current` peuvent etre nullables uniquement pour la migration/backfill. Tout snapshot cree par le code Phase 09 doit les renseigner.

Aucune table `final_reports` n'est ajoutee en Phase 09.

Aucune table dediee avancee de comparaison n'est requise. La comparaison simple peut etre calculee a la demande depuis `metrics_snapshots`.

Prisma reste canonique. SQLAlchemy suit Prisma.

## Metrics Collector V1

Le Metrics Collector lit les sources existantes. Il ne devient pas un orchestrateur.

Il peut :

- calculer des totaux ;
- agreger par scope ;
- creer des snapshots idempotents ;
- exposer les snapshots au dashboard ;
- alimenter les exports ;
- alimenter la comparaison simple.

Il ne peut pas :

- modifier une decision ;
- valider un goal ;
- finaliser un run ;
- corriger un artifact ;
- masquer une erreur ;
- appeler OpenRouter directement ;
- declencher un agent de scoring final.

Les metrics doivent etre derivees de donnees persistantes et explicables.

## Exports V1 Bornes

Les exports Phase 09 sont des sorties observables, pas un rapport final.

Regles communes :

- JSON valide ;
- `schema_name` et `schema_version` ;
- `run_id` ;
- `generated_at` ;
- `source_refs` ou `source_snapshot_id` ;
- payloads volumineux bornes ;
- secrets redacted ;
- ordre stable ;
- tests snapshot ou golden files ;
- erreurs explicites.

Exports inclus :

- `metrics_report.json` ;
- `timeline_export.json` ;
- `decision_log.json` ;
- `second_brain_candidates.json`.

Export optionnel :

- `artifact_bundle_manifest.json`.

Explicitement exclu :

- `07_final_report.md` ;
- rapport Markdown final ;
- JSON complet non borne du run ;
- CSV metriques si non necessaire a Phase 09 ;
- agent comparison report avance.

## Run Comparison Simple

La comparaison simple est une vue d'experimentation.

Elle doit permettre de comparer au moins deux runs sur les criteres PRD sans pretendre juger automatiquement le meilleur run.

Elle affiche :

- valeur par run ;
- delta ;
- tendance simple ;
- warning si source incomplete ;
- liens vers les snapshots et les pages run.

Elle ne doit pas :

- produire un benchmark final ;
- declarer un winner global ;
- remplacer le Validation Manager ;
- declencher une finalisation.

## API Et Dashboard

L'API Phase 09 est principalement en lecture.

Les mutations autorisees sont internes ou protegees :

- recalcul snapshot ;
- regeneration export cache si cache retenu ;
- refresh metrics pour tests/dev.

Les endpoints `GET` doivent rester read-only. Un download d'export ou une comparaison a la demande ne doit pas ecrire dans `events`, sauf si un job interne separe a explicitement materialise l'export ou le snapshot.

Aucune mutation publique ne doit modifier :

- events ;
- decisions ;
- artifacts ;
- Second Brain notes ;
- goals ;
- run status final.

Le dashboard reste un cockpit de laboratoire. La premiere experience utile reste `/runs`.

## Tests Et Verifications

Tests unitaires minimum :

- aggregation couts/tokens ;
- latences ;
- model calls failed/completed ;
- tool calls denied/failed/completed ;
- sandbox durations ;
- goals status counts ;
- discussion rounds ;
- decisions superseded ;
- contradictions depuis payloads existants ;
- Second Brain RAS/dedupe metrics ;
- context compression metrics ;
- source hash stable ;
- events audit metrics/export/comparison exclus du source hash par defaut ;
- snapshot idempotent ;
- export redaction ;
- comparison delta.

Tests integration :

- migration Phase 09 apres Phase 08 ;
- `schema:check` Phase 09 ;
- SQLAlchemy aligne ;
- metrics depuis run complet fixture ;
- metrics depuis run failed ;
- metrics depuis run sans sandbox ;
- metrics depuis run sans Second Brain ;
- timeline export depuis Event Store ;
- timeline export exclut audit metrics/export/comparison par defaut ;
- exports JSON valides ;
- comparison deux runs.

Tests API :

- endpoints metrics ;
- endpoints snapshots ;
- endpoints exports ;
- endpoint comparison ;
- pagination timeline ;
- filtres dashboard ;
- empty states ;
- erreurs propres.

Tests dashboard :

- `/runs` rend sans crash ;
- `/runs/[runId]` rend overview complet ;
- `/goals`, `/agents`, `/timeline`, `/artifacts`, `/discussions`, `/metrics`, `/sandboxes` rendent sans crash ;
- comparison UI fonctionne ;
- exports visibles ;
- payloads longs ne cassent pas le layout ;
- panels Second Brain/Context visibles ;
- panels Tools/Grants/Repo/Prototype visibles.

E2E avec OpenRouter mocke :

- deux runs observables existent ;
- snapshots sont crees ;
- exports sont telechargeables ;
- dashboard compare les runs ;
- timeline montre la causalite ;
- aucune finalization complete n'est lancee.

Validation manuelle obligatoire si model calls reels :

```bash
docker compose -f infra/docker-compose.yml up -d postgres redis
npm run db:migrate
npm run schema:check
npm run dev:orchestrator
npm run dev:worker
npm run dev:dashboard
```

Creer au moins deux runs comparables :

```bash
curl -X POST http://localhost:8000/runs \
  -H "Content-Type: application/json" \
  -d '{"title":"Phase 09 Metrics Smoke A","mode":"goal_control_plane","initial_prompt":"Creer un mini-SaaS de fiches de revision avec observations metrics completes."}'

curl -X POST http://localhost:8000/runs \
  -H "Content-Type: application/json" \
  -d '{"title":"Phase 09 Metrics Smoke B","mode":"goal_control_plane","initial_prompt":"Creer une variante plus technique du meme mini-SaaS avec sandbox et artifacts observables."}'
```

Verifications attendues :

- OpenRouter reel passe uniquement par Model Router ;
- `model_calls` contient provider `openrouter` ;
- aucun appel direct OpenRouter n'existe ;
- `metrics_snapshots` contient un snapshot `run` courant par run ;
- exports JSON sont valides ;
- dashboard affiche les pages PRD ;
- comparison affiche au moins deux runs ;
- aucun `07_final_report.md` complet n'est produit ;
- aucune run finalization complete n'est executee.

## Criteres D'Acceptation

Phase 09 est acceptee si :

- Prisma contient les ajouts Phase 09 necessaires ;
- SQLAlchemy est aligne ;
- `schema:check` Phase 09 passe ;
- `bootstrap_observable_run` fonctionne encore ;
- `goal_control_plane_run` reste le graph principal ;
- Metrics Collector V1 calcule couts, tokens, latences, model calls, tool calls, sandbox usage, discussions, rounds, goals, contradictions, decisions, artifacts, Second Brain et context compression ;
- `metrics_snapshots` sont crees par run et par scope ;
- les snapshots sont idempotents ;
- les agregats sont reproductibles ;
- le dashboard affiche toutes les pages V1 PRD ;
- le run overview affiche status, objectif global, cout, tokens, duree, goals validated/blocked, agents actifs, dernieres actions, stop reason et quality signal ;
- les vues Phase 07 Second Brain/Context sont visibles ;
- les vues Phase 08 Tools/Grants/Repo/Prototype sont visibles ;
- timeline export vient de l'Event Store ;
- `metrics_report.json` est disponible ;
- `timeline_export.json` est disponible ;
- `decision_log.json` est disponible ;
- `second_brain_candidates.json` est disponible ;
- run comparison simple compare au moins deux runs sur les criteres PRD ;
- l'API est principalement en lecture ;
- les mutations internes sont protegees ;
- OpenRouter reel reste utilise uniquement via Model Router en validation manuelle ;
- aucun agent ne bypass le Model Router ;
- le dashboard reste cockpit lab, dense et observable ;
- pas de landing page ;
- tests unitaires, integration, API, dashboard et E2E avec OpenRouter mocke passent ;
- validation manuelle avec OpenRouter reel est documentee ;
- `07_final_report.md` complet n'est pas produit ;
- run finalization complete n'est pas implementee ;
- Validation Manager complet n'est pas implemente ;
- acceptance finale V1 reste Phase 10.

## Risques Et Arbitrages

Risque : transformer Phase 09 en phase de finalisation.

Arbitrage : Phase 09 produit exports bornes, metrics et comparison simple. Phase 10 garde final report complet, hardening final, run finalization et acceptance finale.

Risque : metrics incoherentes entre API, dashboard et exports.

Arbitrage : un seul Metrics Collector et des snapshots persistants alimentent toutes les vues.

Risque : snapshots dupliques a chaque recalcul.

Arbitrage : dedupe key, source hash, contract version et snapshot courant.

Risque : timeline export reconstruite differemment du dashboard.

Arbitrage : Event Store append-only est la source de verite timeline.

Risque : quality signal devient un score final.

Arbitrage : signal borne, derive de sources existantes, jamais acceptance automatique.

Risque : comparaison trop ambitieuse.

Arbitrage : deltas simples sur metrics PRD, pas de winner global, pas d'agent comparison report avance.

Risque : dashboard trop large.

Arbitrage : pages PRD completes, navigation dense, panneaux repliables, filtres, pas de landing page.

Risque : exports exposent trop de payloads.

Arbitrage : redaction, previews, bornes de taille et schemas explicites.

Risque : drift Prisma / SQLAlchemy.

Arbitrage : Prisma canonique, SQLAlchemy mirror, check Phase 09 obligatoire.

## Preparation Phase 10

Phase 10 pourra s'appuyer sur Phase 09 pour finaliser la V1.

Preparations attendues en fin de Phase 09 :

- Metrics Collector complet ;
- snapshots fiables ;
- dashboard V1 complet ;
- exports observables bornes ;
- comparison simple ;
- timeline robuste ;
- quality signals lisibles ;
- frontieres de finalization explicites.

Phase 10 devra couvrir clairement :

- `07_final_report.md` complet ;
- Final Report V1 ;
- hardening final ;
- run finalization complete ;
- Validation Manager complet si retenu ;
- acceptance finale V1 ;
- verification des criteres V1 de bout en bout ;
- documentation finale de release ;
- correction des gaps bloquants detectes par Phase 09.
