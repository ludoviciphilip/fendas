"""1. A Fera: bípede curvada, braços longos com garras, crina, focinho, cauda e máscara de osso partida."""
from base import *
import garra

PELO = "46342a 5d4434 75573d 94785a"
JUBA = "1d1618 2b2021 3b2b28 6a5243"
VENTRE = "7a604a 927459 a88968 c0a47c"
ESCURO = "241b19 33261f 443229 6a5340"

pele = pelo(PELO, semente=3, ponta=.25)
juba = pelo(JUBA, barra=3, semente=7)
juba_lisa = pelo(JUBA, semente=9)
franja = pelo(PELO, barra=3, semente=5)
ventre = pelo(VENTRE, semente=11, ponta=.25)
escuro = pelo(ESCURO, semente=13)
osso_ = osso("d9cba4", semente=1)
osso_liso = osso("d9cba4", racha=False, semente=2)
unha = garra_tinta = osso("e3d8ba", racha=False, semente=4)
corno = chifre("3d3026", "cbbd97")
boca = liso("4a1014")
dentes = garras("e6dcc0", 4)
tanga = pelo("3b2a1d 4d3723 62462c 7d5d3a", barra=4, semente=21, ponta=.1)

# a máscara partida: duas placas com um vão no meio; a da esquerda dele caiu um pouco e perdeu o canto de baixo
CORES_M = {"b": "ddcea8", "s": "a89874", "c": "7a6a4e", "K": "160e0d", "O": "ffd36a", "o": "ff7a22"}
MASCARA_D = mapa(["sbbbbbbc", "bbbbbbbb", "bbcccbbc", "bcKKKKcb", "cKKOoKKb", "bcKKKKcb", "bbcccbbc", "sbbbbbbs", "cbbbbbc "], CORES_M, "Oo")
MASCARA_E = mapa(["cbbbbbbs", "bcbbbbbb", "cbccccbb", "bKKKcKcb", "bKoKKKKc", "bcKKKKcs", "bbbcccbs", "cbbbc   ", "bbc     "], CORES_M, "Oo")


