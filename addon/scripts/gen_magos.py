#!/usr/bin/python3
"""Os magos do mundo (Andarilho, Brasa, Geada): entidades e um visual PROVISÓRIO em caixas.

Roda no build.sh ANTES do bb_import: quando existir art/blockbench/<nome>.bbmodel com o <nome>.json ao lado, o bb_import
grava por cima geometria, clipes e texturas, e nada aqui precisa mudar.

Contrato do modelo (nome = mago_andarilho, mago_brasa ou mago_geada; entidade fendas:<nome>):
  art/blockbench/<nome>.json: {"entity": "<nome>", "geometry_identifier": "geometry.fendas.<nome>",
      "animations": [...], "textures": {"color": "<nome>", "glow": "<nome>_glow", "mer": "<nome>_mer"}}
  Altura 34, 35 e 38 px; pés em y = 0, frente para -z.
  fendas:estado -> clipe. Andarilho: 0 idle, 1 anda, 2 conversa, 3 some (0,8 s).
  Brasa e Geada: 0 idle, 1 anda, 2 conjura (laço, cajado erguido), 3 solta (0,5 s, impacto em 0,2 s), 4 area (1,2 s,
  cajado no chão em 0,8 s), 5 passo (0,5 s), 6 quebra (laço cambaleando), 7 morre (1,2 s).
"""
import json
import os
import random
from pathlib import Path

from PIL import Image

ROOT = Path(os.environ.get("FENDAS_ADDON_ROOT", Path(__file__).resolve().parent.parent))
BP, RP = ROOT / "BP", ROOT / "RP"
# nome: (duração, laço) na ordem de fendas:estado
PACIFICO = {"idle": (4.0, True), "anda": (1.0, True), "conversa": (2.0, True), "some": (0.8, False)}
HOSTIL = {"idle": (4.0, True), "anda": (1.0, True), "conjura": (1.0, True), "solta": (0.5, False),
          "area": (1.2, False), "passo": (0.5, False), "quebra": (1.0, True), "morre": (1.2, False)}


