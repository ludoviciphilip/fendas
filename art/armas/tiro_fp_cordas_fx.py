"""O que sai da arma nas técnicas das cordas, PRESO aos ossos dela: vai no attachable (vale nas duas câmeras) como uma
geometria a mais, filha do osso que leva as caixas, com o relógio `v.tt_t` do gesto. Aqui moram o PREPARO e o DISPARO:
cada arma junta uma coisa diferente na ponta (asas de luz, linhas de força, roldana com fio, corda com engrenagem) e solta
um estalo de forma própria. O que voa e o que fica no ar está em addon/scripts/vfx_tiro_cordas.py. Chamado por tiro_fp_cordas."""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

h = lambda s: [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in s.split()]
LATAO = h("ffe7a0 eec25a c08a38 87601f")
COBRE = h("ffd0a8 f5a06a cf6c3c 98472a")
AMBAR = h("fff0b4 ffd05c ffa62a de6c16")
FERRO = h("b8bfc0 8b9294 666d71 474d52")
TEIXO = h("c99a5e a97c46 87602f 66461f")
COURO = h("d09a62 a8713f 7e4e2a 5a351c")
ASA = h("eaf8ff b4e2ff 74bcf6 4486d4")
FIO = h("e4fff4 9cf4d2 4cd4b2 249c88")
SOL = h("fff2b8 ffd35a ff9a24 e0551a")
CONTORNO = (42, 24, 10)
NOITE = (18, 28, 62)
T = 32
TAU = 2 * math.pi
# tempos (s) do clipe do gesto: preparo (junta na arma), quando a flecha está na corda e quando sai
CENAS = {
    "arco_curto": dict(firma=(.04, .68), haste=[(.28, .35), (.38, .45), (.48, .55)], solta=[.35, .45, .55], aro=6.5, resta=.09),
    "arco_longo": dict(firma=(.10, 1.0), haste=[(.20, 1.0)], solta=[1.0], aro=8.5, resta=.32),
    "arco_roldanas": dict(firma=(.04, .40), haste=[(.10, .40)], solta=[.40], aro=7.0, resta=.28),
    "besta_manivela": dict(firma=(.04, .40), haste=[], solta=[.40], aro=7.0, resta=.32),
}
NM, NS = 10, 7
ALTO = 3.5   # px acima do descanso da flecha


class Folha:
    def __init__(self, contorno=CONTORNO):
        self.im = Image.new("RGBA", (T, T))
        self.d = ImageDraw.Draw(self.im)
        self.contorno = contorno

    def linha(self, pts, cor, g=1):
        self.d.line([(round(x), round(y)) for x, y in pts], fill=(*cor, 255), width=g)

    def poli(self, pts, cor):
        self.d.polygon([(round(x), round(y)) for x, y in pts], fill=(*cor, 255))

    def losango(self, x, y, rx, ry, cor):
        self.poli([(x, y - ry), (x + rx, y), (x, y + ry), (x - rx, y)], cor)

    def borda(self):
        a = np.array(self.im)
        m = a[..., 3] > 0
        v = np.zeros_like(m)
        v[1:] |= m[:-1]
        v[:-1] |= m[1:]
        v[:, 1:] |= m[:, :-1]
        v[:, :-1] |= m[:, 1:]
        a[v & ~m] = (*self.contorno, 255)
        return Image.fromarray(a)


def polar(r, a, c=T / 2):
    return (c + math.cos(a) * r, c + math.sin(a) * r)


def engrenagem(f, r, giro, cor, n=8, dente=2.5, g=1, cheio=False, c=(16, 16)):
    pts = [(c[0] + math.cos(i * TAU / 24) * r, c[1] + math.sin(i * TAU / 24) * r) for i in range(25)]
    f.linha(pts, cor, g)
    for i in range(n):
        a = giro + i * TAU / n
        f.linha([(c[0] + math.cos(a) * r, c[1] + math.sin(a) * r), (c[0] + math.cos(a) * (r + dente), c[1] + math.sin(a) * (r + dente))], cor, 2)
        if cheio and not i % 2:
            f.linha([c, (c[0] + math.cos(a) * r, c[1] + math.sin(a) * r)], cor, 1)


