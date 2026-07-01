# Phase 06 - Marketing Supervisor et artifacts V1 etendus

## Intention

Phase 06 fait passer Charlotte des premiers artifacts Product/Tech et de la boucle qualite vers les livrables V1 complets ou quasi-complets.

Phase 04 a introduit l'Artifact Manager et les premiers livrables versionnes. Phase 05 a ajoute review, discussions, arbitration et revision. Phase 06 ne doit pas recreer un pipeline de generation documentaire. Elle doit s'appuyer sur les goals, triggers, workflow actions, reports, decisions arbitrees et artifact revisions pour produire les artifacts V1 etendus.

A la fin de la phase, Charlotte doit supporter la generation, la revision, l'observation et la readiness des livrables suivants :

- `02_prd.md` ;
- `03_tech_spec.md` ;
- `04_marketing_plan.md` ;
- `05_backlog.md` ;
- `06_risk_review.md` ;
- Decision Log enrichi ;
- preparation bornee du Final Report.

Le Final Report complet n'est pas finalise en Phase 06 si sa qualite depend encore de Second Brain complet, context compression complet, sandbox/prototype, repo/GitHub tools, exports finaux ou comparaison avancee. Phase 06 peut produire un `final_report_readiness` ou un brouillon preparatoire, mais la validation finale du run reste pour une phase de hardening/finalisation.

La phase introduit aussi un Marketing Supervisor reel, borne, observable et integre au meme modele que Product, CTO et Review. Marketing devient un domaine de travail agentique, pas une page marketing du dashboard et pas une pipeline forcee Product -> Tech -> Marketing -> Review.

## Perimetre

Phase 06 couvre :

- activation reelle de `marketing_supervisor` ;
- activation bornee de premiers sous-agents Marketing si necessaire :
  - `market_research_agent` en mode source-bound ou assumptions explicites ;
  - `positioning_agent` ;
  - `content_agent` limite aux messages courts et landing copy textuelle ;
- activation ou enrichissement des agents/livrables suivants :
  - `prd_agent` ;
  - `tech_spec_agent` ou equivalent cote CTO ;
  - `backlog_roadmap_agent` ou equivalent Product/Project Director ;
  - Risk Review outputs via Review Supervisor et Risk Critic borne ;
  - Marketing Plan outputs via Marketing Supervisor ;
- Work Sessions specialisees nouvelles :
  - `product_prd_planning` ;
  - `cto_tech_spec_planning` ;
  - `marketing_positioning_plan` ;
  - `backlog_roadmap_planning` ;
  - `risk_review_planning` ;
- contrats Pydantic et JSON Schema pour les artifacts V1 etendus ;
- generation et revision versionnee des artifacts V1 via Artifact Manager ;
- idempotence stricte sur generation, upgrade et revision d'artifacts ;
- liens causaux complets entre goals, triggers, workflow actions, context packs, work sessions, agent sessions, model calls, decisions, reviews, discussions et artifact versions ;
- readiness qualitative des artifacts V1 ;
- Decision Log enrichi a partir des decisions proposees, validees, rejetees et supersedees ;
- preparation bornee du Final Report sans cloture finale automatique ;
- extension additive de Prisma si necessaire ;
- extension stricte du mirror SQLAlchemy ;
- check anti-drift Phase 06 ;
- API de consultation marketing, artifact readiness et livrables V1 ;
- dashboard lab visible pour Marketing, V1 Artifacts, readiness, sources et gaps ;
- tests unitaires, integration, API, dashboard et E2E avec OpenRouter mocke ;
- validation manuelle avec OpenRouter reel via Model Router.

## Hors perimetre

Phase 06 ne couvre pas :

- Second Brain complet ;
- Context Compressor complet si non livre avant Phase 06 ;
- sandbox/prototype avance ;
- migration vers un provider Docker Sandboxes futur ;
- repo exploration complete ;
- GitHub API ;
- commit, push, PR automation ;
- web research libre non controlee ;
- exports finaux complets JSON/Markdown/CSV ;
- Final Report V1 complet et valide ;
- run finalization complete ;
- comparaison avancee entre runs ;
- scoring qualite final automatique ;
- validation finale automatique du run ;
- landing page executable ou prototype marketing ;
- pipeline fixe de documents.

La phase peut declarer des hooks et contrats utiles aux phases suivantes, mais ne doit pas implementer ces sujets au-dela de stubs controles, observables et explicitement marques.

## Pre-requis et dependances Phase 05

Phase 06 depend de :

- `bootstrap_observable_run` conserve comme smoke technique ;
- `goal_control_plane_run` comme graph principal ;
- LangGraph comme moteur central d'orchestration ;
- Goal Engine ;
- triggers et workflow actions idempotents ;
- Work Sessions Product et CTO ;
- Product Supervisor actif ;
- CTO Supervisor actif ;
- Review Supervisor enrichi ;
- Project Director arbitration ;
- Discussion Manager simple ;
- Artifact Manager Phase 04 ;
- artifact revision loop Phase 05 ;
- artifacts Phase 04 versionnes :
  - `01_project_brief` ;
  - `02_product_scope_mvp` ;
  - `03_technical_architecture_brief` ;
  - `04_test_strategy_draft` ;
  - `05_decision_log` historique ;
- Review Reports enrichis ;
- Discussion Summaries ;
- Arbitration Results ;
- Decision Packets ;
- role snapshots Product, CTO, Review et Project Director ;
- Agent Registry ;
- Model Router ;
- OpenRouter comme provider reel ;
- Event Store append-only ;
- Prisma canonique ;
- SQLAlchemy mirror ;
- dashboard Artifacts, Reviews, Discussions, Decisions et Timeline.

Contraintes heritees :

- Prisma reste la source canonique du schema et des migrations ;
- SQLAlchemy reste un mirror applicatif strictement aligne ;
- PostgreSQL reste la verite operationnelle runtime ;
- les agents passent par Model Router ;
- OpenRouter est utilise avec de vrais appels en validation manuelle ;
- le Control Plane ne decide pas du fond produit, tech ou marketing ;
- les artifacts, reviews, revisions et discussions sont declenches par goals, triggers et workflow actions ;
- le Second Brain reste un dossier/fichier gere par Charlotte, pas un vault Obsidian ;
- le dashboard reste un cockpit lab, pas une landing page.

