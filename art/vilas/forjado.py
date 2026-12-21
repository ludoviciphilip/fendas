"""Vila Forjado (docs/concept/ref_raw/forjado_village_1.webp): Coração-forja, seis oficinas de cobre e adereços.

Porta em z = 0; y = 0 é o piso. +x = esquerda de quem olha a fachada.
Rodar: /usr/bin/python3 art/vilas/forjado.py [--sem-previa]
"""
import json, math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "addon/scripts"))
from vila_kit import Build, girar, render, sheet, ROOT
from PIL import Image, ImageChops, ImageDraw

AIR = "minecraft:air"
CHESTS, DOORS = {}, {}  # nome -> posição do baú / (x, z da parede da frente)

NOVO, EXP, GAS, OXI = "", "exposed_", "weathered_", "oxidized_"
BASE = {"deepslate_bricks": 5, "cracked_deepslate_bricks": 2, "deepslate_tiles": 2, "cobbled_deepslate": 2}
PISO = {"polished_andesite": 3, "polished_tuff": 3, "tuff_bricks": 2, "waxed_weathered_cut_copper": 1}
ESCURO = {"deepslate_tiles": 4, "deepslate_bricks": 3, "polished_deepslate": 2}


def cu(estagio, tipo="copper"):
    """bloco de cobre encerado: a cor nunca muda com o tempo"""
    return "waxed_" + estagio + tipo


def parede_cu(estagio, outro=None):
    """pesos de parede: bloco liso, cortado e cinzelado do estágio, com manchas do estágio vizinho"""
    p = {cu(estagio): 9, cu(estagio, "cut_copper"): 4, cu(estagio, "chiseled_copper"): 1}
    if outro is not None:
        p[cu(outro)] = 2
    return p


# ------------------------------------------------------------------ utilidades
def pick(r, pesos):
    return r.choices(list(pesos), list(pesos.values()))[0]


def put(b, r, x, y, z, pesos):
    b.set(x, y, z, pick(r, pesos) if isinstance(pesos, dict) else pesos)


def box(b, r, x0, y0, z0, x1, y1, z1, pesos):
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                put(b, r, x, y, z, pesos)


def vazio(b, x0, y0, z0, x1, y1, z1):
    """ar explícito (sem sobrescrever o que já foi desenhado)"""
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                if (x, y, z) not in b.b:
                    b.set(x, y, z, "air")


def paredes(b, r, x0, z0, x1, z1, y0, y1, pesos, quina=None):
    """casca retangular (só as quatro faces), com quinas em outro bloco"""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if x in (x0, x1) or z in (z0, z1):
                canto = x in (x0, x1) and z in (z0, z1)
                for y in range(y0, y1 + 1):
                    put(b, r, x, y, z, quina if canto and quina else pesos)


def anel(b, r, x0, z0, x1, z1, y, estagio, top=False):
    """beiral de escadas: lado alto voltado para dentro"""
    e = cu(estagio, "cut_copper_stairs")
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if x not in (x0, x1) and z not in (z0, z1):
                continue
            if x in (x0, x1) and z in (z0, z1):
                put(b, r, x, y, z, {cu(estagio, "cut_copper"): 3, cu(estagio): 1})
            else:
                b.stair(x, y, z, e, "s" if z == z0 else "n" if z == z1 else "e" if x == x0 else "w", top)


def telhado(b, r, x0, z0, x1, z1, y, estagio, camadas=3, passo=1, topo=True):
    """telhado em degraus do concept: camadas maciças recuando, cada uma com beiral de escadas"""
    pesos = {cu(estagio, "cut_copper"): 6, cu(estagio): 2, cu(estagio, "chiseled_copper"): 1}
    for i in range(camadas):
        a, c, d, e = x0 + i * passo, z0 + i * passo, x1 - i * passo, z1 - i * passo
        if a > d or c > e:
            break
        box(b, r, a, y + i, c, d, y + i, e, pesos)
        anel(b, r, a, c, d, e, y + i, estagio)
    if topo:
        i = camadas
        a, c, d, e = x0 + i * passo, z0 + i * passo, x1 - i * passo, z1 - i * passo
        for x in range(a, d + 1):
            for z in range(c, e + 1):
                b.slab(x, y + i, z, cu(estagio, "cut_copper_slab"))


# um quadrante de cada roda (u >= 0, v >= 0): aro, dentes retos e dentes de canto (escadas, para arredondar)
RODAS = {
    2: ([(2, 0), (2, 1), (1, 2), (0, 2)], [(3, 0), (0, 3)], [(2, 2)]),
    3: ([(3, 0), (3, 1), (3, 2), (2, 2), (2, 3), (1, 3), (0, 3)], [(4, 0), (4, 2), (2, 4), (0, 4)], []),
    4: ([(4, 0), (4, 1), (4, 2), (3, 2), (3, 3), (2, 3), (2, 4), (1, 4), (0, 4)], [(5, 0), (5, 2), (2, 5), (0, 5)], [(4, 3), (3, 4)]),
    5: ([(5, 0), (5, 1), (5, 2), (4, 2), (4, 3), (4, 4), (3, 4), (2, 4), (2, 5), (1, 5), (0, 5)], [(6, 0), (6, 2), (2, 6), (0, 6)], [(5, 4), (4, 5)]),
}


def engrenagem(b, cx, cy, k, R, estagio, eixo="z", cubo=None, fundo="deepslate_tiles"):
    """roda em pé no plano z=k (eixo='z') ou x=k (eixo='x'): aro redondo, dentes, raios, cubo e vãos escuros
    (fundo=None deixa os vãos abertos, só quando o aro já é contínuo)"""
    aro, raio_, miolo = cu(estagio, "cut_copper"), cu(estagio), cu(estagio, "chiseled_copper")

    def p(u, v, m, **st):
        x, z = (cx + u, k) if eixo == "z" else (k, cx + u)
        if 0 <= x < b.size[0] and 0 <= z < b.size[2] and 0 <= cy + v < b.size[1]:
            b.set(x, cy + v, z, m, **st)

    borda, dentes, cantos = RODAS[R]
    quad = ((1, 1), (-1, 1), (1, -1), (-1, -1))
    alt = {v: max(u for u, w in borda if w == v) for v in {w for _, w in borda}}
    for s, t in quad:
        for v, m in alt.items():  # vãos
            for u in range(0, m):
                if fundo and (u, v) not in borda:
                    p(u * s, v * t, fundo)
        for u, v in borda:
            p(u * s, v * t, aro)
        for u, v in dentes:
            p(u * s, v * t, aro)
        for u, v in cantos:  # escada com o lado cheio voltado para o cubo
            alto = ("w" if s > 0 else "e") if eixo == "z" else ("n" if s > 0 else "s")
            p(u * s, v * t, cu(estagio, "cut_copper_stairs"), weirdo_direction={"e": 0, "w": 1, "s": 2, "n": 3}[alto], upside_down_bit=t < 0)
    for i in range(1, R):
        for u, v in ((i, 0), (-i, 0), (0, i), (0, -i)):
            p(u, v, raio_)
    if R >= 4:
        for i in range(1, R - 1):
            for s, t in quad:
                p(i * s, i * t, raio_)
    for u in (-1, 0, 1):
        for v in (-1, 0, 1):
            if R >= 4 or not (u and v):
                p(u, v, miolo)
    p(0, 0, cubo or "polished_blackstone")


