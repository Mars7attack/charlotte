# Guide general d'implementation V1

## Intention

Ce document guide l'execution des 10 phases d'implementation Charlotte V1.

Il est fourni a chaque agent avec son plan de phase individuel et sert de contexte general/handoff pack pour garder une methode commune.

Il ne remplace pas les plans de phase. Il fixe la methode transverse pour conduire chaque tranche avec un cycle systematique :

1. agent implementation ;
2. verification locale ;
3. agent review ;
4. agent fix ;
5. validation humaine et decision de passage.

Le but est de construire la V1 complete du PRD, tranche par tranche, sans prototype abstrait, en gardant le premier objectif dev au centre : prouver une orchestration observable.

Charlotte est aussi un lab d'etude, de decouverte et d'experimentation. Une fonctionnalite n'est pas consideree terminee si elle fonctionne sans etre suivable : chaque lot doit ajouter l'instrumentation necessaire pour comprendre ce qui s'est passe, quand, pourquoi, avec quels inputs, quelles decisions, quels couts et quelles erreurs.

## Sources canoniques avant chaque phase

Avant toute tranche, les agents doivent lire dans cet ordre :

- `Charlotte-PRD.md` pour le scope produit V1, les concepts et les criteres d'acceptation globaux.
- Le plan de phase courant dans `docs/implementation/phase-XX-*.md`.
- Les plans des phases deja livrees, surtout leurs criteres d'acceptation et leurs garde-fous.
- Les notes de preuves, de validation ou d'ecarts deja produites pour les phases precedentes.
- Le code existant et les migrations deja presentes.

Sources techniques canoniques :

- PostgreSQL est la verite runtime.
- `apps/dashboard/prisma/schema.prisma` est la source canonique du schema et des migrations.
- SQLAlchemy est un mirror applicatif strictement aligne.
- Les contrats Pydantic et JSON Schema sont les sources de validation des payloads.
- Les fichiers `packages/config/*.yaml` sont les sources de configuration.
- Les events PostgreSQL et la timeline dashboard sont les sources d'observabilite.

Regle en cas de conflit :

- Le PRD donne la cible produit V1.
- Les plans de phase donnent l'adaptation d'implementation validee.
- Les decisions utilisateur deja integrees priment sur les passages PRD obsoletes.
- Exemple : `LocalSandboxProvider` est le provider actif V1 ; Docker reste futur et compatible interface. Le Second Brain est un store local Charlotte, pas Obsidian.

## Cycle par lot

Chaque phase peut etre decoupee en lots courts. Un lot doit avoir une sortie observable et testable.

### 1. Cadrage

Avant d'implementer :

- relire le plan de phase ;
- definir le lot exact ;
- lister les fichiers autorises en ecriture ;
- lister les migrations et contrats impactes ;
- definir les tests attendus ;
- definir la preuve attendue dans le dashboard, l'API, les events ou les exports ;
- identifier les risques de drift PRD, schema ou orchestration.

Sortie du cadrage :

- scope clair ;
- non-scope clair ;
- commandes de verification prevues ;
- decision explicite si un point PRD doit etre adapte.

### 2. Agent implementation

L'agent implementation realise le lot.

Il doit :

- suivre le plan de phase sans anticiper une phase future ;
- privilegier les patterns deja presents ;
- maintenir LangGraph comme moteur central ;
- a partir de Phase 02, passer par le Goal Engine pour toute transition de goals ; en Phase 01, respecter le bootstrap goal minimal prevu par le plan sans anticiper Phase 02 ;
- passer par le Model Router pour tout appel OpenRouter ;
- ecrire les traces dans PostgreSQL ;
- ajouter l'instrumentation utile : logs structures, events, metrics, model calls, tool calls, sandbox commands, stop reasons et ids de correlation ;
- garder le dashboard comme cockpit lab visible ;
- ajouter les tests proportionnes au risque ;
- documenter les commandes et preuves utiles.

Il ne doit pas :

- bypasser le Model Router ;
- ecrire une pipeline fixe metier a la place du goal-driven ;
- faire diverger SQLAlchemy de Prisma ;
- creer une source de verite runtime hors PostgreSQL ;
- transformer une phase en V2 ;
- ecrire dans un vault Obsidian ;
- exiger Docker Sandboxes pour l'acceptance V1.

### 3. Verification locale

Avant review, l'agent implementation lance les checks legers et pertinents du lot.

Minimum attendu selon le lot :

