"""Artefato do raio (concept opção 2): núcleo azul com faíscas, três esferas de cobre e lascas; ataque: chicote de raio em S."""
import math
import numpy as np
from comum import Modelo, direcao_para_giro, hexc, juntas, liso, placa, rot_arquivo

COBRE = placa("a0603e", "7c452e", .14, 1)
COBRE_C = placa("bd7a4c", "8e5236", .12, 2)
COBRE_E = placa("6e3f2c", "4e2c22", .14, 3)
OCO = placa("2a1711", None, .1, 4)


def NUCLEO(f, u, v, W, H):
    """pedra azul-escura em 3 tons; nas faces de frente e de lado, uma rachadura amarela em zigue-zague"""
    if W > 3 and H > 3 and (u in (0, W - 1) or v in (0, H - 1)): return hexc("0c102a")
    if W > 5 and f not in ("up", "down"):
        k = u % 6; y = int(H * .5) + (k if k < 3 else 6 - k) - 2
        if v in (y, y + 1): return (hexc("ffe23c" if v == y else "fff7a8"), True)
    return hexc("2e4a92") if v < H * .3 else hexc("1c2a60") if v < H * .7 else hexc("141c44")


def _raio(miolo, meio, borda, brilho_borda=False):
    """traço de raio: miolo quase branco, flanco saturado e fio de borda mais escuro (moldura)"""
    a, b, c = hexc(miolo), hexc(meio), hexc(borda)

    def p(f, u, v, W, H):
        if W > 2 and u in (0, W - 1): return (c, True) if brilho_borda else c
        if W > 4 and u in (1, W - 2): return (b, True)
        return (a, True)
    return p


AMARELO = _raio("fff48a", "ffd820", "c87406")
AZUL = _raio("9af2ff", "22b4f4", "1236b4", True)


def _esfera(m, osso, c, r, oco=False):
    """três caixas cruzadas e um miolo: bola em degraus; `oco` = boca escura na frente"""
    c = np.array(c, float); g, p = 2 * r, 1.22 * r
    m.cx(osso, c, (g, p, p), COBRE)
    m.cx(osso, c, (p - .26, g - .2, p - .26), COBRE_C)
    m.cx(osso, c, (p - .52, p - .52, g - .1), COBRE_E)
    m.cx(osso, c, (1.62 * r, 1.62 * r - .24, 1.62 * r - .48), COBRE)
    if oco: m.cx(osso, c + (0, 0, -r - .1), (r * .95, r * .95, .7), OCO)


def _lasca(m, osso, c, k, n):
    c = np.array(c, float)
    m.cx(osso, c, (1.4 * k, 2.2 * k, 1.1 * k), COBRE, giro=(14 * n, 25 * n, 20 + 37 * n))
    m.cx(osso, c + (.6 * k, -.9 * k, .15), (1.5 * k, .9 * k, .9 * k), COBRE_E, giro=(14 * n, 25 * n, 20 + 37 * n))