def cano(b, pontos, estagio, junta=3):
    """cano de blocos entre pontos alinhados, com colares cinzelados nas dobras e a cada `junta`"""
    n = 0
    for (a, c) in zip(pontos, pontos[1:]):
        passos = max(abs(c[i] - a[i]) for i in range(3))
        for s in range(passos + 1):
            q = tuple(a[i] + (c[i] - a[i]) * s // max(passos, 1) for i in range(3))
            dobra = s in (0, passos)
            b.set(*q, cu(estagio, "chiseled_copper") if dobra or n % junta == 0 else cu(estagio, "cut_copper"))
            n += 1


def chamine(b, r, x, z, y0, y1, estagio, aro=OXI):
    """chaminé 3x3 oca no topo; a fogueira (só fumaça) fica presa dentro dela"""
    for y in range(y0, y1 + 1):
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if dx or dz:
                    m = cu(aro, "cut_copper") if y == y1 else cu(estagio, "chiseled_copper") if (y1 - y) % 4 == 2 and not (dx and dz) \
                        else pick(r, {cu(estagio, "cut_copper"): 4, cu(estagio): 2, "deepslate_bricks": 1})
                    b.set(x + dx, y, z + dz, m)
        if y < y1 - 2:
            b.set(x, y, z, "deepslate_bricks")
    b.set(x, y1 - 2, z, "campfire", extinguished=False, **{"minecraft:cardinal_direction": "south"})
    b.set(x, y1 - 1, z, "air")
    b.set(x, y1, z, "air")


def tubo(b, r, x, z, y0, y1, estagio):
    """chaminé fina de 1 bloco, com colares e boca de grade"""
    for y in range(y0, y1 + 1):
        b.set(x, y, z, cu(estagio, "chiseled_copper" if (y1 - y) % 3 == 0 else "cut_copper"))
    b.set(x, y1 + 1, z, cu(estagio, "copper_grate"))


def bulbo(b, x, y, z, estagio=NOVO):
    b.set(x, y, z, cu(estagio, "copper_bulb"), lit=True, powered_bit=False)


def lanterna(b, x, y, z, pendurada=True, estagio=None):
    """lanterna comum: a de cobre queima verde e o concept é âmbar"""
    b.set(x, y, z, "lantern", hanging=pendurada)


def corrente(b, x, y0, y1, z, estagio=NOVO):
    for y in range(y0, y1 + 1):
        b.set(x, y, z, cu(estagio, "copper_chain"), pillar_axis="y")


def grade(b, x, y, z, estagio=NOVO):
    b.set(x, y, z, cu(estagio, "copper_bars"))


def bau(b, x, y, z, face):
    b.set(x, y, z, "chest", **{"minecraft:cardinal_direction": face})
    CHESTS[b.name] = (x, y, z)


def cardinal(b, x, y, z, bloco, face):
    b.set(x, y, z, bloco, **{"minecraft:cardinal_direction": face})


def cipo(b, x, y, z, apoio, n=1):
    bit, (dx, dz) = {"s": (1, (0, 1)), "w": (2, (-1, 0)), "n": (4, (0, -1)), "e": (8, (1, 0))}[apoio]
    for i in range(n):
        m = b.get(x + dx, y - i, z + dz)
        if y - i < 1 or m in (None, AIR) or any(k in m for k in ("stairs", "slab", "vine", "bars", "chain", "grate")) or b.get(x, y - i, z) not in (None, AIR):
            break
        b.set(x, y - i, z, "vine", vine_direction_bits=bit)


def oficina_base(name, seed, w, h, d, x0, z0, x1, z1):
    """fundação de ardósia, soleira calçada e interior com piso próprio"""
    r = random.Random(seed)
    b = Build(name, w, h, d)
    cx = w // 2
    DOORS[name] = (cx, z0)
    for x in range(x0 - 1, x1 + 2):
        for z in range(z0 - 1, z1 + 2):
            if 0 <= x < w and 0 <= z < d and not (x in (x0 - 1, x1 + 1) and z in (z0 - 1, z1 + 1)):
                put(b, r, x, 0, z, {"cobbled_deepslate": 3, "deepslate_bricks": 3, "tuff": 1, "moss_block": 1})
    box(b, r, x0, 0, z0, x1, 0, z1, {"polished_tuff": 4, "tuff_bricks": 3, "waxed_exposed_cut_copper": 1, "polished_deepslate": 2})
    for x in range(cx - 1, cx + 2):
        for z in range(0, z0 + 1):
            put(b, r, x, 0, z, PISO)
    return b, r, cx


def porta(b, r, cx, z0, estagio, meia=1, alt=3, moldura=None):
    """vão aberto com arco: ombreiras, verga e cantos arredondados por escadas invertidas"""
    m = moldura or cu(estagio, "cut_copper")
    for y in range(1, alt + 1):
        for x in range(cx - meia, cx + meia + 1):
            b.set(x, y, z0, "air")
        for x in (cx - meia - 1, cx + meia + 1):
            b.set(x, y, z0, cu(estagio, "chiseled_copper") if y == alt else m)
    for x in range(cx - meia - 1, cx + meia + 2):
        b.set(x, alt + 1, z0, m)
    if meia:
        e = cu(estagio, "cut_copper_stairs")
        b.stair(cx - meia, alt, z0, e, "w", top=True)
        b.stair(cx + meia, alt, z0, e, "e", top=True)


def limpar_boca(b, cx, z0, h=4):
    for x in range(cx - 1, cx + 2):
        vazio(b, x, 1, 0, x, 3 if x != cx else h - 1, z0 - 1)


def portico(b, r, cx, z0, estagio):
    """arco de cano na borda z = 0: é a entrada que o jogo usa (NPC um à frente e um ao lado), ligada à parede"""
    for x in (cx - 2, cx + 2):
        for y in range(1, 5):
            b.set(x, y, 0, cu(estagio, "chiseled_copper" if y in (1, 4) else "cut_copper"))
        for z in range(1, z0):
            if b.get(x, 4, z) in (None, AIR):
                b.set(x, 4, z, cu(estagio, "cut_copper"))
    for x in range(cx - 1, cx + 2):
        b.set(x, 4, 0, cu(estagio, "cut_copper"))
    bulbo(b, cx, 5, 0, estagio)
    for x in range(cx - 1, cx + 2):
        for y in (1, 2, 3):
            if b.get(x, y, 0) is None:
                b.set(x, y, 0, "air")


def janela_grade(b, x, y, z, estagio=NOVO, larg=1, alt=2):
    for i in range(larg):
        for j in range(alt):
            grade(b, x + i, y + j, z, estagio)


def ligar(b):
    """conexões das grades e cercas (a estrutura não recalcula sozinha)"""
    lados = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
    fora = ("air", "stairs", "slab", "chain", "lantern", "vine", "carpet", "campfire", "rail", "rod", "trapdoor", "anvil", "chest")
    for (x, y, z), (n, _) in sorted(b.b.items()):
        if not (n.endswith("copper_bars") or n.endswith("_fence")):
            continue
        con = {}
        for nome, (dx, dz) in lados.items():
            m = b.get(x + dx, y, z + dz) or AIR
            con["minecraft:connection_" + nome] = not any(m.endswith(k) or k + "_" in m for k in fora)
        b.set(x, y, z, n, **con)
    return b


def finalizar(b, seed=1):
    r = random.Random(seed)
    for (x, y, z), (n, _) in sorted(b.b.items()):
        if y == 1 and n != AIR and b.get(x, 0, z) in (None, AIR):
            put(b, r, x, 0, z, BASE)
    return ligar(b)


def interior(b, x0, z0, x1, z1, y1):
    vazio(b, x0, 1, z0, x1, y1, z1)


# ------------------------------------------------------------------ Coração-forja
def coracao():
    r = random.Random(7)
    b = Build("forjado_coracao", 19, 24, 19)
    c, fz = 9, 6
    # praça: lajotas claras com remendos de cobre e grelhas, borda de ardósia
    for x in range(19):
        for z in range(19):
            if (x in (0, 18) and z in (18, 17)):
                continue
            borda = x in (0, 18) or z in (0, 18)
            put(b, r, x, 0, z, BASE if borda else {"polished_andesite": 4, "polished_tuff": 3, "waxed_weathered_cut_copper": 2,
                                                   "waxed_exposed_cut_copper": 1, "tuff_bricks": 2})
    for x, z in ((4, 3), (14, 3), (5, 10), (13, 10), (3, 7), (15, 7), (c, 1)):
        for dx in (0, 1):
            if 0 <= x + dx < 19:
                b.set(x + dx, 0, z, cu(EXP, "copper_grate"))
    # anel de lâmpadas de cobre embutidas em volta da forja
    for i in range(12):
        a = i * math.pi / 6 + math.pi / 12
        bulbo(b, c + round(math.cos(a) * 5.4), 0, fz + round(math.sin(a) * 5.4), EXP if i % 3 == 0 else NOVO)

    # ---- forja: base com calhas de brasa, quatro pernas, coração aceso, coroa
    for x in range(c - 3, c + 4):
        for z in range(fz - 3, fz + 4):
            u, v = abs(x - c), abs(z - fz)
            if u == 3 and v == 3:
                continue
            if max(u, v) == 3:
                if (u == 3 and v == 2) or (v == 3 and u == 2):
                    b.set(x, 0, z, "magma")
                    b.slab(x, 1, z, "polished_deepslate_slab")
                else:
                    b.stair(x, 1, z, "deepslate_tile_stairs", "s" if z < fz else "n") if u < 2 and v == 3 else \
                        b.stair(x, 1, z, "deepslate_tile_stairs", "e" if x < c else "w")
            else:
                put(b, r, x, 1, z, ESCURO)
    for sx in (-1, 1):
        for sz in (-1, 1):
            for y in range(2, 5):
                put(b, r, c + 2 * sx, y, fz + 2 * sz, {cu(NOVO): 3, cu(NOVO, "cut_copper"): 2, cu(EXP): 1})
            b.set(c + 2 * sx, 2, fz + 3 * sz, cu(NOVO, "cut_copper"))
            b.set(c + 3 * sx, 2, fz + 2 * sz, cu(NOVO, "cut_copper"))
            b.stair(c + sx, 4, fz + 2 * sz, "deepslate_tile_stairs", "w" if sx < 0 else "e", top=True)
            b.stair(c + 2 * sx, 4, fz + sz, "deepslate_tile_stairs", "n" if sz < 0 else "s", top=True)
    # o coração: brasa (magma) e luz por dentro, visível pelos quatro arcos
    for x in range(c - 1, c + 2):
        for z in range(fz - 1, fz + 2):
            meio = x == c or z == fz
            b.set(x, 2, z, "shroomlight" if meio else "magma")
            if meio:
                b.set(x, 3, z, "ochre_froglight" if (x, z) == (c, fz) else "shroomlight", **({"pillar_axis": "y"} if (x, z) == (c, fz) else {}))
    b.set(c, 4, fz, "shroomlight")
    for d in (-2, 2):
        b.set(c + d, 4, fz, "deepslate_tiles")
        b.set(c, 4, fz + d, "deepslate_tiles")
        b.set(c + d, 2, fz, "air")
        b.set(c, 2, fz + d, "air")
    for x in range(c - 2, c + 3):
        for z in range(fz - 2, fz + 3):
            if max(abs(x - c), abs(z - fz)) == 2:
                put(b, r, x, 5, z, {cu(NOVO): 4, cu(NOVO, "cut_copper"): 2, cu(NOVO, "chiseled_copper"): 1})
            else:
                b.set(x, 5, z, "shroomlight" if (x, z) == (c, fz) else "magma")
    for x in range(c - 2, c + 3):  # beirada arredondada da coroa
        for z in range(fz - 2, fz + 3):
            if abs(x - c) == 2 and abs(z - fz) == 2:
                b.slab(x, 6, z, cu(NOVO, "cut_copper_slab"))
            elif max(abs(x - c), abs(z - fz)) == 2:
                put(b, r, x, 6, z, {"polished_blackstone_bricks": 3, "deepslate_tiles": 2, "polished_blackstone": 1})
    for x in range(c - 1, c + 2):
        for z in range(fz - 1, fz + 2):
            b.set(x, 6, z, "shroomlight" if (x + z) % 2 else "magma")
    # mesinhas verdes com braseiros, como no concept
    for sx in (-1, 1):
        for x in (c + 5 * sx, c + 6 * sx):
            put(b, r, x, 1, fz - 1, {cu(OXI, "cut_copper"): 1, cu(OXI): 1, cu(GAS, "cut_copper"): 1})
        lanterna(b, c + 5 * sx, 2, fz - 1, False, NOVO)
        b.set(c + 6 * sx, 2, fz - 1, cu(NOVO, "copper_bulb"), lit=True, powered_bit=False)

    # ---- guarda-corpo da praça e postes com lâmpada
    for x in range(1, 18):
        if abs(x - c) > 2:
            grade(b, x, 1, 0)
    for z in range(1, 9):
        grade(b, 0, 1, z)
        grade(b, 18, 1, z)
    for x, z in ((0, 0), (18, 0), (c - 3, 0), (c + 3, 0), (0, 9), (18, 9)):
        b.set(x, 1, z, cu(OXI, "chiseled_copper"))
        b.set(x, 2, z, cu(OXI, "cut_copper"))
        bulbo(b, x, 3, z)

    # ---- corpo dos fundos: parede escura atrás das rodas
    for x in range(5, 14):
        for z in range(13, 18):
            for y in range(1, 17):
                if z == 13:
                    costela = x in (5, 13) or y in (7, 16)
                    put(b, r, x, y, z, {cu(EXP, "cut_copper"): 3, cu(GAS): 1} if costela else ESCURO)
                elif x in (5, 13) or z == 17 or y == 16:
                    put(b, r, x, y, z, ESCURO if y < 8 else {**ESCURO, cu(EXP): 3})
    for x in (6, 12):
        for y in (14, 15):
            bulbo(b, x, y, 13, EXP)
    # ---- duas torres laterais em dois andares, telhados verdes em degraus
    for x0, alto in ((13, 0), (1, -1)):
        x1 = x0 + 4
        for y in range(1, 8):
            paredes(b, r, x0, 13, x1, 17, y, y, (parede_cu(EXP, GAS) if x0 == 13 else parede_cu(NOVO, EXP)) if y < 4 else parede_cu(GAS, EXP) if y < 6 else parede_cu(OXI, GAS),
                    quina=cu(OXI if x0 == 13 else EXP, "cut_copper"))
        for x in (x0 + 1, x0 + 3):  # respiros acesos embaixo
            b.set(x, 2, 13, "shroomlight")
            grade(b, x, 2, 12, EXP)
            b.set(x, 1, 12, cu(EXP, "cut_copper"))
        telhado(b, r, x0 - 1, 12, x1 + 1, 18, 8, OXI, camadas=2, topo=False)
        y1 = 14 + alto
        paredes(b, r, x0 + 1, 14, x0 + 3, 16, 10, y1, parede_cu(GAS, OXI), quina=cu(EXP, "cut_copper"))
        for y in range(10, y1 - 1):
            grade(b, x0 + 2, y, 14, NOVO)
        b.set(x0 + 2, 11, 15, "shroomlight")
        b.set(x0 + 2, 10, 15, "deepslate_bricks")
        telhado(b, r, x0, 13, x1, 17, y1 + 1, OXI, camadas=2)
    # ---- coroa central: telhado, chaminés gigantes e colunas com parapeito
    telhado(b, r, 5, 12, 13, 18, 17, OXI, camadas=2, topo=False)
    for x in range(7, 12):
        grade(b, x, 19, 13, EXP)
    chamine(b, r, 7, 15, 19, 23, NOVO)
    chamine(b, r, 11, 15, 19, 22, EXP)
    for x in (5, 13):
        for y in range(18, 21 if x == 5 else 22):
            b.set(x, y, 13, cu(NOVO, "cut_copper"))
    # ---- rodas: a gigante no meio, pequena em cima e outra embaixo ao lado da forja
    engrenagem(b, c, 11, 12, 5, NOVO)
    engrenagem(b, c + 1, 18, 11, 2, EXP)
    b.set(c + 1, 18, 12, "polished_deepslate")
    engrenagem(b, 4, 4, 11, 2, EXP)
    b.set(4, 4, 12, "polished_deepslate")
    engrenagem(b, 15, 5, 11, 2, NOVO)
    b.set(15, 5, 12, "polished_deepslate")
    b.set(9, 11, 11, "waxed_oxidized_chiseled_copper")
    # ---- canos em pescoço de ganso emoldurando a forja
    cano(b, [(16, 1, 10), (16, 7, 10), (16, 7, 12)], OXI)
    cano(b, [(2, 1, 10), (2, 6, 10), (2, 6, 12)], NOVO)
    for x, e in ((16, OXI), (2, NOVO)):
        for dx, dz in ((1, 0), (-1, 0), (0, -1)):
            b.stair(x + dx, 1, 10 + dz, cu(e, "cut_copper_stairs"), "w" if dx > 0 else "e" if dx < 0 else "s")
    # caixotes e tambores encostados
    for x, y, z, m in ((3, 1, 11, "barrel"), (4, 1, 12, "crafting_table"), (3, 1, 12, "barrel"), (3, 2, 12, "barrel"), (14, 1, 12, "barrel"),
                       (15, 1, 12, "cartography_table")):
        b.set(x, y, z, m, **({"facing_direction": 1} if m == "barrel" else {}))
    for x, y in ((14, 7), (15, 7), (3, 7), (17, 7), (1, 7), (8, 16), (13, 15)):
        cipo(b, x, y, 12 if x != 8 else 11, "s", r.randint(3, 5))
    vazio(b, 1, 1, 1, 17, 6, 9)
    return finalizar(b, 7)


# ------------------------------------------------------------------ oficinas
def mercador():
    """concept, prédio da esquerda: torre atrás com telhado piramidal + ala baixa em degraus, duas rodas; cobre novo"""
    b, r, cx = oficina_base("forjado_oficina_mercador", 21, 13, 16, 13, 2, 3, 10, 11)
    interior(b, 3, 4, 9, 10, 5)
    for y in range(1, 6):
        paredes(b, r, 2, 3, 10, 11, y, y, BASE if y == 1 else parede_cu(NOVO, EXP), quina=cu(EXP, "cut_copper") if y > 1 else "polished_deepslate")
    porta(b, r, cx, 3, NOVO)
    limpar_boca(b, cx, 3)
    for x in (2, 10):  # contrafortes verdes na frente
        for y in range(1, 5 if x == 2 else 4):
            b.set(x, y, 2, cu(OXI, "chiseled_copper" if y == 1 else "cut_copper"))
    for z in (6, 8):
        janela_grade(b, 2, 2, z, EXP)
    # telhado baixo da ala da frente em degraus
    telhado(b, r, 1, 2, 11, 9, 6, OXI, camadas=2, topo=False)
    # torre nos fundos
    box(b, r, 2, 6, 8, 10, 6, 11, {cu(OXI, "cut_copper"): 1, cu(OXI): 1})
    for y in range(7, 12):
        paredes(b, r, 3, 6, 9, 11, y, y, parede_cu(NOVO, EXP), quina=cu(EXP, "cut_copper"))
    for x in (4, 5):
        for y in (8, 9, 10):
            grade(b, x, y, 6, EXP)
            b.set(x, y, 7, "deepslate_tiles")
    telhado(b, r, 2, 5, 10, 12, 12, OXI, camadas=3, topo=True)
    # rodas: pequena na torre com cano, grande no canto direito da ala
    engrenagem(b, 4, 9, 5, 3, NOVO, cubo="polished_deepslate")
    cano(b, [(10, 7, 4), (10, 9, 4), (9, 9, 4)], EXP)
    engrenagem(b, 3, 4, 1, 2, EXP)
    b.set(3, 4, 2, "polished_deepslate")
    lanterna(b, 8, 4, 2, True, NOVO)
    b.stair(8, 5, 2, cu(NOVO, "cut_copper_stairs"), "s", top=True)
    for x, n in ((8, 4), (10, 3)):
        cipo(b, x, 5, 2, "s", n)
    tubo(b, r, 10, 10, 7, 11, EXP)
    # balcão do mercador
    for x in (7, 8, 9):
        b.set(x, 1, 8, "barrel", facing_direction=1)
    bau(b, 3, 1, 10, "east")
    cardinal(b, 9, 1, 10, "blast_furnace", "west")
    b.set(3, 1, 9, "barrel", facing_direction=1)
    b.set(3, 2, 9, cu(NOVO, "copper_bulb"), lit=True, powered_bit=False)
    lanterna(b, cx, 5, 7)
    b.set(2, 1, 1, "barrel", facing_direction=1)
    portico(b, r, cx, 3, OXI)
    return finalizar(b, 21)


def missoes():
    """concept, prédio da direita: portal em arco, andar verde com janela gradeada e torre alta; gradiente oxidado embaixo/novo em cima"""
    b, r, cx = oficina_base("forjado_oficina_missoes", 33, 13, 16, 13, 2, 3, 10, 11)
    interior(b, 3, 4, 9, 10, 5)
    for y, m in ((1, BASE), (2, parede_cu(EXP, NOVO)), (3, parede_cu(EXP, NOVO)), (4, parede_cu(EXP, GAS)), (5, parede_cu(GAS, OXI)), (6, parede_cu(OXI, GAS))):
        paredes(b, r, 2, 3, 10, 11, y, y, m, quina=cu(NOVO, "cut_copper") if 1 < y < 5 else "polished_deepslate" if y == 1 else cu(OXI, "cut_copper"))
    porta(b, r, cx, 3, NOVO)
    limpar_boca(b, cx, 3)
    telhado(b, r, 2, 3, 10, 11, 7, OXI, camadas=2, topo=False)
    for y in range(9, 12):
        paredes(b, r, 4, 4, 8, 8, y, y, parede_cu(OXI, GAS), quina=cu(GAS, "cut_copper"))
        for x in (5, 6, 7):
            if y < 11:
                grade(b, x, y, 4, NOVO)
                b.set(x, y, 5, "shroomlight" if (x, y) == (6, 9) else "deepslate_tiles")
    paredes(b, r, 4, 4, 8, 8, 12, 12, parede_cu(NOVO, EXP))
    telhado(b, r, 3, 3, 9, 9, 13, OXI, camadas=2)
    # cano verde em L na fachada, sobre base cinzelada
    cano(b, [(9, 1, 1), (9, 5, 1), (9, 5, 2)], OXI)
    for x, dirx in ((8, "e"), (10, "w")):
        b.stair(x, 1, 1, cu(OXI, "cut_copper_stairs"), dirx)
    # cano de cobre novo na lateral direita
    cano(b, [(3, 10, 6), (1, 10, 6), (1, 3, 6), (2, 3, 6)], NOVO)
    # feixe de chaminés verdes no canto de trás
    for x, z, h in ((1, 9, 9), (1, 10, 11), (0, 10, 8), (1, 11, 8)):
        for y in range(1, h + 1):
            b.set(x, y, z, cu(OXI, "chiseled_copper" if y % 4 == 0 else "cut_copper"))
    chamine(b, r, 9, 10, 9, 12, EXP)
    for x, n in ((3, 3), (10, 4)):
        cipo(b, x, 6, 2, "s", n)
    for x in (3,):
        b.set(x, 1, 2, "barrel", facing_direction=1)
    lanterna(b, 8, 4, 2, True, NOVO)
    b.stair(8, 5, 2, cu(EXP, "cut_copper_stairs"), "s", top=True)
    b.set(3, 1, 10, "lectern", **{"minecraft:cardinal_direction": "south"})
    b.set(4, 1, 10, "bookshelf")
    b.set(5, 1, 10, "bookshelf")
    b.set(5, 2, 10, "bookshelf")
    bau(b, 9, 1, 10, "north")
    b.set(9, 1, 9, "barrel", facing_direction=1)
    lanterna(b, cx, 6, 7)
    portico(b, r, cx, 3, NOVO)
    return finalizar(b, 33)


def mestre():
    """galpão de abóbada de berço, frontão com roda grande e duas chaminés; cobre envelhecido (weathered)"""
    b, r, cx = oficina_base("forjado_oficina_mestre", 45, 13, 16, 13, 2, 3, 10, 11)
    interior(b, 3, 4, 9, 10, 4)
    for y in range(1, 5):
        paredes(b, r, 2, 3, 10, 11, y, y, BASE if y < 3 else parede_cu(GAS, EXP), quina="polished_deepslate" if y < 3 else cu(EXP, "cut_copper"))
    # abóbada: perfil em arco ao longo de z, costelas oxidadas
    perfil = {1: 5, 2: 7, 3: 8, 4: 9, 5: 9, 6: 9, 7: 9, 8: 9, 9: 8, 10: 7, 11: 5}
    for x, h in perfil.items():
        for z in range(3, 12):
            costela = z in (3, 7, 11)
            e = EXP if costela else OXI if h >= 8 else GAS
            frente = z in (3, 11)
            if frente:  # frontões
                for y in range(5, h):
                    put(b, r, x, y, z, parede_cu(GAS, EXP) if z == 3 else parede_cu(GAS, OXI))
            put(b, r, x, h, z, {cu(e, "cut_copper"): 5, cu(e): 2, cu(e, "chiseled_copper"): 1})
            if h < 9:  # fecha o degrau entre uma coluna e outra
                viz = perfil.get(x + (1 if x < cx else -1), h)
                for y in range(h + 1, viz):
                    put(b, r, x, y, z, {cu(e, "cut_copper"): 3, cu(e): 1})
                b.stair(x, max(h + 1, viz), z, cu(e, "cut_copper_stairs"), "e" if x < cx else "w")
            elif costela:
                b.slab(x, h + 1, z, cu(EXP, "cut_copper_slab"))
    for x, lado in ((0, "e"), (12, "w")):
        for z in range(3, 12):
            b.stair(x, 5, z, cu(OXI if z not in (3, 7, 11) else EXP, "cut_copper_stairs"), lado)
            put(b, r, x + (1 if x == 0 else -1), 5, z, parede_cu(OXI))
    porta(b, r, cx, 3, EXP)
    limpar_boca(b, cx, 3)
    # roda grande no frontão
    engrenagem(b, cx, 9, 2, 3, NOVO)
    b.set(cx, 9, 1, cu(OXI, "chiseled_copper"))
    for x in (3, 9):
        janela_grade(b, x, 2, 3, NOVO, 1, 2)
        b.set(x, 2, 4, "shroomlight")
        b.set(x, 1, 4, "deepslate_bricks")
        for y in range(1, 5):
            b.set(x - 1 if x == 3 else x + 1, y, 2, cu(EXP, "chiseled_copper" if y in (1, 4) else "cut_copper"))
    for z in (5, 7, 9):
        janela_grade(b, 10, 2, z, EXP)
    chamine(b, r, 11, 10, 1, 13, GAS, aro=NOVO)
    chamine(b, r, 1, 10, 1, 11, EXP)
    cano(b, [(11, 13 - 6, 8), (11, 7, 4), (11, 1, 4)], NOVO)
    b.set(3, 1, 10, "smithing_table")
    cardinal(b, 7, 1, 9, "anvil", "east")
    cardinal(b, 8, 1, 10, "blast_furnace", "north")
    cardinal(b, 9, 1, 10, "blast_furnace", "north")
    bau(b, 3, 1, 8, "east")
    lanterna(b, cx, 8, 7)
    b.set(cx, 9, 7, b.get(cx, 9, 7) or cu(OXI))
    for x, n in ((1, 3), (11, 4)):
        cipo(b, x, 4, 2, "s", n)
    portico(b, r, cx, 3, EXP)
    return finalizar(b, 45)


def guarda():
    """torre-bastião: base larga, fuste alto, mirante com parapeito e farol; cobre exposto"""
    b, r, cx = oficina_base("forjado_oficina_guarda", 57, 13, 16, 13, 3, 3, 9, 10)
    interior(b, 4, 4, 8, 9, 4)
    for y in range(1, 6):
        paredes(b, r, 3, 3, 9, 10, y, y, BASE if y < 3 else parede_cu(EXP, NOVO), quina="polished_deepslate" if y < 3 else cu(GAS, "cut_copper"))
    porta(b, r, cx, 3, GAS)
    limpar_boca(b, cx, 3)
    for x in (2, 10):  # contrafortes escalonados
        for z, h in ((3, 6), (10, 7)):
            for y in range(1, h + 1):
                put(b, r, x, y, z, BASE if y < 3 else {cu(GAS, "cut_copper"): 3, cu(GAS): 1})
            b.stair(x, h + 1, z, cu(OXI, "cut_copper_stairs"), "e" if x == 2 else "w")
    telhado(b, r, 2, 2, 10, 11, 6, GAS, camadas=1, topo=False)
    for y in range(7, 11):
        paredes(b, r, 4, 4, 8, 9, y, y, parede_cu(EXP, NOVO), quina=cu(OXI, "cut_copper"))
    for x in (6,):
        janela_grade(b, x, 8, 4, NOVO, 1, 3)
        b.set(x, 8, 5, "shroomlight")
        b.set(x, 7, 5, "deepslate_bricks")
    telhado(b, r, 2, 3, 10, 11, 11, OXI, camadas=1, topo=False)  # piso do mirante em balanço
    for x in range(2, 11):
        for z in range(3, 12):
            if x in (2, 10) or z in (3, 11):
                if x in (2, 6, 10) and z in (3, 7, 11):
                    b.set(x, 12, z, cu(EXP, "cut_copper"))
                    b.slab(x, 13, z, cu(OXI, "cut_copper_slab"))
                else:
                    grade(b, x, 12, z, NOVO)
    # farol central: lâmpada sob cúpula pequena
    for x, z in ((5, 6), (7, 6), (5, 8), (7, 8)):
        for y in (12, 13):
            grade(b, x, y, z, EXP)
    bulbo(b, 6, 12, 7)
    b.set(6, 13, 7, cu(NOVO, "chiseled_copper"))
    telhado(b, r, 4, 5, 8, 9, 14, OXI, camadas=1, topo=False)
    b.set(6, 15, 7, cu(NOVO, "lightning_rod"), facing_direction=1, powered_bit=False)
    # roda lateral e canos
    engrenagem(b, 6, 6, 11, 3, NOVO, eixo="x", cubo="polished_deepslate")
    b.set(10, 6, 6, "polished_deepslate")
    engrenagem(b, 6, 9, 3, 2, NOVO, cubo="polished_deepslate")
    cano(b, [(1, 1, 8), (1, 9, 8), (3, 9, 8)], NOVO)
    for x in (4, 8):
        lanterna(b, x, 4, 2, True, NOVO)
        b.stair(x, 5, 2, cu(GAS, "cut_copper_stairs"), "s", top=True)
    b.set(4, 1, 9, "grindstone", attachment="standing", direction=0)
    b.set(5, 1, 9, "smithing_table")
    bau(b, 8, 1, 9, "north")
    b.set(8, 1, 7, "barrel", facing_direction=1)
    lanterna(b, cx, 4, 7)
    b.set(cx, 5, 7, cu(EXP))
    portico(b, r, cx, 3, NOVO)
    return finalizar(b, 57)


def morador1():
    """oficina de telhado dente-de-serra com claraboias acesas e chaminé alta; cobre esverdeando (weathered → oxidado)"""
    b, r, cx = oficina_base("forjado_oficina_morador1", 69, 13, 16, 13, 1, 3, 11, 11)
    interior(b, 2, 4, 10, 10, 4)
    for y in range(1, 6):
        paredes(b, r, 1, 3, 11, 11, y, y, BASE if y == 1 else parede_cu(GAS, OXI) if y < 4 else parede_cu(OXI, GAS), quina="polished_deepslate" if y < 3 else cu(EXP, "cut_copper"))
    porta(b, r, cx, 3, EXP)
    limpar_boca(b, cx, 3)
    box(b, r, 2, 5, 4, 10, 5, 10, {cu(GAS, "cut_copper"): 3, cu(GAS): 1, "deepslate_tiles": 1})
    # três dentes de serra: rampa de escadas subindo para +x, face vertical envidraçada
    for x0 in (1, 5, 9):
        for i in range(3):
            x, y = x0 + i, 6 + i
            for z in range(2, 13):
                b.stair(x, y, z, cu(OXI if z not in (2, 12) else NOVO, "cut_copper_stairs"), "e")
                if z in (3, 11):
                    for yy in range(6, y):
                        put(b, r, x, yy, z, parede_cu(OXI, GAS))
        xf = x0 + 2
        for z in range(3, 12):
            for yy in (6, 7):
                if z in (3, 11):
                    continue
                grade(b, xf, yy, z, NOVO)
        for z in (5, 9):
            bulbo(b, xf - 1, 6, z, EXP)
    # roda grande na fachada e roda menor engrenada
    engrenagem(b, 6, 5, 0, 3, NOVO, eixo="x", cubo="polished_deepslate")
    engrenagem(b, 10, 5, 2, 2, EXP)
    b.set(10, 5, 2, "polished_deepslate")
    chamine(b, r, 11, 9, 1, 14, EXP, aro=OXI)
    tubo(b, r, 12, 4, 1, 9, NOVO)
    janela_grade(b, 3, 2, 3, EXP, 1, 2)
    b.set(3, 2, 4, "shroomlight")
    b.set(3, 1, 4, "deepslate_bricks")
    lanterna(b, 8, 4, 2, True, NOVO)
    b.stair(8, 5, 2, cu(GAS, "cut_copper_stairs"), "s", top=True)
    for x, n in ((4, 3), (11, 2)):
        cipo(b, x, 5, 2, "s", n)
    b.set(2, 1, 10, "barrel", facing_direction=1)
    b.set(3, 1, 10, "crafting_table")
    cardinal(b, 4, 1, 10, "smoker", "north")
    bau(b, 9, 1, 10, "north")
    b.set(10, 1, 9, "barrel", facing_direction=1)
    lanterna(b, cx, 4, 7)
    portico(b, r, cx, 3, OXI)
    return finalizar(b, 69)


def morador2():
    """rotunda octogonal com cúpula oxidada, lanterna de cobre novo no topo e roda lateral"""
    b, r, cx = oficina_base("forjado_oficina_morador2", 81, 13, 16, 13, 2, 3, 10, 11)
    cz = 7
    for x, z in ((2, 3), (10, 3), (2, 11), (10, 11)):
        b.set(x, 0, z, "moss_block")

    def octo(raio):  # distância "octogonal"
        return [(x, z) for x in range(13) for z in range(13) if max(abs(x - cx), abs(z - cz), (abs(x - cx) + abs(z - cz)) * .7) <= raio + .25]

    def casca(raio):
        s = set(octo(raio))
        return [(x, z) for x, z in sorted(s) if any(q not in s for q in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)))]

    for x, z in octo(3):
        vazio(b, x, 1, z, x, 6, z)
    for y in range(1, 6):
        for x, z in casca(4):
            put(b, r, x, y, z, BASE if y == 1 else parede_cu(GAS, EXP) if y < 4 else parede_cu(OXI, GAS))
        for x, z in ((cx - 4, cz - 2), (cx - 4, cz + 2), (cx + 4, cz - 2), (cx + 4, cz + 2), (cx - 2, cz + 4), (cx + 2, cz + 4), (cx - 2, cz - 4), (cx + 2, cz - 4)):
            b.set(x, y, z, cu(EXP, "cut_copper") if y > 1 else "polished_deepslate")
    porta(b, r, cx, 3, EXP)
    limpar_boca(b, cx, 3)
    for x, z in casca(5):  # beiral
        if z >= 3 and (x, z) not in set(casca(4)):
            b.stair(x, 6, z, cu(OXI, "cut_copper_stairs"), "e" if x - cx < -3 else "w" if x - cx > 3 else "s" if z < cz else "n")
    # tambor e cúpula em anéis
    for y, raio in ((6, 4), (7, 4), (8, 4), (9, 3.3), (10, 2.4), (11, 1.2)):
        camada = octo(raio) if y >= 9 else casca(raio)
        for x, z in camada:
            meridiano = (x == cx or z == cz)
            put(b, r, x, y, z, {cu(EXP, "cut_copper"): 1} if meridiano else {cu(OXI, "cut_copper"): 4, cu(OXI): 2, cu(OXI, "chiseled_copper"): 1})
        if y >= 9:
            borda = set(casca(raio))
            for x, z in camada:
                if (x, z) in borda and x != cx and z != cz:
                    b.stair(x, y, z, cu(OXI, "cut_copper_stairs"), "e" if x < cx else "w")
    for x, z in ((cx, cz - 4), (cx - 4, cz), (cx + 4, cz)):
        for y in (7,):
            grade(b, x, y, z, NOVO)
    for x, z in ((cx - 1, cz - 1), (cx + 1, cz - 1), (cx - 1, cz + 1), (cx + 1, cz + 1)):
        grade(b, x, 12, z, NOVO)
        grade(b, x, 13, z, NOVO)
    bulbo(b, cx, 12, cz)
    telhado(b, r, cx - 1, cz - 1, cx + 1, cz + 1, 14, NOVO, camadas=1, topo=False)
    b.set(cx, 15, cz, cu(NOVO, "lightning_rod"), facing_direction=1, powered_bit=False)
    for x, z in ((cx - 1, cz), (cx + 1, cz), (cx, cz - 1), (cx, cz + 1)):
        b.set(x, 11, z, cu(EXP, "cut_copper"))
    # roda na lateral esquerda e na fachada, chaminé atrás
    engrenagem(b, cz, 4, 12, 3, NOVO, eixo="x")
    b.set(11, 4, cz, "polished_deepslate")
    engrenagem(b, cx, 7, 2, 2, NOVO)
    b.set(cx, 7, 1, cu(OXI, "chiseled_copper"))
    chamine(b, r, 2, 11, 1, 12, EXP)
    cano(b, [(1, 1, 6), (1, 5, 6), (2, 5, 6)], NOVO)
    for x, n in ((cx - 2, 3), (cx + 2, 4)):
        cipo(b, x, 5, 2, "s", n)
    b.set(4, 1, 9, "crafting_table")
    b.set(8, 1, 9, "barrel", facing_direction=1)
    bau(b, cx, 1, 10, "north")
    cardinal(b, 9, 1, 8, "blast_furnace", "west")
    lanterna(b, cx, 5, cz)
    corrente(b, cx, 6, 10, cz)
    portico(b, r, cx, 3, EXP)
    return finalizar(b, 81)


