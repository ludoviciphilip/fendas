#!/usr/bin/python3
"""Corrente que conecta (v0.11.16): a corrente deitada vanilla passa no meio do bloco e não encosta no que
está pendurado embaixo nem em cercas ao lado. fendas:corrente = corrente deitada + descida + pontas.
Quem troca iron_chain por ela é connectChains() em src/world/estruturas.ts. Roda depois de gen_blocks.py.
As texturas são só REFERÊNCIAS às vanilla (chain1/chain2); nada da Mojang é copiado para o repositório.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BP, RP = ROOT / "BP", ROOT / "RP"


def w(p, o):
    p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(o, indent=1, ensure_ascii=False) + "\n")


def deitada(x0, comp, v):
    """dois planos cruzados ao longo de x; a textura é vertical, por isso uv_rotation"""
    out = []
    for ang, mat in ((45, "a"), (-45, "b")):
        f = {"uv": [0, v], "uv_size": [3, comp], "uv_rotation": 90, "material_instance": mat}
        out.append({"origin": [x0, 6.5, 0], "size": [comp, 3, 0], "pivot": [0, 8, 0], "rotation": [ang, 0, 0], "uv": {"north": f, "south": f}})
    return out


def descida():
    out = []
    for ang, mat in ((45, "a"), (-45, "b")):
        f = {"uv": [0, 8], "uv_size": [3, 8], "material_instance": mat}
        out.append({"origin": [-1.5, 0, 0], "size": [3, 8, 0], "pivot": [0, 0, 0], "rotation": [0, ang, 0], "uv": {"north": f, "south": f}})
    return out


# as pontas saem dos dois lados: do lado que já tem corrente, só se sobrepõem a ela
w(RP / "models/blocks/corrente.geo.json", {"format_version": "1.21.0", "minecraft:geometry": [{
    "description": {"identifier": "geometry.fendas.corrente", "texture_width": 16, "texture_height": 16,
                    "visible_bounds_width": 3, "visible_bounds_height": 2, "visible_bounds_offset": [0, 0.5, 0]},
    "bones": [
        {"name": "base", "pivot": [0, 8, 0], "cubes": deitada(-8, 16, 0)},
        {"name": "queda", "pivot": [0, 0, 0], "cubes": descida()},
        {"name": "ponta", "pivot": [0, 8, 0], "cubes": deitada(-14, 6, 10) + deitada(8, 6, 0)},
    ]}]})

mat = {"render_method": "alpha_test", "ambient_occlusion": False, "face_dimming": False}
w(BP / "blocks/corrente.json", {"format_version": "1.26.0", "minecraft:block": {
    "description": {"identifier": "fendas:corrente", "menu_category": {"category": "none"},
                    "states": {"fendas:eixo": ["x", "z"], "fendas:queda": [False, True], "fendas:ponta": [False, True]}},
    "components": {
        "minecraft:geometry": {"identifier": "geometry.fendas.corrente", "bone_visibility": {
            "queda": "q.block_state('fendas:queda')", "ponta": "q.block_state('fendas:ponta')"}},
        "minecraft:material_instances": {"*": {"texture": "fendas_corrente_a", **mat}, "a": {"texture": "fendas_corrente_a", **mat}, "b": {"texture": "fendas_corrente_b", **mat}},
        "minecraft:collision_box": {"origin": [-8, 6.5, -1.5], "size": [16, 3, 3]},
        "minecraft:selection_box": {"origin": [-8, 6.5, -1.5], "size": [16, 3, 3]},
        "minecraft:light_dampening": 0,
        "minecraft:loot": "loot_tables/blocks/corrente.json",
        "minecraft:destructible_by_mining": {"seconds_to_destroy": 1.5},
        "minecraft:destructible_by_explosion": {"explosion_resistance": 6}},
    "permutations": [{"condition": "q.block_state('fendas:eixo') == 'z'", "components": {"minecraft:transformation": {"rotation": [0, 90, 0]}}}]}})
w(BP / "loot_tables/blocks/corrente.json", {"pools": [{"rolls": 1, "entries": [{"type": "item", "name": "minecraft:iron_chain", "weight": 1}]}]})

tt = json.loads((RP / "textures/terrain_texture.json").read_text())
tt["texture_data"]["fendas_corrente_a"] = {"textures": "textures/blocks/chain1"}
tt["texture_data"]["fendas_corrente_b"] = {"textures": "textures/blocks/chain2"}
w(RP / "textures/terrain_texture.json", tt)
bj = json.loads((RP / "blocks.json").read_text())
bj["fendas:corrente"] = {"textures": "fendas_corrente_a", "sound": "chain"}
w(RP / "blocks.json", bj)
