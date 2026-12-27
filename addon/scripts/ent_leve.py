"""O que os geradores do Livro, das Sementes e da Sombra dividem: a entidade leve do BP, caixas e um PNG sem PIL."""
import json
import os
import struct
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("FENDAS_ADDON_ROOT", HERE.parent))
BP, RP = ROOT / "BP", ROOT / "RP"
ARTE = HERE.parent.parent / "art" / "blockbench"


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


# textura em faixas de cor: cada cor ocupa um quadrado de 16, e a caixa aponta para o dela
def paleta(path, cores):
    png(path, 64, lambda x, y: cores[min(len(cores) - 1, (y // 16) * 4 + x // 16)] if (x % 16 + y % 16) % 11 else
        tuple(max(0, c - 14) for c in cores[min(len(cores) - 1, (y // 16) * 4 + x // 16)][:3]) + (cores[min(len(cores) - 1, (y // 16) * 4 + x // 16)][3],))


def caixa(origem, tam, cor, inflar=0):
    """caixa de uma cor só: todas as faces no quadrado daquela cor"""
    uv = [(cor % 4) * 16 + 2, (cor // 4) * 16 + 2]
    c = {"origin": origem, "size": tam, "uv": {f: {"uv": uv, "uv_size": [6, 6]} for f in ("north", "south", "east", "west", "up", "down")}}
    if inflar:
        c["inflate"] = inflar
    return c


def osso(nome, pivo, caixas=(), pai=None, rot=None):
    b = {"name": nome, "pivot": pivo, "cubes": list(caixas)}
    if pai:
        b["parent"] = pai
    if rot:
        b["rotation"] = rot
    return b


def geometria(nome, ossos, largura=3, altura=3):
    w(RP / "models" / "entity" / f"{nome}.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.fendas.{nome}", "texture_width": 64, "texture_height": 64,
                        "visible_bounds_width": largura, "visible_bounds_height": altura, "visible_bounds_offset": [0, altura / 2 - .5, 0]},
        "bones": ossos}]})


def entidade(nome, propriedades, caixa_colisao=.2):
    """entidade leve movida por script: sem gravidade, sem dano, sem saque, ninguém a escolhe como alvo"""
    w(BP / "entities" / f"{nome}.json", {"format_version": "1.26.0", "minecraft:entity": {
        "description": {"identifier": f"fendas:{nome}", "is_spawnable": False, "is_summonable": True, "is_experimental": False,
                        "properties": propriedades},
        "components": {
            "minecraft:health": {"value": 20, "max": 20},
            "minecraft:collision_box": {"width": caixa_colisao, "height": caixa_colisao},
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


def inteiro(maximo):
    return {"type": "int", "range": [0, maximo], "default": 0, "client_sync": True}


def controlador(nome, clipes, mistura=.1):
    """um estado por valor de fendas:estado, com o nome do clipe"""
    estado = "query.property('fendas:estado')"
    w(RP / "animation_controllers" / f"{nome}.ac.json", {"format_version": "1.10.0", "animation_controllers": {
        f"controller.animation.{nome}.estado": {"initial_state": clipes[0], "states": {
            c: {"animations": [c], "blend_transition": mistura,
                "transitions": [{o: f"{estado} == {i}"} for i, o in enumerate(clipes) if o != c]}
            for c in clipes}}}})
    return f"controller.animation.{nome}.estado"
