"""Artefato do gelo (concept opção 1): gota facetada dentro de três aros de prata partidos; ataque: lua crescente de gelo."""
import math
import numpy as np
from comum import Modelo, gema, hexc, liso, placa, rot_arquivo, tom

PRATA = placa("dde2e2", "c2bab0", .06, 1)


def GOTA(f, u, v, W, H):
    """gelo facetado: fio só nas quinas verticais (andar não vira degrau), reflexo em cima e base mais azul"""
    if W > 2 and u in (0, W - 1) and f not in ("up", "down"): col = hexc("8fbdd4")
    elif f == "down": col = hexc("7fa8c4")
    elif f == "up": col = hexc("ecfbfe")
    else: col = hexc("ecfbfe") if (u + .5) / W + (v + .5) / H < .7 else hexc("c4e4ee") if u < W * .62 else hexc("a8d0e0")
    return (col, True)


CRISTAL = gema("4f93ad", "97e4f2", "e8feff")
def _lamina(base, mancha):
    """gelo contínuo ao longo do braço: tons em trechos longos e linha escura só nas bordas compridas"""
    a, m = hexc(base), hexc(mancha)

    def p(f, u, v, W, H):
        if f in ("up", "down"): return tom(a, -.1)
        if W > 3 and u in (0, W - 1): return tom(a, -.42)
        k = u / max(1, W - 1)
        col = tom(a, .35) if k < .3 else a if k < .68 else tom(a, -.14)
        if (v + u * 2) % 17 < 3 and .3 < k < .8: col = m
        return col
    return p


GELO = _lamina("c6e0ea", "a3b6c0")
GELO_C = _lamina("e2f4fa", "c4dde8")
GELO_E = _lamina("9fbdcc", "8a9298")
PINGO = liso("e2f6fc", False)


def _gota(m, osso, c, k):
    """gota facetada: andares que afinam, cada um com um segundo bloco a 45 graus"""
    x, y, z = c
    for dy, l, h, giro in ((-2.35, 2.6, .9, 0), (-1.2, 3.9, 1.7, 0), (-1.1, 3.5, 1.1, 45), (.3, 3.3, 1.5, 0),
                           (1.6, 2.3, 1.3, 45), (2.75, 1.4, 1.2, 0), (3.7, .6, .9, 45)):
        m.cx(osso, (x, y + dy * k, z), (l * k, h * k, l * k), GOTA, giro=(0, giro, 0))


def _aro(m, osso, c, R, esp, n, falhas):
    """aro partido no plano XY local: n lados sobrepostos (arco contínuo), sem os das falhas"""
    for i in range(n):
        if i in falhas: continue
        # perto da falha o arco para curto; entre vizinhos, um passa por cima do outro
        a0 = 2 * math.pi * (i + (.14 if (i - 1) % n in falhas else -.09)) / n
        a1 = 2 * math.pi * (i + (.86 if (i + 1) % n in falhas else 1.09)) / n
        p = lambda a: (c[0] + R * math.cos(a), c[1] + R * math.sin(a), c[2])
        m.barra(osso, p(a0), p(a1), esp * (1.0 if i % 2 else 1.2), esp * (1.0 if i % 2 else 1.22), PRATA)


ARO = ((5.8, .56, (-78, 0, 8), (1, 6)), (5.2, .52, (0, 24, -8), (2, 7)), (4.6, .48, (6, -64, 10), (4, 9)))


def _aros(m, pai, c, k, n):
    for i, (R, esp, inclina, falhas) in enumerate(ARO):
        m.osso(f"aro{i}_eixo", pai, c, inclina)
        m.osso(f"aro{i}", f"aro{i}_eixo", c)
        _aro(m, f"aro{i}", c, R * k, esp * k, n, falhas)


def repouso():
    m = Modelo()
    m.osso("gota")
    _gota(m, "gota", (0, -.4, 0), .9)
    _aros(m, "art_raiz", (0, 0, 0), 1.0, 10)
    B = {"gota": {"position": [0, "math.sin(query.anim_time*90)*0.45", 0], "rotation": [0, "query.anim_time*45", 0]},
         "aro0": {"rotation": [0, 0, "query.anim_time*90"]},
         "aro1": {"rotation": [0, "query.anim_time*-135", "math.sin(query.anim_time*90)*10"]},
         "aro2": {"rotation": ["query.anim_time*90", 0, "query.anim_time*45"]}}
    return m.forma({"flutua": {"loop": True, "animation_length": 8.0, "bones": B}})


# ---------------------------------------------------------------- ataque: a lua
C = np.array((0.0, 26.0, 0.0))   # centro da lua
RO = 20.0                         # raio de fora


def _ponto(ang, r, z=0.0, c=C):
    a = math.radians(ang)
    return c + (r * math.cos(a), r * math.sin(a), z)


def _chifre(m, osso, a0, a1, largs):
    """braço do crescente, do ângulo a0 (junta, grosso) ao a1 (ponta): borda de fora, fio claro por dentro e crista no meio"""
    n = len(largs)
    for i in range(n):
        t0, t1 = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        w = largs[i]; par = i % 2 * .3
        r = RO - w / 2 - (1 - w / 8) * 1.2
        folga = (a1 - a0) / n * .12
        m.barra(osso, _ponto(t0 - folga, r), _ponto(t1 + folga, r), w, 1.4 + w * .34 + par, GELO if i % 2 else GELO_E)
        m.barra(osso, _ponto(t0, r - w * .4), _ponto(t1, r - w * .4), w * .34, 2.0 + w * .46 - par, GELO_C)
        if w > 2.5:
            m.barra(osso, _ponto(t0, r + w * .18), _ponto(t1, r + w * .18), w * .3, 2.6 + w * .5 + par, GELO_E if i % 2 else GELO)