## Livrables

Schema et persistence :

- `apps/dashboard/prisma/schema.prisma` etendu si necessaire ;
- migration Prisma Phase 06 additive ;
- `apps/orchestrator/charlotte/persistence/models.py` etendu ;
- repositories ou query services V1 artifacts/readiness/marketing si necessaire ;
- `scripts/check_phase06_schema_alignment.py` ;
- tests de schema alignment Phase 06.

Agents et Work Sessions :

- `apps/orchestrator/charlotte/agents/supervisors/marketing.py` ;
- `apps/orchestrator/charlotte/agents/subagents/marketing_market_research.py` si retenu ;
- `apps/orchestrator/charlotte/agents/subagents/marketing_positioning.py` si retenu ;
- `apps/orchestrator/charlotte/agents/subagents/marketing_content.py` si retenu ;
- `apps/orchestrator/charlotte/agents/subagents/product_prd.py` ou equivalent ;
- `apps/orchestrator/charlotte/agents/subagents/product_backlog.py` ou equivalent ;
- `apps/orchestrator/charlotte/agents/subagents/cto_tech_spec.py` ou equivalent ;
- `apps/orchestrator/charlotte/work_sessions/v1_artifact_sessions.py` ;
- extension de l'Agent Registry.

Artifacts et contrats :

- `apps/orchestrator/charlotte/artifacts/v1_contracts.py` ;
- `apps/orchestrator/charlotte/artifacts/v1_generators.py` ;
- `apps/orchestrator/charlotte/artifacts/readiness.py` ;
- `apps/orchestrator/charlotte/artifacts/gap_analysis.py` ;
- extension de `apps/orchestrator/charlotte/artifacts/manager.py` ;
- extension de `apps/orchestrator/charlotte/artifacts/idempotency.py`.

Schemas JSON :

- `packages/shared-schemas/json-schema/prd_artifact.schema.json` ;
- `packages/shared-schemas/json-schema/tech_spec_artifact.schema.json` ;
- `packages/shared-schemas/json-schema/marketing_plan_artifact.schema.json` ;
- `packages/shared-schemas/json-schema/backlog_artifact.schema.json` ;
- `packages/shared-schemas/json-schema/risk_review_artifact.schema.json` ;
- `packages/shared-schemas/json-schema/decision_log_artifact.schema.json` mis a jour ;
- `packages/shared-schemas/json-schema/final_report_readiness.schema.json` ;
- `packages/shared-schemas/json-schema/artifact_readiness.schema.json` ;
- `packages/shared-schemas/json-schema/marketing_rollup_report.schema.json` si le contrat existant doit etre specialise.

Prompts :

- `packages/prompts/agents/marketing_supervisor.md` ;
- `packages/prompts/agents/subagents/marketing_market_research.md` si retenu ;
- `packages/prompts/agents/subagents/marketing_positioning.md` si retenu ;
- `packages/prompts/agents/subagents/marketing_content.md` si retenu ;
- `packages/prompts/artifacts/prd.md` ;
- `packages/prompts/artifacts/tech_spec.md` ;
- `packages/prompts/artifacts/marketing_plan.md` ;
- `packages/prompts/artifacts/backlog.md` ;
- `packages/prompts/artifacts/risk_review.md` ;
- `packages/prompts/artifacts/decision_log_enriched.md` ;
- `packages/prompts/artifacts/final_report_readiness.md` ;
- `packages/prompts/review/v1_artifact_readiness_review.md`.

Config :

- `packages/config/agents.yaml` enrichi pour Marketing et agents V1 artifacts ;
- `packages/config/models.yaml` enrichi par role ;
- `packages/config/triggers.yaml` enrichi ;
- `packages/config/goals.yaml` enrichi si de nouveaux validation criteria sont necessaires ;
- `packages/config/observability.yaml` enrichi ;
- `packages/config/dashboard.yaml` enrichi ;
- `packages/config/autonomy.yaml` confirme sans actions dangereuses.

API :

- `GET /runs/{run_id}/marketing` ;
- `GET /runs/{run_id}/v1-artifacts` ;
- `GET /runs/{run_id}/v1-artifacts/readiness` ;
- `GET /runs/{run_id}/v1-artifacts/gaps` ;
- `GET /runs/{run_id}/decision-log` ;
- `GET /runs/{run_id}/final-report-readiness` ;
- endpoints internes proteges pour demander une generation ou revision V1 si necessaire.

Dashboard :

- enrichissement de `/runs/[runId]/agents` pour Marketing ;
- enrichissement de `/runs/[runId]/sessions` pour Work Sessions Marketing et V1 artifacts ;
- enrichissement de `/runs/[runId]/artifacts` avec categorie V1, readiness, gaps et sources ;
- enrichissement de `/runs/[runId]/reviews` avec readiness reviews ;
- enrichissement de `/runs/[runId]/timeline` avec causalite V1 artifacts ;
- composants `apps/dashboard/components/marketing/` si une vue dediee est utile ;
- composants `apps/dashboard/components/artifacts/v1-readiness/`.

Documentation :

- `docs/implementation/phase-06-e2e.md` ;
- mise a jour de `docs/implementation/local_dev.md` si les commandes changent.

## Plan d'implementation

1. Auditer l'etat Phase 05 :
   - verifier que `bootstrap_observable_run` passe encore ;
   - verifier que `goal_control_plane_run` produit Product/CTO reports ;
   - verifier que les artifacts Phase 04 existent et sont versionnes ;
   - verifier que Review Reports, discussions, arbitrations et revisions sont persistants ;
   - verifier que les decisions ont une causalite exploitable ;
   - verifier que `schema:check` Phase 05 passe.

