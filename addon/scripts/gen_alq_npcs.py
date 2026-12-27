#!/usr/bin/python3
"""O alquimista (Silvério) e a guardiã do círculo (Aroeira): entidades e um visual PROVISÓRIO em caixas.

Roda no build.sh ANTES do bb_import: quando existir art/blockbench/<nome>.bbmodel com o <nome>.json ao lado, o bb_import
grava por cima geometria, clipes e texturas, e nada aqui precisa mudar.

Contrato do modelo (nome = alquimista ou guardiao_druida):
  art/blockbench/<nome>.json: {"entity": "<nome>", "geometry_identifier": "geometry.fendas.<nome>",
      "animations": ["idle", "conversa", "trabalha"],
      "textures": {"color": "<nome>", "glow": "<nome>_glow", "mer": "<nome>_mer"}}
  Altura: alquimista 34 px (homem magro e alto, pouco mais de 2 blocos); guardiã 31 px (quase 2 blocos).
  Pés em y = 0, frente para -z. Clipes em loop: idle (parado, olha quem chega), conversa (quando falam com a pessoa),
  trabalha (ninguém por perto: ele mexe no caldeirão, ela cuida das plantas). O brilho vai só na textura _glow
  (jarro da planta; flores do bordão).
"""
import json
import os
import random
from pathlib import Path

from PIL import Image

ROOT = Path(os.environ.get("FENDAS_ADDON_ROOT", Path(__file__).resolve().parent.parent))
BP, RP = ROOT / "BP", ROOT / "RP"
# fendas:estado -> clipe
CLIPES = ("idle", "conversa", "trabalha")


