# Contrôle agentique — conventions et limites v0.2

| Niveau | Délégation proposée |
|---|---|
| A0 | Observer |
| A1 | Recommander |
| A2 | Préparer sans écriture sur le système cible |
| A3 | Exécuter avec approbation humaine explicite |
| A4 | Exécuter dans un périmètre préautorisé |
| A5 | Adapter des plans dans un périmètre gouverné |

Convention provisoire reprise de la v0.1 ; harmonisation NRHI avant v1.0. Ces niveaux ne sont pas un score de maturité. Une interdiction impérative prime sur toute approbation et tout budget.

## Contrôle cible v0.3 (prototype partiel : voir AERM-Control-Plane-v03.md)

1. Authentifier le principal et charger les versions autoritatives des contrats.
2. Résoudre toutes les politiques applicables, y compris les règles globales, sans faire confiance à la liste proposée par l'agent.
3. Vérifier le périmètre, la classification et la fraîcheur des connaissances, les permissions et le risque.
4. Résoudre les approbations authentifiées et liées à l'action, puis réserver atomiquement les budgets.
5. Émettre une autorisation de courte durée, liée au digest, au principal et à l'audience.
6. Le point d'application vérifie l'autorisation, l'idempotence, la révocation et les paramètres au moment d'agir.
7. L'assurance vérifie les résultats à partir de mesures indépendantes ; conserver les preuves dans un journal protégé.

## Limites de la v0.2

Le validateur est un contrôle documentaire hors ligne, pas un PDP/PEP. Les acteurs, preuves, budgets et politiques proviennent du bundle non fiable. Leur authenticité, l'exhaustivité des politiques, la séparation réelle des identités, les permissions IAM, les classifications et les preuves de succès ne sont pas attestées. Le plafond de ressources est contrôlé, mais pas les consommations cumulées de coût, temps ou tentatives. La fenêtre de vérification est déclarée, sans contrôle de télémétrie réelle. Les références aux connaissances sont contrôlées à la date du contexte, mais la fraîcheur de celui-ci au moment d'agir exige une politique supplémentaire. Le validateur ne protège pas contre tous les documents hostiles, la concurrence ou les attaques de rejeu ; ne pas exposer ce prototype comme service public. La v0.3 devra couvrir ces points, le cycle d'approbation et les refus explicites. Aucun accès cloud, aucune exécution agentique et aucun appel modèle dans ce dépôt.
