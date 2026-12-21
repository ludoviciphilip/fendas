#!/usr/bin/env python3
"""bbgen.py -- ferramenta de apoio (NAO roda no build.sh, NAO escreve em
addon/RP|BP) para converter uma geometria construida com art_mobs.Geo/Atlas
(+ animacoes no formato bedrock de anim_lib/art_enemies) num `.bbmodel`
real que o blockbench-mcp-plugin headless consegue abrir/exportar.

Reusa deliberadamente o MESMO toolkit de pintura/packer/anim ja usado pelos
geradores proceduraris (art_mobs.Geo/Atlas, anim_lib.weighted_action_bones via
art_enemies.make_action_anim/make_death_anim/make_idle_move) para herdar a
qualidade (shelf-packer com UV explicito por face, 3-4 tons, catmullrom com
antecipacao/overshoot/assentamento) em vez de reimplementar do zero.
"""
import base64
import importlib.util
import io
import json
import math
import uuid as uuidlib
from pathlib import Path

from PIL import Image

_HERE = Path(__file__).resolve().parent
_ADDON_SCRIPTS = _HERE.parent.parent / "addon" / "scripts"
import sys as _sys
if str(_ADDON_SCRIPTS) not in _sys.path:
    _sys.path.insert(0, str(_ADDON_SCRIPTS))