def _pingente(m, osso, ang, comp, larg, z=0.0):
    p = _ponto(ang, RO - .9, z)
    m.cx(osso, p + (0, -comp * .25, 0), (larg, comp * .6, larg), GELO_C, giro=(0, 45, 0))
    m.cx(osso, p + (0, -comp * .72, 0), (larg * .5, comp * .5, larg * .5), PINGO, giro=(0, 45, 0))


def ataque():
    m = Modelo()
    m.osso("lua", "art_raiz", C)
    m.osso("lua_sup", "lua", _ponto(-6, RO - 3))
    m.osso("lua_inf", "lua", _ponto(-32, RO - 3))
    _chifre(m, "lua_sup", -2, 118, [8.0, 8.2, 7.2, 5.8, 4.2, 2.6, 1.2])
    _chifre(m, "lua_inf", -36, -150, [7.6, 7.6, 6.6, 5.2, 3.8, 2.4, 1.2])
    for ang, comp, l in ((106, 6.0, 1.2), (86, 9.5, 1.7), (71, 5.0, 1.1), (56, 3.8, 1.0)):
        _pingente(m, "lua_sup", ang, comp, l, .3)
    for ang, comp, l in ((-90, 7.0, 1.6), (-107, 5.2, 1.3), (-123, 4.0, 1.0)):
        _pingente(m, "lua_inf", ang, comp, l, -.3)
    # a junta de cristais ciano entre os dois braços
    for n, (ang, r, lado, giro, z) in enumerate(((-9, 15.6, 3.6, 12, -1.2), (-18, 17.4, 4.2, 38, .8), (-27, 15.4, 3.4, -18, -.6),
                                                 (-14, 13.0, 2.6, 50, 1.4), (-31, 18.4, 2.8, 20, 1.0))):
        b = m.osso(f"cristal_{n}", "lua", _ponto(ang, r, z))
        m.cx(b, _ponto(ang, r, z), (lado, lado, lado), CRISTAL, giro=(14 * (n % 3 - 1), 25 * (n % 2), giro))
    nucleo = C + (-3.0, 0.5, 0)
    m.osso("nucleo", "lua", nucleo)
    m.osso("gota", "nucleo", nucleo)
    _gota(m, "gota", tuple(nucleo), 1.75)
    _aros(m, "nucleo", tuple(nucleo), 1.85, 10)
    return m.forma({"ataca": _clipe()}, escala=.9)


def _k(**kv):
    """quadros-chave {instante: (x, y, z)} a partir de t000=..."""
    return {str(int(k[1:]) / 100): list(v) for k, v in kv.items()}


def _clipe():
    g = lambda x, y, z: rot_arquivo((x, y, z))
    # deita a lua (x) e varre no plano horizontal (y): o gume convexo passa pela frente em 0,45 s
    lua = {"rotation": _k(t000=g(0, 0, 40), t015=g(0, 0, 0), t035=g(78, 35, -30), t040=g(86, -15, 0), t045=g(88, -90, 0), t060=g(88, -185, 0), t090=g(88, -215, 0)),
           "position": _k(t000=(0, -6, 4), t015=(0, 0, 0), t035=(5, -2, 9), t040=(2, -5, -3), t045=(0, -7, -10), t060=(-4, -7, -6), t090=(-6, -5, -4))}
    B = {"lua": lua,
         "art_raiz": {"scale": {"0.0": [0, 0, 0], "0.1": [1.1, 1.1, 1.1], "0.15": [1, 1, 1], "0.6": [1, 1, 1], "0.75": [.92, .92, .92], "0.9": [0, 0, 0]}},
         "lua_sup": {"position": _k(t060=(0, 0, 0), t075=(3, 4, -2), t090=(9, 12, -5)), "rotation": _k(t060=g(0, 0, 0), t090=g(25, 0, 35))},
         "lua_inf": {"position": _k(t060=(0, 0, 0), t075=(1, -4, 2), t090=(3, -12, 5)), "rotation": _k(t060=g(0, 0, 0), t090=g(-25, 0, -35))},
         "nucleo": {"scale": _k(t015=(1, 1, 1), t035=(.8, .8, .8), t045=(1.15, 1.15, 1.15), t060=(1, 1, 1))},
         "gota": {"rotation": _k(t000=g(0, 0, 0), t045=g(0, 360, 0), t090=g(0, 540, 0))},
         "aro0": {"rotation": _k(t000=g(0, 0, 0), t090=g(0, 0, 540))},
         "aro1": {"rotation": _k(t000=g(0, 0, 0), t090=g(0, -450, 0))},
         "aro2": {"rotation": _k(t000=g(0, 0, 0), t090=g(360, 0, 180))}}
    for n in range(5):
        a = math.radians(-20 + 22 * (n - 2))
        B[f"cristal_{n}"] = {"position": _k(t035=(0, 0, 0), t045=(math.cos(a) * 1.2, math.sin(a) * 1.2, 0), t060=(0, 0, 0),
                                            t090=(math.cos(a) * 11, math.sin(a) * 11 + (n % 2) * 5, (n % 3 - 1) * 6)),
                             "rotation": _k(t060=g(0, 0, 0), t090=g(120, 90 * (n % 2), 60))}
    return {"loop": "hold_on_last_frame", "animation_length": .9, "bones": B}


YAW_TIRA = 30
