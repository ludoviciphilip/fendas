#!/usr/bin/env python3
"""build_bb_ventano.py -- ferramenta local (NAO roda no build.sh, NAO escreve
em addon/RP|BP) que reconstroi DO ZERO os 6 papeis dos Ventanos como
.bbmodel Blockbench, na barra de qualidade aprovada (capitao_bandido,
bandido_raso, rei_sitiado, zefira): 50-75 cubos, pescoco, rosto legivel de
frente, cabelo/penas com volume, camadas externas, prop de papel, atlas
quadrado hand-pixeled com glow+MER.

Reusa o toolkit de pintura/packer de art_npcs.py (Tex/cube/bone/
humanoid_core/_npc_depth_pass/painters) -- MESMA tecnica de pixel art (bandas
chapadas, nunca ruido aleatorio) -- e o conversor generico de
build_bb_npcs.py (Tex com UV por face -> .bbmodel bedrock).

Papel 1 (Mestre) e' TAMBEM o Oraculo Ventano do Santuario (pedido explicito:
jogador chamou a versao antiga de "feio e esquisito") -- redesenho dramatico:
capuz-penacho alto, olhos/venda brilhante com runas, manto longo em camadas,
cajado com cristal de vento, penas flutuantes.
"""
import importlib.util
import math
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ADDON_SCRIPTS = HERE.parent.parent / "addon" / "scripts"
sys.path.insert(0, str(ADDON_SCRIPTS))
sys.path.insert(0, str(HERE))


