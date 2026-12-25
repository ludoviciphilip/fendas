"""Centelha do Aprendiz (concept centelha_1, coluna da esquerda): cristal violeta bruto entre dois aros tortos de latão com
cordão escuro amarrado. Ataque: o pulso, que abre em volta do JOGADOR (a entidade nasce 1,75 bloco à frente dele, então o desenho
fica deslocado para +z): os aros saem de junto do cristal para os dois lados, a luz estoura e um anel fino corre na altura do peito."""
import math
import numpy as np
from comum import Modelo, hexc, kit, rot_arquivo

ESC = .9          # tamanho do repouso (no jogo ainda vem a ESCALA do gen_artefatos)
ALTO = 6.4        # altura dos aros acima e abaixo do cristal
RAIO = 4.9        # raio dos aros
# ataque, em px do modelo (origem = entidade)
P = np.array((0.0, 20.0, 28.0))    # peito do jogador (1,75 bloco atrás da entidade)
S = np.array((14.0, 29.0, 39.0))   # onde o artefato flutua, junto do ombro esquerdo
ALCANCE = 46.0                     # raio do anel (o dano vai a 3 blocos = 48 px)

LATAO = ("ecc96a", "bd9338", "765720")       # luz, meio, sombra
CORDAO = ("5a4a40", "3a2e2a", "221a19")


# ---------------------------------------------------------------- tintas
def _cristal(base, claro):
    """pedra bruta: um tom por lado, um veio claro na diagonal que acende"""
    a, c = hexc(base), hexc(claro)

    def p(f, u, v, W, H):
        k = {"north": 0, "south": 0, "east": -.22, "west": .14, "up": .28, "down": -.34}[f]
        d = (u + .5) / W + (v + .5) / H
        if f in ("north", "west") and .55 < d < .80 and v < H * .55: return (c, True)       # um só reflexo, no alto
        if v == 0 and f != "up": return (kit.tom(a, k + .2), True)
        if f != "down" and d > 1.55: return kit.tom(a, k - .22)
        return (kit.tom(a, k), True) if f == "up" else kit.tom(a, k)
    return p


def _latao(cy):
    """latão pintado pela altura (claro em cima, escuro embaixo), com riscos escuros de batido à mão"""
    def p(f, q):
        col = LATAO[0] if q[1] > cy + .25 else LATAO[2] if q[1] < cy - .3 else LATAO[1]
        c = hexc(col)
        return kit.tom(c, -.22) if int((math.atan2(q[2], q[0]) + 7) * 9) % 6 == 0 else c
    return p


def _corda(f, u, v, W, H):
    if f == "up": return hexc(CORDAO[0])
    return hexc(CORDAO[2] if (u + v) % 3 == 0 else CORDAO[1])


def _luz(cor):
    c = hexc(cor)
    return lambda f, u, v, W, H: (c, True)


# ---------------------------------------------------------------- peças
def _gema(m, osso, c, k):
    """pedra bruta: prisma com as duas pontas em bisel (um losango de frente e outro de lado) e uma lasca torta colada"""
    c = np.array(c, float)
    W, H, F = 3.2 * k, 4.4 * k, 2.7 * k
    m.cx(osso, c, (W, H, F), _cristal("8f42c6", "dcaaf8"))
    m.cx(osso, c, (F * .9, H * .82, W * 1.08), _cristal("7f38b4", "c88cf0"))     # quinas: a seção não é um quadrado liso
    for s, base, claro in ((1, "a95ede", "f0d6ff"), (-1, "6c2ca0", "a662dc")):
        y = (0, s * H / 2, 0)
        a = W / math.sqrt(2)
        m.cx(osso, c + y, (a, a, F * .8), _cristal(base, claro), giro=(0, 0, 45))
        b = F / math.sqrt(2)
        m.cx(osso, c + y, (W * .66, b, b), _cristal(base, claro), giro=(45, 0, 0))
    m.cx(osso, c + (1.7 * k, -.9 * k, .5 * k), (1.3 * k, 2.6 * k, 1.3 * k), _cristal("8a3ec0", "d095f4"), giro=(0, 20, -17))


def _aro(m, osso, c, R, esp, torto, amarras, pontas, cauda):
    """aro de latão martelado em 10 barras (raio e altura desiguais), amarrações de cordão em `amarras` (vértices) e, em
    `pontas`, dois fiapos pendurados, no osso `cauda`"""
    c = np.array(c, float)
    n = 10

    def v(i):
        a = 2 * math.pi * i / n
        r = R * (1 + torto[i % n] * .09)
        return c + (r * math.cos(a), torto[(i + 3) % n] * .28 * R / RAIO, r * math.sin(a))
    for i in range(n):
        m.barra(osso, v(i), v(i + 1), esp + .09 * (i % 2), esp + .09 * (i % 2), _latao(c[1]), sobra=esp * .45)
        m.mundo(_latao(c[1]))
    e = esp / 1.25
    for i in amarras:
        a = 2 * math.pi * i / n
        m.cx(osso, v(i), (2.0 * e, 2.0 * e, 2.1 * e), _corda, giro=(0, -math.degrees(a), 0))
    for i in pontas:
        p = v(i); fora = np.array((math.cos(2 * math.pi * i / n), 0, math.sin(2 * math.pi * i / n)))
        lado = np.array((-fora[2], 0, fora[0]))
        for s, comp in ((-1, 3.9), (1, 2.9)):
            q = p + fora * .75 * e + lado * s * .5 * e
            m.barra(cauda, q, q + (fora * .5 + lado * s * .4 + (0, -comp, 0)) * e, .7 * e, .7 * e, _corda)


