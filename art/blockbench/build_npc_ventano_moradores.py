#!/usr/bin/env python3
"""Fonte dos moradores Ventano r3 (tecela de penas) e r4 (guardiao de ponte), figuras 4 e 5 de
docs/concept/ref_raw/ventano_lineup_1.webp (a imagem vale mais que o texto).

Mesma escala/pintura dos demais Ventanos. Lado esquerdo da FIGURA em -X, espelhado no fim.
Bones extras das animacoes compartilhadas: mantle (capa), tail (penas do cinto), chains (chaves).
Rodar: /usr/bin/python3 art/blockbench/build_npc_ventano_moradores.py
"""
import math
import random

from build_npc_santuario import (Model, bracer, cloth, feathers, flat, hair, hexc, leather, metal, per,
                                 pixmap, plume, skeleton, tone, wood, worn, write)
from build_npc_herdeiro import arm, glint
from build_npc_herdeiro_moradores import folds, line
from build_npc_ventano import (braid, drape, face, feather_prop, head, mirror, row_braid, shoulder_feathers,
                               tattoo_skin, twotone)

LEGS = ("rightLeg", "leftLeg")
SIDES = ("body", "body")
HEADS = ("head", "head")
TEAL, TEAL_D, TEAL_L = "3f7876", "2e595d", "5d9691"
CREAM, TAN, RUST, GOLD = "d8caa2", "b9a27a", "b0603a", "d0a04a"


def striped(h, stripes, dust=None):
    """saia com listras claras perto da barra: stripes = linhas (px a partir de baixo)."""
    base, t = folds(h, 6, dust), hexc(TAN)

    def p(f, u, v, W, H):
        if f not in ("up", "down") and (H - 1 - v) in stripes:
            return tone(t, -.2 if u % 6 == 2 else -.05)
        return base(f, u, v, W, H)
    return p


