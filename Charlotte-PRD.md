PRD — Charlotte

Plateforme expérimentale d’orchestration multi-agents

hiérarchique

Version : V1

Statut : Draft consolidé

Date : 2026-06-29

Nom du projet : Charlotte

1. Résumé exécutif

Charlotte est une plateforme expérimentale d’orchestration multi-agents hiérarchique, construite avec

LangGraph, OpenRouter, Docker Sandboxes, PostgreSQL, Redis/Dramatiq et un dashboard Next.js.

L’objectif de Charlotte n’est pas seulement de produire des livrables avec des agents IA. L’objectif principal

est de créer un laboratoire observable permettant d’expérimenter différentes structures d’orchestration

multi-agents, de comprendre ce qui fonctionne, ce qui échoue, ce qui coûte cher, ce qui crée des pertes

d’information, et comment améliorer progressivement les workflows agentiques.

Charlotte simule une petite organisation projet de type startup, composée de plusieurs pôles agents :

•

Project Director ;

•

Product ;

•

CTO / Tech ;

•

Marketing ;

•

Review / Quality ;

•

Control Plane ;

•

Knowledge Layer ;

•

Sandbox Layer.

Le système ne suit pas une pipeline fixe. Il fonctionne selon une logique goal-driven : les agents

s’organisent dynamiquement autour d’objectifs à atteindre, de décisions à prendre, de livrables à produire,

de discussions à mener et de blocages à résoudre.

La V1 doit permettre de générer un mini-SaaS à partir d’une idée initiale, tout en observant finement

chaque étape du raisonnement, des décisions, des tool calls, des context packs, des sandboxes, des coûts,

des métriques et des artefacts produits.

1

2. Vision produit

Charlotte vise à créer une plateforme capable de simuler une organisation projet multi-agents, avec des

agents responsables, des sous-agents spécialisés, des sessions de travail, des discussions structurées, des

outils de recherche ou d’exécution, une sandbox contrôlée et une observabilité complète.

Le système doit permettre à des agents de :

•

comprendre une idée de départ ;

•

créer ou ajuster des objectifs ;

•

organiser leur propre travail ;

•

déléguer à des sous-agents ;

•

discuter entre pôles ;

•

chercher du contexte ;

•

explorer un repo ou une PR ;

•

prototyper dans une sandbox ;

•

produire des artefacts ;

•

proposer des décisions ;

•

détecter des contradictions ;

•

faire de la review ;

•

mettre à jour une mémoire longue ;

•

produire un rapport final ;

•

exposer des métriques précises sur tout le run.

Charlotte est donc à la fois :

1.

un orchestrateur multi-agents ;

2.

un environnement d’expérimentation ;

3.

un outil d’observabilité ;

4.

un simulateur d’organisation projet ;

5.

une base réutilisable pour construire d’autres outils agentiques.

3. Objectifs du projet

3.1 Objectifs principaux

Charlotte doit permettre de :

1.

Expérimenter différentes architectures multi-agents :

2.

single-agent baseline ;

3.

agents spécialisés ;

4.

supervisor flat ;

2

5.

hiérarchie multi-niveaux ;

6.

discussions structurées ;

7.

débats ;

8.

reviews critiques ;

9.

sandboxed execution ;

10.

workflow goal-driven.

11.

Simuler une organisation projet agentique :

12.

Project Director ;

13.

Product Supervisor ;

14.

CTO Supervisor ;

15.

Marketing Supervisor ;

16.
17.

Review Supervisor ;
sous-agents spécialisés ;

18.

agents organisationnels ;

19.

tools ;

20.

sandboxes.

21.

Étudier le fonctionnement réel de l’orchestration :

22.

qualité des outputs ;

23.

coûts ;

24.

latence ;

25.

répétitions ;

26.

contradictions ;

27.

dilution du contexte ;

28.

agents utiles ou inutiles ;

29.

impact des discussions ;

30.

impact du Context Broker ;

31.

impact du Second Brain ;

32.

qualité des décisions ;

33.

qualité des artefacts.

34.

Fournir un dashboard complet mais light :

35.

runs ;

36.

objectifs ;

37.

agents ;

38.

Work Sessions ;

39.

discussions ;

40.

décisions ;

3

41.

artefacts ;

42.

context packs ;

43.

model calls ;

44.

tool calls ;

45.

sandbox sessions ;

46.

métriques ;

47.

timeline ;

48.

triggers ;

49.

Second Brain updates.

50.

Servir de base réutilisable :

51.

pour d’autres workflows agents ;

52.
53.

pour des projets de coding ;
pour des assistants produit ;

54.

pour des agents de recherche ;

55.

pour des assistants d’automatisation ;

56.

pour des expérimentations multi-agents avancées.

4. Non-objectifs V1

La V1 ne vise pas à être :

•

un SaaS public finalisé ;

•

une plateforme multi-tenant ;

•

un produit commercial prêt à vendre ;

•

un clone de Codex ;

•

un clone de Devin ;

•

un simple chat multi-agents ;

•

•

un pipeline fixe Product → Tech → Marketing → Review ;
une infrastructure cloud scalable Kubernetes ;

•

un système autonome sans contrôle ;

•

un outil capable de déployer automatiquement en production ;

•

un système avec accès libre aux secrets ;

•

un système autorisé à merger automatiquement du code en production.

La V1 doit être ambitieuse, mais centrée sur l’expérimentation locale ou semi-locale, l’observabilité et la

compréhension des comportements agents.

4

5. Cas d’usage MVP

5.1 Cas d’usage principal

Le cas d’usage principal de la V1 est :

À partir d’une idée initiale donnée par l’utilisateur, Charlotte doit organiser un run multi-

agents pour produire un concept de mini-SaaS exploitable.

Exemple d’entrée :

Créer un mini-SaaS qui aide les étudiants à transformer leurs cours en fiches de révision, quiz

et plans de révision.

Le système doit produire, selon l’organisation dynamique du run :

•

project brief ;

•

PRD ;

•

MVP scope ;

•

architecture technique ;

•

marketing plan ;

•

backlog ;

•

risk review ;

•

final report ;

•

éventuels prototypes ;

•

métriques d’exécution ;

•

décisions validées ;

•

knowledge atoms pour Second Brain.

5.2 Outputs attendus

Artefacts principaux V1 :

•

•

•

•

•

•

•

•

•

•

•

01_project_brief.md

02_prd.md

03_tech_spec.md

04_marketing_plan.md

05_backlog.md

06_risk_review.md

07_final_report.md

metrics_report.json

timeline_export.json

decision_log.json

second_brain_candidates.json

5

Artefacts optionnels :

•

prototype ;

•

landing page ;

•

API stub ;

•

wireframe ;

•

test report ;

•

PR GitHub ;

•

benchmark ;

•

agent comparison report.

6. Principes structurants

Charlotte repose sur plusieurs principes non négociables.

6.1 Goal-driven, pas pipeline-driven

Le système ne doit pas dérouler une pipeline fixe.

Il doit fonctionner ainsi :

1.

un objectif global est défini ;

2.

des objectifs secondaires sont créés ;

3.

les agents s’organisent dynamiquement ;

4.

le Control Plane observe l’état du run ;

5.

des triggers déclenchent des actions ;

6.

les objectifs sont validés, bloqués, arbitrés ou remplacés ;

7.

le run s’arrête lorsque les objectifs requis sont validés ou qu’une condition d’arrêt est atteinte.

6.2 Agents avec rôles, mais autonomie organisationnelle

Les agents projet doivent avoir des rôles clairs, mais ne doivent pas être forcés à suivre un ordre prédéfini.

Un CTO Supervisor peut :

•

ouvrir une Work Session ;

•

dispatcher ses sous-agents ;

•

relire leurs rapports ;

•

relancer une analyse ;

•

demander un prototype ;

•

demander une discussion avec Product ;

•

produire un rollup report ;

•

proposer des décisions.

6

6.3 Control Plane séparé du fond

Le Control Plane organise le système mais ne prend pas les décisions de fond.

Il peut décider :

•

qu’un objectif est bloqué ;

•

qu’une discussion est nécessaire ;

•

qu’une review doit être lancée ;

•

qu’une compaction de contexte doit être faite ;

•

qu’un budget est presque atteint.

Il ne doit pas décider :

•

du scope produit ;

•

de la stack technique ;

•

du positionnement marketing ;

•

des arbitrages de fond.

6.4 Context engineering contrôlé

Aucun agent ne doit recevoir tout l’historique du run.

Chaque agent reçoit un Context Pack construit par le Context Broker, adapté à sa tâche.