def w(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")


PELE, BOTA, MADEIRA = (196, 156, 122), (70, 52, 40), (102, 70, 44)
AZUL, AZUL_2, REMENDO, COURO, PAPEL, LUZ = (54, 86, 150), (40, 62, 112), (150, 118, 70), (110, 74, 46), (222, 206, 164), (255, 214, 110)
VERMELHO, PRETO, FERRO, BRASA, FOGO = (148, 34, 28), (34, 28, 30), (96, 98, 104), (255, 126, 30), (255, 190, 60)
GELO, GELO_2, MANTO, BARBA, OLHO = (150, 222, 255), (92, 150, 200), (70, 96, 130), (232, 238, 244), (170, 240, 255)


def corpo(tunica, barra, manga, altura):
    """pernas, tronco e braços comuns; altura = topo do tronco"""
    return [
        ("leg_r", [-3.5, 0, -1.5], [3, 3, 3], BOTA), ("leg_r", [-3.5, 3, -1.5], [3, 9, 3], barra),
        ("leg_l", [0.5, 0, -1.5], [3, 3, 3], BOTA), ("leg_l", [0.5, 3, -1.5], [3, 9, 3], barra),
        ("body", [-4.5, 5, -2.5], [9, 8, 5], barra), ("body", [-4, 13, -2], [8, altura - 13, 4], tunica),
        ("body", [-4.5, 14, -2.3], [9, 1, 4.6], BOTA), ("body", [-5.5, altura - 3, -2.5], [11, 3, 5], barra),
        ("arm_r", [-6.5, altura - 9, -1.5], [2.5, 9, 3], manga), ("arm_r", [-6.3, altura - 12, -1.2], [2.2, 3, 2.4], PELE),
        ("arm_l", [4, altura - 9, -1.5], [2.5, 9, 3], manga), ("arm_l", [4.2, altura - 12, -1.2], [2.2, 3, 2.4], PELE),
    ]


ANDARILHO = corpo(AZUL, AZUL_2, AZUL, 24) + [
    ("body", [-3, 16, -2.3], [3, 3, 0.4], REMENDO), ("body", [1, 8, -2.8], [2.5, 2.5, 0.4], REMENDO),
    ("body", [-5, 12, 2], [10, 13, 6], COURO), ("body", [-5.5, 25, 3], [11, 2, 3], PAPEL), ("body", [-4, 27, 3.5], [8, 2, 2], PAPEL),
    ("head", [-3.5, 24, -3.5], [7, 7, 7], PELE), ("head", [-4.5, 29, -4.5], [9, 2, 9], AZUL_2), ("head", [-3, 31, -3], [6, 3, 6], AZUL),
    ("head", [-2.3, 27.5, -3.7], [1.4, 1, 0.3], PRETO), ("head", [0.9, 27.5, -3.7], [1.4, 1, 0.3], PRETO), ("head", [-3, 22, -3.9], [6, 3, 1], COURO),
    ("vara", [-7, 0, -4], [1, 28, 1], MADEIRA),
    ("lanterna", [7.5, 24, -3], [3, 4, 3], LUZ, True), ("lanterna", [7, 28, -3.5], [4, 1, 4], COURO), ("lanterna", [7, 23, -3.5], [4, 1, 4], COURO),
]
BRASA_C = corpo(PRETO, VERMELHO, VERMELHO, 25) + [
    ("body", [-5, 3, 2], [10, 20, 1], VERMELHO), ("body", [-1, 16, -2.3], [2, 6, 0.4], BRASA, True),
    ("head", [-3.5, 25, -3.5], [7, 7, 7], FERRO), ("head", [-4.5, 31, -4], [9, 4, 8.5], VERMELHO), ("head", [-4.5, 25, 1], [9, 6, 3.5], VERMELHO),
    ("head", [-2.3, 28, -3.7], [1.5, 1.2, 0.3], BRASA, True), ("head", [0.8, 28, -3.7], [1.5, 1.2, 0.3], BRASA, True), ("head", [-1.5, 25.8, -3.7], [3, 0.8, 0.3], BRASA, True),
    ("vara", [-7.5, 0, -4], [1.2, 30, 1.2], MADEIRA), ("vara", [-8.5, 30, -4.8], [3, 2, 3], PRETO), ("vara", [-8, 32, -4.3], [2, 3, 2], FOGO, True),
]
GEADA_C = corpo(MANTO, GELO_2, MANTO, 26) + [
    ("body", [-5, 3, 2], [10, 22, 1], MANTO), ("body", [-4, 20, 3], [2, 9, 2], GELO, True), ("body", [1, 18, 3], [3, 12, 3], GELO, True), ("body", [-1.5, 22, 4], [2, 6, 2], GELO_2),
    ("head", [-3.5, 27, -3.5], [7, 7, 7], PELE), ("head", [-4, 33, -3.8], [8, 2, 8], BARBA), ("head", [-4, 28, 1], [8, 6, 3], BARBA),
    ("head", [-3, 20, -4.2], [6, 9, 1.5], BARBA), ("head", [-2.3, 30.5, -3.7], [1.4, 1, 0.3], OLHO, True), ("head", [0.9, 30.5, -3.7], [1.4, 1, 0.3], OLHO, True),
    ("head", [-3.5, 35, -1], [1, 3, 1], GELO, True), ("head", [2.5, 35, -1], [1, 3, 1], GELO, True),
    ("vara", [-7.5, 0, -4], [1.2, 31, 1.2], GELO_2), ("vara", [-8.5, 31, -4.8], [3, 4, 3], GELO, True), ("vara", [-8, 35, -4.3], [2, 3, 2], GELO, True),
]
PAIS = {"head": "body", "arm_r": "body", "arm_l": "body", "vara": "arm_r", "lanterna": "root"}


def pivos(altura):
    return {"root": [0, 0, 0], "body": [0, 13, 0], "head": [0, altura, 0], "arm_r": [-5, altura - 2, 0], "arm_l": [5, altura - 2, 0],
            "leg_r": [-2, 12, 0], "leg_l": [2, 12, 0], "vara": [-6, altura - 11, -3], "lanterna": [9, 26, -1.5]}


def empacota(caixas, lado):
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
        if so_brilho and not (len(c) > 4 and c[4]):
            continue
        for i in range(x, x + 2 * (dx + dz)):
            for j in range(y, y + dz + dy):
                k = 1.0 if j < y + dz else 1.08 if j < y + dz + max(1, dy // 4) else .8 if j >= y + dz + dy - 1 else 1.0
                k *= 1 - .05 * (r.random() < .12)
                im.putpixel((i, j), (*(min(255, int(v * k)) for v in c[3]), 255))
    return im


def clipe(nome, dur, laco):
    """poses simples, só para o gesto se ler enquanto o modelo não chega"""
    braco = lambda x, z=0: {"rotation": [x, 0, z]}
    s = "math.sin(query.anim_time * 90)"
    passo = "math.sin(query.anim_time * 360) * 30"
    ossos = {
        "idle": {"body": {"rotation": [f"{s} * 1.2", 0, 0]}, "lanterna": {"position": [0, f"{s} * 1.5", 0]}},
        "anda": {"leg_r": braco(passo), "leg_l": braco(f"-({passo})"), "arm_l": braco(f"-({passo}) * 0.5"), "lanterna": {"position": [0, "math.sin(query.anim_time * 360)", 0]}},
        "conversa": {"head": {"rotation": ["math.sin(query.anim_time * 360) * 5", 0, 0]}, "arm_l": braco("-40 + math.sin(query.anim_time * 180) * 18")},
        "some": {"root": {"scale": {"0.0": [1, 1, 1], "0.5": [1.1, 1.1, 1.1], "0.8": [0, 1.6, 0]}}, "arm_l": braco(-150), "arm_r": braco(-150)},
        "conjura": {"arm_r": braco("-150 + math.sin(query.anim_time * 720) * 5"), "arm_l": braco(-70), "head": braco(-10)},
        "solta": {"arm_r": {"rotation": {"0.0": [-150, 0, 0], "0.2": [-60, 0, 0], "0.5": [0, 0, 0]}}, "body": {"rotation": {"0.0": [-12, 0, 0], "0.2": [18, 0, 0], "0.5": [0, 0, 0]}}},
        "area": {"arm_r": {"rotation": {"0.0": [0, 0, 0], "0.6": [-170, 0, 0], "0.8": [-30, 0, 0], "1.2": [0, 0, 0]}},
                 "body": {"rotation": {"0.0": [0, 0, 0], "0.6": [-15, 0, 0], "0.8": [30, 0, 0], "1.2": [0, 0, 0]}}},
        "passo": {"body": {"rotation": {"0.0": [0, 0, 0], "0.15": [-25, 0, 0], "0.5": [0, 0, 0]}}},
        "quebra": {"body": {"rotation": ["22 + math.sin(query.anim_time * 360) * 6", 0, "math.sin(query.anim_time * 360) * 8"]}, "head": braco(20), "arm_l": braco(10, -20), "arm_r": braco(10, 20)},
        "morre": {"root": {"rotation": {"0.0": [0, 0, 0], "1.0": [-88, 0, 0], "1.2": [-90, 0, 0]}}},
    }[nome]
    return {"loop": True if laco else "hold_on_last_frame", "animation_length": dur, "bones": ossos}


def faz(nome, caixas, altura, clipes, comportamento, semente, largura):
    ident, lado = f"fendas:{nome}", 128
    w(BP / "entities" / f"{nome}.json", {"format_version": "1.26.0", "minecraft:entity": {
        "description": {"identifier": ident, "is_spawnable": False, "is_summonable": True, "is_experimental": False,
                        "properties": {"fendas:estado": {"type": "int", "range": [0, len(clipes) - 1], "default": 0, "client_sync": True}}},
        "components": {
            # altura 1,9 para todos: acima de 2 o teleporte do script não passa em vão de 2 blocos
            "minecraft:collision_box": {"width": largura, "height": 1.9},
            "minecraft:physics": {},
            "minecraft:persistent": {},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:nameable": {"allow_name_tag_renaming": False, "always_show": False},
            "minecraft:damage_sensor": {"triggers": [{"cause": "fall", "deals_damage": "no"}]},
            **comportamento,
        }}})
    ac = f"controller.animation.{nome}.estado"
    nomes = list(clipes)
    w(RP / "animation_controllers" / f"{nome}.ac.json", {"format_version": "1.10.0", "animation_controllers": {ac: {
        "initial_state": nomes[0],
        "states": {c: {"animations": [c], "blend_transition": .1, "transitions": [
            {outro: f"query.property('fendas:estado') == {i}"} for i, outro in enumerate(nomes) if outro != c]} for c in nomes}}}})
    w(RP / "render_controllers" / f"{nome}.rc.json", {"format_version": "1.8.0", "render_controllers": {
        f"controller.render.{nome}_{camada}": {"geometry": "Geometry.default", "materials": [{"*": f"Material.{mat}"}], "textures": [f"Texture.{mat}"]}
        for camada, mat in (("base", "default"), ("glow", "glow"))}})
    w(RP / "entity" / f"{nome}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": ident,
        "materials": {"default": "entity_alphatest", "glow": "entity_emissive_alpha"},
        "textures": {"default": f"textures/entity/{nome}", "glow": f"textures/entity/{nome}_glow"},
        "geometry": {"default": f"geometry.fendas.{nome}"},
        "animations": {**{c: f"animation.fendas.{nome}.{c}" for c in nomes}, "estado": ac},
        "scripts": {"animate": ["estado"]},
        "render_controllers": [f"controller.render.{nome}_base", f"controller.render.{nome}_glow"]}}})
    uvs = empacota(caixas, lado)
    ossos = [{"name": o, "pivot": p, **({"parent": PAIS.get(o, "root")} if o != "root" else {}),
              "cubes": [{"origin": c[1], "size": c[2], "uv": [u[0], u[1]]} for c, u in zip(caixas, uvs) if c[0] == o]} for o, p in pivos(altura).items()]
    w(RP / "models/entity" / f"{nome}.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.fendas.{nome}", "texture_width": lado, "texture_height": lado,
                        "visible_bounds_width": 3, "visible_bounds_height": 3.5, "visible_bounds_offset": [0, 1.4, 0]},
        "bones": ossos}]})
    w(RP / "animations" / f"{nome}.animation.json", {"format_version": "1.8.0", "animations": {
        f"animation.fendas.{nome}.{c}": clipe(c, *v) for c, v in clipes.items()}})
    (RP / "textures/entity").mkdir(parents=True, exist_ok=True)
    pinta(caixas, uvs, lado, False, semente).save(RP / f"textures/entity/{nome}.png")
    pinta(caixas, uvs, lado, True, semente).save(RP / f"textures/entity/{nome}_glow.png")


def main():
    # o pacífico não morre: o script cancela todo golpe (quests/andarilho.ts); fora de "mob" para magia não o escolher
    faz("mago_andarilho", ANDARILHO, 24, PACIFICO, {
        "minecraft:health": {"value": 20, "max": 20},
        "minecraft:knockback_resistance": {"value": 1.0},
        "minecraft:fire_immune": {},
        "minecraft:type_family": {"family": ["npc_fendas"]},
    }, 21, .8)
    # hostis: sem comportamento do jogo, quem anda e golpeia é o script (world/magos.ts)
    hostil = {
        "minecraft:health": {"value": 40, "max": 40},
        "minecraft:knockback_resistance": {"value": .7},
        "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0},
    }
    familia = lambda n: {"minecraft:type_family": {"family": ["monster", "mob", "fendas_inimigo", "fendas_mago", n]}}
    faz("mago_brasa", BRASA_C, 25, HOSTIL, {**hostil, **familia("mago_brasa"), "minecraft:fire_immune": {}}, 22, .8)
    faz("mago_geada", GEADA_C, 26, HOSTIL, {**hostil, **familia("mago_geada")}, 23, 1.2)
    print("magos: 3 entidades (visual provisório)")


if __name__ == "__main__":
    main()
