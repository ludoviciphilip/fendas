#!/usr/bin/env python3
"""Pixel art de alta qualidade para os itens especiais do Fendas.
Roda DEPOIS de gen_assets.py (que gera placeholders básicos) e SOBRESCREVE
addon/RP/textures/items/<nome>.png com arte pintada pixel-a-pixel (16x16,
fundo transparente, contorno automático, rampas de sombra, orientação
diagonal cabo<->cabeça igual às ferramentas vanilla).
Rodar: /usr/bin/python3 scripts/art_items.py   (idempotente).
"""
from pathlib import Path
from PIL import Image

import os

ROOT = Path(__file__).resolve().parent.parent
RP = ROOT / "RP"
_DEFAULT_ITEMS = RP / "textures" / "items"
# Pode ser sobrescrito por variável de ambiente ou argumento de linha de comando
# (ex.: para renderizar iterações em uma pasta de scratch sem tocar no addon/RP
# usado pelos servidores ao vivo).
ITEMS = Path(os.environ.get("ART_ITEMS_OUTDIR", str(_DEFAULT_ITEMS)))

W, H = 16, 16
OUTLINE = (14, 11, 18, 255)


def canvas():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def px(img, x, y, color):
    if 0 <= x < W and 0 <= y < H:
        img.putpixel((x, y), color)


def px_many(img, coords, color):
    for (x, y) in coords:
        px(img, x, y, color)


def auto_outline(img, color=OUTLINE):
    """Adiciona 1px de contorno escuro ao redor da silhueta (4-vizinhos)."""
    base = img.copy()
    for y in range(H):
        for x in range(W):
            if base.getpixel((x, y))[3] != 0:
                continue
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= nx < W and 0 <= ny < H and base.getpixel((nx, ny))[3] != 0:
                    px(img, x, y, color)
                    break


def save(name, img):
    ITEMS.mkdir(parents=True, exist_ok=True)
    p = ITEMS / f"{name}.png"
    img.save(p)
    print("salvo", p)


# ------------------------------------------------------------- cabos ----
def shaft(img, x0, y0, steps, light, mid, dark):
    """Cabo diagonal 2px (canto inferior-esquerdo -> superior-direito)."""
    for i in range(steps):
        x, y = x0 + i, y0 - i
        left = dark if i % 3 == 2 else mid
        px(img, x, y, left)
        px(img, x + 1, y, light)


WOOD = ((168, 110, 58, 255), (120, 78, 40, 255), (80, 50, 25, 255))
WOOD_DARK = ((100, 72, 60, 255), (64, 45, 38, 255), (40, 27, 22, 255))
WOOD_PALE = ((225, 215, 198, 255), (196, 182, 158, 255), (152, 138, 112, 255))
STEEL = ((212, 217, 224, 255), (152, 160, 170, 255), (96, 101, 112, 255))
GOLD = ((255, 232, 140, 255), (214, 170, 60, 255), (150, 110, 30, 255))
SILVER = ((236, 239, 246, 255), (190, 196, 206, 255), (130, 138, 150, 255))


# ============================================================ CAJADOS ===
def cajado_aprendiz(img):
    shaft(img, 1, 14, 8, *WOOD)
    # entalhes espiralados sutis no cabo (madeira trabalhada, não mais "liso")
    px_many(img, [(3, 11), (5, 9)], WOOD_DARK[2])
    # presilha de latão dupla (mais ornamentada que antes)
    px_many(img, [(6, 8), (7, 8)], GOLD[2])
    px_many(img, [(6, 7), (7, 7), (8, 7)], GOLD[1])
    px_many(img, [(7, 6), (8, 6)], GOLD[0])
    px(img, 9, 7, GOLD[1])
    # pequenas garras douradas segurando a gema (estilo joia)
    px_many(img, [(7, 5), (10, 5)], GOLD[1])
    px_many(img, [(7, 4), (10, 4)], GOLD[0])
    # gema violeta facetada (maior e mais rica que a anterior)
    gd, gm, gl, gh = (54, 16, 92, 255), (112, 54, 190, 255), (182, 138, 240, 255), (238, 218, 255, 255)
    px_many(img, [(8, 1), (9, 1)], gd)
    px_many(img, [(7, 2), (10, 2)], gd)
    px_many(img, [(8, 2), (9, 2)], gm)
    px_many(img, [(6, 3), (11, 3)], gd)
    px_many(img, [(7, 3), (10, 3)], gm)
    px_many(img, [(8, 3), (9, 3)], gl)
    px_many(img, [(7, 4), (8, 4), (9, 4), (10, 4)], gm)
    px(img, 8, 4, gl)
    px_many(img, [(7, 5), (10, 5)], gd)
    px_many(img, [(8, 5), (9, 5)], gm)
    px(img, 8, 1, gh)
    px(img, 8, 2, gh)
    # leve brilho mágico ao redor da gema
    px_many(img, [(5, 2), (12, 3), (6, 5)], (200, 170, 255, 130))


def cajado_erudito(img):
    shaft(img, 1, 14, 8, *WOOD_DARK)
    # presilha prateada ornamentada
    px_many(img, [(6, 7), (7, 7), (8, 7), (9, 7)], SILVER[1])
    px_many(img, [(7, 6), (8, 6)], SILVER[0])
    # safira hexagonal facetada
    sd, sm, sl, sh = (18, 36, 100, 255), (36, 88, 196, 255), (114, 168, 238, 255), (222, 236, 255, 255)
    px_many(img, [(9, 1), (10, 1)], sd)
    px_many(img, [(8, 2), (11, 2)], sd)
    px_many(img, [(9, 2), (10, 2)], sm)
    px_many(img, [(7, 3), (12, 3)], sd)
    px_many(img, [(8, 3), (11, 3)], sm)
    px(img, 9, 3, sl)
    px(img, 10, 3, sm)
    px_many(img, [(8, 4), (11, 4)], sd)
    px_many(img, [(9, 4), (10, 4)], sm)
    px(img, 9, 1, sh)
    # pequena fita vermelha (marcador de livro) pendurada
    px_many(img, [(6, 8), (6, 9), (5, 10)], (150, 30, 40, 255))
    px(img, 5, 11, (110, 20, 30, 255))