# ------------------------------------------------------------------ adereços
def adereco(name, seed, w, h, d):
    r = random.Random(seed)
    return Build(name, w, h, d), r


def chao(b, r, pesos=PISO, raio=None):
    w, _, d = b.size
    for x in range(w):
        for z in range(d):
            if math.hypot((x - (w - 1) / 2) / (w / 2), (z - (d - 1) / 2) / (d / 2)) <= (raio or 1.05) + r.uniform(-.12, .12):
                put(b, r, x, 0, z, pesos)


def roda_grande():
    b, r = adereco("forjado_engrenagem", 101, 9, 12, 5)
    chao(b, r, BASE, 1.2)
    for x in (1, 2, 6, 7):
        put(b, r, x, 1, 2, BASE)
    for x in (3, 4, 5):
        for y in (1,):
            b.set(x, y, 2, "polished_deepslate")
    engrenagem(b, 4, 6, 2, 3, NOVO, fundo=None)
    for y in range(1, 3):
        b.set(4, y, 2, b.get(4, y, 2) or cu(EXP, "cut_copper"))
    # mancais: dois pilares e um eixo atravessando o cubo
    for y in range(1, 6):
        b.set(4, y, 3, cu(OXI, "chiseled_copper" if y in (1, 5) else "cut_copper"))
    b.set(4, 6, 3, cu(OXI, "chiseled_copper"))
    b.set(2, 1, 1, cu(GAS))
    b.set(6, 1, 1, "barrel", facing_direction=1)
    bulbo(b, 6, 1, 3, EXP)
    return finalizar(b, 101)


