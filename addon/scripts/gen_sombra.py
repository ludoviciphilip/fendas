#!/usr/bin/env python3
"""Entidade da Sombra Desobediente (magia/sombra.ts move por script): a silhueta do inimigo, feita de sombra viva.

É um desenho nosso com seis formas (vulto, esqueleto, aranha, creeper, quadrúpede, brutamontes) em vez de uma cópia do
bicho: assim não há saque, experiência, som nem chefe duplicado. fendas:forma escolhe qual aparece, fendas:porte o
tamanho, fendas:estado o clipe: 0 ronda, 1 surge, 2 golpe, 3 deboche, 4 some, 5 golpe errado.
Para não parecer um inimigo de verdade: preto-arroxeado chapado com fio violeta, barras rasgadas, fiapos que sobem,
poça de onde ela escorre e olhos claros de moleque. O impacto dos golpes é em 0,4 s (o instante do dano).
"""
import math

from ent_leve import RP, controlador, entidade, inteiro, w
from ent_pintada import Modelo, clipe, desenho

NOME = "sombra_desobediente"
CLIPES = ("ronda", "surge", "golpe", "deboche", "some", "errado")

FUNDO, BREU, MEIO = (10, 5, 17), (21, 11, 33), (31, 17, 48)
FIO, PONTA = (62, 39, 98), (110, 72, 164)
OLHO, OLHO2, BOCA = (240, 244, 255), (184, 160, 255), (176, 136, 240)

# quanto cada coluna de 1 px é comida de baixo para cima
RASGO = (0, 2, 4, 3, 0, 1, 3, 5, 1, 0, 2, 3)


def breu(fio="x+ x- y+", rasga=0, cor=BREU, costelas=False, boca=None):
    """um tom só, fio violeta (aceso, fraco) nas bordas do contorno e a barra comida em `rasga` px."""
    lados = [("xyz".index(c[0]), c[1]) for c in fio.split()]

    def p(t):
        x, y, z = t.p
        passo = 1 / t.ppu
        if rasga:
            if t.f == "down":
                return None
            if t.f != "up":
                a = x if t.f in ("north", "south") else z
                if y - t.lo[1] < min(rasga, RASGO[int(math.floor(a + 24)) % 12]):
                    return None
        if costelas and t.f not in ("up", "down"):
            k = int(t.hi[1] - y)
            if k % 2 == 1 and (abs(x) > 1.0 or t.f in ("east", "west")):
                return None
        if boca and t.f == "north":
            c = boca(x, y)
            if c:
                return c
        n = {"north": (2, "-"), "south": (2, "+"), "east": (0, "+"), "west": (0, "-"), "up": (1, "+"), "down": (1, "-")}[t.f]
        for eixo, s in lados:
            if eixo == n[0] or (t.W <= 2 and eixo != 1):
                continue
                continue
            d = t.hi[eixo] - t.p[eixo] if s == "+" else t.p[eixo] - t.lo[eixo]
            if d < passo:
                return (FIO, True)
        if t.f == "down":
            return FUNDO
        return MEIO if t.f == "up" else cor
    return p