def cajado_tormenta(img):
    # cabo com faixas de metal sobre madeira escura
    shaft(img, 1, 14, 7, *WOOD_DARK)
    px_many(img, [(4, 9), (5, 9)], STEEL[1])
    px_many(img, [(6, 8), (7, 8)], STEEL[1])
    # cristal ciano irregular com rachadura relâmpago
    cd, cm, cl, ch = (8, 88, 108, 255), (36, 168, 198, 255), (138, 228, 244, 255), (232, 255, 255, 255)
    shape_dark = [(9, 1), (7, 3), (12, 4), (8, 7), (6, 5)]
    px_many(img, shape_dark, cd)
    px_many(img, [(9, 2), (8, 3), (10, 3), (11, 4), (7, 5), (9, 6)], cm)
    px_many(img, [(9, 3), (9, 4), (10, 4)], cl)
    # fenda de raio (ziguezague branco) atravessando o cristal
    px_many(img, [(9, 2), (8, 4), (10, 5)], ch)
    # faíscas ao redor
    px_many(img, [(5, 2), (13, 3), (6, 6)], ch)


def cajado_ventania(img):
    # cabo claro quase marfim, lendário, com fitas de vento
    shaft(img, 1, 14, 8, *WOOD_PALE)
    wind = (150, 220, 235, 255)
    px_many(img, [(3, 11), (5, 9), (6, 7)], wind)
    # presilha dourada (lendário)
    px_many(img, [(6, 7), (7, 7), (8, 7)], GOLD[1])
    px_many(img, [(7, 6), (8, 6)], GOLD[0])
    # penas brancas/ciano em redemoinho no topo
    fd, fm, fl = (150, 200, 210, 255), (205, 236, 240, 255), (248, 253, 254, 255)
    # pena 1 (direita, maior)
    px_many(img, [(11, 1), (12, 2), (11, 3), (10, 4)], fm)
    px_many(img, [(12, 1), (12, 2)], fl)
    px(img, 13, 2, fd)
    # pena 2 (centro, para cima)
    px_many(img, [(9, 0), (9, 1), (9, 2)], fl)
    px(img, 9, 3, fm)
    # pena 3 (esquerda, curva)
    px_many(img, [(6, 2), (7, 1), (8, 2)], fm)
    px(img, 7, 0, fl)
    # pequenos redemoinhos de vento (brancos) em volta
    px_many(img, [(5, 3), (13, 5), (6, 0)], (255, 255, 255, 220))


# ============================================================== SELOS ===
def _seal_base(img, rim_light, rim_mid, rim_dark, core):
    # anel externo dourado/metal
    outer = [(6, 1), (9, 1), (4, 2), (11, 2), (3, 3), (12, 3), (2, 4), (13, 4),
             (2, 5), (13, 5), (2, 10), (13, 10), (2, 11), (13, 11),
             (3, 12), (12, 12), (4, 13), (11, 13), (6, 14), (9, 14)]
    for i in range(6, 14):
        px(img, i, 1 if i in (6, 9) else 1, rim_mid)
    px_many(img, [(2, y) for y in range(5, 11)], rim_mid)
    px_many(img, [(13, y) for y in range(5, 11)], rim_dark)
    px_many(img, [(3, 3), (3, 12)], rim_mid)
    px_many(img, [(12, 3), (12, 12)], rim_dark)
    px_many(img, [(4, 2), (4, 13)], rim_mid)
    px_many(img, [(11, 2), (11, 13)], rim_dark)
    px_many(img, [(6, 1), (7, 1), (8, 1), (9, 1)], rim_light)
    px_many(img, [(6, 14), (7, 14), (8, 14), (9, 14)], rim_dark)
    px_many(img, [(5, 2), (10, 2)], rim_light)
    px_many(img, [(5, 13), (10, 13)], rim_dark)
    # arredonda cantos
    for (x, y) in [(2, 4), (13, 4), (2, 11), (13, 11), (3, 3), (12, 3), (3, 12), (12, 12),
                   (4, 2), (11, 2), (4, 13), (11, 13), (6, 1), (9, 1), (6, 14), (9, 14)]:
        pass
    # núcleo interno (pergaminho/couro)
    for y in range(4, 12):
        for x in range(4, 12):
            if 5 <= x <= 10 and 4 <= y <= 11:
                px(img, x, y, core)
    for x in range(5, 11):
        px(img, x, 4, rim_dark)
        px(img, x, 11, rim_dark)
    px_many(img, [(4, y) for y in range(5, 11)], rim_dark)
    px_many(img, [(11, y) for y in range(5, 11)], rim_dark)
    # cordão pendurado no topo
    px_many(img, [(7, 0), (8, 0)], (90, 65, 40, 255))


