"""Tenda Mudapele: arco baixo de costelas de tronco coberto de peles, como no concept (docs/concept/ref_raw/mudapele_village_1.webp)."""
import random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "addon/scripts"))
from vila_kit import Build, sheet, ROOT


def tenda(seed=1):
    r = random.Random(seed)
    b = Build("mudapele_tenda", 11, 8, 11)
    PELES = {"brown_wool": 6, "brown_terracotta": 2, "packed_mud": 3}
    # piso de terra batida, contorno irregular
    for x in range(1, 10):
        for z in range(1, 10):
            if abs(x - 5) + abs(z - 5) < 8: b.set(x, 0, z, r.choice(["coarse_dirt", "packed_mud", "coarse_dirt", "podzol"]))
    # perfil do arco: (x, y) de cada fileira; escadas suavizam os degraus
    for z in range(2, 10):
        rib = z in (2, 5, 9)
        for y in (1, 2):
            for x in (1, 9):
                if rib: b.set(x, y, z, "jungle_log")
                else: b.mix(x, y, z, x, y, z, PELES, r)
        for x, hi in ((1, "e"), (9, "w")): b.stair(x, 3, z, "dark_oak_stairs" if rib else "spruce_stairs", hi)
        for x, hi in ((2, "e"), (8, "w")):
            b.set(x, 3, z, "jungle_log" if rib else "brown_wool"); b.stair(x, 4, z, "dark_oak_stairs" if rib else "spruce_stairs", hi)
        for x, hi in ((3, "e"), (7, "w")):
            b.set(x, 4, z, "jungle_log" if rib else r.choice(["brown_wool", "packed_mud"])); b.stair(x, 5, z, "dark_oak_stairs" if rib else "spruce_stairs", hi)
        for x in (4, 5, 6): b.set(x, 5, z, "jungle_log" if rib else r.choice(["brown_wool", "brown_wool", "brown_terracotta"]), **({"pillar_axis": "x"} if rib else {}))
        for x in (4, 6): b.slab(x, 6, z, "dark_oak_slab" if rib else "spruce_slab")
        b.set(5, 6, z, "stripped_jungle_log", pillar_axis="z")
        for x in range(2, 9):
            for y in (1, 2, 3, 4):
                if (x, y, z) not in b.b: b.set(x, y, z, "air")
    # fundo fechado de peles
    for x in range(2, 9):
        for y in range(1, 5):
            if not (y == 4 and x in (2, 8)) and b.get(x, y, 9) == "minecraft:air": b.mix(x, y, 9, x, y, 9, PELES, r)
    # boca: peles abertas para os lados, vão de 3 blocos
    for x in (2, 3, 7, 8):
        for y in range(1, 5):
            if b.get(x, y, 2) == "minecraft:air" and not (x in (3, 7) and y == 1): b.set(x, y, 2, "brown_wool" if x in (2, 8) else "packed_mud")
    for x in (4, 5, 6): b.set(x, 4, 2, "stripped_jungle_log", pillar_axis="x")
    # presas e caveira sobre a entrada
    b.set(5, 6, 1, "bone_block", pillar_axis="z"); b.set(5, 7, 2, "bone_block")
    for x, hi in ((4, "e"), (6, "w")): b.stair(x, 7, 2, "quartz_stairs", hi, top=True)
    for x in (2, 8):
        b.set(x, 1, 1, "bone_block"); b.set(x, 2, 1, "diorite_wall")
    # raízes e estacas segurando as peles
    for x, z in ((0, 3), (10, 4), (0, 7), (10, 8)): b.set(x, 0, z, "mangrove_roots"); b.set(x, 1, z, "jungle_fence")
    # fogueira AO LADO da entrada, nunca na frente
    b.set(9, 0, 0, "cobblestone"); b.set(9, 1, 0, "campfire")
    # interior: cama de peles, caldeirão, baú, luz rasteira
    b.fill(2, 1, 7, 3, 1, 8, "brown_carpet"); b.set(2, 1, 6, "white_carpet")
    b.set(8, 1, 8, "chest", **{"minecraft:cardinal_direction": "west"}); b.set(8, 1, 7, "barrel", facing_direction=1); b.set(8, 1, 5, "lantern"); b.set(5, 1, 8, "bone_block")
    return b


if __name__ == "__main__":
    b = tenda()
    b.save(ROOT / "addon/BP/structures/fendas/mudapele_tenda.mcstructure")
    sheet(b, ROOT / "art/vilas/previews/mudapele_tenda.png")
    print(b.size, len(b.b), "blocos")
