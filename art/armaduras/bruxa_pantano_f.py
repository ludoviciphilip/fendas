"""Bruxa do Pântano, visual 1, corte feminino: chapéu enorme e torto com velas na aba, corpete verde-musgo, renda preta
rasgada, frascos e ervas no cinto e saia rodada em babados de musgo e renda.

Os ajudantes daqui servem aos outros cortes e visuais:
- `solto` gira uma caixa por uma matriz (chapéu torto, aba, penas);
- `cone` faz a saia de panos inclinados, com o contorno e as camadas recortados na pintura (sem anéis de tijolo)."""
import math
from kit import *
from kit import _rot
from sol_morto_f import descola

PRETO, PRETO2, CARVAO = "1c191d", "100e12", "2d2830"
MUSGO, MUSGO2, MUSGO3, MUSGOC = "526231", "3c4a24", "1f2815", "728545"
PODRE, PODRE2 = "46264c", "2c1833"
CORDA, LATAO, ERVA, ERVA2 = "5e4128", "9a7a3a", "8c7a35", "5f5524"
CERA, CERA2 = "d9c69c", "a8906a"


# ---------------------------------------------------------------- ajudantes de forma
def euler(M):
    """giro da caixa (convenção do kit) que dá a matriz M"""
    return [round(-math.degrees(math.atan2(M[2, 1], M[2, 2])), 2), round(-math.degrees(math.asin(max(-1, min(1, -M[2, 0])))), 2),
            round(math.degrees(math.atan2(M[1, 0], M[0, 0])), 2)]


def solto(A, peca, osso, de, ate, tinta, M, piv):
    A.caixa(peca, osso, de, ate, tinta, euler(M), list(piv))


def vara(A, peca, osso, a, b, ex, ez, tinta, M=None, piv=(0, 0, 0), sobra=0):
    """caixa de a até b (dentro do sistema M em torno de piv), com secção ex x ez"""
    a, b, piv = np.array(a, float), np.array(b, float), np.array(piv, float)
    if M is None: M = np.eye(3)
    d = b - a; L = float(np.linalg.norm(d)); n = d / L
    # leva o eixo y ao eixo do segmento
    rz = math.degrees(math.asin(max(-1, min(1, -n[0])))); rx = math.degrees(math.atan2(n[2], n[1]))
    R = M @ _rot(rx, 0, 0) @ _rot(0, 0, rz)
    m = piv + M @ ((a + b) / 2 - piv)
    A.caixa(peca, osso, (m[0] - ex / 2, m[1] - L / 2 - sobra, m[2] - ez / 2), (m[0] + ex / 2, m[1] + L / 2 + sobra, m[2] + ez / 2), tinta,
            euler(R), [float(q) for q in m])


