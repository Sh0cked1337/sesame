"""Système : son, luminosité, infos, alimentation, presse-papiers, thème, minuteurs."""
import ctypes
import datetime
import subprocess
import threading
import winreg

import psutil

from . import CONFIRMER, outil
from ._windows import resoudre_chemin

JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
        "août", "septembre", "octobre", "novembre", "décembre"]


def _volume_endpoint():
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    haut_parleurs = AudioUtilities.GetSpeakers()
    if hasattr(haut_parleurs, "EndpointVolume"):        # pycaw récent
        return haut_parleurs.EndpointVolume
    from ctypes import POINTER, cast
    from comtypes import CLSCTX_ALL
    interface = haut_parleurs.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    return cast(interface, POINTER(IAudioEndpointVolume))


def _borner(n, mini=0, maxi=100) -> int:
    return max(mini, min(maxi, int(n)))


@outil("Règle le volume du PC à un niveau précis.",
       niveau=("integer", "Volume de 0 à 100"))
def regler_volume(niveau: int) -> str:
    niveau = _borner(niveau)
    vol = _volume_endpoint()
    vol.SetMute(0, None)
    vol.SetMasterVolumeLevelScalar(niveau / 100, None)
    return f"Volume réglé à {niveau} %."


@outil("Monte ou baisse le volume d'un certain nombre de points.",
       delta=("integer", "Variation, par exemple 10 pour monter ou -10 pour baisser"))
def changer_volume(delta: int) -> str:
    vol = _volume_endpoint()
    actuel = round(vol.GetMasterVolumeLevelScalar() * 100)
    return regler_volume(actuel + int(delta))


@outil("Coupe ou remet le son du PC.",
       muet=("boolean", "true pour couper le son, false pour le remettre"))
def couper_son(muet: bool = True) -> str:
    _volume_endpoint().SetMute(1 if muet else 0, None)
    return "Son coupé." if muet else "Son remis."


@outil("Règle la luminosité de l'écran.",
       niveau=("integer", "Luminosité de 0 à 100"))
def regler_luminosite(niveau: int) -> str:
    import screen_brightness_control as sbc
    niveau = _borner(niveau)
    sbc.set_brightness(niveau)
    return f"Luminosité réglée à {niveau} %."


@outil("Donne la date et l'heure actuelles.")
def date_heure() -> str:
    m = datetime.datetime.now()
    return f"Nous sommes le {JOURS[m.weekday()]} {m.day} {MOIS[m.month - 1]} {m.year}, il est {m:%H:%M}."


@outil("Donne l'état du PC : batterie, processeur, mémoire, espace disque.")
def infos_systeme() -> str:
    lignes = []
    batterie = psutil.sensors_battery()
    if batterie:
        etat = "en charge" if batterie.power_plugged else "sur batterie"
        lignes.append(f"Batterie : {batterie.percent:.0f} % ({etat})")
    lignes.append(f"Processeur : {psutil.cpu_percent(interval=0.5):.0f} % utilisé")
    mem = psutil.virtual_memory()
    lignes.append(f"Mémoire : {mem.percent:.0f} % utilisée ({mem.available / 2**30:.1f} Go libres)")
    for part in psutil.disk_partitions():
        if "fixed" in part.opts or part.fstype:
            try:
                d = psutil.disk_usage(part.mountpoint)
                lignes.append(f"Disque {part.mountpoint} : {d.free / 2**30:.0f} Go libres sur {d.total / 2**30:.0f} Go")
            except OSError:
                pass
    return "\n".join(lignes)


@outil("Verrouille la session Windows (écran de connexion).")
def verrouiller_pc() -> str:
    ctypes.windll.user32.LockWorkStation()
    return "PC verrouillé."


@outil("Met le PC en veille.", risque=CONFIRMER)
def mettre_en_veille() -> str:
    subprocess.Popen(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"])
    return "Mise en veille."


@outil("Éteint le PC (dans 30 secondes, annulable avec annuler_extinction).", risque=CONFIRMER)
def eteindre_pc() -> str:
    subprocess.run(["shutdown", "/s", "/t", "30"])
    return "Extinction dans 30 secondes."


@outil("Redémarre le PC (dans 30 secondes, annulable avec annuler_extinction).", risque=CONFIRMER)
def redemarrer_pc() -> str:
    subprocess.run(["shutdown", "/r", "/t", "30"])
    return "Redémarrage dans 30 secondes."


@outil("Annule une extinction ou un redémarrage programmé.")
def annuler_extinction() -> str:
    subprocess.run(["shutdown", "/a"], capture_output=True)
    return "Extinction annulée."


@outil("Prend une capture d'écran et l'enregistre dans Images/Sésame.")
def capture_ecran() -> str:
    import mss
    dossier = resoudre_chemin("images") / "Sésame"
    dossier.mkdir(parents=True, exist_ok=True)
    fichier = dossier / f"capture_{datetime.datetime.now():%Y-%m-%d_%H-%M-%S}.png"
    with mss.mss() as ecran:
        ecran.shot(mon=-1, output=str(fichier))
    return f"Capture enregistrée : {fichier}"


@outil("Lit le texte actuellement copié dans le presse-papiers.")
def lire_presse_papiers() -> str:
    import pyperclip
    texte = pyperclip.paste()
    return texte[:2000] if texte else "Le presse-papiers est vide."


@outil("Copie un texte dans le presse-papiers.",
       texte=("string", "Texte à copier"))
def copier_texte(texte: str) -> str:
    import pyperclip
    pyperclip.copy(texte)
    return "Texte copié."


@outil("Active le mode sombre ou le mode clair de Windows.",
       sombre=("boolean", "true pour le mode sombre, false pour le mode clair"))
def mode_sombre(sombre: bool = True) -> str:
    cle = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, cle, 0, winreg.KEY_SET_VALUE) as k:
        valeur = 0 if sombre else 1
        winreg.SetValueEx(k, "AppsUseLightTheme", 0, winreg.REG_DWORD, valeur)
        winreg.SetValueEx(k, "SystemUsesLightTheme", 0, winreg.REG_DWORD, valeur)
    return "Mode sombre activé." if sombre else "Mode clair activé."


@outil("Lance un minuteur ou un rappel : affiche un message après un délai.",
       minutes=("number", "Délai en minutes"),
       message=("string", "Message à afficher à la fin"))
def minuteur(minutes: float, message: str = "Minuteur terminé !") -> str:
    def sonner():
        from .notifications import notifier
        try:
            notifier("⏰ Rappel", message)
        except Exception:  # secours si les notifications Windows sont désactivées
            ctypes.windll.user32.MessageBoxW(0, message, "Sésame — rappel", 0x40 | 0x40000)
    t = threading.Timer(float(minutes) * 60, sonner)
    t.daemon = True
    t.start()
    secondes = round(float(minutes) * 60)
    duree = f"{secondes} secondes" if secondes < 120 else f"{secondes / 60:g} minutes"
    return f"Rappel programmé dans {duree} : « {message} »."


@outil("Exécute une commande PowerShell et renvoie le résultat. "
       "À utiliser seulement si aucun autre outil ne convient.",
       risque=CONFIRMER,
       commande=("string", "Commande PowerShell à exécuter"))
def executer_powershell(commande: str) -> str:
    r = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "[Console]::OutputEncoding=[Text.Encoding]::UTF8;" + commande],
        capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    sortie = (r.stdout + r.stderr).strip()
    return sortie[:3000] if sortie else "Commande exécutée (aucune sortie)."
