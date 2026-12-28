"""Rosto do Último Ato (art_lanterna_1, opção da DIREITA): máscara de osso partida, os cacos flutuando afastados. Golpe: três
máscaras em triângulo (riso, choro e fúria), ligadas por uma fumaça roxa."""
from pecas import *

OSSO, ESCURO, ROXO = ("d8d0bc", "f2ecdc", "9d9482"), "1c1418", "8a34d8"
LILAS = ("d9c6ee", "f6eeff", "9c84bc")


def _traco(m, o, c, s, x, y, w, h, tinta, g=0, z=2.0):
    """um traço do rosto, gravado na frente e nas costas"""
    for lado in (-1, 1):
        m.cx(o, c + np.array((x, y, lado * z)) * s, (w * s, h * s, .7 * s), tinta, giro=(0, 0, g))


def _rosto(m, o, c, s, cores, humor, lagrima=False, partes=None):
    """casca de máscara: testa, faces e queixo; olhos vazados, nariz e boca pelo humor ('choro', 'riso', 'furia')"""
    c = np.array(c, float)
    casca = fosco(*cores)
    p = lambda osso, x, y, z, t, tinta=casca, g=None: m.cx(osso, c + np.array((x, y, z)) * s, tuple(np.array(t) * s), tinta, g)
    o1, o2, o3 = partes or (o, o, o)
    p(o1, 0, 4.0, 0, (9.0, 3.4, 3.4))
    p(o1, 0, 6.1, 0, (6.4, 1.4, 3.0))
    p(o1, 0, .9, .1, (9.6, 3.0, 3.0))
    p(o2, -2.4, -2.0, 0, (4.4, 3.2, 3.2))
    p(o2, 2.4, -2.0, 0, (4.4, 3.2, 3.2))
    p(o3, 0, -4.6, .1, (5.6, 2.4, 3.0))
    p(o3, 0, -6.2, .2, (3.0, 1.2, 2.6))
    escuro = fosco(ESCURO, ESCURO, ESCURO)
    bravo = {"choro": 16, "riso": 0, "furia": -24}[humor]
    for l in (-1, 1):
        _traco(m, o1, c, s, l * 2.3, 1.8, 2.8, 1.4 if humor != "riso" else .9, escuro, l * -bravo)
        _traco(m, o1, c, s, l * 2.4, 3.3 + (0 if humor != "furia" else -.3), 3.4, .8, casca, l * -bravo, 2.15)
        if lagrima:
            _traco(m, o1, c, s, l * 2.3, -.6, .8, 3.4, luz(ROXO), 0, 2.25)
    _traco(m, o1, c, s, 0, -.2, 1.2, 3.2, casca, 0, 2.1)
    if humor == "choro":
        _traco(m, o3, c, s, 0, -3.8, 1.8, .9, escuro)
        for l in (-1, 1): _traco(m, o3, c, s, l * 1.25, -4.4, .9, .9, escuro, l * -30)
    elif humor == "riso":
        _traco(m, o3, c, s, 0, -4.4, 3.6, 1.4, escuro)
        for l in (-1, 1): _traco(m, o3, c, s, l * 2.3, -3.6, 1.5, 1.1, escuro, l * 35)
    else:
        _traco(m, o3, c, s, 0, -3.8, 4.6, 2.2, escuro)
        for l in (-1, 1): _traco(m, o3, c, s, l * 1.2, -3.2, .8, 1.0, luz("fff0d0"), 0, 2.3)
    _traco(m, o1, c, s, 2.9, 5.0, .5, 3.2, fosco("5a4a44"), 35, 1.8)        # a rachadura
    _traco(m, o1, c, s, 3.5, 3.0, .5, 2.0, fosco("5a4a44"), -30, 1.85)


def repouso():
    m = Modelo()
    for n in ("alto", "meio", "queixo", "cacos"):
        m.osso(n)
    _rosto(m, "meio", (0, 0, 0), .9, OSSO, "choro", partes=("alto", "meio", "queixo"))
    casca = fosco(*OSSO)
    for i, (x, y, w, h, g) in enumerate(((-7.0, 4.6, 1.8, 3.6, -22), (-6.4, 7.0, 1.4, 1.4, 30), (7.0, 3.6, 1.6, 2.4, 25), (-6.2, -3.6, 1.6, 4.4, 30), (6.4, -3.8, 2.0, 4.0, -34), (4.8, -6.8, 2.4, 1.4, -15))):
        m.cx("cacos", (x, y, .2), (w, h, 1.6), casca, giro=(0, 0, g))
    return m.forma(flutua({"alto": sobe(.35), "meio": sobe(.35, 60), "queixo": sobe(.55, 130, 135),
                           "cacos": {**sobe(.7, 220, 135), "rotation": [0, "math.sin(query.anim_time*45)*8", 0]}}))


