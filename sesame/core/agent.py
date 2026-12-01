"""Boucle d'agent : message -> IA locale -> outils -> IA -> réponse."""
import re
import unicodedata
from typing import Callable

import ollama

from core.aiguillage import PAR_DEFAUT, categories_pour
from core.securite import executer
from tools import OUTILS
from tools.systeme import date_heure

PROMPT_SYSTEME = """Tu es Sésame, un assistant vocal et textuel qui contrôle un PC Windows.
Tu parles français, tu tutoies l'utilisateur et tu réponds en une ou deux phrases courtes.

Règles :
- Quand l'utilisateur demande une action, appelle directement l'outil adapté, sans demander la permission.
  Le programme demande lui-même confirmation pour les actions risquées.
- « Lance / joue / mets » suivi d'un titre ou d'un artiste = spotify_jouer.
  Musique « au hasard », « aléatoire », « mes likes », « ma playlist X » = spotify_bibliotheque.
  « Lance / ouvre » suivi d'un nom d'application = ouvrir_application.
- Rappel ou minuteur (« rappelle-moi dans 30 s de… ») = minuteur (30 s = 0.5 minute).
- Cours, emploi du temps, « j'ai quoi demain » = emploi_du_temps.
- « Dernière vidéo de X » = youtube_derniere_video. Regarder une vidéo précise = youtube_jouer
  (pas recherche_web, qui ouvre seulement une page de résultats).
- « Ouvre X et demande-lui / écris-lui … » (Claude, ChatGPT, Bloc-notes…) = ecrire_dans_appli,
  avec le texte reformulé comme si l'utilisateur l'écrivait (« demande-lui si ça va » -> « Ça va ? »).
- Discord : aller sur un serveur, un salon ou rejoindre un vocal = discord_aller.
- Lien YouTube à résumer = resumer_video.
- Pour agir dans une appli sans outil dédié : lire_fenetre, puis cliquer_element / ecrire_texte /
  appuyer_touches, en plusieurs étapes si besoin.
- Rapporte fidèlement ce que l'outil a renvoyé (titre exact, erreur…), sans broder.
- Pour les dossiers, tu peux écrire « téléchargements », « bureau », « documents », « images »… au lieu du chemin complet.
- N'invente jamais un résultat : appuie-toi uniquement sur ce que les outils renvoient.
- Message à quelqu'un sur Discord / Telegram / WhatsApp / Signal = envoyer_message.
  E-mail ou Gmail = preparer_email. Rédige le message à la première personne, comme si
  l'utilisateur l'écrivait, en français correct, sans crochets ni texte à compléter.
  Si l'appli ou le destinataire manque, demande-le avant d'agir.
- « Note que… » = prendre_note. « Je dois… », « ajoute à ma liste… », « pense à… » = ajouter_tache.
  « Retiens que… » (info sur l'utilisateur lui-même) = retenir.
- Ne dis JAMAIS qu'une action est faite si tu n'as pas appelé l'outil correspondant.
- N'utilise executer_powershell que si aucun autre outil ne convient.
- Si une demande est impossible avec tes outils, dis-le simplement.

Contexte : {date}{souvenirs}"""

_TYPES = {"integer": int, "number": float, "string": str}
_REFUS = re.compile(r"je ne (peux|suis pas en mesure|sais pas)|impossible|pas (la possibilit|capable)|"
                    r"je n'ai pas (acc[eè]s|la capacit|d'outil)", re.I)


def _convertir_arguments(outil, arguments: dict) -> dict:
    """Les petits modèles envoient parfois « 50 » au lieu de 50 : on corrige."""
    propres = {}
    for nom, valeur in (arguments or {}).items():
        if nom not in outil.parametres:
            continue  # argument inventé par le modèle
        type_json = outil.parametres[nom][0]
        try:
            if type_json == "boolean" and isinstance(valeur, str):
                valeur = valeur.strip().lower() in ("true", "vrai", "oui", "1", "yes")
            elif type_json in _TYPES and not isinstance(valeur, _TYPES[type_json]):
                valeur = _TYPES[type_json](float(valeur) if type_json == "integer" else valeur)
        except (TypeError, ValueError):
            pass
        if nom == "message" and isinstance(valeur, str):
            valeur = _elision(valeur)
        propres[nom] = valeur
    return propres


def _appel_en_texte(contenu: str):
    """Les petits modèles écrivent parfois l'appel en texte : « préparer_email{...} ».
    On le reconnaît pour l'exécuter quand même."""
    import json
    m = re.search(r"([\wÀ-ÿ]+)\s*(\{.*\})", contenu or "", flags=re.S)
    if not m:
        return None
    nom = unicodedata.normalize("NFKD", m.group(1)).encode("ascii", "ignore").decode()
    if nom not in OUTILS:
        return None
    try:
        return nom, json.loads(m.group(2))
    except json.JSONDecodeError:
        return None


def _elision(texte: str) -> str:
    """« Je arrive » -> « J'arrive » (erreur fréquente des petits modèles)."""
    return re.sub(r"\b([JjMmTtSs])e ([aeiouyéèêàâîôûhAEIOUYÉÈÊÀÂ])", r"\1'\2", texte)


def _nettoyer(texte: str) -> str:
    return re.sub(r"<think>.*?</think>", "", texte or "", flags=re.S).strip()


