# Agentic Enterprise Reference Model — AERM v0.3.0

**Planete IT · Michel Hubert · Décembre 2026**  
*Architecting the Human Governed Enterprise*  
Statut : draft technique, non certifié.

L'agent opère. L'humain gouverne. L'entreprise apprend.

L'AERM traduit le Manifeste de l'entreprise agentique en une architecture logique indépendante des éditeurs. La v0.2 formalise dix objets, leurs contrats JSON Schema (Draft 2020-12), leur assemblage et des règles de cohérence vérifiables hors ligne. La v0.3 ajoute un prototype local de Control Plane, sans accès cloud ni garantie de production.

## Démarrage rapide

Python 3.11+ recommandé. Dans ce répertoire :

```bash
python -m venv .venv
# Linux/macOS : source .venv/bin/activate
# Windows PowerShell : .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python validate.py examples/run-proposed.json
python validate.py examples/run-executed.json
python validate.py examples/build-executed.json
python validate.py examples/business-executed.json
```

Une sortie `VALID` signifie uniquement que les données fournies respectent les contraintes implémentées. Elle ne confère aucune permission, ne vérifie aucune signature et ne déclenche aucune action. Tous les exemples sont fictifs.

## Documentation

- [Manifeste : douze principes](MANIFESTO.md)
- [Architecture logique et invariants](specification/AERM-Core.md)
- [Contrats et métamodèle](specification/AERM-Contracts.md)
- [Autonomie, contrôle et limites](specification/AERM-Control-Plane.md)
- [Roadmap et intégration des accélérateurs](ROADMAP.md)
- [Diagrammes Mermaid](diagrams/architecture.md)
- [Journal des changements](CHANGELOG.md)

Les schémas sont dans `schemas/`, les exemples dans `examples/` et les tests dans `tests/`. Le workflow CI s'exécute sur push et pull request sur GitHub.

## Control Plane v0.3

```bash
python demo_control_plane.py
python -m unittest discover -s tests -v
```

Le prototype conserve les contrats v0.2. Le registre est provisionné par un administrateur de confiance ; le PDP évalue une action, le PEP réévalue et réserve le budget avant d'appeler un exécuteur simulé. Voir [spécification v0.3 et limites](specification/AERM-Control-Plane-v03.md).

## Publication et licence

Dépôt public : https://github.com/hubertmichel/agentic-enterprise-reference-model

Aucune licence open source n’est accordée à ce stade. Les licences du texte et du code restent à confirmer par l’auteur.
