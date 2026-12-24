"""Mudapeles da Selva-Que-Muda. Alvo: docs/concept/ref_raw/mudapele_lineup_1.webp (pelagem em placas, máscara de osso, chifres e
orelhas de bicho, colar de dentes, garras, cauda curta, couro cru). Combina com a fera e a pele-mãe de art/formas/ (mesmos materiais).

Não têm cabelo: a crina é do corpo. Cada rosto é uma cabeça com silhueta própria (máscara, focinho, chifres ou orelhas)."""
import importlib.util
from pathlib import Path
import base
from base import M, cola, olho
from kit import acaso, hexc, tom

_s = importlib.util.spec_from_file_location("formas_base", Path(__file__).resolve().parents[1] / "formas/base.py")
F = importlib.util.module_from_spec(_s); _s.loader.exec_module(F)

ID = 3
NOME = "Mudapele"
ESCONDE_PECAS = ("antler", "ear", "tail")
BRILHA = True
TEXTURA_POR_TIPO = True   # o pelo não muda com o porte: as três caixas de cada tipo dividem a textura
PELES = (("Pardo", "7d5f43"), ("Castanho", "5a3f2e"), ("Ruivo", "b8622a"), ("Cinza", "767780"), ("Breu", "3c3236"))
# pelagem: (dorso e extremidades, ventre), por cor de base
_PEL = {"7d5f43": ("4d382a", "ad906c"), "5a3f2e": ("2f211c", "8a6a4e"), "b8622a": ("5a2f20", "e3cfae"), "767780": ("45454f", "bdbab4"),
        "3c3236": ("1f1a1f", "6c5a55")}
_HEX = {hexc(k): v for k, v in _PEL.items()}

COURO, COURO_S, COURO_C = hexc("6a4426"), hexc("432b1a"), hexc("8c6038")
DENTE, DENTE_S = hexc("ecdfb8"), hexc("a8956c")
CORDA = hexc("8c3a2a")


def _derivadas(cor):
    d, v = _HEX[tuple(cor)]
    return hexc(d), hexc(v)


def _zig(s, passo=2.5):
    """dente de placa: 0 no meio, 1 entre duas"""
    return abs((s + 20) % passo - passo / 2) * 2 / passo


def _mecha(col, s, y):
    """pelo em mechas de 3 px: ponta clara embaixo, sombra da mecha de cima"""
    c = int((s + 20) * 2) // 2
    k, m = divmod(int((y + 40) * 2) + int(acaso("o", c) * 5), 5)
    r = acaso("mp", c, k)
    col = tom(col, -.11) if r < .25 else tom(col, .07) if r > .78 else col
    return tom(col, .1) if m == 0 else tom(col, -.13) if m == 4 else col


