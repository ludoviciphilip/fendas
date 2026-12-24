"""Herdeiros do Chão: gente comum, de estrada. Alvo: docs/concept/ref_raw/herdeiro_lineup_1.webp (pele de todo tom, barba, sol no
rosto, linho e couro surrados). Sem orelhas nem brilho: a graça está nos rostos."""
from base import cola, cores_rosto, metade, mistura, olho, rosto
from kit import acaso, hexc, tom

ID = 1
NOME = "Herdeiro"
ESCONDE_PECAS = ()
BRILHA = False
EXTRAS = []
PELES = (("Porcelana", "eec6a8"), ("Areia", "dca67e"), ("Trigo", "c28a5f"), ("Oliva", "a26e48"), ("Canela", "7e5034"), ("Ébano", "553527"))

LINHO, LINHO_S, COURO = hexc("d8c9a6"), hexc("a8926f"), hexc("6e482c")


def _linho(q):
    """camisa sem manga e ceroula de linho cru, cadarço no cós, pulseira de couro e tornozelos enrolados"""
    trama = lambda c: q.plano(tom(c, -.07) if (q.u + 2 * q.v) % 5 == 0 else c)
    p, y, x = q.parte, q.y, q.x
    if p in ("peito", "cintura", "busto", "peitoral", "quadril", "gluteo"):
        pw = q.medida["peito"][0]
        alto = 22.5 if q.fem else 0
        if y < 14.5:
            if y > 13.75: return q.plano(COURO)
            if q.f == "north" and q.ax < .55 and y > 12.5: return q.plano(tom(COURO, .25) if q.ax < .2 else LINHO_S)   # cadarço
            if q.f == "north" and q.ax < .3: return q.plano(LINHO_S)
            return trama(LINHO)
        if q.fem and y >= 16.75:   # camisa curta com decote e alças
            if y < 17.25: return q.plano(LINHO_S)
            if y < alto:
                if q.f == "north" and q.ax < 1.0 and y > 20.5 + q.ax * 1.5: return None
                if q.f == "north" and q.ax < .3 and y > 18.5: return q.plano(COURO if int(y * 2) % 2 else LINHO_S)
                return trama(LINHO)
            if pw - 1.6 < q.ax < pw - .5 and q.f in ("north", "south", "up"): return trama(LINHO)
    if p == "coxa":
        if y > 9.0: return trama(LINHO)
        if y > 8.5: return q.plano(LINHO_S)
    if p == "canela" and y < 3.0:
        return q.plano(tom(LINHO_S, -.18) if (y * 2 + (x if q.f in ("north", "south") else q.z)) % 2.2 < .6 else LINHO_S)
    if p == "ante" and q.osso == "leftArm" and y < 16.5:
        return q.plano(tom(COURO, .2) if 15.5 < y < 16.0 else COURO)
    return None


ROUPA = dict(pano="d8c9a6", barra="a8926f", faixa="6e482c", extra=_linho)

# ---------------------------------------------------------------- seis rostos
_CASTANHO, _GRIS = (66, 42, 28), (176, 170, 162)


def _cores(pele_, barba=_CASTANHO, sobr=None):
    return cores_rosto(pele_, labio=(168, 74, 78), barba=barba, sobrancelha=sobr and sobr(hexc(pele_)))


def _grisalho(pele_):
    return _cores(pele_, barba=_GRIS, sobr=lambda c: mistura(c, _GRIS, .8))


