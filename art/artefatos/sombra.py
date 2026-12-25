"""Artefato da sombra (concept opção 1): olho violeta em pálpebras de pedra negra; ataque: mão de pedra com o olho na palma."""
import math
import numpy as np
from comum import Modelo, hexc, placa, rot_arquivo

PEDRA = placa("1d1e27", "292640", .16, 1)
PEDRA_C = placa("282a35", "342f4e", .14, 2)
PEDRA_E = placa("15161e", "1f1a32", .14, 3)


def LUZ(f, u, v, W, H):
    """violeta que brilha: claro no miolo, escurecendo até um fio de borda sem luz"""
    if W > 4 and H > 4 and (u in (0, W - 1) or v in (0, H - 1)): return hexc("1d0c46")
    d = max(abs((u + .5) / W - .5), abs((v + .5) / H - .5)) * 2
    return (hexc("c78cff" if d < .34 else "8d45ee" if d < .7 else "5a26b4"), True)


def IRIS(f, u, v, W, H):
    d = math.hypot(((u + .5) / W - .5) * 1.5, (v + .5) / H - .5) * 2
    return (hexc("c58aff" if d < .42 else "8a44e0" if d < .8 else "4c2096"), True)


PUPILA = lambda f, u, v, W, H: hexc("0a0414")
REFLEXO = lambda f, u, v, W, H: (hexc("f0dcff"), True)


def _olho(m, pai, c, k, sufixo=""):
    """íris e fenda num osso, cada pálpebra no seu; `c` = centro, k = escala"""
    c = np.array(c, float)
    P = lambda x, y, z=0.0: c + np.array((x, y, z)) * k
    T = lambda x, y, z: (x * k, y * k, z * k)
    iris = m.osso("iris" + sufixo, pai, c)
    m.cx(iris, P(0, 0, .2), T(8.0, 3.2, 3.4), IRIS)
    m.cx(iris, P(0, 0, .25), T(5.0, 4.4, 3.0), IRIS)
    pupila = m.osso("pupila" + sufixo, iris, P(0, 0, -1.6))
    m.cx(pupila, P(0, 0, -1.75), T(.9, 3.6, .7), PUPILA)
    m.cx(pupila, P(-1.25, .85, -1.6), T(.8, .8, .5), REFLEXO)
    for s, nome in ((1, "sup"), (-1, "inf")):
        b = m.osso(f"palpebra_{nome}{sufixo}", pai, P(0, 0, 1.0))
        m.barra(b, P(-2.6, s * 2.85), P(2.6, s * 2.85), 1.7 * k, 4.6 * k, PEDRA_C if s > 0 else PEDRA, sobra=.5 * k)
        for lado in (-1, 1):
            m.barra(b, P(lado * 2.3, s * 2.9, -.1), P(lado * 5.3, s * .55, -.1), 1.8 * k, 4.2 * k, PEDRA, sobra=.7 * k)
    for lado in (-1, 1):
        m.cx(pai, P(lado * 5.35, 0, .5), T(1.6, 2.0, 3.6), PEDRA_E)


def repouso():
    m = Modelo()
    m.osso("olho")
    _olho(m, "olho", (0, 0, 0), .93)
    m.cx("olho", (0, 0, 2.2), (7.6, 4.8, 1.6), PEDRA_E)      # costas
    m.cx("olho", (0, 0, 3.2), (4.6, 3.0, 1.2), PEDRA)
    m.cx("palpebra_sup", (0, 3.75, -.3), (4.4, 1.0, 3.4), PEDRA_C)   # placa do alto da sobrancelha
    m.cx("palpebra_inf", (0, -3.7, 0), (3.6, .9, 3.0), PEDRA_E)
    m.osso("lascas")
    # quatro lascas curvas, uma em cada canto, abraçando o olho
    for n, (sx, sy) in enumerate(((-1, 1), (1, 1), (-1, -1), (1, -1))):
        c = np.array((sx * 6.4, sy * 3.9, 0))
        b = m.osso(f"lasca_{n}", "lascas", c)
        for i, (dx, dy, l, a) in enumerate(((-1.35, .9, 1.8, 20), (0, .25, 2.0, 45), (.75, -1.05, 1.6, 70))):
            m.cx(b, c + (sx * dx, sy * dy, 0), (l, l - .3, 2.2 - .35 * i), (PEDRA_C, PEDRA, PEDRA_E)[i], giro=(0, 0, -sx * sy * a))
    for n, (x, y, z, t) in enumerate(((0, 5.4, .5, 1.0), (-.6, -5.3, -.4, 1.0), (7.9, .4, 1.0, .9), (-8.2, -.6, -.8, .8), (-4.0, 1.0, 4.6, .8), (3.4, -2.4, 4.4, .7))):
        b = m.osso(f"seixo_{n}", "lascas", (x, y, z))
        m.cx(b, (x, y, z), (t, t, t), PEDRA, giro=(25 * n, 40 + 15 * n, 10 * n))
    pisca = "math.mod(query.anim_time, {p}) > {a} ? {v} : {r}"
    B = {"olho": {"position": [0, "math.sin(query.anim_time*90)*0.4", 0], "rotation": [0, "math.sin(query.anim_time*45)*18", 0]},
         "palpebra_sup": {"position": [0, pisca.format(p=4.0, a=3.78, v=-1.55, r=0), 0]},
         "palpebra_inf": {"position": [0, pisca.format(p=4.0, a=3.78, v=1.55, r=0), 0]},
         "iris": {"scale": [1, pisca.format(p=4.0, a=3.78, v=.12, r=1), 1]},
         "pupila": {"position": ["math.sin(query.anim_time*135)*0.9", 0, 0], "scale": ["1+math.sin(query.anim_time*270)*0.25", 1, 1]},
         "lascas": {"rotation": [0, 0, "math.sin(query.anim_time*45)*14"]}}
    for n, (sx, sy) in enumerate(((-1, 1), (1, 1), (-1, -1), (1, -1))):
        B[f"lasca_{n}"] = {"position": [f"math.sin(query.anim_time*90+{n * 80})*{.5 * sx}", f"math.sin(query.anim_time*135+{n * 110})*0.4", f"math.sin(query.anim_time*90+{n * 130})*0.8"],
                           "rotation": [f"math.sin(query.anim_time*90+{n * 60})*18", f"math.sin(query.anim_time*45+{n * 90})*25", 0]}
    for n in range(6):
        B[f"seixo_{n}"] = {"rotation": [f"query.anim_time*{45 * (1 + n % 3)}", f"query.anim_time*{90 if n % 2 else -45}", 0],
                           "position": [0, f"math.sin(query.anim_time*180+{n * 60})*0.6", 0]}
    return m.forma({"flutua": {"loop": True, "animation_length": 8.0, "bones": B}})


