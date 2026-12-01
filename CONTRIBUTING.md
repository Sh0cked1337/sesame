# Contribuer à Sésame

Merci de ton intérêt !

## Idées de contributions

- Nouveaux outils (voir [docs/ajouter-un-outil.md](docs/ajouter-un-outil.md))
- Nouvelles commandes rapides et mots-clés d'aiguillage
- Cas de test dans `sesame/tests/test_ia.py`
- Robustesse du pilotage d'applis (Spotify, Discord…) après leurs mises à jour
- Documentation, captures d'écran

## Règles

- Le projet reste **gratuit et local** : pas de dépendance à une API payante ni de compte obligatoire.
- Code, commentaires et messages en **français**, comme le reste du projet.
- Toute action destructrice ou qui envoie quelque chose doit être en `risque=CONFIRMER`.
- Ne commite aucune donnée personnelle (liens d'emploi du temps, contacts, chemins, journaux, `reglages.json`).

## Proposer une modification

1. Fork, puis crée une branche : `git checkout -b mon-outil`
2. Teste : `python sesame/tests/test_ia.py` et un essai réel en mode terminal
3. Ouvre une *pull request* qui décrit la modification et comment tu l'as testée
