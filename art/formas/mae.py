"""5. Pele-mãe: a fera antiga. Semi-ereta, apoiada nos punhos, ~2,6 blocos até a ponta da galhada; musgo, osso e runas verdes."""
from base import *
import garra

PELO = "3a3427 4e4631 655a3e 8a7c55"
ESCURO = "19170f 24211a 322d22 4e4632"
BARBA = "4c4636 655d48 807760 a89d7e"
MUSGO = "33461c 486224 647f2e 93b044"
RUNA, RUNA_C = "46e07a", "c8ffd2"

pele = pelo(PELO, semente=3, ponta=.25)
escuro = pelo(ESCURO, semente=5, ponta=.3)
franja = pelo(PELO, barra=3, semente=7)
barba = pelo(BARBA, barra=4, semente=9)
musgo = pelo(MUSGO, barra=4, semente=11, ponta=.35)
musgo_liso = pelo(MUSGO, semente=12, ponta=.35)
osso_ = osso("d4c9a2", semente=6)
osso_liso = osso("d4c9a2", racha=False, semente=7)
galho = chifre("4a3a26", "dccfa8")
unha = osso("e0d5b0", racha=False, semente=8)
boca = liso("2e0d10")
presas = garras("e6dcc0", 4)


def runas(linhas, base):
    return mapa(linhas, {"g": RUNA, "w": RUNA_C, "d": "14200f"}, "gw", base)


# traços soltos (colchetes, pontos, um olho): nada que leia como número ou letra
PEITO = runas(["................", "...gg......gg...", "...g...ww...g...", "...g..w..w..g...", "......g..g......",
               "...g..w..w..g...", "...g...ww...g...", "...gg......gg...", ".......gg.......", "................"], pele)
FLANCO = runas(["..........", "....ww....", "...g..g...", "..g....g..", "..........", "....ww....", "...g..g...", "..g....g.."], escuro)
TESTA = runas([".........", "....w....", "...w.w...", "....w....", ".g.....g.", "........."], osso_liso)
OMBRO = runas(["........", "gg....gg", "g..ww..g", "...ww...", "g......g", "gg.gg.gg", "........"], musgo_liso)
PUNHO = runas([".......", "...w...", "..g.g..", ".g...g.", "..g.g..", "...w...", ".......", ".g...g.", "......."], franja)
CARA = mapa([
    "sbbbbbbbbbs",
    "bbbbbbbbbbb",
    "bbccbbbccbb",
    "bKKKcbcKKKb",
    "KKwgKbKgwKK",
    "cKKKcbcKKKc",
    "bccccbccccb",
    "sbbbbbbbbbs",
    "c sbbbbbs c",
], {"b": "d4c9a2", "s": "9c9070", "c": "6f654a", "K": "0d1208", "g": RUNA, "w": RUNA_C}, "gw")


