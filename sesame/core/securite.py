"""Sécurité : confirmations des actions risquées et journal de toutes les actions."""
import datetime
import json
from pathlib import Path
from typing import Callable

from tools import CONFIRMER, Outil

JOURNAL = Path(__file__).resolve().parent.parent / "logs" / "actions.log"


def journaliser(nom: str, arguments: dict, resultat: str, statut: str = "ok"):
    JOURNAL.parent.mkdir(exist_ok=True)
    ligne = {
        "date": datetime.datetime.now().isoformat(timespec="seconds"),
        "outil": nom,
        "arguments": arguments,
        "statut": statut,
        "resultat": resultat[:300],
    }
    with JOURNAL.open("a", encoding="utf-8") as f:
        f.write(json.dumps(ligne, ensure_ascii=False) + "\n")


def executer(outil: Outil, arguments: dict, demander: Callable[[str], bool], confirmations: bool = True) -> str:
    """Exécute un outil en respectant son niveau de risque."""
    risque = outil.risque(arguments) if callable(outil.risque) else outil.risque
    if confirmations and risque == CONFIRMER:
        details = ", ".join(f"{k} = {v!r}" for k, v in arguments.items())
        if not demander(f"{outil.nom}({details})"):
            journaliser(outil.nom, arguments, "refusé par l'utilisateur", "refuse")
            return "L'utilisateur a refusé cette action. Ne la refais pas."
    try:
        resultat = str(outil.fonction(**arguments))
        journaliser(outil.nom, arguments, resultat)
    except TypeError as e:
        resultat = f"Erreur d'arguments : {e}"
        journaliser(outil.nom, arguments, resultat, "erreur")
    except Exception as e:
        resultat = f"Erreur : {e}"
        journaliser(outil.nom, arguments, resultat, "erreur")
    return resultat
