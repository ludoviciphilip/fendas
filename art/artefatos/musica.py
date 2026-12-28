"""Caixinha da Última Valsa (art_caixinha_1, opção da esquerda): caixa de madeira cintada de ferro, tampa partida e solta, luz
azul dentro e uma bailarina de prata girando em cima. Golpe: as duas metades abrem no chão e a bailarina de luz dança entre aros."""
from pecas import *

MADEIRA, FERRO, LUZ = "4a3426", "8c939c", "bfe8ff"


def _tabua(f, u, v, W, H):
    """madeira em tábuas com cantoneiras e cinta de ferro nas bordas"""
    if u == 0 or u == W - 1 or v == 0 or (v == H - 1 and H > 2): return hexc(FERRO if (u + v) % 4 else "565c66")
    if f == "up": return hexc("1c1410")
    if f == "down": return hexc("2a1d15")
    return kit.tom(hexc(MADEIRA), -.3 if v % 3 == 2 else (.1 if (u * 3 + v) % 7 == 0 else 0))


def _bailarina(m, o, c, s, corpo, saia, borda):
    """de pé numa ponta, a outra perna dobrada, um braço erguido e o outro aberto"""
    c = np.array(c, float)
    p = lambda x, y, z, t, tinta, g=None: m.cx(o, c + np.array((x, y, z)) * s, tuple(np.array(t) * s), tinta, g)
    b = lambda a, q, t, tinta: m.barra(o, c + np.array(a) * s, c + np.array(q) * s, t * s, t * s, tinta, sobra=t * s * .4)
    b((0, -7, 0), (0, -.5, 0), .9, corpo)                          # perna de apoio, na ponta
    b((0, -.8, 0), (2.4, -3.0, 0), .9, corpo)
    b((2.4, -3.0, 0), (.6, -4.6, 0), .8, corpo)
    p(0, -.2, 0, (6.6, .7, 6.6), borda, None)
    p(0, -.1, 0, (6.6, .6, 6.6), borda, (0, 45, 0))
    p(0, .6, 0, (4.4, .9, 4.4), saia, (0, 22, 0))
    p(0, 2.2, 0, (1.9, 2.8, 1.4), corpo)
    p(0, 4.0, 0, (.7, .9, .7), corpo)
    p(0, 5.2, 0, (1.8, 1.8, 1.8), corpo)
    p(0, 6.4, 0, (1.0, .7, 1.0), borda)
    b((.8, 3.2, 0), (2.6, 4.6, 0), .6, corpo)                      # braço erguido
    b((2.6, 4.6, 0), (2.0, 7.6, 0), .55, corpo)
    b((-.8, 3.2, 0), (-3.0, 2.4, 0), .6, corpo)                    # braço aberto
    b((-3.0, 2.4, 0), (-4.4, 3.6, 0), .55, corpo)


def _caixa(m, o, c, larg, alto, prof):
    c = np.array(c, float)
    m.cx(o, c, (larg, alto, prof), _tabua)
    for x in (-1, 1):
        for z in (-1, 1):
            m.cx(o, c + (x * (larg / 2 - .7), -alto / 2 - .5, z * (prof / 2 - .7)), (1.2, 1.0, 1.2), fosco(FERRO))


def repouso():
    m = Modelo()
    m.osso("caixa")
    _caixa(m, "caixa", (0, -3.6, 0), 8.4, 4.2, 6.4)
    m.cx("caixa", (0, -1.1, 0), (3.0, .8, 3.0), luz("6fc8ff"))
    m.osso("tampa", "caixa", (-4.2, -1.5, 0))
    m.cx("tampa", (-6.0, 1.2, .6), (1.4, 5.2, 6.0), _tabua, giro=(0, 0, 28))
    m.cx("tampa", (-6.4, 1.3, .6), (.6, 3.6, 4.4), fosco("241a14"), giro=(0, 0, 28))
    m.osso("lasca", "caixa", (5, 1, 0))
    m.cx("lasca", (6.4, .2, -.4), (1.2, 3.6, 4.4), _tabua, giro=(0, 0, -38))
    for i, (x, y, z) in enumerate(((4.6, 2.8, 1.5), (-7.4, -4.0, -.5), (6.8, -3.6, .5), (3.4, 3.8, -1.6))):
        m.cx("lasca", (x, y, z), (.9, 1.2, .9), fosco(MADEIRA), giro=(20 * i, 30, 40 * i))
    m.osso("dama", pivo=(0, 4.6, 0))
    _bailarina(m, "dama", (0, 4.6, 0), .78, fosco("aab2bd", "e6ecf2", "6d7580"), fosco("9aa2ae"), luz("cfe6f8"))
    return m.forma(flutua({"caixa": sobe(.4), "dama": {"rotation": [0, "query.anim_time*90", 0], **sobe(.6, 90, 135)},
                           "lasca": sobe(.7, 200, 135), "tampa": {"rotation": [0, 0, "math.sin(query.anim_time*90)*5"]}}))


