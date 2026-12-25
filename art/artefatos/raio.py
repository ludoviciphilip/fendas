"""Artefato do raio (concept opção 2): núcleo azul rachado, três esferas de cobre e lascas; ataque: raio em S entre duas esferas."""
import math
import numpy as np
from comum import Modelo, direcao_para_giro, hexc, juntas, kit, placa, rot_arquivo

COBRE = placa("a0603e", "7c452e", .14, 1)
COBRE_E = placa("6e3f2c", "4e2c22", .14, 3)


def _cor(cor, brilha=False):
    c = hexc(cor)
    return lambda f, u, v, W, H: (c, True) if brilha else c


AMARELO = _cor("ffe436", True)
CIANO = _cor("4fe2ff", True)


def OCO(f, u, v, W, H):
    """boca da esfera de cima: fundo escuro dentro de um aro de cobre"""
    if W > 3 and (u in (0, W - 1) or v in (0, H - 1)): return hexc("c07c52" if v == 0 else "7e4530")
    return hexc("24120c" if v < H * .65 else "3a1e12")


def _cobre(c, r, semente):
    """faixas horizontais de cobre (luz em cima) com manchas de verdete, pintadas em volta da bola inteira"""
    def p(f, q):
        dx, dy, dz = q - c
        t = dy / r
        col = "dc9a66" if t > .5 else "bd754b" if t > .12 else "9c5939" if t > -.28 else "80462f" if t > -.62 else "653526"
        m = kit.acaso("v", semente, int((dx + dz * 1.7) // 1.1), int(dy // .8))
        if m > .87: col = "6aa88c" if t > 0 else "4a7d68"
        return hexc(col)
    return p


def _esfera(m, osso, c, r, oco=False, semente=0):
    """três caixas cruzadas em degraus"""
    c = np.array(c, float); g, p = 2 * r, 1.36 * r
    for i, tam in enumerate(((g, p, p), (p - .24, g, p - .24), (p - .48, p - .48, g))):
        m.cx(osso, c, tam, COBRE); m.mundo(_cobre(c, r, semente))
    if oco: m.cx(osso, c + (0, r * .1, -r - .06), (r * 1.15, r * 1.05, .4), OCO)


def _lasca(m, osso, c, k, n):
    c = np.array(c, float)
    m.cx(osso, c, (1.4 * k, 2.2 * k, 1.1 * k), COBRE, giro=(14 * n, 25 * n, 20 + 37 * n))
    m.cx(osso, c + (.6 * k, -.9 * k, .15), (1.5 * k, .9 * k, .9 * k), COBRE_E, giro=(14 * n, 25 * n, 20 + 37 * n))


RACHA = ((-4.0, .5), (-2.0, -.45), (-1.0, .45), (-.2, -.15), (.8, .65), (2.0, -.2), (4.0, .5))


def _nucleo(f, q):
    """azul-escuro em 3 tons e uma só rachadura amarela de 1 texel, que dá a volta pela frente e pelos lados"""
    x, y, z = q
    s = x if f in ("north", "south") else math.copysign(1.9 + (z + 1.35), x)
    if f not in ("up", "down") and -1 / 6 < y - np.interp(s, *zip(*RACHA)) <= 1 / 6 + .02: return (hexc("ffe640"), True)
    return hexc("31499a" if y > .8 else "1e2d6a" if y > -.7 else "141c48")


def repouso():
    m = Modelo()
    m.osso("nucleo")
    for tam in ((3.9, 2.7, 2.7), (2.66, 3.9, 2.66), (2.42, 2.42, 3.9)):
        m.cx("nucleo", (0, 0, 0), tam, COBRE); m.mundo(_nucleo)
    for n, pts in enumerate((((-.9, 1.9, -1.4), (-.1, 3.0, -1.7), (.6, 2.2, -1.5), (1.7, 3.2, -1.4)),
                             ((2.1, .3, -1.1), (2.9, -.6, -1.2), (2.2, -1.2, -1.1), (3.0, -2.2, -1.0)),
                             ((-2.0, -.3, -.9), (-3.0, -1.2, -1.0), (-2.3, -1.9, -1.1), (-3.2, -3.0, -1.0)),
                             ((-.2, -2.0, 1.4), (.8, -2.8, 1.7), (-.1, -3.4, 1.9), (.7, -4.3, 2.0)))):
        b = m.osso(f"faisca_{n}", "nucleo", (0, 0, 0))
        for i in range(3):
            m.barra(b, pts[i], pts[i + 1], (.66, .58, .5)[i], (.62, .54, .5)[i], AMARELO if n % 2 == 0 else CIANO, sobra=.2)
    m.osso("orbita")
    for n, (c, r, oco) in enumerate((((-5.0, -.6, 0), 1.9, False), ((3.4, 3.7, .4), 2.0, True), ((4.1, -2.9, -.4), 1.95, False))):
        b = m.osso(f"esfera_{n}", "orbita", c)
        _esfera(m, b, c, r, oco, n)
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


# ---------------------------------------------------------------- ataque: o raio
N = 10
COMP = [7.2] * N
# do cabo (esfera de trás) à ponta (esfera da frente)
REPOUSO = [(-9, 43, 8), (3, 44, 7), (14, 39, 4), (14, 30, 1), (4, 26, -2), (-8, 23, -5), (-14, 15, -9), (-7, 8, -13), (-6, 5, -20)]
ARMADO = [(-5, 28, 4), (0, 34, 10), (7, 42, 14), (9, 44, 22), (2, 40, 27), (-7, 34, 25), (-6, 26, 20), (2, 22, 18), (8, 18, 16)]
# o estalo: uma onda que corre do cabo até a ponta enquanto o raio se estica para a frente
ONDA = [(-3, 24, 14), (4, 31, 5), (2, 33, -3), (-4, 24, -10), (-2, 15, -18), (3, 18, -28), (1, 20, -38), (0, 18, -52)]
ESTALO = [(-2, 23, 16), (1, 21, 6), (-2, 19, -3), (2, 22, -12), (3, 19, -21), (-2, 16, -30), (0, 18, -40), (0, 18, -56)]
RECUO = [(-2, 24, 15), (3, 23, 5), (1, 17, -4), (-4, 18, -13), (-1, 23, -21), (4, 18, -29), (1, 13, -37), (-1, 12, -52)]
TEMPOS = [(0.0, REPOUSO), (.15, REPOUSO), (.35, ARMADO), (.40, ONDA), (.45, ESTALO), (.60, RECUO), (.75, RECUO), (.90, RECUO)]


def MIOLO(f, u, v, W, H):
    return (hexc("fff27c" if W > 2 and u in (0, W - 1) else "fffde6"), True)


def _halo(semente, falha):
    """camada azul em volta do miolo: o meio da face é vazado (o miolo aparece), as beiradas são irregulares e há trechos sem nada"""
    def p(f, u, v, W, H):
        if f in ("up", "down"): return None
        t = (v + .5) / H
        if falha and abs(t - falha) < .14: return None
        lado, k = (0, u) if u < W / 2 else (1, W - 1 - u)
        r = kit.acaso("h", semente, f, lado, v // 3)
        larg = W * (0 if r < .14 else .14 if r < .34 else .36 if r > .72 else .24)
        if k + .5 > larg: return None
        return (hexc("1c7cff" if k == 0 else "58d4ff"), True)
    return p


def ataque():
    m = Modelo()
    m.osso("chicote")
    J = juntas(REPOUSO, COMP)
    giros = [direcao_para_giro(J[i + 1] - J[i]) for i in range(N)]
    for i in range(N):
        p = J[i]; L = COMP[i]; s = 1 if i % 2 else -1
        b = m.osso(f"raio_{i}", "chicote", p, giros[i])
        q = lambda x, y, z: p + (x, y, -z)     # z local cresce para a ponta
        quebra = (.34, .66, .44, .7, .3)[i % 5]; a = (2.7, 1.9, 3.3, 2.3, 3.0)[(i * 2) % 5]
        meio = q(s * a, s * a * .8, L * quebra)
        for n, (p0, p1) in enumerate(((q(0, 0, 0), meio), (meio, q(0, 0, L)))):
            m.barra(b, p0, p1, 1.2 - .02 * i, 1.2 - .02 * i, MIOLO, sobra=.6)
            m.barra(b, p0, p1, 2.4, 2.4, _halo(i * 2 + n, (.5 if (i * 2 + n) % 4 == 2 else 0)), sobra=.9)
    # quatro ramos finos: saem de uma junta, correm ao lado e voltam na outra
    for n, (i, dx, dy, tinta) in enumerate(((1, -5.6, 3.8, CIANO), (3, 5.8, -3.0, AMARELO), (6, -5.2, -4.2, CIANO), (8, 4.6, 4.2, AMARELO))):
        p = J[i]; q = lambda x, y, z: p + (x, y, -z)
        pts = (q(0, 0, .5), q(dx, dy, 1.6), q(dx * .72, dy * 1.3, 5.6), q(0, 0, COMP[i] - .2))
        for k in range(3):
            m.barra(f"raio_{i}", pts[k], pts[k + 1], .55 - .05 * k, .55 - .05 * k, tinta, sobra=.3)
    cabo = m.osso("esfera_cabo", "chicote", J[0]); ponta = m.osso("esfera_ponta", "chicote", J[N])
    _esfera(m, cabo, J[0], 4.6, semente=5)
    _esfera(m, ponta, J[N], 4.0, semente=6)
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
