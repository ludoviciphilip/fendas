"""Projéteis em caixas das armas à distância (0.16.9), no formato dos artefatos (art/artefatos/comum.Modelo; frente = -Z, 16 px = 1 bloco).
Os que voam rápido levam o rastro num osso `rasto`, que cresce a partir da boca (senão atravessaria a câmera de quem atirou) e é
comprido o bastante para se ler em 2 ou 3 quadros. gen_vfx.py põe o voo (`voo`) ou a inclinação (`segue`); ligado por `liga(V)`."""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "artefatos"))
from comum import Modelo, hexc


def luz(cor):
    c = hexc(cor)
    return lambda f, u, v, W, H: (c, True)


def fosco(cor, claro=None, escuro=None):
    a, b, e = hexc(cor), hexc(claro or cor), hexc(escuro or cor)
    return lambda f, u, v, W, H: b if f == "up" else e if f == "down" else a


def _fim(m, B, rasto=None, cresce=0):
    """`cresce` = blocos/s: o rastro sai do nada e chega inteiro depois de andar o próprio comprimento"""
    if rasto:
        L = max(abs(c["ate"][2]) for c in m.caixas if c["osso"] != "nucleo")
        B[rasto] = {"scale": [1, 1, f"math.min(1.0, query.anim_time * {round(cresce * 16 / L, 2)})"]}
    return m.forma({"voa": {"loop": True, "animation_length": 10.0, "bones": B}})


def _traco(m, o, trechos, x=0.0, y=0.0):
    """trechos = [(z0, z1, grossura, tinta)]: o rastro afina e esfria"""
    for i, (a, b, t, tinta) in enumerate(trechos):
        m.cx(o, (x, y, (a + b) / 2), (t + i * .013, t + i * .013, b - a), tinta)


def _graos(m, o, graos):
    """quadradinhos soltos: (x, y, z, lado, tinta)"""
    for x, y, z, t, tinta in graos:
        m.cx(o, (x, y, z), (t, t, t), tinta)


def _fumo(i):
    return fosco(*(("6c6560", "827a74", "544e4a"), ("58524e", "6e6762", "423d3a"))[i % 2])


def bala():
    """bolinha de chumbo escuro com rachaduras em brasa, pequena"""
    m, B = Modelo(), {}
    n = m.osso("nucleo")
    chumbo = fosco("352d2b", "4a403c", "1e1817")
    z0 = -2.0
    for t in ((4.6, 2.8, 2.8), (2.8, 4.6, 2.8), (2.8, 2.8, 4.6), (3.7, 3.7, 3.7)):
        m.cx(n, (0, 0, z0), t, chumbo)
    m.cx(n, (0, 0, z0 - 2.4), (2.0, 2.0, 1.0), luz("ffd848"))     # a ponta em brasa, que se vê contra chão claro
    # uma rachadura quebrada em cada face da bolinha: três riscos em zigue-zague, miolo mais claro
    for eixo in range(3):
        for s in (1, -1):
            u, v = [k for k in range(3) if k != eixo]
            vira = 1 if (eixo + (s > 0)) % 2 else -1
            for du, dv, lu, lv, cor in ((-.65, .6, .28, .9, "c83214"), (-.1, .08, 1.3, .28, "ff8c1c"), (.6, -.45, .28, .9, "e8481a")):
                c, t = [0, 0, 0], [0, 0, 0]
                c[eixo], c[u], c[v] = s * 2.32, du * vira, dv
                t[eixo], t[u], t[v] = .14, lu, lv
                m.cx(n, (c[0], c[1], c[2] + z0), t, luz(cor))
    B[n] = {"rotation": [0, 0, "query.anim_time * 540"]}
    r = m.osso("rasto")
    _graos(m, r, [(.4, .3, 1.8, 1.7, luz("ffb43c")), (-.7, -.5, 4.6, 1.4, luz("ff7a1c")), (.8, -.4, 7.6, 1.2, luz("e8481a")),
                  (-.4, .8, 10.8, 1.0, luz("c83214")), (.2, -.8, 14.4, .8, luz("9a2c14")),
                  (.9, .9, 6.2, 1.3, _fumo(0)), (-1.0, .1, 12.6, 1.7, _fumo(1)), (.5, -.3, 17.6, 2.0, _fumo(0)), (-.6, .7, 22.0, 1.5, _fumo(1))])
    return _fim(m, B, r, 55)


