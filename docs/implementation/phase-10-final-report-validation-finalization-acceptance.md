# Phase 10 - Final Report, Validation Manager, Run Finalization, hardening et acceptance V1

## Intention

Phase 10 cloture la V1 de Charlotte.

Les phases 01 a 09 ont livre le socle observable, le Control Plane, les agents de domaine, les artifacts versionnes, la boucle review/discussion/arbitration, les artifacts V1 etendus, le Second Brain local, le Context Compressor, le sandbox provider local, les tools/repo/prototypes, le dashboard complet, les metrics, les exports bornes et la comparaison simple.

Phase 10 doit maintenant transformer cet ensemble en V1 finalisable :

- Validation Manager complet ;
- action `run_finalization` orchestree par LangGraph et Goal Engine ;
- conditions d'arret explicites ;
- `07_final_report.md` complet, versionne et source-bound ;
- exports V1 finalises et bundles ;
- hardening final ;
- acceptance V1 end-to-end ;
- dashboard pret pour demo/release locale.

La phase reste bornee : elle ferme la V1, elle ne cree pas une nouvelle plateforme. Charlotte reste goal-driven, pas pipeline-driven. `run_finalization` est une workflow action declenchee par les goals, triggers et readiness, pas une sequence fixe imposee a tous les runs.

## Perimetre

Phase 10 couvre :

- Validation Manager V1 complet :
  - verification des goals `required` ;
  - criteres de validation manquants ;
  - artifacts manquants ;
  - gaps explicites ;
  - reviews recommandees ;
  - arbitrations recommandees ;
  - blockers ;
  - readiness globale ;
- trigger `all_required_goals_validated` final ;
- workflow action `run_finalization` executable via LangGraph ;
- integration Goal Engine pour toute transition finale de goal et de run ;
- conditions d'arret reussies, budget, blocage, erreur technique et interruption utilisateur ;
- Final Report V1 complet `07_final_report.md` via Artifact Manager ;
- versioning du Final Report ;
- sources, decisions, metrics, timeline et limitations liees au Final Report ;
- validation Pydantic et JSON Schema du Final Report ;
- exports V1 finalises :
  - `metrics_report.json` ;
  - `timeline_export.json` ;
  - `decision_log.json` ;
  - `second_brain_candidates.json` ;
  - `artifact_bundle_manifest.json` ;
  - bundle artifacts final ;
  - rapport Markdown final ;
  - CSV metrics si requis par la config V1 ;
  - JSON run borne si retenu ;
  - structured logs si non couverts par timeline/export ;
- acceptance V1 end-to-end ;
- hardening schema, config, contracts, prompts, redaction, idempotence, retries, stop reasons, budgets et error states ;
- dashboard readiness final ;
- release/demo script local ;
- documentation finale de validation V1 ;
- tests unitaires, integration, API, dashboard, E2E et validation manuelle avec OpenRouter reel via Model Router.

## Hors Perimetre

Phase 10 ne couvre pas :

- nouvelle hierarchie agents hors PRD V1 ;
- nouveau moteur d'orchestration ;
- pipeline fixe de finalisation ;
- scoring qualite final automatique non explicable ;
- benchmark avance ;
- agent comparison report avance ;
- nouvelle plateforme d'exports ;
- deploy production ;
- merge PR ;
- force push ;
- push direct `main` ou `master` ;
- suppression destructive ;
- Obsidian ;
- MCP Obsidian ;
- vault externe ;
- provider sandbox distant obligatoire ;
- Docker Sandboxes operationnel obligatoire ;
- appels OpenRouter directs hors Model Router ;
- remplacement de Prisma ;
- divergence SQLAlchemy ;
- features V2.

Ecart PRD Docker : le PRD cible Docker Sandboxes comme provider V1, mais la decision utilisateur est prioritaire. L'acceptance V1 utilise `LocalSandboxProvider` comme provider actif et operationnel. L'interface `SandboxProvider` reste compatible Docker pour un futur `DockerSandboxesProvider`, mais Docker Sandboxes ne doit pas etre exige pour accepter la V1.

## Pre-Requis Et Dependances Phase 09

Phase 10 depend de :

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
- Work Sessions Product, CTO, Marketing et Review ;
- sous-agents et reports structures ;
- Supervisor Rollup Reports ;
- Review Reports ;
- Discussion Manager ;
- Arbitration par Project Director ;
- Artifact Manager ;
- artifacts V1 Phase 06 :
  - `01_project_brief.md` ;
  - `02_prd.md` ;
  - `03_tech_spec.md` ;
  - `04_marketing_plan.md` ;
  - `05_backlog.md` ;
  - `06_risk_review.md` ;
  - Decision Log enrichi ;
  - Final Report readiness si present ;
