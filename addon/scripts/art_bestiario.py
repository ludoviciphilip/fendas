#!/usr/bin/env python3
"""Gera modelos, texturas, animações e entidades (RP+BP) do Bestiário do
Arquipélago Celeste (12 criaturas — ver docs/concept/bestiario_arquipelago.md).

NOVO gerador, separado de art_mobs.py/art_enemies.py (não os edita): importa
helpers de ambos por carregamento direto de arquivo (sem rodar seus blocos
__main__), igual ao padrão que art_enemies.py já usa para importar art_mobs.py.

Qualidade-alvo: build_zefira() em art_mobs.py (rosto pintado, camadas,
outer layers via inflate, cubos de detalhe, 3-4 tons + contorno crisp,
emissive glow + texture_set MER).

Técnica de combate/telegrafia: igual art_enemies.py — propriedade de entidade
`fendas:acao` (int) dirigindo uma animation controller com estados
windup/attack/recovery/hit/death por valor inteiro.

IMPORTANTE: respeita FENDAS_ADDON_ROOT (nunca escreve em addon/RP|BP reais
quando a env var aponta para outro lugar — usado para sandbox/review).
Rodar: FENDAS_ADDON_ROOT=/caminho/scratch/addon /usr/bin/python3 addon/scripts/art_bestiario.py
"""
import importlib.util
import math
import os
import random
from pathlib import Path

from PIL import Image

_HERE = Path(__file__).resolve().parent


def _load(modname, filename):
    spec = importlib.util.spec_from_file_location(modname, _HERE / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


art_mobs = _load("art_mobs_b", "art_mobs.py")
art_enemies = _load("art_enemies_b", "art_enemies.py")

# -------------------------------------------------------------- re-exports --
Atlas = art_mobs.Atlas
Geo = art_mobs.Geo
w = art_mobs.w
wpng = art_mobs.wpng
shade = art_mobs.shade
with_alpha = art_mobs.with_alpha
lerp = art_mobs.lerp
clamp = art_mobs.clamp
noise = art_mobs.noise
solid = art_mobs.solid
vgrad = art_mobs.vgrad
hgrad = art_mobs.hgrad
outlined = art_mobs.outlined
speckle = art_mobs.speckle
feather_rows = art_mobs.feather_rows
eye_slit = art_mobs.eye_slit
face_paint = art_mobs.face_paint
cloth_folds = art_mobs.cloth_folds
ragged_bottom = art_mobs.ragged_bottom
build_biped_leg = art_mobs.build_biped_leg
base_targeting = art_mobs.base_targeting
write_bp = art_mobs.write_bp
write_loot_empty = art_mobs.write_loot_empty
LOOT_EMPTY_PATH = art_mobs.LOOT_EMPTY_PATH
OUTLINE = art_mobs.OUTLINE

TRANSPARENT = art_enemies.TRANSPARENT
make_idle_move = art_enemies.make_idle_move
make_action_anim = art_enemies.make_action_anim
make_death_anim = art_enemies.make_death_anim
write_controller = art_enemies.write_controller
write_entity_full = art_enemies.write_entity_full
arm_bone = art_enemies.arm_bone
two_eyes_glow = art_enemies.two_eyes_glow
overlay = art_enemies.overlay
glow_box = art_enemies.glow_box
flat = art_enemies.flat
cel_v = art_enemies.cel_v

ROOT = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else _HERE.resolve().parent
RP, BP = ROOT / "RP", ROOT / "BP"
PREV = ROOT / "art_previews"


def render_preview(name, pose_anim=None, pose_t=0.0):
    import subprocess
    geo_file = RP / "models" / "entity" / f"{name}.geo.json"
    tex_file = RP / "textures" / "entity" / f"{name}.png"
    PREV.mkdir(parents=True, exist_ok=True)
    suffix = f"_{pose_anim}" if pose_anim else "_idle"
    out = PREV / f"{name}{suffix}.png"
    cmd = ["/usr/bin/python3", str(_HERE / "render_geo.py"), str(geo_file), str(tex_file), str(out)]
    if pose_anim:
        anim_file = RP / "animations" / f"{name}.animation.json"
        cmd += ["--pose", f"{anim_file}:animation.fendas.{name}.{pose_anim}:{pose_t}"]
    subprocess.run(cmd, check=True)
    return out


def crop_face(name, out_suffix="_face"):
    """recorta a face norte da cabeça (textura crua, útil pra revisar rosto)."""
    tex_file = RP / "textures" / "entity" / f"{name}.png"
    out = PREV / f"{name}{out_suffix}.png"
    img = Image.open(tex_file).convert("RGBA")
    up = img.resize((img.width * 6, img.height * 6), Image.NEAREST)
    up.save(out)
    return out


# ===================================================================== paleta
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


def flight_components(speed=0.22, fspeed=0.18):
    return {
        "minecraft:navigation.fly": {"can_path_over_water": True, "avoid_sun": False},
        "minecraft:movement.fly": {"max_turn": 30},
        "minecraft:can_fly": {},
        "minecraft:damage_sensor": {"triggers": [{"cause": "fall", "deals_damage": "no"}]},  # quem voa não se fere ao pousar
        "minecraft:flying_speed": {"value": fspeed},
        "minecraft:movement": {"value": speed},
        "minecraft:physics": {"has_gravity": False},
        "minecraft:jump.static": {},
    }


def hover_components(speed=0.2, fspeed=0.16):
    return {
        "minecraft:navigation.hover": {"can_path_over_water": True, "avoid_water": True},
        "minecraft:movement.hover": {},
        "minecraft:can_fly": {},
        "minecraft:damage_sensor": {"triggers": [{"cause": "fall", "deals_damage": "no"}]},  # quem voa não se fere ao pousar
        "minecraft:flying_speed": {"value": fspeed},
        "minecraft:movement": {"value": speed},
        "minecraft:physics": {"has_gravity": False},
        "minecraft:jump.static": {},
    }


def walk_components(speed=0.24):
    return {
        "minecraft:navigation.walk": {"can_path_over_water": True},
        "minecraft:movement.basic": {},
        "minecraft:movement": {"value": speed},
        "minecraft:jump.static": {},
        "minecraft:physics": {},  # v0.11.7: sem isso os andarilhos do Arquipélago flutuavam (sem gravidade)
        "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
    }


def base_comps(name, family, health, armor=0, melee_dmg=None, extra_family=()):
    comps = {
        **base_targeting(20, 20),
        "minecraft:nameable": {},
        "minecraft:persistent": {},
        "minecraft:loot": {"table": LOOT_EMPTY_PATH},
        "minecraft:health": {"value": health, "max": health},
        "minecraft:follow_range": {"value": 28, "max": 28},
        "minecraft:type_family": {"family": ["monster", "fendas_inimigo", name, *extra_family]},
    }
    if melee_dmg is not None:
        comps["minecraft:attack"] = {"damage": 0}  # dano real via script (fendas:acao); vanilla só persegue
        comps["minecraft:behavior.melee_attack"] = {"priority": 3, "track_target": True}
    # (minecraft:armor não existe no schema do BDS 26.x: derrubava a entidade inteira)
    return comps


def acao_props(n):
    return {"properties": {"fendas:acao": {"type": "int", "range": [0, n], "default": 0, "client_sync": True}}}


def build_entity(name, geo, atlas, idle_move, actions, acao_map, scale, spawn_egg, comps, extra_desc=None):
    write_entity_full(name, geo, atlas, idle_move, actions, acao_map, scale=scale, spawn_egg=spawn_egg)
    ed = acao_props(max(acao_map.keys()) if acao_map else 0)
    if extra_desc:
        ed.update(extra_desc)
    write_bp(name, comps, ed)
    print(f"{name}: {geo.cube_count} cubos")
    return geo.cube_count


# wing helper (reutilizado por aves/insetos com voo real) ---------------------
def layered_wing(geo, atlas, parent, side, shoulder, cov_fn, sec_fn, tip_fn, cov_size=(5, 7, 2),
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


def std_windup_attack_recovery(name, windup_bones, attack_bones, recovery_bones=None,
                                w_t=(0.7, 0.0, 0.05), a_t=(0.08, 0.1, 0.08), r_t=(0.05, 0.0, 0.6),
                                secondary=None):
    """Monta o trio padrão windup/attack/recovery (telegrafia §DESIGN.md 2.4).
    Nota: rise/fall nunca exatamente 0 (division-by-zero no preview de render_geo.eval_pose;
    o motor real do Bedrock tolera, mas o preview não — 0.05s de ease não muda a sensação).
    `secondary`: opcional {bone_2a_ordem: (bone_pai, lag_s, falloff)} -- cauda/crista/antena
    seguindo o corpo com atraso de fase nos 3 clipes (anim_lib.follow_through)."""
    out = {}
    out["windup"] = make_action_anim(name, "windup", windup_bones, *w_t, secondary=secondary)
    out["attack"] = make_action_anim(name, "attack", attack_bones, *a_t, secondary=secondary)
    out["recovery"] = make_action_anim(name, "recovery", recovery_bones or {}, *r_t, secondary=secondary)
    return out


# =============================================================================
# ILHA: NINHO PARTIDO
# =============================================================================

# ---------------------------------------------------------- 1) GRALHA-TEMPESTADE
def build_gralha_tempestade():
    rng = random.Random(9001)
    geo = Geo("geometry.fendas.gralha_tempestade", 3, 3, (0, 1.3, 0))
    atlas = Atlas(with_glow=True)
    skin = outlined(speckle(rng, GULL_GREY, shade(GULL_GREY, 1.1), 0.1, 0.06), OUTLINE, 1, "tb")

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 14, 0), rotation=(14, 0, 0))
    geo.cube(body, atlas, (-3, 11, -6), (6, 5, 12), {"all": skin})
    neck = geo.bone("neck", "body", pivot=(0, 15, -5), rotation=(25, 0, 0))
    geo.cube(neck, atlas, (-1.5, 14, -7), (3, 6, 3), {"all": skin})
    head = geo.bone("head", "neck", pivot=(0, 19.5, -8))
    geo.cube(head, atlas, (-2, 18, -11), (4, 4, 5), {"all": skin},
             glow_faces={"north": glow_box(CYAN_GLOW, cx=0.3, cy=0.5, rw=0.14, rh=0.14),
                         "all": TRANSPARENT})
    geo.cube(head, atlas, (-2, 18, -11), (4, 4, 5), {"all": TRANSPARENT},
             glow_faces={"east": glow_box(CYAN_GLOW, cx=0.5, cy=0.5, rw=0.18, rh=0.14), "all": TRANSPARENT})
    geo.cube(head, atlas, (-1, 17.5, -13), (2, 1, 3), {"all": solid(rng, (205, 175, 80, 255))})

    layered_wing(geo, atlas, "body", "right", (-3, 15, 0), feather_rows(rng, GULL_GREY, GULL_DARK, 3),
                 feather_rows(rng, GULL_GREY, GULL_DARK, 4),
                 feather_rows(rng, SKY_WHITE, CYAN_GLOW, 4), cov_size=(5, 1, 6), sec_size=(9, 1, 6),
                 n_primaries=3, prim_len=10, prim_w=3, fan=24, base_rot=(0, 10, 4))
    layered_wing(geo, atlas, "body", "left", (3, 15, 0), feather_rows(rng, GULL_GREY, GULL_DARK, 3),
                 feather_rows(rng, GULL_GREY, GULL_DARK, 4),
                 feather_rows(rng, SKY_WHITE, CYAN_GLOW, 4), cov_size=(5, 1, 6), sec_size=(9, 1, 6),
                 n_primaries=3, prim_len=10, prim_w=3, fan=24, base_rot=(0, 10, 4))

    tail = geo.bone("tail", "body", pivot=(0, 12, 6))
    for i, (ang, ln) in enumerate(((-16, 5), (0, 7), (16, 4))):
        geo.cube(tail, atlas, (-0.6, 10.5, 6), (1.2, 1, ln), {"all": feather_rows(rng, GULL_DARK, GULL_GREY, 3)},
                 rotation=(70, ang, 0))

    foot_fn = solid(rng, (205, 175, 80, 255))
    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-1.8, 11, 2), (1.2, 2, 1.2), (1, 2, 1), (1.6, 1, 2.4),
                     solid(rng, shade(GULL_GREY, 0.8)), foot_fn, foot_fn, foot_fn, 3)
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (1.8, 11, 2), (1.2, 2, 1.2), (1, 2, 1), (1.6, 1, 2.4),
                     solid(rng, shade(GULL_GREY, 0.8)), foot_fn, foot_fn, foot_fn, 3)

    idle_move = make_idle_move(
        {"root": {"position": [0, "math.sin(query.life_time * 90) * 1.2 + 2", 0]},
         "neck": {"rotation": ["25 + math.sin(query.life_time * 70) * 10", "math.sin(query.life_time * 50) * 14", 0]},
         "rightWing": {"rotation": [0, "10 + math.sin(query.life_time * 260) * 18", "-4 - math.sin(query.life_time * 260) * 10"]},
         "leftWing": {"rotation": [0, "-10 - math.sin(query.life_time * 260) * 18", "4 + math.sin(query.life_time * 260) * 10"]}},
        {"body": {"rotation": ["14 + query.modified_move_speed * 12", 0, 0]},
         "rightWing": {"rotation": [0, "18 + math.sin(query.modified_distance_moved * 50) * 30", 0]},
         "leftWing": {"rotation": [0, "-18 - math.sin(query.modified_distance_moved * 50) * 30", 0]}})

    actions = {}
    actions.update(std_windup_attack_recovery(
        "gralha_tempestade",
        {"neck": {"rotation": (-20, 0, 0)}, "rightWing": {"rotation": (0, -16, 0)}, "leftWing": {"rotation": (0, 16, 0)}},
        {"body": {"rotation": (30, 0, 0)}, "neck": {"rotation": (10, 0, 0)}},
        {"rightWing": {"rotation": (0, 20, 0)}, "leftWing": {"rotation": (0, -20, 0)}},
        secondary={"tail": ("body", 0.1, 1.2)}))
    actions["hit"] = make_action_anim("gralha_tempestade", "hit", {"body": {"rotation": (-14, 0, 0)}}, 0.08, 0.05, 0.12)
    actions["death"] = make_death_anim(
        {"body": {"rotation": (70, 0, 0)}, "rightWing": {"rotation": (0, 0, 60)}, "leftWing": {"rotation": (0, 0, -60)}}, 0.8)

    acao_map = {1: "windup", 2: "attack", 3: "recovery", 4: "hit", 5: "death"}
    comps = base_comps("gralha_tempestade", "gralha_tempestade", health=16, melee_dmg=5)
    comps.update(flight_components(0.24, 0.2))
    comps["minecraft:collision_box"] = {"width": 0.6, "height": 1.0}
    comps["minecraft:behavior.circle_around_anchor"] = {"priority": 3, "goal_radius": 1,
                                                          "height_offset_range": {"min": -2, "max": 2},
                                                          "height_above_target_range": {"min": 5, "max": 10}}
    comps["minecraft:behavior.swoop_attack"] = {"priority": 2}
    comps["minecraft:breathable"] = {"breathes_air": True}
    return build_entity("gralha_tempestade", geo, atlas, idle_move, actions, acao_map,
                         scale="0.9", spawn_egg=("#c6cdd6", "#5a606c"), comps=comps)