def estilha():
    """estilhaço do bacamarte: lasca de chumbo rachada, com três grãos atrás (são nove de uma vez)"""
    m, B = Modelo(), {}
    n = m.osso("nucleo")
    chumbo = fosco("352d2b", "4a403c", "1e1817")
    m.cx(n, (0, 0, -1.2), (2.4, 1.6, 2.0), chumbo)
    m.cx(n, (.2, .2, -1.2), (1.4, 2.4, 1.3), chumbo)
    for s in (1, -1):
        m.cx(n, (s * 1.24, .25 * s, -1.6), (.14, .35, .7), luz("ff8c1c"))
        m.cx(n, (s * 1.25, -.2 * s, -.85), (.14, .35, .6), luz("e8481a"))
        m.cx(n, (.3 * s, s * .84, -1.3), (.7, .14, .35), luz("ffb43c"))
    B[n] = {"rotation": [0, 0, "query.anim_time * 1400"]}
    r = m.osso("rasto")
    _graos(m, r, [(.3, .2, 1.4, 1.1, luz("ffb43c")), (-.4, -.3, 3.8, .9, luz("e8601c")), (.4, -.4, 6.6, .7, luz("9a2c14")), (-.3, .5, 9.4, 1.1, _fumo(0))])
    return _fim(m, B, r, 50)


def raio():
    """dardo de latão torneado, com o raio em volta e atrás"""
    m, B = Modelo(), {}
    n = m.osso("nucleo")
    L, E = fosco("a8842e", "d4b050", "6e541c"), fosco("7a5c20", "9a7a2c", "4c380f")
    for i, (z, t, tinta) in enumerate(((-8.4, .9, L), (-7.4, 1.6, L), (-6.2, 2.4, E), (-5.0, 3.0, L), (-3.8, 2.4, E), (-2.6, 3.1, L), (-1.4, 2.4, E), (-.2, 2.9, L), (.9, 2.0, E))):
        m.cx(n, (0, 0, z), (t, t, 1.2), tinta)
    B[n] = {"rotation": [0, 0, "query.anim_time * 720"]}
    r = m.osso("rasto")

    def zigue(nome, pts, t, cor):
        o = m.osso(nome, pai=r)
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            m.barra(o, a, b, t + i * .011, t + i * .011, luz(cor), sobra=t * .6)
        return o
    a = zigue("faisca0", [(1.8, 0, -6), (2.8, 1.0, -1), (-.6, -.4, 5), (1.6, .8, 11), (-1.4, -.6, 18), (.9, .3, 26), (-.6, 0, 34), (0, 0, 42)], .6, "ffe040")
    b = zigue("faisca1", [(-1.8, 0, -5), (-2.6, -1.2, 1), (.8, .6, 7), (-1.2, -1.0, 14), (1.0, .8, 21), (-.3, -.3, 30)], .42, "fff4a0")
    B[a] = {"scale": ["math.sin(query.anim_time * 2900) > 0 ? 1.0 : -1.0", 1, 1]}
    B[b] = {"scale": [1, "math.sin(query.anim_time * 2300) > 0 ? 1.0 : -1.0", 1]}
    return _fim(m, B, r, 65)


