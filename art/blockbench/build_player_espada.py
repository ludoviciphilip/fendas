"""Golpes comuns da espada longa (v0.13.2) -> art/blockbench/player_anims_espada.bbmodel.
Cada chave diz a direção do braço e da lâmina (direita, cima, frente) em relação ao quadril; os ângulos saem por busca.
O corpo inteiro participa: quadril (root), tronco, pernas e passo. A lâmina e o braço usam o encaixe medido em vídeo
(addon/scripts/lamina.py), que inclui o que o Minecraft soma por cima.
Rodar: /usr/bin/python3 art/blockbench/build_player_espada.py  e depois o build."""
import json, math, sys, uuid
from pathlib import Path
import numpy as np

W = str(Path(__file__).resolve().parents[2])
sys.path.insert(0, W + "/addon/scripts")
import anim_eval as ae
from lamina import ADIANTA, LAMINA, SEGURA, padrao

BB = W + "/art/blockbench/player_anims_espada.bbmodel"
GUARD = {"rightArm": [-50, 20, 0], "rightItem": [40, 3, 0], "leftArm": [-25, -15, 0], "body": [0, 10, 0],
         "head": [0, 0, 0], "rightLeg": [0, 0, 0], "leftLeg": [0, 0, 0]}
NAMES = ("s_c1", "s_c2", "s_c3", "s_fin", "s_heavy")


def model(v):  # (direita, cima, frente) -> espaço do modelo
    v = np.array([-v[0], v[1], -v[2]], float)
    return v / np.linalg.norm(v)


def game(v):
    """anim_eval espelha rotação Y/Z em relação ao jogo (+y = direita); aqui desfaz."""
    return [v[0], -v[1], -v[2]]


def vecs(pose):
    pose = {**pose}
    if "rightArm" in pose:
        pose["rightArm"] = [pose["rightArm"][0] + SEGURA, *pose["rightArm"][1:]]
    p = {k: (game(v), None) for k, v in pose.items()}
    c = {}
    M, T = ae.world_tf("rightItem", p, c)
    blade = M @ LAMINA
    A, Ta = ae.world_tf("rightArm", p, c)
    arm = A @ (np.array([-6, 12, 0.0]) - np.array([-5, 22, 0.0]))
    L, _ = ae.world_tf("leftArm", p, c)
    left = L @ (np.array([6, 12, 0.0]) - np.array([5, 22, 0.0]))
    return arm / np.linalg.norm(arm), blade, left / np.linalg.norm(left)


def search(x0, lo, hi, cost, seed=1):
    rng = np.random.default_rng(seed)
    lo, hi = np.array(lo, float), np.array(hi, float)
    best, bc = None, 1e9
    starts = [np.clip(x0, lo, hi)] + [rng.uniform(lo, hi) for _ in range(14)]
    for s in starts:
        x = s.copy(); c = cost(x); step = 40.0
        while step > 0.6:
            moved = False
            for i in range(len(x)):
                for d in (step, -step):
                    y = x.copy(); y[i] = min(hi[i], max(lo[i], y[i] + d))
                    cy = cost(y)
                    if cy < c - 1e-7:
                        x, c, moved = y, cy, True
                        break
            if not moved:
                step *= 0.5
        if c < bc:
            best, bc = x, c
    return best


def solve(body, arm_t, blade_t, left_t, prev):
    at, bt, lt = model(arm_t), model(blade_t), model(left_t)
    base = {"body": body}

    def cr(x):
        a, b, _ = vecs({**base, "rightArm": list(x[:3]), "rightItem": [x[3], x[4], 0]})
        reg = np.sum(((x[:3] - prev["rightArm"]) / 180) ** 2) + np.sum(((x[3:] - prev["rightItem"][:2]) / 180) ** 2)
        return 2 * np.sum((a - at) ** 2) + np.sum((b - bt) ** 2) + 0.2 * reg + 0.02 * (x[2] / 30) ** 2
    x0 = np.array(list(prev["rightArm"]) + list(prev["rightItem"][:2]), float)
    xhi = 0 if arm_t[2] > 0.3 else 50
    r = search(x0, [-135, -100, -40, -35, -45], [xhi, 100, 40, 105, 45], cr)

    def cl(x):
        _, _, l = vecs({**base, "leftArm": list(x)})
        return np.sum((l - lt) ** 2) + 0.08 * np.sum(((x - prev["leftArm"]) / 180) ** 2)
    l = search(np.array(prev["leftArm"], float), [-140, -90, -40], [55, 80, 40], cl)
    return [round(float(v), 1) for v in r[:3]], [round(float(r[3]), 1), round(float(r[4]), 1), 0.0], [round(float(v), 1) for v in l]


