#!/usr/bin/python3
"""Camadas de luz desenhadas no PRÓPRIO jogador (cliente), presas aos ossos: aura da arma, sinais das bênçãos, voo e asas.

Uma entidade que o servidor teleporta chega sempre depois do modelo (a chama ficava solta, longe da lâmina); uma camada
do jogador anda junto com o osso. O script só diz O QUE mostrar, por propriedade com client_sync (core/camadas.ts).
Cada quadro é um osso próprio, ligado por escala numa animação em laço (o mesmo caminho dos cajados vivos).
Roda no build.sh DEPOIS de gen_formas.py (lê os ossos das asas e acrescenta desenhos ao jogador)."""
import importlib.util, json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent.parent / "art/armas")]
import gen_vfx as V
import gen_armas as G

ADDON = G.ADDON
RP = ADDON / "RP"
N, DT = 6, .1                 # quadros e duração de cada um
CICLO = round(N * DT, 3)
PUNHO = list(G.PUNHO)
INCL = 90 - G.INCLINA
TAU = math.tau

# ================================================================ comprimento por tipo de arma
# ordem = número do estilo na propriedade (core/camadas.ts lê de aura_dados.ts)
ESTILOS = ["fogo", "sagrado", "arcano", "veneno", "gelo", "raio", "agua", "sombra", "vento", "sorte"]
CABECA = ("_axe", "machad", "maca_", "_mace", "runic_axe")
HASTE = ("_spear", "alabarda_", "trident", "ceifa")
TIRO = ("bow", "arco_", "pistola", "bacamarte", "repetidor", "rifle", "mosquete", "orgao")


def largura(nome, de, ate):
    """o chato da lâmina fica no plano Z-Y do modelo. Largura da luz pela largura do próprio modelo naquele trecho: numa lâmina larga ela sumia dentro do aço"""
    g = json.loads((RP / f"models/entity/fendas_arma_{nome}.geo.json").read_text())["minecraft:geometry"][0]
    y0, y1 = PUNHO[1] + de, PUNHO[1] + ate
    meia = max((max(PUNHO[2] - c["origin"][2], c["origin"][2] + c["size"][2] - PUNHO[2]) for b in g["bones"] if b["name"] == "arma" for c in b.get("cubes", [])
                if c["origin"][1] < y1 - 2 and c["origin"][1] + c["size"][1] > y0 + 3), default=2.5)
    return 9 if meia <= 2.8 else 12 if meia <= 4 else 16 if meia <= 5.5 else 20


def trecho(nome, item, ponta):
    """(de, até, largura) em px a partir do punho: a luz cobre o que fere, não o cabo"""
    if any(t in item for t in TIRO): return ("mao",)
    de, ate = (ponta * .45, ponta + 2) if any(t in item for t in CABECA) else (ponta * .55, ponta + 2.5) if any(t in item for t in HASTE) else (3, ponta + 1.5)
    return (round(de), round(ate), largura(nome, round(de), round(ate)))


def classes():
    """[(trecho, [itens])]; as duas últimas são fixas: punhos (luvas) e padrão (arma sem modelo nosso)"""
    C = {}
    for n, a in G.ARMAS.items():
        if a.get("foco") or not a.get("item"): continue
        C.setdefault(trecho(n, a["item"], a["ponta"]), []).append(a["item"])
    C.setdefault(("mao",), []).append("minecraft:crossbow")
    C[("punhos",)] = [f"fendas:luvas_{m}" for m in ("madeira", "pedra", "cobre", "ferro", "ouro", "diamante", "netherite", "pistao")]
    C[("padrao",)] = []
    return list(C.items())


# ================================================================ desenhos
W, H = 20, 64
PAL = {"fogo": V.BRASA, "sagrado": V.OURO, "arcano": V.TREVAS, "veneno": V.VENENO, "gelo": V.GELO, "raio": V.RAIO,
       "agua": V.MAR, "sombra": V.h("d9b8ff 8a5cc4 5a3490 3a1f66 24123f 120820"), "vento": V.VENTO,
       "sorte": V.h("ffffff eaffd0 8ff0a0 34c46a 17824a 0b4a30")}


class Tela:
    def __init__(self, w, h):
        self.im = Image.new("L", (w, h)); self.d = ImageDraw.Draw(self.im); self.w, self.h = w, h

    def poli(self, pts, v): self.d.polygon([(x, y) for x, y in pts], fill=int(v * 255))
    def linha(self, pts, v, g=1): self.d.line([(x, y) for x, y in pts], fill=int(v * 255), width=g)
    def ponto(self, x, y, v):
        if 0 <= x < self.w and 0 <= y < self.h: self.im.putpixel((int(x), int(y)), int(v * 255))
    def estrela(self, x, y, r, v):
        r = int(r)
        for i in range(-r, r + 1):
            k = 1 - abs(i) / (r + 1) * .55
            self.ponto(x + i, y, v * k); self.ponto(x, y + i, v * k)
        self.ponto(x, y, 1.0)

    def pinta(self, pal): return V.pinta(np.clip(np.asarray(self.im).astype(float) / 255, 0, 1), pal)


