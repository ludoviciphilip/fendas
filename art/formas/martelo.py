"""6. Braço martelo: o braço direito do jogador some (gen_formas) e no lugar entra um antebraço que vira um martelo enorme de
pedra e cobre, com o Coração de Brisa aceso na cabeça. Três golpes: horizontal, de volta e de cima para baixo."""
from base import *
from pedra import *

# (nome, segundo do impacto): o script aplica o dano 7 ticks depois do pedido e o cliente começa o clipe 1 tick depois
IMPACTO = .30


def monta(A):
    A.osso("root", None, (0, 0, 0))
    A.osso("waist", "root", (0, 12, 0))
    A.osso("body", "waist", (0, 24, 0))
    A.osso("h_arm", "body", (-6, 22, 0))
    A.osso("h_fore", "h_arm", (-8.6, 17, 0))
    A.osso("h_head", "h_fore", (-10.6, 10, 0))

    # ombro: cobre o coto do braço, mais largo que a manga da armadura
    A.box("h_arm", (-10.6, 20.4, -3.3), (-3.9, 25.4, 3.3), pedra(1, veio=True), [0, 0, 8], (-6, 22, 0))
    A.box("h_arm", (-11, 19.8, -3.6), (-6.4, 21.2, 3.6), cobre(2), [0, 0, 8], (-6, 22, 0))
    A.box("h_arm", (-10, 25.2, -2.2), (-5.6, 26.3, 2.4), musgo(3), [0, 0, 8], (-6, 22, 0))
    A.seg("h_arm", (-7, 21, 0), (-8.8, 16.4, 0), 3.2, 3.2, junta(4))
    # antebraço grosso
    A.seg("h_fore", (-8.6, 17.4, 0), (-11.2, 10.4, 0), 5.2, 5.2, pedra(5))
    A.box("h_fore", (-12.6, 11, -3), (-7.4, 13.2, 3), cobre(6), [0, 0, -14], (-10, 12, 0))
    A.box("h_fore", (-10.6, 15.6, -2), (-6.8, 18.2, 2.6), cobre(7, patina=.3), [0, 0, -14], (-8.7, 17, 0))
    # a cabeça: miolo de pedra mais fino e duas bocas largas de cobre com aro de ferro, comprida para se ler como marreta
    A.box("h_head", (-15.4, 2.8, -6), (-8.2, 10, 6), pedra(8, veio=True))
    for k, s in enumerate((-1, 1)):
        z = lambda a, b: sorted((a * s, b * s))
        (a0, a1), (b0, b1) = z(4.6, 8.6), z(8.4, 10)
        A.box("h_head", (-16.8, 1.4, a0), (-6.8, 11.4, a1), cobre(9 + k))
        A.box("h_head", (-16.0, 2.2, b0), (-7.6, 10.6, b1), pedra(11 + k, cor="6c7072", veio=False))
    A.box("h_head", (-16.2, 2, -1.8), (-7.4, 10.8, 1.8), cobre(13, patina=.16))
    A.box("h_head", (-16.8, 4.3, -2.1), (-16.2, 8.5, 2.1), cristal(), [45, 0, 0])                   # lado de fora
    A.box("h_head", (-7.4, 4.6, -1.8), (-6.8, 8.2, 1.8), cristal(), [45, 0, 0])
    A.box("h_head", (-13.3, 4.9, -10.5), (-10.3, 7.9, -10), cristal(), [0, 0, 45])                  # na boca da frente

    # ---- 1ª pessoa: o braço entra por baixo à direita, a cabeça fica no quarto de baixo, fora da mira
    def w(x, y, z): return [float(CAM[0] + x), float(CAM[1] + y), float(CAM[2] + z)]
    A.osso("fp_r", None, w(13, -12, 14))
    A.seg("fp_r", w(19, -18, 11), w(13, -9.6, 17), 3.4, 3.4, pedra(5))
    A.seg("fp_r", w(15.4, -12.8, 14.7), w(14.2, -11.2, 15.8), 4.6, 4.6, cobre(6))
    c = w(10.6, -5.6, 18.6)

    def caixa(dx, dy, dz, sx, sy, sz, tinta, giro=None):
        """em volta do meio da cabeça, toda inclinada junto"""
        A.box("fp_r", [c[0] + dx - sx / 2, c[1] + dy - sy / 2, c[2] + dz - sz / 2], [c[0] + dx + sx / 2, c[1] + dy + sy / 2, c[2] + dz + sz / 2],
              tinta, giro or [0, -20, -34], c)
    caixa(0, 0, 0, 7.2, 4.6, 4.6, pedra(8, veio=True))
    caixa(-4.6, 0, 0, 3, 6.6, 6.2, cobre(9))
    caixa(4.6, 0, 0, 3, 6.6, 6.2, cobre(10))
    caixa(-6.4, 0, 0, .8, 5.2, 5, pedra(11, cor="6c7072", racha=False))
    caixa(0, 0, 0, 2, 5.4, 5.4, cobre(13, patina=.16))
    caixa(0, 0, -2.9, 2, 2, .5, cristal())
    caixa(-6.95, 0, 0, .4, 2.4, 2.4, cristal())