2. Definir les artifact keys Phase 06 :
   - utiliser le mapping suivant comme reference :

     | rendered_filename | artifact_key | canonical_v1_key | note |
     | --- | --- | --- | --- |
     | `02_prd.md` | `02_prd` | `prd` | nouvel artifact V1 |
     | `03_tech_spec.md` | `03_tech_spec` | `tech_spec` | nouvel artifact V1 |
     | `04_marketing_plan.md` | `04_marketing_plan` | `marketing_plan` | nouvel artifact V1 |
     | `05_backlog.md` | `05_backlog` | `backlog` | distinct de `05_decision_log` |
     | `06_risk_review.md` | `06_risk_review` | `risk_review` | nouvel artifact V1 |
     | n/a ou vue | `05_decision_log` ou `decision_log` | `decision_log` | legacy conserve, vue enrichie |
     | n/a | `final_report_readiness` | `final_report_readiness` | pas `07_final_report.md` |

3. Gerer le conflit historique du Decision Log :
   - conserver l'artifact Phase 04 `05_decision_log` sans rename destructif ;
   - ajouter `canonical_v1_key=decision_log` dans metadata si necessaire ;
   - produire `05_backlog` comme nouvel artifact distinct ;
   - exposer dans l'API une vue Decision Log qui peut lire l'ancien key et la nouvelle representation enrichie ;
   - repousser toute normalisation d'export final a une phase ulterieure.

4. Etendre Prisma de facon additive si necessaire :
   - ajouter des champs metadata/readiness sur `artifacts` ou `artifact_versions` seulement si les JSONB existants ne suffisent pas ;
   - ajouter `readiness_status`, `readiness_payload`, `gap_payload` ou equivalents si utile ;
   - ajouter `artifact_family` ou `canonical_key` si la distinction Phase 04/V1 devient difficile ;
   - ajouter champs source ou dedupe manquants sur `agent_sessions`, `work_sessions` ou `workflow_actions` ;
   - ne renommer ni supprimer aucun champ Phase 01 a Phase 05.

5. Generer la migration Prisma Phase 06 :
   - migration additive uniquement ;
   - aucune perte de donnees ;
   - index sur `run_id`, `artifact_key`, `artifact_type`, `status`, `canonical_key` si present ;
   - index sur readiness/generation si expose via requetes frequentes ;
   - JSONB pour payloads de readiness, gaps, source refs et coverage ;
   - contraintes d'unicite seulement quand elles sont simples et compatibles avec l'existant.

6. Etendre SQLAlchemy :
   - mirror strict du schema Prisma ;
   - relations utiles vers run, goal, workflow action, work session, agent session, artifact, artifact version, review et decision ;
   - aucune divergence volontaire non documentee ;
   - repositories alignes avec les noms Prisma.

7. Mettre a jour le check anti-drift :
   - creer `scripts/check_phase06_schema_alignment.py` ;
   - couvrir toutes les tables Phase 01 a Phase 06 ;
   - verifier colonnes minimales ;
   - verifier enums critiques si faisable ;
   - verifier les nouveaux champs readiness/canonical si ajoutes ;
   - echouer si Prisma et SQLAlchemy divergent.

8. Activer `marketing_supervisor` dans l'Agent Registry :
   - role `marketing_supervisor` ;
   - team `marketing` ;
   - output contract `Supervisor Rollup Report` ou `Marketing Rollup Report` compatible ;
   - prompt versionne ;
   - modele route par Model Router ;
   - capabilities limitees au contexte, artifacts et decisions ;
   - aucun acces sandbox, repo, GitHub ou secrets.

9. Declarer les sous-agents Marketing bornes :
   - `market_research_agent` optionnel, sans web libre, avec hypotheses explicites si aucune source externe controlee n'est disponible ;
   - `positioning_agent` pour cible, promesse, messages, differentiation ;
   - `content_agent` pour landing copy textuelle, launch messages et contenu court ;
   - chaque sous-agent Marketing recoit un Context Pack avec `source_refs` et `source_gaps` ;
   - `positioning_agent` et `content_agent` ne peuvent utiliser que les sources fournies, decisions validees/proposees marquees et hypotheses explicites ;
   - tout fait marche non source devient `assumption` ou `open_question` ;
   - `content_agent` produit uniquement du texte, jamais une landing page executable ;
   - chaque sous-agent ne peut etre lance que par `marketing_supervisor` ;
   - chaque sous-agent produit un `Subagent Report` valide ;
   - aucun sous-agent Marketing ne cree seul un artifact final.

10. Activer ou enrichir les agents V1 artifacts :
   - `prd_agent` sous Product ou Product Supervisor ;
   - `tech_spec_agent` sous CTO ou CTO Supervisor ;
   - `backlog_roadmap_agent` sous Product ou Project Director ;
   - Risk Review produit par Review Supervisor avec Risk Critic borne ;
   - chaque agent a un output contract explicite ;
   - chaque agent est lance via Work Session, goal ou workflow action ;
   - ces agents sont des wrappers bornes ou sous-agents de production de sources structurees ;
   - ils ne remplacent pas Product Supervisor, CTO Supervisor, Review Supervisor ou Project Director ;
   - ils ne creent pas directement d'artifact final : Artifact Manager reste le seul chemin de generation/versioning ;
   - ils produisent au plus un report valide par workflow action, sauf retry explicite ;
   - aucune nouvelle equipe/supervisor n'est creee pour PRD, Backlog, Tech Spec ou Risk.

11. Etendre `packages/config/models.yaml` :
   - modele `marketing_supervisor` ;
   - modele `marketing_subagent_default` si necessaire ;
   - modele `prd_agent` ;
   - modele `tech_spec_agent` ;
   - modele `backlog_agent` ;
   - modele `risk_review` ou `critic` ;
   - fallback configure seulement si autorise ;
   - budgets et timeouts par role.

12. Creer les prompts Phase 06 :
   - prompts courts, source-bound et orientes JSON strict ;
   - inclure `schema_name`, `schema_version`, `contract_version` ;
   - interdire l'invention de faits non marques comme hypotheses ;
   - demander des source refs explicites ;
   - demander open questions et gaps ;
   - rappeler que le run est goal-driven et non pipeline-driven.