def vagonete():
    """trilho leste-oeste sobre dormentes, com um vagão de minério feito de blocos"""
    b, r = adereco("forjado_vagonete", 111, 9, 5, 5)
    for x in range(9):
        for z in range(5):
            put(b, r, x, 0, z, {"cobbled_deepslate": 3, "cobblestone": 2, "tuff": 2} if z != 2 else {"spruce_planks": 2, "dark_oak_planks": 3})
    for x in range(9):
        if not 3 <= x <= 5:
            b.set(x, 1, 2, "rail", rail_direction=1)
    # vagão: caçamba de grades e alçapões de ferro em volta do minério
    for x, m in ((3, "raw_copper_block"), (4, "raw_iron_block"), (5, "raw_copper_block")):
        b.set(x, 1, 2, "polished_blackstone")
        b.set(x, 2, 2, m)
        for z, d in ((1, 3), (3, 2)):
            b.set(x, 2, z, "iron_trapdoor", direction=d, open_bit=True, upside_down_bit=False)
    for x, d in ((2, 1), (6, 0)):
        b.set(x, 2, 2, "iron_trapdoor", direction=d, open_bit=True, upside_down_bit=False)
    b.set(4, 3, 2, "copper_ore")
    for x in (3, 5):  # rodas
        for z, f in ((1, "north"), (3, "south")):
            b.set(x, 1, z, "polished_blackstone_button", facing_direction=2 if f == "north" else 3, button_pressed_bit=False)
    for x, z, m in ((0, 0, "raw_copper_block"), (1, 0, "copper_ore"), (0, 1, "deepslate_iron_ore"), (7, 4, "deepslate_copper_ore")):
        b.set(x, 1, z, m)
    b.set(0, 2, 0, "deepslate_gold_ore")
    lanterna(b, 8, 2, 4, False, EXP)
    b.set(8, 1, 4, "spruce_fence")
    return finalizar(b, 111)


