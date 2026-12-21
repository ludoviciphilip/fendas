#!/usr/bin/env python3
"""build_bb_bosses.py -- constroi matriarca_ninho/vagoneta_devoradora/
rainha_mel_cristal.bbmodel + manifest (Blockbench e' dono destes 3 assets,
ver art/blockbench/README.md). Ferramenta local, NAO roda no build.sh, NAO
escreve em addon/RP|BP -- so' em art/blockbench/.

Nomes curtos de animacao e duracoes EXATAMENTE iguais aos que
addon/scripts/art_bestiario.py define pros 3 ids (windup/attack/recovery,
hit, death, etc.) -- a TS AI (enemies.ts) depende dessas duracoes.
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
GULL_GREY = art_mobs.GULL_GREY
GULL_DARK = art_mobs.GULL_DARK
GOLD = (242, 209, 92, 255)
GOLD_D = (184, 150, 60, 255)
AMBER = (232, 162, 60, 255)
AMBER_D = (140, 90, 30, 255)
CRYSTAL_V = (199, 127, 232, 255)
CRYSTAL_V_D = (140, 80, 175, 255)
STONE_D = art_mobs.STONE_D

OUT = Path(__file__).resolve().parent
TEX_OUT = OUT / "textures"


def radial_feather_ring(geo, atlas, parent, prefix, piv_y, piv_z, n, radius, size, rot_x, tex_fn,
                         inflate=0.15, glow_fn=None, rotation_extra=0.0):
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


def std_wu_atk_rec(name, windup_bones, attack_bones, recovery_bones=None,
                    w_t=(0.7, 0.0, 0.05), a_t=(0.08, 0.1, 0.08), r_t=(0.05, 0.0, 0.6), secondary=None):
    out = {}
    out["windup"] = make_action_anim(name, "windup", windup_bones, *w_t, secondary=secondary)
    out["attack"] = make_action_anim(name, "attack", attack_bones, *a_t, secondary=secondary)
    out["recovery"] = make_action_anim(name, "recovery", recovery_bones or {}, *r_t, secondary=secondary)
    return out


# =============================================================================
# 1) MATRIARCA DO NINHO -- porte do gerador (66 cubos) + reforco de detalhe
# =============================================================================
def build_matriarca_ninho_bb():
    rng = random.Random(9003)
    geo = Geo("geometry.fendas.matriarca_ninho", 8, 9, (0, 3, 0))
    atlas = Atlas(with_glow=True, start=256)
    skin = outlined(speckle(rng, GULL_GREY, GULL_DARK, 0.1, 0.06), OUTLINE, 1, "tb")
    skin_dark = outlined(speckle(rng, shade(GULL_GREY, 0.78), GULL_DARK, 0.12, 0.06), OUTLINE, 1, "tb")
    breast = vgrad(rng, shade(GULL_GREY, 1.1), shade(GULL_GREY, 0.85), 0.06)
    plume = feather_rows(rng, GULL_GREY, GULL_DARK, 4)

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 18, 0))
    geo.cube(body, atlas, (-7, 11, -11), (14, 12, 22), {"all": skin})
    geo.cube(body, atlas, (-5.4, 12, -11.3), (10.8, 8.5, 2), {"all": breast})
    geo.cube(body, atlas, (-7.6, 14.5, 3.5), (15.2, 9, 8), {"all": plume}, inflate=0.25)
    # tufos de penas nas costas (quebra a leitura de placa unica do dorso)
    for i, dx in enumerate((-5, -1.5, 1.5, 5)):
        geo.cube(body, atlas, (dx - 1.3, 20.5, -1 + i * 0.4), (2.6, 2.2, 3.2),
                  {"all": feather_rows(rng, SKY_WHITE, GULL_GREY, 2)}, inflate=0.12,
                  rotation=(10, 0, (dx * 2)))

    neck = geo.bone("neck", "body", pivot=(0, 20, -10), rotation=(18, 0, 0))
    geo.cube(neck, atlas, (-3, 17, -14), (6, 8, 6), {"all": skin})
    geo.cube(neck, atlas, (-3.3, 17, -14.3), (6.6, 8.6, 6.6), {"all": plume}, inflate=0.16)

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
    for bx in (-2.6, 1.2):
        geo.cube(head, atlas, (bx, 25.2, -20.3), (1.4, 1.1, 2), {"all": skin_dark}, inflate=0.03)
    # placa pos-craneo (quebra silhueta careca de qualquer angulo lateral, igual rei_sitiado head_back)
    geo.cube(head, atlas, (-3.6, 20.5, -11.5), (7.2, 6.5, 1.2), {"all": feather_rows(rng, GULL_GREY, GULL_DARK, 3)}, inflate=0.1)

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

    beak_u = geo.bone("beakUpper", "head", pivot=(0, 22.6, -24))
    geo.cube(beak_u, atlas, (-2.2, 21.2, -26.8), (4.4, 2.6, 6.8), {"all": solid(rng, GOLD, 0.06)}, inflate=0.12)
    geo.cube(beak_u, atlas, (-1.6, 20.9, -29.4), (3.2, 1.7, 2.4), {"all": solid(rng, GOLD_D, 0.08)})
    beak_l = geo.bone("beakLower", "head", pivot=(0, 20.4, -24))
    geo.cube(beak_l, atlas, (-1.8, 19.6, -25.6), (3.6, 1.2, 4.6), {"all": solid(rng, shade(GOLD_D, 0.85), 0.07)})

    def layered_wing_local(prefix, side, shoulder, cov_fn, sec_fn, tip_fn, cov_size, sec_size,
                            n_primaries, prim_len, prim_w, fan, base_rot):
        sx = -1 if side == "right" else 1
        wing = geo.bone(f"{side}Wing", "body", pivot=shoulder, rotation=(base_rot[0], base_rot[1] * sx, base_rot[2] * -sx))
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

    # asas em repouso DOBRADAS ao longo do corpo (nao "avião de papel" horizontal):
    # rotacao base inclina pra baixo/tras (-34 no X local) + leque de primarias
    # já abre com angulo pra baixo (fan positivo desce em vez de leque plano).
    rwing = layered_wing_local("rw", "right", (-7, 20, -2), feather_rows(rng, GULL_GREY, GULL_DARK, 3),
                                feather_rows(rng, GULL_GREY, GULL_DARK, 5), feather_rows(rng, SKY_WHITE, STORM_BLUE, 5),
                                (8, 2, 10), (14, 2, 10), 5, 14, 4, 26, (-34, 10, 4))
    lwing = layered_wing_local("lw", "left", (7, 20, -2), feather_rows(rng, GULL_GREY, GULL_DARK, 3),
                                feather_rows(rng, GULL_GREY, GULL_DARK, 5), feather_rows(rng, SKY_WHITE, STORM_BLUE, 5),
                                (8, 2, 10), (14, 2, 10), 5, 14, 4, 26, (-34, 10, 4))
    for wing, sx in ((rwing, -1), (lwing, 1)):
        for i in range(3):
            geo.cube(wing, atlas, (sx * 7 - (2 if sx > 0 else 0), 21 + i * 1.6, -3.5 - i * 0.6), (2, 1.6, 1.4),
                     {"all": feather_rows(rng, SKY_WHITE, GULL_GREY, 2)}, inflate=0.1)

    # cauda em leque (faltava -- corpo ficava "cortado" reto atras); 5 penas
    # longas tapered, rotacionadas em arco, maior silhueta organica traseira
    tail = geo.bone("tail", "body", pivot=(0, 15, 11))
    n_tail = 5
    for i in range(n_tail):
        t = i / (n_tail - 1)
        ang = -26 + t * 52
        ln = 9 - abs(t - 0.5) * 6
        rad = math.radians(ang)
        feather = geo.bone(f"tailF{i}", "tail", pivot=(0, 15, 11), rotation=(58, 0, ang))
        geo.cube(feather, atlas, (-1.3, 14.5, 11), (2.6, 1, ln), {"all": feather_rows(rng, GULL_GREY, STORM_BLUE, 3)},
                 inflate=0.08, glow_faces={"all": lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 70 if y < 1 else 0)})

    talon = solid(rng, GOLD_D, 0.1)
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (4, 11, 4), (4, 7, 4), (3, 6, 3), (5, 3, 7),
                     solid(rng, shade(GULL_GREY, 0.8)), outlined(solid(rng, GOLD, 0.06), GOLD_D, 1, "tb"),
                     solid(rng, GOLD_D, 0.08), talon, 3)
    rleg = build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-4, 11, 4), (4, 7, 4), (3, 6, 3), (5, 3, 7),
                           solid(rng, shade(GULL_GREY, 0.8)), outlined(solid(rng, GOLD, 0.06), GOLD_D, 1, "tb"),
                           solid(rng, shade(GOLD_D, 0.6)), talon, 3)
    rleg["rotation"] = [0, 0, -14]

    color_img, tw, th, glow_img = atlas.finish()
    mer_img = bbgen.mer_from_glow(glow_img, tw, th)

    secondary = {"crest": ("neck", 0.08, 0.9), "tail": ("body", 0.12, 0.8)}
    anims = {}
    anims.update(std_wu_atk_rec("matriarca_ninho", {"neck": {"rotation": (-25, 0, 0)}, "collar": {"rotation": (0, 0, 0)}},
                                 {"neck": {"rotation": (20, 0, 0)}}, {"neck": {"rotation": (-10, 0, 0)}},
                                 w_t=(0.8, 0.0, 0.05), a_t=(0.1, 0.1, 0.15), r_t=(0.05, 0.0, 0.9), secondary=secondary))
    anims["windup_wingstorm"] = make_action_anim("matriarca_ninho", "windup_wingstorm",
        {"rightWing": {"rotation": (0, 0, -20)}, "leftWing": {"rotation": (0, 0, 20)}}, 1.0, 0.0, 0.05)
    anims["attack_wingstorm"] = make_action_anim("matriarca_ninho", "attack_wingstorm",
        {"rightWing": {"rotation": (0, 0, 35)}, "leftWing": {"rotation": (0, 0, -35)}}, 0.1, 0.2, 0.1)
    anims["enrage"] = make_action_anim("matriarca_ninho", "enrage", {"neck": {"rotation": (-10, 0, 0)}}, 0.1, 0.3, 0.1)
    anims["hit"] = make_action_anim("matriarca_ninho", "hit", {"body": {"rotation": (-6, 0, 0)}}, 0.08, 0.05, 0.12)
    anims["death"] = make_death_anim({"body": {"rotation": (60, 0, 0)}, "neck": {"rotation": (40, 0, 0)}}, 1.5)
    anims["idle"] = {"loop": "loop", "animation_length": 2.6, "bones": {
        "root": bbgen.sine_bone_track({"position": (0, 1.0, 0)}, 2.6, 8),
        "collar": bbgen.sine_bone_track({"rotation": (0, 6, 0)}, 1.6, 8),
        "crest": bbgen.sine_bone_track({"rotation": (4, 0, 0)}, 1.9, 8),
        "rightWing": bbgen.sine_bone_track({"rotation": (0, 6, 0)}, 2.1, 8),
        "leftWing": bbgen.sine_bone_track({"rotation": (0, -6, 0)}, 2.1, 8),
    }}
    anims["move"] = {"loop": "loop", "animation_length": 1.1, "bones": {
        "body": bbgen.sine_bone_track({"rotation": (6, 0, 0)}, 1.1, 6),
        "rightWing": bbgen.sine_bone_track({"rotation": (0, 14, 0)}, 0.55, 6),
        "leftWing": bbgen.sine_bone_track({"rotation": (0, -14, 0)}, 0.55, 6),
    }}

    bbmodel = bbgen.geo_to_bbmodel(geo, tw, th, color_img, glow_img, mer_img, "matriarca_ninho", anims)
    bbgen.save_bbmodel(OUT / "matriarca_ninho.bbmodel", bbmodel)
    bbgen.save_textures(TEX_OUT, "matriarca_ninho", color_img, glow_img, mer_img)
    bbgen.write_manifest(OUT / "matriarca_ninho.json", "matriarca_ninho", "geometry.fendas.matriarca_ninho",
                          ["idle", "move", "windup", "attack", "recovery", "windup_wingstorm",
                           "attack_wingstorm", "enrage", "hit", "death"],
                          "matriarca_ninho", "matriarca_ninho_glow", "matriarca_ninho_mer")
    print("matriarca_ninho:", geo.cube_count, "cubos,", tw, "x", th)
    return geo.cube_count


# =============================================================================
# 2) VAGONETA DEVORADORA -- mimic de vagoneta de minerio (carro-armadilha)
# =============================================================================
def build_vagoneta_devoradora_bb():
    rng = random.Random(9007)
    geo = Geo("geometry.fendas.vagoneta_devoradora", 10, 7, (0, 1.4, 0))
    atlas = Atlas(with_glow=True, start=256)
    wood = outlined(speckle(rng, STONE_D, shade(STONE_D, 0.8), 0.1, 0.05), OUTLINE, 1, "tb")
    wood_d = speckle(rng, shade(STONE_D, 0.7), shade(STONE_D, 0.55), 0.1, 0.05)
    ore = outlined(speckle(rng, art_mobs.STONE, GOLD, 0.18, 0.06), OUTLINE, 1, "t")
    iron = speckle(rng, (150, 150, 158, 255), (100, 100, 108, 255), 0.1, 0.05)
    tooth_fn = solid(rng, (235, 230, 218, 255), 0.04)
    gem_glow = lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 200)

    root = geo.bone("root", pivot=(0, 0, 0))
    base = geo.bone("base", "root", pivot=(0, 4, 0))
    # chassi em 3 segmentos tapered (nao uma caixa unica) -- cada um com leve
    # inclinacao propria pra leitura de madeira entortada/remendada
    geo.cube(base, atlas, (-5, 1, 1), (10, 7, 5.5), {"all": wood}, rotation=(0, 0, -1.5))
    geo.cube(base, atlas, (-5.3, 1.2, -5.2), (10.6, 7.6, 6.2), {"all": wood}, rotation=(0, 0, 1.0))
    geo.cube(base, atlas, (-4.6, 1.5, -11.3), (9.2, 6.6, 5.8), {"all": wood_d}, rotation=(0, 0, -0.8))
    # trilhos laterais (tabuas finas salientes nas bordas, quebra caixa lisa)
    for sx in (-1, 1):
        geo.cube(base, atlas, (sx * 5.3 - (0.8 if sx > 0 else 0), 6.5, -8), (0.8, 2.2, 15), {"all": wood_d},
                 rotation=(0, 0, sx * 3), inflate=0.04)
    for sz in (4.5, -10.5):
        geo.cube(base, atlas, (-5.5, 2, sz - 0.6), (11, 1.4, 1.2), {"all": iron})
    # rebites (cubos de detalhe espalhados, 8x)
    for i in range(8):
        px = -4.4 + (i % 4) * 2.9
        pz = 3.6 if i < 4 else -9.6
        geo.cube(base, atlas, (px, 7.3, pz), (0.6, 0.6, 0.6), {"all": solid(rng, shade(GOLD_D, 0.8), 0.05)})

    # crosta de minerio "disfarce" -- varios calombos irregulares (NAO uma unica
    # caixa), com nodulos dourados brilhantes incrustados
    disguise = geo.bone("disguise", "base", pivot=(0, 9, -2))
    lumps = [((-3.2, 8.5, -7), (4.6, 3.2, 5.2), 4), ((0.6, 9, -2), (4.2, 3.8, 6), -6),
             ((-4, 8.2, 1.5), (3.6, 2.6, 4.4), 8), ((1.2, 8.6, 4), (3.8, 3, 4.8), -5),
             ((-1.5, 10.4, -4.5), (3.2, 2.4, 4), 3), ((-3.8, 8, -11.5), (3.4, 2.4, 3.6), -4)]
    for (o, s, rot) in lumps:
        geo.cube(disguise, atlas, o, s, {"all": ore}, inflate=0.1, rotation=(0, rot, rot * 0.4))
    for i, (px, pz) in enumerate(((-2.5, -3), (2.2, 1), (-1, -9.5))):
        geo.cube(disguise, atlas, (px - 0.6, 11, pz - 0.6), (1.2, 1.2, 1.2), {"all": TRANSPARENT},
                 glow_faces={"all": lambda x, y, w_, h_: with_alpha(GOLD, 220)}, inflate=0.05)
    geo.cube(disguise, atlas, (-1.1, 10.6, -2.6), (2.2, 2.2, 0.4), {"all": TRANSPARENT},
             glow_faces={"all": gem_glow})  # gema nucleo (nucleo falso no "topo do minerio")

    # mandibula escondida sob o disfarce (boca falsa de vagoneta)
    jaw = geo.bone("jaw", "base", pivot=(0, 5, -13.5))
    geo.cube(jaw, atlas, (-5, 1.5, -16.5), (10, 5.5, 6), {"all": TRANSPARENT},
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 150)})
    geo.cube(jaw, atlas, (-5.2, 0.8, -17), (10.4, 1.4, 6.6), {"all": wood_d})  # mandibula inferior visivel
    tongue = geo.bone("tongue", "jaw", pivot=(0, 2.5, -16))
    geo.cube(tongue, atlas, (-1.4, 1.6, -19.5), (2.8, 1, 5), {"all": solid(rng, (120, 30, 40, 255), 0.06)})
    for i in range(12):
        tx = -4.3 + i * 0.8
        geo.cube(jaw, atlas, (tx, 5.6, -17 + (0.3 if i % 2 else 0)), (0.7, 2.2, 0.7), {"all": tooth_fn},
                 rotation=(0, 0, -6 + (i % 3) * 6))
    for i in range(10):
        tx = -4.0 + i * 0.85
        geo.cube(jaw, atlas, (tx, 0.9, -16.8 + (0.3 if i % 2 == 0 else 0)), (0.7, 1.8, 0.7), {"all": tooth_fn},
                 rotation=(0, 0, 4 - (i % 3) * 5))

    # correntes penduradas (sinal de "coisa presa"/armadilha), 2 lados x 3 elos
    for sx in (-1, 1):
        chain = geo.bone(f"chain{'R' if sx > 0 else 'L'}", "base", pivot=(sx * 5.6, 6.5, -2))
        for i in range(3):
            geo.cube(chain, atlas, (sx * 5.6 - 0.4, 6.5 - i * 1.3, -2.3), (0.8, 1.1, 0.6), {"all": iron},
                     rotation=(0, 0, 18 if i % 2 == 0 else -18))

    # espinhos nas costas (quebra silhueta reta do topo)
    for i, px in enumerate((-3.5, -1.2, 1.2, 3.5)):
        geo.cube(base, atlas, (px - 0.5, 8, -8.5 - (i % 2) * 0.6), (1, 2.4, 1), {"all": wood_d},
                 rotation=(14, 0, 0), inflate=0.02)
    for i, px in enumerate((-2, 2)):
        geo.cube(base, atlas, (px - 0.4, 8.4, -2.5), (0.8, 2, 0.8), {"all": ore}, rotation=(-10, 0, 0))

    # rodas com raios (cada roda = cubo bone proprio p/ girar; hub+aro+4 raios)
    def wheel(name, pivot):
        wb = geo.bone(name, "base", pivot=pivot)
        geo.cube(wb, atlas, (pivot[0] - 1.8, pivot[1] - 1.8, pivot[2] - 0.6), (3.6, 3.6, 1.2),
                 {"all": outlined(iron, (40, 40, 44, 255), 1, "tb")}, inflate=0.02)  # aro
        geo.cube(wb, atlas, (pivot[0] - 0.7, pivot[1] - 0.7, pivot[2] - 0.75), (1.4, 1.4, 1.5),
                 {"all": solid(rng, shade(GOLD_D, 0.7), 0.04)})  # cubo central
        for ang in (0, 90, 45, 135):
            geo.cube(wb, atlas, (pivot[0] - 1.5, pivot[1] - 0.25, pivot[2] - 0.65), (3, 0.5, 1.3),
                     {"all": solid(rng, shade(iron_c := (90, 90, 98, 255), 0.9))}, rotation=(0, 0, ang))
        return wb
    wheel("wheel0", (-5.6, 3, -7.5))
    wheel("wheel1", (5.6, 3, -7.5))
    wheel("wheel2", (-5.6, 3, 2.5))
    wheel("wheel3", (5.6, 3, 2.5))
    for sz in (-7.5, 2.5):
        geo.cube(base, atlas, (-5.6, 2.6, sz - 0.5), (11.2, 0.8, 1), {"all": iron})  # eixo

    # placas de protecao (skid) frente/tras
    geo.cube(base, atlas, (-4.5, 0.4, -16.5), (9, 1, 1.4), {"all": iron}, rotation=(-8, 0, 0))
    geo.cube(base, atlas, (-4.5, 0.4, 6.5), (9, 1, 1.4), {"all": iron}, rotation=(8, 0, 0))

    color_img, tw, th, glow_img = atlas.finish()
    mer_img = bbgen.mer_from_glow(glow_img, tw, th)

    secondary = {"tongue": ("jaw", 0.05, 0.7)}
    anims = {}
    anims["windup_reveal"] = make_action_anim("vagoneta_devoradora", "windup_reveal",
        {"disguise": {"rotation": (-6, 10, 0), "position": (0, 1.4, 0)}, "jaw": {"rotation": (-32, 0, 0)}},
        0.5, 0.0, 0.05)
    anims["attack_bite"] = make_action_anim("vagoneta_devoradora", "attack_bite",
        {"jaw": {"rotation": (26, 0, 0)}, "tongue": {"position": (0, 0, -2)}}, 0.1, 0.1, 0.1, secondary=secondary)
    anims["windup_rail"] = make_action_anim("vagoneta_devoradora", "windup_rail",
        {"base": {"rotation": (0, 0, -4)}, "chainL": {"rotation": (0, 0, 10)}, "chainR": {"rotation": (0, 0, -10)}},
        0.7, 0.0, 0.05)
    anims["attack_rail"] = make_action_anim("vagoneta_devoradora", "attack_rail",
        {"base": {"position": (0, 0, -9), "rotation": (0, 0, 0)}}, 0.1, 0.3, 0.1)
    anims["hit"] = make_action_anim("vagoneta_devoradora", "hit", {"base": {"rotation": (-4, 0, 0)}}, 0.08, 0.05, 0.1)
    anims["death"] = make_death_anim({"disguise": {"position": (0, 3, 0), "rotation": (0, 0, 60)},
                                       "jaw": {"rotation": (-40, 0, 0)}}, 1.0)
    anims["idle"] = {"loop": "loop", "animation_length": 2.4, "bones": {
        "disguise": bbgen.sine_bone_track({"rotation": (1.4, 0, 0)}, 2.4, 8),
        "chainL": bbgen.sine_bone_track({"rotation": (0, 0, 6)}, 1.8, 8),
        "chainR": bbgen.sine_bone_track({"rotation": (0, 0, -6)}, 1.8, 8),
    }}
    anims["move"] = {"loop": "loop", "animation_length": 0.8, "bones": {
        "wheel0": bbgen.sine_bone_track({"rotation": (360, 0, 0)}, 0.8, 16),
        "wheel1": bbgen.sine_bone_track({"rotation": (360, 0, 0)}, 0.8, 16),
        "wheel2": bbgen.sine_bone_track({"rotation": (360, 0, 0)}, 0.8, 16),
        "wheel3": bbgen.sine_bone_track({"rotation": (360, 0, 0)}, 0.8, 16),
        "base": bbgen.sine_bone_track({"position": (0, 0.4, 0)}, 0.4, 6),
    }}

    bbmodel = bbgen.geo_to_bbmodel(geo, tw, th, color_img, glow_img, mer_img, "vagoneta_devoradora", anims)
    bbgen.save_bbmodel(OUT / "vagoneta_devoradora.bbmodel", bbmodel)
    bbgen.save_textures(TEX_OUT, "vagoneta_devoradora", color_img, glow_img, mer_img)
    bbgen.write_manifest(OUT / "vagoneta_devoradora.json", "vagoneta_devoradora",
                          "geometry.fendas.vagoneta_devoradora",
                          ["idle", "move", "windup_reveal", "attack_bite", "windup_rail",
                           "attack_rail", "hit", "death"],
                          "vagoneta_devoradora", "vagoneta_devoradora_glow", "vagoneta_devoradora_mer")
    print("vagoneta_devoradora:", geo.cube_count, "cubos,", tw, "x", th)
    return geo.cube_count


# =============================================================================
# 3) RAINHA DE MEL-CRISTAL -- matriarca das colmeias, trono de favo
# =============================================================================
def build_rainha_mel_cristal_bb():
    rng = random.Random(9010)
    geo = Geo("geometry.fendas.rainha_mel_cristal", 9, 12, (0, 3.2, 0))
    atlas = Atlas(with_glow=True, start=256)
    carapace = outlined(speckle(rng, AMBER_D, shade(AMBER_D, 0.65), 0.1, 0.05), OUTLINE, 1, "tb")
    comb = outlined(speckle(rng, AMBER, AMBER_D, 0.14, 0.05), OUTLINE, 1, "t")
    band = speckle(rng, shade(AMBER_D, 1.15), AMBER_D, 0.1, 0.05)
    crystal = lambda x, y, w_, h_: with_alpha(CRYSTAL_V, 220)
    crystal_fn = solid(rng, CRYSTAL_V, 0.05)

    root = geo.bone("root", pivot=(0, 0, 0))
    # trono-favo: celulas hexagonais (aproximadas por prismas rotacionados 60deg)
    # ao redor de um nucleo -- silhueta de colmeia, nao uma plataforma lisa
    throne = geo.bone("throne", "root", pivot=(0, 5, 0))
    geo.cube(throne, atlas, (-3, 1, -3), (6, 7, 6), {"all": comb})
    for i in range(6):
        ang = i * 60
        rad = math.radians(ang)
        px, pz = 6.2 * math.sin(rad), 6.2 * math.cos(rad)
        cell = geo.bone(f"combCell{i}", "throne", pivot=(px, 4, pz), rotation=(0, ang, 0))
        geo.cube(cell, atlas, (px - 2.2, 1.5, pz - 2.2), (4.4, 6, 4.4), {"all": comb}, rotation=(0, 0, 0))
    for sx, sz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        geo.cube(throne, atlas, (sx * 7 - (1.4 if sx > 0 else 0), 0, sz * 7 - (1.4 if sz > 0 else 0)),
                 (1.4, 5, 1.4), {"all": band}, rotation=(0, 0, sx * 4))

    body = geo.bone("body", "throne", pivot=(0, 13, 0))
    # abdomen: pilha afunilada de 4 segmentos (NAO uma caixa unica) + bandas claras
    segs = [((-3.5, 8, -3.2), (7, 4.4, 6.4)), ((-3.1, 11.8, -2.8), (6.2, 4, 5.6)),
            ((-2.6, 15.2, -2.3), (5.2, 3.6, 4.6)), ((-2.0, 18.2, -1.8), (4, 3, 3.6))]
    for i, (o, s) in enumerate(segs):
        geo.cube(body, atlas, o, s, {"all": carapace}, rotation=(0, 0, 0))
        geo.cube(body, atlas, (o[0], o[1] + s[1] - 0.6, o[2] - 0.1), (s[0], 0.7, s[2] + 0.2), {"all": band})

    thorax = geo.bone("thorax", "body", pivot=(0, 21.5, -1))
    geo.cube(thorax, atlas, (-3.2, 20, -4.5), (6.4, 5.5, 4.5), {"all": carapace})
    geo.cube(thorax, atlas, (-4, 21, -4), (1.4, 3, 3), {"all": band}, inflate=0.05)
    geo.cube(thorax, atlas, (2.6, 21, -4), (1.4, 3, 3), {"all": band}, inflate=0.05)

    head = geo.bone("head", "thorax", pivot=(0, 25.5, -4.5))
    face = overlay(carapace, art_mobs.face_paint(rng, shade(AMBER_D, 1.1), shade(AMBER_D, 0.5),
                                                  (235, 220, 255, 255), CRYSTAL_V, (30, 10, 40, 255), shade(CRYSTAL_V, 0.6)))
    geo.cube(head, atlas, (-3.2, 23, -8), (6.4, 6.2, 6), {"north": face, "all": carapace},
             glow_faces={"north": lambda x, y, w_, h_: (with_alpha(CRYSTAL_V, 190) if (abs(y / max(1, h_ - 1) - 0.42) < 0.12 and (abs(x / max(1, w_ - 1) - 0.27) < 0.1 or abs(x / max(1, w_ - 1) - 0.73) < 0.1)) else (0, 0, 0, 0)), "all": TRANSPARENT})
    mand_l = geo.bone("mandL", "head", pivot=(-2.4, 23.5, -8.5), rotation=(0, -18, 0))
    geo.cube(mand_l, atlas, (-3.6, 22.8, -10.5), (1.6, 1.3, 2.6), {"all": solid(rng, shade(AMBER_D, 0.6), 0.05)})
    mand_r = geo.bone("mandR", "head", pivot=(2.4, 23.5, -8.5), rotation=(0, 18, 0))
    geo.cube(mand_r, atlas, (2, 22.8, -10.5), (1.6, 1.3, 2.6), {"all": solid(rng, shade(AMBER_D, 0.6), 0.05)})
    ant_l = geo.bone("antL", "head", pivot=(-1.8, 29, -7), rotation=(-25, 0, -15))
    geo.cube(ant_l, atlas, (-2.4, 29, -7.5), (0.8, 4.5, 0.8), {"all": solid(rng, AMBER_D, 0.05)})
    ant_r = geo.bone("antR", "head", pivot=(1.8, 29, -7), rotation=(-20, 0, 15))
    geo.cube(ant_r, atlas, (1.6, 29, -7.5), (0.8, 4, 0.8), {"all": solid(rng, AMBER_D, 0.05)})
    for ex in (-2.2, 2.2 - 0.6):
        geo.cube(head, atlas, (ex, 26.5, -8.3), (0.6, 0.6, 0.4), {"all": TRANSPARENT},
                 glow_faces={"all": crystal}, inflate=0.02)

    crown = geo.bone("crown", "head", pivot=(0, 29.2, -5))
    geo.cube(crown, atlas, (-3.6, 29, -6.6), (7.2, 1, 3.2), {"all": band})
    n_spk = 8
    for i in range(n_spk):
        t = i / (n_spk - 1)
        ang = -70 + t * 140
        hgt = 3 + 3.5 * (1 - abs(t - 0.5) * 1.8)
        rad = math.radians(ang)
        px = 3.6 * math.sin(rad)
        spk = geo.bone(f"crownSpk{i}", "crown", pivot=(px, 30, -5 - 0.3 * i), rotation=(-18, ang * 0.4, 0))
        geo.cube(spk, atlas, (px - 0.6, 30, -5.3 - 0.3 * i), (1.2, hgt, 1.2), {"all": TRANSPARENT}, inflate=0.04,
                 glow_faces={"all": crystal})

    def wing_set(side):
        sx = -1 if side == "right" else 1
        wing = geo.bone(f"wing{side.capitalize()}", "body", pivot=(sx * 4.5, 20, 0), rotation=(0, sx * -20, sx * 18))
        membrane = lambda x, y, w_, h_: with_alpha(CRYSTAL_V, 55)
        wx0 = sx * 4.5 - (0 if sx > 0 else 11)
        geo.cube(wing, atlas, (wx0, 13, -1), (11, 9, 1),
                 {"all": ragged_bottom(speckle(rng, shade(AMBER, 0.9), AMBER_D, 0.12, 0.06), 11, 9, 4)}, inflate=0.04)
        geo.cube(wing, atlas, (wx0, 13, -0.2), (11, 9, 0.4), {"all": membrane})
        gx0 = sx * 4.5 - (0 if sx > 0 else 3)
        geo.cube(wing, atlas, (gx0, 19.5, -1.1), (3, 3, 0.3), {"all": TRANSPARENT},
                 glow_faces={"all": lambda x, y, w_, h_: with_alpha(CRYSTAL_V, 90)})
        return wing
    wing_set("right")
    wing_set("left")

    # 6 pernas de inseto (3 pares), cada uma com 3 segmentos tapered -- substitui
    # as 4 patas-espeto originais por pernas articuladas de verdade
    for i, ang in enumerate((35, 90, 145, -35, -90, -145)):
        rad = math.radians(ang)
        px, pz = 5.6 * math.cos(rad), 5.6 * math.sin(rad) + 2
        leg = geo.bone(f"legPatas{i}", "body", pivot=(px, 15, pz), rotation=(0, -ang + 90, 0))
        geo.cube(leg, atlas, (px - 1.6, 11, pz - 1.6), (3.2, 4, 3.2), {"all": carapace})
        knee = geo.bone(f"legKnee{i}", f"legPatas{i}", pivot=(px, 11, pz + 2), rotation=(28, 0, 0))
        geo.cube(knee, atlas, (px - 1.2, 7, pz + 0.5), (2.4, 4, 2.4), {"all": carapace})
        foot = geo.bone(f"legFoot{i}", f"legKnee{i}", pivot=(px, 7, pz + 3))
        geo.cube(foot, atlas, (px - 0.6, 4.5, pz + 2), (1.2, 2.5, 1.6), {"all": solid(rng, shade(AMBER_D, 0.6), 0.05)})

    stinger = geo.bone("stinger", "body", pivot=(0, 9.5, 3.5))
    geo.cube(stinger, atlas, (-1.2, 8.3, 3.5), (2.4, 2.4, 3), {"all": carapace})
    geo.cube(stinger, atlas, (-0.8, 8.6, 6.2), (1.6, 1.6, 2.6), {"all": band})
    geo.cube(stinger, atlas, (-0.4, 8.9, 8.6), (0.8, 0.8, 2), {"all": solid(rng, shade(AMBER_D, 0.55), 0.04)})

    # gotas de mel pendentes (decoracao do trono) + estilhacos de cristal cravados no corpo
    for i, (px, pz) in enumerate(((-5.5, -5.5), (5.5, -5.5), (-5.5, 5.5), (5.5, 5.5))):
        geo.cube(throne, atlas, (px - 0.5, -1.5, pz - 0.5), (1, 2.2, 1), {"all": solid(rng, shade(AMBER, 1.05), 0.05)},
                 inflate=0.02)
    for i, (bx, by, bz, rot) in enumerate(((-3.6, 14, -2, 20), (3.2, 17, -1.5, -15), (-2.8, 20, -3.5, 35),
                                            (2.4, 9.5, -2, -40), (0, 12, -4, 0), (-1.5, 24, -6, 10))):
        geo.cube(body if by < 20 else head, atlas, (bx, by, bz), (1, 1.6, 0.4), {"all": TRANSPARENT},
                 glow_faces={"all": crystal}, rotation=(0, 0, rot), inflate=0.03)

    color_img, tw, th, glow_img = atlas.finish()
    mer_img = bbgen.mer_from_glow(glow_img, tw, th)

    secondary = {"stinger": ("body", 0.08, 0.85)}
    anims = {}
    anims["windup_honey"] = make_action_anim("rainha_mel_cristal", "windup_honey",
        {"wingRight": {"rotation": (0, 0, -15)}, "wingLeft": {"rotation": (0, 0, 15)}, "mandL": {"rotation": (0, -8, 0)},
         "mandR": {"rotation": (0, 8, 0)}}, 0.8, 0.0, 0.05)
    anims["attack_honey"] = make_action_anim("rainha_mel_cristal", "attack_honey",
        {"thorax": {"rotation": (10, 0, 0)}, "mandL": {"rotation": (0, 14, 0)}, "mandR": {"rotation": (0, -14, 0)}},
        0.1, 0.1, 0.1)
    anims["windup_summon"] = make_action_anim("rainha_mel_cristal", "windup_summon",
        {"wingRight": {"rotation": (0, 0, 35)}, "wingLeft": {"rotation": (0, 0, -35)}, "crown": {"rotation": (0, 20, 0)}},
        1.2, 0.0, 0.05)
    anims["cast_summon"] = make_action_anim("rainha_mel_cristal", "cast_summon",
        {"crown": {"position": (0, 1.2, 0)}, "stinger": {"rotation": (-10, 0, 0)}}, 0.1, 0.1, 0.1, secondary=secondary)
    anims["windup_bite"] = make_action_anim("rainha_mel_cristal", "windup_bite", {"head": {"rotation": (-12, 0, 0)}}, 0.6, 0.0, 0.05)
    anims["attack_bite"] = make_action_anim("rainha_mel_cristal", "attack_bite",
        {"head": {"rotation": (22, 0, 0)}, "mandL": {"rotation": (0, 20, 0)}, "mandR": {"rotation": (0, -20, 0)}},
        0.1, 0.1, 0.1)
    anims["enrage"] = make_action_anim("rainha_mel_cristal", "enrage", {"crown": {"rotation": (0, 0, 0)},
        "thorax": {"rotation": (-6, 0, 0)}}, 0.1, 0.3, 0.1)
    anims["hit"] = make_action_anim("rainha_mel_cristal", "hit", {"body": {"rotation": (-6, 0, 0)}}, 0.08, 0.05, 0.12)
    anims["death"] = make_death_anim({"crown": {"position": (0, -3, 0)}, "throne": {"position": (0, -2, 0)},
                                       "wingRight": {"rotation": (0, 0, 60)}, "wingLeft": {"rotation": (0, 0, -60)}}, 1.5)
    anims["idle"] = {"loop": "loop", "animation_length": 2.6, "bones": {
        "root": bbgen.sine_bone_track({"position": (0, 0.6, 0)}, 2.6, 8),
        "crown": bbgen.sine_bone_track({"rotation": (0, 25, 0)}, 2.6, 10),
        "wingRight": bbgen.sine_bone_track({"rotation": (0, 0, 7)}, 1.4, 8),
        "wingLeft": bbgen.sine_bone_track({"rotation": (0, 0, -7)}, 1.4, 8),
        "stinger": bbgen.sine_bone_track({"rotation": (6, 0, 0)}, 2.0, 8),
    }}
    anims["move"] = {"loop": "loop", "animation_length": 1.0, "bones": {
        "body": bbgen.sine_bone_track({"rotation": (4, 0, 0)}, 1.0, 6),
        "wingRight": bbgen.sine_bone_track({"rotation": (0, 0, 16)}, 0.5, 6),
        "wingLeft": bbgen.sine_bone_track({"rotation": (0, 0, -16)}, 0.5, 6),
    }}

    bbmodel = bbgen.geo_to_bbmodel(geo, tw, th, color_img, glow_img, mer_img, "rainha_mel_cristal", anims)
    bbgen.save_bbmodel(OUT / "rainha_mel_cristal.bbmodel", bbmodel)
    bbgen.save_textures(TEX_OUT, "rainha_mel_cristal", color_img, glow_img, mer_img)
    bbgen.write_manifest(OUT / "rainha_mel_cristal.json", "rainha_mel_cristal",
                          "geometry.fendas.rainha_mel_cristal",
                          ["idle", "move", "windup_honey", "attack_honey", "windup_summon", "cast_summon",
                           "windup_bite", "attack_bite", "enrage", "hit", "death"],
                          "rainha_mel_cristal", "rainha_mel_cristal_glow", "rainha_mel_cristal_mer")
    print("rainha_mel_cristal:", geo.cube_count, "cubos,", tw, "x", th)
    return geo.cube_count


BUILDERS = [build_matriarca_ninho_bb, build_vagoneta_devoradora_bb, build_rainha_mel_cristal_bb]

if __name__ == "__main__":
    for fn in BUILDERS:
        fn()