def lamina(estilo, f):
    """um quadro da aura: y=0 é a ponta, y=63 a guarda. O meio fica quase vazio para a arma continuar à vista"""
    t = Tela(W, H); u = f / N
    rng = np.random.default_rng(100 + ESTILOS.index(estilo))
    R = rng.random((16, 4))
    lado = lambda i: -1 if i % 2 else 1
    if estilo == "fogo":
        for i in range(12):
            v = (u + R[i, 0]) % 1; s = lado(i)
            y = 62 - ((i // 2) * 9 + v * 14) ; x = 10 + s * (4 + 2.6 * math.sin(v * 5 + i))
            a = (1 - v) * .45 + .2; r = 3.4 * (1 - v * .6)
            t.poli([(x + s * 1.5, y - 3.4 * r), (x + r * .8, y - r * .3), (x + r * .3, y + r), (x - r * .6, y + r * .6), (x - r * .7, y - r * .5)], a)
            t.ponto(x, y, .8)
        for s, fase in ((-1, 0), (1, .5)):
            v = (u + fase) % 1
            t.poli([(10 + s * 1.5, 1 + 7 * v), (10 + s * 4, 10), (10 + s, 13)], .55 - v * .3)
    elif estilo == "sagrado":
        for s in (-1, 1):
            t.linha([(10 + s * 5, 61), (10 + s * 5, 14), (10, 3)], .45)
            y = 60 - ((u + (.5 if s > 0 else 0)) % 1) * 56
            t.linha([(10 + s * 5, y), (10 + s * 5, y + 9)], 1.0, 2)
        for i in range(3):
            v = (u + i / 3) % 1
            t.estrela(10 + lado(i) * (6 + i % 2), 56 - ((i * 19 + v * 18) % 54), 3 * math.sin(v * math.pi) + 1, .85)
    elif estilo == "arcano":
        for s in (-1, 1):
            t.linha([(10 + s * (4 + 1.5 * math.sin(y * .25 - u * TAU * s)), y) for y in range(5, 62, 2)], .55)
        for i in range(4):
            v = (u * 1 + i / 4) % 1
            x, y = 10 + math.cos(v * TAU + i) * 6.5, 58 - i * 14 - v * 12
            for dx, dy in (((0, 0), (1, 0), (-1, 1), (0, 2), (1, 2)) if i % 2 else ((0, 0), (0, 1), (1, 1), (-1, 2), (1, 2))):
                t.ponto(x + dx, (y + dy) % 62, .95)
            t.ponto(x, y - 2, .7)
    elif estilo == "veneno":
        for i in range(9):
            v = (u + R[i, 0]) % 1; s = lado(i)
            x = 10 + s * (4.5 + R[i, 1] * 2); y0 = 8 + i * 6
            if i % 3:          # bolha que sobe
                y = y0 - v * 9; r = 2.2 * (1 - v) + .6
                t.d.ellipse([x - r, y - r, x + r, y + r], outline=int(255 * (.8 - v * .3)))
            else:              # gota que cai
                y = y0 + v * 14
                t.linha([(x, y - 4), (x, y)], .5); t.poli([(x - 1, y), (x + 1, y), (x + 1, y + 2), (x - 1, y + 2)], .9)
        t.linha([(5 + math.sin(y * .4 + u * TAU), y) for y in range(10, 62, 3)], .4)
    elif estilo == "gelo":
        for i in range(10):
            s = lado(i); y = 60 - i * 5.8; x = 10 + s * 4
            c = 4 + R[i, 0] * 3
            t.poli([(x, y - 2), (x + s * c, y - c * 1.1), (x + s * 1.5, y + 2)], .5 + .2 * R[i, 1])
            t.linha([(x, y - 2), (x + s * c, y - c * 1.1)], .85)
        for i in range(3):
            v = (u + i / 3) % 1
            t.estrela(10 + lado(i) * 5, 58 - v * 52, 2, .95)
    elif estilo == "raio":
        g = np.random.default_rng(900 + f)
        for s in (-1, 1):
            x, y, pts = 10 + s * 4, 62, []
            while y > 3:
                pts.append((x, y)); y -= g.integers(4, 9); x = 10 + s * g.integers(1, 8) * (1 if g.random() < .8 else -1)
            pts.append((10, 2))
            if g.random() < .8 or s < 0: t.linha(pts, .7); t.linha(pts[1:4], 1.0)
            k = pts[int(g.integers(1, len(pts) - 1))]
            t.linha([k, (k[0] + s * 4, k[1] - 3), (k[0] + s * 3, k[1] - 7)], .55)
        t.estrela(10 + lado(f) * 6, int(g.integers(6, 56)), 2, .9)
    elif estilo == "agua":
        for s, fase in ((-1, 0), (1, math.pi)):
            pts = [(10 + 6 * math.sin(y * .19 + u * TAU + fase), y) for y in range(4, 63, 2)]
            for i in range(len(pts) - 1):
                frente = math.cos(pts[i][1] * .19 + u * TAU + fase) > 0
                t.linha(pts[i:i + 2], .8 if frente else .4, 2 if frente else 1)
        for i in range(4):
            v = (u + i / 4) % 1
            t.ponto(10 + lado(i) * (7 + v * 2), 55 - i * 13 - v * 6, .95)
    elif estilo == "sombra":
        for i in range(11):
            v = (u + R[i, 0]) % 1; s = lado(i)
            x = 10 + s * (4 + 3 * v) + math.sin(v * 6 + i) * 1.5; y = 60 - i * 5 - v * 9; r = 3.2 * (1 - v) + .8
            t.d.ellipse([x - r, y - r * 1.3, x + r, y + r * 1.3], fill=int(255 * (.55 - v * .3)))
            if i % 4 == 0: t.ponto(x, y - r, .95)
        s = lado(f)
        t.linha([(10 + s * 3.5, 60), (10 + s * 3.5, 8)], .25)
    elif estilo == "vento":
        for i in range(7):
            v = (u + R[i, 0]) % 1
            y = 66 - v * 70; s = lado(i)
            pts = [(10 + s * (7 * math.sin(k / 8 * math.pi)) - s * (k - 4) * .5, y + k * 2.2) for k in range(9)]
            t.linha(pts, .55); t.linha(pts[:4], .95)
    else:  # sorte
        for i in range(14):
            v = (u + R[i, 0]) % 1
            x = 10 + lado(i) * (4.5 + R[i, 1] * 3); y = 60 - i * 4.2 - v * 5
            if v < .8: t.estrela(x, y, 3 * math.sin(v / .8 * math.pi) + 1, .7 + .2 * R[i, 2])
        for s in (-1, 1):
            t.linha([(10 + s * 5, y) for y in range(12, 60, 3)], .3)
    return t.pinta(PAL[estilo])


def folha(quadros):
    w, h = quadros[0].size
    a = Image.new("RGBA", (w * len(quadros), h))
    for i, q in enumerate(quadros): a.paste(q, (i * w, 0))
    return a


# ---------------- bênçãos: uma peça por bênção, 4 estados de brilho (6 quadros) ----------------
def espadinha(f):
    t = Tela(14, 26); u = f / N
    t.poli([(7, 0), (10, 4), (9, 17), (5, 17), (4, 4)], .68)
    t.linha([(7, 2), (7, 17)], 1.0, 2)
    t.poli([(1, 17), (13, 17), (12, 20), (2, 20)], .5)
    t.linha([(1, 17), (13, 17)], .85)
    t.linha([(7, 20), (7, 24)], .35, 2); t.ponto(7, 25, .8)
    y = int(17 - u * 17)
    t.estrela(7, y, 2, .9)
    for s in (-1, 1):
        v = (u + (.5 if s > 0 else 0)) % 1
        t.linha([(7 + s * (4 + v * 2), 14 - v * 11), (7 + s * (5 + v * 2), 10 - v * 10)], .45 - v * .15)
    return t.pinta(V.h("fffbe8 ffe29a ffab5e e8604c a12f45 3d1430"))


def broquel(f):
    t = Tela(16, 20); u = f / N
    P = [(8, 0), (15, 3), (14, 12), (8, 19), (2, 12), (1, 3)]
    t.poli(P, .34)
    t.linha(P + [P[0]], .88, 2)
    t.linha([(8, 4), (8, 15)], .66, 2); t.linha([(4, 8), (12, 8)], .66, 2)
    a = np.asarray(t.im).astype(float) / 255
    y, x = np.mgrid[0:20, 0:16]
    a = np.where((a > 0) & (np.abs((x + y) - (u * 52 - 10)) < 3), np.maximum(a, .98), a)
    return V.pinta(a, V.h("ffffff f4f8ff cfe0f5 d8c894 8f7f5e 3b3444"))


def raiozinho(f):
    """um dente da auréola da vigília (a coroa é um anel deles)"""
    t = Tela(8, 12)
    alto = (0, 2, 4, 5, 4, 2)[f]
    t.poli([(4, alto), (6, 9), (4, 11), (2, 9)], .72)
    t.linha([(4, alto + 1), (4, 10)], 1.0)
    if alto < 2: t.ponto(4, 0, 1.0)
    return t.pinta(V.OURO)


def aro(f):
    t = Tela(32, 32)
    t.d.ellipse([3, 3, 28, 28], outline=int(255 * .62), width=2)
    t.d.ellipse([7, 7, 24, 24], outline=int(255 * .38))
    a = f / N * TAU
    for k in (0, math.pi):
        t.estrela(15.5 + math.cos(a + k) * 12, 15.5 + math.sin(a + k) * 12, 2, .95)
    return t.pinta(V.OURO)


def estouro(f, pal):
    """lampejo de quando a bênção age: anel que abre e cruz branca"""
    t = Tela(24, 24); u = f / N
    r = 3 + u * 8
    if f < N - 1:
        t.d.ellipse([12 - r, 12 - r, 12 + r, 12 + r], outline=int(255 * (.95 - u * .45)), width=2)
        t.estrela(12, 12, 10 * (1 - u) + 1, 1 - u * .4)
        for i in range(4):
            a = i * TAU / 4 + TAU / 8
            t.linha([(12 + math.cos(a) * r, 12 + math.sin(a) * r), (12 + math.cos(a) * (r + 3), 12 + math.sin(a) * (r + 3))], .7)
    return t.pinta(pal)


# ---------------- voo ----------------
def veu(f):
    """um fio de luz da aura que envolve o corpo"""
    t = Tela(8, 48); u = f / N
    pts = [(3.5 + 2.2 * math.sin(y * .2 + u * TAU), y) for y in range(2, 46, 2)]
    for i in range(len(pts) - 1):
        k = 1 - abs(i - len(pts) / 2) / (len(pts) / 2)
        if (i + f * 2) % 11 < 9: t.linha(pts[i:i + 2], .25 + .6 * k, 2 if k > .35 else 1)
    y = 46 - (u * 46) % 46
    t.estrela(3.5 + 2.2 * math.sin(y * .2 + u * TAU), y, 2, .95)
    return t.pinta(V.RUNA)


def fita(f):
    """fita de luz que sai da mão ou do pé: y=0 preso ao corpo, se desfaz na ponta"""
    t = Tela(12, 48); u = f / N
    g = np.random.default_rng(55)
    for fase, v, larg in ((0, .95, 5), (math.pi, .6, 3)):
        pts = [(6 + min(4.5, y * .16) * math.sin(y * .24 - u * TAU + fase), y) for y in range(0, 47, 2)]
        for i in range(len(pts) - 1):
            k = i / len(pts)
            if g.random() > k * k * .9: t.linha(pts[i:i + 2], v * (1 - k * .65), max(1, round(larg * (1 - k))))
    for i in range(3):
        v = (u + i / 3) % 1
        t.estrela(6 + (i - 1) * 3, 6 + v * 38, 1 + (1 - v), .9)
    return t.pinta(V.RUNA)


def circulo(f):
    t = Tela(40, 40); u = f / N
    r = 8 + u * 11
    t.d.ellipse([20 - r, 20 - r, 20 + r, 20 + r], outline=int(255 * (.8 - u * .55)), width=2)
    t.d.ellipse([12, 12, 28, 28], outline=int(255 * .45))
    for i in range(6):
        a = i * TAU / 6 + u * TAU / 6
        t.estrela(20 + math.cos(a) * 12, 20 + math.sin(a) * 12, 2, .9)
    return t.pinta(V.RUNA)


def pluma(f):
    """asas do Mudapele: brilho leve na ponta, fiapos de vento e uma estrela"""
    t = Tela(16, 32); u = f / N
    for i, x in enumerate((3, 8, 12)):
        v = (u + i * .37) % 1
        t.linha([(x, 2 + v * 18), (x + 1, 10 + v * 18)], .55 - v * .2)
        t.ponto(x, 2 + v * 18, .95)
    t.estrela(8 + int(4 * math.sin(u * TAU)), 6 + int(u * 14), 2, .85)
    return t.pinta(V.CEU)


# ================================================================ modelos
ESQ = {"root": (None, [0, 0, 0]), "waist": ("root", [0, 12, 0]), "body": ("waist", [0, 24, 0]),
       "rightArm": ("body", [-5, 22, 0]), "leftArm": ("body", [5, 22, 0]), "rightItem": ("rightArm", [-6, 15, 1]),
       "leftItem": ("leftArm", [6, 15, 1]), "rightLeg": ("root", [-1.9, 12, 0]), "leftLeg": ("root", [1.9, 12, 0])}


def osso(nome, pai, pivo, cubos=(), rot=None):
    b = {"name": nome, "pivot": [round(float(v), 3) for v in pivo]}
    if pai: b["parent"] = pai
    if rot: b["rotation"] = [round(float(v), 3) for v in rot]
    if cubos: b["cubes"] = list(cubos)
    return b


def esqueleto(*nomes):
    """os ossos do jogador até os pedidos, com os mesmos nomes e pivôs: os clipes os movem junto"""
    out = []
    def poe(n):
        if any(b["name"] == n for b in out): return
        pai, piv = ESQ[n]
        if pai: poe(pai)
        out.append(osso(n, pai, piv))
    for n in nomes: poe(n)
    return out


r4 = lambda v: round(float(v), 4)


def placa(x, y, z, w, h, uv, tam, face="north", espelha=False, giro=None, pivo=None):
    """plano vertical: face north (largura em x) ou east (largura em z). (x, y, z) = base no meio"""
    u0, v0 = uv; tw, th = tam
    f = {"uv": [u0 + tw, v0], "uv_size": [-tw, th]} if espelha else {"uv": [u0, v0], "uv_size": [tw, th]}
    if face == "north": c = {"origin": [r4(x - w / 2), r4(y), r4(z)], "size": [r4(w), r4(h), 0], "uv": {"north": f}}
    elif face == "up": c = {"origin": [r4(x - w / 2), r4(y), r4(z - h / 2)], "size": [r4(w), 0, r4(h)], "uv": {"up": f}}
    else: c = {"origin": [r4(x), r4(y), r4(z - w / 2)], "size": [0, r4(h), r4(w)], "uv": {"east": f}}
    if giro: c["rotation"] = giro; c["pivot"] = pivo
    return c


def quadro_escala(i):
    um, zero = [1, 1, 1], [0, 0, 0]
    k = {"0.0": um if i == 0 else zero}
    if i: k[f"{i * DT:.2f}"] = {"pre": zero, "post": um}
    if i < N - 1: k[f"{(i + 1) * DT:.2f}"] = {"pre": um, "post": zero}
    return k


def grava_geo(nome, tw, th, ossos, vista=(7, 6)):
    idg = f"geometry.fendas.{nome}"
    G.grava(RP / f"models/entity/camadas/{nome}.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [{
        "description": {"identifier": idg, "texture_width": tw, "texture_height": th, "visible_bounds_width": vista[0], "visible_bounds_height": vista[1],
                        "visible_bounds_offset": [0, 1.5, 0]}, "bones": ossos}]})
    return idg


