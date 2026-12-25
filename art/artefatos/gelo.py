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


def _aro(m, osso, c, R, esp, n, falhas, inclina):
    """arco de prata liso: um tom só por face (claro em cima, escuro embaixo), sem emendas"""
    T = _rot(-inclina[0], -inclina[1], inclina[2])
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
            cores[f] = hexc("f0f3f3" if ny > .45 else "8d949a" if ny < -.45 else "c6cccf")
        # o lado de fora/dentro da barra depende da direção dela: os dois recebem o tom do lado de fora
        lado = float((T @ radial)[1])
        cores["east"] = cores["west"] = hexc("e6eaeb" if lado > .45 else "9aa1a6" if lado < -.45 else "c6cccf")
        m.barra(osso, p(a0), p(a1), esp, esp, lambda f, u, v, W, H, k=cores: k[f])


# (raio, inclinação, falhas em n=12): um aro deitado, com o vão na frente, e dois em pé virados para lados opostos
ARO = ((5.8, (-64, 0, 6), (2, 3, 9)), (5.3, (6, 24, -10), (1, 7, 8)), (4.9, (-4, -26, 14), (4, 10, 11)))


def _aros(m, pai, c, k, n=12):
    for i, (R, inclina, falhas) in enumerate(ARO):
        m.osso(f"aro{i}_eixo", pai, c, inclina)
        m.osso(f"aro{i}", f"aro{i}_eixo", c)
        _aro(m, f"aro{i}", c, R * k, .8 * k, n, falhas, inclina)


def repouso():
    m = Modelo()
    m.osso("gota")
    _gota(m, "gota", (0, -.4, 0), .95)
    _aros(m, "art_raiz", (0, 0, 0), 1.0)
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


