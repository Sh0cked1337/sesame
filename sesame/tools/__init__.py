"""Registre des outils de Sésame.

Chaque outil est une fonction Python décorée avec @outil. Le registre en déduit
automatiquement le schéma JSON envoyé à l'IA. Ajouter une action = écrire une fonction.
"""
import inspect
from dataclasses import dataclass, field
from typing import Callable

# Niveaux de risque
LIBRE = "libre"            # exécuté directement
CONFIRMER = "confirmer"    # demande un oui explicite avant exécution


@dataclass
class Outil:
    nom: str
    description: str
    fonction: Callable
    risque: str
    parametres: dict = field(default_factory=dict)  # nom -> (type JSON, description)
    categorie: str = ""  # nom du module (apps, systeme, media…)
    direct: bool = False  # résultat montré tel quel, sans repasser par l'IA (réponses longues)

    def schema(self) -> dict:
        signature = inspect.signature(self.fonction)
        requis = [
            nom for nom, p in signature.parameters.items()
            if p.default is inspect.Parameter.empty
        ]
        proprietes = {}
        for nom, (type_json, desc) in self.parametres.items():
            proprietes[nom] = {"type": type_json, "description": desc}
        return {
            "type": "function",
            "function": {
                "name": self.nom,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": proprietes,
                    "required": requis,
                },
            },
        }


OUTILS: dict[str, Outil] = {}


def outil(description: str, risque: str = LIBRE, direct: bool = False, **parametres):
    """Déclare une fonction comme outil utilisable par l'IA.

    Exemple :
        @outil("Règle le volume", niveau=("integer", "Volume de 0 à 100"))
        def regler_volume(niveau: int) -> str: ...
    """
    def decorateur(fonction):
        OUTILS[fonction.__name__] = Outil(
            nom=fonction.__name__,
            description=description,
            fonction=fonction,
            risque=risque,
            parametres=parametres,
            categorie=fonction.__module__.rsplit(".", 1)[-1],
            direct=direct,
        )
        return fonction
    return decorateur


def charger_outils():
    """Importe tous les modules d'outils pour qu'ils s'enregistrent."""
    from . import apps, systeme, fichiers, media, web, productivite, messagerie, camera, ecran, edt, matin, youtube, resume_video  # noqa: F401
    return OUTILS
