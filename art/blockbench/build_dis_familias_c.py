#!/usr/bin/env python3
"""Procissão (neve): andarilho, lanterneiro, carregador e guia.

Alvo: docs/concept/familias/escolhido_neve_*.png (manda) e as vistas para lado e costas.
Frente = -Z, direita do personagem = +X, 16 px = 1 bloco, atlas 256 pintado por regiões.
Os ossos são modelados em pé; a postura de descanso vira a rotação dos grupos, e cada clipe guarda só a
diferença para ela (idle e move somam por cima das ações no jogo).
Peças soltas (machados, cajados, turíbulo, porta, sino) são ossos filhos de `root`, postos no mundo quadro a quadro.
Só a matemática e a classe Model vêm de build_dis_desbotados.py. Determinístico.
Rodar: /usr/bin/python3 art/blockbench/build_dis_familias_c.py [id ...]
"""
import json
import math
import sys
import uuid

sys.dont_write_bytecode = True

from PIL import Image  # noqa: E402

import build_dis_desbotados as B  # noqa: E402

HERE = B.HERE
SIZE = 256
FACES = B.FACES
hexc, mv, mt, mmul, euler, to_euler, unit, frame, I3 = (
    B.hexc, B.mv, B.mt, B.mmul, B.euler, B.to_euler, B.unit, B.frame, B.I3)


def add(a, b):
    return [x + y for x, y in zip(a, b)]


def sub(a, b):
    return [x - y for x, y in zip(a, b)]


def mul(a, k):
    return [x * k for x in a]


def lerp(a, b, k):
    return [x + (y - x) * k for x, y in zip(a, b)]


# ================================================================ paleta (a família inteira)
WOOL = ("0f2830", "1b414b", "285661", "3d727a")       # emenda, sombra, meio, luz
BONE = ("837e68", "bbb59a", "e0dabd", "f5f1dc")
SKIN = ("566675", "81939f", "a6b7c2", "ccd9df")
ICE = ("4f88a8", "86bbd4", "bfe3f1", "f2fcff")
RED = ("3f1514", "64211f", "87302b", "a5433a")
WOOD = ("2c1e12", "4a341f", "68492c", "89653f")
IRON = ("1c242c", "34414b", "50606b", "73838d")
FUR = ("35434c", "536671", "728794", "9aafba")        # lã cinza do carregador
GLOW = ("2f9fd0", "63d4f5", "b5f2ff", "ffffff")
# sequência fixa de dobras (índice do tom: 1 sombra, 2 meio, 3 luz), uma coluna por pixel
FOLDS = "2223221112222332211222123322111222"


def tones(pal):
    return [hexc(h) for h in pal]


def cloth(pal=WOOL, ofs=0, hem=None, frost=None, fold=True, trim=None):
    """pano: dobras verticais em colunas fixas, emenda de 1 px, barra rasgada (hem) e gelo escorrendo (frost).

    hem/frost: listas de comprimentos por coluna de 1 px; trim: paleta de uma faixa de 2 px junto da barra."""
    c = tones(pal)
    ice = tones(ICE)

    def p(f, u, v, W, H):
        if f == "down":
            return None if hem else c[0]
        cut = 0
        if hem and f != "up":
            cut = min(hem[(u + ofs + FACES.index(f) * 5) % len(hem)], max(0, H - 3))
            if v >= H - cut:
                return None
        if frost:
            if f == "up":
                return ice[2] if 0 < u < W - 1 and 0 < v < H - 1 else ice[1]
            d = min(frost[(u + ofs + FACES.index(f) * 7) % len(frost)], H)
            if v < d:
                if v == d - 1 and d > 1:
                    return ice[0]
                return ice[3] if v == 0 else ice[2] if v < d * .6 else ice[1]
        if f == "up":
            return c[3] if 0 < u < W - 1 else c[2]
        k = int(FOLDS[(u + ofs * 3 + FACES.index(f) * 11) % len(FOLDS)]) if fold else 2
        col = c[k]
        if trim and H - cut - 4 <= v < H - cut - 1:
            t = tones(trim)
            col = t[0] if v == H - cut - 4 else t[2 if k > 1 else 1]
        if W > 3 and u in (0, W - 1):
            col = c[max(0, k - 1)]
        if H > 3 and v == H - cut - 1:
            col = c[0]
        elif H > 5 and v == 0 and not frost:
            col = c[min(3, k + 1)]
        return col
    return p


def flat(pal, level=2, seam=True, frost=None, ofs=0):
    """chapa com 1 px de emenda embaixo e nas laterais, topo claro (pele, couro, ferro, pedra)."""
    c = tones(pal)
    ice = tones(ICE)

    def p(f, u, v, W, H):
        if f == "up":
            if frost:
                return ice[2] if 0 < u < W - 1 and 0 < v < H - 1 else ice[1]
            return c[min(3, level + 1)]
        if f == "down":
            return c[max(0, level - 2)]
        if frost:
            d = min(frost[(u + ofs + FACES.index(f) * 7) % len(frost)], H)
            if v < d:
                return ice[0] if (v == d - 1 and d > 1) else ice[3] if v == 0 else ice[2]
        k = level
        if f in ("east", "west"):
            k = max(1, level - (1 if u < W / 3 else 0))
        if seam and H > 2 and v == H - 1:
            k = level - 2
        elif seam and W > 3 and u in (0, W - 1):
            k = level - 1
        elif H > 3 and v == 0:
            k = level + 1
        return c[max(0, min(3, k))]
    return p


