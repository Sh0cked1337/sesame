"""Notifications Windows 11 (toasts) au nom de Sésame, + relais vers la fenêtre de Sésame."""
import winreg
from pathlib import Path

APP_ID = "Sesame.Assistant"
ICONE_PNG = Path(__file__).resolve().parent.parent / "ui" / "sesame.png"

# Fonctions appelées à chaque rappel (la fenêtre de Sésame s'y abonne pour afficher / dire le rappel)
ECOUTEURS: list = []


def _enregistrer_appli():
    """Déclare « Sésame » à Windows pour que ses notifications portent son nom et son icône."""
    if not ICONE_PNG.exists():
        from ui.icone import dessiner
        dessiner(256).save(ICONE_PNG)
    cle = rf"Software\Classes\AppUserModelId\{APP_ID}"
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, cle) as k:
        winreg.SetValueEx(k, "DisplayName", 0, winreg.REG_SZ, "Sésame")
        winreg.SetValueEx(k, "IconUri", 0, winreg.REG_SZ, str(ICONE_PNG))


def notifier(titre: str, message: str, son: bool = True):
    from winotify import Notification, audio
    try:
        _enregistrer_appli()
    except OSError:
        pass
    n = Notification(app_id=APP_ID, title=titre, msg=message, icon=str(ICONE_PNG), duration="long")
    if son:
        n.set_audio(audio.Reminder, loop=False)
    n.show()
    for ecouteur in ECOUTEURS:
        try:
            ecouteur(titre, message)
        except Exception:
            pass
