"""Samurai da Lua, corte feminino: quimono de guerra azul-noite de ombros à mostra com fenda, obi de placas prateadas com
laço grande na frente e atrás, UMA ombreira (ombro direito), coroa com as fases da lua e grevas de prata."""
import math
from kit import *

NOITE, NOITE2, NOITE3, BRILHO = "1b234a", "121833", "0b0f24", "2b3870"
PRATA, PRATA2, LUA, DEBRUM = "868d99", "555b68", "c3c9d2", "6a769c"


def renda(cor, semente=0, aberta=False):
    """tule com poucos furos: a pele é de cada skin e não se pinta"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f in ("up", "down"): return tom(c, -.1)
        a, b = (u + semente) % 6, (v + (u + semente) // 6 * 3) % 6
        if (a, b) == (2, 2): return tom(c, .32)
        if (a, b) in ((2, 1), (1, 2), (3, 2), (2, 3)): return tom(c, .18)
        if (a, b) == (5, 5): return None
        if aberta and (u + v) % 2 and v % 3 != 0: return None
        return tom(c, -.1) if (u + v) % 2 else c
    return t


def seda(sem=0, topo=None, base=NOITE):
    """seda pesada: dobras diagonais largas"""
    c, l, e, p = map(hexc, (base, BRILHO, NOITE2, NOITE3))
    def t(f, u, v, W, H):
        if f == "up": return tom(c, .05)
        if f == "down": return p
        g = v if topo is None else (13 - topo) * PPU + v
        k = (u + g // 3 + sem) % 8
        col = l if k == 1 else c if k in (0, 2, 3, 4) else e if k in (5, 7) else p
        return tom(col, -.25) if v == H - 1 else col
    return t


# a saia: panos inclinados e lisos, com o contorno recortado na própria pintura
TOPO = 12.6


def queda(y): return (TOPO - y) / (TOPO - .25)


def dobra(q):
    """dobras largas: q é a coordenada atravessada ao caimento"""
    c, l, e, p = map(hexc, (NOITE, BRILHO, NOITE2, NOITE3))
    k = int(q * PPU + 200) % 13
    return l if k in (0, 1) else c if k in (2, 3, 4, 5) else e if k in (6, 7, 11, 12) else p if k in (8, 9) else c


def pano_frente(x0, x1):
    """aba da esquerda: cai lisa até o chão; a borda da fenda tem debrum e um segundo debrum cruza em diagonal"""
    d = hexc(DEBRUM)
    def t(f, u, v, W, H):
        if f not in ("north", "south"): return None
        x = x1 - (u + .5) / PPU if f == "north" else x0 + (u + .5) / PPU
        y = TOPO - (v + .5) / PPU
        k = queda(y)
        abre, fora = -1.3 + 2.6 * k, 4.9 + 2.5 * k
        if not abre <= x <= fora or y < .25: return None
        if f == "south": return hexc(NOITE3)
        if x < abre + .55: return tom(d, .3)
        if x < abre + 1.0: return d
        cruz = x - (abre + .6 + 5.0 * k)                 # a volta do quimono, do alto à barra
        if 0 <= cruz < .5: return d
        if -.5 <= cruz < 0: return hexc(NOITE3)
        if y < .9: return tom(d, -.25)
        return dobra(x - 3.4 * k)
    return t


def pano_costas(x0, x1):
    def t(f, u, v, W, H):
        if f not in ("north", "south"): return None
        x = x1 - (u + .5) / PPU if f == "north" else x0 + (u + .5) / PPU
        y = TOPO - (v + .5) / PPU
        h = 5.0 + 2.2 * queda(y)
        if abs(x) > h or y < .25: return None
        if y < .9: return tom(hexc(DEBRUM), -.25)
        return dobra(x * 5.0 / h + 1)
    return t


def pano_lado(z0, z1, zfrente):
    """flanco: `zfrente` = até onde vai para a frente no alto e embaixo"""
    def t(f, u, v, W, H):
        if f not in ("east", "west"): return None
        z = z0 + (u + .5) / PPU if f == "east" else z1 - (u + .5) / PPU
        y = TOPO - (v + .5) / H * (TOPO - .25)
        k = queda(y)
        fr = zfrente[0] + (zfrente[1] - zfrente[0]) * k
        if not fr <= z <= 3.1 + 1.6 * k: return None
        if z < fr + .5: return hexc(DEBRUM)
        if y < .9: return tom(hexc(DEBRUM), -.25)
        return dobra(z * 6 / (6 + 3 * k))
    return t


def parede(comp):
    """lado da cauda: cai em diagonal até o chão (chamar com c, não com par)"""
    def t(f, u, v, W, H):
        if f not in ("east", "west"): return None
        s = (W - u - .5 if f == "east" else u + .5) / PPU
        y = 9.6 - (v + .5) / PPU
        topo = 9.6 - 8.4 * ((s / comp) ** .85)
        if y > topo: return None
        if y > topo - .5 or y < .8: return hexc(DEBRUM)
        return dobra(s + y * .45)
    return t


def cauda_topo(m):
    """o pano de cima da cauda (v=0 é a ponta de trás)"""
    def t(f, u, v, W, H):
        if f not in ("up", "down"): return None
        x = -m + (u + .5) / PPU
        h = m - 2.4 * v / H
        if abs(x) > h: return None
        if v < 1: return hexc(DEBRUM)
        return dobra(x * 5.0 / h + 1)
    return t


def prata(h=PRATA, sem=9):
    return placa(h, semente=sem)


def lamina(cor=PRATA):
    """lâmina de prata: fio claro embaixo e cravos"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f == "down": return tom(c, -.45)
        if f == "up": return tom(c, .24) if u in (0, W - 1) or v in (0, H - 1) else tom(c, .04)
        if v == H - 1: return tom(hexc(LUA), .1)
        if v == H - 2 and H > 3: return tom(c, -.34)
        if u % 4 == 2: return tom(c, -.22)
        return tom(c, .14) if v == 0 else c
    return t