def _load(modname, filename):
    spec = importlib.util.spec_from_file_location(modname, _ADDON_SCRIPTS / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


art_mobs = _load("art_mobs_bbgen", "art_mobs.py")
anim_lib = _load("anim_lib_bbgen", "anim_lib.py")
art_enemies = _load("art_enemies_bbgen", "art_mobs.py" if False else "art_enemies.py")

Geo = art_mobs.Geo
Atlas = art_mobs.Atlas
make_action_anim = art_enemies.make_action_anim
make_death_anim = art_enemies.make_death_anim


def new_uuid():
    return str(uuidlib.uuid4())


def png_data_url(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def mer_from_glow(glow_img, tw, th):
    mer = Image.new("RGB", (tw, th), (0, 0, 170))
    gp = glow_img.load()
    mp = mer.load()
    for y in range(th):
        for x in range(tw):
            _, _, _, a = gp[x, y]
            mp[x, y] = (0, a, 170)
    return mer


FACE_ORDER = ("north", "south", "east", "west", "up", "down")


def _face_rects(u, v, wd, hgt, dep):
    return {
        "up": (u + dep, v, wd, dep), "down": (u + dep + wd, v, wd, dep),
        "east": (u, v + dep, dep, hgt), "north": (u + dep, v + dep, wd, hgt),
        "west": (u + dep + wd, v + dep, dep, hgt), "south": (u + 2 * dep + wd, v + dep, wd, hgt),
    }


def _bbox_center(origin, size):
    return [round(origin[i] + size[i] / 2.0, 3) for i in range(3)]


def geo_to_bbmodel(geo, tw, th, color_img, glow_img, mer_img, model_name, animations,
                    visible_box=None):
    """geo: art_mobs.Geo instance (ja' com .bone()/.cube() chamados).
    animations: {short_name: {"loop": bool|"once"|"loop"|"hold", "animation_length": float,
                               "bones": {bonename: {"rotation":{...}, "position":{...}}}}}
                 (mesmo dict que make_action_anim/make_death_anim/custom retornam).
    """
    name_uuid = {}
    groups = []
    elements = []
    children_of = {}  # bonename -> [child bonenames]
    order = []
    for b in geo.bones:
        bu = new_uuid()
        name_uuid[b["name"]] = bu
        order.append(b["name"])
        parent = b.get("parent")
        children_of.setdefault(parent, []).append(b["name"])
        groups.append({
            "uuid": bu, "name": b["name"], "origin": list(b["pivot"]),
            "rotation": list(b.get("rotation", [0, 0, 0])), "export": True,
            "visibility": True, "mirror_uv": False, "reset": False, "color": 0,
            "autouv": 0, "shade": True, "locked": False,
        })

    bone_elem_uuids = {name: [] for name in name_uuid}
    for b in geo.bones:
        for i, c in enumerate(b["cubes"]):
            eu = new_uuid()
            origin = c["origin"]
            size = c["size"]
            to = [round(origin[j] + size[j], 3) for j in range(3)]
            wdi, hgti, depi = (max(1, int(round(size[0]))), max(1, int(round(size[1]))),
                               max(1, int(round(size[2]))))
            u, v = c["uv"]
            rects = _face_rects(u, v, wdi, hgti, depi)
            faces = {}
            for face in FACE_ORDER:
                x0, y0, ww, hh = rects[face]
                faces[face] = {"uv": [x0, y0, x0 + ww, y0 + hh], "texture": 0}
            elem = {
                "uuid": eu, "name": f"{b['name']}_{i}", "origin": c.get("pivot", _bbox_center(origin, size)),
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
            "uuid": new_uuid(), "name": f"{model_name}{'' if nm == 'color' else '_' + nm}",
            "source": png_data_url(img), "path": "", "width": tw, "height": th,
            "uv_width": tw, "uv_height": th, "folder": "", "namespace": "", "id": str(idx),
            "particle": False, "use_as_default": idx == 0, "layers_enabled": False,
            "sync_to_project": "", "render_mode": "default", "render_sides": "auto",
            "frame_time": 1, "frame_order_type": "loop", "frame_order": "",
            "frame_interpolate": False, "visible": True, "internal": True, "saved": False,
            "relative_path": "",
        })

    bb_animations = []
    for short, clip in animations.items():
        au = new_uuid()
        animators = {}
        for bonename, tracks in clip["bones"].items():
            bu = name_uuid.get(bonename)
            if bu is None:
                continue
            keyframes = []
            for channel, track in tracks.items():
                keyframes.extend(_track_to_keyframes(track, channel))
            if keyframes:
                animators[bu] = {"name": bonename, "type": "bone", "keyframes": keyframes}
        loopval = clip.get("loop", False)
        loopstr = {"True": "loop", "False": "once"}.get(str(loopval), loopval if loopval in ("once", "loop", "hold") else "once")
        bb_animations.append({
            "uuid": au, "name": short, "loop": loopstr, "length": clip["animation_length"],
            "snapping": 24, "override": False, "selected": False, "anim_time_update": "",
            "blend_weight": "", "start_delay": "", "loop_delay": "", "animators": animators,
        })

    vb = visible_box or (geo.vis_w, geo.vis_h, list(geo.vis_off))
    bbmodel = {
        "meta": {"format_version": "5.0", "model_format": "bedrock", "box_uv": False},
        "name": model_name,
        "model_identifier": geo.ident,
        "visible_box": [vb[0], vb[1], vb[2][2] if isinstance(vb[2], (list, tuple)) else vb[2]],
        "resolution": {"width": tw, "height": th},
        "elements": elements,
        "groups": [],
        "outliner": outliner,
        "textures": textures,
        "animations": bb_animations,
    }
    # Blockbench bedrock format keeps `groups` empty at top-level when groups
    # are represented inline in `outliner`; mirror devorador_selva's layout by
    # keeping a flat `groups` metadata list too (some tool versions read it).
    bbmodel["groups"] = groups
    return bbmodel


def _track_to_keyframes(track, channel):
    if isinstance(track, list):
        return []  # flat zero track, nothing to animate on this channel
    out = []
    for time_str, val in track.items():
        t = float(time_str)
        if isinstance(val, dict):
            vec = val["post"]
            interp = val.get("lerp_mode", "linear")
        else:
            vec = val
            interp = "linear"
        out.append({
            "uuid": new_uuid(), "channel": channel, "time": round(t, 4),
            "data_points": [{"x": str(vec[0]), "y": str(vec[1]), "z": str(vec[2])}],
            "interpolation": interp, "color": -1,
        })
    out.sort(key=lambda k: k["time"])
    return out


def sine_bone_track(axes, period, n=8, phase=0.0):
    """axes: {"rotation": (xpeak,ypeak,zpeak)} ou {"position": (...)}; retorna
    track no formato bedrock (compativel com _track_to_keyframes) para um
    ciclo de idle/move senoidal suave (mesma tecnica usada pelos .bbmodel
    ja' convertidos a mao: amostra N pontos/periodo, catmullrom, fecha em 0).
    `phase` (0..1, fração do período): atraso de fase para movimento secundário
    -- ponta de asa/cabelo "chegando atrasado" em relação ao bone pai, mesma
    amplitude/período mas senoide deslocada (emula follow_through em loops)."""
    out = {}
    for channel, peaks in axes.items():
        pts = []
        for i in range(n + 1):
            t = period * i / n
            ang = 2 * math.pi * (i / n - phase)
            vec = [peaks[a] * math.sin(ang) for a in range(3)]
            pts.append((round(t, 4), vec))
        out[channel] = anim_lib.track_from_points(pts)
    return out


def save_bbmodel(path: Path, bbmodel: dict):
    path.write_text(json.dumps(bbmodel, indent=2, ensure_ascii=False))


def save_textures(outdir: Path, model_name: str, color_img, glow_img, mer_img):
    outdir.mkdir(parents=True, exist_ok=True)
    color_img.save(outdir / f"{model_name}.png")
    glow_img.save(outdir / f"{model_name}_glow.png")
    mer_img.save(outdir / f"{model_name}_mer.png")


def write_manifest(path: Path, entity, geometry_identifier, animations, color, glow, mer,
                    generator="art_bestiario"):
    path.write_text(json.dumps({
        "entity": entity, "generator": generator, "geometry_identifier": geometry_identifier,
        "animations": animations,
        "textures": {"color": color, "glow": glow, "mer": mer},
    }, indent=2, ensure_ascii=False) + "\n")
