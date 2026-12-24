"""9. Desmontado: o Forjado vira um monte de pedra e cobre com o núcleo pulsando e, no fim dos 4 s, se remonta subindo peça
por peça. Cada peça é um osso com o pivô no meio dela; a pose de repouso é o construto de pé, e o clipe leva até o monte."""
import numpy as np
from base import *
from kit import _rot
from pedra import *

DUR = 4.0   # s: o mesmo dos 80 ticks do script

# nome: (meio da peça de pé, [(dx, dy, dz, larg, alt, prof, tinta)], lugar no monte (x, z, apoio), giro no monte, cai em, volta em)
PECAS = {
    "d_pe_r": ((-2.4, 1.1, -.4), [(0, 0, 0, 4.4, 2.2, 5.6, pedra(1))], (-9.2, -6.4, 0), [0, 38, 0], .24, 2.62),
    "d_pe_l": ((2.4, 1.1, -.4), [(0, 0, 0, 4.4, 2.2, 5.6, pedra(2))], (10.6, -3.0, 0), [0, -55, 90], .26, 2.68),
    "d_perna_r": ((-2.4, 6.4, 0), [(0, 0, 0, 3.8, 8.6, 4, pedra(3, veio=True)), (0, -3.6, 0, 4.4, 1.8, 4.6, cobre(4))], (-7.4, 3.6, 0), [88, 34, 0], .28, 2.76),
    "d_perna_l": ((2.4, 6.4, 0), [(0, 0, 0, 3.8, 8.6, 4, pedra(5, veio=True)), (0, -3.6, 0, 4.4, 1.8, 4.6, cobre(6))], (5.4, 6.8, 0), [-86, -48, 0], .30, 2.82),
    "d_quadril": ((0, 12.6, 0), [(0, 0, 0, 8.6, 3.2, 4.8, pedra(7, cor=JUNTA)), (0, 1.3, 0, 9, 1.2, 5.2, cobre(8))], (-.6, 2.4, 0), [0, 14, 4], .34, 2.90),
    "d_peito": ((0, 19, 0), [(0, 0, 0, 11, 8.6, 6.4, nicho(9)), (0, 3.6, 0, 11.6, 1.6, 7, cobre(10)), (0, .4, 3.8, 7, 5.6, 1.6, pedra(11))], (1.0, 2.0, 1.2), [-74, -20, 6], .38, 3.04),
    "d_nucleo": ((0, 19, -3.5), [(0, 0, 0, 2.8, 2.8, 1.4, cristal()), (0, 0, -.6, 1.8, 1.8, 1.2, cristal(miolo="ffffff"))], (-1.6, -3.8, 6.0), [-38, 0, 45], .30, 3.24),
    "d_ombro_r": ((-8, 22.4, 0), [(0, 0, 0, 5, 4.8, 6.2, pedra(12, veio=True)), (0, -2, 0, 5.4, 1.2, 6.6, cobre(13)), (.2, 2.7, 0, 3.8, 1, 4.4, musgo(14))], (-11.8, .6, 0), [8, 20, -24], .26, 3.34),
    "d_ombro_l": ((8, 22.4, 0), [(0, 0, 0, 5, 4.8, 6.2, pedra(15, veio=True)), (0, -2, 0, 5.4, 1.2, 6.6, cobre(16))], (11.4, 4.2, 0), [-14, -30, 52], .28, 3.40),
    "d_braco_r": ((-8.4, 14.6, 0), [(0, 0, 0, 4.2, 9.4, 4.6, pedra(17)), (0, -3.6, 0, 4.8, 2, 5.2, cobre(18))], (-5.0, -6.0, 0), [0, -24, 92], .30, 3.50),
    "d_braco_l": ((8.4, 14.6, 0), [(0, 0, 0, 4.2, 9.4, 4.6, pedra(19)), (0, -3.6, 0, 4.8, 2, 5.2, cobre(20))], (6.6, -7.0, 0), [90, 66, 0], .32, 3.56),
    "d_mao_r": ((-8.4, 8.6, 0), [(0, 0, 0, 3.8, 3, 3.8, pedra(21, cor=JUNTA))], (-12.6, -7.4, 0), [20, 40, 0], .22, 3.62),
    "d_mao_l": ((8.4, 8.6, 0), [(0, 0, 0, 3.8, 3, 3.8, pedra(22, cor=JUNTA))], (12.4, -8.4, 0), [0, -18, 90], .24, 3.66),
    "d_cabeca": ((0, 27.4, 0), [(0, 0, 0, 7.4, 6.6, 7.2, pedra(23)), (0, 2.2, -.3, 8.2, 1.4, 8, cobre(24)), (0, 0, -3.65, 5.6, 1.2, .4, cristal())], (6.0, .8, 3.0), [16, -26, 20], .42, 3.78),
}
# cascalho: nasce de dentro do peito quando tudo cai e some quando a remontagem começa
CASCALHO = [((-9.6, 6.0), 2.4), ((2.0, -7.6), 2.0), ((10.2, .8), 2.6), ((-2.0, 7.4), 2.2), ((-8.4, -1.8), 1.6)]


