"""Interface graphique de Sésame (pywebview + HTML).

Alt+S : afficher / masquer la fenêtre depuis n'importe où.
Échap : masquer.
"""
import ctypes
import ctypes.wintypes as wt
import itertools
import json
import threading
import time
from pathlib import Path

import webview

from core.agent import Agent
from core.commandes_rapides import reconnaitre
from core.securite import executer
from core.voix import Voix
from tools import OUTILS

TITRE = "Sésame"
LARGEUR, HAUTEUR_COMPACTE, HAUTEUR_DISCUSSION = 780, 320, 660
INDEX = Path(__file__).resolve().parent / "index.html"

user32 = ctypes.windll.user32


class Pont:
    """Méthodes appelables depuis le JavaScript (window.pywebview.api.*)."""

    def __init__(self, config: dict):
        self._config = config
        self._fenetre: webview.Window | None = None
        self._agent = Agent(config, self._demander, self._afficher_action)
        self._confirmations: dict[int, list] = {}
        self._compteur = itertools.count(1)
        self._verrou = threading.Lock()
        self._voix = Voix(config)
        self._lire = bool(config.get("voix", {}).get("lire_reponses", False))
        self._ecoute_en_cours = False
        from tools.notifications import ECOUTEURS
        ECOUTEURS.append(self._sur_rappel)
        threading.Thread(target=self._planificateur, daemon=True).start()

    # --- résumé du matin automatique ----------------------------------
    def _planificateur(self):
        """Toutes les 30 s : lance le résumé du matin une fois par jour, à l'heure choisie
        (ou dès l'allumage du PC si l'heure est passée, avant midi)."""
        import datetime as dt
        fichier = FICHIER_REGLAGES.parent / "logs" / "dernier_resume.txt"
        time.sleep(15)  # laisse la fenêtre s'ouvrir
        while True:
            try:
                r = lire_reglages()
                maintenant = dt.datetime.now()
                h, m = (int(x) for x in str(r.get("heure_matin", "07:30")).split(":")[:2])
                deja = fichier.read_text(encoding="utf-8").strip() if fichier.exists() else ""
                if (r.get("matin_auto", True) and maintenant.hour < 12
                        and (maintenant.hour, maintenant.minute) >= (h, m)
                        and deja != maintenant.date().isoformat()):
                    fichier.parent.mkdir(exist_ok=True)
                    fichier.write_text(maintenant.date().isoformat(), encoding="utf-8")
                    self.annoncer_resume()
            except Exception:
                pass
            time.sleep(30)

    def annoncer_resume(self):
        from tools.matin import resume_du_matin
        from tools.notifications import notifier
        texte = resume_du_matin()
        meteo = next((l for l in texte.split("\n\n") if "Météo" in l), "")
        try:
            notifier("☀️ Ton résumé du matin", meteo.replace("🌤 Météo — ", "")[:200] or "Ta journée est prête.",
                     son=False)
        except Exception:
            pass
        self.afficher()
        self._js("annonce", texte)
        self._voix.dire(texte)

    def _sur_rappel(self, titre: str, message: str):
        """Un rappel sonne : il apparaît aussi dans la discussion et Sésame le dit à voix haute."""
        self._js("rappel", message)
        self._voix.dire(f"Rappel : {message}")

    # --- emploi du temps (réglages) --------------------------------------
    def edt_config(self):
        from tools.edt import _lire_config
        c = _lire_config()
        return {"lien": c.get("lien", ""), "groupe": c.get("groupe", "")}

    def edt_enregistrer(self, lien: str, groupe: str):
        from tools.edt import configurer_edt, configurer_groupe
        configurer_groupe(groupe or "")
        if not lien.strip():
            return "Ajoute le lien iCal de ton emploi du temps."
        return configurer_edt(lien)

    # --- envoi d'événements vers la page -------------------------------
    def _js(self, fonction: str, *args):
        if self._fenetre:
            arguments = ",".join(json.dumps(a, ensure_ascii=False) for a in args)
            self._fenetre.evaluate_js(f"window.sesame.{fonction}({arguments})")

    def _afficher_action(self, nom: str, arguments: dict):
        self._js("action", nom)

    def _demander(self, question: str) -> bool:
        """Bloque l'agent jusqu'au clic sur Oui / Non dans la fenêtre."""
        ident = next(self._compteur)
        evenement = threading.Event()
        self._confirmations[ident] = [evenement, False]
        self._js("confirmer", ident, question)
        evenement.wait(timeout=300)
        return self._confirmations.pop(ident, [None, False])[1]

    def _mettre_a_jour_statut(self):
        # « qwen3:4b-instruct-2507-q4_K_M » -> « qwen3 · 4b » pour la pastille
        nom, _, taille = self._config["ia"]["modele"].partition(":")
        modele = f"{nom} · {taille.split('-')[0]}" if taille else nom
        erreur = self._agent.verifier()
        if erreur:
            self._js("statut", False, "IA locale indisponible · commandes rapides seulement", modele)
        else:
            self._js("statut", True, "En ligne · 100 % local", modele)
        return erreur

    # --- appels depuis le JavaScript ----------------------------------
    def pret(self):
        threading.Thread(target=self._mettre_a_jour_statut, daemon=True).start()
        self._voix.precharger()

    # --- réglages de l'interface ---------------------------------------
    def lire_reglages(self):
        from ui.raccourcis import demarrage_auto_actif
        r = lire_reglages()
        self._lire = bool(r.get("voix", self._lire))
        return {"reglages": r, "demarrage": demarrage_auto_actif()}

    def sauver_reglages(self, reglages: dict):
        FICHIER_REGLAGES.write_text(json.dumps(reglages, ensure_ascii=False, indent=2), encoding="utf-8")

    def opacite(self, pourcent: int):
        _appliquer_opacite(int(pourcent) / 100)

    def premier_plan(self, actif: bool):
        self._fenetre.on_top = bool(actif)

    def demarrage_auto(self, actif: bool) -> bool:
        from ui.raccourcis import demarrage_auto_actif, regler_demarrage_auto
        regler_demarrage_auto(bool(actif))
        return demarrage_auto_actif()

    def choisir_image(self):
        """Ouvre l'explorateur pour choisir une image de fond, la copie dans ui/fonds."""
        import shutil
        choix = self._fenetre.create_file_dialog(
            webview.FileDialog.OPEN,
            file_types=("Images (*.jpg;*.jpeg;*.png;*.webp;*.gif;*.bmp)",),
        )
        if not choix:
            return None
        source = Path(choix[0])
        dossier = INDEX.parent / "fonds"
        dossier.mkdir(exist_ok=True)
        for ancien in dossier.iterdir():
            ancien.unlink(missing_ok=True)
        cible = dossier / f"fond_{int(time.time())}{source.suffix.lower()}"
        shutil.copy2(source, cible)
        return f"fonds/{cible.name}"

    def ecouter(self):
        if self._ecoute_en_cours:
            return
        self._ecoute_en_cours = True
        threading.Thread(target=self._dicter, daemon=True).start()

    def arreter_ecoute(self):
        self._voix.arreter_ecoute()

    def lire_reponses(self, actif: bool):
        self._lire = bool(actif)

    def _dicter(self):
        try:
            self._js("micro", "ecoute")
            dernier = [0.0]

            def niveau(n):
                if time.time() - dernier[0] > 0.08:  # pas plus de ~12 mises à jour/s
                    dernier[0] = time.time()
                    self._js("niveau", round(n, 2))

            audio = self._voix.enregistrer(niveau)
            self._js("micro", "transcrit")
            texte = self._voix.transcrire(audio)
            self._js("micro", "")
            if texte:
                self._js("dicte", texte)
        except Exception as e:
            self._js("micro", "")
            self._js("reponse", f"Micro indisponible : {e}")
        finally:
            self._ecoute_en_cours = False

    def envoyer(self, texte: str):
        threading.Thread(target=self._traiter, args=(texte,), daemon=True).start()

    def confirmer(self, ident: int, valeur: bool):
        if ident in self._confirmations:
            self._confirmations[ident][1] = bool(valeur)
            self._confirmations[ident][0].set()

    def oublier(self):
        self._agent.reinitialiser()

    def masquer(self):
        self._fenetre.hide()

    def reduire(self):
        self._fenetre.minimize()

    def agrandir(self, discussion: bool):
        self._fenetre.resize(LARGEUR, HAUTEUR_DISCUSSION if discussion else HAUTEUR_COMPACTE)

    # --- traitement d'une demande -------------------------------------
    def _traiter(self, texte: str):
        with self._verrou:
            try:
                rapide = reconnaitre(texte)
                if rapide:
                    nom, arguments = rapide
                    self._afficher_action(nom, arguments)
                    reponse = executer(OUTILS[nom], arguments, self._demander,
                                       self._config["securite"]["confirmations"])
                elif self._mettre_a_jour_statut():
                    reponse = ("Je ne peux pas réfléchir sans l'IA locale (Ollama). "
                               "Les commandes simples marchent : « volume 50 », « joue … », « ouvre chrome ».")
                else:
                    reponse = self._agent.repondre(texte)
            except Exception as e:
                reponse = f"Oups, une erreur : {e}"
            self._js("reponse", reponse)
            if self._lire:
                self._voix.dire(reponse)

    # --- fenêtre ------------------------------------------------------
    def basculer(self):
        hwnd = user32.FindWindowW(None, TITRE)
        if hwnd and user32.IsWindowVisible(hwnd) and not user32.IsIconic(hwnd) \
                and user32.GetForegroundWindow() == hwnd:
            self._fenetre.hide()
        else:
            self.afficher()

    def afficher(self):
        self._fenetre.show()
        _premier_plan(user32.FindWindowW(None, TITRE))
        self._js("focus")


