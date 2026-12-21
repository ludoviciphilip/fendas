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

ROOT = Path(__file__).resolve().parent.parent
RP = ROOT / "RP"
ITEMS = RP / "textures" / "items"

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
    # presilha de latão
    px_many(img, [(6, 7), (7, 7), (8, 7)], GOLD[1])
    px_many(img, [(7, 6), (8, 6)], GOLD[0])
    # gema violeta (diamante pequeno, modesto)
    gd, gm, gl, gh = (60, 20, 100, 255), (120, 60, 200, 255), (178, 140, 240, 255), (232, 214, 255, 255)
    px(img, 9, 2, gd)
    px_many(img, [(8, 3), (10, 3)], gd)
    px(img, 9, 3, gm)
    px_many(img, [(7, 4), (11, 4)], gd)
    px_many(img, [(8, 4), (10, 4)], gm)
    px(img, 9, 4, gl)
    px_many(img, [(8, 5), (10, 5)], gd)
    px(img, 9, 5, gm)
    px(img, 9, 2, gh)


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
    _seal_base(img, GOLD[0], GOLD[1], GOLD[2], (236, 222, 190, 255))
    sun = (255, 236, 150, 255)
    cross = (150, 110, 30, 255)
    # raios do sol
    px_many(img, [(7, 5), (8, 5), (7, 10), (8, 10), (5, 7), (5, 8), (10, 7), (10, 8)], sun)
    # cruz central
    px_many(img, [(7, 6), (8, 6), (7, 7), (8, 7), (7, 8), (8, 8), (7, 9), (8, 9)], cross)
    px_many(img, [(6, 7), (6, 8), (9, 7), (9, 8)], cross)
    px_many(img, [(7, 7), (8, 7)], (255, 250, 220, 255))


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


ITEM_FUNCS = {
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
}


def main():
    for name, fn in ITEM_FUNCS.items():
        img = canvas()
        fn(img)
        auto_outline(img)
        save(name, img)


if __name__ == "__main__":
    main()