def chama(linhas):
    """fiapo de sombra: plano recortado, ponta mais clara."""
    def p(t):
        u = t.u if t.f in ("north", "east") else t.W - 1 - t.u
        ch = linhas[min(len(linhas) - 1, t.v * len(linhas) // t.H)][min(len(linhas[0]) - 1, u * len(linhas[0]) // t.W)]
        return {"#": BREU, "o": (FIO, True), "*": (PONTA, True)}.get(ch)
    return p


LINGUA = ("...*..", "..*o..", "..o#..", "..o##.", ".o###.", ".o###o", "o####o", "o####o")
CACHO = (".**...", "*..o..", "...o#.", "..o##.", ".o###.", ".o###o", "o####o", "o####o")


def poca(raio):
    """a poça de onde ela escorre: beirada ondulada com fio violeta."""
    def p(t):
        x, _, z = t.p
        cx, cz = (t.lo[0] + t.hi[0]) / 2, (t.lo[2] + t.hi[2]) / 2
        ang, d = math.atan2(z - cz, x - cx), math.hypot(x - cx, z - cz)
        r = raio * (.76 + .13 * math.sin(3 * ang + 1) + .11 * math.sin(7 * ang))
        if d > r:
            return None
        if d > r - 1.0:
            return FIO
        return FUNDO if d < r * .6 else BREU
    return p


def olho(lado, grande=False):
    """olho claro de moleque: pálpebra caída para o nariz (lado +1 = olho direito da criatura, à esquerda de quem vê)."""
    mapa = ("OO....", "OOOO..", "OOOOOO", ".ooOO.") if not grande else (".OOOO.", "OOOOOO", "OOOOOO", ".oooo.")
    if lado < 0:
        mapa = tuple(l[::-1] for l in mapa)
    return desenho(mapa, {"O": (OLHO, True), "o": (OLHO2, True)})


RISO = ("M..........M", "MM........MM", ".MMMMMMMMMM.", "..MM.MM.MM..")
m = Modelo()
m.osso("sombra", [0, 0, 0])


def olhos(cabeca, y, z, afasta=1.0, larg=2.6, alt=1.8, grande=False):
    for s in (1, -1):
        x0 = afasta if s > 0 else -afasta - larg
        dy = .5 if s < 0 and not grande else 0  # um olho mais alto que o outro
        m.caixa(cabeca, x0, y + dy, z - .15, larg, alt, .1, olho(s, grande), ppu=2, faces=("north",))


def riso(cabeca, f, y, z, larg=6.0):
    n = m.osso(f"f{f}_riso", [0, y, z], cabeca)
    m.caixa(n, -larg / 2, y - 1.0, z - .3, larg, 2.0, .1, desenho(RISO, {"M": (BOCA, True)}), ppu=2, faces=("north",))


def fiapo(nome, pai, x, y, z, larg, alt, mapa=LINGUA, deitado=False):
    n = m.osso(nome, [x, y, z], pai)
    if deitado:  # plano de lado (crina)
        m.caixa(n, x - .1, y, z - larg / 2, .2, alt, larg, chama(mapa), faces=("east", "west"))
    else:
        m.caixa(n, x - larg / 2, y, z - .1, larg, alt, .2, chama(mapa), faces=("north", "south"))


def chao(f, raio, z=0.0, sx=1.0, sz=1.0):
    n = m.osso(f"f{f}_poca", [0, 0, z], "sombra")
    m.caixa(n, -raio * sx, 0, z - raio * sz, 2 * raio * sx, .25, 2 * raio * sz, poca(raio * max(sx, sz)), faces=("up",))


def bipede(f, *, cab, tronco, braco, perna, h_perna, h_tronco, ossudo=False, bruto=False):
    """pernas plantadas em `sombra`; tronco, cabeça e braços (com antebraço) no corpo, que balança."""
    cx, cy, cz = cab
    tx, tz = tronco
    bx, bz = braco
    ombro = h_perna + h_tronco
    corpo = m.osso(f"f{f}_corpo", [0, h_perna, 0], "sombra")
    for s, n in ((1, "d"), (-1, "e")):
        px = s * (perna[0] / 2 + (.7 if not bruto else 1.6))
        p = m.osso(f"f{f}_perna_{n}", [px, h_perna, 0], "sombra")
        m.caixa(p, px - perna[0] / 2, 0, -perna[1] / 2, perna[0], h_perna, perna[1], breu("x+" if s > 0 else "x-", rasga=4))
        if ossudo:  # joelho e pé de osso
            m.caixa(p, px - 1.6, h_perna * .45, -1.6, 3.2, 2, 3.2, breu("x+ x- y+"))
            m.caixa(p, px - 1.3, 0, -2.6, 2.6, 1.2, 3.0, breu("x+ x- y+"))
    if ossudo:
        m.caixa(corpo, -3.5, h_perna - .5, -1.5, 7, 2.5, 3, breu("x+ x- y+"))
        m.caixa(corpo, -1, h_perna + 2, -.5, 2, h_tronco - 6, 2, breu("x+ x-"))
        m.caixa(corpo, -4, ombro - 7.5, -tz / 2, 8, 7, tz, breu("x+ x-", costelas=True))
        m.caixa(corpo, -5, ombro - 1, -1.5, 10, 1.6, 3, breu("x+ x- y+"))
    elif bruto:
        m.caixa(corpo, -5.5, h_perna - 1, -3.5, 11, 6, 7, breu("x+ x-", rasga=3))
        m.caixa(corpo, -tx / 2, h_perna + 4.5, -tz / 2, tx, h_tronco - 4.5, tz, breu("x+ x- y+", rasga=2))
        m.caixa(corpo, -tx / 2 + 2, ombro - 1, -1, tx - 4, 3.5, tz / 2 + 1, breu("x+ x- y+"))  # corcunda
    else:
        m.caixa(corpo, -tx / 2, h_perna + 3, -tz / 2, tx, h_tronco - 3, tz, breu("x+ x- y+"))
        m.caixa(corpo, -tx / 2 - .5, h_perna - 2, -tz / 2 - .4, tx + 1, 6, tz + .8, breu("x+ x-", rasga=4))  # barra
    frente = -(tz / 2 - 1) if bruto else 0.0
    y0 = ombro - 2.5 if bruto else ombro
    cabeca = m.osso(f"f{f}_cabeca", [0, y0, frente], corpo)
    z0 = frente - cz / 2 - (2 if bruto else 0)
    if ossudo:
        m.caixa(cabeca, -cx / 2, y0 + 2, -cz / 2, cx, cy - 2, cz, breu("x+ x- y+"))
        dentes = lambda x, y: FUNDO if y < y0 + 2.6 and int(x + 10) % 2 else None
        m.caixa(cabeca, -cx / 2 + 1, y0 - .2, -cz / 2, cx - 2, 2.2, cz - 2, breu("x+ x-", boca=dentes))
    else:
        m.caixa(cabeca, -cx / 2, y0, z0, cx, cy, cz, breu("x+ x- y+"))
        if not bruto:
            m.caixa(cabeca, -cx / 2 + 1.2, y0 + cy, z0 + 1, cx - 2.4, 1.3, cz - 2, breu("x+ x- y+"))
    olhos(cabeca, y0 + cy * .42, z0, .8 if ossudo else 1.0, 2.4 if bruto else 2.8, 1.6 if bruto else 2.0)
    riso(cabeca, f, y0 + cy * (.1 if ossudo else .2), z0)
    for s, n in ((1, "d"), (-1, "e")):
        ax = s * (tx / 2 + bx / 2 - (-.6 if ossudo else .2))
        cima = ombro - .5
        comp = (h_tronco + 2) / 2 + (1.5 if bruto else 0)
        a = m.osso(f"f{f}_braco_{n}", [ax, cima - 1, 0], corpo)
        b = m.osso(f"f{f}_ante_{n}", [ax, cima - comp, 0], a)
        fora = f"x{'+' if s > 0 else '-'}"
        m.caixa(a, ax - bx / 2, cima - comp, -bz / 2, bx, comp, bz, breu(fora + " y+"))
        if ossudo:
            m.caixa(b, ax - .8, cima - 2 * comp + 2, -.8, 1.6, comp - 2, 1.6, breu("x+ x-"))
            m.caixa(b, ax - 1.5, cima - 2 * comp - .5, -1.2, 3, 3, 2.4, breu("x+ x- y+", rasga=2))
        elif bruto:
            m.caixa(b, ax - bx / 2 - .5, cima - 2 * comp + 4, -bz / 2 - .5, bx + 1, comp - 4, bz + 1, breu("x+ x- y+"))
            m.caixa(b, ax - bx / 2 - 1.2, cima - 2 * comp - 2, -bz / 2 - 1.2, bx + 2.4, 6.5, bz + 2.4, breu("x+ x- y+", rasga=2))
        else:
            m.caixa(b, ax - bx / 2 + .2, cima - 2 * comp + 2, -bz / 2 + .2, bx - .4, comp - 2, bz - .4, breu(fora))
            m.caixa(b, ax - bx / 2 - .3, cima - 2 * comp - 1, -bz / 2 - .3, bx + .6, 4, bz + .6, breu("x+ x-", rasga=3))
    return corpo, cabeca, y0 + cy


# ---------------- 0 vulto: cacho na cabeça, manto rasgado
chao(0, 9)
c, k_, topo = bipede(0, cab=(9, 8, 8), tronco=(8, 5), braco=(3.2, 3.6), perna=(3.4, 4), h_perna=10, h_tronco=11)
fiapo("f0_chama_a", k_, .5, topo + 1, 0, 6, 8, CACHO)
fiapo("f0_chama_b", c, 4.8, 20, 1.5, 4, 6)
fiapo("f0_chama_c", c, -4.8, 20, 1.5, 4, 5)
# ---------------- 1 esqueleto: costelas vazadas, caveira com dentes
chao(1, 7.5)
c, k_, topo = bipede(1, cab=(8.5, 9, 8), tronco=(8, 4.5), braco=(1.8, 1.8), perna=(1.8, 2), h_perna=12, h_tronco=11, ossudo=True)
fiapo("f1_chama_a", k_, -1.5, topo - .3, 0, 4, 6)
fiapo("f1_chama_b", c, 4.6, 23, 1, 3, 5)
# ---------------- 5 brutamontes: ombros enormes, cabeça afundada, punhos até o joelho
chao(5, 14, sz=.8)
c, k_, topo = bipede(5, cab=(8, 7, 7), tronco=(17, 10), braco=(5, 6), perna=(5.6, 6), h_perna=8, h_tronco=16, bruto=True)
fiapo("f5_chama_a", c, 6.5, 24, 1, 6, 8)
fiapo("f5_chama_b", c, -6.5, 24, 1, 6, 7, CACHO)
fiapo("f5_chama_c", c, 0, 27, 3, 5, 6)

# ---------------- 2 aranha: abdome alto, pernas dobradas em arco até o chão
chao(2, 12, z=1)
corpo = m.osso("f2_corpo", [0, 8, 0], "sombra")
m.caixa(corpo, -6, 5, 1, 12, 9, 11, breu("x+ x- y+ z+"))
m.caixa(corpo, -3, 6, -3, 6, 5, 5, breu("x+ x-"))
fiapo("f2_chama_a", corpo, 0, 13.6, 7, 6, 7, CACHO, deitado=True)
cab = m.osso("f2_cabeca", [0, 8, -3], corpo)
m.caixa(cab, -4.5, 4.5, -11, 9, 8, 8, breu("x+ x- y+"))
olhos(cab, 8.2, -11, .7, 3.0, 2.2)
for s in (1, -1):  # o segundo par, pequeno, e as presas
    mapa = ("oOo.", "OOOo") if s > 0 else (".oOo", "oOOO")
    m.caixa(cab, .9 if s > 0 else -2.9, 11.0, -11.15, 2.0, 1.2, .1, desenho(mapa, {"O": (OLHO, True), "o": (OLHO2, True)}),
            ppu=2, faces=("north",))
    m.caixa(cab, 1.2 if s > 0 else -3.0, 1.8, -10.6, 1.8, 2.8, 1.6, breu("x+ x-", rasga=2))
riso(cab, 2, 6.4, -11)
FEMUR, ELEV, DESCE = 8.0, 38.0, 74.0
for s, n in ((1, "d"), (-1, "e")):
    for i, (z, ang) in enumerate(((-2.0, 48), (0.0, 18), (2.0, -14), (4.0, -44))):
        raiz = (s * 3.5, 8.0, z)
        giro = m.osso(f"f2_perna_{n}{i}", raiz, "sombra", (0, s * ang, 0))
        fem = m.osso(f"f2_femur_{n}{i}", raiz, giro, (0, 0, s * ELEV))
        x0 = raiz[0] if s > 0 else raiz[0] - FEMUR
        m.caixa(fem, x0, 7.0, z - 1.1, FEMUR, 2, 2.2, breu("y+"))
        joelho = (raiz[0] + s * FEMUR, 8.0, z)
        tib = m.osso(f"f2_tibia_{n}{i}", joelho, fem, (0, 0, -s * (ELEV + DESCE)))
        comp = (8.0 + FEMUR * math.sin(math.radians(ELEV))) / math.sin(math.radians(DESCE))
        x0 = joelho[0] if s > 0 else joelho[0] - comp
        m.caixa(tib, x0, 7.2, z - .8, comp, 1.6, 1.6, breu("y+"))

# ---------------- 3 creeper: alto, sem braços, a carranca apagada no rosto
chao(3, 9)
corpo = m.osso("f3_corpo", [0, 6, 0], "sombra")
m.caixa(corpo, -4, 5, -2.5, 8, 14, 5, breu("x+ x-"))
cab = m.osso("f3_cabeca", [0, 18, 0], corpo)


def carranca(x, y):
    u, v = int(math.floor(x + 4)), int(math.floor(26 - y))
    linhas = ("........", "........", "........", "........", "...##...", "..####..", "..####..", "..#..#..")
    return (66, 42, 104) if 0 <= u < 8 and 0 <= v < 8 and linhas[v][u] == "#" else None


m.caixa(cab, -4.5, 18, -4.5, 9, 9, 9, breu("x+ x- y+", boca=lambda x, y: carranca(x, y - .5)))
olhos(cab, 22.6, -4.5, 1.0, 2.6, 2.6, grande=True)
for s in (1, -1):  # pupilas tortas: cada olho para um lado
    m.caixa(cab, 1.3 if s > 0 else -2.5, 23.2 + (.6 if s < 0 else 0), -4.8, 1.2, 1.2, .1, lambda t: (FUNDO, True), ppu=2,
            faces=("north",))
riso(cab, 3, 20.4, -4.6)
fiapo("f3_chama_a", cab, 1, 26.8, 0, 5, 7, CACHO)
fiapo("f3_chama_b", corpo, 4.6, 14, 1, 3, 6)
fiapo("f3_chama_c", corpo, -4.6, 13, 1, 3, 5)
for n, x, z in (("d", 2.2, -4), ("e", -2.2, -4), ("d2", 2.2, 4), ("e2", -2.2, 4)):
    p = m.osso(f"f3_perna_{n}", [x, 6, z * .5], "sombra")
    m.caixa(p, x - 2, 0, z - 2.5, 4, 6.5, 5, breu("x+ x- y+", rasga=2))

# ---------------- 4 quadrúpede: lombo com crina de fiapos, focinho com mandíbula e orelhas em pé
chao(4, 13, z=-1, sx=.75)
corpo = m.osso("f4_corpo", [0, 11, 3], "sombra")
m.caixa(corpo, -4.5, 8, -2, 9, 8, 11, breu("x+ x- y+ z+", rasga=2))
m.caixa(corpo, -5.5, 8, -8, 11, 10, 7, breu("x+ x- y+", rasga=3))
for i, (z, y, alt) in enumerate(((-5, 17.6, 7), (-.5, 15.6, 6), (4, 15.6, 5))):
    fiapo(f"f4_chama_{'abc'[i]}", corpo, 0, y, z, 6, alt, LINGUA if i % 2 else CACHO, deitado=True)
rabo = m.osso("f4_rabo", [0, 14, 9], corpo, (-35, 0, 0))
m.caixa(rabo, -1.2, 12.8, 9, 2.4, 2.4, 7, breu("x+ x- y+"))
fiapo("f4_chama_r", rabo, 0, 14.6, 14.5, 6, 6, CACHO, deitado=True)
cab = m.osso("f4_cabeca", [0, 15, -7], corpo)
m.caixa(cab, -4.5, 13, -13, 9, 8, 7, breu("x+ x- y+"))
m.caixa(cab, -2.5, 14.2, -18, 5, 3.2, 5,
        breu("x+ x- y+", boca=lambda x, y: (PONTA, True) if y < 15.2 and int(x + 10) % 2 == 0 else None))
for s in (1, -1):
    m.caixa(cab, 2 if s > 0 else -4.5, 21, -10, 2.5, 2.5, 1.5, breu("x+ x- y+"))
    m.caixa(cab, 3 if s > 0 else -4.5, 23.5, -10, 1.5, 2, 1.5, breu("x+ x- y+"))
olhos(cab, 17.3, -13, .9, 2.8, 2.0)
queixo = m.osso("f4_queixo", [0, 14, -12], cab)
m.caixa(queixo, -2, 12.4, -17.4, 4, 1.8, 5, breu("x+ x-"))
riso(cab, 4, 14.0, -18.0, 4.6)
for n, x, z in (("braco_d", 3.4, -5.5), ("braco_e", -3.4, -5.5), ("perna_d", 3.0, 6.5), ("perna_e", -3.0, 6.5)):
    p = m.osso(f"f4_{n}", [x, 10, z], "sombra")
    m.caixa(p, x - 1.6, 0, z - 1.6, 3.2, 10.5, 3.2, breu("x+" if x > 0 else "x-", rasga=4))

m.grava(NOME, 5, 4)

entidade(NOME, {"fendas:estado": inteiro(5), "fendas:forma": inteiro(5),
                "fendas:porte": {"type": "float", "range": [0.5, 2.0], "default": 1.0, "client_sync": True}})


# ================================================================ clipes
BIPEDES = (0, 1, 5)
CHAMAS = [n for n in m.ossos if "_chama_" in n]
PERNAS_ARANHA = [f"f2_perna_{s}{i}" for s in "de" for i in range(4)]
Z, UM = (0, 0, 0), (1, 1, 1)


def ciclo(t, valores):
    """valores igualmente espaçados, voltando ao primeiro."""
    n = len(valores)
    return {round(t * i / n, 3): valores[i % n] for i in range(n + 1)}


# ---- ronda: o corpo respira sobre as pernas plantadas, os fiapos lambem o ar, a poça pulsa
ronda = {}
for i, n in enumerate(CHAMAS):
    s = 1 if i % 2 else -1
    ronda[n] = {"r": ciclo(1.2, [(0, 0, 14 * s), Z, (0, 0, -14 * s), Z]),
                "s": ciclo(1.2, [UM, (.85, 1.25, 1), (1, .9, 1), (1.1, 1.1, 1)])}
for f in range(6):
    ronda[f"f{f}_poca"] = {"s": ciclo(1.2, [UM, (1.07, 1, .96), UM, (.95, 1, 1.06)])}
    ronda[f"f{f}_corpo"] = {"p": ciclo(1.2, [Z, (0, .9, 0)])}
for f in BIPEDES:
    abre = 14 if f == 5 else 10
    ronda[f"f{f}_cabeca"] = {"r": ciclo(1.2, [(0, 0, 4), (0, 0, 9), (0, 0, 4), (0, 0, -2)])}
    for s, n in ((1, "d"), (-1, "e")):
        a, b = (-8, 0, s * abre), (10, 0, s * (abre + 5))
        ronda[f"f{f}_braco_{n}"] = {"r": ciclo(1.2, [a, b] if s > 0 else [b, a])}
        ronda[f"f{f}_ante_{n}"] = {"r": ciclo(1.2, [(14, 0, 0), (4, 0, -s * 6)])}
for i, n in enumerate(PERNAS_ARANHA):
    ronda[n] = {"r": ciclo(1.2, [Z, (0, 0, 5 if i % 2 else -2), Z, (0, 0, -2 if i % 2 else 5)])}
ronda["f2_cabeca"] = {"r": ciclo(1.2, [(0, 0, -7), (0, 0, 7)])}
ronda["f3_cabeca"] = {"r": ciclo(1.2, [(0, 8, 8), (0, -8, -8)])}
ronda["f4_cabeca"] = {"r": ciclo(1.2, [(4, 0, 6), (-4, 0, -6)])}
ronda["f4_rabo"] = {"r": ciclo(1.2, [(0, 25, 0), (0, -25, 0)])}

# ---- surge: sobe de dentro da poça
surge = {"sombra": {"s": {0: (1.5, .04, 1.5), .2: (.75, .9, .75), .35: (.88, 1.2, .88), .48: (1.08, .93, 1.08), .6: UM}}}
for f in range(6):
    surge[f"f{f}_poca"] = {"s": {0: UM, .35: (1.5, 1, 1.5), .6: UM}}

# ---- golpe: arma até 0,25, bate em 0,4 (o instante do dano), segura um quadro e volta
ARMA, BATE, SEGURA, FIM = .25, .4, .45, .5


def k(prep, bate, volta=Z, base=Z):
    return {0: base, ARMA: prep, .33: prep, BATE: bate, SEGURA: bate, FIM: volta}


golpe = {}
for f in (0, 1):
    golpe.update({
        f"f{f}_braco_d": {"r": k((160, 0, -38), (82, 0, -6), (40, 0, 0)), "s": k(UM, (1.3, 1.35, 1.3), UM, UM)},
        f"f{f}_ante_d": {"r": k((15, 0, 0), Z, (10, 0, 0))},
        f"f{f}_braco_e": {"r": k((40, 0, -25), (-45, 0, -30))},
        f"f{f}_corpo": {"r": k((8, -35, 0), (-16, 28, 0), (-6, 10, 0))},
        f"f{f}_cabeca": {"r": k((-6, 28, 0), (8, -22, 0))},
    })
golpe.update({  # os dois punhos por cima da cabeça e para o chão
    "f5_braco_d": {"r": k((162, 0, -26), (78, 0, -4), (30, 0, 6)), "s": k(UM, (1.2, 1.2, 1.2), UM, UM)},
    "f5_braco_e": {"r": k((162, 0, 26), (78, 0, 4), (30, 0, -6)), "s": k(UM, (1.2, 1.2, 1.2), UM, UM)},
    "f5_ante_d": {"r": k((30, 0, 0), (-8, 0, 0))},
    "f5_ante_e": {"r": k((30, 0, 0), (-8, 0, 0))},
    "f5_corpo": {"r": k((16, 0, 0), (-26, 0, 0), (-8, 0, 0)), "p": k((0, 1.5, 0), (0, -1.5, 0))},
    "f5_cabeca": {"r": k((-10, 0, 0), (22, 0, 0))},
})
# a aranha empina, avança e desce as patas da frente
golpe["f2_corpo"] = {"r": k((30, 0, 0), (-12, 0, 0)), "p": k((0, 2, 2), (0, -1, -5))}
for s, n in ((1, "d"), (-1, "e")):
    golpe[f"f2_perna_{n}0"] = {"r": k((0, 0, s * 75), (0, s * 34, -s * 12)), "p": k((0, 2, 1), (0, 0, -5)),
                               "s": k(UM, (1.3, 1.1, 1.1), UM, UM)}
    golpe[f"f2_tibia_{n}0"] = {"r": k((0, 0, s * 30), (0, 0, s * 42))}
    golpe[f"f2_perna_{n}1"] = {"r": k((0, 0, s * 20), (0, s * 22, 0)), "p": k(Z, (0, 0, -4))}
    golpe[f"f2_perna_{n}2"] = {"p": k(Z, (0, 0, -3))}
    golpe[f"f2_perna_{n}3"] = {"p": k(Z, (0, 0, -3))}
# o creeper joga o corpo para trás e dá a cabeçada
golpe["f3_corpo"] = {"r": k((24, 0, 0), (-38, 0, 0), (-10, 0, 0)), "p": k((0, -1, 2), (0, 0, -6), (0, 0, -2)),
                     "s": k((1.15, .85, 1.15), (.9, 1.18, .9), UM, UM)}
golpe["f3_cabeca"] = {"r": k((12, 0, 0), (26, 0, 0)), "s": k(UM, (1.25, 1.25, 1.25), UM, UM)}
for n in ("d", "e"):
    golpe[f"f3_perna_{n}"] = {"r": k((-14, 0, 0), (24, 0, 0))}
# o quadrúpede agacha e dá o bote de boca aberta, fechando no impacto
golpe["f4_corpo"] = {"r": k((14, 0, 0), (-8, 0, 0)), "p": k((0, -2, 3), (0, 1.5, -6), (0, 0, -2))}
golpe["f4_cabeca"] = {"r": k((30, 0, 0), (-14, 0, 0)), "s": k(UM, (1.25, 1.25, 1.25), UM, UM)}
golpe["f4_queixo"] = {"r": {0: Z, ARMA: (-42, 0, 0), .36: (-55, 0, 0), BATE: (4, 0, 0), SEGURA: (4, 0, 0), FIM: Z}}
for n in ("d", "e"):
    golpe[f"f4_braco_{n}"] = {"r": k((-20, 0, 0), (42, 0, 0), (14, 0, 0)), "p": k((0, 0, 2), (0, 1.5, -6), (0, 0, -2))}
    golpe[f"f4_perna_{n}"] = {"r": k((14, 0, 0), (-28, 0, 0), (-8, 0, 0)), "p": k((0, 0, 2), (0, .5, -4), (0, 0, -1))}
golpe["f4_rabo"] = {"r": k((30, 0, 0), (-10, 0, 0))}

# ---- deboche: mãos na cintura, balança a cabeça, quadril de lado e sorriso torto
A, B, C, D, E = .12, .28, .44, .6, .8


def vai(a, b):
    """entra em 0,12, balança a/b/a/b e solta no fim."""
    return {0: Z, A: a, B: b, C: a, D: b, E: Z}


def fica(v):
    return {0: Z, A: v, D: v, .7: v, E: Z}


def vai_s(a):
    return {0: UM, A: a, B: UM, C: a, D: UM, E: UM}


deboche = {}
for f in range(6):
    deboche[f"f{f}_poca"] = {"s": {0: UM, .4: (1.12, 1, 1.12), E: UM}}
for f in BIPEDES:
    abre, dobra = (38, 98) if f == 5 else (52, 112)
    for s, n in ((1, "d"), (-1, "e")):
        deboche[f"f{f}_braco_{n}"] = {"r": fica((-10, 0, s * abre))}
        deboche[f"f{f}_ante_{n}"] = {"r": fica((14, 0, -s * dobra))}
    deboche[f"f{f}_corpo"] = {"r": vai((8, 0, -9), (8, 0, 9)), "p": vai((-1.6, 0, 0), (1.6, 0, 0))}
    deboche[f"f{f}_cabeca"] = {"r": vai((6, 14, 24), (6, -14, -24))}
deboche["f2_corpo"] = {"r": vai((6, 0, 14), (6, 0, -14)), "p": vai((-1.5, 2.5, 0), (1.5, 2.5, 0))}
deboche["f2_cabeca"] = {"r": vai((0, 0, 26), (0, 0, -26))}
deboche["f2_perna_d0"] = {"r": vai((0, -20, 85), (0, 10, 45))}
deboche["f2_perna_e0"] = {"r": vai((0, -10, -45), (0, 20, -85))}
deboche["f3_corpo"] = {"r": vai((0, 0, -14), (0, 0, 14)), "s": vai_s((1.1, .9, 1.1))}
deboche["f3_cabeca"] = {"r": vai((4, 18, 30), (4, -18, -30))}
for n, s in (("d", 1), ("e", -1), ("d2", -1), ("e2", 1)):
    deboche[f"f3_perna_{n}"] = {"p": vai((0, max(0, s) * 2.5, 0), (0, max(0, -s) * 2.5, 0))}
deboche["f4_corpo"] = {"r": fica((22, 0, 0)), "p": fica((0, -2.5, 0))}
deboche["f4_cabeca"] = {"r": vai((-16, 12, 28), (-16, -12, -28))}
deboche["f4_queixo"] = {"r": vai((-28, 0, 0), (-6, 0, 0))}
deboche["f4_rabo"] = {"r": vai((0, 55, 0), (0, -55, 0))}
for n in ("d", "e"):
    deboche[f"f4_perna_{n}"] = {"r": fica((72, 0, 0)), "p": fica((0, -3, 0))}

# ---- some: amolece e escorre de volta
some = {"sombra": {"s": {0: UM, .15: (.9, 1.12, .9), .35: (1.2, .55, 1.2), .6: (1.7, .03, 1.7)}}}
for f in range(6):
    some[f"f{f}_cabeca"] = {"r": {0: Z, .35: (-32, 0, 18), .6: (-40, 0, 25)}}

# ---- errado: imita torto. Arma do lado errado, golpeia o vento no instante do golpe e quase cai
errado = {"sombra": {"r": {0: Z, .25: (0, -35, -8), .4: (0, 75, 22), .48: (8, 105, 30), .54: (0, 40, -14), .6: Z},
                     "p": {0: Z, .25: Z, .4: (4, 0, -3), .48: (6, -1, -2), .6: Z}}}
for f in BIPEDES:
    errado[f"f{f}_braco_e"] = {"r": {0: Z, .25: (-60, 0, -55), .4: (115, 0, -20), .48: (130, 0, 30), .6: Z},
                               "s": {0: UM, .25: UM, .4: (1.3, 1.35, 1.3), .6: UM}}
    errado[f"f{f}_braco_d"] = {"r": {0: Z, .4: (-30, 0, 80), .48: (20, 0, 140), .54: (-20, 0, 60), .6: Z}}
    errado[f"f{f}_cabeca"] = {"r": {0: Z, .25: (0, 40, 0), .48: (0, -55, -20), .6: Z}}
for n, s in (("d", 1), ("e", -1)):
    errado[f"f2_perna_{n}0"] = {"r": {0: Z, .25: (0, 0, s * 70), .4: (0, -s * 30, -s * 10), .6: Z}}
errado["f2_corpo"] = {"r": {0: Z, .4: (-10, 0, 25), .54: (0, 0, -18), .6: Z}}
errado["f3_corpo"] = {"r": {0: Z, .25: (25, 0, 0), .4: (-40, 0, 30), .54: (10, 0, -20), .6: Z}}
errado["f4_corpo"] = {"r": {0: Z, .25: (12, 0, 0), .4: (-6, 0, 32), .54: (0, 0, -16), .6: Z}, "p": {0: Z, .4: (3, 2, -5), .6: Z}}
errado["f4_queixo"] = {"r": {0: Z, .25: (-45, 0, 0), .4: Z, .6: Z}}

anim = {"ronda": clipe(1.2, ronda, True), "surge": clipe(.6, surge), "golpe": clipe(.5, golpe),
        "deboche": clipe(.8, deboche), "some": clipe(.6, some), "errado": clipe(.6, errado)}
w(RP / "animations" / f"{NOME}.animation.json", {"format_version": "1.8.0", "animations": {
    f"animation.fendas.{NOME}.{n}": v for n, v in anim.items()}})
ac = controlador(NOME, CLIPES, .08)
formas = [{f"f{i}_*": f"query.property('fendas:forma') == {i}"} for i in range(6)]
formas += [{f"f{i}_riso": f"query.property('fendas:forma') == {i} && query.property('fendas:estado') == 3"} for i in range(6)]
rcs = [f"controller.render.{NOME}", f"controller.render.{NOME}_olhos"]
w(RP / "render_controllers" / f"{NOME}.rc.json", {"format_version": "1.8.0", "render_controllers": {
    rc: {"geometry": "Geometry.default", "materials": [{"*": f"Material.{n}"}], "textures": [f"Texture.{n}"], "part_visibility": formas}
    for rc, n in zip(rcs, ("default", "brilho"))}})
w(RP / "entity" / f"{NOME}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
    "identifier": f"fendas:{NOME}", "materials": {"default": "entity_alphatest", "brilho": "entity_emissive_alpha"},
    "textures": {"default": f"textures/entity/{NOME}", "brilho": f"textures/entity/{NOME}_glow"},
    "geometry": {"default": f"geometry.fendas.{NOME}"},
    "animations": {**{c: f"animation.fendas.{NOME}.{c}" for c in CLIPES}, "estado": ac},
    "scripts": {"animate": ["estado"], "scale": "query.property('fendas:porte')"}, "render_controllers": rcs}}})
print("sombra desobediente: entidade e visual")
