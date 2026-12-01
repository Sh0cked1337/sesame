"""Messagerie : Discord, Telegram, WhatsApp, Signal, e-mail.

Pas d'API ni de compte développeur : Sésame pilote les applis installées au clavier,
comme tu le ferais (recherche du contact, collage du message, Entrée).
L'envoi demande TOUJOURS une confirmation, et Sésame vérifie que la bonne
conversation est ouverte avant d'appuyer sur Entrée quand c'est possible.
"""
import os
import time
import unicodedata
import urllib.parse

import psutil

from . import CONFIRMER, outil
from ._windows import fenetres_visibles
from .productivite import trouver_contact

# Appli -> (exécutable, URI de lancement, raccourci pour chercher une conversation)
APPLIS = {
    "discord": ("discord.exe", "discord://", "^k"),
    "telegram": ("telegram.exe", "tg://", "{ESC}{ESC}"),
    "whatsapp": ("whatsapp.exe", "whatsapp://", "^f"),
    "signal": ("signal.exe", None, "^f"),
}


def _sans_accents(texte: str) -> str:
    texte = unicodedata.normalize("NFKD", texte.lower())
    return "".join(c for c in texte if not unicodedata.combining(c))


def _fenetre_appli(exe: str):
    pids = {p.pid for p in psutil.process_iter(["name"]) if (p.info["name"] or "").lower() == exe}
    fenetres = [(h, t) for h, t, pid in fenetres_visibles() if pid in pids]
    # La fenêtre principale a le plus long titre (les autres sont des fenêtres techniques)
    return max(fenetres, key=lambda f: len(f[1])) if fenetres else None


def _coller(texte: str):
    """Tape un texte via le presse-papiers (gère accents et emojis), puis le restaure."""
    import pyperclip
    from pywinauto.keyboard import send_keys
    ancien = pyperclip.paste()
    pyperclip.copy(texte)
    time.sleep(0.1)
    send_keys("^v")
    time.sleep(0.2)
    pyperclip.copy(ancien)


def _ouvrir_et_focus(appli: str):
    from pywinauto.controls.hwndwrapper import HwndWrapper
    exe, uri, _ = APPLIS[appli]
    fenetre = _fenetre_appli(exe)
    if not fenetre:
        from .apps import lancer_cible, trouver_appli
        trouve = trouver_appli(appli)
        if uri:
            os.startfile(uri)
        elif trouve:
            lancer_cible(trouve[1])
        else:
            return None
        for _ in range(20):
            time.sleep(1)
            fenetre = _fenetre_appli(exe)
            if fenetre:
                time.sleep(2)  # laisse l'appli finir de charger
                break
    if not fenetre:
        return None
    HwndWrapper(fenetre[0]).set_focus()
    time.sleep(0.4)
    return fenetre[0]


@outil(
    "Envoie un message à quelqu'un sur Discord, Telegram, WhatsApp ou Signal. "
    "À utiliser quand l'utilisateur demande d'écrire ou d'envoyer un message à une personne.",
    risque=CONFIRMER,
    appli=("string", "« discord », « telegram », « whatsapp » ou « signal »"),
    destinataire=("string", "Nom de la personne, du serveur ou du salon tel qu'il apparaît dans l'appli"),
    message=("string", "Texte exact du message à envoyer"),
)
def envoyer_message(appli: str, destinataire: str, message: str) -> str:
    from pywinauto.controls.hwndwrapper import HwndWrapper
    from pywinauto.keyboard import send_keys

    appli = _sans_accents(appli).strip()
    if appli not in APPLIS:
        return f"Appli non gérée : {appli}. Choix : {', '.join(APPLIS)}."
    contact = trouver_contact(destinataire)
    pseudo = (contact or {}).get(appli) or destinataire

    hwnd = _ouvrir_et_focus(appli)
    if not hwnd:
        return f"Impossible d'ouvrir {appli}. Est-elle installée ?"

    # 1. Chercher la conversation
    send_keys(APPLIS[appli][2])
    time.sleep(0.5)
    _coller(pseudo)
    time.sleep(1.5)
    send_keys("{ENTER}")
    time.sleep(1.5)

    # 2. Vérifier la conversation ouverte (Discord affiche son nom dans le titre)
    if appli == "discord":
        titre = HwndWrapper(hwnd).window_text()
        if _sans_accents(pseudo).lstrip("@#") not in _sans_accents(titre):
            return (f"Annulé : Discord a ouvert « {titre} » au lieu de « {pseudo} ». "
                    "Rien n'a été envoyé.")

    # 3. Écrire et envoyer
    _coller(message)
    time.sleep(0.3)
    send_keys("{ENTER}")
    return f"Message envoyé à {pseudo} sur {appli.capitalize()} : « {message} »"


