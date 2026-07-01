# Phase 03 - Domain Agents et output contracts structures

## Intention

Phase 03 introduit les premiers agents de domaine reels dans Charlotte, sans construire encore toute la hierarchie multi-agents V1.

Le passage attendu est clair : Phase 02 sait piloter des goals, triggers, actions et Work Sessions minimales ; Phase 03 doit rendre ces Work Sessions utiles en faisant produire des sorties structurees par des roles metier.

Agents reels Phase 03 :

- `Project Director` garde la coherence globale ;
- `Product Supervisor` produit une synthese produit exploitable ;
- `CTO Supervisor` produit une synthese technique exploitable ;
- `Review Supervisor` existe en version minimale pour preparer la critique structuree ;
- deux sous-agents maximum peuvent etre actives pour prouver le contrat `Subagent Report`.

Phase 03 doit prouver que Charlotte peut faire travailler plusieurs roles specialises autour d'un objectif, avec Context Packs controles, extension du routage Model Router par role vers OpenRouter, rapports JSON valides, rollups de supervisors, decisions proposees et dashboard Agents / Sessions / Reports.

Cette phase ne doit pas transformer Charlotte en pipeline fixe Product -> CTO -> Review. Le Control Plane declenche des actions operationnelles, mais les decisions de fond restent produites par les agents de domaine et arbitrables par le `Project Director`.

## Perimetre

Phase 03 couvre :

- Agent Registry V1 etendu et persistant ;
- activation reelle de `project_director`, `product_supervisor`, `cto_supervisor` ;
- declaration de `review_supervisor` en mode minimal ;
- activation optionnelle et bornee de `product_scope_agent` et `cto_architecture_agent` ;
- extension du Model Router Phase 01 par role, fallback et politique de retry au-dessus du client OpenRouter existant ;
- prompts versionnes pour Project Director, Product Supervisor, CTO Supervisor, Review Supervisor minimal et sous-agents limites ;
- Work Sessions specialisees Product et CTO ;
- generation de `Subagent Report` pour les sous-agents actives ;
- generation de `Supervisor Rollup Report` pour Product et CTO ;
- generation de `Decision Packet` enrichi et valide ;
- generation d'un `Review Report` minimal ;
- validation Pydantic stricte des outputs agents ;
- export des JSON Schema critiques ;
- Context Packs enrichis `task`, `continuation`, `supervisor_review` ;
- role snapshots Product, CTO et Project Director ;
- events et metriques pour sessions agents, validations et erreurs ;
- dashboard minimal Agents / Sessions / Reports ;
- test end-to-end : un run `goal_control_plane` declenche une Product Work Session et une CTO Work Session, produit des rollup reports, propose des decisions et expose la chaine dans le dashboard.

## Hors perimetre

Phase 03 ne couvre pas :

- hierarchie complete Product / CTO / Marketing / Review ;
- agents Marketing reels ;
- tous les sous-agents du PRD ;
- discussions structurees multi-rounds ;
- Discussion Manager complet ;
- artifacts complets et artifact versioning ;
- generation finale des livrables V1 complets ;
- GitHub API, lecture PR distante, commit, push, creation PR ;
- sandbox avancee ou provider Docker Sandboxes futur ;
- prototypes sandbox reels ;
- repo exploration complete ;
- Review Supervisor complet avec scoring avance ;
- seuils qualite numeriques, scoring comparatif ou validation finale automatique ;
- Validation Manager complet ;
- exports complets JSON / Markdown / CSV ;
- Second Brain complet ;
- integration Obsidian ;
- autonomie Git ;
- comparaison entre runs.

Phase 03 peut declarer certains types ou contrats necessaires aux phases suivantes, mais ne doit executer que le chemin Product/CTO/Reports explicitement valide.

## Pre-requis et dependances Phase 02

Phase 03 depend de :

- `bootstrap_observable_run` conserve comme smoke technique ;
- graph principal `goal_control_plane_run` ;
- Goal Engine reel ;
- triggers fonctionnels ;
- `workflow_actions` persistees ;
- dispatcher idempotent ;
- Work Sessions minimales ;
- Decision Packets minimaux ;
- `role_snapshots` minimaux ;
- `tool_calls` ;
- Event Store append-only ;
- dashboard Goals / Timeline / Control Plane ;
- Prisma canonique et SQLAlchemy mirror ;
- Model Router minimal Phase 01 ;
- OpenRouter reel via Model Router ;
- Context Broker Phase 02 ;
- Run Coordinator separe du fond ;
- API de consultation goals, triggers, workflow actions, work sessions et decisions.

Contraintes heritees :

