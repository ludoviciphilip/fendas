#!/usr/bin/env python3
"""Fonte dos NPCs Ventano de vila: mercador (r0), missoes (r2) e guarda (r5), seguindo as
figuras 1, 3 e 6 de docs/concept/ref_raw/ventano_lineup_1.webp (a imagem vale mais que o texto).

Mesma escala, pintura e empacotador do Oraculo (build_npc_santuario.py).
Frente = -Z, direita do personagem = -X, 2 px por unidade.
Bones extras usam as animacoes compartilhadas de art_npcs.py: mantle (mantle_flutter),
cloak (cloak_sway), lantern (sino da r2), tail (flamula da r5), core (astrolabio da r0).
Rodar: /usr/bin/python3 art/blockbench/build_npc_ventano.py
"""
import math

from build_npc_santuario import (Model, bracer, cloth, feathers, flat, hair, hexc, laces, leather, metal,
                                 per, pixmap, plume, skeleton, tone, wood, worn, write)

TEAL, TEAL_D, TEAL_L, SAGE = "3f7876", "2e595d", "5d9691", "68836f"
CREAM, TAN, RUST, GOLD = "d8caa2", "b9a27a", "a85a36", "d0a04a"
BROWN, BROWN_D, LEATHER, GLOW = "65503c", "443228", "7a4e30", "a8ecf0"