def selo_sagrado(img):
    """Selo Sagrado: selo redondo dourado premium com disco marfim, cruz solar
    nítida e cordão trançado — redesenhado para visual mais nobre."""
    cx, cy = 7.5, 7.5
    gold_d, gold_m, gold_l, gold_h = GOLD[2], GOLD[1], GOLD[0], (255, 248, 200, 255)
    cream_d, cream_m, cream_l = (214, 196, 158, 255), (236, 222, 188, 255), (250, 242, 220, 255)
    for y in range(16):
        for x in range(16):
            dx, dy = x - cx, y - cy
            r = (dx * dx + dy * dy) ** 0.5
            if r <= 6.3:
                if r <= 4.6:
                    c = cream_l if dy < -1.2 else (cream_d if dy > 1.8 else cream_m)
                else:
                    c = gold_l if dy < -1.2 else (gold_d if dy > 1.8 else gold_m)
                px(img, x, y, c)
    # cravos dourados de destaque no aro
    px_many(img, [(7, 2), (8, 2)], gold_h)
    px_many(img, [(7, 13), (8, 13)], gold_d)
    px(img, 2, 7, gold_h)
    px(img, 13, 8, gold_d)
    # cruz solar bem grande e nítida no centro, cor escura p/ contraste com marfim
    cross = (90, 56, 18, 255)
    cross_l = (140, 92, 36, 255)
    px_many(img, [(7, 5), (8, 5), (7, 6), (8, 6), (7, 7), (8, 7), (7, 8), (8, 8), (7, 9), (8, 9), (7, 10), (8, 10)], cross)
    px_many(img, [(5, 7), (6, 7), (5, 8), (6, 8), (9, 7), (10, 7), (9, 8), (10, 8)], cross)
    px(img, 7, 5, cross_l)
    px(img, 5, 7, cross_l)
    px_many(img, [(7, 7), (8, 7)], (255, 248, 210, 255))
    # raios do sol irradiando da cruz
    sun = (255, 236, 150, 255)
    px_many(img, [(7, 3), (8, 3), (7, 12), (8, 12), (3, 7), (3, 8), (12, 7), (12, 8)], sun)
    px_many(img, [(5, 5), (10, 5), (5, 10), (10, 10)], sun)
    # argola / cordão trançado pendurado no topo
    px_many(img, [(6, 0), (9, 0)], (150, 115, 55, 255))
    px_many(img, [(7, 0), (8, 0)], (110, 78, 36, 255))


def selo_aurora(img):
    _seal_base(img, (255, 210, 120, 255), (235, 140, 35, 255), (150, 70, 10, 255), (120, 55, 15, 255))
    ray_l = (255, 220, 120, 255)
    ray_m = (255, 160, 50, 255)
    px_many(img, [(7, 5), (8, 5), (7, 6), (8, 6), (7, 9), (8, 9), (7, 10), (8, 10)], ray_m)
    px_many(img, [(5, 7), (5, 8), (6, 7), (6, 8), (9, 7), (9, 8), (10, 7), (10, 8)], ray_m)
    px_many(img, [(7, 7), (8, 7), (7, 8), (8, 8)], (255, 240, 200, 255))
    px_many(img, [(6, 6), (9, 6), (6, 9), (9, 9)], ray_l)


def selo_eclipse(img):
    _seal_base(img, (120, 90, 170, 255), (45, 32, 65, 255), (16, 10, 22, 255), (18, 12, 24, 255))
    gold = (214, 170, 60, 255)
    gold_l = (255, 220, 140, 255)
    # anel dourado do eclipse (crescente, luz vindo da esquerda)
    ring = [(6, 5), (7, 5), (8, 5), (9, 5), (5, 6), (10, 6), (5, 7), (5, 8),
            (5, 9), (10, 9), (6, 10), (7, 10), (8, 10), (9, 10)]
    px_many(img, ring, gold)
    px_many(img, [(6, 5), (5, 6), (5, 7)], gold_l)
    # disco escuro cobrindo quase tudo (eclipse)
    px_many(img, [(x, y) for x in range(7, 10) for y in range(6, 10)], (10, 7, 16, 255))
    # pequena gema violeta no centro
    px_many(img, [(8, 7), (8, 8)], (120, 70, 180, 255))


# ========================================================= PERGAMINHO ===
def pergaminho(img):
    rod_d, rod_m, rod_l = (90, 60, 30, 255), (140, 96, 50, 255), (190, 142, 80, 255)
    for x in range(2, 14):
        px(img, x, 2, rod_m)
        px(img, x, 13, rod_m)
    px_many(img, [(x, 1) for x in range(2, 14)], rod_l)
    px_many(img, [(x, 3) for x in range(2, 14)], rod_d)
    px_many(img, [(x, 12) for x in range(2, 14)], rod_l)
    px_many(img, [(x, 14) for x in range(2, 14)], rod_d)
    # pontas dos cilindros
    px_many(img, [(1, 1), (1, 2), (14, 1), (14, 2)], rod_d)
    px_many(img, [(1, 12), (1, 13), (14, 12), (14, 13)], rod_d)
    # papel
    paper_l, paper_m, paper_d = (245, 230, 196, 255), (224, 204, 162, 255), (196, 172, 124, 255)
    for y in range(4, 12):
        for x in range(3, 13):
            px(img, x, y, paper_m)
    for x in range(3, 13):
        px(img, x, 4, paper_l)
        px(img, x, 11, paper_d)
    px_many(img, [(3, y) for y in range(4, 12)], paper_d)
    px_many(img, [(12, y) for y in range(4, 12)], paper_d)
    # runas arcanas (tinta escura)
    ink = (76, 54, 42, 255)
    rune = (90, 60, 140, 255)
    px_many(img, [(5, 6), (6, 6), (7, 6)], ink)
    px_many(img, [(5, 8), (6, 8)], rune)
    px(img, 8, 8, rune)
    px_many(img, [(5, 9), (6, 9), (7, 9), (8, 9), (9, 9)], ink)
    # selo de cera vermelho com fita
    wax_d, wax_l = (120, 20, 25, 255), (180, 45, 50, 255)
    px_many(img, [(9, 6), (10, 6), (9, 7), (10, 7)], wax_d)
    px(img, 9, 6, wax_l)
    px(img, 10, 7, (90, 10, 16, 255))