def _pelagem(q):
    p, x, y, z, f = q.parte, q.x, q.y, q.z, q.f
    lado = f in ("north", "south")
    s = x if lado else z
    base_ = tuple(q.cor); escuro, ventre = _derivadas(q.cor)
    pinta = lambda c: q.plano(_mecha(c, s, y))
    pano = lambda c: q.plano(c)
    dente = _zig(s)
    tronco = p in ("peito", "cintura", "quadril", "busto", "gluteo", "peitoral")
    if tronco:
        pw = q.medida["peito"][0]
        # tanga de couro com cinto e a fivela de osso
        if y < 14.75:
            if y > 14.0:
                if f == "north" and q.ax < .9: return pano(DENTE if q.ax < .5 else DENTE_S)
                return pano(COURO_S)
            return pano(tom(COURO, -.18 if _zig(s, 2.0) > .7 else .06 if y > 13.25 else -.02))
        if q.fem and 19.0 + dente * .8 < y < 22.0:   # faixa de couro cru no busto
            if y > 21.4: return pano(COURO_C)
            return pano(COURO_S if acaso(int(s * 2), int(y * 2), 3) < .12 else COURO)
        if f == "up": return pinta(escuro if y > 22 else base_)
        # colar de dentes: cordão em curva e presas penduradas, só na frente
        if f == "north" and q.ax < pw - .9 and p != "cintura":
            fio = 22.0 + q.ax * q.ax * .14
            if abs(y - fio) < .26: return pano(COURO_S)
            if q.ax < 2.6 and int((x + 8) * 2) % 3 == 0 and fio - 1.3 < y < fio: return pano(DENTE if y > fio - .8 else DENTE_S)
        if not q.fem and f in ("north", "south") and abs(y - (19.4 + x * (1.05 if f == "north" else -1.05))) < .55:   # correia atravessada
            return pano(COURO_S if int((y + x) * 2) % 4 == 0 else COURO)
        if f == "south":   # placa escura do dorso, recortada
            if q.ax < pw - .7 - (24 - y) * .28 + dente * .8: return pinta(escuro)
            return pinta(base_)
        if f == "north":
            if q.ax < (1.9 if y < 19 else pw - 1.2) - dente * .9: return pinta(ventre)
            if y > 22.6 - dente * 1.4: return pinta(escuro)
            return pinta(base_)
        return pinta(escuro if y > 21.0 + dente * 1.5 else base_)
    if p in ("braco", "ante", "mao", "ombro"):
        if p == "mao" or y < 14.0 + dente: return pinta(escuro) if y > 12.6 else pano(tom(escuro, -.2 if int(s * 2) % 2 else 0))
        if p == "ante" and 15.6 < y < 17.0: return pano(CORDA if y > 16.0 else COURO_S)
        if p == "ombro" or y > 21.0 + dente * 1.6: return pinta(escuro)
        if p == "ante": return pinta(escuro if y > 17.0 + dente else base_)
        dentro = (x if q.osso == "rightArm" else -x) > -q.medida["braco"][0] - .6
        return pinta(ventre if f == "north" and dentro and y < 20 else base_)
    if p == "coxa":
        if y > 8.6 + dente * 1.7:   # abas de couro da tanga, em tiras
            if (f == "north" and q.ax < 1.3) or (f == "south" and q.ax < 1.8): return pano(COURO_S if y > 10.2 else COURO)
            if _zig(s, 1.6) > .78: return pano(COURO_S)
            return pano(tom(COURO, .08 if y < 10.0 else -.04))
        return pinta(escuro if f in ("east", "west") and y > 7.2 else base_)
    if p == "canela":
        if y < 3.0 + dente * 1.4: return pinta(escuro)
        if 3.6 < y < 4.6: return pano(COURO_S if y < 4.1 else COURO)
        return pinta(ventre if f == "north" and y > 5.0 and q.W > 3 and 0 < q.u < q.W - 1 else base_)
    if p == "pe": return pano(tom(escuro, -.22 if f == "north" and q.u % 2 else .04 if f == "up" else -.05))
    return pinta(base_)


ROUPA = dict(pano="6a4426", barra="8c6038", faixa="432b1a", extra=_pelagem)


# ---------------------------------------------------------------- volume do corpo: garras, crina, tufos dos ombros e cauda curta
def _pelo_de(qual, barra=0, semente=0, ponta=False):
    """material de pelo da fera (art/formas) nos tons da pelagem"""
    def t(cor, f, u, v, W, H):
        escuro, _ = _derivadas(cor)
        base_ = escuro if qual == "escuro" else tuple(cor)
        cores = " ".join("%02x%02x%02x" % tom(base_, k) for k in (-.2, -.04, .08, .24))
        mat = F.pelo(cores, barra=barra, semente=semente)
        return (F.pontudo(mat) if ponta else mat)(f, u, v, W, H)
    return t


def _garra(n):
    mat = F.garras("eadcb4", n)
    return lambda cor, f, u, v, W, H: mat(f, u, v, W, H)


