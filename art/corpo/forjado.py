"""Forjados: construtos despertos de pedra, cobre e cristal. Alvo: docs/concept/ref_raw/forjado_lineup_1.webp (placas com bordas e
rebites, juntas finas, ombros enormes, antebraços e pés pesados, Coração de Brisa no peito, olhos de fenda, runas, musgo nos ombros).

Não têm sexo nem cabelo: o tipo "m" é a silhueta robusta e o "f" a esbelta, sem busto. Corpo próprio (`PECAS`), sem pele humana.
Olhos, coração e runas são uma camada acesa (`CAMADA`) na cor escolhida."""
import base
from base import cola
from kit import acaso, hexc, tom

ID = 6
NOME = "Forjado"
ESCONDE_PECAS = ("shoulder", "core", "brow")
BRILHA = True
TEXTURA_POR_TIPO = True
PELES = (("Pedra", "8b8f8c"), ("Ardósia", "58636f"), ("Cobre novo", "c0774a"), ("Cobre oxidado", "5c9886"), ("Arenito", "c4a878"))
# por matéria: (juntas, frisos de metal, pedra ou não)
_MAT = {"8b8f8c": ("3f4346", "58907a", True), "58636f": ("272d36", "a8683e", True), "c0774a": ("4a2e24", "6d7278", False),
        "5c9886": ("27423d", "b07448", False), "c4a878": ("5e4a34", "4f8a76", True)}
_HEX = {hexc(k): (hexc(j), hexc(f), p) for k, (j, f, p) in _MAT.items()}


# ---------------------------------------------------------------- silhuetas: meia-largura e meia-profundidade em pixels do modelo
def _medidas(k):
    d = {"0": -.5, "1": 0.0, "2": .55}[k[1]]
    if k[0] == "m":   # robusto
        return dict(peito=(6.0 + d, 3.2 + d * .4), junta=(3.4 + d * .6, 2.0), quadril=(4.6 + d * .5, 2.6 + d * .3), ombro=(5.8 + d * .8, 6.0 + d * .6),
                    ix=5.1 + d, ante=(4.9 + d * .7, 5.2 + d * .7), perna=(5.2 + d * .5, .2), canela=5.0 + d * .6)
    return dict(peito=(3.6 + d * .9, 2.0 + d * .4), junta=(1.5 + d * .5, 1.0), quadril=(2.8 + d * .5, 1.6 + d * .3), ombro=(2.9 + d * .6, 3.4 + d * .5),
                ix=3.6 + d * .8, ante=(2.4 + d * .4, 2.7 + d * .4), perna=(3.1 + d * .4, .65), canela=2.6 + d * .4)


def PECAS(k):
    """(osso, parte, de, ate); o lado esquerdo é o espelho do direito"""
    c = _medidas(k); pw, pd = c["peito"]; jw, jd = c["junta"]; qw, qd = c["quadril"]; ow, od = c["ombro"]; ix = c["ix"]
    fw, fd = c["ante"]; fora, dentro = c["perna"]; cw = c["canela"]
    L = [("body", "peito", [-pw, 18.25, -pd], [pw, 24.25, pd]), ("body", "cintura", [-jw, 14.75, -jd], [jw, 18.25, jd]),
         ("body", "quadril", [-qw, 12, -qd], [qw, 15, qd]),
         ("body", "peitoral", [-pw + 1.25, 19.5, pd], [pw - 1.25, 23.75, pd + 1.0])]   # a corcova das costas
    ax = max(ix, 4.0) - .25   # o meio do braço
    mx = ax + 1.5 + (.35 if k[0] == "m" else .15)
    g = 1.75 if k[0] == "m" else 1.15   # grossura do braço
    lado = [("rightArm", "braco", [-(mx + g), 17.75, -g], [-(mx - g), 21.5, g]),
            ("rightArm", "ombro", [-(ix + ow - .6), 20.5, -od / 2], [-(ix - .7), 25.25, od / 2]),
            ("rightArm", "ante", [-(mx + fw / 2), 12.75, -fd / 2], [-(mx - fw / 2), 18.0, fd / 2]),
            ("rightArm", "mao", [-(mx + fw / 2 - .5), 10.6, -fd / 2 + .55], [-(mx - fw / 2 + .5), 12.75, fd / 2 - .55]),
            ("rightLeg", "coxa", [-(fora - .6), 6.25, -g - .2], [dentro - .45, 12, g + .2]),
            ("rightLeg", "canela", [-fora, 1.5, -cw / 2], [dentro, 7.0, cw / 2]),
            ("rightLeg", "pe", [-(fora + .3), 0, -cw / 2 - 1.0], [dentro, 1.75, cw / 2 + .2])]
    for osso, parte, de, ate in lado:
        L.append((osso, parte, de, ate))
        L.append((osso.replace("right", "left"), parte, [-ate[0], de[1], de[2]], [-de[0], ate[1], ate[2]]))
    return L


