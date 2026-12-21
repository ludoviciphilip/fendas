"""Entorno da vila Herdeiro: carvalhos grandes, abetos, sebes e muretas de pedra (concept herdeiro_village_1.webp).
A entrada (-z) fica aberta. Gera as estruturas e herdeiro_mata.json (posições), que gen_vilas.py junta ao layout."""
import json, math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "addon/scripts"))
from vila_kit import Build, girar, sheet, ROOT
import herdeiro

SUB = 4  # camadas enterradas, para o que fica na borda alcançar o terreno que cai
FOOT = 40


def carvalho(name, seed, h):
    r = random.Random(seed); S = 13; c = S // 2
    b = Build(name, S, SUB + h + 6, S)
    top = SUB + h
    for y in range(0, top):
        for x, z in ((c, c), (c + 1, c), (c, c + 1), (c + 1, c + 1)):
            if y < top - 2 or (x, z) == (c, c):
                b.set(x, y, z, "oak_log" if r.random() < .85 else "stripped_spruce_wood", pillar_axis="y")
    for dx, dz in ((-1, 0), (2, 1), (0, 2), (1, -1)):  # raízes
        for y in range(0, SUB + r.randint(1, 2)):
            b.set(c + dx, y, c + dz, "oak_wood", pillar_axis="y")

    def nuvem(cx, cy, cz, rx, ry):
        tipo = r.choice(["oak_leaves", "oak_leaves", "dark_oak_leaves"])
        for dx in range(-rx, rx + 1):
            for dy in range(-ry, ry + 1):
                for dz in range(-rx, rx + 1):
                    e = (dx / (rx + .4)) ** 2 + (dy / (ry + .4)) ** 2 + (dz / (rx + .4)) ** 2
                    p = (cx + dx, cy + dy, cz + dz)
                    if e <= 1 and not (e > .7 and r.random() < .35) and 0 <= p[0] < S and 0 <= p[1] < b.size[1] and 0 <= p[2] < S and p not in b.b:
                        b.set(*p, tipo if r.random() < .9 else "oak_leaves", persistent_bit=True)

    a0 = r.random() * 6
    for i in range(5):  # galhos à vista com tufos separados: copa irregular
        a = a0 + i * 2 * math.pi / 5
        y = top - r.randint(2, 6)
        for q in (1, 2, 3):
            x, z = c + round(math.cos(a) * q), c + round(math.sin(a) * q)
            b.set(x, y + q // 2, z, "oak_log", pillar_axis="x" if abs(math.cos(a)) > .7 else "z")
        nuvem(c + round(math.cos(a) * 4), y + 2, c + round(math.sin(a) * 4), 2, 1)
    nuvem(c, top, c, 3, 2)
    nuvem(c + r.choice((-1, 1)), top + 3, c + r.choice((-1, 1)), 2, 1)
    return solta(b)


def abeto(name, seed, h):
    r = random.Random(seed); S = 9; c = 4
    b = Build(name, S, SUB + h + 2, S)
    for y in range(0, SUB + h - 1):
        b.set(c, y, c, "spruce_log", pillar_axis="y")
    for y in range(SUB + 2, SUB + h + 2):
        falta = SUB + h + 1 - y
        R = 0 if falta == 0 else 1 if falta < 3 else (min(4, 1 + falta // 3) if falta % 2 else max(1, min(4, falta // 3) - 1))
        for x in range(-R, R + 1):
            for z in range(-R, R + 1):
                if abs(x) + abs(z) <= R + (R > 2) and (c + x, y, c + z) not in b.b:
                    b.set(c + x, y, c + z, "spruce_leaves", persistent_bit=True)
    return solta(b)


def solta(b):
    """remove folhas que não encostam (face a face) em nada ligado ao chão"""
    visto = {p for p in b.b if p[1] == 0}
    fila = list(visto)
    while fila:
        x, y, z = fila.pop()
        for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
            if q in b.b and q not in visto:
                visto.add(q)
                fila.append(q)
    b.b = {p: v for p, v in b.b.items() if p in visto}
    return b


def base(b, r):
    """fundação enterrada e faixa de chão sob a mureta/sebe"""
    w, _, d = b.size
    for x in range(w):
        for y in range(SUB + 1):
            b.set(x, y, 1, "grass_block" if y == SUB else "dirt")


def mureta(name, seed, n=9):
    r = random.Random(seed)
    b = Build(name, n, SUB + 4, 3)
    base(b, r)
    for x in range(n):
        pilar = x in (0, n // 2, n - 1)
        if pilar:
            b.set(x, SUB + 1, 1, r.choice(["cobblestone", "mossy_cobblestone"]))
            b.set(x, SUB + 2, 1, "mossy_cobblestone_wall" if r.random() < .5 else "cobblestone_wall")
        else:
            b.set(x, SUB + 1, 1, r.choice(["cobblestone_wall", "cobblestone_wall", "mossy_cobblestone_wall", "andesite_wall"]))
    for x in range(1, n - 1, 3):
        b.set(x, SUB, 0, "grass_block"); b.set(x, SUB + 1, 0, r.choice(["short_grass", "fern", "poppy"]))
        for y in range(SUB):
            b.set(x, y, 0, "dirt")
    return herdeiro.finalizar(b)


def sebe(name, seed, n=9):
    r = random.Random(seed)
    b = Build(name, n, SUB + 4, 3)
    base(b, r)
    for x in range(n):
        for z in (0, 1, 2):
            alto = (2 if z == 1 else 0) + (r.random() < (.35 if z == 1 else .3))
            if not alto:
                continue
            for y in range(SUB + 1):
                b.set(x, y, z, "grass_block" if y == SUB else "dirt")
            for k in range(1, alto + 1):
                b.set(x, SUB + k, z, r.choice(["oak_leaves", "oak_leaves", "azalea_leaves", "spruce_leaves"]), persistent_bit=True)
    return solta(b)


TUDO = [lambda: carvalho("herdeiro_carvalho1", 3, 11), lambda: carvalho("herdeiro_carvalho2", 8, 9),
        lambda: abeto("herdeiro_abeto", 5, 13), lambda: mureta("herdeiro_mureta", 6), lambda: sebe("herdeiro_sebe", 7)]


def posicoes():
    """0° = +x (esquerda da imagem), 90° = fundo; 270° é a entrada"""
    out = []
    arvores = [("carvalho1", 3, 39), ("abeto", 17, 40), ("carvalho2", 30, 40), ("carvalho1", 66, 39), ("abeto", 79, 37),
               ("carvalho2", 101, 39), ("carvalho1", 116, 40), ("carvalho2", 147, 40), ("abeto", 163, 39), ("carvalho1", 180, 39),
               ("carvalho2", 213, 38), ("abeto", 343, 38), ("abeto", 228, 40), ("abeto", 8, 36), ("abeto", 45, 40), ("abeto", 190, 36)]
    for i, (n, g, d) in enumerate(arvores):
        out.append((n, round(math.cos(math.radians(g)) * d), round(math.sin(math.radians(g)) * d), i % 4))
    for i, (n, g) in enumerate((("mureta", 196), ("mureta", 344), ("sebe", 10), ("mureta", 24), ("sebe", 73), ("mureta", 90),
                                ("sebe", 108), ("mureta", 155), ("sebe", 172), ("mureta", 222), ("mureta", 308), ("sebe", 235), ("sebe", 357), ("mureta", 250), ("mureta", 290), ("sebe", 200), ("sebe", 340))):
        a = math.radians(g)
        deitada = abs(math.sin(a)) > abs(math.cos(a))  # comprimento ao longo de x
        out.append((n, round(math.cos(a) * 36), round(math.sin(a) * 36), 0 if deitada else 1))
    return out


def checar(builds):
    """blocos do entorno não podem cair em cima das construções e adereços"""
    B = {b.name: b for b in builds} | {b.name: b for b in (f() for f in herdeiro.TUDO)}
    mundo, erros = {}, set()
    lista = [(herdeiro.P + n, x, z, f, 0) for n, x, z, f in herdeiro.PREDIOS + herdeiro.ADERECOS]
    lista += [(herdeiro.P + n, x, z, f, -SUB) for n, x, z, f in posicoes()]
    for i, (nome, dx, dz, f, dy) in enumerate(lista):
        w, d, g = girar(B[nome], f)
        for (x, y, z), (n, _) in g.items():
            k = (dx - w // 2 + x, dy + y, dz - d // 2 + z)
            dono = mundo.get(k)
            # chão/fundação pode coincidir; entre árvores e sebes, folhas podem se tocar
            if dono and y + dy > 0 and dono[1] < len(herdeiro.PREDIOS + herdeiro.ADERECOS) and i != dono[1]:
                erros.add(f"{nome} {(dx, dz)} em cima de {dono[0]}")
            mundo.setdefault(k, (nome, i))
    for e in sorted(erros):
        print("ERRO mata:", e)
    return not erros


if __name__ == "__main__":
    A = [f() for f in TUDO]
    ok = checar(A)
    for b in A:
        b.save(ROOT / f"addon/BP/structures/fendas/{b.name}.mcstructure")
        sheet(b, ROOT / f"art/vilas/previews/{b.name}.png", scale=14, cut=b.size[1])
        print(b.name, b.size, len(b.b))
    props = [{"id": herdeiro.P + n, "dx": x, "dz": z, "dy": -SUB, "facing": f} for n, x, z, f in posicoes()]
    (ROOT / "art/vilas/herdeiro_mata.json").write_text(json.dumps({"footprint": FOOT, "props": props}, indent=1) + "\n")
    sys.exit(0 if ok else 1)