def ataque():
    m = Modelo()
    B = {}
    centro = np.array((0.0, 20.0, 0.0))
    lugares = (("riso", (-18, 17, 0)), ("choro", (0, 34, 0)), ("furia", (18, 13, 0)))
    for i, (humor, pos) in enumerate(lugares):
        pos = np.array(pos, float)
        o = m.osso(f"face_{i}", pivo=pos)
        _rosto(m, o, pos, 1.5, LILAS, humor, lagrima=humor == "choro")
        d = centro - pos
        ini, chega = .05 + i * .07, .3 + i * .07
        B[o] = {"position": k(((0, d), (ini, d), (chega, d * -.15), (.45, (0, 0, 0)), (.7, (0, 1.5, 0)), (.9, -d * .5))),
                "scale": e(((0, 0), (ini, .2), (chega, 1.15), (.45, 1.2), (.75, 1), (.9, 0))),
                "rotation": k(((0, giro(0, 180, 0)), (chega, giro(0, 0, 0)), (.45, giro(8, 0, (i - 1) * -8)), (.9, giro(0, 0, (i - 1) * 14))))}
    m.osso("fumaca", pivo=centro)
    pontos = [np.array(p, float) for _, p in lugares]
    for i in range(3):
        a, b = pontos[i], pontos[(i + 1) % 3]
        lado = np.array((-(b - a)[1], (b - a)[0], 0))
        lado /= np.linalg.norm(lado)
        meio = (a + b) / 2 + lado * (6 if i % 2 else -6)
        P = [a * (1 - t) ** 2 + meio * 2 * t * (1 - t) + b * t * t for t in np.linspace(0, 1, 5)]
        for j, (p0, p1) in enumerate(zip(P, P[1:])):
            esp = 3.6 - abs(j - 1.5) * .8
            m.barra("fumaca", p0 + (0, 0, 2.5), p1 + (0, 0, 2.5), esp, esp * .5, luz(("8a34d8", "5a1ca8", "a85af0")[(i + j) % 3]), sobra=.8)
    B["fumaca"] = {"scale": brota(.2, .45), "rotation": k(((0, giro(0, 0, -30)), (.45, giro(0, 0, 0)), (.9, giro(0, 0, 25))))}
    for i in range(9):
        a, r = i * 2.39, 20 + (i * 5) % 12
        p = (r * math.cos(a), 20 + r * math.sin(a) * .8, (i % 3 - 1) * 3.0)
        o = m.osso(f"cubo_{i}", pivo=p)
        m.cx(o, p, (1.2 + .6 * (i % 3),) * 3, luz(("8a34d8", "c08aff", "5a1ca8")[i % 3]))
        B[o] = {"position": k(((0, (-p[0] * .7, (20 - p[1]) * .7, 0)), (.45, (0, 0, 0)), (.9, (p[0] * .25, 5, 0)))), "scale": e(((0, 0), (.3, 0), (.45, 1.2), (.75, .9), (.9, 0)))}
    return m.forma(ataca(B))


def _tiro(humor, cor):
    def faz():
        m = Modelo()
        m.osso("face")
        _rosto(m, "face", (0, 0, -1), .85, LILAS, humor, lagrima=humor == "choro")
        B = {"face": {"rotation": [0, 0, "math.sin(query.anim_time*720)*14"]}}
        for i in range(5):
            o = m.osso(f"fumo_{i}", pivo=(0, 0, 4 + i * 2.8))
            m.cx(o, (math.sin(i * 2.2) * 2.4, math.cos(i * 2.2) * 2.4, 3.6 + i * 2.8), (3.0 - i * .45,) * 3, luz(cor if i % 2 == 0 else "8a34d8"))
            B[o] = {"rotation": [0, 0, f"query.anim_time*{240 + 70 * i}"]}
        return m.forma(voa(B))
    return faz


tiro_0, tiro_1, tiro_2 = _tiro("riso", "ffd84a"), _tiro("choro", "5ab8ff"), _tiro("furia", "ff4a3a")
