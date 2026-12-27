#!/usr/bin/env python3
"""Entidade do Sapo do Brejo (magia/sapo.ts move por script). Contrato com o modelo em docs/MAGIA.md.

Geometria, textura e clipes vêm de art/blockbench/build_sapo.py (o bb_import.py, que roda depois, os exporta);
aqui fica a ligação: entidade, controlador pelos 8 estados, camada de brilho e a língua esticada em molang.
"""
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("FENDAS_ADDON_ROOT", HERE.parent))
BP, RP = ROOT / "BP", ROOT / "RP"
NOME = "sapo_brejo"
# fendas:estado 0..7 -> clipe
CLIPES = ("idle", "surge", "pulo", "lingua", "engole", "cheio", "cospe", "some")
# saídas secas: o bote, o NHAC e a cusparada não podem ser amaciados
MISTURA = {"idle": .15, "surge": .05, "pulo": .08, "lingua": .08, "engole": .05, "cheio": .12, "cospe": .08, "some": .1}
# Língua: o osso `lingua` mede 1 bloco e `lingua_ponta` (a bola) anda junto sem deformar. A raiz fica ~0,4 bloco atrás
# da boca do script, por isso o desconto.
COMPRIMENTO = "math.max(0.0, v.lingua - 0.4)"


def w(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")


w(BP / "entities" / f"{NOME}.json", {"format_version": "1.26.0", "minecraft:entity": {
    "description": {"identifier": f"fendas:{NOME}", "is_spawnable": False, "is_summonable": True, "is_experimental": False,
                    "properties": {"fendas:estado": {"type": "int", "range": [0, 7], "default": 0, "client_sync": True},
                                   "fendas:lingua": {"type": "float", "range": [0.0, 9.0], "default": 0.0, "client_sync": True}}},
    "components": {
        "minecraft:health": {"value": 20, "max": 20},
        "minecraft:collision_box": {"width": .4, "height": .4},  # pequena: não para o golpe nem a flecha do dono
        "minecraft:physics": {"has_gravity": False, "has_collision": False},
        "minecraft:movement": {"value": 0.0},
        "minecraft:knockback_resistance": {"value": 1.0},
        "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
        "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
        "minecraft:fire_immune": {},
        "minecraft:nameable": {"allow_name_tag_renaming": False, "always_show": False},
        "minecraft:loot": {"table": "loot_tables/empty.json"},
        "minecraft:type_family": {"family": ["fendas_companheiro"]},
    }}})

ac = f"controller.animation.{NOME}.estado"
w(RP / "animation_controllers" / f"{NOME}.ac.json", {"format_version": "1.10.0", "animation_controllers": {ac: {
    "initial_state": "idle",
    "states": {c: {"animations": [c], "blend_transition": MISTURA[c], "transitions": [
        {outro: f"query.property('fendas:estado') == {i}"} for i, outro in enumerate(CLIPES) if outro != c]}
        for c in CLIPES}}}})

# arquivo à parte: o bb_import regrava sapo_brejo.animation.json
w(RP / "animations" / f"{NOME}_lingua.animation.json", {"format_version": "1.8.0", "animations": {
    f"animation.fendas.{NOME}.esticar": {"loop": True, "bones": {
        "lingua": {"scale": [1.0, 1.0, COMPRIMENTO]},
        "lingua_ponta": {"position": [0.0, 0.0, f"-16.0 * {COMPRIMENTO}"], "scale": "v.lingua > 0.05 ? 1.0 : 0.0"},
    }}}})

rc = f"controller.render.{NOME}"
camadas = (("default", "entity_alphatest", NOME), ("glow", "entity_emissive_alpha", f"{NOME}_glow"))
w(RP / "render_controllers" / f"{NOME}.rc.json", {"format_version": "1.8.0", "render_controllers": {
    f"{rc}_{k}": {"geometry": "Geometry.default", "materials": [{"*": f"Material.{k}"}], "textures": [f"Texture.{k}"]}
    for k, _, _ in camadas}})

w(RP / "entity" / f"{NOME}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
    "identifier": f"fendas:{NOME}",
    "materials": {k: mat for k, mat, _ in camadas},
    "textures": {k: f"textures/entity/{tex}" for k, _, tex in camadas},
    "geometry": {"default": f"geometry.fendas.{NOME}"},
    "animations": {**{c: f"animation.fendas.{NOME}.{c}" for c in CLIPES}, "estado": ac, "esticar": f"animation.fendas.{NOME}.esticar"},
    # a propriedade só chega a cada 2 ticks ou mais: v.lingua corre atrás dela para a língua não andar em degraus
    "scripts": {"initialize": ["v.lingua = 0.0;"],
                "pre_animation": ["v.lingua = math.lerp(v.lingua, query.property('fendas:lingua'), math.min(1.0, query.delta_time * 20.0));"],
                "animate": ["estado", "esticar"]},
    "render_controllers": [f"{rc}_{k}" for k, _, _ in camadas],
}}})
print("sapo do brejo: entidade, controlador, língua e brilho")
