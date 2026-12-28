#!/usr/bin/env python3
"""Grimório (0.15.47): o livro que abre flutuando (src/magia/grimorio.ts move por script) e os ícones dos dois itens.

Alvo: docs/concept/magia_mundo/grimorio_escolhido.webp. Caixas com um pedaço próprio do atlas por face, a 1 texel por
unidade (a lua, a 2). Frente = -Z (virada para quem lê); -x fica à esquerda de quem olha de frente.

Brilho: a base leva texture_set com o verde do MER só na lua (é o que acende no Vibrant Visuals, docs/BRILHO.md); o
segundo passe, com o mesmo MER, serve a quem joga sem ele.
"""
import json
import math
import os
import random
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("FENDAS_ADDON_ROOT", HERE.parent))
BP, RP = ROOT / "BP", ROOT / "RP"
NOME = "grimorio_livro"
TEX = f"textures/entity/{NOME}"
LADO = 128
ESCALA = 0.48  # o modelo tem 2x a resolução do tamanho em jogo (cerca de 0,85 bloco aberto)
ALFA_LUZ = 12  # no entity_emissive_alpha brilha na proporção da transparência

COURO, COURO_ESC, COURO_CLARO = (78, 42, 104), (49, 26, 70), (112, 66, 146)
BRONZE, BRONZE_ESC, BRONZE_CLARO = (170, 118, 46), (108, 72, 28), (222, 170, 78)
CREME, CREME_ESC, CREME_CLARO, TINTA = (232, 217, 176), (184, 160, 114), (246, 236, 202), (138, 112, 80)
FITAS = {"vermelha": (186, 34, 48), "azul": (58, 70, 190), "turquesa": (28, 148, 152), "laranja": (208, 104, 38), "amarela": (224, 172, 40)}

atlas = Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0))
mer = Image.new("RGBA", (LADO, LADO), (0, 0, 255, 255))  # R metal, G emissivo, B rugosidade
luz = Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0))
_prat = [0, 0, 0]  # x, y, altura da prateleira
rnd = random.Random(47)


def reserva(w, h):
    if _prat[0] + w > LADO:
        _prat[0], _prat[1], _prat[2] = 0, _prat[1] + _prat[2] + 1, 0
    if _prat[1] + h > LADO:
        raise SystemExit("grimorio: atlas cheio")
    u, v = _prat[0], _prat[1]
    _prat[0] += w + 1
    _prat[2] = max(_prat[2], h)
    return u, v


_feitos = {}


def pinta(w, h, fn, chave=None):
    """fn(x, y, w, h) -> (cor, metal, emissivo, rugosidade) ou None (vazio); faces iguais dividem o mesmo pedaço"""
    if chave and (chave, w, h) in _feitos:
        return _feitos[(chave, w, h)]
    u, v = reserva(w, h)
    for y in range(h):
        for x in range(w):
            r = fn(x, y, w, h)
            if r is None:
                continue
            cor, metal, emite, rug = r
            atlas.putpixel((u + x, v + y), (*cor, 255))
            mer.putpixel((u + x, v + y), (metal, emite, rug, 255))
            if emite:
                luz.putpixel((u + x, v + y), (*cor, ALFA_LUZ))
    face = {"uv": [u, v], "uv_size": [w, h]}
    if chave:
        _feitos[(chave, w, h)] = face
    return face


