# Roadmap

- v0.1 : architecture logique, sept couches, trois plans transverses.
- v0.2 : contrats, exemples fictifs, validation locale et CI à exécuter après import.
- v0.3 : prototype local Control Plane livré ; intégration IAM, contrôle distribué et audit externe à réaliser avant production.
- v0.4 : pilotes locaux RUN, BUILD et BUSINESS avec export Evidence et import expérimental dans Knowledge Factory pour préparer des propositions de connaissances.
- v0.5 : rapport d’assurance hors ligne pour les exports Evidence, mesures d’exploitation du Control Plane local et validation de la boucle d’apprentissage.
- v0.9 : revue externe, interopérabilité et recette multi-domaines.
- v1.0 : spécification stabilisée, guide d'adoption et gouvernance du référentiel.

## Raccordement proposé aux accélérateurs existants

| Projet | Contrats à expérimenter |
|---|---|
| Enterprise Agent Gateway (Foundry/APIM) | Agent, Capability, Delegation, Policy, Evidence |
| Agentic Knowledge Factory | Evidence pour l’import local de la v0.4. KnowledgeAsset, Context et LearningEvent pour la suite |
| Atelier ADLC | Intent, Action, Evidence |
| Azure SRE Agent | Action, Evidence, LearningEvent |
