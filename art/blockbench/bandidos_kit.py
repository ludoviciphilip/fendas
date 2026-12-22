"""Kit dos bandidos: pose por parâmetros (IK de braços/pernas), cozimento a 24 q/s, gravação e medições.

Modelo/pintura/empacotador vêm de build_dis_desbotados.py. Frente = -Z, direita do personagem = +X.
A pose de repouso da geometria é a guarda; o jogo SOMA idle/move aos clipes de ação, então idle é sutil.
"""
import base64
import io
import json
import math
import sys
import uuid
from pathlib import Path

sys.dont_write_bytecode = True
import build_dis_desbotados as D
from build_dis_desbotados import FACES, I3, Model, euler, frame, hexc, mmul, mt, mv, to_euler, unit
from PIL import Image

HERE = Path(__file__).resolve().parent
SIZE = 256
FPS = 24


def add(a, b, k=1.0):
    return [x + k * y for x, y in zip(a, b)]


def sub(a, b):
    return [x - y for x, y in zip(a, b)]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def lerp(a, b, k):
    return [x + (y - x) * k for x, y in zip(a, b)]


def rot(x=0, y=0, z=0):
    return euler((x, y, z))


# ================================================================ densidade do atlas
def face_px(c, f):
    """como D.face_px, mas cada cubo pode pedir menos px por unidade (faces cobertas/pano)."""
    ppu = c.get("ppu", D.PPU)
    dx, dy, dz = (c["to"][i] - c["frm"][i] for i in range(3))
    w, h = {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy), "up": (dx, dz), "down": (dx, dz)}[f]
    return max(1, round(w * ppu)), max(1, round(h * ppu))


D.face_px = face_px


# ================================================================ esqueleto
def rest_pole(a, j, c):
    """direção para onde a junta j sai da reta a-c."""
    u = unit(sub(c, a))
    v = sub(j, a)
    p = add(v, u, -dot(v, u))
    return unit(p) if dot(p, p) > 1e-6 else [0, 0, 1]


class Rig(Model):
    def __init__(self, stem):
        super().__init__(stem)
        self.limbs = {}

    def skeleton(self, hip, knee, ankle, neck, shoulder, elbow, hand):
        """pontos do lado direito (+X); o esquerdo é espelhado."""
        self.bone("root", None, (0, 0, 0))
        self.bone("body", "root", (0, hip[1], 0))
        self.bone("head", "body", neck)
        for side, s in (("right", 1), ("left", -1)):
            sh, el, ha, hp, kn, an = ([p[0] * s, p[1], p[2]] for p in (shoulder, elbow, hand, hip, knee, ankle))
            self.bone(f"{side}Arm", "body", sh, tip=el)
            self.bone(f"{side}Forearm", f"{side}Arm", el, tip=ha)
            self.bone(f"{side}Leg", "root", hp, tip=kn)
            self.bone(f"{side}Shin", f"{side}Leg", kn, tip=an)
            self.bone(f"{side}Foot", f"{side}Shin", an)
            self.limbs[side] = dict(sh=sh, el=el, ha=ha, hp=hp, kn=kn, an=an,
                                    pa=rest_pole(sh, el, ha), pl=rest_pole(hp, kn, an))


# ================================================================ orientação / IK
def orient(rest_a, rest_b, a, b):
    """rotação que leva o par (rest_a, rest_b) ao par (a, b)."""
    return mmul(frame(a, b), mt(frame(rest_a, rest_b)))


def set_rot(m, pose, bone, local, prev):
    """grava a rotação SOMADA ao repouso do osso (como o Bedrock aplica)."""
    rest = m.bones[bone]["rest"]
    before = add(prev.get(bone, {}).get("r", (0, 0, 0)), rest)
    pose.setdefault(bone, {})["r"] = sub(to_euler(local, before), rest)