# ---------------------------------------------------------- 2) HARPIA DO PENHASCO
def build_harpia_penhasco():
    rng = random.Random(9002)
    geo = Geo("geometry.fendas.harpia_penhasco", 4, 5, (0, 1.8, 0))
    atlas = Atlas(with_glow=True)
    STONE_SKIN = art_mobs.STONE
    skin = outlined(speckle(rng, STONE_SKIN, GULL_GREY, 0.14, 0.06), OUTLINE, 1, "tb")

    root = geo.bone("root", pivot=(0, 0, 0))
    # pernas de ave invertidas primeiro (quebra radical: joelho pra tras)
    def bird_leg(side, pivot):
        sx = -1 if side == "right" else 1
        leg = geo.bone(f"{side}Leg", "root", pivot=pivot)
        geo.cube(leg, atlas, (pivot[0] - 1.5, pivot[1] - 5, pivot[2] - 1.5), (3, 5, 3), {"all": skin})
        knee = geo.bone(f"{side}Knee", f"{side}Leg", pivot=(pivot[0], pivot[1] - 5, pivot[2] - 1), rotation=(-55, 0, 0))
        geo.cube(knee, atlas, (pivot[0] - 1.3, pivot[1] - 10, pivot[2] - 3), (2.6, 5, 3), {"all": skin})
        foot = geo.bone(f"{side}Foot", f"{side}Knee", pivot=(pivot[0], pivot[1] - 10, pivot[2] - 4.5))
        geo.cube(foot, atlas, (pivot[0] - 2.5, pivot[1] - 11, pivot[2] - 7), (5, 2, 6), {"all": solid(rng, GOLD, 0.06)})
        return leg
    bird_leg("right", (-2.5, 13, 0))
    bird_leg("left", (2.5, 13, 0))

    body = geo.bone("body", "root", pivot=(0, 15, 0))
    geo.cube(body, atlas, (-3.5, 13, -2.5), (7, 10, 5), {"all": skin})
    chest = geo.bone("chest", "body", pivot=(0, 18, -2.5))
    geo.cube(chest, atlas, (-3, 15, -3.2), (6, 6, 1.2), {"all": solid(rng, shade(GULL_GREY, 1.05))})

    head = geo.bone("head", "body", pivot=(0, 23, -2))
    FACE_SKIN = shade(STONE_SKIN, 1.05)
    face = overlay(solid(rng, FACE_SKIN, 0.05),
                    two_eyes_glow(CYAN_GLOW, gap=0.26, eye_w=0.12, eye_h=0.18, eye_y=0.46))
    geo.cube(head, atlas, (-3, 22, -5), (6, 6, 6), {"north": face, "all": solid(rng, FACE_SKIN, 0.05)},
             glow_faces={"north": two_eyes_glow(CYAN_GLOW, gap=0.26, eye_w=0.12, eye_h=0.18, eye_y=0.46), "all": TRANSPARENT})
    for dx in (-2.2, 0, 2.2):
        geo.cube(head, atlas, (dx - 0.4, 27.6, -4.5), (0.8, 2.6, 1), {"all": solid(rng, GOLD, 0.06)}, rotation=(0, 0, dx * 5))

    # asa funcional unica (direita, canon da lore de "metade transformacao")
    layered_wing(geo, atlas, "body", "right", (-3.5, 20, 1), feather_rows(rng, STONE_SKIN, GULL_DARK, 3),
                 feather_rows(rng, STONE_SKIN, GULL_DARK, 4), feather_rows(rng, GULL_GREY, STONE_D, 4),
                 cov_size=(5, 8, 1.4), sec_size=(7, 9, 1.3), n_primaries=4, prim_len=10, prim_w=3, fan=30,
                 base_rot=(0, 24, 8))
    # v0.11.1: a asa única lia como bug no jogo — harpia ganha as duas asas (a esquerda um pouco menor/rasgada)
    layered_wing(geo, atlas, "body", "left", (3.5, 20, 1), feather_rows(rng, STONE_SKIN, GULL_DARK, 3),
                 feather_rows(rng, STONE_SKIN, GULL_DARK, 4), feather_rows(rng, GULL_GREY, STONE_D, 4),
                 cov_size=(5, 8, 1.4), sec_size=(6, 8, 1.3), n_primaries=3, prim_len=9, prim_w=3, fan=26,
                 base_rot=(0, 24, 8))
    # braco humano direito com garra de pedra (assimetria: braco atrofiado sob a asa do outro lado)
    claw = arm_bone(geo, atlas, "body", "left", (3.5, 20, 0), (2.4, 8, 2.4), (2.6, 5, 2.6),
                     solid(rng, FACE_SKIN, 0.05), solid(rng, GOLD, 0.06))
    geo.cube(claw, atlas, (1.5, 9, -1.5), (3, 3, 4), {"all": solid(rng, GOLD_D, 0.08)})  # garra
    geo.cube(body, atlas, (-5.2, 17, -1), (1.6, 5, 2), {"all": solid(rng, shade(STONE_SKIN, 0.75))})  # braco atrofiado

    idle_move = make_idle_move(
        {"root": {"position": [0, "math.sin(query.life_time * 70) * 1.5 + 2", 0]},
         "rightWing": {"rotation": [0, "24 + math.sin(query.life_time * 150) * 12", 0]},
         "leftWing": {"rotation": [0, "-24 - math.sin(query.life_time * 150) * 12", 0]},
         "head": {"rotation": [0, "math.sin(query.life_time * 40) * 12", 0]}},
        {"body": {"rotation": ["query.modified_move_speed * 10", 0, 0]},
         "rightWing": {"rotation": [0, "30 + math.sin(query.modified_distance_moved * 40) * 30", 0]},
         "leftWing": {"rotation": [0, "-30 - math.sin(query.modified_distance_moved * 40) * 30", 0]}})

    actions = {}
    actions.update(std_windup_attack_recovery(
        "harpia_penhasco",
        {"leftArm": {"rotation": (-70, 0, 0)}, "rightWing": {"rotation": (0, -10, 0)}},
        {"leftArm": {"rotation": (40, 0, 0)}, "body": {"rotation": (12, 20, 0)}},
        {"leftArm": {"rotation": (0, 0, 0)}}))
    actions["windup_dive"] = make_action_anim("harpia_penhasco", "windup_dive", {"rightWing": {"rotation": (0, 0, -20)}, "head": {"rotation": (-20, 0, 0)}}, 0.9, 0.0, 0.05)
    actions["attack_dive"] = make_action_anim("harpia_penhasco", "attack_dive", {"body": {"rotation": (55, 0, 0)}, "leftArm": {"rotation": (-80, 0, 0)}}, 0.08, 0.1, 0.08)
    actions["hit"] = make_action_anim("harpia_penhasco", "hit", {"body": {"rotation": (-10, 0, 0)}}, 0.08, 0.05, 0.12)
    actions["death"] = make_death_anim({"rightWing": {"rotation": (0, 70, 0)}, "body": {"rotation": (0, 0, 90)}}, 1.0)

    acao_map = {1: "windup", 2: "attack", 3: "recovery", 4: "windup_dive", 5: "attack_dive", 6: "hit", 7: "death"}
    comps = base_comps("harpia_penhasco", "harpia_penhasco", health=38, armor=2, melee_dmg=7, extra_family=("elite",))
    comps.update(flight_components(0.26, 0.22))
    comps["minecraft:collision_box"] = {"width": 0.8, "height": 2.2}
    comps["minecraft:behavior.swoop_attack"] = {"priority": 2}
    comps["minecraft:breathable"] = {"breathes_air": True}
    return build_entity("harpia_penhasco", geo, atlas, idle_move, actions, acao_map,
                         scale="1.1", spawn_egg=("#8e949c", "#f2d15c"), comps=comps)