def _load(modname, filename):
    spec = importlib.util.spec_from_file_location(modname, ADDON_SCRIPTS / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


art_npcs = _load("art_npcs_bbven", "art_npcs.py")
import bbgen  # noqa: E402
import build_bb_npcs as bbn  # noqa: E402

Tex = art_npcs.Tex
cube = art_npcs.cube
bone = art_npcs.bone
humanoid_core = art_npcs.humanoid_core
_npc_depth_pass = art_npcs._npc_depth_pass
noisy = art_npcs.noisy
combine = art_npcs.combine
stripes = art_npcs.stripes
face_full = art_npcs.face_full
hair_overlay = art_npcs.hair_overlay
feather_rows = art_npcs.feather_rows
bracelet = art_npcs.bracelet
buckle = art_npcs.buckle
plate_seams = art_npcs.plate_seams
glowing_fill = art_npcs.glowing_fill
crystal_core = art_npcs.crystal_core
rune_marks = art_npcs.rune_marks
tattoo_lines = art_npcs.tattoo_lines
eyes_overlay = art_npcs.eyes_overlay
mouth_overlay = art_npcs.mouth_overlay
_darken = art_npcs._darken
_lighten = art_npcs._lighten

OUT_DIR = HERE / "npc"
TEX_DIR = HERE / "textures"
OUT_DIR.mkdir(parents=True, exist_ok=True)
TEX_DIR.mkdir(parents=True, exist_ok=True)


# ----------------------------------------------------------------------------
# helpers genericos de identidade Ventano (penas, flutuantes, pescoco)
# ----------------------------------------------------------------------------

def feather_fan(tex, base, n, spread_deg, length, width, c1, c2, tilt=-10, axis_z=2.2):
    """Leque de penas rigidas saindo de `base` (x,y,z), abrindo em leque no
    plano XZ (nunca uma unica pena fina -- leitura de leque real)."""
    cubes = []
    bx, by, bz = base
    for i in range(n):
        t = (i - (n - 1) / 2.0) / max(1, (n - 1) / 2.0)
        ang = t * spread_deg
        fx = bx - width / 2 + t * (axis_z * 1.4)
        col = c1 if i % 2 == 0 else c2
        c = cube(tex, (fx, by, bz), (width, length, 0.35), {"*": feather_rows(col, c2 if i % 2 == 0 else c1, rows=3)},
                  pivot=(fx + width / 2, by, bz), rotation=(tilt, 0, ang))
        cubes.append(c)
    return cubes


def floating_feathers(tex, n, radius, y0, y_step, c1, c2, scale=1.0):
    """Pequeno grupo de penas soltas rente ao manto/ombros (identidade
    Ventano: "penas caindo lentamente" / aeromante). Raio reduzido para ficar
    PROXIMO da silhueta (nunca ler como debris solto flutuando longe do
    corpo) -- posicoes deterministicas (trig), nao aleatorias."""
    cubes = []
    radius = min(radius, 4.2)
    for i in range(n):
        ang = 2 * math.pi * i / n
        fx = math.cos(ang) * radius
        fz = math.sin(ang) * radius * 0.6 - 1.0
        fy = y0 + (i % 3) * y_step
        w, h = 0.8 * scale, 2.1 * scale
        col = c1 if i % 2 == 0 else c2
        c = cube(tex, (fx - w / 2, fy, fz - w / 2), (w, h, 0.3), {"*": feather_rows(col, c2 if i % 2 == 0 else c1, rows=2)},
                  pivot=(fx, fy + h / 2, fz), rotation=(ang * 40, math.degrees(ang), 0))
        cubes.append(c)
    return cubes


def ventano_extra_depth(tex, bones, info, cloth, cloth_d, copper=(180, 112, 60)):
    """Camada extra de identidade comum aos 6 papeis Ventano (alem de
    _npc_depth_pass, que e' generica a toda raca): tufos de pena no ombro,
    punhos com pena curta, tornozeleiras de corda, pingente no peito."""
    feather1 = _lighten(cloth, 70)
    tuft_r = cube(tex, (-info["bw"] / 2 - 0.6, info["body_y1"] - 1.2, -0.6), (0.9, 2, 1.2),
                  {"*": feather_rows(feather1, cloth)})
    tuft_l = cube(tex, (info["bw"] / 2 - 0.3, info["body_y1"] - 1.2, -0.6), (0.9, 2, 1.2),
                  {"*": feather_rows(feather1, cloth)})
    bones.append(bone("shoulderTuftR", "rightArm", (0, 0, 0), cubes=[tuft_r]))
    bones.append(bone("shoulderTuftL", "leftArm", (0, 0, 0), cubes=[tuft_l]))
    wrist_r = cube(tex, (-info["bw"] / 2 - info["aw"] - 0.1, info["arm_y0"] - 0.6, -info["az"] / 2 - 0.1),
                   (info["aw"] + 0.2, 0.8, info["az"] + 0.2), {"*": feather_rows(cloth_d, feather1, rows=2)})
    wrist_l = cube(tex, (info["bw"] / 2 - 0.1, info["arm_y0"] - 0.6, -info["az"] / 2 - 0.1),
                   (info["aw"] + 0.2, 0.8, info["az"] + 0.2), {"*": feather_rows(cloth_d, feather1, rows=2)})
    bones.append(bone("wristFeatherR", "rightArm", (0, 0, 0), cubes=[wrist_r]))
    bones.append(bone("wristFeatherL", "leftArm", (0, 0, 0), cubes=[wrist_l]))
    wrap_r = cube(tex, (-info["lw"] - info["gap"] / 2, info["leg_y1"] * 0.78, -info["lz"] / 2 - 0.05),
                  (info["lw"], 0.5, info["lz"] + 0.1), {"*": noisy(copper, var=8, ao=False)})
    wrap_l = cube(tex, (info["gap"] / 2, info["leg_y1"] * 0.78, -info["lz"] / 2 - 0.05),
                  (info["lw"], 0.5, info["lz"] + 0.1), {"*": noisy(copper, var=8, ao=False)})
    bones.append(bone("ankleWrapR", "rightLeg", (0, 0, 0), cubes=[wrap_r]))
    bones.append(bone("ankleWrapL", "leftLeg", (0, 0, 0), cubes=[wrap_l]))
    pendant = cube(tex, (-0.6, info["body_y1"] - info["bh"] * 0.3, -info["bz"] / 2 - 0.25), (1.2, 1.4, 0.3),
                   {"*": glowing_fill(_lighten(copper, 40), var=4, ao=False)})
    bones.append(bone("chestPendant", "body", (0, 0, 0), cubes=[pendant]))
    beads_r = cube(tex, (-info["bw"] / 2 - 0.5, info["body_y1"] - 2.4, -0.4), (0.6, 0.6, 0.8),
                   {"*": noisy(copper, var=4, ao=False)})
    beads_l = cube(tex, (info["bw"] / 2 - 0.1, info["body_y1"] - 2.4, -0.4), (0.6, 0.6, 0.8),
                   {"*": noisy(copper, var=4, ao=False)})
    bones.append(bone("shoulderBeadR", "shoulderTuftR", (0, 0, 0), cubes=[beads_r]))
    bones.append(bone("shoulderBeadL", "shoulderTuftL", (0, 0, 0), cubes=[beads_l]))
    return bones


def count_cubes(bones):
    return sum(len(b.get("cubes", [])) for b in bones)


class _lowres:
    """Props longos e finos (cajados, lancas, ganchos) tem uma face
    north/south cujo ALTO = comprimento do cubo; com RES=4 isso cria shelves
    de ate' 160px soh pra um cabo de madeira, estourando o atlas quadrado.
    Reduz RES temporariamente pra esses cubos especificos (silhueta nao muda,
    so' a densidade de pixel-art do prop fica mais baixa -- aceitavel pra um
    cabo liso de madeira/metal sem padrao fino)."""

    def __init__(self, value=1):
        self.value = value
        self.old = None

    def __enter__(self):
        self.old = art_npcs.RES
        art_npcs.RES = self.value
        return self

    def __exit__(self, *a):
        art_npcs.RES = self.old


# ----------------------------------------------------------------------------
# nucleo comum (versao "boss quality"): maior, com NECK, rosto completo
# ----------------------------------------------------------------------------

def _ventano_core_v2(name, hd=(8.2, 8.2, 8.2), bd=(8.4, 12.5, 4.4), ad=(4.2, 12.5, 4.2), ld=(4.2, 12.5, 4.2),
                      skin=(190, 140, 95), hair_c=(72, 46, 30), cloth=(56, 104, 122), cloth_d=(36, 74, 92),
                      tattoo=(150, 210, 255), eyes=((80, 52, 32), (30, 20, 14)), neck=1.7):
    tex = Tex(f"npc_{name}bb", width=256)
    iris, pupil = eyes
    head_paints = {
        "north": combine(noisy(skin, var=8), hair_overlay(hair_c, top_frac=0.20, side_frac=0.10),
                 face_full(skin, iris=iris, pupil=pupil, brow=_darken(hair_c, 0.7), sclera=(248, 238, 220),
                           mouth=(150, 82, 68)), tattoo_lines(tattoo, glow_alpha=200, count=2)),
        "*": noisy(skin, var=8),
    }
    body_paints = {
        "north": combine(feather_rows(cloth, cloth_d, rows=5), stripes(cloth_d, period=6, strength=14)),
        "*": feather_rows(cloth, cloth_d, rows=5),
    }
    arm_paints = {"*": combine(noisy(cloth, var=8), bracelet((190, 120, 70)), tattoo_lines(tattoo, glow_alpha=180, count=1))}
    leg_paints = {"*": combine(noisy(cloth_d, var=10), stripes(_darken(cloth_d, 0.8), period=5))}
    neck_paints = {"*": noisy(skin, var=8)}
    bones, info = humanoid_core(
        tex, hd=hd, bd=bd, ad=ad, ld=ld, neck=neck,
        paints={"head": head_paints, "body": body_paints, "arm": arm_paints, "leg": leg_paints, "neck": neck_paints},
    )
    hair_top = cube(tex, (-hd[0] * 0.52, info["head_y1"] - 0.6, -hd[2] * 0.52), (hd[0] * 1.04, 1.8, hd[2] * 1.04),
                     {"*": noisy(hair_c, var=8)}, inflate=0.05)
    bones.append(bone("hairTop", "head", (0, 0, 0), cubes=[hair_top]))
    belt = cube(tex, (-bd[0] / 2 - 0.1, info["body_y0"] + bd[1] * 0.40, -bd[2] / 2 - 0.1), (bd[0] + 0.2, 1.3, bd[2] + 0.2),
                {"*": combine(noisy(hair_c, var=8), buckle((190, 120, 70), (225, 165, 110)))})
    bones.append(bone("belt", "body", (0, 0, 0), cubes=[belt]))
    rivet_a = cube(tex, (-bd[0] * 0.25, info["body_y0"] + bd[1] * 0.40 + 0.32, -bd[2] / 2 - 0.35), (0.7, 0.7, 0.3),
                   {"*": noisy((190, 120, 70), var=4, ao=False)})
    rivet_b = cube(tex, (bd[0] * 0.25 - 0.7, info["body_y0"] + bd[1] * 0.40 + 0.32, -bd[2] / 2 - 0.35), (0.7, 0.7, 0.3),
                   {"*": noisy((190, 120, 70), var=4, ao=False)})
    bones.append(bone("beltRivets", "belt", (0, 0, 0), cubes=[rivet_a, rivet_b]))
    bones = _npc_depth_pass(tex, bones, info, _lighten(cloth, 30), _darken(cloth, 0.6), pad_c=cloth_d, buckle_c=(190, 120, 70))
    bones = ventano_extra_depth(tex, bones, info, cloth, cloth_d)
    return tex, bones, info


def _square_pad(img, size=256):
    if img.size == (size, size):
        return img
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(img, (0, 0))
    return out


def _scale_bones_uv(bones, scale):
    """Escala TODAS as coordenadas de UV (x,y,w,h) dos cubos por `scale` --
    usado quando o canvas bruto do shelf-packer excede o atlas quadrado-alvo
    (128-256px) e precisamos reamostrar a textura inteira pra baixo mantendo
    a correspondencia geometria<->pixel."""
    for b in bones:
        for c in b.get("cubes", []):
            for face, rect in c["uv"].items():
                x, y = rect["uv"]
                w, h = rect["uv_size"]
                rect["uv"] = [x * scale, y * scale]
                rect["uv_size"] = [max(1, w * scale), max(1, h * scale)]


# ----------------------------------------------------------------------------
# PAPEL 0 -- Mercador "Aerin, Leitor de Correntes"
# ----------------------------------------------------------------------------

def build_ventano_r0():
    name = "ventano_r0"
    tex, bones, info = _ventano_core_v2(name)
    hair = (72, 46, 30)
    feather1 = (210, 205, 180)
    feather2 = (120, 165, 155)
    braid = cube(tex, (-1, info["head_y0"] - 5, 3), (2, 5, 2), {"*": combine(noisy(hair, var=8), stripes(hair, period=2))})
    bones.append(bone("braid", "head", (0, 0, 0), cubes=[braid]))
    fan = feather_fan(tex, (-1.6, info["head_y0"] - 9.5, 2.8), 4, 46, 4.2, 1.0, feather1, feather2)
    bones.append(bone("braidFan", "braid", (0, 0, 0), cubes=fan))
    mantle_a = cube(tex, (-4.8, info["body_y0"] + 2, 1.8), (9.6, 9.5, 0.6), {"*": feather_rows(feather1, feather2)})
    mantle_b = cube(tex, (-3.8, info["body_y0"], 2.3), (7.6, 7.5, 0.6), {"*": feather_rows(feather2, feather1)}, rotation=(10, 0, 0))
    mantle_c = cube(tex, (-2.8, info["body_y0"] - 2, 2.8), (5.6, 5, 0.6), {"*": feather_rows(feather1, feather2)}, rotation=(16, 0, 0))
    bones.append(bone("mantle", "body", (0, info["body_y1"], 1.8), cubes=[mantle_a, mantle_b, mantle_c]))
    tail = cube(tex, (-0.9, info["body_y0"] - 4.5, 2.6), (1.8, 3.5, 0.4), {"*": feather_rows((200, 90, 70), feather1)})
    bones.append(bone("tailTassel", "mantle", (0, 0, 0), cubes=[tail]))
    anklet_r = cube(tex, (-3.8, 2, -1.8), (3.6, 1, 3.6), {"*": bracelet((190, 120, 70))})
    anklet_l = cube(tex, (0.2, 2, -1.8), (3.6, 1, 3.6), {"*": bracelet((190, 120, 70))})
    bones.append(bone("ankletR", "rightLeg", (0, 0, 0), cubes=[anklet_r]))
    bones.append(bone("ankletL", "leftLeg", (0, 0, 0), cubes=[anklet_l]))
    floaters = floating_feathers(tex, 5, 7.5, 10, 4, feather1, feather2, scale=0.85)
    bones.append(bone("floatingFeathers", "root", (0, 0, 0), cubes=floaters))
    return tex, bones, info, name


# ----------------------------------------------------------------------------
# PAPEL 1 -- Mestre / ORACULO VENTANO "Ciro, o Vidente das Correntes"
# redesenho completo (era "feio e esquisito"): capuz-penacho alto, olhos
# vendados com runas brilhantes, manto longo em 3 camadas, cajado de cristal
# de vento, penas flutuando ao redor.
# ----------------------------------------------------------------------------

def build_ventano_r1():
    name = "ventano_r1"
    skin = (176, 130, 90)
    hair = (60, 40, 28)
    cloth = (64, 108, 128)
    cloth_d = (40, 76, 96)
    gold = (216, 196, 110)
    wind = (150, 230, 255)
    tex, bones, info = _ventano_core_v2(
        name, hd=(8.6, 8.6, 8.6), bd=(8.8, 14, 4.6), ad=(4.4, 14, 4.4), ld=(4.4, 13, 4.4),
        skin=skin, hair_c=hair, cloth=cloth, cloth_d=cloth_d, tattoo=wind, neck=1.9,
    )
    # venda ritual com runas brilhantes cobrindo os olhos (em vez de rosto comum)
    blindfold = cube(tex, (-4.0, info["head_y0"] + info["hh"] * 0.42, -info["hz"] / 2 - 0.25), (8.0, 1.1, 0.3),
                      {"*": combine(noisy((22, 24, 30), var=4, ao=False), rune_marks(wind, glow_alpha=220, count=3))})
    bones.append(bone("blindfold", "head", (0, 0, 0), cubes=[blindfold]))
    # capuz-penacho alto: base do capuz + leque de penas verticais crescentes,
    # bem mais alto que a cabeca (leitura imediata de "vidente do vento")
    hood_base = cube(tex, (-4.6, info["head_y1"] - 1.0, -4.6), (9.2, 2.6, 9.2), {"*": noisy(cloth_d, var=8)}, inflate=0.1)
    bones.append(bone("hoodBase", "head", (0, 0, 0), cubes=[hood_base]))
    crest = feather_fan(tex, (-3.2, info["head_y1"] + 1.0, -1.0), 5, 34, 9.0, 1.4, _lighten(cloth, 80), gold, tilt=-6, axis_z=1.0)
    bones.append(bone("oracleCrest", "hoodBase", (0, 0, 0), cubes=crest))
    # manto longo em 3 camadas (mais longo que os outros papeis -- "robe em
    # camadas" pedido na brief, chega quase ao chao)
    mantle_a = cube(tex, (-5.2, info["body_y0"] - 1, 1.8), (10.4, 13.5, 0.6), {"*": feather_rows(cloth, cloth_d, rows=6)})
    mantle_b = cube(tex, (-4.2, info["body_y0"] - 3, 2.3), (8.4, 11.5, 0.6), {"*": feather_rows(cloth_d, cloth, rows=6)}, rotation=(6, 0, 0))
    mantle_c = cube(tex, (-3.2, info["body_y0"] - 4.5, 2.8), (6.4, 10, 0.6), {"*": feather_rows(gold, cloth_d, rows=5)}, rotation=(10, 0, 0))
    bones.append(bone("oracleRobe", "body", (0, info["body_y1"], 1.8), cubes=[mantle_a, mantle_b, mantle_c]))
    # cajado com cristal de vento no topo
    with _lowres(1):
        pole = cube(tex, (-0.7, 0, -0.7), (1.4, 22, 1.4), {"*": noisy((90, 70, 50), var=10)})
        crystal = cube(tex, (-1.8, 20, -1.8), (3.6, 4.6, 3.6), {"*": crystal_core(glow_color=wind, glow_alpha=190, dark=(30, 40, 50))})
        wrap_a = cube(tex, (-1, 6, -1), (2, 0.7, 2), {"*": noisy(gold, var=6, ao=False)})
        wrap_b = cube(tex, (-1, 14, -1), (2, 0.7, 2), {"*": noisy(gold, var=6, ao=False)})
    bones.append(bone("oracleStaff", "rightArm", (info["bw"] / 2 + 1.4, info["arm_y0"] + 2, 0), cubes=[pole, crystal, wrap_a, wrap_b]))
    # penas flutuando ao redor do cajado e do oraculo (identidade do papel)
    floaters = floating_feathers(tex, 6, 7.5, 10, 3.2, _lighten(cloth, 80), gold, scale=0.85)
    bones.append(bone("floatingFeathers", "root", (0, 0, 0), cubes=floaters))
    staff_floaters = floating_feathers(tex, 3, 2.4, 20, 1.2, wind, gold, scale=0.5)
    bones.append(bone("staffFeathers", "oracleStaff", (0, 0, 0), cubes=staff_floaters))
    return tex, bones, info, name


# ----------------------------------------------------------------------------
# PAPEL 2 -- Missoes "Halina, Sineira"
# ----------------------------------------------------------------------------

def build_ventano_r2():
    name = "ventano_r2"
    copper = (180, 112, 60)
    patina = (92, 160, 136)
    tex, bones, info = _ventano_core_v2(name, cloth=(140, 120, 88), cloth_d=(96, 82, 60))
    kerchief = cube(tex, (-4.2, info["head_y1"] - 0.6, -4.2), (8.4, 2.2, 8.4), {"*": noisy((140, 120, 88), var=10)}, inflate=0.08)
    bones.append(bone("kerchief", "head", (0, 0, 0), cubes=[kerchief]))
    frame = cube(tex, (-5.2, info["body_y0"] + 2, 2), (10.4, 12.5, 2), {"*": combine(noisy(copper, var=10), stripes(patina, period=5))})
    bell = cube(tex, (-4.2, info["body_y0"] + 2.5, 2.4), (8.4, 10.5, 6.2), {"*": combine(noisy(copper, var=12), plate_seams(copper, cols=2, rows=2))})
    clapper = cube(tex, (-0.5, info["body_y0"] + 2.2, 2.4), (1, 2, 1), {"*": noisy(_darken(copper, 0.7), var=4, ao=False)})
    bones.append(bone("bigBell", "body", (0, info["body_y1"], 2), cubes=[frame, bell, clapper]))
    rivet_a = cube(tex, (-2, info["body_y0"] + 4, 1.6), (0.8, 0.8, 0.4), {"*": noisy(_lighten(copper, 30), var=4, ao=False)})
    rivet_b = cube(tex, (1.2, info["body_y0"] + 4, 1.6), (0.8, 0.8, 0.4), {"*": noisy(_lighten(copper, 30), var=4, ao=False)})
    bones.append(bone("bellRivets", "bigBell", (0, 0, 0), cubes=[rivet_a, rivet_b]))
    patina_drip = cube(tex, (-1, info["body_y0"] + 2.6, 1.8), (2, 0.9, 0.5), {"*": noisy(patina, var=6, ao=False)})
    bones.append(bone("patinaDrip", "bigBell", (0, 0, 0), cubes=[patina_drip]))
    hammer_h = cube(tex, (-0.5, 0, -0.5), (1, 6, 1), {"*": noisy((90, 70, 50))})
    hammer_head = cube(tex, (-1, 5.5, -1), (2, 1.6, 2), {"*": noisy(copper, var=8)})
    bones.append(bone("hammer", "rightArm", (0, info["arm_y0"] + 2, 0), cubes=[hammer_h, hammer_head]))
    chimes = []
    for i in range(3):
        c = cube(tex, (-2 + i * 2, info["body_y0"] - 1.5, 2.2), (0.6, 2, 0.6), {"*": noisy(_lighten(copper, 20), var=4, ao=False)})
        chimes.append(c)
    bones.append(bone("hangingChimes", "bigBell", (0, 0, 0), cubes=chimes))
    floaters = floating_feathers(tex, 4, 6.5, 9, 4, (210, 205, 180), (120, 165, 155), scale=0.7)
    bones.append(bone("floatingFeathers", "root", (0, 0, 0), cubes=floaters))
    return tex, bones, info, name


# ----------------------------------------------------------------------------
# PAPEL 3 -- Morador A "Soraya, Tecela de Penas"
# ----------------------------------------------------------------------------

def build_ventano_r3():
    name = "ventano_r3"
    feather1 = (210, 205, 180)
    feather2 = (120, 165, 155)
    tex, bones, info = _ventano_core_v2(name, skin=(200, 152, 104), cloth=(216, 208, 184), cloth_d=(170, 160, 136))
    hanging_a = cube(tex, (-4.4, info["body_y0"] - 2.2, -2), (0.6, 3.2, 1), {"*": feather_rows(feather1, feather2, rows=3)})
    hanging_b = cube(tex, (-2.6, info["body_y0"] - 2.2, -2), (0.6, 3.2, 1), {"*": feather_rows(feather2, feather1, rows=3)})
    hanging_c = cube(tex, (3.8, info["body_y0"] - 2.2, -2), (0.6, 3.2, 1), {"*": feather_rows(feather1, feather2, rows=3)})
    hanging_d = cube(tex, (1.2, info["body_y0"] - 2.2, -2), (0.6, 3.2, 1), {"*": feather_rows(feather2, feather1, rows=3)})
    bones.append(bone("hangingFeathers", "body", (0, 0, 0), cubes=[hanging_a, hanging_b, hanging_c, hanging_d]))
    cuff_r = cube(tex, (-info["bw"] / 2 - info["aw"] - 0.1, info["arm_y0"] + info["ah"] * 0.65, -info["az"] / 2 - 0.1),
                  (info["aw"] + 0.2, 1.5, info["az"] + 0.2), {"*": feather_rows(feather1, feather2, rows=2)})
    cuff_l = cube(tex, (info["bw"] / 2 - 0.1, info["arm_y0"] + info["ah"] * 0.65, -info["az"] / 2 - 0.1),
                  (info["aw"] + 0.2, 1.5, info["az"] + 0.2), {"*": feather_rows(feather2, feather1, rows=2)})
    bones.append(bone("cuffFeatherR", "rightArm", (0, 0, 0), cubes=[cuff_r]))
    bones.append(bone("cuffFeatherL", "leftArm", (0, 0, 0), cubes=[cuff_l]))
    with _lowres(1):
        spindle = cube(tex, (-0.6, 0, -0.6), (1.2, 10, 1.2), {"*": noisy((150, 120, 80), var=8)})
        spool = cube(tex, (-1.4, 6, -1.4), (2.8, 3, 2.8), {"*": feather_rows(feather1, feather2, rows=3)})
    bones.append(bone("spindle", "leftArm", (0, info["arm_y0"] + 1, 0), cubes=[spindle, spool]))
    tie_bead = cube(tex, (-0.4, info["body_y0"] - 2.4, -2.4), (0.8, 0.8, 0.4), {"*": noisy((190, 120, 70), var=4, ao=False)})
    bones.append(bone("featherTieBead", "hangingFeathers", (0, 0, 0), cubes=[tie_bead]))
    basket = cube(tex, (-info["bw"] / 2 - 1.6, info["body_y0"], -1.5), (1.6, 2.4, 3), {"*": noisy((150, 120, 80), var=10)})
    basket_feathers = feather_fan(tex, (-info["bw"] / 2 - 1.6, info["body_y0"] + 2.4, 0), 4, 50, 2.6, 0.7, feather1, feather2)
    bones.append(bone("featherBasket", "body", (0, 0, 0), cubes=[basket] + basket_feathers))
    floaters = floating_feathers(tex, 4, 6, 9, 3.5, feather1, feather2, scale=0.7)
    bones.append(bone("floatingFeathers", "root", (0, 0, 0), cubes=floaters))
    return tex, bones, info, name


# ----------------------------------------------------------------------------
# PAPEL 4 -- Morador B "Zaqueu, Guardiao de Ponte"
# ----------------------------------------------------------------------------

def build_ventano_r4():
    name = "ventano_r4"
    tex, bones, info = _ventano_core_v2(
        name, hd=(8.6, 8.6, 8.6), bd=(8.8, 12.8, 4.6), ad=(4.4, 12.8, 4.4), ld=(4.4, 12.3, 4.4),
        skin=(168, 120, 80), cloth=(42, 52, 62), cloth_d=(28, 36, 44),
    )
    with _lowres(1):
        hook_pole = cube(tex, (-0.8, 0, -0.8), (1.6, 22, 1.6), {"*": noisy((90, 70, 50), var=10)})
        hook = cube(tex, (-2.2, 20, -0.8), (3.0, 3.2, 1.6), {"*": noisy((150, 150, 155), var=8, ao=False)}, rotation=(0, 0, -30))
    bones.append(bone("hookStaff", "rightArm", (info["bw"] / 2 + 1.6, info["arm_y0"] + 2, 0), cubes=[hook_pole, hook]))
    wrap_a = cube(tex, (-1, 6, -1), (2, 0.7, 2), {"*": noisy((70, 55, 38), var=6, ao=False)})
    wrap_b = cube(tex, (-1, 13, -1), (2, 0.7, 2), {"*": noisy((70, 55, 38), var=6, ao=False)})
    wrap_c = cube(tex, (-1, 17, -1), (2, 0.7, 2), {"*": noisy((70, 55, 38), var=6, ao=False)})
    bones.append(bone("poleWraps", "hookStaff", (0, 0, 0), cubes=[wrap_a, wrap_b, wrap_c]))
    pouch = cube(tex, (-info["bw"] / 2 - 0.3, info["body_y0"] + 1, -1), (1.4, 2.0, 1.5), {"*": noisy((60, 48, 38), var=8)})
    pouch_flap = cube(tex, (-info["bw"] / 2 - 0.4, info["body_y0"] + 2.6, -1.1), (1.6, 0.4, 1.7), {"*": noisy((48, 38, 30), var=6, ao=False)})
    bones.append(bone("beltPouch", "body", (0, 0, 0), cubes=[pouch, pouch_flap]))
    chain_links = []
    for i in range(4):
        c = cube(tex, (-info["bw"] / 2 - 1.8, info["body_y1"] - 1 - i * 1.4, -0.6), (1.2, 1.1, 1.2),
                 {"*": noisy((130, 130, 135), var=10, ao=False)})
        chain_links.append(c)
    bones.append(bone("shoulderChain", "body", (0, 0, 0), cubes=chain_links))
    shoulder_pad = cube(tex, (-info["bw"] / 2 - 0.5, info["body_y1"] - 1.6, -info["bz"] / 2 - 0.2), (1.2, 1.6, info["bz"] + 0.4),
                         {"*": noisy((60, 68, 76), var=8, ao=False)})
    bones.append(bone("shoulderPad", "body", (0, 0, 0), cubes=[shoulder_pad]))
    floaters = floating_feathers(tex, 3, 6, 9, 4, (150, 155, 160), (90, 95, 100), scale=0.7)
    bones.append(bone("floatingFeathers", "root", (0, 0, 0), cubes=floaters))
    return tex, bones, info, name


# ----------------------------------------------------------------------------
# PAPEL 5 -- Guarda "Isaura, Vigia do Alto"
# ----------------------------------------------------------------------------

def build_ventano_r5():
    name = "ventano_r5"
    copper = (180, 112, 60)
    feather1 = (210, 205, 180)
    feather2 = (120, 165, 155)
    tex, bones, info = _ventano_core_v2(
        name, hd=(8.6, 8.6, 8.6), bd=(8.6, 14.8, 5.0), ad=(4.3, 14.8, 4.3), ld=(4.3, 14.6, 4.3),
    )
    helm = cube(tex, (-4.5, info["head_y1"] - 1.1, -4.5), (9.0, 1.5, 9.0), {"*": noisy(copper, var=8, ao=False)})
    crest = cube(tex, (-0.6, info["head_y1"] + 0.4, -2.2), (1.2, 3.2, 4.4), {"*": feather_rows(feather1, feather2, rows=4)})
    bones.append(bone("helmCrest", "head", (0, 0, 0), cubes=[helm, crest]))
    plate = cube(tex, (-5.1, info["body_y0"] + 2, -info["bz"] / 2 - 0.1), (10.2, 10.5, 1), {"*": combine(noisy(copper, var=10), plate_seams(copper, cols=2, rows=2))})
    bones.append(bone("copperPlate", "body", (0, 0, 0), cubes=[plate]))
    mantle_a = cube(tex, (-5.8, info["body_y0"] + 2, 1.8), (11.6, 10.5, 0.6), {"*": feather_rows(feather1, feather2)})
    mantle_b = cube(tex, (-4.6, info["body_y0"], 2.3), (9.2, 8.5, 0.6), {"*": feather_rows(feather2, feather1)}, rotation=(10, 0, 0))
    bones.append(bone("mantle", "body", (0, info["body_y1"], 1.8), cubes=[mantle_a, mantle_b]))
    bracelet_r = cube(tex, (-info["bw"] / 2 - info["aw"] - 0.2, info["arm_y0"] + info["ah"] * 0.55, -info["az"] / 2), (0.6, 1.3, info["az"]), {"*": bracelet(copper)})
    bracelet_l = cube(tex, (info["bw"] / 2 - 0.4, info["arm_y0"] + info["ah"] * 0.55, -info["az"] / 2), (0.6, 1.3, info["az"]), {"*": bracelet(copper)})
    bones.append(bone("braceletR", "rightArm", (0, 0, 0), cubes=[bracelet_r]))
    bones.append(bone("braceletL", "leftArm", (0, 0, 0), cubes=[bracelet_l]))
    with _lowres(1):
        spear = cube(tex, (-1, 0, -1), (2, 26, 2), {"*": noisy((90, 70, 50), var=10)})
        spear_tip = cube(tex, (-1.5, 24, -1.5), (3, 4.5, 3), {"*": noisy((210, 206, 196), var=6, ao=False)})
        base_feather = cube(tex, (-2.9, 0, -0.7), (0.9, 4.2, 1.3), {"*": feather_rows((232, 228, 220), feather1)})
    bones.append(bone("spear", "rightArm", (info["bw"] / 2 + 1.6, info["arm_y0"], 0), cubes=[spear, spear_tip, base_feather]))
    plate_rivet_a = cube(tex, (-3, info["body_y0"] + 4, -info["bz"] / 2 - 0.3), (0.6, 0.6, 0.3), {"*": noisy(_lighten(copper, 30), var=4, ao=False)})
    plate_rivet_b = cube(tex, (2.4, info["body_y0"] + 4, -info["bz"] / 2 - 0.3), (0.6, 0.6, 0.3), {"*": noisy(_lighten(copper, 30), var=4, ao=False)})
    bones.append(bone("plateRivets", "copperPlate", (0, 0, 0), cubes=[plate_rivet_a, plate_rivet_b]))
    greaves_r = cube(tex, (-info["lw"] - info["gap"] / 2 - 0.1, 0.3, -info["lz"] / 2 - 0.1), (info["lw"] + 0.2, 2.5, info["lz"] + 0.2), {"*": noisy(copper, var=6, ao=False)})
    greaves_l = cube(tex, (info["gap"] / 2 - 0.1, 0.3, -info["lz"] / 2 - 0.1), (info["lw"] + 0.2, 2.5, info["lz"] + 0.2), {"*": noisy(copper, var=6, ao=False)})
    bones.append(bone("greavesR", "rightLeg", (0, 0, 0), cubes=[greaves_r]))
    bones.append(bone("greavesL", "leftLeg", (0, 0, 0), cubes=[greaves_l]))
    floaters = floating_feathers(tex, 4, 7, 10, 4, feather1, feather2, scale=0.8)
    bones.append(bone("floatingFeathers", "root", (0, 0, 0), cubes=floaters))
    return tex, bones, info, name


BUILDERS = [build_ventano_r0, build_ventano_r1, build_ventano_r2, build_ventano_r3, build_ventano_r4, build_ventano_r5]


def build_one(build_fn):
    tex, bones, info, name = build_fn()
    arr = tex.render()
    color_img = Image.fromarray(arr, "RGBA")
    glow_img = Image.fromarray(tex.last_glow, "RGBA")
    tw_raw, th_raw = color_img.size
    target = 256
    raw_max = max(tw_raw, th_raw)
    if raw_max > target:
        scale = target / raw_max
        new_w, new_h = max(1, round(tw_raw * scale)), max(1, round(th_raw * scale))
        color_img = color_img.resize((new_w, new_h), Image.BOX)
        glow_img = glow_img.resize((new_w, new_h), Image.NEAREST)
        _scale_bones_uv(bones, scale)
        size = target
    else:
        size = 128
        for step in (128, 192, 256):
            if raw_max <= step:
                size = step
                break
    color_img = _square_pad(color_img, size)
    glow_img = _square_pad(glow_img, size)
    mer_img = bbgen.mer_from_glow(glow_img, size, size)
    geo_ident = f"geometry.fendas.npc_{name}"
    model_name = f"npc_{name}"
    bbmodel = bbn.npc_bones_to_bbmodel(bones, size, size, color_img, glow_img, mer_img, model_name, geo_ident)
    bbgen.save_bbmodel(OUT_DIR / f"{model_name}.bbmodel", bbmodel)
    bbgen.save_textures(TEX_DIR, model_name, color_img, glow_img, mer_img)
    bbgen.write_manifest(
        OUT_DIR / f"{model_name}.json",
        entity=model_name, geometry_identifier=geo_ident, animations=[],
        color=f"npc/{name}", glow=f"npc/{name}_glow", mer=f"npc/{name}_mer",
        generator="art_npcs",
    )
    cubes = count_cubes(bones)
    return name, cubes, (size, size)


def main():
    names = sys.argv[1:] or None
    for fn in BUILDERS:
        name_probe = fn.__name__.replace("build_", "")
        if names and name_probe not in names:
            continue
        name, cubes, size = build_one(fn)
        print(f"{name}: {cubes} cubos, textura {size[0]}x{size[1]}")


if __name__ == "__main__":
    main()
