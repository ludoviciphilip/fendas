"""Golpes e técnicas das luvas de combate (prefixo gl) -> art/blockbench/player_anims_{luvas,cinzas7}.bbmodel.
Boxe: punhos à frente do queixo, pé esquerdo adiante, tronco de lado. A raiz começa e termina cada clipe em zero.

Cada chave diz para onde cada braço APONTA no mundo (direita, cima, frente) e para onde vão as costas da mão; os ângulos saem
por busca. Sem cotovelo no esqueleto, o ombro anda (sf = para a frente, su = para cima, em px): recolhido faz o braço dobrado,
esticado dá o alcance do soco.
Ticks dos impactos (20/s): gl_c1 3, gl_c2 3, gl_c3 4, gl_fin 7, gl_heavy 9, gl_run 5, gl_dodge 3, gl_charged 6; arte_rajada 5, 8,
11, 14, 17, 20 e 26; arte_uppercut 7; arte_tremor 10; arte_agarra agarra no 7 e arremessa no 20; arte_ossos 10; gl_pistao
prepara até 18 e bate no 22.
Rodar: /usr/bin/python3 art/blockbench/build_player_luvas.py  e depois o build."""
import json, math, uuid
import numpy as np
import build_player_espada as bp
from build_player_espada import ae, game, search, SEGURA

W = bp.W + "/art/blockbench"
GOLPES = ("gl_c1", "gl_c2", "gl_c3", "gl_fin", "gl_heavy", "gl_run", "gl_dodge", "gl_charge", "gl_charged", "hold_gl_guard", "hold_gl_descanso")
CIMA, FRENTE = (0, 1, 0), (0, 0, 1)


def br(d, back=CIMA, sf=0.0, su=0.0):
    """um braço: direção, costas da mão, ombro (frente, cima)"""
    return (d, back, sf, su)


# guarda: o esquerdo vai na frente, o direito colado no queixo
# costas da mão para cima: girar o antebraço leva a ombreira da armadura junto, e de costas o braço parece cortado (Luis, 24/12)
QD = br((-.16, -.22, .96), (.15, .98, 0))      # altura do peito, direita
QE = br((.16, -.10, .98), (-.15, .98, 0))      # guarda avançada, esquerda
BAIXO_D = br((.13, -.99, .06), (.5, 0, 1), 0, 0)
BAIXO_E = br((-.13, -.99, .06), (-.5, 0, 1), 0, 0)
RL, LL = [17, 0, 8], [-20, 0, -7]


def K(t, body=(7, 24, 0), r=QD, l=QE, rl=RL, ll=LL, root=0, z=0.0, pulo=0.0, agacha=0.0, chao=False):
    return (t, dict(body=list(body), r=r, l=l, rl=list(rl), ll=list(ll), root=root, z=z, pulo=pulo, agacha=agacha, chao=chao))


def G(t):
    return (t, "guard")


GUARDA = dict(body=[7, 24, 0], r=QD, l=QE, rl=RL, ll=LL, root=0, z=0.0, pulo=0.0, agacha=0.0, chao=True)


def _unit(v):
    v = np.array(v, float)
    return v / np.linalg.norm(v)


def braco(lado, spec, body, root, prev):
    """ângulos (no jogo) para o braço apontar em spec[0] com as costas da mão perto de spec[1]"""
    nome = "rightArm" if lado == "r" else "leftArm"
    at = bp.model(spec[0])
    bt = np.array([-spec[1][0], spec[1][1], -spec[1][2]], float)
    bt -= at * (bt @ at)
    bt = _unit(bt) if np.linalg.norm(bt) > .05 else np.zeros(3)
    c0 = {}
    base = {"root": (game([0, root, 0]), None), "body": (game(body), None)}
    ae.world_tf("body", base, c0)
    p0 = np.array(prev, float)

    def cost(x):
        M, _ = ae.world_tf(nome, {**base, nome: (game(list(x)), None)}, dict(c0))
        a, b = -M[:, 1], -M[:, 2]
        return 6 * np.sum((a - at) ** 2) + .35 * np.sum((b - bt) ** 2) + .10 * np.sum(((x - p0) / 180) ** 2) + .03 * (x[1] / 90) ** 2
    return [round(float(v), 1) for v in search(p0, [-215, -75, -110], [65, 75, 110], cost)]


def pernas(rl, ll):
    """quanto o pé de cada perna fica acima do chão com a raiz em 0"""
    lows = []
    for nome, sx, rot in (("rightLeg", -1.9, rl), ("leftLeg", 1.9, ll)):
        M, T = ae.world_tf(nome, {nome: (game(rot), None)}, {})
        lows.append(min(float((M @ np.array([sx + dx, 0, dz]) + T)[1]) for dx in (-2, 2) for dz in (-2, 2)))
    return lows