# ---------------------------------------------------------- 3) MATRIARCA DO NINHO
def radial_feather_ring(geo, atlas, parent, prefix, piv_y, piv_z, n, radius, size, rot_x, tex_fn,
                         inflate=0.15, glow_fn=None, rotation_extra=0.0):
    """Anel radial de penas/espinhos (gola, crista) -- cada pena e um bone proprio
    (permite balancar/pulsar individualmente em animacoes futuras sem recriar o anel)."""
    ring_name = f"{prefix}Ring"
    ring = geo.bone(ring_name, parent, pivot=(0, piv_y, piv_z))
    fw, fh, fd = size
    for i in range(n):
        ang = i * (360 / n) + rotation_extra
        rad = math.radians(ang)
        px, pz = radius * math.sin(rad), piv_z - radius * math.cos(rad)
        feather = geo.bone(f"{prefix}{i}", ring_name, pivot=(px, piv_y, pz), rotation=(rot_x, ang, 0))
        kwargs = {}
        if glow_fn:
            kwargs["glow_faces"] = {"all": glow_fn}
        geo.cube(feather, atlas, (px - fw / 2, piv_y - fh * 0.1, pz - fd / 2), size, {"all": tex_fn},
                 inflate=inflate, **kwargs)
    return ring


def build_matriarca_ninho():
    rng = random.Random(9003)
    geo = Geo("geometry.fendas.matriarca_ninho", 8, 9, (0, 3, 0))
    atlas = Atlas(with_glow=True)
    skin = outlined(speckle(rng, GULL_GREY, GULL_DARK, 0.1, 0.06), OUTLINE, 1, "tb")
    skin_dark = outlined(speckle(rng, shade(GULL_GREY, 0.78), GULL_DARK, 0.12, 0.06), OUTLINE, 1, "tb")
    breast = vgrad(rng, shade(GULL_GREY, 1.1), shade(GULL_GREY, 0.85), 0.06)
    plume = feather_rows(rng, GULL_GREY, GULL_DARK, 4)

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 18, 0))
    geo.cube(body, atlas, (-7, 11, -11), (14, 12, 22), {"all": skin})
    geo.cube(body, atlas, (-5.4, 12, -11.3), (10.8, 8.5, 2), {"all": breast})  # peito claro -- 2o tom
    geo.cube(body, atlas, (-7.6, 14.5, 3.5), (15.2, 9, 8), {"all": plume}, inflate=0.25)  # dorso emplumado -- camada outer

    neck = geo.bone("neck", "body", pivot=(0, 20, -10), rotation=(18, 0, 0))
    geo.cube(neck, atlas, (-3, 17, -14), (6, 8, 6), {"all": skin})
    geo.cube(neck, atlas, (-3.3, 17, -14.3), (6.6, 8.6, 6.6), {"all": plume}, inflate=0.16)  # penugem do pescoco

    # gola de penas eriçadas em 2 camadas (coberteiras curtas por baixo + espinhos longos emissivos por cima --
    # quebra de silhueta radial, unica no roster aereo, agora com profundidade real)
    radial_feather_ring(geo, atlas, "neck", "collarR", 19.6, -12, 8, 3, (5.2, 3.2, 1.1),
                         -8, feather_rows(rng, GULL_GREY, GULL_DARK, 2), inflate=0.08)
    collar = geo.bone("collar", "neck", pivot=(0, 20, -12))
    for i in range(8):
        ang = i * 45
        rad = math.radians(ang)
        px, pz = 5 * math.sin(rad), -5 * math.cos(rad) - 12
        glow_amt = 95 if i % 2 == 0 else 55
        feather = geo.bone(f"collarF{i}", "collar", pivot=(px, 20, pz), rotation=(-20, ang, 0))
        geo.cube(feather, atlas, (px - 5, 19, pz - 0.5), (10, 6, 1), {"all": feather_rows(rng, GULL_GREY, CYAN_GLOW, 3)},
                 inflate=0.2, glow_faces={"all": (lambda x, y, w_, h_, ga=glow_amt: with_alpha(CYAN_GLOW, ga if y < 2 else 0))})

    head = geo.bone("head", "neck", pivot=(0, 22, -16))
    geo.cube(head, atlas, (-4, 20, -20), (8, 8, 9), {"all": skin},
             glow_faces={"north": two_eyes_glow(CYAN_GLOW, gap=0.25, eye_w=0.2, eye_h=0.26, eye_y=0.46), "all": TRANSPARENT})
    for bx in (-2.6, 1.2):  # sobrancelha dupla localizada sobre cada olho (nao um visor inteiro)
        geo.cube(head, atlas, (bx, 25.2, -20.3), (1.4, 1.1, 2), {"all": skin_dark}, inflate=0.03)

    # crista de penas eriçadas: leque amplo radiando do topo/nuca (coroa, nao um cone unico --
    # tecnica do halo da Zefira aplicada em arco largo com alturas variaveis)
    geo.bone("crest", "head", pivot=(0, 27, -14))
    n_spikes = 7
    for i in range(n_spikes):
        t = i / (n_spikes - 1)
        ang = -75 + t * 150
        hgt = 3.5 + 4.5 * (1 - abs(t - 0.5) * 2)
        rad = math.radians(ang)
        px = 3.8 * math.sin(rad)
        pz = -14 - 1.6 * math.cos(rad)
        spike = geo.bone(f"crestSpike{i}", "crest", pivot=(px, 27, pz), rotation=(-32 - 8 * abs(t - 0.5) * 2, ang * 0.5, 0))
        geo.cube(spike, atlas, (px - 0.7, 27, pz - 0.7), (1.4, hgt, 1.4), {"all": feather_rows(rng, SKY_WHITE, STORM_BLUE, 2)},
                 glow_faces={"all": lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 110 if y < 1 else 0)})

    # bico com profundidade real: mandibula superior em gancho (inflate) + inferior mais curta
    beak_u = geo.bone("beakUpper", "head", pivot=(0, 22.6, -24))
    geo.cube(beak_u, atlas, (-2.2, 21.2, -26.8), (4.4, 2.6, 6.8), {"all": solid(rng, GOLD, 0.06)}, inflate=0.12)
    geo.cube(beak_u, atlas, (-1.6, 20.9, -29.4), (3.2, 1.7, 2.4), {"all": solid(rng, GOLD_D, 0.08)})  # ponta em gancho
    beak_l = geo.bone("beakLower", "head", pivot=(0, 20.4, -24))
    geo.cube(beak_l, atlas, (-1.8, 19.6, -25.6), (3.6, 1.2, 4.6), {"all": solid(rng, shade(GOLD_D, 0.85), 0.07)})

    rwing = layered_wing(geo, atlas, "body", "right", (-7, 20, -2), feather_rows(rng, GULL_GREY, GULL_DARK, 3),
                 feather_rows(rng, GULL_GREY, GULL_DARK, 5), feather_rows(rng, SKY_WHITE, STORM_BLUE, 5),
                 cov_size=(8, 2, 10), sec_size=(14, 2, 10), n_primaries=5, prim_len=14, prim_w=4, fan=26,
                 base_rot=(0, 6, 2))
    lwing = layered_wing(geo, atlas, "body", "left", (7, 20, -2), feather_rows(rng, GULL_GREY, GULL_DARK, 3),
                 feather_rows(rng, GULL_GREY, GULL_DARK, 5), feather_rows(rng, SKY_WHITE, STORM_BLUE, 5),
                 cov_size=(8, 2, 10), sec_size=(14, 2, 10), n_primaries=5, prim_len=14, prim_w=4, fan=26,
                 base_rot=(0, 6, 2))
    for wing, sx in ((rwing, -1), (lwing, 1)):
        for i in range(3):  # tufos de coberteiras (detail cubes) -- quebra a leitura "placa unica"
            geo.cube(wing, atlas, (sx * 7 - (2 if sx > 0 else 0), 21 + i * 1.6, -3.5 - i * 0.6), (2, 1.6, 1.4),
                     {"all": feather_rows(rng, SKY_WHITE, GULL_GREY, 2)}, inflate=0.1)

    # pernas (direita com garra quebrada em angulo torto -- assimetria de lore); talons de verdade nas patas
    talon = solid(rng, GOLD_D, 0.1)
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (4, 11, 4), (4, 7, 4), (3, 6, 3), (5, 3, 7),
                     solid(rng, shade(GULL_GREY, 0.8)), outlined(solid(rng, GOLD, 0.06), GOLD_D, 1, "tb"),
                     solid(rng, GOLD_D, 0.08), talon, 3)
    rleg = build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-4, 11, 4), (4, 7, 4), (3, 6, 3), (5, 3, 7),
                           solid(rng, shade(GULL_GREY, 0.8)), outlined(solid(rng, GOLD, 0.06), GOLD_D, 1, "tb"),
                           solid(rng, shade(GOLD_D, 0.6)), talon, 3)
    rleg["rotation"] = [0, 0, -14]

    idle_move = make_idle_move(
        {"root": {"position": [0, "math.sin(query.life_time * 50) * 1.0 + 1", 0]},
         "collar": {"rotation": [0, "math.sin(query.life_time * 80) * 6", 0]},
         "crest": {"rotation": ["math.sin(query.life_time * 70) * 4", 0, 0]},
         "rightWing": {"rotation": [0, "6 + math.sin(query.life_time * 60) * 4", 0]},
         "leftWing": {"rotation": [0, "-6 - math.sin(query.life_time * 60) * 4", 0]}},
        {"body": {"rotation": ["query.modified_move_speed * 6", 0, 0]}})

    actions = {}
    actions.update(std_windup_attack_recovery(
        "matriarca_ninho", {"neck": {"rotation": (-25, 0, 0)}, "collar": {"rotation": (0, 0, 0)}},
        {"neck": {"rotation": (20, 0, 0)}}, {"neck": {"rotation": (-10, 0, 0)}},
        w_t=(0.8, 0.0, 0.05), a_t=(0.1, 0.1, 0.15), r_t=(0.05, 0.0, 0.9)))
    actions["windup_wingstorm"] = make_action_anim("matriarca_ninho", "windup_wingstorm",
        {"rightWing": {"rotation": (0, 0, -20)}, "leftWing": {"rotation": (0, 0, 20)}}, 1.0, 0.0, 0.05)
    actions["attack_wingstorm"] = make_action_anim("matriarca_ninho", "attack_wingstorm",
        {"rightWing": {"rotation": (0, 0, 35)}, "leftWing": {"rotation": (0, 0, -35)}}, 0.1, 0.2, 0.1)
    actions["enrage"] = make_action_anim("matriarca_ninho", "enrage", {"neck": {"rotation": (-10, 0, 0)}}, 0.1, 0.3, 0.1)
    actions["hit"] = make_action_anim("matriarca_ninho", "hit", {"body": {"rotation": (-6, 0, 0)}}, 0.08, 0.05, 0.12)
    actions["death"] = make_death_anim({"body": {"rotation": (60, 0, 0)}, "neck": {"rotation": (40, 0, 0)}}, 1.5)

    acao_map = {1: "windup", 2: "attack", 3: "recovery", 4: "windup_wingstorm", 5: "attack_wingstorm",
                6: "enrage", 7: "hit", 8: "death"}
    comps = base_comps("matriarca_ninho", "matriarca_ninho", health=120, armor=4, melee_dmg=12,
                        extra_family=("miniboss",))
    comps.update(walk_components(0.22))
    comps["minecraft:collision_box"] = {"width": 2.6, "height": 2.8}
    comps["minecraft:boss"] = {"should_darken_sky": False, "hud_range": 55}
    return build_entity("matriarca_ninho", geo, atlas, idle_move, actions, acao_map,
                         scale="1.0", spawn_egg=("#c6cdd6", "#78f0ff"), comps=comps,
                         extra_desc={"is_spawnable": False})


