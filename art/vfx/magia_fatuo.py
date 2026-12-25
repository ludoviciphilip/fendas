"""Fogos-Fátuos (src/magia/fatuo.ts): a luz do brejo que voa (laço de 8 quadros) e o estouro dela (12 ticks).

A luz são duas folhas cruzadas num só atlas por quadro: o perfil (cabeça na frente, língua que sobe para trás) e o
disco de frente/costas (o que se vê de quem lançou). Nada deitado: virava um prato ou um par de asas sob a chama. O rostinho são dois vazios escuros que vêm e vão."""
import math
import numpy as np
from PIL import Image

TAU = math.tau
# coração quase branco -> verde-azulado -> esmeralda -> borda funda (segura o desenho contra o céu claro)
FATUO = ["f6fffb", "c4ffe8", "6cf7cf", "22dca4", "0fac74", "086647"]
VAZIO, VULTO = "05291f", "137a5c"


def _cor(c):
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def _pinta(calor, borda=True):
    """calor 0..1 (0 = vazio) -> pixels duros; `borda` escurece o contorno de 1 px por dentro"""
    pal = np.array([_cor(c) for c in FATUO], np.uint8)
    out = pal[np.clip(((1 - calor) * len(FATUO)).astype(int), 0, len(FATUO) - 1)]
    m = calor > 0
    if borda:
        p = np.pad(m, 1)
        dentro = m & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
        out[m & ~dentro & (calor < .72)] = _cor(FATUO[-1])
    out[~m] = 0
    return out


def _grade(w, h, x0, x1, y0, y1):
    """coordenadas de modelo do centro de cada pixel; a linha 0 é o alto (y1)"""
    j, i = np.mgrid[0:h, 0:w] + .5
    return x0 + i / w * (x1 - x0), y1 - j / h * (y1 - y0)


def _ruido(seed, ny, nx):
    return np.random.default_rng(seed).random((ny, nx))


def _lingua(calor, X, Y, base, ponta, larg, curva, v):
    """língua de fogo de `base` até `ponta`, afinando, com barriga de lado"""
    bx, by = base
    dx, dy = ponta[0] - bx, ponta[1] - by
    l2 = dx * dx + dy * dy
    u = np.clip(((X - bx) * dx + (Y - by) * dy) / l2, 0, 1)
    l = math.sqrt(l2)
    px = bx + dx * u - dy / l * curva * np.sin(u * math.pi)
    py = by + dy * u + dx / l * curva * np.sin(u * math.pi)
    d = np.hypot(X - px, Y - py) / np.maximum(larg * (1 - u) ** .8, .05)
    return np.maximum(calor, np.where(d < 1, v - .22 * d - .16 * u, 0))


def _rosto(img, forca, dx=0, dy=0):
    """rostinho travesso em pixels, centrado na folha em (cx, cy): olhos puxados para cima e um riso torto"""
    olhos = {2: ["##.....##", "###...###", ".##...##."], 1: [".........", "##.....##", ".#.....#."]}
    if not forca:
        return
    cx, cy = dx, dy
    for j, linha in enumerate(olhos[forca]):
        for i, c in enumerate(linha):
            if c == "#":
                img[cy + j - 2, cx + i - 4] = _cor(VAZIO)
    if forca == 2:
        for i, j in ((-3, 3), (-2, 4), (-1, 3), (0, 4), (1, 3), (2, 4), (3, 3)):
            img[cy + j, cx + i] = _cor(VAZIO if i in (-2, 2) else VULTO)


