"""Applications et fenêtres."""
import difflib
import json
import os
import subprocess
import unicodedata

import psutil

from . import CONFIRMER, outil
from ._windows import fenetres_visibles

# Raccourcis pour les noms courants. Valeur = commande, URI ou AppID.
ALIAS = {
    "chrome": "chrome",
    "google chrome": "chrome",
    "navigateur": "chrome",
    "edge": "msedge",
    "explorateur": "explorer",
    "explorateur de fichiers": "explorer",
    "fichiers": "explorer",
    "bloc-notes": "notepad",
    "bloc notes": "notepad",
    "notepad": "notepad",
    "calculatrice": "calc",
    "paramètres": "ms-settings:",
    "parametres": "ms-settings:",
    "réglages": "ms-settings:",
    "gestionnaire des tâches": "taskmgr",
    "gestionnaire de taches": "taskmgr",
    "spotify": "spotify:",
    "invite de commandes": "cmd",
    "terminal": "wt",
    "powershell": "powershell",
    "paint": "mspaint",
    "vs code": "code",
    "vscode": "code",
    "visual studio code": "code",
}

_cache_applis: dict[str, str] | None = None


def _normaliser(texte: str) -> str:
    texte = unicodedata.normalize("NFKD", texte.lower())
    return "".join(c for c in texte if not unicodedata.combining(c)).strip()


def applis_installees() -> dict[str, str]:
    """Nom -> AppID de toutes les applis du menu Démarrer (bureau + Store)."""
    global _cache_applis
    if _cache_applis is None:
        try:
            sortie = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
                 "Get-StartApps | ConvertTo-Json -Compress"],
                capture_output=True, text=True, encoding="utf-8", timeout=20,
            ).stdout
            donnees = json.loads(sortie) if sortie.strip() else []
            if isinstance(donnees, dict):
                donnees = [donnees]
            _cache_applis = {d["Name"]: "appid:" + d["AppID"] for d in donnees}
        except Exception:
            _cache_applis = {}
    return _cache_applis


def trouver_appli(nom: str) -> tuple[str, str, float] | None:
    """Renvoie (nom affiché, cible, score) de l'appli la plus proche, ou None."""
    cle = _normaliser(nom)
    for alias, cible in ALIAS.items():
        if _normaliser(alias) == cle:
            return alias, cible, 1.0

    applis = applis_installees()
    noms = {_normaliser(n): n for n in applis}
    # Correspondance exacte, puis « commence par », puis approximative
    if cle in noms:
        return noms[cle], applis[noms[cle]], 1.0
    debut = [n for n in noms if n.startswith(cle) or cle in n.split()]
    if debut:
        meilleur = min(debut, key=len)
        return noms[meilleur], applis[noms[meilleur]], 0.9
    proches = difflib.get_close_matches(cle, list(noms), n=1, cutoff=0.6)
    if proches:
        score = difflib.SequenceMatcher(None, cle, proches[0]).ratio()
        return noms[proches[0]], applis[noms[proches[0]]], score
    return None


def lancer_cible(cible: str):
    if cible.startswith("appid:"):
        # Appli du menu Démarrer (bureau ou Store)
        subprocess.Popen(["explorer.exe", f"shell:AppsFolder\\{cible[6:]}"])
    elif cible.endswith(":") or "://" in cible:
        os.startfile(cible)                       # URI (ms-settings:, spotify:)
    else:
        subprocess.Popen(f'start "" "{cible}"', shell=True)


@outil(
    "Ouvre une application installée sur le PC (Chrome, Spotify, Discord, Word, "
    "calculatrice, paramètres…).",
    nom=("string", "Nom de l'application, par exemple « chrome » ou « discord »"),
)
def ouvrir_application(nom: str) -> str:
    trouve = trouver_appli(nom)
    if not trouve:
        return f"Aucune application trouvée pour « {nom} »."
    affiche, cible, _ = trouve
    try:
        lancer_cible(cible)
    except Exception as e:
        return f"Impossible d'ouvrir {affiche} : {e}"
    return f"{affiche} ouvert."


@outil(
    "Ferme une application ouverte (proprement, comme en cliquant sur la croix).",
    risque=CONFIRMER,
    nom=("string", "Nom de l'application à fermer, par exemple « chrome »"),
)
def fermer_application(nom: str) -> str:
    cle = _normaliser(nom).replace(" ", "")
    cible = ALIAS.get(_normaliser(nom), cle).rstrip(":")
    trouves = {
        p.info["name"] for p in psutil.process_iter(["name"])
        if p.info["name"] and (cle in _normaliser(p.info["name"]) or
                               _normaliser(p.info["name"]).startswith(cible))
    }
    if not trouves:
        return f"Aucune application « {nom} » ouverte."
    for exe in trouves:
        subprocess.run(["taskkill", "/IM", exe], capture_output=True)
    return f"Fermé : {', '.join(sorted(trouves))}."


@outil("Liste les fenêtres actuellement ouvertes.")
def lister_fenetres() -> str:
    titres = sorted({t for _, t, _ in fenetres_visibles()
                     if t not in ("Program Manager", "Settings", "Paramètres")})
    return "\n".join(titres) if titres else "Aucune fenêtre ouverte."