- le Control Plane ne decide pas du fond produit ou technique ;
- les transitions de goals passent par le Goal Engine ;
- les Work Sessions restent liees a des goals et a des workflow actions ;
- chaque action significative ecrit un event ;
- les appels modeles passent par `ModelRouter -> OpenRouterClient` ;
- le dashboard observe depuis PostgreSQL ;
- les actions dangereuses restent desactivees.

## Livrables

Configuration :

- `packages/config/agents.yaml` etendu ;
- `packages/config/models.yaml` etendu par role ;
- `packages/config/dashboard.yaml` etendu ;
- `packages/config/observability.yaml` etendu ;
- `packages/config/capabilities.yaml` ajuste pour agents de domaine ;
- `packages/config/triggers.yaml` ajuste pour Work Sessions de domaine.

Prompts :

- `packages/prompts/project_director.md` ;
- `packages/prompts/product_supervisor.md` ;
- `packages/prompts/cto_supervisor.md` ;
- `packages/prompts/review_supervisor.md` ;
- `packages/prompts/product_scope_agent.md` si sous-agent Product active ;
- `packages/prompts/cto_architecture_agent.md` si sous-agent CTO active.

Orchestrator :

- `apps/orchestrator/charlotte/agents/registry.py` ;
- `apps/orchestrator/charlotte/agents/base.py` ;
- `apps/orchestrator/charlotte/agents/project_director.py` enrichi ;
- `apps/orchestrator/charlotte/agents/supervisors/product.py` ;
- `apps/orchestrator/charlotte/agents/supervisors/cto.py` ;
- `apps/orchestrator/charlotte/agents/supervisors/review.py` ;
- `apps/orchestrator/charlotte/agents/subagents/product_scope.py` si retenu ;
- `apps/orchestrator/charlotte/agents/subagents/cto_architecture.py` si retenu ;
- `apps/orchestrator/charlotte/llm/model_router.py` ;
- `apps/orchestrator/charlotte/contracts/reports.py` ;
- `apps/orchestrator/charlotte/contracts/decisions.py` ;
- `apps/orchestrator/charlotte/contracts/validation.py` ;
- `apps/orchestrator/charlotte/work_sessions/domain_sessions.py` ;
- `apps/orchestrator/charlotte/context/domain_packs.py`.

Schemas partages :

- `packages/shared-schemas/json-schema/subagent_report.schema.json` ;
- `packages/shared-schemas/json-schema/supervisor_rollup_report.schema.json` ;
- `packages/shared-schemas/json-schema/decision_packet.schema.json` ;
- `packages/shared-schemas/json-schema/review_report.schema.json` ;
- mise a jour de `context_pack.schema.json` si necessaire.

Persistence :

- extension additive de `apps/dashboard/prisma/schema.prisma` si necessaire ;
- migration Prisma Phase 03 ;
- extension SQLAlchemy alignee ;
- `scripts/check_phase03_schema_alignment.py` ;
- tests de drift Prisma / SQLAlchemy.

API et dashboard :

- `GET /runs/{run_id}/agents` ;
- `GET /runs/{run_id}/agent-sessions` ;
- `GET /runs/{run_id}/reports` ;
- `GET /runs/{run_id}/reports/{source_type}/{source_id}` avec `source_type in agent_session|work_session` ;
- `GET /runs/{run_id}/role-snapshots` ;
- vues dashboard Agents, Sessions et Reports ;
- timeline enrichie avec agent sessions, validations de contrats, rollup reports et decisions proposees.

Docs et tests :

- tests unitaires Agent Registry, Model Router, validation Pydantic / JSON Schema ;
- tests Work Sessions Product / CTO ;
- tests graph `goal_control_plane_run` Phase 03 ;
- test E2E avec OpenRouter mocke ;
- validation manuelle avec OpenRouter reel via Model Router ;
- `docs/implementation/phase-03-e2e.md`.

## Plan d'implementation

1. Auditer l'etat Phase 02 :
   - verifier que `bootstrap_observable_run` passe toujours ;
   - verifier que `goal_control_plane_run` cree goals, triggers, actions, Work Sessions et decisions minimales ;
   - verifier que `schema:check` Phase 02 passe ;
   - identifier les champs existants utilisables pour stocker les rapports sans creer de table inutile.

2. Etendre le schema Prisma de facon additive :
   - conserver toutes les tables Phase 01/02 ;
   - eviter une table `reports` dediee en Phase 03 si `agent_sessions.output_payload` et `work_sessions.rollup_report` suffisent ;
   - ajouter a `agent_sessions` si absent : `output_contract`, `validation_status`, `validation_errors` ;
   - ajouter a `work_sessions` si absent : `session_type`, `domain`, `input_context_pack_id` nullable ;
   - ajouter a `decisions` si necessaire : `source_agent_session_id`, `source_work_session_id` ;
   - indexer `run_id`, `agent_id`, `work_session_id`, `output_contract`, `validation_status`.

