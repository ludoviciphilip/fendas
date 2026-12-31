#!/usr/bin/env python3
"""Ocos (construtos Forjados vazios): 3 inimigos hostis com textura e clipes de combate.

Alvo: docs/concept/ref_raw/hostil_ocos_1.webp e docs/concept/turnaround/hostil_ocos_{0,1,2}.webp.
Frente = -Z, direita do personagem = +X. Atlas 256 próprio por modelo.
Determinístico: regrava .bbmodel, manifesto e texturas. Empacotador e matemática vêm de
build_dis_desbotados.py; corpos, pintura e animação são daqui.
Rodar: /usr/bin/python3 art/blockbench/build_dis_ocos.py [id ...]

Animação: cada clipe é uma lista de chaves de PARÂMETROS (posição das mãos, rotação do tronco...),
amostrada a 24 quadros por segundo; cada amostra é resolvida por IK/cinemática e gravada linear.
Cabos e musgo são simulados (mola amortecida) a partir do movimento da âncora.
"""
import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import build_dis_desbotados as d  # noqa: E402
from build_dis_desbotados import FACES, I3, Model, euler, frame, hexc, mmul, mt, mv, rnd, to_euler, unit  # noqa: E402

HERE = Path(__file__).resolve().parent
FPS = 24


def tone(c, f):
    t = (226, 236, 214) if f >= 0 else (6, 5, 8)
    f = abs(f)
    return tuple(round(c[i] + (t[i] - c[i]) * f) for i in range(3))


MOSS = [hexc(h) for h in ("768c3a", "60762f", "4a5e26", "33421d")]
EMBER = [hexc(h) for h in ("ff9a3c", "e0621e", "9c3a14")]
VOID = hexc("0b0807")


# ================================================================ materiais
def lit(f):
    return {"up": .13, "down": -.34, "north": .02, "south": -.04, "east": -.13, "west": -.13}[f]


def crackset(seed, f, W, H, n):
    """rachaduras: passeios curtos de 1 px a partir das bordas."""
    out = set()
    for k in range(n):
        s = seed * 31 + FACES.index(f) * 7 + k
        side = int(rnd(s, 1) * 4)
        u = int(rnd(s, 2) * W) if side < 2 else (0 if side == 2 else W - 1)
        v = (0 if side == 0 else H - 1) if side < 2 else int(rnd(s, 2) * H)
        du, dv = (0, 1) if side == 0 else (0, -1) if side == 1 else (1, 0) if side == 2 else (-1, 0)
        for i in range(2 + int(rnd(s, 3) * min(W, H) * .7)):
            out.add((u, v))
            r = rnd(s, i, 4)
            if r < .3:
                u += dv or 1
            elif r > .7:
                u -= dv or 1
                v += du
            u, v = u + du, v + dv
    return out