- format ou lint si configure ;
- tests unitaires ajoutes ou touches ;
- check schema Prisma / SQLAlchemy si le schema change ;
- test d'integration local si API, worker, DB ou LangGraph sont touches ;
- smoke dashboard si une vue est touchee ;
- E2E mocke si le chemin run est touche ;
- validation manuelle OpenRouter reel via Model Router quand la phase le demande.

Toute verification non lancee doit etre justifiee.

### 4. Agent review

L'agent review relit le lot comme un reviewer senior.

L'agent review ne modifie aucun fichier. Il produit uniquement un rapport structure.

Il doit verifier :

- respect du plan de phase ;
- absence de feature future non demandee ;
- schema Prisma canonique et SQLAlchemy aligne ;
- PostgreSQL comme source runtime ;
- LangGraph central ;
- a partir de Phase 02, Goal Engine utilise pour toute transition de goals ; en Phase 01, bootstrap goal minimal conforme au plan ;
- Model Router seul chemin vers OpenRouter ;
- events, metrics et timeline suffisants pour comprendre le lot ;
- logs structures et ids de correlation suffisants pour suivre un run de bout en bout ;
- tests presents au bon niveau ;
- dashboard lisible si impacte ;
- securite des tools, sandbox, GitHub et secrets ;
- absence de regression sur les smokes precedents.

Il doit produire :

- findings classes par severite ;
- fichiers et lignes concernes si possible ;
- risques residuels ;
- tests manquants ;
- verdict : approve, approve avec remarques, ou changes requested.

### 5. Agent fix

L'agent fix applique seulement les corrections issues de la review.

Il doit :

- lire le rapport de review ;
- limiter le scope aux points signales ;
- ne pas refactorer hors besoin ;
- ajouter ou ajuster les tests demandes ;
- relancer les checks pertinents ;
- expliquer ce qui a ete corrige et ce qui reste risque.

Si la review revele un probleme de cadrage majeur, l'agent fix ne doit pas improviser une nouvelle architecture. Il doit demander une decision ou ouvrir une note d'ecart.

### 6. Validation humaine et passage

Une phase ne passe a la suivante que si :

- les criteres d'acceptation du plan de phase sont couverts ;
- les checks locaux attendus passent ou les exceptions sont justifiees ;
- la review est approuvee, avec fixes appliques si requis ;
- les preuves sont disponibles ;
- les deviations PRD sont documentees ;
- le prochain lot ou la prochaine phase a un point d'entree clair.

La validation humaine decide :

- `go` : phase acceptee ;
- `go avec dette explicite` : dette documentee, non bloquante ;
- `fix required` : corrections avant passage ;
- `re-scope` : cadrage a reprendre.

## Responsabilites des agents

### Agent implementation

Responsable de produire le changement.

Responsabilites :

- transformer le plan de phase en code, schema, config, tests et docs ;
- garder le scope strict ;
- creer les migrations via Prisma quand necessaire ;
- maintenir le mirror SQLAlchemy ;
- instrumenter events, model calls, tool calls, metrics et dashboard ;
- fournir une preuve locale ;
- noter les decisions et les limites.

### Agent review

Responsable de proteger la coherence V1.

Responsabilites :

- chercher les bugs, regressions et contradictions ;
- comparer le lot au PRD et au plan de phase ;
- controler les garde-fous non negociables ;
- verifier l'observabilite ;
- verifier la qualite des tests ;
- refuser les bypass ou les raccourcis dangereux.

### Agent fix

Responsable de fermer la review.

Responsabilites :

- corriger les findings ;
- conserver le design existant ;
- relancer les checks utiles ;
- mettre a jour les preuves si necessaire ;
- laisser une trace claire des corrections.

## Definition of Ready

Une phase est prete a demarrer si :

- le plan de phase est lu ;
- les dependances de phase precedente sont livrees ou explicitement acceptees ;
- les fichiers et modules impactes sont identifies ;
- les migrations attendues sont comprises ;
- les contrats Pydantic et JSON Schema impactes sont identifies ;
- les endpoints/API/dashboard impactes sont identifies ;
- les tests attendus sont listes ;
- la validation OpenRouter reelle via Model Router est planifiee si requise ;
- les risques de conflit PRD/plans sont notes ;
- le scope d'ecriture est borne.

## Definition of Done

Une phase est done si :

