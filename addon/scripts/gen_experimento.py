#!/usr/bin/python3
"""O Experimento (chefe que muda de elemento): entidade, o material que ele deixa e um visual PROVISÓRIO em caixas.

Roda no build.sh ANTES do bb_import, como o gen_irmas: quando existir art/blockbench/experimento.bbmodel com o
experimento.json ao lado, o bb_import grava por cima geometria, clipes e texturas, e o visual provisório se cala.
scripts/experimento_rp.py (opcional, do modelo) completa a parte do RP: gera_rp(RP, "experimento") devolve o que
entra na descrição da entidade cliente (materials, textures, render_controllers).

Contrato do modelo (entidade fendas:experimento): 46 px de altura, uns 30 de largura, pés em y = 0, frente para -z.
  fendas:estado   -> 0 idle, 1 anda, 2 desperta (2,4 s), 3 golpe1 (1,0 s, impacto 0,6), 4 golpe2 (1,3 s, 0,85),
                     5 jorra (laço), 6 solta (0,7 s, 0,3), 7 area (1,7 s, 1,2), 8 salto (1,4 s: sai 0,4, bate 1,1),
                     9 bebe (laço), 10 cansado (laço), 11 luta (1,2 s), 12 corre (laço), 13 para (3,0 s)
  fendas:elemento -> 0 vazio, 1 fogo, 2 gelo, 3 raio, 4 misturado
  fendas:racha    -> 0 a 2
"""
import importlib.util
import json
from pathlib import Path

from PIL import Image

import gen_magos as M

BP, RP = M.BP, M.RP
NOME = "experimento"
MODELO = Path(__file__).resolve().parents[2] / "art" / "blockbench" / f"{NOME}.bbmodel"
CLIPES = {"idle": (4.0, True), "anda": (1.2, True), "desperta": (2.4, False), "golpe1": (1.0, False), "golpe2": (1.3, False),
          "jorra": (1.0, True), "solta": (0.7, False), "area": (1.7, False), "salto": (1.4, False), "bebe": (1.0, True),
          "cansado": (2.0, True), "luta": (1.2, False), "corre": (0.6, True), "para": (3.0, False)}


def clipe(nome, dur, laco):
    """poses simples com o impacto no tempo do contrato, para a luta já se ler"""
    r = lambda x, z=0: {"rotation": [x, 0, z]}

    def k(*quadros, canal="rotation"):
        return {canal: {str(t): v for t, v in quadros}}

    zero = [0, 0, 0]
    passo = "math.sin(query.anim_time * 300) * 26"
    ossos = {
        "idle": {"tanque": r("math.sin(query.anim_time * 90) * 1.5"), "figura": {"position": [0, "math.sin(query.anim_time * 90) * 0.8", 0]}},
        "anda": {"leg_r": r(passo), "leg_l": r(f"-({passo}) * 0.5"), "tanque": r(4, "math.sin(query.anim_time * 300) * 6")},
        "desperta": {"tanque": k((0.0, [40, 0, 0]), (1.2, [35, 0, 8]), (2.0, [-8, 0, 0]), (2.4, zero)),
                     "root": k((0.0, [0, -5, 0]), (1.2, [0, -5, 0]), (2.4, zero), canal="position")},
        "golpe1": {"leg_r": k((0.0, zero), (0.45, [-60, 0, 0]), (0.6, [8, 0, 0]), (1.0, zero)),
                   "tanque": k((0.0, zero), (0.45, [-10, 0, 0]), (0.6, [14, 0, 0]), (1.0, zero))},
        "golpe2": {"mangueiras": k((0.0, zero), (0.7, [-30, 70, 0]), (0.85, [-30, -110, 0]), (1.3, zero)),
                   "tanque": k((0.0, zero), (0.7, [0, 30, 0]), (0.85, [8, -30, 0]), (1.3, zero))},
        "jorra": {"tanque": r("32 + math.sin(query.anim_time * 720) * 2")},
        "solta": {"tanque": k((0.0, zero), (0.2, [-20, 0, 0]), (0.3, [24, 0, 0]), (0.7, zero))},
        "area": {"tanque": k((0.0, zero), (1.0, [-24, 0, 0]), (1.2, [18, 0, 0]), (1.7, zero)),
                 "mangueiras": k((0.0, zero), (1.0, [-60, 0, 0]), (1.2, [10, 0, 0]), (1.7, zero))},
        "salto": {"leg_r": k((0.0, zero), (0.35, [-45, 0, 0]), (0.5, [20, 0, 0]), (1.1, [-20, 0, 0]), (1.4, zero)),
                  "leg_l": k((0.0, zero), (0.35, [-45, 0, 0]), (0.5, [20, 0, 0]), (1.1, [-20, 0, 0]), (1.4, zero)),
                  "tanque": k((0.0, zero), (0.35, [18, 0, 0]), (0.7, [-14, 0, 0]), (1.1, [22, 0, 0]), (1.4, zero))},
        "bebe": {"root": {"position": [0, -6, 0]}, "leg_r": r(-35), "leg_l": r(35),
                 "tanque": r(18), "mangueiras": r("-12 + math.sin(query.anim_time * 360) * 6")},
        "cansado": {"root": {"position": [0, -3, 0]}, "tanque": r("22 + math.sin(query.anim_time * 180) * 4", 6), "figura": r(25)},
        "luta": {"tanque": k((0.0, zero), (0.2, [0, 0, 12]), (0.4, [0, 0, -12]), (0.6, [0, 0, 9]), (0.9, [0, 0, -9]), (1.2, zero)),
                 "figura": k((0.0, zero), (0.3, [-30, 40, 0]), (0.9, [-30, -40, 0]), (1.2, zero))},
        "corre": {"leg_r": r("math.sin(query.anim_time * 600) * 40"), "leg_l": r("-math.sin(query.anim_time * 600) * 40"), "tanque": r(20), "mangueiras": r(-20)},
        "para": {"tanque": k((0.0, zero), (0.5, [-6, 0, 0]), (1.6, [30, 0, 10]), (3.0, [34, 0, 12])),
                 "root": k((0.0, zero), (1.6, [0, -6, 0]), (3.0, [0, -8, 0]), canal="position"),
                 "figura": k((0.0, zero), (1.0, [-10, 0, 0]), (3.0, [40, 0, 0]))},
    }[nome]
    return {"loop": True if laco else "hold_on_last_frame", "animation_length": dur, "bones": ossos}


