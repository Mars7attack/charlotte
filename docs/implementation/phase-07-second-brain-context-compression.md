# Phase 07 - Second Brain local et Context Compression

## Intention

Phase 07 transforme les briques de memoire et de contexte en systemes V1 utilisables, observables et bornes.

Phase 01 a introduit un smoke Second Brain local. Les phases 02 a 06 ont ajoute le Control Plane, les goals, les Work Sessions, les agents de domaine, les artifacts versionnes, la review, les discussions, les arbitrations, les decisions et les artifacts V1 etendus. Phase 07 consolide ces sorties en memoire longue locale et en contexte compresse exploitable par les agents.

L'objectif est double :

- implementer le Second Brain V1 adapte a Charlotte :
  - store fichier local dedie ;
  - index PostgreSQL ;
  - knowledge atoms ;
  - notes locales ;
  - links ;
  - equivalents MOC ;
  - RAS gate ;
  - dedupe ;
  - recherche ;
  - boot context ;
  - update pipeline ;
  - reflect/patterns ;
  - dashboard observable ;
- implementer un Context Compressor robuste :
  - State Digest courant et remplace, pas journal infini ;
  - role snapshots supersedes ;
  - Work Session summaries ;
  - Discussion summaries ;
  - Artifact summaries ;
  - Context Packs source-aware ;
  - compression declenchee par goals, triggers et workflow actions.

Phase 07 ne doit pas introduire Obsidian, MCP Obsidian, plugin Obsidian ou vault externe. Le Second Brain de Charlotte est un dossier/fichier gere par Charlotte, indexe en PostgreSQL, avec Prisma comme source canonique du schema et SQLAlchemy comme mirror applicatif.

La phase reste goal-driven. Les updates Second Brain et les compressions de contexte ne sont pas une pipeline fixe apres chaque event. Elles sont demandees par le Goal Engine, le Run Coordinator, des triggers ou des workflow actions explicites, idempotentes et observables.

## Perimetre

Phase 07 couvre :

- durcissement du store local sous `SECOND_BRAIN_STORE_PATH`, par defaut `.charlotte/second-brain` ;
- adaptation du systeme Origin Labs sans Obsidian :
  - boot : conventions, state of the union, briefing, invariants, handoffs ;
  - work search : keyword search, link traversal depth 1, briefing fallback ;
  - update : analyse, RAS gate, dedupe, write notes, links, MOC equivalents, handoff ;
  - reflect : detection de patterns et propositions d'actions ;
- contrats Pydantic et JSON Schema pour notes, links, search results, boot context, update reports et reflect reports ;
- extensions additives Prisma si necessaires ;
- mirror SQLAlchemy strictement aligne ;
- check anti-drift Phase 07 ;
- migration douce depuis les fichiers et atoms Second Brain Phase 01 ;
- service local fichier + index DB ;
- knowledge atoms V1 issus des sources Phase 01 a Phase 06 ;
- note index et link graph local ;
- equivalents MOC locaux ;
- handoffs locaux courts et ephemeres ;
- search/retrieval pour Context Broker ;
- workflow action `second_brain_update` executable ;
- mode `reflect` executable via `second_brain_update` avec `update_kind=reflect` ;
- workflow action `context_compression` executable ;
- State Digest par run ;
- role snapshots renforces ;
- Work Session summaries ;
- Discussion summaries ;
- Artifact summaries ;
- Decision summaries si utiles ;
- Context Packs source-aware avec provenance complete ;
- dashboard lab pour Second Brain et Context Compression ;
- API de consultation ;
- events et metrics ;
- tests unitaires, integration, API, dashboard et E2E avec OpenRouter mocke ;
- validation manuelle avec OpenRouter reel via Model Router pour summaries/reflections LLM si applicable.

## Hors Perimetre

Phase 07 ne couvre pas :

- Obsidian ;
- MCP Obsidian ;
- plugin Obsidian ;
- vault Obsidian ;
- synchronisation avec un vault externe ;
- edition manuelle de notes hors service Charlotte ;
- sandbox/prototype avance ;
- migration vers un provider Docker Sandboxes futur ;
- repo exploration complete ;
- GitHub API ;
- commit, push ou PR automation ;
- web research libre ;
- exports finaux complets JSON/Markdown/CSV ;
- Final Report V1 complet et valide ;
- run finalization complete ;
- comparaison avancee entre runs ;
- scoring qualite final automatique ;
- Validation Manager complet ;
- pipeline fixe de compression apres chaque event ;
- stockage du run complet dans le Second Brain ;
- remplacement de PostgreSQL par le Second Brain.

La phase peut declarer des hooks utiles aux phases suivantes, mais elle ne doit pas implementer sandbox/prototypes, repo/GitHub automation, exports finaux complets ou comparaison avancee.

## Pre-Requis Et Dependances Phase 06

Phase 07 depend de :

- `bootstrap_observable_run` conserve comme smoke technique ;
- `goal_control_plane_run` comme graph principal ;
- LangGraph comme moteur central d'orchestration ;
- Goal Engine ;
- Run Coordinator ;
- triggers et workflow actions idempotents ;
- dispatcher idempotent ;
- Work Sessions Product, CTO, Review et Marketing ;
- Product Supervisor actif ;
- CTO Supervisor actif ;
- Marketing Supervisor actif ;
- Review Supervisor enrichi ;
- Project Director arbitration ;
- Discussion Manager simple ;
- Artifact Manager ;
- artifacts Phase 04 versionnes ;
- artifacts V1 Phase 06 versionnes ou gaps explicites ;
- Decision Log enrichi ;
- Review Reports ;
- Discussion Summaries ;
- Arbitration Results ;
- Artifact Revision Requests ;
- Final Report readiness ;
- role snapshots Product, CTO, Marketing, Review et Project Director ;
- Agent Registry ;
- Model Router ;
- OpenRouter comme provider reel ;
- Event Store append-only ;
- Prisma canonique ;
- SQLAlchemy mirror ;
- dashboard Agents, Sessions, Reports, Goals, Artifacts, Reviews, Discussions, Decisions et Timeline.

