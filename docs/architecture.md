# Architecture

```
Sesame.bat / Sesame-terminal.bat
sesame/
  main.py                 point d'entrée (interface ou --terminal)
  config.toml             modèle, hôte Ollama, voix, sécurité
  core/
    agent.py              boucle : message -> IA -> outil -> résultat -> IA -> réponse
    commandes_rapides.py  phrases reconnues sans IA (regex)
    aiguillage.py         choisit les catégories d'outils utiles pour la demande
    securite.py           confirmations + journal des actions
    voix.py               dictée (faster-whisper) et synthèse vocale
  tools/
    __init__.py           registre : décorateur @outil
    _windows.py           utilitaires Windows (dossiers connus, touches, fenêtres)
    apps.py systeme.py fichiers.py media.py web.py youtube.py resume_video.py
    edt.py matin.py productivite.py messagerie.py ecran.py camera.py notifications.py
  ui/
    app.py                fenêtre pywebview, pont Python <-> JS, Alt+S, zone de notification
    index.html            interface de chat (HTML/CSS/JS)
    raccourcis.py         démarrage automatique avec Windows
    icone.py              génération de l'icône
  tests/
    test_ia.py            vérifie quel outil l'IA choisit, sans rien exécuter
```

## Parcours d'une demande

1. **Commande rapide ?** `core/commandes_rapides.py` teste une liste de regex
   (« volume 50 », « ouvre spotify », « météo »…). Si une règle correspond, l'outil est appelé
   directement : instantané, sans IA.
2. **Aiguillage.** Sinon, `core/aiguillage.py` normalise le texte (minuscules, sans accents) et
   repère des mots-clés pour choisir les **catégories** d'outils utiles (média, système, fichiers…).
   Seuls ces outils sont envoyés au modèle : un petit modèle choisit bien mieux parmi 10 outils que parmi 50,
   et le prompt reste court.
3. **Agent.** `core/agent.py` envoie à Ollama la consigne système, la mémoire de l'utilisateur,
   l'historique et les schémas des outils retenus. Le modèle répond soit par du texte, soit par
   un ou plusieurs appels d'outils.
   - Les arguments sont convertis aux bons types (un petit modèle envoie parfois `"50"` au lieu de `50`).
   - Si le modèle écrit l'appel en texte au lieu d'utiliser le format prévu, il est quand même reconnu.
4. **Sécurité.** `core/securite.py` exécute l'outil : demande une confirmation si son niveau de
   risque est `confirmer`, puis écrit une ligne dans `logs/actions.log`.
5. **Boucle.** Le résultat repart au modèle, qui peut enchaîner une autre action
   (au plus `etapes_max`) ou répondre. Les outils marqués `direct=True` (emploi du temps, météo…)
   renvoient leur résultat tel quel, sans repasser par l'IA.

## Le registre d'outils

Chaque outil est une fonction Python décorée avec `@outil(...)`. Le décorateur enregistre
la fonction dans `OUTILS` et en déduit le schéma JSON (format « function calling » OpenAI / Ollama) :
nom, description, paramètres, et paramètres obligatoires (ceux sans valeur par défaut).

Voir [ajouter-un-outil.md](ajouter-un-outil.md).

## Interface

`ui/app.py` ouvre une fenêtre [pywebview](https://pywebview.flowrl.com/) qui affiche `ui/index.html`.
Une classe `Pont` est exposée au JavaScript (`window.pywebview.api`) : envoyer un message,
confirmer une action, changer les réglages, choisir une image de fond, écouter le micro…
Un thread dédié gère les raccourcis globaux **Alt+S** / **Alt+D** via l'API Windows,
et `pystray` place une icône dans la zone de notification.

## Pilotage des applis sans API

Spotify, Discord et les messageries sont pilotés **sans clé ni API** :
URI (`spotify:search:…`, `discord://`), raccourcis clavier de l'appli, et lecture de l'arbre
**UI Automation** de Windows avec `pywinauto` pour trouver et cliquer les bons boutons.
C'est plus fragile qu'une API (une mise à jour de l'appli peut casser un outil), mais gratuit et sans compte.