# ---------------------------------------------------------------- ataque: a mão
PULSO = (0.0, 11.0, 0.0)
# dedos: nome, base (x, y), abertura (giro z; + tomba para x negativo), comprimentos, largura
DEDOS = (("ind", (-6.6, 27.0), 5, (7.4, 6.4, 5.4), 4.4), ("med", (-.8, 28.0), -3, (8.2, 7.0, 5.6), 4.6),
         ("anu", (4.9, 26.8), -13, (7.4, 6.2, 5.0), 4.3), ("min", (9.6, 23.4), -27, (5.8, 4.8, 4.2), 3.8),
         ("pol", (-8.6, 15.0), 46, (8.0, 6.4), 5.0))
VAO = 1.8


def PALMA(f, u, v, W, H):
    """a luz da palma: foco claro atrás do olho, caindo em anéis até quase apagar nas beiradas"""
    if f not in ("north", "south"): return hexc("2a1266")
    d = math.hypot((u + .5) / W - .5, ((v + .5) / H - .45) * .95) * 2
    cor = "e2b8ff" if d < .34 else "b672ff" if d < .68 else "8c46ee" if d < .98 else "5e28c0"
    return (hexc(cor), True)


def ataque():
    m = Modelo()
    mao = m.osso("mao", "art_raiz", PULSO)
    # miolo de luz, que aparece nas frestas entre as placas
    m.cx(mao, (.5, 21.0, 0), (15.0, 12.0, 3.0), PALMA)
    m.cx(mao, (.3, 13.4, .1), (11.0, 4.6, 2.6), PALMA)
    m.cx(mao, (.3, 10.4, .15), (7.6, 2.4, 2.2), PALMA)
    # palma: duas placas grandes e tortas embaixo, separadas do olho por frestas diagonais
    for s, x, y, giro in ((1, -5.1, 14.9, 28), (-1, 5.9, 14.3, -30)):
        m.cx(mao, (x, y, -2.8), (7.0, 5.6, 2.8), PEDRA, giro=(0, 0, giro))
        m.cx(mao, (x - s * .9, y - 1.9, -3.1), (4.2, 4.0, 2.4), PEDRA_C, giro=(0, 0, giro + s * 14))
    m.cx(mao, (.4, 10.6, -2.3), (3.6, 2.8, 2.4), PEDRA_E, giro=(0, 0, 45))
    for x, y, lx, ly, giro in ((-6.5, 25.3, 4.4, 3.4, 16), (-.6, 27.0, 4.6, 2.8, 0), (5.1, 25.8, 4.0, 3.0, -14), (9.3, 21.4, 2.6, 4.6, -20), (-8.0, 21.2, 2.4, 3.4, 30)):
        m.cx(mao, (x, y, -2.3), (lx, ly, 2.4), PEDRA, giro=(0, 0, giro))
    # costas da mão: placas grossas com frestas
    for x, y, lx, ly, giro in ((-4.2, 23.0, 8.2, 8.0, 5), (5.0, 22.4, 7.8, 7.4, -7), (-3.4, 14.8, 7.8, 7.0, -10), (5.2, 14.4, 6.6, 6.4, 12)):
        m.cx(mao, (x, y, 2.9), (lx, ly, 3.4), PEDRA_E, giro=(0, 0, giro))
        m.cx(mao, (x, y + .3, 4.9), (lx * .55, ly * .5, 1.2), PEDRA, giro=(0, 0, giro + 8))
    olho = m.osso("olho_mao", mao, (.4, 20.4, -2.8))
    _olho(m, olho, (.4, 20.4, -3.7), 1.0, "_mao")
    # punho quebrado: estacas soltas, mais estreito que a palma
    for n, (x, y, lx, ly, t) in enumerate(((-3.9, 6.2, 3.4, 6.8, PEDRA), (.2, 7.4, 3.6, 4.2, PEDRA_E), (4.1, 5.2, 3.0, 8.0, PEDRA),
                                           (-1.0, 2.0, 2.2, 2.8, PEDRA_E), (7.2, 8.6, 2.2, 3.4, PEDRA_E))):
        b = m.osso(f"caco_{n}", mao, (x, y, 0))
        m.cx(b, (x, y, 0), (lx, ly, 4.6 - .2 * n), t, giro=(0, 0, (6, -3, -8, 14, -18)[n]))
        if n < 3: m.cx(b, (x * .85, y + ly / 2 + .7, .1), (lx - 1.6, 2.4, 1.8), LUZ)
    for nome, (bx, by), abre, comps, larg in DEDOS:
        pai, y = mao, by
        for j, comp in enumerate(comps):
            curva = (4, 11, 14)[j]     # dedos levemente curvos já abertos: dão volume de perfil
            b = m.osso(f"{nome}_{j}", pai, (bx, y, 0), (curva, 0, abre if j == 0 else 0))
            w = larg - .45 * j
            m.cx(b, (bx, y + .35, 0), (w * .68, VAO + 1.5, w * .74), LUZ)                      # a junta acesa
            m.cx(b, (bx, y + VAO + (comp - VAO) / 2, 0), (w, comp - VAO, w * 1.15), PEDRA if j % 2 == 0 else PEDRA_C)
            if j == len(comps) - 1:
                m.cx(b, (bx, y + comp + .6, -.25), (w * .7, 1.5, w * .75), PEDRA_E)
            else:
                m.cx(b, (bx, y + VAO + (comp - VAO) * .5, w * .575 + .25), (w * .62, (comp - VAO) * .6, .9), PEDRA_E)
            pai, y = b, y + comp
    return m.forma({"ataca": _clipe()}, escala=.95)