Contraintes heritees :

- Prisma reste la source canonique du schema et des migrations ;
- SQLAlchemy reste un mirror applicatif strictement aligne ;
- PostgreSQL reste la verite operationnelle runtime ;
- les agents et services LLM passent par Model Router ;
- OpenRouter est utilise avec de vrais appels en validation manuelle ;
- le Control Plane ne decide pas du fond produit, tech ou marketing ;
- les updates Second Brain sont declenchees par goals, triggers et workflow actions ;
- la compression de contexte est declenchee par goals, triggers et workflow actions ;
- le Second Brain reste un dossier/fichier gere par Charlotte, pas un vault Obsidian ;
- le dashboard reste un cockpit lab, pas une landing page.

## Livrables

Schema et persistence :

- `apps/dashboard/prisma/schema.prisma` etendu si necessaire ;
- migration Prisma Phase 07 additive ;
- `apps/orchestrator/charlotte/persistence/models.py` etendu ;
- repositories Second Brain et context compression ;
- `scripts/check_phase07_schema_alignment.py` ;
- tests de schema alignment Phase 07.

Second Brain local :

- `apps/orchestrator/charlotte/second_brain/store.py` enrichi ;
- `apps/orchestrator/charlotte/second_brain/adapter.py` remplace ou adapte sans Obsidian ;
- `apps/orchestrator/charlotte/second_brain/atoms.py` enrichi ;
- `apps/orchestrator/charlotte/second_brain/notes.py` ;
- `apps/orchestrator/charlotte/second_brain/index.py` ;
- `apps/orchestrator/charlotte/second_brain/search.py` ;
- `apps/orchestrator/charlotte/second_brain/links.py` ;
- `apps/orchestrator/charlotte/second_brain/mocs.py` ;
- `apps/orchestrator/charlotte/second_brain/boot.py` ;
- `apps/orchestrator/charlotte/second_brain/update_pipeline.py` ;
- `apps/orchestrator/charlotte/second_brain/reflect.py` ;
- `apps/orchestrator/charlotte/second_brain/handoffs.py` ;
- `apps/orchestrator/charlotte/second_brain/idempotency.py`.

Context Compression :

- `apps/orchestrator/charlotte/context/compressor.py` complet ;
- `apps/orchestrator/charlotte/context/state_digest.py` ;
- `apps/orchestrator/charlotte/context/role_snapshots.py` enrichi ;
- `apps/orchestrator/charlotte/context/session_summaries.py` ;
- `apps/orchestrator/charlotte/context/discussion_summaries.py` ;
- `apps/orchestrator/charlotte/context/artifact_summaries.py` ;
- `apps/orchestrator/charlotte/context/source_packs.py` ;
- `apps/orchestrator/charlotte/context/retrieval.py` enrichi.

Contrats et schemas :

- `packages/shared-schemas/json-schema/knowledge_atom.schema.json` mis a jour ;
- `packages/shared-schemas/json-schema/second_brain_note.schema.json` ;
- `packages/shared-schemas/json-schema/second_brain_link.schema.json` ;
- `packages/shared-schemas/json-schema/second_brain_update_report.schema.json` ;
- `packages/shared-schemas/json-schema/second_brain_boot_context.schema.json` ;
- `packages/shared-schemas/json-schema/second_brain_search_result.schema.json` ;
- `packages/shared-schemas/json-schema/second_brain_reflect_report.schema.json` ;
- `packages/shared-schemas/json-schema/state_digest.schema.json` ;
- `packages/shared-schemas/json-schema/context_compression_report.schema.json` ;
- `packages/shared-schemas/json-schema/work_session_summary.schema.json` ;
- `packages/shared-schemas/json-schema/artifact_summary.schema.json` ;
- `packages/shared-schemas/json-schema/context_pack.schema.json` mis a jour si necessaire.

Prompts :

- `packages/prompts/second_brain/update.md` ;
- `packages/prompts/second_brain/reflect.md` ;
- `packages/prompts/second_brain/dedupe.md` si LLM retenu ;
- `packages/prompts/context/compress_state_digest.md` ;
- `packages/prompts/context/compress_role_snapshot.md` ;
- `packages/prompts/context/summarize_work_session.md` ;
- `packages/prompts/context/summarize_discussion.md` ;
- `packages/prompts/context/summarize_artifact.md`.

Config :

- `packages/config/models.yaml` enrichi avec `context_compressor` et `second_brain_reflector` si necessaire ;
- `packages/config/agents.yaml` enrichi avec roles internes non agents de fond si necessaire ;
- `packages/config/triggers.yaml` enrichi ;
- `packages/config/goals.yaml` enrichi si de nouveaux validation criteria sont necessaires ;
- `packages/config/observability.yaml` enrichi ;
- `packages/config/dashboard.yaml` enrichi ;
- `packages/config/autonomy.yaml` confirme sans actions dangereuses.

API :

- `GET /runs/{run_id}/second-brain` ;
- `GET /runs/{run_id}/second-brain/atoms` ;
- `GET /runs/{run_id}/second-brain/updates` ;
- `GET /runs/{run_id}/second-brain/notes` ;
- `GET /runs/{run_id}/second-brain/notes/{note_id}` ;
- `GET /runs/{run_id}/second-brain/search` ;
- `GET /runs/{run_id}/second-brain/reflect` ;
- `GET /runs/{run_id}/context/state-digest` ;
- `GET /runs/{run_id}/context/role-snapshots` ;
- `GET /runs/{run_id}/context/compressions` ;
- `GET /runs/{run_id}/context/summaries` ;
- endpoints internes proteges pour demander update ou compression si necessaire.

Dashboard :

