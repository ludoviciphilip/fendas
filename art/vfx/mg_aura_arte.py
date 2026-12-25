"""Traços da aura de conjuração, um jogo por domínio: usados pela camada do jogador (scripts/gen_aura.py) e pelas
explosões em entidade (art/vfx/magia_aura.py). A ordem dos domínios é a de SINAIS em addon/src/magia/sinais.ts."""
import math

TAU = math.tau
CIMA = -math.pi / 2
FIO, PE, ALTO, N = (10, 48), (16, 16), (24, 64), 6
BRACO, MOLDURA, PECA = (8, 24), (12, 16), (16, 16)
CINZA = "ffffff e6e0f0 b9aecd 8a7ba6 5c4d7a 2c2440"


def paletas(V):
    h = V.h
    return {"fogo": V.BRASA, "gelo": V.GELO, "raio": V.RAIO, "agua": V.MAR,
            "realidade": h("ffffff e6fbff 8fe3ff 5aa6f0 6a55c8 241c5c"), "luz": V.OURO, "sombra": V.TREVAS,
            "bencao": h("ffffff fff6cf ffe08a bfe6ff 6ea8e8 33508f"), "maldicao": h("fde8ff e58cf0 b23fc4 7a1f86 4a0f55 1c0624"),
            "necromancia": V.ESPECTRO, "tempo": h("ffffff fff2c4 e8c46a 9a8fd0 54529c 23204a"), "vida": h("fffff0 eaffb0 9fe36a 4aa84a 27703a 123a22"),
            "ilusao": V.ESPELHO, "transmutacao": h("fff8e0 ffd98a e8a04a 5fc4b0 2f7a80 143c48"), "adivinhacao": V.NOITE}


def motivo(V, c, dom, x, y, r, gira=0.0):
    """a peça que diz de que domínio é, centrada em (x, y), com raio perto de `r`"""
    T1, T2, T3, T4 = V.T1, V.T2, V.T3, V.T4
    if dom == "fogo":
        V.lingua(c, x, y + r * .7, r * .9, r * 2.3, math.sin(gira) * r * .5, T4)
    elif dom == "gelo":
        V.cristal(c, x, y + r, r * 2.4, r * .7, math.sin(gira) * .35)
    elif dom == "raio":
        V.raio_(c, [(x + r * .5, y - r * 1.4), (x - r * .6, y - r * .1), (x + r * .5, y + r * .1), (x - r * .4, y + r * 1.4)], 0)
    elif dom == "agua":
        c.poli([(x, y - r * 1.8), (x + r * .8, y), (x - r * .8, y)], T3)
        c.disco(x, y + r * .2, r * .85, T3)
        c.disco(x - r * .25, y, r * .35, T1)
    elif dom in ("realidade", "transmutacao"):
        pts = [(x + math.cos(gira + i * TAU / (4 if dom == "realidade" else 3)) * r * 1.3, y + math.sin(gira + i * TAU / (4 if dom == "realidade" else 3)) * r * 1.3) for i in range(5 if dom == "realidade" else 4)]
        c.linha(pts, T2, 2 if r > 3 else 1)
        c.disco(x, y, max(1, r * .3), T1)
    elif dom in ("luz", "adivinhacao", "ilusao"):
        if dom == "ilusao":
            c.losango(x, y, r * .8, r * 1.4, T3)
            c.losango(x, y, r * .35, r * .7, T1)
        else:
            c.estrela(x, y, r * 1.7, T2)
            c.disco(x, y, r * .45, T1)
    elif dom == "sombra":
        pts = [(x + math.sin(i * .9 + gira) * r, y + r * 1.6 - i * r * .65) for i in range(6)]
        for i in range(5):
            c.linha(pts[i:i + 2], T4 if i < 2 else T3, max(1, round(r * (.9 - i * .14))))
        c.disco(x, y + r * 1.3, max(1, r * .3), T2)
    elif dom == "bencao":
        for s in (-1, 1):
            c.poli([(x, y + r * .3), (x + s * r * 1.5, y - r), (x + s * r * .9, y + r * .1), (x + s * r * 1.2, y + r * .4)], T3)
        c.linha([(x, y - r), (x, y + r)], T1, 1)
    elif dom == "maldicao":
        c.poli([(x, y - r * 1.8), (x + r * .55, y + r), (x - r * .55, y + r)], T3)
        c.linha([(x - r * 1.2, y + r * .2), (x, y + r * .6), (x + r * 1.2, y - r * .4)], T4, 2 if r > 3 else 1)
        c.linha([(x, y - r), (x, y + r * .5)], T1, 1)
    elif dom == "necromancia":
        c.linha([(x, y), (x + math.sin(gira) * r, y + r * 2)], T4, max(1, round(r * .6)))
        c.disco(x, y, r, T3)
        c.disco(x, y, r * .65, T1)
        if r > 2.5:
            for s in (-1, 1):
                c.disco(x + s * r * .35, y, r * .18, .1)
    elif dom == "tempo":
        c.losango(x, y, r, r * 1.4, T3)
        c.losango(x, y, r * .4, r * .6, T1)
    else:  # vida
        a = CIMA + math.sin(gira) * .7
        ux, uy = math.cos(a), math.sin(a)
        c.poli([(x + ux * r * 1.6, y + uy * r * 1.6), (x - uy * r * .8, y + ux * r * .8), (x - ux * r * 1.4, y - uy * r * 1.4), (x + uy * r * .8, y - ux * r * .8)], T3)
        c.linha([(x - ux * r * 1.3, y - uy * r * 1.3), (x + ux * r, y + uy * r)], T1, 1)


