"""Lanterna da Alma Só (art_lanterna_1, opção da esquerda): lanterna de ferro enferrujado aberta, armações soltas e uma chama
azul-clara de rosto triste. Golpe: a lanterna se desfaz no chão e a alma se ergue como um fantasma encapuzado de braços abertos."""
from pecas import *

FERRO = ("3f3a3a", "66575a", "221d1f")
CHAMA, FANTASMA, ROSTO = "8ff0ee", "a6f2ec", "10343a"


def _ferrugem(f, u, v, W, H):
    base = fosco(*FERRO)(f, u, v, W, H)
    return hexc("7a4a36") if (u * 7 + v * 11) % 17 == 0 else base


def _chama(m, o, c, s):
    """gota de fogo com dois olhos e a boca caída, dos dois lados"""
    c = np.array(c, float)
    p = lambda x, y, z, t, tinta, g=None: m.cx(o, c + np.array((x, y, z)) * s, tuple(np.array(t) * s), tinta, g)
    p(0, 0, 0, (4.6, 3.8, 3.4), brilho_borda("dffffb", CHAMA))
    p(0, 2.5, 0, (3.0, 1.8, 2.4), luz(CHAMA))
    p(.4, 4.0, 0, (1.6, 1.6, 1.4), luz("5fd8dc"))
    p(.9, 5.2, 0, (.8, 1.2, .8), luz("3fb8c4"))
    p(0, -2.3, 0, (3.0, .9, 2.4), luz("5fd8dc"))
    for z in (-1.85, 1.85):
        for l in (-1, 1):
            p(l * 1.0, .4, z, (.9, 1.1, .4), fosco(ROSTO))
        p(0, -.9, z, (1.3, .5, .4), fosco(ROSTO))
        p(-.8, -1.3, z, (.5, .6, .4), fosco(ROSTO))
        p(.8, -1.3, z, (.5, .6, .4), fosco(ROSTO))


def _base(m, o, c, s):
    c = np.array(c, float)
    m.cx(o, c, (9.0 * s, 1.4 * s, 9.0 * s), _ferrugem)
    m.cx(o, c + (0, -1.3 * s, 0), (6.0 * s, 1.2 * s, 6.0 * s), _ferrugem)
    m.cx(o, c + (0, .9 * s, 0), (6.4 * s, .6 * s, 6.4 * s), luz("2f7c80"))


def _topo(m, o, c, s):
    c = np.array(c, float)
    m.cx(o, c, (9.0 * s, 1.2 * s, 9.0 * s), _ferrugem)
    m.cx(o, c + (0, 1.3 * s, 0), (6.6 * s, 1.4 * s, 6.6 * s), _ferrugem)
    m.cx(o, c + (0, 2.6 * s, 0), (3.6 * s, 1.2 * s, 3.6 * s), _ferrugem)
    anel(m, o, c + (0, 4.8 * s, 0), 1.7 * s, 6, .8 * s, _ferrugem, "f")


def _armacao(m, o, c, s, g):
    c = np.array(c, float)
    for x, y, w, h in ((0, 4.2, 3.2, 1.0), (0, -4.2, 3.2, 1.0), (1.2, 0, 1.0, 8.0)):
        m.cx(o, c + np.array((x, y, 0)) * s, (w * s, h * s, 1.0 * s), _ferrugem, giro=g, pivo=list(c))


def repouso():
    m = Modelo()
    m.osso("base")
    _base(m, "base", (0, -5.0, 0), .85)
    m.osso("topo")
    _topo(m, "topo", (0, 5.4, 0), .85)
    m.osso("lados")
    _armacao(m, "lados", (-5.4, .2, 1.0), .95, (0, 180, 6))
    _armacao(m, "lados", (5.6, .0, 0), .95, (0, 0, -8))
    m.cx("lados", (.4, .2, 5.2), (1.0, 6.8, 1.0), _ferrugem)
    m.osso("chama")
    _chama(m, "chama", (0, -.8, 0), .95)
    return m.forma(flutua({"base": sobe(.3), "topo": sobe(.55, 70, 135), "lados": {**sobe(.45, 190), "rotation": [0, "math.sin(query.anim_time*45)*10", 0]},
                           "chama": {**sobe(.6, 0, 180), "scale": ["1+math.sin(query.anim_time*360)*0.07", "1+math.sin(query.anim_time*405)*0.1", 1]}}))