def pose(k, prev):
    body, root = k["body"], k["root"]
    ra = braco("r", k["r"], body, root, prev["_ga"])
    la = braco("l", k["l"], body, root, prev["_gl"])
    olha = body[1] + root
    head = [round(max(-32, min(16, -.7 * body[0])), 1), round(max(-55, min(55, -.85 * olha)), 1), 0]
    p = {"_ga": ra, "_gl": la, "body": body, "head": head, "rightLeg": k["rl"], "leftLeg": k["ll"], "rightItem": [0, 0, 0],
         # a mão direita segura o item: o jogo soma -18 no braço
         "rightArm": [round(ra[0] - SEGURA, 1), ra[1], ra[2]], "leftArm": la}
    for osso, s in (("_pr", k["r"]), ("_pl", k["l"])):
        p[osso] = [0.0, s[3], -s[2]]
    hip = np.array([0, 12, 0.0])
    M, T = ae.world_tf("body", {"body": (game(body), None)}, {})
    d = hip - (M @ hip + T)
    p["_bp"] = [0.0, round(float(d[1]), 2), round(float(d[2]), 2)]
    lows = pernas(k["rl"], k["ll"])
    # sem joelho: o agachamento é a raiz descendo com as pernas abertas; os pés ficam no chão
    ry = 0.0 if k["chao"] else -max(0.0, sum(lows) / 2) - k["agacha"] + k["pulo"]
    for osso, low in zip(("_rl", "_ll"), lows):
        p[osso] = [0.0, round(-low - min(0.0, ry), 2), 0.0]
    p["_rp"] = [0.0, round(ry, 2), round(k["z"], 2)]
    p["_rr"] = [0, root, 0]
    return p


def guarda_pose():
    return pose(GUARDA, {"_ga": [-90, 0, 0], "_gl": [-90, 0, 0]})


def build(rows):
    g = guarda_pose()
    out, prev = [], g
    for t, k in rows:
        p = g if k == "guard" else pose(k, prev)
        out.append((t, p)); prev = p
    return out