def ice(seed=0, deep=False):
    """gelo maciço: facetas diagonais largas, aresta escura de 1 px e um reflexo branco."""
    c = tones(ICE)

    def p(f, u, v, W, H):
        if f == "up":
            return c[3] if 0 < u < W - 1 and 0 < v < H - 1 else c[2]
        if f == "down":
            return c[0]
        if W > 2 and (u == W - 1 or (H > 2 and v == H - 1)):
            return c[0]
        k = ((u + v + seed * 2) // 3) % 3
        col = c[(1, 2, 1)[k]] if not deep else c[(0, 1, 2)[k]]
        if u == min(1, W - 1) and v < max(1, H // 2):
            col = c[3]
        return col
    return p


def icicle_mat(f, u, v, W, H):
    c = tones(ICE)
    if f == "up":
        return c[2]
    if f == "down":
        return c[0]
    if v >= H - 1:
        return c[3]
    return c[2] if u == 0 else c[1] if v > H * .4 else c[2]


def edged(base):
    """fio de 1 px que brilha na borda da frente da lâmina (lê à noite)."""
    def p(f, u, v, W, H):
        if (f == "east" and u == W - 1) or (f == "west" and u == 0) or f == "north":
            if 0 < v < H - 1:
                return (hexc(GLOW[1]), True)
        return base(f, u, v, W, H)
    return p


def ice_cap(base):
    """capa de neve dura no alto (face de cima inteira em gelo claro com borda)."""
    c = tones(ICE)

    def p(f, u, v, W, H):
        if f == "up":
            if u in (0, W - 1) or v in (0, H - 1):
                return c[1]
            return c[3] if (u + v * 2) % 11 < 4 else c[2]
        return base(f, u, v, W, H)
    return p


def glow(f, u, v, W, H):
    c = tones(GLOW)
    edge = u in (0, W - 1) or v in (0, H - 1)
    return (c[1] if edge and W > 2 and H > 2 else c[2], True)


def per(default, **faces):
    return lambda f, u, v, W, H: faces.get(f, default)(f, u, v, W, H)


def face(rows, pal, base, lit=""):
    """mapa de rosto em pixels exatos ('.' = material de base)."""
    def p(f, u, v, W, H):
        row = rows[min(len(rows) - 1, v * len(rows) // H)]
        ch = row[min(len(row) - 1, u * len(row) // W)]
        if ch == ".":
            return base(f, u, v, W, H)
        col = hexc(pal[ch])
        return (col, True) if ch in lit else col
    return p


def planks(f, u, v, W, H):
    """tábuas verticais de 4 px com emenda e veio comprido; canto gelado em cima."""
    c = tones(WOOD)
    ic = tones(ICE)
    if f == "up":
        return ic[2]
    if f == "down":
        return c[0]
    d = (6, 8, 5, 3, 2, 1, 3, 2, 1, 1, 2, 3, 1, 2, 4, 3, 5, 9, 7, 4, 2, 1, 2)[u % 23]
    if v < d:
        return ic[0] if v == d - 1 else ic[3] if v == 0 else ic[2]
    g = (4, 5, 6, 4, 2, 1, 0, 0, 0, 1, 2, 3, 2, 0, 0, 0, 0, 0, 1, 3, 5, 7, 6, 3, 1)[u % 25]
    if g and v >= H - g:
        return ic[0] if v == H - g else ic[1] if v < H - 2 else ic[2]
    if u % 5 == 0:
        return c[0]
    k = (2, 1, 3, 2)[(u // 5) % 4]
    if u % 5 == 2 and 4 < (v + u * 3) % 17 < 13:
        k -= 1
    if u % 5 == 1:
        k += 1
    return c[max(0, min(3, k))]


# ================================================================ modelo
class Model(B.Model):
    def __init__(self, stem):
        super().__init__(stem)
        self.order, self.report, self.frames = [], {}, {}

    def box(self, bone, name, frm, to, paint, rot=None, pivot=None, ppu=2):
        super().box(bone, name, frm, to, paint, rot, pivot)
        self.cubes[-1]["ppu"] = ppu

    def cbox(self, bone, name, c, s, paint, rot=None, pivot=None, ppu=2):
        self.box(bone, name, [a - b / 2 for a, b in zip(c, s)], [a + b / 2 for a, b in zip(c, s)], paint,
                 rot, pivot, ppu)

    def icicle(self, bone, name, x, y, z, ln, w=1.0, lean=(0, 0)):
        """pingente em dois degraus a partir de (x, y, z) para baixo."""
        h = max(1.0, ln * .62)
        piv = [x, y, z]
        rot = [lean[0], 0, lean[1]] if lean != (0, 0) else None
        self.box(bone, name + "a", (x - w / 2, y - h, z - w / 2), (x + w / 2, y, z + w / 2), icicle_mat, rot, piv)
        if ln - h >= .5:
            self.box(bone, name + "b", (x - w / 4, y - ln, z - w / 4), (x + w / 4, y - h, z + w / 4),
                     icicle_mat, rot, piv)


def face_px(c, f):
    dx, dy, dz = c.get("dim") or [c["to"][i] - c["frm"][i] for i in range(3)]
    w, h = {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy),
            "up": (dx, dz), "down": (dx, dz)}[f]
    k = c.get("ppu", 2)
    return max(1, round(w * k)), max(1, round(h * k))


def pack(m):
    """skyline: maiores primeiro, 1 px de folga."""
    rects = sorted(((face_px(c, f), i, f) for i, c in enumerate(m.cubes) for f in FACES),
                   key=lambda r: (-r[0][1], -r[0][0], r[1], r[2]))
    sky, out = [0] * SIZE, {}
    for (w, h), i, f in rects:
        best = None
        for x in range(0, SIZE - w + 1):
            y = max(sky[x:x + w])
            if y + h <= SIZE and (best is None or y < best[0]):
                best = (y, x)
        assert best, f"{m.stem}: atlas cheio em {m.cubes[i]['name']}"
        y, x = best
        out[(i, f)] = (x, y, w, h)
        for k in range(x, min(SIZE, x + w + 1)):
            sky[k] = y + h + 1
    return out, max(sky)


def paint(m):
    rects, used = pack(m)
    color, gl = (Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0)) for _ in range(2))
    mer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 220, 255))
    for i, c in enumerate(m.cubes):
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
                        gl.putpixel((x + u, y + v), tuple(col) + (255,))
                    color.putpixel((x + u, y + v), tuple(col) + (255,))
                    mer.putpixel((x + u, y + v), (0, 255 if lit else 0, 205, 255))
    return rects, used, color, gl, mer


# ================================================================ esqueleto e pose
class Rig:
    """humanoide de braços e pernas em dois ossos; `d` traz as medidas."""

    def __init__(self, m, d):
        self.m, self.d, self.off0 = m, d, (0, 0, 0)
        m.bone("root", None, (0, 0, 0))
        m.bone("body", "root", (0, d["waist"], 0))
        m.bone("head", "body", d["neck"])
        for s, side in ((1, "right"), (-1, "left")):
            sx, sy, sz = d["shoulder"]
            sh = (sx * s, sy, sz)
            el = (sx * s, sy - d["upper"], sz)
            ha = (sx * s, sy - d["upper"] - d["fore"], sz)
            m.bone(f"{side}Arm", "body", sh, tip=el)
            m.bone(f"{side}Forearm", f"{side}Arm", el, tip=ha)
            hip = (d["hipx"] * s, d["hip"], 0)
            kn = (d["hipx"] * s, d["hip"] - d["thigh"], 0)
            an = (d["hipx"] * s, d["hip"] - d["thigh"] - d["shin"], 0)
            m.bone(f"{side}Leg", "root", hip, tip=kn)
            m.bone(f"{side}Shin", f"{side}Leg", kn, tip=an)
            m.bone(f"{side}Foot", f"{side}Shin", an)

    def local(self, pose, bone, M, prev):
        """grava em pose[bone]['r'] o giro que dá a orientação M no mundo."""
        b = self.m.bones[bone]
        Mp, _ = self.m.world(pose)[b["parent"]]
        e = to_euler(mmul(mt(Mp), M), prev.get(bone, b["rest"]))
        pose.setdefault(bone, {})["r"] = [v - s for v, s in zip(e, b["rest"])]
        prev[bone] = e

    def place(self, pose, bone, M, W, prev):
        """osso solto (filho de root): pivô em W e orientação M, no mundo."""
        b = self.m.bones[bone]
        Mr, tr = self.m.world(pose)["root"]
        pose.setdefault(bone, {})["p"] = sub(mv(mt(Mr), sub(W, tr)), b["pivot"])
        self.local(pose, bone, M, prev)

    def limb(self, pose, up, low, root_pt, target, l1, l2, pole, hinge, prev):
        d = sub(target, root_pt)
        ln = math.sqrt(sum(v * v for v in d))
        n = min(max(ln, abs(l1 - l2) + .2), l1 + l2 - .03)
        u = unit(d)
        a = (l1 * l1 - l2 * l2 + n * n) / (2 * n)
        h = math.sqrt(max(0, l1 * l1 - a * a))
        dot = sum(p * q for p, q in zip(pole, u))
        q = unit([p - dot * v for p, v in zip(pole, u)])
        el = [s + v * a + w * h for s, v, w in zip(root_pt, u, q)]
        end = [s + v * n for s, v in zip(root_pt, u)]
        # torção pelo eixo da dobradiça: os dois ossos ficam no plano (ombro, cotovelo, mão), sem virar de repente
        h_axis = unit([u[1] * q[2] - u[2] * q[1], u[2] * q[0] - u[0] * q[2], u[0] * q[1] - u[1] * q[0]])
        rest = frame((0, -1, 0), (hinge, 0, 0))
        for bone, direction in ((up, sub(el, root_pt)), (low, sub(end, el))):
            self.local(pose, bone, mmul(frame(direction, h_axis), mt(rest)), prev)
        return end, unit(sub(end, el)), ln - n


def M_axis(axis, edge):
    """orientação de uma peça modelada com o eixo em +Y e o fio para -Z."""
    return mmul(frame(axis, edge), mt(frame((0, 1, 0), (0, 0, -1))))


def solve(rig, P, prev, extra):
    """parâmetros -> pose {osso: {r,p}}. extra(rig, pose, P, ctx, prev) coloca as peças soltas."""
    m, d = rig.m, rig.d
    pose, ctx = {}, {}
    off = P["off"]
    if any(abs(P[k]) > 1e-9 for k in ("fall", "froll")):
        R = euler((P["fall"], 0, P["froll"]))
        piv = [0, 0, P["fpivot"]]
        root_e = to_euler(R, prev.get("root", (0, 0, 0)))
        prev["root"] = root_e
        pose["root"] = {"r": root_e, "p": sub(piv, mv(R, piv))}
        pose["root"]["p"] = add(pose["root"]["p"], [0, P["rise"], 0])
    else:
        pose["root"] = {"r": [0, 0, 0], "p": [0, P["rise"], 0]}
    for b in ("body", "rightLeg", "leftLeg"):
        pose[b] = {"p": sub(off, rig.off0)}
    Mr, tr = m.world(pose)["root"]
    Mbody = mmul(Mr, euler((-P["lean"], P["twist"], P["roll"])))
    rig.local(pose, "body", Mbody, prev)
    hp, hy, hr = P["head"]
    rig.local(pose, "head", mmul(Mr, euler((-hp, hy, hr))), prev)
    ctx["Mbody"] = m.world(pose)["body"][0]
    # pernas: tornozelo preso no mundo
    for s, side, key in ((1, "right", "fr"), (-1, "left", "fl")):
        hip = m.point(pose, f"{side}Leg", m.bones[f"{side}Leg"]["pivot"])
        ankle = [d["hipx"] * s + d["spread"] * s + P[key][0], d["ankle"] + P[key][1], P[key][2]]
        ankle = add(mv(Mr, ankle), tr)
        pole = mv(Mr, (.12 * s, 0, -1))
        _, _, short = rig.limb(pose, f"{side}Leg", f"{side}Shin", hip, ankle, d["thigh"], d["shin"], pole, 1, prev)
        ctx[f"short_{side}"] = short
        rig.local(pose, f"{side}Foot", mmul(Mr, euler((P[key + "p"], -7 * s, 0))), prev)
        thigh = m.world(pose)[f"{side}Leg"][0]
        dirv = mv(thigh, (0, -1, 0))
        ctx[f"thigh_{side}"] = math.degrees(math.atan2(-dirv[2], -dirv[1])) if dirv[1] < 0 else 0
    extra(rig, pose, P, ctx, prev, "pre")
    for s, side, hk, ek in ((1, "right", "hr", "er"), (-1, "left", "hl", "el")):
        sh = m.point(pose, f"{side}Arm", m.bones[f"{side}Arm"]["pivot"])
        tgt = add(sh, mv(Mr, P[hk]))
        if side in ctx:
            tgt = lerp(tgt, ctx[side][0], ctx[side][1])
        pole = unit(mv(Mr, P[ek]))
        end, axis, short = rig.limb(pose, f"{side}Arm", f"{side}Forearm", sh, tgt, d["upper"], d["fore"], pole, -1, prev)
        ctx[f"hand_{side}"] = end
        ctx[f"farm_{side}"] = axis
    extra(rig, pose, P, ctx, prev, "post")
    return pose, ctx


# ---------------------------------------------------------------- clipes
EASE = {"lin": lambda k: k, "in": lambda k: k * k, "out": lambda k: 1 - (1 - k) ** 2,
        "io": lambda k: k * k * (3 - 2 * k), "snap": lambda k: k * k * k}


def keyed(P0, keys, t):
    """keys: [(t, {sobrescritos}, ease)]; o que não é citado vale P0."""
    full = [(kt, {**P0, **o}, e) for kt, o, e in keys]
    if t <= full[0][0]:
        return full[0][1]
    for (t0, a, _), (t1, b, e) in zip(full, full[1:]):
        if t <= t1:
            k = EASE[e]((t - t0) / (t1 - t0))
            return {n: (lerp(a[n], b[n], k) if isinstance(a[n], (list, tuple)) else a[n] + (b[n] - a[n]) * k)
                    for n in a}
    return full[-1][1]


def times(length, extra=(), step=.04):
    n = max(1, round(length / step))
    ts = {round(length * i / n, 2) for i in range(n + 1)}
    for t in extra:
        ts.add(round(t, 2))
    return sorted(ts)


def stance(rig, P0, extra, weapons):
    """postura de descanso -> rotação dos grupos; peças soltas são transladadas para onde ficam nela."""
    m = rig.m
    pose, ctx = solve(rig, P0, {}, extra)
    free = set(weapons)
    frees = {}
    for n in free:
        b = m.bones[n]
        W = add(b["pivot"], pose[n]["p"])
        frees[n] = (W, pose[n]["r"])
    for n, b in m.bones.items():
        if n != "root" and n in pose and "r" in pose[n]:
            b["rest"] = [round(a + c, 3) for a, c in zip(b["rest"], pose[n]["r"])]
    for n, (W, _) in frees.items():
        b = m.bones[n]
        delta = sub(W, b["pivot"])
        delta = [round(v, 3) for v in delta]
        for c in m.cubes:
            if c["bone"] == n:
                c["frm"], c["to"] = add(c["frm"], delta), add(c["to"], delta)
                if c["pivot"]:
                    c["pivot"] = add(c["pivot"], delta)
        b["pivot"] = add(b["pivot"], delta)
    settle(rig, P0["off"])


ENDS_ON_GUARD = ("recovery", "special_recovery", "guard_out", "hit")


def close_on(m, frames, target):
    """o clipe termina nos números de `target` (vazio = descanso): onde a curva deu a volta pelo outro Euler (ou 360 graus),
    troca de forma numa chave só (pre/post), sem interpolar. Devolve {osso: (t, valor depois)}."""
    out = {}
    for bone in m.bones:
        rest = m.bones[bone]["rest"]
        vals = [(t, ps.get(bone, {}).get("r", (0, 0, 0))) for t, ps in frames]
        ref, new = target.get(bone, {}).get("r", (0, 0, 0)), {}
        for t, v in reversed(vals):
            a = [x + y for x, y in zip(v, rest)]
            opts = []
            for cand in (a, [a[0] + 180, 180 - a[1], a[2] + 180]):
                e = [c - r for c, r in zip(cand, rest)]
                opts.append([x + 360 * round((y - x) / 360) for x, y in zip(e, ref)])
            ref = new[t] = min(opts, key=lambda c: sum(abs(x - y) for x, y in zip(c, ref)))
        if max(abs(x - y) for x, y in zip(new[vals[-1][0]], vals[-1][1])) < 1:
            continue
        cut = next(t for t, _ in vals if t >= .12)
        for t, ps in frames:
            if t > cut:
                ps.setdefault(bone, {})["r"] = new[t]
        out[bone] = (cut, [round(x, 2) for x in new[cut]])
    return out


def settle(rig, off):
    """desce bacia e pernas (com tudo que penduram) para a altura da postura de descanso."""
    if not any(off):
        return
    m, moved = rig.m, {"body", "rightLeg", "leftLeg"}
    for n, b in m.bones.items():  # pais vêm antes dos filhos
        if n in moved or b["parent"] in moved:
            moved.add(n)
            b["pivot"] = add(b["pivot"], off)
    for c in m.cubes:
        if c["bone"] in moved:
            c["frm"], c["to"] = add(c["frm"], off), add(c["to"], off)
            if c["pivot"]:
                c["pivot"] = add(c["pivot"], off)
    rig.off0 = tuple(off)


def bake(rig, P0, extra, name, length, fn, prev0, extra_t=(), ground=False, loop="once"):
    m = rig.m
    prev = dict(prev0)
    frames, worst, low_all, slide = [], 0, 99, 0
    for t in times(length, extra_t, .02 if name == "move" else .04):
        P = fn(t)
        pose, ctx = solve(rig, P, prev, extra)
        low = m.min_y(pose, ("sombra",))
        if ground and low < -.05:
            P = {**P, "rise": P["rise"] - low}
            pose, ctx = solve(rig, P, prev, extra)
            low = m.min_y(pose, ("sombra",))
        low_all = min(low_all, low)
        worst = max(worst, ctx["short_right"], ctx["short_left"])
        frames.append((t, pose))
    switch = {}
    if name in ENDS_ON_GUARD:
        switch = close_on(m, frames, {})
    elif name == "swipe_attack":  # também emenda no recovery, que parte do fim do attack
        switch = close_on(m, frames, m.frames["attack"][-1][1])
    tracks = {}
    for bone in m.bones:
        for ch in ("r", "p"):
            vals = [(t, [round(v, 2) for v in ps.get(bone, {}).get(ch, (0, 0, 0))]) for t, ps in frames]
            if all(max(abs(x) for x in v) < .015 for _, v in vals) and not (ch == "r" and bone in switch):
                continue
            if ch == "r" and bone in switch:
                vals = [(t, v, switch[bone][1]) if t == switch[bone][0] else (t, v) for t, v in vals]
            tracks.setdefault(bone, {})[ch] = vals
    m.clips[name] = (length, loop, tracks)
    m.order.append(name)
    m.report[name] = dict(low=round(low_all, 2), perna_curta=round(worst, 2))
    m.frames[name] = frames
    return prev


def write(m):
    stem = m.stem
    uid = lambda *a: str(uuid.uuid5(uuid.NAMESPACE_URL, "/".join((stem,) + a)))
    rects, used, color, gl, mer = paint(m)
    elements, names = [], set()
    for i, c in enumerate(m.cubes):
        assert c["name"] not in names, c["name"]
        names.add(c["name"])
        faces = {}
        for f in FACES:
            x, y, w, h = rects[(i, f)]
            faces[f] = {"uv": [x, y, x + w, y + h], "texture": 0}
        e = {"uuid": uid("cube", c["name"]), "name": c["name"], "type": "cube", "color": 0,
             "from": [round(v, 3) for v in c["frm"]], "to": [round(v, 3) for v in c["to"]],
             "origin": [round(v, 3) for v in (c["pivot"] or m.bones[c["bone"]]["pivot"])],
             "box_uv": False, "faces": faces}
        if c["rot"]:
            e["rotation"] = c["rot"]
        elements.append(e)
    groups = [{"uuid": uid("bone", n), "name": n, "origin": [round(v, 3) for v in b["pivot"]],
               "rotation": [round(v, 3) for v in b["rest"]], "color": 0, "export": True, "visibility": True,
               "isOpen": False} for n, b in m.bones.items()]

    def node(n):
        kids = [node(k) for k, b in m.bones.items() if b["parent"] == n]
        kids += [uid("cube", c["name"]) for c in m.cubes if c["bone"] == n]
        return {"uuid": uid("bone", n), "isOpen": False, "children": kids}

    anims = []
    for name in m.order:
        length, loop, tracks = m.clips[name]
        animators = {}
        for bone, chs in tracks.items():
            kfs = []
            for ch, vals in chs.items():
                for k, (t, v, *post) in enumerate(vals):
                    kfs.append({"uuid": uid("kf", name, bone, ch, str(k)),
                                "channel": "rotation" if ch == "r" else "position", "time": t, "color": -1,
                                "interpolation": "linear",
                                "data_points": [dict(zip("xyz", (str(a) for a in q))) for q in (v, *post)]})
            animators[uid("bone", bone)] = {"name": bone, "type": "bone", "keyframes": kfs}
        anims.append({"uuid": uid("anim", name), "name": name, "loop": loop, "length": length, "snapping": 100,
                      "override": False, "selected": False, "anim_time_update": "", "blend_weight": "",
                      "start_delay": "", "loop_delay": "", "animators": animators})
    textures = []
    (HERE / "textures").mkdir(exist_ok=True)
    for k, (img, suffix) in enumerate(((color, ""), (gl, "_glow"), (mer, "_mer"))):
        img.save(HERE / "textures" / f"{stem}{suffix}.png")
        textures.append({"uuid": uid("tex", suffix), "name": stem + suffix, "id": str(k), "width": SIZE,
                         "height": SIZE, "uv_width": SIZE, "uv_height": SIZE, "source": B.data_url(img),
                         "render_mode": "emissive" if suffix == "_glow" else "default", "render_sides": "auto",
                         "visible": True, "internal": True, "saved": False, "particle": False,
                         "use_as_default": k == 0, "path": "", "relative_path": ""})
    doc = {"meta": {"format_version": "5.0", "model_format": "bedrock", "box_uv": False}, "name": stem,
           "model_identifier": f"geometry.fendas.{stem}", "visible_box": [5, 4, 1.5],
           "resolution": {"width": SIZE, "height": SIZE}, "elements": elements, "groups": groups,
           "outliner": [node("root")], "textures": textures, "animations": anims}
    (HERE / f"{stem}.bbmodel").write_text(json.dumps(doc, separators=(",", ":")))
    (HERE / f"{stem}.json").write_text(json.dumps({
        "entity": stem, "generator": "art_enemies", "geometry_identifier": f"geometry.fendas.{stem}",
        "animations": m.order,
        "textures": {"color": stem, "glow": f"{stem}_glow", "mer": f"{stem}_mer"}}, indent=2) + "\n")
    top = max(m.point({}, c["bone"], p)[1] for c in m.cubes for p in m.corners(c))
    print(stem, "cubos:", len(elements), "topo:", round(top, 1), "atlas usado:", used, "de", SIZE)
    return rects, color, gl


# ================================================================ parâmetros comuns
def base_params(**kw):
    P = dict(off=(0, 0, 0), rise=0, fall=0, froll=0, fpivot=0, lean=0, twist=0, roll=0, head=(0, 0, 0),
             hr=(1, -10, -2), hl=(-1, -10, -2), er=(.6, -.2, 1), el=(-.6, -.2, 1),
             fr=(0, 0, 0), fl=(0, 0, 0), frp=0, flp=0, sway=0)
    P.update(kw)
    return P


def gait(phase, stride, lift, duty, z0=0):
    """(dz, subida, giro do pé): apoio anda para trás em velocidade constante; a volta arrasta a ponta."""
    k = phase % 1
    if k < duty:
        q = k / duty
        return z0 - stride / 2 + stride * q, 0.0, 0.0
    q = (k - duty) / (1 - duty)
    s = q * q * (3 - 2 * q)
    return (z0 + stride / 2 - stride * s, lift * math.sin(math.pi * q) ** 1.5,
            -22 * math.sin(math.pi * min(1, q * 1.6)) if q < .62 else 12 * math.sin(math.pi * (q - .62) / .38))


def walk(P0, t, T, stride, lift, duty, xfoot=(0, 0)):
    a = t / T
    zr, yr, pr = gait(a, stride, lift, duty)
    zl, yl, pl = gait(a + .5, stride, lift, duty)
    return dict(fr=(xfoot[0], yr, zr), fl=(xfoot[1], yl, zl), frp=pr, flp=pl), math.sin(2 * math.pi * a), math.cos(
        4 * math.pi * a)


def panels(rig, pose, P, ctx, prev, fk=.85, bk=.85):
    """saia: a frente segue a coxa mais adiantada, as costas a mais atrasada."""
    m = rig.m
    Mr = m.world(pose)["root"][0]
    hi = max(ctx["thigh_right"], ctx["thigh_left"])
    lo = min(ctx["thigh_right"], ctx["thigh_left"])
    wf = max(0, hi) * fk + P["sway"]
    wb = min(0, lo) * bk - abs(P["sway"]) * .6
    for n, ang in (("skirtF", wf), ("skirtB", wb)):
        if n in m.bones:
            rig.local(pose, n, mmul(Mr, euler((ang, 0, 0))), prev)


def clips(m, rig, P0, extra, spec):
    """spec: [(nome, duração, loop, fn|keys, depois_de, ground)]."""
    ends = {}
    pose0_prev = {}
    for name, length, loop, src, after, ground in spec:
        keys = None
        if callable(src):
            fn = src
        else:
            keys = src
            fn = (lambda ks: lambda t: keyed(P0, ks, t))(keys)
        prev0 = ends.get(after, pose0_prev)
        ends[name] = bake(rig, P0, extra, name, length, fn, prev0, [k[0] for k in keys] if keys else (),
                          ground, loop)


def enlarge(m, k):
    """aumenta o modelo pronto por igual: proporção, pose, giros, tempos e atlas não mudam."""
    big = lambda v: [round(x * k, 4) for x in v]
    for b in m.bones.values():
        b["pivot"] = big(b["pivot"])
    for c in m.cubes:
        c.setdefault("dim", [c["to"][i] - c["frm"][i] for i in range(3)])
        c["frm"], c["to"] = big(c["frm"]), big(c["to"])
        if c["pivot"]:
            c["pivot"] = big(c["pivot"])
    for _, _, tracks in m.clips.values():
        for chs in tracks.values():
            if "p" in chs:
                chs["p"] = [(t, [round(x * k, 2) for x in v]) for t, v in chs["p"]]
    for name, frames in m.frames.items():
        m.frames[name] = [(t, {b: {ch: ([x * k for x in v] if ch == "p" else v) for ch, v in d.items()}
                               for b, d in pose.items()}) for t, pose in frames]


# ================================================================ 1. ANDARILHO
def andarilho():
    m = Model("procissao_andarilho")
    d = dict(waist=15.0, neck=(0, 23.2, -1.8), shoulder=(4.7, 22.6, 0), upper=6.4, fore=6.4, hip=15.0, hipx=2.0,
             thigh=7.2, shin=7.0, spread=.7, ankle=1.45)
    rig = Rig(m, d)
    m.bone("skirtF", "body", (0, 15.4, -1.8))
    m.bone("skirtB", "body", (0, 15.4, 1.8))
    m.bone("rabicho", "leftArm", (-5.9, 19.3, .6))
    m.bone("axeR", "root", (0, 0, 0))
    m.bone("axeL", "root", (0, 0, 0))

    # tronco magro
    m.box("body", "bacia", (-3.1, 13.4, -1.7), (3.1, 16.0, 1.7), cloth(WOOL, 1))
    m.box("body", "ventre", (-2.8, 15.6, -1.55), (2.8, 18.6, 1.55), cloth(WOOL, 4))
    m.box("body", "peito", (-3.6, 18.2, -2.0), (3.6, 23.4, 2.0), cloth(WOOL, 2))
    m.box("body", "cinto", (-3.25, 15.2, -1.95), (3.25, 16.5, 1.95), flat(BONE, 1))
    m.box("body", "no_cinto", (.6, 14.6, -2.35), (2.2, 16.4, -1.8), flat(BONE, 2))
    # capuz caído / gola com gelo
    m.box("body", "gola", (-4.1, 22.0, -2.45), (4.1, 24.0, 2.45), cloth(WOOL, 6, frost=(2, 1, 1, 2, 3, 2, 1, 1)))
    m.box("body", "gola_bico", (-2.2, 20.4, -2.6), (2.2, 22.2, -2.1), cloth(WOOL, 9, hem=(2, 1, 0, 0, 1, 2)))
    m.box("body", "capuz_costas", (-2.9, 18.9, 1.9), (2.9, 22.6, 2.9),
          cloth(WOOL, 12, hem=(3, 2, 1, 0, 0, 1, 2, 3, 2, 1), frost=(2, 1, 3, 1, 1, 2)))
    # faixa branco-osso em diagonal no peito (assimétrica)
    m.cbox("body", "faixa_peito", (.9, 19.8, -2.25), (2.5, 7.6, .45), cloth(BONE, 2, frost=(0, 1, 0, 0)),
           rot=[0, 0, 27])
    m.box("body", "faixa_ventre", (-2.2, 16.3, -2.1), (.4, 18.4, -1.7), cloth(BONE, 7))
    m.box("body", "trapo_costas", (-3.9, 13.6, 2.0), (-.6, 21.0, 2.5), cloth(WOOL, 14, hem=(1, 4, 2, 6, 3, 0, 2, 5)),
          rot=[9, 0, -5], pivot=[-2, 21, 2.2])
    for s, t in ((1, "r"), (-1, "l")):
        m.cbox("body", f"ombro_{t}", (4.3 * s, 22.7, 0), (2.9, 2.0, 4.4),
               cloth(WOOL, 3 + s, frost=(2, 3, 2, 1, 2, 4, 2)), rot=[0, 0, -12 * s])
    m.icicle("body", "pg_ombro_r", 5.3, 21.9, -1.0, 2.8, 1.0)
    m.icicle("body", "pg_ombro_l", -5.5, 21.8, .9, 2.0, 1.0)

    # saia rasgada: tabardo branco-osso na frente, pano petróleo atrás
    m.box("skirtF", "saia_f_r", (.1, 7.2, -2.2), (3.6, 15.6, -1.6), cloth(WOOL, 3, hem=(1, 0, 2, 4, 3, 1, 0)))
    m.box("skirtF", "saia_f_l", (-3.6, 8.0, -2.2), (-.1, 15.6, -1.6), cloth(WOOL, 8, hem=(3, 2, 0, 1, 0, 2, 4)))
    m.box("skirtF", "tabardo", (-2.5, 5.6, -2.55), (1.5, 15.5, -2.15),
          cloth(BONE, 5, hem=(9, 6, 3, 1, 0, 0, 2, 5), frost=(0, 0, 0, 0)))
    m.box("skirtB", "saia_b", (-3.7, 6.2, 1.55), (3.7, 15.6, 2.25),
          cloth(WOOL, 5, hem=(1, 2, 0, 3, 5, 3, 1, 0, 2, 4, 2)))
    for s, t in ((1, "r"), (-1, "l")):
        m.box("body", f"saia_lado_{t}", (3.0 * s - .35, 10.2, -1.5), (3.0 * s + .35, 15.4, 1.5),
              cloth(WOOL, 7 + s, hem=(0, 2, 4, 1, 3, 1)))

    # cabeça careca, gelo no alto e escorrendo atrás
    eyes = [
        "............",
        "............",
        "............",
        "............",
        ".bbbb..bbbb.",
        ".dddd..dddd.",
        ".dkGk..kGkd.",
        "..ss.nn.ss..",
        "..s..nn..s..",
        "....dnnd....",
        "............",
        "...dkkkkd...",
        "...k....k...",
        "............"]
    pal = {"b": "3b4a56", "d": "56697a", "k": "17222c", "G": "9fe8ff", "s": "7a8c9a", "n": "aebcc5"}
    skin = flat(SKIN, 2)
    m.box("head", "cranio", (-3.0, 24.0, -3.2), (3.0, 30.6, 2.8), per(skin, north=face(eyes, pal, skin, "G")))
    m.box("head", "cocuruto", (-2.5, 30.6, -2.7), (2.5, 31.4, 2.3), flat(SKIN, 2))
    m.box("head", "queixo", (-2.0, 23.2, -3.0), (2.0, 24.2, -.8), flat(SKIN, 1))
    m.box("head", "pescoco", (-1.3, 22.4, -1.0), (1.3, 24.4, 1.5), flat(SKIN, 1))
    for s, t in ((1, "r"), (-1, "l")):
        m.box("head", f"orelha_{t}", (3.0 * s - .45, 25.6, -.6), (3.0 * s + .45, 27.6, .7), flat(SKIN, 2))
    # poucas placas finas e assimétricas: testa à direita, nuca à esquerda
    plate = cloth(ICE, 1, hem=(2, 0, 1, 3, 0, 2, 1), fold=False)
    m.box("head", "placa_testa", (.7, 28.9, -3.5), (3.15, 30.75, -3.15), plate)
    m.box("head", "placa_tempora", (2.95, 28.4, -3.2), (3.3, 30.7, -1.4), cloth(ICE, 4, hem=(0, 2, 1), fold=False))
    m.box("head", "placa_topo", (.9, 30.55, -3.2), (2.7, 31.0, -1.6), ice(1))
    m.box("head", "placa_nuca", (-2.9, 26.0, 2.75), (-.4, 29.2, 3.15), cloth(ICE, 6, hem=(1, 3, 0, 4, 2), fold=False))
    m.icicle("head", "pg_nuca", -2.0, 26.6, 2.95, 2.2, .8)
    m.icicle("head", "pg_testa", 2.5, 29.3, -3.4, 1.9, .7)

    for c in m.cubes:
        if c["bone"] == "head":
            c["frm"], c["to"] = add(c["frm"], (0, -.4, -1.6)), add(c["to"], (0, -.4, -1.6))
            if c["pivot"]:
                c["pivot"] = add(c["pivot"], (0, -.4, -1.6))

    # braços nus e finos, manga rasgada em cima
    for s, side, t in ((1, "right", "r"), (-1, "left", "l")):
        x = 4.7 * s
        a, fa = f"{side}Arm", f"{side}Forearm"
        m.box(a, f"manga_{t}", (x - 1.5, 19.4, -1.5), (x + 1.5, 22.9, 1.5), cloth(WOOL, 9 + s, hem=(0, 1, 2, 1)))
        m.box(a, f"braco_{t}", (x - 1.05, 15.8, -1.05), (x + 1.05, 20.0, 1.05), flat(SKIN, 2))
        m.box(fa, f"antebraco_{t}", (x - 1.0, 10.8, -1.0), (x + 1.0, 16.6, 1.0),
              flat(SKIN, 2, frost=(2, 3, 1, 2)))
        m.box(fa, f"punho_gelo_{t}", (x - 1.35, 11.3, -1.35), (x + 1.35, 13.3, 1.35), ice(3 + s))
        m.box(fa, f"mao_{t}", (x - 1.25, 8.7, -1.35), (x + 1.25, 11.0, 1.15), flat(SKIN, 2))
    # fita vermelha no braço ESQUERDO
    m.box("leftArm", "fita", (-6.45, 18.7, -1.75), (-2.95, 20.1, 1.75), flat(RED, 2))
    m.box("leftArm", "fita_no", (-7.0, 18.4, -.2), (-6.3, 20.4, 1.4), flat(RED, 3))
    m.box("rabicho", "ponta1", (-6.95, 15.4, .3), (-6.25, 19.0, 1.4), cloth(RED, 1, hem=(2, 0, 1)))
    m.box("rabicho", "ponta2", (-6.7, 16.6, 1.3), (-6.0, 19.0, 2.3), cloth(RED, 4, hem=(0, 2, 1)))

    # pernas finas, descalço
    for s, side, t in ((1, "right", "r"), (-1, "left", "l")):
        x = 2.0 * s
        m.box(f"{side}Leg", f"coxa_{t}", (x - 1.45, 7.4, -1.45), (x + 1.45, 15.2, 1.45), cloth(WOOL, 4 + s))
        m.box(f"{side}Shin", f"calca_{t}", (x - 1.3, 4.4, -1.3), (x + 1.3, 8.2, 1.35),
              cloth(WOOL, 10 + s, hem=(2, 0, 1, 3, 1)))
        m.box(f"{side}Shin", f"canela_{t}", (x - .95, .9, -.95), (x + .95, 7.8, .95), flat(SKIN, 2))
        m.box(f"{side}Foot", f"pe_{t}", (x - 1.3, -.65, -2.9), (x + 1.3, 1.1, 1.2), flat(SKIN, 2))
        m.box(f"{side}Foot", f"dedos_{t}", (x - 1.3, -.65, -3.8), (x + 1.3, .35, -2.8), flat(SKIN, 1))

    # machados de gelo (modelados com o punho na origem, eixo +Y, fio para -Z)
    for t, bone in (("r", "axeR"), ("l", "axeL")):
        m.box(bone, f"cabo_{t}", (-.55, -2.6, -.55), (.55, 8.6, .55), flat(WOOD, 2))
        m.box(bone, f"couro_{t}", (-.75, -1.4, -.75), (.75, 1.3, .75), flat(IRON, 1))
        m.box(bone, f"amarra_{t}", (-.85, 5.3, -.85), (.85, 6.5, .85), flat(RED, 1))
        m.box(bone, f"lam_base_{t}", (-.7, 6.0, -2.4), (.7, 9.2, .9), ice(1, True))
        m.box(bone, f"lam_meio_{t}", (-.55, 4.8, -4.0), (.55, 9.8, -2.2), ice(2))
        m.box(bone, f"lam_fio_{t}", (-.4, 3.4, -5.4), (.4, 10.4, -3.8), edged(ice(3)))
        m.box(bone, f"lam_barba_{t}", (-.35, 2.2, -5.0), (.35, 3.6, -3.9), ice(4))
        m.box(bone, f"lam_bico_{t}", (-.45, 6.8, .8), (.45, 8.6, 2.4), ice(5, True))

    P0 = base_params(off=(0, -2.6, 1.0), lean=25, head=(4, 0, 0), hr=(3.4, -10.0, -3.8), hl=(-3.4, -10.0, -3.8),
                     er=(1.0, .1, .8), el=(-1.0, .1, .8), fr=(.9, 0, -3.8), fl=(-.9, 0, 3.4),
                     wr=(.55, .14, -.82), we=(.35, -.9, -.1), wl=(-.55, .14, -.82), wel=(-.35, -.9, -.1))

    def extra(rg, pose, P, ctx, prev, stage):
        if stage == "pre":
            return
        panels(rg, pose, P, ctx, prev)
        Mr = m.world(pose)["root"][0]
        for bone, side, ax, ed in (("axeR", "right", "wr", "we"), ("axeL", "left", "wl", "wel")):
            W = add(ctx[f"hand_{side}"], mul(ctx[f"farm_{side}"], -1.0))
            rg.place(pose, bone, M_axis(mv(Mr, P[ax]), mv(Mr, P[ed])), W, prev)
        rg.local(pose, "rabicho", mmul(Mr, euler((-12 - P["sway"] * 1.5, 0, -8))), prev)

    stance(rig, P0, extra, ("axeR", "axeL"))

    def idle(t):
        a = math.sin(2 * math.pi * t / 2.6)
        return {**P0, "lean": P0["lean"] + .9 * a, "head": (4 - .7 * a, 0, 0), "off": (0, -2.6 + .15 * a, 1.0), "sway": 1.2 * a,
                "hr": add(P0["hr"], (0, .2 * a, 0)), "hl": add(P0["hl"], (0, .2 * a, 0))}

    def move(t):
        T = .76
        g, s, c = walk(P0, t, T, 14.2, 3.6, .54)
        w = 2 * math.pi * t / T
        # o machado do lado oposto ao pé da frente vai à frente e sobe; o outro puxa para trás
        fr, fl = math.cos(w), -math.cos(w)
        return {**P0, **g, "off": (.55 * s, -2.7 + .45 * c + .25 * math.sin(w), .5), "lean": 30 + 2.5 * c,
                "twist": 13 * math.cos(w) + 2 * math.sin(2 * w), "roll": -3 * s, "head": (3 - 2 * c, -6 * math.cos(w), 3 * s),
                "hr": (3.8, -8.2 + 3.2 * max(0, fr), -1.8 - 7.4 * fr), "hl": (-3.8, -8.2 + 3.2 * max(0, fl), -1.8 - 7.4 * fl),
                "sway": 7 * c, "wr": (.5, .05 + .5 * fr, -.85), "wl": (-.5, .05 + .5 * fl, -.85)}

    stp = dict(fr=(.6, 0, -4.2), fl=(-.6, 0, 3.6))
    # preparo: machado direito bem alto, esquerdo aberto para o lado: silhueta em diagonal
    W1 = dict(stp, off=(.3, -.8, .8), lean=2, twist=-16, head=(3, 6, 0),
              hr=(4.2, 9.0, 1.0), er=(1, -.1, .5), wr=(.35, .85, .4), we=(.95, -.25, -.2),
              hl=(-10.5, -1.0, -2.0), el=(-.2, -.6, 1), wl=(-1, .25, -.05), wel=(0, -1, -.15))
    W0 = dict(stp, off=(0, -1.0, 0), lean=24, twist=4, hr=(3.5, -3, -4), hl=(-4, -6, -3))
    # golpe 1 (0,15): direito desce na diagonal até a frente; esquerdo recolhe para o segundo
    H1 = dict(stp, fr=(.6, 0, -6.4), off=(-.4, -2.0, -2.2), lean=34, twist=20, head=(8, -8, 0),
              hr=(-4.2, -7.0, -9.0), er=(1, .3, .4), wr=(-.35, -.55, -.75), we=(-.85, .45, -.2),
              hl=(-9.0, 1.0, 2.0), el=(-.3, -.6, 1), wl=(-.7, .3, .65), wel=(-.6, 0, -.8))
    M1 = dict(stp, off=(-.2, -1.6, -1.6), lean=28, twist=22, hr=(-4.6, -8.5, -5.5), wr=(-.6, -.75, -.2), we=(-.6, .45, -.65),
              hl=(-10.0, 0, -3.5), el=(-.3, -.6, 1), wl=(-1, .1, -.3), wel=(0, -1, -.15))
    # golpe 2 (0,38): esquerdo atravessa na altura do peito
    H2 = dict(stp, fr=(.6, 0, -6.4), off=(.5, -1.8, -2.4), lean=26, twist=-26, head=(6, 10, 0),
              hl=(3.4, -3.0, -10.5), el=(-1, -.4, .2), wl=(.95, .05, -.3), wel=(0, -1, -.1),
              hr=(6.0, -8.0, 3.0), er=(1, 0, .6), wr=(.3, -.7, .65), we=(0, -.6, -.8))
    E2 = dict(H2, twist=-32, hl=(6.0, -5.0, -7.5), wl=(1, -.2, -.05), wel=(0, -1, -.1))
    R1 = dict(stp, off=(0, -2.6, -1.4), lean=44, twist=-8, head=(18, 0, 0),
              hr=(5.6, -10.2, -3.6), hl=(-5.6, -10.2, -3.8), wr=(.7, -.12, -.7), wl=(-.7, -.12, -.7),
              we=(0, -.8, .6), wel=(0, -.8, .6))

    hit = [(0, {}, "lin"), (.08, dict(lean=8, twist=12, head=(-18, 8, 6), off=(0, -1.8, 1.8),
                                      hr=(5, -7, -1), hl=(-5, -6, -1), sway=-8), "out"),
           (.17, dict(lean=12, twist=8, head=(-10, 6, 4), off=(0, -2.1, 1.5), hr=(4, -8, -2), hl=(-4, -8, -2)), "io"),
           (.35, {}, "io")]
    death = [(0, {}, "lin"),
             (.18, dict(lean=2, head=(-22, 0, 8), off=(0, -1.8, 1.4), hr=(6, -6, 0), hl=(-6, -5, 0),
                        wr=(.8, -.4, -.4), wl=(-.8, -.4, -.4)), "out"),
             (.55, dict(lean=30, head=(24, 0, -8), off=(0, -8.0, -1.0), fr=(.6, 0, 1.5), fl=(-.6, 0, 5.5),
                        frp=-35, flp=-45, hr=(3, -11, -3), hl=(-3, -11, -3),
                        wr=(.6, -.7, -.4), wl=(-.6, -.7, -.4)), "in"),
             (.95, dict(lean=78, head=(14, 24, 0), off=(0, -11.6, -5.0), fr=(1.6, 0, 3.5), fl=(-1.6, 0, 6.5),
                        frp=-70, flp=-70, hr=(7, -4, -9), hl=(-7, -3, -8), er=(1, .5, .2), el=(-1, .5, .2),
                        wr=(.6, -.05, -.8), we=(.8, -.05, .6), wl=(-.6, -.05, -.8), wel=(-.8, -.05, .6),
                        sway=-6), "in"),
             (1.2, dict(lean=82, head=(16, 30, 0), off=(0, -12.0, -5.2), fr=(1.6, 0, 3.8), fl=(-1.6, 0, 6.8),
                        frp=-75, flp=-75, hr=(7.5, -3, -9), hl=(-7.5, -2, -8), er=(1, .5, .2), el=(-1, .5, .2),
                        wr=(.6, 0, -.8), we=(.8, 0, .6), wl=(-.6, 0, -.8), wel=(-.8, 0, .6), sway=-6), "out")]

    clips(m, rig, P0, extra, [
        ("idle", 2.6, "loop", idle, None, False), ("move", .76, "loop", move, None, False),
        ("windup", .5, "hold", [(0, {}, "lin"), (.14, W0, "io"), (.38, W1, "out"),
                                 (.5, dict(W1, hr=(4.4, 9.4, 1.6), twist=-20, lean=0), "io")], None, False),
        ("attack", .5, "hold", [(0, dict(W1, hr=(4.4, 9.4, 1.6), twist=-20, lean=0), "lin"),
                                 (.07, dict(W1, hr=(3.0, 8.0, -5.0), wr=(.1, .9, -.4), we=(0, -.3, -.95),
                                            twist=-6, lean=14), "in"),
                                 (.15, H1, "lin"), (.21, H1, "lin"), (.28, M1, "io"), (.38, H2, "in"),
                                 (.44, H2, "lin"), (.5, E2, "out")], "windup", False),
        ("recovery", .7, "once", [(0, E2, "lin"), (.18, R1, "out"), (.44, dict(R1, lean=46, head=(22, 4, 0)), "io"),
                                  (.7, {}, "io")], "attack", False),
        ("hit", .35, "once", hit, None, False),
        ("death", 1.2, "hold", death, None, True)])
    enlarge(m, 1.13)  # 1,69 -> 1,91 bloco no idle
    return m, P0, extra, rig


# ================================================================ 2. LANTERNEIRO
def hang(d):
    """orientação de uma peça pendurada (modelada em -Y) na direção d, sem torção."""
    return B.rot_between((0, -1, 0), d)


def lanterneiro():
    m = Model("procissao_lanterneiro")
    d = dict(waist=13.0, neck=(0, 18.8, -5.3), shoulder=(4.6, 20.8, 0), upper=5.4, fore=5.4, hip=11.6, hipx=2.0,
             thigh=5.6, shin=5.6, spread=.5, ankle=1.5)
    rig = Rig(m, d)
    m.bone("skirtF", "body", (0, 13.4, -2.4))
    m.bone("skirtB", "body", (0, 13.4, 2.4))
    m.bone("skirtS", "body", (0, 13.4, 0))
    m.bone("capa", "body", (0, 23.2, 5.4))
    m.bone("capa2", "capa", (0, 15.2, 5.8))
    m.bone("cajado", "root", (0, 0, 0))
    m.bone("turibulo", "root", (0, 0, 0))

    m.box("body", "bacia", (-3.8, 11.4, -2.2), (3.8, 14.2, 2.3), cloth(WOOL, 1))
    m.box("body", "tronco", (-3.7, 13.8, -2.4), (3.7, 18.6, 2.4), cloth(WOOL, 4))
    m.box("body", "peito", (-4.3, 17.6, -2.7), (4.3, 22.0, 2.7), cloth(WOOL, 2))
    shade = ("0a1d24", "0f2830", "1b414b", "22505a")  # o petróleo do capuz em sombra
    for i, (name, hw, y0, y1, z0, z1) in enumerate((
            ("corcova", 4.3, 17.2, 22.4, 1.4, 4.9), ("corcova_alta", 3.7, 22.2, 23.9, 1.2, 5.2),
            ("corcova_ombro", 3.0, 23.7, 24.8, 1.3, 5.0), ("corcova_cume", 2.2, 24.6, 25.5, 1.6, 4.4))):
        m.box("body", name, (-hw, y0, z0), (hw, y1, z1), cloth(shade, 2 + i * 3))
    m.box("body", "cangote", (-3.0, 19.6, -2.8), (3.0, 24.0, 1.6), cloth(WOOL, 5), rot=[-14, 0, 0], pivot=[0, 21, 0])
    # romeira branco-osso endurecida de gelo
    for s_, t in ((1, "r"), (-1, "l")):
        m.cbox("body", f"romeira_{t}", (3.3 * s_, 20.8, -.1), (4.8, 3.2, 6.8),
               cloth(BONE, 3 + s_, hem=(0, 1, 1, 2, 0, 1), frost=(1, 0, 0, 1, 1, 2, 0, 0)), rot=[0, 0, -13 * s_])
        m.cbox("body", f"romeira_borda_{t}", (4.7 * s_, 18.6, -.1), (3.0, 2.8, 6.4),
               cloth(BONE, 8 + s_, hem=(1, 2, 0, 1, 2, 0)), rot=[0, 0, -18 * s_])
        m.box("body", f"lapela_{t}", (3.0 * s_ - .9, 14.8, -3.1), (3.0 * s_ + .9, 19.8, -2.65),
              cloth(BONE, 5 + 2 * s_, hem=(0, 1, 2, 0)))
    m.box("body", "broche", (-.9, 20.0, -3.35), (.9, 21.4, -2.75), ice(1))
    # cinto vermelho e pontas
    m.box("body", "cinto", (-4.05, 13.6, -2.75), (4.05, 15.3, 2.75), flat(RED, 2))
    m.box("body", "laco", (-.2, 13.2, -3.55), (1.8, 15.5, -2.9), flat(RED, 3))
    m.box("skirtF", "ponta_cinto", (.1, 7.6, -3.75), (1.3, 13.6, -3.3), cloth(RED, 1, hem=(2, 0)))
    m.box("skirtF", "ponta_cinto2", (1.5, 9.4, -3.65), (2.5, 13.6, -3.2), cloth(RED, 6, hem=(0, 2)))
    # hábito longo
    m.box("skirtF", "habito_f", (-3.9, 1.9, -3.0), (3.9, 14.0, -2.4),
          cloth(WOOL, 3, hem=(0, 1, 2, 0, 0, 3, 1, 0, 1, 2), trim=ICE))
    for s_, t in ((1, "r"), (-1, "l")):
        m.box("skirtF", f"aba_f_{t}", (3.6 * s_ - 1.1, 3.6, -3.45), (3.6 * s_ + 1.1, 14.0, -2.95),
              cloth(BONE, 9 + s_, hem=(3, 2, 0, 1, 4, 2)))
        m.box("skirtS", f"manto_lado_{t}", (4.35 * s_ - .35, 6.0, -.4), (4.35 * s_ + .35, 15.0, 3.2),
              cloth(BONE, 2 + s_, hem=(1, 3, 0, 4, 2, 0), trim=("6f6a55", "86bbd4", "bfe3f1", "f2fcff")))
        m.box("skirtS", f"habito_{t}", (3.95 * s_ - .4, 2.4, -2.6), (3.95 * s_ + .4, 14.0, 2.6),
              cloth(WOOL, 7 + s_, hem=(1, 0, 3, 1, 0, 2), trim=ICE))
    m.box("skirtB", "habito_b", (-3.9, 2.0, 2.3), (3.9, 14.0, 3.0),
          cloth(WOOL, 8, hem=(2, 0, 1, 3, 0, 0, 1, 2), trim=ICE))
    # manto das costas em dois panos
    m.box("capa", "manto_cima", (-4.6, 14.6, 5.1), (4.6, 23.4, 6.0),
          cloth(BONE, 4))
    # poucas placas finas de gelo, só nas costas
    for i, (bone, x0, x1, y0, y1, z, hem) in enumerate((
            ("capa", -3.9, -1.9, 19.4, 23.4, 6.0, (0, 3, 1, 4)), ("capa", 1.4, 2.9, 20.8, 23.3, 6.0, (2, 0, 1)),
            ("body", -1.7, .6, 22.8, 24.7, 5.2, (1, 0, 2)))):
        m.box(bone, f"placa_costas{i}", (x0, y0, z), (x1, y1, z + .3), cloth(ICE, i, hem=hem, fold=False))
    m.box("capa2", "manto_baixo", (-4.9, 7.0, 5.4), (4.9, 15.6, 6.2),
          cloth(BONE, 4, hem=(1, 3, 0, 2, 5, 3, 0, 1, 4, 2, 0), trim=("6f6a55", "86bbd4", "bfe3f1", "f2fcff")))

    # capuz fundo com gelo, rosto na sombra
    face_rows = [
        "kkkkkkkkkkk",
        "kkkkkkkkkkk",
        "kkdddddddkk",
        "knnnsssnnnk",
        "kkGksnskGkk",
        "snnssnssnns",
        "snnsnnnsnns",
        "ksssnnnsssk",
        "ksssdddsssk",
        "kksdmmmdskk",
        "kkksssssskk",
        "kkkkddddkkk"]
    pal = {"k": "0d151c", "d": "43535f", "G": "d8f8ff", "s": "93a5b1", "n": "bccbd3", "m": "121b24"}
    dark = flat(("17232e", "223240", "2d4151", "3b5366"), 2)
    m.box("head", "rosto", (-2.8, 22.6, -3.0), (2.8, 28.8, 1.6), per(dark, north=face(face_rows, pal, dark, "G")))
    m.box("head", "queixo_barba", (-1.3, 21.6, -3.1), (1.3, 22.8, -2.0), flat(SKIN, 1, frost=(1, 1)))
    hood = cloth(WOOL, 5)
    m.box("head", "capuz_topo", (-4.0, 28.6, -4.1), (4.0, 30.2, 3.4), hood)
    m.box("head", "capuz_alto", (-2.9, 30.2, -2.6), (2.9, 30.9, 2.8), cloth(WOOL, 8))
    m.box("head", "capuz_bico", (-1.4, 27.8, 3.4), (1.4, 30.2, 5.0), cloth(WOOL, 9))
    for s_, t in ((1, "r"), (-1, "l")):
        m.box("head", f"capuz_lado_{t}", (3.3 * s_ - .7, 22.4, -4.0), (3.3 * s_ + .7, 28.8, 2.6), cloth(WOOL, 6 + s_))
        m.box("head", f"capuz_quina_{t}", (2.45 * s_ - .7, 27.4, -4.15), (2.45 * s_ + .7, 28.7, -3.0), cloth(WOOL, 2))
    m.box("head", "capuz_nuca", (-3.6, 22.4, 1.5), (3.6, 28.8, 3.5), cloth(WOOL, 1))

    def drip(o, hem):
        return cloth(ICE, o, hem=hem, fold=False)
    # borda da frente: tiras de larguras e comprimentos desiguais, com vãos de pano entre elas
    for i, (x0, x1, y0, hem) in enumerate(((-4.15, -2.7, 24.6, (0, 3, 1, 4)), (-2.4, -1.3, 27.9, (1, 0)),
                                           (-.2, 1.5, 28.4, (0, 2, 1)), (2.5, 4.15, 26.2, (2, 0, 4, 1)))):
        m.box("head", f"placa_frente{i}", (x0, y0, -4.5), (x1, 30.3 - .25 * (i % 2), -4.15), drip(i, hem))
    # a borda continua um pouco pelas laterais, só junto da boca do capuz
    for i, (s_, y0, hem) in enumerate(((1, 25.4, (0, 2, 4, 1)), (-1, 26.8, (2, 0, 3)))):
        x = 4.05 * s_
        m.box("head", f"placa_lado{i}", (x - .17, y0, -4.15), (x + .17, 29.4 + .5 * i, -2.9), drip(3 + i, hem))
    for i, (x, y, z, ln) in enumerate(((-3.5, 25.2, -4.35, 1.8), (3.3, 26.7, -4.35, 2.4), (4.05, 25.9, -3.0, 1.5))):
        m.icicle("head", f"pg_capuz{i}", x, y, z, ln, .7)
    # a cabeça vai para a frente e para baixo da linha dos ombros (osso e cubos juntos)
    for c in m.cubes:
        if c["bone"] == "head":
            c["frm"], c["to"] = add(c["frm"], (0, -3.0, -4.9)), add(c["to"], (0, -3.0, -4.9))
            if c["pivot"]:
                c["pivot"] = add(c["pivot"], (0, -3.0, -4.9))
    m.icicle("body", "pg_romeira_r", 5.4, 18.1, -2.4, 2.4, .9)
    m.icicle("body", "pg_romeira_l", -5.0, 18.0, -2.2, 3.0, .9)

    # mangas largas e mãos
    for s_, side, t in ((1, "right", "r"), (-1, "left", "l")):
        x = 4.6 * s_
        a, fa = f"{side}Arm", f"{side}Forearm"
        m.box(a, f"manga_{t}", (x - 1.55, 15.1, -1.6), (x + 1.55, 21.2, 1.6), cloth(WOOL, 9 + s_))
        m.box(fa, f"boca_manga_{t}", (x - 1.8, 11.4, -1.85), (x + 1.8, 16.0, 1.85),
              cloth(WOOL, 11 + s_, hem=(0, 0, 1, 1, 2), trim=BONE))
        m.box(fa, f"mao_{t}", (x - 1.1, 9.4, -1.2), (x + 1.1, 11.8, 1.0), flat(SKIN, 2))
    for s_, side, t in ((1, "right", "r"), (-1, "left", "l")):
        x = 2.0 * s_
        m.box(f"{side}Leg", f"perna_{t}", (x - 1.4, 5.6, -1.4), (x + 1.4, 11.8, 1.4), cloth(WOOL, 2))
        m.box(f"{side}Shin", f"cano_{t}", (x - 1.35, .6, -1.35), (x + 1.35, 6.2, 1.35), flat(WOOD, 1))
        m.box(f"{side}Foot", f"bota_{t}", (x - 1.6, -1.1, -2.8), (x + 1.6, 1.2, 1.6), flat(WOOD, 2, frost=(1, 0, 1, 1, 0)))

    # cajado de gancho (punho na origem; gancho para -X)
    wood = flat(WOOD, 2)
    m.box("cajado", "haste", (-.6, -13.8, -.6), (.6, 15.0, .6), flat(WOOD, 2, seam=False))
    m.box("cajado", "virola", (-.8, -13.8, -.8), (.8, -12.2, .8), flat(IRON, 2))
    m.box("cajado", "no_alto", (-.85, 9.0, -.85), (.85, 10.4, .85), flat(WOOD, 1))
    m.box("cajado", "gancho_ombro", (-.9, 14.6, -.65), (.9, 16.6, .65), wood)
    m.box("cajado", "gancho_topo", (-3.4, 16.0, -.65), (-.4, 17.6, .65), flat(WOOD, 2, frost=(1, 1, 1)))
    m.box("cajado", "gancho_desce", (-4.3, 13.4, -.65), (-2.9, 16.6, .65), wood)
    m.box("cajado", "gancho_ponta", (-3.3, 12.6, -.65), (-1.9, 13.9, .65), flat(WOOD, 1))
    m.box("cajado", "fita_cajado", (-.85, 6.6, -.85), (.85, 7.6, .85), flat(RED, 2))
    m.icicle("cajado", "pg_gancho", -3.6, 13.5, 0, 2.2, .8)

    # turíbulo (mão na origem, pende em -Y)
    iron = flat(IRON, 2)
    m.box("turibulo", "argola", (-.9, -.9, -.35), (.9, .5, .35), iron)
    m.box("turibulo", "corrente_a", (-.75, -4.6, -.2), (-.35, -.7, .2), iron)
    m.box("turibulo", "corrente_b", (.35, -4.6, -.2), (.75, -.7, .2), iron)
    m.box("turibulo", "tampa", (-1.5, -5.4, -1.5), (1.5, -4.3, 1.5), flat(IRON, 2, frost=(1, 1, 0)))
    m.box("turibulo", "chama", (-1.35, -7.9, -1.35), (1.35, -5.3, 1.35), glow)
    for i, (x, z) in enumerate(((-1.6, -1.6), (1.6, -1.6), (-1.6, 1.6), (1.6, 1.6))):
        m.cbox("turibulo", f"grade{i}", (x, -6.6, z), (.6, 2.8, .6), flat(IRON, 3))
    m.box("turibulo", "bacia_t", (-2.0, -9.1, -2.0), (2.0, -7.8, 2.0), per(flat(IRON, 2), down=glow))
    m.box("turibulo", "pe_t", (-1.1, -10.0, -1.1), (1.1, -9.0, 1.1), per(flat(IRON, 1), down=glow))

    P0 = base_params(lean=29, head=(6, 0, 0), hr=(3.0, -6.0, -3.6), hl=(-2.6, -6.2, -4.6),
                     er=(1.0, -.2, .7), el=(-1.0, -.2, .7), fr=(.3, 0, -1.6), fl=(-.3, 0, 1.4),
                     wr=(.03, 1, -.02), we=(0, 0, -1), cd=(0, -1, 0), capa=0.0)

    def extra(rg, pose, P, ctx, prev, stage):
        if stage == "pre":
            return
        panels(rg, pose, P, ctx, prev, .8, .7)
        Mr = m.world(pose)["root"][0]
        rg.local(pose, "skirtS", mmul(Mr, euler((ctx.get("fallx", 0), 0, 0))), prev)
        cape = -(P["lean"] * .9 + P["capa"])
        rg.local(pose, "capa", mmul(Mr, euler((cape, 0, 0))), prev)
        rg.local(pose, "capa2", mmul(Mr, euler((-(6 + P["capa"] * .7), 0, 0))), prev)
        W = add(ctx["hand_right"], mul(ctx["farm_right"], -1.0))
        rg.place(pose, "cajado", M_axis(mv(Mr, P["wr"]), mv(Mr, P["we"])), W, prev)
        W = add(ctx["hand_left"], mul(ctx["farm_left"], -1.0))
        rg.place(pose, "turibulo", hang(mv(Mr, unit(P["cd"]))), W, prev)

    stance(rig, P0, extra, ("cajado", "turibulo"))

    def idle(t):
        a = math.sin(2 * math.pi * t / 3.0)
        b = math.sin(2 * math.pi * t / 3.0 - 1.2)
        return {**P0, "lean": P0["lean"] + .8 * a, "head": (6 - .6 * a, 0, 0), "hl": add(P0["hl"], (0, .25 * a, 0)),
                "cd": (.07 * b, -1, .03 * b), "capa": 1.0 * b, "sway": .8 * a}

    def move(t):
        T = 1.0
        g, s_, c = walk(P0, t, T, 9.6, 1.5, .62)
        w = 2 * math.pi * t / T
        return {**P0, **g, "off": (.45 * s_, -.7 + .25 * c, 0), "lean": 33 + 2 * c, "twist": 5 * s_,
                "head": (8, -2 * s_, 0), "hr": (3.0, -5.7 + .9 * max(0, math.cos(w)), -3.6 - 2.0 * math.sin(w)),
                "wr": (.03, 1, -.15 * math.sin(w)), "hl": (-2.6, -6.2 + .3 * c, -4.6),
                "cd": (.18 * math.sin(w - .8), -1, .36 * math.sin(w - 1.6)), "capa": 9 + 3 * c, "sway": 3 * c}

    stp = dict(fr=(.5, 0, -2.4), fl=(-.5, 0, 2.2))
    up = dict(stp, off=(0, -.3, .5), lean=4, twist=-6, head=(-8, 4, 0), hr=(5.4, -5.0, -2.0), wr=(.28, 1, .05),
              hl=(-3.0, 10.2, -1.4), el=(-1, -.3, .2), capa=4)

    def windup(t):
        P = keyed(P0, [(0, {}, "lin"), (.12, dict(off=(0, -.9, 0), lean=28, hl=(-4.5, -4, -4), cd=(-.4, -1, .2)), "io"),
                       (.34, dict(up, cd=(-1, -.25, 0)), "io"), (.8, up, "lin"),
                       (1.0, dict(up, lean=-4, hl=(-2.4, 10.2, 1.0), twist=-14, head=(-6, 10, 0)), "io")], t)
        if t > .34:
            q = min(1, (t - .34) / .66)
            a = math.pi + (2 * 2 * math.pi) * (q * .45 + q * q * .55)
            P = {**P, "cd": (math.cos(a), .12, math.sin(a))}
        return P

    W1 = windup(1.0)
    W1o = {k: v for k, v in W1.items() if v != P0[k]}
    HIT = dict(stp, fr=(.5, 0, -4.4), off=(0, -1.2, -2.0), lean=30, twist=14, head=(2, -6, 0),
               hl=(-1.4, -4.6, -9.6), el=(-1, -.6, .1), cd=(.05, .05, -1), hr=(6.8, -5.0, 1.0), wr=(.3, 1, .15),
               capa=16)
    E = dict(HIT, lean=33, hl=(-1.4, -5.2, -9.2), cd=(.05, -.4, -1), capa=12)
    low = dict(stp, off=(0, -2.0, -.8), lean=44, head=(20, 0, 0), hl=(-5.6, -6.2, -5.0), cd=(-.1, -1, -.15),
               hr=(6.6, -3.0, -3.6), wr=(.34, 1, -.12), capa=-6)

    hit = [(0, {}, "lin"), (.08, dict(lean=4, twist=10, head=(-16, 8, 5), off=(0, -.4, 1.4), hl=(-4.6, -4, -3),
                                      cd=(-.3, -1, -.6), wr=(.18, 1, .18), capa=14), "out"),
           (.18, dict(lean=12, twist=6, head=(-8, 5, 3), off=(0, -.5, 1.0), cd=(.2, -1, .4), capa=8), "io"),
           (.35, {}, "io")]
    death = [(0, {}, "lin"),
             (.2, dict(lean=2, head=(-20, 0, 8), off=(0, -.4, .8), hl=(-5, -2, -3), cd=(-.6, -1, -.2),
                       wr=(.35, 1, 0), capa=10), "out"),
             (.6, dict(lean=26, head=(26, 0, -6), off=(0, -6.0, -.6), fr=(.6, 0, 2.6), fl=(-.6, 0, 4.0),
                       frp=-45, flp=-45, hr=(5, -6, -3), hl=(-4, -7.5, -3), wr=(.8, .6, -.2),
                       cd=(-.5, -1, -.2), capa=18), "in"),
             (.95, dict(lean=62, head=(22, 14, 0), off=(0, -8.2, -2.4), fr=(1.4, 0, 3.8), fl=(-1.4, 0, 5.2),
                        frp=-70, flp=-70, hr=(6.6, -6, -5), hl=(-6, -7, -5), er=(1, .4, .2), el=(-1, .4, .2),
                        wr=(1, .02, -.25), we=(0, 1, 0), cd=(-1, -.1, -.3), capa=24), "in"),
             (1.2, dict(lean=82, head=(30, 20, 0), off=(0, -9.4, -3.6), fr=(1.4, 0, 4.0), fl=(-1.4, 0, 5.4),
                        frp=-74, flp=-74, hr=(7, -6, -5), hl=(-6.4, -7, -5), er=(1, .4, .2), el=(-1, .4, .2),
                        wr=(1, 0, -.3), we=(0, 1, 0), cd=(-1, -.04, -.3), capa=14), "out")]

    clips(m, rig, P0, extra, [
        ("idle", 3.0, "loop", idle, None, False), ("move", 1.0, "loop", move, None, False),
        ("windup", 1.0, "hold", windup, None, False),
        ("attack", .3, "hold", [(0, W1o, "lin"), (.05, dict(HIT, lean=10, hl=(-4.6, 6.0, -5.0), cd=(-.9, .1, -.4)), "lin"),
                                 (.1, HIT, "lin"), (.18, HIT, "lin"), (.3, E, "io")], "windup", False),
        ("recovery", .7, "once", [(0, E, "lin"), (.2, low, "out"), (.42, dict(low, lean=42, cd=(-.06, -1, .2)), "io"),
                                  (.7, {}, "io")], "attack", False),
        ("hit", .35, "once", hit, None, False),
        ("death", 1.2, "hold", death, None, True)])
    enlarge(m, 1.17)  # capuz e corcunda: 1,91 bloco no idle
    return m, P0, extra, rig


# ================================================================ 3. CARREGADOR
def carregador():
    m = Model("procissao_carregador")
    d = dict(waist=11.6, neck=(0, 21.2, -3.4), shoulder=(8.0, 20.4, -.4), upper=6.8, fore=6.6, hip=11.0, hipx=3.4,
             thigh=5.4, shin=5.4, spread=.9, ankle=2.0)
    rig = Rig(m, d)
    m.bone("skirtF", "body", (0, 12.0, -3.4))
    m.bone("skirtB", "body", (0, 12.0, 3.4))
    m.bone("porta", "root", (0, 0, 0))
    m.bone("bengalaR", "root", (0, 0, 0))
    m.bone("bengalaL", "root", (0, 0, 0))

    coat = lambda o, **kw: cloth(FUR, o, **kw)
    m.box("body", "bacia", (-5.4, 9.6, -3.2), (5.4, 13.4, 3.2), coat(1))
    m.box("body", "barriga", (-5.8, 12.6, -3.8), (5.8, 17.4, 3.6), coat(4, frost=(1, 0, 1, 2, 0, 0, 1)))
    m.box("body", "peito", (-6.8, 16.4, -4.2), (6.8, 22.6, 3.8), coat(2))
    m.box("body", "corcova", (-5.6, 20.0, -1.6), (5.6, 25.4, 4.6), coat(7, frost=(3, 2, 4, 2, 3, 1, 2)),
          rot=[-10, 0, 0], pivot=[0, 21, 1])
    m.box("body", "gola", (-4.8, 21.4, -5.2), (4.8, 24.2, -1.0), coat(9, frost=(2, 2, 1, 3, 2, 1)))
    m.box("body", "faixa", (-5.95, 12.4, -3.95), (5.95, 14.4, 3.75), flat(BONE, 1))
    for s_, t in ((1, "r"), (-1, "l")):
        m.cbox("body", f"ombro_{t}", (7.0 * s_, 21.8, -.2), (5.4, 3.6, 7.8),
               coat(3 + s_, hem=(0, 1, 2, 1, 0, 2), frost=(3, 2, 2, 4, 2, 3, 2)), rot=[0, 0, -10 * s_])
        m.icicle("body", f"pg_ombro_{t}a", 9.2 * s_, 20.2, -2.8, 3.0, 1.1)
        m.icicle("body", f"pg_ombro_{t}b", 7.6 * s_, 20.0, -3.8, 2.0, 1.0)
        # cintas vermelhas cruzando o peito até os ombros
        m.cbox("body", f"cinta_{t}", (3.4 * s_, 18.6, -4.45), (1.7, 9.4, .6), flat(RED, 2), rot=[0, 0, -22 * s_])
        m.box("body", f"cinta_ombro_{t}", (5.0 * s_ - .85, 22.6, -4.4), (5.0 * s_ + .85, 23.8, 3.4), flat(RED, 2))
    m.box("body", "fivela", (-1.2, 14.8, -4.7), (1.2, 17.0, -4.0), flat(IRON, 2))

    m.box("skirtF", "aba_meio", (-2.4, 4.6, -4.4), (2.4, 12.6, -3.7),
          cloth(WOOL, 2, hem=(2, 0, 1, 3, 0, 1, 4), trim=BONE))
    for s_, t in ((1, "r"), (-1, "l")):
        m.box("skirtF", f"aba_{t}", (4.1 * s_ - 1.9, 6.0, -4.1), (4.1 * s_ + 1.9, 12.8, -3.3),
              coat(5 + s_, hem=(1, 3, 0, 2, 4), frost=(0, 0, 0)))
        m.box("body", f"aba_lado_{t}", (5.5 * s_ - .5, 7.6, -2.8), (5.5 * s_ + .5, 13.0, 2.8),
              coat(6 + s_, hem=(2, 0, 3, 1)))
    m.box("skirtB", "aba_tras", (-5.2, 5.2, 3.0), (5.2, 13.0, 4.0),
          cloth(WOOL, 6, hem=(1, 3, 0, 2, 4, 1, 0, 3), trim=ICE))

    # cabeça de velho, baixa entre os ombros; barba de gelo
    eyes = [
        "..............",
        "..............",
        "..............",
        ".wwwww..wwwww.",
        ".wwwww..wwwww.",
        ".dkGkd..dkGkd.",
        "..sss.nn.sss..",
        ".....nnnn.....",
        "....dnnnnd....",
        "..wwwwwwwwww..",
        ".wwwwddddwwww.",
        ".www......www."]
    pal = {"w": "d3eef8", "d": "3b4a56", "k": "17222c", "G": "9fe8ff", "s": "7a8c9a", "n": "a6b7c2"}
    skin = flat(SKIN, 2, frost=(3, 2, 2, 2, 1, 2, 2, 3, 2, 2))
    m.box("head", "cranio", (-3.6, 21.6, -8.4), (3.6, 28.0, -2.2),
          per(skin, north=face(eyes, pal, skin, "G"), south=flat(SKIN, 1, frost=(4, 6, 3, 5, 7, 4, 3, 6))))
    m.box("head", "calota", (-3.1, 27.8, -7.9), (3.1, 29.2, -2.8), ice(1))
    m.box("head", "nariz", (-.8, 23.4, -9.0), (.8, 25.6, -8.2), flat(SKIN, 2))
    for s_, t in ((1, "r"), (-1, "l")):
        m.box("head", f"sobrancelha_{t}", (2.0 * s_ - 1.5, 25.8, -9.0), (2.0 * s_ + 1.5, 26.8, -8.2), ice(3 + s_))
        m.box("head", f"bigode_{t}", (2.0 * s_ - 1.4, 22.2, -9.1), (2.0 * s_ + 1.4, 23.4, -8.3), ice(2))
        m.box("head", f"orelha_{t}", (3.6 * s_ - .45, 23.6, -5.8), (3.6 * s_ + .45, 26.0, -4.2), flat(SKIN, 2))
    m.box("head", "barba", (-3.0, 19.4, -8.9), (3.0, 22.4, -6.4), cloth(ICE, 3, hem=(2, 1, 0, 0, 1, 3), fold=False))
    for i, (x, y, ln) in enumerate(((-2.0, 19.8, 3.2), (.2, 19.7, 4.4), (2.1, 19.9, 2.6))):
        m.icicle("head", f"pg_barba{i}", x, y, -8.2, ln, 1.2)

    # braços grossos, punhos de lã branca e mãos grandes
    for s_, side, t in ((1, "right", "r"), (-1, "left", "l")):
        x = 8.0 * s_
        a, fa = f"{side}Arm", f"{side}Forearm"
        m.box(a, f"braco_{t}", (x - 2.4, 13.2, -2.8), (x + 2.4, 21.2, 2.0), coat(8 + s_))
        m.box(fa, f"antebraco_{t}", (x - 2.2, 8.6, -2.6), (x + 2.2, 14.6, 1.8), coat(10 + s_, frost=(1, 2, 1, 0)))
        m.box(fa, f"punho_{t}", (x - 2.55, 8.0, -2.95), (x + 2.55, 10.4, 2.15), flat(BONE, 2, frost=(1, 0, 1)))
        m.box(fa, f"mao_{t}", (x - 1.9, 5.2, -2.3), (x + 1.9, 8.6, 1.5), flat(SKIN, 2))

    # pernas curtas e botas enormes
    for s_, side, t in ((1, "right", "r"), (-1, "left", "l")):
        x = 3.4 * s_
        m.box(f"{side}Leg", f"coxa_{t}", (x - 2.4, 4.8, -2.4), (x + 2.4, 11.2, 2.4), cloth(WOOL, 3 + s_))
        m.box(f"{side}Shin", f"canela_{t}", (x - 2.2, .4, -2.2), (x + 2.2, 6.2, 2.2), cloth(WOOL, 8 + s_))
        m.box(f"{side}Shin", f"polaina_{t}", (x - 2.5, 1.2, -2.5), (x + 2.5, 3.8, 2.5),
              flat(BONE, 1, frost=(1, 2, 0, 1)))
        m.box(f"{side}Foot", f"bota_{t}", (x - 2.7, -1.7, -4.2), (x + 2.7, 1.6, 2.6), flat(FUR, 1, frost=(1, 0, 1, 1)))
        m.box(f"{side}Foot", f"sola_{t}", (x - 2.9, -1.8, -4.4), (x + 2.9, -.9, 2.8), flat(WOOD, 1))

    # porta de santuário (origem no centro)
    beam = flat(WOOD, 2, frost=(2, 1, 1, 3, 1, 2, 1, 1, 2))
    m.box("porta", "tabuas", (-7.0, -10.6, -.7), (7.0, 10.6, .7), planks, ppu=2)
    m.box("porta", "batente_topo", (-8.3, 10.0, -1.3), (8.3, 12.6, 1.3), ice_cap(beam))
    m.box("porta", "batente_base", (-8.3, -11.8, -1.3), (8.3, -9.8, 1.3), beam)
    for s_, t in ((1, "r"), (-1, "l")):
        m.box("porta", f"batente_{t}", (7.4 * s_ - 1.0, -10.6, -1.25), (7.4 * s_ + 1.0, 10.6, 1.25),
              flat(WOOD, 1, frost=(3, 2, 4, 2)))
        m.box("porta", f"gelo_quina_{t}", (7.6 * s_ - 1.2, 9.2, -1.55), (7.6 * s_ + 1.2, 13.0, 1.55), ice(2 + s_))
        m.box("porta", f"gancho_lan_{t}", (9.3 * s_ - 1.1, 2.6, -.4), (9.3 * s_ + 1.1, 3.4, .4), flat(IRON, 2))
        m.box("porta", f"lan_tampa_{t}", (10.0 * s_ - 1.4, .9, -1.4), (10.0 * s_ + 1.4, 2.8, 1.4), flat(IRON, 2, frost=(1, 0)))
        m.box("porta", f"lan_luz_{t}", (10.0 * s_ - 1.1, -1.9, -1.1), (10.0 * s_ + 1.1, .9, 1.1), glow)
        m.box("porta", f"lan_base_{t}", (10.0 * s_ - 1.4, -3.0, -1.4), (10.0 * s_ + 1.4, -1.9, 1.4), flat(IRON, 1))
    for i, y in enumerate((-5.4, 4.2)):
        m.box("porta", f"tira{i}", (-8.55, y - .9, -1.45), (8.55, y + .9, 1.45), flat(RED, 2))
    m.box("porta", "travessa", (-6.6, -1.0, -1.0), (6.6, .4, 1.0), flat(WOOD, 2))
    for i, (x, ln, z) in enumerate(((-5.4, 3.4, -.9), (-2.0, 2.2, .9), (2.6, 2.8, -.9), (5.6, 3.8, .9))):
        m.icicle("porta", f"pg_porta{i}", x, -11.7, z, ln * .85, 1.1)
    for i, (x, ln, z) in enumerate(((-4.0, 2.6, -1.4), (1.2, 1.8, 1.4), (4.4, 3.0, -1.4))):
        m.icicle("porta", f"pg_porta_t{i}", x, 10.1, z, ln, 1.0)

    # duas bengalas (punho na origem)
    for t, bone in (("r", "bengalaR"), ("l", "bengalaL")):
        m.box(bone, f"vara_{t}", (-.65, -11.2, -.65), (.65, 4.6, .65), flat(WOOD, 2, seam=False))
        m.box(bone, f"ponteira_{t}", (-.85, -11.2, -.85), (.85, -9.8, .85), flat(IRON, 2))
        m.box(bone, f"castao_{t}", (-1.0, 4.4, -1.0), (1.0, 6.4, 1.0), flat(WOOD, 1, frost=(1, 1)))
        m.box(bone, f"nozinho_{t}", (-.85, 1.8, -.85), (.85, 2.8, .85), flat(RED, 1))

    TILT, MOUNT = -10.0, (0, 24.5, 7.4)
    P0 = base_params(lean=27, head=(4, 0, 0), hr=(1.4, -6.6, -6.2), hl=(-1.4, -6.6, -6.2),
                     er=(.6, -.3, 1.0), el=(-.6, -.3, 1.0), fr=(.3, 0, -1.6), fl=(-.3, 0, 1.6),
                     wr=(-.02, 1, .03), wl=(.02, 1, .03), door=(0, 26.4, .8), drx=-37.0, mount=1.0, grab=0.0,
                     grip=(7.2, -7.0, -1.8), strap=0.0)

    def door_frame(rg, pose, P, Mr):
        k = P["mount"]
        mw = m.point(pose, "body", MOUNT)
        fw = add(mv(Mr, P["door"]), m.world(pose)["root"][1])
        W = lerp(fw, mw, k)
        rx = P["drx"] + (TILT - P["lean"] - P["drx"]) * k
        M = mmul(Mr, euler((rx, P["twist"] * k, P["roll"] * k)))
        return M, W

    def extra(rg, pose, P, ctx, prev, stage):
        Mr = m.world(pose)["root"][0]
        if stage == "pre":
            M, W = door_frame(rg, pose, P, Mr)
            ctx["door"] = (M, W)
            gx, gy, gz = P["grip"]
            for s_, side in ((1, "right"), (-1, "left")):
                ctx[side] = (add(W, mv(M, (gx * s_, gy, gz))), P["grab"])
            return
        panels(rg, pose, P, ctx, prev, .8, .7)
        M, W = ctx["door"]
        rg.place(pose, "porta", M, W, prev)
        for s_, side, bone, ax in ((1, "right", "bengalaR", "wr"), (-1, "left", "bengalaL", "wl")):
            k = P["strap"]
            hand = add(ctx[f"hand_{side}"], mul(ctx[f"farm_{side}"], -1.2))
            tied = m.point(pose, "body", (7.4 * s_, 17.0, 3.4))
            up = m.world(pose)["body"][0]
            axis = lerp(unit(mv(Mr, P[ax])), mv(up, unit((.22 * s_, 1, .1))), k)
            rg.place(pose, bone, M_axis(axis, mv(Mr, (0, 0, -1))), lerp(hand, tied, k), prev)

    stance(rig, P0, extra, ("porta", "bengalaR", "bengalaL"))

    def idle(t):
        a = math.sin(2 * math.pi * t / 3.4)
        return {**P0, "lean": P0["lean"] + .7 * a, "head": (4 - .5 * a, 0, 0), "sway": .6 * a,
                "hr": add(P0["hr"], (0, -.12 * a, 0)), "hl": add(P0["hl"], (0, -.12 * a, 0))}

    def move(t):
        T = 1.2
        g, s_, c = walk(P0, t, T, 10.4, 2.0, .63)
        w = 2 * math.pi * t / T
        return {**P0, **g, "off": (1.25 * s_, -.9 + .45 * c, 0), "lean": 30 + 2 * c, "roll": -5.5 * s_,
                "twist": 5 * s_, "head": (4, -2 * s_, 3 * s_),
                "hr": (1.4, -6.3 + 1.3 * max(0, -math.cos(w)), -6.0 + 3.2 * math.sin(w)),
                "hl": (-1.4, -6.3 + 1.3 * max(0, math.cos(w)), -6.0 - 3.2 * math.sin(w)), "sway": 4 * c}

    stp = dict(fr=(.8, 0, -3.4), fl=(-.8, 0, 3.0), strap=1.0)
    reach = dict(stp, off=(0, -1.0, .6), lean=20, grab=1.0, mount=.55, door=(0, 34, 7), drx=-20.0,
                 grip=(7.2, -8.0, -1.8), head=(12, 0, 0), er=(1, .3, -.6), el=(-1, .3, -.6))
    high = dict(stp, off=(0, -.6, 1.0), lean=4, grab=1.0, mount=0.0, door=(0, 38.5, 1.0), drx=8.0,
                grip=(7.4, -9.4, -1.6), head=(-4, 0, 0), er=(1, 0, -1), el=(-1, 0, -1))
    high2 = dict(high, lean=-4, door=(0, 39.0, 3.0), drx=16.0, off=(0, -.3, 1.6))
    mid = dict(stp, off=(0, -1.4, -.8), lean=26, grab=1.0, mount=0.0, door=(0, 29, -18.5), drx=-52.0,
               grip=(7.4, -9.4, -1.6), head=(-2, 0, 0), er=(.6, -1, -.1), el=(-.6, -1, -.1), fr=(.8, 0, -5.0))
    SLAM = dict(stp, fr=(.8, 0, -5.6), off=(0, -2.1, -2.6), lean=55, grab=1.0, mount=0.0, door=(0, 1.6, -19.0),
                drx=-90.0, grip=(7.4, -8.6, 1.8), head=(-10, 0, 0), er=(.6, -.6, .8), el=(-.6, -.6, .8))
    bounce = dict(SLAM, door=(0, 2.4, -19.0), drx=-87.0, lean=52)
    tired = dict(SLAM, lean=60, off=(0, -2.4, -2.6), head=(8, 0, 0))
    lift = dict(stp, off=(0, -1.6, -.6), lean=30, grab=1.0, mount=0.0, door=(0, 33, -9), drx=-40.0,
                grip=(7.4, -9.0, -1.4), head=(6, 0, 0), er=(.7, -1, -.2), el=(-.7, -1, -.2))
    back = dict(stp, lean=22, grab=.6, mount=.8, door=(0, 34, 5), drx=-22.0, head=(12, 0, 0),
                er=(1, .3, -.6), el=(-1, .3, -.6), strap=.7)

    wall = dict(fr=(1.4, 0, -3.0), fl=(-1.4, 0, 3.6), off=(0, -2.4, .6), lean=18, grab=1.0, strap=1.0, mount=0.0,
                door=(0, 15.2, -11.5), drx=0.0, grip=(7.8, .0, 1.9), head=(6, 0, 0),
                er=(.6, -1, 0), el=(-.6, -1, 0))
    over = dict(fr=(1.0, 0, -2.6), fl=(-1.0, 0, 2.6), off=(0, -1.4, .4), lean=18, grab=1.0, strap=1.0, mount=0.0,
                door=(0, 36.0, -5.0), drx=-30.0, grip=(7.6, -8.6, .2), head=(10, 0, 0),
                er=(1, 0, -1), el=(-1, 0, -1))
    high_front = dict(over, door=(0, 26.0, -13.0), drx=-20.0, grip=(7.8, -4.0, 1.9), off=(0, -2.0, .5))
    guard_in = [(0, {}, "lin"), (.1, dict(over, door=(0, 33, 6), drx=-30.0, strap=.8), "io"),
                (.2, over, "lin"), (.3, high_front, "in"), (.4, wall, "out")]

    def guard(t):
        a = math.sin(2 * math.pi * t / 2.0)
        return keyed(P0, [(0, dict(wall, lean=18 + 1.2 * a, door=(0, 15.2 + .15 * a, -11.5), sway=.5 * a), "lin")], 0)

    guard_out = [(0, wall, "lin"), (.1, high_front, "io"), (.2, over, "lin"),
                 (.3, dict(over, door=(0, 33, 6), drx=-30.0, strap=.8), "io"), (.4, {}, "io")]

    hit = [(0, {}, "lin"), (.09, dict(lean=17, twist=6, head=(-14, 5, 3), off=(0, -.5, 1.0), sway=-5), "out"),
           (.19, dict(lean=23, twist=3, head=(-6, 3, 2), off=(0, -.6, .7)), "io"), (.35, {}, "io")]
    death = [(0, {}, "lin"),
             (.2, dict(lean=14, head=(-18, 0, 8), off=(0, -.6, 1.0), strap=0, wr=(.4, 1, 0), wl=(-.4, 1, 0),
                       hr=(5, -6, -2), hl=(-5, -6, -2)), "out"),
             (.55, dict(lean=34, head=(18, 0, -4), off=(0, -5.0, -.6), fr=(.8, 0, 2.6), fl=(-.8, 0, 3.6),
                        frp=-35, flp=-40, mount=.5, door=(0, 24, 14), drx=10.0, wr=(1, .5, -.3), wl=(-1, .5, -.3),
                        hr=(4, -8, -4), hl=(-4, -8, -4)), "in"),
             (.9, dict(lean=58, head=(24, 8, 0), off=(0, -6.6, -2.0), fr=(1.6, 0, 3.6), fl=(-1.6, 0, 4.6),
                       frp=-60, flp=-60, mount=0, door=(1.0, 2.0, 19.0), drx=90.0, hr=(5, -9, -5), hl=(-5, -9, -5),
                       wr=(1, .02, -.5), wl=(-1, .02, -.5)), "in"),
             (1.2, dict(lean=64, head=(28, 12, 0), off=(0, -7.0, -2.4), fr=(1.6, 0, 3.8), fl=(-1.6, 0, 4.8),
                        frp=-64, flp=-64, mount=0, door=(1.0, 1.6, 19.0), drx=90.0, hr=(5, -9, -5),
                        hl=(-5, -9, -5), wr=(1, 0, -.5), wl=(-1, 0, -.5)), "out")]

    clips(m, rig, P0, extra, [
        ("idle", 3.4, "loop", idle, None, False), ("move", 1.2, "loop", move, None, False),
        ("windup", .9, "hold", [(0, {}, "lin"), (.28, reach, "io"), (.62, high, "io"), (.9, high2, "io")], None, False),
        ("attack", .35, "hold", [(0, high2, "lin"), (.1, mid, "in"), (.18, SLAM, "lin"), (.24, bounce, "out"),
                                 (.35, SLAM, "in")], "windup", False),
        ("recovery", .9, "once", [(0, SLAM, "lin"), (.34, tired, "io"), (.55, lift, "io"), (.72, back, "lin"),
                                  (.9, {}, "io")], "attack", False),
        ("guard_in", .4, "hold", guard_in, None, False), ("guard", 2.0, "loop", guard, "guard_in", False),
        ("guard_out", .4, "once", guard_out, "guard", False),
        ("hit", .35, "once", hit, None, False),
        ("death", 1.2, "hold", death, None, True)])
    return m, P0, extra, rig


# ================================================================ 4. GUIA
def guia():
    m = Model("procissao_guia")
    d = dict(waist=17.0, neck=(0, 26.4, 0), shoulder=(5.4, 25.2, 0), upper=7.0, fore=7.0, hip=16.0, hipx=2.2,
             thigh=7.6, shin=7.6, spread=.6, ankle=1.6)
    rig = Rig(m, d)
    m.bone("skirtF", "body", (0, 17.4, -2.6))
    m.bone("skirtB", "body", (0, 17.4, 2.6))
    m.bone("skirtS", "body", (0, 17.4, 0))
    m.bone("aro", "body", (0, 32.6, 3.4))
    m.bone("fita1", "body", (-5.6, 19.0, 1.0))
    m.bone("fita2", "fita1", (-7.0, 13.6, 1.2))
    m.bone("fita3", "fita2", (-8.0, 8.4, 1.4))
    m.bone("cajado", "root", (0, 0, 0))
    m.bone("sino", "root", (0, 0, 0))

    def tip_glow(f, u, v, W, H):
        return (hexc(GLOW[2]), True) if v >= H - 1 and f != "up" else icicle_mat(f, u, v, W, H)

    drip = (3, 2, 2, 4, 6, 3, 2, 5, 2, 3, 7, 4, 2, 2, 5, 3)
    m.box("body", "bacia", (-4.2, 14.4, -2.6), (4.2, 18.4, 2.6), cloth(WOOL, 1))
    m.box("body", "tronco", (-4.0, 18.0, -2.5), (4.0, 22.6, 2.5), cloth(WOOL, 4))
    m.box("body", "peito", (-4.9, 21.8, -2.9), (4.9, 26.6, 2.9), cloth(WOOL, 2))
    m.box("body", "cinto", (-4.35, 17.6, -2.95), (4.35, 19.0, 2.95), flat(RED, 2))
    m.box("body", "gola", (-4.4, 25.4, -3.4), (4.4, 27.4, 3.4), cloth(BONE, 2, frost=(1, 0, 2, 1, 0, 1)))
    m.box("body", "corda", (-3.6, 24.4, -4.2), (3.6, 25.8, -3.3), flat(WOOD, 3, frost=(1, 0, 0, 1)))
    for s_, t in ((1, "r"), (-1, "l")):
        m.cbox("body", f"corda_{t}", (3.9 * s_, 25.9, -3.5), (1.3, 3.2, 1.2), flat(WOOD, 2), rot=[0, 0, -35 * s_])
        m.cbox("body", f"romeira_{t}", (4.6 * s_, 25.2, 0), (4.6, 2.8, 7.2),
               cloth(BONE, 3 + s_, hem=(0, 2, 1, 0, 3, 1), frost=(2, 1, 1, 2, 1, 3, 1, 1)), rot=[0, 0, -14 * s_])
        m.icicle("body", f"pg_romeira_{t}a", 6.2 * s_, 23.4, -2.6, 3.4, 1.0)
        m.icicle("body", f"pg_romeira_{t}b", 4.6 * s_, 23.8, -3.4, 2.2, .9)
        # estola: duas faixas branco-osso até quase o chão
        m.box("body", f"estola_{t}", (2.3 * s_ - .95, 17.0, -3.45), (2.3 * s_ + .95, 25.8, -2.95),
              cloth(BONE, 4 + s_, frost=(1, 2, 1, 1)))
        m.box("skirtF", f"estola_baixo_{t}", (2.35 * s_ - .95, 5.0, -4.3), (2.35 * s_ + .95, 17.6, -3.75),
              cloth(BONE, 4 + s_, hem=(2, 0, 1, 3), trim=("6f6a55", "86bbd4", "bfe3f1", "f2fcff")))

    # manto em sino: três degraus, o de baixo com barra de gelo
    for bone, z0, z1, tag in (("skirtF", -3.3, -2.6, "f"), ("skirtB", 2.6, 3.3, "b")):
        sg = -1 if tag == "f" else 1
        m.box(bone, f"manto_a_{tag}", (-4.4, 10.4, z0), (4.4, 17.8, z1), cloth(WOOL, 3 if tag == "f" else 8))
        za, zb = sorted((z0 if sg > 0 else z1, (z1 if sg > 0 else z0) + sg * 1.3))
        m.box(bone, f"manto_b_{tag}", (-6.0, 4.8, za), (6.0, 11.2, zb),
              cloth(WOOL, 5 if tag == "f" else 2, hem=(0, 1, 0, 0, 2, 1), frost=(2, 1, 3, 1, 1, 2, 4, 1)))
        za, zb = sorted(((z1 if sg > 0 else z0) + sg * 1.2, (z1 if sg > 0 else z0) + sg * 2.8))
        m.box(bone, f"manto_c_{tag}", (-7.4, 1.4, za), (7.4, 6.0, zb),
              cloth(WOOL, 9 if tag == "f" else 6, frost=drip, hem=(0, 0, 1, 0, 0, 0, 2)))
        for i, (x, w, h) in enumerate(((-5.9, 3.4, 3.4), (-2.3, 3.8, 2.2), (1.6, 3.2, 3.9), (5.6, 3.8, 2.6))):
            zc = (za + zb) / 2 + sg * .35
            m.box(bone, f"barra_{tag}{i}", (x - w / 2, .9, zc - .8), (x + w / 2, .9 + h, zc + .8), ice(i))
    for s_, t in ((1, "r"), (-1, "l")):
        for k, (x, y0, y1, hw) in enumerate(((4.45, 10.4, 17.8, 2.9), (5.9, 4.8, 11.2, 4.4), (7.3, 1.4, 6.0, 5.9))):
            m.box("skirtS", f"manto_lado_{t}{k}", (x * s_ - .4, y0, -hw), (x * s_ + .4, y1, hw),
                  cloth(WOOL, k * 3 + s_ + 2, frost=drip if k == 2 else (1, 2, 1, 1) if k == 1 else None))
        m.box("skirtS", f"barra_lado_{t}", (7.8 * s_ - 1.1, .9, -4.6), (7.8 * s_ + 1.1, 3.8, -.4), ice(2))
        m.box("skirtS", f"barra_lado2_{t}", (7.6 * s_ - 1.0, .9, 1.0), (7.6 * s_ + 1.0, 4.8, 5.2), ice(3))
        m.box("skirtS", f"aba_clara_{t}", (5.0 * s_ - .45, 9.0, -.2), (5.0 * s_ + .45, 17.0, 3.0),
              cloth(BONE, 6 + s_, hem=(1, 3, 0, 4, 2), trim=("6f6a55", "86bbd4", "bfe3f1", "f2fcff")))

    # capuz e rosto tomado de pingentes
    face_rows = [
        "............",
        "............",
        "............",
        "............",
        "..GG....GG..",
        "..kk....kk..",
        "............",
        "....kkkk....",
        "............",
        "............"]
    dark = flat(("0d1a22", "152834", "1e3644", "2a4756"), 2)
    m.box("head", "rosto", (-3.0, 27.0, -2.8), (3.0, 33.4, 2.4),
          per(dark, north=face(face_rows, {"k": "060c10", "G": "8fe6ff"}, dark, "G")))
    hood = cloth(WOOL, 5, frost=(2, 3, 2, 1, 2, 4, 2, 3))
    m.box("head", "capuz_topo", (-4.2, 33.2, -3.9), (4.2, 34.9, 3.2), ice_cap(hood))
    m.box("head", "capuz_bico", (-2.6, 34.7, -2.2), (2.6, 36.0, 2.4), ice_cap(hood))
    for s_, t in ((1, "r"), (-1, "l")):
        m.box("head", f"capuz_lado_{t}", (3.55 * s_ - .65, 26.4, -3.7), (3.55 * s_ + .65, 33.4, 2.6),
              cloth(WOOL, 6 + s_, frost=(3, 5, 2, 4, 2, 6, 3)))
    m.box("head", "capuz_nuca", (-3.8, 26.2, 2.0), (3.8, 33.4, 3.2),
          per(cloth(WOOL, 1), south=cloth(WOOL, 1, frost=(3, 2, 2, 4, 2, 1, 3, 5, 3, 2))))
    for i, (x, ln, w) in enumerate(((-2.7, 6.0, 1.0), (-1.9, 2.6, .7), (-.3, 7.4, 1.1), (.55, 3.0, .7),
                                    (2.0, 2.4, .7), (2.8, 5.4, 1.0))):
        top = 33.4
        m.icicle("head", f"pg_rosto{i}", x, top, -3.4 - .15 * (i % 2), ln, w)

    # aro de madeira atrás da cabeça
    wood = flat(WOOD, 3, frost=(1, 1, 0, 2, 1, 0))
    R, cy, z = 7.9, 32.2, 3.9
    n = 12
    seg = 2 * R * math.tan(math.pi / n) + .5
    for i in range(n):
        a = 2 * math.pi * i / n
        c = (R * math.sin(a), cy + R * math.cos(a), z + (.06 if i % 2 else -.06))
        m.cbox("aro", f"aro{i}", c, (seg, 1.8, 1.4), wood if i in (0, 1, n - 1) else flat(WOOD, 2 + (i % 2)),
               rot=[0, 0, round(-math.degrees(a), 2)])
    m.box("aro", "aro_haste", (-.8, 24.0, 3.2), (.8, 26.2, 4.2), flat(WOOD, 1))
    for i, (x, ln) in enumerate(((-4.6, 2.4), (-2.8, 4.0), (-.9, 2.0), (1.1, 4.6), (3.0, 2.6), (4.7, 3.2))):
        y = cy + math.sqrt((R - .7) ** 2 - x * x)
        m.icicle("aro", f"pg_aro{i}", x, y + .3, 3.9, ln, .9)
        m.cubes[-1]["paint"] = tip_glow

    # fita vermelha comprida do lado esquerdo
    m.box("fita1", "fita_a", (-7.0, 13.2, .7), (-4.6, 19.2, 1.5), cloth(RED, 1))
    m.box("fita2", "fita_b", (-8.3, 8.0, .9), (-6.2, 14.0, 1.7), cloth(RED, 4))
    m.box("fita3", "fita_c", (-9.2, 3.0, 1.1), (-7.4, 8.8, 1.9), cloth(RED, 7, hem=(3, 1, 0)))

    # mangas largas, mãos
    for s_, side, t in ((1, "right", "r"), (-1, "left", "l")):
        x = 5.4 * s_
        a, fa = f"{side}Arm", f"{side}Forearm"
        m.box(a, f"manga_{t}", (x - 1.6, 17.8, -1.7), (x + 1.6, 25.8, 1.7), cloth(WOOL, 9 + s_, frost=(3, 2, 4, 2, 3, 5, 2)))
        m.box(fa, f"boca_manga_{t}", (x - 2.0, 13.0, -2.1), (x + 2.0, 19.0, 2.1),
              cloth(WOOL, 11 + s_, hem=(0, 1, 2, 3, 1), trim=BONE))
        m.box(fa, f"mao_{t}", (x - 1.15, 10.2, -1.25), (x + 1.15, 12.8, 1.05), flat(SKIN, 2))
        m.icicle(fa, f"pg_manga_{t}", x + 1.4 * s_, 14.4, .8, 3.0, .9)
    for s_, side, t in ((1, "right", "r"), (-1, "left", "l")):
        x = 2.2 * s_
        m.box(f"{side}Leg", f"perna_{t}", (x - 1.5, 8.0, -1.5), (x + 1.5, 16.2, 1.5), cloth(WOOL, 2))
        m.box(f"{side}Shin", f"canela_{t}", (x - 1.35, 1.0, -1.35), (x + 1.35, 8.8, 1.35), cloth(WOOL, 7))
        m.box(f"{side}Foot", f"pe_{t}", (x - 1.5, -.8, -3.2), (x + 1.5, 1.3, 1.5), flat(FUR, 1, frost=(1, 0, 1)))

    # cajado: punho na origem, sino num braço para +X, ponta de gelo embaixo
    m.box("cajado", "haste", (-.65, -12.6, -.65), (.65, 18.4, .65), flat(WOOD, 2, seam=False))
    m.box("cajado", "ponta_gelo_a", (-.9, -14.4, -.9), (.9, -12.4, .9), ice(1))
    m.box("cajado", "ponta_gelo_b", (-.5, -16.6, -.5), (.5, -14.2, .5), per(edged(ice(2)), down=glow))
    m.box("cajado", "no_meio", (-.95, 7.0, -.95), (.95, 8.6, .95), flat(RED, 2))
    m.box("cajado", "braco_sino", (-.6, 17.4, -.6), (4.4, 18.8, .6), flat(WOOD, 2, frost=(1, 1, 0)))
    m.box("cajado", "mao_francesa", (.6, 15.4, -.45), (2.2, 17.6, .45), flat(WOOD, 1))
    m.box("cajado", "topo_cajado", (-.9, 18.6, -.9), (.9, 20.6, .9), ice_cap(flat(WOOD, 2)))
    m.icicle("cajado", "pg_braco", 1.4, 17.4, 0, 2.4, .8)

    # sino de gelo (suspensão na origem): três degraus e aro grosso
    def rim(f, u, v, W, H):
        if f == "down":
            return (hexc(GLOW[1]), True) if 1 < u < W - 2 and 1 < v < H - 2 else hexc(ICE[0])
        if v == H - 1:
            return (hexc(GLOW[2]), True)
        return ice(1)(f, u, v, W, H)
    m.box("sino", "argola_s", (-.5, -1.0, -.35), (.5, .5, .35), flat(IRON, 2))
    m.box("sino", "coroa_s", (-1.3, -2.2, -1.3), (1.3, -.8, 1.3), ice_cap(ice(2)))
    m.box("sino", "corpo_s", (-1.8, -4.6, -1.8), (1.8, -2.0, 1.8), ice(0))
    m.box("sino", "saia_s", (-2.3, -5.6, -2.3), (2.3, -4.4, 2.3), ice(2))
    m.box("sino", "aro_s", (-2.8, -6.8, -2.8), (2.8, -5.4, 2.8), rim)
    m.box("sino", "badalo", (-.6, -7.8, -.6), (.6, -6.6, .6), glow)

    P0 = base_params(lean=4, head=(5, 0, 0), hr=(3.4, -9.0, -3.8), hl=(-1.6, -10.6, -2.6),
                     er=(1.0, -.2, .6), el=(-1.0, -.2, .6), fr=(.4, 0, -1.4), fl=(-.4, 0, 1.2),
                     wr=(.02, 1, -.01), we=(0, 0, -1), bell=(0.0, 0.0), two=0.0, grip=-6.0, ribbon=0.0)

    def extra(rg, pose, P, ctx, prev, stage):
        Mr = m.world(pose)["root"][0]
        if stage == "pre":
            return
        panels(rg, pose, P, ctx, prev, .4, .4)
        rg.local(pose, "skirtS", mmul(Mr, euler((0, 0, 0))), prev)
        sw = P["sway"]
        for n in ("skirtF", "skirtB", "skirtS", "fita1"):  # manto e fita não entram no chão quando ele agacha
            pose.setdefault(n, {})["p"] = [0, max(0, -P["off"][1]) * .95, 0]
        rg.local(pose, "fita1", mmul(Mr, euler((-6 - P["ribbon"], 0, -13 - sw))), prev)
        rg.local(pose, "fita2", mmul(Mr, euler((-8 - P["ribbon"] * 1.6, 0, -11 - sw * 1.8))), prev)
        rg.local(pose, "fita3", mmul(Mr, euler((-6 - P["ribbon"] * 2.0, 0, -7 - sw * 2.4))), prev)
        W = add(ctx["hand_right"], mul(ctx["farm_right"], -1.0))
        M = M_axis(mv(Mr, P["wr"]), mv(Mr, P["we"]))
        rg.place(pose, "cajado", M, W, prev)
        hook = add(W, mv(M, (3.8, 17.6, 0)))
        bx, bz = P["bell"]
        rg.place(pose, "sino", mmul(Mr, euler((bx, 0, bz))), hook, prev)

    # a mão esquerda pega a haste quando `two` > 0: resolve em duas passagens
    def extra2(rg, pose, P, ctx, prev, stage):
        if stage == "pre" and P["two"] > 1e-6:
            tmp = {k: {c: list(x) for c, x in v.items()} for k, v in pose.items()}
            keep = dict(prev)
            sh = m.point(tmp, "rightArm", m.bones["rightArm"]["pivot"])
            Mr = m.world(tmp)["root"][0]
            end, axis, _ = rg.limb(tmp, "rightArm", "rightForearm", sh, add(sh, mv(Mr, P["hr"])), d["upper"],
                                   d["fore"], unit(mv(Mr, P["er"])), -1, keep)
            W = add(end, mul(axis, -1.0))
            ctx["left"] = (add(W, mul(unit(mv(Mr, P["wr"])), P["grip"])), P["two"])
            return
        extra(rg, pose, P, ctx, prev, stage)

    stance(rig, P0, extra2, ("cajado", "sino"))

    def idle(t):
        a = math.sin(2 * math.pi * t / 3.6)
        b = math.sin(2 * math.pi * t / 3.6 - 1.4)
        return {**P0, "lean": P0["lean"] + .6 * a, "head": (5 - .5 * a, 0, 0), "bell": (2.0 * b, 3.0 * b),
                "sway": 1.2 * b, "hl": add(P0["hl"], (0, .2 * a, 0))}

    def move(t):
        T, stride, duty = 1.1, 13.2, .62
        g, s_, c = walk(P0, t, T, stride, 2.4, duty)
        w = 2 * math.pi * t / T
        P = {**P0, **g, "off": (.5 * s_, -1.45 + .4 * c, 0), "lean": 10 + 2 * c, "twist": 5 * s_,
             "roll": -2.5 * s_, "head": (8, -3 * s_, 0), "hl": (-1.8, -10.4, -2.4 + 3.6 * s_),
             "bell": (15 * math.sin(2 * w - 1.0), 10 * math.sin(w - .8)), "sway": 4.5 * s_, "ribbon": 22 + 5 * c}
        # a ponta do cajado anda para trás junto com o chão e volta pelo alto
        zc, lift, _ = gait(t / T + .5, stride, 2.6, duty)
        tip = [9.4, .15 + lift, -6.4 + zc]
        hand_z = -6.4 + .42 * zc
        axis = unit((-.02, 1, (hand_z - tip[2]) / 17.0))
        P["wr"] = tuple(axis)
        hr = [3.4, -7.6, -4.4]
        for _ in range(5):
            P["hr"] = tuple(hr)
            pose, ctx = solve(rig, P, {}, extra2)
            sh = m.point(pose, "rightArm", m.bones["rightArm"]["pivot"])
            want = add(add(tip, mul(axis, 16.6)), ctx["farm_right"])
            hr = sub(want, sh)
        P["hr"] = tuple(hr)
        return P

    stp = dict(fr=(1.0, 0, -3.0), fl=(-1.0, 0, 3.0))
    # varrida: cajado deitado para o lado direito, sino longe
    w1 = dict(stp, off=(.8, -1.0, .6), lean=6, twist=-52, head=(4, 34, 0), hr=(9.4, -1.6, 4.6), er=(.3, -1, .4),
              wr=(.88, .03, .47), we=(.47, 0, -.88), two=1.0, grip=-7.0, el=(-.2, -1, -.4), bell=(0, -22), ribbon=6)
    W1 = dict(w1, twist=-58, hr=(9.8, -1.2, 5.6), wr=(.85, .05, .52))
    mid = dict(stp, off=(.2, -2.4, -1.4), lean=20, twist=-12, head=(6, 8, 0), hr=(7.0, -6.4, -7.4), er=(.8, -.7, .3),
               wr=(.75, .04, -.66), we=(-.66, 0, -.75), two=1.0, grip=-7.0, el=(-.6, -1, 0), bell=(10, -28))
    HIT = dict(stp, fr=(1.0, 0, -4.8), off=(-.2, -2.8, -2.6), lean=27, twist=16, head=(4, -8, 0),
               hr=(-1.0, -7.4, -11.0), er=(1, -.5, .2), wr=(-.12, .02, -1), we=(-1, 0, .12), two=1.0, grip=-7.0,
               el=(-1, -.6, .2), bell=(24, -14), ribbon=18, sway=-6)
    END = dict(HIT, off=(-.6, -2.8, -2.2), lean=28, twist=34, head=(6, -24, 0), hr=(-8.0, -8.6, -7.4),
               wr=(-.94, -.04, -.34), we=(-.34, 0, .94), bell=(8, 26), sway=-10)
    low = dict(END, off=(-.4, -3.4, -1.6), lean=34, twist=24, head=(22, -12, 0), hr=(-6.4, -6.4, -6.2),
               wr=(-.94, -.04, -.34), bell=(-6, -18), sway=2, ribbon=4)

    # estocada: cajado deitado sobre o ombro direito, ponta para a frente
    j1 = dict(fr=(1.4, 0, 4.2), fl=(-.8, 0, -6.0), off=(.6, -4.4, 1.0), lean=14, twist=-62, head=(2, 6, 0),
              hr=(3.4, -3.6, -3.6), er=(1, -.2, .7), wr=(.13, -.19, .97), we=(-.99, 0, .13), two=0.0,
              hl=(-5.2, -1.2, -10.0), el=(-1, -.8, .1), bell=(-12, 4), ribbon=4)
    J1 = dict(j1, off=(.7, -4.8, 1.4), hr=(3.5, -3.7, -2.8), twist=-66)
    JAB = dict(fr=(1.0, 0, -5.4), fl=(-1.0, 0, 3.8), off=(-.2, -2.8, -3.6), lean=30, twist=24, head=(-4, -16, 0),
               hr=(-1.2, -3.4, -12.8), er=(1, -.6, .2), wr=(.02, .02, 1), we=(0, 1, 0), two=0.0,
               hl=(-7.4, -7.4, 4.0), el=(-1, .1, .5), bell=(30, 0), ribbon=24)

    # sino: cajado erguido a prumo acima do aro, com as duas mãos
    U = dict(fr=(2.2, 0, -1.0), fl=(-2.2, 0, 1.0), off=(0, -.8, .4), lean=-6, head=(-14, 0, 0),
             hr=(-2.6, 10.6, -6.4), er=(1, -.3, .2), wr=(0, 1, .04), we=(0, 0, -1), two=1.0, grip=-6.0,
             el=(-1, -.3, .2), ribbon=10)

    def special_windup(t):
        P = keyed(P0, [(0, {}, "lin"), (.18, dict(off=(0, -2.4, 0), lean=14, head=(16, 0, 0), two=1.0,
                                                  hr=(-1.0, -7.0, -8.0), bell=(10, 0)), "io"),
                       (.66, U, "io"), (1.4, dict(U, lean=-9, off=(0, -.4, .8), hr=(-2.6, 11.2, -5.4)), "io")], t)
        if t > .4:
            k = min(1, (t - .4) / .5)
            P = {**P, "bell": (0, 46 * k * math.sin(2 * math.pi * (t - .4) / .5)),
                 "sway": 3 * math.sin(2 * math.pi * t / .5)}
        return P

    UE = special_windup(1.4)
    UEo = {k: v for k, v in UE.items() if v != P0[k]}
    STRIKE = dict(fr=(2.4, 0, -3.6), fl=(-2.4, 0, 2.4), off=(0, -4.6, -1.0), lean=26, head=(10, 0, 0),
                  hr=(-3.0, -2.2, -9.6), er=(1, -.6, .1), wr=(0, 1, -.05), we=(0, 0, -1), two=1.0, grip=-5.0,
                  el=(-1, -.6, .1), bell=(0, 52), ribbon=26, sway=7)

    def ring(base, t, amp, per_=.34):
        return {**base, "bell": (0, amp * math.sin(2 * math.pi * t / per_ + math.pi / 2))}

    def special_attack(t):
        P = keyed(P0, [(0, UEo, "lin"), (.1, STRIKE, "in"), (.4, dict(STRIKE, off=(0, -4.9, -1.0), lean=28), "out")], t)
        if t > .1:
            P = ring(P, t - .1, 52 - 60 * (t - .1))
        return P

    SE = special_attack(.4)
    SEo = {k: v for k, v in SE.items() if v != P0[k]}
    SPENT = dict(STRIKE, off=(0, -5.4, -1.0), lean=38, head=(26, 0, 6), hr=(-3.0, -2.4, -9.4), ribbon=2, sway=0)

    def special_recovery(t):
        P = keyed(P0, [(0, SEo, "lin"), (.3, SPENT, "out"), (.72, dict(SPENT, lean=35, head=(20, 0, -5)), "io"),
                       (1.1, {}, "io")], t)
        if t < .8:
            k = (1 - t / .8) ** 1.5
            P = {**P, "bell": (0, SE["bell"][1] * k * math.cos(2 * math.pi * t / .4))}
        return P

    hit = [(0, {}, "lin"), (.09, dict(lean=-7, twist=8, head=(-14, 6, 5), off=(0, -.6, 1.2), bell=(-24, 14),
                                      sway=-6, ribbon=-4), "out"),
           (.2, dict(lean=-2, twist=5, head=(-6, 3, 2), off=(0, -.6, .8), bell=(16, -8), sway=3), "io"),
           (.35, {}, "io")]
    death = [(0, {}, "lin"),
             (.2, dict(lean=-9, head=(-24, 0, 8), off=(0, -.6, 1.0), hr=(6, -4, -2), hl=(-6, -4, -1),
                       wr=(.4, 1, 0), bell=(-20, 34), ribbon=8), "out"),
             (.6, dict(lean=12, head=(26, 0, -10), off=(0, -8.6, -.6), fr=(.6, 0, 3.0), fl=(-.6, 0, 4.6),
                       frp=-55, flp=-55, hr=(6, -9, -4), hl=(-4, -10, -4), wr=(.85, .55, -.2), bell=(14, -30),
                       ribbon=26), "in"),
             (.95, dict(lean=58, head=(26, 14, 0), off=(0, -10.6, -3.4), fr=(1.4, 0, 4.4), fl=(-1.4, 0, 5.8),
                        frp=-70, flp=-70, hr=(7.5, -6, -8), hl=(-7, -7, -7), er=(1, .4, .2), el=(-1, .4, .2),
                        wr=(1, .02, -.4), we=(0, 1, 0), bell=(0, -70), ribbon=40), "in"),
             (1.2, dict(lean=70, head=(30, 22, 0), off=(0, -11.4, -4.0), fr=(1.4, 0, 4.6), fl=(-1.4, 0, 6.0),
                        frp=-74, flp=-74, hr=(8, -6, -8), hl=(-7.5, -7, -7), er=(1, .4, .2), el=(-1, .4, .2),
                        wr=(1, 0, -.45), we=(0, 1, 0), bell=(0, -80), ribbon=30), "out")]

    clips(m, rig, P0, extra2, [
        ("idle", 3.6, "loop", idle, None, False), ("move", 1.1, "loop", move, None, False),
        ("windup", .9, "hold", [(0, {}, "lin"), (.55, w1, "io"),
                                 (.9, W1, "io")], None, False),
        ("attack", .35, "hold", [(0, W1, "lin"), (.09, mid, "in"),
                                  (.18, HIT, "lin"), (.23, HIT, "lin"), (.35, END, "out")], "windup", False),
        ("recovery", .8, "once", [(0, END, "lin"), (.26, low, "out"), (.5, dict(low, head=(26, -8, 0)), "io"),
                                   (.8, {}, "io")], "attack", False),
        ("swipe_windup", .5, "hold", [(0, {}, "lin"), (.34, j1, "io"),
                                       (.5, J1, "io")], None, False),
        ("swipe_attack", .35, "hold", [(0, J1, "lin"),
                                        (.15, JAB, "in"), (.24, JAB, "lin"),
                                        (.35, END, "io")], "swipe_windup", False),
        ("special_windup", 1.4, "hold", special_windup, None, False),
        ("special_attack", .4, "hold", special_attack, "special_windup", False),
        ("special_recovery", 1.1, "once", special_recovery, "special_attack", False),
        ("hit", .35, "once", hit, None, False),
        ("death", 1.2, "hold", death, None, True)])
    return m, P0, extra2, rig


# ================================================================ main
CREATURES = {"procissao_andarilho": andarilho, "procissao_lanterneiro": lanterneiro, "procissao_carregador": carregador,
             "procissao_guia": guia}


if __name__ == "__main__":
    for stem in (sys.argv[1:] or CREATURES):
        m = CREATURES[stem]()[0]
        write(m)
        print(" ", {k: v for k, v in m.report.items()})