def _risque_discord(arguments: dict) -> str:
    # Rejoindre un vocal se voit par les autres membres : on confirme
    return CONFIRMER if arguments.get("vocal") else "libre"


@outil(
    "Va sur un serveur Discord et, si demandé, ouvre un salon texte ou rejoint un salon vocal. "
    "Pour « va dans le serveur X », « rejoins le vocal Général sur X ».",
    risque=_risque_discord,
    serveur=("string", "Nom du serveur Discord"),
    salon=("string", "Nom du salon (facultatif), par exemple « Général »"),
    vocal=("boolean", "true pour rejoindre un salon VOCAL, false pour un salon texte"),
)
def discord_aller(serveur: str, salon: str = "", vocal: bool = False) -> str:
    from pywinauto.controls.hwndwrapper import HwndWrapper
    from pywinauto.keyboard import send_keys

    hwnd = _ouvrir_et_focus("discord")
    if not hwnd:
        return "Impossible d'ouvrir Discord."
    # Sélecteur rapide de Discord : « * » = serveurs
    send_keys("^k")
    time.sleep(0.5)
    _coller("*" + serveur)
    time.sleep(1.3)
    send_keys("{ENTER}")
    time.sleep(1.8)
    titre = HwndWrapper(hwnd).window_text()
    if _sans_accents(serveur) not in _sans_accents(titre):
        return f"Je n'ai pas trouvé le serveur « {serveur} » (Discord affiche « {titre} »)."
    if not salon:
        return f"Serveur « {serveur} » ouvert."

    from .ecran import _fenetre
    fenetre = _fenetre("discord")
    cle = _sans_accents(salon)
    candidats = []
    for _ in range(2):  # 2e passage : l'accessibilité de Discord se réveille parfois au 1er
        for el in fenetre.descendants():
            try:
                ct = el.element_info.control_type
                nom = _sans_accents(el.window_text())
            except Exception:
                continue
            # Salons texte = liens « x (salon textuel) », salons vocaux = boutons « X (salon vocal) »
            if ct in ("Hyperlink", "Button", "ListItem", "TreeItem") and cle in nom and (
                    "salon" in nom or "channel" in nom or not vocal):
                est_vocal = "vocal" in nom or "voice" in nom
                if est_vocal == bool(vocal):
                    candidats.append(el)
        if candidats:
            break
        time.sleep(0.8)
    if not candidats:
        type_salon = "vocal" if vocal else "texte"
        return f"Salon {type_salon} « {salon} » introuvable sur « {serveur} »."
    cible = candidats[0]
    nom_salon = cible.window_text()
    try:
        cible.click_input()
    except Exception:
        cible.invoke()
    time.sleep(1.5)
    if vocal:
        connecte = any(_sans_accents(b.window_text()).startswith(("deconnecter", "disconnect"))
                       for b in fenetre.descendants(control_type="Button") if b.window_text())
        return (f"Connecté au salon vocal « {nom_salon} » sur « {serveur} »." if connecte
                else f"J'ai cliqué sur « {nom_salon} », mais je ne vois pas la connexion vocale.")
    return f"Salon « {nom_salon} » ouvert sur « {serveur} »."


@outil(
    "Prépare un e-mail (Gmail, Outlook…) prêt à envoyer : destinataire, objet et texte remplis. "
    "L'utilisateur n'a plus qu'à cliquer sur Envoyer.",
    destinataire=("string", "Adresse e-mail ou nom d'un contact enregistré"),
    objet=("string", "Objet de l'e-mail"),
    message=("string", "Corps de l'e-mail"),
    service=("string", "« gmail » (par défaut) ou « outlook » / « defaut » pour l'appli de mail de Windows"),
)
def preparer_email(destinataire: str, objet: str, message: str, service: str = "gmail") -> str:
    import webbrowser
    adresse = destinataire
    if "@" not in destinataire:
        contact = trouver_contact(destinataire)
        if not contact or not contact.get("email"):
            return (f"Je n'ai pas l'adresse e-mail de {destinataire}. "
                    "Donne-la-moi ou enregistre-la avec ajouter_contact.")
        adresse = contact["email"]
    q = urllib.parse.quote
    if service.lower().startswith("gmail"):
        url = (f"https://mail.google.com/mail/?view=cm&fs=1&to={q(adresse)}"
               f"&su={q(objet)}&body={q(message)}")
    else:
        url = f"mailto:{adresse}?subject={q(objet)}&body={q(message)}"
    webbrowser.open(url)
    return f"E-mail prêt pour {adresse} (objet : {objet}). Il reste à cliquer sur Envoyer."