- enrichissement de `/runs/[runId]` avec etat digest et Second Brain summary ;
- enrichissement de `/runs/[runId]/timeline` avec events Second Brain et compression ;
- enrichissement de `/runs/[runId]/agents` avec couts des summaries LLM si applicables ;
- enrichissement de `/runs/[runId]/artifacts` avec summaries et candidate atoms ;
- enrichissement de `/runs/[runId]/discussions` avec summaries compresses ;
- page ou section `/runs/[runId]/second-brain` si le routing existant le permet ;
- page ou section `/runs/[runId]/context` si le routing existant le permet ;
- composants `apps/dashboard/components/second-brain/` ;
- composants `apps/dashboard/components/context-compression/`.

Documentation :

- `docs/implementation/phase-07-e2e.md` ;
- mise a jour de `docs/implementation/local_dev.md` si les commandes changent ;
- documentation courte du format local `.charlotte/second-brain`.

## Plan D'Implementation

1. Auditer l'etat Phase 06 :
   - verifier que `bootstrap_observable_run` passe encore ;
   - verifier que `goal_control_plane_run` reste le graph principal ;
   - verifier que les artifacts V1 Phase 06 existent ou ont des gaps explicites ;
   - verifier que Review Reports, Discussion Summaries, Arbitration Results et Decision Log enrichi sont persistants ;
   - verifier que les role snapshots existent ;
   - verifier que les candidate atoms Second Brain des reports sont disponibles ;
   - verifier que `schema:check` Phase 06 passe.

2. Auditer le smoke Second Brain Phase 01 :
   - identifier les fichiers existants sous `.charlotte/second-brain` ;
   - identifier les lignes `knowledge_atoms` existantes ;
   - identifier les lignes `second_brain_updates` existantes ;
   - conserver les donnees existantes ;
   - preparer une migration douce vers le store V1 ;
   - ne pas supprimer les atoms Phase 01.

3. Definir le store local Charlotte :
   - racine configurable `SECOND_BRAIN_STORE_PATH=.charlotte/second-brain` ;
   - sous-dossiers `system/`, `notes/`, `mocs/`, `handoffs/`, `reflect/`, `index/` ;
   - sous-dossiers notes recommandes `decisions/`, `invariants/`, `brainstorms/`, `gotchas/`, `patterns/`, `runs/`, `agents/` ;
   - fichiers systeme `system/conventions.md`, `system/state-of-the-union.md`, `system/briefing.md`, `system/invariants.md` ;
   - caches lisibles `index/notes.json` et `index/links.json`, non sources canoniques.

4. Clarifier les responsabilites du store :
   - les fichiers markdown sont la representation durable lisible ;
   - PostgreSQL indexe notes, links, hashes et updates ;
   - PostgreSQL reste la source operationnelle pour les runs ;
   - le Second Brain ne stocke pas tout l'event log ;
   - le Second Brain ne remplace pas artifacts, decisions, context packs ou events ;
   - le Second Brain ne peut jamais ecraser une decision validee du run courant ;
   - l'ecriture fichier utilise temp file puis rename atomique ;
   - l'index DB trace les statuts `pending`, `written`, `indexed` et `failed` ;
   - `rebuild_index` reconcilie les fichiers locaux et PostgreSQL apres crash ou echec partiel ;
   - un test de recuperation couvre fichier ecrit sans index DB et index DB sans fichier final.

5. Adapter les concepts Origin Labs :
   - `Conventions.md` devient `system/conventions.md` local ;
   - `Actuellement.md` devient `system/state-of-the-union.md` local ;
   - Agent Briefing devient `system/briefing.md` local ou note `AGT` dediee ;
   - Invariants devient `system/invariants.md` local ou notes `INV` validees ;
   - MOCs deviennent notes locales sous `mocs/` et index DB ;
   - wiki-links deviennent liens locaux normalises entre note keys ;
   - handoffs restent ephemeres sous `handoffs/` ;
   - reflect log devient `reflect/reflect-log.md` et table/index DB ;
   - aucune API Obsidian n'est appelee.

6. Etendre Prisma de facon additive :
   - conserver `knowledge_atoms` et `second_brain_updates` ;
   - ajouter `second_brain_notes` si l'index DB n'existe pas ;
   - ajouter `second_brain_links` si les liens ne peuvent pas etre representes proprement ;
   - ajouter `state_digests` ou equivalent si le State Digest ne peut pas etre stocke correctement ailleurs ;
   - ajouter champs de dedupe, source hash, file path et causalite si absents ;
   - ne renommer ni supprimer aucun champ Phase 01 a Phase 06.

7. Generer la migration Prisma Phase 07 :
   - migration additive uniquement ;
   - aucune perte de donnees ;
   - index sur `run_id`, `note_key`, `note_type`, `status`, `content_hash`, `created_at` ;
   - index sur `source_note_id`, `target_note_id`, `link_type` ;
   - index sur `workflow_action_id`, `dedupe_key`, `source_hash` ;
   - contraintes d'unicite compatibles avec les relances idempotentes.

8. Etendre SQLAlchemy :
   - mirror strict du schema Prisma ;
   - relations utiles vers run, goal, trigger, workflow action, context pack, agent session, artifact version, decision, discussion et knowledge atom ;
   - aucune divergence volontaire non documentee ;
   - repositories alignes avec les noms Prisma.

9. Mettre a jour le check anti-drift :
   - creer `scripts/check_phase07_schema_alignment.py` ;
   - couvrir toutes les tables Phase 01 a Phase 07 ;
   - verifier colonnes minimales et enums critiques si faisable ;
   - echouer si Prisma et SQLAlchemy divergent.

10. Definir les knowledge atoms V1 :
    - types `DEC`, `INV`, `BRN`, `GOT`, `PAT`, `RUN`, `AGT` ;
    - statuts `candidate`, `accepted`, `written`, `duplicate`, `skipped`, `superseded`, `rejected`, `failed` ;
    - champs obligatoires `atom_key`, `atom_type`, `title`, `summary`, `status`, `source_refs`, `source_hash`, `dedupe_key`, `contract_version` ;
    - liens vers artifacts, decisions et goals ;
    - confiance nullable, jamais utilisee comme validation de fond.

