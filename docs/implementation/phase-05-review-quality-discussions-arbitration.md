# Phase 05 - Review Quality, discussions simples et arbitration

## Intention

Phase 05 fait passer Charlotte d'un systeme capable de produire des artifacts versionnes a une boucle controlee de critique, discussion, arbitrage et revision.

Phase 04 a stabilise l'Artifact Manager, les premiers livrables Product/Tech, le versioning, les sources et la causalite entre goals, actions, reports et artifacts. Phase 05 ne doit pas regenerer ces livrables depuis zero. Elle doit les consommer, les critiquer, ouvrir des discussions simples quand un conflit existe, faire arbitrer les decisions de fond par le Project Director, puis produire de nouvelles versions d'artifacts lorsque l'arbitrage ou la review le justifie.

L'objectif est d'introduire une vraie boucle qualite V1, mais bornee :

- Review Supervisor plus complet ;
- Review Reports structures ;
- quality signals qualitatifs, avec scores limites seulement si utiles ;
- Discussion Manager simple, en rounds bornes ;
- discussions Product / CTO / Review / Project Director ;
- Decision Arbitration par Project Director ;
- artifact revision loop ;
- dashboard discussions / reviews / revisions.

La phase reste goal-driven. Les reviews, discussions et revisions sont declenchees par goals, triggers et workflow actions. Elles ne sont pas executees par une pipeline fixe apres chaque artifact.

Le Review Supervisor peut detecter des incoherences, risques, manques et recommandations. Il ne peut pas changer seul une decision de fond. Les decisions produit, tech, architecture ou scope changent via le Goal Engine et une arbitration par Project Director.

## Perimetre

Phase 05 couvre :

- activation reelle des tables `discussions` et `discussion_rounds` si elles ne sont pas encore implementees ;
- extensions additives de `artifacts`, `artifact_versions`, `decisions`, `workflow_actions`, `triggers`, `agent_sessions`, `work_sessions`, `context_packs`, `metrics_snapshots` si necessaire ;
- migration Prisma Phase 05 canonique ;
- mirror SQLAlchemy strictement aligne ;
- check anti-drift Prisma / SQLAlchemy Phase 05 ;
- Review Supervisor plus complet mais borne ;
- contrats Pydantic et JSON Schema pour Review Report enrichi, Discussion Summary, Arbitration Result et Artifact Revision Request ;
- Discussion Manager simple ;
- rounds bornes :
  - `position` ;
  - `objection` ;
  - `response` ;
  - `summary` ;
- participants limites :
  - Product Supervisor ;
  - CTO Supervisor ;
  - Review Supervisor ;
  - Project Director ;
- Decision Arbitration par Project Director ;
- workflow action `cross_team_discussion` executable ;
- workflow action `review_task` enrichie ;
- workflow action `decision_arbitration` enrichie ;
- workflow action `artifact_revision` ou payload equivalent si l'enum ne doit pas encore etre etendue ;
- triggers qualite et coherence :
  - `contradiction_detected` ;
  - `quality_score_below_threshold` si scores numeriques configures ;
  - `decision_needs_arbitration` ;
  - `artifact_needs_revision` ;
- boucle revision artifact :
  - review d'une version ;
  - signal `needs_revision` si necessaire ;
  - discussion ou arbitration si le changement touche le fond ;
  - creation d'une nouvelle version via Artifact Manager ;
  - preservation des sources et de la causalite ;
- API de consultation discussions, rounds, reviews, arbitration et revisions ;
- dashboard lab pour discussions, reviews, quality signals, decisions et artifact revisions ;
- metriques de review et discussion ;
- tests unitaires, integration, API, dashboard et E2E avec OpenRouter mocke ;
- validation manuelle avec OpenRouter reel via Model Router.

## Hors perimetre

Phase 05 ne couvre pas :

- Marketing Supervisor complet ;
- Marketing Plan complet ;
- Second Brain complet ;
- ecriture finale dans Second Brain au-dela des candidats deja supportes ;
- sandbox avancee ;
- prototypes ;
- repo exploration complete ;
- GitHub API ;
- commit, push, PR automation ;
- exports finaux complets JSON / Markdown / CSV ;
- Final Report V1 complet ;
- comparaison avancee entre runs ;
- scoring qualite avance ou juge automatique final ;
- validation finale automatique du run ;
- backlog complet ;
- PRD final complet ;
- systeme de debat long non borne ;
- discussions libres non rattachees a un goal ou une workflow action.

La phase peut preparer les hooks necessaires aux phases suivantes, mais elle ne doit pas introduire Marketing complet, sandbox/prototypes, GitHub automation, export final complet ou comparaison de runs avancee.

## Pre-requis et dependances Phase 04

Phase 05 depend de :

- `bootstrap_observable_run` conserve comme smoke technique ;
- `goal_control_plane_run` comme graph principal ;
- Goal Engine ;
- triggers et workflow actions idempotents ;
- Work Sessions Product et CTO ;
- Product Supervisor actif ;
- CTO Supervisor actif ;
- Review Supervisor minimal ;
- Project Director enrichi ;
- Agent Registry V1 ;
- Model Router par role ;
- OpenRouter comme provider reel ;
- contrats Phase 03 :
  - `Subagent Report` ;
  - `Supervisor Rollup Report` ;
  - `Decision Packet` ;
  - `Review Report` minimal ;