def guindaste():
    b, r = adereco("forjado_guindaste", 121, 9, 12, 5)
    for x in range(0, 5):
        for z in range(5):
            put(b, r, x, 0, z, BASE)
    for x in range(1, 4):
        for z in range(1, 4):
            put(b, r, x, 1, z, BASE)
    for y in range(2, 11):
        b.set(2, y, 2, cu(NOVO, "chiseled_copper" if y % 3 == 0 else "cut_copper"))
    for x, z, lado in ((1, 2, "e"), (3, 2, "w"), (2, 1, "s"), (2, 3, "n")):
        b.stair(x, 2, z, cu(NOVO, "cut_copper_stairs"), lado)
    # lança, contrapeso e escora diagonal
    for x in range(0, 9):
        b.set(x, 10, 2, cu(NOVO, "chiseled_copper" if x in (0, 2, 8) else "cut_copper"))
    b.set(0, 9, 2, cu(GAS))
    b.set(1, 9, 2, cu(GAS))
    for i in range(3):
        b.stair(3 + i, 7 + i, 2, cu(EXP, "cut_copper_stairs"), "e", top=True)
        if i:
            b.set(3 + i, 6 + i, 2, cu(EXP, "cut_copper"))
    b.set(2, 11, 2, cu(NOVO, "lightning_rod"), facing_direction=1, powered_bit=False)
    corrente(b, 8, 5, 9, 2, EXP)
    b.set(8, 4, 2, cu(NOVO, "chiseled_copper"))
    b.set(8, 3, 2, cu(NOVO, "cut_copper"))
    for y in (4, 5, 6):  # guincho: tambor de grades com manivela
        b.set(2, y, 1, "polished_blackstone" if y == 5 else cu(EXP, "chiseled_copper"))
    b.set(1, 5, 1, cu(EXP, "cut_copper"))
    b.set(3, 5, 1, cu(EXP, "cut_copper"))
    b.set(7, 0, 2, "cobblestone")
    for x, z, m in ((4, 0, "barrel"), (4, 4, "raw_copper_block")):
        b.set(x, 1, z, m, **({"facing_direction": 1} if m == "barrel" else {}))
    return finalizar(b, 121)