TORTO_C = (.9, -.2, -.7, .1, .6, -.9, .0, .8, -.4, -.3)
TORTO_B = (-.5, .7, .2, -.8, .9, -.1, -.6, .3, .8, -.7)


def _par(m, pai, c, k, esp, alto):
    """os dois aros (cima e baixo) com os fiapos; `c` = centro do cristal"""
    c = np.array(c, float)
    for nome, sinal, torto, giro, amarras, pontas in (("cima", 1, TORTO_C, (5, 0, -7), (0, 5), (5,)),
                                                      ("baixo", -1, TORTO_B, (-4, 0, 5), (0, 5), (0,))):
        centro = c + (0, sinal * alto, 0)
        m.osso(f"aro_{nome}", pai, centro, giro)
        a = 2 * math.pi * pontas[0] / 10
        m.osso(f"cauda_{nome}", f"aro_{nome}", centro + (RAIO * k * math.cos(a), 0, RAIO * k * math.sin(a)))
        _aro(m, f"aro_{nome}", centro, RAIO * k, esp, torto, amarras, pontas, f"cauda_{nome}")


def repouso():
    m = Modelo()
    m.osso("cristal")
    _gema(m, "cristal", (0, 0, 0), .98 * ESC)
    _par(m, "art_raiz", (0, 0, 0), ESC, 1.1, ALTO * ESC)
    B = {"cristal": {"rotation": [0, "query.anim_time*45", 0], "position": [0, "math.sin(query.anim_time*90)*0.45", 0]},
         "aro_cima": {"rotation": ["math.sin(query.anim_time*90)*7", 0, "math.cos(query.anim_time*90)*5"],
                      "position": [0, "math.sin(query.anim_time*90+90)*0.3", 0]},
         "aro_baixo": {"rotation": ["math.sin(query.anim_time*90)*-7", 0, "math.cos(query.anim_time*90)*-5"],
                       "position": [0, "math.sin(query.anim_time*90+90)*-0.3", 0]},
         "cauda_cima": {"rotation": [0, 0, "math.sin(query.anim_time*180)*8"]},
         "cauda_baixo": {"rotation": [0, 0, "math.sin(query.anim_time*180+90)*8"]}}
    return m.forma({"flutua": {"loop": True, "animation_length": 8.0, "bones": B}})


