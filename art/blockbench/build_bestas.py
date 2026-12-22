#!/usr/bin/env python3
"""Fonte das bestas do Overworld: verme_dunas, urso_musgo, alcateia_sombra.
Alvos: docs/concept/ref_raw/enemy_{dune_worm,moss_bear,shadow_wolf}_1.webp e
docs/concept/turnaround/verme_dunas.webp.

Gera .bbmodel, manifest e texturas (cor, glow, mer) de forma deterministica, reusando a
base de build_dis_semvolta.py (cubos, atlas, cinematica, escrita).
Frente = -Z, +X = direita do bicho. +X de rotacao levanta o que aponta para a frente.
Rodar: /usr/bin/python3 art/blockbench/build_bestas.py [id ...] [--check]
"""
import json
import math
import sys

from build_dis_semvolta import (HERE, Model, add, bone_mat, corners, ease, euler, fur, hexc, hide, lean,
                                mat_rot, mix, per, posed_bounds, rnd, solid, teeth, tone, wave, world, write, xf)

TAU = 2 * math.pi
I3 = ((1, 0, 0), (0, 1, 0), (0, 0, 1))


def mm(*ms):
    out = I3
    for b in ms:
        out = tuple(tuple(sum(out[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))
    return out


def rv(R, v):
    return [sum(R[i][j] * v[j] for j in range(3)) for i in range(3)]


def vadd(a, b):
    return [a[i] + b[i] for i in range(3)]


def obox(m, bone, name, c, size, R, paint):
    """caixa centrada em c com orientacao R (matriz)."""
    frm = [c[i] - size[i] / 2 for i in range(3)]
    to = [c[i] + size[i] / 2 for i in range(3)]
    m.box(bone, name, frm, to, paint, rot=euler(R), pivot=list(c))


# ================================================================ pintura
def stone(base, sh=0.0, strata=True):
    """arenito: camadas, manchas 2x2, quina clara em cima, sombra embaixo, rachaduras."""
    c = hexc(base)

    def p(f, u, v, W, H, s):
        r = rnd(s, f, u // 2, v // 2)
        col = tone(c, -.11) if r < .14 else tone(c, .12) if r > .86 else c
        if strata and f not in ("up", "down") and (v + s % 3) % 4 == 3:
            col = tone(col, -.13)
        if rnd(s, f, u, v, "pit") < .02:
            col = tone(c, -.36)
        if f == "up":
            col = tone(col, .16)
        elif f == "down":
            col = tone(col, -.34)
        else:
            if v == 0:
                col = tone(col, .3)
            elif v == H - 1:
                col = tone(col, -.3)
            elif v > H * .65:
                col = tone(col, -.18)
        if u == 0:
            col = tone(col, .1)
        elif u == W - 1:
            col = tone(col, -.24)
        if W > 4 and H > 4 and s % 3 == 0 and f in ("north", "up"):
            x = int(W * (.2 + .6 * rnd(s, f, "cx"))) + (v // 2) % 2
            if u == x and v < H * .65:
                col = tone(c, -.5)
        return tone(col, sh)
    return p


def disk(r_in, cols, ribs=16, glow_to=0.0, spin=0.0):
    """anel/disco redondo recortado nas faces norte/sul. cols: do centro para a borda."""
    pal = [hexc(h) for h in cols]

    def p(f, u, v, W, H, s):
        if f not in ("north", "south"):
            return None
        dx, dy = (u + .5) / W * 2 - 1, (v + .5) / H * 2 - 1
        r = math.hypot(dx, dy)
        if r > 1.02 or r < r_in:
            return None
        t = (r - r_in) / max(.01, 1 - r_in)
        col = pal[min(len(pal) - 1, int(t * len(pal)))]
        k = int((math.atan2(dy, dx) / TAU + spin) * ribs)
        if k % 2 and r > .2:
            col = tone(col, -.24)
        if rnd(s, u // 2, v // 2) < .18:
            col = tone(col, -.18)
        if r > .9:
            col = tone(col, .14)
        if r < glow_to:
            heat = 1 - r / glow_to
            col = hexc("ffd27a") if heat > .72 else hexc("ff6a24") if heat > .45 else hexc("e8241a") if heat > .18 \
                else hexc("a80c10")
            return ("glow", col)
        return col
    return p


def ivory(h="f4dfae", sh=0.0):
    c = hexc(h)

    def p(f, u, v, W, H, s):
        col = tone(c, -.3 if v > H * .66 else -.1 if v > H * .33 else .08)
        if u == W - 1 and W > 1:
            col = tone(col, -.2)
        if f == "down":
            col = tone(col, -.3)
        return tone(col, sh)
    return p


def moss(sh=0.0, teeth_=None, depth=5, pal=("547030", "70903a", "8cae46", "b0cc5c")):
    a, b, c, d = (hexc(h) for h in pal)

    def p(f, u, v, W, H, s):
        side = f not in ("up", "down")
        if teeth_ and f == "down":
            return None
        if teeth_ and side:
            drop = int(depth * rnd(s, f, u // 2, "d") ** 1.3) + (u % 2)
            if H - 1 - v < min(drop, H - 2):
                return None
        r = rnd(s, f, u // 2, v // 2)
        col = a if r < .2 else b if r < .6 else c if r < .9 else d
        g = rnd(s, f, u, v, "g")
        col = d if g < .07 else tone(col, -.25) if g > .9 else col
        if f == "up":
            col = tone(col, .08)
        elif f == "down":
            col = tone(col, -.4)
        else:
            col = tone(col, .1 if v < 2 else -.16 if v > H * .7 else 0)
        return tone(col, sh)
    return p


def vines(sh=0.0):
    """fios pendentes em plano recortado."""
    cols = [hexc(h) for h in ("4a6428", "68862f", "87a53e")]

    def p(f, u, v, W, H, s):
        if f in ("up", "down"):
            return None
        k = u // 2
        ln = H * (.3 + .7 * rnd(s, k, "len"))
        wob = (u % 2 == int(rnd(s, k, (v + s) // 3) < .5))
        if v > ln or not (wob or (v + k) % 5 == 0 or v < 2):
            return None
        return tone(cols[int(rnd(s, k, v // 2) * 3)], sh - (.15 if v > ln - 2 else 0))
    return p


def fern(f, u, v, W, H, s):
    """fronde: haste no meio e folhas em V."""
    if f in ("up", "down"):
        return None
    mid = (W - 1) / 2
    d = abs(u - mid)
    if d < .8:
        return hexc("5a7a2c")
    span = mid * (.35 + .65 * min(1.0, v / max(1, H * .55)))
    if d <= span and (v + int(d * .8) + s) % 3 != 0:
        return tone(hexc("a8d254" if d > span - 1.2 else "88b03e"), -.1 if (u + v) % 4 == 0 else 0)
    return None


def shroom_cap(f, u, v, W, H, s):
    c = hexc("ff9a34")
    if f == "down":
        return hexc("e8c89a")
    if rnd(s, f, u // 2, v // 2) < .16:
        return hexc("f6dfa8")
    if f == "up":
        return tone(c, .16 if (u + v) % 3 == 0 else .06)
    return tone(c, -.28 if v == H - 1 else .1 if v == 0 else -.06)


def glow_eye(core, rim):
    def p(f, u, v, W, H, s):
        if f not in ("north", "east", "west"):
            return solid("0d1210")(f, u, v, W, H, s)
        mid = abs(u - (W - 1) / 2) < max(.6, W / 4) and v < max(1, H - 1)
        return ("glow", hexc(core if mid else rim))
    return p


def cracked(base_painter, glow="39e6a0", density=.5):
    """veias luminosas em zigue-zague sobre o pelo."""
    def p(f, u, v, W, H, s):
        col = base_painter(f, u, v, W, H, s)
        if col is None or f in ("down", "up") or H < 5 or W < 4 or rnd(s, f, "has") > density:
            return col
        x = int(W * (.2 + .6 * rnd(s, f, "x"))) + (-1, 0, 1, 0)[(v // 2 + s) % 4]
        top = int(H * .15 * (1 + 2 * rnd(s, f, "y")))
        if top <= v < top + max(3, H // 2) and u == x:
            return ("glow", hexc(glow) if v % 3 else hexc("9dffd2"))
        return col
    return p


# ================================================================ animacao
def frames_of(length):
    """quadros de 1/24 s do Blockbench e um ultimo exatamente no fim do clipe."""
    ts = [i / 24 for i in range(int(math.ceil(length * 24 - 1e-6)))]
    return ts + [length]


def ik2(m, pose, chain, dz, lift, pitch, bend):
    """IK no plano YZ. bend=-1 joelho para a frente, +1 cotovelo para tras. O ponto mais
    baixo do pe fica em y=lift; o tornozelo fica em z de repouso + dz."""
    hip, knee, foot = chain
    ankle = m.bones[foot][1]
    cubes = [c for c in m.cubes if c["bone"] == foot]
    tz = ankle[2] + dz
    base, k = 0.0, m.bones[hip][0]
    while k:
        base += pose.get(k, {}).get("r", (0, 0, 0))[0]
        k = m.bones[k][0]
    hz = pose.get(hip, {}).get("r", (0, 0, 0))[2]
    u = [m.bones[knee][1][i] - m.bones[hip][1][i] for i in (1, 2)]
    w = [ankle[i] - m.bones[knee][1][i] for i in (1, 2)]
    fold = abs(math.degrees(math.atan2(u[0] * w[1] - u[1] * w[0], u[0] * w[0] + u[1] * w[1])))
    lo, hi = (-115, fold - 5) if bend < 0 else (5 - fold, 115)   # nunca passa do joelho reto
    ty = ankle[1] + lift
    a, b = -base - bend * 6, bend * 6.0

    def res(a, b):
        pose[hip] = {"r": (a, 0, hz)}
        pose[knee] = {"r": (b, 0, 0)}
        q = world(m, pose, knee, ankle)
        return q[1] - ty, q[2] - tz

    for _ in range(4):
        for _ in range(60):
            ry, rz = res(a, b)
            if ry * ry + rz * rz < 1e-5:
                break
            ay, az = res(a + 1, b)
            by, bz = res(a, b + 1)
            j11, j12, j21, j22 = ay - ry, by - ry, az - rz, bz - rz
            lam = .001
            n11, n12, n22 = j11 * j11 + j21 * j21 + lam, j11 * j12 + j21 * j22, j12 * j12 + j22 * j22 + lam
            g1, g2 = j11 * ry + j21 * rz, j12 * ry + j22 * rz
            det = n11 * n22 - n12 * n12
            a -= max(-8, min(8, (n22 * g1 - n12 * g2) / det))
            b = max(lo, min(hi, b - max(-8, min(8, (n11 * g2 - n12 * g1) / det))))
        res(a, b)
        pose[foot] = {"r": (pitch - base - a - b, 0, 0)}
        low = min(world(m, pose, foot, p)[1] for c in cubes for p in corners(c))
        if abs(low - lift) < .03:
            break
        ty += lift - low


def plant(m, pose, rig, feet):
    for leg, (dz, lift, pitch) in feet.items():
        ik2(m, pose, rig["legs"][leg], dz, lift, pitch, rig["bend"][leg])


def clip(m, rig, name, length, fn, loop="once", follow=True, fix=None):
    """fn(t) -> pose; pose["_feet"] = {pe: (dz, lift, pitch)} resolvido por IK no fim."""
    frames = []
    for t in frames_of(length):
        pose = fn(t)
        feet = pose.pop("_feet", {})
        if follow and loop != "loop" and name != "death":
            fade = max(0.0, min(1.0, t / .1, (length - t) / .1))
            for bone, (lag, gain) in rig["follow"].items():
                past, now = fn(max(0.0, t - lag)), fn(t)
                d = sum(past.get(b, {}).get("r", (0, 0, 0))[0] - now.get(b, {}).get("r", (0, 0, 0))[0]
                        + 4 * (past.get(b, {}).get("p", (0, 0, 0))[2] - now.get(b, {}).get("p", (0, 0, 0))[2])
                        for b in rig["drivers"])
                add(pose, bone, "r", (max(-24, min(24, d * gain)) * fade, 0, 0))
        plant(m, pose, rig, feet)
        if fix:
            fix(t, pose)
        frames.append((round(t, 4), pose))
    if name in ("windup", "attack", "death"):
        loop = "hold"  # segura o ultimo quadro ate o proximo estado; "once" piscaria a pose de repouso
    return {"length": length, "loop": loop, "frames": frames}


def keys(ks):
    """[(t, pose, ease)] -> t -> pose (os pes em _feet interpolam junto)."""
    def split(p):
        q = dict(p)
        feet = q.pop("_feet", {})
        return q, feet

    def fn(t):
        t = min(max(t, ks[0][0]), ks[-1][0])
        for (t0, a, *_), (t1, b, *kind) in zip(ks, ks[1:]):
            if t <= t1 + 1e-9:
                k = ease((t - t0) / (t1 - t0), kind[0] if kind else "io")
                (pa, fa), (pb, fb) = split(a), split(b)
                out = mix(pa, pb, k)
                feet = {}
                for leg in sorted(set(fa) | set(fb)):
                    x, y = fa.get(leg, (0, 0, 0)), fb.get(leg, (0, 0, 0))
                    feet[leg] = tuple(x[i] + (y[i] - x[i]) * k for i in range(3))
                if feet:
                    out["_feet"] = feet
                return out
        return mix(ks[-1][1], {}, 0)
    return fn


def solved(m, rig, pose, legs):
    """pose-chave com as patas `legs` = {pe: (dz, lift, pitch)} ja convertidas em angulos (FK depois)."""
    p = {k: dict(v) for k, v in pose.items() if k != "_feet"}
    plant(m, p, rig, legs)
    if "_feet" in pose:
        p["_feet"] = pose["_feet"]
    return p


def above_ground(m, rig, paws, dz_of):
    """pata em voo livre (FK) que atravessaria o chao e assentada por IK."""
    def fix(t, pose):
        for paw in paws:
            cubes = [c for c in m.cubes if c["bone"] == paw]
            low = min(world(m, pose, paw, p)[1] for c in cubes for p in corners(c))
            if low < -.05:
                ankle = m.bones[paw][1]
                z = world(m, pose, paw, ankle)[2] - ankle[2]
                ik2(m, pose, rig["legs"][paw], z, 0.0, 0.0, rig["bend"][paw])
    return fix


def grounded(length):
    """morte: nada atravessa o chao e no fim o corpo encosta nele."""
    def wrap(m):
        solid_ = Model(m.stem)          # panos e cipos nao sustentam o corpo
        solid_.bones = m.bones

        def fix(t, pose):
            solid_.cubes = [c for c in m.cubes if not c["name"].startswith(("cipo", "samambaia"))]
            y = posed_bounds(solid_, pose)[0][1]
            k = min(1.0, t / (length * .75))
            add(pose, "root", "p", (0, -y if y < 0 else -y * k * k, 0))
        return fix
    return wrap


def gait(u, duty, stride, lift, pitch_air=-25, center=0.0):
    """pata em u (0..1): apoio em [0, duty) recuando em velocidade constante, depois voo."""
    u %= 1
    if u < duty:
        return (center - stride / 2 + stride * u / duty, 0.0, 0.0)
    q = (u - duty) / (1 - duty)
    w = math.sin(math.pi * q)
    # hermite: sai e chega com a velocidade do apoio, sem tranco
    v = stride / duty * (1 - duty)
    a, b = center + stride / 2, center - stride / 2
    q2, q3 = q * q, q * q * q
    z = (2 * q3 - 3 * q2 + 1) * a + (q3 - 2 * q2 + q) * v + (-2 * q3 + 3 * q2) * b + (q3 - q2) * v
    return (z, lift * w, pitch_air * w)


def save(m, clips, vbox):
    write(m, clips)
    path = HERE / f"{m.stem}.bbmodel"
    bb = json.loads(path.read_text())
    bb["visible_box"] = vbox
    for a in bb["animations"]:
        # o exportador arredonda as chaves para `snapping`: 600 guarda 1/24 s e o fim exato (.72, .8)
        a["snapping"] = 600
        for an in a["animators"].values():
            for k in an["keyframes"]:
                k["interpolation"] = "linear"
    path.write_text(json.dumps(bb, indent=1))


# ================================================================ VERME DAS DUNAS
SEG_L = 4.7
SEG_PITCH = (22, 30, 16, -8, -32, -56, -76, -92)
SEG_ROLL = (6, -6, -12, -6, 4, 6, 2, 0)
SEG_R = (6.0, 5.5, 5.1, 4.9, 5.0, 5.2, 5.6, 6.1)
SAND = ("f0cd90", "e2b676", "f6dba6", "d39f64", "e9c284")


def verme():
    m = Model("verme_dunas")
    m.bone("root", None, (0, 0, 0))
    m.bone("mound", "root", (0, 0, 5))
    for i in range(3):
        m.bone(f"rubble{i}", "root", (0, 0, 5))

    # coluna: uma cadeia continua de aneis sobrepostos
    pos, spine = [0.0, 5.0, 5.0], []
    for i in range(8):
        R = mat_rot(SEG_PITCH[i], 0, SEG_ROLL[i])
        a = rv(R, (0, 1, 0))
        spine.append((list(pos), R, a))
        m.bone(f"seg{i}", "root" if i == 0 else f"seg{i - 1}", pos)
        pos = vadd(pos, [x * SEG_L for x in a])
    end, endR = pos, spine[-1][1]

    core = hide("5e2f22", .7)
    for i, (p0, R, a) in enumerate(spine):
        b = f"seg{i}"
        r = SEG_R[i]
        mid = vadd(p0, [x * SEG_L / 2 for x in a])
        side = r * 1.36
        for k, ang in enumerate((0, 45)):
            obox(m, b, f"miolo{i}_{k}", mid, (side, SEG_L + 3.0 - k * .3, side), mm(R, mat_rot(0, ang, 0)), core)
        n = 8
        for k in range(n):
            th = k * 360 / n + (22.5 if i % 2 else 0) + 7 * (rnd(i, k, "th") - .5)
            rr = r - .5 + .9 * rnd(i, k, "r")
            h = SEG_L + .4 + .6 * rnd(i, k, "h")
            Ro = mm(R, mat_rot(0, th, 0))
            c = vadd(mid, rv(Ro, (0, -.5 + rnd(i, k, "y"), -rr)))
            col = SAND[(i * 2) % len(SAND)] if rnd(i, k, "c") < .72 else SAND[int(rnd(i, k, "c2") * len(SAND))]
            obox(m, b, f"placa{i}_{k}", c, (2 * r * .43 + .5 * rnd(i, k, "w"), h, 2.0),
                 mm(Ro, mat_rot(14 + 6 * rnd(i, k, "f"), 0, 6 * (rnd(i, k, "z") - .5))), stone(col, -.09 * (i % 2), False))
        # cristas no dorso
        for k, th in enumerate((180 + (22 if i % 2 else -20), 90 if i % 2 else 270)):
            Ro = mm(R, mat_rot(0, th, 0))
            c = vadd(mid, rv(Ro, (0, -.6, -(r + 1.3))))
            obox(m, b, f"crista{i}_{k}", c, (2.3 - .5 * k, 2.8 - .4 * k, 2.2), mm(Ro, mat_rot(30, 14, 0)),
                 stone(SAND[(i + 2 * k) % 5], .06, False))

    # cabeca: colar de pedras, goela redonda em tres profundidades, dentes e petalas
    m.bone("head", "seg7", end)
    hx, hy, hz = end
    cz = hz - 1.0
    hc = lambda dx, dy, dz: (hx + dx, hy + dy, cz + dz)
    Rz = lambda ang: mat_rot(0, 0, ang)
    # pescoco largo atras da boca
    for k, ang in enumerate((0, 45)):
        obox(m, "head", f"nuca{k}", hc(0, 0, 1.6), (10.4, 10.4, 3.2 - .3 * k), Rz(ang), core)
    for k, (kx, ky, kz, sz) in enumerate(((-1.8, 8.6, -.4, 2.8), (2.6, 8.0, -2.6, 2.2), (.4, 8.2, 1.6, 2.0))):
        obox(m, "head", f"calombo{k}", hc(kx, ky, kz), (sz, sz * .8, sz), mat_rot(20, 30 * k, 10),
             stone(SAND[(k + 3) % 5], .04, False))
    N = 10
    for k in range(N):
        ang = k * 360 / N + 18
        Ra = Rz(ang)
        # casca externa (aponta para fora do eixo e para tras)
        c = vadd(hc(0, 0, -1.4), rv(Ra, (0, 6.7, 0)))
        obox(m, "head", f"colar{k}", vadd(c, (0, 0, 1.0 * (k % 2) - .3)), (4.3, 2.4 + .8 * (k % 3 == 0), 3.2 + 1.8 * (k % 2)),
             mm(Ra, mat_rot(-16 + 8 * (k % 2), 0, 0)), stone(SAND[k % 5], .02))
        c = vadd(hc(0, 0, -4.2), rv(Ra, (0, 7.2, 0)))
        obox(m, "head", f"beico{k}", c, (3.9, 2.6, 2.6), Ra, stone(SAND[(k + 2) % 5], .1, False))
    m.box("head", "gengiva", hc(-7.4, -7.4, -4.9), hc(7.4, 7.4, -4.6),
          disk(.66, ("9c1a16", "b82a20", "b0402c", "c8784c"), 20))
    m.box("head", "garganta", hc(-5.6, -5.6, -2.9), hc(5.6, 5.6, -2.6),
          disk(.5, ("7a0a0c", "a01612", "bc2a1c"), 14, spin=.03))
    m.box("head", "fundo", hc(-4.6, -4.6, -.7), hc(4.6, 4.6, -.4),
          disk(0, ("d81c10", "a80e0c", "5c060a"), 10, glow_to=.85))
    for k in range(14):
        ang = math.radians(k * 360 / 14)
        sx, sy = math.sin(ang), math.cos(ang)
        ln = 2.0 if k % 2 == 0 else 1.3
        base = hc(5.5 * sx, 5.5 * sy, -5.0)
        tip = hc((5.5 - ln) * sx, (5.5 - ln) * sy, -6.1)
        m.seg("head", f"dente{k}", base, tip, .85, .85, ivory(), ext=.25, up=True)
    for k in range(9):
        ang = math.radians(k * 40 + 20)
        sx, sy = math.sin(ang), math.cos(ang)
        m.seg("head", f"dente_int{k}", hc(3.9 * sx, 3.9 * sy, -3.0), hc(2.7 * sx, 2.7 * sy, -3.6), .7, .7,
              ivory("d9b98c", -.08), ext=.2, up=True)
    petals = []
    for k in range(8):
        deg = k * 45
        sx, sy = math.sin(math.radians(deg)), math.cos(math.radians(deg))
        name = f"petal{k}"
        piv = hc(7.2 * sx, 7.2 * sy, -4.0)
        m.bone(name, "head", piv)
        petals.append((name, sx, sy))
        big = 1.0 if k % 2 == 0 else .78
        Ra = Rz(-deg)
        p1 = hc(8.2 * sx, 8.2 * sy, -5.6)
        p2 = hc((9.2 + .9 * big) * sx, (9.2 + .9 * big) * sy, -7.4 - 1.4 * big)
        obox(m, name, f"petala{k}", p1, (4.4 * big, 2.3, 4.0), mm(Ra, mat_rot(20, 0, 0)),
             stone(SAND[(k + 1) % 5], .06, False))
        obox(m, name, f"petala_ponta{k}", p2, (2.7 * big, 1.7, 3.2), mm(Ra, mat_rot(36, 0, 0)),
             stone("e0a068", .04, False))
        m.seg(name, f"petala_dente{k}", hc(8.0 * sx, 8.0 * sy, -7.0 - .6 * big),
              hc(6.3 * sx, 6.3 * sy, -8.4 - 1.6 * big), 1.0, 1.0, ivory(), ext=.3, up=True)
    head_bones = ("head",) + tuple(p[0] for p in petals)
    lean(m, head_bones[:1], end, -4)
    lean(m, head_bones[1:], end, -4)
    for n, *_ in petals:
        par, piv = m.bones[n]
        m.bones[n] = (par, xf(piv, end, mat_rot(-4, 0, 0)))

    # monte de entulho
    core_m = stone("a87c4e", -.08)
    m.box("mound", "monte_base", (-8.5, 0, -2.5), (8.5, 2.6, 12.5), core_m)
    obox(m, "mound", "monte_base2", (0, 1.4, 5), (15, 2.8, 15), mat_rot(0, 45, 0), core_m)
    obox(m, "mound", "monte_alto", (0, 3.4, 5.2), (11.5, 3.2, 11.5), mat_rot(0, 22, 0), stone("b58a58", -.04))
    for i in range(30):
        ang = TAU * i / 18 + rnd(i, "a") * .5
        ring = 0 if i < 18 else 1
        rad = (10.6 + 3.4 * rnd(i, "d")) if ring == 0 else (7.4 + 1.5 * rnd(i, "d"))
        s = (1.8 + 3.8 * rnd(i, "s") ** 2) if ring == 0 else (2.6 + 2.6 * rnd(i, "s"))
        c = (rad * math.sin(ang), s * .42 + (0 if ring == 0 else 2.2), 5 + rad * math.cos(ang))
        R = mat_rot(55 * (rnd(i, "x") - .5), 90 * rnd(i, "y"), 55 * (rnd(i, "z") - .5))
        sz = (s, s * .75, s * (.8 + .4 * rnd(i, "k")))
        half = sum(abs(R[1][j]) * sz[j] for j in range(3)) / 2
        obox(m, f"rubble{i % 3}", f"pedra{i}", (c[0], max(c[1], half + .02), c[2]), sz, R,
             stone(SAND[i % 5], -.02, False))

    segs = [f"seg{i}" for i in range(8)]
    chain = segs + ["head"]

    def pose(bend=(0,) * 8, side=(0,) * 8, head=0.0, gape=0.0, hy_=0.0, extra=None):
        p = {s: {"r": (bend[i], 0, side[i])} for i, s in enumerate(segs)}
        p["head"] = {"r": (head, hy_, 0)}
        for name, sx, sy in petals:
            p[name] = {"r": (gape * sy, -gape * sx, 0)}
        if extra:
            p.update(extra)
        return p

    def undulate(t, T, amp, side, k=.75):
        return (tuple(amp * math.sin(TAU * t / T - i * k) * (.4 + .6 * i / 7) for i in range(8)),
                tuple(side * math.sin(TAU * t / T - i * k + 1.6) for i in range(8)))

    def idle(t):
        b, s = undulate(t, 2.4, 3.4, 3.0, .55)
        return pose(b, s, head=4 * wave(t, 2.4, .62), gape=7 + 7 * wave(t, 2.4, .2), hy_=7 * wave(t, 2.4, .1))

    def move(t):
        b, s = undulate(t, .9, 8.0, 6.0, .8)
        p = pose(b, s, head=-6 * math.sin(TAU * t / .9 - 5.2), gape=10 + 5 * wave(t, .9))
        for i in range(3):
            w = math.sin(TAU * (t / .9 - i / 3))
            p[f"rubble{i}"] = {"r": (0, 9 * w, 0), "p": (0, .9 * max(0, w), .7 * math.cos(TAU * (t / .9 - i / 3)))}
        p["mound"] = {"p": (0, .35 * abs(math.sin(TAU * t / .9)) - .0, 0)}
        return p

    rest = pose()
    REAR = (8, 11, 12, 10, 6, 2, -3, -5)
    rear = pose(REAR, (5, 3, 0, -3, -3, 0, 0, 0), head=8, gape=46)
    rear_b = pose(tuple(x * 1.08 for x in REAR), (4, 3, 0, -3, -3, 0, 0, 0), head=12, gape=56)
    dip = pose(tuple(-.25 * x for x in REAR), head=-6, gape=-6)
    strike = pose((-26, -22, -12, -4, 6, 10, 8, 2), head=14, gape=8)
    bite = pose((-28, -23, -13, -4, 6, 10, 9, 3), head=15, gape=-26)
    stuck = pose((-27, -23, -13, -4, 6, 11, 10, 4), (0, 2, 3, 0, -4, -4, 0, 0), head=12, gape=-14)
    shake = pose((-24, -21, -12, -3, 6, 10, 9, 3), (0, -3, -5, -2, 5, 6, 3, 0), head=10, gape=12, hy_=16)

    def floor(t, p):
        for k, bone in enumerate(chain):
            group = {bone} | ({n for n, *_ in petals} if bone == "head" else set())
            others = tuple(set(m.bones) - group)
            for _ in range(80):
                if posed_bounds(m, p, others)[0][1] >= -.04:
                    break
                tgt = bone if bone != "seg0" else "seg0"
                add(p, tgt, "r", (1.0, 0, 0))

    def windup(t):
        fn = keys([(0, rest), (.17, dip, "io"), (.54, rear, "out"), (.8, rear_b, "io")])
        p = fn(t)
        if .42 < t:
            a = 1.0 if t < .79 else 0.0
            sh = a * (1 if int(round(t * 24)) % 2 else -1)
            add(p, "head", "r", (0, 0, 5 * sh))
            add(p, "seg5", "r", (0, 0, 2.5 * sh))
            for i in range(3):
                p[f"rubble{i}"] = {"p": (0, .9 * abs(math.sin(14 * t + 2 * i)) * a, 0)}
        else:
            for i in range(3):
                p[f"rubble{i}"] = {"p": (0, 0, 0)}
        return p

    def rubble_kick(fn, t0, amp):
        def g(t):
            p = fn(t)
            k = max(0.0, 1 - abs(t - t0) / .12)
            for i in range(3):
                p[f"rubble{i}"] = {"p": (0, amp * k * (1 + .4 * i), 0)}
            return p
        return g

    # curvatura relativa para deitar: angulo absoluto alvo menos o de repouso
    lie = (44, 80, 92, 92, 94, 94, 92, 90)
    deltas, acc = [], 0.0
    for i in range(8):
        d = (-lie[i] - SEG_PITCH[i]) - acc
        deltas.append(d)
        acc += d
    fall = pose(tuple(deltas), (0, 4, 14, 14, 6, -8, -10, -6), head=4, gape=30, hy_=8)
    fall_b = pose(tuple(d * .93 for d in deltas), (0, 4, 13, 12, 5, -7, -9, -5), head=10, gape=18, hy_=6)
    rear_d = pose(tuple(.8 * x for x in REAR), (0, 8, 8, 0, -6, -6, 0, 0), head=14, gape=50)

    def death(t):
        return keys([(0, rest), (.25, rear_d, "out"), (.625, fall, "in"), (.75, fall_b, "out"),
                     (.9, fall, "in")])(t)

    # ---- mergulho: ergue, crava a cabeca, cava torcendo e o corpo inteiro some pelo monte
    FUNDO = -50.0
    crava = {k: dict(v) for k, v in bite.items()}
    floor(0, crava)

    def afunda(p, y, giro, monte):
        q = {k: dict(v) for k, v in p.items()}
        q["seg0"]["p"] = (0, y, 0)
        r = q["seg0"].get("r", (0, 0, 0))
        q["seg0"]["r"] = (r[0], r[1] + giro, r[2])
        q["mound"] = {"p": (0, monte, 0)}
        for i in range(3):
            q[f"rubble{i}"] = {"p": (0, monte * (1.1 + .25 * i), 0)}
        return q

    reto = pose(tuple(-.55 * x for x in SEG_PITCH), head=30, gape=-30)   # corpo quase em pe, boca fechada: cabe no buraco
    burrow = keys([(0, rest), (5 / 24, rear, "out"), (8 / 24, crava, "in"), (10 / 24, afunda(crava, -3, 16, 0)),
                   (12 / 24, afunda(crava, -7, -16, 0)), (14 / 24, afunda(crava, -13, 10, 0)),
                   (20 / 24, afunda(crava, FUNDO, 40, -3), "in"), (22 / 24, afunda(crava, FUNDO, 40, -12))])
    # ---- saida: rompe para cima com a boca aberta, passa do ponto e assenta
    alto = pose(tuple(-.35 * x for x in SEG_PITCH), head=16, gape=54)
    emerge = keys([(0, afunda(reto, FUNDO, -50, -12)), (2 / 24, afunda(reto, FUNDO * .62, -36, -2), "lin"),
                   (5 / 24, afunda(alto, 5, 0, 1.2), "out"), (8 / 24, afunda(rear, -1.5, 6, 0)), (14 / 24, rest)])

    rig = {"legs": {}, "bend": {}, "drivers": (), "follow": {}}
    hit = pose((5, 6, 5, 3, 2, 2, 3, 4), (0, 0, -3, -5, -6, -4, 0, 0), head=12, gape=30)
    clips = {
        "idle": clip(m, rig, "idle", 2.4, idle, "loop"),
        "move": clip(m, rig, "move", .9, move, "loop"),
        "windup": clip(m, rig, "windup", .8, windup, fix=floor),
        "attack": clip(m, rig, "attack", .3, rubble_kick(keys([(0, rear_b), (1 / 24, mix(rear_b, strike, .48)),
                       (2 / 24, strike, "out"), (3 / 24, bite, "out"), (.3, stuck)]), .1, 2.2), fix=floor),
        "recovery": clip(m, rig, "recovery", 1.0, keys([(0, stuck), (.25, stuck), (.42, shake), (.62, dip),
                                                        (1.0, rest)]), fix=floor),
        "hit": clip(m, rig, "hit", .25, keys([(0, rest), (.0833, hit, "out"), (.25, rest)])),
        "death": clip(m, rig, "death", .9, death, fix=floor),
        "burrow": clip(m, rig, "burrow", 22 / 24, burrow, "hold"),
        "emerge": clip(m, rig, "emerge", 14 / 24, emerge, "hold"),
    }
    save(m, clips, [6, 5, 1.5])


# ================================================================ quadrupedes
def legs_of(m, spec, parents):
    """spec: {"F": (quadril, joelho, tornozelo), "B": ...} para o lado +X."""
    legs, bend = {}, {}
    for s, sx in (("R", 1), ("L", -1)):
        for part, pts in spec.items():
            hip, knee, ank = ((p[0] * sx, p[1], p[2]) for p in pts)
            a, b, c = f"leg{part}{s}", f"shin{part}{s}", f"paw{part}{s}"
            m.bone(a, parents[part], hip)
            m.bone(b, a, knee)
            m.bone(c, b, ank)
            legs[c] = (a, b, c)
            bend[c] = 1 if part == "F" else -1
    return legs, bend


# ================================================================ URSO-MUSGO
BEAR = ("644330", "7c573c", "926a49", "ab835c")
BEAR_D = ("513626", "65452f", "785539", "8f6a4a")
BEAR_L = ("7a583c", "91694a", "a87f59", "bf986f")


def urso():
    m = Model("urso_musgo")
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 14, 9))
    m.bone("chest", "body", (0, 17, 1))
    m.bone("head", "chest", (0, 19, -9))
    m.bone("jaw", "head", (0, 15.5, -14))
    m.bone("mantle", "chest", (0, 27, -3))
    m.bone("vineR", "mantle", (11.5, 22, -3))
    m.bone("vineL", "mantle", (-11.5, 22, -3))
    m.bone("vineB", "body", (0, 21, 15))
    m.bone("tail", "body", (0, 19, 15))
    legs, bend = legs_of(m, {"F": ((7.4, 16, -4.5), (7.8, 9.0, -2.8), (7.8, 3.2, -5.6)),
                             "B": ((6.4, 15, 10.5), (6.8, 9.2, 8.6), (6.8, 3.4, 11.0))},
                         {"F": "chest", "B": "body"})
    F = lambda **k: fur(BEAR, tips=.3, **k)

    # tronco macico em volumes arredondados
    m.box("chest", "peito", (-9, 11, -9.5), (9, 25, 1.5), F())
    m.box("chest", "peito_frente", (-7.4, 12, -11), (7.4, 22.5, -9.2), fur(BEAR_L, tips=.4))
    m.box("chest", "peito_baixo", (-7.6, 9.2, -8.4), (7.6, 11.4, .6), fur(BEAR_D, "bottom", 2))
    m.box("chest", "babado", (-5.5, 8.2, -11.2), (5.5, 14, -9), fur(BEAR_L, "bottom", 5, tips=.6))
    m.box("chest", "cernelha", (-7.6, 24.5, -8), (7.6, 27.4, 1), F())
    for s, sx in (("R", 1), ("L", -1)):
        m.xbox("chest", f"ombro{s}", sx, 7.6, 11.4, 13.5, 24, -9, .2, F())
        m.xbox("chest", f"ombro_franja{s}", sx, 8.2, 11.8, 11.2, 15, -8.4, -.4, fur(BEAR_D, "bottom", 4))
        m.xbox("body", f"anca{s}", sx, 6.4, 9.6, 11.5, 22.5, 6.5, 14.6, F())
        m.xbox("body", f"flanco_franja{s}", sx, 7.6, 8.8, 9.6, 14, .5, 8, fur(BEAR_D, "bottom", 4))
    m.box("body", "ventre", (-8, 11, 1), (8, 23.6, 8.4), F())
    m.box("body", "lombo", (-6.6, 22.8, 1), (6.6, 25, 10), F())
    m.box("body", "garupa", (-8.4, 11.5, 7.6), (8.4, 23.2, 15), fur(BEAR, tips=.3, sh=-.02))
    m.box("body", "traseiro", (-6.4, 12.5, 14.6), (6.4, 21, 16.2), fur(BEAR_D))
    m.box("tail", "rabo", (-2.2, 16.6, 15.6), (2.2, 20.4, 18.6), fur(BEAR, "bottom", 2))

    # manto de musgo: camadas inclinadas com bordas que escorrem
    m.box("mantle", "musgo_topo", (-7.2, 27.0, -8.4), (7.2, 29.6, .4), moss(.02))
    m.box("mantle", "musgo_crista", (-4.8, 29.2, -6.4), (4.8, 31.0, -1.4), moss(.06))
    obox(m, "mantle", "musgo_testa", (0, 26.2, -9.2), (13, 3.4, 3.0), mat_rot(-28, 0, 0), moss(0, "bottom", 3))
    for s, sx in (("R", 1), ("L", -1)):
        obox(m, "mantle", f"musgo_ombro{s}", (8.2 * sx, 26.4, -3.8), (7.6, 2.6, 10.4), mat_rot(0, 0, -30 * sx),
             moss(0))
        m.xbox("mantle", f"musgo_aba{s}", sx, 10.2, 12.4, 17.5, 25.6, -9.6, 1.0, moss(-.04, "bottom", 7))
        m.xbox("mantle", f"musgo_aba_baixa{s}", sx, 11.6, 13.0, 15.0, 21.5, -7.0, -2.0, moss(-.1, "bottom", 6))
        m.xbox("mantle", f"musgo_frente{s}", sx, 6.2, 11.8, 20.5, 26, -10.4, -8.6, moss(.0, "bottom", 6))
        m.xbox(f"vine{s}", f"cipo_a{s}", sx, 12.5, 12.8, 9.0, 21, -9.0, -3.0, vines())
        m.xbox(f"vine{s}", f"cipo_b{s}", sx, 12.0, 12.3, 10.5, 19, -2.0, 2.0, vines(-.12))
        m.xbox("mantle", f"cipo_frente{s}", sx, 7.4, 11.4, 12.0, 22, -10.8, -10.5, vines(-.05))
        obox(m, "body", f"musgo_flanco{s}", (7.4 * sx, 23.6, 5.0), (3.6, 2.4, 9), mat_rot(0, 0, -36 * sx),
             moss(-.04))
        m.xbox("body", f"musgo_anca{s}", sx, 8.6, 10.0, 17.0, 22.8, 6.6, 13.4, moss(-.08, "bottom", 5))
    m.box("body", "musgo_lombo", (-6.4, 24.4, .2), (6.4, 26.4, 9.4), moss(-.03))
    obox(m, "body", "musgo_garupa", (0, 23.8, 12.4), (13.6, 2.4, 7.6), mat_rot(20, 0, 0), moss(-.02))
    m.box("body", "musgo_cauda", (-6.6, 16.0, 15.4), (6.6, 23.2, 16.6), moss(-.08, "bottom", 7))
    m.box("vineB", "cipo_tras", (-6.0, 9.5, 16.8), (6.0, 19.5, 17.1), vines(-.05))
    for i, (x, y, z, sx_, sz_) in enumerate(((-4.5, 30.1, -5, 4, 3), (3.6, 29.8, -1.2, 4, 4), (1.0, 31.2, -4.6, 3, 3),
                                             (-6.0, 28.6, .2, 3.4, 3.4), (-2.8, 26.8, 4.4, 4, 3.4),
                                             (3.4, 26.9, 7, 3.6, 3))):
        obox(m, "mantle" if z < 1 else "body", f"tufo{i}", (x, y, z), (sx_, 1.6, sz_),
             mat_rot(8 * (i % 3 - 1), 35 * i, 6 * (i % 2)), moss(.1 - .07 * (i % 3)))

    # cogumelos em cachos
    shrooms = ((-6.6, 29.4, -5.0, 1.15, 14, 16), (-8.6, 28.0, -3.0, .85, 8, 30), (-5.0, 29.8, -1.6, .75, -10, 8),
               (5.6, 29.4, -3.4, 1.2, -6, -18), (7.6, 28.2, -1.0, .9, -18, -34), (4.0, 30.4, -5.6, .75, 16, -6),
               (-1.8, 26.2, 6.0, .9, -8, 12), (.6, 26.2, 7.8, .65, -20, -8), (6.0, 24.6, 9.0, .8, -12, -30),
               (-2.6, 31.0, -2.8, .6, 0, 0))
    for i, (x, y, z, k, rx, rz) in enumerate(shrooms):
        bone = "mantle" if z < 1 else "body"
        R = mat_rot(rx, 0, rz)
        base = (x, y - .6, z)
        obox(m, bone, f"talo{i}", vadd(base, rv(R, (0, 1.8 * k, 0))), (1.2 * k, 3.8 * k, 1.2 * k), R, ivory("fff0c8"))
        obox(m, bone, f"chapeu{i}", vadd(base, rv(R, (0, 4.2 * k, 0))), (3.8 * k, 1.3 * k, 3.8 * k), R, shroom_cap)
        obox(m, bone, f"chapeu_topo{i}", vadd(base, rv(R, (0, 5.2 * k, 0))), (2.4 * k, .9 * k, 2.4 * k), R, shroom_cap)
    for i, (x, y, z, h) in enumerate(((-2.6, 30.8, -6.4, 6.0), (6.4, 28.6, -6.6, 5.0), (-7.4, 26.8, .8, 5.0),
                                      (2.0, 26.0, 3.0, 6.0), (-4.6, 25.8, 9.4, 4.6), (4.4, 24.8, 11.6, 5.0))):
        bone = "mantle" if z < 1 else "body"
        for k, ang in enumerate((-38, 40)):
            R = mm(mat_rot(0, ang + 17 * i, 0), mat_rot(0, 0, 16 if k else -16))
            obox(m, bone, f"samambaia{i}_{k}", vadd((x, y - .6, z), rv(R, (0, h / 2, 0))), (4.2, h, .25), R, fern)

    # cabeca esculpida
    H = lambda **k: fur(BEAR_L, tips=.3, **k)
    m.box("head", "cranio", (-6, 15, -16.2), (6, 25, -9), H())
    m.box("head", "nuca", (-5, 14, -10), (5, 24, -7.4), F())
    m.box("head", "testa", (-4.6, 24.4, -15.6), (4.6, 26.2, -10), F())
    for s, sx in (("R", 1), ("L", -1)):
        m.xbox("head", f"sobrancelha{s}", sx, .9, 6.2, 21.8, 24.0, -17.6, -15.4, fur(BEAR_D, tips=.2),
               [0, 0, 13], [1, 22.6, -16.5])
        m.xbox("head", f"orbita{s}", sx, 1.6, 5.0, 19.8, 22.2, -16.5, -16.0, solid("1c100b"))
        m.xbox("head", f"olho{s}", sx, 2.4, 4.2, 20.4, 21.6, -16.75, -16.3, glow_eye("ffc044", "c77a14"))
        m.xbox("head", f"bochecha{s}", sx, 4.8, 7.6, 14.2, 20.4, -15.4, -10.2, H())
        m.xbox("head", f"barba{s}", sx, 5.4, 8.0, 11.8, 16.0, -14.4, -10.0, fur(BEAR, "bottom", 4, tips=.6))
        m.xbox("head", f"orelha{s}", sx, 4.2, 8.0, 23.8, 27.6, -12.4, -10.4, F(), [0, 0, -14], [5, 24, -12])
        m.xbox("head", f"orelha_topo{s}", sx, 4.9, 7.3, 27.4, 28.4, -12.2, -10.6, F(), [0, 0, -14], [5, 24, -12])
        m.xbox("head", f"orelha_int{s}", sx, 5.0, 7.2, 24.6, 26.8, -12.65, -12.3, solid("2c1812"),
               [0, 0, -14], [5, 24, -12])
        m.xbox("head", f"presa{s}", sx, 1.7, 2.5, 14.3, 15.3, -20.7, -19.9, ivory("d8cbac"))
    m.box("head", "focinho", (-3.4, 15.0, -20.6), (3.4, 19.6, -15.8), fur(("93745a", "a8896a", "bb9d7c", "ceb290"), tips=.15))
    m.box("head", "ponte", (-2.0, 19.2, -19.4), (2.0, 21.0, -16.0), fur(BEAR, tips=.15))
    m.box("head", "trufa", (-2.3, 17.6, -21.8), (2.3, 20.0, -19.8), hide("2a2020", .7, .02))
    m.box("head", "labio", (-3.0, 14.4, -20.4), (3.0, 15.2, -16.0), solid("21120e"))
    m.box("head", "goela", (-2.6, 12.8, -16.4), (2.6, 15.2, -14.6), solid("3c1210"))
    m.box("head", "musgo_cabeca", (-4.0, 25.8, -14.8), (4.0, 27.0, -10.2), moss(.04))
    m.box("head", "musgo_franja", (-4.6, 23.4, -16.7), (-.4, 26.6, -15.8), moss(.0, "bottom", 3))
    m.box("jaw", "queixo", (-2.7, 12.0, -20.0), (2.7, 14.2, -14.0), per(fur(BEAR, tips=.2), up=solid("5c241c")))
    m.box("jaw", "dentes_b", (-2.4, 14.0, -19.9), (2.4, 15.0, -17.0), teeth(True))
    m.box("jaw", "barbicha", (-2.4, 10.4, -18.6), (2.4, 12.4, -14.6), fur(BEAR_D, "bottom", 2))

    # pernas grossas com garras
    for s, sx in (("R", 1), ("L", -1)):
        m.seg(f"legF{s}", f"braco{s}", (7.6 * sx, 17.5, -4.6), (7.8 * sx, 8.6, -3.0), 6.8, 7.4, F())
        m.seg(f"shinF{s}", f"antebraco{s}", (7.8 * sx, 9.4, -2.8), (7.8 * sx, 3.0, -5.6), 5.6, 6.0, fur(BEAR, tips=.2))
        m.box(f"shinF{s}", f"manguito{s}", (7.8 * sx - 3.2, 6.6, -6.6), (7.8 * sx + 3.2, 10.6, -.4),
              fur(BEAR_D, "bottom", 4))
        m.seg(f"legB{s}", f"coxa{s}", (6.4 * sx, 17.0, 11.0), (6.8 * sx, 8.8, 8.8), 6.2, 8.4, F())
        m.seg(f"shinB{s}", f"canela{s}", (6.8 * sx, 9.4, 8.8), (6.8 * sx, 3.0, 11.0), 5.2, 5.6, fur(BEAR, tips=.2))
        for part, x, z in (("F", 7.8, -6.2), ("B", 6.8, 10.4)):
            bone = f"paw{part}{s}"
            m.box(bone, f"pata{part}{s}", (x * sx - 3.4, 0, z - 3.6), (x * sx + 3.4, 3.8, z + 3.0),
                  hide("4a2f22", .8))
            for i, dx in enumerate((-2.55, -.85, .85, 2.55)):
                m.box(bone, f"garra{part}{s}{i}", (x * sx + dx - .6, 0, z - 5.8), (x * sx + dx + .6, 1.7, z - 3.4),
                      bone_mat("b7ab94", False))
                m.box(bone, f"dedo{part}{s}{i}", (x * sx + dx - .75, 1.2, z - 4.4), (x * sx + dx + .75, 3.0, z - 3.2),
                      hide("3a241a", .6))

    # cabeca um pouco mais saliente que o peito
    for c in m.cubes:
        if c["bone"] in ("head", "jaw"):
            for key in ("frm", "to", "pivot"):
                if c[key]:
                    c[key][2] = round(c[key][2] - 1.6, 3)
    for b in ("head", "jaw"):
        par, piv = m.bones[b]
        m.bones[b] = (par, [piv[0], piv[1], piv[2] - 1.6])
    rig = {"legs": legs, "bend": bend, "drivers": ("body", "chest", "head"),
           "follow": {"mantle": (.08, .2), "vineR": (.14, 1.1), "vineL": (.16, 1.1), "vineB": (.14, 1.0),
                      "tail": (.1, .5)}}
    stand = {"pawFR": (0, 0, 0), "pawFL": (0, 0, 0), "pawBR": (0, 0, 0), "pawBL": (0, 0, 0)}
    hind = {"pawBR": (0, 0, 0), "pawBL": (0, 0, 0)}

    def idle(t):
        a = wave(t, 2.4)
        return {"body": {"p": (0, .4 * a - .5, 0)}, "chest": {"r": (1.2 * wave(t, 2.4, .1), 0, 0)},
                "head": {"r": (2.5 * wave(t, 2.4, .2) - 1, 5 * wave(t, 2.4, .35), 0)},
                "jaw": {"r": (-3 - 4 * max(0, wave(t, 2.4, .5)), 0, 0)}, "mantle": {"r": (.8 * wave(t, 2.4, .15), 0, 0)},
                "vineR": {"r": (3 * wave(t, 2.4, .25), 0, 2 * wave(t, 2.4, .2))},
                "vineL": {"r": (3 * wave(t, 2.4, .4), 0, -2 * wave(t, 2.4, .35))},
                "vineB": {"r": (3 * wave(t, 2.4, .3), 0, 0)}, "tail": {"r": (4 * wave(t, 2.4, .1), 0, 0)},
                "_feet": stand}

    def move(t):
        u = t / .72
        c2 = math.cos(2 * TAU * (u - .12))
        p = {"body": {"p": (0, -1.3 + .6 * c2, 0), "r": (1.6 * math.sin(2 * TAU * u), 0, 2.6 * math.sin(TAU * u))},
             "chest": {"r": (-1.6 * math.sin(2 * TAU * u), 3.5 * math.sin(TAU * u), -1.6 * math.sin(TAU * u))},
             "head": {"r": (-3 + 3 * math.sin(2 * TAU * (u - .2)), -4 * math.sin(TAU * u), 0)},
             "jaw": {"r": (-6 - 3 * math.sin(2 * TAU * u), 0, 0)},
             "mantle": {"r": (2 * math.sin(2 * TAU * (u - .2)), 0, 2 * math.sin(TAU * (u - .2)))},
             "vineR": {"r": (10 * math.sin(2 * TAU * (u - .3)), 0, 5 * math.sin(TAU * (u - .3)))},
             "vineL": {"r": (10 * math.sin(2 * TAU * (u - .4)), 0, 5 * math.sin(TAU * (u - .4)))},
             "vineB": {"r": (9 * math.sin(2 * TAU * (u - .35)), 0, 0)},
             "tail": {"r": (7 * math.sin(2 * TAU * (u - .3)), 0, 0)}}
        p["_feet"] = {paw: gait(u + ph, .6, 9.0, 3.4 if paw[3] == "F" else 3.0, -30)
                      for paw, ph in (("pawBL", 0), ("pawFL", .78), ("pawBR", .5), ("pawFR", .28))}
        return p

    fr = lambda a, b, sz, p: dict(p, **{
        "legFR": {"r": (a, 0, sz)}, "shinFR": {"r": (b, 0, 0)}, "pawFR": {"r": (-22, 0, 0)},
        "legFL": {"r": (a, 0, -sz)}, "shinFL": {"r": (b, 0, 0)}, "pawFL": {"r": (-22, 0, 0)}})
    rest = solved(m, rig, {"_feet": hind}, {"pawFR": (0, 0, 0), "pawFL": (0, 0, 0)})
    low = solved(m, rig, {"body": {"p": (0, -3, 2), "r": (-4, 0, 0)}, "chest": {"r": (-5, 0, 0)},
                          "head": {"r": (-8, 0, 0)}, "_feet": hind}, {"pawFR": (0, 0, 0), "pawFL": (0, 0, 0)})
    up = fr(52, 44, 15, {"body": {"p": (0, 1.0, 1.5), "r": (30, 0, 0)}, "chest": {"r": (14, 0, 0)},
                         "head": {"r": (-24, 0, 0), "p": (0, 0, 0)}, "jaw": {"r": (-36, 0, 0)},
                         "tail": {"r": (-20, 0, 0)}, "vineR": {"r": (-36, 0, 8)}, "vineL": {"r": (-36, 0, -8)},
                         "_feet": {"pawBR": (-1, 0, 0), "pawBL": (1, 0, 0)}})
    up2 = fr(66, 50, 20, {"body": {"p": (0, 1.6, 1.5), "r": (34, 0, 0)}, "chest": {"r": (17, 0, 0)},
                          "head": {"r": (-30, 0, 0)}, "jaw": {"r": (-44, 0, 0)},
                          "tail": {"r": (-22, 0, 0)}, "vineR": {"r": (-44, 0, 10)}, "vineL": {"r": (-44, 0, -10)},
                          "_feet": {"pawBR": (-1, 0, 0), "pawBL": (1, 0, 0)}})
    slam = solved(m, rig, {"body": {"p": (0, -2.6, -3), "r": (-3, 0, 0)}, "chest": {"r": (-10, 0, 0)},
                           "head": {"r": (-6, 0, 0)}, "jaw": {"r": (-28, 0, 0)}, "mantle": {"r": (-6, 0, 0)},
                           "vineR": {"r": (26, 0, 10)}, "vineL": {"r": (26, 0, -10)},
                           "_feet": {"pawBR": (0, 0, 0), "pawBL": (0, 0, 0)}},
                  {"pawFR": (-6, 0, 0), "pawFL": (-6, 0, 0)})
    settle = solved(m, rig, {"body": {"p": (0, -3.4, -3), "r": (-3, 0, 0)}, "chest": {"r": (-11, 0, 0)},
                             "head": {"r": (-10, 0, 0)}, "jaw": {"r": (-8, 0, 0)}, "_feet": hind},
                    {"pawFR": (-6, 0, 0), "pawFL": (-6, 0, 0)})
    pant = solved(m, rig, {"body": {"p": (0, -2.4, -2), "r": (-2, 0, 0)}, "chest": {"r": (-7, 0, 0)},
                           "head": {"r": (-16, -9, 0)}, "jaw": {"r": (-20, 0, 0)}, "_feet": hind},
                  {"pawFR": (-6, 0, 0), "pawFL": (-6, 0, 0)})
    pant2 = solved(m, rig, {"body": {"p": (0, -1.6, -1), "r": (-1, 0, 0)}, "chest": {"r": (-4, 0, 0)},
                            "head": {"r": (-6, 8, 0)}, "jaw": {"r": (-6, 0, 0)}, "_feet": hind},
                   {"pawFR": (-4, 0, 0), "pawFL": (-6, 0, 0)})

    def windup(t):
        p = keys([(0, rest), (.25, low, "io"), (.75, up, "io"), (1.0, up2, "out")])(t)
        if .66 < t < .97:
            sh = 1 if int(round(t * 24)) % 2 else -1
            add(p, "head", "r", (0, 3 * sh, 3 * sh))
        return p

    air = above_ground(m, rig, ("pawFR", "pawFL"), None)
    mid_fall = mix({k: v for k, v in up2.items() if k != "_feet"}, {k: v for k, v in slam.items() if k != "_feet"}, .45)
    mid_fall["_feet"] = hind
    hit = solved(m, rig, {"body": {"p": (0, -.8, 2), "r": (4, 0, -4)}, "chest": {"r": (6, -6, -3)},
                          "head": {"r": (14, 16, 8)}, "jaw": {"r": (-26, 0, 0)}, "mantle": {"r": (-5, 0, 0)},
                          "_feet": hind}, {"pawFR": (0, 0, 0), "pawFL": (1.5, 0, 0)})
    clips = {
        "idle": clip(m, rig, "idle", 2.4, idle, "loop"),
        "move": clip(m, rig, "move", .72, move, "loop"),
        "windup": clip(m, rig, "windup", 1.0, windup, fix=air),
        "attack": clip(m, rig, "attack", .4, keys([(0, up2), (2 / 24, mid_fall, "in"), (3 / 24, slam, "out"),
                                                   (6 / 24, settle, "out"), (.4, settle)]), fix=air),
        "recovery": clip(m, rig, "recovery", .8, keys([(0, settle), (.25, pant), (.5, pant2), (.8, rest)]), fix=air),
        "hit": clip(m, rig, "hit", .25, keys([(0, rest), (2 / 24, hit, "out"), (.25, rest)]), fix=air),
    }
    stagger = {"body": {"p": (0, -1, 2), "r": (10, 0, 6)}, "chest": {"r": (8, 0, 4)}, "head": {"r": (20, -14, 0)},
               "jaw": {"r": (-40, 0, 0)}, "legFR": {"r": (32, 0, 0)}, "shinFR": {"r": (20, 0, 0)},
               "legFL": {"r": (-8, 0, 0)}, "shinFL": {"r": (26, 0, 0)}}
    down = {"root": {"r": (0, 0, 80), "p": (13, 0, 0)}, "head": {"r": (-10, -8, 8)}, "jaw": {"r": (-22, 0, 0)},
            "legFR": {"r": (30, 0, 12)}, "shinFR": {"r": (18, 0, 0)}, "legFL": {"r": (12, 0, 20)},
            "shinFL": {"r": (14, 0, 0)}, "legBR": {"r": (-12, 0, 12)}, "shinBR": {"r": (-20, 0, 0)},
            "legBL": {"r": (4, 0, 17)}, "shinBL": {"r": (-14, 0, 0)}, "vineR": {"r": (0, 0, 0)},
            "vineL": {"r": (0, 0, 24)}}
    bounce = dict(down, root={"r": (0, 0, 73), "p": (11.5, 0, 0)}, head={"r": (8, 0, -4)})
    clips["death"] = clip(m, rig, "death", 1.0, keys([(0, {}), (.29, stagger, "out"), (.67, down, "in"),
                                                      (.79, bounce, "out"), (.92, down, "in"), (1.0, down)]),
                          fix=grounded(1.0)(m))
    save(m, clips, [6, 5, 1.5])


# ================================================================ ALCATEIA DA SOMBRA
WOLF = ("363a3f", "464c52", "5a6167", "7e878c")
WOLF_D = ("272a2f", "33383d", "43494f", "626a70")
WOLF_L = ("464b50", "585f65", "6e767c", "949da1")


def lobo():
    m = Model("alcateia_sombra")
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 15, 6))
    m.bone("chest", "body", (0, 15.5, 0))
    m.bone("mane", "chest", (0, 18, -6))
    m.bone("head", "chest", (0, 19, -8))
    m.bone("jaw", "head", (0, 18.2, -10.5))
    m.bone("tail", "body", (0, 17, 8.5))
    m.bone("tail2", "tail", (0, 15.6, 12.5))
    m.bone("tail3", "tail2", (0, 12.8, 16))
    legs, bend = legs_of(m, {"F": ((3.6, 14.5, -5.4), (3.8, 8.4, -3.8), (3.8, 2.0, -5.8)),
                             "B": ((3.2, 15, 6.8), (3.8, 10.0, 3.8), (3.8, 5.2, 8.8))},
                         {"F": "chest", "B": "body"})
    F = lambda pal=WOLF, **k: fur(pal, tips=.4, **k)

    def cavity(f, u, v, W, H, s):
        col = hide("121a18", .6)(f, u, v, W, H, s)
        if f in ("east", "west") and rnd(s, f, u // 2, v // 2) < .3 and 1 < v < H - 1:
            return ("glow", hexc("1f9e6c" if rnd(s, u, v) < .7 else "4ff0ac"))
        return col

    # peito fundo, cintura afinada, anca
    m.box("chest", "peito", (-4.2, 11.4, -7.6), (4.2, 19.6, -2.4), cracked(F(), density=.8))
    m.box("chest", "esterno", (-2.6, 9.8, -7.2), (2.6, 11.8, -2.8), F(WOLF_D, teeth="bottom", depth=2))
    m.box("chest", "cavidade", (-2.6, 12.4, -2.6), (2.6, 18.6, 3.2), cavity)
    m.box("chest", "espinha", (-3.2, 17.6, -2.6), (3.2, 19.6, 3.4), F())
    m.box("body", "cintura", (-2.2, 13.8, 2.8), (2.2, 18.8, 5.4), F(WOLF_D))
    m.box("body", "anca", (-3.6, 12.6, 4.8), (3.6, 19.0, 9.4), cracked(F(), density=.6))
    for s, sx in (("R", 1), ("L", -1)):
        for i, z in enumerate((-2.0, .1, 2.2)):
            h = i * .5
            m.seg("chest", f"costela_a{s}{i}", (2.6 * sx, 18.4, z), (4.2 * sx, 15.8, z - .2), .95, .95,
                  bone_mat("969283", False), ext=.3)
            m.seg("chest", f"costela_b{s}{i}", (4.2 * sx, 15.8, z - .2), (3.0 * sx, 12.2 + h, z - 1.4), .9, .9,
                  bone_mat("807c70", False), ext=.3)
        m.xbox("chest", f"escapula{s}", sx, 3.4, 5.2, 12.4, 19.0, -7.0, -3.2, cracked(F(WOLF_L), density=.7))
        m.xbox("chest", f"escapula_franja{s}", sx, 4.4, 5.6, 9.8, 14.4, -6.6, -2.8, F(WOLF_D, teeth="bottom", depth=4))
        m.xbox("body", f"coxa_tufo{s}", sx, 3.2, 4.4, 10.6, 15.0, 5.8, 9.8, F(WOLF_D, teeth="bottom", depth=4))
    # crista no dorso
    for i, (z, h, bone) in enumerate(((-2, 3.4, "chest"), (.6, 2.8, "chest"), (3.0, 2.4, "body"),
                                      (5.6, 2.8, "body"), (8.0, 2.4, "body"))):
        for k, x in enumerate((-1.3, 1.3)):
            m.spike(bone, f"crista{i}_{k}", (x, 18.8, z + k * .8), 2.0, h - k * .5, .9, 48, x * 9, WOLF_D)

    # juba negra em mechas pontiagudas, em tres coroas ao redor do pescoco
    m.box("mane", "pescoco", (-3.4, 15.0, -10.0), (3.4, 22.4, -5.6), F())
    m.box("mane", "pescoco_baixo", (-2.6, 11.6, -9.6), (2.6, 16.0, -6.4), F(WOLF_D, teeth="bottom", depth=4))
    n = 0
    for ring, (z, rad, ln, back, count) in enumerate(((-9.0, 3.5, 3.8, 48, 13), (-7.2, 3.6, 5.6, 58, 13),
                                                      (-5.2, 3.4, 5.0, 70, 11))):
        for k in range(count):
            a = -132 + 264 * k / (count - 1) + (ring % 2) * 9 + 8 * (rnd(ring, k, "a") - .5)
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            base = [rad * sa, 18.4 + rad * ca, z]
            back_k = math.radians(back + 14 * (rnd(ring, k, "b") - .5))
            d = (sa * math.cos(back_k), ca * math.cos(back_k), math.sin(back_k))
            L = ln * (.75 + .5 * rnd(ring, k, "l"))
            pal = (WOLF, WOLF_D, WOLF_L)[(k + ring) % 3]
            tip = [base[i] + d[i] * L for i in range(3)]
            mid = [base[i] + d[i] * L * .55 for i in range(3)]
            m.seg("mane", f"juba{n}", base, mid, 2.3, 1.3, F(pal), ext=.4, up=True)
            m.seg("mane", f"juba_ponta{n}", mid, tip, 1.2, .8, F(pal), ext=.3, up=True)
            n += 1

    # cabeca: cranio, focinho longo, seis olhos, presas
    m.box("head", "cranio", (-3.6, 18.6, -14.0), (3.6, 24.6, -8.4), F(WOLF_L))
    m.box("head", "fronte", (-2.8, 24.0, -13.4), (2.8, 25.6, -9.0), F())
    m.box("head", "focinho", (-2.1, 18.6, -20.2), (2.1, 21.2, -13.8), F(WOLF_L))
    m.box("head", "ponte", (-1.2, 20.8, -18.4), (1.2, 22.4, -13.6), F())
    m.box("head", "trufa", (-1.3, 20.2, -21.0), (1.3, 21.8, -19.8), hide("0e1012", .5, .06))
    m.box("head", "dentes", (-1.95, 17.4, -20.0), (1.95, 18.8, -14.2), teeth(False, "cfcbb8"))
    m.box("head", "goela", (-1.8, 16.4, -13.8), (1.8, 18.8, -11.4), solid("2a0e10"))
    for s, sx in (("R", 1), ("L", -1)):
        m.xbox("head", f"sobrolho{s}", sx, .5, 4.2, 23.2, 24.6, -14.9, -13.2, F(WOLF_D), [0, 0, 20], [.5, 23.6, -14])
        m.xbox("head", f"orbita{s}", sx, 1.0, 4.2, 20.5, 23.6, -14.1, -13.6, solid("0c1110"))
        m.xbox("head", f"olho_a{s}", sx, 1.5, 3.3, 22.2, 23.3, -14.35, -13.8, glow_eye("d8fff0", "35f0a4"))
        m.xbox("head", f"olho_b{s}", sx, 1.6, 2.9, 20.9, 21.8, -14.3, -13.8, glow_eye("b8ffe0", "22d28c"))
        m.xbox("head", f"olho_c{s}", sx, 3.1, 4.0, 21.2, 22.1, -14.2, -13.4, glow_eye("9dffd2", "1fbf7e"))
        m.xbox("head", f"macas{s}", sx, 2.8, 4.6, 18.4, 21.0, -14.0, -10.4, F(WOLF))
        m.xbox("head", f"presa{s}", sx, 1.3, 2.15, 16.0, 18.6, -19.9, -18.9, ivory("ebe6d2"))
        m.xbox("head", f"costeleta{s}", sx, 3.6, 5.4, 16.2, 20.4, -12.6, -9.0, F(WOLF_D, teeth="bottom", depth=4),
               [0, 0, 16], [3.6, 20, -11])
        # orelhas altas e rasgadas
        piv = [2.6 * sx, 24.0, -10.4]
        for k, (w, y0, y1, dx) in enumerate(((2.8, 23.6, 26.6, 0), (2.0, 26.4, 29.0, .35), (1.0, 28.8, 30.8, .7))):
            x = (2.9 + dx) * sx
            m.box("head", f"orelha{s}{k}", (x - w / 2, y0, -11.2 + k * .15), (x + w / 2, y1, -9.8),
                  F(WOLF_D if k else WOLF), rot=[10, 0, -16 * sx], pivot=piv)
        m.box("head", f"orelha_int{s}", (2.3 * sx, 24.4, -11.45) if sx > 0 else (3.7 * sx, 24.4, -11.45),
              (3.7 * sx, 27.2, -11.1) if sx > 0 else (2.3 * sx, 27.2, -11.1), solid("3a2024"),
              rot=[10, 0, -16 * sx], pivot=piv)
        m.spike("head", f"tufo_orelha{s}", (4.0 * sx, 23.6, -10.0), 1.6, 3.6, .8, 30, -52 * sx, WOLF_D)
    for i, (x, rz) in enumerate(((-1.6, 14), (0, 0), (1.6, -14))):
        m.spike("head", f"topete{i}", (x, 25.0, -10.6), 1.6, 3.0, 1.0, 46, rz, WOLF_D)
    m.box("jaw", "queixo", (-1.8, 15.4, -18.8), (1.8, 16.8, -11.2), per(F(WOLF), up=solid("47161a")))
    m.box("jaw", "mandibula", (-2.3, 15.8, -13.4), (2.3, 18.2, -10.2), F())
    m.box("jaw", "dentes_b", (-1.6, 16.6, -18.7), (1.6, 18.0, -13.8), teeth(True, "c4c0ac"))
    m.box("jaw", "lingua", (-.8, 16.7, -17.0), (.8, 17.1, -12.0), solid("7a2830"))
    lean(m, ("jaw",), m.bones["jaw"][1], -12)

    # pernas longas e secas
    for s, sx in (("R", 1), ("L", -1)):
        m.seg(f"legF{s}", f"braco{s}", (3.6 * sx, 16.0, -5.6), (3.8 * sx, 8.2, -3.8), 2.7, 3.4, cracked(F(), density=.45))
        m.seg(f"shinF{s}", f"antebraco{s}", (3.8 * sx, 8.8, -3.8), (3.8 * sx, 1.6, -5.8), 2.0, 2.2, hide("34383c"))
        m.spike(f"shinF{s}", f"cotovelo{s}", (3.8 * sx, 8.8, -3.0), 1.6, 2.4, 1.0, 100, 0, WOLF_D)
        m.seg(f"legB{s}", f"coxa{s}", (3.2 * sx, 16.4, 7.2), (3.8 * sx, 9.6, 3.8), 2.8, 4.6, F())
        m.seg(f"shinB{s}", f"canela{s}", (3.8 * sx, 10.4, 3.8), (3.8 * sx, 5.0, 8.8), 2.2, 2.6, F(WOLF_D))
        m.seg(f"pawB{s}", f"jarrete{s}", (3.8 * sx, 5.4, 8.8), (3.8 * sx, 1.2, 8.0), 1.8, 2.0, hide("34383c"), ext=.3)
        m.spike(f"shinB{s}", f"jarrete_tufo{s}", (3.8 * sx, 5.6, 9.6), 1.4, 2.6, .8, 122, 0, WOLF_D)
        for part, z in (("F", -6.4), ("B", 7.4)):
            bone = f"paw{part}{s}"
            m.box(bone, f"pata{part}{s}", (3.8 * sx - 1.6, 0, z - 2.0), (3.8 * sx + 1.6, 1.9, z + 1.4), hide("3c4146"))
            for i, dx in enumerate((-1.1, 0, 1.1)):
                m.box(bone, f"unha{part}{s}{i}", (3.8 * sx + dx - .45, 0, z - 3.3), (3.8 * sx + dx + .45, 1.1, z - 1.9),
                      bone_mat("9a9688", False))

    # cauda cheia e rasgada
    m.seg("tail", "cauda1", (0, 17.2, 8.6), (0, 15.4, 12.8), 2.4, 2.4, F())
    m.seg("tail2", "cauda2", (0, 15.6, 12.5), (0, 12.8, 16.2), 4.0, 3.8, F(), ext=.5)
    m.seg("tail3", "cauda3", (0, 12.8, 16), (0, 9.4, 19.6), 3.6, 3.4, F(WOLF_D), ext=.6)
    m.seg("tail3", "cauda4", (0, 9.8, 19.2), (0, 7.2, 22.4), 2.0, 1.8, F(WOLF_L), ext=.4, up=True)
    n = 0
    for bone, z, y in (("tail2", 13.6, 14.8), ("tail2", 15.6, 13.4), ("tail3", 17.2, 11.6), ("tail3", 19.0, 9.8)):
        for x, dy, rx, rz in ((0, 1.4, 118, 0), (-1.5, -.4, 140, 24), (1.5, -.4, 140, -24), (0, -1.8, 156, 0)):
            m.spike(bone, f"cauda_tufo{n}", (x, y + dy, z), 2.0, 3.4 + rnd(n) * 1.4, .9, rx, rz,
                    (WOLF_D, WOLF)[n % 2])
            n += 1

    rig = {"legs": legs, "bend": bend, "drivers": ("body", "chest", "head"),
           "follow": {"tail": (.07, .7), "tail2": (.11, .9), "tail3": (.15, 1.1), "mane": (.06, .25)}}
    stand = {"pawFR": (0, 0, 0), "pawFL": (0, 0, 0), "pawBR": (0, 0, 0), "pawBL": (0, 0, 0)}

    def tail_wave(p, t, T, ax, ay, base=0.0):
        for i, b in enumerate(("tail", "tail2", "tail3")):
            p[b] = {"r": (base + ax * wave(t, T, .15 * i), ay * wave(t, T, .12 * i + .2), 0)}

    def idle(t):
        a = wave(t, 2.0)
        p = {"body": {"p": (0, .35 * a - .45, 0)}, "chest": {"r": (1.4 * wave(t, 2, .1), 0, 0)},
             "head": {"r": (2 * wave(t, 2, .2) - 2, 6 * wave(t, 2, .3), 0)},
             "jaw": {"r": (-4 * max(0, wave(t, 1.0)), 0, 0)}, "mane": {"r": (2 * wave(t, 2, .15), 0, 0)},
             "_feet": stand}
        tail_wave(p, t, 2.0, 3, 8)
        return p

    def move(t):
        u = t / .5
        c2 = math.cos(2 * TAU * (u - .08))
        p = {"body": {"p": (0, -1.9 + .7 * c2, 0), "r": (3 * math.sin(2 * TAU * u), 0, 1.5 * math.sin(TAU * u))},
             "chest": {"r": (-3.5 * math.sin(2 * TAU * (u - .1)), 4 * math.sin(TAU * u), 0)},
             "head": {"r": (-6 + 3.5 * math.sin(2 * TAU * (u - .25)), -3 * math.sin(TAU * u), 0)},
             "jaw": {"r": (-7 - 4 * math.sin(2 * TAU * u), 0, 0)}, "mane": {"r": (5 * math.sin(2 * TAU * (u - .35)), 0, 0)}}
        for i, b in enumerate(("tail", "tail2", "tail3")):
            p[b] = {"r": (-9 + 6 * math.sin(2 * TAU * (u - .2 - .1 * i)), 8 * math.sin(TAU * (u - .1 * i)), 0)}
        p["_feet"] = {paw: gait(u + ph, .5, 8.0, 3.2 if paw[3] == "F" else 2.8, -26, -.3 if paw[3] == "F" else .3)
                      for paw, ph in (("pawBL", 0), ("pawFR", .06), ("pawBR", .5), ("pawFL", .56))}
        return p

    ff = {"pawFR": (0, 0, 0), "pawFL": (0, 0, 0)}
    hind = {"pawBR": (0, 0, 0), "pawBL": (0, 0, 0)}
    rest = solved(m, rig, {"_feet": hind}, ff)
    crouch = solved(m, rig, {"body": {"p": (0, -3.0, 2), "r": (-3, 0, 0)}, "chest": {"r": (-12, 0, 0)},
                             "head": {"r": (15, 0, 0), "p": (0, -.6, -.6)}, "jaw": {"r": (-30, 0, 0)},
                             "mane": {"r": (-20, 0, 0)}, "tail": {"r": (-48, 0, 0)}, "tail2": {"r": (-20, 0, 0)},
                             "tail3": {"r": (-14, 0, 0)}, "_feet": hind},
                    {"pawFR": (-3.5, 0, 0), "pawFL": (-1.5, 0, 0)})
    coil = {k: v for k, v in crouch.items()}
    coil = dict(crouch, body={"p": (0, -3.5, 2.6), "r": (-3, 0, 0)}, head={"r": (18, 0, 0), "p": (0, -.6, -.6)},
                jaw={"r": (-36, 0, 0)}, mane={"r": (-24, 0, 0)})
    coil = solved(m, rig, coil, {"pawFR": (-3.5, 0, 0), "pawFL": (-1.5, 0, 0)})
    leap = {"body": {"p": (0, 1.0, -4), "r": (12, 0, 0)}, "chest": {"r": (3, 0, 0)}, "head": {"r": (0, 0, 0)},
            "jaw": {"r": (-44, 0, 0)}, "mane": {"r": (6, 0, 0)}, "tail": {"r": (4, 0, 0)}, "tail2": {"r": (12, 0, 0)},
            "legFR": {"r": (62, 0, 6)}, "shinFR": {"r": (18, 0, 0)}, "pawFR": {"r": (-40, 0, 0)},
            "legFL": {"r": (48, 0, -6)}, "shinFL": {"r": (30, 0, 0)}, "pawFL": {"r": (-40, 0, 0)},
            "_feet": {"pawBR": (-2.5, 0, 0), "pawBL": (-1.0, 0, 0)}}
    bite = solved(m, rig, {"body": {"p": (0, -2.4, -5), "r": (-5, 0, 0)}, "chest": {"r": (-7, 0, 0)},
                           "head": {"r": (-2, 0, 8), "p": (0, -.4, -1.6)}, "jaw": {"r": (6, 0, 0)},
                           "mane": {"r": (-8, 0, 0)}, "tail": {"r": (-26, 0, 0)}, "tail2": {"r": (-14, 0, 0)},
                           "_feet": {"pawBR": (-3.5, 0, 0), "pawBL": (-1.5, 0, 0)}},
                  {"pawFR": (-8, 0, 0), "pawFL": (-5.5, 0, 0)})
    tear = dict(bite, head={"r": (2, -20, -16), "p": (0, -.4, -1.2)}, jaw={"r": (2, 0, 0)})
    tear2 = dict(bite, head={"r": (6, 18, 14), "p": (0, -.4, -1.0)}, jaw={"r": (-10, 0, 0)})
    step = solved(m, rig, {"body": {"p": (0, -1.6, -2), "r": (-2, 0, 0)}, "head": {"r": (-4, 6, 0)},
                           "jaw": {"r": (-12, 0, 0)}, "_feet": hind}, {"pawFR": (-3, 2.2, -20), "pawFL": (-3, 0, 0)})
    hurt = solved(m, rig, {"body": {"p": (0, -1.0, 2.2), "r": (5, 0, -7)}, "chest": {"r": (6, -8, 0)},
                           "head": {"r": (20, 18, 10)}, "jaw": {"r": (-28, 0, 0)}, "tail": {"r": (-18, 0, 0)},
                           "mane": {"r": (-12, 0, 0)}, "_feet": hind}, {"pawFR": (0, 0, 0), "pawFL": (2, 1.6, 20)})
    air = above_ground(m, rig, ("pawFR", "pawFL"), None)

    def windup(t):
        p = keys([(0, rest), (7 / 24, crouch, "out"), (.5, coil, "io")])(t)
        if .24 < t < .47:
            sh = 1 if int(round(t * 24)) % 2 else -1
            add(p, "mane", "r", (0, 0, 4 * sh))
            add(p, "head", "r", (0, 0, 3 * sh))
        return p

    clips = {
        "idle": clip(m, rig, "idle", 2.0, idle, "loop"),
        "move": clip(m, rig, "move", .5, move, "loop"),
        "windup": clip(m, rig, "windup", .5, windup, fix=air),
        "attack": clip(m, rig, "attack", .25, keys([(0, coil), (2 / 24, leap, "io"), (3 / 24, bite, "in"),
                                                    (5 / 24, tear, "out"), (.25, tear)]), fix=air),
        "recovery": clip(m, rig, "recovery", .6, keys([(0, tear), (.17, tear2), (.375, step), (.6, rest)]), fix=air),
        "hit": clip(m, rig, "hit", .25, keys([(0, rest), (2 / 24, hurt, "out"), (.25, rest)]), fix=air),
    }
    buckle = {"body": {"p": (0, -3, 1), "r": (8, 0, -6)}, "head": {"r": (24, -12, 0)}, "jaw": {"r": (-34, 0, 0)},
              "legFR": {"r": (26, 0, 0)}, "shinFR": {"r": (30, 0, 0)}, "legFL": {"r": (10, 0, 0)},
              "shinFL": {"r": (26, 0, 0)}, "legBR": {"r": (10, 0, 0)}, "shinBR": {"r": (-34, 0, 0)}}
    down = {"root": {"r": (0, 0, 84), "p": (12, 0, 0)}, "head": {"r": (-12, -6, 8)}, "jaw": {"r": (-22, 0, 0)},
            "legFR": {"r": (32, 0, 8)}, "shinFR": {"r": (16, 0, 0)}, "legFL": {"r": (12, 0, 18)},
            "shinFL": {"r": (12, 0, 0)}, "legBR": {"r": (-20, 0, 8)}, "shinBR": {"r": (-16, 0, 0)},
            "legBL": {"r": (-4, 0, 16)}, "tail": {"r": (8, 12, 0)}, "tail2": {"r": (6, 14, 0)}}
    bounce = dict(down, root={"r": (0, 0, 76), "p": (10.5, 0, 0)}, head={"r": (10, 0, -6)})
    clips["death"] = clip(m, rig, "death", .6, keys([(0, {}), (4 / 24, buckle, "out"), (9 / 24, down, "in"),
                                                     (11 / 24, bounce, "out"), (13 / 24, down, "in"), (.6, down)]),
                          fix=grounded(.6)(m))
    save(m, clips, [5, 4, 1.5])


BUILD = {"verme_dunas": verme, "urso_musgo": urso, "alcateia_sombra": lobo}

if __name__ == "__main__":
    for name in [a for a in sys.argv[1:] if a in BUILD] or list(BUILD):
        BUILD[name]()