- Second Brain local Charlotte ;
- Context Compressor ;
- State Digest courant ;
- role snapshots supersedes ;
- LocalSandboxProvider operationnel Phase 08 ;
- Tool Registry et Tool Executor ;
- repo tasks et GitHub operations bornees ;
- prototype tasks si presentes ;
- Metrics Collector complet ;
- `metrics_snapshots` fiables ;
- dashboard V1 complet ;
- exports Phase 09 bornes ;
- run comparison simple ;
- Prisma canonique ;
- SQLAlchemy mirror.

Contraintes heritees :

- PostgreSQL reste la verite operationnelle ;
- Prisma reste canonique ;
- SQLAlchemy suit Prisma ;
- toute action significative ecrit un event ;
- les transitions de goals passent par Goal Engine ;
- le Control Plane ne decide pas du fond produit, tech ou marketing ;
- les artifacts sont produits via Artifact Manager ;
- Second Brain reste local Charlotte, pas Obsidian ;
- dashboard reste cockpit lab, pas landing page ;
- actions Git dangereuses restent interdites.

## Livrables

Validation Manager :

- `apps/orchestrator/charlotte/validation/manager.py` ;
- `apps/orchestrator/charlotte/validation/contracts.py` ;
- `apps/orchestrator/charlotte/validation/readiness.py` ;
- `apps/orchestrator/charlotte/validation/checks.py` ;
- `apps/orchestrator/charlotte/validation/recommendations.py` ;
- `apps/orchestrator/charlotte/validation/stop_conditions.py` ;
- JSON Schema `validation_readiness.schema.json` ;
- JSON Schema `run_finalization_result.schema.json`.

Run finalization :

- support complet de workflow action `run_finalization` ;
- node ou sous-graphe LangGraph dedie ;
- dispatcher idempotent ;
- events `run_finalization_requested`, `run_finalization_started`, `run_finalization_completed`, `run_finalization_failed`, `run_finalization_skipped` ;
- stop reasons normalises ;
- final summary robuste sur `runs.final_summary`.

Final Report :

- `apps/orchestrator/charlotte/artifacts/final_report.py` ;
- `apps/orchestrator/charlotte/artifacts/final_report_sources.py` ;
- `apps/orchestrator/charlotte/artifacts/final_report_contracts.py` ;
- prompt `packages/prompts/artifacts/final_report.md` ;
- schema `final_report_artifact.schema.json` ;
- artifact `07_final_report.md` ;
- version courante source-bound ;
- readiness finale et limitations explicites.

Exports :

- service final `RunExportService` enrichi ;
- `metrics_report.json` final ;
- `timeline_export.json` final ;
- `decision_log.json` final ;
- `second_brain_candidates.json` final ;
- `artifact_bundle_manifest.json` final ;
- archive ou dossier bundle final si retenu ;
- `metrics_report.csv` si requis par config ;
- `run_export.json` borne si retenu ;
- `structured_logs.json` si retenu ;
- schemas JSON et validation Pydantic pour tous les exports retenus.

Compatibilite Phase 09 :

- les endpoints Phase 09 restent conserves et non cassants ;
- le manifest Phase 10 est une version finale etendue qui peut inclure `07_final_report.md` ;
- les alias ou nouveaux endpoints Phase 10 ne doivent pas changer le sens des exports Phase 09 ;
- `artifact_bundle_manifest.json` Phase 10 porte une `schema_version` distincte si son contenu inclut le Final Report.

API :

- `GET /runs/{run_id}/validation/readiness` ;
- `GET /runs/{run_id}/validation/checks` ;
- `POST /runs/{run_id}/finalize` endpoint interne/protege ou dashboard lab si flag actif ;
- `GET /runs/{run_id}/final-report` ;
- `GET /runs/{run_id}/exports/artifact-bundle` ;
- `GET /runs/{run_id}/exports/metrics-csv` si retenu ;
- `GET /runs/{run_id}/exports/run-json` si retenu ;
- endpoints existants Phase 09 conserves.

Dashboard :

- readiness finale dans `/runs/[runId]` ;
- panel Validation Manager ;
- liste des required goals et criteres ;
- blockers et gaps ;
- recommendations review/arbitration ;
- status `run_finalization` ;
- Final Report visible dans `/runs/[runId]/artifacts` ;
- liens exports/bundle ;
- stop reason explicite ;
- demo checklist visible ou documentee hors UI.

Documentation :

- `docs/implementation/phase-10-e2e.md` ;
- `docs/implementation/v1_acceptance.md` ;
- `docs/implementation/finalization.md` ;
- mise a jour `docs/implementation/local_dev.md` si necessaire ;
- release/demo script local documente.

## Plan D'Implementation

