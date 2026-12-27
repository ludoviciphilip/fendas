#!/usr/bin/python3
"""Luz pontual colorida dos pontos fortes (world/lugares_luz.ts), para o Vibrant Visuals. Roda no build.sh, depois do
gen_atmos.py (que reescreve o local_lighting.json).

- BP/blocks/luz_foco_*.json: blocos invisíveis que só emitem luz (o nome começa por fendas:luz_, que o mod já trata como ar)
- RP/local_lighting/local_lighting.json: tipo point_light, que ilumina de um ponto e projeta sombra (custa mais que a
  estática: só um ou dois por lugar). A _fraco é a das vilas."""
import json
import os
from pathlib import Path

ROOT = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else Path(__file__).resolve().parent.parent
BP, RP = ROOT / "BP", ROOT / "RP"
# as mesmas cores das luzes estáticas (gen_atmos.py)
CORES = {"ambar": "#FFB347", "fria": "#A9D8FF", "turquesa": "#3FF0B8", "violeta": "#9A4DFF"}
NIVEL = {"": 15, "_fraco": 11}
FOCOS = ("ambar", "fria", "turquesa", "ambar_fraco", "fria_fraco", "turquesa_fraco", "violeta_fraco")


def w(p, o):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(o, indent=1, ensure_ascii=False) + "\n")


def main():
    luz = json.loads((RP / "local_lighting/local_lighting.json").read_text())
    blocos = json.loads((RP / "blocks.json").read_text())
    for nome in FOCOS:
        cor, _, fraco = nome.partition("_")
        ident = "fendas:luz_foco_" + nome
        w(BP / f"blocks/luz_foco_{nome}.json", {"format_version": "1.26.0", "minecraft:block": {
            "description": {"identifier": ident, "menu_category": {"category": "none"}},
            "components": {
                "minecraft:geometry": "minecraft:geometry.full_block",
                "minecraft:material_instances": {"*": {"texture": "fendas_vazio", "render_method": "alpha_test", "ambient_occlusion": False, "face_dimming": False}},
                "minecraft:collision_box": False, "minecraft:selection_box": False,
                "minecraft:light_emission": NIVEL["_" + fraco if fraco else ""], "minecraft:light_dampening": 0, "minecraft:replaceable": {},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0}, "minecraft:destructible_by_explosion": {"explosion_resistance": 0}}}})
        luz["minecraft:local_light_settings"][ident] = {"light_color": CORES[cor], "light_type": "point_light"}
        blocos[ident] = {"textures": "fendas_vazio", "sound": "glass"}
    w(RP / "local_lighting/local_lighting.json", luz)
    w(RP / "blocks.json", blocos)
    print("luz pontual dos lugares:", len(FOCOS), "blocos")


if __name__ == "__main__":
    main()