def cone(A, peca, topo, base, tinta, y1, y0, dz=0., so=("f", "t", "s")):
    """saia em quatro panos inclinados. topo/base = (meia-largura x, z da frente, z de trás); tinta(lado, s, y, meia) devolve cor ou
    None, com lado 'f' frente, 't' trás, 's' flanco; s = x (frente/trás) ou z (flanco); meia = meia-largura do pano nessa altura"""
    (x1, f1, t1), (x0, f0, t0) = topo, base
    alt = y1 - y0

    def meias(y):
        k = (y1 - y) / alt
        return x1 + (x0 - x1) * k, f1 + (f0 - f1) * k, t1 + (t0 - t1) * k

    for lado, z1, z0, s in (("f", -f1, -f0, -1), ("t", t1, t0, 1)):
        if lado not in so: continue
        comp = math.hypot(alt, z0 - z1); g = math.degrees(math.atan2(z0 - z1, alt))
        for osso, a, b in (("saia_r", -x0, .25), ("saia_l", -.25, x0)):
            def t(f, u, v, W, H, a=a, b=b, lado=lado, osso=osso, s=s):
                if f not in ("north", "south"): return None
                x = b - (u + .5) / W * (b - a) if f == "north" else a + (u + .5) / W * (b - a)
                y = y1 - (v + .5) / H * alt
                m = meias(y)[0]
                if abs(x) > m + .15: return None
                q = tinta(lado, x, y, m)
                if q is None or (f == "north") == (lado == "f"): return q
                return tom(q[0] if len(q) == 2 else q, -.45)          # avesso
            e = .05 if osso == "saia_l" else 0
            zz = z1 + s * (dz + e)
            A.caixa(peca, osso, (a, y1 - comp, min(zz, zz + .3 * s)), (b, y1, max(zz, zz + .3 * s)), t, [round(g, 2), 0, 0], [0, y1, zz])
    if "s" not in so: return
    for osso, s in (("saia_r", -1), ("saia_l", 1)):
        xt = x1 + dz; comp = math.hypot(alt, x0 - x1); g = s * math.degrees(math.atan2(x0 - x1, alt))
        def t(f, u, v, W, H, s=s):
            if f not in ("east", "west"): return None
            z = -f0 + (u + .5) / W * (f0 + t0) if f == "west" else t0 - (u + .5) / W * (f0 + t0)
            y = y1 - (v + .5) / H * alt
            _, mf, mt = meias(y)
            if z < -mf - .15 or z > mt + .15: return None
            q = tinta("s", z, y, mf if z < 0 else mt)
            if q is None or (f == "west") == (s < 0): return q
            return tom(q[0] if len(q) == 2 else q, -.45)
        a, b = sorted((s * xt, s * (xt + .3)))
        A.caixa(peca, osso, (a, y1 - comp, -f0), (b, y1, t0), t, [0, 0, round(g, 2)], [s * xt, y1, 0])


# ---------------------------------------------------------------- ajudantes de pintura
def dente(s, sem, amp=1.4, passo=2):
    """recorte irregular de barra: valor fixo para cada faixinha de `passo` px"""
    k = int(math.floor((s + 40) * PPU / passo))
    return acaso("d", sem, k) * amp


def pregas(s, y, sem=0, larg=2.6, torto=.12):
    """posição dentro de uma prega que desce, de 0 a 1"""
    return ((s + torto * (12 - y) * (1 if s > 0 else -1) + sem) / larg) % 1


def musgo(s, y, sem=0):
    """babado de veludo musgo: três tons em prega, com raros toques podres"""
    k = pregas(s, y, sem, 2.4)
    return hexc(MUSGOC if k < .25 else MUSGO if k < .65 else MUSGO2 if k < .85 else MUSGO3)


def negro(s, y, sem=0, violeta=False):
    """cetim preto com renda: pregas fundas e flores apagadas"""
    k = pregas(s, y, sem + 1.1, 3.0, .18)
    c = hexc(CARVAO if k < .25 else PRETO if k < .7 else PRETO2)
    a, b = int((s + 40) * PPU) % 5, int(y * PPU) % 4
    if (a, b) in ((1, 1), (2, 2), (3, 1), (2, 0)): c = tom(c, .09)
    if violeta and acaso("p", sem, int((s + 40) * 1.5), int(y * 1.2)) > .9: c = hexc(PODRE2)
    return c