- Artifact Manager Phase 04 ;
- artifacts Phase 04 :
  - `01_project_brief` ;
  - `02_product_scope_mvp` ;
  - `03_technical_architecture_brief` ;
  - `04_test_strategy_draft` ;
  - `05_decision_log` ;
- artifact versioning ;
- dashboard Artifacts ;
- Event Store append-only ;
- Prisma canonique ;
- SQLAlchemy mirror.

Contraintes heritees :

- Prisma reste la source canonique du schema et des migrations ;
- SQLAlchemy reste un mirror applicatif aligne ;
- PostgreSQL reste la verite operationnelle runtime ;
- les agents passent par Model Router ;
- OpenRouter est utilise avec de vrais appels en validation manuelle ;
- le Control Plane ne decide pas du fond ;
- les discussions et reviews sont declenchees par goals, triggers et workflow actions ;
- le Second Brain reste un dossier/fichier gere par Charlotte, pas un vault Obsidian ;
- le dashboard reste un cockpit lab, pas une landing page.

## Livrables

Schema et persistence :

- `apps/dashboard/prisma/schema.prisma` etendu ;
- migration Prisma Phase 05 ;
- `apps/orchestrator/charlotte/persistence/models.py` etendu ;
- repositories discussions et query services reviews/arbitration si necessaire ;
- `scripts/check_phase05_schema_alignment.py` ;
- tests de schema alignment Phase 05.

Review Quality :

- `apps/orchestrator/charlotte/review/supervisor.py` ;
- `apps/orchestrator/charlotte/review/contracts.py` ;
- `apps/orchestrator/charlotte/review/quality_signals.py` ;
- `apps/orchestrator/charlotte/review/source_resolver.py` ;
- `apps/orchestrator/charlotte/review/revision_planner.py`.

Discussions :

- `apps/orchestrator/charlotte/discussions/manager.py` ;
- `apps/orchestrator/charlotte/discussions/rounds.py` ;
- `apps/orchestrator/charlotte/discussions/protocols.py` ;
- `apps/orchestrator/charlotte/discussions/repositories.py`.

Arbitration :

- `apps/orchestrator/charlotte/arbitration/project_director.py` ;
- `apps/orchestrator/charlotte/arbitration/contracts.py` ;
- `apps/orchestrator/charlotte/arbitration/decision_updates.py`.

Artifact revision loop :

- `apps/orchestrator/charlotte/artifacts/revisions.py` ;
- extension de `apps/orchestrator/charlotte/artifacts/manager.py` ;
- extension de `apps/orchestrator/charlotte/artifacts/idempotency.py`.

Contrats et schemas :

- `packages/shared-schemas/json-schema/review_report.schema.json` mis a jour ;
- `packages/shared-schemas/json-schema/discussion.schema.json` ;
- `packages/shared-schemas/json-schema/discussion_round.schema.json` ;
- `packages/shared-schemas/json-schema/discussion_summary.schema.json` ;
- `packages/shared-schemas/json-schema/arbitration_result.schema.json` ;
- `packages/shared-schemas/json-schema/artifact_revision_request.schema.json` ;
- `packages/shared-schemas/json-schema/quality_signal.schema.json`.

Prompts :

- `packages/prompts/review/artifact_quality_review.md` ;
- `packages/prompts/review/cross_artifact_consistency_review.md` ;
- `packages/prompts/discussions/round_position.md` ;
- `packages/prompts/discussions/round_objection.md` ;
- `packages/prompts/discussions/round_response.md` ;
- `packages/prompts/discussions/discussion_summary.md` ;
- `packages/prompts/arbitration/project_director_arbitration.md` ;
- `packages/prompts/artifacts/artifact_revision.md`.

Config :

- `packages/config/agents.yaml` ajuste pour Review Supervisor ;
- `packages/config/models.yaml` ajuste pour review, critic et arbitration ;
- `packages/config/triggers.yaml` enrichi ;
- `packages/config/goals.yaml` enrichi si transitions necessaires ;
- `packages/config/observability.yaml` enrichi ;
- `packages/config/dashboard.yaml` enrichi ;
- `packages/config/autonomy.yaml` confirme sans actions dangereuses.

API :

- `GET /runs/{run_id}/reviews` ;
- `GET /runs/{run_id}/reviews/{review_id}` ;
- `GET /runs/{run_id}/discussions` ;
- `GET /runs/{run_id}/discussions/{discussion_id}` ;
- `GET /runs/{run_id}/discussions/{discussion_id}/rounds` ;
- `GET /runs/{run_id}/arbitrations` ;
- `GET /runs/{run_id}/artifact-revisions` ;
- `POST /runs/{run_id}/reviews/request` interne/protege si necessaire ;
- `POST /runs/{run_id}/discussions/request` interne/protege si necessaire ;
- `POST /runs/{run_id}/arbitrations/request` interne/protege si necessaire.

Dashboard :

- `apps/dashboard/app/runs/[runId]/discussions/page.tsx` ;
- `apps/dashboard/app/runs/[runId]/reviews/page.tsx` ou section dediee si le routing existant prefere ;
- composants `apps/dashboard/components/discussions/` ;
- composants `apps/dashboard/components/reviews/` ;
- composants `apps/dashboard/components/arbitration/` ;
- liens depuis Artifacts, Timeline, Goals, Decisions et Reports.

Documentation :