COBRE, COBRE_2, VERDETE, VIDRO, PALIDO, OLHO = (158, 92, 58), (116, 68, 46), (74, 128, 104), (150, 190, 196), (196, 200, 208), (52, 56, 70)
MANGUEIRA = (130, 76, 50)
INTERIOR = [(46, 52, 58), (255, 128, 30), (150, 214, 250), (250, 226, 90), (186, 110, 240)]


def caixas(el):
    brilha = el > 0
    return [
        # pernas tortas
        ("leg_r", [-8, 0, -5], [4, 3, 7], COBRE_2), ("leg_r", [-7.5, 3, -2], [3, 9, 3], COBRE), ("leg_r", [-7, 11, 0], [3, 8, 3], VERDETE),
        ("leg_l", [4, 0, -1], [4, 3, 7], COBRE_2), ("leg_l", [4.5, 3, 1], [3, 9, 3], COBRE), ("leg_l", [4, 11, -1], [3, 8, 3], VERDETE),
        # o tanque: fundo, tampa, cantos, costas e vidro em dentes
        ("tanque", [-10, 19, -7], [20, 4, 14], COBRE), ("tanque", [-9, 42, -6], [18, 4, 12], VERDETE),
        ("tanque", [-10, 23, -7], [2, 19, 2], COBRE_2), ("tanque", [8, 23, -7], [2, 19, 2], COBRE_2),
        ("tanque", [-8, 23, 5], [16, 19, 2], INTERIOR[el], brilha),
        ("tanque", [-8, 23, -7], [4, 6, 1], VIDRO), ("tanque", [-3, 23, -7], [3, 3, 1], VIDRO), ("tanque", [2, 23, -7], [6, 5, 1], VIDRO),
        ("tanque", [-8, 36, -7], [3, 6, 1], VIDRO), ("tanque", [4, 39, -7], [4, 3, 1], VIDRO), ("tanque", [-7, 23, -5], [14, 3, 9], INTERIOR[el], brilha),
        # a figura
        ("figura", [-3, 26, -2], [6, 7, 4], PALIDO), ("figura", [-3.5, 32, -4], [7, 7, 6], PALIDO),
        ("figura", [-2.3, 35.5, -4.3], [1.5, 1.5, 0.3], OLHO), ("figura", [0.8, 35.5, -4.3], [1.5, 1.5, 0.3], OLHO), ("figura", [-1, 33, -4.3], [2, 1.5, 0.3], OLHO),
        # mangueiras arrastando atrás
        ("mangueiras", [-7, 1, 8], [2, 22, 2], MANGUEIRA), ("mangueiras", [5, 1, 9], [2, 22, 2], MANGUEIRA), ("mangueiras", [-1, 1, 11], [2, 20, 2], COBRE_2),
        ("mangueiras", [-8, 0, 8], [2, 2, 9], MANGUEIRA), ("mangueiras", [5, 0, 9], [2, 2, 11], MANGUEIRA),
        # rachaduras
        ("racha1", [-7, 30, -7.4], [1, 7, 0.3], (236, 250, 255), True), ("racha1", [-6, 33, -7.4], [3, 1, 0.3], (236, 250, 255), True),
        ("racha2", [6, 28, -7.4], [1, 9, 0.3], (236, 250, 255), True), ("racha2", [3, 31, -7.4], [3, 1, 0.3], (236, 250, 255), True),
    ]


