# AERM — Governance Beyond Language (GBL)

Statut : proposition d'extension v0.2, non normative pour AERM avant approbation. Cible : AERM v0.4.0. Planète IT / Michel Hubert.

## Portée

Le Control Plane gouverne les relations entre agents, indépendamment du format. Un transfert autorisé ne confère jamais une autorisation d'action. Les événements de communication sont distincts des objets Evidence d'action et corrélés par contexte.

## Invariants proposés

- GBL-01 : chaque échange traverse un PEP de communication ; les pairs authentifiés par le transport correspondent à l'enveloppe. Les accès directs et sorties non autorisées sont bloqués.
- GBL-02 : le PDP applique une règle explicite sur source, destination, tenant, contexte, finalité, classification, format, version de modèle, durée, taille et budget. Refus par défaut ; absence de politique ou d'état fiable = refus.
- GBL-03 : intégrité et anti-rejeu sont contrôlés avant livraison. Révocation et quotas sont évalués à l'admission ; les flux en cours sont annulés selon un délai de propagation mesuré.
- GBL-04 : la communication latente est réservée à des zones et modèles qualifiés. Les canaux entre tenants sont interdits par défaut. La classification déclarée ne démontre pas l'absence de fuite.
- GBL-05 : les actions passent par le PDP/PEP AERM existant, avec approbation si exigée, permis à usage unique et preuve d'effet. Une trace de transfert ne tient pas lieu d'Evidence d'action.
- GBL-06 : le PEP produit une preuve minimale : identifiant, contexte, identités authentifiées, version de règle, décision, motif, temps, taille, empreinte si autorisée. Pas de charge latente dans les journaux par défaut.
- GBL-07 : une nouvelle version de modèle ou format déclenche qualification, tests de régression et capacité de repli textuel qualifié. Les communications opaques ne doivent pas contourner les règles de protection des données.

## Contrat et cycle

Enveloppe JSON proposée : version, message_id, sender, receiver, tenant, purpose, classification, mode, format, model_revision, issued_at, expires_at, size_bytes, sha256. En production ajouter context_id, versions distinctes des modèles et du runtime, type et dimensions, audience, quotas et protection cryptographique des métadonnées ; utiliser une horloge de confiance. La preuve d'intégrité lie enveloppe et contenu via transport authentifié ou signature. Le registre de relations doit être provisionné hors de l'agent. Le stockage de rejeu doit être atomique et durable selon la portée. La validation JSON Schema ne constitue pas une décision d'autorisation.

## Intégration progressive

1. Ajouter un profil de communication séparé, sans modifier les contrats existants.
2. Mapper identités et relations au registre AERM ; relier événements de transfert et Action/Evidence par contexte, sans inventer des preuves d'action.
3. Ajouter tests de politique, révocation, concurrence, repli et isolation ; valider avec les pilotes RUN, BUILD et BUSINESS.
4. Ne promouvoir qu'après revue humaine et exécution CI. Déployer un runtime isolé avant toute expérimentation LLM.

## Critères d'acceptation proposés

Refus vérifié des pairs inconnus, du rejeu, des changements de format non qualifiés, de l'expiration, des accès inter-tenant et de l'altération ; aucun effet métier direct depuis le runtime latent ; contrôle AERM des actions inchangé. Mesurer coût complet, qualité, latence, couverture, délai de révocation et risques résiduels. La réussite d'un laboratoire ne garantit pas la sécurité de production.

Cette proposition documentaire ne modifie ni les schémas AERM, ni le runtime, ni la version AERM. Elle ne constitue pas une certification. La licence du dépôt reste inchangée.