class Agent:
    def __init__(self, config: dict, demander: Callable[[str], bool],
                 afficher_action: Callable[[str, dict], None] = lambda n, a: None):
        ia = config["ia"]
        self.client = ollama.Client(host=ia["hote"])
        self.modele = ia["modele"]
        self.options = {"temperature": ia["temperature"], "num_ctx": ia["contexte"]}
        self.historique_max = ia["historique_max"]
        self.etapes_max = ia["etapes_max"]
        self.confirmations = config["securite"]["confirmations"]
        self.demander = demander
        self.afficher_action = afficher_action
        self.historique: list = []
        self._categories: set[str] = set()
        self.schemas: list = []

    def verifier(self) -> str | None:
        """Renvoie un message d'erreur si Ollama ou le modèle ne sont pas prêts."""
        try:
            modeles = [m.model for m in self.client.list().models]
        except Exception:
            return ("Ollama ne répond pas. Installe-le (winget install Ollama.Ollama) "
                    "puis relance Sésame.")
        if not any(m == self.modele or m.split(":")[0] == self.modele for m in modeles):
            return f"Le modèle {self.modele} n'est pas téléchargé. Lance : ollama pull {self.modele}"
        return None

    def reinitialiser(self):
        self.historique.clear()
        self._categories = set()

    def _appeler_ia(self, messages):
        options = dict(self.options)
        for _ in range(3):
            try:
                return self.client.chat(model=self.modele, messages=messages, tools=self.schemas,
                                        options=options, think=False)
            except ollama.ResponseError as e:
                # Demande trop longue pour le contexte : on agrandit le contexte
                # (un peu plus lent) puis, en dernier recours, on oublie le début de la conversation.
                if "context" not in str(e).lower():
                    raise
                if options["num_ctx"] < 8192:
                    options["num_ctx"] = 8192
                elif len(messages) > 2:
                    messages = [messages[0]] + messages[-2:]
                else:
                    raise
        raise RuntimeError("Demande trop longue pour l'IA locale.")

    def _choisir_outils(self, texte: str):
        """N'envoie que les outils utiles (prompt plus court = IA plus rapide et plus juste)."""
        trouvees = categories_pour(texte)
        if not trouvees:
            # Réponse courte (« oui », « à Léa aussi ») : on garde le contexte précédent
            trouvees = self._categories or set(PAR_DEFAUT)
        self._categories = trouvees
        self.schemas = [o.schema() for o in OUTILS.values() if o.categorie in trouvees]

    def repondre(self, texte: str) -> str:
        self._choisir_outils(texte)
        self.historique.append({"role": "user", "content": texte})
        from tools.productivite import souvenirs
        infos = souvenirs()
        bloc = ("\nCe que tu sais sur l'utilisateur :\n- " + "\n- ".join(infos)) if infos else ""
        systeme = {"role": "system", "content": PROMPT_SYSTEME.format(date=date_heure(), souvenirs=bloc)}

        deja_elargi = False
        for _ in range(self.etapes_max):
            reponse = self._appeler_ia([systeme] + self.historique)
            message = reponse.message
            self.historique.append(message)

            appels = [(a.function.name, a.function.arguments) for a in (message.tool_calls or [])]
            if not appels:
                en_texte = _appel_en_texte(message.content)
                # « Je ne peux pas » alors qu'on n'a envoyé qu'une partie des outils :
                # on réessaie une fois avec TOUS les outils.
                if (not en_texte and not deja_elargi and _REFUS.search(message.content or "")
                        and len(self.schemas) < len(OUTILS)):
                    deja_elargi = True
                    self.historique.pop()
                    # Élargit aux catégories « polyvalentes » (pas tout : le contexte déborderait)
                    elargies = self._categories | PAR_DEFAUT | {"ecran", "messagerie", "youtube"}
                    self.schemas = [o.schema() for o in OUTILS.values() if o.categorie in elargies]
                    continue
                if not en_texte:
                    self._tronquer()
                    return _nettoyer(message.content) or "C'est fait."
                appels = [en_texte]
                self.historique[-1] = {"role": "assistant", "content": "",
                                       "tool_calls": [{"function": {"name": en_texte[0], "arguments": en_texte[1]}}]}

            directs = []
            for nom, args in appels:
                outil = OUTILS.get(nom)
                if outil is None:
                    resultat = f"Outil inconnu : {nom}."
                else:
                    arguments = _convertir_arguments(outil, args)
                    self.afficher_action(nom, arguments)
                    resultat = executer(outil, arguments, self.demander, self.confirmations)
                    if outil.direct:
                        directs.append(resultat)
                self.historique.append({"role": "tool", "content": resultat, "tool_name": nom})

            # Réponses longues (résumé, emploi du temps…) : montrées telles quelles,
            # un petit modèle les abrégerait ou les déformerait.
            if directs and len(directs) == len(appels):
                reponse = "\n\n".join(directs)
                self.historique.append({"role": "assistant", "content": reponse[:1500]})
                self._tronquer()
                return reponse

        self._tronquer()
        return "J'ai fait trop d'étapes sans finir, je m'arrête là."

    def _tronquer(self):
        """Garde les derniers messages, en commençant par un message utilisateur."""
        if len(self.historique) <= self.historique_max:
            return
        coupe = self.historique[-self.historique_max:]
        while coupe and not (isinstance(coupe[0], dict) and coupe[0].get("role") == "user"):
            coupe.pop(0)
        self.historique = coupe
