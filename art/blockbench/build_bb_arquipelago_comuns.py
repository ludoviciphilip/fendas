#!/usr/bin/env python3
"""build_bb_arquipelago_comuns.py -- constroi os 9 bbmodel+manifest das
criaturas COMUNS do Arquipelago (ver docs/concept/bestiario_arquipelago.md):
gralha_tempestade, harpia_penhasco, sentinela_marmore, atirador_quartzo,
escavador_automato, zangao_celestial, guardia_favo, espectro_vento, brisante.

Ferramenta local (como build_bb_bosses.py / build_bb_zefira.py): NAO roda no
build.sh, NAO escreve em addon/RP|BP -- so' em art/blockbench/. Reusa o MESMO
toolkit (art_mobs.Geo/Atlas, art_enemies.make_action_anim/make_death_anim) via
bbgen.py, e reproduz a MESMA geometria base que addon/scripts/art_bestiario.py
ja' define pros 9 ids (mesmos nomes/duracoes de animacao de acao -- a IA em
enemies.ts depende disso), adicionando:
  - cubos de detalhe / camadas outer (inflate) para sair do "chapado" (bbox
    35-90 cubos por criatura, abaixo do que o gerador produzia: 13-38);
  - idle/move como keyframes catmullrom reais (Blockbench passa a ser dono),
    com movimento secundario (atraso de fase) em pontas de asa/cauda/penas/
    asas de inseto/pano do manto -- mesma tecnica de bbgen.sine_bone_track
    usada em matriarca_ninho/zefira.
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bbgen  # noqa: E402

art_mobs = bbgen.art_mobs
anim_lib = bbgen.anim_lib
art_enemies = bbgen.art_enemies
Geo, Atlas = bbgen.Geo, bbgen.Atlas
make_action_anim = bbgen.make_action_anim
make_death_anim = bbgen.make_death_anim

shade = art_mobs.shade
with_alpha = art_mobs.with_alpha
solid = art_mobs.solid
speckle = art_mobs.speckle
vgrad = art_mobs.vgrad
hgrad = art_mobs.hgrad
outlined = art_mobs.outlined
feather_rows = art_mobs.feather_rows
eye_slit = art_mobs.eye_slit
face_paint = art_mobs.face_paint
two_eyes_glow = art_enemies.two_eyes_glow
glow_box = art_enemies.glow_box
overlay = art_enemies.overlay
ragged_bottom = art_mobs.ragged_bottom
build_biped_leg = art_mobs.build_biped_leg
arm_bone = art_enemies.arm_bone
TRANSPARENT = art_enemies.TRANSPARENT
OUTLINE = art_mobs.OUTLINE

SKY_WHITE = art_mobs.SKY_WHITE
STORM_BLUE = art_mobs.STORM_BLUE
STORM_BLUE_D = art_mobs.STORM_BLUE_D
CYAN_GLOW = art_mobs.CYAN_GLOW
STONE = art_mobs.STONE
STONE_D = art_mobs.STONE_D
GULL_GREY = art_mobs.GULL_GREY
GULL_DARK = art_mobs.GULL_DARK
GOLD = (242, 209, 92, 255)
GOLD_D = (184, 150, 60, 255)
BRONZE = art_mobs.BRONZE
BRONZE_D = art_mobs.BRONZE_D
COPPER_OX = (94, 140, 120, 255)
QUARTZ = (215, 230, 240, 220)
QUARTZ_D = (170, 190, 205, 220)
AMBER = (232, 162, 60, 255)
AMBER_D = (140, 90, 30, 255)
CRYSTAL_V = (199, 127, 232, 255)
CRYSTAL_V_D = (140, 80, 175, 255)
CLOUD_WHITE = (236, 243, 250, 140)

OUT = Path(__file__).resolve().parent
TEX_OUT = OUT / "textures"


# ---------------------------------------------------------------- helpers --
def layered_wing_local(geo, atlas, parent, side, shoulder, cov_fn, sec_fn, tip_fn, cov_size=(5, 7, 2),
                        sec_size=(7, 8, 1.4), n_primaries=4, prim_len=8, prim_w=3.2, fan=12, base_rot=(0, 22, 8)):
    sx = -1 if side == "right" else 1
    wing = geo.bone(f"{side}Wing", parent, pivot=shoulder, rotation=(base_rot[0], base_rot[1] * sx, base_rot[2] * -sx))
    cw, chh, cd = cov_size
    cx0 = shoulder[0] - (0 if sx > 0 else cw)
    geo.cube(wing, atlas, (cx0, shoulder[1] - chh * 0.3, shoulder[2] - cd / 2), cov_size, {"all": cov_fn})
    sec_piv = (shoulder[0] + sx * cw, shoulder[1] - chh * 0.4, shoulder[2])
    sec = geo.bone(f"{side}WingSec", f"{side}Wing", pivot=sec_piv)
    sw, sh, sd = sec_size
    sx0 = sec_piv[0] - (0 if sx > 0 else sw)
    geo.cube(sec, atlas, (sx0, sec_piv[1] - sh, sec_piv[2] - sd / 2), sec_size, {"all": sec_fn})
    tip = geo.bone(f"{side}WingTip", f"{side}WingSec", pivot=(sec["pivot"][0] + sx * sw, sec["pivot"][1] - sh * 0.3, sec["pivot"][2]))
    for i in range(n_primaries):
        ang = (-fan / 2 + i * (fan / max(1, n_primaries - 1))) * sx
        fh = prim_len - i * (prim_len * 0.08)
        fx = tip["pivot"][0] + sx * i * 0.3
        ox = fx - (0 if sx > 0 else prim_w)
        geo.cube(tip, atlas, (ox, tip["pivot"][1] - fh, tip["pivot"][2] - 0.5), (prim_w, fh, 1.0),
                 {"all": tip_fn}, rotation=(0, 0, ang))
    return wing


def std_wu_atk_rec(name, windup_bones, attack_bones, recovery_bones=None,
                    w_t=(0.7, 0.0, 0.05), a_t=(0.08, 0.1, 0.08), r_t=(0.05, 0.0, 0.6), secondary=None):
    out = {}
    out["windup"] = make_action_anim(name, "windup", windup_bones, *w_t, secondary=secondary)
    out["attack"] = make_action_anim(name, "attack", attack_bones, *a_t, secondary=secondary)
    out["recovery"] = make_action_anim(name, "recovery", recovery_bones or {}, *r_t, secondary=secondary)
    return out


def kf_clip(bone_specs, length, n=8):
    """bone_specs: {bonename: {"rotation"|"position": (peaks_xyz, phase)}}.
    Mesmo papel que o idle/move molang: ciclo senoidal suave fechado (looping
    sem solavanco), amostrado como keyframes catmullrom reais (Blockbench e'
    dono). `phase` != 0 em bones filhos (ponta de asa, cauda, pano) emula
    movimento secundario com atraso em relacao ao bone pai."""
    bones = {}
    for bone, chans in bone_specs.items():
        merged = {}
        for ch, (peaks, phase) in chans.items():
            t = bbgen.sine_bone_track({ch: peaks}, length, n, phase=phase)
            merged[ch] = t[ch]
        bones[bone] = merged
    return {"loop": "loop", "animation_length": length, "bones": bones}


def emit(model_name, geo, atlas, anims, manifest_anims, extra_detail_note=""):
    color_img, tw, th, glow_img = atlas.finish()
    mer_img = bbgen.mer_from_glow(glow_img, tw, th)
    bbmodel = bbgen.geo_to_bbmodel(geo, tw, th, color_img, glow_img, mer_img, model_name, anims)
    bbgen.save_bbmodel(OUT / f"{model_name}.bbmodel", bbmodel)
    bbgen.save_textures(TEX_OUT, model_name, color_img, glow_img, mer_img)
    bbgen.write_manifest(OUT / f"{model_name}.json", model_name, geo.ident, manifest_anims,
                          model_name, f"{model_name}_glow", f"{model_name}_mer", generator="art_bestiario")
    print(f"{model_name}: {geo.cube_count} cubos, {tw}x{th}{extra_detail_note}")
    return geo.cube_count


# =============================================================================
# 1) GRALHA-TEMPESTADE
# =============================================================================
def build_gralha_tempestade_bb():
    rng = random.Random(9001)
    geo = Geo("geometry.fendas.gralha_tempestade", 3, 3, (0, 1.3, 0))
    atlas = Atlas(with_glow=True, start=256)
    skin = outlined(speckle(rng, GULL_GREY, shade(GULL_GREY, 1.1), 0.1, 0.06), OUTLINE, 1, "tb")
    skin_pale = speckle(rng, shade(GULL_GREY, 1.18), GULL_GREY, 0.1, 0.06)
    storm_trim = feather_rows(rng, SKY_WHITE, CYAN_GLOW, 3)

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 14, 0), rotation=(14, 0, 0))
    geo.cube(body, atlas, (-3, 11, -6), (6, 5, 12), {"all": skin})
    geo.cube(body, atlas, (-2.2, 11.3, -6.3), (4.4, 2.4, 2), {"all": skin_pale})  # peito claro -- 2o tom
    geo.cube(body, atlas, (-3.3, 13.5, 2), (6.6, 3.2, 4), {"all": storm_trim}, inflate=0.18)  # dorso emplumado -- outer
    neck = geo.bone("neck", "body", pivot=(0, 15, -5), rotation=(25, 0, 0))
    geo.cube(neck, atlas, (-1.5, 14, -7), (3, 6, 3), {"all": skin})
    geo.cube(neck, atlas, (-1.7, 14, -7.2), (3.4, 2.2, 3.4), {"all": storm_trim}, inflate=0.1)  # colarinho nuca

    head = geo.bone("head", "neck", pivot=(0, 19.5, -8))
    geo.cube(head, atlas, (-2, 18, -11), (4, 4, 5), {"all": skin},
             glow_faces={"north": glow_box(CYAN_GLOW, cx=0.3, cy=0.5, rw=0.14, rh=0.14),
                         "all": TRANSPARENT})
    geo.cube(head, atlas, (-2, 18, -11), (4, 4, 5), {"all": TRANSPARENT},
             glow_faces={"east": glow_box(CYAN_GLOW, cx=0.5, cy=0.5, rw=0.18, rh=0.14), "all": TRANSPARENT})
    geo.cube(head, atlas, (-1, 17.5, -13), (2, 1, 3), {"all": solid(rng, (205, 175, 80, 255))})
    for i, ang in enumerate((-18, 0, 18)):  # crista de 3 penas eletricas na nuca
        crest = geo.bone(f"crest{i}", "head", pivot=(0, 22, -9), rotation=(-35, ang, 0))
        geo.cube(crest, atlas, (-0.4, 22, -9.3), (0.8, 2.6, 0.8), {"all": storm_trim},
                 glow_faces={"all": lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 90 if y < 1 else 0)})

    rwing = layered_wing_local(geo, atlas, "body", "right", (-3, 15, 0), feather_rows(rng, GULL_GREY, GULL_DARK, 3),
                        feather_rows(rng, GULL_GREY, GULL_DARK, 4),
                        feather_rows(rng, SKY_WHITE, CYAN_GLOW, 4), cov_size=(5, 1, 6), sec_size=(9, 1, 6),
                        n_primaries=3, prim_len=10, prim_w=3, fan=24, base_rot=(0, 10, 4))
    lwing = layered_wing_local(geo, atlas, "body", "left", (3, 15, 0), feather_rows(rng, GULL_GREY, GULL_DARK, 3),
                        feather_rows(rng, GULL_GREY, GULL_DARK, 4),
                        feather_rows(rng, SKY_WHITE, CYAN_GLOW, 4), cov_size=(5, 1, 6), sec_size=(9, 1, 6),
                        n_primaries=3, prim_len=10, prim_w=3, fan=24, base_rot=(0, 10, 4))
    for wing, sx in ((rwing, -1), (lwing, 1)):  # tufos de coberteira (quebra placa unica da asa)
        geo.cube(wing, atlas, (sx * 3.6 - (1.4 if sx > 0 else 0), 15.6, -1.5), (1.4, 1.3, 2.4),
                 {"all": feather_rows(rng, SKY_WHITE, GULL_GREY, 2)}, inflate=0.08)

    tail = geo.bone("tail", "body", pivot=(0, 12, 6))
    for i, (ang, ln) in enumerate(((-16, 5), (0, 7), (16, 4))):
        geo.cube(tail, atlas, (-0.6, 10.5, 6), (1.2, 1, ln), {"all": feather_rows(rng, GULL_DARK, GULL_GREY, 3)},
                 rotation=(70, ang, 0))

    foot_fn = solid(rng, (205, 175, 80, 255))
    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-1.8, 11, 2), (1.2, 2, 1.2), (1, 2, 1), (1.6, 1, 2.4),
                     solid(rng, shade(GULL_GREY, 0.8)), foot_fn, foot_fn, foot_fn, 3)
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (1.8, 11, 2), (1.2, 2, 1.2), (1, 2, 1), (1.6, 1, 2.4),
                     solid(rng, shade(GULL_GREY, 0.8)), foot_fn, foot_fn, foot_fn, 3)

    idle = kf_clip({
        "root": {"position": ((0, 2.4, 0), 0.0)},
        "neck": {"rotation": ((10, 14, 0), 0.0)},
        "rightWing": {"rotation": ((0, 18, -10), 0.0)},
        "leftWing": {"rotation": ((0, -18, 10), 0.0)},
        "rightWingTip": {"rotation": ((0, 10, 0), 0.08)},   # atraso de fase na ponta -- "bate com elastico"
        "leftWingTip": {"rotation": ((0, -10, 0), 0.08)},
        "tail": {"rotation": ((0, 0, 0), 0.0)},
        "crest0": {"rotation": ((4, 0, 0), 0.15)},
        "crest1": {"rotation": ((4, 0, 0), 0.22)},
        "crest2": {"rotation": ((4, 0, 0), 0.3)},
    }, length=2.2, n=10)
    move = kf_clip({
        "body": {"rotation": ((16, 0, 0), 0.0)},
        "rightWing": {"rotation": ((0, 32, 0), 0.0)},
        "leftWing": {"rotation": ((0, -32, 0), 0.0)},
        "rightWingTip": {"rotation": ((0, 16, 0), 0.1)},
        "leftWingTip": {"rotation": ((0, -16, 0), 0.1)},
        "tail": {"rotation": ((6, 0, 0), 0.25)},
    }, length=0.55, n=8)

    anims = {}
    anims.update(std_wu_atk_rec(
        "gralha_tempestade",
        {"neck": {"rotation": (-20, 0, 0)}, "rightWing": {"rotation": (0, -16, 0)}, "leftWing": {"rotation": (0, 16, 0)}},
        {"body": {"rotation": (30, 0, 0)}, "neck": {"rotation": (10, 0, 0)}},
        {"rightWing": {"rotation": (0, 20, 0)}, "leftWing": {"rotation": (0, -20, 0)}},
        secondary={"tail": ("body", 0.1, 1.2)}))
    anims["hit"] = make_action_anim("gralha_tempestade", "hit", {"body": {"rotation": (-14, 0, 0)}}, 0.08, 0.05, 0.12)
    anims["death"] = make_death_anim(
        {"body": {"rotation": (70, 0, 0)}, "rightWing": {"rotation": (0, 0, 60)}, "leftWing": {"rotation": (0, 0, -60)}}, 0.8)
    anims["idle"] = idle
    anims["move"] = move

    return emit("gralha_tempestade", geo, atlas, anims,
                ["idle", "move", "windup", "attack", "recovery", "hit", "death"])


# =============================================================================
# 2) HARPIA DO PENHASCO
# =============================================================================
def build_harpia_penhasco_bb():
    rng = random.Random(9002)
    geo = Geo("geometry.fendas.harpia_penhasco", 4, 5, (0, 1.8, 0))
    atlas = Atlas(with_glow=True, start=256)
    STONE_SKIN = art_mobs.STONE
    skin = outlined(speckle(rng, STONE_SKIN, GULL_GREY, 0.14, 0.06), OUTLINE, 1, "tb")

    root = geo.bone("root", pivot=(0, 0, 0))

    def bird_leg(side, pivot):
        sx = -1 if side == "right" else 1
        leg = geo.bone(f"{side}Leg", "root", pivot=pivot)
        geo.cube(leg, atlas, (pivot[0] - 1.5, pivot[1] - 5, pivot[2] - 1.5), (3, 5, 3), {"all": skin})
        knee = geo.bone(f"{side}Knee", f"{side}Leg", pivot=(pivot[0], pivot[1] - 5, pivot[2] - 1), rotation=(-55, 0, 0))
        geo.cube(knee, atlas, (pivot[0] - 1.3, pivot[1] - 10, pivot[2] - 3), (2.6, 5, 3), {"all": skin})
        foot = geo.bone(f"{side}Foot", f"{side}Knee", pivot=(pivot[0], pivot[1] - 10, pivot[2] - 4.5))
        geo.cube(foot, atlas, (pivot[0] - 2.5, pivot[1] - 11, pivot[2] - 7), (5, 2, 6), {"all": solid(rng, GOLD, 0.06)})
        for i in range(3):  # garras -- detalhe nas pontas do pe
            geo.cube(foot, atlas, (pivot[0] - 2.2 + i * 2, pivot[1] - 11.4, pivot[2] - 7.8), (0.6, 0.6, 1),
                     {"all": solid(rng, GOLD_D, 0.08)})
        return leg
    bird_leg("right", (-2.5, 13, 0))
    bird_leg("left", (2.5, 13, 0))

    body = geo.bone("body", "root", pivot=(0, 15, 0))
    geo.cube(body, atlas, (-3.5, 13, -2.5), (7, 10, 5), {"all": skin})
    chest = geo.bone("chest", "body", pivot=(0, 18, -2.5))
    geo.cube(chest, atlas, (-3, 15, -3.2), (6, 6, 1.2), {"all": solid(rng, shade(GULL_GREY, 1.05))})
    geo.cube(body, atlas, (-3.8, 13, 1.5), (7.6, 7, 2), {"all": feather_rows(rng, STONE_SKIN, GULL_DARK, 3)}, inflate=0.1)  # dorso emplumado

    head = geo.bone("head", "body", pivot=(0, 23, -2))
    FACE_SKIN = shade(STONE_SKIN, 1.05)
    face = overlay(solid(rng, FACE_SKIN, 0.05),
                    two_eyes_glow(CYAN_GLOW, gap=0.26, eye_w=0.12, eye_h=0.18, eye_y=0.46))
    geo.cube(head, atlas, (-3, 22, -5), (6, 6, 6), {"north": face, "all": solid(rng, FACE_SKIN, 0.05)},
             glow_faces={"north": two_eyes_glow(CYAN_GLOW, gap=0.26, eye_w=0.12, eye_h=0.18, eye_y=0.46), "all": TRANSPARENT})
    geo.cube(head, atlas, (-3.2, 22, -1.5), (6.4, 5, 1), {"all": feather_rows(rng, STONE_SKIN, GULL_DARK, 2)}, inflate=0.08)  # placa pos-craneo
    for dx in (-2.2, 0, 2.2):
        geo.cube(head, atlas, (dx - 0.4, 27.6, -4.5), (0.8, 2.6, 1), {"all": solid(rng, GOLD, 0.06)}, rotation=(0, 0, dx * 5))

    rwing = layered_wing_local(geo, atlas, "body", "right", (-3.5, 20, 1), feather_rows(rng, STONE_SKIN, GULL_DARK, 3),
                        feather_rows(rng, STONE_SKIN, GULL_DARK, 4), feather_rows(rng, GULL_GREY, STONE_D, 4),
                        cov_size=(5, 8, 1.4), sec_size=(7, 9, 1.3), n_primaries=4, prim_len=10, prim_w=3, fan=30,
                        base_rot=(0, 24, 8))
    # v0.11.1: a asa unica lia como bug -- harpia ganha as duas asas (esquerda um pouco menor/rasgada)
    lwing = layered_wing_local(geo, atlas, "body", "left", (3.5, 20, 1), feather_rows(rng, STONE_SKIN, GULL_DARK, 3),
                        feather_rows(rng, STONE_SKIN, GULL_DARK, 4), feather_rows(rng, GULL_GREY, STONE_D, 4),
                        cov_size=(5, 8, 1.4), sec_size=(6, 8, 1.3), n_primaries=3, prim_len=9, prim_w=3, fan=26,
                        base_rot=(0, 24, 8))
    for wing, sx in ((rwing, -1), (lwing, 1)):
        geo.cube(wing, atlas, (sx * 3.6 - (1.6 if sx > 0 else 0), 21, 0.6), (1.6, 1.6, 2.6),
                 {"all": feather_rows(rng, GULL_GREY, STONE_D, 2)}, inflate=0.1)  # tufo de coberteira
    tail = geo.bone("tail", "body", pivot=(0, 15, 2.5))
    for i, ang in enumerate((-14, 0, 14)):
        geo.cube(tail, atlas, (-0.6, 14, 2.5), (1.2, 1, 5), {"all": feather_rows(rng, STONE_SKIN, GULL_DARK, 2)},
                 rotation=(72, ang, 0))

    claw = arm_bone(geo, atlas, "body", "left", (3.5, 20, 0), (2.4, 8, 2.4), (2.6, 5, 2.6),
                     solid(rng, FACE_SKIN, 0.05), solid(rng, GOLD, 0.06))
    geo.cube(claw, atlas, (1.5, 9, -1.5), (3, 3, 4), {"all": solid(rng, GOLD_D, 0.08)})  # garra
    geo.cube(body, atlas, (-5.2, 17, -1), (1.6, 5, 2), {"all": solid(rng, shade(STONE_SKIN, 0.75))})  # braco atrofiado

    idle = kf_clip({
        "root": {"position": ((0, 3.5, 0), 0.0)},
        "rightWing": {"rotation": ((0, 12, 0), 0.0)},
        "leftWing": {"rotation": ((0, -12, 0), 0.0)},
        "rightWingTip": {"rotation": ((0, 8, 0), 0.1)},
        "leftWingTip": {"rotation": ((0, -8, 0), 0.1)},
        "head": {"rotation": ((0, 12, 0), 0.0)},
        "tail": {"rotation": ((4, 0, 0), 0.2)},
    }, length=2.4, n=10)
    move = kf_clip({
        "body": {"rotation": ((10, 0, 0), 0.0)},
        "rightWing": {"rotation": ((0, 30, 0), 0.0)},
        "leftWing": {"rotation": ((0, -30, 0), 0.0)},
        "rightWingTip": {"rotation": ((0, 14, 0), 0.1)},
        "leftWingTip": {"rotation": ((0, -14, 0), 0.1)},
    }, length=0.5, n=8)

    anims = {}
    anims.update(std_wu_atk_rec(
        "harpia_penhasco",
        {"leftArm": {"rotation": (-70, 0, 0)}, "rightWing": {"rotation": (0, -10, 0)}},
        {"leftArm": {"rotation": (40, 0, 0)}, "body": {"rotation": (12, 20, 0)}},
        {"leftArm": {"rotation": (0, 0, 0)}}))
    anims["windup_dive"] = make_action_anim("harpia_penhasco", "windup_dive", {"rightWing": {"rotation": (0, 0, -20)}, "head": {"rotation": (-20, 0, 0)}}, 0.9, 0.0, 0.05)
    anims["attack_dive"] = make_action_anim("harpia_penhasco", "attack_dive", {"body": {"rotation": (55, 0, 0)}, "leftArm": {"rotation": (-80, 0, 0)}}, 0.08, 0.1, 0.08)
    anims["hit"] = make_action_anim("harpia_penhasco", "hit", {"body": {"rotation": (-10, 0, 0)}}, 0.08, 0.05, 0.12)
    anims["death"] = make_death_anim({"rightWing": {"rotation": (0, 70, 0)}, "body": {"rotation": (0, 0, 90)}}, 1.0)
    anims["idle"] = idle
    anims["move"] = move

    return emit("harpia_penhasco", geo, atlas, anims,
                ["idle", "move", "windup", "attack", "recovery", "windup_dive", "attack_dive", "hit", "death"])


# =============================================================================
# 3) SENTINELA DE MARMORE
# =============================================================================
def build_sentinela_marmore_bb():
    rng = random.Random(9004)
    geo = Geo("geometry.fendas.sentinela_marmore", 5, 5, (0, 2.0, 0))
    atlas = Atlas(with_glow=True, start=256)
    marble = outlined(speckle(rng, STONE, STONE_D, 0.1, 0.05), OUTLINE, 1, "t")
    crack = overlay(marble, lambda x, y, w_, h_: shade(GOLD, 0.9) if (x * 5 + y * 3) % 11 == 0 else None)
    gold_trim = speckle(rng, GOLD, GOLD_D, 0.1, 0.05)

    root = geo.bone("root", pivot=(0, 0, 0))
    pedestal = geo.bone("pedestal", "root", pivot=(0, 1, 0))
    geo.cube(pedestal, atlas, (-4.5, 0, -4.5), (9, 2, 9), {"all": solid(rng, STONE_D, 0.05)})
    geo.cube(pedestal, atlas, (-5, 1.8, -5), (10, 0.6, 10), {"all": gold_trim})
    body = geo.bone("body", "pedestal", pivot=(0, 11, 0))
    geo.cube(body, atlas, (-6.5, 2, -5.5), (13, 16, 11), {"all": crack},
             glow_faces={"north": two_eyes_glow(GOLD, gap=0.27, eye_w=0.14, eye_h=0.18, eye_y=0.76), "all": TRANSPARENT})
    geo.cube(body, atlas, (-7.2, 15, -6), (6, 5, 6), {"all": solid(rng, STONE, 0.05)})
    geo.cube(body, atlas, (-7.4, 16.4, -6.2), (6.4, 1.4, 6.4), {"all": gold_trim}, inflate=0.04)
    geo.cube(body, atlas, (-6.8, 2.2, -5.7), (13.6, 2.2, 11.4), {"all": gold_trim}, inflate=0.05)
    geo.cube(body, atlas, (-6.7, 17, -5.8), (13.4, 1, 11.6), {"all": gold_trim})
    for i, dx in enumerate((-4.5, -1.5, 1.5, 4.5)):
        geo.cube(body, atlas, (dx - 0.4, 4, -5.8), (0.8, 10, 0.3), {"all": TRANSPARENT},
                 glow_faces={"all": lambda x, y, w_, h_: with_alpha(GOLD, 120 if y % 3 == 0 else 0)})

    def arm(side, big):
        sx = -1 if side == "right" else 1
        sz = (6, 18, 6) if big else (5.6, 17, 5.6)
        a = arm_bone(geo, atlas, "body", side, (sx * 9, 16, 0), sz, (0, 0, 0), marble, marble)
        fw = 6.6 if big else 5
        geo.cube(a, atlas, (sx * 9 - (0 if sx > 0 else fw), 16 - sz[1] - 3, -fw / 2), (fw, 3, fw), {"all": solid(rng, STONE_D, 0.05)})
        geo.cube(a, atlas, (sx * 9 - (0 if sx > 0 else fw + 0.3), 16 - 4, -fw / 2 - 0.3), (fw + 0.6, 1.4, fw + 0.6), {"all": gold_trim})
        return a
    arm("right", True)
    arm("left", False)
    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-3.2, 2, 0), (3.5, 7, 3.5), (3, 7, 3), (4.5, 2, 6),
                     marble, marble, solid(rng, STONE_D, 0.05), None, 0)
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (3.2, 2, 0), (3.5, 7, 3.5), (3, 7, 3), (4.5, 2, 6),
                     marble, marble, solid(rng, STONE_D, 0.05), None, 0)
    geo.cube(body, atlas, (-3.8, 2.4, -2.5), (2.4, 1, 2.6), {"all": gold_trim})
    geo.cube(body, atlas, (1.4, 2.4, -2.5), (2.4, 1, 2.6), {"all": gold_trim})
    # pilares ornamentais nos 4 cantos do pedestal (quebra a leitura "bloco liso")
    for sx, sz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        geo.cube(pedestal, atlas, (sx * 4.5 - (1.2 if sx > 0 else 0), 0, sz * 4.5 - (1.2 if sz > 0 else 0)),
                 (1.2, 3, 1.2), {"all": gold_trim}, inflate=0.02)
    # placas de ombro adicionais (frontal, quebra retangulo do torso)
    geo.cube(body, atlas, (-6.9, 15.2, -5.8), (13.8, 0.8, 11.6), {"all": solid(rng, STONE, 0.04)})
    # cristais fendidos saindo das costas (silhueta organica, nao so geometrico)
    for i, (dx, ang) in enumerate(((-3, -10), (0, 0), (3, 10))):
        geo.cube(body, atlas, (dx - 0.5, 12, 5.4), (1, 4 + i, 0.6), {"all": TRANSPARENT}, inflate=0.03,
                 glow_faces={"all": lambda x, y, w_, h_: with_alpha(GOLD, 90)}, rotation=(10, 0, ang))

    idle = kf_clip({"body": {"rotation": ((2, 0, 0), 0.0)}}, length=2.6, n=6)
    move = kf_clip({"body": {"rotation": ((6, 0, 0), 0.0)}}, length=1.0, n=6)
    anims = {}
    anims.update(std_wu_atk_rec(
        "sentinela_marmore", {"rightArm": {"rotation": (-130, 0, 0)}, "leftArm": {"rotation": (-130, 0, 0)}},
        {"rightArm": {"rotation": (40, 0, 0)}, "leftArm": {"rotation": (40, 0, 0)}}, {},
        w_t=(0.9, 0.0, 0.05), a_t=(0.1, 0.1, 0.1), r_t=(0.05, 0.0, 0.8)))
    anims["hit"] = make_action_anim("sentinela_marmore", "hit", {"body": {"rotation": (-5, 0, 0)}}, 0.08, 0.05, 0.1)
    anims["death"] = make_death_anim({"body": {"rotation": (0, 0, 90)}, "rightArm": {"rotation": (-30, 0, 0)}}, 1.0)
    anims["idle"] = idle
    anims["move"] = move
    return emit("sentinela_marmore", geo, atlas, anims,
                ["idle", "move", "windup", "attack", "recovery", "hit", "death"])


# =============================================================================
# 4) ATIRADOR DE QUARTZO
# =============================================================================
def build_atirador_quartzo_bb():
    rng = random.Random(9005)
    geo = Geo("geometry.fendas.atirador_quartzo", 4, 5, (0, 1.8, 0))
    atlas = Atlas(with_glow=True, start=256)
    quartz = outlined(speckle(rng, QUARTZ, STONE, 0.12, 0.05), OUTLINE, 1, "t")
    quartz_shard = lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 70)

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 12, 0))
    geo.cube(body, atlas, (-3.5, 8, -2.5), (7, 12, 5), {"all": quartz})
    geo.cube(body, atlas, (-3.8, 8.3, -2.8), (7.6, 4, 0.6), {"all": solid(rng, shade(QUARTZ, 0.85), 0.04)})
    geo.cube(body, atlas, (-1, 13, -3.1), (2, 2, 0.4), {"all": TRANSPARENT},
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 210)})
    for i, (dx, dy) in enumerate(((-3.8, 14), (3.3, 14), (-3.5, 9), (3.2, 9))):
        geo.cube(body, atlas, (dx, dy, -1.5), (0.6, 2.2, 3), {"all": TRANSPARENT}, inflate=0.04,
                 glow_faces={"all": quartz_shard}, rotation=(0, 0, 14 if dx < 0 else -14))

    head = geo.bone("head", "body", pivot=(0, 20, -1))
    face = overlay(solid(rng, QUARTZ, 0.04),
                    lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 200) if (abs(x / max(1, w_ - 1) - 0.5) < 0.1 and abs(y / max(1, h_ - 1) - 0.46) < 0.1) else None)
    geo.cube(head, atlas, (-3, 18, -3.5), (6, 7, 6), {"north": face, "all": quartz},
             glow_faces={"north": glow_box(CYAN_GLOW, cx=0.5, cy=0.46, rw=0.1, rh=0.1), "all": TRANSPARENT})
    for ang in (-20, 20):
        spike = geo.bone(f"headSpike{ang}", "head", pivot=(0, 25, -2), rotation=(-20, ang, 0))
        geo.cube(spike, atlas, (-0.4, 25, -2.4), (0.8, 2.6, 0.8), {"all": TRANSPARENT}, inflate=0.02,
                 glow_faces={"all": quartz_shard})

    arm_bone(geo, atlas, "body", "left", (3.5, 19, 0), (2, 8, 2), (1.8, 3, 1.8), quartz, quartz)
    bow = geo.bone("rightArm", "body", pivot=(-3.5, 19, 0))
    for i, (dy, ang) in enumerate(((0, -20), (-6, 0), (-12, 20))):
        geo.cube(bow, atlas, (-5, 19 + dy - 3, -1), (2, 6, 2), {"all": outlined(quartz, CYAN_GLOW, 1, "l")}, rotation=(0, 0, ang))
    quiver = geo.bone("quiver", "body", pivot=(2, 17, 2))
    geo.cube(quiver, atlas, (0.5, 13, 1), (3, 6, 2), {"all": solid(rng, shade(STONE, 0.7), 0.05)}, rotation=(10, 0, 10))
    for i in range(3):
        geo.cube(quiver, atlas, (0.8 + i * 0.8, 18, 1.3), (0.5, 3, 0.5), {"all": TRANSPARENT}, inflate=0.02,
                 glow_faces={"all": quartz_shard})

    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-1.8, 8, 0), (2, 6, 2), (1.8, 6, 1.8), (2.2, 1.5, 3),
                     quartz, quartz, solid(rng, STONE_D, 0.05), None, 0)
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (1.8, 8, 0), (2, 6, 2), (1.8, 6, 1.8), (2.2, 1.5, 3),
                     quartz, quartz, solid(rng, STONE_D, 0.05), None, 0)
    for sx in (-1, 1):  # ombreira de quartzo -- outer layer
        geo.cube(body, atlas, (sx * 3.5 - (3.4 if sx > 0 else 0), 18.5, -2.8), (3.4, 2.2, 5.6), {"all": quartz}, inflate=0.06)
    geo.cube(body, atlas, (-3.8, 8, 1.6), (7.6, 3, 1), {"all": solid(rng, shade(QUARTZ, 0.75), 0.05)})  # capa curta nas costas
    for i in range(2):  # fivelas no peito (detalhe pequeno)
        geo.cube(body, atlas, (-0.6 + i * 1.2, 11, -2.9), (0.5, 0.5, 0.3), {"all": solid(rng, GOLD, 0.06)})
    for dy in (16, 9):  # cristais adicionais na cintura/peito (silhueta mais organica)
        geo.cube(body, atlas, (-0.4, dy, -3.2), (0.8, 1.6, 0.4), {"all": TRANSPARENT}, inflate=0.03,
                 glow_faces={"all": quartz_shard})
    geo.cube(head, atlas, (-3.3, 18, -3.8), (0.6, 7, 0.6), {"all": quartz}, inflate=0.02)  # friso lateral da cabeca
    geo.cube(head, atlas, (2.7, 18, -3.8), (0.6, 7, 0.6), {"all": quartz}, inflate=0.02)
    geo.cube(head, atlas, (-1.5, 25, -3.7), (3, 0.6, 0.6), {"all": solid(rng, GOLD, 0.06)})  # diadema

    idle = kf_clip({"root": {"position": ((0, 1.3, 0), 0.0)}, "quiver": {"rotation": ((2, 0, 0), 0.2)}}, length=2.2, n=6)
    move = kf_clip({"body": {"rotation": ((8, 0, 0), 0.0)}}, length=0.8, n=6)
    anims = {}
    anims["windup_charge"] = make_action_anim("atirador_quartzo", "windup_charge", {"rightArm": {"rotation": (0, 0, -10)}}, 0.8, 0.0, 0.05)
    anims["attack_shoot"] = make_action_anim("atirador_quartzo", "attack_shoot", {"rightArm": {"rotation": (0, 0, 14)}}, 0.05, 0.05, 0.1)
    anims["recovery_reload"] = make_action_anim("atirador_quartzo", "recovery_reload", {"body": {"rotation": (-4, 0, 0)}}, 0.05, 0.0, 0.6)
    anims["hit"] = make_action_anim("atirador_quartzo", "hit", {"body": {"rotation": (-8, 0, 0)}}, 0.08, 0.05, 0.1)
    anims["death"] = make_death_anim({"body": {"rotation": (0, 0, 90)}}, 0.7)
    anims["idle"] = idle
    anims["move"] = move
    return emit("atirador_quartzo", geo, atlas, anims,
                ["idle", "move", "windup_charge", "attack_shoot", "recovery_reload", "hit", "death"])


# =============================================================================
# 5) ESCAVADOR AUTOMATO
# =============================================================================
def build_escavador_automato_bb():
    rng = random.Random(9006)
    geo = Geo("geometry.fendas.escavador_automato", 5, 6, (0, 2.3, 0))
    atlas = Atlas(with_glow=True, start=256)
    marble = outlined(speckle(rng, STONE, STONE_D, 0.1, 0.05), OUTLINE, 1, "t")
    copper = speckle(rng, COPPER_OX, shade(COPPER_OX, 0.8), 0.14, 0.06)
    rivet = solid(rng, shade(GOLD_D, 0.8), 0.05)

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 13, 0))
    geo.cube(body, atlas, (-7, 2, -6), (14, 17, 12), {"all": marble},
             glow_faces={"north": lambda x, y, w_, h_: (with_alpha(GOLD, 200) if (abs(x / max(1, w_ - 1) - 0.27) < 0.09 and abs(y / max(1, h_ - 1) - 0.76) < 0.09) else (0, 0, 0, 0)), "all": TRANSPARENT})
    geo.cube(body, atlas, (3, 15, -6.5), (7, 6, 7), {"all": copper}, inflate=0.15)
    geo.cube(body, atlas, (-7.3, 15, -6.5), (3.6, 5.6, 6.6), {"all": copper}, inflate=0.08)
    geo.cube(body, atlas, (-7.3, 2.3, -6.3), (14.6, 3, 12.6), {"all": copper}, inflate=0.1)
    for i in range(4):
        geo.cube(body, atlas, (-5 + i * 3.3, 10, -6.4), (0.6, 0.6, 0.4), {"all": rivet})
    geo.cube(body, atlas, (-7.1, 18.6, -6.2), (14.2, 1.2, 12.4), {"all": copper})

    arm_bone(geo, atlas, "body", "right", (-8.5, 18, 0), (7, 19, 7), (0, 0, 0), marble, marble)
    arm_bone(geo, atlas, "body", "left", (8.5, 18, 0), (7, 19, 7), (0, 0, 0), marble, marble)
    weapon = geo.bone("weapon", "rightArm", pivot=(-8.5, 10, 0))
    geo.cube(weapon, atlas, (-9.5, -12, -1), (2, 22, 2), {"all": solid(rng, shade(COPPER_OX, 0.7), 0.05)})
    geo.cube(weapon, atlas, (-10, -14.4, -1.4), (3, 3, 3), {"all": copper}, inflate=0.05)
    for i in range(4):
        ang = i * 90
        rad = math.radians(ang)
        tx = -8.5 + 1.8 * math.cos(rad)
        tz = -1.4 + 1.8 * math.sin(rad)
        geo.cube(weapon, atlas, (tx - 0.4, -14.8, tz - 0.4), (0.8, 1.6, 0.8), {"all": solid(rng, STONE, 0.04)}, rotation=(0, ang, 0))
    geo.cube(weapon, atlas, (-12.5, -14, -0.5), (6, 4, 1), {"all": TRANSPARENT},
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(GOLD, 220)})

    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-3.5, 2, 0), (4, 8, 4), (3.6, 7, 3.6), (5, 2, 7),
                     marble, marble, solid(rng, STONE_D, 0.05), None, 0)
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (3.5, 2, 0), (4, 8, 4), (3.6, 7, 3.6), (5, 2, 7),
                     marble, marble, solid(rng, STONE_D, 0.05), None, 0)
    geo.cube(body, atlas, (-5.8, 5.5, -2.3), (4.6, 1.4, 4.6), {"all": copper}, inflate=0.04)
    geo.cube(body, atlas, (1.2, 5.5, -2.3), (4.6, 1.4, 4.6), {"all": copper}, inflate=0.04)
    # duto/exaustao nas costas (2 segmentos tapered) -- silhueta de maquina, nao bloco liso
    pipe = geo.bone("pipe", "body", pivot=(0, 19, 6))
    geo.cube(pipe, atlas, (-1.4, 16, 6), (2.8, 5, 2.8), {"all": copper}, inflate=0.03)
    geo.cube(pipe, atlas, (-1, 20.5, 6.2), (2, 2.5, 2), {"all": TRANSPARENT},
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(GOLD, 160)})
    # valvula no peito + rebites extras
    geo.cube(body, atlas, (-1.6, 12, -6.5), (3.2, 3.2, 0.5), {"all": copper}, inflate=0.04)
    for i in range(3):
        geo.cube(body, atlas, (-5 + i * 3.3, 16, -6.4), (0.6, 0.6, 0.4), {"all": rivet})
    geo.cube(body, atlas, (-7.3, 8, -6.3), (14.6, 1, 12.6), {"all": copper}, inflate=0.06)  # faixa de cintura adicional

    idle = kf_clip({"body": {"rotation": ((2, 0, 0), 0.0)}, "weapon": {"rotation": ((3, 0, 0), 0.2)}}, length=2.4, n=6)
    move = kf_clip({"body": {"rotation": ((6, 0, 0), 0.0)}}, length=1.0, n=6)
    anims = {}
    anims.update(std_wu_atk_rec(
        "escavador_automato", {"weapon": {"rotation": (0, 0, -8)}}, {"rightArm": {"rotation": (-50, 0, 0)}}, {},
        w_t=(0.6, 0.0, 0.05), a_t=(0.1, 0.1, 0.08), r_t=(0.05, 0.0, 0.5)))
    anims["windup_charge"] = make_action_anim("escavador_automato", "windup_charge", {"body": {"rotation": (0, 0, 0)}, "weapon": {"rotation": (-20, 0, 0)}}, 0.8, 0.0, 0.05)
    anims["attack_charge"] = make_action_anim("escavador_automato", "attack_charge", {"body": {"position": (0, 0, -3)}}, 0.1, 0.1, 0.1)
    anims["hit"] = make_action_anim("escavador_automato", "hit", {"body": {"rotation": (-5, 0, 0)}}, 0.08, 0.05, 0.1)
    anims["death"] = make_death_anim({"body": {"rotation": (0, 0, 80)}}, 1.0)
    anims["idle"] = idle
    anims["move"] = move
    return emit("escavador_automato", geo, atlas, anims,
                ["idle", "move", "windup", "attack", "recovery", "windup_charge", "attack_charge", "hit", "death"])


# =============================================================================
# 6) ZANGAO CELESTIAL
# =============================================================================
def compound_eyes(glow, gap=0.28, eye_w=0.22, eye_h=0.3, eye_y=0.42, cell=0.045):
    def f(x, y, w_, h_):
        fx = x / max(1, w_ - 1)
        fy = y / max(1, h_ - 1)
        for cxf in (gap, 1 - gap):
            if abs(fx - cxf) < eye_w and abs(fy - eye_y) < eye_h:
                gx = int(fx / cell) % 2
                gy = int(fy / cell) % 2
                a = 235 if (gx + gy) % 2 == 0 else 150
                return with_alpha(glow, a)
        return (0, 0, 0, 0)
    return f


def build_zangao_celestial_bb():
    rng = random.Random(9008)
    geo = Geo("geometry.fendas.zangao_celestial", 3, 3, (0, 1.0, 0))
    atlas = Atlas(with_glow=True, start=256)
    carapace = outlined(speckle(rng, AMBER, AMBER_D, 0.12, 0.06), OUTLINE, 1, "tb")
    band = speckle(rng, shade(AMBER_D, 1.2), AMBER_D, 0.1, 0.05)

    root = geo.bone("root", pivot=(0, 0, 0))
    thorax = geo.bone("thorax", "root", pivot=(0, 10, -1))
    geo.cube(thorax, atlas, (-2.5, 8, -3.5), (5, 4, 7), {"all": carapace})
    geo.cube(thorax, atlas, (-2.7, 8.2, -3.7), (5.4, 1, 1), {"all": band})
    abdomen = geo.bone("abdomen", "thorax", pivot=(0, 9, 4), rotation=(8, 0, 0))
    geo.cube(abdomen, atlas, (-2, 7, 4), (4, 4, 6), {"all": carapace})
    for i in range(3):
        geo.cube(abdomen, atlas, (-2.1, 7.3 + i * 1.3, 4), (4.2, 0.5, 6.2), {"all": band})
    head = geo.bone("head", "thorax", pivot=(0, 10, -4))
    geo.cube(head, atlas, (-1.5, 8.5, -7), (3, 3, 4), {"all": TRANSPARENT},
             glow_faces={"all": compound_eyes(CRYSTAL_V, gap=0.3, eye_w=0.22, eye_h=0.3, eye_y=0.5)})
    geo.cube(head, atlas, (-1.5, 8.5, -7), (3, 3, 4), {"all": carapace})
    for sx in (-1, 1):
        ant = geo.bone(f"ant{'r' if sx > 0 else 'l'}", "head", pivot=(sx * 0.8, 11.5, -6.5), rotation=(-30, 0, sx * -15))
        geo.cube(ant, atlas, (sx * 0.8 - 0.25, 11.5, -6.8), (0.5, 2.2, 0.5), {"all": solid(rng, AMBER_D, 0.05)})

    for i, (sxm, sym) in enumerate(((-1, 1), (1, 1), (-1, -1), (1, -1))):
        wing = geo.bone(f"wing{i}", "thorax", pivot=(sxm * 1.5, 11.5, -0.5 + sym * 1.5), rotation=(sym * 10, 0, sxm * 20))
        geo.cube(wing, atlas, (sxm * 1.5 - (2 if sxm > 0 else 0), 11.3, -0.5 + sym * 1.5 - 1.5), (4, 0.5, 3),
                 {"all": lambda x, y, w_, h_: with_alpha(CRYSTAL_V, 60)}, glow_faces={"all": lambda x, y, w_, h_: with_alpha(CRYSTAL_V, 90)})

    for i, (ang,) in enumerate(((-40,), (0,), (40,))):
        for sx in (-1, 1):
            leg = geo.bone(f"leg{i}{'r' if sx>0 else 'l'}", "thorax", pivot=(sx * 2, 8.5, -2 + i * 2), rotation=(0, 0, sx * -30))
            geo.cube(leg, atlas, (sx * 2 - (1 if sx > 0 else 0), 5.5, -2.3 + i * 2), (1, 3, 0.6), {"all": solid(rng, AMBER_D, 0.05)})
            knee = geo.bone(f"legKnee{i}{'r' if sx>0 else 'l'}", f"leg{i}{'r' if sx>0 else 'l'}",
                             pivot=(sx * 2, 5.5, -2.3 + i * 2), rotation=(0, 0, sx * 20))
            geo.cube(knee, atlas, (sx * 2 - (0.8 if sx > 0 else 0), 4, -2.5 + i * 2), (0.8, 2, 0.5), {"all": solid(rng, shade(AMBER_D, 0.65), 0.04)})

    stinger = geo.bone("stinger", "abdomen", pivot=(0, 7.5, 10))
    geo.cube(stinger, atlas, (-0.5, 6.5, 10), (1, 1, 3.5), {"all": solid(rng, shade(AMBER_D, 0.7), 0.04)})
    mand_l = geo.bone("mandL", "head", pivot=(-1.2, 9, -7.2), rotation=(0, -20, 0))
    geo.cube(mand_l, atlas, (-1.8, 8.6, -8), (0.7, 0.6, 1), {"all": solid(rng, shade(AMBER_D, 0.6), 0.04)})
    mand_r = geo.bone("mandR", "head", pivot=(1.2, 9, -7.2), rotation=(0, 20, 0))
    geo.cube(mand_r, atlas, (1.1, 8.6, -8), (0.7, 0.6, 1), {"all": solid(rng, shade(AMBER_D, 0.6), 0.04)})
    for i, wname in enumerate(("wing0", "wing1", "wing2", "wing3")):  # nervuras na membrana da asa
        wb = geo.bones[[b["name"] for b in geo.bones].index(wname)]
        sxm = 1 if "0" in wname or "1" in wname else -1
        geo.cube(wb, atlas, (-1, 11.4, -1), (2, 0.2, 2.6), {"all": lambda x, y, w_, h_: with_alpha(CRYSTAL_V, 130)}, inflate=0.01)
    geo.cube(thorax, atlas, (2.6, 9, -2.5), (0.8, 2, 4), {"all": carapace}, inflate=0.02)  # placa lateral direita
    geo.cube(thorax, atlas, (-3.4, 9, -2.5), (0.8, 2, 4), {"all": carapace}, inflate=0.02)  # placa lateral esquerda

    idle = kf_clip({
        "root": {"position": ((0, 0.7, 0), 0.0)},
        "wing0": {"rotation": ((0, 0, 25), 0.0)}, "wing1": {"rotation": ((0, 0, -25), 0.0)},
        "wing2": {"rotation": ((0, 0, 25), 0.06)}, "wing3": {"rotation": ((0, 0, -25), 0.06)},
        "antr": {"rotation": ((6, 0, 0), 0.3)}, "antl": {"rotation": ((6, 0, 0), 0.35)},
    }, length=0.18, n=6)
    move = kf_clip({"thorax": {"rotation": ((8, 0, 0), 0.0)}}, length=0.3, n=6)
    anims = {}
    anims["windup_sting"] = make_action_anim("zangao_celestial", "windup_sting", {"abdomen": {"rotation": (-20, 0, 0)}}, 0.5, 0.0, 0.05)
    anims["attack_sting"] = make_action_anim("zangao_celestial", "attack_sting", {"abdomen": {"rotation": (20, 0, 0)}}, 0.08, 0.05, 0.07)
    anims["hit"] = make_action_anim("zangao_celestial", "hit", {"thorax": {"rotation": (0, 0, 20)}}, 0.05, 0.05, 0.1)
    anims["death"] = make_death_anim({"thorax": {"rotation": (0, 720, 0)}, "root": {"position": (0, -5, 0)}}, 0.4)
    anims["idle"] = idle
    anims["move"] = move
    return emit("zangao_celestial", geo, atlas, anims,
                ["idle", "move", "windup_sting", "attack_sting", "hit", "death"])


# =============================================================================
# 7) GUARDIA DO FAVO
# =============================================================================
def crystal_facet(glow, rim, alpha=200):
    def f(x, y, w_, h_):
        fx = x / max(1, w_ - 1)
        fy = y / max(1, h_ - 1)
        if fx < 0.12 or fx > 0.88 or fy < 0.12 or fy > 0.88:
            return (0, 0, 0, 0)
        band = int(((fx - 0.5) + (fy - 0.5)) * 10) % 2
        a = alpha if band == 0 else int(alpha * 0.65)
        return with_alpha(glow, a)
    return f


def build_guardia_favo_bb():
    rng = random.Random(9009)
    geo = Geo("geometry.fendas.guardia_favo", 5, 5, (0, 2.0, 0))
    atlas = Atlas(with_glow=True, start=256)
    carapace = outlined(speckle(rng, AMBER_D, shade(AMBER_D, 0.7), 0.1, 0.05), OUTLINE, 1, "t")
    plate = outlined(speckle(rng, shade(AMBER, 0.85), AMBER_D, 0.14, 0.06), OUTLINE, 1, "tb")
    plate_d = speckle(rng, AMBER_D, shade(AMBER_D, 0.55), 0.16, 0.06)

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 13, 0))
    geo.cube(body, atlas, (-4, 8, -3), (8, 11, 6), {"all": carapace})
    geo.cube(body, atlas, (-4.3, 13.5, -3.3), (8.6, 5.5, 6.6), {"all": plate}, inflate=0.15)
    geo.cube(body, atlas, (-3.6, 8, -2.8), (7.2, 3, 5.6), {"all": plate_d})
    geo.cube(body, atlas, (-1.1, 15, -3.4), (2.2, 2.2, 0.3), {"all": TRANSPARENT},
             glow_faces={"all": crystal_facet(AMBER, AMBER_D, 150)})
    geo.cube(body, atlas, (-4.1, 10, -3.1), (8.2, 1.6, 6.2), {"all": plate_d}, inflate=0.02)

    head = geo.bone("head", "body", pivot=(0, 19, -1))
    geo.cube(head, atlas, (-3, 18, -3.5), (6, 6, 6), {"all": carapace},
             glow_faces={"north": compound_eyes(CRYSTAL_V, gap=0.27, eye_w=0.22, eye_h=0.26, eye_y=0.42), "all": TRANSPARENT})
    geo.cube(head, atlas, (-3.1, 18.5, -3.9), (6.2, 1.6, 0.6), {"all": plate_d})
    geo.cube(head, atlas, (-1.6, 18, -4.3), (3.2, 1.4, 1), {"all": plate_d}, inflate=0.02)
    ant_r = geo.bone("antennaR", "head", pivot=(1.5, 24, -3), rotation=(-30, 0, 10))
    geo.cube(ant_r, atlas, (1, 24, -3.5), (0.6, 4, 0.6), {"all": solid(rng, AMBER_D, 0.05)})
    ant_l = geo.bone("antennaL", "head", pivot=(-1.5, 24, -3), rotation=(-15, 0, -8))
    geo.cube(ant_l, atlas, (-1.6, 24, -3.5), (0.6, 2, 0.6), {"all": solid(rng, shade(AMBER_D, 0.6), 0.05)})

    membrane = lambda x, y, w_, h_: with_alpha(CRYSTAL_V, 55)
    deco_wings = []
    for i, (sxm, sym) in enumerate(((-1, 1), (1, 1))):
        wing = geo.bone(f"decoWing{i}", "body", pivot=(sxm * 3, 18, 3.2), rotation=(0, 0, sxm * 14))
        geo.cube(wing, atlas, (sxm * 3 - (5 if sxm > 0 else 0), 15.5, 3.3), (5, 4, 1), {"all": membrane},
                 glow_faces={"all": lambda x, y, w_, h_: with_alpha(CRYSTAL_V, 60 if (x == 0 or y == 0) else 0)})
        geo.cube(wing, atlas, (sxm * 3 - (3.4 if sxm > 0 else 0), 16.5, 4.1), (3.4, 2.6, 0.5), {"all": membrane})
        deco_wings.append(wing)

    def glove_arm(side):
        sx = -1 if side == "right" else 1
        a = arm_bone(geo, atlas, "body", side, (sx * 5, 17, 0), (3, 7, 3), (3.5, 5.2, 3.5), carapace, plate)
        geo.cube(a, atlas, (sx * 5 - (3.2 if sx > 0 else -0.2), 14, -3.2), (3.4, 3, 6.4), {"all": plate_d})
        gx0 = sx * 5 - (3.5 if sx > 0 else 0)
        geo.cube(a, atlas, (gx0, 17 - 7 - 5.2, -3.5), (3.5, 5, 3.5), {"all": plate_d}, inflate=0.05)
        geo.cube(a, atlas, (gx0 + 0.6, 17 - 7 - 5.2 + 1, -2.9), (2.3, 3, 0.3), {"all": TRANSPARENT},
                 glow_faces={"all": crystal_facet(CRYSTAL_V, AMBER_D, 210)})
        return a
    glove_arm("right")
    glove_arm("left")

    lance = geo.bone("lanceSheath", "body", pivot=(0, 19, 3.6), rotation=(20, 0, 10))
    geo.cube(lance, atlas, (-0.6, 7, 3.2), (1.2, 18, 1.2), {"all": speckle(rng, shade(AMBER_D, 0.65), shade(AMBER_D, 0.45), 0.15, 0.05)})
    geo.cube(lance, atlas, (-1, 14.5, 2.8), (2, 2, 2), {"all": plate})
    geo.cube(lance, atlas, (-0.9, 23.5, 2.9), (1.8, 4, 1.8), {"all": TRANSPARENT}, inflate=0.05,
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(CRYSTAL_V, 190 if y < 2 else 90)})

    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-2, 8, 0), (2.5, 6, 2.5), (2.2, 6, 2.2), (3, 2, 4),
                     carapace, plate, solid(rng, AMBER_D, 0.05), solid(rng, GOLD_D, 0.1), 3)
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (2, 8, 0), (2.5, 6, 2.5), (2.2, 6, 2.2), (3, 2, 4),
                     carapace, plate, solid(rng, AMBER_D, 0.05), solid(rng, GOLD_D, 0.1), 3)

    idle = kf_clip({
        "root": {"position": ((0, 0.6, 0), 0.0)},
        "decoWing0": {"rotation": ((0, 0, 5), 0.0)}, "decoWing1": {"rotation": ((0, 0, -5), 0.0)},
        "antennaR": {"rotation": ((4, 0, 0), 0.2)}, "antennaL": {"rotation": ((4, 0, 0), 0.3)},
    }, length=2.4, n=8)
    move = kf_clip({"body": {"rotation": ((6, 0, 0), 0.0)}}, length=1.0, n=6)
    anims = {}
    anims.update(std_wu_atk_rec(
        "guardia_favo", {"rightArm": {"rotation": (-130, 0, 0)}, "leftArm": {"rotation": (-130, 0, 0)}},
        {"rightArm": {"rotation": (30, 0, 0)}, "leftArm": {"rotation": (30, 0, 0)}}, {},
        w_t=(0.7, 0.0, 0.05), a_t=(0.1, 0.1, 0.1), r_t=(0.05, 0.0, 0.7)))
    anims["windup_charge"] = make_action_anim("guardia_favo", "windup_charge", {"body": {"rotation": (12, 0, 0)}}, 0.5, 0.0, 0.05)
    anims["attack_charge"] = make_action_anim("guardia_favo", "attack_charge", {"body": {"position": (0, 0, -3)}}, 0.1, 0.05, 0.1)
    anims["hit"] = make_action_anim("guardia_favo", "hit", {"body": {"rotation": (-5, 0, 0)}}, 0.08, 0.05, 0.1)
    anims["death"] = make_death_anim({"rightArm": {"rotation": (-20, 0, 0)}, "body": {"rotation": (0, 0, 70)}}, 1.0)
    anims["idle"] = idle
    anims["move"] = move
    return emit("guardia_favo", geo, atlas, anims,
                ["idle", "move", "windup", "attack", "recovery", "windup_charge", "attack_charge", "hit", "death"])


# =============================================================================
# 8) ESPECTRO-DO-VENTO
# =============================================================================
def build_espectro_vento_bb():
    rng = random.Random(9012)
    geo = Geo("geometry.fendas.espectro_vento", 5, 6, (0, 2.0, 0))
    atlas = Atlas(with_glow=True, start=256)
    cloud = vgrad(rng, with_alpha(CLOUD_WHITE, 160), with_alpha(STORM_BLUE, 140), 0.05)
    cloak_outer = ragged_bottom(vgrad(rng, SKY_WHITE, STORM_BLUE, 0.06), 10, 16, 3)
    cloak_inner = ragged_bottom(vgrad(rng, STORM_BLUE, STORM_BLUE_D, 0.06), 8, 13, 3)
    cloak_mid = ragged_bottom(vgrad(rng, shade(SKY_WHITE, 0.9), STORM_BLUE_D, 0.06), 9, 14, 3)

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 14, 0))
    geo.cube(body, atlas, (-4, 7, -3), (8, 14, 6), {"all": cloud})
    hood = geo.bone("hood", "body", pivot=(0, 21, 0))
    geo.cube(hood, atlas, (-3, 18, -3), (6, 6, 6), {"all": TRANSPARENT},
             glow_faces={"north": two_eyes_glow(CYAN_GLOW, gap=0.3, eye_w=0.12, eye_h=0.14, eye_y=0.5), "all": TRANSPARENT})
    geo.cube(hood, atlas, (-3.3, 17.7, -3.3), (6.6, 6.6, 6.6), {"all": with_alpha(STORM_BLUE_D, 170)}, inflate=0.1)
    geo.cube(hood, atlas, (-3.6, 17.5, -3.6), (7.2, 2, 7.2), {"all": with_alpha(SKY_WHITE, 90)}, inflate=0.14)

    cloak_o = geo.bone("cloakOuter", "body", pivot=(0, 16, 3))
    geo.cube(cloak_o, atlas, (-5, 0, 3), (10, 16, 1), {"all": cloak_outer}, inflate=0.2)
    cloak_m = geo.bone("cloakMid", "cloakOuter", pivot=(0, 15, 2.7))
    geo.cube(cloak_m, atlas, (-4.5, 1, 2.7), (9, 14, 1), {"all": cloak_mid}, inflate=0.1)
    cloak_i = geo.bone("cloakInner", "body", pivot=(0, 14, 2.5))
    geo.cube(cloak_i, atlas, (-4, 1, 2.5), (8, 13, 1), {"all": cloak_inner})

    def arm(side):
        sx = -1 if side == "right" else 1
        a = geo.bone(f"{side}Arm", "body", pivot=(sx * 4, 18, 0))
        geo.cube(a, atlas, (sx * 4 - (0 if sx > 0 else 3), 8, -1.5), (3, 10, 3),
                 {"all": with_alpha(SKY_WHITE, 150)})
        hand = geo.bone(f"{side}Hand", f"{side}Arm", pivot=(sx * 4, 8, 0))
        geo.cube(hand, atlas, (sx * 4 - (0 if sx > 0 else 2), 5, -1), (2, 3, 2), {"all": TRANSPARENT},
                 glow_faces={"all": lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 150)})
        return a
    arm("right")
    arm("left")

    tatters = geo.bone("tatters", "body", pivot=(0, 7, 0))
    for i, dx in enumerate((-2.5, -0.8, 0.8, 2.5)):
        geo.cube(tatters, atlas, (dx - 0.8, 3, -1), (1.6, 4, 1), {"all": ragged_bottom(cloud, 1.6, 4, 2)})
    for i, dx in enumerate((-3.2, -1.6, 1.6, 3.2)):  # 2a camada de farrapos (mais curta, na frente)
        geo.cube(tatters, atlas, (dx - 0.6, 4.5, -1.4), (1.2, 2.6, 0.8), {"all": ragged_bottom(cloud, 1.2, 2.6, 1.5)})
    belt = geo.bone("belt", "body", pivot=(0, 8, 0))
    geo.cube(belt, atlas, (-4.2, 7.4, -3.2), (8.4, 1.2, 6.4), {"all": with_alpha(STORM_BLUE_D, 200)}, inflate=0.03)
    for sx in (-1, 1):  # orelhas/abas do capuz
        geo.cube(hood, atlas, (sx * 3 - (1 if sx > 0 else 0), 18.5, -1), (1, 3, 2.4), {"all": with_alpha(STORM_BLUE_D, 150)},
                 rotation=(0, 0, sx * 12), inflate=0.04)
    geo.cube(body, atlas, (-1, 12, -3.2), (2, 2, 0.3), {"all": TRANSPARENT},
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 130)})  # runa peitoral
    for sx in (-1, 1):  # presilhas da manga (cuffs) -- detalhe nos bracos
        geo.cube(body, atlas, (sx * 4.4 - (1 if sx > 0 else 0), 9, -2.5), (1, 0.6, 3), {"all": with_alpha(SKY_WHITE, 120)}, inflate=0.02)
    geo.cube(body, atlas, (-2.6, 19.5, -1.5), (5.2, 1.6, 0.6), {"all": with_alpha(STORM_BLUE_D, 160)})  # colarinho do capuz sobre o peito
    for i, dy in enumerate((11, 9)):  # cintos cruzados -- detalhe adicional na saia do corpo
        geo.cube(body, atlas, (-4.1, dy, -3.1), (8.2, 0.8, 6.2), {"all": with_alpha(STORM_BLUE_D, 140)}, inflate=0.03)
    geo.cube(hood, atlas, (-1, 24, -2.5), (2, 1.6, 2), {"all": with_alpha(SKY_WHITE, 120)}, inflate=0.06)  # topo do capuz pontudo
    geo.cube(body, atlas, (-4.3, 10, -3.3), (8.6, 0.6, 6.6), {"all": with_alpha(STORM_BLUE, 90)}, inflate=0.05)  # vinco extra na tunica

    wisps = geo.bone("wisps", "root", pivot=(0, 14, 0))
    for i in range(5):
        ang = i * 72
        rad = math.radians(ang)
        wx, wz = 5 * math.cos(rad), 5 * math.sin(rad)
        wisp = geo.bone(f"wisp{i}", "wisps", pivot=(wx, 14, wz))
        geo.cube(wisp, atlas, (wx - 0.4, 13.6, wz - 0.4), (0.8, 2.4, 0.8), {"all": TRANSPARENT},
                 glow_faces={"all": lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 110)})

    idle = kf_clip({
        "root": {"position": ((0, 2.8, 0), 0.0)},
        "cloakOuter": {"rotation": ((12, 0, 0), 0.0)},
        "cloakMid": {"rotation": ((10, 0, 0), 0.06)},
        "cloakInner": {"rotation": ((14, 0, 0), 0.12)},
        "hood": {"rotation": ((0, 20, 0), 0.0)},
        "wisps": {"rotation": ((0, 40, 0), 0.0)},
    }, length=2.4, n=10)
    move = kf_clip({"body": {"position": ((0, 0, -3), 0.0)}}, length=1.0, n=6)
    anims = {}
    anims["windup_reach"] = make_action_anim("espectro_vento", "windup_reach", {"rightArm": {"position": (0, 0, 0)}, "rightHand": {"position": (0, -6, 0)}}, 0.9, 0.0, 0.05)
    anims["attack_reach"] = make_action_anim("espectro_vento", "attack_reach", {"rightHand": {"position": (0, -10, -2)}}, 0.1, 0.1, 0.1)
    anims["dissolve"] = make_action_anim("espectro_vento", "dissolve", {"body": {"position": (0, 2, 0)}}, 0.1, 0.2, 0.1)
    anims["reform"] = make_action_anim("espectro_vento", "reform", {"body": {"position": (0, 0, 0)}}, 0.05, 0.0, 0.3)
    anims["hit"] = make_action_anim("espectro_vento", "hit", {"body": {"rotation": (-6, 0, 0)}}, 0.08, 0.05, 0.12)
    anims["death"] = make_death_anim({"body": {"position": (0, 2, 0)}, "cloakOuter": {"rotation": (30, 0, 0)}}, 1.0)
    anims["idle"] = idle
    anims["move"] = move
    return emit("espectro_vento", geo, atlas, anims,
                ["idle", "move", "windup_reach", "attack_reach", "dissolve", "reform", "hit", "death"])


# =============================================================================
# 9) BRISANTE -- guardiao-sentinela cristalino roaming (ja' "absurdamente bom"
# na avaliacao do jogador; mantem a MESMA silhueta/geometria de
# art_mobs.py::build_brisante(), so' reforcando detalhe e trazendo idle/move/
# spin pra keyframes catmullrom (Blockbench passa a ser dono -- ver patch em
# art_mobs.py::build_brisante() que agora honra anim_lib.bb_manifest, igual
# build_zefira(); look/attack continuam procedurais, escritos a parte).
# =============================================================================
def build_brisante_bb():
    rng = random.Random(202)
    geo = Geo("geometry.fendas.brisante", 4, 4, (0, 1.8, 0))
    atlas = Atlas(with_glow=True, start=256)

    root = geo.bone("root", pivot=(0, 0, 0))
    core = geo.bone("core", "root", pivot=(0, 22, 0))
    crystal_fn = vgrad(rng, (170, 230, 245, 230), (80, 170, 220, 230), 0.05)
    geo.cube(core, atlas, (-2.5, 19.5, -2.5), (5, 5, 5), {"all": crystal_fn}, rotation=(45, 45, 0),
             glow_faces={"all": lambda x, y, w_, h_: with_alpha((120, 220, 255), 90 if (x + y) % 3 else 170)})
    geo.cube(core, atlas, (-1.5, 20.5, -1.5), (3, 3, 3), {"all": solid(rng, (210, 245, 255, 210))}, rotation=(20, 20, 20),
             glow_faces={"all": lambda x, y, w_, h_: with_alpha((230, 250, 255), 200)})
    geo.cube(core, atlas, (-0.9, 21.1, -0.9), (1.8, 1.8, 1.8), {"all": TRANSPARENT}, rotation=(10, 40, 10),
             glow_faces={"all": lambda x, y, w_, h_: with_alpha((255, 255, 255), 230)})  # nucleo interno extra -- 3a camada

    transparent = lambda x, y, w_, h_: (0, 0, 0, 0)
    geo.cube(core, atlas, (-2, 21.5, -3.2), (4, 1.4, 1), {"all": transparent},
             glow_faces={"north": eye_slit(rng, CYAN_GLOW, 4, 1.4), "all": transparent})

    stone_fn = speckle(rng, SKY_WHITE, shade(SKY_WHITE, 0.85), 0.12, 0.05)
    stone_fn2 = speckle(rng, shade(SKY_WHITE, 0.92), STORM_BLUE, 0.14, 0.05)

    def ring(idx, radius, n, tilt, speed_phase, shard_fn):
        ring_b = geo.bone(f"ring{idx}", "core", pivot=(0, 22, 0), rotation=(tilt, 0, 0))
        for i in range(n):
            ang = 360 / n * i
            rad = math.radians(ang)
            px, pz = radius * math.cos(rad), radius * math.sin(rad)
            shard = geo.bone(f"ring{idx}_shard{i}", f"ring{idx}", pivot=(px, 22, pz), rotation=(0, -ang, 0))
            geo.cube(shard, atlas, (px - 0.6, 21, pz - 2.2), (1.2, 2.5, 4.4), {"all": shard_fn}, rotation=(0, 0, 20))
        return ring_b
    ring(1, 5.5, 5, 8, 0, stone_fn)
    ring(2, 7.2, 5, -10, 120, stone_fn2)
    ring(3, 4.2, 4, 18, 240, stone_fn)
    # 4 cristais satelite pequenos entre os aneis (quebra o espaco vazio entre ring1/ring2)
    for i in range(4):
        ang = i * 90 + 30
        rad = math.radians(ang)
        px, pz = 6.3 * math.cos(rad), 6.3 * math.sin(rad)
        sat = geo.bone(f"satellite{i}", "core", pivot=(px, 23.5, pz), rotation=(30, ang, 40))
        geo.cube(sat, atlas, (px - 0.4, 23, pz - 0.4), (0.8, 1.8, 0.8), {"all": TRANSPARENT}, inflate=0.02,
                 glow_faces={"all": lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 170)})

    trail = geo.bone("trail", "root", pivot=(0, 18, 0))
    for i in range(6):
        y = 18 - i * 2.4
        s = max(0.6, 2.6 - i * 0.35)
        a = max(40, 200 - i * 28)
        geo.cube(trail, atlas, (-s / 2, y - s, -s / 2), (s, s, s), {"all": vgrad(rng, with_alpha(SKY_WHITE, a), with_alpha(STORM_BLUE, a), 0.08)})
    for i in range(3):  # fragmentos cristalinos extras orbitando a cauda -- quebra cone liso
        ang = i * 120
        rad = math.radians(ang)
        fx, fz = 1.8 * math.cos(rad), 1.8 * math.sin(rad)
        frag = geo.bone(f"trailFrag{i}", "trail", pivot=(fx, 10, fz), rotation=(20, ang, 10))
        geo.cube(frag, atlas, (fx - 0.5, 9, fz - 0.5), (1, 1.6, 1), {"all": TRANSPARENT},
                 glow_faces={"all": lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 140)})
    # 4 lascas cristalinas adicionais presas ao nucleo (quebra silhueta de bloco/anel puro)
    for i in range(4):
        ang = i * 90 + 45
        rad = math.radians(ang)
        sx, sz = 3.6 * math.cos(rad), 3.6 * math.sin(rad)
        shard = geo.bone(f"coreShard{i}", "core", pivot=(sx, 22, sz), rotation=(15, ang, 25))
        geo.cube(shard, atlas, (sx - 0.5, 21, sz - 0.5), (1, 3, 1), {"all": stone_fn2}, inflate=0.02)

    secondary = {"trail": ("core", 0.1, 0.9)}
    idle = kf_clip({
        "root": {"position": ((0, 2.0, 0), 0.0)},
        "core": {"rotation": ((0, 40, 0), 0.0)},
        "trailFrag0": {"rotation": ((0, 20, 0), 0.0)}, "trailFrag1": {"rotation": ((0, 20, 0), 0.15)},
        "trailFrag2": {"rotation": ((0, 20, 0), 0.3)},
        "satellite0": {"position": ((0, 0.6, 0), 0.0)}, "satellite1": {"position": ((0, 0.6, 0), 0.1)},
        "satellite2": {"position": ((0, 0.6, 0), 0.2)}, "satellite3": {"position": ((0, 0.6, 0), 0.3)},
    }, length=2.0, n=10)
    move = kf_clip({
        "trail": {"rotation": ((0, 60, 0), 0.0)},
        "root": {"rotation": ((0, 0, 6), 0.0)},
    }, length=1.0, n=8)
    def continuous_spin(rot_y):
        """Rotacao continua (velocidade constante, SEM ease) que fecha num
        multiplo exato de 360 -- substitui o antigo `query.life_time*speed`
        (sem fim) por um loop curto sem solavanco no ponto de fechamento."""
        return {"rotation": anim_lib.track_from_points(
            [(0.0, [0, 0, 0]), (2.0, [0, rot_y, 0])], lerp_mode=anim_lib.LERP_LINEAR)}

    spin = {"loop": "loop", "animation_length": 2.0, "bones": {
        "ring1": continuous_spin(-720),   # 2 voltas/2s -- mais rapido, sentido antigo
        "ring2": continuous_spin(360),    # 1 volta/2s -- sentido oposto
        "ring3": continuous_spin(-1080),  # 3 voltas/2s -- mais rapido ainda
    }}

    anims = {"idle": idle, "move": move, "spin": spin}

    # look/attack ficam procedurais (query.target_*_rotation / variable.attack_time)
    # -- escritos a mao em art_mobs.py::build_brisante(), nao entram no manifest.
    color_img, tw, th, glow_img = atlas.finish()
    mer_img = bbgen.mer_from_glow(glow_img, tw, th)
    bbmodel = bbgen.geo_to_bbmodel(geo, tw, th, color_img, glow_img, mer_img, "brisante", anims)
    bbgen.save_bbmodel(OUT / "brisante.bbmodel", bbmodel)
    bbgen.save_textures(TEX_OUT, "brisante", color_img, glow_img, mer_img)
    bbgen.write_manifest(OUT / "brisante.json", "brisante", geo.ident, ["idle", "move", "spin"],
                          "brisante", "brisante_glow", "brisante_mer", generator="art_mobs")
    print(f"brisante: {geo.cube_count} cubos, {tw}x{th}")
    return geo.cube_count


BUILDERS = [build_gralha_tempestade_bb, build_harpia_penhasco_bb, build_sentinela_marmore_bb,
            build_atirador_quartzo_bb, build_escavador_automato_bb, build_zangao_celestial_bb,
            build_guardia_favo_bb, build_espectro_vento_bb, build_brisante_bb]

if __name__ == "__main__":
    for fn in BUILDERS:
        fn()
