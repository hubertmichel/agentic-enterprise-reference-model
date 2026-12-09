# Roadmap

- v0.1 : architecture logique, sept couches, trois plans transverses.
- v0.2 : contrats, exemples fictifs, validation locale et CI à exécuter après import.
- v0.3 : prototype local Control Plane livré ; intégration IAM, contrôle distribué et audit externe à réaliser avant production.
- v0.4 : pilote RUN local avec export Evidence, puis implémentations de référence BUILD et BUSINESS et intégration de Knowledge Factory.
- v0.5 : assurance, mesures et boucle d'apprentissage validée.
- v0.9 : revue externe, interopérabilité et recette multi-domaines.
- v1.0 : spécification stabilisée, guide d'adoption et gouvernance du référentiel.

## Raccordement proposé aux accélérateurs existants

| Projet | Contrats à expérimenter |
|---|---|
| Enterprise Agent Gateway (Foundry/APIM) | Agent, Capability, Delegation, Policy, Evidence |
| Agentic Knowledge Factory | KnowledgeAsset, Context, LearningEvent |
| Atelier ADLC | Intent, Action, Evidence |
| Azure SRE Agent | Action, Evidence, LearningEvent |

Ces intégrations ne sont pas réalisées dans la v0.3. Les plateformes existantes ne sont pas modifiées.