# ======================================================= PEDRA MEMORIA ===
def pedra_memoria(img):
    sd, sm, sl = (34, 32, 38, 255), (58, 56, 64, 255), (88, 86, 96, 255)
    rock = [(5, 3), (9, 2), (12, 4), (13, 8), (11, 12), (7, 13), (4, 11), (3, 7)]
    # preenche corpo de pedra irregular (octógono aproximado)
    fill = [(x, y) for x in range(4, 13) for y in range(3, 13)]
    for (x, y) in fill:
        if (x - 8) ** 2 / 25 + (y - 8) ** 2 / 25 <= 1:
            px(img, x, y, sm)
    # facetas - lado escuro (baixo-direita) e claro (cima-esquerda)
    for (x, y) in fill:
        if (x - 8) ** 2 / 25 + (y - 8) ** 2 / 25 <= 1:
            if x < 7 and y < 7:
                px(img, x, y, sl)
            if x > 9 and y > 9:
                px(img, x, y, sd)
    # cristal azul brilhante embutido no centro
    gd, gm, gl, gh = (20, 70, 140, 255), (55, 140, 225, 255), (140, 205, 255, 255), (225, 245, 255, 255)
    px_many(img, [(8, 5), (7, 7), (9, 8), (8, 10)], gd)
    px_many(img, [(8, 6), (8, 7), (8, 8), (8, 9)], gm)
    px(img, 8, 7, gl)
    px(img, 8, 6, gh)
    # fendas que brilham levemente saindo do cristal
    px_many(img, [(6, 6), (10, 9), (6, 10)], (90, 170, 230, 160))


# ========================================================= CINZA GUERRA ===
def cinza_guerra(img):
    jar_d, jar_m, jar_l = (60, 56, 52, 255), (92, 86, 78, 255), (124, 116, 104, 255)
    # pequena urna de cerâmica
    px_many(img, [(6, 12), (7, 12), (8, 12), (9, 12)], jar_d)
    for y in range(9, 12):
        for x in range(5, 11):
            px(img, x, y, jar_m)
    px_many(img, [(5, y) for y in range(9, 12)], jar_d)
    px_many(img, [(10, y) for y in range(9, 12)], jar_d)
    px_many(img, [(6, 9), (7, 9), (8, 9), (9, 9)], jar_l)
    px_many(img, [(4, 13), (11, 13)], jar_d)
    px_many(img, [(5, 13), (6, 13), (7, 13), (8, 13), (9, 13), (10, 13)], jar_d)
    # monte de cinzas saindo da urna
    ash_d, ash_m, ash_l = (70, 68, 65, 255), (112, 108, 102, 255), (150, 146, 138, 255)
    px_many(img, [(5, 8), (6, 7), (7, 7), (8, 7), (9, 8), (10, 8), (6, 8), (9, 7)], ash_m)
    px_many(img, [(7, 6), (8, 6)], ash_l)
    px_many(img, [(5, 9), (10, 9)], ash_d)
    # sigilo de brasa brilhando embutido na superfície das cinzas (sem ultrapassar a silhueta)
    ember_d, ember_m, ember_l = (150, 50, 10, 255), (230, 110, 25, 255), (255, 190, 70, 255)
    px_many(img, [(7, 7), (8, 7)], ember_m)
    px(img, 7, 6, ember_l)
    px(img, 8, 6, ember_m)
    px_many(img, [(7, 8), (8, 8)], ember_d)


# ============================================================= ARMAS ===
def celeste_sword(img):
    # cabo (couro marrom) e pomo
    hd, hm = (70, 45, 25, 255), (95, 64, 35, 255)
    px_many(img, [(1, 14), (2, 15)], hd)
    px_many(img, [(2, 13), (3, 14)], hm)
    px_many(img, [(3, 12), (4, 13)], hm)
    px(img, 1, 15, (50, 32, 18, 255))
    # guarda dourada
    gd, gl = GOLD[1], GOLD[0]
    px_many(img, [(4, 11), (5, 12)], gl)
    px_many(img, [(3, 10), (6, 13)], gd)
    px_many(img, [(2, 11), (5, 10), (6, 11), (3, 12)], gd)
    # lamina azul-celeste diagonal
    bd, bm, bl, bh = (70, 130, 200, 255), (130, 185, 232, 255), (196, 226, 248, 255), (255, 255, 255, 255)
    blade = [(5, 9), (6, 8), (7, 7), (8, 6), (9, 5), (10, 4), (11, 3), (12, 2), (13, 1), (14, 0)]
    for (x, y) in blade:
        px(img, x, y, bm)
        px(img, x + 1, y, bl)
    for (x, y) in blade[::2]:
        px(img, x, y, bd)
    px_many(img, [(13, 1), (14, 0)], bh)


def runic_axe(img):
    # cabo de madeira diagonal
    shaft(img, 1, 14, 7, *WOOD)
    # cabeça de machado (aço) em cunha nítida: costas retas, fio curvo
    sd, sm, sl = STEEL[2], STEEL[1], STEEL[0]
    rows = {0: (12, 13), 1: (11, 14), 2: (10, 14), 3: (9, 13), 4: (8, 11), 5: (7, 10), 6: (7, 8)}
    for y, (x0, x1) in rows.items():
        for x in range(x0, x1 + 1):
            px(img, x, y, sm)
    # costas retas do machado (lado reto, luz vindo de cima-esquerda)
    px_many(img, [(12, 0), (11, 1), (10, 2), (9, 3), (8, 4)], sl)
    # fio da lâmina curvo (lado de corte, escuro + fio brilhante na borda)
    px_many(img, [(13, 1), (14, 2), (13, 3), (12, 4), (10, 5), (8, 6)], sd)
    px_many(img, [(14, 2), (13, 3)], (245, 248, 252, 255))
    # runas cianas finas gravadas na face (não circular, evita parecer "olho")
    rune = (90, 230, 255, 255)
    rune_d = (30, 120, 150, 255)
    px_many(img, [(10, 3), (11, 3)], rune_d)
    px(img, 10, 3, rune)
    px(img, 9, 4, rune)