3. Generer la migration Prisma Phase 03 :
   - migration additive uniquement ;
   - aucune perte des donnees Phase 01/02 ;
   - JSONB pour erreurs de validation et payloads structures ;
   - contraintes FK uniquement lorsque les relations sont stables.

4. Etendre le mirror SQLAlchemy :
   - aligner colonnes, nullabilite et enums ;
   - mettre a jour les repositories concernes ;
   - ajouter ou remplacer le script anti-drift Phase 03 ;
   - faire echouer le check en cas d'ecart non documente.

5. Construire l'Agent Registry V1 :
   - charger `packages/config/agents.yaml` ;
   - exposer les agents actifs ;
   - resoudre `role`, `level`, `agent_type`, `team`, `parent_role`, `default_model`, `capabilities`, `prompt_path`, `output_contract` ;
   - synchroniser ou verifier les lignes `agents` en base ;
   - empecher l'execution d'un agent desactive ;
   - distinguer supervisors, sous-agents et composants Control Plane ;
   - empecher un sous-agent d'etre lance par un agent autre que son supervisor declare.

6. Definir les agents Phase 03 :
   - `project_director` actif ;
   - `product_supervisor` actif ;
   - `cto_supervisor` actif ;
   - `review_supervisor` declare et activable en mode minimal ;
   - `product_scope_agent` activable uniquement pour le contrat `Subagent Report` ;
   - `cto_architecture_agent` activable uniquement pour le contrat `Subagent Report` ;
   - tous les autres agents V1 declares comme `disabled` ou non crees.

7. Etendre le Model Router par role et fallback :
   - charger `packages/config/models.yaml` ;
   - selectionner le modele par role ;
   - gerer `primary`, `fallback`, `temperature`, `max_tokens`, `timeout`, `retry_policy` ;
   - permettre override par run via `runs.config` ;
   - conserver `ModelRouter -> OpenRouterClient` comme seul chemin d'appel LLM ;
   - ecrire chaque appel dans `model_calls` avec `agent_session_id` ;
   - ecrire les erreurs OpenRouter de maniere observable ;
   - utiliser un fallback uniquement si la config l'autorise.

8. Versionner les prompts :
   - prompts courts, specialises et orientes JSON strict ;
   - rappeler au modele le role exact et les limites ;
   - inclure le nom du contrat de sortie attendu ;
   - interdire les reponses hors JSON pour les chemins valides ;
   - inclure `schema_name`, `schema_version`, `contract_version` dans la sortie attendue.

9. Creer les contrats Pydantic :
   - `SubagentReport` ;
   - `SupervisorRollupReport` ;
   - `DecisionPacket` ;
   - `ReviewReport` ;
   - modeles stricts et champs minimum du PRD ;
   - listes bornees ;
   - champs critiques non vides ;
   - `confidence`, `evidence`, `risks`, `open_questions` lorsque pertinent.

10. Exporter les JSON Schema :
    - generer les schemas depuis Pydantic ;
    - stocker dans `packages/shared-schemas/json-schema/` ;
    - versionner les schemas ;
    - verifier en test que les fichiers JSON Schema sont synchronises avec les modeles Pydantic.

11. Implementer la validation des outputs :
    - parser JSON strict ;
    - valider via Pydantic ;
    - enregistrer `validation_status=valid` ou `invalid` ;
    - stocker `validation_errors` ;
    - ecrire `agent_output_validated` ou `agent_output_validation_failed` ;
    - autoriser au maximum une tentative de reparation controlee ;
    - marquer l'agent session `failed` si la sortie reste invalide.

12. Creer les Work Sessions specialisees :
    - `product_discovery_scope` ;
    - `cto_architecture_feasibility` ;
    - chaque session a `owner_agent_id`, `goal_id`, `workflow_action_id` non null, `session_type`, `input_context_pack_id`, Context Pack et budget ;
    - chaque session produit un `Supervisor Rollup Report` valide ;
    - chaque session peut produire des `Decision Packet` en statut `proposed`.

13. Brancher les Work Sessions au dispatcher :
    - executer `work_session` avec `session_type` ;
    - refuser explicitement les `session_type` non supportes ;
    - empecher deux sessions equivalentes pour le meme `workflow_action_id + session_type` ;
    - ne pas refaire d'appel OpenRouter pour une Work Session deja completee avec report valide, sauf retry explicite ;
    - ecrire `domain_work_session_started` et `domain_work_session_completed`.

14. Adapter le Run Coordinator sans le rendre metier :
    - detecter les goals Product/CTO prets pour travail de domaine ;
    - creer des workflow actions `work_session` assignees a Product ou CTO ;
    - ne pas choisir le scope produit ;
    - ne pas choisir la stack technique ;
    - inscrire la raison operationnelle dans `workflow_actions.reason`.

