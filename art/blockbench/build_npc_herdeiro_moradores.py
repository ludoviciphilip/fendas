#!/usr/bin/env python3
"""Fonte dos moradores Herdeiro r3 (padeira) e r4 (aprendiz de ferreiro), figuras 4 e 5 de
docs/concept/ref_raw/herdeiro_lineup_1.webp (a imagem vale mais que o texto).

Mesma escala/pintura dos demais Herdeiros. O desenho e escrito com o lado esquerdo da FIGURA em -X e
espelhado no fim (mirror), como nos Ventanos. Rodar: /usr/bin/python3 art/blockbench/build_npc_herdeiro_moradores.py
"""
import math

from build_npc_santuario import (Model, cloth, flat, hair, hexc, leather, linen, metal, per, pixmap,
                                 skeleton, tone, wood, worn, write)
from build_npc_herdeiro import arm, glint
from build_npc_ventano import mirror

LEGS = ("rightLeg", "leftLeg")
SIDES = ("body", "body")


# ---------------------------------------------------------------- pinceis
def folds(h, period=7, dust=None, hem=None):
    """pano pesado: dobras verticais, tres faixas de valor, poeira/farinha em manchas fixas."""
    c = hexc(h)

    def p(f, u, v, W, H):
        if f in ("up", "down"):
            return tone(c, .12 if f == "up" else -.32)
        t = v / max(1, H - 1)
        col = tone(c, .1 if t < .25 else (0 if t < .7 else -.12))
        k = (u + (f == "south") * 2 + (f in ("east", "west")) * 4) % period
        if k == 2 and v > 1:
            col = tone(col, -.2)
        elif k == 3 and v > 1:
            col = tone(col, .12)
        if u in (0, W - 1) and W > 3:
            col = tone(col, -.2)
        if hem and v >= H - 2:
            col = tone(c, -.34 if v == H - 1 else .14)
        if dust:
            a, b = (u * 7 + v * 3) % 23, (u // 2 * 5 + v // 2 * 11) % 17
            if b == 3 and v > H * .35:
                col = tone(hexc(dust), 0 if a % 3 else -.1)
        return col
    return p


def blotch(base, color, spots, faces=("north",), k=.66):
    """manchas a mao (farinha/fuligem): spots = [(u, v, raio)] em px da face."""
    c = hexc(color)

    def p(f, u, v, W, H):
        col = base(f, u, v, W, H)
        if f in faces:
            for x, y, r in spots:
                d = abs(u - x) + abs(v - y)
                if d < r:
                    return tuple(round(col[i] + (c[i] - col[i]) * k) for i in range(3))
                if d == r and (u + v) % 2 == 0:
                    return tuple(round(col[i] + (c[i] - col[i]) * k / 2) for i in range(3))
        return col
    return p


def bread():
    def p(f, u, v, W, H):
        crust, top, crumb = hexc("b87430"), hexc("d99a48"), hexc("ecd08c")
        if f in ("east", "west"):
            if 0 < u < W - 1 and 0 < v < H - 1:
                return tone(crumb, -.12 if (u * 3 + v * 5) % 7 == 0 else (.08 if v < H // 2 else 0))
            return tone(crust, -.1)
        if f == "up":
            k = (u + v // 2) % 4
            return tone(top, .5 if k == 1 else (-.25 if k == 2 else .1))
        if f == "down":
            return tone(crust, -.35)
        if 1 <= v <= H // 2 and (u - v) % 4 == 0:
            return tone(top, .45)
        return tone(top if v < 1 else crust, .2 if v == 0 else (-.25 if v == H - 1 else 0))
    return p


def loaf(dome=False):
    """pao redondo: casca lisa, so a base escurece; domo claro com um corte."""
    def p(f, u, v, W, H):
        crust, top, score = hexc("ac6c2c"), hexc("da9a4c"), hexc("f2d694")
        if f == "up":
            if dome and abs((u - W / 2 + .5) - (v - H / 2 + .5)) < .8 and 0 < u < W - 1:
                return score
            return tone(top, -.14 if u in (0, W - 1) or v in (0, H - 1) else .12)
        if f == "down":
            return tone(crust, -.4)
        col = top if dome else (tone(crust, -.3) if v == H - 1 else crust)
        return tone(col, -.18) if u in (0, W - 1) and W > 2 else col
    return p


def kerchief(h, seed=0, edge=False):
    """pano de lenco: rugas diagonais suaves (sem pregas verticais de chapeu) e bainha escura."""
    c = hexc(h)

    def p(f, u, v, W, H):
        if f == "down":
            return tone(c, -.3)
        k = (u + (v if u < W / 2 else -v) + seed * 5) % 13
        col = tone(c, .04 if f == "up" else 0)
        if k == 0:
            col = tone(col, -.13)
        elif k in (1, 2):
            col = tone(col, .1)
        if edge and f == "north" and v == H - 1:
            col = tone(c, -.3)
        elif f not in ("up", "down") and v == H - 1 and H > 2:
            col = tone(col, -.18)
        return col
    return p


def plank(h="7c5230"):
    """tabua: veios no sentido do comprimento."""
    c = hexc(h)

    def p(f, u, v, W, H):
        col = tone(c, .2 if f == "up" or v == 0 else (-.28 if f == "down" or (v == H - 1 and H > 1) else 0))
        if H > 3 and v % 3 == 2 and (u // 5) % 3:
            col = tone(col, -.2)
        return col
    return p


def temple(skin, hairp):
    """lateral da cabeca: linha do cabelo acima da orelha."""
    base = flat(skin)

    def p(f, u, v, W, H):
        if v < 6 or (v < 9 and u % 5 in (0, 1)):
            return hairp(f, u, v, W, H)
        return base(f, u, v, W, H)
    return p


def iron(h="7c7a80"):
    c = hexc(h)

    def p(f, u, v, W, H):
        col = tone(c, .18 if f == "up" else (-.25 if f == "down" else 0))
        if v == 0 or (u == 0 and W > 2):
            col = tone(c, .42)
        elif v == H - 1 and H > 2 or (u == W - 1 and W > 2):
            col = tone(c, -.35)
        elif (u * 5 + v * 3) % 13 == 0:
            col = tone(c, -.18)
        return col
    return p


def line(m, bone, name, a, b, thick, z0, z1, paint, extra=.4):
    """barra no plano XY entre dois pontos."""
    ln = math.hypot(b[0] - a[0], b[1] - a[1]) + extra
    cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    if ang > 90:
        ang -= 180
    elif ang < -90:
        ang += 180
    m.box(bone, name, (cx - ln / 2, cy - thick / 2, z0), (cx + ln / 2, cy + thick / 2, z1), paint,
          rot=[0, 0, round(ang, 1)], pivot=[cx, cy, (z0 + z1) / 2])


# ================================================================ r3 PADEIRA
def padeira():
    m = Model()
    skeleton(m)
    SKIN, HAIR, FLOUR = "d6a47e", "4e3020", "f2ece0"
    skin = flat(SKIN)
    dress = folds("7e6248", 6, "cdbda2")
    dress_d = folds("654c38", 6, "b4a086", hem=True)
    bodice = folds("96795a", 6, "d8cbb4")
    cream = folds("d3c4a6", 8, FLOUR)
    cream_d = folds("c4b291", 8, FLOUR, hem=True)
    band = linen("b6a382")
    scarf = kerchief("d8cbae")
    scarf_d = kerchief("bfae8c", 1)
    brim = kerchief("d8cbae", 2, True)
    locks = hair(HAIR, "70482c")
    shoe = worn(leather("704a2e", "a87c52"))
    wd = plank()

    m.pair(LEGS, "canela", (-3.5, 1.8, -1.6), (-.9, 5.2, 1.7), flat(SKIN, False))
    m.pair(LEGS, "sapato", (-3.9, .5, -2.4), (-.6, 2.3, 2.3), shoe)
    m.pair(LEGS, "bico", (-3.8, .5, -3.9), (-.7, 1.7, -2.4), shoe)
    m.pair(LEGS, "sola", (-4.0, 0, -4.0), (-.5, .6, 2.4), flat("33210f", False))

    # vestido: saia em tres degraus, abrindo ate a barra
    m.box("body", "saia_alta", (-4.5, 9.8, -2.6), (4.5, 14.2, 2.7), dress)
    m.box("body", "saia_meio", (-5.0, 6.6, -3.0), (5.0, 10.2, 3.1), dress)
    m.box("body", "saia_baixa", (-5.6, 3.4, -3.3), (5.6, 7.0, 3.5), dress_d)
    for i, x in enumerate((-3.9, -.6, 2.7)):
        m.box("body", f"prega_{i}", (x, 3.7, 3.4), (x + 1.3, 9.6, 3.9), dress_d)
    m.pair(SIDES, "prega_lado", (-6.0, 3.7, -.8), (-5.4, 8.6, 1.0), dress_d)

    m.box("body", "torso", (-4.3, 13.8, -2.4), (4.3, 22.6, 2.4), bodice)
    m.box("body", "busto", (-3.8, 17.6, -3.0), (3.8, 20.6, -2.3), bodice)
    m.pair(SIDES, "ombro", (-4.9, 20.4, -2.2), (-4.2, 22.7, 2.2), bodice)
    m.box("body", "pescoco", (-2.0, 22.4, -1.8), (2.0, 23.6, 1.8), flat("b98560"))
    v_neck = pixmap(["ssssss", "ssssss", ".ssss.", "..ss..", "......"], {"s": SKIN}, base=flat("8a6c50", False))
    m.box("body", "gola", (-1.9, 20.6, -3.2), (1.9, 22.8, -2.4), v_neck)

    # avental: peitilho, alcas, faixa na cintura, saia com bolso e barra gasta
    bib = blotch(flat("d8caac"), FLOUR, [(3, 2, 3), (9, 6, 3), (5, 8, 2)])
    m.box("body", "av_peito", (-3.1, 14.8, -3.55), (3.1, 20.2, -2.9), bib)
    m.box("body", "av_vies", (-3.3, 19.8, -3.7), (3.3, 20.5, -3.2), band)
    m.pair(SIDES, "av_alca", (-3.4, 20.2, -3.35), (-2.3, 22.9, -2.4), band)
    m.pair(SIDES, "av_alca_ombro", (-3.4, 22.3, -2.6), (-2.3, 23.1, 2.8), band)
    line(m, "body", "av_alca_costas_a", (-3.0, 22.4), (2.8, 14.8), 1.0, 2.3, 2.85, band)
    line(m, "body", "av_alca_costas_b", (3.0, 22.4), (-2.8, 14.8), 1.0, 2.3, 2.95, band)
    m.box("body", "faixa", (-4.7, 13.4, -3.5), (4.7, 15.0, 3.0), band)
    m.box("body", "laco_no", (-1.0, 13.3, 2.9), (1.0, 15.2, 3.8), cream)
    m.pair(SIDES, "laco_alca", (-2.8, 13.9, 3.0), (-.8, 15.3, 3.6), cream_d, rot=[0, 0, -14], pivot=[-1, 14.4, 3.3])
    m.pair(SIDES, "laco_ponta", (-2.0, 9.6, 3.1), (-.7, 13.6, 3.7), cream_d, rot=[0, 0, -8], pivot=[-1, 13.6, 3.4])
    m.box("body", "av_saia_a", (-3.7, 10.4, -3.55), (3.7, 13.6, -2.5), cream)
    m.box("body", "av_saia_b", (-4.1, 7.6, -3.9), (4.1, 10.8, -2.9),
          blotch(cream, FLOUR, [(4, 3, 3), (13, 5, 2)]))
    m.box("body", "av_saia_c", (-4.3, 6.6, -4.0), (4.3, 7.8, -3.2), cream_d)
    for n, x, w, y in (("a", -4.2, 2.4, 6.0), ("b", .6, 1.6, 6.1), ("c", 2.9, 1.3, 5.8)):
        m.box("body", f"av_rasgo_{n}", (x, y, -3.95), (x + w, 6.8, -3.3), cream_d)
    pocket = pixmap(["kkkkkkk", "k.....k", "k.....k", "k.....k", "kk...kk", ".kkkkk."], {"k": "96815c"},
                    base=flat("cdbd9c", False))
    m.box("body", "av_bolso", (-3.0, 9.0, -4.15), (.4, 12.0, -3.7), pocket)

    # bracos: manga arregacada clara, antebracos nus enfarinhados, segurando a pa
    for bone, sx, ang in (("rightArm", -1, 56), ("leftArm", 1, 80)):
        box = arm(m, bone)
        piv = [sx * 5.8, 17.2, 0]
        box("manga", 4.3, 7.2, 17.6, 22.4, -1.6, 1.6, bodice)
        box("dobra", 4.1, 7.5, 16.0, 18.2, -1.9, 1.9, folds("d0c3aa", 4, FLOUR))
        box("antebraco", 4.7, 6.8, 13.0, 16.6, -1.1, 1.1, blotch(skin, FLOUR, [(2, 5, 2)]), [ang, 0, 0], piv)
        box("mao", 4.5, 7.0, 10.6, 13.2, -1.35, 1.3, blotch(flat("dcae88"), FLOUR, [(1, 1, 2)]), [ang, 0, 0], piv)

    # pa de padeiro atravessada, com o pao
    line(m, "body", "pa_cabo", (-9.6, 12.4), (1.4, 16.9), .9, -5.3, -4.4, wd)
    line(m, "body", "pa_pescoco", (.2, 16.5), (2.0, 16.9), 1.1, -6.2, -4.5, wd)
    m.box("body", "pa_tabua", (.8, 16.5, -8.8), (8.6, 17.5, -4.6), wd)
    m.box("body", "pa_tabua_aba", (.8, 16.3, -9.1), (8.6, 17.1, -8.8), plank("68421f"))
    # dois paes redondos: planta octogonal (duas caixas cruzadas) + domo
    for n, cx, cz in (("a", 2.8, -6.0), ("b", 6.9, -7.1)):
        m.box("body", f"pao_{n}", (cx - 1.95, 17.45, cz - 1.15), (cx + 1.95, 19.1, cz + 1.15), loaf())
        m.box("body", f"pao_{n}_lado", (cx - 1.3, 17.4, cz - 1.75), (cx + 1.3, 19.05, cz + 1.75), loaf())
        m.box("body", f"pao_{n}_domo", (cx - 1.3, 19.0, cz - 1.15), (cx + 1.3, 19.95, cz + 1.15), loaf(True))

    # cabeca
    face = pixmap([
        "hhhhhhhhhhhhhhhhhh",
        "hhhhhhhhhhhhhhhhhh",
        "hhhhhhhhhhhhhhhhhh",
        "hhhhhhhhshhhhhhhhh",
        "hhhhhsssssshhhhhhh",
        "hhhsssssssssssshhh",
        "hhsBBBBsssssBBBBhh",
        "hssssssssssssssssh",
        "hssWWEEsssssEEWWsh",
        "hssWWEEsssssEEWWsh",
        "hsssssssSssssssssh",
        "hsccsssSSSsssscchh",
        "hsccssssssssssccSh",
        "hsssssMssssssMssSh",
        "Sssssssmmmmmmssssh",
        "SSssssssssssssssSS",
    ], {"h": HAIR, "s": SKIN, "S": "bd8c68", "B": "432617", "W": "f8efe2", "E": "2a150c", "c": "d8876c",
        "M": "8e4238", "m": "a65c4e"})
    face = blotch(face, FLOUR, [(9, 4, 2), (14, 12, 2), (3, 14, 1)])
    face = glint(["." * 18] * 8 + [".....w.......w...."] + ["." * 18] * 7, {"w": "fff6e8"}, face)
    m.box("head", "cabeca", (-4.5, 23.4, -4.2), (4.5, 31.4, 4.2), per(skin, north=face, south=locks, up=locks, east=temple(SKIN, locks),
                                                                  west=temple(SKIN, locks)))
    m.box("head", "nariz", (-.8, 25.8, -4.65), (.8, 27.0, -4.2), flat("c99470", False))
    m.pair(("head", "head"), "cabelo_lado", (-4.75, 24.8, -2.8), (-4.3, 30.8, 3.6), locks)
    m.pair(("head", "head"), "mecha", (-4.95, 24.6, -4.45), (-3.9, 30.6, -3.3), locks)
    m.pair(("head", "head"), "franja", (-4.2, 29.6, -4.6), (-1.2, 30.8, -4.1), locks)
    m.box("head", "cabelo_tras", (-4.8, 23.6, 3.3), (4.8, 28.0, 4.9), locks)
    m.box("head", "coque", (-2.8, 22.9, 4.1), (2.6, 25.8, 5.8), locks)
    m.box("head", "coque_volta", (-1.8, 22.3, 4.5), (1.6, 23.1, 5.5), locks)

    # lenco de pano baixo, colado ao cranio: testa em arco, abas nas temporas, bico na nuca e no pequeno
    m.box("head", "lenco_testa", (-2.6, 31.2, -4.6), (2.6, 31.7, -4.1), brim)
    m.pair(("head", "head"), "lenco_canto", (-4.65, 30.5, -4.75), (-2.6, 31.65, -4.15), brim)
    m.pair(("head", "head"), "lenco_quina", (-4.95, 29.4, -4.7), (-4.0, 30.7, -4.1), brim)
    m.box("head", "lenco_topo", (-4.65, 31.3, -4.25), (4.65, 31.75, 4.5), scarf)
    m.pair(("head", "head"), "lenco_lado", (-5.0, 28.0, -3.9), (-4.5, 30.3, -2.4), scarf_d)
    m.pair(("head", "head"), "lenco_fonte", (-5.05, 29.0, -2.6), (-4.45, 31.6, 4.6), scarf)
    m.box("head", "lenco_copa", (-3.0, 31.7, -3.0), (3.0, 32.15, 3.4), scarf)
    m.pair(("head", "head"), "lenco_caida", (-5.0, 28.0, 1.4), (-4.45, 29.2, 4.6), scarf)
    m.box("head", "lenco_tras", (-4.9, 27.6, 4.2), (4.9, 31.7, 5.05), scarf)
    m.box("head", "lenco_bico", (-3.1, 26.2, 4.6), (3.1, 27.8, 5.3), scarf_d)
    m.box("head", "lenco_bico_meio", (-1.9, 25.0, 4.75), (1.9, 26.4, 5.9), scarf_d)
    m.box("head", "lenco_bico_ponta", (-.8, 23.9, 5.2), (.8, 25.2, 6.2), scarf_d)
    m.box("head", "lenco_no", (-1.1, 27.2, 4.9), (1.1, 28.6, 6.0), scarf)
    m.pair(("head", "head"), "lenco_ponta", (-2.5, 26.4, 5.2), (-.9, 27.4, 5.75), scarf,
           rot=[0, 0, 24], pivot=[-.9, 27.4, 5.4])
    write(mirror(m), "npc_herdeiro_r3")


# ================================================================ r4 APRENDIZ
def aprendiz():
    m = Model()
    skeleton(m)
    SKIN, HAIR, SOOT = "bd8660", "3a2a20", "2c201a"
    skin = flat(SKIN)
    shirt = folds("48423a", 6, "2b2622")
    shirt_d = folds("5a5248", 5)
    pants = folds("34302e", 6)
    hide = folds("654634", 9, "38281e")
    hide_d = folds("563a2a", 7, "30221a", hem=True)
    belt = leather("4a2e1c", "a8845c")
    strap = leather("8c5c38", "d0a870")
    glove = worn(leather("5c4231", "9c7a58"))
    boot = worn(leather("5e4130", "94704e"))
    steel = iron("7e7c82")
    locks = hair(HAIR, "56402e")

    m.pair(LEGS, "calca", (-4.1, 4.6, -1.9), (-.6, 11.4, 1.9), pants)
    m.pair(LEGS, "bota", (-4.4, .5, -2.4), (-.4, 4.2, 2.4), boot)
    m.pair(LEGS, "biqueira", (-4.3, .5, -3.9), (-.5, 2.5, -2.4), boot)
    m.pair(LEGS, "sola", (-4.55, 0, -4.05), (-.25, .7, 2.55), flat("231812", False))
    m.pair(LEGS, "cano", (-4.75, 3.9, -2.75), (-.2, 5.6, 2.75), leather("7a5640", "b89870"))

    m.box("body", "quadril", (-4.3, 10.4, -2.3), (4.3, 13.6, 2.3), pants)
    m.box("body", "torso", (-4.6, 13.2, -2.5), (4.6, 22.6, 2.5), shirt)
    m.box("body", "pescoco", (-2.2, 22.4, -1.9), (2.2, 23.6, 1.9), blotch(flat("a06e4e"), SOOT, [(2, 1, 2)]))
    v_neck = pixmap(["ssssss", ".ssss.", ".ssss.", "..ss..", "......"], {"s": "b07c58"}, base=flat("4a443c", False))
    m.box("body", "gola", (-2.0, 20.2, -2.85), (2.0, 22.7, -2.4), v_neck)
    m.pair(SIDES, "gola_aba", (-3.0, 22.0, -2.9), (-1.7, 23.0, 2.7), shirt_d)

    # avental de couro
    bib = blotch(hide, SOOT, [(3, 4, 3), (10, 8, 3), (6, 1, 2)])
    m.box("body", "av_peito", (-3.5, 14.6, -3.25), (3.5, 20.0, -2.4), bib)
    m.box("body", "av_vies", (-3.6, 19.4, -3.4), (3.6, 20.2, -3.0), strap)
    m.pair(SIDES, "av_alca", (-3.5, 19.8, -3.15), (-2.4, 23.0, -2.4), strap)
    m.pair(SIDES, "av_alca_ombro", (-3.5, 22.3, -2.6), (-2.4, 23.1, 2.9), strap)
    m.pair(SIDES, "av_rebite", (-3.4, 19.3, -3.65), (-2.5, 20.2, -3.3), metal("c2beb4"))
    line(m, "body", "av_alca_costas_a", (-3.0, 22.4), (2.8, 14.8), 1.0, 2.4, 2.95, strap)
    line(m, "body", "av_alca_costas_b", (3.0, 22.4), (-2.8, 14.8), 1.0, 2.4, 3.05, strap)
    m.box("body", "cinto", (-4.95, 13.3, -3.55), (4.95, 15.1, 2.95), belt)
    m.box("body", "fivela", (-1.9, 13.0, -3.95), (.7, 15.4, -3.5),
          pixmap(["bbbbb", "bdddb", "bdbbb", "bdddb", "bbbbb"], {"b": "d6d2c6", "d": "3a2616"}))
    m.box("body", "cinto_ponta", (-3.2, 10.2, -3.9), (-2.0, 13.6, -3.3), strap)
    m.box("body", "av_saia_a", (-4.1, 9.6, -3.4), (4.1, 13.6, -2.3), hide)
    m.box("body", "av_saia_b", (-4.4, 7.4, -3.7), (4.4, 9.9, -2.8),
          blotch(hide, SOOT, [(3, 2, 3), (12, 3, 3)]))
    m.box("body", "av_saia_c", (-4.6, 6.4, -3.85), (4.6, 7.6, -3.1), hide_d)
    for n, x, w, y in (("a", -4.5, 2.0, 5.6), ("b", -1.0, 2.8, 6.0), ("c", 3.0, 1.4, 5.4)):
        m.box("body", f"av_rasgo_{n}", (x, y, -3.8), (x + w, 6.6, -3.2), hide_d)

    # tenaz pendurada no cinto (lado direito de quem olha)
    tong = iron("86858c")
    line(m, "body", "tenaz_cabo_a", (3.0, 12.6), (5.6, 6.0), .8, -4.55, -3.95, tong)
    line(m, "body", "tenaz_cabo_b", (3.7, 12.6), (3.6, 5.6), .8, -4.7, -4.1, tong)
    m.box("body", "tenaz_pino", (2.7, 11.8, -5.0), (4.1, 13.2, -3.9), iron("aaa8a0"))
    line(m, "body", "tenaz_boca_a", (3.2, 12.8), (2.2, 14.6), .8, -4.5, -3.9, tong)
    line(m, "body", "tenaz_boca_b", (3.6, 12.8), (4.8, 14.6), .8, -4.6, -4.0, tong)
    line(m, "body", "tenaz_bico_a", (2.2, 14.4), (2.9, 16.0), .8, -4.45, -3.45, tong)
    line(m, "body", "tenaz_bico_b", (4.8, 14.4), (4.1, 16.0), .8, -4.55, -3.45, tong)

    # bracos: manga curta dobrada, antebraco com fuligem, luvas grossas nas duas maos
    for bone, sx, ang in (("rightArm", -1, 10), ("leftArm", 1, 8)):
        box = arm(m, bone)
        piv = [sx * 6.4, 17.4, 0]
        box("manga", 4.6, 8.0, 17.6, 22.5, -1.8, 1.8, shirt)
        box("dobra", 4.4, 8.3, 16.4, 18.4, -2.05, 2.05, shirt_d)
        box("antebraco", 5.0, 7.6, 13.4, 16.8, -1.3, 1.3, blotch(skin, SOOT, [(2, 3, 3)], ("north", "east", "west")),
            [ang, 0, 0], piv)
        box("luva_cano", 4.7, 7.95, 11.8, 13.8, -1.7, 1.7, glove, [ang, 0, 0], piv)
        box("luva_aro", 4.6, 8.05, 13.3, 14.0, -1.8, 1.8, strap, [ang, 0, 0], piv)
        box("luva_mao", 4.8, 7.8, 9.4, 12.1, -1.6, 1.55, worn(leather("503827", "8c6c4c")), [ang, 0, 0], piv)

    # martelo na mao (lado esquerdo de quem olha)
    wd = wood("8a5c34")
    line(m, "rightArm", "martelo_cabo", (-10.0, 8.9), (-5.4, 10.9), 1.0, -2.0, -.9, wd)
    head_kw = dict(rot=[0, 0, 22], pivot=[-10, 9, -1.4])
    m.box("rightArm", "martelo_cabeca", (-11.4, 6.6, -3.0), (-8.8, 11.6, .2), iron("57555c"), **head_kw)
    m.box("rightArm", "martelo_face", (-11.6, 5.9, -3.2), (-8.6, 7.0, .4), steel, **head_kw)
    m.box("rightArm", "martelo_topo", (-11.6, 11.4, -3.2), (-8.6, 12.3, .4), steel, **head_kw)
    m.box("rightArm", "martelo_cunha", (-10.6, 8.8, -3.5), (-9.6, 10.0, -3.0), wd, **head_kw)

    # cabeca: cabelo curto picotado, rosto sujo de fuligem
    face = pixmap([
        "hhhhhhhhhhhhhhhhhh",
        "hhhhhhhhhhhhhhhhhh",
        "hhhhhhhhhhhhhhhhhh",
        "hhhsshhhhsshhhhhhh",
        "hhsssssssssssshhhh",
        "hssssssssssssssshh",
        "hsBBBBBBssBBBBBBsh",
        "hssssssssssssssssh",
        "hssWWEEsssssEEWWsh",
        "hssWWEEsssssEEWWsh",
        "sssssssSssSsssssss",
        "ssssssSSSSSSssssss",
        "Ssssssssssssssssss",
        "SsssssMMMMMMsssssS",
        "SSssssssssssssssSS",
        "SSSsssssssssssSSSS",
    ], {"h": HAIR, "s": SKIN, "S": "9a6a4a", "B": "2a170d", "W": "f4ead8", "E": "1c0e08", "M": "5e2e22"})
    face = blotch(face, "5c3e2e", [(2, 11, 3), (16, 12, 3), (12, 4, 2)], k=.32)
    face = glint(["." * 18] * 8 + [".....w.......w...."] + ["." * 18] * 7, {"w": "fff0da"}, face)
    m.box("head", "cabeca", (-4.5, 23.4, -4.2), (4.5, 31.4, 4.2), per(skin, north=face, south=locks, up=locks, east=temple(SKIN, locks),
                                                                  west=temple(SKIN, locks)))
    m.box("head", "nariz", (-.8, 25.7, -4.65), (.8, 27.0, -4.2), flat("a87450", False))
    m.box("head", "cabelo_topo", (-4.85, 30.6, -4.45), (4.85, 32.4, 4.6), locks)
    m.box("head", "cabelo_volume", (-3.9, 32.2, -3.6), (4.2, 33.1, 3.6), locks)
    for i, (x0, x1, y) in enumerate(((-4.7, -3.0, 29.0), (-1.8, -.2, 29.7), (1.2, 2.6, 29.5), (3.3, 4.8, 28.6))):
        m.box("head", f"franja_{i}", (x0, y, -4.65), (x1, 30.9, -4.15), locks)
    for i, (x, z, a) in enumerate(((-3.6, -3.4, 14), (.4, -1.2, -12), (2.4, 1.4, -18))):
        m.box("head", f"tufo_{i}", (x, 32.6, z), (x + 2.0, 33.7, z + 2.2), locks, rot=[0, 0, a],
              pivot=[x + 1, 32.8, z + 1])
    m.box("head", "cabelo_tras", (-4.8, 26.0, 3.5), (4.8, 31.2, 4.8), locks)
    m.box("head", "nuca", (-3.6, 24.8, 3.8), (3.6, 26.2, 4.55), locks)
    m.pair(("head", "head"), "cabelo_lado", (-5.0, 28.6, -2.8), (-4.3, 31.2, 4.0), locks)
    m.pair(("head", "head"), "costeleta", (-4.85, 26.8, 1.2), (-4.35, 28.8, 3.8), locks)
    m.pair(("head", "head"), "orelha", (-5.2, 26.0, -.9), (-4.4, 28.2, 1.0), flat("a87450"))
    write(mirror(m), "npc_herdeiro_r4", metals=("fivela", "av_rebite", "tenaz_", "martelo_cabeca",
                                                "martelo_face", "martelo_topo"))


if __name__ == "__main__":
    padeira()
    aprendiz()