def gale_spear(img):
    # cabo longo e fino
    shaft(img, 1, 15, 10, WOOD_PALE[0], WOOD_PALE[1], WOOD_PALE[2])
    # ponta prateada alongada, alinhada com o cabo
    sd, sm, sl, sh = SILVER[2], SILVER[1], SILVER[0], (255, 255, 255, 255)
    blade = [(9, 6), (10, 5), (11, 4), (12, 3), (13, 2), (14, 1), (15, 0)]
    for (x, y) in blade:
        px(img, x, y, sm)
        px(img, x + 1, y, sl)
    for (x, y) in blade[0::2]:
        px(img, x, y, sd)
    px_many(img, [(14, 1), (15, 0)], sh)
    # pequenas aletas laterais da ponta (barbas)
    px_many(img, [(8, 7), (9, 5)], sd)
    # braçadeira metálica unindo ponta ao cabo
    px_many(img, [(7, 8), (8, 8)], sm)
    # fitas de vento esvoaçantes mais abaixo no cabo, sem poluir a ponta
    wind = (150, 220, 235, 255)
    px_many(img, [(4, 10), (5, 11), (3, 12)], wind)
    px_many(img, [(6, 9)], (210, 240, 245, 255))


def dawn_mace(img):
    # cabo escuro
    shaft(img, 1, 14, 6, *WOOD_DARK)
    # haste metálica curta conectando ao flange
    px_many(img, [(6, 9), (7, 8)], STEEL[1])
    # cabeça de maça flangeada dourada (circular com protuberâncias)
    gd, gm, gl, gh = GOLD[2], GOLD[1], GOLD[0], (255, 250, 210, 255)
    core = [(x, y) for x in range(7, 14) for y in range(1, 8) if (x - 10) ** 2 + (y - 4) ** 2 <= 8]
    for (x, y) in core:
        px(img, x, y, gm)
    for (x, y) in core:
        if x <= 9 and y <= 3:
            px(img, x, y, gl)
        if x >= 12 or y >= 6:
            px(img, x, y, gd)
    # flanges (protuberâncias) nas 4 direções
    px_many(img, [(10, 0), (10, 1)], gl)
    px_many(img, [(13, 4), (14, 4)], gd)
    px_many(img, [(10, 7), (10, 8)], gd)
    px_many(img, [(7, 4), (6, 4)], gm)
    px(img, 9, 2, gh)


# ============================================================ RELIQUIA ===
def emblema(img):
    """Emblema do Andarilho: medalhão heráldico dourado com esmalte azul-profundo
    e runa/estrela brilhante no centro — item de relíquia principal."""
    cx, cy = 7.5, 7.5
    gold_d, gold_m, gold_l, gold_h = GOLD[2], GOLD[1], GOLD[0], (255, 248, 200, 255)
    blue_d, blue_m, blue_l = (8, 16, 56, 255), (22, 42, 118, 255), (64, 96, 188, 255)
    for y in range(16):
        for x in range(16):
            dx, dy = x - cx, y - cy
            r = (dx * dx + dy * dy) ** 0.5
            if r <= 6.3:
                # luz vindo de cima-esquerda: usa só dy (altura) p/ banda suave,
                # sem cruzar em quadrantes.
                if r <= 4.8:
                    if dy < -1.2:
                        px(img, x, y, blue_l)
                    elif dy > 1.8:
                        px(img, x, y, blue_d)
                    else:
                        px(img, x, y, blue_m)
                else:
                    if dy < -1.2:
                        px(img, x, y, gold_l)
                    elif dy > 1.8:
                        px(img, x, y, gold_d)
                    else:
                        px(img, x, y, gold_m)
    # argola de pendurar no topo
    px_many(img, [(7, 0), (8, 0)], gold_d)
    px_many(img, [(6, 0), (9, 0)], gold_m)
    # cravos dourados de destaque no aro (12/3/6/9 horas)
    px_many(img, [(7, 2), (8, 2)], gold_h)
    px_many(img, [(7, 13), (8, 13)], gold_d)
    px(img, 2, 7, gold_h)
    px(img, 13, 8, gold_d)
    # runa/estrela de 4 pontas brilhante no esmalte azul — compacta, com
    # margem de campo azul visível ao redor (evita efeito "quadrantes")
    core = (255, 255, 255, 255)
    px_many(img, [(7, 7), (8, 7), (7, 8), (8, 8)], gold_h)
    px(img, 7, 7, core)
    # braços curtos da estrela (não tocam o aro dourado)
    px_many(img, [(7, 5), (8, 5)], gold_l)
    px_many(img, [(7, 10), (8, 10)], gold_m)
    px_many(img, [(5, 7), (5, 8)], gold_l)
    px_many(img, [(10, 7), (10, 8)], gold_m)
    # pontas diagonais curtas da estrela
    px_many(img, [(6, 6), (9, 6), (6, 9), (9, 9)], gold_l)
    # brilho mágico translúcido ao redor da runa (posição distinta das pontas)
    px_many(img, [(6, 5), (9, 5), (6, 10), (9, 10)], (230, 240, 255, 90))


