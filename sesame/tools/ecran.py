"""Pilotage générique des applis : lire une fenêtre, cliquer, taper, raccourcis.

C'est ce qui permet à Sésame d'agir dans une appli pour laquelle il n'a pas d'outil dédié :
il lit la liste des boutons / liens / champs visibles (UI Automation de Windows),
puis clique sur l'élément choisi par son numéro.
"""
import time

import psutil

from . import CONFIRMER, LIBRE, outil
from ._windows import fenetres_visibles

TYPES = ("Button", "Hyperlink", "Edit", "ListItem", "MenuItem", "TabItem", "CheckBox",
         "RadioButton", "ComboBox", "TreeItem", "DataItem")
MOTS_SENSIBLES = ("envoyer", "send", "supprimer", "delete", "payer", "pay", "acheter", "buy",
                  "commander", "confirmer", "confirm", "valider", "publier", "post", "désinstaller")

_derniers: list = []  # éléments numérotés de la dernière lecture


def _fenetre(nom: str):
    from pywinauto.controls.hwndwrapper import HwndWrapper
    cle = nom.lower().strip()
    candidates = []
    for hwnd, titre, pid in fenetres_visibles():
        try:
            exe = psutil.Process(pid).name().lower()
        except psutil.Error:
            exe = ""
        if cle in titre.lower() or cle in exe:
            candidates.append((hwnd, titre))
    if not candidates:
        return None
    hwnd = max(candidates, key=lambda c: len(c[1]))[0]
    from pywinauto import Desktop
    for w in Desktop(backend="uia").windows():
        if w.handle == hwnd:
            return w
    return HwndWrapper(hwnd)


@outil("Lit les éléments cliquables d'une fenêtre ouverte (boutons, liens, champs, onglets) "
       "et les numérote. À utiliser avant cliquer_element, quand aucun autre outil ne convient.",
       fenetre=("string", "Nom de l'appli ou mot du titre de la fenêtre, par exemple « chrome » ou « discord »"),
       filtre=("string", "Mot pour ne garder que les éléments qui le contiennent (facultatif)"))
def lire_fenetre(fenetre: str, filtre: str = "") -> str:
    global _derniers
    w = _fenetre(fenetre)
    if w is None:
        return f"Aucune fenêtre « {fenetre} » ouverte."
    w.set_focus()
    time.sleep(0.3)
    elements = []
    for _ in range(2):  # la 1re lecture réveille l'accessibilité de certaines applis
        elements = []
        for el in w.descendants():
            try:
                ct = el.element_info.control_type
                nom = el.window_text().strip()
            except Exception:
                continue
            if ct in TYPES and nom and (not filtre or filtre.lower() in nom.lower()):
                r = el.rectangle()
                if r.width() > 0 and r.height() > 0:
                    elements.append((ct, nom, el))
        if len(elements) > 3:
            break
    _derniers = [e[2] for e in elements[:80]]
    if not _derniers:
        return "Aucun élément cliquable trouvé."
    lignes = [f"{i}. [{ct}] {nom[:70]}" for i, (ct, nom, _) in enumerate(elements[:80], 1)]
    return f"Fenêtre « {w.window_text()} » :\n" + "\n".join(lignes)


def _risque_clic(arguments: dict) -> str:
    try:
        nom = _derniers[int(arguments.get("numero", 0)) - 1].window_text().lower()
    except Exception:
        return LIBRE
    return CONFIRMER if any(m in nom for m in MOTS_SENSIBLES) else LIBRE


@outil("Clique sur un élément numéroté par lire_fenetre.",
       risque=_risque_clic,
       numero=("integer", "Numéro de l'élément dans la dernière liste"))
def cliquer_element(numero: int) -> str:
    if not 0 < int(numero) <= len(_derniers):
        return "Numéro invalide : relis la fenêtre avec lire_fenetre."
    el = _derniers[int(numero) - 1]
    nom = el.window_text()
    try:
        el.invoke()
    except Exception:
        try:
            el.click_input()
        except Exception as e:
            return f"Clic impossible sur « {nom} » : {e}"
    time.sleep(0.8)
    return f"Clic sur « {nom} »."


def _risque_ecriture(arguments: dict) -> str:
    return CONFIRMER if arguments.get("envoyer", True) else LIBRE


@outil(direct=True, description="Ouvre une appli (Claude, ChatGPT, Bloc-notes, Word…), écrit un texte dans sa zone de saisie "
       "et l'envoie avec Entrée. Pour « ouvre Claude et demande-lui… », « écris … dans le bloc-notes ».",
       risque=_risque_ecriture,
       appli=("string", "Nom de l'appli, par exemple « claude » ou « bloc-notes »"),
       texte=("string", "Texte exact à écrire"),
       envoyer=("boolean", "true pour appuyer sur Entrée après (par défaut), false pour juste écrire"))
def ecrire_dans_appli(appli: str, texte: str, envoyer: bool = True) -> str:
    from pywinauto.keyboard import send_keys

    from .apps import lancer_cible, trouver_appli
    from .messagerie import _coller

    w = _fenetre(appli)
    if w is None:
        trouve = trouver_appli(appli)
        if not trouve:
            return f"Appli « {appli} » introuvable."
        lancer_cible(trouve[1])
        for _ in range(20):
            time.sleep(1)
            w = _fenetre(appli)
            if w is not None:
                time.sleep(2.5)  # laisse l'appli finir de charger
                break
    if w is None:
        return f"« {appli} » ne s'est pas ouvert."
    w.set_focus()
    time.sleep(0.6)
    # Si l'appli a un champ de saisie, on clique dedans (sinon on écrit là où est le curseur)
    try:
        champs = [e for e in w.descendants(control_type="Edit") if e.rectangle().width() > 150]
        if champs:
            champs[-1].click_input()  # le dernier champ = en général la zone de message, en bas
            time.sleep(0.3)
    except Exception:
        pass
    _coller(texte)
    if envoyer:
        time.sleep(0.3)
        send_keys("{ENTER}")
    return f"Écrit dans {appli}" + (" et envoyé" if envoyer else "") + f" : « {texte} »"


@outil("Tape un texte dans le champ actif de l'appli au premier plan (ne valide pas).",
       texte=("string", "Texte à écrire"))
def ecrire_texte(texte: str) -> str:
    from .messagerie import _coller
    _coller(texte)
    return f"Texte écrit : « {texte[:80]} »"


@outil("Appuie sur des touches ou un raccourci clavier dans l'appli au premier plan. "
       "Syntaxe : ^ = Ctrl, + = Maj, % = Alt, {ENTER}, {TAB}, {ESC}, {F5}… "
       "Exemples : « ^t » nouvel onglet, « ^w » fermer l'onglet, « {ENTER} » valider.",
       risque=CONFIRMER,
       touches=("string", "Touches à envoyer"))
def appuyer_touches(touches: str) -> str:
    from pywinauto.keyboard import send_keys
    send_keys(touches)
    return f"Touches envoyées : {touches}"
