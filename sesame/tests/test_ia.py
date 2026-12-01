"""Teste le choix d'outils de l'IA locale, SANS exécuter de vraies actions.

Les outils sont remplacés par des faux qui notent l'appel.
Lancement : python tests/test_ia.py
"""
import sys
import time
import tomllib
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
sys.stdout.reconfigure(encoding="utf-8")

from core.agent import Agent  # noqa: E402
from tools import OUTILS, charger_outils  # noqa: E402

CAS = [
    ("lance Last Friday Night", "spotify_jouer"),
    ("mets moi du Taylor Swift", "spotify_jouer"),
    ("ouvre discord", "ouvrir_application"),
    ("j'ai combien de batterie ?", "infos_systeme"),
    ("range mes téléchargements", "ranger_dossier"),
    ("mets le son à 30", "regler_volume"),
    ("baisse un peu le son", "changer_volume"),
    ("trouve mes fichiers pdf dans documents", "chercher_fichier"),
    ("rappelle-moi dans 10 minutes de sortir le linge", "minuteur"),
    ("passe en mode sombre", "mode_sombre"),
    ("quelle heure est-il ?", "date_heure"),
    ("cherche des recettes de crêpes sur youtube", "recherche_web"),
    ("musique suivante", "controle_media"),
    ("c'est quoi qui joue là ?", "musique_en_cours"),
    ("salut, tu sers à quoi ?", None),
    ("envoie un message à Léa sur Discord pour lui dire que j'arrive dans 10 min", "envoyer_message"),
    ("écris un mail à paul@exemple.fr pour lui demander les notes du cours", "preparer_email"),
    ("note que le partiel de maths est lundi", "prendre_note"),
    ("je dois rendre le dossier de stage vendredi", "ajouter_tache"),
    ("prends moi en photo dans 5 secondes", "prendre_photo"),
    ("lance une musique aléatoire sur Spotify", "spotify_bibliotheque"),
    ("j'ai quoi comme cours demain ?", "emploi_du_temps"),
    ("voici le lien de mon emploi du temps https://edt.univ.fr/ade/export.ics", "configurer_edt"),
    ("rapelle moi dans 30s que je dois aller dehors", "minuteur"),
    ("tu peux me montrer le dernier truc qu'a sorti Asterion sur youtube", "youtube_derniere_video"),
    ("je veux voir la bande annonce de GTA 6", "youtube_jouer"),
]

FAUX_RESULTATS = {
    "infos_systeme": "Batterie : 76 % (sur batterie)\nProcesseur : 12 % utilisé",
    "date_heure": "Nous sommes le jeudi 12 novembre 2026, il est 22:00.",
    "musique_en_cours": "En cours : Katy Perry - Last Friday Night (T.G.I.F.)",
    "chercher_fichier": r"C:\Users\x\Documents\cours.pdf",
}


def main():
    config = tomllib.loads((RACINE / "config.toml").read_text(encoding="utf-8"))
    charger_outils()
    appels = []
    for nom, outil in OUTILS.items():
        def faux(_nom=nom, **arguments):
            appels.append((_nom, arguments))
            return FAUX_RESULTATS.get(_nom, "Fait.")
        outil.fonction = faux

    agent = Agent(config, demander=lambda q: True)
    erreur = agent.verifier()
    if erreur:
        print(erreur)
        return

    # Préchauffage (chargement du modèle en mémoire vidéo)
    t = time.time()
    agent.repondre("bonjour")
    print(f"Chargement du modèle : {time.time() - t:.1f} s\n")

    reussis = 0
    cas = [c for c in CAS if c[0].startswith(("je dois","envoie","écris"))] if "--rates" in sys.argv else CAS[-2:] if "--nouveaux" in sys.argv else CAS
    for texte, attendu in cas:
        agent.reinitialiser()
        appels.clear()
        t = time.time()
        reponse = agent.repondre(texte)
        duree = time.time() - t
        noms = [a[0] for a in appels]
        ok = (attendu in noms) if attendu else not noms
        reussis += ok
        print(f"{'OK ' if ok else 'RATÉ'} {duree:4.1f}s  « {texte} »")
        print(f"       outils : {appels or 'aucun'}")
        print(f"       réponse : {reponse[:150]}")
    print(f"\n{reussis}/{len(CAS)} réussis")


if __name__ == "__main__":
    main()