1. Auditer l'etat Phase 09 :
   - `schema:check` passe ;
   - `bootstrap_observable_run` fonctionne ;
   - `goal_control_plane_run` fonctionne ;
   - dashboard PRD complet rend sans crash ;
   - metrics snapshots existent ;
   - exports Phase 09 existent ;
   - artifacts V1 existent ou gaps explicites ;
   - LocalSandboxProvider est operationnel ;
   - Second Brain local est operationnel ;
   - OpenRouter passe uniquement par Model Router.

2. Verifier le schema existant :
   - `runs.stop_reason` ;
   - `runs.final_summary` ;
   - `goals.validation_criteria` ;
   - `goals.blockers` ;
   - `goals.linked_artifacts` ;
   - `goals.linked_metrics` ;
   - `workflow_actions` avec type `run_finalization` ;
   - `artifacts` et `artifact_versions` ;
   - `metrics_snapshots` ;
   - `events`.

3. Ajouter seulement des migrations additives si necessaire :
   - champs readiness JSONB si les metadata existantes ne suffisent pas ;
   - champs finalization payload si necessaire ;
   - index sur `run_id`, `status`, `priority`, `artifact_type`, `created_at` ;
   - aucune migration destructive ;
   - aucun rename de keys Phase 01 a 09.

4. Garder Prisma canonique et SQLAlchemy mirror :
   - mettre a jour Prisma d'abord ;
   - generer/appliquer migration ;
   - aligner SQLAlchemy ;
   - mettre a jour `schema:check` Phase 10 ;
   - documenter tout ecart volontaire comme gap, pas comme divergence silencieuse.

5. Definir le contrat `ValidationReadiness` :
   - `schema_name` ;
   - `schema_version` ;
   - `run_id` ;
   - `generated_at` ;
   - `required_goals_total` ;
   - `required_goals_validated` ;
   - `required_goals_blocked` ;
   - `missing_validation_criteria` ;
   - `missing_artifacts` ;
   - `artifact_gaps` ;
   - `missing_metrics` ;
   - `missing_exports` ;
   - `second_brain_pending_candidates` ;
   - `recommended_reviews` ;
   - `recommended_arbitrations` ;
   - `blockers` ;
   - `warnings` ;
   - `readiness_status` ;
   - `can_finalize` ;
   - `source_refs`.

6. Implementer `ValidationManager.evaluate_run(run_id)` :
   - lire goals required ;
   - lire validation criteria ;
   - lire blockers ;
   - lire artifacts courants ;
   - lire reviews, discussions, arbitrations et decisions ;
   - lire metrics snapshots ;
   - lire exports disponibles ;
   - lire Second Brain candidates ;
   - lire sandbox/repo/prototype state si applicable ;
   - produire readiness explicable.

7. Verifier les goals `required` :
   - status `validated` requis pour finalisation reussie ;
   - status `blocked`, `needs_input`, `needs_review` ou `needs_arbitration` bloque ou recommande action ;
   - goals `recommended` peuvent produire warnings ;
   - goals `optional` et `experimental` peuvent etre abandonnes avec rationale.

8. Verifier les criteres de validation :
   - chaque goal required doit avoir des criteres ;
   - chaque critere doit etre satisfait, skipped avec rationale, ou converti en gap ;
   - un critere sans source ne valide pas le goal ;
   - un critere contradictoire recommande arbitration.

9. Verifier les artifacts V1 :
   - `01_project_brief.md` ;
   - `02_prd.md` ;
   - `03_tech_spec.md` ;
   - `04_marketing_plan.md` ;
   - `05_backlog.md` ;
   - `06_risk_review.md` ;
   - `07_final_report.md` apres generation ;
   - Decision Log enrichi ;
   - artifacts optionnels si presents : prototype, test report, PR GitHub, benchmark simple.

10. Les artifacts manquants doivent etre classes :
    - bloquant si requis V1 et aucune explication ;
    - gap explicite si le run manque une source ou un budget ;
    - optionnel si hors V1 core.

11. Verifier reviews et arbitrations :
    - review finale recommandee si artifacts V1 changent apres derniere review ;
    - arbitration recommandee si contradiction non tranchee ;
    - aucune decision de fond ne doit etre modifiee par Validation Manager ;
    - Project Director reste responsable de validation finale.

12. Verifier blockers :
    - blocker critique non resolu bloque la finalisation ;
    - blocker non critique apparait dans limitations ;
    - blocker technique persistant produit stop reason `technical_blocker` ou equivalent.

13. Verifier metrics et exports :
    - snapshot run courant ;
    - `metrics_report.json` valide ;
    - `timeline_export.json` valide ;
    - `decision_log.json` valide ;
    - `second_brain_candidates.json` valide ;
    - bundle artifacts final present ou gap explicite ;
    - CSV/JSON/Markdown final presents si actives par config.