def w(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")


# caixas: osso, origem, tamanho, cor, brilha
PELE, CABELO, CASACO, CASACO_2, CALCA, BOTA = (196, 156, 122), (38, 32, 30), (86, 110, 58), (64, 84, 46), (52, 48, 44), (78, 60, 44)
FAIXA, MANCHA, VARA, VIDRO, PLANTA, FLOR = (206, 190, 156), (120, 96, 110), (92, 62, 38), (150, 214, 214), (130, 255, 150), (255, 226, 110)
CAPA, CAPA_2, VESTE, GALHO, CABELO_2, ROSA = (96, 66, 44), (72, 100, 52), (150, 130, 92), (120, 92, 62), (190, 196, 180), (240, 150, 190)

ALQUIMISTA = [
    ("leg_r", [-3.5, 0, -1.5], [3, 3, 3], BOTA), ("leg_r", [-3.5, 3, -1.5], [3, 11, 3], CALCA),
    ("leg_l", [0.5, 0, -1.5], [3, 3, 3], BOTA), ("leg_l", [0.5, 3, -1.5], [3, 11, 3], CALCA),
    ("body", [-4, 14, -2], [8, 11, 4], CASACO), ("body", [-4.5, 7, -2.5], [3, 8, 5], CASACO_2), ("body", [1.5, 7, -2.5], [3, 8, 5], CASACO_2),
    ("body", [-4.5, 7, 1.5], [9, 8, 1], CASACO), ("body", [-4.2, 15, -2.3], [8.4, 1, 4.6], BOTA), ("body", [-1, 18, -2.2], [2, 7, 1], FAIXA),
    ("head", [-3.5, 25, -3.5], [7, 7, 7], PELE), ("head", [-4, 30.5, -3.8], [8, 2.5, 8], CABELO), ("head", [-4, 26, 1], [8, 5, 3], CABELO),
    ("head", [-2.5, 28.5, -3.7], [1.5, 1, 0.3], CABELO), ("head", [1, 28.5, -3.7], [1.5, 1, 0.3], CABELO), ("head", [-0.5, 26.5, -4], [1, 2, 0.6], PELE),
    ("arm_r", [-6.5, 17, -1.5], [2.5, 8, 3], CASACO), ("arm_r", [-6.5, 13, -1.4], [2.5, 4, 2.8], FAIXA), ("arm_r", [-6.4, 11, -1.2], [2.3, 2, 2.4], MANCHA),
    ("arm_l", [4, 17, -1.5], [2.5, 8, 3], CASACO), ("arm_l", [4, 13, -1.4], [2.5, 4, 2.8], FAIXA), ("arm_l", [4.1, 11, -1.2], [2.3, 2, 2.4], MANCHA),
    # vara no ombro, com o jarro pendurado atrás
    ("vara", [4.5, 24.5, -7], [1, 1, 19], VARA), ("vara", [4.8, 19.5, 10.8], [0.4, 5, 0.4], FAIXA),
    ("vara", [3, 14.5, 9], [4, 5, 4], VIDRO), ("vara", [3.5, 19.5, 9.5], [3, 1, 3], VARA),
    ("vara", [4.5, 14.8, 8.8], [1, 3, 0.4], PLANTA, True), ("vara", [3.6, 16.5, 8.8], [2.8, 1.2, 0.4], PLANTA, True), ("vara", [4.3, 17.7, 8.8], [1.4, 1.2, 0.4], FLOR, True),
]
GUARDIA = [
    ("leg_r", [-3, 0, -1.5], [2.5, 3, 3], BOTA), ("leg_l", [0.5, 0, -1.5], [2.5, 3, 3], BOTA),
    ("leg_r", [-3, 3, -1.5], [2.5, 9, 3], VESTE), ("leg_l", [0.5, 3, -1.5], [2.5, 9, 3], VESTE),
    ("body", [-4.5, 3, -2.5], [9, 9, 5], VESTE), ("body", [-4, 12, -2], [8, 11, 4], CAPA_2), ("body", [-5, 5, 1.5], [10, 18, 1.5], CAPA),
    ("body", [-4.3, 15, -2.3], [8.6, 1.2, 4.6], GALHO), ("body", [-5.5, 20.5, -2.5], [11, 3, 5], CAPA),
    ("head", [-3.5, 23, -3.5], [7, 7, 7], PELE), ("head", [-4, 28.5, -3], [8, 2.5, 7.5], CAPA_2), ("head", [-4.2, 22, 1], [8.4, 7.5, 3.2], CAPA_2),
    ("head", [-4, 24, -3.7], [1.5, 5, 2], CABELO_2), ("head", [2.5, 24, -3.7], [1.5, 5, 2], CABELO_2),
    ("head", [-2.3, 26.3, -3.7], [1.4, 1, 0.3], CABELO), ("head", [0.9, 26.3, -3.7], [1.4, 1, 0.3], CABELO),
    ("head", [-4.2, 29.5, -3.6], [8.4, 1.2, 1], GALHO), ("head", [-3.6, 30.5, -3.9], [1.4, 1.4, 1], ROSA), ("head", [1.6, 30.5, -3.9], [1.4, 1.4, 1], FLOR, True),
    ("head", [-5.5, 30, 0], [1, 4, 1], GALHO), ("head", [-7, 32.5, 0], [2, 1, 1], GALHO), ("head", [4.5, 30, 0], [1, 4, 1], GALHO), ("head", [5, 32.5, 0], [2, 1, 1], GALHO),
    ("arm_r", [-6.5, 15, -1.5], [2.5, 8, 3], CAPA_2), ("arm_r", [-6.3, 11, -1.2], [2.2, 4, 2.4], PELE),
    ("arm_l", [4, 15, -1.5], [2.5, 8, 3], CAPA_2), ("arm_l", [4.2, 11, -1.2], [2.2, 4, 2.4], PELE),
    ("vara", [5, 0, -4], [1, 30, 1], GALHO), ("vara", [4, 29, -5], [3, 1, 3], GALHO), ("vara", [4.3, 30, -4.7], [2.4, 2.4, 2.4], PLANTA, True),
]
PIVOS = {"body": [0, 14, 0], "head": [0, 25, 0], "arm_r": [-5, 23, 0], "arm_l": [5, 23, 0], "leg_r": [-2, 13, 0], "leg_l": [2, 13, 0], "vara": [5, 23, 0]}
PAIS = {"head": "body", "arm_r": "body", "arm_l": "body", "vara": "body"}


def empacota(caixas, lado=128):
    """um quadrado por face, pintado em três faixas: cada caixa ganha o seu desdobrado (uv de caixa)"""
    x = y = linha = 0
    uvs = []
    for c in caixas:
        dx, dy, dz = (max(1, int(round(v + .49))) for v in c[2])
        larg, alt = 2 * (dx + dz), dz + dy
        if x + larg > lado:
            x, y, linha = 0, y + linha, 0
        uvs.append((x, y, dx, dy, dz))
        x, linha = x + larg, max(linha, alt)
    assert y + linha <= lado, "atlas cheio"
    return uvs


def pinta(caixas, uvs, lado, so_brilho, semente):
    r = random.Random(semente)
    im = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    for c, (x, y, dx, dy, dz) in zip(caixas, uvs):
        brilha = len(c) > 4 and c[4]
        if so_brilho and not brilha:
            continue
        cor = c[3]
        for i in range(x, x + 2 * (dx + dz)):
            for j in range(y, y + dz + dy):
                k = 1.0 if j < y + dz else 1.08 if j < y + dz + max(1, dy // 4) else .8 if j >= y + dz + dy - 1 else 1.0
                k *= 1 - .05 * (r.random() < .12)
                im.putpixel((i, j), (*(min(255, int(v * k)) for v in cor), 255))
    return im


def animacoes(nome):
    a = f"animation.fendas.{nome}."
    s = "math.sin(query.anim_time * 90)"
    return {"format_version": "1.8.0", "animations": {
        a + "idle": {"loop": True, "animation_length": 4.0, "bones": {
            "body": {"rotation": [f"{s} * 1.2", 0, 0]}, "head": {"rotation": [f"{s} * 2", "math.sin(query.anim_time * 90 + 60) * 6", 0]},
            "arm_r": {"rotation": [0, 0, f"2 + {s} * 2"]}, "arm_l": {"rotation": [0, 0, f"-2 - {s} * 2"]}}},
        a + "conversa": {"loop": True, "animation_length": 2.0, "bones": {
            "head": {"rotation": ["math.sin(query.anim_time * 360) * 5", 0, "math.sin(query.anim_time * 180) * 3"]},
            "arm_r": {"rotation": ["-35 + math.sin(query.anim_time * 180) * 18", 0, 6]}}},
        a + "trabalha": {"loop": True, "animation_length": 4.0, "bones": {
            "body": {"rotation": [f"14 + {s} * 4", 0, 0]}, "head": {"rotation": [10, f"{s} * 8", 0]},
            "arm_r": {"rotation": ["-55 + math.sin(query.anim_time * 180) * 16", "math.cos(query.anim_time * 180) * 16", 0]},
            "arm_l": {"rotation": ["-20", 0, -4]}}}}}


def faz(nome, caixas, semente):
    ident, lado = f"fendas:npc_{nome}", 128
    w(BP / "entities" / f"npc_{nome}.json", {"format_version": "1.26.0", "minecraft:entity": {
        "description": {"identifier": ident, "is_spawnable": False, "is_summonable": True, "is_experimental": False,
                        "properties": {"fendas:estado": {"type": "int", "range": [0, 2], "default": 0, "client_sync": True}}},
        "components": {
            "minecraft:health": {"value": 20, "max": 20},
            "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
            "minecraft:collision_box": {"width": .6, "height": 1.9},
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
        "states": {c: {"animations": [c], "blend_transition": .6 if nome == "guardiao_druida" else .2, "transitions": [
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
    uvs = empacota(caixas, lado)
    ossos = [{"name": o, "pivot": p, **({"parent": PAIS[o]} if o in PAIS else {}),
              "cubes": [{"origin": c[1], "size": c[2], "uv": [u[0], u[1]]} for c, u in zip(caixas, uvs) if c[0] == o]} for o, p in PIVOS.items()]
    w(RP / "models/entity" / f"{nome}.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.fendas.{nome}", "texture_width": lado, "texture_height": lado,
                        "visible_bounds_width": 3, "visible_bounds_height": 3, "visible_bounds_offset": [0, 1.2, 0]},
        "bones": ossos}]})
    w(RP / "animations" / f"{nome}.animation.json", animacoes(nome))
    (RP / "textures/entity").mkdir(parents=True, exist_ok=True)
    pinta(caixas, uvs, lado, False, semente).save(RP / f"textures/entity/{nome}.png")
    pinta(caixas, uvs, lado, True, semente).save(RP / f"textures/entity/{nome}_glow.png")


def main():
    faz("alquimista", ALQUIMISTA, 11)
    faz("guardiao_druida", GUARDIA, 12)
    print("alquimista e guardiã: 2 entidades (visual provisório)")


if __name__ == "__main__":
    main()