def monta(A):
    A.osso("b_root", None, (0, 0, 0))
    A.osso("b_hips", "b_root", (0, 18, 7))
    A.osso("b_torso", "b_hips", (0, 19, 6))
    A.osso("b_head", "b_torso", (0, 29, -8))
    A.osso("b_jaw", "b_head", (0, 26, -13))
    A.par_osso("b_arm_r", "b_torso", (-10, 31, -3))
    A.par_osso("b_fore_r", "b_arm_r", (-13.5, 19, -2))
    A.par_osso("b_leg_r", "b_root", (-5.5, 18, 8))
    A.par_osso("b_shin_r", "b_leg_r", (-7, 10, 3))
    A.osso("b_tail", "b_hips", (0, 19, 12))

    # ---- corpo: anca baixa, peito enorme erguido, corcova de musgo
    A.box("b_hips", (-6.5, 13.5, 4), (6.5, 22.5, 13), franja, [14, 0, 0])
    A.box("b_torso", (-6.5, 17.5, -2), (6.5, 27, 8), face(escuro, east=FLANCO, west=FLANCO), [30, 0, 0])
    A.box("b_torso", (-10, 22.5, -9), (10, 35, 3), face(pele, north=PEITO), [24, 0, 0])
    A.box("b_torso", (-9, 32, -6.5), (9, 40, 5.5), face(franja, up=musgo_liso), [16, 0, 0])
    A.box("b_torso", (-9.6, 37.4, -5), (9.6, 41.4, 4.6), musgo, [12, 0, 0])
    A.box("b_torso", (-6.5, 29, 2.5), (6.5, 37, 8.5), musgo, [30, 0, 0])
    for p0, p1, w in (((0, 38, -1), (0, 42.6, 2), 3), ((0, 36.5, 4.5), (0, 41, 10), 2.8), ((0, 31, 5.5), (0, 34, 12), 2.6), ((0, 25, 6.5), (0, 27, 12), 2.2)):
        A.seg("b_torso", p0, p1, w, w, galho, .4)
    A.box("b_torso", (-7.6, 22.5, 6.6), (7.6, 31, 8.4), musgo, [24, 0, 0])
    A.par("b_torso", (-10.8, 24, -7), (-8.6, 31, -1), osso_, [20, 0, 6])                           # costelas expostas

    # ---- cabeça: baixa e à frente do peito, máscara de crânio e galhada
    A.box("b_head", (-5.5, 24.5, -15), (5.5, 34, -7), pele)
    A.box("b_head", (-5, 23, -11.5), (5, 33, -3.5), franja)                                        # o pescoço grosso
    A.box("b_head", (-5.4, 27.6, -17), (5.4, 36, -14.6), face(osso_liso, north=CARA))
    A.box("b_head", (-4, 34.6, -16.4), (4, 38, -13), face(osso_, north=TESTA))
    A.box("b_head", (-3, 25.6, -22), (3, 29.6, -16), face(osso_liso, south=boca, down=boca), [8, 0, 0])
    A.box("b_head", (-1.8, 27.6, -22.6), (1.8, 29.6, -21), liso("10130c"))
    A.box("b_head", (-2.8, 23.2, -21.6), (2.8, 25.6, -16.5), face(presas, down=boca, south=boca))
    A.box("b_jaw", (-3.4, 20.4, -20.6), (3.4, 24, -11), face(escuro, up=boca, north=osso_liso), [14, 0, 0], (0, 25, -12))
    A.box("b_jaw", (-3, 16.5, -17.5), (3, 23, -15.5), barba, [8, 0, 0])                        # barba de líquen
    A.par("b_head", (-7.4, 25, -13), (-4.6, 32, -8), barba, [0, 0, -12])
    # galhada: uma haste grossa que abre para fora e sobe, com três pontas
    A.par_seg("b_head", (-3.6, 34, -11), (-9.5, 39.5, -9), 2.8, 2.8, galho)
    A.par_seg("b_head", (-9.5, 39.5, -9), (-14, 41.5, -7), 2.2, 2.2, galho)
    A.par_seg("b_head", (-14, 41.5, -7), (-15.6, 42.6, -9), 1.5, 1.5, galho, .4)
    A.par_seg("b_head", (-9, 39, -9), (-8, 42.6, -11.8), 1.6, 1.6, galho, .4)
    A.par_seg("b_head", (-12, 40.5, -8), (-17.5, 39.5, -5), 1.4, 1.4, galho, .4)
    A.par("b_head", (-12, 34.5, -8), (-10, 40, -7.4), musgo)                                       # musgo que pende da galhada

    # ---- braços: colunas que acabam em punhos com garras
    A.par("b_arm_r", (-15.5, 27, -7.5), (-8, 36, 2.5), face(musgo_liso, north=OMBRO, east=OMBRO, west=OMBRO), [0, 0, 16])
    A.par("b_arm_r", (-15.8, 26.5, -7.9), (-9, 29.4, -7), musgo)                                   # musgo que escorre do ombro
    A.par("b_arm_r", (-16.4, 23.5, -6), (-11.5, 30, 1), musgo, [0, 0, 10])
    A.par_seg("b_arm_r", (-10.5, 31, -3), (-14, 19, -2), 6.2, 6.6, pele)
    A.par_seg("b_fore_r", (-13.8, 20, -2), (-14.6, 9, -7), 7, 7, face(franja, north=PUNHO, east=PUNHO, west=PUNHO))
    A.par_seg("b_fore_r", (-14.6, 11, -6.4), (-14.8, 5.5, -8.6), 4.6, 4.6, escuro)
    A.par("b_fore_r", (-18.2, 2.6, -13), (-11.4, 7.2, -6.6), escuro, [14, 0, 0])
    for x in (-17, -14.8, -12.6):
        A.par_seg("b_fore_r", (x, 4.6, -12), (x, .4, -16.4), 1.7, 2.2, afia(unha), .3)

    # ---- pernas de trás e cauda
    A.par_seg("b_leg_r", (-5.5, 18.5, 8.5), (-7.4, 10, 2.8), 6, 6.6, pele)
    A.par_seg("b_shin_r", (-7.4, 10.4, 3), (-7.6, 4.4, 10), 3.8, 4.2, escuro)
    A.par_seg("b_shin_r", (-7.6, 4.8, 10), (-7.8, 1.4, 6.6), 3.2, 3.2, escuro)
    A.par("b_shin_r", (-10.8, 0, .6), (-4.8, 2.8, 7.6), escuro)
    A.par("b_shin_r", (-10.6, 0, -1.8), (-5, 1.8, .6), garras("e0d5b0", 3))
    A.seg("b_tail", (0, 19.5, 11), (0, 14, 19), 4.4, 4.4, franja)
    A.seg("b_tail", (0, 14.4, 18.4), (0, 11.5, 24), 3, 3, musgo_liso)

    garra.primeira(A, pelo(PELO, barra=2, semente=15), escuro, unha, 1.3)