def virote_besta():
    """virote curto de ferro e madeira, penas de pergaminho e um risco claro discreto"""
    m, B = Modelo(), {}
    n = m.osso("nucleo")
    m.cx(n, (0, 0, -3.0), (1.5, 1.5, 9.0), fosco("6e4a2c", "8a6038", "4a301c"))
    m.cx(n, (0, 0, -8.4), (2.8, 2.8, 2.0), fosco("70767c", "a0a8ae", "44484e"), giro=(0, 0, 45))
    m.cx(n, (0, 0, -10.0), (1.3, 1.3, 1.4), fosco("a0a8ae", "c8ced2", "70767c"), giro=(0, 0, 45))
    m.cx(n, (0, 0, .3), (4.6, .5, 2.8), fosco("d8d0bc", "eee8d8", "b0a890"))
    m.cx(n, (0, 0, .5), (.5, 4.6, 2.6), fosco("c4bca8"))
    B[n] = {"rotation": [0, 0, "query.anim_time * 600"]}
    r = m.osso("rasto")
    _traco(m, r, [(2, 9, .55, luz("d8d4cc")), (10, 17, .35, luz("aaa6a0")), (19, 24, .25, luz("85817c"))])
    return _fim(m, B, r, 35)


def arpao():
    """ponta farpada de ferro puxando os elos da corrente"""
    m, B = Modelo(), {}
    n = m.osso("nucleo")
    F, C = fosco("5a5e64", "868c92", "34363a"), fosco("a6acb2", "d0d4d8", "6a6e74")
    m.cx(n, (0, 0, -4.0), (1.3, 1.3, 11.0), F)
    m.cx(n, (0, 0, -1.6), (2.2, 2.2, 1.4), fosco("34363a", "4a4e54", "222326"))
    for z, e in ((-10.6, 4.6), (-12.2, 3.2), (-13.8, 1.9), (-15.2, .8)):
        m.cx(n, (0, 0, z), (e, .9, 1.7), C)
    for s in (1, -1):
        m.cx(n, (s * 2.1, 0, -8.8), (.9, .9, 2.4), C, giro=(0, s * -22, 0))
    r = m.osso("rasto")
    elo = fosco("4f535a", "7a8088", "2c2e32")
    for i in range(12):                      # elos alternados: deitado, em pé
        z = 2.6 + i * 3.4
        o = m.osso(f"elo{i}", pai=r, pivo=(0, 0, z))
        dx, dy = ((1.1, 0), (0, 1.1))[i % 2]
        for s in (1, -1):
            m.cx(o, (s * dx, s * dy, z), (.55, .55, 3.6), elo)
        for dz in (-1.6, 1.6):
            m.cx(o, (0, 0, z + dz), (.55 + dx * 1.9, .55 + dy * 1.9, .55), elo)
        B[o] = {"position": [f"math.sin(query.anim_time * 1400 + {i * 55}) * {round(.06 * i, 2)}", f"math.cos(query.anim_time * 1100 + {i * 70}) * {round(.05 * i, 2)}", 0]}
    return _fim(m, B, r, 50)


def granada():
    """esfera de bronze com pavio aceso"""
    m, B = Modelo(), {}
    n = m.osso("nucleo")
    A, E = fosco("7a5028", "b07a40", "3e2410"), fosco("4e8070", "6aa090", "30544a")
    # esfera em camadas: meia-largura em cada altura, com os cantos cortados
    for y, r in ((-2.9, 1.7), (-2.1, 2.6), (-1.1, 3.1), (0.0, 3.3), (1.1, 3.1), (2.1, 2.6), (2.9, 1.7)):
        m.cx(n, (0, y, 0), (r * 2, 1.0, r * 1.25), A)
        m.cx(n, (0, y + .013, 0), (r * 1.25, 1.0, r * 2), A)
        m.cx(n, (0, y + .027, 0), (r * 1.7, 1.0, r * 1.7), A)
    for x, y, z in ((3.3, 0, 0), (-3.3, 0, 0), (0, 0, 3.3), (0, 0, -3.3)):
        m.cx(n, (x, y, z), (.9, .9, .9), E)
    m.cx(n, (0, 3.6, 0), (2.0, 1.2, 2.0), fosco("9a7a2c", "c4a040", "6e541c"))
    m.cx(n, (0, 4.8, .4), (.7, 1.9, .7), fosco("2c2420"), giro=(28, 0, 0))
    B[n] = {"rotation": ["query.anim_time * 280", 0, "query.anim_time * 130"]}
    for i, (x, y, z, t, cor) in enumerate(((0, 6.1, 1.0, 1.3, "ffd848"), (.9, 6.9, 1.4, .7, "ff8c1c"), (-.8, 7.0, .6, .6, "ff8c1c"), (.2, 7.8, 1.8, .5, "d8401c"))):
        o = m.osso(f"fagulha{i}", pai=n, pivo=(x, y, z))
        m.cx(o, (x, y, z), (t, t, t), luz(cor), giro=(0, 0, 45))
        B[o] = {"scale": [f"1.0 + math.sin(query.anim_time * 2200 + {i * 90}) * 0.6"] * 3}
    return _fim(m, B)