14. Verifier Second Brain :
    - candidates traites, accepted ou skipped avec rationale ;
    - RAS gate applique ;
    - dedupe applique ;
    - notes locales ecrites sous `SECOND_BRAIN_STORE_PATH` si update acceptee ;
    - aucune dependance Obsidian.

15. Definir readiness statuses :
    - `not_ready` ;
    - `needs_review` ;
    - `needs_arbitration` ;
    - `blocked` ;
    - `ready_with_gaps` ;
    - `ready` ;
    - `finalized` ;
    - `failed`.

16. Construire les triggers depuis readiness :
    - `goal_ready_for_review` si review manquante ;
    - `goal_needs_arbitration` si conflit de fond ;
    - `all_required_goals_validated` si tous les required goals sont validated ;
    - `second_brain_candidate_detected` si candidates non traitees ;
    - `run_finalization` seulement si readiness compatible.

17. Implementer workflow action `run_finalization` :
    - creee par Run Coordinator depuis trigger/readiness ;
    - dedupe key stable `run_id + readiness_source_hash + contract_version` ;
    - executee par dispatcher ;
    - orchestree dans LangGraph ;
    - idempotente ;
    - visible dans events et dashboard.

18. `run_finalization` doit faire :
    - recharger readiness ;
    - refuser si readiness obsolete ;
    - produire ou mettre a jour exports finaux ;
    - produire ou mettre a jour `07_final_report.md` ;
    - demander review finale si necessaire ;
    - demander arbitration si necessaire ;
    - valider le rapport final via Project Director ;
    - mettre `runs.status` et `runs.stop_reason` via une transition controlee ;
    - ecrire final summary ;
    - ecrire events.

19. `run_finalization` ne doit pas :
    - appeler OpenRouter directement ;
    - bypasser Artifact Manager ;
    - bypasser Goal Engine ;
    - ecrire dans Obsidian ;
    - executer une action Git dangereuse ;
    - finaliser un run avec blocker critique non resolu ;
    - cacher un gap en le transformant en succes silencieux.

20. Definir conditions d'arret reussi :
    - tous les goals `required` sont `validated` ;
    - blockers critiques resolus ;
    - artifacts V1 core presents ;
    - exports V1 core presents ;
    - gaps explicites acceptes seulement pour outputs optionnels ou config-gated ;
    - tout output core manquant produit un stop reason non-success, par exemple `incomplete_required_outputs` ;
    - metrics et exports disponibles ;
    - Second Brain candidates traites ;
    - dashboard observable ;
    - Final Report produit et valide ;
    - review finale `approve` ou seuil qualitatif/quantitatif final atteint selon config ;
    - Project Director valide la cloture ;
    - stop reason `completed` ou `finalized`.

21. Definir conditions d'arret budget :
    - budget tokens atteint ;
    - budget cout atteint ;
    - budget temps atteint ;
    - nombre maximal d'iterations atteint ;
    - final report peut etre partiel avec limitations si config le permet ;
    - stop reason explicite.

22. Definir conditions d'arret blocage :
    - blocker critique non resolu ;
    - contradiction impossible a arbitrer ;
    - manque d'information essentiel ;
    - artifact requis impossible a produire ;
    - erreur technique persistante ;
    - stop reason explicite.

23. Definir conditions d'arret utilisateur :
    - interruption explicite ;
    - validation manuelle ;
    - changement majeur d'objectif ;
    - final report marque avec limitations si applicable.

24. Implementer `07_final_report.md` via Artifact Manager :
    - artifact key `07_final_report` ;
    - artifact type `final_report` ;
    - content format `markdown` ;
    - versioning identique aux autres artifacts ;
    - source hash ;
    - content hash ;
    - contract version ;
    - dedupe key ;
    - current version ;
    - source refs obligatoires.

25. Sections obligatoires du Final Report :
    - synthese ;
    - concept ;
    - MVP et scope ;
    - architecture ;
    - marketing ;
    - backlog ;
    - risques ;
    - decisions ;
    - open questions ;
    - metrics ;
    - timeline ;
    - prototypes et GitHub si presents ;
    - Second Brain candidates ;
    - limitations.

26. Sources du Final Report :
    - objectif global ;
    - goals required/recommended ;
    - artifacts V1 courants ;
    - decision log ;
    - review reports ;
    - discussion summaries ;
    - arbitration results ;
    - metrics snapshot courant ;
    - timeline export ;
    - sandbox/prototype reports si presents ;
    - repo/GitHub reports si presents ;
    - Second Brain candidates/update reports ;
    - State Digest et role snapshots pertinents.