def canos():
    b, r = adereco("forjado_canos", 131, 7, 8, 5)
    chao(b, r)
    cano(b, [(1, 1, 2), (1, 5, 2), (5, 5, 2), (5, 1, 2)], OXI)
    cano(b, [(3, 5, 2), (3, 7, 2)], GAS)
    cano(b, [(3, 5, 2), (3, 2, 2)], NOVO)
    b.set(3, 5, 2, cu(EXP, "chiseled_copper"))
    b.set(3, 1, 2, "polished_deepslate")
    b.set(3, 3, 1, cu(NOVO, "copper_trapdoor"), direction=3, open_bit=True, upside_down_bit=False)  # volante
    cano(b, [(5, 3, 2), (6, 3, 2), (6, 3, 4), (6, 1, 4)], EXP)
    for x in (1, 5):
        for dz, lado in ((-1, "s"), (1, "n")):
            b.stair(x, 1, 2 + dz, cu(OXI, "cut_copper_stairs"), lado)
    b.set(3, 7, 2, cu(GAS, "copper_grate"))
    lanterna(b, 2, 4, 2, True, EXP)
    return finalizar(b, 131)


def bigorna():
    b, r = adereco("forjado_bigorna", 141, 7, 7, 7)
    chao(b, r, {"polished_tuff": 3, "tuff_bricks": 2, "waxed_exposed_cut_copper": 2, "polished_deepslate": 2})
    cardinal(b, 2, 1, 2, "anvil", "east")
    cardinal(b, 4, 1, 4, "blast_furnace", "north")
    cardinal(b, 5, 1, 4, "blast_furnace", "north")
    for x in (4, 5):
        for y in (2, 3):
            put(b, r, x, y, 5, {"deepslate_bricks": 3, cu(EXP, "cut_copper"): 1})
        put(b, r, x, 1, 5, BASE)
        b.stair(x, 2, 4, "deepslate_brick_stairs", "s")
    tubo(b, r, 5, 5, 4, 5, EXP)
    b.set(1, 1, 4, "cauldron", cauldron_liquid="water", fill_level=0)
    b.set(1, 1, 5, "barrel", facing_direction=1)
    b.set(2, 1, 5, "grindstone", attachment="standing", direction=1)
    b.set(4, 1, 1, cu(NOVO, "cut_copper_slab"), **{"minecraft:vertical_half": "bottom"})
    b.set(5, 1, 2, "barrel", facing_direction=1)
    bulbo(b, 5, 2, 2)
    return finalizar(b, 141)


