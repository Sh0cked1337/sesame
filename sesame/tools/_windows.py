"""Petites fonctions Windows partagées (ctypes, sans dépendance)."""
import ctypes
import ctypes.wintypes as wt
import os
import time
import uuid
from pathlib import Path

user32 = ctypes.windll.user32

# --- Touches clavier -------------------------------------------------------

VK = {
    "lecture_pause": 0xB3,
    "suivant": 0xB0,
    "precedent": 0xB1,
    "stop": 0xB2,
    "muet": 0xAD,
    "entree": 0x0D,
}
KEYEVENTF_KEYUP = 0x0002


def appuyer_touche(code_vk: int):
    user32.keybd_event(code_vk, 0, 0, 0)
    time.sleep(0.02)
    user32.keybd_event(code_vk, 0, KEYEVENTF_KEYUP, 0)


# --- Fenêtres -------------------------------------------------------------

def fenetres_visibles() -> list[tuple[int, str, int]]:
    """Liste (handle, titre, pid) des fenêtres visibles avec un titre."""
    resultat = []
    EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)

    def rappel(hwnd, _):
        if user32.IsWindowVisible(hwnd):
            longueur = user32.GetWindowTextLengthW(hwnd)
            if longueur:
                tampon = ctypes.create_unicode_buffer(longueur + 1)
                user32.GetWindowTextW(hwnd, tampon, longueur + 1)
                pid = wt.DWORD()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                resultat.append((hwnd, tampon.value, pid.value))
        return True

    user32.EnumWindows(EnumWindowsProc(rappel), 0)
    return resultat


# --- Dossiers connus ------------------------------------------------------

_GUID_DOSSIERS = {
    "bureau": "B4BFCC3A-DB2C-424C-B029-7FE99A87C641",
    "documents": "FDD39AD0-238F-46AF-ADB4-6C85480369C7",
    "telechargements": "374DE290-123F-4565-9164-39C4925E467B",
    "images": "33E28130-4E1E-4676-835A-98395C3BC3BB",
    "musique": "4BD8D571-6D19-48D3-BE97-422220080E43",
    "videos": "18989B1D-99B5-455B-841C-AB7C74E4DDFC",
}

_ALIAS_DOSSIERS = {
    "bureau": "bureau", "desktop": "bureau",
    "documents": "documents", "docs": "documents",
    "telechargements": "telechargements", "téléchargements": "telechargements",
    "telechargement": "telechargements", "téléchargement": "telechargements",
    "downloads": "telechargements",
    "images": "images", "photos": "images", "pictures": "images",
    "musique": "musique", "musiques": "musique", "music": "musique",
    "videos": "videos", "vidéos": "videos", "video": "videos", "vidéo": "videos",
}


def _dossier_connu(cle: str) -> Path | None:
    guid = _GUID_DOSSIERS.get(cle)
    if not guid:
        return None

    class GUID(ctypes.Structure):
        _fields_ = [("Data1", wt.DWORD), ("Data2", wt.WORD),
                    ("Data3", wt.WORD), ("Data4", ctypes.c_ubyte * 8)]

    u = uuid.UUID(guid)
    g = GUID(u.time_low, u.time_mid, u.time_hi_version,
             (ctypes.c_ubyte * 8)(*u.bytes[8:]))
    chemin = ctypes.c_wchar_p()
    if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(g), 0, None, ctypes.byref(chemin)) != 0:
        return None
    valeur = chemin.value
    ctypes.windll.ole32.CoTaskMemFree(chemin)
    return Path(valeur)


def resoudre_chemin(texte: str) -> Path:
    """Transforme « téléchargements », « bureau/cours » ou un chemin en Path."""
    texte = os.path.expandvars(texte.strip().strip('"'))
    morceaux = texte.replace("\\", "/").split("/", 1)
    cle = _ALIAS_DOSSIERS.get(morceaux[0].lower().rstrip(":"))
    if cle:
        base = _dossier_connu(cle)
        if base:
            return base / morceaux[1] if len(morceaux) > 1 else base
    return Path(texte).expanduser()
