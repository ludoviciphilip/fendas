"""Feéricos da Corte do Orvalho. Alvo: docs/concept/ref_raw/feerico_lineup_1.webp (pequenos, lilás ou musgo, orelhas finas, olhos
grandes e claros, roupa de folha, orvalho). As asas são as de fendas_race_parts (continuam no corpo do Fendas); as orelhas rosadas de lá saem."""
from base import cola, cores_rosto, metade, mistura, olho, rosto
from kit import acaso, hexc, tom

ID = 4
NOME = "Feérico"
ESCONDE_PECAS = ("ear",)
BRILHA = False
ALTURAS = (.88, .92, .96)   # só visual, faixa própria do povo
PELES = (("Lilás pálido", "d6c6e4"), ("Lilás", "b8a3d0"), ("Ameixa", "9880b4"), ("Broto", "b3c493"), ("Musgo", "8ca46c"), ("Musgo fundo", "6b8452"))

FOLHA, FOLHA_C, FOLHA_S = hexc("4f7a44"), hexc("7da552"), hexc("365934")
FLOR, FLOR_C = hexc("76507f"), hexc("a87bb0")
ORVALHO, ORVALHO_S = hexc("ecfdff"), hexc("8fd8e6")


def _folhas(q):
    """roupa de folhas sobrepostas, barra em ponta e irregular, cipó na cintura; pintas de orvalho nos ombros e nas costas"""
    p, y, x = q.parte, q.y, q.x
    s = x if q.f in ("north", "south") else q.z

    def folha(base_y, escura, clara):   # folhas em fileiras desencontradas, cada uma com a ponta em V sombreando a de baixo
        fileira = int((24 - base_y) / 1.5)
        a = abs((s + 8 + fileira % 2) % 2.0 - 1.0)        # 0 no meio da folha
        alto = (base_y % 1.5) / 1.5
        if alto < a * .75: return q.plano(tom(escura, -.22))
        if a < .3 and alto > .35: return q.plano(clara)
        return q.plano(escura)
    ponta = lambda: abs((s + 9) % 2.0 - 1.0)      # 0 no meio da folha, 1 entre duas
    if p in ("peito", "cintura", "busto", "peitoral", "quadril", "gluteo"):
        if y < 15.0:
            if y > 14.25: return q.plano(tom(FLOR, .0 if int((s + 8) * 2) % 3 else .3))   # cipó florido
            return folha(y, FOLHA, FOLHA_C)
        if q.fem and y < 22.5 and y > 18.0 + ponta() * 1.25: return folha(y, FLOR, FLOR_C)
        if q.fem and y >= 22.5:
            pw = q.medida["peito"][0]
            if pw - 1.6 < q.ax < pw - .8 and q.f in ("north", "south", "up"): return q.plano(FOLHA_S)
        if not q.fem and q.f in ("north", "south", "up"):   # alça de cipó em diagonal
            if abs(y - (19.0 + x * 1.1)) < .35: return q.plano(FOLHA_S)
            if abs(y - (19.5 + x * 1.1)) < .3 and int(y * 2) % 3 == 0: return q.plano(FOLHA_C)
    if p == "coxa" and y > 8.25 + ponta() * 2.0: return folha(y, FOLHA, FOLHA_C)
    if p in ("canela", "pe") and y < 3.5:   # sapatilha de folha
        if y > 3.0: return q.plano(FOLHA_C)
        if p == "pe" or y < 2.0: return q.plano(FOLHA_S if acaso(int(s * 2), int(y * 2)) < .3 else FOLHA)
        return None
    if p == "ante" and 15.5 < y < 16.5: return q.plano(FOLHA if y < 16.0 else FOLHA_C)
    if p in ("braco", "ombro", "peito", "peitoral", "busto") and q.f != "down" and y > 19.5:
        if acaso(int((s + 16) * 2), int(y * 2), ord(q.f[0]), 7) < (.035 if p in ("braco", "ombro") else .018): return ORVALHO
    return None


ROUPA = dict(pano="4f7a44", barra="7da552", faixa="76507f", extra=_folhas)


# ---------------------------------------------------------------- orelhas finas, quase de lado, com a ponta para cima
def _orelha(c, f, u, v, W, H):
    col = tom(c, {"up": .16, "down": -.18, "south": -.06, "east": -.08, "west": -.08}.get(f, .04))
    return col


def _concha(c, f, u, v, W, H):
    col = _orelha(c, f, u, v, W, H)
    return mistura(col, (222, 112, 150), .35) if f == "north" and H > 2 and 0 < v < H - 1 and u < W - 1 else col