- `docs/implementation/phase-05-e2e.md` ;
- mise a jour de `docs/implementation/local_dev.md` si les commandes changent.

## Plan d'implementation

1. Auditer l'etat Phase 04 :
   - verifier que `bootstrap_observable_run` passe encore ;
   - verifier que `goal_control_plane_run` produit Product/CTO reports ;
   - verifier que les 5 artifacts Phase 04 existent et sont versionnes ;
   - verifier que les artifact versions portent sources, hashes et causalite ;
   - verifier que Review Supervisor minimal fonctionne ;
   - verifier que `schema:check` Phase 04 passe.

2. Etendre Prisma de facon additive :
   - ajouter `discussions` si absent ;
   - ajouter `discussion_rounds` si absent ;
   - ajouter les champs necessaires de causalite sur discussions ;
   - ajouter `workflow_action_id`, `review_kind`, `quality_signal`, `review_payload` ou equivalents sur `agent_sessions` si les reviews sont stockees dans `agent_sessions.output_payload` ;
   - ajouter `arbitration_payload` ou champs source sur `decisions` si necessaire ;
   - ajouter les references revision sur `artifact_versions` si absentes ;
   - ne creer aucune table `reviews` ni `arbitrations` en Phase 05 ;
   - ne renommer ni supprimer aucun champ Phase 01/02/03/04.

3. Generer la migration Prisma Phase 05 :
   - migration additive uniquement ;
   - aucune perte de donnees ;
   - index sur `run_id`, `goal_id`, `workflow_action_id`, `status`, `created_at` ;
   - index sur `discussion_id`, `round_number` ;
   - contraintes d'unicite logique pour idempotence si simples a exprimer ;
   - JSONB pour participants, summaries, messages, signals et payloads.

4. Etendre SQLAlchemy :
   - mirror strict des tables et colonnes Prisma ;
   - relations utiles vers run, goal, trigger, workflow action, artifact, artifact version, decision et agent sessions ;
   - aucune divergence volontaire non documentee ;
   - repositories alignes avec les noms Prisma.

5. Mettre a jour le check anti-drift :
   - creer `scripts/check_phase05_schema_alignment.py` ;
   - couvrir toutes les tables Phase 01 a Phase 05 ;
   - verifier colonnes minimales ;
   - verifier enums critiques quand faisable ;
   - echouer si Prisma et SQLAlchemy divergent.

6. Definir le modele de review Phase 05 :
   - review d'une artifact version ;
   - review cross-artifact ;
   - review de decision log ;
   - review de coherence Product/Tech ;
   - review de readiness pour revision ;
   - pas de validation finale automatique du run.

7. Definir les quality signals :
   - `ok` ;
   - `minor_issues` ;
   - `needs_revision` ;
   - `needs_arbitration` ;
   - `blocked`.

8. Definir les dimensions de review :
   - brief alignment ;
   - product clarity ;
   - technical feasibility ;
   - artifact consistency ;
   - decision quality ;
   - risk visibility ;
   - source traceability ;
   - readiness for next phase.

9. Encadrer les scores :
   - par defaut, utiliser des signaux qualitatifs ;
   - autoriser des scores limites `0..3` ou `low|medium|high` seulement si la configuration l'active ;
   - ne pas utiliser de score comme validation finale automatique ;
   - tout seuil doit produire un trigger observable, pas une decision de fond silencieuse.

10. Mettre a jour le contrat `Review Report` :
    - `schema_name` ;
    - `schema_version` ;
    - `contract_version` ;
    - `review_kind` ;
    - `reviewed_sources` ;
    - `contradictions` ;
    - `risks` ;
    - `missing_elements` ;
    - `quality_signals` ;
    - `recommended_iterations` ;
    - `needs_discussion` ;
    - `needs_arbitration` ;
    - `artifact_revision_requests` ;
    - `decision_questions` ;
    - `final_recommendation`.

11. Implementer Review Supervisor Phase 05 :
    - recevoir un `supervisor_review` ou `artifact_review` Context Pack ;
    - consommer artifacts Phase 04, versions courantes, sources, reports et decisions ;
    - produire un Review Report valide ;
    - signaler contradictions et risques ;
    - recommander discussion, arbitration ou revision ;
    - ne jamais modifier directement une decision validee ;
    - ne jamais creer directement une nouvelle artifact version sans workflow action.

12. Utiliser Model Router pour Review :
    - role `review_supervisor` ou `critic` selon config ;
    - OpenRouterClient seulement via Model Router ;
    - model calls lies a `agent_sessions` ;
    - erreurs visibles dans timeline et dashboard.

13. Definir le Discussion Manager simple :
    - creation depuis workflow action `cross_team_discussion` ;
    - participants explicites ;
    - objectif explicite ;
    - max rounds configure ;
    - budget tokens configure ;
    - conditions d'arret explicites ;
    - aucun thread libre hors run/goal/action.

14. Definir les types de rounds :
    - `position` : chaque participant donne sa position ;
    - `objection` : objections ciblees ;
    - `response` : reponses aux objections ;
    - `summary` : synthese et recommendation ;
    - maximum 4 rounds par discussion en Phase 05.

15. Definir les participants autorises :
    - Product Supervisor ;
    - CTO Supervisor ;
    - Review Supervisor ;
    - Project Director ;
    - pas de Marketing Supervisor complet en Phase 05 ;
    - pas de sous-agents dans les discussions Phase 05 sauf reference indirecte a leurs reports.

