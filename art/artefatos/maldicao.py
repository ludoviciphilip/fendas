"""Boneco das Mágoas (art_boneco_1, opção da esquerda): boneco de pano azul-ardósia remendado, olhos de botão e cinco alfinetes
de prata em volta. Golpe: o boneco solto no meio e nove alfinetes verdes em leque, apontados para ele."""
from pecas import *

PANO, REMENDO = "3d3d5a", "6e685c"


def _pano(f, u, v, W, H):
    a = hexc(PANO)
    if f == "up": return kit.tom(a, .2)
    if f == "down": return kit.tom(a, -.3)
    if (u // 3 + v // 3) % 3 == 1: a = hexc(REMENDO)
    elif (u // 4 + 2 * (v // 2)) % 5 == 0: a = hexc("2c2c46")
    if (u % 3 == 0 and v % 2 == 0) and (u // 3 + v // 3) % 3 == 1: return hexc("1d1a20")
    return a


def _boneco(m, o, c, s):
    c = np.array(c, float)
    p = lambda x, y, z, t, tinta, giro=None: m.cx(o, c + np.array((x, y, z)) * s, tuple(np.array(t) * s), tinta, giro)
    p(0, 4.2, 0, (6.4, 5.8, 5.0), _pano)                       # cabeça
    p(0, -1.0, 0, (4.4, 4.8, 3.2), _pano)                      # tronco
    for l in (-1, 1):
        p(l * 3.2, -.6, 0, (1.9, 4.6, 1.9), _pano, (0, 0, l * 38))
        p(l * 1.6, -5.0, -.8, (2.0, 4.2, 2.0), _pano, (38, 0, l * 14))
        p(l * 2.1, -6.6, -2.2, (2.1, 1.6, 2.4), fosco("2c2c46"))
    for z in (-2.65, 2.65):                                    # olhos de botão (um azul, um escuro) e a boca costurada
        p(-1.5, 4.6, z, (1.9, 1.9, .5), brilho_borda("4f78c8", "17131a"))
        p(1.6, 4.4, z, (1.5, 1.5, .5), fosco("191418", "3a3036"))
        p(0, 2.3, z, (3.2, .5, .4), fosco("17131a"))
        if s > 1:
            for x in (-1.2, 0, 1.2): p(x, 2.3, z, (.4, 1.3, .5), fosco("17131a"))


def _alfinete(m, o, ponta, cabeca, haste, topo, miolo, g=1.0):
    ponta, cabeca = np.array(ponta, float), np.array(cabeca, float)
    d = (cabeca - ponta) / np.linalg.norm(cabeca - ponta)
    m.barra(o, ponta, cabeca, .9 * g, .9 * g, haste)
    m.cx(o, cabeca, (2.6 * g, 2.6 * g, 1.8 * g), topo, giro=(0, 0, math.degrees(math.atan2(-d[0], d[1]))))
    m.cx(o, cabeca, (1.0 * g, 1.0 * g, 2.1 * g), miolo, giro=(0, 0, math.degrees(math.atan2(-d[0], d[1]))))


def repouso():
    m = Modelo()
    m.osso("corpo")
    _boneco(m, "corpo", (0, -.5, 0), .86)
    prata, escuro = fosco("aeb4ba", "e4e8ec", "6a7076"), fosco("2a2c30")
    B = {"corpo": {**sobe(.4), "rotation": [0, 0, "math.sin(query.anim_time*45)*6"]}}
    for i, a in enumerate((165, 130, 75, 30, -25)):
        o = m.osso(f"pino_{i}", pivo=(0, 0, 0))
        r = math.radians(a)
        fora = np.array((math.cos(r), math.sin(r), 0))
        _alfinete(m, o, fora * 6.6, fora * 10.6, prata, prata, escuro, .8)
        B[o] = {"position": [f"math.sin(query.anim_time*135+{i * 70})*{round(float(fora[0]) * .6, 3)}", f"math.sin(query.anim_time*135+{i * 70})*{round(float(fora[1]) * .6, 3)}", 0]}
    return m.forma(flutua(B))


def ataque():
    m = Modelo()
    m.osso("boneco", pivo=(0, 18, 0))
    _boneco(m, "boneco", (0, 18, 0), 1.45)
    verde, topo, miolo = luz("35c94a"), brilho_borda("8dff8d", "1f9a35"), luz("eaffe6")
    B = {"boneco": {"scale": brota(), "rotation": k(((0, giro(0, 0, 0)), (.4, giro(0, 0, 0)), (.45, giro(14, 0, -16)), (.55, giro(-8, 0, 12)), (.7, giro(3, 0, -5)), (.9, giro(0, 0, 0))))}}
    for i, a in enumerate((200, 172, 144, 116, 90, 64, 36, 8, -20)):
        r = math.radians(a)
        fora = np.array((math.cos(r), math.sin(r), 0))
        c = np.array((0.0, 18.0, 0.0))
        o = m.osso(f"agulha_{i}", pivo=c)
        _alfinete(m, o, c + fora * 9, c + fora * 25, verde, topo, miolo, 1.55)
        d = lambda q: tuple(fora * q)
        B[o] = {"position": k(((0, d(14)), (.25, d(12)), (.36, d(9)), (.45, d(-3)), (.6, d(-2)), (.9, d(6)))), "scale": e(((0, 0), (.1 + i * .02, 0), (.2 + i * .02, 1), (.75, 1), (.9, 0)))}
    for i in range(18):
        a, r = i * 2.39, 12 + (i * 5) % 18
        p = (r * math.cos(a), 18 + r * math.sin(a) * .9, (i % 5 - 2) * 2.0)
        o = m.osso(f"cubo_{i}", pivo=p)
        m.cx(o, p, (1.2 + .5 * (i % 3),) * 3, luz(("8dff8d", "35c94a", "c8ffc0")[i % 3]))
        B[o] = {"position": k(((0, (-p[0] * .6, (18 - p[1]) * .6, 0)), (.45, (0, 0, 0)), (.9, (p[0] * .3, (p[1] - 18) * .3 - 2, 0)))), "scale": e(((0, 0), (.3, 0), (.45, 1.3), (.75, .8), (.9, 0)))}
    return m.forma(ataca(B))


def tiro():
    """um alfinete verde que voa de ponta, com fio e faíscas"""
    m = Modelo()
    m.osso("alfinete")
    _alfinete(m, "alfinete", (0, 0, -8), (0, 0, 2), luz("35c94a"), brilho_borda("8dff8d", "1f9a35"), luz("eaffe6"), 1.2)
    m.barra("alfinete", (-1.6, 0, -1), (1.6, 0, -1), .6, .6, luz("1f9a35"))
    B = {"alfinete": {"rotation": [0, 0, "query.anim_time*420"]}}
    for i in range(5):
        o = m.osso(f"fio_{i}", pivo=(0, 0, 5 + i * 2.6))
        m.cx(o, (math.sin(i * 2.1) * 1.6, math.cos(i * 2.1) * 1.6, 4.5 + i * 2.6), (1.5 - i * .2,) * 3, luz(("c8ffc0", "35c94a")[i % 2]))
        B[o] = {"rotation": [0, 0, f"query.anim_time*{300 + 80 * i}"]}
    return m.forma(voa(B))