- les criteres d'acceptation du plan sont satisfaits ;
- les smokes des phases precedentes restent valides ;
- PostgreSQL contient les traces attendues ;
- Prisma est canonique et SQLAlchemy aligne ;
- `schema:check` passe si le schema change ;
- LangGraph orchestre le chemin principal ;
- a partir de Phase 02, les transitions de goals passent par le Goal Engine ; en Phase 01, le bootstrap goal minimal prevu par le plan est respecte ;
- les appels OpenRouter passent uniquement par Model Router ;
- les events permettent de comprendre la causalite ;
- les logs structures et metrics permettent de suivre le run sans inspection manuelle du code ;
- le dashboard expose les nouvelles donnees utiles ;
- les tests unitaires, integration, API, E2E ou dashboard pertinents passent ;
- la validation manuelle OpenRouter est documentee quand requise ;
- les deviations sont documentees ;
- la review est approuvee, avec fixes appliques si requis ;
- le mini protocole de fin de phase est complete.

## Prompts types

### Prompt agent implementation

```text
Tu es l'agent IMPLEMENTATION pour Charlotte Phase XX.
Lis `Charlotte-PRD.md`, `docs/implementation/general-implementation-guide.md`, le plan `docs/implementation/phase-XX-*.md`, et les preuves des phases precedentes.
Implemente uniquement le lot suivant : <LOT>.
Respecte absolument : LangGraph central, Prisma canonique, SQLAlchemy mirror, PostgreSQL runtime truth, OpenRouter uniquement via Model Router, LocalSandboxProvider actif V1, Second Brain local Charlotte sans Obsidian, dashboard cockpit lab, instrumentation par defaut.
A partir de Phase 02, toute transition de goals passe par le Goal Engine ; en Phase 01, respecte le bootstrap goal minimal prevu par le plan sans anticiper Phase 02.
Ajoute des logs structures, events, metrics, stop reasons et ids de correlation suffisants pour suivre le comportement dans le dashboard, l'API ou le journal de preuves.
Ne surconstruis pas les phases futures.
Ajoute ou adapte les tests necessaires, lance les checks pertinents, puis resume les fichiers modifies, les preuves et les risques residuels.
```

### Prompt agent review

```text
Tu es l'agent REVIEW pour Charlotte Phase XX.
Lis `Charlotte-PRD.md`, `docs/implementation/general-implementation-guide.md`, le plan `docs/implementation/phase-XX-*.md`, le diff du lot et les resultats de verification.
Review en priorite les bugs, regressions, contradictions PRD/plan, manque d'observabilite ou d'instrumentation, drift Prisma/SQLAlchemy, bypass Model Router, bypass Goal Engine a partir de Phase 02, anticipation du Goal Engine avance en Phase 01, risques sandbox/GitHub/secrets et tests manquants.
Reste read-only : ne modifie aucun fichier, produis uniquement un rapport structure.
Classe les findings par severite avec fichier/ligne si possible.
Conclue par un verdict : approve, approve avec remarques, ou changes requested.
```

### Prompt agent fix

```text
Tu es l'agent FIX pour Charlotte Phase XX.
Lis `docs/implementation/general-implementation-guide.md`, la review, le plan de phase et le diff courant.
Corrige uniquement les findings demandes, sans refactor hors scope.
Preserve les decisions V1 : LangGraph central, Prisma canonique, SQLAlchemy mirror, PostgreSQL runtime truth, Model Router obligatoire, LocalSandboxProvider actif, Second Brain local, dashboard cockpit, instrumentation par defaut.
Relance les checks pertinents et resume les corrections, les tests et les risques restants.
```

## Politique de scopes d'ecriture

Chaque lot doit declarer un write-set avant implementation.

Regles :

- Ne modifier que les fichiers du write-set.
- Ne toucher aux plans de phase que si la phase demande une mise a jour documentaire.
- Ne modifier aucun fichier utilisateur non lie au lot.
- Ne faire aucune reorganisation de repo opportuniste.
- Grouper les changements schema : Prisma, migration, SQLAlchemy mirror, check anti-drift et tests.
- Grouper les changements API/dashboard avec les types et clients necessaires.
- Grouper les changements orchestration avec events, workflow actions et tests.
- Les secrets restent hors repo ; `.env.example` documente seulement les variables.
- Les prototypes restent dans le sandbox ou dans les artifacts promus explicitement.
- Les operations GitHub ecrites passent par branche dediee et grants explicites.
- Ne jamais revert, reset, checkout ou supprimer des changements non produits par l'agent courant.
- Ne jamais lancer de commande destructive type git reset --hard, git checkout --, rm massif, rebase force ou nettoyage de worktree sans validation humaine explicite.
- Si des changements hors scope existent, les ignorer ou travailler autour ; si conflit direct, demander decision humaine.

Si un agent doit sortir du write-set, il doit le dire avant de modifier.

## Strategie de tests et verification

### Instrumentation par defaut

Chaque changement significatif doit etre observable sans debugger le code.