16. Implementer le contrat `Discussion Summary` :
    - `objective` ;
    - `participants` ;
    - `rounds_completed` ;
    - `positions` ;
    - `agreements` ;
    - `disagreements` ;
    - `open_questions` ;
    - `decisions_recommended` ;
    - `arbitration_required` ;
    - `artifact_revision_recommended` ;
    - `source_refs`.

17. Implementer l'idempotence discussion :
    - `dedupe_key` stable par `run_id`, `goal_id`, `workflow_action_id`, `discussion_objective`, `source_hash` ;
    - relancer le dispatcher ne cree pas deux discussions equivalentes ;
    - relancer une discussion completee ne relance pas les rounds sans retry explicite ;
    - chaque round a une unicite logique `discussion_id + round_number`.

18. Implementer l'idempotence review :
    - `dedupe_key` stable par `run_id`, `workflow_action_id`, `review_kind`, `reviewed_source_ids`, `source_hash`, `contract_version` ;
    - relancer le dispatcher ne cree pas deux `agent_sessions` Review pour la meme `workflow_action_id` ;
    - une review completee est reutilisee sauf retry explicite ;
    - un event `review_skipped` ou `workflow_action_skipped` rend la deduplication observable.

19. Brancher le trigger `contradiction_detected` :
    - source : Review Report ;
    - condition : contradictions non vides avec severity suffisante ;
    - action attendue : discussion ou arbitration selon payload ;
    - dedupe key stable par review et contradiction hash.

20. Brancher le trigger `artifact_needs_revision` :
    - source : Review Report ou Artifact Version ;
    - condition : quality signal `needs_revision` ;
    - action attendue : artifact revision ;
    - si la revision touche une decision de fond, creer d'abord `decision_arbitration`.

21. Brancher le trigger `decision_needs_arbitration` :
    - source : Review Report, Discussion Summary ou Decision Packet ;
    - condition : conflit de fond ou choix non tranche ;
    - action attendue : `decision_arbitration` assignee au Project Director.

22. Brancher le trigger `quality_score_below_threshold` :
    - seulement si scores numeriques configures ;
    - source : Review Report ;
    - condition : seuil configure ;
    - action attendue : review follow-up, discussion ou revision ;
    - ne pas valider ou rejeter le fond automatiquement.

    Les signaux qualitatifs ne passent pas par ce trigger seuil : `needs_revision` declenche `artifact_needs_revision`, `needs_arbitration` declenche `decision_needs_arbitration`, et `blocked` ou contradiction severe declenche `contradiction_detected` ou une transition Goal Engine appropriee.

23. Etendre le Run Coordinator :
    - detecter les goals `needs_review` ;
    - creer des actions `review_task` ;
    - detecter reviews qui demandent discussion ;
    - creer des actions `cross_team_discussion` ;
    - detecter decisions a arbitrer ;
    - creer des actions `decision_arbitration` ;
    - detecter artifacts a reviser ;
    - creer des actions `artifact_revision` ou equivalent ;
    - ne pas choisir le fond de la resolution.

24. Etendre le dispatcher :
    - executer `review_task` enrichi ;
    - executer `cross_team_discussion` ;
    - executer `decision_arbitration` ;
    - executer `artifact_revision` ;
    - refuser explicitement les actions non supportees ;
    - garantir idempotence par workflow action ;
    - ecrire `workflow_action_started`, `completed`, `failed` ou `skipped`.

25. Implementer Decision Arbitration :
    - action executee par Project Director ;
    - Context Pack dedie avec Review Report, Discussion Summary, decisions existantes, artifacts impactes et goals ;
    - produit un `Arbitration Result` valide ;
    - peut valider, rejeter, supersede ou demander revision d'une decision ;
    - toute transition de goal passe par Goal Engine ;
    - toute modification de decision ecrit event et payload de rationale ;
    - Review Supervisor ne peut pas appliquer ce changement seul.

26. Definir le contrat `Arbitration Result` :
    - `decision_question` ;
    - `context_sources` ;
    - `selected_option` ;
    - `rationale` ;
    - `alternatives_considered` ;
    - `risks` ;
    - `decision_updates` ;
    - `goal_updates_requested` ;
    - `artifact_revision_requests` ;
    - `requires_user_input`.

27. Implementer la mise a jour des decisions :
    - creer une nouvelle decision si aucun packet n'existe ;
    - valider une decision proposee si Project Director arbitre ainsi ;
    - rejeter une decision proposee si necessaire ;
    - supersede une decision si elle est remplacee ;
    - ne jamais modifier silencieusement le sens d'une decision validee ;
    - conserver `supersedes_decision_id` si applicable.

28. Implementer l'Artifact Revision Request :
    - source Review Report, Discussion Summary ou Arbitration Result ;
    - cible artifact et version source ;
    - liste des changements demandes ;
    - raison ;
    - decisions liees ;
    - severity ;
    - source refs.

29. Brancher la revision a Artifact Manager :
    - resoudre les sources courantes ;
    - inclure la version precedente ;
    - inclure les instructions de revision ;
    - inclure decisions validees en priorite ;
    - produire une nouvelle version si le contenu change ;
    - skip idempotent si la revision demandee a deja ete appliquee ;
    - marquer la version precedente comme `superseded` si le modele le supporte ;
    - garder la version courante a jour.