27. Le Final Report doit distinguer :
    - faits derives de sources ;
    - decisions validees ;
    - hypotheses ;
    - gaps ;
    - limitations ;
    - open questions ;
    - outputs optionnels absents.

28. Le Final Report doit etre source-bound :
    - chaque section majeure porte `source_refs` dans metadata ;
    - le markdown peut rester lisible sans exposer tout le payload ;
    - les payloads volumineux restent bornes ;
    - secrets redacted.

29. Ajouter review finale du Final Report :
    - coherence avec artifacts V1 ;
    - coherence decisions ;
    - coherence metrics ;
    - gaps explicites ;
    - absence de claims sans source ;
    - recommendation `approve`, `needs_revision`, `blocked`.

30. Definir le seuil final de review :
    - par defaut `recommendation=approve` ;
    - si un score numerique est configure, seuil minimal explicite dans config ;
    - `needs_revision` ou `blocked` empeche `completed/finalized` ;
    - la decision Project Director ne peut pas contourner un `blocked` sans arbitration explicite et nouvelle review.

31. Project Director valide la cloture :
    - lit readiness ;
    - lit Final Report courant ;
    - lit review finale ;
    - valide, demande revision, demande arbitration ou stoppe avec rationale ;
    - ne doit pas contourner blockers critiques.

31. Finaliser exports V1 :
    - stabiliser schema versions ;
    - ordre deterministe ;
    - redaction secrets ;
    - bornes de taille ;
    - source refs ;
    - validation Pydantic ;
    - JSON Schema ;
    - golden tests.

32. Finaliser `metrics_report.json` :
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
    - quality signals ;
    - finalization metrics ;
    - warnings.

33. Finaliser `timeline_export.json` :
    - source Event Store ;
    - ordre `created_at`, puis `id` ;
    - audit events inclus ou exclus selon config ;
    - payloads redacted ;
    - pagination interne si necessaire ;
    - aucun rebuild depuis tables metier seulement.

34. Finaliser `decision_log.json` :
    - decisions proposed, validated, rejected, superseded ;
    - rationale ;
    - alternatives ;
    - linked goals ;
    - linked artifacts ;
    - linked discussions ;
    - linked arbitrations ;
    - source refs.

35. Finaliser `second_brain_candidates.json` :
    - atoms candidates ;
    - accepted/skipped ;
    - RAS rationale ;
    - dedupe report ;
    - notes locales creees ou mises a jour ;
    - warnings ;
    - source refs ;
    - aucune ecriture pendant export.

36. Finaliser bundle artifacts :
    - manifest ;
    - artifacts courants ;
    - Final Report ;
    - exports JSON ;
    - metrics CSV si retenu ;
    - structured logs si retenu ;
    - checksums ;
    - generated_at ;
    - source snapshot IDs ;
    - limitations.

37. Combler les gaps Phase 09 :
    - rapport Markdown final = `07_final_report.md` ;
    - JSON complet du run remplace par `run_export.json` borne si retenu ;
    - CSV metrics ajoute si requis ;
    - artifact bundle finalise ;
    - logs structures couverts par timeline ou export dedie.

38. Hardening schema :
    - migration order documente ;
    - migration sur DB vide ;
    - migration apres Phase 09 ;
    - rollback manuel documente si applicable ;
    - `schema:check` Phase 10 couvre Phase 01 a 10 ;
    - SQLAlchemy mirror aligne ;
    - enums et action types synchronises.

39. Hardening config :
    - `.env.example` coherent avec decisions utilisateur ;
    - `SANDBOX_PROVIDER=local` pour V1 active ;
    - commentaire/documentation sur compatibilite Docker future ;
    - budgets requis ;
    - model routing par role ;
    - triggers config ;
    - capabilities config ;
    - autonomy config ;
    - dashboard flags ;
    - validation au demarrage.

40. Hardening prompts/contracts :
    - prompts versionnes ;
    - contrats Pydantic stricts ;
    - JSON Schema synchronise ;
    - repair attempts bornees ;
    - output invalide visible ;
    - no silent promotion.

41. Hardening secrets et redaction :
    - OpenRouter key jamais exposee ;
    - GitHub token jamais expose ;
    - sandbox env allowliste ;
    - exports redacted ;
    - logs redacted ;
    - dashboard previews bornees.

42. Hardening idempotence :
    - readiness recalculable ;
    - `run_finalization` deduplicable ;
    - Final Report generation idempotente ;
    - export regeneration idempotente ;
    - bundle idempotent ;
    - retry explicite ne duplique pas artifacts ou events metier.

43. Hardening retries et stop reasons :
    - retry max par action ;
    - erreur permanente visible ;
    - stop reason normalise ;
    - budget stop visible ;
    - user stop visible ;
    - blocker stop visible ;
    - finalization failed visible.