def _fantasma(m):
    """capuz, rosto escuro com dois olhos, manto que alarga e esfiapa e as mãos abertas; os dois lados têm rosto"""
    m.osso("fantasma", pivo=(0, 10, 0))
    o = "fantasma"
    corpo, claro = brilho_borda(FANTASMA, "5fd0d0"), luz("d8fffa")
    m.cx(o, (0, 33, 0), (11, 10, 10), corpo)
    m.cx(o, (0, 38.6, 0), (7, 2.4, 8), claro)
    m.cx(o, (2.4, 40.4, 0), (3, 2.0, 5), corpo, giro=(0, 0, -20))
    m.cx(o, (0, 24.5, 0), (13, 8, 8), corpo)
    m.cx(o, (0, 17.5, 0), (11, 7, 7), brilho_borda("7fe4e0", "46b8bc"))
    for i, x in enumerate((-4.6, -1.6, 1.6, 4.6)):
        h = (7, 10, 6, 8)[i]
        m.cx(o, (x, 14.5 - h / 2, (i % 2 - .5) * 2), (2.4, h, 2.6), luz(("62d0d2", "7fe4e0")[i % 2]))
        m.cx(o, (x + .5, 13.2 - h, (i % 2 - .5) * 2), (1.0, 2.6, 1.4), luz("3fb0b8"))
    for z in (-5.2, 5.2):
        m.cx(o, (0, 31.6, z), (6.4, 7.4, .6), fosco(ROSTO, ROSTO, ROSTO))
        for l in (-1, 1):
            m.cx(o, (l * 1.6, 32.8, z * 1.08), (1.5, 2.0, .5), luz("e8fffc"))
        m.cx(o, (0, 27.2, z * .88), (2.0, 3.0, .6), fosco(ROSTO, ROSTO, ROSTO))
    for l in (-1, 1):
        a = m.osso(f"braco_{'e' if l < 0 else 'd'}", "fantasma", (l * 6, 27, 0))
        m.barra(a, (l * 5.6, 27.6, 0), (l * 13, 22.6, 0), 4.4, 4.0, corpo, sobra=1.4)
        m.barra(a, (l * 13, 22.6, 0), (l * 17.4, 25.4, 0), 3.0, 2.8, corpo, sobra=1.0)
        for dx, dy in ((2.6, .2), (1.8, 2.0), (.2, 2.6)):
            m.barra(a, (l * 18, 26, 0), (l * (18 + dx), 26 + dy, 0), .9, .9, claro)
        m.cx(a, (l * 9.6, 20.8, 0), (2.2, 5.0, 2.4), luz("62d0d2"))
    return "fantasma", "braco_e", "braco_d"


def ataque():
    m = Modelo()
    B = {}
    m.osso("base")
    _base(m, "base", (0, 2.6, 0), 1.6)
    _chama(m, "base", (0, 9.0, 0), 1.25)
    B["base"] = {"scale": brota(0, .3, .9, .9)}
    for i in range(6):
        a = i * math.tau / 6 + .35
        o = m.osso(f"caco_{i}", pivo=(0, 4, 0))
        p = (18 * math.cos(a), 4 + (i % 3) * 3, 18 * math.sin(a))
        if i % 3 == 0:
            _topo(m, o, p, .7)
        else:
            _armacao(m, o, p, 1.3, (20 if i % 2 else -15, -math.degrees(a), 35 * (i % 3 - 1)))
        B[o] = {"position": k(((0, (-p[0] * .8, 4, -p[2] * .8)), (.45, (0, 0, 0)), (.9, (p[0] * .3, 6, p[2] * .3)))), "scale": e(((0, 0), (.15, 1), (.75, 1), (.9, 0)))}
    f, be, bd = _fantasma(m)
    B[f] = {"scale": brota(.12, .45), "position": k(((0, (0, -14, 0)), (.45, (0, 4, 0)), (.65, (0, 6, 0)), (.9, (0, 12, 0))))}
    B[be] = {"rotation": k(((0, giro(0, 0, -50)), (.3, giro(0, 0, -30)), (.45, giro(0, 0, 18)), (.9, giro(0, 0, 6))))}
    B[bd] = {"rotation": k(((0, giro(0, 0, 50)), (.3, giro(0, 0, 30)), (.45, giro(0, 0, -18)), (.9, giro(0, 0, -6))))}
    return m.forma(ataca(B))


def cacador():
    """o fantasma solto do golpe forte: só ele, em laço, balançando os braços enquanto o script o leva"""
    m = Modelo()
    f, be, bd = _fantasma(m)
    return m.forma({"caca": {"loop": True, "animation_length": 4.0, "bones": {
        f: {"position": [0, "math.sin(query.anim_time*180)*2.5", 0], "rotation": ["8+math.sin(query.anim_time*360)*5", 0, "math.sin(query.anim_time*90)*4"]},
        be: {"rotation": [0, 0, "math.sin(query.anim_time*360)*22"]}, bd: {"rotation": [0, 0, "math.sin(query.anim_time*360)*-22"]}}}})


def tiro():
    """a alma: a chama triste com cauda"""
    m = Modelo()
    m.osso("alma")
    _chama(m, "alma", (0, 0, 0), 1.1)
    B = {"alma": {"rotation": [0, "math.sin(query.anim_time*360)*20", "math.sin(query.anim_time*540)*10"]}}
    for i in range(5):
        o = m.osso(f"cauda_{i}", pivo=(0, 0, 4 + i * 2.8))
        m.cx(o, (math.sin(i * 1.9) * 1.3, -.6 - i * .2, 4 + i * 2.8), (2.6 - i * .42, 2.4 - i * .4, 3.0), luz(("8ff0ee", "5fd8dc", "3fb0b8")[i % 3]))
        B[o] = {"position": [f"math.sin(query.anim_time*720+{i * 90})*0.9", 0, 0]}
    return m.forma(voa(B))