def EXTRAS_CORPO(k):
    c = M[k]; ix, w, d = c["braco"]; cx, aw = c["ante"]; mx = c.get("mao", cx); ad = min(d, aw + .25)
    fora, dentro, cd = c["canela"]; pw, pd = c["peito"]; fem = k[0] == "f"
    L = []
    for s, lado in ((1, "right"), (-1, "left")):
        def cx_(osso, peca, x0, x1, y0, y1, z0, z1, tinta, giro=None, pivo=None, s=s):
            a, b = sorted((-x0 * s, -x1 * s)); L.append((osso, peca, [a, y0, z0], [b, y1, z1], tinta, giro, pivo))
        # garras: três por mão e por pé, saindo por baixo e pela frente
        cx_(lado + "Arm", None, mx - aw / 2 + .2, mx + aw / 2 - .2, 9.9, 12.1, -ad / 2 - .15, -ad / 2 + .85, _garra(3))
        cx_(lado + "Leg", "bota", dentro * -1 + .1, fora - .1, 0, 1.0, -cd / 2 - 1.9, -cd / 2 - .7, _garra(3))
        # tufo de pelo sobre o ombro, maior nos portes fortes
        sobra = .25 + .2 * int(k[1])
        cx_(lado + "Arm", "peito", ix + .2, ix + w + sobra, 22.6, 24.7, -d / 2 - .3, d / 2 + .3, _pelo_de("escuro", barra=2, semente=3))
        cx_(lado + "Arm", "peito", ix + w * .35, ix + w + sobra + .4, 23.8, 25.6, -d / 2 + .2, d / 2, _pelo_de("escuro", semente=5, ponta=True),
            [0, 0, 16 * s], [-(ix + w * .5) * s, 24, 0])
    # crina: da nuca ao meio das costas, em duas mechas recortadas
    L.append(("body", "peito", [-pw + .6, 20.0, pd - .1], [pw - .6, 24.6, pd + .9], _pelo_de("escuro", barra=4, semente=7), None, None))
    L.append(("body", "peito", [-1.6, 17.6 if fem else 17.0, pd - .15], [1.6, 22.0, pd + 1.25], _pelo_de("escuro", barra=4, semente=9), None, None))
    L.append(("body", "peito", [-2.6, 23.4, pd - .4], [2.6, 25.8, pd + 1.3], _pelo_de("escuro", semente=11, ponta=True), [-14, 0, 0], [0, 23.5, pd]))
    # cauda curta e farta
    q = c["quadril"][1]
    L.append(("body", None, [-1.0, 10.2, q - .2], [1.0, 14.0, q + 1.6], _pelo_de("base", semente=13), [32, 0, 0], [0, 14, q]))
    L.append(("body", None, [-1.5, 7.4, q + 1.3], [1.5, 11.2, q + 3.9], _pelo_de("base", barra=3, semente=15), [46, 0, 0], [0, 11.2, q + 2]))
    L.append(("body", None, [-.9, 6.2, q + 2.3], [.9, 8.0, q + 3.9], _pelo_de("escuro", barra=2, semente=17), [46, 0, 0], [0, 11.2, q + 2]))
    return L


# ---------------------------------------------------------------- cabeça: máscaras de osso (16x16, metade esquerda), focinho e chifres
OSSO, OSSO_S, OSSO_C, OSSO_L = hexc("ddcea8"), hexc("ac9a74"), hexc("75644a"), hexc("f4eacb")
BOCA = hexc("3a1012")
CREME = hexc("eadcc0")
# os furos dos olhos são os mesmos em todas (linhas 7 e 8, colunas 2-5 e espelho), então olhos e marcas servem a qualquer uma
_FUROS = {(u, v) for v in (7, 8) for u in (2, 3, 4, 5, 10, 11, 12, 13)}


def _mascara(linhas):
    assert len(linhas) == 16 and all(len(l) == 8 for l in linhas)
    g = [l + l[::-1] for l in linhas]
    assert all(g[v][u] == " " for u, v in _FUROS), "máscara tapando os olhos"

    def t(cor, f, u, v, W, H):
        if f not in ("north", "south"): return None
        ch = g[v][u if f == "north" else W - 1 - u]
        if ch == " ": return None
        escuro, _ = _derivadas(cor)
        pal = dict(b=OSSO, s=OSSO_S, c=OSSO_C, l=OSSO_L, K=hexc("1a1210"), o=tuple(cor), O=tom(tuple(cor), .16), d=escuro, w=CREME, t=DENTE)
        return pal[ch]
    return t


