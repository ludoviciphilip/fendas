#!/usr/bin/env python3
"""Fonte dos inimigos Sem-Volta (Mudapele ferais): sem_volta_fera, sem_volta_chifrudo e
sem_volta_espreitador. Alvo: docs/concept/ref_raw/hostil_sem_volta_1.webp e
docs/concept/turnaround/hostil_sem_volta_{0,1,2}.webp.

Gera .bbmodel, manifest e texturas (cor, glow, mer) de forma deterministica.
Frente = -Z, direita do personagem = +X. Rotacoes no espaco do Blockbench (mao direita):
+X levanta o que aponta para a frente e leva para a frente o que pende.
Rodar: /usr/bin/python3 art/blockbench/build_dis_semvolta.py [id ...]
"""
import base64
import io
import json
import math
import sys
import uuid
import zlib
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
SIZE = 256
FACES = ("north", "south", "east", "west", "up", "down")


def hexc(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def tone(c, f):
    t = (255, 240, 214) if f >= 0 else (14, 10, 18)
    f = abs(f)
    return tuple(round(c[i] + (t[i] - c[i]) * f) for i in range(3))


def rnd(*a):
    """pseudo-aleatorio 0..1 estavel entre execucoes."""
    return (zlib.crc32(repr(a).encode()) & 0xffff) / 0xffff


# ================================================================ pintura
# material: f(face, u, v, W, H, s) -> (r,g,b) | None (recorte) | ("glow", (r,g,b))

# pelo negro em tres valores + pontas; frio e um pouco acima do preto para ler a noite
FUR = ("222026", "322f36", "454048", "625c60")
FUR_BACK = ("1e1c22", "2b282f", "3b3740", "575157")
FUR_WORN = ("2e2a2c", "403a3b", "524a49", "6e6461")


def fur(pal=FUR, teeth=None, depth=4, sh=0.0, tips=.45):
    d0, d1, d2, tip = (hexc(h) for h in pal)

    def p(f, u, v, W, H, s):
        side = f not in ("up", "down")
        if teeth and side:
            k = u // 2
            d = int(round(depth * (.15 + .85 * rnd(s, f, k, "t")))) if k % 2 == 0 else int(depth * .2)
            d = max(0, min(d + (u % 2 if k % 2 == 0 else 0), H - 2))
            edge = (H - 1 - v) if teeth == "bottom" else v
            if edge < d:
                return None
            if edge == d and H > 3:
                return tone(tip, sh - .08 * (u % 2))
        if teeth == "bottom" and f == "down":
            return None
        if teeth == "top" and f == "up":
            return None
        # mechas de 1 px de largura e 3 a 6 de comprimento
        x = (u + s % 2) // 2
        ln = 5 + int(rnd(s, f, x, "l") * 5)
        off = int(rnd(s, f, x, "o") * 7)
        k, m = divmod(v + off, ln)
        r = rnd(s, f, x, k)
        col = d0 if r < .3 else d1 if r < .72 else d2
        if m == ln - 1 and rnd(s, f, x, k, "p") < tips:
            col = tip
        elif m == 0:
            col = tone(col, -.2)
        lift = .09 if f == "up" else -.18 if f == "down" else (.07 if v < H * .25 else -.08 if v > H * .8 else 0)
        return tone(col, lift + sh)
    return p


def hide(h, k=1.0, sh=0.0):
    """couro escuro manchado em blocos 2x2."""
    c = hexc(h)

    def p(f, u, v, W, H, s):
        r = rnd(s, f, u // 2, v // 2)
        col = tone(c, -.2 * k) if r < .24 else tone(c, .13 * k) if r > .8 else c
        if f == "up":
            col = tone(col, .1)
        elif f == "down":
            col = tone(col, -.3)
        elif H > 4:
            col = tone(col, .07 if v < H * .22 else -.14 if v > H * .8 else 0)
        if W > 4 and H > 4 and f not in ("up", "down") and u in (0, W - 1):
            col = tone(col, -.18)
        return tone(col, sh)
    return p


def ribs(h, bone="6d6258"):
    """peito magro: costelas claras sobre couro escuro, esterno no meio."""
    base, b = hide(h), hexc(bone)

    def p(f, u, v, W, H, s):
        col = base(f, u, v, W, H, s)
        if f in ("north", "east", "west") and H > 6:
            x = abs(u - (W - 1) / 2) if f == "north" else u
            row = (v + int(x * .35)) % 4
            if f == "north" and x < 1.1:
                return tone(b, -.25 if v % 3 == 2 else 0)
            if row == 1 and v < H - 2 and (f != "north" or x < W * .46):
                return tone(b, -.05 - .2 * rnd(s, u // 2, v))
            if row == 2 and v < H - 2:
                return tone(col, -.4)
        return col
    return p


def bone_mat(h="c9bc9d", crack=True, sh=0.0):
    c = hexc(h)

    def p(f, u, v, W, H, s):
        r = rnd(s, f, u // 2, v // 2)
        col = tone(c, -.17) if r < .2 else tone(c, .1) if r > .82 else c
        if f == "up":
            col = tone(col, .2)
        elif f == "down":
            col = tone(col, -.42)
        else:
            if v == 0:
                col = tone(col, .22)
            elif v >= H - 1 and H > 2:
                col = tone(col, -.34)
            elif v > H * .7:
                col = tone(col, -.14)
            if W > 3 and u in (0, W - 1):
                col = tone(col, -.22)
        if crack and W > 4 and H > 3 and f in ("north", "up", "east", "west"):
            x = int(W * (.25 + .5 * rnd(s, f, "cx"))) + (v // 2) % 2
            if u == x and v < H * (.35 + .4 * rnd(s, f, "cy")):
                col = tone(c, -.55)
        return tone(col, sh)
    return p


def horn_mat(h0="4d463c", h1="b7aa8b", ring=.3):
    """chifre/garra anelado: escuro na base (v grande), claro na ponta."""
    a, b = hexc(h0), hexc(h1)

    def p(f, u, v, W, H, s):
        t = 1 - v / max(1, H - 1)
        col = tuple(round(a[i] + (b[i] - a[i]) * (.35 + .65 * t)) for i in range(3))
        if f == "up":
            return tone(b, .12)
        if (v + u // 3) % 4 == 3:
            col = tone(col, -ring)
        if u == 0 and W > 2:
            col = tone(col, .14)
        if u == W - 1 and W > 2:
            col = tone(col, -.24)
        return tone(col, -.2) if f == "down" else col
    return p


def rag(h, depth=5, sh=0.0):
    """pano puido: dobras verticais e barra em dentes recortados."""
    c = hexc(h)

    def p(f, u, v, W, H, s):
        side = f not in ("up", "down")
        if f == "down" and depth:
            return None
        if side and depth:
            d = int(depth * rnd(s, u // 2, "r"))
            d = min(d, H - 2)
            if H - 1 - v < d:
                return None
        col = tone(c, (-.2, 0, .1, -.06, .04, -.26)[(u // 2 + s) % 6])
        if rnd(s, f, u // 2, v // 2) < .18:
            col = tone(col, -.22)
        if v < 2 and side:
            col = tone(col, .12)
        if side and depth and H - 1 - v == min(int(depth * rnd(s, u // 2, "r")), H - 2):
            col = tone(col, -.3)
        return tone(col, sh + (.08 if f == "up" else 0))
    return p


def rope(h="7d6b4c"):
    c = hexc(h)

    def p(f, u, v, W, H, s):
        k = (u + v) % 4
        col = tone(c, (.2, .02, -.18, -.45)[k])
        return tone(col, .1 if f == "up" else -.25 if f == "down" else 0)
    return p


def solid(h, sh=.0):
    c = hexc(h)
    return lambda f, u, v, W, H, s: tone(c, sh + (.12 if f == "up" else -.3 if f == "down" else 0))


def eye(f, u, v, W, H, s):
    core = abs(u - (W - 1) / 2) < 1 and abs(v - (H - 1) / 2) < .8
    return ("glow", hexc("ff3a28") if core else hexc("c4000c") if v < H - 1 else hexc("7a0008"))


def teeth(up=False, h="d8ccae"):
    """fileira de dentes: up=True pontas para cima (mandibula)."""
    c = hexc(h)

    def p(f, u, v, W, H, s):
        if f in ("up", "down"):
            return None
        x = u % 3
        t = (H - 1 - v) if up else v          # 0 na raiz superior
        root = v == (H - 1 if up else 0)
        if not root and (x == 2 or (x == 1 and ((v < H / 2) if up else (v >= H / 2)))):
            return None
        return tone(c, -.3 if root else 0 if x == 0 else -.15)
    return p


def nose(base="c9bc9d"):
    b = bone_mat(base, crack=False)

    def p(f, u, v, W, H, s):
        if f == "north":
            x = abs(u - (W - 1) / 2) / max(1, W / 2)
            y = v / max(1, H - 1)
            if y < .55 and x < .62 - y * .5:
                return hexc("1a1413")
            if y > .5 and x < .12:
                return hexc("2c2320")
        return b(f, u, v, W, H, s)
    return p


def per(default, **faces):
    return lambda f, u, v, W, H, s: faces.get(f, default)(f, u, v, W, H, s)


# ================================================================ geometria
class Model:
    def __init__(self, stem):
        self.stem = stem
        self.bones = {}
        self.cubes = []

    def bone(self, name, parent, pivot):
        self.bones[name] = (parent, [float(x) for x in pivot])

    def box(self, bone, name, frm, to, paint, rot=None, pivot=None):
        assert all(t > f for f, t in zip(frm, to)), name
        if rot and pivot is None:
            pivot = [(a + b) / 2 for a, b in zip(frm, to)]
        self.cubes.append({"bone": bone, "name": name, "frm": [round(x, 3) for x in frm],
                           "to": [round(x, 3) for x in to], "paint": paint,
                           "rot": [round(x, 2) for x in rot] if rot else None,
                           "pivot": [round(x, 3) for x in pivot] if pivot else None})

    def seg(self, bone, name, p0, p1, w, d, paint, ext=.6, up=False):
        """caixa de p0 ate p1 (eixo y local segue p0->p1). up=False: textura com topo em p0."""
        if not up and p1[1] < p0[1]:
            p0, p1 = p1, p0
        v = [b - a for a, b in zip(p0, p1)]
        ln = math.sqrt(sum(x * x for x in v))
        dx, dy, dz = (x / ln for x in v)
        rx = math.degrees(math.asin(max(-1, min(1, dz))))
        rz = math.degrees(math.atan2(-dx, dy))
        c = [(a + b) / 2 for a, b in zip(p0, p1)]
        self.box(bone, name, (c[0] - w / 2, c[1] - ln / 2 - ext, c[2] - d / 2),
                 (c[0] + w / 2, c[1] + ln / 2 + ext, c[2] + d / 2), paint, rot=[rx, 0, rz], pivot=c)

    def xbox(self, bone, name, sx, a, b, y0, y1, z0, z1, paint, rot=None, pivot=None):
        """a/b = distancia do plano central; sx escolhe o lado (espelha rot y/z e pivot x)."""
        r = [rot[0], rot[1] * sx, rot[2] * sx] if rot else None
        p = [pivot[0] * sx, pivot[1], pivot[2]] if pivot else None
        self.box(bone, name, (min(a * sx, b * sx), y0, z0), (max(a * sx, b * sx), y1, z1), paint, r, p)

    def spike(self, bone, name, base, w, h, d, rx, rz, pal=FUR, sh=0.0):
        """mecha de pelo: placa que sai de `base` com ponta recortada; rx>0 deita para tras."""
        x, y, z = base
        self.box(bone, name, (x - w / 2, y - 1.0, z - d / 2), (x + w / 2, y + h, z + d / 2),
                 fur(pal, "top", max(3, int(h * 1.1)), sh, .5), rot=[rx, 0, rz], pivot=[x, y, z])


# ---------------------------------------------------------------- atlas
def euler(R):
    """inverso de mat_rot (ordem Z*Y*X)."""
    y = math.asin(max(-1, min(1, -R[2][0])))
    return [math.degrees(math.atan2(R[2][1], R[2][2])), math.degrees(y), math.degrees(math.atan2(R[1][0], R[0][0]))]


def lean(m, bones, pivot, angle):
    """inclina em repouso (assado na geometria) os cubos de `bones` em torno de `pivot`."""
    T = mat_rot(angle, 0, 0)
    for c in m.cubes:
        if c["bone"] not in bones:
            continue
        R = mat_rot(*c["rot"]) if c["rot"] else mat_rot(0, 0, 0)
        mid = [(a + b) / 2 for a, b in zip(c["frm"], c["to"])]
        if c["rot"]:
            mid = xf(mid, c["pivot"], R)
        new = xf(mid, pivot, T)
        half = [(b - a) / 2 for a, b in zip(c["frm"], c["to"])]
        c["frm"] = [round(new[i] - half[i], 3) for i in range(3)]
        c["to"] = [round(new[i] + half[i], 3) for i in range(3)]
        c["pivot"] = [round(x, 3) for x in new]
        c["rot"] = [round(x, 2) for x in euler([[sum(T[i][k] * R[k][j] for k in range(3)) for j in range(3)]
                                               for i in range(3)])]


def resize(m, bones, pivot, k, move=(0, 0, 0)):
    """escala (em torno de `pivot`) e desloca os cubos e pivos de `bones`."""
    f = lambda p: [round(pivot[i] + (p[i] - pivot[i]) * k + move[i], 3) for i in range(3)]
    for c in m.cubes:
        if c["bone"] in bones:
            c["frm"], c["to"] = f(c["frm"]), f(c["to"])
            if c["pivot"]:
                c["pivot"] = f(c["pivot"])
    for b in bones:
        m.bones[b] = (m.bones[b][0], f(m.bones[b][1]))


def face_px(c, f, ppu):
    w, h, d = (c["to"][i] - c["frm"][i] for i in range(3))
    a, b = {"north": (w, h), "south": (w, h), "east": (d, h), "west": (d, h), "up": (w, d), "down": (w, d)}[f]
    return max(1, int(round(a * ppu))), max(1, int(round(b * ppu)))


def pack(m):
    for ppu in (2.0, 1.75, 1.5, 1.35, 1.2, 1.0):
        items = sorted(((face_px(c, f, ppu), i, f) for i, c in enumerate(m.cubes) for f in FACES),
                       key=lambda t: (-t[0][1], -t[0][0], t[1], t[2]))
        x = y = row = 0
        out = {}
        for (w, h), i, f in items:
            if x + w > SIZE:
                x, y, row = 0, y + row, 0
            out[(i, f)] = (x, y, w, h)
            x += w + 1
            row = max(row, h + 1)
        if y + row <= SIZE:
            return ppu, out
    raise SystemExit("atlas cheio: " + m.stem)


def paint_atlas(m):
    ppu, rects = pack(m)
    color = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    glow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    mer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 225, 255))
    for (i, f), (x, y, w, h) in rects.items():
        c = m.cubes[i]
        seed = zlib.crc32(c["name"].encode()) % 997
        for v in range(h):
            for u in range(w):
                col = c["paint"](f, u, v, w, h, seed)
                if col is None:
                    continue
                lit = col[0] == "glow"
                if lit:
                    col = col[1]
                    glow.putpixel((x + u, y + v), col + (255,))
                    mer.putpixel((x + u, y + v), (0, 255, 180, 255))
                color.putpixel((x + u, y + v), col + (255,))
    return ppu, rects, color, glow, mer


# ================================================================ cinematica
def mat_rot(rx, ry, rz):
    a, b, c = (math.radians(x) for x in (rx, ry, rz))
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    return ((cc * cb, cc * sb * sa - sc * ca, cc * sb * ca + sc * sa),
            (sc * cb, sc * sb * sa + cc * ca, sc * sb * ca - cc * sa),
            (-sb, cb * sa, cb * ca))


def xf(p, pivot, R, pos=(0, 0, 0)):
    d = [p[i] - pivot[i] for i in range(3)]
    return [pivot[i] + pos[i] + sum(R[i][j] * d[j] for j in range(3)) for i in range(3)]


def world(m, pose, bone, p):
    while bone:
        par, piv = m.bones[bone]
        r = pose.get(bone, {})
        p = xf(p, piv, mat_rot(*r.get("r", (0, 0, 0))), r.get("p", (0, 0, 0)))
        bone = par
    return p


def corners(c):
    pts = [[(c["to"] if k >> i & 1 else c["frm"])[i] for i in range(3)] for k in range(8)]
    if c["rot"]:
        R = mat_rot(*c["rot"])
        pts = [xf(p, c["pivot"], R) for p in pts]
    return pts


def posed_bounds(m, pose, skip=()):
    lo, hi = [1e9] * 3, [-1e9] * 3
    for c in m.cubes:
        if c["bone"] in skip:
            continue
        for p in corners(c):
            q = world(m, pose, c["bone"], p)
            lo = [min(a, b) for a, b in zip(lo, q)]
            hi = [max(a, b) for a, b in zip(hi, q)]
    return lo, hi


def solve_leg(m, pose, leg, target):
    """IK no plano YZ: leg = (coxa, canela, pe); target = (dy, dz, pitch) do tornozelo."""
    hip, knee, foot = leg
    ankle = m.bones[foot][1]
    ty, tz = ankle[1] + target[0], ankle[2] + target[1]
    a = b = 0.0

    def res(a, b):
        pose[hip] = {"r": (a, 0, 0)}
        pose[knee] = {"r": (b, 0, 0)}
        q = world(m, pose, knee, ankle)
        return q[1] - ty, q[2] - tz

    for _ in range(60):
        ry, rz = res(a, b)
        if ry * ry + rz * rz < 1e-4:
            break
        ay, az = res(a + 1, b)
        by, bz = res(a, b + 1)
        j11, j12, j21, j22 = ay - ry, by - ry, az - rz, bz - rz
        # minimos quadrados amortecidos (nao explode com a perna esticada)
        lam = .0004
        n11, n12, n22 = j11 * j11 + j21 * j21 + lam, j11 * j12 + j21 * j22, j12 * j12 + j22 * j22 + lam
        g1, g2 = j11 * ry + j21 * rz, j12 * ry + j22 * rz
        det = n11 * n22 - n12 * n12
        da, db = (n22 * g1 - n12 * g2) / det, (n11 * g2 - n12 * g1) / det
        a = max(-85, min(85, a - max(-12, min(12, da))))
        b = max(-85, min(85, b - max(-12, min(12, db))))
    res(a, b)
    chain, k = 0.0, knee
    while k:
        chain += pose.get(k, {}).get("r", (0, 0, 0))[0]
        k = m.bones[k][0]
    pose[foot] = {"r": (target[2] - chain, 0, 0)}


# ================================================================ animacao
def ease(t, kind):
    if kind == "in":
        return t * t * (1.4 - .4 * t) if t < 1 else 1
    if kind == "out":
        return 1 - (1 - t) ** 2.2
    return t * t * (3 - 2 * t)


def mix(a, b, k):
    out = {}
    for bone in sorted(set(a) | set(b)):
        e = {}
        for ch in ("r", "p", "f"):
            x, y = a.get(bone, {}).get(ch), b.get(bone, {}).get(ch)
            if x is None and y is None:
                continue
            x, y = x or (0, 0, 0), y or (0, 0, 0)
            e[ch] = tuple(x[i] + (y[i] - x[i]) * k for i in range(3))
        out[bone] = e
    return out


def keyed(keys):
    """keys: [(t, pose, ease_de_chegada)] -> funcao t -> pose."""
    def fn(t):
        if t <= keys[0][0]:
            return mix(keys[0][1], {}, 0)
        for (t0, a, *_), (t1, b, *k) in zip(keys, keys[1:]):
            if t <= t1:
                return mix(a, b, ease((t - t0) / (t1 - t0), k[0] if k else "io"))
        return mix(keys[-1][1], {}, 0)
    return fn


def add(pose, bone, ch, vec):
    e = pose.setdefault(bone, {})
    old = e.get(ch, (0, 0, 0))
    e[ch] = tuple(old[i] + vec[i] for i in range(3))


def build_clip(m, rig, name, length, fn, loop="once", follow=True, ik=True, ground=False):
    n = max(3, int(math.ceil(length * (12 if length >= 1 else 24))))
    frames = []
    for i in range(n + 1):
        t = length * i / n
        pose = fn(t)
        # movimento secundario: pontas chegam atrasadas em relacao ao tronco/cabeca
        if follow and loop != "loop":
            fade = min(1.0, t / .12, (length - t) / .12) if name != "death" else min(1.0, t / .12)
            for bone, (lag, gain) in rig["follow"].items():
                past, now = fn(max(0.0, t - lag)), fn(t)
                d = 0.0
                for drv in rig["drivers"]:
                    d += past.get(drv, {}).get("r", (0, 0, 0))[0] - now.get(drv, {}).get("r", (0, 0, 0))[0]
                    d += (past.get(drv, {}).get("p", (0, 0, 0))[2] - now.get(drv, {}).get("p", (0, 0, 0))[2]) * 4
                add(pose, bone, "r", (max(-35, min(35, d * gain)) * max(0.0, fade), 0, 0))
        feet = {leg: pose.pop(leg, {}).get("f", (0, 0, 0)) for leg in rig["legs"]}
        if ground:
            y = posed_bounds(m, pose)[0][1]
            k = min(1.0, t / (length * .8))
            add(pose, "root", "p", (0, -y if y < 0 else -y * k * k, 0))
        # garras param no chao: abre o braco para a frente ate a mao nao atravessar
        for arm in rig.get("arms", ()):
            sub = {arm}
            for b, (par, _) in m.bones.items():
                if par in sub:
                    sub.add(b)
            others = tuple(set(m.bones) - sub)
            for _ in range(70):
                if posed_bounds(m, pose, others)[0][1] >= -.08:
                    break
                add(pose, arm, "r", (2, 0, 0))
        if ik:
            for leg, chain in rig["legs"].items():
                solve_leg(m, pose, chain, feet[leg])
        frames.append((round(t, 4), pose))
    return {"length": length, "loop": loop, "frames": frames}


def wave(t, period, phase=0.0):
    return math.sin(2 * math.pi * (t / period - phase))


# ---------------------------------------------------------------- investida de quatro (chifrudo)
def solve_arm(m, pose, side, wz, lift, pitch):
    """IK do braco no plano YZ: pulso em z=wz, ponto mais baixo da mao em y=lift, mao com inclinacao `pitch` no mundo."""
    arm, fore, hand = side + "Arm", side + "Forearm", side + "Hand"
    az = pose.get(arm, {}).get("r", (0, 0, 0))[2]
    wrist = m.bones[hand][1]
    cubes = [c for c in m.cubes if c["bone"] == hand]
    chain, k = 0.0, m.bones[arm][0]
    while k:
        chain += pose.get(k, {}).get("r", (0, 0, 0))[0]
        k = m.bones[k][0]
    a, b, wy = -chain + 20, 30.0, lift + 9.0

    def res(a, b):
        pose[arm] = {"r": (a, 0, az)}
        pose[fore] = {"r": (b, 0, 0)}
        q = world(m, pose, fore, wrist)
        return q[1] - wy, q[2] - wz

    for _ in range(5):
        for _ in range(40):
            ry, rz = res(a, b)
            if ry * ry + rz * rz < 1e-4:
                break
            ay, az_ = res(a + 1, b)
            by, bz = res(a, b + 1)
            j11, j12, j21, j22 = ay - ry, by - ry, az_ - rz, bz - rz
            lam = .002
            n11, n12, n22 = j11 * j11 + j21 * j21 + lam, j11 * j12 + j21 * j22, j12 * j12 + j22 * j22 + lam
            g1, g2 = j11 * ry + j21 * rz, j12 * ry + j22 * rz
            det = n11 * n22 - n12 * n12
            a -= max(-10, min(10, (n22 * g1 - n12 * g2) / det))
            b = max(4, min(115, b - max(-10, min(10, (n11 * g2 - n12 * g1) / det))))
        a = (a + chain + 180) % 360 - 180 - chain
        res(a, b)
        pose[hand] = {"r": ((pitch - chain - a - b + 180) % 360 - 180, 0, 0)}
        low = min(world(m, pose, hand, p)[1] for c in cubes for p in corners(c))
        if abs(low - lift) < .05:
            break
        wy += lift - low


def solve_haunch(m, pose, chain, ty_off, z, pitch):
    """IK da perna sem o limite de +-85 de solve_leg; joelho sempre para a frente, sem saltos de solucao."""
    hip, knee, foot = chain
    ankle = m.bones[foot][1]
    ty, tz = ankle[1] + ty_off, ankle[2] + z
    base, k = 0.0, m.bones[hip][0]
    while k:
        base += pose.get(k, {}).get("r", (0, 0, 0))[0]
        k = m.bones[k][0]
    a, b = -base + 30, -60.0

    def res(a, b):
        pose[hip] = {"r": (a, 0, 0)}
        pose[knee] = {"r": (b, 0, 0)}
        q = world(m, pose, knee, ankle)
        return q[1] - ty, q[2] - tz

    for _ in range(60):
        ry, rz = res(a, b)
        if ry * ry + rz * rz < 1e-4:
            break
        ay, az = res(a + 1, b)
        by, bz = res(a, b + 1)
        j11, j12, j21, j22 = ay - ry, by - ry, az - rz, bz - rz
        lam = .002
        n11, n12, n22 = j11 * j11 + j21 * j21 + lam, j11 * j12 + j21 * j22, j12 * j12 + j22 * j22 + lam
        g1, g2 = j11 * ry + j21 * rz, j12 * ry + j22 * rz
        det = n11 * n22 - n12 * n12
        a -= max(-10, min(10, (n22 * g1 - n12 * g2) / det))
        b = max(-105, min(42, b - max(-10, min(10, (n11 * g2 - n12 * g1) / det))))
    a = (a + base + 180) % 360 - 180 - base
    res(a, b)
    pose[foot] = {"r": (pitch - base - a - b, 0, 0)}


def plant_foot(m, pose, chain, z, lift, pitch):
    """como solve_leg, mas corrige a altura para o ponto mais baixo do pe ficar em y=lift."""
    cubes = [c for c in m.cubes if c["bone"] == chain[2]]
    dy = lift
    for _ in range(4):
        solve_haunch(m, pose, chain, dy, z, pitch)
        low = min(world(m, pose, chain[2], p)[1] for c in cubes for p in corners(c))
        if abs(low - lift) < .05:
            break
        dy += lift - low


def blend(a, b, k):
    if isinstance(a, tuple):
        return tuple(x + (y - x) * k for x, y in zip(a, b))
    return a + (b - a) * k


def swing_arm(m, pose, side, front, back, q):
    """voo da mao: interpola os angulos da saida do chao ate o toque, dobrando o cotovelo no meio."""
    bones = [side + "Arm", side + "Forearm", side + "Hand"]
    ends = []
    for z, pitch in (back, front):
        solve_arm(m, pose, side, z, 0.0, pitch)
        ends.append([pose[b]["r"] for b in bones])
    k, w = ease(q, "io"), math.sin(math.pi * q)
    for i, (b, extra) in enumerate(zip(bones, (-8.0, 34.0, -12.0))):
        x = ends[0][i][0] + ((ends[1][i][0] - ends[0][i][0] + 180) % 360 - 180) * k + extra * w
        pose[b] = {"r": (x, 0, ends[0][i][2])}


def params_mix(a, b, k):
    return {n: blend(a[n], b[n], k) for n in a}


def charge_params(u):
    """galope em u (0..1): 0 = a mao direita toca o chao."""
    c = lambda ph: math.cos(2 * math.pi * (u - ph))
    s = lambda ph: math.sin(2 * math.pi * (u - ph))

    def step(start, dur, front, back, high, toe):
        k = (u - start) % 1
        if k < dur:                                   # apoio: preso ao chao, recua
            q = k / dur
            return (front + (back - front) * q, 0.0, toe[0] + (toe[1] - toe[0]) * q * q)
        q = (k - dur) / (1 - dur)                     # voo
        w = math.sin(math.pi * q)
        return (back + (front - back) * ease(q, "io"), high * w ** .8,
                toe[1] + (toe[0] - toe[1]) * ease(q, "io") - toe[2] * w)

    front, back = (-18.0, 60), (1.0, 40)             # mao no chao: z absoluto do pulso, inclinacao

    def paw(start, dur=.25):
        k = (u - start) % 1
        if k < dur:
            q = k / dur
            return (front[0] + (back[0] - front[0]) * q, 0.0, front[1] + (back[1] - front[1]) * q * q, 0.0, 0.0)
        return (front[0], 0.0, front[1], (k - dur) / (1 - dur), 1.0)

    foot = (-8.0, 11.0, 1.8, (6, -30, 24))             # tornozelo: z relativo ao repouso
    return {
        "by": -3.6 - 1.2 * math.cos(4 * math.pi * (u - .09)), "bz": 2.2 * s(.2), "bx": -9 + 4 * c(.55),
        "cx": -29 - 9 * c(.2), "cy": 4 * s(.05), "cz": 2.5 * s(.1),
        "head": -17 + 2.5 * c(.35), "hy": 4.2 + .5 * c(.25), "hz": -2.0, "jaw": -28 - 9 * c(.8),
        "rh": paw(0), "lh": paw(.10),
        "front": front, "back": back,
        "rf": step(.47, .25, *foot), "lf": step(.57, .25, *foot),
        "out": 11.0 + 3 * c(.2),
        "mane": 11 * s(.33), "neck": 14 * s(.36), "neckz": 7 * s(.2), "clf": 15 * s(.38), "clb": -16 * s(.42),
    }


def quad_pose(m, rig, q):
    """parametros do galope -> pose (maos e pes resolvidos por IK)."""
    tilt = q["bx"] + q["cx"]
    pose = {
        "body": {"p": (0, q["by"], q["bz"]), "r": (q["bx"], 0, 0)},
        "chest": {"r": (q["cx"], q["cy"], q["cz"])},
        "head": {"r": (q["head"] - tilt, -q["cy"], -q["cz"]), "p": (0, q["hy"], q["hz"])},
        "jaw": {"r": (q["jaw"], 0, 0)},
        "mane": {"r": (q["mane"], 0, 0)},
        "necklace": {"r": (-tilt * .9 + q["neck"], 0, q["neckz"])},
        "clothFront": {"r": (-q["bx"] - 8 + q["clf"], 0, 0)},
        "clothBack": {"r": (-q["bx"] - 14 + q["clb"], 0, 0)},
    }
    for side, sx, k in (("right", 1, "r"), ("left", -1, "l")):
        pose[side + "Arm"] = {"r": (0, 0, sx * q["out"])}
        z, lift, pitch, sq, air = q[k + "h"]
        arm_bones = [side + "Arm", side + "Forearm", side + "Hand"]
        rz = pose[side + "Arm"]["r"]
        if air < 1:
            solve_arm(m, pose, side, z, lift, pitch)
        if air > 0:
            planted = {b: pose[b]["r"] for b in arm_bones if b in pose}
            pose[side + "Arm"] = {"r": rz}
            swing_arm(m, pose, side, q["front"], q["back"], sq)
            if air < 1:
                for b in arm_bones:
                    pose[b] = {"r": tuple(planted[b][i] + (pose[b]["r"][i] - planted[b][i]) * air for i in range(3))}
        z, lift, pitch = q[k + "f"]
        plant_foot(m, pose, rig["legs"][side + "Foot"], z, lift, pitch)
    return pose


def bake(length, fn, loop="once"):
    """amostra nos quadros de 1/24 s do Blockbench: fora deles os tempos sao arredondados e o movimento trava."""
    n = int(math.ceil(length * 24 - 1e-6))
    return {"length": round(n / 24, 4), "loop": loop, "frames": [(round(i / 24, 4), fn(min(i / 24, length))) for i in range(n + 1)]}


def charge_clips(m, rig, settle_pose):
    R = lambda x=0, y=0, z=0: {"r": (x, y, z)}

    def standing(by, bz, chest, head, jaw, arm, fore, hand, mane=0, neck=0):
        """pose em pe (FK nos bracos), pes plantados no lugar."""
        pose = {"body": {"p": (0, by, bz)}, "chest": R(chest), "head": R(head - chest), "jaw": R(jaw),
                "mane": R(mane), "necklace": R(neck), "clothFront": R(-neck * .4), "clothBack": R(neck * .4)}
        for side, sx in (("right", 1), ("left", -1)):
            pose[side + "Arm"] = R(arm[0], arm[1] * sx, arm[2] * sx)
            pose[side + "Forearm"] = R(fore)
            pose[side + "Hand"] = R(hand)
            plant_foot(m, pose, rig["legs"][side + "Foot"], 0.0, 0.0, 0.0)
        return pose

    first = charge_params(0.0)
    # charge_start: agacha, empina rugindo, despenca nas maos
    crouch = standing(-3.4, .8, -15, -6, -14, (-12, 0, 20), 34, 8, -5, 8)
    rear = standing(.2, 3.0, 22, 18, -46, (34, 0, 92), 46, 14, -9, -12)
    roar = standing(.6, 3.4, 26, 21, -52, (40, 0, 100), 50, 20, -12, -15)
    land = dict(first, by=-7.2, bz=-.6, bx=-9, cx=-36, head=-26, hy=5.0, hz=-1.5, jaw=-10, out=17.0,
                rh=(-18.0, 0.0, 66, 0.0, 0.0), lh=(-18.0, 0.0, 66, 0.0, 0.0), rf=(-1.0, 0.0, 0.0), lf=(1.5, 0.0, 0.0),
                mane=-14, neck=-18, clf=-10, clb=14)
    squash = dict(land, by=-8.4, head=-30, mane=14, neck=18, clf=14, clb=-12)
    fall = quad_pose(m, rig, land)

    def start(t):
        if t <= .14:
            return mix({}, crouch, ease(t / .14, "io"))
        if t <= .31:
            return mix(crouch, rear, ease((t - .14) / .17, "out"))
        if t <= .38:
            return mix(rear, roar, ease((t - .31) / .07, "io"))
        if t < .5:
            k = (t - .38) / .12
            pose = mix(roar, fall, k ** 1.7)
            for side, sx in (("right", 1), ("left", -1)):   # pes firmes durante a queda
                plant_foot(m, pose, rig["legs"][side + "Foot"], 0.0, 0.0, 0.0)
            return pose
        if t <= .55:
            return quad_pose(m, rig, params_mix(land, squash, ease((t - .5) / .05, "out")))
        k = ease((t - .55) / .15, "io")
        q = params_mix(squash, first, k)
        for n in ("rf", "lf"):                              # as patas traseiras saltam para a passada
            z, lift, pitch = q[n]
            q[n] = (z, lift + 2.5 * math.sin(math.pi * k), pitch)
        return quad_pose(m, rig, q)

    # charge_hit: crava as maos, baixa os chifres, chifrada para cima (0.25) e esmaga
    coil = dict(first, by=-6.6, bz=2.0, bx=-10, cx=-42, cy=0, cz=0, head=-42, hy=5.5, hz=-1.5, jaw=-8, out=16.0,
                rh=(-18.0, 0.0, 62, 0.0, 0.0), lh=(-17.0, 0.0, 62, 0.0, 0.0), rf=(-4.5, 0.0, 0.0), lf=(3.0, 0.0, -10.0),
                mane=12, neck=10, neckz=0, clf=8, clb=-8)
    coiled = quad_pose(m, rig, coil)
    gore = standing(-3.0, -7.0, -16, 6, -40, (-26, 0, 50), 44, 6, -16, -34)
    gore["body"]["r"] = (-8, 0, 0)
    gore["chest"] = R(-6)
    gore["head"] = {"r": (22, 0, 0), "p": (0, 1.5, -2.0)}
    for side in ("right", "left"):
        plant_foot(m, gore, rig["legs"][side + "Foot"], -4.5 if side == "right" else 3.0, 0.0, -8.0)
    over = mix(gore, {"head": R(6), "chest": R(5), "mane": R(-4)}, 0)
    over["head"] = {"r": (32, 0, 0), "p": (0, 2.0, -1.5)}
    over["chest"] = R(0)

    def hit(t):
        if t <= .125:
            return quad_pose(m, rig, params_mix(first, coil, ease(t / .125, "out")))
        if t <= .25:
            k = ((t - .125) / .125) ** 1.6
            pose = mix(coiled, gore, k)
            for side, z0, z1 in (("right", -4.5, -4.5), ("left", 3.0, 3.0)):   # pes firmes no impulso
                plant_foot(m, pose, rig["legs"][side + "Foot"], blend(z0, z1, k), 0.0,
                           blend(coil[side[0] + "f"][2], -8.0, k))
            return pose
        if t <= .3:
            return mix(gore, over, ease((t - .25) / .05, "out"))
        if t <= .425:
            return mix(over, settle_pose, ((t - .3) / .125) ** 1.8)
        pose = mix(settle_pose, {}, 0)
        if t < .575:                                        # tranco do esmagamento
            w = math.sin(math.pi * (t - .425) / .15) * (1 - (t - .425) / .15)
            add(pose, "body", "p", (0, -.8 * w, 0))
            add(pose, "head", "r", (-5 * w, 0, 0))
            add(pose, "mane", "r", (16 * w, 0, 0))
        return pose

    return {
        "charge_start": bake(.7, start, "hold"),
        "charge": bake(.5, lambda t: quad_pose(m, rig, charge_params((t / .5) % 1.0)), "loop"),
        "charge_hit": bake(.6, hit, "hold"),
    }


# ---------------------------------------------------------------- varrida de garras (chifrudo)
def aim(rest, goal, parent):
    """rotacao minima (no espaco do pai) que leva o vetor de repouso `rest` a direcao de mundo `goal`."""
    unit = lambda v: [x / math.sqrt(sum(y * y for y in v)) for x in v]
    a = unit(rest)
    b = unit([sum(parent[k][i] * goal[k] for k in range(3)) for i in range(3)])
    v = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
    c = sum(x * y for x, y in zip(a, b))
    K = ((0, -v[2], v[1]), (v[2], 0, -v[0]), (-v[1], v[0], 0))
    return [[(i == j) + K[i][j] + sum(K[i][k] * K[k][j] for k in range(3)) / (1 + c) for j in range(3)] for i in range(3)]


def matmul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def direction(az, el):
    """az: 0 = frente (-Z), +90 = direita do bicho (+X); el: -90 = para baixo."""
    a, e = math.radians(az), math.radians(el)
    return (math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e))


def angles(v):
    ln = math.sqrt(sum(x * x for x in v))
    return (math.degrees(math.atan2(v[0], -v[2])), math.degrees(math.asin(v[1] / ln)))


def near(r, ref):
    """terna de Euler equivalente a `r` mais proxima de `ref`."""
    best = None
    for c in (r, (r[0] + 180, 180 - r[1], r[2] + 180)):
        c = tuple(x + 360 * round((y - x) / 360) for x, y in zip(c, ref))
        d = sum(abs(x - y) for x, y in zip(c, ref))
        if best is None or d < best[0]:
            best = (d, c)
    return best[1]


def slerp(ra, rb, k):
    """rotacao pelo caminho mais curto entre duas ternas de Euler."""
    A, B = mat_rot(*ra), mat_rot(*rb)
    D = [[sum(A[n][i] * B[n][j] for n in range(3)) for j in range(3)] for i in range(3)]
    th = math.acos(max(-1, min(1, (D[0][0] + D[1][1] + D[2][2] - 1) / 2)))
    if th < 1e-4:
        return tuple(rb)
    x, y, z = ((D[2][1] - D[1][2]), (D[0][2] - D[2][0]), (D[1][0] - D[0][1]))
    n = 2 * math.sin(th)
    x, y, z = x / n, y / n, z / n
    K = ((0, -z, y), (z, 0, -x), (-y, x, 0))
    sn, cs = math.sin(th * k), 1 - math.cos(th * k)
    E = [[(i == j) + sn * K[i][j] + cs * sum(K[i][m] * K[m][j] for m in range(3)) for j in range(3)] for i in range(3)]
    return tuple(euler(matmul(A, E)))


def unwrap(pose, ref):
    for b, e in pose.items():
        if "r" in e and ("Arm" in b or "Hand" in b):
            e["r"] = near(e["r"], ref.get(b, {}).get("r", (0, 0, 0)))
    return pose


def swipe_clips(m, rig, settle_pose):
    R = lambda x=0, y=0, z=0: {"r": (x, y, z)}
    sides = (("right", "r"), ("left", "l"))
    rest, vec = {}, {}
    for side, k in sides:
        a, f, h = (m.bones[side + n][1] for n in ("Arm", "Forearm", "Hand"))
        vec[k] = ([f[i] - a[i] for i in range(3)], [h[i] - f[i] for i in range(3)])
        rest[k] = angles(vec[k][0]) + angles(vec[k][1])
    base = {"by": 0.0, "bz": 0.0, "cx": 0.0, "cy": 0.0, "cz": 0.0, "head": 0.0, "jaw": 0.0, "r": rest["r"],
            "l": rest["l"], "rh": 0.0, "lh": 0.0, "rf": 0.0, "lf": 0.0, "mane": 0.0, "neck": 0.0}

    def pose_of(q):
        pose = {"body": {"p": (0, q["by"], q["bz"])}, "chest": {"r": (q["cx"], q["cy"], q["cz"])},
                "head": R(q["head"] - q["cx"], -.85 * q["cy"], -q["cz"]), "jaw": R(q["jaw"]), "mane": R(q["mane"]),
                "necklace": R(q["neck"] - q["cx"] * .7, 0, q["cy"] * -.2), "clothFront": R(-q["neck"] * .4),
                "clothBack": R(q["neck"] * .4)}
        chest = mat_rot(q["cx"], q["cy"], q["cz"])
        for side, k in sides:
            az, el, faz, fel = q[k]
            up = aim(vec[k][0], direction(az, el), chest)
            low = aim(vec[k][1], direction(faz, fel), matmul(chest, up))
            pose[side + "Arm"] = {"r": tuple(euler(up))}
            pose[side + "Forearm"] = {"r": tuple(euler(low))}
            pose[side + "Hand"] = R(q[k + "h"])
            plant_foot(m, pose, rig["legs"][side + "Foot"], q[k + "f"], 0.0, 0.0)
        return pose

    def track(keys, t):
        if t <= keys[0][0]:
            return keys[0][1]
        for (t0, a, *_), (t1, b, *k) in zip(keys, keys[1:]):
            if t <= t1:
                return params_mix(a, b, ease((t - t0) / (t1 - t0), k[0] if k else "io"))
        return keys[-1][1]

    # armado: torce o tronco para a direita, braco direito longe atras, baixo e aberto
    cocked = dict(base, by=-3.6, bz=1.2, cx=-14, cy=-46, cz=6, head=-6, jaw=-30, r=(112, -36, 142, -28), rh=10.0,
                  l=(-18, -58, 30, -40), lh=8.0, rf=4.0, lf=-3.0, mane=-8, neck=-6)
    deeper = dict(cocked, by=-4.2, cy=-52, r=(118, -30, 148, -22), jaw=-40, mane=-11)
    windup = [(0, base), (.3, cocked, "out"), (.4, deeper, "io"), (.5, deeper)]

    side1 = dict(deeper, by=-4.6, bz=-1.0, cx=-18, cy=-18, cz=2, r=(100, -26, 105, -20),
                 l=(-30, -55, 10, -35), mane=8, neck=14)
    hit1 = dict(side1, by=-5.0, bz=-3.0, cx=-22, cy=16, cz=-3, head=-10, jaw=-44, r=(16, -24, -6, -22), rh=-8.0,
                l=(8, -48, 55, -28), rf=2.0, lf=-5.0, neck=20)
    follow1 = dict(hit1, cy=40, cz=-6, r=(-38, -34, -72, -28), l=(34, -40, 84, -16), lh=14.0, mane=14, jaw=-24)
    load2 = dict(follow1, by=-4.4, cy=44, r=(-30, -52, -55, -40), l=(36, -36, 90, -14), mane=4, jaw=-32)
    hit2 = dict(load2, by=-5.4, bz=-4.0, cx=-22, cy=-8, cz=4, jaw=-46, l=(-18, -22, 4, -18), lh=-10.0,
                r=(40, -62, 30, -40), rh=0.0, mane=-14, neck=-16, rf=0.0, lf=-4.0)
    over2 = dict(hit2, cy=-30, cz=6, l=(-72, -26, -68, -22), r=(55, -60, 40, -35), mane=-8)
    attack = [(0, deeper), (.08, side1, "in"), (.15, hit1, "out"), (.23, follow1, "out"), (.3, load2, "io"),
              (.38, hit2, "in"), (.42, over2, "out")]
    end_at = .42

    def timed(length, fn, extra=()):
        n = int(round(length * 40))
        times = sorted({round(length * i / n, 4) for i in range(n + 1)} | set(extra))
        frames, prev = [], {}
        for t in times:
            prev = unwrap(fn(t), prev) if fn is not None else prev
            frames.append((t, prev))
        return {"length": length, "loop": "hold", "frames": frames}

    wind = timed(.5, lambda t: pose_of(track(windup, t)) if t else {})
    hit = timed(.5, lambda t: pose_of(track(attack, min(t, end_at))), (.38,))
    # emenda exata: comeca no ultimo quadro do windup e termina no primeiro do recovery
    start = wind["frames"][-1][1]
    frames, prev = [], start
    for t, pose in hit["frames"]:
        prev = unwrap(mix(pose, {}, 0), prev)
        frames.append((t, prev))
    target = mix(settle_pose, {}, 0)
    last = mix(pose_of(track(attack, end_at)), {}, 0)
    out, prev = [], start
    for t, pose in frames:
        if t > end_at:                       # fecha na pose do recovery pelo caminho curto
            k = ease((t - end_at) / (.5 - end_at), "io")
            pose = mix(last, target, k)
            for bone in pose:
                if ("Arm" in bone or "Hand" in bone) and t < .5:
                    pose[bone]["r"] = slerp(last.get(bone, {}).get("r", (0, 0, 0)),
                                            target.get(bone, {}).get("r", (0, 0, 0)), k)
            for side in ("right", "left"):          # garras nao atravessam o chao no fechamento
                cubes = [c for c in m.cubes if c["bone"] == side + "Hand"]
                raw, d = pose[side + "Arm"]["r"], 0
                while t < .5 and d < 60 and min(world(m, pose, side + "Hand", q)[1]
                                                for c in cubes for q in corners(c)) < -.5:
                    d += 2
                    pose[side + "Arm"]["r"] = tuple(euler(matmul(mat_rot(d, 0, 0), mat_rot(*raw))))
            pose = unwrap(pose, prev) if t < .5 else target
        prev = pose
        out.append((t, pose))
    hit["frames"] = out
    return {"swipe_windup": wind, "swipe_attack": hit}


# ================================================================ saida
def write(m, clips):
    stem = m.stem
    uid = lambda *a: str(uuid.uuid5(uuid.NAMESPACE_URL, "/".join((stem,) + a)))
    ppu, rects, color, glow, mer = paint_atlas(m)
    elements, names = [], set()
    for i, c in enumerate(m.cubes):
        assert c["name"] not in names, c["name"]
        names.add(c["name"])
        faces = {}
        for f in FACES:
            x, y, w, h = rects[(i, f)]
            faces[f] = {"uv": [x, y, x + w, y + h], "texture": 0}
        e = {"uuid": uid("cube", c["name"]), "name": c["name"], "type": "cube",
             "origin": c["pivot"] or m.bones[c["bone"]][1], "color": 0, "from": c["frm"], "to": c["to"],
             "box_uv": False, "faces": faces}
        if c["rot"]:
            e["rotation"] = c["rot"]
        elements.append(e)
    groups = [{"uuid": uid("bone", n), "name": n, "origin": p, "rotation": [0, 0, 0], "export": True,
               "visibility": True, "color": 0} for n, (_, p) in m.bones.items()]

    def node(n):
        kids = [node(k) for k, (par, _) in m.bones.items() if par == n]
        kids += [uid("cube", c["name"]) for c in m.cubes if c["bone"] == n]
        return {"uuid": uid("bone", n), "isOpen": False, "children": kids}

    textures = []
    (HERE / "textures").mkdir(exist_ok=True)
    for idx, (img, suffix) in enumerate(((color, ""), (glow, "_glow"), (mer, "_mer"))):
        img.save(HERE / "textures" / f"{stem}{suffix}.png")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        textures.append({"uuid": uid("tex", suffix), "name": stem + suffix, "id": str(idx),
                         "source": "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode(),
                         "width": SIZE, "height": SIZE, "uv_width": SIZE, "uv_height": SIZE,
                         "render_mode": "emissive" if suffix == "_glow" else "default",
                         "use_as_default": idx == 0, "internal": True, "visible": True})

    anims = []
    for name, clip in clips.items():
        animators = {}
        bones = [b for b in m.bones if any(b in p for _, p in clip["frames"])]
        for b in bones:
            keys = []
            for ch, long in (("r", "rotation"), ("p", "position")):
                vals = [tuple(round(v, 2) + 0.0 for v in p.get(b, {}).get(ch, (0, 0, 0))) for _, p in clip["frames"]]
                if not any(any(v) for v in vals):
                    continue
                for (t, _), v in zip(clip["frames"], vals):
                    keys.append({"uuid": uid(name, b, ch, str(t)), "channel": long, "time": t,
                                 "data_points": [{"x": str(v[0]), "y": str(v[1]), "z": str(v[2])}],
                                 "interpolation": "catmullrom" if clip["length"] >= 1 else "linear"})
            if keys:
                animators[uid("bone", b)] = {"name": b, "type": "bone", "keyframes": keys}
        anims.append({"uuid": uid("anim", name), "name": name, "loop": clip["loop"],
                      "length": clip["length"], "snapping": 24, "animators": animators})

    lo, hi = posed_bounds(m, {})
    bb = {"meta": {"format_version": "5.0", "model_format": "bedrock", "box_uv": False},
          "name": stem, "model_identifier": f"geometry.fendas.{stem}",
          "visible_box": [5, 4, 1.5], "resolution": {"width": SIZE, "height": SIZE},
          "elements": elements, "groups": groups, "outliner": [node("root")],
          "textures": textures, "animations": anims}
    (HERE / f"{stem}.bbmodel").write_text(json.dumps(bb, indent=1))
    (HERE / f"{stem}.json").write_text(json.dumps({
        "entity": stem, "generator": "art_enemies", "geometry_identifier": f"geometry.fendas.{stem}",
        "animations": list(clips), "textures": {"color": stem, "glow": f"{stem}_glow", "mer": f"{stem}_mer"}},
        indent=2) + "\n")
    print(f"{stem}: {len(elements)} cubos, ppu {ppu}, altura {hi[1]:.1f}, larg {hi[0] - lo[0]:.1f}, "
          f"prof {hi[2] - lo[2]:.1f}, base {lo[1]:.2f}")


SIDES = (("R", 1), ("L", -1))


# ================================================================ FERA
def fera():
    m = Model("sem_volta_fera")
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 14, 2))
    m.bone("head", "body", (0, 17, -8))
    m.bone("jaw", "head", (0, 13.6, -11.5))
    m.bone("mane", "body", (0, 19, -4))
    m.bone("rags", "body", (0, 19, 3))
    m.bone("necklace", "body", (0, 15.5, -9.5))
    m.bone("tail", "body", (0, 16.5, 9.5))
    m.bone("tail2", "tail", (0, 15, 14))
    m.bone("tail3", "tail2", (0, 12.6, 17.5))
    legs = {}
    for s, sx in SIDES:
        for part, pos in (("F", ((4.0, 14, -5.5), (4.3, 8.4, -4.4), (4.4, 2.0, -6.6))),
                          ("B", ((3.8, 14.5, 7.0), (4.1, 9.0, 4.8), (4.2, 3.6, 9.6)))):
            hip, knee, ank = ((p[0] * sx, p[1], p[2]) for p in pos)
            a, b, c = f"leg{part}{s}", f"shin{part}{s}", f"paw{part}{s}"
            m.bone(a, "body", hip)
            m.bone(b, a, knee)
            m.bone(c, b, ank)
            legs[c] = (a, b, c)

    # tronco: peito fundo na frente, cintura mais estreita, anca
    m.box("body", "peito", (-5, 9.8, -8.5), (5, 19.5, -.5), fur())
    m.box("body", "ventre", (-4, 11.2, -1), (4, 18.4, 5.5), fur(FUR_BACK))
    m.box("body", "anca", (-4.5, 10.8, 4.8), (4.5, 18.8, 10.5), fur())
    for s, sx in SIDES:
        m.xbox("body", f"franja_peito{s}", sx, 4.4, 5.6, 7.6, 16, -8, -1.5, fur(FUR, "bottom", 6))
        m.xbox("body", f"franja_anca{s}", sx, 4.0, 5.0, 9.4, 16, 5.4, 10, fur(FUR, "bottom", 5))
    m.box("body", "franja_barriga", (-2.6, 8.6, -6), (2.6, 11.5, 0), fur(FUR_BACK, "bottom", 4))
    m.box("body", "gola", (-5.8, 11.2, -10.2), (5.8, 21.6, -7), fur(FUR, None, sh=.02))
    m.box("body", "gola_barba", (-3.4, 8.4, -10), (3.4, 12.2, -8), fur(FUR, "bottom", 6))
    for s, sx in SIDES:
        m.xbox("body", f"gola_lado{s}", sx, 4.4, 6.8, 10, 20.4, -10.4, -6.4, fur(FUR, "bottom", 6))
    # juba: corcova alta sobre os ombros + mechas deitadas para tras
    m.box("mane", "corcova", (-4.4, 18.5, -8.4), (4.4, 22.4, -.6), fur(FUR, None, sh=.02))
    m.box("mane", "corcova_alta", (-3, 21.6, -7.6), (3, 23.6, -2.6), fur())
    spikes = ((0, 23.0, -7.6, 3.8, 5.2, 14, 0), (-2.6, 22.4, -6.8, 3.0, 4.8, 22, -20),
              (2.6, 22.4, -6.8, 3.0, 4.8, 22, 20), (0, 23.4, -4.4, 3.4, 4.4, 42, 0),
              (-4.0, 21.2, -6.0, 3.0, 4.2, 30, -46), (4.0, 21.2, -6.0, 3.0, 4.2, 30, 46),
              (-1.6, 23.0, -2.0, 3.0, 3.4, 60, -8), (1.8, 22.6, -.8, 3.0, 3.4, 66, 10),
              (-3.8, 20.6, -.6, 2.6, 3.0, 66, -30), (3.8, 20.6, -.6, 2.6, 3.0, 66, 30),
              (0, 20.6, 1.4, 3.2, 3.6, 72, 0), (0, 18.6, 6.4, 3.0, 2.8, 70, 0),
              (-2.6, 18.4, 8.0, 2.4, 2.6, 74, -20), (2.6, 18.4, 8.0, 2.4, 2.6, 74, 20))
    for i, (x, y, z, w, h, rx, rz) in enumerate(spikes):
        m.spike("mane" if z < 1 else "body", f"mecha{i}", (x, y, z), w, h, 1.6, rx, rz, sh=.03 * (i % 3 - 1))
    for s, sx in SIDES:
        m.spike("body", f"mecha_anca{s}", (2.8 * sx, 17.6, 9.8), 3.0, 4.2, 1.6, 112, 34 * sx)
        m.spike("body", f"mecha_coxa{s}", (4.6 * sx, 15.0, 9.4), 2.6, 3.8, 1.4, 138, 18 * sx)
    # trapos de couro e corda cruzada sobre o lombo
    m.box("rags", "manta", (-5.1, 18.9, 2.2), (5.1, 19.9, 5.4), rag("4f3d2f", 0))
    for s, sx in SIDES:
        m.xbox("rags", f"trapo{s}", sx, 4.9, 5.6, 10 if sx > 0 else 11.6, 19.6, 2.2, 4.4, rag("574231", 12))
        m.xbox("rags", f"trapo_b{s}", sx, 4.7, 5.3, 13.6 if sx > 0 else 11.4, 19.4, 4.2, 6.0, rag("43382c", 10))
        m.seg("rags", f"corda{s}", (5.75 * sx, 19.6, 1.8), (5.9 * sx, 11.4, -3.6), .9, .9, rope(), ext=.2)
    m.box("rags", "corda_lombo", (-5.6, 19.4, 1.4), (5.6, 20.4, 2.4), rope())
    # colar de corda com chave enferrujada
    for s, sx in SIDES:
        m.seg("necklace", f"colar{s}", (5.4 * sx, 16.4, -10.7), (.3 * sx, 10.6, -10.8), 1.0, .9, rope("8d7a56"), ext=.2)
    m.box("necklace", "pingente", (-.9, 8.2, -11.1), (.9, 11.0, -10.3), rag("6e4a34", 0))
    m.box("necklace", "pingente_dente", (-.4, 6.8, -11.0), (.4, 8.4, -10.4), bone_mat("bfb193", False))
    m.box("necklace", "trapo_colar", (-4.4, 6.6, -10.75), (-1.6, 14.4, -10.3), rag("6a4e37", 8))

    # cabeca: cranio de pelo, mascara de osso cravada
    m.box("head", "cranio", (-4, 13.6, -13.4), (4, 21.2, -8.6), fur())
    m.box("head", "testa", (-3.5, 17.6, -15.4), (3.5, 21.6, -13.0), bone_mat())
    m.box("head", "testa_alta", (-2.2, 21.2, -14.6), (2.2, 22.3, -10.6), bone_mat("bdaf90"))
    m.box("head", "ponte", (-1.2, 16.2, -16.2), (1.2, 19.0, -14.8), bone_mat("d2c6a8"))
    m.box("head", "focinho", (-2.1, 14.4, -19.2), (2.1, 17.0, -14.2), per(bone_mat(), north=nose()))
    m.box("head", "trufa", (-1.0, 16.4, -19.6), (1.0, 17.5, -18.2), solid("201a1a"))
    for s, sx in SIDES:
        m.xbox("head", f"orbita{s}", sx, .9, 3.6, 15.6, 18.0, -15.5, -13.0, solid("17100f"))
        m.xbox("head", f"olho{s}", sx, 1.6, 3.62, 16.5, 17.5, -15.75, -14.6, eye)
        m.xbox("head", f"sobrolho{s}", sx, .7, 3.9, 17.6, 19.0, -16.3, -14.2, bone_mat("d6caac", False),
               [0, 0, 22], [.7, 18.0, -15])
        m.xbox("head", f"zigoma{s}", sx, 2.3, 4.3, 14.2, 16.1, -15.6, -11.8, bone_mat("b2a486"))
        m.xbox("head", f"mandibula_osso{s}", sx, 3.5, 4.4, 12.4, 15.2, -13.4, -11.0, bone_mat("a09276", False))
        m.xbox("head", f"presa{s}", sx, 1.0, 1.95, 11.9, 14.6, -18.9, -17.8, bone_mat("e4dabc", False))
        m.xbox("head", f"orelha{s}", sx, 2.8, 5.8, 20.4, 26.4, -11.6, -10.2,
               fur(FUR_BACK, "top", 5), [10, 0, -20], [4.0, 20.6, -11])
        m.xbox("head", f"orelha_int{s}", sx, 3.6, 5.0, 21.4, 23.8, -11.85, -11.5,
               solid("4a3436"), [10, 0, -20], [4.0, 20.6, -11])
    m.box("head", "dentes", (-1.9, 13.0, -19.0), (1.9, 14.5, -14.4), teeth())
    m.box("head", "goela", (-1.8, 12.6, -14.6), (1.8, 14.6, -12.8), solid("3a1412"))
    m.box("jaw", "queixo", (-1.8, 10.8, -18.0), (1.8, 12.4, -11.2), per(bone_mat("9d9076"), up=solid("58201c")))
    m.box("jaw", "dentes_b", (-1.7, 12.3, -17.9), (1.7, 13.5, -13.6), teeth(True))
    m.box("jaw", "barbela", (-2.0, 9.8, -13.0), (2.0, 11.4, -10.4), fur(FUR, "bottom", 2))

    resize(m, ("head", "jaw"), (0, 17, -8), .95, (0, 1.3, 0))
    # pernas
    for s, sx in SIDES:
        f, b = f"legF{s}", f"legB{s}"
        m.seg(f, f"braco{s}", (4.0 * sx, 15.5, -5.8), (4.3 * sx, 8.4, -4.4), 3.6, 4.2, fur())
        m.seg(f, f"braco_franja{s}", (4.6 * sx, 15, -3.4), (4.8 * sx, 8.6, -2.8), 2.6, 1.8,
              fur(FUR, "bottom", 6), ext=0)
        m.seg(f"shinF{s}", f"antebraco{s}", (4.3 * sx, 8.4, -4.4), (4.4 * sx, 2.0, -6.6), 2.7, 2.9, hide("4a423e"))
        m.box(f"shinF{s}", f"manguito{s}", (4.3 * sx - 1.7, 6.2, -6.5), (4.3 * sx + 1.7, 9.0, -3.2),
              fur(FUR, "bottom", 4))
        m.seg(b, f"coxa{s}", (3.8 * sx, 15.0, 7.4), (4.1 * sx, 9.0, 4.8), 3.8, 5.0, fur())
        m.seg(f"shinB{s}", f"canela{s}", (4.1 * sx, 9.0, 4.8), (4.2 * sx, 3.6, 9.6), 2.7, 3.0, fur(FUR_BACK))
        m.seg(f"pawB{s}", f"jarrete{s}", (4.2 * sx, 3.6, 9.6), (4.2 * sx, 1.4, 8.8), 2.3, 2.4, hide("453d3a"), ext=.4)
        for part, z, bone in (("F", -6.8, f"pawF{s}"), ("B", 8.4, f"pawB{s}")):
            m.box(bone, f"pata{part}{s}", (4.4 * sx - 1.8, 0, z - 2.2), (4.4 * sx + 1.8, 2.2, z + 1.6), hide("5b5049"))
            for i, dx in enumerate((-1.2, 0, 1.2)):
                m.box(bone, f"unha{part}{s}{i}", (4.4 * sx + dx - .5, 0, z - 3.3), (4.4 * sx + dx + .5, 1.2, z - 2.1),
                      bone_mat("8f8370", False))

    # cauda cheia, caida
    m.seg("tail", "cauda1", (0, 16.8, 9.8), (0, 15, 14), 3.2, 3.2, fur())
    m.seg("tail2", "cauda2", (0, 15, 14), (0, 12.6, 17.5), 4.2, 4.0, fur())
    m.seg("tail2", "cauda2_franja", (0, 13.0, 14.4), (0, 10.6, 17.4), 2.6, 2.6, fur(FUR, "bottom", 5), ext=.2)
    m.seg("tail3", "cauda3", (0, 12.6, 17.5), (0, 9.4, 20.4), 3.6, 3.4, fur(FUR_WORN))
    m.seg("tail3", "cauda4", (0, 9.6, 20.2), (0, 7.4, 22.6), 2.4, 2.2, fur(FUR_WORN, tips=.8), up=True)

    rig = {"legs": legs, "drivers": ("body", "head"),
           "follow": {"tail": (.08, .7), "tail2": (.13, .9), "tail3": (.18, 1.1), "mane": (.08, .25),
                      "rags": (.1, .6), "necklace": (.14, .9)}}
    F = lambda dy=0, dz=0, pitch=0: {"f": (dy, dz, pitch)}

    def idle(t):
        a = wave(t, 3.0)
        p = {"body": {"p": (0, .35 * a - .35, 0)}, "head": {"r": (1.5 * wave(t, 3, .15) - 1, 3 * wave(t, 3, .3), 0)},
             "jaw": {"r": (-4 - 3 * max(0, wave(t, 1.5)), 0, 0)}, "mane": {"r": (1.6 * wave(t, 3, .1), 0, 0)},
             "necklace": {"r": (2 * wave(t, 3, .25), 0, 0)}, "rags": {"r": (0, 0, .8 * wave(t, 3, .2))}}
        for i, b in enumerate(("tail", "tail2", "tail3")):
            p[b] = {"r": (2 * wave(t, 3, .12 * i), 6 * wave(t, 3, .12 * i), 0)}
        return p

    def move(t):
        T = .9
        u = t / T
        p = {"body": {"p": (0, -.7 + .6 * math.cos(4 * math.pi * u), 0), "r": (2.5 * wave(t, T / 2, .2), 0, 1.6 * wave(t, T))},
             "head": {"r": (-4 - 3 * wave(t, T / 2, .35), 2 * wave(t, T), 0)},
             "jaw": {"r": (-6 - 3 * wave(t, T / 2), 0, 0)}, "mane": {"r": (4 * wave(t, T / 2, .45), 0, 0)},
             "rags": {"r": (5 * wave(t, T / 2, .5), 0, 0)}, "necklace": {"r": (9 * wave(t, T / 2, .5), 0, 4 * wave(t, T, .3))}}
        for i, b in enumerate(("tail", "tail2", "tail3")):
            p[b] = {"r": (5 * wave(t, T / 2, .3 + .15 * i) - 3, 7 * wave(t, T, .15 * i), 0)}
        for paw, ph in (("pawBL", 0), ("pawFL", .22), ("pawBR", .5), ("pawFR", .72)):
            k = (u + ph) % 1
            if k < .62:                      # apoio: pata recua presa ao chao
                p[paw] = F(0, -3.2 + 6.4 * k / .62)
            else:                            # voo: levanta e avanca
                s = (k - .62) / .38
                p[paw] = F(3.0 * math.sin(math.pi * s), 3.2 - 6.4 * ease(s, "io"), -28 * math.sin(math.pi * s))
        return p

    crouch = {"body": {"p": (0, -3.8, 3.2), "r": (-7, 0, 0)}, "head": {"r": (10, 0, 0), "p": (0, -1.2, -.6)},
              "jaw": {"r": (-36, 0, 0)}, "mane": {"r": (-10, 0, 0)}, "tail": {"r": (-34, 0, 0)},
              "tail2": {"r": (-16, 0, 0)}, "tail3": {"r": (-12, 0, 0)}, "pawFR": F(0, -2.2), "pawFL": F(0, -.6)}
    dip = mix({}, crouch, .5)
    leap = {"body": {"p": (0, 2.8, -5.5), "r": (10, 0, 0)}, "head": {"r": (4, 0, 0)}, "jaw": {"r": (-48, 0, 0)},
            "tail": {"r": (6, 0, 0)}, "tail2": {"r": (8, 0, 0)}, "mane": {"r": (8, 0, 0)},
            "pawFR": F(6.5, -9, -40), "pawFL": F(5, -8, -40), "pawBR": F(1.0, -1.0, 30), "pawBL": F(.6, 0, 30)}
    bite = {"body": {"p": (0, -2.2, -6.5), "r": (-10, 0, 0)}, "head": {"r": (-9, 0, 4), "p": (0, -.6, -1.4)},
            "jaw": {"r": (2, 0, 0)}, "tail": {"r": (-20, 0, 0)}, "tail2": {"r": (-12, 0, 0)}, "mane": {"r": (-6, 0, 0)},
            "pawFR": F(0, -7.5), "pawFL": F(0, -5.5), "pawBR": F(0, -3.5), "pawBL": F(0, -2.5)}
    shake = mix(bite, {"head": {"r": (-9, -16, -12), "p": (0, -.6, -1.4)}}, 0)
    shake = dict(bite, head=shake["head"])
    step = {"body": {"p": (0, -1.0, -2.5), "r": (-3, 0, 0)}, "head": {"r": (-3, 8, 0)}, "jaw": {"r": (-10, 0, 0)},
            "pawFR": F(2.0, -3), "pawBL": F(1.5, -1)}

    clips = {
        "idle": build_clip(m, rig, "idle", 3.0, idle, "loop"),
        "move": build_clip(m, rig, "move", .9, move, "loop"),
        "windup": build_clip(m, rig, "windup", .5, keyed([(0, {}), (.18, mix(dip, {"head": {"r": (-12, 0, 0)}}, .5), "out"),
                                                          (.4, crouch, "out"), (.5, crouch)])),
        "attack": build_clip(m, rig, "attack", .25, keyed([(0, crouch), (.11, leap, "in"), (.21, bite, "out"), (.25, bite)])),
        "recovery": build_clip(m, rig, "recovery", .6, keyed([(0, bite), (.14, shake), (.34, step), (.6, {})])),
        "hit": build_clip(m, rig, "hit", .3, keyed([
            (0, {}), (.07, {"body": {"p": (0, -1.2, 2.0), "r": (6, 0, -6)}, "head": {"r": (18, 14, 8)},
                            "jaw": {"r": (-24, 0, 0)}, "tail": {"r": (16, 0, 0)}, "mane": {"r": (-10, 0, 0)}}, "out"),
            (.3, {})])),
    }
    # morte: cambaleia, as pernas cedem e o corpo tomba de lado
    buckle = {"body": {"p": (0, -3, 1), "r": (8, 0, -5)}, "head": {"r": (22, -10, 0)}, "jaw": {"r": (-34, 0, 0)},
              "legFR": {"r": (30, 0, 0)}, "shinFR": {"r": (-55, 0, 0)}, "legFL": {"r": (18, 0, 0)},
              "shinFL": {"r": (-35, 0, 0)}, "legBR": {"r": (-20, 0, 0)}, "shinBR": {"r": (40, 0, 0)}}
    down = {"root": {"r": (0, 0, 84), "p": (12, 0, 0)}, "body": {"r": (0, 0, 0)}, "head": {"r": (-14, -6, 8)}, "jaw": {"r": (-20, 0, 0)},
            "legFR": {"r": (34, 0, 8)}, "shinFR": {"r": (-30, 0, 0)}, "legFL": {"r": (14, 0, -10)},
            "shinFL": {"r": (-18, 0, 0)}, "legBR": {"r": (-22, 0, 8)}, "shinBR": {"r": (22, 0, 0)},
            "legBL": {"r": (-6, 0, -8)}, "tail": {"r": (6, 10, 0)}, "tail2": {"r": (4, 12, 0)}}
    bounce = dict(down, root={"r": (0, 0, 76), "p": (10, 0, 0)}, head={"r": (10, 0, -6)})
    clips["death"] = build_clip(m, rig, "death", 1.2, keyed([(0, {}), (.3, buckle, "out"), (.72, down, "in"),
                                                              (.86, bounce, "out"), (1.02, down, "in"), (1.2, down)]),
                                "hold", ik=False, ground=True)
    write(m, clips)


# ================================================================ CHIFRUDO
def chifrudo():
    m = Model("sem_volta_chifrudo")
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 19, 2))
    m.bone("chest", "body", (0, 22.5, 1.5))
    m.bone("head", "chest", (0, 31, -5))
    m.bone("jaw", "head", (0, 28.6, -8.5))
    m.bone("mane", "chest", (0, 36, 3))
    m.bone("necklace", "chest", (0, 34, -6))
    m.bone("clothFront", "body", (0, 19.5, -3.5))
    m.bone("clothBack", "body", (0, 20, 5.5))
    legs = {}
    for s, sx in SIDES:
        m.bone(("right" if sx > 0 else "left") + "Arm", "chest", (9.8 * sx, 33, .5))
        n = "right" if sx > 0 else "left"
        m.bone(n + "Forearm", n + "Arm", (11.8 * sx, 23.5, 1.5))
        m.bone(n + "Hand", n + "Forearm", (12.4 * sx, 14.6, -1.5))
        m.bone(n + "Leg", "body", (4.6 * sx, 19, 2))
        m.bone(n + "Shin", n + "Leg", (5.4 * sx, 11, -1.4))
        m.bone(n + "Foot", n + "Shin", (5.8 * sx, 3.0, 2.0))
        legs[n + "Foot"] = (n + "Leg", n + "Shin", n + "Foot")

    skin, skin2 = "453b39", "5a4d47"
    # quadril, cinto de corda, tangas
    m.box("body", "pelvis", (-6, 16.8, -2.6), (6, 22.5, 5), hide("2f2a2b"))
    m.box("body", "cinto", (-6.5, 20.4, -3.4), (6.5, 22.2, 5.6), rope())
    m.box("body", "no", (-1.4, 19.2, -4.6), (1.4, 22.4, -3.2), rope("8d7a56"))
    for s, sx in SIDES:
        m.xbox("body", f"tanga_lado{s}", sx, 4.6, 7.2, 11.4, 21, -2.8, 3.6, rag("46422f", 8),
               [0, 0, 6], [5.8, 21, 0])
    m.box("clothFront", "tanga_f", (-3.6, 9.6, -4.1), (3.6, 21, -3.1), rag("5a5039", 9))
    m.box("clothBack", "tanga_t", (-5.6, 10.2, 5.0), (5.6, 21, 6.0), rag("504a33", 8))
    # abdomen e peito
    m.box("chest", "abdomen", (-6, 21.6, -3.4), (6, 27.5, 5), ribs(skin, "5d524c"))
    m.box("chest", "peito", (-8.4, 26.4, -5.4), (8.4, 35, 5), hide(skin2))
    for s, sx in SIDES:
        m.xbox("chest", f"peitoral{s}", sx, .5, 7.2, 28.6, 33.4, -6.1, -5.0, hide("65564d"))
        m.xbox("chest", f"flanco{s}", sx, 6.4, 9.0, 27, 34, -3.6, 5.6, fur(FUR, "bottom", 6))
    m.box("chest", "corcova", (-6.6, 32.6, -3), (6.6, 38.6, 8), fur())
    m.box("mane", "juba", (-7.6, 29.4, 3.6), (7.6, 37.4, 11.4), fur(FUR, "bottom", 7))
    m.box("mane", "juba_topo", (-4.8, 37.4, 1.6), (4.8, 40.4, 8.6), fur(FUR, "top", 3, sh=.03))
    for s, sx in SIDES:
        m.xbox("mane", f"juba_canto{s}", sx, 3.6, 9.2, 33.4, 39.0, 2.4, 10.0, fur(FUR, "bottom", 4, sh=.02),
               [0, 0, -34], [6.4, 36.2, 6])
        m.spike("mane", f"barra{s}", (3.6 * sx, 31.0, 10.6), 3.4, 4.6, 1.6, 162, 14 * sx)
    m.box("mane", "juba_bico", (-4.8, 25.4, 6.0), (4.8, 30.4, 10.4), fur(FUR, "bottom", 8))
    sp = ((0, 38.4, 1.0, 4.2, 3.2, 20, 0), (-4.4, 38.0, .6, 3.4, 3.0, 18, -20), (4.4, 38.0, .6, 3.4, 3.0, 18, 20),
          (-2.6, 38.6, 4.6, 3.8, 3.4, 46, -10), (2.6, 38.6, 4.6, 3.8, 3.4, 46, 10), (-6.6, 36.6, 4.0, 3.2, 3.2, 40, -40),
          (6.6, 36.6, 4.0, 3.2, 3.2, 40, 40), (0, 37.8, 8.4, 4.6, 3.8, 74, 0), (-4.8, 36.0, 8.8, 3.4, 3.4, 80, -30),
          (4.8, 36.0, 8.8, 3.4, 3.4, 80, 30), (0, 33.6, 10.2, 4.2, 3.6, 112, 0), (-3.6, 32.0, 9.8, 3.2, 3.4, 118, -20),
          (3.6, 32.0, 9.8, 3.2, 3.4, 118, 20),
          (-6.4, 33.4, 9.4, 3.4, 3.4, 104, -44), (6.4, 33.4, 9.4, 3.4, 3.4, 104, 44), (0, 29.8, 9.6, 4.0, 4.0, 150, 0))
    for i, (x, y, z, w, h, rx, rz) in enumerate(sp):
        m.spike("mane", f"mecha{i}", (x, y, z), w, h, 1.8, rx, rz, sh=.03 * (i % 3 - 1))
    # colar com tres pingentes de ferro velho
    for s, sx in SIDES:
        m.seg("necklace", f"colar{s}", (6.6 * sx, 34.4, -6.4), (5.2 * sx, 26.0, -7.0), 1.1, .9, rope("b39a6c"), ext=.3)
        m.seg("necklace", f"cordao{s}", (5.2 * sx, 26.0, -7.0), (.2 * sx, 22.2, -7.0), 1.1, .9, rope("b39a6c"), ext=.3)
    m.box("necklace", "ferro_c", (-1.4, 20.4, -7.6), (1.2, 24.2, -6.5), rag("9a5a36", 0))
    m.box("necklace", "ferro_d", (-3.0, 24.4, -7.3), (-1.4, 27.2, -6.5), solid("8a867e"))

    # cabeca: cranio de touro
    m.box("head", "pescoco", (-4.8, 28.4, -7.4), (4.8, 37.4, -1.6), fur(FUR_BACK))
    m.box("head", "cranio_testa", (-3.6, 32.4, -11.4), (3.6, 37.0, -6.6), bone_mat())
    m.box("head", "crista", (-2.4, 36.6, -10.8), (2.4, 38.0, -7.0), bone_mat("bdaf90"))
    m.box("head", "ponte", (-2.0, 29.4, -13.4), (2.0, 33.2, -9.0), bone_mat("d2c6a8"))
    m.box("head", "focinho", (-2.6, 26.8, -15.6), (2.6, 30.2, -9.6), per(bone_mat(), north=nose()))
    for s, sx in SIDES:
        m.xbox("head", f"orbita{s}", sx, 1.4, 4.1, 32.0, 34.4, -11.55, -9.0, solid("150e0d"))
        m.xbox("head", f"olho{s}", sx, 1.8, 4.2, 32.4, 33.8, -11.85, -10.8, eye)
        m.xbox("head", f"sobrolho{s}", sx, 1.0, 4.6, 34.2, 35.6, -12.2, -10.0, bone_mat("d6caac", False),
               [0, 0, 16], [1.0, 34.8, -11])
        m.xbox("head", f"zigoma{s}", sx, 2.2, 4.4, 30.0, 32.2, -11.6, -7.4, bone_mat("a99b7f"))
        m.xbox("head", f"presa{s}", sx, 1.4, 2.4, 24.6, 27.2, -15.4, -14.2, bone_mat("e4dabc", False))
        m.xbox("head", f"orelha{s}", sx, 4.4, 9.6, 31.0, 33.6, -7.4, -6.0,
               per(fur(FUR_BACK), north=hide("5c4546")), [0, 0, -18], [4.4, 32.4, -6.6])
        # par grande: sai para o lado e sobe
        pts = [(3.4, 36.0, -8.2), (7.6, 36.6, -8.0), (10.8, 39.0, -7.8), (11.4, 42.8, -7.8), (10.0, 46.2, -7.8)]
        for i, (w, c0, c1) in enumerate(((3.8, "2e2924", "5a5245"), (3.2, "3c362e", "6c6353"),
                                         (2.5, "4a4338", "887d68"), (1.6, "6c6353", "c4b797"))):
            a, b = ((p[0] * sx, p[1], p[2]) for p in (pts[i], pts[i + 1]))
            m.seg("head", f"chifre{s}{i}", a, b, w, w, horn_mat(c0, c1), ext=.7, up=True)
        # par pequeno, interno
        pts = [(2.0, 37.0, -7.8), (3.9, 40.0, -7.4), (3.5, 43.6, -7.4)]
        for i, (w, c0, c1) in enumerate(((2.6, "35302a", "716856"), (1.7, "5a5245", "c4b797"))):
            a, b = ((p[0] * sx, p[1], p[2]) for p in (pts[i], pts[i + 1]))
            m.seg("head", f"chifrinho{s}{i}", a, b, w, w, horn_mat(c0, c1), ext=.6, up=True)
    m.box("head", "dentes", (-2.4, 25.6, -15.4), (2.4, 27.0, -10.0), teeth())
    m.box("head", "goela", (-2.2, 25.0, -10.4), (2.2, 27.2, -8.0), solid("3a1412"))
    m.box("jaw", "queixo", (-2.1, 23.6, -14.6), (2.1, 25.2, -7.6), per(bone_mat("9d9076"), up=solid("58201c")))
    m.box("jaw", "dentes_b", (-2.0, 25.1, -14.5), (2.0, 26.4, -10.4), teeth(True))
    m.box("jaw", "barba", (-2.6, 22.8, -9.0), (2.6, 24.6, -6.2), fur(FUR, "bottom", 3))

    for c in m.cubes:
        if c["bone"] in ("head", "jaw"):
            lift = 1.4
            dy = lift - (1.4 if "chifr" in c["name"] else 0)     # chifres ficam na mesma altura
            c["frm"][1] += dy
            c["to"][1] += dy
            if c["pivot"]:
                c["pivot"][1] += dy
    for b in ("head", "jaw"):
        m.bones[b][1][1] += 1.4

    def forward(c, dz):
        c["frm"][2] -= dz
        c["to"][2] -= dz
        if c["pivot"]:
            c["pivot"][2] -= dz
    for c in m.cubes:
        if c["bone"] in ("head", "jaw"):
            forward(c, 2.8)
        elif c["name"] in ("corcova", "juba_topo") or c["name"].startswith("mecha"):
            forward(c, 1.2)
    for b in ("head", "jaw"):
        m.bones[b][1][2] -= 2.8
    m.box("chest", "nuca", (-5.2, 33.0, -5.6), (5.2, 39.0, -2.6), fur(FUR, "bottom", 4))
    for s, sx in SIDES:
        n = "right" if sx > 0 else "left"
        a, f, h = n + "Arm", n + "Forearm", n + "Hand"
        m.xbox(a, f"ombro_pelo{s}", sx, 7.6, 13.6, 29.6, 36.4, -3.4, 4.8, fur(FUR, "bottom", 6))
        m.spike(a, f"mecha_o{s}", (10.8 * sx, 36.0, .6), 4.0, 2.6, 4.0, 10, -28 * sx)
        m.spike(a, f"mecha_o2{s}", (12.6 * sx, 34.4, 2.0), 3.2, 2.8, 2.2, 30, -58 * sx)
        m.seg(a, f"braco{s}", (10.4 * sx, 32.0, .5), (11.8 * sx, 23.5, 1.5), 4.8, 5.0, hide(skin2))
        m.seg(a, f"braco_faixa{s}", (11.2 * sx, 27.4, 1.1), (11.4 * sx, 26.0, 1.2), 5.4, 5.6, rag("4e4032", 0), ext=0)
        m.seg(f, f"antebraco{s}", (11.8 * sx, 23.8, 1.5), (12.4 * sx, 15.0, -1.4), 5.6, 5.8, hide(skin))
        m.seg(f, f"antebraco_pelo{s}", (12.2 * sx, 24.6, 2.0), (12.4 * sx, 19.6, .4), 6.4, 6.6,
              fur(FUR, "bottom", 6), ext=0)
        m.seg(f, f"corda_a{s}", (12.2 * sx, 18.8, -.2), (12.3 * sx, 17.8, -.5), 6.2, 6.4, rope(), ext=0)
        m.seg(f, f"corda_b{s}", (12.35 * sx, 17.2, -.7), (12.4 * sx, 16.3, -1.0), 6.3, 6.5, rope("6f604a"), ext=0)
        m.box(h, f"palma{s}", (13.0 * sx - 3.6, 11.6, -4.4), (13.0 * sx + 3.6, 15.4, 1.2), hide("453c39"))
        for i, (x0, z, drop) in enumerate(((10.2, -3.4, 1.0), (13.0, -1.6, 0), (15.8, .2, .9))):
            p0 = (x0 * sx, 12.6, z)
            p1 = ((x0 + 1.2 + .5 * i) * sx, 7.4, z - 2.6)
            p2 = ((x0 - .9 + .4 * i) * sx, 2.3 + drop, z - 2.4)
            m.seg(h, f"garra{s}{i}a", p0, p1, 2.5, 2.5, horn_mat("2a231c", "8d8068", .1), ext=.5)
            m.seg(h, f"garra{s}{i}b", p1, p2, 1.2, 1.4, horn_mat("786c54", "d6caa6", .06), ext=.5)
        m.seg(h, f"polegar{s}", (10.6 * sx, 13.6, -3.6), (9.4 * sx, 9.0, -5.4), 2.5, 2.5,
              horn_mat("6d6250", "c6ba9a"), ext=.4)

        leg, sh, ft = n + "Leg", n + "Shin", n + "Foot"
        m.seg(leg, f"coxa{s}", (4.4 * sx, 19.6, 2.2), (5.4 * sx, 11, -1.4), 5.4, 6.0, hide("322c2c"))
        m.seg(leg, f"calca{s}", (4.6 * sx, 18.4, 1.7), (5.3 * sx, 12.0, -1.0), 6.0, 6.6, rag("3c3929", 6), ext=0)
        m.seg(sh, f"canela{s}", (5.4 * sx, 11.2, -1.4), (5.8 * sx, 3.0, 2.0), 4.2, 4.4, hide(skin))
        m.box(sh, f"joelho{s}", (5.4 * sx - 2.6, 8.8, -4.2), (5.4 * sx + 2.6, 12.4, .4), fur(FUR, "bottom", 5))
        m.box(ft, f"tornozelo{s}", (5.8 * sx - 2.3, 1.6, -.6), (5.8 * sx + 2.3, 4.2, 3.8), hide("2f2a2b"))
        m.box(ft, f"pe{s}", (5.8 * sx - 3.0, 0, -3.4), (5.8 * sx + 3.0, 2.6, 3.4), hide("50463f"))
        for i, dx in enumerate((-2.0, 0, 2.0)):
            m.box(ft, f"dedo{s}{i}", (5.8 * sx + dx - .9, 0, -5.4), (5.8 * sx + dx + .9, 1.6, -3.2),
                  bone_mat("8f8370", False))

    upper = ("chest", "head", "jaw", "mane", "necklace")
    piv = m.bones["chest"][1]
    lean(m, ("head", "jaw"), m.bones["head"][1], 11)
    lean(m, upper, piv, -15)
    for b in ("head", "jaw", "mane", "necklace", "rightArm", "leftArm", "rightForearm", "leftForearm",
              "rightHand", "leftHand"):
        old = m.bones[b][1]
        new = xf(old, piv, mat_rot(-15, 0, 0))
        if "Arm" in b and "Fore" not in b:
            shift = [new[i] - old[i] for i in range(3)]
            for c in m.cubes:                       # bracos so acompanham o ombro, sem inclinar
                if c["bone"].startswith(b[:-3]) and c["bone"][len(b) - 3:] in ("Arm", "Forearm", "Hand"):
                    for k in ("frm", "to", "pivot"):
                        if c[k]:
                            c[k] = [round(c[k][i] + shift[i], 3) for i in range(3)]
            side = b[:-3]
            for n in (side + "Arm", side + "Forearm", side + "Hand"):
                m.bones[n] = (m.bones[n][0], [m.bones[n][1][i] + shift[i] for i in range(3)])
        elif "Arm" not in b and "Hand" not in b:
            m.bones[b] = (m.bones[b][0], new)

    rig = {"legs": legs, "arms": ("rightArm", "leftArm", "head", "necklace"), "drivers": ("chest", "body"),
           "follow": {"mane": (.1, .3), "necklace": (.16, .8), "clothFront": (.12, .6), "clothBack": (.14, .7),
                      "head": (.07, .15)}}
    F = lambda dy=0, dz=0, pitch=0: {"f": (dy, dz, pitch)}
    R = lambda x=0, y=0, z=0: {"r": (x, y, z)}

    def idle(t):
        a = wave(t, 3.6)
        p = {"body": {"p": (0, .3 * a - .3, 0)}, "chest": {"r": (2.2 * a - 1, 0, 0)},
             "head": R(-2 * wave(t, 3.6, .15), 4 * wave(t, 3.6, .35)), "jaw": R(-5 - 3 * a),
             "mane": R(1.5 * wave(t, 3.6, .2)), "necklace": R(3 * wave(t, 3.6, .3)),
             "clothFront": R(2 * wave(t, 3.6, .3)), "clothBack": R(-2 * wave(t, 3.6, .35))}
        for s, sx in (("right", 1), ("left", -1)):
            p[s + "Arm"] = R(2 * wave(t, 3.6, .1), 0, sx * (2 + 2 * a))
            p[s + "Forearm"] = R(7 + 3 * wave(t, 3.6, .2))
            p[s + "Hand"] = R(5 * wave(t, 3.6, .3))
        return p

    def move(t):
        T = 1.4
        u = t / T
        step = math.cos(4 * math.pi * u)
        p = {"body": {"p": (.9 * wave(t, T), -.5 - .6 * step, 0), "r": (0, 5 * wave(t, T), -3.5 * wave(t, T))},
             "chest": R(-7 + 3 * wave(t, T / 2, .3), -9 * wave(t, T), 2 * wave(t, T, .1)),
             "head": R(5 - 3 * wave(t, T / 2, .4), 5 * wave(t, T)), "jaw": R(-7 - 4 * step),
             "mane": R(4 * wave(t, T / 2, .45)), "necklace": R(10 * wave(t, T / 2, .45), 0, 5 * wave(t, T, .25)),
             "clothFront": R(12 * wave(t, T / 2, .4)), "clothBack": R(-9 * wave(t, T / 2, .45))}
        for s, sx, ph in (("right", 1, 0), ("left", -1, .5)):
            sw = math.cos(2 * math.pi * (u + ph))     # braco oposto a perna
            p[s + "Arm"] = R(5 - 17 * sw, 0, sx * 7)
            p[s + "Forearm"] = R(26 - 8 * math.cos(2 * math.pi * (u + ph - .1)))
            p[s + "Hand"] = R(6 - 10 * math.cos(2 * math.pi * (u + ph - .2)))
            k = (u + ph) % 1
            if k < .6:
                p[s + "Foot"] = F(0, -4.0 + 8.0 * k / .6)
            else:
                q = (k - .6) / .4
                p[s + "Foot"] = F(3.4 * math.sin(math.pi * q), 4.0 - 8.0 * ease(q, "io"), -20 * math.sin(math.pi * q))
        return p

    def arms(ax, az, fx, hx, ay=0):
        out = {}
        for s, sx in (("right", 1), ("left", -1)):
            out[s + "Arm"] = R(ax, ay * sx, az * sx)
            out[s + "Forearm"] = R(fx)
            out[s + "Hand"] = R(hx)
        return out

    gather = dict(arms(-22, 16, 22, 10), body={"p": (0, -2.6, .6)}, chest=R(-14), head=R(6), jaw=R(-12),
                  clothFront=R(6))
    raised = dict(arms(158, 20, 26, 18), body={"p": (0, .6, 1.6)}, chest=R(17), head=R(6), jaw=R(-42),
                  mane=R(-8), necklace=R(-12), clothFront=R(-6), clothBack=R(6))
    peak = dict(arms(168, 24, 30, 24), body={"p": (0, 1.0, 2.0)}, chest=R(21), head=R(8), jaw=R(-48),
                mane=R(-10), necklace=R(-14), clothFront=R(-8), clothBack=R(8))
    slam = dict(arms(96, 6, 4, -6), body={"p": (0, -7.4, -2.4), "r": (-8, 0, 0)}, chest=R(-38), head=R(44),
                jaw=R(-10), mane=R(12), necklace=R(70), clothFront=R(26), clothBack=R(-24),
                rightFoot=F(0, -3.0), leftFoot=F(0, 1.0))
    settle = dict(arms(94, 8, 10, -2), body={"p": (0, -8.0, -2.4), "r": (-8, 0, 0)}, chest=R(-42), head=R(50),
                  jaw=R(-22), mane=R(-4), necklace=R(86), clothFront=R(30), clothBack=R(-16),
                  rightFoot=F(0, -3.0), leftFoot=F(0, 1.0))
    pull = dict(arms(22, 10, 24, 6), body={"p": (0, -4.0, -1.0), "r": (-4, 0, 0)}, chest=R(-20), head=R(14),
                jaw=R(-8), rightFoot=F(1.4, -1.6))

    clips = {
        "idle": build_clip(m, rig, "idle", 3.6, idle, "loop"),
        "move": build_clip(m, rig, "move", 1.4, move, "loop"),
        "windup": build_clip(m, rig, "windup", 1.0, keyed([(0, {}), (.26, gather, "out"), (.72, raised, "io"),
                                                           (1.0, peak, "out")])),
        "attack": build_clip(m, rig, "attack", .4, keyed([(0, peak), (.2, slam, "in"), (.3, settle, "out"),
                                                          (.4, settle)])),
        "recovery": build_clip(m, rig, "recovery", .9, keyed([(0, settle), (.28, settle), (.58, pull), (.9, {})])),
        "hit": build_clip(m, rig, "hit", .3, keyed([
            (0, {}), (.08, dict(arms(-8, 12, 6, 0), body={"p": (0, -1.0, 1.4)}, chest=R(10, 6, -4),
                                head=R(12, 10, 6), jaw=R(-26)), "out"), (.3, {})])),
    }
    knees = {}
    for s, sx in (("right", 1), ("left", -1)):
        knees.update({s + "Leg": R(34), s + "Shin": R(-72), s + "Foot": R(30)})
    reel = dict(arms(-14, 24, 20, 10), chest=R(16), head=R(20, -10), jaw=R(-44), body={"p": (0, -.5, 1.5)})
    kneel = dict(knees, body={"p": (0, -6, 0)}, chest=R(-16), head=R(-12), jaw=R(-30),
                 **arms(20, 10, 14, 0))
    # tomba de lado sobre o ombro, bracos soltos a frente do corpo
    fall = {"root": {"r": (0, 0, 86), "p": (18, 0, 0)}, "body": R(-6), "chest": R(-6, 0, 3), "head": R(8, -8, -10),
            "jaw": R(-20), "rightArm": R(52, 0, -14), "leftArm": R(84, -20, 18), "rightForearm": R(24),
            "leftForearm": R(10), "leftHand": R(0, 0, 14), "rightLeg": R(34, 0, -4), "rightShin": R(-46), "rightFoot": R(12),
            "leftLeg": R(8, 0, 4), "leftShin": R(-22), "leftFoot": R(8), "mane": R(6), "clothBack": R(-6),
            "necklace": R(20)}
    jolt = dict(fall, root={"r": (0, 0, 77), "p": (16, 0, 0)}, head=R(14, -8, 6))
    clips["death"] = build_clip(m, rig, "death", 1.2, keyed([(0, {}), (.2, reel, "out"), (.52, kneel, "io"),
                                                             (.88, fall, "in"), (.98, jolt, "out"),
                                                             (1.08, fall, "in"), (1.2, fall)]),
                                "hold", ik=False, ground=True)
    clips.update(charge_clips(m, rig, clips["recovery"]["frames"][0][1]))
    clips.update(swipe_clips(m, rig, clips["recovery"]["frames"][0][1]))
    write(m, clips)


# ================================================================ ESPREITADOR
def espreitador():
    m = Model("sem_volta_espreitador")
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 15, 2.5))
    m.bone("chest", "body", (0, 17, 2))
    m.bone("head", "chest", (0, 23.6, -2.8))
    m.bone("jaw", "head", (0, 22, -5.6))
    m.bone("mane", "chest", (0, 24, 1.5))
    m.bone("necklace", "chest", (0, 24.2, -3.8))
    m.bone("clothFront", "body", (0, 15.5, -.8))
    m.bone("clothBack", "body", (0, 15.5, 5.2))
    tail = [(0, 15, 5.0), (.6, 11.6, 9.0), (1.6, 10.2, 13.2), (2.8, 12.2, 16.8), (3.8, 16.4, 18.2), (4.4, 20.4, 16.8),
            (4.6, 22.0, 14.2)]
    tails = ["tail", "tail2", "tail3", "tail4", "tail5", "tail6"]
    for i, n in enumerate(tails):
        m.bone(n, "body" if not i else tails[i - 1], tail[i])
    legs = {}
    for s, sx in SIDES:
        n = "right" if sx > 0 else "left"
        m.bone(n + "Arm", "chest", (5.2 * sx, 23.6, -.8))
        m.bone(n + "Forearm", n + "Arm", (7.6 * sx, 17, .8))
        m.bone(n + "Hand", n + "Forearm", (8.6 * sx, 10.4, -2.6))
        m.bone(n + "Leg", "body", (2.6 * sx, 15, 2.6))
        m.bone(n + "Shin", n + "Leg", (4.6 * sx, 10, -2.4))
        m.bone(n + "Foot", n + "Shin", (4.9 * sx, 4.4, 2.6))
        legs[n + "Foot"] = (n + "Leg", n + "Shin", n + "Foot")

    skin, skin2 = "3a3134", "4c4042"
    m.box("body", "pelvis", (-3.2, 13.2, .2), (3.2, 16.8, 5.2), hide(skin))
    m.box("body", "cinto", (-3.7, 15.4, -.4), (3.7, 16.9, 5.7), rope("71593c"))
    m.box("clothFront", "tanga_f", (-2.2, 6.6, -1.3), (2.2, 16.2, -.5), rag("63502f", 8))
    m.box("clothBack", "tanga_t", (-2.8, 7.6, 5.4), (2.8, 16.2, 6.2), rag("554529", 7))
    for s, sx in SIDES:
        m.xbox("body", f"tanga_lado{s}", sx, 2.8, 4.4, 9.6, 16, .2, 4.4, rag("4c3f2a", 7), [0, 0, 8], [3.4, 16, 2])
    # coluna inclinada: ventre fino e caixa de costelas
    m.seg("chest", "ventre", (0, 16.0, 2.8), (0, 20.4, .6), 4.6, 3.6, ribs(skin, "77665c"))
    m.box("chest", "costelas", (-4.4, 19.0, -2.6), (4.4, 25.4, 2.8), ribs(skin2, "a3917c"), rot=[-16, 0, 0],
          pivot=[0, 19, 1])
    m.box("chest", "dorso", (-4.8, 22.6, -.6), (4.8, 26.6, 4.6), fur(FUR, "bottom", 4), rot=[-18, 0, 0],
          pivot=[0, 24, 2])
    for i, y in enumerate((17.2, 19.4)):
        m.box("chest", f"vertebra{i}", (-.6, y, 3.4 - i * .5), (.6, y + 1.2, 4.6 - i * .5), bone_mat("8d8172", False))
    m.box("mane", "juba", (-3.8, 21.4, 2.6), (3.8, 27.2, 5.6), fur(FUR, "bottom", 7), rot=[-12, 0, 0],
          pivot=[0, 26, 3])
    sp = ((0, 26.6, -.2, 2.6, 2.4, 26, 0), (-2.8, 25.8, 1.0, 2.2, 2.0, 36, -28), (2.8, 25.8, 1.0, 2.2, 2.0, 36, 28),
          (0, 26.6, 2.4, 2.8, 3.0, 46, 0), (-3.6, 25.4, 2.4, 2.2, 2.8, 44, -40), (3.6, 25.4, 2.4, 2.2, 2.8, 44, 40),
          (-1.6, 25.6, 4.6, 2.4, 3.0, 76, -12), (1.8, 24.4, 5.0, 2.4, 3.0, 90, 14), (0, 22.6, 5.2, 2.6, 3.0, 112, 0))
    for i, (x, y, z, w, h, rx, rz) in enumerate(sp):
        m.spike("mane", f"mecha{i}", (x, y, z), w, h, 1.2, rx, rz, sh=.03 * (i % 3 - 1))
    for s, sx in SIDES:
        m.seg("necklace", f"colar{s}", (2.8 * sx, 24.6, -5.0), (.2 * sx, 17.8, -5.0), .9, .7, rope("8d7a56"), ext=.2)
    m.box("necklace", "pingente", (-.9, 15.6, -5.4), (.9, 18.2, -4.6), bone_mat("a8946a", False))
    m.box("necklace", "pingente_b", (.4, 15.4, -5.3), (1.5, 16.8, -4.7), rag("6e4a34", 0))

    # cabeca: mascara felina
    m.box("head", "pescoco", (-1.8, 21.6, -4.2), (1.8, 26.0, -.8), fur(FUR_BACK))
    m.box("head", "cranio", (-3.0, 22.4, -6.2), (3.0, 28.0, -2.2), fur())
    m.box("head", "testa", (-2.8, 24.8, -8.0), (2.8, 28.6, -5.8), bone_mat("cfc2a3"))
    m.box("head", "ponte", (-1.1, 23.4, -9.4), (1.1, 26.0, -7.6), bone_mat("d8ccae"))
    m.box("head", "focinho", (-1.6, 22.0, -11.4), (1.6, 24.4, -7.4), per(bone_mat("cbbd9e"), north=nose("cbbd9e")))
    m.box("head", "trufa", (-.7, 23.8, -11.7), (.7, 24.7, -10.7), solid("201a1a"))
    m.box("head", "talho", (-1.9, 26.4, -8.2), (-1.3, 28.62, -7.9), solid("2a1d1a"), rot=[0, 0, -38],
          pivot=[-1.6, 27.5, -8])
    for s, sx in SIDES:
        m.xbox("head", f"orbita{s}", sx, .8, 2.9, 24.5, 26.2, -8.15, -6.0, solid("140d0d"))
        m.xbox("head", f"olho{s}", sx, 1.1, 3.0, 24.8, 25.8, -8.4, -7.4, eye)
        m.xbox("head", f"sobrolho{s}", sx, .5, 3.2, 26.1, 27.0, -8.6, -7.2, bone_mat("ddd2b4", False),
               [0, 0, 18], [.5, 26.4, -8])
        m.xbox("head", f"zigoma{s}", sx, 1.6, 3.4, 22.8, 24.5, -8.2, -5.0, bone_mat("a99b7f"))
        m.xbox("head", f"presa{s}", sx, .7, 1.5, 20.4, 22.4, -11.2, -10.3, bone_mat("e4dabc", False))
        m.xbox("head", f"orelha{s}", sx, 1.6, 4.4, 27.4, 33.2, -4.8, -3.4, fur(FUR_BACK, "top", 6),
               [0, 0, -18], [2.6, 27.6, -4])
        m.xbox("head", f"orelha_int{s}", sx, 2.4, 3.6, 28.0, 30.6, -5.05, -4.7, solid("523638"),
               [0, 0, -18], [2.6, 27.6, -4])
        m.xbox("head", f"costeleta{s}", sx, 2.4, 4.2, 21.6, 25.2, -5.8, -3.0, fur(FUR, "bottom", 5))
    m.box("head", "dentes", (-1.4, 20.9, -11.2), (1.4, 22.1, -7.6), teeth())
    m.box("jaw", "queixo", (-1.4, 19.4, -10.6), (1.4, 20.7, -5.2), per(bone_mat("968970"), up=solid("58201c")))
    m.box("jaw", "dentes_b", (-1.3, 20.6, -10.5), (1.3, 21.6, -7.8), teeth(True))

    resize(m, ("head", "jaw"), (0, 23.6, -2.8), .86, (0, .9, -.4))
    for s, sx in SIDES:
        n = "right" if sx > 0 else "left"
        a, f, h = n + "Arm", n + "Forearm", n + "Hand"
        m.xbox(a, f"ombro{s}", sx, 4.0, 6.6, 21.8, 25.2, -2.2, 1.2, hide(skin2))
        m.spike(a, f"mecha_o{s}", (5.4 * sx, 24.6, -.2), 2.4, 2.6, 2.4, 24, -34 * sx)
        m.seg(a, f"braco{s}", (5.4 * sx, 23.4, -.8), (7.6 * sx, 17, .8), 2.2, 2.4, hide(skin2))
        m.seg(a, f"faixa{s}", (6.0 * sx, 21.6, -.4), (6.5 * sx, 20.2, 0), 2.8, 3.0, rag("8a6c47", 0), ext=0)
        m.seg(f, f"antebraco{s}", (7.6 * sx, 17.2, .8), (8.6 * sx, 10.4, -2.6), 2.5, 2.7, hide(skin))
        m.seg(f, f"franja{s}", (7.7 * sx, 17.6, 1.9), (8.2 * sx, 13.6, .2), 2.0, 1.8, fur(FUR, "bottom", 5), ext=0)
        m.seg(f, f"pulso{s}", (8.4 * sx, 12.0, -1.8), (8.55 * sx, 10.8, -2.4), 3.1, 3.3, hide("56474a"), ext=0)
        m.box(h, f"palma{s}", (8.7 * sx - 1.6, 8.2, -4.4), (8.7 * sx + 1.6, 10.8, -1.4), hide("5a4b4c"))
        for i, dx in enumerate((-1.15, 0, 1.15)):
            x = 8.7 * sx + dx
            m.seg(h, f"dedo{s}{i}", (x, 9.0, -3.4), (x + dx * .35, 5.6, -4.6), 1.0, 2.5, hide("5a4a4a"), ext=.3)
            m.seg(h, f"garra{s}{i}", (x + dx * .35, 5.8, -4.6), (x + dx * .45, 3.4, -4.2), .8, 1.3,
                  horn_mat("6d6250", "cfc3a4"), ext=.3)

        leg, sh, ft = n + "Leg", n + "Shin", n + "Foot"
        m.seg(leg, f"coxa{s}", (2.6 * sx, 15.2, 2.8), (4.6 * sx, 10, -2.4), 3.0, 3.4, hide(skin2))
        m.seg(leg, f"calca{s}", (2.8 * sx, 14.6, 2.2), (4.2 * sx, 11.0, -1.4), 3.5, 3.9, rag("4d3f2a", 5), ext=0)
        m.seg(sh, f"canela{s}", (4.6 * sx, 10.2, -2.4), (4.9 * sx, 4.4, 2.6), 2.4, 2.6, hide(skin))
        m.box(sh, f"joelho{s}", (4.6 * sx - 1.6, 8.4, -4.0), (4.6 * sx + 1.6, 10.8, -1.4), fur(FUR, "bottom", 4))
        m.seg(ft, f"metatarso{s}", (4.9 * sx, 4.6, 2.6), (5.2 * sx, 1.25, .2), 2.1, 2.2, hide("40363a"))
        m.box(ft, f"pe{s}", (5.2 * sx - 1.7, 0, -2.4), (5.2 * sx + 1.7, 1.8, 1.6), hide("57494a"))
        for i, dx in enumerate((-1.15, 0, 1.15)):
            m.box(ft, f"unha{s}{i}", (5.2 * sx + dx - .5, 0, -3.8), (5.2 * sx + dx + .5, 1.1, -2.2),
                  bone_mat("8f8370", False))

    for i, n in enumerate(tails):
        w = 2.5 - .26 * i
        m.seg(n, f"cauda{i}", tail[i], tail[i + 1], w, w, fur(FUR_WORN, tips=.3) if i % 2 else hide("4a3f42"),
              ext=.5, up=True)

    # postura aberta do concept: joelhos, cotovelos e maos para fora
    for s, sx in (("right", 1), ("left", -1)):
        for bone, dx0, dx1 in (("Arm", 0, .9), ("Forearm", .9, 1.5), ("Hand", 1.5, 1.5),
                               ("Leg", 0, 1.1), ("Shin", 1.1, 1.3), ("Foot", 1.3, 1.3)):
            b = s + bone
            piv = m.bones[b][1]
            for c in m.cubes:
                if c["bone"] != b:
                    continue
                mid = c["pivot"][1] if c["pivot"] else (c["frm"][1] + c["to"][1]) / 2
                top = piv[1]
                low = {"Arm": 17, "Forearm": 10.4, "Leg": 10, "Shin": 4.4}.get(bone)
                k = 0 if low is None else max(0.0, min(1.0, (top - mid) / (top - low)))
                dx = (dx0 + (dx1 - dx0) * k) * sx
                for key in ("frm", "to", "pivot"):
                    if c[key]:
                        c[key] = [round(c[key][0] + dx, 3)] + c[key][1:]
            m.bones[b] = (m.bones[b][0], [piv[0] + dx0 * sx, piv[1], piv[2]])

    follow = {n: (.04 + .035 * i, .35 + .12 * i) for i, n in enumerate(tails)}
    follow.update(mane=(.07, .2), necklace=(.12, .9), clothFront=(.1, .5), clothBack=(.11, .5))
    rig = {"legs": legs, "arms": ("rightArm", "leftArm"), "drivers": ("chest", "body"), "follow": follow}
    F = lambda dy=0, dz=0, pitch=0: {"f": (dy, dz, pitch)}
    R = lambda x=0, y=0, z=0: {"r": (x, y, z)}

    def tail_wave(p, t, T, ax, ay, lag=.11):
        for i, n in enumerate(tails):
            p[n] = R(ax * wave(t, T, lag * i + .1), ay * wave(t, T, lag * i))

    def idle(t):
        a = wave(t, 2.4)
        p = {"body": {"p": (0, .3 * a - .3, 0)}, "chest": R(2 * a - 1), "jaw": R(-6 - 4 * max(0, wave(t, .8))),
             "head": R(-2 * a, 9 * wave(t, 2.4, .2), 5 * wave(t, 2.4, .45)),
             "mane": R(2 * wave(t, 2.4, .2)), "necklace": R(3 * wave(t, 2.4, .25)),
             "clothFront": R(2 * wave(t, 2.4, .3))}
        for s, sx in (("right", 1), ("left", -1)):
            p[s + "Arm"] = R(3 * wave(t, 2.4, .1), 0, sx * 2 * a)
            p[s + "Forearm"] = R(4 * wave(t, 2.4, .25))
            p[s + "Hand"] = R(9 * wave(t, 1.2, .3 + sx * .1))
        tail_wave(p, t, 2.4, 4, 9)
        return p

    def move(t):
        T = .8
        u = t / T
        p = {"body": {"p": (0, -1.4 - .6 * math.cos(4 * math.pi * u), 0), "r": (0, 6 * wave(t, T), 0)},
             "chest": R(-8 + 3 * wave(t, T / 2, .25), -10 * wave(t, T)), "head": R(8, 4 * wave(t, T)),
             "jaw": R(-9), "mane": R(5 * wave(t, T / 2, .45)), "necklace": R(12 * wave(t, T / 2, .45)),
             "clothFront": R(12 * wave(t, T / 2, .4)), "clothBack": R(-10 * wave(t, T / 2, .45))}
        for s, sx, ph in (("right", 1, 0), ("left", -1, .5)):
            sw = math.cos(2 * math.pi * (u + ph))
            p[s + "Arm"] = R(-30 * sw, 0, sx * 5)
            p[s + "Forearm"] = R(14 - 12 * math.cos(2 * math.pi * (u + ph - .1)))
            p[s + "Hand"] = R(-14 * math.cos(2 * math.pi * (u + ph - .2)))
            k = (u + ph) % 1
            if k < .58:
                p[s + "Foot"] = F(0, -3.8 + 7.6 * k / .58)
            else:
                q = (k - .58) / .42
                p[s + "Foot"] = F(4.0 * math.sin(math.pi * q), 3.8 - 7.6 * ease(q, "io"), -35 * math.sin(math.pi * q))
        tail_wave(p, t, T, 6, 7, .14)
        return p

    def tl(x, y):
        return {n: R(x, y) for n in tails}

    cock = dict(tl(-3, 9), body={"p": (0, -2.4, 1.2), "r": (0, -10, 0)}, chest=R(4, -34, 6), head=R(2, 38, -6),
                jaw=R(-30), rightArm=R(70, -30, 66), rightForearm=R(58, 0, 0), rightHand=R(24),
                leftArm=R(48, 0, -10), leftForearm=R(30), leftHand=R(8), mane=R(-8), rightFoot=F(0, 1.6),
                leftFoot=F(0, -1.6))
    swipe = dict(tl(2, -9), body={"p": (0, -2.8, -3.6), "r": (0, 8, 0)}, chest=R(-24, 34, -6), head=R(16, -32, 6),
                 jaw=R(-40), rightArm=R(96, 36, -6), rightForearm=R(8), rightHand=R(-18),
                 leftArm=R(-42, 0, -34), leftForearm=R(20), leftHand=R(0), mane=R(10),
                 rightFoot=F(0, -5.0), leftFoot=F(0, 0))
    over = dict(swipe, chest=R(-28, 44, -9), rightArm=R(62, 62, -26), rightHand=R(-30), head=R(16, -40, 6))
    ready = dict(tl(0, 4), body={"p": (0, -1.6, -1.2)}, chest=R(-8, 10), head=R(6, -10), jaw=R(-12),
                 rightArm=R(14, 10, 8), rightForearm=R(16), leftArm=R(-8, 0, -8), rightFoot=F(1.6, -2.0))

    clips = {
        "idle": build_clip(m, rig, "idle", 2.4, idle, "loop"),
        "move": build_clip(m, rig, "move", .8, move, "loop"),
        "windup": build_clip(m, rig, "windup", .4, keyed([(0, {}), (.3, cock, "out"), (.4, cock)])),
        "attack": build_clip(m, rig, "attack", .2, keyed([(0, cock), (.1, swipe, "in"), (.2, over, "out")])),
        "recovery": build_clip(m, rig, "recovery", .7, keyed([(0, over), (.16, over), (.42, ready), (.7, {})])),
        "hit": build_clip(m, rig, "hit", .3, keyed([
            (0, {}), (.07, dict(tl(5, 6), body={"p": (0, -1.2, 1.6)}, chest=R(14, 12, -8), head=R(16, -20, 14),
                                jaw=R(-30), rightArm=R(30, 0, 26), leftArm=R(16, 0, -30), mane=R(-10)), "out"),
            (.3, {})])),
    }
    kn = {}
    for s in ("right", "left"):
        kn.update({s + "Leg": R(36), s + "Shin": R(-76), s + "Foot": R(32)})
    reel = dict(tl(-4, 6), chest=R(24, 10), head=R(30, -12), jaw=R(-44), body={"p": (0, -.6, 1.6)},
                rightArm=R(46, 0, 34), leftArm=R(30, 0, -34))
    kneel = dict(kn, body={"p": (0, -5, 0)}, chest=R(-14, -8), head=R(-20), jaw=R(-30), rightArm=R(26, 0, 12),
                 leftArm=R(22, 0, -12), **tl(3, 4))
    # tomba de lado, encolhido
    curl = {"root": {"r": (0, 0, -86), "p": (-12, 0, 0)}, "body": R(-6), "chest": R(-14, 0, 4), "head": R(-10, 8, -12), "jaw": R(-24),
            "rightArm": R(56, 0, 10), "rightForearm": R(30), "leftArm": R(24, 0, -4), "leftForearm": R(44),
            "rightLeg": R(30, 0, 4), "rightShin": R(-48), "rightFoot": R(14), "leftLeg": R(10, 0, -4),
            "leftShin": R(-24), "leftFoot": R(8), "mane": R(6), "necklace": R(20)}
    curl.update({n: R(-4, 0) for n in tails})
    jolt = dict(curl, root={"r": (0, 0, -78), "p": (-10, 0, 0)}, head=R(8, 0, 4))
    clips["death"] = build_clip(m, rig, "death", 1.2, keyed([(0, {}), (.2, reel, "out"), (.5, kneel, "io"),
                                                             (.86, curl, "in"), (.96, jolt, "out"),
                                                             (1.06, curl, "in"), (1.2, curl)]),
                                "hold", ik=False, ground=True)
    write(m, clips)


BUILD = {"sem_volta_fera": fera, "sem_volta_chifrudo": chifrudo, "sem_volta_espreitador": espreitador}

if __name__ == "__main__":
    for k in sys.argv[1:] or BUILD:
        BUILD[k]()