30. Preserver les contraintes Artifact Manager :
    - ne pas inventer de nouvelles sources ;
    - ne pas masquer les contradictions non arbitrees ;
    - ne pas produire de Final Report complet ;
    - ne pas produire de Marketing Plan complet ;
    - ne pas contourner les contracts Phase 04.

31. Etendre le Context Broker :
    - ajouter `discussion` Context Pack ;
    - ajouter `arbitration` Context Pack si enum ou type libre le permet ;
    - ajouter `artifact_revision` Context Pack si necessaire ;
    - inclure seulement les sources utiles ;
    - prioriser decisions validees ;
    - inclure artifacts courants et versions ciblees ;
    - inclure Review Reports et Discussion Summaries ;
    - tracer toutes les sources dans `context_packs.input_sources`.

32. Etendre LangGraph :
    - conserver `bootstrap_observable_run` ;
    - conserver `goal_control_plane_run` ;
    - ajouter nodes ou sous-graphes pour review/discussion/arbitration/revision ;
    - garder LangGraph comme moteur central d'orchestration ;
    - borner les iterations de boucle qualite ;
    - arreter avec une raison explicite si trop de revisions ou discussions sont necessaires.

33. Definir les limites de boucle :
    - max reviews par artifact par run ;
    - max revisions par artifact ;
    - max discussions par contradiction ;
    - max rounds par discussion ;
    - max arbitration retries ;
    - stop reason explicite si limite atteinte.

34. Ajouter les events Phase 05 :
    - `review_requested` ;
    - `review_started` ;
    - `review_report_created` ;
    - `review_skipped` ;
    - `quality_signal_recorded` ;
    - `contradiction_detected` ;
    - `discussion_requested` ;
    - `discussion_started` ;
    - `discussion_round_started` ;
    - `discussion_round_completed` ;
    - `discussion_completed` ;
    - `decision_arbitration_requested` ;
    - `decision_arbitration_started` ;
    - `decision_arbitration_completed` ;
    - `decision_validated` ;
    - `decision_rejected` ;
    - `decision_superseded` ;
    - `artifact_revision_requested` ;
    - `artifact_revision_started` ;
    - `artifact_revision_completed` ;
    - `artifact_revision_skipped`.

35. Renforcer la causalite Event Store :
    - chaque event porte les IDs disponibles ;
    - `run_id` ;
    - `goal_id` ;
    - `trigger_id` ;
    - `workflow_action_id` ;
    - `discussion_id` ;
    - `discussion_round_id` ;
    - `review_agent_session_id` ;
    - `arbitration_agent_session_id` ;
    - `context_pack_id` ;
    - `model_call_id` ;
    - `artifact_id` ;
    - `artifact_version_id` ;
    - `decision_id` ;
    - `source_refs`.

36. Etendre les metrics :
    - nombre de reviews ;
    - reviews par artifact ;
    - contradictions detectees ;
    - quality signals par run ;
    - discussions creees ;
    - rounds executes ;
    - decisions arbitrees ;
    - artifact revisions creees ;
    - revisions dedupliquees ;
    - cout review/discussion/arbitration ;
    - tokens review/discussion/arbitration ;
    - latence moyenne de boucle qualite.

37. Etendre FastAPI :
    - endpoints de liste/detail reviews ;
    - endpoints de liste/detail discussions ;
    - endpoint rounds ;
    - endpoint arbitrations ;
    - endpoint artifact revisions ;
    - agregats dans run overview ;
    - mutations protegees par flag interne si necessaires ;
    - aucun endpoint public ne modifie directement une decision validee.

38. Etendre le dashboard Reviews :
    - liste des reviews par run ;
    - artifact ou source revue ;
    - signal qualite ;
    - contradictions ;
    - risques ;
    - missing elements ;
    - recommended iterations ;
    - liens vers artifacts, decisions, discussions et timeline ;
    - erreurs de validation visibles.

39. Etendre le dashboard Discussions :
    - liste des discussions ;
    - objectif ;
    - participants ;
    - statut ;
    - rounds ;
    - summary ;
    - agreements/disagreements ;
    - arbitration required ;
    - cout et tokens ;
    - liens causaux.

40. Etendre le dashboard Artifacts :
    - afficher reviews liees a chaque artifact version ;
    - afficher revisions demandees ;
    - afficher version source et version revisee ;
    - afficher reason de revision ;
    - afficher decisions arbitrees liees.

41. Etendre le dashboard Decisions :
    - afficher decisions proposees, validees, rejetees, superseded ;
    - afficher arbitration result ;
    - afficher rationale ;
    - afficher impacts sur artifacts et goals ;
    - afficher lien vers discussion source.

42. Etendre la timeline :
    - permettre de suivre :
      `artifact_version -> review -> contradiction -> discussion -> arbitration -> decision_update -> artifact_revision -> new_artifact_version` ;
    - payloads JSON repliables ;
    - erreurs visibles ;
    - pas de landing page.

43. Ajouter tests unitaires :
    - Review Report enrichi valide/invalide ;
    - quality signals ;
    - Discussion Summary valide/invalide ;
    - Arbitration Result valide/invalide ;
    - Artifact Revision Request valide/invalide ;
    - idempotence discussion ;
    - idempotence review ;
    - idempotence artifact revision ;
    - limites de rounds ;
    - limites de revisions ;
    - decision update par arbitration.

