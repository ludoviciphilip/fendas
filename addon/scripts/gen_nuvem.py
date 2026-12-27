#!/usr/bin/env python3
"""Entidade da Nuvem de Estimação (magia/nuvem.ts move por script). Contrato com o modelo em docs/MAGIA.md.

Enquanto não existir art/blockbench/nuvem_estimacao.bbmodel, o desenho é provisório (caixas cinzas feitas aqui).
Com o modelo, este arquivo só faz a ligação: o bb_import.py, que roda depois, exporta geometria, textura e clipes.
Se o manifesto do modelo tiver uma textura "cansada", ela entra quando fendas:cansada fica verdadeira.
"""
import json
import os
import struct
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("FENDAS_ADDON_ROOT", HERE.parent))
BP, RP = ROOT / "BP", ROOT / "RP"
ARTE = HERE.parent.parent / "art" / "blockbench"
NOME = "nuvem_estimacao"
# fendas:estado 0..5 -> clipe
CLIPES = ("idle", "surge", "chove", "incha", "raio", "some")


def w(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")


def png(path, lado, pixel):
    bruto = b"".join(b"\0" + b"".join(bytes(pixel(x, y)) for x in range(lado)) for y in range(lado))

    def bloco(tipo, dado):
        return struct.pack(">I", len(dado)) + tipo + dado + struct.pack(">I", zlib.crc32(tipo + dado))

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + bloco(b"IHDR", struct.pack(">IIBBBBB", lado, lado, 8, 6, 0, 0, 0))
                     + bloco(b"IDAT", zlib.compress(bruto)) + bloco(b"IEND", b""))


w(BP / "entities" / f"{NOME}.json", {"format_version": "1.26.0", "minecraft:entity": {
    "description": {"identifier": f"fendas:{NOME}", "is_spawnable": False, "is_summonable": True, "is_experimental": False,
                    "properties": {"fendas:estado": {"type": "int", "range": [0, 5], "default": 0, "client_sync": True},
                                   "fendas:cansada": {"type": "bool", "default": False, "client_sync": True}}},
    "components": {
        "minecraft:health": {"value": 20, "max": 20},
        "minecraft:collision_box": {"width": .2, "height": .2},  # mínima: não para o golpe nem a flecha do dono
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
descricao = {"identifier": f"fendas:{NOME}", "materials": {"default": "entity_alphatest"}}
controle = {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}
controladores = {rc: controle}

if (ARTE / f"{NOME}.bbmodel").exists():
    manifesto = ARTE / f"{NOME}.json"
    dados = json.loads(manifesto.read_text()) if manifesto.exists() else {}
    texturas = dados.get("textures", {})
    descricao["geometry"] = {"default": dados.get("geometry_identifier", f"geometry.fendas.{NOME}")}
    descricao["textures"] = {"default": f"textures/entity/{texturas.get('color', NOME)}"}
    if "cansada" in texturas:
        descricao["textures"]["cansada"] = f"textures/entity/{texturas['cansada']}"
        controle["textures"] = ["query.property('fendas:cansada') ? Texture.cansada : Texture.default"]
    if "glow" in texturas:
        descricao["materials"]["glow"] = "entity_emissive_alpha"
        descricao["textures"]["glow"] = f"textures/entity/{texturas['glow']}"
        controladores[f"{rc}_glow"] = {"geometry": "Geometry.default", "materials": [{"*": "Material.glow"}], "textures": ["Texture.glow"]}
    ac = f"controller.animation.{NOME}.estado"
    w(RP / "animation_controllers" / f"{NOME}.ac.json", {"format_version": "1.10.0", "animation_controllers": {ac: {
        "initial_state": "idle",
        "states": {c: {"animations": [c], "blend_transition": .1, "transitions": [
            {outro: f"query.property('fendas:estado') == {i}"} for i, outro in enumerate(CLIPES) if outro != c]}
            for c in CLIPES}}}})
    descricao["animations"] = {**{c: f"animation.fendas.{NOME}.{c}" for c in CLIPES}, "estado": ac}
    descricao["scripts"] = {"animate": ["estado"]}
    aviso = "modelo do Blockbench"
else:
    geo = f"geometry.fendas.{NOME}_provisoria"
    caixa = lambda o, s: {"origin": o, "size": s, "uv": [0, 0]}
    w(RP / "models" / "entity" / f"{NOME}_provisoria.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": geo, "texture_width": 64, "texture_height": 64,
                        "visible_bounds_width": 2, "visible_bounds_height": 2, "visible_bounds_offset": [0, .5, 0]},
        "bones": [{"name": "nuvem", "pivot": [0, 6, 0], "cubes": [
            caixa([-10, 1, -6], [20, 7, 12]), caixa([-7, 8, -4], [9, 4, 8]), caixa([1, 7, -5], [7, 4, 9]),
        ]}, {"name": "cara", "parent": "nuvem", "pivot": [0, 4, -6], "cubes": [
            # dois olhos e a boca emburrada, na frente (-z)
            {"origin": [-5, 4, -6.2], "size": [2, 2, .2], "uv": [0, 48]},
            {"origin": [3, 4, -6.2], "size": [2, 2, .2], "uv": [0, 48]},
            {"origin": [-2, 2, -6.2], "size": [4, 1, .2], "uv": [0, 48]},
        ]}]}]})
    png(RP / "textures" / "entity" / f"{NOME}_provisoria.png", 64,
        lambda x, y: (40, 44, 60, 255) if y >= 48 else ((206, 212, 226, 255) if (x + y) % 7 else (186, 192, 210, 255)))
    descricao["geometry"] = {"default": geo}
    descricao["textures"] = {"default": f"textures/entity/{NOME}_provisoria"}
    aviso = "visual provisório"

descricao["render_controllers"] = list(controladores)
w(RP / "render_controllers" / f"{NOME}.rc.json", {"format_version": "1.8.0", "render_controllers": controladores})
w(RP / "entity" / f"{NOME}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": descricao}})
print(f"nuvem de estimação: entidade e {aviso}")
