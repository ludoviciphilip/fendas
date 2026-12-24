"""Shadar-kai: elfos da Sombra. Alvo: docs/concept/ref_raw/shadar_lineup_1.webp (magros, solenes, belos; pele ardósia, olhos pretos com
brilho violeta, orelhas longas com argolas, fios de prata no rosto). Outro povo = outro arquivo com os mesmos nomes.

Desenhos em 16x16 = a face da cabeça, vista de frente. Os olhos ocupam as linhas 7 e 8, colunas 2-5 e 10-13."""
from base import cola, cores_rosto, metade, olho, rosto
from kit import hexc, tom

ID = 2                       # número permanente do povo (o mesmo de fendas:race): nunca muda
NOME = "Shadar-kai"
ESCONDE_PECAS = ("horn", "collar")   # peças de raça de "usar a minha skin" que saem de cena no corpo do Fendas
BRILHA = True                        # os olhos acendem
# cada lista só cresce no fim: o índice fica salvo no mundo (até 8 por lista)
PELES = (("Névoa", "a3a7b6"), ("Ardósia", "858a9e"), ("Ardósia azul", "697391"), ("Crepúsculo", "716683"), ("Carvão", "52566a"))
ROUPA = dict(pano="2b2835", barra="868a9e", faixa="393446", faixas=True, corrente="c3c8d8")

# ---------------------------------------------------------------- orelhas longas com argolas
PRATA, PRATA_S = hexc("dde2ee"), hexc("8d94aa")


def _orelha(c, f, u, v, W, H):
    """pele lisa: sem fio escuro nas bordas, que de longe serrilha o contorno"""
    col = tom(c, {"up": .14, "down": -.18, "south": -.06, "east": -.08, "west": -.08}.get(f, .04))
    return col


def _argola(c, f, u, v, W, H):
    if f not in ("north", "south"): return None
    if (u in (0, W - 1) and v in (0, H - 1)) or (0 < u < W - 1 and 0 < v < H - 1): return None
    return PRATA if v < H - 1 else PRATA_S


def _lados():
    L = []
    for s in (-1, 1):
        # lâmina fina: duas barras que se fecham na ponta; o giro leva a ponta para trás e para cima
        giro, pivo = [0, 44 * s, 22 * s], [4 * s, 27.25, 0]
        def cx(x0, x1, y0, y1, z0, z1, tinta, s=s, g=giro, pv=pivo):
            a, b = sorted((x0 * s, x1 * s)); L.append(([a, y0, z0], [b, y1, z1], tinta, g, pv))
        cx(3.8, 7.9, 27.55, 28.3, -.3, .35, _orelha)
        cx(3.8, 5.7, 27.0, 27.9, -.29, .34, _orelha)
        cx(3.8, 7.15, 26.55, 27.4, -.28, .33, _orelha, g=[0, 44 * s, 35 * s])   # a barra de baixo gira mais e fecha na ponta: contorno reto, sem degraus
        cx(4.15, 5.15, 25.6, 26.75, -.15, .15, _argola, g=None, pv=None)   # argola no lóbulo
    return L


EXTRAS = _lados()

# ---------------------------------------------------------------- rostos (metade esquerda, espelhada). Os dois primeiros leem como
# masculinos (queixo quadrado, boca reta), os dois últimos como femininos (queixo em V, cílios, lábio); todos valem para qualquer corpo.
def _cores(pele_):
    c = hexc(pele_)
    return cores_rosto(pele_, labio=(146, 78, 150), sobrancelha=tom(c, -.55))


_R = {
    "Sereno": metade([        # sobrancelha reta e alta, nariz longo, maçã marcada
        "........",
        "........",
        "........",
        "........",
        "........",
        ".bbbbb..",
        "........",
        "........",
        ".......l",
        "........",
        ".ll....l",
        "..ss...l",
        "......mm",
        "s......l",
        "s.......",
        ".sssssss"]),
    "Severo": metade([        # sobrancelha em ângulo, bochecha funda, mandíbula dura
        "........",
        "........",
        "........",
        ".......s",
        ".bb....s",
        "...bbb..",
        "..sssbb.",
        "........",
        ".......l",
        "l......l",
        ".Sl....l",
        "..SS..sl",
        ".....mmm",
        "s.......",
        "Ss......",
        ".SSsssss"]),
    "Melancólico": metade([   # sobrancelha que sobe para o meio, cílio longo, olheira leve
        "........", "........", "........",
        "......b.",
        "....bb..",
        "..bb....",
        ".b......",
        ".b......",
        ".......l",
        "..sss..l",
        ".ll....l",
        "..ss..s.",
        "s.....pp",
        "ss....ll",
        "Sss.....",
        "SSsss..."], x=((12, 10, "S"),)),
    "Suave": metade([         # sobrancelha em arco, pálpebra com cílio, lábio cheio
        "........",
        "........",
        "........",
        "........",
        "...bbb..",
        ".bb...b.",
        "........",
        ".b......",
        "........",
        ".......l",
        ".ll...sl",
        "........",
        "......pp",
        "s......l",
        "Ss......",
        "SSsss..."]),
}
ROSTOS = tuple((n, rosto(l, _cores)) for n, l in _R.items())

# ---------------------------------------------------------------- olhos amendoados. k esclera preta, v íris, V brilho.
_O = (("Violeta", ["kvVk", ".vv."], "9b4ce6", "e3bcff"), ("Ametista", ["kvVk", ".kk."], "b05be0", "f6d4ff"), ("Fenda", ["kkVk", ".kv."], "8a3df0", "d7b0ff"),
      ("Prata", ["kvVk", ".vv."], "8e9ccc", "f4f7ff"), ("Vazio", ["kkkk", ".kV."], "5a2a8c", "a45cf0"))
OLHOS = tuple((n, olho(l, dict(k=hexc("0b0812"), v=hexc(v), V=hexc(V)))) for n, l, v, V in _O)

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