# ---------------------------------------------------------------- pecas
def braid(h="4a3020"):
    """tranca: gomos em V."""
    c = hexc(h)

    def p(f, u, v, W, H):
        k = (v + abs(u - (W - 1) // 2)) % 4
        col = tone(c, (.24, .08, -.06, -.38)[k])
        if u in (0, W - 1) and W > 2:
            col = tone(col, -.2)
        return col
    return p


def row_braid(h="4a3020"):
    """tranca rasteira no topo da cabeca (corre de frente para tras)."""
    c = hexc(h)

    def p(f, u, v, W, H):
        a, b = (v, u) if f in ("up", "down") else (u, v)
        k = (a + abs(b - 1)) % 4
        col = tone(c, (.22, .06, -.08, -.36)[k])
        return tone(col, -.12) if f not in ("up", "down") else col
    return p


def trimmed(h, trim=CREAM, sides=True, point=False):
    """pano com barra clara nas bordas."""
    base, t = worn(cloth(h), -.14, .08), hexc(trim)

    def p(f, u, v, W, H):
        if f in ("north", "south"):
            if v == H - 1 or (sides and u in (0, W - 1)):
                return tone(t, -.24)
            if v == H - 2 or (sides and u in (1, W - 2) and W > 5):
                return tone(t, -.02)
            if point and H > 8 and v >= H - 7 and abs(u - (W - 1) / 2) <= (H - 4 - v) + 1 \
                    and abs(u - (W - 1) / 2) >= (H - 4 - v) - .1:
                return tone(t, -.08)
        return base(f, u, v, W, H)
    return p


def twotone(h, tip):
    """pena curta de ponta colorida (franja das capas)."""
    c, t = hexc(h), hexc(tip)

    def p(f, u, v, W, H):
        col = t if v >= H * .62 else c
        if W > 2 and u == (W - 1) // 2 and v < H - 2:
            col = tone(col, .3)
        elif u in (0, W - 1) and W > 2:
            col = tone(col, -.28)
        elif v % 3 == 2:
            col = tone(col, -.14)
        if v == H - 1:
            col = tone(col, -.25)
        return col
    return p


def arm(m, sx, ang, sleeve, fore, cuff, hand, sleeve_end=None, band=None):
    """braco: ombro reto + antebraco girado no cotovelo (ang = graus para a frente)."""
    bone, side = ("rightArm", "r") if sx < 0 else ("leftArm", "l")

    def box(n, a, b, y0, y1, z0, z1, paint, rot=None, pivot=None):
        m.box(bone, f"{n}_{side}", (min(a * sx, b * sx), y0, z0), (max(a * sx, b * sx), y1, z1), paint, rot, pivot)
    piv, rot = [sx * 7, 17, 0], [ang, 0, 0]
    box("braco", 5.2, 8.6, 16.2, 22, -1.7, 1.7, sleeve)
    if sleeve_end:
        box("manga_boca", 5.0, 9.0, 15.8, 18.2, -2.0, 2.0, sleeve_end, rot, piv)
    box("antebraco", 5.7, 8.3, 13.2, 17.2, -1.3, 1.3, fore, rot, piv)
    box("bracadeira", 5.4, 8.6, 12.2, 14.9, -1.65, 1.65, cuff, rot, piv)
    if band:
        box("aro", 5.25, 8.75, 14.3, 15.1, -1.8, 1.8, band, rot, piv)
    box("mao", 5.5, 8.5, 9.9, 12.4, -1.6, 1.5, hand, rot, piv)


def grip(ang, d=5.9):
    """(y, z) do centro da mao para um antebraco a `ang` graus."""
    a = math.radians(ang)
    return 17 - d * math.cos(a), -d * math.sin(a)


def drape(m, bone, name, x0, x1, y, z, segs, paint, t=.8):
    """capa em segmentos encadeados; cada (comprimento, graus) abre mais para tras."""
    for i, (ln, ang, dx) in enumerate(segs):
        m.box(bone, f"{name}{i}", (x0 - dx, y - ln - .3, z - t / 2), (x1 + dx, y + .2, z + t / 2), paint,
              rot=[-ang, 0, 0], pivot=[0, y, z])
        a = math.radians(ang)
        y, z = y - ln * math.cos(a), z + ln * math.sin(a)
    return y, z


def legs_boots(m, pants, boot, cuff, toe):
    legs = ("rightLeg", "leftLeg")
    m.pair(legs, "calca", (-4.4, 4.6, -2.1), (-.5, 11.4, 2.1), pants)
    m.pair(legs, "bota", (-4.5, 0, -2.4), (-.5, 3.8, 2.4), boot)
    m.pair(legs, "biqueira", (-4.4, 0, -3.7), (-.6, 2.4, -2.4), toe)
    m.pair(legs, "cano", (-4.75, 3.6, -2.65), (-.3, 5.3, 2.65), cuff)


def shoulder_feathers(m, c1=TEAL, c2=TEAL_L, long=False):
    """capelete de penas em tres andares sobre os ombros + pontas soltas."""
    pr = ("body", "body")
    m.pair(pr, "pelerine_a", (-7.0, 21.2, -3.3), (-2.6, 23.4, 3.3), feathers(c2, CREAM),
           rot=[0, 0, 12], pivot=[-2.6, 23, 0])
    m.pair(pr, "pelerine_b", (-8.9, 19.2, -3.0), (-4.6, 21.6, 3.2), feathers(c1, TAN),
           rot=[0, 0, 20], pivot=[-5, 21.6, 0])
    for n, x, y, z, a, col, tip in (("p1", -9.0, 17.8, -2.7, -20, c1, TAN), ("p3", -5.6, 19.6, -3.6, -6, c2, RUST)):
        ln = 4.6 if long else 3.6
        m.pair(pr, f"pena_ombro_{n}", (x, y - ln + 1.6, z), (x + 1.7, y + 1.8, z + .6), twotone(col, tip),
               rot=[0, 0, a], pivot=[x + .85, y + 1.8, z])


def neck(m, skin):
    m.box("body", "pescoco", (-2.4, 22.2, -2.0), (2.4, 23.5, 2.0), flat(tone_hex(skin, -.22)))


def tone_hex(h, f):
    return "%02x%02x%02x" % tone(hexc(h), f)


FACE_PAL = {"h": "3f281a", "H": "5c3c26", "W": "f6ecdc", "E": "1c100a", "p": GLOW, "B": "24130b"}


def face(rows, skin, extra=None):
    pal = dict(FACE_PAL, s=skin, S=tone_hex(skin, -.2), L=tone_hex(skin, .18), M="6a3428", m="9a5444")
    if extra:
        pal.update(extra)
    assert len(rows) == 16 and all(len(r) == 18 for r in rows), [len(r) for r in rows]
    return pixmap(rows, pal, glow="p")


def head(m, front, skin, side_paint, top_paint):
    m.box("head", "cabeca", (-4.5, 23.2, -4.2), (4.5, 31.2, 4.2),
          per(flat(skin), north=front, south=side_paint, up=top_paint))
    m.box("head", "nariz", (-.9, 25.9, -4.75), (.9, 27.3, -4.2), flat(tone_hex(skin, -.08), False))


def tattoo_skin(skin, rows):
    return pixmap(rows, {"p": GLOW}, glow="p", base=flat(skin))


SWIRL = ["......", ".ppp..", ".p..p.", "..p.p.", "..pp..", "......", ".pp...", "...pp.", "......"]


def feather_prop(m, bone, name, x, y, z, ang, ln, col, tip):
    kw = dict(rot=[0, 0, ang], pivot=[x + .9, y, z + .3])
    m.box(bone, f"{name}_base", (x, y - .2, z), (x + 1.8, y + ln * .66, z + .6), plume(col, col), **kw)
    m.box(bone, f"{name}_ponta", (x + .35, y + ln * .6, z + .05), (x + 1.45, y + ln, z + .55), flat(tip), **kw)


def mirror(m):
    """As pecas acima sao escritas com o lado esquerdo da figura em -X; no Blockbench (e no jogo)
    quem olha de frente ve +X a esquerda. Espelha tudo: rightArm passa para +X e os props
    ficam do mesmo lado que no concept."""
    m.bones = {n: (par, [-p[0], p[1], p[2]]) for n, (par, p) in m.bones.items()}
    for c in m.cubes:
        a, b = c["frm"], c["to"]
        c["frm"], c["to"] = [-b[0], a[1], a[2]], [-a[0], b[1], b[2]]
        if c["rot"]:
            c["rot"] = [c["rot"][0], -c["rot"][1], -c["rot"][2]]
        if c["pivot"]:
            c["pivot"] = [-c["pivot"][0], c["pivot"][1], c["pivot"][2]]
    return m


# ================================================================ r0 MERCADOR
def mercador():
    m = Model()
    skeleton(m)
    m.bone("mantle", "body", (0, 22.5, 3))
    m.bone("core", "leftArm", (8.2, 23.6, -5.9))
    SKIN, HAIR = "b4825e", "4a3020"
    boot = worn(leather(LEATHER, "b88a5c"))
    legs_boots(m, cloth(BROWN_D), boot, leather("8c6040", "c89864"), laces("6e442a"))
    tunic = worn(cloth(TAN), -.14, .08)
    belt = leather("5a3a26", "b89058")

    # tronco: tunica creme de gola cruzada, casaco teal aberto, tabardo
    m.box("body", "quadril", (-4.7, 10.4, -2.5), (4.7, 13.4, 2.5), cloth(BROWN))
    # gola cruzada lisa: uma aba clara passa por cima da outra, com uma so linha de sombra
    cross = pixmap(["cc......dd", "kcc....ddk", ".kcc..ddk.", "..kccddk..", "...kccdk..", "....kcck..",
                    ".....kcc..", "......kk..", "..........", ".........."],
                   {"c": "cfbe94", "d": "bfae86", "k": "8a704c"}, base=flat("b9a27a", False))
    m.box("body", "torso", (-5.0, 13, -2.8), (5.0, 22.6, 2.8), per(tunic, north=cross))
    m.pair(("body", "body"), "casaco_lapela", (-5.3, 13.4, -3.2), (-3.0, 22.4, -2.8), trimmed(TEAL, TAN))
    m.box("body", "casaco_costas", (-5.3, 11.5, 2.6), (5.3, 22.6, 3.2), cloth(TEAL_D))
    m.box("body", "saia_base", (-4.9, 4.4, -2.7), (4.9, 11.0, 2.7), worn(cloth(BROWN), -.2, .08))
    m.pair(("body", "body"), "casaco_saia", (-5.7, 4.8, -3.5), (-2.1, 12.8, -2.6), trimmed(TEAL),
           rot=[0, 0, -5], pivot=[-3.6, 12.8, -3])
    m.box("body", "casaco_saia_tras", (-5.3, 4.8, 2.5), (5.3, 12.8, 3.4), trimmed(TEAL_D, TAN))
    m.box("body", "tabardo", (-1.9, 6.6, -3.75), (1.9, 12.8, -3.0), trimmed(CREAM, "8a6c44"))
    m.box("body", "cinto", (-5.5, 12.4, -3.9), (5.5, 14.6, 3.5), belt)
    m.box("body", "faixa", (-5.6, 13.9, -4.0), (5.6, 14.9, 3.6), cloth(RUST))
    m.box("body", "fivela", (-1.2, 12.5, -4.4), (1.2, 14.5, -3.9),
          pixmap(["ggggg", "gdddg", "gdgdg", "ggggg"], {"g": "e4b45c", "d": "4a2c1c"}))
    # bolsa de couro (direita dele) e cesto trancado com frascos (esquerda)
    m.box("body", "bolsa", (-8.0, 8.4, -4.4), (-4.0, 12.4, -2.2), leather("80552f", "c89a5c"))
    m.box("body", "bolsa_tampa", (-8.2, 10.8, -4.7), (-3.8, 12.8, -2.2), leather("966838", "dcae6c"))

    def wicker(f, u, v, W, H):
        c = hexc("a67c46")
        col = tone(c, .14 if (u // 2 + v // 2) % 2 else -.18)
        if v == 0:
            col = tone(c, .3)
        if v == H - 1 or u in (0, W - 1):
            col = tone(c, -.38)
        return col
    m.box("body", "cesto", (3.9, 7.8, -5.2), (7.6, 11.2, -2.4), wicker)
    m.box("body", "cesto_borda", (3.7, 10.7, -5.4), (7.8, 11.5, -2.4), leather("8a6034", "c89a5c"))
    m.box("body", "frasco_a", (4.5, 11.3, -4.7), (5.7, 13.2, -3.7),
          pixmap(["kk", "cc", "cc", "cc"], {"k": "6a4428", "c": "b8dcd4"}))
    m.box("body", "frasco_b", (6.0, 11.3, -4.2), (7.1, 12.6, -3.2), flat("e4d8b8"))

    # cachecol e penas nos ombros
    scarf = worn(cloth(TEAL), -.14, .1)
    m.box("body", "cachecol", (-4.2, 21.6, -3.7), (4.2, 23.4, 3.3), scarf)
    shoulder_feathers(m)

    # capa de penas nas costas
    y, z = drape(m, "mantle", "capa", -5.8, 5.8, 22.4, 3.9, [(5.4, 5, 0), (5.2, 10, .5), (4.6, 16, 1.0)],
                 feathers(TEAL_D, TAN))
    for i, x in enumerate((-6.6, -3.2, .2, 3.6)):
        m.box("mantle", f"capa_pena{i}", (x + .1, y - 3.0 + (i % 2), z - .35), (x + 3.1, y + 1.4, z + .35),
              twotone(TEAL if i % 2 else TEAL_D, RUST if i % 2 else CREAM), rot=[-18, 0, 0], pivot=[0, y + 1, z])

    # bracos: rolo de pergaminho na direita, astrolabio erguido na esquerda
    cuff = per(metal(GOLD), north=pixmap(["gggggg", "gdggdg", "ggddgg", "gdggdg", "gggggg"], {"g": "dcae54", "d": "8a5e24"}))
    for sx, ang in ((-1, 72), (1, 108)):
        arm(m, sx, ang, tunic, tattoo_skin(SKIN, SWIRL), cuff, flat(SKIN), sleeve_end=linen_edge(TAN))

    def paper(f, u, v, W, H):
        col = tone(hexc("ecdfba"), .06 if v == 0 else (-.2 if v == H - 1 and H > 1 else 0))
        if f in ("north", "south") and 0 < v < H - 1 and u % 5 in (1, 2) and W > 3:
            col = hexc("8a6a46")
        return col

    def strip(name, pts, wide, z):
        """fita de papel: segmentos finos encadeados pelos pontos (x, y)."""
        for i, ((x0, y0), (x1, y1)) in enumerate(zip(pts, pts[1:])):
            ln = math.hypot(x1 - x0, y1 - y0) + .45
            cx, cy, zz = (x0 + x1) / 2, (y0 + y1) / 2, z + .03 * (i % 2)
            m.box("rightArm", f"{name}{i}", (cx - ln / 2, cy - wide / 2, zz), (cx + ln / 2, cy + wide / 2, zz + .45),
                  paper, rot=[0, 0, round(math.degrees(math.atan2(y1 - y0, x1 - x0)), 1)], pivot=[cx, cy, zz])
    hy, hz = grip(72)
    ly, lz = grip(108)
    pz = round(hz - 1.95, 2)
    # barriga solta entre a mao e o astrolabio
    strip("fita_vao", [(-6.4, hy + .8), (-4.6, hy - .7), (-2.2, hy - 1.4), (.6, hy - 1.0), (3.2, hy + .5),
                       (5.2, hy + 2.3), (6.6, ly + .4)], 1.6, pz)
    # sobra que cai da mao e enrola na ponta
    strip("fita_cai", [(-6.6, hy + .6), (-7.2, hy - 2.0), (-6.6, hy - 4.4), (-7.0, hy - 6.4), (-8.3, hy - 7.2),
                       (-9.3, hy - 6.4), (-8.9, hy - 5.3), (-8.0, hy - 5.6)], 1.3, pz - .1)
    strip("fita_topo", [(-6.4, hy + .8), (-7.6, hy + 2.0), (-8.7, hy + 1.9), (-8.8, hy + 1.0)], 1.0, pz + .05)
    # astrolabio: pe, haste, aro octogonal com raios
    gold = metal(GOLD)
    cx, cy, cz = 8.2, 23.6, round(lz - .2, 2)
    m.box("leftArm", "astro_pe", (6.8, ly + 1.0, cz - 1.3), (9.6, ly + 1.8, cz + 1.3), gold)
    m.box("leftArm", "astro_haste", (7.7, ly - 1.0, cz - .5), (8.7, cy - 2.4, cz + .5), gold)
    for n, ang in (("n", 0), ("no", 45), ("o", 90), ("so", 135), ("s", 180), ("se", 225), ("l", 270), ("ne", 315)):
        m.box("core", f"astro_aro_{n}", (cx - 1.35, cy + 2.55, cz - .5), (cx + 1.35, cy + 3.4, cz + .5), gold,
              rot=[0, 0, ang], pivot=[cx, cy, cz])
    m.box("core", "astro_raio_h", (cx - 4.3, cy - .3, cz - .3), (cx + 4.3, cy + .3, cz + .3), gold)
    m.box("core", "astro_raio_v", (cx - .3, cy - 3.0, cz - .3), (cx + .3, cy + 4.4, cz + .3), gold)
    gem = pixmap(["gggg", "gwcg", "gccg", "gggg"], {"g": "e8bc60", "w": "f4ffff", "c": "5ce8ee"}, glow="wc")
    m.box("core", "astro_gema", (cx - 1.0, cy - 1.0, cz - .9), (cx + 1.0, cy + 1.0, cz + .9), gem)

    # cabeca: tatuagem de vento, trancas rasteiras e duas trancas longas
    front = face([
        "hhhhhhhhhhhhhhhhhh",
        "hhhhHhhhhhhhhHhhhh",
        "hhsssssppppssssshh",
        "hssssppssssppssssh",
        "hsssssssppsssssssh",
        "hsBBBBBBssBBBBBBsh",
        "hsssssssssssssssSh",
        "hssWWEEsssssEEWWsh",
        "hssWWEEsssssEEWWsh",
        "sspSSSSssssSSSSpss",
        "sspsssssssssssspss",
        "ssppssssssssssppss",
        "sssspssMMMMsspssss",
        "sssspssssssssspsss",
        "Ssssssssssssssssss",
        "SSSSSSSSSSSSSSSSSS",
    ], SKIN)
    locks = hair(HAIR, "70492e")
    head(m, front, SKIN, locks, locks)
    neck(m, SKIN)
    m.box("head", "cabelo_topo", (-4.8, 30.6, -4.4), (4.8, 31.8, 4.6), locks)
    for i, x in enumerate((-4.2, -1.9, .5, 2.8)):
        m.box("head", f"rasteira{i}", (x, 31.5, -4.5 + (i % 2) * .2), (x + 1.35, 32.35 - (i % 3 == 0) * .15, 4.2), row_braid(HAIR))
    m.box("head", "cabelo_tras", (-4.9, 24.6, 3.4), (4.9, 31.6, 5.0), locks)
    m.pair(("head", "head"), "cabelo_lado", (-5.0, 28.0, -2.6), (-4.3, 31.6, 3.8), locks)
    for i, x in enumerate((-4.0, -.8, 2.4)):
        m.box("head", f"tranca_nuca{i}", (x, 19.8 - (i % 2), 4.4), (x + 1.5, 29.6, 5.7), braid(HAIR))
    m.pair(("head", "head"), "tranca_frente", (-5.3, 22.6, -4.5), (-3.8, 29.0, -2.8), braid(HAIR))
    m.pair(("head", "head"), "tranca_ponta", (-5.1, 18.2, -4.9), (-3.6, 23.0, -3.6), braid(HAIR))
    m.pair(("head", "head"), "tranca_anel", (-5.25, 21.4, -5.05), (-3.45, 22.7, -3.45), metal(GOLD))
    feather_prop(m, "head", "pena_alta", -6.3, 29.0, .2, 52, 7.2, TEAL, CREAM)
    feather_prop(m, "head", "pena_baixa", -6.2, 28.4, .9, 92, 5.8, CREAM, TEAL_D)
    write(mirror(m), "npc_ventano_r0", metals=("fivela", "astro_", "tranca_anel", "bolsa_trava", "bracadeira"))


def linen_edge(h):
    base, t = cloth(h), hexc(TEAL_D)

    def p(f, u, v, W, H):
        if f not in ("up", "down") and v == H - 2:
            return t
        return base(f, u, v, W, H)
    return p


# ================================================================ r2 MISSOES (sineira)
def sineira():
    m = Model()
    skeleton(m)
    m.bone("mantle", "body", (0, 22.5, 3))
    m.bone("lantern", "body", (-10.4, 36.2, 5.0))
    SKIN, HAIR = "b07c58", "432a1c"
    boot = worn(leather(LEATHER, "b88a5c"))
    legs_boots(m, cloth(BROWN_D), boot, leather("8c6040", "c89864"), laces("6e442a"))
    dress = worn(cloth(SAGE), -.14, .08)
    belt = leather("6a4228", "c09a60")

    m.box("body", "quadril", (-4.7, 10.4, -2.5), (4.7, 13.4, 2.5), cloth(BROWN))
    chevron = pixmap(["..........", "..........", "..........", "c........c", "gc......cg", ".gc....cg.",
                      "c.gc..cg.c", "gc.gccg.cg", "..........", ".........."],
                     {"c": CREAM, "g": TAN}, base=dress)
    m.box("body", "torso", (-4.9, 13, -2.7), (4.9, 22.6, 2.7), per(dress, north=chevron))
    m.box("body", "saia", (-5.0, 4.6, -2.8), (5.0, 11.2, 2.8), worn(cloth(BROWN), -.2, .08))
    m.pair(("body", "body"), "saia_teal", (-5.6, 7.0, -3.3), (-2.2, 12.8, -2.6), trimmed(TEAL, TAN, False),
           rot=[0, 0, -8], pivot=[-3.6, 12.8, -3])
    m.box("body", "tabardo", (-2.2, 6.2, -3.8), (2.2, 12.8, -3.0), trimmed(TEAL, GOLD, True, True))
    for n, x, a, col, tip in (("a", -2.3, -12, CREAM, TAN), ("b", -.75, 0, CREAM, RUST), ("c", .8, 12, CREAM, TAN)):
        m.box("body", f"cinto_pena_{n}", (x, 9.0, -4.25), (x + 1.5, 12.8, -3.7), twotone(col, tip),
              rot=[0, 0, a], pivot=[x + .75, 12.8, -4])
    m.box("body", "cinto", (-5.4, 12.5, -3.8), (5.4, 14.6, 3.0), belt)
    m.box("body", "fivela", (-1.3, 12.6, -4.3), (1.3, 14.4, -3.8),
          pixmap(["ggggg", "gdgdg", "gdgdg", "ggggg"], {"g": "e0b054", "d": "4a2c1c"}))
    m.box("body", "bolsa", (-6.6, 9.0, -4.0), (-3.9, 12.6, -2.0), leather("704a2e", "b89058"))

    # gola, colar de penas, alcas da armacao e penas nos ombros
    m.box("body", "gola", (-3.6, 21.2, -3.4), (3.6, 23.2, 3.0), cloth("77906c"))
    for n, x, y, a in (("a", -2.3, 18.6, -16), ("b", -.7, 17.6, 0), ("c", .9, 18.6, 16)):
        m.box("body", f"colar_pena_{n}", (x, y, -3.75), (x + 1.4, 21.5, -3.2), twotone("f0e8d0", TAN),
              rot=[0, 0, a], pivot=[x + .7, 21.4, -3.5])
    m.pair(("body", "body"), "alca", (-4.6, 14.4, -3.3), (-3.2, 22.8, -2.6), leather("8a5c32", "d0a868"))
    m.pair(("body", "body"), "alca_cima", (-4.6, 22.2, -3.0), (-3.2, 23.4, 4.2), leather("8a5c32", "d0a868"))
    shoulder_feathers(m, long=True)

    # capa de penas longa: caida atras + abas laterais ate o joelho
    y, z = drape(m, "mantle", "capa", -5.6, 5.6, 17.0, 3.8, [(4.6, 9, 0), (4.4, 15, .7), (3.8, 21, 1.4)],
                 feathers(TEAL_D, TAN))
    for i, x in enumerate((-6.0, -1.7, 2.6)):
        m.box("mantle", f"capa_pena{i}", (x + .3, y - 3.0 + (i % 2), z - .35), (x + 3.7, y + 1.4, z + .35),
              twotone(TEAL if i % 2 else TEAL_D, RUST if i % 2 else CREAM), rot=[-22, 0, 0], pivot=[0, y + 1, z])
    for n, x, top, bot, a, z0, col, tip in (("a", -8.0, 18.0, 10.0, -14, 1.4, TEAL, TAN), ("b", -8.6, 15.0, 7.0, -18, .4, TEAL_D, RUST)):
        m.pair(("mantle", "mantle"), f"aba_{n}", (x, bot, z0), (x + 3.0, top, z0 + .9), feathers(col, tip),
               rot=[0, 0, a], pivot=[x + 2, top, z0])

    # armacao de madeira nas costas com o sino de cobre
    wd = wood("7a5230")
    m.pair(("body", "body"), "poste", (-4.6, 9.5, 4.4), (-3.0, 38.4, 5.8), wd)
    m.box("body", "trave", (-13.6, 35.6, 4.25), (6.6, 37.4, 5.95), per(wd, north=planks("7a5230"), south=planks("7a5230")))
    m.box("body", "travessa", (-4.6, 29.6, 4.7), (4.6, 31.0, 5.5), wd)
    m.box("body", "mao_francesa", (-7.6, 32.9, 4.6), (-6.4, 36.2, 5.6), wd, rot=[0, 0, 45], pivot=[-7, 34.6, 5.1])
    m.box("body", "caixa", (-4.0, 13.0, 3.2), (4.0, 23.8, 5.4), per(worn(leather("8a6238", "c89a5c")), south=planks("8a6238")))

    copper = worn(metal("c8743c"), -.2, .16)

    def shine(f, u, v, W, H):
        """sino: cilindro liso (claro a esquerda, sombra a direita) com um friso."""
        c = hexc("bc6830")
        if f in ("up", "down"):
            return tone(c, .15 if f == "up" else -.4)
        t = u / max(1, W - 1)
        col = tone(c, .12 if t < .15 else .48 if t < .32 else .06 if t < .62 else -.2 if t < .85 else -.34)
        if H > 6 and v == H - 3:
            col = tone(col, .3)
        if v == H - 1:
            col = tone(col, -.3)
        return col
    cx, cz = -11.0, 5.1
    m.box("lantern", "sino_elo", (cx - .5, 33.6, cz - .5), (cx + .5, 35.9, cz + .5), metal("8a7a60"))
    m.box("lantern", "sino_argola", (cx - 1.3, 32.6, cz - .8), (cx + 1.3, 34.2, cz + .8), copper)
    m.box("lantern", "sino_coroa", (cx - 2.3, 31.4, cz - 2.3), (cx + 2.3, 32.8, cz + 2.3), shine)
    m.box("lantern", "sino_corpo", (cx - 2.9, 26.2, cz - 2.9), (cx + 2.9, 31.6, cz + 2.9), shine)
    m.box("lantern", "sino_saia", (cx - 3.5, 25.0, cz - 3.5), (cx + 3.5, 27.0, cz + 3.5), shine)
    m.box("lantern", "sino_boca", (cx - 4.2, 23.9, cz - 4.2), (cx + 4.2, 25.2, cz + 4.2),
          per(metal("d8884a"), down=flat("4a2414")))
    m.box("lantern", "badalo_bola", (cx - 1.0, 22.3, cz - 1.0), (cx + 1.0, 24.0, cz + 1.0), metal("7a4828"))

    # bracos nus pintados; marreta de madeira na mao esquerda
    cuff = bracer("5a7468")
    band = metal(GOLD)
    for sx, ang in ((-1, 6), (1, 32)):
        arm(m, sx, ang, tattoo_skin(SKIN, SWIRL), tattoo_skin(SKIN, SWIRL[::-1]), cuff, flat(SKIN), band=band)
    hy, hz = grip(32)
    m.box("leftArm", "marreta_cabo", (6.4, hy - .6, hz - .6), (12.4, hy + .6, hz + .6), wood("6a4428"))
    m.box("leftArm", "marreta_cabeca", (10.8, hy - 2.8, hz - 1.7), (14.0, hy + 2.8, hz + 1.7), per(planks("96683c"), up=flat("a87848")))
    for n, y in (("cima", hy + 2.2), ("baixo", hy - 3.0)):
        m.box("leftArm", f"marreta_aro_{n}", (10.6, y, hz - 1.9), (14.2, y + .8, hz + 1.9), metal("a8a498"))

    # cabeca: cabelo longo repartido ao meio, pintura em V, brincos
    front = face([
        "hhhhhhhhHHhhhhhhhh",
        "hhhhhhhssshhhhhhhh",
        "hhhhhsspspsssshhhh",
        "hhhssssspssssssshh",
        "hhsssssssssssssshh",
        "hhssBBBBssBBBBsshh",
        "hsssssssssssssssSh",
        "hssWWEEsssssEEWWsh",
        "hssWWEEsssssEEWWsh",
        "hsSSSSSssssSSSSSsh",
        "hsppssssssssssppsh",
        "hsspsssssssssspssh",
        "hsspsssmMMmssspssh",
        "hssssssssssssssssh",
        "hSssssssssssssssSh",
        "SSSSSSSSSSSSSSSSSS",
    ], SKIN)
    locks = hair(HAIR, "6e4830")
    head(m, front, SKIN, locks, locks)
    neck(m, SKIN)
    m.pair(("head", "head"), "topo", (-5.0, 30.6, -4.6), (.05, 32.4, 4.8), locks)
    m.box("head", "cabelo_tras", (-5.0, 24.4, 3.3), (5.0, 31.4, 5.1), locks)
    m.box("head", "cabelo_tras_baixo", (-4.4, 20.4, 3.8), (4.4, 24.6, 5.4), locks)
    m.pair(("head", "head"), "cabelo_lado", (-5.2, 24.8, -2.4), (-4.4, 31.4, 3.6), locks)
    m.pair(("head", "head"), "mecha_frente", (-5.3, 22.6, -4.4), (-3.9, 27.4, -2.4), locks)
    m.pair(("head", "head"), "tranca", (-5.0, 18.4, -4.8), (-3.4, 23.0, -3.5), braid(HAIR))
    m.pair(("head", "head"), "tranca_anel", (-5.15, 20.6, -4.95), (-3.25, 21.8, -3.35), flat("58a8a4"))
    m.pair(("head", "head"), "brinco", (-5.55, 24.2, -1.0), (-5.05, 26.0, .2), metal("e8b450"))
    feather_prop(m, "head", "pena_alta", -5.9, 29.2, -1.0, 40, 5.0, TAN, CREAM)
    feather_prop(m, "head", "pena_baixa", -5.9, 28.6, -.3, 108, 4.8, CREAM, "58a8a4")
    write(mirror(m), "npc_ventano_r2", metals=("fivela", "sino_", "badalo", "marreta_aro", "aro_", "brinco", "trave_ponta"))


def planks(h):
    base, c = wood(h), hexc(h)

    def p(f, u, v, W, H):
        if W > H and f not in ("east", "west"):
            col = tone(c, .12 if v == 0 else (-.28 if v == H - 1 else 0))
            if (u + v * 5) % 9 == 0:
                col = tone(col, -.22)
            return tone(col, -.3) if u in (0, W - 1) else col
        return base(f, u, v, W, H)
    return p


# ================================================================ r5 GUARDA
def guarda():
    m = Model()
    skeleton(m)
    m.bone("mantle", "body", (0, 22.5, 3.4))
    m.bone("tail", "rightArm", (-9.9, 37.4, -3.4))
    SKIN = "b07c58"
    COP, COP_L, COP_D = "a65c30", "c07c46", "74402a"
    cop = worn(metal(COP), -.16, .06)

    def plate(c=COP, rivet=True, ridge=False):
        """placa de cobre: borda clara em cima, sombra embaixo, rebites."""
        base = worn(metal(c), -.14, .04)
        h = hexc(c)

        def p(f, u, v, W, H):
            col = base(f, u, v, W, H)
            if f in ("up", "down") or W < 4 or H < 3:
                return col
            if v == 0:
                return tone(h, .26)
            if v == H - 1:
                return tone(h, -.45)
            if rivet and W >= 6 and H >= 4 and v == 1 and u in (1, W - 2):
                return tone(h, .55)
            if ridge and abs(u - (W - 1) / 2) < 1.1:
                return tone(h, .26)
            if u > W * .7:
                col = tone(col, -.08)
            return col
        return p

    def patina(c=COP):
        base = plate(c, False)

        def p(f, u, v, W, H):
            if f not in ("up", "down") and v >= H - 3 and v < H - 1 and (u * 5 + 2) % 7 < 3:
                return tone(hexc("5ca088"), -.08)
            return base(f, u, v, W, H)
        return p
    gamb = worn(cloth("4e4a40"), -.18, .08)
    legs = ("rightLeg", "leftLeg")

    # pernas: calca acolchoada, grevas, joelheiras, sabatons
    m.pair(legs, "calca", (-4.3, 4.6, -2.1), (-.6, 11.6, 2.1), gamb)
    m.pair(legs, "greva", (-4.6, 2.2, -2.6), (-.45, 6.8, 2.5), patina())
    m.pair(legs, "joelheira", (-4.75, 6.4, -3.0), (-.35, 8.6, 2.6), plate(COP_L))
    m.pair(legs, "sabaton", (-4.7, 0, -2.7), (-.4, 2.4, 2.6), plate(COP))
    m.pair(legs, "biqueira", (-4.5, 0, -4.0), (-.6, 1.7, -2.7), plate(COP_D, False))

    # tronco: gambeson, peitoral em V, gorjal, placas do abdome e das costas
    m.box("body", "quadril", (-4.6, 10.4, -2.4), (4.6, 13.4, 2.4), gamb)
    m.box("body", "torso", (-5.0, 13, -2.6), (5.0, 22.6, 2.6), gamb)
    breast = plate(COP, True, True)
    m.box("body", "peitoral", (-5.0, 17.6, -3.6), (5.0, 22.2, 3.3), breast)
    m.pair(("body", "body"), "peito_lobo", (-4.9, 18.2, -4.3), (-.15, 21.4, -3.5), plate(COP_L))
    m.box("body", "abdome", (-4.4, 15.8, -3.4), (4.4, 17.8, 3.1), plate(COP, False, True))
    m.box("body", "ventre", (-4.0, 14.2, -3.2), (4.0, 16.0, 3.0), plate(COP_D, False, True))
    m.box("body", "gorjal", (-3.6, 21.8, -3.7), (3.6, 23.5, 3.2), plate(COP_L))
    gem = pixmap(["gggg", "gwcg", "gccg", "gggg"], {"g": "e8bc60", "w": "f4ffff", "c": "5ce8ee"}, glow="wc")
    m.box("body", "gema_peito", (-.9, 19.2, -4.65), (.9, 21.0, -4.2), gem)
    m.box("body", "cinto", (-5.4, 12.6, -3.6), (5.4, 14.5, 3.2), leather("5a3a24", "c09a60"))
    m.box("body", "fivela", (-1.4, 12.4, -4.1), (1.4, 14.7, -3.6),
          pixmap(["ggggg", "gdddg", "gdgdg", "gdddg", "ggggg"], {"g": "eab466", "d": "6a3a1c"}))
    m.box("body", "tabardo", (-2.2, 6.4, -3.5), (2.2, 12.8, -2.7), trimmed(TEAL, TAN))
    m.box("body", "tabardo_tras", (-2.6, 6.4, 2.6), (2.6, 12.8, 3.4), trimmed(TEAL_D, TAN))
    for i, (x0, y0, y1, c) in enumerate(((-5.4, 10.4, 12.9, COP), (-5.8, 8.4, 10.8, COP_L))):
        m.pair(("body", "body"), f"escarcela{i}", (x0, y0, -3.5 - .15 * i), (-2.3, y1, 2.8 + .1 * i), plate(c),
               rot=[0, 0, -4], pivot=[-3.8, y1, 0])

    # ombreiras em tres andares
    pr = ("rightArm", "leftArm")
    m.pair(pr, "ombreira_a", (-9.3, 20.4, -3.0), (-4.7, 23.4, 3.0), plate(COP_L), rot=[0, 0, 10], pivot=[-5, 22.6, 0])
    m.pair(pr, "ombreira_b", (-10.0, 18.6, -2.7), (-5.8, 20.9, 2.7), plate(COP), rot=[0, 0, 12], pivot=[-6, 21, 0])
    m.pair(pr, "ombreira_c", (-10.2, 16.9, -2.4), (-6.8, 19.0, 2.4), patina(), rot=[0, 0, 12], pivot=[-6.5, 20, 0])

    # bracos: direito segura a lanca, esquerdo ao lado
    glove = leather("4a382c", "90745a")
    for sx, ang in ((-1, 42), (1, 8)):
        arm(m, sx, ang, gamb, leather("6a442a", "b89058"), plate(COP), glove, band=metal(COP_L))

    # lanca: haste, faixas teal, ponta ornamentada
    hy, hz = grip(42)
    sx0, sz = -7.6, round(hz - .4, 2)

    def shaft(n, y0, y1, r, paint):
        m.box("rightArm", n, (sx0 - r, y0, sz - r), (sx0 + r, y1, sz + r), paint)
    shaft("haste", 0, 39.0, .55, wood("96603a"))
    shaft("conto", 0, 1.6, .75, metal(COP))
    for n, y in (("a", hy + 1.6), ("b", hy - 3.4)):
        shaft(f"faixa_{n}", y, y + 2.4, .72, binding(TEAL))
    shaft("soquete", 37.6, 39.8, .9, metal(COP))
    m.box("rightArm", "guarda_lanca", (sx0 - 2.6, 39.4, sz - .6), (sx0 + 2.6, 40.6, sz + .6), metal(COP_L))
    for n, x in (("e", sx0 - 2.9), ("d", sx0 + 1.8)):
        m.box("rightArm", f"gancho_{n}", (x, 40.2, sz - .5), (x + 1.1, 42.2, sz + .5), metal(COP_L))
    m.box("rightArm", "lamina", (sx0 - 1.5, 40.4, sz - .45), (sx0 + 1.5, 44.4, sz + .45), plate(COP, False, True))
    m.box("rightArm", "lamina_meio", (sx0 - 1.0, 44.2, sz - .4), (sx0 + 1.0, 46.2, sz + .4), plate(COP_L, False, True))
    m.box("rightArm", "lamina_ponta", (sx0 - .5, 46.0, sz - .3), (sx0 + .5, 48.0, sz + .3), metal("f0c088"))
    pen = trimmed(TEAL, "7cb8b0", False)
    m.box("tail", "flamula_no", (sx0 - .85, 35.4, sz - .85), (sx0 + .85, 37.6, sz + .85), binding(TEAL))
    m.box("tail", "flamula_a", (sx0 + .5, 34.8, sz - .2), (sx0 + 3.8, 37.2, sz + .2), pen, rot=[0, 0, -10], pivot=[sx0 + .5, 36.4, sz])
    m.box("tail", "flamula_b", (sx0 + 3.4, 33.6, sz - .15), (sx0 + 6.2, 35.8, sz + .15), pen, rot=[0, 0, 8], pivot=[sx0 + 3.6, 34.8, sz])

    # capa curta segmentada
    y, z = drape(m, "mantle", "capa", -5.0, 5.0, 22.4, 3.55, [(5.6, 5, 0), (5.2, 10, .3), (4.6, 15, .6)],
                 trimmed(TEAL_D, TAN, False), t=.7)
    for i, x in enumerate((-5.4, -1.7, 2.0)):
        m.box("mantle", f"capa_pena{i}", (x + .1, y - 2.2 + (i % 2) * .8, z - .3), (x + 3.4, y + 1.2, z + .3),
              twotone(TEAL, CREAM if i % 2 else RUST), rot=[-16, 0, 0], pivot=[0, y + 1, z])

    # cabeca e elmo aberto
    front = face([
        "SSSSSSSSSSSSSSSSSS",
        "SSSSSSSSSSSSSSSSSS",
        "SSSSSSSSSSSSSSSSSS",
        "SSSSSSSSSSSSSSSSSS",
        "SSSSSSSSSSSSSSSSSS",
        "SSSSSSSSSSSSSSSSSS",
        "ssBBBBBBssBBBBBBss",
        "sssEEWWssssWWEEsss",
        "sssEEEWssssWEEEsss",
        "ssSSSSSssssSSSSsss",
        "ssssssssssssssssss",
        "ssssssssssssssssss",
        "sssssssMMMMsssssss",
        "ssssssssssssssssss",
        "sSSSSSSSSSSSSSSSSs",
        "SSSSSSSSSSSSSSSSSS",
    ], SKIN)
    head(m, front, SKIN, cop, cop)
    neck(m, SKIN)
    m.box("head", "elmo_calota", (-5.0, 29.6, -4.7), (5.0, 32.4, 4.9), plate(COP))
    m.box("head", "elmo_topo", (-3.9, 32.2, -3.8), (3.9, 33.4, 4.0), plate(COP_L, False, True))
    m.box("head", "elmo_aba", (-5.3, 29.1, -5.1), (5.3, 30.2, 5.2), plate(COP_L, False))
    m.box("head", "elmo_testa", (-1.2, 29.0, -5.5), (1.2, 32.2, -4.6), plate(COP_L, False, True))
    m.box("head", "elmo_nasal", (-.95, 25.9, -5.35), (.95, 29.4, -4.6), plate(COP, False, True))
    m.pair(("head", "head"), "face_guarda", (-5.0, 23.4, -4.9), (-3.0, 29.4, -3.4), plate(COP))
    m.pair(("head", "head"), "elmo_lado", (-5.1, 23.6, -3.6), (-4.4, 29.6, 2.0), plate(COP, False))
    m.pair(("head", "head"), "elmo_disco", (-5.55, 27.2, -1.4), (-4.9, 29.4, .8), metal(COP_L))
    m.box("head", "elmo_nuca", (-5.0, 24.6, 1.8), (5.0, 29.6, 4.9), plate(COP))
    m.box("head", "elmo_nuca_aba", (-5.4, 23.2, 3.0), (5.4, 24.9, 5.7), plate(COP_L))
    m.box("head", "crista_trilho", (-1.0, 33.0, -4.4), (1.0, 34.0, 4.4), plate(COP_L, False))
    crest = plume(TEAL, TEAL_L)
    for i, (z0, z1, top, a) in enumerate(((-4.4, -2.1, 36.6, 12), (-2.3, .2, 37.8, 0),
                                          (0.0, 2.5, 37.4, -12), (2.3, 4.8, 35.8, -28))):
        m.box("head", f"crista{i}", (-.95 - .05 * (i % 2), 33.7, z0), (.95 + .05 * (i % 2), top, z1), crest,
              rot=[a, 0, 0], pivot=[0, 33.8, (z0 + z1) / 2])
    for n, ang, ln, c, tip, z in (("alta", -30, 6.4, TAN, TEAL, .4), ("media", -62, 6.0, TEAL, CREAM, 1.0),
                                  ("baixa", -96, 4.6, RUST, CREAM, 1.6)):
        feather_prop(m, "head", f"pena_{n}", 4.2, 29.6, z, ang, ln, c, tip)
    write(mirror(m), "npc_ventano_r5", metals=("peit", "abdome", "ventre", "gorjal", "ombreira", "elmo_", "face_guarda",
                                       "face_queixo", "greva", "joelheira", "sabaton", "biqueira", "escarcela",
                                       "lamina", "gancho", "guarda_lanca", "soquete", "conto", "bracadeira", "aro_",
                                       "fivela", "crista_trilho"))


def binding(h):
    c = hexc(h)

    def p(f, u, v, W, H):
        col = tone(c, (.2, -.02, -.3)[(v + u) % 3])
        return tone(col, -.2) if u in (0, W - 1) else col
    return p


if __name__ == "__main__":
    mercador()
    sineira()
    guarda()
