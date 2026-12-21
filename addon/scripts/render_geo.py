#!/usr/bin/python3
"""Renderiza uma prévia (ortográfica, 4 ângulos) de um modelo Bedrock .geo.json com textura box-UV.
Uso: render_geo.py modelo.geo.json textura.png saida.png [--pose anim.json:nome_da_animacao:tempo]
Serve para revisar modelos sem abrir o jogo. Aproximação: rotações de bone e de cubo, inflate, mirror, UV por face."""
import json, math, sys
import numpy as np
from PIL import Image, ImageDraw

def rot_matrix(rx, ry, rz):
    rx, ry, rz = map(math.radians, (rx, ry, rz))
    X = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]])
    Y = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]])
    Z = np.array([[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]])
    return Z @ Y @ X

def load(geo_path):
    g = json.load(open(geo_path))["minecraft:geometry"][0]
    d = g["description"]
    return g["bones"], d["texture_width"], d["texture_height"]

def eval_pose(anim_path, name, t):
    """avalia expressões numéricas simples de rotação (só constantes e math.sin/cos de query.life_time/anim_time)."""
    if not anim_path:
        return {}
    a = json.load(open(anim_path))["animations"][name]
    out = {}
    env = {"math": type("M", (), {"sin": lambda x: math.sin(math.radians(x)), "cos": lambda x: math.cos(math.radians(x)), "abs": abs, "clamp": lambda v, a, b: max(a, min(b, v))})}
    def ev(v):
        if isinstance(v, (int, float)):
            return v
        s = str(v).replace("query.life_time", str(t)).replace("query.anim_time", str(t)).replace("query.modified_distance_moved", str(t * 4)).replace("query.modified_move_speed", "1").replace("variable.attack_time", "0").replace("query.target_x_rotation", "0").replace("query.target_y_rotation", "0")
        s = s.replace("Math.", "math.")
        try:
            return float(eval(s, env))
        except Exception:
            return 0.0
    for bone, ch in a.get("bones", {}).items():
        r = ch.get("rotation")
        p = ch.get("position")
        if isinstance(r, dict):
            r = list(r.values())[0]
        if isinstance(p, dict):
            p = list(p.values())[0]
        out[bone] = ([ev(x) for x in r] if isinstance(r, list) else None, [ev(x) for x in p] if isinstance(p, list) else None)
    return out

def faces_of(bones, tw, th, pose):
    by = {b["name"]: b for b in bones}
    cache = {}

    def world(name):
        """retorna (M, T) tal que p_world = M @ p_local + T (coords do arquivo, x espelhado no final)"""
        if name in cache:
            return cache[name]
        b = by[name]
        piv = np.array(b.get("pivot", [0, 0, 0]), float)
        rot = list(b.get("rotation", [0, 0, 0]))
        off = np.zeros(3)
        if name in pose:
            pr, pp = pose[name]
            if pr:
                rot = [rot[i] + pr[i] for i in range(3)]
            if pp:
                off = np.array(pp, float)
        R = rot_matrix(-rot[0], -rot[1], rot[2])  # convenção bedrock (x espelhado)
        M = R
        T = piv - R @ piv + off
        if b.get("parent") and b["parent"] in by:
            PM, PT = world(b["parent"])
            M, T = PM @ M, PM @ T + PT
        cache[name] = (M, T)
        return cache[name]

    out = []
    for b in bones:
        M, T = world(b["name"])
        for c in b.get("cubes", []):
            o = np.array(c["origin"], float)
            s = np.array(c["size"], float)
            inf = c.get("inflate", 0)
            o = o - inf
            s2 = s + 2 * inf
            x0, y0, z0 = o
            x1, y1, z1 = o + s2
            corners = {
                "nwb": (x0, y0, z0), "neb": (x1, y0, z0), "nwt": (x0, y1, z0), "net": (x1, y1, z0),
                "swb": (x0, y0, z1), "seb": (x1, y0, z1), "swt": (x0, y1, z1), "set": (x1, y1, z1),
            }
            cr = c.get("rotation")
            cpv = np.array(c.get("pivot", [0, 0, 0]), float)
            CR = rot_matrix(-cr[0], -cr[1], cr[2]) if cr else np.eye(3)

            def P(k):
                p = np.array(corners[k], float)
                if cr:
                    p = CR @ (p - cpv) + cpv
                p = M @ p + T
                return np.array([-p[0], p[1], p[2]])  # espelha x (arquivo bedrock → mundo)

            w, h, d = s
            uv = c.get("uv", [0, 0])
            mirror = c.get("mirror", False)
            if isinstance(uv, dict):
                rects = {f: (v["uv"][0], v["uv"][1], v["uv_size"][0], v["uv_size"][1]) for f, v in uv.items()}
            else:
                u, v = uv
                w_, h_, d_ = math.floor(w), math.floor(h), math.floor(d)
                rects = {
                    "up": (u + d_, v, w_, d_), "down": (u + d_ + w_, v, w_, d_),
                    "east": (u, v + d_, d_, h_), "north": (u + d_, v + d_, w_, h_),
                    "west": (u + d_ + w_, v + d_, d_, h_), "south": (u + 2 * d_ + w_, v + d_, w_, h_),
                }
                if mirror:
                    rects["east"], rects["west"] = rects["west"], rects["east"]
            # cantos em ordem: topo-esq, topo-dir, baixo-esq (vistos de fora) — com x do arquivo (antes de espelhar)
            quads = {
                "north": ("net", "nwt", "neb"),
                "south": ("swt", "set", "swb"),
                "east": ("set", "net", "seb"),
                "west": ("nwt", "swt", "nwb"),
                "up": ("swt", "set", "nwt"),
                "down": ("nwb", "neb", "swb"),
            }
            for f, (a, bb, cc) in quads.items():
                if f not in rects:
                    continue
                out.append((f, P(a), P(bb), P(cc), rects[f], mirror))
    return out

