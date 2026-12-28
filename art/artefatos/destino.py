"""Cinco Sinas (art_baralho_1, opção da esquerda): maço de cinco cartas gastas amarrado com uma tira de pano. Golpe: as cinco
abrem em leque, cada uma de uma cor (fogo, gelo, sol, noite, vida), e cada uma deixa o seu rastro."""
from pecas import *

#        carta    estrela   rastro
CORES = (("5a2618", "ff5a1f", "e8361a"), ("3a5c80", "bfefff", "4fc4ff"), ("4a3c22", "ffd83a", "ffe04a"),
         ("33204a", "c87aff", "9a3ae0"), ("1f4a30", "7aff9a", "25c065"))
MACO = "3d3020"


def _carta(base, estrela_):
    """verso gasto: borda de couro claro, moldura fina e uma estrela de oito pontas no meio"""
    a, s = hexc(base), hexc(estrela_)

    def p(f, u, v, W, H):
        if f not in ("north", "south"): return hexc("7a6644" if (u if f in ("up", "down") else v) % 4 == 1 else "2c2218")
        if u in (0, W - 1) or v in (0, H - 1): return hexc("6a5636")
        if u in (2, W - 3) or v in (2, H - 3): return kit.tom(a, .25)
        dx, dy = abs(u - (W - 1) / 2), abs(v - (H - 1) / 2)
        r = min(W, H) * .32
        if (dx < .8 and dy < r * 1.3) or (dy < .8 and dx < r) or (abs(dx - dy) < .8 and dx < r * .55): return (s, True)
        return kit.tom(a, -.14) if (u * 3 + v * 5) % 13 == 0 else a
    return p


def _pano(f, u, v, W, H):
    return hexc("8f887a" if (u + v) % 4 else "6d675b")


def repouso():
    m = Modelo()
    m.osso("maco", giro=(-52, 0, -16))
    for i in range(5):
        o = m.osso(f"carta_{i}", "maco")
        m.cx(o, ((i % 3 - 1) * .35, (i % 2) * .25, -2.6 + i * 1.3), (7.4, 10.4, .95), _carta(MACO, "d8b450" if i in (0, 4) else "8a744a"), giro=(0, 0, (i % 3 - 1) * 2.5))
    m.osso("tira", "maco")
    for z in (-3.5, 3.3):
        m.cx("tira", (.2, .4, z), (8.6, 1.7, .5), _pano, giro=(0, 0, 14))
    for x in (-4.1, 4.3):
        m.cx("tira", (x, .4 - x * .25, 0), (.6, 1.7, 7.2), _pano, giro=(0, 0, 14))
    for z in (-4.0, 4.0):
        for t in ((2.4, .7), (.7, 2.4)):
            m.cx("carta_0", (-.8, -2.0, z * .99), (t[0], t[1], .3), luz("ffd87a"))
    m.barra("tira", (4.2, -.8, 3.4), (5.4, -5.0, 3.8), 1.3, .4, _pano)
    m.barra("tira", (5.4, -5.0, 3.8), (4.8, -8.0, 3.6), .9, .4, _pano, sobra=.4)
    B = {"maco": {**sobe(.45), "rotation": [0, "math.sin(query.anim_time*45)*16", 0]}, "tira": sobe(.25, 140, 135)}
    for i in range(5):
        B[f"carta_{i}"] = {"position": [f"math.sin(query.anim_time*135+{i * 72})*{.15 * (i - 2)}", 0, 0]}
    return m.forma(flutua(B))


def ataque():
    m = Modelo()
    B = {}
    for i, (base, est, rastro) in enumerate(CORES):
        a = math.radians((i - 2) * 30)
        d = np.array((math.sin(a), math.cos(a), 0))
        base_ = np.array((0.0, 6.0, 0.0))
        c = base_ + d * 24
        o = m.osso(f"carta_{i}", pivo=base_)
        m.cx(o, c + (0, 0, (i - 2) * .25), (10.4, 14.6, 1.0), _carta(base, est), giro=(0, 0, -math.degrees(a)))
        t = m.osso(f"rastro_{i}", pivo=base_)
        m.barra(t, base_ + d * 1, base_ + d * 16, 3.2, .7, luz(rastro))
        m.barra(t, base_ + d * 5, base_ + d * 16.4, 1.2, .9, luz(est))
        lado = np.array((d[1], -d[0], 0))
        for j, l in enumerate((-1, 1, -1)):
            m.cx(t, base_ + d * (4 + j * 5) + lado * l * 2.8, (1.0, 1.6, .7), luz(rastro))
        for j in range(3):
            m.cx(t, base_ + d * (33.5 + j * 2.4) + lado * (j - 1) * 2.2, (1.3 - j * .25,) * 3, luz((est, rastro, est)[j]))
        fecha = (0, 0, math.degrees(a) * .9)          # no começo todas empilhadas em pé
        B[o] = {"rotation": k(((0, giro(*fecha)), (.18, giro(*fecha)), (.45, giro(0, 0, 0)), (.9, giro(0, 0, -math.degrees(a) * .12)))),
                "scale": e(((0, .5), (.2, .8), (.45, 1.1), (.55, 1), (.75, 1), (.9, 0)))}
        B[t] = {"rotation": B[o]["rotation"], "scale": k(((0, (0, 0, 0)), (.25, (.3, .2, 1)), (.45, (1.1, 1.05, 1)), (.65, (1, 1, 1)), (.9, (0, 1.2, 1))))}
    return m.forma(ataca(B))


def _tiro(i):
    base, est, rastro = CORES[i]

    def faz():
        m = Modelo()
        m.osso("carta")
        m.cx("carta", (0, 0, -2), (6.6, .8, 9.0), lambda f, u, v, W, H: _carta(base, est)({"up": "north", "down": "south"}.get(f, "east"), u, v, W, H))
        B = {"carta": {"rotation": [0, "query.anim_time*900", 0]}}
        for j in range(5):
            o = m.osso(f"rastro_{j}", pivo=(0, 0, 4 + j * 2.6))
            m.cx(o, (math.sin(j * 2.4) * 1.2, math.cos(j * 2.4) * 1.2, 4 + j * 2.6), (2.4 - j * .38, 2.4 - j * .38, 2.8), luz((rastro, est)[j % 2]), giro=(0, 0, 45))
            B[o] = {"rotation": [0, 0, f"query.anim_time*{300 + 90 * j}"]}
        return m.forma(voa(B))
    return faz


tiro_0, tiro_1, tiro_2, tiro_3, tiro_4 = (_tiro(i) for i in range(5))