def sucata():
    b, r = adereco("forjado_sucata", 151, 7, 5, 7)
    chao(b, r, {"cobblestone": 3, "cobbled_deepslate": 3, "tuff": 2, "coarse_dirt": 1})
    tralha = {cu(EXP): 3, cu(GAS, "cut_copper"): 1, cu(OXI): 1, "polished_blackstone": 2, "iron_block": 1, "cobbled_deepslate": 2, "raw_copper_block": 1, "raw_iron_block": 1, cu(NOVO, "copper_grate"): 2}
    alturas = {(2, 2): 2, (3, 2): 3, (4, 2): 1, (2, 3): 3, (3, 3): 4, (4, 3): 2, (3, 4): 2, (2, 4): 1, (4, 4): 1, (1, 3): 1, (5, 3): 1}
    for (x, z), h in alturas.items():
        for y in range(1, h + 1):
            put(b, r, x, y, z, tralha)
    engrenagem(b, 2, 3, 1, 2, NOVO, fundo=None)  # roda caída em pé contra o monte
    b.stair(1, 1, 2, cu(EXP, "cut_copper_stairs"), "e")
    b.stair(5, 1, 4, cu(OXI, "cut_copper_stairs"), "w")
    b.set(4, 3, 3, cu(NOVO, "lightning_rod"), facing_direction=5, powered_bit=False)
    b.set(2, 4, 3, "iron_chain", pillar_axis="x")
    b.set(1, 1, 5, cu(NOVO, "copper_trapdoor"), direction=0, open_bit=False, upside_down_bit=False)
    b.set(5, 1, 1, "anvil", **{"minecraft:cardinal_direction": "south"})
    return finalizar(b, 151)


def poste():
    """lâmpada no meio de um lance de guarda-corpo: enfileirados formam a passarela de chegada"""
    b, r = adereco("forjado_poste", 161, 3, 6, 7)
    for x in range(3):
        for z in range(7):
            put(b, r, x, 0, z, BASE if x != 1 else {"waxed_weathered_cut_copper": 1, "polished_deepslate": 2})
    b.set(1, 1, 3, cu(OXI, "chiseled_copper"))
    b.set(1, 2, 3, cu(OXI, "cut_copper"))
    bulbo(b, 1, 3, 3)
    b.slab(1, 4, 3, cu(EXP, "cut_copper_slab"))
    for z in (0, 1, 2, 4, 5, 6):
        grade(b, 1, 1, z)
    for z in (0, 6):
        b.set(1, 1, z, cu(OXI, "cut_copper"))
    return finalizar(b, 161)


TUDO = [coracao, mercador, mestre, missoes, guarda, morador1, morador2,
        roda_grande, vagonete, guindaste, canos, bigorna, sucata, poste]


# ------------------------------------------------------------------ layout
SOLO = {"cobbled_deepslate": 36, "tuff": 34, "deepslate": 16, "andesite": 6, "stone": 4, "moss_block": 4}
P = "forjado_"
# facing: 0 norte(-z), 1 oeste(-x), 2 sul(+z), 3 leste(+x). +x = esquerda de quem chega.
PREDIOS = [("coracao", 0, 5, 0), ("oficina_mercador", 18, 7, 0), ("oficina_missoes", -18, 7, 0),
           ("oficina_mestre", 22, -11, 1), ("oficina_guarda", -22, -11, 3),
           ("oficina_morador1", 13, 24, 0), ("oficina_morador2", -13, 24, 0)]
ADERECOS = [*[("poste", x, z, 0) for x in (5, -5) for z in (-8, -15, -22)], ("poste", 0, 24, 0),
            ("bigorna", 11, -8, 0), ("canos", -11, -7, 0), ("sucata", -11, -16, 0), ("engrenagem", 11, -16, 0),
            ("guindaste", 24, -24, 0), ("vagonete", -12, -26, 0), ("vagonete", -21, -26, 0), ("vagonete", 12, -30, 0), ("poste", 29, 1, 0),
            ("canos", 26, 17, 3), ("sucata", -26, 18, 0), ("engrenagem", 0, 31, 0)]
