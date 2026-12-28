"""Botão da Primeira Manhã (art_semente_1, opção da DIREITA): botão de pétalas rosadas, miolo vermelho, preso numa gaiola de
raízes escuras. Golpe: a flor se abre em dez pétalas, as raízes se espalham pelo chão e sobe uma coluna de sementes de luz."""
from pecas import *

RAIZ_ = ("3c3a24", "57552f", "23220f")


def _petala(f, u, v, W, H):
    """rosa que clareia para a ponta, pé esverdeado e um filete"""
    t = v / max(H - 1, 1)
    cor = "f8d3d0" if t < .3 else "f0b4ba" if t < .62 else "d8b4a0" if t < .8 else "a9b882"
    c = hexc(cor)
    if u in (0, W - 1) and W > 2: return kit.tom(c, -.22)
    if u == W // 2 and v > H * .25: return kit.tom(c, -.12)
    return (c, True) if t < .15 else c


def _botao(f, u, v, W, H):
    t = v / max(H - 1, 1)
    c = hexc("c2574a" if t < .25 else "e09a86" if t < .5 else "edbca2" if t < .85 else "a9a070")
    return kit.tom(c, -.25) if (u in (0, W - 1) and W > 2) or f == "down" else c


def repouso():
    m = Modelo()
    m.osso("botao")
    m.cx("botao", (0, -.6, 0), (6.0, 6.4, 6.0), _botao)
    m.cx("botao", (0, -.8, 0), (6.4, 5.6, 4.4), _botao, giro=(0, 45, 0))
    m.cx("botao", (0, 3.4, 0), (4.2, 2.6, 4.2), _botao, giro=(0, 45, 0))
    m.cx("botao", (0, 5.0, 0), (2.4, 2.0, 2.4), fosco("b0443c", "d8695c"))
    m.cx("botao", (.8, 6.2, -.4), (1.0, 1.2, 1.0), luz("ffb8c8"))
    for i in range(4):
        a = i * math.pi / 2 + .4
        m.cx("botao", (3.2 * math.cos(a), .2, 3.2 * math.sin(a)), (2.8, 5.0, .7), _petala, giro=(12, 90 - math.degrees(a), 0))
    m.osso("gaiola")
    raiz = fosco(*RAIZ_)
    for i in range(6):
        a = i * math.tau / 6
        P = lambda r, y, da: (r * math.cos(a + da), y, r * math.sin(a + da))
        pts = [P(1.0, -6.6, 0), P(4.4, -4.2, .3), P(4.6, 1.6 + (i % 3) * .9, .95)]
        for p0, p1 in zip(pts, pts[1:]):
            m.barra("gaiola", p0, p1, .75, .75, raiz, sobra=.4)
        m.barra("gaiola", pts[-1], P(5.8, 3.0 + (i % 3) * 1.2, .9), .7, .7, raiz, sobra=.3)
    return m.forma(flutua({"botao": {**sobe(.4), "rotation": [0, "math.sin(query.anim_time*45)*18", 0]}, "gaiola": {**sobe(.4, 30), "rotation": [0, "query.anim_time*45", 0]}}))


def ataque():
    m = Modelo()
    B = {}
    m.osso("miolo")
    m.cx("miolo", (0, 5, 0), (7, 4, 7), _botao)
    m.cx("miolo", (0, 8, 0), (3.4, 3.4, 3.4), luz("ff9ad0"), giro=(0, 45, 45))
    B["miolo"] = {"scale": brota()}
    for i in range(12):
        fora = i >= 6
        a = (i % 6) * math.tau / 6 + (.52 if fora else 0)
        o = m.osso(f"petala_{i}", pivo=(0, 4, 0))
        d = np.array((math.cos(a), 0, math.sin(a)))
        comp, sobe_ = (19, 5) if fora else (15, 13)
        p0 = d * 3 + (0, 4, 0)
        meio = d * comp * .6 + (0, 4 + sobe_ * .45, 0)
        p1 = d * comp + (0, 4 + sobe_, 0)
        m.barra(o, p0, meio, 8.0, 1.2, _petala, sobra=1)
        m.barra(o, meio, p1, 6.0, 1.0, _petala, sobra=1)
        m.barra(o, p1, p1 + d * 3 + (0, 2.4, 0), 2.8, .9, _petala)
        # fechada em pé e depois deitada para fora
        fecha = (-math.sin(a) * 68, 0, math.cos(a) * 68)
        B[o] = {"rotation": k(((0, giro(*fecha)), (.2, giro(*fecha)), (.45, giro(0, 0, 0)), (.9, giro(0, 0, 0)))),
                "scale": e(((0, .35), (.2, .6), (.45, 1.12), (.6, 1.0), (.75, 1.0), (.9, 0)))}
    raiz = fosco(*RAIZ_)
    m.osso("raizes")
    for i in range(9):
        a = i * math.tau / 9 + .2
        P = lambda r, da, y: (r * math.cos(a + da), y, r * math.sin(a + da))
        pts = [P(3, 0, 2), P(12, .18, .8), P(20, -.08, 1.2), P(26, .14, .8), P(27, .25, 5)]
        for j, (p0, p1) in enumerate(zip(pts, pts[1:])):
            m.barra("raizes", p0, p1, 1.8 - j * .3, 1.8 - j * .3, raiz, sobra=.8)
    B["raizes"] = {"scale": k(((0, (0, 1, 0)), (.2, (.3, 1, .3)), (.45, (1.05, 1, 1.05)), (.75, (1, 1, 1)), (.9, (0, 1, 0))))}
    for i in range(12):
        a, r = i * 2.4, 1 + (i * 5) % 11
        p = (r * math.cos(a), 10 + i * 2.6, r * math.sin(a))
        o = m.osso(f"semente_{i}", pivo=p)
        m.cx(o, p, (1.3 + .6 * (i % 3),) * 3, luz(("ff9ad0", "ffd0ea", "ff6ab8")[i % 3]), giro=(0, 45, 45))
        B[o] = {"position": k(((0, (-p[0], 8 - p[1], -p[2])), (.45, (0, 0, 0)), (.9, (0, 7, 0)))), "scale": e(((0, 0), (.25, 0), (.45, 1.2), (.75, 1), (.9, 0)))}
    return m.forma(ataca(B))


def tiro():
    """espinho de luz: ponta comprida rosada com farpas e folhas"""
    m = Modelo()
    m.osso("espinho")
    m.cx("espinho", (0, 0, -1), (1.8, 1.8, 10), luz("ffd0ea"), giro=(0, 0, 45))
    m.cx("espinho", (0, 0, -7.4), (1.0, 1.0, 3.4), luz("ffffff"), giro=(0, 0, 45))
    for i, l in enumerate((-1, 1)):
        m.barra("espinho", (l * .8, 0, -1), (l * 3.4, 0, 2.4), .8, .8, luz("ff6ab8"))
        m.barra("espinho", (0, l * .8, 1.5), (0, l * 3.0, 4.6), .8, .8, luz("b8e87a"))
    B = {"espinho": {"rotation": [0, 0, "query.anim_time*480"]}}
    for i in range(4):
        o = m.osso(f"folha_{i}", pivo=(0, 0, 6 + i * 2.6))
        m.cx(o, (math.sin(i * 2) * 2, math.cos(i * 2) * 2, 6 + i * 2.6), (1.8, .6, 2.4), luz(("b8e87a", "ff9ad0")[i % 2]), giro=(0, 30, 30 * i))
        B[o] = {"rotation": [0, 0, f"query.anim_time*{260 + 90 * i}"]}
    return m.forma(voa(B))
