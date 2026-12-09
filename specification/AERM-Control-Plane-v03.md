# AERM Control Plane v0.3 — prototype local

Planete IT · Michel Hubert · Décembre 2026. Spécification expérimentale.

## Frontière de confiance

Le processus, ses gestionnaires de capacités, l'horloge, les secrets et la base SQLite appartiennent à l'opérateur. Les identités de démonstration sont des secrets aléatoires locaux et des rôles provisionnés. L'agent ne fournit que son jeton et un objet Action v0.2. L'administrateur installe un registre versionné, sans Action, Evidence ni LearningEvent. Les autres objets demeurent au format v0.2. Un seul snapshot actif, une version courante par identifiant.

## Séquence

```mermaid
sequenceDiagram
 participant A as Agent
 participant D as PDP
 participant R as Registry / SQLite
 participant H as Human owner
 participant P as PEP
 participant E as Executor
 participant V as Verifier
 A->>D: credential + proposed Action
 D->>R: resolve trusted objects and budgets
 alt human approval required
 D-->>A: REQUIRE_APPROVAL
 H->>D: approve exact action digest
 A->>D: repeat request
 end
 D-->>A: ALLOW + signed one-use permit or DENY
 A->>P: credential + action + permit
 P->>R: re-evaluate and atomically reserve
 P->>E: simulated execution
 E->>V: observed result
 V-->>P: verified or escalate
 P->>R: chained audit receipt
```

## Decisions and invariants

- DENY by default for missing authority, invalid contract, stale context, expired or revoked delegation, denied capability, permission mismatch, global applicable deny, invalid parameters, excessive autonomy or budget.
- REQUIRE_APPROVAL for A3, configured environments, high/critical risk, irreversible effects or applicable approval policies. The owner authenticates separately; approval is bound to the digest and registry revision, valid for 120 seconds.
- ALLOW issues a permit bound to the principal, digest, snapshot revision and expiry (60 seconds maximum). It is not proof of execution.
- The PEP verifies HMAC and stored permit, checks current state again and consumes the permit and reserves costs, duration estimates, attempts and distinct resource targets in one SQLite write transaction. Replay and concurrent overbooking are rejected. Reservation is conservative and not refunded on failure. Budgets are cumulative per delegation ID, including across revisions.
- Exécution simulée uniquement ; le vérificateur de laboratoire est un callable distinct. Le résultat est VERIFIED ou ESCALATE. Le journal enregistre des HMAC chaînés ; la vérification détecte les modifications internes avec la clé intacte.
- En v0.3.1, un résultat non sérialisable en JSON canonique entraîne une escalade. Le reçu conserve l'état de l'exécution et indique une empreinte de résultat nulle. Le permis reste consommé et la réservation est conservée.

## Limitations and production exit criteria

Ce n'est pas un serveur réseau ni une solution de sécurité prête à déployer. Aucun appel Azure, GitHub ou modèle. Les credentials locaux ne sont pas Entra/OIDC, aucun service de rotation ou de révocation des credentials en temps réel ; l'opérateur renouvelle le registre pour invalider les permis. Les politiques sont un sous-ensemble des contrats v0.2, pas un moteur générique. L'accès aux connaissances est supposé autorisé par le registre : classification, ACL, séparation de tenants et intégrité des sources restent à implémenter. Le budget coût/durée est une réservation estimée, pas une mesure ou un timeout réel. Le vérificateur partage le processus et l'état de démo ; l'indépendance réelle reste à établir. Une révocation intervenant après la réservation ne peut empêcher un effet déjà admis ; une panne après réservation laisse une opération incertaine, sans retry automatique. Une opération externe nécessite idempotence côté cible, fencing, timeouts, reconciliation et mécanisme de compensation. Le journal HMAC n'empêche ni la suppression du suffixe ni la compromission du processus ; ancrage externe et stockage inviolable requis. Pas de preuve d'interopérabilité, revue externe ou test distribué. Les preuves de runtime ne sont pas encore exportées comme objets Evidence v0.2.

## Azure target (future)

Foundry propose ; une passerelle API Management et un service PDP évaluent l'identité Entra, le contrat et les politiques ; un PEP côté service cible applique l'autorisation, sans voie de contournement. Un stockage transactionnel durable conserve les réservations ; un service d'assurance indépendant observe les résultats. Knowledge Factory reçoit les événements candidats après vérification. Il faudra valider ces raccordements avec Enterprise Agent Gateway et les implémentations BUILD/RUN/BUSINESS en v0.4.
