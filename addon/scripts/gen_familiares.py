#!/usr/bin/env python3
"""Entidades dos familiares, do golem da Rainha da Lua e do servo de ossos (magia/seguidores.ts move todos por script).

Modelos, texturas e clipes: art/blockbench/build_familiares.py e build_golem_lua.py, exportados depois pelo bb_import.py.
"""
import json
import os
from pathlib import Path

ROOT = Path(os.environ.get("FENDAS_ADDON_ROOT", Path(__file__).resolve().parent.parent))
BP, RP = ROOT / "BP", ROOT / "RP"
# id -> (vida, largura, altura da caixa). Caixa pequena: não rouba a mira nem o golpe
SERES = {"fam_lobo": (30, .5, .6), "fam_lume": (20, .35, .35), "fam_vigia": (40, .5, .7), "fam_gralha": (20, .4, .4), "servo_ossos": (24, .5, 1.3),
         "golem_lua": (40, .9, 2.0),  # golem da Rainha da Lua: a mesma vida que tinha no corpo do vigia
         "fam_passaro": (20, .4, .5)}
CLIPES = ("idle", "move", "act", "queda")
# estado do script (fendas:estado) -> (estado do controlador, clipe). 3 = caído: toca a queda e o script remove
ESTADOS = (("parado", "idle"), ("andando", "move"), ("agindo", "act"), ("caido", "queda"))
# o Trinco também grasna (4) e pousa (5); "ombro" é o clipe da camada no jogador (passaro_camada.py)
PROPRIOS = {"fam_passaro": (("idle", "move", "act", "queda", "grasna", "pouso"),
                            ESTADOS + (("grasnando", "grasna"), ("pousando", "pouso")))}


def w(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")


for nome, (vida, larg, alt) in SERES.items():
    ident = f"fendas:{nome}"
    clipes, estados = PROPRIOS.get(nome, (CLIPES, ESTADOS))
    # o grasnido soma por cima do pousado: sozinho, a corrente saltaria para dentro do chão
    toca = lambda e, c: ["idle", c] if e == "grasnando" else [c]
    w(BP / "entities" / f"{nome}.json", {"format_version": "1.26.0", "minecraft:entity": {
        "description": {"identifier": ident, "is_spawnable": False, "is_summonable": True, "is_experimental": False,
                        "properties": {"fendas:estado": {"type": "int", "range": [0, len(estados) - 1], "default": 0, "client_sync": True}}},
        "components": {
            "minecraft:health": {"value": vida, "max": vida},
            "minecraft:collision_box": {"width": larg, "height": alt},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:movement": {"value": 0.0},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:fire_immune": {},
            "minecraft:nameable": {"allow_name_tag_renaming": False, "always_show": False},
            "minecraft:loot": {"table": "loot_tables/empty.json"},
            "minecraft:type_family": {"family": ["fendas_companheiro"]},
        }}})
    ac = f"controller.animation.{nome}.estado"
    w(RP / "animation_controllers" / f"{nome}.ac.json", {"format_version": "1.10.0", "animation_controllers": {ac: {
        "initial_state": "parado",
        "states": {
            estado: {"animations": toca(estado, clip), "blend_transition": .15, "transitions": [
                {outro: f"query.property('fendas:estado') == {i}"} for i, (outro, _) in enumerate(estados) if outro != estado]}
            for estado, clip in estados}}}})
    w(RP / "render_controllers" / f"{nome}.rc.json", {"format_version": "1.8.0", "render_controllers": {
        f"controller.render.{nome}_{camada}": {"geometry": "Geometry.default", "materials": [{"*": f"Material.{mat}"}], "textures": [f"Texture.{mat}"]}
        for camada, mat in (("base", "default"), ("glow", "glow"))}})
    w(RP / "entity" / f"{nome}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": ident,
        "materials": {"default": "entity_alphatest", "glow": "entity_emissive_alpha"},
        "textures": {"default": f"textures/entity/{nome}", "glow": f"textures/entity/{nome}_glow"},
        "geometry": {"default": f"geometry.fendas.{nome}"},
        "animations": {**{c: f"animation.fendas.{nome}.{c}" for c in clipes}, "estado": ac},
        "scripts": {"animate": ["estado"]},
        "render_controllers": [f"controller.render.{nome}_base", f"controller.render.{nome}_glow"]}}})
print(f"familiares: {len(SERES)} entidades")