def drip(seed, f, u, W, H, amount):
    """profundidade do musgo nesta coluna (contorno irregular que escorre)."""
    col = u // 2
    r = rnd(seed, FACES.index(f), col, 11)
    patch = rnd(seed, FACES.index(f), u // 5, 12)
    if patch > amount:
        return 0
    deep = .05 + .18 * r + (.42 if rnd(seed, col, FACES.index(f), 13) > .8 else 0)
    return max(1, round(H * deep))


def mossy(col, seed, f, u, v, W, H, moss):
    if not moss:
        return col
    if f == "up":
        if rnd(seed, u // 3, v // 3, 14) < moss * .75:
            return MOSS[int(rnd(seed, u, v, 15) * 2.4)]
        return col
    if f == "down":
        return col
    n = drip(seed, f, u, W, H, moss)
    if v < n:
        return MOSS[0 if v == 0 else 1 if v < n * .55 else 2]
    if v == n and n:
        return tone(col, -.35)
    return col


def cu(seed, base="4f8468", moss=0.0, rust=.22, crack=1, rivets=True, plate=True, grid=False):
    """placa de cobre oxidado: verde com manchas de cobre, bisel claro em cima e escuro embaixo."""
    g = hexc(base)
    br = hexc("946444")

    def p(f, u, v, W, H):
        r = rnd(seed, u // 2, v // 2, FACES.index(f))
        col = tone(g, -.2 if r < .14 else -.08 if r < .36 else .13 if r > .88 else 0)
        q = rnd(seed, u // 4, v // 4, FACES.index(f), 5)
        if q < rust and rnd(seed, u // 2, v // 2, 6) < .75:
            col = tone(br, -.18 if r < .4 else .05)
        col = tone(col, lit(f))
        if plate and W > 3 and H > 3:
            if v == 0 or (u == 0 and f != "down"):
                col = tone(col, .2)
            elif v == H - 1 or u == W - 1:
                col = tone(col, -.38)
            elif rivets and W > 8 and H > 8 and u in (2, W - 3) and v in (2, H - 3):
                col = tone(br, .28)
        if grid and W > 6 and H > 6 and f in ("north", "south", "east", "west"):
            if u == W // 2 or v == H // 2:
                col = tone(col, -.36)
            elif u == W // 2 + 1 or v == H // 2 + 1:
                col = tone(col, .16)
        if crack and W > 5 and H > 5 and (u, v) in crackset(seed, f, W, H, crack):
            col = tone(g, -.72)
        return mossy(col, seed, f, u, v, W, H, moss)
    return p


def stone(seed, base="443e38", moss=0.0, crack=3):
    """pedra escura rachada."""
    c = hexc(base)

    def p(f, u, v, W, H):
        r = rnd(seed, u // 2, v // 2, FACES.index(f), 2)
        col = tone(c, -.22 if r < .18 else -.09 if r < .4 else .1 if r > .85 else 0)
        col = tone(col, lit(f))
        if W > 3 and H > 3:
            if v == 0:
                col = tone(col, .11)
            elif v == H - 1 or u in (0, W - 1):
                col = tone(col, -.25)
        cs = crackset(seed, f, W, H, crack) if W > 3 and H > 3 else ()
        if (u, v) in cs:
            col = tone(c, -.6)
        elif (u, v - 1) in cs:
            col = tone(col, .14)
        return mossy(col, seed, f, u, v, W, H, moss)
    return p


def drape(seed, density=1.0):
    """cortina de musgo recortada: fios de 1-2 px de comprimentos bem diferentes, com vãos entre eles."""
    def p(f, u, v, W, H):
        if f not in ("north", "south"):
            return None
        col = (u + seed) // 2 if W > 9 and rnd(seed, u // 4, 20) > .45 else u
        r = rnd(seed, col, 21)
        n = H * (.08 + .6 * r * r + (.45 if rnd(seed, col, 22) > .72 else 0))
        if rnd(seed, col, 23) > density * .85:
            n = 0
        if v < 1 + int(rnd(seed, u // 2, 24) * 3):
            n = max(n, v + 1)
        if v >= n:
            return None
        k = 0 if v < 2 else 1 if v < n * .5 else 2 if v < n - 2 else 3
        if k and rnd(seed, u, v // 2, 25) < .25:
            k -= 1
        return MOSS[k]
    return p


def cable(seed, h="3a3a3c"):
    c = hexc(h)

    def p(f, u, v, W, H):
        k = (v + seed * 3) % 5
        return tone(c, (.24 if k == 0 else -.3 if k == 1 else 0) + lit(f) * .5)
    return p


def void(seed, embers=.0, rows=.45):
    """interior escuro com brasas fracas no fundo."""
    def p(f, u, v, W, H):
        t = v / max(1, H - 1)
        if t > 1 - rows and embers:
            r = rnd(seed, u, v, 31)
            if r < embers * (t - (1 - rows)) / rows:
                return (EMBER[int(rnd(seed, u, v, 32) * 3)], True)
            if r < embers * 2.2 * (t - (1 - rows)) / rows:
                return hexc("3a160a")
        return tone(VOID, .04 if rnd(seed, u // 2, v // 2) > .7 else 0)
    return p


def ember(seed):
    def p(f, u, v, W, H):
        if f == "down":
            return hexc("2a0f08")
        return (EMBER[int(rnd(seed, u, v, FACES.index(f)) * 2.6)], True)
    return p


def rim(mat, inner, seed, glow=0.0):
    """peça da moldura do buraco: a face voltada para dentro é escura, com brasa na borda funda."""
    def p(f, u, v, W, H):
        if f == inner:
            if glow and rnd(seed, u, v, 41) < glow:
                return (EMBER[1 + int(rnd(seed, u, v, 42) * 2)], True)
            return tone(VOID, .1 if rnd(seed, u, v, 43) > .6 else 0)
        col = mat(f, u, v, W, H)
        if f == "north":
            edge = {"down": v >= H - 2, "up": v < 2, "west": u >= W - 2, "east": u < 2}[inner]
            if edge and rnd(seed, u, v, 44) < .7:
                return tone(VOID, .12)
        return col
    return p


# ================================================================ peças comuns
def box(m, bone, name, x0, x1, y0, y1, z0, z1, paint, rot=None, pivot=None):
    m.box(bone, name, (min(x0, x1), y0, z0), (max(x0, x1), y1, z1), paint, rot, pivot)


def chest(m, bone, x, y0, y1, z0, z1, hy, rx, ry, depth, mat, back, seed):
    """peito com buraco de verdade: núcleo recuado, moldura em 4 peças, dentes e brasas."""
    zc = z0 + depth
    box(m, bone, "peito_fundo", -x + .2, x - .2, y0 + .2, y1 - .2, zc, z1,
        lambda f, u, v, W, H: (void(seed, .5, .42) if f == "north" else back)(f, u, v, W, H))
    box(m, bone, "cu_peito_cima", -x, x, hy + ry, y1, z0, zc, rim(mat(seed + 1), "down", seed))
    box(m, bone, "cu_peito_baixo", -x, x, y0, hy - ry, z0, zc, rim(mat(seed + 2), "up", seed, .3))
    box(m, bone, "cu_peito_r", rx, x, hy - ry, hy + ry, z0, zc, rim(mat(seed + 3), "west", seed, .08))
    box(m, bone, "cu_peito_l", -x, -rx, hy - ry, hy + ry, z0, zc, rim(mat(seed + 4), "east", seed, .08))
    # cantos quebrados: arredondam o buraco, cada um de um tamanho
    for i, (sx, sy, kx, ky) in enumerate(((1, 1, .5, .34), (-1, 1, .34, .5), (1, -1, .3, .3), (-1, -1, .48, .26))):
        xa, xb = sorted((sx * rx, sx * rx * (1 - kx)))
        ya, yb = sorted((hy + sy * ry, hy + sy * ry * (1 - ky)))
        box(m, bone, f"cu_dente{i}", xa, xb, ya, yb, z0 + .35, zc,
            rim(mat(seed + 5 + i), "west" if sx > 0 else "east", seed + i, .15 if sy < 0 else 0))
    if rx > 2:
        for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1))):
            for j, (kx, ky) in enumerate(((.74, .13), (.14, .68))):
                xa, xb = sorted((sx * rx, sx * rx * (1 - kx)))
                ya, yb = sorted((hy + sy * ry, hy + sy * ry * (1 - ky)))
                box(m, bone, f"cu_degrau{i}{j}", xa, xb, ya, yb, z0 + .7 + .1 * j, zc,
                    rim(mat(seed + 20 + i), "west" if sx > 0 else "east", seed + i + j, .1))
        for i, (ex, ey) in enumerate(((-.4 * rx, .34 * ry), (.22 * rx, .5 * ry), (.55 * rx, .24 * ry))):
            m.cbox(bone, f"brasa_alta{i}", (ex, hy - ry + ey, zc - .15), (.6, .6, .5), ember(seed + 7 + i))
    s = max(.5, rx * .17)
    for i, (ex, w) in enumerate(((-rx * .42, 1.2), (.05 * rx, 1.7), (rx * .45, 1.0))):
        box(m, bone, f"brasa{i}", ex - s * w / 2, ex + s * w / 2, hy - ry, hy - ry + s * w * .7,
            zc - .9 - i * .2, zc + .1, ember(seed + i))


def visor(m, x, y0, y1, z0, z1, mat, seed):
    """elmo: rosto recuado escuro; testa, faces e nasal salientes deixam a fenda em V aberta."""
    h, zf = y1 - y0, z0 + .9
    ya, yb = y0 + h * .40, y0 + h * .64

    def face(f, u, v, W, H):
        if f != "north":
            return mat(seed)(f, u, v, W, H)
        t = 1 - v / H  # 0 embaixo
        uu = (u + .5) / W
        if .38 < t < .66 and .1 < uu < .9:
            if .47 < t < .57 and (.22 < uu < .34 or .66 < uu < .78):
                return (EMBER[0 if .25 < uu < .31 or .69 < uu < .75 else 1], True)
        return VOID
    box(m, "head", "cu_elmo", -x, x, y0, y1, zf, z1, face)
    box(m, "head", "cu_testa", -x - .25, x + .25, yb, y1 + .25, z0, zf + .6, mat(seed + 1))
    for s, t in ((1, "r"), (-1, "l")):
        box(m, "head", f"cu_face_{t}", s * x * .3, s * (x + .2), y0 - .2, ya, z0 + .1, zf + .3, mat(seed + 2 + s))
        box(m, "head", f"cu_tempora_{t}", s * x * .74, s * (x + .25), ya, yb, z0 + .05, zf + .3, mat(seed + 4 + s))
        box(m, "head", f"cu_cenho_{t}", s * .1, s * x * .55, yb - h * .09, yb + .1, z0 + .05, zf,
            mat(seed + 6 + s), rot=[0, 0, 14 * s])
    box(m, "head", "cu_nasal", -x * .17, x * .17, y0 - .1, yb, z0 - .15, zf + .2, mat(seed + 7))


def dangle(m, name, parent, pts, w, seed, col="3a3a3c"):
    """cabo de dois gomos (ossos próprios) com ponta quebrada."""
    a, b, c = pts
    m.bone(name, parent, a, tip=b)
    m.bone(name + "b", name, b, tip=c)
    m.seg(name, f"cabo_{name}", a, b, w, w, cable(seed, col), .2)
    m.seg(name + "b", f"cabo_{name}b", b, c, w * .9, w * .9, cable(seed + 1, col), .2)
    m.cbox(name + "b", f"cabo_{name}p", c, (w * 1.35, w * .9, w * 1.35), cable(seed + 2, "7a4a30"))
    m.dangles.append(("cable", name, math.dist(a, b), math.dist(b, c)))


def moss(m, name, parent, x0, x1, ytop, length, z, seed, density=1.0, rot=None):
    m.bone(name, parent, ((x0 + x1) / 2, ytop, z))
    box(m, name, f"musgo_{name}", x0, x1, ytop - length, ytop, z - .2, z + .2, drape(seed, density), rot,
        [(x0 + x1) / 2, ytop, z] if rot else None)
    m.dangles.append(("moss", name, length, 0))


def biped(m, neck, waist, sh, el, ha, hip, knee, ankle, arms=(1, -1)):
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, waist, 0))
    m.bone("head", "body", neck)
    for s, side in ((1, "right"), (-1, "left")):
        if s in arms:
            a, b, c = ([p[0] * s, p[1], p[2]] for p in (sh, el, ha))
            m.bone(f"{side}Arm", "body", a, tip=b)
            m.bone(f"{side}Forearm", f"{side}Arm", b, tip=c)
            m.bone(f"{side}Hand", f"{side}Forearm", c, tip=[c[0], c[1] - 3, c[2]])
        h, k, f = ([p[0] * s, p[1], p[2]] for p in (hip, knee, ankle))
        m.bone(f"{side}Leg", "root", h, tip=k)
        m.bone(f"{side}Shin", f"{side}Leg", k, tip=f)
        m.bone(f"{side}Foot", f"{side}Shin", f)


def new(stem):
    m = Model(stem)
    m.dangles = []
    return m


# ================================================================ cinemática
def aim(m, pose, bone, direction, xref, prev):
    """osso aponta para `direction` (mundo); o eixo X local fica o mais perto possível de `xref`."""
    b = m.bones[bone]
    M, _ = m.world(pose)[b["parent"]]
    rest = [t - p for t, p in zip(b["tip"], b["pivot"])]
    R = mmul(frame(mv(mt(M), direction), mv(mt(M), xref)), mt(frame(rest, (1, 0, 0))))
    pose.setdefault(bone, {})["r"] = to_euler(R, prev.get(bone, {}).get("r", (0, 0, 0)))


def orient(m, pose, bone, Rw, prev):
    """rotação do osso tal que a orientação final no mundo seja Rw."""
    b = m.bones[bone]
    M, _ = m.world(pose)[b["parent"]]
    before = [x + y for x, y in zip(prev.get(bone, {}).get("r", (0, 0, 0)), b["rest"])]
    pose.setdefault(bone, {})["r"] = [x - y for x, y in zip(to_euler(mmul(mt(M), Rw), before), b["rest"])]


def ik(m, pose, side, target, pole, prev):
    up, fo = m.bones[f"{side}Arm"], m.bones[f"{side}Forearm"]
    S = m.point(pose, "body", up["pivot"])
    L1, L2 = math.dist(up["pivot"], fo["pivot"]), math.dist(fo["pivot"], fo["tip"])
    v = [t - s for t, s in zip(target, S)]
    dist = math.sqrt(sum(a * a for a in v))
    n = unit(v)
    dist = max(abs(L1 - L2) + .05, min(L1 + L2 - .05, dist))
    a = (L1 * L1 - L2 * L2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(0, L1 * L1 - a * a))
    k = sum(p * q for p, q in zip(pole, n))
    p = unit([q - k * r for q, r in zip(pole, n)])
    E = [S[i] + n[i] * a + p[i] * h for i in range(3)]
    T = [S[i] + n[i] * dist for i in range(3)]
    xref = mv(m.world(pose)["body"][0], (1, 0, 0))
    aim(m, pose, f"{side}Arm", [E[i] - S[i] for i in range(3)], xref, prev)
    aim(m, pose, f"{side}Forearm", [T[i] - E[i] for i in range(3)], xref, prev)


def cubes_min(m, pose, pick):
    w = m.world(pose)
    best = 1e9
    for c in m.cubes:
        if pick(c):
            M, t = w[c["bone"]]
            for p in m.corners(c):
                best = min(best, sum(M[1][k] * p[k] for k in range(3)) + t[1])
    return best


def lay(m, pose, bone, rot, xz, prev, carry=()):
    """solta o osso no chão: orientação `rot` no mundo, pivô em xz, altura pelo que ele carrega."""
    orient(m, pose, bone, euler(rot), prev)
    b = m.bones[bone]
    M, t = m.world(pose)[b["parent"]]
    mine = {bone, *carry}

    def place(y):
        loc = mv(mt(M), [xz[0] - t[0], y - t[1], xz[1] - t[2]])
        pose[bone]["p"] = [loc[i] - b["pivot"][i] for i in range(3)]
    place(20)
    low = cubes_min(m, pose, lambda c: c["bone"] in mine and not c["name"].startswith(("cabo", "musgo")))
    place(20 - low)


def unsink(m, pose):
    """sobe cada peça solta que passar do chão durante a queda."""
    for bone, b in m.bones.items():
        if not b["parent"] or bone == "hammer":  # o martelo não sai da mão
            continue
        low = cubes_min(m, pose, lambda c: c["bone"] == bone and not c["name"].startswith(("cabo", "musgo")))
        if low < -.05 and low < 1e8:
            M, _ = m.world(pose)[b["parent"]]
            up = mv(mt(M), [0, -low, 0])
            old = pose.setdefault(bone, {}).get("p", (0, 0, 0))
            pose[bone]["p"] = [x + y for x, y in zip(old, up)]


# ================================================================ clipes
def ease(k, kind):
    if kind == "in":
        return k * k * k
    if kind == "out":
        return 1 - (1 - k) ** 3
    if kind == "snap":  # mecânico: parado, depois corre e trava com um repique
        if k < .3:
            return 0
        x = (k - .3) / .7
        return min(1, x * 1.45) + (.09 * math.sin((x - .69) / .31 * math.pi) if x > .69 else 0)
    if kind == "lin":
        return k
    return k * k * (3 - 2 * k)


def lerp(a, b, k):
    if isinstance(a, (tuple, list)):
        return tuple(x + (y - x) * k for x, y in zip(a, b))
    return a + (b - a) * k


def sample(keys, t):
    for i in range(len(keys) - 1):
        (t0, a, _), (t1, b, kind) = keys[i], keys[i + 1]
        if t <= t1 + 1e-9:
            k = ease(max(0, (t - t0) / (t1 - t0)), kind)
            return {n: lerp(a[n], b[n], k) for n in a}
    return dict(keys[-1][1])


def simulate(m, poses, times, state, loop):
    """cabos penduram no mundo e balançam com a âncora; musgo só tremula."""
    first = state.setdefault("_start", {})
    for kind, name, l1, l2 in m.dangles:
        par = m.bones[name]["parent"]
        piv = m.bones[name]["pivot"]
        anchors = [m.point(ps, par, piv) for ps in poses]
        x, v = state.get(name, ([0, 0], [0, 0]))
        x, v = list(x), list(v)
        out = []
        w = 9.0 + (rnd(len(name), ord(name[-1]), ord(name[0])) * 5)
        n = len(times)
        for cycle in range(4 if loop else 1):
            out = []
            for i in range(n):
                j = (i - 1) % (n - 1) if loop else max(0, i - 1)
                if not loop and i == 0:
                    out.append(list(x))
                    continue
                dt = (times[i] - times[i - 1]) if i else (times[1] - times[0])
                vel = [(anchors[i][a] - anchors[j][a]) / dt if (i or loop) else 0 for a in (0, 2)]
                for _ in range(4):
                    for a in range(2):
                        tgt = max(-.8, min(.8, -vel[a] * .03))
                        v[a] += (-w * w * (x[a] - tgt) - 2 * .28 * w * v[a]) * dt / 4
                        x[a] = max(-.9, min(.9, x[a] + v[a] * dt / 4))
                out.append(list(x))
        if loop:
            out[-1] = list(out[0])
        state[name] = (x, v)
        first[name] = out[0]
        prev = {}
        for i, ps in enumerate(poses):
            sx, sz = out[i]
            if kind == "moss":
                g = min(14, 100 / l1)
                ps[name] = {"r": [-sz * g, 0, sx * g]}
                continue
            for bone, ln in ((name, l1), (name + "b", l2)):
                b = m.bones[bone]
                rest = unit([t - p for t, p in zip(b["tip"], b["pivot"])])
                dr = [rest[0] * .6 + sx, -1.0, rest[2] * .6 + sz]
                if bone != name:
                    dr = [rest[0] * .6 + sx * 1.7, -1.0, rest[2] * .6 + sz * 1.7]
                dr = unit(dr)
                y = m.point(ps, b["parent"], b["pivot"])[1]
                if y + dr[1] * ln < .8:  # encosta no chão e se arrasta para trás
                    dy = max(-1.0, min(.9, (.8 - y) / ln))
                    hx, hz = dr[0], dr[2] if abs(dr[2]) + abs(dr[0]) > .05 else 1
                    if hz < .25:
                        hz = .25 + abs(hz) * .3
                    k = math.sqrt(max(0, 1 - dy * dy)) / math.hypot(hx, hz)
                    dr = [hx * k, dy, hz * k]
                M, _ = m.world(ps)[b["parent"]]
                turn = d.rot_between([t - p for t, p in zip(b["tip"], b["pivot"])], mv(mt(M), dr))
                ps[bone] = {"r": to_euler(turn, prev.get(bone, {}).get("r", (0, 0, 0)))}
            prev = {name: ps[name], name + "b": ps[name + "b"]}


def build_clips(m, fn, clips):
    """fn(params, prev_pose) -> pose. clips: {nome: (dur, loop, [(t, params, easing)])}."""
    state = {}
    for name in d.CLIPS:
        length, loop, keys = clips[name]
        n = round(length * FPS)
        times = sorted({round(length * i / n, 4) for i in range(n + 1)})
        poses, prev = [], {}
        for t in times:
            pose = fn(sample(keys, t), prev)
            poses.append(pose)
            prev = pose
        if name in ("move", "hit", "death", "windup"):
            state = {k: (list(v), [0, 0]) for k, v in start.items()}
        simulate(m, poses, times, state, loop == "loop")
        if name == "recovery":  # recovery termina exatamente no repouso (início do idle)
            idle0 = m.idle0
            for i, t in enumerate(times):
                k = max(0, (t / length - .6) / .4)
                if k:
                    for kind, dn, _, _ in m.dangles:
                        for bn in (dn, dn + "b") if kind == "cable" else (dn,):
                            a = poses[i][bn]["r"]
                            b = [y + 360 * round((x - y) / 360) for x, y in zip(a, idle0[bn]["r"])]
                            poses[i][bn]["r"] = list(lerp(a, b, ease(k, "")))
        if name == "idle":
            m.idle0 = poses[0]
            start = dict(state.pop("_start"))
        if loop == "loop":
            poses[-1] = poses[0]
        tracks = {}
        for bone in m.bones:
            for ch in ("r", "p"):
                vals = [(t, [round(v, 2) for v in ps.get(bone, {}).get(ch, (0, 0, 0))]) for t, ps in zip(times, poses)]
                if any(v != [0, 0, 0] for _, v in vals):
                    tracks.setdefault(bone, {})[ch] = vals
        m.clips[name] = (length, loop, tracks)


def K(base, t, kind="", **kw):
    bad = set(kw) - set(base)
    assert not bad, bad
    return (t, {**base, **kw}, kind)


def cycle(base, length, n, fn, kind="lin"):
    return [K(base, round(length * i / n, 4), kind, **fn(2 * math.pi * i / n, i % n)) for i in range(n + 1)]


# ================================================================ gravação
def write(m):
    for ppu in (2, 1.75, 1.5, 1.25):
        d.PPU = ppu
        try:
            _, used = d.pack(m)
            break
        except AssertionError:
            continue
    print(m.stem, "ppu:", ppu)
    d.write(m, metals=("cu_",))
    path = HERE / f"{m.stem}.bbmodel"
    doc = json.loads(path.read_text())
    for a in doc["animations"]:
        for an in a["animators"].values():
            for k in an["keyframes"]:
                k["interpolation"] = "linear"
    doc["visible_box"] = [6, 5, 2]
    # musgo não é metal
    tex = HERE / "textures"
    color = d.Image.open(tex / f"{m.stem}.png").convert("RGBA")
    mer = d.Image.open(tex / f"{m.stem}_mer.png").convert("RGBA")
    for y in range(color.height):
        for x in range(color.width):
            if color.getpixel((x, y))[:3] in MOSS:
                mer.putpixel((x, y), (0, 0, 235, 255))
    mer.save(tex / f"{m.stem}_mer.png")
    doc["textures"][2]["source"] = d.data_url(mer)
    path.write_text(json.dumps(doc, separators=(",", ":")))


# ================================================================ 1. SENTINELA
def sentinela():
    m = new("oco_sentinela")
    biped(m, (0, 22.2, -.3), 12.6, (5.1, 20.6, 0), (6.3, 15.8, .4), (7.0, 11.4, -.6),
          (2.2, 11.0, .3), (2.8, 6.2, -.9), (3.0, 2.0, .2), arms=(1,))
    C = lambda s, rust=.36, **kw: cu(s, "6b946c", rust=rust, **kw)
    ST = lambda s, base="4a4038", **kw: stone(s, base, **kw)
    # tronco
    chest(m, "body", 4.1, 15.6, 22.0, -3.4, 2.9, 18.8, 2.2, 2.0, 2.6, lambda s: C(s, moss=.12), ST(3), 10)
    box(m, "body", "cu_gola", -3.2, 3.2, 21.4, 22.6, -2.4, 2.2, C(18, moss=.3))
    box(m, "body", "pescoco", -1.2, 1.2, 22.2, 23.2, -1.4, 1.0, ST(19))
    for i, (x0, x1, y0, y1) in enumerate(((-3.4, -.2, 19.2, 21.6), (.2, 3.4, 19.2, 21.6), (-3.4, -.2, 16.4, 18.8),
                                          (.2, 3.4, 16.4, 18.8))):
        box(m, "body", f"cu_costas{i}", x0, x1, y0, y1, 2.8, 3.5, C(20 + i, moss=.55, crack=0))
    box(m, "body", "ventre", -2.9, 2.9, 12.8, 15.9, -2.3, 2.2, ST(25, crack=5))
    box(m, "body", "ventre_placa", -2.3, 2.3, 13.6, 15.4, -2.8, -2.2, ST(26, base="4c443c"))
    box(m, "body", "cu_cinto", -3.5, 3.5, 11.4, 13.2, -2.9, 2.8, C(27))
    box(m, "body", "cu_tanga", -1.4, 1.4, 8.6, 11.6, -2.85, -2.1, C(28, moss=.3))
    box(m, "body", "quadril", -2.6, 2.6, 10.2, 11.6, -1.7, 1.8, ST(29))
    # cabeça: alta, com canto quebrado no topo
    visor(m, 2.2, 22.9, 28.0, -2.9, 1.7, lambda s: C(30 + s, crack=1, moss=.16), 30)
    box(m, "head", "cu_cimo", -2.0, .7, 28.0, 28.9, -2.4, 1.4, C(40, moss=.45))
    box(m, "head", "quebra_topo", .7, 1.9, 27.4, 28.35, -3.25, -1.6, void(2))
    # braço direito inteiro
    for side, s in (("right", 1),):
        a, f, h = (m.bones[side + n]["pivot"] for n in ("Arm", "Forearm", "Hand"))
        box(m, "rightArm", "cu_ombreira", 3.9, 7.4, 19.2, 22.6, -2.3, 2.3, C(50, moss=.35), rot=[0, 0, -10])
        box(m, "rightArm", "cu_ombreira_t", 4.5, 7.8, 21.6, 23.0, -1.8, 1.8, C(51, moss=.3), rot=[0, 0, -10])
        m.seg("rightArm", "braco", a, f, 2.2, 2.4, ST(52), .5)
        m.seg("rightForearm", "antebraco", f, h, 2.0, 2.1, ST(53), .4)
        m.seg("rightForearm", "cu_manopla", [p + (q - p) * .15 for p, q in zip(f, h)],
              [p + (q - p) * .85 for p, q in zip(f, h)], 3.3, 3.5, C(54), .2)
        x, y, z = h
        m.cbox("rightHand", "cu_punho", (x, y - .9, z), (2.6, 2.4, 2.8), C(55))
        for i, dz in enumerate((-.85, .35)):
            m.cbox("rightHand", f"dedo{i}", (x - .45, y - 2.9, z + dz), (1.2, 2.2, 1.0), ST(56 + i, base="5a4a3c"))
            m.cbox("rightHand", f"dedo_p{i}", (x - .9, y - 4.1, z + dz), (1.1, 1.0, 1.0), ST(58 + i, base="50443a"))
        m.cbox("rightHand", "polegar", (x + .2, y - 2.3, z - 1.55), (1.0, 2.4, .9), ST(60, base="6a4a34"), rot=[18, 0, 0])
    # ombro esquerdo arrancado: toco quebrado com cabos
    box(m, "body", "cu_toco", -6.6, -3.9, 18.6, 21.9, -2.0, 1.9, C(61, rust=.55, crack=3), rot=[0, 0, 7])
    box(m, "body", "toco_quebra", -7.2, -6.0, 18.9, 20.7, -1.2, 1.2, ST(62, base="2a2420", crack=5))
    box(m, "body", "toco_lasca", -6.9, -5.9, 20.6, 22.5, -1.6, -.3, ST(63, crack=4), rot=[0, 0, 24])
    box(m, "body", "toco_lasca2", -6.6, -5.6, 17.8, 19.2, .2, 1.4, ST(64), rot=[0, 0, -20])
    dangle(m, "cabA", "body", [(-5.6, 19.0, -1.2), (-6.0, 15.8, -1.4), (-6.3, 12.8, -1.5)], .8, 1)
    dangle(m, "cabB", "body", [(-6.7, 19.3, 0), (-7.3, 16.4, 0), (-7.5, 14.4, .1)], .8, 2, "7a4330")
    dangle(m, "cabC", "body", [(-5.9, 18.9, 1.0), (-6.4, 15.3, 1.3), (-6.5, 11.6, 1.5)], .7, 3, "55565a")
    dangle(m, "cabD", "body", [(-7.0, 19.5, -.9), (-8.0, 17.4, -1.0), (-8.3, 16.0, -1.0)], .6, 4)
    # musgo
    moss(m, "mo1", "body", 2.4, 3.7, 22.3, 10.6, -3.75, 3)
    moss(m, "mo2", "body", -2.6, -1.4, 22.6, 3.0, -3.7, 5)
    moss(m, "mo3", "body", .8, 3.0, 21.8, 8.0, 3.8, 8)
    moss(m, "mo4", "body", -3.1, -1.4, 21.8, 6.6, 3.8, 9)
    moss(m, "mo5", "rightArm", 4.3, 7.0, 20.0, 4.0, -2.55, 12, .8)
    # pernas
    for side, s, t in (("right", 1, "r"), ("left", -1, "l")):
        h, k, a = (m.bones[side + n]["pivot"] for n in ("Leg", "Shin", "Foot"))
        m.seg(side + "Leg", f"coxa_{t}", h, k, 2.8, 3.1, ST(70 + s, crack=5, moss=.2), .5)
        m.cbox(side + "Shin", f"joelho_{t}", tuple(k), (2.3, 2.0, 2.5), ST(73 + s, base="302b27"))
        m.seg(side + "Shin", f"canela_{t}", k, a, 2.0, 2.2, ST(75 + s), .3)
        x = a[0]
        box(m, side + "Shin", f"cu_greva_{t}", x - 1.8, x + 1.8, 2.6, 5.7, -2.2, 1.6, C(77 + s, moss=.25))
        box(m, side + "Shin", f"cu_greva_b_{t}", x - 1.5 + .4 * s, x + .2 + .4 * s, 1.7, 2.8, -2.05, -.6, C(80 + s))
        box(m, side + "Foot", f"tornozelo_{t}", x - 1.2, x + 1.2, 1.3, 2.6, -.9, 1.3, ST(82 + s))
        box(m, side + "Foot", f"cu_pe_{t}", x - 1.6, x + 1.6, 0, 1.6, -2.6, 1.9, C(84 + s, moss=.2))
        box(m, side + "Foot", f"cu_bico_{t}", x - 1.3, x + 1.3, 0, 1.0, -3.4, -2.4, C(86 + s))

    base = dict(body=(0, 0, 0), bp=(0, 0, 0), head=(-8, 0, 4), hand=(7.2, 11.4, -.8), pole=(.5, 0, 1),
                wrist=(0, 0, 0), legR=(6, -16, 3), legL=(6, -16, -3), rootz=0.0, fall=0.0)

    def fn(p, prev):
        pose = {"body": {"r": list(p["body"]), "p": list(p["bp"])}, "head": {"r": list(p["head"])},
                "root": {"p": [0, 0, p["rootz"]]}, "rightHand": {"r": list(p["wrist"])}}
        for side, key in (("right", "legR"), ("left", "legL")):
            th, kn, sp = p[key]
            pose[side + "Leg"] = {"r": [th, 0, sp]}
            pose[side + "Shin"] = {"r": [kn, 0, 0]}
            pose[side + "Foot"] = {"r": [-th - kn, 0, -sp]}
        low = cubes_min(m, pose, lambda c: c["bone"].endswith(("Foot", "Shin")) and c["name"][:3] != "mus")
        pose["root"]["p"][1] = -low
        ik(m, pose, "right", m.point(pose, "body", p["hand"]), mv(m.world(pose)["body"][0], p["pole"]), prev)
        k = p["fall"]
        if k:  # desmonta: tronco tomba, cabeça rola, braço e pernas se soltam
            end = {b: dict(v) for b, v in pose.items()}
            lay(m, end, "body", (-84, 14, 6), (0, -2.0), prev,
                ("mo1", "mo2", "mo3", "mo4", "cabA", "cabB", "cabC", "cabD"))
            lay(m, end, "head", (8, 34, 96), (-7.5, -9.5), prev)
            lay(m, end, "rightArm", (-86, 0, 62), (8.0, -5.0), prev, ("mo5",))
            lay(m, end, "rightForearm", (-88, 0, 12), (11.5, -3.5), prev)
            lay(m, end, "rightHand", (-90, 30, 0), (12.2, -8.0), prev)
            for side, s in (("right", 1), ("left", -1)):
                lay(m, end, side + "Leg", (84, -18 * s, 8 * s), (2.6 * s, 2.0), prev)
                lay(m, end, side + "Shin", (-88, 30 * s, 0), (4.6 * s, 7.5 + s), prev)
                lay(m, end, side + "Foot", (0, 24 * s, 0), (6.6 * s, 3.0 + 2 * s), prev)
            for b, v in end.items():
                for ch in ("r", "p"):
                    a = pose.get(b, {}).get(ch, (0, 0, 0))
                    z = v.get(ch, (0, 0, 0))
                    pose.setdefault(b, {})[ch] = list(lerp(a, z, k))
            unsink(m, pose)
        return pose

    def idle(a, i):
        jolt = 1 if i == 9 else 0
        return dict(body=(-1.5 * math.sin(a), 2 * math.sin(a), 0), bp=(0, .25 * math.sin(a), 0),
                    head=(-8 + 2 * math.sin(a), 9 * math.sin(a) + 12 * jolt, 4 + 7 * jolt),
                    hand=(7.2 + .2 * math.sin(a), 11.4 + .3 * math.sin(a) + .9 * jolt, -.8 - .5 * jolt))

    def move(a, i):
        s, c = math.sin(a), math.cos(a)
        hit = 1 if i in (0, 4) else 0
        return dict(legR=(6 + 26 * s, -14 - 34 * max(0, c), 3), legL=(6 - 26 * s, -14 - 34 * max(0, -c), -3),
                    body=(-7 - 4 * hit, 7 * s, 3 * c), bp=(0, -.5 * hit, 0), head=(-6 + 7 * hit, -6 * s, 4 - 4 * c),
                    hand=(7.4, 11.8 + abs(s) * .5, -.8 + 4.2 * s))

    base.update(idle(0, 0))
    cocked = K(base, 0, body=(7, -38, -4), bp=(0, -.3, 1.0), head=(-4, 30, 2), hand=(9.0, 22.0, 5.0),
               pole=(1, -.3, .5), legR=(-12, -16, 6), legL=(30, -36, -5), rootz=.8)[1]
    punched = K(base, 0, body=(-18, 30, 5), bp=(0, -.6, -1.8), head=(6, -24, -3), hand=(1.0, 17.0, -10.5),
                pole=(1, -.4, .2), legR=(-24, -10, 5), legL=(42, -46, -5), rootz=-2.0)[1]
    flinch = dict(body=(15, -10, 7), bp=(0, -.3, .9), head=(16, 14, -10), hand=(9.0, 13.5, 2.0),
                  legR=(10, -24, 4), legL=(2, -18, -4), rootz=.9)
    base.update(idle(0, 0))
    clips = {
        "idle": (3.0, "loop", cycle(base, 3.0, 12, idle, "snap")),
        "move": (1.2, "loop", cycle(base, 1.2, 8, move, "snap")),
        "windup": (.7, "once", [K(base, 0), K(base, .12, "out", body=(-6, 8, 0), hand=(7.0, 12.5, -3.5)),
                                (.42, cocked, ""),
                                (.55, {**cocked, "body": (9, -44, -5), "hand": (9.2, 23.0, 5.4)}, "out"),
                                (.7, cocked, "")]),
        "attack": (.3, "once", [(0, cocked, ""),
                                (.08, {**cocked, "body": (-4, -6, 0), "hand": (8.5, 19.0, -5.0), "rootz": -.4}, "lin"),
                                (.16, {**punched, "body": (-21, 36, 6), "hand": (.4, 16.8, -11.0)}, "out"),
                                (.3, punched, "")]),
        "recovery": (.7, "once", [(0, punched, ""), (.2, {**punched, "body": (-20, 28, 5), "hand": (1.2, 14.5, -9.5)}, ""),
                                  K(base, .5, "snap", body=(-3, -4, 0), hand=(7.6, 12.2, -1.6)), K(base, .7)]),
        "hit": (.3, "once", [K(base, 0), K(base, .06, "out", **flinch), K(base, .13, "lin", **flinch),
                             K(base, .3)]),
        "death": (1.2, "hold", [K(base, 0), K(base, .15, "out", **flinch),
                                K(base, .34, "", body=(-4, 6, -5), head=(-20, -12, 14), hand=(8.0, 10.0, -1.0),
                                  legR=(34, -74, 8), legL=(10, -40, -8)),
                                K(base, .84, "in", body=(-16, 8, -7), head=(-30, -18, 20), hand=(8.5, 9.0, -2.0),
                                  legR=(50, -100, 10), legL=(30, -80, -10), fall=1.0),
                                K(base, .93, "out", body=(-16, 8, -7), head=(-30, -18, 20), hand=(8.5, 9.0, -2.0),
                                  legR=(50, -100, 10), legL=(30, -80, -10), fall=.95),
                                K(base, 1.02, "in", body=(-16, 8, -7), head=(-30, -18, 20), hand=(8.5, 9.0, -2.0),
                                  legR=(50, -100, 10), legL=(30, -80, -10), fall=1.0),
                                K(base, 1.2, body=(-16, 8, -7), head=(-30, -18, 20), hand=(8.5, 9.0, -2.0),
                                  legR=(50, -100, 10), legL=(30, -80, -10), fall=1.0)]),
    }
    build_clips(m, fn, clips)
    write(m)
    return m


# ================================================================ 2. COLOSSO
HEAD_L = 13.0


def hammer_dir(phi, lat):
    a = math.radians(phi)
    return unit([lat, -math.cos(a), -math.sin(a)])


def set_hammer(m, pose, phi, lat, slam, prev, side=None):
    """mão -> martelo no ângulo phi (0 = para baixo, 90 = para a frente); a cabeça nunca entra no chão."""
    def low(a):
        xref = side or mv(m.world(pose)["body"][0], (1, 0, 0))
        aim(m, pose, "hammer", hammer_dir(a, lat), xref, prev)
        return cubes_min(m, pose, lambda c: c["bone"] == "hammer")

    def touch():
        lo, hi = 5.0, 175.0
        for _ in range(22):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if low(mid) < 0 else (lo, mid)
        return hi
    if slam > 0:
        phi = lerp(phi, touch(), slam)
    if low(phi) < -.02 and phi < 125:
        phi = touch()
        low(phi)


def lift_hammer(m, pose):
    """se o martelo passar do chão, sobe o braço inteiro (a mão não solta o cabo)."""
    low = cubes_min(m, pose, lambda c: c["bone"] == "hammer")
    if low < 0:
        M, _ = m.world(pose)["body"]
        old = pose["rightArm"].get("p", (0, 0, 0))
        pose["rightArm"]["p"] = [x + y for x, y in zip(old, mv(mt(M), [0, -low, 0]))]


def colosso():
    m = new("oco_colosso")
    biped(m, (0, 40.6, -1.0), 24.0, (10.6, 37.6, 0), (12.3, 29.4, .7), (12.9, 21.0, -.6),
          (3.9, 22.0, .5), (4.9, 13.2, -.9), (5.4, 3.8, .3))
    C = lambda s, rust=.22, base="5f8a6b", **kw: cu(s, base, rust=rust, **kw)
    ST = lambda s, base="423d37", **kw: stone(s, base, **kw)
    # ---------------- tronco
    chest(m, "body", 7.8, 29.0, 41.2, -6.2, 4.2, 35.2, 4.0, 3.9, 4.6, lambda s: C(s, moss=.14), ST(3), 110)
    box(m, "body", "cu_jugo", -6.0, 6.0, 40.4, 42.4, -5.0, 3.6, C(118, moss=.4))
    for s, t in ((1, "r"), (-1, "l")):
        box(m, "body", f"cu_gola_{t}", s * 4.0, s * 6.0, 41.6, 43.8, -4.4, 1.6, C(119 + s, moss=.35))
        box(m, "body", f"cu_peitoral_{t}", s * 4.6, s * 7.4, 29.8, 33.4, -6.9, -6.0, C(122 + s, moss=.2))
    box(m, "body", "cu_placa_costas", -5.8, 5.8, 32.2, 40.2, 4.0, 5.6, C(124, moss=.16, grid=True))
    box(m, "body", "cu_placa_costas_b", -5.0, 5.0, 29.6, 32.4, 4.0, 5.0, C(125, moss=.3))
    box(m, "body", "ventre", -5.6, 5.6, 24.4, 29.4, -3.8, 3.2, ST(126, crack=7))
    box(m, "body", "ventre_bloco_r", .4, 5.0, 25.0, 28.4, -4.6, -3.6, ST(127, base="4b453e"))
    box(m, "body", "ventre_bloco_l", -5.0, -.4, 25.4, 28.8, -4.4, -3.6, ST(128, base="38342f", crack=5))
    box(m, "body", "cu_cinto", -6.4, 6.4, 22.0, 24.8, -4.8, 4.2, C(130, moss=.18))
    box(m, "body", "cu_tanga", -2.6, 2.6, 17.6, 22.2, -4.9, -3.4, C(131, moss=.35))
    box(m, "body", "cu_tanga_t", -2.6, 2.6, 18.6, 22.2, 3.0, 4.4, C(132, moss=.3))
    box(m, "body", "quadril", -4.6, 4.6, 19.8, 22.2, -3.0, 2.8, ST(133))
    # ---------------- cabeça pequena, afundada entre os ombros
    box(m, "body", "pescoco", -2.2, 2.2, 40.8, 43.0, -3.0, 1.0, ST(134))
    visor(m, 3.2, 41.6, 48.0, -6.6, -.6, lambda s: C(140 + s, crack=1, moss=.1), 140)
    box(m, "head", "cu_cimo", -2.3, 2.3, 48.0, 49.0, -6.0, -1.6, C(150, moss=.3))
    # ---------------- ombreiras enormes
    for s, t in ((1, "r"), (-1, "l")):
        side = "rightArm" if s > 0 else "leftArm"
        box(m, side, f"junta_{t}", s * 7.2, s * 11.2, 35.6, 39.8, -2.4, 2.4, ST(159, base="2f2b27"))
        box(m, side, f"cu_ombreira_{t}", s * 8.0, s * 16.0, 35.0, 43.0, -5.2, 5.2, C(160 + s, moss=.22, crack=2))
        box(m, side, f"cu_ombreira_cimo_{t}", s * 9.0, s * 15.2, 42.8, 44.8, -4.2, 4.2, C(163 + s, moss=.5))
        box(m, side, f"cu_ombreira_face_{t}", s * 9.4, s * 14.6, 36.2, 41.6, -6.1, -5.0, C(166 + s, base="5a8a6c", moss=.2))
        box(m, side, f"cu_ombreira_lado_{t}", s * 15.8, s * 16.9, 36.0, 41.6, -3.2, 3.2, C(169 + s, base="5a8a6c"))
        box(m, side, f"cu_ombreira_aba_{t}", s * 9.6, s * 15.4, 33.2, 35.2, -4.2, 4.2, C(172 + s, moss=.3))
    for side, s, t in (("right", 1, "r"), ("left", -1, "l")):
        a, f, h = (m.bones[side + n]["pivot"] for n in ("Arm", "Forearm", "Hand"))
        m.seg(side + "Arm", f"braco_{t}", a, f, 4.6, 4.8, ST(180 + s, crack=6), .6)
        m.cbox(side + "Forearm", f"cotovelo_{t}", (f[0], f[1], f[2]), (4.0, 3.2, 4.4), ST(183 + s, base="2f2b27"))
        p = lambda k: [u + (v - u) * k for u, v in zip(f, h)]
        m.seg(side + "Forearm", f"cu_bracal_{t}", p(.08), p(.94), 7.0, 7.2, C(186 + s, moss=.1, crack=2, grid=True), .2)
        m.seg(side + "Forearm", f"cu_bracal_anel_{t}", p(.52), p(.62), 7.8, 8.0, C(189 + s, base="3e6450"), .1)
        x, y, z = h
        m.cbox(side + "Hand", f"cu_punho_{t}", (x, y - 1.9, z - .1), (5.0, 4.0, 5.0), C(192 + s, moss=.1))
        for i, dz in enumerate((-1.7, .1, 1.9)):
            m.cbox(side + "Hand", f"dedo{i}_{t}", (x - 2.8 * s, y - 2.9, z + dz - .2), (1.6, 2.8, 1.5), ST(195 + i + s, base="4a443b"))
        m.cbox(side + "Hand", f"polegar_{t}", (x - .6 * s, y - 2.6, z - 3.0), (1.7, 3.0, 1.6), ST(199 + s, base="4a443b"))
    # ---------------- martelo (preso à mão direita)
    wx, wy, wz = m.bones["rightHand"]["pivot"]
    g = [wx - .6, wy - 2.3, wz - .2]
    rot = [44, 0, 17]
    R = euler(rot)
    tip = [g[i] + v for i, v in enumerate(mv(R, (0, -HEAD_L, 0)))]
    m.bone("hammer", "rightHand", g, tip=tip)

    def hb(name, x, y0, y1, z0, z1, paint):
        box(m, "hammer", name, g[0] - x, g[0] + x, g[1] + y0, g[1] + y1, g[2] + z0, g[2] + z1, paint, rot, g)
    wood = ST(200, base="4e3a2a", crack=2)
    hb("cabo", .9, -HEAD_L, 8.6, -.9, .9, wood)
    hb("cu_pomo", 1.5, 8.2, 10.6, -1.5, 1.5, C(201, base="426a52"))
    hb("cu_cabo_anel", 1.3, -8.6, -7.2, -1.3, 1.3, C(202, base="426a52"))
    hb("cu_cabeca", 3.9, -HEAD_L - 3.9, -HEAD_L + 3.9, -4.6, 4.6, C(203, moss=.14, crack=3))
    hb("cu_cabeca_topo_f", 4.6, -HEAD_L - 4.6, -HEAD_L + 4.6, -7.4, -4.4, C(204, base="588a6a", moss=.1))
    hb("cu_cabeca_topo_t", 4.6, -HEAD_L - 4.6, -HEAD_L + 4.6, 4.4, 7.4, C(205, base="588a6a", moss=.1))
    hb("cu_cabeca_selo", 4.6, -HEAD_L - 1.8, -HEAD_L + 1.8, -1.8, 1.8, C(206, base="3e6450"))
    # ---------------- musgo
    moss(m, "mo1", "rightArm", 9.0, 15.2, 43.2, 11.0, -6.35, 31, .85)
    moss(m, "mo2", "leftArm", -14.8, -8.6, 43.2, 13.5, -6.35, 32, .85)
    moss(m, "mo3", "rightArm", 9.6, 15.6, 43.6, 14.0, 5.45, 33, .9)
    moss(m, "mo4", "leftArm", -15.6, -9.6, 43.6, 12.0, 5.45, 34, .9)
    moss(m, "mo5", "body", 4.6, 7.8, 41.4, 17.5, -7.2, 35)
    moss(m, "mo6", "body", -7.4, -4.8, 41.4, 14.0, -7.2, 36)
    moss(m, "mo7", "body", -5.6, 5.6, 40.4, 12.0, 5.85, 37, .65)
    moss(m, "mo8", "body", -3.0, -.6, 42.4, 3.6, -5.3, 38)
    # ---------------- pernas
    for side, s, t in (("right", 1, "r"), ("left", -1, "l")):
        h, k, a = (m.bones[side + n]["pivot"] for n in ("Leg", "Shin", "Foot"))
        m.seg(side + "Leg", f"coxa_{t}", h, k, 5.4, 5.8, ST(210 + s, crack=7, moss=.12), .7)
        m.cbox(side + "Shin", f"joelho_{t}", tuple(k), (4.4, 3.4, 4.8), ST(213 + s, base="2f2b27"))
        m.seg(side + "Shin", f"canela_{t}", k, a, 4.2, 4.4, ST(216 + s), .4)
        x = a[0]
        box(m, side + "Shin", f"cu_greva_{t}", x - 3.2, x + 3.2, 4.2, 12.6, -3.0, 2.8, C(219 + s, moss=.4))
        box(m, side + "Shin", f"cu_greva_placa_{t}", x - 2.3, x + 2.3, 8.6, 13.8, -4.0, -2.8, C(222 + s, base="588a6a", moss=.2))
        box(m, side + "Foot", f"cu_pe_{t}", x - 3.5, x + 3.5, 1.4, 4.4, -3.8, 3.6, C(225 + s, moss=.45))
        box(m, side + "Foot", f"cu_sola_{t}", x - 3.9, x + 3.9, 0, 1.6, -4.6, 4.0, C(228 + s, base="426a52", moss=.2))
        box(m, side + "Foot", f"cu_bico_{t}", x - 3.0, x + 3.0, 0, 2.4, -6.0, -4.4, C(231 + s))

    base = dict(body=(0, 0, 0), bp=(0, 0, 0), head=(-4, 0, 0), handR=(12.9, 21.6, -1.6), handL=(-12.6, 21.2, -1.4),
                poleR=(.4, 0, 1), poleL=(-.4, 0, 1), phi=50.0, lat=.22, slam=0.0, legR=(3, -9, 3),
                legL=(3, -9, -3), rootz=0.0, fall=0.0)

    def fn(p, prev):
        pose = {"body": {"r": list(p["body"]), "p": list(p["bp"])}, "head": {"r": list(p["head"])},
                "root": {"p": [0, 0, p["rootz"]]}}
        for side, key in (("right", "legR"), ("left", "legL")):
            th, kn, sp = p[key]
            pose[side + "Leg"] = {"r": [th, 0, sp]}
            pose[side + "Shin"] = {"r": [kn, 0, 0]}
            pose[side + "Foot"] = {"r": [-th - kn, 0, -sp]}
        pose["root"]["p"][1] = -cubes_min(m, pose, lambda c: c["bone"].endswith("Foot"))
        xr = mv(m.world(pose)["body"][0], (1, 0, 0))
        for side, h, pl in (("right", "handR", "poleR"), ("left", "handL", "poleL")):
            ik(m, pose, side, m.point(pose, "body", p[h]), mv(m.world(pose)["body"][0], p[pl]), prev)
        set_hammer(m, pose, p["phi"], p["lat"], p["slam"], prev)
        k = p["fall"]
        if k:
            end = {b: dict(v) for b, v in pose.items()}
            lay(m, end, "body", (-82, -6, -5), (0, 1.0), prev, ("mo5", "mo6", "mo7", "mo8"))
            lay(m, end, "head", (-20, 30, 84), (-7.0, -28.0), prev)
            for side, s in (("right", 1), ("left", -1)):
                lay(m, end, side + "Arm", (-88, 0, 70 * s), (13.5 * s, -12.0), prev,
                    ("mo1", "mo3") if s > 0 else ("mo2", "mo4"))
                lay(m, end, side + "Forearm", (-90, 0, 14 * s), (20.0 * s, -10.0), prev)
                lay(m, end, side + "Hand", (-90, 0, 0), (21.5 * s, -19.0), prev)
                lay(m, end, side + "Leg", (-84, 14 * s, 10 * s), (5.2 * s, 3.0), prev)
                lay(m, end, side + "Shin", (-90, 26 * s, 0), (7.6 * s, 13.0 + s), prev)
                lay(m, end, side + "Foot", (0, -22 * s, 0), (11.0 * s, 20.0 + 2 * s), prev)
            set_hammer(m, end, 90, .55, 0.0, prev, (0, 1, 0))  # deitado de lado
            lift_hammer(m, end)
            for b, v in end.items():
                for ch in ("r", "p"):
                    a = pose.get(b, {}).get(ch, (0, 0, 0))
                    pose.setdefault(b, {})[ch] = list(lerp(a, v.get(ch, (0, 0, 0)), k))
            unsink(m, pose)
            lift_hammer(m, pose)
        return pose

    def idle(a, i):
        s = math.sin(a)
        jolt = 1 if i == 10 else 0
        return dict(body=(-2 * s, 1.5 * math.sin(a), 0), bp=(0, .4 * s, 0),
                    head=(-4 + 2 * s, 8 * math.sin(a - .7) + 14 * jolt, 6 * jolt),
                    handR=(12.9, 21.6 + .5 * s, -1.6), handL=(-12.6, 21.2 + .6 * math.sin(a - .6) + 1.2 * jolt, -1.4),
                    phi=50 + 2 * s)

    def move(a, i):
        s, c = math.sin(a), math.cos(a)
        hit = 1 if i in (0, 4) else 0
        return dict(legR=(3 + 22 * s, -7 - 30 * max(0, c), 4), legL=(3 - 22 * s, -7 - 30 * max(0, -c), -4),
                    body=(-6 - 4 * hit, 6 * s, 3.5 * c), bp=(0, -.9 * hit, 0), head=(-1 + 6 * hit, -5 * s, -3 * c),
                    handR=(13.4, 22.2, -1.6 + 3.0 * s), handL=(-12.8, 21.8, -1.4 - 5.0 * s), phi=54 - 6 * s)

    base.update(idle(0, 0))
    up = K(base, 0, body=(14, -10, 0), bp=(0, .5, 1.2), head=(-18, 8, 0), handR=(9.0, 47.0, 1.0),
           handL=(-13.5, 31.0, -9.0), poleR=(1, 0, -.2), poleL=(-1, -.3, .6), phi=232.0, lat=-.05,
           legR=(-10, -12, 6), legL=(22, -26, -6), rootz=1.0)[1]
    slam = K(base, 0, body=(-34, 6, 0), bp=(0, -2.0, -1.5), head=(24, -4, 0), handR=(8.5, 22.0, -14.0),
             handL=(-15.0, 27.0, 5.0), poleR=(1, .3, .5), poleL=(-1, 0, .7), phi=80.0, lat=-.05, slam=1.0,
             legR=(-16, -18, 7), legL=(40, -52, -7), rootz=-2.0)[1]
    flinch = dict(body=(9, -5, 4), bp=(0, -.5, 1.0), head=(14, 12, -8), handR=(14.0, 24.0, 2.0),
                  handL=(-13.8, 25.0, 3.0), legR=(8, -18, 3), legL=(0, -12, -3), phi=58.0, rootz=.8)
    buckle = dict(body=(-12, 4, -5), head=(-22, -14, 12), handR=(13.5, 17.0, -4.0), handL=(-12.0, 18.0, -5.0),
                  legR=(40, -88, 6), legL=(14, -52, -6), phi=70.0, lat=.4)
    down = dict(body=(-22, 4, -6), head=(-28, -18, 18), handR=(13.5, 16.0, -5.0), handL=(-12.0, 16.0, -6.0),
                legR=(52, -104, 8), legL=(34, -88, -8), phi=80.0, lat=.45)
    over = {**up, "handR": (8.5, 49.0, -4.0), "phi": 172.0, "body": (0, -4, 0), "bp": (0, 0, 0)}
    fwd = {**slam, "handR": (8.5, 37.0, -15.0), "phi": 112.0, "slam": 0.0, "body": (-16, 2, 0), "bp": (0, -.6, -.8)}
    base.update(idle(0, 0))
    clips = {
        "idle": (3.6, "loop", cycle(base, 3.6, 12, idle, "snap")),
        "move": (1.8, "loop", cycle(base, 1.8, 8, move, "snap")),
        "windup": (1.2, "once", [K(base, 0), K(base, .22, "", body=(-9, 6, 0), handR=(14.0, 20.0, -5.0), phi=62.0,
                                                  legR=(10, -26, 4), legL=(10, -26, -4)),
                                 K(base, .55, "", body=(2, -6, 0), handR=(14.5, 34.0, -10.0), phi=115.0, lat=.12,
                                   poleR=(1, -.2, .4), handL=(-13.0, 25.0, -7.0)),
                                 (.86, up, ""), (.98, {**up, "body": (17, -12, 0), "phi": 244.0, "handR": (9.0, 47.5, 2.4)}, "out"),
                                 (1.2, up, "")]),
        "attack": (.4, "once", [(0, up, ""), (.1, over, "in"), (.18, fwd, "lin"), (.25, slam, "lin"),
                                (.31, {**slam, "bp": (0, -2.9, -1.5), "body": (-37, 6, 0), "head": (32, -4, 0)}, "out"),
                                (.4, slam, "")]),
        "recovery": (1.0, "once", [(0, slam, ""), (.3, {**slam, "body": (-32, 5, 0), "head": (16, -8, 3)}, ""),
                                   K(base, .66, "", body=(-14, -3, 0), handR=(13.8, 24.0, -10.0), phi=72.0,
                                     legR=(2, -20, 4), legL=(14, -30, -4)),
                                   K(base, .86, "snap", body=(2, 0, 0)), K(base, 1.0)]),
        "hit": (.3, "once", [K(base, 0), K(base, .06, "out", **flinch), K(base, .13, "lin", **flinch), K(base, .3)]),
        "death": (1.2, "hold", [K(base, 0), K(base, .15, "out", **flinch), K(base, .42, "", **buckle),
                                K(base, .86, "in", fall=1.0, **down), K(base, .95, "out", fall=.955, **down),
                                K(base, 1.04, "in", fall=1.0, **down), K(base, 1.2, fall=1.0, **down)]),
    }
    build_clips(m, fn, clips)
    write(m)
    return m


# ================================================================ 3. RASTEJANTE
CRAWL_PITCH, CRAWL_W = -18.0, (0.0, 8.5, 2.0)
CRAWL_DY = 1.5  # o corpo é montado esta altura acima e depois assentado


def unpitch(p):
    """ponto do mundo (pose de repouso) -> coordenadas locais do tronco inclinado."""
    v = mv(mt(euler((CRAWL_PITCH, 0, 0))), [a - b for a, b in zip(p, CRAWL_W)])
    return [round(a + b, 3) for a, b in zip(v, CRAWL_W)]


def rastejante():
    m = new("oco_rastejante")
    C = lambda s, rust=.5, base="697d5c", **kw: cu(s, base, rust=rust, **kw)
    ST = lambda s, base="4b423a", **kw: stone(s, base, **kw)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", CRAWL_W, rest=(CRAWL_PITCH, 0, 0))
    m.bone("head", "body", (0, 15.2, -.6), rest=(14, 0, 0))
    wrist = (8.7, 3.2, -4.6)
    for s, side in ((1, "right"), (-1, "left")):
        sh, el, ha = (unpitch((x * s, y, z)) for x, y, z in ((6.5, 12.2 + CRAWL_DY, -.6), (9.3, 7.4 + CRAWL_DY, .4),
                                                          (wrist[0], wrist[1] + CRAWL_DY, wrist[2])))
        m.bone(f"{side}Arm", "body", sh, tip=el)
        m.bone(f"{side}Forearm", f"{side}Arm", el, tip=ha)
        m.bone(f"{side}Hand", f"{side}Forearm", ha, rest=(-CRAWL_PITCH, 0, 0), tip=[ha[0], ha[1] - 3, ha[2]])
    # ---------------- meio tronco: peito largo, buraco, barriga arrancada
    chest(m, "body", 4.6, 9.2, 15.4, -3.8, 2.4, 12.0, 2.5, 2.2, 2.8, lambda s: C(s, moss=.16), ST(3), 210)
    box(m, "body", "cu_gola_r", 2.4, 4.4, 14.8, 16.8, -3.4, .8, C(218, moss=.35))
    box(m, "body", "cu_gola_l", -4.4, -2.4, 14.8, 16.8, -3.4, .8, C(219, moss=.2))
    box(m, "body", "cu_dorso", -3.8, 3.8, 10.0, 15.8, 2.2, 3.9, C(220, moss=.3, grid=True))
    box(m, "body", "dorso_pedra", -2.8, 2.8, 15.2, 16.6, -.6, 3.0, ST(221))
    box(m, "body", "ventre", -3.3, 3.3, 8.3, 9.4, -2.8, 1.9, ST(222, crack=5))
    box(m, "body", "ventre_quebra_r", 1.0, 3.6, 7.2, 8.6, -2.4, .4, ST(223, base="3a332d"), rot=[0, 0, -16])
    box(m, "body", "ventre_quebra_l", -3.4, -1.2, 6.9, 8.5, -1.6, 1.4, ST(224, base="3a332d"), rot=[0, 0, 12])
    box(m, "body", "espinha", -.9, .9, 6.4, 8.6, .2, 1.8, ST(225, base="2c2723", crack=5))
    box(m, "body", "ventre_vazio", -2.4, 2.4, 8.0, 8.5, -2.3, 1.4, void(226, .25, 1))
    # ---------------- cabeça baixa, à frente
    visor(m, 2.3, 15.2, 20.0, -5.0, -.6, lambda s: C(230 + s, crack=1, moss=.1, rust=.3), 230)
    box(m, "head", "cu_cimo", -1.8, 1.8, 20.0, 20.8, -4.4, -1.2, C(239, moss=.35))
    box(m, "head", "pescoco", -1.3, 1.3, 14.2, 15.6, -2.4, .4, ST(240))
    # ---------------- braços enormes (a locomoção dele)
    for side, s, t in (("right", 1, "r"), ("left", -1, "l")):
        sh, el, ha = (m.bones[side + n]["pivot"] for n in ("Arm", "Forearm", "Hand"))
        cx = sh[0] + .5 * s
        box(m, side + "Arm", f"cu_ombro_{t}", cx - 2.4, cx + 2.4, sh[1] - 2.6, sh[1] + 2.4, sh[2] - 2.6, sh[2] + 2.6,
            ST(250 + s, base="62574a", crack=2, moss=.12), rot=[0, 0, -12 * s])
        box(m, side + "Arm", f"ombro_pedra_{t}", cx - 1.7, cx + 2.2, sh[1] + 1.8, sh[1] + 3.6, sh[2] - 1.8, sh[2] + 1.8,
            ST(253 + s, base="5c5246", crack=2), rot=[0, 0, -18 * s])
        box(m, side + "Arm", f"cu_ombro_friso_{t}", cx - 2.7, cx + 2.7, sh[1] - 2.8, sh[1] - 1.4, sh[2] - 2.9,
            sh[2] + 2.9, C(281 + s), rot=[0, 0, -12 * s], pivot=[cx, sh[1], sh[2]])
        m.seg(side + "Arm", f"braco_{t}", sh, el, 3.1, 3.3, ST(256 + s, base="564d43", crack=3), .7)
        p = lambda k: [u + (v - u) * k for u, v in zip(el, ha)]
        m.cbox(side + "Forearm", f"cotovelo_{t}", tuple(el), (3.4, 2.8, 3.6), ST(259 + s, base="302b27"))
        m.seg(side + "Forearm", f"cu_bracal_{t}", p(.5), p(.95), 4.8, 5.0, C(262 + s, moss=.1, crack=2), .2)
        m.seg(side + "Forearm", f"bracal_pedra_{t}", p(.12), p(.55), 4.5, 4.7, ST(284 + s, base="5a5045", crack=2), .2)
        m.seg(side + "Forearm", f"cu_bracal_anel_{t}", p(.68), p(.82), 5.5, 5.7, C(265 + s, base="6b8a66", rust=.2), .1)
        x, y, z = ha
        m.cbox(side + "Hand", f"cu_punho_{t}", (x, y - 1.2, z - .3), (4.4, 2.8, 4.2), C(268 + s, moss=.1))
        for i, dx in enumerate((-1.55, 0, 1.55)):
            m.cbox(side + "Hand", f"cu_dedo{i}_{t}", (x + dx, y - 2.1, z - 2.9), (1.35, 1.9, 2.0), C(271 + i + s))
            m.cbox(side + "Hand", f"garra{i}_{t}", (x + dx, y - 2.75, z - 4.2), (1.0, .9, 1.3), ST(275 + i + s, base="37312c"))
        m.cbox(side + "Hand", f"polegar_{t}", (x - 2.6 * s, y - 2.0, z - 1.0), (1.4, 2.2, 2.4), ST(279 + s, base="4a3f36"))
    # ---------------- cabos arrancados: pendem e se arrastam para trás
    for i, (x, y0, z0, mx_, my, mz, ex, ez, w, col) in enumerate((
            (-2.6, 8.0, -1.8, -2.9, 3.6, -1.4, -3.8, .6, .8, "3a3a3c"),
            (-.8, 7.6, -.8, -1.0, 3.4, .4, -1.6, 3.8, .9, "6b3d2c"),
            (.9, 7.8, -1.6, 1.3, 3.8, -1.2, 1.6, 1.0, .7, "55565a"),
            (2.6, 7.6, .2, 3.0, 3.2, 1.6, 3.6, 4.8, .8, "3a3a3c"),
            (.2, 7.0, 1.6, .2, 2.0, 4.4, .8, 8.6, .9, "4a3428"),
            (-2.2, 7.4, 1.6, -2.8, 2.6, 4.0, -4.0, 7.2, .8, "55565a"),
            (1.8, 9.2, 2.0, 2.4, 3.0, 5.2, 2.6, 8.0, .6, "6b3d2c"))):
        dangle(m, f"cab{i}", "body", [unpitch((x, y0 + CRAWL_DY, z0 + .4)), unpitch((mx_, my + CRAWL_DY, mz)),
                                    unpitch((ex, .5 + CRAWL_DY, ez))], w,
               300 + i * 3, col)
    hx, hy, hz = m.bones["rightHand"]["pivot"]
    dangle(m, "cabH", "rightHand", [(hx + .4, hy - .4, hz - 1.0), (hx + 2.6, hy - 2.2, hz - 1.6),
                                     (hx + 4.6, hy - 2.7, hz - 3.0)], .7, 330, "6b3d2c")
    # ---------------- musgo
    moss(m, "mo1", "body", 2.6, 4.5, 15.7, 7.4, -4.1, 41)
    moss(m, "mo2", "body", -4.3, -2.8, 15.7, 5.0, -4.1, 42)
    moss(m, "mo3", "body", -3.6, 3.6, 16.0, 6.0, 4.15, 43, .7)
    moss(m, "mo4", "body", -3.3, 3.3, 9.8, 4.4, -3.05, 44, .6)
    bx = m.bones["rightArm"]["pivot"]
    moss(m, "mo5", "rightArm", bx[0] - .9, bx[0] + 2.9, bx[1] + 1.2, 5.2, bx[2] - 2.95, 45, .8)
    bx = m.bones["leftArm"]["pivot"]
    moss(m, "mo6", "leftArm", bx[0] - 2.9, bx[0] + .9, bx[1] + 1.2, 4.0, bx[2] - 2.95, 46, .8)

    for n, b in m.bones.items():
        if n != "root":
            b["pivot"][1] -= CRAWL_DY
            if b["tip"]:
                b["tip"] = [b["tip"][0], b["tip"][1] - CRAWL_DY, b["tip"][2]]
    for c in m.cubes:
        for key in ("frm", "to", "pivot"):
            if c[key]:
                c[key] = [c[key][0], round(c[key][1] - CRAWL_DY, 3), c[key][2]]

    base = dict(body=(0, 0, 0), bp=(0, 0, 0), head=(0, 0, 0), handR=wrist, handL=(-wrist[0], wrist[1], wrist[2]),
                poleR=(1, .1, .6), poleL=(-1, .1, .6), wrR=0.0, wrL=0.0, rootz=0.0, fall=0.0)

    def fn(p, prev):
        pose = {"body": {"r": list(p["body"]), "p": list(p["bp"])}, "head": {"r": list(p["head"])},
                "root": {"p": [0, 0, p["rootz"]]}}
        for side, t in (("right", "R"), ("left", "L")):
            h = list(p["hand" + t])
            ik(m, pose, side, [h[0], h[1], h[2] + p["rootz"]], p["pole" + t], prev)
            orient(m, pose, side + "Hand", euler((p["wr" + t], 0, 0)), prev)
        # mãos nunca abaixo do chão
        for side, t in (("right", "R"), ("left", "L")):
            h = list(p["hand" + t])
            for _ in range(3):
                low = cubes_min(m, pose, lambda c: c["bone"] == side + "Hand" and not c["name"].startswith("cabo"))
                if low >= -.02:
                    break
                h[1] -= low
                ik(m, pose, side, [h[0], h[1], h[2] + p["rootz"]], p["pole" + t], prev)
                orient(m, pose, side + "Hand", euler((p["wr" + t], 0, 0)), prev)
        k = p["fall"]
        if k:
            end = {b: dict(v) for b, v in pose.items()}
            lay(m, end, "body", (-84, 8, -7), (0, 1.0), prev, ("mo1", "mo2", "mo3", "mo4"))
            lay(m, end, "head", (6, -38, -80), (6.0, -12.5), prev)
            for side, s in (("right", 1), ("left", -1)):
                lay(m, end, side + "Arm", (-70, 0, 78 * s), (8.4 * s, -5.0), prev, ("mo5",) if s > 0 else ("mo6",))
                lay(m, end, side + "Forearm", (-84, 0, 20 * s), (13.5 * s, -5.0), prev)
                lay(m, end, side + "Hand", (0, 24 * s, 0), (15.0 * s, -10.5), prev)
            for b, v in end.items():
                for ch in ("r", "p"):
                    a = pose.get(b, {}).get(ch, (0, 0, 0))
                    pose.setdefault(b, {})[ch] = list(lerp(a, v.get(ch, (0, 0, 0)), k))
            unsink(m, pose)
        return pose

    def idle(a, i):
        s = math.sin(a)
        jolt = 1 if i == 8 else 0
        return dict(body=(2.5 * s, 2 * math.sin(a - 1), 1.5 * math.sin(a)), bp=(0, .35 * s, 0),
                    head=(2 * math.sin(a - .8), 14 * math.sin(a) + 14 * jolt, 8 * jolt),
                    handL=(-8.7, 3.2 + 2.0 * jolt, -4.6 - .8 * jolt), wrL=-14.0 * jolt)

    def move(a, i):
        u = (i % 8) / 8

        def hand(ph, s):
            x = 8.7 * s
            if ph < .5:  # no ar: vai para a frente
                k = ph * 2
                return (x + .5 * s * math.sin(math.pi * k), 3.2 + 3.2 * math.sin(math.pi * k), -1.0 - 8.0 * k)
            k = (ph - .5) * 2  # plantada: puxa o corpo
            return (x, 3.2, -9.0 + 8.0 * k)
        pr, pl = u, (u + .5) % 1
        s, c = math.sin(a), math.cos(a)
        jolt = 1 if i in (4, 0) else 0
        return dict(handR=hand(pr, 1), handL=hand(pl, -1), wrR=-24 * math.sin(2 * math.pi * pr) if pr < .5 else 0.0,
                    wrL=-24 * math.sin(2 * math.pi * pl) if pl < .5 else 0.0,
                    body=(-5 - 5 * jolt, 10 * c, -5 * s), bp=(0, -1.1 * jolt + .4 * abs(s), -.8 * abs(s)),
                    head=(4 + 8 * jolt, -8 * c, 4 * s))

    base.update(idle(0, 0))
    rear = K(base, 0, body=(30, -6, 0), bp=(0, 1.2, 2.6), head=(-20, 6, 0), handR=(9.8, 24.0, -4.0),
             handL=(-9.8, 20.0, -7.0), poleR=(1, -.2, .2), poleL=(-1, -.2, .2), wrR=-35.0, wrL=-30.0, rootz=1.0)[1]
    pounce = K(base, 0, body=(-24, 4, 0), bp=(0, -1.4, -3.0), head=(30, 0, 0), handR=(6.0, 3.0, -13.0),
               handL=(-7.2, 3.0, -12.0), poleR=(1, .4, .5), poleL=(-1, .4, .5), rootz=-2.5)[1]
    flinch = dict(body=(20, 8, -7), bp=(0, .2, 1.4), head=(18, -18, 12), handR=(9.8, 6.5, -2.0), wrR=-20.0,
                  handL=(-9.0, 3.2, -3.6), rootz=1.0)
    sag = dict(body=(-20, 4, -5), bp=(0, -2.6, -.6), head=(-10, -14, 14), handR=(10.8, 3.2, -5.6),
               handL=(-11.0, 3.2, -4.0))
    base.update(idle(0, 0))
    clips = {
        "idle": (3.2, "loop", cycle(base, 3.2, 12, idle, "snap")),
        "move": (1.2, "loop", cycle(base, 1.2, 8, move)),
        "windup": (.6, "once", [K(base, 0), K(base, .12, "out", body=(-10, 0, 0), bp=(0, -1.0, 0), head=(8, 0, 0)),
                                (.36, rear, ""),
                                (.46, {**rear, "body": (34, -8, 0), "handR": (10.0, 25.0, -3.2), "wrR": -44.0}, "out"),
                                (.6, rear, "")]),
        "attack": (.3, "once", [(0, rear, ""),
                                (.1, {**rear, "body": (4, 0, 0), "bp": (0, .5, -.8), "handR": (6.5, 13.0, -13.0),
                                      "handL": (-7.0, 12.0, -12.0), "wrR": -10.0, "wrL": -10.0, "rootz": -1.0}, "in"),
                                (.17, pounce, "lin"),
                                (.22, {**pounce, "bp": (0, -2.0, -3.3), "head": (38, 0, 0)}, "out"),
                                (.3, pounce, "")]),
        "recovery": (.8, "once", [(0, pounce, ""), (.22, {**pounce, "body": (-22, -3, 3), "head": (16, -10, 0)}, ""),
                                  K(base, .46, "", body=(-10, 6, -3), bp=(0, -.6, -1.4), handR=(8.8, 6.2, -9.0),
                                    handL=(-8.0, 3.0, -10.0), rootz=-1.2),
                                  K(base, .66, "snap", handL=(-8.7, 5.4, -7.0)), K(base, .8)]),
        "hit": (.3, "once", [K(base, 0), K(base, .06, "out", **flinch), K(base, .13, "lin", **flinch), K(base, .3)]),
        "death": (1.2, "hold", [K(base, 0), K(base, .16, "out", **flinch), K(base, .46, "", **sag),
                                K(base, .82, "in", fall=1.0, **sag), K(base, .92, "out", fall=.95, **sag),
                                K(base, 1.02, "in", fall=1.0, **sag), K(base, 1.2, fall=1.0, **sag)]),
    }
    build_clips(m, fn, clips)
    d.sobre_parado(m)
    write(m)
    return m


BUILDERS = {"oco_sentinela": sentinela, "oco_colosso": colosso, "oco_rastejante": rastejante}

if __name__ == "__main__":
    for name in (sys.argv[1:] or BUILDERS):
        BUILDERS[name]()