# =============================================================================
# ILHA: MINA FLUTUANTE
# =============================================================================

# ---------------------------------------------------------- 4) SENTINELA DE MARMORE
def build_sentinela_marmore():
    rng = random.Random(9004)
    geo = Geo("geometry.fendas.sentinela_marmore", 5, 5, (0, 2.0, 0))
    atlas = Atlas(with_glow=True)
    marble = outlined(speckle(rng, STONE, STONE_D, 0.1, 0.05), OUTLINE, 1, "t")
    crack = overlay(marble, lambda x, y, w_, h_: shade(GOLD, 0.9) if (x * 5 + y * 3) % 11 == 0 else None)

    root = geo.bone("root", pivot=(0, 0, 0))
    pedestal = geo.bone("pedestal", "root", pivot=(0, 1, 0))
    geo.cube(pedestal, atlas, (-4.5, 0, -4.5), (9, 2, 9), {"all": solid(rng, STONE_D, 0.05)})
    body = geo.bone("body", "pedestal", pivot=(0, 11, 0))
    geo.cube(body, atlas, (-6.5, 2, -5.5), (13, 16, 11), {"all": crack},
             glow_faces={"north": two_eyes_glow(GOLD, gap=0.27, eye_w=0.14, eye_h=0.18, eye_y=0.76), "all": TRANSPARENT})
    geo.cube(body, atlas, (-7.2, 15, -6), (6, 5, 6), {"all": solid(rng, STONE, 0.05)})  # ombreira esq maior

    def arm(side, big):
        sx = -1 if side == "right" else 1
        sz = (6, 18, 6) if big else (5.6, 17, 5.6)
        a = arm_bone(geo, atlas, "body", side, (sx * 9, 16, 0), sz, (0, 0, 0), marble, marble)
        fw = 6.6 if big else 5
        geo.cube(a, atlas, (sx * 9 - (0 if sx > 0 else fw), 16 - sz[1] - 3, -fw / 2), (fw, 3, fw), {"all": solid(rng, STONE_D, 0.05)})
        return a
    arm("right", True)
    arm("left", False)
    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-3.2, 2, 0), (3.5, 7, 3.5), (3, 7, 3), (4.5, 2, 6),
                     marble, marble, solid(rng, STONE_D, 0.05), None, 0)
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (3.2, 2, 0), (3.5, 7, 3.5), (3, 7, 3), (4.5, 2, 6),
                     marble, marble, solid(rng, STONE_D, 0.05), None, 0)

    idle_move = make_idle_move({"root": {"position": [0, 0, 0]}}, {"body": {"rotation": ["query.modified_move_speed * 4", 0, 0]}})
    actions = {}
    actions.update(std_windup_attack_recovery(
        "sentinela_marmore", {"rightArm": {"rotation": (-130, 0, 0)}, "leftArm": {"rotation": (-130, 0, 0)}},
        {"rightArm": {"rotation": (40, 0, 0)}, "leftArm": {"rotation": (40, 0, 0)}}, {},
        w_t=(0.9, 0.0, 0.05), a_t=(0.1, 0.1, 0.1), r_t=(0.05, 0.0, 0.8)))
    actions["hit"] = make_action_anim("sentinela_marmore", "hit", {"body": {"rotation": (-5, 0, 0)}}, 0.08, 0.05, 0.1)
    actions["death"] = make_death_anim({"body": {"rotation": (0, 0, 90)}, "rightArm": {"rotation": (-30, 0, 0)}}, 1.0)
    acao_map = {1: "windup", 2: "attack", 3: "recovery", 4: "hit", 5: "death"}
    comps = base_comps("sentinela_marmore", "sentinela_marmore", health=46, armor=6, melee_dmg=9)
    comps.update(walk_components(0.18))
    comps["minecraft:collision_box"] = {"width": 1.1, "height": 2.3}
    return build_entity("sentinela_marmore", geo, atlas, idle_move, actions, acao_map,
                         scale="1.15", spawn_egg=("#8e949c", "#f2d15c"), comps=comps)


