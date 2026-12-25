"""Coração do Bosque, corte masculino: ninho de galhos emaranhados sobre um capuz de madeira sem rosto, camadas de folhas
largas nos ombros e nas costas, raízes sinuosas do peito às pernas e o coração de âmbar (aberto no meio: anda solto)."""
import math
from kit import *
from vidraca_f import descola, vara
from coracao_bosque_f import FOLHAS, casca, cadeia, lamina, folha, coracao, fio, raiz, raiz2, CASCA, CASCA2, CASCAC, VEIO

VAO = "060403"
# folhas mais claras que as do vestido: no masculino é o verde que separa a folha das raízes
FOLHAS.update(viva=("14210e", "38592a", "4b7236", "5f8a43", "7da652"), mata=("101a0b", "2c4722", "3b5c2c", "4a7036", "628a45"))


def monta(A):
    c, p = A.caixa, A.par
    F1, F2, F3 = fio("7a5a38"), fio("5e432a"), fio("47311f")

    # ---- elmo: cabeça de madeira com o vão preto e o ninho
    boca = desenho(["wwwwwwwwwwwwwwwwww", "wwwwwwwwwwwwwwwwww", "wwwwwwwwwwwwwwwwww", "wwwwwwbkkkkbwwwwww", "wwwwbkkkkkkkkbwwww",
                    "wwwbkkkkkkkkkkbwww", "wwwbkkkkkkkkkkbwww", "wwwbkkkkkkkkkkbwww", "wwwbkkkkkkkkkkbwww", "wwwbkkkkkkkkkkbwww",
                    "wwwbkkkkkkkkkkbwww", "wwwwbkkkkkkkkbwwww", "wwwwbkkkkkkkkbwwww", "wwwwwbkkkkkkbwwwww", "wwwwwwbkkkkbwwwwww",
                    "wwwwwwwbkkbwwwwwww", "wwwwwwwwwwwwwwwwww"], {"w": "3d2c1e", "k": VAO, "b": "1d140d"}, base=liso("3d2c1e"))
    c("elmo", "head", (-4.75, 23.7, -5.0), (4.75, 32.4, 4.75), por(casca("3d2c1e", 31), north=boca))
    # o ninho: quatorze galhos finos em volta da copa, um subindo e o seguinte descendo, para se trançarem em X
    cores = (F1, F2, F3, F2)
    for i in range(14):
        meio = i * math.tau / 14 + (acaso("a", i) - .5) * .25
        meia = .55 + acaso("b", i) * .2
        r = 5.8 + acaso("r", i) * .9
        base = (31.8, 33.4, 32.6)[i % 3]
        sobe = (1 if i % 2 else -1) * (1.0 + acaso("y", i) * .8)
        a = (r * math.sin(meio - meia), base - sobe, -r * math.cos(meio - meia))
        b = ((r + .5) * math.sin(meio + meia), base + sobe, -(r + .5) * math.cos(meio + meia))
        vara(A, "elmo", "head", a, b, .75 + .25 * (i % 3 == 0), cores[i % 4])

    # o miolo do ninho: gravetos pintados numa caixa vazada, por dentro dos galhos, para o emaranhado fechar
    def gravetos(f, u, v, W, H):
        if f in ("up", "down"): return None
        k = {"north": 0, "south": 7, "east": 13, "west": 19}[f]
        topo = v < 2 and acaso("g", f, u // 3) < .5
        if topo: return None
        if (u + v * 2 + k) % 9 < 2: return hexc("5e432a")
        if (u - v * 3 + k) % 11 < 2: return hexc("47311f")
        return None
    c("elmo", "head", (-5.45, 30.9, -5.45), (5.45, 33.9, 5.45), gravetos)

    # ---- peito: túnica de folhas miúdas, coração e raízes
    def tunica(f, u, v, W, H):
        if f == "up": return hexc(CASCA)
        if f == "down": return hexc(VEIO)
        linha = (v + abs((u % 6) - 3)) // 4
        k = (v + abs((u % 6) - 3)) % 4
        base = hexc("2b4420") if (linha + u // 6) % 2 else hexc("223719")
        return hexc("14210e") if k == 3 else hexc("3b5c2c") if k == 0 else base
    c("peito", "body", (-4.35, 12.8, -2.45), (4.35, 24.3, 2.45), tunica)
    coracao(A, 19.8, -3.3, .92)
    for pts, t in (([(-4.6, 23.6, -3.0), (-3.0, 17.4, -3.5), (1.4, 14.6, -3.8), (4.5, 12.4, -3.1)], F1),
                   ([(4.6, 23.4, -3.05), (3.3, 17.0, -3.8), (-1.6, 13.9, -3.4), (-4.5, 12.2, -3.2)], F2)):
        cadeia(A, "peito", "body", pts, 1.05, t, .96)
    def cinta(f, u, v, W, H):
        """raízes trançadas em volta da cintura, na frente, nos lados e atrás"""
        if f in ("up", "down"): return None
        k = {"north": 0, "south": 9, "east": 17, "west": 23}[f]
        for passo, inc, cor in ((13, 1.6, "7a5a38"), (11, -1.9, "5e432a")):
            d = (u + k + v * inc + math.sin((u + k) * .4)) % passo
            if d < 2.2: return hexc(cor) if d < 1.2 else hexc("2b1f16")
        return hexc("47311f") if v in (H - 2, H - 3) else None
    c("peito", "body", (-4.75, 11.7, -3.0), (4.75, 15.6, 3.0), cinta)

    # ---- manto de folhas nos ombros: três camadas na frente, duas atrás e uma caindo por fora do braço
    def larga(osso, base, comp, larg, ang, cor, sem):
        x, y, z = base
        c("peito", osso, (x - larg / 2, y - comp, z - .3), (x + larg / 2, y, z + .3), lamina(cor, sem), [0, 0, ang], [x, y, z])
    for s, braco in ((-1, "rightArm"), (1, "leftArm")):
        o = s > 0
        for x, y, z, comp, larg, ang, cor, sem in ((4.5, 26.6, -2.7, 10.4, 6.2, 96, "viva", 1), (4.4, 25.6, -3.45, 9.8, 6.4, 62, "mata", 2),
                                                    (5.0, 23.6, -4.0, 8.6, 5.6, 28, "viva", 3), (4.4, 26.4, 2.9, 10.4, 6.6, 92, "mata", 5),
                                                    (4.6, 25.0, 3.7, 9.6, 6.4, 46, "viva", 6)):
            larga(braco, (s * x, y, z), comp, larg, s * ang, cor, sem + o)
        folha(A, "peito", braco, (s * 8.9, 25.2, 0), 8.2, 6.6, s * 30, 0, "mata", 9 + o, True)
    # ---- braços: casca, braçadeira e uma folha pendurada no antebraço
    manga = casca("2c2014", 35)

    def enrolada(f, u, v, W, H):
        if f not in ("up", "down"):
            k = (v * 2 + u + {"north": 0, "east": 5, "south": 10, "west": 15}[f]) % 13
            if k < 3: return hexc("7a5a38") if k == 0 else hexc("5e432a") if k == 1 else hexc("1d140d")
        return manga(f, u, v, W, H)
    p("peito", "rightArm", (-8.35, 12.6, -2.32), (-3.7, 24.3, 2.32), enrolada)
    p("peito", "rightArm", (-8.9, 13.4, -2.85), (-3.74, 15.8, 2.85), casca(CASCA, 36))
    for s, braco in ((-1, "rightArm"), (1, "leftArm")):
        folha(A, "peito", braco, (s * 7.4, 19.4, -3.0), 7.2, 4.8, s * 18, -4, "viva", 41 + (s > 0))
    # ---- costas: três folhas gigantes em cascata, soltas como capa (dão o volume de lado)
    for y, z, comp, larg, x, ang, rx, cor, sem in ((24.4, 4.6, 10.6, 8.6, -1.6, -9, 11, "viva", 11), (20.2, 4.6, 10.8, 8.8, 1.8, 9, 17, "mata", 12),
                                                   (15.6, 4.2, 10.4, 8.2, -.6, -4, 24, "viva", 13)):
        c("peito", "capa", (x - larg / 2, y - comp, z - .3), (x + larg / 2, y, z + .3), lamina(cor, sem), [rx, 28 if sem % 2 else -28, ang], [x, y, z])

    # ---- calça: perna de casca, folhas rentes e raízes que caem por cima delas
    p("calca", "rightLeg", (-4.25, .4, -2.32), (.16, 12.3, 2.32), casca("2a1d12", 37))
    c("calca", "body", (-4.6, 11.0, -2.8), (4.6, 12.7, 2.8), casca(CASCA2, 38))
    for s, osso in ((-1, "saia_r"), (1, "saia_l")):
        o = s > 0

        def F(x, y, z, comp, larg, ang, incl, cor, sem):
            """folha da frente ou de trás, virada uns 22 graus para fora: de perfil ainda mostra a lâmina"""
            yaw = s * (22 if z < 0 else -22)
            c("calca", osso, (s * x - larg / 2, y - comp, z - .35), (s * x + larg / 2, y, z + .35), lamina(cor, sem + o), [incl, yaw, s * ang], [s * x, y, z])
        F(3.4, 12.9, -3.2, 8.0, 6.0, 9, -5, "viva", 21)
        F(3.0, 7.6, -3.35, 7.0, 5.6, 6, -5, "mata", 23)
        F(3.0, 12.8, 3.0, 8.2, 6.2, 6, 6, "mata", 27)
        F(3.0, 7.8, 3.2, 7.2, 6.0, 8, 7, "viva", 29)
        folha(A, "calca", osso, (s * 4.8, 12.8, 0), 7.8, 6.4, s * 8, 0, "mata", 33 + o, True)
        folha(A, "calca", osso, (s * 5.1, 7.6, -.3), 6.8, 6.0, s * 7, 0, "viva", 35 + o, True)
    # seis raízes sinuosas, três por perna, da cintura ao chão
    for pts, t in (([(-4.2, 12.4, -3.8), (-2.2, 7.6, -4.6), (-3.6, 3.4, -4.3), (-5.6, .8, -5.6)], F1),
                   ([(-1.0, 12.2, -4.0), (-3.2, 8.6, -4.9), (-1.0, 3.2, -4.6), (-1.8, .8, -5.4)], F2),
                   ([(1.2, 12.4, -4.05), (3.6, 8.0, -4.8), (1.8, 3.8, -4.4), (3.2, .8, -5.6)], F1),
                   ([(4.4, 12.0, -3.8), (2.4, 9.0, -4.5), (5.0, 3.0, -4.3), (7.2, .8, -4.8)], F2),
                   ([(-4.8, 11.6, 1.6), (-6.0, 6.0, -.6), (-7.0, 1.4, 2.4)], F3),
                   ([(4.8, 11.8, 1.2), (6.0, 7.0, 2.4), (7.0, 1.4, -1.4)], F3)):
        cadeia(A, "calca", "saia_r" if pts[0][0] < 0 else "saia_l", pts, .95, t, .92)

    # ---- botas de madeira
    p("bota", "rightLeg", (-4.4, .1, -2.6), (-.35, 5.4, 2.6), casca("3d2c1e", 39))
    p("bota", "rightLeg", (-4.6, 4.6, -2.75), (-.3, 5.6, 2.75), raiz2)
    p("bota", "rightLeg", (-4.55, 0, -4.0), (-.4, 1.6, 2.7), casca(CASCA2, 40))
    descola(A)
