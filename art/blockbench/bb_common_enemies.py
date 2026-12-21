#!/usr/bin/env python3
"""Local tool (NAO roda no build.sh) -- migra os 7 inimigos comuns do Overworld
para .bbmodel, reusando art_mobs.Geo/Atlas + art_enemies.make_action_anim/
make_idle_move/make_death_anim (catmullrom com antecipacao/overshoot) via
bbgen.geo_to_bbmodel, igual aos 3 mini-chefes do Arquipelago.

Fix central pedido pelo player ("sem pescoco, chapado"): toda cabeca humanoide
agora senta sobre um bone "neck" de verdade (gap visivel entre corpo e cabeca)
+ par de cubos de ombro (camada externa, inflate) que quebram a linha reta
ombro->cabeca. Bestas (lobo/urso/verme) ganham pescoco organico tapered/
rotacionado + tufos de pelo em vez de caixa simples.

Roda: /usr/bin/python3 art/blockbench/bb_common_enemies.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent / "addon" / "scripts"))

import bbgen
import math

art_mobs = bbgen.art_mobs
art_enemies = bbgen.art_enemies
anim_lib = bbgen.anim_lib

Geo = art_mobs.Geo
Atlas = art_mobs.Atlas
shade = art_mobs.shade
with_alpha = art_mobs.with_alpha
outlined = art_mobs.outlined
ragged_bottom = art_mobs.ragged_bottom
eye_slit = art_mobs.eye_slit
OUTLINE = art_mobs.OUTLINE
build_biped_leg = art_mobs.build_biped_leg

cel_v = art_enemies.cel_v
cel_h = art_enemies.cel_h
flat = art_enemies.flat
arm_bone = art_enemies.arm_bone
quiver_bone = art_enemies.quiver_bone
two_eyes_glow = art_enemies.two_eyes_glow
brow_bar = art_enemies.brow_bar
mouth_bar = art_enemies.mouth_bar
overlay = art_enemies.overlay
scar_marks = art_enemies.scar_marks
TRANSPARENT = art_enemies.TRANSPARENT
make_idle_move = art_enemies.make_action_anim.__globals__["make_idle_move"]
make_action_anim = art_enemies.make_action_anim
make_death_anim = art_enemies.make_death_anim

# palettes (reaproveitadas de art_enemies.py)
for _n in ("BANDIT_BASE BANDIT_MID BANDIT_DARK BANDIT_SCARF BANDIT_SCARF_D LEATHER LEATHER_D "
           "SKIN SKIN_D STEEL STEEL_D WOOD CULT_ROBE CULT_ROBE_D CULT_SYMBOL CULT_SKIN "
           "FANATIC_SKIN FANATIC_SCAR FANATIC_EYE FANATIC_PANTS WOLF_FUR WOLF_FUR_D WOLF_RIB WOLF_EYE "
           "WORM_BASE WORM_MID WORM_DARK WORM_MOUTH BEAR_FUR BEAR_FUR_D BEAR_MOSS BEAR_SHROOM "
           "EYE_HI").split():
    globals()[_n] = getattr(art_enemies, _n)

OUT = HERE
TEXOUT = HERE / "textures"
TEXOUT.mkdir(exist_ok=True)

ANIMS_COMMON = ["idle", "move", "windup", "attack", "recovery", "hit", "death"]


def neck_and_shoulders(geo, atlas, body, body_top_y, nw, nd, neck_h, skin_fn, pad_fn, pad_size=(2.2, 1.1, 2.6)):
    """Bone 'neck' de verdade entre corpo e cabeca (gap visivel) + par de
    ombreiras (camada externa inflate) flanqueando o pescoco."""
    neck = geo.bone("neck", body["name"], pivot=(0, body_top_y, 0))
    geo.cube(neck, atlas, (-nw / 2, body_top_y, -nd / 2), (nw, neck_h, nd),
             {"all": outlined(skin_fn, OUTLINE, 1, "tb")})
    pw, ph, pd = pad_size
    for sx in (-1, 1):
        ox = sx * (nw / 2 + pw * 0.15)
        geo.cube(body, atlas, (ox - (pw if sx > 0 else 0), body_top_y - ph * 0.3, -pd / 2),
                 (pw, ph, pd), {"all": pad_fn}, inflate=0.18)
    return neck, body_top_y + neck_h


def fur_tuft(geo, atlas, bone, origin, size, fn, rot=(0, 0, 0)):
    geo.cube(bone, atlas, origin, size, {"all": fn}, rotation=rot)


def idle_clip(bone_axes, period=2.2, n=10, phase_map=None):
    """idle/move em .bbmodel precisam de keyframes catmullrom de verdade (nao
    string molang, que o Blockbench keyframe nao representa) -- amostra as
    mesmas amplitudes/formas usadas no molang original via sine_bone_track."""
    phase_map = phase_map or {}
    bones = {b: bbgen.sine_bone_track(ax, period, n=n, phase=phase_map.get(b, 0.0)) for b, ax in bone_axes.items()}
    return {"loop": True, "animation_length": period, "bones": bones}


def move_clip(bone_axes, period=0.55, n=8, phase_map=None):
    phase_map = phase_map or {}
    bones = {b: bbgen.sine_bone_track(ax, period, n=n, phase=phase_map.get(b, 0.0)) for b, ax in bone_axes.items()}
    return {"loop": True, "animation_length": period, "bones": bones}


def new_atlas(with_glow=True):
    """Canvas inicial estreito (224px) forca o shelf-packer a quebrar em varias
    linhas em vez de uma tira longa (602x18 era o problema citado na skill) --
    produz um atlas aproximadamente quadrado dentro de 128-256px."""
    return Atlas(start=224, with_glow=with_glow)


def finish_and_convert(entity, geo, atlas, idle_move, actions, model_name_suffix=""):
    img, tw, th, glow_img = atlas.finish()
    mer_img = bbgen.mer_from_glow(glow_img, tw, th) if glow_img else None
    anims = dict(idle_move)
    anims.update(actions)
    _default_len = {"idle": 2.0, "move": 1.0}
    for _k, _clip in anims.items():
        if "animation_length" not in _clip:
            _clip["animation_length"] = _default_len.get(_k, 1.0)
    bbmodel = bbgen.geo_to_bbmodel(geo, tw, th, img, glow_img or img.copy(),
                                    mer_img or img.copy(), entity, anims)
    bbmodel["model_identifier"] = geo.ident
    bbgen.save_bbmodel(OUT / f"{entity}.bbmodel", bbmodel)
    bbgen.save_textures(TEXOUT, entity, img, glow_img or img.copy(), mer_img or img.copy())
    bbgen.write_manifest(OUT / f"{entity}.json", entity, geo.ident, ANIMS_COMMON,
                          entity, f"{entity}_glow", f"{entity}_mer", generator="art_enemies")
    print(f"{entity}: {geo.cube_count} cubos, atlas {tw}x{th}")
    return geo.cube_count, (tw, th)


# ============================================================ 1) BANDIDO RASO
def build_bandido_raso():
    geo = Geo("geometry.fendas.bandido_raso", 3, 3, (0, 1.4, 0))
    atlas = new_atlas()

    cloth = cel_v([BANDIT_BASE, BANDIT_MID, BANDIT_DARK])
    skin_fn = cel_v([SKIN, SKIN_D])
    scarf_fn = cel_v([BANDIT_SCARF, BANDIT_SCARF_D])
    leather_fn = cel_v([LEATHER, LEATHER_D])

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 12, 0))
    geo.cube(body, atlas, (-3.5, 12, -3), (7, 10, 6), {"all": outlined(leather_fn, OUTLINE, 1, "tb")})
    geo.cube(body, atlas, (-3.7, 12, -3.2), (7.4, 3, 6.4), {"all": cloth}, inflate=0.3)
    geo.cube(body, atlas, (-0.6, 16.5, -3.3), (1.2, 1.4, 0.3), {"all": cel_v([STEEL, STEEL_D])})
    geo.cube(body, atlas, (2.2, 14, -3.3), (1.6, 2, 1.4), {"all": leather_fn})
    geo.cube(body, atlas, (-3.9, 13.5, -1), (0.3, 4, 2), {"all": leather_fn})  # tira do cinturao lateral (detalhe)

    neck, head_base = neck_and_shoulders(geo, atlas, body, 22, 2.6, 2.6, 1.6, skin_fn, leather_fn)
    head = geo.bone("head", "neck", pivot=(0, head_base, 0))
    geo.cube(head, atlas, (-3, head_base, -3), (6, 6, 6),
             {"north": overlay(skin_fn, brow_bar(shade(SKIN_D, 0.7), y=0.3)), "all": skin_fn},
             glow_faces={"north": two_eyes_glow((150, 210, 255, 255), eye_y=0.1), "all": TRANSPARENT})
    geo.cube(head, atlas, (-3.2, head_base + 1.2, -3.3), (6.4, 1.6, 6.6),
             {"north": outlined(scarf_fn, OUTLINE, 1, "tb"), "all": outlined(scarf_fn, OUTLINE, 1, "tb")}, inflate=0.25)
    geo.cube(head, atlas, (-3.3, head_base - 1.0, -3.4), (6.6, 1.1, 6.8), {"all": scarf_fn}, inflate=0.2)  # gola extra do lenco no pescoco

    cape = geo.bone("cape", "body", pivot=(0, 22, 3))
    geo.cube(cape, atlas, (-3.6, 10, 3), (7.2, 11, 1), {"all": outlined(ragged_bottom(cloth, 7.2, 11, 3), OUTLINE, 1, "t")})

    arm_bone(geo, atlas, "body", "right", (-4, 20, 0), (2.4, 8, 2.6), (2.1, 4, 2.3), leather_fn, skin_fn)
    axe_arm = arm_bone(geo, atlas, "body", "left", (4, 20, 0), (2.4, 8, 2.6), (2.1, 4, 2.3), leather_fn, skin_fn)
    axe = geo.bone("axe", "leftArm", pivot=(4, 8, 0))
    geo.cube(axe, atlas, (3.6, 2, -0.4), (0.8, 8, 0.8), {"all": cel_v([WOOD, shade(WOOD, 0.7)])})
    geo.cube(axe, atlas, (2.6, 7, -1.6), (3, 3, 0.6), {"all": cel_v([STEEL, STEEL_D])}, rotation=(0, 0, -8))

    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-1.6, 12, 0), (2, 5, 2.2), (1.8, 4, 2), (2.2, 1.4, 3.6),
                     leather_fn, leather_fn, cel_v([BANDIT_DARK, shade(BANDIT_DARK, 0.7)]))
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (1.6, 12, 0), (2, 5, 2.2), (1.8, 4, 2), (2.2, 1.4, 3.6),
                     leather_fn, leather_fn, cel_v([BANDIT_DARK, shade(BANDIT_DARK, 0.7)]))

    for dx in (-2.4, -0.8, 0.8, 2.4):
        geo.cube(body, atlas, (dx - 0.3, 13.6, -3.3), (0.6, 0.6, 0.3), {"all": cel_v([STEEL, STEEL_D])})  # rebites do cinto
    geo.cube(body, atlas, (-3.9, 13, -3.3), (0.3, 3, 6.6), {"all": leather_fn})  # bracadeira/tira peitoral lateral
    geo.cube(axe_arm, atlas, (-6.4, 14, -2), (1.6, 1.6, 4), {"all": leather_fn})  # bracadeira do braco do machado
    geo.cube(body, atlas, (3.8, 14, -2), (1.4, 1.4, 4), {"all": leather_fn})  # bracadeira direita
    geo.cube(cape, atlas, (-3.8, 10.5, 3.9), (1, 0.8, 0.4), {"all": cel_v([STEEL, STEEL_D])})  # broche da capa
    for ry in (("rightLeg", -1), ("leftLeg", 1)):
        legb = next(b for b in geo.bones if b["name"] == ry[0])
        geo.cube(legb, atlas, (ry[1] * 1.6 - 1.1, 1.6, -3.5), (2.2, 0.6, 0.3), {"all": cel_v([STEEL, STEEL_D])})  # fivela da bota
    geo.cube(body, atlas, (-1.2, 17.2, -3.1), (2.4, 0.5, 0.3), {"all": cel_v([STEEL, STEEL_D])})  # faixa metalica extra no peito

    idle_move = {
        "idle": idle_clip({
            "body": {"rotation": (2, 0, 0)},
            "neck": {"rotation": (1.5, 0, 0)}}, period=2.1),
        "move": move_clip({
            "rightLeg": {"rotation": (24, 0, 0)}, "leftLeg": {"rotation": (-24, 0, 0)},
            "rightArm": {"rotation": (-16, 0, 0)}, "leftArm": {"rotation": (16, 0, 0)},
            "cape": {"rotation": (6, 0, 0)}}, period=0.5, phase_map={"cape": 0.06}),
    }

    actions = {
        "windup": make_action_anim("bandido_raso", "windup", {
            "leftArm": {"rotation": (-150, 0, 0)}, "body": {"rotation": (-8, 0, 0)}}, 0.45, 0.25, 0.0,
            secondary={"cape": ("body", 0.08, 1.2)}),
        "attack": make_action_anim("bandido_raso", "attack", {
            "leftArm": {"rotation": (90, 0, 40)}, "body": {"rotation": (18, 0, 0)}}, 0.08, 0.05, 0.12,
            secondary={"cape": ("body", 0.1, 1.3)}),
        "recovery": make_action_anim("bandido_raso", "recovery", {
            "leftArm": {"rotation": (20, 0, -10)}, "body": {"rotation": (6, 0, 0)}}, 0.1, 0.2, 0.3),
        "hit": make_action_anim("bandido_raso", "hit", {
            "body": {"rotation": (-14, 0, 0), "position": (0, -0.6, 0)}}, 0.05, 0.05, 0.15),
        "death": make_death_anim({
            "body": {"rotation": (70, 0, 0), "position": (0, -8, 2)},
            "root": {"rotation": (0, 0, 70)}}, 0.6),
    }
    return finish_and_convert("bandido_raso", geo, atlas, idle_move, actions)


# ======================================================== 2) BANDIDO ARQUEIRO
def build_bandido_arqueiro():
    geo = Geo("geometry.fendas.bandido_arqueiro", 3, 3, (0, 1.4, 0))
    atlas = new_atlas()

    cloth = cel_v([BANDIT_BASE, BANDIT_MID, BANDIT_DARK])
    skin_fn = cel_v([SKIN, SKIN_D])
    scarf_fn = cel_v([BANDIT_SCARF, BANDIT_SCARF_D])
    leather_fn = cel_v([LEATHER, LEATHER_D])
    hood_fn = cel_v([BANDIT_MID, BANDIT_DARK])

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 12, 0))
    geo.cube(body, atlas, (-3.3, 12, -2.8), (6.6, 9, 5.6), {"all": outlined(leather_fn, OUTLINE, 1, "tb")})
    geo.cube(body, atlas, (-3.5, 15, -3), (0.3, 5, 6), {"all": leather_fn})  # tira do peito (reforco lateral)

    neck, head_base = neck_and_shoulders(geo, atlas, body, 21, 2.2, 2.2, 1.3, skin_fn, hood_fn, (2, 1, 2.3))
    head = geo.bone("head", "neck", pivot=(0, head_base, 0))
    geo.cube(head, atlas, (-2.8, head_base, -2.8), (5.6, 5.6, 5.6),
             {"north": skin_fn, "all": skin_fn},
             glow_faces={"north": two_eyes_glow((150, 210, 255, 255), eye_y=0.58, eye_h=0.16), "all": TRANSPARENT})
    geo.cube(head, atlas, (-3.1, head_base + 3.2, -3.1), (6.2, 2.8, 6.2),
             {"all": outlined(ragged_bottom(overlay(hood_fn, brow_bar(shade(BANDIT_DARK, 0.6), y=0.75, thickness=0.14)), 6.2, 2.8, 2), OUTLINE, 1, "b")}, inflate=0.3)
    geo.cube(head, atlas, (-3.1, head_base + 1.4, -3.1), (6.2, 1.4, 6.2), {"north": outlined(scarf_fn, OUTLINE, 1, "tb"), "all": scarf_fn})
    geo.cube(head, atlas, (-3.2, head_base - 0.9, -3.2), (6.4, 1.0, 6.4), {"all": hood_fn}, inflate=0.22)  # capuz descendo ate o ombro

    quiver_bone(geo, atlas, "body", (2.6, 18, 2.6), leather_fn, cel_v([BANDIT_SCARF, BANDIT_SCARF_D]))
    geo.cube(body, atlas, (-3.3, 18, -2.9), (0.6, 4, 0.6), {"all": leather_fn}, inflate=0.1)

    arm_bone(geo, atlas, "body", "right", (-3.6, 19, 0), (2.1, 7, 2.3), (1.8, 3.6, 2), leather_fn, skin_fn)
    bow_arm = arm_bone(geo, atlas, "body", "left", (3.6, 19, 0), (2.1, 7, 2.3), (1.8, 3.6, 2), leather_fn, skin_fn)
    bow = geo.bone("bow", "leftArm", pivot=(3.6, 8, 0))
    for i, yy in enumerate((2, 6, 10, 14)):
        geo.cube(bow, atlas, (3.2, yy, -0.4), (0.8, 4, 0.8), {"all": cel_v([WOOD, shade(WOOD, 0.7)])}, rotation=(0, 0, (yy - 8) * 5))
    geo.cube(bow, atlas, (3.4, 3, -0.2), (0.4, 11, 0.4), {"all": flat((224, 218, 200, 230))})

    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-1.4, 12, 0), (1.9, 5, 2), (1.6, 4, 1.8), (2, 1.3, 3.2),
                     leather_fn, leather_fn, cel_v([BANDIT_DARK, shade(BANDIT_DARK, 0.7)]))
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (1.4, 12, 0), (1.9, 5, 2), (1.6, 4, 1.8), (2, 1.3, 3.2),
                     leather_fn, leather_fn, cel_v([BANDIT_DARK, shade(BANDIT_DARK, 0.7)]))

    geo.cube(bow_arm, atlas, (5.6, 14, -1.6), (1.4, 1.4, 3.2), {"all": leather_fn})  # bracadeira do braco do arco
    for dx in (-2, -0.6, 0.8, 2.2):
        geo.cube(body, atlas, (dx - 0.25, 13.5, -2.9), (0.5, 0.5, 0.3), {"all": cel_v([STEEL, STEEL_D])})  # rebites do cinto
    geo.cube(body, atlas, (-3.4, 12.4, -2.9), (6.8, 0.6, 5.8), {"all": leather_fn})  # cinto largo

    idle_move = {
        "idle": idle_clip({"body": {"rotation": (1.5, 0, 0)}}, period=2.3),
        "move": move_clip({
            "rightLeg": {"rotation": (22, 0, 0)}, "leftLeg": {"rotation": (-22, 0, 0)}}, period=0.5),
    }

    actions = {
        "windup": make_action_anim("bandido_arqueiro", "windup", {
            "leftArm": {"rotation": (0, -40, 10)}, "rightArm": {"rotation": (0, 0, -70)},
            "body": {"rotation": (0, 14, 0)}}, 0.55, 0.25, 0.0),
        "attack": make_action_anim("bandido_arqueiro", "attack", {
            "rightArm": {"rotation": (0, 0, 10)}, "body": {"rotation": (0, 2, 0)}}, 0.05, 0.05, 0.1),
        "recovery": make_action_anim("bandido_arqueiro", "recovery", {
            "rightArm": {"rotation": (0, 0, -30)}, "body": {"rotation": (-6, 0, 0)}}, 0.1, 0.2, 0.3),
        "hit": make_action_anim("bandido_arqueiro", "hit", {
            "body": {"rotation": (-12, 0, 0), "position": (0, -0.5, 0)}}, 0.05, 0.05, 0.15),
        "death": make_death_anim({
            "body": {"rotation": (65, 0, 0), "position": (0, -8, 2)},
            "root": {"rotation": (0, 0, -60)}}, 0.6),
    }
    return finish_and_convert("bandido_arqueiro", geo, atlas, idle_move, actions)


# ======================================================== 3) CULTISTA INICIADO
def build_cultista_iniciado():
    geo = Geo("geometry.fendas.cultista_iniciado", 3, 3, (0, 1.6, 0))
    atlas = new_atlas()

    robe_fn = cel_v([CULT_ROBE, CULT_ROBE_D])
    skin_fn = cel_v([CULT_SKIN, shade(CULT_SKIN, 0.8)])

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 11, 0))
    geo.cube(body, atlas, (-3.5, 11, -3), (7, 11, 6), {"all": outlined(robe_fn, OUTLINE, 1, "t")})

    robe_skirt = geo.bone("robeSkirt", "body", pivot=(0, 11, 0))
    geo.cube(robe_skirt, atlas, (-4, 3, -3.6), (8, 8, 7.2), {"all": ragged_bottom(robe_fn, 8, 8, 3)})

    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-1.6, 11, 0), (2, 5, 2.2), (1.8, 4, 2), (2.2, 1.4, 3.6),
                     robe_fn, robe_fn, cel_v([CULT_ROBE_D, shade(CULT_ROBE_D, 0.7)]))
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (1.6, 11, 0), (2, 5, 2.2), (1.8, 4, 2), (2.2, 1.4, 3.6),
                     robe_fn, robe_fn, cel_v([CULT_ROBE_D, shade(CULT_ROBE_D, 0.7)]))

    neck, head_base = neck_and_shoulders(geo, atlas, body, 22, 2.4, 2.4, 1.6, skin_fn, robe_fn, (2.2, 1.2, 2.6))
    head = geo.bone("head", "neck", pivot=(0, head_base, 0))
    geo.cube(head, atlas, (-2.8, head_base, -2.8), (5.6, 5.6, 5.6), {"north": skin_fn, "all": skin_fn})
    geo.cube(head, atlas, (-3.4, head_base + 1.5, -3.4), (6.8, 6, 6.8),
             {"all": overlay(ragged_bottom(robe_fn, 6.8, 6, 2), brow_bar(shade(CULT_ROBE_D, 0.6), y=0.52, thickness=0.12))}, inflate=0.35)
    geo.cube(head, atlas, (-2, head_base + 1.8, -3.2), (4, 1.4, 0.3), {"all": TRANSPARENT},
             glow_faces={"north": two_eyes_glow(CULT_SYMBOL, eye_y=0.5, eye_w=0.3, gap=0.3), "all": TRANSPARENT})
    geo.cube(head, atlas, (-1.2, head_base + 0.4, -3.1), (2.4, 0.8, 0.3), {"all": overlay(skin_fn, mouth_bar(shade(CULT_SKIN, 0.55), y=0.5, w_frac=0.8))})
    geo.cube(head, atlas, (-3.5, head_base - 1.1, -3.5), (7, 1.2, 7), {"all": robe_fn}, inflate=0.3)  # gola do capuz cobrindo os ombros

    geo.cube(body, atlas, (-2.2, 15, -3.1), (4.4, 4.4, 0.3), {"all": TRANSPARENT},
             glow_faces={"north": lambda x, y, w_, h_: with_alpha(CULT_SYMBOL, 200) if (x in (0, 3) or y in (0, 3) or (x, y) in ((1, 1), (2, 2), (1, 2), (2, 1))) else (0, 0, 0, 0),
                         "all": TRANSPARENT})

    arm_bone(geo, atlas, "body", "right", (-3.6, 19, 0), (1.8, 8, 2), (1.6, 4, 1.8), robe_fn, skin_fn)
    arm_bone(geo, atlas, "body", "left", (3.6, 19, 0), (1.8, 8, 2), (1.6, 4, 1.8), robe_fn, skin_fn)

    geo.cube(robe_skirt, atlas, (-4.2, 2.4, -3.8), (8.4, 1.2, 7.6), {"all": ragged_bottom(robe_fn, 8.4, 1.2, 2)})  # barra desfiada extra
    geo.cube(body, atlas, (-3.7, 11.6, -3.2), (7.4, 1.4, 0.4), {"all": cel_v([shade(CULT_ROBE, 1.3), CULT_ROBE])})  # corda/cinto amarrado
    for dx in (-2, 0, 2):
        geo.cube(body, atlas, (dx - 0.3, 24.5, -3.2), (0.6, 0.6, 0.3), {"all": cel_v([CULT_SYMBOL, shade(CULT_SYMBOL, 0.7)])})  # contas do colar
    for yy in (8.5, 10.5):
        geo.cube(robe_skirt, atlas, (-4, yy, -3.6), (0.8, 1.6, 0.4), {"all": cel_v([shade(CULT_ROBE, 1.25), CULT_ROBE])})  # franjas da corda pendendo
    geo.cube(head, atlas, (-3.6, 27.5, -3.6), (1.6, 1.4, 0.4), {"all": robe_fn}, inflate=0.1)  # tassel esq do capuz
    geo.cube(head, atlas, (2, 27.5, -3.6), (1.6, 1.4, 0.4), {"all": robe_fn}, inflate=0.1)  # tassel dir do capuz
    for side, sx in (("right", -1), ("left", 1)):
        armb = next(b for b in geo.bones if b["name"] == f"{side}Arm")
        geo.cube(armb, atlas, (sx * 3.6 - (1.8 if sx > 0 else 0), 11.5, -0.9), (1.8, 1, 1.8), {"all": robe_fn})  # punho da manga
    for dx in (-1.5, 1.5):
        geo.cube(body, atlas, (dx - 0.3, 23.3, -3.2), (0.6, 0.6, 0.3), {"all": cel_v([CULT_SYMBOL, shade(CULT_SYMBOL, 0.7)])})  # mais contas do colar
    geo.cube(robe_skirt, atlas, (-1, 2, -3.5), (2, 1, 0.3), {"all": cel_v([CULT_SYMBOL, shade(CULT_SYMBOL, 0.6)])})  # simbolo bordado na barra

    idle_move = {
        "idle": idle_clip({
            "body": {"rotation": (1.6, 0, 0)}, "robeSkirt": {"rotation": (3, 0, 0)},
            "neck": {"rotation": (1.2, 0, 0)}}, period=2.4, phase_map={"robeSkirt": 0.1, "neck": 0.08}),
        "move": move_clip({
            "body": {"position": (0, 0.6, 0)},
            "rightLeg": {"rotation": (20, 0, 0)}, "leftLeg": {"rotation": (-20, 0, 0)}}, period=0.55),
    }

    actions = {
        "windup": make_action_anim("cultista_iniciado", "windup", {
            "rightArm": {"rotation": (-130, 0, 40)}, "leftArm": {"rotation": (-130, 0, -40)}}, 0.6, 0.4, 0.0),
        "attack": make_action_anim("cultista_iniciado", "attack", {
            "body": {"rotation": (-10, 0, 0)}, "rightArm": {"rotation": (-100, 0, 20)}, "leftArm": {"rotation": (-100, 0, -20)}}, 0.1, 0.1, 0.1),
        "recovery": make_action_anim("cultista_iniciado", "recovery", {
            "body": {"rotation": (0, 0, 10)}}, 0.1, 0.2, 0.2),
        "hit": make_action_anim("cultista_iniciado", "hit", {
            "body": {"rotation": (-10, 0, 0)}}, 0.05, 0.05, 0.15),
        "death": make_death_anim({"body": {"rotation": (60, 0, 0)}, "root": {"position": (0, -6, 0)}}, 0.7),
    }
    return finish_and_convert("cultista_iniciado", geo, atlas, idle_move, actions)


# ============================================================ 4) FANATICO ADAGA
def build_fanatico_adaga():
    geo = Geo("geometry.fendas.fanatico_adaga", 3, 3, (0, 1.4, 0))
    atlas = new_atlas()

    skin_fn = cel_v([FANATIC_SKIN, shade(FANATIC_SKIN, 0.85)])
    scar_fn = scar_marks(FANATIC_SKIN, FANATIC_SCAR, 3)
    pants_fn = cel_v([FANATIC_PANTS, shade(FANATIC_PANTS, 0.7)])

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 12, 0))
    geo.cube(body, atlas, (-3.2, 12, -2.3), (6.4, 9, 4.6), {"north": scar_fn, "all": skin_fn})
    geo.cube(body, atlas, (-3.4, 17.5, -2.6), (0.8, 6, 5.2), {"all": pants_fn})
    geo.cube(body, atlas, (-0.9, 12.5, -2.6), (1.8, 2, 0.4), {"all": pants_fn})
    geo.cube(body, atlas, (2.7, 13, -2.6), (0.5, 3, 5.2), {"all": pants_fn})  # tira cruzada lateral (detalhe)

    neck, head_base = neck_and_shoulders(geo, atlas, body, 21, 2.4, 2.4, 1.3, skin_fn, pants_fn, (1.9, 1, 2.2))
    head = geo.bone("head", "neck", pivot=(0, head_base, 0))
    geo.cube(head, atlas, (-2.9, head_base, -2.9), (5.8, 5.8, 5.8), {"north": skin_fn, "all": skin_fn})
    geo.cube(head, atlas, (-2.2, head_base + 1.1, -3.1), (4.4, 1, 0.3), {"all": overlay(skin_fn, brow_bar(shade(FANATIC_SKIN, 0.55), y=0.5, thickness=0.3, gap=0.3, brow_w=0.2))})
    geo.cube(head, atlas, (-2, head_base + 1.6, -3.1), (4, 1.2, 0.3), {"all": TRANSPARENT},
             glow_faces={"north": two_eyes_glow(FANATIC_EYE, eye_y=0.5, eye_w=0.28, gap=0.3), "all": TRANSPARENT})
    geo.cube(head, atlas, (-1.6, head_base + 2.6, -3.1), (3.2, 0.9, 0.3), {"all": overlay(skin_fn, mouth_bar((70, 30, 30, 255), y=0.5, w_frac=0.7))})

    arm_bone(geo, atlas, "body", "right", (-3.6, 20, 0), (1.7, 8, 1.9), (1.5, 3.8, 1.7), skin_fn, skin_fn)
    arm_bone(geo, atlas, "body", "left", (3.6, 20, 0), (1.7, 8, 1.9), (1.5, 3.8, 1.7), skin_fn, skin_fn)
    for side in ("right", "left"):
        dagger = geo.bone(f"dagger{side.capitalize()}", f"{side}Arm", pivot=(0, 8, 0))
        geo.cube(dagger, atlas, (-0.6, 2, -0.5), (1.2, 6, 1), {"all": cel_v([STEEL, STEEL_D])}, rotation=(0, 0, 14))

    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-1.4, 12, 0), (1.8, 5, 1.9), (1.5, 4, 1.7), (2, 1.3, 3),
                     pants_fn, pants_fn, cel_v([FANATIC_PANTS, shade(FANATIC_PANTS, 0.6)]))
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (1.4, 12, 0), (1.8, 5, 1.9), (1.5, 4, 1.7), (2, 1.3, 3),
                     pants_fn, pants_fn, cel_v([FANATIC_PANTS, shade(FANATIC_PANTS, 0.6)]))

    for dx in (-1.2, 0.4):
        geo.cube(body, atlas, (dx - 0.2, 12.3, -2.6), (0.4, 0.4, 0.3), {"all": cel_v([STEEL, STEEL_D])})  # rebites do cinto
    for side, sx in (("right", -1), ("left", 1)):
        bonewrist = next(b for b in geo.bones if b["name"] == f"{side}Arm")
        geo.cube(bonewrist, atlas, (sx * 3.6 - (1.9 if sx > 0 else 0), 11.5, -1), (1.9, 1, 2), {"all": pants_fn})  # bracadeira
    geo.cube(head, atlas, (-1.4, head_base + 4.2, -3.0), (2.8, 1.4, 1.2), {"all": skin_fn})  # tufo de cabelo raspado
    for side, sx in (("right", -1), ("left", 1)):
        legb = next(b for b in geo.bones if b["name"] == f"{side}Leg")
        geo.cube(legb, atlas, (sx * 1.4 - 0.9, 2.5, -0.8), (1.8, 0.9, 1.6), {"all": pants_fn})  # joelheira
    geo.cube(body, atlas, (-2.2, 18, -2.4), (4.4, 1.0, 0.4), {"all": pants_fn})  # faixa de couro no peito (cruzada)
    for dx in (-1.4, 1.4):
        geo.cube(body, atlas, (dx - 0.3, 13.6, 2.0), (0.6, 2.8, 0.6), {"all": pants_fn})  # bainhas adicionais nas costas
    geo.cube(head, atlas, (-0.5, head_base + 5.4, -2.8), (1, 0.8, 0.8), {"all": skin_fn})  # topete de cabelo

    idle_move = {
        "idle": idle_clip({"body": {"rotation": (2.5, 0, 0)}}, period=1.2),
        "move": move_clip({
            "rightLeg": {"rotation": (26, 0, 0)}, "leftLeg": {"rotation": (-26, 0, 0)}}, period=0.45),
    }

    actions = {
        "windup": make_action_anim("fanatico_adaga", "windup", {
            "body": {"rotation": (-26, 0, 0), "position": (0, -1.4, 0)}}, 0.35, 0.15, 0.0),
        "attack": make_action_anim("fanatico_adaga", "attack", {
            "body": {"rotation": (14, 0, 0), "position": (0, 0, 6)},
            "rightArm": {"rotation": (-80, 0, 40)}, "leftArm": {"rotation": (-80, 0, -40)}}, 0.06, 0.06, 0.08),
        "recovery": make_action_anim("fanatico_adaga", "recovery", {
            "body": {"rotation": (-6, 0, 0)}, "rightArm": {"rotation": (0, 0, 30)}, "leftArm": {"rotation": (0, 0, -30)}}, 0.1, 0.5, 0.2),
        "hit": make_action_anim("fanatico_adaga", "hit", {
            "body": {"rotation": (-12, 0, 0)}}, 0.05, 0.05, 0.15),
        "death": make_death_anim({"body": {"rotation": (60, 0, 0)}, "root": {"position": (0, -6, 0)}}, 0.6),
    }
    return finish_and_convert("fanatico_adaga", geo, atlas, idle_move, actions)


# ======================================================== 5) ALCATEIA SOMBRA
def build_alcateia_sombra():
    geo = Geo("geometry.fendas.alcateia_sombra", 3, 2, (0, 0.8, 0))
    atlas = new_atlas()

    fur_fn = cel_v([WOLF_FUR, WOLF_FUR_D])
    rib_fn = cel_v([WOLF_RIB, shade(WOLF_RIB, 0.7)])
    ruff_fn = cel_v([shade(WOLF_FUR, 1.15), WOLF_FUR])

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 8, 0))
    geo.cube(body, atlas, (-3.5, 5, -7), (7, 6, 14), {"north": rib_fn, "south": rib_fn, "all": outlined(fur_fn, OUTLINE, 1, "tb")})
    geo.cube(body, atlas, (-3.8, 9.5, -8), (7.6, 2.2, 5), {"all": ruff_fn})  # cernelha eriçada (quebra silhueta chapada)
    for dz in (-6.5, -4.5, -2.5):
        fur_tuft(geo, atlas, body, (-0.3, 10.5, dz), (0.6, 1.4, 0.6), ruff_fn, rot=(0, 0, 8))
        fur_tuft(geo, atlas, body, (-2.4, 7.5, dz), (0.8, 0.8, 0.8), fur_fn, rot=(0, 0, -20))  # tufo lateral costela
    fur_tuft(geo, atlas, body, (2.4, 7.3, -5.5), (0.8, 0.8, 0.8), fur_fn, rot=(0, 0, 20))  # tufo lateral oposto
    fur_tuft(geo, atlas, body, (2.4, 7.3, -2), (0.8, 0.8, 0.8), fur_fn, rot=(0, 0, 20))
    geo.cube(body, atlas, (-3.9, 9.6, -7.8), (7.8, 0.6, 1.2), {"all": shade(WOLF_FUR, 1.25)})  # gola de pelo na cernelha
    geo.cube(body, atlas, (-1, 11.3, -7.6), (2, 1, 1), {"all": ruff_fn}, rotation=(0, 0, 4))  # crista extra no topo da cernelha

    # pescoco organico tapered/rotacionado (bico de lobo), nao caixa reta
    neck = geo.bone("neck", "body", pivot=(0, 8, -7))
    geo.cube(neck, atlas, (-1.6, 6.3, -10.5), (3.2, 3.4, 3.8), {"all": outlined(fur_fn, OUTLINE, 1, "tb")}, rotation=(18, 0, 0))

    head = geo.bone("head", "neck", pivot=(0, 9, -11))
    geo.cube(head, atlas, (-2, 7.3, -14.8), (4, 4, 5), {"all": fur_fn}, rotation=(-6, 0, 0))
    geo.cube(head, atlas, (-1.1, 6.9, -16.3), (2.2, 2, 2), {"all": shade(WOLF_FUR, 0.85)}, rotation=(-6, 0, 0))  # focinho afunilado
    geo.cube(head, atlas, (-1.8, 7.9, -17), (0.9, 1.2, 0.9), {"all": fur_fn})  # orelha esq
    geo.cube(head, atlas, (0.9, 7.9, -17), (0.9, 1.2, 0.9), {"all": fur_fn})  # orelha dir
    geo.cube(head, atlas, (-1.8, 7.6, -17.5), (1.2, 1, 0.3), {"all": TRANSPARENT},
             glow_faces={"north": eye_slit(None, WOLF_EYE, 1.2, 1), "all": TRANSPARENT})
    geo.cube(head, atlas, (0.6, 7.6, -17.5), (1.2, 1, 0.3), {"all": TRANSPARENT},
             glow_faces={"north": eye_slit(None, WOLF_EYE, 1.2, 1), "all": TRANSPARENT})

    tail1 = geo.bone("tail1", "body", pivot=(0, 7, 7))
    geo.cube(tail1, atlas, (-0.8, 6, 7), (1.6, 1.6, 4), {"all": fur_fn}, rotation=(12, 0, 0))
    tail2 = geo.bone("tail2", "tail1", pivot=(0, 6, 11))
    geo.cube(tail2, atlas, (-0.7, 5.3, 11), (1.4, 1.4, 3), {"all": fur_fn}, rotation=(30, 10, 0))
    tail3 = geo.bone("tail3", "tail2", pivot=(0, 5.2, 14))
    geo.cube(tail3, atlas, (-0.55, 4.6, 14), (1.1, 1.1, 2.4), {"all": shade(WOLF_FUR, 1.1)}, rotation=(20, -14, 0))
    geo.cube(tail3, atlas, (-0.4, 4.4, 15.6), (0.8, 0.8, 1.4), {"all": shade(WOLF_FUR, 1.2)})  # tufo na ponta do rabo

    leg_pivots = {}
    for sx, sz, nm in ((-1, -1, "frontRight"), (1, -1, "frontLeft"), (-1, 1, "backRight"), (1, 1, "backLeft")):
        leg_piv = (sx * 2.6, 5, sz * 5)
        leg = geo.bone(nm, "body", pivot=leg_piv)
        # perna em 2 segmentos com joelho (organico, nao bloco reto)
        geo.cube(leg, atlas, (leg_piv[0] - 1, 2.3, leg_piv[2] - 1.1), (2, 2.7, 2.2), {"all": fur_fn}, rotation=(-sz * 10, 0, 0))
        lower = geo.bone(f"{nm}Lower", nm, pivot=(leg_piv[0], 2.3, leg_piv[2]))
        geo.cube(lower, atlas, (leg_piv[0] - 0.8, 0, leg_piv[2] - 0.9), (1.6, 2.3, 1.8), {"all": fur_fn})
        geo.cube(lower, atlas, (leg_piv[0] - 0.9, -0.3, leg_piv[2] - 1.3), (1.8, 0.6, 2.4), {"all": shade(WOLF_RIB, 0.9)})  # garra/pata
        leg_pivots[nm] = lower

    idle_move = {
        "idle": idle_clip({
            "body": {"position": (0, 0.4, 0)},
            "tail1": {"rotation": (10, 0, 0)}, "tail2": {"rotation": (10, 8, 0)}}, period=1.8,
            phase_map={"tail2": 0.1}),
        "move": move_clip({
            "frontRight": {"rotation": (22, 0, 0)}, "backLeft": {"rotation": (22, 0, 0)},
            "frontLeft": {"rotation": (-22, 0, 0)}, "backRight": {"rotation": (-22, 0, 0)},
            "tail1": {"rotation": (14, 0, 0)}}, period=0.4, phase_map={"tail1": 0.1}),
    }

    actions = {
        "windup": make_action_anim("alcateia_sombra", "windup", {
            "body": {"rotation": (10, 0, 0), "position": (0, -1.2, 0)}, "head": {"rotation": (-6, 0, 0)}}, 0.35, 0.15, 0.0,
            secondary={"tail1": ("body", 0.06, 1.3)}),
        "attack": make_action_anim("alcateia_sombra", "attack", {
            "body": {"position": (0, 1, 6), "rotation": (-14, 0, 0)}}, 0.07, 0.05, 0.13,
            secondary={"tail2": ("tail1", 0.07, 1.4)}),
        "recovery": make_action_anim("alcateia_sombra", "recovery", {
            "body": {"rotation": (0, 0, 70), "position": (0, -1.5, 0)}}, 0.1, 0.3, 0.2),
        "hit": make_action_anim("alcateia_sombra", "hit", {"body": {"rotation": (0, 0, 16)}}, 0.05, 0.05, 0.15),
        "death": make_death_anim({"body": {"rotation": (0, 0, 85)}, "root": {"position": (0, -3, 0)}}, 0.6),
    }
    return finish_and_convert("alcateia_sombra", geo, atlas, idle_move, actions)


# =========================================================== 6) VERME DUNAS
def build_verme_dunas():
    geo = Geo("geometry.fendas.verme_dunas", 3, 3, (0, 1.3, 0))
    atlas = new_atlas()

    body_fn = cel_v([WORM_BASE, WORM_MID, WORM_DARK])
    ridge_fn = cel_v([shade(WORM_DARK, 1.2), WORM_DARK])

    root = geo.bone("root", pivot=(0, 0, 0))
    seg_sizes = [10, 9, 7.5, 6, 4.5, 3]
    prev_z = 0
    body_bones = []
    for i, sz in enumerate(seg_sizes):
        piv = (0, sz / 2, -prev_z)
        parent = "root" if i == 0 else f"seg{i-1}"
        # leve rotacao alternada por segmento -> silhueta em S organica, nao reta
        rot_y = (6 if i % 2 == 0 else -6) * (1 if i > 0 else 0)
        seg = geo.bone(f"seg{i}", parent, pivot=piv, rotation=(0, rot_y, 0) if rot_y else None)
        geo.cube(seg, atlas, (-sz / 2, 0, -sz / 2 - prev_z), (sz, sz, sz), {"all": outlined(body_fn, OUTLINE, 1, "tb")})
        if i < len(seg_sizes) - 1:
            geo.cube(seg, atlas, (-0.6, sz - 0.5, -sz / 2 - prev_z - 0.8), (1.2, 1.6, 1.6), {"all": ridge_fn}, rotation=(20, 0, 0))  # espinho dorsal
        body_bones.append(f"seg{i}")
        prev_z += sz * 0.72

    mouth = geo.bone("mouth", "seg0", pivot=(0, 5, 0))
    for i in range(8):
        ang = 45 * i
        rad = math.radians(ang)
        px, pz = 4 * math.cos(rad), 4 * math.sin(rad)
        geo.cube(mouth, atlas, (px - 0.5, 4, pz - 0.5), (1, 2, 1), {"all": TRANSPARENT},
                 glow_faces={"all": lambda x, y, w_, h_: with_alpha(WORM_MOUTH, 200)}, rotation=(0, -ang, 0))
    geo.cube(mouth, atlas, (-3.5, 3, -0.5), (7, 0.8, 1), {"all": shade(WORM_DARK, 0.6)})  # labio/mandibula visivel
    for ang in (90, 270):
        rad = math.radians(ang)
        px, pz = 4 * math.cos(rad), 4 * math.sin(rad)
        geo.cube(mouth, atlas, (px - 0.5, 4, pz - 0.5), (1, 2.4, 1), {"all": TRANSPARENT},
                 glow_faces={"all": lambda x, y, w_, h_: with_alpha(WORM_MOUTH, 170)}, rotation=(0, -ang, 0))  # presas extras

    # franjas laterais organicas (quebra silhueta de "cilindro liso")
    prev_z = 0
    for i, sz in enumerate(seg_sizes):
        bonedict = next(b for b in geo.bones if b["name"] == f"seg{i}")
        for sgn in (-1, 1):
            geo.cube(bonedict, atlas, (sgn * (sz / 2), sz * 0.4, -sz / 2 - prev_z + sz * 0.3), (0.8, 1.6, sz * 0.5),
                     {"all": ridge_fn}, rotation=(0, 0, sgn * 18))
        prev_z += sz * 0.72

    idle_move = {
        "idle": idle_clip({"seg0": {"position": (0, 0.6, 0)}}, period=2.0),
        "move": move_clip({
            "seg1": {"rotation": (7, 0, 0)}, "seg2": {"rotation": (-7, 0, 0)},
            "seg3": {"rotation": (7, 0, 0)}, "seg4": {"rotation": (-6, 0, 0)},
            "seg5": {"rotation": (6, 0, 0)}}, period=0.7,
            phase_map={"seg2": 0.08, "seg3": 0.16, "seg4": 0.24, "seg5": 0.32}),
    }

    actions = {
        "windup": make_action_anim("verme_dunas", "windup", {
            "root": {"position": (0, -3, 0)}, "seg0": {"rotation": (0, 0, 0)}}, 0.6, 0.2, 0.0),
        "attack": make_action_anim("verme_dunas", "attack", {
            "root": {"position": (0, 2, 0)}, "mouth": {"rotation": (0, 180, 0)}}, 0.15, 0.15, 0.0),
        "recovery": make_action_anim("verme_dunas", "recovery", {
            "root": {"position": (0, -4, 0)}}, 0.1, 0.5, 0.4),
        "hit": make_action_anim("verme_dunas", "hit", {"seg0": {"rotation": (-10, 0, 0)}}, 0.05, 0.05, 0.15),
        "death": make_death_anim({"root": {"position": (0, -14, 0)}, "seg0": {"rotation": (30, 0, 0)}}, 0.9),
    }
    return finish_and_convert("verme_dunas", geo, atlas, idle_move, actions)


# ============================================================= 7) URSO MUSGO
def build_urso_musgo():
    geo = Geo("geometry.fendas.urso_musgo", 4, 4, (0, 1.6, 0))
    atlas = new_atlas()

    fur_fn = cel_v([BEAR_FUR, BEAR_FUR_D])
    moss_fn = cel_h([BEAR_MOSS, shade(BEAR_MOSS, 0.75)])
    hump_fn = cel_v([shade(BEAR_FUR, 1.1), BEAR_FUR])

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 10, 0))
    geo.cube(body, atlas, (-7, 6, -10), (14, 10, 20), {"all": outlined(fur_fn, OUTLINE, 1, "tb")})
    geo.cube(body, atlas, (-7.2, 14, -10.2), (14.4, 3, 20.4), {"north": moss_fn, "all": moss_fn})
    geo.cube(body, atlas, (-5.5, 15.5, -7), (11, 3.5, 7), {"all": hump_fn}, inflate=0.2)  # corcova/giba do ombro (massa organica)
    for dx, dz in ((-4, -4), (3, -1), (-2, 4), (4, 6), (0, 8)):
        geo.cube(body, atlas, (dx, 17, dz), (2, 2.4, 2), {"all": cel_v([BEAR_SHROOM, shade(BEAR_SHROOM, 0.7)])})

    # pescoco organico tapered conectando giba ao focinho (nao caixa reta)
    neck = geo.bone("neck", "body", pivot=(0, 13, -10))
    geo.cube(neck, atlas, (-3.4, 10, -14), (6.8, 6, 5), {"all": outlined(fur_fn, OUTLINE, 1, "tb")}, rotation=(14, 0, 0))

    head = geo.bone("head", "neck", pivot=(0, 11, -16))
    geo.cube(head, atlas, (-4, 8, -22), (8, 7, 7), {"all": fur_fn}, rotation=(-10, 0, 0))
    geo.cube(head, atlas, (-2.2, 8.4, -24.5), (4.4, 3.2, 3), {"all": shade(BEAR_FUR, 0.85)}, rotation=(-10, 0, 0))  # focinho afunilado
    geo.cube(head, atlas, (-3.6, 13.2, -17.5), (1.4, 1.4, 0.8), {"all": fur_fn})  # orelha esq
    geo.cube(head, atlas, (2.2, 13.2, -17.5), (1.4, 1.4, 0.8), {"all": fur_fn})  # orelha dir

    def leg(side, front):
        sx = -1 if side == "right" else 1
        zoff = -6 if front else 6
        piv = (sx * 5, 6, zoff)
        leg_b = geo.bone(f"{side}Leg{'F' if front else 'B'}", "body", pivot=piv)
        geo.cube(leg_b, atlas, (piv[0] - 2.5, 0, piv[2] - 3), (5, 6, 6), {"all": fur_fn})
        geo.cube(leg_b, atlas, (piv[0] - 2.6, -0.4, piv[2] - 3.6), (5.2, 1.4, 7), {"all": shade(fur_fn(0, 0, 1, 1), 0.75) if False else BEAR_FUR_D})  # pata larga
        return leg_b
    leg("right", True); leg("left", True); leg("right", False); leg("left", False)

    for dx, dz in ((-5, -5), (5, -4), (-5, 4), (5, 5), (-2, -8), (2, 9)):
        geo.cube(body, atlas, (dx, 17, dz), (1.6, 2, 1.6), {"all": cel_v([BEAR_SHROOM, shade(BEAR_SHROOM, 0.7)])})  # cogumelos extras
    geo.cube(head, atlas, (-0.6, 10, -22.2), (1.2, 1, 0.3), {"all": shade(BEAR_FUR, 0.6)})  # nariz
    geo.cube(body, atlas, (-7.4, 12, -8), (0.6, 4, 16), {"all": moss_fn})  # musgo descendo pela lateral do corpo
    for side, sx in (("right", -1), ("left", 1)):
        for front, zoff in ((True, -6), (False, 6)):
            legb = next(b for b in geo.bones if b["name"] == f"{side}Leg{'F' if front else 'B'}")
            geo.cube(legb, atlas, (sx * 5 - 2.4, -0.3, zoff - 3.2), (4.8, 0.8, 6.4), {"all": BEAR_FUR_D})  # pata/garra larga
    geo.cube(head, atlas, (-3.8, 13.5, -16), (1.6, 1.6, 1), {"all": fur_fn})  # tufo de pelo da orelha esq
    geo.cube(head, atlas, (2.2, 13.5, -16), (1.6, 1.6, 1), {"all": fur_fn})  # tufo de pelo da orelha dir

    idle_move = {
        "idle": idle_clip({
            "body": {"position": (0, 0.5, 0)}, "neck": {"rotation": (2, 0, 0)}}, period=2.0),
        "move": move_clip({
            "rightLegF": {"rotation": (18, 0, 0)}, "leftLegB": {"rotation": (18, 0, 0)},
            "leftLegF": {"rotation": (-18, 0, 0)}, "rightLegB": {"rotation": (-18, 0, 0)}}, period=0.65),
    }

    actions = {
        "windup": make_action_anim("urso_musgo", "windup", {
            "body": {"rotation": (-30, 0, 0), "position": (0, 4, 0)}}, 1.0, 0.0, 0.0),
        "attack": make_action_anim("urso_musgo", "attack", {
            "body": {"rotation": (20, 0, 0), "position": (0, -3, 4)}}, 0.2, 0.2, 0.0),
        "recovery": make_action_anim("urso_musgo", "recovery", {
            "body": {"rotation": (-10, 0, 0)}}, 0.1, 0.5, 0.2),
        "hit": make_action_anim("urso_musgo", "hit", {"body": {"rotation": (0, 0, 10)}}, 0.05, 0.05, 0.15),
        "death": make_death_anim({"body": {"rotation": (0, 0, 80)}, "root": {"position": (0, -4, 0)}}, 1.0),
    }
    return finish_and_convert("urso_musgo", geo, atlas, idle_move, actions)


ALL = {
    "bandido_raso": build_bandido_raso,
    "bandido_arqueiro": build_bandido_arqueiro,
    "cultista_iniciado": build_cultista_iniciado,
    "fanatico_adaga": build_fanatico_adaga,
    "alcateia_sombra": build_alcateia_sombra,
    "verme_dunas": build_verme_dunas,
    "urso_musgo": build_urso_musgo,
}

if __name__ == "__main__":
    import sys as _s
    wanted = _s.argv[1:] or list(ALL.keys())
    results = {}
    for name in wanted:
        results[name] = ALL[name]()
    print("OK", results)