# ------------------------------------------------------------------ arco curto: asas de andorinha
def asa(k):
    """asa direita (raiz na esquerda): 0-3 abrindo, 4 batendo para baixo, 5-6 aberta, 7-9 se desfazendo em penas"""
    f = Folha(NOITE)
    abre = (.35, .55, .8, 1.0, .9, 1.0, 1.0, 1.0, 1.05, 1.1)[k]
    baixa = 5 if k == 4 else 0
    solta = max(0, k - 6) / 3
    frente = lambda u: (2 + 27 * u * abre, 22 - 19 * math.sin(u * math.pi * .6) * abre + baixa * u)
    for i in range(7):
        u = .2 + i * .133
        x, y = frente(min(1, u))
        a = math.radians(104 - 88 * u * abre + (14 if k == 4 else 0))
        comp = (6 + 9 * u) * (1 - .45 * solta)
        x += 3 * solta * math.sin(i * 2.3)
        y += solta * (3 + 6 * u)
        p1 = (x + math.cos(a) * comp, y + math.sin(a) * comp)
        m = ((x + p1[0]) / 2, (y + p1[1]) / 2)
        nx, ny = -math.sin(a) * 2.2, math.cos(a) * 2.2
        f.poli([(x, y), (m[0] + nx, m[1] + ny), p1, (m[0] - nx, m[1] - ny)], ASA[3 if i % 2 else 2])
        f.linha([(x, y), m], ASA[1 if solta < .5 else 2])
    if solta < .5:
        cima = [frente(i / 10) for i in range(11)]
        f.poli(cima + [(x, y + 5 * (1 - i / 12) * abre) for i, (x, y) in reversed(list(enumerate(cima)))], ASA[2])
        f.linha(cima, ASA[1], 2)
        f.linha(cima[2:], ASA[0])
        f.linha(cima[:4], LATAO[1], 2)
        f.losango(*cima[-1], 2, 2, LATAO[0])
    return f.borda()


def penas_saem(k):
    """no disparo: um leque de três penas-flecha abre na ponta do arco"""
    t, f = k / (NS - 1), Folha(NOITE)
    for a, comp in ((-math.pi / 2, 1.0), (-math.pi / 2 - .9, .8), (-math.pi / 2 + .9, .8)):
        r0, r1 = 3 + 8 * t, 3 + 8 * t + (9 - 5 * t) * comp
        p0, p1 = polar(r0, a), polar(min(15, r1), a)
        m = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
        lg = 2.6 * (1 - t)
        f.poli([p0, (m[0] - math.sin(a) * lg, m[1] + math.cos(a) * lg), p1, (m[0] + math.sin(a) * lg, m[1] - math.cos(a) * lg)], ASA[1 if t < .5 else 2])
        f.linha([p0, p1], ASA[0 if t < .35 else 1])
    if k < 3:
        for a in (.35, math.pi - .35):
            f.linha([polar(3 + 2 * k, a), polar(9 + 3 * k, a)], LATAO[1])
    return f.borda()


def vento(k):
    """riscos finos do disparo, de baixo (a arma) para cima (para onde vai)"""
    t, f = k / (NS - 1), Folha(NOITE)
    for x, alto, d in ((16, 24, 0), (10, 15, 5), (22, 17, 3)):
        y0 = T - 1 - d - 18 * t ** .8
        y1 = y0 - alto * (1 - t * .75)
        if y1 < y0 - 1:
            f.linha([(x, y0), (x + (x - 16) * t, y1)], ASA[1 if t < .45 else 2])
    return f.borda()