def grava_tex(nome, im):
    T = RP / "textures/entity/camadas"
    T.mkdir(parents=True, exist_ok=True)
    im.save(T / f"{nome}.png")
    G.grava(T / f"{nome}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": nome, "metalness_emissive_roughness": [0, 255, 255]}})
    return f"textures/entity/camadas/{nome}"


def aura_geo(chave, k):
    """o mesmo encaixe do attachable (gen_armas): rightItem > mao > arma deitada; a luz sobe pela lâmina"""
    tw, th = W * N, H
    if chave == ("punhos",):
        ossos = esqueleto("rightItem", "leftItem")
        for pai, x in (("rightArm", -6), ("leftArm", 6)):
            for q in range(N):
                piv = [x, 13, 0]
                c = [placa(x, 8, z, 8, 13, (q * W, 0), (W, H), face) for face, z in (("north", -2.4), ("north", 2.4))]
                c.append(placa(x + (-2.4 if x < 0 else 2.4), 8, 0, 8, 13, (q * W, 0), (W, H), "east"))
                ossos.append(osso(f"au_{pai[0]}{q}", pai, piv, c))
    else:
        ossos = esqueleto("rightItem")
        if chave == ("mao",): de, ate, larg, incl = -5, 9, 9, 0
        else:
            de, ate, larg = (3, 17, 9) if chave == ("padrao",) else chave
            incl = INCL
        ossos += [osso("au_mao", "rightItem", PUNHO), osso("au_arma", "au_mao", PUNHO, rot=[incl, 0, 0])]
        x, y, z = PUNHO
        for q in range(N):
            c = [placa(x, y + de, z, larg, ate - de, (q * W, 0), (W, H), "east"),       # no chato da lâmina
                 placa(x, y + de, z, larg * .75, ate - de, (q * W, 0), (W, H), "north", espelha=True)]
            ossos.append(osso(f"au_q{q}", "au_arma", PUNHO, c))
    return grava_geo(f"aura_{k}", tw, th, ossos)


