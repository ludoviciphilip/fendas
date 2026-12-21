#!/usr/bin/env python3
"""Fonte dos NPCs Herdeiro r1 (mestre/cartografa), r2 (missoes/porteiro) e r5 (guarda),
seguindo as figuras 2, 3 e 6 de docs/concept/ref_raw/herdeiro_lineup_1.webp.

Mesmo estilo/escala do Mercador (build_npc_santuario.py, de onde vem o empacotador e os
pinceis basicos). Frente = -Z, direita do personagem = -X, 2 px por unidade.
Rodar: /usr/bin/python3 art/blockbench/build_npc_herdeiro.py
"""
from build_npc_santuario import (Model, bracer, cloth, flat, hair, hexc, laces, leather, linen, metal,
                                 per, pixmap, skeleton, tone, wood, worn, write, _band)

LEGS = ("rightLeg", "leftLeg")


# ---------------------------------------------------------------- pinceis
def plaid(h, dark, light):
    """xadrez de casaco: faixas escuras largas + fio claro."""
    c, d, l = hexc(h), hexc(dark), hexc(light)

    def p(f, u, v, W, H):
        col = _band(c, f, u, v, W, H)
        a, b = u % 6 == 2, v % 6 == 3
        if a or b:
            col = tone(d, -.12 if a and b else .02)
        elif u % 6 == 5 or v % 6 == 0:
            col = tone(l, -.12 if v > H * .6 else 0)
        if W > 3 and H > 3 and (v == H - 1 or u in (0, W - 1)):
            col = tone(col, -.3)
        return col
    return p


# manchas fixas (u%11, v%13) de ferrugem/sujeira
_BLOTCH = {(1, 2), (2, 2), (2, 3), (1, 3), (8, 7), (9, 7), (9, 8), (5, 11), (6, 11), (6, 12)}


def steel(h="7a7471", rust="7c4a32"):
    """placa de ferro: banda, filete claro no topo, risco, rebites nos cantos e ferrugem."""
    c, r = hexc(h), hexc(rust)

    def p(f, u, v, W, H):
        col = _band(c, f, u, v, W, H)
        if ((u + 3 * (f == "south")) % 11, v % 13) in _BLOTCH:
            col = tone(r, .08 if v < H * .5 else -.08)
        if v == 1 and 0 < u < W - 1:
            col = tone(col, .3)
        elif W > 4 and H > 4 and (v == H - 1 or u in (0, W - 1)):
            col = tone(c, -.5)
        elif W > 5 and H > 5 and u + v in (5, 6) and u < 5:
            col = tone(c, .5)
        if W >= 6 and H >= 6 and u in (1, W - 2) and v in (2, H - 3):
            col = tone(c, -.45)
        return col
    return p