_CERVO = _mascara([
    "        ",
    "    cbbl",
    "   sbbbl",
    "  sbbbcb",
    "  bbbbbc",
    " sbbbbbb",
    " sccccbb",
    " c    cb",
    " c    cb",
    "  ccccsb",
    "   sbbsb",
    "    sbbb",
    "    sbbb",
    "     sbb",
    "     csb",
    "        "])
_LOBO = _mascara([
    "        ",
    " c      ",
    " bc  sll",
    " sbsbbbb",
    "  bbbbbc",
    "bbbbbbbc",
    "bccccbbb",
    "bc    cb",
    "bc    cb",
    "sbccccbb",
    " sbbsbbb",
    "  cs bbb",
    "  c  sbb",
    "      sb",
    "        ",
    "        "])
_CARNEIRO = _mascara([
    "   sbbbl",
    " sbbbbbl",
    "sbbbbbbb",
    "bbbbbbbb",
    "bsccbbbc",
    "bbbsccbc",
    "sccccbbc",
    "bc    cb",
    "bc    cb",
    "bsccccsb",
    "sbbbsbbb",
    " sbbsbbb",
    "  cssbbb",
    "    sbbK",
    "    csbb",
    "        "])
_RAPOSA = _mascara([
    "        ",
    "        ",
    "      oO",
    " o   ooO",
    " oo ooOO",
    " ooooooO",
    " dddddoo",
    "oo    do",
    "Oo    do",
    "wwddddoo",
    "wwwwooOO",
    "wwwwwoOO",
    " wwwwwoo",
    "  wwwwww",
    "   wwwww",
    "        "])


def _focinho(claro, presas=True):
    """caixa do focinho: osso ou pelo creme, nariz escuro na ponta e dentes embaixo"""
    def t(cor, f, u, v, W, H):
        base_ = {"osso": OSSO, "creme": CREME}[claro]
        if f == "down": return BOCA
        if f == "north":
            if v < 2 and W // 2 - 2 <= u < W - W // 2 + 2: return hexc("1a1210")
            if presas and v == H - 1: return DENTE if u % 2 == 0 else BOCA
            if presas and v == H - 2 and u in (0, W - 1): return DENTE_S
            return tom(base_, -.08)
        if f == "south": return None
        if f == "up": return tom(base_, .14 if u not in (0, W - 1) else -.1)
        if v == H - 1: return DENTE_S if presas and u % 2 else BOCA
        return tom(base_, -.2 if v >= H - 2 else -.08)
    return t


def _chifre(base_="4a3a2c", ponta="d8c8a0"):
    mat = F.chifre(base_, ponta)
    return lambda cor, f, u, v, W, H: mat(f, u, v, W, H)


def _caixa(x0, x1, y0, y1, z0, z1, tinta, giro=None, pivo=None):
    return ([x0, y0, z0], [x1, y1, z1], tinta, giro, pivo)


def _par(x0, x1, y0, y1, z0, z1, tinta, giro=None, pivo=None):
    """caixa e o espelho dela; x0 < x1 são do lado esquerdo do personagem (+x)"""
    L = [_caixa(x0, x1, y0, y1, z0, z1, tinta, giro, pivo)]
    L.append(_caixa(-x1, -x0, y0, y1, z0, z1, tinta, giro and [giro[0], -giro[1], -giro[2]], pivo and [-pivo[0], *pivo[1:]]))
    return L


_CHIFRE, _GALHO = _chifre(), _chifre("6a5236", "e6d8ae")
_placa = lambda arte: _caixa(-4, 4, 24, 32, -4.5, -4.15, arte)


def _orelha(dentro="6e3a34"):
    def t(cor, f, u, v, W, H):
        if f == "north" and 0 < u < W - 1 and v > 0: return hexc(dentro)
        return tom(tuple(cor), {"up": .12, "down": -.25, "south": -.1, "east": -.14, "west": -.14}.get(f, 0))
    return t


