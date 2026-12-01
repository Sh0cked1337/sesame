"""Musique : contrôle média et Spotify.

Spotify est piloté via son interface (UI Automation), sans API ni clé :
on ouvre la recherche « spotify:search:… » puis on clique sur le premier
bouton « Lecture » des résultats.
"""
import os
import time
import urllib.parse

from . import outil
from ._windows import VK, appuyer_touche, fenetres_visibles

# Noms du bouton lecture selon la langue de Spotify
NOMS_LECTURE = ("play", "lecture", "lire")


def _titre_spotify() -> str | None:
    import psutil
    pids = {p.pid for p in psutil.process_iter(["name"]) if (p.info["name"] or "").lower() == "spotify.exe"}
    for _, titre, pid in fenetres_visibles():
        if pid in pids:
            return titre
    return None


def _fenetre_spotify():
    from pywinauto import Desktop
    for w in Desktop(backend="uia").windows(class_name="Chrome_WidgetWin_1"):
        try:
            if w.element_info.process_id and _est_spotify(w.element_info.process_id):
                return w
        except Exception:
            continue
    return None


def _est_spotify(pid: int) -> bool:
    import psutil
    try:
        return psutil.Process(pid).name().lower() == "spotify.exe"
    except psutil.Error:
        return False


def _premier_bouton_lecture(fenetre, recherche: str):
    """Premier bouton lecture dans la zone des résultats de CETTE recherche
    (évite de cliquer sur les résultats d'une recherche précédente)."""
    mots = recherche.lower().split()
    zone = None
    for g in fenetre.descendants(control_type="Group"):
        nom = urllib.parse.unquote_plus(g.window_text().lower())
        if nom.startswith(("search for", "rechercher", "recherche")) and all(m in nom for m in mots):
            zone = g
            break
    if zone is None:
        return None
    for b in zone.descendants(control_type="Button"):
        nom = b.window_text().strip().lower()
        if nom in NOMS_LECTURE or nom.startswith(tuple(n + " " for n in NOMS_LECTURE)):
            return b
    return None


@outil("Joue un titre, un artiste, un album ou une playlist sur Spotify. "
       "À utiliser dès que l'utilisateur demande de lancer, jouer ou mettre une musique.",
       recherche=("string", "Ce qu'il faut jouer, par exemple « Last Friday Night Katy Perry »"))
def spotify_jouer(recherche: str) -> str:
    os.startfile("spotify:search:" + urllib.parse.quote(recherche))

    # Attend que les résultats apparaissent (Spotify peut être en train de démarrer)
    bouton = None
    fin = time.time() + 20
    while time.time() < fin:
        time.sleep(1)
        try:
            fenetre = _fenetre_spotify()
            if fenetre:
                # La 1re lecture de l'arbre réveille l'accessibilité de Spotify
                bouton = _premier_bouton_lecture(fenetre, recherche)
            if bouton is not None:
                break
        except Exception:
            continue
    if bouton is None:
        return f"Recherche « {recherche} » ouverte dans Spotify, mais je n'ai pas trouvé de bouton lecture."

    time.sleep(0.5)  # laisse les résultats se stabiliser
    try:
        bouton = _premier_bouton_lecture(_fenetre_spotify(), recherche) or bouton
        bouton.invoke()
    except Exception:
        bouton.click_input()

    time.sleep(2)
    titre = _titre_spotify()
    if titre and titre.lower() not in ("spotify", "spotify premium", "spotify free"):
        return f"Lecture sur Spotify : {titre}"
    return f"Lecture lancée sur Spotify ({recherche})."


def _boutons(fenetre):
    """(nom en minuscules, bouton) — ignore les éléments qui disparaissent pendant la lecture."""
    resultat = []
    for b in fenetre.descendants(control_type="Button"):
        try:
            resultat.append((b.window_text().strip().lower(), b))
        except Exception:
            continue
    return resultat


def _bouton(fenetre, *noms_exacts, commence_par=()):
    for nom, b in _boutons(fenetre):
        if nom in noms_exacts or (commence_par and nom.startswith(commence_par)):
            return b
    return None