11. Definir les notes locales :
    - types `decision`, `invariant`, `brainstorm`, `gotcha`, `pattern`, `run_summary`, `agent_playbook`, `moc`, `handoff`, `system` ;
    - contrat `SecondBrainNote` avec `note_key`, `note_type`, `title`, `status`, `file_path`, `frontmatter`, `content_markdown`, `summary`, `tags`, `source_atom_ids`, `source_refs`, `content_hash`, `linked_moc_keys` ;
    - renderer markdown avec frontmatter YAML simple, H1, sections `Sources` et `Links` ;
    - liens locaux au format stable `[[note_key]]`.

12. Implementer `SecondBrainStore` V1 :
    - `boot` ;
    - `search` ;
    - `get_note` ;
    - `write_note` ;
    - `update_note` ;
    - `write_links` ;
    - `update_moc` ;
    - `write_handoff` ;
    - `reflect` ;
    - `rebuild_index` ;
    - `verify_store`.

13. Implementer le boot context :
    - lire conventions, state of the union, briefing, invariants et derniers handoffs pertinents ;
    - produire un `SecondBrainBootContext` borne ;
    - persister ou tracer le boot si utilise dans un Context Pack ;
    - ne jamais injecter tout le Second Brain.

14. Implementer la recherche Second Brain :
    - keyword search sur titre, summary, tags et contenu indexe ;
    - filtrage par type, status, run source et tags ;
    - traversal de liens depth 1 ;
    - max reads configurable ;
    - briefing fallback si resultats insuffisants ;
    - ranking par pertinence, recence, statut et lien aux sources du run ;
    - resultats avec source refs et content hashes ;
    - aucun acces libre a des dossiers hors `SECOND_BRAIN_STORE_PATH`.

15. Implementer `SecondBrainRetrieval` pour le Context Broker :
    - recevoir goal, agent role, task et source refs ;
    - retourner seulement les notes utiles ;
    - prioriser decisions validees du run courant avant Second Brain ;
    - marquer les notes potentiellement obsoletes ;
    - exclure notes supersedees sauf demande explicite ;
    - tracer les notes injectees dans `context_packs.input_sources`.

16. Definir le RAS gate :
    - pas de note pour chaque micro-evenement ;
    - accepter seulement les informations utiles pour des sessions futures ;
    - accepter decisions structurantes, invariants candidats, patterns reutilisables, gotchas importants et resumes significatifs ;
    - skipper typos, style fixes, repetitions et outputs deja documentes.

17. Implementer la deduplication :
    - duplicate exact par content hash ;
    - duplicate logique par atom type, normalized title, linked decisions et linked artifacts ;
    - rapport `duplicate`, `merge_candidate` ou `new_note` ;
    - Phase 07 peut commencer par keyword/hash, sans vector store obligatoire ;
    - ne jamais fusionner silencieusement une decision de fond.

18. Implementer le pipeline `second_brain_update` :
    - entree : workflow action, goal, sources et Context Pack ;
    - collecter candidates atoms depuis reports, reviews, discussions, arbitrations, decisions, artifacts et final report readiness ;
    - appliquer RAS gate et dedupe ;
    - creer ou mettre a jour notes locales ;
    - creer links bidirectionnels ;
    - mettre a jour MOC equivalents ;
    - mettre a jour State of the Union si necessaire ;
    - creer handoff court si la session est significative ;
    - persister `second_brain_updates` ;
    - ecrire events et metrics ;
    - skip observable si rien ne passe le RAS gate.

19. Definir les MOC equivalents Charlotte :
    - `mocs/architecture.md` ;
    - `mocs/product-decisions.md` ;
    - `mocs/agent-orchestration.md` ;
    - `mocs/sandbox.md` ;
    - `mocs/context-management.md` ;
    - `mocs/repo-invariants.md` ;
    - `mocs/metrics-observability.md` ;
    - `mocs/runs.md` ;
    - `mocs/handoffs.md`.

20. Implementer handoffs et reflect :
    - handoff court dans `handoffs/`, 5 a 10 lignes max ;
    - contenu fait, en suspens, signal et lien au handoff precedent ;
    - handoffs indexes en DB mais jamais source de verite de fond ;
    - reflect borne depuis le dernier reflect ;
    - detection de clusters de gotchas, invariants candidats, contradictions, notes orphelines, notes obsoletes et handoffs stale ;
    - reflect produit des actions proposees, pas de modifications dangereuses.

21. Brancher `second_brain_update` aux triggers :
    - `work_session_completed` avec candidates utiles ;
    - `decision_validated` ;
    - `decision_superseded` ;
    - `artifact_version_created` avec `second_brain_candidates` ;
    - `review_report_created` avec patterns ou gotchas ;
    - `discussion_completed` avec decisions ou contradictions ;
    - `arbitration_completed` ;
    - `final_report_readiness_created` ;
    - trigger manuel ou interne `second_brain_update_requested` ;
    - reflect est demande avec le meme workflow action type et `update_kind=reflect`, pas avec un nouveau type `second_brain_reflect`.

22. Definir l'idempotence Second Brain :
    - `workflow_action_id` reste une causalite, pas la base de l'idempotence semantique ;
    - dedupe key semantique par `run_id`, `update_kind`, `source_hash`, `atom_type`, `contract_version` ;
    - relance via une nouvelle workflow action mais memes sources = skip idempotent observable ;
    - note key stable derivee du type et du titre normalise ;
    - relance identique = update skipped observable ;
    - source modifiee = nouvelle update ou revision de note selon type ;
    - decision superseded = note mise a jour avec lien de supersession ;
    - reflect identique = report skipped observable.

23. Definir le State Digest V1 :
    - digest courant par run ;
    - remplace ou supersede le digest precedent ;
    - pas un journal infini ;
    - contient current goal, current phase, key decisions, active blockers, open questions, current artifacts, current discussions, current reviews, current Second Brain signals, next expected actions et deprecated context.

