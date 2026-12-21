#!/usr/bin/env python3
"""Fonte dos NPCs Feericos r2 (Fiandeira, missoes), r3 (Cardo, colhedor de orvalho) e r4 (Musgoso,
jardineiro), seguindo docs/concept/turnaround/feerico_r{2,3,4}.webp (a imagem vale mais que o texto).

Mesma escala/pintura de build_npc_feerico.py (2 px por unidade, atlas 256).
Desenho em "coordenadas de quem olha" (-X = esquerda da figura na tela, frente = -Z); espelhar()
passa para o Blockbench, onde rightArm fica em +X.
Os antebracos e maos que seguram cajado/cesto ficam no osso body (so o ombro balanca), para o objeto
nao se soltar das maos quando o NPC anda.
Rodar: /usr/bin/python3 art/blockbench/build_npc_feerico_b.py
"""
import math

from build_npc_feerico import LEGS, disc, espelhar, skeleton, write
from build_npc_santuario import Model, _band, cloth, flat, hair, hexc, leather, metal, per, pixmap, tone, wood

SIDE = {"south": 5, "east": 11, "west": 17, "up": 3, "down": 8, "north": 0}


# ---------------------------------------------------------------- pinceis
def blotch(base, spots, size=(19, 17), seed=0):
    """manchas de musgo/uso em retangulos fixos (x, y, w, h, cor), com borda recortada."""
    base = flat(base) if isinstance(base, str) else base

    def p(f, u, v, W, H):
        col = base(f, u, v, W, H)
        a, b = (u + SIDE[f] + seed) % size[0], (v + seed * 3 + (f == "south") * 4) % size[1]
        for x, y, w, h, c in spots:
            if x <= a < x + w and y <= b < y + h and not (w > 2 and h > 2 and a in (x, x + w - 1) and b in (y, y + h - 1)):
                k = .1 if b == y else (-.14 if b == y + h - 1 else 0)
                if f == "down":
                    k -= .25
                return tone(hexc(c), k)
        return col
    return p


