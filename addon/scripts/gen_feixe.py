#!/usr/bin/python3
"""Feixe de luz das construções (fendas:feixe): coluna de blocos com miolo forte, dois halos e energia subindo.
Roda no build.sh depois de gen_atmos.py. Todos os materiais do bloco precisam do mesmo render_method (blend).
fendas:fase = trecho da textura (4 blocos por volta); fendas:fraco = 0 cheio ... 6 quase nada, no alto do céu."""
import json, math
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
BP, RP = ROOT / "BP", ROOT / "RP"
T, QUADROS = 64, 32
FORCA = [1, .84, .68, .52, .37, .23, .1]
# (nome, largura, giro, coluna na textura)
CAMADAS = [("miolo", 12, 0, 0), ("meio", 20, 45, 14), ("fora", 28, 0, 36)]


ABRE = 12  # blocos até a largura cheia; igual ao de src/world/atmosfera.ts
PONTA = {"miolo": 2, "meio": 3, "fora": 4}  # a haste da ponta tem 2 px
FATIAS = 4


def w(p, o):
    p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(o, indent=1, ensure_ascii=False) + "\n")


def onda(x, y, s):
    """riscos verticais que emendam em 64 px"""
    a = 2 * math.pi * y / T
    return .5 + .25 * math.sin(a + x * 1.9 + s) + .25 * math.sin(3 * a - x * 2.7 + s * 2)


# sufixo do bloco -> (base, ganho) de RGB por camada: violeta da Torre do Mago, verde-azulado da Cripta de Neve
CORES = {
    "": (((112, 24, 255), (88, 92, 0)), ((96, 14, 255), (40, 26, 0)), ((84, 8, 246), (26, 16, 0))),
    "_mar": (((40, 206, 196), (120, 49, 56)), ((14, 158, 158), (30, 46, 44)), ((6, 120, 132), (18, 34, 32))),
    # lugares de poder (world/lugares_poder_feixe.ts)
    "_lp_fogo": (((242, 112, 42), (13, 128, 134)), ((194, 58, 20), (48, 60, 22)), ((124, 28, 16), (60, 24, 8))),
    "_lp_gelo": (((111, 214, 240), (122, 37, 15)), ((47, 154, 200), (64, 60, 40)), ((28, 90, 134), (24, 50, 50))),
    "_lp_raio": (((154, 77, 255), (85, 147, 0)), ((100, 40, 216), (54, 37, 39)), ((52, 24, 138), (48, 16, 78))),
    "_lp_sombra": (((107, 82, 176), (131, 158, 79)), ((61, 36, 120), (46, 46, 56)), ((34, 18, 63), (28, 20, 50))),
}
# os dos lugares de poder são leves: três forças em vez de sete, e só a base (12 blocos) acende o que está em volta
FORCAS_LP = [0, 0, 3, 3, 3, 5, 5]
forca_de = lambda suf, i: FORCAS_LP[i] if suf.startswith("_lp") else i


