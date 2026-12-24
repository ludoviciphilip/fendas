"""Cleriga corrompida (mini-chefe flutuante): modelo e clipes. Usada por build_culto.py.

Alvo: docs/concept/ref_raw/enemy_cult_cleric_1.webp. A geometria de repouso já flutua (botas em y=3,4).
"""
import math
import sys

sys.dont_write_bytecode = True
import bandidos_kit as K
import build_bandidos as B
import build_dis_desbotados as D
import culto_kit as C
from bandidos_kit import add, track, unit
from build_bandidos import drop_to, rest_q
from build_dis_desbotados import hexc, mmul, mt, mv
from culto_kit import bone_mat, robe, solid
from culto_kit import tatter as _tatter

BASE, MID, LITE, EDGE, DARK = "5a355c", "764470", "945c86", "b0728e", "4c2c52"
LIP = "a8628c"
WOOD, IRON = "7c3c36", "a08c98"


def tatter(*a, **k):
    return _tatter(*a, rows=1, **k)


def gem(base, lit, seed=0):
    """cristal aceso: face clara, aresta branca e uma sombra em faixa vertical."""
    a, b = hexc(base), hexc(lit)

    def p(f, u, v, W, H):
        if f == "up" or u == 0:
            return (b, True)
        if f == "down" or u == W - 1:
            return (tuple(int(c * .72) for c in a), True)
        return (b if (u == 1 and v < H // 2) else a, True)
    return p


def span(a, b):
    return (min(a, b), max(a, b))


def sides():
    return (("right", 1, "r"), ("left", -1, "l"))


def model():
    m = K.Rig("cleriga_corrompida")
    m.skeleton((1.8, 14.0, 0), (1.9, 9.8, -.3), (2.0, 5.6, .2), (0, 26.6, 0), (5.0, 25.0, 0), (7.6, 21.1, .4), (9.8, 18.4, -2.8))
    for side, s, t in sides():
        m.bone(f"skirtF{t}", "body", (2.2 * s, 18.4, -2.9))
        m.bone(f"skirtF{t}2", f"skirtF{t}", (2.9 * s, 12.8, -3.3))
        m.bone(f"skirtS{t}", "body", (4.2 * s, 18.4, 0))
        m.bone(f"skirtS{t}2", f"skirtS{t}", (5.2 * s, 12.8, 0))
        m.bone(f"veil{t.upper()}", "head", (4.5 * s, 32.0, 0))
        m.bone(f"sleeve{t.upper()}", f"{side}Forearm", [(a + 2 * b) / 3 for a, b in zip(m.limbs[side]["el"], m.limbs[side]["ha"])])
    m.bone("skirtB", "body", (0, 18.4, 2.8))
    m.bone("skirtB2", "skirtB", (0, 12.8, 3.4))
    m.bone("veilF", "head", (0, 31.0, -4.6))
    m.bone("veilF2", "veilF", (0, 27.0, -4.9))
    m.bone("veilB", "head", (0, 31.0, 4.4))
    m.bone("cape1", "body", (0, 25.6, 4.0))
    m.bone("cape2", "cape1", (-1.0, 18.6, 4.9))
    m.bone("cape3", "cape2", (-2.6, 11.8, 5.5))
    hand = m.limbs["right"]["ha"]
    m.bone("staff", "rightForearm", hand)
    wa = unit([.07, 1.0, -.05])
    we = unit(add([1, 0, 0], wa, -wa[0]))
    S = D.frame(wa, we)          # colunas: eixo do cajado, fio, normal
    S = mmul(S, mt(D.frame((0, 1, 0), (1, 0, 0))))
    top = [hand[i] + wa[i] * 16.8 for i in range(3)]
    m.bone("crystal", "staff", top)
    for i in range(4):
        m.bone(f"shard{i}", "body", (0, 22.0, 0))

    # ---- corpo por baixo
    m.box("body", "quadril", (-3.8, 16.0, -2.3), (3.8, 19.2, 2.3), robe(DARK, 1))
    m.box("body", "tronco", (-4.1, 18.6, -2.5), (4.1, 26.8, 2.5), robe(BASE, 2))
    for side, s, t in sides():
        m.cbox("body", f"trespasse_{t}", (1.9 * s, 23.0, -2.75), (2.6, 7.4, .6), robe(MID, 3 + s, trim=LITE), rot=[0, 0, -13 * s])
    m.box("body", "saia_miolo", (-3.6, 9.6, -2.2), (3.6, 16.4, 2.2), tatter(robe(DARK, 4), (2, 0, 3, 1, 4, 0)))
    m.box("body", "cinto", (-4.5, 18.0, -3.75), (4.5, 19.8, 3.0), robe("8e5850", 5, trim="a87060"))
    m.cbox("body", "cinto_no", (-1.2, 18.7, -3.95), (1.9, 2.2, .7), robe("a86c58", 6), rot=[0, 0, 12])
    m.cbox("body", "cinto_ponta", (-1.5, 15.8, -3.95), (1.3, 4.8, .45), tatter(robe("8e5850", 7), (1, 3, 0), lip="b07c68"), rot=[5, 0, -7])

    # ---- saia em tiras de dois segmentos
    for side, s, t in sides():
        for n, (x0, x1, y0, z, col) in enumerate(((.15, 2.5, 11.6, -3.25, BASE), (2.3, 4.6, 12.4, -3.05, MID))):
            a, b = span(x0 * s, x1 * s)
            m.box(f"skirtF{t}", f"tira_f{n}_{t}", (a, y0, z), (b, 18.5, z + .65),
                  tatter(robe(col, n + s, trim=LITE), (2, 0, 1, 3) if s > 0 else (0, 3, 1, 2), seed=n, lip=EDGE))
        for n, (x0, x1, y0, rz, col) in enumerate(((.3, 2.7, 5.6, 4, DARK), (2.5, 4.9, 6.8, 15, MID), (4.5, 6.6, 8.4, 25, DARK))):
            a, b = span(x0 * s, x1 * s)
            m.box(f"skirtF{t}2", f"barra_f{n}_{t}", (a, y0, -3.6 + n * .2), (b, 13.4, -3.0 + n * .2),
                  tatter(robe(col, 3 * n + s), (5, 1, 7, 2, 4, 0), seed=n + (s < 0), lip=LIP if n != 1 else EDGE),
                  rot=[0, 0, rz * s], pivot=[(x0 + x1) / 2 * s, 13.4, -3.3])
        a, b = span(3.9 * s, 4.9 * s)
        m.box(f"skirtS{t}", f"saia_lado_{t}", (a, 12.0, -2.8), (b, 18.6, 2.8), tatter(robe(MID, 9 + s), (2, 0, 4, 1, 3), lip=EDGE))
        a, b = span(4.5 * s, 5.4 * s)
        m.box(f"skirtS{t}2", f"saia_lado_baixo_{t}", (a, 6.0, -2.6), (b, 13.4, 3.1),
              tatter(robe(BASE, 11 + s), (4, 0, 6, 2, 5, 1), lip=LIP), rot=[0, 0, 21 * s], pivot=[5.0 * s, 13.4, 0])
        m.cbox(f"skirtS{t}", f"saia_lado_retalho_{t}", (5.1 * s, 15.4, -1.0), (.55, 6.0, 2.6),
               tatter(robe(LITE, 12), (2, 4, 0), lip=EDGE), rot=[0, 0, 12 * s])
    m.box("skirtB", "saia_tras", (-4.7, 12.0, 2.4), (4.7, 18.6, 4.0), tatter(robe(BASE, 13, trim=None), (2, 0, 3, 1, 4, 0), lip=EDGE))
    m.box("skirtB2", "saia_tras_baixo", (-6.8, 6.6, 3.2), (6.8, 13.4, 4.2), tatter(robe(DARK, 14), (5, 1, 6, 0, 4, 2, 7), lip=LIP))

    # ---- mantelete em camadas rasgadas sobre os ombros
    m.box("body", "manto_peito", (-5.2, 23.4, -3.35), (5.2, 27.0, -2.5), tatter(robe(MID, 15, trim=LITE), (2, 0, 3, 1, 4), lip=EDGE))
    m.box("body", "manto_costas", (-5.6, 22.0, 2.5), (5.6, 27.2, 4.4), tatter(robe(MID, 16), (1, 3, 0, 4, 2), lip=EDGE))
    m.box("body", "gola", (-4.8, 25.8, -3.1), (4.8, 27.6, 3.2), robe(LITE, 17, trim=EDGE))
    for side, s, t in sides():
        m.cbox("body", f"manto_ombro_alto_{t}", (4.9 * s, 26.3, 0), (3.6, 2.0, 6.8), robe(LITE, 18 + s, trim=EDGE), rot=[0, 0, -20 * s])
        m.cbox("body", f"manto_ombro_baixo_{t}", (5.7 * s, 24.2, 0), (2.6, 3.0, 7.2), tatter(robe(BASE, 20 + s), (2, 4, 0, 3, 1), lip=EDGE),
               rot=[0, 0, -18 * s])
        a, b = span(1.9 * s, 4.3 * s)
        m.box("body", f"estola_{t}", (a, 19.6, -3.75), (b, 26.6, -3.15), tatter(robe(LITE, 22 + s), (4, 0, 2, 5, 1), lip=LIP))

    # ---- capuz e véu que esconde o rosto
    m.box("head", "vazio", (-3.7, 26.8, -3.4), (3.7, 34.2, 2.6), solid("12070f", k=0))
    m.bone("face", "head", (0, 30.0, -3.0))
    rosto = C.overlay(bone_mat("b8a2aa"), ["..........", ".kk....kk.", ".eE....Ee.", ".t......t.", ".t......t.", ".t......t.",
                                            "..........", "...mmmm...", "...mMMm...", "....mm....", ".........."],
                      {"k": "4a2c3c", "e": "f070ff", "E": "ffd0ff", "t": "7a3a86", "m": "2a0c18", "M": "12040a"}, glow="eE")
    m.box("face", "rosto_palido", (-2.6, 27.2, -3.35), (2.6, 32.6, -2.95), rosto)
    m.box("head", "capuz_nuca", (-4.3, 26.8, 2.2), (4.3, 34.6, 5.2), robe(BASE, 30))
    m.box("head", "capuz_teto", (-4.2, 33.8, -4.5), (4.2, 35.5, 4.0), robe(MID, 31, trim=LITE))
    m.box("head", "capuz_cume", (-2.8, 35.2, -3.6), (2.8, 36.4, 4.4), robe(LITE, 32, trim=EDGE))
    m.box("head", "veu_testa", (-3.9, 30.6, -4.85), (3.9, 34.6, -4.0), robe(MID, 33, trim=LITE))
    for side, s, t in sides():
        a, b = span(3.5 * s, 4.7 * s)
        m.box("head", f"capuz_lado_{t}", (a, 28.0, -4.2), (b, 34.4, 3.8), robe(BASE, 34 + s))
        a, b = span(2.6 * s, 4.45 * s)
        m.box("head", f"capuz_quina_{t}", (a, 33.6, -4.35), (b, 35.0, 3.6), robe(MID, 36))
        a, b = span(3.6 * s, 4.95 * s)
        m.box(f"veil{t.upper()}", f"veu_lado_{t}", (a, 23.2, -3.2), (b, 30.0, 2.8), tatter(robe(MID, 37 + s), (3, 0, 5, 1, 4, 2), lip=EDGE))
    # tiras do véu: comprimentos desiguais, duas camadas
    for n, (x0, x1, y0, col) in enumerate(((-3.9, -2.3, 24.6, BASE), (-2.3, -.7, 23.0, MID), (-.7, .9, 24.0, DARK),
                                          (.9, 2.4, 22.4, BASE), (2.4, 3.9, 25.2, MID))):
        m.box("veilF", f"veu_tira{n}", (x0 + .12, y0 + 3.2, -4.8 - (n % 2) * .12), (x1 - .12, 31.2, -4.15), robe(col, 40 + n, trim=LITE))
        m.box("veilF2", f"veu_ponta{n}", (x0 + .1, y0, -5.05 - (n % 2) * .12), (x1 - .1, y0 + 3.7, -4.45),
              tatter(robe(col, 45 + n), (2, 0, 3, 1), seed=n, lip=EDGE))
    for n, (x, y0, y1) in enumerate(((-2.7, 28.0, 35.0), (.3, 29.4, 35.4), (2.7, 27.4, 34.8))):
        m.box("veilF", f"veu_sobre{n}", (x - .75, y0, -5.35), (x + .75, y1, -4.85), tatter(robe(LITE, 50 + n), (1, 3, 0), seed=n, lip=EDGE))
    m.box("veilB", "veu_costas", (-4.0, 22.6, 4.6), (4.0, 31.2, 5.8), tatter(robe(MID, 53), (4, 1, 6, 0, 3, 2), lip=EDGE))

    # ---- braços: mangas largas com pontas penduradas
    for side, s, t in sides():
        L = m.limbs[side]
        sh, el, ha = L["sh"], L["el"], L["ha"]
        a, fa = f"{side}Arm", f"{side}Forearm"
        along = lambda k: add(el, K.sub(ha, el), k)
        m.seg(a, f"braco_{t}", sh, el, 3.2, 3.4, robe(BASE, 60 + s), .6)
        m.cbox(a, f"ombreira_{t}", (sh[0] + .7 * s, sh[1] - .3, sh[2]), (3.7, 2.6, 4.6), tatter(robe(MID, 61 + s), (1, 2, 0), lip=EDGE),
               rot=[0, 0, 22 * s])
        m.seg(fa, f"manga_{t}", el, along(.55), 3.6, 3.9, robe(BASE, 63 + s), .4)
        m.seg(fa, f"manga_boca_{t}", along(.4), along(.78), 5.0, 5.4, robe(MID, 65 + s, trim=EDGE), .1)
        p = m.bones[f"sleeve{t.upper()}"]["pivot"]
        m.box(f"sleeve{t.upper()}", f"manga_queda_{t}", (p[0] - 1.4, p[1] - 8.0, p[2] - 1.0), (p[0] + 1.4, p[1], p[2] + 2.4),
              tatter(robe(DARK, 67 + s), (5, 0, 3, 1, 6, 2), lip=LIP))
        m.seg(fa, f"pulso_{t}", along(.65), along(.92), 1.7, 1.7, bone_mat("b08a78"), .1)
        m.cbox(fa, f"mao_{t}", (ha[0], ha[1] - .2, ha[2]), (2.7, 2.7, 2.7), bone_mat("d4ac94"))
        m.cbox(fa, f"dedos_{t}", (ha[0] - .2 * s, ha[1] - .4, ha[2] - 1.55), (2.4, 1.8, .7), bone_mat("be9680"))

    # ---- pernas pendentes e botinas
    for side, s, t in sides():
        L = m.limbs[side]
        hp, kn, an = L["hp"], L["kn"], L["an"]
        m.seg(f"{side}Leg", f"coxa_{t}", hp, kn, 2.6, 2.7, robe(DARK, 70), .4)
        m.seg(f"{side}Shin", f"canela_{t}", kn, an, 2.3, 2.4, robe("2e1830", 71), .3)
        x, z = an[0], an[2]
        m.box(f"{side}Foot", f"botina_{t}", (x - 1.4, 4.0, z - 1.5), (x + 1.4, 6.4, z + 1.4), robe("6a2e52", 72, trim="4a1e3a"))
        m.box(f"{side}Foot", f"botina_bico_{t}", (x - 1.25, 3.4, z - 2.4), (x + 1.25, 4.9, z + .4), robe("7c3860", 73, trim="4a1e3a"))

    # ---- capa rasgada, abrindo para o lado esquerdo
    m.box("cape1", "capa_alta", (-6.0, 18.2, 4.3), (5.2, 26.0, 4.9), robe(DARK, 80))
    m.box("cape2", "capa_meio", (-9.4, 11.4, 4.8), (4.2, 19.2, 5.4), tatter(robe(DARK, 81), (0, 1, 0, 2), lip=MID, holes=.05))
    m.cbox("cape2", "capa_aba", (-9.2, 14.8, 5.0), (5.0, 10.0, .5), tatter(robe(BASE, 82), (2, 5, 1, 4, 0), lip=LIP, holes=.07), rot=[0, 0, -26])
    m.box("cape3", "capa_baixa", (-12.6, 5.4, 5.4), (1.6, 12.4, 5.95), tatter(robe(DARK, 83), (6, 1, 4, 8, 2, 0, 5, 3), lip=LIP, holes=.12))
    m.cbox("cape3", "capa_ponta", (-12.2, 8.8, 5.55), (5.4, 7.4, .45), tatter(robe(BASE, 84), (1, 4, 0, 6, 2), lip=LIP, holes=.1), rot=[0, 0, -34])
    m.cbox("cape1", "capa_vinco", (-3.4, 20.0, 5.1), (1.6, 10.0, .5), tatter(robe(BASE, 85), (2, 0, 3), lip=EDGE), rot=[0, 0, -10])

    # ---- cajado: haste, anéis, travessa com ganchos, garras e cristais
    def staff(name, c, size, paint, bone="staff", rz=0, ry=0):
        """caixa no espaço do cajado (origem na mão, +Y ao longo da haste)."""
        ctr = [hand[i] + v for i, v in enumerate(mv(S, c))]
        rot = [round(v, 3) for v in D.to_euler(mmul(S, K.rot(0, ry, rz)))]
        m.cbox(bone, name, ctr, size, paint, rot=rot)

    staff("haste", (0, -.6, 0), (1.05, 27.6, 1.05), robe(WOOD, 90, k=1.4))
    staff("haste_punho", (0, 0, 0), (1.35, 4.4, 1.35), B.wraps("5a2c34", 2))
    staff("fe_ponteira", (0, -14.6, 0), (1.7, 1.3, 1.7), B.steel(IRON, 91, .05, False))
    staff("fe_ponteira_fim", (0, -15.6, 0), (1.0, 1.0, 1.0), B.steel("70606c", 92, .05, False))
    for n, y in enumerate((-12.4, 4.8, 8.6)):
        staff(f"fe_anel{n}", (0, y, 0), (2.0, .9, 2.0), B.steel(IRON, 93 + n, .05, False))
    staff("fe_travessa", (0, 8.6, 0), (6.4, .75, .9), B.steel(IRON, 96, .08, False))
    for s, t in ((1, "r"), (-1, "l")):
        staff(f"fe_gancho_{t}", (3.0 * s, 7.4, 0), (.75, 2.0, .8), B.steel(IRON, 97, .05, False))
        staff(f"fe_gancho_ponta_{t}", (2.45 * s, 6.7, 0), (.9, .65, .7), B.steel("8a7884", 98, .05, False))
        claw = robe("93464a", 99, k=1.2)
        staff(f"garra_base_{t}", (1.25 * s, 13.6, 0), (1.0, 3.4, 1.1), claw, rz=-44 * s)
        staff(f"garra_meio_{t}", (2.7 * s, 15.6, 0), (.95, 3.0, 1.0), claw, rz=-12 * s)
        staff(f"garra_ponta_{t}", (2.55 * s, 17.7, 0), (.75, 2.2, .8), robe("a85a5a", 100), rz=18 * s)
        staff(f"garra_dente_{t}", (3.5 * s, 16.8, 0), (.65, 1.9, .7), claw, rz=-40 * s)
    staff("garra_miolo", (0, 13.2, 0), (2.0, 2.4, 1.8), robe("93464a", 101))
    staff("cristal_grande", (0, 18.2, 0), (2.5, 6.4, 2.5), gem("e838ec", "ffc8ff"), "crystal", ry=45)
    staff("cristal_ponta", (0, 22.0, 0), (1.5, 1.7, 1.5), gem("ff78fc", "ffe8ff", 1), "crystal", ry=45)
    staff("cristal_a", (1.9, 17.2, -.3), (1.45, 4.2, 1.45), gem("d028e0", "ff9cff", 2), "crystal", rz=-24, ry=30)
    staff("cristal_b", (-1.85, 16.8, .3), (1.4, 3.8, 1.4), gem("d028e0", "ff9cff", 3), "crystal", rz=28, ry=20)
    staff("cristal_a_ponta", (2.85, 19.3, -.3), (.8, 1.3, .8), gem("ff78fc", "ffe8ff"), "crystal", rz=-24, ry=30)
    staff("cristal_b_ponta", (-2.8, 18.6, .3), (.75, 1.2, .75), gem("ff78fc", "ffe8ff"), "crystal", rz=28, ry=20)
    staff("cristal_c", (-.2, 16.0, -1.1), (1.0, 2.6, 1.0), gem("f048ec", "ffc0ff"), "crystal", ry=45)

    # ---- estilhaços de invocação (dormem dentro do tronco)
    for i in range(4):
        m.cbox(f"shard{i}", f"orb_estilhaco{i}", (0, 22.0, 0), (1.3, 3.2, 1.3), gem("c038e0", "ffb8ff", i), rot=[0, 45, 0])
        m.cbox(f"shard{i}", f"orb_lasca{i}", (0, 22.0, 0), (2.2, 1.2, 1.0), gem("9a28c0", "e890ff", i), rot=[0, 0, 45])
    return m, wa, we


def cleriga():
    m, wa, we = model()
    base = rest_q(m, wa, we)
    base.update(flare=0.0, sway=0.0, wave=0.0, capez=0.0, veil=0.0, cs=1.0, sr=0.0, sa=0.0, sy=22.0, ss=1.0)
    base.update(pool=0.0, spin=0.0, abre=0.0, under=0.0, sq=1.0, lagr=[0.0, 0.0, 0.0], lagl=[0.0, 0.0, 0.0])

    def extra(m, pose, prev, q):
        bx, hx = q["body_r"][0], q["head_r"][0]
        lie = max(0.0, min(1.0, 1.0 - q["drop"]))
        f, w, sway = q["flare"], q["wave"], q["sway"]
        hang = max(-12.0, min(45.0, -bx)) * lie
        pool = max(q["pool"], 1.0 - lie)
        abre = q["abre"]
        for _, s, t in sides():
            pose[f"skirtF{t}"] = {"r": [f * .55 + hang + pool * 62 + w * s * .4, 0, s * f * .25 + sway]}
            pose[f"skirtF{t}2"] = {"r": [f * .35 + w * .8 * s + pool * 14, 0, sway * .7]}
            pose[f"skirtS{t}"] = {"r": [-bx * .5 * lie, 0, s * (f * .9 + pool * 58) + sway]}
            pose[f"skirtS{t}2"] = {"r": [w * .5, 0, s * (f * .5 + pool * 16) + sway * .7]}
            T = t.upper()
            pose[f"veil{T}"] = {"r": [-(bx + hx) * .5 * lie, 0, s * (q["veil"] * .8 + pool * 8 + abre * .75) + sway * .6]}
            # pontas da manga pendem sempre para baixo
            fore = K.mmul(K.euler(pose[f"{'right' if t == 'r' else 'left'}Arm"]["r"]), K.euler(pose[f"{'right' if t == 'r' else 'left'}Forearm"]["r"]))
            W = mmul(m.world({**pose})["body"][0], fore)
            L = m.limbs["right" if t == "r" else "left"]  # relativo à guarda: em repouso o giro é zero
            W0 = K.orient(K.sub(L["ha"], L["el"]), L["pa"], K.sub(L["ha"], L["el"]), L["pa"])
            down = unit(K.lerp([0, -1, 0], mv(mt(W), mv(W0, [0, -1, 0])), .7))
            lag = q["lagr" if t == "r" else "lagl"]  # manga atrasada: puxa para onde a mão estava
            if any(lag):
                down = unit(add(down, mv(mt(W), mv(m.world({**pose})["body"][0], lag)), .1))
            K.set_rot(m, pose, f"sleeve{T}", D.rot_between((0, -1, 0), down), prev)
        pose["skirtB"] = {"r": [-f * .8 + min(0.0, -bx) - pool * 30 - w * .5, 0, sway]}
        pose["skirtB2"] = {"r": [-f * .5 - w - pool * 20, 0, sway * .7]}
        veil = max(-8.0, min(40.0, -(bx + hx)))
        if abre > 0:
            pose["face"] = {"p": [0, 0, -min(1.0, abre / 16.0) * .3]}
        pose["veilF"] = {"r": [(veil + q["veil"]) * lie + abre * 1.15, 0, sway * .6]}
        pose["veilF2"] = {"r": [(q["veil"] * .6 + w * .6) * lie + abre * .45, 0, sway * .5]}
        pose["veilB"] = {"r": [(-(bx + hx) * .4 - q["veil"] * 1.4) * lie - pool * 20 - abre * .7, 0, sway * .6]}
        cz = q["capez"]
        cape = q["cape"]
        pose["cape1"] = {"r": [(cape - max(0.0, bx)) * lie, 0, -cz * .4 + sway * .5]}
        pose["cape2"] = {"r": [cape * .45 * lie - w * .7, 0, -cz * .4 + sway * .5]}
        pose["cape3"] = {"r": [cape * .35 * lie - w, 0, -cz * .35 + sway * .6]}
        pose["crystal"] = {"s": [q["cs"]] * 3}
        for i in range(4):
            a = math.radians(q["sa"] + 90 * i + 45)
            pose[f"shard{i}"] = {"p": [q["sr"] * math.cos(a), q["sy"] - 22.0 + (q["sr"] / 12.0) * (1.4 if i % 2 else -1.4),
                                       q["sr"] * math.sin(a) * .55],
                                 "s": [q["ss"]] * 3, "r": [0, q["sa"] * .5 + q["spin"], 0]}

    def after(m, pose, prev, q, dead):
        if dead:
            return
        # o cajado nunca atravessa o chão: a mão sobe o que faltar
        low = K.low_of(m, pose, lambda c: c["bone"] in ("staff", "crystal"))
        if low < 0 and q["under"] <= 0 and q["sq"] >= 1:
            p = pose.setdefault("rightArm", {}).get("p", [0, 0, 0])
            d = mv(mt(m.world(pose)["body"][0]), [0, -low, 0])
            pose["rightArm"]["p"] = [a + b for a, b in zip(p, d)]
        if q["under"] > 0 or q["sq"] < 1:  # some/surge: depois de assentar o pano, afunda e recolhe tudo
            r = pose["root"].setdefault("p", [0, 0, 0])
            pose["root"]["p"] = [r[0], r[1] - q["under"], r[2]]
            pose["root"]["s"] = [q["sq"], 1.0, q["sq"]]

    def V(*a):
        return unit(list(a))

    def aim(q, wa_w, we_w):
        """eixo do cajado dado no mundo -> espaço do tronco inclinado/torcido."""
        T = mt(mmul(K.rot(*q.get("root_r", [0, 0, 0])), K.rot(*q["body_r"])))
        return dict(q, wa=mv(T, unit(list(wa_w))), we=mv(T, unit(list(we_w))))

    def P(root=0.0, body_r=(0, 0, 0), head_r=(0, 0, 0), rh=None, lh=None, staff=None, **kw):
        q = dict(root_p=[0, root, 0], body_r=list(body_r), head_r=list(head_r), **kw)
        if rh:
            q["rh"] = rh
        if lh:
            q["lh"] = lh
        if staff:
            q = aim(q, *staff)
        return q

    g = {}
    UP = ((.07, 1.0, -.05), (1, -.07, 0))

    def frac(t, L):
        return 2 * math.pi * t / L

    # ---- repouso: flutua e respira
    def idle(t):
        a = frac(t, 2.6)
        br, s = (1 - math.cos(a)) / 2, math.sin(a)
        q = dict(base)
        q["root_p"] = [0, .9 * br, 0]
        q["body_r"] = [-1.5 * br, 1.2 * s, 0]
        q["head_r"] = [1.0 * br, 2.5 * s, 0]
        q["rh"] = add(base["rh"], [0, .35 * br, -.2 * s])
        q["lh"] = add(base["lh"], [-.5 * br, .5 * math.sin(a - 1), .3 * s])
        q["flare"] = 2.5 * br
        q["wave"] = 2.5 * math.sin(a - 1.2)
        q["cape"] = -3.5 * br
        q["capez"] = 2.0 * br
        q["veil"] = 1.5 * br
        return q

    def float_idle(t):
        a = frac(t, 3.0)
        br, s = (1 - math.cos(a)) / 2, math.sin(a)
        q = dict(base)
        q["root_p"] = [0, 2.0 * br, 0]
        q["body_r"] = [-3.0 * br, 3.0 * s, 1.2 * s]
        q["head_r"] = [3.0 * br, -4.0 * s, -1.2 * s]
        q["rh"] = add(base["rh"], [.8 * br, 1.2 * br, -.5 * s])
        q["lh"] = add(base["lh"], [-2.2 * br, 2.8 * br, -1.0 * br])
        q["flare"] = 7.0 * br
        q["wave"] = 5.0 * math.sin(a - 1.0)
        q["sway"] = 2.5 * math.sin(a - .6)
        q["cape"] = -10.0 * br
        q["capez"] = 7.0 * br
        q["veil"] = 4.0 * br
        return q

    # ---- 1. espinhos: silhueta ALTA (cajado erguido a um braço, outro braço no alto)
    lift = P(1.0, (-6, 0, 0), rh=[10.6, 26.0, -6.0], lh=[-10.4, 22.0, -5.0], staff=UP, flare=8.0, cape=-8.0, capez=6.0, cs=1.15,
             rp=[1, -.4, .3], lp=[-1, -.4, .3])
    high = P(3.4, (7, 0, 0), (-8, 0, 0), rh=[7.6, 35.0, -2.0], lh=[-7.6, 34.6, -2.0], staff=UP, flare=16.0, cape=-20.0, capez=14.0,
             veil=7.0, cs=1.45, rp=[1, -.2, .2], lp=[-1, -.2, .2])
    high2 = dict(high, root_p=[0, 4.2, 0], flare=22.0, cs=1.6, cape=-26.0, capez=18.0)

    def windup_spikes(t):
        q = track(base, [(0, g), (10 / 24, lift), (20 / 24, high, "out"), (1.2, high2)], t)
        if t > .75:
            q["cs"] += .13 * math.sin((t - .75) * 38)
            q["sway"] = 1.6 * math.sin((t - .75) * 30)
        return q

    mid = P(1.6, (-6, 0, 0), rh=[9.4, 28.0, -8.4], lh=[-9.6, 27.0, -7.6], staff=((.05, .97, -.24), (1, -.05, 0)), flare=28.0,
            cape=-30.0, capez=18.0, cs=1.55, rp=[1, -.3, .2], lp=[-1, -.3, .2])
    slam = P(-2.8, (-17, 0, 0), (12, 0, 0), rh=[8.4, 20.0, -8.8], lh=[-10.6, 16.6, -5.4], staff=UP, flare=38.0, cape=-34.0,
             capez=22.0, veil=12.0, cs=1.6, rp=[1, -.2, .4], lp=[-1, -.2, .4], sway=0.0, wave=8.0)
    bounce = dict(slam, root_p=[0, -1.9, 0], flare=24.0, cape=-18.0, cs=1.35, wave=-6.0)

    def attack_spikes(t):
        # sem clipe de recuperação: depois do impacto (quadro 4) volta à guarda dentro do próprio golpe
        return track(base, [(0, windup_spikes(1.2)), (2 / 24, mid, "in"), (4 / 24, slam, "in"), (5 / 24, bounce, "out"), (.4, g)], t)

    # ---- 2. invocação: silhueta LARGA (cruz, capa aberta, estilhaços em órbita)
    gather = P(.4, (-12, 0, 0), (-10, 0, 0), rh=[6.6, 21.0, -8.0], lh=[-4.0, 21.0, -8.0], staff=((-.3, .95, -.1), (.95, .3, 0)),
               flare=-2.0, cs=1.0, rp=[1, -.5, .2], lp=[-1, -.5, .2])
    cross = P(2.8, (9, 0, 0), (13, 0, 0), rh=[17.0, 27.0, -.6], lh=[-17.0, 27.0, -.6], staff=((.34, .94, -.02), (.94, -.34, 0)),
              flare=18.0, cape=-12.0, capez=26.0, veil=5.0, cs=1.4, rp=[.2, -1, .3], lp=[-.2, -1, .3])
    cross2 = dict(cross, root_p=[0, 4.0, 0], capez=34.0, flare=24.0)

    def windup_summon(t):
        q = track(base, [(0, g), (10 / 24, gather), (22 / 24, cross, "out"), (1.5, cross2)], t)
        k = min(1.0, max(0.0, (t - 10 / 24) / (16 / 24)))
        ko = k * k * (3 - 2 * k)
        q["sr"] = 17.0 * ko
        q["sy"] = 22.0 + 12.0 * ko
        q["sa"] = 250.0 * max(0.0, t - 10 / 24)
        q["ss"] = 1.0 + .8 * ko
        q["wave"] = 4.0 * math.sin(t * 9) * ko
        return q

    end_sa = 250.0 * (1.5 - 10 / 24)
    push = P(-1.8, (-20, 0, 0), (13, 0, 0), rh=[10.8, 18.4, -8.6], lh=[-10.8, 14.6, -8.6], staff=((.34, .86, -.38), (.94, -.3, .15)),
             flare=30.0, cape=-30.0, capez=20.0, veil=10.0, cs=1.7, rp=[1, .2, .3], lp=[-1, .2, .3], wave=6.0)
    held_ = dict(push, root_p=[0, -1.2, 0], flare=20.0, cape=-16.0, capez=12.0, cs=1.2)
    over = P(3.4, (6, 0, 0), (6, 0, 0), rh=[16.4, 29.6, -2.0], lh=[-16.4, 29.6, -2.0], staff=((.24, .97, 0), (.97, -.24, 0)),
             flare=24.0, cape=-18.0, capez=30.0, cs=1.8, rp=[.2, -1, .3], lp=[-.2, -1, .3])

    def cast_summon(t):
        q = track(base, [(0, windup_summon(1.5)), (3 / 24, over, "out"), (6 / 24, push, "in"), (8 / 24, held_, "out"), (.6, g)], t)
        # os estilhaços mergulham no chão onde os lobos nascem (quadro 6 = 0,25 s)
        k = min(1.0, t / (6 / 24))
        q["sr"] = 17.0 - 2.0 * k
        q["sy"] = 34.0 - 27.0 * k ** 2
        q["sa"] = end_sa + 220.0 * min(t, 6 / 24)
        q["ss"] = 1.8 if t < 7 / 24 - 1e-6 else .02
        if t >= 8 / 24 - 1e-6:  # já sumiram: voltam para dentro do tronco
            q["sr"], q["sy"] = 0.0, 22.0
            q["sa"] *= max(0.0, (.6 - t) / (.6 - 7 / 24))  # o giro volta aos poucos (invisíveis)
            q["ss"] = 1.0 if t >= .6 - 1e-6 else .02
        return q

    # ---- 3. lança: silhueta DIAGONAL (tronco de lado, cajado nivelado atrás da cabeça, mão apontando)
    LANCE = ((.62, .34, -.71), (.75, -.28, .6))
    cock = P(.8, (-2, -28, 0), (2, 24, 0), rh=[10.6, 26.0, 1.0], lh=[-5.0, 25.0, -9.0], staff=LANCE, flare=8.0, cape=-10.0,
             capez=8.0, cs=1.3, rp=[1, -.5, .4], lp=[-1, -.6, .1])
    drawn = P(1.8, (6, -52, -4), (-4, 46, 3), rh=[10.4, 30.0, 4.0], lh=[-2.4, 27.0, -10.0], staff=LANCE, flare=12.0, cape=-18.0,
              capez=14.0, veil=4.0, cs=1.45, rp=[1, -.2, .4], lp=[-1, -.6, 0])

    def windup_lance(t):
        q = track(base, [(0, g), (6 / 24, cock), (10 / 24, drawn, "out"), (.5, drawn)], t)
        if t > 8 / 24:
            q["cs"] += .12 * math.sin((t - 8 / 24) * 50)
        return q

    THRUST = ((.12, -.04, -1.0), (1, 0, .12))
    mid_l = P(.4, (-6, -10, 0), (4, 10, 0), rh=[11.6, 27.0, -5.0], lh=[-8.0, 23.0, -7.0], staff=((.3, .1, -.95), (.95, 0, .3)),
              flare=18.0, cape=-26.0, capez=12.0, cs=1.6, rp=[1, -.4, .3], lp=[-1, -.3, .5])
    thrust = P(-.8, (-18, 24, 3), (14, -22, -2), rh=[11.6, 24.0, -10.4], lh=[-10.6, 19.0, 2.0], staff=THRUST, flare=26.0,
               cape=-36.0, capez=18.0, veil=10.0, cs=1.7, rp=[1, -.5, .2], lp=[-1, 0, .6])

    def attack_lance(t):
        return track(base, [(0, windup_lance(.5)), (1 / 24, mid_l, "in"), (2 / 24, thrust, "lin"), (.2, g)], t)

    flinch = P(.8, (13, 8, -5), (15, -12, -8), rh=[10.6, 20.0, -1.0], lh=[-10.6, 22.0, -2.0], flare=10.0, cape=-12.0, capez=8.0,
               veil=8.0, sway=4.0, cs=.8)
    hit = lambda t: track(base, [(0, g), (2 / 24, flinch, "out"), (.25, g)], t)

    # ---- morte: solavanco para cima, apaga e desaba de joelhos sobre o próprio manto
    arch = P(2.6, (18, 6, -6), (26, -8, -6), rh=[11.8, 27.0, -1.0], lh=[-11.8, 28.0, -1.0], flare=18.0, cape=-20.0, capez=18.0,
             veil=10.0, cs=1.8, rp=[1, -.4, .3], lp=[-1, -.4, .3])
    arch2 = dict(arch, root_p=[0, 3.2, 0], body_r=[21, 4, -8], cs=.7)
    fall = P(-7.0, (-10, -2, 4), (-12, 6, 6), rh=[10.4, 19.0, -4.0], lh=[-10.0, 18.0, -5.0], flare=30.0, cape=20.0, capez=10.0,
             drop=.3, cs=.6, rf=[.4, 3.0, -2.0], lf=[-.4, 3.0, 1.0])
    knees = P(-10.2, (-24, 4, 6), (-24, -6, 8), rh=[9.0, 17.0, -8.0], lh=[-8.6, 16.0, -8.0], drop=.8, cs=.5,
              rf=[.8, 5.4, 4.0], lf=[-.8, 5.4, 4.0], rfp=-50.0, lfp=-50.0)
    slump = dict(knees, root_p=[0, -11.0, 0], body_r=[-52, 6, 8], head_r=[-20, -10, 10], rh=[9.6, 19.0, -9.0], lh=[-9.0, 17.0, -10.0],
                 drop=1.0, cs=.45)

    def death(t):
        return track(base, [(0, g), (5 / 24, arch, "out"), (11 / 24, arch2), (19 / 24, fall, "in"), (24 / 24, knees, "in"),
                            (32 / 24, slump, "io"), (1.5, slump)], t)

    pick = lambda c: c["bone"] in ("staff", "crystal")
    C.make_clips(m, {
        "windup_spikes": (1.2, "once", windup_spikes, False), "attack_spikes": (.4, "once", attack_spikes, False),
        "windup_summon": (1.5, "once", windup_summon, False), "cast_summon": (.6, "once", cast_summon, False),
        "windup_lance": (.5, "once", windup_lance, False), "attack_lance": (.2, "once", attack_lance, False),
        "hit": (.25, "once", hit, False), "death": (1.5, "hold", death, True),
        "idle": (2.6, "loop", idle, False), "float_idle": (3.0, "loop", float_idle, False)},
        weapons=[("staff", "right", wa, we, "")], extra=extra, after=after, floats=True,
        drops=[drop_to("staff", (13.0, 1.1, -4.0), (.3, 0, -.95), (.95, 0, .3), wa, we, pick)])
    novos = golpes_novos(m, base, extra, after, wa, we)
    order = ("idle", "float_idle", "windup_spikes", "attack_spikes", "windup_summon", "cast_summon", "windup_lance",
             "attack_lance", "hit", "death") + novos
    K.write(m, order, ("fe_",))
    meas = C.measure(m, lambda c: c["name"].startswith(("haste", "cristal_grande", "fe_travessa")),
                     lambda c: c["name"] in ("tronco", "vazio", "capuz_nuca", "quadril"), 0.0,
                     [("windup_spikes", "attack_spikes"), ("windup_summon", "cast_summon"), ("windup_lance", "attack_lance"),
                      ("ritual", "ritual_quebra"), ("ritual_quebra", "ofegante"), ("windup_varre", "varre"), ("some", "surge"),
                      ("windup_chuva", "chuva"), ("windup_correntes", "correntes")])
    return m, meas


# ================================================================ golpes da luta grande (ações 9 a 21)
INSTANTES = (.1, .2, .6)  # soltura fora da grade de 1/24: ganham chave própria


def golpes_novos(m, base, extra, after, wa, we):
    """Mãos, cajado e pés são dados no MUNDO (frente = -Z, direita dela = +X)."""
    piv = m.bones["body"]["pivot"]
    UP = (.04, 1.0, -.03)

    def P(y=0.0, z=0.0, br=(0, 0, 0), hr=(0, 0, 0), rh=None, lh=None, wa=None, we=None, pes=None, **kw):
        inv = mt(K.rot(*br))
        q = dict(root_p=[0, y, z], body_r=list(br), head_r=list(hr), **kw)
        for nome, p in (("rh", rh), ("lh", lh)):
            if p is not None:
                q[nome] = add(piv, mv(inv, [p[0] - piv[0], p[1] - y - piv[1], p[2] - z - piv[2]]))
        if wa is not None:
            eixo = unit(list(wa))
            q["wa"] = mv(inv, eixo)
            fio = we or ((0, 0, -1) if abs(eixo[0]) > .8 else (1, 0, 0))
            q["we"] = mv(inv, unit(list(fio)))
        if pes:  # ((altura do tornozelo no mundo, z, ponta) direito, esquerdo)
            for k, s, (alt, pz, pitch) in zip("rl", (1, -1), pes):
                q[f"{k}f"] = [.6 * s, alt - m.limbs["right"]["an"][1] - y, pz]
                q[f"{k}fp"] = pitch
        return q

    def seq(keys):
        """cada chave herda a anterior."""
        full, cur = [], {}
        for k in keys:
            cur = {**cur, **k[1]}
            full.append((k[0], dict(cur), *k[2:]))
        return lambda t: track(base, full, t)

    def corta(v, a, b):
        return max(a, min(b, v))

    def arrasto(fn, L, loop=False):
        """véu, mangas e capa atrasados: comparam o corpo com o de 0,12 s antes."""
        def q_(t):
            q = dict(fn(t))
            old = fn((t - .12) % L if loop else max(0.0, t - .12))
            alto = lambda p: p["root_p"][1] + p["body_p"][1]
            fundo = lambda p: p["root_p"][2] + p["body_p"][2]
            queda, avanco = alto(old) - alto(q), fundo(old) - fundo(q)
            giro = old["body_r"][1] - q["body_r"][1]
            tomba = old["body_r"][0] - q["body_r"][0]
            if q["under"] <= 0:
                q["flare"] += corta(queda * 2.6, -4, 18)
                q["veil"] += corta(queda * 2.0 + tomba * .3, -9, 20)
                q["cape"] -= corta(avanco * 2.6 + queda * 2.0, -10, 22)
                q["capez"] += corta(abs(giro) * .2, 0, 8)
                q["sway"] += corta(giro * .16, -9, 9)
                q["wave"] += corta(tomba * .35, -8, 8)
            for k, h in (("lagr", "rh"), ("lagl", "lh")):
                q[k] = [corta((a - b) * .7, -5, 5) for a, b in zip(old[h], q[h])]
            return q
        return q_

    g = {}

    # ---------- 9. ritual: ajoelhada, cajado fincado à frente, cabeça baixa, cacos em roda
    def joelhos(br, y, hr, cs):
        return P(y, 0, br, hr, rh=(4.4, 16.4, -12.2), lh=(2.2, 19.6, -11.8), wa=(0, 1, .02), rp=[1, -.7, .3], lp=[-1, -.7, .3],
                 pes=((2.4, 5.2, -55.0), (2.4, 5.6, -55.0)), pool=.66, cape=-34.0, capez=10.0, flare=6.0, cs=cs)

    def ritual(t):
        a = math.pi * t  # 2 s: uma respiração, dois pulsos do cristal
        br = (1 - math.cos(a)) / 2 if t < 2 else 0.0
        q = {**base, **joelhos((-10 - 2.5 * br, 0, 0), -8.6 + .5 * br, (-17 + 4 * br, 0, 1.5 * math.sin(a)),
                               1.3 + .45 * math.sin(2 * a) ** 2)}
        q["veil"] = 2.0 * math.sin(a)
        q["wave"] = 3.0 * math.sin(a - 1.0)
        q["sway"] = 1.2 * math.sin(a)
        q.update(sr=14.5, sy=26.0 + 1.6 * math.sin(2 * a), sa=180.0 * t, spin=90.0 * t, ss=1.45)
        return q

    # ---------- 11. ofegante: um joelho no chão, pendurada no cajado (a brecha)
    def ofegante(t):
        a = 2 * math.pi * t  # duas respirações em 2 s
        br = (1 - math.cos(a)) / 2 if t < 2 else 0.0
        s = math.sin(math.pi * t)
        return {**base, **P(-7.6 + 1.2 * br, 1.2, (-24 + 11 * br, 9 + 2 * s, 5), (-20 + 19 * br, -9 - 5 * s, 9),
                            rh=(8.6 + .2 * s, 16.6, -9.6), lh=(-6.6, 8.6 + .9 * br, -7.0), wa=(-.07, 1.0, .06),
                            pes=((2.3, 5.8, -55.0), (2.3, -4.4, 0.0)), pool=.6, cape=-24.0 - 6 * br, capez=6.0, flare=4.0 + 4 * br,
                            veil=3.0 - 3 * br, cs=.75 + .15 * br, rp=[1, -.2, .5], lp=[-1, .1, .6])}

    # ---------- 10. o ritual se parte e ela é jogada para trás, caindo na brecha
    estouro = P(-3.0, 5.0, (25, -8, -7), (16, 10, -10), rh=(13.0, 27.0, 1.0), lh=(-13.5, 25.0, -2.0), wa=(.55, .8, .24),
                pes=((6.0, -3.0, -20.0), (5.0, 3.0, -35.0)), pool=.1, flare=34.0, cape=16.0, capez=26.0, veil=12.0, abre=3.0,
                cs=2.1, rp=[1, -.4, .3], lp=[-1, -.4, .3])
    voo = dict(estouro, **P(-4.6, 7.5, (20, -12, -9), (16, 14, -12), rh=(12.5, 24.0, 4.0), lh=(-13.0, 20.0, 1.0), wa=(.5, .84, .2),
                            pes=((3.0, -1.0, -10.0), (2.6, 6.0, -40.0)), pool=.3, cs=.7, veil=8.0, abre=0.0))
    baque = P(-8.4, 4.5, (-30, 4, 8), (-22, -4, 10), rh=(10.0, 17.0, -6.0), lh=(-8.0, 8.0, -5.0), wa=(.02, 1.0, .1),
              pes=((2.3, 7.0, -55.0), (2.3, -1.0, 0.0)), pool=.7, flare=20.0, cape=-12.0, capez=8.0, veil=12.0, abre=0.0, cs=.6,
              rp=[1, -.2, .5], lp=[-1, .1, .6])

    def ritual_quebra(t):
        q = track(base, [(0, ritual(0)), (3 / 24, estouro, "out"), (7 / 24, voo, "out"), (13 / 24, baque, "in"),
                         (.8, ofegante(0), "out")], t)
        k = min(1.0, t / (7 / 24))
        if t < 9 / 24:  # os cacos estilhaçam para fora e somem
            q.update(sr=14.5 + 11 * k, sy=26.0 + 8 * k, sa=360.0 * t, spin=0.0, ss=max(.02, 1.45 - 1.5 * k))
        else:  # voltam minúsculos para dentro do tronco
            q.update(sr=0.0, sy=22.0, sa=0.0, spin=0.0, ss=1.0 if t >= .8 - 1e-6 else .02)
        return q

    # ---------- 12/13. varrida larga, da direita para a esquerda (à frente em 0,10)
    PE_V = ((3.8, 2.4, -10.0), (3.8, -2.6, 0.0))
    junta = P(-1.4, 0, (-10, -14, 2), (4, 12, -2), rh=(10.5, 21.0, -8.0), lh=(-6.0, 23.0, -9.0), wa=(.5, .8, -.3), we=(0, 0, 1), pes=PE_V,
              cs=1.2)
    armada = P(-2.2, 1.0, (-7, -48, 6), (4, 42, -5), rh=(11.0, 23.0, 5.0), lh=(-4.0, 24.0, -12.0), wa=(.62, .2, .76), we=(0, 1, 0),
               pes=((3.4, 4.0, -15.0), (3.4, -3.6, 0.0)), flare=10.0, cape=-8.0, capez=10.0, cs=1.45, rp=[1, -.5, .5],
               lp=[-1, -.6, 0])
    armada2 = dict(armada, **P(-2.8, 1.4, (-8, -54, 7), (4, 48, -6), rh=(10.5, 23.5, 6.5), lh=(-3.0, 24.0, -12.0),
                               wa=(.5, .24, .83), we=(0, 1, 0), cs=1.65))
    windup_varre = seq([(0, g), (6 / 24, junta), (10 / 24, armada, "out"), (.55, armada2, "out")])
    lado = P(-2.6, -.6, (-12, -22, 3), (6, 20, -3), rh=(12.6, 21.5, -10.0), lh=(-10.0, 23.0, -8.0), wa=(.98, 0, -.12), we=(0, 1, 0), cs=1.7)
    frente = P(-3.0, -2.2, (-17, 8, 0), (11, -6, 0), rh=(8.0, 20.0, -12.0), lh=(-13.0, 22.0, -1.0), wa=(-.22, -.07, -.97), we=(0, 1, 0),
               pes=((2.6, 3.0, -20.0), (2.6, -5.5, 0.0)), flare=24.0, cape=-22.0, capez=20.0, veil=8.0, cs=1.8, rp=[1, -.5, .2])
    cruza = P(-3.0, -2.6, (-18, 32, -4), (12, -26, 3), rh=(0.5, 20.0, -12.5), lh=(-13.0, 21.0, 5.0), wa=(-.9, -.03, -.44), we=(0, 1, 0),
              flare=28.0, cape=-26.0, capez=28.0, lp=[-1, -.2, .6])
    fim_v = P(-2.6, -2.2, (-13, 48, -6), (8, -38, 4), rh=(-4.0, 21.5, -9.0), lh=(-11.0, 19.0, 8.0), wa=(-.9, .14, .42), we=(0, 1, 0),
              flare=18.0, cape=-12.0, capez=18.0, veil=4.0, cs=1.3)
    para_v = dict(fim_v, **P(-2.4, -2.0, (-11, 45, -5), (6, -36, 4), rh=(-3.6, 21.0, -9.2), lh=(-10.6, 18.6, 7.4),
                             wa=(-.9, .18, .4), we=(0, 1, 0), cs=1.05, flare=10.0, cape=-6.0, capez=8.0))
    varre = seq([(0, windup_varre(.55)), (1 / 24, lado, "in"), (.1, frente, "lin"), (4 / 24, cruza, "lin"),
                 (6 / 24, fim_v, "out"), (.5, para_v, "out")])

    # ---------- 14/15. some no próprio véu e afunda; surge é o inverso
    abraca = P(1.2, 0, (-20, 14, 0), (-26, -10, 6), rh=(6.8, 22.0, -10.0), lh=(-2.0, 21.0, -8.4), wa=(.04, 1.0, -.1),
               abre=-9.0, veil=-4.0, flare=-6.0, cape=8.0, capez=-8.0, cs=1.6, rp=[1, -.6, .2], lp=[-1, -.6, .2], sq=.92)
    entra = dict(abraca, **P(-1.0, 0, (-30, 26, 0), (-30, -14, 8), rh=(6.4, 21.0, -9.6), lh=(-1.6, 20.0, -7.6),
                             wa=(.06, 1.0, -.06), flare=14.0, cape=-4.0, under=9.0, sq=.72, cs=1.2))
    fundo_s = dict(entra, under=30.0, sq=.5, flare=30.0, cs=.6)
    sumida = dict(fundo_s, under=50.0, sq=.3, cs=.2)
    some = seq([(0, g), (3 / 24, abraca, "out"), (5 / 24, entra, "in"), (8 / 24, fundo_s, "lin"), (.4, sumida, "lin")])
    surge = lambda t: some(max(0.0, .4 - t))

    # ---------- 16/17. ergue o cajado e o cristal ao céu; a chuva sai em 0,20
    recolhe = P(-2.0, 0, (-14, 8, 0), (-18, -4, 0), rh=(8.0, 20.0, -9.0), lh=(-2.5, 21.0, -9.0), wa=UP, cs=1.2, flare=2.0,
                rp=[1, -.6, .2], lp=[-1, -.6, .2])
    erguida = P(2.6, 0, (7, -6, 0), (18, 4, 0), rh=(7.2, 40.0, -3.6), lh=(-9.0, 37.0, -4.0), wa=(.03, 1.0, -.04), flare=16.0,
                cape=-18.0, capez=12.0, veil=6.0, abre=8.0, cs=1.7, rp=[1, -.2, .2], lp=[-1, -.2, .2])
    erguida2 = dict(erguida, **P(3.6, 0, (9, -7, 0), (24, 5, 0), rh=(6.8, 42.0, -3.0), lh=(-8.2, 39.6, -3.6),
                                 wa=(.0, 1.0, .02), cs=1.95, flare=20.0, capez=16.0))
    subida = seq([(0, g), (5 / 24, recolhe), (15 / 24, erguida, "out"), (.8, erguida2, "out")])

    def windup_chuva(t):
        q = subida(t)
        if t > .55:  # o cristal carrega: treme cada vez mais
            k = min(1.0, (t - .55) / .2) * (1 if t < .78 else 0)
            q["cs"] += .2 * k * math.sin(t * 52)
            q["sway"] = 1.8 * k * math.sin(t * 40)
        return q

    encolhe = P(1.0, 0, (-4, -2, 0), (4, 0, 0), rh=(8.0, 33.0, -5.0), lh=(-6.0, 29.0, -7.0), wa=(.02, 1.0, -.12), cs=1.5,
                flare=8.0, abre=0.0)
    solta_c = P(4.8, -.6, (13, -4, 0), (32, 2, 0), rh=(8.0, 45.0, -5.0), lh=(-13.0, 37.0, -3.0), wa=(.08, .99, -.1), flare=34.0,
                cape=-30.0, capez=26.0, veil=14.0, abre=22.0, cs=2.4, lp=[-1, -.5, .2])
    ecoa = P(3.6, 0, (9, -4, 0), (24, 2, 0), rh=(8.4, 41.0, -4.4), lh=(-14.0, 30.0, -3.0), flare=22.0, cape=-18.0, capez=18.0,
             abre=12.0, cs=1.4)
    paira = P(2.8, 0, (7, -3, 0), (18, 0, 0), rh=(8.8, 39.0, -4.0), lh=(-13.6, 27.0, -3.0), flare=16.0, cape=-12.0, capez=14.0,
              veil=5.0, abre=8.0, cs=1.55)
    chuva = seq([(0, windup_chuva(.8)), (.1, encolhe, "io"), (.2, solta_c, "in"), (9 / 24, ecoa, "out"), (15 / 24, paira),
                 (.9, paira)])

    # ---------- 18/19. mão ESQUERDA: puxa para trás e estende (correntes saem em 0,10)
    PE_C = ((3.8, -2.0, 0.0), (3.8, 2.0, -12.0))
    recua = P(-.8, .8, (0, 28, -2), (-2, -24, 2), rh=(11.5, 20.0, -6.0), lh=(-10.5, 22.0, 3.0), wa=(.2, .97, -.14), pes=PE_C,
              cs=1.15, rp=[1, -.5, .3], lp=[-1, -.4, .4])
    puxada = P(-1.4, 1.8, (6, 40, -4), (-6, -36, 4), rh=(11.0, 21.0, -8.0), lh=(-9.0, 27.0, 6.5), wa=(.18, .96, -.22), flare=10.0,
               cape=-6.0, capez=10.0, veil=3.0, cs=1.45, lp=[-1, -.1, .5])
    windup_correntes = seq([(0, g), (6 / 24, recua), (12 / 24, puxada, "out"), (.6, puxada)])
    estende = P(-2.2, -3.0, (-17, -32, 4), (12, 28, -3), rh=(12.5, 18.0, 4.0), lh=(-3.6, 25.0, -16.5), wa=(.34, .9, .28),
                pes=((2.8, 4.0, -20.0), (2.8, -5.0, 0.0)), flare=22.0, cape=-28.0, capez=18.0, veil=10.0, cs=1.7, rp=[1, -.2, .5],
                lp=[-1, -.8, 0])
    estica = dict(estende, **P(-2.4, -3.4, (-19, -36, 4), (14, 32, -3), rh=(12.6, 17.6, 4.6), lh=(-3.0, 24.6, -17.6),
                               wa=(.36, .89, .3), flare=24.0))
    agarra = P(-1.6, -1.4, (-6, -16, 2), (4, 14, -2), rh=(12.0, 18.6, 0.0), lh=(-6.0, 22.0, -12.5), wa=(.28, .95, .12),
               flare=10.0, cape=-10.0, capez=8.0, veil=3.0, cs=1.35, lp=[-1, -.6, .2])
    correntes = seq([(0, windup_correntes(.6)), (.1, estende, "in"), (4 / 24, estica, "out"), (9 / 24, agarra), (.5, agarra)])

    # ---------- 20. grito da troca de fase: dobra, joga a cabeça para trás, o véu se abre
    dobra = P(-2.6, 0, (-24, 0, 0), (-28, 0, 0), rh=(8.0, 22.0, -10.0), lh=(-3.4, 24.0, -9.6), wa=(.14, .98, -.1), flare=-4.0,
              cape=8.0, veil=-4.0, abre=-6.0, cs=.8, rp=[1, -.5, .2], lp=[-1, -.5, .2])
    grita = P(3.6, .6, (17, 0, 0), (38, 0, 0), rh=(16.0, 24.0, -1.0), lh=(-16.0, 24.0, -1.0), wa=(.55, .83, .05), flare=36.0,
              cape=-34.0, capez=28.0, veil=10.0, abre=42.0, cs=2.2, rp=[.2, -1, .4], lp=[-.2, -1, .4])
    grita2 = dict(grita, **P(4.4, .8, (20, 0, 0), (42, 0, 0), rh=(16.4, 25.0, 0.0), lh=(-16.4, 25.0, 0.0), wa=(.58, .81, .06),
                             abre=46.0, cs=2.0))
    cede_g = P(2.0, .4, (10, 0, 0), (20, 0, 0), rh=(13.0, 21.0, -3.0), lh=(-13.0, 21.0, -3.0), wa=(.3, .95, -.02), flare=18.0,
               cape=-16.0, capez=14.0, veil=5.0, abre=24.0, cs=1.4)
    g_fn = seq([(0, g), (6 / 24, dobra), (11 / 24, grita, "in"), (21 / 24, grita2), (1.2, cede_g)])

    def grito(t):
        q = g_fn(t)
        if .45 < t < 1.05:
            k = min(1.0, (t - .45) / .08) * min(1.0, (1.05 - t) / .2)
            q["head_r"] = [q["head_r"][0] + 1.5 * k * math.sin(t * 47), 6.0 * k * math.sin(t * 29), 3.0 * k * math.sin(t * 37)]
            q["sway"] = 3.5 * k * math.sin(t * 33)
            q["wave"] = 6.0 * k * math.sin(t * 26)
            q["abre"] += 5.0 * k * math.sin(t * 41)
        return q

    # ---------- 21. duas lanças: estocada lateral (0,20) e de cima para baixo (0,60)
    arma = P(.6, 1.0, (4, -48, -4), (-4, 42, 3), rh=(11.0, 27.0, 5.0), lh=(-3.0, 26.0, -12.0), wa=(.1, .06, -1.0), flare=8.0,
             cape=-8.0, capez=12.0, cs=1.45, rp=[1, -.3, .5], lp=[-1, -.6, 0])
    tiro1 = P(-1.2, -2.6, (-16, 22, 3), (13, -18, -2), rh=(9.4, 23.0, -13.0), lh=(-13.0, 20.0, 2.0), wa=(.0, -.05, -1.0),
              flare=24.0, cape=-30.0, capez=18.0, veil=9.0, cs=1.75, rp=[1, -.5, .2], lp=[-1, 0, .6])
    segue1 = dict(tiro1, **P(-1.4, -2.8, (-18, 27, 3), (14, -22, -2), rh=(8.0, 22.0, -13.0), lh=(-13.0, 19.0, 3.0),
                             wa=(-.1, -.1, -1.0), cs=1.3))
    alto = P(2.4, .6, (13, -18, -2), (-6, 16, 2), rh=(10.0, 35.0, 3.0), lh=(-7.0, 27.0, -13.0), wa=(.06, .5, -.86), flare=10.0,
             cape=-8.0, capez=12.0, veil=3.0, cs=1.6, rp=[1, 0, .4], lp=[-1, -.5, .2])
    alto2 = dict(alto, **P(2.8, 1.0, (15, -22, -2), (-7, 20, 2), rh=(10.0, 35.4, 4.6), lh=(-6.0, 27.6, -13.0),
                           wa=(.08, .6, -.8), cs=1.8))
    tiro2 = P(-2.6, -3.0, (-24, 14, 1), (18, -12, -1), rh=(8.4, 22.0, -13.6), lh=(-13.0, 17.0, 3.0), wa=(-.02, -.38, -.92),
              flare=32.0, cape=-34.0, capez=20.0, veil=13.0, cs=1.9, rp=[1, -.2, .3], lp=[-1, 0, .6])
    assenta = dict(tiro2, **P(-1.8, -2.0, (-16, 10, 1), (10, -8, -1), rh=(9.6, 20.6, -11.0), lh=(-11.6, 18.0, 0.0),
                              wa=(.0, -.12, -1.0), flare=14.0, cape=-12.0, capez=10.0, veil=4.0, cs=1.2))
    lanca_dupla = seq([(0, g), (3 / 24, arma, "out"), (.2, tiro1, "in"), (7 / 24, segue1, "out"), (10 / 24, alto),
                       (12 / 24, alto2, "out"), (.6, tiro2, "in"), (18 / 24, assenta, "out"), (.9, assenta)])

    clipes = {"ritual": (2.0, "loop", ritual), "ritual_quebra": (.8, "hold", ritual_quebra), "ofegante": (2.0, "loop", ofegante),
              "windup_varre": (.55, "hold", windup_varre), "varre": (.5, "hold", varre), "some": (.4, "hold", some),
              "surge": (.4, "hold", surge), "windup_chuva": (.8, "hold", windup_chuva), "chuva": (.9, "hold", chuva),
              "windup_correntes": (.6, "hold", windup_correntes), "correntes": (.5, "hold", correntes),
              "grito": (1.2, "hold", grito), "lanca_dupla": (.9, "hold", lanca_dupla)}
    C.AFTER.update(ritual_quebra="ritual", ofegante="ritual_quebra", varre="windup_varre", surge="some", chuva="windup_chuva",
                   correntes="windup_correntes")
    grade = K.times
    K.times = lambda L: sorted(set(grade(L)) | {t for t in INSTANTES if t < L})
    try:
        C.make_clips(m, {n: (L, lp, arrasto(fn, L, lp == "loop"), False) for n, (L, lp, fn) in clipes.items()},
                     weapons=[("staff", "right", wa, we, "")], extra=extra, after=after, floats=True)
    finally:
        K.times = grade
    return tuple(clipes)