44. Hardening couts et budgets :
    - budget tokens ;
    - budget cout ;
    - budget temps ;
    - iterations max ;
    - discussion rounds max ;
    - model calls par role ;
    - finalization ne depasse pas budget sans stop explicite.

45. Hardening dashboard :
    - toutes les pages PRD rendent ;
    - empty states ;
    - error states ;
    - loading states ;
    - payloads longs bornes ;
    - Final Report lisible ;
    - readiness lisible ;
    - exports accessibles ;
    - aucune landing page.

46. Ajouter release/demo script local :
    - demarrer Postgres/Redis ;
    - appliquer migrations ;
    - lancer schema check ;
    - lancer orchestrator ;
    - lancer worker ;
    - lancer dashboard ;
    - creer run ;
    - observer progression ;
    - verifier artifacts ;
    - lancer finalization ;
    - ouvrir Final Report ;
    - telecharger exports.

47. Documenter validation manuelle avec OpenRouter reel via Model Router :
    - cle `OPENROUTER_API_KEY` requise ;
    - tous les appels via Model Router ;
    - verifier `model_calls.provider=openrouter` ;
    - verifier absence d'appel direct ;
    - verifier cout/tokens.

48. Documenter GitHub/repo acceptance :
    - lecture repo locale ;
    - lecture PR/diff si configuree ;
    - commit/push branche dediee si `GITHUB_TOKEN` et config actives ;
    - pas de merge ;
    - pas de force push ;
    - pas de push main/master ;
    - skipped explicite si GitHub non configure.

## Modele De Donnees Concerne

Tables principalement utilisees :

- `runs` ;
- `goals` ;
- `goal_status_history` ;
- `triggers` ;
- `workflow_actions` ;
- `events` ;
- `agents` ;
- `agent_sessions` ;
- `work_sessions` ;
- `context_packs` ;
- `role_snapshots` ;
- `decisions` ;
- `artifacts` ;
- `artifact_versions` ;
- `discussions` ;
- `discussion_rounds` ;
- `model_calls` ;
- `tool_calls` ;
- `sandbox_sessions` ;
- `sandbox_commands` ;
- `capability_grants` ;
- `metrics_snapshots` ;
- `knowledge_atoms` ;
- `second_brain_updates` ;
- `repo_tasks` si presente ;
- `sandbox_artifacts` si presente.

Extensions possibles si absentes :

- readiness payload sur artifact/version ou metadata existante ;
- finalization payload sur workflow action output ;
- stop reason enum ou string normalisee ;
- `final_report` contract version dans metadata ;
- export manifest metadata.

Aucune table `final_reports` dediee n'est requise si Artifact Manager couvre correctement `07_final_report.md`.

Prisma reste canonique. SQLAlchemy suit Prisma.

## Validation Manager V1

Le Validation Manager est un service applicatif.

Il peut :

- evaluer readiness ;
- lister goals required non valides ;
- lister criteres manquants ;
- lister artifacts manquants ;
- lister gaps ;
- recommander review ;
- recommander arbitration ;
- recommander Second Brain update ;
- recommander finalization ;
- expliquer pourquoi un run ne peut pas etre finalise.

Il ne peut pas :

- valider seul une decision de fond ;
- modifier un artifact ;
- changer un goal sans Goal Engine ;
- cacher un blocker ;
- remplacer Project Director ;
- remplacer Review Supervisor ;
- produire un score magique final.

## Run Finalization

`run_finalization` est une workflow action.

Elle est declenchee quand le run est pret ou presque pret, selon readiness et triggers.

Elle doit rester :

- idempotente ;
- observable ;
- source-bound ;
- bornee par budget ;
- stoppable ;
- retry-safe ;
- compatible dashboard ;
- compatible LocalSandboxProvider V1 ;
- compatible Docker provider futur par interface.

Le chemin nominal est :

1. Validation Manager produit readiness.
2. Goal Engine confirme que les required goals sont valides ou signale les gaps.
3. Run Coordinator cree `run_finalization`.
4. Dispatcher lance le sous-graphe LangGraph.
5. Exports finaux sont verifies ou regeneres.
6. Artifact Manager produit `07_final_report.md`.
7. Review finale verifie le rapport.
8. Project Director valide ou refuse la cloture.
9. Run status, stop reason, final summary et events sont ecrits.
10. Dashboard affiche l'etat final.

Ce chemin n'est pas une pipeline globale de production des artifacts. Il ne s'applique qu'a la finalisation.

## Final Report V1

`07_final_report.md` est le livrable de cloture V1.

Il doit etre :

- markdown ;
- versionne ;
- current-version aware ;
- source-bound ;
- redacted ;
- lisible dans le dashboard ;
- exportable dans le bundle ;
- coherent avec metrics, decisions, artifacts et timeline.