def _premier_plan(hwnd):
    if hwnd:
        user32.ShowWindow(hwnd, 9)  # SW_RESTORE (aussi si réduite)
        user32.SetForegroundWindow(hwnd)


def _habiller_fenetre(opacite: float):
    """Coins arrondis Windows 11, icône Sésame et légère transparence."""
    hwnd = user32.FindWindowW(None, TITRE)
    if not hwnd:
        return
    preference = ctypes.c_int(2)  # DWMWCP_ROUND
    ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(preference), ctypes.sizeof(preference))

    from ui.icone import creer_icone
    for taille, type_icone in ((16, 0), (32, 1)):  # ICON_SMALL, ICON_BIG
        hicon = user32.LoadImageW(None, str(creer_icone()), 1, taille, taille, 0x10)  # LR_LOADFROMFILE
        if hicon:
            user32.SendMessageW(hwnd, 0x80, type_icone, hicon)  # WM_SETICON

    _appliquer_opacite(opacite)


def _appliquer_opacite(opacite: float):
    """Transparence de toute la fenêtre (1.0 = opaque). Modifiable en direct."""
    hwnd = user32.FindWindowW(None, TITRE)
    if not hwnd:
        return
    GWL_EXSTYLE, WS_EX_LAYERED, LWA_ALPHA = -20, 0x80000, 0x2
    style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_LAYERED)
    user32.SetLayeredWindowAttributes(hwnd, 0, int(max(0.3, min(1.0, opacite)) * 255), LWA_ALPHA)