24. Implementer `StateDigestService` :
    - lire decisions validees, artifacts courants, goals actifs, blockers, reviews, discussions, role snapshots et notes Second Brain pertinentes ;
    - produire un digest compact ;
    - supersede le precedent ;
    - maintenir `is_current`, `supersedes_id`, `superseded_at`, `source_hash` et `contract_version` ;
    - garantir un seul digest courant par run et digest type ;
    - persister source refs et source hash ;
    - ecrire `state_digest_created` ou `state_digest_superseded`.

25. Renforcer les role snapshots :
    - snapshots par role Product, CTO, Marketing, Review, Project Director et Control Plane si utile ;
    - chaque snapshot contient decisions, contraintes, open questions, blockers, artifacts et stale context ;
    - chaque snapshot supersede le precedent ;
    - chaque snapshot porte `is_current`, `supersedes_snapshot_id`, `superseded_at`, `source_hash` et `contract_version` ;
    - garantir un seul snapshot courant par run et role ;
    - source refs obligatoires.

26. Implementer les summaries :
    - Work Session summary compact pour chaque session significative ;
    - Discussion summary avec agreements, disagreements, arbitration required et artifact revision recommended ;
    - Artifact summary avec version courante, status, readiness, gaps, source refs et decisions referenced ;
    - Decision summary depuis Decision Log enrichi ;
    - idempotence par source id, source hash et contract version.

27. Implementer `ContextCompressor` :
    - entree : workflow action `context_compression` ;
    - modes `state_digest`, `role_snapshot`, `work_session_summary`, `discussion_summary`, `artifact_summary`, `run_checkpoint` ;
    - choisir mode depuis payload ;
    - resoudre sources minimales ;
    - calculer source hash ;
    - skip si digest/snapshot/summary deja courant ;
    - utiliser Model Router si LLM necessaire ;
    - permettre resume deterministe quand les sources sont deja structurees ;
    - ecrire compression report.

28. Utiliser OpenRouter via Model Router :
    - roles `context_compressor` et `second_brain_reflector` si retenus ;
    - aucun appel direct au client OpenRouter ;
    - model calls lies a agent session ou service session selon modele existant ;
    - prompts stricts, courts et source-bound ;
    - outputs JSON valides par Pydantic ;
    - tests avec OpenRouter mocke ;
    - validation manuelle avec OpenRouter reel via Model Router.

29. Brancher la compression aux triggers :
    - `work_session_completed` peut demander `work_session_summary` ;
    - `discussion_completed` peut demander `discussion_summary` ;
    - `artifact_version_created` peut demander `artifact_summary` ;
    - `decision_validated` peut demander `state_digest` et role snapshots impactes ;
    - `second_brain_update_created` peut demander `state_digest` si signal important ;
    - `context_budget_pressure` peut demander compression ;
    - `context_compression_requested` peut etre manuel ou interne.

30. Garantir que la compression n'est pas une pipeline fixe :
    - aucun hook automatique inconditionnel apres chaque event ;
    - le Run Coordinator cree des workflow actions selon config, budget et besoins ;
    - les triggers sont deduplicables ;
    - chaque compression a une raison operationnelle ;
    - chaque skip est visible.

31. Etendre le Context Broker :
    - lire State Digest courant, role snapshot courant, summaries pertinentes et artifacts summaries ;
    - lire Second Brain uniquement si pertinent ;
    - prioriser decisions validees du run courant, artifacts valides, supervisor rollups, role snapshots, State Digest, events recents, Second Brain puis historiques ;
    - tracer toutes les sources ;
    - marquer deprecated context.

32. Definir les Context Packs source-aware :
    - chaque source a `source_type`, `source_id`, `version`, `hash`, `status`, `priority` ;
    - inclure `excluded_sources` si une source est ignoree pour obsolescence ;
    - inclure `stale_context_warnings` ;
    - separer `second_brain_refs` des decisions runtime ;
    - inclure `compression_refs` pour digests et summaries ;
    - ne jamais injecter tout l'event log.

33. Etendre LangGraph et le dispatcher :
    - conserver `bootstrap_observable_run` ;
    - conserver `goal_control_plane_run` ;
    - ajouter nodes ou sous-graphes pour `context_compression` et `second_brain_update` ;
    - executer reflect comme mode interne de `second_brain_update` avec `update_kind=reflect` ;
    - executer via workflow actions ;
    - borner les iterations ;
    - arreter ou skipper avec stop reason explicite si les sources manquent ;
    - refuser actions non supportees ;
    - ne pas bloquer un run productif sur une erreur non critique de Second Brain sauf corruption du store.

34. Ajouter les events Phase 07 :
    - `second_brain_boot_context_created` ;
    - `second_brain_search_executed` ;
    - `knowledge_atom_candidate_created` ;
    - `knowledge_atom_accepted` ;
    - `knowledge_atom_skipped` ;
    - `second_brain_update_requested` ;
    - `second_brain_update_started` ;
    - `second_brain_update_completed` ;
    - `second_brain_update_skipped` ;
    - `second_brain_update_failed` ;
    - `second_brain_note_written` ;
    - `second_brain_note_updated` ;
    - `second_brain_link_created` ;
    - `second_brain_moc_updated` ;
    - `second_brain_reflect_started` ;
    - `second_brain_reflect_completed` ;
    - `second_brain_reflect_skipped` ;
    - `second_brain_reflect_failed` ;
    - `context_compression_requested` ;
    - `context_compression_started` ;
    - `context_compression_completed` ;
    - `context_compression_skipped` ;
    - `context_compression_failed` ;
    - `state_digest_created` ;
    - `state_digest_superseded` ;
    - `role_snapshot_superseded` ;
    - `work_session_summary_created` ;
    - `discussion_summary_created` ;
    - `artifact_summary_created`.

