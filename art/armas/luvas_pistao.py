"""Luvas especiais 'Pistão' (concept armas2 esp_luvas): punho pesado de latão envelhecido com dedos em blocos, engrenagem nas
costas da mão e na flange, pistão no lado de fora, canos de cobre no lado de dentro e um núcleo de vapor ciano que brilha.
A mão do modelo aponta para baixo. `monta(A)` veste as duas mãos com o kit das armaduras (peça "peito", ossos dos braços);
a esquerda é o espelho."""
from kit import acaso, desenho, hexc, por

# escuro, médio, claro, fio
L = ("33230e", "5a401a", "785a23", "a68438")     # latão envelhecido
OURO = ("70511a", "b48c34", "dcb655", "f6de94")  # latão claro das engrenagens
F = ("1e1b19", "332e2b", "4a4440", "69615a")     # ferro escuro
K = ("431e10", "76361a", "a0512c", "cc784c")     # cobre
ACO = ("50565a", "7e8589", "adb3b6", "d8dee0")

ENGRENAGEM = ["    ll    ",
              " ll ll ll ",
              " lccccccm ",
              "  cckkcc  ",
              "llckkkkcmm",
              "llckkkkcmm",
              "  cckkcc  ",
              " lccccccm ",
              " mm mm mm ",
              "    mm    "]
FUNDO = ["  kkkkkk  ", " kkkkkkkk "] + ["kkkkkkkkkk"] * 6 + [" kkkkkkkk ", "  kkkkkk  "]   # disco escuro: os vãos dos dentes