# ---------------------------------------------------------------- ataque: o pulso
def _halo(f, u, v, W, H):
    """clarão em degraus atrás do cristal (como no concept): miolo quase branco, corpo lilás e franja pontilhada"""
    if f not in ("north", "south"): return None
    x, y = abs((u + .5) / W * 2 - 1), abs((v + .5) / H * 2 - 1)
    x, y = (math.floor(x * 7) + .5) / 7, (math.floor(y * 7) + .5) / 7       # degraus grandes
    d = max(x, y, (x + y) * .68)
    if d < .45: return (hexc("eeeaff"), True)
    if d < .70: return (hexc("c6bcff"), True)
    if d < .84: return (hexc("a493f4"), True)
    if d < 1.0 and (u // 2 + v // 2) % 2 == 0: return (hexc("8f7ae8"), True)
    return None


def _k(pares):
    return {str(float(t)): [round(float(x), 3) for x in v] for t, v in pares}


def _e(pares):
    """escala uniforme por instante"""
    return _k((t, (s, s, s)) for t, s in pares)


def ataque():
    m = Modelo()
    # o cristal no ombro, com o clarão atrás dele (do lado do inimigo, para o cristal ficar por cima visto de trás)
    m.osso("fonte", pivo=S)
    m.osso("cristal", "fonte", S)
    _gema(m, "cristal", S, 1.0)
    m.osso("clarao", "fonte", S)
    m.cx("clarao", S + (0, 0, -3.6), (17.0, 20.0, .3), _halo)
    _par(m, "art_raiz", S, 1.0, 1.15, ALTO)

    # anel fino de luz em volta do jogador, na altura do peito
    m.osso("anel", pivo=P)
    n = 24
    pt = lambda i, y: P + (ALCANCE * math.cos(2 * math.pi * i / n), y, ALCANCE * math.sin(2 * math.pi * i / n))
    for i in range(n):
        y = .13 * (i % 2)
        a, b = pt(i, y), pt(i + 1, y)
        m.osso(f"seg_{i}", "anel", (a + b) / 2)
        m.barra(f"seg_{i}", a, b, 1.5, 1.1, _luz("d6d0ff" if i % 2 else "b4a6fc"), sobra=.5)

    # quadradinhos de luz: metade estoura do cristal, metade viaja com o anel
    pos = {"clarao": None}
    faiscas = []
    for i in range(16):
        o = m.osso(f"faisca_{i}", pivo=S)
        t = (1.0, .7, .55, .85)[i % 4]
        perto = i < 8
        if not perto: t *= 1.0
        m.cx(o, S, (t, t, t), _luz(("eeeaff", "c6bcff", "a493f4", "c6bcff")[(i + i // 4) % 4]))
        if perto:
            a = math.radians(i * 45 + 20)
            fim = S + (math.cos(a) * (11 + 3 * (i % 3)), math.sin(a) * (11 + 2 * ((i + 1) % 3)), (i % 3 - 1) * 3)
        else:
            a = math.radians((i - 8) * 45 + 8)
            r = ALCANCE - 4 + 3 * (i % 3)
            fim = P + (math.cos(a) * r, (-6, 5, -2, 8)[i % 4], math.sin(a) * r)
        faiscas.append((o, fim, perto))

    B = {}
    B["fonte"] = {"position": _k(((0, (0, 0, 0)), (.3, (0, 1.5, 0)), (.45, (0, 3, 0)), (.9, (0, 4, 0))))}
    B["cristal"] = {"scale": _e(((0, .66), (.15, .62), (.3, 1.0), (.45, 1.3), (.6, 1.1), (.75, .8), (.9, 0))),
                    "rotation": _k(((0, rot_arquivo((0, 0, 0))), (.3, rot_arquivo((0, 120, 0))), (.45, rot_arquivo((0, 200, 0))), (.9, rot_arquivo((0, 320, 0)))))}
    B["clarao"] = {"scale": _e(((0, 0), (.25, 0), (.35, .6), (.45, 1.05), (.55, .9), (.65, .55), (.75, 0), (.9, 0)))}

    # os aros: do ombro para os dois lados do jogador, ficando em pé e um pouco virados para fora
    for nome, sinal, lado in (("cima", 1, 1), ("baixo", -1, -1)):
        casa = S + (0, sinal * ALTO, 0)
        junto = lambda s: S + (0, sinal * ALTO * s, 0) - casa
        meio = np.array((21.0, 30.0, 38.0) if lado > 0 else (-6.0, 27.0, 42.0))
        fora = P + (lado * 22, 1, 2)
        longe = P + (lado * 27, 2, 1)
        fim = P + (lado * 30, -1, 1)
        g = lambda x, y, z: rot_arquivo((x, y, z))
        B[f"aro_{nome}"] = {
            "position": _k(((0, junto(.66)), (.15, junto(.45)), (.3, meio - casa), (.45, fora - casa), (.6, longe - casa), (.9, fim - casa))),
            "rotation": _k(((0, g(0, 0, 0)), (.15, g(0, 0, 0)), (.3, g(55, lado * 15, lado * 8)), (.45, g(84, lado * 34, lado * 6)),
                            (.6, g(90, lado * 40, lado * 10)), (.9, g(104, lado * 52, lado * 22)))),
            "scale": _e(((0, .66), (.15, .6), (.3, 1.25), (.45, 1.95), (.6, 1.95), (.75, 1.35), (.9, 0)))}
        B[f"cauda_{nome}"] = {"rotation": _k(((0, g(0, 0, 0)), (.3, g(-55, 0, lado * 30)), (.45, g(-90, 0, lado * 20)), (.9, g(-75, 0, 0))))}

    B["anel"] = {"scale": _k((t, (s, 1, s)) for t, s in ((0, 0), (.15, 0), (.25, .22), (.35, .66), (.45, 1.0), (.6, 1.05), (.9, 1.1)))}
    for i in range(n):
        a, b = (.55, .75) if i % 2 else (.65, .9)
        B[f"seg_{i}"] = {"scale": _e(((0, 1), (.45, 1), (a, .85), (b, 0), (.9, 0)))}
    for i, (o, alvo, perto) in enumerate(faiscas):
        d = alvo - S
        sai = .3 if perto else .25
        B[o] = {"position": _k(((0, (0, 0, 0)), (sai, d * .1), (.45, d * (.8 if perto else 1.0)), (.6, d * (1.0 if perto else 1.04)),
                                (.9, d * (1.15 if perto else 1.08) + (0, 3, 0)))),
                "scale": _e(((0, 0), (sai - .05, 0), (sai + .05, 1.1), (.45, 1.2), (.6 + .05 * (i % 3), .8), (.8 + .03 * (i % 3), 0), (.9, 0)))}
    return m.forma({"ataca": {"loop": "hold_on_last_frame", "animation_length": .9, "bones": B}})


YAW_TIRA = 180
