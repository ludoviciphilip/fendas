"""Artefato do gelo (concept opção 1): gota dentro de três aros de prata partidos; ataque: lua crescente de gelo."""
import math
import numpy as np
from comum import Modelo, _rot, hexc, kit, rot_arquivo

ESC = .9   # escala final do ataque


def _plano(cor):
    c = hexc(cor)
    return lambda f, u, v, W, H: c


def _gota(m, osso, c, k):
    """gota: base redonda em degraus curtos e ponta fina; andares largos são duas caixas cruzadas (sem botões salientes)"""
    x, y, z = c
    for dy, l, h, cruz, tom in ((-2.55, 1.9, .6, False, "8fbcd4"), (-1.95, 3.0, .7, False, "a4cfe0"), (-.9, 3.7, 1.5, True, "bfe2ee"),
                                (.45, 3.1, 1.3, False, "d4eef6"), (1.6, 2.2, 1.1, False, "e2f6fb"), (2.6, 1.4, 1.0, False, "eefbfe"),
                                (3.5, .7, .9, False, "f8feff")):
        a = hexc(tom); b = kit.tom(a, .45)
        tinta = lambda f, u, v, W, H, a=a, b=b: (kit.tom(a, -.2) if f == "down" else b if (u + .5) / W + (v + .5) / H < .55 else a, True)
        if cruz:
            m.cx(osso, (x, y + dy * k, z), (l * k, h * k, l * .7 * k), tinta)
            m.cx(osso, (x, y + dy * k - .12, z), (l * .7 * k, h * k, l * k), tinta)
        else:
            m.cx(osso, (x, y + dy * k, z), (l * k, h * k, l * k), tinta)


# prata dos aros: (luz em cima, lado, sombra embaixo, lado alto, lado baixo)
PRATA = ("f0f3f3", "c6cccf", "8d949a", "e6eaeb", "9aa1a6")
PRATA_LUA = ("a4b2bd", "7b8a97", "52616e", "95a4b0", "62717e")   # mais escura que a lua, para a separar


def _aro(m, osso, c, R, esp, n, falhas, inclina, prata):
    """arco de prata liso: um tom só por face (claro em cima, escuro embaixo), sem emendas"""
    T = _rot(-inclina[0], -inclina[1], inclina[2])
    alto, meio, baixo, lado_alto, lado_baixo = prata
    for i in range(n):
        if i in falhas: continue
        a0 = 2 * math.pi * (i + (.1 if (i - 1) % n in falhas else -.04)) / n
        a1 = 2 * math.pi * (i + (.9 if (i + 1) % n in falhas else 1.04)) / n
        z = .11 * (i % 2)                  # alterna o plano para as emendas não piscarem
        p = lambda a: (c[0] + R * math.cos(a), c[1] + R * math.sin(a), c[2] + z)
        am = (a0 + a1) / 2
        tang = np.array((-math.sin(am), math.cos(am), 0.0)); radial = np.array((math.cos(am), math.sin(am), 0.0))
        cores = {}
        for f, nn in (("north", (0, 0, -1)), ("south", (0, 0, 1)), ("up", tang), ("down", -tang), ("east", radial), ("west", -radial)):
            ny = float((T @ np.array(nn, float))[1])
            cores[f] = hexc(alto if ny > .45 else baixo if ny < -.45 else meio)
        # o lado de fora/dentro da barra depende da direção dela: os dois recebem o tom do lado de fora
        lado = float((T @ radial)[1])
        cores["east"] = cores["west"] = hexc(lado_alto if lado > .45 else lado_baixo if lado < -.45 else meio)
        m.barra(osso, p(a0), p(a1), esp, esp, lambda f, u, v, W, H, k=cores: k[f])


# (raio, inclinação, falhas em n=12): um aro deitado, com o vão na frente, e dois em pé virados para lados opostos
ARO = ((5.8, (-64, 0, 6), (2, 3, 9)), (5.3, (6, 24, -10), (1, 7, 8)), (4.9, (-4, -26, 14), (4, 10, 11)))


def _aros(m, pai, c, k, esp, n=12, falhas=None, prata=PRATA):
    for i, (R, inclina, f) in enumerate(ARO):
        m.osso(f"aro{i}_eixo", pai, c, inclina)
        m.osso(f"aro{i}", f"aro{i}_eixo", c)
        _aro(m, f"aro{i}", c, R * k, esp, n, falhas[i] if falhas else f, inclina, prata)


