"""YouTube sans compte ni clé : dernière vidéo d'une chaîne, lancer une vidéo précise."""
import html
import re
import urllib.parse
import urllib.request
import webbrowser

from . import outil

ENTETES = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/130 Safari/537.36",
    "Accept-Language": "fr-FR,fr;q=0.9",
    "Cookie": "CONSENT=YES+1; SOCS=CAI",  # évite la page de consentement
}


def _get(url: str) -> str:
    req = urllib.request.Request(url, headers=ENTETES)
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.read().decode("utf-8", "ignore")


def _trouver_chaine(nom: str) -> tuple[str, str] | None:
    """Renvoie (id de la chaîne, nom affiché) du 1er résultat « chaîne » de la recherche YouTube."""
    nom = nom.strip().lstrip("@")
    filtre_chaines = "EgIQAg%253D%253D"
    page = _get(f"https://www.youtube.com/results?search_query={urllib.parse.quote(nom)}&sp={filtre_chaines}")
    m = re.search(r'"channelRenderer":\{"channelId":"(UC[\w-]{22})","title":\{"simpleText":"([^"]+)"', page)
    if m:
        return m.group(1), m.group(2)
    m = re.search(r'"channelId":"(UC[\w-]{22})"', page)
    return (m.group(1), nom) if m else None


@outil("Ouvre et lance la dernière vidéo publiée par une chaîne YouTube. "
       "À utiliser pour « la dernière vidéo de X », « le nouveau Squeezie »…",
       chaine=("string", "Nom de la chaîne ou du youtubeur, par exemple « Asterion »"))
def youtube_derniere_video(chaine: str) -> str:
    trouve = _trouver_chaine(chaine)
    if not trouve:
        return f"Chaîne YouTube « {chaine} » introuvable."
    id_chaine, nom = trouve
    flux = _get(f"https://www.youtube.com/feeds/videos.xml?channel_id={id_chaine}")
    videos = re.findall(r"<yt:videoId>([\w-]{11})</yt:videoId>.*?<title>([^<]+)</title>.*?"
                        r"<published>([^<]+)</published>", flux, flags=re.S)
    if not videos:
        webbrowser.open(f"https://www.youtube.com/channel/{id_chaine}/videos")
        return f"Je n'ai pas pu lire les vidéos de {nom}, j'ai ouvert sa chaîne."
    video, titre, date = videos[0]
    webbrowser.open(f"https://www.youtube.com/watch?v={video}")
    return f"Dernière vidéo de {nom} lancée : « {html.unescape(titre)} » (publiée le {date[:10]})."


@outil("Cherche une vidéo sur YouTube et lance directement le premier résultat.",
       recherche=("string", "Ce qu'il faut regarder, par exemple « bande annonce GTA 6 »"))
def youtube_jouer(recherche: str) -> str:
    page = _get("https://www.youtube.com/results?search_query=" + urllib.parse.quote(recherche))
    m = re.search(r'"videoRenderer":\{"videoId":"([\w-]{11})".*?"title":\{"runs":\[\{"text":"([^"]+)"', page)
    if not m:
        webbrowser.open("https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(recherche))
        return f"Aucune vidéo trouvée directement, recherche ouverte : {recherche}"
    webbrowser.open(f"https://www.youtube.com/watch?v={m.group(1)}")
    return f"Vidéo lancée : « {html.unescape(m.group(2))} »."