def render(geo, tex, dst, pose=None, scale=10, views=(25, 145, 205, 325)):
    bones, tw, th = load(geo)
    img = Image.open(tex).convert("RGBA")
    if img.size != (tw, th):
        img = img.resize((tw, th), Image.NEAREST)
    fl = faces_of(bones, tw, th, pose or {})
    allp = np.array([p for f in fl for p in f[1:4]])
    lo, hi = allp.min(0), allp.max(0)
    size = int((np.linalg.norm(hi - lo) + 6) * scale)
    canv = Image.new("RGBA", (size * len(views), size + 30), (48, 52, 64, 255))
    dr = ImageDraw.Draw(canv)
    center = (lo + hi) / 2
    for vi, yaw in enumerate(views):
        R = rot_matrix(18, yaw, 0)
        light = np.array([0.4, 0.8, -0.45])
        light /= np.linalg.norm(light)
        items = []
        for f, a, b, c, rect, mirror in fl:
            A, B, C = [R @ (p - center) for p in (a, b, c)]
            n = np.cross(B - A, C - A)
            if np.linalg.norm(n) < 1e-9:
                continue
            n /= np.linalg.norm(n)
            if n[2] > 0:  # de costas para a câmera (câmera olha para +z)
                continue
            D = A + (B - A) + (C - A)
            depth = (A[2] + D[2]) / 2
            shade = 0.55 + 0.45 * max(0, float(np.dot(R.T @ n * -1, light) * -1 if False else np.dot((R.T @ n), light)))
            items.append((depth, A, B, C, rect, shade))
        items.sort(key=lambda x: -x[0])
        ox = vi * size + size / 2
        oy = size / 2 + 10
        for depth, A, B, C, (u, v, uw, vh), shade in items:
            uw_i, vh_i = int(abs(uw)), int(abs(vh))
            if uw_i == 0 or vh_i == 0:
                continue
            patch = img.crop((int(min(u, u + uw)), int(min(v, v + vh)), int(min(u, u + uw)) + uw_i, int(min(v, v + vh)) + vh_i))
            if uw < 0:
                patch = patch.transpose(Image.FLIP_LEFT_RIGHT)
            if vh < 0:
                patch = patch.transpose(Image.FLIP_TOP_BOTTOM)
            k = 8
            patch = patch.resize((uw_i * k, vh_i * k), Image.NEAREST)
            arr = np.array(patch).astype(float)
            arr[..., :3] *= shade
            patch = Image.fromarray(arr.clip(0, 255).astype("uint8"))
            sa = np.array([ox + A[0] * scale, oy - A[1] * scale])
            sb = np.array([ox + B[0] * scale, oy - B[1] * scale])
            sc = np.array([ox + C[0] * scale, oy - C[1] * scale])
            ex = (sb - sa) / patch.width
            ey = (sc - sa) / patch.height
            Mx = np.array([[ex[0], ey[0]], [ex[1], ey[1]]])
            if abs(np.linalg.det(Mx)) < 1e-9:
                continue
            inv = np.linalg.inv(Mx)
            pts = [sa, sb, sc, sb + sc - sa]
            bx0, by0 = np.floor(np.min(pts, 0)).astype(int)
            bx1, by1 = np.ceil(np.max(pts, 0)).astype(int)
            wbox, hbox = bx1 - bx0 + 1, by1 - by0 + 1
            if wbox <= 0 or hbox <= 0 or wbox > 4000 or hbox > 4000:
                continue
            off = np.array([bx0, by0]) - sa
            coeffs = (inv[0, 0], inv[0, 1], inv[0, 0] * off[0] + inv[0, 1] * off[1], inv[1, 0], inv[1, 1], inv[1, 0] * off[0] + inv[1, 1] * off[1])
            warped = patch.transform((wbox, hbox), Image.AFFINE, coeffs, resample=Image.NEAREST, fillcolor=(0, 0, 0, 0))
            canv.alpha_composite(warped, (int(bx0), int(by0)))
        dr.text((vi * size + 6, size + 12), f"yaw {yaw}", fill=(200, 200, 210, 255))
    canv.save(dst)
    return dst

if __name__ == "__main__":
    geo, tex, dst = sys.argv[1:4]
    pose = None
    if len(sys.argv) > 5 and sys.argv[4] == "--pose":
        ap, name, t = sys.argv[5].split(":")
        pose = eval_pose(ap, name, float(t))
    print(render(geo, tex, dst, pose))