13. Definir les nouveaux Work Sessions types :
   - `marketing_positioning_plan` ;
   - `product_prd_planning` ;
   - `cto_tech_spec_planning` ;
   - `backlog_roadmap_planning` ;
   - `risk_review_planning`.

14. Brancher les Work Sessions au dispatcher :
   - executer via action `work_session` avec `session_type` ;
   - refuser les session types non supportes ;
   - dedupliquer par `workflow_action_id + session_type + source_hash` ;
   - ne pas relancer une Work Session completee avec output valide sans retry explicite ;
   - ecrire events de debut, succes, skip ou echec.

15. Etendre le Run Coordinator :
   - detecter les goals de livrables V1 ;
   - creer des workflow actions de Work Session ou artifact generation selon les sources disponibles ;
   - demander Marketing quand un objectif de positionnement ou acquisition existe ;
   - demander PRD/Tech Spec/Backlog/Risk Review seulement quand les sources minimales existent ou qu'un gap est explicite ;
   - ne pas choisir le positionnement, la stack ou le scope lui-meme ;
   - inscrire la raison operationnelle dans `workflow_actions.reason`.

16. Etendre le Goal Engine :
   - ajouter validation criteria pour livrables V1 ;
   - lier goals a artifact keys attendues ;
   - passer un goal en `needs_input` si une source critique manque ;
   - passer un goal en `needs_review` quand un artifact V1 est produit ;
   - passer un goal en `needs_arbitration` si la readiness review detecte un conflit de fond ;
   - ne pas valider automatiquement le run final.

17. Ajouter ou activer les triggers Phase 06 :
   - `v1_artifact_sources_ready` ;
   - `v1_artifact_gap_detected` ;
   - `marketing_rollup_ready` ;
   - `artifact_readiness_needs_review` ;
   - `decision_log_needs_refresh` ;
   - `final_report_readiness_requested` ;
   - reutiliser `artifact_created`, `decision_validated`, `goal_ready_for_review`, `artifact_needs_revision` et `decision_needs_arbitration` ;
   - dedupe key stable par source, artifact key et contract version ;
   - les triggers Phase 06 sont des extensions configurees de `packages/config/triggers.yaml`, pas une seconde taxonomie concurrente ;
   - quand un trigger PRD existant suffit, utiliser le trigger PRD avec `payload.kind`, `artifact_key`, `contract_version` et `dedupe_key` ;
   - les nouveaux triggers ne peuvent creer que des `workflow_actions` supportees et idempotentes ;
   - ils ne declenchent jamais `run_finalization` ni validation finale ;
   - chaque nouveau trigger documente son mapping PRD ou la raison de son extension.

18. Definir les sources minimales par artifact :
   - PRD : project brief, product rollups, decisions produit, scope artifact, review findings ;
   - Tech Spec : tech rollups, architecture decisions, test strategy, risks techniques, PRD courant si disponible ;
   - Marketing Plan : marketing rollup, product scope, positioning decisions, target users, risks marketing ;
   - Backlog : PRD, MVP scope, decisions validees, constraints techniques, risks prioritaires ;
   - Risk Review : PRD, Tech Spec, Marketing Plan, Backlog, Review Reports, discussions, arbitrations ;
   - Decision Log : toutes les decisions liees au run, avec statut, rationale, supersession et impacts ;
   - Final Report readiness : artifacts V1 courants, gaps, quality signals, final blockers et stop reason candidates.

19. Implementer `V1ArtifactSourceResolver` :
   - lire uniquement les sources utiles ;
   - prioriser decisions validees ;
   - inclure decisions proposees avec statut explicite ;
   - inclure rollups Product, CTO, Marketing et Review ;
   - inclure Review Reports, Discussion Summaries et Arbitration Results ;
   - inclure role snapshots courants ;
   - inclure artifact versions courantes ;
   - tracer toutes les sources dans `context_packs.input_sources` et `artifact_versions.source_refs`.

20. Implementer les contrats Pydantic :
   - `PrdArtifact` ;
   - `TechSpecArtifact` ;
   - `MarketingPlanArtifact` ;
   - `BacklogArtifact` ;
   - `RiskReviewArtifact` ;
   - `DecisionLogArtifact` enrichi ;
   - `FinalReportReadiness` ;
   - `ArtifactReadiness`.

    Tous les contrats Phase 06 incluent obligatoirement :
    - `schema_name`, `schema_version`, `contract_version` ;
    - `artifact_key`, `artifact_family`, `rendered_filename` ;
    - `source_refs`, `source_hash`, `decisions_referenced` ;
    - `assumptions`, `open_questions`, `known_gaps` ;
    - `readiness_status`, `readiness_blockers` ;
    - `generated_from_workflow_action_id` ;
    - `generated_from_context_pack_id`.

    Une sortie sans sources critiques valides devient gap/readiness explicite, pas artifact pretendu complet.

21. Definir le contrat `PrdArtifact` :
   - problem statement ;
   - target users ;
   - personas ;
   - user problems ;
   - value proposition ;
   - product goals ;
   - non-goals ;
   - MVP scope ;
   - user stories ;
   - acceptance criteria ;
   - success metrics ;
   - constraints ;
   - dependencies ;
   - risks ;
   - open questions ;
   - decisions referenced ;
   - source refs.

22. Definir le contrat `TechSpecArtifact` :
   - architecture summary ;
   - proposed stack ;
   - components ;
   - data model assumptions ;
   - API assumptions ;
   - orchestration assumptions ;
   - integrations ;
   - security and privacy constraints ;
   - operational constraints ;
   - testing strategy ;
   - known technical gaps ;
   - risks ;
   - decisions referenced ;
   - source refs.

23. Definir le contrat `MarketingPlanArtifact` :
   - target segment ;
   - positioning ;
   - promise ;
   - messaging pillars ;
   - light competitive assumptions ;
   - acquisition channels ;
   - launch messages ;
   - landing page copy text ;
   - content ideas ;
   - marketing risks ;
   - open questions ;
   - decisions referenced ;
   - source refs.