Instrumentation attendue selon le lot :

- logs structures avec `run_id`, `goal_id`, `workflow_action_id`, `work_session_id`, `agent_session_id`, `model_call_id`, `tool_call_id` ou `artifact_id` quand disponible ;
- events append-only pour les transitions d'etat, decisions, erreurs, retries, skips, blocages et validations ;
- metrics ou snapshots pour duree, statut, cout estime, tokens, nombre d'actions, erreurs et latence ;
- traces dediees pour `model_calls`, `tool_calls`, `sandbox_commands`, `second_brain_updates`, `artifact_versions` et exports quand le lot les touche ;
- stop reasons explicites pour tout arret non nominal ;
- payloads nettoyes, sans secrets, mais assez riches pour comprendre l'entree, la sortie, la route et la cause ;
- donnees consultables par API ou dashboard des que cela aide l'analyse du run ;
- preuve dans le journal de phase indiquant quels events, logs, metrics ou vues dashboard confirment le comportement.

Regle pratique : si un agent ne peut pas expliquer un comportement a partir des traces persistantes et des logs, il manque de l'instrumentation.

### Schema

A lancer quand le modele change :

- migration Prisma applicable sur DB vide ;
- migration Prisma applicable depuis la phase precedente ;
- SQLAlchemy mirror aligne ;
- script `schema:check` ou equivalent de phase ;
- tests de contraintes, idempotence et source hashes si applicables.

### Unit

Couvrir :

- transitions de goals ;
- dedupe keys ;
- validation Pydantic ;
- Model Router ;
- Context Broker ;
- Artifact Manager ;
- Second Brain local ;
- Tool Executor ;
- Metrics Collector ;
- Validation Manager.

### Integration

Couvrir :

- FastAPI vers Dramatiq ;
- Dramatiq vers LangGraph ;
- LangGraph vers repositories PostgreSQL ;
- Goal Engine vers triggers/actions ;
- Artifact Manager vers artifact versions ;
- Tool Executor vers sandbox/repo/GitHub mocks ;
- dashboard API vers Prisma/PostgreSQL.

### E2E

Chaque phase qui touche le run principal doit garder :

- `bootstrap_observable_run` comme smoke technique ;
- `goal_control_plane_run` comme graph principal a partir de Phase 02 ;
- OpenRouter mocke pour stabilite CI/local ;
- causalite visible dans events ;
- status final ou stop reason explicite.

### Dashboard

Verifier :

- pas de landing page ;
- premiere experience orientee `/runs` ;
- vues denses, lisibles, cockpit lab ;
- timeline exploitable ;
- pas de texte qui masque les donnees ;
- pages impactees par la phase ;
- empty states propres.

### OpenRouter reel via Model Router

Validation manuelle requise des la Phase 01 :

- aucun agent ne doit appeler le client OpenRouter directement ;
- `ModelRouter.chat_for_agent` ou entree equivalente est le seul chemin ;
- `model_calls` doit tracer provider, model, tokens, cout, latency, status ;
- les erreurs doivent produire events et stop reasons observables ;
- la preuve doit indiquer le run, l'agent, le role route et le model utilise.

## Decisions, deviations et journal de preuves

Toute decision de fond doit etre traitee comme une trace, pas comme un commentaire perdu.

Pour chaque decision :

- decrire le contexte ;
- citer la source PRD ou plan ;
- expliquer le choix ;
- lister les alternatives ;
- lier les artifacts, goals ou workflow actions impactes ;
- noter si la decision est temporaire ou canonique.

Pour chaque deviation PRD :

- verifier si elle est deja couverte par un plan de phase ;
- documenter l'ecart ;
- expliquer pourquoi il ne bloque pas la V1 ;
- obtenir validation humaine si l'ecart change le scope, la securite ou l'acceptance.

Journal de preuves recommande par phase :

Emplacement standard : `docs/implementation/evidence/phase-XX.md`.

Sections standard :

- `Scope`
- `Files changed`
- `Commands`
- `Checks passed`
- `Checks skipped`
- `Run ids`
- `Dashboard evidence`
- `OpenRouter evidence`
- `Instrumentation evidence`
- `Debts`
- `Reviewer verdict`
- `Fix summary`

Contenu attendu :

- commandes lancees ;
- checks passes ;
- checks non lances et raisons ;
- run ids utilises ;
- captures ou URLs dashboard si utiles ;
- events cles ;
- logs structures, metrics ou snapshots verifies ;
- model calls reels via Model Router ;
- screenshots dashboard si l'UI change ;
- dettes acceptees.

## Ordre d'execution des 10 phases

