"""Efeitos em entidade das técnicas de tiro, equipe polvora (classes/tiro_polvora.ts). Chamado pelo gen_vfx.py.
Todo nome começa com `tp_`. Latão, cobre, brasa e fumaça em pixel duro, com contorno escuro (lê de dia) e brilho só no que
é fogo ou metal polido (MER por pixel: base + brilho). Os efeitos do cano nascem na origem e vão para a frente (-Z); os que
ficam na arma são desenhados pelo attachable (art/armas/tiro_fp_polvora.py), com estas mesmas folhas.

Baioneta Calada: lâmina em brasa (tp_brasa), risco rente ao chão (tp_risco), flor de fogo (tp_flor).
Chão de Pólvora: pólvora juntando no cano (tp_po), roda com rastilho (tp_rastilho), acende (tp_chao), coroa (tp_coroa),
  fumaça (partícula tp_fumaca e volutas tp_rasteira), poeira de quem sobe (tp_subida).
Palavra Final: anel escuro no cano (tp_lema), disparo (tp_final), um risco (tp_traco), lacre de cera (tp_lacre / tp_selo).
Seis Nomes: tambor no cano (tp_tambor), marca girando (partícula tp_marca), a letra que se apaga no alvo (tp_nome)."""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

PREFIXO = "tp_"
EFEITOS: dict = {}

h = lambda s: [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in s.split()]
# do mais quente ao mais frio
FAISCA = h("ffe7a8 ffc34e ee8f2a b0561e 6b3218 3a1f16")
ACO = h("d9dedd aab5b8 7c8a90 56636a 3a444a 272d33")
LATAO = h("ffdf94 dfa84a b07f30 7a5524 4a3218 2a1c10")
FIAPO = h("b9b0a0 9c9284 80776c 665f57 4f4944 3a3632")   # pólvora queimada: fumaça escura e morna
TERRA = h("d9b98a b08c5e 8a6a44 665032 463724 2c2318")
CERA = h("c4503a 9a2f26 74201f 52161a 38101a 220a10")
BREU = h("3b302a 2b221f 1d1716 120e10 0c090c 070508")
TINTA = (24, 14, 12, 255)                                # contorno
TINTA_BRASA = (0x5a, 0x1e, 0x08, 255)                    # contorno do fogo
#: fumaça: quatro cinzas quentes claros, da luz à sombra
FUMO = h("cfc6b8 b8afa2 a1988c 8a8178")


def quadros(W, H, desenha, n=8, borda=True, tinta=None):
    """`desenha(d, t, rng, im)` pinta um quadro (t de 0 a 1); o último quadro é vazio. `borda`: contorno escuro de 1 px"""
    q = []
    for k in range(n):
        im = Image.new("RGBA", (W, H))
        desenha(ImageDraw.Draw(im), k / (n - 1), np.random.default_rng(100 + k), im)
        q.append(contorno(im, tinta or TINTA) if borda else im)
    return q + [Image.new("RGBA", (W, H))]


def contorno(im, cor_borda=TINTA):
    a = np.array(im)
    cheio = a[..., 3] > 0
    viz = np.zeros_like(cheio)
    viz[1:] |= cheio[:-1]
    viz[:-1] |= cheio[1:]
    viz[:, 1:] |= cheio[:, :-1]
    viz[:, :-1] |= cheio[:, 1:]
    a[viz & ~cheio] = cor_borda
    return Image.fromarray(a)


def cor(pal, i):
    return (*pal[max(0, min(len(pal) - 1, int(i)))], 255)