def positions(pose, zoff=0.0):
    """pos do body (quadril preso apesar da inclinação) e do root (pé mais baixo no chão)."""
    c = {}
    hip = np.array([0, 12, 0.0])
    M, T = ae.world_tf("body", {"body": (game(pose["body"]), None)}, c)
    d = hip - (M @ hip + T)
    body_pos = [0.0, round(float(d[1]), 2), round(float(d[2]), 2)]
    lows = []
    for name, sx in (("rightLeg", -1.9), ("leftLeg", 1.9)):
        M, T = ae.world_tf(name, {name: (game(pose[name]), None)}, {})
        lows.append(min(float((M @ np.array([sx + dx, 0, dz]) + T)[1]) for dx in (-2, 2) for dz in (-2, 2)))
    # os dois pés no chão: o corpo desce pela média e cada perna corrige o resto (sem joelho no esqueleto)
    ny = -sum(lows) / 2
    pose["_rl"], pose["_ll"] = ([0.0, round(-lows[i] - ny, 2), 0.0] for i in (0, 1))
    return body_pos, [0.0, round(ny, 2), round(zoff, 2)]


def key(t, body, root, arm, blade, left, rl, ll, z, y, prev):
    ra, ri, la = solve(body, arm, blade, left, prev)
    olha = body[1] + (root if abs(root) < 60 else 0)
    head = [round(max(-20, min(14, -0.6 * body[0])), 1), round(max(-50, min(50, -0.75 * olha)), 1), 0]
    p = {"rightArm": ra, "rightItem": ri, "leftArm": la, "body": list(body), "head": head, "rightLeg": rl, "leftLeg": ll}
    p["_bp"], p["_rp"] = positions(p, z)
    p["_rp"][1] = round(p["_rp"][1] + y, 2)
    p["_rr"] = [0, root, 0]
    return p


def guard_key():
    p = dict(GUARD)
    for k in ("_bp", "_rp", "_rl", "_ll", "_rr"):
        p[k] = [0, 0, 0]
    return p


def build(rows):
    out, prev = [], GUARD
    for r in rows:
        p = guard_key() if r[1] == "guard" else key(*r, prev)
        out.append((r[0], p)); prev = p
    return out


