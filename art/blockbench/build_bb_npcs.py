#!/usr/bin/env python3
"""build_bb_npcs.py -- ferramenta local (NAO roda no build.sh, NAO escreve em
addon/RP|BP) que converte os builders de NPC de raca/papel ja existentes em
addon/scripts/art_npcs.py (build_herdeiro_r0..r5, build_feerico_r0..r5) em
.bbmodel reais para o blockbench-mcp-plugin headless, seguindo a regra
"Blockbench e dono deste asset" (ver art/blockbench/README.md) estendida
para NPCs multi-geometria: um .bbmodel POR PAPEL (nao por entidade -- a
entidade fendas:npc e unica e compartilhada pelas 36 combinacoes
raca x papel).

Diferente de bbgen.py (que converte art_mobs.Geo/Atlas, com UV em BOX unico
por cubo), art_npcs.py usa a classe Tex: cada FACE do cubo e alocada e
pintada separadamente pelo shelf-packer (`tex.face(w,h,paint)` ->
{"uv":[x,y],"uv_size":[w,h]}), entao cada cubo carrega um dict de UV por
face (c["uv"][face]) em vez de um unico [u,v] de canto. Este script tem seu
proprio conversor de elementos (nao reusa bbgen.geo_to_bbmodel) por causa
dessa diferenca de layout; reusa, sim, bbgen.new_uuid/png_data_url/
save_bbmodel/save_textures/write_manifest.
"""
import importlib.util
import sys
from pathlib import Path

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


art_npcs = _load("art_npcs_bbnpc", "art_npcs.py")

OUT_DIR = HERE / "npc"
TEX_DIR = HERE / "textures"
OUT_DIR.mkdir(parents=True, exist_ok=True)
TEX_DIR.mkdir(parents=True, exist_ok=True)


def npc_bones_to_bbmodel(bones, tw, th, color_img, glow_img, mer_img, model_name, geo_ident):
    """Converte o formato de bones/cubes de art_npcs.py (UV por FACE, dict
    {face: {"uv":[x,y],"uv_size":[w,h]}}) num .bbmodel bedrock. Mantem os
    MESMOS nomes de bone (root/body/head/rightArm/leftArm/rightLeg/leftLeg
    + extras) para as animacoes compartilhadas (npc.animation.json)
    continuarem batendo."""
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


ROLE_ROSTER = {
    "herdeiro": [b.__name__ for b in art_npcs.HERDEIRO_BUILDERS],
    "feerico": [b.__name__ for b in art_npcs.FEERICO_BUILDERS],
}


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
    cubes = sum(len(b.get("cubes", [])) for b in bones)
    return name, cubes, (tw, th)


def main():
    races = sys.argv[1:] or list(ROLE_ROSTER.keys())
    builders_by_name = {b.__name__: b for b in art_npcs.HERDEIRO_BUILDERS + art_npcs.FEERICO_BUILDERS}
    for race in races:
        print(f"=== {race} ===")
        for fn_name in ROLE_ROSTER[race]:
            name, cubes, size = build_one(builders_by_name[fn_name])
            print(f"  {name}: {cubes} cubos, textura {size[0]}x{size[1]}")


if __name__ == "__main__":
    main()