def fura(im, quanto, seed=5, bloco=2):
    """desmancha em grãos: apaga a fração `quanto` dos blocos de `bloco` px (sempre os mesmos, para não cintilar)"""
    if quanto <= 0:
        return
    a = np.array(im)
    H, W = a.shape[:2]
    m = np.random.default_rng(seed).random((H // bloco + 1, W // bloco + 1))
    m = np.kron(m, np.ones((bloco, bloco)))[:H, :W]
    a[m < quanto] = 0
    im.paste(Image.fromarray(a), (0, 0))


#: quanto cada cor acende (canal verde do MER)
BRILHO = {**{c: v for c, v in zip(FAISCA, (255, 255, 230, 150, 50, 0))}, LATAO[0]: 220, LATAO[1]: 150, LATAO[2]: 70, CERA[0]: 90, CERA[1]: 40, ACO[0]: 40}


def mers(qs):
    """base e brilho: o que é fogo acende; fumaça, terra, cera e breu ficam foscos"""
    out = []
    for q in qs:
        a = np.array(q)
        m = np.zeros(a.shape, np.uint8)
        m[..., 2] = 210
        m[..., 3] = 255
        for c, v in BRILHO.items():
            m[..., 1][np.all(a[..., :3] == c, axis=-1) & (a[..., 3] > 0)] = v
        out.append(Image.fromarray(m))
    return out


def poli(c, r, a):
    return (c[0] + math.cos(a) * r, c[1] + math.sin(a) * r)


def lanceta(d, x0, y0, ang, de, ate, larg, pal, tom):
    """faísca: um fuso de `de` a `ate` px a partir de (x0, y0), no ângulo `ang` (0 = para o alto da textura = para a frente)"""
    dx, dy = math.sin(ang), -math.cos(ang)
    nx, ny = -dy, dx
    m = de + (ate - de) * .65
    p = lambda r, l: (x0 + dx * r + nx * l, y0 + dy * r + ny * l)
    d.polygon([p(de, 0), p(m, larg / 2), p(ate, 0), p(m, -larg / 2)], fill=cor(pal, tom + 1))
    d.line([p(de + (ate - de) * .35, 0), p(max(de, ate - 1), 0)], fill=cor(pal, tom))


# ------------------------------------------------------------------ boca do cano
def boca(W, H, raios, abre, seed, forca):
    base = np.random.default_rng(seed)
    angs = [(base.uniform(-abre, abre), base.uniform(.55, 1.0), base.uniform(1.6, 3.2)) for _ in range(raios)]

    def f(d, t, rng, im):
        x0, y0 = W / 2, H - 3
        sai = 1 - (1 - t) ** 2.2
        for a, c, l in angs:
            ate = (H - 6) * c * (.45 + .55 * sai)
            de = (H - 6) * c * max(0, sai - .5 * (1 - t))
            if t < .85 and ate - de > 2:
                lanceta(d, x0, y0, a * (1 + .5 * t), de, ate, l * forca * (1 - .6 * t), FAISCA, t * 3.2)
        if t < .3:                                   # miolo: uma cunha curta junto do cano, que some depressa
            v = 1 - t / .3
            d.polygon([(x0, y0 - H * .34 * v - 3), (x0 + W * .09 * v + 1, y0 - 3), (x0, y0 + 1), (x0 - W * .09 * v - 1, y0 - 3)], fill=cor(FAISCA, 1))
            d.polygon([(x0, y0 - H * .2 * v - 2), (x0 + W * .04 * v, y0 - 2), (x0 - W * .04 * v, y0 - 2)], fill=cor(FAISCA, 0))
        if .25 < t:                                  # dois fiapos de pólvora saindo de lado
            for s in (-1, 1):
                pts = [(x0 + s * (2 + u * W * .34 * t + math.sin(u * 7 + t * 5) * 1.6), y0 - u * H * .55 * (.5 + t)) for u in np.linspace(.15, 1, 9)]
                for i in range(len(pts) - 1):
                    if rng.random() > t * .75:
                        d.line([pts[i], pts[i + 1]], fill=cor(FIAPO, 1 + t * 3 + (i % 2)))
    return quadros(W, H, f, tinta=TINTA_BRASA)


def brasa_no_cano(folhas):
    """um ponto âmbar que fica rente ao cano enquanto o resto do clarão se afasta: nada nasce solto da arma"""
    for k, q in enumerate(folhas[:-1]):
        d = ImageDraw.Draw(q)
        x, y = q.width // 2, q.height - 1
        d.rectangle([x - 1, y - (1 if k > len(folhas) - 4 else 2), x, y], fill=cor(FAISCA, 1 + k * .35))


# ------------------------------------------------------------------ Baioneta: lâmina em brasa, estocada, risco e flor
def lamina_quente(W=16, H=48):
    """o calor sobe do anel à ponta, a ponta estala, fica em brasa e esfria de baixo para cima"""
    def f(d, t, rng, im):
        k = round(t * 11)
        sobe = min(1.0, (k + 1) / 5)
        frio = max(0.0, (k - 8) / 4)
        topo = H - 4 - (H - 9) * sobe
        pe = H - 4 - (H - 9) * frio
        cx = W // 2
        if pe - topo > 2:
            d.polygon([(cx - 3, pe), (cx + 3, pe), (cx + 2, topo + 6), (cx, topo), (cx - 2, topo + 6)], fill=cor(FAISCA, 3 + frio * 2))
            d.line([(cx, pe), (cx, topo + 2)], fill=cor(FAISCA, 2 + frio * 3 - (k % 2)), width=2)
            if sobe >= 1 and frio < .5:
                d.line([(cx, topo + 1), (cx, topo + 13)], fill=cor(FAISCA, 0), width=1)
        if 4 <= k <= 5:                               # a ponta estala: quatro pontas curtas
            for a in (-2.4, -.75, .75, 2.4):
                lanceta(d, cx, topo + 1, a, 2, 7, 2, FAISCA, 0)
        for i in range(5):                            # fagulhas que se soltam para os lados e caem
            u = (k * .19 + i * .37) % 1
            s = 1 if i % 2 else -1
            x = cx + s * (3 + u * 4)
            y = topo + 4 + i * 6 + u * u * 9
            if y < H - 3 and k < 10:
                d.line([(x, y), (x, y + 1)], fill=cor(FAISCA, 1 + u * 3))
    return quadros(W, H, f, 12, tinta=TINTA_BRASA)


def estocada(W=24, H=64):
    """a investida da lâmina: um ferrão de brasa com fio de aço e dois vincos de ar"""
    def f(d, t, rng, im):
        frente = H - 2 - (H - 6) * min(1, t * 2.6 + .3)
        cauda = H - 2 - (H - 6) * max(0, t * 1.5 - .45)
        if cauda - frente < 4:
            return
        c, vao = W / 2, cauda - frente
        larg = 5.5 * (1 - t * .6)
        m = frente + vao * .22
        d.polygon([(c, frente), (c + larg, m), (c + 1, cauda), (c - 1, cauda), (c - larg, m)], fill=cor(FAISCA, 2 + t * 2.5))
        d.polygon([(c, frente + 2), (c + larg * .45, m), (c, frente + vao * .75), (c - larg * .45, m)], fill=cor(ACO, t * 2.4))
        for s in (-1, 1):
            for j, o in enumerate((.3, .55)):
                y = frente + vao * o + t * 6
                if t < .75:
                    d.line([(c + s * 3, y), (c + s * (larg + 5 - j), y + 8)], fill=cor(FAISCA, 1 + t * 3 + j))
        fura(im, max(0, t - .55) * 1.6)
    return quadros(W, H, f, tinta=TINTA_BRASA)


def risco(W=16, H=96):
    """rente ao chão (o alto da textura é a frente): dois sulcos chamuscados que correm com a investida e viram brasas"""
    def f(d, t, rng, im):
        chega = min(1.0, t * 2.4 + .14)              # a frente do risco acompanha o corpo
        solta = max(0.0, t - .45) / .55
        ponta = H - 2 - (H - 4) * chega
        for s, x in ((-1, 4), (1, 11)):
            ys = np.linspace(H - 2, ponta, 14)
            pts = [(x + s * math.sin(i * 1.9 + s) * .8, y) for i, y in enumerate(ys)]
            for i in range(13):
                perto = i / 13                        # quente na ponta, cinza atrás
                if perto < solta * 1.1:
                    continue
                d.line([pts[i], pts[i + 1]], fill=cor(TERRA, 4), width=3)
                d.line([pts[i], pts[i + 1]], fill=cor(FAISCA, 4.5 - perto * 3.5 + solta * 2), width=1)
        for i in range(16):                          # brasas saltando dos sulcos
            y = H - 4 - (H - 10) * ((i * .618) % 1)
            if y > ponta + 3 and rng.random() > solta * .8:
                x = (1 if i % 2 else 14) + (-1 if i % 2 else 1) * solta
                d.line([(x, y), (x, y + 1 + int(i % 3 == 0) * 2)], fill=cor(FAISCA, i % 3 + solta * 3))
        if t < .4:                                   # a cunha na ponta, que abre o caminho
            d.polygon([(W / 2, ponta - 2), (13, ponta + 10), (W / 2, ponta + 5), (2, ponta + 10)], fill=cor(FAISCA, 1))
    return quadros(W, H, f, 10)


def flor(T=36):
    """flor de fogo de seis línguas, de frente para quem atirou: abre, gira um pouco (13 graus na vida toda), fica oca e
    cai em brasas. Contorno marrom-brasa só por fora; o miolo é vazio, e o alvo continua à vista"""
    y, x = np.mgrid[0:T, 0:T] + .5
    dx, dy = x - T / 2, y - T / 2
    r, ang = np.hypot(dx, dy), np.arctan2(dy, dx)
    tons = np.array(FAISCA, np.uint8)
    out = []
    for k in range(9):
        t = k / 8
        abre = 1 - (1 - min(1, t * 2.4 + .25)) ** 2
        vao = max(0.0, (t - .08) / .92)
        de, ate = T * (.17 + .22 * vao), T * (.27 + .19 * abre)
        giro = math.radians(-90 + 13 * t)
        a = np.zeros((T, T, 4), np.uint8)
        if ate - de > 2 and t < .88:
            u = np.clip((r - de) / (ate - de), 0, 1)
            # meia largura: bojo perto do pé, ponta fina e um pouco vergada, como labareda
            meia = T * .125 * (1 - .45 * t) * np.clip(u * 2.6 + .4, 0, 1) * (1 - u) ** .8 + .35
            for i in range(6):
                eixo = giro + i * math.pi / 3 + .34 * u * u
                lado = np.abs((ang - eixo + math.pi) % (2 * math.pi) - math.pi) * r
                s = lado / meia
                dentro = (r >= de) & (r <= ate) & (s <= 1)
                tom = np.where((s < .42) & (u < .55), 0, np.where((s < .72) & (u < .76), 1, 2))
                tom = np.clip(tom + int(t * 3) + (u > .86), 0, 5)
                a[dentro, :3] = tons[tom[dentro]]
                a[dentro, 3] = 255
        cheio = a[..., 3] > 0
        borda = np.zeros_like(cheio)
        for ey, ex in ((0, 1), (0, -1), (1, 0), (-1, 0)):      # só o lado de fora: nada virado para o miolo
            viz = np.roll(cheio, (ey, ex), (0, 1))
            rv = np.roll(r, (ey, ex), (0, 1))
            borda |= viz & ~cheio & (r >= rv - .35)
        a[borda] = TINTA_BRASA
        im = Image.fromarray(a)
        d = ImageDraw.Draw(im)
        if t > .45:                                   # brasas que sobram e caem
            q = (t - .45) / .55
            for i in range(12):
                px, py = poli((T / 2, T / 2), T * (.29 + (i % 4) * .05) + q * 2, i * 2.4)
                py += q * q * 6
                d.line([(px, py), (px, py + (i % 2))], fill=cor(FAISCA, 1 + q * 4))
        out.append(im)
    return out + [Image.new("RGBA", (T, T))]


# ------------------------------------------------------------------ Chão de Pólvora
def po_no_cano(T=24):
    """grãos de pólvora correndo para a boca do cano, e a fagulha que os acende"""
    def f(d, t, rng, im):
        c = (T / 2, T / 2)
        for i in range(18):
            a = i * 2.4 + t * 2.6
            r = (8 - (i % 3)) * (1 - ((t * 1.25 + i * .05) % 1)) + 3
            x, y = poli(c, r, a)
            d.line([(x, y), poli(c, r + 2.2, a - .3)], fill=cor(TERRA if i % 3 else LATAO, i % 3))
        if t > .45:
            v = 2 + 7 * (t - .45) / .55
            for a in (0, 1.57, 3.14, 4.71):
                lanceta(d, c[0], c[1], a + t * 2, 0, v, 2.4, FAISCA, 0)
    return quadros(T, T, f, 9, tinta=TINTA_BRASA)


def rastilho(T=144):
    """a roda de pólvora derramada no chão (raio = alcance do golpe) e o fogo do rastilho correndo os dois lados dela"""
    base = np.random.default_rng(23)
    graos = [(base.uniform(0, 2 * math.pi), base.normal(0, 1.2), int(base.integers(0, 3))) for _ in range(460)]

    def f(d, t, rng, im):
        c = (T / 2, T / 2)
        r = T / 2 - 7
        cai = min(1, t * 2 + .4)
        arde = max(0, (t - .1) / .9) * math.pi        # dois fogos, um para cada lado, que se encontram atrás
        for a, dr, k in graos:
            if (a / (2 * math.pi)) > cai:
                continue
            x, y = poli(c, r + dr, a - math.pi / 2)
            dist = min(a, 2 * math.pi - a)            # 0 na frente (alto da textura)
            if dist < arde:
                quente = (arde - dist) * 2.2
                d.rectangle([x, y, x + 1, y + 1], fill=cor(FAISCA, 1 + quente) if quente < 3 else cor(TERRA, 4))
            else:
                d.rectangle([x, y, x + int(k > 0), y + int(k > 1)], fill=cor(TERRA, 1 + k))
        for s in (-1, 1):
            p = poli(c, r, s * arde - math.pi / 2)
            for j in range(5):
                lanceta(d, p[0], p[1], j * 1.26 + t * 9 * s, 1, 6 + (j % 2) * 2, 2.6, FAISCA, j % 2)
    return quadros(T, T, f, 8)


def roda_acesa(T=144):
    """a roda acende de uma vez: um aro de labaredas curtas que salta até o alcance e se quebra, e o chão chamuscado"""
    base = np.random.default_rng(7)
    graos = [(base.uniform(0, 2 * math.pi), base.uniform(.4, 1.0), int(base.integers(0, 3))) for _ in range(90)]
    alto = base.uniform(.5, 1.0, 36)

    def f(d, t, rng, im):
        c = (T / 2, T / 2)
        r = (T / 2 - 5) * (.4 + .6 * (1 - (1 - t) ** 3))
        if t < .9:
            n = 24
            for i in range(n):
                if t > .3 and rng.random() < (t - .3) * 1.2:
                    continue
                a = 2 * math.pi * i / n + t * .5
                comp = (7 + 12 * alto[i]) * (1 - t * .6)
                d.polygon([poli(c, r - comp, a + .1), poli(c, r, a - .07), poli(c, r + 2, a), poli(c, r, a + .11)], fill=cor(FAISCA, 2 + t * 3))
                d.line([poli(c, r - comp * .45, a + .05), poli(c, r + 1, a)], fill=cor(FAISCA, t * 4), width=2)
        if t < .3:
            for i in range(8):
                a = i * math.pi / 4 + .2
                d.line([poli(c, 8 + 60 * t, a), poli(c, 22 + 90 * t, a)], fill=cor(FAISCA, t * 6), width=2)
    out = quadros(T, T, f, 10, tinta=TINTA_BRASA)
    for i, q in enumerate(out[:5]):                    # fuligem miúda, depois do contorno
        d, t = ImageDraw.Draw(q), i / 9
        for a, l, k in graos[:: 1 + i // 2]:
            d.point(poli((T / 2, T / 2), (T / 2 - 8) * l * min(1, .4 + t * 1.4), a), fill=cor(TERRA, 4 + k))
    return out


def labareda(W=24, H=24):
    """uma língua da coroa: três pontas de fogo que sobem, soltam a ponta e morrem"""
    def f(d, t, rng, im):
        sobe = 1 - (1 - min(1, t * 2.4 + .2)) ** 2
        pe = H - 2 - (H - 8) * max(0, t - .4)
        for x, al, lg, lado in ((5, .6, 5, -4), (12, 1.0, 7, 1), (19, .7, 5, 4)):
            topo = H - 2 - (H - 4) * al * sobe
            if pe - topo < 3 or t > .9:
                continue
            ponta = (x + lado * (.4 + t), topo)
            d.polygon([(x - lg / 2, pe), ponta, (x + lg / 2, pe)], fill=cor(FAISCA, 2 + t * 2.6))
            d.polygon([(x - lg / 4, pe), (x + lado * .4 * (.4 + t), topo + (pe - topo) * .45), (x + lg / 4, pe)], fill=cor(FAISCA, t * 4))
        for i in range(5):                            # fagulhas adiante
            u = (t * 1.3 + i * .21) % 1
            if t < .85:
                x, y = 3 + i * 4.5 + (i - 2) * u * 2, H - 6 - u * (H - 8)
                d.line([(x, y), (x, y + 2)], fill=cor(FAISCA, u * 4))
        fura(im, max(0, t - .6) * 1.8)
    return quadros(W, H, f, 8)


def nuvem(a, cx, cy, r, solta=1.0):
    """um tufo encaracolado: gomos redondos de tamanhos diferentes, cada um com a luz no alto e a voluta marcada"""
    H, W = a.shape[:2]
    y, x = np.mgrid[0:H, 0:W] + .5
    tons = np.array(FUMO, np.uint8)
    for i, (dx, dy, q) in enumerate(((-.95, .3, .48), (.98, .18, .46), (.5, -.62, .5), (-.46, -.42, .62), (-.02, -1.08, .36), (.22, .22, .68), (-.42, .42, .5))):
        bx, by, br = cx + dx * r * solta, cy + dy * r * solta, q * r / solta      # solta > 1: os gomos se separam
        dist = np.hypot(x - bx, y - by)
        bola = dist <= br
        luz = np.hypot(x - bx + br * .3, y - by + br * .45) / br
        tom = np.digitize(luz, (.55, 1.15, 1.45))
        a[bola, :3] = tons[tom[bola]]
        a[bola, 3] = 255
        if br > 2.6:                                   # a voluta: um gancho mais escuro dentro do gomo
            ang = np.degrees(np.arctan2(y - by, x - bx)) % 360
            de = (i * 70) % 360
            voluta = bola & (np.abs(dist - br * .52) < .6) & (((ang - de) % 360) < 210)
            a[voluta, :3] = tons[2]


def ralo(a, borda, dentro, seed):
    """abre furos de 1 a 2 px: a fração `borda` na beirada (3 px) e `dentro` no resto. Os mesmos grãos em todo quadro"""
    cheio = a[..., 3] > 0
    miolo = cheio
    for _ in range(3):
        m = miolo.copy()
        m[1:] &= miolo[:-1]; m[:-1] &= miolo[1:]; m[:, 1:] &= miolo[:, :-1]; m[:, :-1] &= miolo[:, 1:]
        miolo = m
    H, W = cheio.shape
    rng = np.random.default_rng(seed)
    fino = rng.random((H, W))
    grosso = np.kron(rng.random((H // 2 + 1, W // 2 + 1)), np.ones((2, 2)))[:H, :W]
    ruido = np.where(rng.random((H, W)) < .3, fino, grosso)
    a[cheio & (ruido < np.where(miolo, dentro, borda))] = 0


def fumaca(W=32, H=32, n=7):
    """o tufo (partícula, sempre de frente para quem olha): cheio e redondo quando nasce, depois se abre da beirada para
    dentro, subindo um degrau por quadro. Fosco; só a base guarda a brasa do fogo nos três primeiros quadros"""
    out = []
    for k in range(n):
        a = np.zeros((H, W, 4), np.uint8)
        incha = (8.0, 9.6, 10.4, 10.0, 9.0, 8.0, 7.0)[k]
        nuvem(a, W / 2, H - 2 - incha * .92, incha, (1.0, 1.0, 1.0, 1.08, 1.22, 1.36, 1.5)[k])
        if k < 3:
            for x in range(W):
                ys = np.nonzero(a[:, x, 3])[0]
                if len(ys):
                    alto = 3 - k
                    a[ys[-1] - alto + 1:ys[-1] + 1, x, :3] = FAISCA[2]
                    if (x + k) % 3 == 0:
                        a[ys[-1], x, :3] = FAISCA[1]
        ralo(a, (.1, .18, .3, .5, .68, .8, .9)[k], (0, 0, .03, .16, .36, .56, .75)[k], 41)
        a[a[..., 3] > 0, 3] = FUMO_ALFA[k]
        out.append(Image.fromarray(a))
    return out + [Image.new("RGBA", (W, H))]


def fumaca_chao(T=144, n=6):
    """a camada rasteira, vista de cima: volutas finas que rodopiam para fora e somem cedo (sem volume nem sombra, para não
    parecer pedra no chão)"""
    base = np.random.default_rng(31)
    volutas = [(i * 2 * math.pi / 11 + base.uniform(-.12, .12), base.uniform(.66, .86), base.uniform(9, 12.5), base.uniform(0, 360)) for i in range(11)]
    out = []
    for k in range(n):
        t = k / (n - 1)
        im = Image.new("RGBA", (T, T))
        d = ImageDraw.Draw(im)
        for g, l, q, de in volutas:
            x, y = poli((T / 2, T / 2), (T / 2 - 14) * l * (.5 + .5 * (1 - (1 - t) ** 2)), g)
            q = q * (.75 + .5 * min(1, t * 2))
            giro = de + 200 * t
            for raio, ini, vai, larg, tom in ((q, 0, 220, 3, 1), (q * .62, 190, 200, 2, 0), (q * .3, 20, 200, 1, 0)):
                larg = max(1, round(larg * (1 - .6 * t)))
                d.arc([x - raio, y - raio, x + raio, y + raio], giro + ini, giro + ini + vai * (1 - .5 * t), fill=(*FUMO[tom], 255), width=larg)
        a = np.array(im)
        ralo(a, (0, .1, .3, .62, .85, .95)[k], (0, .04, .2, .55, .82, .94)[k], 43)
        out.append(Image.fromarray(a))
    return out + [Image.new("RGBA", (T, T))]


def subida(W=64, H=80):
    """quatro línguas irregulares de pólvora e terra que sobem do chão, abrem para os lados e se desfazem"""
    base = np.random.default_rng(11)
    linguas = [(dx + base.uniform(-2, 2), abre, base.uniform(.62, 1.0), base.uniform(0, 6), base.uniform(4, 6.5))
               for dx, abre in ((-7, -20), (-2, -7), (3, 9), (8, 21))]
    graos = [(base.integers(0, 4), base.uniform(.3, 1.15), base.uniform(-5, 5)) for _ in range(36)]

    def f(d, t, rng, im):
        sobe = 1 - (1 - t) ** 2.2
        def em(k, u):
            x0, abre, alto, fase, _ = linguas[k]
            return (W / 2 + x0 + abre * u * u * (.4 + .8 * sobe) + math.sin(u * 9 + fase + t * 4) * 2.2 * u,
                    H - 2 - (H - 6) * alto * u * (.25 + .75 * sobe))
        for k, (_, _, _, _, grossa) in enumerate(linguas):
            us = np.linspace(max(0, t * 1.15 - .45), 1, 9)          # o pé da língua se solta do chão
            esq, dir_ = [], []
            for u in us:
                x, y = em(k, u)
                l = grossa * math.sin(math.pi * min(1, u * .8 + .12)) * (1 - .75 * t) * (.75 + .5 * rng.random())
                esq.append((x - l, y))
                dir_.append((x + l, y))
            if t < .85:
                d.polygon(esq + dir_[::-1], fill=cor(TERRA, 2 + t * 3 + k % 2))
                d.line([em(k, u) for u in us[:6]], fill=cor(FAISCA, 1 + t * 3), width=2)
        for k, u, lado in graos:                                     # faíscas e torrões adiante das línguas
            if rng.random() > t * .7:
                x, y = em(int(k), min(1.15, u * (.5 + sobe * .7)))
                x += lado * sobe
                if lado > 0:
                    d.line([(x, y), (x, y + 3)], fill=cor(FAISCA, 1 + t * 3))
                else:
                    d.rectangle([x, y, x + 1, y + 1], fill=cor(TERRA, 1 + t * 3))
    return quadros(W, H, f, 8, tinta=TINTA_BRASA)


# ------------------------------------------------------------------ Palavra Final: anel, disparo, risco e lacre
def lema(T=24):
    """um anel de breu e ouro que se fecha sobre a boca do cano: quatro garras e um fio que gira"""
    def f(d, t, rng, im):
        c = (T / 2, T / 2)
        r = 10.5 - 5 * t * t
        d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], outline=cor(BREU, 1), width=2)
        for i in range(4):
            a = i * math.pi / 2 + t * 2.2
            d.polygon([poli(c, r - 4, a), poli(c, r + 1, a - .26), poli(c, r + 1, a + .26)], fill=cor(LATAO, 0 if t > .5 else 1))
            d.arc([c[0] - r + 1, c[1] - r + 1, c[0] + r - 1, c[1] + r - 1], math.degrees(a) + 20, math.degrees(a) + 58, fill=cor(LATAO, 2), width=1)
        if t > .75:
            d.rectangle([c[0] - 1, c[1] - 1, c[0], c[1]], fill=cor(FAISCA, 0))
    return quadros(T, T, f, 6)


def disparo_final(W=24, H=48):
    """o estalo da Palavra Final: um ferrão comprido de breu com fio de ouro e duas farpas, sem leque"""
    def f(d, t, rng, im):
        c, y0 = W / 2, H - 3
        ate = (H - 6) * (.55 + .45 * min(1, t * 3))
        de = (H - 6) * max(0, t - .4) * 1.2
        if t < .85 and ate - de > 3:
            lanceta(d, c, y0, 0, de, ate, 9 * (1 - t * .7), BREU, 0)
            d.line([(c, y0 - de), (c, y0 - ate + 2)], fill=cor(LATAO, t * 3), width=2)
            d.line([(c, y0 - de), (c, y0 - de - (ate - de) * .4)], fill=cor(FAISCA, t * 3), width=2)
        for s in (-1, 1):                             # farpas para os lados, em cruz
            if t < .7:
                d.line([(c + s * 2, y0 - 4), (c + s * (7 + 4 * t), y0 - 1)], fill=cor(BREU, 0), width=3)
                d.line([(c + s * 2, y0 - 4), (c + s * (6 + 4 * t), y0 - 2)], fill=cor(LATAO, t * 4), width=1)
        fura(im, max(0, t - .6) * 1.5)
    return quadros(W, H, f, tinta=TINTA_BRASA)


def traco(W=12, H=96):
    """um único risco escuro e dourado (o alto é a frente): nasce inteiro, afina e se solta de trás para a frente em traços.
    Colunas 0 a 11: a largura por igual; 12 a 35: a lâmina que nasce larga no cano e afina até o alvo (o corpo que se lê
    de quem atira)"""
    def f(d, t, rng, im):
        c = W // 2
        meio = 4 if t < .25 else 3 if t < .55 else 2
        d.rectangle([c - meio, 0, c + meio - 1, H - 1], fill=cor(BREU, 1))
        d.rectangle([c - 2, 0, c + 1, H - 1], fill=cor(LATAO, 0 if t < .35 else 1 + t * 2))
        if t < .35:
            d.rectangle([c - 1, 0, c, H - 1], fill=cor(FAISCA, 0))
        g, m = 1 - .55 * t, W + 12
        d.polygon([(m - 1, 0), (m, 0), (m + 11 * g, H - 1), (m - 11 * g - 1, H - 1)], fill=cor(BREU, 1))
        d.polygon([(m - 1, 10), (m, 10), (m + 5 * g, H - 1), (m - 5 * g - 1, H - 1)], fill=cor(LATAO, 0 if t < .35 else 1 + t * 2))
        if t < .35:
            d.polygon([(m - 1, 30), (m, 30), (m + 2, H - 1), (m - 3, H - 1)], fill=cor(FAISCA, 0))
        u = (t - .3) / .7
        for i in range(8):                            # i = 0 é a cauda (embaixo)
            some = int(12 * max(0.0, min(1.0, u * 1.6 - i * .08)))
            if some:
                y = H - i * 12
                d.rectangle([0, y - some, 3 * W, y - 1], fill=(0, 0, 0, 0))
    return quadros(3 * W, H, f, 8)


def cera(d, c, r, tom=0):
    """o lacre: gota de cera escura de borda irregular, aro de latão e a marca cravada no meio"""
    pts = [poli(c, r * (1.0 + .13 * math.sin(i * 2.7) + .08 * math.cos(i * 4.3)), i * math.pi / 8) for i in range(16)]
    d.polygon(pts, fill=cor(CERA, 2 + tom))
    d.arc([c[0] - r + 1, c[1] - r + 1, c[0] + r - 1, c[1] + r - 1], 150, 300, fill=cor(CERA, tom), width=2)
    q = r * .62
    d.ellipse([c[0] - q, c[1] - q, c[0] + q, c[1] + q], outline=cor(LATAO, 1 + tom), width=1)
    d.line([(c[0], c[1] - q + 2), (c[0], c[1] + q - 2)], fill=cor(LATAO, tom), width=2)
    d.line([(c[0] - q * .45, c[1] - q * .2), (c[0] + q * .45, c[1] - q * .2)], fill=cor(LATAO, tom), width=1)
    d.line([(c[0] - q * .3, c[1] + q * .4), (c[0] + q * .3, c[1] + q * .4)], fill=cor(LATAO, tom), width=1)


def partido(im, T, u, fenda):
    """parte o lacre ao longo de uma linha torta: as metades se afastam, tombam e caem"""
    a = np.array(im)
    y, x = np.mgrid[0:T, 0:T]
    linha = T / 2 + np.interp(y, [T * .1, T * .35, T * .5, T * .7, T * .9], fenda)
    out = Image.new("RGBA", (T, T))
    for s in (-1, 1):
        meia = a.copy()
        meia[(x >= linha) if s < 0 else (x < linha)] = 0
        meia = contorno(Image.fromarray(meia)).rotate(-s * 26 * u, resample=Image.NEAREST, center=(T / 2 + s * T * .2, T / 2))
        out.paste(meia, (int(round(s * (1 + u * T * .17))), int(round(u * u * T * .24))), meia)
    return out


def lacre(T=24, grande=False, n=10):
    """bate, fica um instante inteiro, racha aceso e se parte. `grande`: a palavra que calou o golpe"""
    fenda = [1.5, -1.5, 1.0, -2.0, 1.0] if not grande else [2.5, -2.5, 1.5, -3.0, 1.5]
    r = T * (.34 if not grande else .27)
    out = []
    for k in range(n):
        t = k / (n - 1)
        c = (T / 2, T / 2)
        im = Image.new("RGBA", (T, T))
        d = ImageDraw.Draw(im)
        if t < .3:
            cera(d, c, r * (1.3 if k == 0 else 1.0), -1 if k == 0 else 0)
            im = contorno(im)
            d = ImageDraw.Draw(im)
            if t > .08:                               # a rachadura corre de cima a baixo, acesa
                ys = [T / 2 - r, T * .4, T / 2, T * .64, T / 2 + r]
                pts = [(T / 2 + fenda[i], ys[i]) for i in range(5)][:3 + int((t - .08) * 20)]
                d.line(pts, fill=cor(FAISCA, 0), width=1 if not grande else 2)
        else:
            cera(d, c, r, int((t - .3) * 3))
            u = (t - .3) / .7
            im = partido(im, T, u, fenda)
            fura(im, max(0, u - .6) * 2.0)
            d = ImageDraw.Draw(im)
        if grande:                                    # a palavra: um aro de latão que estoura em quatro arcos e farpas
            e = r + 3 + T * .16 * (1 - (1 - t) ** 2)
            if t < .8:
                for i in range(4):
                    d.arc([c[0] - e, c[1] - e, c[0] + e, c[1] + e], i * 90 + 12 + t * 50, i * 90 + 78 - t * 40, fill=cor(LATAO, t * 3), width=2)
                    a = i * math.pi / 2 + math.pi / 4 + t * .8
                    lanceta(d, c[0], c[1], a, e - 2, e + 7 * (1 - t), 2.4, FAISCA, t * 3)
        elif t < .25:
            e = r + 2 + t * 10
            for i in range(4):
                d.arc([c[0] - e, c[1] - e, c[0] + e, c[1] + e], i * 90 + 25, i * 90 + 65, fill=cor(LATAO, t * 6), width=1)
        out.append(im)
    return out + [Image.new("RGBA", (T, T))]


# ------------------------------------------------------------------ Seis Nomes: tambor, marca e letra
#: seis letras inventadas, traços numa grade 5x7 (uma por câmara)
LETRAS = (
    (((0, 6), (0, 0), (4, 2), (0, 4)),),
    (((0, 0), (4, 6)), ((4, 0), (0, 6)), ((0, 0), (4, 0))),
    (((2, 0), (2, 6)), ((0, 2), (2, 0), (4, 2)), ((1, 4), (3, 4))),
    (((4, 0), (0, 0), (0, 6), (4, 6)), ((0, 3), (3, 3))),
    (((0, 6), (2, 0), (4, 6)), ((2, 3), (2, 6))),
    (((0, 0), (4, 0), (0, 6), (4, 6)), ((1, 3), (3, 3))),
)


def letra(d, i, x, y, cor_, esc=1, larg=1):
    for tr in LETRAS[i]:
        d.line([(x + px * esc, y + py * esc) for px, py in tr], fill=cor_, width=larg)


def tambor_no_cano(T=32):
    """o tambor em volta do cano, de frente: 0 a 6 câmaras carregadas (o índice do quadro é a conta)"""
    out = []
    for n in range(7):
        im = Image.new("RGBA", (T, T))
        d = ImageDraw.Draw(im)
        c = (T / 2, T / 2)
        d.ellipse([c[0] - 11, c[1] - 11, c[0] + 11, c[1] + 11], outline=cor(LATAO, 3), width=2)
        for i in range(6):
            a = math.radians(i * 60 - 90)
            x, y = poli(c, 11, a)
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=cor(LATAO, 2), outline=cor(LATAO, 4))
            if i < n:
                d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=cor(FAISCA, 1))
                d.point((x - 1, y - 1), fill=cor(FAISCA, 0))
            else:
                d.ellipse([x - 1, y - 1, x + 1, y + 1], fill=cor(BREU, 2))
        out.append(contorno(im))
    return out + [Image.new("RGBA", (T, T))]


def nome_no_alvo(T=24):
    """a letra da bala, gravada no alvo e apagada: atlas de seis (a entidade mostra só a sua, por `fendas:longe`)"""
    def f(d, t, rng, im):
        for i in range(6):
            cx, cy = i * T + T / 2, T / 2
            if t < .3:                                # bate: faíscas em seis
                for j in range(6):
                    a = j * math.pi / 3 + .3
                    lanceta(d, cx, cy, a, 6 + t * 12, 10 + t * 8, 2, FAISCA, t * 4)
            r = 7 + 2 * min(1, t * 2)
            if t < .65:
                for j in range(6):                    # a câmara: seis arcos de latão
                    d.arc([cx - r, cy - r, cx + r, cy + r], j * 60 + 8 + t * 60, j * 60 + 48 + t * 40, fill=cor(LATAO, t * 4), width=1)
            if t < .8:
                letra(d, i, cx - 4, cy - 6, cor(FAISCA, 0 if t < .25 else 1 + t * 4), 2, 2)
            if t >= .5:                               # a letra vira cinza que sobe
                u = (t - .5) / .5
                for j in range(9):
                    x = cx - 5 + (j * 7) % 11
                    y = cy + 6 - (j * 5) % 12 - u * (4 + j % 4)
                    d.point((x, y), fill=cor(FAISCA if j % 3 == 0 else FIAPO, 2 + u * 3))
        if t >= .55:
            fura(im, (t - .55) * 2, bloco=2)
    return quadros(6 * T, T, f, 8)


def furo(T=24):
    def f(d, t, rng, im):
        c = T / 2
        for i in range(6):
            a = math.radians(i * 60 + 17)
            de, ate = 1 + t * 9, (4 + 7 * min(1, t * 2)) * (1 if i % 2 == 0 else .6)
            if ate > de and t < .9:
                lanceta(d, c, c, a, de, ate, 2 * (1 - t) + .4, FAISCA, t * 3)
        if t < .3:
            d.line([(c - 1, c), (c + 1, c)], fill=cor(FAISCA, 0))
    return quadros(T, T, f, 7, tinta=TINTA_BRASA)


#: giro da lâmina do risco em volta do eixo, para ela ficar de frente para o olho de quem atira (medido na folha)
ROLA_RISCO = 40
#: marca dos Seis Nomes: células de 32 px; colunas = 8 passos do giro (um sexto de volta), linhas = 1 a 6 balas
MARCA_T, MARCA_G = 32, 8


def marca_png():
    """o tambor visto de frente sobre o alvo: as câmaras com nome giram, as já gastas ficam escuras"""
    T = MARCA_T
    S = Image.new("RGBA", (T * MARCA_G, T * 6))
    for n in range(1, 7):
        for g in range(MARCA_G):
            im = Image.new("RGBA", (T, T))
            d = ImageDraw.Draw(im)
            c = (T / 2, T / 2)
            giro = g * math.pi / 3 / MARCA_G
            d.ellipse([c[0] - 10, c[1] - 10, c[0] + 10, c[1] + 10], outline=cor(LATAO, 2), width=1)
            for i in range(6):
                a = i * math.pi / 3 - math.pi / 2 + giro
                x, y = poli(c, 10.5, a)
                x, y = round(x), round(y)
                if i < n:
                    d.rectangle([x - 3, y - 4, x + 3, y + 4], fill=cor(LATAO, 0), outline=cor(LATAO, 2))
                    letra(d, i, x - 2, y - 3, cor(BREU, 2))
                else:
                    d.rectangle([x - 1, y - 1, x + 1, y + 1], fill=cor(LATAO, 3))
            d.polygon([(c[0], c[1] - 3), (c[0] + 3, c[1]), (c[0], c[1] + 3), (c[0] - 3, c[1])], outline=cor(LATAO, 1))
            d.point(c, fill=cor(FAISCA, 1))
            S.paste(contorno(im), (g * T, (n - 1) * T))
    return S


#: quanto a fumaça ainda tapa, quadro a quadro (pixel duro, meio transparente: o que está atrás continua à vista)
FUMO_ALFA = (215, 200, 180, 150, 120, 90, 60)
#: quadros por segundo da fumaça e quanto ela sobe a cada um (blocos)
FUMO_FPS, FUMO_SOBE = 8.24, .16


def particula_fumaca(V):
    """um tufo por partícula; o script põe cada um no seu lugar, com o meio tamanho (v.r) e a deriva para fora (v.dx, v.dz)"""
    qs = fumaca()[:-1]
    T, n = qs[0].width, len(qs)
    folha = Image.new("RGBA", (T * n, T))
    for k, q in enumerate(qs):
        folha.paste(q, (k * T, 0))
    folha.save(V.RP / "textures/particle/fendas_tp_fumaca.png")
    passo = f"math.min({n - 1}.0, math.floor(variable.particle_age * {FUMO_FPS}))"
    V.grava(V.RP / "particles/tp_fumaca.particle.json", {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": "fendas:tp_fumaca", "basic_render_parameters": {"material": "particles_blend", "texture": "textures/particle/fendas_tp_fumaca"}},
        "components": {
            "minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
            "minecraft:emitter_shape_point": {}, "minecraft:particle_lifetime_expression": {"max_lifetime": round(n / FUMO_FPS, 3)},
            "minecraft:particle_motion_parametric": {"relative_position": ["variable.dx * variable.particle_age", f"{passo} * {FUMO_SOBE}", "variable.dz * variable.particle_age"]},
            "minecraft:particle_appearance_lighting": {},
            "minecraft:particle_appearance_billboard": {"size": ["variable.r", "variable.r"], "facing_camera_mode": "lookat_xyz",
                "uv": {"texture_width": T * n, "texture_height": T, "uv": [f"{passo} * {T}.0", 0], "uv_size": [T, T]}}}}})


def particula(V):
    (V.RP / "textures/particle").mkdir(parents=True, exist_ok=True)
    particula_fumaca(V)
    marca_png().save(V.RP / "textures/particle/fendas_tp_marca.png")
    T = MARCA_T
    V.grava(V.RP / "particles/tp_marca.particle.json", {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": "fendas:tp_marca", "basic_render_parameters": {"material": "particles_alpha", "texture": "textures/particle/fendas_tp_marca"}},
        "components": {
            "minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
            "minecraft:emitter_shape_point": {}, "minecraft:particle_lifetime_expression": {"max_lifetime": 0.11},
            "minecraft:particle_appearance_billboard": {"size": [0.442, 0.442], "facing_camera_mode": "lookat_xyz",
                "uv": {"texture_width": T * MARCA_G, "texture_height": T * 6,
                       "uv": [f"math.mod(variable.g, {MARCA_G}.0) * {T}.0", f"(math.clamp(variable.n, 1.0, 6.0) - 1.0) * {T}.0"], "uv_size": [T, T]}}}}})


