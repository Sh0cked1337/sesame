"""Fichiers et dossiers. Les suppressions vont toujours à la corbeille."""
import os
import shutil
from pathlib import Path

from . import CONFIRMER, outil
from ._windows import resoudre_chemin

# Dossiers ignorés pendant les recherches (lents et inutiles)
IGNORES = {"node_modules", ".git", "__pycache__", "AppData", "$Recycle.Bin", ".venv", "venv"}

CATEGORIES = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".heic", ".svg"},
    "Vidéos": {".mp4", ".mkv", ".avi", ".mov", ".webm"},
    "Musique": {".mp3", ".wav", ".flac", ".m4a", ".ogg"},
    "Documents": {".pdf", ".doc", ".docx", ".odt", ".txt", ".md", ".rtf"},
    "Tableurs": {".xls", ".xlsx", ".csv", ".ods"},
    "Présentations": {".ppt", ".pptx", ".odp"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz"},
    "Programmes": {".exe", ".msi"},
    "Code": {".py", ".js", ".ts", ".html", ".css", ".java", ".c", ".cpp", ".json"},
}


def _taille(octets: int) -> str:
    for unite in ("o", "Ko", "Mo", "Go"):
        if octets < 1024:
            return f"{octets:.0f} {unite}"
        octets /= 1024
    return f"{octets:.1f} To"


MOTS_VIDES = {"mon", "ma", "mes", "le", "la", "les", "l", "de", "du", "des", "d", "un", "une", "fichier",
               "document", "doc", "sur", "pour", "avec", "et", "a", "au", "aux", "en", "que", "j", "ai", "mis"}


def _mots(requete: str) -> list[str]:
    import re
    mots = re.findall(r"[\w.\-]+", requete.lower().replace("'", " "))
    return [m for m in mots if m not in MOTS_VIDES and len(m) > 1] or [requete.lower()]


def _recherche_windows(mots: list[str], dossier: Path | None, limite: int = 15):
    """Index de recherche Windows : quasi instantané, cherche aussi DANS le contenu des fichiers."""
    import urllib.parse

    import win32com.client
    conditions = [f"CONTAINS(*, '\"{m.replace(chr(39), '')}*\"')" for m in mots]
    if dossier:
        conditions.append(f"SCOPE='file:{dossier.as_posix()}'")
    requete = (f"SELECT TOP {limite} System.ItemUrl, System.DateModified, System.Size FROM SYSTEMINDEX "
               f"WHERE {' AND '.join(conditions)} AND System.Kind <> 'folder' "
               f"ORDER BY System.DateModified DESC")
    connexion = win32com.client.Dispatch("ADODB.Connection")
    connexion.Open("Provider=Search.CollatorDSO;Extended Properties='Application=Windows';")
    resultats, _ = connexion.Execute(requete)
    trouves = []
    while not resultats.EOF:
        url = resultats.Fields.Item("System.ItemUrl").Value or ""
        if url.startswith("file:"):
            chemin = Path(urllib.parse.unquote(url[5:].lstrip("/")))
            date = resultats.Fields.Item("System.DateModified").Value
            trouves.append((chemin, str(date)[:10] if date else ""))
        resultats.MoveNext()
    connexion.Close()
    return trouves


def _recherche_disque(mots: list[str], racine: Path, limite: int = 15):
    import time
    fin = time.time() + 15
    trouves = []
    for chemin_dossier, sous_dossiers, fichiers in os.walk(racine):
        sous_dossiers[:] = [d for d in sous_dossiers if d not in IGNORES and not d.startswith(".")]
        for f in fichiers:
            fl = f.lower()
            if all(m in fl for m in mots):
                trouves.append((Path(chemin_dossier) / f, ""))
        if len(trouves) >= limite or time.time() > fin:
            break
    return trouves[:limite]


@outil(direct=True, description="Cherche des fichiers sur le PC par mots-clés, dans leur nom ET leur contenu "
       "(rapports, cours, CV, factures…). Les plus récents d'abord.",
       recherche=("string", "Mots-clés, par exemple « rapport asptt » ou « facture edf »"),
       dossier=("string", "Facultatif : limiter à « téléchargements », « documents », « bureau » ou un chemin"))