# ------------------------------------------------------------------ arco longo: o prego
def sigilo(k):
    """na ponta: um losango de força que fecha e gira para o quadrado, com os quatro cravos entrando"""
    t, f = k / (NM - 1), Folha()
    r = 13.5 - 6.5 * t ** 1.4
    gira = (1 - t) ** 2 * 1.2 - math.pi / 2
    p = [polar(r, gira + i * math.pi / 2) for i in range(4)]
    for i in range(4):
        a, b = p[i], p[(i + 1) % 4]
        lerp = lambda u: (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
        f.linha([lerp(0), lerp(.28)], SOL[1], 2)
        f.linha([lerp(.72), lerp(1)], SOL[1], 2)
        if t > .45:
            f.linha([lerp(.4), lerp(.6)], LATAO[1])
        ang = gira + i * math.pi / 2
        u = (t * 2.5 + i / 4) % 1
        f.linha([polar(15.5 - 7 * u, ang), polar(12.5 - 7 * u, ang)], SOL[2])
    if k >= NM - 3:
        for i in range(4):
            a = i * math.pi / 2
            f.linha([polar(2, a), polar(5 + (k - NM + 3) * 2.5, a)], SOL[0])
    return f.borda()


def forca(k):
    """plano de lado: duas linhas retas correndo pela haste até a ponta (direita), com chevrons"""
    t, f = k / (NM - 1), Folha()
    for y, d in ((9, 0), (23, 5)):
        ini = 30 - 29 * min(1, .25 + t)
        f.linha([(ini, y), (30, y)], SOL[2])
        x = ((k * 5 + d) % 14) + ini
        while x < 29:
            f.linha([(x, y), (x + 4, y)], SOL[0], 2)
            f.linha([(x + 4, y), (x + 1, y + (3 if y < 16 else -3))], SOL[1])
            x += 14
    return f.borda()


def estouro_prego(k):
    """no disparo: o losango estoura para fora em quatro cantoneiras e uma cruz comprida"""
    t, f = k / (NS - 1), Folha()
    r = 6 + 9 * t ** .6
    for i in range(4):
        a = i * math.pi / 2 - math.pi / 2
        p = polar(r, a)
        for s in (-1, 1):
            q = polar(r * .8, a + s * .6)
            f.linha([p, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) if t > .5 else q], SOL[1 if t < .5 else 2], 2 if k < 2 else 1)
        d = a + math.pi / 4
        if t < .7:
            f.linha([polar(4 + 8 * t, d), polar(min(15.5, 11 + 8 * t), d)], LATAO[0 if t < .3 else 1])
    return f.borda()


def lanca(k):
    """o risco reto do disparo, comprido, que afina"""
    t, f = k / (NS - 1), Folha()
    y0 = T - 1 - 14 * t
    f.linha([(16, y0), (16, max(1, y0 - 30 * (1 - t * .6)))], SOL[0 if t < .3 else 1], 3 if k < 2 else 1)
    for x in (10, 22):
        if t < .7:
            f.linha([(x, y0 - 2), (x, y0 - 2 - 18 * (1 - t))], SOL[2])
    return f.borda()


# ------------------------------------------------------------------ arco de roldanas: a roda com o fio
def roda_fio(k):
    """a roldana de latão gira, o fio se enrola nela e quatro contas acendem uma a uma"""
    t, f = k / (NM - 1), Folha((10, 34, 30))
    r = 8
    engrenagem(f, r, 3.2 * t, LATAO[2 if t < .4 else 1], n=8, dente=2.5, g=1)
    for i in range(4):
        a = 3.2 * t + i * math.pi / 2
        f.linha([polar(3, a), polar(r - 1, a)], COBRE[2])
    volta = min(1.0, t * 1.15)
    pts = [polar(15 - 4.5 * i / 24, -math.pi / 2 + TAU * 1.35 * volta * i / 24) for i in range(25)]
    f.linha(pts, FIO[1])
    f.linha(pts[-6:], FIO[0])
    for i in range(4):
        if t >= (i + 1) * .22:
            f.losango(*polar(11.5, -math.pi / 2 + i * math.pi / 2), 2.5, 2.5, FIO[0])
    return f.borda()


