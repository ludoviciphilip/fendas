#!/usr/bin/env python3
"""Entidade do Sapo do Brejo (magia/sapo.ts move por script). Contrato com o modelo em docs/MAGIA.md.

Enquanto não existir art/blockbench/sapo_brejo.bbmodel, o visual é PROVISÓRIO: a Cria da Penumbra aumentada.
Com o modelo, o bb_import.py (que roda depois) escreve geometria, textura e clipes; aqui fica a ligação deles.
"""
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("FENDAS_ADDON_ROOT", HERE.parent))
BP, RP = ROOT / "BP", ROOT / "RP"
# o bb_import lê os modelos do próprio repositório, não do FENDAS_ADDON_ROOT
ARTE = HERE.parent.parent / "art" / "blockbench"
NOME = "sapo_brejo"
# fendas:estado 0..7 -> (clipe, repete)
CLIPES = (("idle", True), ("surge", False), ("pulo", False), ("lingua", False), ("engole", False), ("cheio", True), ("cospe", False), ("some", False))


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

rc = f"controller.render.{NOME}"
desc = {"identifier": f"fendas:{NOME}"}
manifesto = ARTE / f"{NOME}.json"
if (ARTE / f"{NOME}.bbmodel").exists():
    cores = json.loads(manifesto.read_text()).get("textures", {}) if manifesto.exists() else {}
    camadas = [("default", "entity_alphatest", NOME)] + ([("glow", "entity_emissive_alpha", f"{NOME}_glow")] if cores.get("glow") else [])
    ac = f"controller.animation.{NOME}.estado"
    w(RP / "animation_controllers" / f"{NOME}.ac.json", {"format_version": "1.10.0", "animation_controllers": {ac: {
        "initial_state": "idle",
        "states": {clipe: {"animations": [clipe], "blend_transition": .1, "transitions": [
            {outro: f"query.property('fendas:estado') == {i}"} for i, (outro, _) in enumerate(CLIPES) if outro != clipe]}
            for clipe, _ in CLIPES}}}})
    desc.update({"geometry": {"default": f"geometry.fendas.{NOME}"},
                 "animations": {**{c: f"animation.fendas.{NOME}.{c}" for c, _ in CLIPES}, "estado": ac},
                 "scripts": {"animate": ["estado"]}})
    modo = "modelo próprio"
else:
    # só para carregar e dar para testar: um bicho de quatro patas que o projeto já tem, em tamanho grande
    camadas = [("default", "entity_alphatest", "fam_lobo")]
    desc.update({"geometry": {"default": "geometry.fendas.fam_lobo"}, "scripts": {"scale": "2.2"}})
    modo = "visual provisório"
desc["materials"] = {k: mat for k, mat, _ in camadas}
desc["textures"] = {k: f"textures/entity/{tex}" for k, _, tex in camadas}
desc["render_controllers"] = [f"{rc}_{k}" for k, _, _ in camadas]
w(RP / "render_controllers" / f"{NOME}.rc.json", {"format_version": "1.8.0", "render_controllers": {
    f"{rc}_{k}": {"geometry": "Geometry.default", "materials": [{"*": f"Material.{k}"}], "textures": [f"Texture.{k}"]}
    for k, _, _ in camadas}})
w(RP / "entity" / f"{NOME}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": desc}})
print(f"sapo do brejo: {modo}")
