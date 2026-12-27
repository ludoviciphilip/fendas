#!/usr/bin/python3
"""As Três Irmãs (chefes do coven): entidades, a Brasa das Três e um visual PROVISÓRIO em caixas.

Roda no build.sh ANTES do bb_import, como o gen_magos: quando existir art/blockbench/<nome>.bbmodel com o <nome>.json ao
lado, o bb_import grava por cima geometria, clipes e texturas, e nada aqui precisa mudar.

Contrato do modelo (nome = irma_hag, irma_hag_brejo, irma_triste ou irma_majestosa; entidade fendas:<nome>):
  Alturas 44, 46 (curvada), 36 e 38 px (sem a galhada); pés em y = 0, frente para -z.
  fendas:estado -> clipe: 0 idle, 1 anda, 2 observa (laço), 3 golpe1 (1,0 s, impacto em 0,6), 4 golpe2 (1,2 s, 0,8),
  5 magia (laço), 6 solta (0,6 s, 0,25), 7 area (1,6 s, 1,1), 8 passo (0,6 s), 9 cansada (laço), 10 luto (2,0 s),
  11 cai (1,8 s).
"""
import importlib.util
import json

from PIL import Image

import gen_magos as M

BP, RP = M.BP, M.RP
CLIPES = {"idle": (4.0, True), "anda": (1.0, True), "observa": (4.0, True), "golpe1": (1.0, False), "golpe2": (1.2, False),
          "magia": (1.0, True), "solta": (0.6, False), "area": (1.6, False), "passo": (0.6, False), "cansada": (2.0, True),
          "luto": (2.0, False), "cai": (1.8, False)}


def clipe(nome, dur, laco):
    """poses simples com o impacto no tempo do contrato, para a luta já se ler"""
    r = lambda x, z=0: {"rotation": [x, 0, z]}
    k = lambda **t: {"rotation": {tempo.replace("t", "").replace("_", "."): v for tempo, v in t.items()}}
    s = "math.sin(query.anim_time * 90)"
    passo = "math.sin(query.anim_time * 360) * 28"
    ossos = {
        "idle": {"body": r(f"{s} * 1.5"), "lanterna": {"position": [0, f"{s} * 1.2", 0]}},
        "anda": {"leg_r": r(passo), "leg_l": r(f"-({passo})"), "arm_l": r(f"-({passo}) * 0.5"), "body": r(6)},
        "observa": {"head": r("math.sin(query.anim_time * 90) * 6"), "arm_r": r(-25), "arm_l": r(-25)},
        "golpe1": {"arm_r": k(t0_0=[0, 0, 0], t0_45=[-160, 0, 35], t0_6=[-55, 0, -30], t1_0=[0, 0, 0]),
                   "body": k(t0_0=[0, 0, 0], t0_45=[-10, 30, 0], t0_6=[20, -30, 0], t1_0=[0, 0, 0])},
        "golpe2": {"arm_r": k(t0_0=[0, 0, 0], t0_6=[-175, 0, 0], t0_8=[-30, 0, 0], t1_2=[0, 0, 0]),
                   "arm_l": k(t0_0=[0, 0, 0], t0_6=[-175, 0, 0], t0_8=[-30, 0, 0], t1_2=[0, 0, 0]),
                   "body": k(t0_0=[0, 0, 0], t0_6=[-18, 0, 0], t0_8=[32, 0, 0], t1_2=[0, 0, 0])},
        "magia": {"arm_r": r("-130 + math.sin(query.anim_time * 720) * 5"), "arm_l": r(-80), "head": r(-10)},
        "solta": {"arm_r": k(t0_0=[-130, 0, 0], t0_25=[-55, 0, 0], t0_6=[0, 0, 0]), "body": k(t0_0=[-10, 0, 0], t0_25=[20, 0, 0], t0_6=[0, 0, 0])},
        "area": {"arm_r": k(t0_0=[0, 0, 0], t0_9=[-170, 0, 25], t1_1=[-35, 0, 10], t1_6=[0, 0, 0]),
                 "arm_l": k(t0_0=[0, 0, 0], t0_9=[-170, 0, -25], t1_1=[-35, 0, -10], t1_6=[0, 0, 0]),
                 "body": k(t0_0=[0, 0, 0], t0_9=[-20, 0, 0], t1_1=[35, 0, 0], t1_6=[0, 0, 0])},
        "passo": {"body": k(t0_0=[0, 0, 0], t0_15=[28, 0, 0], t0_6=[0, 0, 0])},
        "cansada": {"body": r("28 + math.sin(query.anim_time * 180) * 5"), "head": r(22), "arm_l": r(15, -10), "arm_r": r(15, 10)},
        "luto": {"body": k(t0_0=[0, 0, 0], t0_6=[25, 0, 0], t1_6=[-12, 0, 0], t2_0=[0, 0, 0]),
                 "head": k(t0_0=[0, 0, 0], t0_6=[35, 0, 0], t1_6=[-30, 0, 0], t2_0=[0, 0, 0])},
        "cai": {"root": k(t0_0=[0, 0, 0], t0_6=[8, 0, 0], t1_6=[-86, 0, 0], t1_8=[-90, 0, 0])},
    }[nome]
    return {"loop": True if laco else "hold_on_last_frame", "animation_length": dur, "bones": ossos}