# ---------------------------------------------------------------- golpes
def golpes():
    c = {}
    # jab: o ombro esquerdo dispara reto; o direito não sai do queixo
    c["gl_c1"] = (0.50, "once", [
        G(0.00),
        K(0.07, (10, 24, 0), l=br((.40, .15, .90), (-.6, .8, 0), -3.0, .8), rl=[19, 0, 8], agacha=.5, z=.4),
        K(0.15, (11, 46, -4), l=br((.02, .03, 1), CIMA, 2.6, .4), rl=[24, 0, 8], ll=[-32, 0, -7], z=-2.2),
        K(0.21, (11, 46, -4), l=br((.02, .03, 1), CIMA, 2.6, .4), rl=[24, 0, 8], ll=[-32, 0, -7], z=-2.2),
        K(0.32, (8, 32, 0), l=br((.34, .12, .93), (-.7, .7, 0), -1.6, .7), ll=[-26, 0, -7], z=-1.0),
        G(0.50),
    ])
    # direto: quadril e ombro direitos vêm juntos, o pé de trás empurra
    c["gl_c2"] = (0.52, "once", [
        G(0.00),
        K(0.07, (6, 42, 0), r=br((-.08, .08, .99), (.5, .8, 0), -3.6, .8), l=br((.20, .20, .96), (-.7, .7, 0), 0, .8), rl=[20, 0, 9], agacha=.8, z=.3),
        K(0.15, (17, -34, 5), r=br((-.07, -.02, 1), CIMA, 3.0, .4), l=br((.36, .34, .87), (-.9, .4, 0), -3.2, .8), rl=[36, 0, 9], ll=[-30, 0, -6], root=-10, z=-3.2),
        K(0.21, (17, -34, 5), r=br((-.07, -.02, 1), CIMA, 3.0, .4), l=br((.36, .34, .87), (-.9, .4, 0), -3.2, .8), rl=[36, 0, 9], ll=[-30, 0, -6], root=-10, z=-3.2),
        K(0.33, (11, 2, 2), r=br((-.18, .02, .98), (.5, .8, 0), -1.0, .7), rl=[24, 0, 8], ll=[-26, 0, -7], root=-3, z=-1.6),
        G(0.52),
    ])
    # gancho de esquerda: abre para fora e corta na altura do rosto, o corpo inteiro gira
    c["gl_c3"] = (0.60, "once", [
        G(0.00),
        K(0.10, (10, 2, -7), l=br((-.88, .06, .47), CIMA, -1.0, .8), rl=[18, 0, 12], ll=[-22, 0, -10], root=-8, agacha=1.2),
        K(0.15, (10, 20, -3), l=br((-.60, .14, .79), CIMA, .6, 1.0), agacha=1.0, z=-.8),
        K(0.20, (9, 52, 8), l=br((.62, .10, .78), CIMA, 2.6, .6), rl=[26, 0, 10], ll=[-24, 0, -8], root=14, z=-1.8),
        K(0.26, (9, 55, 9), l=br((.74, .08, .67), CIMA, 2.0, .6), rl=[26, 0, 10], ll=[-24, 0, -8], root=15, z=-1.8),
        K(0.38, (9, 48, 5), l=br((.84, -.04, .54), (0, 1, .3), -1.4, .2), root=8, z=-1.0),
        G(0.60),
    ])
    # gancho ascendente: o punho raspa o chão e sobe com as pernas
    c["gl_fin"] = (0.96, "once", [
        G(0.00),
        K(0.17, (30, 40, -10), r=br((.42, -.90, -.10), (.6, 0, .8), -.5, -.5), rl=[32, 0, 14], ll=[-36, 0, -12], root=8, agacha=2.4),
        K(0.26, (28, 24, -8), r=br((.30, -.93, .22), (0, -.2, 1), .4, -.5), rl=[32, 0, 14], ll=[-36, 0, -12], agacha=2.6, z=-1.0),
        K(0.35, (-4, -28, 6), r=br((-.16, .36, .92), FRENTE, 2.6, 1.6), l=br((.40, .12, .91), (-.9, .4, 0), -3.0, .6), rl=[20, 0, 7], ll=[-22, 0, -6], root=-12, z=-3.0, pulo=.8),
        K(0.41, (-7, -30, 7), r=br((-.16, .46, .87), FRENTE, 2.4, 1.8), l=br((.40, .12, .91), (-.9, .4, 0), -3.0, .6), rl=[20, 0, 7], ll=[-22, 0, -6], root=-13, z=-3.0, pulo=1.2),
        K(0.54, (-14, -36, 9), r=br((.02, .93, .36), FRENTE, .6, 1.8), l=br((.38, .14, .91), (-.9, .4, 0), -3.0, .6), rl=[12, 0, 8], ll=[-18, 0, -7], root=-14, z=-2.4, pulo=.6),
        K(0.72, (6, -8, 3), r=br((-.10, .35, .93), (.2, .5, .8), -1.2, 1.0), rl=[20, 0, 9], ll=[-24, 0, -8], root=-4, z=-1.0, agacha=1.0),
        G(0.96),
    ])
    # direto carregado: puxa o punho lá atrás e joga o corpo todo
    c["gl_heavy"] = (1.10, "once", [
        G(0.00),
        K(0.18, (2, 52, -3), r=br((.55, -.05, -.20), (.8, .6, 0), -2.0, .4), l=br((.20, .10, .97), (-.7, .7, 0), .8, .8), rl=[22, 0, 11], ll=[-22, 0, -9], root=12, agacha=1.0, z=.8),
        K(0.34, (-6, 60, -6), r=br((.45, .02, -.89), (1, .3, 0), -2.2, .6), l=br((.22, .10, .97), (-.7, .7, 0), 1.4, .8), rl=[28, 0, 12], ll=[-18, 0, -9], root=18, agacha=1.6, z=1.8),
        K(0.40, (4, 20, 0), r=br((.55, .48, .68), (.3, 1, -.4), 0, 1.6), l=br((.34, .20, .92), (-.8, .6, 0), -1.6, .8), rl=[30, 0, 10], ll=[-30, 0, -8], agacha=1.0, z=-1.6),
        K(0.45, (24, -40, 8), r=br((-.04, -.12, .99), CIMA, 3.2, .6), l=br((.40, .28, .87), (-.9, .4, 0), -3.2, .8), rl=[46, 0, 10], ll=[-42, 0, -7], root=-18, z=-6.0),
        K(0.55, (26, -42, 8), r=br((-.04, -.14, .99), CIMA, 3.2, .6), l=br((.40, .28, .87), (-.9, .4, 0), -3.2, .8), rl=[46, 0, 10], ll=[-42, 0, -7], root=-19, z=-5.8),
        K(0.72, (24, -40, 7), r=br((-.10, -.34, .93), CIMA, 1.6, 0), l=br((.40, .28, .87), (-.9, .4, 0), -3.0, .8), rl=[40, 0, 10], ll=[-38, 0, -7], root=-17, z=-5.4, agacha=.4),
        K(0.90, (11, -6, 2), r=br((-.24, -.08, .97), (.5, .8, 0), -1.4, .6), rl=[24, 0, 9], ll=[-26, 0, -7], root=-5, z=-2.4),
        G(1.10),
    ])
    # correndo: decola no passo e chega voando com a direita
    c["gl_run"] = (0.80, "once", [
        K(0.00, (16, 26, 0), r=br((.34, -.45, .82), (.8, .4, 0), -2.0, .6), l=br((.28, .02, .96), (-.7, .7, 0), -1.0, .8), rl=[36, 0, 5], ll=[-38, 0, -5]),
        K(0.12, (0, 50, -4), r=br((.55, .30, -.78), (.8, .6, 0), -1.8, .8), l=br((.20, .16, .97), (-.7, .7, 0), 1.0, 1.0), rl=[34, 0, 7], ll=[-46, 0, -6], root=10, pulo=3.2, z=-1.0),
        K(0.25, (30, -32, 6), r=br((-.04, -.10, .99), CIMA, 3.2, .4), l=br((.45, -.20, .87), (-.9, .4, 0), -3.0, .8), rl=[52, 0, 7], ll=[22, 0, -7], root=-14, pulo=5.0, z=-6.0),
        K(0.31, (32, -33, 6), r=br((-.04, -.14, .99), CIMA, 3.2, .4), l=br((.45, -.20, .87), (-.9, .4, 0), -3.0, .8), rl=[50, 0, 7], ll=[14, 0, -7], root=-14, pulo=4.0, z=-6.6),
        K(0.45, (34, -34, 7), r=br((-.02, -.52, .85), CIMA, 1.4, 0), l=br((.45, .10, .89), (-.9, .4, 0), -3.0, .8), rl=[44, 0, 12], ll=[-42, 0, -10], root=-12, agacha=1.8, z=-6.0),
        K(0.62, (16, -6, 2), r=br((-.18, -.18, .97), (.5, .8, 0), -1.0, .4), rl=[28, 0, 10], ll=[-30, 0, -9], root=-4, agacha=.8, z=-3.0),
        G(0.80),
    ])
    # esquiva: mergulha para o lado e sobe o punho esquerdo no fígado
    c["gl_dodge"] = (0.56, "once", [
        G(0.00),
        K(0.08, (26, 2, -18), l=br((-.62, -.72, .30), (-.8, .2, .5), -1.4, -.5), r=br((-.30, .10, .95), (.8, .6, 0), -2.6, .9), rl=[26, 0, 15], ll=[-32, 0, -14], root=-10, agacha=2.0),
        K(0.15, (24, 50, -8), l=br((.36, -.34, .87), (-1, .2, 0), 2.6, -.4), rl=[34, 0, 14], ll=[-38, 0, -12], root=10, agacha=2.2, z=-2.6),
        K(0.21, (23, 52, -7), l=br((.42, -.28, .86), (-1, .2, 0), 2.6, -.4), rl=[34, 0, 14], ll=[-38, 0, -12], root=11, agacha=2.1, z=-2.6),
        K(0.34, (16, 40, -3), l=br((.42, -.12, .90), (-.9, .5, 0), -1.2, .4), rl=[24, 0, 11], ll=[-28, 0, -10], root=4, agacha=1.0, z=-1.4),
        G(0.56),
    ])
    carga = dict(body=(15, 50, -5), r=br((.55, -.30, -.78), (1, .2, 0), -1.6, .2), l=br((.22, .02, .97), (-.7, .7, 0), .4, .8),
                 rl=[32, 0, 13], ll=[-34, 0, -11], root=14, agacha=1.8, z=1.0)
    c["gl_charge"] = (2.0, "loop", [
        K(0.0, **carga),
        K(1.0, **{**carga, "body": (17, 53, -5), "r": br((.55, -.27, -.79), (1, .2, 0), -2.1, .5), "agacha": 2.2}),
        K(2.0, **carga),
    ])
    # carregado: o bote longo e baixo, atravessa a distância atrás do punho
    c["gl_charged"] = (1.10, "once", [
        K(0.00, **carga),
        K(0.12, (20, 58, -7), r=br((.50, -.20, -.84), (1, .2, 0), -2.4, .4), l=br((.20, .06, .98), (-.7, .7, 0), 1.6, .8), rl=[36, 0, 13], ll=[-30, 0, -11], root=18, agacha=2.8, z=1.8),
        K(0.22, (28, 16, 0), r=br((.50, -.20, .84), CIMA, .4, .2), l=br((.34, .10, .94), (-.8, .6, 0), -1.0, .8), rl=[44, 0, 9], ll=[-42, 0, -8], agacha=1.2, z=-4.0),
        K(0.30, (38, -36, 9), r=br((-.02, .02, 1), CIMA, 3.4, .6), l=br((.55, -.55, -.62), (-1, .3, 0), -2.0, .4), rl=[60, 0, 8], ll=[-52, 0, -7], root=-18, z=-10.0),
        K(0.38, (40, -38, 9), r=br((-.02, .00, 1), CIMA, 3.4, .6), l=br((.55, -.55, -.62), (-1, .3, 0), -2.0, .4), rl=[60, 0, 8], ll=[-52, 0, -7], root=-19, z=-9.8),
        K(0.62, (37, -36, 8), r=br((-.04, -.10, .99), CIMA, 2.8, .4), l=br((.55, -.55, -.62), (-1, .3, 0), -2.0, .4), rl=[56, 0, 8], ll=[-50, 0, -7], root=-18, z=-9.4),
        K(0.86, (18, -6, 2), r=br((-.20, -.14, .97), (.5, .8, 0), -1.0, .4), rl=[30, 0, 9], ll=[-32, 0, -8], root=-5, z=-4.0, agacha=.6),
        G(1.10),
    ])
    # posturas: respiração curta, só o bastante para o corpo não parecer parado
    g2 = {**GUARDA, "chao": True}
    c["hold_gl_guard"] = (2.0, "loop", [
        G(0.0),
        (1.0, {**g2, "body": [8.2, 24, 0], "r": br(QD[0], QD[1], QD[2], QD[3] + .35), "l": br(QE[0], QE[1], QE[2] + .2, QE[3] + .35)}),
        G(2.0),
    ])
    desc = dict(body=(0, 0, 0), r=BAIXO_D, l=BAIXO_E, rl=[0, 0, 2], ll=[0, 0, -2], chao=True)
    c["hold_gl_descanso"] = (2.0, "loop", [
        K(0.0, **desc),
        K(1.0, **{**desc, "body": (1.2, 0, 0), "r": br((.16, -.985, .08), BAIXO_D[1], 0, .25), "l": br((-.16, -.985, .08), BAIXO_E[1], 0, .25)}),
        K(2.0, **desc),
    ])
    return c


