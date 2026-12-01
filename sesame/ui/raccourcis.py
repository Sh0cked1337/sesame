"""Raccourci bureau et démarrage automatique avec Windows (fichiers .lnk)."""
import os
import subprocess
import sys
from pathlib import Path

from ui.icone import creer_icone

MAIN = Path(__file__).resolve().parent.parent / "main.py"
NOM = "Sésame.lnk"


def _pythonw() -> str:
    exe = Path(sys.executable)
    candidat = exe.with_name("pythonw.exe")
    return str(candidat if candidat.exists() else exe)


def _dossier_demarrage() -> Path:
    return Path(os.environ["APPDATA"]) / r"Microsoft\Windows\Start Menu\Programs\Startup"


def _dossier_bureau() -> Path:
    from tools._windows import resoudre_chemin
    return resoudre_chemin("bureau")


def creer_lnk(destination: Path):
    """Crée un raccourci qui lance Sésame sans console, avec son icône."""
    icone = creer_icone()
    script = (
        "$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:LNK);"
        "$s.TargetPath=$env:CIBLE;$s.Arguments=$env:ARGS;"
        "$s.WorkingDirectory=$env:DOSSIER;$s.IconLocation=$env:ICONE;"
        "$s.Description='Sésame, assistant IA local';$s.Save()"
    )
    env = dict(os.environ, LNK=str(destination), CIBLE=_pythonw(), ARGS=f'"{MAIN}"',
               DOSSIER=str(MAIN.parent), ICONE=str(icone))
    subprocess.run(["powershell", "-NoProfile", "-Command", script], env=env,
                   capture_output=True, check=True)


def creer_raccourci_bureau() -> Path:
    lnk = _dossier_bureau() / NOM
    creer_lnk(lnk)
    return lnk


def demarrage_auto_actif() -> bool:
    return (_dossier_demarrage() / NOM).exists()


def regler_demarrage_auto(actif: bool):
    lnk = _dossier_demarrage() / NOM
    if actif:
        creer_lnk(lnk)
    elif lnk.exists():
        lnk.unlink()
