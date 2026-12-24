"""Shadar-kai: elfos da Sombra. Alvo: docs/concept/ref_raw/shadar_lineup_1.webp (magros, solenes, belos; pele ardósia, olhos pretos com
brilho violeta, orelhas longas com argolas, fios de prata no rosto). Outro povo = outro arquivo com os mesmos nomes.

Desenhos em 16x16 = a face da cabeça, vista de frente. Os olhos ocupam as linhas 7 e 8, colunas 2-5 e 10-13."""
from base import cola
from kit import hexc, tom

ID = 2                       # número permanente do povo (o mesmo de fendas:race): nunca muda
NOME = "Shadar-kai"
ESCONDE_PECAS = True         # no corpo do Fendas, os chifres e a gola de "usar a minha skin" saem de cena
# cada lista só cresce no fim: o índice fica salvo no mundo (até 8 por lista)
PELES = (("Névoa", "a3a7b6"), ("Ardósia", "858a9e"), ("Ardósia azul", "697391"), ("Crepúsculo", "716683"), ("Carvão", "52566a"))
ROUPA = dict(pano="2b2835", barra="868a9e", faixa="393446", faixas=True, corrente="c3c8d8")

# ---------------------------------------------------------------- orelhas longas com argolas
PRATA, PRATA_S = hexc("dde2ee"), hexc("8d94aa")


