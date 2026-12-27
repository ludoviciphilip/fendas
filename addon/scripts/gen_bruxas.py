#!/usr/bin/python3
"""Entidades das moradoras das casas de bruxa (world/casas_bruxa.ts). Roda no build.sh antes do bb_import.

O id começa com "fendas:npc" de propósito: o mod inteiro já poupa quem começa assim (não vira alvo).
Modelos e clipes: art/blockbench/build_bruxas.py."""
import json
import os
from pathlib import Path

ROOT = Path(os.environ.get("FENDAS_ADDON_ROOT", Path(__file__).resolve().parent.parent))
BP, RP = ROOT / "BP", ROOT / "RP"
# fendas:estado -> clipe
CLIPES = ("idle", "falar", "mexer")
BRUXAS = ("bruxa_zulmira", "bruxa_candeia", "bruxa_taboa")


def w(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")


for nome in BRUXAS:
    ident = f"fendas:npc_{nome}"
    w(BP / "entities" / f"npc_{nome}.json", {"format_version": "1.26.0", "minecraft:entity": {
        "description": {"identifier": ident, "is_spawnable": False, "is_summonable": True, "is_experimental": False,
                        "properties": {"fendas:estado": {"type": "int", "range": [0, 2], "default": 0, "client_sync": True}}},
        "components": {
            "minecraft:health": {"value": 20, "max": 20},
            "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
            "minecraft:collision_box": {"width": .6, "height": 1.8},
            # sem física: nada a empurra e o script a mantém no lugar
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:fire_immune": {},
            "minecraft:persistent": {},
            "minecraft:nameable": {"allow_name_tag_renaming": False, "always_show": False},
            "minecraft:type_family": {"family": ["npc_fendas"]},
        }}})
    ac = f"controller.animation.{nome}.estado"
    w(RP / "animation_controllers" / f"{nome}.ac.json", {"format_version": "1.10.0", "animation_controllers": {ac: {
        "initial_state": CLIPES[0],
        "states": {c: {"animations": [c], "blend_transition": .2, "transitions": [
            {outro: f"query.property('fendas:estado') == {i}"} for i, outro in enumerate(CLIPES) if outro != c]} for c in CLIPES}}}})
    w(RP / "render_controllers" / f"{nome}.rc.json", {"format_version": "1.8.0", "render_controllers": {
        f"controller.render.{nome}_{camada}": {"geometry": "Geometry.default", "materials": [{"*": f"Material.{mat}"}], "textures": [f"Texture.{mat}"]}
        for camada, mat in (("base", "default"), ("glow", "glow"))}})
    w(RP / "entity" / f"npc_{nome}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": ident,
        "materials": {"default": "entity_alphatest", "glow": "entity_emissive_alpha"},
        "textures": {"default": f"textures/entity/{nome}", "glow": f"textures/entity/{nome}_glow"},
        "geometry": {"default": f"geometry.fendas.{nome}"},
        "animations": {**{c: f"animation.fendas.{nome}.{c}" for c in CLIPES}, "estado": ac},
        "scripts": {"animate": ["estado"]},
        "render_controllers": [f"controller.render.{nome}_base", f"controller.render.{nome}_glow"]}}})
print(f"moradoras: {len(BRUXAS)} entidades")
