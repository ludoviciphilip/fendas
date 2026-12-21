#!/usr/bin/env python3
"""build_bb_herdeiro_v2.py -- ferramenta local (NAO roda no build.sh, NAO
escreve em addon/RP|BP) que reconstroi do ZERO os 6 .bbmodel de papel do
Herdeiro (art/blockbench/npc/npc_herdeiro_r0..r5) na qualidade aprovada
("insanamente bons": capitao_bandido/bandido_raso/rei_sitiado), substituindo
a conversao fraca anterior (30-43 cubos, atlas em tira 256x482 nao quadrado).

Reusa deliberadamente os pintores/geometria-helpers ja existentes em
addon/scripts/art_npcs.py (Tex-API por FACE, cube()/bone()/humanoid_core/
_npc_depth_pass/face_full/hair_overlay/etc.) em vez de reimplementar o
pacote de pintura -- so' adiciona uma classe de empacotamento de atlas NOVA
(SquareTex) que empacota pra um atlas QUADRADO de verdade (o Tex original
empacota so' por largura fixa 256 e deixa a altura crescer livre, por isso
herdeiro_r0 saia 256x482) e muita geometria/props novos por papel pra chegar
em 50-75 cubos com leitura de rosto, pescoco, cabelo volumetrico, camadas de
roupa e props unicos por papel.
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


def _load(modname, filename):
    spec = importlib.util.spec_from_file_location(modname, ADDON_SCRIPTS / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


art_npcs = _load("art_npcs_bbherdeiro2", "art_npcs.py")

cube = art_npcs.cube
bone = art_npcs.bone
humanoid_core = art_npcs.humanoid_core
_npc_depth_pass = art_npcs._npc_depth_pass
_herdeiro_core = art_npcs._herdeiro_core
noisy = art_npcs.noisy
combine = art_npcs.combine
stitches = art_npcs.stitches
buckle = art_npcs.buckle
lantern_glow = art_npcs.lantern_glow
bracelet = art_npcs.bracelet
plate_seams = art_npcs.plate_seams
rune_marks = art_npcs.rune_marks
blush = art_npcs.blush
freckles = art_npcs.freckles
hair_overlay = art_npcs.hair_overlay
sleeve_cuff = art_npcs.sleeve_cuff
trouser_boot = art_npcs.trouser_boot
face_full = art_npcs.face_full
_darken = art_npcs._darken
_lighten = art_npcs._lighten

OUT_DIR = HERE / "npc"
TEX_DIR = HERE / "textures"
PREV_DIR = HERE / "previews"
OUT_DIR.mkdir(parents=True, exist_ok=True)
TEX_DIR.mkdir(parents=True, exist_ok=True)
PREV_DIR.mkdir(parents=True, exist_ok=True)


# ----------------------------------------------------------------------------
# SquareTex: mesma API de art_npcs.Tex (face(w,h,paint) -> {"uv":[x,y],
# "uv_size":[w,h]}), mas adia o posicionamento pra DEPOIS de toda a geometria
# estar definida e empacota num atlas QUADRADO de verdade (shelf-packer
# ordenado por altura decrescente, tentando larguras crescentes ate a altura
# de conteudo caber dentro da largura escolhida).
# ----------------------------------------------------------------------------
class SquareTex:
    def __init__(self, name):
        self.name = name
        self.cells = []  # [w, h, paint, rect] -- rect e mutado in-place no pack()
        self.rng = art_npcs.rng_of(name)
        self.last_glow = None
        self.size = None

    def face(self, w, h, paint):
        w = max(1, int(round(w)))
        h = max(1, int(round(h)))
        rect = {"uv": [0, 0], "uv_size": [w, h]}
        self.cells.append([w, h, paint, rect])
        return rect

    def _try(self, items, width):
        shelves = []  # [y, h, x_cursor]
        y = 0
        placements = []
        for w, h, _paint, rect in items:
            if w > width:
                return False, None
            placed = False
            for s in shelves:
                if s[1] >= h and s[2] + w <= width:
                    placements.append((rect, s[2], s[0]))
                    s[2] += w
                    placed = True
                    break
            if not placed:
                if y + h > width:
                    return False, None
                shelves.append([y, h, w])
                placements.append((rect, 0, y))
                y += h
        for rect, x, yy in placements:
            rect["uv"][0] = x
            rect["uv"][1] = yy
        return True, y

    def _pack(self):
        items = sorted(self.cells, key=lambda c: -c[1])
        total_area = sum(w * h for w, h, _, _ in items)
        side = max(128, int(math.ceil(math.sqrt(total_area * 1.3))))
        side = ((side + 7) // 8) * 8
        height = side
        for _ in range(80):
            ok, height = self._try(items, side)
            if ok:
                break
            side += 8
        self.size = (side, height)
        return side, height

    def render(self):
        side, content_h = self._pack()
        h = int(math.ceil(side / 2.0) * 2)  # canvas final QUADRADO (lado x lado)
        w = side
        arr = np.full((h, w, 4), 255, dtype=np.uint8)
        arr[..., 0] = 255
        arr[..., 1] = 0
        arr[..., 2] = 255  # sentinela magenta
        garr = np.zeros((h, w, 4), dtype=np.uint8)
        for cw, ch, paint, rect in self.cells:
            x, y = rect["uv"]
            art_npcs._GLOW["arr"] = garr
            try:
                paint(arr, x, y, cw, ch, self.rng)
            finally:
                art_npcs._GLOW["arr"] = None
        # nenhum pixel magenta deve sobrar -- mesmo na area de folga do atlas
        magenta = (arr[..., 0] == 255) & (arr[..., 1] == 0) & (arr[..., 2] == 255)
        arr[..., 0][magenta] = 18
        arr[..., 1][magenta] = 18
        arr[..., 2][magenta] = 18
        arr[..., 3][magenta] = 255
        self.last_glow = garr
        return arr


def npc_bones_to_bbmodel(bones, tw, th, color_img, glow_img, mer_img, model_name, geo_ident):
    name_uuid = {}
    groups = []
    elements = []
    children_of = {}
    for b in bones:
        bu = bbgen.new_uuid()
        name_uuid[b["name"]] = bu
        parent = b.get("parent")
        children_of.setdefault(parent, []).append(b["name"])
        groups.append({
            "uuid": bu, "name": b["name"], "origin": list(b["pivot"]),
            "rotation": list(b.get("rotation", [0, 0, 0])), "export": True,
            "visibility": True, "mirror_uv": False, "reset": False, "color": 0,
            "autouv": 0, "shade": True, "locked": False,
        })

    bone_elem_uuids = {b["name"]: [] for b in bones}
    for b in bones:
        for i, c in enumerate(b.get("cubes", [])):
            eu = bbgen.new_uuid()
            origin = c["origin"]
            size = c["size"]
            to = [round(origin[j] + size[j], 3) for j in range(3)]
            faces = {}
            for face, rect in c["uv"].items():
                x0, y0 = rect["uv"]
                w, h = rect["uv_size"]
                faces[face] = {"uv": [x0, y0, x0 + w, y0 + h], "texture": 0}
            elem = {
                "uuid": eu, "name": f"{b['name']}_{i}",
                "origin": c.get("pivot", [round(origin[k] + size[k] / 2.0, 3) for k in range(3)]),
                "color": 0, "type": "cube", "from": list(origin), "to": to,
                "box_uv": False, "faces": faces, "rescale": False, "locked": False,
                "light_emission": 0, "render_order": "default", "allow_mirror_modeling": True,
                "autouv": 0,
            }
            if "rotation" in c:
                elem["rotation"] = list(c["rotation"])
            if "inflate" in c:
                elem["inflate"] = c["inflate"]
            elements.append(elem)
            bone_elem_uuids[b["name"]].append(eu)

    def build_outliner(bone_name):
        node = {"uuid": name_uuid[bone_name], "isOpen": False, "children": []}
        for child in children_of.get(bone_name, []):
            node["children"].append(build_outliner(child))
        node["children"].extend(bone_elem_uuids[bone_name])
        return node

    roots = children_of.get(None, [])
    outliner = [build_outliner(r) for r in roots]

    textures = []
    for idx, (nm, img) in enumerate((("color", color_img), ("glow", glow_img), ("mer", mer_img))):
        textures.append({
            "uuid": bbgen.new_uuid(), "name": f"{model_name}{'' if nm == 'color' else '_' + nm}",
            "source": bbgen.png_data_url(img), "path": "", "width": tw, "height": th,
            "uv_width": tw, "uv_height": th, "folder": "", "namespace": "", "id": str(idx),
            "particle": False, "use_as_default": idx == 0, "layers_enabled": False,
            "sync_to_project": "", "render_mode": "default", "render_sides": "auto",
            "frame_time": 1, "frame_order_type": "loop", "frame_order": "",
            "frame_interpolate": False, "visible": True, "internal": True, "saved": False,
            "relative_path": "",
        })

    bbmodel = {
        "meta": {"format_version": "5.0", "model_format": "bedrock", "box_uv": False},
        "name": model_name,
        "model_identifier": geo_ident,
        "visible_box": [3, 3.6, 1],
        "resolution": {"width": tw, "height": th},
        "elements": elements,
        "groups": groups,
        "outliner": outliner,
        "textures": textures,
        "animations": [],
    }
    return bbmodel


# ----------------------------------------------------------------------------
# core v2: parte do _herdeiro_core existente (body/head/arms/legs/neck/hair/
# ears/collar/boots, ~13 cubos) + _npc_depth_pass (colarinho/punhos/bainha/
# ombreiras/fivela/joelhos/placa-costas/colar/brincos/sobrancelha, ~15 cubos)
# + geometria volumetrica nova de rosto/cabelo/torso/maos/botas (~13 cubos)
# -- baseline ~41 cubos antes dos props unicos de cada papel.
# ----------------------------------------------------------------------------
def herdeiro_core_v2(name, hd, bd, ad, ld, skin, hair_c, face, cloth, leg_c,
                      trim_c, cuff_c, pad_c, buckle_c, belt_c=None, old=False, wrinkle=False):
    tex, bones, info = _herdeiro_core(name, hd=hd, bd=bd, ad=ad, ld=ld, skin=skin,
                                       hair_c=hair_c, face=face, cloth=cloth, leg_c=leg_c,
                                       old=old, wrinkle=wrinkle)
    tex.__class__ = tex.__class__  # no-op; substituido via _make_tex abaixo
    bones = _npc_depth_pass(tex, bones, info, trim_c, cuff_c, pad_c, buckle_c)
    belt_c = belt_c or trim_c

    hw, hh, hz = hd
    bw, bh, bz = bd

    # --- rosto 3D: sobrancelha/nariz/queixo em volume (legivel de qualquer angulo) ---
    brow_r = cube(tex, (-hw * 0.34, info["head_y1"] - hh * 0.40, -hz / 2 - 0.08), (hw * 0.26, hh * 0.09, 0.18),
                  {"*": noisy(_darken(face.get("brow", hair_c), 0.9), var=4, ao=False)})
    brow_l = cube(tex, (hw * 0.08, info["head_y1"] - hh * 0.40, -hz / 2 - 0.08), (hw * 0.26, hh * 0.09, 0.18),
                  {"*": noisy(_darken(face.get("brow", hair_c), 0.9), var=4, ao=False)})
    bones.append(bone("browRidgeR", "head", (0, 0, 0), cubes=[brow_r]))
    bones.append(bone("browRidgeL", "head", (0, 0, 0), cubes=[brow_l]))
    nose = cube(tex, (-hw * 0.09, info["head_y1"] - hh * 0.56, -hz / 2 - 0.22), (hw * 0.18, hh * 0.16, 0.22),
                {"*": noisy(skin, var=8, folds=False)})
    bones.append(bone("nose3d", "head", (0, 0, 0), cubes=[nose]))
    jaw = cube(tex, (-hw * 0.32, info["head_y0"] - 0.05, -hz * 0.30), (hw * 0.64, 0.5, hz * 0.58),
               {"*": noisy(skin, var=8, folds=False)})
    bones.append(bone("jaw3d", "head", (0, 0, 0), cubes=[jaw]))

    # --- cabelo volumetrico: franja + tranças laterais (alem do volume de trás ja existente) ---
    fringe = cube(tex, (-hw * 0.46, info["head_y1"] - hh * 0.22, -hz / 2 - 0.05), (hw * 0.92, hh * 0.26, 0.2),
                  {"*": noisy(hair_c, var=10)}, inflate=0.03)
    bones.append(bone("hairFringe", "head", (0, 0, 0), cubes=[fringe]))
    lock_r = cube(tex, (-hw / 2 - 0.3, info["head_y0"] + hh * 0.1, -hz * 0.3), (0.5, hh * 0.55, hz * 0.6),
                  {"*": noisy(hair_c, var=10)})
    lock_l = cube(tex, (hw / 2 - 0.2, info["head_y0"] + hh * 0.1, -hz * 0.3), (0.5, hh * 0.55, hz * 0.6),
                  {"*": noisy(hair_c, var=10)})
    bones.append(bone("hairLockR", "head", (0, 0, 0), cubes=[lock_r]))
    bones.append(bone("hairLockL", "head", (0, 0, 0), cubes=[lock_l]))

    # --- torso em camadas: camisa por baixo (aparece no colarinho) + cinto distinto ---
    undershirt = cube(tex, (-bw * 0.34, info["body_y1"] - 1.0, -bz / 2 - 0.03), (bw * 0.68, 0.9, bz + 0.06),
                       {"*": noisy(_lighten(cloth, 35), var=6, ao=False)})
    bones.append(bone("undershirtCollar", "body", (0, 0, 0), cubes=[undershirt]))
    belt = cube(tex, (-bw / 2 - 0.08, info["body_y0"] + bh * 0.30, -bz / 2 - 0.08), (bw + 0.16, 1.4, bz + 0.16),
                {"*": noisy(belt_c, var=8, ao=False)})
    bones.append(bone("beltMain", "body", (0, 0, 0), cubes=[belt]))

    # --- maos distintas (protuberancia de pele na ponta da manga) ---
    aw, ah, az = ad
    hand_r = cube(tex, (-bw / 2 - aw * 0.5 - 0.3, info["arm_y0"] - 1.1, -az * 0.4), (aw * 0.8, 1.3, az * 0.8),
                  {"*": noisy(skin, var=8, folds=False)})
    hand_l = cube(tex, (bw / 2 - aw * 0.3 + 0.3, info["arm_y0"] - 1.1, -az * 0.4), (aw * 0.8, 1.3, az * 0.8),
                  {"*": noisy(skin, var=8, folds=False)})
    bones.append(bone("handR", "rightArm", (0, 0, 0), cubes=[hand_r]))
    bones.append(bone("handL", "leftArm", (0, 0, 0), cubes=[hand_l]))

    # --- botas em 2 pecas (cano + sola) ---
    lw, lh, lz = ld
    sole_r = cube(tex, (-lw - info["gap"] / 2 - 0.1, 0, -lz / 2 - 0.3), (lw + 0.2, 0.35, lz + 0.6),
                  {"*": noisy((38, 26, 18), var=6, ao=False)})
    sole_l = cube(tex, (info["gap"] / 2 - 0.1, 0, -lz / 2 - 0.3), (lw + 0.2, 0.35, lz + 0.6),
                  {"*": noisy((38, 26, 18), var=6, ao=False)})
    bones.append(bone("bootSoleR", "rightLeg", (0, 0, 0), cubes=[sole_r]))
    bones.append(bone("bootSoleL", "leftLeg", (0, 0, 0), cubes=[sole_l]))

    return tex, bones, info


def count_cubes(bones):
    return sum(len(b.get("cubes", [])) for b in bones)


def _square_tex_for(name):
    """Troca a classe Tex usada internamente por art_npcs: criamos o SquareTex
    nos mesmos moldes e deixamos _herdeiro_core criar seu Tex normal (shelf
    fixo em largura); para herdar o pack quadrado, chamamos _herdeiro_core
    passando um Tex trocado via monkeypatch temporario de art_npcs.Tex."""
    return SquareTex(f"npc_{name}")


def _build_with_square_tex(fn):
    """Executa fn() com art_npcs.Tex temporariamente substituido por
    SquareTex, pra TODA a construcao (core + props do papel) cair no mesmo
    atlas quadrado em vez do shelf-packer de largura fixa original."""
    orig = art_npcs.Tex
    art_npcs.Tex = SquareTex
    try:
        return fn()
    finally:
        art_npcs.Tex = orig


# ----------------------------------------------------------------------------
# Papel 0 -- Mercador "Brom, o Forneiro" (tambem usado como Mercador do
# Santuario). Pedido explicito: memoravel (feio e esquisito antes) -- chapeu
# de aba larga, mochila de viagem com bens, balanca+bolsas de moeda, lanterna.
# ----------------------------------------------------------------------------
def build_herdeiro_r0():
    name = "herdeiro_r0"

    def _build():
        skin = (215, 170, 130)
        hair_c = (90, 64, 40)
        face = dict(iris=(92, 62, 40), pupil=(32, 22, 16), brow=(70, 55, 45),
                    sclera=(250, 245, 235), mouth=(140, 72, 62))
        cloth = (201, 191, 160)  # linho
        leather = (118, 86, 54)
        leather_sh = (84, 58, 40)
        hat_c = (82, 56, 31)
        metal = (200, 154, 60)
        cape_c = (110, 95, 66)
        tex, bones, info = herdeiro_core_v2(
            name, hd=(8, 8, 8), bd=(8.5, 12, 4.5), ad=(4, 12, 4), ld=(4, 12, 4),
            skin=skin, hair_c=hair_c, face=face, cloth=cloth, leg_c=(72, 60, 44),
            trim_c=leather, cuff_c=leather, pad_c=leather_sh, buckle_c=metal, belt_c=leather_sh,
        )
        hw, hh, hz = info["hw"], info["hh"], info["hz"]
        bw, bh, bz = info["bw"], info["bh"], info["bz"]

        # chapeu de aba larga (quebra de silhueta principal)
        hat_top = cube(tex, (-hw * 0.46, info["head_y1"] - 0.1, -hw * 0.46), (hw * 0.92, hh * 0.55, hw * 0.92),
                       {"*": noisy(hat_c, var=8)})
        hat_brim = cube(tex, (-hw * 0.95, info["head_y1"] + hh * 0.42, -hw * 0.95), (hw * 1.9, 0.45, hw * 1.9),
                        {"*": noisy(_darken(hat_c, 0.85), var=6, ao=False)})
        hat_buckle = cube(tex, (-0.7, info["head_y1"] + hh * 0.05, -hw * 0.46 - 0.12), (1.4, 0.9, 0.2),
                          {"*": combine(noisy(metal, var=4, ao=False), buckle(metal, _lighten(metal, 50)))})
        bones.append(bone("hatTop", "head", (0, 0, 0), cubes=[hat_top]))
        bones.append(bone("hatBrim", "head", (0, 0, 0), cubes=[hat_brim]))
        bones.append(bone("hatBuckle", "head", (0, 0, 0), cubes=[hat_buckle]))

        # avental de couro com bolso frontal
        apron = cube(tex, (-bw * 0.40, info["body_y0"] + 0.4, -bz / 2 - 0.1), (bw * 0.80, bh * 0.72, 0.4),
                     {"*": combine(noisy(leather, var=10), stitches(rows=2))})
        pocket = cube(tex, (-bw * 0.26, info["body_y0"] + bh * 0.1, -bz / 2 - 0.22), (bw * 0.52, bh * 0.22, 0.3),
                      {"*": combine(noisy(leather_sh, var=8, ao=False), stitches(rows=1))})
        bones.append(bone("apron", "body", (0, 0, 0), cubes=[apron]))
        bones.append(bone("apronPocket", "body", (0, 0, 0), cubes=[pocket]))

        # capa curta nos ombros (nao cobre o avental)
        cloak = cube(tex, (-bw * 0.56, info["body_y1"] - 3.2, bz * 0.25), (bw * 1.12, 3.6, 0.45),
                     {"*": combine(noisy(cape_c, var=12), stitches(rows=1))},
                     pivot=(0, info["body_y1"], bz * 0.25), rotation=(9, 0, 0))
        bones.append(bone("cloakShoulders", "body", (0, 0, 0), cubes=[cloak]))

        # mochila de viagem com panela de cobre amassada
        pack = cube(tex, (-bw * 0.42, info["body_y0"] + 1.2, bz / 2 + 0.1), (bw * 0.84, bh * 0.62, bz * 0.55),
                    {"*": combine(noisy(leather, var=12), stitches(rows=2))})
        flap = cube(tex, (-bw * 0.40, info["body_y0"] + bh * 0.72, bz / 2 + 0.05), (bw * 0.80, 1.4, 0.35),
                    {"*": noisy(leather_sh, var=8, ao=False)})
        pot = cube(tex, (bw * 0.30, info["body_y0"] + bh * 0.55, bz / 2 + bz * 0.6), (1.8, 1.9, 1.5),
                   {"*": noisy((150, 96, 52), var=14, ao=False)})
        bedroll = cube(tex, (-bw * 0.42, info["body_y0"] + bh * 1.0, bz / 2 + 0.2), (bw * 0.84, 1.0, bz * 0.5),
                       {"*": noisy((96, 82, 56), var=10)})
        bones.append(bone("backpack", "body", (0, 0, 0), cubes=[pack]))
        bones.append(bone("backpackFlap", "body", (0, 0, 0), cubes=[flap]))
        bones.append(bone("travelPot", "body", (0, 0, 0), cubes=[pot]))
        bones.append(bone("bedroll", "body", (0, 0, 0), cubes=[bedroll]))

        # balanca de mercador + bolsas de moedas no cinto (prop assinatura)
        scale_post = cube(tex, (-0.25, info["body_y0"] + bh * 0.26, -bz / 2 - 0.9), (0.5, 2.6, 0.5),
                          {"*": noisy(metal, var=6, ao=False)})
        scale_bar = cube(tex, (-1.6, info["body_y0"] + bh * 0.26 + 2.3, -bz / 2 - 0.9), (3.2, 0.3, 0.3),
                         {"*": noisy(metal, var=4, ao=False)})
        pan_r = cube(tex, (-1.9, info["body_y0"] + bh * 0.26 + 1.5, -bz / 2 - 1.0), (0.9, 0.25, 0.9),
                    {"*": noisy(_lighten(metal, 20), var=4, ao=False)})
        pan_l = cube(tex, (1.0, info["body_y0"] + bh * 0.26 + 1.5, -bz / 2 - 1.0), (0.9, 0.25, 0.9),
                    {"*": noisy(_lighten(metal, 20), var=4, ao=False)})
        bones.append(bone("scalePost", "body", (0, 0, 0), cubes=[scale_post]))
        bones.append(bone("scaleBar", "body", (0, 0, 0), cubes=[scale_bar]))
        bones.append(bone("scalePanR", "body", (0, 0, 0), cubes=[pan_r]))
        bones.append(bone("scalePanL", "body", (0, 0, 0), cubes=[pan_l]))

        pouch1 = cube(tex, (-bw * 0.52, info["body_y0"] + bh * 0.16, -bz * 0.1), (1.1, 1.3, 1.1),
                      {"*": combine(noisy((154, 120, 50), var=10, ao=False), buckle((110, 80, 30), (200, 160, 60)))})
        pouch2 = cube(tex, (-bw * 0.52 - 0.9, info["body_y0"] + bh * 0.10, -bz * 0.1), (0.9, 1.0, 0.9),
                      {"*": noisy((140, 108, 46), var=10, ao=False)})
        bones.append(bone("coinPouch1", "body", (0, 0, 0), cubes=[pouch1]))
        bones.append(bone("coinPouch2", "body", (0, 0, 0), cubes=[pouch2]))

        # lanterna acesa no cinto
        lant = cube(tex, (bw * 0.46, info["body_y0"] + bh * 0.14, -0.6), (1.3, 1.9, 1.3),
                    {"*": lantern_glow(glass=(255, 216, 128), frame=(68, 64, 60))})
        lant_ring = cube(tex, (bw * 0.46 + 0.1, info["body_y0"] + bh * 0.14 + 1.85, -0.4), (1.1, 0.3, 1.1),
                         {"*": noisy((92, 86, 80), var=4, ao=False)})
        bones.append(bone("lantern", "body", (0, 0, 0), cubes=[lant]))
        bones.append(bone("lanternRing", "body", (0, 0, 0), cubes=[lant_ring]))

        return tex, bones, info

    return _build_with_square_tex(_build) + (name,)


def build_herdeiro_r1():
    name = "herdeiro_r1"

    def _build():
        skin = (203, 155, 115)
        hair_c = (70, 48, 30)
        face = dict(iris=(88, 60, 42), pupil=(30, 20, 15), brow=(70, 55, 45),
                    sclera=(248, 242, 232), mouth=(140, 72, 62))
        cloth = (76, 90, 72)
        scarf = (156, 59, 46)
        tube_c = (107, 74, 50)
        tex, bones, info = herdeiro_core_v2(
            name, hd=(7.5, 7.5, 7.5), bd=(7.5, 11.5, 3.8), ad=(3.6, 11.5, 3.6), ld=(3.8, 12, 3.8),
            skin=skin, hair_c=hair_c, face=face, cloth=cloth, leg_c=(60, 55, 48),
            trim_c=(90, 70, 42), cuff_c=(60, 55, 48), pad_c=(55, 60, 50), buckle_c=(176, 150, 70),
        )
        hw, hh, hz = info["hw"], info["hh"], info["hz"]
        bw, bh, bz = info["bw"], info["bh"], info["bz"]

        # rabo de cavalo (substitui parte do volume de cabelo padrao, mais puxado p/tras)
        pony = cube(tex, (-1.0, info["head_y1"] - hh * 0.75, hz * 0.4), (2.0, hh * 0.95, 1.2),
                   {"*": noisy(hair_c, var=10)}, pivot=(0, info["head_y1"] - hh * 0.2, hz * 0.45), rotation=(18, 0, 0))
        tie = cube(tex, (-1.1, info["head_y1"] - hh * 0.80, hz * 0.4), (2.2, 0.4, 1.3), {"*": noisy(scarf, var=6, ao=False)})
        bones.append(bone("ponytail", "head", (0, 0, 0), cubes=[pony]))
        bones.append(bone("ponytailTie", "head", (0, 0, 0), cubes=[tie]))

        # oculos de latao
        goggle_l = cube(tex, (-hw * 0.40, info["head_y1"] - hh * 0.46, -hz / 2 - 0.18), (hw * 0.30, hh * 0.20, 0.16),
                        {"*": noisy((60, 70, 60), var=6, ao=False)})
        goggle_r = cube(tex, (hw * 0.10, info["head_y1"] - hh * 0.46, -hz / 2 - 0.18), (hw * 0.30, hh * 0.20, 0.16),
                        {"*": noisy((60, 70, 60), var=6, ao=False)})
        bridge = cube(tex, (-hw * 0.10, info["head_y1"] - hh * 0.44, -hz / 2 - 0.18), (hw * 0.20, 0.1, 0.16),
                      {"*": noisy((176, 150, 70), var=4, ao=False)})
        bones.append(bone("glassesL", "head", (0, 0, 0), cubes=[goggle_l]))
        bones.append(bone("glassesR", "head", (0, 0, 0), cubes=[goggle_r]))
        bones.append(bone("glassesBridge", "head", (0, 0, 0), cubes=[bridge]))

        # colete acolchoado com bolsos
        vest = cube(tex, (-bw * 0.40, info["body_y0"] + 0.3, -bz / 2 - 0.08), (bw * 0.80, bh * 0.78, bz + 0.16),
                    {"*": combine(noisy(cloth, var=10), stitches(rows=2))})
        pocket1 = cube(tex, (-bw * 0.36, info["body_y0"] + bh * 0.15, -bz / 2 - 0.18), (bw * 0.3, bh * 0.2, 0.2),
                       {"*": noisy(_darken(cloth, 0.8), var=6, ao=False)})
        pocket2 = cube(tex, (bw * 0.06, info["body_y0"] + bh * 0.15, -bz / 2 - 0.18), (bw * 0.3, bh * 0.2, 0.2),
                       {"*": noisy(_darken(cloth, 0.8), var=6, ao=False)})
        bones.append(bone("vest", "body", (0, 0, 0), cubes=[vest]))
        bones.append(bone("vestPocketR", "body", (0, 0, 0), cubes=[pocket1]))
        bones.append(bone("vestPocketL", "body", (0, 0, 0), cubes=[pocket2]))

        # cachecol longo em 2 bones (fase diferente na animacao de vento)
        scarf_a = cube(tex, (-bw * 0.32, info["body_y1"] - 1.5, bz / 2 + 0.05), (bw * 0.64, 2.6, 0.5),
                       {"*": combine(noisy(scarf, var=10), stitches(rows=1))},
                       pivot=(0, info["body_y1"] - 0.3, bz / 2 + 0.05), rotation=(10, 0, 0))
        scarf_b = cube(tex, (-bw * 0.30, info["body_y1"] - 3.8, bz / 2 + 0.2), (bw * 0.60, 2.4, 0.4),
                       {"*": noisy(scarf, var=10)},
                       pivot=(0, info["body_y1"] - 2.0, bz / 2 + 0.2), rotation=(18, 0, 0))
        bones.append(bone("scarfA", "body", (0, 0, 0), cubes=[scarf_a]))
        bones.append(bone("scarfB", "scarfA", (0, 0, 0), cubes=[scarf_b]))

        # tubo de mapas diagonal nas costas
        tube = cube(tex, (-1.1, info["body_y0"] + 1.0, bz / 2 + 0.1), (2.2, bh * 0.95, 2.2),
                   {"*": combine(noisy(tube_c, var=10), stitches(rows=1))},
                   pivot=(0, info["body_y1"], bz / 2 + 0.1), rotation=(0, 0, 14))
        cap1 = cube(tex, (-1.25, info["body_y1"] - 1.0, bz / 2 + 0.1), (2.5, 1.0, 2.5),
                   {"*": noisy(_darken(tube_c, 0.8), var=6, ao=False)}, pivot=(0, info["body_y1"], bz / 2 + 0.1), rotation=(0, 0, 14))
        bones.append(bone("mapTube", "body", (0, 0, 0), cubes=[tube]))
        bones.append(bone("mapTubeCap", "body", (0, 0, 0), cubes=[cap1]))

        # bussola na mao livre
        compass = cube(tex, (bw / 2 + 0.6, info["arm_y0"] - 2.2, -0.6), (1.2, 1.2, 0.4),
                       {"*": combine(noisy((176, 150, 70), var=4, ao=False), buckle((120, 100, 50), (220, 200, 140)))})
        bones.append(bone("compass", "leftArm", (0, 0, 0), cubes=[compass]))

        return tex, bones, info

    return _build_with_square_tex(_build) + (name,)


def build_herdeiro_r2():
    name = "herdeiro_r2"

    def _build():
        skin = (199, 155, 120)
        hair_c = (225, 222, 215)
        face = dict(iris=(100, 90, 70), pupil=(30, 24, 18), brow=(230, 227, 220),
                    sclera=(240, 236, 228), mouth=(130, 70, 62))
        cloth = (91, 82, 68)
        tex, bones, info = herdeiro_core_v2(
            name, hd=(7.3, 7.3, 7.3), bd=(6.8, 11.0, 3.6), ad=(3.4, 11.0, 3.4), ld=(3.8, 12, 3.8),
            skin=skin, hair_c=hair_c, face=face, cloth=cloth, leg_c=(66, 58, 48),
            trim_c=(70, 60, 48), cuff_c=(60, 52, 42), pad_c=(55, 48, 40), buckle_c=(150, 128, 70),
            old=True, wrinkle=True,
        )
        hw, hh, hz = info["hw"], info["hh"], info["hz"]
        bw, bh, bz = info["bw"], info["bh"], info["bz"]

        # rugas (3 linhas finas na testa)
        wr = cube(tex, (-hw * 0.32, info["head_y1"] - hh * 0.14, -hz / 2 - 0.02), (hw * 0.64, 0.08, 0.05),
                 {"*": noisy(_darken(skin, 0.7), var=0, ao=False)})
        wr2 = cube(tex, (-hw * 0.32, info["head_y1"] - hh * 0.22, -hz / 2 - 0.02), (hw * 0.64, 0.08, 0.05),
                  {"*": noisy(_darken(skin, 0.7), var=0, ao=False)})
        bones.append(bone("wrinkleA", "head", (0, 0, 0), cubes=[wr]))
        bones.append(bone("wrinkleB", "head", (0, 0, 0), cubes=[wr2]))

        # capuz solto nas costas (NAO cobre o rosto)
        hood = cube(tex, (-bw * 0.50, info["body_y1"] - 1.0, bz * 0.25), (bw * 1.0, bh * 0.55, bz * 0.55),
                   {"*": combine(noisy(cloth, var=10), stitches(rows=1))},
                   pivot=(0, info["body_y1"], bz * 0.25), rotation=(16, 0, 0))
        bones.append(bone("hoodBack", "body", (0, 0, 0), cubes=[hood]))

        # manto comprido de viagem (duas camadas pra ler volume)
        mantle_a = cube(tex, (-bw * 0.56, 1.5, -bz / 2 - 0.05), (bw * 1.12, bh * 1.35, 0.4),
                        {"*": combine(noisy(cloth, var=10), stitches(rows=3))},
                        pivot=(0, info["body_y1"], 0), rotation=(5, 0, 0))
        mantle_b = cube(tex, (-bw * 0.62, -0.5, bz / 2 - 0.15), (bw * 1.24, bh * 0.5, 0.4),
                        {"*": noisy(_darken(cloth, 0.85), var=10)},
                        pivot=(0, bh * 0.4, bz / 2 - 0.15), rotation=(8, 0, 0))
        bones.append(bone("mantleFront", "body", (0, 0, 0), cubes=[mantle_a]))
        bones.append(bone("mantleBack", "mantleFront", (0, 0, 0), cubes=[mantle_b]))

        # remendos assimetricos no manto
        patch1 = cube(tex, (-bw * 0.4, 3, -bz / 2 - 0.1), (1.6, 1.6, 0.15), {"*": noisy((110, 95, 70), var=8, ao=False)})
        patch2 = cube(tex, (bw * 0.1, 7, -bz / 2 - 0.1), (1.2, 1.2, 0.15), {"*": noisy((70, 64, 50), var=8, ao=False)})
        bones.append(bone("mantlePatchA", "mantleFront", (0, 0, 0), cubes=[patch1]))
        bones.append(bone("mantlePatchB", "mantleFront", (0, 0, 0), cubes=[patch2]))

        # cinto cruzado com sino
        strap = cube(tex, (-bw * 0.46, info["body_y0"] + bh * 0.2, -bz / 2 - 0.06), (bw * 0.92, 0.7, bz + 0.12),
                    {"*": noisy((60, 52, 40), var=6, ao=False)}, rotation=(0, 0, 16))
        bell = cube(tex, (bw * 0.30, info["body_y0"] + bh * 0.05, -bz / 2 - 0.3), (0.7, 0.8, 0.7),
                   {"*": noisy((176, 150, 70), var=4, ao=False)})
        bones.append(bone("crossStrap", "body", (0, 0, 0), cubes=[strap]))
        bones.append(bone("strapBell", "body", (0, 0, 0), cubes=[bell]))

        # prancheta presa ao cinto
        board = cube(tex, (-bw / 2 - 1.3, info["body_y0"] + bh * 0.18, -1), (1.1, 1.7, 0.3),
                    {"*": noisy((150, 120, 80), var=10, ao=False)})
        bones.append(bone("clipboard", "body", (0, 0, 0), cubes=[board]))

        # cajado alto com lanterna acesa na ponta (ultrapassa a cabeca)
        staff = cube(tex, (-0.5, 0, -0.5), (1.0, 34, 1.0), {"*": noisy((90, 70, 48), var=10)})
        staff_wrap = cube(tex, (-0.6, 16, -0.6), (1.2, 1.5, 1.2), {"*": noisy((60, 48, 34), var=6, ao=False)})
        lant = cube(tex, (-1.2, 32.2, -1.2), (2.4, 3.0, 2.4), {"*": lantern_glow(glass=(232, 200, 120), frame=(55, 50, 46))})
        lant_cage = cube(tex, (-1.3, 32.1, -1.3), (2.6, 3.2, 2.6), {"*": noisy((50, 46, 42), var=4, ao=False)}, inflate=0.04)
        bones.append(bone("staff", "rightArm", (info["bw"] / 2 + 1.8, info["arm_y0"] + 1, 0), cubes=[staff, staff_wrap]))
        bones.append(bone("staffLantern", "staff", (0, 32, 0), cubes=[lant]))
        bones.append(bone("staffLanternCage", "staff", (0, 32, 0), cubes=[lant_cage]))

        return tex, bones, info

    return _build_with_square_tex(_build) + (name,)


def build_herdeiro_r3():
    """Rosa, a Padeira -- avental branco-farinha, lenco vermelho, farinha nas maos."""
    name = "herdeiro_r3"

    def _build():
        skin = (215, 170, 130)
        hair_c = (110, 78, 48)
        face = dict(iris=(90, 64, 44), pupil=(30, 22, 16), brow=(85, 62, 44),
                    sclera=(250, 245, 236), mouth=(160, 86, 78))
        dress = (138, 111, 78)
        tex, bones, info = herdeiro_core_v2(
            name, hd=(7.6, 7.6, 7.6), bd=(7.6, 11.6, 4.0), ad=(3.7, 11.6, 3.7), ld=(4.0, 12, 4.0),
            skin=skin, hair_c=hair_c, face=face, cloth=dress, leg_c=(120, 100, 76),
            trim_c=(178, 58, 58), cuff_c=(138, 111, 78), pad_c=(140, 110, 80), buckle_c=(178, 58, 58),
        )
        hw, hh, hz = info["hw"], info["hh"], info["hz"]
        bw, bh, bz = info["bw"], info["bh"], info["bz"]

        kerchief = cube(tex, (-hw / 2 - 0.1, info["head_y1"] - hh * 0.30, -hz / 2 - 0.1), (hw + 0.2, hh * 0.30 + 0.1, hz + 0.2),
                       {"*": combine(noisy((178, 58, 58), var=8), stitches(rows=1))}, inflate=0.02)
        knot = cube(tex, (-0.6, info["head_y1"] - hh * 0.22, hz / 2 - 0.3), (1.2, 0.8, 0.8), {"*": noisy((150, 42, 42), var=6, ao=False)})
        bones.append(bone("kerchief", "head", (0, 0, 0), cubes=[kerchief]))
        bones.append(bone("kerchiefKnot", "head", (0, 0, 0), cubes=[knot]))

        apron = cube(tex, (-bw * 0.42, info["body_y0"] + 0.3, -bz / 2 - 0.1), (bw * 0.84, bh * 0.82, 0.4),
                    {"*": combine(noisy((232, 224, 210), var=6, ao=False), stitches(rows=2))})
        apron_strap_r = cube(tex, (-bw * 0.30, info["body_y1"] - 2.2, -bz / 2 - 0.05), (0.6, 2.4, 0.3), {"*": noisy((220, 210, 196), var=4, ao=False)})
        apron_strap_l = cube(tex, (bw * 0.24, info["body_y1"] - 2.2, -bz / 2 - 0.05), (0.6, 2.4, 0.3), {"*": noisy((220, 210, 196), var=4, ao=False)})
        bones.append(bone("apronFront", "body", (0, 0, 0), cubes=[apron]))
        bones.append(bone("apronStrapR", "body", (0, 0, 0), cubes=[apron_strap_r]))
        bones.append(bone("apronStrapL", "body", (0, 0, 0), cubes=[apron_strap_l]))

        # farinha nas maos (patch claro sobre a mao)
        flour_r = cube(tex, (-info["bw"] / 2 - info["aw"] * 0.4, info["arm_y0"] - 0.6, -info["az"] * 0.4), (info["aw"] * 0.7, 0.8, info["az"] * 0.8),
                      {"*": noisy((236, 228, 214), var=6, ao=False)})
        flour_l = cube(tex, (info["bw"] / 2 - info["aw"] * 0.3, info["arm_y0"] - 0.6, -info["az"] * 0.4), (info["aw"] * 0.7, 0.8, info["az"] * 0.8),
                      {"*": noisy((236, 228, 214), var=6, ao=False)})
        bones.append(bone("flourHandR", "rightArm", (0, 0, 0), cubes=[flour_r]))
        bones.append(bone("flourHandL", "leftArm", (0, 0, 0), cubes=[flour_l]))

        sleeve_roll_r = cube(tex, (-info["bw"] / 2 - info["aw"] - 0.05, info["arm_y1"] - 3.0, -info["az"] / 2 - 0.05),
                             (info["aw"] + 0.1, 1.0, info["az"] + 0.1), {"*": noisy(_lighten(dress, 25), var=6, ao=False)})
        sleeve_roll_l = cube(tex, (info["bw"] / 2 - 0.05, info["arm_y1"] - 3.0, -info["az"] / 2 - 0.05),
                             (info["aw"] + 0.1, 1.0, info["az"] + 0.1), {"*": noisy(_lighten(dress, 25), var=6, ao=False)})
        bones.append(bone("sleeveRollR", "rightArm", (0, 0, 0), cubes=[sleeve_roll_r]))
        bones.append(bone("sleeveRollL", "leftArm", (0, 0, 0), cubes=[sleeve_roll_l]))

        bowl = cube(tex, (bw / 2 + 0.6, info["arm_y0"] - 1.6, -1.1), (2.0, 1.1, 2.0), {"*": noisy((150, 120, 80), var=10, ao=False)})
        bones.append(bone("mixingBowl", "leftArm", (0, 0, 0), cubes=[bowl]))

        return tex, bones, info

    return _build_with_square_tex(_build) + (name,)


def build_herdeiro_r4():
    """Bento, o Aprendiz de Ferreiro -- camisa de fuligem, luva assimetrica,
    oculos de protecao na testa, martelo pequeno, porte mais jovem (0.9x)."""
    name = "herdeiro_r4"

    def _build():
        scale = 0.9
        skin = (205, 160, 120)
        hair_c = (60, 44, 28)
        face = dict(iris=(78, 56, 38), pupil=(28, 20, 15), brow=(60, 45, 32),
                    sclera=(248, 242, 232), mouth=(150, 78, 68))
        cloth = (107, 99, 88)
        tex, bones, info = herdeiro_core_v2(
            name, hd=(7.2 * scale, 7.2 * scale, 7.2 * scale), bd=(7.2 * scale, 11 * scale, 3.8 * scale),
            ad=(3.5 * scale, 11 * scale, 3.5 * scale), ld=(3.8 * scale, 12 * scale, 3.8 * scale),
            skin=skin, hair_c=hair_c, face=face, cloth=cloth, leg_c=(66, 60, 52),
            trim_c=(70, 62, 52), cuff_c=(70, 62, 52), pad_c=(60, 54, 46), buckle_c=(150, 128, 70),
        )
        hw, hh, hz = info["hw"], info["hh"], info["hz"]
        bw, bh, bz = info["bw"], info["bh"], info["bz"]

        # oculos de protecao erguidos na testa
        goggle_band = cube(tex, (-hw * 0.5, info["head_y1"] - hh * 0.18, -hz * 0.1), (hw, hh * 0.12, hz * 0.3),
                           {"*": noisy((90, 70, 40), var=6, ao=False)})
        lens_r = cube(tex, (-hw * 0.46, info["head_y1"] - hh * 0.2, -hz * 0.1), (hw * 0.3, hh * 0.18, 0.1),
                     {"*": noisy((150, 180, 160), var=4, ao=False)})
        lens_l = cube(tex, (hw * 0.16, info["head_y1"] - hh * 0.2, -hz * 0.1), (hw * 0.3, hh * 0.18, 0.1),
                     {"*": noisy((150, 180, 160), var=4, ao=False)})
        bones.append(bone("gogglesBand", "head", (0, 0, 0), cubes=[goggle_band]))
        bones.append(bone("gogglesLensR", "head", (0, 0, 0), cubes=[lens_r]))
        bones.append(bone("gogglesLensL", "head", (0, 0, 0), cubes=[lens_l]))

        # fuligem no rosto/camisa
        soot1 = cube(tex, (-hw * 0.3, info["head_y0"] + hh * 0.4, -hz / 2 - 0.02), (hw * 0.2, 0.9, 0.05),
                    {"*": noisy((60, 54, 50), var=6, ao=False)})
        bones.append(bone("sootMark", "head", (0, 0, 0), cubes=[soot1]))
        soot2 = cube(tex, (-bw * 0.30, info["body_y1"] - 2.4, -bz / 2 - 0.02), (bw * 0.55, 1.6, 0.05),
                    {"*": noisy((70, 64, 58), var=6, ao=False)})
        bones.append(bone("sootChest", "body", (0, 0, 0), cubes=[soot2]))

        # luva so na mao dominante (assimetria)
        glove = cube(tex, (-info["bw"] / 2 - info["aw"] - 0.1, info["arm_y0"] - 0.2, -info["az"] / 2 - 0.1),
                    (info["aw"] + 0.2, 2.2, info["az"] + 0.2), {"*": noisy((92, 64, 42), var=10)})
        bones.append(bone("glove", "rightArm", (0, 0, 0), cubes=[glove]))

        # avental curto de couro de forja
        apron = cube(tex, (-bw * 0.38, info["body_y0"] + 0.3, -bz / 2 - 0.08), (bw * 0.76, bh * 0.6, 0.35),
                    {"*": combine(noisy((96, 70, 48), var=10), stitches(rows=1))})
        bones.append(bone("forgeApron", "body", (0, 0, 0), cubes=[apron]))

        # martelo pequeno preso ao cinto
        hammer_handle = cube(tex, (-bw / 2 - 0.9, info["body_y0"] + bh * 0.1, -0.4), (0.5, 2.6, 0.5), {"*": noisy((90, 68, 46), var=8)})
        hammer_head = cube(tex, (-bw / 2 - 1.5, info["body_y0"] + bh * 0.1 + 2.2, -0.9), (1.7, 1.0, 1.0), {"*": noisy((110, 112, 118), var=8, ao=False)})
        bones.append(bone("hammerHandle", "body", (0, 0, 0), cubes=[hammer_handle]))
        bones.append(bone("hammerHead", "body", (0, 0, 0), cubes=[hammer_head]))

        return tex, bones, info

    return _build_with_square_tex(_build) + (name,)


def build_herdeiro_r5():
    """Capita Aurelio -- a guarda: ombreiras assimetricas, peitoral de ferro,
    capa so no ombro direito, elmo aberto, escudo nas costas, lanca alta."""
    name = "herdeiro_r5"

    def _build():
        skin = (200, 148, 108)
        hair_c = (54, 40, 28)
        face = dict(iris=(70, 54, 40), pupil=(26, 18, 14), brow=(55, 42, 32),
                    sclera=(246, 240, 230), mouth=(130, 68, 60))
        cloth = (91, 67, 48)
        iron = (154, 156, 162)
        iron_sh = (107, 109, 114)
        cape_c = (91, 46, 46)
        tex, bones, info = herdeiro_core_v2(
            name, hd=(8, 8, 8), bd=(9, 12.5, 4.8), ad=(4.3, 12.5, 4.3), ld=(4.3, 12.5, 4.3),
            skin=skin, hair_c=hair_c, face=face, cloth=cloth, leg_c=(74, 60, 46),
            trim_c=iron_sh, cuff_c=(60, 46, 34), pad_c=iron_sh, buckle_c=(150, 128, 70),
        )
        hw, hh, hz = info["hw"], info["hh"], info["hz"]
        bw, bh, bz = info["bw"], info["bh"], info["bz"]

        # cicatriz sobre a sobrancelha esquerda
        scar = cube(tex, (hw * 0.08, info["head_y1"] - hh * 0.42, -hz / 2 - 0.1), (hw * 0.18, 0.1, 0.08),
                   {"*": noisy(_lighten(skin, 40), var=0, ao=False)}, rotation=(0, 0, 22))
        bones.append(bone("scarBrow", "head", (0, 0, 0), cubes=[scar]))

        # elmo aberto (aro, sem cobrir o rosto)
        helm_band = cube(tex, (-hw * 0.52, info["head_y1"] - hh * 0.18, -hz * 0.52), (hw * 1.04, hh * 0.18, hz * 1.04),
                        {"*": plate_seams(iron, cols=1, rows=1)})
        helm_top = cube(tex, (-hw * 0.4, info["head_y1"] + hh * 0.0, -hz * 0.4), (hw * 0.8, hh * 0.25, hz * 0.8),
                       {"*": noisy(iron, var=8, ao=False)})
        bones.append(bone("helmBand", "head", (0, 0, 0), cubes=[helm_band]))
        bones.append(bone("helmTop", "head", (0, 0, 0), cubes=[helm_top]))

        # peitoral de ferro (placa unica)
        chest = cube(tex, (-bw * 0.42, info["body_y0"] + bh * 0.12, -bz / 2 - 0.1), (bw * 0.84, bh * 0.82, 0.3),
                    {"*": plate_seams(iron, cols=2, rows=3)})
        bones.append(bone("breastplate", "body", (0, 0, 0), cubes=[chest]))

        # ombreiras assimetricas (direita maior)
        shoulder_r = cube(tex, (-bw / 2 - 1.4, info["body_y1"] - 2.3, -bz * 0.5), (1.6, 1.4, bz), {"*": plate_seams(iron, cols=1, rows=1)})
        shoulder_l = cube(tex, (bw / 2 - 0.2, info["body_y1"] - 1.9, -bz * 0.45), (1.0, 1.0, bz * 0.9), {"*": noisy(cloth, var=10)})
        bones.append(bone("shoulderPlateR", "rightArm", (0, 0, 0), cubes=[shoulder_r]))
        bones.append(bone("shoulderPadL", "leftArm", (0, 0, 0), cubes=[shoulder_l]))

        # capa curta so no ombro direito (assimetria clara)
        cape = cube(tex, (-bw * 0.5, info["body_y1"] - 4.0, bz * 0.3), (bw * 0.46, bh * 0.85, 0.4),
                   {"*": combine(noisy(cape_c, var=12), stitches(rows=2))},
                   pivot=(-bw * 0.3, info["body_y1"], bz * 0.3), rotation=(10, 0, -6))
        bones.append(bone("capeShoulderR", "body", (0, 0, 0), cubes=[cape]))

        # cinto com adaga
        dagger_handle = cube(tex, (bw * 0.28, info["body_y0"] + bh * 0.1, -bz / 2 - 0.4), (0.5, 1.2, 0.5), {"*": noisy((70, 54, 38), var=6)})
        dagger_blade = cube(tex, (bw * 0.26, info["body_y0"] + bh * 0.1 - 1.4, -bz / 2 - 0.4), (0.9, 1.4, 0.3), {"*": noisy((190, 192, 198), var=6, ao=False)})
        bones.append(bone("daggerHandle", "body", (0, 0, 0), cubes=[dagger_handle]))
        bones.append(bone("daggerBlade", "body", (0, 0, 0), cubes=[dagger_blade]))

        # escudo redondo nas costas
        shield = cube(tex, (-5.2, info["body_y0"] + bh * 0.3, bz / 2 + 0.1), (10.4, 10.4, 1.0),
                     {"*": combine(noisy((112, 84, 56), var=12), buckle(iron, _lighten(iron, 40)))})
        bones.append(bone("shieldBack", "body", (0, 0, 0), cubes=[shield]))

        # lanca alta (ultrapassa a cabeca)
        spear_shaft = cube(tex, (-0.5, 0, -0.5), (1.0, 38, 1.0), {"*": noisy((96, 74, 50), var=10)})
        spear_grip = cube(tex, (-0.6, 14, -0.6), (1.2, 2.0, 1.2), {"*": noisy((60, 48, 34), var=6, ao=False)})
        spear_tip = cube(tex, (-1.0, 37, -1.0), (2.0, 3.6, 2.0), {"*": noisy((194, 196, 202), var=8, ao=False)})
        bones.append(bone("spear", "rightArm", (info["bw"] / 2 + 1.8, info["arm_y0"], 0), cubes=[spear_shaft, spear_grip]))
        bones.append(bone("spearTip", "spear", (0, 37, 0), cubes=[spear_tip]))

        return tex, bones, info

    return _build_with_square_tex(_build) + (name,)


BUILDERS = [build_herdeiro_r0, build_herdeiro_r1, build_herdeiro_r2,
            build_herdeiro_r3, build_herdeiro_r4, build_herdeiro_r5]


def build_one(build_fn):
    tex, bones, info, name = build_fn()
    arr = tex.render()
    color_img = Image.fromarray(arr, "RGBA")
    glow_img = Image.fromarray(tex.last_glow, "RGBA")
    tw, th = color_img.size
    mer_img = bbgen.mer_from_glow(glow_img, tw, th)
    geo_ident = f"geometry.fendas.npc_{name}"
    model_name = f"npc_{name}"
    bbmodel = npc_bones_to_bbmodel(bones, tw, th, color_img, glow_img, mer_img, model_name, geo_ident)
    bbgen.save_bbmodel(OUT_DIR / f"{model_name}.bbmodel", bbmodel)
    bbgen.save_textures(TEX_DIR, model_name, color_img, glow_img, mer_img)
    bbgen.write_manifest(
        OUT_DIR / f"{model_name}.json",
        entity=model_name, geometry_identifier=geo_ident, animations=[],
        color=f"npc/{name}", glow=f"npc/{name}_glow", mer=f"npc/{name}_mer",
        generator="art_npcs",
    )
    cubes = count_cubes(bones)
    return name, cubes, (tw, th)


def main():
    for fn in BUILDERS:
        name, cubes, size = build_one(fn)
        print(f"{name}: {cubes} cubos, textura {size[0]}x{size[1]}")


if __name__ == "__main__":
    main()
