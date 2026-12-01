"""Voix : écouter le micro (Whisper en local) et parler (voix Windows).

Tout tourne sur le PC, gratuit et hors ligne (le modèle Whisper se télécharge une fois).
"""
import queue
import re
import threading
import time

import numpy as np

FREQ = 16000          # Whisper travaille en 16 kHz mono
SEUIL_SILENCE = 0.012  # volume en dessous duquel on considère que c'est du silence
DUREE_MAX = 20         # secondes d'enregistrement au maximum


class Voix:
    def __init__(self, config: dict):
        cfg = config.get("voix", {})
        self.modele_whisper = cfg.get("modele_whisper", "small")
        self.silence_fin = float(cfg.get("silence_fin", 1.3))
        self._whisper = None
        self._stop = threading.Event()
        self._parole = queue.Queue()
        threading.Thread(target=self._boucle_parole, daemon=True).start()

    # --- Reconnaissance vocale -----------------------------------------
    def _charger_whisper(self):
        if self._whisper is None:
            from faster_whisper import WhisperModel
            # Sur le processeur : la carte graphique est réservée à l'IA (Ollama)
            self._whisper = WhisperModel(self.modele_whisper, device="cpu", compute_type="int8")
        return self._whisper

    def precharger(self):
        threading.Thread(target=self._charger_whisper, daemon=True).start()

    def arreter_ecoute(self):
        self._stop.set()

    def enregistrer(self, sur_niveau=lambda n: None) -> np.ndarray:
        """Enregistre jusqu'à un silence après la parole, un clic stop, ou DUREE_MAX."""
        import sounddevice as sd
        self._stop.clear()
        morceaux, parle, dernier_son = [], False, time.time()
        debut = time.time()
        with sd.InputStream(samplerate=FREQ, channels=1, dtype="float32", blocksize=1600) as flux:
            while not self._stop.is_set() and time.time() - debut < DUREE_MAX:
                bloc, _ = flux.read(1600)  # 0,1 s
                morceaux.append(bloc[:, 0].copy())
                niveau = float(np.sqrt(np.mean(bloc ** 2)))
                sur_niveau(min(1.0, niveau * 12))
                if niveau > SEUIL_SILENCE:
                    parle, dernier_son = True, time.time()
                elif parle and time.time() - dernier_son > self.silence_fin:
                    break
                elif not parle and time.time() - debut > 6:
                    break  # personne n'a parlé
        return np.concatenate(morceaux) if morceaux else np.zeros(0, dtype="float32")

    def transcrire(self, audio: np.ndarray) -> str:
        if audio.size < FREQ * 0.4:
            return ""
        segments, _ = self._charger_whisper().transcribe(
            audio, language="fr", beam_size=1, vad_filter=True,
            initial_prompt="Sésame, ouvre Spotify. Lance Last Friday Night. Envoie un message sur Discord.",
        )
        return " ".join(s.text.strip() for s in segments).strip()

    # --- Synthèse vocale -----------------------------------------------
    def dire(self, texte: str):
        # Nettoie ce qui ne se lit pas bien à voix haute (chemins, symboles)
        texte = re.sub(r"[A-Z]:\\\S+", "le fichier", texte)
        texte = re.sub(r"[«»*_#`→•]", "", texte)
        texte = re.sub(r"[\U00010000-\U0010FFFF☀-➿]", "", texte)  # emojis
        texte = re.sub(r"(\d{1,2}):(\d{2})", r"\1 heures \2", texte)
        self._parole.put(texte[:900])

    def _boucle_parole(self):
        import pyttsx3
        moteur = None
        while True:
            texte = self._parole.get()
            try:
                if moteur is None:
                    import pythoncom
                    pythoncom.CoInitialize()
                    moteur = pyttsx3.init()
                    for v in moteur.getProperty("voices"):
                        if "french" in v.name.lower() or "fr" in (v.id or "").lower():
                            moteur.setProperty("voice", v.id)
                            break
                    moteur.setProperty("rate", 185)
                moteur.say(texte)
                moteur.runAndWait()
            except Exception:
                moteur = None
