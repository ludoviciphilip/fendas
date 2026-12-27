#!/usr/bin/env python3
"""Entidade da Semente Travessa (magia/sementes.ts move por script): uma sementinha com duas folhas e carinha atrevida.

fendas:estado: 0 quicando, 1 agarrada num pé (com os bracinhos de cipó), 2 flor (a sementinha vira o miolo feliz).
Prefixos dos ossos: vivo_ some na flor, abraco_ só agarrada, flor_ só na flor.
"""
import math

from ent_leve import RP, controlador, entidade, inteiro, w
from ent_pintada import Modelo, clipe, desenho

NOME = "semente_travessa"
CLIPES = ("pula", "agarra", "flor")
ESTADO = "query.property('fendas:estado')"

CONTORNO, ESCURA, CASCA, LUZ = (84, 48, 26), (138, 90, 46), (192, 137, 76), (222, 173, 104)
VERDE0, VERDE1, VERDE2, VERDE3 = (44, 96, 40), (76, 148, 52), (112, 194, 66), (170, 228, 100)
FRENTE = (216, 164, 98)
TINTA, BRANCO, BOCHECHA, LINGUA = (34, 20, 18), (255, 255, 255), (240, 130, 120), (176, 60, 62)
ROSA0, ROSA1, ROSA2, ROSA3 = (150, 40, 104), (226, 92, 160), (250, 146, 194), (255, 208, 228)
OURO0, OURO1, OURO2 = (176, 112, 24), (248, 184, 48), (255, 222, 96)


def casca(risca=False):
    """um tom por face, luz em cima, contorno embaixo e nas quinas; nas costas, a risca da semente (é o que se vê fugindo)."""
    def p(t):
        x, y, z = t.p
        if t.f == "up":
            return ESCURA if risca and abs(x) < .5 else LUZ
        if t.f == "down":
            return CONTORNO
        if t.v == t.H - 1:
            return ESCURA
        if t.f == "south" and risca:
            if abs(x) < .5:
                return ESCURA
            if 1.0 < x < 2.0 and t.v < t.H - 2:
                return LUZ
        if t.u == 0 or t.u == t.W - 1:
            return ESCURA
        if t.v == 0:
            return LUZ
        return FRENTE if t.f == "north" else CASCA
    return p


def folha(para):
    """folha em gota, ponta para o lado `para` (+1/-1 em x), com a nervura."""
    def p(t):
        x, _, z = t.p
        k = (x - t.lo[0]) / (t.hi[0] - t.lo[0])
        k = k if para > 0 else 1 - k  # 0 no cabo, 1 na ponta
        meia = (t.hi[2] - t.lo[2]) / 2
        larg = meia * max(.22, math.sin(math.pi * min(1.0, k * .86 + .08)) ** .7) * (1 - .45 * max(0, k - .7) / .3)
        d = abs(z - (t.lo[2] + t.hi[2]) / 2)
        if d > larg:
            return None
        if d < .3 and k < .8:
            return VERDE3
        if d > larg - .55:
            return VERDE0 if t.f == "down" else VERDE1
        return VERDE1 if t.f == "down" else VERDE2
    return p


def cipo(claro=False):
    def p(t):
        if t.f == "up":
            return VERDE3 if claro else VERDE2
        if t.f == "down" or t.v == t.H - 1:
            return VERDE0
        return VERDE2 if claro else VERDE1
    return p


