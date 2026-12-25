"""Projéteis dos quatro artefatos: caixas pequenas com rastro curto. Mesmo formato dos modelos (`comum.Modelo`); frente = -Z.
Cada função devolve {"ossos", "caixas", "clipes": {"voa": ...}}; o deslocamento do tiro é do gen_vfx.py."""
import math
from comum import Modelo, hexc


def _luz(cor):
    c = hexc(cor)
    return lambda f, u, v, W, H: (c, True)


def _fosco(cor, claro):
    a, b = hexc(cor), hexc(claro)
    return lambda f, u, v, W, H: b if f == "up" else a


def _pisca(n, amp=.18, v=900):
    s = f"1+math.sin(query.anim_time*{v}+{n * 83})*{amp}"
    return {"scale": [s, s, s]}


def _clipe(B): return {"voa": {"loop": True, "animation_length": 2.0, "bones": B}}


def fogo():
    """brasa: miolo quase branco, casca laranja cruzada e cauda que esfria"""
    m, B = Modelo(), {}
    n = m.osso("nucleo")
    m.cx(n, (0, 0, -.6), (5.2, 3.4, 3.4), _luz("ff8c12"))
    m.cx(n, (0, 0, -.3), (3.4, 5.2, 3.4), _luz("ffb020"))
    m.cx(n, (0, 0, -1.4), (3.4, 3.4, 5.0), _luz("ffd84a"))
    m.cx(n, (0, 0, -3.8), (2.0, 2.0, 1.2), _luz("fff8d8"))
    B[n] = {"rotation": [0, 0, "query.anim_time*540"]}
    for i, (z, t, cor, y) in enumerate(((3.4, 3.2, "f2660a", .4), (6.6, 2.5, "d8400a", -.4), (9.6, 1.8, "a82408", .5), (12.4, 1.2, "6e1a10", -.2))):
        o = m.osso(f"cauda_{i}", pivo=(0, y, z))
        m.cx(o, (0, y, z), (t, t, t * 1.3), _luz(cor), giro=(0, 0, 45))
        B[o] = {**_pisca(i, .25), "position": [f"math.sin(query.anim_time*720+{i * 100})*0.6", f"math.cos(query.anim_time*610+{i * 70})*0.6", 0]}
    for i, (x, y, z) in enumerate(((3.4, 1.6, 4.5), (-3.0, -1.8, 7.5), (1.4, 2.8, 10.5))):
        o = m.osso(f"fagulha_{i}", pivo=(x, y, z))
        m.cx(o, (x, y, z), (.9, .9, .9), _luz("ffcc30"))
        B[o] = _pisca(i, .6, 1300)
    return m.forma(_clipe(B))


def gelo():
    """lasca: cristal comprido de seção em losango, ponta na frente, estilhaços atrás"""
    m, B = Modelo(), {}
    n = m.osso("lasca")
    m.cx(n, (0, 0, 0), (3.2, 3.2, 7.0), _luz("9fdcf0"), giro=(0, 0, 45))
    m.cx(n, (0, 0, -4.7), (2.2, 2.2, 2.6), _luz("d4f4fc"), giro=(0, 0, 45))
    m.cx(n, (0, 0, -6.8), (1.2, 1.2, 2.0), _luz("ffffff"), giro=(0, 0, 45))
    m.cx(n, (0, 0, 4.4), (2.0, 2.0, 2.4), _luz("5fb4d8"), giro=(0, 0, 45))
    m.cx(n, (0, 0, -.6), (5.4, .8, 3.4), _luz("7cc8e4"))           # duas aletas: de frente vira uma estrela
    m.cx(n, (0, 0, .2), (.8, 5.4, 3.4), _luz("c4ecf8"))
    B[n] = {"rotation": [0, 0, "query.anim_time*360"]}
    for i, (x, y, z, t) in enumerate(((1.4, .8, 7.4, 1.6), (-1.6, -.6, 9.8, 1.3), (.6, -1.4, 12.2, 1.0), (-.4, 1.2, 14.2, .7))):
        o = m.osso(f"caco_{i}", pivo=(x, y, z))
        m.cx(o, (x, y, z), (t * .8, t * .8, t * 1.8), _luz(("c4ecf8", "9fdcf0", "7cc8e4", "4f9cc4")[i]), giro=(0, 0, 45))
        B[o] = _pisca(i, .3, 700)
    return m.forma(_clipe(B))


