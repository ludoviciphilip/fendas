"""Hora Que Faltou (art_ampulheta_1, opção da esquerda): ampulheta de ouro velho tombada, colunas quebradas, vidro claro,
areia nas duas bolhas e grãos subindo. Golpe: a armação se parte em cacos que rodeiam um disco de areia em anéis."""
from pecas import *

OURO = ("b98d2b", "e8c255", "7a5a1c")
AREIA = "e0a94a"


def _vidro(f, u, v, W, H):
    """vidro em caixilho: só as quinas e um reflexo; o resto é vazio e a areia aparece"""
    if f in ("up", "down"): return None
    if u in (0, W - 1): return hexc("a9c6d8")
    if u == 2 and v % 4 != 3: return (hexc("e8f6ff"), True)
    return None


def _ampulheta(m, o, k_=1.0):
    ouro = fosco(*OURO)
    for s in (1, -1):
        m.cx(o, (0, s * 6.4 * k_, 0), (7.6 * k_, 1.3 * k_, 7.6 * k_), ouro)
        m.cx(o, (0, s * 6.4 * k_, 0), (7.6 * k_, 1.1 * k_, 7.6 * k_), ouro, giro=(0, 45, 0))
        m.cx(o, (0, s * 7.4 * k_, 0), (4.4 * k_, .8 * k_, 4.4 * k_), ouro)
        m.cx(o, (0, s * 3.9 * k_, 0), (5.0 * k_, 3.6 * k_, 5.0 * k_), _vidro)
        m.cx(o, (0, s * 1.6 * k_, 0), (3.0 * k_, 1.2 * k_, 3.0 * k_), _vidro)
    m.cx(o, (0, 0, 0), (1.3 * k_, 2.0 * k_, 1.3 * k_), luz(AREIA))
    # areia: monte em cima (afunilando) e em baixo (cone)
    m.cx(o, (0, 3.2 * k_, 0), (3.8 * k_, 1.4 * k_, 3.8 * k_), luz(AREIA))
    m.cx(o, (0, 2.0 * k_, 0), (2.2 * k_, 1.1 * k_, 2.2 * k_), luz("c98c34"))
    m.cx(o, (0, -5.0 * k_, 0), (4.2 * k_, 1.6 * k_, 4.2 * k_), luz(AREIA))
    m.cx(o, (0, -3.7 * k_, 0), (2.4 * k_, 1.2 * k_, 2.4 * k_), luz("f2c468"))
    # colunas partidas: cada uma em dois tocos com um vão
    for i, (x, z) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        a, b = ((3.6, 4.6), (4.8, 3.2), (2.8, 5.2), (4.4, 4.0))[i]
        m.cx(o, (x * 3.2 * k_, (6 - a / 2) * k_, z * 3.2 * k_), (.9 * k_, a * k_, .9 * k_), ouro)
        m.cx(o, (x * 3.2 * k_, (-6 + b / 2) * k_, z * 3.2 * k_), (.9 * k_, b * k_, .9 * k_), ouro)


def repouso():
    m = Modelo()
    m.osso("corpo", giro=(8, 0, -18))
    _ampulheta(m, "corpo")
    m.osso("graos")
    for i, (x, y, t) in enumerate(((1.6, 9.0, 1.0), (3.2, 10.4, .8), (2.4, 12.0, 1.0), (4.4, 12.6, .9), (1.2, 11.0, .7), (-4.6, .6, .8), (4.8, -2.4, .7))):
        m.cx("graos", (x, y, (i % 3 - 1) * 1.2), (t, t, t), luz(("e8c255", AREIA, "f7dc8c")[i % 3]))
    return m.forma(flutua({"corpo": sobe(.4), "graos": {**sobe(.7, 120, 135), "rotation": [0, "math.sin(query.anim_time*45)*14", 0]}}))


def _aneis(f, q):
    """anéis de areia pelo raio: miolo dourado vivo, faixas laranja e borda de grãos"""
    r = math.hypot(q[0], q[2])
    a = math.atan2(q[2], q[0])
    if r > 22 and (int(a * 14) + int(r)) % 3 == 0: return None
    if f not in ("up", "down"): return (hexc("d88a2a"), True)
    faixas = (("ffd75a", 4), ("fff1ae", 5.6), ("f7b733", 9), ("ffe27a", 11), ("f29a22", 15), ("ffc54a", 17), ("e8801c", 20), ("f7b04a", 30))
    for cor, ate in faixas:
        if r < ate: return (kit.tom(hexc(cor), -.12 if (int(r * 1.7) + int(a * 9)) % 7 == 0 else 0), True)
    return None


