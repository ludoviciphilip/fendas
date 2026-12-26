"""Folhas de revisão das casas de bruxa: cada casa ao lado do desenho, de dia e de noite, e o interior.
Chamado por `casas_bruxa.py previas [torta toco palafita todas]`."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import vila_kit
from casas_bruxa import AIR, NA, TUDO_CASAS, Build, montar
from estr_comum import PREV, ROOT

CONCEPT = ROOT / "docs/concept/magia_mundo/casa_bruxa_1_1.webp"
RECORTE = {"torta": (0, 40, 460, 600), "toco": (440, 60, 920, 640), "palafita": (900, 150, 1376, 600)}
_tex = vila_kit.tex
NOITE = False
ACESOS = ("lantern", "soul_lantern", "shroomlight", "candle", "campfire", "campfire_fire")


def tex(block, face):
    n = block.replace("minecraft:", "").partition("#")[0]
    im = _tex(block, face)
    if n == "water":
        im = im.copy()
        cor = [20, 40, 40] if NOITE else [52, 78, 74]
        im[..., :3] = np.array(cor, np.float32) + (im[..., :3] - im[..., :3].mean((0, 1))) * .25
        return im
    out = im.copy()
    if n == "shroomlight":
        out[..., :3] *= np.array([1.05, .82, .52])
    if not NOITE:
        return out
    if n not in ACESOS:
        out[..., :3] *= np.array([.40, .47, .55])
    return out


vila_kit.tex = tex


def vista(b, yaw, pitch, escala, noite):
    global NOITE
    NOITE = noite
    vila_kit._cache.clear()
    bg = (34, 44, 52) if noite else (138, 150, 160)
    im = vila_kit.render(b, yaw, pitch, escala, ground=False, bg=bg)
    NOITE = False
    vila_kit._cache.clear()
    if noite:
        a = np.asarray(im).astype(np.float32)
        aceso = (a[..., 0] > 135) & (a[..., 0] > a[..., 2] + 45)
        brilho = Image.fromarray((a * aceso[..., None]).astype(np.uint8)).filter(ImageFilter.GaussianBlur(escala * 1.2))
        im = Image.fromarray(np.clip(a + np.asarray(brilho) * .9, 0, 255).astype(np.uint8))
    return im


def recorte(c, y1=None, y0=0, zmin=0):
    b = Build("recorte", c.g.size[0], c.g.size[1], c.g.size[2])
    b.b = {p: v for p, v in c.g.b.items() if v[0] != AIR and (y1 is None or p[1] <= y1) and p[1] >= y0 and p[2] >= zmin}
    return b


def ajusta(im, h):
    return im.resize((max(1, int(im.width * h / im.height)), h), Image.LANCZOS)


def linha(ims, larg):
    w = sum(i.width for i in ims) + 8 * (len(ims) - 1)
    s = Image.new("RGB", (w, max(i.height for i in ims)), (22, 24, 28))
    x = 0
    for i in ims:
        s.paste(i, (x, 0))
        x += i.width + 8
    if w > larg:
        s = s.resize((larg, int(s.height * larg / w)), Image.LANCZOS)
    return s


def folha(path, linhas, larg=1560):
    hs = [linha(ims, larg) for ims in linhas]
    s = Image.new("RGB", (larg, sum(i.height for i in hs) + 8 * len(hs)), (22, 24, 28))
    y = 0
    for i in hs:
        s.paste(i, ((larg - i.width) // 2, y))
        y += i.height + 8
    PREV.mkdir(exist_ok=True)
    s.save(path)
    print("folha", path, s.size)


def tudo(quais=()):
    nomes = [n for n in TUDO_CASAS if not quais or n in quais or "todas" in quais]
    concept = Image.open(CONCEPT).convert("RGB")
    for nome in nomes:
        c = montar(nome)
        cheio = recorte(c)
        alvo = concept.crop(RECORTE[nome])
        yaw = {"torta": -18, "toco": 4, "palafita": 24}[nome]
        noite = vista(cheio, yaw, 24, 14, True)
        dia = vista(cheio, yaw, 24, 14, False)
        lado = vista(cheio, -55, 20, 11, False)
        tras = vista(cheio, 200, 24, 11, False)
        frente = vista(cheio, 0, 6, 11, False)
        y0, y1 = c.m["dentro"][1] - 1, c.m["dentro"][1] + 2
        dentro = vista(recorte(c, y1=y1, y0=y0), 8, 62, 20, False)
        sil = vista(cheio, 0, 8, 11, False)
        a = np.asarray(sil).astype(int)
        preto = np.where((np.abs(a - a[0, 0]).sum(-1) > 8)[..., None], 0, 190).astype(np.uint8).repeat(3, -1)
        folha(PREV / f"casa_bruxa_{nome}.png", [
            [ajusta(alvo, 620), ajusta(noite, 620)],
            [ajusta(dia, 520), ajusta(Image.fromarray(preto), 520)],
            [ajusta(frente, 360), ajusta(lado, 360), ajusta(tras, 360)],
            [ajusta(dentro, 520)],
        ])
