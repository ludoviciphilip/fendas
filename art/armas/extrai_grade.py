#!/usr/bin/python3
"""Tira do concept aprovado a grade de pixels de uma arma: <id>_frente.png e <id>_costas.png (1 pixel = 1 quadradinho do desenho).
Esses PNG são a fonte do modelo (addon/scripts/gen_armas.py) e podem ser retocados à mão em qualquer editor de pixel art."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

AQUI = Path(__file__).parent
T = AQUI.parents[1] / "docs/concept/turnaround"
# id: arquivo, (x0, x1) da frente, (x0, x1) das costas, (y0, y1)
ARMAS = {
    "espada_ferro": ("arma_espada_ferro.webp", (320, 790), (1860, 2340), (60, 1500)),
    "espada_celeste": ("arma_espada_celeste.webp", (470, 900), (1800, 2250), (60, 1500)),
}


def fase(g, ps):
    t = np.arange(len(g))
    best = max((g[np.round(np.arange(o, len(g) - 1, p)).astype(int)].mean(), p, o) for p in ps for o in np.arange(0, p, .5))
    return best[1], best[2]


def grade(img, passo=None):
    a = np.asarray(img).astype(float)
    bg = np.median(a[:30].reshape(-1, 3), 0)
    m = np.abs(a - bg).sum(2) > 42
    gx = np.abs(np.diff(a, axis=1)).sum(2).clip(0, 150).sum(0)
    gy = np.abs(np.diff(a, axis=0)).sum(2).clip(0, 150).sum(1)
    k = np.ones(3) / 3
    gx, gy = np.convolve(gx, k, "same"), np.convolve(gy, k, "same")
    ps = [passo] if passo else np.arange(16.2, 16.85, .05)
    py, oy = fase(gy, ps)
    px, ox = fase(gx, [py])
    H, W = int((a.shape[0] - oy) / py), int((a.shape[1] - ox) / px)
    out = np.zeros((H, W, 4), np.uint8)
    for j in range(H):
        for i in range(W):
            y0, x0 = oy + j * py, ox + i * px
            c = a[int(y0 + 4):int(y0 + py - 3), int(x0 + 4):int(x0 + px - 3)].reshape(-1, 3)
            n = m[int(y0 + 3):int(y0 + py - 2), int(x0 + 3):int(x0 + px - 2)]
            if n.mean() > .55:
                out[j, i] = [*np.median(c, 0), 255]
    ys, xs = np.where(out[..., 3])
    return out[ys.min():ys.max() + 1, xs.min():xs.max() + 1], py


for nome, (f, fr, co, (y0, y1)) in ARMAS.items():
    im = Image.open(T / f).convert("RGB")
    a, p = grade(im.crop((fr[0], y0, fr[1], y1)))
    b, _ = grade(im.crop((co[0], y0, co[1], y1)), p)
    print(nome, "passo", round(p, 2), a.shape, b.shape)
    Image.fromarray(a).save(AQUI / f"{nome}_frente.png")
    Image.fromarray(b).save(AQUI / f"{nome}_costas.png")