# ============================================================== DIARIO ===
def diario(img):
    """Diário do Andarilho: livro de couro com fivela, fita marcadora e pena."""
    leather_d, leather_m, leather_l = (62, 34, 20, 255), (104, 62, 34, 255), (148, 94, 54, 255)
    spine_d, spine_l = (42, 22, 12, 255), (78, 46, 24, 255)
    # lombada (encadernação) à esquerda
    for y in range(2, 14):
        px(img, 2, y, spine_d)
        px(img, 3, y, spine_l)
    # capa de couro
    for y in range(2, 14):
        for x in range(4, 13):
            if x < 7 and y < 7:
                c = leather_l
            elif x >= 10 or y >= 10:
                c = leather_d
            else:
                c = leather_m
            px(img, x, y, c)
    px_many(img, [(x, 2) for x in range(4, 13)], leather_l)
    px_many(img, [(x, 13) for x in range(4, 13)], spine_d)
    px_many(img, [(12, y) for y in range(2, 14)], spine_d)
    # fivela/presilha dourada central com gema
    gold_m, gold_l, gold_d = GOLD[1], GOLD[0], GOLD[2]
    px_many(img, [(9, 7), (10, 7), (9, 9), (10, 9)], gold_m)
    px_many(img, [(9, 6), (10, 6), (9, 10), (10, 10)], gold_d)
    px(img, 9, 7, gold_l)
    px(img, 10, 8, (170, 40, 45, 255))
    px(img, 9, 8, gold_m)
    # fita marcadora vermelha pendurada embaixo
    px_many(img, [(6, 13), (7, 13)], (150, 30, 40, 255))
    px_many(img, [(6, 14), (7, 15)], (180, 45, 50, 255))
    px(img, 7, 14, (120, 20, 30, 255))
    # pena de pássaro cruzando o canto superior direito
    quill_d, quill_m, quill_l = (90, 70, 55, 255), (225, 218, 200, 255), (250, 248, 240, 255)
    feather = [(13, 1), (12, 2), (11, 3), (10, 4), (9, 5)]
    for i, (x, y) in enumerate(feather):
        px(img, x, y, quill_l if i % 2 == 0 else quill_m)
    px(img, 13, 1, (255, 255, 255, 255))
    px_many(img, [(9, 6), (8, 7)], quill_d)
    # barbas pequenas da pena
    px_many(img, [(12, 1), (11, 2)], quill_m)


# ===================================================== FRAGMENTO FENDA ===
def fragmento_fenda(img):
    """Fragmento de Fenda: estilhaço de cristal violeta/ciano com rachadura brilhante."""
    violet_d, violet_m, violet_l = (52, 14, 90, 255), (102, 44, 164, 255), (164, 104, 218, 255)
    cyan_h = (190, 250, 255, 255)
    cx = 8.0
    shape = {
        1: (8, 8), 2: (7, 9), 3: (6, 10), 4: (5, 11), 5: (5, 11),
        6: (4, 12), 7: (4, 12), 8: (5, 11), 9: (5, 11), 10: (6, 10),
        11: (6, 10), 12: (7, 9), 13: (8, 8),
    }
    for y, (x0, x1) in shape.items():
        for x in range(x0, x1 + 1):
            c = violet_l if x < cx - 1.4 else (violet_d if x > cx + 0.6 else violet_m)
            px(img, x, y, c)
    # rachadura ciano brilhante em ziguezague atravessando o cristal (mais espessa p/ ler bem)
    crack = [(8, 2), (7, 3), (7, 4), (8, 5), (9, 6), (9, 7), (7, 8), (7, 9), (9, 10), (8, 11), (8, 12)]
    for (x, y) in crack:
        px(img, x, y, cyan_h)
    px_many(img, [(6, 3), (10, 7), (6, 9), (9, 5)], (90, 210, 230, 255))
    # pequenas lascas/partículas flutuando ao redor (glow translúcido)
    px_many(img, [(3, 5), (12, 6), (4, 13), (11, 11)], (190, 250, 255, 150))


# ===================================================== CHAVE EXPEDICAO ===
def chave_expedicao(img):
    """Chave de Expedição: chave prateada/azul ornamentada com gema, estilo masmorra."""
    silver_d, silver_m, silver_l, silver_h = SILVER[2], SILVER[1], SILVER[0], (255, 255, 255, 255)
    blue_d, blue_m, blue_l = (18, 50, 110, 255), (40, 100, 190, 255), (120, 180, 240, 255)
    # argola (bow) vazada: anel circular com furo central transparente
    bx, by = 3.2, 2.6
    for y in range(0, 6):
        for x in range(0, 7):
            r = ((x - bx) ** 2 + (y - by) ** 2) ** 0.5
            if 1.5 <= r <= 2.5:
                c = silver_l if (x + y) < (bx + by) else silver_d
                if r <= 2.0:
                    c = silver_m
                px(img, x, y, c)
    # haste reta e firme ligando a argola ao bico (diagonal, 2px larga)
    shaft_pts = [(5, 5), (6, 6), (7, 7), (8, 8), (9, 9)]
    for (x, y) in shaft_pts:
        px(img, x, y, silver_m)
        px(img, x + 1, y, silver_l)
    px_many(img, shaft_pts[1::2], silver_d)
    # colar/anel decorativo com gema azul no meio da haste
    px(img, 7, 6, blue_l)
    px(img, 8, 7, blue_m)
    px(img, 8, 6, blue_d)
    # bloco de base do bico (bit)
    px_many(img, [(10, 10), (11, 11), (10, 11), (11, 10)], silver_m)
    px(img, 10, 10, silver_l)
    px(img, 11, 11, silver_d)
    # dois dentes perpendiculares separados por um vão (leitura clara de "chave")
    px_many(img, [(12, 11), (13, 11)], silver_l)
    px_many(img, [(12, 12), (13, 12)], silver_m)
    # vão (gap) propositalmente vazio entre os dentes
    px_many(img, [(11, 13), (12, 14)], silver_m)
    px_many(img, [(12, 13), (13, 14)], silver_d)
    px(img, 13, 13, silver_h)