Structure minimale :

1. Synthese
2. Concept
3. MVP et scope
4. Architecture
5. Marketing
6. Backlog
7. Risques
8. Decisions
9. Open questions
10. Metrics
11. Timeline
12. Prototypes et GitHub si presents
13. Second Brain candidates
14. Limitations

Le rapport doit dire clairement quand un element est absent, optional, skipped, blocked ou non configure.

## Tests Et Verifications

Tests unitaires minimum :

- Validation Manager required goals ;
- criteres manquants ;
- artifacts manquants ;
- blockers ;
- recommendations review ;
- recommendations arbitration ;
- readiness statuses ;
- stop conditions ;
- Final Report contract valide/invalide ;
- source refs obligatoires ;
- redaction secrets ;
- export validators ;
- bundle manifest ;
- idempotence finalization ;
- retry finalization ;
- stop reason mapping ;
- budget guard ;
- LocalSandboxProvider config acceptance.

Tests integration :

- migration Phase 10 apres Phase 09 ;
- migration Phase 10 sur DB vide ;
- SQLAlchemy aligne ;
- `schema:check` Phase 10 ;
- readiness depuis run complet ;
- readiness depuis run avec gaps ;
- readiness depuis run bloque ;
- finalization success ;
- finalization refuse un output core manquant ;
- finalization refuse une review finale `needs_revision` ou `blocked` ;
- finalization blocked ;
- finalization idempotent retry ;
- Final Report version creee ;
- exports finaux valides ;
- bundle final cree ;
- Second Brain candidates traites/skipped ;
- Event Store contient causalite complete.

Tests API :

- readiness endpoint ;
- validation checks endpoint ;
- finalization endpoint protege ;
- final report endpoint ;
- exports finaux ;
- bundle download ;
- erreurs 4xx propres pour run non pret ;
- erreurs 5xx redacted ;
- read-only endpoints sans mutation.

Tests dashboard :

- `/runs` affiche status final ;
- `/runs/[runId]` affiche readiness et stop reason ;
- `/runs/[runId]/goals` affiche required goals et blockers ;
- `/runs/[runId]/artifacts` affiche `07_final_report.md` ;
- `/runs/[runId]/timeline` affiche finalization ;
- `/runs/[runId]/metrics` affiche metrics finales ;
- `/runs/[runId]/sandboxes` affiche provider `local` ;
- exports visibles ;
- errors/empty/loading states propres ;
- aucun layout casse sur payload long.

E2E avec OpenRouter mocke :

- creer run complet fixture ;
- produire goals, work sessions, subagent reports, rollups, discussions, context packs, model calls mockes, events, artifacts, metrics, sandbox local, repo task, Second Brain candidates ;
- lancer readiness ;
- lancer finalization ;
- produire Final Report ;
- produire exports ;
- verifier dashboard ;
- relancer finalization et verifier idempotence.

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
  -d '{"title":"Phase 10 V1 Acceptance Smoke","mode":"goal_control_plane","initial_prompt":"Creer un mini-SaaS qui aide les etudiants a transformer leurs cours en fiches de revision, quiz et plans de revision, puis finaliser le run V1 avec rapport final et exports."}'
