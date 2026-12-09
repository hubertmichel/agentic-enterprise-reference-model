# Recette d’intégration AERM v0.4.0 et Knowledge Factory

La recette vérifie que les dossiers `Evidence` des trois pilotes fictifs peuvent être importés comme propositions de connaissances. Elle exécute le validateur AERM sur chaque export, puis le validateur de gouvernance Knowledge Factory sur les trois propositions produites. Les faits d’incident de cette recette sont générés à partir de textes fictifs fixes.

## Rejouer la recette

Exécuter le bloc depuis le dépôt AERM, dans un environnement Python où `requirements.txt` est installé. La variable `KNOWLEDGE_FACTORY_CHECKOUT` doit pointer vers un checkout de confiance contenant `aerm_intake.py` et le circuit de gouvernance v0.2.

```bash
set -eu
: "${KNOWLEDGE_FACTORY_CHECKOUT:?Définir le chemin vers Knowledge Factory}"
recette=$(mktemp -d)
mkdir "$recette/catalog"

for pilote in run build business; do
    python "pilot_$pilote.py" > "$recette/$pilote-evidence.json"
    python validate.py "$recette/$pilote-evidence.json"
    python - "$pilote" "$recette" <<'PY'
import json
import sys
from pathlib import Path

pilote, dossier = sys.argv[1:]
faits = {
    'id': f'AERM-DEMO-{pilote.upper()}',
    'symptom': f'Exercice fictif du pilote {pilote.upper()}',
    'cause': 'Scénario de qualification sur des données fictives',
    'resolution': 'Le Control Plane local a exécuté le scénario',
    'verification': 'Le pilote a vérifié le résultat attendu',
    'resolved': True,
}
Path(dossier, 'incident.json').write_text(json.dumps(faits), encoding='utf-8')
PY
    id=$(printf '%s' "$pilote" | tr '[:lower:]' '[:upper:]')
    python "$KNOWLEDGE_FACTORY_CHECKOUT/aerm_intake.py" \
        "$recette/$pilote-evidence.json" "$recette/incident.json" --aerm-root . \
        > "$recette/catalog/AERM-DEMO-$id.json"
done

python "$KNOWLEDGE_FACTORY_CHECKOUT/governance.py" check "$recette/catalog"
python - "$recette" <<'PY'
import hashlib
import json
import sys
from pathlib import Path

dossier = Path(sys.argv[1])
for pilote in ('run', 'build', 'business'):
    evidence = (dossier / f'{pilote}-evidence.json').read_bytes()
    proposition = (dossier / 'catalog' / f'AERM-DEMO-{pilote.upper()}.json').read_bytes()
    empreinte = hashlib.sha256(evidence).hexdigest()
    if empreinte not in json.loads(proposition)['incident']['verification']:
        raise SystemExit(f'Empreinte Evidence absente pour {pilote}')
    print(f'{pilote.upper()} {empreinte} {hashlib.sha256(proposition).hexdigest()}')
PY
printf 'Fichiers de recette : %s\n' "$recette"
```

## Résultats de la recette locale

Pour chaque pilote, les deux validateurs ont accepté les fichiers et l’empreinte Evidence était présente dans la proposition.

Les empreintes ci-dessous correspondent aux fichiers JSON produits sous Linux en UTF-8.

| Pilote | SHA-256 du dossier Evidence | SHA-256 de la proposition Knowledge Factory |
|---|---|---|
| RUN | `234e2ae50d71962b7a04572e37c5adb63a3246738dff8baf4f162e4395d251db` | `f4cd0d86f7763f7011e9655442c8a4e945b60e798ce11e802e857fa5bc8b57cd` |
| BUILD | `55ba29687b8d150d3942f7d789d87915a83407eb8743dab5c1813a54e53a4e09` | `fb31b80d4704842b6fc25d2f20372784757a0cd52d2870c54c3458252641a078` |
| BUSINESS | `90c3c09ce248e2c155af3be22fa2c21c639d15a10343d3a53363d118b634a78d` | `922a0cf7decfbfbdab5194168958b4648369d6da350c0d0617291345e36a14ef` |