# ---------------------------------------------------------------- técnicas
def tecnicas():
    c = {}
    queixo_d = br((-.12, .28, .95), (.9, .4, 0), -3.0, -1.8)
    queixo_e = br((.18, .28, .94), (-.9, .4, 0), -2.6, -1.8)

    def esq(t, alt, lean, gira, z):
        k = dict(body=(lean, gira, -4), l=br((.04, alt, 1), CIMA, 2.8, .4), r=queixo_d, rl=[28, 0, 10], ll=[-34, 0, -8], root=6, agacha=.8, z=z)
        return [K(t, **k), K(round(t + .04, 2), **k)]

    def dir_(t, alt, lean, gira, z):
        k = dict(body=(lean, gira, 4), r=br((-.06, alt, 1), CIMA, 3.0, .4), l=queixo_e, rl=[36, 0, 10], ll=[-30, 0, -8], root=-9, agacha=.8, z=z)
        return [K(t, **k), K(round(t + .04, 2), **k)]

    mortal = dict(body=(30, 2, 0), r=br((-.20, -.04, .98), (.3, 1, 0), 3.2, .2), l=br((.20, -.04, .98), (-.3, 1, 0), 3.2, .2),
                  rl=[50, 0, 10], ll=[-46, 0, -9], z=-8.0)
    # rajada: seis socos alternados, variando a altura, e o martelo das duas mãos para fechar
    c["arte_rajada"] = (1.70, "once", [
        G(0.00),
        K(0.14, (12, 40, -3), l=br((.34, .14, .93), (-.9, .4, 0), -3.2, .8), r=queixo_d, rl=[24, 0, 10], ll=[-30, 0, -9], agacha=1.2, z=-.4),
        *esq(0.25, .06, 12, 46, -1.8),
        *dir_(0.40, .00, 16, -28, -2.8),
        *esq(0.55, -.22, 19, 44, -3.4),
        *dir_(0.70, .12, 13, -32, -4.0),
        *esq(0.85, .16, 10, 48, -4.6),
        *dir_(1.00, -.24, 20, -30, -5.2),
        K(1.15, (-9, 2, 0), r=br((.42, .06, -.90), (1, .3, 0), -2.2, .8), l=br((-.42, .06, -.90), (-1, .3, 0), -2.2, .8), rl=[30, 0, 12], ll=[-24, 0, -11], agacha=2.2, z=-3.0),
        K(1.23, (10, 2, 0), r=br((.55, .02, .84), (.4, 1, 0), -.6, .4), l=br((-.55, .02, .84), (-.4, 1, 0), -.6, .4), rl=[38, 0, 11], ll=[-34, 0, -10], agacha=1.6, z=-5.0),
        K(1.30, **mortal),
        K(1.37, **{**mortal, "body": (32, 2, 0), "z": -8.4}),
        K(1.52, (14, 16, 0), r=br((-.25, -.20, .95), (.6, .8, 0), -1.2, .6), l=br((.28, -.14, .95), (-.6, .8, 0), -1.2, .6), rl=[24, 0, 9], ll=[-28, 0, -8], z=-3.6),
        G(1.70),
    ])
    # sobe junto: agacha, pega embaixo do queixo e voa com o braço para o céu
    c["arte_uppercut"] = (1.10, "once", [
        G(0.00),
        K(0.18, (34, 30, -8), r=br((.36, -.93, .02), (.6, 0, .8), -.4, -.5), l=br((.34, .00, .94), (-.8, .6, 0), -2.0, .6), rl=[34, 0, 15], ll=[-38, 0, -13], root=6, agacha=3.0),
        K(0.28, (26, 10, -4), r=br((.16, -.90, .40), (0, -.4, 1), .6, -.4), l=br((.34, .00, .94), (-.8, .6, 0), -2.2, .6), rl=[34, 0, 14], ll=[-38, 0, -12], agacha=2.4, z=-1.6),
        K(0.35, (0, -24, 4), r=br((-.14, .30, .94), FRENTE, 2.8, 1.6), l=br((.42, -.10, .90), (-.9, .4, 0), -3.0, .6), rl=[18, 0, 7], ll=[-22, 0, -6], root=-10, z=-3.2, pulo=1.0),
        K(0.40, (-3, -26, 4), r=br((-.12, .40, .91), FRENTE, 2.8, 1.8), l=br((.42, -.10, .90), (-.9, .4, 0), -3.0, .6), rl=[16, 0, 7], ll=[-24, 0, -6], root=-11, z=-3.2, pulo=2.0),
        K(0.55, (-12, -28, 5), r=br((.06, .95, .30), FRENTE, 1.2, 2.2), l=br((-.30, -.92, .24), (-1, 0, .3), 0, 0), rl=[12, 0, 6], ll=[-48, 0, -5], root=-12, z=-3.0, pulo=7.0),
        K(0.72, (-15, -30, 6), r=br((.14, .99, .02), FRENTE, .4, 2.4), l=br((-.50, -.86, .05), (-1, 0, .3), 0, 0), rl=[22, 0, 6], ll=[-40, 0, -5], root=-14, z=-2.6, pulo=8.0),
        K(0.90, (16, -6, 0), r=br((-.10, .00, .99), (.5, .8, 0), -1.2, .6), rl=[28, 0, 13], ll=[-32, 0, -12], root=-3, agacha=1.8, z=-1.2),
        G(1.10),
    ])
    # tremor: salta com os dois punhos no alto e crava os dois no chão
    bate = dict(body=(46, 0, 0), r=br((-.12, -.53, .84), (.2, .8, .55), 2.0, -.1), l=br((.12, -.53, .84), (-.2, .8, .55), 2.0, -.1),
                rl=[52, 0, 16], ll=[-56, 0, -16], agacha=1.4, z=-3.0)
    c["arte_tremor"] = (1.30, "once", [
        G(0.00),
        K(0.14, (24, 0, 0), r=br((.45, -.88, -.15), (1, 0, .3), 0, 0), l=br((-.45, -.88, -.15), (-1, 0, .3), 0, 0), rl=[30, 0, 13], ll=[-34, 0, -12], agacha=2.4),
        K(0.34, (-16, 0, 0), r=br((.22, .95, .20), (1, 0, -.2), 0, 2.0), l=br((-.22, .95, .20), (-1, 0, -.2), 0, 2.0), rl=[-18, 0, 10], ll=[-34, 0, -10], pulo=4.5, z=-1.6),
        K(0.43, (6, 0, 0), r=br((.18, .55, .82), (.3, .8, -.5), 1.4, 1.2), l=br((-.18, .55, .82), (-.3, .8, -.5), 1.4, 1.2), rl=[16, 0, 12], ll=[-40, 0, -12], pulo=2.6, z=-2.4),
        K(0.50, **bate),
        K(0.60, **{**bate, "body": (49, 0, 0), "agacha": 1.6}),
        K(0.80, **{**bate, "body": (44, 0, 0)}),
        K(1.05, (26, 14, 0), r=br((-.05, -.65, .76), (.6, .6, .3), -.6, 0), l=br((.20, -.45, .87), (-.6, .7, .3), -.6, 0), rl=[30, 0, 11], ll=[-32, 0, -10], agacha=1.4, z=-1.6),
        G(1.30),
    ])
    # agarra: abraça, levanta e joga para trás por cima do ombro direito
    pega = dict(body=(30, 0, 0), r=br((-.22, -.14, .97), (1, .2, 0), 3.0, 0), l=br((.22, -.14, .97), (-1, .2, 0), 3.0, 0),
                rl=[42, 0, 10], ll=[-42, 0, -9], z=-5.0, agacha=.6)
    c["arte_agarra"] = (1.60, "once", [
        G(0.00),
        K(0.22, (10, 0, 0), r=br((.82, .08, .57), (.5, .8, -.3), -1.0, .6), l=br((-.82, .08, .57), (-.5, .8, -.3), -1.0, .6), rl=[24, 0, 12], ll=[-28, 0, -11], agacha=1.6),
        K(0.35, **pega),
        K(0.45, **{**pega, "body": (32, 0, 0), "agacha": 1.4}),
        K(0.66, (4, 6, 0), r=br((-.12, .28, .95), (1, .2, 0), 1.0, 1.0), l=br((.24, .24, .94), (-1, .2, 0), 1.6, 1.0), rl=[34, 0, 12], ll=[-30, 0, -11], root=4, agacha=2.0, z=-3.6),
        K(0.82, (-14, 20, 3), r=br((.34, .94, .05), (1, 0, -.2), 0, 1.6), l=br((-.02, .93, .36), (-1, .2, 0), 1.0, 1.8), rl=[24, 0, 11], ll=[-26, 0, -10], root=10, z=-2.0),
        K(1.00, (-24, 46, 12), r=br((.48, .42, -.77), (1, .3, 0), -.6, 1.2), l=br((.34, .72, -.60), (-.3, 1, 0), 2.0, 1.4), rl=[34, 0, 12], ll=[-22, 0, -10], root=26, z=.6, agacha=1.0),
        K(1.12, (-20, 52, 14), r=br((.55, .05, -.83), (1, .3, 0), -.6, .6), l=br((.55, .48, -.68), (-.3, 1, 0), 2.2, 1.0), rl=[36, 0, 12], ll=[-22, 0, -10], root=30, z=1.0, agacha=1.4),
        K(1.34, (2, 40, 2), r=br((.20, -.10, .97), (.8, .6, 0), -1.6, .6), l=br((.44, .24, .86), (-.8, .6, 0), -1.4, .8), rl=[22, 0, 10], ll=[-24, 0, -9], root=10, z=.4),
        G(1.60),
    ])
    # quebra-ossos: abre, soca um punho no outro e desce a guarda, peito para fora
    bateu = dict(body=(14, 0, 0), r=br((-.20, -.04, .98), (.3, 1, 0), 1.0, .2), l=br((.20, -.04, .98), (-.3, 1, 0), 1.0, .2),
                 rl=[22, 0, 13], ll=[-22, 0, -13], agacha=1.6)
    aberta = dict(body=(-14, 0, 0), r=br((.80, -.55, .24), (.6, .3, .75), -.6, .2), l=br((-.80, -.55, .24), (-.6, .3, .75), -.6, .2),
                  rl=[14, 0, 17], ll=[-16, 0, -17], agacha=.6)
    c["arte_ossos"] = (1.20, "once", [
        G(0.00),
        K(0.20, (2, 0, 0), r=br((.72, .06, .69), (.5, .8, -.3), -.6, .4), l=br((-.72, .06, .69), (-.5, .8, -.3), -.6, .4), rl=[20, 0, 12], ll=[-22, 0, -12], agacha=.8),
        K(0.38, (-8, 0, 0), r=br((.96, .10, .26), (.2, .8, -.6), -.8, .6), l=br((-.96, .10, .26), (-.2, .8, -.6), -.8, .6), rl=[20, 0, 13], ll=[-22, 0, -13], agacha=.4),
        K(0.50, **bateu),
        K(0.60, **{**bateu, "body": (16, 0, 0), "agacha": 1.9}),
        K(0.76, **aberta),
        K(0.95, **{**aberta, "body": (-16, 0, 0)}),
        G(1.20),
    ])
    # pistão: planta a base, puxa o punho enquanto a máquina carrega, dispara e leva o coice
    base = dict(rl=[30, 0, 15], ll=[-30, 0, -13], agacha=2.0)
    tiro = dict(body=(28, -42, 9), r=br((-.02, -.02, 1), CIMA, 3.6, .4), l=br((.60, -.45, -.66), (-1, .3, 0), -2.0, .4),
                rl=[52, 0, 10], ll=[-48, 0, -9], root=-20, z=-8.0)
    c["gl_pistao"] = (1.80, "once", [
        G(0.00),
        K(0.24, (10, 40, -2), r=br((.48, -.45, -.10), (1, .3, 0), -1.6, .2), l=br((.18, .02, .98), (-.7, .7, 0), 1.6, .6), root=10, z=.4, **base),
        K(0.55, (8, 54, -5), r=br((.52, -.20, -.83), (1, .2, 0), -1.6, .4), l=br((.16, .02, .99), (-.7, .7, 0), 2.0, .6), root=16, z=1.0, **base),
        K(0.90, (4, 62, -7), r=br((.46, -.06, -.89), (1, .2, 0), -2.6, .8), l=br((.18, .06, .98), (-.7, .7, 0), 2.2, .6), root=20, z=2.0, **{**base, "agacha": 2.8}),
        K(0.98, (3, 63, -7), r=br((.46, -.04, -.89), (1, .2, 0), -2.8, .8), l=br((.18, .08, .98), (-.7, .7, 0), 2.2, .6), root=21, z=2.2, **{**base, "agacha": 3.0}),
        K(1.04, (14, 12, 0), r=br((.58, -.04, .81), CIMA, .4, .4), l=br((.36, .00, .93), (-.8, .6, 0), -1.0, .8), rl=[36, 0, 11], ll=[-36, 0, -10], agacha=1.4, z=-2.0),
        K(1.10, **tiro),
        K(1.19, **{**tiro, "body": (30, -44, 9), "z": -8.4}),
        K(1.32, (-10, -26, 4), r=br((-.06, .55, .83), (0, .8, -.6), -.8, 1.6), l=br((-.55, -.75, .36), (-1, 0, .3), -.6, .4), rl=[24, 0, 12], ll=[-44, 0, -10], root=-8, z=-3.6, agacha=.4),
        K(1.50, (6, -4, 0), r=br((-.04, -.25, .97), (.3, .9, 0), -1.0, .4), l=br((.20, -.10, .97), (-.7, .7, 0), -1.2, .6), rl=[30, 0, 11], ll=[-24, 0, -10], root=-2, z=-2.0, agacha=1.2),
        G(1.80),
    ])
    return c