def chercher_fichier(recherche: str, dossier: str = "") -> str:
    mots = _mots(recherche)
    racine = resoudre_chemin(dossier) if dossier else None
    try:
        trouves = _recherche_windows(mots, racine)
    except Exception:
        trouves = []
    if not trouves:  # index indisponible ou fichier non indexé : parcours du disque
        trouves = _recherche_disque(mots, racine or Path.home())
    if not trouves:
        return f"Aucun fichier trouvé pour « {recherche} »."
    lignes = [f"{i}. {p}" + (f" (modifié le {d})" if d else "") for i, (p, d) in enumerate(trouves, 1)]
    return f"{len(trouves)} fichier(s) trouvé(s) :\n" + "\n".join(lignes)


@outil("Ouvre un fichier ou un dossier avec l'application par défaut.",
       chemin=("string", "Chemin du fichier/dossier, ou « téléchargements », « bureau »…"))
def ouvrir_fichier(chemin: str) -> str:
    p = resoudre_chemin(chemin)
    if not p.exists():
        return f"Introuvable : {p}"
    os.startfile(p)
    return f"Ouvert : {p}"


@outil("Liste le contenu d'un dossier.",
       chemin=("string", "Chemin du dossier, ou « téléchargements », « bureau »…"))
def lister_dossier(chemin: str) -> str:
    p = resoudre_chemin(chemin)
    if not p.is_dir():
        return f"Dossier introuvable : {p}"
    elements = sorted(p.iterdir(), key=lambda e: (not e.is_dir(), e.name.lower()))
    lignes = []
    for e in elements[:60]:
        if e.is_dir():
            lignes.append(f"[dossier] {e.name}")
        else:
            try:
                lignes.append(f"{e.name} ({_taille(e.stat().st_size)})")
            except OSError:
                lignes.append(e.name)
    if len(elements) > 60:
        lignes.append(f"… et {len(elements) - 60} autres éléments")
    return f"{p} :\n" + "\n".join(lignes) if lignes else f"{p} est vide."


@outil("Crée un dossier.",
       chemin=("string", "Chemin du dossier à créer, par exemple « bureau/Cours »"))
def creer_dossier(chemin: str) -> str:
    p = resoudre_chemin(chemin)
    p.mkdir(parents=True, exist_ok=True)
    return f"Dossier créé : {p}"


@outil("Déplace ou renomme un fichier ou un dossier.",
       risque=CONFIRMER,
       source=("string", "Chemin de l'élément à déplacer"),
       destination=("string", "Nouveau chemin ou dossier de destination"))
def deplacer(source: str, destination: str) -> str:
    src, dst = resoudre_chemin(source), resoudre_chemin(destination)
    if not src.exists():
        return f"Introuvable : {src}"
    if dst.is_dir():
        dst = dst / src.name
    if dst.exists():
        return f"Annulé : {dst} existe déjà."
    shutil.move(str(src), str(dst))
    return f"Déplacé vers {dst}"


@outil("Envoie un fichier ou un dossier à la corbeille.",
       risque=CONFIRMER,
       chemin=("string", "Chemin de l'élément à supprimer"))
def supprimer(chemin: str) -> str:
    from send2trash import send2trash
    p = resoudre_chemin(chemin)
    if not p.exists():
        return f"Introuvable : {p}"
    if len(p.resolve().parts) <= 3:
        return f"Refusé : {p} est un dossier trop important pour être supprimé par Sésame."
    send2trash(str(p))
    return f"Envoyé à la corbeille : {p}"


@outil("Range un dossier en classant ses fichiers dans des sous-dossiers par type "
       "(Images, Documents, Vidéos, Archives…).",
       risque=CONFIRMER,
       chemin=("string", "Dossier à ranger, par exemple « téléchargements »"))
def ranger_dossier(chemin: str) -> str:
    p = resoudre_chemin(chemin)
    if not p.is_dir():
        return f"Dossier introuvable : {p}"
    compte: dict[str, int] = {}
    for f in p.iterdir():
        if not f.is_file():
            continue
        ext = f.suffix.lower()
        categorie = next((c for c, exts in CATEGORIES.items() if ext in exts), "Autres")
        cible = p / categorie
        cible.mkdir(exist_ok=True)
        dst = cible / f.name
        n = 1
        while dst.exists():
            dst = cible / f"{f.stem} ({n}){f.suffix}"
            n += 1
        shutil.move(str(f), str(dst))
        compte[categorie] = compte.get(categorie, 0) + 1
    if not compte:
        return "Rien à ranger."
    return "Rangé : " + ", ".join(f"{n} dans {c}" for c, n in sorted(compte.items()))