44. Ajouter tests integration :
    - migration Phase 05 apres Phase 04 ;
    - SQLAlchemy aligne ;
    - `schema:check` Phase 05 ;
    - Review Supervisor consomme artifacts Phase 04 ;
    - dispatcher ne cree pas deux reviews pour la meme action ;
    - review identique est skipped ou reutilisee ;
    - trigger `contradiction_detected` ;
    - trigger `artifact_needs_revision` ;
    - trigger `decision_needs_arbitration` ;
    - dispatcher execute discussion ;
    - dispatcher execute arbitration ;
    - dispatcher execute artifact revision ;
    - events portent la causalite complete.

45. Ajouter tests API :
    - liste reviews ;
    - detail review ;
    - liste discussions ;
    - detail discussion ;
    - rounds discussion ;
    - liste arbitrations ;
    - liste artifact revisions ;
    - run sans review/discussion retourne listes vides ;
    - erreurs propres sur IDs inconnus.

46. Ajouter tests dashboard :
    - page Reviews rend sans crash ;
    - page Discussions rend sans crash ;
    - rounds visibles ;
    - quality signals visibles ;
    - arbitration visible ;
    - revisions visibles depuis Artifacts ;
    - payloads longs ne cassent pas le layout ;
    - erreurs de validation visibles.

47. Ajouter test E2E avec OpenRouter mocke :
    - creer un run `goal_control_plane` ;
    - produire ou seed Product/CTO reports valides ;
    - produire les artifacts Phase 04 ;
    - declencher une review ;
    - simuler une contradiction ;
    - ouvrir une discussion bornee ;
    - arbitrer avec Project Director ;
    - produire une revision d'artifact ;
    - verifier qu'une nouvelle artifact version existe ;
    - verifier la timeline causale ;
    - verifier dashboard reviews/discussions/artifacts.

48. Realiser la validation manuelle avec OpenRouter reel via Model Router :
    - demarrer PostgreSQL/Redis ;
    - appliquer migrations ;
    - executer `schema:check` ;
    - lancer orchestrator, worker et dashboard ;
    - creer un run ;
    - laisser Product/CTO produire reports ;
    - laisser Artifact Manager produire artifacts ;
    - declencher ou obtenir une review ;
    - verifier au moins un vrai model call Review via Model Router ;
    - verifier au moins un vrai model call Project Director arbitration si arbitration declenchee ;
    - verifier que les discussions et revisions sont visibles ;
    - verifier qu'une relance identique est idempotente.

## Modele de donnees concerne

Tables ajoutees ou activees Phase 05 :

- `discussions` ;
- `discussion_rounds`.

Aucune table `reviews` ni `arbitrations` n'est creee en Phase 05.

Regles de stockage :

- `review_id` correspond a `agent_sessions.id` avec `output_contract=review_report` ;
- `arbitration_id` correspond a `agent_sessions.id` avec `output_contract=arbitration_result` et agent Project Director ;
- les endpoints `/reviews` et `/arbitrations` sont des vues API agregees au-dessus de `agent_sessions`, `model_calls`, `context_packs`, `events` et `decisions` ;
- les query services reviews/arbitration ne creent pas de nouvelles tables ;
- les updates de decisions restent dans `decisions`, avec `source_arbitration_agent_session_id`.

Tables utilisees et possiblement etendues :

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
- `role_snapshots` ;
- `metrics_snapshots`.

`discussions` doit contenir au minimum :

- `id` ;
- `run_id` ;
- `goal_id` nullable ;
- `trigger_id` nullable ;
- `workflow_action_id` nullable ;
- `title` ;
- `objective` ;
- `status` ;
- `participants` JSONB ;
- `budget_tokens` nullable ;
- `max_rounds` ;
- `rounds_completed` ;
- `summary` nullable ;
- `decision_output` JSONB nullable ;
- `source_refs` JSONB ;
- `dedupe_key` nullable ;
- `started_at` nullable ;
- `ended_at` nullable ;
- `created_at`.

`discussion_rounds` doit contenir au minimum :

- `id` ;
- `discussion_id` ;
- `round_number` ;
- `round_type` ;
- `status` ;
- `summary` nullable ;
- `messages_payload` JSONB ;
- `tool_calls_payload` JSONB nullable ;
- `model_call_refs` JSONB nullable ;
- `created_at`.

Extensions recommandees sur `agent_sessions` si absentes :

- `workflow_action_id` nullable ;
- `review_kind` nullable ;
- `quality_signal` nullable ;
- `dedupe_key` nullable ;
- `source_refs` JSONB nullable.

Pour les reviews et arbitrations, `agent_sessions` doit toujours renseigner `run_id`, `agent_id`, `context_pack_id`, `workflow_action_id`, `output_contract` et `source_refs`. Index recommande : `agent_sessions(run_id, workflow_action_id, output_contract)`.

Extensions recommandees sur `artifact_versions` si absentes :

- `revision_of_version_id` nullable ;
- `revision_reason` nullable ;
- `review_refs` JSONB nullable ;
- `arbitration_refs` JSONB nullable.

Extensions recommandees sur `decisions` si absentes :

- `source_discussion_id` nullable ;
- `source_arbitration_agent_session_id` nullable ;
- `impacted_artifacts` JSONB nullable ;
- `impacted_goals` JSONB nullable.

Extensions recommandees sur `workflow_actions` si absentes :

