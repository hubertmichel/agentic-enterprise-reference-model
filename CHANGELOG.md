# Changelog

## 0.4.0 — 2026-12-09 — pilotes locaux

- Pilotes RUN, BUILD et BUSINESS avec approbation A3, permis à usage unique, vérification de l’action et contrôle du refus de rejeu.
- Export JSON reproductible de l’action et de quatre objets Evidence. Les exports utilisent les contrats AERM v0.2.
- Import expérimental des trois dossiers Evidence dans Knowledge Factory pour préparer des propositions traçables à soumettre à la revue.
- Validation des exports des trois pilotes dans GitHub Actions.

## 0.3.1 — 2026-12-09 — durcissement du prototype

- Copie profonde des actions à l’entrée des opérations d’approbation, de décision et d’exécution.
- Normalisation de l’expiration avant signature des permis et traitement des entrées d’audit illisibles.
- Escalade avec reçu d’audit lorsqu’un résultat d’exécution ne peut pas être représenté en JSON canonique.

## 0.3.0 — 2026-12-09 — prototype local

- Registre autoritatif, PDP, PEP, approbation par propriétaire, permis HMAC à usage unique et réévaluation.
- Réservations cumulatives SQLite, contrôle de rejeu et journal chaîné HMAC.
- Démonstrateur RUN simulé et 23 nouveaux tests.
- Contrats v0.2 inchangés ; aucune intégration cloud ni garantie de production.

## 0.2.0 — 2026-12-09 — draft

- Dix contrats JSON Schema 2020-12 et un schéma Bundle.
- Validateur structurel et contrôles de cohérence déclarative hors ligne.
- Quatre exemples fictifs couvrant RUN, BUILD et BUSINESS, dont une proposition sans exécution.
- Tests unitaires et workflow CI proposé.
- Documentation des limites et préparation du Control Plane v0.3.