Les agents peuvent avoir des Work Sessions bornées, mais leur contexte doit être compressé, résumé et

reset à la fin d’une phase validée.

6.5 Observabilité lab

Charlotte est un outil de laboratoire.

Le système doit permettre de comprendre :

•

pourquoi une action a été déclenchée ;

•

quel trigger a été activé ;

•

quel contexte a été injecté ;

•

quel modèle a été utilisé ;

•

quels tools ont été appelés ;

•

quelles décisions ont été prises ;

•

quelles sandboxes ont été créées ;

•

quels coûts ont été générés ;

•

quels agents ont été utiles ;

•

où le run a bloqué ;

•

pourquoi le run s’est arrêté.

7

6.6 Configuration maximale

Tout paramètre important doit être configurable :

•

modèles ;

•

agents activés ;

•

capabilities ;

•

budgets ;

•

thresholds ;

•

triggers ;

•

sandbox provider ;

•

niveau d’autonomie ;

•

GitHub behavior ;

•

LangSmith ;

•

Second Brain ;

•

logging ;

•

dashboard.

7. Architecture générale

Charlotte est composée de plusieurs plans.

Charlotte

│
├── Execution Plane
│   ├── Project Director
│   ├── Product Team
│   ├── CTO Team
│   ├── Marketing Team
│   └── Review Team

│
├── Control Plane
│   ├── Run Coordinator
│   ├── Goal Engine
│   ├── Discussion Manager
│   ├── Context Broker
│   ├── Context Compressor
│   ├── Event Logger
│   ├── Metrics Collector
│   └── Milestone / Validation Manager

│
├── Knowledge Layer
│   ├── PostgreSQL operational truth

8

│   ├── Role Snapshots
│   ├── State Digest
│   ├── Knowledge Atoms
│   └── Second Brain Adapter

│
├── Sandbox Layer
│   ├── Docker Sandboxes
│   ├── Sandbox Manager
│   ├── Sandbox Providers
│   └── Capabilities System

│
├── Application Layer
│   ├── Next.js Dashboard
│   ├── FastAPI Orchestrator API
│   ├── Dramatiq Workers
│   ├── PostgreSQL
│   └── Redis

│
└── External Integrations
    ├── OpenRouter
    ├── GitHub API
    ├── LangSmith optional
    └── Obsidian Vault optional

8. Execution Plane

L’Execution Plane regroupe les agents qui travaillent directement sur le projet.

8.1 Project Director Agent

Le Project Director est responsable de la cohérence globale du run.

Il doit :

•

comprendre l’idée initiale ;

•

définir l’objectif global ;

•

valider ou ajuster les objectifs de fond ;

•

arbitrer les décisions importantes ;

•

résoudre les conflits entre pôles ;

•

valider les décisions produit, tech ou marketing importantes ;

•

valider le rapport final ;

•

décider si une itération supplémentaire est nécessaire ;

•

clôturer le run sur le fond.

9

Il ne doit pas :

•

produire tous les livrables lui-même ;

•

remplacer les supervisors ;

•

décider techniquement sans avis CTO ;

•

décider produit sans avis Product ;

•

ignorer les contradictions remontées par Review.

8.2 Product Supervisor

Le Product Supervisor est responsable de la dimension produit.

Il orchestre :

•

User Research Agent ;

•

PRD Agent ;

•

Scope Agent.

Il produit ou supervise :

•

vision produit ;

•

problème utilisateur ;

•

personas ;

•

proposition de valeur ;

•

fonctionnalités MVP ;

•

non-goals ;

•

user stories ;

•

critères de succès ;

•

priorisation ;

•

décisions produit candidates ;

•

risques produit ;

•

questions ouvertes.

8.3 CTO Supervisor

Le CTO Supervisor est responsable de la dimension technique.

Il orchestre :

•

Architecture Agent ;

•

Repo Explorer Agent ;

•

Prototype Agent ;

•

QA Agent.

Il produit ou supervise :

•

architecture technique ;

10

•

choix de stack ;

•

risques techniques ;

•

estimation de complexité ;

•

plan d’implémentation ;

•

contraintes d’infrastructure ;

•

exploration repo ;

•

lecture de PR ;

•

prototypes sandbox ;

•

stratégie de tests ;

•

décisions techniques candidates ;

•

invariants techniques.

8.4 Marketing Supervisor

Le Marketing Supervisor est responsable de la dimension marketing, positionnement et acquisition.

Il orchestre :

•

Market Research Agent ;

•

Positioning Agent ;

•

Content Agent.

Il produit ou supervise :

•

cible marketing ;

•

positionnement ;

•

angle de communication ;

•

analyse concurrentielle légère ;

•

promesse ;

•

landing page copy ;

•

canaux d’acquisition ;

•

messages de lancement ;

•

risques marketing ;

•

décisions marketing candidates.

8.5 Review Supervisor

Le Review Supervisor est responsable de la qualité, de la cohérence et de la critique.

Il orchestre :

•

Consistency Critic ;

•

Risk Critic ;

•

Quality Judge.

11

Il vérifie :

•

cohérence Product / Tech / Marketing ;

•

respect du brief initial ;

•

faisabilité du MVP ;

•

risques business ;

•

risques techniques ;

•

surcomplexité ;

•

contradictions ;

•

décisions non justifiées ;

•

qualité globale des artefacts ;

•

capacité du run à être finalisé.

9. Sous-agents V1

9.1 Product

User Research Agent

Responsabilités :

•

identifier les utilisateurs cibles ;

•

formuler les problèmes utilisateurs ;

•

rechercher des besoins potentiels ;

•

proposer des personas ;

•

signaler les hypothèses non vérifiées.

PRD Agent

Responsabilités :

•

rédiger ou enrichir le PRD ;

•

formaliser les fonctionnalités ;

•

structurer les user stories ;

•

définir les critères d’acceptation ;

•

signaler les trous produit.

Scope Agent

Responsabilités :

•

proposer un périmètre MVP ;

•

distinguer must-have, should-have, nice-to-have ;

•

définir les non-goals ;

•

identifier la surcomplexité.

12

9.2 CTO

Architecture Agent

Responsabilités :

•

proposer des architectures ;

•

comparer des stacks ;

•

identifier les dépendances ;

•

proposer les invariants techniques ;

•

signaler les risques.

Repo Explorer Agent

Responsabilités :

•

explorer un repo local ;

•

lire des fichiers ;

•

analyser une PR ;

•

lire un diff ;

•

rechercher des patterns ;

•

produire un rapport d’exploration.

Prototype Agent

Responsabilités :

•

créer un prototype sandbox ;

•

tester une hypothèse technique ;

•

produire un mini POC ;

•

exécuter des scripts ;

•

exporter les artefacts.

QA Agent

Responsabilités :

•

identifier les risques de qualité ;

•

proposer des tests ;

•

vérifier la faisabilité ;

•

analyser les outputs techniques ;

•

signaler les edge cases.

13

9.3 Marketing

Market Research Agent

Responsabilités :

•

rechercher des concurrents ;

•

identifier des segments ;

•

analyser des tendances ;

•

produire une synthèse marché.

Positioning Agent

Responsabilités :

•

définir le positionnement ;

•

formuler la promesse ;

•

proposer des angles de communication ;

•

clarifier la cible.

Content Agent

Responsabilités :

•

produire landing page copy ;

•

proposer posts ;

•

proposer messages de lancement ;

•

rédiger des contenus courts.

9.4 Review

Consistency Critic

Responsabilités :

•

détecter contradictions ;

•

comparer PRD, tech spec, marketing plan ;

•

signaler incohérences ;

•

proposer corrections.

Risk Critic

Responsabilités :

•

identifier risques produit ;

•

risques techniques ;

•

risques business ;

14

•

risques d’exécution ;

•

risques de coût ou délai.

Quality Judge

Responsabilités :

•

noter la qualité globale ;

•

scorer les artefacts ;

•

vérifier la complétude ;

•

recommander itération ou finalisation.

10. Control Plane

Le Control Plane organise le fonctionnement du système sans décider du fond.

10.1 Run Coordinator

Responsabilités :

•

observer l’état du run ;

•

lire les objectifs ;

•

lire les triggers ;

•

déclencher des workflow actions ;

•

lancer des Work Sessions ;

•

demander des discussions ;

•

demander reviews ;

•

relancer agents ;

•

demander compaction ;

•

demander update Second Brain ;

•

proposer clôture du run.

Il ne décide pas du fond produit, tech ou marketing.

10.2 Goal Engine

Responsabilités :

•

créer et gérer les objectifs ;

•

suivre les statuts ;

