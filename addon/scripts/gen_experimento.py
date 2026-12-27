#!/usr/bin/python3
"""O Experimento (chefe que muda de elemento): entidade, controlador, entidade cliente e o material que ele deixa.

Roda no build.sh ANTES do bb_import, que grava por cima geometria, clipes e a textura base a partir de
art/blockbench/experimento.bbmodel. A parte do RP que o bb_import não sabe fazer (materiais, texturas por elemento e
render controllers) é do modelo: scripts/experimento_rp.py.

Contrato (entidade fendas:experimento): 46 px de altura, frente para -z.
  fendas:estado   -> 0 idle, 1 anda, 2 desperta, 3 golpe1, 4 golpe2, 5 jorra, 6 solta, 7 area, 8 salto, 9 bebe,
                     10 cansado, 11 luta, 12 corre, 13 para
  fendas:elemento -> 0 vazio, 1 fogo, 2 gelo, 3 raio, 4 misturado
  fendas:racha    -> 0 a 2
"""
import json

from PIL import Image

import experimento_rp
from gen_magos import BP, RP, w

NOME = "experimento"
CLIPES = ["idle", "anda", "desperta", "golpe1", "golpe2", "jorra", "solta", "area", "salto", "bebe", "cansado", "luta",
          "corre", "para"]


def entidade():
    ident = f"fendas:{NOME}"
    inteiro = lambda teto: {"type": "int", "range": [0, teto], "default": 0, "client_sync": True}
    # sem comportamento do jogo: quem anda e golpeia é o script (boss/experimento.ts)
    w(BP / "entities" / f"{NOME}.json", {"format_version": "1.26.0", "minecraft:entity": {
        "description": {"identifier": ident, "is_spawnable": False, "is_summonable": True, "is_experimental": False,
                        "properties": {"fendas:estado": inteiro(len(CLIPES) - 1), "fendas:elemento": inteiro(4), "fendas:racha": inteiro(2)}},
        "components": {
            "minecraft:collision_box": {"width": 1.4, "height": 1.9},
            "minecraft:physics": {},
            "minecraft:persistent": {},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:nameable": {"allow_name_tag_renaming": False, "always_show": False},
            "minecraft:damage_sensor": {"triggers": [{"cause": "fall", "deals_damage": "no"}]},
            "minecraft:health": {"value": 100, "max": 100},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:fire_immune": {},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True},
            "minecraft:type_family": {"family": ["monster", "mob", "fendas_inimigo", "fendas_boss"]},
            "minecraft:boss": {"hud_range": 48, "should_darken_sky": False},
        }}})
    ac = f"controller.animation.{NOME}.estado"
    w(RP / "animation_controllers" / f"{NOME}.ac.json", {"format_version": "1.10.0", "animation_controllers": {ac: {
        "initial_state": CLIPES[0],
        "states": {c: {"animations": [c], "blend_transition": .1, "transitions": [
            {outro: f"query.property('fendas:estado') == {i}"} for i, outro in enumerate(CLIPES) if outro != c]} for c in CLIPES}}}})
    descricao = {
        "identifier": ident,
        "geometry": {"default": f"geometry.fendas.{NOME}"},
        "animations": {**{c: f"animation.fendas.{NOME}.{c}" for c in CLIPES}, "estado": ac},
        "scripts": {"animate": ["estado"]},
    }
    descricao.update(experimento_rp.gera_rp(RP))
    w(RP / "entity" / f"{NOME}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": descricao}})


def material():
    """o Caco que Muda de Cor: material que só ele deixa"""
    w(BP / "items" / "caco_cambiante.json", {"format_version": "1.21.40", "minecraft:item": {
        "description": {"identifier": "fendas:caco_cambiante", "menu_category": {"category": "items"}},
        "components": {"minecraft:icon": "fendas:caco_cambiante", "minecraft:display_name": {"value": "§bCaco que Muda de Cor"},
                       "minecraft:max_stack_size": 16, "minecraft:glint": True}}})
    linhas = ["................", "........w.......", ".......wv.......", "......wvvv......", "......wvvov.....", ".....wvvooo.....",
              ".....wvooooo....", "....wvvoyyov....", "....wvvyyyvv....", "...wvvbyyvvv....", "...wvbbbvvvv....", "..wvbbbbvvvd....",
              "..wvvbbvvddd....", "...ddvvvdd......", ".....dddd.......", "................"]
    cores = {"w": (235, 250, 255), "v": (150, 190, 196), "d": (70, 100, 112), "o": (255, 138, 40), "y": (250, 226, 90), "b": (120, 200, 250)}
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, linha in enumerate(linhas):
        for x, c in enumerate(linha):
            if c in cores:
                im.putpixel((x, y), (*cores[c], 255))
    (RP / "textures/items").mkdir(parents=True, exist_ok=True)
    im.save(RP / "textures/items/caco_cambiante.png")
    atlas = RP / "textures/item_texture.json"
    d = json.loads(atlas.read_text()) if atlas.exists() else {"resource_pack_name": "fendas", "texture_name": "atlas.items", "texture_data": {}}
    d["texture_data"]["fendas:caco_cambiante"] = {"textures": "textures/items/caco_cambiante"}
    w(atlas, d)


def main():
    entidade()
    material()
    print("experimento: entidade, controlador e material")


if __name__ == "__main__":
    main()