def ataque():
    m = Modelo()
    m.osso("disco")
    for i, lado in enumerate((44.0, 33.0, 22.0, 11.0)):
        y = 1.0 + i * .7
        for g in (0, 45):
            m.cx("disco", (0, y + (g > 0) * .2, 0), (lado * (.83 if g else .83), .5, lado * (.83 if g else .83)), _aneis, giro=(0, g + 22.5, 0))
            m.mundo(_aneis)
    ouro = fosco(*OURO)
    cacos = []
    for i in range(8):
        a = i * math.tau / 8 + .3
        o = m.osso(f"caco_{i}", pivo=(0, 8, 0))
        c = np.array((26 * math.cos(a), 6 + 5 * (i % 3), 26 * math.sin(a)))
        t = (7, 3, 4) if i % 2 else (4, 8, 3)
        m.cx(o, c, t, ouro, giro=(12 * (i % 3), -math.degrees(a) + 90, 25 * (i % 4 - 1.5)))
        m.cx(o, c + (0, t[1] / 2 + 1, 0), (1.6, 2.6, 1.6), ouro, giro=(0, -math.degrees(a), 30))
        cacos.append(o)
    graos = []
    for i in range(22):
        a, r = i * 2.4, 5 + (i * 7) % 20
        o = m.osso(f"grao_{i}", pivo=(r * math.cos(a), 4, r * math.sin(a)))
        m.cx(o, (r * math.cos(a), 4 + (i % 5) * 2.6, r * math.sin(a)), (1.2 + .4 * (i % 3),) * 3, luz(("ffd75a", "f7b733", "fff1ae", "e8801c")[i % 4]))
        graos.append(o)
    B = {"disco": {"scale": k(((0, (.1, 1, .1)), (.15, (.35, 1, .35)), (.45, (1.05, 1, 1.05)), (.6, (1.15, 1, 1.15)), (.75, (1.1, 1, 1.1)), (.9, (0, 1, 0)))),
                   "rotation": k(((0, giro(0, 0, 0)), (.45, giro(0, 110, 0)), (.9, giro(0, 190, 0))))}}
    for i, o in enumerate(cacos):
        B[o] = {"scale": e(((0, .2), (.3, .9), (.45, 1.1), (.75, .9), (.9, 0))),
                "rotation": k(((0, giro(0, 0, 0)), (.45, giro(0, 55, 0)), (.9, giro(0, 110, 0)))),
                "position": k(((0, (0, 2, 0)), (.45, (0, 3 + i % 3, 0)), (.9, (0, 10 + i % 4 * 2, 0))))}
    for i, o in enumerate(graos):
        B[o] = {"position": k(((0, (0, 0, 0)), (.45, (0, 4 + i % 4 * 3, 0)), (.9, (0, 14 + i % 5 * 3, 0)))), "scale": e(((0, 0), (.2 + (i % 4) * .05, 1), (.7, 1), (.9, 0)))}
    return m.forma(ataca(B))


def tiro():
    """punhado de areia: miolo claro e grãos em cauda, com um anelzinho girando"""
    m = Modelo()
    m.osso("bola")
    m.cx("bola", (0, 0, 0), (4, 4, 4), luz("f7b733"))
    m.cx("bola", (0, 0, 0), (3.2, 3.2, 5.2), luz("ffe27a"), giro=(0, 0, 45))
    m.osso("aro")
    anel(m, "aro", (0, 0, 0), 4.6, 8, .8, luz("fff1ae"), "f")
    B = {"bola": {"rotation": [0, 0, "query.anim_time*360"]}, "aro": {"rotation": [0, 0, "query.anim_time*-500"]}}
    for i in range(6):
        o = m.osso(f"cauda_{i}", pivo=(0, 0, 5 + i * 2.2))
        m.cx(o, ((i % 2 * 2 - 1) * 1.2, (i % 3 - 1) * 1.1, 4.5 + i * 2.2), (1.9 - i * .22,) * 3, luz(("e8c255", "e8801c", "c98c34")[i % 3]))
        B[o] = {"rotation": [0, 0, f"query.anim_time*{420 + i * 60}"]}
    return m.forma(voa(B))