15. Etendre le graph `goal_control_plane_run` :
    - conserver les nodes Phase 02 ;
    - ajouter planification domain work a partir des goals et triggers ;
    - ajouter execution Product Work Session lorsque le Goal Engine la demande ;
    - ajouter execution CTO Work Session lorsque le Goal Engine la demande ;
    - ajouter synthese Project Director ;
    - borner le nombre d'iterations ;
    - terminer avec un stop reason explicite ;
    - eviter tout ordre metier rigide Product -> CTO -> Review code en dur.

16. Implementer Product Supervisor :
    - recevoir un `task` ou `continuation Context Pack` ;
    - analyser probleme utilisateur, cible, valeur, MVP scope, non-goals, risques produit ;
    - appeler `product_scope_agent` si active ;
    - produire un `Supervisor Rollup Report` valide ;
    - proposer des decisions produit en `Decision Packet`.

17. Implementer CTO Supervisor :
    - recevoir un `task` ou `continuation Context Pack` ;
    - analyser architecture, stack candidate, risques techniques, complexite, strategie de tests ;
    - appeler `cto_architecture_agent` si active ;
    - produire un `Supervisor Rollup Report` valide ;
    - proposer des decisions techniques ou architecture en `Decision Packet`.

18. Implementer Review Supervisor minimal :
    - recevoir un `supervisor_review Context Pack` ;
    - s'executer uniquement via une action `review_task` ou un goal en `needs_review` ;
    - relire les rollups Product et CTO ;
    - produire un `Review Report` minimal ;
    - signaler contradictions, risques et elements manquants ;
    - limiter le signal qualite a `overall_signal=ok|risk|blocked` et une rationale ;
    - ne pas scorer finement tous les artifacts ;
    - ne pas appliquer de seuil numerique ou de validation finale ;
    - ne pas lancer de discussion multi-round.

19. Enrichir Project Director :
    - lire les rollups Product/CTO valides ;
    - lire le Review Report minimal si disponible ;
    - produire une synthese structuree ;
    - proposer ou consolider des Decision Packets ;
    - mettre a jour le `project_director_snapshot` ;
    - ne pas produire tous les livrables lui-meme.

20. Enrichir le Context Broker :
    - produire `task Context Pack` pour Product/CTO ;
    - produire `continuation Context Pack` si une Work Session reprend ;
    - produire `supervisor_review Context Pack` pour Review ;
    - inclure decisions validees et proposees pertinentes ;
    - inclure rollup reports recents ;
    - inclure role snapshots Product/CTO/Project Director ;
    - inclure events recents utiles ;
    - exclure l'historique brut ;
    - tracer toutes les sources dans `context_packs.input_sources`.

21. Mettre a jour les role snapshots :
    - `product_snapshot` ;
    - `cto_snapshot` ;
    - `project_director_snapshot` ;
    - `review_snapshot` optionnel minimal ;
    - remplacer les snapshots par supersession ;
    - ne pas accumuler un journal cumulatif.

22. Persister les decisions proposees :
    - creer une ligne `decisions` par decision structuree ;
    - relier a `goal_id`, `owner_agent_id`, `source_work_session_id`, `source_agent_session_id` si disponible ;
    - reprendre `workflow_action_id` via la Work Session source si disponible ;
    - stocker `rationale`, `alternatives_considered`, `risks`, `impacted_goals` ;
    - statut initial `proposed` ;
    - ecrire event `decision_proposed`.

23. Ajouter l'observabilite Phase 03 :
    - `agent_registry_loaded` ;
    - `agent_session_started`, `agent_session_completed`, `agent_session_failed` ;
    - `model_routed` ;
    - `agent_output_validated`, `agent_output_validation_failed` ;
    - `subagent_report_created` ;
    - `supervisor_rollup_created` ;
    - `review_report_created` ;
    - `role_snapshot_created` ;
    - `decision_proposed`.

    Les events `model_routed`, `supervisor_rollup_created`, `review_report_created` et `decision_proposed` doivent transporter les IDs causaux disponibles : `run_id`, `goal_id`, `workflow_action_id`, `work_session_id`, `agent_session_id`, `context_pack_id`, `agent_id`, `role`.

24. Etendre les metriques :
    - cout par agent ;
    - tokens par agent ;
    - nombre d'outputs invalides ;
    - nombre de repair attempts ;
    - latence par Work Session ;
    - decisions proposees par role ;
    - rollups produits par role.

25. Etendre FastAPI :
    - `GET /runs/{run_id}/agents` ;
    - `GET /runs/{run_id}/agent-sessions` ;
    - `GET /runs/{run_id}/work-sessions/{work_session_id}` ;
    - `GET /runs/{run_id}/reports` ;
    - `GET /runs/{run_id}/reports/{source_type}/{source_id}` ;
    - `GET /runs/{run_id}/role-snapshots` ;
    - aucun endpoint public ne modifie directement les rapports valides.

