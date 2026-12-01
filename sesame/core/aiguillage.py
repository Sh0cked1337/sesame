"""Aiguillage : n'envoie à l'IA que les outils utiles pour la demande.

Un petit modèle local choisit mieux (et beaucoup plus vite) parmi 10 outils que parmi 45,
et le prompt plus court tient dans les 4 Go de la carte graphique.
"""
import re
import unicodedata

MOTS_CLES = {
    "media": r"musique|joue|jouer|chanson|son\b|titre|spotify|pause|suivant|precedent|playlist|album|"
             r"artiste|ecoute|mets? (du|de la|moi)|qui joue|lance|hasard|aleatoire|au pif|random|like",
    "systeme": r"volume|\bson\b|luminosite|batterie|heure|date|quel jour|eteins|eteindre|redemarr|veille|"
               r"verrouill|capture|presse.papier|copie|sombre|clair|minuteur|timer|ra+p+el|alarme|reveil|"
               r"powershell|commande|processeur|cpu|memoire vive|ram|disque|etat du pc|ordi|"
               r"dans \d+ ?(s\b|sec|min|h\b|heure)",
    "ecran": r"clique|cliquer|bouton|appuie|appuyer|onglet|menu|ecran|tape |taper|selectionne|coche|"
             r"demande.(lui|a)|ecris dans|ecrire dans|claude|chatgpt|bloc.notes|"
             r"dans (l'appli|la fenetre|chrome|discord|word|excel)|raccourci clavier",
    "edt": r"\bcours\b|emploi du temps|\bedt\b|planning|agenda|partiel|amphi|\btd\b|\btp\b|calendrier|"
           r"j'ai quoi|qu'est.ce que j'ai|programme de",
    "fichiers": r"fichier|dossier|telechargement|bureau|document|range|ranger|trouve|supprime|cherche|"
                r"retrouve|ou est|ou j'ai mis|ou se trouve|rapport|memoire|devoir|\bcv\b|facture|"
                r"deplace|renomme|pdf|image|photo|video|\.\w{2,4}\b",
    "apps": r"ouvre|ouvrir|lance|demarre|ferme|fermer|appli|application|logiciel|fenetre|quitte",
    "web": r"site|google|youtube|recherche|cherche sur|internet|web|url|\.com|\.fr|page",
    "messagerie": r"serveur|salon|vocal|message|envoie|envoyer|ecris|ecrire|dis a|dis-lui|previens|discord|telegram|"
                  r"whatsapp|signal|mail|e-mail|gmail|outlook|repond",
    "productivite": r"note|tache|liste|a faire|todo|contact|retiens|souviens|oublie|numero|"
                    r"adresse|je dois|n'oublie|rappelle.moi de",
}

MOTS_CLES["matin"] = (r"resume|brief|ma journee|bonjour|meteo|quel temps|temps qu'il fait|pleu|pluie|"
                      r"temperature|parapluie|fait.il (froid|chaud)|degres")
MOTS_CLES["youtube"] = (r"youtube|video|youtubeur|chaine|regarde|bande.annonce|trailer|clip|"
                        r"derniere (video|vid)|nouveau (squeezie|\w+ video)")
MOTS_CLES["resume_video"] = r"youtu\.?be|resume.{0,20}video|video.{0,30}resume"
MOTS_CLES["camera"] = r"photo|selfie|webcam|camera|prends.moi|souris|cheese"

PAR_DEFAUT = {"apps", "systeme", "media", "web", "ecran"}

_REGEX = {cat: re.compile(motif) for cat, motif in MOTS_CLES.items()}


def _normaliser(texte: str) -> str:
    texte = unicodedata.normalize("NFKD", texte.lower())
    return "".join(c for c in texte if not unicodedata.combining(c))


def categories_pour(texte: str) -> set[str]:
    t = _normaliser(texte)
    trouvees = {cat for cat, rx in _REGEX.items() if rx.search(t)}
    # Envoyer un message a souvent besoin du carnet de contacts
    if "messagerie" in trouvees:
        trouvees.add("productivite")
    return trouvees  # vide = rien reconnu, l'agent décide