def _lados():
    L = []
    for s in (-1, 1):
        giro, pivo = [0, 24 * s, 22 * s], [4 * s, 27, 0]
        def cx(x0, x1, y0, y1, z0, z1, tinta, s=s, g=giro, pv=pivo):
            a, b = sorted((x0 * s, x1 * s)); L.append(([a, y0, z0], [b, y1, z1], tinta, g, pv))
        cx(3.8, 7.0, 27.3, 28.0, -.25, .35, _orelha)
        cx(3.8, 5.3, 26.3, 27.6, -.24, .34, _concha)
        cx(3.8, 6.4, 25.9, 26.8, -.23, .33, _orelha, g=[0, 24 * s, 41 * s])   # fecha o triângulo sem degraus
    return L


EXTRAS = _lados()


def _cores(pele_):
    c = hexc(pele_)
    return cores_rosto(pele_, labio=(176, 70, 130), sobrancelha=mistura(c, (52, 30, 60), .55))


_R = (
    ("Curioso", metade([      # sobrancelhas soltas lá em cima, boca pequena
        "........", "........", "........",
        "...bbb..",
        "..b.....",
        "........",
        "........",
        "........",
        "........",
        "......sl",
        ".rr....s",
        "........",
        "......mm",
        "s......l",
        "Ss......",
        "SSsss..."])),
    ("Risonha", metade([      # cílios, maçãs coradas, riso aberto
        "........", "........", "........", "........",
        "..bbbb..",
        ".b......",
        "........",
        ".b......",
        "........",
        "........",
        "rrr....s",
        ".r..m...",
        ".....mtt",
        "s.....pp",
        "Ss......",
        "SSsss..."])),
    ("Sonhador", metade([     # pálpebra caída, meio sorriso
        "........", "........", "........", "........",
        "........",
        "..bbbb..",
        "..SSSS..",
        "........",
        "........",
        "......sl",
        ".ll....s",
        "........",
        "......pp",
        "s......l",
        "s.......",
        ".sssssss"])),
    ("Travessa", metade([     # uma sobrancelha no alto e sorriso de canto
        "........", "........", "........", "........",
        "...bbb..",
        ".bb.....",
        ".b......",
        "........",
        "........",
        "......sl",
        ".rr....s",
        "........",
        "......pp",
        "s......l",
        "Ss......",
        "SSsss..."], x=((11, 3, "b"), (12, 3, "b"), (13, 4, "b"), (10, 4, "."), (11, 4, "."), (12, 4, "."), (13, 5, "."), (14, 5, "."), (10, 11, "m"), (9, 12, "p")))),
)
ROSTOS = tuple((n, rosto(l, _cores)) for n, l in _R)

# olhos grandes: íris clara com brilho, sem pupila preta
_O = (("Água", "3fc4d6"), ("Orvalho", "a9d6ee"), ("Mel de flor", "e2a02e"), ("Rosa", "d8559c"), ("Folha", "5cb848"))
OLHOS = tuple((n, olho(["kvWk", "wvPw"], dict(k=hexc("2a1c34"), w=hexc("f2eef6"), v=hexc(v), P=tom(hexc(v), -.45), W=(255, 255, 255)))) for n, v in _O)

# ---------------------------------------------------------------- pintas de orvalho: gotas claras com a sombra embaixo
_T = dict(o=ORVALHO, q=ORVALHO_S)


def _gotas(im, pontos, face="north"):
    for x, y in pontos:
        cola(im, face, ["o", "q"], _T, x, y)


def _faces(im):
    _gotas(im, ((1, 9), (3, 10), (5, 9), (10, 9), (12, 10), (14, 9)))


def _testa(im):
    _gotas(im, ((3, 2), (5, 1), (10, 1), (12, 2)))
    cola(im, "north", [".oo.", "oooo", ".qq."], _T, 6, 1)


def _veu(im):
    _gotas(im, ((0, 4), (1, 1), (3, 0), (12, 0), (14, 1), (15, 4), (0, 10), (15, 10)))
    for f in ("east", "west"): _gotas(im, ((2, 3), (7, 1), (12, 4), (5, 8)), f)


def _lagrima(im):
    cola(im, "north", ["o.", "oo", "qq"], _T, 3, 9)
    _gotas(im, ((2, 13), (12, 9)))


TATUAGENS = (("Orvalho nas faces", _faces), ("Coroa de gotas", _testa), ("Sereno", _veu), ("Gota que cai", _lagrima))