```

Verifications attendues :

- run lance depuis API ou dashboard ;
- objectif global cree ;
- goals secondaires crees ;
- required goals valides ou gaps explicites ;
- outputs core presents pour une finalisation success ;
- gaps uniquement optionnels/config-gated pour une finalisation success ;
- Work Sessions ouvertes ;
- subagent reports produits ;
- supervisor rollup reports produits ;
- discussion structuree presente si necessaire ;
- Context Packs produits ;
- model calls OpenRouter reels via Model Router ;
- aucun appel direct OpenRouter ;
- events ecrits en PostgreSQL ;
- artifacts versionnes ;
- `07_final_report.md` versionne ;
- metrics calculees ;
- exports finaux valides ;
- `sandbox_sessions.provider=local` ;
- repo/GitHub lecture fonctionne si configuree ;
- commit/push branche dediee fonctionne si configure et autorise ;
- Second Brain atoms accepted/skipped ;
- dashboard affiche toutes les pages V1 ;
- run finalise ou stoppe avec raison explicite.

## Criteres D'Acceptation

Phase 10 est acceptee si :

- Prisma contient les ajouts Phase 10 necessaires ;
- SQLAlchemy est aligne ;
- `schema:check` Phase 10 passe ;
- `bootstrap_observable_run` fonctionne encore ;
- `goal_control_plane_run` reste le graph principal ;
- Validation Manager V1 existe ;
- Validation Manager verifie required goals, criteres, artifacts, gaps, blockers, reviews et arbitrations ;
- readiness est explicable et visible ;
- `run_finalization` est une workflow action idempotente ;
- `run_finalization` passe par LangGraph, Goal Engine, Run Coordinator et dispatcher ;
- aucune pipeline fixe de finalisation globale n'est introduite ;
- conditions d'arret reussies, budget, blocage, erreur et utilisateur sont explicites ;
- `07_final_report.md` est produit via Artifact Manager ;
- Final Report est versionne ;
- Final Report est source-bound ;
- Final Report contient synthese, concept, MVP/scope, architecture, marketing, backlog, risques, decisions, open questions, metrics, timeline, prototypes/GitHub si presents, Second Brain candidates et limitations ;
- review finale atteint `approve` ou seuil final configure ;
- outputs core PRD existent : `07_final_report.md`, `metrics_report.json`, `timeline_export.json`, `decision_log.json`, `second_brain_candidates.json` ;
- gaps acceptes seulement pour outputs optionnels/config-gated ; tout output core manquant empeche une acceptance success ;
- Project Director valide ou refuse la cloture avec rationale ;
- Review finale peut demander revision ou blocker ;
- `metrics_report.json` est final ;
- `timeline_export.json` est final ;
- `decision_log.json` est final ;
- `second_brain_candidates.json` est final ;
- artifact bundle final est disponible ou gap explicite ;
- CSV metrics et JSON run borne sont presents si config V1 les active ;
- redaction/secrets sont appliques ;
- budgets et couts sont respectes ou stop reason explicite ;
- LocalSandboxProvider est le provider actif d'acceptance V1 ;
- l'interface SandboxProvider reste Docker-compatible ;
- Docker Sandboxes n'est pas requis pour accepter la V1 ;
- GitHub/repo integration fonctionne au moins en lecture ;
- commit/push sur branche dediee fonctionne si configure ;
- push main/master, force push, merge PR et deploy sont interdits ;
- Second Brain local Charlotte traite les atoms sans Obsidian ;
- dashboard affiche readiness, finalization, Final Report, metrics, exports et stop reason ;
- dashboard reste cockpit lab, pas landing page ;
- tests unitaires, integration, API, dashboard et E2E avec OpenRouter mocke passent ;
- validation manuelle avec OpenRouter reel via Model Router est documentee et executable ;
- documentation finale de release/demo locale existe ;
- aucune nouvelle grande feature hors V1 n'est introduite.

## Risques Et Arbitrages

Risque : transformer Phase 10 en V2.

Arbitrage : Phase 10 ferme la V1 avec finalization, Final Report, exports et hardening. Toute feature non necessaire a l'acceptance V1 reste hors perimetre.

Risque : creer une pipeline fixe de cloture.

Arbitrage : `run_finalization` est une workflow action declenchee par readiness et goals. Les artifacts restent produits par goals/workflow actions, pas par ordre code en dur.

Risque : Validation Manager devient juge de fond.

Arbitrage : il evalue readiness et recommande. Project Director arbitre et valide la cloture.

Risque : Final Report invente des claims.

Arbitrage : source refs obligatoires, hypotheses marquees, limitations explicites, review finale.

Risque : acceptance bloque sur Docker Sandboxes.

Arbitrage : decision utilisateur prioritaire : LocalSandboxProvider est provider actif V1. Docker reste une compatibilite d'interface future.

Risque : exports trop volumineux ou sensibles.

Arbitrage : run JSON borne, payload previews, redaction, schemas, checksums et warnings.

Risque : finalization duplique artifacts et events.

Arbitrage : dedupe keys, source hashes, contract versions, idempotence et tests de retry.

Risque : dashboard trop complexe.

Arbitrage : readiness et finalization sont integres dans les pages PRD existantes, sans landing page ni experience marketing.

Risque : actions Git dangereuses pendant acceptance.

Arbitrage : branche dediee uniquement, main/master refuses, force push refuse, merge refuse, deploy refuse.

## Cloture V1

A la fin de Phase 10, Charlotte V1 doit pouvoir demontrer localement :

- lancement run depuis API ou dashboard ;
- orchestration goal-driven ;
- agents et Work Sessions ;
- reports, rollups, discussions et arbitrations ;
- Context Packs ;
- OpenRouter via Model Router ;
- events PostgreSQL ;
- artifacts V1 versionnes ;
- Second Brain local ;
- LocalSandboxProvider ;
- repo/GitHub borne ;
- metrics et comparison simple ;
- exports finaux ;
- Final Report ;
- run finalization explicable ;
- dashboard lab complet ;
- acceptance V1 documentee.

La phase ne doit pas promettre production deployment, merge PR, force push, Obsidian, Docker Sandboxes actif ou features V2. Elle doit fournir une V1 complete, observable, configurable et finalisable.
