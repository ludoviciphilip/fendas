"""Véu de Aprendiz (magia/veu.ts): gaze pérola azulada que cai como sino em volta do corpo, com uma fita de ouro pálido
nas costas por golpe que ainda segura. Translúcido de verdade (entity_alphablend, aceso sozinho).
mg_veu_1..3 (laço), mg_veu_golpe (uma fita se solta) e mg_veu_estoura (a gaze se rasga em lascas).

A entidade vira junto com quem a veste: as costas do modelo são +z. A borda de cima fica em 20 px (olho a 25,9) para,
olhando para a frente em 1ª pessoa, nada passar dos 10% de baixo da tela."""
import importlib.util, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

_s = importlib.util.spec_from_file_location("mg_comum", Path(__file__).with_name("mg_comum.py"))
_c = importlib.util.module_from_spec(_s); _s.loader.exec_module(_c)

N = 8
LADOS = 10
FAIXA, FITA, H = 20, 8, 44                  # texels: coluna de cada pano, fita, altura
W = FAIXA * LADOS + FITA
ALTO, MEIO = 20.0, 11.0                     # px do modelo
R_BASE, R_MEIO, R_TOPO = 14.5, 13.5, 10.0   # o sino: distância de cada face ao centro
TAN = math.tan(math.pi / LADOS)
LINHAS = int(ALTO * 2)                      # 2 texels por px de altura
CORTE = int((ALTO - MEIO) * 2)              # linha onde o pano de cima vira o de baixo
AB = 52                                     # graus entre as fitas


def raio(h):
    return np.where(h < MEIO, R_BASE + (R_MEIO - R_BASE) * h / MEIO, R_MEIO + (R_TOPO - R_MEIO) * (h - MEIO) / (ALTO - MEIO))


def _rgba(cor, a):
    a = np.clip(np.round(a / 8) * 8, 0, 255)
    return Image.fromarray(np.dstack([np.clip(cor, 0, 255), a]).astype(np.uint8))