- support action type `cross_team_discussion` ;
- support action type `artifact_revision` si l'enum est deja utilisee ;
- sinon payload `action_kind=artifact_revision` pour eviter une migration enum risquee.

Contraintes d'idempotence recommandees :

- unicite logique sur review `dedupe_key` par run/workflow action si non null ;
- unicite logique sur `discussions.dedupe_key` par run si non null ;
- unicite logique `discussion_id + round_number` ;
- unicite logique sur artifact revision dedupe key dans `artifact_versions` ;
- workflow actions dedupliquees par trigger/action/dedupe key comme en Phase 02.

Prisma reste canonique. SQLAlchemy doit suivre le schema Prisma et ne doit pas ajouter un schema divergent pour simplifier l'orchestrator.

## Review Quality

Le Review Supervisor Phase 05 est un agent de critique structuree.

Il peut :

- relire une artifact version ;
- comparer plusieurs artifacts ;
- comparer artifacts et decisions ;
- comparer artifacts et rollup reports ;
- detecter contradictions ;
- detecter sources manquantes ;
- recommander revision ;
- recommander discussion ;
- recommander arbitration ;
- produire quality signals.

Il ne peut pas :

- valider le run final ;
- modifier une decision de fond ;
- choisir le scope produit ;
- choisir la stack technique ;
- creer seul une nouvelle artifact version ;
- ignorer le Goal Engine ;
- declencher une discussion hors workflow action.

Les quality signals servent a orienter le Control Plane. Ils ne remplacent pas l'arbitrage Project Director.

## Discussion Manager

Le Discussion Manager Phase 05 est simple et borne.

Regles :

- une discussion est toujours rattachee a un run ;
- une discussion a un objectif unique ;
- une discussion a des participants explicites ;
- une discussion a un budget et un nombre de rounds maximum ;
- chaque round est persiste ;
- chaque appel modele passe par Model Router ;
- chaque discussion produit un summary final ;
- une discussion ne valide pas une decision de fond ;
- une discussion peut recommander une arbitration.

Rounds Phase 05 :

- `position` ;
- `objection` ;
- `response` ;
- `summary`.

Le Project Director peut participer a la discussion, mais l'arbitrage formel reste une action distincte `decision_arbitration` lorsque le fond doit changer.

## Decision Arbitration

L'arbitrage est la responsabilite du Project Director.

Sources possibles :

- Review Report ;
- Discussion Summary ;
- Decision Packet propose ;
- Artifact Revision Request ;
- Goal en `needs_arbitration`.

Effets possibles :

- creer une decision proposee ou validee ;
- valider une decision proposee ;
- rejeter une decision proposee ;
- supersede une decision existante ;
- demander une revision d'artifact ;
- demander une nouvelle Work Session ;
- demander input utilisateur si le conflit ne peut pas etre tranche.

Toute transition de goal passe par le Goal Engine. Toute decision changee doit avoir un event et une rationale.

## Artifact Revision Loop

La boucle de revision Phase 05 suit le schema :

1. Une artifact version existe.
2. Une review est demandee via goal, trigger ou workflow action.
3. Review Supervisor produit un Review Report.
4. Si la review detecte un probleme simple, le Run Coordinator cree une action de revision.
5. Si la review detecte un conflit de fond, le Run Coordinator cree une discussion ou une arbitration.
6. Project Director arbitre si necessaire.
7. Artifact Manager cree une nouvelle version a partir des sources, de la version precedente et de la demande de revision.
8. La timeline expose toute la chaine causale.

Une revision identique ne doit pas creer de nouvelle version. Une revision qui change les sources ou l'arbitrage doit creer une nouvelle version.

## API et dashboard

L'API reste principalement en lecture. Les endpoints de mutation pour reviews, discussions et arbitrations sont internes, proteges par flag, ou utilises seulement par l'orchestrator et les tests.

Le dashboard doit afficher :

- reviews par run ;
- quality signals ;
- contradictions ;
- discussion objectives ;
- participants ;
- rounds ;
- summaries ;
- arbitrations ;
- decision updates ;
- artifact revisions ;
- liens vers source artifacts, reports, decisions, goals et timeline.

Le dashboard reste un cockpit lab. Il ne doit pas introduire de landing page ni de vues marketing.

## Tests et verifications

Tests automatises minimum :

- migration Prisma Phase 05 sur DB Phase 04 ;
- SQLAlchemy aligne avec Prisma ;
- `schema:check` Phase 05 ;
- Review Report enrichi valide et invalide ;
- Discussion Summary valide et invalide ;
- Arbitration Result valide et invalide ;
- Artifact Revision Request valide et invalide ;
- Review Supervisor consomme artifacts et reports existants ;
- Review Supervisor ne modifie pas une decision ;
- quality signal cree trigger attendu ;
- contradiction cree trigger attendu ;
- Discussion Manager respecte max rounds ;
- Discussion Manager est idempotent ;
- dispatcher ne cree pas deux discussions pour la meme action ;
- arbitration par Project Director met a jour decisions avec rationale ;
- Goal Engine est utilise pour toute transition de goal ;
- artifact revision cree nouvelle version si contenu change ;
- artifact revision skip si demande identique ;
- events portent causalite complete ;
- Model Router est le seul chemin vers OpenRouter ;
- dashboard Reviews rend sans crash ;
- dashboard Discussions rend sans crash ;
- dashboard Artifacts affiche revisions.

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
  -d '{"title":"Phase 05 Review Quality Smoke","mode":"goal_control_plane","initial_prompt":"Creer un mini-SaaS qui aide les etudiants a transformer leurs cours en fiches de revision, quiz et plans de revision."}'
