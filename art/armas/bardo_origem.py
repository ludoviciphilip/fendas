"""Figura da origem Bardo na tela de escolha (fig_org9, mesma família das outras: objeto em pixel art grosso com contorno).
/usr/bin/python3 art/armas/bardo_origem.py  -> addon/scripts/ui_icones/org9.png e RP/textures/ui/fendas/fig_org9.png"""
import os
from pathlib import Path
from PIL import Image, ImageDraw

RAIZ = Path(__file__).resolve().parents[2]
ADDON = Path(os.environ.get("FENDAS_ADDON_ROOT") or RAIZ / "addon")
N = 64
CONTORNO = (18, 10, 24, 255)


def c(h): return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def figura():
    im = Image.new("RGBA", (N, N)); d = ImageDraw.Draw(im)
    P = lambda pts, cor: d.polygon(pts, fill=c(cor))
    L = lambda pts, cor, w=1: d.line(pts, fill=c(cor), width=w)
    E = lambda x, y, r, cor: d.ellipse((x - r, y - r, x + r, y + r), fill=c(cor))
    # fita violeta por trás, em onda
    L([(5, 30), (10, 22), (19, 24), (26, 34), (36, 52), (47, 56), (58, 48)], "2a8ab0", 3)
    L([(6, 29), (10, 23), (18, 24), (25, 33)], "7ad8f0", 1)
    # corpo do violino: borda, miolo e brilho
    for r, cor in ((0, "6a40a4"), (2, "341c58"), (5, "46286e")):
        E(23, 42, 15 - r, cor); E(34, 31, 11 - r, cor)
        P([(16 + r, 34 + r), (30, 24 + r), (40 - r, 38 - r), (29, 48 - r)], cor)
    E(20, 29, 3, "000000"); E(37, 46, 3, "000000")
    for x, y in ((20, 29), (37, 46)): d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(0, 0, 0, 0))
    # braço, cravelhas e voluta
    L([(32, 33), (52, 13)], "120c1c", 6); E(54, 11, 4, "6a40a4"); E(55, 10, 1, "b794e4")
    for x, y in ((45, 15), (50, 20), (48, 11), (55, 17)): E(x, y, 2, "b9bfd4")
    L([(17, 48), (52, 13)], "eef0fa", 1); L([(19, 50), (54, 15)], "b878ff", 1)
    L([(19, 43), (26, 50)], "b9bfd4", 3)                                   # cavalete
    for q in ([(14, 40), (17, 44), (15, 46), (18, 50)], [(31, 31), (34, 35), (32, 37), (35, 40)]): L(q, "dcb4ff", 1)
    # arco cruzado
    L([(9, 9), (52, 54)], "8c5a30", 2); L([(11, 8), (54, 53)], "dcd8ee", 1); E(52, 54, 3, "b9bfd4"); E(8, 8, 2, "8456bc")
    # raios
    for q in ([(48, 27), (55, 30), (52, 33), (60, 39)], [(9, 52), (13, 55), (9, 58), (14, 62)], [(30, 4), (26, 10), (31, 11), (27, 17)]):
        L(q, "9c56ee", 3); L(q, "f0dcff", 1)
    for x, y in ((42, 4), (58, 22), (3, 44), (44, 61)): L([(x - 2, y), (x + 2, y)], "c894ff"); L([(x, y - 2), (x, y + 2)], "c894ff")
    a = im.load(); borda = []
    for y in range(N):
        for x in range(N):
            if not a[x, y][3] and any(0 <= x + i < N and 0 <= y + j < N and a[x + i, y + j][3] for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))): borda.append((x, y))
    for q in borda: a[q] = CONTORNO
    return im


if __name__ == "__main__":
    alta = figura().resize((256, 256), Image.NEAREST)
    for p in (ADDON / "scripts/ui_icones/org9.png", ADDON / "RP/textures/ui/fendas/fig_org9.png"):
        p.parent.mkdir(parents=True, exist_ok=True); alta.save(p)
    print("ok")