def repouso():
    m = Modelo()
    m.osso("nucleo")
    m.cx("nucleo", (0, 0, 0), (3.4, 2.8, 2.8), NUCLEO)
    m.cx("nucleo", (.1, .1, 0), (2.6, 3.6, 2.4), NUCLEO, giro=(0, 0, 8))
    m.cx("nucleo", (0, -.1, .1), (2.4, 2.4, 3.6), NUCLEO, giro=(0, 45, 0))
    m.cx("nucleo", (-.9, 1.2, -.5), (1.7, 1.6, 1.7), NUCLEO, giro=(30, 20, 35))     # caroço: a pedra não é um cubo
    for n, pts in enumerate((((-1.0, 1.6, -1.4), (.4, 2.6, -1.8), (1.0, 1.9, -1.6), (2.4, 2.9, -1.5)),
                             ((1.7, -.7, -1.0), (2.9, -.6, -1.1), (2.5, -2.0, -1.0)),
                             ((-1.6, -.6, -.8), (-2.9, -1.2, -.9), (-2.4, -2.3, -1.0), (-3.0, -3.0, -1.0)),
                             ((-.5, -1.6, 1.4), (.6, -2.7, 1.7), (0, -3.3, 2.0)))):
        b = m.osso(f"faisca_{n}", "nucleo", (0, 0, 0))
        for i in range(len(pts) - 1):
            m.barra(b, pts[i], pts[i + 1], .88 + .1 * (i % 2), .7, AMARELO if n % 2 == 0 else AZUL, sobra=.3)
    m.osso("orbita")
    for n, (c, r, oco) in enumerate((((-5.0, -.6, 0), 1.9, False), ((3.4, 3.7, .4), 2.0, True), ((4.1, -2.9, -.4), 1.95, False))):
        b = m.osso(f"esfera_{n}", "orbita", c)
        _esfera(m, b, c, r, oco)
    for n, (c, k) in enumerate((((-3.2, 3.9, .5), 1.0), ((6.3, .7, .8), .85), ((-2.6, -4.2, -.5), 1.0), ((1.0, 1.0, 5.2), .9))):
        _lasca(m, m.osso(f"lasca_{n}", "orbita", c), c, k, n)
    B = {"nucleo": {"scale": ["1+math.sin(query.anim_time*360)*0.07"] * 3, "position": [0, "math.sin(query.anim_time*90)*0.4", 0]},
         "orbita": {"rotation": [0, "math.sin(query.anim_time*45)*55", "math.sin(query.anim_time*90)*7"]}}
    for n in range(4):
        B[f"faisca_{n}"] = {"scale": [f"math.mod(query.anim_time+{n * .13:.2f}, 0.5) < {.3 + .03 * n:.2f} ? 1.12 : 0.0"] * 3,
                            "rotation": [0, 0, f"math.mod(query.anim_time, 1.0) < 0.5 ? {n * 8} : {-n * 9}"]}
        B[f"lasca_{n}"] = {"rotation": [f"query.anim_time*{45 * (1 + n % 2)}", f"query.anim_time*{-45 * (1 + n % 3)}", 0],
                           "position": [0, f"math.sin(query.anim_time*180+{n * 90})*0.6", 0]}
    for n in range(3):
        B[f"esfera_{n}"] = {"rotation": [0, f"query.anim_time*{(45, -90, 45)[n]}", 0],
                            "position": [0, f"math.sin(query.anim_time*135+{n * 120})*0.55", 0]}
    return m.forma({"flutua": {"loop": True, "animation_length": 8.0, "bones": B}})


# ---------------------------------------------------------------- ataque: chicote
N = 10
COMP = [7.0] * N
ESP = [3.1, 3.0, 2.85, 2.7, 2.55, 2.4, 2.25, 2.1, 1.95, 1.8]
# do cabo (esfera de trás) à ponta (esfera da frente)
REPOUSO = [(-7, 40, 8), (2, 41, 8), (10, 38, 5), (13, 31, 1), (8, 24, -2), (-2, 23, -4), (-11, 20, -7), (-14, 11, -13), (-11, 4.5, -18)]
ARMADO = [(-5, 28, 4), (0, 34, 10), (7, 42, 14), (9, 44, 22), (2, 40, 27), (-7, 34, 25), (-6, 26, 20), (2, 22, 18), (8, 18, 16)]
# o estalo: uma onda que corre do cabo até a ponta enquanto o chicote se estica para a frente
ONDA = [(-3, 24, 14), (4, 31, 5), (2, 33, -3), (-4, 24, -10), (-2, 15, -18), (3, 18, -28), (1, 20, -38), (0, 18, -52)]
ESTALO = [(-2, 23, 16), (1, 21, 6), (-2, 19, -3), (2, 22, -12), (3, 19, -21), (-2, 16, -30), (0, 18, -40), (0, 18, -56)]
RECUO = [(-2, 24, 15), (3, 23, 5), (1, 17, -4), (-4, 18, -13), (-1, 23, -21), (4, 18, -29), (1, 13, -37), (-1, 12, -52)]
TEMPOS = [(0.0, REPOUSO), (.15, REPOUSO), (.35, ARMADO), (.40, ONDA), (.45, ESTALO), (.60, RECUO), (.75, RECUO), (.90, RECUO)]