35. Renforcer la causalite Event Store :
    - chaque event Phase 07 porte les IDs disponibles ;
    - inclure `run_id`, `goal_id`, `trigger_id`, `workflow_action_id`, `work_session_id`, `agent_session_id`, `context_pack_id`, `model_call_id`, `artifact_id`, `artifact_version_id`, `discussion_id`, `decision_ids`, `knowledge_atom_ids`, `second_brain_update_id`, `second_brain_note_id`, `state_digest_id`, `role_snapshot_id`, `source_refs`, `source_hash`.

36. Etendre les metrics :
    - knowledge atoms candidats et ecrits ;
    - updates skipped par RAS et dedupe ;
    - notes ecrites et mises a jour ;
    - links crees ;
    - MOCs mis a jour ;
    - searches Second Brain ;
    - search hit rate ;
    - compressions par type ;
    - compression skips ;
    - token reduction estimee ;
    - cout context compressor ;
    - cout Second Brain reflect ;
    - stale notes detectees ;
    - orphan notes detectees.

37. Etendre FastAPI :
    - endpoints Second Brain en lecture ;
    - endpoints Context Compression en lecture ;
    - endpoint search avec pagination et filtres ;
    - agregats dans run overview ;
    - mutations internes ou protegees par flag si necessaires ;
    - aucun endpoint public ne modifie directement une note locale sans workflow action.

38. Etendre le dashboard :
    - afficher etat du store local et path configure sans exposer secrets ;
    - afficher atoms par type et status ;
    - afficher updates et skips RAS/dedupe ;
    - afficher notes, links et MOCs ;
    - afficher reflect reports ;
    - afficher State Digest courant ;
    - afficher role snapshots et supersession ;
    - afficher compression reports ;
    - afficher sources des Context Packs ;
    - lier Second Brain et compression a timeline, goals, artifacts, discussions et decisions ;
    - rester cockpit lab, sans landing page.

39. Ajouter tests unitaires Second Brain :
    - store path resolve ;
    - boot context borne ;
    - search keyword ;
    - link traversal depth 1 ;
    - briefing fallback ;
    - RAS gate accepte/refuse ;
    - dedupe exact ;
    - dedupe logique simple ;
    - note renderer ;
    - MOC update idempotent ;
    - handoff numbering ;
    - reflect pattern detection ;
    - verify store detecte lien casse ;
    - no Obsidian dependency.

40. Ajouter tests unitaires Context Compression :
    - State Digest contract valide/invalide ;
    - role snapshot supersession ;
    - Work Session summary ;
    - Discussion summary ;
    - Artifact summary ;
    - source hash stable ;
    - compression dedupe ;
    - source-aware Context Pack ;
    - deprecated context warning ;
    - Second Brain ne priorise pas au-dessus d'une decision validee.

41. Ajouter tests integration :
    - migration Phase 07 apres Phase 06 ;
    - SQLAlchemy aligne avec Prisma ;
    - `schema:check` Phase 07 ;
    - migration smoke Second Brain Phase 01 vers V1 ;
    - `second_brain_update` depuis artifact V1 ;
    - `second_brain_update` depuis decision validee ;
    - `second_brain_update` skipped par RAS ;
    - `second_brain_update` skipped par dedupe ;
    - `context_compression` produit State Digest ;
    - `context_compression` supersede role snapshot ;
    - Context Broker consomme digest et Second Brain retrieval ;
    - events portent causalite complete.

42. Ajouter tests API et dashboard :
    - endpoints Second Brain et Context Compression ;
    - run sans Second Brain retourne listes vides propres ;
    - store absent retourne warning propre si feature desactivee ;
    - Second Brain overview rend sans crash ;
    - atoms, notes, links, updates et skips visibles ;
    - State Digest, role snapshots et compression reports visibles ;
    - source refs longues ne cassent pas le layout ;
    - erreurs store visibles.

43. Ajouter test E2E avec OpenRouter mocke :
    - creer un run `goal_control_plane` ;
    - produire ou seed Product/CTO/Marketing/Review reports ;
    - produire artifacts V1 Phase 06 ;
    - produire decisions et arbitration ;
    - declencher `context_compression` ;
    - verifier State Digest, role snapshots et summaries ;
    - declencher `second_brain_update` ;
    - verifier atoms, notes, links, MOCs et handoff ;
    - relancer les memes actions et verifier skips idempotents ;
    - construire un Context Pack qui recupere digest + Second Brain pertinent ;
    - verifier dashboard.

44. Realiser la validation manuelle avec OpenRouter reel via Model Router :
    - demarrer PostgreSQL/Redis ;
    - appliquer migrations ;
    - executer `schema:check` ;
    - lancer orchestrator, worker et dashboard ;
    - creer un run ou utiliser un fixture Phase 06 realiste ;
    - declencher une compression ;
    - verifier au moins un model call OpenRouter reel via `context_compressor` si LLM utilise ;
    - declencher une update Second Brain ;
    - verifier notes locales sous `.charlotte/second-brain` ;
    - verifier index DB ;
    - verifier dashboard ;
    - relancer une action identique et verifier le skip idempotent.

## Modele De Donnees Concerne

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
- `metrics_snapshots` ;
- `knowledge_atoms` ;
- `second_brain_updates`.

Extensions recommandees si absentes :

- `knowledge_atoms.atom_key` ;
- `knowledge_atoms.dedupe_key` ;
- `knowledge_atoms.source_hash` ;
- `knowledge_atoms.note_id` nullable ;
- `knowledge_atoms.confidence` nullable ;
- `knowledge_atoms.linked_goals` JSONB ;
- `knowledge_atoms.linked_artifacts` JSONB ;
- `knowledge_atoms.linked_decisions` JSONB ;
- `knowledge_atoms.source_refs` JSONB ;
- `knowledge_atoms.contract_version` ;
- `second_brain_updates.workflow_action_id` nullable ;
- `second_brain_updates.trigger_id` nullable ;
- `second_brain_updates.context_pack_id` nullable ;
- `second_brain_updates.update_kind` ;
- `second_brain_updates.dedupe_key` ;
- `second_brain_updates.source_hash` ;
- `second_brain_updates.ras_result` JSONB ;
- `second_brain_updates.dedupe_report` JSONB ;
- `second_brain_updates.write_report` JSONB ;
- `second_brain_updates.created_notes` JSONB ;
- `second_brain_updates.updated_notes` JSONB ;
- `second_brain_updates.created_links` JSONB ;
- `second_brain_updates.updated_mocs` JSONB ;
- `second_brain_updates.warnings` JSONB ;
- `second_brain_updates.started_at` nullable ;
- `second_brain_updates.ended_at` nullable.