PELE, BOTA, MADEIRA = (190, 160, 130), (60, 46, 36), (96, 72, 46)


def corpo(roupa, barra, manga, altura, pele=PELE, braco=9):
    """pernas, tronco e braços; altura = topo do tronco, braco = comprimento da manga"""
    ombro = altura - 1
    return [
        ("leg_r", [-3.5, 0, -1.5], [3, 3, 3], BOTA), ("leg_r", [-3.5, 3, -1.5], [3, 10, 3], barra),
        ("leg_l", [0.5, 0, -1.5], [3, 3, 3], BOTA), ("leg_l", [0.5, 3, -1.5], [3, 10, 3], barra),
        ("body", [-4.5, 4, -2.5], [9, 10, 5], barra), ("body", [-4, 14, -2], [8, altura - 14, 4], roupa),
        ("body", [-5.5, altura - 4, -2.5], [11, 4, 5], barra),
        ("arm_r", [-6.5, ombro - braco, -1.5], [2.5, braco, 3], manga), ("arm_r", [-6.3, ombro - braco - 4, -1.2], [2.2, 4, 2.4], pele),
        ("arm_l", [4, ombro - braco, -1.5], [2.5, braco, 3], manga), ("arm_l", [4.2, ombro - braco - 4, -1.2], [2.2, 4, 2.4], pele),
    ]


def rosto(y, cor, brilha=False):
    return [("head", [-2.3, y, -3.7], [1.4, 1, 0.3], cor, brilha), ("head", [0.9, y, -3.7], [1.4, 1, 0.3], cor, brilha)]


XALE, SAIA, CABELO, GALHO = (106, 74, 58), (74, 66, 52), (196, 190, 178), (86, 62, 40)
HAG = corpo(XALE, SAIA, XALE, 37, braco=19) + rosto(40, (40, 30, 20)) + [
    ("head", [-3.5, 37, -3.5], [7, 7, 7], PELE), ("head", [-4, 42, -4], [8, 2, 8], CABELO), ("head", [-4, 38, 1], [8, 5, 3], CABELO),
    ("body", [-7, 33, -3], [14, 3, 6], XALE), ("body", [-8, 36, -1], [1, 6, 1], GALHO), ("body", [7, 36, -1], [1, 6, 1], GALHO),
    ("body", [-9, 40, -1], [2, 1, 1], GALHO), ("body", [7, 40, -1], [2, 1, 1], GALHO),
]
CASCA, MUSGO, VIDRO = (78, 60, 40), (84, 108, 48), (120, 200, 150)
BRUTA = corpo(CASCA, MUSGO, CASCA, 37, (104, 128, 70), 17) + rosto(40.5, (240, 210, 80), True) + [
    ("head", [-4, 38, -4], [8, 8, 7], (104, 128, 70)), ("head", [-4.5, 44, -3.5], [9, 2, 7], MUSGO),
    ("body", [-7.5, 29, -3], [15, 9, 8], CASCA), ("body", [-6, 34, 4], [12, 8, 3], MUSGO),
    ("body", [-6, 12, -4], [2.5, 4, 2], VIDRO, True), ("body", [-2, 11, -4], [2.5, 4, 2], VIDRO, True), ("body", [3.5, 12, -4], [2.5, 4, 2], VIDRO, True),
]
VEU, VESTIDO, LIRIO, LUZ, PALIDA = (90, 104, 140), (58, 66, 96), (232, 236, 244), (176, 214, 255), (198, 196, 206)
TRISTE = corpo(VESTIDO, VEU, VESTIDO, 29, PALIDA) + rosto(31.5, (60, 70, 110)) + [
    ("head", [-3.5, 29, -3.5], [7, 7, 7], PALIDA), ("head", [-4.5, 34, -4], [9, 2, 9], VEU), ("head", [-4.5, 24, 1.5], [9, 10, 3], VEU),
    ("head", [-4.5, 35, -4], [3, 2, 1], LIRIO), ("head", [2, 35, -4], [2, 2, 1], LIRIO), ("body", [-1.5, 20, -3], [3, 3, 1], LIRIO),
    ("lanterna", [-1.5, 17, -7], [3, 4, 3], LUZ, True), ("lanterna", [-2, 21, -7.5], [4, 1, 4], MADEIRA), ("lanterna", [-2, 16, -7.5], [4, 1, 4], MADEIRA),
]
MANTO, ROUPA, CHAMA, CHIFRE = (30, 74, 52), (52, 108, 76), (110, 255, 150), (148, 122, 84)
MAJ = corpo(ROUPA, MANTO, ROUPA, 31, PALIDA) + rosto(33.5, CHAMA, True) + [
    ("head", [-3.5, 31, -3.5], [7, 7, 7], PALIDA), ("head", [-4, 37, -3.8], [8, 1.5, 8], CHIFRE),
    ("head", [-6, 38, -1], [1, 6, 1], CHIFRE), ("head", [5, 38, -1], [1, 6, 1], CHIFRE), ("head", [-8, 42, -1], [2, 1, 1], CHIFRE), ("head", [6, 42, -1], [2, 1, 1], CHIFRE),
    ("head", [-1, 39, -2], [2, 3, 2], CHAMA, True), ("body", [-6, 1, 2.5], [12, 29, 1], MANTO), ("body", [-7, 0, 3], [14, 3, 4], MANTO),
]