def ataque():
    m = Modelo()
    m.osso("chicote")
    J = juntas(REPOUSO, COMP)
    giros = [direcao_para_giro(J[i + 1] - J[i]) for i in range(N)]
    for i in range(N):
        p = J[i]; L = COMP[i]; e = ESP[i]; s = 1 if i % 2 else -1
        b = m.osso(f"raio_{i}", "chicote", p, giros[i])
        q = lambda x, y, z: p + (x, y, -z)     # z local cresce para a ponta
        lado = e * .55
        # o fio amarelo em zigue-zague (quebra no meio) e o azul, contínuo, enrolado por cima e por baixo dele
        m.barra(b, q(0, 0, -.3), q(s * lado, s * lado * .6, L * .5), e, e * .9, AMARELO, sobra=.8)
        m.barra(b, q(s * lado, s * lado * .6, L * .5), q(0, 0, L + .3), e - .25, e * .9 - .25, AMARELO, sobra=.8)
        a0, a1, a2 = q(-s * e * .55, -s * e * .7, 0), q(-s * e * .75, s * e * .2, L * .5), q(s * e * .55, s * e * .7, L)
        m.barra(b, a0, a1, e * .66, e * .66, AZUL, sobra=.6)
        m.barra(b, a1, a2, e * .66 - .12, e * .66 - .12, AZUL, sobra=.6)
        if i in (2, 4, 6, 8):   # galho solto
            m.barra(b, q(s * lado, s * lado * .6, L * .5), q(s * e * 2.3, -s * e * .9, L * .85), .8, .8, AZUL if i % 4 else AMARELO)
    cabo = m.osso("esfera_cabo", "chicote", J[0]); ponta = m.osso("esfera_ponta", "chicote", J[N])
    _esfera(m, cabo, J[0], 4.6)
    _esfera(m, ponta, J[N], 4.0)
    for n, (junta, d, k) in enumerate(((0, (-7, 3, 1), 1.9), (0, (2, -7, 2), 1.6), (3, (6, 3, 0), 1.6), (5, (-5, 4, 1), 1.4),
                                        (N, (-6, 4, -1), 1.8), (N, (6, -2, 1), 1.5), (N, (3, 6, 2), 1.3))):
        c = J[junta] + d
        _lasca(m, m.osso(f"lasca_{n}", "chicote", c), c, k, n + 1)
    return m.forma({"ataca": _clipe(J, giros, [(0, J[0]), (0, J[0]), (3, J[3]), (5, J[5]), (N, J[N]), (N, J[N]), (N, J[N])])})


def _clipe(J0, giros, lascas):
    nomes = [f"raio_{i}" for i in range(N)]
    B = {n: {"rotation": {}, "position": {}, "scale": {}} for n in nomes + ["esfera_cabo", "esfera_ponta"] + [f"lasca_{n}" for n in range(len(lascas))]}
    ant = list(giros)
    for t, pts in TEMPOS:
        J = juntas(pts, COMP); k = max(0.0, (t - .6) / .3)
        for i, nome in enumerate(nomes):
            g = direcao_para_giro(J[i + 1] - J[i]); g[1] += 360 * round((ant[i][1] - g[1]) / 360); ant[i] = g
            solta = np.array([math.sin(i * 2.1) * 4, math.cos(i * 1.6) * 5, math.sin(i * .9) * 3]) * k
            B[nome]["rotation"][str(t)] = rot_arquivo([g[j] - giros[i][j] for j in range(3)])
            B[nome]["position"][str(t)] = [round(float(v), 2) for v in J[i] - J0[i] + solta]
            fino = 1.3 if t == .45 else max(0.0, 1 - k)
            alonga = 1 if t <= .6 else max(0.0, 1 - k * .8)
            B[nome]["scale"][str(t)] = [round(fino, 2), round(fino, 2), round(alonga if t < .9 else 0, 2)]
        for nome, i in (("esfera_cabo", 0), ("esfera_ponta", N)):
            B[nome]["position"][str(t)] = [round(float(v), 2) for v in J[i] - J0[i]]
            B[nome]["rotation"][str(t)] = [0, round(t * 500), 0]
            B[nome]["scale"][str(t)] = [round(max(0.0, 1 - k), 2)] * 3
        for n, (i, _) in enumerate(lascas):
            abre = np.array([math.cos(n * 1.9) * 9, math.sin(n * 2.4) * 9, math.sin(n) * 5]) * k
            B[f"lasca_{n}"]["position"][str(t)] = [round(float(v), 2) for v in J[i] - J0[i] + abre]
            B[f"lasca_{n}"]["rotation"][str(t)] = [round(t * 600 * (1 if n % 2 else -1)), round(t * 300), 0]
            B[f"lasca_{n}"]["scale"][str(t)] = [round(max(0.0, 1 - k), 2)] * 3
    B["art_raiz"] = {"scale": {"0.0": [0, 0, 0], "0.1": [1.1, 1.1, 1.1], "0.15": [1, 1, 1]}}
    return {"loop": "hold_on_last_frame", "animation_length": .9, "bones": B}


YAW_TIRA = 72