def raio():
    """esfera azul de miolo claro com três faíscas amarelas girando e um rabo em ziguezague"""
    m, B = Modelo(), {}
    n = m.osso("esfera")
    m.cx(n, (0, 0, 0), (5.0, 3.2, 3.2), _luz("2f6cf0"))
    m.cx(n, (0, 0, 0), (3.2, 5.0, 3.2), _luz("3f8cff"))
    m.cx(n, (0, 0, 0), (3.2, 3.2, 5.0), _luz("4fc4ff"))
    m.cx(n, (0, 0, 0), (3.8, 3.8, 3.8), _luz("c8f6ff"), giro=(0, 0, 45))
    B[n] = _pisca(0, .1, 1100)
    for i in range(3):
        o = m.osso(f"faisca_{i}", pivo=(0, 0, 0))
        a = math.radians(i * 120)
        def p(r, da, z, a=a): return (r * math.cos(a + da), r * math.sin(a + da), z)
        for p0, p1 in ((p(2.4, 0, -.5), p(4.6, .35, .3)), (p(4.6, .35, .3), p(4.2, -.15, 1.2)), (p(4.2, -.15, 1.2), p(6.4, .1, 2.0))):
            m.barra(o, p0, p1, .7, .7, _luz("ffe436"), sobra=.4)
        B[o] = {"rotation": [0, 0, f"math.floor(query.anim_time*16)*{97 + 20 * i}"]}
    o = m.osso("rabo")
    pts = [(0, 0, 2.4), (1.7, .6, 5.0), (-1.2, -.4, 7.4), (1.0, .2, 9.8), (-.2, 0, 12.6)]
    for i, (p0, p1) in enumerate(zip(pts, pts[1:])):
        m.barra(o, p0, p1, 1.2 - .22 * i, 1.2 - .22 * i, _luz(("ffffff", "fff38a", "ffe436", "4fe2ff")[i]), sobra=.3)
    B[o] = {"rotation": [0, 0, "math.floor(query.anim_time*20)*137"]}
    return m.forma(_clipe(B))


def arcano():
    """Centelha: lasca pequena e fina de luz violeta-azulada, com rastro curto de quadradinhos"""
    m, B = Modelo(), {}
    n = m.osso("lasca")
    m.cx(n, (0, 0, .1), (1.9, 1.9, 2.8), _luz("9c7cf4"), giro=(0, 0, 45))
    m.cx(n, (0, 0, -2.0), (1.25, 1.25, 1.7), _luz("c6bcff"), giro=(0, 0, 45))
    m.cx(n, (0, 0, -3.5), (.65, .65, 1.5), _luz("f4f2ff"), giro=(0, 0, 45))
    m.cx(n, (0, 0, 2.0), (1.1, 1.1, 1.2), _luz("7656d8"), giro=(0, 0, 45))
    m.cx(n, (0, 0, -.5), (3.4, .4, .9), _luz("b4a6fc"))
    m.cx(n, (0, 0, -.8), (.4, 3.4, .9), _luz("d6d0ff"))
    B[n] = {"rotation": [0, 0, "query.anim_time*430"]}
    for i, (x, y, z, t, cor) in enumerate(((.6, .3, 3.9, .9, "c6bcff"), (-.6, -.3, 5.8, .7, "a493f4"), (.3, -.5, 7.5, .5, "8066dc"))):
        o = m.osso(f"rastro_{i}", pivo=(x, y, z))
        m.cx(o, (x, y, z), (t, t, t * 1.4), _luz(cor))
        B[o] = _pisca(i, .35, 1000)
    return m.forma(_clipe(B))


def sombra():
    """olho violeta entre pálpebras de pedra negra, soltando fumaça"""
    m, B = Modelo(), {}
    n = m.osso("olho")
    pedra = _fosco("15161e", "342f4e")
    m.cx(n, (0, 0, 0), (6.4, 3.0, 3.0), _luz("8d45ee"))
    m.cx(n, (0, 0, -.3), (3.8, 3.8, 3.0), _luz("c58aff"))
    m.cx(n, (0, 0, -1.9), (.9, 3.0, .6), _fosco("0a0414", "0a0414"))
    m.cx(n, (-1.1, .7, -1.95), (.7, .7, .5), _luz("f0dcff"))
    for s in (-1, 1):
        m.cx(n, (0, s * 2.55, .1), (4.8, 1.4, 3.8), pedra)
        for l in (-1, 1):
            m.cx(n, (l * 3.1, s * 1.55, .2), (2.8, 1.2, 3.4), pedra, giro=(0, 0, -s * l * 36))
            m.cx(n, (l * 2.6, s * 3.6, 1.0), (.9, 1.8, 1.0), pedra, giro=(25 * s, 0, -s * l * 30))   # garras
    B[n] = {"rotation": [0, 0, "math.sin(query.anim_time*540)*8"]}
    for i, (x, y, z, t) in enumerate(((.6, .4, 4.0, 4.0), (-1.4, -.6, 7.0, 3.2), (1.2, 1.0, 9.8, 2.5), (-.4, -.8, 12.4, 1.8), (.6, .6, 14.6, 1.1))):
        o = m.osso(f"fumo_{i}", pivo=(x, y, z))
        m.cx(o, (x, y, z), (t, t, t), _fosco("0c0914", "221838"), giro=(30 * i, 45, 20 * i))
        B[o] = {"rotation": [f"query.anim_time*{300 + 40 * i}", 0, f"query.anim_time*{-260 + 30 * i}"], **_pisca(i, .2, 500)}
        v = m.osso(f"brasa_roxa_{i}", pivo=(x, y, z))
        m.cx(v, (-x * 1.6, -y * 1.6 + (1.8 if i % 2 else -1.8), z + 1.2), (.8, .8, 1.4), _luz("8d45ee"))
        B[v] = _pisca(i, .7, 1100)
    return m.forma(_clipe(B))