def bencao_geo(nome, tam):
    fw, fh = tam
    ossos = esqueleto("root")
    if nome == "forca":            # três espadinhas em volta da cintura
        ossos.append(osso("bf_roda", "root", [0, 0, 0]))
        for q in range(N):
            ossos.append(osso(f"bf_q{q}", "bf_roda", [0, 0, 0]))
            for i in range(3):
                ossos.append(osso(f"bf_{q}_{i}", f"bf_q{q}", [0, 0, 0], [placa(0, 8 + i, -11, 5.4, 10, (q * fw, 0), tam)], rot=[0, i * 120, 0]))
    elif nome == "amparo":         # dois broquéis na altura do peito, girando ao contrário
        ossos.append(osso("ba_roda", "root", [0, 0, 0]))
        for q in range(N):
            ossos.append(osso(f"ba_q{q}", "ba_roda", [0, 0, 0]))
            for i in range(3):
                ossos.append(osso(f"ba_{q}_{i}", f"ba_q{q}", [0, 0, 0], [placa(0, 16, -11.5, 6, 7.5, (q * fw, 0), tam)], rot=[0, 40 + i * 120, 0]))
    else:                          # vigília: coroa de luz acima da cabeça (acima de orelhas e galhada curtas)
        ossos.append(osso("bv_roda", "root", [0, 35, 0]))
        for q in range(N):
            ossos.append(osso(f"bv_q{q}", "bv_roda", [0, 35, 0], [placa(0, 35, 0, 12, 12, (q * fw, 0), tam, "up")]))
            for i in range(6):
                ossos.append(osso(f"bv_{q}_{i}", f"bv_q{q}", [0, 35, 0], [placa(0, 35, -5.2, 2.4, 3.6, (N * fw + ((q + i) % N) * 8, 0), (8, 12))], rot=[0, i * 60, 0]))
    return grava_geo(f"bencao_{nome}", fw * N + (8 * N if nome == "vigilia" else 0), fh, ossos)