def clipes():
    anda = "math.cos(query.modified_distance_moved * 38.17) * query.modified_move_speed"
    balanco = clipe(3.2, {
        "h_arm": {"r": [f"{anda} * 18.0", 0, "2.0 + math.sin(query.life_time * 110.0) * 1.5"]},
        "h_fore": {"r": [f"math.min({anda} * 10.0, 0.0)", 0, 0]},
        "h_head": {"r": [0, 22, 0]},
        "fp_r": {"p": ["0.0", "math.sin(query.life_time * 110.0) * 0.25", 0]},
    }, loop=True)

    I = IMPACTO
    # 1: horizontal, da direita para a esquerda. O braço vai à frente, a boca vira de lado (h_head ry 90) para chegar de chapa
    g1 = clipe(.80, {
        "h_arm": {"r": {0: [0, 0, 0], .18: [-82, 92, 0], .22: [-86, 100, 0], I: [-88, -6, 0], .38: [-84, -44, 0], .52: [-70, -48, 0], .80: [0, 0, 0]}},
        "h_fore": {"r": {0: [0, 0, 0], .18: [-14, 0, 0], I: [-4, 0, 0], .52: [-8, 0, 0], .80: [0, 0, 0]}},
        "h_head": {"r": {0: [0, 0, 0], .16: [0, 68, 0], .52: [0, 68, 0], .80: [0, 0, 0]}},
        "body": {"r": {0: [0, 0, 0], .20: [-4, 30, 0], I: [8, -16, 0], .38: [10, -32, 0], .52: [8, -30, 0], .80: [0, 0, 0]}},
        "head": {"r": {0: [0, 0, 0], .20: [0, -24, 0], I: [-4, 14, 0], .38: [-4, 26, 0], .80: [0, 0, 0]}},
        "leftArm": {"r": {0: [0, 0, 0], .20: [-46, 0, -16], I: [22, 0, -24], .52: [18, 0, -20], .80: [0, 0, 0]}},
        "rightLeg": {"r": {0: [0, 0, 0], .20: [14, 0, 0], I: [20, 0, 4], .52: [18, 0, 4], .80: [0, 0, 0]}},
        "leftLeg": {"r": {0: [0, 0, 0], .20: [-12, 0, 0], I: [-24, 0, -3], .52: [-22, 0, -3], .80: [0, 0, 0]}},
        "fp_r": {"p": {0: [0, 0, 0], .18: [4, 5, -1], .22: [4.5, 5.5, -1], I: [-11, 3.5, 2], .38: [-18, 1, 1], .52: [-17, -1, 0], .80: [0, 0, 0]},
                 "r": {0: [0, 0, 0], .18: [0, 0, -30], I: [0, 0, 46], .38: [0, 0, 70], .52: [0, 0, 62], .80: [0, 0, 0]}},
    })
    # 2: de volta, da esquerda para a direita, subindo um pouco
    g2 = clipe(.80, {
        "h_arm": {"r": {0: [0, 0, 0], .18: [-72, -54, 0], .22: [-72, -60, 0], I: [-92, 8, 0], .38: [-96, 66, 0], .52: [-86, 72, 0], .80: [0, 0, 0]}},
        "h_fore": {"r": {0: [0, 0, 0], .18: [-30, 0, 0], I: [-4, 0, 0], .52: [-10, 0, 0], .80: [0, 0, 0]}},
        "h_head": {"r": {0: [0, 0, 0], .16: [0, 68, 0], .52: [0, 68, 0], .80: [0, 0, 0]}},
        "body": {"r": {0: [0, 0, 0], .20: [8, -30, 0], I: [4, 8, 0], .38: [-4, 32, 0], .52: [-4, 30, 0], .80: [0, 0, 0]}},
        "head": {"r": {0: [0, 0, 0], .20: [-4, 24, 0], I: [0, -8, 0], .38: [2, -26, 0], .80: [0, 0, 0]}},
        "leftArm": {"r": {0: [0, 0, 0], .20: [20, 0, -10], I: [-30, 0, -28], .52: [-24, 0, -24], .80: [0, 0, 0]}},
        "rightLeg": {"r": {0: [0, 0, 0], .20: [-16, 0, 0], I: [-20, 0, 4], .52: [-18, 0, 4], .80: [0, 0, 0]}},
        "leftLeg": {"r": {0: [0, 0, 0], .20: [14, 0, 0], I: [20, 0, -3], .52: [18, 0, -3], .80: [0, 0, 0]}},
        "fp_r": {"p": {0: [0, 0, 0], .18: [-17, 1, 0], .22: [-18, 1, 0], I: [-8, 4, 2], .38: [3, 5, 1], .52: [3, 3.5, 0], .80: [0, 0, 0]},
                 "r": {0: [0, 0, 0], .18: [0, 0, 66], I: [0, 0, 24], .38: [0, 0, -34], .52: [0, 0, -30], .80: [0, 0, 0]}},
    })
    # 3: de cima para baixo, com o corpo inteiro junto
    g3 = clipe(.75, {
        "h_arm": {"r": {0: [0, 0, 0], .18: [-176, 0, 10], .23: [-190, 0, 10], I: [-52, -8, 0], .36: [-46, -8, 0], .52: [-44, -8, 0], .75: [0, 0, 0]}},
        "h_fore": {"r": {0: [0, 0, 0], .18: [-36, 0, 0], .23: [-44, 0, 0], I: [-4, 0, 0], .52: [0, 0, 0], .75: [0, 0, 0]}},
        "h_head": {"r": {0: [0, 0, 0], .16: [0, -22, 0], .52: [0, -22, 0], .75: [0, 0, 0]}},
        "body": {"r": {0: [0, 0, 0], .20: [-18, 8, 0], I: [30, -6, 0], .36: [34, -6, 0], .52: [30, -5, 0], .75: [0, 0, 0]},
                 "p": {0: [0, 0, 0], .20: [0, .8, 0], I: [0, -1.6, -1], .52: [0, -1.6, -1], .75: [0, 0, 0]}},
        "head": {"r": {0: [0, 0, 0], .20: [8, -6, 0], I: [-22, 4, 0], .52: [-18, 4, 0], .75: [0, 0, 0]}},
        "leftArm": {"r": {0: [0, 0, 0], .20: [-130, 0, 14], I: [28, 0, -18], .52: [24, 0, -16], .75: [0, 0, 0]}},
        "rightLeg": {"r": {0: [0, 0, 0], .20: [8, 0, 0], I: [24, 0, 5], .52: [22, 0, 5], .75: [0, 0, 0]}},
        "leftLeg": {"r": {0: [0, 0, 0], .20: [-8, 0, 0], I: [-30, 0, -5], .52: [-28, 0, -5], .75: [0, 0, 0]}},
        "fp_r": {"p": {0: [0, 0, 0], .18: [-1, 11, -2], .23: [-.5, 12, -2.5], I: [-9, 0, 4], .36: [-9.5, -1.5, 4], .52: [-9, -1, 3.5], .75: [0, 0, 0]},
                 "r": {0: [0, 0, 0], .23: [-30, 0, -12], I: [30, 0, 30], .52: [32, 0, 30], .75: [0, 0, 0]}},
    })
    return {"laco": {"balanco": balanco}, "estado": {}, "golpe": {"golpe1": g1, "golpe2": g2, "golpe3": g3}}
