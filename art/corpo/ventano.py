"""Ventanos: aeromantes do Arquipélago. Alvo: docs/concept/ref_raw/ventano_lineup_1.webp (pele bronze, verde-petróleo e creme, cobre,
linhas de vento azul-claro). Tranças e penas vêm do cabelo, então as penas de "usar a minha skin" saem de cena.
Nos ombros e no alto das costas vai um manto curto de penas em camadas (EXTRAS_CORPO), que some com o peitoral vestido."""
from base import M, cola, cores_rosto, metade, mistura, olho, rosto
from kit import hexc, tom

ID = 5
NOME = "Ventano"
ESCONDE_PECAS = ("crest", "pauldron")
BRILHA = False
EXTRAS = []
PELES = (("Areia queimada", "c58a5c"), ("Bronze claro", "b3754a"), ("Bronze", "9d623c"), ("Cobre escuro", "845032"), ("Nogueira", "693e29"))

VENTO, VENTO_S = hexc("a4e6ee"), hexc("63b4c8")
TEAL, TEAL_C, CREME, COBRE = hexc("3f7178"), hexc("6ea2a0"), hexc("e6dabd"), hexc("c97f45")


ONDA = (1, 0, 0, 1, 2, 3, 3, 2)


def _no_vento(a, b, onde=(1,)):
    """linhas de vento contínuas numa grade de meio pixel: `a` corre ao longo, `b` é a fileira; `onde` = fileira de cada linha"""
    return any(b == y + ONDA[a % 8] // 2 for y in onde)


def _veste(q):
    """panos leves: faixa cruzada, cinta com fivela de cobre, saiote com aba creme, braceletes; e o vento tatuado na pele"""
    p, y, x = q.parte, q.y, q.x
    if p in ("peito", "cintura", "busto", "peitoral", "quadril", "gluteo"):
        if y < 14.5:
            if y > 13.5:
                if q.f == "north" and q.ax < .8: return q.plano(tom(COBRE, .25) if q.ax < .3 else COBRE)
                return q.plano(CREME)
            if q.f in ("north", "south") and q.ax < 1.25: return q.plano(tom(CREME, -.2) if q.ax > .75 else CREME)   # aba da frente
            return q.plano(tom(TEAL, -.14) if int((x + q.z) * 2) % 4 == 0 else TEAL)
        if q.fem:
            if 19.0 <= y < 22.5:   # faixa trespassada: a diagonal creme cruza o verde
                d = y - (20.75 + x * .45)
                if abs(d) < .5: return q.plano(CREME)
                if y < 19.5: return q.plano(COBRE)
                return q.plano(TEAL_C if d > 0 else TEAL)
        else:   # tira larga do ombro direito à cintura
            d = y - (19.4 - x * 1.05)
            if y > 14.5 and abs(d) < 1.0 and q.f in ("north", "south", "up"): return q.plano(CREME if d > .5 else (COBRE if d < -.5 else TEAL))
        if q.f == "north" and not q.fem and x > 1.25 and _no_vento(int((x + 8) * 2), int((23.5 - y) * 2), (2,)): return VENTO_S
        if q.f == "south" and _no_vento(int((x + 8) * 2), int((23 - y) * 2), (2, 7)): return VENTO
        return None
    if p == "coxa":
        if y > 9.5: return q.plano(tom(TEAL, -.14) if int((x + q.z) * 2) % 4 == 0 else TEAL)
        if y > 9.0: return q.plano(CREME)
    if p in ("braco", "ombro") and q.f != "down":
        b = int((23.5 - y) * 2)
        if y < 23.6 and _no_vento(int((x + q.z + 16) * 2), b, (2, 6)): return VENTO
    if p == "ante" and y < 17.0:
        return q.plano(tom(COBRE, -.22) if 15.75 < y < 16.25 else tom(COBRE, .14 if y > 16.5 else 0))
    if p == "canela":
        if 2.0 < y < 3.0: return q.plano(COBRE if y < 2.5 else CREME)
    return None


ROUPA = dict(pano="3f7178", barra="e6dabd", faixa="6ea2a0", extra=_veste)


# ---------------------------------------------------------------- manto curto de penas
ESCURO = tom(TEAL, -.24)
# uma cor por camada, para as fileiras lerem como penas sobrepostas: (corpo da pena, haste, ponta)
_PENA = dict(noite=(ESCURO, tom(TEAL, -.05), TEAL_C), teal=(TEAL, tom(TEAL_C, -.08), CREME), teal2=(tom(TEAL, .09), TEAL_C, CREME),
             creme=(CREME, tom(CREME, -.14), COBRE), cobre=(COBRE, tom(COBRE, .18), CREME))


def _pena(nome):
    """uma pena pendurada: beira sombreada, haste no meio, ponta de outra cor e a barra recortada em bico"""
    corpo_, haste, ponta = _PENA[nome]

    def t(cor, f, u, v, W, H):
        if f == "down": return None
        if f == "up": return tom(corpo_, .08)
        falta = H - 1 - v   # fileiras até a ponta
        x = abs((u + .5) / W * 2 - 1)
        if W == 1:   # o fio da pena, de lado: acaba antes do bico
            return tom(corpo_, -.2) if falta > 1 else None
        if falta == 0 and x > (.5 if W % 2 == 0 else .2): return None
        if falta < (2 if H > 4 else 1): return ponta
        c = haste if x < (.3 if W % 2 else .26) else corpo_
        if u == 0 or u == W - 1: c = tom(c, -.13)
        return tom(c, -.15) if v == 0 else c
    return t


def _deitada(nome, s):
    """a mesma pena deitada em cima do ombro: a ponta aponta para fora (s = 1 no lado direito, -x)"""
    base_ = _pena(nome)

    def t(cor, f, u, v, W, H):
        if f == "down": return tom(ESCURO, -.2)
        if f == "up": return base_(cor, "north", v, (W - 1 - u) if s == 1 else u, H, W)
        if f in ("north", "south"): return tom(_PENA[nome][0], -.2)
        return tom(_PENA[nome][0], -.1) if f == ("west" if s == 1 else "east") else None
    return t


def EXTRAS_CORPO(k):
    """caixas finas em três camadas (escura e comprida por baixo, verde no meio, creme curta por cima). A peça "peito_manto" dá ossos
    c_peito_manto_*: somem com o peitoral (c_peito_*) e não entram nos braços de 1ª pessoa (c_peito_rightArm/leftArm). O que é do braço
    gira com o ombro e, acima de y 24, fica fora da largura da cabeça"""
    c = M[k]; ix, w, d = c["braco"]; pw, pd = c["peito"]; busto = c["busto"]; L = []
    forte = k == "m2"   # tem a caixa "ombro" por fora do braço
    a, b, hd, topo = ix, ix + w + (.5 if forte else 0), d / 2 + (.25 if forte else 0), 24.25 if forte else 24.0

    def cx(osso, x0, x1, y0, y1, z0, z1, tinta, s=1, giro=None, pivo=None):
        """x medido para o lado direito (-x); s = -1 espelha"""
        q, r = sorted((-x0 * s, -x1 * s))
        L.append((osso, "peito_manto", [q, y0, z0], [r, y1, z1], tinta,
                  [giro[0], giro[1] * s, giro[2] * s] if giro else None, [-pivo[0] * s, pivo[1], pivo[2]] if pivo else None))

    for s, braco in ((1, "rightArm"), (-1, "leftArm")):
        # lado de fora do braço: três camadas, cada uma mais curta, mais clara e mais aberta que a de baixo
        larg = (2 * hd + .5) / 3
        for afasta, alto, comp, abre, n in ((.08, topo - .5, (3.4, 4.3, 3.8), 7, "noite"), (.42, topo + .05, (2.6, 3.2, 2.9), 14, "teal"),
                                             (.78, topo + .36, (1.7, 1.4, 1.9), 25, "creme")):
            for i, tam in enumerate(comp):
                z0 = -hd - .25 + i * larg - .14 + (afasta - .42) * .3; fora = b + afasta + (.09 if i == 1 else 0)
                cx(braco, fora, fora + .22, alto - tam, alto - (.16 if i == 1 else 0), z0, z0 + larg + .28,
                   _pena("cobre" if n == "creme" and i == 1 else n), s, [0, 0, abre], [fora, alto, 0])
        # frente e costas do ombro: três penas em leque, mais compridas para fora
        xi = a + .02 if a > 3.5 else a + .1; passo = (b + .3 - xi) / 3
        for lado_, z in ((-1, -hd), (1, hd)):
            for i, (tam, n, abre, fundo) in enumerate(((2.0, "teal2", 3, .47), (2.7, "teal", 10, .09), (3.4, "noite", 17, .74))):
                z0, z1 = sorted((z + lado_ * fundo, z + lado_ * (fundo + .2)))
                x0 = xi + i * passo - .12
                cx(braco, x0, x0 + passo + .3, topo - .1 - tam, topo - .1 - (2 - i) * .08, z0, z1, _pena(n), s, [0, 0, abre], [x0 + passo / 2, topo, z])
        # capa de cima do ombro
        xc = max(4.08, a + .2)
        for y0, z0, z1, x1, n, cai in ((.08, -hd - .2, .12, b + .6, "teal", 9), (.17, -.12, hd + .2, b + .45, "teal2", 7),
                                       (.42, -hd * .7, hd * .7, xc + (b - xc) * .55 + .35, "creme", 12)):
            cx(braco, xc, x1, topo + y0, topo + y0 + .22, z0, z1, _deitada(n, s), s, [0, 0, -cai], [xc, topo + y0, 0])

    # costas: camada escura que desce até o alto das costas (barra em V), a verde por cima e a gola creme
    meia = pw + .1
    for fundo, alto, comps, n, inclina in ((.08, 23.3, (2.9, 3.5, 4.3, 3.6, 2.8), "noite", 3), (.47, 23.7, (2.4, 3.0, 2.8, 2.3), "teal", 6),
                                           (.88, 23.92, (1.3, 1.6, 1.4, 1.7, 1.25), "creme", 9)):
        passo = 2 * meia / len(comps)
        for i, tam in enumerate(comps):
            x0 = -meia + i * passo - .2; z0 = pd + fundo + (i % 2) * .11; y1 = alto - (i % 2) * .09
            cx("body", x0, x0 + passo + .4, y1 - tam, y1, z0, z0 + .2, _pena("cobre" if n == "creme" and i == 2 else n), 1,
               [inclina, 0, (i - (len(comps) - 1) / 2) * -5], [x0 + passo / 2, y1, z0])

    # peito: a camada verde em leque e a gola creme com o fecho de cobre; no corpo feminino elas se deitam por cima do busto
    frente = pd + (.5 if forte else 0)
    ang = 0 if not busto else {0.5: 17, 1.25: 36, 2.25: 52}[busto]

    def peito(x0, x1, tam, n, gira, fora, y1):
        z1 = -frente - fora
        cx("body", x0, x1, y1 - tam, y1, z1 - .2, z1, _pena(n), 1, [-ang, 0, gira], [(x0 + x1) / 2, y1, z1])
    passo = (2 * pw - .1) / 5
    for i, (tam, n, gira, fora) in enumerate(((2.5, "noite", -9, .09), (3.0, "teal", -5, .39), (2.5, "noite", 0, .09), (3.0, "teal", 5, .45),
                                              (2.5, "noite", 9, .33))):
        x0 = -pw + .05 + i * passo - .18
        peito(x0, x0 + passo + .36, tam, n, gira, fora, 23.62 + (i % 2) * .06)
    passo = (2 * pw - .5) / 4
    for i, (tam, gira) in enumerate(((1.3, -14), (1.6, -6), (1.6, 6), (1.3, 14))):
        x0 = -pw + .25 + i * passo - .12
        peito(x0, x0 + passo + .24, tam, "creme", gira, .72 + (i % 2) * .09, 23.9 - (i % 2) * .08)
    cx("body", -.55, .55, 23.1, 23.74, -frente - 1.38, -frente - 1.08, lambda cor, f, u, v, W, H: tom(COBRE, .3 if v == 0 else -.25 if f == "down" else 0))
    return L


def _cores(pele_):
    c = hexc(pele_)
    return cores_rosto(pele_, labio=(160, 70, 70), sobrancelha=mistura(c, (30, 18, 14), .78))


def _anciao(pele_):
    return dict(_cores(pele_), b=mistura(hexc(pele_), (214, 210, 202), .8), h=(200, 196, 188), g=(232, 230, 224), H=(150, 146, 140))


_R = (
    ("Calmo", _cores, metade([          # testa larga, sobrancelha reta, boca serena
        "........", "........", "........", "........",
        "..bbbbb.",
        ".bb.....",
        "..sssss.",
        "........",
        ".......l",
        "......sl",
        ".ll...sl",
        "..ss..SS",
        ".....mmm",
        "s.....ll",
        "Ss......",
        ".SSsssss"])),
    ("Vigia", _cores, metade([          # sobrancelha baixa e grossa, nariz forte
        "........", "........", "........", "........",
        "........",
        "bbbbb...",
        ".sSSbbb.",
        "........",
        "......sl",
        "......sl",
        "SSl...sl",
        ".sS..SSS",
        "....mmmm",
        "s....HHH",
        "SSs..HHH",
        ".SSss.HH"], x=((11, 2, "c"), (11, 3, "c"), (11, 4, "c"), (11, 6, "c")))),
    ("Cantora", _cores, metade([        # arco alto, cílios, lábio cheio
        "........", "........", "........",
        "...bbb..",
        ".bb...b.",
        "........",
        "..bbbb..",
        ".b......",
        "........",
        ".......l",
        ".ll...sl",
        ".rr....s",
        "......pp",
        "s.....pp",
        "Ss......",
        "SSsss..."])),
    ("Ancião", _anciao, metade([        # sobrancelha branca, vincos, barbicha
        "........", "........",
        "...sssss",
        "........",
        "........",
        ".bbbbbb.",
        "b.ssss..",
        "........",
        ".sss...l",
        "s.....sl",
        "..S...sl",
        "...S..SS",
        "....hhhh",
        "s...hmmm",
        "Ss...ghg",
        ".SSsshhh"])),
)
ROSTOS = tuple((n, rosto(l, c)) for n, c, l in _R)

_O = (("Âmbar", "d8922c"), ("Terra", "4c2c1a"), ("Céu", "5cc4e0"), ("Verde-mar", "36a583"), ("Tempestade", "8d9ab8"))
OLHOS = tuple((n, olho([".kk.", "wvPw"], dict(k=hexc("241410"), w=hexc("ece6da"), v=hexc(v), P=tom(hexc(v), -.45)))) for n, v in _O)

# ---------------------------------------------------------------- linhas de vento: curvas que correm para as têmporas
_T = dict(V=VENTO, v=VENTO_S)


def _lados(im, linhas, y):
    cola(im, "west", linhas, _T, 0, y)
    cola(im, "east", [l[::-1] for l in linhas], _T, 16 - len(linhas[0]), y)


def _sopro(im):
    cola(im, "north", metade([
        "........", "........", "........", "........", "........", "........", "........", "........", "........",
        "VV......",
        "..VVV...",
        ".....V..",
        "vvv.V...",
        "...v....",
        "........",
        "........"]), _T)
    _lados(im, ["....VV", "..VV..", "vv....", "......"], 9)


def _correntes(im):
    cola(im, "north", [
        "................", "................", "................", "................", "................", "................",
        "................", "................", "................",
        "...........VVVVV",
        "..........V.....",
        "..........V..vv.",
        "...........vv...",
        "................", "................", "................"], _T)
    cola(im, "north", ["..VV.V", ".V..V.", "V.....", "V..v..", ".vv..."], _T, 9, 0)
    cola(im, "east", ["..VVVVVVVV", "VV........"], _T, 6, 8)


def _testa(im):
    cola(im, "north", metade([
        "........",
        "....VVV.",
        "...V...V",
        ".VV..v..",
        "V.......",
        "........", "........", "........", "........", "........", "........", "........", "........", "........",
        ".......v",
        "........"]), _T)


def _penas(im):   # duas plumas deitadas em cada face, a ponta para a têmpora
    cola(im, "north", metade([
        "........", "........", "........", "........", "........", "........", "........", "........", "........",
        "VV......",
        ".vVVV...",
        "VV..vVV.",
        ".vVVV...",
        "....v...",
        "........", "........"]), _T)


TATUAGENS = (("Sopro", _sopro), ("Corrente de ar", _correntes), ("Testa do vento", _testa), ("Plumas", _penas))