def registra(V):
    def novo(nome, q, dura, bones, anim=None, **k):
        EFEITOS[nome] = dict(quadros=q, mers=mers(q), tam=q[0].size, dura=dura, bones=bones, anim=anim or {"raiz": {"scale": 1.0}}, **k)

    MIRA = {"name": "mira", "parent": "raiz", "pivot": [0, 0, 0]}
    PITCH = {"mira": {"rotation": ["query.property('fendas:inclina')", 0, 0]}}

    def frente(nome, q, larg, comp, dura, planos=3):
        """deitado no rumo, a base na origem e o alto da textura para a frente"""
        W, H = q[0].size
        novo(nome, q, dura, [V.RAIZ, MIRA, {"name": "deita", "parent": "mira", "pivot": [0, 0, 0], "rotation": [90, 0, 0]}]
             + [V.pe(f"p{i}", larg, comp, W, H, i * 180 / planos, pai="deita") for i in range(planos)], PITCH, longo=True)

    def em_pe(nome, q, lado, dura, gira=(0, 90)):
        W, H = q[0].size
        novo(nome, q, dura, [V.RAIZ] + [V.pe(f"p{i}", lado, lado, W, H, g, (0, -lado / 2, 0)) for i, g in enumerate(gira)])

    def deitado(nome, q, lado, dura, y=.5):
        novo(nome, q, dura, [V.RAIZ, V.plano("a", lado, q[0].width, y=y, pai="raiz")])

    # ---- no cano (o que o attachable desenha usa só as folhas)
    for nome, q, larg, comp, dura, planos in (
            ("tp_boca", boca(24, 40, 7, .42, 3, 1.0), 8, 14, 8, 3),
            ("tp_estouro", boca(40, 56, 13, .62, 5, 1.5), 16, 24, 11, 3),
            ("tp_estocada", estocada(), 9, 34, 8, 2),
            ("tp_final", disparo_final(), 8, 20, 8, 2),
            ("tp_brasa", lamina_quente(), 4, 14, 32, 2)):
        if nome != "tp_brasa":
            brasa_no_cano(q)
        frente(nome, q, larg, comp, dura, planos)
    for nome, q, lado, dura in (("tp_po", po_no_cano(), 8, 7), ("tp_lema", lema(), 7, 5), ("tp_tambor", tambor_no_cano(), 8, 40)):
        em_pe(nome, q, lado, dura, (0,))

    # ---- Baioneta
    q = risco()
    W, H = q[0].size
    novo("tp_risco", q, 14, [V.RAIZ, {"name": "estica", "parent": "raiz", "pivot": [0, 0, 0], "cubes": [
        {"origin": [-7, .6, -16], "size": [14, 0, 16], "uv": {"up": {"uv": [W, H], "uv_size": [-W, -H]}}}]}],
        {"estica": {"scale": [1, 1, "query.property('fendas:longe')"]}}, longo=True)
    em_pe("tp_flor", flor(), 11.9, 11, (0,))

    # ---- Chão de Pólvora: a roda tem o raio do golpe (4 blocos = 64 px)
    deitado("tp_rastilho", rastilho(), 140, 6, .7)
    deitado("tp_chao", roda_acesa(), 140, 13, .9)
    n, r = 11, 52
    abre = "math.lerp(0.25, 1.0, math.sin(math.min(1.0, query.life_time * 4.0) * 90.0))"
    novo("tp_coroa", labareda(), 11, [V.RAIZ] + [V.pe(f"p{i}", 22, 18, 24, 24, -i * 360 / n, (round(r * math.sin(2 * math.pi * i / n), 2), 0, round(-r * math.cos(2 * math.pi * i / n), 2)))
                                                for i in range(n)], {"raiz": {"scale": [abre, 1.0, abre]}})
    # a fumaça em pé é partícula (particula_fumaca); aqui, só a camada rasteira, que sobe um degrau de 0,15 bloco por quadro
    def degraus(q, dura, blocos=.15):
        return [0, f"math.floor(query.life_time * {round((len(q) - 1) / (dura / 20 - .05), 2)}) * {round(blocos * 16, 2)}", 0]

    q = fumaca_chao()
    novo("tp_rasteira", q, 14, [V.RAIZ, {"name": "sobe", "parent": "raiz", "pivot": [0, 0, 0]}, V.plano("a", 140, 144, y=2, pai="sobe")],
         {"sobe": {"position": degraus(q, 14)}})
    novo("tp_subida", subida(), 8, [V.RAIZ] + [V.pe(f"p{i}", 30, 38, 64, 80, i * 90 + 20) for i in range(2)])

    # ---- Palavra Final
    q = traco()
    H = q[0].size[1]

    def chato(nome, giro, col, cols, larg):
        face = {"uv": [col + cols, H], "uv_size": [-cols, -H]}
        return {"name": nome, "parent": "estica", "pivot": [0, 0, 0], "rotation": [0, 0, giro], "cubes": [{"origin": [-larg / 2, 0, -16], "size": [larg, 0, 16], "uv": {"up": face}}]}
    # "c": de frente para o olho de quem atira (o cano fica abaixo e à direita da mira)
    novo("tp_traco", q, 9, [V.RAIZ, MIRA, {"name": "estica", "parent": "mira", "pivot": [0, 0, 0]},
                            chato("a", 0, 0, 12, 3.0), chato("b", 90, 0, 12, 3.0), chato("c", ROLA_RISCO, 12, 24, 4.0)],
         {**PITCH, "estica": {"scale": [1, 1, "query.property('fendas:longe')"]}}, longo=True)
    em_pe("tp_lacre", lacre(), 8.45, 12)
    em_pe("tp_selo", lacre(40, True, 11), 15.75, 14)

    # ---- Seis Nomes
    novo("tp_nome", nome_no_alvo(), 9, [V.RAIZ] + [{"name": f"l{i}", "parent": "raiz", "pivot": [0, 0, 0], "cubes": [
        {"origin": [-7, -7, 0], "size": [14, 14, 0], "uv": {"north": {"uv": [i * 24, 0], "uv_size": [24, 24]}}}]} for i in range(6)],
        {f"l{i}": {"scale": f"(math.abs(query.property('fendas:longe') - {i}.0) < 0.5) ? 1.0 : 0.0"} for i in range(6)}, longo=True)
    em_pe("tp_furo", furo(), 12, 7)
    # a marca e a fumaça são partículas: gravadas uma vez, na montagem de verdade, não na folha de revisão
    if V.__name__ == "__main__" and len(sys.argv) == 1:
        particula(V)
