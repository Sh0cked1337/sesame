"""Commandes rapides : phrases simples traitées sans IA (instantané).

Chaque règle = (motif regex, fonction qui renvoie (nom_outil, arguments)).
Si rien ne correspond, la demande part à l'IA.
"""
import re

from tools.apps import trouver_appli

_NOMBRE = r"(\d{1,3})\s*%?"


def _ouvrir(m):
    nom = m.group("nom").strip(" .!?")
    trouve = trouver_appli(nom)
    # Uniquement si on est sûr que c'est une appli, sinon l'IA décide
    # (« lance Last Friday Night » = musique, pas une appli)
    if trouve and trouve[2] >= 0.9:
        return "ouvrir_application", {"nom": nom}
    return None


def _rappel(m):
    valeur = float(m.group(1).replace(",", "."))
    unite = m.group(2)[0]
    minutes = valeur / 60 if unite == "s" else valeur * 60 if unite == "h" else valeur
    message = m.group("msg").strip() or "C'est l'heure !"
    return "minuteur", {"minutes": round(minutes, 3), "message": message[0].upper() + message[1:]}



REGLES = [
    (r"^(?:regarde|mets|met|lance|ouvre|montre)(?:-moi| moi)? (?:la )?derni[eè]re vid[ée]o (?:youtube )?"
     r"(?:de |d'|du )(?P<c>.+?)(?: sur youtube)?$",
     lambda m: ("youtube_derniere_video", {"chaine": m.group("c")})),
    (r"^(?:(?:mon |le )?r[ée]sum[ée](?: du (?:matin|jour))?|brief|briefing|ma journ[ée]e|"
     r"c'est quoi ma journ[ée]e|bonjour s[ée]same|salut s[ée]same|bonjour)$",
     lambda m: ("resume_du_matin", {})),
    (r"^(?:m[ée]t[ée]o|quel temps(?: fait-il| il fait)?(?: aujourd'hui)?)$",
     lambda m: ("meteo", {})),
    (rf"^(?:mets |règle |regle )?(?:le )?(?:volume|son)(?: à| a)? {_NOMBRE}$",
     lambda m: ("regler_volume", {"niveau": int(m.group(1))})),
    (r"^(?:monte|augmente)(?: le)? (?:son|volume)$",
     lambda m: ("changer_volume", {"delta": 10})),
    (r"^(?:baisse|diminue)(?: le)? (?:son|volume)$",
     lambda m: ("changer_volume", {"delta": -10})),
    (r"^(?:coupe(?: le son)?|mute|silence)$",
     lambda m: ("couper_son", {"muet": True})),
    (r"^(?:remets?|réactive|reactive) le son$",
     lambda m: ("couper_son", {"muet": False})),
    (rf"^(?:mets |règle |regle )?(?:la )?luminosit[ée](?: à| a)? {_NOMBRE}$",
     lambda m: ("regler_luminosite", {"niveau": int(m.group(1))})),
    (r"^(?:pause|play|reprends|reprendre|lecture)$",
     lambda m: ("controle_media", {"action": "lecture_pause"})),
    (r"^(?:suivant|musique suivante|chanson suivante|next)$",
     lambda m: ("controle_media", {"action": "suivant"})),
    (r"^(?:précédent|precedent|musique précédente|chanson précédente)$",
     lambda m: ("controle_media", {"action": "precedent"})),
    # « mets le mode sombre », « mets un minuteur »… ne sont pas de la musique
    (r"^(?:joue|mets|met) (?!.*\b(?:mode|volume|son|luminosit|minuteur|rappel|alarme|veille|pause|fond d'écran)\b)(?P<q>.+)$",
     lambda m: ("spotify_jouer", {"recherche": m.group("q")})),
    (r"^(?:ouvre|lance|démarre|demarre) (?P<nom>.+)$", _ouvrir),
    (r"^(?:quelle heure|il est quelle heure|quel jour|on est quel jour).*$",
     lambda m: ("date_heure", {})),
    (r"^verrouille(?: le pc| l'ordi| l'ordinateur)?$",
     lambda m: ("verrouiller_pc", {})),
    (r"^(?:prends?(?:-moi| moi)? (?:une |en )?photo|selfie|photo)(?: dans (\d+) ?(?:s|sec|secondes?))?$",
     lambda m: ("prendre_photo", {"secondes": int(m.group(1) or 3)})),
    (r"^(?:note|notes?-moi|prends note) (?:que |qu')?(?P<t>.+)$",
     lambda m: ("prendre_note", {"texte": m.group("t")})),
    # « rappelle-moi dans 30s de… », « rapelle moi dans 2 min que… », « minuteur 10 min »
    (r"^(?:ra+p+el+e?s?[- ]?moi|fais.moi penser|minuteur|timer|alarme)(?: de)? dans (\d+(?:[.,]\d+)?) ?"
     r"(s|sec|secondes?|m|min|minutes?|h|heures?)\b[ ,]*(?:de |que |qu'|d'|pour )?(?P<msg>.*)$", _rappel),
    (r"^(?:minuteur|timer|alarme) (?:de )?(\d+(?:[.,]\d+)?) ?(s|sec|secondes?|m|min|minutes?|h|heures?)\b(?P<msg>)$",
     _rappel),
    (r"^(?:je dois|il faut que je|ajoute à ma liste|ajoute a ma liste|ajoute aux tâches|pense à|pense a) (?P<t>.+)$",
     lambda m: ("ajouter_tache", {"tache": m.group("t")})),
    (r"^(?:capture d'écran|capture d'ecran|screenshot|capture)$",
     lambda m: ("capture_ecran", {})),
    (r"^(?:c'est quoi cette musique|quelle musique|qu'est-ce qui joue).*$",
     lambda m: ("musique_en_cours", {})),
]

_COMPILEES = [(re.compile(motif, re.I), action) for motif, action in REGLES]


def reconnaitre(texte: str) -> tuple[str, dict] | None:
    # Le lien garde ses majuscules (les jetons des liens ADE y sont sensibles)
    lien = re.search(r"(?:https?|webcal)://\S+", texte)
    if lien and re.search(r"\.ics|ical|calendar|planning|edt|ade|emploi du temps|hyperplanning|celcat",
                          texte, re.I):
        return "configurer_edt", {"lien": lien.group(0).rstrip(".,)")}
    # Lien YouTube : seul ou avec « résume » = résumé ; avec « lance / regarde » = ouvrir
    yt = re.search(r"https?://(?:www\.|m\.)?(?:youtube\.com/(?:watch\?\S*v=|shorts/|live/)|youtu\.be/)[\w-]{11}\S*",
                   texte)
    if yt:
        reste = texte.replace(yt.group(0), "").strip().lower()
        if re.search(r"lance|regarde|ouvre|mets|joue", reste) and not re.search(r"r[ée]sum", reste):
            return "ouvrir_url", {"url": yt.group(0)}
        return "resumer_video", {"lien": yt.group(0)}
    texte = texte.replace("﻿", "").strip().rstrip(" .!?").lower()
    texte = re.sub(r"^(?:sésame|sesame)[ ,]+", "", texte)
    texte = re.sub(r"^(?:s'il te plaît|stp|svp)[ ,]+|[ ,]+(?:s'il te plaît|stp|svp)$", "", texte)
    for motif, action in _COMPILEES:
        m = motif.match(texte)
        if m:
            resultat = action(m)
            if resultat:
                return resultat
    return None
