#!/usr/bin/env python3
"""build_bb_bestas_v2.py -- REBUILD FROM SCRATCH (v2, substitui a 1a leva
fraca) de 3 bestas do Overworld (alcateia_sombra, verme_dunas, urso_musgo)
e do espectro_vento do Arquipelago, alvo 50-90 cubos cada, silhueta organica
via cubos rotacionados/afunilados, atlas quadrado pintado a mao (shelf
packer + pintura em camadas de art_mobs.Atlas/Geo), glow+MER, animacoes
catmullrom com movimento secundario (cauda, pelagem, farrapos, segmentos
do verme ondulando).

Ferramenta local (como build_bb_arquipelago_comuns.py): NAO roda no
build.sh, NAO escreve em addon/RP|BP -- so' em art/blockbench/. Mantem os
MESMOS nomes/duracoes de clipe de acao que art_enemies.py/art_bestiario.py
definem hoje (contrato com enemies.ts); so' idle/move passam a ser
propriedade do Blockbench (keyframes catmullrom reais com atraso de fase).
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
eye_slit = art_mobs.eye_slit
ragged_bottom = art_mobs.ragged_bottom
TRANSPARENT = art_enemies.TRANSPARENT
OUTLINE = art_mobs.OUTLINE
cel_v = art_enemies.cel_v
cel_h = art_enemies.cel_h
two_eyes_glow = art_enemies.two_eyes_glow
glow_box = art_enemies.glow_box
overlay = art_enemies.overlay

WOLF_FUR = art_enemies.WOLF_FUR
WOLF_FUR_D = art_enemies.WOLF_FUR_D
WOLF_RIB = art_enemies.WOLF_RIB
WOLF_EYE = art_enemies.WOLF_EYE
WORM_BASE = art_enemies.WORM_BASE
WORM_MID = art_enemies.WORM_MID
WORM_DARK = art_enemies.WORM_DARK
WORM_MOUTH = art_enemies.WORM_MOUTH
BEAR_FUR = art_enemies.BEAR_FUR
BEAR_FUR_D = art_enemies.BEAR_FUR_D
BEAR_MOSS = art_enemies.BEAR_MOSS
BEAR_SHROOM = art_enemies.BEAR_SHROOM
SKY_WHITE = art_mobs.SKY_WHITE
STORM_BLUE = art_mobs.STORM_BLUE
STORM_BLUE_D = art_mobs.STORM_BLUE_D
CYAN_GLOW = art_mobs.CYAN_GLOW
CLOUD_WHITE = (236, 243, 250, 140)

OUT = Path(__file__).resolve().parent
TEX_OUT = OUT / "textures"


def kf_clip(bone_specs, length, n=8):
    bones = {}
    for bone, chans in bone_specs.items():
        merged = {}
        for ch, (peaks, phase) in chans.items():
            t = bbgen.sine_bone_track({ch: peaks}, length, n, phase=phase)
            merged[ch] = t[ch]
        bones[bone] = merged
    return {"loop": "loop", "animation_length": length, "bones": bones}


def _pad_to_square(img, size):
    from PIL import Image
    sq = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    sq.paste(img, (0, 0))
    return sq


def emit(model_name, geo, atlas, anims, manifest_anims, generator):
    color_img, tw, th, glow_img = atlas.finish()
    # quality bar exige atlas QUADRADO (128-256px) -- o shelf-packer recorta
    # pelo bbox usado (retangular); preenche com padding transparente ate o
    # proximo tamanho quadrado padrao sem mexer nos UVs (offsets em pixel
    # continuam validos, so' a tela cresce).
    sq_size = next(s for s in (128, 160, 192, 224, 256, 320) if s >= max(tw, th))
    color_img = _pad_to_square(color_img, sq_size)
    glow_img = _pad_to_square(glow_img, sq_size) if glow_img is not None else None
    tw = th = sq_size
    mer_img = bbgen.mer_from_glow(glow_img, tw, th)
    bbmodel = bbgen.geo_to_bbmodel(geo, tw, th, color_img, glow_img, mer_img, model_name, anims)
    bbgen.save_bbmodel(OUT / f"{model_name}.bbmodel", bbmodel)
    bbgen.save_textures(TEX_OUT, model_name, color_img, glow_img, mer_img)
    bbgen.write_manifest(OUT / f"{model_name}.json", model_name, geo.ident, manifest_anims,
                          model_name, f"{model_name}_glow", f"{model_name}_mer", generator=generator)
    print(f"{model_name}: {geo.cube_count} cubos, {tw}x{th}")
    return geo.cube_count


# =============================================================================
# 1) ALCATEIA DE SOMBRA -- lobo esguio, focinho longo, pelagem em camadas,
#    olhos multiplos emissivos, cauda quebrada/torta
# =============================================================================
def build_alcateia_sombra_v2():
    rng = random.Random(31001)
    geo = Geo("geometry.fendas.alcateia_sombra", 3, 2, (0, 0.8, 0))
    atlas = Atlas(with_glow=True, start=192)
    fur = outlined(cel_v([shade(WOLF_FUR, 1.65), shade(WOLF_FUR_D, 1.5)]), OUTLINE, 1, "tb")
    fur_pale = cel_v([shade(WOLF_FUR, 2.0), shade(WOLF_FUR, 1.5)])
    rib = cel_v([shade(WOLF_RIB, 1.35), shade(WOLF_RIB, 1.0)])
    shag = speckle(rng, shade(WOLF_FUR, 1.6), shade(WOLF_FUR_D, 1.4), 0.16, 0.08)

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 8, 0))
    # torso afunilado: 3 segmentos (peito largo -> quadril estreito), nao 1 bloco liso
    geo.cube(body, atlas, (-3.5, 5, -7), (7, 6, 6), {"all": rib})           # peito, costelas visiveis
    geo.cube(body, atlas, (-3.2, 5.3, -1), (6.4, 5.6, 5), {"all": fur})      # barriga/meio
    geo.cube(body, atlas, (-2.6, 5.6, 4), (5.2, 5, 3), {"all": fur})        # quadril estreito
    geo.cube(body, atlas, (-3.6, 10.6, -6.5), (7.2, 1.4, 11), {"all": shag}, inflate=0.1)  # crista dorsal esfarrapada
    for i, dx in enumerate((-2.8, 2.8)):  # tufos de pelagem no ombro (outer)
        geo.cube(body, atlas, (dx - 0.9, 9, -6), (1.8, 2.4, 2.6), {"all": shag}, inflate=0.08)
    for i, dx in enumerate((-2.2, 2.2)):  # tufos de pelagem na anca
        geo.cube(body, atlas, (dx - 0.8, 8.6, 5), (1.6, 2.2, 2), {"all": shag}, inflate=0.06)
    geo.cube(body, atlas, (-3.7, 5.2, -7.2), (0.5, 3.5, 4), {"all": rib})    # placa de costela lateral direita
    geo.cube(body, atlas, (3.2, 5.2, -7.2), (0.5, 3.5, 4), {"all": rib})     # placa de costela lateral esquerda
    geo.cube(body, atlas, (-3.9, 6, -5), (0.4, 2, 3), {"all": shade(WOLF_RIB, 0.65)})
    geo.cube(body, atlas, (3.5, 6, -5), (0.4, 2, 3), {"all": shade(WOLF_RIB, 0.65)})
    geo.cube(body, atlas, (-3.5, 5, -1.5), (0.5, 4.5, 2.5), {"all": shade(WOLF_FUR, 0.85)})  # placa de pelagem lateral dir meio
    geo.cube(body, atlas, (3, 5, -1.5), (0.5, 4.5, 2.5), {"all": shade(WOLF_FUR, 0.85)})      # placa de pelagem lateral esq meio
    geo.cube(body, atlas, (-2, 4.4, -6), (4, 1, 11), {"all": shade(WOLF_FUR_D, 0.85)})        # barriga magra (costelas aparecem)
    geo.cube(body, atlas, (-1.8, 11.8, 0), (3.6, 1.2, 4), {"all": shag}, inflate=0.05)        # crina extra no meio das costas

    neck_fur = geo.bone("neckFur", "body", pivot=(0, 9, -7))
    for i, (dx, dy) in enumerate(((-1.2, 9), (0, 9.6), (1.2, 9))):
        geo.cube(neck_fur, atlas, (dx - 0.7, dy, -8.5), (1.4, 1.8, 1.6), {"all": shag}, inflate=0.04)  # colar de pelagem

    head = geo.bone("head", "body", pivot=(0, 9, -7))
    geo.cube(head, atlas, (-2, 7.4, -11), (4, 3.6, 4), {"all": fur})                       # cranio
    geo.cube(head, atlas, (-1.3, 7, -14), (2.6, 2.6, 3), {"all": fur_pale})                # focinho afunilado (tapered)
    geo.cube(head, atlas, (-1.1, 6.6, -16.6), (2.2, 1.6, 1.6), {"all": shade(WOLF_FUR, 0.9)})  # nariz/ponta do focinho
    geo.cube(head, atlas, (-1.3, 6.3, -15), (2.6, 1, 2), {"all": shade(fur_pale[0] if False else WOLF_FUR, 0.8) if False else shade(WOLF_FUR, 0.75)})  # queixo/mandibula
    for sx, nm in ((-1, "earR"), (1, "earL")):
        ear = geo.bone(nm, "head", pivot=(sx * 1.6, 10.6, -9.5), rotation=(-18, 0, sx * -14))
        geo.cube(ear, atlas, (sx * 1.6 - (1.1 if sx > 0 else 0), 10.6, -10.2), (1.1, 2.2, 1), {"all": fur})
    # olhos multiplos pequenos (errado/inquietante de proposito -- 2 pares)
    for sx in (-1, 1):
        geo.cube(head, atlas, (sx * 1.9 - (0 if sx > 0 else 1.1), 8.3, -13.1), (1.1, 0.8, 0.3), {"all": TRANSPARENT},
                 glow_faces={"north": eye_slit(None, WOLF_EYE, 1.1, 0.8), "all": TRANSPARENT})
        geo.cube(head, atlas, (sx * 1.1 - (0 if sx > 0 else 0.6), 7.7, -12.6), (0.6, 0.4, 0.3), {"all": TRANSPARENT},
                 glow_faces={"north": eye_slit(None, WOLF_EYE, 0.6, 0.4), "all": TRANSPARENT})
    geo.cube(head, atlas, (-2.2, 9.6, -9.8), (4.4, 1, 2.6), {"all": shag}, inflate=0.04)   # sobrancelha/testa peluda
    geo.cube(head, atlas, (-2.1, 8.8, -9.5), (0.9, 0.9, 0.9), {"all": shag})               # tufo de bochecha dir
    geo.cube(head, atlas, (1.2, 8.8, -9.5), (0.9, 0.9, 0.9), {"all": shag})                # tufo de bochecha esq

    tail1 = geo.bone("tail1", "body", pivot=(0, 7, 7))
    geo.cube(tail1, atlas, (-0.9, 5.8, 7), (1.8, 1.8, 4), {"all": fur}, rotation=(14, 0, 0))
    tail2 = geo.bone("tail2", "tail1", pivot=(0, 5.6, 11))
    geo.cube(tail2, atlas, (-0.8, 5, 11), (1.6, 1.6, 3.2), {"all": fur}, rotation=(32, 14, 0))  # quebrada/torta
    tail3 = geo.bone("tail3", "tail2", pivot=(0, 4.2, 14))
    geo.cube(tail3, atlas, (-0.6, 3.6, 14), (1.2, 1.2, 2.2), {"all": shag}, rotation=(10, -8, 0))
    geo.cube(tail3, atlas, (-0.9, 3.3, 15.8), (1.8, 1.8, 1.2), {"all": shag}, inflate=0.06)  # tufo da ponta

    legs = []
    for sx, sz, nm in ((-1, -1, "frontRight"), (1, -1, "frontLeft"), (-1, 1, "backRight"), (1, 1, "backLeft")):
        leg_piv = (sx * 2.6, 5, sz * 5)
        leg = geo.bone(nm, "body", pivot=leg_piv)
        geo.cube(leg, atlas, (leg_piv[0] - 1.1, 2.4, leg_piv[2] - 1.1), (2.2, 2.8, 2.2), {"all": fur})  # coxa
        lower = geo.bone(f"{nm}Lower", nm, pivot=(leg_piv[0], 2.4, leg_piv[2]))
        geo.cube(lower, atlas, (leg_piv[0] - 0.9, 0, leg_piv[2] - 0.9), (1.8, 2.6, 1.8), {"all": shade(WOLF_FUR, 0.85)})  # canela
        geo.cube(lower, atlas, (leg_piv[0] - 1, -0.3, leg_piv[2] - 1.3), (2, 0.6, 2.2), {"all": shade(WOLF_FUR_D, 0.8)})  # pata
        geo.cube(lower, atlas, (leg_piv[0] - 0.5, -0.6, leg_piv[2] - 1.6), (1, 0.4, 0.6), {"all": shade(WOLF_FUR_D, 0.55)})  # garra/dedo
        legs.append(nm)
        legs.append(f"{nm}Lower")

    idle = kf_clip({
        "body": {"position": ((0, 0.4, 0), 0.0)},
        "tail1": {"rotation": ((0, 6, 0), 0.0)},
        "tail2": {"rotation": ((0, 10, 0), 0.12)},
        "tail3": {"rotation": ((0, 14, 0), 0.22)},
        "earR": {"rotation": ((3, 0, 0), 0.1)}, "earL": {"rotation": ((3, 0, 0), 0.18)},
        "neckFur": {"position": ((0, 0.3, 0), 0.05)},
    }, length=2.0, n=10)
    move = kf_clip({
        "frontRight": {"rotation": ((22, 0, 0), 0.0)}, "backLeft": {"rotation": ((22, 0, 0), 0.0)},
        "frontLeft": {"rotation": ((-22, 0, 0), 0.0)}, "backRight": {"rotation": ((-22, 0, 0), 0.0)},
        "frontRightLower": {"rotation": ((16, 0, 0), 0.08)}, "backLeftLower": {"rotation": ((16, 0, 0), 0.08)},
        "frontLeftLower": {"rotation": ((-16, 0, 0), 0.08)}, "backRightLower": {"rotation": ((-16, 0, 0), 0.08)},
        "tail1": {"rotation": ((0, 16, 0), 0.0)}, "tail2": {"rotation": ((0, 20, 0), 0.15)},
        "body": {"rotation": ((3, 0, 0), 0.0)},
    }, length=0.5, n=8)

    anims = {}
    anims["windup"] = make_action_anim("alcateia_sombra", "windup", {
        "body": {"rotation": (10, 0, 0), "position": (0, -1.2, 0)}, "head": {"rotation": (-6, 0, 0)}}, 0.35, 0.15, 0.0,
        secondary={"tail2": ("tail1", 0.1, 1.0), "tail3": ("tail2", 0.12, 1.0)})
    anims["attack"] = make_action_anim("alcateia_sombra", "attack", {
        "body": {"position": (0, 1, 6), "rotation": (-14, 0, 0)}}, 0.07, 0.05, 0.13)
    anims["recovery"] = make_action_anim("alcateia_sombra", "recovery", {
        "body": {"rotation": (0, 0, 70), "position": (0, -1.5, 0)}}, 0.1, 0.3, 0.2,
        secondary={"tail1": ("body", 0.08, 1.1)})
    anims["hit"] = make_action_anim("alcateia_sombra", "hit", {"body": {"rotation": (0, 0, 16)}}, 0.05, 0.05, 0.15)
    anims["death"] = make_death_anim({"body": {"rotation": (0, 0, 85)}, "root": {"position": (0, -3, 0)}}, 0.6)
    anims["idle"] = idle
    anims["move"] = move

    return emit("alcateia_sombra", geo, atlas, anims,
                ["idle", "move", "windup", "attack", "recovery", "hit", "death"], "art_enemies")


# =============================================================================
# 2) VERME DAS DUNAS -- corpo segmentado afunilando em S, placas blindadas,
#    boca em anel com dentes
# =============================================================================
def build_verme_dunas_v2():
    rng = random.Random(31002)
    geo = Geo("geometry.fendas.verme_dunas", 3, 3, (0, 1.3, 0))
    atlas = Atlas(with_glow=True, start=192)
    body_fn = outlined(cel_v([WORM_BASE, WORM_MID, WORM_DARK]), OUTLINE, 1, "tb")
    plate_fn = speckle(rng, shade(WORM_MID, 1.1), WORM_DARK, 0.14, 0.06)
    belly_fn = cel_v([shade(WORM_BASE, 1.15), WORM_MID])

    root = geo.bone("root", pivot=(0, 0, 0))
    seg_sizes = [10, 9, 7.5, 6, 4.5, 3]
    s_curve = [0, 8, -10, 10, -8, 6]  # curva S lateral (x) por segmento, cresce/decresce
    prev_z = 0
    prev_name = "root"
    body_bones = []
    for i, sz in enumerate(seg_sizes):
        x_off = s_curve[i]
        piv = (x_off, sz / 2, -prev_z)
        seg = geo.bone(f"seg{i}", prev_name, pivot=piv, rotation=(0, 0, 0))
        geo.cube(seg, atlas, (piv[0] - sz / 2, 0, -sz / 2 - prev_z), (sz, sz, sz), {"all": body_fn})
        geo.cube(seg, atlas, (piv[0] - sz / 2 - 0.3, sz * 0.55, -sz / 2 - prev_z - 0.3), (sz + 0.6, sz * 0.4, sz + 0.6),
                 {"all": plate_fn}, inflate=0.05)  # placa dorsal blindada (outer)
        geo.cube(seg, atlas, (piv[0] - sz * 0.3, 0, -sz / 2 - prev_z - 0.2), (sz * 0.6, sz * 0.22, sz + 0.4),
                 {"all": belly_fn})  # ventre anelado mais claro
        spike = geo.bone(f"seg{i}Spike", f"seg{i}", pivot=(x_off, sz * 0.95, -prev_z))
        geo.cube(spike, atlas, (x_off - sz * 0.12, sz * 0.9, -prev_z - sz * 0.12), (sz * 0.24, sz * 0.35, sz * 0.24),
                 {"all": shade(WORM_DARK, 0.75)}, rotation=(0, 0, 0))  # espinho dorsal
        body_bones.append(f"seg{i}")
        prev_z += sz * 0.68
        prev_name = f"seg{i}"

    mouth = geo.bone("mouth", "seg0", pivot=(0, seg_sizes[0] / 2, 0))
    ring_r = seg_sizes[0] * 0.42
    for i in range(10):
        ang = 36 * i
        rad = math.radians(ang)
        px, pz = ring_r * math.cos(rad), ring_r * math.sin(rad)
        geo.cube(mouth, atlas, (px - 0.5, seg_sizes[0] * 0.42, pz - 0.5), (1, 2.4, 1), {"all": shade(WORM_DARK, 0.6)},
                 glow_faces={"all": lambda x, y, w_, h_: with_alpha(WORM_MOUTH, 60)}, rotation=(0, -ang, 0))
    for i in range(8):  # anel interno menor de dentes (segunda fileira)
        ang = 45 * i + 22
        rad = math.radians(ang)
        px, pz = (ring_r * 0.55) * math.cos(rad), (ring_r * 0.55) * math.sin(rad)
        geo.cube(mouth, atlas, (px - 0.35, seg_sizes[0] * 0.3, pz - 0.35), (0.7, 1.6, 0.7), {"all": shade(WORM_DARK, 0.5)},
                 rotation=(0, -ang, 0))
    geo.cube(mouth, atlas, (-ring_r * 0.5, 0, -ring_r * 0.5), (ring_r, ring_r * 0.6, ring_r), {"all": TRANSPARENT},
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(WORM_MOUTH, 170)})

    tailfin = geo.bone("tailfin", f"seg{len(seg_sizes) - 1}", pivot=(s_curve[-1], seg_sizes[-1] * 0.5, -prev_z))
    for i, (dx, ang) in enumerate(((-1, -16), (0, 0), (1, 16))):
        geo.cube(tailfin, atlas, (s_curve[-1] + dx - 0.5, seg_sizes[-1] * 0.3, -prev_z), (1, 1, 2.6),
                 {"all": shade(WORM_MID, 0.9)}, rotation=(50, ang, 0))
    for i, (dx, dz) in enumerate(((-2, -2), (2, -1), (0, 1), (-1.5, 2), (1.5, 2.5))):  # cascos de areia aderidos (textura extra do bioma)
        geo.cube(geo.bones[0], atlas, (dx - 0.5, 0, dz - 0.5), (1, 0.6, 1), {"all": speckle(rng, WORM_BASE, shade(WORM_BASE, 0.8), 0.2, 0.08)})
    rib_plate = speckle(rng, WORM_MID, WORM_DARK, 0.16, 0.06)
    for i in (1, 3):  # placas laterais extras em segmentos alternados (quebra silhueta de cilindro liso)
        sz = seg_sizes[i]
        bn = f"seg{i}"
        bone_obj = next(b for b in geo.bones if b["name"] == bn)
        for sx in (-1, 1):
            geo.cube(bone_obj, atlas, (s_curve[i] + sx * sz * 0.5 - (1.2 if sx > 0 else 0), sz * 0.3, -sum(seg_sizes[j] * 0.68 for j in range(i)) - sz * 0.3),
                     (1.2, sz * 0.4, sz * 0.6), {"all": rib_plate}, inflate=0.03)

    idle = kf_clip({
        "seg0": {"position": ((0, 0.6, 0), 0.0)},
        "seg1": {"rotation": ((6, 0, 0), 0.08)}, "seg2": {"rotation": ((6, 0, 0), 0.16)},
        "seg3": {"rotation": ((6, 0, 0), 0.24)}, "seg4": {"rotation": ((6, 0, 0), 0.32)},
        "seg5": {"rotation": ((6, 0, 0), 0.4)},
        "tailfin": {"rotation": ((0, 10, 0), 0.5)},
    }, length=2.4, n=10)
    move = kf_clip({
        "seg1": {"rotation": ((0, 8, 0), 0.06)}, "seg2": {"rotation": ((0, -8, 0), 0.12)},
        "seg3": {"rotation": ((0, 8, 0), 0.18)}, "seg4": {"rotation": ((0, -8, 0), 0.24)},
        "seg5": {"rotation": ((0, 8, 0), 0.3)},
        "tailfin": {"rotation": ((0, 20, 0), 0.4)},
    }, length=0.9, n=10)

    anims = {}
    anims["windup"] = make_action_anim("verme_dunas", "windup", {
        "root": {"position": (0, -3, 0)}, "seg0": {"rotation": (0, 0, 0)}}, 0.6, 0.2, 0.0,
        secondary={"seg1": ("seg0", 0.08, 1.0), "seg2": ("seg1", 0.1, 1.0)})
    anims["attack"] = make_action_anim("verme_dunas", "attack", {
        "root": {"position": (0, 2, 0)}, "mouth": {"rotation": (0, 180, 0)}}, 0.15, 0.15, 0.0)
    anims["recovery"] = make_action_anim("verme_dunas", "recovery", {
        "root": {"position": (0, -4, 0)}}, 0.1, 0.5, 0.4)
    anims["hit"] = make_action_anim("verme_dunas", "hit", {"seg0": {"rotation": (-10, 0, 0)}}, 0.05, 0.05, 0.15)
    anims["death"] = make_death_anim({"root": {"position": (0, -14, 0)}, "seg0": {"rotation": (30, 0, 0)}}, 0.9)
    anims["idle"] = idle
    anims["move"] = move

    return emit("verme_dunas", geo, atlas, anims,
                ["idle", "move", "windup", "attack", "recovery", "hit", "death"], "art_enemies")


# =============================================================================
# 3) URSO-MUSGO -- corpo robusto coberto de musgo/cogumelos, garras, olhos
#    pequenos
# =============================================================================
def build_urso_musgo_v2():
    rng = random.Random(31003)
    geo = Geo("geometry.fendas.urso_musgo", 4, 4, (0, 1.6, 0))
    atlas = Atlas(with_glow=True, start=224)
    fur = outlined(cel_v([shade(BEAR_FUR, 1.35), shade(BEAR_FUR_D, 1.3)]), OUTLINE, 1, "tb")
    fur_d = cel_v([shade(BEAR_FUR_D, 1.3), shade(BEAR_FUR_D, 0.95)])
    moss_fn = cel_h([BEAR_MOSS, shade(BEAR_MOSS, 0.75)])
    shroom_fn = cel_v([BEAR_SHROOM, shade(BEAR_SHROOM, 0.7)])
    flower_fn = cel_v([(224, 200, 120, 255), (180, 150, 70, 255)])
    claw_fn = shade(BEAR_FUR_D, 1.15)

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 10, 0))
    geo.cube(body, atlas, (-7.5, 10, -10), (15, 8, 11), {"all": fur})          # peito/ombros (segmento 1, mais largo)
    geo.cube(body, atlas, (-6.5, 9, 1), (13, 7, 9), {"all": fur})              # meio do corpo
    geo.cube(body, atlas, (-5.5, 8, 10), (11, 6, 6), {"all": fur_d})           # garupa afunilada
    hump = geo.bone("hump", "body", pivot=(0, 18, -6))
    geo.cube(hump, atlas, (-6, 17, -10), (12, 4, 9), {"all": fur})             # corcova
    geo.cube(hump, atlas, (-6.4, 20.6, -10.4), (12.8, 2.6, 15.4), {"all": moss_fn}, inflate=0.05)  # musgo nas costas
    geo.cube(hump, atlas, (-5.4, 15.5, 2), (10.8, 2.4, 6), {"all": moss_fn})   # musgo lombar adicional
    for dx, dz in ((-4, -6), (3, -3), (-2, 2), (4, 4), (0, 7), (-5, 5), (2, -8)):
        geo.cube(hump, atlas, (dx, 22.4, dz), (2.2, 2.6, 2.2), {"all": shroom_fn})       # cogumelos (7)
    for dx, dz in ((-2.5, -4), (1.5, 0), (-1, 4)):
        geo.cube(hump, atlas, (dx, 23, dz), (0.8, 0.9, 0.8), {"all": flower_fn})          # florzinhas no musgo

    head = geo.bone("head", "body", pivot=(0, 15, -10))
    geo.cube(head, atlas, (-4.5, 11, -17), (9, 8, 7), {"all": fur})
    geo.cube(head, atlas, (-3, 10.5, -20.5), (6, 5, 4), {"all": fur})          # focinho/snout saliente
    geo.cube(head, atlas, (-2.2, 10, -22), (4.4, 2.6, 2), {"all": shade(BEAR_FUR, 0.8)})  # nariz/boca
    for sx in (-1, 1):  # orelhas pequenas e redondas
        ear = geo.bone(f"ear{'R' if sx < 0 else 'L'}", "head", pivot=(sx * 3.2, 18.4, -13.5))
        geo.cube(ear, atlas, (sx * 3.2 - (1.6 if sx > 0 else 0), 18.4, -14.5), (1.6, 1.8, 1.6), {"all": fur_d})
    for sx in (-1, 1):  # olhos pequenos (escondidos na pelagem)
        geo.cube(head, atlas, (sx * 1.6 - (0 if sx > 0 else 0.5), 14.4, -19.6), (0.5, 0.5, 0.3), {"all": (18, 14, 10, 255)})

    def leg(side, front):
        sx = -1 if side == "right" else 1
        zoff = -6.5 if front else 6.5
        piv = (sx * 5.5, 8, zoff)
        leg_b = geo.bone(f"{side}Leg{'F' if front else 'B'}", "body", pivot=piv)
        geo.cube(leg_b, atlas, (piv[0] - 2.8, 3.5, piv[2] - 3.2), (5.6, 5, 6.4), {"all": fur})
        lower = geo.bone(f"{side}Leg{'F' if front else 'B'}Lower", f"{side}Leg{'F' if front else 'B'}", pivot=(piv[0], 3.5, piv[2]))
        geo.cube(lower, atlas, (piv[0] - 2.4, 0.4, piv[2] - 2.8), (4.8, 3.6, 5.6), {"all": fur_d})
        geo.cube(lower, atlas, (piv[0] - 2.6, -0.4, piv[2] - 3.2), (5.2, 1, 6.2), {"all": claw_fn})  # pata
        for i, cx in enumerate((-1.6, 0, 1.6)):
            geo.cube(lower, atlas, (piv[0] + cx - 0.4, -1.4, piv[2] - 4.5), (0.8, 1.2, 1.6), {"all": claw_fn})  # garras (3 por pata)
        return leg_b
    for side in ("right", "left"):
        for front in (True, False):
            leg(side, front)

    tail = geo.bone("tail", "body", pivot=(0, 11, 16))
    geo.cube(tail, atlas, (-1.5, 9.5, 16), (3, 3, 2.4), {"all": fur_d})
    geo.cube(body, atlas, (-7.7, 12, -4), (0.6, 4, 6), {"all": fur_d})   # friso de pelagem lateral direita
    geo.cube(body, atlas, (7.1, 12, -4), (0.6, 4, 6), {"all": fur_d})    # friso de pelagem lateral esquerda
    geo.cube(head, atlas, (-4.7, 12.5, -15), (0.5, 3, 5), {"all": fur_d})  # friso lateral da cabeca dir
    geo.cube(head, atlas, (4.2, 12.5, -15), (0.5, 3, 5), {"all": fur_d})   # friso lateral da cabeca esq

    idle = kf_clip({
        "body": {"position": ((0, 0.5, 0), 0.0)},
        "hump": {"rotation": ((2, 0, 0), 0.1)},
        "earR": {"rotation": ((4, 0, 0), 0.15)}, "earL": {"rotation": ((4, 0, 0), 0.22)},
        "tail": {"rotation": ((3, 0, 0), 0.3)},
    }, length=2.4, n=8)
    move = kf_clip({
        "rightLegF": {"rotation": ((18, 0, 0), 0.0)}, "leftLegB": {"rotation": ((18, 0, 0), 0.0)},
        "leftLegF": {"rotation": ((-18, 0, 0), 0.0)}, "rightLegB": {"rotation": ((-18, 0, 0), 0.0)},
        "rightLegFLower": {"rotation": ((12, 0, 0), 0.1)}, "leftLegBLower": {"rotation": ((12, 0, 0), 0.1)},
        "leftLegFLower": {"rotation": ((-12, 0, 0), 0.1)}, "rightLegBLower": {"rotation": ((-12, 0, 0), 0.1)},
        "body": {"rotation": ((4, 0, 0), 0.0)}, "hump": {"rotation": ((5, 0, 0), 0.1)},
    }, length=0.72, n=8)

    anims = {}
    anims["windup"] = make_action_anim("urso_musgo", "windup", {
        "body": {"rotation": (-30, 0, 0), "position": (0, 4, 0)}}, 1.0, 0.0, 0.0,
        secondary={"hump": ("body", 0.12, 1.0), "tail": ("body", 0.1, 1.0)})
    anims["attack"] = make_action_anim("urso_musgo", "attack", {
        "body": {"rotation": (20, 0, 0), "position": (0, -3, 4)}}, 0.2, 0.2, 0.0)
    anims["recovery"] = make_action_anim("urso_musgo", "recovery", {
        "body": {"rotation": (-10, 0, 0)}}, 0.1, 0.5, 0.2)
    anims["hit"] = make_action_anim("urso_musgo", "hit", {"body": {"rotation": (0, 0, 10)}}, 0.05, 0.05, 0.15)
    anims["death"] = make_death_anim({"body": {"rotation": (0, 0, 80)}, "root": {"position": (0, -4, 0)}}, 1.0)
    anims["idle"] = idle
    anims["move"] = move

    return emit("urso_musgo", geo, atlas, anims,
                ["idle", "move", "windup", "attack", "recovery", "hit", "death"], "art_enemies")


# =============================================================================
# 4) ESPECTRO-DO-VENTO -- capa esfarrapada em camadas trançando em fiapos,
#    sem pernas, rosto/maos emissivos, ciano de tempestade
# =============================================================================
def build_espectro_vento_v2():
    rng = random.Random(31004)
    geo = Geo("geometry.fendas.espectro_vento", 5, 6, (0, 2.0, 0))
    atlas = Atlas(with_glow=True, start=256)
    cloud = vgrad(rng, with_alpha(CLOUD_WHITE, 170), with_alpha(STORM_BLUE, 150), 0.05)
    cloak_outer = ragged_bottom(vgrad(rng, SKY_WHITE, STORM_BLUE, 0.06), 10, 16, 3)
    cloak_mid = ragged_bottom(vgrad(rng, shade(SKY_WHITE, 0.9), STORM_BLUE_D, 0.06), 9, 14, 3)
    cloak_inner = ragged_bottom(vgrad(rng, STORM_BLUE, STORM_BLUE_D, 0.06), 8, 13, 3)

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 15, 0))
    geo.cube(body, atlas, (-3.6, 11, -2.8), (7.2, 7, 5.6), {"all": cloud})      # tronco superior
    geo.cube(body, atlas, (-3, 7, -2.4), (6, 5, 4.8), {"all": cloud})           # cintura afunilando

    hood = geo.bone("hood", "body", pivot=(0, 21, 0))
    geo.cube(hood, atlas, (-3, 18, -3), (6, 6, 6), {"all": TRANSPARENT},
             glow_faces={"north": two_eyes_glow(CYAN_GLOW, gap=0.3, eye_w=0.12, eye_h=0.14, eye_y=0.5), "all": TRANSPARENT})
    geo.cube(hood, atlas, (-3.3, 17.7, -3.3), (6.6, 6.6, 6.6), {"all": with_alpha(STORM_BLUE_D, 170)}, inflate=0.1)
    geo.cube(hood, atlas, (-3.6, 17.5, -3.6), (7.2, 2, 7.2), {"all": with_alpha(SKY_WHITE, 100)}, inflate=0.14)  # borda do capuz
    geo.cube(hood, atlas, (-1, 24, -2.5), (2, 1.8, 2), {"all": with_alpha(SKY_WHITE, 130)}, inflate=0.06)  # ponta do capuz
    for sx in (-1, 1):  # abas/orelhas do capuz
        geo.cube(hood, atlas, (sx * 3 - (1 if sx > 0 else 0), 18.5, -1), (1, 3.4, 2.6), {"all": with_alpha(STORM_BLUE_D, 160)},
                 rotation=(0, 0, sx * 14), inflate=0.04)
    geo.cube(hood, atlas, (-2.6, 15.8, -1.6), (5.2, 1.8, 0.8), {"all": with_alpha(STORM_BLUE_D, 170)})  # sombra sob o capuz

    # manto em 3 camadas, cada uma dividida em 2 paineis (esquerda/direita) + 2
    # andares (superior/inferior) para oscilar com fase propria -- nao mais 1
    # placa unica por camada.
    cloak_bones = {}
    for li, (nm, fn, w, h, z0) in enumerate((
        ("cloakOuter", cloak_outer, 10, 16, 3.4),
        ("cloakMid", cloak_mid, 9, 14, 3.0),
        ("cloakInner", cloak_inner, 8, 13, 2.6),
    )):
        layer = geo.bone(nm, "body", pivot=(0, 16 - li, z0))
        half = w / 2
        flare = 6 + li * 5  # camadas mais externas/baixas abrem mais -- silhueta de sino, nao parede reta
        for side, sx in (("L", 1), ("R", -1)):
            panel_up = geo.bone(f"{nm}{side}Up", nm, pivot=(sx * half / 2, 9, z0), rotation=(0, 0, sx * flare * 0.4))
            geo.cube(panel_up, atlas, (0 if sx > 0 else -half, 1 + h * 0.45, z0), (half, h * 0.55, 1), {"all": fn})
            panel_lo = geo.bone(f"{nm}{side}Lo", f"{nm}{side}Up", pivot=(sx * half / 2, 1 + h * 0.45, z0), rotation=(0, 0, sx * flare))
            geo.cube(panel_lo, atlas, (0 if sx > 0 else -half, 1, z0), (half, h * 0.45, 1), {"all": fn})
        cloak_bones[nm] = layer

    def arm(side):
        sx = -1 if side == "right" else 1
        a = geo.bone(f"{side}Arm", "body", pivot=(sx * 4.2, 17, -0.5))
        geo.cube(a, atlas, (sx * 4.2 - (0 if sx > 0 else 3.2), 8.5, -2), (3.2, 9, 3.2), {"all": with_alpha(SKY_WHITE, 150)})
        fore = geo.bone(f"{side}Forearm", f"{side}Arm", pivot=(sx * 4.2, 8.5, -0.5))
        geo.cube(fore, atlas, (sx * 4.2 - (0 if sx > 0 else 2.6), 5, -1.8), (2.6, 4, 2.6), {"all": with_alpha(SKY_WHITE, 140)})
        hand = geo.bone(f"{side}Hand", f"{side}Forearm", pivot=(sx * 4.2, 5, -0.5))
        geo.cube(hand, atlas, (sx * 4.2 - (0 if sx > 0 else 2.2), 2.8, -1.6), (2.2, 2.6, 2.2), {"all": TRANSPARENT},
                 glow_faces={"all": lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 160)})
        for i, dx in enumerate((-0.6, 0, 0.6)):  # dedos/fiapos de nuvem na mao -- acendem ciano
            geo.cube(hand, atlas, (sx * 4.2 - (0 if sx > 0 else 2.2) + dx + 0.8, 1.6, -1), (0.5, 1.4, 0.5), {"all": TRANSPARENT},
                     glow_faces={"all": lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 120)})
        return a
    arm("right")
    arm("left")

    tatters = geo.bone("tatters", "body", pivot=(0, 7, 0))
    for i, dx in enumerate((-2.8, -1.4, 0, 1.4, 2.8)):
        geo.cube(tatters, atlas, (dx - 0.7, 2.5, -1), (1.4, 4.5, 1), {"all": ragged_bottom(cloud, 1.4, 4.5, 2)})
    for i, dx in enumerate((-3.4, -1.8, 1.8, 3.4)):  # 2a fileira de farrapos, mais curta e na frente
        geo.cube(tatters, atlas, (dx - 0.5, 4, -1.4), (1, 2.8, 0.8), {"all": ragged_bottom(cloud, 1, 2.8, 1.5)})

    wisps = geo.bone("wisps", "root", pivot=(0, 12, 0))
    for i in range(6):
        ang = i * 60
        rad = math.radians(ang)
        wx, wz = 5.4 * math.cos(rad), 5.4 * math.sin(rad)
        wy = 10 + (i % 3) * 1.5
        wisp = geo.bone(f"wisp{i}", "wisps", pivot=(wx, wy, wz))
        geo.cube(wisp, atlas, (wx - 0.4, wy - 1.2, wz - 0.4), (0.8, 2.4, 0.8), {"all": TRANSPARENT},
                 glow_faces={"all": lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 110)})

    belt = geo.bone("belt", "body", pivot=(0, 11, 0))
    geo.cube(belt, atlas, (-3.8, 10.6, -3), (7.6, 1.2, 6), {"all": with_alpha(STORM_BLUE_D, 150)}, inflate=0.03)
    geo.cube(body, atlas, (-1, 12.6, -3.1), (2, 2, 0.3), {"all": TRANSPARENT},
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 140)})  # runa peitoral

    idle = kf_clip({
        "root": {"position": ((0, 2.6, 0), 0.0)},
        "cloakOuter": {"rotation": ((10, 0, 0), 0.0)},
        "cloakMid": {"rotation": ((9, 0, 0), 0.08)},
        "cloakInner": {"rotation": ((12, 0, 0), 0.16)},
        "cloakOuterLUp": {"rotation": ((0, 0, 4), 0.1)}, "cloakOuterRUp": {"rotation": ((0, 0, -4), 0.18)},
        "cloakOuterLLo": {"rotation": ((0, 0, 6), 0.25)}, "cloakOuterRLo": {"rotation": ((0, 0, -6), 0.32)},
        "cloakMidLUp": {"rotation": ((0, 0, 5), 0.14)}, "cloakMidRUp": {"rotation": ((0, 0, -5), 0.2)},
        "hood": {"rotation": ((0, 16, 0), 0.0)},
        "wisps": {"rotation": ((0, 50, 0), 0.0)},
        "tatters": {"rotation": ((4, 0, 0), 0.3)},
    }, length=2.6, n=12)
    move = kf_clip({
        "body": {"position": ((0, 0, -3), 0.0)},
        "cloakOuter": {"rotation": ((16, 0, 0), 0.0)},
        "cloakMid": {"rotation": ((14, 0, 0), 0.1)},
    }, length=1.0, n=8)

    anims = {}
    anims["windup_reach"] = make_action_anim("espectro_vento", "windup_reach", {
        "rightArm": {"position": (0, 0, 0)}, "rightHand": {"position": (0, -6, 0)}}, 0.9, 0.0, 0.05,
        secondary={"rightForearm": ("rightArm", 0.1, 1.0)})
    anims["attack_reach"] = make_action_anim("espectro_vento", "attack_reach", {"rightHand": {"position": (0, -10, -2)}}, 0.1, 0.1, 0.1)
    anims["dissolve"] = make_action_anim("espectro_vento", "dissolve", {"body": {"position": (0, 2, 0)}}, 0.1, 0.2, 0.1)
    anims["reform"] = make_action_anim("espectro_vento", "reform", {"body": {"position": (0, 0, 0)}}, 0.05, 0.0, 0.3)
    anims["hit"] = make_action_anim("espectro_vento", "hit", {"body": {"rotation": (-6, 0, 0)}}, 0.08, 0.05, 0.12)
    anims["death"] = make_death_anim({"body": {"position": (0, 2, 0)}, "cloakOuter": {"rotation": (30, 0, 0)}}, 1.0)
    anims["idle"] = idle
    anims["move"] = move

    return emit("espectro_vento", geo, atlas, anims,
                ["idle", "move", "windup_reach", "attack_reach", "dissolve", "reform", "hit", "death"], "art_bestiario")


BUILDERS = [build_alcateia_sombra_v2, build_verme_dunas_v2, build_urso_musgo_v2, build_espectro_vento_v2]

if __name__ == "__main__":
    for fn in BUILDERS:
        fn()
