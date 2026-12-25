"""Artefato do fogo (concept opção 1): braseiro aberto com a tampa flutuando; ataque: serpente-dragão em S."""
import math
import numpy as np
from comum import Modelo, _rot, hexc, juntas, kit, liso, placa, rot_arquivo

ESCURA = placa("3d2a26", None, .1, 2)
FERRO = liso("4a3f3c")
PLACA = placa("3e2e2c", "54362c", .1, 4)
PRESA = liso("e8d2a8", False)
PONTA = placa("2e201f", None, .1, 5)


def _pedra(semente):
    """pedra marrom-acinzentada com manchas grandes de ferrugem, pintada pela posição (as manchas passam de uma caixa à outra)"""
    def p(f, q):
        cel = [math.floor((q[0] + q[1] * .4) / 2.5), math.floor(q[1] / 2.2), math.floor((q[2] - q[1] * .3) / 2.5)]
        r = kit.acaso("p", semente % 5, *cel)
        col = "9a5430" if r > .86 else "7e4a32" if r > .72 else "6c5d55" if r > .45 else "5d4e49"
        c = hexc(col)
        return kit.tom(c, .16) if f == "up" else kit.tom(c, -.35) if f == "down" else c
    return p


def _pedra_cx(m, osso, centro, tam, semente=0, giro=None, pivo=None):
    """pedra com fio claro em cima e linha escura embaixo de cada caixa: os degraus se leem"""
    m.cx(osso, centro, tam, FERRO, giro, pivo); m.mundo(_pedra(semente))
    c = m.caixas[-1]; base = c["tinta"]

    def p(f, u, v, W, H):
        col = base(f, u, v, W, H)
        if f in ("up", "down"): return col
        return kit.tom(col, -.5) if v == H - 1 else kit.tom(col, .2) if v == 0 else col
    c["tinta"] = p


