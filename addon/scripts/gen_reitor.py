#!/usr/bin/python3
"""O Reitor (chefe da ala em ruínas da Academia): entidade, vela diante do trono e material que ele deixa.

Roda no build.sh ANTES do bb_import. O visual dele é do modelo (art/blockbench/reitor.bbmodel + reitor.json): geometria,
clipes, textura, _mer e texture_set vêm do bb_import; materiais, textura da fase 3 e render controllers, do reitor_rp.py.
Aqui só se declara quem usa o quê: nada do que o modelo entrega é gravado por cima.

Contrato (entidade fendas:reitor): frente para -z.
  fendas:estado -> o índice do clipe na lista "animations" do reitor.json (0 idle ... 14 morre)
  fendas:fase   -> 1 a 3 (rosto, olhos e raízes)
  fendas:velas  -> 0 a 8, quantas acesas (apagam da 8 para a 1)
"""
import json
from pathlib import Path

from PIL import Image

import reitor_rp
from gen_magos import BP, RP, empacota, pinta, w

NOME = "reitor"
MANIFESTO = json.loads((Path(__file__).resolve().parents[2] / "art/blockbench" / f"{NOME}.json").read_text(encoding="utf-8"))
CLIPES = MANIFESTO["animations"]  # na ordem de fendas:estado

PEDRA_2, CERA, PAVIO, FOGO = (64, 64, 72), (232, 220, 176), (50, 40, 36), (255, 168, 40)


def geometria(ident, caixas, pivos, pais, lado, largura, altura):
    uvs = empacota(caixas, lado)
    ossos = [{"name": o, "pivot": p, **({"parent": pais.get(o, "root")} if o != "root" else {}),
              "cubes": [{"origin": c[1], "size": c[2], "uv": [u[0], u[1]]} for c, u in zip(caixas, uvs) if c[0] == o]} for o, p in pivos.items()]
    return uvs, {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": ident, "texture_width": lado, "texture_height": lado, "visible_bounds_width": largura,
                        "visible_bounds_height": altura, "visible_bounds_offset": [0, altura / 2, 0]}, "bones": ossos}]}


def imagens(nome, caixas, uvs, lado, semente):
    (RP / "textures/entity").mkdir(parents=True, exist_ok=True)
    pinta(caixas, uvs, lado, False, semente).save(RP / f"textures/entity/{nome}.png")


def entidade():
    ident = f"fendas:{NOME}"
    inteiro = lambda de, teto, d: {"type": "int", "range": [de, teto], "default": d, "client_sync": True}
    # sem comportamento do jogo: quem anda e golpeia é o script (boss/reitor.ts). Sentado ele não tem barra de chefe
    # nem família de monstro: isso entra com o evento fendas:luta
    w(BP / "entities" / f"{NOME}.json", {"format_version": "1.26.0", "minecraft:entity": {
        "description": {"identifier": ident, "is_spawnable": False, "is_summonable": True, "is_experimental": False,
                        "properties": {"fendas:estado": inteiro(0, len(CLIPES) - 1, 0), "fendas:fase": inteiro(1, 3, 1), "fendas:velas": inteiro(0, 8, 8)}},
        "components": {
            "minecraft:collision_box": {"width": 1.6, "height": 1.9},
            "minecraft:physics": {},
            "minecraft:persistent": {},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:nameable": {"allow_name_tag_renaming": False, "always_show": False},
            "minecraft:damage_sensor": {"triggers": [{"cause": "fall", "deals_damage": "no"}]},
            "minecraft:health": {"value": 100, "max": 100},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:fire_immune": {},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True},
        },
        "component_groups": {"fendas:luta": {
            "minecraft:type_family": {"family": ["monster", "mob", "fendas_inimigo", "fendas_boss"]},
            "minecraft:boss": {"hud_range": 32, "should_darken_sky": False},
        }},
        "events": {"fendas:luta": {"add": {"component_groups": ["fendas:luta"]}}},
    }})
    ac = f"controller.animation.{NOME}.estado"
    w(RP / "animation_controllers" / f"{NOME}.ac.json", {"format_version": "1.10.0", "animation_controllers": {ac: {
        "initial_state": CLIPES[0],
        "states": {c: {"animations": [c], "blend_transition": .15, "transitions": [
            {outro: f"query.property('fendas:estado') == {i}"} for i, outro in enumerate(CLIPES) if outro != c]} for c in CLIPES}}}})
    descricao = {
        "identifier": ident,
        "geometry": {"default": MANIFESTO["geometry_identifier"]},
        "animations": {**{c: f"animation.fendas.{NOME}.{c}" for c in CLIPES}, "estado": ac},
        "scripts": {"animate": ["estado"]},
    }
    descricao.update(reitor_rp.gera_rp(RP))
    w(RP / "entity" / f"{NOME}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": descricao}})