# ---------------------------------------------------------------- matéria: placas com borda, rebite, veio de metal e rachadura
def _placa(cor, f, u, v, W, H, semente, veio=True):
    """uma face de placa: chanfro claro em cima e de um lado, sombra embaixo e do outro, manchas em blocos de 2x2"""
    junta, friso, pedra = _HEX[tuple(cor)]
    c = tuple(cor)
    r = acaso(semente, f, (u + (v // 3) % 2) // 3, v // 2)
    c = tom(c, .08) if r > .8 else tom(c, -.1) if r < .2 else c
    c = tom(c, {"up": .15, "down": -.36, "south": -.05, "east": -.14, "west": -.14}.get(f, 0))
    if f not in ("up", "down") and W > 3 and H > 3:
        if veio and pedra and f in ("north", "south"):   # um veio de metal em degraus, de canto a canto
            alvo = int(H * .3) + (u * 2) // 5
            if acaso("veio", semente, W, H) < .55 and v == alvo and 1 < u < W - 2: return friso if u % 4 else tom(friso, .2)
        if not pedra and acaso("pat", semente, f, u // 2, v // 2) < .07: c = tom(friso, -.12)   # pátina ou fuligem em poucas manchas
        if v == 0: return tom(c, .22)
        if v == H - 1: return tom(c, -.45)
        if u == 0: return tom(c, .1)
        if u == W - 1: return tom(c, -.3)
        if W > 6 and H > 5 and (u, v) in ((1, 1), (W - 2, 1), (1, H - 2), (W - 2, H - 2)): return tom(friso, .18 if v == 1 else -.15)   # rebites
        if pedra and acaso("racha", semente, W, H) < .4:
            x0 = int(W * (.2 + .55 * acaso("x", semente, W)))
            if v > H * .55 and u == x0 + (v % 2): return tom(c, -.36)
    return c


def _forjado(q):
    junta, friso, _ = _HEX[tuple(q.cor)]
    p, f, u, v, W, H, y = q.parte, q.f, q.u, q.v, q.W, q.H, q.y
    lado = f not in ("up", "down")
    if p in ("cintura", "braco", "coxa") :
        col = tom(junta, {"up": .14, "down": -.25, "south": -.04, "east": -.1, "west": -.1}.get(f, .04))
        if lado and p == "cintura" and v % 3 == 1: col = tom(col, .16)   # anéis da junta
        if lado and p != "cintura" and u == W // 2: col = tom(col, .2)    # a haste
        if p == "coxa" and lado and y > 8.5: return _placa(q.cor, f, u, v, W, H, 11, False)
        return col
    col = _placa(q.cor, f, u, v, W, H, {"peito": 1, "quadril": 2, "ombro": 3, "ante": 4, "mao": 5, "canela": 6, "pe": 7, "peitoral": 8}[p])
    if p == "peito" and f == "north":   # o nicho do coração: aro escuro e um fio de metal em volta
        d = abs(q.x) + abs(y - 21.0)
        if d < 2.1: return tom(junta, -.45)
        if d < 2.75: return junta
        if d < 3.4: return friso
    if p == "peito" and lado and y < 19.25: return tom(friso, -.2 if (u + v) % 2 else 0)   # cinta de metal embaixo do peito
    if p == "quadril" and lado and y > 14.25: return tom(friso, .1 if u % 3 == 0 else -.12)
    if p == "ombro" and lado and H - 3 <= v <= H - 2: return tom(friso, .12 if v == H - 3 else -.18)
    if p == "ombro" and f == "up" and (u in (0, W - 1) or v in (0, H - 1)): return tom(friso, .12)
    if p == "ante" and lado and v <= 1: return tom(friso, .18 if v == 0 else -.2)   # punho largo
    if p == "canela" and lado and v <= 1: return tom(friso, .18 if v == 0 else -.2)
    if p == "mao" and lado and u % 2 == 1 and v > 0: return tom(junta, .06)   # dedos grossos
    if p == "pe" and f == "north" and u == W // 2: return tom(junta, .04)
    return col


ROUPA = dict(pano="6d7278", barra="8b8f8c", faixa="3f4346", extra=_forjado)


# ---------------------------------------------------------------- musgo nos ombros (mais no esquerdo), com a borda escorrendo
def _musgo(semente, barra):
    cores = [hexc(h) for h in ("38521f", "527228", "739634", "9cbc4e")]

    def t(cor, f, u, v, W, H):
        if f == "down": return None
        if f != "up" and barra:
            corte = 1 + int(acaso("m", semente, u // 2, W) * barra) + (u % 2)
            if v >= H - min(corte, H - 1): return None
        r = acaso(semente, f, u // 2, v // 2, W)
        c = cores[0] if r < .2 else cores[1] if r < .6 else cores[2] if r < .9 else cores[3]
        return tom(c, .1 if f == "up" else -.1 if f in ("east", "west") else 0)
    return t


def EXTRAS_CORPO(k):
    c = _medidas(k); ix = c["ix"]; ow, od = c["ombro"]
    L = []
    for s, lado, barra, semente, quanto in ((1, "right", 3, 5, .55), (-1, "left", 4, 9, 1.0)):
        fora, dentro = ix + ow - .35, ix + ow * (1 - quanto) - .5
        a, b = sorted((-fora * s, -dentro * s))
        L.append((lado + "Arm", "peito", [a, 23.4, -od / 2 - .25], [b, 25.65, od / 2 + .25], _musgo(semente, barra), None, None))
        a, b = sorted((-(fora - .7) * s, -(dentro + .5) * s))
        L.append((lado + "Arm", "peito", [a, 25.4, -od / 4], [b, 26.2, od / 4], _musgo(semente + 1, 0), None, None))
    return L


# ---------------------------------------------------------------- olhos, coração e runas: a camada acesa
_O = (("Brisa", "3fd8ea"), ("Âmbar", "f5a524"), ("Jade", "4fd66a"), ("Violeta", "a866f0"), ("Brasa", "f0522a"))
OLHOS = tuple((n, hexc(h)) for n, h in _O)

# runas em 5x5: traços soltos (colchetes, pontas, pontos), nada que leia como número ou letra
_RUNAS = (
    ("Vigília", ("..#..", ".#.#.", ".....", "..#..", ".....")),
    ("Elos", ("##.##", "#...#", ".....", "#...#", "##.##")),
    ("Ventos", ("###..", ".....", "..###", ".....", "###..")),
    ("Sementes", ("..#..", ".....", "#.#.#", ".....", "..#..")),
)
TATUAGENS = tuple((n, None) for n, _ in _RUNAS)


def _claro(c, t=.55):
    return tuple(round(x + (255 - x) * t) for x in c)


def _olho(o, a, u, v):
    """16x2 = linhas 7 e 8 da face: duas fendas de 4 px"""
    c = OLHOS[o][1]
    if not (2 <= u <= 5 or 10 <= u <= 13): return None
    i = u - 2 if u < 8 else 13 - u   # 0 por fora, 3 por dentro
    if v == 0: return _claro(c) if i in (1, 2) else c
    return tom(c, -.25) if i in (1, 2, 3) else None


def _coracao(o, a, u, v):
    c = OLHOS[o][1]
    if u in (0, 5) or v in (0, 5): return tom(c, -.28)
    return _claro(c, .75) if (u, v) in ((2, 2), (2, 3), (3, 2)) else _claro(c, .2) if u in (2, 3) or v in (2, 3) else c


def _runa(a, u, v):
    return a > 0 and 0 <= u < 5 and 0 <= v < 5 and _RUNAS[a - 1][1][v][u] == "#"


def _onde(*lugares):
    """pinta a runa escolhida nas posições (x, y) da placa"""
    def t(o, a, u, v):
        return OLHOS[o][1] if any(_runa(a, u - x, v - y) for x, y in lugares) else None
    return t


def CAMADA(k):
    """(osso, peça que esconde, de, ate, (W, H) na textura, tinta, giro, pivo). Só a face da frente fica visível de cada placa"""
    c = _medidas(k); pw, pd = c["peito"]; qw, qd = c["quadril"]; ix = c["ix"]; fw, fd = c["ante"]; fora, dentro = c["perna"]; cw = c["canela"]
    ax = max(ix, 4.0) - .25; mx = ax + 1.5 + (.35 if k[0] == "m" else .15)
    L = [("head", None, [-4, 27.5, -4.06], [4, 28.5, -4.04], (16, 2), _olho, None, None),
         ("head", None, [-1.1, 30.1, -4.07], [1.1, 31.95, -4.05], (5, 5), _onde((0, 0)), None, None),
         ("body", "peito", [-1.2, 19.8, -pd - .65], [1.2, 22.2, -pd], (6, 6), _coracao, [0, 0, 45], [0, 21, -pd - .3])]
    for s, lado in ((1, "right"), (-1, "left")):
        ow, od = c["ombro"]
        x = -(ix + ow / 2 - .65) * s
        L.append((lado + "Arm", "peito", [x - 1.25, 20.9, -od / 2 - .04], [x + 1.25, 23.4, -od / 2 - .02], (5, 5), _onde((0, 0)), None, None))
        x = -mx * s
        L.append((lado + "Arm", "peito", [x - 1.25, 13.75, -fd / 2 - .04], [x + 1.25, 16.25, -fd / 2 - .02], (5, 5), _onde((0, 0)), None, None))
        x = -((fora - dentro) / 2) * s
        L.append((lado + "Leg", "calca", [x - 1.25, 2.6, -cw / 2 - .04], [x + 1.25, 5.1, -cw / 2 - .02], (5, 5), _onde((0, 0)), None, None))
    return L


# ---------------------------------------------------------------- cabeças: quatro silhuetas de pedra, todas com as fendas no mesmo lugar
def _cara(listras=False, sobrancelha=True, boca=True):
    def d(im, pele_):
        c = hexc(pele_); junta, friso, _ = _HEX[c]
        for face, (X, Y) in base.NA_CABECA.items():
            for v in range(16):
                for u in range(16):
                    col = _placa(c, face, u, v, 16, 16, 21 + len(face), veio=face != "north")
                    if face in ("east", "west") and 6 <= u <= 9 and 7 <= v <= 10:   # o parafuso do ouvido
                        col = tom(friso, .16 if v == 7 else -.3 if v == 10 or u == 9 else 0)
                    if face == "north":
                        if 6 <= v <= 9 and 1 <= u <= 14: col = tom(junta, -.5 if v > 6 else -.2)   # a viseira funda
                        if sobrancelha and v == 5 and 1 <= u <= 14: col = tom(c, .2)
                        if v in (9, 10) and u in (7, 8): col = tom(c, .12 if u == 7 else -.14)      # o nariz de pedra
                        if listras and 11 <= v <= 14 and 4 <= u <= 11: col = tom(junta, -.35) if u % 2 == 0 else tom(friso, .1 if v == 11 else -.1)
                        elif boca and v == 12 and 5 <= u <= 10: col = tom(junta, -.2)
                    im.putpixel((X + u, Y + v), col + (255,))
    return d


ROSTOS = (("Sentinela", _cara()), ("Grade", _cara(listras=True)), ("Cristal", _cara(boca=False)), ("Musgoso", _cara(sobrancelha=False)))


def _bloco(semente):
    return lambda cor, f, u, v, W, H: _placa(cor, f, u, v, W, H, semente, veio=False)


def _metal(cor, f, u, v, W, H):
    _, friso, _ = _HEX[tuple(cor)]
    col = tom(friso, {"up": .18, "down": -.35, "south": -.06, "east": -.14, "west": -.14}.get(f, 0))
    if f not in ("up", "down"):
        if v == 0: col = tom(col, .2)
        elif v == H - 1 and H > 2: col = tom(col, -.3)
        elif W > 6 and u % 5 == 2 and v == H // 2: col = tom(col, .25)
    return col


def _cristal(cor, f, u, v, W, H):
    c = hexc("8fe6ee")
    if f == "up" or v == 0: return (232, 254, 255)
    return tom(c, .25 if u == 0 else -.3 if u == W - 1 or f in ("east", "west") else 0 if v < H * .6 else -.18)


def _caixa(x0, x1, y0, y1, z0, z1, tinta, giro=None, pivo=None):
    return ([x0, y0, z0], [x1, y1, z1], tinta, giro, pivo)


def _par(x0, x1, y0, y1, z0, z1, tinta, giro=None, pivo=None):
    return [_caixa(x0, x1, y0, y1, z0, z1, tinta, giro, pivo),
            _caixa(-x1, -x0, y0, y1, z0, z1, tinta, giro and [giro[0], -giro[1], -giro[2]], pivo and [-pivo[0], *pivo[1:]])]


EXTRAS_POR_ROSTO = (
    # sentinela: testeira pesada, crista baixa de metal e mandíbula de bloco
    [_caixa(-4.5, 4.5, 28.9, 30.0, -4.8, -3.9, _bloco(31)), _caixa(-.8, .8, 32.0, 33.2, -4.6, 3.4, _metal),
     _caixa(-3.6, 3.6, 23.6, 25.6, -4.7, -3.7, _bloco(32)), *_par(4.0, 5.0, 25.6, 29.4, -1.5, 1.5, _metal)],
    # grade: elmo de ferreiro, aba de metal em volta e placas nas faces
    [_caixa(-4.6, 4.6, 29.1, 30.2, -4.7, 4.6, _metal), _caixa(-.6, .6, 32.0, 33.4, -4.8, -3.8, _metal),
     _caixa(-3.5, 3.5, 32.0, 32.9, -3.0, 3.5, _bloco(41)), *_par(3.0, 4.6, 23.8, 27.0, -4.7, -3.5, _bloco(42))],
    # cristal: três pontas de cristal no alto e ombreiras nas orelhas
    [_caixa(-4.4, 4.4, 28.9, 29.8, -4.6, -3.9, _metal), _caixa(-1.1, .9, 32, 36.4, -1.0, 1.0, _cristal, [-10, 0, -6], [0, 32, 0]),
     _caixa(1.2, 2.8, 31.8, 34.6, -.4, 1.2, _cristal, [-6, 0, 20], [2, 32, 0]), _caixa(-2.8, -1.4, 31.8, 34.0, .4, 1.8, _cristal, [-16, 0, -22], [-2, 32, 0]),
     *_par(4.0, 4.9, 25.0, 30.0, -2.0, 2.0, _bloco(51))],
    # musgoso: pedregulho coberto, musgo escorrendo e uma lasca de pedra de cada lado
    [_caixa(-4.4, 4.4, 31.8, 33.2, -4.5, 4.5, _musgo(61, 2)), _caixa(-2.0, 2.4, 33.2, 34.2, -1.8, 1.8, _musgo(62, 0)),
     _caixa(-4.3, -1.6, 23.7, 25.5, -4.6, -3.8, _bloco(63)), _caixa(1.2, 4.3, 23.7, 26.3, -4.55, -3.75, _bloco(64)),
     _caixa(3.9, 5.2, 27.0, 31.0, -1.6, 1.4, _bloco(65), [0, 0, 14], [4, 27, 0])],
)
EXTRAS = EXTRAS_POR_ROSTO[0]
