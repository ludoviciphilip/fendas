"""7. Braço canhão: o braço direito vira um canhão de cobre apontado para a frente, com o Coração de Brisa na boca. Segue a
mira; carrega 1,5 s com o núcleo crescendo e dispara com coice."""
from base import *
from pedra import *

CARGA, TIRO = 1.5, .45   # s; o script dispara 30 ticks depois de entrar


def monta(A):
    A.osso("root", None, (0, 0, 0))
    A.osso("waist", "root", (0, 12, 0))
    A.osso("body", "waist", (0, 24, 0))
    A.osso("h_arm", "body", (-6, 21.5, 0))
    A.osso("h_nucleo", "h_arm", (-8.4, 19.4, -14.4))

    # ombro de pedra e a culatra atrás
    A.box("h_arm", (-10.8, 20.6, -2.8), (-3.9, 25.4, 3.4), pedra(1, veio=True), [0, 0, 6], (-6, 22, 0))
    A.box("h_arm", (-10.4, 25, -1.6), (-6.6, 26.1, 2.2), musgo(2), [0, 0, 6], (-6, 22, 0))
    A.box("h_arm", (-11.4, 16.4, -1), (-5.6, 22.4, 5.2), cobre(3))
    A.box("h_arm", (-10.6, 17.2, 5.2), (-6.4, 21.6, 6.6), pedra(4, cor=JUNTA, racha=False))
    # o cano, com duas cintas
    A.box("h_arm", (-10.8, 17, -11.6), (-6, 21.8, -1), cobre(5, patina=.14, rebite=False))
    A.box("h_arm", (-11.4, 16.4, -4.6), (-5.4, 22.4, -2.8), pedra(6, racha=False))
    A.box("h_arm", (-11.3, 16.5, -9.2), (-5.5, 22.3, -7.6), cobre(7, cor=PATINA))
    A.box("h_arm", (-9.6, 21.8, -6.6), (-7.2, 23.2, 2.6), cobre(8, cor=PATINA, patina=0))       # o duto de cima
    A.box("h_arm", (-12.2, 17.8, -1.8), (-11.2, 20.8, 2.4), cristal())                          # visor lateral
    # a boca: quatro garras de cobre em volta do núcleo
    A.box("h_arm", (-12.4, 22, -16), (-4.4, 24.2, -11), cobre(9))
    A.box("h_arm", (-12.4, 14.6, -16), (-4.4, 16.8, -11), cobre(10))
    A.box("h_arm", (-12.4, 16.8, -16), (-10.6, 22, -11), cobre(11))
    A.box("h_arm", (-6.2, 16.8, -16), (-4.4, 22, -11), cobre(12))
    A.box("h_arm", (-11, 16.6, -11.6), (-5.8, 22.2, -11.2), pedra(13, cor=JUNTA, racha=False))     # fundo escuro da boca
    A.box("h_nucleo", (-10, 17.8, -15.6), (-6.8, 21, -12.6), cristal())
    A.box("h_nucleo", (-9.7, 18.1, -16.2), (-7.1, 20.7, -13.6), cristal(miolo="ffffff"), [0, 0, 45])

    # ---- 1ª pessoa
    def w(x, y, z): return [float(CAM[0] + x), float(CAM[1] + y), float(CAM[2] + z)]
    A.osso("fp_r", None, w(12, -10, 12)); A.osso("fp_n", "fp_r", w(5.6, -4.0, 22.5))
    A.seg("fp_r", w(17, -14, 8), w(12, -9.4, 13.4), 6.4, 6.4, cobre(3), 0)
    A.seg("fp_r", w(12.4, -9.8, 13), w(6.8, -5.2, 20.4), 4.4, 4.4, cobre(5, patina=.14, rebite=False))
    A.seg("fp_r", w(10.8, -8.4, 15), w(9.8, -7.6, 16.4), 5.6, 5.6, pedra(6, racha=False), 0)
    A.seg("fp_r", w(7.9, -6.0, 19), w(7.0, -5.3, 20.2), 5.4, 5.4, cobre(7, cor=PATINA), 0)
    A.seg("fp_r", w(14.6, -8.2, 12.4), w(8.6, -3.6, 18.4), 1.3, 1.3, cobre(8, cor=PATINA, patina=0))
    A.seg("fp_r", w(7.3, -5.55, 19.7), w(6.6, -5.0, 20.8), 6.6, 6.6, cobre(14), 0)      # o aro da boca
    for k, (dx, dy) in enumerate(((0, 2.8), (0, -2.8), (-2.8, 0), (2.8, 0))):   # as quatro garras da boca
        A.seg("fp_r", w(7.0 + dx * 1.05, -5.3 + dy * 1.05, 20.2), w(5.6 + dx * 1.05, -4.2 + dy * 1.05, 23), 2.2, 2.2, cobre(9 + k), .2)
    c = w(5.6, -4.0, 22.5)
    A.box("fp_n", [c[0] - 1.7, c[1] - 1.7, c[2] - 1.7], [c[0] + 1.7, c[1] + 1.7, c[2] + 1.7], cristal(), [28, -28, 0], c)
    A.box("fp_n", [c[0] - 1.2, c[1] - 1.2, c[2] - 2.3], [c[0] + 1.2, c[1] + 1.2, c[2] - 1.1], cristal(miolo="ffffff"), [0, 0, 45], c)