def lampejo_geo(nome, y, raio):
    ossos = esqueleto("root") + [osso(f"bl_{nome}", "root", [0, y, 0])]
    for q in range(N):
        c = []
        for g in (0, 90, 180, 270):
            c.append(placa(0, y - 6.5, -raio, 13, 13, (q * 24, 0), (24, 24), giro=[0, g, 0], pivo=[0, y, 0]))
        ossos.append(osso(f"bl_{nome}{q}", f"bl_{nome}", [0, y, 0], c))
    return grava_geo(f"lampejo_{nome}", 24 * N, 24, ossos)


def voo_geo(nome):
    if nome == "voo_aura":
        ossos = esqueleto("root") + [osso("va_roda", "root", [0, 0, 0])]
        for q in range(N):
            ossos.append(osso(f"va_q{q}", "va_roda", [0, 0, 0]))
            for i in range(7):
                ossos.append(osso(f"va_{q}_{i}", f"va_q{q}", [0, 0, 0], [placa(0, (2, 9, -1, 13, 6, 0, 10)[i], -9.5 - (i % 2) * 1.5, 4.5, 20, (((q + i * 2) % N) * 8, 0), (8, 48))], rot=[0, i * 360 / 7, 0]))
        return grava_geo(nome, 8 * N, 48, ossos)
    if nome == "voo_chao":
        ossos = esqueleto("root")
        for q in range(N): ossos.append(osso(f"vc_q{q}", "root", [0, 0, 0], [placa(0, -2.5, 0, 24, 24, (q * 40, 0), (40, 40), "up")]))
        return grava_geo(nome, 40 * N, 40, ossos)
    # fitas: penduradas na ponta de cada membro; no voo o corpo deita e elas ficam para trás
    longas = nome == "voo_longas"
    ossos = esqueleto("rightArm", "leftArm", "rightLeg", "leftLeg")
    for pai, x, base, comp in (("rightArm", -7.6, 14, 30 if longas else 15), ("leftArm", 7.6, 14, 30 if longas else 15),
                               ("rightLeg", -2.2, 2, 28 if longas else 13), ("leftLeg", 2.2, 2, 28 if longas else 13)):
        for q in range(N):
            c = [placa(x, base - comp, 0, 6, comp, (q * 12, 0), (12, 48), "north"), placa(x, base - comp, 0, 6, comp, (q * 12, 0), (12, 48), "east")]
            ossos.append(osso(f"{'vl' if longas else 'vf'}_{pai}{q}", pai, [x, base, 0], c))
    return grava_geo(nome, 12 * N, 48, ossos)


def asas_geo():
    """placas na ponta das penas, filhas dos MESMOS ossos das asas (gen_formas): batem junto"""
    g = json.loads((RP / "models/entity/formas/asas.geo.json").read_text())["minecraft:geometry"][0]
    by = {b["name"]: b for b in g["bones"]}
    pontas = [b for b in g["bones"] if b["name"].startswith("as3")]
    assert len(pontas) == 2, [b["name"] for b in g["bones"]]
    ossos = []
    def poe(n):
        if any(o["name"] == n for o in ossos): return
        b = by[n]
        if b.get("parent"): poe(b["parent"])
        ossos.append(osso(n, b.get("parent"), b.get("pivot", [0, 0, 0]), rot=b.get("rotation")))
    for p in pontas:
        poe(p["name"])
        cs = p["cubes"]
        esq = p["pivot"][0] > 0
        x = max(c["origin"][0] + c["size"][0] for c in cs) if esq else min(c["origin"][0] for c in cs)
        ponta = [c for c in cs if abs((c["origin"][0] + c["size"][0] if esq else c["origin"][0]) - x) < 3]
        y = sum(c["origin"][1] + c["size"][1] / 2 for c in ponta) / len(ponta); z = p["pivot"][2] + .8
        for q in range(N):
            c = [placa(x + (-1 if esq else 1), y - 8, z, 7, 14, (q * 16, 0), (16, 32), espelha=esq),
                 placa(p["pivot"][0] + (5 if esq else -5), y - 8, z, 6, 12, (((q + 3) % N) * 16, 0), (16, 32))]
            ossos.append(osso(f"vp_{p['name']}{q}", p["name"], p["pivot"], c))
    return grava_geo("asas_luz", 16 * N, 32, ossos)


def animacoes():
    q = {}
    for i in range(N):
        s = {"scale": quadro_escala(i)}
        for n in (f"au_q{i}", f"au_r{i}", f"au_l{i}", f"bf_q{i}", f"ba_q{i}", f"bv_q{i}", f"bl_forca{i}", f"bl_amparo{i}", f"bl_vigilia{i}",
                  f"va_q{i}", f"vc_q{i}", *(f"{p}_{m}{i}" for p in ("vf", "vl") for m in ("rightArm", "leftArm", "rightLeg", "leftLeg")),
                  f"vp_as3_r{i}", f"vp_as3_l{i}",
                  *(f"{p}_q{i}" for p in ("cj_pes", "cj_corpo", "cj_fora", "cj_costas", "cj_asas", "cj_coroa"))):
            q[n] = s
    gira = lambda v, fase=0: {"rotation": [0, f"{fase} + query.life_time * {v}", 0]}
    sobe = lambda amp, v: {"position": [0, f"math.sin(query.life_time * {v}) * {amp}", 0]}
    pulsa = lambda n: {"scale": f"0.55 + math.mod(query.anim_time, {CICLO}) * 1.4"}
    return {
        "animation.fendas.camada_quadros": {"loop": True, "animation_length": CICLO, "bones": q},
        "animation.fendas.camada_gira": {"loop": True, "bones": {
            "bf_roda": {**gira(75.0), **sobe(1.0, 110.0)}, "ba_roda": {**gira(-55.0), **sobe(1.2, 90.0)},
            "bv_roda": {**gira(40.0), **sobe(0.6, 140.0)}, "va_roda": gira(140.0)}},
        "animation.fendas.camada_lampejo": {"loop": True, "animation_length": CICLO, "bones": {f"bl_{n}": pulsa(n) for n in ("forca", "amparo", "vigilia")}},
    }


