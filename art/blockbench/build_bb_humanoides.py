#!/usr/bin/env python3
"""build_bb_humanoides.py -- reconstroi do ZERO bandido_raso/bandido_arqueiro/
cultista_iniciado/fanatico_adaga.bbmodel (Blockbench e' dono destes 4 assets,
ver art/blockbench/README.md). Ferramenta local, NAO roda no build.sh, NAO
escreve em addon/RP|BP -- so' em art/blockbench/.

Substitui a conversao fraca anterior (~35 cubos, atlas em tira) por geometria
rica (50-80 cubos: camadas externas -- capa/capuz/colete/armadura -- + cubos
de detalhe -- cintos, bolsas, aljava, adagas, correntes, simbolos) pintada em
bandas cel-shaded (SEM ruido procedural, igual ao padrao de art_enemies.py).

Nomes curtos de animacao e duracoes EXATAMENTE iguais aos que
addon/scripts/art_enemies.py define pros 4 ids (windup/attack/recovery/hit/
death reusam make_action_anim/make_death_anim com os MESMOS argumentos --
a IA em enemies.ts depende dessas duracoes). idle/move passam a ser
keyframes catmullrom (Blockbench e' dono) com movimento secundario de fase
(capa/capuz/aljava atrasados em relacao ao corpo).
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bbgen  # noqa: E402

art_mobs = bbgen.art_mobs
art_enemies = bbgen.art_enemies
Geo, Atlas = bbgen.Geo, bbgen.Atlas
make_action_anim = art_enemies.make_action_anim
make_death_anim = art_enemies.make_death_anim

shade = art_mobs.shade
with_alpha = art_mobs.with_alpha
outlined = art_mobs.outlined
ragged_bottom = art_mobs.ragged_bottom
build_biped_leg = art_mobs.build_biped_leg
OUTLINE = art_mobs.OUTLINE

cel_v = art_enemies.cel_v
cel_h = art_enemies.cel_h
flat = art_enemies.flat
patchwork = art_enemies.patchwork
scar_marks = art_enemies.scar_marks
overlay = art_enemies.overlay
brow_bar = art_enemies.brow_bar
mouth_bar = art_enemies.mouth_bar
two_eyes_glow = art_enemies.two_eyes_glow
glow_box = art_enemies.glow_box
arm_bone = art_enemies.arm_bone
quiver_bone = art_enemies.quiver_bone
TRANSPARENT = art_enemies.TRANSPARENT

BANDIT_BASE = art_enemies.BANDIT_BASE
BANDIT_MID = art_enemies.BANDIT_MID
BANDIT_DARK = art_enemies.BANDIT_DARK
BANDIT_SCARF = art_enemies.BANDIT_SCARF
BANDIT_SCARF_D = art_enemies.BANDIT_SCARF_D
LEATHER = art_enemies.LEATHER
LEATHER_D = art_enemies.LEATHER_D
SKIN = art_enemies.SKIN
SKIN_D = art_enemies.SKIN_D
STEEL = art_enemies.STEEL
STEEL_D = art_enemies.STEEL_D
WOOD = art_enemies.WOOD
CULT_ROBE = art_enemies.CULT_ROBE
CULT_ROBE_D = art_enemies.CULT_ROBE_D
CULT_SYMBOL = art_enemies.CULT_SYMBOL
CULT_SKIN = art_enemies.CULT_SKIN
FANATIC_SKIN = art_enemies.FANATIC_SKIN
FANATIC_SCAR = art_enemies.FANATIC_SCAR
FANATIC_EYE = art_enemies.FANATIC_EYE
FANATIC_PANTS = art_enemies.FANATIC_PANTS
BONE_WHITE = (224, 216, 198, 255)
BONE_WHITE_D = (180, 170, 150, 255)

OUT = Path(__file__).resolve().parent
TEX_OUT = OUT / "textures"


def hood_shadow(color, y=0.0, thickness=0.22):
    def f(x, y_, w_, h_):
        fy = y_ / max(1, h_ - 1)
        if fy < y + thickness:
            return color
        return None
    return f


def clean_scars(base, scar, lines=((0.3, 0.3), (0.65, -0.25)), slope=0.35, half_width=0.28):
    """cicatrizes finas e legiveis (substitui scar_marks em faces pequenas, que
    produz blocos sobrepostos tipo 'xadrez' quando n linhas ficam proximas
    demais pro tamanho da textura): poucas linhas explicitas, bem espacadas,
    banda fina (~1px) e unica por linha, sem sobreposicao."""
    def f(x, y, w_, h_):
        fy = (y - h_ / 2) / max(1, h_)
        for cxf, sgn in lines:
            cx = cxf * w_
            if abs((x - cx) - fy * h_ * slope * sgn) < half_width:
                return scar
        return base
    return f


def std_actions(name, specs, secondary=None):
    """specs: {short: (bones, rise, hold, fall)} ou {short: (bones,)} p/ death
    (usa make_death_anim quando short == 'death')."""
    out = {}
    for short, spec in specs.items():
        if short == "death":
            bones, length = spec
            out[short] = make_death_anim(bones, length)
        else:
            bones, rise, hold, fall = spec
            out[short] = make_action_anim(name, short, bones, rise, hold, fall, secondary=secondary)
    return out


# =============================================================================
# 1) BANDIDO RASO -- combate corpo a corpo em grupo (base vindicator reskin)
# =============================================================================
def build_bandido_raso_bb():
    rng = random.Random(2101)
    geo = Geo("geometry.fendas.bandido_raso", 3, 3, (0, 1.4, 0))
    atlas = Atlas(with_glow=True, start=256)

    cloth = cel_v([BANDIT_BASE, BANDIT_MID, BANDIT_DARK])
    vest = cel_v([LEATHER, LEATHER_D])
    skin_fn = cel_v([SKIN, SKIN_D])
    scarf_fn = cel_v([BANDIT_SCARF, BANDIT_SCARF_D])
    hair_fn = cel_v([shade(BANDIT_DARK, 0.7), shade(BANDIT_DARK, 0.5)])
    steel_fn = cel_v([STEEL, STEEL_D])
    wood_fn = cel_v([WOOD, shade(WOOD, 0.7)])

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 12, 0))
    geo.cube(body, atlas, (-3.5, 12, -3), (7, 10, 6), {"all": outlined(cloth, OUTLINE, 1, "tb")})
    geo.cube(body, atlas, (-3.7, 12, -3.2), (7.4, 3, 6.4), {"all": vest}, inflate=0.3)  # colete externo
    geo.cube(body, atlas, (-3.8, 12, -3.3), (7.6, 2.2, 0.3), {"all": outlined(vest, OUTLINE, 1, "lr")}, inflate=0.36)  # remendo peito
    geo.cube(body, atlas, (-0.6, 16.5, -3.3), (1.2, 1.4, 0.3), {"all": steel_fn})  # fivela
    geo.cube(body, atlas, (2.2, 14, -3.3), (1.6, 2, 1.4), {"all": vest})  # bolsa no cinto
    geo.cube(body, atlas, (-3.9, 15, -1), (0.6, 7, 0.6), {"all": vest}, rotation=(0, 0, 8))  # tira cruzando o peito
    geo.cube(body, atlas, (3.5, 17, -2.8), (0.5, 0.5, 5.6), {"all": steel_fn})  # bainha de adaga no cinto

    head = geo.bone("head", "body", pivot=(0, 22, 0))
    geo.cube(head, atlas, (-3, 22, -3), (6, 6, 6),
             {"north": overlay(skin_fn, brow_bar(shade(SKIN_D, 0.7), y=0.3)), "all": skin_fn},
             glow_faces={"north": two_eyes_glow((150, 210, 255, 255), eye_y=0.1), "all": TRANSPARENT})
    geo.cube(head, atlas, (-3.2, 23.2, -3.3), (6.4, 1.6, 6.6),
             {"north": outlined(scarf_fn, OUTLINE, 1, "lr"), "all": scarf_fn}, inflate=0.25)  # lenço (sem outline t/b: face fina demais some de cor)
    geo.cube(head, atlas, (-2.6, 27.4, -2.6), (5.2, 1.2, 5.2), {"all": hair_fn}, inflate=0.1)  # topo do cabelo bagunçado
    geo.cube(head, atlas, (-2.8, 22, 2.6), (5.6, 5.4, 1.1), {"all": hair_fn}, inflate=0.08)  # placa pós-crânio

    cape = geo.bone("cape", "body", pivot=(0, 22, 3))
    geo.cube(cape, atlas, (-3.6, 10, 3), (7.2, 11, 1), {"all": outlined(ragged_bottom(cloth, 7.2, 11, 3), OUTLINE, 1, "t")})
    geo.cube(cape, atlas, (-3.2, 11, 3.3), (6.4, 9, 0.5), {"all": shade(BANDIT_DARK, 0.85)})  # forro interno (profundidade)
    geo.cube(cape, atlas, (-4.1, 18, 2.9), (1.1, 4, 1.2), {"all": outlined(cloth, OUTLINE, 1, "b")}, rotation=(0, 0, -8))  # tira rasgada esq
    geo.cube(cape, atlas, (3.0, 17, 2.9), (1.1, 4.5, 1.2), {"all": outlined(cloth, OUTLINE, 1, "b")}, rotation=(0, 0, 10))  # tira rasgada dir

    r_arm = arm_bone(geo, atlas, "body", "right", (-4, 20, 0), (2.4, 8, 2.6), (2.1, 4, 2.3), vest, skin_fn)
    geo.cube(r_arm, atlas, (-5.9, 12, -1.1), (2.0, 1.8, 2.2), {"all": skin_fn})  # mao
    geo.cube(r_arm, atlas, (-6.0, 15.6, -1.25), (2.2, 1.6, 2.5), {"all": vest}, inflate=0.1)  # bracadeira
    geo.cube(r_arm, atlas, (-5.8, 19.6, -1.3), (2.0, 1.2, 2.6), {"all": vest}, inflate=0.15)  # ombreira

    axe_arm = arm_bone(geo, atlas, "body", "left", (4, 20, 0), (2.4, 8, 2.6), (2.1, 4, 2.3), vest, skin_fn)
    geo.cube(axe_arm, atlas, (3.9, 12, -1.1), (2.0, 1.8, 2.2), {"all": skin_fn})  # mao
    geo.cube(axe_arm, atlas, (3.8, 15.6, -1.25), (2.2, 1.6, 2.5), {"all": vest}, inflate=0.1)  # bracadeira
    geo.cube(axe_arm, atlas, (3.8, 19.6, -1.3), (2.0, 1.2, 2.6), {"all": vest}, inflate=0.15)  # ombreira
    axe = geo.bone("axe", "leftArm", pivot=(4, 8, 0))
    geo.cube(axe, atlas, (3.6, 2, -0.4), (0.8, 8, 0.8), {"all": wood_fn})
    geo.cube(axe, atlas, (3.5, 1.4, -0.5), (1.0, 0.8, 1.0), {"all": steel_fn})  # pomo
    geo.cube(axe, atlas, (3.55, 4.6, -0.55), (0.9, 1.2, 1.1), {"all": shade(LEATHER, 0.8)})  # amarracao de couro no cabo
    geo.cube(axe, atlas, (2.6, 7, -1.6), (3, 3, 0.6), {"all": steel_fn}, rotation=(0, 0, -8))

    r_leg = build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-1.6, 12, 0), (2, 5, 2.2), (1.8, 4, 2), (2.2, 1.4, 3.6),
                     cel_v([LEATHER, LEATHER_D]), cel_v([LEATHER, LEATHER_D]),
                     cel_v([BANDIT_DARK, shade(BANDIT_DARK, 0.7)]), toe_fn=cel_v([shade(BANDIT_DARK, 0.6), shade(BANDIT_DARK, 0.4)]))
    l_leg = build_biped_leg(geo, atlas, "leftLeg", "body", "l", (1.6, 12, 0), (2, 5, 2.2), (1.8, 4, 2), (2.2, 1.4, 3.6),
                     cel_v([LEATHER, LEATHER_D]), cel_v([LEATHER, LEATHER_D]),
                     cel_v([BANDIT_DARK, shade(BANDIT_DARK, 0.7)]), toe_fn=cel_v([shade(BANDIT_DARK, 0.6), shade(BANDIT_DARK, 0.4)]))
    for legbone, sx in ((r_leg, -1), (l_leg, 1)):
        geo.cube(legbone, atlas, (sx * 1.6 - 1.1, 15.2, -1.1), (2.2, 1.4, 2.4), {"all": vest}, inflate=0.1)  # joelheira
        geo.cube(legbone, atlas, (sx * 1.6 - 1.1, 10.4, -1.3), (2.2, 1.0, 2.8), {"all": shade(LEATHER_D, 0.8)}, inflate=0.06)  # cano da bota

    backpack = geo.bone("backpack", "body", pivot=(0, 18, 4))
    geo.cube(backpack, atlas, (-1.6, 15, 4), (3.2, 3, 2), {"all": shade(LEATHER, 0.85)}, rotation=(10, 0, 0))  # trouxa nas costas
    geo.cube(backpack, atlas, (-1.3, 15.3, 5.8), (2.6, 2.4, 0.8), {"all": shade(WOOD, 1.1)}, rotation=(10, 0, 0))  # rolo de pano
    geo.cube(backpack, atlas, (-1.8, 14.6, 3.6), (0.5, 4.2, 0.5), {"all": shade(LEATHER_D, 0.9)}, rotation=(10, 0, -6))  # alça esq
    geo.cube(backpack, atlas, (1.3, 14.6, 3.6), (0.5, 4.2, 0.5), {"all": shade(LEATHER_D, 0.9)}, rotation=(10, 0, 6))  # alça dir
    geo.cube(body, atlas, (-3.9, 17.4, -1.3), (0.7, 0.7, 0.7), {"all": steel_fn})  # rebite vest esq
    geo.cube(body, atlas, (3.2, 17.4, -1.3), (0.7, 0.7, 0.7), {"all": steel_fn})  # rebite vest dir
    geo.cube(head, atlas, (-2.9, 22.6, -3.3), (1.0, 1.0, 0.2), {"all": hair_fn}, inflate=0.02)  # tufo de cabelo lateral esq
    geo.cube(head, atlas, (1.9, 22.6, -3.3), (1.0, 1.0, 0.2), {"all": hair_fn}, inflate=0.02)  # tufo de cabelo lateral dir
    geo.cube(body, atlas, (-1.4, 21.6, -3.6), (2.8, 0.8, 0.4), {"all": shade(LEATHER, 0.7)})  # gola de couro
    geo.cube(cape, atlas, (-3.0, 10.4, 3.4), (1.4, 1.4, 0.2), {"all": shade(BANDIT_DARK, 0.5)})  # remendo na capa
    geo.cube(cape, atlas, (1.6, 10.6, 3.4), (1.4, 1.4, 0.2), {"all": shade(BANDIT_DARK, 0.5)})  # remendo na capa

    color_img, tw, th, glow_img = atlas.finish()
    mer_img = bbgen.mer_from_glow(glow_img, tw, th)

    secondary = {"cape": ("body", 0.1, 1.0), "backpack": ("body", 0.06, 0.7)}
    anims = std_actions("bandido_raso", {
        "windup": ({"leftArm": {"rotation": (-150, 0, 0)}, "body": {"rotation": (-8, 0, 0)}}, 0.45, 0.25, 0.0),
        "attack": ({"leftArm": {"rotation": (90, 0, 40)}, "body": {"rotation": (18, 0, 0)}}, 0.08, 0.05, 0.12),
        "recovery": ({"leftArm": {"rotation": (20, 0, -10)}, "body": {"rotation": (6, 0, 0)}}, 0.1, 0.2, 0.3),
        "hit": ({"body": {"rotation": (-14, 0, 0), "position": (0, -0.6, 0)}}, 0.05, 0.05, 0.15),
        "death": ({"body": {"rotation": (70, 0, 0), "position": (0, -8, 2)}, "root": {"rotation": (0, 0, 70)}}, 0.6),
    }, secondary=secondary)
    anims["idle"] = {"loop": "loop", "animation_length": 2.4, "bones": {
        "body": bbgen.sine_bone_track({"rotation": (4, 0, 0)}, 2.4, 8),
        "cape": bbgen.sine_bone_track({"rotation": (6, 0, 0)}, 2.4, 8, phase=0.12),
        "head": bbgen.sine_bone_track({"rotation": (0, 6, 0)}, 3.1, 8),
    }}
    anims["move"] = {"loop": "loop", "animation_length": 0.8, "bones": {
        "rightLeg": bbgen.sine_bone_track({"rotation": (24, 0, 0)}, 0.8, 8),
        "leftLeg": bbgen.sine_bone_track({"rotation": (-24, 0, 0)}, 0.8, 8, phase=0.5),
        "rightArm": bbgen.sine_bone_track({"rotation": (-16, 0, 0)}, 0.8, 8, phase=0.5),
        "leftArm": bbgen.sine_bone_track({"rotation": (16, 0, 0)}, 0.8, 8),
        "cape": bbgen.sine_bone_track({"rotation": (10, 0, 0)}, 0.8, 8, phase=0.2),
        "body": bbgen.sine_bone_track({"rotation": (3, 0, 0)}, 0.4, 6),
    }}

    bbmodel = bbgen.geo_to_bbmodel(geo, tw, th, color_img, glow_img, mer_img, "bandido_raso", anims)
    bbgen.save_bbmodel(OUT / "bandido_raso.bbmodel", bbmodel)
    bbgen.save_textures(TEX_OUT, "bandido_raso", color_img, glow_img, mer_img)
    print("bandido_raso:", geo.cube_count, "cubos,", tw, "x", th)
    return geo.cube_count


# =============================================================================
# 2) BANDIDO ARQUEIRO -- dano a distancia, foge ao aproximar (base pillager)
# =============================================================================
def build_bandido_arqueiro_bb():
    rng = random.Random(2102)
    geo = Geo("geometry.fendas.bandido_arqueiro", 3, 3, (0, 1.4, 0))
    atlas = Atlas(with_glow=True, start=256)

    cloth = cel_v([BANDIT_BASE, BANDIT_MID, BANDIT_DARK])
    leather_fn = cel_v([LEATHER, LEATHER_D])
    skin_fn = cel_v([SKIN, SKIN_D])
    scarf_fn = cel_v([BANDIT_SCARF, BANDIT_SCARF_D])
    hood_fn = cel_v([BANDIT_MID, BANDIT_DARK])
    wood_fn = cel_v([WOOD, shade(WOOD, 0.7)])
    steel_fn = cel_v([STEEL, STEEL_D])

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 12, 0))
    geo.cube(body, atlas, (-3.3, 12, -2.8), (6.6, 9, 5.6), {"all": outlined(leather_fn, OUTLINE, 1, "tb")})
    geo.cube(body, atlas, (-3.5, 12, -3.0), (7.0, 2.6, 6.0), {"all": cloth}, inflate=0.25)  # tabardo curto
    geo.cube(body, atlas, (-0.6, 16, -3.1), (1.2, 1.4, 0.3), {"all": steel_fn})  # fivela
    geo.cube(body, atlas, (2.0, 14, -3.1), (1.4, 1.8, 1.2), {"all": leather_fn})  # bolsa de cinto

    shoulder_cape = geo.bone("shoulderCape", "body", pivot=(0, 20, 2))
    geo.cube(shoulder_cape, atlas, (-3.4, 15, 2), (6.8, 6, 1), {"all": outlined(ragged_bottom(cloth, 6.8, 6, 2), OUTLINE, 1, "t")})  # capa curta
    geo.cube(shoulder_cape, atlas, (-3.0, 16, 2.3), (6.0, 4.5, 0.5), {"all": shade(BANDIT_DARK, 0.85)})  # forro

    head = geo.bone("head", "body", pivot=(0, 21, 0))
    geo.cube(head, atlas, (-2.8, 21, -2.8), (5.6, 5.6, 5.6), {"north": skin_fn, "all": skin_fn},
             glow_faces={"north": two_eyes_glow((150, 210, 255, 255), eye_y=0.58, eye_h=0.16), "all": TRANSPARENT})
    geo.cube(head, atlas, (-3.1, 24.2, -3.1), (6.2, 2.8, 6.2),
             {"all": outlined(ragged_bottom(overlay(hood_fn, brow_bar(shade(BANDIT_DARK, 0.6), y=0.75, thickness=0.14)), 6.2, 2.8, 2), OUTLINE, 1, "b")},
             inflate=0.3)  # capuz baixo
    geo.cube(head, atlas, (-3.1, 22.4, -3.1), (6.2, 1.4, 6.2), {"north": outlined(scarf_fn, OUTLINE, 1, "lr"), "all": scarf_fn})
    geo.cube(head, atlas, (-3.3, 21.6, 2.4), (6.6, 5.4, 1.0), {"all": hood_fn}, inflate=0.12)  # capuz cobrindo a nuca

    quiv = quiver_bone(geo, atlas, "body", (2.6, 18, 2.6), leather_fn, cel_v([BANDIT_SCARF, BANDIT_SCARF_D]))
    geo.cube(quiv, atlas, (1.8, 13.5, 2.0), (0.4, 4, 0.4), {"all": flat((224, 218, 200, 230))}, rotation=(16, 0, -10))  # flecha extra
    geo.cube(quiv, atlas, (3.2, 13.8, 1.8), (0.4, 4, 0.4), {"all": flat((224, 218, 200, 230))}, rotation=(16, 0, 10))  # flecha extra
    geo.cube(body, atlas, (-3.3, 18, -2.9), (0.6, 4, 0.6), {"all": leather_fn}, inflate=0.1)  # tira do peito
    geo.cube(body, atlas, (-3.4, 14, -2.95), (0.65, 6, 0.65), {"all": leather_fn}, rotation=(0, 0, 10))  # 2a tira cruzada

    r_arm = arm_bone(geo, atlas, "body", "right", (-3.6, 19, 0), (2.1, 7, 2.3), (1.8, 3.6, 2), leather_fn, skin_fn)
    geo.cube(r_arm, atlas, (-5.3, 11.6, -1), (1.8, 1.6, 2.0), {"all": skin_fn})  # mao
    geo.cube(r_arm, atlas, (-5.4, 14.8, -1.1), (2.0, 1.4, 2.2), {"all": leather_fn}, inflate=0.1)  # bracadeira de tensionar corda

    bow_arm = arm_bone(geo, atlas, "body", "left", (3.6, 19, 0), (2.1, 7, 2.3), (1.8, 3.6, 2), leather_fn, skin_fn)
    geo.cube(bow_arm, atlas, (3.5, 11.6, -1), (1.8, 1.6, 2.0), {"all": skin_fn})  # mao
    geo.cube(bow_arm, atlas, (3.6, 14.8, -1.1), (1.9, 1.4, 2.2), {"all": leather_fn}, inflate=0.1)  # bracadeira
    bow = geo.bone("bow", "leftArm", pivot=(3.6, 8, 0))
    for i, yy in enumerate((2, 6, 10, 14)):
        geo.cube(bow, atlas, (3.2, yy, -0.4), (0.8, 4, 0.8), {"all": wood_fn}, rotation=(0, 0, (yy - 8) * 5))
    geo.cube(bow, atlas, (3.4, 3, -0.2), (0.4, 11, 0.4), {"all": flat((224, 218, 200, 230))})
    geo.cube(bow, atlas, (3.0, 7.4, -0.8), (1.6, 1.4, 1.6), {"all": shade(LEATHER, 0.8)})  # empunhadura
    geo.cube(bow, atlas, (3.0, 6.2, -0.9), (1.6, 0.8, 1.8), {"all": shade(LEATHER_D, 0.8)})  # cinta na empunhadura
    geo.cube(quiv, atlas, (2.3, 12.6, 1.9), (0.5, 1.0, 0.5), {"all": leather_fn})  # fivela da aljava
    geo.cube(head, atlas, (-3.3, 24.0, -3.4), (6.6, 0.6, 1.0), {"all": shade(BANDIT_DARK, 0.55)}, inflate=0.33)  # aba do capuz
    geo.cube(shoulder_cape, atlas, (-2.6, 14.4, 2.1), (1.2, 1.2, 0.3), {"all": shade(BANDIT_DARK, 0.5)})  # remendo capa esq
    geo.cube(shoulder_cape, atlas, (1.4, 14.4, 2.1), (1.2, 1.2, 0.3), {"all": shade(BANDIT_DARK, 0.5)})  # remendo capa dir
    geo.cube(body, atlas, (-1.4, 11.2, -3.6), (2.8, 0.8, 0.4), {"all": shade(LEATHER, 0.7)})  # gola de couro

    r_leg = build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-1.4, 12, 0), (1.9, 5, 2), (1.6, 4, 1.8), (2, 1.3, 3.2),
                     leather_fn, leather_fn, cel_v([BANDIT_DARK, shade(BANDIT_DARK, 0.7)]),
                     toe_fn=cel_v([shade(BANDIT_DARK, 0.6), shade(BANDIT_DARK, 0.4)]))
    l_leg = build_biped_leg(geo, atlas, "leftLeg", "body", "l", (1.4, 12, 0), (1.9, 5, 2), (1.6, 4, 1.8), (2, 1.3, 3.2),
                     leather_fn, leather_fn, cel_v([BANDIT_DARK, shade(BANDIT_DARK, 0.7)]),
                     toe_fn=cel_v([shade(BANDIT_DARK, 0.6), shade(BANDIT_DARK, 0.4)]))
    for legbone, sx in ((r_leg, -1), (l_leg, 1)):
        geo.cube(legbone, atlas, (sx * 1.4 - 1.0, 9.6, -1.0), (2.0, 0.9, 2.4), {"all": shade(LEATHER_D, 0.8)}, inflate=0.05)  # cano da bota

    color_img, tw, th, glow_img = atlas.finish()
    mer_img = bbgen.mer_from_glow(glow_img, tw, th)

    secondary = {"shoulderCape": ("body", 0.1, 1.0), "quiver": ("body", 0.06, 0.6)}
    anims = std_actions("bandido_arqueiro", {
        "windup": ({"leftArm": {"rotation": (0, -40, 10)}, "rightArm": {"rotation": (0, 0, -70)},
                    "body": {"rotation": (0, 14, 0)}}, 0.55, 0.25, 0.0),
        "attack": ({"rightArm": {"rotation": (0, 0, 10)}, "body": {"rotation": (0, 2, 0)}}, 0.05, 0.05, 0.1),
        "recovery": ({"rightArm": {"rotation": (0, 0, -30)}, "body": {"rotation": (-6, 0, 0)}}, 0.1, 0.2, 0.3),
        "hit": ({"body": {"rotation": (-12, 0, 0), "position": (0, -0.5, 0)}}, 0.05, 0.05, 0.15),
        "death": ({"body": {"rotation": (65, 0, 0), "position": (0, -8, 2)}, "root": {"rotation": (0, 0, -60)}}, 0.6),
    }, secondary=secondary)
    anims["idle"] = {"loop": "loop", "animation_length": 2.6, "bones": {
        "body": bbgen.sine_bone_track({"rotation": (3, 0, 0)}, 2.6, 8),
        "shoulderCape": bbgen.sine_bone_track({"rotation": (5, 0, 0)}, 2.6, 8, phase=0.15),
        "head": bbgen.sine_bone_track({"rotation": (0, 8, 0)}, 3.4, 8),
    }}
    anims["move"] = {"loop": "loop", "animation_length": 0.8, "bones": {
        "rightLeg": bbgen.sine_bone_track({"rotation": (22, 0, 0)}, 0.8, 8),
        "leftLeg": bbgen.sine_bone_track({"rotation": (-22, 0, 0)}, 0.8, 8, phase=0.5),
        "shoulderCape": bbgen.sine_bone_track({"rotation": (9, 0, 0)}, 0.8, 8, phase=0.2),
        "quiver": bbgen.sine_bone_track({"rotation": (6, 0, 0)}, 0.8, 8, phase=0.3),
    }}

    bbmodel = bbgen.geo_to_bbmodel(geo, tw, th, color_img, glow_img, mer_img, "bandido_arqueiro", anims)
    bbgen.save_bbmodel(OUT / "bandido_arqueiro.bbmodel", bbmodel)
    bbgen.save_textures(TEX_OUT, "bandido_arqueiro", color_img, glow_img, mer_img)
    print("bandido_arqueiro:", geo.cube_count, "cubos,", tw, "x", th)
    return geo.cube_count


# =============================================================================
# 3) CULTISTA INICIADO -- dano magico fraco em area, suporte (base zombie_vill.)
# =============================================================================
def build_cultista_iniciado_bb():
    rng = random.Random(2104)
    geo = Geo("geometry.fendas.cultista_iniciado", 3, 3, (0, 1.6, 0))
    atlas = Atlas(with_glow=True, start=256)

    robe_fn = cel_v([shade(CULT_ROBE, 1.3), CULT_ROBE, CULT_ROBE_D])
    robe_fn2 = cel_v([shade(CULT_ROBE, 1.5), shade(CULT_ROBE, 1.1), CULT_ROBE])
    skin_fn = cel_v([CULT_SKIN, shade(CULT_SKIN, 0.8)])
    rope_fn = cel_v([BONE_WHITE_D, shade(BONE_WHITE_D, 0.7)])

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 11, 0))
    geo.cube(body, atlas, (-3.5, 11, -3), (7, 11, 6), {"all": outlined(robe_fn, OUTLINE, 1, "t")})
    geo.cube(body, atlas, (-3.7, 15, -3.2), (7.4, 5, 6.4), {"all": robe_fn2}, inflate=0.18)  # sobretunica externa
    geo.cube(body, atlas, (-3.1, 16, -3.3), (0.8, 6, 0.3), {"all": robe_fn2})  # dobra frontal esq
    geo.cube(body, atlas, (2.3, 16, -3.3), (0.8, 6, 0.3), {"all": robe_fn2})  # dobra frontal dir
    geo.cube(body, atlas, (-0.3, 14.5, -3.3), (0.6, 0.6, 0.3), {"all": rope_fn})  # no do cordao
    geo.cube(body, atlas, (-2.2, 15, -3.1), (4.4, 4.4, 0.3), {"all": TRANSPARENT},
             glow_faces={"north": lambda x, y, w_, h_: with_alpha(CULT_SYMBOL, 200) if (x in (0, 3) or y in (0, 3) or (x, y) in ((1, 1), (2, 2), (1, 2), (2, 1))) else (0, 0, 0, 0),
                         "all": TRANSPARENT})  # simbolo bordado
    geo.cube(body, atlas, (-2.6, 14.5, -3.4), (5.2, 5.2, 0.15), {"all": shade(CULT_ROBE_D, 0.6)})  # moldura do simbolo
    geo.cube(body, atlas, (0, 13.6, -3.0), (0.1, 6.2, 6), {"all": rope_fn}, rotation=(0, 0, 0))  # cordao vertical centro (cinto comprido)

    robe_skirt = geo.bone("robeSkirt", "body", pivot=(0, 11, 0))
    geo.cube(robe_skirt, atlas, (-4, 3, -3.6), (8, 8, 7.2), {"all": ragged_bottom(robe_fn, 8, 8, 3)})
    geo.cube(robe_skirt, atlas, (-4.2, 3.5, -3.8), (8.4, 6, 7.6), {"all": robe_fn2}, inflate=0.1)  # camada externa saia
    geo.cube(robe_skirt, atlas, (-0.5, 2, -4.0), (1, 2, 0.3), {"all": shade(CULT_ROBE_D, 0.7)})  # fenda frontal

    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-1.6, 11, 0), (2, 5, 2.2), (1.8, 4, 2), (2.2, 1.4, 3.6),
                     robe_fn, robe_fn, cel_v([CULT_ROBE_D, shade(CULT_ROBE_D, 0.7)]))
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (1.6, 11, 0), (2, 5, 2.2), (1.8, 4, 2), (2.2, 1.4, 3.6),
                     robe_fn, robe_fn, cel_v([CULT_ROBE_D, shade(CULT_ROBE_D, 0.7)]))

    head = geo.bone("head", "body", pivot=(0, 22, 0))
    geo.cube(head, atlas, (-2.8, 22, -2.8), (5.6, 5.6, 5.6), {"north": skin_fn, "all": skin_fn})
    geo.cube(head, atlas, (-3.4, 23.5, -3.4), (6.8, 6, 6.8),
             {"all": overlay(ragged_bottom(robe_fn, 6.8, 6, 2), brow_bar(shade(CULT_ROBE_D, 0.6), y=0.52, thickness=0.12))},
             inflate=0.35)  # capuz fundo
    geo.cube(head, atlas, (-3.6, 24.5, -2.6), (7.2, 4.4, 1.0), {"all": robe_fn}, inflate=0.42)  # aba frontal do capuz (sombra extra)
    geo.cube(head, atlas, (-3.5, 23.6, 2.6), (7.0, 5.6, 1.0), {"all": robe_fn2}, inflate=0.38)  # capuz cobrindo a nuca
    geo.cube(head, atlas, (-3.7, 28.6, -3.4), (7.4, 1.0, 6.8), {"all": shade(CULT_ROBE_D, 0.8)}, inflate=0.44)  # borda/aro do capuz
    geo.cube(head, atlas, (-2, 23.8, -3.2), (4, 1.4, 0.3), {"all": TRANSPARENT},
             glow_faces={"north": two_eyes_glow(CULT_SYMBOL, eye_y=0.5, eye_w=0.3, gap=0.3), "all": TRANSPARENT})
    geo.cube(head, atlas, (-1.2, 22.4, -3.1), (2.4, 0.8, 0.3), {"all": overlay(skin_fn, mouth_bar(shade(CULT_SKIN, 0.55), y=0.5, w_frac=0.8))})  # boca

    arm_r = arm_bone(geo, atlas, "body", "right", (-3.6, 19, 0), (1.8, 8, 2), (1.6, 4, 1.8), robe_fn, skin_fn)
    geo.cube(arm_r, atlas, (-5.0, 11.4, -0.9), (1.6, 1.6, 1.8), {"all": skin_fn})  # mao
    geo.cube(arm_r, atlas, (-5.1, 14.6, -1.0), (1.8, 1.2, 2.0), {"all": robe_fn2}, inflate=0.1)  # manga larga externa

    arm_l = arm_bone(geo, atlas, "body", "left", (3.6, 19, 0), (1.8, 8, 2), (1.6, 4, 1.8), robe_fn, skin_fn)
    geo.cube(arm_l, atlas, (3.4, 11.4, -0.9), (1.6, 1.6, 1.8), {"all": skin_fn})  # mao
    geo.cube(arm_l, atlas, (3.3, 14.6, -1.0), (1.8, 1.2, 2.0), {"all": robe_fn2}, inflate=0.1)  # manga larga externa

    beads = geo.bone("beads", "body", pivot=(0, 20, -2.5))
    geo.cube(beads, atlas, (-2.6, 17.5, -3.6), (5.2, 1.4, 0.6), {"all": rope_fn})  # colar de contas
    charm1 = geo.bone("charm1", "beads", pivot=(-1.5, 16.5, -3.6))
    geo.cube(charm1, atlas, (-2.0, 14.5, -3.9), (1.0, 2.2, 0.6), {"all": shade(BONE_WHITE, 0.9)}, rotation=(0, 0, -8))  # berloque osso
    charm2 = geo.bone("charm2", "beads", pivot=(1.5, 16.5, -3.6))
    geo.cube(charm2, atlas, (1.0, 14.3, -3.9), (1.0, 2.4, 0.6), {"all": TRANSPARENT},
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(CULT_SYMBOL, 180)}, rotation=(0, 0, 8))  # berloque gema
    charm3 = geo.bone("charm3", "beads", pivot=(0, 16.5, -3.6))
    geo.cube(charm3, atlas, (-0.5, 14.0, -3.9), (1.0, 2.6, 0.6), {"all": shade(BONE_WHITE, 0.75)})  # berloque osso central
    geo.cube(body, atlas, (-3.9, 17.2, -1), (0.8, 2.6, 0.8), {"all": robe_fn2}, inflate=0.05, rotation=(0, 0, -6))  # dobra lateral esq
    geo.cube(body, atlas, (3.1, 17.2, -1), (0.8, 2.6, 0.8), {"all": robe_fn2}, inflate=0.05, rotation=(0, 0, 6))  # dobra lateral dir
    geo.cube(head, atlas, (-3.8, 25.5, -0.4), (0.6, 2.4, 0.6), {"all": robe_fn}, inflate=0.1, rotation=(0, 0, -10))  # epaulette capuz esq
    geo.cube(head, atlas, (3.2, 25.5, -0.4), (0.6, 2.4, 0.6), {"all": robe_fn}, inflate=0.1, rotation=(0, 0, 10))  # epaulette capuz dir
    train = geo.bone("robeTrain", "body", pivot=(0, 10, 3.6))
    geo.cube(train, atlas, (-3.0, 5, 3.6), (6.0, 6, 1.2), {"all": outlined(ragged_bottom(robe_fn, 6.0, 6, 2), OUTLINE, 1, "t")})  # trem da tunica atras
    geo.cube(train, atlas, (-2.6, 6, 4.6), (5.2, 4.5, 0.6), {"all": shade(CULT_ROBE_D, 0.85)})  # forro do trem
    geo.cube(arm_r, atlas, (-5.1, 11.0, -0.95), (1.8, 0.7, 1.9), {"all": rope_fn})  # pulseira ritual direita
    geo.cube(arm_l, atlas, (3.3, 11.0, -0.95), (1.8, 0.7, 1.9), {"all": rope_fn})  # pulseira ritual esquerda
    geo.cube(robe_skirt, atlas, (-4.3, 4.0, -0.2), (0.7, 5, 0.7), {"all": shade(CULT_ROBE_D, 0.8)}, rotation=(0, 0, -6))  # borla lateral esq
    geo.cube(robe_skirt, atlas, (3.6, 4.0, -0.2), (0.7, 5, 0.7), {"all": shade(CULT_ROBE_D, 0.8)}, rotation=(0, 0, 6))  # borla lateral dir
    geo.cube(body, atlas, (-3.9, 20, -1.2), (0.7, 0.7, 0.7), {"all": shade(CULT_ROBE_D, 0.6)})  # rebite tunica esq
    geo.cube(body, atlas, (3.2, 20, -1.2), (0.7, 0.7, 0.7), {"all": shade(CULT_ROBE_D, 0.6)})  # rebite tunica dir
    geo.cube(head, atlas, (-1.8, 29.0, -2.6), (3.6, 0.8, 3.0), {"all": shade(CULT_ROBE_D, 0.7)}, inflate=0.2)  # pico do capuz
    geo.cube(robe_skirt, atlas, (-4.0, 1.0, -3.4), (8.0, 1.6, 0.4), {"all": shade(CULT_ROBE_D, 0.65)})  # barra ritual bordada
    geo.cube(robe_skirt, atlas, (-3.6, 1.3, -3.6), (1.0, 1.0, 0.2), {"all": TRANSPARENT},
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(CULT_SYMBOL, 150)})  # runa esq na barra
    geo.cube(robe_skirt, atlas, (2.6, 1.3, -3.6), (1.0, 1.0, 0.2), {"all": TRANSPARENT},
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(CULT_SYMBOL, 150)})  # runa dir na barra

    color_img, tw, th, glow_img = atlas.finish()
    mer_img = bbgen.mer_from_glow(glow_img, tw, th)

    secondary = {"robeSkirt": ("body", 0.12, 0.8), "beads": ("body", 0.08, 0.6)}
    anims = std_actions("cultista_iniciado", {
        "windup": ({"rightArm": {"rotation": (-130, 0, 40)}, "leftArm": {"rotation": (-130, 0, -40)}}, 0.6, 0.4, 0.0),
        "attack": ({"body": {"rotation": (-10, 0, 0)}, "rightArm": {"rotation": (-100, 0, 20)}, "leftArm": {"rotation": (-100, 0, -20)}}, 0.1, 0.1, 0.1),
        "recovery": ({"body": {"rotation": (0, 0, 10)}}, 0.1, 0.2, 0.2),
        "hit": ({"body": {"rotation": (-10, 0, 0)}}, 0.05, 0.05, 0.15),
        "death": ({"body": {"rotation": (60, 0, 0)}, "root": {"position": (0, -6, 0)}}, 0.7),
    }, secondary=secondary)
    anims["idle"] = {"loop": "loop", "animation_length": 2.8, "bones": {
        "body": bbgen.sine_bone_track({"rotation": (3, 0, 0)}, 2.8, 8),
        "robeSkirt": bbgen.sine_bone_track({"rotation": (4, 0, 0)}, 2.8, 8, phase=0.18),
        "beads": bbgen.sine_bone_track({"rotation": (3, 0, 0)}, 2.0, 8, phase=0.1),
        "head": bbgen.sine_bone_track({"rotation": (0, 5, 0)}, 3.6, 8),
    }}
    anims["move"] = {"loop": "loop", "animation_length": 0.9, "bones": {
        "rightLeg": bbgen.sine_bone_track({"rotation": (20, 0, 0)}, 0.9, 8),
        "leftLeg": bbgen.sine_bone_track({"rotation": (-20, 0, 0)}, 0.9, 8, phase=0.5),
        "robeSkirt": bbgen.sine_bone_track({"rotation": (6, 0, 0)}, 0.9, 8, phase=0.25),
        "body": bbgen.sine_bone_track({"position": (0, 0.6, 0)}, 0.45, 6),
    }}

    bbmodel = bbgen.geo_to_bbmodel(geo, tw, th, color_img, glow_img, mer_img, "cultista_iniciado", anims)
    bbgen.save_bbmodel(OUT / "cultista_iniciado.bbmodel", bbmodel)
    bbgen.save_textures(TEX_OUT, "cultista_iniciado", color_img, glow_img, mer_img)
    print("cultista_iniciado:", geo.cube_count, "cubos,", tw, "x", th)
    return geo.cube_count


# =============================================================================
# 4) FANATICO COM ADAGA RITUAL -- dano corpo a corpo rapido, dash
# =============================================================================
def build_fanatico_adaga_bb():
    rng = random.Random(2105)
    geo = Geo("geometry.fendas.fanatico_adaga", 3, 3, (0, 1.4, 0))
    atlas = Atlas(with_glow=True, start=256)

    skin_fn = cel_v([FANATIC_SKIN, shade(FANATIC_SKIN, 0.85)])
    scar_fn = clean_scars(FANATIC_SKIN, FANATIC_SCAR)
    pants_fn = cel_v([FANATIC_PANTS, shade(FANATIC_PANTS, 0.7)])
    steel_fn = cel_v([STEEL, STEEL_D])

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 12, 0))
    geo.cube(body, atlas, (-3.2, 12, -2.3), (6.4, 9, 4.6), {"north": scar_fn, "south": scar_fn, "all": skin_fn})
    geo.cube(body, atlas, (-3.4, 17.5, -2.6), (0.8, 6, 5.2), {"all": pants_fn})  # tira de couro cruzando o peito
    geo.cube(body, atlas, (3.0, 17.3, -2.6), (0.5, 5.6, 5.2), {"all": shade(FANATIC_PANTS, 0.85)})  # 2a tira cruzada
    geo.cube(body, atlas, (-0.9, 12.5, -2.6), (1.8, 2, 0.4), {"all": pants_fn})  # fivela
    geo.cube(body, atlas, (-3.3, 12, -2.4), (6.6, 2.4, 4.8), {"all": pants_fn}, inflate=0.1)  # tanga frontal
    geo.cube(body, atlas, (-3.3, 12, 1.2), (6.6, 2.0, 1.4), {"all": shade(FANATIC_PANTS, 0.8)}, inflate=0.1)  # tanga traseira
    geo.cube(body, atlas, (-2.6, 18.5, -2.8), (1.6, 1.6, 0.3), {"all": overlay(skin_fn, clean_scars(None, FANATIC_SCAR, (( 0.5, 0.3),)))}, inflate=0.02)  # placa ritual ombro esq
    geo.cube(body, atlas, (1.0, 18.5, -2.8), (1.6, 1.6, 0.3), {"all": overlay(skin_fn, clean_scars(None, FANATIC_SCAR, ((0.5, -0.3),)))}, inflate=0.02)  # placa ritual ombro dir
    geo.cube(body, atlas, (-2.0, 14.5, 2.0), (4.0, 5.0, 0.3), {"all": overlay(skin_fn, clean_scars(None, FANATIC_SCAR, ((0.3, 0.3), (0.7, -0.3))))})  # tatuagem ritual nas costas

    head = geo.bone("head", "body", pivot=(0, 21, 0))
    geo.cube(head, atlas, (-2.9, 21, -2.9), (5.8, 5.8, 5.8), {"north": skin_fn, "all": skin_fn})
    geo.cube(head, atlas, (-2.2, 22.1, -3.1), (4.4, 1, 0.3), {"all": overlay(skin_fn, brow_bar(shade(FANATIC_SKIN, 0.55), y=0.5, thickness=0.3, gap=0.3, brow_w=0.2))})  # sobrancelha
    geo.cube(head, atlas, (-2, 22.6, -3.1), (4, 1.2, 0.3), {"all": TRANSPARENT},
             glow_faces={"north": two_eyes_glow(FANATIC_EYE, eye_y=0.5, eye_w=0.28, gap=0.3), "all": TRANSPARENT})
    geo.cube(head, atlas, (-1.6, 23.6, -3.1), (3.2, 0.9, 0.3), {"all": overlay(skin_fn, mouth_bar((70, 30, 30, 255), y=0.5, w_frac=0.7))})  # boca
    geo.cube(head, atlas, (-1.4, 26.6, -2.6), (2.8, 1.6, 4.4), {"all": shade((60, 50, 44, 255), 1.0)}, inflate=0.06)  # topete/cabelo raspado nas laterais
    headband = geo.bone("headband", "head", pivot=(0, 25.0, 0))
    geo.cube(headband, atlas, (-3.0, 24.6, -3.0), (6.0, 1.0, 6.0), {"all": shade(FANATIC_PANTS, 0.9)}, inflate=0.1)  # faixa ritual na testa
    knot = geo.bone("knot", "headband", pivot=(0, 25.0, 3.0))
    geo.cube(knot, atlas, (-0.6, 24.3, 3.0), (1.2, 1.6, 1.2), {"all": shade(FANATIC_PANTS, 0.7)})  # no da faixa atras

    arm_r = arm_bone(geo, atlas, "body", "right", (-3.6, 20, 0), (1.7, 8, 1.9), (1.5, 3.8, 1.7), skin_fn, skin_fn)
    geo.cube(arm_r, atlas, (-5.0, 12.2, -0.8), (1.5, 1.4, 1.7), {"all": skin_fn})  # mao
    geo.cube(arm_r, atlas, (-5.1, 15.2, -0.9), (1.7, 1.0, 1.9), {"all": shade(FANATIC_SCAR, 0.9)}, inflate=0.05)  # bandagem ritual antebraco
    geo.cube(arm_r, atlas, (-5.0, 18.6, -0.8), (1.5, 1.0, 1.7), {"all": overlay(skin_fn, clean_scars(None, FANATIC_SCAR, ((0.5, 0.2),)))})  # faixa biceps

    arm_l = arm_bone(geo, atlas, "body", "left", (3.6, 20, 0), (1.7, 8, 1.9), (1.5, 3.8, 1.7), skin_fn, skin_fn)
    geo.cube(arm_l, atlas, (3.5, 12.2, -0.8), (1.5, 1.4, 1.7), {"all": skin_fn})  # mao
    geo.cube(arm_l, atlas, (3.4, 15.2, -0.9), (1.7, 1.0, 1.9), {"all": shade(FANATIC_SCAR, 0.9)}, inflate=0.05)  # bandagem
    geo.cube(arm_l, atlas, (3.5, 18.6, -0.8), (1.5, 1.0, 1.7), {"all": overlay(skin_fn, clean_scars(None, FANATIC_SCAR, ((0.5, -0.2),)))})  # faixa biceps

    for side in ("right", "left"):
        dagger = geo.bone(f"dagger{side.capitalize()}", f"{side}Arm", pivot=(0, 8, 0))
        geo.cube(dagger, atlas, (-0.5, 1.0, -0.5), (1.0, 1.4, 1.0), {"all": shade(FANATIC_PANTS, 0.8)})  # cabo
        geo.cube(dagger, atlas, (-0.4, 2.4, -0.4), (0.8, 0.8, 0.8), {"all": steel_fn})  # guarda
        geo.cube(dagger, atlas, (-0.6, 3.2, -0.5), (1.2, 6, 1), {"all": steel_fn}, rotation=(0, 0, 14))  # lamina curva

    r_leg = build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-1.4, 12, 0), (1.8, 5, 1.9), (1.5, 4, 1.7), (2, 1.3, 3),
                     pants_fn, pants_fn, cel_v([FANATIC_PANTS, shade(FANATIC_PANTS, 0.6)]),
                     toe_fn=cel_v([shade(FANATIC_PANTS, 0.5), shade(FANATIC_PANTS, 0.3)]))
    l_leg = build_biped_leg(geo, atlas, "leftLeg", "body", "l", (1.4, 12, 0), (1.8, 5, 1.9), (1.5, 4, 1.7), (2, 1.3, 3),
                     pants_fn, pants_fn, cel_v([FANATIC_PANTS, shade(FANATIC_PANTS, 0.6)]),
                     toe_fn=cel_v([shade(FANATIC_PANTS, 0.5), shade(FANATIC_PANTS, 0.3)]))
    for legbone, sx in ((r_leg, -1), (l_leg, 1)):
        geo.cube(legbone, atlas, (sx * 1.4 - 0.95, 9.4, -0.9), (1.9, 0.9, 2.2), {"all": shade(FANATIC_SCAR, 0.85)}, inflate=0.04)  # bandagem tornozelo
        geo.cube(legbone, atlas, (sx * 1.4 - 1.0, 14.0, -1.0), (2.0, 1.0, 2.1), {"all": shade(FANATIC_PANTS, 0.75)}, inflate=0.04)  # tira na coxa

    beads = geo.bone("beads2", "body", pivot=(0, 19.5, -2.3))
    geo.cube(beads, atlas, (-2.2, 18.8, -2.9), (4.4, 0.9, 0.5), {"all": shade(BONE_WHITE, 0.9)})  # colar de ossos
    geo.cube(beads, atlas, (-0.6, 17.6, -3.0), (1.2, 1.4, 0.4), {"all": shade(BONE_WHITE, 0.7)})  # pingente central
    chain = geo.bone("beltChain", "body", pivot=(1.8, 13.5, -2.4))
    geo.cube(chain, atlas, (1.5, 11, -2.6), (0.6, 2.6, 0.5), {"all": steel_fn}, rotation=(0, 0, 10))  # corrente pendurada no cinto
    geo.cube(chain, atlas, (1.4, 9.0, -2.8), (0.8, 0.8, 0.6), {"all": steel_fn}, rotation=(0, 0, 10))  # elo final da corrente
    geo.cube(headband, atlas, (-0.6, 25.3, -3.4), (1.2, 1.2, 0.5), {"all": TRANSPARENT},
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(FANATIC_EYE, 160)})  # gema ritual na testa
    geo.cube(head, atlas, (-3.0, 24.8, -1.0), (0.9, 2.0, 2.4), {"all": shade((60, 50, 44, 255), 0.9)}, inflate=0.03)  # mecha de cabelo lateral esq
    geo.cube(head, atlas, (2.1, 24.8, -1.0), (0.9, 2.0, 2.4), {"all": shade((60, 50, 44, 255), 0.9)}, inflate=0.03)  # mecha de cabelo lateral dir

    color_img, tw, th, glow_img = atlas.finish()
    mer_img = bbgen.mer_from_glow(glow_img, tw, th)

    secondary = {"beads2": ("body", 0.07, 0.6), "beltChain": ("body", 0.08, 0.5)}
    anims = std_actions("fanatico_adaga", {
        "windup": ({"body": {"rotation": (-26, 0, 0), "position": (0, -1.4, 0)}}, 0.35, 0.15, 0.0),
        "attack": ({"body": {"rotation": (14, 0, 0), "position": (0, 0, 6)},
                    "rightArm": {"rotation": (-80, 0, 40)}, "leftArm": {"rotation": (-80, 0, -40)}}, 0.06, 0.06, 0.08),
        "recovery": ({"body": {"rotation": (-6, 0, 0)}, "rightArm": {"rotation": (0, 0, 30)}, "leftArm": {"rotation": (0, 0, -30)}}, 0.1, 0.5, 0.2),
        "hit": ({"body": {"rotation": (-12, 0, 0)}}, 0.05, 0.05, 0.15),
        "death": ({"body": {"rotation": (60, 0, 0)}, "root": {"position": (0, -6, 0)}}, 0.6),
    }, secondary=secondary)
    anims["idle"] = {"loop": "loop", "animation_length": 1.3, "bones": {
        "body": bbgen.sine_bone_track({"rotation": (4, 0, 0)}, 1.3, 8),
        "beads2": bbgen.sine_bone_track({"rotation": (5, 0, 0)}, 1.3, 8, phase=0.2),
        "beltChain": bbgen.sine_bone_track({"rotation": (0, 0, 8)}, 1.1, 8, phase=0.25),
        "head": bbgen.sine_bone_track({"rotation": (0, 10, 0)}, 2.2, 8),
    }}
    anims["move"] = {"loop": "loop", "animation_length": 0.65, "bones": {
        "rightLeg": bbgen.sine_bone_track({"rotation": (26, 0, 0)}, 0.65, 8),
        "leftLeg": bbgen.sine_bone_track({"rotation": (-26, 0, 0)}, 0.65, 8, phase=0.5),
        "rightArm": bbgen.sine_bone_track({"rotation": (-20, 0, 0)}, 0.65, 8, phase=0.5),
        "leftArm": bbgen.sine_bone_track({"rotation": (20, 0, 0)}, 0.65, 8),
        "beltChain": bbgen.sine_bone_track({"rotation": (0, 0, 14)}, 0.65, 8, phase=0.3),
    }}

    bbmodel = bbgen.geo_to_bbmodel(geo, tw, th, color_img, glow_img, mer_img, "fanatico_adaga", anims)
    bbgen.save_bbmodel(OUT / "fanatico_adaga.bbmodel", bbmodel)
    bbgen.save_textures(TEX_OUT, "fanatico_adaga", color_img, glow_img, mer_img)
    print("fanatico_adaga:", geo.cube_count, "cubos,", tw, "x", th)
    return geo.cube_count


BUILDERS = [build_bandido_raso_bb, build_bandido_arqueiro_bb, build_cultista_iniciado_bb, build_fanatico_adaga_bb]

if __name__ == "__main__":
    for fn in BUILDERS:
        fn()
