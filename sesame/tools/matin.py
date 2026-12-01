"""Météo (Open-Meteo, gratuit, sans clé) et résumé du matin."""
import datetime as dt
import json
import urllib.parse
import urllib.request
from pathlib import Path

from . import outil

FICHIER_REGLAGES = Path(__file__).resolve().parent.parent / "reglages.json"

# Codes météo WMO -> texte
CODES = {
    0: "grand soleil", 1: "plutôt dégagé", 2: "partiellement nuageux", 3: "couvert",
    45: "brouillard", 48: "brouillard givrant", 51: "bruine légère", 53: "bruine", 55: "bruine forte",
    61: "pluie faible", 63: "pluie", 65: "forte pluie", 66: "pluie verglaçante", 67: "pluie verglaçante",
    71: "neige faible", 73: "neige", 75: "forte neige", 77: "grésil", 80: "averses", 81: "averses",
    82: "fortes averses", 85: "averses de neige", 86: "averses de neige", 95: "orage", 96: "orage et grêle",
    99: "orage et grêle",
}


def reglages() -> dict:
    try:
        return json.loads(FICHIER_REGLAGES.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def _json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "Sesame-assistant"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def _coordonnees(ville: str):
    q = urllib.parse.quote(ville)
    data = _json(f"https://geocoding-api.open-meteo.com/v1/search?name={q}&count=1&language=fr&format=json")
    if not data.get("results"):
        return None
    r = data["results"][0]
    return r["latitude"], r["longitude"], r["name"]


def _meteo(ville: str, demain: bool = False) -> tuple[str, dict]:
    coords = _coordonnees(ville)
    if not coords:
        return f"Ville « {ville} » introuvable.", {}
    lat, lon, nom = coords
    data = _json(
        f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
        "&current=temperature_2m,apparent_temperature,weather_code,wind_speed_10m"
        "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"
        "&hourly=precipitation_probability&forecast_days=2&timezone=auto"
    )
    c, d = data["current"], data["daily"]
    i = 1 if demain else 0
    jour_vise = d["time"][i]
    pluie = d["precipitation_probability_max"][i]
    # Heures où il risque de pleuvoir (>= 50 %)
    heures_pluie = [h[11:13] + "h" for h, p in zip(data["hourly"]["time"], data["hourly"]["precipitation_probability"])
                    if h.startswith(jour_vise) and p is not None and p >= 50 and 7 <= int(h[11:13]) <= 20]
    texte = (f"{nom} : {round(c['temperature_2m'])}°C (ressenti {round(c['apparent_temperature'])}°C), "
             f"{CODES.get(c['weather_code'], 'temps variable')}. "
             f"{'Demain' if demain else "Aujourd'hui"} {round(d['temperature_2m_min'][i])} à "
             f"{round(d['temperature_2m_max'][i])}°C, {CODES.get(d['weather_code'][i], '')}, risque de pluie {pluie} %")
    if heures_pluie:
        texte += f" (surtout vers {', '.join(heures_pluie[:3])})"
    infos = {"pluie": pluie, "min": d["temperature_2m_min"][i], "max": d["temperature_2m_max"][i]}
    return texte + ".", infos


@outil(direct=True, description="Donne la météo actuelle et du jour pour une ville.",
       ville=("string", "Ville (par défaut celle des réglages)"))
def meteo(ville: str = "") -> str:
    ville = ville or reglages().get("ville", "Paris")
    try:
        return _meteo(ville)[0]
    except Exception as e:
        return f"Météo indisponible : {e}"


def _conseils(infos: dict) -> list[str]:
    conseils = []
    if infos.get("pluie", 0) >= 50:
        conseils.append("prends un parapluie ☔")
    if infos.get("max", 20) <= 8:
        conseils.append("couvre-toi bien 🧣")
    elif infos.get("max", 0) >= 27:
        conseils.append("pense à t'hydrater 💧")
    return conseils


@outil(direct=True, description="Résumé du matin : date, météo, cours du jour et tâches en cours. "
       "À utiliser pour « bonjour », « résumé du matin », « c'est quoi ma journée ».")
def resume_du_matin() -> str:
    from .edt import emploi_du_temps
    from .productivite import lister_taches
    from .systeme import date_heure

    maintenant = dt.datetime.now()
    salut = "Bonjour" if maintenant.hour < 18 else "Bonsoir"
    parties = [f"{salut} ! {date_heure()}"]

    infos = {}
    try:
        texte, infos = _meteo(reglages().get("ville", "Paris"), demain=maintenant.hour >= 18)
        parties.append("🌤 Météo — " + texte)
    except Exception:
        parties.append("🌤 Météo indisponible (pas d'Internet ?).")

    # Le soir, on prépare plutôt demain
    jour = "demain" if maintenant.hour >= 18 else "aujourd'hui"
    cours = emploi_du_temps(jour)
    parties.append("📚 " + cours)

    taches = lister_taches()
    if not taches.startswith("Aucune"):
        parties.append("✅ À faire :\n" + taches)

    conseils = _conseils(infos)
    if conseils:
        parties.append("💡 " + ", ".join(conseils).capitalize() + ".")
    return "\n\n".join(parties)