def repouso():
    m = Modelo()
    m.osso("gota")
    _gota(m, "gota", (0, -.4, 0), .95)
    _aros(m, "art_raiz", (0, 0, 0), 1.0, .8)
    B = {"gota": {"position": [0, "math.sin(query.anim_time*90)*0.45", 0], "rotation": [0, "query.anim_time*45", 0]},
         "aro0": {"rotation": [0, 0, "query.anim_time*90"]},
         "aro1": {"rotation": [0, "query.anim_time*-135", "math.sin(query.anim_time*90)*10"]},
         "aro2": {"rotation": ["query.anim_time*90", 0, "query.anim_time*45"]}}
    return m.forma({"flutua": {"loop": True, "animation_length": 8.0, "bones": B}})


# ---------------------------------------------------------------- ataque: a lua
C = np.array((0.0, 26.0, 0.0))   # centro da lua
RO = 20.0                         # raio de fora
# braços: ângulo da junta, ângulo da ponta, largura de cada trecho (da junta à ponta) e camadas da seção de cada um
LARGS = (9.0, 8.0, 6.3, 4.5, 3.0, 1.9, 1.1)
CAMADAS = (3, 3, 3, 2, 2, 1, 1)
BRACOS = {"lua_sup": (-2, 126), "lua_inf": (-36, -166)}


def _ponto(ang, r, z=0.0, c=C):
    a = math.radians(ang)
    return c + (r * math.cos(a), r * math.sin(a), z)


def _largura(osso, ang):
    a0, a1 = BRACOS[osso]; n = len(LARGS)
    return float(np.interp((ang - a0) / (a1 - a0) * n, np.arange(n) + .5, LARGS))


def _fora(w):
    """raio da borda externa onde o braço tem a largura w: as pontas recolhem um pouco"""
    return RO - (1 - w / 9) * 1.5


def GELO(f, q):
    """gelo pintado pela posição na lua: borda de fora quase branca, miolo azul médio, ardósia só na borda de dentro e na junta;
    veios compridos que seguem a curva e atravessam as emendas"""
    d = q[:2] / ESC - C[:2]
    r, ang = float(np.hypot(*d)), math.degrees(math.atan2(d[1], d[0]))
    osso = "lua_sup" if -19 < ang < 165 else "lua_inf"
    w = _largura(osso, ang)
    t = (_fora(w) - r) / w                                   # 0 na borda de fora, 1 na de dentro
    t *= min(1.0, (w / 5.0))                                 # nas pontas fica só o claro
    junta = min(abs(ang - BRACOS["lua_sup"][0]), abs(ang - BRACOS["lua_inf"][0]))
    t += max(0.0, 1 - junta / 15) * .3
    t += math.sin(ang * .085) * .045 + math.sin(ang * .21 + 1) * .02
    col = "d6f7ff" if t < .24 else "ace0f6" if t < .46 else "7ebbe0" if t < .72 else "5a94bf" if t < .9 else "385d82"
    if .30 < t < .36 and math.sin(ang * .07 + .5) > -.55: col = "e8fcff"
    elif .54 < t < .60 and math.sin(ang * .09 + 2.4) > -.4: col = "b4e4f8"
    elif .76 < t < .81 and math.sin(ang * .06 + 4) > -.3: col = "86c0e2"
    c = hexc(col)
    return c if f in ("north", "south") else tuple(round(v * .9) for v in c)


def _braco(m, osso):
    """seção em cunha: lâmina fina na borda de fora, uma camada mais funda recuada e a nervura central, a mais grossa"""
    a0, a1 = BRACOS[osso]; n = len(LARGS)
    for i, (w, camadas) in enumerate(zip(LARGS, CAMADAS)):
        t0, t1 = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        T = (1.1 + (w - 1.1) / 7.9 * 5.6) + .14 * (i % 2)           # ~1 px na ponta, ~6 px junto ao meio
        r = _fora(w)
        for larg, funda, recuo in (((1, .3, .5), (.68, .66, .56), (.34, 1.0, .58)) if camadas == 3 else
                                   ((1, .42, .5), (.52, 1.0, .55)) if camadas == 2 else ((1, 1.0, .5),)):
            m.barra(osso, _ponto(t0, r - w * recuo), _ponto(t1, r - w * recuo), w * larg, max(1.1, T * funda),
                    _plano("c6e7f0"), sobra=.5 if larg == 1 else .25)
            m.mundo(GELO)


def _farpa(f, u, v, W, H):
    """recorta a caixa em ponta: larga na base, 1 texel na ponta"""
    ao_longo = (v + .5) / H                                  # 0 na ponta, 1 na base
    if f == "up" or (f in ("east", "west") and ao_longo < .75): return None
    if f in ("north", "south") and abs((u + .5) / W - .5) > .5 * ao_longo + .06: return None
    return hexc("d6f7ff") if f in ("north", "south") else hexc("ace0f6")