•

évaluer les critères de validation ;

•

détecter objectifs bloqués ;

•

produire triggers ;

•

signaler besoins d’arbitrage ;

•

déterminer si le run peut être finalisé.

15

10.3 Discussion Manager

Responsabilités :

•

créer des discussions structurées ;

•

définir participants ;

•

définir objectif ;

•

définir budget ;

•

définir rounds ;

•

définir tools autorisés ;

•

collecter les positions ;

•

résumer les rounds ;

•

produire discussion summary.

10.4 Context Broker

Responsabilités :

•

construire les Context Packs ;

•

sélectionner les sources utiles ;

•

limiter la taille du contexte ;

•

prioriser décisions validées ;

•

intégrer artefacts utiles ;

•

intégrer role snapshots ;

•

intégrer events récents ;

•

intégrer contexte Second Brain si pertinent ;

•

exclure contexte obsolète ;

•

tracer le contexte injecté.

10.5 Context Compressor

Responsabilités :

•

mettre à jour le state digest ;

•

mettre à jour les role snapshots ;

•

compresser les Work Sessions terminées ;

•

réduire le bruit ;

•

conserver l’état actuel ;

•

ne jamais accumuler sans limite.

10.6 Event Logger

Responsabilités :

•

écrire les events en PostgreSQL ;

•

garantir un event log append-only ;

16

•

produire des summaries courts ;

•

stocker payloads détaillés ;

•

permettre dashboard timeline.

10.7 Metrics Collector

Responsabilités :

•

collecter coûts ;

•

tokens ;

•

latences ;

•

tool calls ;

•

model calls ;

•

sandbox usage ;

•

discussions ;

•

rounds ;

•

objectifs ;

•

contradictions ;

•

scores qualité ;

•

agents les plus sollicités ;

•

agents les plus coûteux.

10.8 Milestone / Validation Manager

Même si Charlotte n’est pas pipeline-driven, certains objectifs peuvent avoir des critères de validation.

Le Validation Manager aide à :

•

vérifier qu’un objectif required est validable ;

•

signaler les critères manquants ;

•

signaler les artefacts manquants ;

•
•

recommander review ;
recommander arbitrage.

11. Goal Engine

11.1 Principe

Charlotte est piloté par objectifs.

Un run avance parce que des objectifs passent de  not_started  à  validated , et non parce qu’une

pipeline impose un ordre fixe.

17

11.2 Objectif global

Chaque run commence avec un objectif global.

Exemple :

Transformer une idée utilisateur en concept de mini-SaaS cohérent, avec MVP, architecture

technique, positionnement marketing, backlog, risques et rapport final.

11.3 Objectifs V1 typiques

Exemples :

•

clarifier le concept ;

•

identifier le problème utilisateur ;

•

définir le MVP ;

•

évaluer la faisabilité technique ;

•

proposer une architecture ;

•

définir le positionnement marketing ;

•

identifier les risques ;

•

produire les artefacts nécessaires ;

•

valider la cohérence globale ;

•

produire le rapport final.

Ces objectifs ne sont pas forcément traités dans cet ordre.

11.4 Statuts d’objectif

Statuts supportés :

•

•

•

•

•

•

•

•

•

•

not_started

in_progress

blocked

needs_input

needs_review

needs_arbitration

validated

rejected

superseded

cancelled

11.5 Priorités

Priorités supportées :

•

required

18

•

•

•

recommended

optional

experimental

Les objectifs  required  sont nécessaires pour finaliser le run avec succès.

Les objectifs  recommended  améliorent la qualité du run mais ne bloquent pas forcément.

Les objectifs  optional  ou  experimental  peuvent être abandonnés selon budget, temps ou

pertinence.

11.6 Propriétés d’un objectif

Un objectif contient :

•

id ;

•

run_id ;

•

parent_goal_id ;

•

title ;

•

description ;

•

status ;

•

priority ;

•

owner_agent_id ;

•

participants ;

•

validation_criteria ;

•

blockers ;

•

linked_artifacts ;

•

linked_decisions ;

•

linked_metrics ;

•

status_history ;

•

created_by ;

•

created_at ;

•

updated_at ;

•

validated_at.

11.7 Droits sur les objectifs

Project Director :

•

crée ;

•

modifie ;

•

valide ;

•

rejette ;

•

remplace ;

•

annule les objectifs de fond.

19

Supervisors :

•

créent ou proposent des sous-objectifs dans leur domaine ;

•

marquent des blocages ;

•

demandent review ou arbitrage.

Run Coordinator :

•

crée des objectifs opérationnels ;

•

déclenche des actions ;

•

ne valide pas le fond.

Review Supervisor :

•

•

marque  needs_review  ;
marque  needs_arbitration  ;

•

signale les incohérences.

Utilisateur :

•

modifie l’objectif global ;

•

interrompt le run ;

•

valide manuellement si nécessaire.

11.8 Triggers V1

Triggers supportés :

•

•

•

•

•

•

•

•

•

•

•

•

goal_blocked

goal_ready_for_review

goal_needs_arbitration

artifact_created

contradiction_detected

decision_proposed

decision_validated

budget_threshold_reached

quality_score_below_threshold

all_required_goals_validated

no_progress_detected

second_brain_candidate_detected

11.9 Actions déclenchables

Actions possibles :

•

•

work_session

subagent_task

20

•

•

•

•

•

•

•

•

•

cross_team_discussion

research_task

repo_exploration

prototype_task

review_task

decision_arbitration

context_compression

second_brain_update

run_finalization

11.10 Conditions d’arrêt

Arrêt réussi :

•

tous les objectifs required sont validés ;

•

la review finale atteint le seuil minimum ;

•

le Project Director valide le rapport final.

Arrêt par budget :

•

budget tokens atteint ;

•

budget coût atteint ;

•

budget temps atteint ;

•

nombre maximal d’itérations atteint.

Arrêt par blocage :

•

blocker critique non résolu ;

•

contradiction impossible à arbitrer ;

•

manque d’information essentiel ;

•

erreur technique persistante.

Arrêt utilisateur :

•

interruption explicite ;

•

validation manuelle ;

•

changement majeur d’objectif.

Le système doit toujours expliquer pourquoi un run est clôturé.

12. Workflow primitives

Charlotte ne repose pas sur une pipeline fixe. Il repose sur des primitives que les agents et le Control Plane

combinent dynamiquement.

21

12.1 Work Session

Session bornée pendant laquelle un supervisor organise le travail de son pôle.

Exemple :

CTO Work Session — Architecture V1

├── définir les sous-tâches
├── appeler Architecture Agent
├── appeler Repo Explorer Agent
├── demander un prototype
├── relire les rapports
├── relancer si nécessaire
└── produire un CTO Rollup Report

Pendant une Work Session, le supervisor garde un contexte temporaire utile.

Le contexte est compressé et reset lorsque la phase est validée.

12.2 Subagent Task

Tâche déléguée à un sous-agent.

Une Subagent Task contient :

•

agent cible ;

•

objectif ;

•

Context Pack ;

•

capabilities demandées ;

•

budget ;

•

output contract ;

•

artefacts attendus.

12.3 Cross-Team Discussion

Discussion structurée entre plusieurs agents ou supervisors.

Une discussion contient :

•

objectif ;

•

participants ;

•

budget ;

•

nombre maximal de rounds ;

•

tools autorisés ;

22

•

output attendu ;

•

conditions d’arrêt.

Rounds possibles :

•

positions initiales ;

•

objections croisées ;

•

recherche complémentaire ;

•

retour d’analyse ;

•

décision proposée.

12.4 Research Task

Recherche de contexte externe via tools contrôlés.

La recherche web ne doit pas être faite librement depuis la sandbox. Elle doit passer par un tool observable.

12.5 Repo Exploration

Exploration d’un repo local ou d’une PR GitHub.

Elle peut inclure :

•

lecture fichiers ;

•

recherche code ;

•

lecture diff ;

•

analyse structure ;

•

analyse conventions ;

•

rapport d’invariants.

12.6 Prototype Task

Exécution sandbox pour tester une idée.

Elle peut inclure :

•

création de fichiers temporaires ;

•

installation de dépendances si autorisée ;

•

exécution de tests ;

•

génération de prototype ;

•

export artefacts ;

•

rapport technique.

12.7 Review Task

Analyse critique d’un artefact ou d’un ensemble d’artefacts.

23

Elle peut inclure :

•

cohérence ;

•

faisabilité ;

•

risques ;

•

contradictions ;

•

qualité ;

•

respect objectifs.

12.8 Decision Arbitration

Arbitrage par Project Director.