def roda_solta(k):
    """no disparo: a roldana salta aberta e as quatro contas voam"""
    t, f = k / (NS - 1), Folha((10, 34, 30))
    if t < .85:
        engrenagem(f, 7 + 5 * t ** .6, 2 * t, LATAO[1 if t < .4 else 2], n=8, dente=2.5 * (1 - t), g=1)
    for i in range(4):
        a = -math.pi / 2 + i * math.pi / 2 + t * 1.5
        p = polar(9 + 5.5 * t, a)
        f.losango(*p, 2.6 * (1 - t * .7), 2.6 * (1 - t * .7), FIO[0 if t < .4 else 1])
        f.linha([polar(9 + 5.5 * t, a - .6 * (1 - t)), p], FIO[2])
    return f.borda()


def fio_chicote(k):
    """o fio chicoteia para a frente, trançado"""
    t, f = k / (NS - 1), Folha((10, 34, 30))
    y0 = T - 1 - 12 * t
    alto = 30 * (1 - t * .7)
    for s in (0, math.pi):
        pts = [(16 + math.sin(y * .45 + s - k * 1.4) * (2 + 3 * (y0 - y) / 30) * (1 - t * .5), y) for y in np.arange(max(1, y0 - alto), y0 + .1, 2)]
        if len(pts) > 1:
            f.linha(pts, FIO[0 if s == 0 and t < .4 else 1 if t < .6 else 2])
    return f.borda()


# ------------------------------------------------------------------ besta: o mecanismo de corda
def mecanismo(k):
    """duas engrenagens que engatam e giram (sobre a manivela)"""
    t, f = k / (NM - 1), Folha()
    liga = min(1.0, t * 2)
    engrenagem(f, 7 * (.6 + .4 * liga), 3 * t, LATAO[1 if t > .35 else 2], n=8, dente=3, cheio=True, c=(13, 18))
    engrenagem(f, 4, -5 * t, COBRE[1 if t > .35 else 2], n=6, dente=2.5, c=(24, 8))
    if t > .5:
        f.losango(13, 18, 2.5, 2.5, AMBAR[0])
    for i in range(3):
        a = 5 * t + i * TAU / 3
        f.linha([polar(12, a), polar(14.5, a + .25)], AMBAR[1])
    return f.borda()