def _lascas(m, osso, angulos):
    """lascas cravadas na borda de fora, deitadas sobre a curva e apontadas para a ponta"""
    sentido = 1 if BRACOS[osso][1] > BRACOS[osso][0] else -1
    for n, ang in enumerate(angulos):
        w = _largura(osso, ang); k = .6 + .4 * w / 9
        base = _ponto(ang, _fora(w) - 1.2); ponta = _ponto(ang + sentido * (11 + 2 * (n % 2)) * k, _fora(w) + 1.15 * k)
        m.barra(osso, base, ponta, 2.5 * k, 1.3 * k + .15 * (n % 2), _farpa)


def _pingentes(m, osso, ang, dentro, grupo):
    """2 ou 3 pingentes juntos, na vertical: (deslocamento em x, comprimento, z), cada um grosso em cima e fino embaixo.
    `dentro`: pendura na borda de dentro (braço de cima) ou na de fora (braço de baixo)"""
    w = _largura(osso, ang)
    r = _fora(w) - (w - .3 if dentro else .7)
    base = _ponto(ang, r)
    for dx, comp, z in grupo:
        ang2 = ang - math.degrees(dx / (r * math.sin(math.radians(ang))))     # anda em x sobre o mesmo arco
        p = _ponto(ang2, r, z) if abs(math.sin(math.radians(ang))) > .5 else base + (dx, 0, z)
        larg = .55 + comp * .2
        m.cx(osso, p + (0, -comp * .24, 0), (larg, comp * .56, larg), _plano("c8f2ff"), giro=(0, 45, 0))
        m.cx(osso, p + (0, -comp * .75, 0), (larg * .42, comp * .56, larg * .42), _plano("98d4f0"), giro=(0, 45, 0))


def _cristal(cor, borda):
    a, b = hexc(cor), hexc(borda)
    return lambda f, u, v, W, H: (b if W > 3 and H > 3 and (u == W - 1 or v == H - 1) else a, True)


def ataque():
    m = Modelo()
    m.osso("lua", "art_raiz", C)
    m.osso("lua_sup", "lua", _ponto(-6, RO - 3))
    m.osso("lua_inf", "lua", _ponto(-32, RO - 3))
    _braco(m, "lua_sup")
    _braco(m, "lua_inf")
    _lascas(m, "lua_sup", (14, 40, 66))
    _lascas(m, "lua_inf", (-48, -74, -100))
    _pingentes(m, "lua_sup", 104, True, ((-.6, 5.8, .3), (.6, 2.4, -.4)))
    _pingentes(m, "lua_sup", 74, True, ((-1.1, 3.8, -.5), (0, 7.0, .4), (1.1, 2.2, -.2)))
    _pingentes(m, "lua_inf", -70, False, ((-.6, 4.4, .5), (.6, 1.9, -.4)))
    _pingentes(m, "lua_inf", -98, False, ((-1.1, 2.6, -.5), (0, 6.4, .4), (1.1, 3.8, -.3)))
    _pingentes(m, "lua_inf", -134, False, ((-.5, 4.4, .3), (.7, 2.2, -.3)))
    # a junta: blocos alongados de cristal quase branco, encaixados um no outro
    branco, azulado = _cristal("dcfbff", "a2e6f4"), _cristal("bdf1fa", "78d2ea")
    for n, blocos in enumerate((((-6, 16.6, 14, 2.9, 4.6, -.5, branco),),
                                ((-13, 18.0, -6, 2.8, 4.4, .6, azulado), (-15, 14.9, 4, 2.6, 3.8, -.9, branco)),
                                ((-21, 16.6, 8, 3.2, 5.0, .2, branco),),
                                ((-28, 17.6, -10, 2.7, 4.4, -.7, azulado),),
                                ((-34, 15.4, 12, 2.6, 4.2, .4, branco),))):
        b = m.osso(f"cristal_{n}", "lua", _ponto(blocos[0][0], blocos[0][1]))
        for ang, r, vira, larg, comp, z, tinta in blocos:
            m.cx(b, _ponto(ang, r, z), (larg, comp, larg * .9), tinta, giro=(0, 0, ang + vira))   # comprido no sentido do arco
    nucleo = C + (-3.0, 0.5, 0)
    m.osso("nucleo", "lua", nucleo)
    m.osso("gota", "nucleo", nucleo)
    _gota(m, "gota", tuple(nucleo), 1.75)
    _aros(m, "nucleo", tuple(nucleo), 1.85, .8 / ESC, 10, ((2, 7), (1, 6), (4, 9)), PRATA_LUA)
    return m.forma({"ataca": _clipe()}, escala=ESC)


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