PEDRA_CLARA, COBRE_V, COBRE_E = "polished_andesite", "waxed_weathered_cut_copper", "waxed_exposed_cut_copper"
CAMINHOS = [((-1, -36), (-1, -5), PEDRA_CLARA),
            # passarela em lajotas: faixas atravessadas alternando pedra e cobre
            *[((-4, z), (3, z), ("polished_tuff", "polished_deepslate", COBRE_V, "polished_tuff", "tuff_bricks", COBRE_E)[(-z // 2) % 6]) for z in range(-36, -5, 2)],
            # praça diante da forja
            *[((-8, z), (8, z), PEDRA_CLARA if z % 4 else COBRE_V) for z in (-6, -8)],
            *[((-6, z), (6, z), "polished_tuff" if z % 4 else COBRE_E) for z in (-10, -12)],
            ((-18, -3), (-8, -6), "tuff_bricks"), ((8, -6), (18, -3), "tuff_bricks"), ((-18, -3), (-18, -1), "tuff_bricks"), ((18, -3), (18, -1), "tuff_bricks"),
            ((8, -10), (15, -11), "tuff_bricks"), ((-9, -10), (-16, -11), "tuff_bricks"),
            # para os fundos
            ((10, -3), (11, 16), "polished_tuff"), ((-12, -3), (-11, 16), "polished_tuff"), ((-11, 16), (13, 16), "polished_tuff")]
NOTAS = ("Enclave-oficina Forjado: Coração-forja no centro, oficinas em volta, frente (-z) aberta com trilhas e trilhos. "
         "Lâmpadas de cobre enceradas e acesas; faíscas e vapor ficam por conta do código. Entorno rochoso em forjado_mata.json. "
         "dx/dz = célula central da construção já girada (canto = dx - largura//2).")


def por_nome():
    return {b.name: b for b in (f() for f in TUDO)}


def caixa_de(B, curto, dx, dz, facing):
    w, _, d = B[P + curto].size
    if facing % 2:
        w, d = d, w
    return (dx - w // 2, dz - d // 2, dx - w // 2 + w - 1, dz - d // 2 + d - 1)


def layout(B):
    erros, caixas = [], []
    mundo = {}
    for i, (curto, dx, dz, facing) in enumerate(PREDIOS + ADERECOS):
        c, predio = caixa_de(B, curto, dx, dz, facing), i < len(PREDIOS)
        if any(math.hypot(x, z) > 40 for x in c[0::2] for z in c[1::2]):
            erros.append(f"{curto} fora do raio 40")
        for nome2, c2, predio2 in caixas:
            folga = max(c2[0] - c[2], c[0] - c2[2], c2[1] - c[3], c[1] - c2[3]) - 1
            if folga < (2 if predio and predio2 else 0):
                erros.append(f"{curto} {(dx, dz)} encosta em {nome2} (folga {folga})")
        caixas.append((curto, c, predio))
        w, d, g = girar(B[P + curto], facing)
        for (x, y, z), v in g.items():
            mundo[c[0] + x, y, c[1] + z] = v[0]
    # posto do NPC: 1 fora e 1 ao lado da boca, já no mundo montado
    for curto, dx, dz, facing in PREDIOS[1:]:
        b = B[P + curto]
        w, _, d = b.size
        cx, z0 = DOORS[b.name]
        c = caixa_de(B, curto, dx, dz, facing)
        for lx in (cx - 1, cx, cx + 1):
            for lz in (0, -1, -2, -3):  # entrada em z = 0 e 3 livres à frente
                q = [(lx, lz), (lz, w - 1 - lx), (w - 1 - lx, d - 1 - lz), (d - 1 - lz, lx)][facing]
                for y in (1, 2):
                    if mundo.get((c[0] + q[0], y, c[1] + q[1])) not in (None, AIR):
                        erros.append(f"{curto}: posto/boca ocupado em local {(lx, y, lz)}")
    for e in erros:
        print("ERRO layout:", e)
    L = {"footprint": 38, "landmark": P + "coracao",
         "buildings": [{"id": P + i, "dx": x, "dz": z, "facing": f} for i, x, z, f in PREDIOS],
         "props": [{"id": P + i, "dx": x, "dz": z, "facing": f} for i, x, z, f in ADERECOS],
         "ground": [{"block": "minecraft:" + k, "weight": w} for k, w in SOLO.items()],
         "paths": [{"from": list(a), "to": list(c), "block": "minecraft:" + m} for a, c, m in CAMINHOS],
         "notes": NOTAS}
    (ROOT / "art/vilas/forjado_layout.json").write_text(json.dumps(L, ensure_ascii=False, indent=1) + "\n")
    return not erros


# ------------------------------------------------------------------ checagem
def checar(b):
    """blocos soltos, apoios, boca livre nas 4 rotações, interior 3x3x3, baú, fogueira presa, cobre encerado"""
    erros = []
    cheios = {p for p, (n, _) in b.b.items() if n != AIR}
    visto = {p for p in cheios if p[1] == 0}
    fila = list(visto)
    while fila:
        x, y, z = fila.pop()
        for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
            if q in cheios and q not in visto:
                visto.add(q)
                fila.append(q)
    erros += [f"solto {p} {b.get(*p)}" for p in sorted(cheios - visto)]
    solido = lambda p: b.get(*p) not in (None, AIR)
    for (x, y, z), (n, st) in b.b.items():
        s, st = n[10:], dict(st)
        if "copper" in s and not s.startswith(("waxed_", "raw_")) and not s.endswith("_ore"):
            erros.append(f"cobre sem cera {s} {(x, y, z)}")
        if s.endswith("lantern") and s != "sea_lantern":
            if not solido((x, y + 1 if st["hanging"] else y - 1, z)):
                erros.append(f"lanterna sem apoio {(x, y, z)}")
        if s in ("rail", "anvil", "campfire", "cobblestone", "cauldron", "grindstone", "lectern") and not solido((x, y - 1, z)) and y:
            erros.append(f"sem apoio {s} {(x, y, z)}")
        if s == "campfire" and not all(solido(q) for q in ((x + 1, y, z), (x - 1, y, z), (x, y, z + 1), (x, y, z - 1))):
            erros.append(f"fogueira fora de chaminé {(x, y, z)}")
        if s.endswith("copper_bulb") and not st.get("lit"):
            erros.append(f"lâmpada apagada {(x, y, z)}")
    if b.name in DOORS:
        cx, z0 = DOORS[b.name]
        if cx != b.size[0] // 2:
            erros.append("porta fora do centro")
        for dz in range(-z0, 2):  # da borda z = 0 (entrada) até o primeiro bloco de dentro
            erros += [f"boca obstruída {(cx, y, z0 + dz)} {b.get(cx, y, z0 + dz)}" for y in (1, 2) if b.get(cx, y, z0 + dz) != AIR]
            if b.get(cx, 0, z0 + dz) in (None, AIR):
                erros.append(f"sem piso na boca {(cx, z0 + dz)}")
        for f in range(4):  # nas 4 rotações a coluna de entrada continua livre
            w, d, g = girar(b, f)
            for lz in (0, 1, z0, z0 + 1):
                q = [(cx, lz), (b.size[2] - 1 - lz, cx), (b.size[0] - 1 - cx, b.size[2] - 1 - lz), (lz, b.size[0] - 1 - cx)][{0: 0, 3: 1, 2: 2, 1: 3}[f]]
                if g.get((q[0], 1, q[1]), (None,))[0] != AIR:
                    erros.append(f"entrada ocupada na rotação {f} z={lz}")
        salas = sum(all(b.get(x + i, y, z + k) == AIR for i in range(3) for k in range(3) for y in (1, 2, 3))
                    for x in range(b.size[0] - 2) for z in range(z0 + 1, b.size[2] - 2))
        if not salas:
            erros.append("sem sala 3x3x3")
        baus = [p for p, (n, _) in b.b.items() if n == "minecraft:chest"]
        x, y, z = CHESTS[b.name]
        if len(baus) != 1 or b.get(x, y + 1, z) not in (AIR, None):
            erros.append(f"baú {baus} {b.get(x, y + 1, z)}")
        # baú alcançável a pé desde a porta
        livre = lambda p: b.get(p[0], 1, p[1]) == AIR and b.get(p[0], 2, p[1]) == AIR
        vis, fila = {(cx, z0)}, [(cx, z0)]
        while fila:
            px, pz = fila.pop()
            for q in ((px + 1, pz), (px - 1, pz), (px, pz + 1), (px, pz - 1)):
                if q not in vis and livre(q):
                    vis.add(q)
                    fila.append(q)
        if not any((x + i, z + k) in vis for i, k in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            erros.append("baú inalcançável")
    for e in erros:
        print("ERRO", b.name, e)
    return not erros


# ------------------------------------------------------------------ prévias
CONCEITO = ROOT / "docs/concept/ref_raw/forjado_village_1.webp"


def folha_vila(builds, path):
    cards = []
    for b in builds:
        im = render(b, 25, 22, 17 if b.size[0] > 9 else 20, bg=(44, 52, 60))
        card = Image.new("RGB", (im.width, im.height + 18), (30, 32, 36))
        card.paste(im, (0, 18))
        ImageDraw.Draw(card).text((4, 4), b.name, fill=(255, 255, 255))
        cards.append(card)
    W = 1800
    conceito = Image.open(CONCEITO).convert("RGB").resize((W, W * 9 // 16))
    linhas, linha, larg = [], [], 0
    for im in cards:
        if larg + im.width > W and linha:
            linhas.append(linha)
            linha, larg = [], 0
        linha.append(im)
        larg += im.width + 8
    linhas.append(linha)
    s = Image.new("RGB", (W, conceito.height + 8 + sum(max(i.height for i in l) + 8 for l in linhas)), (30, 32, 36))
    s.paste(conceito, (0, 0))
    y = conceito.height + 8
    for l in linhas:
        x = 0
        for im in l:
            s.paste(im, (x, y))
            x += im.width + 8
        y += max(i.height for i in l) + 8
    s.save(path)


def previa_montada(B):
    """vila montada com o chão/trilhas do layout e o entorno, em dois ângulos (só para revisão local)"""
    L = json.loads((ROOT / "art/vilas/forjado_layout.json").read_text())
    props = L["buildings"] + L["props"]
    mata = ROOT / "art/vilas/forjado_mata.json"
    if mata.exists():
        import forjado_mata
        B = B | {b.name: b for b in (f() for f in forjado_mata.TUDO)}
        props += json.loads(mata.read_text())["props"]
    r = random.Random(3)
    H, Y = 50, 6
    v = Build("previa", 2 * H, 44, 2 * H)

    def mancha(x, z):
        h = lambda a, c: (math.sin(a * 127.1 + c * 311.7) * 43758.5453) % 1
        gx, gz = x // 5, z // 5
        sm = lambda t: t * t * (3 - 2 * t)
        fx, fz = sm(x / 5 - gx), sm(z / 5 - gz)
        n = (h(gx, gz) * (1 - fx) + h(gx + 1, gz) * fx) * (1 - fz) + (h(gx, gz + 1) * (1 - fx) + h(gx + 1, gz + 1) * fx) * fz
        k = min(.999, min(1, max(0, (n - .18) / .64)) * .8 + h(x, z) * .2) * sum(SOLO.values())
        for bloco, peso in SOLO.items():
            k -= peso
            if k < 0:
                return bloco
        return "tuff"
    for x in range(2 * H):
        for z in range(2 * H):
            if math.hypot(x - H, z - H) <= 47:
                v.set(x, Y, z, mancha(x, z))
    for p in L["paths"]:
        (x0, z0), (x1, z1) = p["from"], p["to"]
        n = max(abs(x1 - x0), abs(z1 - z0), 1)
        for i in range(n + 1):
            for a in (0, 1):
                for c in (0, 1):
                    if r.random() < .92:
                        v.set(H + round(x0 + (x1 - x0) * i / n) + a, Y, H + round(z0 + (z1 - z0) * i / n) + c, p["block"])
    for p in props:
        w, d, g = girar(B[p["id"]], p.get("facing", 0))
        for (x, y, z), c in g.items():
            k = (H + p["dx"] - w // 2 + x, Y + p.get("dy", 0) + y, H + p["dz"] - d // 2 + z)
            if all(0 <= q < s for q, s in zip(k, v.size)):
                v.b[k] = c
    for k in [k for k in v.b if k[1] < Y]:
        del v.b[k]
    fundo = (26, 32, 38)

    def corta(im):
        box_ = ImageChops.difference(im, Image.new("RGB", im.size, fundo)).getbbox()
        return im.crop(box_)
    for nome, yaw, pitch in (("montada", 8, 26), ("montada_lado", -35, 34)):
        im = corta(render(v, yaw, pitch, 14, ground=False, bg=fundo))
        conceito = Image.open(CONCEITO).convert("RGB").resize((im.width, round(im.width * 9 / 16)))
        s = Image.new("RGB", (im.width, conceito.height + im.height + 8), (30, 32, 36))
        s.paste(conceito, (0, 0))
        s.paste(im, (0, conceito.height + 8))
        s.save(ROOT / f"art/vilas/previews/forjado_vila_{nome}.png")


if __name__ == "__main__":
    prev = ROOT / "art/vilas/previews"
    builds, ok = [], True
    for f in TUDO:
        b = f()
        ok &= checar(b)
        b.save(ROOT / f"addon/BP/structures/fendas/{b.name}.mcstructure")
        if "--sem-previa" not in sys.argv:
            sheet(b, prev / f"{b.name}.png", scale=18 if b.size[0] > 9 else 26, cut=4 if b.name in DOORS else b.size[1])
        builds.append(b)
        print(b.name, b.size, "baú", CHESTS.get(b.name), sum(n != AIR for n, _ in b.b.values()), "blocos +", sum(n == AIR for n, _ in b.b.values()), "ar")
    B = {b.name: b for b in builds}
    ok &= layout(B)
    if "--sem-previa" not in sys.argv:
        folha_vila(builds, prev / "forjado_vila.png")
        previa_montada(B)
    print("OK" if ok else "FALHOU")
    sys.exit(0 if ok else 1)