# ========================================================= PENA CELESTE ===
def pena_celeste(img):
    """Pena Celeste: pena branca/azul-celeste, usada como moeda, com leve brilho dourado."""
    import math
    sky_d, sky_m, sky_l, sky_h = (130, 175, 210, 255), (185, 218, 238, 255), (225, 242, 252, 255), (255, 255, 255, 255)
    gold_h = (255, 236, 160, 255)
    x0, y0 = 2.0, 14.5
    x1, y1 = 13.5, 1.0
    dxax, dyax = x1 - x0, y1 - y0
    axlen = math.hypot(dxax, dyax)
    ux, uy = dxax / axlen, dyax / axlen
    nx, ny = -uy, ux
    for y in range(16):
        for x in range(16):
            vx, vy = x - x0, y - y0
            t = vx * ux + vy * uy
            d = vx * nx + vy * ny
            if t < -0.5 or t > axlen + 0.5:
                continue
            tt = max(0.0, min(1.0, t / axlen))
            width = 2.6 * math.sin(math.pi * tt) + 0.35
            if abs(d) <= width:
                if d < -0.5:
                    c = sky_l
                elif d > 0.6:
                    c = sky_d
                else:
                    c = sky_m
                px(img, x, y, c)
    # ráquis dourada brilhante ao longo do eixo central
    steps = int(axlen) + 1
    for i in range(steps):
        tx = x0 + ux * i
        ty = y0 + uy * i
        px(img, round(tx), round(ty), gold_h)
    # ponta superior afiada e clara
    px_many(img, [(13, 2), (14, 1)], sky_h)
    # base da pena (cálamo) mais escura
    px_many(img, [(2, 15), (3, 15)], (150, 120, 70, 255))
    # brilho mágico/partículas douradas flutuando ao redor
    px_many(img, [(9, 3), (5, 7), (11, 9)], (255, 240, 180, 160))


# ========================================================== CRISTAL BRISA ===
def cristal_brisa(img):
    """Cristal de Brisa: cristal de vento ciano-pálido com redemoinho luminoso."""
    cd, cm, cl, ch = (70, 150, 160, 255), (140, 205, 212, 255), (195, 235, 238, 255), (235, 252, 253, 255)
    shape = {
        1: (8, 8), 2: (7, 9), 3: (6, 10), 4: (6, 10), 5: (5, 11),
        6: (5, 11), 7: (5, 11), 8: (5, 11), 9: (6, 10), 10: (6, 10),
        11: (7, 9), 12: (7, 9), 13: (8, 8),
    }
    for y, (x0, x1) in shape.items():
        for x in range(x0, x1 + 1):
            c = cl if x < 7 else (cd if x > 9 else cm)
            px(img, x, y, c)
    # redemoinho branco brilhante em espiral no centro
    swirl = [(8, 4), (9, 5), (9, 6), (8, 7), (7, 7), (7, 8), (8, 9), (9, 9)]
    for (x, y) in swirl:
        px(img, x, y, ch)
    px(img, 8, 7, (255, 255, 255, 255))
    # leve brisa (riscos translúcidos) ao redor
    px_many(img, [(3, 6), (12, 8), (4, 11)], (220, 248, 250, 150))


# =========================================================== SELO VENTO ===
def selo_vento(img):
    """Selo do Vento: moeda/sigilo circular azul e branco com espiral — não é catalisador."""
    cx, cy = 7.5, 7.5
    silver_d, silver_m, silver_l = SILVER[2], SILVER[1], SILVER[0]
    blue_d, blue_m, blue_l = (30, 70, 130, 255), (70, 130, 200, 255), (150, 200, 240, 255)
    for y in range(16):
        for x in range(16):
            dx, dy = x - cx, y - cy
            r = (dx * dx + dy * dy) ** 0.5
            if r <= 6.5:
                if r <= 5.3:
                    if dy < -1.2:
                        px(img, x, y, blue_l)
                    elif dy > 1.8:
                        px(img, x, y, blue_d)
                    else:
                        px(img, x, y, blue_m)
                else:
                    if dy < -1.2:
                        px(img, x, y, silver_l)
                    else:
                        px(img, x, y, silver_m if dy < 1.8 else silver_d)
    # espiral de vento branca atravessando o disco
    spiral = [(8, 3), (10, 4), (11, 6), (10, 9), (8, 10), (6, 9), (6, 7), (7, 7), (8, 7), (9, 8)]
    for (x, y) in spiral:
        px(img, x, y, (235, 248, 255, 255))
    px(img, 8, 7, (255, 255, 255, 255))


# ===================================================== CORACAO TEMPESTADE ===
def coracao_tempestade(img):
    """Coração da Tempestade: gema em forma de coração tempestuoso com raio brilhante interno."""
    storm_d, storm_m, storm_l = (18, 16, 42, 255), (42, 40, 82, 255), (76, 76, 128, 255)
    # silhueta clássica de coração em pixel art (dois lobos + ponta inferior)
    rows = {
        2: [(3, 5), (10, 12)],
        3: [(2, 6), (9, 13)],
        4: [(1, 14)],
        5: [(1, 14)],
        6: [(2, 13)],
        7: [(3, 12)],
        8: [(4, 11)],
        9: [(5, 10)],
        10: [(6, 9)],
        11: [(7, 8)],
    }
    for y, ranges in rows.items():
        for (x0, x1) in ranges:
            for x in range(x0, x1 + 1):
                if x < 6:
                    c = storm_l
                elif x > 9:
                    c = storm_d
                else:
                    c = storm_m
                px(img, x, y, c)
    # raio brilhante em zigue-zague bem definido cruzando o coração
    bolt_h = (255, 250, 210, 255)
    bolt_m = (255, 215, 100, 255)
    bolt = [(8, 3), (7, 4), (8, 5), (6, 6), (7, 7), (9, 8), (8, 9), (7, 10)]
    for i, (x, y) in enumerate(bolt):
        px(img, x, y, bolt_h if i % 2 == 0 else bolt_m)
    # aura épica translúcida ao redor (roxo-azulado tempestuoso), afastada da ponta
    px_many(img, [(1, 3), (14, 4), (0, 7), (14, 9)], (120, 110, 200, 120))