# ---------------- conjuração: brota dos pés e sobe com o avanço (magia/conjuracao.ts) ----------------
CONJ_FORCAS = ("barreira", "rapida", "media", "forte", "suprema")
CONJ_SEG = (.25, .4, 1.0, 1.8, 3.0)          # os tempos de magia/forcas.ts
_e = importlib.util.spec_from_file_location("mg_aura_arte", AQUI.parent.parent / "art/vfx/mg_aura_arte.py")
AA = importlib.util.module_from_spec(_e); _e.loader.exec_module(AA)


def sinais():
    """a ordem dos domínios é a do script: ela vai no número da propriedade"""
    t = (ADDON / "src/magia/sinais.ts").read_text()
    return json.loads("[" + t.split("export const SINAIS = [")[1].split("]")[0].strip().rstrip(",") + "]")


def conj_geo():
    W1, H1 = AA.ALTO[0] * N, AA.FIO[1] + AA.PE[1] + AA.ALTO[1]
    ossos = esqueleto("root")

    def roda(nome, n, raio, y, larg, alt, tam, v, fase=0, giro_q=1):
        ossos.append(osso(nome, "root", [0, 0, 0]))
        for q in range(N):
            ossos.append(osso(f"{nome}_q{q}", nome, [0, 0, 0]))
            for i in range(n):
                uv = (((q + i * giro_q) % N) * tam[0], v)
                ossos.append(osso(f"{nome}_{q}_{i}", f"{nome}_q{q}", [0, 0, 0], [placa(0, y + (i % 2) * 2 if y else 0, -raio, larg, alt, uv, tam)], rot=[0, fase + i * 360 / n, 0]))

    roda("cj_pes", 8, 8.5, 0, 7, 8, AA.PE, AA.FIO[1], giro_q=2)
    roda("cj_corpo", 6, 9.5, 1, 5.5, 22, AA.FIO, 0, giro_q=2)
    roda("cj_fora", 6, 13.5, 2, 7, 32, AA.FIO, 0, 36, giro_q=3)
    # as peças altas ficam só atrás (+z): quem olha para a frente não as vê, quem olha o mago vê o halo
    for nome, lugares in (("cj_costas", ((0, 11, 12, 24), (-13, 7, 11, 36), (13, 7, 11, 36))), ("cj_asas", ((-19, 5, 14, 54), (19, 5, 14, 54)))):
        ossos.append(osso(nome, "root", [0, 0, 0]))
        for q in range(N):
            ossos.append(osso(f"{nome}_q{q}", nome, [0, 0, 0]))
            c = [placa(x, -1, z, w, h, (((q + j * 2) % N) * AA.ALTO[0], AA.FIO[1] + AA.PE[1]), AA.ALTO) for j, (x, z, w, h) in enumerate(lugares)]
            ossos.append(osso(f"{nome}_{q}", f"{nome}_q{q}", [0, 0, 0], c))
    roda("cj_coroa", 7, 10, 0, 6, 9, AA.PE, AA.FIO[1], giro_q=1)
    for b in ossos:                              # a coroa fica acima da cabeça
        if b["name"].startswith("cj_coroa_") and b.get("cubes"):
            for c in b["cubes"]: c["origin"][1] = 34
    return grava_geo("conj_aura", W1, H1, ossos)


def conj_anims():
    """um estado por força; entrar no estado zera o relógio, então o crescimento começa junto com a conjuração"""
    estados = {"nada": {"transitions": [{f: f"variable.fendas_cj_f == {i}"} for i, f in enumerate(CONJ_FORCAS)]}}
    anims = {}
    for i, (f, seg) in enumerate(zip(CONJ_FORCAS, CONJ_SEG)):
        estados[f] = {"animations": [f"fendas_luz_conj_{f}"], "transitions": [{"nada": f"variable.fendas_cj_f != {i}"}]}

        def cresce(de, ate, xz=.7, alvo=1.0):
            """sobe de `de` a `ate` (fração do tempo) e fica"""
            k = {"0.0": [xz, 0 if de else .25, xz]}
            if de: k[f"{seg * de:.3f}"] = [xz, 0, xz]
            k[f"{seg * ate:.3f}"] = [alvo, 1, alvo]
            return {"scale": k}
        bones = {"cj_pes": cresce(0, .3), "cj_corpo": cresce(.05, .85), "cj_fora": cresce(.3, 1.0),
                 "cj_costas": cresce(.35, 1.0), "cj_asas": cresce(.5, 1.0), "cj_coroa": cresce(.65, .9, .4)}
        anims[f"animation.fendas.conj_aura_{f}"] = {"loop": "hold_on_last_frame", "animation_length": seg, "bones": bones}
    anims["animation.fendas.conj_aura_gira"] = {"loop": True, "bones": {"cj_pes": {"rotation": [0, "query.life_time * -60", 0]},
                                                "cj_corpo": {"rotation": [0, "query.life_time * 150", 0]}, "cj_fora": {"rotation": [0, "query.life_time * -95", 0]},
                                                "cj_coroa": {"rotation": [0, "query.life_time * 80", 0]}}}
    return {"controller.animation.fendas.conj_aura": {"initial_state": "nada", "states": estados}}, anims


# ---------------- magias contínuas: o jorro sai do corpo e segue o olhar no próprio aparelho (magia/continuas.ts) ----------------
JORROS = ("mg_rajada", "mg_jato_gelo", "mg_feixe_raio", "mg_mare")   # a ordem é a de JORROS em magia/continuas.ts
JORRO_COMP = 96
UNID = 16 / .9375                            # o jogador é desenhado em 0,9375: px do modelo por bloco
JORRO_Y, JORRO_Z = 1.07 * UNID, .9 * UNID    # a mesma boca do script: abaixo dos olhos e à frente