FICHIER_REGLAGES = Path(__file__).resolve().parent.parent / "reglages.json"


def lire_reglages() -> dict:
    try:
        return json.loads(FICHIER_REGLAGES.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def _icone_notification(pont: Pont):
    """Icône dans la zone de notification : afficher, démarrage auto, quitter."""
    import pystray
    from PIL import Image

    from ui.icone import creer_icone
    from ui.raccourcis import demarrage_auto_actif, regler_demarrage_auto

    def quitter(icone, _):
        icone.stop()
        pont._fenetre.destroy()

    menu = pystray.Menu(
        pystray.MenuItem("Afficher Sésame (Alt+S)", lambda i, _: pont.afficher(), default=True),
        pystray.MenuItem("Lancer au démarrage de Windows",
                         lambda i, el: regler_demarrage_auto(not demarrage_auto_actif()),
                         checked=lambda el: demarrage_auto_actif()),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Quitter Sésame", quitter),
    )
    icone = pystray.Icon("sesame", Image.open(creer_icone()), "Sésame — Alt+S", menu)
    icone.run_detached()
    return icone


def _deja_lance() -> bool:
    """Une seule instance : si Sésame tourne déjà, on affiche sa fenêtre."""
    ctypes.windll.kernel32.CreateMutexW(None, False, "Sesame_Assistant_Instance")
    if ctypes.windll.kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        hwnd = user32.FindWindowW(None, TITRE)
        if hwnd:
            user32.ShowWindow(hwnd, 5)  # SW_SHOW (si masquée)
            _premier_plan(hwnd)
        return True
    return False


def _raccourci_global(pont: Pont):
    """Alt+S : afficher / masquer (boucle de messages Windows dans son propre thread)."""
    MOD_ALT, MOD_NOREPEAT, WM_HOTKEY = 0x0001, 0x4000, 0x0312
    if not user32.RegisterHotKey(None, 1, MOD_ALT | MOD_NOREPEAT, ord("S")):
        print("Raccourci Alt+S déjà utilisé par une autre application.")
    # Alt+D : ouvre Sésame et écoute directement (comme « Dis Siri »)
    if not user32.RegisterHotKey(None, 2, MOD_ALT | MOD_NOREPEAT, ord("D")):
        print("Raccourci Alt+D déjà utilisé par une autre application.")
    message = wt.MSG()
    while user32.GetMessageW(ctypes.byref(message), None, 0, 0) != 0:
        if message.message == WM_HOTKEY:
            try:
                if message.wParam == 2:
                    pont.afficher()
                    pont.ecouter()
                else:
                    pont.basculer()
            except Exception:
                pass


def lancer(config: dict):
    if _deja_lance():
        return
    # Identité propre dans la barre des tâches (sinon Windows affiche l'icône de Python)
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Sesame.Assistant")
    pont = Pont(config)
    reglages = lire_reglages()
    opacite = reglages.get("opacite", float(config.get("interface", {}).get("opacite", 1.0)) * 100) / 100
    au_dessus = bool(reglages.get("dessus", True))
    largeur_ecran = user32.GetSystemMetrics(0)
    fenetre = webview.create_window(
        TITRE, url=str(INDEX), js_api=pont,
        width=LARGEUR, height=HAUTEUR_COMPACTE,
        x=(largeur_ecran - LARGEUR) // 2, y=140,
        frameless=True, easy_drag=False, on_top=au_dessus, resizable=False,
        background_color="#08071a",
    )
    pont._fenetre = fenetre
    fenetre.events.shown += lambda: _habiller_fenetre(opacite)
    threading.Thread(target=_raccourci_global, args=(pont,), daemon=True).start()
    icone = _icone_notification(pont)
    webview.start()
    icone.stop()