def two_bone(m, pose, prev, upper, lower, S, target, pole, joint, end, pole_rest, parent_M=I3):
    """IK de dois ossos no espaço do pai do membro. Devolve (M do osso de baixo, ponta alcançada)."""
    l1, l2 = math.dist(m.bones[upper]["pivot"], joint), math.dist(joint, end)
    piv = m.bones[upper]["pivot"]
    d = math.dist(S, target)
    d = max(abs(l1 - l2) + .3, min(l1 + l2 - .03, d))
    u = unit(sub(target, S))
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(0, l1 * l1 - a * a))
    perp = unit(add(pole, u, -dot(pole, u)))
    E = add(add(S, u, a), perp, h)
    T = add(S, u, d)
    r1, r2 = sub(joint, piv), sub(end, joint)
    n = unit(cross(pole_rest, sub(end, piv)))  # normal do plano de flexão: dá a torção
    nw = unit(cross(perp, u))
    Mu = orient(r1, n, sub(E, S), nw)
    Ml = orient(r2, n, sub(T, E), nw)
    set_rot(m, pose, upper, mmul(mt(parent_M), Mu), prev)
    set_rot(m, pose, lower, mmul(mt(Mu), Ml), prev)
    return Ml, T


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def xform(Mt, p):
    M, t = Mt
    return add(mv(M, p), t)


def place(m, pose, prev, bone, R_world, P_world):
    """coloca um osso com orientação e pivô dados no mundo (usando a pose atual do pai)."""
    PM, Pt = m.world(pose)[m.bones[bone]["parent"]]
    set_rot(m, pose, bone, mmul(mt(PM), R_world), prev)
    pose[bone]["p"] = sub(mv(mt(PM), sub(P_world, Pt)), m.bones[bone]["pivot"])


def body_pose(m, q, prev):
    """raiz, tronco, cabeça, pernas (IK com o pé no alvo) a partir dos parâmetros q."""
    pose = {"root": {"r": list(q["root_r"]), "p": list(q["root_p"])},
            "body": {"r": list(q["body_r"]), "p": list(q["body_p"])},
            "head": {"r": list(q["head_r"])}}
    piv = m.bones["body"]["pivot"]
    BM = rot(*q["body_r"])
    for side, k in (("right", "r"), ("left", "l")):
        L = m.limbs[side]
        hip = add(add(piv, mv(BM, sub(L["hp"], piv))), q["body_p"])
        pose[f"{side}Leg"] = {"p": sub(hip, L["hp"])}
        foot = add(L["an"], q[f"{k}f"])
        M2, _ = two_bone(m, pose, prev, f"{side}Leg", f"{side}Shin", hip, foot, q[f"{k}knee"], L["kn"], L["an"], L["pl"])
        want = rot(q[f"{k}fp"], q[f"{k}fy"], 0)
        set_rot(m, pose, f"{side}Foot", mmul(mt(M2), want), prev)
    return pose


def arm_pose(m, pose, prev, side, target, pole, reach=3.0):
    """IK do braço no espaço do tronco; o ombro avança até `reach` px se o alvo estiver longe."""
    L = m.limbs[side]
    S = L["sh"]
    ln = math.dist(L["sh"], L["el"]) + math.dist(L["el"], L["ha"])
    over = math.dist(S, target) - (ln - .05)
    if over > 0:
        S = add(S, unit(sub(target, S)), min(reach, over))
    pose.setdefault(f"{side}Arm", {})["p"] = sub(S, L["sh"])
    return two_bone(m, pose, prev, f"{side}Arm", f"{side}Forearm", S, target, pole, L["el"], L["ha"], L["pa"])


def held(m, pose, prev, bone, fore_M, rest_a, rest_b, a, b):
    """arma na mão: eixo `a` e fio `b` dados no espaço do tronco."""
    set_rot(m, pose, bone, mmul(mt(fore_M), orient(rest_a, rest_b, a, b)), prev)


# ================================================================ tempo
def ease(k, kind):
    if kind == "lin":
        return k
    if kind == "in":
        return k ** 2.2
    if kind == "out":
        return 1 - (1 - k) ** 2.2
    return k * k * (3 - 2 * k)


def mixv(a, b, k):
    return lerp(a, b, k) if isinstance(a, (list, tuple)) else a + (b - a) * k


def track(base, keys, t, step_lift=0.0):
    """keys: [(t, overrides sobre a guarda, easing do trecho que CHEGA nela)]."""
    full = [(k[0], {**base, **k[1]}, k[2] if len(k) > 2 else "io") for k in keys]
    if t <= full[0][0]:
        return dict(full[0][1])
    for (t0, a, _), (t1, b, e) in zip(full, full[1:]):
        if t <= t1 + 1e-9:
            x = (t - t0) / (t1 - t0)
            k = ease(min(1, x), e)
            q = {n: mixv(a[n], b[n], k) for n in a}
            for n in ("rf", "lf"):  # pé que muda de lugar sai do chão no caminho
                if math.dist((a[n][0], a[n][2]), (b[n][0], b[n][2])) > .2:
                    up = step_lift * min(1.0, math.sin(math.pi * min(1, x)) * 2.2)
                    q[n] = [q[n][0], q[n][1] + max(0, up), q[n][2]]
            return q
    return dict(full[-1][1])