Nouvelles tables possibles :

- `second_brain_notes` ;
- `second_brain_links` ;
- `state_digests` ou equivalent.

Champs requis pour `second_brain_notes` si la table est ajoutee :

- `write_status` avec valeurs `pending`, `written`, `indexed`, `failed` ;
- `file_path` relatif a `SECOND_BRAIN_STORE_PATH` ;
- `content_hash` ;
- `last_indexed_at` ;
- `last_verified_at` ;
- `recovery_error` nullable.

Champs requis pour `state_digests` si la table est ajoutee :

- `is_current` ;
- `supersedes_digest_id` nullable ;
- `superseded_at` nullable ;
- `source_hash` ;
- `contract_version`.

Champs requis pour `role_snapshots` si absents :

- `is_current` ;
- `supersedes_snapshot_id` nullable ;
- `superseded_at` nullable ;
- `source_hash` ;
- `contract_version`.

Contraintes d'idempotence recommandees :

- unicite `second_brain_notes.note_key` ;
- unicite logique `second_brain_links(source_note_id, target_note_key, link_type)` ;
- unicite logique `second_brain_updates(run_id, update_kind, dedupe_key)` quand non null ;
- unicite logique `knowledge_atoms(run_id, atom_type, dedupe_key)` quand non null ;
- un seul State Digest courant par `run_id + digest_type` ;
- un seul role snapshot courant par `run_id + role` ;
- supersession explicite pour snapshots et digests.

Prisma reste canonique. SQLAlchemy doit suivre Prisma et ne doit pas ajouter un schema divergent pour faciliter l'orchestrator.

## Second Brain Local

Le Second Brain Phase 07 est un service local gere par Charlotte.

Il peut :

- stocker des connaissances stables ;
- indexer des notes locales ;
- relier des notes ;
- construire des MOC equivalents ;
- fournir un boot context ;
- fournir de la recherche ciblee ;
- recevoir des candidate atoms ;
- appliquer RAS gate et dedupe ;
- ecrire des handoffs courts ;
- detecter des patterns via reflect ;
- alimenter le Context Broker.

Il ne peut pas :

- remplacer PostgreSQL ;
- remplacer les decisions validees du run courant ;
- remplacer Artifact Manager ;
- remplacer Review/Discussion/Arbitration ;
- ecrire dans Obsidian ;
- dependre d'un MCP ;
- injecter tout son contenu dans un agent ;
- creer ou valider un invariant sans workflow de validation ;
- modifier silencieusement une decision de fond.

Le store local doit rester lisible par un humain, mais l'index DB est necessaire pour le dashboard, la recherche, l'idempotence et la causalite.

## Context Compression

Le Context Compressor Phase 07 est un service applicatif orchestre par LangGraph et le Control Plane.

Il peut :

- produire un State Digest ;
- supersede les role snapshots ;
- resumer une Work Session ;
- resumer une discussion ;
- resumer un artifact courant ;
- reduire le bruit avant une prochaine action agentique ;
- preparer des Context Packs source-aware ;
- utiliser OpenRouter via Model Router quand un resume LLM est necessaire.

Il ne peut pas :

- modifier une decision de fond ;
- valider le run final ;
- masquer une contradiction ;
- supprimer l'historique PostgreSQL ;
- remplacer les artifacts ;
- compresser automatiquement tout apres chaque event ;
- produire un digest sans sources tracees.

Le State Digest et les role snapshots sont des etats courants remplaces par supersession. Les details historiques restent dans PostgreSQL, les artifacts, discussions, reviews et events.

## LangGraph Et Orchestration

LangGraph reste le moteur central.

Le graph principal reste `goal_control_plane_run`.

Phase 07 ajoute des nodes ou sous-graphes pour :

- resoudre une demande de compression ;
- produire un State Digest ;
- produire ou supersede un role snapshot ;
- resumer une Work Session ;
- resumer une discussion ;
- resumer un artifact ;
- resoudre des candidate atoms ;
- executer une update Second Brain ;
- executer une reflect Second Brain ;
- reconstruire ou verifier l'index local si necessaire.

Contraintes :

- aucune pipeline fixe ;
- les nodes reagissent a goals, triggers et workflow actions ;
- les actions sont idempotentes ;
- les boucles sont bornees ;
- toute pause ou erreur a un stop reason explicite ;
- `bootstrap_observable_run` reste executable.

## Tests Et Verifications

Tests automatises minimum :

- migration Prisma Phase 07 sur DB Phase 06 ;
- SQLAlchemy aligne avec Prisma ;
- `schema:check` Phase 07 ;
- aucun import ou appel Obsidian requis ;
- store local cree les dossiers attendus ;
- ecriture fichier + index DB recupere proprement apres echec partiel ;
- boot context borne ;
- search keyword fonctionne ;
- graph traversal depth 1 fonctionne ;
- briefing fallback fonctionne ;
- RAS gate skippe les micro-evenements ;
- dedupe exact fonctionne ;
- dedupe logique simple fonctionne ;
- note write idempotent ;
- MOC update idempotent ;
- handoff cree et indexe ;
- reflect detecte patterns ;
- `second_brain_update` via workflow action ;
- `second_brain_update` relance identique skippe ;
- State Digest cree et supersede ;
- role snapshots supersedes ;
- Work Session summary cree ;
- Discussion summary cree ;
- Artifact summary cree ;
- Context Broker priorise decisions runtime avant Second Brain ;
- Context Pack trace digest, snapshots, summaries et notes ;
- Model Router est le seul chemin vers OpenRouter ;
- events portent causalite complete ;
- dashboard Second Brain rend sans crash ;
- dashboard Context Compression rend sans crash.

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
  -d '{"title":"Phase 07 Second Brain Context Smoke","mode":"goal_control_plane","initial_prompt":"Creer un mini-SaaS qui aide les etudiants a transformer leurs cours en fiches de revision, quiz et plans de revision."}'