def pano(k, forca=1.0, rasgo=0.0, lascas=0.0):
    """a volta inteira do véu, contínua de uma face para a outra; `forca` acende, `rasgo` abre buracos"""
    fase = k / N * math.tau
    v, u = np.mgrid[0:LINHAS, 0:FAIXA * LADOS].astype(float)
    h = ALTO - (v + .5) / 2                                     # altura no modelo
    col = (u % FAIXA) + .5 - FAIXA / 2                          # posição na face, -10..10
    r_face = np.where(h < MEIO, R_BASE, R_MEIO)
    x = col / (FAIXA / 2) * r_face / raio(h)                    # a face afina para cima: aperta o desenho junto
    dentro = np.abs(x) <= 1.02
    i = u // FAIXA
    fi = (i + .5 + np.clip(x, -1, 1) * .5) / LADOS * math.tau   # ângulo na volta: igual dos dois lados da emenda
    # dobras que caem do alto e abrem para baixo, balançando devagar
    d = np.sin(9 * fi + .7 * np.sin(h * .24 + 2 * fi) + .45 * math.sin(fase) * np.sin(2 * fi + h * .1))
    crista, vale = np.clip(d, 0, 1) ** 3, np.clip(-d, 0, 1) ** 2
    a = 48 + 80 * crista + 30 * vale + 14 * np.clip((6 - h) / 6, 0, 1)
    cor = np.empty(h.shape + (3,))
    cor[:] = (200, 219, 248)
    cor += crista[..., None] * np.array((48, 32, 7)) - vale[..., None] * np.array((34, 28, 16))
    # um brilho largo atravessa o tecido
    onda = (fi / math.tau * 2 + h / 40 - k / N) % 1
    luz = np.clip(1 - np.abs(onda - .08) / .08, 0, 1)
    a += 22 * luz; cor += 30 * luz[..., None]
    # borda de cima em festão, um fio claro
    topo = ALTO - 1.1 * (.5 - .5 * np.cos(10 * fi))
    rim = h > topo - .7
    a[rim] = 144; cor[rim] = (232, 242, 255)
    a[h > topo] = 0
    # barra torta e desfiada
    barra = 2.4 + 1.1 * np.sin(5 * fi + .4) + .6 * np.sin(13 * fi)
    bainha = (h >= barra) & (h < barra + .9)
    a[bainha] = 150; cor[bainha] = (232, 242, 255)
    fios = np.random.default_rng(11).random(FAIXA * LADOS)
    sobra = np.where(fios < .42, .6 + fios * 5, 0.0)[u.astype(int)]
    a[h < barra] = 0
    fio = (h < barra) & (h > barra - sobra)
    a[fio] = 128; cor[fio] = (206, 222, 250)
    # o remendo do aprendiz, com pontos tortos
    px, py = u - FAIXA * 2.5, v - 26 - (u - FAIXA * 2.5) * .12
    remendo = (np.abs(px) <= 6) & (np.abs(py) <= 5)
    a[remendo] += 38
    borda = remendo & ((np.abs(px) > 4.6) | (np.abs(py) > 3.8)) & (((u + v) // 2) % 2 == 0)
    a[borda] = 210; cor[borda] = (250, 252, 255)
    a = np.where(dentro, a * forca, 0)
    if rasgo:
        ru = np.random.default_rng(23).random((16, 64))
        a = np.where(ru[((v + u % 7) // 5).astype(int) % 16, ((u + v // 3) // 4).astype(int) % 64] < rasgo, 0, a)
    q = _rgba(cor, a)
    if lascas:
        d_ = ImageDraw.Draw(q)
        rng = np.random.default_rng(31)
        for _ in range(34):
            cx, cy = rng.uniform(4, FAIXA * LADOS - 4), rng.uniform(5, LINHAS - 9) + lascas * 7
            ang, s = rng.uniform(0, math.tau) + lascas * 4, 4.2 * (1 - lascas * .6)
            d_.polygon([(cx + math.cos(ang + t) * s * m, cy + math.sin(ang + t) * s * m) for t, m in ((0, 1.3), (2.3, .7), (4.1, .9))],
                       fill=(246, 251, 255, int(235 * (1 - lascas * .7))))
    return q


def fita(k, forca=1.0):
    """tira estreita de tecido ouro pálido, duas pontas soltas embaixo e um brilho pequeno no alto"""
    a, cor = np.zeros((H, FITA)), np.zeros((H, FITA, 3))
    fim = int((ALTO - 5) * 2)
    for y in range(3, fim + 6):
        x0 = 2 + int(round(math.sin(y * .15 - k / N * math.tau) * .8 * min(1.0, y / 14)))
        if y < fim:
            for dx, c in ((0, (250, 236, 192)), (1, (236, 214, 152)), (2, (230, 206, 142)), (3, (204, 180, 124))):
                a[y, x0 + dx], cor[y, x0 + dx] = 238, c
        else:
            for x in ((x0 - 1, x0 + 3) if y < fim + 3 else (x0 - 1,)):
                if 0 <= x < FITA:
                    a[y, x], cor[y, x] = 200, (232, 206, 140)
    g = 3 if k % 4 < 2 else 2                                   # o brilho da ponta pulsa
    for d in range(-g, g + 1):
        for y, x in ((3 + d, 3), (3 + d, 4), (3, 3 + d), (3, 4 + d)):
            if 0 <= y < H and 0 <= x < FITA:
                a[y, x], cor[y, x] = 255, (255, 250, 226)
    return _rgba(cor, a * forca)


def atlas(p, f=None):
    q = Image.new("RGBA", (W, H))
    q.paste(p, (0, 0))
    if f is not None:
        q.paste(f, (FAIXA * LADOS, 0))
    return q


def _placa(nome, pai, larg, y0, r0, y1, r1, u, v, du, dv):
    """face inclinada de (y0, distância r0) até (y1, r1), na frente do osso pai"""
    alt = math.hypot(y1 - y0, r0 - r1)
    return {"name": nome, "parent": pai, "pivot": [0, y0, -r0], "rotation": [-math.degrees(math.atan2(r0 - r1, y1 - y0)), 0, 0],
            "cubes": [{"origin": [-larg / 2, y0, -r0], "size": [round(larg, 3), round(alt, 3), 0], "uv": {"north": {"uv": [u, v], "uv_size": [du, dv]}}}]}


def panos(K, ossos):
    for i in range(LADOS):
        ossos.append(K.osso(f"r{i}", "g", (0, 0, 0), (0, i * 360 / LADOS, 0)))
        ossos.append(_placa(f"a{i}", f"r{i}", 2 * R_BASE * TAN, 0, R_BASE, MEIO, R_MEIO, i * FAIXA, CORTE, FAIXA, LINHAS - CORTE))
        ossos.append(_placa(f"b{i}", f"r{i}", 2 * R_MEIO * TAN, MEIO, R_MEIO, ALTO, R_TOPO, i * FAIXA, 0, FAIXA, CORTE))


def uma_fita(K, ossos, nome, graus, fora=.9):
    """a fita acompanha o sino por fora; `graus` a partir das costas"""
    u = FAIXA * LADOS
    r5 = float(raio(np.array(5.0)))
    ossos.append(K.osso(nome, "g", (0, 0, 0), (0, 180 + graus, 0)))
    ossos.append(_placa(f"{nome}a", nome, 2.6, 5, r5 + fora, MEIO, R_MEIO + fora, u, CORTE, FITA, int((ALTO - 5) * 2) + 6 - CORTE))
    ossos.append(_placa(f"{nome}b", nome, 2.6, MEIO, R_MEIO + fora, ALTO, R_TOPO + fora, u, 0, FITA, CORTE))


def efeitos(V):
    K = _c.carrega(V)
    E = {}
    comum = dict(tam=(W, H), material="entity_alphablend", claro=True)
    respira = "1.0 + math.sin(query.life_time * 110.0) * 0.015"
    for n, onde in ((1, (0,)), (2, (-30, 30)), (3, (-AB, 0, AB))):
        ossos = [K.V.RAIZ, K.osso("g")]
        panos(K, ossos)
        for j, graus in enumerate(onde):
            uma_fita(K, ossos, f"f{j}", graus)
        E[f"mg_veu_{n}"] = dict(comum, quadros=[atlas(pano(k), fita(k)) for k in range(N)], laco=6, dura=420, bones=ossos,
                                anim={"raiz": {"scale": "math.min(1.0, 0.75 + query.life_time * 1.2)"}, "g": {"scale": [respira, 1.0, respira]}})

    # golpe: a gaze acende e uma fita se solta
    ossos = [K.V.RAIZ, K.osso("g")]
    panos(K, ossos)
    uma_fita(K, ossos, "f0", AB, 1.6)
    queda = {"position": [0, "-query.life_time * 18.0", "-query.life_time * 10.0"]}
    E["mg_veu_golpe"] = dict(comum, quadros=K.fim([atlas(pano(k, forca=(1.9, 1.55, 1.25, 1.05, .9)[k]), fita(k * 2, forca=(1, 1, .75, .5, .25)[k])) for k in range(5)]),
                             dura=9, bones=ossos, anim={"raiz": {"scale": 1.0}, "f0a": queda, "f0b": queda})

    # estouro: a gaze se abre em lascas claras que caem
    ossos = [K.V.RAIZ, K.osso("g")]
    panos(K, ossos)
    anim = {"raiz": {"scale": 1.0}}
    for i in range(LADOS):
        for p in "ab":
            anim[f"{p}{i}"] = {"position": [0, "-query.life_time * 9.0", "-query.life_time * 16.0"]}
    q = [atlas(pano(k, forca=max(0.0, 1.5 - u * 1.6), rasgo=min(1.0, .12 + u * .95), lascas=u)) for k, u in enumerate(np.linspace(0, 1, 9))]
    E["mg_veu_estoura"] = dict(comum, quadros=K.fim(q), dura=13, bones=ossos, anim=anim)
    return E