# ---------------------------------------------------------------- gravação
def write(c, destino, base):
    d = {**base, "name": destino, "animations": []}
    groups = {g["name"]: g["uuid"] for g in d["groups"]}
    for name, (L, loop, rows) in c.items():
        keys = build(rows)
        an = {}

        def track(bone, ch, getter):
            kfs = [{"channel": ch, "data_points": [{a: str(float(x)) for a, x in zip("xyz", getter(p))}],
                    "uuid": str(uuid.uuid5(uuid.NAMESPACE_URL, f"{name}/{bone}/{ch}/{i}")), "time": t,
                    "interpolation": "linear" if i in (0, len(keys) - 1) else "catmullrom", "color": -1}
                   for i, (t, p) in enumerate(keys)]
            an.setdefault(groups[bone], {"name": bone, "type": "bone", "keyframes": []})["keyframes"] += kfs

        hold = name.startswith("hold_")
        ossos = ("rightArm", "leftArm", "body", "head", "rightLeg", "leftLeg")
        for bone in ossos:
            track(bone, "rotation", lambda p, b=bone: p[b])
        # golpes comuns: desconta o golpe padrão que o Minecraft soma nos primeiros 0,3 s (técnicas saem no botão direito)
        if loop == "once" and name.startswith("gl_") and name != "gl_pistao":
            for bone in ("rightArm", "leftArm", "body"):
                an[groups[bone]]["keyframes"] = bp.denso(an[groups[bone]]["keyframes"], bone, L)
        track("rightArm", "position", lambda p: p["_pr"])
        track("leftArm", "position", lambda p: p["_pl"])
        track("body", "position", lambda p: p["_bp"])
        track("rightLeg", "position", lambda p: p["_rl"])
        track("leftLeg", "position", lambda p: p["_ll"])
        if not hold:  # as posturas não mexem na raiz
            track("root", "position", lambda p: p["_rp"])
            track("root", "rotation", lambda p: p["_rr"])
        d["animations"].append({"uuid": str(uuid.uuid5(uuid.NAMESPACE_URL, name)), "name": name, "loop": loop,
                                "length": L, "snapping": 100, "override": False, "selected": False,
                                "anim_time_update": "", "blend_weight": "", "start_delay": "", "loop_delay": "",
                                "animators": an})
    open(f"{W}/{destino}.bbmodel", "w").write(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
    print(destino, ", ".join(f"{k} {v[0]}" for k, v in c.items()))


def _itens(no, dentro=False, nomes=None):
    """uuids dos elementos que estão sob o osso rightItem no outliner"""
    if isinstance(no, str):
        if dentro: yield no
        return
    nome = no.get("name") or (nomes or {}).get(no.get("uuid"))
    for f in no.get("children", []):
        yield from _itens(f, dentro or nome == "rightItem", nomes)


def main(quais=("golpes", "tecnicas")):
    base = json.load(open(W + "/player_anims_machado.bbmodel"))
    nomes = {g["uuid"]: g["name"] for g in base["groups"]}
    itens = {u for g in base["outliner"] for u in _itens(g, False, nomes)}
    base["elements"] = [e for e in base.get("elements", []) if e["uuid"] not in itens]
    base["outliner"] = _sem(base["outliner"], itens)
    if "golpes" in quais:
        write(golpes(), "player_anims_luvas", base)
    if "tecnicas" in quais:
        write(tecnicas(), "player_anims_cinzas7", base)


def _sem(nos, fora):
    return [n if isinstance(n, str) else {**n, "children": _sem(n.get("children", []), fora)} for n in nos if not (isinstance(n, str) and n in fora)]


if __name__ == "__main__":
    import sys
    main(tuple(sys.argv[1:]) or ("golpes", "tecnicas"))