def _orelha(c, f, u, v, W, H):
    col = tom(c, {"up": .18, "down": -.34, "south": -.08, "east": -.1, "west": -.1}.get(f, .02))
    if f in ("north", "south"):
        if v == 0: return tom(c, .2)                     # fio de luz em cima, sombra embaixo: o degrau lê de longe
        if v >= H - 1: return tom(c, -.36)
        if f == "north" and 1 < v < H - 2: return tom(c, -.22 if v < H // 2 + 1 else -.1)   # o côncavo
    return col


def _argola(c, f, u, v, W, H):
    if f not in ("north", "south"): return None
    if (u in (0, W - 1) and v in (0, H - 1)) or (0 < u < W - 1 and 0 < v < H - 1): return None
    return PRATA if v < H - 1 else PRATA_S


def _lados():
    L = []
    for s in (-1, 1):
        giro, pivo = [0, 22 * s, 0], [4 * s, 27.5, 0]
        def cx(x0, x1, y0, y1, z0, z1, tinta, s=s, giro=giro, pivo=pivo):
            a, b = sorted((x0 * s, x1 * s)); L.append(([a, y0, z0], [b, y1, z1], tinta, giro, pivo))
        cx(3.9, 5.5, 25.75, 29.25, -.5, .7, _orelha)
        cx(5.5, 6.75, 27.0, 30.0, -.45, .65, _orelha)
        cx(6.75, 7.75, 28.25, 30.5, -.4, .6, _orelha)
        cx(7.75, 8.5, 29.5, 31.0, -.3, .5, _orelha)
        cx(4.5, 6.0, 24.0, 25.85, -.2, .2, _argola)       # argola pendurada no lóbulo
    return L


EXTRAS = _lados()

# ---------------------------------------------------------------- rostos
# s sombra, S sombra funda, l luz, b sobrancelha, m boca, p lábio
def _cores(c):
    return dict(s=tom(c, -.17), S=tom(c, -.32), l=tom(c, .15), b=tom(c, -.74), m=tom(c, -.55),
                p=tuple((a * 2 + b) // 3 for a, b in zip(tom(c, -.22), (138, 84, 150))))


_R = {
    "Sereno": [
        "................",
        "................",
        "......ssss......",
        "................",
        "................",
        ".bbbbb....bbbbb.",
        "..sssss..sssss..",
        ".......ss.......",
        ".......ls.......",
        ".......ls.......",
        ".ss....ls....ss.",
        ".sS...sSSs...Ss.",
        "..sS..mmmm..Ss..",
        "..ss...ll...ss..",
        "......ssss......",
        "................"],
    "Severo": [
        "................",
        "................",
        "................",
        ".......ss.......",
        ".bbb...ss...bbb.",
        ".bbbbb....bbbbb.",
        "..ssbbb..bbbss..",
        "................",
        ".......ls.......",
        ".s.....ls.....s.",
        ".Ss....ls....sS.",
        ".sSS..sSSs..SSs.",
        "..sS.mmmmmm.Ss..",
        "......ssss......",
        "......ssss......",
        "....ssssssss...."],
    "Melancólico": [
        "................",
        "................",
        ".....ssssss.....",
        "................",
        ".....bb..bb.....",
        "..bbbss..ssbbb..",
        ".bsssss..sssssb.",
        "................",
        ".......ls.......",
        "..SS...ls...SS..",
        "..ss...ls...ss..",
        ".s....sSSs....s.",
        ".ss...mmmm...ss.",
        "..s..m.ll.m..s..",
        "................",
        "......ssss......"],
    "Suave": [
        "................",
        "................",
        "................",
        "................",
        "...bbb....bbb...",
        "..b..........b..",
        ".bbbbbb..bbbbbb.",
        "................",
        "................",
        ".......ls.......",
        "..ll...ss...ll..",
        ".s............s.",
        "..s...pppp...s..",
        "......slls......",
        "................",
        "......ssss......"],
}
_LADO_CARA = {  # maçã do rosto e queixo vistos de lado (a frente fica na coluna 0 de um lado e 15 do outro)
    "Sereno": 3, "Severo": 5, "Melancólico": 4, "Suave": 1}


def _rosto(nome):
    def d(im, pele):
        c = _cores(hexc(pele)); cola(im, "north", _R[nome], c)
        n = _LADO_CARA[nome]
        for i in range(n):
            cola(im, "west", ["ss" if i < 2 else "s"], c, i, 10 + i // 2 + i % 2)
            cola(im, "east", ["ss" if i < 2 else "s"], c, 14 - i, 10 + i // 2 + i % 2)
    return d


ROSTOS = tuple((n, _rosto(n)) for n in _R)

# ---------------------------------------------------------------- olhos (o desenho do olho da esquerda de quem olha; o outro é espelho)
# k esclera preta, v íris, V brilho. Só v e V acendem.
_O = (("Violeta", ["kvVk", "kvvk"], "9b4ce6", "e3bcff"), ("Ametista", ["kkVv", "kkvv"], "b05be0", "f6d4ff"), ("Fenda", ["kkVk", "kkvk"], "8a3df0", "d7b0ff"),
      ("Prata", ["kvVk", "kvvk"], "8e9ccc", "f4f7ff"), ("Vazio", ["kkkk", "kkVk"], "5a2a8c", "a45cf0"))


def _olho(linhas, v, V):
    cores = dict(k=hexc("0b0812"), v=hexc(v), V=hexc(V))
    def d(im, so_brilho=False):
        for x, l in ((2, linhas), (10, [q[::-1] for q in linhas])):
            cola(im, "north", [q.replace("k", ".") for q in l] if so_brilho else l, cores, x, 7)
    return d


OLHOS = tuple((n, _olho(l, v, V)) for n, l, v, V in _O)

# ---------------------------------------------------------------- tatuagens de prata: traços soltos, nada que pareça número
_T = {"P": PRATA, "q": PRATA_S}


def _fios(im):
    cola(im, "north", [
        "...P........P...",
        "...P........P...",
        "..qP........Pq..",
        "..P..........P..",
        "..Pq........qP..",
        "................",
        "................",
        "................",
        "................",
        "................",
        "...P........P...",
        "...Pq......qP...",
        "....P......P....",
        "...qP......Pq...",
        "...P........P..."], _T)
    cola(im, "up", ["...q........q...", "...P........P...", "...P........P..."], _T, 0, 13)


def _diadema(im):
    cola(im, "north", [
        "................",
        ".......PP.......",
        "......P..P......",
        "PPq..qPqqPq..qPP",
        "..PPPq.PP.qPPP..",
        ".......PP.......",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        ".......PP.......",
        ".......qq......."], _T)
    for f in ("east", "west"):
        cola(im, f, ["PPPqq..qqPPPqqPP", "....P......P...."], _T, 0, 3)


def _lagrimas(im):
    cola(im, "north", [
        "................",
        "................",
        ".......qq.......",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "...P........P...",
        "...P........P...",
        "................",
        "...q........q...",
        "...P........P...",
        "......P..P......",
        ".......PP......."], _T)
    cola(im, "north", ["..q..........q.."], _T, 0, 10)


def _lua(im):
    cola(im, "north", [
        "................",
        "....PPq.........",
        "..qPq...........",
        ".qP.............",
        ".P..............",
        "P...............",
        "P...............",
        "P...............",
        "q...............",
        ".P..............",
        ".qP.............",
        "..qPP...........",
        "....qPq.........",
        "......P.........",
        "......q.........",
        "......P........."], _T)
    cola(im, "west", ["..qPPq", ".qP...", "qP....", "P....."], _T, 0, 1)
    cola(im, "up", ["....P", "....P", "...qP", "...P."], _T, 0, 12)


TATUAGENS = (("Fios do Véu", _fios), ("Diadema", _diadema), ("Lágrimas", _lagrimas), ("Lua partida", _lua))