def fio(V, dom, k):
    """uma fita que sobe enrolando, com duas peças do domínio; some em direção ao alto"""
    W, H = FIO
    c, u = V.Tela(W, H), k / N
    pts = [(W / 2 + 2.6 * math.sin(y * .23 + u * TAU), y) for y in range(4, H, 2)]
    for i in range(len(pts) - 1):
        f = i / len(pts)                                  # 0 no alto
        if f < .3 and (i + k) % 3:
            continue
        c.linha(pts[i:i + 2], V.T3 if f > .45 else V.T4, 4 if f > .6 else 3)
        if f > .55:
            c.linha(pts[i:i + 2], V.T2, 2 if f > .75 else 1)
    for i in range(2):
        v = (u + i / 2) % 1
        y = H - 6 - v * (H - 12)
        motivo(V, c, dom, W / 2 + 2.6 * math.sin(y * .23 + u * TAU), y, 3.4 * (1 - v * .45), u * TAU + i * 2)
    return c


def pe(V, dom, k):
    """o que brota junto aos pés"""
    W, H = PE
    c, u = V.Tela(W, H), k / N
    c.linha([(1, H - 2), (W - 2, H - 2)], V.T3, 1)
    for i, x in enumerate((4, 8, 12)):
        v = (u + i * .37) % 1
        motivo(V, c, dom, x, H - 4 - v * 8, 3.2 * (1 - v * .6), u * TAU + i)
    return c


def alto(V, dom, k):
    """a labareda grande das costas: duas fitas e três peças maiores"""
    W, H = ALTO
    c, u = V.Tela(W, H), k / N
    for s, fase in ((-1, 0), (1, 2.4)):
        pts = [(W / 2 + s * (2 + y * .11) + 3 * math.sin(y * .17 + u * TAU + fase), y) for y in range(8, H, 3)]
        for i in range(len(pts) - 1):
            f = i / len(pts)
            if f < .35 and (i + k) % 2:
                continue
            c.linha(pts[i:i + 2], V.T4 if f < .5 else V.T3, max(1, round(4 * f)))
            if f > .55:
                c.linha(pts[i:i + 2], V.T2, 1)
    for i in range(3):
        v = (u + i / 3) % 1
        motivo(V, c, dom, W / 2 + math.sin(v * TAU + i * 2) * 5, H - 9 - v * (H - 20), 5.2 * (1 - v * .5), u * TAU + i * 2)
    return c


def braco(V, dom, k):
    """energia que sobe pelo braço: y=0 no ombro (rala), o pé na mão (cheia)"""
    W, H = BRACO
    c, u = V.Tela(W, H), k / N
    for s, fase in ((-1, 0), (1, math.pi)):
        pts = [(W / 2 - .5 + s * 2.6 * math.sin(y * .42 + u * TAU + fase), y) for y in range(1, H, 2)]
        for i in range(len(pts) - 1):
            f = i / len(pts)
            if f < .3 and (i + k) % 2:
                continue
            c.linha(pts[i:i + 2], V.T4 if f < .2 else V.T3 if f < .5 else V.T2, 3 if f > .55 else 2)
            if f > .75:
                c.linha(pts[i:i + 2], V.T1, 1)
    v = (u * 2) % 1
    y = H - 5 - v * (H - 9)
    motivo(V, c, dom, W / 2 - .5, y, 2.6 * (1 - v * .4), u * TAU)
    c.linha([(1, H - 1), (W - 2, H - 1)], V.T1, 1)
    return c


def moldura(V):
    """contorno: só a borda, o miolo fica vazio"""
    W, H = MOLDURA
    c = V.Tela(W, H)
    for pts in ([(0, 0), (W - 1, 0), (W - 1, H - 1), (0, H - 1), (0, 0)],):
        c.linha(pts, V.T3, 1)
    for x, sx in ((0, 1), (W - 1, -1)):
        for y, sy in ((0, 1), (H - 1, -1)):
            c.linha([(x + sx * 3, y), (x, y), (x, y + sy * 4)], V.T1, 1)
    return c


def peca(V, dom, k):
    """uma peça grande do domínio, solta"""
    W, H = PECA
    c, u = V.Tela(W, H), k / N
    motivo(V, c, dom, 7.5, 8, 4.6 + .5 * math.sin(u * TAU), u * TAU)
    for i in range(3):
        a = u * TAU + i * TAU / 3
        c.disco(7.5 + math.cos(a) * 6.5, 8 + math.sin(a) * 6.5, .7, V.T2)
    return c


def caco(V, k):
    """estilhaço cinza da magia desfeita"""
    W, H = PECA
    c = V.Tela(W, H)
    V.cristal(c, 7.5, 14, 11 - (k % 3) * 2, 3.2 - (k % 2), (k - 2.5) * .45)
    V.cristal(c, 3 + k % 3, 9, 4, 1.4, k * 1.1)
    return c


def folha(V, dom):
    """atlas 144 x 184: fios (0,0), pés (0,48), labaredas (0,64), braço e moldura (0,128), peças (0,152), cacos (0,168);
    seis quadros cada. conj_aura.py conhece estes lugares"""
    from PIL import Image
    pal = paletas(V)[dom]
    y_br = FIO[1] + PE[1] + ALTO[1]
    S = Image.new("RGBA", (ALTO[0] * N, y_br + BRACO[1] + PECA[1] * 2))
    S.paste(moldura(V).rgba(pal), (BRACO[0] * N, y_br))
    for k in range(N):
        for f, tam, y in ((fio, FIO, 0), (pe, PE, FIO[1]), (alto, ALTO, FIO[1] + PE[1]), (braco, BRACO, y_br), (peca, PECA, y_br + BRACO[1])):
            S.paste(f(V, dom, k).rgba(pal), (k * tam[0], y))
        S.paste(caco(V, k).rgba(V.h(CINZA)), (k * PECA[0], y_br + BRACO[1] + PECA[1]))
    return S
