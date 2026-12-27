#!/usr/bin/python3
"""O Reitor (chefe da ala em ruínas da Academia): entidade, vela diante do trono, material que ele deixa e um visual
PROVISÓRIO em caixas.

Roda no build.sh ANTES do bb_import: quando existir art/blockbench/reitor.bbmodel com o reitor.json ao lado, o bb_import
grava por cima geometria, clipes e texturas. O que o bb_import não sabe fazer (materiais e render controllers) é do
modelo: scripts/reitor_rp.py (gera_rp(RP)); com o modelo e esse arquivo, o provisório cede inteiro.

Contrato (entidade fendas:reitor): 62 px de altura, frente para -z.
  fendas:estado -> 0 idle, 1 anda, 2 acorda, 3 golpe1, 4 golpe2, 5 aponta, 6 solta, 7 area, 8 canaliza, 9 canta,
                   10 mergulha, 11 cansado, 12 corre, 13 muda, 14 morre
  fendas:fase   -> 1 a 3
  fendas:velas  -> 0 a 8, quantas acesas
"""
import json
from pathlib import Path

from PIL import Image

from gen_magos import BP, RP, empacota, pinta, w

try:
    import reitor_rp
except ImportError:
    reitor_rp = None

NOME = "reitor"
# nome: (duração, laço), na ordem de fendas:estado
CLIPES = {"idle": (4.0, True), "anda": (2.0, True), "acorda": (2.6, False), "golpe1": (1.0, False), "golpe2": (1.4, False),
          "aponta": (1.2, False), "solta": (0.7, False), "area": (1.8, False), "canaliza": (2.0, True), "canta": (2.0, True),
          "mergulha": (1.6, False), "cansado": (2.0, True), "corre": (0.6, True), "muda": (2.0, False), "morre": (3.5, False)}

PEDRA, PEDRA_2, MANTO, OURO, PELE, SOMBRA = (92, 92, 100), (64, 64, 72), (34, 38, 58), (150, 124, 62), (128, 112, 104), (14, 10, 22)
CERA, PAVIO, FOGO, AZUL, VIOLETA = (232, 220, 176), (50, 40, 36), (255, 168, 40), (130, 230, 255), (190, 90, 255)

# onde cada vela fica: (x, y da base, z, altura): coroa primeiro, ombros depois
VELAS = [(-1, 52, -1, 8), (-4, 52, -3, 5), (2, 52, -3, 5), (-4, 52, 2, 6), (2, 52, 2, 6), (-10, 40, -2, 5), (8, 40, -2, 5), (-8, 40, 1, 7)]

CAIXAS = [
    # raízes
    ("raiz_e", [-15, 0, -4], [3, 9, 3], SOMBRA), ("raiz_e", [-11, 6, -2], [8, 4, 4], SOMBRA), ("raiz_e", [-14, 0, 6], [3, 8, 3], SOMBRA),
    ("raiz_d", [12, 0, -4], [3, 9, 3], SOMBRA), ("raiz_d", [3, 6, -2], [8, 4, 4], SOMBRA), ("raiz_d", [11, 0, 6], [3, 8, 3], SOMBRA),
    ("raiz_f", [-3, 0, -12], [3, 3, 9], SOMBRA), ("raiz_f", [-2, 3, -5], [4, 7, 4], SOMBRA),
    # trono
    ("trono", [-14, 10, -10], [28, 4, 20], PEDRA_2), ("trono", [-12, 14, -8], [24, 10, 16], PEDRA), ("trono", [-13, 14, 6], [26, 46, 4], PEDRA_2),
    ("trono", [-16, 14, 5], [4, 50, 5], PEDRA), ("trono", [12, 14, 5], [4, 50, 5], PEDRA), ("trono", [-9, 60, 6], [18, 3, 3], PEDRA),
    ("trono", [-13, 24, -8], [4, 7, 14], PEDRA), ("trono", [9, 24, -8], [4, 7, 14], PEDRA),
    # o velho sentado
    ("corpo", [-6, 24, -2], [12, 16, 8], MANTO), ("corpo", [-6, 24, -9], [12, 4, 7], MANTO), ("corpo", [-6, 14, -10], [12, 11, 3], MANTO),
    ("corpo", [-2, 14, -10.4], [4, 24, 1], OURO), ("corpo", [-9, 37, -3], [18, 3, 9], OURO),
    ("cabeca", [-4, 40, -4], [8, 12, 8], PELE), ("cabeca", [-1, 43, -5], [2, 3, 1], PELE),
    ("olhos_fechados", [-3, 46, -4.3], [2, 1, 0.3], PAVIO), ("olhos_fechados", [1, 46, -4.3], [2, 1, 0.3], PAVIO),
    ("olhos_azuis", [-3, 46, -4.4], [2, 1, 0.3], AZUL, True), ("olhos_azuis", [1, 46, -4.4], [2, 1, 0.3], AZUL, True),
    ("olhos_violeta", [-3, 46, -4.4], [2, 1, 0.3], VIOLETA, True), ("olhos_violeta", [1, 46, -4.4], [2, 1, 0.3], VIOLETA, True),
    ("braco_d", [-12, 29, -8], [5, 4, 10], MANTO), ("braco_d", [-12, 31, -11], [4, 3, 3], PELE),
    ("braco_e", [7, 29, -8], [5, 4, 10], MANTO), ("braco_e", [8, 31, -11], [4, 3, 3], PELE),
]
for i, (x, y, z, h) in enumerate(VELAS, 1):
    CAIXAS += [(f"toco{i}", [x, y, z], [2, h, 2], CERA), (f"vela{i}", [x + .5, y + h, z + .5], [1, 3, 1], FOGO, True)]