_R = (
    ("Estradeiro", _cores, metade([     # sobrancelha cheia, queixo quadrado, barba por fazer
        "........", "........", "........", "........",
        "........",
        ".bbbbbb.",
        "..ssssS.",
        "........",
        ".......l",
        "......sl",
        ".l....sl",
        "......SS",
        "....smmm",
        "s..s.sss",
        "sS.s.s.s",
        ".SSsssss"])),
    ("Barbudo", _cores, metade([        # barba cheia e bigode
        "........", "........", "........", "........",
        ".....bb.",
        ".bbbbbb.",
        "..ssss..",
        "........",
        ".......l",
        "......sl",
        "h.....sl",
        "hh..hhhh",
        "hghhHmmm",
        "hhhghppp",
        "Hhhhhghh",
        ".HHhhhHh"])),
    ("Sardenta", _cores, metade([       # sardas, cílios, boca pequena
        "........", "........", "........", "........",
        "...bbb..",
        ".bb.....",
        "........",
        ".b......",
        "........",
        ".f.f..sl",
        ".rfrf.s.",
        "..f....s",
        "......pp",
        "s......l",
        "Ss......",
        "SSsss..."], x=((9, 9, "f"), (6, 10, "f"), (13, 10, "f")))),
    ("Talhado", _cores, metade([        # duas cicatrizes: olho e boca
        "........", "........", "........", "........",
        "......b.",
        ".bbbbbb.",
        "..ssssS.",
        "........",
        ".......l",
        "......sl",
        ".SS...sl",
        "..s...SS",
        ".....mmm",
        "s.....ss",
        "Ss......",
        ".SSsssss"], x=((13, 3, "c"), (12, 4, "c"), (12, 5, "c"), (12, 6, "c"), (11, 9, "c"), (11, 10, "c"), (10, 11, "c"), (10, 12, "c"), (9, 13, "c")))),
    ("Vivido", _grisalho, metade([      # idade: testa e olhos vincados, sobrancelha e barba grisalhas
        "........",
        "........",
        "...sssss",
        "........",
        ".sssss..",
        "bbbbbbb.",
        ".SsssS..",
        "........",
        "s.sss..l",
        ".s....sl",
        "..S...sl",
        "...Shhhh",
        "..hhhmmm",
        "shhhhghh",
        "Ss.hghhh",
        ".SSshhhh"])),
    ("Padeira", _cores, metade([        # rosto redondo e corado, sorriso
        "........", "........", "........", "........",
        "..bbbb..",
        ".b....b.",
        "........",
        ".b......",
        "........",
        ".......l",
        ".rrr..sl",
        ".rr.....",
        ".....m..",
        "......pp",
        "s......l",
        ".sss...."])),
)
ROSTOS = tuple((n, rosto(l, c)) for n, c, l in _R)

# ---------------------------------------------------------------- olhos: w branco, v íris, P pupila
_O = (("Castanho", "5a3520"), ("Mel", "9a6a24"), ("Verde", "3f7a44"), ("Azul", "3a6fb0"), ("Cinza", "6c7784"))
OLHOS = tuple((n, olho([".PP.", "wvPw"], dict(w=hexc("e9e4dc"), v=hexc(v), P=tom(hexc(v), -.55)))) for n, v in _O)

# ---------------------------------------------------------------- marcas de estrada (no lugar das tatuagens)
_F, _CIC, _OCRE, _FULIGEM = (150, 82, 48), (236, 178, 164), (166, 62, 40), (54, 46, 44)


def _sardas(im):
    for x, y in ((2, 9), (4, 10), (1, 10), (6, 9), (3, 11), (9, 9), (11, 10), (14, 10), (13, 9), (12, 11), (5, 2), (10, 3)):
        cola(im, "north", ["f"], dict(f=_F), x, y)


def _cicatriz(im):
    cola(im, "north", ["c......", ".cc....", "...c...", "....cc."], dict(c=_CIC), 1, 9)
    cola(im, "north", ["..c", ".c.", "c.."], dict(c=_CIC), 10, 1)


def _ocre(im):   # uma faixa de ocre atravessando o nariz
    cola(im, "north", ["oooooooooooooooo", ".oo.oooooooo.oo."], dict(o=_OCRE), 0, 9)
    for f in ("east", "west"): cola(im, f, ["oooo"], dict(o=_OCRE), 0 if f == "west" else 12, 9)


def _fuligem(im):   # dedos de fuligem arrastados em cada face
    cola(im, "north", ["o.o..........o.o", "o.o..........o.o", ".o.o........o.o."], dict(o=_FULIGEM), 0, 10)


TATUAGENS = (("Sardas", _sardas), ("Cicatriz", _cicatriz), ("Faixa de ocre", _ocre), ("Fuligem", _fuligem))
