"""Mata gigante em volta da vila Mudapele: 2 árvores com contrafortes, copa e cipós (concept: mudapele_village_1.webp).
Gera as estruturas e mudapele_mata.json (posições), que addon/scripts/gen_vilas.py junta ao layout da vila."""
import json, math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "addon/scripts"))
from vila_kit import Build, sheet, ROOT

SUB = 4  # camadas enterradas, para as raízes alcançarem o terreno que cai na borda da clareira
TRONCO = {"spruce_wood": 6, "dark_oak_wood": 3, "jungle_wood": 2}


def arvore(name, seed, h):
    r = random.Random(seed); S = 19; c = S // 2
    b = Build(name, S, SUB + h + 6, S)
    wood = lambda: r.choices(list(TRONCO), TRONCO.values())[0]
    top = SUB + h
    # tronco 5x5 sem cantos, afinando no alto
    for y in range(0, top):
        k = 2.6 if y < SUB + h * .55 else 1.9
        for x in range(-3, 4):
            for z in range(-3, 4):
                if math.hypot(x, z) <= k + .2: b.set(c + x, y, c + z, wood())
    # contrafortes: raízes que descem em degraus e serpenteiam
    n = 6; a0 = r.random() * 6
    for i in range(n):
        a = a0 + i * 2 * math.pi / n + r.uniform(-.25, .25); alt = r.randint(6, 9)
        for q in range(4, 18):
            d = q / 2; aa = a + .25 * math.sin(d * .9 + i)
            x, z = c + round(math.cos(aa) * d), c + round(math.sin(aa) * d)
            if not (0 <= x < S and 0 <= z < S): break
            t = SUB + max(1, round(alt * (1 - (d - 2) / 7) ** 1.6))
            for y in range(0, t + 1): b.set(x, y, z, wood())
            if r.random() < .45 and (x, t + 1, z) not in b.b: b.set(x, t + 1, z, "moss_carpet")
    # copa: nuvens de folha em volta do topo e na ponta dos galhos
    folhas = []
    def nuvem(x, y, z, rx, ry):
        for dx in range(-rx, rx + 1):
            for dy in range(-ry, ry + 1):
                for dz in range(-rx, rx + 1):
                    e = (dx / (rx + .3)) ** 2 + (dy / (ry + .3)) ** 2 + (dz / (rx + .3)) ** 2
                    p = (x + dx, y + dy, z + dz)
                    if e <= 1 and not (e > .72 and r.random() < .4) and 0 <= p[0] < S and 0 <= p[1] < b.size[1] and 0 <= p[2] < S and p not in b.b:
                        b.set(*p, "jungle_leaves", persistent_bit=True); folhas.append(p)
    a0 = r.random() * 6
    for i in range(5):
        a = a0 + i * 2 * math.pi / 5; y = top - r.randint(3, 8)
        for q in range(2, 7):
            x, z = c + round(math.cos(a) * q), c + round(math.sin(a) * q)
            b.set(x, y + q // 3, z, "spruce_log", pillar_axis="x" if abs(math.cos(a)) > .7 else "z")
        nuvem(c + round(math.cos(a) * 6), y + 3, c + round(math.sin(a) * 6), 3, 2)
    nuvem(c, top + 2, c, 6, 3)
    # cipós pendurados na beira da copa (bit = lado do bloco em que se apoia)
    LADO = [(0, 1, 1), (-1, 0, 2), (0, -1, 4), (1, 0, 8)]
    r.shuffle(folhas); feitos = 0
    for x, y, z in folhas:
        if feitos >= 26: break
        for dx, dz, bit in LADO:
            p = (x - dx, y, z - dz)
            if p in b.b or not (0 <= p[0] < S and 0 <= p[2] < S) or (x, y - 1, z) in b.b: continue
            for k in range(r.randint(4, 12)):
                if (p[0], y - k, p[2]) in b.b or y - k <= SUB + 3: break
                b.set(p[0], y - k, p[2], "vine", vine_direction_bits=bit)
            feitos += 1
            break
    return b


TUDO = [lambda: arvore("mudapele_arvore1", 11, 24), lambda: arvore("mudapele_arvore2", 29, 20)]


if __name__ == "__main__":
    A = [f() for f in TUDO]
    for b in A:
        b.save(ROOT / f"addon/BP/structures/fendas/{b.name}.mcstructure")
        sheet(b, ROOT / f"art/vilas/previews/{b.name}.png", scale=12, cut=8)
        print(b.name, b.size, len(b.b))
    # anel aberto na entrada (-z)
    props = []
    graus = [22, 58, 95, 130, 172, 208, 322, 352]  # 0 = leste, 90 = sul (+z); a frente (-z) é 270
    for i, g in enumerate(graus):
        d = 36 + (i % 3)
        props.append({"id": A[i % 2].name, "dx": round(math.cos(math.radians(g)) * d), "dz": round(math.sin(math.radians(g)) * d), "dy": -SUB, "facing": i % 4})
    (ROOT / "art/vilas/mudapele_mata.json").write_text(json.dumps({"footprint": 38, "props": props}, indent=1))
