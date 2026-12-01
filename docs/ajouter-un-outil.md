# Ajouter un outil

Ajouter une action à Sésame = écrire une fonction Python.

## 1. Écrire la fonction

Dans un module de `sesame/tools/` (ou un nouveau) :

```python
from . import CONFIRMER, outil


@outil("Lance un dé et donne le résultat.",
       faces=("integer", "Nombre de faces, 6 par défaut"))
def lancer_de(faces: int = 6) -> str:
    import random
    return f"Résultat : {random.randint(1, faces)}"
```

- **Description** : c'est ce que lit l'IA pour choisir l'outil. Sois précis et donne des exemples
  (« par exemple « chrome » ou « discord » »). C'est le réglage le plus important.
- **Paramètres** : `nom=("type JSON", "description")`, types `string`, `integer`, `number`, `boolean`.
  Un paramètre sans valeur par défaut dans la signature est **obligatoire**.
- **Retour** : une chaîne courte, en français. Elle repart au modèle qui formule la réponse.
- En cas d'échec, lève une exception ou renvoie un message clair : l'erreur est journalisée.

### Options du décorateur

| Option | Effet |
|---|---|
| `risque=CONFIRMER` | demande un oui explicite avant d'exécuter |
| `risque=<fonction>` | risque calculé selon les arguments, ex. `lambda args: CONFIRMER if args.get("vocal") else "libre"` |
| `direct=True` | résultat affiché tel quel, sans repasser par l'IA (réponses longues : listes, planning…) |

## 2. Enregistrer le module

Pour un nouveau fichier, ajoute-le dans `charger_outils()` de `sesame/tools/__init__.py` :

```python
from . import apps, systeme, ..., mon_module  # noqa: F401
```

## 3. Aiguillage

L'IA ne voit que les outils des catégories détectées dans la phrase. La catégorie d'un outil est
le nom de son module. Pour un nouveau module, ajoute ses mots-clés dans `MOTS_CLES` de
`sesame/core/aiguillage.py` (texte normalisé : minuscules, sans accents) :

```python
MOTS_CLES["mon_module"] = r"lance un de|jette un de|\bdes?\b"
```

## 4. (Optionnel) Commande rapide

Pour une phrase très fréquente, ajoute une règle dans `REGLES` de `sesame/core/commandes_rapides.py` :

```python
(r"^lance un d[ée]$", lambda m: ("lancer_de", {})),
```

## 5. Tester

Ajoute un cas dans `sesame/tests/test_ia.py` (phrase, outil attendu) puis :

```powershell
python sesame/tests/test_ia.py
```

Le test remplace les outils par des faux : rien n'est réellement exécuté.