def chama(N=8):
    # quanto do rostinho se percebe em cada quadro, e o tremor dele
    ROSTO = [(2, 0, 0), (2, 0, 0), (1, 0, -1), (0, 0, 0), (1, 0, 0), (2, 0, -1), (0, 0, 0), (1, 0, 0)]
    rasga = _ruido(5, 14, 12)
    quadros = []
    for k in range(N):
        p = k / N
        s_ = lambda f, m=1: math.sin(TAU * (p * m + f))
        atlas = np.zeros((28, 76, 4), np.uint8)

        # ---------------- perfil: u cresce para trás; s = distância atrás da cabeça ----------------
        S, Y = _grade(48, 28, -6, 18, -6, 8)
        L = 14.0
        u = np.clip(S / L, 0, 1)
        yc = 4.2 * u ** 1.6 + np.sin(TAU * (S / 9 - p)) * 1.1 * u
        w = 4.3 * (1 - u) ** .75 * (1 + .24 * np.sin(TAU * (S / 4.5 - p * 2)) * np.minimum(1, u * 3))
        d = np.abs(Y - yc) / np.maximum(w, .05)
        rabo = np.where((S >= 0) & (S < L) & (d < 1), .86 - .42 * d - .46 * u, 0)
        cab = np.hypot(S / 4.3, Y / np.where(Y > 0, 4.6, 4.1))
        calor = np.maximum(rabo, np.where(cab < 1, .82 - .5 * cab, 0))
        veio = (np.sin(TAU * (S / 6 - p) + Y * 1.1) > .72) & (cab > .55) & (calor > .3)
        calor = np.where(veio, calor - .2, calor)
        for (bx, by), (px, py), lg, cv, f in (((-.5, 2.6), (4.6, 7.0), 2.2, .9, 0), ((2.2, 2.6), (9.5, 6.6), 1.7, -.8, .37), ((1.5, -2.4), (8.5, -1.8), 1.5, .7, .68)):
            calor = _lingua(calor, S, Y, (bx, by), (px + 1.1 * s_(f), py + .9 * s_(f + .25)), lg, cv + .5 * s_(f + .5), .66)
        # o fim se rasga em fiapos que correm para trás
        n = rasga[np.clip(((Y - yc + 7)).astype(int), 0, 13), (((S - p * 12) % 12)).astype(int) % 12]
        calor = np.where((S > 6) & (n < (S - 6) / 11), 0, calor)
        for i in range(3):  # brasas soltas do rastro
            f = (p + i / 3) % 1
            bs, by = 10 + 7.5 * f, (3.6, 1.2, 5.6)[i] + 1.6 * f + math.sin(f * 5 + i) * .6
            r = 1.15 * (1 - f) + .3
            calor = np.where(np.abs(S - bs) / 1.5 + np.abs(Y - by) < r, .62 - .25 * f, calor)
        coracao = np.hypot((S + .2 - np.maximum(Y, 0) * .15) / 2.6, (Y + .3) / 2.4)
        calor = np.where(coracao < 1, 1.0 - .3 * coracao, calor)
        lado = _pinta(np.clip(calor, 0, 1))
        _rosto(lado, ROSTO[k][0], 12, 16 + ROSTO[k][2])
        atlas[0:28, 0:48] = lado

        # ---------------- disco: a chama vista de costas/frente, com as línguas para o alto ----------------
        X, Y = _grade(28, 28, -7, 7, -6, 8)
        a = np.arctan2(Y, X)
        r = np.hypot(X, Y) / (4.25 * (1 + .09 * np.sin(a * 5 + TAU * p) + .06 * np.sin(a * 3 - TAU * p * 2)))
        calor = np.where(r < 1, .84 - .52 * r, 0)
        veio = (np.sin(r * 9 - TAU * p + a * 2) > .72) & (r > .55) & (r < 1)
        calor = np.where(veio, calor - .2, calor)
        for (bx, by), (px, py), lg, cv, f in (((0, 2.0), (.3, 7.3), 2.7, .9, 0), ((-2.4, 1.6), (-4.8, 5.4), 1.9, -.8, .3),
                                               ((2.4, 1.6), (4.9, 4.8), 1.9, .8, .62), ((-3.0, -.6), (-6.2, 1.4), 1.3, -.5, .8), ((3.0, -.6), (6.1, .9), 1.3, .5, .15)):
            calor = _lingua(calor, X, Y, (bx, by), (px + 1.0 * s_(f), py + .8 * s_(f + .3)), lg, cv + .8 * s_(f + .55), .66)
        for i in range(2):  # pingo de fogo que se solta por cima
            f = (p + i / 2) % 1
            bx, by = (-2.6, 2.4)[i] + math.sin(f * 4 + i) * .8, 5.0 + 2.6 * f
            calor = np.where(np.abs(X - bx) + np.abs(Y - by) / 1.6 < 1.1 * (1 - f) + .25, .55, calor)
        coracao = np.hypot(X / 2.6, (Y + .5) / 2.4)
        calor = np.where(coracao < 1, 1.0 - .3 * coracao, calor)
        disco = _pinta(np.clip(calor, 0, 1))
        _rosto(disco, ROSTO[k][0], 14, 16 + ROSTO[k][2])
        atlas[0:28, 48:76] = disco

        quadros.append(Image.fromarray(atlas))
    return quadros