26. Etendre le dashboard :
    - page Agents avec agents actifs, roles, modeles, couts et sessions ;
    - page Sessions avec Work Sessions Product/CTO, statuts, budgets et liens causaux ;
    - page Reports avec Subagent Reports, Rollup Reports, Review Reports valides et invalides ;
    - affichage JSON repliable ;
    - affichage erreurs de validation ;
    - liens vers Context Packs, Model Calls, Decisions et Timeline.

27. Ajouter les tests unitaires :
    - Agent Registry charge les agents actifs ;
    - Agent Registry refuse un agent desactive ;
    - Model Router choisit le bon modele par role ;
    - Model Router applique fallback autorise ;
    - Pydantic accepte/refuse les rapports selon schema ;
    - JSON Schema est synchronise ;
    - validation errors sont persistees ;
    - une repair attempt maximum est appliquee.

28. Ajouter les tests Work Sessions :
    - Product Work Session produit un rollup valide ;
    - CTO Work Session produit un rollup valide ;
    - sous-agent Product produit un Subagent Report valide si active ;
    - sous-agent CTO produit un Subagent Report valide si active ;
    - Review Supervisor produit un Review Report minimal ;
    - decisions proposees sont persistees ;
    - role snapshots sont supersedes correctement.

29. Ajouter les tests graph :
    - `bootstrap_observable_run` passe encore ;
    - `goal_control_plane_run` Phase 03 cree Product Work Session ;
    - `goal_control_plane_run` Phase 03 cree CTO Work Session ;
    - chaque Work Session cree au moins une agent session ;
    - chaque agent session a un output contract valide ;
    - les rollups sont visibles dans `work_sessions.rollup_report` ;
    - les decisions proposees declenchent les events attendus.

30. Realiser la validation end-to-end :
    - demarrer PostgreSQL et Redis ;
    - appliquer migrations ;
    - lancer orchestrator, worker et dashboard ;
    - creer un run `goal_control_plane` ;
    - verifier que Product et CTO sont declenches ;
    - verifier les appels OpenRouter reels via Model Router en validation manuelle ;
    - verifier les outputs JSON valides ;
    - verifier les decisions proposees ;
    - verifier les vues dashboard Agents / Sessions / Reports.

## Modele de donnees concerne

Tables Phase 03 principalement utilisees :

- `agents` ;
- `agent_sessions` ;
- `work_sessions` ;
- `goals` ;
- `events` ;
- `workflow_actions` ;
- `triggers` ;
- `decisions` ;
- `context_packs` ;
- `role_snapshots` ;
- `model_calls` ;
- `tool_calls` ;
- `metrics_snapshots`.

Extensions additives recommandees :

`agent_sessions` :

- `output_contract` nullable ;
- `validation_status` nullable ;
- `validation_errors` JSONB nullable.

`work_sessions` :

- `session_type` nullable ;
- `domain` nullable ;
- `input_context_pack_id` nullable.

`decisions` :

- `source_agent_session_id` nullable ;
- `source_work_session_id` nullable.

Aucune table `reports` dediee n'est requise en Phase 03. Les rapports sont stockes dans :

- `agent_sessions.output_payload` pour `Subagent Report` et `Review Report` ;
- `work_sessions.rollup_report` pour `Supervisor Rollup Report` ;
- `decisions` pour les `Decision Packet`.

Cette approche evite de surconstruire le modele tout en permettant une vue dashboard Reports via agregation. Aucune migration Phase 03 ne doit creer `reports` ; l'API Reports agrege `agent_sessions.output_payload`, `work_sessions.rollup_report` et les `decisions` liees.

## Agent Registry et Model Router

L'Agent Registry devient la source d'execution des agents disponibles.

Il doit resoudre :

- identifiant agent ;
- nom ;
- role ;
- niveau hierarchique ;
- type ;
- team ;
- parent role ou supervisor role pour les sous-agents ;
- statut actif ou desactive ;
- prompt ;
- modele par defaut ;
- capabilities ;
- output contract attendu ;
- budget par defaut.

Agents actifs Phase 03 :

- `project_director` ;
- `product_supervisor` ;
- `cto_supervisor`.

Agents minimaux declares :

- `review_supervisor`.

Sous-agents optionnels limites :

- `product_scope_agent` ;
- `cto_architecture_agent`.

`product_scope_agent` ne peut etre lance que par `product_supervisor` dans une Work Session Product. `cto_architecture_agent` ne peut etre lance que par `cto_supervisor` dans une Work Session CTO. Ce rattachement est resolu depuis la configuration, sans imposer une nouvelle colonne obligatoire si la table `agents` peut conserver cette metadata en JSON.

