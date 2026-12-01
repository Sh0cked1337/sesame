"""Emploi du temps universitaire à partir d'un lien iCal (.ics).

Presque tous les ENT (ADE, Hyperplanning, Celcat, Moodle…) proposent un lien
« Exporter / S'abonner / Synchroniser » vers un calendrier .ics. Sésame le lit
directement : pas besoin de cliquer dans le site.
"""
import datetime as dt
import json
import re
import time
import urllib.request

from . import outil
from .productivite import _dossier

JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
CACHE_SECONDES = 3600


def _fichier_config():
    return _dossier() / "edt.json"


def _lire_config() -> dict:
    try:
        return json.loads(_fichier_config().read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


@outil("Enregistre le lien iCal (.ics) de l'emploi du temps universitaire.",
       lien=("string", "Lien https://… ou webcal://… du calendrier, ou chemin d'un fichier .ics"))
def configurer_edt(lien: str) -> str:
    lien = lien.strip().replace("webcal://", "https://")
    config = _lire_config()
    config["lien"] = lien
    _fichier_config().write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")
    (_dossier() / "edt_cache.ics").unlink(missing_ok=True)
    try:
        cal = _calendrier()
    except Exception as e:
        return f"Lien enregistré, mais impossible de le lire : {e}"
    n = len(list(cal.walk("VEVENT")))
    return f"Emploi du temps enregistré ({n} cours trouvés)."


@outil("Enregistre le groupe de l'utilisateur (ex. « 3A1 ») pour masquer les cours des autres groupes "
       "dans l'emploi du temps.",
       groupe=("string", "Groupe, par exemple « 3A1 », ou vide pour tout afficher"))
def configurer_groupe(groupe: str) -> str:
    config = _lire_config()
    config["groupe"] = groupe.strip().upper()
    _fichier_config().write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")
    return f"Groupe enregistré : {config['groupe']}." if config["groupe"] else "Tous les groupes affichés."


def _autre_groupe(titre: str, groupe: str) -> bool:
    """« 3A2 » dans le titre alors qu'on est en « 3A1 » -> cours d'un autre groupe.
    Les cours de toute la promo (« 3A », sans numéro) restent affichés."""
    if not groupe:
        return False
    m = re.match(r"([A-Z0-9]*?[A-Z])(\d+)$", groupe)
    if not m:
        return False
    prefixe = m.group(1)
    groupes = re.findall(rf"\b{re.escape(prefixe)}\d+\b", titre.upper())
    return bool(groupes) and groupe not in groupes


def _calendrier():
    import icalendar
    lien = _lire_config().get("lien")
    if not lien:
        raise LookupError("aucun emploi du temps configuré")
    cache = _dossier() / "edt_cache.ics"
    if lien.startswith("http"):
        if not cache.exists() or time.time() - cache.stat().st_mtime > CACHE_SECONDES:
            requete = urllib.request.Request(lien, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(requete, timeout=20) as r:
                cache.write_bytes(r.read())
        donnees = cache.read_bytes()
    else:
        with open(lien, "rb") as f:
            donnees = f.read()
    return icalendar.Calendar.from_ical(donnees)


def _periode(jour: str) -> tuple[dt.date, dt.date, str]:
    aujourd_hui = dt.date.today()
    j = jour.lower().strip().replace("’", "'")
    if j in ("", "aujourd'hui", "aujourdhui", "ajd", "today"):
        return aujourd_hui, aujourd_hui, "aujourd'hui"
    if j == "demain":
        d = aujourd_hui + dt.timedelta(days=1)
        return d, d, "demain"
    if j in ("après-demain", "apres-demain", "apres demain"):
        d = aujourd_hui + dt.timedelta(days=2)
        return d, d, "après-demain"
    if "semaine prochaine" in j:
        debut = aujourd_hui + dt.timedelta(days=7 - aujourd_hui.weekday())
        return debut, debut + dt.timedelta(days=6), "la semaine prochaine"
    if "semaine" in j:
        debut = aujourd_hui - dt.timedelta(days=aujourd_hui.weekday())
        return debut, debut + dt.timedelta(days=6), "cette semaine"
    for i, nom in enumerate(JOURS):
        if nom in j:
            ecart = (i - aujourd_hui.weekday()) % 7
            d = aujourd_hui + dt.timedelta(days=ecart)
            return d, d, f"{nom} {d.day}/{d.month}"
    try:
        d = dt.date.fromisoformat(j)
        return d, d, f"le {d.day}/{d.month}/{d.year}"
    except ValueError:
        pass
    try:
        jj, mm = (int(x) for x in j.split("/")[:2])
        d = dt.date(aujourd_hui.year, mm, jj)
        return d, d, f"le {jj}/{mm}"
    except ValueError:
        return aujourd_hui, aujourd_hui, "aujourd'hui"


def _local(valeur):
    if isinstance(valeur, dt.datetime):
        return valeur.astimezone() if valeur.tzinfo else valeur
    return dt.datetime.combine(valeur, dt.time())


@outil(direct=True, description="Donne les cours de l'emploi du temps universitaire pour un jour ou une semaine.",
       jour=("string", "« aujourd'hui », « demain », « lundi », « cette semaine », « 2026-11-20 »…"))
def emploi_du_temps(jour: str = "aujourd'hui") -> str:
    import recurring_ical_events
    try:
        cal = _calendrier()
    except LookupError:
        return ("Je n'ai pas encore ton emploi du temps. Donne-moi le lien iCal (.ics) "
                "de ton ENT : cherche « Exporter », « S'abonner » ou « Synchroniser » sur ton planning.")
    except Exception as e:
        return f"Impossible de récupérer l'emploi du temps : {e}"

    debut, fin, libelle = _periode(jour)
    evenements = recurring_ical_events.of(cal, skip_bad_series=True).between(debut, fin + dt.timedelta(days=1))
    groupe = _lire_config().get("groupe", "")
    evenements = [e for e in evenements if not _autre_groupe(str(e.get("SUMMARY", "")), groupe)]
    cours = sorted(evenements, key=lambda e: _local(e.get("DTSTART").dt))
    if not cours:
        return f"Aucun cours {libelle}."
    lignes, jour_courant = [], None
    for e in cours:
        d1, d2 = _local(e.get("DTSTART").dt), _local(e.get("DTEND").dt if e.get("DTEND") else e.get("DTSTART").dt)
        if fin != debut and d1.date() != jour_courant:
            jour_courant = d1.date()
            lignes.append(f"\n{JOURS[d1.weekday()].capitalize()} {d1.day}/{d1.month} :")
        titre = str(e.get("SUMMARY", "Cours"))
        lieu = str(e.get("LOCATION", "")).strip()
        lignes.append(f"• {d1:%H:%M}–{d2:%H:%M} {titre}" + (f" ({lieu})" if lieu else ""))
    separateur = "" if fin != debut else "\n"
    return f"Cours {libelle} :{separateur}" + "\n".join(lignes)
