"""Cerco do Castelo em Ruínas: pinheiros escuros, árvores mortas e pedras caídas fora da muralha.
Gera as estruturas e castelo_mata.json, que addon/scripts/gen_vilas.py junta ao layout."""
import json, math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "addon/scripts"))
from vila_kit import Build, sheet, ROOT

SUB = 3


def pinheiro(name, seed, h):
    r = random.Random(seed)
    b = Build(name, 9, SUB + h + 1, 9)
    for y in range(0, SUB + h - 1):
        b.set(4, y, 4, "spruce_log", pillar_axis="y")
    for y in range(SUB + 3, SUB + h + 1):
        t = (y - SUB - 3) / (h - 3)
        raio = max(0, round((1 - t) * 4) - (y % 2))
        if y >= SUB + h - 1:
            raio = 0
        for dx in range(-raio, raio + 1):
            for dz in range(-raio, raio + 1):
                if abs(dx) + abs(dz) <= raio + (raio > 1) and (4 + dx, y, 4 + dz) not in b.b:
                    if not (abs(dx) + abs(dz) > raio and r.random() < .5):
                        b.set(4 + dx, y, 4 + dz, "spruce_leaves", persistent_bit=True)
    return b


def morta(name, seed, h):
    r = random.Random(seed)
    b = Build(name, 9, SUB + h + 3, 9)
    for y in range(0, SUB + h):
        b.set(4, y, 4, "stripped_dark_oak_log" if r.random() < .25 else "dark_oak_log", pillar_axis="y")
    for i, (dx, dz) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1))):
        y = SUB + h - 2 - i
        n = r.randint(1, 3)
        for k in range(1, n + 1):
            b.set(4 + dx * k, y, 4 + dz * k, "dark_oak_log", pillar_axis="x" if dx else "z")
        for k in range(1, r.randint(2, 4)):
            b.set(4 + dx * n, y + k, 4 + dz * n, "dark_oak_log", pillar_axis="y")
    for dx, dz in ((1, 0), (0, -1)):
        for y in range(0, SUB + 1):
            b.set(4 + dx, y, 4 + dz, "dark_oak_log", pillar_axis="y")
    return b


def pedras(name, seed):
    r = random.Random(seed)
    b = Build(name, 7, SUB + 4, 7)
    for x in range(7):
        for z in range(7):
            h = int(round(2.6 - math.hypot(x - 3, z - 3) + r.uniform(-.9, .7)))
            if h < 1:
                continue
            for y in range(0, SUB + h):
                b.set(x, y, z, r.choice(["cobblestone", "andesite", "mossy_cobblestone", "tuff", "stone"]))
            if r.random() < .4:
                b.set(x, SUB + h, z, r.choice(["cobblestone_slab", "andesite_slab"]), **{"minecraft:vertical_half": "bottom"})
    return b


def castelo_pinheiro1():
    return pinheiro("castelo_pinheiro1", 1, 17)


def castelo_pinheiro2():
    return pinheiro("castelo_pinheiro2", 2, 13)


def castelo_arvore_morta():
    return morta("castelo_arvore_morta", 3, 9)


def castelo_pedras():
    return pedras("castelo_pedras", 4)


TUDO = [castelo_pinheiro1, castelo_pinheiro2, castelo_arvore_morta, castelo_pedras]


def posicoes():
    r = random.Random(9)
    out = []
    # anel de mata; a frente (-z) fica mais aberta, como no concept
    for i in range(58):
        a = i / 58 * 2 * math.pi + r.uniform(-.04, .04)
        raio = r.uniform(49, 57) if i % 2 else r.uniform(54, 61)
        dx, dz = round(math.cos(a) * raio), round(math.sin(a) * raio)
        if dz < -30 and abs(dx) < 34:
            continue
        nome = r.choices(["castelo_pinheiro1", "castelo_pinheiro2", "castelo_arvore_morta"], [5, 5, 1])[0]
        out.append({"id": nome, "dx": dx, "dz": dz, "dy": -SUB, "facing": r.randrange(4)})
    for dx, dz, nome in ((-22, -46, "castelo_pedras"), (26, -47, "castelo_pedras"), (-46, -6, "castelo_pedras"),
                         (45, 14, "castelo_pedras"), (-42, -40, "castelo_arvore_morta"), (43, -38, "castelo_arvore_morta")):
        out.append({"id": nome, "dx": dx, "dz": dz, "dy": -SUB, "facing": r.randrange(4)})
    return out


if __name__ == "__main__":
    for f in TUDO:
        b = f()
        b.save(ROOT / f"addon/BP/structures/fendas/{b.name}.mcstructure")
        sheet(b, ROOT / f"art/vilas/previews/{b.name}.png", scale=16)
        print(b.name, b.size, sum(n != "minecraft:air" for n, _ in b.b.values()), "blocos")
    (ROOT / "art/vilas/castelo_mata.json").write_text(json.dumps({"footprint": 44, "props": posicoes()}, indent=1) + "\n")