PIVOS = {"root": [0, 0, 0], "trono": [0, 14, 0], "corpo": [0, 24, 2], "cabeca": [0, 40, 0], "braco_d": [-9, 33, 1],
         "braco_e": [9, 33, 1], "raiz_d": [6, 10, 0], "raiz_e": [-6, 10, 0], "raiz_f": [0, 10, -3]}
PAIS = {"trono": "root", "corpo": "trono", "cabeca": "corpo", "braco_d": "corpo", "braco_e": "corpo", "raiz_d": "root",
        "raiz_e": "root", "raiz_f": "root"}
# o que mora na cabeça e nos ombros
for _n in ["olhos_fechados", "olhos_azuis", "olhos_violeta"] + [f"{a}{i}" for i in range(1, 9) for a in ("toco", "vela")]:
    num = int(_n[-1]) if _n[-1].isdigit() else 1
    PIVOS[_n] = [0, 40, 0]
    PAIS[_n] = "corpo" if num > 5 and _n[-1].isdigit() else "cabeca"


def clipe(c, dur, laco):
    """poses simples, só para o gesto se ler enquanto o modelo não chega (o braço direito dele fica em -x)"""
    rot = lambda x, y=0, z=0: {"rotation": [x, y, z]}
    k = lambda canal, quadros: {canal: {f"{t}": v for t, v in quadros}}
    s = "math.sin(query.anim_time * 90)"
    r = "math.sin(query.anim_time * 180)"
    ossos = {
        "idle": {"corpo": rot(f"{s} * 1.2"), "raiz_d": rot(0, f"{s} * 4"), "raiz_e": rot(0, f"-{s} * 4")},
        "anda": {"root": {"position": [0, f"math.abs({r}) * 1.2", 0]}, "raiz_d": rot(f"{r} * 16"), "raiz_e": rot(f"-{r} * 16")},
        "acorda": {"cabeca": k("rotation", [(0.0, [18, 0, 0]), (1.6, [18, 0, 0]), (2.6, [0, 0, 0])]), "root": k("position", [(0.0, [0, -8, 0]), (1.4, [0, -8, 0]), (2.6, [0, 0, 0])])},
        "golpe1": {"raiz_d": k("rotation", [(0.0, [0, 0, 0]), (0.45, [-40, -70, 0]), (0.6, [-10, 80, 0]), (1.0, [0, 0, 0])]), "corpo": k("rotation", [(0.0, [0, 0, 0]), (0.45, [-6, -10, 0]), (0.6, [6, 12, 0]), (1.0, [0, 0, 0])])},
        "golpe2": {"root": k("rotation", [(0.0, [0, 0, 0]), (0.65, [-22, 0, 0]), (0.9, [10, 0, 0]), (1.4, [0, 0, 0])]), "raiz_f": k("rotation", [(0.0, [0, 0, 0]), (0.65, [-50, 0, 0]), (0.9, [10, 0, 0]), (1.4, [0, 0, 0])])},
        "aponta": {"braco_d": k("rotation", [(0.0, [0, 0, 0]), (0.5, [-55, 0, 0])]), "cabeca": k("rotation", [(0.0, [0, 0, 0]), (0.5, [8, 0, 0])])},
        "solta": {"braco_d": k("rotation", [(0.0, [-20, 0, 0]), (0.18, [-85, 0, 30]), (0.3, [-50, 0, -10]), (0.7, [0, 0, 0])])},
        "area": {"braco_d": k("rotation", [(0.0, [0, 0, 0]), (0.9, [-110, 0, 25]), (1.2, [-10, 0, 0]), (1.8, [0, 0, 0])]), "braco_e": k("rotation", [(0.0, [0, 0, 0]), (0.9, [-110, 0, -25]), (1.2, [-10, 0, 0]), (1.8, [0, 0, 0])])},
        "canaliza": {"braco_d": rot(f"-45 + {r} * 3", 0, 25), "braco_e": rot(f"-45 + {r} * 3", 0, -25)},
        "canta": {"cabeca": rot(f"-14 + {r} * 4"), "braco_d": rot(-25, 0, 18), "braco_e": rot(-25, 0, -18)},
        "mergulha": {"raiz_d": k("position", [(0.0, [0, 0, 0]), (0.6, [0, -9, 0]), (1.0, [0, -9, 0]), (1.2, [0, 3, 0]), (1.6, [0, 0, 0])]), "raiz_e": k("position", [(0.0, [0, 0, 0]), (0.6, [0, -9, 0]), (1.0, [0, -9, 0]), (1.2, [0, 3, 0]), (1.6, [0, 0, 0])])},
        "cansado": {"root": rot(f"14 + {r} * 1.5", 0, 6), "cabeca": rot(22), "braco_d": rot(15, 0, -12)},
        "corre": {"root": {"rotation": [10, 0, 0], "position": [0, "math.abs(math.sin(query.anim_time * 600)) * 2", 0]}, "raiz_d": rot("math.sin(query.anim_time * 600) * 34"), "raiz_e": rot("-math.sin(query.anim_time * 600) * 34")},
        "muda": {"root": k("position", [(0.0, [0, 0, 0]), (1.0, [0, 5, 0]), (2.0, [0, 0, 0])]), "cabeca": k("rotation", [(0.0, [0, 0, 0]), (0.8, [-20, 0, 0]), (2.0, [0, 0, 0])])},
        "morre": {"root": k("rotation", [(0.0, [0, 0, 0]), (2.0, [18, 0, 10]), (3.5, [24, 0, 12])]), "cabeca": k("rotation", [(0.0, [0, 0, 0]), (1.6, [30, 0, 0])]), "raiz_d": k("scale", [(0.0, [1, 1, 1]), (3.0, [0.2, 0.3, 0.2])]), "raiz_e": k("scale", [(0.0, [1, 1, 1]), (3.0, [0.2, 0.3, 0.2])])},
    }[c]
    return {"loop": True if laco else "hold_on_last_frame", "animation_length": dur, "bones": ossos}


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
    nomes = list(CLIPES)
    w(RP / "animation_controllers" / f"{NOME}.ac.json", {"format_version": "1.10.0", "animation_controllers": {ac: {
        "initial_state": nomes[0],
        "states": {c: {"animations": [c], "blend_transition": .1, "transitions": [
            {outro: f"query.property('fendas:estado') == {i}"} for i, outro in enumerate(nomes) if outro != c]} for c in nomes}}}})
    descricao = {
        "identifier": ident,
        "geometry": {"default": f"geometry.fendas.{NOME}"},
        "animations": {**{c: f"animation.fendas.{NOME}.{c}" for c in nomes}, "estado": ac},
        "scripts": {"animate": ["estado"]},
    }
    modelo = (Path(__file__).resolve().parents[2] / "art/blockbench" / f"{NOME}.bbmodel").exists()
    if reitor_rp:
        descricao.update(reitor_rp.gera_rp(RP))
    else:
        rc = f"controller.render.{NOME}"
        controle = {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}
        if not modelo:  # as velas e os olhos do provisório seguem as propriedades
            controle["part_visibility"] = [{"*": True}] + [{f"vela{i}": f"query.property('fendas:velas') >= {i}"} for i in range(1, 9)] + [
                {"olhos_fechados": "query.property('fendas:fase') == 1"}, {"olhos_azuis": "query.property('fendas:fase') == 2"},
                {"olhos_violeta": "query.property('fendas:fase') == 3"}]
        w(RP / "render_controllers" / f"{NOME}.rc.json", {"format_version": "1.8.0", "render_controllers": {rc: controle}})
        descricao.update({"materials": {"default": "entity_alphatest"}, "textures": {"default": f"textures/entity/{NOME}"}, "render_controllers": [rc]})
    w(RP / "entity" / f"{NOME}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": descricao}})
    uvs, geo = geometria(f"geometry.fendas.{NOME}", CAIXAS, PIVOS, PAIS, 256, 4, 5)
    w(RP / "models/entity" / f"{NOME}.geo.json", geo)
    w(RP / "animations" / f"{NOME}.animation.json", {"format_version": "1.8.0", "animations": {
        f"animation.fendas.{NOME}.{c}": clipe(c, *v) for c, v in CLIPES.items()}})
    imagens(NOME, CAIXAS, uvs, 256, 44)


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
    imagens(nome, caixas, uvs, 64, 45)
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
    print("reitor: entidade, vela, material e visual provisório")


if __name__ == "__main__":
    main()