def jorro_geo(nome):
    """as placas da arte original (V.EFEITOS), com o pé na boca do cajado"""
    E = V.EFEITOS[nome]
    base = [0, JORRO_Y + JORRO_Z, 0]
    ossos = esqueleto("root") + [osso("jr_raiz", "root", [0, JORRO_Y, 0]), osso("jr_deita", "jr_raiz", [0, JORRO_Y, 0], rot=[90, 0, 0]),
                                 osso("jr_estica", "jr_deita", base)]
    tw, th = E["tam"]
    for i, b in enumerate(b for b in E["bones"] if b.get("cubes")):
        larg = b["cubes"][0]["size"][0] * UNID / 16
        c = {"origin": [r4(-larg / 2), r4(base[1]), 0], "size": [r4(larg), JORRO_COMP, 0], "uv": {"north": {"uv": [0, 0], "uv_size": [tw, th]}}}
        ossos.append(osso(f"jr_p{i}", "jr_estica", base, [c], rot=b["rotation"]))
    return grava_geo(f"jorro_{nome}", tw, th, ossos, (34, 34))


def jorro_anim(P):
    """1 a 4 = segue o olhar do aparelho; 5 a 8 = direção dita pelo script (alvo preso ou mira travada)"""
    dita = f"{P('jorro')} > 4"
    abre = "math.min(1.0, 0.2 + variable.fendas_jr * 4.0)"
    return {"loop": True, "bones": {
        "jr_raiz": {"rotation": [0, f"{dita} ? {P('jorro_y')} - query.body_y_rotation : query.target_y_rotation", 0]},
        "jr_deita": {"rotation": [f"{dita} ? {P('jorro_x')} : query.target_x_rotation", 0, 0]},
        "jr_estica": {"scale": [abre, f"{P('jorro_longe')} * {UNID / JORRO_COMP:.5f} * {abre}", abre]}}}


# ================================================================ jogador
PREFIXOS = ("fendas_luz_", "controller.render.fendas_luz_")


