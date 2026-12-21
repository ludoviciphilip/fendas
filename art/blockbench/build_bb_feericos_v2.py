#!/usr/bin/env python3
"""build_bb_feericos_v2.py -- ferramenta local (NAO roda no build.sh, NAO
escreve em addon/RP|BP) que reconstroi os 6 papeis de Feerico a partir dos
builders existentes em addon/scripts/art_npcs.py (build_feerico_r0..r5),
adicionando uma segunda camada de detalhe ("boss depth pass v2": maos,
botas, volume de cabelo, broche-joia unico por papel, friso de sobrancelha
3D, camadas externas extras) para sair da faixa 30-43 cubos (conversao fraca
do gerador) e entrar em 50-75 cubos por papel, no padrao aprovado dos
bosses (rei_sitiado, zefira) e dos mini-chefes/bestiario Blockbench
(build_bb_bosses.py / build_bb_arquipelago_comuns.py).

Reusa os MESMOS pintores/empacotador de art_npcs.py (Tex/cube/bone,
noisy/leaf_pattern/wing_membrane/crystal_core/face_full/...) para herdar a
paleta e o contrato de bones (root/body/head/neck/rightArm/leftArm/
rightLeg/leftLeg) exigido pelas animacoes compartilhadas de npc.animation.json
e pelo render controller (nao mudar esses nomes). A textura final e' colada
num canvas QUADRADO (lado = proxima potencia de 2 >= max(w,h) da folha
original, limitado a 256) com a sobra transparente (fora da UV de qualquer
cubo, nunca visivel) em vez da tira alta nao-quadrada do Tex puro.
"""
import importlib.util
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ADDON_SCRIPTS = HERE.parent.parent / "addon" / "scripts"
sys.path.insert(0, str(ADDON_SCRIPTS))
sys.path.insert(0, str(HERE))

import bbgen  # noqa: E402
from build_bb_npcs import npc_bones_to_bbmodel  # noqa: E402