def monta(A):
    A.osso("f_root", None, (0, 0, 0))
    A.osso("f_hips", "f_root", (0, 14, 2))
    A.osso("f_torso", "f_hips", (0, 15, 2))
    A.osso("f_head", "f_torso", (0, 25, -5))
    A.osso("f_jaw", "f_head", (0, 24, -8))
    A.par_osso("f_arm_r", "f_torso", (-7, 25, -2))
    A.par_osso("f_fore_r", "f_arm_r", (-10.5, 17, -1))
    A.par_osso("f_leg_r", "f_root", (-3.6, 14, 3))
    A.par_osso("f_shin_r", "f_leg_r", (-4.2, 8, -1.5))
    A.osso("f_tail", "f_hips", (0, 15, 6))
    A.osso("f_tail2", "f_tail", (0, 13, 12))

    # ---- tronco: quadril estreito, barriga seca, peito enorme caído para a frente
    A.box("f_hips", (-4, 11.5, -.5), (4, 17, 5.5), escuro, [10, 0, 0])
    A.box("f_hips", (-4.6, 10, -1.2), (4.6, 15.4, 6), tanga, [8, 0, 0])
    A.box("f_torso", (-3.6, 15, -2.6), (3.6, 21.5, 3.6), ventre, [24, 0, 0])
    A.box("f_torso", (-6.5, 19, -6), (6.5, 27.5, 2.5), face(pele, north=ventre), [30, 0, 0])
    A.box("f_torso", (-7.4, 23.5, -5), (7.4, 30.5, 3.6), juba, [22, 0, 0])          # a corcova da crina
    A.box("f_torso", (-4.5, 28, -6.5), (4.5, 33, .5), juba, [34, 0, 0])
    A.box("f_torso", (-2, 25, .5), (2, 34, 4.5), pontudo(juba_lisa), [-22, 0, 0])   # mechas do dorso
    A.box("f_torso", (-1.6, 20, 3), (1.6, 29, 6), pontudo(juba_lisa), [-38, 0, 0])
    A.par("f_torso", (-7.6, 24, -.5), (-4.6, 33, 2.5), pontudo(juba_lisa), [-14, 0, 24])

    # ---- cabeça: baixa e à frente; a máscara é uma placa de osso por cima do focinho
    A.box("f_head", (-4, 23, -10.5), (4, 30.5, -3.5), pele)
    A.box("f_head", (-4.6, 21.5, -8), (4.6, 27, -4), juba)                          # barba e bochechas
    A.box("f_head", (-4.7, 24.8, -12), (-.3, 31.6, -10), face(osso_liso, north=MASCARA_D))
    A.box("f_head", (.5, 23.9, -11.7), (4.7, 30.9, -9.9), face(osso_liso, north=MASCARA_E), [0, 0, -7])
    A.box("f_head", (-5, 30.4, -12.4), (-.6, 32.2, -9.6), osso_, [0, 0, -9])        # sobrancelhas pesadas, caindo para o meio
    A.box("f_head", (.8, 29.8, -12.2), (5, 31.6, -9.6), osso_, [0, 0, 6])
    A.box("f_head", (-2.3, 24.2, -16), (2.3, 27.4, -11), face(osso_liso, south=boca, down=boca), [6, 0, 0])
    A.box("f_head", (-1.5, 26, -16.5), (1.5, 27.6, -15), liso("1d1413"))            # focinho preto
    A.box("f_head", (-2.1, 22.6, -15.6), (2.1, 24.4, -11.5), face(dentes, down=boca, south=boca))
    A.par("f_head", (-2.4, 21.2, -15.9), (-1.3, 24.4, -14.6), afia(osso_liso))              # presas
    A.box("f_jaw", (-2.3, 21, -14.8), (2.3, 22.8, -8.5), face(pele, up=boca, north=osso_liso), [17, 0, 0], (0, 23, -9))
    A.box("f_jaw", (-2, 22.6, -14.6), (2, 23.8, -13.4), face(lambda f, u, v, W, H: garras("e6dcc0", 3)(f, u, H - 1 - v, W, H)), [17, 0, 0], (0, 23, -9))
    A.par("f_head", (-5.4, 29.5, -7.5), (-2.8, 36, -6), pontudo(face(escuro, north=liso("6e3a34"))), [-18, 0, 26])   # orelhas
    # chifre direito inteiro, curvado para trás; o esquerdo é um toco quebrado
    A.seg("f_head", (-2.6, 30.5, -8), (-5, 35.5, -6), 2.4, 2.4, corno)
    A.seg("f_head", (-5, 35.5, -6), (-6.2, 37, -1.5), 1.9, 1.9, corno)
    A.seg("f_head", (-6.2, 37, -1.5), (-6.8, 35, 1.8), 1.2, 1.2, corno, .3)
    A.seg("f_head", (2.6, 30.5, -8), (4.6, 34, -6.5), 2.4, 2.4, corno)

    # ---- braços longos: ombro peludo, antebraço pesado, três garras que quase tocam o chão
    A.par_seg("f_arm_r", (-6.8, 25.5, -2.5), (-10.8, 17, -.5), 3.8, 4, pele)
    A.par("f_arm_r", (-10.6, 22.5, -5), (-5.8, 28, 1.6), juba, [0, 0, 24])
    A.par_seg("f_fore_r", (-10.8, 17.5, -.5), (-11.4, 9, -4.5), 4.6, 4.6, franja)
    A.par_seg("f_fore_r", (-11.4, 10, -4.2), (-11.6, 6.5, -5.8), 3.2, 3.2, escuro)
    A.par("f_fore_r", (-13.8, 4.6, -8.6), (-9.4, 7.6, -4), escuro, [20, 0, 0])
    for x, z, baixo in ((-13.1, -7.6, 1.4), (-11.6, -8.4, .4), (-10.1, -7.8, 1.0)):
        A.par_seg("f_fore_r", (x, 5.6, z), (x, baixo, z - 2.6), 1.2, 1.5, afia(unha), .2)

    # ---- pernas de bicho: coxa para a frente, jarrete atrás, pata no chão
    A.par_seg("f_leg_r", (-3.6, 14.5, 3), (-4.4, 8.5, -2), 4.4, 4.8, pele)
    A.par_seg("f_shin_r", (-4.4, 8.8, -1.8), (-4.6, 3.8, 3.6), 2.8, 3, escuro)
    A.par_seg("f_shin_r", (-4.6, 4.2, 3.6), (-4.7, 1, .8), 2.4, 2.4, escuro)
    A.par("f_shin_r", (-6.9, 0, -3.2), (-2.5, 2.2, 2), escuro)
    A.par("f_shin_r", (-6.7, 0, -5.2), (-2.7, 1.3, -3.2), garras("d6c8a6", 3))

    # ---- cauda
    A.seg("f_tail", (0, 15, 5), (0, 12.5, 12), 3, 3, pele)
    A.seg("f_tail2", (0, 12.6, 11.5), (0, 13, 18), 4.2, 4.2, franja)
    A.seg("f_tail2", (0, 13, 17), (0, 16, 22), 2.6, 2.6, juba)

    garra.primeira(A, pelo(PELO, barra=2, semente=5), escuro, unha)