def renda(cor, sem=0, furos=True):
    """tule preto com flores e poucos furos"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f in ("up", "down"): return tom(c, -.1)
        a, b = (u + sem) % 6, (v + (u + sem) // 6 * 3) % 5
        if (a, b) == (2, 2): return tom(c, .24)
        if (a, b) in ((2, 1), (1, 2), (3, 2), (2, 3)): return tom(c, .13)
        if furos and (a, b) in ((5, 4), (5, 0)): return None
        return tom(c, -.15) if (u + v) % 2 else c
    return t


def veludo(cor, sem=0, dobra=5):
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f == "up": return tom(c, .14)
        if f == "down": return tom(c, -.4)
        k = (u + sem + (v // 4)) % dobra
        col = tom(c, .14) if k == 0 else tom(c, -.22) if k == dobra - 1 else c
        return tom(col, -.35) if v == H - 1 and H > 2 else col
    return t


def farrapo(base, fundo=3, sem=0):
    return rasgado(base, fundo, sem, 1)


# ---- velas: a chama é um miolo claro dentro de um contorno escuro
def cera(f, u, v, W, H):
    c = hexc(CERA)
    if f == "up": return tom(c, .25)
    if v == 0: return tom(c, .25)
    if u == W - 1 or v >= H - 1: return hexc(CERA2)
    return c


def chama(f, u, v, W, H):
    if f in ("up", "down"): return None
    l = ["  k ", " kok", "kooy", "koYy", " kk "][min(v * 5 // H, 4)]
    ch = l[min(u * len(l) // W, len(l) - 1)]
    if ch == " ": return None
    if ch == "k": return hexc("4a1d08")
    return (hexc({"o": "ff9d1e", "y": "ffc43a", "Y": "fff3a8"}[ch]), True)


def vela(A, x, y, z, h, M=None, piv=(0, 0, 0), e=1.0, peca="elmo", osso="head"):
    M = np.eye(3) if M is None else M; piv = np.array(piv, float)
    b = piv + M @ (np.array([x, y, z], float) - piv)                    # a vela fica em pé no ponto em que a aba está
    A.caixa(peca, osso, (b[0] - e / 2, b[1] - .3, b[2] - e / 2), (b[0] + e / 2, b[1] + h, b[2] + e / 2), cera)
    A.caixa(peca, osso, (b[0] - .7, b[1] + h - .05, b[2] - .12), (b[0] + .7, b[1] + h + 1.7, b[2] + .12), chama)


# ---- frascos: vidro claro em volta, líquido escuro com um brilho miúdo, rolha
def frasco(liq, sem=0):
    l = hexc(liq)
    def t(f, u, v, W, H):
        if f == "up": return hexc("8fb4b8")
        if f == "down": return tom(l, -.4)
        if v == 0: return hexc("a9cfd2")
        if u in (0, W - 1) or v == H - 1: return hexc("46646b")
        if v == 1: return tom(l, .25)
        if u == 1 and v == 2: return (tom(l, .55), True)
        return tom(l, -.25) if v >= H - 2 else l
    return t


def rolha(f, u, v, W, H):
    return tom(hexc(CORDA), .2 if f == "up" or v == 0 else -.1)


def pendura(A, peca, osso, x, y, z, larg, alt, liq, fio=1.2):
    """frasco pendurado: fio, rolha, gargalo e bojo"""
    A.caixa(peca, osso, (x - .2, y, z + .15), (x + .2, y + fio, z + .5), liso(CORDA, False))
    A.caixa(peca, osso, (x - .45, y - .7, z + .05), (x + .45, y + .05, z + .75), rolha)
    A.caixa(peca, osso, (x - larg / 2, y - .7 - alt, z), (x + larg / 2, y - .65, z + .85), frasco(liq))


def maco(f, u, v, W, H):
    """maço de ervas secas de ponta-cabeça: hastes que se abrem para baixo"""
    if f in ("up", "down"): return hexc(ERVA2)
    meio = (W - 1) / 2
    if v < 2: return hexc(ERVA2)
    if v == 2: return hexc(CORDA)
    abre = .6 + (v - 2) * .45
    if abs(u - meio) > abre + .4: return None
    if acaso("e", u, v // 2) > .72 and v > H * .4: return None
    return hexc(ERVA if (u + v // 3) % 2 else ERVA2)


# ---------------------------------------------------------------- chapéu 1
def aba(A, M, piv, raios, cor, cor2, y=30.0, gr=.9, sem=0):
    """aba em gomos girados: cada um com um comprimento, a ponta de fora roída"""
    n = len(raios); meia = math.tan(math.pi / n) * max(raios) + .2
    c, c2 = hexc(cor), hexc(cor2)
    for i, r in enumerate(raios):
        w = math.tan(math.pi / n) * r + .25
        def t(f, u, v, W, H, i=i):
            if f in ("up", "down"):
                z = v / H if f == "up" else 1 - v / H                        # 1 = ponta de fora (-z) em 'up'
                x = (u + .5) / W * 2 - 1
                fora = 1 - z if f == "up" else 1 - z
                if fora > 1 - .11 * acaso("a", sem, i, u // 2) - .12 * x * x: return None
                base = c2 if fora > .72 else c
                if int(fora * 9) % 4 == 3: base = tom(base, -.2)
                return tom(base, .07 if f == "up" else -.35)
            if f == "north": return None if acaso("b", sem, i, u // 2) > .7 and v == H - 1 else tom(c2, -.1 if v else .15)
            return tom(c, -.3)
        giro = _rot(0, i * 360 / n, 0)
        d = .06 * (i % 3)
        solto(A, "elmo", "head", (-w, y + d, -r), (w, y + gr + d, -3.6), t, M @ giro, piv)


def feltro(cor, sem=0, faixa=None, manchas=True):
    """feltro do chapéu: vinco escuro embaixo de cada gomo, manchas largas"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f == "up": return tom(c, .1)
        if f == "down": return tom(c, -.45)
        col = tom(c, .12) if v == 0 else c
        if acaso("f", sem, f, u // 3, v // 2) > .76: col = tom(col, .08)
        elif manchas and acaso("g", sem, f, u // 3, v // 2) > .9: col = hexc(PODRE2)
        if v == H - 1: col = tom(c, -.45)
        if u in (0, W - 1): col = tom(col, -.28)
        if faixa and f != "up" and H - 6 <= v < H - 2: col = tom(hexc(faixa), .12 if v == H - 6 else 0 if (u + v) % 5 else -.25)
        return col
    return t


def chapeu_velas(A):
    piv = (0, 30.5, 0); M = _rot(-5, 0, 7)           # tombado para trás, mais baixo do lado esquerdo
    aba(A, M, piv, [10.4, 11.3, 10.0, 11.6, 10.3, 11.0, 9.8, 11.4, 10.6, 11.7, 10.2, 11.2], PRETO, CARVAO, y=30.1)
    # aro de dentro, mais grosso, por cima
    solto(A, "elmo", "head", (-7.0, 30.6, -7.0), (7.0, 31.5, 7.0), por(feltro(CARVAO, 9), up=lambda f, u, v, W, H:
          None if min(u, W - 1 - u) + min(v, H - 1 - v) < 6 else tom(hexc(CARVAO), .06 if (u + v) % 7 else -.2)), M, piv)
    # copa: gomos cada vez menores que sobem e dobram para o ombro esquerdo, com a ponta caindo
    pontos = [(0, 30.6, 0), (.1, 33.6, .1), (.5, 36.0, .4), (1.4, 38.4, .8), (2.8, 40.4, 1.1), (4.8, 41.6, 1.3), (6.8, 41.5, 1.4),
              (8.4, 40.0, 1.4), (9.0, 37.8, 1.3), (8.4, 35.9, 1.2)]
    largs = [10.4, 8.8, 7.3, 6.0, 4.9, 4.0, 3.1, 2.2, 1.3]
    for i, (a, b, w) in enumerate(zip(pontos, pontos[1:], largs)):
        cor = MUSGO3 if i == 0 else CARVAO if i % 2 else "262028"
        vara(A, "elmo", "head", a, b, w, w - .07 * (i % 2), feltro(cor, i, MUSGO if i == 0 else None), M, piv, sobra=.25 if w > 2 else .1)
    # velas
    for x, z, h in ((-8.4, -2.4, 2.5), (-6.4, -5.8, 3.6), (-9.6, 2.6, 1.6), (4.8, -7.4, 2.2), (6.8, -5.8, 1.9), (8.8, -3.6, 3.4), (3.6, 8.2, 2.4)):
        vela(A, x, 31.2, z, h, M, piv, 1.25)


# ---------------------------------------------------------------- corpete e braços
def corpete(f, u, v, W, H):
    """musgo com decote em V, barbatanas e renda preta subindo dos lados"""
    g = hexc(MUSGO)
    if f in ("up", "down"): return tom(hexc(PRETO), .1)
    m = abs(u - (W - 1) / 2)
    if f == "north":
        lim = 1.2 + (H - v) * .28                       # largura do painel verde: abre em cima
        if m < lim:
            c = tom(g, .14) if v < 4 else g if v < H * .65 else hexc(MUSGO2)
            if m > lim - 1: return tom(g, -.45)
            if m < 1 and v % 3 == 0 and v > 3: return hexc(LATAO)
            return tom(c, -.16) if int(m) % 3 == 2 else c
        if m < lim + 2 and (u + v) % 3: return hexc(CARVAO)
    elif f == "south":
        if m < 2.5: return hexc(CORDA) if (v + int(m)) % 3 == 0 else hexc(PRETO2)
        return veludo(MUSGO if m < 6 else MUSGO3, 1)(f, u, v, W, H)
    c = hexc(PRETO)
    return tom(c, .14) if u % 4 == 1 else tom(c, -.3) if u % 4 == 3 else c


def colo(f, u, v, W, H):
    """busto: verde no meio, renda preta por fora, decote escuro em V"""
    if f == "up": return tom(hexc(PRETO), .1)
    if f == "down": return hexc(PRETO2)
    if f != "north": return renda(PRETO, 1, False)(f, u, v, W, H)
    m = abs(u - (W - 1) / 2)
    v_abre = (H - 2 - v) * .7
    if m < v_abre: return None if (u % 3 == 1 and v % 3 == 1) else hexc("2b1f2a")
    if m < v_abre + 1: return hexc(MUSGOC)
    if m < 4.2 + (v > H - 3): return hexc(MUSGO if (u + v // 2) % 4 else MUSGO2)
    return renda(PRETO, 1, False)(f, u, v, W, H)


def cintura(A, y=12.5):
    """cinto de corda com argolas"""
    def t(f, u, v, W, H):
        if f in ("up", "down"): return hexc(CORDA)
        if v == 0: return tom(hexc(CORDA), .2)
        return hexc(LATAO) if u % 6 == 2 and v == 1 else tom(hexc(CORDA), -.3 if (u + v) % 4 == 0 else 0)
    A.caixa("peito", "body", (-4.75, y, -2.95), (4.75, y + 1.2, 2.95), t)


def mangas(A, sem=0):
    p = A.par
    p("peito", "rightArm", (-8.35, 18.4, -2.35), (-3.7, 24.3, 2.35), renda(PRETO, 4, False))
    # ombreira fofa: musgo com renda rasgada por cima
    p("peito", "rightArm", (-9.3, 21.8, -2.75), (-3.9, 24.85, 2.75), por(farrapo(veludo(MUSGO, 1), 3, 5 + sem), up=veludo(MUSGO, 2)))
    p("peito", "rightArm", (-9.55, 20.4, -3.0), (-5.6, 22.7, 3.0), farrapo(renda(PRETO, 2, False), 3, 8 + sem))
    # babado verde no cotovelo, em sino
    p("peito", "rightArm", (-8.9, 16.9, -2.8), (-3.72, 19.4, 2.8), farrapo(veludo(MUSGO, 3, 4), 3, 11 + sem))
    p("peito", "rightArm", (-8.65, 18.8, -2.55), (-3.75, 20.0, 2.55), farrapo(renda(PRETO, 3, False), 2, 14 + sem))
    # antebraço de renda podre, punho no pulso
    def ante(f, u, v, W, H):
        c = hexc(PRETO)
        if f in ("up", "down"): return c
        if acaso("an", sem, f, u // 2, v // 3) > .62: c = hexc(PODRE2)
        if (u + v // 2) % 4 == 0: c = tom(c, .14)
        if v >= H - 2: c = hexc(CARVAO)
        return c
    p("peito", "rightArm", (-8.3, 13.5, -2.3), (-3.72, 18.6, 2.3), ante)
    p("peito", "rightArm", (-8.5, 13.4, -2.5), (-3.75, 14.6, 2.5), farrapo(renda(PRETO, 6, False), 2, 17))


def busto(A, sem=0):
    c, p = A.caixa, A.par
    c("peito", "body", (-4.35, 19.6, -2.35), (4.35, 24.3, 2.35), renda(PRETO, 2, False))
    c("peito", "body", (-4.45, 13.4, -2.55), (4.45, 20.2, 2.55), corpete)
    c("peito", "body", (-4.5, 18.6, -3.4), (4.5, 22.4, -2.4), colo)
    # golas de renda que caem dos ombros até a cintura
    p("peito", "body", (-4.7, 19.4, -3.7), (-2.6, 24.6, -3.1), farrapo(renda(PRETO, 5, False), 3, 21 + sem), [0, 0, 14], [-3.6, 24.4, -3.4])
    p("peito", "body", (-4.9, 22.6, -2.9), (-2.4, 25.0, 2.9), por(veludo(MUSGO2, 1), north=farrapo(veludo(MUSGO, 1, 4), 2, 3)))
    c("peito", "body", (-4.55, 20.4, 2.5), (4.55, 24.45, 3.15), farrapo(renda(PRETO, 7, False), 3, 24 + sem))
    # gargantilha
    c("peito", "body", (-2.3, 23.9, -2.75), (2.3, 24.55, -2.3), liso(PRETO2))
    c("peito", "body", (-.55, 23.0, -3.6), (.55, 24.0, -3.3), por(liso(PRETO2), north=desenho(["kk", "pp"], {"k": CORDA, "p": PODRE})))
    cintura(A, 12.45)


def cinto_de_frascos(A, ossos=("saia_r", "saia_l")):
    """frascos e ervas sobre a saia, presos ao mesmo osso do pano para andarem com ele"""
    r, l = ossos
    pendura(A, "calca", r, -5.0, 11.4, -5.0, 2.6, 2.6, "9b3aa8", 1.4)
    pendura(A, "calca", r, -3.1, 10.0, -5.65, 2.4, 2.4, "6f9a2e", 2.4)
    pendura(A, "calca", l, 1.0, 11.5, -5.0, 2.4, 2.4, "7b3a9e", 1.3)
    pendura(A, "calca", l, 3.4, 9.6, -5.75, 2.9, 3.0, "a8306f", 2.8)
    A.caixa("calca", l, (5.0, 6.6, -5.7), (7.6, 12.4, -5.1), maco, [0, 0, 8], [5.9, 12.4, -5.4])


# ---------------------------------------------------------------- saia
def debrum(c, y, fim):
    """barra de um babado: fio claro e, embaixo dele, a sombra que separa da camada de baixo"""
    return hexc("0b0a0c") if y < fim + .5 else tom(c, .14) if y < fim + 1.0 else c


def vestido(lado, s, y, m):
    """camada de fundo: preto em cima, renda no meio e o babado de musgo na barra; na frente, o pano verde-escuro que aparece"""
    meio = lado == "f" and abs(s) < .8 + (12.9 - y) * .24
    renda_fim = 2.7 + .55 * math.sin(s * 1.25) - dente(s, 3, .9)
    if y < renda_fim:
        if y < .25 + dente(s, 5, 1.0): return None
        c = musgo(s, y, 2 if meio else 1)
        if y > renda_fim - .6: c = hexc(MUSGO3)
        return tom(c, -.35) if meio or y < .8 + dente(s, 5, 1.0) else c
    fim = 5.6 - dente(s, 7, 1.6)
    if y < fim + .5: return debrum(negro(s, y, 4, True), y, renda_fim)
    if meio:
        c = musgo(s, y, 6)
        return tom(c, -.5) if pregas(s, y, 0, 1.8) > .5 else tom(c, -.32)
    return negro(s, y, 0)


def sobressaia(lado, s, y, m):
    """anquinha preta da cintura, rasgada em pontas, aberta na frente"""
    q = abs(s) / max(1, m)
    fim = 10.2 - 2.6 * q - dente(s, 11, 1.8, 3)
    if lado == "s": fim = 7.4 - dente(s, 12, 2.0, 3)
    if lado == "t": fim = 7.2 - dente(s, 13, 2.2, 3)
    if y < fim: return None
    if lado == "f" and abs(s) < .6 + (12.9 - y) * .42: return None
    return debrum(negro(s, y, 8), y, fim)


def babado(lado, s, y, m):
    """o babado de musgo do meio, em diagonal: alto junto da abertura, baixo nos lados"""
    q = abs(s) / max(1, m)
    topo = 10.4 - 2.0 * q
    fim = 7.3 - 3.0 * q - dente(s, 15, 1.5, 3)
    if lado == "s": topo, fim = 8.4, 5.3 - dente(s, 16, 1.7, 3)
    if lado == "t": topo, fim = 9.8 - 3.0 * q, 7.2 - 3.0 * q - dente(s, 16, 1.5, 3)      # no alto ao meio, descendo para os lados
    if y > topo or y < fim: return None
    if lado == "f" and abs(s) < .9 + (12.9 - y) * .27: return None
    return debrum(musgo(s, y, 3), y, fim)


def anquinhas(A):
    """volume preto nos quadris, em duas voltas rasgadas"""
    for i, (x0, x1, y0, y1, z, g) in enumerate(((-7.2, -4.3, 9.6, 12.7, 3.9, -24), (-8.3, -5.4, 7.4, 10.4, 4.5, -30))):
        def t(f, u, v, W, H, i=i):
            if f == "down": return None
            s = (u + .5) / PPU - W / PPU / 2
            if f != "up" and v >= H - round(dente(s, 40 + i, 1.6) * PPU): return None
            return negro(s, y1 - (v + .5) / PPU, 3 + i) if f != "up" else hexc(CARVAO)
        A.par("calca", "saia_r", (x0 - .4, y0, -z), (x1, y1, z + .5), t, [0, 0, g], [x1, y1, 0])


def saia(A):
    anquinhas(A)
    cone(A, "calca", (4.75, 2.85, 2.85), (8.9, 5.6, 6.6), vestido, 12.9, .2)
    cone(A, "calca", (5.0, 3.15, 3.15), (9.25, 6.0, 7.0), babado, 12.9, .2)
    cone(A, "calca", (5.25, 3.45, 3.45), (9.6, 6.4, 7.4), sobressaia, 12.9, .2)


def pernas_e_botas(A):
    c, p = A.caixa, A.par
    p("calca", "rightLeg", (-4.25, .4, -2.32), (.16, 12.3, 2.32), renda(PRETO, 3, False))
    c("calca", "body", (-4.6, 11.4, -2.75), (4.6, 12.9, 2.75), veludo(PRETO, 2))
    laco = desenho(["abbbbbba", "bbcbbcbb", "bbbccbbb", "bbcbbcbb", "bbbccbbb", "abbbbbba"], {"a": CARVAO, "b": "2a1d17", "c": LATAO})
    bota = couro("2a1d17")
    p("bota", "rightLeg", (-4.45, .1, -2.6), (-.14, 6.6, 2.6), por(bota, north=laco))
    p("bota", "rightLeg", (-4.65, 5.8, -2.8), (-.18, 7.2, 2.8), farrapo(veludo(MUSGO2, 2, 3), 2, 31))
    p("bota", "rightLeg", (-4.55, 0, -3.3), (-.2, 1.6, 2.75), liso(PRETO2))
    p("bota", "rightLeg", (-3.5, .15, -3.9), (-1.2, 1.2, -3.2), couro("2a1d17"))


def monta(A):
    chapeu_velas(A)
    busto(A)
    mangas(A)
    pernas_e_botas(A)
    saia(A)
    cinto_de_frascos(A)
    descola(A)