Utilisé lorsqu’une décision de fond doit être validée.

12.9 Context Compression

Compression du contexte :

•

state digest ;

•

role snapshots ;

•

Work Session summaries ;

•

discussion summaries.

12.10 Second Brain Update

Transformation de connaissances importantes en knowledge atoms, puis en notes Obsidian via

SecondBrainAdapter.

13. Gestion du contexte

13.1 Principe

La gestion du contexte est centrale.

Aucun agent ne doit lire librement :

•

tout le run ;

•

tout l’event log ;

•

tout le repo ;

•

toutes les PR ;

•

tout le Second Brain ;

•

tout l’historique de discussion.

24

Chaque agent reçoit un Context Pack contrôlé.

13.2 Context Broker

Le Context Broker construit les Context Packs.

Il doit :

•

sélectionner les informations utiles ;

•

limiter les tokens ;

•

prioriser les décisions validées ;

•

injecter les artefacts utiles ;

•

injecter les role snapshots ;

•

injecter les events récents utiles ;

•

injecter du Second Brain si pertinent ;

•

signaler le contexte obsolète ;

•

éviter doublons ;

•

tracer les sources utilisées.

13.3 Context Packs V1

Types de Context Packs :

Task Context Pack

Utilisé pour une tâche agent normale.

Contenu :

•

objectif global ;

•

tâche précise ;

•

décisions validées pertinentes ;

•

artefacts utiles ;

•

role snapshot ;

•

events récents utiles ;

•

contraintes ;

•

output attendu.

Continuation Context Pack

Utilisé lorsqu’un agent reprend une phase commencée.

Contenu :

•

résumé de session précédente ;

•

rapport précédent ;

25

•

décisions prises depuis ;

•

nouveaux blocages ;

•

objectif de reprise.

Discussion Context Pack

Utilisé pour une discussion.

Contenu :

•

objectif discussion ;

•

participants ;

•

positions initiales ;

•

points de désaccord ;

•

décisions validées ;

•
•

artefacts utiles ;
règles de discussion ;

•

budget.

Supervisor Review Context Pack

Utilisé quand un supervisor relit le travail de ses sous-agents.

Contenu :

•

subagent reports ;

•

artefacts produits ;

•

décisions proposées ;

•

risques remontés ;

•

contradictions ;

•

candidats Second Brain.

Second Brain Update Context Pack

Utilisé quand un supervisor prépare une update Second Brain.

Contenu :

•

décisions validées ;

•

invariants ;

•

brainstorms importants ;

•

risques ;

•

patterns ;

•

notes existantes proches ;

•

MOC possibles ;

•

règles de déduplication.

26

13.4 Work Sessions et reset

Les agents niveau 1 peuvent garder un contexte temporaire pendant une Work Session.

Le contexte n’est pas vidé à chaque retour de sous-agent.

Il est reset lorsque :

•

la phase est validée ;

•

le rollup report est produit ;

•

les décisions importantes sont stockées ;

•

les snapshots sont mis à jour ;

•

les candidats Second Brain sont extraits ;

•

la Work Session est terminée.

13.5 Role Snapshots

Chaque pôle peut avoir un snapshot :

•

product_snapshot ;

•

cto_snapshot ;

•

marketing_snapshot ;

•

review_snapshot ;

•

project_director_snapshot.

Un Role Snapshot est un état courant compact, pas un journal cumulatif.

Il contient :

•

direction actuelle ;

•

décisions validées ;

•

contraintes ;

•

questions ouvertes ;

•

blockers ;

•

artefacts liés ;

•

contexte obsolète à ignorer.

13.6 State Digest

Le State Digest est un résumé compact du run.

Il doit être remplacé, pas append-only.

Il contient :

1.

Current Goal ;

27

2.

Current Phase ;

3.

Key Decisions ;

4.

Active Blockers ;

5.

Open Questions ;

6.

Current Artifacts ;

7.

Next Expected Actions ;

8.

Deprecated Context.

13.7 Priorité des sources

Ordre de priorité dans un Context Pack :

1.

décisions validées du run actuel ;

2.

artefacts validés du run actuel ;

3.

supervisor rollup reports récents ;

4.

role snapshots ;

5.

state digest ;

6.

events récents ;

7.

Second Brain ;

8.

anciens events ou historiques.

Le Second Brain ne doit jamais écraser une décision validée du run actuel.

14. Rapports structurés

14.1 Subagent Report

Chaque sous-agent produit un rapport structuré.

Champs minimum :

•

agent ;

•

task ;

•

summary ;

•

findings ;

•

recommendations ;

•

decisions_proposed ;

•

risks ;

•

blockers ;

•

artifacts_created ;

•

evidence ;

•

second_brain_candidates.

Objectif : permettre au supervisor de comprendre le résultat sans relire la session brute.

28

14.2 Supervisor Rollup Report

Chaque agent niveau 1 produit un rollup report à la fin d’une Work Session significative.

Agents concernés :

•

Product Supervisor ;

•

CTO Supervisor ;

•

Marketing Supervisor ;

•

Review Supervisor ;

•

Project Director si nécessaire.

Champs minimum :

•

supervisor ;

•

phase ;

•

subagents_used ;

•

synthesis ;

•

validated_findings ;

•

decisions_proposed ;

•

decisions_to_arbitrate ;

•

risks ;

•

blockers ;

•

open_questions ;

•

artifacts_created ;

•

second_brain_candidates ;

•

recommended_next_action.

14.3 Decision Packet

Toute décision importante doit être structurée.

Champs minimum :

•

title ;

•

description ;

•

decision_type ;

•

status ;

•

owner ;

•

rationale ;

•

alternatives_considered ;

•

risks ;

•

impacted_artifacts ;

•

supersedes_decision_id si applicable.

29

14.4 Review Report

La review doit produire :

•

contradictions ;

•

risks ;

•

missing elements ;

•

quality scores ;

•

recommended iterations ;

•

final recommendation.

Scores possibles :

•

brief alignment ;

•

product clarity ;

•

technical feasibility ;

•

marketing coherence ;

•

artifact consistency ;

•

risk level ;

•

decision quality ;

•

overall quality.

15. Second Brain

15.1 Rôle

Le Second Brain est une mémoire longue de type Obsidian Vault.

Il sert à stocker les connaissances stables, condensées et réutilisables, afin d’éviter que les agents relisent

constamment :

•

tout le code ;

•

toutes les PR ;

•

l’historique du run ;

•

les anciennes discussions ;

•

les décisions déjà prises ;

•

les invariants du repo.

PostgreSQL reste la source de vérité opérationnelle.

Le Second Brain sert de couche de connaissance longue.

30

15.2 Types de notes

Types supportés :

•

•

•

•

•

•

•

DEC  : décision ;
INV  : invariant, règle ou contrainte ;
BRN  : brainstorm, idée, piste ;
GOT  : gotcha, risque, piège ;
PAT  : pattern réutilisable ;
RUN  : résumé de run ;
AGT  : playbook agent.

15.3 Agents autorisés à proposer updates

En V1, les updates Second Brain sont principalement déclenchées par :

•

Project Director ;

•

Product Supervisor ;

•

CTO Supervisor ;

•

Marketing Supervisor ;

•

Review Supervisor.

Les sous-agents peuvent proposer des candidats dans leurs rapports, mais le supervisor décide ce qui

mérite d’être envoyé.

15.4 SecondBrainAdapter

Le SecondBrainAdapter doit :

•

recevoir un payload structuré ;

•

recevoir des knowledge atoms ;

•

dédupliquer ;

•

créer ou mettre à jour des notes ;

•

relier aux MOC ;

•

mettre à jour le SOTU si nécessaire ;

•

retourner un rapport d’écriture.

15.5 Knowledge Atom

Un knowledge atom contient :

•

type ;

•

title ;

•

summary ;

•

rationale ;

•

status ;

31

•

source ;

•

source_id ;

•

agent ;

•

tags ;

•

alternatives si applicable ;

•

linked_artifacts ;

•

linked_decisions.

15.6 MOC

MOC possibles :

•

•

•

•

•

•

•

MOC - Architecture

MOC - Product Decisions

MOC - Agent Orchestration

MOC - Sandbox

MOC - Context Management

MOC - Repo Invariants

MOC - Metrics and Observability

Chaque note doit être liée à au moins un MOC.

15.7 State of the Union

Le SOTU doit être un snapshot courant, pas un journal infini.

Les historiques détaillés restent dans PostgreSQL ou dans des timelines séparées.

15.8 Skill externe

Le vrai skill Second Brain sera intégré plus tard.