def brasa():
    """a Brasa das Três: material que só elas deixam; serve de oferenda no fogo do coven"""
    M.w(BP / "items" / "brasa_das_irmas.json", {"format_version": "1.21.40", "minecraft:item": {
        "description": {"identifier": "fendas:brasa_das_irmas", "menu_category": {"category": "items"}},
        "components": {"minecraft:icon": "fendas:brasa_das_irmas", "minecraft:display_name": {"value": "§aBrasa das Três"},
                       "minecraft:max_stack_size": 16, "minecraft:glint": True}}})
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    linhas = ["................", ".......g........", "......gg........", "......gGg.......", ".....gGGg..g....", "..g..gGWGg.g....",
              "..gg.gGWGggg....", "..gGggGWWGGg....", "..gGGGWWWWGGg...", "...gGGWWWWGGg...", "...gGGGWWGGGg...", "....gGGGGGGg....",
              "..ppsgggggsspp..", "..pPPsssssPPPp..", "...ppppppppppp..", "................"]
    cores = {"g": (30, 130, 66), "G": (80, 214, 110), "W": (214, 255, 200), "p": (58, 54, 62), "P": (104, 98, 110), "s": (36, 34, 40)}
    for y, linha in enumerate(linhas):
        for x, c in enumerate(linha):
            if c in cores:
                im.putpixel((x, y), (*cores[c], 255))
    (RP / "textures/items").mkdir(parents=True, exist_ok=True)
    im.save(RP / "textures/items/brasa_das_irmas.png")
    atlas = RP / "textures/item_texture.json"
    d = json.loads(atlas.read_text()) if atlas.exists() else {"resource_pack_name": "fendas", "texture_name": "atlas.items", "texture_data": {}}
    d["texture_data"]["fendas:brasa_das_irmas"] = {"textures": "textures/items/brasa_das_irmas"}
    M.w(atlas, d)


def rp_das_irmas(nome):
    """materiais e render controllers de scripts/irmas_rp.py (o véu translúcido da Triste), por cima dos do provisório"""
    if not importlib.util.find_spec("irmas_rp"):
        return
    import irmas_rp
    arq = RP / "entity" / f"{nome}.entity.json"
    d = json.loads(arq.read_text())
    d["minecraft:client_entity"]["description"].update(irmas_rp.gera_rp(RP, nome))
    M.w(arq, d)


def main():
    M.clipe = clipe
    for semente, (nome, caixas, altura, largura) in enumerate((("irma_hag", HAG, 37, .8), ("irma_hag_brejo", BRUTA, 37, 1.2),
                                                              ("irma_triste", TRISTE, 29, .7), ("irma_majestosa", MAJ, 31, .8)), 31):
        # sem comportamento do jogo: quem anda e golpeia é o script (boss/irmas.ts)
        M.faz(nome, caixas, altura, CLIPES, {
            "minecraft:health": {"value": 100, "max": 100},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:fire_immune": {},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True},
            "minecraft:type_family": {"family": ["monster", "mob", "fendas_inimigo", "fendas_boss", "fendas_irma"]},
            "minecraft:boss": {"hud_range": 40, "should_darken_sky": False},
        }, semente, largura)
        rp_das_irmas(nome)
    brasa()
    print("irmãs: 4 entidades (visual provisório) e a brasa")


if __name__ == "__main__":
    main()