def corda_acende(k):
    """a corda acende das pontas para o meio, em zigue-zague de luz (plano de frente, largo e baixo)"""
    t, f = k / (NM - 1), Folha()
    ate = min(1.0, t * 1.4) * 15
    for lado in (-1, 1):
        x0 = 16 + lado * 15
        pts = [(x0 - lado * x, 16 + (2.5 if (int(x) // 3 + k) % 2 else -2.5) * (1 - x / 18)) for x in np.arange(0, ate + .1, 3)]
        if len(pts) > 1:
            f.linha(pts, AMBAR[1])
            f.losango(*pts[-1], 2, 3, AMBAR[0])
        f.losango(x0, 16, 1.5, 3, COBRE[1])
    return f.borda()


def trava(k):
    """no cravar: o aro do mecanismo bate e se abre, com fagulhas de latão"""
    t, f = k / (NS - 1), Folha()
    engrenagem(f, 5 + 7 * t ** .6, 1.4 * t, LATAO[0 if k < 1 else 1 if t < .5 else 2], n=10, dente=2.5 * (1 - t) + .5, g=2 if k < 2 else 1)
    for i in range(6):
        a = i * math.pi / 3 + .5
        f.linha([polar(6 + 8 * t, a), polar(min(15.5, 9 + 9 * t), a)], AMBAR[1 if t < .5 else 2])
    return f.borda()


def haste(tipo):
    """a flecha de lado: ponta à direita, penas à esquerda"""
    f = Folha()
    f.linha([(3, 16), (25, 16)], TEIXO[1], 2)
    f.poli([(31, 16), (23, 11), (25, 16), (23, 21)], {"arco_curto": ASA[1], "arco_longo": FERRO[1], "arco_roldanas": LATAO[1]}[tipo])
    f.linha([(25, 16), (29, 16)], {"arco_curto": ASA[0], "arco_longo": SOL[0], "arco_roldanas": LATAO[0]}[tipo])
    for s in (-1, 1):
        f.poli([(1, 16 + s), (4, 16 + s * 6), (10, 16 + s * 6), (8, 16 + s)], ASA[2] if tipo == "arco_curto" else COURO[1])
    if tipo == "arco_roldanas":
        f.linha([(x, 16 + math.sin(x * .6) * 3) for x in range(6, 24, 2)], FIO[1])
    else:
        f.linha([(22, 14), (22, 18)], LATAO[1])
    return f.borda()


class Atlas:
    def __init__(self):
        self.f, self.acende = [], []

    def poe(self, img, acende=True):
        self.f.append(img)
        self.acende.append(acende)
        return len(self.f) - 1

    def uv(self, i, inverte=False, espelha=False):
        u, v = i % 8 * T, i // 8 * T
        if inverte:
            return {"uv": [u + T, v + T], "uv_size": [-T, -T]}
        if espelha:
            return {"uv": [u + T, v], "uv_size": [-T, T]}
        return {"uv": [u, v], "uv_size": [T, T]}

    def imagens(self):
        A = Image.new("RGBA", (8 * T, T * math.ceil(len(self.f) / 8)))
        mer = np.zeros((A.height, A.width, 3), np.uint8)
        mer[..., 2] = 160
        for i, q in enumerate(self.f):
            x, y = i % 8 * T, i // 8 * T
            A.paste(q, (x, y))
            if self.acende[i]:   # o claro acende forte, o meio-tom pouco, o contorno nada (base + brilho)
                a = np.array(q).astype(float)
                lum = a[..., 0] * .3 + a[..., 1] * .6 + a[..., 2] * .1
                mer[y:y + T, x:x + T, 1] = np.where(a[..., 3] == 0, 0, np.where(lum > 165, 235, np.where(lum > 95, 130, 0))).astype(np.uint8)
        return A, Image.fromarray(mer)


def liga_janela(t, ini, fim):
    return f"(({t} >= {ini} && {t} < {fim}) ? 1.0 : 0.0)"


def quando(janelas, t="v.tt_t"):
    return "((" + " + ".join(liga_janela(t, round(a, 3), round(b, 3)) for a, b in janelas) + ") > 0.5 ? 1.0 : 0.0)"


MIRA = Path(__file__).with_name("tiro_fp_cordas_mira.json")   # feito por medição (giro que aponta a flecha no disparo)


def giro(chaves, t="v.tt_t"):
    """[[tempo, [x, y, z]], ...] -> três expressões de Molang com interpolação linear"""
    eixos = []
    for i in range(3):
        e = str(chaves[-1][1][i])
        for (t0, a), (t1, b) in reversed(list(zip(chaves, chaves[1:]))):
            e = f"({t} < {t1} ? {a[i]} + ({b[i] - a[i]:.1f}) * ({t} - {t0}) / {t1 - t0:.3f} : {e})"
        eixos.append(e)
    return eixos


def apontar(G, nome, d):
    """a flecha aponta para onde a técnica atira: em 1ª soma ao gesto, em 3ª (para todos verem) vai numa animação própria"""
    if not MIRA.exists() or nome not in json.loads(MIRA.read_text()):
        return
    chaves = json.loads(MIRA.read_text())[nome]
    arq = G["RP"] / f"animations/fendas_tc_{nome}.animation.json"
    A = json.loads(arq.read_text())
    for cam, cond in (("1a", "context.is_first_person == 1.0"), ("3a", "context.is_first_person == 0.0")):
        A["animations"][f"animation.fendas_tc.{nome}_{cam}"] = {"loop": True, "bones": {"mao": {"rotation": giro(chaves[cam])}}}
        d["animations"][f"tc_{cam}"] = f"animation.fendas_tc.{nome}_{cam}"
        d["scripts"]["animate"] = d["scripts"]["animate"] + [{f"tc_{cam}": f"{cond} && v.tt_t < 90.0"}]
    G["grava"](arq, A)


def monta(G, nome, d):
    """põe a camada no attachable `d` (já com o relógio do gesto) e devolve o que se mediu: a ponta, em px da geometria"""
    RP, C = G["RP"], CENAS[nome]
    base = json.loads((RP / f"models/entity/fendas_arma_{nome}.geo.json").read_text())["minecraft:geometry"][0]
    ossos = {b["name"]: b for b in base["bones"]}
    pai = "vd_recuo" if "vd_recuo" in ossos else "arma"
    punho = ossos["arma"]["pivot"]
    A, novos, anim = Atlas(), [], {}
    t = "v.tt_t"
    r = C["aro"]

    def osso(n, cubos, pivo, pai_=pai, **canais):
        novos.append({"name": n, "parent": pai_, "pivot": [round(v, 2) for v in pivo], "cubes": cubos})
        anim[n] = canais

    def serie(prefixo, quadros, janelas_por_quadro, faz_cubos, pivo, pai_=pai, **canais):
        """um osso por quadro desenhado, ligado nas suas janelas de tempo"""
        for k, q in enumerate(quadros):
            if not janelas_por_quadro[k]:
                continue
            i = A.poe(q)
            escala = quando(janelas_por_quadro[k])
            osso(f"{prefixo}{k}", faz_cubos(i), pivo, pai_, scale=escala, **canais)

    def seguidos(a, b, n):
        passo = (b - a) / n
        return [[(a + k * passo, a + (k + 1) * passo)] for k in range(n)]

    def depois(dur, n):
        passo = dur / (n - 1)      # o último quadro fica de sobra vazio no fim
        return [[(s + k * passo, s + (k + 1) * passo) for s in C["solta"]] if k < n - 1 else [] for k in range(n)]

    a0, a1 = C["firma"]
    if nome == "besta_manivela":
        # a besta é construída de pé (o virote sai em +y) e o osso `arma` a deita: a boca é o alto do desenho
        topo = max(c["origin"][1] + c["size"][1] for c in ossos["vd_virote"]["cubes"])
        boca = [punho[0], topo + .4, 1.5]
        maniv = ossos["vd_manivela"]["pivot"]
        corda = ossos["vd_corda_s"]["pivot"][1]

        def roda(i):    # no plano da manivela, do lado de fora (-x)
            x = maniv[0] - 1.2
            return [{"origin": [x, maniv[1] - 5, maniv[2] - 5], "size": [0, 10, 10], "uv": {"west": A.uv(i), "east": A.uv(i, espelha=True)}}]

        def sobre(i):   # a corda acesa, deitada sobre o arco
            return [{"origin": [boca[0] - 8, corda - 2.5, 2.6], "size": [16, 5, 0], "uv": {"north": A.uv(i), "south": A.uv(i)}}]

        def bate(i):    # o aro na boca, de frente para o virote (plano x-z)
            return [{"origin": [boca[0] - r / 2, boca[1], boca[2] - r / 2], "size": [r, 0, r], "uv": {"up": A.uv(i), "down": A.uv(i)}}]

        serie("tc_m", [mecanismo(k) for k in range(NM)], seguidos(a0, a1 + .3, NM), roda, [maniv[0] - 1.2, maniv[1], maniv[2]])
        serie("tc_c", [corda_acende(k) for k in range(NM)], seguidos(a0, a1 + .12, NM), sobre, [boca[0], corda, 2.6])
        serie("tc_s", [trava(k) for k in range(NS)], depois(C["resta"], NS), bate, boca)
        ponta = boca
    else:
        frente = min(c["origin"][2] for c in ossos[pai]["cubes"] if abs(c["origin"][1] + c["size"][1] / 2 - punho[1]) < 5)
        ponta = [punho[0], punho[1], round(frente - .3, 2)]          # o descanso da flecha, na frente do punho
        x, y, z = ponta
        cordaz = next(b for n, b in ossos.items() if n.endswith("corda_s"))["pivot"][2]

        # a empunhadura fica na borda de baixo da tela em 1ª pessoa: o desenho sobe um pouco pela vara e vai à frente
        alto = ALTO

        def placa(lado, dz=0.0):   # de frente para o eixo da flecha
            return lambda i: [{"origin": [x - lado / 2, y + alto - lado / 2, z + dz], "size": [lado, lado, 0], "uv": {"north": A.uv(i), "south": A.uv(i)}}]

        def longo(larg, comp, z0, cruz=True):
            """duas folhas cruzadas para a frente da ponta; o alto do desenho aponta para a frente"""
            def faz(i):
                c = {"origin": [x - larg / 2, y, z0 - comp], "size": [larg, 0, comp], "uv": {"up": A.uv(i, inverte=True)}}
                return [c, {**c, "rotation": [0, 0, 90], "pivot": [x, y, z0]}] if cruz else [c]
            return faz

        if nome == "arco_curto":
            # duas asas saem do punho, uma de cada lado, e batem a cada flecha
            def asas(i):
                ini, larg = 4.0, r * 1.15
                y_, xm = y + alto - 1.0, x + 3.0      # par aberto e puxado para fora: medido, longe da mira e do alvo
                return [{"origin": [xm + ini, y_ - larg * .35, z - 2.0], "size": [larg, larg, 0], "uv": {"north": A.uv(i), "south": A.uv(i, espelha=True)}},
                        {"origin": [xm - ini - larg, y_ - larg * .35, z - 2.0], "size": [larg, larg, 0], "uv": {"north": A.uv(i, espelha=True), "south": A.uv(i)}}]
            j = [[] for _ in range(NM)]
            for k, (ini, fim) in enumerate(((a0, .11), (.11, .18), (.18, .26))):
                j[k] = [(ini, fim)]
            j[3] = [(.26, .35), (.39, .45), (.49, .55)]
            j[4] = [(s, s + .04) for s in C["solta"]]
            j[5] = [(.58, .62)]
            j[7], j[8], j[9] = [(.62, .70)], [(.70, .78)], [(.78, .86)]
            serie("tc_a", [asa(k) for k in range(NM)], j, asas, ponta)
            serie("tc_s", [penas_saem(k) for k in range(NS)], depois(.16, NS), placa(r * 1.1, -.6), ponta)
            serie("tc_v", [vento(k) for k in range(NS)], depois(C["resta"], NS), longo(r * .8, r * 1.7, z), ponta)
        elif nome == "arco_longo":
            serie("tc_m", [sigilo(k) for k in range(NM)], seguidos(a0 + .05, a1, NM), placa(r, -4.0), [x, y + alto, z - 4.0])

            def lados(i):   # as linhas de força: de cada lado da flecha, da corda até a ponta
                L = 13.0
                e = {"east": {"uv": A.uv(i)["uv"], "uv_size": [T, T]}, "west": A.uv(i, espelha=True)}
                return [{"origin": [x + s * 1.3, y - 3.0, z - 3.5], "size": [0, 6.0, L], "uv": e} for s in (-1, 1)]
            # o desenho anda (k) e as janelas repetem até o tiro
            ciclo, j = .05, [[] for _ in range(NM)]
            for n in range(int(round((a1 - a0) / ciclo))):
                k = n if n < NM - 3 else NM - 3 + (n % 3)
                j[k].append((a0 + n * ciclo, a0 + (n + 1) * ciclo))
            serie("tc_l", [forca(k) for k in range(NM)], j, lados, ponta)
            serie("tc_s", [estouro_prego(k) for k in range(NS)], depois(C["resta"], NS), placa(r * 1.35, -4.0), [x, y + alto, z - 4.0])
            serie("tc_v", [lanca(k) for k in range(NS)], depois(C["resta"], NS), longo(r * .8, r * 3.2, z), ponta)
        else:
            serie("tc_m", [roda_fio(k) for k in range(NM)], seguidos(a0, a1, NM), placa(r * 1.15, -3.0), [x, y + alto, z - 3.0])
            serie("tc_s", [roda_solta(k) for k in range(NS)], depois(C["resta"], NS), placa(r * 1.45, -3.0), [x, y + alto, z - 3.0])
            serie("tc_v", [fio_chicote(k) for k in range(NS)], depois(C["resta"], NS), longo(r * .9, r * 2.6, z), ponta)
        # a flecha encaixada: a ponta recua com a puxada e as penas ficam na corda
        L = max(9.0, cordaz - z + 6.0)
        i = A.poe(haste(nome), acende=False)
        empe = {"origin": [x, y - 2.0, z - 1.5], "size": [0, 4.4, L], "uv": {"east": {"uv": A.uv(i)["uv"], "uv_size": [T, T]}, "west": A.uv(i, espelha=True)}}
        puxa = " + ".join(f"{liga_janela(t, a, b)} * math.min(1.0, ({t} - {a}) / {round((b - a) * .7, 3)})" for a, b in C["haste"])
        osso("tc_haste", [empe], ponta, scale=quando(C["haste"]), position=[0, 0, f"({puxa}) * {round(min(5.0, cordaz - z), 2)}"])

    img, mer = A.imagens()
    TXT = RP / "textures/entity/armas"
    img.save(TXT / f"tc_{nome}.png")
    mer.save(TXT / f"tc_{nome}_mer.png")
    G["grava"](TXT / f"tc_{nome}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": f"tc_{nome}", "metalness_emissive_roughness": f"tc_{nome}_mer"}})
    idg = f"geometry.fendas_tc_{nome}"
    esq = [{k: v for k, v in b.items() if k != "cubes"} for b in base["bones"]]
    G["grava"](RP / f"models/entity/fendas_tc_{nome}.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [{
        "description": {**base["description"], "identifier": idg, "texture_width": img.width, "texture_height": img.height}, "bones": esq + novos}]})
    d["geometry"]["tc"] = idg
    d["textures"]["tc"] = f"textures/entity/armas/tc_{nome}"
    d["materials"]["tc"] = "entity_emissive_alpha"
    d["animations"]["tc_fx"] = f"animation.fendas_tc.{nome}"
    d["scripts"]["animate"] = d["scripts"]["animate"] + [{"tc_fx": "v.tt_t < 90.0"}]
    d["render_controllers"] = d["render_controllers"] + [{"controller.render.fendas_tc": "v.tt_t < 2.0"}]
    G["grava"](RP / "render_controllers/fendas_tc.rc.json", {"format_version": "1.10.0", "render_controllers": {"controller.render.fendas_tc": {
        "geometry": "Geometry.tc", "materials": [{"*": "Material.tc"}], "textures": ["Texture.tc"]}}})
    G["grava"](RP / f"animations/fendas_tc_{nome}.animation.json", {"format_version": "1.8.0", "animations": {f"animation.fendas_tc.{nome}": {"loop": True, "bones": anim}}})
    apontar(G, nome, d)


def com_camada(nome, faz):
    """embrulha o gesto: na hora em que o tiro_fp grava o attachable desta arma, a camada entra junto"""
    def gesto(G, t):
        ossos = faz(G, t)
        antes = G["grava"]

        def grava(p, dados):
            if p.parent.name == "attachables" and p.name == f"{nome}.json":
                G["grava"] = antes
                monta(G, nome, dados["minecraft:attachable"]["description"])
            antes(p, dados)

        G["grava"] = grava
        return ossos
    return gesto
