# Contrats v0.2

Chaque objet comporte `apiVersion`, `kind`, `metadata` (id et version entière positive), `spec`. Les références `{id, version}` sont résolues dans un bundle local ; la paire doit être unique, tous types confondus. Les schémas rejettent les champs inconnus sauf dans les paramètres et schémas d'entrée explicitement extensibles. Les `$id` utilisent volontairement le domaine réservé `.example` : ce sont des identifiants locaux non hébergés, et le validateur ne récupère pas de schéma sur Internet.

| Objet | Responsabilité | Relations |
|---|---|---|
| Intent | résultat attendu et propriétaire | source de délégation et contexte |
| Agent | rôle, identité déclarée, état | mandaté par Delegation |
| Delegation | périmètre, capacités, politiques, durée, budget, contrôle | 1 Intent, 1 Agent, 1+ Capability, 1+ Policy |
| Capability | contrat de l'outil, effet, risque, permission, compensation | référencée par Action |
| Policy | interdiction, approbation ou plafond | 0+ Capability (vide = toutes) |
| KnowledgeAsset | provenance, état, classification, revue | consommée par Context |
| Context | instantané et connaissances | 1 Intent, 0+ KnowledgeAsset |
| Action | demande unitaire, cible, paramètres, niveau | 1 de chaque Intent, Agent, Delegation, Capability, Context |
| Evidence | preuve déclarative de contrôle ou résultat | 1 Action + digest |
| LearningEvent | capitalisation soumise à revue | 1 Action, 1+ Evidence, 1 KnowledgeAsset |

## Règles de cohérence

Les références doivent exister et pointer vers le bon type. Une délégation a une fenêtre temporelle semi-ouverte [validFrom, validUntil), une liste de capacités et un périmètre de ressources explicites. Une politique déclarée `deny` applicable interdit l'action ; un plafond applicable ne peut être dépassé. La connaissance est approuvée et valide à la date d'observation du contexte. Les paramètres sont comparés au schéma d'entrée de la capacité. Les écritures déclarées exécutées sous A3 sont rejetées. Une action exécutée doit déclarer une autorisation, une exécution et une vérification ; les acteurs de contrôle et de vérification sont distincts de l'exécuteur et de l'agent selon les identifiants déclarés. Un propriétaire doit fournir une approbation préalable dans les cas prévus.

## Empreinte de démonstration

`digest` est SHA-256 du JSON UTF-8 compact à clés triées Python, constitué de `metadata.id`, `metadata.version` et `spec` sans `digest` ni `status`. Les preuves référencent cette empreinte. Ce format est local à la démonstration : il ne s'agit ni d'une signature, ni d'une canonicalisation multi-langage normative. Ne pas utiliser pour des décisions de confiance réelles. Un format canonique interopérable, une attestation signée et un stockage immuable sont nécessaires pour la v0.3+.

## Cycle de vie

Les états de connaissance sont candidate, approved, revoked. Une proposition de capitalisation ne publie pas une connaissance approuvée. La révocation d'un contrat est représentée, mais aucun registre transactionnel ne l'applique à une action en cours. Les documents d'exemple représentent un instantané historique, pas un état courant de production.