```

Verifications DB attendues :

- un run `goal_control_plane` existe ;
- les sources Phase 06 existent ou sont seedees ;
- une workflow action `context_compression` existe ;
- un State Digest courant existe ;
- des role snapshots sont supersedes ;
- au moins un summary de Work Session, discussion ou artifact existe ;
- une workflow action `second_brain_update` existe ;
- des knowledge atoms sont candidats puis ecrits ou skipped ;
- des notes locales sont indexees ;
- les links et MOCs sont indexes ;
- les events retracent la chaine causale ;
- les model calls OpenRouter reels passent par Model Router si LLM utilise ;
- relancer les memes actions produit des skips idempotents.

Verifications fichiers attendues :

- le dossier `.charlotte/second-brain` existe ;
- les sous-dossiers system, notes, mocs, handoffs et index existent ;
- les notes ecrites correspondent a l'index DB ;
- aucun fichier n'est ecrit dans un vault Obsidian ;
- aucun chemin hors `SECOND_BRAIN_STORE_PATH` n'est modifie.

Verifications dashboard attendues :

- Second Brain visible dans le run ;
- atoms visibles par type et status ;
- updates visibles avec RAS/dedupe ;
- notes et links visibles ;
- MOCs visibles ;
- State Digest visible ;
- role snapshots visibles ;
- compression reports visibles ;
- timeline montre triggers, workflow actions, summaries, updates et skips ;
- erreurs et warnings visibles.

## Criteres D'Acceptation

Phase 07 est acceptee si :

- Prisma contient les ajouts Phase 07 necessaires ;
- une migration Phase 07 existe si le schema change ;
- SQLAlchemy est aligne ;
- `schema:check` Phase 07 passe ;
- `bootstrap_observable_run` fonctionne encore ;
- `goal_control_plane_run` reste le graph principal ;
- LangGraph orchestre Second Brain updates et Context Compression ;
- le Second Brain local fonctionne sous `SECOND_BRAIN_STORE_PATH` ;
- aucun Obsidian, MCP Obsidian, plugin Obsidian ou vault Obsidian n'est requis ;
- les knowledge atoms V1 sont structures ;
- RAS gate fonctionne ;
- dedupe fonctionne ;
- notes locales, links, MOCs et handoffs sont ecrits de maniere idempotente ;
- le boot context local fonctionne ;
- search/retrieval fonctionne avec keyword, links depth 1 et briefing fallback ;
- reflect produit un rapport de patterns ;
- les updates Second Brain sont declenchees via goals, triggers et workflow actions ;
- aucune pipeline fixe d'update Second Brain n'est codee ;
- State Digest V1 existe et est remplace/supersede ;
- role snapshots sont renforces et supersedes ;
- Work Session summaries, Discussion summaries et Artifact summaries sont supportes ;
- Context Broker construit des Context Packs source-aware ;
- le Second Brain ne prime jamais sur une decision validee du run courant ;
- OpenRouter reel reste utilise via Model Router en validation manuelle si summaries/reflections utilisent LLM ;
- aucun agent ne bypass le Model Router ;
- events et metrics permettent de comprendre la causalite ;
- API expose Second Brain et Context Compression en lecture ;
- dashboard affiche Second Brain, atoms, notes, updates, digest, snapshots, summaries et compression reports ;
- test E2E avec OpenRouter mocke passe ;
- validation manuelle avec OpenRouter reel via Model Router est documentee et executable ;
- aucun sandbox/prototype, repo/GitHub automation, export final complet ou comparaison avancee n'est introduit.

## Risques Et Arbitrages

Risque : recreer Obsidian dans Charlotte.

Arbitrage : garder seulement les concepts utiles, avec fichiers locaux, index DB et service applicatif. Aucun MCP, plugin ou vault externe.

Risque : le Second Brain contredit le run courant.

Arbitrage : le Context Broker priorise toujours decisions validees, artifacts courants et reports du run avant Second Brain.

Risque : trop ecrire.

Arbitrage : RAS gate strict, dedupe, update reports et skips observables.

Risque : creer une pipeline de compression permanente.

Arbitrage : compression uniquement via triggers/workflow actions avec raison operationnelle et dedupe key.

Risque : summaries LLM inventent du contenu.

Arbitrage : prompts source-bound, source refs obligatoires, validation Pydantic, hypotheses marquees, OpenRouter via Model Router.

Risque : drift Prisma / SQLAlchemy.

Arbitrage : Prisma canonique, SQLAlchemy mirror, check Phase 07 obligatoire.

Risque : State Digest devient un journal infini.

Arbitrage : digest courant remplace/supersede, details conserves dans PostgreSQL et artifacts.

## Preparation Phase 08

Phase 08 pourra s'appuyer sur Phase 07 pour reprendre des travaux plus lourds avec un contexte stable et compressible.

Preparations attendues en fin de Phase 07 :

- Second Brain local V1 operationnel ;
- Context Compressor operationnel ;
- State Digest courant ;
- role snapshots solides ;
- summaries de Work Sessions, discussions et artifacts ;
- Context Packs source-aware ;
- dashboard Second Brain et Context visible ;
- idempotence prouvee ;
- OpenRouter via Model Router prouve pour summaries/reflections si applicable ;
- pas de dependance Obsidian.

Phase 08 pourra couvrir :

- sandbox/prototype plus avance ;
- repo exploration controlee ;
- premiers outils GitHub bornes ;
- exports et metrics plus exploitables ;
- run comparison simple ;
- hardening du dashboard metrics.