Tous les autres agents du PRD restent hors execution.

Le Model Router doit :

- router par role ;
- lire `models.yaml` ;
- supporter fallback configure ;
- persister modele utilise, tokens, cout estime et latence ;
- relier `model_calls` a `agent_sessions` ;
- exposer les choix de modeles dans le dashboard ;
- refuser une execution si aucun modele valide n'est disponible pour un role actif ;
- etre le seul chemin autorise vers `OpenRouterClient`.

Aucun agent ne doit appeler directement le client OpenRouter. L'event `model_routed` inclut au minimum `role`, `agent_id`, `primary_model`, `chosen_model`, `fallback_used`, `fallback_reason`, `run_config_override`.

## Work Sessions specialisees

`product_discovery_scope` :

- owner : `product_supervisor` ;
- objectif : clarifier cible, probleme, proposition de valeur, MVP scope, non-goals, risques produit ;
- output principal : `Supervisor Rollup Report` ;
- decisions possibles : product scope, priorite MVP, non-goals ;
- sous-agent optionnel : `product_scope_agent`.

`cto_architecture_feasibility` :

- owner : `cto_supervisor` ;
- objectif : proposer architecture candidate, stack, risques, complexite, strategie de tests ;
- output principal : `Supervisor Rollup Report` ;
- decisions possibles : stack, architecture, contraintes techniques ;
- sous-agent optionnel : `cto_architecture_agent`.

Regles :

- une Work Session est bornee par budget ;
- elle recoit un Context Pack controle et reference par `input_context_pack_id` ;
- elle porte toujours `goal_id`, `owner_agent_id` et `workflow_action_id` ;
- elle ne lit pas tout le run ;
- elle ecrit une ou plusieurs agent sessions ;
- elle produit un rollup valide ;
- elle peut proposer des decisions ;
- elle ne cree pas d'artifacts complets ;
- elle ne lance pas de sandbox avancee ;
- elle ne declenche pas de discussion multi-round.

## Output contracts et validation

Contrats Phase 03 obligatoires :

`Subagent Report` :

- `agent` ;
- `task` ;
- `summary` ;
- `findings` ;
- `recommendations` ;
- `decisions_proposed` ;
- `risks` ;
- `blockers` ;
- `artifacts_created` ;
- `evidence` ;
- `second_brain_candidates`.

`Supervisor Rollup Report` :

- `supervisor` ;
- `phase` ;
- `subagents_used` ;
- `synthesis` ;
- `validated_findings` ;
- `decisions_proposed` ;
- `decisions_to_arbitrate` ;
- `risks` ;
- `blockers` ;
- `open_questions` ;
- `artifacts_created` ;
- `second_brain_candidates` ;
- `recommended_next_action`.

`Decision Packet` :

- `title` ;
- `description` ;
- `decision_type` ;
- `status` ;
- `owner` ;
- `rationale` ;
- `alternatives_considered` ;
- `risks` ;
- `impacted_artifacts` ;
- `impacted_goals` ;
- `supersedes_decision_id`.

`Review Report` minimal :

- `contradictions` ;
- `risks` ;
- `missing_elements` ;
- `overall_signal` avec valeur `ok`, `risk` ou `blocked` ;
- `rationale` ;
- `recommended_iterations` ;
- `final_recommendation`.

`quality_scores` numeriques, seuils comparatifs, validation finale et trigger `quality_score_below_threshold` sont explicitement reserves aux phases suivantes.

Validation attendue :

- Pydantic est la validation runtime cote orchestrator ;
- JSON Schema est l'interface partagee cote dashboard et documentation ;
- les sorties invalides sont persistees comme invalides ;
- les erreurs sont visibles dans timeline et dashboard ;
- une reparation controlee peut etre tentee une fois ;
- aucune sortie invalide ne doit etre promue en decision sans marquage explicite ;
- une tentative de reparation invalide ne cree jamais une decision silencieuse.

Chaque `agent_session` Phase 03 doit porter `work_session_id`, `context_pack_id` et `output_contract`.

## Context Packs et snapshots

Context Packs Phase 03 enrichis :

`task` :

- objectif global ;
- goal specifique ;
- role agent ;
- decisions validees pertinentes ;
- decisions proposees pertinentes ;
- rollup reports recents ;
- role snapshot du domaine ;
- contraintes ;
- output contract attendu.

`continuation` :

- resume de session precedente ;
- rapport precedent ;
- decisions prises depuis ;
- nouveaux blocages ;
- objectif de reprise ;
- contexte obsolete a ignorer.

`supervisor_review` :