def main():
    ep = RP / "entity/player.entity.json"
    ent = json.loads(ep.read_text()); D = ent["minecraft:client_entity"]["description"]
    for k in ("geometry", "textures", "animations"):
        D[k] = {n: v for n, v in D[k].items() if not n.startswith(PREFIXOS[0])}
    D["render_controllers"] = [r for r in D["render_controllers"] if not (next(iter(r)) if isinstance(r, dict) else r).startswith(PREFIXOS[1])]
    D["scripts"]["animate"] = [a for a in D["scripts"]["animate"] if not (isinstance(a, dict) and next(iter(a)).startswith(PREFIXOS[0]))]
    D["materials"]["fendas_luz"] = "entity_emissive_alpha"
    rcs, lista = {}, []
    P = lambda n: f"query.property('fendas:{n}')"
    VE = f"!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && !query.is_invisible && query.is_alive"
    COM_ARMA = f"({P('forma')} == 0 || {P('forma')} == 2 || {P('forma')} == 4)"   # nas outras formas não há arma na mão

    def geo(nome, idg):
        D["geometry"][f"fendas_luz_{nome}"] = idg
        return f"Geometry.fendas_luz_{nome}"

    def tex(nome, im):
        D["textures"][f"fendas_luz_{nome}"] = grava_tex(nome, im)
        return f"Texture.fendas_luz_{nome}"

    def desenha(nome, g, t, cond, arrays=None):
        rc = f"controller.render.fendas_luz_{nome}"
        rcs[rc] = {**({"arrays": arrays} if arrays else {}), "geometry": g, "materials": [{"*": "Material.fendas_luz"}], "textures": [t], "ignore_lighting": True}
        lista.append({rc: f"{VE} && {cond}"})

    # ---- aura da arma: propriedade = 1 + estilo * classes + classe
    C = classes(); NC = len(C)
    geos = [geo(f"aura_{k}", aura_geo(chave, k)) for k, (chave, _) in enumerate(C)]
    texs = [tex(f"aura_{e}", folha([lamina(e, f) for f in range(N)])) for e in ESTILOS]
    v = f"math.max(0, {P('aura_arma')} - 1)"
    cls = f"math.mod({v}, {NC})"
    so = []
    for k, (chave, itens) in enumerate(C):
        # conferir o item no próprio aparelho faz a luz sumir no mesmo instante da troca, sem esperar o servidor
        if chave == ("padrao",): so.append(f"({cls} == {k} && query.get_equipped_item_name('main_hand') != '')")
        else: so.append(f"({cls} == {k} && query.is_item_name_any('slot.weapon.mainhand', 0, {', '.join(repr(i) for i in itens)}))")
    desenha("aura", f"Array.g[{cls}]", f"Array.t[math.floor({v} / {NC})]", f"{COM_ARMA} && {P('aura_arma')} > 0 && ({' || '.join(so)})",
            {"geometries": {"Array.g": geos}, "textures": {"Array.t": texs}})

    # ---- bênçãos
    bit = lambda prop, b: f"math.mod(math.floor({P(prop)} / {b}), 2) >= 1"
    PALB = {"forca": V.h("ffffff fff0b0 ffab5e e8604c a12f45 3d1430"), "amparo": V.h("ffffff f4f8ff cfe0f5 d8c894 8f7f5e 3b3444"), "vigilia": V.OURO}
    for b, nome, q, tam, y, raio in ((1, "forca", espadinha, (14, 26), 16, 11), (2, "amparo", broquel, (16, 20), 19, 12), (4, "vigilia", aro, (32, 32), 27, 9)):
        im = folha([q(f) for f in range(N)])
        if nome == "vigilia":
            d = folha([raiozinho(f) for f in range(N)])
            junto = Image.new("RGBA", (im.width + d.width, im.height)); junto.paste(im, (0, 0)); junto.paste(d, (im.width, 0)); im = junto
        desenha(f"bencao_{nome}", geo(f"bencao_{nome}", bencao_geo(nome, tam)), tex(f"bencao_{nome}", im), bit("bencao", b))
        desenha(f"lampejo_{nome}", geo(f"lampejo_{nome}", lampejo_geo(nome, y, raio)), tex(f"lampejo_{nome}", folha([estouro(f, PALB[nome]) for f in range(N)])), bit("bencao_age", b))

    # ---- voo
    fitas = tex("voo_fita", folha([fita(f) for f in range(N)]))
    desenha("voo_aura", geo("voo_aura", voo_geo("voo_aura")), tex("voo_veu", folha([veu(f) for f in range(N)])), f"{P('voo')} > 0")
    desenha("voo_fitas", geo("voo_curtas", voo_geo("voo_curtas")), fitas, f"{P('voo')} > 0 && {P('voo')} < 3")
    desenha("voo_longas", geo("voo_longas", voo_geo("voo_longas")), fitas, f"{P('voo')} == 3")
    desenha("voo_chao", geo("voo_chao", voo_geo("voo_chao")), tex("voo_circulo", folha([circulo(f) for f in range(N)])), f"{P('voo')} == 1")
    # as asas do Mudapele não usam a propriedade do voo mágico: basta estar na forma e no ar
    desenha("asas", geo("asas", asas_geo()), tex("asas_luz", folha([pluma(f) for f in range(N)])), f"{P('forma')} == 2 && !query.is_on_ground && !query.is_in_water && !query.is_riding")

    # ---- conjuração: propriedade = 1 + domínio * 5 + força
    DOM = sinais()
    cj = f"math.max(0, {P('conj')} - 1)"
    ct = [tex(f"conj_{d}", AA.folha(V, d)) for d in DOM]
    desenha("conj", geo("conj", conj_geo()), f"Array.t[math.floor({cj} / 5)]", f"{P('conj')} > 0", {"textures": {"Array.t": ct}})
    # ---- contínuas
    for n in JORROS:
        q = len(V.EFEITOS[n]["quadros"]); assert q == 8, (n, q)
        for k in range(q): D["textures"][f"fendas_luz_{n}_{k}"] = f"textures/entity/vfx/{n}_{k}"
    jr = f"math.mod(math.max(0, {P('jorro')} - 1), 4)"
    desenha("jorro", f"Array.g[{jr}]", f"Array.t[{jr} * 8 + math.mod(math.floor(query.life_time * 16), 8)]", f"{P('jorro')} > 0",
            {"geometries": {"Array.g": [geo(f"jorro_{n}", jorro_geo(n)) for n in JORROS]},
             "textures": {"Array.t": [f"Texture.fendas_luz_{n}_{k}" for n in JORROS for k in range(8)]}})
    # cada força mostra as suas peças
    rcs["controller.render.fendas_luz_conj"]["part_visibility"] = [
        {"*": True}, {"cj_fora*": f"math.mod({cj}, 5) >= 2"}, {"cj_costas*": f"math.mod({cj}, 5) >= 3"},
        {"cj_asas*": f"math.mod({cj}, 5) == 4"}, {"cj_coroa*": f"math.mod({cj}, 5) == 4"}]
    D["scripts"].setdefault("pre_animation", [])
    D["scripts"]["pre_animation"] = [x for x in D["scripts"]["pre_animation"] if "variable.fendas_cj_f" not in x and "variable.fendas_jr" not in x]
    D["scripts"]["pre_animation"].append(f"variable.fendas_cj_f = {P('conj')} > 0 ? math.mod({P('conj')} - 1, 5) : -1;")
    # há quanto tempo o jorro está aberto: ele cresce ao nascer
    D["scripts"]["pre_animation"].append(f"variable.fendas_jr = {P('jorro')} > 0 ? (variable.fendas_jr ?? 0.0) + query.delta_time : 0.0;")
    ctl, canim = conj_anims()
    canim["animation.fendas.camada_jorro"] = jorro_anim(P)
    G.grava(RP / "animation_controllers/fendas_conj.ac.json", {"format_version": "1.10.0", "animation_controllers": ctl})

    G.grava(RP / "render_controllers/fendas_camadas.rc.json", {"format_version": "1.10.0", "render_controllers": rcs})
    G.grava(RP / "animations/fendas_camadas.animation.json", {"format_version": "1.8.0", "animations": {**animacoes(), **canim}})
    D["render_controllers"] += lista
    algo = f"({P('aura_arma')} > 0 || {P('bencao')} > 0 || {P('bencao_age')} > 0 || {P('voo')} > 0 || {P('forma')} == 2 || {P('conj')} > 0)"
    for nome, cond in (("quadros", f"!variable.is_first_person && {algo}"), ("gira", f"!variable.is_first_person && ({P('bencao')} > 0 || {P('voo')} > 0)"),
                       ("lampejo", f"!variable.is_first_person && {P('bencao_age')} > 0")):
        D["animations"][f"fendas_luz_{nome}"] = f"animation.fendas.camada_{nome}"
        D["scripts"]["animate"].append({f"fendas_luz_{nome}": cond})
    D["animations"]["fendas_luz_jorro"] = "animation.fendas.camada_jorro"
    D["scripts"]["animate"].append({"fendas_luz_jorro": f"!variable.is_first_person && {P('jorro')} > 0"})
    for f in CONJ_FORCAS:
        D["animations"][f"fendas_luz_conj_{f}"] = f"animation.fendas.conj_aura_{f}"
    D["animations"]["fendas_luz_conj_gira"] = "animation.fendas.conj_aura_gira"
    D["animations"]["fendas_luz_conj_ctl"] = "controller.animation.fendas.conj_aura"
    D["scripts"]["animate"].append({"fendas_luz_conj_ctl": "!variable.is_first_person"})
    D["scripts"]["animate"].append({"fendas_luz_conj_gira": f"!variable.is_first_person && {P('conj')} > 0"})
    ep.write_text(json.dumps(ent, indent=1))

    j = lambda x: json.dumps(x)
    (ADDON / "src/core/aura_dados.ts").write_text(
        "// Gerado por scripts/gen_aura.py. Não editar.\n"
        f"export const AURA_ESTILOS: readonly string[] = {j(ESTILOS)};\n"
        f"export const AURA_CLASSES = {NC};\n"
        f"export const AURA_PADRAO = {NC - 1};\n"
        f"export const AURA_ITENS: Record<string, number> = {j({i: k for k, (_, l) in enumerate(C) for i in l})};\n")
    print("camadas:", NC, "comprimentos de arma,", len(ESTILOS), "estilos,", len(rcs), "desenhos")


if __name__ == "__main__":
    main()
