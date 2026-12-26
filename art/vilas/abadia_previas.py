"""Folhas de revisão da Abadia: chegada pela ponte, vista do alto, interior, capela, noite e dia."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vila_kit
from estr_comum import AIR, PREV, ROOT, Build

CONCEPT = ROOT / "docs/concept/magia_mundo/academia_3_1.webp"
_tex = vila_kit.tex
NOITE = False
FRIOS = ("sea_lantern",)
QUENTES = ("lantern", "candle")


def tex(block, face):
    n = block.replace("minecraft:", "").partition("#")[0]
    im = _tex(block, face)
    if n == "water":
        im = im.copy()
        cor = [38, 52, 66] if not NOITE else [13, 20, 36]
        if n != block.replace("minecraft:", ""):
            cor = [16, 68, 92]                      # água da capela, acesa por baixo
        im[..., :3] = np.array(cor, np.float32) + (im[..., :3] - im[..., :3].mean((0, 1))) * .25
        return im
    if not NOITE:
        return im
    out = im.copy()
    if n in FRIOS:
        out[..., :3] = np.clip(out[..., :3] * 1.05, 0, 255)
    elif n == "soul_lantern":
        out[..., :3] = np.clip(out[..., :3] * np.array([1.1, 1.6, 1.7]), 0, 255)
    elif n in QUENTES:
        out[..., :3] = np.clip(out[..., :3] * 1.1, 0, 255)
    elif n.startswith("prismarine") or n == "dark_prismarine":
        out[..., :3] *= np.array([.45, .95, 1.1])
    elif n == "grass_block":
        out[..., :3] *= np.array([.24, .30, .42])
    elif n == "white_stained_glass":
        out[..., :3] *= np.array([.68, .77, .92])
    elif n == "light_blue_stained_glass":
        out[..., :3] *= np.array([.75, .85, 1.0])
    else:
        out[..., :3] *= np.array([.36, .43, .60])
    return out


vila_kit.tex = tex


def montar(m, cond=lambda u, y, v: True):
    W = m.g.size[0]
    cel = {(x, y, z): c for (x, y, z), c in m.g.b.items() if c[0] != AIR and cond(W - 1 - x, y, z)}
    xs, ys, zs = zip(*cel)
    b = Build("recorte", max(xs) - min(xs) + 1, max(ys) - min(ys) + 1, max(zs) - min(zs) + 1)
    b.b = {}
    for (x, y, z), c in cel.items():
        u = W - 1 - x
        if c[0] == "minecraft:water" and 62 <= u <= 86 and 14 <= z <= 42:
            c = ("minecraft:water#1", ())
        b.b[x - min(xs), y - min(ys), z - min(zs)] = c
    return b


def vista(b, yaw, pitch, escala, noite=True, chao=True, capela_ciano=True):
    global NOITE
    NOITE = noite
    vila_kit._cache.clear()
    if chao:                    # o terreno em volta, como no jogo
        M = 6
        c = Build("v", b.size[0] + 2 * M, b.size[1], b.size[2] + 2 * M)
        for x in range(c.size[0]):
            for z in range(c.size[2]):
                c.b[x, 2, z] = ("minecraft:podzol" if (x * 7 + z * 13) % 5 == 0 else "minecraft:mud" if (x * 3 + z * 5) % 11 == 0 else "minecraft:grass_block", ())
        for (x, y, z), q in b.b.items():
            c.b[x + M, y, z + M] = q
        for (x, y, z), q in b.b.items():     # o chão do lago não deixa a margem vazar
            if y <= 1 and c.b.get((x + M, 2, z + M), ("",))[0] != "minecraft:water" and (x, 2, z) not in b.b:
                c.b.pop((x + M, 2, z + M), None)
        b = c
    bg = (30, 36, 52) if noite else (128, 146, 168)
    im = vila_kit.render(b, yaw, pitch, escala, ground=False, bg=bg)
    NOITE = False
    vila_kit._cache.clear()
    if noite:                   # halo das luzes frias e ciano
        a = np.asarray(im).astype(np.float32)
        aceso = ((a[..., 1] > 165) & (a[..., 2] > 165)) | ((a[..., 0] > 165) & (a[..., 0] > a[..., 2] + 40))
        brilho = Image.fromarray((a * aceso[..., None]).astype(np.uint8)).filter(ImageFilter.GaussianBlur(escala * 1.4))
        im = Image.fromarray(np.clip(a + np.asarray(brilho) * .8, 0, 255).astype(np.uint8))
    return im


def ajusta(im, w):
    return im.resize((w, max(1, int(im.height * w / im.width))), Image.LANCZOS)


def folha(path, linhas, larg=1560):
    prontas = []
    for rot, ims in linhas:
        cada = (larg - 8 * (len(ims) - 1)) // len(ims)
        ims = [ajusta(i, cada) for i in ims]
        alt = max(i.height for i in ims)
        s = Image.new("RGB", (larg, alt + 16), (22, 23, 28))
        ImageDraw.Draw(s).text((4, 3), rot, fill=(255, 255, 255))
        for k, i in enumerate(ims):
            s.paste(i, (k * (cada + 8), 16))
        prontas.append(s)
    out = Image.new("RGB", (larg, sum(s.height + 6 for s in prontas)), (22, 23, 28))
    y = 0
    for s in prontas:
        out.paste(s, (0, y))
        y += s.height + 6
    if out.height > 1590:
        out = out.resize((int(out.width * 1590 / out.height), 1590), Image.LANCZOS)
    PREV.mkdir(exist_ok=True)
    out.save(PREV / path)
    print(PREV / path, out.size)


def tudo(m, quais=()):
    todo = montar(m)
    concept = Image.open(CONCEPT).convert("RGB")
    quer = lambda n: not quais or n in quais
    if quer("torre"):
        t = montar(m, lambda u, y, v: u <= 30 and v <= 36)
        folha("abadia_torre.png", [("torre: de frente | 3/4", [vista(t, 0, 10, 12, False, False), vista(t, 30, 24, 12, False, False), vista(montar(m, lambda u, y, v: u <= 40), -6, 24, 9, False)])])
    if quer("noite"):
        folha("abadia_noite.png", [("CONCEPT  |  MONTADO (noite, mesmo ângulo)", [concept, vista(todo, -6, 24, 9)])])
    if quer("dia"):
        folha("abadia_dia.png", [("CONCEPT  |  MONTADO (dia)", [concept, vista(todo, -6, 24, 9, False)])])
    if quer("chegada"):
        frente = montar(m, lambda u, y, v: 26 <= u <= 76)
        folha("abadia_chegada.png", [("chegada pela ponte: de longe | no pé da ponte (noite)", [vista(todo, 0, 7, 8), vista(frente, 0, 3, 11, chao=False)]),
                                     ("ponte e rosácea | silhueta", [vista(montar(m, lambda u, y, v: 38 <= u <= 62), 16, 20, 10, chao=False), vista(todo, 0, 12, 7, False, False)])])
    if quer("alto"):
        folha("abadia_alto.png", [("do alto (noite) | do alto (dia)", [vista(todo, 0, 82, 7), vista(todo, 0, 82, 7, False)]),
                                  ("pela direita | por trás | pela esquerda", [vista(todo, -50, 28, 6), vista(todo, 165, 28, 6), vista(todo, 50, 28, 6)])])
    if quer("interior"):
        def rec(u0, u1, v0, v1, y0, y1, yaw, pitch, esc):
            return vista(montar(m, lambda u, y, v: u0 <= u <= u1 and v0 <= v <= v1 and y0 <= y <= y1), yaw, pitch, esc, True, False)
        folha("abadia_interior.png", [("nave em corte (planta) | nave olhando o altar (sem a fachada)", [rec(40, 60, 45, 80, 0, 12, 0, 62, 16), rec(40, 60, 52, 80, 3, 22, 0, 8, 18)]),
                                      ("claustro do mestre (planta) | nave pelo lado", [rec(14, 40, 52, 78, 0, 11, 0, 62, 16), rec(40, 50, 45, 80, 3, 22, 80, 14, 14)])])
    if quer("capela"):
        def rec(yaw, pitch, esc, y1=30, noite=True):
            return vista(montar(m, lambda u, y, v: 58 <= u <= 90 and 10 <= v <= 43 and y <= y1), yaw, pitch, esc, noite, False)
        folha("abadia_capela.png", [("capela de frente (noite) | 3/4 | dia", [rec(0, 14, 16), rec(28, 32, 14), rec(-10, 24, 16, 30, False)]),
                                    ("planta da capela (arena 21x21 livre)", [rec(0, 89, 14, 8), rec(0, 55, 14, 12)])])