def times(length):
    """quadros exatos de 1/24 s; a última chave fica no comprimento do clipe."""
    out = [i / FPS for i in range(int(length * FPS) + 1) if i / FPS < length - .5 / FPS]
    return [round(t, 4) for t in out] + [length]


def bake(m, name, length, loop, qfn, posefn, antes=None):
    """antes: clipe que toca logo antes. Continuar os ângulos dele evita a piscada: dois trios de Euler da mesma pose
    (120,216,-147 e -60,-37,33) são misturados número a número pelo jogo e jogam o membro longe por alguns quadros."""
    frames, prev = [], dict(m.clips[antes][2][-1][1]) if antes in m.clips else {}
    for t in times(length):
        q = qfn(t)
        pose = posefn(q, prev)
        frames.append((t, pose, q))
        prev = pose
    m.clips[name] = (length, loop, frames)


def gait(u, stride, lift, duty):
    """(z, y, pitch) do pé em u (0..1): apoio recua em velocidade constante, voo volta por cima."""
    u %= 1
    if u < duty:
        return -stride / 2 + stride * u / duty, 0.0, 0.0
    k = (u - duty) / (1 - duty)
    s = k * k * (3 - 2 * k)
    return stride / 2 - stride * s, lift * math.sin(math.pi * k) ** .8, -28 * math.sin(2 * math.pi * k) * (1 - k * .4)


# ================================================================ apoio no chão
def low_of(m, pose, pick):
    w = m.world(pose)
    low = 1e9
    for c in m.cubes:
        if pick(c):
            M, t = w[c["bone"]]
            low = min(low, min(sum(M[1][k] * p[k] for k in range(3)) for p in m.corners(c)) + t[1])
    return low


def ground(m, pose, pick, floor=0.0):
    low = low_of(m, pose, pick)
    p = pose["root"].setdefault("p", [0, 0, 0])
    pose["root"]["p"] = [p[0], p[1] - (low - floor), p[2]]