def GELO(f, q):
    """gelo contínuo, pintado pela posição na lua (a textura atravessa as caixas): borda de fora branca, miolo azulado,
    fio de dentro claro e placas de gelo sujo perto da junta, como no concept"""
    d = q[:2] / ESC - C[:2]
    r, ang = float(np.hypot(*d)), math.degrees(math.atan2(d[1], d[0]))
    veio = RO - r + math.sin(ang * .19) * .9 + math.sin(ang * .47 + 2) * .45          # quanto para dentro da borda
    col = "f6feff" if veio < 1.8 else "e0f6fb" if veio < 3.6 else "c6e8f2" if veio < 5.8 else "aed4e4" if veio < 7.6 else "eafafd"
    junta = min(abs(ang + 2), abs(ang + 36))
    mancha = kit.acaso("g", int((ang + 180) // 5), int(r // 1.6))
    if junta < 22 and mancha > .35 + junta / 40 and veio > 1.5: col = "8b969c" if mancha > .82 else "a3b2ba"
    elif mancha > .9: col = "f4fdfe"
    elif mancha < .07: col = "a9c6d4"
    c = hexc(col)
    return c if f in ("north", "south") else kit.tom(c, -.12)


def _gelo(m, osso, p0, p1, larg, prof, sobra=.6):
    m.barra(osso, p0, p1, larg, prof, _plano("cfe8f0"), sobra=sobra); m.mundo(GELO)


def _chifre(m, osso, a0, a1, largs):
    """braço do crescente, do ângulo a0 (junta, largo) ao a1 (ponta de 1 px): corpo e crista, sem degrau de cor"""
    n = len(largs)
    for i in range(n):
        t0, t1 = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        w = largs[i]; par = i % 2 * .25
        r = RO - w / 2 - (1 - w / 9) * 1.4
        _gelo(m, osso, _ponto(t0, r), _ponto(t1, r), w, 1.0 + w * .24 + par)
        if i < 3:
            _gelo(m, osso, _ponto(t0, r - w * .06), _ponto(t1, r - w * .06), w * .42, 2.6 + w * .4 - par, .2)


def _lascas(m, osso, lista):
    """degraus irregulares na borda de fora: (ângulo, quanto sai, meio arco, largura do braço ali)"""
    for n, (ang, sai, arco, w) in enumerate(lista):
        r = RO - (1 - w / 9) * 1.4 + sai - .9
        _gelo(m, osso, _ponto(ang - arco, r), _ponto(ang + arco, r), 1.8, .9 + .25 * (n % 3), 0)


def _pingente(m, osso, ang, r, comp, z):
    """pingente que cai (para -y); os grandes têm uma ponta mais fina"""
    p = _ponto(ang, r, z)
    larg = .55 + comp * .17
    if comp >= 3:
        m.cx(osso, p + (0, -comp * .28, 0), (larg, comp * .62, larg), _plano("e2f6fb"), giro=(0, 45, 0))
        m.cx(osso, p + (0, -comp * .76, 0), (larg * .48, comp * .48, larg * .48), _plano("c2e4f0"), giro=(0, 45, 0))
    else:
        m.cx(osso, p + (0, -comp * .5, 0), (larg, comp, larg), _plano("eefbfe"), giro=(0, 45, 0))


def _cristal(cor, borda):
    a, b = hexc(cor), hexc(borda)
    return lambda f, u, v, W, H: (b if W > 3 and H > 3 and (u == W - 1 or v == H - 1) else a, True)


def ataque():
    m = Modelo()
    m.osso("lua", "art_raiz", C)
    m.osso("lua_sup", "lua", _ponto(-6, RO - 3))
    m.osso("lua_inf", "lua", _ponto(-32, RO - 3))
    _chifre(m, "lua_sup", -2, 120, [9.0, 8.6, 7.4, 5.8, 4.0, 2.4, 1.0])
    _chifre(m, "lua_inf", -36, -152, [9.0, 8.2, 6.8, 5.2, 3.6, 2.2, 1.0])
    _lascas(m, "lua_sup", ((9, .9, 4.0, 9), (31, .6, 3.2, 8), (48, 1.0, 2.6, 7)))
    _lascas(m, "lua_inf", ((-46, .8, 3.2, 9), (-66, 1.05, 2.4, 8), (-84, .4, 3.6, 6)))
    # pingentes: na ponta de cima e por baixo do braço de cima; na borda de fora do braço de baixo
    for ang, dentro, comp, z in ((113, 1.6, 2.0, .3), (103, 2.6, 4.0, -.4), (92, 3.8, 5.0, .4), (80, 5.4, 3.0, -.3),
                                 (68, 6.4, 1.6, .5), (53, 7.8, 2.6, -.4)):
        _pingente(m, "lua_sup", ang, RO - dentro, comp, z)
    for ang, dentro, comp, z in ((-52, 1.0, 2.0, .6), (-68, .9, 3.0, -.5), (-80, 1.0, 1.0, .4), (-90, 1.0, 5.0, -.3),
                                 (-101, 1.2, 2.4, .5), (-112, 1.5, 3.6, -.4), (-125, 2.0, 1.4, .3), (-138, 2.4, 2.2, -.3)):
        _pingente(m, "lua_inf", ang, RO - dentro, comp, z)
    # a junta: blocos alongados de cristal quase branco, encaixados um no outro
    branco, azulado = _cristal("f2feff", "b8ecf6"), _cristal("d6f8fd", "8fdbee")
    for n, blocos in enumerate((((-5, 16.6, 14, 2.9, 4.6, -.5, branco), (-9, 13.6, -8, 2.2, 3.4, .7, azulado)),
                                ((-13, 18.0, -6, 2.8, 4.4, .6, azulado), (-15, 15.2, 4, 2.6, 3.8, -.9, branco)),
                                ((-22, 16.4, 8, 3.2, 5.0, .2, branco),),
                                ((-29, 18.2, -10, 2.7, 4.2, -.7, azulado), (-28, 14.4, 6, 2.4, 3.6, .8, branco)),
                                ((-35, 16.2, 12, 2.6, 4.2, .4, branco),))):
        b = m.osso(f"cristal_{n}", "lua", _ponto(blocos[0][0], blocos[0][1]))
        for ang, r, vira, larg, comp, z, tinta in blocos:
            m.cx(b, _ponto(ang, r, z), (larg, comp, larg * .9), tinta, giro=(0, 0, ang + vira))   # comprido no sentido do arco
    nucleo = C + (-3.0, 0.5, 0)
    m.osso("nucleo", "lua", nucleo)
    m.osso("gota", "nucleo", nucleo)
    _gota(m, "gota", tuple(nucleo), 1.75)
    _aros(m, "nucleo", tuple(nucleo), 1.85)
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