24. Definir le contrat `BacklogArtifact` :
   - epics ;
   - user stories ;
   - priority ;
   - acceptance criteria ;
   - dependencies ;
   - risks ;
   - suggested milestones ;
   - out of scope ;
   - linked PRD sections ;
   - linked tech constraints ;
   - decisions referenced ;
   - source refs.

25. Definir le contrat `RiskReviewArtifact` :
   - product risks ;
   - technical risks ;
   - marketing risks ;
   - execution risks ;
   - cost and timing risks ;
   - quality risks ;
   - unresolved contradictions ;
   - severity ;
   - mitigation options ;
   - owner or recommended owner ;
   - escalation needs ;
   - source refs.

26. Definir le contrat `DecisionLogArtifact` enrichi :
   - decisions grouped by type ;
   - status ;
   - owner ;
   - rationale ;
   - alternatives considered ;
   - risks ;
   - impacted goals ;
   - impacted artifacts ;
   - source work session or agent session ;
   - source discussion ;
   - source arbitration ;
   - supersession chain ;
   - unresolved decision questions.

27. Definir `FinalReportReadiness` :
   - artifacts present ;
   - artifacts missing ;
   - readiness per artifact ;
   - required goals status ;
   - unresolved blockers ;
   - unresolved arbitration needs ;
   - unresolved source gaps ;
   - quality signals ;
   - final report sections that can already be drafted ;
   - final report sections blocked ;
   - recommended next actions ;
   - explicit statement that this is not final run validation.

28. Generer les JSON Schema :
   - depuis Pydantic ;
   - stocker dans `packages/shared-schemas/json-schema/` ;
   - versionner `schema_version` et `contract_version` ;
   - tester la synchronisation avec les modeles Pydantic.

29. Etendre Artifact Manager :
   - supporter les artifact keys Phase 06 ;
   - produire ou reviser des versions markdown ;
   - stocker le payload structure dans `structured_payload` ;
   - stocker readiness et gaps dans metadata ou champs dedies ;
   - conserver les sources et la causalite ;
   - refuser une generation sans source critique, sauf artifact de gap/readiness explicite ;
   - ne pas produire de Final Report complet.

30. Implementer le rendu markdown :
   - markdown lisible sans dashboard ;
   - sections stables par artifact ;
   - section `Sources` obligatoire ;
   - section `Decisions referenced` obligatoire quand applicable ;
   - section `Open Questions` obligatoire ;
   - section `Known Gaps` si des sources manquent ;
   - aucune contradiction masquee.

31. Implementer l'idempotence artifact V1 :
   - `dedupe_key` stable par `run_id`, `artifact_key`, `goal_id`, `workflow_action_id`, `source_hash`, `contract_version` et revision request si presente ;
   - relance identique = skip observable ;
   - source modifiee = nouvelle version ;
   - decision arbitree modifiee = nouvelle version si impactee ;
   - readiness review identique = skip observable ;
   - retry explicite autorise apres echec.

32. Etendre la boucle de review :
   - Review Supervisor relit les artifacts V1 courants ;
   - Risk Review consomme reviews et discussions existantes ;
   - readiness review produit quality signals qualitatifs ;
   - conflits de fond passent par discussion ou Project Director arbitration ;
   - revisions passent par Artifact Manager ;
   - pas de validation finale automatique.

33. Etendre le Context Broker :
   - ajouter ou reutiliser `artifact_generation` Context Pack ;
   - ajouter `v1_artifact_readiness` si necessaire ;
   - ajouter `marketing` ou utiliser `task` avec metadata domaine ;
   - inclure sources minimales seulement ;
   - prioriser decisions validees ;
   - inclure role snapshots courants ;
   - inclure artifacts courants et versions ciblees ;
   - tracer toutes les sources ;
   - ne jamais injecter tout l'event log.

34. Etendre les role snapshots :
   - `marketing_snapshot` ;
   - `product_snapshot` enrichi avec PRD/backlog state ;
   - `cto_snapshot` enrichi avec Tech Spec state ;
   - `review_snapshot` enrichi avec Risk Review/readiness state ;
   - `project_director_snapshot` enrichi avec V1 artifact status ;
   - snapshots remplaces par supersession, pas accumules comme journal.

35. Etendre LangGraph :
   - conserver `bootstrap_observable_run` ;
   - conserver `goal_control_plane_run` ;
   - ajouter nodes ou sous-graphes pour Marketing Work Sessions et V1 artifact generation ;
   - garder LangGraph comme moteur central d'orchestration ;
   - borner les iterations de production/review/revision ;
   - arreter avec stop reason explicite si les artifacts V1 ne peuvent pas etre completes.

36. Ajouter les events Phase 06 :
   - `marketing_work_session_started` ;
   - `marketing_work_session_completed` ;
   - `marketing_rollup_created` ;
   - `v1_artifact_generation_requested` ;
   - `v1_artifact_generation_started` ;
   - `v1_artifact_version_created` ;
   - `v1_artifact_generation_skipped` ;
   - `v1_artifact_generation_failed` ;
   - `v1_artifact_readiness_recorded` ;
   - `v1_artifact_gap_detected` ;
   - `decision_log_refreshed` ;
   - `final_report_readiness_created`.

37. Renforcer la causalite Event Store :
   - chaque event Phase 06 porte les IDs disponibles ;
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
   - `review_agent_session_id` ;
   - `discussion_id` ;
   - `arbitration_agent_session_id` ;
   - `decision_ids` ;
   - `source_refs` ;
   - `source_hash`.

38. Etendre les metrics :
   - artifacts V1 crees ;
   - artifacts V1 revises ;
   - readiness par artifact ;
   - gaps par artifact ;
   - cout par artifact V1 ;
   - tokens par artifact V1 ;
   - cout Marketing ;
   - tokens Marketing ;
   - decisions referencees ;
   - generations dedupliquees ;
   - revisions dedupliquees ;
   - nombre de blockers final report.