def _ponta(cor, f, u, v, W, H):
    esc, _ = _derivadas(cor)
    return tom(esc, {"up": .08, "down": -.2, "south": -.06, "east": -.1, "west": -.1}.get(f, -.02))


def _orelhas(x, y, larg, alt, z, giro, dentro):
    """orelha pontuda: base larga com o miolo, ponta escura em dois degraus curtos"""
    pv = [x, y, 0]
    L = _par(x - larg / 2, x + larg / 2, y, y + alt * .55, z - .5, z + .5, _orelha(dentro), giro, pv)
    L += _par(x - larg * .32, x + larg * .32, y + alt * .55, y + alt * .82, z - .45, z + .45, _ponta, giro, pv)
    L += _par(x - larg * .14, x + larg * .14, y + alt * .82, y + alt, z - .4, z + .4, _ponta, giro, pv)
    return L


# galhada: a haste abre para fora em degraus que se sobrepõem (sem giro, nada se solta), com duas pontas para cima
_GALHADA = [*_par(1.6, 2.8, 31.8, 34.6, -1.1, .1, _GALHO), *_par(2.3, 3.8, 34.0, 35.6, -1.05, .05, _GALHO),
            *_par(3.3, 5.0, 35.0, 36.4, -1.0, 0.0, _GALHO), *_par(4.5, 6.2, 35.8, 37.2, -.95, -.05, _GALHO),
            *_par(5.7, 6.7, 36.8, 39.6, -.9, -.1, _GALHO), *_par(3.4, 4.3, 36.0, 39.0, -.85, -.15, _GALHO),
            *_par(1.8, 2.6, 33.0, 34.0, -2.6, -.9, _GALHO), *_par(1.8, 2.6, 33.6, 35.4, -2.7, -1.9, _GALHO)]

EXTRAS_POR_ROSTO = (
    # cervo: galhada e orelhas caídas de lado
    [_placa(_CERVO), _caixa(-1.4, 1.4, 24.2, 26.8, -6.6, -4.4, _focinho("osso", presas=False)), *_GALHADA,
     *_par(3.9, 7.0, 28.8, 30.2, -.4, .6, _orelha(), [0, 0, 14], [4, 29.4, 0])],
    # lobo: orelhas em pé, focinho longo com presas, costeletas de pelo
    [_placa(_LOBO), _caixa(-1.9, 1.9, 24.4, 27.2, -7.2, -4.4, _focinho("osso")),
     *_orelhas(2.7, 31.7, 3.0, 4.4, -.7, [0, 0, 12], "6e3a34"),
     *_par(3.7, 4.9, 24.2, 28.4, -3.9, -1.0, _pelo_de("base", barra=3, semente=19), [0, 0, -12], [4, 28, 0])],
    # carneiro: chifres grossos que sobem, voltam para trás e descem ao lado da cabeça
    [_placa(_CARNEIRO), _caixa(-1.9, 1.9, 24.3, 27.0, -5.9, -4.4, _focinho("osso", presas=False)),
     *_par(2.2, 4.4, 31.2, 34.2, -3.0, -1.0, _CHIFRE, [0, 0, 24], [3, 31.5, 0]),
     *_par(3.6, 5.6, 32.6, 34.4, -1.6, 2.2, _CHIFRE),
     *_par(4.2, 5.9, 28.6, 33.4, 1.4, 3.2, _CHIFRE),
     *_par(4.3, 5.8, 27.0, 29.0, -1.4, 2.4, _CHIFRE),
     *_par(4.4, 5.7, 27.4, 29.4, -3.0, -1.2, _chifre("8a7656", "efe2bc")),
     *_par(3.9, 6.6, 25.4, 26.8, .2, 1.2, _orelha(), [0, 0, 28], [4, 26.4, 0])],
    # raposa: sem osso, a cara é do bicho; faces e focinho creme, orelhas enormes de ponta escura
    [_placa(_RAPOSA), _caixa(-1.4, 1.4, 24.4, 26.8, -7.0, -4.4, _focinho("creme", presas=False)),
     *_orelhas(2.9, 31.7, 3.0, 5.6, -.9, [0, 0, 20], "ecdfc4"),
     *_par(3.8, 5.6, 24.4, 27.6, -3.6, -1.4, _pelo_de("base", barra=3, semente=23), [0, 0, -26], [4, 27.4, 0])],
)
EXTRAS = EXTRAS_POR_ROSTO[0]