La V1 doit préparer l’adapter, mais ne doit pas dépendre du skill réel pour fonctionner.

16. Harness et sandbox

16.1 Harness

Le harness principal est construit maison autour de LangGraph.

Il est responsable de :

•

exécution des graphs ;

•

coordination agents ;

32

•

gestion Work Sessions ;

•

discussions ;

•

Goal Engine ;

•

Context Broker ;

•

tools ;

•

sandboxes ;

•

events ;

•

metrics ;

•

persistence ;

•

dashboard state.

16.2 Pourquoi ne pas reprendre un harness complet

Codex, Pi Agent Harness ou Deep Agents ne sont pas repris comme cœur global.

Décision :

•

LangGraph custom = cœur ;

•

Pi Agent Harness = audit de composants réutilisables ;

•

Deep Agents = inspiration de patterns ;

•

Docker Sandboxes = sandbox V1 ;

•

OpenRouter = LLM gateway.

16.3 Pi Agent Harness

Pi Agent Harness doit être étudié pour :

•

tool calling ;

•

runtime agent ;

•

providers LLM ;

•

compaction ;

•
•

session handling ;
CLI ;

•

filesystem/context patterns.

Mais Pi ne doit pas imposer l’architecture de Charlotte.

16.4 Deep Agents

Deep Agents doit être étudié pour :

•

agents longs ;

•

planning ;

•

subagents ;

•

isolation contextuelle ;

•

context management.

33

Mais Charlotte garde un contrôle low-level.

17. Docker Sandboxes

17.1 Choix V1

Docker Sandboxes est le provider sandbox principal de la V1.

Un fallback LocalDockerProvider peut exister, mais la cible V1 reste Docker Sandboxes.

17.2 Sandbox Manager

Le Sandbox Manager expose une interface :

•

create_session ;

•

run_command ;

•

read_file ;

•

write_file ;

•

list_files ;

•

get_artifacts ;

•

snapshot ;

•

destroy.

17.3 SandboxProvider

Providers envisagés :

•

DockerSandboxesProvider ;

•

LocalDockerProvider fallback ;

•

AioSandboxProvider plus tard ;

•

OpenShellProvider plus tard ;

•

E2B / Daytona plus tard ;

•

Firecracker / Kubernetes plus tard.

17.4 Capabilities

Charlotte utilise des capabilities dynamiques plutôt que des permissions rigides par agent.

Capabilities possibles :

•

•

•

•

read_artifacts

write_artifacts

read_repo

write_workspace

34

•

•

•

•

•

•

•

•

•

•

•

•

•

run_shell

run_tests

install_packages

web_search

network_access

access_secrets

git_commit

git_push

deploy

get_state_digest

get_recent_events

get_metrics_snapshot

write_event

17.5 Presets

Presets possibles :

•

•

•

•

•

•

context_only

research

repo_review

prototype

dev_exec

dangerous_manual_only

Ils sont modifiables et ne doivent pas bloquer l’expérimentation.

17.6 Capabilities sensibles

Désactivées par défaut :

•

accès secrets ;

•

déploiement ;

•

push direct sur branche protégée ;

•

merge PR ;

•

force push ;

•

suppression destructive ;

•

accès réseau libre.

17.7 Logs sandbox

Chaque session sandbox logge :

•

provider ;

•

config ;

•

agent ;

35

•

action ;

•

capabilities ;

•

commandes ;

•

stdout/stderr previews ;

•

fichiers modifiés ;

•

artefacts créés ;

•

durée ;

•

exit code ;

•

erreurs.

18. GitHub et repo integration

18.1 Support V1

Charlotte doit supporter :

•

repo local ;

•

GitHub API ;

•

lecture PR ;

•

lecture diff ;

•

création de branche ;

•

commit automatique ;

•

push automatique ;

•

création ou mise à jour de PR ;

•

commentaires PR.

18.2 Actions autorisées automatiquement

Autorisé :

•

lire repo ;

•

explorer PR ;

•

créer branche dédiée ;

•

modifier workspace sandbox ;

•

commit sur branche dédiée ;

•

push sur branche dédiée ;

•

ouvrir PR ;

•

mettre à jour PR ;

•

commenter PR.

36

18.3 Actions interdites automatiquement

Interdit :

•

push direct sur  main  ou  master  ;

•

force push ;

•

merge PR ;

•

suppression branche protégée ;

•

déploiement ;

•

accès secrets.

19. Stack technique

19.1 Nom

Projet : Charlotte

19.2 Monorepo

Charlotte est un monorepo.

Structure :

charlotte/

├── apps/
│   ├── dashboard/
│   └── orchestrator/
├── packages/
│   ├── prompts/
│   ├── shared-schemas/
│   └── config/
├── infra/
│   ├── docker-compose.yml
│   ├── docker/
│   └── db/
├── docs/
│   ├── prd/
│   ├── architecture/
│   ├── decisions/
│   └── implementation/
├── scripts/
├── .env.example

37

├── README.md
└── package.json

19.3 Dashboard

Stack :

•

Next.js ;

•

TypeScript ;

•

Tailwind CSS ;

•

shadcn/ui ;

•

Prisma ;

•

PostgreSQL.

19.4 Orchestrator

Stack :

•

Python ;

•

FastAPI ;

•

LangGraph ;

•

SQLAlchemy ;

•

Dramatiq ;

•

Redis ;

•

OpenRouter ;

•

Docker Sandboxes ;

•

Pydantic.

19.5 Queue

Queue V1 :

•

Dramatiq ;

•

Redis.

Jobs prévus :

•

start_run ;

•

continue_run ;

•

run_work_session ;

•

run_agent_session ;

•

run_discussion ;

•

run_review ;

•

run_context_compression ;

•

run_second_brain_update ;

•

run_sandbox_task.

38

19.6 Communication

Modèle hybride :

Dashboard → FastAPI → enqueue Dramatiq job
Worker → PostgreSQL
Dashboard → PostgreSQL

Le dashboard observe depuis PostgreSQL.

19.7 DB access

Dashboard :

•

Prisma.

Orchestrator :

•

SQLAlchemy.

Contrats :

•

Prisma schema pour DB ;

•

Pydantic pour payloads ;

•

OpenAPI pour API ;

•

JSON Schema pour contrats critiques.

19.8 OpenRouter

OpenRouter est la gateway LLM principale.

La V1 doit supporter une configuration fine par rôle.

Exemple :

models:

project_director:

primary: ""

fallback: ""

product_supervisor:

primary: ""

fallback: ""

cto_supervisor:

primary: ""

fallback: ""

39

marketing_supervisor:

primary: ""

fallback: ""

review_supervisor:

primary: ""

fallback: ""

subagent_default:

primary: ""

fallback: ""

critic:

primary: ""

fallback: ""

context_compressor:

primary: ""

fallback: ""

Les modèles exacts seront choisis lors de l’implémentation.

19.9 LangSmith

LangSmith est optionnel.

L’observabilité principale est maison via PostgreSQL + dashboard.

LangSmith doit être activable par variable d’environnement.

20. Structure du repo

20.1 Dashboard

apps/dashboard/

├── app/
│   ├── page.tsx
│   ├── runs/
│   │   ├── page.tsx
│   │   └── [runId]/
│   │       ├── page.tsx
│   │       ├── goals/page.tsx
│   │       ├── agents/page.tsx
│   │       ├── timeline/page.tsx
│   │       ├── artifacts/page.tsx
│   │       ├── discussions/page.tsx
│   │       ├── metrics/page.tsx

40

│   │       └── sandboxes/page.tsx
│   └── api/
│       ├── runs/
│       ├── artifacts/
│       ├── goals/
│       └── orchestrator/
├── components/
│   ├── ui/
│   ├── layout/
│   ├── runs/
│   ├── agents/
│   ├── goals/
│   ├── timeline/
│   ├── metrics/
│   └── artifacts/
├── lib/
│   ├── prisma.ts
│   ├── api.ts
│   ├── formatters.ts
│   └── constants.ts
├── prisma/
│   ├── schema.prisma
│   └── migrations/
├── public/
├── package.json
└── next.config.ts

20.2 Orchestrator

apps/orchestrator/

├── charlotte/
│   ├── main.py
│   ├── api/
│   │   ├── routes_runs.py
│   │   ├── routes_health.py
│   │   └── routes_control.py
│   ├── workers/
│   │   ├── broker.py
│   │   ├── jobs.py
│   │   └── tasks/
│   ├── graph/
│   │   ├── builder.py
│   │   ├── state.py
│   │   ├── nodes.py
│   │   ├── edges.py

41