39. Etendre FastAPI :
   - endpoints de consultation Marketing ;
   - endpoints de consultation V1 artifacts ;
   - endpoint readiness ;
   - endpoint gaps ;
   - endpoint Decision Log enrichi ;
   - endpoint Final Report readiness ;
   - agregats dans run overview ;
   - mutations internes ou protegees par flag si necessaires ;
   - aucun endpoint public ne modifie directement une artifact version.

40. Etendre le dashboard :
   - afficher Marketing Supervisor, sessions, couts, tokens et outputs ;
   - afficher artifacts V1 par categorie ;
   - afficher readiness par artifact ;
   - afficher gaps, sources et decisions referencees ;
   - afficher Decision Log enrichi ;
   - afficher Final Report readiness comme preparation, pas comme rapport final ;
   - lier tout a timeline, goals, reviews, discussions et decisions ;
   - rester cockpit lab, sans landing page.

41. Ajouter tests unitaires :
   - Agent Registry charge Marketing ;
   - Marketing sous-agents refuses hors supervisor ;
   - Model Router route Marketing et agents V1 ;
   - contracts Pydantic valides/invalides ;
   - JSON Schema synchronise ;
   - source resolver par artifact ;
   - readiness calculator ;
   - gap analysis ;
   - markdown renderer ;
   - idempotency key stable ;
   - Decision Log supersession chain.

42. Ajouter tests integration :
   - migration Phase 06 apres Phase 05 ;
   - SQLAlchemy aligne avec Prisma ;
   - `schema:check` Phase 06 ;
   - Marketing Work Session produit un rollup valide ;
   - PRD artifact consomme sources Product ;
   - Tech Spec artifact consomme sources CTO ;
   - Marketing Plan consomme sources Marketing/Product ;
   - Backlog consomme PRD, scope et decisions ;
   - Risk Review consomme reviews, discussions, decisions et artifacts ;
   - Decision Log enrichi lit decisions et arbitrations ;
   - Final Report readiness ne cloture pas le run ;
   - events portent causalite complete ;
   - relance identique skippe les generations.

43. Ajouter tests API :
   - `GET /runs/{run_id}/marketing` ;
   - `GET /runs/{run_id}/v1-artifacts` ;
   - `GET /runs/{run_id}/v1-artifacts/readiness` ;
   - `GET /runs/{run_id}/v1-artifacts/gaps` ;
   - `GET /runs/{run_id}/decision-log` ;
   - `GET /runs/{run_id}/final-report-readiness` ;
   - run sans Marketing retourne listes vides propres ;
   - artifact manquant retourne gap explicite.

44. Ajouter tests dashboard :
   - Agents affiche Marketing ;
   - Sessions affiche Work Sessions Marketing et V1 ;
   - Artifacts affiche categories V1 ;
   - readiness visible ;
   - gaps visibles ;
   - Decision Log enrichi visible ;
   - Final Report readiness visible sans apparaitre comme final ;
   - payloads longs ne cassent pas le layout ;
   - erreurs et warnings visibles.

45. Ajouter test E2E avec OpenRouter mocke :
   - creer un run `goal_control_plane` ;
   - produire ou seed Product/CTO reports valides ;
   - produire artifacts Phase 04 ;
   - declencher Marketing Work Session ;
   - produire Marketing rollup ;
   - declencher generation V1 artifacts ;
   - verifier PRD, Tech Spec, Marketing Plan, Backlog, Risk Review et Decision Log enrichi ;
   - verifier Final Report readiness ;
   - verifier review/readiness et eventuels gaps ;
   - relancer la generation et verifier les skips idempotents ;
   - verifier dashboard.

46. Realiser la validation manuelle avec OpenRouter reel via Model Router :
   - demarrer PostgreSQL/Redis ;
   - appliquer migrations ;
   - executer `schema:check` ;
   - lancer orchestrator, worker et dashboard ;
   - creer un run ;
   - laisser Product/CTO/Review produire les sources ;
   - laisser Marketing produire un rollup reel ;
   - laisser Artifact Manager produire les artifacts V1 ;
   - verifier que les model calls OpenRouter reels passent par Model Router ;
   - verifier les artifacts et readiness dans le dashboard ;
   - relancer une generation identique et verifier le skip idempotent.

## Modele de donnees concerne

Phase 06 doit privilegier les tables existantes et les etendre uniquement si necessaire.

Tables principalement utilisees :

- `runs` ;
- `goals` ;
- `goal_status_history` ;
- `workflow_actions` ;
- `triggers` ;
- `events` ;
- `agents` ;
- `agent_sessions` ;
- `work_sessions` ;
- `context_packs` ;
- `model_calls` ;
- `decisions` ;
- `artifacts` ;
- `artifact_versions` ;
- `discussions` ;
- `discussion_rounds` ;
- `role_snapshots` ;
- `metrics_snapshots`.

Extensions recommandees si absentes :

`agents` metadata/config :

- declarer `marketing_supervisor` ;
- declarer les sous-agents Marketing retenus ;
- declarer `prd_agent`, `tech_spec_agent`, `backlog_roadmap_agent` si modelises comme agents ;
- stocker capabilities et parent role dans config JSON si les colonnes existantes suffisent.

`work_sessions` :

- `session_type` doit supporter les types Phase 06 ;
- `domain` doit supporter `marketing`, `product`, `cto`, `review`, `project`;
- `input_context_pack_id` doit etre renseigne ;
- `source_refs` JSONB nullable si absent et necessaire ;
- `dedupe_key` nullable si absent et utile pour idempotence.

`agent_sessions` :

- `workflow_action_id` nullable si absent ;
- `output_contract` ;
- `validation_status` ;
- `validation_errors` ;
- `source_refs` JSONB ;
- `dedupe_key` nullable ;
- `artifact_key` nullable si utile pour query.

`artifacts` :

- `artifact_key` obligatoire ou equivalent ;
- `canonical_key` nullable si necessaire ;
- `artifact_family` nullable, exemple `phase04`, `v1`, `supporting` ;
- `metadata` JSONB pour readiness summary et ownership.

`artifact_versions` :