def chapa(cores, semente=0, rebite=False):
    """bloco de metal: fio claro em cima, contorno escuro nos lados e embaixo, poucas manchas de 2x2"""
    e, b, c, l = map(hexc, cores)
    def p(f, u, v, W, H):
        borda_u = W > 3 and u in (0, W - 1)
        if f == "down": return e if borda_u or (H > 3 and v in (0, H - 1)) else b
        if f == "up": return l if borda_u or (H > 3 and v in (0, H - 1)) else c
        if v == 0: return l
        if H > 2 and v == H - 1 or borda_u: return e
        col = c if v == 1 and H > 3 else b
        if acaso(semente, f, u // 2, v // 2) > .84: col = e if (u + v) % 4 == 0 else c
        if rebite and W >= 8 and H >= 5 and u in (2, W - 3) and v in (2, H - 3): col = l if v == 2 else e
        return col
    return p


def barra(cores):
    """cano ou haste: luz numa beirada, sombra na outra"""
    e, b, c, l = map(hexc, cores)
    def p(f, u, v, W, H):
        if f == "up": return c
        if f == "down": return e
        if min(W, H) < 2 or (W == 2 and H == 2): return b
        return (l if u == 0 else b if u < W - 1 else e) if H > W else (l if v == 0 else b if v < H - 1 else e)
    return p


def roda(cores, arte=ENGRENAGEM):
    """engrenagem recortada: só a frente e as costas da chapa têm desenho, o resto é furo"""
    e, b, c, l = cores
    d = desenho(arte, {"l": l, "c": c, "m": b, "k": e}, base=None)
    return lambda f, u, v, W, H: d(f, u, v, W, H) if f in ("north", "south") else None


def vidro(f, u, v, W, H):
    """cristal de vapor: ciano que brilha, miolo claro e dois reflexos"""
    if f != "north": return (hexc("1d7f8c"), True)
    if u in (0, W - 1) or v in (0, H - 1): return (hexc("23939f"), True)
    claro = (u + v) in (4, 5) or (u - v == 2 and v > 1)
    return (hexc("e2ffff" if claro else "46e0e6"), True)


def base_punho(f, u, v, W, H):
    """por baixo do punho (o que se vê no soco): latão, com vãos finos entre os quatro dedos"""
    if f != "down": return chapa(F, 2)(f, u, v, W, H)
    e, b, c, l = map(hexc, L)
    if u in (0, W - 1) or v in (0, H - 1): return e
    if u % 3 == 0 or v == H // 2 + 1: return b
    return l if v == 1 else c


def monta(A):
    def p(de, ate, tinta, giro=None, pivo=None): A.par("peito", "rightArm", de, ate, tinta, giro, pivo)

    ferro, cobre, aco = chapa(F, 2), barra(K), barra(ACO)

    # ---- punho: bloco de latão, falanges na frente, polegar por dentro
    p((-9.0, 11.9, -2.85), (-2.95, 15.0, 2.95), chapa(L, 4, True))
    p((-8.85, 11.2, -2.6), (-3.25, 12.05, 2.4), base_punho)
    for i, x in enumerate((-9.22, -7.62, -6.09, -4.56)):
        p((x, 11.38, -3.35 - i % 2 * .12), (x + 1.45, 12.75, -2.4), chapa(L, 20 + i))
    p((-3.9, 12.5, -3.2), (-2.75, 14.3, -2.15), chapa(L, 30), [0, 0, -20])
    # engrenagem das costas da mão: sombra atrás, latão claro na frente e miolo de ferro
    p((-9.1, 11.25, -3.65), (-4.1, 16.25, -2.75), roda((F[0], F[0], F[0], F[0]), FUNDO))
    p((-9.1, 11.25, -3.95), (-4.1, 16.25, -3.65), roda(OURO))
    p((-7.1, 13.25, -4.2), (-6.1, 14.25, -2.75), chapa(F, 3))
    # ---- antebraço: pulso de ferro, miolo de latão e a flange larga em cima
    p((-8.9, 14.87, -2.73), (-3.2, 15.73, 2.73), ferro)
    p((-8.73, 15.6, -2.6), (-3.45, 18.5, 2.6), chapa(L, 5, True))
    p((-9.0, 18.35, -3.0), (-3.0, 19.1, 3.05), ferro)
    p((-9.3, 18.95, -3.15), (-2.85, 20.0, 3.2), chapa(L, 6, True))
    # ---- núcleo de vapor: moldura de ferro escuro em volta do cristal
    moldura = chapa(F, 7)
    p((-8.5, 19.25, -3.75), (-4.1, 19.9, -2.5), moldura)
    p((-8.5, 16.35, -3.75), (-4.1, 17.0, -2.5), moldura)
    p((-8.4, 16.85, -3.65), (-7.8, 19.4, -2.5), moldura)
    p((-4.8, 16.85, -3.65), (-4.2, 19.4, -2.5), moldura)
    p((-7.95, 16.87, -3.5), (-4.65, 19.38, -2.5), vidro)
    # ---- canos de cobre, por dentro: um na frente e um no lado que olha para o corpo
    p((-3.85, 13.2, -3.7), (-3.2, 18.2, -3.1), cobre)
    p((-4.3, 17.6, -3.5), (-3.35, 18.35, -2.45), cobre)
    p((-3.97, 13.0, -3.55), (-3.08, 13.65, -2.45), cobre)
    p((-3.2, 13.9, .5), (-2.6, 18.1, 1.15), cobre)
    p((-3.45, 17.5, .38), (-2.72, 18.0, 1.27), cobre)
    p((-3.45, 13.75, .38), (-2.72, 14.3, 1.27), cobre)
    # ---- pistão do lado de fora: cilindro de ferro, haste de aço e a cabeça
    p((-9.75, 16.9, -2.05), (-8.6, 18.6, -.55), ferro)
    p((-9.6, 13.9, -1.8), (-8.85, 17.0, -.8), aco)
    p((-9.9, 13.4, -2.15), (-8.75, 14.35, -.45), ferro)
    # cano em alça atrás do pistão
    p((-9.55, 14.45, 1.0), (-8.95, 18.1, 1.65), cobre)
    p((-9.43, 14.6, .2), (-8.6, 15.2, 1.53), cobre)
    p((-9.43, 17.35, .2), (-8.6, 17.95, 1.53), cobre)
    # ---- atrás: engrenagem simples na flange
    p((-8.55, 14.9, 2.45), (-3.55, 19.9, 3.45), roda((F[0], F[0], F[0], F[0]), FUNDO))
    p((-8.55, 14.9, 3.45), (-3.55, 19.9, 3.75), roda(OURO))
    p((-6.65, 16.9, 2.4), (-5.65, 17.9, 3.95), chapa(F, 9))
