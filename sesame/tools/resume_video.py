"""Résumé d'une vidéo YouTube : sous-titres (ou Whisper si absents) puis résumé par l'IA locale."""
import json
import re
import tempfile
import tomllib
import urllib.parse
import urllib.request
from pathlib import Path

from . import outil

CONFIG = Path(__file__).resolve().parent.parent / "config.toml"
MOTS_PAR_MORCEAU = 1600     # ~2 200 tokens : tient dans le contexte de 4096 avec la consigne
DUREE_MAX_WHISPER = 25 * 60  # au-delà, la transcription sur le processeur serait trop longue


def id_video(lien: str) -> str | None:
    m = re.search(r"(?:v=|youtu\.be/|shorts/|embed/|live/)([\w-]{11})", lien)
    return m.group(1) if m else (lien if re.fullmatch(r"[\w-]{11}", lien) else None)


def _infos(video: str) -> dict:
    url = "https://www.youtube.com/oembed?format=json&url=" + urllib.parse.quote(
        f"https://www.youtube.com/watch?v={video}")
    try:
        with urllib.request.urlopen(url, timeout=10) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return {}


def _sous_titres(video: str) -> str | None:
    from youtube_transcript_api import YouTubeTranscriptApi
    try:
        liste = YouTubeTranscriptApi().list(video)
        try:
            piste = liste.find_transcript(["fr", "fr-FR", "en", "en-US"])
        except Exception:
            piste = next(iter(liste))
        return " ".join(s.text.replace("\n", " ") for s in piste.fetch())
    except Exception:
        return None


def _transcription_whisper(video: str) -> str | None:
    """Pas de sous-titres : on télécharge l'audio et on le transcrit en local."""
    import yt_dlp
    with tempfile.TemporaryDirectory() as dossier:
        options = {"format": "bestaudio[ext=m4a]/bestaudio", "outtmpl": f"{dossier}/audio.%(ext)s",
                   "quiet": True, "no_warnings": True,
                   "match_filter": yt_dlp.utils.match_filter_func(f"duration < {DUREE_MAX_WHISPER}")}
        with yt_dlp.YoutubeDL(options) as ydl:
            ydl.download([f"https://www.youtube.com/watch?v={video}"])
        fichiers = list(Path(dossier).glob("audio.*"))
        if not fichiers:
            return None
        from faster_whisper import WhisperModel
        modele = WhisperModel("small", device="cpu", compute_type="int8")
        segments, _ = modele.transcribe(str(fichiers[0]), beam_size=1, vad_filter=True)
        return " ".join(s.text.strip() for s in segments)


def _ia(consigne: str) -> str:
    import ollama
    cfg = tomllib.loads(CONFIG.read_text(encoding="utf-8"))["ia"]
    client = ollama.Client(host=cfg["hote"])
    r = client.chat(model=cfg["modele"], messages=[{"role": "user", "content": consigne}],
                    options={"temperature": 0.3, "num_ctx": cfg["contexte"]}, think=False)
    return re.sub(r"<think>.*?</think>", "", r.message.content, flags=re.S).strip()


def _resumer(texte: str, titre: str) -> str:
    mots = texte.split()
    morceaux = [" ".join(mots[i:i + MOTS_PAR_MORCEAU]) for i in range(0, len(mots), MOTS_PAR_MORCEAU)]
    if len(morceaux) > 1:
        # Vidéo longue : on résume chaque partie, puis on fusionne
        notes = [_ia(f"Voici la partie {i + 1}/{len(morceaux)} de la transcription de la vidéo « {titre} ». "
                     f"Note en français les idées importantes en 5 puces maximum, sans introduction.\n\n{m}")
                 for i, m in enumerate(morceaux)]
        texte = "\n".join(notes)
        source = "les notes suivantes, prises sur chaque partie de la vidéo"
    else:
        source = "la transcription suivante"
    return _ia(
        f"Résume en français la vidéo YouTube « {titre} » à partir de {source}.\n"
        "Format :\n"
        "- une phrase d'accroche qui dit de quoi parle la vidéo ;\n"
        "- puis 3 à 6 points clés sous forme de puces « • » ;\n"
        "- puis une ligne « En bref : … ».\n"
        "Pas de titre, pas de blabla, ne commence pas par « Voici ».\n\n" + texte
    )


@outil(direct=True, description="Résume une vidéo YouTube à partir de son lien (lit les sous-titres, ou écoute la vidéo s'il n'y en a pas).",
       lien=("string", "Lien de la vidéo YouTube"))
def resumer_video(lien: str) -> str:
    video = id_video(lien)
    if not video:
        return "Ce lien ne ressemble pas à une vidéo YouTube."
    infos = _infos(video)
    titre = infos.get("title", "vidéo")
    auteur = infos.get("author_name", "")
    texte = _sous_titres(video)
    origine = "sous-titres"
    if not texte:
        try:
            texte = _transcription_whisper(video)
            origine = "écoute de la vidéo"
        except Exception as e:
            return f"Impossible de récupérer le contenu de « {titre} » : {e}"
    if not texte or len(texte.split()) < 30:
        return f"« {titre} » ne contient presque pas de paroles, rien à résumer."
    resume = _resumer(texte, titre)
    entete = f"🎬 {titre}" + (f" — {auteur}" if auteur else "")
    return f"{entete}\n\n{resume}\n\n({len(texte.split())} mots analysés via les {origine})"