def settle(m, pose, bone, floor=-.05, limit=150):
    """pano abaixo do chão: menor giro em X/Z que o faz assentar."""
    group = {bone}
    for n, b in m.bones.items():
        if b["parent"] in group:
            group.add(n)
    pick = lambda c: c["bone"] in group
    if low_of(m, pose, pick) >= floor:
        return
    base = list(pose.get(bone, {}).get("r", (0, 0, 0)))
    best = (-1e9, base)
    for step in range(1, limit // 3):
        for axis, sign in ((0, 1), (0, -1), (2, 1), (2, -1)):
            r = list(base)
            r[axis] += sign * 3 * step
            pose.setdefault(bone, {})["r"] = r
            low = low_of(m, pose, pick)
            if low >= floor:
                return
            if low > best[0]:
                best = (low, r)
    pose[bone]["r"] = best[1]


# ================================================================ gravação
def write(m, order, metals=()):
    stem = m.stem
    uid = lambda *a: str(uuid.uuid5(uuid.NAMESPACE_URL, "/".join((stem,) + a)))
    rects, used = D.pack(m)
    color, glow = (Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0)) for _ in range(2))
    mer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 225, 255))
    elements, names = [], set()
    for i, c in enumerate(m.cubes):
        assert c["name"] not in names, c["name"]
        names.add(c["name"])
        faces = {}
        metal = c["name"].startswith(metals) if metals else False
        for f in FACES:
            x, y, w, h = rects[(i, f)]
            for v in range(h):
                for u in range(w):
                    col = c["paint"](f, u, v, w, h)
                    if col is None:
                        continue
                    lit = len(col) == 2
                    if lit:
                        col = col[0]
                        glow.putpixel((x + u, y + v), col + (255,))
                    color.putpixel((x + u, y + v), col + (255,))
                    mer.putpixel((x + u, y + v), (110 if metal else 0, 160 if lit else 0, 140 if metal else 230, 255))
            faces[f] = {"uv": [x, y, x + w, y + h], "texture": 0}
        e = {"uuid": uid("cube", c["name"]), "name": c["name"], "type": "cube", "color": 0,
             "from": c["frm"], "to": c["to"], "origin": c["pivot"] or m.bones[c["bone"]]["pivot"],
             "box_uv": False, "faces": faces}
        if c["rot"]:
            e["rotation"] = c["rot"]
        elements.append(e)
    groups = [{"uuid": uid("bone", n), "name": n, "origin": b["pivot"], "rotation": [round(v, 2) for v in b["rest"]], "color": 0,
               "export": True, "visibility": True, "isOpen": False} for n, b in m.bones.items()]

    def node(n):
        kids = [node(k) for k, b in m.bones.items() if b["parent"] == n]
        kids += [uid("cube", c["name"]) for c in m.cubes if c["bone"] == n]
        return {"uuid": uid("bone", n), "isOpen": False, "children": kids}

    anims = []
    for name in order:
        length, loop, frames = m.clips[name]
        animators = {}
        for bone in m.bones:
            kfs = []
            for ch, long, zero in (("r", "rotation", 0.0), ("p", "position", 0.0), ("s", "scale", 1.0)):
                vals = [[round(v, 2) + 0.0 for v in p.get(bone, {}).get(ch, (zero,) * 3)] for _, p, _ in frames]
                if all(v == [zero] * 3 for v in vals):
                    continue
                for k, ((t, _, _), v) in enumerate(zip(frames, vals)):
                    kfs.append({"uuid": uid("kf", name, bone, ch, str(k)), "channel": long, "time": t, "color": -1,
                                "interpolation": "linear",
                                "data_points": [dict(zip("xyz", (str(a) for a in v)))]})
            if kfs:
                animators[uid("bone", bone)] = {"name": bone, "type": "bone", "keyframes": kfs}
        anims.append({"uuid": uid("anim", name), "name": name, "loop": loop, "length": length, "snapping": 120,  # o exportador limita a 120: 1/24, .8, .75 ficam exatos
                      "override": False, "selected": False, "anim_time_update": "", "blend_weight": "",
                      "start_delay": "", "loop_delay": "", "animators": animators})
    textures = []
    (HERE / "textures").mkdir(exist_ok=True)
    for k, (img, suffix) in enumerate(((color, ""), (glow, "_glow"), (mer, "_mer"))):
        img.save(HERE / "textures" / f"{stem}{suffix}.png")
        textures.append({"uuid": uid("tex", suffix), "name": stem + suffix, "id": str(k), "width": SIZE,
                         "height": SIZE, "uv_width": SIZE, "uv_height": SIZE, "source": D.data_url(img),
                         "render_mode": "emissive" if suffix == "_glow" else "default", "render_sides": "auto",
                         "visible": True, "internal": True, "saved": False, "particle": False,
                         "use_as_default": k == 0, "path": "", "relative_path": ""})
    top = max(p[1] for c in m.cubes for p in m.corners(c))
    wide = max(abs(p[0]) for c in m.cubes for p in m.corners(c)) * 2
    doc = {"meta": {"format_version": "5.0", "model_format": "bedrock", "box_uv": False}, "name": stem,
           "model_identifier": f"geometry.fendas.{stem}", "visible_box": [5, 4, 1.5],
           "resolution": {"width": SIZE, "height": SIZE}, "elements": elements, "groups": groups,
           "outliner": [node("root")], "textures": textures, "animations": anims}
    (HERE / f"{stem}.bbmodel").write_text(json.dumps(doc, indent=1))
    (HERE / f"{stem}.json").write_text(json.dumps({
        "entity": stem, "generator": "art_enemies", "geometry_identifier": f"geometry.fendas.{stem}",
        "animations": list(order),
        "textures": {"color": stem, "glow": f"{stem}_glow", "mer": f"{stem}_mer"}}, indent=2) + "\n")
    print(f"{stem}: cubos {len(elements)}, topo {top:.1f}, largura {wide:.1f}, atlas {used}/{SIZE}")


# ================================================================ medições
def obb(m, w, c):
    M, t = w[c["bone"]]
    p = [add(mv(M, q), t) for q in m.corners(c)]
    ctr = [sum(v[i] for v in p) / 8 for i in range(3)]
    ax = [sub(p[4], p[0]), sub(p[2], p[0]), sub(p[1], p[0])]
    return ctr, [unit(a) for a in ax], [math.sqrt(dot(a, a)) / 2 for a in ax]