- rollup Product ;
- rollup CTO ;
- Subagent Reports disponibles ;
- decisions proposees ;
- risques ;
- contradictions candidates ;
- open questions ;
- candidats Second Brain.

Snapshots Phase 03 :

- `product_snapshot` ;
- `cto_snapshot` ;
- `project_director_snapshot` ;
- `review_snapshot` optionnel minimal.

Chaque snapshot doit contenir :

- direction actuelle ;
- decisions validees ;
- decisions proposees importantes ;
- contraintes ;
- questions ouvertes ;
- blockers ;
- references aux reports ;
- contexte obsolete a ignorer.

Les snapshots sont remplaces par supersession et ne deviennent pas un journal cumulatif.

## Observabilite et dashboard

Observabilite Phase 03 obligatoire :

- chaque agent session est tracee ;
- chaque Context Pack utilise est tracable ;
- chaque modele choisi est visible ;
- chaque validation de contrat est visible ;
- chaque Work Session specialisee est reliee a son trigger/action ;
- chaque decision proposee est reliee a sa source ;
- chaque echec de parsing ou validation est visible.

Les liens causaux ne sont pas optionnels pour les objets produits par Phase 03 : Work Sessions Product/CTO, agent sessions, reports valides ou invalides, model calls, decisions proposees et snapshots doivent permettre de remonter jusqu'au goal et a la workflow action d'origine.

Events minimum :

- `agent_registry_loaded` ;
- `agent_session_started` ;
- `agent_session_completed` ;
- `agent_session_failed` ;
- `model_routed` ;
- `context_pack_created` ;
- `agent_output_validated` ;
- `agent_output_validation_failed` ;
- `subagent_report_created` ;
- `supervisor_rollup_created` ;
- `review_report_created` ;
- `domain_work_session_started` ;
- `domain_work_session_completed` ;
- `decision_proposed` ;
- `role_snapshot_created`.

Dashboard minimal :

- Agents : agents actifs, role, modele utilise, sessions, tokens, cout estime, taux d'erreur ;
- Sessions : Work Sessions Product/CTO, statut, goal lie, workflow action liee, context pack, duree, rollup report ;
- Reports : Subagent Reports, Supervisor Rollup Reports, Review Reports valides et invalides, validation status, validation errors, source, context pack, model call et decisions proposees liees.

La timeline doit permettre de suivre :

`goal -> trigger -> workflow_action -> work_session -> agent_session -> model_call -> validated_report -> decision_proposed -> role_snapshot`

## Tests et verifications

Tests automatises minimum :

- migration Prisma Phase 03 applicable sur DB Phase 02 ;
- SQLAlchemy aligne avec Prisma ;
- `schema:check` Phase 03 passe ;
- Agent Registry charge les agents actifs ;
- Agent Registry refuse un agent desactive ;
- Agent Registry refuse un sous-agent lance hors de son supervisor declare ou hors de son domaine ;
- Model Router choisit le bon modele par role ;
- aucun agent ne peut bypasser `ModelRouter` pour appeler OpenRouter ;
- fallback OpenRouter controle ;
- prompts charges depuis `packages/prompts` ;
- `Subagent Report` valide accepte ;
- `Subagent Report` invalide refuse ;
- `Supervisor Rollup Report` valide accepte ;
- `Decision Packet` valide persiste ;
- `Review Report` minimal valide accepte ;
- JSON Schema synchronise avec Pydantic ;
- Product Work Session produit un rollup valide ;
- CTO Work Session produit un rollup valide ;
- relancer le dispatcher ne cree pas deux Work Sessions Product/CTO pour le meme `workflow_action_id + session_type` ;
- relancer une Work Session completee avec report valide ne refait pas d'appel OpenRouter sans retry explicite ;
- une tentative de reparation invalide ne cree pas de decision silencieuse ;
- role snapshots Product/CTO/Project Director crees ;
- decisions proposees depuis rollups persistees ;
- events de validation ecrits ;
- dashboard Agents, Sessions et Reports rendent sans crash.

Validation end-to-end obligatoire :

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
  -d '{"title":"Phase 03 Domain Agents Smoke","mode":"goal_control_plane","initial_prompt":"Creer un mini-SaaS qui aide les etudiants a transformer leurs cours en fiches de revision, quiz et plans de revision."}'