def estouro(N=12):
    """atlas 192x96 por tick: clarão (0..64), língua em espiral (64..96) e brasas que caem (96..192)"""
    rng = np.random.default_rng(29)
    rasga = _ruido(31, 48, 48).repeat(2, 0).repeat(2, 1)
    dentes = rng.random(13)
    brasas = [(rng.uniform(0, TAU), rng.uniform(.4, 1.0), rng.uniform(.8, 1.7), rng.uniform(-.2, 1.0)) for _ in range(34)]
    quadros = []
    for k in range(N - 1):
        atlas = np.zeros((96, 192, 4), np.uint8)
        # ---------------- clarão: cheio nos ticks 0-1, oco no 2, fiapos no 4 ----------------
        if k <= 4:
            X, Y = _grade(64, 64, -32, 32, -32, 32)
            a, r = np.arctan2(Y, X), np.hypot(X, Y)
            R = (19, 27, 30, 31, 32)[k]
            oco = (0, 0, 12, 22, 28)[k]
            pontas = np.interp((a / TAU % 1) * 13, np.arange(14), np.append(dentes, dentes[0]))
            borda = R * (.5 + .5 * pontas + .16 * np.sin(a * 7 + k * 1.7))
            torto = oco * (1 + .25 * np.sin(a * 5 + 2 + k))
            f = np.clip((r - torto) / np.maximum(borda - torto, 1), 0, 1)
            calor = np.where((r <= borda) & (r >= torto), (1.0, 1.0, .86, .66, .5)[k] - f * (.3, .62, .6, .42, .3)[k], 0)
            if k <= 2:  # o miolo branco do susto
                calor = np.where(r < (10, 12, 0)[k], 1.0, calor)
            calor = np.where(rasga[:64, :64] < (0, 0, .2, .5, .72)[k], 0, calor)
            if k >= 3:  # os restos do clarão sobem: nada de aro rente ao chão
                calor = np.where(Y < -8, 0, calor)
            atlas[0:64, 0:64] = _pinta(np.clip(calor, 0, 1), borda=k > 1)
        # ---------------- língua que sobe torcendo, com duas pontas de lado ----------------
        if k <= 9:
            X, Y = _grade(32, 64, -8, 8, 0, 32)
            alto = (9, 18, 26, 30, 31, 31, 31, 31, 31, 31)[k]
            pe = (0, 0, 0, 1, 3, 6, 10, 15, 20, 25)[k]
            v = np.clip((Y - pe) / max(alto - pe, 1), 0, 1)
            xc = -3 + 7 * v ** 1.8 + np.sin(v * 8 - k * 1.1) * 1.9 * (1 - v * .4)
            w = (5.0, 5.4, 5.2, 4.8, 4.2, 3.6, 3.0, 2.4, 1.9, 1.4)[k] * np.sin(np.clip(v * .78 + .18, 0, 1) * math.pi) ** .9 * (1 - .4 * v)
            w = w * (1 + .3 * np.sin(v * 21 - k * 2.2))
            d = np.abs(X - xc) / np.maximum(w, .05)
            calor = np.where((Y >= pe) & (Y <= alto) & (d < 1), .92 - .55 * d - .34 * v - .035 * k, 0)
            vao = max(alto - pe, 4)
            for u0, dx, sobe, lg in ((.12, -5.5, .36, 2.0), (.36, 5.5, .3, 1.7), (.6, -4.5, .24, 1.2)):
                bx = -3 + 7 * u0 ** 1.8 + math.sin(u0 * 8 - k * 1.1) * 1.9 * (1 - u0 * .4)
                calor = _lingua(calor, X, Y, (bx, pe + vao * u0), (bx + dx + math.sin(k * 1.7 + dx), pe + vao * (u0 + sobe)), lg, -dx * .25, .62 - .03 * k)
            n = rasga[((np.arange(64) + k * 5) % 96)][:, :32]
            calor = np.where(n < max(0, k - 3) * .11, 0, calor)
            atlas[0:64, 64:96] = _pinta(np.clip(calor, 0, 1))
        # ---------------- brasas: gotas que saem juntas, sobem um nada e caem, o risco ficando para cima ----------------
        if k >= 2:
            X, Y = _grade(96, 96, -32, 32, -32, 32)
            calor = np.zeros((96, 96))
            t = k / (N - 2)
            for i, (a, d, g, vy) in enumerate(brasas):
                if k >= 7 and i % 3 == 0 or k >= 9 and i % 2:
                    continue
                anda = 28 * d * (1 - (1 - min(1, t * 1.5)) ** 2.4)
                x = math.cos(a) * anda
                y = math.sin(a) * anda * .6 + 3 + vy * 10 * t - 24 * t * t
                g *= 1.2 - .55 * t
                cauda = g * (1.5 + 3.5 * t)
                alto = np.clip((Y - y) / cauda, 0, 1)
                calor = np.where((Y > y) & (Y < y + cauda) & (np.abs(X - x + math.cos(a) * alto * 1.5 * (1 - t)) < g * .65 * (1 - alto) + .15), .42 - .15 * alto, calor)
                m = np.hypot(X - x, Y - y)
                calor = np.where(m < g, .8 - .25 * t - .15 * (i % 2), calor)
                calor = np.where(m < g * .5, 1.0 - .35 * t, calor)
            atlas[0:96, 96:192] = _pinta(calor, borda=False)
        quadros.append(Image.fromarray(atlas))
    return quadros + [Image.new("RGBA", (192, 96))]


