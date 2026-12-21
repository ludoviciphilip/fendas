#!/usr/bin/env python3
"""build_bb_arq_v2.py -- REBUILD FROM SCRATCH (v2) dos 4 modelos fracos do
1o pass do Arquipelago Comuns (ver art/blockbench/README.md, sheet
previews/arquipelago_comuns_compare_sheet.png): atirador_quartzo (lia como
"humanoide branco liso"), sentinela_marmore/escavador_automato (liam como
"golem retangular"), guardia_favo (ok mas chapada). Nao roda no build.sh,
nao escreve em addon/RP|BP -- so' em art/blockbench/ (SOBRESCREVE os 4
.bbmodel/.json existentes, que o pipeline hibrido tornou donos do asset).

Alvo (brief do jogador): 50-90 cubos, silhueta com cubos rotacionados/
afunilados/assimetricos (nao caixas retas), atlas quadrado 128-256px pintado
a mao (veios de marmore, friso dourado, facetas de cristal), glow+MER,
animacoes com easing + movimento secundario, MESMOS nomes/duracoes de
animacao de acao que addon/scripts/art_bestiario.py ja define (contrato com
enemies.ts) -- so' idle/move mudam de forma (ficam mais ricos).
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bbgen  # noqa: E402
import build_bb_arquipelago_comuns as bb1  # noqa: E402 -- reusa helpers/paleta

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
two_eyes_glow = art_enemies.two_eyes_glow
glow_box = art_enemies.glow_box
overlay = art_enemies.overlay
build_biped_leg = art_mobs.build_biped_leg
arm_bone = art_enemies.arm_bone
TRANSPARENT = art_enemies.TRANSPARENT
OUTLINE = art_mobs.OUTLINE

STONE, STONE_D = art_mobs.STONE, art_mobs.STONE_D
GOLD, GOLD_D = bb1.GOLD, bb1.GOLD_D
QUARTZ, QUARTZ_D = bb1.QUARTZ, bb1.QUARTZ_D
CYAN_GLOW = art_mobs.CYAN_GLOW
AMBER, AMBER_D = bb1.AMBER, bb1.AMBER_D
CRYSTAL_V, CRYSTAL_V_D = bb1.CRYSTAL_V, bb1.CRYSTAL_V_D
COPPER_OX = bb1.COPPER_OX

compound_eyes = bb1.compound_eyes
crystal_facet = bb1.crystal_facet
kf_clip = bb1.kf_clip
std_wu_atk_rec = bb1.std_wu_atk_rec

OUT = Path(__file__).resolve().parent
TEX_OUT = OUT / "textures"


def emit(model_name, geo, atlas, anims, manifest_anims, extra_detail_note=""):
    """Como bb1.emit, mas forca o atlas final a ser QUADRADO (brief: atlas
    quadrado 128-256px) -- o shelf-packer so' cresce em altura quando uma
    linha estoura a largura `start`, entao modelos com poucos cubos finos
    saiam como tiras finas (ex. 254x18); aqui paddeamos pra max(tw,th)
    (sem mexer nas UVs absolutas ja gravadas) e atualizamos resolution/
    uv_width/uv_height pro novo tamanho quadrado."""
    from PIL import Image
    color_img, tw, th, glow_img = atlas.finish()
    mer_img = bbgen.mer_from_glow(glow_img, tw, th)
    side = max(16, min(256, max(tw, th)))
    side = max(128, side)  # piso 128px pedido no brief

    def square(img, mode="RGBA", fill=(0, 0, 0, 0)):
        canvas = Image.new(mode, (side, side), fill)
        canvas.paste(img, (0, 0))
        return canvas
    color_sq = square(color_img)
    glow_sq = square(glow_img)
    mer_sq = square(mer_img, mode="RGB", fill=(0, 0, 170))
    bbmodel = bbgen.geo_to_bbmodel(geo, side, side, color_sq, glow_sq, mer_sq, model_name, anims)
    bbgen.save_bbmodel(OUT / f"{model_name}.bbmodel", bbmodel)
    bbgen.save_textures(TEX_OUT, model_name, color_sq, glow_sq, mer_sq)
    bbgen.write_manifest(OUT / f"{model_name}.json", model_name, geo.ident, manifest_anims,
                          model_name, f"{model_name}_glow", f"{model_name}_mer", generator="art_bestiario")
    print(f"{model_name}: {geo.cube_count} cubos, {side}x{side} (packed {tw}x{th}){extra_detail_note}")
    return geo.cube_count


def tapered_col(geo, atlas, bone, x0, y0, z0, w0, h0, d0, w1, d1, segs, fn, twist=0, inflate=0.0):
    """Coluna afunilada: N segmentos empilhados, largura/profundidade
    interpolando w0xd0 -> w1xd1, cada segmento levemente rotacionado em Y
    (`twist` acumulado) -- quebra a leitura de "bloco reto" num tronco/perna/
    torre sem precisar de geometria nao-cubica."""
    seg_h = h0 / segs
    cubes = []
    for i in range(segs):
        t = i / max(1, segs - 1)
        w = w0 + (w1 - w0) * t
        d = d0 + (d1 - d0) * t
        y = y0 + i * seg_h
        ang = twist * (i - (segs - 1) / 2)
        c = geo.cube(bone, atlas, (x0 - w / 2 + (w0 - w) / 2, y, z0 - d / 2 + (d0 - d) / 2), (w, seg_h + 0.02, d),
                     {"all": fn}, rotation=(0, ang, 0), inflate=inflate)
        cubes.append(c)
    return cubes


# =============================================================================
# 1) ATIRADOR DE QUARTZO v2 -- construto facetado, arco-braco, visor, nucleo
# =============================================================================
def build_atirador_quartzo_v2():
    rng = random.Random(70051)
    geo = Geo("geometry.fendas.atirador_quartzo", 4, 5, (0, 1.8, 0))
    atlas = Atlas(with_glow=True, start=128)
    quartz = outlined(speckle(rng, QUARTZ, STONE, 0.1, 0.05), OUTLINE, 1, "t")
    quartz_dark = speckle(rng, shade(QUARTZ, 0.78), STONE_D, 0.12, 0.05)
    facet_glow = lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 110 if (x + y) % 3 else 190)

    root = geo.bone("root", pivot=(0, 0, 0))

    # torso afunilado (ombros largos -> cintura estreita), 3 segmentos tapered
    body = geo.bone("body", "root", pivot=(0, 9, 0))
    tapered_col(geo, atlas, body, 0, 8, -1, 6.6, 11, 4.6, 4.2, 3.2, 3, quartz, twist=4)
    # placa peitoral facetada rotacionada (quebra retangulo frontal)
    geo.cube(body, atlas, (-2.4, 13.5, -3.1), (4.8, 3.6, 0.6), {"all": quartz_dark}, rotation=(6, 0, -3))
    # nucleo do peito -- cristal pulsante central
    core = geo.bone("core", "body", pivot=(0, 14, -2.6))
    geo.cube(core, atlas, (-1, 13, -3.3), (2, 2.2, 0.8), {"all": TRANSPARENT}, rotation=(0, 0, 18),
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 220)})
    geo.cube(core, atlas, (-0.5, 13.5, -3.6), (1, 1.2, 0.4), {"all": TRANSPARENT},
             glow_faces={"all": lambda x, y, w_, h_: with_alpha((255, 255, 255, 255), 230)})
    # ombreiras de quartzo tortas -- facetas rotacionadas em Z, assimetricas (direita maior: braco-arco)
    geo.cube(body, atlas, (-5.4, 15.5, -2.6), (3.0, 2.4, 5.2), {"all": quartz}, rotation=(0, 0, -16), inflate=0.05)
    geo.cube(body, atlas, (2.4, 15.2, -2.8), (3.6, 2.8, 5.6), {"all": quartz}, rotation=(0, 0, 18), inflate=0.08)
    # lascas de cristal saindo da cintura (rotacionadas em angulos nao-retos)
    for i, (dx, dz, ang) in enumerate(((-3.0, -1, -28), (3.0, -0.6, 32), (-1.6, 2.6, 160), (1.8, 2.4, -150))):
        geo.cube(body, atlas, (dx - 0.4, 10.5 + i * 0.4, dz - 0.3), (0.8, 2.6 + i * 0.5, 0.6), {"all": TRANSPARENT},
                 rotation=(14, ang, 0), inflate=0.02, glow_faces={"all": facet_glow})
    # capa curta facetada nas costas (2 placas em angulos diferentes)
    geo.cube(body, atlas, (-2.6, 10, 2.0), (5.2, 4.5, 0.7), {"all": quartz_dark}, rotation=(-8, 0, 0))
    geo.cube(body, atlas, (-2.0, 9.5, 2.6), (4.0, 3.5, 0.6), {"all": quartz_dark}, rotation=(-16, 0, 0))

    # cabeca facetada (rotacionada 45 no eixo Z num canto -- gema lapidada, nao caixa)
    neck = geo.bone("neck", "body", pivot=(0, 18.2, -0.5))
    geo.cube(neck, atlas, (-1, 17.6, -1.4), (2, 1.6, 1.8), {"all": quartz_dark})
    head = geo.bone("head", "neck", pivot=(0, 22, -1))
    visor = overlay(solid(rng, QUARTZ, 0.04),
                     lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 215) if (abs(x / max(1, w_ - 1) - 0.5) < 0.16 and abs(y / max(1, h_ - 1) - 0.44) < 0.1) else None)
    geo.cube(head, atlas, (-2.6, 19.5, -3.3), (5.2, 5.6, 5.2), {"north": visor, "all": quartz},
             glow_faces={"north": glow_box(CYAN_GLOW, cx=0.5, cy=0.44, rw=0.16, rh=0.1), "all": TRANSPARENT})
    # faceta diagonal cortando um canto da cabeca (quebra caixa)
    geo.cube(head, atlas, (1.6, 22.5, -3.6), (1.8, 2.0, 1.8), {"all": quartz_dark}, rotation=(20, 30, 20))
    for ang, sx in ((-24, -1), (26, 1)):
        spike = geo.bone(f"headSpike{sx}", "head", pivot=(0, 25.2, -2), rotation=(-22, ang, 6 * sx))
        geo.cube(spike, atlas, (-0.4, 25.2, -2.6), (0.8, 3.0, 0.8), {"all": TRANSPARENT}, inflate=0.02,
                 glow_faces={"all": facet_glow})
    geo.cube(head, atlas, (-1.8, 25.0, -3.8), (3.6, 0.7, 0.7), {"all": solid(rng, GOLD, 0.06)})  # diadema
    for dz, ang in ((-3.9, -2), (-3.9, 2)):  # friso lateral da cabeca (2 cubos finos, quebra caixa lisa)
        geo.cube(head, atlas, (-3.3 if ang < 0 else 2.7, 19.5, dz), (0.6, 5.0, 0.6), {"all": quartz}, rotation=(0, ang, 0), inflate=0.02)
    for i, (dy, dz, ang) in enumerate(((16.5, -2.6, -20), (11.5, -2.4, 18))):  # cristais extras no peito
        geo.cube(body, atlas, (-0.4, dy, dz), (0.8, 1.8, 0.5), {"all": TRANSPARENT}, inflate=0.03,
                 rotation=(10, 0, ang), glow_faces={"all": facet_glow})
    for i in range(2):  # fivelas pequenas no cinto da cintura (detalhe)
        geo.cube(body, atlas, (-0.7 + i * 1.4, 10.6, -2.9), (0.5, 0.5, 0.3), {"all": solid(rng, GOLD, 0.06)})
    geo.cube(body, atlas, (-4.6, 14.0, -1.0), (0.9, 3.4, 2.2), {"all": quartz_dark}, rotation=(0, 20, -8))  # lasca lateral esquerda saliente
    geo.cube(body, atlas, (3.7, 14.4, -1.2), (0.9, 3.0, 2.2), {"all": quartz_dark}, rotation=(0, -24, 10))  # lasca lateral direita
    for i, ang in enumerate((-40, -10, 20, 50)):  # coroa de lascas menores atras da cabeca (silhueta quebrada vista de tras)
        shard = geo.bone(f"backShard{i}", "head", pivot=(0, 23, 2.6), rotation=(20, ang, 0))
        geo.cube(shard, atlas, (-0.3, 23, 2.6), (0.6, 2.2, 0.6), {"all": TRANSPARENT}, inflate=0.02,
                 glow_faces={"all": facet_glow})

    # braco esquerdo normal (segura o punho/corda), afunilado leve
    tapered_col(geo, atlas, geo.bone("leftArm", "body", pivot=(4.2, 17.5, 0)), 4.2, 8.5, 0, 2.2, 8.5, 2.2, 1.6, 1.6, 2, quartz, twist=-3)
    lhand = geo.bone("leftHand", "leftArm", pivot=(4.2, 9.0, 0))
    geo.cube(lhand, atlas, (3.2, 7.2, -1), (2, 2, 2), {"all": quartz_dark}, rotation=(0, 0, 10))

    # braco direito = ARCO de cristal (o braco É o arco: 5 segmentos curvos articulados)
    bow = geo.bone("rightArm", "body", pivot=(-4.2, 18, 0))
    bow_fn = outlined(quartz, CYAN_GLOW, 1, "l")
    bow_angles = (-34, -14, 0, 16, 36)
    for i, ang in enumerate(bow_angles):
        dy = -1.6 * i
        seg = geo.bone(f"bowSeg{i}", "rightArm", pivot=(-4.2, 18 + dy, 0), rotation=(0, 0, ang))
        geo.cube(seg, atlas, (-5.3, 18 + dy - 2.2, -0.9), (2.0, 4.4, 1.8), {"all": bow_fn}, rotation=(0, 0, 0))
    geo.cube(bow, atlas, (-5.0, 10.5, -0.6), (1.6, 1.6, 1.2), {"all": TRANSPARENT}, inflate=0.03,
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 230)})  # ponto de tensao do arco (brilha ao carregar)

    # aljava com lascas (nas costas, presa num angulo)
    quiver = geo.bone("quiver", "body", pivot=(2.2, 15.5, 2.4), rotation=(14, 0, 12))
    geo.cube(quiver, atlas, (0.8, 10.5, 1.8), (2.6, 5.4, 2.0), {"all": solid(rng, shade(STONE, 0.68), 0.05)})
    for i in range(3):
        geo.cube(quiver, atlas, (1.1 + i * 0.75, 15.4, 2.1), (0.5, 2.8 + i * 0.4, 0.5), {"all": TRANSPARENT},
                 rotation=(0, 0, -10 + i * 10), inflate=0.02, glow_faces={"all": facet_glow})

    # pernas: afuniladas, pe assimetrico (ligeiramente girado, "pisa torto")
    rleg = geo.bone("rightLeg", "body", pivot=(-1.9, 8, 0))
    tapered_col(geo, atlas, rleg, -1.9, 2.5, 0, 2.3, 5.5, 2.3, 1.7, 1.6, 2, quartz)
    geo.cube(rleg, atlas, (-3.0, 0.8, -2.0), (2.4, 1.6, 3.4), {"all": quartz_dark}, rotation=(0, 8, 0))
    lleg = geo.bone("leftLeg", "body", pivot=(1.9, 8, 0))
    tapered_col(geo, atlas, lleg, 1.9, 2.5, 0, 2.3, 5.5, 2.3, 1.7, 1.6, 2, quartz)
    geo.cube(lleg, atlas, (0.6, 0.8, -2.0), (2.4, 1.6, 3.4), {"all": quartz_dark}, rotation=(0, -10, 0))

    print("atirador_quartzo v2 cubos:", geo.cube_count)

    idle = kf_clip({
        "root": {"position": ((0, 1.1, 0), 0.0)},
        "core": {"rotation": ((0, 20, 0), 0.0)},
        "quiver": {"rotation": ((2, 0, 0), 0.25)},
        "headSpike-1": {"rotation": ((0, 0, 4), 0.1)}, "headSpike1": {"rotation": ((0, 0, -4), 0.15)},
    }, length=2.4, n=8)
    move = kf_clip({
        "body": {"rotation": ((7, 0, 0), 0.0)},
        "leftArm": {"rotation": ((10, 0, 0), 0.0)},
        "quiver": {"rotation": ((5, 0, 0), 0.2)},
    }, length=0.8, n=6)
    anims = {}
    anims["windup_charge"] = make_action_anim("atirador_quartzo", "windup_charge",
        {"rightArm": {"rotation": (0, 0, -16)}, "bowSeg2": {"rotation": (0, 0, -10)}}, 0.8, 0.0, 0.05)
    anims["attack_shoot"] = make_action_anim("atirador_quartzo", "attack_shoot",
        {"rightArm": {"rotation": (0, 0, 20)}, "bowSeg2": {"rotation": (0, 0, 14)}}, 0.05, 0.05, 0.1)
    anims["recovery_reload"] = make_action_anim("atirador_quartzo", "recovery_reload", {"body": {"rotation": (-4, 0, 0)}}, 0.05, 0.0, 0.6)
    anims["hit"] = make_action_anim("atirador_quartzo", "hit", {"body": {"rotation": (-8, 0, 0)}}, 0.08, 0.05, 0.1)
    anims["death"] = make_death_anim({"body": {"rotation": (0, 0, 90)}}, 0.7)
    anims["idle"] = idle
    anims["move"] = move
    return emit("atirador_quartzo", geo, atlas, anims,
                ["idle", "move", "windup_charge", "attack_shoot", "recovery_reload", "hit", "death"],
                " [v2 rebuild]")


# =============================================================================
# 2) SENTINELA DE MARMORE v2 -- estatua de templo, afunilada, escudo+lanca
# =============================================================================
def build_sentinela_marmore_v2():
    rng = random.Random(70052)
    geo = Geo("geometry.fendas.sentinela_marmore", 5, 5, (0, 2.0, 0))
    atlas = Atlas(with_glow=True, start=128)
    marble = outlined(speckle(rng, STONE, STONE_D, 0.09, 0.05), OUTLINE, 1, "t")
    crack = overlay(marble, lambda x, y, w_, h_: shade(GOLD, 0.92) if (x * 7 + y * 5) % 13 == 0 else None)
    gold_trim = speckle(rng, GOLD, GOLD_D, 0.1, 0.05)

    root = geo.bone("root", pivot=(0, 0, 0))
    # base/pedestal -- cantos quebrados assimetricos (1 pilar faltando/caido)
    pedestal = geo.bone("pedestal", "root", pivot=(0, 1, 0))
    geo.cube(pedestal, atlas, (-4.6, 0, -4.6), (9.2, 1.8, 9.2), {"all": solid(rng, STONE_D, 0.05)})
    for sx, sz, ang, h in ((-1, -1, -4, 3.2), (1, -1, 3, 3.6), (-1, 1, 5, 2.4), (1, 1, -6, 3.4)):
        geo.cube(pedestal, atlas, (sx * 4.6 - (1.1 if sx > 0 else 0), 0, sz * 4.6 - (1.1 if sz > 0 else 0)),
                 (1.1, h, 1.1), {"all": gold_trim}, rotation=(ang * 0.6, 0, ang), inflate=0.02)

    # torso: 3 segmentos afunilados (ombros largos -> cintura), levemente rotacionados -- nao e caixa reta
    body = geo.bone("body", "pedestal", pivot=(0, 11, 0))
    tapered_col(geo, atlas, body, 0, 2, 0, 13.0, 16, 11.0, 10.0, 8.6, 4, crack, twist=2.2)
    geo.cube(body, atlas, (-6.8, 2.2, -5.7), (13.6, 2.2, 11.4), {"all": gold_trim}, inflate=0.05)  # cinto dourado
    geo.cube(body, atlas, (-6.7, 17, -5.8), (13.4, 1, 11.6), {"all": gold_trim})  # gola

    # cabeca sem pescoco fundida ao tronco (read "bloco") mas com elmo angular assimetrico
    geo.cube(body, atlas, (-3.6, 15.3, -5.4), (7.2, 4.4, 5.4), {"all": solid(rng, STONE, 0.05)},
             glow_faces={"north": two_eyes_glow(GOLD, gap=0.27, eye_w=0.13, eye_h=0.16, eye_y=0.62), "all": TRANSPARENT})
    geo.cube(body, atlas, (-3.9, 18.4, -5.7), (8.0, 1.6, 6.0), {"all": gold_trim}, inflate=0.04)
    geo.cube(body, atlas, (2.0, 18.6, -5.9), (2.4, 2.6, 2.4), {"all": gold_trim}, rotation=(0, 0, 18))  # crista d-lado unica (assimetria)
    geo.cube(body, atlas, (-4.1, 16.8, -5.9), (2.6, 2.0, 1.0), {"all": solid(rng, STONE, 0.04)}, rotation=(0, -12, 0))  # lasca de elmo quebrado

    # ombreira esquerda maior (assimetria pedida no spec), ambas rotacionadas pra fora
    geo.cube(body, atlas, (-8.2, 14.6, -6.2), (6.6, 5.4, 6.6), {"all": solid(rng, STONE, 0.05)}, rotation=(0, 0, -14), inflate=0.03)
    geo.cube(body, atlas, (-8.5, 18.6, -6.5), (7.2, 1.4, 7.2), {"all": gold_trim}, rotation=(0, 0, -14), inflate=0.05)
    geo.cube(body, atlas, (2.0, 15.0, -5.6), (5.6, 4.6, 5.6), {"all": solid(rng, STONE, 0.05)}, rotation=(0, 0, 10), inflate=0.02)

    def arm(side, big):
        sx = -1 if side == "right" else 1
        sz_u = (6.6, 10, 6.6) if big else (5.4, 9, 5.4)
        sz_f = (6.0, 9, 6.0) if big else (5.0, 8, 5.0)
        a = geo.bone(f"{side}Arm", "body", pivot=(sx * 9.4, 17, 0))
        geo.cube(a, atlas, (sx * 9.4 - (0 if sx > 0 else sz_u[0]), 17 - sz_u[1], -sz_u[2] / 2), sz_u,
                 {"all": marble}, rotation=(0, 0, 4 * sx))
        geo.cube(a, atlas, (sx * 9.4 - (0 if sx > 0 else sz_f[0]), 17 - sz_u[1] - sz_f[1], -sz_f[2] / 2), sz_f,
                 {"all": marble}, rotation=(0, 0, -3 * sx))
        fw = sz_f[0] + 1.0
        geo.cube(a, atlas, (sx * 9.4 - (0 if sx > 0 else fw), 17 - sz_u[1] - sz_f[1] - 3, -fw / 2), (fw, 3, fw),
                 {"all": solid(rng, STONE_D, 0.05)})
        geo.cube(a, atlas, (sx * 9.4 - (0 if sx > 0 else fw + 0.4), 17 - 4, -fw / 2 - 0.4), (fw + 0.8, 1.4, fw + 0.8), {"all": gold_trim})
        return a
    rarm = arm("right", False)
    larm = arm("left", True)

    # escudo octogonal (8 placas finas em leque, nao um quadrado liso) no braco esquerdo
    shield = geo.bone("shield", "leftArm", pivot=(9.4, 10, -4))
    for i in range(6):
        ang = -60 + i * 24
        geo.cube(shield, atlas, (8.0, 6, -5.5), (2.8, 7, 0.5), {"all": crack}, rotation=(0, ang, 0), inflate=0.02)
    geo.cube(shield, atlas, (7.9, 9.0, -6.0), (2.4, 1.6, 0.4), {"all": TRANSPARENT},
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(GOLD, 200)})  # emblema central brilhante

    # lanca (em vez de so braco vazio) -- cabo tapered + ponta facetada
    spear = geo.bone("spear", "rightArm", pivot=(-9.4, 6, 2.6), rotation=(8, 0, -4))
    tapered_col(geo, atlas, spear, -9.4, -14, 2.6, 1.8, 20, 1.8, 1.0, 1.0, 4, solid(rng, shade(STONE_D, 0.7), 0.05))
    geo.cube(spear, atlas, (-10.2, 5.4, 1.8), (1.6, 3.4, 1.6), {"all": TRANSPARENT}, rotation=(0, 0, 20), inflate=0.04,
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(GOLD, 220)})

    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-3.3, 2, 0), (3.6, 7, 3.6), (3.0, 7, 3.0), (4.6, 2, 6.2),
                     marble, marble, solid(rng, STONE_D, 0.05), None, 0)
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (3.3, 2, 0), (3.6, 7, 3.6), (3.0, 7, 3.0), (4.6, 2, 6.2),
                     marble, marble, solid(rng, STONE_D, 0.05), None, 0)
    geo.cube(body, atlas, (-3.9, 2.4, -2.5), (2.6, 1.0, 2.6), {"all": gold_trim})
    geo.cube(body, atlas, (1.3, 2.4, -2.5), (2.6, 1.0, 2.6), {"all": gold_trim})

    # cristais fendidos nas costas -- rotacionados em angulos variados (organico)
    for i, (dx, ang_y, ang_z, h) in enumerate(((-3.4, -8, -14, 4.5), (-0.6, 4, 4, 6.0), (2.2, -4, 18, 5.0), (4.4, 10, 26, 3.5))):
        geo.cube(body, atlas, (dx - 0.5, 12, 5.0), (1.0, h, 0.6), {"all": TRANSPARENT}, inflate=0.03,
                 glow_faces={"all": lambda x, y, w_, h_: with_alpha(GOLD, 100)}, rotation=(14, ang_y, ang_z))

    print("sentinela_marmore v2 cubos:", geo.cube_count)

    idle = kf_clip({"body": {"rotation": ((2, 0, 0), 0.0)}, "shield": {"rotation": ((0, 2, 0), 0.2)}}, length=2.8, n=6)
    move = kf_clip({"body": {"rotation": ((5, 0, 0), 0.0)}, "spear": {"rotation": ((3, 0, 0), 0.2)}}, length=1.1, n=6)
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
                ["idle", "move", "windup", "attack", "recovery", "hit", "death"], " [v2 rebuild]")


# =============================================================================
# 3) ESCAVADOR AUTOMATO v2 -- maquina de mineracao: broca, pistoes, lanterna
# =============================================================================
def build_escavador_automato_v2():
    rng = random.Random(70053)
    geo = Geo("geometry.fendas.escavador_automato", 5, 6, (0, 2.3, 0))
    atlas = Atlas(with_glow=True, start=128)
    marble = outlined(speckle(rng, STONE, STONE_D, 0.09, 0.05), OUTLINE, 1, "t")
    copper = speckle(rng, COPPER_OX, shade(COPPER_OX, 0.78), 0.14, 0.06)
    rust = speckle(rng, shade(COPPER_OX, 0.65), shade(COPPER_OX, 0.4), 0.18, 0.06)
    rivet = solid(rng, shade(GOLD_D, 0.8), 0.05)

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 13, 0))
    # torso afunilado em 3 segmentos (base larga -> peito estreito), leve twist (maquina torta)
    tapered_col(geo, atlas, body, 0, 2, -1, 13.0, 17, 11.0, 10.0, 8.0, 3, marble, twist=2.5)
    geo.cube(body, atlas, (-1.4, 13, -6.4), (2.8, 3.0, 0.5), {"all": TRANSPARENT},
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(GOLD, 210)})  # valvula peitoral

    # ombreira de cobre oxidado assimetrica (so direita, rotacionada "soldada torta")
    geo.cube(body, atlas, (3.0, 15.2, -6.2), (6.8, 6.0, 6.4), {"all": copper}, rotation=(0, 0, -10), inflate=0.12)
    geo.cube(body, atlas, (3.4, 18.4, -6.0), (6.0, 1.2, 5.8), {"all": rust}, rotation=(0, 0, -10))
    for i in range(3):
        geo.cube(body, atlas, (3.6 + i * 1.8, 16.4, -6.6), (0.6, 0.6, 0.4), {"all": rivet}, rotation=(0, 0, -10))
    geo.cube(body, atlas, (-7.3, 15.0, -6.3), (3.6, 5.6, 6.6), {"all": copper}, rotation=(0, 0, 8), inflate=0.06)

    # cabeca lanterna: separada do torso, gaiola de metal com nucleo dourado brilhante, inclinada
    neck = geo.bone("neck", "body", pivot=(0, 19.3, -1))
    geo.cube(neck, atlas, (-1.2, 18.6, -1.9), (2.4, 1.3, 1.8), {"all": rust})
    head = geo.bone("head", "neck", pivot=(0, 22.5, -1.3), rotation=(6, -4, 0))
    geo.cube(head, atlas, (-2.2, 20.5, -3.0), (4.4, 4.4, 3.4), {"all": copper}, inflate=0.0)
    geo.cube(head, atlas, (-1.4, 21.3, -3.5), (2.8, 2.8, 0.6), {"all": TRANSPARENT},
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(GOLD, 230)})  # lanterna (face)
    for i, ang in enumerate((0, 90, 180, 270)):  # gaiola -- 4 barras finas giradas ao redor da lanterna
        geo.cube(head, atlas, (-0.3, 20.3, -3.6), (0.6, 4.8, 0.6), {"all": rust}, rotation=(0, ang, 0))

    # bracos robustos levemente cada um com angulo diferente (nao-paralelos: maquina velha, juntas gastas)
    rarm = geo.bone("rightArm", "body", pivot=(-8.7, 18, 0))
    geo.cube(rarm, atlas, (-8.7 - 7.2, 18 - 10, -3.6), (7.2, 10, 7.2), {"all": marble}, rotation=(0, 0, -6))
    rfore = geo.bone("rightFore", "rightArm", pivot=(-8.7, 8, 0), rotation=(-8, 0, 0))
    geo.cube(rfore, atlas, (-8.7 - 6.2, 3, -3.1), (6.2, 5, 6.2), {"all": marble})
    larm = geo.bone("leftArm", "body", pivot=(8.7, 18, 0))
    geo.cube(larm, atlas, (8.7, 18 - 10, -3.6), (7.2, 10, 7.2), {"all": marble}, rotation=(0, 0, 5))
    lfore = geo.bone("leftFore", "leftArm", pivot=(8.7, 8, 0), rotation=(4, 0, 0))
    geo.cube(lfore, atlas, (8.7, 8 - 9, -3.1), (6.2, 9, 6.2), {"all": marble})

    # broca/picareta no braco direito -- presa junto ao punho (y~3, altura do
    # quadril), apontando pra FRENTE/baixo num angulo -- v1 e v2-rev1 deixavam
    # a broca/antebraco descerem ate' a altura do pe, lendo como espinho
    # flutuante desconectado do braco atras das pernas. Ponta afunilada em
    # espiral (6 segmentos decrescentes rotacionados).
    weapon = geo.bone("weapon", "rightFore", pivot=(-8.7, 3, 0), rotation=(55, 0, 0))
    drill_cubes = tapered_col(geo, atlas, weapon, -8.7, -3, 0, 2.8, 6.5, 2.8, 0.4, 0.4, 5,
                               solid(rng, shade(COPPER_OX, 0.6), 0.05), twist=22)
    geo.cube(weapon, atlas, (-10.2, 2.0, -1.4), (3.0, 2.6, 3.0), {"all": copper}, inflate=0.05)
    for i in range(4):  # flanges radiais da broca (nao e cone liso)
        ang = i * 90 + 20
        rad = math.radians(ang)
        tx = -8.7 + 1.8 * math.cos(rad)
        tz = 1.6 * math.sin(rad)
        geo.cube(weapon, atlas, (tx - 0.3, 1.6, tz - 0.3), (0.6, 1.6, 0.6), {"all": solid(rng, STONE, 0.04)}, rotation=(0, ang, 10))
    geo.cube(weapon, atlas, (-12.3, 1.9, -0.6), (5.2, 3.2, 1.2), {"all": TRANSPARENT},
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(GOLD, 220)})

    # pistoes visiveis nos ombros (2 cilindros curtos = cubos finos empilhados em angulo, "bombeiam")
    for sx, arm_name in ((-1, "rightArm"), (1, "leftArm")):
        pist = geo.bone(f"piston{sx}", "body", pivot=(sx * 6.0, 16.5, -5.6), rotation=(30, 0, 0))
        geo.cube(pist, atlas, (sx * 6.0 - 0.9, 14.5, -6.6), (1.8, 4.0, 1.8), {"all": rust}, inflate=0.02)
        geo.cube(pist, atlas, (sx * 6.0 - 0.6, 17.8, -6.3), (1.2, 1.6, 1.2), {"all": copper})

    # pernas tapered com pistao no joelho + marmore/trilho no pe
    for side, sx in (("right", -1), ("left", 1)):
        leg = geo.bone(f"{side}Leg", "body", pivot=(sx * 3.7, 2, 0))
        tapered_col(geo, atlas, leg, sx * 3.7, 2, 0, 4.4, 8, 4.4, 3.4, 3.4, 2, marble)
        geo.cube(leg, atlas, (sx * 3.7 - 1.0, 9.0, -2.4), (2.0, 1.6, 2.0), {"all": rust}, rotation=(16, 0, 0))  # pistao do joelho
        geo.cube(leg, atlas, (sx * 3.7 - 2.5, 0.4, -3.5), (5.0, 2.0, 7.0), {"all": rust})  # pe/trilho
        geo.cube(leg, atlas, (sx * 3.7 - 2.7, 0.0, -3.7), (5.4, 0.5, 7.4), {"all": solid(rng, shade(COPPER_OX, 0.45), 0.08)})

    geo.cube(body, atlas, (-5.9, 5.3, -2.3), (4.8, 1.4, 4.6), {"all": copper}, inflate=0.04)
    geo.cube(body, atlas, (1.1, 5.3, -2.3), (4.8, 1.4, 4.6), {"all": copper}, inflate=0.04)
    # duto de exaustao nas costas (3 segmentos tapered)
    pipe = geo.bone("pipe", "body", pivot=(-2, 19, 6), rotation=(0, 0, -20))
    tapered_col(geo, atlas, pipe, -2, 15.5, 6, 3.0, 7, 3.0, 1.6, 1.6, 3, copper, twist=-10)
    geo.cube(pipe, atlas, (-2.9, 21.5, 5.4), (1.8, 2.2, 1.8), {"all": TRANSPARENT},
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(GOLD, 160)})

    print("escavador_automato v2 cubos:", geo.cube_count)

    idle = kf_clip({
        "body": {"rotation": ((2, 0, 0), 0.0)},
        "weapon": {"rotation": ((3, 0, 0), 0.2)},
        "piston-1": {"position": ((0, 0.4, 0), 0.0)}, "piston1": {"position": ((0, 0.4, 0), 0.3)},
        "pipe": {"rotation": ((2, 0, 0), 0.1)},
    }, length=2.6, n=8)
    move = kf_clip({"body": {"rotation": ((6, 0, 0), 0.0)}, "weapon": {"rotation": ((4, 0, 0), 0.2)}}, length=1.0, n=6)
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
                ["idle", "move", "windup", "attack", "recovery", "windup_charge", "attack_charge", "hit", "death"],
                " [v2 rebuild]")


# =============================================================================
# 4) GUARDIA DO FAVO v2 -- bee-knight: olhos compostos, armadura ambar/cristal,
#    asas translucidas, lanca-ferrao
# =============================================================================
def build_guardia_favo_v2():
    rng = random.Random(70054)
    geo = Geo("geometry.fendas.guardia_favo", 5, 5, (0, 2.0, 0))
    atlas = Atlas(with_glow=True, start=128)
    carapace = outlined(speckle(rng, AMBER_D, shade(AMBER_D, 0.7), 0.1, 0.05), OUTLINE, 1, "t")
    plate = outlined(speckle(rng, shade(AMBER, 0.85), AMBER_D, 0.13, 0.06), OUTLINE, 1, "tb")
    plate_d = speckle(rng, AMBER_D, shade(AMBER_D, 0.55), 0.15, 0.06)
    membrane = lambda x, y, w_, h_: with_alpha(CRYSTAL_V, 70 if (x + y) % 4 else 40)

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 13, 0))
    # torso segmentado tórax/abdômen levemente desalinhados (organico, nao caixa unica)
    tapered_col(geo, atlas, body, 0, 8, -1, 7.0, 7, 5.6, 8.0, 5.8, 2, carapace, twist=3)
    geo.cube(body, atlas, (-4.0, 14.0, -3.0), (8.0, 5.2, 6.0), {"all": plate}, rotation=(0, 0, -3), inflate=0.14)
    geo.cube(body, atlas, (-3.5, 8.2, -2.7), (7.0, 2.6, 5.4), {"all": plate_d}, rotation=(0, 0, 2))
    geo.cube(body, atlas, (-1.1, 15.4, -3.4), (2.2, 2.2, 0.4), {"all": TRANSPARENT},
             glow_faces={"all": crystal_facet(AMBER, AMBER_D, 160)})

    head = geo.bone("head", "body", pivot=(0, 19.2, -1))
    geo.cube(head, atlas, (-2.9, 18, -3.4), (5.8, 5.8, 5.8), {"all": carapace}, rotation=(0, 0, -2),
             glow_faces={"north": compound_eyes(CRYSTAL_V, gap=0.27, eye_w=0.22, eye_h=0.26, eye_y=0.42), "all": TRANSPARENT})
    geo.cube(head, atlas, (-3.0, 18.4, -3.8), (6.0, 1.5, 0.6), {"all": plate_d})
    geo.cube(head, atlas, (-1.5, 17.9, -4.1), (3.0, 1.3, 0.9), {"all": plate_d}, inflate=0.02)
    ant_r = geo.bone("antennaR", "head", pivot=(1.4, 23.6, -2.9), rotation=(-30, 0, 10))
    geo.cube(ant_r, atlas, (0.95, 23.6, -3.4), (0.6, 4.2, 0.6), {"all": solid(rng, AMBER_D, 0.05)}, rotation=(0, 0, 0))
    # antena esquerda QUEBRADA em angulo (assimetria pedida no spec)
    ant_l = geo.bone("antennaL", "head", pivot=(-1.4, 23.6, -2.9), rotation=(-14, 0, -8))
    geo.cube(ant_l, atlas, (-1.55, 23.6, -3.3), (0.6, 1.5, 0.6), {"all": solid(rng, shade(AMBER_D, 0.6), 0.05)})
    ant_l2 = geo.bone("antennaL2", "antennaL", pivot=(-1.4, 25.0, -3.0), rotation=(40, 0, 25))
    geo.cube(ant_l2, atlas, (-1.5, 25.0, -3.2), (0.5, 0.9, 0.5), {"all": solid(rng, shade(AMBER_D, 0.5), 0.05)})

    # asas translucidas (2 camadas, rotacionadas em angulos diferentes -- nao retangulos chapados)
    for i, (sxm, sym) in enumerate(((-1, 1), (1, 1))):
        wing = geo.bone(f"decoWing{i}", "body", pivot=(sxm * 3.2, 17.5, 3.0), rotation=(4, 0, sxm * 16))
        geo.cube(wing, atlas, (sxm * 3.2 - (5.2 if sxm > 0 else 0), 15.0, 3.0), (5.2, 4.2, 0.4), {"all": membrane},
                 rotation=(0, sxm * -10, 0))
        geo.cube(wing, atlas, (sxm * 3.2 - (3.4 if sxm > 0 else 0), 16.0, 4.0), (3.4, 2.6, 0.4), {"all": membrane},
                 rotation=(0, sxm * 14, 6))

    def glove_arm(side):
        sx = -1 if side == "right" else 1
        a = geo.bone(f"{side}Arm", "body", pivot=(sx * 5.2, 17, 0))
        geo.cube(a, atlas, (sx * 5.2 - (0 if sx > 0 else 3.2), 17 - 7, -3.2), (3.2, 7, 6.4), {"all": carapace}, rotation=(0, 0, 6 * sx))
        fore = geo.bone(f"{side}Fore", f"{side}Arm", pivot=(sx * 5.2, 10, 0), rotation=(0, 0, -4 * sx))
        geo.cube(fore, atlas, (sx * 5.2 - (0 if sx > 0 else 3.6), 10 - 5.2, -3.4), (3.6, 5.2, 3.6), {"all": plate}, inflate=0.03)
        gx0 = sx * 5.2 - (3.6 if sx > 0 else 0)
        glove = geo.bone(f"{side}Glove", f"{side}Fore", pivot=(sx * 5.2, 4.8, 0))
        geo.cube(glove, atlas, (gx0 - 0.3, 0.0, -3.8), (4.2, 5.0, 4.2), {"all": plate_d}, inflate=0.06, rotation=(0, 0, 8 * sx))
        geo.cube(glove, atlas, (gx0 + 0.8, 1.3, -3.2), (2.4, 2.8, 0.4), {"all": TRANSPARENT},
                 glow_faces={"all": crystal_facet(CRYSTAL_V, AMBER_D, 220)})
        return a
    glove_arm("right")
    glove_arm("left")

    # lanca-ferrao nas costas, tapered, ponta facetada girada
    lance = geo.bone("lanceSheath", "body", pivot=(0, 19, 3.6), rotation=(18, 0, 10))
    tapered_col(geo, atlas, lance, 0, 7, 3.6, 1.4, 17, 1.4, 0.6, 0.6, 3, speckle(rng, shade(AMBER_D, 0.65), shade(AMBER_D, 0.45), 0.15, 0.05))
    geo.cube(lance, atlas, (-1.1, 14.0, 2.9), (2.2, 2.2, 2.2), {"all": plate}, rotation=(0, 0, 12))
    geo.cube(lance, atlas, (-0.9, 23.6, 2.9), (1.8, 4.2, 1.8), {"all": TRANSPARENT}, rotation=(0, 0, -10), inflate=0.05,
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(CRYSTAL_V, 200 if y < 2 else 100)})

    for side, sx in (("right", -1), ("left", 1)):
        leg = geo.bone(f"{side}Leg", "body", pivot=(sx * 2.1, 8, 0))
        tapered_col(geo, atlas, leg, sx * 2.1, 2.5, 0, 2.6, 5.5, 2.6, 2.0, 2.0, 2, carapace, twist=4 * sx)
        knee = geo.bone(f"{side}Knee", f"{side}Leg", pivot=(sx * 2.1, 3.3, -1.0), rotation=(18, 0, 0))
        geo.cube(knee, atlas, (sx * 2.1 - 1.2, 0.5, -2.4), (2.4, 2.8, 2.4), {"all": plate})
        for i in range(2):
            geo.cube(knee, atlas, (sx * 2.1 - 1.3 + i * 1.6, 0.0, -3.6), (0.9, 0.8, 0.9), {"all": solid(rng, GOLD_D, 0.1)})

    # mandibulas fechadas (ameaca contida) + rebites de carapaca extras (detalhe pequeno)
    mand_l = geo.bone("mandL", "head", pivot=(-1.3, 18.6, -3.3), rotation=(0, -16, 0))
    geo.cube(mand_l, atlas, (-1.9, 18.2, -4.1), (0.8, 0.7, 1.1), {"all": solid(rng, shade(AMBER_D, 0.55), 0.04)})
    mand_r = geo.bone("mandR", "head", pivot=(1.3, 18.6, -3.3), rotation=(0, 16, 0))
    geo.cube(mand_r, atlas, (1.1, 18.2, -4.1), (0.8, 0.7, 1.1), {"all": solid(rng, shade(AMBER_D, 0.55), 0.04)})
    for i, (dx, dz, ang) in enumerate(((-3.3, -1.0, -10), (3.3, -1.0, 10), (-2.6, 2.4, 20), (2.6, 2.4, -20))):
        geo.cube(body, atlas, (dx - 0.4, 12.5, dz), (0.8, 0.8, 0.5), {"all": solid(rng, shade(GOLD_D, 0.85), 0.08)}, rotation=(0, 0, ang))
    geo.cube(body, atlas, (-4.4, 11.0, -1.0), (0.9, 3.0, 2.2), {"all": plate_d}, rotation=(0, 18, -6))  # placa lateral saliente esquerda
    geo.cube(body, atlas, (3.5, 11.4, -1.2), (0.9, 2.6, 2.2), {"all": plate_d}, rotation=(0, -22, 8))   # placa lateral saliente direita
    for i, ang in enumerate((-30, 0, 30)):  # franjas de favo cristalizado atras do torso (silhueta vista de tras)
        frill = geo.bone(f"honeyFrill{i}", "body", pivot=(0, 19, 3.2), rotation=(10, ang, 0))
        geo.cube(frill, atlas, (-0.4, 19, 3.2), (0.8, 2.4, 0.5), {"all": plate_d}, inflate=0.01)
    geo.cube(body, atlas, (-4.2, 8.6, -2.9), (8.4, 1.0, 5.8), {"all": solid(rng, GOLD_D, 0.1)}, inflate=0.01)  # cinto de favo na cintura

    print("guardia_favo v2 cubos:", geo.cube_count)

    idle = kf_clip({
        "root": {"position": ((0, 0.6, 0), 0.0)},
        "decoWing0": {"rotation": ((0, 0, 6), 0.0)}, "decoWing1": {"rotation": ((0, 0, -6), 0.0)},
        "antennaR": {"rotation": ((4, 0, 0), 0.2)}, "antennaL": {"rotation": ((4, 0, 0), 0.3)},
        "antennaL2": {"rotation": ((6, 0, 0), 0.4)},
        "lanceSheath": {"rotation": ((2, 0, 0), 0.15)},
    }, length=2.4, n=8)
    move = kf_clip({"body": {"rotation": ((6, 0, 0), 0.0)}, "decoWing0": {"rotation": ((0, 0, 10), 0.1)}, "decoWing1": {"rotation": ((0, 0, -10), 0.1)}}, length=1.0, n=6)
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
                ["idle", "move", "windup", "attack", "recovery", "windup_charge", "attack_charge", "hit", "death"],
                " [v2 rebuild]")


BUILDERS = [build_atirador_quartzo_v2, build_sentinela_marmore_v2, build_escavador_automato_v2, build_guardia_favo_v2]

if __name__ == "__main__":
    for fn in BUILDERS:
        fn()