def plait(colors):
    """gola trancada de penas: divisas coloridas."""
    cs = [hexc(c) for c in colors]

    def p(f, u, v, W, H):
        a, b = (u, v) if W >= H else (v, u)
        short = min(W, H)
        k = a + abs(b - short // 2)
        col = cs[(k // 2) % len(cs)]
        return tone(col, -.25 if k % 2 else .08)
    return p


def embroidered(h):
    """barra do avental: linha, losangos cruzados, linha."""
    base, k = folds(h, 8), hexc("8c6a40")
    art = ["kkkkkk", "......", "k...k.", ".k.k..", "..k...", ".k.k..", "k...k.", "......", "kkkkkk"]

    def p(f, u, v, W, H):
        if f == "north" and H >= 7:
            y = v - (H - 9 - 0)
            if 0 <= y < 9 and art[y][u % 6] == "k":
                return tone(k, 0)
        return base(f, u, v, W, H)
    return p


def wing(h, tip, accent="a86c44"):
    """asa longa: penas verticais largas em tres andares, pontas arredondadas claras."""
    c, t, a = hexc(h), hexc(tip), hexc(accent)

    def p(f, u, v, W, H):
        if f == "up":
            return tone(c, .15)
        col_i, x = divmod(u + 1, 4)
        row, y = divmod(v + (col_i % 2) * 2, 7)
        col = tone(c, .06 if row % 2 == 0 else -.06)
        if x == 0:
            col = tone(c, -.18)
        elif x == 2:
            col = tone(col, .1)
        if y >= 5:
            col = tone(a if (col_i + row) % 4 == 0 else t, 0 if y == 5 else -.22)
            if y == 6 and x in (0, 3):
                col = tone(c, -.4)
        return tone(col, -.25) if f == "down" else col
    return p


def plumage(seed, tones, tips, top=0, size=(26, 31), under="1f3c42"):
    """um unico campo de penas para as duas folhas da capa (top = linha onde esta folha comeca):
    penas sobrepostas de comprimento e tom variados, com sombra sob cada ponta, sem fileiras."""
    cache = {}

    def build():
        W, H = size
        rnd = random.Random(seed)
        grid = [[hexc(under)] * W for _ in range(H)]
        quills = []
        x, col = 1.5, 0
        while x < W + 1:
            y = -rnd.uniform(2, 4) - (col % 2) * 4
            while y < H - 4:
                quills.append((x + rnd.uniform(-1.3, 1.3), round(y), rnd.randint(8, 15)))
                y += rnd.uniform(5.0, 9.5)
            x += rnd.uniform(4.0, 5.2)
            col += 1
        # as de baixo primeiro; as de cima ficam por cima
        for n, (cx, y0, ln) in enumerate(sorted(quills, key=lambda q: -(q[1] + q[2]))):
            c = hexc(tones[(n * 3 + rnd.randrange(2)) % len(tones)])
            t = hexc(rnd.choice(tips)) if rnd.random() < .3 else tone(c, .26)
            mine = set()
            for i in range(ln):
                left = ln - 1 - i  # linhas que faltam ate a ponta
                half = (.6, 1.6, 2.1)[left] if left < 3 else 2.8
                for px in range(int(cx - 4), int(cx + 5)):
                    y, d = y0 + i, px + .5 - cx
                    if 0 <= px < W and 0 <= y < H and abs(d) <= half:
                        col_ = t if left < 4 else c
                        if abs(d) < .55 and left >= 3:
                            col_ = tone(col_, .17)
                        elif d > 1.6:
                            col_ = tone(col_, -.2)
                        grid[y][px] = col_
                        mine.add((px, y))
            for px, y in mine:  # sombra curta projetada sob a ponta
                if y >= y0 + ln - 4 and y + 1 < H and (px, y + 1) not in mine:
                    grid[y + 1][px] = tone(grid[y + 1][px], -.38)
        return grid

    def p(f, u, v, W, H):
        if f == "up":
            return tone(hexc(tones[0]), .12)
        if f == "down":
            return hexc(under)
        if f in ("east", "west"):
            return tone(hexc(tones[0]), -.22 if v % 5 == 4 else 0)
        if not cache:
            cache[0] = build()
        x = u + (size[0] - W) // 2
        return cache[0][min(size[1] - 1, v + top)][max(0, min(size[0] - 1, x))]
    return p


def quill(h, tipc):
    """pena de volume: haste clara, barbas escurecendo nas bordas, ponta colorida em V."""
    c, t = hexc(h), hexc(tipc)

    def p(f, u, v, W, H):
        mid = (W - 1) / 2
        col = t if v >= H * .68 - abs(u - mid) else c
        if W > 2 and abs(u - mid) < .6 and v < H - 2:
            col = tone(col, .28)
        elif W > 2 and u in (0, W - 1):
            col = tone(col, -.32)
        elif (v + int(abs(u - mid))) % 3 == 0:
            col = tone(col, -.12)
        if v == H - 1:
            col = tone(col, -.28)
        return tone(col, .1) if f == "up" else (tone(col, -.2) if f == "down" else col)
    return p


def cape_feathers(m, x, y, z, angles, lens, widths, paints, hem):
    """capa: folhas inclinadas pintadas com penas + penas soltas de comprimento irregular na barra."""
    for i, (ln, ang, w, paint) in enumerate(zip(lens, angles, widths, paints)):
        m.box("mantle", f"capa{i}", (-w, y - ln - .3, z - .4 - i * .12), (w, y + .2, z + .4 - i * .12), paint,
              rot=[-ang, 0, 0], pivot=[0, y, z])
        a = math.radians(ang)
        y, z = y - ln * math.cos(a), z + ln * math.sin(a)
    for i, (hx, drop, ln, w, lean, dz, col, tip) in enumerate(hem):
        top = y + drop
        kw = dict(rot=[-angles[-1], 0, lean], pivot=[hx, top, z])
        zz = z - (drop * math.sin(math.radians(angles[-1]))) + dz
        m.box("mantle", f"capa_pena{i}", (hx - w / 2, top - ln + 1.0, zz), (hx + w / 2, top, zz + .55),
              quill(col, tip), **kw)
        if ln < 6:  # as curtas terminam retas
            continue
        m.box("mantle", f"capa_pena{i}_bico", (hx - w / 4, top - ln, zz + .03), (hx + w / 4, top - ln + 1.1, zz + .52),
              flat(tip, False), **kw)


def head_feather(m, name, x, y, z, ln, col, tip, ang, yaw, w):
    """pena larga presa na faixa do cabelo: raiz no (x, y, z), abre para fora no angulo ang."""
    kw = dict(rot=[0, yaw, ang], pivot=[x, y, z])
    m.box("head", name, (x - w / 2, y - ln + 1.3, z - .3), (x + w / 2, y + .2, z + .3), quill(col, tip), **kw)
    m.box("head", name + "_bico", (x - w * .28, y - ln, z - .27), (x + w * .28, y - ln + 1.4, z + .27),
          flat(tip, False), **kw)


def locs(h, light):
    """cabelo em cordoes: mechas verticais de 3 px, com poucos aneis."""
    c, l = hexc(h), hexc(light)

    def p(f, u, v, W, H):
        a, b = (v, u) if f in ("up", "down") and H > W else (u, v)
        a += (0, 0, 1, 1)[(b // 3) % 4]
        col = (tone(c, -.16), c, tone(c, .06), l if (a // 4 + b // 5) % 2 else c)[a % 4]
        if (b + (a // 4) * 3) % 9 == 8:
            col = tone(col, -.18)
        return tone(col, .06 if f == "up" else (-.1 if f == "down" else 0))
    return p


def temple(skin, hairp):
    """lateral da cabeca: metade de tras coberta de cabelo, orelha pintada na linha do cabelo."""
    base = flat(skin)

    def p(f, u, v, W, H):
        back = u if f == "east" else W - 1 - u  # 0 = nuca
        if v < 5 or back < W * .5 - (v > 11) * 2:
            return hairp(f, u, v, W, H)
        a, b = back - int(W * .5), v - 8
        if 0 <= a < 3 and 0 <= b < 4:
            return tone(hexc(skin), -.3 if (a == 1 and 0 < b < 3) else .08)
        return base(f, u, v, W, H)
    return p


def closed_head(m, front, skin, hairp):
    head(m, front, skin, hairp, hairp)
    side = temple(skin, hairp)
    m.cubes[-2]["paint"] = per(flat(skin), north=front, south=hairp, up=hairp, east=side, west=side)


def thread():
    return flat("e8d6a4", False)


def feather(m, bone, name, x, y, z, ln, col, tip, ang=0, w=1.7):
    """pena pendurada: topo em (x, y), ponta colorida embaixo."""
    kw = dict(rot=[0, 0, ang], pivot=[x, y, z + .3])
    m.box(bone, name, (x - w / 2, y - ln + .9, z), (x + w / 2, y, z + .6), twotone(col, tip), **kw)
    m.box(bone, name + "_bico", (x - w / 4, y - ln, z + .05), (x + w / 4, y - ln + 1.0, z + .55),
          flat(tip, False), **kw)


# ================================================================ r3 TECELA
def tecela():
    m = Model()
    skeleton(m)
    m.bone("mantle", "body", (0, 22.5, 3))
    m.bone("tail", "body", (0, 13.6, -3))
    SKIN, HAIR = "b47e58", "4c3020"
    boot = worn(leather("a0704a", "d8ac74"))
    cream = folds("d6c59c", 7)
    skirt = striped("3c625c", (1, 4))
    skirt_u = folds("3c625c", 6)
    locks = locs("4c3020", "6c462c")
    rope = plait(("c49c64", "8a6440"))

    m.pair(LEGS, "canela", (-3.6, 2.0, -1.6), (-.9, 5.0, 1.6), flat(SKIN, False))
    m.pair(LEGS, "bota", (-4.0, .6, -2.4), (-.6, 2.9, 2.3), boot)
    m.pair(LEGS, "biqueira", (-3.9, .6, -3.7), (-.7, 2.1, -2.4), boot)
    m.pair(LEGS, "sola", (-4.15, 0, -3.85), (-.45, .7, 2.45), flat("4a2e1c", False))
    m.box("body", "saia_alta", (-4.4, 9.8, -2.5), (4.4, 14.0, 2.6), skirt_u)
    m.box("body", "saia_meio", (-4.9, 6.4, -2.9), (4.9, 10.2, 3.0), skirt_u)
    m.box("body", "saia_baixa", (-5.4, 3.2, -3.2), (5.4, 6.8, 3.4), skirt)

    m.box("body", "torso", (-4.3, 13.8, -2.4), (4.3, 22.6, 2.4), cream)
    m.box("body", "pescoco", (-2.1, 22.4, -1.9), (2.1, 23.6, 1.9), flat("8c5e40"))
    v_neck = pixmap(["ssssss", "ssssss", ".ssss.", "..ss..", "......"], {"s": SKIN}, base=flat("cdbc94", False))
    m.box("body", "gola", (-1.8, 20.2, -2.8), (1.8, 22.7, -2.35), v_neck)
    band = plait((TEAL, CREAM, TEAL_L, RUST))
    line(m, "body", "trama_a", (-3.6, 22.3), (2.6, 15.0), 1.5, -3.2, -2.6, band)

    m.box("body", "faixa", (-4.75, 13.0, -3.1), (4.75, 15.8, 2.95), folds(TEAL_D, 5))
    m.box("body", "corda", (-4.95, 13.7, -3.3), (4.95, 14.7, 3.15), rope)
    m.box("body", "corda_no", (-2.4, 13.4, -3.85), (-.6, 15.0, -3.2), rope)
    m.box("body", "av_a", (-3.0, 9.6, -3.45), (3.0, 13.8, -2.5), cream)
    m.box("body", "av_b", (-3.3, 6.6, -3.7), (3.3, 9.9, -2.9), cream)
    m.box("body", "av_barra", (-3.5, 4.9, -3.85), (3.5, 9.0, -3.15), embroidered("d2c094"))

    # penas penduradas no cinto (balancam com tail_sway)
    for i, (x, y, z, ln, col, tip, ang) in enumerate((
            (-4.3, 13.6, -3.9, 6.6, TEAL_L, RUST, -8), (-2.8, 13.4, -4.2, 4.8, CREAM, TEAL, -3),
            (2.0, 13.4, -4.3, 7.0, TEAL, RUST, 6), (4.0, 13.6, -4.0, 8.2, RUST, "d8904c", 14))):
        feather(m, "tail", f"pena_cinto{i}", x, y, z, ln, col, tip, ang)
    m.box("tail", "conta", (-1.5, 11.0, -4.35), (-.5, 12.0, -3.8), metal(GOLD))
    m.box("tail", "conta_fio", (-1.15, 11.8, -4.1), (-.85, 13.8, -3.75), rope)
    m.box("tail", "conta_pena", (-1.5, 8.8, -4.3), (-.5, 11.2, -3.8), twotone(CREAM, TEAL))

    # capelete de penas + capa-asa longa
    shoulder_feathers(m, TEAL, TEAL_L)
    m.cubes[:] = [c for c in m.cubes if not c["name"].startswith("pena_ombro_p1")]
    tones = ("3f7876", "2e595d", "5d9691", "356a6c")
    cape_feathers(m, 0, 22.2, 3.4, (5, 10), (8.4, 5.8), (5.4, 6.5),
                  (plumage(3, tones, (CREAM, "a86c44", "7cb4a8")), plumage(3, tones, (CREAM, "a86c44", "7cb4a8"), top=17)),
                  # x, sobe, comprimento, largura, inclinacao, dz, cor, ponta
                  ((-5.6, 3.6, 7.6, 2.4, -13, .25, TEAL, RUST), (-3.4, 2.2, 5.0, 2.6, -4, .5, TEAL_L, CREAM),
                   (-1.2, 2.8, 7.2, 2.4, 3, .2, TEAL_D, TEAL_L), (1.3, 1.9, 4.4, 2.6, -5, .55, TEAL, CREAM),
                   (3.5, 2.6, 6.0, 2.4, 6, .3, TEAL_L, RUST), (5.7, 3.8, 6.8, 2.3, 14, .1, TEAL_D, TEAL_L)))

    # bracos: manga curta, braco tatuado, pulseiras de corda
    swirl = ["......", ".ppp..", ".p....", ".p.pp.", "..pp..", "......", ".pp...", "...p..", "......"]
    for bone, sx, ang in (("rightArm", -1, 108), ("leftArm", 1, 42)):
        box = arm(m, bone)
        piv = [sx * 5.8, 17.2, 0]
        box("manga", 4.3, 7.4, 18.8, 22.5, -1.8, 1.8, cream)
        box("braco", 4.6, 7.0, 16.2, 18.8, -1.25, 1.25, tattoo_skin(SKIN, swirl))
        box("antebraco", 4.7, 6.9, 13.0, 16.9, -1.15, 1.15, tattoo_skin(SKIN, swirl[::-1]), [ang, 0, 0], piv)
        box("pulseira", 4.5, 7.1, 13.0, 14.8, -1.35, 1.35, rope, [ang, 0, 0], piv)
        box("mao", 4.5, 7.0, 10.6, 13.2, -1.35, 1.3, flat("bc8660"), [ang, 0, 0], piv)

    # lancadeira de tear erguida na mao (lado esquerdo de quem olha) + fio ate a outra
    wd = wood("9a6434")
    kw = dict(rot=[0, 0, 24], pivot=[-6.4, 20, -6.2])
    for n, x0, x1, y0, y1 in (("aro_e", -8.5, -7.4, 19.0, 25.0), ("aro_d", -5.4, -4.3, 19.0, 25.0),
                              ("pe", -7.8, -5.0, 18.0, 19.4), ("topo", -7.6, -5.2, 24.6, 26.2)):
        m.box("rightArm", f"lanc_{n}", (x0, y0, -6.8), (x1, y1, -5.6), wd, **kw)
    m.box("rightArm", "lanc_fio", (-7.5, 19.8, -6.5), (-5.3, 24.2, -5.9),
          pixmap(["kkkk"] + ["tttt", "dddd"] * 4 + ["kkkk"], {"t": "f6e8c0", "d": "b89c64", "k": "3a2414"}), **kw)
    m.box("rightArm", "lanc_dedos", (-7.0, 19.4, -6.2), (-5.0, 20.8, -4.6), flat("bc8660"))
    pts = [(-5.6, 18.8), (-4.0, 15.0), (.4, 12.9), (5.6, 13.6)]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        line(m, "body", f"fio{i}", a, b, .35, -5.7 - .03 * (i % 2), -4.9, thread(), .35)
    # feixe de penas na outra mao
    for i, (ang, col, tip) in enumerate(((24, TEAL_L, "7cc0b4"), (-18, RUST, "d8904c"))):
        feather_prop(m, "leftArm", f"feixe{i}", 4.6, 13.4, -5.4 - .15 * i, ang, 5.0, col, tip)

    # cabeca: risca ao meio, tatuagem na testa e nas faces
    front = face([
        "hhhhhhhhhhhhhhhhhh",
        "hhhhhhhhhhhhhhhhhh",
        "hhhhhhhhsshhhhhhhh",
        "hhhhhsssssssshhhhh",
        "hhhssssspssssssshh",
        "hhsssssspspsssssSh",
        "hsBBBBsssssssBBBBh",
        "hsssssssssssssssSh",
        "hssWWEEsssssEEWWsh",
        "hssWWEEsssssEEWWsh",
        "hsssssssssssssssSh",
        "hsppsssSSSSsssppSh",
        "hsssppsssssssppsSh",
        "hssssssMMMMsssssSh",
        "Sssssssmmmmssssssh",
        "SSSsssssssssssssSS",
    ], SKIN, {"h": HAIR, "M": "7c342c", "m": "a0564a", "p": "84c4bc"})
    closed_head(m, front, SKIN, locks)
    m.box("head", "cabelo_topo", (-4.85, 30.7, -4.45), (4.85, 32.6, 4.6), locks)
    m.pair(HEADS, "coroa_tranca", (-5.0, 29.8, -4.85), (-1.6, 31.2, -4.2), row_braid("704a2c"),
           rot=[0, 0, 12], pivot=[-1.6, 30.8, -4.5])
    m.box("head", "coroa_volta", (4.3, 29.2, -4.2), (5.3, 30.6, 4.6), braid(HAIR))
    m.pair(HEADS, "cabelo_lado", (-5.05, 26.0, -1.6), (-4.35, 31.2, 3.8), locks)
    m.box("head", "cabelo_tras", (-5.0, 22.4, 3.3), (5.0, 31.6, 4.9), locks)
    m.box("head", "onda_meio", (-4.4, 19.6, 3.9), (4.4, 22.8, 5.3), locks)
    m.pair(HEADS, "tranca", (-5.25, 21.0, -4.5), (-3.9, 27.6, -2.9), braid("6a4228"))
    m.pair(HEADS, "tranca_baixa", (-4.6, 16.6, -4.6), (-3.3, 21.4, -3.4), braid("6a4228"))
    m.pair(HEADS, "tranca_anel", (-4.75, 17.8, -4.75), (-3.15, 18.8, -3.25), metal(GOLD))
    m.box("head", "brinco", (5.0, 24.0, -1.8), (5.5, 26.0, .2),
          pixmap(["gggg", "gddg", "gddg", "gggg"], {"g": "e4b45c", "d": "7a5220"}))
    m.box("head", "faixa_penas", (4.75, 28.9, -2.6), (5.45, 30.1, 2.4), plait((TEAL, CREAM, RUST)))
    head_feather(m, "pena_alta", 5.2, 29.7, .2, 5.6, "c49468", CREAM, 118, 34, 3.0)
    head_feather(m, "pena_baixa", 5.3, 29.3, -.8, 5.6, CREAM, TEAL_L, 66, 30, 2.8)
    write(mirror(m), "npc_ventano_r3", metals=("conta", "tranca_anel", "brinco"))


# ================================================================ r4 GUARDIAO DE PONTE
def guardiao():
    m = Model()
    skeleton(m)
    m.bone("mantle", "body", (0, 22.5, 3))
    m.bone("chains", "body", (3.4, 13.4, -4.2))
    SKIN = "a87450"
    skin = flat(SKIN)
    olive = folds("66704e", 6, "4c5038")
    brown = folds("6e5038", 6, "4a3626")
    pants = folds("3a3632", 5)
    wrap = plait(("a48e6a", "7a6448"))
    belt = leather("5a3c26", "c09a68")
    locks = locs("aaa294", "dcd6c8")
    gold = metal("d8ac54")

    m.pair(LEGS, "calca", (-4.3, 5.0, -2.1), (-.5, 11.4, 2.1), pants)
    m.pair(LEGS, "faixa_perna", (-4.45, 2.0, -2.3), (-.5, 5.6, 2.3), wrap)
    m.pair(LEGS, "pe", (-4.2, .7, -3.6), (-.7, 2.3, 2.0), flat(SKIN))
    m.pair(LEGS, "sola", (-4.55, 0, -4.0), (-.35, .8, 2.5), flat("4a2e1c", False))
    m.box("body", "quadril", (-4.5, 10.4, -2.4), (4.5, 13.6, 2.4), pants)
    cross = pixmap(["................"] * 3 + ["....ll..........", ".....ll.........", "......ll........",
                    ".......ll.......", "........ll......", ".........ll....."] + ["................"] * 9,
                   {"l": "a8a478"}, base=olive)
    m.box("body", "torso", (-4.6, 13.2, -2.5), (4.6, 22.4, 2.5), per(olive, north=cross))
    m.pair(SIDES, "colete", (-4.75, 15.0, -3.1), (-1.7, 21.8, -2.4), brown)

    # casaco longo rasgado, aberto na frente
    m.box("body", "tabardo", (-1.8, 7.2, -3.15), (1.8, 13.4, -2.3), olive)
    m.pair(SIDES, "aba", (-5.2, 6.2, -3.4), (-1.7, 13.4, -2.3), brown)
    m.pair(SIDES, "aba_barra", (-5.4, 4.4, -3.5), (-3.3, 6.6, -2.6), folds("5e4430", 5, hem=True))
    m.pair(SIDES, "aba_lado", (-5.45, 5.4, -2.6), (-4.4, 13.4, 2.6), brown)
    m.box("body", "aba_tras", (-5.0, 6.0, 2.2), (5.0, 13.4, 3.2), folds("604632", 6, "4a3626", hem=True))

    # faixa, dois cintos, bolsa e molho de chaves
    m.box("body", "faixa", (-5.1, 13.6, -3.55), (5.1, 15.8, 3.35), folds("3f7470", 5))
    m.box("body", "cinto", (-5.3, 13.0, -3.75), (5.3, 14.3, 3.5), belt)
    m.box("body", "fivela", (-.9, 12.6, -4.2), (1.5, 14.8, -3.7),
          pixmap(["ggggg", "gdddg", "gdggg", "gdddg", "ggggg"], {"g": "e0b45c", "d": "3a2616"}))
    m.box("body", "bolsa", (-6.0, 8.8, -4.5), (-3.4, 12.8, -2.8), worn(leather("845a38", "d8ac74")))
    ring = pixmap(["gggg", "gkkg", "gkkg", "gggg"], {"g": "e0b45c", "k": "4a3420"})
    m.box("chains", "argola", (2.4, 10.2, -4.55), (4.6, 12.4, -4.05), per(gold, north=ring))
    m.box("chains", "argola_presa", (3.1, 12.0, -4.4), (3.9, 13.6, -3.7), belt)
    for i, (x, ln, a) in enumerate(((2.9, 4.6, -7), (4.3, 3.8, 9))):
        kw = dict(rot=[0, 0, a], pivot=[x, 10.6, -4.3])
        m.box("chains", f"chave{i}", (x - .3, 10.6 - ln, -4.5), (x + .3, 10.6, -4.1), gold, **kw)
        m.box("chains", f"chave{i}_dente", (x + .2, 10.6 - ln, -4.5), (x + 1.2, 10.6 - ln + .9, -4.1), gold, **kw)

    # lenco, colar de dentes, capelete e capa rasgada
    scarf = folds("42726e", 5, "335a58")
    m.box("body", "cachecol", (-4.5, 21.0, -3.5), (4.5, 23.4, 3.3), scarf)
    m.box("body", "cachecol_queda", (-3.0, 20.0, -3.65), (3.0, 21.3, -2.7), scarf)
    for i, x in enumerate((-2.3, -.45, 1.4)):
        m.box("body", f"dente{i}", (x, 16.9 + (i != 1) * .4, -4.0), (x + .9, 20.3, -3.45), flat("ece0c0"))
    m.pair(SIDES, "pelerine_a", (-7.0, 21.0, -3.4), (-2.6, 23.4, 3.3), wing("5a7a68", "a8a070", "b0643c"),
           rot=[0, 0, 12], pivot=[-2.6, 23, 0])
    m.pair(SIDES, "pelerine_b", (-9.2, 18.4, -3.1), (-4.6, 21.6, 3.2), wing(TEAL, "b08c60", "b0643c"),
           rot=[0, 0, 22], pivot=[-5, 21.6, 0])
    tones = ("3f7876", "2e595d", "5a7a68", "4c8a84", "356a6c")
    cape_feathers(m, 0, 22.0, 3.6, (6, 11), (8.8, 6.0), (5.9, 7.0),
                  (plumage(5, tones, ("b08c60", "b0643c", "a8a070")), plumage(5, tones, ("b08c60", "b0643c", "a8a070"), top=18)),
                  ((-6.0, 3.9, 7.8, 2.5, -14, .25, TEAL, "8a7050"), (-3.6, 2.0, 4.6, 2.8, -3, .55, "5a7a68", "a8a070"),
                   (-1.3, 3.0, 7.6, 2.5, 4, .2, TEAL_D, TEAL_L), (1.4, 1.8, 5.2, 2.6, -6, .5, TEAL, "b0643c"),
                   (3.7, 2.8, 6.8, 2.4, 5, .3, "4a6e5c", "b08c60"), (6.1, 3.6, 5.8, 2.5, 15, .1, TEAL_D, "8a7050")))

    # bracos: manga rasgada, antebraco enfaixado; o da esquerda segura o cajado
    for bone, sx, ang in (("rightArm", -1, 74), ("leftArm", 1, 6)):
        box = arm(m, bone)
        piv = [sx * 6.4, 17.4, 0]
        box("manga", 4.6, 8.3, 16.4, 22.2, -1.9, 1.9, folds("66704e", 5, hem=True))
        box("antebraco", 5.3, 7.7, 13.2, 17.0, -1.2, 1.2, skin, [ang, 0, 0], piv)
        box("faixa_braco", 5.1, 7.9, 12.6, 15.2, -1.45, 1.45, plait(("6e4c32", "52382a")), [ang, 0, 0], piv)
        box("mao", 5.0, 7.9, 10.0, 12.8, -1.55, 1.5, flat("ac7856"), [ang, 0, 0], piv)

    # cajado de ponte com gancho
    wd = wood("74482a")
    wd_l = wood("86562f")
    m.box("rightArm", "cajado_haste", (-7.2, 0, -5.9), (-6.0, 26.0, -4.8), wd)
    m.box("rightArm", "cajado_atadura", (-7.35, 8.4, -6.05), (-5.85, 14.4, -4.65), plait(("d8ccaa", "a8987a")))
    line(m, "rightArm", "cajado_curva", (-6.6, 25.6), (-5.6, 30.0), 1.4, -6.05, -4.65, wd_l)
    m.box("rightArm", "cajado_alto", (-6.4, 29.6, -6.1), (-4.8, 35.0, -4.6), wd_l)
    line(m, "rightArm", "gancho_ombro", (-5.6, 34.6), (-7.4, 36.4), 1.5, -6.05, -4.65, wd_l)
    m.box("rightArm", "gancho_topo", (-9.8, 35.6, -6.1), (-7.0, 37.2, -4.6), wd_l)
    line(m, "rightArm", "gancho_volta", (-9.4, 36.4), (-10.8, 34.4), 1.5, -6.05, -4.65, wd_l)
    m.box("rightArm", "gancho_desce", (-11.4, 31.8, -6.0), (-10.0, 34.8, -4.7), wd_l)
    cord = plait((TEAL_L, TEAL_D))
    for n, x0, x1, y0 in (("a", -6.6, -4.6, 31.0),):
        m.box("rightArm", f"amarra_{n}", (x0, y0, -6.3), (x1, y0 + 1.2, -4.4), cord)
    for n, x, y in (("a", -4.3, 30.4),):
        m.box("rightArm", f"elo_{n}_fio", (x - .2, y - 1.6, -5.7), (x + .2, y + 1.0, -5.3), belt)
        m.box("rightArm", f"elo_{n}", (x - .8, y - 4.0, -5.85), (x + .8, y - 1.4, -5.15),
              pixmap(["gggg", "gddg", "gddg", "gddg", "gggg"], {"g": "d88448", "d": "5c2c14"}))

    # cabeca: velho, sobrancelhas e barba brancas, locks penteados para tras
    front = face([
        "hhhhhhhhhhhhhhhhhh",
        "hhhhHhhhhHhhhhHhhh",
        "hhhsssshhhsssshhhh",
        "hhssSSSSSSSSSSsshh",
        "hsssssssssssssssSh",
        "hssSSSSSSSSSSSSssh",
        "hsGGGGGGssGGGGGGsh",
        "hsGGssssSSssssGGsh",
        "hssWEEEsssssEEEWsh",
        "hsSSSSSssssssSSSSh",
        "hssSsssSssSsssSssh",
        "hssssSSssssSSsssSh",
        "hsssSssssssssSssSh",
        "hsssSsMMMMMMsSssSh",
        "SsssssssssssssssSS",
        "SSSsssssssssssSSSS",
    ], SKIN, {"h": "aaa294", "H": "d8d2c4", "G": "e8e4da", "W": "d8c8b4", "M": "5a2c22"})
    front = glint(["." * 18] * 8 + [".....w......w....."] + ["." * 18] * 7, {"w": "fff0d8"}, front)
    closed_head(m, front, SKIN, locks)
    m.pair(HEADS, "sobrancelha", (-4.0, 27.9, -4.7), (-.8, 28.9, -4.15), flat("e4e0d4"),
           rot=[0, 0, -6], pivot=[-2.4, 28.4, -4.4])
    beard = hair("cfc9bc", "f2eee4")
    m.box("head", "bigode", (-2.9, 24.5, -5.0), (2.9, 25.4, -4.1), beard)
    m.box("head", "queixo", (-3.0, 22.6, -4.9), (3.0, 24.2, -3.6), beard)
    m.box("head", "barba_ponta", (-1.8, 21.6, -4.8), (1.8, 22.8, -3.8), beard)
    m.box("head", "cabelo_topo", (-4.8, 30.8, -4.4), (4.8, 31.9, 4.6), locks)
    for i, x in enumerate((-4.4, -1.4, 1.6)):
        m.box("head", f"dread_topo{i}", (x, 31.5, -4.65 + (i % 2) * .3), (x + 2.8, 33.3 - (i != 1) * .5, 4.4),
              locks)
    m.box("head", "cabelo_tras", (-4.9, 25.0, 3.3), (4.9, 31.6, 4.9), locks)
    for i, (x, y) in enumerate(((-4.2, 20.2), (.6, 19.4))):
        m.box("head", f"dread_nuca{i}", (x, y, 4.3), (x + 3.4, 30.4, 5.7), locks)
    m.pair(HEADS, "cabelo_lado", (-5.1, 27.6, -1.4), (-4.35, 31.4, 4.2), locks)
    m.pair(HEADS, "lock", (-5.5, 22.0, -3.9), (-4.2, 30.6, -2.6), locks)
    m.pair(HEADS, "lock_baixo", (-4.9, 16.8, -4.55), (-3.6, 22.6, -3.3), locks)
    ties = pixmap(["tttt", "rrrr", "tttt"], {"t": "4c8c84", "r": "b8643c"})
    m.box("head", "lock_anel", (-5.05, 19.0, -4.7), (-3.45, 20.3, -3.15), ties)
    m.box("head", "faixa_penas", (4.75, 29.0, -2.6), (5.5, 30.2, 2.6), ties)
    head_feather(m, "pena_alta", 5.2, 29.8, .4, 5.8, CREAM, TEAL, 116, 34, 3.0)
    head_feather(m, "pena_baixa", 5.3, 29.4, -.8, 5.6, "b98a58", TEAL_L, 64, 30, 2.8)
    write(mirror(m), "npc_ventano_r4", metals=("fivela", "argola_", "chave", "elo_"))


if __name__ == "__main__":
    tecela()
    guardiao()
