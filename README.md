# Sésame

> « Sésame, ouvre Chrome. »

**Sésame** est un assistant IA pour Windows, en français, qui **agit sur ton PC** : ouvrir des applis,
régler le son, ranger tes téléchargements, lancer une musique sur Spotify, lire ton emploi du temps,
envoyer un message Discord… Le tout avec une **IA 100 % locale** ([Ollama](https://ollama.com)) :
gratuit, hors ligne, privé, sans compte ni clé d'API.

```
toi > monte le son à 40
  → regler_volume(niveau=40)
Sésame > Volume réglé à 40 %.

toi > j'ai quoi comme cours demain ?
  → emploi_du_temps(jour='demain')
Sésame > Demain : 8h–10h Développement web (B204), 10h15–12h15 Anglais…
```

## Fonctionnalités

| Domaine | Exemples |
|---|---|
| **Applications** | ouvrir / fermer une appli, lister les fenêtres |
| **Système** | volume, luminosité, mode sombre, batterie/CPU/RAM/disque, capture d'écran, presse-papiers, minuteurs, verrouiller / veille / éteindre |
| **Fichiers** | chercher, ouvrir, lister, créer un dossier, déplacer, supprimer (corbeille), ranger un dossier par type |
| **Musique** | « joue Last Friday Night » sur Spotify, titres likés en aléatoire, pause / suivant |
| **Web** | ouvrir un site, recherche Google / YouTube, dernière vidéo d'une chaîne, résumé d'une vidéo YouTube |
| **Emploi du temps** | lien iCal (ADE, Hyperplanning, Celcat…), filtre par groupe |
| **Matin** | météo (Open-Meteo, sans clé) + cours du jour + tâches, automatiquement à l'heure choisie |
| **Productivité** | notes Markdown, tâches avec échéances, contacts, mémoire (« retiens que… ») |
| **Messagerie** | message Discord / Telegram / WhatsApp / Signal, brouillon Gmail / Outlook, aller sur un serveur Discord |
| **Écran** | lire une fenêtre, cliquer sur un bouton, écrire dans une appli (secours via UI Automation) |
| **Voix** | dictée locale avec Whisper (Alt+D), réponses lues à voix haute |
| **Webcam** | photo avec compte à rebours |

Interface : fenêtre de chat semi-transparente, toujours au-dessus, **Alt+S** pour l'afficher / la masquer
depuis n'importe où, icône dans la zone de notification, démarrage automatique optionnel. Un mode terminal existe aussi.

## Pourquoi ça marche avec un petit modèle

Un modèle local de 4 milliards de paramètres se trompe vite s'il doit « cliquer au bon endroit ».
Il est très fiable s'il doit juste choisir `regler_volume(50)`. Sésame fonctionne donc sur trois niveaux :

1. **Commandes rapides sans IA** : phrases simples reconnues par motifs (« volume 50 », « ouvre spotify »). Instantané.
2. **Outils dédiés appelés par l'IA** : une fonction Python par action, avec une description claire. C'est le cœur.
3. **Pilotage d'interface** (secours) : lecture de l'arbre UI Automation de Windows pour les applis sans outil dédié.

Un **aiguillage** par mots-clés n'envoie à l'IA que les outils utiles à la demande, ce qui garde le contexte court.

## Installation rapide

Prérequis : **Windows 10/11**, **Python 3.11+** (testé en 3.13), ~4 Go de VRAM conseillés (marche aussi sur CPU, plus lentement).

```powershell
winget install Ollama.Ollama
ollama pull qwen3:4b-instruct-2507-q4_K_M
git clone https://github.com/Sh0cked1337/sesame.git
cd sesame
pip install -r requirements.txt
```

Puis double-clic sur **`Sesame.bat`** (interface) ou **`Sesame-terminal.bat`** (console).

Détails, modèles conseillés et dépannage : [docs/installation.md](docs/installation.md).

## Documentation

- [Installation et configuration](docs/installation.md)
- [Utilisation](docs/utilisation.md) : exemples de phrases, raccourcis, réglages
- [Architecture](docs/architecture.md) : comment une demande devient une action
- [Ajouter un outil](docs/ajouter-un-outil.md) : écrire ta propre action en quelques lignes
- [Sécurité](docs/securite.md) : confirmations, journal, ce que Sésame refuse de faire

## Vie privée

- L'IA tourne **sur ton PC** : rien n'est envoyé à un service d'IA externe.
- Internet n'est utilisé que pour les actions web (météo, YouTube, emploi du temps, recherche).
- Tes données (notes, tâches, contacts, mémoire) sont dans `Documents/Sésame`, en JSON / Markdown lisibles.
- Les réglages (`sesame/reglages.json`) et le journal (`sesame/logs/`) restent locaux et sont ignorés par git.

## Contribuer

Les contributions sont bienvenues : voir [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

[MIT](LICENSE)