# ---------------------------------------------------------------- clipes
def clipes():
    V, D = 9.43, 9.43   # ciclo em query.modified_distance_moved (o mesmo do passo do jogador)
    respira = clipe(3.0, {
        "f_torso": {"r": onda(3.0, (2.2, 0, 0)), "p": onda(3.0, (0, .35, 0), .25)},
        "f_head": {"r": onda(3.0, (-2.5, 3, 0), .1)}, "f_jaw": {"r": onda(3.0, (4, 0, 0), .3, (5, 0, 0))},
        "f_arm_r": {"r": onda(3.0, (-1.5, 0, 2), .2)}, "f_arm_l": {"r": onda(3.0, (-1.5, 0, -2), .2)},
        "f_tail": {"r": onda(3.0, (0, 12, 0))}, "f_tail2": {"r": onda(3.0, (0, 16, 0), -.18)},
    }, loop=True)

    def passo(L, perna, braco, inclina, quica):
        return clipe(L, {
            "f_leg_r": {"r": onda(L, (-perna, 0, 0)), "p": onda(L, (0, 1.2, 0), .25, (0, .4, 0))},
            "f_leg_l": {"r": onda(L, (perna, 0, 0)), "p": onda(L, (0, -1.2, 0), .25, (0, .4, 0))},
            "f_shin_r": {"r": onda(L, (perna * .35, 0, 0), .2)}, "f_shin_l": {"r": onda(L, (-perna * .35, 0, 0), .2)},
            "f_arm_r": {"r": onda(L, (braco, 0, 0), 0, (-inclina * .6, 0, 6))}, "f_arm_l": {"r": onda(L, (-braco, 0, 0), 0, (-inclina * .6, 0, -6))},
            "f_fore_r": {"r": onda(L, (braco * .4, 0, 0), .15, (-8, 0, 0))}, "f_fore_l": {"r": onda(L, (-braco * .4, 0, 0), .15, (-8, 0, 0))},
            "f_torso": {"r": onda(L, (2, 6, 0), 0, (inclina, 0, 0)), "p": onda(L, (0, quica, 0), 0, (0, -.3, 0), 8, 2)},
            "f_head": {"r": onda(L, (0, -4, 0), 0, (-inclina * .8, 0, 0))},
            "f_tail": {"r": onda(L, (0, 14, 0), .1, (inclina * .5, 0, 0))}, "f_tail2": {"r": onda(L, (0, 18, 0), -.1)},
        }, loop=True, anim_time_update="query.modified_distance_moved")

    vs = "math.clamp(query.vertical_speed, -12.0, 8.0)"
    ar = clipe(1.0, {
        "f_torso": {"r": [f"10.0 - {vs} * 1.6", 0, 0]},
        "f_head": {"r": [f"-6.0 + {vs} * 0.8", 0, 0]},
        "f_arm_r": {"r": [f"-44.0 + {vs} * 3.0", 0, f"34.0 - {vs} * 1.6"]}, "f_arm_l": {"r": [f"-44.0 + {vs} * 3.0", 0, f"-34.0 + {vs} * 1.6"]},
        "f_fore_r": {"r": [-30, 0, 0]}, "f_fore_l": {"r": [-30, 0, 0]},
        "f_leg_r": {"r": [-38, 0, 0]}, "f_leg_l": {"r": [14, 0, 0]},
        "f_shin_r": {"r": [30, 0, 0]}, "f_shin_l": {"r": [36, 0, 0]},
        "f_tail": {"r": [f"-10.0 + {vs} * 2.5", 0, 0]},
    }, loop=True)
    olha = clipe(1.0, {
        "f_head": {"r": ["query.target_x_rotation * 0.55", "math.clamp(query.target_y_rotation, -60.0, 60.0) * 0.7", 0]},
        "f_hips": {"p": [0, "query.is_sneaking ? -2.5 : 0.0", 0]},
        "f_torso": {"r": ["query.is_sneaking ? 14.0 : 0.0", 0, 0]},
    }, loop=True)
    golpes = garra.golpes("f")
    return {
        "laco": {"olha": olha},
        "estado": {"parado": respira, "andar": passo(V, 30, 20, 7, .7), "correr": passo(D, 46, 34, 20, 1.4), "ar": ar},
        "golpe": golpes,
    }
