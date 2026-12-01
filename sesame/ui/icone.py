"""Génère l'icône de Sésame (cercle violet-bleu + étincelle blanche)."""
from pathlib import Path

from PIL import Image, ImageDraw

DOSSIER = Path(__file__).resolve().parent
ICO = DOSSIER / "sesame.ico"


def dessiner(taille: int = 256) -> Image.Image:
    f = 4  # sur-échantillonnage pour des bords lisses
    t = taille * f
    img = Image.new("RGBA", (t, t), (0, 0, 0, 0))

    # Dégradé diagonal violet -> bleu, découpé en cercle
    degrade = Image.new("RGBA", (t, t))
    px = degrade.load()
    a, b = (124, 77, 255), (42, 99, 232)
    for y in range(t):
        for x in range(t):
            k = (x + y) / (2 * t)
            px[x, y] = tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3)) + (255,)
    masque = Image.new("L", (t, t), 0)
    ImageDraw.Draw(masque).ellipse((0, 0, t - 1, t - 1), fill=255)
    img.paste(degrade, (0, 0), masque)

    # Étincelle à 4 branches + petite étoile
    d = ImageDraw.Draw(img)

    def etoile(cx, cy, r, w):
        d.polygon([(cx, cy - r), (cx + w, cy - w), (cx + r, cy), (cx + w, cy + w),
                   (cx, cy + r), (cx - w, cy + w), (cx - r, cy), (cx - w, cy - w)], fill="white")

    etoile(t * 0.46, t * 0.47, t * 0.27, t * 0.07)
    etoile(t * 0.71, t * 0.71, t * 0.11, t * 0.03)
    return img.resize((taille, taille), Image.LANCZOS)


def creer_icone() -> Path:
    if not ICO.exists():
        dessiner().save(ICO, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    return ICO


if __name__ == "__main__":
    print(creer_icone())