PIVOS = {"root": [0, 0, 0], "leg_r": [-5.5, 19, 1], "leg_l": [5.5, 19, 1], "tanque": [0, 20, 0], "figura": [0, 28, 0],
         "mangueiras": [0, 22, 7], "racha1": [0, 32, -7], "racha2": [0, 32, -7]}
PAIS = {"tanque": "root", "leg_r": "root", "leg_l": "root", "figura": "tanque", "mangueiras": "tanque", "racha1": "tanque", "racha2": "tanque"}


def provisorio():
    """por cima do que o M.faz escreveu: uma textura por elemento e as rachaduras ligadas pela propriedade"""
    cinco = [caixas(el) for el in range(5)]
    uvs = M.empacota(cinco[0], 128)
    for el in range(5):
        M.pinta(cinco[el], uvs, 128, False, 41).save(RP / f"textures/entity/{NOME}_{el}.png")
        M.pinta(cinco[el], uvs, 128, True, 41).save(RP / f"textures/entity/{NOME}_{el}_glow.png")
    visivel = [{"*": True}, {"racha1": "query.property('fendas:racha') >= 1"}, {"racha2": "query.property('fendas:racha') >= 2"}]
    controladores = {}
    for camada, mat, fim in (("base", "default", ""), ("glow", "glow", "_glow")):
        controladores[f"controller.render.{NOME}_{camada}"] = {
            "arrays": {"textures": {"Array.el": [f"Texture.el{el}{fim}" for el in range(5)]}},
            "geometry": "Geometry.default", "materials": [{"*": f"Material.{mat}"}],
            "textures": ["Array.el[query.property('fendas:elemento')]"], "part_visibility": visivel}
    M.w(RP / "render_controllers" / f"{NOME}.rc.json", {"format_version": "1.10.0", "render_controllers": controladores})
    return {"textures": {f"el{el}{fim}": f"textures/entity/{NOME}_{el}{fim}" for el in range(5) for fim in ("", "_glow")}}


def material():
    """o Caco que Muda de Cor: material que só ele deixa"""
    M.w(BP / "items" / "caco_cambiante.json", {"format_version": "1.21.40", "minecraft:item": {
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
    M.w(atlas, d)


def main():
    M.clipe, M.pivos, M.PAIS = clipe, lambda altura: PIVOS, PAIS
    # sem comportamento do jogo: quem anda e golpeia é o script (boss/experimento.ts)
    M.faz(NOME, caixas(1), 46, CLIPES, {
        "minecraft:health": {"value": 100, "max": 100},
        "minecraft:knockback_resistance": {"value": 1.0},
        "minecraft:fire_immune": {},
        "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True},
        "minecraft:type_family": {"family": ["monster", "mob", "fendas_inimigo", "fendas_boss"]},
        "minecraft:boss": {"hud_range": 48, "should_darken_sky": False},
    }, 41, 1.4)
    arq = BP / "entities" / f"{NOME}.json"
    d = json.loads(arq.read_text())
    d["minecraft:entity"]["description"]["properties"].update({
        "fendas:elemento": {"type": "int", "range": [0, 4], "default": 0, "client_sync": True},
        "fendas:racha": {"type": "int", "range": [0, 2], "default": 0, "client_sync": True}})
    M.w(arq, d)
    arq = RP / "entity" / f"{NOME}.entity.json"
    d = json.loads(arq.read_text())
    desc = d["minecraft:client_entity"]["description"]
    if not MODELO.exists():
        desc["textures"] = provisorio()["textures"]
    if importlib.util.find_spec("experimento_rp"):
        import experimento_rp
        desc.update(experimento_rp.gera_rp(RP, NOME))
    M.w(arq, d)
    material()
    print("experimento: entidade, material" + ("" if MODELO.exists() else " e visual provisório"))


if __name__ == "__main__":
    main()