def tom(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


# ---------------------------------------------------------------- pintores
def couro(x, y, w, h):
    borda = x in (0, w - 1) or y in (0, h - 1)
    c = COURO_ESC if borda else COURO
    if not borda and (x * 7 + y * 13) % 17 == 0:
        c = tom(COURO, 1.14)
    return c, 0, 0, 200


def couro_fora(x, y, w, h):
    """capa por fora: moldura dupla gravada"""
    if x in (0, w - 1) or y in (0, h - 1):
        return COURO_ESC, 0, 0, 200
    if (x in (2, w - 3) and 2 <= y <= h - 3) or (y in (2, h - 3) and 2 <= x <= w - 3):
        return BRONZE_ESC, 150, 0, 110
    if (x in (3, w - 4) and 3 <= y <= h - 4) or (y in (3, h - 4) and 3 <= x <= w - 4):
        return COURO_CLARO, 0, 0, 190
    return couro(x, y, w, h)


def bronze(x, y, w, h):
    c = BRONZE_CLARO if (x == 0 or y == 0) else BRONZE_ESC if (x == w - 1 or y == h - 1) else BRONZE
    return c, 210, 0, 80


def folhas(x, y, w, h):
    """o corte do miolo: folha sobre folha, irregular"""
    faixa = (y if w >= h else x)
    c = (CREME, CREME_ESC, CREME_CLARO)[(faixa * 2 + (x * 5 + y * 3) % 7 // 5) % 3]
    return c, 0, 0, 240


def pagina(lado):
    """linhas de tinta: traços soltos de comprimento desigual, nunca ligados entre si (não podem parecer letra nem número)"""
    marcas = {}

    def fn(x, y, w, h):
        if not marcas:
            for ly in range(3, h - 2, 2):
                cx = 2 + rnd.randrange(2)
                while cx < w - 2:
                    n = rnd.choice((2, 2, 3, 4))
                    for k in range(n):
                        if cx + k < w - 2:
                            marcas[(cx + k, ly)] = tom(TINTA, rnd.choice((0.92, 1.0, 1.14)))
                    cx += n + rnd.choice((1, 2))
            marcas[(-1, -1)] = TINTA
        dobra = x >= w - 2 if lado < 0 else x <= 1  # a sombra da costura
        base = CREME_ESC if dobra else CREME_CLARO if (x * 11 + y * 5) % 23 == 0 else CREME
        if (x, y) in marcas and not dobra:
            return marcas[(x, y)], 0, 0, 240
        if x in (0, w - 1) and (y * 7) % 5 == 0:
            base = CREME_ESC
        return base, 0, 0, 240

    return fn


def fita(nome):
    c = FITAS[nome]

    def fn(x, y, w, h):
        f = 1.22 if x == 0 else 0.78 if x == w - 1 and w > 1 else 1.0
        if (y % 4) == 3:
            f *= 0.86
        return tom(c, f), 0, 0, 170

    return fn


def aro(x, y, w, h):
    """janela redonda: anel de bronze com o fundo escuro"""
    d = math.hypot(x + 0.5 - w / 2, y + 0.5 - h / 2) / (w / 2)
    if d > 1.02:
        return None
    if d > 0.74:
        return (BRONZE_CLARO if x + y < w * 0.9 else BRONZE_ESC if x + y > w * 1.15 else BRONZE), 210, 0, 80
    return (26, 14, 44), 0, 0, 220


def disco(fase):
    """0 cheia, 1 minguante (acesa à esquerda), 2 nova, 3 crescente (acesa à direita)"""

    def fn(x, y, w, h):
        px, py = x + 0.5 - w / 2, y + 0.5 - h / 2
        d = math.hypot(px, py) / (w / 2)
        if d > 1.02:
            return None
        cratera = (x, y) in ((3, 3), (4, 3), (3, 4), (6, 6), (7, 6), (6, 7), (3, 7), (7, 3))
        claro = (196, 220, 238) if cratera else (236, 248, 255)
        if fase == 2:
            return ((132, 150, 205), 0, 110, 120) if d > 0.74 else ((38, 30, 66), 0, 14, 200)
        if fase in (1, 3):
            lado = -1 if fase == 1 else 1
            sombra = math.hypot(px + lado * w * 0.30, py) / (w / 2) < 0.92
            if sombra:
                return (44, 38, 78), 0, 10, 200
        return claro, 0, 255, 120

    return fn


# ---------------------------------------------------------------- geometria
def caixa(x0, x1, y0, y1, z0, z1, frente, fundo=None, lados=None, chave=None):
    w, h, d = x1 - x0, y1 - y0, z1 - z0
    t = lambda v: max(1, int(math.ceil(v - 1e-6)))
    fundo, lados = fundo or frente, lados or frente
    k = lambda n: f"{chave}:{n}" if chave else None
    return {"origin": [round(x0, 3), round(y0, 3), round(z0, 3)], "size": [round(w, 3), round(h, 3), round(d, 3)], "uv": {
        "north": pinta(t(w), t(h), frente, k("n")), "south": pinta(t(w), t(h), fundo, k("s")),
        "east": pinta(t(d), t(h), lados, k("l")), "west": pinta(t(d), t(h), lados, k("l")),
        "up": pinta(t(w), t(d), lados, k("t")), "down": pinta(t(w), t(d), lados, k("t"))}}


def placa(cx, cy, z, lado, texels, fn, face, chave):
    f = pinta(texels, texels, fn, chave)
    return {"origin": [cx - lado / 2, cy - lado / 2, z], "size": [lado, lado, 0], "uv": {face: f}}


def osso(nome, pivo, caixas=(), pai=None, rot=None):
    b = {"name": nome, "pivot": [round(v, 3) for v in pivo], "cubes": list(caixas)}
    if pai:
        b["parent"] = pai
    if rot:
        b["rotation"] = rot
    return b


DOBRA = -4.2  # as capas giram na face das folhas: fechado, cada lado fica do seu lado
LUA = (-14.5, 3.5)


def cantos(x_fora, sinal):
    """cantoneiras de bronze: um L em cada canto de fora, saltando um fio da capa"""
    out = []
    for y, s in ((10.4, -1), (-10.4, 1)):
        xa, xb = sorted((x_fora, x_fora - sinal * 4.4))
        ya, yb = sorted((y, y + s * 1.8))
        out.append(caixa(xa, xb, ya, yb, -0.6, 2.1, bronze, chave="canto_h"))
        xa, xb = sorted((x_fora, x_fora - sinal * 1.8))
        ya, yb = sorted((y + s * 1.8, y + s * 4.4))
        out.append(caixa(xa, xb, ya, yb, -0.6, 2.1, bronze, chave="canto_v"))
    return out


PAG_Z = -4.24        # um fio à frente da página de cima
VIRA_SEG = 3         # pedaços, para a folha curvar no ar
VIRA_LARG = 3.25     # curta o bastante para caber dentro do miolo dos dois lados
# A folha nunca some por escala: parada, ela fica DENTRO do maço de folhas (atrás da página), onde não se vê.
FUNDO = 0.6          # quanto abaixo da face da página ela fica escondida
ERGUE = 0.5          # quanto acima ela passa (as fitas deitadas saltam 0,35)


def orelha(nome, pai, topo, a, b, dobra):
    """placa de a até b com o trecho correspondente do desenho da página `topo`"""
    f = topo["uv"]["north"]
    x0, w = topo["origin"][0], topo["size"][0]
    y0, h = topo["origin"][1], topo["size"][1]
    uv = {"uv": [round(f["uv"][0] + (a - x0) / w * f["uv_size"][0], 3), f["uv"][1]],
          "uv_size": [round((b - a) / w * f["uv_size"][0], 3), f["uv_size"][1]]}
    return osso(nome, [dobra, 0, PAG_Z], [{"origin": [a, y0, PAG_Z], "size": [round(b - a, 3), h, 0], "uv": {"north": uv}}], pai)


def folha_que_vira():
    """a folha inteira, presa na costura e filha da capa direita: em repouso está escondida dentro das folhas.

    `vira` gira (na costura); `vira0` sobe e desce pela normal da folha; `vira1` e `vira2` fazem a curva."""
    linhas = pagina(1)

    def solta(x, y, w, h):
        # a beirada de fora e os cantos mais escuros: sem eles a folha no ar some contra a página de baixo
        if x == w - 1 or (y in (0, h - 1) and x > w // 2):
            return CREME_ESC, 0, 0, 240
        return linhas(x, y, w, h)

    f = pinta(12, 18, solta, "vira")
    z = DOBRA + FUNDO
    out, pai = [osso("vira", [0, 0, DOBRA], (), "capa_d")], "vira"
    for i in range(VIRA_SEG):
        x = i * VIRA_LARG
        uv = {"uv": [f["uv"][0] + i * 4, f["uv"][1]], "uv_size": [4, f["uv_size"][1]]}
        verso = {"uv": [uv["uv"][0] + 4, uv["uv"][1]], "uv_size": [-4, uv["uv_size"][1]]}
        out.append(osso(f"vira{i}", [x, 0, z], [{"origin": [x, -8.45, z], "size": [VIRA_LARG, 17.1, 0],
                                                 "uv": {"north": uv, "south": verso}}], pai))
        pai = f"vira{i}"
    return out


def modelo():
    capa_e = [caixa(-17.2, 0, -10, 10, 0, 1.6, couro, couro_fora)] + cantos(-17.6, -1)
    capa_d = [caixa(0, 13.5, -10, 10, 0, 1.6, couro, couro_fora)] + cantos(13.9, 1)
    # o miolo: maços de folhas em degraus desencontrados (o de baixo é o maior); só o de cima leva as linhas
    topo_e = caixa(-10.2, -0.1, -8.5, 8.7, -4.2, -2.8, pagina(-1), folhas, folhas)
    capa_e += [caixa(-11.4, -0.1, -10.0, 9.3, -1.4, 0, folhas), caixa(-10.7, -0.1, -9.2, 9.6, -2.8, -1.4, folhas), topo_e]
    capa_d += [caixa(0.1, 12.6, -10.2, 9.1, -1.4, 0, folhas), caixa(0.1, 12.0, -9.1, 9.7, -2.8, -1.4, folhas)]
    topo_d = caixa(0.1, 11.4, -8.6, 8.9, -4.2, -2.8, pagina(1), folhas, folhas)
    capa_d.append(topo_d)
    # a janela redonda, por dentro e por fora
    lx, ly = LUA
    capa_e += [placa(lx, ly, -0.05, 6, 12, aro, "north", "aro_n"), placa(lx, ly, 1.65, 6, 12, aro, "south", "aro_s")]
    luas = []
    for i in range(4):
        luas.append(osso(f"lua_{i}", [lx, ly, 0], [placa(lx, ly, -0.25, 5, 10, disco(i), "north", f"disco{i}"),
                                                   placa(lx, ly, 1.85, 5, 10, disco(i), "south", f"disco{i}")], "capa_e"))
    # fitas deitadas nas folhas
    for x, nome in ((1.6, "vermelha"), (4.6, "turquesa")):
        capa_d.append(caixa(x, x + 1.2, -9.0, 9.4, -4.55, -4.2, fita(nome), chave=nome))
    lombada = [caixa(-1.1, 1.1, -10.4, 10.4, 0.4, 2.4, couro, couro_fora)]
    lombada += [caixa(-1.3, 1.3, y, y + 1.2, 0.2, 2.7, bronze, chave="nervo") for y in (-8.5, -0.6, 7.3)]
    ossos = [osso("raiz", [0, 0, 0]), osso("livro", [0, 0, 0], (), "raiz"), osso("lombada", [0, 0, 1.4], lombada, "livro"),
             osso("capa_e", [0, 0, DOBRA], capa_e, "livro"), osso("capa_d", [0, 0, DOBRA], capa_d, "livro"), *luas]
    # páginas que se mexem: a beirada de fora de cada página é uma orelha com o mesmo desenho, deitada sobre ela
    ossos.append(orelha("pag_e", "capa_e", topo_e, -10.2, -5.4, -5.4))
    ossos.append(orelha("pag_d", "capa_d", topo_d, 6.3, 11.4, 6.3))  # fora das fitas
    ossos += folha_que_vira()
    for nome, x, y, z, pai, segs, torto in PONTAS:
        anterior = pai
        for i in range(segs):
            # tira contínua: cada pedaço começa dentro do anterior (pivô na ponta de cima) e a onda vem só do giro
            topo = y - i * PASSO
            g = 0.3 - i * 0.015  # um fio mais fino que o de cima: faces sobrepostas não piscam
            b = f"f_{nome}_{i}"
            giro = torto + ONDA if i == 0 else ONDA_REL[(i - 1) % 4]
            ossos.append(osso(b, [x, topo, z], [caixa(x - 0.6, x + 0.6, topo - 3.0, topo, z - g, z + g, fita(nome.rstrip("2")), chave=nome.rstrip("2"))],
                              anterior, [0, 0, giro]))
            anterior = b
    return ossos


# pontas soltas: nome, x, y, z, preso em, segmentos, inclinação do primeiro. y começa dentro das folhas
PONTAS = (("vermelha", 2.2, -8.4, -4.4, "capa_d", 5, 0), ("turquesa", 5.2, -8.4, -4.4, "capa_d", 4, 0),
          ("laranja", -8.0, -8.6, -2.2, "capa_e", 4, -8), ("azul", -4.0, -7.8, -3.6, "capa_e", 5, 4),
          ("amarela", 9.4, -8.4, -2.4, "capa_d", 4, 10), ("turquesa2", 10.6, 4.8, -4.35, "capa_d", 5, -52))
PASSO = 1.9  # caixas de 3: sobra 1,1 dentro do pedaço de cima
ONDA = 7  # graus do primeiro pedaço
ONDA_REL = (-11, -11, 11, 11)  # giro de cada pedaço sobre o anterior: a tira vai e volta

ABERTO = 32  # graus de cada capa, para o V do desenho


def chaves(pares):
    return {f"{t:g}": v for t, v in pares}


def animacoes():
    def capas(pares):
        return ({"rotation": chaves((t, [0, -a, 0]) for t, a in pares)}, {"rotation": chaves((t, [0, a, 0]) for t, a in pares)})

    e, d = capas(((0, 88), (0.15, 88), (0.45, 8), (0.62, 23), (0.75, ABERTO)))
    abre = {"loop": "hold_on_last_frame", "animation_length": 0.75, "bones": {
        "capa_e": e, "capa_d": d,
        "livro": {"scale": chaves(((0, 0.2), (0.22, 1.1), (0.34, 1.0))), "position": chaves(((0, [0, -9, 0]), (0.3, [0, 0, 0])))},
        "lombada": {"scale": chaves(((0, [5, 1, 1]), (0.15, [5, 1, 1]), (0.45, [1, 1, 1])))}}}
    e, d = capas(((0, ABERTO), (0.25, 88), (0.4, 88)))
    fecha = {"loop": "hold_on_last_frame", "animation_length": 0.4, "bones": {
        "capa_e": e, "capa_d": d,
        "livro": {"scale": chaves(((0, 1), (0.25, 0.85), (0.4, 0))), "position": chaves(((0, [0, 0, 0]), (0.4, [0, -6, 0])))},
        "lombada": {"scale": chaves(((0, [1, 1, 1]), (0.25, [5, 1, 1])))}}}
    # sempre: a inclinação que o script manda, o sobe e desce e as fitas como debaixo d'água
    ossos = {"raiz": {"rotation": ["query.property('fendas:inclina') + math.sin(query.life_time * 83) * 2.5",
                                   "math.sin(query.life_time * 47) * 4.0", "math.sin(query.life_time * 71) * 3.0"],
                      "position": ["math.sin(query.life_time * 57) * 0.9", "math.sin(query.life_time * 104) * 3.2", 0]},
             # as beiradas das páginas levantam e assentam, cada lado no seu tempo (nunca para dentro da capa)
             "pag_e": {"rotation": [0, "-math.max(0.0, math.sin(query.life_time * 97) + 0.45 * math.sin(query.life_time * 263)) * 11.0", 0]},
             "pag_d": {"rotation": [0, "math.max(0.0, math.sin(query.life_time * 113 + 140) + 0.45 * math.sin(query.life_time * 229)) * 11.0", 0]}}
    for n, (nome, _x, _y, _z, _pai, segs, _t) in enumerate(PONTAS):
        for i in range(segs):
            fase = n * 67 - i * 55
            ossos[f"f_{nome}_{i}"] = {"rotation": [f"math.sin(query.life_time * 120 + {fase + 40}) * {min(4 + 2 * i, 10)}",
                                                   0, f"math.sin(query.life_time * 150 + {fase}) * {min(6 + 2 * i, 13)}"]}
    boia = {"loop": True, "bones": ossos}
    # "parado" não move nada: a geometria em repouso já é a folha escondida
    clipes = [("abre", abre), ("fecha", fecha), ("boia", boia), ("parado", {"loop": True, "bones": {"vira0": {"position": [0, 0, 0]}}})]
    # duas cópias de cada sentido: duas viradas seguidas trocam de estado e o clipe recomeça
    clipes += [(f"folha_{s}_{p}", virada(s == "tras")) for s in ("frente", "tras") for p in "ab"]
    clipes = [(n, do_cliente(c)) for n, c in clipes]
    return {f"animation.fendas.{NOME}.{k}": v for k, v in clipes}


VIRA_DURA = 0.9
VIRA_GIRO = 180 - 2 * ABERTO  # da página direita até a esquerda, contado a partir da capa direita
CURVA = 34  # graus que cada pedaço de fora atrasa no meio do caminho
def do_cliente(clipe):
    """instante com ponto e valor em lista: com "0" ou escala solta o cliente recusa o arquivo todo (scripts/confere_clipes.py)"""
    for canais in clipe["bones"].values():
        for canal, v in canais.items():
            if isinstance(v, dict): canais[canal] = {str(float(t)): q if isinstance(q, list) else [q] * 3 for t, q in v.items()}
    return clipe


# (fração do tempo, fração do caminho, altura acima da página): sobe logo, demora nas duas posições em que a folha
# se vê de frente, passa depressa pelo ponto em que ficaria de lado e só então pousa e some por dentro
VIRADA = ((0.0, 0.0, -FUNDO), (0.07, 0.02, ERGUE), (0.2, 0.17, ERGUE), (0.34, 0.31, ERGUE), (0.45, 0.41, ERGUE),
          (0.55, 0.59, ERGUE), (0.66, 0.69, ERGUE), (0.8, 0.83, ERGUE), (0.93, 0.98, ERGUE), (1.0, 1.0, -FUNDO))


def virada(volta):
    """a folha sai de uma página, passa curvada pela frente de quem lê e deita na outra; só rotação e posição em
    listas de 3 (os formatos que já funcionam no jogo), sem escala e sem quadro com pre/post"""
    t = lambda u: round(u * VIRA_DURA, 4)
    giro, sobe = [], []
    dobras = [[] for _ in range(1, VIRA_SEG)]
    for u, c, alto in VIRADA:
        c = 1 - c if volta else c
        ang = VIRA_GIRO * c
        giro.append((t(u), [0, round(ang, 2), 0]))
        # a normal aponta para dentro da página direita no começo e para fora dela do lado esquerdo
        na_esquerda = c > 0.5
        p = alto if na_esquerda else -alto
        sobe.append((t(u), [0, 0, round(p - FUNDO, 2)]))
        # o atraso nunca leva a ponta para dentro da página de onde a folha saiu
        folga = (VIRA_GIRO - ang) if volta else ang
        curva = min(CURVA * math.sin(math.pi * u), folga / (VIRA_SEG - 1))
        for d in dobras:
            d.append((t(u), [0, round(curva if volta else -curva, 2), 0]))
    ossos = {"vira": {"rotation": chaves(giro)}, "vira0": {"position": chaves(sobe)}}
    for i, d in enumerate(dobras, 1):
        ossos[f"vira{i}"] = {"rotation": chaves(d)}
    return {"loop": "hold_on_last_frame", "animation_length": VIRA_DURA, "bones": ossos}


def grava(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n")


def salva(img, rel):
    p = RP / f"{rel}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.save(p)


def entidade():
    prop_int = lambda n: {"type": "int", "range": [0, n], "default": 0, "client_sync": True}
    prop = lambda a, b, d: {"type": "float", "range": [a, b], "default": d, "client_sync": True}
    grava(BP / "entities" / f"{NOME}.json", {"format_version": "1.26.0", "minecraft:entity": {
        "description": {"identifier": f"fendas:{NOME}", "is_spawnable": False, "is_summonable": True, "is_experimental": False,
                        "properties": {"fendas:fecha": prop_int(1), "fendas:fase": prop_int(3), "fendas:folha": prop_int(4),
                                       "fendas:inclina": prop(-90.0, 90.0, 0.0), "fendas:tam": prop(0.2, 1.0, 1.0)}},
        "components": {
            "minecraft:collision_box": {"width": 0.1, "height": 0.1},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
            "minecraft:fire_immune": {},
            "minecraft:type_family": {"family": ["fendas_companheiro"]},
        }}})

    fecha = "query.property('fendas:fecha')"
    # `fendas:folha` (magia/grimorio.ts): 1 e 2 = vira para a frente, 3 e 4 = para trás, 0 = nenhuma
    folha = "query.property('fendas:folha')"
    estados = {0: "parado", 1: "folha_frente_a", 2: "folha_frente_b", 3: "folha_tras_a", 4: "folha_tras_b"}
    grava(RP / "animation_controllers" / f"{NOME}.ac.json", {"format_version": "1.10.0", "animation_controllers": {
        f"controller.animation.{NOME}_folha": {"initial_state": "parado", "states": {
            e: {"animations": [e], "transitions": [{o: f"{folha} == {m}"} for m, o in estados.items() if m != n]}
            for n, e in estados.items()}},
        f"controller.animation.{NOME}": {"initial_state": "aberto", "states": {
            "aberto": {"animations": ["abre"], "transitions": [{"fechando": f"{fecha} == 1"}]},
            "fechando": {"animations": ["fecha"], "transitions": [{"aberto": f"{fecha} == 0"}]}}}}})
    grava(RP / "animations" / f"{NOME}.animation.json", {"format_version": "1.8.0", "animations": animacoes()})
    fase = "query.property('fendas:fase')"
    comum = {"geometry": "Geometry.default", "part_visibility": [{"*": True}] + [{f"lua_{i}": f"{fase} == {i}"} for i in range(4)]}
    grava(RP / "render_controllers" / f"{NOME}.rc.json", {"format_version": "1.8.0", "render_controllers": {
        f"controller.render.{NOME}": {**comum, "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]},
        f"controller.render.{NOME}_luz": {**comum, "materials": [{"*": "Material.luz"}], "textures": ["Texture.luz"]}}})
    grava(RP / "entity" / f"{NOME}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": f"fendas:{NOME}", "materials": {"default": "entity_alphatest", "luz": "entity_emissive_alpha"},
        "textures": {"default": TEX, "luz": f"{TEX}_luz"}, "geometry": {"default": f"geometry.fendas.{NOME}"},
        "animations": {**{k.rsplit(".", 1)[1]: k for k in animacoes()}, "estado": f"controller.animation.{NOME}",
                       "folhas": f"controller.animation.{NOME}_folha"},
        "scripts": {"animate": ["boia", "estado", "folhas"], "scale": f"query.property('fendas:tam') * {ESCALA}"},
        "render_controllers": [f"controller.render.{NOME}", f"controller.render.{NOME}_luz"]}}})


# ---------------------------------------------------------------- ícones
def rot(rx, ry, rz):
    """convenção do Bedrock em coordenadas de arquivo: rot(-x, y, -z)"""
    rx, ry, rz = math.radians(-rx), math.radians(ry), math.radians(-rz)
    X = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]])
    Y = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]])
    Z = np.array([[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]])
    return Z @ Y @ X