def vela():
    """a vela diante do trono: não morre, só se toca"""
    nome = "reitor_vela"
    ident = f"fendas:{nome}"
    w(BP / "entities" / f"{nome}.json", {"format_version": "1.26.0", "minecraft:entity": {
        "description": {"identifier": ident, "is_spawnable": False, "is_summonable": True, "is_experimental": False,
                        "properties": {"fendas:acesa": {"type": "int", "range": [0, 1], "default": 1, "client_sync": True}}},
        "components": {
            "minecraft:collision_box": {"width": 0.6, "height": 1.0},
            "minecraft:physics": {},
            "minecraft:persistent": {},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:nameable": {"allow_name_tag_renaming": False, "always_show": False},
            "minecraft:damage_sensor": {"triggers": [{"deals_damage": "no"}]},
            "minecraft:health": {"value": 20, "max": 20},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:fire_immune": {},
            "minecraft:type_family": {"family": ["inanimate"]},
        }}})
    caixas = [("root", [-4, 0, -4], [8, 2, 8], PEDRA_2), ("root", [-2, 2, -2], [4, 10, 4], CERA), ("root", [-.5, 12, -.5], [1, 1, 1], PAVIO),
              ("chama", [-1, 13, -1], [2, 4, 2], FOGO, True)]
    uvs, geo = geometria(f"geometry.fendas.{nome}", caixas, {"root": [0, 0, 0], "chama": [0, 13, 0]}, {}, 64, 1, 1.5)
    w(RP / "models/entity" / f"{nome}.geo.json", geo)
    (RP / "textures/entity").mkdir(parents=True, exist_ok=True)
    pinta(caixas, uvs, 64, False, 45).save(RP / f"textures/entity/{nome}.png")
    rc = f"controller.render.{nome}"
    w(RP / "render_controllers" / f"{nome}.rc.json", {"format_version": "1.8.0", "render_controllers": {rc: {
        "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"],
        "part_visibility": [{"*": True}, {"chama": "query.property('fendas:acesa') == 1"}]}}})
    w(RP / "entity" / f"{nome}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": ident, "materials": {"default": "entity_emissive_alpha"}, "textures": {"default": f"textures/entity/{nome}"},
        "geometry": {"default": f"geometry.fendas.{nome}"}, "render_controllers": [rc]}}})


def material():
    """a Cera que Não Esfria: material que só ele deixa"""
    w(BP / "items" / "cera_do_reitor.json", {"format_version": "1.21.40", "minecraft:item": {
        "description": {"identifier": "fendas:cera_do_reitor", "menu_category": {"category": "items"}},
        "components": {"minecraft:icon": "fendas:cera_do_reitor", "minecraft:display_name": {"value": "§eCera que Não Esfria"},
                       "minecraft:max_stack_size": 16, "minecraft:glint": True}}})
    linhas = ["................", ".......o........", "......oyo.......", "......oyyo......", ".......oo.......", ".......p........",
              ".....cccccc.....", "....cwwccccc....", "....cwcccccd....", "...ccwccccccd...", "...cwccccccdd...", "..ccwcccccccdd..",
              "..ccccccccccdd..", "..dccccccccddd..", "...ddddddddd....", "................"]
    cores = {"o": (255, 138, 40), "y": (255, 224, 110), "p": PAVIO, "c": CERA, "w": (255, 250, 228), "d": (168, 148, 104)}
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, linha in enumerate(linhas):
        for x, c in enumerate(linha):
            if c in cores:
                im.putpixel((x, y), (*cores[c], 255))
    (RP / "textures/items").mkdir(parents=True, exist_ok=True)
    im.save(RP / "textures/items/cera_do_reitor.png")
    atlas = RP / "textures/item_texture.json"
    d = json.loads(atlas.read_text()) if atlas.exists() else {"resource_pack_name": "fendas", "texture_name": "atlas.items", "texture_data": {}}
    d["texture_data"]["fendas:cera_do_reitor"] = {"textures": "textures/items/cera_do_reitor"}
    w(atlas, d)


def main():
    entidade()
    vela()
    material()
    print("reitor: entidade, vela e material")


if __name__ == "__main__":
    main()