def clips():
    c = {}
    # t, tronco [inclina, gira, tomba], quadril, braço, lâmina, braço esq, perna dir, perna esq, z (- = frente), y (pulo)
    # 1: diagonal de cima, da direita para a esquerda
    c["s_c1"] = (0.55, "once", build([
        (0.00, "guard"),
        (0.11, [-6, 36, 0], 14, (.62, .62, -.1), (.3, .8, -.5), (-.35, -.3, .88), [16, 0, 4], [-14, 0, -3], 1.0, 0),
        (0.19, [6, 6, 0], 2, (.45, .35, .8), (.5, .45, .74), (-.6, -.4, .6), [26, 0, 5], [-32, 0, -4], -1.0, 0),
        (0.25, [13, -24, 0], -10, (.0, -.15, .98), (-.3, -.2, .93), (-.65, -.55, -.3), [32, 0, 6], [-38, 0, -5], -2.4, 0),
        (0.33, [15, -40, 0], -17, (-.5, -.5, .7), (-.88, -.4, .2), (-.6, -.55, -.55), [34, 0, 6], [-38, 0, -5], -2.8, 0),
        (0.42, [9, -26, 0], -11, (-.35, -.6, .7), (-.75, -.25, .6), (-.5, -.7, -.3), [22, 0, 4], [-26, 0, -3], -1.8, 0),
        (0.55, "guard"),
    ]))
    # 2: revés, da esquerda para a direita, subindo; já nasce onde o primeiro termina
    c["s_c2"] = (0.52, "once", build([
        (0.00, [12, -38, 0], -14, (-.5, -.4, .75), (-.88, -.3, .3), (-.6, -.55, -.5), [28, 0, 5], [-32, 0, -4], -1.6, 0),
        (0.10, [10, -48, 0], -20, (-.68, -.25, .65), (-.9, -.05, -.4), (-.5, -.6, -.6), [20, 0, 4], [-24, 0, -4], -.6, 0),
        (0.18, [8, -8, 0], -4, (-.1, .0, 1), (-.35, .1, .93), (-.6, -.6, .1), [-14, 0, 4], [18, 0, -4], -1.4, 0),
        (0.25, [7, 22, 0], 9, (.4, .12, .9), (.42, .25, .87), (-.7, -.55, .35), [-34, 0, 5], [30, 0, -6], -2.6, 0),
        (0.33, [2, 42, 0], 18, (.8, .3, .5), (.9, .42, -.05), (-.6, -.5, .6), [-36, 0, 5], [32, 0, -6], -2.8, 0),
        (0.41, [2, 28, 0], 11, (.6, -.1, .75), (.75, .45, .45), (-.5, -.6, .6), [-22, 0, 4], [20, 0, -4], -1.6, 0),
        (0.52, "guard"),
    ]))
    # 3: machadada de cima com o peso do corpo
    c["s_c3"] = (0.52, "once", build([
        (0.00, [-2, 34, 0], 14, (.65, .5, .5), (.6, .75, -.2), (-.5, -.2, .8), [-24, 0, 4], [22, 0, -5], -1.6, 0),
        (0.11, [-15, 14, 0], 6, (.2, .95, .1), (.05, .5, -.86), (-.1, .75, .65), [12, 0, 4], [-30, 0, -4], .6, 1.2),
        (0.19, [4, 2, 0], 0, (.12, .7, .7), (.02, .85, .5), (-.2, .4, .9), [26, 0, 6], [-44, 0, -5], -1.8, .6),
        (0.25, [27, -8, 0], -5, (.0, -.1, .99), (-.05, -.05, 1), (-.35, -.4, .8), [42, 0, 8], [-48, 0, -7], -3.4, 0),
        (0.33, [34, -11, 0], -7, (-.05, -.55, .83), (-.1, -.62, .78), (-.5, -.75, .3), [44, 0, 9], [-48, 0, -8], -3.6, 0),
        (0.41, [22, -4, 0], -3, (.05, -.6, .8), (-.05, -.35, .93), (-.45, -.8, .2), [28, 0, 6], [-32, 0, -5], -2.2, 0),
        (0.52, "guard"),
    ]))
    # finalizador: o corpo inteiro dá a volta (quadril, e não só o tronco) e a lâmina fecha o círculo na frente
    c["s_fin"] = (0.80, "once", build([
        (0.00, [14, 10, 0], 4, (.3, -.6, .75), (.4, .0, .9), (-.4, -.7, .4), [22, 0, 5], [-26, 0, -4], -1.4, 0),
        (0.12, [16, 42, 0], 34, (.85, -.2, .3), (.75, .05, -.65), (-.3, -.35, .85), [24, 0, 9], [-24, 0, -8], .4, -.6),
        (0.22, [9, 26, 0], -80, (.95, .02, .3), (.98, .05, .1), (-.85, -.1, .3), [-16, 0, 8], [26, 0, -8], -.6, 1.6),
        (0.32, [8, 22, 0], -215, (.95, .02, .3), (.98, .05, .15), (-.9, -.1, .2), [22, 0, 8], [-22, 0, -8], -1.4, 1.8),
        (0.42, [14, 2, 0], -345, (.35, -.05, .93), (.2, .0, .98), (-.8, -.4, -.1), [36, 0, 9], [-40, 0, -8], -2.8, 0),
        (0.50, [17, -34, 0], -378, (-.5, -.25, .83), (-.85, -.18, .5), (-.65, -.5, -.55), [40, 0, 9], [-44, 0, -8], -3.2, 0),
        (0.63, [12, -26, 0], -374, (-.4, -.5, .75), (-.8, -.2, .55), (-.6, -.6, -.4), [30, 0, 7], [-34, 0, -6], -2.4, 0),
        (0.80, "guard"),
    ]))
    # pesado: recua, ergue com as duas mãos e desaba para a frente
    c["s_heavy"] = (0.95, "once", build([
        (0.00, "guard"),
        (0.14, [-6, 32, 0], 16, (.6, .45, .5), (.5, .8, -.3), (-.1, .1, 1), [18, 0, 5], [-10, 0, -4], 1.6, 0),
        (0.30, [-19, 24, 0], 14, (.3, .93, -.15), (.1, .15, -.98), (.0, .85, .5), [20, 0, 7], [-34, 0, -5], 2.4, .8),
        (0.38, [-4, 8, 0], 3, (.15, .85, .5), (.03, .95, .2), (-.05, .6, .8), [28, 0, 8], [-50, 0, -6], -1.2, 1.0),
        (0.45, [28, -10, 0], -7, (.0, -.05, .99), (-.05, .0, 1), (-.15, -.2, .97), [46, 0, 10], [-52, 0, -9], -4.0, 0),
        (0.54, [40, -15, 0], -10, (-.05, -.6, .8), (-.1, -.7, .7), (-.2, -.75, .6), [48, 0, 10], [-52, 0, -9], -4.4, 0),
        (0.70, [37, -13, 0], -9, (-.05, -.62, .78), (-.1, -.68, .73), (-.25, -.8, .5), [44, 0, 9], [-48, 0, -8], -4.0, 0),
        (0.95, "guard"),
    ]))
    return c