│   │   └── runtime.py
│   ├── agents/
│   │   ├── base.py
│   │   ├── registry.py
│   │   ├── project_director.py
│   │   ├── product/
│   │   ├── cto/
│   │   ├── marketing/
│   │   ├── review/
│   │   └── control_plane/
│   ├── context/
│   │   ├── broker.py
│   │   ├── packs.py
│   │   ├── compressor.py
│   │   ├── role_snapshots.py
│   │   └── retrieval.py
│   ├── goals/
│   │   ├── engine.py
│   │   ├── triggers.py
│   │   ├── validators.py
│   │   └── status.py
│   ├── discussions/
│   │   ├── manager.py
│   │   ├── rounds.py
│   │   └── protocols.py
│   ├── sandbox/
│   │   ├── manager.py
│   │   ├── providers/
│   │   │   ├── base.py
│   │   │   ├── docker_sandboxes.py
│   │   │   └── local_docker.py
│   │   └── capabilities.py
│   ├── tools/
│   │   ├── registry.py
│   │   ├── context_tools.py
│   │   ├── artifact_tools.py
│   │   ├── repo_tools.py
│   │   ├── github_tools.py
│   │   ├── web_tools.py
│   │   ├── sandbox_tools.py
│   │   └── second_brain_tools.py
│   ├── llm/
│   │   ├── openrouter.py
│   │   ├── model_router.py
│   │   ├── usage.py
│   │   └── config.py

42

│   ├── persistence/
│   │   ├── db.py
│   │   ├── models.py
│   │   ├── repositories/
│   │   └── event_store.py
│   ├── metrics/
│   │   ├── collector.py
│   │   ├── calculators.py
│   │   └── snapshots.py
│   ├── second_brain/
│   │   ├── adapter.py
│   │   ├── atoms.py
│   │   └── vault_client.py
│   └── config/
│       ├── settings.py
│       └── logging.py
├── tests/
├── pyproject.toml
└── README.md

20.3 Prompts

packages/prompts/

├── agents/
│   ├── project_director.md
│   ├── product_supervisor.md
│   ├── cto_supervisor.md
│   ├── marketing_supervisor.md
│   ├── review_supervisor.md
│   ├── subagents/
│   └── control_plane/
├── output_contracts/
│   ├── subagent_report.md
│   ├── supervisor_rollup_report.md
│   ├── decision_packet.md
│   ├── context_pack.md
│   └── review_report.md
├── discussions/
│   ├── round_protocol.md
│   ├── cross_team_discussion.md
│   └── arbitration.md
└── second_brain/
    └── second_brain_update.md

43

20.4 Shared schemas

packages/shared-schemas/

├── openapi/
│   └── orchestrator.openapi.json
├── json-schema/
│   ├── context_pack.schema.json
│   ├── subagent_report.schema.json
│   ├── supervisor_rollup.schema.json
│   ├── decision.schema.json
│   ├── artifact.schema.json
│   ├── knowledge_atom.schema.json
│   └── metrics.schema.json
└── README.md

20.5 Config

packages/config/

├── models.yaml
├── agents.yaml
├── capabilities.yaml
├── goals.yaml
├── triggers.yaml
├── sandbox.yaml
├── observability.yaml
├── autonomy.yaml
└── dashboard.yaml

20.6 Infra

infra/

├── docker-compose.yml
├── docker/
│   ├── dashboard.Dockerfile
│   ├── orchestrator.Dockerfile
│   └── worker.Dockerfile
├── db/
│   ├── init.sql
│   └── seed/
└── redis/

44

20.7 Docs

docs/

├── prd/
│   └── PRD.md
├── architecture/
│   ├── overview.md
│   ├── goal_engine.md
│   ├── context_broker.md
│   ├── sandbox.md
│   ├── second_brain.md
│   └── data_model.md
├── decisions/
│   ├── DEC-001-monorepo.md
│   ├── DEC-002-postgresql-source-of-truth.md
│   ├── DEC-003-docker-sandboxes.md
│   └── DEC-004-goal-driven-run.md
└── implementation/
    ├── setup.md
    ├── local_dev.md
    └── first_run.md

21. Modèle de données PostgreSQL / Prisma

La V1 doit intégrer l’ensemble du modèle de données.

21.1 Tables V1

Tables obligatoires :

•

•

•

•

•

•

•

•

•

•

•

•

runs

agents

agent_sessions

work_sessions

goals

goal_status_history

events

workflow_actions

triggers

decisions

artifacts

artifact_versions

45

•

•

•

•

•

•

•

•

•

•

•

•

discussions

discussion_rounds

context_packs

role_snapshots

tool_calls

sandbox_sessions

sandbox_commands

model_calls

metrics_snapshots

knowledge_atoms

second_brain_updates

capability_grants

21.2 runs

Champs :

•

id ;

•

title ;

•

initial_prompt ;

•

mode ;

•

status ;

•

global_goal ;

•

config ;

•

started_at ;

•

ended_at ;

•

budget_tokens ;

•

budget_cost ;

•

budget_time_seconds ;

•

final_summary ;

•

stop_reason ;

•

created_at ;

•

updated_at.

Statuts :

•

created ;

•

running ;

•

paused ;

•

completed ;

•

failed ;

•

cancelled ;

•

stopped_by_budget ;

•

stopped_by_user.

46

21.3 agents

Champs :

•

id ;

•

name ;

•

role ;

•

level ;

•

agent_type ;

•

description ;

•

default_model ;

•

default_capabilities ;

•

config ;

•

created_at ;

•

updated_at.

21.4 agent_sessions

Champs :

•

id ;

•

run_id ;

•

agent_id ;

•

work_session_id ;

•

context_pack_id ;

•

status ;

•

input_summary ;

•

output_summary ;

•

output_payload ;

•

started_at ;

•

ended_at ;

•

token_input ;

•

token_output ;

•

cost_estimate.

21.5 work_sessions

Champs :

•

id ;

•

run_id ;

•

owner_agent_id ;

•

goal_id ;

•

title ;

•

status ;

•

summary ;

•

started_at ;

47

•

ended_at ;

•

rollup_report.

21.6 goals

Champs :

•

id ;

•

run_id ;

•

parent_goal_id ;

•

title ;

•

description ;

•

status ;

•

priority ;

•

owner_agent_id ;

•

participants ;

•

validation_criteria ;

•

blockers ;

•

created_by ;

•

created_at ;

•

updated_at ;

•

validated_at.

21.7 goal_status_history

Champs :

•

id ;

•

goal_id ;

•

previous_status ;

•

new_status ;

•
•

reason ;
changed_by ;

•

created_at.

21.8 events

Append-only.

Champs :

•

id ;

•

run_id ;

•

source_type ;

•

source_id ;

•

event_type ;

•

summary ;

48

•

payload ;

•

created_at.

Event types exemples :

•

run_started ;

•

goal_created ;

•

goal_status_changed ;

•

agent_started ;

•

agent_completed ;

•

tool_called ;

•

artifact_created ;

•

decision_proposed ;

•

decision_validated ;

•

discussion_started ;

•
•

discussion_completed ;
sandbox_command_executed ;

•

context_pack_created ;

•

second_brain_update_created.

21.9 workflow_actions

Champs :

•

id ;

•

run_id ;

•

trigger_id ;

•

action_type ;

•

requested_by ;

•

assigned_to ;

•

status ;

•

reason ;

•

input_payload ;

•

output_payload ;

•

started_at ;

•

ended_at ;

•

created_at.

Action types :

•

work_session ;

•

subagent_task ;

•

cross_team_discussion ;

•

research_task ;

•

repo_exploration ;

•

prototype_task ;

•

review_task ;

•

decision_arbitration ;

49

•

context_compression ;

•

second_brain_update ;

•

run_finalization.

21.10 triggers

Champs :

•

id ;

•

run_id ;

•

trigger_type ;

•

source_type ;

•

source_id ;

•

status ;

•

reason ;

•

payload ;

•

created_at ;

•

resolved_at.

21.11 decisions

Champs :

•

id ;

•

run_id ;

•

goal_id ;

•

title ;

•

description ;

•

status ;

•

decision_type ;

•

owner_agent_id ;

•
•

rationale ;
alternatives_considered ;

•

supersedes_decision_id ;

•

created_at ;

•

validated_at.

Statuts :

•

proposed ;

•

validated ;

•

rejected ;

•

superseded ;

•

deprecated.

50

Types :

•

product ;

•

technical ;

•

marketing ;

•

architecture ;

•

workflow ;

•

sandbox ;

•

context ;

•

second_brain.

21.12 artifacts