def _clipe():
    g = lambda x, y=0, z=0: rot_arquivo((x, y, z))
    T = ("0.0", "0.15", "0.35", "0.45", "0.6", "0.9")
    k = lambda *v: {t: list(x) for t, x in zip(T, v)}
    B = {"art_raiz": {"scale": {"0.0": [0, 0, 0], "0.1": [1.1, 1.1, 1.1], "0.15": [1, 1, 1], "0.75": [1, 1, 1], "0.9": [0, 0, 0]}},
         # recua e sobe, depois desce com a palma para baixo e agarra
         "mao": {"rotation": k(g(-5), g(0), g(-32, 8), g(82), g(92), g(96)),
                 "position": k((0, 4, 3), (0, 6, 4), (0, 17, 11), (0, 3, -9), (0, 4, -8), (0, 5, -6))},
         "olho_mao": {"scale": k((1, 1, 1), (1, 1, 1), (1.18, 1.18, 1.18), (1.1, 1.1, 1.1), (1, 1, 1), (.3, .3, .3))},
         "palpebra_sup_mao": {"position": k((0, -.9, 0), (0, 0, 0), (0, .5, 0), (0, .5, 0), (0, 0, 0), (0, -1, 0))},
         "palpebra_inf_mao": {"position": k((0, .9, 0), (0, 0, 0), (0, -.5, 0), (0, -.5, 0), (0, 0, 0), (0, 1, 0))}}
    for d, (nome, _, _, comps, _) in enumerate(DEDOS):
        polegar = nome == "pol"
        for j in range(len(comps)):
            fecha = (32, 52, 50)[j] * (1 + .06 * d) if not polegar else (30, 45)[j]
            z = -26 if polegar and j == 0 else 0
            rot = k(g(10), g(4), g(-12, 0, -z * .3), g(fecha * .85, 0, z * .85), g(fecha * 1.15, 0, z), g(fecha, 0, z))
            solta = (math.sin(d * 2.1 + j) * 3, (j + 1) * 2.4, math.cos(d + j * 1.7) * 3)
            B[f"{nome}_{j}"] = {"rotation": rot,
                                "position": {"0.6": [0, 0, 0], "0.75": [round(v * .45, 2) for v in solta], "0.9": [round(v, 2) for v in solta]},
                                "scale": {"0.6": [1, 1, 1], "0.75": [.85, .85, .85], "0.9": [.2, .2, .2]}}
    for n in range(5):
        B[f"caco_{n}"] = {"position": k((0, -3, 0), (0, 0, 0), (0, -1.5, 0), (0, 2, 0), (0, 0, 0), ((n - 2) * 3, -7, (n % 3 - 1) * 4)),
                          "rotation": {"0.6": [0, 0, 0], "0.9": g(40 * (n % 3 - 1), 60, 25 * (n - 2))}}
    return {"loop": "hold_on_last_frame", "animation_length": .9, "bones": B}


YAW_TIRA = 62