def clipes():
    mira = clipe(2.0, {
        "h_arm": {"r": ["math.clamp(query.target_x_rotation, -70.0, 70.0)", "math.clamp(query.target_y_rotation, -35.0, 35.0)", 0]},
        "h_nucleo": {"s": .45}, "fp_n": {"s": .5},
    }, loop=True)
    # o braço sobe da posição de repouso, o núcleo cresce aos solavancos e tudo treme no fim
    cresce = {t: [s] * 3 for t, s in ((0, .6), (.25, .9), (.5, 1.4), (.6, 1.25), (.9, 2.0), (1.0, 1.8), (1.25, 2.7), (1.35, 2.45), (1.45, 3.1), (CARGA, 3.2))}
    treme = lambda eixo, a: {1.0 + .05 * i: [eixo[k] + (a[k] * (.3 + i / 10) * (1 if i % 2 else -1)) for k in range(3)] for i in range(10)}
    carga = clipe(CARGA, {
        "h_arm": {"r": {0: [62, 0, 0], .22: [-10, 0, 0], .34: [0, 0, 0], **treme([0, 0, 0], [1.6, 1.6, 0]), CARGA: [-3, 0, 0]},
                  "p": {0: [0, 0, 0], 1.0: [0, 0, .4], CARGA: [0, 0, 1.2]}},
        "h_nucleo": {"s": cresce},
        "body": {"r": {0: [0, 0, 0], .34: [4, -14, 0], 1.2: [6, -16, 0], CARGA: [8, -16, 0]}},
        "head": {"r": {0: [0, 0, 0], .34: [-3, 13, 0], CARGA: [-6, 15, 0]}},
        "leftArm": {"r": {0: [0, 0, 0], .34: [-78, 0, 34], **treme([-78, 0, 34], [1.4, 0, 1.4]), CARGA: [-80, 0, 34]}},
        "rightLeg": {"r": {0: [0, 0, 0], .34: [18, 0, 5], CARGA: [20, 0, 6]}},
        "leftLeg": {"r": {0: [0, 0, 0], .34: [-20, 0, -5], CARGA: [-22, 0, -6]}},
        "fp_r": {"p": {0: [3, -8, -2], .25: [0, .3, 0], .34: [0, 0, 0], **treme([0, 0, -.4], [.22, .22, 0]), CARGA: [.3, -.3, -.8]}},
        "fp_n": {"s": cresce},
    })
    solta = {0: [3.2] * 3, .05: [4.2] * 3, .12: [.2] * 3, TIRO: [1.0] * 3}
    disparo = clipe(TIRO, {
        "h_arm": {"r": {0: [-3, 0, 0], .08: [-42, 0, 0], .18: [-30, 0, 0], TIRO: [0, 0, 0]}, "p": {0: [0, 0, 1.2], .08: [0, .6, 5], .22: [0, .2, 2.5], TIRO: [0, 0, 0]}},
        "h_nucleo": {"s": solta},
        "body": {"r": {0: [8, -16, 0], .10: [-20, -4, 0], .24: [-12, -8, 0], TIRO: [0, 0, 0]}, "p": {0: [0, 0, 0], .10: [0, 0, 2.4], TIRO: [0, 0, 0]}},
        "head": {"r": {0: [-6, 15, 0], .10: [14, 6, 0], TIRO: [0, 0, 0]}},
        "leftArm": {"r": {0: [-80, 0, 34], .10: [-46, 0, -20], .26: [-40, 0, -10], TIRO: [0, 0, 0]}},
        "rightLeg": {"r": {0: [20, 0, 6], .10: [34, 0, 8], TIRO: [0, 0, 0]}},
        "leftLeg": {"r": {0: [-22, 0, -6], .10: [-10, 0, -6], TIRO: [0, 0, 0]}},
        "fp_r": {"p": {0: [.3, -.3, -.8], .08: [3.2, -1.2, -5], .18: [2, -.6, -3], TIRO: [0, 0, 0]}, "r": {0: [0, 0, 0], .08: [-16, 0, -8], .22: [-8, 0, -3], TIRO: [0, 0, 0]}},
        "fp_n": {"s": solta},
    })
    return {"laco": {"mira": mira}, "estado": {}, "golpe": {"carga": carga, "disparo": disparo}}