def monta(A):
    A.osso("d_root", None, (0, 0, 0))
    for n, (c, caixas, *_) in PECAS.items():
        A.osso(n, "d_root", c)
        for dx, dy, dz, w, h, d, tinta in caixas:
            A.box(n, (c[0] + dx - w / 2, c[1] + dy - h / 2, c[2] + dz - d / 2), (c[0] + dx + w / 2, c[1] + dy + h / 2, c[2] + dz + d / 2), tinta)
    for i, ((x, z), s) in enumerate(CASCALHO):
        A.osso(f"d_pedra{i}", "d_root", (0, 16, 0))
        A.box(f"d_pedra{i}", (-s / 2, 16 - s / 2, -s / 2), (s / 2, 16 + s / 2, s / 2), pedra(30 + i) if i % 2 else cobre(30 + i, rebite=False))


def _no_monte(n):
    """posição (deslocamento) que assenta a peça no chão com o giro pedido"""
    c, caixas, (x, z, apoio), giro, *_ = PECAS[n]
    R = _rot(-giro[0], giro[1], -giro[2])
    baixo = min(float((R @ np.array([dx + sx * w / 2, dy + sy * h / 2, dz + sz * d / 2]))[1])
                for dx, dy, dz, w, h, d, _ in caixas for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1))
    return [round(x - c[0], 2), round(apoio - baixo - c[1], 2), round(z - c[2], 2)]


def clipes():
    B = {}
    for n, (c, _, _, giro, cai, volta) in PECAS.items():
        p = _no_monte(n)
        meio = [round(p[0] * .45, 2), round(p[1] * .3 + 1.5, 2), round(p[2] * .45, 2)]
        chao = lambda dy: [p[0], round(p[1] + dy, 2), p[2]]
        sobe = volta - .34
        ida = {0: [0, 0, 0], .08: [p[0] * .04, -.5, p[2] * .04], cai - .09: meio, cai: chao(0), cai + .08: chao(1.1), cai + .16: chao(0)}
        rot = {0: [0, 0, 0], .08: [0, 0, 0], cai - .09: [a * .55 for a in giro], cai: giro, cai + .16: giro}
        # tremelique antes de levantar, voo em arco, encaixe com um tranco
        ida.update({sobe - .16: chao(0), sobe - .12: [p[0] + .4, p[1] + .2, p[2]], sobe - .08: [p[0] - .4, p[1], p[2]], sobe: chao(1),
                    volta - .14: [round(p[0] * .3, 2), round(p[1] * .25 + 3, 2), round(p[2] * .3, 2)], volta - .04: [0, 1.2, 0], volta: [0, -.35, 0], volta + .08: [0, 0, 0]})
        rot.update({sobe: giro, volta - .14: [a * .3 for a in giro], volta - .04: [0, 0, 0]})
        B[n] = {"p": ida, "r": rot}
    for i, ((x, z), s) in enumerate(CASCALHO):
        chao = [x, s / 2 - 16, z]
        B[f"d_pedra{i}"] = {"p": {0: [0, 0, 0], .1: [x * .2, 1, z * .2], .26: [x * .7, -5, z * .7], .42: chao, 2.5: chao, 2.95: [0, 0, 0]},
                            "s": {0: [0, 0, 0], .08: [0, 0, 0], .14: [1, 1, 1], 2.55: [1, 1, 1], 2.95: [0, 0, 0], DUR: [0, 0, 0]},
                            "r": {0: [0, 0, 0], .42: [90 * (i % 2), 40 * i, 30], DUR: [90 * (i % 2), 40 * i, 30]}}
    # o núcleo pulsa no alto do monte: batidas cada vez mais juntas antes de puxar as peças
    s = {0: 1, .3: 1}
    for t, a in ((.55, 1.7), (1.1, 1.7), (1.6, 1.8), (2.05, 1.9), (2.4, 2.1)):
        s.update({t: a, t + .14: 1.05, t + .2: 1.35, t + .32: 1.0})
    s.update({3.24: 1.2, 3.34: 1.6, 3.46: 1.0, 3.86: 1.0, 3.92: 1.7, DUR: 1.0})
    B["d_nucleo"]["s"] = {t: [v, v, v] for t, v in s.items()}
    B["d_root"] = {"p": {0: [0, 0, 0], 3.86: [0, 0, 0], 3.9: [0, -.6, 0], DUR: [0, 0, 0]}}
    return {"laco": {}, "estado": {}, "golpe": {"cai": clipe(DUR, B)}}