def overlap(A, B):
    """profundidade de interpenetração de duas caixas orientadas (0 = separadas)."""
    ca, aa, ha = A
    cb, ab, hb = B
    d = sub(cb, ca)
    best = 1e9
    axes = list(aa) + list(ab) + [cross(x, y) for x in aa for y in ab]
    for n in axes:
        ln = math.sqrt(dot(n, n))
        if ln < 1e-5:
            continue
        n = [v / ln for v in n]
        pen = sum(h * abs(dot(a, n)) for a, h in zip(aa, ha)) + sum(h * abs(dot(a, n)) for a, h in zip(ab, hb)) - abs(dot(d, n))
        if pen <= 0:
            return 0.0
        best = min(best, pen)
    return best


def angle(Ra, Rb):
    M = mmul(mt(Ra), Rb)
    return math.degrees(math.acos(max(-1, min(1, (M[0][0] + M[1][1] + M[2][2] - 1) / 2))))


def measure(m, weapon, solid, contact_speed=0.0):
    """weapon/solid: filtros de cubos. Devolve um dict por clipe."""
    out = {}
    blade = [c for c in m.cubes if weapon(c)]
    body = [c for c in m.cubes if solid(c)]
    for name, (length, loop, frames) in m.clips.items():
        worst_rot, floor, floor_w, slide, cross_d, cross_at = (0, "", 0), 1e9, 1e9, 0.0, 0.0, ""
        prev = None
        for t, pose, q in frames:
            w = m.world(pose)
            floor = min(floor, low_of(m, pose, lambda c: not weapon(c)))
            floor_w = min(floor_w, low_of(m, pose, weapon))
            feet = {}
            for side in ("right", "left"):
                an = m.limbs[side]["an"]
                feet[side] = xform(w[f"{side}Foot"], an)
            for wc in blade:
                A = obb(m, w, wc)
                for bc in body:
                    d = overlap(A, obb(m, w, bc))
                    if d > cross_d:
                        cross_d, cross_at = d, f"{wc['name']}x{bc['name']}@{t}"
            if prev:
                pt, pp, pf = prev
                for bone in m.bones:
                    rest = m.bones[bone]["rest"]
                    a = angle(rot(*add(rest, pp.get(bone, {}).get("r", (0, 0, 0)))), rot(*add(rest, pose.get(bone, {}).get("r", (0, 0, 0)))))
                    if a > worst_rot[0]:
                        worst_rot = (a, bone, t)
                if name != "death":
                    for side in feet:
                        an = m.limbs[side]["an"]
                        if feet[side][1] <= an[1] + .08 and pf[side][1] <= an[1] + .08:
                            dx = feet[side][0] - pf[side][0]
                            dz = feet[side][2] - pf[side][2] - (contact_speed * (t - pt) if name == "move" else 0)
                            slide = max(slide, math.hypot(dx, dz))
            prev = (t, pose, feet)
        seam = 0.0
        if loop == "loop":
            a, b = frames[0][1], frames[-1][1]
            for bone in set(a) | set(b):
                for ch in ("r", "p"):
                    seam = max(seam, max(abs(x - y) for x, y in zip(a.get(bone, {}).get(ch, (0, 0, 0)),
                                                                     b.get(bone, {}).get(ch, (0, 0, 0)))))
        out[name] = dict(frames=len(frames), giro=round(worst_rot[0], 1), osso=f"{worst_rot[1]}@{worst_rot[2]}",
                         chao=round(floor, 2), chao_arma=round(floor_w, 2), desliza=round(slide, 3),
                         cruza=round(cross_d, 2), onde=cross_at, emenda=round(seam, 3))
    names = {"windup": "attack", "attack": "recovery", "windup_spin": "attack_spin",
             "windup_charge": "attack_charge"}
    for a, b in names.items():
        if a in m.clips and b in m.clips:
            x, y = m.clips[a][2][-1][1], m.clips[b][2][0][1]
            gap = max(angle(rot(*x.get(n, {}).get("r", (0, 0, 0))), rot(*y.get(n, {}).get("r", (0, 0, 0)))) for n in m.bones)
            out[a]["junta_com_" + b] = round(gap, 1)
    return out