def quadro(k, f, cor):
    tom = lambda c, q: tuple(int(b + g * q) for b, g in zip(*cor[c]))
    im = Image.new("RGBA", (T, T))
    for y in range(T):
        v = (y + k * T // QUADROS) % T
        for x in range(12):
            c = 1 - abs(x - 5.5) / 6
            q = min(1, .25 * c + .75 * onda(x, v, 0) ** 1.5)
            im.putpixel((x, y), (*tom(0, q), int(242 * f)))
        for x in range(20):
            q = onda(x, v, 2)
            im.putpixel((14 + x, y), (*tom(1, q), int((78 + 60 * q) * f)))
        for x in range(28):
            q = onda(x * .6, v, 4)
            im.putpixel((36 + x, y), (*tom(2, q), int((34 + 34 * q) * f)))
    return im


def main():
    tt = json.loads((RP / "textures/terrain_texture.json").read_text())
    fb = []
    for suf, cor in CORES.items():
        for i, f in enumerate(FORCA):
            if forca_de(suf, i) != i: continue
            n = f"fendas_feixe{suf}_{i}"
            tira = Image.new("RGBA", (T, T * QUADROS))
            for k in range(QUADROS): tira.paste(quadro(k, f, cor), (0, k * T))
            tira.save(RP / f"textures/blocks/{n}.png")
            w(RP / f"textures/blocks/{n}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": n, "metalness_emissive_roughness": [0, 150, 255]}})
            tt["texture_data"][n] = {"textures": f"textures/blocks/{n}"}
            fb.append({"flipbook_texture": f"textures/blocks/{n}", "atlas_tile": n, "ticks_per_frame": 2 if suf.startswith("_lp") else 1})
    w(RP / "textures/terrain_texture.json", tt)
    w(RP / "textures/flipbook_textures.json", fb)
    geos = []
    for fase in range(4):
        cubos = []
        for _, l, g, u in CAMADAS:
            # fase 0 embaixo: a textura corre de cima para baixo, então o bloco de cima usa o trecho anterior
            uv = {"uv": [u, (3 - fase) * 16], "uv_size": [l, 16]}
            c = {"origin": [-l / 2, 0, -l / 2], "size": [l, 16, l], "uv": {k: uv for k in ("north", "south", "east", "west")}}
            if g: c |= {"pivot": [0, 0, 0], "rotation": [0, g, 0]}
            cubos.append(c)
        geos.append({"description": {"identifier": f"geometry.fendas.feixe_{fase}", "texture_width": T, "texture_height": T, "visible_bounds_width": 3, "visible_bounds_height": 2, "visible_bounds_offset": [0, .5, 0]},
                     "bones": [{"name": "feixe", "pivot": [0, 0, 0], "cubes": cubos}]})
    # base: cada bloco em 4 fatias, do tamanho da haste até a largura cheia, com começo e fim suaves
    for b in range(ABRE):
        for fase in range(4):
            cubos = []
            for nome, l, g, u in CAMADAS:
                for f in range(FATIAS):
                    t = (b * FATIAS + f) / (ABRE * FATIAS - 1)
                    t = t * t * (3 - 2 * t)
                    q = round(PONTA[nome] + (l - PONTA[nome]) * t, 2)
                    h = 16 // FATIAS
                    uv = {"uv": [u, (3 - fase) * 16 + 16 - (f + 1) * h], "uv_size": [l, h]}
                    c = {"origin": [-q / 2, f * h, -q / 2], "size": [q, h, q], "uv": {k: uv for k in ("north", "south", "east", "west")}}
                    if g: c |= {"pivot": [0, 0, 0], "rotation": [0, g, 0]}
                    cubos.append(c)
            geos.append({"description": {"identifier": f"geometry.fendas.feixe_base_{b}_{fase}", "texture_width": T, "texture_height": T, "visible_bounds_width": 3, "visible_bounds_height": 2, "visible_bounds_offset": [0, .5, 0]},
                         "bones": [{"name": "feixe", "pivot": [0, 0, 0], "cubes": cubos}]})
    w(RP / "models/blocks/feixe.geo.json", {"format_version": "1.21.0", "minecraft:geometry": geos})
    for suf in CORES:
        mat = lambda i: {"*": {"texture": f"fendas_feixe{suf}_{forca_de(suf, i)}", "render_method": "blend", "ambient_occlusion": False, "face_dimming": False}}
        w(BP / f"blocks/feixe{suf}.json", {"format_version": "1.26.0", "minecraft:block": {
            "description": {"identifier": f"fendas:feixe{suf}", "menu_category": {"category": "none"}, "states": {"fendas:fase": [0, 1, 2, 3], "fendas:fraco": list(range(7))}},
            "components": {"minecraft:geometry": "geometry.fendas.feixe_0", "minecraft:material_instances": mat(0),
                           "minecraft:collision_box": False, "minecraft:selection_box": False, "minecraft:light_emission": 15, "minecraft:light_dampening": 0,
                           "minecraft:destructible_by_mining": False, "minecraft:destructible_by_explosion": False},
            "permutations": [{"condition": f"q.block_state('fendas:fase') == {k}", "components": {"minecraft:geometry": f"geometry.fendas.feixe_{k}"}} for k in range(1, 4)]
                            + [{"condition": f"q.block_state('fendas:fraco') == {i}", "components": {"minecraft:material_instances": mat(i)}} for i in range(1, 7)]}})
        base = json.loads((BP / f"blocks/feixe{suf}.json").read_text())["minecraft:block"]
        if suf.startswith("_lp"):
            alto = json.loads((BP / f"blocks/feixe{suf}.json").read_text()); alto["minecraft:block"]["components"]["minecraft:light_emission"] = 0
            w(BP / f"blocks/feixe{suf}.json", alto)
        base["description"] |= {"identifier": f"fendas:feixe{suf}_base", "states": {"fendas:fase": [0, 1, 2, 3], "fendas:abre": list(range(ABRE))}}
        base["components"]["minecraft:geometry"] = "geometry.fendas.feixe_base_0_0"
        base["permutations"] = [{"condition": f"q.block_state('fendas:abre') == {b} && q.block_state('fendas:fase') == {k}", "components": {"minecraft:geometry": f"geometry.fendas.feixe_base_{b}_{k}"}}
                                for b in range(ABRE) for k in range(4) if b or k]
        w(BP / f"blocks/feixe{suf}_base.json", {"format_version": "1.26.0", "minecraft:block": base})
        bj = json.loads((RP / "blocks.json").read_text()); bj[f"fendas:feixe{suf}"] = bj[f"fendas:feixe{suf}_base"] = {"sound": "glass"}; w(RP / "blocks.json", bj)
    print("feixe:", len(FORCA), "forças,", QUADROS, "quadros")


if __name__ == "__main__":
    main()