Champs :

•

id ;

•

run_id ;

•

name ;

•

artifact_type ;

•

owner_agent_id ;

•

current_version_id ;

•

created_at ;

•

updated_at.

21.13 artifact_versions

Champs :

•

id ;

•

artifact_id ;

•

version_number ;

•
•

title ;
content ;

•

content_format ;

•

summary ;

•

created_by_agent_id ;

•

created_at.

21.14 discussions

Champs :

•

id ;

•

run_id ;

•

goal_id ;

•

title ;

•

objective ;

51

•

status ;

•

participants ;

•

budget_tokens ;

•

max_rounds ;

•

summary ;

•

decision_output ;

•

started_at ;

•

ended_at.

21.15 discussion_rounds

Champs :

•

id ;

•

discussion_id ;

•

round_number ;

•

round_type ;

•

summary ;

•

messages_payload ;

•

tool_calls_payload ;

•

created_at.

21.16 context_packs

Champs :

•

id ;

•

run_id ;

•

agent_id ;

•

goal_id ;

•

context_type ;

•
•

input_sources ;
content ;

•

token_estimate ;

•

created_by ;

•

created_at.

Types :

•

task ;

•

continuation ;

•

discussion ;

•

supervisor_review ;

•

second_brain_update.

52

21.17 role_snapshots

Champs :

•

id ;

•

run_id ;

•

role ;

•

content ;

•

token_estimate ;

•

created_at ;

•

supersedes_snapshot_id.

21.18 tool_calls

Champs :

•

id ;

•

run_id ;

•

agent_session_id ;

•

tool_name ;

•

input_payload ;

•

output_summary ;

•

output_payload ;

•

status ;

•

started_at ;

•

ended_at ;

•

duration_ms.

21.19 sandbox_sessions

Champs :

•

id ;

•

run_id ;

•

agent_session_id ;

•

provider ;

•

status ;

•

capabilities ;

•

config ;

•

started_at ;

•

ended_at.

Provider V1 :

•

docker_sandboxes.

53

21.20 sandbox_commands

Champs :

•

id ;

•

sandbox_session_id ;

•

command ;

•

status ;

•

exit_code ;

•

stdout_preview ;

•

stderr_preview ;

•

files_changed ;

•

artifacts_created ;

•

duration_ms ;

•

created_at.

21.21 model_calls

Champs :

•

id ;

•

run_id ;

•

agent_session_id ;

•

provider ;

•

model ;

•

input_tokens ;

•

output_tokens ;

•

cost_estimate ;

•

latency_ms ;

•

params ;

•

status ;

•

created_at.

Provider V1 :

•

openrouter.

21.22 metrics_snapshots

Champs :

•

id ;

•

run_id ;

•

scope_type ;

•

scope_id ;

•

metrics ;

•

created_at.

54

21.23 knowledge_atoms

Champs :

•

id ;

•

run_id ;

•

source_type ;

•

source_id ;

•

atom_type ;

•

title ;

•

summary ;

•

status ;

•

tags ;

•

payload ;

•

created_by_agent_id ;

•

created_at.

Types :

•

DEC ;

•

INV ;

•

BRN ;

•

GOT ;

•

PAT ;

•

RUN ;

•

AGT.

21.24 second_brain_updates

Champs :

•

id ;

•

run_id ;

•

status ;

•

input_atoms ;

•

created_notes ;

•

updated_notes ;

•

skipped_duplicates ;

•

warnings ;

•

created_at.

21.25 capability_grants

Champs :

•

id ;

•

run_id ;

55

•

agent_session_id ;

•

workflow_action_id ;

•

requested_capabilities ;

•

granted_capabilities ;

•

denied_capabilities ;

•

reason ;

•

created_at.

22. Dashboard

22.1 Rôle

Le dashboard est un cockpit de laboratoire.

Il doit permettre d’observer et comparer les runs.

22.2 Pages V1

Pages :

•

•

•

•

•

•

•

•

•

/runs

/runs/[runId]

/runs/[runId]/goals

/runs/[runId]/agents

/runs/[runId]/timeline

/runs/[runId]/artifacts

/runs/[runId]/discussions

/runs/[runId]/metrics

/runs/[runId]/sandboxes

22.3 Vue run overview

Doit afficher :

•

status du run ;

•

objectif global ;

•

coût ;

•

tokens ;

•

durée ;

•

objectifs validés ;

•

objectifs bloqués ;

•

agents actifs ;

•

dernières actions ;

•

stop reason ;

56

•

score qualité.

22.4 Vue goals

Doit afficher :

•

objectifs ;

•

statuts ;

•

priorités ;

•

owners ;

•

participants ;

•

blockers ;

•

critères de validation ;

•

décisions liées ;

•

artefacts liés.

22.5 Vue agents

Doit afficher :

•

agents disponibles ;

•

agents activés ;

•

sessions ;

•

coûts par agent ;

•

tokens par agent ;

•

outputs ;

•

taux d’erreurs ;

•

actions déclenchées.

22.6 Vue timeline

Doit afficher :

•

event log ;

•

triggers ;

•

workflow actions ;

•

décisions ;

•

artefacts ;

•

discussions ;

•

sandbox events ;

•

model calls.

57

22.7 Vue artifacts

Doit afficher :

•

artefacts ;

•

versions ;

•

auteurs ;

•

summaries ;

•

contenu ;

•

liens vers décisions.

22.8 Vue discussions

Doit afficher :

•

discussions ;

•

participants ;

•

rounds ;

•

summaries ;

•

décisions proposées ;

•

tool calls ;

•

coûts.

22.9 Vue metrics

Doit afficher :

•

coût total ;

•

tokens ;

•

appels modèles ;

•

appels outils ;

•

temps ;

•

agents coûteux ;

•

contradictions ;

•

décisions ;

•

objectifs ;

•

scores ;

•

comparaison entre runs.

22.10 Vue sandboxes

Doit afficher :

•

sessions sandbox ;

•

provider ;

•

capabilities ;

58

•

commandes ;

•

stdout/stderr ;

•

fichiers modifiés ;

•

artefacts ;

•

exit codes ;

•

durée.

23. Observabilité

23.1 Principe

Charlotte doit fournir une observabilité poussée dès la V1.

Tout événement significatif doit être traçable.

23.2 À tracer

À tracer :

•

events ;

•

goals ;

•

goal status history ;

•

triggers ;

•

workflow actions ;

•

agent sessions ;

•

work sessions ;

•

context packs ;

•

role snapshots ;

•

decisions ;

•

artifacts ;

•

tool calls ;

•

model calls ;

•

sandbox sessions ;

•

sandbox commands ;

•

capability grants ;

•

metrics snapshots ;

•

knowledge atoms ;

•

second brain updates.

23.3 Questions auxquelles le système doit répondre

Charlotte doit permettre de répondre à :

•

pourquoi cette action a été lancée ?

59

•

quel agent a déclenché quoi ?

•

quel contexte a été injecté ?

•

quel modèle a été utilisé ?

•

combien cela a coûté ?

•

quels tools ont été appelés ?

•

quelle sandbox a été utilisée ?

•

pourquoi cet objectif est bloqué ?

•

quelle décision a remplacé une autre ?

•

quelles contradictions ont été détectées ?

•

quel agent est le plus coûteux ?

•

quel agent est le plus utile ?

•

quel workflow donne les meilleurs résultats ?

23.4 Exports

Exports V1 :

•

rapport Markdown ;

•

JSON complet du run ;

•

CSV métriques ;

•

timeline ;

•

artefacts ;

•

décisions ;

•

logs structurés ;

•

Second Brain candidates.

24. Configuration

24.1 Principe

Aucun paramètre important ne doit être codé en dur.

24.2 Variables d’environnement

.env.example  doit inclure :

DATABASE_URL=

REDIS_URL=

OPENROUTER_API_KEY=

GITHUB_TOKEN=

LANGSMITH_ENABLED=false

LANGSMITH_API_KEY=

SECOND_BRAIN_ENABLED=false

60

SECOND_BRAIN_VAULT_PATH=

SANDBOX_PROVIDER=docker_sandboxes

LOG_LEVEL=debug

ENVIRONMENT=development

24.3 Fichiers de config

Fichiers :

•

•

•

•

•

•

•

•

•

models.yaml

agents.yaml

capabilities.yaml

goals.yaml

triggers.yaml

sandbox.yaml

observability.yaml

autonomy.yaml

dashboard.yaml

24.4 Configuration par run

Chaque run doit stocker sa configuration effective :

•

mode d’orchestration ;

•

agents activés ;

•

modèles utilisés ;