def cordoes(f, u, v, W, H):
    """placa do obi: grade de cordão prateado sobre aço escuro"""
    c = hexc(PRATA2)
    if f in ("up", "down"): return tom(c, .15 if f == "up" else -.4)
    if v in (0, H - 1): return tom(hexc(LUA), 0)
    if v in (1, H - 2): return tom(c, -.42)
    m = abs(u - (W - 1) / 2)
    if f in ("north", "south") and m < 4.5:
        if m < 1: return hexc(LUA) if v % 2 else tom(c, -.2)
        return hexc(PRATA) if (v + int(m)) % 3 == 0 else hexc("3f4452")
    return tom(c, -.3) if u % 5 == 0 else tom(c, .12) if u % 5 == 1 else c


def disco(fase, x0=0):
    """fase da lua numa placa vazada: 'cheia', 'esq' e 'dir' (a metade acesa olha para o centro)"""
    def t(f, u, v, W, H):
        if f not in ("north", "south"): return None
        x = (u + .5) / W * 2 - 1
        y = (v + .5) / H * 2 - 1
        if f == "south": x = -x
        r = x * x + y * y
        if r > 1.08: return None
        if r > .62: return hexc("141a30")
        aceso = fase == "cheia" or (fase == "esq" and x < .05) or (fase == "dir" and x > -.05)
        return (hexc("eef1f6") if y < 0 else hexc(LUA)) if aceso else hexc("141a30")
    return t


def crescente(abre):
    """lua em foice; abre = +1 com as pontas para a direita da textura vista de frente"""
    def t(f, u, v, W, H):
        if f not in ("north", "south"): return None
        def d(i, j):
            if not (0 <= i < W and 0 <= j < H): return False
            x, y = (i + .5) / W * 2 - 1, (j + .5) / H * 2 - 1
            if (f == "south") != (abre < 0): x = -x
            return x * x + y * y <= 1.1 and (x - .65) ** 2 + (y + .1) ** 2 > .72
        if not d(u, v): return None
        return hexc("e4e8ee") if not d(u, v - 1) else hexc(PRATA) if not d(u, v + 1) else hexc(LUA)
    return t