# ---------------------------------------------------------- 5) ATIRADOR DE QUARTZO
def build_atirador_quartzo():
    rng = random.Random(9005)
    geo = Geo("geometry.fendas.atirador_quartzo", 4, 5, (0, 1.8, 0))
    atlas = Atlas(with_glow=True)
    quartz = outlined(speckle(rng, QUARTZ, STONE, 0.12, 0.05), OUTLINE, 1, "t")

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 12, 0))
    geo.cube(body, atlas, (-3.5, 8, -2.5), (7, 12, 5), {"all": quartz})
    geo.cube(body, atlas, (-1, 13, -3.1), (2, 2, 0.4), {"all": TRANSPARENT},
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 210)})  # nucleo do peito

    head = geo.bone("head", "body", pivot=(0, 20, -1))
    face = overlay(solid(rng, QUARTZ, 0.04),
                    lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 200) if (abs(x / max(1, w_ - 1) - 0.5) < 0.1 and abs(y / max(1, h_ - 1) - 0.46) < 0.1) else None)
    geo.cube(head, atlas, (-3, 18, -3.5), (6, 7, 6), {"north": face, "all": quartz},
             glow_faces={"north": glow_box(CYAN_GLOW, cx=0.5, cy=0.46, rw=0.1, rh=0.1), "all": TRANSPARENT})

    arm_bone(geo, atlas, "body", "left", (3.5, 19, 0), (2, 8, 2), (1.8, 3, 1.8), quartz, quartz)
    bow = geo.bone("rightArm", "body", pivot=(-3.5, 19, 0))
    for i, (dy, ang) in enumerate(((0, -20), (-6, 0), (-12, 20))):
        geo.cube(bow, atlas, (-5, 19 + dy - 3, -1), (2, 6, 2), {"all": outlined(quartz, CYAN_GLOW, 1, "l")}, rotation=(0, 0, ang))

    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-1.8, 8, 0), (2, 6, 2), (1.8, 6, 1.8), (2.2, 1.5, 3),
                     quartz, quartz, solid(rng, STONE_D, 0.05), None, 0)
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (1.8, 8, 0), (2, 6, 2), (1.8, 6, 1.8), (2.2, 1.5, 3),
                     quartz, quartz, solid(rng, STONE_D, 0.05), None, 0)

    idle_move = make_idle_move(
        {"root": {"position": [0, "math.sin(query.life_time * 60) * 0.8 + 0.5", 0]}},
        {"body": {"rotation": ["query.modified_move_speed * 8", 0, 0]}})
    actions = {}
    actions["windup_charge"] = make_action_anim("atirador_quartzo", "windup_charge", {"rightArm": {"rotation": (0, 0, -10)}}, 0.8, 0.0, 0.05)
    actions["attack_shoot"] = make_action_anim("atirador_quartzo", "attack_shoot", {"rightArm": {"rotation": (0, 0, 14)}}, 0.05, 0.05, 0.1)
    actions["recovery_reload"] = make_action_anim("atirador_quartzo", "recovery_reload", {"body": {"rotation": (-4, 0, 0)}}, 0.05, 0.0, 0.6)
    actions["hit"] = make_action_anim("atirador_quartzo", "hit", {"body": {"rotation": (-8, 0, 0)}}, 0.08, 0.05, 0.1)
    actions["death"] = make_death_anim({"body": {"rotation": (0, 0, 90)}}, 0.7)
    acao_map = {1: "windup_charge", 2: "attack_shoot", 3: "recovery_reload", 4: "hit", 5: "death"}
    comps = base_comps("atirador_quartzo", "atirador_quartzo", health=18, melee_dmg=0)
    comps.update(walk_components(0.26))
    comps["minecraft:collision_box"] = {"width": 0.6, "height": 1.9}
    # à distância: o tiro sai pelo script (combat/projectiles.ts); vanilla só persegue
    comps["minecraft:behavior.melee_attack"] = {"priority": 3, "track_target": True}
    return build_entity("atirador_quartzo", geo, atlas, idle_move, actions, acao_map,
                         scale="0.95", spawn_egg=("#d7e6f0", "#78f0ff"), comps=comps)


# ---------------------------------------------------------- 6) ESCAVADOR AUTOMATO
def build_escavador_automato():
    rng = random.Random(9006)
    geo = Geo("geometry.fendas.escavador_automato", 5, 6, (0, 2.3, 0))
    atlas = Atlas(with_glow=True)
    marble = outlined(speckle(rng, STONE, STONE_D, 0.1, 0.05), OUTLINE, 1, "t")
    copper = speckle(rng, COPPER_OX, shade(COPPER_OX, 0.8), 0.14, 0.06)

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 13, 0))
    geo.cube(body, atlas, (-7, 2, -6), (14, 17, 12), {"all": marble},
             glow_faces={"north": lambda x, y, w_, h_: (with_alpha(GOLD, 200) if (abs(x / max(1, w_ - 1) - 0.27) < 0.09 and abs(y / max(1, h_ - 1) - 0.76) < 0.09) else (0, 0, 0, 0)), "all": TRANSPARENT})
    geo.cube(body, atlas, (3, 15, -6.5), (7, 6, 7), {"all": copper}, inflate=0.15)  # ombreira cobre direita

    arm_bone(geo, atlas, "body", "right", (-8.5, 18, 0), (7, 19, 7), (0, 0, 0), marble, marble)
    arm_bone(geo, atlas, "body", "left", (8.5, 18, 0), (7, 19, 7), (0, 0, 0), marble, marble)
    weapon = geo.bone("weapon", "rightArm", pivot=(-8.5, 10, 0))
    geo.cube(weapon, atlas, (-9.5, -12, -1), (2, 22, 2), {"all": solid(rng, shade(COPPER_OX, 0.7), 0.05)})
    geo.cube(weapon, atlas, (-12.5, -14, -0.5), (6, 4, 1), {"all": TRANSPARENT},
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(GOLD, 220)})

    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-3.5, 2, 0), (4, 8, 4), (3.6, 7, 3.6), (5, 2, 7),
                     marble, marble, solid(rng, STONE_D, 0.05), None, 0)
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (3.5, 2, 0), (4, 8, 4), (3.6, 7, 3.6), (5, 2, 7),
                     marble, marble, solid(rng, STONE_D, 0.05), None, 0)

    idle_move = make_idle_move({"root": {"position": [0, 0, 0]}}, {"body": {"rotation": ["query.modified_move_speed * 6", 0, 0]}})
    actions = {}
    actions.update(std_windup_attack_recovery(
        "escavador_automato", {"weapon": {"rotation": (0, 0, -8)}}, {"rightArm": {"rotation": (-50, 0, 0)}}, {},
        w_t=(0.6, 0.0, 0.05), a_t=(0.1, 0.1, 0.08), r_t=(0.05, 0.0, 0.5)))
    actions["windup_charge"] = make_action_anim("escavador_automato", "windup_charge", {"body": {"rotation": (0, 0, 0)}, "weapon": {"rotation": (-20, 0, 0)}}, 0.8, 0.0, 0.05)
    actions["attack_charge"] = make_action_anim("escavador_automato", "attack_charge", {"body": {"position": (0, 0, -3)}}, 0.1, 0.1, 0.1)
    actions["hit"] = make_action_anim("escavador_automato", "hit", {"body": {"rotation": (-5, 0, 0)}}, 0.08, 0.05, 0.1)
    actions["death"] = make_death_anim({"body": {"rotation": (0, 0, 80)}}, 1.0)
    acao_map = {1: "windup", 2: "attack", 3: "windup_charge", 4: "attack_charge", 5: "hit", 6: "death"}
    comps = base_comps("escavador_automato", "escavador_automato", health=50, armor=5, melee_dmg=10, extra_family=("elite",))
    comps.update(walk_components(0.22))
    comps["minecraft:collision_box"] = {"width": 1.0, "height": 2.5}
    return build_entity("escavador_automato", geo, atlas, idle_move, actions, acao_map,
                         scale="1.3", spawn_egg=("#8e949c", "#5e8c78"), comps=comps)