def _flecha(ponta, pena, rastro, haste="6e4a2c"):
    m, B = Modelo(), {}
    n = m.osso("nucleo")
    m.cx(n, (0, 0, 0), (1.1, 1.1, 15.0), fosco(haste, haste, "3a2616"))
    for dx, dz in ((3.6, .35), (.35, 3.6)):
        m.cx(n, (0, 0, 7.0), (dx, dz, 3.6), fosco(pena[0], pena[1], pena[2]))
        m.cx(n, (0, 0, 9.0), (dx * .7, dz * .7, 1.2), fosco(pena[0], pena[1], pena[2]))
    ponta(m, n)
    r = m.osso("rasto", pivo=(0, 0, 0))
    for i, (x, y, z, t) in enumerate(rastro[0]):
        m.cx(r, (x, y, z), (t, t, t), rastro[1](i), giro=(0, 0, 30 * i + 15))
    _traco(m, r, rastro[2])
    B[r] = {"rotation": [0, 0, "query.anim_time * 260"]}
    return _fim(m, B)


_PONTOS = ((.9, .5, 12.6, .8), (-1.1, -.3, 15.4, .7), (.4, 1.1, 18.4, .9), (-.5, -1.0, 21.8, .6), (.9, -.2, 25.6, .5))


def flecha_comum():
    def p(m, n):
        for z, e in ((-8.0, 2.8), (-9.3, 1.9), (-10.5, .9)):
            m.cx(n, (0, 0, z), (e, .8, 1.4), fosco("8d949a", "c4c9ce", "5a5e64"))
    return _flecha(p, ("d8d0bc", "eee8d8", "aaa28c"), (_PONTOS[:3], lambda i: fosco("c8c4bc"), [(10, 17, .3, luz("d8d4cc"))]))


def flecha_fogo():
    def p(m, n):
        F = fosco("2c2a2a", "45413e", "18171a")
        for x in (-1.5, 1.5):
            for y in (-1.5, 1.5):
                m.cx(n, (x, y, -9.4), (.5, .5, 3.4), F)
        for z in (-7.8, -11.0):
            for s in (1, -1):
                m.cx(n, (s * 1.5, 0, z), (.55, 3.5, .5), F)
                m.cx(n, (0, s * 1.5, z), (2.5, .55, .5), F)
        m.cx(n, (0, 0, -9.4), (2.0, 2.0, 2.4), luz("ff8c1c"), giro=(0, 0, 45))
        m.cx(n, (0, 0, -9.8), (1.1, 1.1, 2.0), luz("ffd848"))
        m.cx(n, (0, 1.9, -8.4), (1.0, 1.6, 1.0), luz("ff6014"), giro=(30, 0, 0))
    return _flecha(p, ("d8d0bc", "eee8d8", "aaa28c"), (_PONTOS, lambda i: luz(("ffcc30", "ff8c1c", "e8501a", "b02c10", "6e1a10")[i]), [(9.5, 16, .9, luz("ff8c1c")), (16.5, 23, .5, luz("b83814"))]))