def descola(A):
    """afasta em .05 toda face que ficou no mesmo plano de outra do mesmo osso (senão pisca no jogo)"""
    for _ in range(12):
        mudou = False
        for i, a in enumerate(A.cubos):
            for b in A.cubos[i + 1:]:
                if a["osso"] != b["osso"] or a["giro"] or b["giro"]: continue
                for k in range(3):
                    if not all(min(a["ate"][j], b["ate"][j]) - max(a["de"][j], b["de"][j]) > .05 for j in range(3) if j != k): continue
                    for lado, s in (("de", -1), ("ate", 1)):
                        if abs(a[lado][k] - b[lado][k]) < .045: b[lado][k] = a[lado][k] + s * .05; mudou = True
        if not mudou: return


def monta(A):
    c, p = A.caixa, A.par

    # ---- elmo: diadema rente à testa, a lua cheia no meio e as fases menores dos lados
    c("elmo", "head", (-4.9, 31.3, -5.0), (4.9, 32.0, -4.75), prata(PRATA2, 3))
    p("elmo", "head", (-5.0, 31.33, -4.8), (-4.75, 31.97, .5), prata(PRATA2, 3))
    c("elmo", "head", (-1.5, 31.8, -5.3), (1.5, 34.8, -5.05), disco("cheia"))
    c("elmo", "head", (-3.45, 31.75, -5.2), (-1.45, 33.75, -4.95), disco("dir"))
    c("elmo", "head", (1.45, 31.75, -5.2), (3.45, 33.75, -4.95), disco("esq"))
    c("elmo", "head", (-4.95, 31.6, -5.15), (-3.45, 33.1, -4.9), crescente(-1))
    c("elmo", "head", (3.45, 31.6, -5.15), (4.95, 33.1, -4.9), crescente(1))
    c("elmo", "head", (-2.0, 30.2, 4.8), (2.0, 31.0, 5.2), prata(PRATA, 6))       # pente na nuca

    # ---- peito: ombros de tule, quimono cruzado abaixo dos ombros e gola dobrada
    c("peito", "body", (-4.32, 21.4, -2.32), (4.32, 24.3, 2.32), por(renda("2a3566", 2, True), up=renda("2a3566", 1, True)))
    c("peito", "body", (-4.45, 17.6, -2.55), (4.45, 21.9, 2.55), seda(1))
    # busto: as duas abas cruzadas do quimono, com debrum claro na borda de cima e na diagonal
    def aba(lado):
        def t(f, u, v, W, H):
            if f == "up": return tom(hexc(DEBRUM), .2)
            if f != "north": return seda(2)(f, u, v, W, H)
            d = u if lado < 0 else W - 1 - u                       # distância do meio do peito
            k = d - (H - 1 - v) * (1.0 if lado < 0 else .85)       # o V do decote
            if k < -.6: return renda("2a3566", 6, True)(f, u, v, W, H)
            if k < .5: return hexc(LUA)
            if k < 1.6: return hexc(DEBRUM)
            if v == 0: return tom(hexc(DEBRUM), .1)
            return seda(3 if lado < 0 else 0)(f, u, v, W, H)
        return t
    c("peito", "body", (-4.25, 18.7, -3.55), (-.05, 22.1, -2.45), aba(-1))
    c("peito", "body", (.05, 18.7, -3.45), (4.25, 22.15, -2.4), aba(1))
    # dobra caída da gola, na frente e nas costas
    c("peito", "body", (-4.6, 20.9, 2.4), (4.6, 22.2, 3.0), por(seda(4), up=liso(DEBRUM), south=franja(seda(4), DEBRUM)))

    # ---- obi: placas de prata em faixas, com frisos
    c("peito", "body", (-4.6, 13.3, -3.05), (4.6, 18.3, 3.0), cordoes)
    c("peito", "body", (-4.75, 17.75, -3.2), (4.75, 18.55, 3.15), lamina(PRATA))
    c("peito", "body", (-4.8, 15.45, -3.3), (4.8, 16.05, 3.25), prata(PRATA2, 1))
    c("peito", "body", (-4.85, 12.6, -3.35), (4.85, 13.6, 3.3), lamina(PRATA))
    # laço: duas alças inclinadas, nó pequeno e duas pontas caindo
    alca = ["    aaaaa ", "  aabbbbba", "aabbdddbba", "abbdddddba", "aabbdddbba", "  aabbbbba", "    aaaaa "]
    def volta(lado):
        def t(f, u, v, W, H):
            if f in ("up", "down", "east", "west"): return None
            d = u if (lado < 0) == (f == "north") else W - 1 - u          # distância do nó
            ch = alca[min(v * len(alca) // H, 6)][min(d * 10 // W, 9)]
            return None if ch == " " else hexc({"a": "1d2233", "b": "eef1f6", "d": "596172"}[ch])
        return t
    ponta = desenho(["abba", "abba", "abba", "abba", "abba", "abba", "abba", "acca", "aaaa", "a  a"], {"a": "1d2233", "b": "d5dae2", "c": "9aa1ad"})
    for zf, zn, s in ((-4.35, -4.8, -1), (3.55, 3.5, 1)):
        for lado in (-1, 1):
            a, b = sorted((lado * .7, lado * 5.0))
            c("peito", "body", (a, 13.0, zf), (b, 16.4, zf + .4 + .05 * (lado > 0)), volta(lado), [0, 0, 16 * lado], [lado * .8, 14.7, zf])
            a, b = sorted((lado * .15, lado * 1.95))
            zc = zf - .05 if s < 0 else zf + .1
            c("peito", "body", (a, 8.8, zc + .04 * (lado > 0)), (b, 14.0, zc + .35 + .04 * (lado > 0)), ponta, [0, 0, 13 * lado], [lado * .5, 14.0, zc])
        c("peito", "body", (-1.0, 13.6, zn), (1.0, 15.7, zn + 1.25), por(lamina(LUA), north=desenho(["aaaa", "abba", "abba", "aaaa"], {"a": "1d2233", "b": "e8ebf0"})))

    # ---- mangas justas: ombro de tule e a seda colada ao braço
    def manga(f, u, v, W, H):
        if f == "up": return tom(hexc(DEBRUM), .1)
        if f == "down": return hexc(NOITE3)
        if v == 0: return tom(hexc(DEBRUM), .2)
        if v >= H - 2: return hexc(DEBRUM) if v == H - 2 else hexc(NOITE3)
        if u in (0, W - 1): return hexc(NOITE2)
        k = (u + v // 4) % 7
        return hexc(BRILHO) if k == 1 else hexc(NOITE2) if k in (4, 5) else hexc(NOITE)
    p("peito", "rightArm", (-8.35, 21.6, -2.33), (-3.7, 24.3, 2.33), renda("2a3566", 4, True))
    p("peito", "rightArm", (-8.35, 12.8, -2.35), (-3.7, 21.6, 2.35), manga)

    # ---- a ombreira, só no ombro direito: capelo e lâminas que descem abrindo
    c("peito", "rightArm", (-9.3, 24.5, -2.7), (-5.0, 25.7, 2.7), lamina(PRATA), [0, 0, 8], [-5, 24.5, 0])
    for i in range(4):
        y = 23.2 - i * 1.25
        c("peito", "rightArm", (-9.9 - i * .28, y, -3.15 - (i % 2) * .2), (-5.2 - i * .3, y + 1.7, 3.15 + (i % 2) * .2),
          lamina((PRATA, "9aa1ad")[i % 2]), [0, 0, 16], [-7.5, y + 1.7, 0])
    c("peito", "rightArm", (-8.6, 22.6, -3.55), (-6.0, 25.0, -3.2), disco("cheia"))

    # ---- calça: meia de tule, coxote de prata na perna da fenda, cintura e abas
    p("calca", "rightLeg", (-4.22, .4, -2.3), (.16, 12.3, 2.3), renda("3a3848", 3, True))
    c("calca", "rightLeg", (-4.4, 8.2, -2.6), (-.5, 10.6, 2.5), lamina(PRATA))
    c("calca", "rightLeg", (-4.5, 9.9, -2.7), (-.4, 10.8, 2.6), prata(LUA, 4))
    c("calca", "rightLeg", (-3.4, 7.4, -2.95), (-1.3, 10.0, -2.55), lamina("9aa1ad"))
    c("calca", "body", (-4.7, 11.2, -2.8), (4.7, 12.9, 2.8), seda(2, 12.9))
    plissado = lambda f, u, v, W, H: (None if f == "down" else tom(hexc(PRATA), .2) if f == "up" else
                                      hexc(LUA) if v == H - 1 else tom(hexc(PRATA), (-.34, .16, 0, -.12)[u % 4]))
    for s in (-1, 1):
        a, b = sorted((s * 4.3, s * 5.6))
        c("calca", "saia_r" if s < 0 else "saia_l", (a, 10.6, -3.5), (b, 12.8, 3.6), plissado)
    # a aba lisa da esquerda, o flanco e as costas
    comp = (TOPO - .2) / math.cos(math.radians(6))
    c("calca", "saia_l", (-2.0, TOPO - comp, -3.2), (7.8, TOPO, -2.9), pano_frente(-2.0, 7.8), [-6, 0, 0], [0, TOPO, -3.2])
    for osso, x0, x1 in (("saia_r", -7.4, -.02), ("saia_l", .02, 7.4)):
        c("calca", osso, (x0, TOPO - comp, 2.9), (x1, TOPO, 3.2), pano_costas(x0, x1), [7, 0, 0], [0, TOPO, 3.2])
    ang = math.degrees(math.atan(2.4 / (TOPO - .25)))
    lc = (TOPO - .25) / math.cos(math.radians(ang)) - .05
    c("calca", "saia_l", (4.65, TOPO - lc, -4.5), (5.0, TOPO, 4.8), pano_lado(-4.5, 4.8, (-3.15, -4.4)), [0, 0, ang], [5.0, TOPO, 0])
    c("calca", "saia_r", (-5.0, TOPO - lc, -1.0), (-4.65, TOPO, 4.8), pano_lado(-1.0, 4.8, (.9, -.8)), [0, 0, -ang], [-5.0, TOPO, 0])
    # ---- cauda curta: um pano em diagonal e os lados
    y1, z0, y0, z1 = 9.4, 3.3, .9, 8.7
    lt = math.hypot(y1 - y0, z1 - z0)
    c("calca", "cauda", (-6.8, y1 - .3, z0), (6.8, y1, z0 + lt), cauda_topo(6.8), [-math.degrees(math.atan2(y1 - y0, z1 - z0)), 0, 0], [0, y1, z0])
    lp, g = math.hypot(2.2, 5.6), math.degrees(math.atan2(2.2, 5.6))
    c("calca", "cauda", (-4.9, .25, 3.0), (-4.55, 9.6, 3.0 + lp), parede(lp), [0, g, 0], [-4.7, .25, 3.0])
    c("calca", "cauda", (4.55, .25, 3.0), (4.9, 9.6, 3.0 + lp), parede(lp), [0, -g, 0], [4.7, .25, 3.0])

    # ---- grevas de prata: sapato em degraus, canela em tubo, duas faixas e a joelheira alta
    greva = por(prata(PRATA, 4), north=desenho(["abccbbda", "abccbbda", "abccbbda", "abccbbda", "abcbbdda"], {"a": "3f4452", "b": PRATA, "c": LUA, "d": PRATA2}))
    p("bota", "rightLeg", (-4.35, 1.6, -2.6), (-.45, 6.6, 2.55), greva)
    p("bota", "rightLeg", (-4.5, 3.8, -2.8), (-.35, 6.0, 2.7), por(prata(PRATA2, 2), north=lamina(PRATA)))
    p("bota", "rightLeg", (-3.35, 5.4, -3.15), (-1.35, 7.8, -2.55), lamina(PRATA))         # joelheira
    p("bota", "rightLeg", (-4.45, 6.2, -2.75), (-.4, 6.85, 2.65), prata(LUA, 8))
    p("bota", "rightLeg", (-4.55, 1.5, -3.0), (-.3, 2.2, 2.7), prata(LUA, 1))
    p("bota", "rightLeg", (-4.4, 0, -3.3), (-.4, 1.6, 2.75), prata(PRATA, 11))
    p("bota", "rightLeg", (-4.0, 1.55, -3.7), (-.8, 2.5, -2.9), lamina(PRATA))
    p("bota", "rightLeg", (-4.2, .02, -4.5), (-.6, 1.0, -3.2), lamina(PRATA))
    descola(A)