def petala(clara):
    """pétala redonda: funda no miolo (com um brilho leve), clara na ponta, contorno escuro para se ler no chão."""
    def p(t):
        x, _, z = t.p
        k = (t.hi[2] - z) / (t.hi[2] - t.lo[2])  # 0 no miolo, 1 na ponta (-z)
        meia = (t.hi[0] - t.lo[0]) / 2
        larg = meia * (min(1.0, .35 + 1.1 * k) if k < .6 else math.sqrt(max(0.0, 1 - ((k - .6) / .42) ** 2)))
        d = abs(x - (t.lo[0] + t.hi[0]) / 2)
        if d > larg or (k > .9 and d < .35):  # o entalhe da ponta
            return None
        if t.f == "down":
            return ROSA0 if d > larg - .5 else ROSA1
        if d > larg - .5 or k > .93:
            return ROSA1 if clara else ROSA0
        if k < .25:
            return (ROSA1, True)
        if clara:
            if d < .7 and k < .8:  # o veio aceso: a flor se acha no escuro
                return (ROSA2, True)
            return ROSA3 if k > .55 else ROSA2
        if d < .3 and k < .7:
            return (ROSA2, True)
        return ROSA2 if k > .55 else ROSA1
    return p


def miolo(t):
    """o miolo dourado; a carinha feliz olha para cima."""
    if t.f == "up":
        linhas = ("..oooooo..",
                  ".oyyyyyyo.",
                  "oyKyyyyKyo",
                  "oKyKyyKyKo",
                  "obbyyyybbo",
                  "oyyKyyKyyo",
                  ".oyyKKyyo.",
                  "..oooooo..")
        ch = linhas[min(7, t.v * 8 // t.H)][min(9, t.u * 10 // t.W)]
        return {".": None, "o": OURO0, "y": (OURO2, True), "K": TINTA, "b": BOCHECHA, "w": BRANCO}[ch]
    if t.f == "down":
        return OURO0
    return OURO0 if t.v == t.H - 1 else OURO1


m = Modelo()
m.osso("semente", [0, 0, 0])
# ---------------- a sementinha
m.osso("vivo_corpo", [0, 1, 0], "semente")
m.caixa("vivo_corpo", -2.2, .8, -2.0, 4.4, 1.0, 4.4, casca())
m.caixa("vivo_corpo", -3.0, 1.8, -2.75, 6.0, 4.0, 5.5, casca(True))
m.caixa("vivo_corpo", -2.4, 5.8, -2.2, 4.8, 1.3, 4.4, casca(True))
m.caixa("vivo_corpo", -1.3, 7.1, -1.2, 2.6, .9, 2.4, casca(True))
CARA = ("..........bb..",
        "........bb....",
        ".bbbb.........",
        "..KK......KK..",
        ".KwKK....KwKK.",
        ".KKKK....KKKK.",
        "..KK......KK..",
        "rr..........rr",
        "rr.M......MMrr",
        "....MMMMMMM...",
        "......MwwM....")
m.osso("vivo_cara", [0, 3.5, -2.75], "vivo_corpo")
m.caixa("vivo_cara", -3.5, 1.4, -2.9, 7.0, 5.5, .1,
        desenho(CARA, {"b": CONTORNO, "K": TINTA, "w": BRANCO, "r": BOCHECHA, "M": TINTA, "l": LINGUA}), ppu=2, faces=("north",))
for s, n in ((1, "d"), (-1, "e")):
    m.osso(f"vivo_pe_{n}", [s * 1.5, 1.2, 0], "semente")
    m.caixa(f"vivo_pe_{n}", s * 1.5 - .9, 0, -2.6, 1.8, 1.2, 2.4, lambda t: ESCURA if t.f == "up" else CONTORNO)
m.osso("vivo_talo", [0, 7.6, 0], "vivo_corpo")
m.caixa("vivo_talo", -.45, 7.8, -.45, .9, 2.4, .9, cipo())
for s, n in ((1, "d"), (-1, "e")):
    m.osso(f"vivo_folha_{n}", [0, 10, 0], "vivo_talo", (0, s * 8, s * 20))
    m.caixa(f"vivo_folha_{n}", 0 if s > 0 else -5.5, 9.9, -2.0, 5.5, .4, 4.0, folha(s), ppu=2, faces=("up", "down"))
# ---------------- agarrada: dois cipós grossos saem dos lados e fecham em volta do pé (na frente dela)
for s, n in ((1, "d"), (-1, "e")):
    m.osso(f"abraco_{n}", [s * 3, 2.6, 0], "semente")
    m.caixa(f"abraco_{n}", 2.8 if s > 0 else -4.0, 1.7, -4.0, 1.2, 1.2, 4.8, cipo())
    m.caixa(f"abraco_{n}", 3.5 if s > 0 else -4.7, 2.2, -7.4, 1.2, 1.2, 3.8, cipo(True))
    m.caixa(f"abraco_{n}", 2.0 if s > 0 else -4.6, 2.8, -8.4, 2.6, 1.0, 1.1, cipo())
    m.caixa(f"abraco_{n}", 1.4 if s > 0 else -2.4, 3.4, -8.3, 1.0, 1.0, 1.0, cipo(True))
    m.osso(f"abraco_folha_{n}", [s * 4.6, 3.6, -4.5], f"abraco_{n}", (0, s * 25, s * 30))
    m.caixa(f"abraco_folha_{n}", 4.6 if s > 0 else -7.4, 3.5, -5.5, 2.8, .3, 2.2, folha(s), ppu=2, faces=("up", "down"))
# ---------------- a flor: caule, duas folhas no chão, cinco pétalas grandes, cinco pequenas e o miolo com a carinha
m.osso("flor", [0, 0, 0], "semente")
m.caixa("flor", -.8, 0, -.8, 1.6, 4.4, 1.6, cipo())
m.caixa("flor", -1.8, 3.6, -1.8, 3.6, 1.4, 3.6, cipo(True))
for s, n in ((1, "d"), (-1, "e")):
    m.osso(f"flor_folha_{n}", [0, .6, 0], "flor", (0, s * 24, s * 12))
    m.caixa(f"flor_folha_{n}", 0 if s > 0 else -8, .5, -2.6, 8, .5, 5.2, folha(s), ppu=2, faces=("up", "down"))
for i in range(5):
    m.osso(f"flor_g{i}", [0, 5, 0], "flor", (0, 180 + i * 72, 0))
    m.osso(f"flor_p{i}", [0, 5, 0], f"flor_g{i}", (14, 0, 0))
    m.caixa(f"flor_p{i}", -3.2, 4.9, -7.8, 6.4, .4, 7.0, petala(False), ppu=2, faces=("up", "down"))
    m.osso(f"flor_h{i}", [0, 5.6, 0], "flor", (0, 216 + i * 72, 0))
    m.osso(f"flor_q{i}", [0, 5.6, 0], f"flor_h{i}", (24, 0, 0))
    m.caixa(f"flor_q{i}", -2.1, 5.4, -4.9, 4.2, .4, 4.2, petala(True), ppu=2, faces=("up", "down"))
m.osso("flor_miolo", [0, 6, 0], "flor")
m.caixa("flor_miolo", -2.5, 5.0, -2.0, 5.0, 2.4, 4.0, miolo, ppu=2)
m.grava(NOME, 2, 2)

entidade(NOME, {"fendas:estado": inteiro(2)})


def ciclo(t, valores):
    n = len(valores)
    return {round(t * i / n, 3): valores[i % n] for i in range(n + 1)}


Z = (0, 0, 0)
# estica no ar e achata no chão; t = 0 é o chão, como o |sin| do salto nas regras
pula = {"vivo_corpo": {"s": {0: (1.28, .72, 1.28), .06: (.94, 1.08, .94), .2: (.84, 1.2, .84), .34: (.94, 1.08, .94), .4: (1.28, .72, 1.28)}},
        "vivo_folha_d": {"r": {0: (0, 0, 14), .1: (0, 0, -30), .2: (0, 0, -8), .3: (0, 0, 32), .4: (0, 0, 14)}},
        "vivo_folha_e": {"r": {0: (0, 0, -14), .1: (0, 0, 30), .2: (0, 0, 8), .3: (0, 0, -32), .4: (0, 0, -14)}},
        "vivo_talo": {"r": {0: (-10, 0, 0), .2: (16, 0, 0), .4: (-10, 0, 0)}},
        "vivo_pe_d": {"r": {0: Z, .2: (-40, 0, 14), .4: Z}},
        "vivo_pe_e": {"r": {0: Z, .2: (-25, 0, -14), .4: Z}}}
# agarrada: afastada do pé o bastante para não se enterrar nele, puxando e apertando
agarra = {"semente": {"p": (0, 0, 2.5), "r": ciclo(.5, [(-14, 0, 9), (-20, 0, 0), (-14, 0, -9), (-20, 0, 0)])},
          "vivo_corpo": {"s": ciclo(.5, [(1.08, .92, 1.08), (.95, 1.06, .95)])},
          "vivo_folha_d": {"r": ciclo(.5, [(0, 0, 38), (0, 0, 50)])},
          "vivo_folha_e": {"r": ciclo(.5, [(0, 0, -38), (0, 0, -50)])},
          "abraco_d": {"s": ciclo(.5, [(1, 1, 1), (.84, 1.06, 1.06)])},
          "abraco_e": {"s": ciclo(.5, [(1, 1, 1), (.84, 1.06, 1.06)])}}
# flor: respira, abre e fecha um pouco, o miolo balança de contente
flor = {"flor": {"r": ciclo(2.0, [(0, 0, 4), Z, (0, 0, -4), Z])},
        "flor_miolo": {"p": ciclo(2.0, [Z, (0, .4, 0), Z, (0, .4, 0)]), "r": ciclo(2.0, [(0, 0, -8), (0, 0, 8)])}}
for i in range(5):
    flor[f"flor_p{i}"] = {"r": ciclo(2.0, [Z, (6, 0, 0)])}
    flor[f"flor_q{i}"] = {"r": ciclo(2.0, [(7, 0, 0), Z])}
anim = {"pula": clipe(.4, pula, True), "agarra": clipe(.5, agarra, True), "flor": clipe(2.0, flor, True)}
# o salto das regras é |sin(0,45 por tick)|: dura 0,349 s, e o clipe de 0,4 s acompanha
anim["pula"]["anim_time_update"] = "query.anim_time + query.delta_time * 1.146"
w(RP / "animations" / f"{NOME}.animation.json", {"format_version": "1.8.0", "animations": {
    f"animation.fendas.{NOME}.{n}": v for n, v in anim.items()}})
ac = controlador(NOME, CLIPES, .05)
visivel = [{"vivo_*": f"{ESTADO} != 2"}, {"abraco_*": f"{ESTADO} == 1"}, {"flor": f"{ESTADO} == 2"}, {"flor_*": f"{ESTADO} == 2"}]
rcs = [f"controller.render.{NOME}", f"controller.render.{NOME}_brilho"]
w(RP / "render_controllers" / f"{NOME}.rc.json", {"format_version": "1.8.0", "render_controllers": {
    rc: {"geometry": "Geometry.default", "materials": [{"*": f"Material.{n}"}], "textures": [f"Texture.{n}"], "part_visibility": visivel}
    for rc, n in zip(rcs, ("default", "brilho"))}})
w(RP / "entity" / f"{NOME}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
    "identifier": f"fendas:{NOME}", "materials": {"default": "entity_alphatest", "brilho": "entity_emissive_alpha"},
    "textures": {"default": f"textures/entity/{NOME}", "brilho": f"textures/entity/{NOME}_glow"},
    "geometry": {"default": f"geometry.fendas.{NOME}"},
    "animations": {**{c: f"animation.fendas.{NOME}.{c}" for c in CLIPES}, "estado": ac},
    "scripts": {"animate": ["estado"]}, "render_controllers": rcs}}})
print("semente travessa: entidade e visual")