def flecha_gelo():
    def p(m, n):
        m.cx(n, (0, 0, -9.0), (2.6, 2.6, 3.4), luz("9fdcf0"), giro=(0, 0, 45))
        m.cx(n, (0, 0, -11.4), (1.3, 1.3, 2.0), luz("f4fdff"), giro=(0, 0, 45))
        m.cx(n, (0, 0, -8.4), (5.0, .7, 1.4), luz("7cc8e4"))
        m.cx(n, (0, 0, -8.7), (.7, 5.0, 1.4), luz("c4ecf8"))
    return _flecha(p, ("9fdcf0", "d4f4fc", "5fb4d8"), (_PONTOS, lambda i: luz(("f4fdff", "c4ecf8", "9fdcf0", "7cc8e4", "4f9cc4")[i]), [(9.5, 18, .4, luz("c4ecf8"))]), "505860")


def flecha_fumaca():
    def p(m, n):
        C = fosco("8a4a28", "b06a3c", "5a2e18")
        m.cx(n, (0, 0, -9.2), (2.8, 2.8, 3.0), C)
        m.cx(n, (0, 0, -11.3), (1.6, 1.6, 1.4), fosco("5a2e18", "7a4224", "381c0e"))
        m.cx(n, (0, 0, -7.4), (3.2, 3.2, .6), fosco("34363a", "4a4e54", "222326"))
        m.cx(n, (0, 1.8, -9.0), (.6, .9, .6), C)
    nuvem = ((.8, .6, 12.6, 1.7), (-1.2, -.4, 15.8, 2.1), (.6, 1.3, 19.6, 2.5), (-.8, -1.1, 24.0, 2.2), (.9, .1, 28.0, 1.7))
    return _flecha(p, ("26241f", "3c3a32", "141310"), (nuvem, lambda i: fosco(("6a6468", "7c767a", "8c878a", "75707a", "66626a")[i]), []))


def flecha_dourada():
    def p(m, n):
        O = fosco("c49a34", "f0d878", "8a6a1e")
        for z, e in ((-8.0, 3.2), (-9.4, 2.2), (-10.7, 1.1)):
            m.cx(n, (0, 0, z), (e, 1.0, 1.5), O)
        for z in (-5.6, -3.8, 4.4):
            m.cx(n, (0, 0, z), (1.6, 1.6, .7), O)
    return _flecha(p, ("e8c860", "f8e8a0", "b89030"), (_PONTOS, lambda i: luz(("fff0a0", "ffd848", "e8b830", "c49420", "94701a")[i]), [(9.5, 19, .55, luz("ffd848")), (19.5, 29, .3, luz("c49420"))]), "7a5c20")


# blocos/s do DESENHO; o tick do dano das balas está em src/core/vfx.ts (VOO_DO_GOLPE) e não mudou
VOAM = {"bala": (bala, 55), "estilha": (estilha, 50), "raio": (raio, 65), "virote_besta": (virote_besta, 35), "arpao": (arpao, 50)}
SEGUEM = {"granada": granada, "flecha_comum": flecha_comum, "flecha_fogo": flecha_fogo, "flecha_gelo": flecha_gelo,
          "flecha_fumaca": flecha_fumaca, "flecha_dourada": flecha_dourada}


def liga(V):
    """V = gen_vfx"""
    for n, (faz, v) in VOAM.items():
        V.VOO[n] = (v, 0, 0)
        V.EFEITOS[f"tiro_{n}"] = dict(m3d=(faz, "voa", 128), dura=int(46 / v * 20) + 3, longo=True, voo=v)
    for n, faz in SEGUEM.items():   # o script os carrega junto da flecha do jogo / da granada e tira quando ela para
        V.EFEITOS[f"segue_{n}"] = dict(m3d=(faz, "voa", 128), dura=110, longo=True, segue=True)