def denso(track, bone, L):
    """O Minecraft soma o golpe padrão nos primeiros 0,3 s; aqui ele é descontado, com chaves a cada 0,02 s nesse trecho."""
    tr = {str(k["time"]): {"post": [float(k["data_points"][0][a]) for a in "xyz"], "lerp_mode": "catmullrom"} for k in track}
    ts = sorted({round(i * .02, 2) for i in range(16)} | {k["time"] for k in track if k["time"] > .3})
    out = []
    for i, t in enumerate(ts):
        v = list(ae.track(tr, t))
        ax, ay, by = padrao((t + ADIANTA) / .3)
        d = {"rightArm": (ax, ay, 0), "leftArm": (ax / 3, 0, 0), "body": (0, by, 0)}[bone]
        out.append({**track[0], "data_points": [{a: str(round(x - y, 2)) for a, x, y in zip("xyz", v, d)}], "time": t,
                    "uuid": str(uuid.uuid5(uuid.NAMESPACE_URL, track[0]["uuid"] + str(i))), "interpolation": "linear" if t < .3 or i == len(ts) - 1 else "catmullrom"})
    return out


def write(c):
    d = json.load(open(BB))
    groups = {g["name"]: g["uuid"] for g in d["groups"]}
    d["animations"] = [a for a in d["animations"] if a["name"] not in NAMES]
    for name in NAMES:
        L, loop, keys = c[name]
        an = {}

        def track(bone, ch, getter):
            kfs = []
            for i, (t, p) in enumerate(keys):
                v = getter(p)
                kfs.append({"channel": ch, "data_points": [{a: str(float(x)) for a, x in zip("xyz", v)}],
                            "uuid": str(uuid.uuid5(uuid.NAMESPACE_URL, f"{name}/{bone}/{ch}/{i}")), "time": t,
                            "interpolation": "linear" if i in (0, len(keys) - 1) else "catmullrom", "color": -1})
            an.setdefault(groups[bone], {"name": bone, "type": "bone", "keyframes": []})["keyframes"] += kfs

        for bone in ("rightArm", "rightItem", "leftArm", "body", "head", "rightLeg", "leftLeg"):
            track(bone, "rotation", lambda p, b=bone: p[b])
        for b in ("rightArm", "leftArm", "body"):
            if loop == "once": an[groups[b]]["keyframes"] = denso(an[groups[b]]["keyframes"], b, L)
        track("body", "position", lambda p: p["_bp"])
        track("root", "position", lambda p: p["_rp"])
        track("root", "rotation", lambda p: p["_rr"])
        if name in ("s_fin", "a_fin", "h_charged", "m_charged", "s_arte", "sp_arte", "arte_giro", "arte_lua", "h_nevasca"):  # depois da volta, -374 vira -14 no mesmo instante: nada muda na tela e o fim não desenrola o giro
            q = [k for k in an[groups["root"]]["keyframes"] if k["channel"] == "rotation"]
            q[-2]["data_points"] = [{"x": "0.0", "y": str(float(keys[-2][1]["_rr"][1])), "z": "0.0"}, {"x": "0.0", "y": str(float(keys[-2][1]["_rr"][1] + 360 * round(-keys[-2][1]["_rr"][1] / 360))), "z": "0.0"}]
            for k in q:
                k["interpolation"] = "linear"
        track("rightLeg", "position", lambda p: p["_rl"])
        track("leftLeg", "position", lambda p: p["_ll"])
        d["animations"].append({"uuid": str(uuid.uuid5(uuid.NAMESPACE_URL, name)), "name": name, "loop": loop,
                                "length": L, "snapping": 100, "override": False, "selected": False,
                                "anim_time_update": "", "blend_weight": "", "start_delay": "", "loop_delay": "",
                                "animators": an})
    open(BB, "w").write(json.dumps(d, indent=2, ensure_ascii=False) + ("\n" if open(BB).read().endswith("\n") else ""))


if __name__ == "__main__":
    c = clips()
    write(c)
    print("clipes:", ", ".join(c))