def _chama(cor, ponta):
    a, b = hexc(cor), hexc(ponta)
    return lambda f, u, v, W, H: (b if f == "up" or (v + (u // 2) % 2) < H * .35 else a, True)


# ---------------------------------------------------------------- repouso
def repouso():
    m = Modelo()
    m.osso("lanterna", pivo=(0, 0, 0))
    _pedra_cx(m, "lanterna", (0, -5.35, 0), (4.8, .9, 4.8), 1)                      # pé que alarga
    _pedra_cx(m, "lanterna", (0, -4.75, 0), (2.8, .9, 2.8), 2)                      # três degraus que afinam para baixo
    for y, h, w, s in ((-3.75, 1.1, 4.8, 3), (-2.65, 1.2, 6.6, 4), (-1.5, 1.2, 8.2, 0)):
        _pedra_cx(m, "lanterna", (0, y, 0), (w, h, w * .58), s)
        _pedra_cx(m, "lanterna", (0, y - .11, 0), (w * .58, h, w), s)
    # boca: oito paredes em octógono, cada uma de uma altura (borda dentada)
    for i, topo in enumerate((0.0, -.8, .25, -.6, -.1, -.85, .15, -.5)):
        a = math.radians(i * 45)
        _pedra_cx(m, "lanterna", (-3.95 * math.sin(a), (-1.3 + topo) / 2 - .02 * i, 3.95 * math.cos(a)), (3.4, topo + 1.3, .95), i, giro=(0, i * 45, 0))
    for i, x, l, h in ((2, 1.0, 1.1, .8),):
        a = math.radians(i * 45)
        _pedra_cx(m, "lanterna", (-4.0 * math.sin(a), h / 2 + .1, 4.0 * math.cos(a) + x), (.85, h, l), i)
    m.osso("tampa", "lanterna", (0, 2.2, 0), (0, 0, 8))                             # flutua sobre o vaso
    for n, (y, w) in enumerate(((2.45, 7.4), (3.2, 5.6), (3.95, 3.9), (4.65, 2.3))):
        _pedra_cx(m, "tampa", (0, y, 0), (w, .75 - .02 * n, w), n)
    m.osso("argola", "tampa", (0, 4.9, 0), (0, 0, 14))
    m.cx("argola", (-.9, 5.1, 0), (.65, .7, .9), FERRO)
    m.cx("argola", (.9, 5.1, 0), (.65, .7, .9), FERRO)
    m.cx("argola", (0, 5.45, 0), (2.5, .65, 1.1), FERRO)
    m.osso("brasa", "lanterna", (0, -1.6, 0))
    m.cx("brasa", (0, -.55, 0), (3.8, 1.3, 3.8), _chama("b8360a", "de5208"))
    m.cx("brasa", (0, .35, 0), (2.5, 2.2, 2.5), _chama("fb9a12", "ffcc30"), giro=(0, 45, 0))
    m.cx("brasa", (.1, 1.15, -.1), (1.3, 2.7, 1.3), _chama("fff2a8", "fffbe6"))
    pedras = [(-6.0, 2.8, -.6, 1.3), (-6.4, -.6, .8, 1.6), (-4.8, -4.2, -1.6, 1.0), (5.6, 3.6, .6, 1.1), (6.6, .2, -.9, 1.3),
              (5.2, -3.8, 1.4, 1.7), (.8, 1.2, 6.4, 1.2), (-1.2, -2.6, -6.2, .9)]
    for n, (x, y, z, t) in enumerate(pedras):
        m.osso(f"pedra_{n}", m.osso(f"orbita_{n}"), (x, y, z))
        _pedra_cx(m, f"pedra_{n}", (x, y, z), (t, t, t), 40 + n, giro=(20 + 9 * n, 35 + 23 * n, 8 * n))
    B = {"lanterna": {"position": [0, "math.sin(query.anim_time*90)*0.5", 0], "rotation": [0, "math.sin(query.anim_time*45)*14", "math.sin(query.anim_time*90+40)*3"]},
         "argola": {"rotation": ["math.sin(query.anim_time*180)*12", 0, 0]},
         "tampa": {"position": [0, "math.sin(query.anim_time*135)*0.3", 0], "rotation": [0, "math.sin(query.anim_time*90)*7", 0]},
         "brasa": {"scale": ["1+math.sin(query.anim_time*360)*0.08", "1+math.sin(query.anim_time*540)*0.14", "1+math.sin(query.anim_time*360)*0.08"],
                   "rotation": [0, "query.anim_time*90", 0]}}
    for n in range(8):
        v = 45 if n % 3 else 90
        B[f"orbita_{n}"] = {"rotation": [0, f"query.anim_time*{v}", 0], "position": [0, f"math.sin(query.anim_time*135+{n * 47})*0.7", 0]}
        B[f"pedra_{n}"] = {"rotation": [f"query.anim_time*{45 * (1 + n % 3)}", f"query.anim_time*{-45 if n % 2 else 45}", 0]}
    return m.forma({"flutua": {"loop": True, "animation_length": 8.0, "bones": B}})


# ---------------------------------------------------------------- ataque: serpente
def PELE(f, u, v, W, H):
    """fogo em faixas contínuas, sem contorno: dorso vermelho-escuro, flanco laranja, barra de baixo quase amarela"""
    if f == "up": return hexc("96200a" if (v // 6) % 2 else "861c08")
    if f == "down": return (hexc("ffd448"), True)
    t = (v + .5) / H + ((u // 3) % 2) * .08 + ((u // 7) % 2) * .04
    if t < .22: return hexc("8a1c08")
    if t < .36: return hexc("bc3208")
    return (hexc("ee5c08" if t < .6 else "fb8410" if t < .8 else "ffb020" if t < .94 else "ffce40"), True)


def VENTRE(f, u, v, W, H):
    """escamas da barriga: listras atravessadas em amarelo-ouro"""
    return (hexc("ffac1c" if ((u if f in ("east", "west") else v) // 3) % 2 else "ffcc38"), True)


LINGUA = lambda f, u, v, W, H: (hexc("c82c08"), True)
OLHO = lambda f, u, v, W, H: ((hexc("ffee70"), True) if f in ("north", "east", "west") else hexc("2a1410"))

N = 13
COMP = [6.0] * 9 + [5.5, 5.0, 4.5, 4.0]
LARG = [8.2, 8.9, 9.4, 9.2, 8.7, 8.0, 7.2, 6.4, 5.6, 4.8, 4.0, 3.2, 2.3]
CAB = 1.45  # escala da cabeça
# da base da cabeça à ponta da cauda: pescoço alto, volta no chão atrás dele e cauda em gancho
REPOUSO = [(-8, 29, -9), (-8, 29, -3), (-7, 23, 1), (-7, 15, 0), (-6, 8, -4), (0, 5.6, -6), (9, 5.4, -2), (13, 6, 6), (18, 11, 7),
           (16, 18, 7), (20, 25, 7)]
ARMADO = [(-9, 34, 1), (-9, 32, 8), (-7, 24, 9), (-7, 15, 4), (-6, 8, -2), (0, 5.6, -4), (9, 5.4, 0), (13, 6, 8), (18, 11, 9),
          (16, 19, 9), (20, 26, 9)]
BOTE = [(-3, 16, -34), (-3, 21, -27), (-3, 21, -19), (-4, 14, -12), (-3, 7, -6), (2, 5.6, -2), (10, 5.4, 2), (13, 6, 10), (16, 11, 13),
        (14, 19, 13), (17, 26, 13)]
# (instante, pontos, direção do focinho, boca aberta em graus)
TEMPOS = [(0.0, REPOUSO, (-.55, -.12, -1), 22), (.15, REPOUSO, (-.55, -.12, -1), 26), (.35, ARMADO, (-.25, .2, -1), 44), (.40, None, None, 56),
          (.45, BOTE, (0, -.22, -1), 4), (.60, BOTE, (0, -.3, -1), 0), (.75, BOTE, (0, -.3, -1), 10), (.90, BOTE, (0, -.3, -1), 16)]
BOCA = 20  # abertura na pose de repouso do osso
CIMA = np.array((0.0, 1.0, 0.0))


def _un(v): return v / (np.linalg.norm(v) + 1e-9)


def _perp(v, d): return _un(v - d * np.dot(v, d))


def _giro(frente, costas, perto=None):
    """giro de modelagem que leva -Z à `frente` e +Y às `costas`; das soluções possíveis, a mais próxima de `perto`"""
    z = -_un(frente); y = _perp(costas, z); R = np.column_stack((np.cross(y, z), y, z))
    b = -math.asin(max(-1, min(1, R[2, 0]))); a = math.atan2(R[2, 1], R[2, 2]); c = math.atan2(R[1, 0], R[0, 0])
    sols = [np.degrees((-a, -b, c)), np.degrees((-(a + math.pi), -(math.pi - b), c + math.pi))]
    ref = np.zeros(3) if perto is None else np.array(perto)
    sols = [s + 360 * np.round((ref - s) / 360) for s in sols]
    return min(sols, key=lambda s: np.abs(s - ref).sum())


def _quadros(J, mira, perto=None):
    """giro de cada segmento e da cabeça: as costas seguem a curva sem torcer (transporte paralelo)"""
    dirs = [_un(J[i] - J[i + 1]) for i in range(N)]
    costas = _perp(np.array((0.0, .25, 1.0)), dirs[0]); ant = dirs[0]; G = []
    for i, d in enumerate(dirs):
        eixo = np.cross(ant, d); s = np.linalg.norm(eixo); c = float(np.dot(ant, d))
        if s > 1e-6:
            k = eixo / s; costas = costas * c + np.cross(k, costas) * s + k * np.dot(k, costas) * (1 - c)
        deitado = max(0.0, 1 - abs(d[1]) * 1.5)
        costas = _perp(_perp(costas, d) + 2.5 * deitado * _perp(CIMA, d), d); ant = d
        G.append(_giro(d, costas, None if perto is None else perto[i]))
    f = np.array(mira, float)
    G.append(_giro(f, CIMA, None if perto is None else perto[N]))
    return G


def ataque():
    m = Modelo()
    m.osso("corpo")
    J = juntas(REPOUSO, COMP)
    giros = _quadros(J, TEMPOS[0][2])
    for i in range(N):
        L, w = COMP[i], LARG[i]; p = J[i]
        nome = m.osso(f"seg_{i}", "corpo", p, giros[i])                # junta da frente; o corpo se estende para +z local
        meio = p + (0, 0, L / 2)
        par = i % 2 * .35
        m.cx(nome, meio, (w - par, w * .92 - par, L + 2.6 - par), PELE)
        if i < 11:
            m.cx(nome, meio + (0, -w * .4, 0), (w * .54 - par, w * .3, L + 1.8 - par), VENTRE)
            s = (6.6, 6.8, 7.0, 6.8, 6.4, 6.0, 5.6, 5.0, 4.6, 4.2, 3.6)[i]     # placa em pé, ponta inclinada para a cauda
            m.cx(nome, meio + (.15 * (-1) ** i, w * .46 - par / 2 + .5, .3), (1.4 + .2 * (i % 2), s, s), PLACA if i % 2 else PONTA, giro=(-55, 0, 0))
        if i in (1, 2, 3, 4, 5, 6, 7, 8):
            t = 1 if i % 2 else -1
            m.cx(nome, meio + (t * (w / 2 - par / 2), .4 - w * .08 * (i % 3), t * .5), (1.3, w * .3, L * .42), PLACA, giro=(18 * t, 0, 0))
    # ponta em gancho
    base = J[N - 1] + (0, 0, COMP[-1])
    for a, b, l in (((0, 0, 0), (0, 1.2, 2.6), 1.9), ((0, 1.0, 2.4), (0, 3.8, 2.8), 1.35), ((0, 3.6, 2.9), (0, 4.8, .9), .85)):
        m.barra(f"seg_{N - 1}", base + np.array(a), base + np.array(b), l, l, PELE, sobra=.5)

    # cabeça: pivô no pescoço, focinho para -z local
    cg = giros[N]; o = J[0]
    m.osso("cabeca", "corpo", o, cg)

    def cab(x, y, z, sx, sy, sz, tinta, giro=None, osso="cabeca", base=o):
        m.cx(osso, base + np.array((x, y, z)) * CAB, (sx * CAB, sy * CAB, sz * CAB), tinta, giro)

    def barra(a, b, l, p, tinta): m.barra("cabeca", o + np.array(a) * CAB, o + np.array(b) * CAB, l * CAB, p * CAB, tinta)

    cab(0, .7, -2.6, 7.2, 5.4, 5.8, PELE)               # crânio
    cab(0, .3, -6.6, 5.4, 3.8, 2.8, PELE)               # focinho em três degraus
    cab(0, .0, -8.9, 4.4, 3.0, 2.2, PELE)
    cab(0, -.2, -10.5, 3.4, 2.2, 1.4, PELE)
    cab(0, 2.2, -6.9, 2.2, .8, 2.8, PLACA)              # cana do nariz
    for s in (-1, 1):
        cab(s * 1.05, 1.25, -10.4, .9, .9, 1.0, PONTA)                            # narinas
        cab(s * 3.65, 1.5, -3.9, .45, .6, 1.7, OLHO)                              # olho estreito
        cab(s * 3.2, 2.45, -3.8, 1.6, 1.0, 3.6, PONTA, giro=(16, 0, s * -14))     # sobrancelha
        barra((s * 2.2, 3.0, -1.4), (s * 3.6, 4.9, 3.2), 1.7, 1.7, PONTA)         # chifre deitado para trás
        barra((s * 3.6, 4.8, 3.0), (s * 4.0, 5.4, 8.2), 1.05, 1.05, PLACA)
        barra((s * 3.3, .0, -.8), (s * 5.2, .8, 3.8), 1.0, 1.7, PLACA)            # barbatana da bochecha
        cab(s * 1.35, -1.65, -9.6, .45, 1.1, .45, PRESA)
        cab(s * 2.2, -1.75, -6.6, .4, .8, .4, PRESA)
    cab(0, 3.6, -1.6, 3.2, 1.2, 3.8, PLACA, giro=(-12, 0, 0))
    barra((0, 3.5, .2), (0, 5.8, 4.2), 1.1, 1.8, PONTA)
    boca = o + np.array((0, -1.7, -1.0)) * CAB
    m.osso("mandibula", "cabeca", boca, (BOCA, 0, 0))
    j = dict(osso="mandibula", base=boca)
    cab(0, -1.0, -3.0, 5.0, 1.8, 6.0, PELE, **j)
    cab(0, -1.1, -7.2, 3.4, 1.4, 2.8, VENTRE, **j)
    cab(0, .0, -4.0, 1.8, .6, 5.6, LINGUA, **j)
    cab(0, -2.1, -2.4, 2.8, .8, 3.2, PLACA, **j)                                   # queixo de pedra
    for s in (-1, 1):
        cab(s * 1.3, .2, -8.0, .4, .9, .4, PRESA, **j)

    return m.forma({"ataca": _clipe(J, giros, o)})


def _clipe(J0, giros, o0):
    B = {f"seg_{i}": {"rotation": {}, "position": {}, "scale": {}} for i in range(N)}
    B["cabeca"] = {"rotation": {}, "position": {}, "scale": {}}
    B["mandibula"] = {"rotation": {}}
    ant = giros
    for t, pts, mira, boca in TEMPOS:
        B["mandibula"]["rotation"][str(t)] = rot_arquivo((boca - BOCA, 0, 0))
        if pts is None: continue
        J = juntas(pts, COMP)
        ant = _quadros(J, mira, ant)
        for i, nome in enumerate([f"seg_{i}" for i in range(N)] + ["cabeca"]):
            cabeca = i == N
            pos = J[0] - o0 if cabeca else J[i] - J0[i]
            esc = 1.0
            if t >= .75:      # desfaz: os pedaços se soltam, sobem e encolhem, da cauda para a cabeça
                k = (t - .6) / .3; atraso = 0 if cabeca else i / N
                pos = pos + np.array([math.sin(i * 2.3) * 5, 3 + math.cos(i * 1.7) * 4, math.sin(i * 1.3) * 4]) * k
                esc = max(0.0, 1 - k * (.6 + .5 * atraso)) if t < .9 else 0.0
            B[nome]["rotation"][str(t)] = rot_arquivo([ant[i][k] - giros[i][k] for k in range(3)])
            B[nome]["position"][str(t)] = [round(float(v), 2) for v in pos]
            B[nome]["scale"][str(t)] = [round(esc, 2)] * 3
    B["art_raiz"] = {"scale": {"0.0": [0, 0, 0], "0.1": [1.08, 1.08, 1.08], "0.15": [1, 1, 1], "0.9": [1, 1, 1]}}
    return {"loop": "hold_on_last_frame", "animation_length": .9, "bones": B}


YAW_TIRA = 70