def ragged(base, depth=(3, 1, 0, 2, 4, 2, 0, 1, 3, 0, 1), dark=-.45):
    """barra gasta: as ultimas linhas viram dentes escuros (sem alpha)."""
    def p(f, u, v, W, H):
        col = base(f, u, v, W, H)
        if f in ("up", "down"):
            return col
        d = depth[(u + SIDE[f]) % len(depth)]
        if v >= H - min(d, H // 3):
            col = tone(col, dark)
        elif v == H - min(d, H // 3) - 1:
            col = tone(col, .1)
        return col
    return p


def drape(h, spots=(), size=(19, 17), seed=0):
    """pano solto: sem contorno por cubo (os degraus viram um tecido so), dobras verticais."""
    c = hexc(h)

    def base(f, u, v, W, H):
        if f == "up":
            return tone(c, .12)
        if f == "down":
            return tone(c, -.3)
        k = (u + SIDE[f]) % 7
        return tone(c, -.17) if k == 2 else tone(c, .1) if k == 3 else c
    return blotch(base, spots, size, seed)


def cape(h, patches=(), n=3, hem=0):
    """manto caido: poucas dobras verticais continuas, que abrem para baixo."""
    c = hexc(h)

    def p(f, u, v, W, H):
        if f == "up":
            return tone(c, .12)
        if f == "down":
            return tone(c, -.3)
        col = c
        if f in ("north", "south"):
            t = v / max(1, H - 1)
            x = (u + .5 - W / 2) / (1 + .35 * t) + W / 2
            step = W / n
            k = (x % step) / step
            col = tone(c, .2 if .2 <= k < .42 else (-.24 if .68 <= k < .86 else (.07 if k < .55 else -.07)))
            if v < 2:
                col = tone(c, .14)
            for px_, py, pw, ph, ph_c in patches:
                if px_ <= u / W < px_ + pw and py <= t < py + ph and (u + v * 2) % 7:
                    col = tone(hexc(ph_c), -.08 if k >= .68 else .04)
        else:
            col = tone(c, -.14)
        if hem and v >= H - 1 - (0, 1, 0, 0, 2, 1)[(u + SIDE[f]) % 6]:
            col = tone(col, -.24)
        return col
    return p


def profile(skin, locks, rows, pal):
    """lado da cabeca: metade da frente e' rosto de perfil, o resto cabelo. Colunas: frente -> tras."""
    art = pixmap([r.replace("h", ".") for r in rows], pal, base=locks)

    def east(f, u, v, W, H):
        return art(f, u, v, W, H)

    def west(f, u, v, W, H):
        return art(f, W - 1 - u, v, W, H)
    return dict(east=east, west=west)


def patch(h, stitch="54444c"):
    """remendo: borda costurada com pontos de 1 px."""
    c, s = hexc(h), hexc(stitch)

    def p(f, u, v, W, H):
        col = _band(c, f, u, v, W, H, outline=False)
        edge = u in (0, W - 1) or v in (0, H - 1)
        if edge:
            col = s if (u + v) % 2 == 0 else tone(c, -.2)
        return col
    return p


def drop(f, u, v, W, H):
    """gota de orvalho: toda acesa, com reflexo branco no alto."""
    if W < 2 or H < 2:
        return hexc("aef0f2"), True
    if u < max(1, W // 2) and v < max(1, H // 2):
        return hexc("f2ffff"), True
    if v == H - 1 or u == W - 1:
        return hexc("3f9cb4"), True
    return hexc("86dce4"), True


def gem(h, hi, dk):
    pal = {"c": h, "w": hi, "d": dk}
    return pixmap(["dwwcd", "wwccc", "wcccd", "ccccd", "cccdd", "cccdd", "ccddd", "dcddd"], pal, glow="cw")


def weave(h):
    """vime: fiadas trancadas."""
    c = hexc(h)

    def p(f, u, v, W, H):
        if f in ("up", "down"):
            return tone(c, -.1 if (u + v) % 4 < 2 else -.28)
        row = v // 2
        x = (u + row * 2) % 4
        col = tone(c, (.2, .06, -.06, -.38)[x])
        if v % 2:
            col = tone(col, -.2)
        return col
    return p


def thread_wound(f, u, v, W, H):
    """carretel: la creme enrolada + fios coloridos cruzados."""
    if f in ("up", "down"):
        return tone(hexc("b89c6c"), -.1 if max(abs(u - W / 2), abs(v - H / 2)) % 3 < 1 else .08)
    col = tone(hexc("d4bc88"), .14 if v % 3 == 0 else (-.2 if v % 3 == 2 else 0))
    k = u + SIDE[f]
    for off, sl, c in ((0, 1, "d0525c"), (8, -1, "4c84c0"), (15, 1, "6ca458")):
        if (v - sl * (k // 2) - off) % 22 == 0:
            col = hexc(c)
    return col


def rainbow(shift=0):
    cols = ("d0626c", "d88c50", "a8b458", "5ca478", "4c84c0", "8c68ac")

    def p(f, u, v, W, H):
        i = (max(u, v) // 3 + shift) % 6
        return tone(hexc(cols[i]), .1 if f == "up" else (-.12 if (u + v) % 2 else 0))
    return p


def ear_set(m, skin, dark, inner, y=25.2, droop=0):
    """orelha longa em 3 degraus, dos dois lados."""
    paint = per(flat(skin), north=pixmap(["ssssss", "skkkks", "sskkks", "SSSSSS"], {"s": skin, "S": dark, "k": inner}))
    sweep = dict(rot=[0, 32, 0], pivot=[-4.4, y, -1.2])
    z = .7
    m.pair(("head", "head"), "orelha", (-6.2, y, -1.6 + z), (-4.4, y + 2.6, -.2 + z), paint, **sweep)
    m.pair(("head", "head"), "orelha_meio", (-7.6, y + 1.2 - droop, -1.45 + z), (-6.0, y + 3.0 - droop, -.35 + z),
           paint, **sweep)
    m.pair(("head", "head"), "orelha_ponta", (-8.7, y + 2.3 - 2 * droop, -1.3 + z),
           (-7.4, y + 3.4 - 2 * droop, -.5 + z), flat(skin), **sweep)


# ================================================================ r2 FIANDEIRA (missoes)
def fiandeira():
    m = Model()
    skeleton(m)
    SKIN, HAIR = "ccb4d8", "7a7448"
    m.bone("core", "body", (.2, 19.0, -5.2))
    m.bone("mantle", "body", (0, 22.6, 3.0))
    m.bone("tail", "body", (-9.5, 30.0, 2.0))
    skin = flat(SKIN)
    moss = [(1, 2, 4, 3, "6c7444"), (11, 9, 5, 4, "5c6840"), (7, 13, 3, 3, "84805c"), (15, 1, 3, 2, "7c8458"),
            (3, 10, 2, 3, "8c7484")]
    tunic = blotch("9c8c90", moss)
    tunic_l = blotch("b4a4aa", moss, seed=5)
    under = blotch("5c6c48", [(2, 1, 4, 4, "7c6878"), (10, 6, 4, 3, "465438"), (6, 11, 3, 3, "879060")], (15, 14))
    cloak = drape("927a86", [(2, 3, 5, 4, "6c7048"), (12, 11, 4, 5, "887c54"), (8, 18, 5, 3, "605444"),
                             (16, 4, 3, 3, "94787c")], (21, 23))
    hood = drape("a08e7e", [(1, 1, 4, 3, "768048"), (9, 7, 5, 3, "687044"), (4, 11, 3, 2, "9c9460")], (16, 14))
    cuff = blotch("6e7c46", [(2, 0, 3, 2, "88904c"), (8, 3, 3, 2, "5a6438")], (13, 7))
    boot = leather("6c4a34", "a4805c")
    locks = hair(HAIR, "8a8450")

    # pernas: quase cobertas pela saia; botas amarradas
    m.pair(LEGS, "canela", (-3.4, 2.4, -1.5), (-.9, 11.2, 1.5), skin)
    m.pair(LEGS, "bota", (-3.9, 0, -2.4), (-.5, 2.2, 2.0), boot)
    m.pair(LEGS, "biqueira", (-3.8, 0, -3.6), (-.7, 1.6, -2.4), leather("7c5840", "b08c64"))
    m.pair(LEGS, "cano", (-3.7, 2.2, -1.9), (-.7, 4.4, 1.9),
           pixmap(["bbbbbb", "dddddd", "bbbbbb", "dddddd", "bbbbbb"], {"b": "8a6a4c", "d": "4c3428"}))

    # saias: verde por baixo, tunica remendada por cima com abas rasgadas
    m.box("body", "saia_verde", (-4.7, 3.6, -2.9), (4.7, 9.0, 3.0), ragged(under))
    m.box("body", "tunica_saia", (-5.0, 8.4, -3.2), (5.0, 13.2, 3.3), tunic)
    for n, x0, x1, y in (("a", -5.2, -2.6, 5.6), ("b", -2.6, -.9, 6.6), ("c", 1.0, 3.0, 6.2), ("d", 3.0, 5.2, 5.2)):
        m.box("body", f"aba_{n}", (x0, y, -3.4), (x1, 8.6, -2.7), ragged(tunic_l, (2, 0, 1, 3, 0), -.35))
    m.box("body", "remendo_saia", (2.0, 7.4, -3.75), (4.4, 9.8, -3.4), patch("62744c"))

    m.box("body", "torso", (-4.3, 13, -2.6), (4.3, 22.4, 2.6), tunic)
    m.box("body", "peitilho", (-1.7, 13.8, -3.0), (1.7, 19.8, -2.6), under)
    m.box("body", "cinto", (-5.1, 12.4, -3.35), (5.1, 13.8, 3.45), leather("5c3c2a", "987450"))
    m.pair(("body", "body"), "capelete", (-7.6, 19.0, -2.3), (-4.2, 21.2, 2.3), ragged(blotch("707a4c", moss, seed=3)))

    # gola/echarpe e manto com capuz caido
    m.box("body", "echarpe", (-5.0, 20.8, -3.6), (5.0, 23.2, 3.6), cloak)
    m.box("body", "echarpe_dobra", (-3.8, 19.6, -3.9), (-1.2, 21.2, -3.2), cloak)
    # um manto so, caindo dos ombros: folha inclinada + duas abas que alargam para baixo
    mc = "a68c9a"
    lean = dict(rot=[-6, 0, 0], pivot=[0, 22.0, 3.6])
    m.box("mantle", "manto_alto", (-4.6, 10.2, 3.1), (4.6, 22.0, 4.2),
          cape(mc, [(.08, .5, .22, .16, "7c8456"), (.66, .22, .2, .14, "8c6c80")], 3, 1), **lean)
    for n, x0, x1, px, a in (("e", -5.7, -3.3, -3.9, -5), ("d", 3.3, 5.7, 3.9, 5)):
        m.box("mantle", f"manto_lado_{n}", (x0, 9.9, 3.0), (x1, 21.8, 4.05), cape(mc, (), 1, 1),
              rot=[-6, 0, a], pivot=[px, 22.0, 3.6])
    # barra irregular, no mesmo plano da folha
    for n, x0, x1, y in (("a", -5.6, -3.0, 6.4), ("c", -1.0, 1.6, 7.4), ("d", 3.6, 5.8, 8.2)):
        m.box("mantle", f"manto_ponta_{n}", (x0, y, 3.15), (x1, 10.4, 4.12), cape(mc, (), 1, 1), **lean)
    m.box("mantle", "remendo_manto", (1.0, 12.4, 4.05), (3.8, 15.0, 4.45), patch("748460"), **lean)
    # capuz caido em bico sobre o manto
    m.box("mantle", "capuz_caido", (-4.0, 20.0, 3.4), (4.0, 23.0, 5.3), cape("8a7080", n=2, hem=1))
    m.box("mantle", "capuz_bico", (-2.2, 18.2, 3.8), (2.2, 20.2, 5.0), cape("8a7080", n=1, hem=1))

    # ombros (balancam) e antebracos presos ao cajado (parados)
    m.pair(("rightArm", "leftArm"), "manga", (-7.1, 15.6, -1.8), (-4.2, 21.2, 1.8), tunic_l)
    m.pair(("rightArm", "leftArm"), "manga_boca", (-7.4, 14.4, -2.1), (-4.1, 16.6, 2.1), cuff)
    hand = pixmap(["ssss", "ssss", "kkss", "ssss", "kkss"], {"s": "d4bce0", "k": "a88cb4"})
    m.box("body", "antebraco_r", (-6.6, 15.0, -5.4), (-3.9, 17.6, -.6), tunic_l)
    m.box("body", "punho_r", (-4.9, 14.8, -6.1), (-3.0, 17.8, -3.6), cuff)
    m.box("body", "mao_r", (-3.1, 15.0, -7.3), (.3, 17.6, -4.6), hand)
    m.box("body", "antebraco_l", (4.1, 12.6, -5.2), (6.7, 15.4, -.6), tunic_l)
    m.box("body", "punho_l", (2.6, 11.6, -6.0), (5.0, 14.6, -3.8), cuff)
    m.box("body", "mao_l", (-.1, 11.6, -7.2), (3.2, 14.2, -4.4), hand)

    # amuleto azul com cordao
    cord = flat("c89c50", False)
    m.box("body", "cordao_a", (-2.3, 20.4, -4.15), (-1.6, 23.0, -3.55), cord, rot=[0, 0, 26], pivot=[-1.9, 21.7, -3.8])
    m.box("body", "cordao_b", (1.6, 20.4, -4.15), (2.3, 23.0, -3.55), cord, rot=[0, 0, -26], pivot=[1.9, 21.7, -3.8])
    blue = gem("2c6cd8", "b4dcff", "183c8c")
    m.box("core", "amuleto", (-1.2, 17.8, -5.5), (1.6, 21.0, -3.6), blue)
    m.box("core", "amuleto_topo", (-.7, 20.9, -5.4), (1.1, 21.8, -3.7), metal("c8a058"))
    m.box("core", "amuleto_ponta", (-.6, 16.9, -5.35), (1.0, 17.9, -4.2), blue)

    # cajado-fuso: tudo gira junto em torno da ponta no chao
    P = (4.7, .46, -6.3)
    R = dict(rot=[19.5, 0, 23], pivot=list(P))

    def spin(name, half, s0, s1, paint, bone="body"):
        m.box(bone, name, (P[0] - half[0], P[1] + s0, P[2] - half[1]), (P[0] + half[0], P[1] + s1, P[2] + half[1]),
              paint, **R)

    stick = wood("7a4c2c")
    spin("cajado", (.65, .65), 0, 30.4, stick)
    flange = lambda f, u, v, W, H: (tone(hexc("b07c44"), .16 if max(abs(u - W / 2), abs(v - H / 2)) > min(W, H) / 2 - 2
                                         else -.14) if f in ("up", "down") else wood("8c5c32")(f, u, v, W, H))
    for n, s0 in (("flange_baixo", 30.0), ("flange_alto", 38.0)):
        spin(n + "_a", (4.0, 2.7), s0, s0 + 1.5, flange)
        spin(n + "_b", (2.7, 4.0), s0 + .05, s0 + 1.45, flange)
    spin("la_a", (3.1, 2.1), 31.4, 38.1, thread_wound)
    spin("la_b", (2.1, 3.1), 31.45, 38.05, thread_wound)
    spin("pino", (.8, .8), 39.4, 42.6, stick)
    spin("pino_ponta", (1.0, 1.0), 42.0, 43.0, wood("a0703c"))

    # fios soltos do carretel (tail_sway)
    blue_t, red_t, green_t = flat("5890d0", False), flat("d8606c", False), flat("80b464", False)
    # os fios pendurados fazem uma curva em degraus (segmentos que se sobrepoem)
    def strand(name, pts, paint, z0, z1, w=.6):
        for i, (x, y0, y1) in enumerate(pts):
            m.box("tail", f"{name}{i}", (x, y0, z0 + i * .02), (x + w, y1, z1 - i * .02), paint)

    strand("fio_azul", ((-10.7, 26.6, 29.8), (-11.2, 23.4, 26.8), (-10.6, 20.4, 23.6)), blue_t, .4, 1.0)
    m.box("tail", "fio_volta", (-10.2, 20.4, .45), (-8.6, 21.0, .95), red_t)
    strand("fio_sobe", ((-8.9, 20.6, 22.8), (-8.4, 22.5, 25.4), (-8.6, 25.1, 28.6)), red_t, .4, 1.0)
    strand("fio_rosa", ((-10.9, 27.4, 30.4), (-11.4, 25.4, 27.7), (-11.1, 23.6, 25.7)), green_t, 2.8, 3.4)
    m.box("tail", "fio_laco", (-11.2, 29.3, .5), (-9.6, 29.9, 3.3), green_t)
    # fio que escorre pela saia ate o chao (frente) e por tras
    m.box("body", "fio_saia", (-2.9, 6.0, -3.85), (-2.3, 15.4, -3.25), red_t)
    m.box("body", "fio_desce", (-3.8, .1, -3.85), (-3.2, 6.4, -3.25), blue_t, rot=[0, 0, -8],
          pivot=[-3.0, 6.2, -3.5])
    m.box("body", "fio_chao_a", (-7.4, 0, -4.0), (-3.8, .5, -3.4), rainbow(2))
    m.box("body", "fio_chao_b", (-7.6, .02, -5.8), (-7.0, .52, -3.6), rainbow(3))
    m.box("body", "fio_tras", (4.0, 0, 4.3), (4.6, 9.6, 4.9), red_t)
    m.box("body", "fio_tras_chao", (4.2, 0, 4.6), (7.2, .5, 5.2), rainbow(4))

    # cabeca
    m.box("body", "pescoco", (-1.9, 22.2, -1.7), (1.9, 23.4, 1.7), flat("9c84a8"))
    face = pixmap([
        "hhhhhhhhhhhhhhhhhh",
        "hhhhhhhhhhhhhhhhhh",
        "hhhhhhhhhhhhhhhhhh",
        "hhhhhhsshhhhhhhhhh",
        "hhhsssssshhhsshhhh",
        "hhsssssssssssssshh",
        "hssssBBssssBBsssSh",
        "hssBBsssssssssBBSh",
        "hsswEEsssssswEEsSh",
        "hssEEEssssssEEEsSh",
        "hsssssssssssssssSh",
        "hsccssssSSssssccSh",
        "hssssssssssssssssh",
        "hSsssssMMMMsssssSh",
        "SSSSSSSSSSSSSSSSSS",
    ], {"h": HAIR, "s": SKIN, "S": "9a82a8", "B": "54405c", "w": "eaf4ff", "E": "22386c", "c": "bc94bc",
        "M": "5c3c5c"})
    m.box("head", "cabeca", (-4.5, 23.2, -4.2), (4.5, 30.8, 4.2),
          per(skin, north=face, south=hood, up=hood, **profile(SKIN, locks, [
              "hhhhhhhhhhhhhhhhhh", "hhhhhhhhhhhhhhhhhh", "hhhhhhhhhhhhhhhhhh", "hhhhhhhhhhhhhhhhhh",
              "sshhhhhhhhhhhhhhhh", "sssssshhhhhhhhhhhh", "BBsssssshhhhhhhhhh", "sssssssshhhhhhhhhh",
              "wEssssssshhhhhhhhh", "EEssssssshhhhhhhhh", "sssssssshhhhhhhhhh", "ssccssssshhhhhhhhh",
              "sssssssshhhhhhhhhh", "MsssssssShhhhhhhhh", "SSSSSSSSShhhhhhhhh"],
              {"s": SKIN, "S": "9a82a8", "B": "54405c", "w": "eaf4ff", "E": "22386c", "c": "bc94bc", "M": "5c3c5c"})))
    m.box("head", "nariz", (-.6, 25.2, -4.55), (.6, 26.2, -4.2), flat("ac92b8", False))
    # capuz quadrado remendado
    m.box("head", "capuz_topo", (-5.0, 29.9, -4.75), (5.0, 32.0, 5.0), hood)
    m.box("head", "capuz_tras", (-4.9, 24.6, 3.4), (4.9, 30.0, 5.2), ragged(hood, (2, 0, 1, 3, 0), -.18))
    m.pair(("head", "head"), "capuz_lado", (-5.05, 27.8, -1.4), (-4.35, 30.0, 3.6), hood)
    m.box("head", "capuz_remendo", (-4.4, 29.6, -5.1), (-1.6, 31.6, -4.7), patch("74804c"))
    m.box("head", "capuz_remendo_b", (.4, 26.8, 5.1), (3.2, 29.4, 5.5), patch("76824e"))
    for n, x0, x1, y0 in (("a", -4.7, -3.2, 27.2), ("b", -3.2, -1.4, 29.0), ("c", .6, 2.2, 28.8), ("d", 2.8, 4.7, 27.8)):
        m.box("head", f"franja_{n}", (x0, y0, -4.65), (x1, 30.0, -4.2), locks)
    m.pair(("head", "head"), "mecha", (-4.95, 23.0, -.2), (-4.3, 28.0, 3.6), ragged(locks, (2, 0, 1), -.3))
    m.box("head", "cabelo_nuca", (-4.0, 22.9, 3.6), (4.0, 24.8, 4.7), ragged(locks, (2, 0, 3, 1), -.35))
    m.box("head", "remendo_rosto", (2.4, 23.5, -4.5), (3.8, 24.9, -4.2), patch("a890a0", "5c4458"))
    ear_set(m, SKIN, "947ca0", "8c6494")

    espelhar(m)
    write(m, "npc_feerico_r2", metals=("amuleto_topo",))


# ================================================================ r3 CARDO (colhedor de orvalho)
def cardo():
    m = Model()
    skeleton(m)
    SKIN, HAIR = "d6b8da", "8a6a56"
    m.bone("core", "body", (0, 18.6, -4.2))
    skin = blotch(SKIN, [(3, 4, 2, 2, "ccacd0"), (11, 1, 2, 1, "e0c4e2")], (15, 11))
    olive = [(1, 3, 4, 3, "7c8c40"), (9, 8, 4, 4, "506030"), (13, 1, 3, 2, "8c9848"), (4, 12, 3, 2, "445428")]
    apron = blotch("70823e", olive, (18, 16))
    apron_l = blotch("82944c", olive, (18, 16), seed=4)
    dress = blotch("cab4cc", [(2, 5, 3, 3, "a8a488"), (10, 2, 2, 4, "b498bc"), (6, 9, 2, 2, "8c9a6c")], (14, 13))
    blouse = blotch("d6c2d8", [(1, 4, 2, 2, "b8a0c0"), (7, 1, 2, 2, "a8ac90")], (11, 9))
    band = blotch("6c7c3c", [(2, 0, 2, 1, "94a058")], (7, 5))
    strap = leather("6a462c", "b08c5c")
    locks = blotch(hair(HAIR, "967458"), [(3, 2, 3, 2, "6c7040"), (12, 9, 2, 3, "7c7c48")], (17, 15))
    shoe = leather("765034", "b48c5c")

    # pernas lilas, sandalias com tiras cruzadas
    wrap = pixmap(["ssssss", "bssssb", "sbssbs", "ssbbss", "sbssbs", "bssssb", "bbbbbb"], {"b": "6c482c", "s": SKIN})
    m.pair(LEGS, "canela", (-3.5, 4.4, -1.6), (-.9, 11.4, 1.6), skin)
    m.pair(LEGS, "tiras", (-3.7, 1.8, -1.8), (-.7, 4.6, 1.8), wrap)
    m.pair(LEGS, "sapato", (-4.0, 0, -2.6), (-.5, 1.9, 2.1), shoe)
    m.pair(LEGS, "bico", (-3.8, 0, -3.5), (-.7, 1.3, -2.6), leather("865c3c", "c09864"))

    # vestido lilas e tunica verde por cima
    m.box("body", "saia_lilas", (-4.6, 4.8, -2.7), (4.6, 10.0, 2.8), ragged(dress, (2, 0, 1, 0, 3, 1, 0), -.3))
    m.box("body", "saia_lilas_barra", (-5.0, 4.4, -2.95), (5.0, 6.4, 3.05), ragged(dress, (2, 0, 1, 0, 3, 1, 0), -.3))
    m.box("body", "tunica_saia", (-4.9, 8.6, -3.1), (4.9, 13.2, 3.2), apron)
    for n, x0, x1, y in (("a", -5.1, -3.0, 6.6), ("b", -3.0, -1.0, 8.0), ("c", 1.4, 3.0, 7.6), ("d", 3.0, 5.1, 6.4)):
        m.box("body", f"aba_{n}", (x0, y, -3.3), (x1, 8.9, -2.6), ragged(apron_l, (1, 0, 2), -.35))
    m.pair(("body", "body"), "aba_lado", (-5.1, 7.2, -2.7), (-4.4, 8.9, 2.8), ragged(apron_l, (1, 0, 2), -.35))
    m.box("body", "aba_tras", (-5.0, 7.0, 2.6), (5.0, 8.9, 3.35), ragged(apron_l, (2, 0, 1, 3, 0), -.35))

    m.box("body", "torso", (-4.2, 13, -2.5), (4.2, 22.4, 2.5), blouse)
    m.box("body", "tunica_peito", (-3.4, 13.0, -3.1), (3.4, 19.4, -2.5), apron_l)
    m.pair(("body", "body"), "tunica_alca", (-3.6, 19.0, -3.0), (-1.9, 22.7, -2.45), apron_l)
    m.box("body", "tunica_costas", (-3.8, 13.0, 2.5), (3.8, 21.6, 3.1), apron)
    m.pair(("body", "body"), "tunica_ombro", (-3.8, 22.0, -2.9), (-1.9, 22.9, 3.0), apron_l)
    m.box("body", "cinto", (-5.05, 12.3, -3.35), (5.05, 13.7, 3.4), strap)
    m.box("body", "cinto_no", (2.0, 11.8, -3.8), (3.4, 14.0, -3.3), strap)

    # pingente de orvalho
    cord = flat("8a6038", False)
    m.box("body", "cordao_a", (-2.0, 19.4, -3.55), (-1.4, 23.0, -3.0), cord, rot=[0, 0, 24], pivot=[-1.7, 21.2, -3.2])
    m.box("body", "cordao_b", (1.4, 19.4, -3.55), (2.0, 23.0, -3.0), cord, rot=[0, 0, -24], pivot=[1.7, 21.2, -3.2])
    teal = gem("46ccc8", "d8fff8", "1c7c84")
    m.box("core", "pingente", (-1.3, 17.0, -4.3), (1.3, 20.0, -3.1), teal)
    m.box("core", "pingente_topo", (-.7, 19.9, -4.2), (.7, 20.6, -3.1), teal)
    m.box("core", "pingente_ponta", (-.7, 16.1, -4.2), (.7, 17.1, -3.2), teal)

    # mangas curtas rasgadas (balancam) + antebracos ate a alca do cesto (parados)
    m.pair(("rightArm", "leftArm"), "manga", (-7.2, 17.6, -1.9), (-4.2, 22.2, 1.9), ragged(blouse, (3, 1, 0, 2), -.3))
    m.pair(("rightArm", "leftArm"), "braco", (-6.8, 15.0, -1.45), (-4.4, 18.0, 1.45), skin)
    hand = pixmap(["ssss", "ssss", "kkks", "ssss", "kkks"], {"s": "e0c2e2", "k": "b08cb8"})
    for s, x0, x1, hx0, hx1 in (("r", -6.9, -4.6, -6.0, -3.4), ("l", 1.2, 6.4, -1.8, .8)):
        if s == "r":
            m.box("body", "antebraco_r", (x0, 14.6, -5.2), (x1, 17.2, -.4), skin)
            m.box("body", "bracadeira_r", (x0 - .2, 14.4, -5.6), (x1 + .2, 17.4, -4.0), band)
        else:
            m.box("body", "cotovelo_l", (4.3, 14.6, -4.0), (6.6, 17.2, -.4), skin)
            m.box("body", "antebraco_l", (.4, 14.7, -5.6), (5.8, 17.1, -3.4), skin)
            m.box("body", "bracadeira_l", (.8, 14.5, -5.8), (2.4, 17.3, -3.2), band)
        m.box("body", f"mao_{s}", (hx0, 14.4, -7.5), (hx1, 17.0, -4.8), hand)

    # cesto de vime com gotas (a frente, puxado para a esquerda de quem olha)
    wicker, rim = weave("ac7c3c"), weave("c4944c")
    m.box("body", "cesto", (-7.4, 6.6, -9.0), (1.4, 11.0, -4.0), per(wicker, up=flat("4c3420")))
    for n, a, b in (("frente", (-7.8, -9.4), (1.8, -8.4)), ("tras", (-7.8, -4.6), (1.8, -3.6))):
        m.box("body", f"cesto_borda_{n}", (a[0], 10.6, a[1]), (b[0], 11.8, b[1]), rim)
    m.box("body", "cesto_borda_e", (-7.8, 10.65, -8.6), (-6.8, 11.75, -4.4), rim)
    m.box("body", "cesto_borda_d", (.8, 10.65, -8.6), (1.8, 11.75, -4.4), rim)
    m.box("body", "alca_e", (-7.6, 9.0, -7.1), (-6.5, 15.4, -5.7), rim)
    m.box("body", "alca_d", (.5, 9.0, -7.1), (1.6, 15.4, -5.7), rim)
    m.box("body", "alca_topo", (-7.0, 14.9, -7.0), (1.0, 16.2, -5.8), rim)
    m.box("body", "agua", (-6.8, 10.6, -8.4), (.8, 11.3, -4.6), drop)
    for n, x, z, w, h in (("a", -6.0, -8.2, 2.6, 1.8), ("b", -2.8, -7.6, 3.0, 2.3), ("c", -4.4, -5.9, 2.2, 1.5)):
        m.box("body", f"orvalho_{n}", (x, 11.1, z), (x + w, 11.1 + h, z + 1.8), drop)
        m.box("body", f"orvalho_{n}_bico", (x + w / 2 - .5, 11.0 + h, z + .4), (x + w / 2 + .5, 12.2 + h, z + 1.4), drop)

    # gotas presas na roupa e no cabelo
    def dew(bone, n, x, y, z, w=1.2, h=1.3, d=.6, tip=True):
        m.box(bone, f"gota_{n}", (x, y, z), (x + w, y + h, z + d), drop)
        if tip:
            m.box(bone, f"gota_{n}_bico", (x + w * .25, y + h - .1, z + d * .2), (x + w * .75, y + h + .7, z + d * .8),
                  drop)

    dew("rightArm", "ombro_e", -6.6, 19.8, -2.4, 1.5, 1.7)
    dew("leftArm", "ombro_d", 5.4, 19.2, -2.4)
    dew("body", "saia", 2.6, 9.6, -3.6, 1.0, 1.4, .6, False)
    dew("body", "costas", -2.6, 18.6, 3.0, 1.0, 1.4, .6, False)

    # cabeca: cuia de cabelo castanho, rosto lilas
    m.box("body", "pescoco", (-1.9, 22.2, -1.7), (1.9, 23.4, 1.7), flat("a884b0"))
    face = pixmap([
        "hhhhhhhhhhhhhhhhhh",
        "hhhhhhhhhhhhhhhhhh",
        "hhhhhhhhhhhhhhhhhh",
        "hhhhsshhhhhsshhhhh",
        "hhhsssssshsssssshh",
        "hhssBBBssssssBBBsh",
        "hsssssssssssssssSh",
        "hssKKKssssssKKKsSh",
        "hsswEEsssssswEEsSh",
        "hssTTEssssssTTEsSh",
        "hsccccssssssccccSh",
        "hsccsssssSsssssccS",
        "hsssssMssssMsssssh",
        "hSssssmMMMMmssssSh",
        "SSSSSSSSSSSSSSSSSS",
    ], {"h": HAIR, "s": SKIN, "S": "a482ac", "B": "7a5640", "K": "243c48", "w": "f0ffff", "E": "1c8c94",
        "T": "4cd4cc", "c": "d892b0", "M": "7c4468", "m": "9c6488"})
    face_g = (lambda q: lambda f, u, v, W, H: (q(f, u, v, W, H), True) if v == 8 and u in (3, 12) else
              q(f, u, v, W, H))(face)
    m.box("head", "cabeca", (-4.5, 23.2, -4.2), (4.5, 30.8, 4.2),
          per(skin, north=face_g, south=locks, up=locks, **profile(SKIN, locks, [
              "hhhhhhhhhhhhhhhhhh", "hhhhhhhhhhhhhhhhhh", "hhhhhhhhhhhhhhhhhh", "hhhhhhhhhhhhhhhhhh",
              "sshhhhhhhhhhhhhhhh", "sssssshhhhhhhhhhhh", "sssssssshhhhhhhhhh", "KKKsssssshhhhhhhhh",
              "wEsssssssshhhhhhhh", "TEsssssssshhhhhhhh", "sccccsssshhhhhhhhh", "sscccssssshhhhhhhh",
              "sssssssssshhhhhhhh", "MsssssssSshhhhhhhh", "SSSSSSSSShhhhhhhhh"],
              {"s": SKIN, "S": "b492bc", "K": "243c48", "w": "f0ffff", "E": "1c8c94", "T": "4cd4cc",
               "c": "dc9cb8", "M": "7c4468"})))
    m.box("head", "nariz", (-.6, 25.4, -4.55), (.6, 26.3, -4.2), flat("b490bc", False))
    m.box("head", "cabelo_topo", (-4.95, 29.8, -4.7), (4.95, 31.9, 4.9), locks)
    m.box("head", "cabelo_tras", (-4.9, 23.0, 3.3), (4.9, 29.9, 5.1), ragged(locks, (3, 1, 0, 2, 4, 0), -.35))
    m.pair(("head", "head"), "cabelo_lado", (-5.0, 27.4, -2.6), (-4.35, 29.9, 3.4), locks)
    m.pair(("head", "head"), "cabelo_queda", (-4.95, 23.4, .2), (-4.35, 27.6, 3.4), ragged(locks, (2, 0, 1), -.3))
    m.pair(("head", "head"), "costeleta", (-4.8, 25.4, -4.6), (-3.8, 29.9, -2.6), ragged(locks, (2, 0), -.3))
    for n, x0, x1, y0 in (("a", -3.9, -2.2, 28.4), ("b", -2.2, -.4, 29.0), ("c", -.4, 1.4, 28.2), ("d", 2.4, 3.9, 28.6)):
        m.box("head", f"franja_{n}", (x0, y0, -4.65), (x1, 30.0, -4.2), locks)
    ear_set(m, SKIN, "a482ac", "b0749c")

    # orvalho no cabelo (topo, frente, lados e costas)
    dew("head", "topo_a", -3.6, 31.8, -3.6, 2.6, 1.0, 2.4, False)
    dew("head", "topo_b", 1.4, 31.8, .6, 1.8, .9, 1.8, False)
    dew("head", "testa", 2.2, 29.6, -5.2, 1.3, 1.5)
    dew("head", "lado_e", -5.5, 27.6, 1.0, .6, 1.3, 1.2)
    dew("head", "nuca", 2.0, 26.4, 5.0, 1.1, 1.4)
    dew("head", "orelha", 6.3, 26.4, 1.6, .9, 1.3, .7, False)

    espelhar(m)
    write(m, "npc_feerico_r3")


# ================================================================ r4 MUSGOSO (jardineiro)
def mossy(stone, spots, size=(19, 17), seed=0, drip=0):
    """pedra com blocos de 2x2 em dois tons + manchas de musgo; drip = musgo escorrendo do topo."""
    c = hexc(stone)

    def base(f, u, v, W, H):
        col = _band(c, f, u, v, W, H, outline=False)
        k = ((u // 2) * 5 + (v // 2) * 3 + SIDE[f] + seed) % 11
        return tone(col, -.14) if k == 0 else tone(col, .12) if k == 4 else col

    inner = blotch(base, spots, size, seed)
    if not drip:
        return inner
    lens = (2, 4, 1, 0, 3, 6, 2, 1, 0, 2, 5, 1, 0)

    def p(f, u, v, W, H):
        d = drip + lens[((u // 2) * 2 + SIDE[f] + seed) % 13]
        if f == "up" or (f != "down" and v < d):
            col = hexc("6c8428" if (u // 2 + v // 2) % 3 else "869c34")
            if f != "up" and v == d - 1:
                col = tone(col, -.22)
            return tone(col, .14) if f == "up" or v == 0 else col
        return inner(f, u, v, W, H)
    return p


def moss_clump(seed=0):
    """musgo: um tom com poucas manchas grandes, topo iluminado e barra escorrida."""
    lips = (0, 0, 1, 1, 0, 0, 0, 1, 0)

    def p(f, u, v, W, H):
        col = hexc("708a2a")
        k = ((u // 3) * 5 + (v // 3) * 7 + SIDE[f] + seed) % 9
        col = hexc("87a036") if k in (0, 5) else hexc("5c7424") if k == 3 else col
        if (u + seed + SIDE[f]) % 11 == 4 and v % 7 == 2:
            col = hexc("a8bc54")
        if f == "up":
            return tone(col, .16)
        if f == "down":
            return tone(col, -.3)
        if v == 0:
            return tone(col, .14)
        if H > 3 and v >= H - 1 - lips[((u + SIDE[f]) // 2) % 9]:
            col = tone(col, -.3)
        return col
    return p


def shroom_top(f, u, v, W, H):
    c = hexc("c89058")
    if f == "up":
        r = max(abs(u - W / 2) / (W / 2), abs(v - H / 2) / (H / 2))
        return tone(c, .34 if r > .7 else (-.12 if r < .35 else .08))
    if f == "down":
        return hexc("8c6444") if u % 2 else hexc("b08c64")
    return tone(hexc("ecd09c"), .06) if v == 0 else tone(c, -.12)


def shroom_gill(f, u, v, W, H):
    return tone(hexc("c4a478" if u % 3 else "9c7850"), 0 if f != "down" else -.15)


def euler(pitch, roll, yaw):
    """compoe Ry(yaw) Rx(pitch) Rz(roll) e devolve os angulos na ordem do Blockbench (Rz Ry Rx)."""
    def rot(ax, d):
        c, s = math.cos(math.radians(d)), math.sin(math.radians(d))
        M = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
        i, j = (ax + 1) % 3, (ax + 2) % 3
        M[i][i] = M[j][j] = c
        M[i][j], M[j][i] = -s, s
        return M

    def mul(A, B):
        return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    R = mul(mul(rot(1, yaw), rot(0, pitch)), rot(2, roll))
    return [round(math.degrees(a), 2) for a in (math.atan2(R[2][1], R[2][2]), -math.asin(R[2][0]),
                                                 math.atan2(R[1][0], R[0][0]))]


def musgoso():
    m = Model()
    skeleton(m)
    m.bones["rightArm"] = ("body", [-6.6, 20.6, 0])
    m.bones["leftArm"] = ("body", [6.6, 20.6, 0])
    STONE = "9cac94"
    M1, M2, M3 = "6c8428", "566c22", "8ca034"
    patches = [(1, 2, 4, 3, M1), (10, 0, 3, 2, M2), (13, 9, 5, 4, M1), (3, 11, 3, 4, M3), (8, 6, 2, 2, "b4ac78")]
    head_p = mossy(STONE, [(0, 12, 4, 3, M1), (15, 10, 3, 4, M2), (12, 14, 4, 2, M3), (2, 2, 3, 3, M1)],
                   (20, 17), drip=3)
    body_p = mossy("95a58d", patches, drip=2)
    leg_p = mossy("8a9a86", [(0, 3, 5, 4, M1), (4, 14, 4, 3, M2), (6, 9, 2, 3, M3)], (11, 19), seed=2)
    arm_p = mossy("a4b49a", [(1, 8, 4, 4, M1), (6, 15, 3, 3, M2), (3, 19, 2, 3, M3)], (10, 23), seed=4)
    blade = flat(M1, False)

    # pernas grossas de pedra com dedos
    m.pair(LEGS, "perna", (-4.5, 1.6, -2.1), (-.9, 11.6, 2.1), leg_p)
    m.pair(LEGS, "pe", (-4.8, 0, -2.8), (-.7, 1.9, 2.3), mossy("a0ac8c", [(2, 0, 3, 2, M1)], (9, 7)))
    m.pair(LEGS, "dedos", (-4.7, 0, -4.0), (-.8, 1.3, -2.8),
           pixmap(["sskssksS", "sskssksS"], {"s": "a8b494", "k": "4c5848", "S": "8c987c"}))
    m.pair(LEGS, "musgo_coxa", (-4.85, 6.4, -2.45), (-2.0, 9.4, 1.2), moss_clump(2))
    m.box("rightLeg", "musgo_pe", (-4.6, 2.2, -2.4), (-2.4, 4.2, -1.9), moss_clump(5))
    m.box("leftLeg", "musgo_tornozelo", (1.6, 3.0, -2.45), (4.7, 4.6, 2.4), moss_clump(1))

    # tronco
    m.box("body", "quadril", (-4.7, 11.0, -2.6), (4.7, 13.4, 2.6), body_p)
    m.box("body", "torso", (-5.0, 13.0, -3.0), (5.0, 22.4, 3.0), body_p)
    m.box("body", "musgo_peito", (-5.1, 18.2, -3.7), (-1.6, 21.8, -3.0), moss_clump(0))
    m.box("body", "musgo_peito_queda", (-4.2, 16.0, -3.55), (-2.8, 18.4, -3.0), moss_clump(3))
    m.box("body", "musgo_peito_d", (2.4, 19.0, -3.5), (5.1, 22.6, -2.9), moss_clump(4))
    m.box("body", "liquen", (-2.6, 14.0, -3.45), (-.6, 15.6, -3.0),
          pixmap([".aa.", "abba", ".bba", "a.b."], {"a": "d0c890", "b": "a8a070"}, base=body_p))
    m.box("body", "musgo_quadril", (-5.25, 11.8, -3.2), (-2.6, 13.6, 3.2), moss_clump(6))
    m.box("body", "musgo_costas", (-4.8, 16.8, 3.0), (2.4, 21.8, 3.8), moss_clump(1))
    m.box("body", "musgo_costas_b", (.4, 11.8, 2.8), (4.8, 15.4, 3.5), moss_clump(5))
    m.box("body", "musgo_costas_c", (-3.6, 14.8, 3.0), (-1.2, 17.0, 3.55), moss_clump(2))

    # bracos longos com maos de 3 dedos
    m.pair(("rightArm", "leftArm"), "braco", (-8.2, 15.4, -1.8), (-5.0, 22.0, 1.8), arm_p)
    m.pair(("rightArm", "leftArm"), "antebraco", (-8.6, 10.4, -1.9), (-5.6, 15.8, 1.6), arm_p)
    m.pair(("rightArm", "leftArm"), "mao", (-8.8, 8.2, -2.4), (-5.7, 10.7, 1.5),
           mossy("a2ae92", [(1, 0, 3, 2, M1)], (9, 8), seed=1))
    m.pair(("rightArm", "leftArm"), "dedo", (-8.8, 6.8, -2.4), (-7.6, 8.4, -.8), flat("98a488"))
    m.pair(("rightArm", "leftArm"), "polegar", (-6.4, 7.4, -2.3), (-5.5, 8.5, -.9), flat("8c987c"))
    m.pair(("rightArm", "leftArm"), "musgo_ombro", (-8.8, 19.8, -2.4), (-4.8, 23.0, 2.4), moss_clump(3))
    for n, x, y0, y1 in (("a", -3.9, 14.0, 16.2), ("b", -2.2, 16.6, 18.4), ("c", 3.4, 17.6, 19.2)):
        m.box("body", f"escorre_{n}", (x, y0, -3.45), (x + .7, y1, -2.95), moss_clump(2))
    m.pair(("rightArm", "leftArm"), "musgo_braco", (-8.9, 12.6, -2.2), (-6.6, 16.2, 1.9), moss_clump(1))
    m.box("rightArm", "musgo_fio", (-8.75, 17.8, -2.15), (-7.4, 20.0, -1.4), moss_clump(4))
    m.box("leftArm", "musgo_fio_l", (8.0, 9.4, -.6), (9.0, 12.8, .4), moss_clump(2))
    for bone, n, x, z in (("rightArm", "a", -8.0, -.8), ("rightArm", "b", -6.6, .6), ("leftArm", "c", 6.2, -.4),
                          ("leftArm", "d", 7.8, .8)):
        m.box(bone, f"broto_{n}", (x, 22.8, z), (x + .6, 25.0 if n in "ad" else 24.2, z + .6), blade,
              rot=[0, 0, 16 if n in "ac" else -16], pivot=[x + .3, 22.8, z + .3])

    # pa de jardinagem na mao direita do personagem, ponta para frente e para baixo
    R = dict(rot=euler(-28, 50, 34), pivot=[-7.2, 9.4, -1.4])
    steel = metal("a4acb4")
    m.box("rightArm", "pa_cabo", (-7.8, 8.8, -4.4), (-6.6, 10.0, 2.8), wood("8c5430"), **R)
    m.box("rightArm", "pa_anel", (-8.0, 8.6, -5.2), (-6.4, 10.2, -4.2), metal("a8743c"), **R)
    m.box("rightArm", "pa_haste", (-7.6, 9.0, -6.2), (-6.8, 9.8, -5.0), metal("70767e"), **R)
    for i, (w, z0, z1) in enumerate(((2.2, -8.4, -6.0), (1.6, -9.8, -8.4), (.8, -11.0, -9.8))):
        m.box("rightArm", f"pa_lamina_{i}", (-7.2 - w, 9.0 + i * .02, z0), (-7.2 + w, 9.7 - i * .02, z1), steel, **R)
    m.box("rightArm", "pa_nervura", (-7.6, 9.6, -9.6), (-6.8, 10.0, -6.0), metal("7c848c"), **R)

    # cabeca de pedra com coroa de musgo
    m.box("body", "pescoco", (-2.6, 22.2, -2.0), (2.6, 23.6, 2.0), flat("6c7a68"))
    face = pixmap([
        "gggggggggggggggggggg",
        "gggggggggggggggggggg",
        "ggggGggggggggggGgggg",
        "ggGssssGgggggGssggGg",
        "gGssssssssGGsssssgGg",
        "gsssssssssssssssssGg",
        "ssssssssssssssssssGs",
        "sskkkksssssssskkkkss",
        "sskwkksssssssskwkkss",
        "sskkkksssssssskkkkss",
        "sskkkksssssssskkkkss",
        "ssssssssssssssssssss",
        "gsssssssssssssssssss",
        "ggsssskkkkkkkkssssGg",
        "gggsssssssssssssGggg",
        "sgGsssssssssssssgggs",
        "SSSSSSSSSSSSSSSSSSSS",
    ], {"g": "728a2a", "G": "8ea43a", "s": "a8b89e", "S": "7c8a76", "k": "14181c", "w": "f4fff0"})
    face_g = (lambda q: lambda f, u, v, W, H: (q(f, u, v, W, H), True) if v == 8 and u in (3, 15) else
              q(f, u, v, W, H))(face)
    m.box("head", "cabeca", (-5.0, 23.4, -4.4), (5.0, 31.8, 4.4), per(head_p, north=face_g))
    m.box("head", "copa", (-5.4, 30.4, -4.8), (5.4, 33.0, 4.8), moss_clump(0))
    for n, x0, x1, y0, z0, z1 in (("fe", -5.5, -3.4, 27.6, -4.95, -4.2), ("fd", 3.0, 5.5, 29.0, -4.95, -4.2),
                                  ("le", -5.55, -4.8, 28.2, -4.2, .8), ("ld", 4.8, 5.55, 29.2, -1.0, 4.4),
                                  ("ta", -5.0, -1.0, 27.0, 4.2, 4.95), ("tb", -1.0, 2.0, 28.8, 4.2, 4.9),
                                  ("tc", 2.0, 5.2, 27.8, 4.2, 4.95)):
        m.box("head", f"musgo_{n}", (x0, y0, z0), (x1, 30.6, z1), moss_clump(len(n) + int(x0)))
    for n, x, z, h, a in (("a", -4.6, -2.6, 2.4, 18), ("b", -3.6, -2.2, 3.0, -4), ("c", -2.6, -2.7, 2.0, -22),
                          ("d", 3.8, 2.4, 2.2, -16), ("e", -3.0, 2.8, 1.8, 10)):
        m.box("head", f"capim_{n}", (x, 32.8, z), (x + .6, 32.8 + h, z + .6), blade, rot=[0, 0, a],
              pivot=[x + .3, 32.8, z + .3])

    # flor amarela
    stem = flat("4c7c28", False)
    m.box("head", "caule", (2.1, 32.8, -.9), (2.9, 37.0, -.1), stem)
    leaf = flat("5c9430")
    m.box("head", "folha_e", (-.3, 33.8, -1.0), (2.2, 34.8, 0), leaf, rot=[0, 0, -24], pivot=[2.2, 34.0, -.5])
    m.box("head", "folha_d", (2.8, 34.2, -1.0), (5.2, 35.2, 0), leaf, rot=[0, 0, 26], pivot=[2.8, 34.4, -.5])
    petal = flat("f4b828")
    F = dict(rot=[0, 30, 0], pivot=[2.5, 38.0, -.6])
    for n, x0, y0, x1, y1 in (("cima", 1.7, 38.6, 3.3, 40.6), ("baixo", 1.7, 35.4, 3.3, 37.4),
                              ("esq", -.1, 37.2, 2.1, 38.8), ("dir", 2.9, 37.2, 5.1, 38.8)):
        m.box("head", f"petala_{n}", (x0, y0, -1.1), (x1, y1, -.1), petal, **F)
    for n, dx, dy in (("a", -1, 1), ("b", 1, 1), ("c", -1, -1), ("d", 1, -1)):
        x, y = 2.5 + dx * 1.3, 38.0 + dy * 1.3
        m.box("head", f"petala_{n}", (x - .8, y - .8, -1.0), (x + .8, y + .8, -.2), flat("fcd448"), **F)
    m.box("head", "miolo", (1.5, 37.0, -1.5), (3.5, 39.0, -.9), flat("e07c1c"), **F)

    # orelhas-de-pau (cogumelos em prateleira)
    def shelf(bone, n, x0, y, z0, x1, z1):
        m.box(bone, f"cogumelo_{n}", (x0, y, z0), (x1, y + 1.0, z1), shroom_top)
        m.box(bone, f"lamela_{n}", (x0 + .8, y - .55, z0 + .7), (x1 - .8, y + .05, z1 - .7), shroom_gill)

    shelf("head", "cabeca_a", 4.8, 28.2, -2.4, 7.8, 2.0)
    shelf("head", "cabeca_b", 4.8, 25.8, -1.6, 7.0, 1.6)
    shelf("leftArm", "ombro_a", 7.6, 19.6, -2.0, 10.8, 2.0)
    shelf("leftArm", "ombro_b", 7.8, 17.4, -1.4, 10.0, 1.6)
    shelf("body", "peito_a", .6, 17.2, -5.4, 4.6, -2.8)
    shelf("body", "peito_b", 1.0, 14.8, -6.0, 5.6, -2.8)
    shelf("body", "costas_a", 1.0, 15.8, 3.0, 4.6, 5.6)
    shelf("body", "costas_b", 1.8, 13.8, 3.2, 4.4, 5.0)

    espelhar(m)
    write(m, "npc_feerico_r4", metals=("pa_lamina", "pa_haste", "pa_nervura", "pa_anel"))


if __name__ == "__main__":
    fiandeira()
    cardo()
    musgoso()
