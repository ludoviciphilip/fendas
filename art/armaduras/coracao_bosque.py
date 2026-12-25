"""Coração do Bosque, corte masculino: ninho de raízes sobre um capuz de madeira sem rosto, manto de folhas largas nos
ombros, raízes cruzadas no tronco, coração de âmbar e folhas que escorrem pelas pernas (aberto no meio: anda solto)."""
import math
from kit import *
from vidraca_f import descola, vara
from coracao_bosque_f import FOLHAS, casca, cadeia, lamina, folha, coracao, raiz, raiz2, raizc, raizm, raizs, CASCA, CASCA2, CASCAC, VEIO, MUSGO

VAO = "060403"
# folhas mais claras que as do vestido: no masculino é o verde que separa a folha das raízes
FOLHAS.update(viva=("14210e", "38592a", "4b7236", "5f8a43", "86a85a"), mata=("101a0b", "2c4722", "3b5c2c", "4a7036", "688c46"),
              seca=("1a210d", "4a5a22", "64742c", "7c8c38", "a0ac52"))
FOLHAS.update(viva=("14210e", "38592a", "4b7236", "5f8a43", "6f9a4c"), mata=("101a0b", "2c4722", "3b5c2c", "4a7036", "567e3e"))


def monta(A):
    c, p = A.caixa, A.par

    # ---- elmo: cabeça de madeira com o vão preto e o ninho
    boca = desenho(["wwwwwwwwwwwwwwwwww", "wwwwwwwwwwwwwwwwww", "wwwwwwwwwwwwwwwwww", "wwwwww kkkk wwwwww", "wwww kkkkkkkk wwww",
                    "www kkkkkkkkkk www", "www kkkkkkkkkk www", "www kkkkkkkkkk www", "www kkkkkkkkkk www", "www kkkkkkkkkk www",
                    "www kkkkkkkkkk www", "wwww kkkkkkkk wwww", "wwww kkkkkkkk wwww", "wwwww kkkkkk wwwww", "wwwwww kkkk wwwwww",
                    "wwwwwww kk wwwwwww", "wwwwwwwwwwwwwwwwww"], {"w": "3d2c1e", "k": VAO, " ": "1d140d"}, base=liso("3d2c1e"))
    madeira = casca("3d2c1e", 31)
    c("elmo", "head", (-4.75, 23.7, -5.0), (4.75, 32.4, 4.75), por(madeira, north=boca))
    p("elmo", "head", (-5.2, 23.6, -4.6), (-4.6, 29.6, -2.6), casca("4a3625", 32))
    # o ninho: três voltas de galhos em oito lados, cada vértice numa altura
    for volta, (y, r, e, fase, tinta) in enumerate(((31.5, 6.0, 1.15, 0, casca(CASCA, 33, .08)), (32.9, 6.25, .95, .39, raizc), (34.0, 5.6, .85, .15, raiz2))):
        V = [(r * math.sin(fase + i * math.pi / 4), y + (acaso("n", volta, i) - .5) * 1.5, -r * math.cos(fase + i * math.pi / 4)) for i in range(8)]
        for i in range(8):
            cadeia(A, "elmo", "head", [V[i], V[(i + 1) % 8]], e, tinta)
    for x, z, dx, dz, h in ((-4.6, -4.4, -1.6, -1.0, 2.4), (-1.6, -6.0, .9, -.3, 1.8), (2.6, -5.6, -.8, -.4, 2.6), (5.8, -2.0, 1.5, 0, 2.2),
                            (-5.8, 1.4, -1.4, .3, 2.2), (4.4, 4.4, 1.0, 1.0, 2.6)):
        cadeia(A, "elmo", "head", [(x, 33.0, z), (x + dx, 33.0 + h, z + dz)], .9, raiz if h > 2.3 else raizc)
    cadeia(A, "elmo", "head", [(-5.6, 34.0, -5.0), (-.6, 31.5, -6.3), (5.4, 33.6, -5.0)], .85, raizs, .95)

    # ---- peito: túnica de casca e folhas, coração, raízes cruzadas
    def tunica(f, u, v, W, H):
        if f == "up": return hexc(CASCA)
        if f == "down": return hexc(VEIO)
        k = (u + v // 3) % 6
        verde = acaso("t", u // 4, v // 4, f) < .5
        a, b = (("25391b", "1a2a13") if verde else ("34261a", "281c12"))
        return hexc(a) if k < 4 else hexc(b)
    c("peito", "body", (-4.35, 12.8, -2.45), (4.35, 24.3, 2.45), tunica)
    coracao(A, 19.6, -3.35, .95)
    for pts, e in (([(-4.6, 18.6, -3.2), (-.4, 14.6, -3.5), (4.6, 13.2, -3.0)], 1.05),
                   ([(4.6, 18.0, -3.3), (.4, 14.2, -3.75), (-4.7, 12.4, -3.0)], .95),
                   ([(-4.7, 15.4, -3.1), (0, 14.2, -3.95), (4.7, 16.0, -3.1)], .9)):
        cadeia(A, "peito", "body", pts, e, raiz if e > 1 else raizs, .95)
    c("peito", "body", (-4.75, 11.9, -3.05), (4.75, 13.1, 3.05), raiz2)
    c("peito", "body", (-4.7, 17.0, 2.45), (4.7, 18.0, 3.0), raiz, [0, 0, 18])
    # ---- manto de folhas nos ombros: três andares de cada lado, pontas para fora
    def larga(osso, base, comp, larg, ang, incl, cor, sem):
        """folha quase deitada sobre o ombro: a base fica junto do pescoço e a ponta escorre para fora"""
        x, y, z = base
        c("peito", osso, (x - larg / 2, y - comp, z - .12), (x + larg / 2, y, z + .12), lamina(cor, sem), [incl, 0, ang], [x, y, z])
    for s, braco in ((-1, "rightArm"), (1, "leftArm")):
        for x, y, z, comp, larg, ang, cor, sem in ((4.6, 26.0, -2.6, 9.0, 5.0, 98, "viva", 1), (4.4, 25.3, -3.2, 8.4, 5.2, 66, "mata", 2),
                                                    (4.9, 23.4, -3.5, 7.6, 4.6, 28, "viva", 3)):
            larga(braco, (s * x, y, z), comp, larg, s * ang, 0, cor, sem + (s > 0))
        for x, y, z, comp, larg, ang, cor, sem in ((4.4, 26.0, 2.8, 9.2, 5.4, 98, "mata", 5), (4.4, 24.8, 3.4, 8.4, 5.4, 58, "viva", 6)):
            larga(braco, (s * x, y, z), comp, larg, s * ang, 0, cor, sem + (s > 0))
        # folhas que cobrem o alto do ombro (placas deitadas)
        topo = lamina("mata", 9 + (s > 0), ("up", "down"))
        x0, x1 = sorted((s * 4.3, s * 11.0))

        def deitada(f, u, v, W, H, topo=topo, s=s):
            if f not in ("up", "down"): return None
            return topo(f, v, u if s > 0 else W - 1 - u, H, W)
        c("peito", braco, (x0, 24.85, -3.0), (x1, 25.05, 3.0), deitada, [0, 0, -9 * s], [s * 4.3, 24.9, 0])
    # folhas nas costas, em cascata
    for x, y, z, comp, larg, ang, cor, sem in ((-2.0, 24.6, 3.6, 9.4, 7.0, -12, "viva", 11), (2.0, 21.4, 3.3, 9.6, 7.0, 12, "mata", 12)):
        folha(A, "peito", "body", (x, y, z), comp, larg, ang, 7, cor, sem)
    cadeia(A, "peito", "body", [(-4.4, 23.8, -3.3), (-.2, 22.2, -3.7), (4.4, 23.9, -3.3)], .9, raiz, .95)

    # ---- braços: manga de casca, raízes enroladas e punho de galhos pendurados
    p("peito", "rightArm", (-8.35, 12.6, -2.32), (-3.7, 24.3, 2.32), casca("2c2014", 35))
    p("peito", "rightArm", (-8.7, 17.0, -2.65), (-3.72, 18.0, 2.65), raiz, [0, 0, 8])
    p("peito", "rightArm", (-8.9, 13.6, -2.85), (-3.74, 16.0, 2.85), casca(CASCA, 36))
    p("peito", "rightArm", (-9.7, 10.6, -1.8), (-8.9, 15.0, -1.0), raizs, [0, 0, -6])
    for s, braco in ((-1, "rightArm"), (1, "leftArm")):      # folhas penduradas no antebraço
        folha(A, "peito", braco, (s * 8.2, 18.6, -3.0), 7.4, 4.6, s * 26, -5, "viva", 41 + (s > 0))

    # ---- calça: perna de casca, folhas em escamas e raízes compridas por cima
    p("calca", "rightLeg", (-4.25, .4, -2.32), (.16, 12.3, 2.32), casca("2a1d12", 37))
    c("calca", "body", (-4.6, 11.0, -2.8), (4.6, 12.7, 2.8), casca(CASCA2, 38))

    def F(x, y, z, comp, larg, ang, incl, cor, sem):
        folha(A, "calca", "saia_r" if x < 0 else "saia_l", (x, y, z), comp, larg, ang, incl, cor, sem)
    for s in (-1, 1):
        o = s > 0
        # frente
        F(s * 3.9, 12.9, -3.45, 7.8, 5.8, s * 15, -8, "viva", 21 + o)
        F(s * 4.3, 8.2, -3.5, 7.0, 5.6, s * 21, -8, "mata", 23 + o)
        F(s * 3.6, 5.2, -3.7, 4.6, 4.6, s * 18, -7, "viva", 25 + o)
        F(s * 1.7, 7.0, -3.9, 5.4, 3.6, s * 7, -9, "mata", 39 + o)
        # costas
        F(s * 2.6, 12.8, 3.1, 8.0, 6.0, s * 8, 8, "mata", 27 + o)
        F(s * 3.3, 8.0, 3.55, 7.0, 6.0, s * 13, 10, "viva", 29 + o)
        # flancos
        for x, y, z, comp, larg, ang, cor, sem in ((4.85, 12.8, 0, 7.6, 6.2, 19, "mata", 33), (5.5, 7.8, -.4, 6.6, 6.0, 21, "viva", 35)):
            folha(A, "calca", "saia_r" if s < 0 else "saia_l", (s * x, y, z), comp, larg, s * ang, 0, cor, sem + o, True)
    # raízes compridas, da cintura à barra
    for pts, e in (([(-1.2, 12.4, -4.1), (-1.8, 7.0, -4.8), (-3.4, 1.4, -5.0)], .85), ([(.9, 12.3, -4.15), (1.0, 6.8, -4.9), (2.6, 1.0, -5.0)], .8)):
        cadeia(A, "calca", "saia_r" if pts[0][0] < 0 else "saia_l", pts, e, raizs, .9)
    cadeia(A, "calca", "saia_r", [(-3.6, 11.8, -3.7), (-6.6, 2.0, -4.4)], .75, raiz)
    cadeia(A, "calca", "saia_l", [(3.6, 11.8, -3.75), (6.4, 3.4, -4.5)], .75, raiz)

    # raízes cruzadas por cima das folhas e pontas que se abrem perto do chão
    def teia(lado):
        def t(f, u, v, W, H):
            if f != "north": return None
            x = u if lado < 0 else W - 1 - u
            for a, b, larg in ((2 - v * .0, .45, 2), (9, -.4, 2), (14, -.9, 1.6)):
                d = x - (a + (v - 4) * b)
                if 0 <= d < larg: return hexc("6e5436") if d < 1 else hexc(CASCA2)
            return None
        return t
    c("calca", "saia_r", (-6.0, 1.2, -4.75), (-.1, 9.4, -4.55), teia(-1))
    c("calca", "saia_l", (.1, 1.2, -4.8), (6.0, 9.4, -4.6), teia(1))
    for s, osso in ((-1, "saia_r"), (1, "saia_l")):
        cadeia(A, "calca", osso, [(s * 3.0, 3.4, -4.4), (s * 6.0, 1.0, -4.9), (s * 8.2, .9, -5.4)], 1.0, raizs, .8)
        cadeia(A, "calca", osso, [(s * 4.6, 3.2, 1.0), (s * 7.8, .9, 2.4)], 1.0, raiz, .8)

    # ---- botas de madeira
    p("bota", "rightLeg", (-4.4, .1, -2.6), (-.35, 5.4, 2.6), casca("3d2c1e", 39))
    p("bota", "rightLeg", (-4.6, 4.6, -2.75), (-.3, 5.6, 2.75), raiz2)
    p("bota", "rightLeg", (-4.55, 0, -4.0), (-.4, 1.6, 2.7), casca(CASCA2, 40))
    descola(A)