# ---------------------------------------------------------- 7) VAGONETA DEVORADORA
def build_vagoneta_devoradora():
    rng = random.Random(9007)
    geo = Geo("geometry.fendas.vagoneta_devoradora", 6, 6, (0, 1.4, 0))
    atlas = Atlas(with_glow=True)
    chassi = speckle(rng, STONE_D, shade(STONE_D, 0.8), 0.1, 0.05)
    ore = speckle(rng, STONE, GOLD, 0.18, 0.06)

    root = geo.bone("root", pivot=(0, 0, 0))
    base = geo.bone("base", "root", pivot=(0, 4, 0))
    geo.cube(base, atlas, (-5, 1, -7), (10, 8, 14), {"all": chassi})
    disguise = geo.bone("disguise", "base", pivot=(0, 9, 0))
    geo.cube(disguise, atlas, (-4, 9, -5), (8, 4, 10), {"all": ore}, inflate=0.1)  # camada "falsa" por cima

    jaw = geo.bone("jaw", "base", pivot=(0, 5, -7))
    geo.cube(jaw, atlas, (-5, 2, -13), (10, 6, 6), {"all": TRANSPARENT},
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 170)})
    teeth = geo.bone("teeth", "jaw", pivot=(0, 5, -13))
    for i in range(10):
        ang = i * 36
        rad = math.radians(ang)
        px = 4.5 * math.cos(rad)
        py = 5 + 2.5 * math.sin(rad)
        tooth = geo.bone(f"tooth{i}", "teeth", pivot=(px, py, -13), rotation=(0, 0, ang))
        geo.cube(tooth, atlas, (px - 0.5, py, -13.5), (1, 2, 1), {"all": solid(rng, STONE, 0.04)})

    for i, (sx, sz) in enumerate(((-4, -4.5), (4, -4.5), (-4, 4.5), (4, 4.5))):
        wheel = geo.bone(f"wheel{i}", "base", pivot=(sx, 2, sz))
        geo.cube(wheel, atlas, (sx - 1.5, 0.5, sz - 1.5), (3, 3, 3), {"all": solid(rng, shade(STONE_D, 0.6), 0.04)})

    idle_move = make_idle_move({"disguise": {"rotation": ["math.sin(query.life_time * 30) * 1.5", 0, 0]}},
                                {"wheel0": {"rotation": ["query.modified_distance_moved * 400", 0, 0]},
                                 "wheel1": {"rotation": ["query.modified_distance_moved * 400", 0, 0]},
                                 "wheel2": {"rotation": ["query.modified_distance_moved * 400", 0, 0]},
                                 "wheel3": {"rotation": ["query.modified_distance_moved * 400", 0, 0]}})
    actions = {}
    actions["windup_reveal"] = make_action_anim("vagoneta_devoradora", "windup_reveal",
        {"disguise": {"position": (0, 2, 0)}, "jaw": {"rotation": (-30, 0, 0)}}, 0.5, 0.0, 0.05)
    actions["attack_bite"] = make_action_anim("vagoneta_devoradora", "attack_bite", {"jaw": {"rotation": (25, 0, 0)}}, 0.1, 0.1, 0.1)
    actions["windup_rail"] = make_action_anim("vagoneta_devoradora", "windup_rail",
        {"wheel0": {"rotation": (0, 0, 0)}}, 0.7, 0.0, 0.05)
    actions["attack_rail"] = make_action_anim("vagoneta_devoradora", "attack_rail", {"base": {"position": (0, 0, -8)}}, 0.1, 0.3, 0.1)
    actions["hit"] = make_action_anim("vagoneta_devoradora", "hit", {"base": {"rotation": (-4, 0, 0)}}, 0.08, 0.05, 0.1)
    actions["death"] = make_death_anim({"disguise": {"position": (0, 3, 0), "rotation": (0, 0, 60)}}, 1.0)
    acao_map = {1: "windup_reveal", 2: "attack_bite", 3: "windup_rail", 4: "attack_rail", 5: "hit", 6: "death"}
    comps = base_comps("vagoneta_devoradora", "vagoneta_devoradora", health=90, armor=3, melee_dmg=14, extra_family=("miniboss",))
    comps.update(walk_components(0.0))
    comps["minecraft:navigation.walk"] = {"can_path_over_water": False, "avoid_water": True}
    comps["minecraft:movement"] = {"value": 0.3}
    comps["minecraft:collision_box"] = {"width": 1.6, "height": 1.3}
    comps["minecraft:boss"] = {"should_darken_sky": False, "hud_range": 50}
    return build_entity("vagoneta_devoradora", geo, atlas, idle_move, actions, acao_map,
                         scale="1.4", spawn_egg=("#60656e", "#f2d15c"), comps=comps,
                         extra_desc={"is_spawnable": False})


# =============================================================================
# ILHA DAS COLMEIAS
# =============================================================================

# ---------------------------------------------------------- 8) ZANGAO CELESTIAL
def build_zangao_celestial():
    rng = random.Random(9008)
    geo = Geo("geometry.fendas.zangao_celestial", 3, 3, (0, 1.0, 0))
    atlas = Atlas(with_glow=True)
    carapace = outlined(speckle(rng, AMBER, AMBER_D, 0.12, 0.06), OUTLINE, 1, "tb")

    root = geo.bone("root", pivot=(0, 0, 0))
    thorax = geo.bone("thorax", "root", pivot=(0, 10, -1))
    geo.cube(thorax, atlas, (-2.5, 8, -3.5), (5, 4, 7), {"all": carapace})
    abdomen = geo.bone("abdomen", "thorax", pivot=(0, 9, 4), rotation=(8, 0, 0))
    geo.cube(abdomen, atlas, (-2, 7, 4), (4, 4, 6), {"all": carapace})
    head = geo.bone("head", "thorax", pivot=(0, 10, -4))
    geo.cube(head, atlas, (-1.5, 8.5, -7), (3, 3, 4), {"all": TRANSPARENT},
             glow_faces={"all": two_eyes_glow(CRYSTAL_V, gap=0.3, eye_w=0.2, eye_h=0.3, eye_y=0.5)})
    geo.cube(head, atlas, (-1.5, 8.5, -7), (3, 3, 4), {"all": carapace})

    for i, (sxm, sym) in enumerate(((-1, 1), (1, 1), (-1, -1), (1, -1))):
        wing = geo.bone(f"wing{i}", "thorax", pivot=(sxm * 1.5, 11.5, -0.5 + sym * 1.5), rotation=(sym * 10, 0, sxm * 20))
        geo.cube(wing, atlas, (sxm * 1.5 - (2 if sxm > 0 else 0), 11.3, -0.5 + sym * 1.5 - 1.5), (4, 0.5, 3),
                 {"all": lambda x, y, w_, h_: with_alpha(CRYSTAL_V, 60)}, glow_faces={"all": lambda x, y, w_, h_: with_alpha(CRYSTAL_V, 90)})

    for i, (ang,) in enumerate(((-40,), (0,), (40,))):
        for sx in (-1, 1):
            leg = geo.bone(f"leg{i}{'r' if sx>0 else 'l'}", "thorax", pivot=(sx * 2, 8.5, -2 + i * 2), rotation=(0, 0, sx * -30))
            geo.cube(leg, atlas, (sx * 2 - (1 if sx > 0 else 0), 5.5, -2.3 + i * 2), (1, 3, 0.6), {"all": solid(rng, AMBER_D, 0.05)})

    stinger = geo.bone("stinger", "abdomen", pivot=(0, 7.5, 10))
    geo.cube(stinger, atlas, (-0.5, 6.5, 10), (1, 1, 3.5), {"all": solid(rng, shade(AMBER_D, 0.7), 0.04)})

    idle_move = make_idle_move(
        {"root": {"position": [0, "math.sin(query.life_time * 400) * 0.6 + 6", 0]},
         "wing0": {"rotation": [0, 0, "20 + math.sin(query.life_time * 900) * 25"]},
         "wing1": {"rotation": [0, 0, "-20 - math.sin(query.life_time * 900) * 25"]},
         "wing2": {"rotation": [0, 0, "20 + math.sin(query.life_time * 900 + 20) * 25"]},
         "wing3": {"rotation": [0, 0, "-20 - math.sin(query.life_time * 900 + 20) * 25"]}},
        {"thorax": {"rotation": ["query.modified_move_speed * 8", 0, 0]}})
    actions = {}
    actions["windup_sting"] = make_action_anim("zangao_celestial", "windup_sting", {"abdomen": {"rotation": (-20, 0, 0)}}, 0.5, 0.0, 0.05)
    actions["attack_sting"] = make_action_anim("zangao_celestial", "attack_sting", {"abdomen": {"rotation": (20, 0, 0)}}, 0.08, 0.05, 0.07)
    actions["hit"] = make_action_anim("zangao_celestial", "hit", {"thorax": {"rotation": (0, 0, 20)}}, 0.05, 0.05, 0.1)
    actions["death"] = make_death_anim({"thorax": {"rotation": (0, 720, 0)}, "root": {"position": (0, -5, 0)}}, 0.4)
    acao_map = {1: "windup_sting", 2: "attack_sting", 3: "hit", 4: "death"}
    comps = base_comps("zangao_celestial", "zangao_celestial", health=8, melee_dmg=3)
    comps.update(flight_components(0.3, 0.26))
    comps["minecraft:collision_box"] = {"width": 0.4, "height": 0.5}
    return build_entity("zangao_celestial", geo, atlas, idle_move, actions, acao_map,
                         scale="0.6", spawn_egg=("#e8a23c", "#c77fe8"), comps=comps)


# ---------------------------------------------------------- 9) GUARDIA DO FAVO
def compound_eyes(glow, gap=0.28, eye_w=0.22, eye_h=0.3, eye_y=0.42, cell=0.045):
    """Olhos compostos de inseto: janela facetada (grade de celulas alternando
    brilho) em vez de um retangulo liso -- usar em glow_faces."""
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


def crystal_facet(glow, rim, alpha=200):
    """Nucleo de cristal facetado para as luvas/placas: moldura escura + brilho
    central com faces alternadas (nao um bloco de glow uniforme)."""
    def f(x, y, w_, h_):
        fx = x / max(1, w_ - 1)
        fy = y / max(1, h_ - 1)
        if fx < 0.12 or fx > 0.88 or fy < 0.12 or fy > 0.88:
            return (0, 0, 0, 0)
        band = int(((fx - 0.5) + (fy - 0.5)) * 10) % 2
        a = alpha if band == 0 else int(alpha * 0.65)
        return with_alpha(glow, a)
    return f


