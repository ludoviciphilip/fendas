"""Luvas comuns (concept armas2 tipo_luvas): punho enrolado em tiras de couro cruzadas, placa de metal no pulso e três lâminas
curtas nos nós dos dedos. A mão do modelo aponta para baixo, então as lâminas descem e avançam um pouco.
`monta(A, material)` veste as duas mãos com o kit das armaduras (peça "peito", ossos dos braços)."""
from kit import acaso, hexc, liso, por, tom

# couro (não muda com o material)
C, CE, CC, CF = "684229", "4b2e1d", "875a3a", "26160d"
# placa e lâminas, do escuro ao claro (as mesmas matérias de art/armas/materiais.py, um tom abaixo na placa)
MATERIAL = {
    "madeira": ("503619", "7a5a33", "9c7a4a", "bd9a66"),
    "pedra": ("434546", "666868", "868888", "a7a9a8"),
    "cobre": ("6e3323", "a5533c", "cc735a", "eaa283"),
    "ferro": ("4a4e52", "73777b", "999da1", "c6cbce"),
    "ouro": ("7a5a1e", "b08a30", "dcb955", "f4e19a"),
    "diamante": ("1f6670", "3fa0a9", "76d0d2", "c4f2f0"),
    "netherite": ("1d181c", "3d343b", "5b5058", "8c7d86"),
}


def tiras(semente, inclina=.5, passo=5):
    """couro enrolado: tiras inclinadas, fio claro em cima de cada uma, vinco escuro embaixo; a frente e os lados alternam"""
    def p(f, u, v, W, H):
        if f in ("up", "down"): return tom(hexc(CE), .08 if f == "up" else -.2)
        sinal = -1 if f in ("south", "east") else 1
        q = int(v + sinal * inclina * u + semente) % passo
        col = hexc(CC if q == 0 else CF if q == passo - 1 else CE if q == passo - 2 else C)
        return tom(col, -.14) if u in (0, W - 1) else col
    return p


def tira(semente=0):
    """uma volta solta por cima: clara em cima, escura embaixo"""
    def p(f, u, v, W, H):
        if f == "down": return hexc(CF)
        if f == "up": return hexc(CC)
        col = hexc(CC if v == 0 else CE if v == H - 1 else C)
        if acaso(semente, f, u // 3) > .72: col = tom(col, -.12)
        return col
    return p


def metal(m, rebites=(), semente=0):
    """placa batida: fio claro em cima, sombra embaixo, poucas manchas e rebites nas colunas pedidas (frações da largura)"""
    e, b, c, l = map(hexc, MATERIAL[m])
    def p(f, u, v, W, H):
        if f == "up": return c
        if f == "down": return e
        col = c if v == 0 else e if v == H - 1 and H > 2 else b
        if 0 < v < H - 1 and acaso(semente, f, u // 3, v // 2) > .78: col = tom(b, -.14)
        if f == "north":
            for r in rebites:
                x = int(r * (W - 1))
                if H >= 3 and u in (x, x + 1) and v in (1, 2): col = l if (u, v) == (x, 1) else e if (u, v) == (x + 1, 2) else c
        return col
    return p


def lamina(m, escuro=False):
    """aço: metade clara do lado de fora, metade média, base escura"""
    e, b, c, l = map(hexc, MATERIAL[m])
    def p(f, u, v, W, H):
        if f == "up": return b
        if f == "down": return c
        if f in ("east", "west"): return b if u == 0 else e
        col = l if u == 0 else c if u < W - 1 or W < 3 else b
        return tom(col, -.12) if escuro or v == 0 else col
    return p


def dedos(f, u, v, W, H):
    """por baixo do punho fechado (o que aparece no soco): quatro dedos separados por vincos, claros na dobra"""
    q = u % 3
    if v in (0, H - 1) or q == 2: return hexc(CF)
    return hexc(CC if v < H // 2 and q == 0 else C if v < H // 2 else CE)


def monta(A, material="ferro"):
    def p(de, ate, tinta, giro=None, pivo=None): A.par("peito", "rightArm", de, ate, tinta, giro, pivo)
    e, b = MATERIAL[material][:2]
    # enrolado: miolo, punho um pouco mais largo e três voltas cruzadas
    p((-8.75, 12.3, -2.75), (-3.25, 18.0, 2.75), tiras(1))
    p((-8.85, 16.4, -2.87), (-3.15, 17.2, 2.87), tira(1), [0, 0, 9])
    p((-8.82, 15.75, -2.97), (-3.18, 16.45, 2.97), tira(2), [0, 0, -12])
    p((-8.88, 13.55, -2.97), (-3.12, 14.3, 2.97), tira(3), [0, 0, -11])
    p((-8.8, 13.05, -2.86), (-3.2, 13.75, 2.86), tira(4), [0, 0, 13])
    p((-9.02, 15.55, -2.82), (-3.02, 16.25, 2.82), tira(6), [15, 0, 0])
    # boca do antebraço: aro de metal com o couro aparecendo por dentro
    p((-9.05, 17.15, -3.02), (-2.95, 18.65, 3.02), por(metal(material, (.1, .82), 1), up=liso(CF)))
    # placa do pulso, com a saliência da frente
    p((-9.0, 14.45, -3.05), (-3.0, 15.6, 3.05), metal(material, (.08, .84), 2))
    p((-7.6, 14.2, -3.4), (-4.4, 15.9, -2.95), metal(material, (.06, .8), 3))
    # mão: dedos fechados embaixo e o polegar atravessado por dentro
    p((-8.95, 11.6, -2.98), (-3.05, 12.95, 2.98), por(tiras(3, 0, 3), down=dedos))
    p((-4.3, 13.0, -3.38), (-3.1, 15.1, -2.6), tira(5), [0, 0, -18])
    # barra dos nós dos dedos e, nela, as três lâminas: base, corpo e bico em degrau
    p((-9.1, 11.75, -3.5), (-2.9, 13.05, -2.3), por(liso(e), up=liso(b), north=liso(e)))
    dentro = [-20, 0, 0]
    for x in (-8.85, -6.65, -4.45):
        eixo = [x + .65, 12.4, -3.9]
        # base saliente e separada das vizinhas; lâmina com o bico em degrau para o lado de fora
        p((x, 11.35, -4.5), (x + 1.3, 13.45, -3.25), por(liso(b, False), north=metal(material, (), 5), up=liso(MATERIAL[material][3]), down=liso(e)))
        p((x + .15, 9.35, -4.32), (x + 1.15, 11.8, -3.62), lamina(material), dentro, eixo)
        p((x + .26, 8.1, -4.2), (x + .72, 9.4, -3.73), lamina(material, True), dentro, eixo)