# ================================================================= POÇÕES ===
def _frasco(img, forma, liquido, nivel=6):
    """Vidro de santuário: gargalo com anel de ouro gasto, rolha e líquido que brilha de dentro.
    `forma` é {linha: (x0, x1)} do bojo; a silhueta muda com a força, para ler sem cor."""
    escuro, meio, claro, luz = liquido
    vidro, vidro_luz = (150, 176, 196, 255), (222, 238, 248, 255)
    topo = min(forma)
    for y, (x0, x1) in forma.items():
        for x in range(x0, x1 + 1):
            if y < nivel:
                c = vidro_luz if x == x0 else (vidro if x == x1 else (96, 116, 140, 255))
            elif y == nivel:
                c = claro
            else:
                c = claro if x <= x0 + 1 else (escuro if x >= x1 - 1 or y == max(forma) else meio)
            px(img, x, y, c)
    meio_x = (forma[max(forma)][0] + forma[max(forma)][1]) // 2
    px_many(img, [(meio_x, max(forma) - 2), (meio_x + 1, max(forma) - 3)], luz)
    px(img, forma[topo + 2][0] + 1, topo + 2, (255, 255, 255, 255))
    # gargalo, anel dourado gasto e rolha
    for y in range(topo - 2, topo):
        px(img, 7, y, vidro_luz)
        px(img, 8, y, vidro)
    px_many(img, [(6, topo - 1), (7, topo - 1)], GOLD[1])
    px_many(img, [(8, topo - 1), (9, topo - 1)], GOLD[2])
    px_many(img, [(7, topo - 3), (8, topo - 3)], (150, 108, 66, 255))


VERMELHO = ((122, 28, 44, 255), (190, 48, 58, 255), (236, 100, 88, 255), (255, 214, 180, 255))
AZUL = ((36, 48, 128, 255), (62, 96, 196, 255), (116, 172, 240, 255), (224, 244, 255, 255))
VERDE = ((34, 96, 76, 255), (70, 156, 106, 255), (140, 214, 140, 255), (234, 255, 214, 255))


def pocao_cura_1(img):
    _frasco(img, {6: (6, 9), 7: (6, 9), 8: (5, 10), 9: (5, 10), 10: (5, 10), 11: (5, 10), 12: (6, 9)}, VERMELHO, 9)


def pocao_cura_2(img):
    _frasco(img, {5: (6, 9), 6: (5, 10), 7: (4, 11), 8: (4, 11), 9: (4, 11), 10: (4, 11), 11: (4, 11), 12: (5, 10), 13: (6, 9)}, VERMELHO, 7)


def pocao_cura_3(img):
    _frasco(img, {4: (6, 9), 5: (5, 10), 6: (3, 12), 7: (3, 12), 8: (3, 12), 9: (3, 12), 10: (4, 11), 11: (4, 11), 12: (5, 10), 13: (6, 9), 14: (5, 10)}, VERMELHO, 6)
    # armação de ouro nos ombros e no pé: a mais forte é a que parece relíquia
    px_many(img, [(3, 6), (4, 6), (3, 7), (5, 14), (6, 14), (7, 14)], GOLD[1])
    px_many(img, [(11, 6), (12, 6), (12, 7), (8, 14), (9, 14), (10, 14)], GOLD[2])


def pocao_mana(img):
    _frasco(img, {5: (6, 9), 6: (6, 9), 7: (5, 10), 8: (4, 11), 9: (3, 12), 10: (4, 11), 11: (5, 10), 12: (6, 9), 13: (7, 8)}, AZUL, 8)


def pocao_folego(img):
    _frasco(img, {5: (6, 9), 6: (6, 9), 7: (6, 9), 8: (5, 10), 9: (5, 10), 10: (4, 11), 11: (4, 11), 12: (3, 12), 13: (4, 11)}, VERDE, 9)


ITEM_FUNCS = {
    "pocao_cura_1": pocao_cura_1,
    "pocao_cura_2": pocao_cura_2,
    "pocao_cura_3": pocao_cura_3,
    "pocao_mana": pocao_mana,
    "pocao_folego": pocao_folego,
    "cajado_aprendiz": cajado_aprendiz,
    "cajado_erudito": cajado_erudito,
    "cajado_tormenta": cajado_tormenta,
    "cajado_ventania": cajado_ventania,
    "selo_sagrado": selo_sagrado,
    "selo_aurora": selo_aurora,
    "selo_eclipse": selo_eclipse,
    "pergaminho": pergaminho,
    "pedra_memoria": pedra_memoria,
    "cinza_guerra": cinza_guerra,
    "celeste_sword": celeste_sword,
    "runic_axe": runic_axe,
    "gale_spear": gale_spear,
    "dawn_mace": dawn_mace,
    "emblema": emblema,
    "diario": diario,
    "fragmento_fenda": fragmento_fenda,
    "chave_expedicao": chave_expedicao,
    "pena_celeste": pena_celeste,
    "cristal_brisa": cristal_brisa,
    "selo_vento": selo_vento,
    "coracao_tempestade": coracao_tempestade,
}


def main():
    import sys
    global ITEMS
    if len(sys.argv) > 1:
        ITEMS = Path(sys.argv[1])
    for name, fn in ITEM_FUNCS.items():
        img = canvas()
        fn(img)
        auto_outline(img)
        save(name, img)


if __name__ == "__main__":
    main()