- `source_refs` JSONB ;
- `structured_payload` JSONB ;
- `validation_payload` JSONB ;
- `validation_status` ;
- `validation_errors` ;
- `dedupe_key` ;
- `source_hash` ;
- `contract_version` ;
- `revision_of_version_id` nullable ;
- `review_refs` JSONB nullable ;
- `readiness_payload` JSONB nullable si non stocke dans metadata ;
- `gap_payload` JSONB nullable si non stocke dans metadata.

`decisions` :

- `impacted_artifacts` JSONB ;
- `impacted_goals` JSONB ;
- `source_discussion_id` nullable ;
- `source_arbitration_agent_session_id` nullable ;
- aucun changement silencieux d'une decision validee.

Contraintes d'idempotence recommandees :

- unicite logique `(run_id, artifact_key)` sur `artifacts` si deja compatible ;
- unicite logique `(artifact_id, version_number)` ;
- unicite logique `(artifact_id, dedupe_key)` quand non null ;
- unicite logique des Work Sessions Phase 06 par `workflow_action_id + session_type + dedupe_key` ;
- unicite logique des reviews/readiness par `workflow_action_id + output_contract + dedupe_key`.

Prisma reste canonique. SQLAlchemy doit suivre Prisma et ne doit pas ajouter un schema divergent pour faciliter l'orchestrator.

## Marketing Supervisor

Le Marketing Supervisor est responsable de la dimension marketing, positionnement et acquisition.

Il peut :

- clarifier la cible marketing ;
- proposer un positionnement ;
- formuler la promesse ;
- proposer des messages ;
- produire une analyse concurrentielle legere ou des hypotheses explicites ;
- proposer des canaux d'acquisition ;
- produire un Marketing Rollup Report ;
- proposer des decisions marketing ;
- alimenter le Marketing Plan.

Il ne peut pas :

- remplacer Product sur le scope ;
- remplacer CTO sur la faisabilite ;
- creer une landing page executable ;
- lancer une recherche web libre non controlee ;
- lancer une sandbox ou un prototype ;
- valider seul une decision de fond ;
- produire seul le Final Report.

Les decisions marketing importantes restent des Decision Packets et peuvent demander Project Director arbitration.

## Artifacts V1 etendus

Artifacts supportes en Phase 06 :

- `02_prd.md` : supporte, versionne, revisable, readiness calculee ;
- `03_tech_spec.md` : supporte, versionne, revisable, readiness calculee ;
- `04_marketing_plan.md` : supporte, versionne, revisable, readiness calculee ;
- `05_backlog.md` : supporte, versionne, revisable, readiness calculee ;
- `06_risk_review.md` : supporte, versionne, revisable, readiness calculee ;
- Decision Log enrichi : supporte comme artifact ou vue artifact, avec decisions, statuts et supersessions ;
- Final Report readiness : supporte comme preparation.

Artifacts non finalises en Phase 06 :

- `07_final_report.md` complet et valide ;
- exports finaux complets ;
- artifacts optionnels de prototype ;
- landing page executable ;
- API stub executable ;
- wireframe complet ;
- PR GitHub ;
- benchmark ;
- agent comparison report avance.

Le statut des artifacts Phase 06 peut etre :

- `draft` ;
- `needs_review` ;
- `reviewed` ;
- `needs_revision` ;
- `ready_for_finalization` ;
- `blocked` ;
- `failed` ;
- `superseded`.

`ready_for_finalization` ne signifie pas run finalise. Il signifie que l'artifact est assez complet pour alimenter une future phase de finalisation.

## LangGraph et orchestration

LangGraph reste le moteur central.

Le graph principal reste `goal_control_plane_run`.

Phase 06 ajoute des nodes ou sous-graphes pour :

- detecter sources V1 disponibles ;
- planifier Marketing Work Session ;
- planifier Work Sessions PRD/Tech Spec/Backlog/Risk ;
- demander generation artifact V1 ;
- demander readiness review ;
- demander revision si necessaire ;
- preparer Final Report readiness.

Contraintes :

- aucune sequence fixe Product -> CTO -> Marketing -> Review ;
- les nodes reagissent a goals, triggers et workflow actions ;
- les boucles sont bornees ;
- toute pause ou arret a un stop reason explicite ;
- les actions non supportees sont refusees proprement ;
- `bootstrap_observable_run` reste executable.

## API et dashboard

L'API reste principalement en lecture.

Les mutations de generation ou revision sont :

- internes ;
- protegees par flag ;
- utilisees par l'orchestrator, les tests ou le dashboard lab si explicitement active.

Le dashboard doit permettre de comprendre :

- quels artifacts V1 existent ;
- quelles versions sont courantes ;
- quelles sources les alimentent ;
- quels gaps restent ;
- quelles decisions sont referencees ;
- quel agent a produit quoi ;
- quels model calls ont ete utilises ;
- pourquoi une revision a ete demandee ;
- pourquoi un artifact est bloque ;
- pourquoi le Final Report n'est pas encore complet.

Le dashboard reste un cockpit lab. Il ne doit pas devenir une landing page, meme pour les outputs Marketing.

## Tests et verifications

Tests automatises minimum :

- migration Prisma Phase 06 sur DB Phase 05 ;
- SQLAlchemy aligne avec Prisma ;
- `schema:check` Phase 06 ;
- Agent Registry charge Marketing ;
- Marketing sous-agents bornes ;
- Model Router route tous les roles Phase 06 ;
- aucun agent ne bypass le Model Router ;
- prompts Phase 06 charges ;
- contracts Pydantic valides et invalides ;
- JSON Schema synchronise ;
- source resolver par artifact ;
- Artifact Manager refuse les sources critiques manquantes ;
- gap analysis produit un gap explicite ;
- readiness calculee ;
- generation PRD idempotente ;
- generation Tech Spec idempotente ;
- generation Marketing Plan idempotente ;
- generation Backlog idempotente ;
- generation Risk Review idempotente ;
- Decision Log enrichi lit supersessions ;
- Final Report readiness ne finalise pas le run ;
- review readiness peut demander revision ;
- Project Director arbitration reste requis pour conflit de fond ;
- events portent causalite complete ;
- dashboard V1 artifacts rend sans crash.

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
  -d '{"title":"Phase 06 V1 Artifacts Smoke","mode":"goal_control_plane","initial_prompt":"Creer un mini-SaaS qui aide les etudiants a transformer leurs cours en fiches de revision, quiz et plans de revision."}'