def build_guardia_favo():
    rng = random.Random(9009)
    geo = Geo("geometry.fendas.guardia_favo", 5, 5, (0, 2.0, 0))
    atlas = Atlas(with_glow=True)
    carapace = outlined(speckle(rng, AMBER_D, shade(AMBER_D, 0.7), 0.1, 0.05), OUTLINE, 1, "t")
    plate = outlined(speckle(rng, shade(AMBER, 0.85), AMBER_D, 0.14, 0.06), OUTLINE, 1, "tb")  # placas de armadura -- 2o tom
    plate_d = speckle(rng, AMBER_D, shade(AMBER_D, 0.55), 0.16, 0.06)  # 3o tom (bordas/cintura, mais escuro)

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 13, 0))
    geo.cube(body, atlas, (-4, 8, -3), (8, 11, 6), {"all": carapace})
    geo.cube(body, atlas, (-4.3, 13.5, -3.3), (8.6, 5.5, 6.6), {"all": plate}, inflate=0.15)  # peitoral -- camada outer
    geo.cube(body, atlas, (-3.6, 8, -2.8), (7.2, 3, 5.6), {"all": plate_d})  # cinto/abdomen -- 3o tom mais escuro
    geo.cube(body, atlas, (-1.1, 15, -3.4), (2.2, 2.2, 0.3), {"all": TRANSPARENT},
             glow_faces={"all": crystal_facet(AMBER, AMBER_D, 150)})  # nucleo de mel cristalizado no peito

    head = geo.bone("head", "body", pivot=(0, 19, -1))
    geo.cube(head, atlas, (-3, 18, -3.5), (6, 6, 6), {"all": carapace},
             glow_faces={"north": compound_eyes(CRYSTAL_V, gap=0.27, eye_w=0.22, eye_h=0.26, eye_y=0.42), "all": TRANSPARENT})
    geo.cube(head, atlas, (-3.1, 18.5, -3.9), (6.2, 1.6, 0.6), {"all": plate_d})  # testa/sobrancelha ceruda
    geo.cube(head, atlas, (-1.6, 18, -4.3), (3.2, 1.4, 1), {"all": plate_d}, inflate=0.02)  # mandibulas fechadas (ameaca contida)
    ant_r = geo.bone("antennaR", "head", pivot=(1.5, 24, -3), rotation=(-30, 0, 10))
    geo.cube(ant_r, atlas, (1, 24, -3.5), (0.6, 4, 0.6), {"all": solid(rng, AMBER_D, 0.05)})
    ant_l = geo.bone("antennaL", "head", pivot=(-1.5, 24, -3), rotation=(-15, 0, -8))
    geo.cube(ant_l, atlas, (-1.6, 24, -3.5), (0.6, 2, 0.6), {"all": solid(rng, shade(AMBER_D, 0.6), 0.05)})  # quebrada

    # asas pequenas decorativas, agora em 2 camadas translucidas (membrana + nervuras emissivas na borda)
    # posicionadas atras do torso (fora do volume solido do corpo) para ficarem visiveis
    membrane = lambda x, y, w_, h_: with_alpha(CRYSTAL_V, 55)
    for i, (sxm, sym) in enumerate(((-1, 1), (1, 1))):
        wing = geo.bone(f"decoWing{i}", "body", pivot=(sxm * 3, 18, 3.2), rotation=(0, 0, sxm * 14))
        geo.cube(wing, atlas, (sxm * 3 - (5 if sxm > 0 else 0), 15.5, 3.3), (5, 4, 1), {"all": membrane},
                 glow_faces={"all": lambda x, y, w_, h_: with_alpha(CRYSTAL_V, 60 if (x == 0 or y == 0) else 0)})
        geo.cube(wing, atlas, (sxm * 3 - (3.4 if sxm > 0 else 0), 16.5, 4.1), (3.4, 2.6, 0.5), {"all": membrane})

    def glove_arm(side):
        sx = -1 if side == "right" else 1
        a = arm_bone(geo, atlas, "body", side, (sx * 5, 17, 0), (3, 7, 3), (3.5, 5.2, 3.5), carapace, plate)
        geo.cube(a, atlas, (sx * 5 - (3.2 if sx > 0 else -0.2), 14, -3.2), (3.4, 3, 6.4), {"all": plate_d})  # ombreira
        gx0 = sx * 5 - (3.5 if sx > 0 else 0)
        geo.cube(a, atlas, (gx0, 17 - 7 - 5.2, -3.5), (3.5, 5, 3.5), {"all": plate_d}, inflate=0.05)  # luva de mel endurecido
        geo.cube(a, atlas, (gx0 + 0.6, 17 - 7 - 5.2 + 1, -2.9), (2.3, 3, 0.3), {"all": TRANSPARENT},
                 glow_faces={"all": crystal_facet(CRYSTAL_V, AMBER_D, 210)})  # nucleo violeta facetado -- "brilha onde vai acertar"
        return a
    glove_arm("right")
    glove_arm("left")

    # lança-ferrão decorativa presa as costas, na diagonal (silhueta de guarda armada, mesmo o golpe
    # real sendo as luvas) -- curta o bastante pra nao cruzar as pernas, ponta acima do ombro
    lance = geo.bone("lanceSheath", "body", pivot=(0, 19, 3.6), rotation=(20, 0, 10))
    geo.cube(lance, atlas, (-0.6, 7, 3.2), (1.2, 18, 1.2), {"all": speckle(rng, shade(AMBER_D, 0.65), shade(AMBER_D, 0.45), 0.15, 0.05)})
    geo.cube(lance, atlas, (-1, 14.5, 2.8), (2, 2, 2), {"all": plate})  # colar/guarda-mao
    geo.cube(lance, atlas, (-0.9, 23.5, 2.9), (1.8, 4, 1.8), {"all": TRANSPARENT}, inflate=0.05,
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(CRYSTAL_V, 190 if y < 2 else 90)})  # ponta-ferrão de cristal

    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-2, 8, 0), (2.5, 6, 2.5), (2.2, 6, 2.2), (3, 2, 4),
                     carapace, plate, solid(rng, AMBER_D, 0.05), solid(rng, GOLD_D, 0.1), 3)
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (2, 8, 0), (2.5, 6, 2.5), (2.2, 6, 2.2), (3, 2, 4),
                     carapace, plate, solid(rng, AMBER_D, 0.05), solid(rng, GOLD_D, 0.1), 3)

    idle_move = make_idle_move({"root": {"position": [0, "math.sin(query.life_time * 50) * 0.6 + 0.5", 0]}},
                                {"body": {"rotation": ["query.modified_move_speed * 6", 0, 0]}})
    actions = {}
    actions.update(std_windup_attack_recovery(
        "guardia_favo", {"rightArm": {"rotation": (-130, 0, 0)}, "leftArm": {"rotation": (-130, 0, 0)}},
        {"rightArm": {"rotation": (30, 0, 0)}, "leftArm": {"rotation": (30, 0, 0)}}, {},
        w_t=(0.7, 0.0, 0.05), a_t=(0.1, 0.1, 0.1), r_t=(0.05, 0.0, 0.7)))
    actions["windup_charge"] = make_action_anim("guardia_favo", "windup_charge", {"body": {"rotation": (12, 0, 0)}}, 0.5, 0.0, 0.05)
    actions["attack_charge"] = make_action_anim("guardia_favo", "attack_charge", {"body": {"position": (0, 0, -3)}}, 0.1, 0.05, 0.1)
    actions["hit"] = make_action_anim("guardia_favo", "hit", {"body": {"rotation": (-5, 0, 0)}}, 0.08, 0.05, 0.1)
    actions["death"] = make_death_anim({"rightArm": {"rotation": (-20, 0, 0)}, "body": {"rotation": (0, 0, 70)}}, 1.0)
    acao_map = {1: "windup", 2: "attack", 3: "recovery", 4: "windup_charge", 5: "attack_charge", 6: "hit", 7: "death"}
    comps = base_comps("guardia_favo", "guardia_favo", health=40, armor=3, melee_dmg=8, extra_family=("elite",))
    comps.update(walk_components(0.2))
    comps["minecraft:collision_box"] = {"width": 0.9, "height": 2.1}
    return build_entity("guardia_favo", geo, atlas, idle_move, actions, acao_map,
                         scale="1.1", spawn_egg=("#8c5a1e", "#c77fe8"), comps=comps)