•

budgets ;

•

thresholds ;

•

capabilities ;

•

sandbox provider ;

•

autonomie Git ;

•

LangSmith ;

•

Second Brain ;

•

dashboard flags.

25. Sécurité et garde-fous

25.1 Principes

Charlotte doit permettre l’autonomie expérimentale, mais éviter les actions dangereuses.

61

25.2 Interdits V1

Interdit automatiquement :

•

accès secrets ;

•

déploiement production ;

•

merge PR ;

•

push direct main/master ;

•

force push ;

•

suppression destructive ;

•

accès réseau libre non contrôlé ;

•

accès libre au filesystem hôte.

25.3 Autorisé V1

Autorisé automatiquement :

•

lecture repo ;

•

exploration PR ;

•

recherche web via tool ;

•

sandbox execution ;

•

prototype ;

•

modification workspace sandbox ;

•

commit branche dédiée ;

•

push branche dédiée ;

•

création PR ;

•

commentaire PR.

25.4 Auditabilité

Chaque action sensible doit être loggée avec :

•

agent ;

•

run ;

•

action ;

•

capabilities ;

•

justification ;

•

résultat ;

•

erreur éventuelle.

62

26. Critères d’acceptation V1

26.1 Fonctionnel

La V1 est acceptable si :

•

un utilisateur peut lancer un run depuis le dashboard ou l’API ;

•

un objectif global est créé ;

•

des objectifs secondaires sont créés ;

•

les agents niveau 1 peuvent ouvrir des Work Sessions ;

•

les sous-agents peuvent produire des reports ;

•

les supervisors peuvent produire des rollup reports ;

•

une discussion structurée peut être lancée ;

•

le Context Broker produit des Context Packs ;

•

les model calls passent par OpenRouter ;

•

les events sont écrits en PostgreSQL ;

•

les artefacts sont versionnés ;

•

les métriques sont calculées ;

•

Docker Sandboxes est intégré ;

•

GitHub/repo integration fonctionne au moins en mode lecture ;

•

commit/push sur branche dédiée est possible ;

•

SecondBrainAdapter accepte des knowledge atoms ;

•

le dashboard affiche le run ;

•

le run peut se finaliser avec un rapport final.

26.2 Observabilité

La V1 est acceptable si le dashboard permet de visualiser :

•

runs ;

•

goals ;

•

events ;

•

agents ;

•

work sessions ;

•

discussions ;

•

artifacts ;

•

decisions ;

•

context packs ;

•

tool calls ;

•

model calls ;

•

sandbox sessions ;

•

metrics snapshots ;

•

second brain updates.

63

26.3 Configuration

La V1 est acceptable si :

•

modèles configurables ;

•

agents configurables ;

•

capabilities configurables ;

•

budgets configurables ;

•

triggers configurables ;

•

sandbox provider configurable ;

•

logging configurable ;

•

autonomie Git configurable.

26.4 Expérimentation

La V1 est acceptable si elle permet de comparer au moins deux runs sur :

•

coût ;

•

durée ;

•

tokens ;

•

nombre d’appels agents ;

•

nombre d’appels tools ;

•

nombre de discussions ;

•

nombre d’objectifs validés ;

•

score qualité ;

•

contradictions ;

•

décisions prises.

27. Backlog technique initial

T-001 — Créer monorepo Charlotte

Créer structure :

•

apps/dashboard ;

•

apps/orchestrator ;

•

packages/prompts ;

•

packages/shared-schemas ;

•

packages/config ;

•

infra ;

•

docs ;

•

scripts.

64

T-002 — Config Docker Compose

Services :

•

PostgreSQL ;

•

Redis ;

•

dashboard ;

•

orchestrator-api ;

•

orchestrator-worker.

T-003 — Prisma schema

Créer toutes les tables V1.

T-004 — SQLAlchemy models

Créer modèles Python alignés avec Prisma.

T-005 — FastAPI orchestrator

Endpoints :

•

health ;

•

start_run ;

•

get_run_status ;

•

control actions.

T-006 — Dramatiq queue

Configurer Redis + Dramatiq.

T-007 — Event Store

Créer Event Logger append-only.

T-008 — Agent Registry

Définir agents V1.

T-009 — OpenRouter Client

Créer client LLM avec model routing et usage tracking.

65

T-010 — Context Broker

Créer génération Context Packs.

T-011 — Goal Engine

Créer goals, statuts, triggers, actions.

T-012 — Work Sessions

Créer logique sessions supervisor.

T-013 — Subagent Reports

Créer output contract + validation.

T-014 — Supervisor Rollup Reports

Créer output contract + validation.

T-015 — Discussion Manager

Créer discussions structurées en rounds.

T-016 — Docker Sandboxes Provider

Implémenter provider principal.

T-017 — Capabilities System

Créer capabilities, grants, logs.

T-018 — GitHub / Repo Tools

Lecture repo, PR, diff, branche, commit, push, PR.

T-019 — Artifact Manager

Créer artefacts versionnés.

T-020 — Metrics Collector

Créer métriques et snapshots.

66

T-021 — Dashboard Runs

Créer pages runs.

T-022 — Dashboard Goals

Créer pages objectifs.

T-023 — Dashboard Timeline

Créer event timeline.

T-024 — Dashboard Agents

Créer vue agents/sessions/coûts.

T-025 — Dashboard Artifacts

Créer vue artefacts/versioning.

T-026 — Dashboard Discussions

Créer vue discussions/rounds.

T-027 — Dashboard Metrics

Créer vue métriques/comparaison.

T-028 — Dashboard Sandboxes

Créer vue sandbox sessions.

T-029 — SecondBrainAdapter

Créer interface knowledge atoms → update payload.

T-030 — Export Run

Exporter JSON, Markdown, CSV.

67

28. Décisions d’architecture validées

DEC-001 — Monorepo

Charlotte est un monorepo.

DEC-002 — PostgreSQL source de vérité

PostgreSQL est la source opérationnelle du système.

DEC-003 — Dashboard Next.js

Le dashboard utilise Next.js, TypeScript, Tailwind, shadcn/ui et Prisma.

DEC-004 — Orchestrator Python

L’orchestrateur utilise Python, FastAPI, LangGraph, SQLAlchemy, Dramatiq.

DEC-005 — Queue V1

Dramatiq + Redis sont intégrés dès la V1.

DEC-006 — OpenRouter

OpenRouter est la gateway LLM principale.

DEC-007 — Docker Sandboxes

Docker Sandboxes est le provider sandbox principal.

DEC-008 — Goal-driven

Le run est goal-driven, pas pipeline-driven.

DEC-009 — Context Broker

Chaque agent reçoit un Context Pack contrôlé.

DEC-010 — Second Brain

Le Second Brain est une mémoire longue optionnelle, non source de vérité opérationnelle.

68

DEC-011 — Observability first

La V1 inclut toute l’observabilité dès le départ.

DEC-012 — Git autonomie encadrée

Commit/push automatiques autorisés sur branche dédiée, mais merge et push direct main interdits.

29. Points ouverts

Certains points restent à préciser pendant l’implémentation :

1.

Choix exact des modèles OpenRouter par agent.

2.

Protocole exact Docker Sandboxes après test technique.

3.

Contenu exact du vrai skill Second Brain.

4.

Design UI détaillé du dashboard.

5.

Schéma Prisma ligne par ligne.

6.

Format final des prompts agents.

7.

Niveau de scoring qualité initial.

8.

Paramètres de comparaison entre runs.

9.

Stratégie de test automatique.

10.

Structure exacte des exports.

Ces points ne bloquent pas le lancement de l’implémentation V1.

30. Résumé final

Charlotte V1 doit être une plateforme expérimentale complète, observable et configurable pour tester

l’orchestration multi-agents hiérarchique.

Elle doit permettre :

•

de lancer des runs goal-driven ;

•

de simuler une organisation projet ;

•

de faire travailler des agents spécialisés ;

•

de déclencher discussions, recherches, prototypes et reviews ;

•

de gérer le contexte avec précision ;

•

de mesurer coûts et qualité ;

•

de tracer tout le fonctionnement ;

•

d’intégrer Docker Sandboxes ;

•

d’utiliser OpenRouter ;

•

de préparer une mémoire longue Second Brain ;

69

•

d’observer le système dans un dashboard complet ;

•

de comparer plusieurs stratégies d’orchestration.

La V1 doit être ambitieuse dès le départ, car Charlotte est conçu comme un projet de type lab : le but est

d’apprendre, mesurer, itérer et comprendre profondément ce qui marche ou non dans les architectures

multi-agents.

70

