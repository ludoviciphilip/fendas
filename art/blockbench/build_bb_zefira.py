#!/usr/bin/env python3
"""build_bb_zefira.py -- constroi zefira.bbmodel + manifest (Blockbench e'
dona da geometria/textura/idle/move de Zefira, ver art/blockbench/README.md).
Ferramenta local, NAO roda no build.sh, NAO escreve em addon/RP|BP -- so' em
art/blockbench/.

Geometria 1:1 com addon/scripts/art_mobs.py::build_zefira() (mesmos bones
root/body/head/rightArm/leftArm/rightWing/leftWing/robe/hairBack1-3/tiara/
halo/cloudSwirl, pivots e cubos identicos) + pequenos reforcos de detalhe
(bainha dourada do manto com camada externa, gema central na tiara, friso de
cabelo) que NAO mudam a silhueta/leitura original (pedido explicito: Luis ama
o modelo atual, "absurdamente bom" -- so refinar, nunca redesenhar).

`idle`/`move` saem do Blockbench como keyframes catmullrom reais (sampled a
partir das MESMAS curvas senoidais de query.life_time/query.modified_move_speed
que o gerador usava) com movimento secundario em camadas: ponta da asa com
atraso de fase em relacao a secundarias/coberteiras, cabelo com atraso
crescente por elo (ja' existia, aqui amplificado), halo com bob vertical +
rotacao, tiara com leve sway, vestido (robe) com sway em 2 segmentos.

`look` e `attack` NAO entram no Blockbench: dependem de query.target_x/y_rotation
e variable.attack_time (procedural, avaliados pelo motor a cada frame) -- um
clipe de keyframes fixos NAO reproduz isso. Continuam escritos a mao por
art_mobs.py::build_zefira() num arquivo RP separado (zefira_procedural.animation.json)
pra nao colidir com o que bb_import.py escreve em zefira.animation.json.

Alem de idle/move, o manifest inclui clipes de "showcase" (windup_attack/
attack_impact/recovery/cast_summon/enrage_phase2/enrage_phase3/hover_idle)
com antecipacao + overshoot de impacto + assentamento amortecido (mesma
tecnica de anim_lib.weighted_action_bones usada pelos inimigos). A IA atual
(src/boss/zefira.ts) NAO tem nenhum hook de animation_controller/property pra
disparar esses estados (ela so' usa o ataque vanilla melee + particulas pros
feitiços) -- ficam disponiveis no .bbmodel/RP pra preview/`/playanimation` e
pra uma futura integracao, documentado no README em vez de inventar um hook
que nao existe.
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
outlined = art_mobs.outlined
ragged_bottom = art_mobs.ragged_bottom
face_paint = art_mobs.face_paint
cloth_folds = art_mobs.cloth_folds
OUTLINE = art_mobs.OUTLINE
CYAN_GLOW = art_mobs.CYAN_GLOW
SKY_WHITE = art_mobs.SKY_WHITE
STORM_BLUE = art_mobs.STORM_BLUE
STORM_BLUE_D = art_mobs.STORM_BLUE_D

OUT = Path(__file__).resolve().parent
TEX_OUT = OUT / "textures"

transparent = lambda x, y, w_, h_: (0, 0, 0, 0)


def build_zefira_bb():
    rng = random.Random(808)
    geo = Geo("geometry.fendas.zefira", 5, 6, (0, 2.6, 0))
    atlas = Atlas(with_glow=True)

    SKIN = (222, 233, 246, 255)
    HAIR = (220, 224, 235, 255)
    HAIR_D = (180, 186, 205, 255)
    ROBE = (43, 74, 122, 255)
    TRIM = (111, 168, 220, 255)
    GOLD = (242, 209, 92, 255)
    GOLD_D = (184, 150, 60, 255)

    # ---- corpo/manto (IDÊNTICO ao gerador) ---------------------------------
    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 26, 0))
    geo.cube(body, atlas, (-4.5, 14, -2.5), (9, 13, 5), {"all": outlined(cloth_folds(rng, ROBE, shade(ROBE, 0.7), 3, 0.05), OUTLINE, 1, "tb")})
    geo.cube(body, atlas, (-4.7, 24, -2.7), (9.4, 2.4, 5.4), {"all": speckle(rng, TRIM, shade(TRIM, 0.85), 0.12, 0.05)})
    geo.cube(body, atlas, (-0.8, 14, -2.7), (1.6, 13, 0.3), {"all": solid(rng, GOLD, 0.08)})
    # DETALHE NOVO: bainha dourada fina na base do corpete (quebra o corte reto
    # sem mudar silhueta -- so' um friso a mais, mesma familia de cor GOLD já usada)
    geo.cube(body, atlas, (-4.6, 13.6, -2.6), (9.2, 0.6, 5.2), {"all": solid(rng, GOLD_D, 0.06)}, inflate=0.04)

    head = geo.bone("head", "body", pivot=(0, 27, 0))
    BROW = (150, 158, 178, 255)
    IRIS = (110, 220, 250, 255)
    PUPIL = (20, 30, 55, 255)
    LIP = (190, 120, 130, 255)
    BLUSH = (236, 160, 170, 255)
    skin_face = face_paint(rng, SKIN, BROW, (245, 248, 252, 255), IRIS, PUPIL, LIP, blush=BLUSH)
    geo.cube(head, atlas, (-3.5, 27, -3.5), (7, 7.5, 7),
             {"north": skin_face, "all": speckle(rng, SKIN, shade(SKIN, 0.92), 0.08, 0.04)},
             glow_faces={"north": lambda x, y, w_, h_: (
                 with_alpha(CYAN_GLOW, 190) if (abs(y / max(1, h_ - 1) - 0.42) < 0.09 and
                     (abs(x / max(1, w_ - 1) - 0.27) < 0.09 or abs(x / max(1, w_ - 1) - 0.73) < 0.09)) else (0, 0, 0, 0)),
                 "all": transparent})
    geo.cube(head, atlas, (-3.6, 32, -3.6), (7.2, 2.5, 7.2),
             {"north": vgrad(rng, HAIR, HAIR_D, 0.06), "all": speckle(rng, HAIR, HAIR_D, 0.15, 0.05)})  # franja
    # DETALHE NOVO: sombra sutil sob a franja pra dar mais volume ao rosto
    # ("face shading" pedido) -- faixa fina logo acima da sobrancelha, mesma
    # paleta HAIR_D ja' usada, nao mexe no desenho dos olhos/boca aprovados.
    geo.cube(head, atlas, (-3.3, 31.6, -3.3), (6.6, 0.5, 6.6), {"all": solid(rng, shade(HAIR_D, 0.8), 0.05)})

    tiara = geo.bone("tiara", "head", pivot=(0, 34.5, -3.5))
    geo.cube(tiara, atlas, (-3.8, 34, -3.8), (7.6, 1, 7.6), {"all": solid(rng, GOLD, 0.06)})
    for dx in (-2.5, 0, 2.5):
        geo.cube(tiara, atlas, (dx - 0.4, 34.8, -4), (0.8, 2.6, 0.8), {"all": solid(rng, GOLD, 0.08)}, rotation=(0, 0, dx * 4))
    # DETALHE NOVO: gema central brilhante na tiara (coroa ganha um foco,
    # reforça leitura de realeza sem alterar os 3 picos já aprovados)
    geo.cube(tiara, atlas, (-0.6, 34.6, -4.3), (1.2, 1.2, 0.5), {"all": transparent},
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 230)}, inflate=0.03)

    hair1 = geo.bone("hairBack1", "head", pivot=(0, 32, 3.3))
    geo.cube(hair1, atlas, (-3.2, 25, 3.3), (6.4, 8, 2), {"north": vgrad(rng, HAIR, HAIR_D, 0.06), "south": vgrad(rng, HAIR, HAIR_D, 0.06), "all": speckle(rng, HAIR, HAIR_D, 0.1, 0.06)})
    hair2 = geo.bone("hairBack2", "hairBack1", pivot=(0, 24, 4.6))
    geo.cube(hair2, atlas, (-2.6, 16, 4), (5.2, 9, 1.6), {"north": vgrad(rng, HAIR_D, shade(HAIR_D, 0.75), 0.07), "all": speckle(rng, HAIR_D, shade(HAIR_D, 0.8), 0.12, 0.06)})
    hair3 = geo.bone("hairBack3", "hairBack2", pivot=(0, 15, 5.2))
    geo.cube(hair3, atlas, (-1.8, 8, 4.6), (3.6, 8, 1.2), {"all": ragged_bottom(vgrad(rng, HAIR_D, shade(HAIR_D, 0.65), 0.08), 3.6, 8, 3)})

    def wing(side):
        sx = -1 if side == "right" else 1
        wing_b = geo.bone(f"{side}Wing", "body", pivot=(sx * 2.5, 24, 2), rotation=(0, 25 * sx, 6 * -sx))
        cx0 = sx * 2.5 - (0 if sx > 0 else 6)
        geo.cube(wing_b, atlas, (cx0, 17, 1.5), (6, 9, 1.4), {"all": art_mobs.feather_rows(rng, SKY_WHITE, (176, 206, 236, 255), 3)})
        sec = geo.bone(f"{side}WingSec", f"{side}Wing", pivot=(sx * 7.5, 18, 2.2), rotation=(0, 0, 8 * -sx))
        sx0 = sx * 7.5 - (0 if sx > 0 else 8)
        geo.cube(sec, atlas, (sx0, 9, 1.8), (8, 10, 1.3), {"all": art_mobs.feather_rows(rng, SKY_WHITE, STORM_BLUE, 5)})
        tip = geo.bone(f"{side}WingTip", f"{side}WingSec", pivot=(sx * 15, 9, 2.4))
        for i in range(4):
            fx = sx * (15 + i * 0.2)
            fy = 10 - i * 1.4
            fw, fh = 3.6, 11 - i * 0.6
            ang = -14 + i * 9
            geo.cube(tip, atlas, (fx - (0 if sx > 0 else fw), fy - fh, 2 - 0.6), (fw, fh, 1.1),
                     {"all": art_mobs.feather_rows(rng, SKY_WHITE, STORM_BLUE_D, 4)}, rotation=(ang * 0.4, 0, ang * -sx),
                     pivot=(fx - (0 if sx > 0 else fw) + fw / 2, fy, 2))
        return wing_b
    wing("right")
    wing("left")

    def arm(side):
        sx = -1 if side == "right" else 1
        arm_b = geo.bone(f"{side}Arm", "body", pivot=(sx * 5, 24, 0))
        geo.cube(arm_b, atlas, (sx * 5 - (0 if sx > 0 else 3), 13, -2), (3, 12, 4), {"all": cloth_folds(rng, ROBE, shade(ROBE, 0.65), 2, 0.06)})
        geo.cube(arm_b, atlas, (sx * 5 - (0 if sx > 0 else 3.2), 13, -2.2), (3.2, 2, 4.4), {"all": solid(rng, GOLD, 0.07)})
        return arm_b
    arm("right")
    arm("left")

    robe = geo.bone("robe", "root", pivot=(0, 14, 0))
    geo.cube(robe, atlas, (-5, 4, -3), (10, 10, 6), {"all": cloth_folds(rng, ROBE, shade(ROBE, 0.68), 3, 0.06)})
    geo.cube(robe, atlas, (-5.3, 3, -3.3), (10.6, 2, 6.6), {"all": solid(rng, GOLD, 0.06)})  # barra dourada
    geo.cube(robe, atlas, (-3, 0, -3), (6, 4, 6), {"all": cloth_folds(rng, shade(ROBE, 0.85), shade(ROBE, 0.55), 2, 0.08)})
    # DETALHE NOVO: camada externa fina (inflate) na bainha mais baixa do
    # manto -- trim sutil que só aparece como uma linha mais clara na borda,
    # pedido explícito do brief ("subtle outer-layer trims") sem trocar a cor.
    geo.cube(robe, atlas, (-3.1, -0.1, -3.1), (6.2, 0.6, 6.2), {"all": speckle(rng, TRIM, shade(TRIM, 0.8), 0.1, 0.05)}, inflate=0.06)

    cloud = geo.bone("cloudSwirl", "root", pivot=(0, -1, 0))
    for i in range(6):
        ang = 60 * i
        rad = math.radians(ang)
        px, pz = 3.4 * math.cos(rad), 3.4 * math.sin(rad)
        s = 2.4
        geo.cube(cloud, atlas, (px - s / 2, -2 - (i % 2), pz - s / 2), (s, s * 0.7, s),
                 {"all": vgrad(rng, with_alpha(SKY_WHITE, 220), with_alpha(STORM_BLUE, 120), 0.08)}, rotation=(0, -ang, 0))

    halo = geo.bone("halo", "root", pivot=(0, 38, 0))
    for i in range(10):
        ang = 36 * i
        rad = math.radians(ang)
        px, pz = 5.2 * math.cos(rad), 5.2 * math.sin(rad)
        shard = geo.bone(f"halo_s{i}", "halo", pivot=(px, 38, pz), rotation=(0, -ang, 0))
        geo.cube(shard, atlas, (px - 1.1, 37.5, pz - 0.5), (2.2, 1.2, 1), {"all": transparent},
                 glow_faces={"all": lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 220)})

    color_img, tw, th, glow_img = atlas.finish()
    mer_img = bbgen.mer_from_glow(glow_img, tw, th)

    # ===================================================== animações =======
    anims = {}

    # idle: hover gracioso -- bob vertical do root (query.life_time*90),
    # vestido/manto balançando (robe), asas com LEQUE em camadas (coverteira
    # rápida, secundária defasada, ponta ainda mais defasada = "wing tip lag"),
    # cabelo com atraso crescente por elo (hairBack1->2->3), halo bob+rotação,
    # tiara com sway leve.
    PERIOD = 2.6
    anims["idle"] = {"loop": "loop", "animation_length": PERIOD, "bones": {
        "root": bbgen.sine_bone_track({"position": (0, 1.2, 0)}, PERIOD, 10),
        "robe": bbgen.sine_bone_track({"rotation": (4, 0, 3)}, PERIOD * 0.85, 10),
        "rightWing": bbgen.sine_bone_track({"rotation": (0, -18, 0)}, PERIOD * 0.62, 10),
        "leftWing": bbgen.sine_bone_track({"rotation": (0, 18, 0)}, PERIOD * 0.62, 10),
        "rightWingSec": bbgen.sine_bone_track({"rotation": (0, 0, -10)}, PERIOD * 0.62, 10, phase=0.14),
        "leftWingSec": bbgen.sine_bone_track({"rotation": (0, 0, 10)}, PERIOD * 0.62, 10, phase=0.14),
        "rightWingTip": bbgen.sine_bone_track({"rotation": (6, 0, -8)}, PERIOD * 0.62, 10, phase=0.28),
        "leftWingTip": bbgen.sine_bone_track({"rotation": (6, 0, 8)}, PERIOD * 0.62, 10, phase=0.28),
        "rightArm": bbgen.sine_bone_track({"rotation": (6, 0, 4)}, PERIOD * 0.9, 10),
        "leftArm": bbgen.sine_bone_track({"rotation": (-6, 0, -4)}, PERIOD * 0.9, 10, phase=0.5),
        "hairBack1": bbgen.sine_bone_track({"rotation": (5, 0, 4)}, PERIOD * 0.7, 10),
        "hairBack2": bbgen.sine_bone_track({"rotation": (6, 0, 0)}, PERIOD * 0.7, 10, phase=0.12),
        "hairBack3": bbgen.sine_bone_track({"rotation": (7, 0, 0)}, PERIOD * 0.7, 10, phase=0.26),
        "tiara": bbgen.sine_bone_track({"rotation": (0, 6, 0)}, PERIOD, 10),
        "halo": bbgen.sine_bone_track({"rotation": (0, 360, 0), "position": (0, 0.5, 0)}, PERIOD, 16),
        "cloudSwirl": bbgen.sine_bone_track({"rotation": (0, 360, 0)}, PERIOD, 16),
    }}

    MPERIOD = 1.0
    anims["move"] = {"loop": "loop", "animation_length": MPERIOD, "bones": {
        "body": bbgen.sine_bone_track({"rotation": (10, 0, 0)}, MPERIOD, 8),
        "robe": bbgen.sine_bone_track({"rotation": (14, 0, 0)}, MPERIOD, 8, phase=0.1),
        "cloudSwirl": bbgen.sine_bone_track({"rotation": (0, 360, 0)}, MPERIOD * 0.7, 12),
        "hairBack1": bbgen.sine_bone_track({"rotation": (8, 0, 3)}, MPERIOD, 8, phase=0.08),
        "hairBack2": bbgen.sine_bone_track({"rotation": (9, 0, 0)}, MPERIOD, 8, phase=0.18),
    }}

    # ---- showcase: ataques com antecipação/overshoot/impact hold ----------
    secondary_cast = {"hairBack1": ("rightArm", 0.1, 0.6), "robe": ("body", 0.12, 0.7)}
    anims["windup_attack"] = make_action_anim("zefira", "windup_attack", {
        "rightArm": {"rotation": (-40, 0, 20)}, "leftArm": {"rotation": (-40, 0, -20)},
        "body": {"rotation": (-8, 0, 0)}, "rightWing": {"rotation": (0, -45, 0)}, "leftWing": {"rotation": (0, 45, 0)},
    }, 0.55, 0.0, 0.05, secondary=secondary_cast)
    anims["attack_impact"] = make_action_anim("zefira", "attack_impact", {
        "rightArm": {"rotation": (60, 0, -10)}, "leftArm": {"rotation": (60, 0, 10)},
        "body": {"rotation": (12, 0, 0)}, "head": {"rotation": (-6, 0, 0)},
    }, 0.08, 0.12, 0.1, secondary=secondary_cast)
    anims["recovery"] = make_action_anim("zefira", "recovery", {
        "rightArm": {"rotation": (0, 0, 10)}, "leftArm": {"rotation": (0, 0, -10)},
        "body": {"rotation": (0, 0, 0)},
    }, 0.05, 0.0, 0.5)

    anims["cast_summon"] = make_action_anim("zefira", "cast_summon", {
        "rightArm": {"rotation": (-110, 0, 45)}, "leftArm": {"rotation": (-110, 0, -45)},
        "halo": {"position": (0, 2.2, 0)}, "robe": {"rotation": (-6, 0, 0)},
        "rightWing": {"rotation": (0, -70, 0)}, "leftWing": {"rotation": (0, 70, 0)},
    }, 0.7, 0.3, 0.4, secondary={"hairBack1": ("rightArm", 0.1, 0.65), "hairBack2": ("rightArm", 0.18, 0.5)})

    anims["enrage_phase2"] = make_action_anim("zefira", "enrage_phase2", {
        "body": {"rotation": (-14, 0, 0)}, "rightWing": {"rotation": (0, -60, 0)}, "leftWing": {"rotation": (0, 60, 0)},
        "halo": {"rotation": (0, 180, 0)}, "head": {"rotation": (-10, 0, 0)},
    }, 0.5, 0.4, 0.5, secondary={"robe": ("body", 0.14, 0.75)})
    anims["enrage_phase3"] = make_action_anim("zefira", "enrage_phase3", {
        "body": {"rotation": (-20, 0, 0)}, "rightWing": {"rotation": (0, -80, 0)}, "leftWing": {"rotation": (0, 80, 0)},
        "halo": {"rotation": (0, 360, 0), "position": (0, 1.5, 0)}, "rightArm": {"rotation": (-30, 0, 30)},
        "leftArm": {"rotation": (-30, 0, -30)},
    }, 0.5, 0.5, 0.6, secondary={"robe": ("body", 0.14, 0.8), "hairBack1": ("body", 0.12, 0.6)})

    anims["hover_idle"] = {"loop": "loop", "animation_length": 3.4, "bones": {
        "root": bbgen.sine_bone_track({"position": (0, 2.0, 0)}, 3.4, 14),
        "body": bbgen.sine_bone_track({"rotation": (3, 2, 0)}, 3.4, 14),
        "rightWing": bbgen.sine_bone_track({"rotation": (0, -10, 0)}, 1.7, 10),
        "leftWing": bbgen.sine_bone_track({"rotation": (0, 10, 0)}, 1.7, 10),
        "halo": bbgen.sine_bone_track({"rotation": (0, 360, 0), "position": (0, 0.6, 0)}, 3.4, 16),
    }}

    bbmodel = bbgen.geo_to_bbmodel(geo, tw, th, color_img, glow_img, mer_img, "zefira", anims)
    bbgen.save_bbmodel(OUT / "zefira.bbmodel", bbmodel)
    bbgen.save_textures(TEX_OUT, "zefira", color_img, glow_img, mer_img)
    bbgen.write_manifest(OUT / "zefira.json", "zefira", "geometry.fendas.zefira",
                          ["idle", "move", "windup_attack", "attack_impact", "recovery",
                           "cast_summon", "enrage_phase2", "enrage_phase3", "hover_idle"],
                          "zefira", "zefira_glow", "zefira_mer", generator="art_mobs")
    print("zefira:", geo.cube_count, "cubos,", tw, "x", th)
    return geo.cube_count


if __name__ == "__main__":
    build_zefira_bb()