# ---------------------------------------------------------- 10) RAINHA DE MEL-CRISTAL
def build_rainha_mel_cristal():
    rng = random.Random(9010)
    geo = Geo("geometry.fendas.rainha_mel_cristal", 7, 8, (0, 2.6, 0))
    atlas = Atlas(with_glow=True)
    carapace = outlined(speckle(rng, AMBER_D, shade(AMBER_D, 0.65), 0.1, 0.05), OUTLINE, 1, "t")
    comb = speckle(rng, AMBER, AMBER_D, 0.14, 0.05)

    root = geo.bone("root", pivot=(0, 0, 0))
    throne = geo.bone("throne", "root", pivot=(0, 5, 0))
    geo.cube(throne, atlas, (-7, 1, -7), (14, 10, 14), {"all": comb})
    body = geo.bone("body", "throne", pivot=(0, 17, 0))
    geo.cube(body, atlas, (-6, 12, -5), (12, 14, 10), {"all": carapace})

    head = geo.bone("head", "body", pivot=(0, 25, -2))
    face = overlay(carapace, face_paint(rng, shade(AMBER_D, 1.1), shade(AMBER_D, 0.5),
                                         (235, 220, 255, 255), CRYSTAL_V, (30, 10, 40, 255), shade(CRYSTAL_V, 0.6)))
    geo.cube(head, atlas, (-4.5, 23, -6.5), (9, 9, 9), {"north": face, "all": carapace},
             glow_faces={"north": lambda x, y, w_, h_: (with_alpha(CRYSTAL_V, 160) if (abs(y / max(1, h_ - 1) - 0.42) < 0.1 and (abs(x / max(1, w_ - 1) - 0.27) < 0.09 or abs(x / max(1, w_ - 1) - 0.73) < 0.09)) else (0, 0, 0, 0)), "all": TRANSPARENT})
    crown = geo.bone("crown", "head", pivot=(0, 32, -2))
    for i, (ang, h) in enumerate(((-30, 3), (0, 5), (30, 3), (60, 4))):
        rad = math.radians(ang)
        px = 4.5 * math.sin(rad)
        geo.cube(crown, atlas, (px - 1, 31.5, -5.5 - 0.5 * i), (2, h, 2), {"all": TRANSPARENT},
                 glow_faces={"all": lambda x, y, w_, h_: with_alpha(CRYSTAL_V, 200)}, rotation=(0, 0, ang * 0.3))

    for i, (sxm,) in enumerate(((-1,), (1,))):
        wing = geo.bone(f"raggedWing{i}", "body", pivot=(sxm * 5, 23, 2), rotation=(0, sxm * 20, sxm * 10))
        geo.cube(wing, atlas, (sxm * 5 - (10 if sxm > 0 else 0), 15, 1.5), (10, 8, 1),
                 {"all": ragged_bottom(speckle(rng, shade(AMBER, 0.9), AMBER_D, 0.12, 0.06), 10, 8, 4)})

    for i, ang in enumerate((40, 140, 220, 320)):
        rad = math.radians(ang)
        px, pz = 5 * math.cos(rad), 5 * math.sin(rad)
        leg = geo.bone(f"legPatas{i}", "body", pivot=(px, 13, pz), rotation=(0, -ang, 0))
        geo.cube(leg, atlas, (px - 2, 7, pz - 2), (4, 8, 4), {"all": carapace})

    idle_move = make_idle_move(
        {"root": {"position": [0, "math.sin(query.life_time * 40) * 0.6 + 0.5", 0]},
         "crown": {"rotation": [0, "query.life_time * 35", 0]},
         "raggedWing0": {"rotation": [0, 0, "10 + math.sin(query.life_time * 40) * 4"]},
         "raggedWing1": {"rotation": [0, 0, "-10 - math.sin(query.life_time * 40) * 4"]}},
        {"body": {"rotation": ["query.modified_move_speed * 4", 0, 0]}})
    actions = {}
    actions["windup_honey"] = make_action_anim("rainha_mel_cristal", "windup_honey", {"crown": {"rotation": (0, 0, 0)}}, 0.8, 0.0, 0.05)
    actions["attack_honey"] = make_action_anim("rainha_mel_cristal", "attack_honey", {"body": {"rotation": (8, 0, 0)}}, 0.1, 0.1, 0.1)
    actions["windup_summon"] = make_action_anim("rainha_mel_cristal", "windup_summon", {"raggedWing0": {"rotation": (0, 0, 30)}, "raggedWing1": {"rotation": (0, 0, -30)}}, 1.2, 0.0, 0.05)
    actions["cast_summon"] = make_action_anim("rainha_mel_cristal", "cast_summon", {"crown": {"position": (0, 1, 0)}}, 0.1, 0.1, 0.1)
    actions["windup_bite"] = make_action_anim("rainha_mel_cristal", "windup_bite", {"head": {"rotation": (-10, 0, 0)}}, 0.6, 0.0, 0.05)
    actions["attack_bite"] = make_action_anim("rainha_mel_cristal", "attack_bite", {"head": {"rotation": (20, 0, 0)}}, 0.1, 0.1, 0.1)
    actions["enrage"] = make_action_anim("rainha_mel_cristal", "enrage", {"crown": {"rotation": (0, 0, 0)}}, 0.1, 0.3, 0.1)
    actions["hit"] = make_action_anim("rainha_mel_cristal", "hit", {"body": {"rotation": (-6, 0, 0)}}, 0.08, 0.05, 0.12)
    actions["death"] = make_death_anim({"crown": {"position": (0, -3, 0)}, "throne": {"position": (0, -2, 0)}}, 1.5)
    acao_map = {1: "windup_honey", 2: "attack_honey", 3: "windup_summon", 4: "cast_summon",
                5: "windup_bite", 6: "attack_bite", 7: "enrage", 8: "hit", 9: "death"}
    comps = base_comps("rainha_mel_cristal", "rainha_mel_cristal", health=150, armor=4, melee_dmg=14, extra_family=("miniboss",))
    comps.update(hover_components(0.1, 0.1))
    comps["minecraft:collision_box"] = {"width": 2.8, "height": 2.6}
    comps["minecraft:boss"] = {"should_darken_sky": True, "hud_range": 60}
    return build_entity("rainha_mel_cristal", geo, atlas, idle_move, actions, acao_map,
                         scale="1.0", spawn_egg=("#8c5a1e", "#c77fe8"), comps=comps,
                         extra_desc={"is_spawnable": False})


# =============================================================================
# ROAMING
# =============================================================================
# 11) BRISANTE — já existe em art_mobs.py (build_brisante), "absurdamente bom" na
# avaliação do jogador; a brief pede manter+refinar, não recriar. Este gerador NÃO
# o reimplementa (evitaria divergir de um asset já aprovado); ver nota em
# docs/concept/bestiario_impl.md §Brisante.


# ---------------------------------------------------------- 12) ESPECTRO-DO-VENTO
def build_espectro_vento():
    rng = random.Random(9012)
    geo = Geo("geometry.fendas.espectro_vento", 5, 6, (0, 2.0, 0))
    atlas = Atlas(with_glow=True)
    cloud = vgrad(rng, with_alpha(CLOUD_WHITE, 160), with_alpha(STORM_BLUE, 140), 0.05)
    cloak_outer = ragged_bottom(vgrad(rng, SKY_WHITE, STORM_BLUE, 0.06), 10, 16, 3)
    cloak_inner = ragged_bottom(vgrad(rng, STORM_BLUE, STORM_BLUE_D, 0.06), 8, 13, 3)

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 14, 0))
    geo.cube(body, atlas, (-4, 7, -3), (8, 14, 6), {"all": cloud})
    hood = geo.bone("hood", "body", pivot=(0, 21, 0))
    geo.cube(hood, atlas, (-3, 18, -3), (6, 6, 6), {"all": TRANSPARENT},
             glow_faces={"north": two_eyes_glow(CYAN_GLOW, gap=0.3, eye_w=0.12, eye_h=0.14, eye_y=0.5), "all": TRANSPARENT})
    geo.cube(hood, atlas, (-3.3, 17.7, -3.3), (6.6, 6.6, 6.6), {"all": with_alpha(STORM_BLUE_D, 170)}, inflate=0.1)

    cloak_o = geo.bone("cloakOuter", "body", pivot=(0, 16, 3))
    geo.cube(cloak_o, atlas, (-5, 0, 3), (10, 16, 1), {"all": cloak_outer}, inflate=0.2)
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

    idle_move = make_idle_move(
        {"root": {"position": [0, "math.sin(query.life_time * 60) * 1.4 + 1.5", 0]},
         "cloakOuter": {"rotation": ["math.sin(query.life_time * 50) * 6", 0, 0]},
         "cloakInner": {"rotation": ["math.sin(query.life_time * 50 + 25) * 7", 0, 0]},
         "hood": {"rotation": [0, "math.sin(query.life_time * 30) * 10", 0]}},
        {"body": {"position": [0, 0, "query.modified_move_speed * -2"]}})
    actions = {}
    actions["windup_reach"] = make_action_anim("espectro_vento", "windup_reach", {"rightArm": {"position": (0, 0, 0)}, "rightHand": {"position": (0, -6, 0)}}, 0.9, 0.0, 0.05)
    actions["attack_reach"] = make_action_anim("espectro_vento", "attack_reach", {"rightHand": {"position": (0, -10, -2)}}, 0.1, 0.1, 0.1)
    actions["dissolve"] = make_action_anim("espectro_vento", "dissolve", {"body": {"position": (0, 2, 0)}}, 0.1, 0.2, 0.1)
    actions["reform"] = make_action_anim("espectro_vento", "reform", {"body": {"position": (0, 0, 0)}}, 0.05, 0.0, 0.3)
    actions["hit"] = make_action_anim("espectro_vento", "hit", {"body": {"rotation": (-6, 0, 0)}}, 0.08, 0.05, 0.12)
    actions["death"] = make_death_anim({"body": {"position": (0, 2, 0)}, "cloakOuter": {"rotation": (30, 0, 0)}}, 1.0)
    acao_map = {1: "windup_reach", 2: "attack_reach", 3: "dissolve", 4: "reform", 5: "hit", 6: "death"}
    comps = base_comps("espectro_vento", "espectro_vento", health=32, melee_dmg=8, extra_family=("elite", "roaming"))
    comps.update(flight_components(0.2, 0.18))
    comps["minecraft:collision_box"] = {"width": 0.7, "height": 2.0}
    return build_entity("espectro_vento", geo, atlas, idle_move, actions, acao_map,
                         scale="1.1", spawn_egg=("#ecf3fa", "#78f0ff"), comps=comps)


BUILDERS = [
    build_gralha_tempestade, build_harpia_penhasco, build_matriarca_ninho,
    build_sentinela_marmore, build_atirador_quartzo, build_escavador_automato,
    build_vagoneta_devoradora, build_zangao_celestial, build_guardia_favo,
    build_rainha_mel_cristal, build_espectro_vento,
]

if __name__ == "__main__":
    write_loot_empty()
    counts = {}
    for fn in BUILDERS:
        counts[fn.__name__] = fn()
    print("total cubos:", sum(counts.values()))
    print(counts)