def clipes():
    V = D = 13.0
    respira = clipe(3.6, {
        "b_torso": {"r": onda(3.6, (1.8, 0, 0)), "p": onda(3.6, (0, .45, 0), .25)},
        "b_head": {"r": onda(3.6, (-2, 4, 0), .1)}, "b_jaw": {"r": onda(3.6, (4, 0, 0), .3, (4, 0, 0))},
        "b_arm_r": {"r": onda(3.6, (-1.4, 0, 0), .25)}, "b_arm_l": {"r": onda(3.6, (-1.4, 0, 0), .25)},
        "b_tail": {"r": onda(3.6, (0, 14, 0))},
    }, loop=True)

    def lado(s, fase, braco, perna, sobe):
        """um braço e a perna do lado oposto juntos: o passo de quem anda nos punhos"""
        o = "l" if s == "r" else "r"
        return {
            f"b_arm_{s}": {"r": onda(V, (braco, 0, 0), fase), "p": onda(V, (0, sobe, 0), fase + .25, (0, sobe * .5, 0))},
            f"b_fore_{s}": {"r": onda(V, (braco * .45, 0, 0), fase + .2)},
            f"b_leg_{o}": {"r": onda(V, (perna, 0, 0), fase), "p": onda(V, (0, sobe * .7, 0), fase + .25, (0, sobe * .35, 0))},
            f"b_shin_{o}": {"r": onda(V, (perna * .3, 0, 0), fase - .2)},
        }
    andar = clipe(V, {**lado("r", 0, 24, 22, 1.6), **lado("l", .5, 24, 22, 1.6),
                      "b_torso": {"r": onda(V, (1.5, 5, 3), 0, (4, 0, 0)), "p": onda(V, (0, .9, 0), 0, (0, -.2, 0), 8, 2)},
                      "b_head": {"r": onda(V, (3, -5, -3), .1, (-2, 0, 0))},
                      "b_tail": {"r": onda(V, (0, 16, 0), .2)}},
                  loop=True, anim_time_update="query.modified_distance_moved")
    # galope: os braços puxam juntos, as pernas empurram juntas, o tronco balança
    g = {}
    for s in "rl":
        atraso = 0 if s == "r" else .06
        g[f"b_arm_{s}"] = {"r": onda(D, (46, 0, 0), atraso, (-8, 0, 0)), "p": onda(D, (0, 3, 0), atraso + .25, (0, 1.5, 0))}
        g[f"b_fore_{s}"] = {"r": onda(D, (22, 0, 0), atraso + .2)}
        g[f"b_leg_{s}"] = {"r": onda(D, (40, 0, 0), atraso + .5), "p": onda(D, (0, 2.2, 0), atraso + .75, (0, 1, 0))}
        g[f"b_shin_{s}"] = {"r": onda(D, (18, 0, 0), atraso + .35)}
    correr = clipe(D, {**g, "b_torso": {"r": onda(D, (13, 0, 0), .2, (8, 0, 0)), "p": onda(D, (0, 2.2, 0), .05, (0, -.5, 0))},
                       "b_head": {"r": onda(D, (-11, 0, 0), .2, (-6, 0, 0))}, "b_tail": {"r": onda(D, (16, 0, 0), .5)}},
                   loop=True, anim_time_update="query.modified_distance_moved")
    vs = "math.clamp(query.vertical_speed, -12.0, 8.0)"
    ar = clipe(1.0, {
        "b_torso": {"r": [f"-{vs} * 1.8", 0, 0]},
        "b_head": {"r": [f"{vs} * 1.0", 0, 0]},
        "b_arm_r": {"r": [f"-40.0 + {vs} * 3.0", 0, 14]}, "b_arm_l": {"r": [f"-40.0 + {vs} * 3.0", 0, -14]},
        "b_fore_r": {"r": [-18, 0, 0]}, "b_fore_l": {"r": [-18, 0, 0]},
        "b_leg_r": {"r": [30, 0, 0]}, "b_leg_l": {"r": [22, 0, 0]},
        "b_shin_r": {"r": [22, 0, 0]}, "b_shin_l": {"r": [26, 0, 0]},
        "b_tail": {"r": [f"{vs} * 2.0", 0, 0]},
    }, loop=True)
    olha = clipe(1.0, {
        "b_head": {"r": ["query.target_x_rotation * 0.4", "math.clamp(query.target_y_rotation, -50.0, 50.0) * 0.6", 0]},
        "b_torso": {"r": ["query.is_sneaking ? 9.0 : 0.0", 0, 0]},
    }, loop=True)
    golpes = garra.golpes("b", forca=.75, jeito=.8)
    return {"laco": {"olha": olha}, "estado": {"parado": respira, "andar": andar, "correr": correr, "ar": ar}, "golpe": golpes}