def _face(u, v, w, h):
    return {"uv": [u, v], "uv_size": [w, h]}


def efeitos(V):
    R = V.RAIZ

    def osso(nome, pai, giro=(0, 0, 0), cubo=None, pivo=(0, 0, 0)):
        b = {"name": nome, "parent": pai, "pivot": list(pivo), "rotation": list(giro)}
        if cubo:
            b["cubes"] = [cubo]
        return b

    # a luz: frente = -Z; `mira` segue a subida e descida do voo
    voando = [R, osso("mira", "raiz"), osso("chama", "mira"),
              osso("lado", "chama", cubo={"origin": [0, -6, -6], "size": [0, 14, 9], "uv": {"west": _face(0, 0, 18, 28)}}),
              osso("lado_r", "chama", cubo={"origin": [0, -6, 3], "size": [0, 14, 15], "uv": {"west": _face(18, 0, 30, 28)}}, pivo=(0, 0, 3)),
              osso("disco", "chama", cubo={"origin": [-7, -6, 0], "size": [14, 14, 0], "uv": {"north": _face(48, 0, 28, 28)}})]
    estica = {"scale": [1.0, 1.0, "math.clamp((query.life_time - 0.12) * 3.3, 0.05, 1.0)"]}
    anim_voando = {"raiz": {"scale": "math.min(1.0, 0.3 + query.life_time * 3.5)"},
                   "mira": {"rotation": ["query.property('fendas:inclina')", 0, 0]},
                   "lado_r": estica,
                   "chama": {"scale": ["1.0 + math.sin(query.life_time * 1300.0) * 0.06", "1.0 + math.sin(query.life_time * 1900.0) * 0.08", 1.0]}}

    # o estouro: clarão em três folhas, seis línguas em escada que giram abrindo, brasas em duas folhas
    boom = [R] + [osso(f"c{i}", "raiz", (0, i * 60 + 10, 0), {"origin": [-24, -24, 0], "size": [48, 48, 0], "uv": {"north": _face(0, 0, 64, 64)}}) for i in range(3)]
    boom.append(osso("espiral", "raiz"))
    for i in range(6):
        boom.append(osso(f"l{i}", "espiral", (0, i * 60, 0)))
        raio, y = 16 + (i % 3) * 4, -15 + i * 2.6
        boom.append(osso(f"t{i}", f"l{i}", cubo={"origin": [-7, y, -raio], "size": [14, 28 - (i % 2) * 5, 0], "uv": {"north": _face(64, 0, 32, 64)}}))
    boom += [osso(f"b{i}", "raiz", (0, i * 90 + 35, 0), {"origin": [-32, -32, 0], "size": [64, 64, 0], "uv": {"north": _face(96, 0, 96, 96)}}) for i in range(2)]
    anim_boom = {"espiral": {"rotation": [0, "query.life_time * 520.0", 0],
                             "scale": "math.min(1.15, 0.3 + query.life_time * 5.5)",
                             "position": [0, "query.life_time * 20.0", 0]}}
    return {
        "mg_fatuo": dict(quadros=chama(), laco=12, tam=(76, 28), dura=44, longo=True, bones=voando, anim=anim_voando),
        "mg_fatuo_estoura": dict(quadros=estouro(), tam=(192, 96), dura=12, bones=boom, anim=anim_boom),
    }