```

Verifications DB attendues :

- un run `goal_control_plane` existe ;
- un goal global existe ;
- au moins un goal Product existe ;
- au moins un goal CTO existe ;
- une Product Work Session existe ;
- une CTO Work Session existe ;
- chaque Work Session specialisee porte `workflow_action_id`, `goal_id`, `owner_agent_id` et `input_context_pack_id` ;
- au moins deux agent sessions existent ;
- les agent sessions ont `output_contract` renseigne ;
- les agent sessions ont `work_session_id` et `context_pack_id` renseignes ;
- les outputs sont valides ;
- `work_sessions.rollup_report` contient des rollups structures ;
- des decisions `proposed` existent ;
- des role snapshots Product/CTO/Project Director existent ;
- les model calls sont lies aux agent sessions ;
- les events retracent la chaine complete.

Verifications dashboard attendues :

- `/runs/[runId]/agents` affiche Product et CTO ;
- `/runs/[runId]/sessions` affiche les Work Sessions specialisees ;
- `/runs/[runId]/reports` affiche les rapports valides et invalides ;
- la timeline affiche agent sessions, validations et decisions ;
- les payloads JSON sont consultables ;
- les erreurs de validation sont visibles si presentes.

## Criteres d'acceptation

Phase 03 est acceptee si :

- Phase 01 smoke `bootstrap_observable_run` fonctionne toujours ;
- Phase 02 `goal_control_plane_run` fonctionne toujours ;
- Agent Registry V1 est en place ;
- Product Supervisor et CTO Supervisor sont actifs ;
- Review Supervisor minimal est declare et testable ;
- Review Supervisor minimal ne s'execute que via `review_task` ou goal `needs_review` ;
- les sous-agents actives restent limites a Product/CTO ;
- les sous-agents ne peuvent etre lances que par leur supervisor declare ;
- le Model Router route reellement par role ;
- aucun appel LLM agentique ne bypass le Model Router ;
- OpenRouter reste le provider reel ;
- les prompts sont versionnes ;
- les outputs agents sont valides par Pydantic ;
- les JSON Schema critiques sont generes ;
- les Work Sessions Product et CTO produisent des rollup reports valides ;
- au moins un `Subagent Report` valide peut etre produit si les sous-agents Phase 03 sont actives ;
- au moins un `Decision Packet` produit par Product ou CTO est persiste en `proposed` ;
- un `Review Report` minimal peut etre produit ;
- aucun seuil qualite numerique ni validation finale automatique n'est introduit ;
- les Context Packs `task`, `continuation`, `supervisor_review` sont supportes ;
- les role snapshots Product, CTO et Project Director sont crees ;
- le Control Plane ne prend pas de decision de fond ;
- les reports invalides ne sont pas promus silencieusement ;
- le dispatcher Phase 03 est idempotent sur `workflow_action_id + session_type` ;
- les events permettent de comprendre toute la chaine causale ;
- le dashboard affiche Agents, Sessions et Reports ;
- le test E2E Product + CTO passe avec OpenRouter mocke ;
- une validation manuelle avec OpenRouter reel via Model Router est documentee.

## Risques et arbitrages

Risque : construire trop tot toute la hierarchie V1.
Arbitrage : activer seulement Product, CTO, Project Director et Review minimal ; limiter les sous-agents a deux maximum.

Risque : transformer le run en pipeline fixe.
Arbitrage : utiliser goals, triggers et workflow actions pour declencher les sessions ; ne pas coder un ordre metier rigide.

Risque : le Control Plane decide du fond.
Arbitrage : le Run Coordinator decide qu'une session Product/CTO est necessaire, mais les agents de domaine proposent les decisions.

Risque : outputs LLM non fiables.
Arbitrage : Pydantic strict, JSON Schema, validation persistee, repair attempt unique et echec explicite.

Risque : creer une table Reports prematuree.
Arbitrage : stocker les rapports dans `agent_sessions.output_payload` et `work_sessions.rollup_report`, puis agreger cote API/dashboard.

Risque : prompts trop instables.
Arbitrage : prompts versionnes, courts, orientes contrat de sortie, avec tests de parsing.

Risque : explosion des couts.
Arbitrage : budget par role, sous-agents optionnels, metriques par agent et limitation d'iterations.

Risque : Review Supervisor trop ambitieux.
Arbitrage : review minimale sur rollups Product/CTO, sans scoring avance ni discussions multi-round.

Risque : dashboard trop large.
Arbitrage : vues minimales Agents / Sessions / Reports, centrees sur l'observabilite du run Phase 03.

## Preparation Phase 04

Phase 03 prepare Phase 04 en stabilisant les fondations agents et contrats.

A la fin de Phase 03, Phase 04 pourra introduire progressivement :

- artifacts versionnes ;
- generation de premiers livrables Product/Tech ;
- Review Supervisor plus complet ;
- premiers scores qualite ;
- discussions structurees simples ;
- meilleure orchestration Project Director autour des decisions ;
- preparation Marketing Supervisor ;
- Context Compressor plus utile ;
- Second Brain candidates issus des reports ;
- premieres comparaisons de qualite entre runs.

Phase 04 ne devra pas reecrire les contrats Phase 03, mais les consommer pour produire des artefacts et reviews plus riches.
