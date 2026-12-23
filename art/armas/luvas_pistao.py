"""Luvas especiais 'Pistão' (concept armas2 esp_luvas): punho pesado de latão com dedos em blocos, engrenagem nas costas da mão,
pistão e canos de cobre no antebraço e um núcleo de vapor ciano que brilha. A mão do modelo aponta para baixo.
`monta(A)` veste as duas mãos com o kit das armaduras (peça "peito", ossos dos braços); a esquerda é o espelho."""
from kit import acaso, desenho, hexc, por, tom

# latão, ferro escuro, cobre, aço do pistão: escuro, médio, claro, fio
L = ("5a3f17", "8c6526", "b58a39", "dcb660")
F = ("26221f", "3c3733", "56504a", "736b62")
K = ("5e2b1a", "97482a", "c2663b", "e89360")
ACO = ("5d6266", "8b9195", "b9bfc2", "dde2e4")


def chapa(cores, semente=0, rebite=True):
    """bloco de metal: fio claro em cima, sombra embaixo, manchas de gasto e um rebite em cada canto das faces grandes"""
    e, b, c, l = map(hexc, cores)
    def p(f, u, v, W, H):
        if f == "down": return e
        if f == "up": return l if u in (0, W - 1) or v in (0, H - 1) else c
        col = l if v == 0 else e if v == H - 1 and H > 2 else b
        if 0 < v < H - 1:
            r = acaso(semente, f, u // 3, v // 2)
            col = c if r > .8 or u == 0 else tom(b, -.16) if r < .18 or u == W - 1 else b
        if rebite and W >= 7 and H >= 4:
            if u in (1, W - 2) and v in (1, H - 2): col = l if v == 1 else e
        return col
    return p


def barra(cores):
    """cano ou haste: luz numa beirada, sombra na outra"""
    e, b, c, l = map(hexc, cores)
    def p(f, u, v, W, H):
        if f == "up": return c
        if f == "down": return e
        return (l if u == 0 else b if u < W - 1 else e) if H > W else (l if v == 0 else b if v < H - 1 else e)
    return p


NUCLEO = ["kkkkkkkk",
          "kaaaaaak",
          "kacwwcak",
          "kawwccak",
          "kacccwak",
          "kacwccak",
          "kaaaaaak",
          "kkkkkkkk"]
VAPOR = {"k": "14282c", "a": "1d7f8c", "c": "3fd6dd", "w": "d6ffff"}
nucleo = desenho(NUCLEO, VAPOR, brilho="acw")


def vidro(f, u, v, W, H):
    """lados do núcleo: ciano que brilha, mais escuro na beirada"""
    return (hexc("1d7f8c" if u in (0, W - 1) or v in (0, H - 1) else "3fd6dd"), True)


def dedos(f, u, v, W, H):
    """por baixo do punho: quatro blocos de ferro separados por frestas, com latão na dobra"""
    q = u % 3
    if q == 2 or v in (0, H - 1): return hexc(F[0])
    return hexc(L[2 if q == 0 else 1] if v < H // 2 else F[2 if q == 0 else 1])


def monta(A):
    def p(de, ate, tinta, giro=None, pivo=None): A.par("peito", "rightArm", de, ate, tinta, giro, pivo)

    latao, ferro, cobre, aco = chapa(L, 1), chapa(F, 2, False), barra(K), barra(ACO)

    def engrenagem(centro, raio, lado, semente, inteira=True):
        """dentes retos e (na inteira) em diagonal, disco e miolo; lado -1 = olha para a frente, 1 = para trás"""
        cx, cy, cz = centro
        def peca(a, b, saida, giro=0, cores=L):
            de, ate = (cx - a, cy - b, cz - saida), (cx + a, cy + b, cz + .5)
            if lado > 0: de, ate = (cx - a, cy - b, cz - .5), (cx + a, cy + b, cz + saida)
            p(de, ate, chapa(cores, semente, False), [0, 0, giro] if giro else None, list(centro) if giro else None)
        peca(raio, raio * .25, .24)
        peca(raio * .25, raio, .36)
        if inteira:
            peca(raio * .96, raio * .24, .12, 45)
            peca(raio * .24, raio * .96, .48, 45)
        peca(raio * .66, raio * .66, .6, cores=(L[1], L[2], L[3], "f2d488"))
        peca(raio * .27, raio * .27, .85, cores=F)

    # ---- punho: bloco de latão, dedos dobrados em blocos por baixo e na frente, polegar por dentro
    p((-9.15, 11.9, -2.85), (-2.95, 15.0, 2.95), chapa(L, 4))
    p((-9.05, 11.2, -2.65), (-3.05, 12.1, 2.4), por(ferro, down=dedos))        # o que bate no soco
    for i, x in enumerate((-9.2, -7.6, -6.0, -4.4)):                            # falanges na frente, com a unha de ferro
        p((x + .02, 11.35, -3.75 - i % 2 * .12), (x + 1.43, 13.15, -2.5), por(chapa(L, 20 + i, False), down=ferro))
    p((-4.0, 12.6, -3.55), (-2.75, 14.5, -2.2), chapa(L, 30, False), [0, 0, -20])
    # engrenagem das costas da mão, para a frente
    engrenagem((-6.9, 14.35, -3.3), 1.75, -1, 40)
    # ---- antebraço: pulso de ferro, miolo de latão e a flange larga em cima
    p((-8.9, 14.9, -2.7), (-3.2, 15.7, 2.7), ferro)
    p((-8.75, 15.6, -2.75), (-3.25, 18.5, 2.75), chapa(L, 5))
    p((-9.0, 18.3, -3.0), (-3.0, 19.0, 3.0), ferro)
    p((-9.35, 18.85, -3.15), (-2.9, 20.0, 3.15), chapa(L, 6))
    # ---- núcleo de vapor: moldura de latão e o cristal saliente
    p((-7.7, 15.35, -3.45), (-4.1, 18.4, -2.6), chapa(L, 7, False))
    p((-7.25, 15.75, -3.8), (-4.55, 18.0, -3.3), por(vidro, north=nucleo))
    # canos de cobre que descem do núcleo para a mão
    for x in (-6.85, -5.3):
        p((x, 13.9, -4.05 - (x > -6) * .1), (x + .6, 15.95, -3.35), cobre)
    # ---- pistão do lado de fora: cilindro de ferro, haste de aço e a cabeça
    p((-9.75, 16.9, -2.05), (-8.6, 18.6, -.55), ferro)
    p((-9.6, 13.9, -1.8), (-8.95, 17.0, -.8), aco)
    p((-9.9, 13.4, -2.15), (-8.85, 14.35, -.45), ferro)
    # cano em alça atrás do pistão
    p((-9.55, 14.55, 1.0), (-8.9, 18.0, 1.65), cobre)
    p((-9.45, 14.6, .2), (-8.65, 15.2, 1.55), cobre)
    p((-9.45, 17.4, .2), (-8.65, 18.0, 1.55), cobre)
    # atrás: dois canos até a mão e a engrenagem da flange
    for x in (-7.9, -4.75):
        p((x, 13.6, 2.85 + (x > -6) * .1), (x + .65, 16.9, 3.55 + (x > -6) * .1), cobre)
    engrenagem((-6.1, 17.6, 3.05), 1.5, 1, 50, False)