def _cara(im, pele_):
    """cabeça de pelo nas seis faces; na frente, a sombra das órbitas e a boca (a máscara cobre, o elmo aberto deixa ver)"""
    c = hexc(pele_); escuro, ventre = _derivadas(c)
    for face, (X, Y) in base.NA_CABECA.items():
        for v in range(16):
            for u in range(16):
                s, y = u / 2, (15 - v) / 2 + 24
                if face == "up": col = _mecha(tom(escuro, .12), s, v / 2)
                elif face == "down": col = tom(ventre, -.3)
                else:
                    col = c
                    if face == "south" or y > 30.2 + _zig(s, 2.0): col = escuro
                    elif face == "north" and y < 27.0 - _zig(s, 2.0) * .6 and 3 <= u <= 12: col = ventre
                    col = _mecha(col, s + (3 if face in ("east", "west") else 0), y)
                    if face != "north": col = tom(col, -.08)
                im.putpixel((X + u, Y + v), col + (255,))
    for u, v in _FUROS:
        for dv in (-1, 0, 1):
            im.putpixel((u, v + dv), tom(escuro, -.45) + (255,))
    cola(im, "north", ["KK", "..", "..", "mmmm"], dict(K=(26, 18, 16), m=BOCA), 6, 11)


ROSTOS = (("Cervo", _cara), ("Lobo", _cara), ("Carneiro", _cara), ("Raposa", _cara))

# olhos de bicho: brilham no fundo das órbitas. k fundo, v íris, V brilho
_O = (("Âmbar", "f0a020", "ffe08a"), ("Brasa", "e04820", "ffa060"), ("Folha", "58b830", "c8f480"), ("Geada", "6cb8e0", "e8fbff"),
      ("Lua", "b8b4a0", "fffbe8"))
OLHOS = tuple((n, olho(["kvVk", "kvvk"], dict(k=hexc("130c0a"), v=hexc(v), V=hexc(V)))) for n, v, V in _O)

# ---------------------------------------------------------------- marcas tribais: pintadas na máscara (e no pelo por baixo dela)
_T = dict(a=hexc("3f7ec4"), A=hexc("2a5488"), r=hexc("a8322a"), R=hexc("74201e"), o=hexc("d8902c"), O=hexc("9a5c1c"), n=hexc("2c2428"))


def _marca(linhas):
    assert len(linhas) == 16 and all(len(l) == 8 for l in linhas)
    g = [l + l[::-1] for l in linhas]

    def d(im):
        for v in range(16):
            for u in range(16):
                ch = g[v][u]
                if ch == "." or (u, v) in _FUROS: continue
                for X, Y in ((0, 0), (0, 32)):   # a face da cabeça e a placa da máscara
                    im.putpixel((X + u, Y + v), _T[ch] + (255,))
    return d


TATUAGENS = (
    ("Pintura do rio", _marca([
        "........", ".......a", "......aa", ".......a", "........", "...aaa..", "........", "........",
        "........", "...aa...", "..a.....", ".a..A...", "....A...", "........", "........", "........"])),
    ("Garra vermelha", _marca([
        "........", "........", "........", "...r....", "...r.r..", "....r.r.", "....R.r.", "......R.",
        "........", "....r...", "....r.r.", "......r.", "......R.", "........", "........", "........"])),
    ("Sol de ocre", _marca([
        "........", "......oo", ".....o..", "......oo", "........", ".......o", "........", "........",
        "........", ".oo.....", ".oOo....", "........", ".......O", ".......o", ".......o", "........"])),
    ("Noite sem lua", _marca([
        "........", "........", "........", "........", "........", "nnnnnnnn", "nnnnnnnn", "nn....nn",
        "nn....nn", "nnnnnnn.", ".n......", "........", "........", "........", "........", "........"])),
)