def _etat_aleatoire(fenetre):
    """Spotify fait tourner 3 états : normal -> aléatoire -> aléatoire intelligent.
    Le bouton annonce l'état SUIVANT : « Enable Shuffle » = actuellement normal, etc."""
    for nom, b in _boutons(fenetre):
        if nom.startswith(("enable smart shuffle", "activer la lecture aléatoire intelligente")):
            return "aleatoire", b
        if nom.startswith(("enable shuffle", "activer la lecture aléatoire")):
            return "normal", b
        if nom.startswith(("disable shuffle", "désactiver la lecture aléatoire")):
            return "intelligent", b
    return None, None


def _regler_aleatoire(fenetre, actif: bool) -> str:
    for _ in range(3):
        etat, b = _etat_aleatoire(fenetre)
        if etat is None:
            return "bouton aléatoire introuvable"
        if (etat != "normal") == actif:
            return "aléatoire " + ("activé" if actif else "désactivé")
        b.invoke()
        time.sleep(0.6)
    return "aléatoire non modifié"


@outil("Joue quelque chose de la bibliothèque Spotify de l'utilisateur : ses titres likés, "
       "une de ses playlists ou un de ses artistes, avec lecture aléatoire possible. "
       "À utiliser pour « mets de la musique au hasard », « lance mes titres likés », « lance ma playlist X ».",
       nom=("string", "« titres likés » (par défaut) ou le nom d'une playlist / d'un artiste de la bibliothèque"),
       aleatoire=("boolean", "true pour mélanger (par défaut true)"))
def spotify_bibliotheque(nom: str = "titres likés", aleatoire: bool = True) -> str:
    cle = nom.lower().strip()
    likes = cle in ("", "titres likés", "titres likes", "likés", "likes", "liked songs", "mes likes",
                    "coups de coeur", "titres aimés", "au hasard", "aléatoire")
    os.startfile("spotify:collection:tracks" if likes else "spotify:")
    fin, bouton, fenetre = time.time() + 15, None, None
    while time.time() < fin and bouton is None:
        time.sleep(1)
        try:
            fenetre = _fenetre_spotify()
            if not fenetre:
                continue
            if likes:
                bouton = _bouton(fenetre, "play liked songs", "lire titres likés", "lecture titres likés")
            else:
                # Boutons « Play <nom> » de la colonne Bibliothèque
                for n, b in _boutons(fenetre):
                    if n.startswith(("play ", "lire ", "lecture ")) and cle in n:
                        bouton = b
                        break
        except Exception:
            continue
    if bouton is None:
        return f"« {nom} » introuvable dans ta bibliothèque Spotify."
    bouton.invoke()  # lancer d'abord : le bouton aléatoire s'applique à ce qui joue
    time.sleep(1.5)
    info_alea = _regler_aleatoire(fenetre, bool(aleatoire))
    if aleatoire:
        time.sleep(0.5)
        appuyer_touche(VK["suivant"])  # passe au 1er titre tiré au hasard
    time.sleep(2)
    titre = _titre_spotify() or "?"
    return f"Lecture de « {nom} » ({info_alea}). En cours : {titre}"


@outil("Contrôle la musique ou la vidéo en cours (Spotify, YouTube…).",
       action=("string", "« lecture_pause », « suivant » ou « precedent »"))
def controle_media(action: str) -> str:
    action = action.lower().replace("é", "e").replace("è", "e")
    if action in ("pause", "lecture", "play", "reprendre", "stop"):
        action = "lecture_pause"
    if action not in ("lecture_pause", "suivant", "precedent"):
        return "Action inconnue : utilise lecture_pause, suivant ou precedent."
    appuyer_touche(VK[action])
    noms = {"lecture_pause": "Lecture/pause", "suivant": "Titre suivant", "precedent": "Titre précédent"}
    return noms[action] + "."


@outil("Indique la musique en cours de lecture sur Spotify.")
def musique_en_cours() -> str:
    titre = _titre_spotify()
    if titre is None:
        return "Spotify n'est pas ouvert."
    if titre.lower() in ("spotify", "spotify premium", "spotify free"):
        return "Rien en lecture sur Spotify (en pause)."
    return f"En cours : {titre}"
