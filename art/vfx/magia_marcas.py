"""Corte no cenário (src/combat/marcas.ts): o risco, a fenda, a estrela, o furo e a rachadura que os golpes fortes
deixam na face do bloco. Cada desenho é traçado à mão (pontos e larguras), sem ruído: fundo escuro, parede em sombra de um
lado e lábio de pedra clara partida do outro, para ler como corte e não como adesivo.

Cada um sai em dois efeitos: `marca_<forma><v>_q` (nasce em brasa, aceso) e `marca_<forma><v>` (pedra fria, iluminada pelo
mundo, que no fim se desfaz em pedaços de 2 px). O bloco é o mesmo para os dois; 32 px = 1 bloco."""
import numpy as np
from PIL import Image

# classes de pixel
FUNDO, BEIRA, SOMBRA, LABIO, LASCA, FIO, GRAO, FACE = 1, 2, 3, 4, 5, 6, 7, 8


def rgb(s): return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def cores(fundo, beira, sombra, labio, lasca, fio, face, grao=None):
    d = {FUNDO: rgb(fundo), BEIRA: rgb(beira), SOMBRA: rgb(sombra), LABIO: rgb(labio), LASCA: rgb(lasca), FIO: rgb(fio), FACE: rgb(face)}
    if grao:
        d[GRAO] = rgb(grao)
    return d


# nasce num clarão; logo o fundo escurece e só a borda fica em brasa: cheio de laranja parecia tinta, não corte
QUENTE = [cores("fffdf0", "ffd85a", "f28a2a", "ffeaa8", "fff1c0", "ffb240", "fff0b8", "ffe9a0"),
          cores("5a1a0e", "ffb63c", "b4421a", "ffd880", "ffc070", "e0641e", "f27a22", "f89a40"),
          cores("1c0e0c", "c24a1c", "56281e", "e8a066", "b8907a", "6a2a1e", "7c2a14", "a8502a")]
PEDRA = cores("0f0d0f", "242021", "3e3a3b", "cfc9bc", "a59e95", "2b2728", "605956")
MORNA = [cores("130c0c", "622414", "443c3b", "dcbc9e", "a89483", "33282a", "82462c"),
         cores("100c0d", "341c18", "403a3b", "d4c4b2", "a69c92", "2b2728", "66504a")]


def disco(m, x, y, r, v):
    yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]] + .5
    m[np.hypot(xx - x, yy - y) <= r] = v


def traco(m, pts, v=1):
    """pts = [(x, y, meia_largura)]: cobre os pixels a até a largura interpolada do caminho"""
    yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]] + .5
    for (ax, ay, aw), (bx, by, bw) in zip(pts, pts[1:]):
        dx, dy = bx - ax, by - ay
        t = np.clip(((xx - ax) * dx + (yy - ay) * dy) / max(dx * dx + dy * dy, 1e-6), 0, 1)
        m[np.hypot(xx - ax - t * dx, yy - ay - t * dy) <= aw + (bw - aw) * t] = v


def risca(m, pts):
    """fio de 1 px, ligado pelos lados e cantos"""
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        n = int(max(abs(bx - ax), abs(by - ay), 1))
        for i in range(n + 1):
            x, y = int(round(ax + (bx - ax) * i / n)), int(round(ay + (by - ay) * i / n))
            if 0 <= y < m.shape[0] and 0 <= x < m.shape[1]:
                m[y, x] = 1