def _load(modname, filename):
    spec = importlib.util.spec_from_file_location(modname, ADDON_SCRIPTS / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


art_npcs = _load("art_npcs_bbfeerico_v2", "art_npcs.py")

cube = art_npcs.cube
bone = art_npcs.bone
noisy = art_npcs.noisy
combine = art_npcs.combine
crystal_core = art_npcs.crystal_core
wing_membrane = art_npcs.wing_membrane
leaf_pattern = art_npcs.leaf_pattern
petal_hair = art_npcs.petal_hair
buckle = art_npcs.buckle
_darken = art_npcs._darken
_lighten = art_npcs._lighten

OUT_DIR = HERE / "npc"
TEX_DIR = HERE / "textures"
PREV_DIR = HERE / "previews"
OUT_DIR.mkdir(parents=True, exist_ok=True)
TEX_DIR.mkdir(parents=True, exist_ok=True)
PREV_DIR.mkdir(parents=True, exist_ok=True)

# cor-joia UNICA por papel (nunca repetida entre os 6 -- regra do concept doc)
GEM_COLORS = {
    "feerico_r0": (140, 224, 240),   # orvalho ciano (ja' usado na coroa/pouch)
    "feerico_r1": (170, 236, 150),   # verde-musgo brilhante, distinto do ciano da gota do cajado
    "feerico_r2": (230, 200, 60),    # ambar das linhas de dividas
    "feerico_r3": (168, 224, 232),   # gota de orvalho azul-clara
    "feerico_r4": (150, 220, 140),   # verde-esporo
    "feerico_r5": (40, 36, 30),      # quase-preto (unico acento escuro do grupo, de proposito)
}


def hand_boot_cubes(tex, info, skin, boot_c):
    """Maos (pele) na ponta das mangas + botas na base das pernas -- checklist
    'sleeves with cuffs and hands' / silhueta fechada embaixo."""
    hand_r = cube(tex, (-info["bw"] / 2 - info["aw"] * 0.75, info["arm_y0"] - 0.05, -info["az"] * 0.4),
                  (info["aw"] * 0.7, 1.0, info["az"] * 0.8), {"*": noisy(skin, var=6, ao=False)})
    hand_l = cube(tex, (info["bw"] / 2 + info["aw"] * 0.05, info["arm_y0"] - 0.05, -info["az"] * 0.4),
                  (info["aw"] * 0.7, 1.0, info["az"] * 0.8), {"*": noisy(skin, var=6, ao=False)})
    boot_r = cube(tex, (-info["gap"] / 2 - info["lw"], 0, -info["lz"] / 2 - 0.05),
                  (info["lw"], 1.1, info["lz"] + 0.1), {"*": noisy(boot_c, var=6, ao=False)})
    boot_l = cube(tex, (info["gap"] / 2, 0, -info["lz"] / 2 - 0.05),
                  (info["lw"], 1.1, info["lz"] + 0.1), {"*": noisy(boot_c, var=6, ao=False)})
    return hand_r, hand_l, boot_r, boot_l


def brow_nose_cubes(tex, info, skin_dark):
    brow = cube(tex, (-info["hw"] * 0.34, info["head_y1"] - info["hh"] * 0.42, -info["hz"] / 2 - 0.08),
                (info["hw"] * 0.68, info["hh"] * 0.1, 0.22), {"*": noisy(skin_dark, var=4, ao=False)}, inflate=0.04)
    nose = cube(tex, (-info["hw"] * 0.08, info["head_y1"] - info["hh"] * 0.5, -info["hz"] / 2 - 0.1),
                (info["hw"] * 0.16, info["hh"] * 0.12, 0.14), {"*": noisy(skin_dark, var=4, ao=False)})
    return brow, nose


def gem_brooch(tex, info, color):
    return cube(tex, (-0.6, info["body_y1"] - info["bh"] * 0.3, -info["bz"] / 2 - 0.16),
                (1.2, 1.2, 0.3), {"*": crystal_core(color, glow_alpha=200)})


def hair_wisps(tex, info, hair_c):
    wisp_r = cube(tex, (-info["hw"] / 2 - 0.3, info["head_y0"] + info["hh"] * 0.55, -info["hz"] * 0.3),
                  (0.7, 1.6, info["hz"] * 0.5), {"*": noisy(hair_c, var=6, ao=False)}, rotation=(0, 0, -14))
    wisp_l = cube(tex, (info["hw"] / 2 - 0.4, info["head_y0"] + info["hh"] * 0.55, -info["hz"] * 0.3),
                  (0.7, 1.6, info["hz"] * 0.5), {"*": noisy(hair_c, var=6, ao=False)}, rotation=(0, 0, 14))
    return wisp_r, wisp_l


def apply_boss_depth_v2(tex, bones, info, skin, hair_c, boot_c, gem_color, skin_dark=None):
    """Camada universal v2: maos, botas, sobrancelha/nariz 3D, broche-joia
    unico, franjas de cabelo extras -- +11 cubos em todos os 6 papeis."""
    skin_dark = skin_dark or _darken(skin, 0.75)
    hand_r, hand_l, boot_r, boot_l = hand_boot_cubes(tex, info, skin, boot_c)
    bones.append(bone("handR", "rightArm", (0, 0, 0), cubes=[hand_r]))
    bones.append(bone("handL", "leftArm", (0, 0, 0), cubes=[hand_l]))
    bones.append(bone("bootR", "rightLeg", (0, 0, 0), cubes=[boot_r]))
    bones.append(bone("bootL", "leftLeg", (0, 0, 0), cubes=[boot_l]))
    brow, nose = brow_nose_cubes(tex, info, skin_dark)
    bones.append(bone("browRidge3d", "head", (0, 0, 0), cubes=[brow, nose]))
    bones.append(bone("gemBrooch", "body", (0, 0, 0), cubes=[gem_brooch(tex, info, gem_color)]))
    wisp_r, wisp_l = hair_wisps(tex, info, hair_c)
    bones.append(bone("hairWisps", "head", (0, 0, 0), cubes=[wisp_r, wisp_l]))
    bead_a = cube(tex, (-1.4, info["body_y1"] - 0.25, -info["bz"] / 2 - 0.1), (0.5, 0.5, 0.2),
                  {"*": noisy(_lighten(gem_color, 10), var=4, ao=False)})
    bead_b = cube(tex, (0.9, info["body_y1"] - 0.25, -info["bz"] / 2 - 0.1), (0.5, 0.5, 0.2),
                  {"*": noisy(_lighten(gem_color, 10), var=4, ao=False)})
    bones.append(bone("collarBeads", "body", (0, 0, 0), cubes=[bead_a, bead_b]))
    cuff_jewel = cube(tex, (-info["bw"] / 2 - info["aw"] * 0.4, info["arm_y0"] + 0.9, -info["az"] * 0.3),
                       (0.6, 0.6, 0.6), {"*": crystal_core(gem_color, glow_alpha=160)})
    bones.append(bone("cuffJewel", "rightArm", (0, 0, 0), cubes=[cuff_jewel]))


# ----------------------------------------------------------------------------
# papel a papel: builder base + extras unicos v2
# ----------------------------------------------------------------------------

def build_r0_v2():
    tex, bones, info, name = art_npcs.build_feerico_r0()
    apply_boss_depth_v2(tex, bones, info, skin=(182, 148, 206), hair_c=(235, 205, 225),
                         boot_c=(92, 140, 90), gem_color=GEM_COLORS["feerico_r0"])
    # terceira camada de asa (ponta pequena, mais translucida/atrasada) -- so' r0
    # tem a silhueta "dobra a largura do corpo" do concept, reforca leitura.
    base = (235, 250, 250)
    tip_r = cube(tex, (-6, info["body_y1"] - 6, -0.15), (4.5, 0.25, 2.6), {"*": wing_membrane(base)},
                 pivot=(-0.5, info["body_y1"] - 6, 0), rotation=(0, 0, 34))
    tip_l = cube(tex, (0.5, info["body_y1"] - 6, -0.15), (4.5, 0.25, 2.6), {"*": wing_membrane(base)},
                 pivot=(0.5, info["body_y1"] - 6, 0), rotation=(0, 0, -34))
    bones.append(bone("wingTips", "wings", (0, 0, 0), cubes=[tip_r, tip_l]))
    return tex, bones, info, name


def build_r1_v2():
    tex, bones, info, name = art_npcs.build_feerico_r1()
    apply_boss_depth_v2(tex, bones, info, skin=(168, 136, 194), hair_c=(150, 120, 180),
                         boot_c=(44, 74, 50), gem_color=GEM_COLORS["feerico_r1"])
    # 2a camada do manto de teia (mais curta, por cima, fase diferente) +
    # franja de teia pendente -- o manto unico lia fino demais pro "boss bar".
    moss = (74, 112, 80)
    web2 = cube(tex, (-3, info["body_y0"] + 1, 2.1), (6, 6.4, 0.5), {"*": wing_membrane((200, 232, 224), glow_alpha=140)})
    bones.append(bone("mantleInner", "body", (0, info["body_y1"], 1.6), cubes=[web2]))
    fringe_a = cube(tex, (-3.4, info["body_y0"] - 1.2, 1.9), (0.5, 2.2, 0.4), {"*": wing_membrane((200, 232, 224))})
    fringe_b = cube(tex, (2.9, info["body_y0"] - 1.2, 1.9), (0.5, 2.2, 0.4), {"*": wing_membrane((200, 232, 224))})
    bones.append(bone("mantleFringe", "body", (0, 0, 0), cubes=[fringe_a, fringe_b]))
    # anel do chapeu + 2 gotas de orvalho penduradas na borda do cone (o
    # chapeu alto e' a identidade visual dela -- precisa de mais leitura).
    hat_ring = cube(tex, (-3.3, info["head_y1"] - 0.6, -3.3), (6.6, 0.6, 6.6),
                     {"*": noisy((150, 70, 70), var=8, ao=False)})
    bones.append(bone("hatRing", "head", (0, 0, 0), cubes=[hat_ring]))
    drop_a = cube(tex, (-3, info["head_y1"] - 0.8, -2.6), (0.7, 0.7, 0.7), {"*": crystal_core((140, 224, 240), glow_alpha=180)})
    drop_b = cube(tex, (2.4, info["head_y1"] - 0.8, 1.8), (0.7, 0.7, 0.7), {"*": crystal_core((140, 224, 240), glow_alpha=180)})
    bones.append(bone("hatDrops", "head", (0, 0, 0), cubes=[drop_a, drop_b]))
    # segundo segmento do cajado (base mais grossa, "cajado-caule" com nos)
    knot_a = cube(tex, (-0.9, 3, -0.9), (1.8, 1.4, 1.8), {"*": noisy((74, 112, 80), var=10, ao=False)})
    knot_b = cube(tex, (-0.8, 9, -0.8), (1.6, 1.2, 1.6), {"*": noisy((74, 112, 80), var=10, ao=False)})
    bones.append(bone("staffKnots", "staff", (0, 0, 0), cubes=[knot_a, knot_b]))
    return tex, bones, info, name


def build_r2_v2():
    tex, bones, info, name = art_npcs.build_feerico_r2()
    apply_boss_depth_v2(tex, bones, info, skin=(192, 160, 216), hair_c=(225, 180, 210),
                         boot_c=(160, 90, 120), gem_color=GEM_COLORS["feerico_r2"])
    # +2 fios no fuso (5 -> 7, mais "dividas pendentes") + anel de dedal na mao.
    thread_colors = [(140, 60, 180), (60, 200, 170)]
    threads = []
    for i, c in enumerate(thread_colors):
        tx = -3 + i * 5
        threads.append(cube(tex, (tx, 17, 2), (0.6, 7, 0.6), {"*": noisy(c, var=10, ao=False)}))
    bones.append(bone("threadsExtra", "spindle", (0, info["body_y1"] - 1, 2.4), cubes=threads))
    thimble = cube(tex, (-0.9, info["arm_y0"] - 1.1, -0.9), (1.8, 1.0, 1.8), {"*": noisy((230, 200, 60), var=6, ao=False)})
    bones.append(bone("thimble", "rightArm", (0, 0, 0), cubes=[thimble]))
    needle = cube(tex, (-0.25, info["head_y1"] + 0.3, -0.3), (0.5, 2.4, 0.5), {"*": noisy((225, 220, 210), var=4, ao=False)})
    bones.append(bone("boneNeedle", "head", (0, 0, 0), cubes=[needle]))
    apron_pocket = cube(tex, (-1.6, info["body_y0"] + 1, -2.3), (3.2, 2.2, 0.3),
                         {"*": combine(noisy((216, 216, 220), var=10), art_npcs.stripes((180, 180, 185), period=2))})
    bones.append(bone("apronPocket", "apron", (0, 0, 0), cubes=[apron_pocket]))
    return tex, bones, info, name


def build_r3_v2():
    tex, bones, info, name = art_npcs.build_feerico_r3()
    apply_boss_depth_v2(tex, bones, info, skin=(168, 200, 144), hair_c=(210, 225, 180),
                         boot_c=(50, 84, 50), gem_color=GEM_COLORS["feerico_r3"])
    # trepadeira enrolada no cesto (vinha com folhas pequenas) + 4a gota.
    vine = cube(tex, (-2.5, info["body_y0"] + 1.2, 1.9), (0.5, 4.6, 0.5), {"*": leaf_pattern((70, 120, 60), (40, 80, 40))})
    leaf_a = cube(tex, (-3.1, info["body_y0"] + 3.4, 1.9), (0.9, 0.5, 0.9), {"*": leaf_pattern((70, 120, 60), (40, 80, 40))})
    bones.append(bone("basketVine", "basket", (0, 0, 0), cubes=[vine, leaf_a]))
    drop4 = cube(tex, (0.9, info["body_y0"] + 5.4, 2.4), (1, 1, 1), {"*": wing_membrane((168, 224, 232), glow_alpha=190)})
    bones.append(bone("basketDrop4", "basket", (0, 0, 0), cubes=[drop4]))
    # segunda folha do chapeu (aba dupla, "camada externa" sobre a aba lisa)
    # + faixa de amarracao sob o queixo.
    hat_brim2 = cube(tex, (-2.4, info["head_y1"] + 0.9, -2.4), (4.8, 0.8, 4.8),
                      {"*": leaf_pattern((80, 128, 78), (50, 84, 50))}, inflate=0.04)
    bones.append(bone("hatBrim2", "head", (0, 0, 0), cubes=[hat_brim2]))
    chin_tie = cube(tex, (-0.3, info["head_y0"] + info["hh"] * 0.3, -info["hz"] / 2 - 0.15),
                     (0.6, 1.6, 0.3), {"*": noisy((80, 128, 78), var=6, ao=False)})
    bones.append(bone("hatTie", "head", (0, 0, 0), cubes=[chin_tie]))
    leaf_pad2_r = cube(tex, (-info["bw"] / 2 - 1.1, info["body_y1"] - 2.4, -1.6), (0.6, 1.2, 2.8),
                        {"*": leaf_pattern((80, 128, 78), (50, 84, 50))})
    bones.append(bone("leafPauldron2", "body", (0, 0, 0), cubes=[leaf_pad2_r]))
    toe_moss = cube(tex, (-info["lw"] - info["gap"] / 2 - 0.05, 1.3, -info["lz"] / 2 - 0.05),
                     (info["lw"] + 0.1, 0.4, info["lz"] + 0.1), {"*": noisy((80, 128, 78), var=8, ao=False)})
    bones.append(bone("toeMoss", "leftLeg", (0, 0, 0), cubes=[toe_moss]))
    basket_strap = cube(tex, (-0.3, info["body_y0"] + 2, info["bz"] / 2), (0.6, info["bh"] * 0.5, 0.3),
                         {"*": noisy((90, 70, 48), var=8, ao=False)})
    bones.append(bone("basketStrap", "body", (0, 0, 0), cubes=[basket_strap]))
    return tex, bones, info, name


def build_r4_v2():
    tex, bones, info, name = art_npcs.build_feerico_r4()
    apply_boss_depth_v2(tex, bones, info, skin=(140, 160, 136), hair_c=(200, 215, 160),
                         boot_c=(60, 80, 56), gem_color=GEM_COLORS["feerico_r4"])
    # capa de musgo nas costas (camada externa que faltava) + broto/flor
    # brilhante na ponta do regador (acento unico "esporo").
    cloak = cube(tex, (-3.6, info["body_y0"] + 0.5, info["bz"] / 2 + 0.15), (7.2, 7.5, 0.5),
                 {"*": noisy((60, 96, 50), var=12, ao=False)}, inflate=0.06)
    bones.append(bone("mossCloak", "body", (0, info["body_y1"], info["bz"] / 2), cubes=[cloak]))
    spore = cube(tex, (0.7, info["body_y0"] + 2.9, -info["bz"] / 2 - 3.3), (0.8, 0.8, 0.8),
                 {"*": crystal_core(GEM_COLORS["feerico_r4"], glow_alpha=200)})
    bones.append(bone("sporeBloom", "wateringCan", (0, 0, 0), cubes=[spore]))
    # 2 cogumelinhos crescendo no ombro/musgo (reforca "jardineiro de
    # cogumelos") + remendo extra de musgo na perna.
    shroom_a = cube(tex, (-info["bw"] / 2 - 0.9, info["body_y1"] - 2.2, -0.4), (1, 1.3, 1),
                     {"*": combine(noisy((196, 90, 90), var=8, ao=False), art_npcs.stripes((235, 235, 230), period=1))})
    shroom_b = cube(tex, (info["bw"] / 2 - 0.1, info["body_y1"] - 2.6, 0.4), (0.8, 1, 0.8),
                     {"*": combine(noisy((196, 90, 90), var=8, ao=False), art_npcs.stripes((235, 235, 230), period=1))})
    bones.append(bone("shroomBuds", "body", (0, 0, 0), cubes=[shroom_a, shroom_b]))
    leg_moss = cube(tex, (-info["lw"] - info["gap"] / 2 - 0.05, info["leg_y1"] * 0.5, -info["lz"] / 2 - 0.05),
                     (info["lw"] + 0.1, 1.4, info["lz"] + 0.1), {"*": noisy((70, 110, 60), var=12, ao=False)})
    bones.append(bone("legMoss", "rightLeg", (0, 0, 0), cubes=[leg_moss]))
    can_handle = cube(tex, (-1.8, info["body_y0"] + 3.4, -info["bz"] / 2 - 2.2), (0.3, 1.4, 0.3),
                       {"*": noisy((120, 128, 110), var=6, ao=False)})
    bones.append(bone("canHandle", "wateringCan", (0, 0, 0), cubes=[can_handle]))
    belt_leaf = cube(tex, (-info["bw"] / 2 - 0.1, info["body_y0"] + 1.2, -info["bz"] / 2 - 0.1),
                      (info["bw"] + 0.2, 1.2, info["bz"] + 0.2), {"*": leaf_pattern((96, 118, 86), (60, 80, 56))})
    bones.append(bone("beltLeaf", "body", (0, 0, 0), cubes=[belt_leaf]))
    return tex, bones, info, name


def build_r5_v2():
    tex, bones, info, name = art_npcs.build_feerico_r5()
    apply_boss_depth_v2(tex, bones, info, skin=(156, 132, 184), hair_c=(90, 70, 60),
                         boot_c=(70, 48, 32), gem_color=GEM_COLORS["feerico_r5"])
    # escudo pequeno de folha enrolada (citado no concept, faltava) + 2a
    # fileira de espinhos no leque (mais denso/assustador).
    shield = cube(tex, (info["bw"] / 2 + info["aw"] + 0.3, info["body_y1"] - 6, -1.6), (0.4, 4.4, 3.2),
                  {"*": leaf_pattern((80, 120, 70), (45, 80, 45))}, inflate=0.05)
    bones.append(bone("leafShield", "leftArm", (0, 0, 0), cubes=[shield]))
    thorns2 = []
    for a in range(-1, 2):
        thorns2.append(cube(tex, (a * 1.4 - 0.3, 20.5, -0.3), (0.6, 2.6, 0.6),
                             {"*": noisy((20, 16, 12), var=6, ao=False)}, rotation=(0, 0, a * 14)))
    bones.append(bone("thornStaffTop", "thornStaff", (0, 0, 0), cubes=thorns2))
    return tex, bones, info, name


BUILDERS_V2 = {
    "feerico_r0": build_r0_v2,
    "feerico_r1": build_r1_v2,
    "feerico_r2": build_r2_v2,
    "feerico_r3": build_r3_v2,
    "feerico_r4": build_r4_v2,
    "feerico_r5": build_r5_v2,
}


def to_square(color_img, glow_img, max_side=256):
    """Cola a folha (shelf-packer, alta e estreita) num canvas QUADRADO; a
    sobra fora da UV de qualquer cubo fica transparente (nunca amostrada,
    entao nunca aparece como 'buraco' em nenhuma face visivel)."""
    w, h = color_img.size
    side = min(max_side, max(w, h))
    if side < max(w, h):
        # nao deveria acontecer (folhas destes NPCs ficam bem abaixo de 256
        # de altura); se acontecer, mantem o lado maior em vez de cortar.
        side = max(w, h)

    def pad(img, bgcolor):
        canvas = Image.new("RGBA", (side, side), bgcolor)
        canvas.paste(img, (0, 0))
        return canvas

    color_sq = pad(color_img, (255, 0, 255, 0))  # fora de UV -> alpha 0, nunca magenta visivel
    glow_sq = pad(glow_img, (0, 0, 0, 0))
    return color_sq, glow_sq, side


def build_one(name, build_fn):
    tex, bones, info, _name = build_fn()
    arr = tex.render()
    color_img = Image.fromarray(arr, "RGBA")
    glow_img = Image.fromarray(tex.last_glow, "RGBA")
    color_sq, glow_sq, side = to_square(color_img, glow_img)
    mer_img = bbgen.mer_from_glow(glow_sq, side, side)
    geo_ident = f"geometry.fendas.npc_{name}"
    model_name = f"npc_{name}"
    bbmodel = npc_bones_to_bbmodel(bones, side, side, color_sq, glow_sq, mer_img, model_name, geo_ident)
    bbgen.save_bbmodel(OUT_DIR / f"{model_name}.bbmodel", bbmodel)
    bbgen.save_textures(TEX_DIR, model_name, color_sq, glow_sq, mer_img)
    bbgen.write_manifest(
        OUT_DIR / f"{model_name}.json",
        entity=model_name, geometry_identifier=geo_ident, animations=[],
        color=f"npc/{name}", glow=f"npc/{name}_glow", mer=f"npc/{name}_mer",
        generator="art_npcs",
    )
    cubes = sum(len(b.get("cubes", [])) for b in bones)
    return cubes, side


def main():
    names = sys.argv[1:] or list(BUILDERS_V2.keys())
    for name in names:
        cubes, side = build_one(name, BUILDERS_V2[name])
        print(f"{name}: {cubes} cubos, textura {side}x{side}")


if __name__ == "__main__":
    main()
