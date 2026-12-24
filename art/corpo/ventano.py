"""Ventanos: aeromantes do Arquipélago. Alvo: docs/concept/ref_raw/ventano_lineup_1.webp (pele bronze, verde-petróleo e creme, cobre,
linhas de vento azul-claro). Tranças e penas vêm do cabelo, então as penas de "usar a minha skin" saem de cena."""
from base import cola, cores_rosto, metade, mistura, olho, rosto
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
