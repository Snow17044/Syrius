"""Fabrique les images animées des chats de Moustache à partir de vraies vidéos sur fond vert.

Pour chaque extrait listé dans sources.json : extraction des images (ffmpeg), retrait du fond vert
(transparence douce + suppression du reflet vert sur le pelage), recadrage commun, mise à l'échelle,
puis une planche PNG par animation dans desktop-cat/chats/<chat>/.

Usage : python preparer_chats.py <dossier_des_videos>
Il faut : ffmpeg, numpy, Pillow (uniquement pour préparer ; l'appli n'en a pas besoin pour lire les planches).
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

ICI = Path(__file__).resolve().parent
SORTIE = ICI.parent / "chats"


def extraire(video: Path, debut: float, fin: float, fps: float, dossier: Path) -> list[Path]:
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-ss", str(debut), "-t", str(fin - debut), "-i", str(video),
         "-vf", f"fps={fps},scale=-2:720:flags=lanczos", str(dossier / "f%04d.png")],
        check=True,
    )
    return sorted(dossier.glob("f*.png"))


def detourer(img: Image.Image, bas: float, haut: float, reflet: str = "max",
             erosion: int = 0) -> np.ndarray:
    """RGBA float [0..1] : fond vert transparent, bords doux, pelage sans reflet vert."""
    a = np.asarray(img.convert("RGB"), dtype=np.float32) / 255.0
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    vert = g - np.maximum(r, b)  # ~0.9 sur le fond, ≤ 0.1 sur le chat
    alpha = np.clip((haut - vert) / (haut - bas), 0.0, 1.0)
    for _ in range(erosion):  # grignote le liseré vert des bords
        p = np.pad(alpha, 1, mode="edge")
        alpha = np.minimum.reduce([p[1:-1, 1:-1], p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]])
    # retire le reflet vert : pelage gris/tigré -> moyenne rouge/bleu, pelage roux -> max(rouge, bleu)
    limite = (r + b) / 2 if reflet == "moyenne" else np.maximum(r, b)
    g2 = np.minimum(g, limite)
    bord = alpha < 0.98  # sur les bords, on enlève plus franchement
    g2[bord] = np.minimum(g2[bord], ((r + b) / 2)[bord])
    out = np.stack([r, g2, b, alpha], axis=-1)
    out[alpha < 0.02] = 0
    return out


def meilleure_boucle(images: list[np.ndarray], mini: int) -> tuple[int, int]:
    """Indices (i, j) : rejouer i..j-1 en boucle donne le raccord le moins visible."""
    petites = [im[::8, ::8, 3] for im in images]
    best, bi, bj = 1e9, 0, len(images)
    for i in range(0, len(images) - mini):
        for j in range(i + mini, len(images)):
            d = float(np.mean(np.abs(petites[i] - petites[j])))
            if d < best:
                best, bi, bj = d, i, j
    return bi, bj


def preparer(src: dict, videos: Path) -> dict:
    video = videos / src["video"]
    with tempfile.TemporaryDirectory() as t:
        fichiers = extraire(video, src["debut"], src["fin"], src["fps"], Path(t))
        images = [detourer(Image.open(f), src.get("bas", 0.12), src.get("haut", 0.35), src.get("reflet", "max"),
                           src.get("erosion", 0)) for f in fichiers]
    if src.get("boucle"):
        i, j = meilleure_boucle(images, src.get("boucle_min", 12))
        images = images[i:j]
    if src.get("aller_retour"):
        images = images + images[-2:0:-1]
    # boîte commune à toutes les images (le chat garde sa place d'une image à l'autre)
    masques = [im[..., 3] > 0.5 for im in images]
    ys, xs = np.where(np.any(masques, axis=0))
    y1, y2, x1, x2 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    marge = 4
    y1, x1 = max(0, y1 - marge), max(0, x1 - marge)
    y2, x2 = min(images[0].shape[0], y2 + 1), min(images[0].shape[1], x2 + marge)
    echelle = src["hauteur"] / (y2 - y1)
    w, h = max(1, round((x2 - x1) * echelle)), src["hauteur"]
    planche = Image.new("RGBA", (w * len(images), h))
    for k, im in enumerate(images):
        rgba = (np.clip(im[y1:y2, x1:x2], 0, 1) * 255).astype(np.uint8)
        pil = Image.fromarray(rgba, "RGBA").resize((w, h), Image.LANCZOS)
        if src.get("miroir"):
            pil = pil.transpose(Image.FLIP_LEFT_RIGHT)
        planche.paste(pil, (k * w, 0))
    d = SORTIE / src["chat"]
    d.mkdir(parents=True, exist_ok=True)
    planche.save(d / f"{src['anim']}.png", optimize=True)
    print(f"{src['chat']}/{src['anim']} : {len(images)} images {w}x{h}")
    return {"images": len(images), "largeur": w, "hauteur": h, "fps": src["fps"]}


def main() -> None:
    videos = Path(sys.argv[1])
    conf = json.loads((ICI / "sources.json").read_text("utf-8"))
    for chat, info in conf["chats"].items():
        meta = {"nom": info["nom"], "description": info["description"], "credit": info["credit"],
                "animations": {}}
        for src in info["animations"]:
            src = dict(src, chat=chat)
            meta["animations"][src["anim"]] = preparer(src, videos)
        (SORTIE / chat / "chat.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), "utf-8")


if __name__ == "__main__":
    main()
