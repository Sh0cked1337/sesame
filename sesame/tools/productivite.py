"""Productivité : contacts, notes, tâches, mémoire.

Tout est stocké en local dans Documents/Sésame (fichiers lisibles et modifiables à la main).
"""
import datetime
import json
import unicodedata
from pathlib import Path

from . import CONFIRMER, outil
from ._windows import resoudre_chemin


def _dossier() -> Path:
    d = resoudre_chemin("documents") / "Sésame"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _lire(nom: str, defaut):
    f = _dossier() / nom
    if f.exists():
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return defaut


def _ecrire(nom: str, donnees):
    (_dossier() / nom).write_text(json.dumps(donnees, ensure_ascii=False, indent=2), encoding="utf-8")


def _cle(texte: str) -> str:
    texte = unicodedata.normalize("NFKD", texte.lower().strip())
    return "".join(c for c in texte if not unicodedata.combining(c))


# --- Contacts -----------------------------------------------------------

def trouver_contact(nom: str) -> dict | None:
    contacts = _lire("contacts.json", {})
    cle = _cle(nom)
    for n, infos in contacts.items():
        if _cle(n) == cle:
            return infos
    for n, infos in contacts.items():
        if cle in _cle(n) or _cle(n) in cle:
            return infos
    return None


@outil("Enregistre ou complète un contact (e-mail, téléphone, pseudos Discord/Telegram/WhatsApp).",
       nom=("string", "Nom du contact, par exemple « Léa »"),
       email=("string", "Adresse e-mail"),
       telephone=("string", "Numéro de téléphone"),
       discord=("string", "Pseudo Discord"),
       telegram=("string", "Nom ou pseudo Telegram"),
       whatsapp=("string", "Nom du contact dans WhatsApp"))
def ajouter_contact(nom: str, email: str = "", telephone: str = "", discord: str = "",
                    telegram: str = "", whatsapp: str = "") -> str:
    contacts = _lire("contacts.json", {})
    fiche = contacts.get(nom, {})
    for champ, valeur in (("email", email), ("telephone", telephone), ("discord", discord),
                          ("telegram", telegram), ("whatsapp", whatsapp)):
        if valeur:
            fiche[champ] = valeur
    contacts[nom] = fiche
    _ecrire("contacts.json", contacts)
    return f"Contact {nom} enregistré : {fiche}"


@outil("Affiche les infos d'un contact enregistré, ou la liste des contacts si aucun nom n'est donné.",
       nom=("string", "Nom du contact (facultatif)"))
def voir_contact(nom: str = "") -> str:
    if not nom:
        contacts = _lire("contacts.json", {})
        return ", ".join(contacts) if contacts else "Aucun contact enregistré."
    fiche = trouver_contact(nom)
    return f"{nom} : {fiche}" if fiche else f"Aucun contact « {nom} »."


# --- Notes --------------------------------------------------------------

@outil("Prend une note (idée, liste de courses, info à garder). Les notes sont dans Documents/Sésame/Notes.",
       texte=("string", "Contenu de la note"),
       titre=("string", "Titre court de la note (facultatif)"))
def prendre_note(texte: str, titre: str = "") -> str:
    dossier = _dossier() / "Notes"
    dossier.mkdir(exist_ok=True)
    maintenant = datetime.datetime.now()
    titre = titre or texte[:40]
    nom_fichier = "".join(c for c in titre if c.isalnum() or c in " -_").strip() or "note"
    f = dossier / f"{maintenant:%Y-%m-%d} {nom_fichier}.md"
    with f.open("a", encoding="utf-8") as fichier:
        if fichier.tell() == 0:
            fichier.write(f"# {titre}\n\n")
        fichier.write(f"{texte}\n\n")
    return f"Note enregistrée : {f.name}"


@outil(direct=True, description="Cherche dans les notes ou liste les dernières notes.",
       recherche=("string", "Mot à chercher (facultatif)"))
def lire_notes(recherche: str = "") -> str:
    dossier = _dossier() / "Notes"
    if not dossier.exists():
        return "Aucune note."
    notes = sorted(dossier.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True)
    resultats = []
    for n in notes:
        contenu = n.read_text(encoding="utf-8")
        if not recherche or _cle(recherche) in _cle(contenu):
            resultats.append(f"— {n.stem} :\n{contenu.strip()[:400]}")
        if len(resultats) >= 5:
            break
    return "\n\n".join(resultats) if resultats else f"Aucune note avec « {recherche} »."


# --- Tâches -------------------------------------------------------------

@outil("Ajoute une tâche à la liste de choses à faire.",
       tache=("string", "La tâche, par exemple « réviser le partiel de maths »"),
       echeance=("string", "Pour quand (facultatif), par exemple « vendredi » ou « 2026-11-20 »"))
def ajouter_tache(tache: str, echeance: str = "") -> str:
    taches = _lire("taches.json", [])
    taches.append({"tache": tache, "echeance": echeance, "faite": False,
                   "creee": datetime.date.today().isoformat()})
    _ecrire("taches.json", taches)
    return f"Tâche ajoutée : {tache}" + (f" (pour {echeance})" if echeance else "")


@outil(direct=True, description="Affiche la liste des tâches à faire.")
def lister_taches() -> str:
    taches = [t for t in _lire("taches.json", []) if not t["faite"]]
    if not taches:
        return "Aucune tâche en cours."
    return "\n".join(f"{i}. {t['tache']}" + (f" — pour {t['echeance']}" if t["echeance"] else "")
                     for i, t in enumerate(taches, 1))


@outil("Marque une tâche comme faite.",
       tache=("string", "Numéro de la tâche ou une partie de son texte"))
def terminer_tache(tache: str) -> str:
    taches = _lire("taches.json", [])
    en_cours = [t for t in taches if not t["faite"]]
    cible = None
    if tache.strip().isdigit() and 0 < int(tache) <= len(en_cours):
        cible = en_cours[int(tache) - 1]
    else:
        cible = next((t for t in en_cours if _cle(tache) in _cle(t["tache"])), None)
    if not cible:
        return f"Aucune tâche « {tache} »."
    cible["faite"] = True
    _ecrire("taches.json", taches)
    return f"Tâche terminée : {cible['tache']}"


# --- Mémoire ------------------------------------------------------------

@outil("Retient une info durable sur l'utilisateur ou ses préférences "
       "(ex. « mon emploi du temps est sur tel site », « ma ville est Lyon »).",
       info=("string", "L'information à retenir"))
def retenir(info: str) -> str:
    memoire = _lire("memoire.json", [])
    memoire.append(info)
    _ecrire("memoire.json", memoire)
    return f"Retenu : {info}"


@outil("Oublie une info retenue.", risque=CONFIRMER,
       info=("string", "Partie du texte de l'info à oublier"))
def oublier(info: str) -> str:
    memoire = _lire("memoire.json", [])
    restant = [m for m in memoire if _cle(info) not in _cle(m)]
    _ecrire("memoire.json", restant)
    return f"{len(memoire) - len(restant)} info(s) oubliée(s)."


def souvenirs() -> list[str]:
    """Infos retenues, injectées dans le contexte de l'IA."""
    return _lire("memoire.json", [])
