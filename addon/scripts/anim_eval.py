#!/usr/bin/python3
"""Avaliação simples das animações do jogador (v0.6): valores molang básicos + interpolação linear
(igual ao jogo para keyframes simples) + cinemática do esqueleto humanoide para achar a mão e a ponta da arma.

Usado por preview_anim.py (prévia) e gen_blade_paths.py (rastro que segue a lâmina de verdade)."""
import json, math, os, re
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
GEO = os.path.join(ROOT, "ref/vanilla_rp/models/entity/humanoid.custom.geo.json")
MODEL_SCALE = 0.9375 / 16  # px → blocos (o jogador é renderizado a 0,9375)

# lâmina no espaço do bone rightItem (mesma da prévia): cabo em (-6,12,-1), ponta em (-6,12,-15)
BLADE_BASE = np.array([-6.0, 12.0, -1.5])
BLADE_TIP = np.array([-6.0, 12.0, -15.0])
FIST = np.array([-6.0, 12.0, 0.0])


def molang(v, t):
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).replace("v.is_first_person ? 0.0 : ", "").replace("(this + 18.0)", "0").replace("-this", "-0").replace("this", "0").replace("query.anim_time", str(t)).replace("q.anim_time", str(t))
    s = s.replace("Math.", "math.")
    env = {"math": type("M", (), {"sin": staticmethod(lambda x: math.sin(math.radians(x))), "cos": staticmethod(lambda x: math.cos(math.radians(x))), "abs": abs})}
    try:
        return float(eval(s, env))
    except Exception:
        return 0.0


def track(tr, t):
    # v0.11.3: clipes do Blockbench usam keyframes {pre,post,lerp_mode} (catmullrom)
    if isinstance(tr, dict) and any(isinstance(v, dict) for v in tr.values()):
        import anim_lib
        return anim_lib.eval_keyframe_track(tr, t)
    if isinstance(tr, list):
        return [molang(x, t) for x in tr]
    ks = sorted(((float(k), v) for k, v in tr.items()), key=lambda x: x[0])
    if t <= ks[0][0]:
        return [molang(x, t) for x in ks[0][1]]
    for (t0, v0), (t1, v1) in zip(ks, ks[1:]):
        if t0 <= t <= t1:
            a = (t - t0) / ((t1 - t0) or 1)
            return [molang(x0, t) + (molang(x1, t) - molang(x0, t)) * a for x0, x1 in zip(v0, v1)]
    return [molang(x, t) for x in ks[-1][1]]


def pose_at(anim, t):
    out = {}
    for bone, ch in anim["bones"].items():
        r = track(ch["rotation"], t) if "rotation" in ch else None
        p = track(ch["position"], t) if "position" in ch else None
        out[bone] = (r, p)
    return out


def rot_matrix(rx, ry, rz):
    rx, ry, rz = map(math.radians, (rx, ry, rz))
    X = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]])
    Y = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]])
    Z = np.array([[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]])
    return Z @ Y @ X


_BONES = None


def bones():
    global _BONES
    if _BONES is None:
        g = json.load(open(GEO))["minecraft:geometry"][0]
        _BONES = {b["name"]: b for b in g["bones"]}
    return _BONES


def world_tf(name, pose, cache):
    if name in cache:
        return cache[name]
    b = bones()[name]
    piv = np.array(b.get("pivot", [0, 0, 0]), float)
    rot = list(b.get("rotation", [0, 0, 0]))
    off = np.zeros(3)
    # nomes de bone no jogo não diferenciam maiúsculas
    pr = pp = None
    for k, v in pose.items():
        if k.lower() == name.lower():
            pr, pp = v
    if pr:
        rot = [rot[i] + pr[i] for i in range(3)]
    if pp:
        off = np.array(pp, float)
    R = rot_matrix(-rot[0], -rot[1], rot[2])
    M, T = R, piv - R @ piv + off
    if b.get("parent"):
        PM, PT = world_tf(b["parent"], pose, cache)
        M, T = PM @ M, PM @ T + PT
    cache[name] = (M, T)
    return cache[name]


def to_rel(p):
    """modelo (px) → (direita, cima, frente) em blocos, relativo aos pés do jogador"""
    return [round(-p[0] * MODEL_SCALE * -1 * -1, 3) if False else round(-p[0] * MODEL_SCALE, 3), round(p[1] * MODEL_SCALE, 3), round(-p[2] * MODEL_SCALE, 3)]


def blade_at(anim, t):
    pose = pose_at(anim, t)
    cache = {}
    M, T = world_tf("rightItem", pose, cache)
    base = M @ BLADE_BASE + T
    tip = M @ BLADE_TIP + T
    return to_rel(base), to_rel(tip)
