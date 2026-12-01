"""Webcam : prendre une photo avec compte à rebours."""
import datetime
import os
import time
import winsound

from . import outil
from ._windows import resoudre_chemin


@outil("Prend une photo avec la webcam après un compte à rebours (bip à chaque seconde), "
       "l'enregistre dans Images/Sésame et l'affiche.",
       secondes=("integer", "Délai avant la photo, en secondes (3 par défaut)"))
def prendre_photo(secondes: int = 3) -> str:
    import cv2

    secondes = max(0, min(60, int(secondes)))
    camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not camera.isOpened():
        return "Impossible d'accéder à la webcam (débranchée ou utilisée par une autre appli ?)."
    try:
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)

        # Compte à rebours : on lit des images en continu pour que la webcam
        # règle sa luminosité et sa mise au point pendant l'attente
        fin = time.time() + secondes
        prochain_bip = time.time()
        while time.time() < fin:
            camera.read()
            if time.time() >= prochain_bip:
                restant = round(fin - time.time())
                winsound.Beep(880 if restant > 1 else 1320, 120)
                prochain_bip += 1
        for _ in range(5 if secondes else 15):  # préchauffage minimal
            camera.read()

        ok, image = camera.read()
    finally:
        camera.release()
    if not ok:
        return "La webcam n'a pas renvoyé d'image."

    winsound.PlaySound("SystemAsterisk", winsound.SND_ALIAS | winsound.SND_ASYNC)
    dossier = resoudre_chemin("images") / "Sésame"
    dossier.mkdir(parents=True, exist_ok=True)
    fichier = dossier / f"photo_{datetime.datetime.now():%Y-%m-%d_%H-%M-%S}.jpg"
    ok, donnees = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 92])
    fichier.write_bytes(donnees.tobytes())  # imwrite gère mal les accents des chemins
    os.startfile(fichier)
    return f"Photo prise : {fichier}"