def icone_do_modelo(ossos, lado=32):
    """o próprio modelo aberto, visto um pouco de cima, reduzido; só a lua cheia"""
    nos = {b["name"]: b for b in ossos}
    pose = {"raiz": (-24, 0, 0), "capa_e": (0, -ABERTO, 0), "capa_d": (0, ABERTO, 0)}
    mundo = {}

    def T(nome):
        if nome not in mundo:
            b = nos[nome]
            R = rot(*(np.array(b.get("rotation", [0, 0, 0])) + np.array(pose.get(nome, (0, 0, 0)))))
            p = np.array(b["pivot"], float)
            M, t = R, p - R @ p
            if "parent" in b:
                PM, Pt = T(b["parent"])
                M, t = PM @ M, PM @ t + Pt
            mundo[nome] = (M, t)
        return mundo[nome]

    ESC = 8
    tela = 36 * ESC
    cor = np.zeros((tela, tela, 4), np.uint8)
    z = np.full((tela, tela), 1e9)
    tex = np.array(atlas)
    for b in ossos:
        if b["name"] in ("lua_1", "lua_2", "lua_3") or b["name"].startswith(("pag_", "vira")):
            continue
        M, t = T(b["name"])
        for c in b["cubes"]:
            (x0, y0, z0), (w, h, d) = c["origin"], c["size"]
            x1, y1, z1 = x0 + w, y0 + h, z0 + d
            cantos_ = {  # topo-esq, topo-dir, baixo-esq vistos de fora
                "north": ((x0, y1, z0), (x1, y1, z0), (x0, y0, z0)), "south": ((x1, y1, z1), (x0, y1, z1), (x1, y0, z1)),
                "east": ((x0, y1, z1), (x0, y1, z0), (x0, y0, z1)), "west": ((x1, y1, z0), (x1, y1, z1), (x1, y0, z0)),
                "up": ((x0, y1, z1), (x1, y1, z1), (x0, y1, z0)), "down": ((x0, y0, z0), (x1, y0, z0), (x0, y0, z1))}
            for face, uv in c["uv"].items():
                A, B, C = [M @ np.array(q, float) + t for q in cantos_[face]]
                n = np.cross(B - A, C - A)
                if np.linalg.norm(n) < 1e-9:
                    continue
                n /= np.linalg.norm(n)
                sa, sb, sc = [np.array([tela / 2 + q[0] * ESC, tela / 2 - q[1] * ESC]) for q in (A, B, C)]
                Mx = np.column_stack((sb - sa, sc - sa))
                if abs(np.linalg.det(Mx)) < 1e-6:
                    continue
                inv = np.linalg.inv(Mx)
                pts = np.array([sa, sb, sc, sb + sc - sa])
                lo, hi = np.floor(pts.min(0)).astype(int), np.ceil(pts.max(0)).astype(int)
                xs, ys = np.meshgrid(np.arange(max(0, lo[0]), min(tela, hi[0])), np.arange(max(0, lo[1]), min(tela, hi[1])))
                rel = np.stack((xs + 0.5 - sa[0], ys + 0.5 - sa[1]))
                s = inv[0, 0] * rel[0] + inv[0, 1] * rel[1]
                r = inv[1, 0] * rel[0] + inv[1, 1] * rel[1]
                dentro = (s >= 0) & (s < 1) & (r >= 0) & (r < 1)
                prof = A[2] + s * (B[2] - A[2]) + r * (C[2] - A[2])
                u = (uv["uv"][0] + s * uv["uv_size"][0]).astype(int).clip(0, LADO - 1)
                v = (uv["uv"][1] + r * uv["uv_size"][1]).astype(int).clip(0, LADO - 1)
                px = tex[v, u]
                ok = dentro & (px[..., 3] > 0) & (prof < z[ys, xs])
                sombra = 0.72 + 0.28 * max(0.0, float(n @ np.array([-0.3, 0.6, -0.75])))
                nova = px[ok].astype(float)
                nova[:, :3] *= np.where(np.array(mer)[v, u][ok][:, 1:2] > 200, 1.0, min(1.05, sombra))
                cor[ys[ok], xs[ok]] = nova.clip(0, 255).astype(np.uint8)
                z[ys[ok], xs[ok]] = prof[ok]
    img = Image.fromarray(cor)
    img = img.crop(img.getbbox())
    maior = max(img.size)
    quad = Image.new("RGBA", (maior, maior))
    quad.paste(img, ((maior - img.width) // 2, (maior - img.height) // 2))
    pq = np.array(quad.resize((lado - 2, lado - 2), Image.BOX))
    pq[..., 3] = np.where(pq[..., 3] > 110, 255, 0)
    out = np.zeros((lado, lado, 4), np.uint8)
    out[1:-1, 1:-1] = pq
    cheio = out[..., 3] > 0
    viz = np.zeros_like(cheio)
    viz[1:] |= cheio[:-1]
    viz[:-1] |= cheio[1:]
    viz[:, 1:] |= cheio[:, :-1]
    viz[:, :-1] |= cheio[:, 1:]
    out[viz & ~cheio] = (24, 12, 34, 255)
    # a lua não pode sumir na redução: um disco claro onde ela cai
    claro = (cor[..., 1] > 225) & (cor[..., 2] > 245) & (cor[..., 3] > 0)
    if claro.any():
        ys, xs = np.nonzero(claro)
        bx = img.getbbox() and Image.fromarray(cor).getbbox()
        ox, oy = bx[0] - (maior - img.width) // 2, bx[1] - (maior - img.height) // 2
        cx = int((xs.mean() - ox) / maior * (lado - 2)) + 1
        cy = int((ys.mean() - oy) / maior * (lado - 2)) + 1
        for dx in range(-2, 2):
            for dy in range(-2, 2):
                if not (dx in (-2, 1) and dy in (-2, 1)):
                    out[cy + dy, cx + dx] = (236, 248, 255, 255)
    return Image.fromarray(out)


def icone_pagina():
    img = Image.new("RGBA", (16, 16))
    linhas = ("................", "...ooooooooo....", "...occcccccco...", "...occcccccceo..", "...octtctttceo..", "...occcccccco...",
              "...octtttcttco..", "..oecccccccco...", "..occtttcttco...", "...occccccceo...", "...octtctttco...", "...occcccccco...",
              "...occcccmmco...", "..oeccccmmmco...", "..ooooococooo...", ".......o.o......")
    cores = {"o": (48, 30, 52, 255), "c": CREME_CLARO + (255,), "e": CREME_ESC + (255,), "t": TINTA + (255,), "m": (132, 86, 176, 255)}
    for y, l in enumerate(linhas):
        for x, ch in enumerate(l):
            if ch in cores:
                img.putpixel((x, y), cores[ch])
    return img


def main():
    ossos = modelo()
    grava(RP / "models" / "entity" / f"{NOME}.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.fendas.{NOME}", "texture_width": LADO, "texture_height": LADO,
                        "visible_bounds_width": 3, "visible_bounds_height": 3, "visible_bounds_offset": [0, 0, 0]},
        "bones": ossos}]})
    for sufixo, img in (("", atlas), ("_luz", luz), ("_mer", mer)):
        salva(img, TEX + sufixo)
    for nome, cor in ((NOME, NOME), (f"{NOME}_luz", f"{NOME}_luz")):
        grava(RP / f"textures/entity/{nome}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {
            "color": cor, "metalness_emissive_roughness": f"{NOME}_mer"}})
    entidade()
    salva(icone_do_modelo(ossos), "textures/items/grimorio")
    salva(icone_pagina(), "textures/items/pagina_perdida")
    print(f"grimório: {sum(len(b['cubes']) for b in ossos)} caixas, {len(ossos)} ossos, atlas até y={_prat[1] + _prat[2]}")


if __name__ == "__main__":
    main()