def _danca(m, B=None):
    """a bailarina grande de luz e os dois aros; devolve os ossos"""
    m.osso("danca", pivo=(0, 4, 0))
    _bailarina(m, "danca", (0, 19, 0), 2.5, brilho_borda("e8f8ff", "8fd0ff"), luz("cfeeff"), luz(LUZ))
    m.osso("aro_alto", pivo=(0, 25, 0))
    anel(m, "aro_alto", (0, 25, 0), 18, 16, 1.0, luz("9fdcff"), "h", falha=(3, 11))
    m.osso("aro_baixo", pivo=(0, 15, 0))
    anel(m, "aro_baixo", (0, 15, 0), 13, 12, .9, luz("cfeeff"), "h", falha=(7,))
    return "danca", "aro_alto", "aro_baixo"


def ataque():
    m = Modelo()
    B = {}
    for i, l in enumerate((-1, 1)):
        o = m.osso(f"meia_{i}", pivo=(l * 14, 3, 0))
        _caixa(m, o, (l * 14, 4.0, 0), 11, 6, 9)
        m.cx(o, (l * 20.5, 10.5, .5), (1.8, 8.5, 9), _tabua, giro=(0, 0, -l * 30))
        m.cx(o, (l * 12, 7.3, 0), (3, .8, 3), luz("6fc8ff"))
        B[o] = {"position": k(((0, (-l * 10, 0, 0)), (.3, (l * 1, 0, 0)), (.45, (l * 2, 0, 0)), (.9, (l * 2, 0, 0)))), "scale": e(((0, .5), (.15, 1), (.75, 1), (.9, 0)))}
    danca, a1, a2 = _danca(m)
    B[danca] = {"scale": brota(.1), "rotation": k(((0, giro(0, -300, 0)), (.45, giro(0, 0, 0)), (.9, giro(0, 260, 0)))), "position": k(((0, (0, -6, 0)), (.45, (0, 3, 0)), (.9, (0, 6, 0))))}
    B[a1] = {"scale": k(((0, (0, 1, 0)), (.25, (.3, 1, .3)), (.45, (1.1, 1, 1.1)), (.75, (1.3, 1, 1.3)), (.9, (0, 1, 0)))), "rotation": k(((0, giro(8, 0, 0)), (.45, giro(-6, 120, 5)), (.9, giro(7, 260, -5))))}
    B[a2] = {"scale": k(((0, (0, 1, 0)), (.2, (0, 1, 0)), (.45, (1.0, 1, 1.0)), (.75, (1.4, 1, 1.4)), (.9, (0, 1, 0)))), "rotation": k(((0, giro(-7, 0, 0)), (.45, giro(6, -110, -4)), (.9, giro(-6, -240, 4))))}
    for i in range(12):
        a = i * math.tau / 12
        p = (21 * math.cos(a), 12 + (i * 5) % 22, 21 * math.sin(a))
        o = m.osso(f"nota_{i}", pivo=p)
        m.cx(o, p, (2.0, 1.6, .8), luz(("e8f8ff", "8fd0ff", "ffe9a8")[i % 3]))
        m.cx(o, (p[0] + .7, p[1] + 2.0, p[2]), (.6, 3.4, .6), luz("cfeeff"))
        B[o] = {"position": k(((0, (-p[0] * .7, -6, -p[2] * .7)), (.45, (0, 0, 0)), (.9, (p[0] * .2, 8, p[2] * .2)))), "scale": e(((0, 0), (.3, 0), (.45, 1.2), (.75, 1), (.9, 0)))}
    return m.forma(ataca(B))


def dancarina():
    """o golpe forte: a mesma dança, em volta, pelo tempo que a entidade durar (laço)"""
    m = Modelo()
    danca, a1, a2 = _danca(m)
    return m.forma({"danca": {"loop": True, "animation_length": 4.0, "bones": {
        danca: {"rotation": [0, "query.anim_time*180", 0], "position": [0, "math.abs(math.sin(query.anim_time*180))*3", 0]},
        a1: {"rotation": ["math.sin(query.anim_time*90)*8", "query.anim_time*90", 0]},
        a2: {"rotation": ["math.cos(query.anim_time*90)*8", "query.anim_time*-90", 0]}}}})


def tiro():
    """colcheia de luz girando, com duas notinhas atrás"""
    m = Modelo()
    B = {}
    for i, (x, y, z, s) in enumerate(((0, 0, 0, 1.25), (2.6, -1.2, 7, .75), (-2.4, 1.6, 12, .55))):
        o = m.osso(f"nota_{i}", pivo=(x, y, z))
        for dx in (-2.0, 2.0):
            m.cx(o, (x + dx * s, y - 2.4 * s, z), (2.8 * s, 2.2 * s, 2.0 * s), luz("e8f8ff" if i == 0 else "8fd0ff"), giro=(0, 0, 20))
            m.cx(o, (x + (dx + 1.1) * s, y + .4 * s, z), (.7 * s, 5.6 * s, .8 * s), luz("cfeeff"))
        m.cx(o, (x + 1.1 * s, y + 3.4 * s, z), (4.8 * s, 1.1 * s, .9 * s), luz("8fd0ff"))
        B[o] = {"rotation": [0, 0, f"math.sin(query.anim_time*{540 + i * 90})*22"]}
    return m.forma(voa(B))
