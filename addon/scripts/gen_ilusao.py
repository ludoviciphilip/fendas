#!/usr/bin/env python3
"""A cópia da magia Miragens (magia/ilusao.ts move por script): corpo de jogador translúcido, sem a pele de ninguém
(o Bedrock não deixa copiar a pele de quem lançou)."""
import json
import os
from pathlib import Path

from PIL import Image

ROOT = Path(os.environ.get("FENDAS_ADDON_ROOT", Path(__file__).resolve().parent.parent))
BP, RP = ROOT / "BP", ROOT / "RP"


def w(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")


w(BP / "entities" / "miragem.json", {"format_version": "1.26.0", "minecraft:entity": {
    "description": {"identifier": "fendas:miragem", "is_spawnable": False, "is_summonable": True, "is_experimental": False},
    "components": {
        "minecraft:health": {"value": 1, "max": 1},
        "minecraft:collision_box": {"width": 0.6, "height": 1.8},
        "minecraft:physics": {"has_gravity": False, "has_collision": False},
        "minecraft:movement": {"value": 0.0},
        "minecraft:knockback_resistance": {"value": 1.0},
        "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
        "minecraft:damage_sensor": {"triggers": {"cause": "all", "deals_damage": "no"}},
        "minecraft:fire_immune": {},
        "minecraft:nameable": {"allow_name_tag_renaming": False, "always_show": True},
        "minecraft:loot": {"table": "loot_tables/empty.json"},
        "minecraft:type_family": {"family": ["fendas_companheiro"]},
    }}})

# pernas e braços balançam pelo relógio: andando por teleporte o jogo não conta distância
balanco = "math.sin(query.life_time * 500) * 35"
w(RP / "animations" / "miragem.animation.json", {"format_version": "1.8.0", "animations": {
    "animation.fendas.miragem.andar": {"loop": True, "bones": {
        "rightArm": {"rotation": [f"-({balanco})", 0, 0]}, "leftArm": {"rotation": [balanco, 0, 0]},
        "rightLeg": {"rotation": [balanco, 0, 0]}, "leftLeg": {"rotation": [f"-({balanco})", 0, 0]}}}}})
w(RP / "render_controllers" / "miragem.rc.json", {"format_version": "1.8.0", "render_controllers": {
    "controller.render.miragem": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}}})
w(RP / "entity" / "miragem.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
    "identifier": "fendas:miragem",
    "materials": {"default": "entity_alphablend"},
    "textures": {"default": "textures/entity/miragem"},
    "geometry": {"default": "geometry.humanoid.custom"},
    "animations": {"andar": "animation.fendas.miragem.andar"},
    "scripts": {"animate": ["andar"]},
    "render_controllers": ["controller.render.miragem"]}}})

# vulto lilás: mais claro em cima, sumindo nos pés
img = Image.new("RGBA", (64, 64))
for y in range(64):
    for x in range(64):
        claro = 1 - (y % 32) / 48
        grao = ((x * 7 + y * 13) % 11) * 3
        img.putpixel((x, y), (int(150 * claro) + grao, int(130 * claro) + grao, int(215 * claro) + grao, 150 - (y % 32) * 2))
# olhos, para se ler de que lado está a frente
for x in (9, 10, 13, 14):
    img.putpixel((x, 12), (240, 235, 255, 230))
(RP / "textures" / "entity").mkdir(parents=True, exist_ok=True)
img.save(RP / "textures" / "entity" / "miragem.png")
print("ilusão: miragem")
