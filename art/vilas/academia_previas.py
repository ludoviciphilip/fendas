"""Folhas de revisão da academia: dia e noite no ângulo da concept, vistas e interiores."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vila_kit
from estr_comum import AIR, PREV, ROOT, Build

CONCEPT = ROOT / "docs/concept/magia_mundo/academia_1_1.webp"
_tex = vila_kit.tex
ACESOS = ("shroomlight", "lantern", "campfire", "campfire_fire", "crying_obsidian", "ochre_froglight", "amethyst_cluster", "orange_stained_glass", "candle")
NOITE = False


def tex(block, face):
    im = _tex(block, face)
    if not NOITE:
        return im
    n = block.replace("minecraft:", "").partition("#")[0]
    out = im.copy()
    if n in ACESOS:
        out[..., :3] = np.clip(out[..., :3] * (1.15 if n != "crying_obsidian" else 1.5), 0, 255)
    elif n == "amethyst_block":
        out[..., :3] = np.clip(out[..., :3] * np.array([.85, .6, 1.05]), 0, 255)
    elif n == "glass":
        out[..., :3] *= np.array([.55, .66, .85])
    else:
        out[..., :3] *= np.array([.34, .40, .58])
    return out


vila_kit.tex = tex


def montar(m, cond=lambda u, y, v: True, chao=True):
    import academia
    """recorta o mundo (sem o ar) numa grade do tamanho do recorte"""
    cel = {}
    for (x, y, z), c in m.g.b.items():
        u = academia.U0 - x
        if c[0] != AIR and cond(u, y, z):
            cel[x, y, z] = c
    xs, ys, zs = zip(*cel)
    b = Build("recorte", max(xs) - min(xs) + 1, max(ys) - min(ys) + 1, max(zs) - min(zs) + 1)
    b.b = {(x - min(xs), y - min(ys), z - min(zs)): c for (x, y, z), c in cel.items()}
    return b


def vista(b, yaw, pitch, escala, noite=False, chao=True):
    global NOITE
    NOITE = noite
    vila_kit._cache_noite = None
    if chao:        # o terreno em volta, como no jogo
        c = Build("v", b.size[0] + 12, b.size[1], b.size[2] + 12)
        for x in range(c.size[0]):
            for z in range(c.size[2]):
                c.b[x, 0, z] = ("minecraft:podzol" if (x * 7 + z * 13) % 5 == 0 else "minecraft:grass_block", ())
        for (x, y, z), q in b.b.items():
            c.b[x + 6, y, z + 6] = q
        b = c
    bg = (66, 68, 94) if noite else (130, 150, 175)
    im = vila_kit.render(b, yaw, pitch, escala, ground=False, bg=bg)
    NOITE = False
    if noite:       # halo das janelas
        a = np.asarray(im).astype(np.float32)
        quente = ((a[..., 0] > 170) & (a[..., 0] > a[..., 2] + 40)) | ((a[..., 2] > 150) & (a[..., 0] > 110) & (a[..., 1] < a[..., 0] - 15))
        brilho = Image.fromarray((a * quente[..., None]).astype(np.uint8)).filter(ImageFilter.GaussianBlur(escala * .8))
        im = Image.fromarray(np.clip(a + np.asarray(brilho) * .9, 0, 255).astype(np.uint8))
    return im


def ajusta(im, w):
    return im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)


def folha(path, linhas, larg=1560):
    prontas = []
    for rot, ims in linhas:
        cada = (larg - 8 * (len(ims) - 1)) // len(ims)
        ims = [ajusta(i, cada) for i in ims]
        s = Image.new("RGB", (larg, max(i.height for i in ims) + 16), (22, 23, 28))
        ImageDraw.Draw(s).text((4, 3), rot, fill=(255, 255, 255))
        for k, i in enumerate(ims):
            s.paste(i, (k * (cada + 8), 16))
        prontas.append(s)
    out = Image.new("RGB", (larg, sum(s.height + 6 for s in prontas)), (22, 23, 28))
    y = 0
    for s in prontas:
        out.paste(s, (0, y))
        y += s.height + 6
    PREV.mkdir(exist_ok=True)
    out.save(PREV / path)
    print(PREV / path, out.size)


def tudo(m):
    todo = montar(m)
    concept = Image.open(CONCEPT).convert("RGB")
    folha("academia_noite.png", [("CONCEPT  |  MONTADO (noite, mesmo ângulo)", [concept, vista(todo, -8, 21, 9, True)])])
    folha("academia_dia.png", [("CONCEPT  |  MONTADO (dia)", [concept, vista(todo, -8, 21, 9)])])
    folha("academia_vistas.png", [("de cima | pela direita | por trás", [vista(todo, 0, 72, 7), vista(todo, -55, 24, 7), vista(todo, 160, 28, 7)]),
                                  ("o anel de frente, do pátio para cima | do chão, ao longe", [vista(montar(m, lambda u, y, v: y >= 30 and 34 <= u <= 90 and v <= 56), 0, 0, 9, chao=False), vista(todo, 20, 4, 6, True)]),
                                  ("de frente, baixo (quem chega) | pela esquerda", [vista(todo, 0, 8, 8, True), vista(todo, 48, 22, 8)])])
    P = 14
    def rec(u0, u1, v0, v1, y0, y1, yaw=25, pitch=52, esc=20):
        return vista(montar(m, lambda u, y, v: u0 <= u <= u1 and v0 <= v <= v1 and y0 <= y <= y1), yaw, pitch, esc, chao=False)
    folha("academia_interiores.png", [
        ("portão | salão principal | estufa", [rec(3, 23, 16, 29, P, P + 8, 15, 30), rec(6, 19, 29, 52, P, P + 6, 0, 62), rec(46, 58, 16, 36, P, P + 4, 0, 62)]),
        ("biblioteca térreo | biblioteca mezanino | sala de aula", [rec(29, 48, 65, 78, P, P + 4), rec(29, 48, 65, 78, P + 5, P + 10), rec(49, 62, 65, 78, P, P + 4)]),
        ("dormitório | torre térreo | observatório", [rec(50, 61, 44, 63, P, P + 4), rec(9, 27, 52, 70, P, P + 5), rec(9, 27, 52, 70, P + 30, P + 34)]),
        ("pátio | ala em ruínas (planta)", [rec(19, 50, 24, 64, P, P + 9, 0, 55, 14), rec(58, 95, 24, 87, P, P + 5, 0, 68, 12)]),
    ])