### Phase 01

Sortie attendue : thin vertical slice observable.

Le run part de l'API, passe par Dramatiq, LangGraph `bootstrap_observable_run`, Project Director, Model Router, OpenRouter, PostgreSQL, sandbox smoke local, Second Brain smoke local et dashboard `/runs`.

### Phase 02

Sortie attendue : Control Plane et Goal Engine V1.

`goal_control_plane_run` devient le graph principal, les goals, triggers, workflow actions, decisions, work sessions et transitions sont persistants et observables.

### Phase 03

Sortie attendue : agents de domaine et output contracts.

Product, CTO et Review minimal produisent des rapports structures stockes/agreges selon le plan de phase, via Agent Registry, Model Router et validation Pydantic/JSON Schema.

### Phase 04

Sortie attendue : Artifact Manager et premiers livrables Product/Tech.

Artifacts versionnes, sources liees, contrats valides, generation et revision idempotentes, dashboard artifacts.

### Phase 05

Sortie attendue : review quality, discussions simples et arbitration.

Review enrichie, discussions bornees, Project Director arbitre le fond, revisions versionnees et causalite complete.

### Phase 06

Sortie attendue : Marketing Supervisor et artifacts V1 etendus.

PRD, tech spec, marketing plan, backlog, risk review et decision log enrichi deviennent produits via goals, workflow actions et Artifact Manager.

### Phase 07

Sortie attendue : Second Brain local et Context Compression.

Store local Charlotte sous `SECOND_BRAIN_STORE_PATH`, RAS gate, dedupe, State Digest, role snapshots, summaries et Context Packs source-aware.

### Phase 08

Sortie attendue : sandbox local, tools, repo/GitHub et prototype tasks.

`LocalSandboxProvider` est le provider actif V1, Tool Executor observe tout, grants et capabilities sont persistants, GitHub reste borne et safe.

### Phase 09

Sortie attendue : dashboard complet, metrics, exports bornes et run comparison simple.

Metrics Collector alimente snapshots, dashboard PRD complet, exports observables et comparaison simple entre runs. Pas de finalization complete.

### Phase 10

Sortie attendue : final report, Validation Manager, run finalization et acceptance V1.

`07_final_report.md`, exports core, readiness, stop reasons, final review, Project Director final decision, hardening et demo locale valident la V1.

## Garde-fous non negociables

- V1 complete du PRD, pas prototype abstrait.
- Premier objectif dev : orchestration observable.
- Goal-driven, pas pipeline metier fixe.
- LangGraph central.
- PostgreSQL verite runtime.
- Prisma canonique pour schema et migrations.
- SQLAlchemy mirror, jamais schema concurrent.
- OpenRouter reel des la Phase 01, uniquement via Model Router.
- Aucun bypass LLM direct par les agents.
- `LocalSandboxProvider` actif V1.
- Docker seulement futur/provider-compatible.
- Second Brain Charlotte local dans un dossier dedie.
- Aucun Obsidian, MCP Obsidian, plugin Obsidian ou vault externe requis.
- Dashboard cockpit/lab visible, pas landing page.
- Event Store append-only.
- Context Packs controles, pas d'historique complet injecte aux agents.
- Decisions validees du run courant prioritaires sur Second Brain.
- Actions sensibles via capabilities et grants.
- Pas d'acces secrets automatique.
- Pas de push direct `main` ou `master`.
- Pas de force push, merge PR ou deploy automatique.
- Toute erreur importante doit etre observable.
- Toute acceptance doit etre reproductible localement.

## Mini protocole de fin de phase

Avant de fermer une phase :

1. Relire le plan de phase et cocher chaque critere d'acceptation.
2. Lancer les checks locaux prevus ou documenter pourquoi ils ne sont pas lances.
3. Verifier les smokes des phases precedentes.
4. Verifier le chemin OpenRouter reel via Model Router si requis.
5. Inspecter les events et la timeline pour confirmer la causalite.
6. Inspecter les pages dashboard impactees.
7. Produire ou mettre a jour le journal de preuves.
8. Envoyer le lot a l'agent review.
9. Faire appliquer les corrections par l'agent fix.
10. Relancer les checks impactes.
11. Si la review etait changes requested, renvoyer au reviewer ou faire valider explicitement la fermeture des findings avant decision humaine.
12. Obtenir decision humaine : go, go avec dette, fix required ou re-scope.
13. Noter les pre-requis de la phase suivante.

Une phase fermee doit laisser Charlotte plus observable qu'avant. Si une brique fonctionne mais ne se voit pas dans les traces, la phase n'est pas vraiment done.