```

Verifications DB attendues :

- un run `goal_control_plane` existe ;
- Product, CTO, Review et Marketing ont des sessions observables si declenches ;
- un Marketing Rollup Report valide existe ;
- les artifacts `02_prd`, `03_tech_spec`, `04_marketing_plan`, `05_backlog`, `06_risk_review` existent ou ont un gap explicite ;
- Decision Log enrichi existe ou la vue API retourne les decisions enrichies ;
- Final Report readiness existe ;
- chaque artifact version a `source_refs`, `source_hash`, `dedupe_key` et `contract_version` ;
- les model calls OpenRouter sont lies aux agent sessions ;
- les events retracent la chaine causale ;
- relancer une generation identique cree des skips et pas des doublons.

Verifications dashboard attendues :

- Marketing est visible dans Agents/Sessions ;
- V1 artifacts sont visibles dans Artifacts ;
- readiness et gaps sont visibles ;
- Decision Log enrichi est visible ;
- Final Report readiness est visible comme preparation ;
- timeline montre goals, triggers, workflow actions, work sessions, model calls, artifact versions et reviews ;
- erreurs et warnings sont visibles.

## Criteres d'acceptation

Phase 06 est acceptee si :

- Prisma contient les ajouts Phase 06 necessaires ;
- une migration Phase 06 existe si le schema change ;
- SQLAlchemy est aligne ;
- `schema:check` Phase 06 passe ;
- `bootstrap_observable_run` fonctionne encore ;
- `goal_control_plane_run` reste le graph principal ;
- LangGraph orchestre Marketing et artifacts V1 ;
- Marketing Supervisor est actif, borne et observable ;
- les sous-agents Marketing retenus sont limites et controles ;
- PRD Agent ou equivalent produit des sources exploitables ;
- Tech Spec Agent ou equivalent produit des sources exploitables ;
- Backlog/Roadmap Agent ou equivalent produit des sources exploitables ;
- Risk Review outputs sont supportes ;
- les artifacts V1 etendus sont produits via goals/workflow actions/triggers ;
- aucune pipeline fixe de livrables n'est codee en dur ;
- Artifact Manager reste le chemin de generation et versioning ;
- Review/Discussion/Arbitration Phase 05 restent le chemin qualite ;
- OpenRouter reel reste utilise via Model Router en validation manuelle ;
- aucun agent ne bypass le Model Router ;
- les contrats Pydantic et JSON Schema Phase 06 existent ;
- les generations et revisions sont idempotentes ;
- les events permettent de comprendre la causalite ;
- le dashboard affiche Marketing, artifacts V1, readiness, gaps et Decision Log enrichi ;
- Final Report complet n'est pas valide en Phase 06 ;
- aucun Second Brain complet, sandbox/prototype, repo/GitHub automation, export final complet ou comparaison avancee n'est introduit ;
- le test E2E avec OpenRouter mocke passe ;
- la validation manuelle avec OpenRouter reel via Model Router est documentee et executable.

## Risques et arbitrages

Risque : transformer Phase 06 en pipeline documentaire.
Arbitrage : tous les livrables sont demandes par goals, triggers et workflow actions. Les sources disponibles et blockers determinent l'ordre.

Risque : Marketing invente des faits marche sans recherche.
Arbitrage : Market Research est source-bound. Sans source externe controlee, les elements sont marques comme hypotheses ou open questions.

Risque : Final Report arrive trop tot.
Arbitrage : produire seulement `final_report_readiness` ou un brouillon preparatoire, sans validation finale du run.

Risque : conflit entre `05_decision_log` Phase 04 et `05_backlog` V1.
Arbitrage : ne pas renommer destructivement. Ajouter une canonical key ou une vue Decision Log enrichie, puis reserver la normalisation des exports a plus tard.

Risque : artifacts V1 dupliques a chaque relance.
Arbitrage : dedupe key, source hash, content hash, contraintes DB et events de skip.

Risque : drift Prisma / SQLAlchemy.
Arbitrage : Prisma canonique, SQLAlchemy mirror, check Phase 06 obligatoire.

Risque : Review devient validation finale.
Arbitrage : Review produit readiness, gaps et recommandations. Project Director arbitre le fond, et la finalisation reste hors Phase 06.

Risque : dashboard trop large.
Arbitrage : enrichir les vues lab existantes avec Marketing, V1 artifacts et readiness au lieu de creer une experience marketing.

Risque : surconstruire agents PRD/Backlog/Tech Spec.
Arbitrage : les agents Phase 06 produisent des reports et sources structurees pour Artifact Manager. Ils ne remplacent pas les supervisors ni le Project Director.

## Preparation Phase 07

Phase 07 pourra s'appuyer sur Phase 06 pour renforcer les couches manquantes autour de la finalisation V1.

Preparations attendues en fin de Phase 06 :

- Marketing Supervisor actif ;
- artifacts V1 etendus versionnes ;
- Decision Log enrichi ;
- readiness et gaps explicites ;
- causalite complete ;
- idempotence prouvee ;
- dashboard V1 artifacts utilisable ;
- OpenRouter via Model Router prouve pour Marketing et artifacts V1.

Phase 07 pourra couvrir selon arbitrage :

- Second Brain complet dans le dossier/fichier gere par Charlotte ;
- Context Compressor complet ;
- State Digest robuste ;
- knowledge atoms issus des artifacts V1, reviews et arbitrations ;
- meilleure preparation de Final Report ;
- exports partiels ou preparation des exports finaux ;
- run comparison simple si la finalisation n'est pas prioritaire ;
- preparation sandbox/prototype ou repo/GitHub sans encore surcharger la finalisation.
