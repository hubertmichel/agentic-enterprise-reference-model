# AERM Core v0.2 — architecture logique

Les termes DOIT et NE DOIT PAS expriment des exigences proposées, non une certification acquise. La conformité des données v0.2 n'implique pas la conformité opérationnelle.

| Couche | Capacité | Objets principaux |
|---|---|---|
| L1 Strategy & Value | Intention, valeur, responsabilité | Intent |
| L2 Business & Operating Model | Délégation et responsabilités | Delegation, Policy |
| L3 Agentic Orchestration | Contexte, planification, coordination | Agent, Context, Action |
| L4 Value Execution | BUILD, RUN, BUSINESS | Action, Evidence |
| L5 Knowledge & Context | Knowledge Factory | KnowledgeAsset, Context |
| L6 Enterprise Capabilities | APIs, workflows, catalogue | Capability |
| L7 Digital Foundations | SI, cloud, identité, données | Systèmes cibles hors contrat v0.2 |

P1 Control Plane : autorisation indépendante, politiques et approbations. P2 Assurance & Observability : preuve et vérification. P3 Continuous Learning : capitalisation et revue avant publication.

## Invariants

Une intention possède un propriétaire humain. Une délégation est explicite et bornée. Une capacité est distincte de l'autorisation de l'utiliser. Le contrôle DOIT être appliqué au point d'exécution ou d'accès aux ressources. Les preuves DOIVENT être collectées indépendamment de l'agent lorsque l'impact le justifie. Une action interdite NE DOIT PAS devenir autorisée par approbation. La révocation DOIT être effective, y compris pendant une mission. Les connaissances approuvées sont distinctes des hypothèses et des candidats. L'apprentissage NE DOIT PAS modifier les politiques sans revue. Un mode dégradé et une reprise humaine DOIVENT être prévus.

## Execution Loop

INTENT → CONTEXT → PLAN → AUTHORIZE → EXECUTE → VERIFY → LEARN.

Le plan est représenté en v0.2 par une action unitaire et son contexte ; les plans multi-actions et la machine d'état sont reportés à la v0.3. Une modification de cible ou de paramètres invalide les preuves liées au digest précédent. Le système doit revalider une décision face à un changement de contexte, à une révocation ou à un dépassement de budget. Refus ou échec entraînent arrêt, replanification ou escalade.

## Traçabilité des principes

| Principe | Traduction |
|---|---|
| 1 | Intent et mesure VALUE |
| 2 | Delegation, plafond A0–A5, assurance |
| 3 | KnowledgeAsset et Context |
| 4 | NRHI et LearningEvent |
| 5 | Policy et propriétaire humain |
| 6 | Evidence et vérification |
| 7 | Agent, Capability et permissions |
| 8 | Catalogue de capacités |
| 9 | BUILD / ADLC |
| 10 | Continuous Learning Plane |
| 11 | Contrat de délégation |
| 12 | Approbation, escalade, révocation |
