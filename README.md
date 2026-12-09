# Agentic Enterprise Reference Model — AERM v0.4.0

**Planete IT · Michel Hubert · Décembre 2026**  
*Architecting the Human Governed Enterprise*  
Statut : draft technique, non certifié.

L'agent opère. L'humain gouverne. L'entreprise apprend.

L'AERM traduit le Manifeste de l'entreprise agentique en une architecture logique indépendante des éditeurs. La v0.2 formalise dix objets, leurs contrats JSON Schema (Draft 2020-12), leur assemblage et des règles de cohérence vérifiables hors ligne. La v0.3 ajoute un prototype local de Control Plane, sans accès cloud ni garantie de production.

La v0.4 met ce Control Plane en pratique avec trois pilotes locaux. RUN simule un redémarrage, BUILD prépare un brouillon de pull request et BUSINESS prépare une réponse client fictive. Chaque pilote exporte un dossier de preuves vérifiable hors ligne.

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

## Pilote RUN de la v0.4

```bash
python pilot_run.py > run-evidence.json
python validate.py run-evidence.json
```

Le pilote simule le redémarrage d’une instance de staging avec approbation du propriétaire, autorisation par permis à usage unique et contrôle de santé. Il vérifie le refus de rejeu et l’intégrité du journal SQLite local avant d’exporter l’action exécutée et ses quatre objets `Evidence` v0.2.

Le scénario utilise une horloge simulée et des identités de laboratoire. Le prototype contrôle l’intégrité de son journal HMAC avant l’export. Le validateur hors ligne contrôle la structure et la cohérence du fichier exporté.

## Pilote BUILD de la v0.4

```bash
python pilot_build.py > build-evidence.json
python validate.py build-evidence.json
```

Le pilote reprend le scénario `create-pr` pour la cible fictive `repo-staging`. Après approbation du propriétaire, il crée un brouillon dans un répertoire temporaire, relit le fichier pour vérifier son contenu et exporte les quatre objets `Evidence` de l’exécution simulée. La génération du brouillon s’effectue localement et sans accès réseau.

## Pilote BUSINESS de la v0.4

```bash
python pilot_business.py > business-evidence.json
python validate.py business-evidence.json
```

Le pilote prépare une réponse pour le dossier fictif `customer-case-01`. Le propriétaire approuve l’action A3. Le Control Plane autorise la création d’un brouillon temporaire, puis le vérificateur relit son contenu. Le pilote exporte les quatre objets `Evidence` associés à l’action. Le brouillon reste local.

## Raccordement à Knowledge Factory

L’import local de Knowledge Factory reçoit le fichier Evidence et les faits expurgés du même cas. Il contrôle la cohérence du dossier et la présence de quatre résultats positifs pour l’approbation, l’autorisation, l’exécution et la vérification. Il produit une proposition qui référence l’action et l’empreinte SHA-256 du fichier de preuves. La proposition suit le circuit de revue des connaissances. Voir [la procédure de recette et les empreintes des trois scénarios fictifs](specification/AERM-v04-qualification.md).

## Rapport d’assurance des preuves

```bash
python pilot_run.py > run-evidence.json
python pilot_build.py > build-evidence.json
python pilot_business.py > business-evidence.json
python assurance.py run-evidence.json build-evidence.json business-evidence.json > assurance.json
```

Le rapport valide chaque dossier AERM, compte les preuves par action et signale les refus, rejets et échecs déclarés. Le statut du dossier est `invalid` si la validation échoue, `failed` si une preuve est négative, `pending` si une action reste à exécuter ou si le dossier ne contient aucune action, et `passed` si toutes les actions sont exécutées avec des résultats positifs. La commande renvoie un code non nul si un dossier a un statut autre que `passed`.

Les intervalles sont calculés à partir des horodatages déclarés dans les preuves. Pour les pilotes, ces horodatages proviennent d’une horloge simulée. La validation porte sur la structure et la cohérence du dossier.

## Mesures d’exploitation du Control Plane

```bash
python demo_control_plane.py --metrics
```

Le rapport agrège les décisions, les approbations et les exécutions consignées dans le journal HMAC local. Le compteur `without_result` indique combien de réservations n’ont pas encore de résultat enregistré. Il peut inclure une action en cours ou une exécution interrompue.

Les durées d’exécution et de vérification sont mesurées pendant les appels locaux, sur une horloge monotone. Chaque durée indique le nombre d’échantillons, le total et le maximum en nanosecondes. Les anciennes entrées du journal alimentent les compteurs. Seules les entrées instrumentées fournissent des échantillons de durée.

## Boucle d’apprentissage locale

```bash
python pilot_run.py > run-evidence.json
printf '%s\n' 'Vérifier la santé de l’instance après le redémarrage.' > runbook.txt
python learning.py propose run-evidence.json --content runbook.txt \
  --title 'Contrôle après redémarrage' --summary 'Capitaliser le contrôle de santé vérifié' \
  --valid-until 2026-12-10T12:00:00Z > learning-proposal.json
python learning.py approve learning-proposal.json --content runbook.txt \
  --reviewer knowledge-reviewer --reviewed-at 2026-12-09T12:02:30Z > learning-reviewed.json
python validate.py learning-reviewed.json
```

Le dossier associe l’action exécutée, ses preuves et l’empreinte du contenu à un `LearningEvent` et à un `KnowledgeAsset` candidat. La commande d’approbation compare l’empreinte du contenu et exige un réviseur déclaré distinct du propriétaire, de l’agent et de l’exécuteur. Le test d’intégration montre le refus du candidat et l’exécution d’une nouvelle action après revue. Dans ce laboratoire, l’horodatage de revue suit l’horloge simulée du pilote.

## Publication et licence

Dépôt public : https://github.com/hubertmichel/agentic-enterprise-reference-model

Aucune licence open source n’est accordée à ce stade. Les licences du texte et du code restent à confirmer par l’auteur.