def monta(W, H, cortes, fios=(), lascas=(), graos=()):
    """classes de cada pixel. A luz vem de cima e da esquerda: a parede desse lado fica em sombra e a oposta acende"""
    corpo = np.zeros((H, W), np.uint8)
    for c in cortes:
        traco(corpo, c)
    cheio = corpo > 0
    viz = lambda dx, dy: np.roll(np.roll(cheio, dy, 0), dx, 1)      # o vizinho em (-dx, -dy)
    dentro = cheio & viz(1, 0) & viz(-1, 0) & viz(0, 1)
    k = np.zeros((H, W), np.uint8)
    k[cheio] = BEIRA
    k[dentro] = FUNDO
    k[dentro & ~(viz(-2, 0) & viz(0, -2))] = FACE                   # a outra parede do talho, que pega luz: é o que dá fundo
    yy, xx = np.mgrid[0:H, 0:W]
    grosso = dentro.copy()                                            # só onde o talho tem corpo ganha lábio e sombra:
    for _ in range(2):                                                # na ponta fina eles viravam listras, como patas
        grosso = grosso | np.roll(grosso, 1, 0) | np.roll(grosso, -1, 0) | np.roll(grosso, 1, 1) | np.roll(grosso, -1, 1)
    sombra = ~cheio & grosso & viz(-1, 0)                             # à esquerda do corte
    labio = ~cheio & grosso & (viz(1, 0) | viz(0, 1))                 # à direita e embaixo
    k[sombra & ((yy + 2 * (xx // 5)) % 9 < 7)] = SOMBRA
    k[labio & ((yy + xx // 2) % 9 < 7)] = LABIO                        # partido: lábio contínuo lê como contorno de adesivo
    f = np.zeros((H, W), np.uint8)
    for p in fios:
        risca(f, p)
    k[(f > 0) & ~cheio] = FIO
    for x, y, forma in lascas:                                        # lasca solta: topo claro, pé escuro
        for j, linha in enumerate(forma):
            for i, c in enumerate(linha):
                if c != "." and 0 <= y + j < H and 0 <= x + i < W:
                    k[y + j, x + i] = {"c": LASCA, "l": LABIO, "s": SOMBRA, "f": FUNDO}[c]
    g = [(x, y) for x, y in graos if k[y, x] == 0]
    return k, g


L1 = ("cc.", "lcs", ".ss")
L2 = ("lc", "ss")
L3 = (".c.", "css")
L4 = ("c", "s")


def desenhos():
    """(nome, W, H, classes, grãos)"""
    d = {}

    def novo(nome, W, H, **kw):
        d[nome] = (W, H) + monta(W, H, **kw)

    # ---------------- lâminas finas: um talho comprido que afina nas duas pontas ----------------
    novo("risco1", 16, 40,
         cortes=[[(9.5, 1.5, 0), (8.8, 9, 0.65), (7.6, 17, 1.2), (7.9, 23, 1.4), (7.0, 31, 0.79), (6.2, 38.5, 0)]],
         fios=[[(8, 17), (11, 13), (11, 10)], [(7, 25), (4, 29), (4, 31)]],
         lascas=[(11, 20, L2), (3, 14, L4)],
         graos=[(12, 16), (3, 23), (11, 28), (5, 8), (13, 24)])
    novo("risco2", 16, 40,
         cortes=[[(7.0, 2.5, 0), (7.4, 12, 0.9), (8.6, 20, 1.2), (8.3, 28, 0.83), (9.4, 37.5, 0)],
                 [(3.4, 14, 0), (3.8, 19, 0.6), (4.0, 26, 0)]],
         fios=[[(9, 20), (12, 16)], [(9, 29), (11, 32), (11, 34)]],
         lascas=[(12, 24, L4), (11, 11, L2)],
         graos=[(12, 20), (2, 11), (6, 33), (13, 29), (5, 6)])
    # ---------------- machado, alabarda, espadona: fenda larga, de beiras quebradas ----------------
    novo("fenda1", 24, 46,
         cortes=[[(13.0, 1.5, 0), (12.5, 7, 1.0), (14.0, 11, 1.8), (11.0, 17, 3.1), (12.6, 23, 3.6), (10.4, 29, 2.8), (12.4, 34, 1.9), (11.0, 38, 1.1), (11.8, 44.5, 0)]],
         fios=[[(14, 21), (18, 18), (19, 13), (21, 11)], [(9, 27), (5, 31), (5, 35), (3, 38)], [(12, 33), (16, 37), (16, 40)], [(9, 16), (6, 14), (4, 10)]],
         lascas=[(17, 24, L1), (4, 20, L3), (15, 32, L2), (7, 6, L4), (18, 29, L4)],
         graos=[(20, 20), (2, 26), (19, 36), (6, 41), (3, 15), (21, 31), (17, 8)])
    novo("fenda2", 24, 46,
         cortes=[[(10.0, 2.5, 0), (11.6, 9, 1.4), (10.0, 14, 2.0), (13.0, 21, 3.4), (11.8, 27, 3.3), (13.4, 32, 2.0), (11.6, 40, 1.2), (12.0, 44.0, 0)],
                 [(12.0, 24, 2.0), (8.0, 31, 1.2), (6.6, 37, .6), (6.8, 40, 0)]],
         fios=[[(15, 19), (19, 20), (21, 17)], [(10, 17), (6, 16), (4, 12)], [(14, 31), (18, 35), (18, 38)]],
         lascas=[(17, 24, L3), (4, 24, L2), (15, 8, L4), (19, 30, L1), (2, 33, L4)],
         graos=[(21, 25), (3, 19), (17, 41), (8, 43), (5, 7), (20, 13)])
    # ---------------- maça e martelo: estrela curta de rachaduras em volta do afundado ----------------
    novo("estrela1", 36, 36,
         cortes=[[(15.0, 16.5, 1.6), (18.5, 18.0, 4.2), (21.0, 19.5, 1.4)],
                 [(18, 17, 2.1), (16.0, 11, 1.3), (17.5, 7, .8), (16.5, 2.5, 0)],
                 [(20, 18, 1.9), (25.5, 16.5, 1.2), (28.0, 12.5, .7), (33.0, 11.0, 0)],
                 [(20, 20, 1.8), (23.5, 25.0, 1.2), (28.5, 27.0, .7), (30.0, 31.5, 0)],
                 [(17, 20, 2.0), (13.0, 25.5, 1.2), (13.5, 29.0, .7), (10.5, 34.0, 0)],
                 [(16, 17, 1.9), (10.5, 18.5, 1.1), (7.5, 15.5, .6), (2.5, 16.0, 0)]],
         fios=[[(17, 8), (21, 5)], [(26, 16), (29, 19), (33, 19)], [(13, 26), (8, 27), (6, 30)], [(9, 17), (8, 21), (5, 23)], [(12, 13), (9, 9), (9, 7)],
               [(22, 12), (25, 9), (25, 7)], [(12, 12), (14, 9)], [(24, 22), (28, 21)]],
         lascas=[(23, 8, L1), (8, 22, L3), (25, 30, L2), (4, 9, L4), (19, 27, L2), (31, 16, L4), (10, 5, L4)],
         graos=[(5, 5), (30, 6), (33, 26), (20, 33), (3, 28), (27, 3), (15, 32), (33, 22)])
    novo("estrela2", 36, 36,
         cortes=[[(16.0, 19.5, 1.5), (18.0, 17.0, 4.0), (20.5, 16.0, 1.5)],
                 [(18, 16, 2.0), (21.5, 10.5, 1.3), (21.0, 6.5, .8), (24.5, 2.5, 0)],
                 [(20, 18, 2.0), (26.0, 20.5, 1.2), (29.0, 19.0, .7), (33.5, 22.5, 0)],
                 [(18, 20, 1.9), (18.5, 26.0, 1.1), (22.0, 29.5, .7), (21.0, 33.5, 0)],
                 [(16, 18, 2.0), (10.0, 22.0, 1.2), (8.5, 26.0, .7), (4.0, 27.5, 0)],
                 [(16, 16, 1.8), (11.5, 11.5, 1.1), (7.0, 11.0, .6), (3.5, 6.5, 0)]],
         fios=[[(21, 8), (17, 5), (17, 3)], [(28, 20), (29, 25), (32, 27)], [(19, 27), (14, 30)], [(9, 24), (4, 21), (2, 21)], [(11, 11), (13, 6)],
               [(25, 14), (30, 12)], [(12, 25), (13, 29)]],
         lascas=[(26, 8, L3), (10, 29, L1), (27, 27, L2), (5, 15, L2), (30, 5, L4), (14, 9, L4)],
         graos=[(9, 4), (32, 17), (30, 32), (15, 33), (2, 13), (28, 2), (5, 31)])
    # ---------------- lança e tridente: um furo fundo, de boca levantada, e um risco curto de entrada e de saída ----------------
    novo("furo1", 16, 24,
         cortes=[[(7.6, 11.0, 2.6), (8.4, 13.4, 3.4), (8.4, 14.6, 2.4)],
                 [(7.8, 9, 1.3), (8.2, 2.5, 0)],
                 [(8.6, 16, 1.0), (8.2, 21.5, 0)]],
         fios=[[(11, 11), (13, 8)], [(5, 16), (3, 19)]],
         lascas=[(12, 15, L2), (2, 9, L4)],
         graos=[(13, 19), (2, 5), (12, 4)])
    novo("furo2", 16, 24,
         cortes=[[(8.6, 10.6, 2.4), (7.6, 12.8, 3.3), (8.0, 14.4, 2.2)],
                 [(9.4, 9.5, 1.2), (11.0, 3.0, 0)],
                 [(7.4, 15.5, 1.0), (7.0, 20.5, 0)]],
         fios=[[(4, 11), (2, 9)], [(11, 14), (13, 15), (14, 18)]],
         lascas=[(3, 16, L2), (12, 9, L4), (10, 20, L4)],
         graos=[(2, 4), (13, 21), (3, 21)])
    # ---------------- luvas: o afundado do punho, achatado, com três trincas desiguais ----------------
    novo("racha1", 20, 20,
         cortes=[[(7.6, 9.4, 2.0), (10.6, 10.4, 3.2), (12.8, 9.6, 1.6)],
                 [(10, 9, 1.4), (8.0, 5.0, .7), (8.6, 2.0, 0)],
                 [(12, 11, 1.4), (13.8, 14.6, .7), (17.0, 16.5, 0)],
                 [(8, 11, 1.3), (5.0, 12.4, .6), (2.5, 16.0, 0)]],
         fios=[[(14, 8), (16, 6), (18, 6)], [(9, 13), (10, 17)], [(5, 8), (3, 6)]],
         lascas=[(14, 3, L2), (3, 3, L4), (6, 16, L4)],
         graos=[(1, 10), (18, 11), (13, 18)])
    return d


def pinta(k, pal, graos=(), fica=None):
    out = np.zeros(k.shape + (4,), np.uint8)
    for c, cor in pal.items():
        out[k == c] = cor + (255,)
    if GRAO in pal:
        for x, y in graos:
            out[y, x] = pal[GRAO] + (255,)
    if fica is not None:
        out[~fica] = 0
    return Image.fromarray(out)


def pedacos(k, passo):
    """o desfazer: some em blocos de 2 px, das pontas para o meio; a ordem é fixa (sem sorteio)"""
    H, W = k.shape
    yy, xx = np.mgrid[0:H, 0:W] // 2
    longe = np.hypot((xx * 2 + 1 - W / 2) / (W / 2), (yy * 2 + 1 - H / 2) / (H / 2))
    ordem = ((xx * 5 + yy * 3 + (xx * yy) % 4) % 11) / 11
    nota = ordem * .65 + (1 - np.clip(longe, 0, 1)) * .35
    return nota >= passo


def quadros_de(W, H, k, graos):
    vazio = Image.new("RGBA", (W, H))
    quente = [pinta(k, QUENTE[0], graos), pinta(k, QUENTE[1], graos[::2]), pinta(k, QUENTE[2]), vazio]
    pedra = pinta(k, PEDRA)
    fria = [pinta(k, MORNA[0]), pinta(k, MORNA[1])] + [pedra] * 9 + [pinta(k, PEDRA, fica=pedacos(k, p)) for p in (.24, .44, .62, .80)] + [vazio]
    return quente, fria


def geometria(W, H):
    w, h = W / 2, H / 2  # 32 px por bloco: 2 px por unidade do modelo
    return [{"name": "raiz", "pivot": [0, 0, 0]},
            {"name": "mira", "parent": "raiz", "pivot": [0, 0, 0]},                       # -90 põe a folha em pé, na parede
            {"name": "gira", "parent": "mira", "pivot": [0, 0, 0],                        # o rumo do corte dentro da face
             "cubes": [{"origin": [-w / 2, 0, -h / 2], "size": [w, 0, h], "uv": {"up": {"uv": [W, H], "uv_size": [-W, -H]}}}]}]


ANIM = {"mira": {"rotation": ["query.property('fendas:inclina')", 0, 0]}, "gira": {"rotation": [0, "query.property('fendas:rola')", 0]}}


def efeitos(V):
    out = {}
    for nome, (W, H, k, graos) in desenhos().items():
        quente, fria = quadros_de(W, H, k, graos)
        # `longo` dá a propriedade fendas:inclina; o lado quente brilha no Vibrant Visuals, a pedra fria não
        base = dict(tam=(W, H), longo=True, anim=ANIM, bones=geometria(W, H))
        out[f"marca_{nome}_q"] = dict(base, quadros=quente, dura=9, mer=[0, 255, 255])
        out[f"marca_{nome}"] = dict(base, quadros=fria, dura=44, mer=[0, 0, 255])
    return out
