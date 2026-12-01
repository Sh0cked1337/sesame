<div align="center">

<img src="docs/images/banniere.png" alt="Sésame : l'assistant IA qui agit sur ton PC Windows" width="100%">

<br>

**« Sésame, ouvre Chrome. »** Un assistant en français qui **fait les choses** sur ton PC,<br>
avec une IA qui tourne **chez toi**. Gratuit, hors ligne, sans compte, sans clé d'API.

<br>

[![Stars](https://img.shields.io/github/stars/Sh0cked1337/sesame?style=for-the-badge&logo=github&color=7c4dff)](https://github.com/Sh0cked1337/sesame/stargazers)
[![Licence MIT](https://img.shields.io/github/license/Sh0cked1337/sesame?style=for-the-badge&color=4070ff)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D4?style=for-the-badge&logo=windows&logoColor=white)](#-installation)
[![Ollama](https://img.shields.io/badge/IA-Ollama%20local-000000?style=for-the-badge&logo=ollama&logoColor=white)](https://ollama.com)
[![PRs bienvenues](https://img.shields.io/badge/PRs-bienvenues-1fb8a8?style=for-the-badge)](CONTRIBUTING.md)

[**Installation**](#-installation) · [**Fonctionnalités**](#-ce-que-sésame-sait-faire) · [**Documentation**](#-documentation) · [**Contribuer**](#-contribuer) · [**Signaler un bug**](https://github.com/Sh0cked1337/sesame/issues/new/choose)

</div>

---

## 🎬 La vidéo

<div align="center">
<a href="https://github.com/Sh0cked1337/sesame/releases/download/v1.0.0/sesame-presentation.mp4">
  <img src="docs/images/video-poster.png" alt="Regarder la vidéo de présentation de Sésame" width="85%">
</a>
<br>
<sub>▶️ <a href="https://github.com/Sh0cked1337/sesame/releases/download/v1.0.0/sesame-presentation.mp4"><b>Regarder la vidéo de présentation</b></a> (53 s, 1080p 60 i/s)</sub>
</div>

## ✨ Aperçu

<div align="center">
<img src="docs/images/demo.gif" alt="Sésame en action : Spotify, volume et minuteur en une phrase" width="85%">
<br><br>
<img src="docs/images/accueil.png" alt="Fenêtre d'accueil de Sésame" width="80%">
</div>

<table>
  <tr>
    <td width="50%"><img src="docs/images/musique.png" alt="Musique et minuteur"></td>
    <td width="50%"><img src="docs/images/matin.png" alt="Résumé du matin"></td>
  </tr>
  <tr>
    <td align="center"><b>Il agit</b> : Spotify, volume, minuteur… en une phrase</td>
    <td align="center"><b>Résumé du matin</b> : météo, cours du jour, tâches</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/images/confirmation.png" alt="Confirmation avant une action risquée"></td>
    <td width="50%"><img src="docs/images/reglages.png" alt="Réglages de l'interface"></td>
  </tr>
  <tr>
    <td align="center"><b>Il demande avant</b> de supprimer, éteindre ou envoyer</td>
    <td align="center"><b>Personnalisable</b> : thèmes, image de fond, transparence</td>
  </tr>
</table>

<sub>Captures réalisées avec des données de démonstration.</sub>

## 🤔 Pourquoi Sésame ?

|  | Sésame | Assistants cloud classiques |
|---|:---:|:---:|
| Agit vraiment sur le PC (applis, fichiers, système) | ✅ | ⚠️ limité |
| IA sur ta machine, rien n'est envoyé | ✅ | ❌ |
| Gratuit, sans abonnement ni clé d'API | ✅ | ❌ |
| Marche hors ligne | ✅ | ❌ |
| Pensé pour le français | ✅ | ⚠️ |
| Ajouter une action = écrire une fonction Python | ✅ | ❌ |

## 🚀 Ce que Sésame sait faire

| | Domaine | Exemples de phrases |
|---|---|---|
| 🪟 | **Applications** | « ouvre chrome », « ferme word », « quelles fenêtres sont ouvertes ? » |
| 🔊 | **Système** | « volume 40 », « luminosité 70 », « mode sombre », « état du PC », « verrouille le PC » |
| 📁 | **Fichiers** | « trouve mes pdf dans documents », « range mes téléchargements », « supprime ce fichier » |
| 🎵 | **Musique** | « joue Last Friday Night », « mes titres likés en aléatoire », « pause », « suivant » |
| 🌐 | **Web et YouTube** | « cherche recette crêpes », « dernière vidéo de <chaîne> », « résume cette vidéo » |
| 📅 | **Emploi du temps** | « j'ai quoi demain ? » via le lien iCal de ton ENT (ADE, Hyperplanning, Celcat…) |
| ☀️ | **Résumé du matin** | météo, cours et tâches, automatiquement chaque matin |
| 📝 | **Productivité** | notes, tâches avec échéances, contacts, « retiens que… » |
| 💬 | **Messagerie** | message Discord / Telegram / WhatsApp / Signal, brouillon Gmail / Outlook |
| 🖱️ | **Écran** | « clique sur Enregistrer », « écris bonjour dans le bloc-notes » |
| 🎙️ | **Voix** | dictée locale (Whisper) avec **Alt+D**, réponses lues à voix haute |
| 📸 | **Webcam** | « prends une photo », avec compte à rebours |

**Alt+S** affiche / masque Sésame depuis n'importe où. Icône près de l'horloge, démarrage avec Windows en option.

## 🧠 Comment ça marche

```mermaid
flowchart LR
    A["Ta phrase"] --> B{"Commande rapide ?"}
    B -- oui --> E["Outil Python"]
    B -- non --> C["Aiguillage<br>choisit ~10 outils utiles"]
    C --> D["IA locale<br>(Ollama · Qwen 4B)"]
    D --> S{"Action risquée ?"}
    S -- oui --> Q["Tu confirmes"] --> E
    S -- non --> E
    E --> J["Journal"] --> D
    D --> R["Réponse"]
```

Un petit modèle gratuit se trompe s'il doit « cliquer au bon endroit », mais il est très fiable s'il doit juste
choisir `regler_volume(40)`. Sésame lui donne donc **une fonction précise par action** et seulement celles utiles
à ta demande. Résultat : un modèle de 4 milliards de paramètres suffit, sur une carte graphique de 4 Go.

## 📦 Installation

**Prérequis** : Windows 10/11, [Python 3.11+](https://www.python.org/downloads/), ~4 Go de VRAM conseillés (marche aussi sur processeur, plus lentement).

```powershell
# 1. L'IA locale
winget install Ollama.Ollama
ollama pull qwen3:4b-instruct-2507-q4_K_M

# 2. Sésame
git clone https://github.com/Sh0cked1337/sesame.git
cd sesame
pip install -r requirements.txt
```

**3. Lance** `Sesame.bat` (interface) ou `Sesame-terminal.bat` (console). C'est tout.

Modèles conseillés, configuration et dépannage : [docs/installation.md](docs/installation.md).

## 📚 Documentation

| Guide | Contenu |
|---|---|
| [Installation](docs/installation.md) | prérequis, modèles, `config.toml`, dépannage |
| [Utilisation](docs/utilisation.md) | toutes les phrases, raccourcis, réglages |
| [Architecture](docs/architecture.md) | comment une demande devient une action |
| [Ajouter un outil](docs/ajouter-un-outil.md) | ta propre action en 10 lignes |
| [Sécurité](docs/securite.md) | confirmations, journal, corbeille, limites |

## 🔒 Vie privée

- L'IA tourne **sur ton PC** : aucune conversation n'est envoyée à un service d'IA.
- Internet sert uniquement aux actions web (météo, YouTube, emploi du temps, recherche).
- Tes notes, tâches, contacts et ta mémoire restent dans `Documents/Sésame`, en JSON / Markdown lisibles.
- Toute action risquée demande ta confirmation, et tout est journalisé dans `sesame/logs/actions.log`.

## 🗺️ Feuille de route

- [x] Agent local avec outils, commandes rapides, aiguillage
- [x] Interface, Alt+S, zone de notification
- [x] Spotify, Discord, messageries, e-mail
- [x] Emploi du temps iCal, résumé du matin, météo
- [x] Dictée vocale Whisper et voix
- [ ] Lecture des messages non lus (Discord, Gmail)
- [ ] Routines (« mode cours » : EDT + Teams + son coupé)
- [ ] Événements Outlook / Google Agenda
- [ ] Installeur Windows en un clic

Une idée ? [Propose-la](https://github.com/Sh0cked1337/sesame/issues/new/choose) !

## 🤝 Contribuer

Toutes les contributions sont bienvenues, même petites : un nouvel outil, une phrase mal comprise,
une faute dans la doc, une capture d'écran…

1. ⭐ **Mets une étoile** au projet, ça aide énormément à le faire connaître
2. 🍴 **Fork** le dépôt et crée une branche (`git checkout -b mon-outil`)
3. 🛠️ Ajoute ton outil en suivant [le guide](docs/ajouter-un-outil.md)
4. ✅ Teste avec `python sesame/tests/test_ia.py`
5. 🚀 Ouvre une **pull request**

Lis [CONTRIBUTING.md](CONTRIBUTING.md) pour les règles du projet.
Tu as trouvé un bug ? [Ouvre une issue](https://github.com/Sh0cked1337/sesame/issues/new/choose).

### Contributeurs

<a href="https://github.com/Sh0cked1337/sesame/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=Sh0cked1337/sesame" alt="Contributeurs">
</a>

## ⭐ Soutenir le projet

Si Sésame t'est utile ou te plaît, **une étoile ⭐ en haut de la page** est le meilleur moyen de le soutenir.
Ça le rend visible pour d'autres et ça motive à continuer.

<a href="https://star-history.com/#Sh0cked1337/sesame&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=Sh0cked1337/sesame&type=Date&theme=dark">
    <img alt="Évolution des étoiles" src="https://api.star-history.com/svg?repos=Sh0cked1337/sesame&type=Date" width="600">
  </picture>
</a>

## 📄 Licence

Distribué sous licence [MIT](LICENSE). Tu peux l'utiliser, le modifier et le partager librement.

<div align="center">
<br>
<img src="docs/images/logo.png" width="64" alt="Logo Sésame">
<br>
<sub>Fait avec ❤️ et zéro euro.</sub>
</div>