def mail(h="5c5855"):
    c = hexc(h)

    def p(f, u, v, W, H):
        k = (u + (v % 4) // 2) % 2
        col = tone(c, (.16, -.34)[k] if v % 2 == 0 else (-.08, -.2)[k])
        if v == H - 1 and u % 2:
            col = tone(c, -.5)
        return col
    return p


def rag(h, patch=None, ragged=True):
    """pano gasto: dobras, barra rasgada escura e um remendo costurado."""
    base = worn(cloth(h), -.2, .08)

    def p(f, u, v, W, H):
        col = base(f, u, v, W, H)
        if f in ("up", "down"):
            return col
        if patch and W >= 9 and H >= 8:
            x, y = u - 2 - (f == "south") * (W // 3), v - H // 2 + 1
            if 0 <= x < 5 and 0 <= y < 4:
                col = tone(hexc(patch), .06 if y == 0 else -.04)
                if (x in (0, 4) and y % 2 == 0) or (y in (0, 3) and x % 2 == 0):
                    col = tone(hexc(patch), .38)
        if ragged and H > 4 and v >= H - 2 and (u * 5 + 1) % 7 < 3:
            col = tone(col, -.42)
        return col
    return p


def patched(base, h, x, y, w=7, hh=6, face="south"):
    """um remendo com pontos claros numa face (posicao fixa, em px)."""
    c = hexc(h)

    def p(f, u, v, W, H):
        a, b = u - x, v - y
        if f == face and 0 <= a < w and 0 <= b < hh:
            col = tone(c, .08 if b < 2 else -.06)
            if (a in (0, w - 1) and b % 2 == 0) or (b in (0, hh - 1) and a % 2 == 0):
                col = tone(c, .34)
            return col
        return base(f, u, v, W, H)
    return p


def fall(h, dark_hem=True):
    """capa: dobras verticais continuas, sem contorno horizontal entre as camadas."""
    c = hexc(h)

    def p(f, u, v, W, H):
        if f in ("up", "down"):
            return tone(c, .08 if f == "up" else -.3)
        col = tone(c, (.0, .0, .09, .02, -.06, -.2, -.08)[u % 7])
        if u in (0, W - 1):
            col = tone(c, -.32)
        if dark_hem and v == H - 1 and (u * 5 + 1) % 7 < 3:
            col = tone(col, -.35)
        return col
    return p


def strands(h, light):
    """barba branca: mechas verticais com pontas irregulares."""
    c, l = hexc(h), hexc(light)

    def p(f, u, v, W, H):
        k = (0, 1, 1, 2, 0, 1, 2, 2, 1, 0, 1)[(u + (v // 3) % 2 + v // 7) % 11]
        col = tone(c, .1 if v < H * .35 else (0 if v < H * .72 else -.14))
        if k == 0:
            col = tone(l, -.02 if v < H * .7 else -.14)
        elif k == 2:
            col = tone(col, -.13)
        if f == "up":
            col = tone(col, .08)
        if f == "down" or (v == H - 1 and u % 2):
            col = tone(col, -.3)
        return col
    return p


def paper(h="d9c28e"):
    c = hexc(h)

    def p(f, u, v, W, H):
        col = tone(c, .12 if v < H * .3 else (0 if v < H * .7 else -.1))
        if u in (0, W - 1) or v in (0, H - 1):
            col = tone(c, -.24)
        elif (u * 3 + v * 7) % 23 == 0:
            col = tone(c, -.12)
        return col
    return p


def scroll_end(h="d9c28e"):
    c = hexc(h)

    def p(f, u, v, W, H):
        r = min(u, v, W - 1 - u, H - 1 - v)
        return tone(c, (-.3, .14, -.42, .0)[min(r, 3)])
    return p


def glint(rows, pal, base):
    return pixmap(rows, pal, glow="w", base=base)


def boots(m, x0, x1, leather_c, cuff_c, toe_front=-3.9):
    m.pair(LEGS, "bota", (-x1, 0.6, -2.4), (-x0, 4.4, 2.4), worn(leather(leather_c, "b08456")))
    m.pair(LEGS, "sola", (-x1 - .15, 0, toe_front - .1), (-x0 + .15, .7, 2.6), flat("2e1e14", False))
    m.pair(LEGS, "biqueira", (-x1 + .1, .7, toe_front), (-x0 - .1, 2.8, -2.4), laces(leather_c, "d8b47a"))
    m.pair(LEGS, "cano", (-x1 - .25, 3.9, -2.7), (-x0 + .25, 5.6, 2.7), worn(leather(cuff_c, "b89058")))


def arm(m, bone):
    """caixas de um braco; coordenadas em |x| (afastamento do centro)."""
    sx = -1 if bone == "rightArm" else 1
    side = "r" if sx < 0 else "l"

    def box(n, a, b, y0, y1, z0, z1, paint, rot=None, pivot=None):
        m.box(bone, f"{n}_{side}", (min(a * sx, b * sx), y0, z0), (max(a * sx, b * sx), y1, z1), paint, rot, pivot)
    return box


def espelhar(m):
    """o desenho abaixo foi pensado com -X a esquerda de quem olha; a vista de frente do Blockbench
    poe -X a direita. Espelha a geometria e troca os lados, mantendo rightArm/rightLeg em -X."""
    swap = {"rightArm": "leftArm", "leftArm": "rightArm", "rightLeg": "leftLeg", "leftLeg": "rightLeg"}
    for c in m.cubes:
        c["bone"] = swap.get(c["bone"], c["bone"])
        c["frm"][0], c["to"][0] = -c["to"][0], -c["frm"][0]
        if c["rot"]:
            c["rot"] = [c["rot"][0], -c["rot"][1], -c["rot"][2]]
        if c["pivot"]:
            c["pivot"] = [-c["pivot"][0], c["pivot"][1], c["pivot"][2]]
    for n, (par, piv) in list(m.bones.items()):
        if n not in swap:
            m.bones[n] = (swap.get(par, par), [-piv[0], piv[1], piv[2]])


# ================================================================ r1 CARTOGRAFA
def cartografa():
    m = Model()
    skeleton(m)
    SKIN, HAIR, GREEN = "deae86", "553522", "65693c"
    skin = flat(SKIN)
    coat = plaid(GREEN, "4a522e", "807c4a")
    coat_d = plaid("586036", "40482a", "6e6c40")
    shirt = linen("685038")
    strap = leather("6e4428", "c09a60")
    belt = leather("4a2c1c", "a8804c")
    brass = metal("c99c4a")
    pants = cloth("5a4030")
    locks = hair(HAIR, "7a5032")

    m.pair(LEGS, "calca", (-4.2, 4.8, -2.0), (-0.4, 11.4, 2.0), pants)
    boots(m, 0.45, 4.3, "77492c", "8a5c38")

    m.box("body", "quadril", (-4.2, 10.4, -2.2), (4.2, 13.4, 2.2), pants)
    open_coat = pixmap([
        "c....ssssss....c",
        "c....ssssss....c",
        ".c...ksssk....c.",
        ".c...ksssk....c.",
        "..c..ksssk...c..",
    ] + ["..c..ksssk...c.."] * 3 + [".....ksssk......"] * 10,
        {"s": "7a5c40", "k": "2e2016", "c": "8f8a54"}, base=coat)
    m.box("body", "casaco", (-4.8, 13, -2.6), (4.8, 22.6, 2.6), per(coat, north=open_coat))
    m.pair(("body", "body"), "lapela", (-3.6, 19.4, -3.05), (-1.6, 22.8, -2.6), coat_d,
           rot=[0, 0, 14], pivot=[-2.6, 21, -2.8])
    m.pair(("body", "body"), "gola", (-4.4, 22.0, -2.9), (-2.0, 23.4, 2.8), coat_d)
    m.box("body", "gola_tras", (-2.0, 22.0, 2.0), (2.0, 23.6, 2.9), coat_d)
    m.pair(("body", "body"), "ombro", (-5.6, 20.4, -2.3), (-4.6, 22.7, 2.3), coat)
    # saia do casaco, aberta na frente, ate o joelho
    for n, x0, x1 in (("fr", -5.3, -1.4), ("fl", 1.4, 5.3)):
        m.box("body", f"saia_{n}", (x0, 6.2, -3.1), (x1, 13.2, -2.1), coat)
        m.box("body", f"saia_barra_{n}", (x0 - .1, 6.0, -3.25), (x1 + .1, 7.2, -2.0), coat_d)
    m.pair(("body", "body"), "saia_lado", (-5.5, 6.2, -2.2), (-4.4, 13.2, 2.4), coat)
    m.box("body", "saia_tras", (-5.2, 6.0, 2.1), (5.2, 13.2, 3.1), coat)
    m.pair(("body", "body"), "bolso_casaco", (-4.6, 8.2, -3.5), (-2.4, 10.6, -3.1), coat_d)

    m.box("body", "cinto", (-5.0, 12.7, -3.35), (5.0, 14.2, 3.25), belt)
    m.box("body", "fivela", (-1.0, 12.4, -3.8), (1.0, 14.5, -3.35),
          pixmap(["bbbb", "bddb", "bddb", "bbbb"], {"b": "d8ac54", "d": "3a2616"}))
    # alcas e tiracolo
    m.pair(("body", "body"), "alca", (-4.3, 14.2, -3.15), (-3.1, 23.0, -2.6), strap)
    m.pair(("body", "body"), "alca_fivela", (-4.5, 19.0, -3.5), (-2.9, 20.6, -3.15),
           pixmap(["ggg", "gdg", "ggg"], {"g": "d8ac54", "d": "4a2c1c"}))
    m.box("body", "tiracolo", (-.7, 11.6, -3.65), (.7, 24.0, -3.25), strap, rot=[0, 0, -40], pivot=[0, 17.8, -3.4])
    m.box("body", "tiracolo_fivela", (.6, 18.0, -4.05), (2.4, 19.8, -3.65),
          pixmap(["gggg", "gddg", "gddg", "gggg"], {"g": "c8b078", "d": "4a2c1c"}), rot=[0, 0, -40],
          pivot=[1.5, 18.9, -3.8])
    # bornal no quadril direito
    m.box("body", "bolsa", (-8.4, 7.4, -3.9), (-4.9, 11.8, -1.2), worn(leather("80542f", "c49a62")))
    m.box("body", "bolsa_tampa", (-8.55, 10.0, -4.15), (-4.75, 12.2, -1.05), leather("925f36", "d8ac70"))
    m.box("body", "bolsa_fecho", (-7.1, 9.6, -4.5), (-6.1, 10.8, -4.15), brass)

    # bracos dobrados segurando o mapa
    for bone, sx in (("rightArm", -1), ("leftArm", 1)):
        box = arm(m, bone)
        piv = [sx * 6.6, 17.4, 0]
        box("manga", 4.9, 8.1, 16.4, 22.4, -1.7, 1.7, coat)
        box("antebraco", 5.0, 7.9, 12.8, 17.6, -1.5, 1.4, coat, [58, 0, 0], piv)
        box("punho", 4.8, 8.1, 12.4, 14.2, -1.75, 1.65, leather("7a5a30", "c8a468"), [58, 0, 0], piv)
        box("mao", 4.9, 7.7, 10.4, 12.6, -1.5, 1.4, flat("dca880"), [58, 0, 0], piv)

    # mapa aberto, levemente inclinado, com as duas pontas enroladas
    tilt = dict(rot=[0, 0, 11], pivot=[0, 15, -6.6])
    chart = pixmap([
        "eeeeeeeeeeeeeeeeeeee",
        "epppppppppppppppppPe",
        "eppkkpppppppppRpppPe",
        "epkpppkkppppppppppPe",
        "epppppppkppkkkppppPe",
        "eppppppppkkpppkppPPe",
        "epppbbppppppppkppPPe",
        "eppbbppppxpxppppkPPe",
        "epppppppppxpppppkPPe",
        "eppkkkpppxpxpppPPPPe",
        "ePPPPPPPPPPPPPPPPPPe",
        "eeeeeeeeeeeeeeeeeeee",
    ], {"e": "9a7c4c", "p": "e2cc96", "P": "c8ac74", "k": "7a5a34", "b": "7d9086", "x": "a4402c", "R": "a4402c"})
    m.box("body", "mapa", (-4.4, 11.9, -6.9), (4.4, 17.3, -6.4), per(paper("c8ac74"), north=chart), **tilt)
    roll_p = per(paper("d6bc86"), up=scroll_end(), down=scroll_end())
    m.box("body", "mapa_rolo_r", (-5.6, 11.4, -7.5), (-4.1, 17.8, -6.0), roll_p, **tilt)
    m.box("body", "mapa_rolo_l", (4.1, 11.6, -7.5), (5.6, 18.0, -6.0), roll_p, **tilt)
    m.box("body", "mapa_dobra", (-.8, 16.8, -7.0), (4.2, 17.8, -6.3), paper("eedaa8"), **tilt)

    # porta-mapas as costas, inclinado para o ombro direito
    lean = dict(rot=[0, 0, 13], pivot=[-3, 14, 5])
    case = worn(leather("73512f", "b89058"))
    m.box("body", "tubo", (-6.4, 11.0, 3.2), (-1.0, 23.0, 7.4), case, **lean)
    m.box("body", "tubo_boca", (-6.7, 22.4, 3.0), (-.7, 24.0, 7.6), leather("8c6038", "d0a870"), **lean)
    m.box("body", "tubo_base", (-6.6, 10.2, 3.1), (-.8, 11.6, 7.5), leather("5a3a22", "a8804c"), **lean)
    m.box("body", "tubo_cinta", (-6.6, 16.4, 3.1), (-.8, 17.8, 7.6), strap, **lean)
    for n, x0, x1, top, z0, z1 in (("a", -6.0, -3.8, 31.4, 3.6, 5.6), ("b", -3.6, -1.4, 29.6, 4.4, 6.8),
                                   ("c", -5.4, -3.4, 27.8, 5.6, 7.2)):
        m.box("body", f"rolo_{n}", (x0, 22.6, z0), (x1, top, z1), per(paper(), up=scroll_end()), **lean)
        m.box("body", f"rolo_{n}_fita", (x0 - .1, top - 2.6, z0 - .1), (x1 + .1, top - 1.8, z1 + .1),
              leather("9c3b2e", "d88060"), **lean)
    m.box("body", "tubo_alca", (-4.0, 21.6, 2.4), (-2.6, 22.8, 3.6), strap)

    # cabeca
    m.box("body", "pescoco", (-2.2, 22.4, -1.9), (2.2, 23.6, 1.9), flat("b07c58"))
    face = pixmap([
        "hhhhhhhhhhhhhhhhhh",
        "hhhhhhhhhhhhhhhhhh",
        "hhhhhhhhhhhhhhhhhh",
        "hhhhhhhhhhhhhhhhhh",
        "hhhhhhhshhhhhhhhhh",
        "hhhsssssssshhsshhh",
        "hhsssssssssssssshh",
        "hhsBBBBsssssBBBBhh",
        "hhssssssssssssssSh",
        "hhssWEEsssssEEWsSh",
        "hhssEEEsssssEEEsSh",
        "hhsssssssSssssssSh",
        "hhsccssssSSssscchh",
        "hhssssssssssssssSh",
        "hSssssMMMMMMssssSh",
        "hSsssssLLLLsssssSh",
    ], {"h": HAIR, "s": SKIN, "S": "b8825e", "B": "3a2214", "W": "f4e8d8", "E": "2c180e", "c": "d48a6c",
        "M": "8a4434", "L": "c08068"})
    face = glint([".................."] * 9 + ["....w.......w....."] + [".................."] * 6,
                 {"w": "fff4e4"}, face)
    m.box("head", "cabeca", (-4.5, 23.4, -4.2), (4.5, 31.4, 4.2), per(skin, north=face, south=locks, up=locks, east=locks, west=locks))
    m.box("head", "nariz", (-.8, 25.6, -4.7), (.8, 26.9, -4.2), flat("c28a66", False))
    m.box("head", "cabelo_topo", (-4.9, 30.8, -4.4), (4.9, 32.6, 4.6), locks)
    m.box("head", "cabelo_coroa", (-3.8, 32.4, -3.2), (3.8, 33.3, 3.8), locks)
    m.box("head", "cabelo_tras", (-4.9, 25.0, 3.2), (4.9, 31.2, 4.9), locks)
    m.pair(("head", "head"), "cabelo_lado", (-5.0, 26.2, -2.6), (-4.4, 31.2, 3.4), locks)
    m.pair(("head", "head"), "mecha_frente", (-5.0, 23.6, -4.55), (-3.9, 30.9, -3.4), locks)
    m.pair(("head", "head"), "mecha_ponta", (-4.7, 22.6, -4.5), (-3.8, 23.6, -3.6), locks)
    m.box("head", "franja", (-4.4, 30.2, -4.6), (-.6, 31.0, -4.2), locks)
    # rabo de cavalo baguncado, caindo atras do ombro direito
    m.box("head", "coque", (-4.6, 24.2, 3.6), (-.4, 28.0, 6.4), locks)
    m.box("head", "coque_fita", (-4.5, 23.4, 4.0), (-1.4, 24.6, 6.2), leather("9c3b2e", "d88060"))
    m.box("head", "rabo", (-7.6, 20.4, 1.0), (-4.2, 25.0, 3.6), locks, rot=[0, 0, -10], pivot=[-4, 24, 2.3])
    m.box("head", "rabo_ponta", (-8.0, 18.0, 1.1), (-5.4, 20.8, 3.2), locks, rot=[0, 0, -8], pivot=[-6, 20, 2.3])

    # oculos de latao erguidos na testa
    lens = pixmap(["gggggggg", "gGGGGGGg", "gGwwllGg", "gGwllllG", "gGlllddg", "gGGGGGGg", "gggggggg"],
                  {"g": "dcae54", "G": "7a5424", "w": "e4f6e8", "l": "8ca894", "d": "587468"}, glow="w")
    m.pair(("head", "head"), "oculo", (-4.3, 29.2, -5.7), (-.7, 32.4, -4.3), per(metal("b8883c"), north=lens))
    m.box("head", "oculo_ponte", (-.8, 30.4, -5.2), (.8, 31.3, -4.3), brass)
    m.pair(("head", "head"), "oculo_tira", (-5.25, 30.0, -4.6), (-4.8, 31.4, 4.8), strap)
    m.box("head", "oculo_tira_nuca", (-5.0, 30.0, 4.7), (5.0, 31.4, 5.15), strap)
    espelhar(m)
    write(m, "npc_herdeiro_r1", metals=("fivela", "alca_fivela", "tiracolo_fivela", "bolsa_fecho", "oculo_l",
                                        "oculo_r", "oculo_ponte"))


def lip(h):
    """degrau do capuz: borda de cima clara e sombra embaixo, para os tres degraus se separarem."""
    base, c = fall(h, False), hexc(h)

    def p(f, u, v, W, H):
        if f not in ("up", "down") and v == H - 1:
            return tone(c, -.45)
        if f not in ("up", "down") and v == 0:
            return tone(c, .2)
        return base(f, u, v, W, H)
    return p


def ridge(h):
    """dobra em relevo: crista clara no meio, flancos escuros."""
    c = hexc(h)

    def p(f, u, v, W, H):
        if f in ("east", "west", "down"):
            return tone(c, -.55)
        if f == "up":
            return tone(c, .1)
        col = tone(c, .24) if u == 0 else (tone(c, -.45) if u == W - 1 else tone(c, .08))
        return tone(col, -.1) if v > H * .7 else col
    return p


# ================================================================ r2 PORTEIRO
def porteiro():
    m = Model()
    skeleton(m)
    m.bone("cloak", "body", (0, 22, 3))
    m.bone("chains", "body", (-4.6, 13.0, -4.0))
    m.bone("lantern", "leftArm", (14.2, 34.2, -5.6))
    SKIN, HOOD = "c29472", "6e5e47"
    skin = flat(SKIN)
    robe = rag("514436")
    robe_d = rag("493d31")
    mant = rag("635440")
    hood = rag(HOOD, None, False)
    hood_d = rag("4c3e2f", None, False)
    strap = leather("6a462a", "b89058")
    beard = strands("c6c2ba", "eeebe2")
    iron = metal("8a8478")
    wd = wood("6e4a2a")
    wd_d = wood("593a20")
    wrap = leather("7c6448", "b4a078")

    # pernas e botas enfaixadas
    m.pair(LEGS, "calca", (-4.0, 4.0, -1.9), (-0.6, 11.4, 1.9), cloth("3e342a"))
    m.pair(LEGS, "bota", (-4.5, 0, -2.6), (-.4, 3.6, 2.4), worn(leather("786248", "a89474")))
    m.pair(LEGS, "biqueira", (-4.4, 0, -4.2), (-.5, 2.2, -2.6), worn(leather("6a5640", "a08c6c")))
    m.pair(LEGS, "faixa", (-4.7, 2.6, -2.8), (-.2, 3.5, 2.6), wrap)

    # tunica longa e esfarrapada
    m.box("body", "quadril", (-4.2, 10.6, -2.3), (4.2, 13.0, 2.3), robe_d)
    m.box("body", "torso", (-4.8, 12.8, -2.8), (4.8, 21.8, 2.8), robe)
    m.box("body", "corcunda", (-4.2, 16.4, 2.6), (4.2, 22.6, 4.4), mant)
    for n, x0, x1, y0, z0 in (("a", -5.4, -2.0, 3.4, -3.3), ("b", -2.0, 1.2, 4.6, -3.1), ("c", 1.2, 5.4, 3.0, -3.35)):
        m.box("body", f"saia_{n}", (x0, y0, z0), (x1, 13.2, -2.2), robe if n != "b" else robe_d)
    m.pair(("body", "body"), "saia_lado", (-5.7, 4.0, -2.4), (-4.5, 13.2, 2.8), robe_d)
    m.box("body", "saia_tras", (-5.4, 4.2, 2.2), (5.4, 13.2, 3.4), robe)
    for i, (x, y, z) in enumerate(((-5.2, 1.8, -3.2),)):
        m.box("body", f"farrapo_{i}", (x, y, z), (x + 1.2, y + 2.2, z + .7), robe_d)

    # pelerine sobre os ombros, barra irregular
    m.box("body", "pelerine_peito", (-6.2, 18.8, -3.5), (6.2, 22.8, 3.6), mant)
    m.pair(("body", "body"), "pelerine_ombro", (-8.0, 18.0, -3.0), (-5.6, 22.0, 3.4), mant,
           rot=[0, 0, 8], pivot=[-5.6, 22, 0])
    for n, x, y, w in (("a", -7.6, 16.4, 1.6), ("d", 6.0, 16.0, 1.6)):
        m.box("body", f"pelerine_ponta_{n}", (x, y, -3.45), (x + w, 19.2, -2.8), mant)

    # capa de viagem nas costas (cloak_sway)
    m.box("cloak", "capa_alta", (-6.8, 14.6, 3.7), (6.8, 22.0, 4.9), fall("5e503e", False))
    m.box("cloak", "capa_meio", (-6.6, 8.4, 3.8), (6.6, 15.0, 4.8), patched(fall("564939", False), "73603e", 4, 3))
    m.box("cloak", "capa_baixo", (-6.9, 4.0, 3.9), (6.7, 9.0, 4.95), fall("4e4234"))
    for i, (x, y, w) in enumerate(((-6.6, 1.0, 2.0), (-2.0, 2.0, 2.0), (3.6, .8, 2.2))):
        m.box("cloak", f"capa_tira_{i}", (x, y, 4.2), (x + w, 4.2, 5.0), robe_d)

    # barra rasgada: farrapos de comprimentos diferentes (frente, lados, costas)
    for i, (x0, x1, y0, top, z0, z1) in enumerate((
            (-5.2, -4.2, 1.7, 3.6, -3.3, -2.6), (-3.4, -2.4, 2.5, 3.6, -3.3, -2.6), (-1.6, -.6, 3.0, 4.8, -3.1, -2.4),
            (.2, 1.4, 3.7, 4.8, -3.1, -2.4), (1.7, 2.9, 1.6, 3.2, -3.35, -2.65), (4.0, 5.2, 2.0, 3.2, -3.35, -2.65),
            (-5.7, -4.9, 2.2, 4.2, -1.6, -.2), (-5.7, -4.9, 2.9, 4.2, .9, 2.2), (4.9, 5.7, 2.5, 4.2, -2.0, -.8),
            (4.9, 5.7, 1.9, 4.2, .6, 2.0), (-5.0, -3.6, 2.6, 4.4, 2.5, 3.2), (-1.2, .2, 3.0, 4.4, 2.5, 3.2),
            (2.6, 3.8, 2.3, 4.4, 2.5, 3.2))):
        m.box("body", f"barra_{i}", (x0 - .1, y0 - .4, z0), (x1 + .1, top, z1), robe_d if i % 3 else robe)
    # dobras em relevo nas costas, mais largas embaixo
    for i, (x, low) in enumerate(((-5.4, 4.6), (.2, 4.2), (4.2, 4.9))):
        m.box("cloak", f"dobra_alta_{i}", (x - .5, 14.0, 4.7), (x + .5, 20.6 - (i % 2), 5.4), ridge("7e6c52"))
        m.box("cloak", f"dobra_baixa_{i}", (x - .85, low, 4.75), (x + .85, 14.4, 5.6), ridge("73624a"))

    # cinto, cinturao cruzado, ponteira e argola de chaves
    m.box("body", "cinto", (-5.3, 12.4, -3.6), (5.3, 14.0, 3.6), strap)
    m.box("body", "tiracolo", (-.7, 12.4, -3.95), (.7, 23.0, -3.55), strap, rot=[0, 0, -38], pivot=[0, 17.6, -3.7])
    m.box("body", "fivela", (-.3, 12.0, -4.1), (2.1, 14.4, -3.6),
          pixmap(["bbbbb", "bdddb", "bdbdb", "bdddb", "bbbbb"], {"b": "b49a68", "d": "342416"}))
    m.box("body", "cinto_ponta", (.3, 8.4, -4.0), (1.7, 12.6, -3.5), strap)
    m.box("body", "cinto_ponteira", (.45, 7.0, -4.05), (1.55, 8.4, -3.45), iron)
    key = metal("a8a294")
    brass = metal("b8985a")
    m.box("chains", "argola_topo", (-5.8, 12.0, -4.4), (-3.4, 12.6, -3.8), iron)
    m.box("chains", "argola_base", (-5.8, 9.8, -4.4), (-3.4, 10.4, -3.8), iron)
    m.box("chains", "argola_e", (-5.8, 10.4, -4.4), (-5.2, 12.0, -3.8), iron)
    m.box("chains", "argola_d", (-4.0, 10.4, -4.4), (-3.4, 12.0, -3.8), iron)
    for n, x, ln, paint in (("a", -6.5, 4.4, key), ("b", -4.9, 5.4, brass), ("c", -3.4, 3.8, key)):
        m.box("chains", f"chave_{n}", (x, 9.8 - ln, -4.55), (x + .6, 10.2, -4.05), paint)
        m.box("chains", f"chave_{n}_dente", (x + .6, 9.8 - ln, -4.5), (x + 1.3, 9.8 - ln + 1.2, -4.1), paint)

    # braco direito: mao no cinturao
    box = arm(m, "rightArm")
    piv = [-6.6, 17.6, 0]
    box("manga", 4.9, 8.4, 16.6, 21.6, -1.9, 1.9, robe)
    rot = [50, 0, 24]
    box("antebraco", 5.0, 8.2, 13.4, 18.0, -1.7, 1.6, robe, rot, piv)
    box("boca_manga", 4.7, 8.5, 12.6, 14.6, -2.0, 1.9, robe_d, rot, piv)
    box("farrapo_manga", 6.2, 8.4, 11.2, 14.0, .6, 1.8, robe_d, rot, piv)
    box("mao", 5.3, 7.9, 10.6, 12.8, -1.4, 1.3, skin, rot, piv)
    # braco esquerdo estendido ate o cajado
    box = arm(m, "leftArm")
    box("manga", 4.9, 8.4, 16.6, 21.6, -1.9, 1.9, robe)
    box("antebraco", 6.4, 9.6, 15.6, 18.6, -3.8, 1.0, robe)
    box("boca_manga", 7.3, 10.1, 15.2, 19.0, -4.6, -2.8, robe_d)
    box("mao", 8.6, 11.4, 15.8, 18.4, -6.8, -4.4,
        pixmap(["......", "......", "kk....", "......", "kk....", "......"], {"k": "8a5e44"}, base=skin))

    # cajado torto com gancho e lanterna
    m.box("leftArm", "cajado_pe", (9.6, 0, -6.2), (10.8, 9.0, -5.0), wd)
    m.box("leftArm", "cajado_meio", (9.3, 8.6, -6.2), (10.5, 20.0, -5.0), wd)
    m.box("leftArm", "cajado_alto", (9.7, 19.6, -6.15), (10.9, 28.0, -5.05), wd)
    m.box("leftArm", "cajado_curva", (9.1, 27.4, -6.2), (10.4, 33.0, -5.0), wd)
    m.box("leftArm", "cajado_topo", (9.6, 32.4, -6.15), (11.0, 36.4, -5.05), wd_d)
    m.box("leftArm", "gancho", (11.0, 35.0, -6.1), (14.8, 36.2, -5.1), wd_d)
    m.box("leftArm", "gancho_ponta", (13.6, 34.0, -6.05), (14.8, 35.0, -5.15), wd_d)

    dark = metal("5c4c34")
    glass = pixmap(["ooooooo", "oyyyyyo", "oywwwyo", "oywwwyo", "oywwwyo", "oyyyyyo", "ooooooo"],
                   {"o": "f0982c", "y": "ffc850", "w": "fff2b8"}, glow="oyw")
    m.box("lantern", "lan_argola", (13.8, 32.6, -5.9), (14.6, 34.4, -5.3), iron)
    m.box("lantern", "lan_topo", (13.3, 31.8, -6.4), (15.1, 32.8, -4.8), dark)
    m.box("lantern", "lan_teto", (12.0, 30.8, -7.7), (16.4, 31.9, -3.5), dark)
    m.box("lantern", "lan_vidro", (12.5, 26.8, -7.2), (15.9, 30.8, -4.0), glass)
    for n, x, z in (("a", 12.2, -7.5), ("b", 15.5, -7.5), ("c", 12.2, -4.2), ("d", 15.5, -4.2)):
        m.box("lantern", f"lan_haste_{n}", (x, 26.8, z), (x + .7, 30.8, z + .7), dark)
    m.box("lantern", "lan_base", (12.0, 25.8, -7.7), (16.4, 26.9, -3.5), dark)

    # cabeca projetada para a frente, capuz, rosto velho
    m.box("body", "pescoco", (-2.4, 21.4, -3.4), (2.4, 23.0, 1.0), flat("9c7458"))
    face = pixmap([
        "ssssssssssssssss",
        "sSSSSSSSSSSSSSSs",
        "ssssssssssssssss",
        "ssSSSSSsSSSSSsss",
        "ssssssssssssssss",
        "sSSSSSssssSSSSSs",
        "sskkkkssssskkkks",
        "ssWEEssssssEEWss",
        "sSSSSsssssssSSSs",
        "scssssssssssssss",
        "sSssssssssssssSs",
        "ssssssssssssssss",
        "SSssssssssssssSS",
        "SSSsssssssssssSS",
    ], {"s": SKIN, "S": "9e745a", "k": "4e3426", "W": "e8dccc", "E": "2e1c12", "c": "b47a60"})
    face = glint(["................"] * 7 + ["....w......w...."] + ["................"] * 6, {"w": "fff0d8"}, face)
    m.box("head", "cabeca", (-4.0, 22.6, -5.6), (4.0, 29.6, 2.2), per(skin, north=face))
    m.pair(("head", "head"), "sobrancelha", (-3.3, 26.8, -6.0), (-.9, 27.5, -5.6), strands("cfcbc2", "f2efe6"),
           rot=[0, 0, -8], pivot=[-2, 27.2, -5.8])
    m.box("head", "nariz", (-1.0, 23.9, -6.7), (1.0, 26.4, -5.6), flat("c08a6a"))
    m.pair(("head", "head"), "bigode", (-3.4, 22.6, -6.5), (-.3, 24.1, -5.5), beard,
           rot=[0, 0, 16], pivot=[-.3, 23.6, -6])
    m.pair(("head", "head"), "costeleta", (-4.2, 20.8, -5.9), (-2.8, 25.4, -4.4), beard)
    m.box("head", "barba_alta", (-2.9, 19.6, -6.0), (2.9, 22.8, -3.8), beard)
    m.box("head", "barba_meio", (-2.2, 17.0, -5.8), (2.2, 19.8, -4.0), beard)
    m.box("head", "barba_baixa", (-1.7, 15.0, -5.5), (1.5, 17.2, -4.2), beard)
    m.box("head", "barba_ponta", (-.8, 13.6, -5.25), (.6, 15.2, -4.45), beard)
    # capuz
    m.box("head", "capuz_topo", (-4.3, 29.3, -5.6), (4.3, 31.0, 3.6), fall(HOOD, False),
          rot=[-7, 0, 0], pivot=[0, 30, -1])
    m.pair(("head", "head"), "capuz_ombro", (-5.0, 28.6, -5.3), (-3.6, 30.4, 3.4), hood,
           rot=[0, 0, -18], pivot=[-4.4, 29.6, 0])
    m.box("head", "capuz_aba", (-4.4, 29.0, -6.5), (4.4, 30.5, -5.4), hood_d)
    m.pair(("head", "head"), "capuz_lado", (-5.4, 22.4, -4.6), (-3.9, 29.0, 3.4), hood)
    m.pair(("head", "head"), "capuz_borda", (-5.2, 23.6, -5.9), (-3.9, 29.6, -4.5), hood_d)
    m.pair(("head", "head"), "capuz_queda", (-5.8, 20.4, -2.4), (-3.6, 22.8, 3.6), hood)
    m.box("head", "capuz_tras", (-4.8, 21.6, 1.8), (4.8, 30.2, 4.4), hood)
    m.box("head", "capuz_bico", (-2.8, 23.2, 4.2), (2.8, 29.6, 5.8), hood)
    m.box("head", "capuz_bico_ponta", (-1.6, 20.8, 4.4), (1.6, 23.4, 5.4), hood_d)
    # ponta macia caida: tres degraus centrados, recuando e descendo
    m.box("head", "capuz_queda_1", (-3.4, 29.8, -2.0), (3.4, 31.8, 5.2), lip("7a6950"))
    m.box("head", "capuz_queda_2", (-2.3, 28.4, 4.6), (2.3, 30.6, 7.6), lip("74634c"))
    m.box("head", "capuz_queda_3", (-1.2, 25.8, 6.8), (1.2, 29.2, 9.2), lip("6e5e47"))
    espelhar(m)
    write(m, "npc_herdeiro_r2", metals=("fivela", "cinto_ponteira", "argola", "chave", "lan_argola", "lan_topo",
                                        "lan_teto", "lan_haste", "lan_base"))


def studded():
    """cravo de ferro: brilho no canto, sombra embaixo (le mesmo com 2 px)."""
    c = hexc("c9c5bd")

    def p(f, u, v, W, H):
        if u == 0 and v == 0:
            return tone(c, .6)
        return tone(c, -.45) if v == H - 1 and H > 1 else c
    return p


def wrapped():
    """punho enrolado em tiras de couro claro/escuro."""
    c = hexc("9a6a40")

    def p(f, u, v, W, H):
        return tone(c, -.5) if (u + v) % 3 == 0 else tone(c, .08 if u == 0 else -.04)
    return p


# ================================================================ r5 GUARDA
def guarda():
    m = Model()
    skeleton(m)
    m.bone("cloak", "body", (0, 22.5, 3.2))
    SKIN = "c4906a"
    skin = flat(SKIN)
    iron = steel("8a8581")
    iron_l = steel("aaa5a0")
    iron_d = steel("585350", "603a28")
    chain = mail("423e3b")
    plate_chest = steel("bab5af")
    plate_shin = steel("9c9792")
    hide = worn(leather("7c4e30", "c09060"))
    strap = leather("5e3a22", "b08850")
    red = fall("7a2c26", False)
    red_r = fall("6a241e")
    brass = metal("c29a50")
    wd = wood("68452a")
    stud = studded()

    # pernas: grevas, joelheiras, botas reforcadas
    m.pair(LEGS, "calca", (-4.6, 4.6, -2.1), (-.4, 11.4, 2.1), cloth("46382e"))
    m.pair(LEGS, "bota", (-4.8, .6, -2.5), (-.35, 4.8, 2.5), hide)
    m.pair(LEGS, "sola", (-4.95, 0, -4.1), (-.2, .7, 2.7), flat("2a1c14", False))
    m.pair(LEGS, "biqueira", (-4.7, .7, -4.0), (-.45, 2.8, -2.5), iron_d)
    m.pair(LEGS, "cano", (-5.05, 4.4, -2.75), (-.2, 5.8, 2.75), strap)
    m.pair(LEGS, "greva", (-4.3, 1.8, -3.0), (-.8, 4.4, -2.5), plate_shin)
    m.pair(LEGS, "joelheira", (-4.6, 5.6, -3.2), (-.6, 8.4, -1.9), plate_shin)

    # quadril: cota de malha, panos vermelhos, escarcelas
    m.box("body", "malha", (-5.0, 7.8, -2.6), (5.0, 13.4, 2.6), chain)
    m.box("body", "malha_ponta", (-2.0, 6.4, -2.8), (2.0, 7.9, -1.8), chain)
    m.pair(("body", "body"), "pano", (-5.8, 6.2, -3.4), (-3.2, 11.0, 2.9), red_r)
    for n, y0, y1, z in (("alta", 10.6, 13.0, -3.6), ("baixa", 8.6, 10.8, -3.85)):
        m.pair(("body", "body"), f"escarcela_{n}", (-5.3, y0, z), (-1.9, y1, -2.5), iron)
    m.pair(("body", "body"), "escarcela_lado", (-6.0, 9.6, -2.2), (-5.0, 13.0, 2.2), iron_d)
    m.box("body", "escarcela_tras", (-4.6, 9.4, 2.4), (4.6, 13.0, 3.3), iron_d)

    # tronco: peitoral, gorjal, cintos
    m.box("body", "torso", (-5.4, 13.2, -2.9), (5.4, 22.4, 2.9), chain)
    m.box("body", "peitoral", (-4.8, 17.0, -3.8), (4.8, 22.0, -2.9), plate_chest)
    m.box("body", "peitoral_quilha", (-.6, 17.2, -4.15), (.6, 21.6, -3.8), plate_chest)
    m.box("body", "ventre", (-4.4, 14.6, -3.6), (4.4, 17.2, -2.9), iron)
    m.box("body", "costas", (-4.8, 15.0, 2.9), (4.8, 22.0, 3.6), iron_d)
    m.box("body", "gorjal", (-4.0, 21.4, -3.6), (4.0, 23.2, 3.2), iron_d)
    m.pair(("body", "body"), "gola_vermelha", (-5.0, 21.6, -3.3), (-3.6, 23.4, 3.0), red)
    m.box("body", "cinto", (-5.7, 13.0, -4.0), (5.7, 14.8, 3.8), strap)
    m.box("body", "fivela", (-1.3, 12.7, -4.5), (1.3, 15.1, -4.0),
          pixmap(["bbbbb", "bdddb", "bdbbb", "bdddb", "bbbbb"], {"b": "d2aa5c", "d": "3a2616"}))
    thin = flat("4a2c1a", False)
    m.box("body", "tiracolo", (-.45, 13.8, -4.3), (.45, 23.2, -3.85), thin, rot=[0, 0, -40], pivot=[0, 18.4, -4.3])
    m.box("body", "tiracolo_fivela", (-.25, 18.3, -4.55), (.95, 19.5, -4.25),
          pixmap(["gg", "gd"], {"g": "d2aa5c", "d": "3a2616"}), rot=[0, 0, -40], pivot=[.45, 18.8, -4.4])

    # espada embainhada no quadril esquerdo, cruzando a frente: bainha escura com bocal/anel/ponteira + punho
    lean = dict(rot=[0, 0, 36], pivot=[4.2, 10.8, -5])
    m.box("body", "bainha", (2.9, 1.6, -5.5), (4.5, 10.8, -4.5), flat("2c201c"), **lean)
    m.box("body", "bainha_ponteira", (2.95, .4, -5.6), (4.45, 2.2, -4.4), iron_l, **lean)
    m.box("body", "bainha_anel", (2.7, 6.4, -5.65), (4.7, 7.2, -4.4), iron_l, **lean)
    m.box("body", "bainha_bocal", (2.65, 9.4, -5.65), (4.75, 10.8, -4.4), iron_l, **lean)
    m.box("body", "guarda_mao", (1.0, 10.8, -5.75), (6.4, 11.7, -4.35), plate_chest, **lean)
    m.box("body", "punho_espada", (3.1, 11.7, -5.4), (4.3, 15.2, -4.6), wrapped(), **lean)
    m.box("body", "pomo", (2.8, 15, -5.65), (4.6, 16.8, -4.35), metal("c29a50"), **lean)

    # capa vermelha, caindo pelo lado esquerdo
    m.box("cloak", "capa_alta", (-4.6, 15.0, 3.7), (6.8, 22.6, 4.7), red)
    m.box("cloak", "capa_meio", (-3.8, 9.0, 4.0), (8.2, 15.4, 5.0), red)
    m.box("cloak", "capa_baixo", (-3.2, 4.6, 4.3), (8.8, 9.4, 5.3), red_r)
    for i, (x, y, w) in enumerate(((-2.8, 2.8, 2.0), (1.6, 3.4, 2.2), (6.4, 2.4, 2.0))):
        m.box("cloak", f"capa_tira_{i}", (x, y, 4.4), (x + w, 4.8, 5.2), red_r)
    m.box("cloak", "capa_aba", (5.8, 7.0, 2.6), (9.0, 19.0, 3.6), red_r, rot=[0, 0, 7], pivot=[6, 19, 3])

    # bracos: malha, ombreiras, bracadeiras, manoplas
    for bone, sx in (("rightArm", -1), ("leftArm", 1)):
        box = arm(m, bone)
        piv = [sx * 7.4, 17.4, 0]
        rot = [62, 0, 0] if sx < 0 else [16, 0, 0]
        box("manga", 5.4, 8.8, 16.0, 21.6, -1.8, 1.8, chain)
        box("antebraco", 5.8, 8.8, 13.0, 17.2, -1.5, 1.5, hide, rot, piv)
        box("braçal", 5.6, 9.1, 13.4, 16.0, -1.8, 1.8, iron, rot, piv)
        box("manopla", 5.6, 9.0, 10.0, 12.6, -1.7, 1.7, leather("6a422a", "b08456"), rot, piv)
        box("manopla_punho", 5.4, 9.3, 12.2, 13.4, -1.95, 1.95, strap, rot, piv)
    # ombreira direita de ferro, menor
    box = arm(m, "rightArm")
    box("ombreira", 4.8, 10.0, 20.6, 24.4, -3.1, 3.1, iron, [0, 0, 8], [-5, 22, 0])
    box("ombreira_lamina", 6.2, 10.3, 18.6, 20.8, -2.7, 2.7, iron_d, [0, 0, 8], [-5, 22, 0])
    # ombreira esquerda de couro, grande e cravejada
    box = arm(m, "leftArm")
    kw = ([0, 0, -10], [5, 22, 0])
    pad = worn(leather("8a5832", "c89864"))
    box("ombreira", 5.0, 11.4, 20.4, 25.2, -3.8, 3.8, pad, *kw)
    box("ombreira_topo", 5.8, 10.4, 25.0, 26.2, -3.0, 3.0, pad, *kw)
    box("ombreira_lamina", 6.6, 11.8, 17.8, 20.6, -3.3, 3.3, worn(leather("744626", "b88a58")), *kw)
    box("ombreira_aro", 4.9, 12.0, 20.0, 20.9, -4.0, 4.0, iron_d, *kw)
    # cravos: frente, costas, lado de fora e topo
    for n, a, y in (("a", 5.8, 23.0), ("b", 7.8, 23.0), ("c", 9.8, 23.0), ("d", 7.6, 18.4), ("e", 9.8, 18.4)):
        z = 3.8 if y > 20 else 3.3
        box(f"cravo_{n}", a, a + 1.1, y, y + 1.1, -z - .55, -z, stud, *kw)
        box(f"cravo_tras_{n}", a, a + 1.1, y, y + 1.1, z, z + .55, stud, *kw)
    for n, z in (("a", -2.5), ("b", -.55), ("c", 1.4)):
        box(f"cravo_fora_{n}", 11.4, 11.95, 22.6, 23.7, z, z + 1.1, stud, *kw)
    for n, a, z in (("a", 6.6, -1.9), ("b", 8.6, -1.9), ("c", 7.6, .8)):
        box(f"cravo_topo_{n}", a, a + 1.1, 26.2, 26.7, z, z + 1.1, stud, *kw)
    # lanca na mao direita
    m.box("rightArm", "lanca_haste", (-10.0, 0, -6.2), (-8.9, 30.0, -5.1), wd)
    m.box("rightArm", "lanca_contraponta", (-10.2, 0, -6.4), (-8.7, 1.6, -4.9), iron_d)
    m.box("rightArm", "lanca_bocal", (-10.25, 29.4, -6.4), (-8.65, 31.8, -4.9), iron_d)
    m.box("rightArm", "lanca_faixa", (-10.4, 28.0, -6.55), (-8.5, 30.0, -4.75), red)
    m.box("rightArm", "lanca_fita_a", (-11.6, 25.4, -6.0), (-10.3, 29.0, -5.4), red_r)
    m.box("rightArm", "lanca_fita_b", (-11.0, 23.8, -5.8), (-10.1, 25.6, -5.2), red_r)
    m.box("rightArm", "lanca_asas", (-11.0, 31.6, -6.0), (-7.9, 32.8, -5.3), iron_d)
    m.box("rightArm", "lanca_folha", (-10.8, 32.6, -5.95), (-8.1, 37.0, -5.35), iron_l)
    m.box("rightArm", "lanca_folha_meio", (-10.2, 36.8, -5.9), (-8.7, 39.4, -5.4), iron_l)
    m.box("rightArm", "lanca_ponta", (-9.8, 39.2, -5.85), (-9.1, 41.2, -5.45), iron_l)
    m.box("rightArm", "lanca_nervura", (-9.75, 32.8, -6.15), (-9.15, 38.2, -5.9), iron)

    # cabeca e elmo aberto
    face = pixmap([
        "kkkkkkkkkkkkkkkkkk",
        "kkkkkkkkkkkkkkkkkk",
        "kkkkkkkkkkkkkkkkkk",
        "kkkkkkkkkkkkkkkkkk",
        "kkkkkkkkkkkkkkkkkk",
        "kkkkSSSSSSSSSSkkkk",
        "kkkSSSSSSSSSSSSkkk",
        "kkkSBBBBSSBBBBSkkk",
        "kkksWEEssssEEWskkk",
        "kkksWEEssssEEWskkk",
        "kkksssssSsssssskkk",
        "kkksssssSSssssskkk",
        "kkkssssssssssssSkk",
        "kkkSssMMMMMMssSkkk",
        "kkkSSMssssssMSSkkk",
        "kkkSSSSSSSSSSSSkkk",
    ], {"k": "2c1c14", "s": SKIN, "S": "9c6a4c", "B": "3a2014", "W": "efe2d0", "E": "241208", "M": "6a3426"})
    face = glint([".................."] * 8 + [".....w......w....."] + [".................."] * 7, {"w": "fff0d8"}, face)
    m.box("head", "cabeca", (-4.4, 23.2, -4.1), (4.4, 31.0, 4.1), per(skin, north=face, south=iron, up=iron))
    m.box("head", "nariz", (-.8, 25.3, -4.6), (.8, 27.0, -4.1), flat("b47c5a", False))
    m.box("head", "elmo_testa", (-5.0, 27.9, -5.0), (5.0, 31.4, -3.9), iron_l)
    m.box("head", "elmo_aro", (-5.15, 27.8, -5.2), (5.15, 28.8, -4.9), iron_d)
    m.box("head", "elmo_nasal", (-.7, 26.4, -5.35), (.7, 31.6, -4.95), iron_l)
    m.pair(("head", "head"), "elmo_face", (-5.0, 23.0, -5.0), (-2.9, 28.8, -3.6), iron)
    m.pair(("head", "head"), "elmo_lado", (-5.1, 23.2, -3.8), (-4.2, 31.2, 4.4), iron)
    m.box("head", "elmo_nuca", (-4.8, 23.0, 3.7), (4.8, 31.2, 4.8), iron)
    m.box("head", "elmo_nuca_aba", (-5.3, 22.6, 3.4), (5.3, 24.2, 5.3), iron_d)
    m.box("head", "elmo_topo", (-4.8, 30.9, -4.7), (4.8, 32.4, 4.5), iron_l)
    m.box("head", "elmo_cume", (-3.6, 32.2, -3.6), (3.6, 33.2, 3.4), iron)
    m.box("head", "elmo_crista", (-.8, 31.2, -5.15), (.8, 33.8, 4.9), iron_d)
    espelhar(m)
    write(m, "npc_herdeiro_r5", metals=("fivela", "tiracolo_fivela", "biqueira", "greva", "joelheira", "escarcela",
                                        "peitoral", "ventre", "costas", "gorjal", "malha", "torso", "bainha_ponteira",
                                        "guarda_mao", "pomo", "bainha_anel", "bainha_bocal", "braçal", "ombreira_aro", "ombreira_lamina_r",
                                        "ombreira_r", "cravo", "lanca_contraponta", "lanca_bocal", "lanca_asas",
                                        "lanca_folha", "lanca_ponta", "lanca_nervura", "elmo"))


if __name__ == "__main__":
    cartografa()
    porteiro()
    guarda()