```

Verifications DB attendues :

- artifacts Phase 04 existent ;
- au moins une review est persistee ;
- au moins un Review Report enrichi est valide ;
- quality signals sont visibles ;
- si contradiction, un trigger `contradiction_detected` existe ;
- si discussion, une ligne `discussions` existe ;
- les rounds sont persistants et bornes ;
- si arbitration, une decision est creee ou mise a jour par Project Director ;
- si revision, une nouvelle artifact version existe ou un skip idempotent est trace ;
- model calls OpenRouter sont lies aux agent sessions ;
- events retracent toute la chaine causale.

Verifications dashboard attendues :

- `/runs/[runId]/reviews` affiche les reviews ;
- `/runs/[runId]/discussions` affiche discussions et rounds ;
- `/runs/[runId]/artifacts` affiche reviews et revisions liees ;
- timeline montre review, discussion, arbitration et revision ;
- decisions arbitrees sont visibles ;
- erreurs ou warnings sont visibles.

## Criteres d'acceptation

Phase 05 est acceptee si :

- Prisma contient les ajouts Phase 05 ;
- une migration Phase 05 existe ;
- SQLAlchemy est aligne ;
- `schema:check` Phase 05 passe ;
- `bootstrap_observable_run` fonctionne encore ;
- `goal_control_plane_run` reste le graph principal ;
- LangGraph orchestre la boucle review/discussion/arbitration/revision ;
- Review Supervisor produit un Review Report enrichi valide ;
- Review Supervisor ne modifie pas seul les decisions de fond ;
- quality signals qualitatifs sont supportes ;
- scores limites sont configures seulement si necessaires ;
- Discussion Manager simple fonctionne ;
- discussions sont rattachees a goals/workflow actions/triggers ;
- discussions ont rounds bornes ;
- discussions ne forment pas une pipeline fixe ;
- Project Director execute les arbitrations de fond ;
- decisions modifiees gardent rationale et causalite ;
- Goal Engine reste le chemin des transitions de goals ;
- Artifact Manager cree des revisions versionnees ;
- revision identique est idempotente ;
- nouvelle source ou nouvel arbitrage peut creer une nouvelle version ;
- Event Store permet de comprendre la chaine causale complete ;
- OpenRouter reel reste utilise via Model Router en validation manuelle ;
- aucun agent ne bypass le Model Router ;
- API expose reviews, discussions, arbitrations et revisions ;
- dashboard affiche discussions, reviews, decisions arbitrees et artifact revisions ;
- test E2E avec OpenRouter mocke passe ;
- validation manuelle avec OpenRouter reel via Model Router est documentee et executable ;
- aucun Marketing complet, Second Brain complet, sandbox/prototype, GitHub automation, export final complet ou comparaison avancee n'est introduit.

## Risques et arbitrages

Risque : transformer Review en juge final.
Arbitrage : Review produit signaux et recommandations. Project Director arbitre les decisions de fond.

Risque : transformer les discussions en debat long et couteux.
Arbitrage : rounds bornes, participants limites, budget configure, summary obligatoire.

Risque : creer une pipeline fixe artifact -> review -> discussion -> arbitration -> revision.
Arbitrage : chaque etape est declenchee par goals, triggers et workflow actions. Les etapes inutiles sont skippees.

Risque : scoring qualite trop tot.
Arbitrage : signaux qualitatifs par defaut ; scores limites seulement si configures et jamais comme validation finale automatique.

Risque : drift Prisma / SQLAlchemy.
Arbitrage : Prisma canonique, SQLAlchemy mirror, check Phase 05 obligatoire.

Risque : revisions infinies.
Arbitrage : max reviews, max revisions, max discussions et stop reason explicite.

Risque : artifact revision invente du fond.
Arbitrage : revision basee sur sources, decisions validees, version precedente et demandes de revision explicites.

Risque : arbitrage silencieux.
Arbitrage : toute decision changee porte source, rationale, event et lien vers review/discussion/arbitration.

Risque : dashboard trop large.
Arbitrage : pages lab centrees sur review, discussion, arbitration, revision et timeline causale.

## Preparation Phase 06

Phase 06 pourra s'appuyer sur Phase 05 pour etendre Charlotte vers des livrables V1 plus complets sans perdre la boucle qualite.

Preparations attendues en fin de Phase 05 :

- Review Supervisor structure ;
- quality signals exploitables ;
- Discussion Manager simple ;
- Project Director arbitration ;
- artifact revision loop stable ;
- causalite complete ;
- dashboard Reviews/Discussions utilisable ;
- idempotence prouvee ;
- OpenRouter via Model Router prouve sur review/arbitration.

Phase 06 pourra couvrir :

- introduction bornee du Marketing Supervisor ;
- premiers livrables Marketing limites ;
- enrichissement progressif du PRD, backlog ou risk review ;
- meilleure finalisation des artifacts V1 ;
- preparation export run plus complet ;
- preparation Second Brain candidates issus des reviews et arbitrations, toujours dans le dossier/fichier gere par Charlotte ;
- preparation d'une future comparaison de runs sans l'implementer trop tot.
