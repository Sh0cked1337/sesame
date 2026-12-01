"""Sésame — assistant IA local pour Windows.

Lancement :  python main.py            (interface graphique, Alt+S)
             python main.py --terminal (mode console)
"""
import os
import sys
import tomllib
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent
sys.path.insert(0, str(DOSSIER))
if sys.stdout:  # absent avec pythonw
    sys.stdout.reconfigure(encoding="utf-8")
os.system("")  # active les couleurs ANSI dans la console Windows

from core.agent import Agent  # noqa: E402
from core.commandes_rapides import reconnaitre  # noqa: E402
from core.securite import executer  # noqa: E402
from tools import OUTILS, charger_outils  # noqa: E402

GRIS, VERT, JAUNE, CYAN, RESET = "\033[90m", "\033[92m", "\033[93m", "\033[96m", "\033[0m"


def demander(question: str) -> bool:
    reponse = input(f"{JAUNE}⚠ Confirmer : {question} ? (o/n) {RESET}").strip().lower()
    return reponse in ("o", "oui", "y", "yes")


def afficher_action(nom: str, arguments: dict):
    details = ", ".join(f"{k}={v!r}" for k, v in arguments.items())
    print(f"{GRIS}  → {nom}({details}){RESET}")


def main():
    config = tomllib.loads((DOSSIER / "config.toml").read_text(encoding="utf-8"))
    charger_outils()
    if "--terminal" not in sys.argv:
        from ui.app import lancer
        lancer(config)
        return
    agent = Agent(config, demander, afficher_action)

    print(f"{CYAN}Sésame{RESET} — assistant local ({config['ia']['modele']}). "
          f"Tape /aide pour l'aide, /quitter pour sortir.")
    erreur = agent.verifier()
    if erreur:
        print(f"{JAUNE}{erreur}{RESET}")
        print(f"{GRIS}Les commandes rapides (volume, ouvre chrome, joue …) marchent quand même.{RESET}")

    while True:
        try:
            texte = input(f"\n{VERT}toi >{RESET} ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not texte:
            continue
        if texte in ("/quitter", "/q", "quitter", "exit"):
            break
        if texte == "/oublie":
            agent.reinitialiser()
            print("Conversation oubliée.")
            continue
        if texte == "/outils":
            for o in OUTILS.values():
                print(f"  {o.nom:22} {GRIS}{o.description}{RESET}")
            continue
        if texte == "/aide":
            print("Parle normalement : « monte le son », « joue Last Friday Night », "
                  "« range mes téléchargements », « c'est quoi l'état de ma batterie ? »\n"
                  "/outils  liste des actions   /oublie  efface la conversation   /quitter  sortir")
            continue

        # 1. Commandes rapides, sans IA
        rapide = reconnaitre(texte)
        if rapide:
            nom, arguments = rapide
            afficher_action(nom, arguments)
            print(f"{CYAN}sésame >{RESET} {executer(OUTILS[nom], arguments, demander)}")
            continue

        # 2. IA locale
        if erreur and (erreur := agent.verifier()):
            print(f"{JAUNE}{erreur}{RESET}")
            continue
        try:
            print(f"{CYAN}sésame >{RESET} {agent.repondre(texte)}")
        except Exception as e:
            print(f"{JAUNE}Erreur de l'IA : {e}{RESET}")

    print("À plus !")


if __name__ == "__main__":
    main()
