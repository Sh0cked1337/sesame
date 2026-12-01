# Installation et configuration

## Prérequis

- **Windows 10 ou 11** (Sésame utilise des API Windows : UI Automation, registre, audio…)
- **Python 3.11 ou plus récent** (testé avec 3.13), avec « Add to PATH » coché à l'installation
- **Ollama** pour faire tourner l'IA en local
- Carte graphique avec ~4 Go de VRAM conseillée. Sans GPU, ça marche sur le processeur, en plus lent.

## 1. Installer Ollama et un modèle

```powershell
winget install Ollama.Ollama
ollama pull qwen3:4b-instruct-2507-q4_K_M
```

Le modèle doit savoir **appeler des outils** (function calling). Modèles conseillés :

| Modèle | Taille | Commentaire |
|---|---|---|
| `qwen3:4b-instruct-2507-q4_K_M` | ~2,5 Go | **Recommandé.** Rapide, sans phase de « réflexion », tient dans 4 Go de VRAM |
| `qwen3:8b` | ~5 Go | Plus malin, plus lent ; déborde sur la RAM avec 4 Go de VRAM |

Avec plus de VRAM, tout modèle Ollama compatible outils fonctionne (Qwen, Llama 3.x, Mistral…).

## 2. Installer Sésame

```powershell
git clone https://github.com/Sh0cked1337/sesame.git
cd sesame
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

> Les bibliothèques voix (`faster-whisper`, `sounddevice`, `pyttsx3`), webcam (`opencv-python`) et YouTube
> (`yt-dlp`, `youtube-transcript-api`) ne sont chargées qu'à l'usage : si tu n'en veux pas, retire-les
> de `requirements.txt`, le reste fonctionne.

## 3. Lancer

- **`Sesame.bat`** : interface graphique (sans console). **Alt+S** affiche / masque la fenêtre.
- **`Sesame-terminal.bat`** : mode console, pratique pour voir les outils appelés et déboguer.
- Ou directement : `python sesame/main.py` / `python sesame/main.py --terminal`.

> Si tu utilises un environnement virtuel, les `.bat` appellent le `python` du PATH : active le venv
> ou remplace `python` / `pythonw` par `..\.venv\Scripts\python.exe` / `pythonw.exe` dans les `.bat`.

Au démarrage, Sésame vérifie qu'Ollama répond et que le modèle est installé.
Les commandes rapides (volume, « ouvre chrome »…) fonctionnent même sans IA.

## Configuration : `sesame/config.toml`

```toml
[ia]
modele = "qwen3:4b-instruct-2507-q4_K_M"  # modèle Ollama
hote = "http://localhost:11434"            # adresse d'Ollama
temperature = 0.2
contexte = 4096          # tokens ; plus grand = plus de VRAM
historique_max = 20      # messages gardés dans la conversation
etapes_max = 8           # actions enchaînées max pour une demande

[interface]
opacite = 0.92           # transparence de la fenêtre

[voix]
modele_whisper = "small" # "base" rapide, "small" compromis, "medium" précis mais lent
silence_fin = 1.3        # secondes de silence avant d'arrêter l'écoute
lire_reponses = false    # lire les réponses à voix haute au démarrage

[securite]
confirmations = true     # demander un oui avant les actions risquées
```

## Réglages de l'interface : `sesame/reglages.json`

Créé automatiquement quand tu modifies les réglages dans la fenêtre (thème, fond, ville pour la météo,
heure du résumé du matin…). Un modèle est fourni dans `sesame/reglages.exemple.json`.
Ce fichier est personnel et ignoré par git.

## Où sont mes données ?

| Quoi | Où |
|---|---|
| Notes, tâches, contacts, mémoire, lien d'emploi du temps | `Documents/Sésame/` |
| Photos webcam | `Images/Sésame/` |
| Journal des actions | `sesame/logs/actions.log` |
| Réglages de l'interface, image de fond | `sesame/reglages.json`, `sesame/ui/fonds/` |

## Dépannage

| Problème | Solution |
|---|---|
| « Ollama ne répond pas » | Lance Ollama (menu Démarrer) ou `ollama serve` |
| « modèle introuvable » | `ollama pull <nom du modèle>` puis vérifie `config.toml` |
| Réponses très lentes | Modèle trop gros pour ta VRAM : passe au 4B, baisse `contexte` |
| L'IA n'appelle pas d'outil ou invente | Utilise un modèle « instruct » compatible outils ; formule plus simplement |
| Alt+S ne marche pas | Raccourci déjà pris par une autre appli (message dans la console) |
| Spotify / Discord : rien ne se passe | L'appli bureau doit être installée ; réessaie une fois qu'elle est ouverte |
| Tester le choix des outils sans rien exécuter | `python sesame/tests/test_ia.py` |
