#!/usr/bin/env python3
"""Famílias de inimigos (0.16.10), arte A: desbotado_manto, quebra_jura_casulo, carcereiro_besteiro.

Alvos: docs/concept/familias/escolhido_*.png. Frente = -Z, direita do personagem = +X, 16 unidades = 1 bloco,
2 px por unidade, atlas 256 (faces iguais dividem o mesmo retângulo). Do build_dis_desbotados.py vêm só a
matemática (ossos, mira, Euler); geometria, pintura, empacotador e clipes são daqui.
Todos os ossos têm repouso zero: a pose de repouso é a própria geometria. Clipes cozidos a 40 quadros/s
em chaves lineares (snapping 120).
Rodar: /usr/bin/python3 art/blockbench/build_dis_familias_a.py [id ...]
"""
import base64
import io
import json
import math
import sys
import uuid
from pathlib import Path

sys.dont_write_bytecode = True

from PIL import Image  # noqa: E402

from build_dis_desbotados import FACES, Model, euler, frame, hexc, mmul, mt, mv, to_euler, unit  # noqa: E402

HERE = Path(__file__).resolve().parent
SIZE, PPU, FPS = 256, 2, 40
SIDES = (("right", 1, "r"), ("left", -1, "l"))


# ================================================================ pintura: regiões chapadas, emendas de 1 px
def pal(*h):
    """(escuro, sombra, base, luz)."""
    return tuple(hexc(x) for x in h)


# dobras desenhadas à mão: (u fração, v fração, largura px, comprimento fração, tom)
FOLDS = (
    ((.12, .12, 2, .62, 1), (.46, .34, 1, .60, 0), (.68, .06, 2, .34, 3), (.86, .50, 1, .42, 1)),
    ((.22, .46, 1, .50, 0), (.56, .10, 2, .72, 1), (.80, .18, 1, .30, 3), (.04, .58, 1, .30, 1)),
    ((.10, .24, 1, .34, 3), (.36, .02, 2, .54, 1), (.72, .48, 1, .48, 0), (.90, .08, 1, .40, 1)),
    ((.28, .18, 1, .66, 0), (.52, .60, 2, .36, 1), (.78, .10, 2, .38, 3), (.06, .06, 1, .50, 1)),
)


def cloth(p, seed=0, folds=True):
    def paint(f, u, v, W, H):
        if f == "up":
            return p[2] if (W > 3 and (u in (0, W - 1) or v in (0, H - 1))) else p[3]
        if f == "down":
            return p[0]
        col = p[2]
        if folds and W >= 4 and H >= 4:
            tile = min(W, 16)
            k = u // tile
            uu = u % tile
            for mx, my, mw, ml, ti in FOLDS[(seed + FACES.index(f) + k) % len(FOLDS)]:
                u0, v0 = int(mx * tile), int(my * H)
                vn = v0 + max(2, int(ml * H))
                if u0 <= uu < u0 + mw and v0 <= v < vn and not (mw > 1 and v >= vn - 2 and uu > u0):
                    col = p[ti]
        if H > 3 and v == 0:
            col = p[3]
        elif H > 3 and v == H - 1:
            col = p[0]
        elif W > 3 and u == 0:
            col = p[3] if col == p[2] else col
        elif W > 3 and u == W - 1:
            col = p[1] if col != p[0] else col
        return col
    return paint


def hem(base, teeth, seed=0, shade_=None):
    """barra rasgada: dentes de 2 px desenhados (lista de profundidades)."""
    def paint(f, u, v, W, H):
        if f == "up":
            return base(f, u, v, W, H)
        if f == "down":
            return None
        d = min(teeth[(u // 2 + seed + FACES.index(f) * 3) % len(teeth)], max(0, H - 3))
        if v >= H - d:
            return None
        col = base(f, u, v, W, H)
        if shade_ is not None and v == H - d - 1:
            return shade_
        return col
    return paint


def solid(c):
    c = hexc(c) if isinstance(c, str) else c
    return lambda f, u, v, W, H: c


def lit(c):
    c = hexc(c)
    return lambda f, u, v, W, H: (c, True)


def per(default, **faces):
    return lambda f, u, v, W, H: faces.get(f, default)(f, u, v, W, H)


def pixmap(rows, colors, base, glow=""):
    """desenho por caracteres ('.' = material de baixo)."""
    def paint(f, u, v, W, H):
        row = rows[min(len(rows) - 1, v * len(rows) // H)]
        ch = row[min(len(row) - 1, u * len(row) // W)]
        if ch == ".":
            return base(f, u, v, W, H)
        col = hexc(colors[ch])
        return (col, True) if ch in glow else col
    return paint


def links(p, horiz=False, phase=0):
    """corrente: elos de 4 px com miolo escuro e brilho na quina."""
    def paint(f, u, v, W, H):
        if f in ("up", "down"):
            return p[2]
        along, across, n = (u, v, H) if horiz else (v, u, W)
        if n < 3:
            k = (along + phase) % 4
            return p[0] if k == 3 else p[3] if (k == 0 and across == 0) else p[2] if across == 0 else p[1]
        k = (along + phase) % 5
        mid = (n - 1) // 2 <= across <= n // 2
        if k >= 3:  # elo visto de quina
            return p[2] if mid else None
        if k == 1 and 0 < across < n - 1:
            return p[0]
        return p[3] if (across == 0 or k == 0) else p[1]
    return paint


# manchas de azinhavre desenhadas à mão
VERDI = (("..ab", ".aab", "aab.", "ab.."), ("ab...", "aabb.", ".aaa.", "..a.."), ("a..", "aa.", "baa", ".b.", ".a."),
         (".aa", "aab", ".b."))


def copper(p, seed=0, spots=((.1, .55, 0), (.62, .12, 1)), rivets=False):
    g = (hexc("4f8a70"), hexc("33604e"))

    def paint(f, u, v, W, H):
        if f == "down":
            return p[0]
        if f == "up":
            col = p[3] if 0 < u < W - 1 else p[2]
        else:
            col = p[3] if v == 0 else p[0] if v == H - 1 else p[2]
            if W > 3 and u == W - 1 and col == p[2]:
                col = p[1]
            if H > 7 and W > 5 and v == H - 3 and u > 0:
                col = p[1]
        for i, (fx, fy, k) in enumerate(spots):
            st = VERDI[(k + seed + FACES.index(f)) % len(VERDI)]
            if W < 4 or H < 4:
                break
            du, dv = u - int(((fx + .23 * FACES.index(f)) % .8) * W), v - int(fy * H)
            if 0 <= dv < len(st) and 0 <= du < len(st[0]) and st[dv][du] != ".":
                col = g[0] if st[dv][du] == "a" else g[1]
        if rivets and f != "up" and W >= 6 and H >= 5 and u in (1, W - 2) and v % 5 == 1:
            return p[3] if u == 1 else p[0]
        return col
    return paint


# ================================================================ modelo, atlas e gravação
def skyline(blocks):
    """blocks: [(w, h)]; devolve posições com 1 px de folga."""
    order = sorted(range(len(blocks)), key=lambda i: (-blocks[i][1], -blocks[i][0], i))
    top = [0] * SIZE
    pos = [None] * len(blocks)
    for i in order:
        w, h = blocks[i]
        best = None
        for x in range(0, SIZE - w + 1):
            y = max(top[x:x + w])
            if best is None or y < best[0]:
                best = (y, x)
        y, x = best
        assert y + h <= SIZE, f"atlas cheio ({w}x{h})"
        pos[i] = (x, y)
        for c in range(x, min(SIZE, x + w + 1)):
            top[c] = y + h + 1
    return pos, max(top)


def data_url(img):
    b = io.BytesIO()
    img.save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


class Rig(Model):
    """Model + clipes cozidos {nome: (dur, loop, quadros[(t, pose)])}."""

    def faces_px(self, c):
        dx, dy, dz = (c["to"][i] - c["frm"][i] for i in range(3))
        out = {}
        for f in FACES:
            w, h = {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy),
                    "up": (dx, dz), "down": (dx, dz)}[f]
            W, H = max(1, round(w * PPU)), max(1, round(h * PPU))
            px = []
            for v in range(H):
                for u in range(W):
                    col = c["paint"](f, u, v, W, H)
                    px.append(None if col is None else (col[0], True) if len(col) == 2 else (tuple(col), False))
            if all(p is None for p in px):
                W = H = 1
                px = [None]
            out[f] = (W, H, tuple(px))
        return out


def write(m, metals=()):
    stem = m.stem
    uid = lambda *a: str(uuid.uuid5(uuid.NAMESPACE_URL, "/".join((stem,) + a)))
    faces, uniq, blocks = [], {}, []
    for c in m.cubes:
        metal = bool(metals) and c["name"].startswith(metals)
        fs = m.faces_px(c)
        faces.append({})
        for f, (W, H, px) in fs.items():
            key = (W, H, px, metal)
            if key not in uniq:
                uniq[key] = len(blocks)
                blocks.append(key)
            faces[-1][f] = uniq[key]
    pos, used = skyline([(b[0], b[1]) for b in blocks])
    color, glow = (Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0)) for _ in range(2))
    mer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 225, 255))
    for (W, H, px, metal), (x, y) in zip(blocks, pos):
        for i, p in enumerate(px):
            if p is None:
                continue
            xy = (x + i % W, y + i // W)
            col, on = p
            color.putpixel(xy, col + (255,))
            if on:
                glow.putpixel(xy, col + (255,))
            mer.putpixel(xy, (150 if metal else 0, 255 if on else 0, 110 if metal else 225, 255))

    elements, names = [], set()
    for c, fc in zip(m.cubes, faces):
        assert c["name"] not in names, c["name"]
        names.add(c["name"])
        fd = {}
        for f in FACES:
            W, H = blocks[fc[f]][0], blocks[fc[f]][1]
            x, y = pos[fc[f]]
            fd[f] = {"uv": [x, y, x + W, y + H], "texture": 0}
        e = {"uuid": uid("cube", c["name"]), "name": c["name"], "type": "cube", "color": 0, "from": c["frm"],
             "to": c["to"], "origin": c["pivot"] or m.bones[c["bone"]]["pivot"], "box_uv": False, "faces": fd}
        if c["rot"]:
            e["rotation"] = c["rot"]
        elements.append(e)

    groups = [{"uuid": uid("bone", n), "name": n, "origin": b["pivot"], "rotation": [0, 0, 0], "color": 0,
               "export": True, "visibility": True, "isOpen": False} for n, b in m.bones.items()]

    def node(n):
        kids = [node(k) for k, b in m.bones.items() if b["parent"] == n]
        kids += [uid("cube", c["name"]) for c in m.cubes if c["bone"] == n]
        return {"uuid": uid("bone", n), "isOpen": False, "children": kids}

    anims = []
    for name, (length, loop, frames) in m.clips.items():
        animators = {}
        for bone in m.bones:
            kfs = []
            for ch, channel, zero in (("r", "rotation", 0), ("p", "position", 0), ("s", "scale", 1)):
                vals = [(t, [round(v, 2) for v in ps.get(bone, {}).get(ch, (zero,) * 3)]) for t, ps in frames]
                if all(v == [zero] * 3 for _, v in vals):
                    continue
                keep = [vals[0]]  # tira as chaves que a reta entre as vizinhas já dá
                for i in range(1, len(vals) - 1):
                    (t0, a), (t1, b), (t2, c_) = keep[-1], vals[i], vals[i + 1]
                    k = (t1 - t0) / (t2 - t0)
                    if any(abs(a[j] + (c_[j] - a[j]) * k - b[j]) > .02 for j in range(3)) or i % 8 == 0:
                        keep.append(vals[i])
                keep.append(vals[-1])
                for k, (t, v) in enumerate(keep):
                    kfs.append({"uuid": uid("kf", name, bone, ch, str(k)), "channel": channel, "time": t, "color": -1,
                                "interpolation": "linear", "data_points": [dict(zip("xyz", (str(a) for a in v)))]})
            if kfs:
                animators[uid("bone", bone)] = {"name": bone, "type": "bone", "keyframes": kfs}
        anims.append({"uuid": uid("anim", name), "name": name, "loop": loop, "length": length, "snapping": 120,
                      "override": False, "selected": False, "anim_time_update": "", "blend_weight": "",
                      "start_delay": "", "loop_delay": "", "animators": animators})

    (HERE / "textures").mkdir(exist_ok=True)
    textures = []
    for k, (img, suffix) in enumerate(((color, ""), (glow, "_glow"), (mer, "_mer"))):
        img.save(HERE / "textures" / f"{stem}{suffix}.png")
        textures.append({"uuid": uid("tex", suffix), "name": stem + suffix, "id": str(k), "width": SIZE,
                         "height": SIZE, "uv_width": SIZE, "uv_height": SIZE, "source": data_url(img),
                         "render_mode": "emissive" if suffix == "_glow" else "default", "render_sides": "auto",
                         "visible": True, "internal": True, "saved": False, "particle": False,
                         "use_as_default": k == 0, "path": "", "relative_path": ""})
    doc = {"meta": {"format_version": "5.0", "model_format": "bedrock", "box_uv": False}, "name": stem,
           "model_identifier": f"geometry.fendas.{stem}", "visible_box": [5, 4, 1.5],
           "resolution": {"width": SIZE, "height": SIZE}, "elements": elements, "groups": groups,
           "outliner": [node("root")], "textures": textures, "animations": anims}
    (HERE / f"{stem}.bbmodel").write_text(json.dumps(doc, indent=1))
    (HERE / f"{stem}.json").write_text(json.dumps({
        "entity": stem, "generator": "art_enemies", "geometry_identifier": f"geometry.fendas.{stem}",
        "animations": list(m.clips),
        "textures": {"color": stem, "glow": f"{stem}_glow", "mer": f"{stem}_mer"}}, indent=2) + "\n")
    top = max(p[1] for c in m.cubes for p in m.corners(c))
    print(stem, "cubos:", len(elements), "topo:", round(top, 1), "atlas: linhas usadas", used, "blocos", len(blocks))


# ================================================================ pose
def nearest(e, ref):
    cands = (e, (e[0] + 180, 180 - e[1], e[2] + 180))
    fit = [[v + 360 * round((r - v) / 360) for v, r in zip(c, ref)] for c in cands]
    return min(fit, key=lambda c: sum(abs(a - b) for a, b in zip(c, ref)))


def mats(*rs):
    M = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    for r in rs:
        M = mmul(M, euler(r))
    return M


def orient(m, pose, bone, Rw, prev):
    """dá ao osso a orientação Rw no mundo."""
    M = m.world(pose)[m.bones[bone]["parent"]][0]
    ref = prev.get(bone, {}).get("r", (0, 0, 0))
    pose.setdefault(bone, {})["r"] = to_euler(mmul(mt(M), Rw), ref)


def aim(m, pose, bone, d, prev):
    ref = prev.get(bone, {}).get("r")
    m.aim(pose, bone, d, ref)


def ik2(S, T, l1, l2, pole):
    d = [b - a for a, b in zip(S, T)]
    n = min(max(math.sqrt(sum(v * v for v in d)), abs(l1 - l2) + .05), l1 + l2 - .02)
    u = unit(d)
    a = (l1 * l1 - l2 * l2 + n * n) / (2 * n)
    h = math.sqrt(max(0, l1 * l1 - a * a))
    dot = sum(p * q for p, q in zip(pole, u))
    q = unit([p - dot * v for p, v in zip(pole, u)])
    E = [s + v * a + w * h for s, v, w in zip(S, u, q)]
    end = [s + v * n for s, v in zip(S, u)]
    return [e - s for e, s in zip(E, S)], [t - e for t, e in zip(end, E)]


def leg(m, pose, side, z, y, prev, splay=0):
    """planta o tornozelo em (z, y) relativo ao repouso; o pé fica chato. Plano sagital."""
    th, sh, ft = f"{side}Leg", f"{side}Shin", f"{side}Foot"
    hip, knee, ank = m.bones[th]["pivot"], m.bones[sh]["pivot"], m.bones[ft]["pivot"]
    l1, l2 = hip[1] - knee[1], knee[1] - ank[1]
    M, t = m.world(pose)[m.bones[th]["parent"]]
    T = [ank[0], ank[1] + y, ank[2] + z]
    loc = mv(mt(M), [a - b for a, b in zip(T, t)])
    H = [hip[i] + pose.get(th, {}).get("p", (0, 0, 0))[i] for i in range(3)]
    dz, dy = loc[2] - H[2], loc[1] - H[1]
    D = min(max(math.hypot(dz, dy), abs(l1 - l2) + .05), l1 + l2 - .01)
    base = math.degrees(math.atan2(-dz, -dy))
    c = lambda v: math.degrees(math.acos(max(-1, min(1, v))))
    a1 = base + c((l1 * l1 + D * D - l2 * l2) / (2 * l1 * D))
    a2 = base - c((l2 * l2 + D * D - l1 * l1) / (2 * l2 * D))
    pitch = math.degrees(math.atan2(M[2][1], M[2][2]))
    pose.setdefault(th, {})["r"] = [a1, 0, splay]
    pose.setdefault(sh, {})["r"] = [a2 - a1, 0, 0]
    pose.setdefault(ft, {})["r"] = [-a2 - pitch, 0, -splay]


def gait(ph, stride, lift):
    """ph em [0,1): metade apoiada (o pé recua em velocidade constante, z+), metade no ar."""
    ph %= 1
    if ph < .5:
        return -stride / 2 + stride * ph / .5, 0.0
    k = (ph - .5) / .5
    e = k * k * (3 - 2 * k)
    return stride / 2 - stride * e, lift * math.sin(math.pi * k)


EASE = {"lin": lambda u: u, "io": lambda u: u * u * (3 - 2 * u), "in": lambda u: u * u * u,
        "out": lambda u: 1 - (1 - u) ** 3, "back": lambda u: 1 + 2.4 * (u - 1) ** 3 + 1.4 * (u - 1) ** 2}


def track(rest, keys):
    """keys: [(t, {param: valor}, ease)] -> f(t). Cada chave é completa sobre o repouso."""
    full = [(t, {**rest, **p}, e) for t, p, e in keys]

    def at(t):
        if t <= full[0][0]:
            return dict(full[0][1])
        for (t0, a, _), (t1, b, e) in zip(full, full[1:]):
            if t <= t1 + 1e-9:
                k = EASE[e](max(0, min(1, (t - t0) / (t1 - t0))))
                return {n: a[n] + (b[n] - a[n]) * k for n in a}
        return dict(full[-1][1])
    return at


def bake(m, pose_fn, specs):
    """specs: [(nome, dur, loop, f(t), clipe anterior)] na ordem de encadeamento."""
    last = {}
    for name, length, loop, fn, after in specs:
        n = round(length * FPS)
        assert abs(n - length * FPS) < 1e-6, (name, length)
        frames, prev = [], last.get(after, {})
        for i in range(n + 1):
            t = i / FPS
            P = fn(length if i == n else t)
            pose = pose_fn(P, prev)
            for bone, ch in pose.items():
                if "r" in ch and "r" in prev.get(bone, {}):
                    ch["r"] = nearest(ch["r"], prev[bone]["r"])
                elif "r" in ch:
                    ch["r"] = nearest(ch["r"], (0, 0, 0))
            frames.append((round(t, 4), pose))
            prev = pose
        last[name] = prev
        m.clips[name] = (length, loop, frames)


def sobre_parado(m, nomes):
    """0.16.11: o jogo SOMA o idle (parado) por baixo do clipe de ação: rotação e posição somam, escala multiplica.
    Os clipes em `nomes` passam a guardar só a diferença para idle(0); no jogo, idle + clipe = a pose desenhada."""
    base = m.clips["idle"][2][0][1]
    for nome in nomes:
        length, loop, frames = m.clips[nome]
        novo = []
        for t, pose in frames:
            d = {}
            for bone in m.bones:
                a, b = pose.get(bone, {}), base.get(bone, {})
                r = [x - y for x, y in zip(a.get("r", (0, 0, 0)), b.get("r", (0, 0, 0)))]
                p = [x - y for x, y in zip(a.get("p", (0, 0, 0)), b.get("p", (0, 0, 0)))]
                s0 = b.get("s", (1, 1, 1))
                sc = [x / y if abs(y) > 1e-6 else x for x, y in zip(a.get("s", (1, 1, 1)), s0)]
                d[bone] = {"r": r, "p": p, "s": sc}
            novo.append((t, d))
        if nome in ("recovery", "hit"):
            novo = fecha_no_parado(m, base, novo)
        m.clips[nome] = (length, loop, novo)


def fecha_no_parado(m, base, frames):
    """quem volta à pose parada tem de terminar em diferença ZERO. Onde o Euler acabou na outra forma da mesma rotação,
    troca de forma uma vez só, em 1/120 s (a soma idle + clipe dá a mesma pose dos dois lados da troca)."""
    extra = {}
    for bone in m.bones:
        zero = base.get(bone, {}).get("r", (0, 0, 0))
        soma = [[x + y for x, y in zip(d[bone]["r"], zero)] for _, d in frames]
        if max(abs(x) for x in frames[-1][1][bone]["r"]) < .05:
            continue
        volta, ref = [None] * len(soma), zero
        for i in range(len(soma) - 1, -1, -1):
            ref = volta[i] = nearest(soma[i], ref)
        assert max(abs(x - y) for x, y in zip(volta[-1], zero)) < .5, (bone, volta[-1], zero)
        corte = min(range(int(len(soma) * .2), int(len(soma) * .9)),
                    key=lambda i: sum(abs(x - y) for x, y in zip(volta[i], soma[i])))
        antes = [x - y for x, y in zip(soma[corte - 1], zero)]
        for i in range(corte, len(soma)):
            frames[i][1][bone]["r"] = [x - y for x, y in zip(volta[i], zero)]
        frames[-1][1][bone]["r"] = [0, 0, 0]
        extra.setdefault(corte, {})[bone] = antes
    for corte in sorted(extra, reverse=True):
        t, d = frames[corte]
        antes = {b: dict(ch) for b, ch in frames[corte - 1][1].items()}
        for b in antes:  # os outros ossos ficam na reta entre os dois quadros
            k = 1 - (1 / 120) / (t - frames[corte - 1][0])
            antes[b] = {c: [x + (y - x) * k for x, y in zip(antes[b][c], extra[corte].get(b) if c == "r" and b in extra[corte]
                                                             else d[b][c])] for c in antes[b]}
            if b in extra[corte]:
                antes[b]["r"] = extra[corte][b]
        frames.insert(corte, (round(t - 1 / 120, 4), antes))
    return frames


def lows(m, pose, pred):
    w = m.world(pose)
    out = 1e9
    for c in m.cubes:
        if not pred(c):
            continue
        chain, b = [], c["bone"]
        while b:
            chain.append(b)
            b = m.bones[b]["parent"]
        if not any("s" in pose.get(b, {}) for b in chain):
            M, t = w[c["bone"]]
            out = min(out, min(sum(M[1][k] * p[k] for k in range(3)) for p in m.corners(c)) + t[1])
            continue
        for p in m.corners(c):
            for bone in chain:  # do filho para a raiz, com escala
                a, piv = pose.get(bone, {}), m.bones[bone]["pivot"]
                q = [(p[i] - piv[i]) * a.get("s", (1, 1, 1))[i] for i in range(3)]
                q = mv(euler(a.get("r", (0, 0, 0))), q)
                p = [q[i] + piv[i] + a.get("p", (0, 0, 0))[i] for i in range(3)]
            out = min(out, p[1])
    return out


def raise_bone(m, pose, bone, amount):
    """sobe o osso `amount` unidades no mundo (posição no referencial do pai)."""
    M = m.world(pose)[m.bones[bone]["parent"]][0]
    d = mv(mt(M), (0, amount, 0))
    p = pose.setdefault(bone, {}).get("p", (0, 0, 0))
    pose[bone]["p"] = [a + b for a, b in zip(p, d)]


def biped(m, hip_y, knee_y, ank_y, legx, waist, neck):
    m.bone("root", None, (0, 0, 0))
    m.bone("hips", "root", (0, hip_y, 0))
    m.bone("body", "hips", (0, waist, 0))
    m.bone("head", "body", neck)
    for side, s, _ in SIDES:
        m.bone(f"{side}Leg", "hips", (legx * s, hip_y, 0), tip=(legx * s, knee_y, 0))
        m.bone(f"{side}Shin", f"{side}Leg", (legx * s, knee_y, 0), tip=(legx * s, ank_y, 0))
        m.bone(f"{side}Foot", f"{side}Shin", (legx * s, ank_y, 0))


def base_pose(m, P, prev):
    """raiz, quadril, tronco, cabeça e pernas, comuns aos três."""
    pose = {"root": {"p": [P["sx"], P["lift"], -P["adv"]], "r": [P["rx"], P["ry"], P["rz"]]},
            "hips": {"p": [0, -P["crouch"], P["hz_"]]},
            "body": {"r": [P["bx"], P["by"], P["bz"]]},
            "head": {"r": [P["hx"], P["hy"], P["hr"]]}}
    for side, s, t in SIDES:
        leg(m, pose, side, P[f"{t}fz"] - P["adv"] * 0, P[f"{t}fy"], prev, P["splay"] * s)
    return pose


BASE = dict(sx=0, lift=0, adv=0, rx=0, ry=0, rz=0, crouch=0, hz_=0, bx=0, by=0, bz=0, hx=0, hy=0, hr=0,
            rfz=0, rfy=0, lfz=0, lfy=0, splay=0)


def dirv(s, el, fw):
    e, f = math.radians(el), math.radians(fw)
    return (s * math.cos(e) * math.cos(f), math.sin(e), -math.cos(e) * math.sin(f))


def add(a, b, k=1):
    return [x + k * y for x, y in zip(a, b)]


def plate_u(f, u, W, s):
    """posição ao longo de uma placa que sai do corpo (0 = lado do corpo), vista por north/south."""
    k = (u + .5) / W
    out_at_right_of_view = (s > 0) != (f == "north")  # north de placa direita: u=0 é a ponta
    return k if out_at_right_of_view else 1 - k


# ================================================================ 1. DESBOTADO DO MANTO
MD = pal("1f2025", "2e3036", "3c3f45", "53575d")   # pano do corpo
ML = pal("34363c", "484b51", "5b5f65", "777b81")   # capuz e gola (claro, ~20% acima)
MI = pal("191b20", "24272d", "31353c", "474c54")   # forro do manto
MO = pal("222429", "33363c", "43464c", "595d63")   # manto por fora
RUST = pal("3a2018", "6e4430", "9c6442", "c98e62")
STONE = pal("3f4447", "5c6366", "798084", "9ba2a3")
ARM_D = 38.0  # repouso da geometria (braços meio abertos)
# pose de repouso dos clipes: braços baixos e manto fechado à frente (shut=1). wall=1 é o muro da guarda.
MANTO_REST = dict(BASE, rel=-70, lel=-70, rfw=6, lfw=6, rb=4, lb=4, c0=4, c1=12, c2=24, sw=0, flare=0, shut=1, wall=0,
                  ext=0, rext=0, lext=0, rflare=0, lflare=0, rwhip=0, lwhip=0, back=-5, spin=0, orbit=0, fall=0, mote_y=0, mote_s=.76,
                  cai=0, ro=0, lo=0, lag=0, lag2=0, giro=0, bafo=0, bafo2=0)
MANTO_OPEN = dict(shut=0, rel=-ARM_D, lel=-ARM_D, rfw=10, lfw=10, rb=0, lb=0, mote_s=1)  # base dos golpes
# manto fechado (x, y do topo, z) e muro (x, z), por pano; lado direito
SHUT = ((7.0, 23.5, -6.2), (5.0, 23.1, -6.55), (3.0, 22.7, -6.9))
SHUT_YAW = (32, 10, 0)
# lado do braço que golpeia (0.16.11): o pano se junta para fora e para trás do ombro e a mão sai pela abertura
ABRE = ((7.0, 21.6, 3.6), (8.4, 21.2, 2.4), (9.2, 20.8, .8))
ABRE_YAW = (86, 72, 58)
WALL = ((6.5, 1.3), (11.8, 1.9), (17.4, 2.5))
# (distância no braço, comprimento da parte de cima, comprimento da barra)
STRIPS = ((1.4, 13.0, 9.0), (4.4, 12.4, 9.0), (7.6, 11.0, 9.0))


def build_manto():
    m = Rig("desbotado_manto")
    biped(m, 13.2, 7.6, 2.0, 3.1, 14.0, (0, 27.0, -.5))
    for side, s, t in SIDES:
        sh = (5.5 * s, 25.0, 0)
        d = dirv(s, -ARM_D, 0)
        el, ha = add(sh, d, 5.0), add(sh, d, 9.6)
        m.bone(f"{side}Arm", "body", sh, tip=el)
        m.bone(f"{side}Forearm", f"{side}Arm", el, tip=ha)
        for i, (dist, ln, _) in enumerate(STRIPS):
            piv = add(sh, d, dist)
            piv = [piv[0], piv[1] - .6, 1.2 + .9 * i]
            m.bone(f"capa_{t}{i}", f"{side}Arm" if dist < 5 else f"{side}Forearm", piv)
            m.bone(f"capa_{t}{i}b", f"capa_{t}{i}", (piv[0], piv[1] - ln + 4, piv[2]))
        m.bone(f"saia_f{t}", "hips", (3.0 * s, 15.0, -3.4))
        m.bone(f"saia_l{t}", "hips", (5.2 * s, 15.0, 0))
    m.bone("saia_b", "hips", (0, 15.0, 3.0))
    m.bone("capaB", "body", (0, 24.0, 4.8))
    m.bone("capaB2", "capaB", (0, 14.0, 5.2))
    m.bone("chx", "body", (0, 19.0, -5.0))
    motes = (("mote_a", (9.5, 32.5, -1)), ("mote_b", (-9.5, 33.0, 0)), ("mote_c", (12.5, 8.0, 0)), ("mote_d", (-12.0, 7.0, 1)))
    for n, p in motes:
        m.bone(n, "root", p)

    # ---- capuz fundo e rosto vazio
    eyes = ["..........", "..........", "..........", "..........", "..........", "..........", "..........",
            "..........", "WWE....EWW", "EEE....EEE", "pp......pp", "..........", "..........", "..........", ".........."]
    face = pixmap(eyes, {"W": "f6e4ff", "E": "c193ff", "p": "4a2f68"}, solid("0d0a14"), glow="WE")
    m.box("head", "rosto", (-2.6, 27.8, -3.6), (2.6, 35.2, -1.0), per(solid("0d0a14"), north=face))
    m.box("head", "capuz_topo", (-3.7, 35.0, -4.7), (3.7, 36.9, 2.6), cloth(ML, 0))
    m.box("head", "capuz_pico", (-2.8, 36.7, -2.4), (2.8, 37.7, 2.6), cloth(ML, 2))
    for s, t in ((1, "r"), (-1, "l")):
        x0, x1 = sorted((2.5 * s, 4.3 * s))
        m.box("head", f"capuz_lado_{t}", (x0, 27.6, -4.8), (x1, 35.6, 2.2), cloth(ML, 1 if s > 0 else 3))
        x0, x1 = sorted((2.2 * s, 3.3 * s))
        m.box("head", f"capuz_aba_{t}", (x0, 29.0, -5.4), (x1, 34.4, -4.6), cloth(pal("41444a", "5b5f65", "6c7076", "878b91"), 2, False))
    m.box("head", "capuz_testa", (-3.3, 34.0, -5.5), (3.3, 35.7, -4.5), cloth(pal("41444a", "5b5f65", "6c7076", "878b91"), 1))
    m.box("head", "capuz_queixo", (-2.6, 27.0, -5.0), (2.6, 28.6, -3.2), cloth(ML, 3))
    m.box("head", "capuz_fundo", (-3.8, 27.4, -1.0), (3.8, 35.8, 3.3), cloth(ML, 2))
    m.box("head", "capuz_nuca", (-2.7, 29.6, 3.0), (2.7, 34.6, 4.5), cloth(MD, 1))

    # ---- gola em camadas (degraus)
    m.box("body", "gola1", (-4.3, 25.6, -5.4), (4.3, 27.7, 4.0), cloth(ML, 0))
    m.box("body", "gola2", (-5.9, 23.9, -5.7), (5.9, 25.9, 4.5), hem(cloth(MD, 3), (0, 1, 0, 1, 2, 0), 1))
    m.box("body", "gola3", (-7.8, 22.0, -5.2), (7.8, 24.3, 4.9), hem(cloth(ML, 2), (0, 2, 1, 3, 0, 2, 1), 2))
    m.box("body", "gola4f", (-6.5, 19.3, -5.0), (6.5, 22.6, -3.9), hem(cloth(MD, 2), (1, 3, 0, 4, 2, 5, 0, 2), 0))
    m.box("body", "gola4b", (-7.1, 18.6, 3.4), (7.1, 23.0, 4.6), hem(cloth(MD, 0), (2, 4, 1, 5, 0, 3), 3))
    m.box("body", "gola5f", (-3.9, 17.6, -4.6), (3.9, 20.2, -3.8), hem(cloth(ML, 1), (2, 4, 0, 3, 1), 1))
    # tronco
    m.box("body", "peito", (-4.9, 19.0, -3.3), (4.9, 26.0, 3.1), cloth(MD, 3))
    m.box("body", "ventre", (-4.4, 13.8, -3.0), (4.4, 19.4, 2.7), cloth(MD, 0))
    m.box("body", "fenda", (-.8, 13.2, -3.35), (.8, 18.0, -2.9), solid(MI[0]))
    m.box("body", "faixa", (-4.7, 13.6, -3.3), (4.7, 15.4, 3.0), cloth(pal("15141a", "201f27", "2b2933", "3d3b46"), 2, False))
    m.box("hips", "quadril", (-4.2, 11.8, -2.6), (4.2, 14.4, 2.5), cloth(MI, 0, False))

    # ---- correntes enferrujadas em X e na cintura
    def chain(bone, name, p0, p1, phase=0, w=1.35):
        m.seg(bone, f"ch_{name}", p0, p1, w, .7, links(RUST, phase=phase), .3)
    chain("chx", "x1a", (-4.6, 25.4, -6.0), (-.4, 18.6, -5.2), 0)
    chain("chx", "x1b", (-.4, 18.6, -5.2), (5.4, 12.6, -4.2), 1)
    chain("chx", "x2a", (5.6, 19.2, -5.4), (.4, 15.8, -5.0), 2)
    chain("chx", "x2b", (.4, 15.8, -5.0), (-5.4, 12.2, -5.0), 3)
    for s, t in ((1, "r"), (-1, "l")):
        m.box("body", f"ch_volta_{t}", (min(4.7 * s, 5.5 * s), 12.0, -4.3), (max(4.7 * s, 5.5 * s), 13.2, 3.4),
              links(RUST, horiz=True, phase=1))
    m.box("chx", "ch_elo_no", (-1.0, 16.2, -5.0), (1.0, 18.2, -4.2), links(RUST, phase=2))

    # ---- braços abertos, mãos de pedra pálida
    for side, s, t in SIDES:
        sh, el, ha = (m.bones[f"{side}Arm"]["pivot"], m.bones[f"{side}Forearm"]["pivot"], m.bones[f"{side}Forearm"]["tip"])
        d = dirv(s, -ARM_D, 0)
        rz = [0, 0, -ARM_D * s]
        a, fa = f"{side}Arm", f"{side}Forearm"
        m.seg(a, f"braco_{t}", sh, el, 3.2, 3.4, cloth(MD, 1), .7)
        m.cbox(a, f"ombreira1_{t}", add(sh, d, 1.3), (4.6, 4.6, 5.2), hem(cloth(ML, 2), (0, 2, 1, 1, 0), 1), rz)
        m.cbox(a, f"ombreira2_{t}", add(sh, d, 3.9), (3.0, 4.1, 4.4), hem(cloth(MD, 3), (1, 3, 0, 2), 2), rz)
        m.seg(fa, f"antebraco_{t}", el, ha, 2.7, 2.9, cloth(ML, 0), .4)
        m.cbox(fa, f"punho_{t}", add(ha, d, -1.7), (1.4, 3.7, 3.7), cloth(MD, 2), rz)
        m.cbox(fa, f"mao_{t}", add(ha, d, .5), (3.0, 2.9, 3.0), cloth(STONE, 1 if s > 0 else 3), rz)
        m.cbox(fa, f"polegar_{t}", add(add(ha, d, .1), (0, -.3, -1.8)), (1.1, 1.1, 1.0), cloth(STONE, 2, False), rz)

        # panos do manto: forro escuro na frente, pano médio atrás
        for i, (dist, ln, bl) in enumerate(STRIPS):
            px, py, pz = m.bones[f"capa_{t}{i}"]["pivot"]
            w = 4.5
            up = per(cloth(MI, i), south=cloth(MO, i + 1))
            m.box(f"capa_{t}{i}", f"capa_{t}{i}", (px - w / 2, py - ln, pz), (px + w / 2, py + .5, pz + .7),
                  hem(up, (0, 2, 1, 3, 1, 0, 2), i + s, MO[2]))
            low = per(cloth(MI, i + 2), south=cloth(MO, i + 3))
            m.box(f"capa_{t}{i}b", f"barra_{t}{i}", (px - w / 2 + .1, py - ln + 4 - bl, pz + .15),
                  (px + w / 2 - .1, py - ln + 8.6, pz + .55),
                  hem(low, ((2, 2, 5, 5, 1, 1, 7, 3), (4, 4, 1, 6, 6, 2, 0), (1, 5, 5, 2, 7, 7, 3, 3))[i], i, MO[3]))
        # borda pesada: peso de ferro e gancho na barra de fora
        for i in (1, 2):
            px, py, pz = m.bones[f"capa_{t}{i}"]["pivot"]
            _, ln, bl = STRIPS[i]
            y = py - ln + 4 - bl
            m.box(f"capa_{t}{i}b", f"ch_peso_{t}{i}", (px - .9, y + 2.4, pz - .1), (px + .9, y + 3.8, pz + .8),
                  cloth(pal("17181c", "26282d", "34363c", "4c4f55"), i, False))

    # ---- saia partida e pernas
    for side, s, t in SIDES:
        x0, x1 = sorted((.7 * s, 5.5 * s))
        m.box(f"saia_f{t}", f"saia_f_{t}", (x0, 6.6, -4.0), (x1, 15.0, -3.1), hem(cloth(MD, 2 + s), (1, 5, 2, 7, 0, 4), 1 + s),
              rot=[5, 0, 3 * s], pivot=[3 * s, 15, -3.5])
        x0, x1 = sorted((1.5 * s, 5.0 * s))
        m.box(f"saia_f{t}", f"saia_f2_{t}", (x0, 9.6, -4.55), (x1, 15.2, -3.9), hem(cloth(ML, 1 + s), (0, 4, 1, 6, 2), 2),
              rot=[6, 0, 5 * s], pivot=[3 * s, 15, -4])
        x0, x1 = sorted((4.4 * s, 5.6 * s))
        m.box(f"saia_l{t}", f"saia_lado_{t}", (x0, 4.6, -2.9), (x1, 15.0, 2.7), hem(cloth(MD, s + 1), (2, 6, 0, 5, 1, 8), 2),
              rot=[0, 0, 7 * s], pivot=[5 * s, 15, 0])
        x = 3.1 * s
        m.box(f"{side}Leg", f"coxa_{t}", (x - 2.2, 7.0, -2.4), (x + 2.2, 13.6, 2.4), cloth(MD, 3 + s))
        m.box(f"{side}Shin", f"canela_{t}", (x - 2.4, 1.3, -2.8), (x + 2.4, 8.4, 2.5),
              hem(cloth(MD, 1 + s), (0, 2, 3, 1, 2, 0, 2), 1 + s))
        m.box(f"{side}Shin", f"barra_perna_{t}", (x - 2.65, 3.4, -2.85), (x + 2.65, 6.2, 2.75),
              hem(cloth(ML, 2 + s), (1, 3, 0, 4, 2), s + 1))
        m.box(f"{side}Foot", f"bota_{t}", (x - 1.9, 0, -2.9), (x + 1.9, 2.4, 1.9), cloth(MI, 1, False))
    m.box("saia_b", "saia_b", (-5.4, 3.6, 2.5), (5.4, 15.0, 3.6), hem(cloth(MD, 1), (3, 7, 1, 9, 4, 0, 6, 2), 0),
          rot=[-7, 0, 0], pivot=[0, 15, 3])
    m.box("saia_b", "saia_b2", (-4.0, 8.4, 3.3), (4.0, 15.4, 4.2), hem(cloth(ML, 3), (2, 5, 0, 7, 3, 1), 1),
          rot=[-9, 0, 0], pivot=[0, 15, 3.6])

    # ---- manto das costas
    m.box("capaB", "costas1", (-7.0, 11.0, 4.4), (7.0, 24.4, 5.3), hem(cloth(MO, 0), (0, 3, 1, 4, 2, 0, 5, 1), 0))
    m.box("capaB", "costas_meio", (-4.6, 14.4, 5.1), (4.6, 23.6, 5.9), hem(cloth(MO, 2), (1, 5, 0, 6, 2, 3), 1))
    for s, t in ((1, "r"), (-1, "l")):
        x0, x1 = sorted((4.8 * s, 8.6 * s))
        m.box("capaB", f"costas_aba_{t}", (x0, 9.4, 3.4), (x1, 23.0, 4.2), hem(cloth(MD, 2 + s), (2, 7, 0, 5, 3, 9), 2 + s),
              rot=[0, -20 * s, 5 * s], pivot=[5 * s, 23, 3.8])
    m.box("capaB2", "costas_barra", (-6.6, 4.4, 4.7), (6.6, 14.8, 5.4),
          hem(cloth(MO, 3), (5, 10, 2, 13, 7, 0, 9, 4, 11, 1), 0))
    chain("capaB", "costas", (5.4, 21.4, 6.2), (-4.8, 15.2, 6.2), 1)

    # ---- cubinhos soltos (o Desbotado se desfazendo)
    grain = cloth(pal("34343c", "494951", "5e5e66", "7a7a82"), 0, False)
    offs = (((0, 0, 0, 1.6), (1.8, 2.0, .5, .9), (.6, -2.4, 0, 1.0)), ((0, 0, 0, 1.5), (-1.6, 1.8, .4, .9), (-.2, -2.6, 0, 1.1)),
            ((0, 0, 0, 1.4), (1.0, -2.2, .5, .9)), ((0, 0, 0, 1.5), (-.8, 2.4, -.4, .8), (.6, -2.6, 0, 1.0)))
    for (n, p), ps in zip(motes, offs):
        for j, (dx, dy, dz, sz) in enumerate(ps):
            m.cbox(n, f"{n}{j}", (p[0] + dx, p[1] + dy, p[2] + dz), (sz, sz, sz), grain)
    manto_anims(m)
    write(m, metals=("ch_",))


def manto_pose(m):
    def fn(P, prev):
        pose = base_pose(m, P, prev)
        for side, s, t in SIDES:
            aim(m, pose, f"{side}Arm", dirv(s, P[f"{t}el"], P[f"{t}fw"]), prev)
            aim(m, pose, f"{side}Forearm", dirv(s, P[f"{t}el"] + P[f"{t}b"], P[f"{t}fw"] + P[f"{t}b"] * .25), prev)
        yaw = P["ry"] + P["by"]
        shut, wall = max(0.0, min(1.0, P["shut"])), max(0.0, P["wall"])
        k = min(1.0, shut + wall)
        lean = math.sin(math.radians(P["bx"])) * 9
        cai = P["cai"] > .5  # 0.16.11: o pano cai dos ombros, sem seguir os braços
        pose["chx"] = {"p": [0, 0, -shut * (3.3 + .13 * max(0.0, -P["sw"]))]}  # por fora do pano que avança no passo
        if cai:
            pose["chx"] = {"p": [0, 0, -(3.3 - 1.2 * max(P["ro"], P["lo"]))]}
        RM, rt = m.world(pose)["root"]
        for side, s, t in SIDES:
            # panos: soltos no braço (golpes), cortina fechada à frente (shut) ou muro (wall)
            for i in range(3):
                b = f"capa_{t}{i}"
                if cai:
                    pano_solto(m, pose, P, prev, s, t, i, yaw)
                    continue
                wh = P[f"{t}whip"] * (.72 + .16 * i)
                fl = s * (P["flare"] + P[f"{t}flare"]) * (i + 1) / 3
                rx = (1 - k) * (wh + P["sw"] * (1 + .15 * i)) + shut * (2 - .5 * P["sw"]) + wall * P["sw"] * .6
                ry = (1 - k) * s * (P[f"c{i}"] + P[f"{t}fw"] * (1 - P["fall"])) - shut * s * SHUT_YAW[i]
                R = mats((0, yaw, 0), (rx, 0, 0), (0, ry, 0), (0, 0, fl * (1 - shut)))
                orient(m, pose, b, R, prev)
                parent, piv = m.bones[b]["parent"], m.bones[b]["pivot"]
                nat = m.point(pose, parent, piv)
                cx, cy, cz = SHUT[i]
                wx, wz = WALL[i]
                wy = min(29.6, 25.0 + (wx - 5.5) * math.tan(math.radians(P[f"{t}el"])))
                C = add(mv(RM, (s * cx, cy - P["crouch"], cz + lean)), rt)
                Wp = add(mv(RM, (s * wx, wy - P["crouch"], wz + lean * .5)), rt)
                T = [n + shut * (c - n) + wall * (w - n) for n, c, w in zip(nat, C, Wp)]
                M = m.world(pose)[parent][0]
                pose[b]["p"] = mv(mt(M), [a - n for a, n in zip(T, nat)])
                ln, bl = STRIPS[i][1], STRIPS[i][2]
                length = ln - 4 + bl
                sy = 1 + shut * ((T[1] - 1.4) / length - 1) + wall * ((T[1] - .2) / length - 1)
                if shut > 0 or wall > 0:
                    pose[b]["s"] = [1 + .15 * shut + .42 * wall, sy, 1]
                ext = P["ext"] + P[f"{t}ext"]
                pose.setdefault(f"{b}b", {})["p"] = [0, -ext, 0]
                pose[f"{b}b"]["r"] = [(P["sw"] * .5 + P[f"{t}whip"] * .06 * i) * (1 - k), 0, 0]
                low = lows(m, pose, lambda c: c["bone"] == f"{b}b")
                if low < .15:
                    take = min(ext, .15 - low)
                    pose[f"{b}b"]["p"] = [0, -ext + take, 0]
                    low += take
                if low < .15:
                    raise_bone(m, pose, b, .15 - low)
                if P["bafo"] or P["bafo2"]:  # andando: o pano balança atrasado e a barra por último
                    pose[b]["r"][0] += P["bafo"] * (1 + .1 * i)
                    pose[f"{b}b"]["r"][0] += P["bafo2"]
            sg = -s
            pose[f"saia_f{t}"] = {"r": [max(0, pose[f"{side}Leg"]["r"][0] + P["bx"] * 0) * .75 + P["sw"] * -.2, 0, 0]}
            pose[f"saia_l{t}"] = {"r": [0, 0, s * (abs(P["sw"]) * .25 + P["flare"] * .4)]}
        pose["saia_b"] = {"r": [min(0, min(pose["rightLeg"]["r"][0], pose["leftLeg"]["r"][0])) * .6 + min(0, P["sw"]) * .6, 0, 0]}
        for b in ("saia_b", "saia_fr", "saia_fl", "saia_lr", "saia_ll"):
            low = lows(m, pose, lambda c: c["bone"] == b)
            if low < .1:
                raise_bone(m, pose, b, .1 - low)
        orient(m, pose, "capaB", mats((0, yaw, 0), (P["back"] + P["bx"] * .35, 0, 0)), prev)
        pose["capaB2"] = {"r": [P["back"] * .5, 0, 0]}
        for b in ("capaB", "capaB2"):
            low = lows(m, pose, lambda c: c["bone"] == b)
            if low < .15:
                raise_bone(m, pose, b, .15 - low)
        for k, (n, s) in enumerate((("mote_a", 1), ("mote_b", -1), ("mote_c", 1), ("mote_d", -1))):
            a = 2 * math.pi * (P["orbit"] + k * .27)
            base = m.bones[n]["pivot"]
            y = .9 * math.sin(a) - P["fall"] * (base[1] - 1.6)
            pose[n] = {"p": [.7 * math.cos(a) * s + (P["mote_s"] - 1) * base[0], y + P["mote_y"], .8 * math.sin(a + 1)],
                       "r": [0, 40 * math.sin(a), 0]}
        ground = ("rightShin", "leftShin", "capaB", "capaB2") if P["fall"] > .01 else ()
        low = lows(m, pose, lambda c: c["bone"] in ground or c["bone"] in ("body", "head", "hips", "rightFoot",
                                                    "leftFoot", "rightForearm", "leftForearm", "rightArm", "leftArm"))
        if low < -.05:
            pose["root"]["p"][1] -= low
        return pose
    return fn


def pano_solto(m, pose, P, prev, s, t, i, yaw):
    """um pano preso no PEITO: mesma cortina do repouso, que abre para o lado (ro/lo); o braço não a leva."""
    b = f"capa_{t}{i}"
    o = max(0.0, min(1.0, P["ro" if s > 0 else "lo"]))
    cx, cy, cz = (a + (z - a) * o for a, z in zip(SHUT[i], ABRE[i]))
    T = m.point(pose, "body", (s * cx, cy, cz))
    ln, bl = STRIPS[i][1], STRIPS[i][2]
    L = ln - 4 + bl
    sy = max(.8, (T[1] - 1.4) / L)
    T[1] = max(T[1], 1.2)
    deita = math.degrees(math.acos(max(0.0, min(1.0, (T[1] - .3) / (L * sy)))))  # ombro baixo (queda): o pano deita
    rx = 2 + P["lag"] * (1 + .12 * i) + deita
    ry = -s * (SHUT_YAW[i] + (ABRE_YAW[i] - SHUT_YAW[i]) * o) + P["giro"]
    orient(m, pose, b, mats((0, yaw, 0), (rx, 0, 0), (0, ry, 0)), prev)
    parent, piv = m.bones[b]["parent"], m.bones[b]["pivot"]
    nat = m.point(pose, parent, piv)
    M = m.world(pose)[parent][0]
    pose[b]["p"] = mv(mt(M), [a - n for a, n in zip(T, nat)])
    pose[b]["s"] = [1.15, sy, 1]
    pose[f"{b}b"] = {"p": [0, 0, 0], "r": [0 if deita > 20 else P["lag2"], 0, 0]}
    low = lows(m, pose, lambda c: c["bone"] in (b, f"{b}b"))
    if low < .15:
        raise_bone(m, pose, b, .15 - low)


def atrasado(fn, length, antes, fim_quieto):
    """0.16.11: o pano vai atrás do corpo. `antes` = (fn, dur) do clipe anterior, para a emenda sair igual.
    lag = balanço frente/trás do pano (atraso .1 s), lag2 = da barra (.2 s), giro = torção; nada passa de 20 graus."""
    def em(t):
        return fn(t) if t >= 0 else antes[0](antes[1] + t)

    def fundo(P):
        return -P["adv"] + 9 * math.sin(math.radians(P["bx"]))  # z dos ombros (+ = para trás)

    def at(t):
        P = dict(fn(t), cai=1.0)
        env = 1.0
        if fim_quieto:
            k = max(0.0, min(1.0, (length - t) / .2))
            env = k * k * (3 - 2 * k)
        lim = lambda v, a: max(-a, min(a, v))
        P["lag"] = env * lim(-3.6 * (fundo(em(t - .1)) - fundo(P)), 12)
        P["lag2"] = env * lim(-3.6 * (fundo(em(t - .2)) - fundo(P)) - P["lag"], 5)
        P["giro"] = env * lim(.6 * (em(t - .1)["by"] - P["by"]), 18)
        return P
    return at


def manto_anims(m):
    R = dict(MANTO_REST)
    TAU = 2 * math.pi

    def idle(t):
        a = TAU * t / 3.2
        return dict(R, bx=-1.2 * (1 - math.cos(a)) / 2, hy=6 * math.sin(a), hx=1.5 * math.sin(a * 2) * .5,
                    rel=R["rel"] + 2 * math.sin(a), lel=R["lel"] + 2 * math.sin(a), sw=1.8 * math.sin(a),
                    back=-5 - 1.5 * math.sin(a), orbit=t / 3.2)

    def move(t):
        T = 1.1
        ph = t / T
        a = TAU * ph
        P = dict(R, crouch=1.8 + .35 * math.cos(2 * a), bx=-7, by=4 * math.sin(a), hy=-4 * math.sin(a), hx=4,
                 rel=R["rel"] + 3 * math.sin(a), lel=R["lel"] - 3 * math.sin(a), rfw=R["rfw"] - 5 * math.sin(a),
                 lfw=R["lfw"] + 5 * math.sin(a), sw=-13 - 4 * math.cos(2 * a), back=-14 - 4 * math.cos(2 * a), orbit=ph, adv=0,
                 bafo=2.5 * math.sin(2 * a - TAU * 2 * .1 / T), bafo2=6 * math.sin(2 * a - TAU * 2 * .2 / T))
        P["rfz"], P["rfy"] = gait(ph, 11.0, 2.6)
        P["lfz"], P["lfy"] = gait(ph + .5, 11.0, 2.6)
        return P

    stance_w = dict(crouch=2.0, rfz=3.6, lfz=-3.6)
    # preparo: braço direito sobe lá no alto, o pano vira uma asa; o esquerdo cruza à frente
    O = MANTO_OPEN
    wind = {**O, **stance_w, **dict(rel=4, rfw=-10, rb=46, rflare=44, lel=-14, lfw=68, lb=8, by=-18, hy=18, bx=7, bz=8, hx=-6,
                c0=0, c1=2, c2=4, rwhip=-20, back=8, rext=4.5, lext=1, flare=7, orbit=.6, mote_y=2.2, ro=1.0, lo=.3)}
    early = {**O, **dict(rel=-30, lel=-30, by=8, bx=-6, crouch=1.0, rfw=20, sw=5, orbit=.15, shut=.45, ro=.85, lo=.2)}
    windup = track(R, [(0, {}, "lin"), (.18, early, "io"), (.56, wind, "out"), (.8, dict(wind, rel=8, by=-22, bx=9, crouch=2.3, rext=5, hy=22, rflare=50), "io")])
    w_end = dict(wind, rel=8, by=-22, bx=9, crouch=2.3, rext=5, hy=22, rflare=50)
    # golpe: passo à frente, a borda pesada do manto chicoteia para a frente em 0,15 s e fica
    strike = dict(shut=0, mote_s=1, rel=14, rfw=104, rb=-4, lel=-24, lfw=-20, lb=0, by=34, bx=-24, hy=-26, hx=14, adv=7.0, crouch=3.4,
                  rfz=-9.0, lfz=3.0, rwhip=38, rext=9.0, rflare=-6, lwhip=10, c0=0, c1=0, c2=0, sw=6, back=-30, flare=2,
                  orbit=.9, mote_y=-1, ro=1.0, lo=.25)
    mid = dict(strike, rel=34, rfw=56, rflare=22, rwhip=30, by=2, bx=-8, adv=4, crouch=2.6, rext=7, rfz=-5.5, rfy=1.6, back=-10)
    s_end = dict(strike, rwhip=34, rfw=110, rel=10, bx=-26, crouch=3.7, back=-24, orbit=1.0)
    attack = track(R, [(0, w_end, "lin"), (.075, mid, "in"), (.15, strike, "lin"), (.3, s_end, "out")])
    open_ = dict(s_end, lo=.15, rel=-32, rfw=80, rwhip=20, rext=4, bx=-27, by=26, hx=-6, back=-8, sw=-3, mote_y=-1.6, orbit=1.15)
    recovery = track(R, [(0, s_end, "lin"), (.28, open_, "out"), (.48, dict(open_, bx=-22, rwhip=14, orbit=1.3), "io"),
                         (.66, dict(shut=.75, rel=-60, rfw=18, bx=-3, adv=1.5, rfz=-1.8, rfy=1.2, lfz=.8, crouch=1.0, orbit=1.6, ro=.3), "io"),
                         (.8, dict(orbit=2.0), "io")])
    # guarda: o manto abre num muro
    G = dict(shut=0, wall=1, rel=22, lel=22, rfw=4, lfw=4, rb=0, lb=0, c0=0, c1=0, c2=0, crouch=2.6, rfz=-2.6, lfz=2.6,
             bx=-5, hx=-9, flare=3, back=-6, mote_s=1.3, orbit=.5)
    guard_in = track(R, [(0, {}, "lin"), (.1, dict(rel=-78, lel=-78, crouch=3.2, bx=-11, hx=-14, mote_s=.7, orbit=.1), "io"),
                         (.26, dict(G, wall=1.07, rel=32, lel=32, crouch=1.6, mote_s=1.38), "out"), (.4, G, "io")])

    def guard(t):
        a = TAU * t / 1.6
        return {**R, **G, "rel": 22 + 1.4 * math.sin(a), "lel": 22 + 1.4 * math.sin(a), "sw": 1.6 * math.sin(a),
                "hx": -9 + 1.2 * math.sin(a), "orbit": .5 + t / 1.6}

    g_end = {**G, "orbit": 1.5}
    guard_out = track(R, [(0, g_end, "lin"), (.2, dict(shut=.45, wall=.4, rel=-20, lel=-20, crouch=1.4, rfz=-1, lfz=1, bx=-4, orbit=1.75), "io"),
                          (.4, dict(orbit=2.0), "io")])
    flinch = dict(bx=13, by=-9, hx=-16, hz_=1.4, crouch=1.4, rel=-20, lel=-22, rfw=-14, lfw=-10, sw=16, back=12,
                  flare=9, mote_y=1.6, mote_s=1.14, shut=.4)
    hit = track(R, [(0, {}, "lin"), (.075, flinch, "out"), (.175, dict(flinch, bx=10, sw=-5), "io"), (.35, {}, "io")])
    knee = dict(shut=0, crouch=7.4, rwhip=-35, lwhip=-35, hz_=-.6, rfz=5.6, lfz=4.2, rfy=.2, bx=-14, hx=-18, rel=-52, lel=-48, rfw=18, lfw=14,
                back=-4, sw=4, fall=.35, c2=34, mote_y=0)
    down = dict(knee, crouch=9.6, hz_=1.4, bx=-72, hx=6, hr=16, by=8, bz=-8, rel=-14, lel=-20, rfw=42, lfw=30, rb=-18,
                lb=-10, rfz=7.4, lfz=6.6, rwhip=-92, lwhip=-92, back=-62, sw=-8, c0=20, c1=34, c2=52, fall=1.0, mote_s=1.25)
    death = track(R, [(0, {}, "lin"), (.2, dict(flinch, bx=17, hx=-24, rel=4, lel=0, mote_s=1.2, shut=.2), "out"),
                      (.55, knee, "in"), (.75, dict(knee, bx=-9, crouch=7.8), "io"), (1.05, down, "in"),
                      (1.2, dict(down, bx=-70, hr=19), "io")])
    parado = (idle, 3.2)
    windup_s = atrasado(windup, .8, parado, False)
    attack_s = atrasado(attack, .3, (windup, .8), False)
    recovery_s = atrasado(recovery, .8, (attack, .3), True)
    hit_s = atrasado(hit, .35, parado, True)
    death_s = atrasado(death, 1.2, parado, False)
    bake(m, manto_pose(m), [("idle", 3.2, "loop", idle, None), ("move", 1.1, "loop", move, "idle"),
                            ("windup", .8, "hold", windup_s, "idle"), ("attack", .3, "hold", attack_s, "windup"),
                            ("recovery", .8, "once", recovery_s, "attack"), ("hit", .35, "once", hit_s, "idle"),
                            ("death", 1.2, "hold", death_s, "idle"), ("guard_in", .4, "hold", guard_in, "idle"),
                            ("guard", 1.6, "loop", guard, "guard_in"), ("guard_out", .4, "once", guard_out, "guard")])
    # a guarda segurada fica como estava (o Luis leu bem a guarda como o jogo a desenha)
    sobre_parado(m, ("windup", "attack", "recovery", "hit", "death"))
    # 0.16.15: a entrada e a saída da guarda somavam o parado duas vezes (salto de até 40°). Só as pontas mudam:
    # guard_in sai do parado e chega à mesma guarda; guard_out sai dela e chega ao parado.
    so_as_pontas(m, "guard_in", lambda u: 1 - u)
    so_as_pontas(m, "guard_out", lambda u: u)


def so_as_pontas(m, nome, peso):
    """tira `peso(t/L)` do idle(0) de um clipe de pose inteira (o jogo soma o idle por baixo)."""
    base = m.clips["idle"][2][0][1]
    length, loop, frames = m.clips[nome]
    novo = []
    for t, pose in frames:
        w, d = max(0.0, min(1.0, peso(t / length))), {}
        for bone in m.bones:
            a, b = pose.get(bone, {}), base.get(bone, {})
            d[bone] = {"r": [x - w * y for x, y in zip(a.get("r", (0, 0, 0)), b.get("r", (0, 0, 0)))],
                       "p": [x - w * y for x, y in zip(a.get("p", (0, 0, 0)), b.get("p", (0, 0, 0)))],
                       "s": [x / (1 + (y - 1) * w) for x, y in zip(a.get("s", (1, 1, 1)), b.get("s", (1, 1, 1)))]}
        novo.append((t, d))
    m.clips[nome] = (length, loop, novo)


# ================================================================ 2. CASULO QUEBRA-JURAS
SKIN = pal("5e4c6c", "85708f", "a48cb0", "c2adcc")
TUNIC = pal("1c1b24", "292834", "383848", "4d4e60")
SLATE = pal("22222c", "31333f", "434756", "585f6e")
PETAL_IN = pal("170c1b", "3a2741", "503757", "7a5a82")
PETAL_OUT = pal("120a16", "31213a", "45304c", "6b4e74")
PETAL_IN2 = pal("100814", "271830", "382541", "5a4062")
PETAL_OUT2 = pal("0e0712", "22152a", "31203a", "4e3756")
THORN = pal("14110c", "25201a", "3a3426", "5c5238")
# (y da base, inclinação, comprimento, largura, z)
PETALS = ((19.8, 74, 13.0, 7.2, 2.3), (18.4, 37, 13.0, 7.8, 3.1), (16.0, 0, 11.6, 8.4, 3.9),
          (14.4, -38, 12.4, 7.8, 3.3), (13.2, -74, 10.4, 6.6, 2.5))
CUTS = ((0.0, .36), (.32, .70), (.66, 1.0))
CURL = (14, 40, 68)


def petal_paint(s0, s1, s, seg, alt=False):
    """uma pétala contínua pelas três placas: contorno escuro, aro claro, nervuras."""
    def paint(f, u, v, W, H):
        if f not in ("north", "south"):
            return None
        a = s0 + (s1 - s0) * plate_u(f, u, W, s)
        t = (v + .5 - H / 2) / (H / 2)
        hw = max(0.0, math.sin(math.pi * min(.97, .12 + .86 * a ** .9))) ** .42
        hw *= 1 - .10 * (a > .93 and abs(t) < .18)  # entalhe na ponta
        if abs(t) > hw or a > .995:
            return None
        p = (PETAL_IN2 if alt else PETAL_IN) if f == "north" else (PETAL_OUT2 if alt else PETAL_OUT)
        edge = hw - abs(t)
        if edge < 2.0 / H or a > .965:
            return p[0]
        if edge < 4.2 / H or a > .925:
            return p[3]
        r = t / hw
        for k, a0, a1 in ((0.0, .05, .82), (-.42, .22, .72), (.42, .26, .76), (-.70, .46, .64), (.70, .40, .60)):
            if a0 < a < a1 and abs(r - k * min(1, a * 1.6)) < 1.1 / H:
                return p[0] if k == 0 else p[1]
        if a < .24:
            return p[1]
        return p[3] if (.45 < a < .70 and -.34 < r < -.10) else p[2]
    return paint


def wing_paint(s):
    """asa de renda: contorno, nervuras e miolo furado em xadrez (como a grade clara do desenho)."""
    def paint(f, u, v, W, H):
        if f not in ("north", "south"):
            return None
        a = plate_u(f, u, W, s)
        t = (v + .5 - H / 2) / (H / 2)
        hw = max(0.0, math.sin(math.pi * min(.97, .05 + .9 * a ** 1.25))) ** .8
        if abs(t) > hw:
            return None
        if hw - abs(t) < 2.2 / H or a > .97:
            return hexc("8d8399")
        r = t / max(hw, .01)
        if any(abs(r - k * a) < 1.3 / H for k in (0, .55, -.55)):
            return hexc("a79fb4")
        if abs(a - .62) < .035 and abs(r) < .2:
            return (hexc("8dffb0"), True)
        return hexc("d8d2e2") if (u + v) % 2 == 0 else None
    return paint


def build_casulo():
    m = Rig("quebra_jura_casulo")
    biped(m, 11.0, 6.1, 1.2, 1.55, 11.6, (0, 20.4, 0))
    for side, s, t in SIDES:
        sh, el, ha = (3.6 * s, 18.8, 0), (4.3 * s, 14.2, .2), (4.5 * s, 9.6, -.5)
        m.bone(f"{side}Arm", "body", sh, tip=el)
        m.bone(f"{side}Forearm", f"{side}Arm", el, tip=ha)
    m.bone("saia_f", "hips", (0, 12.2, -1.9))
    m.bone("saia_b", "hips", (0, 12.2, 1.9))
    seg_pts = {}
    for side, s, t in SIDES:
        for i, (y, phi, L, W, z) in enumerate(PETALS):
            base = [1.5 * s, y, z]
            pts, p = [base], base
            for k, (a0, a1) in enumerate(CUTS):
                end = add(p, mv(euler((0, CURL[k] * s, phi * s)), (L * (a1 - a0) * s, 0, 0)))
                nxt = add(p, mv(euler((0, CURL[k] * s, phi * s)), (L * ((CUTS[k + 1][0] if k < 2 else a1) - a0) * s, 0, 0)))
                pts.append(nxt)
                p = nxt
            seg_pts[(t, i)] = pts
            m.bone(f"petala_{t}{i}", "body", pts[0])
            m.bone(f"petala_{t}{i}m", f"petala_{t}{i}", pts[1])
            m.bone(f"petala_{t}{i}p", f"petala_{t}{i}m", pts[2])
        m.bone(f"{side}Wing", "body", (1.2 * s, 19.0, 4.6))

    # ---- tronco: túnica rasgada
    neckline = pixmap(["ssssssssss", ".ssssssss.", "..ssssss..", "...ssss...", "....sg....", "....g.....", "..........",
                       "..........", "..........", "..........", "..........", "..........", "..........", ".........."],
                      {"s": "a48cb0", "g": "8dffb0"}, cloth(TUNIC, 1), glow="g")
    m.box("body", "torso", (-2.8, 12.2, -1.8), (2.8, 19.0, 1.8), per(cloth(TUNIC, 1), north=neckline))
    m.box("body", "ombros", (-3.9, 17.0, -2.1), (3.9, 19.7, 2.1),
          per(hem(cloth(SLATE, 0), (0, 3, 1, 4, 0, 2, 1), 1), up=cloth(SLATE, 0),
              north=hem(pixmap(["....ssssss....", ".....ssss.....", "......ss......", "..............", "..............", ".............."],
                               {"s": "a48cb0"}, cloth(SLATE, 0)), (0, 3, 1, 4, 0, 2, 1), 1)))
    m.box("body", "pescoco", (-1.1, 19.0, -1.1), (1.1, 21.0, 1.1), cloth(SKIN, 0, False))
    m.box("hips", "quadril", (-2.6, 10.0, -1.6), (2.6, 12.6, 1.6), cloth(TUNIC, 0))
    belt = pal("241710", "3a271b", "543a28", "745236")
    m.box("body", "cinto", (-3.0, 11.9, -2.1), (3.0, 13.2, 2.1), cloth(belt, 0, False))
    m.box("body", "st_fivela", (1.0, 11.7, -2.45), (2.4, 13.4, -2.0), cloth(pal("26261f", "454536", "5f5f4a", "83836a"), 0, False))
    m.box("saia_f", "saia_f", (-2.9, 6.6, -2.3), (2.9, 12.2, -1.6), hem(cloth(TUNIC, 2), (1, 5, 2, 7, 0, 4, 3, 6), 0),
          rot=[5, 0, 0], pivot=[0, 12.2, -1.9])
    m.box("saia_f", "saia_f_tira", (-2.5, 7.6, -2.7), (-.6, 12.0, -2.2), hem(cloth(SLATE, 3), (2, 4, 0, 3), 1),
          rot=[7, 0, -3], pivot=[-1.5, 12, -2.4])
    m.box("saia_f", "saia_f_tira2", (1.0, 8.6, -2.65), (2.7, 12.0, -2.15), hem(cloth(SLATE, 1), (0, 3, 1, 4), 2),
          rot=[8, 0, 4], pivot=[1.8, 12, -2.4])
    m.box("saia_b", "saia_b", (-2.9, 6.0, 1.6), (2.9, 12.2, 2.3), hem(cloth(TUNIC, 3), (3, 0, 6, 2, 7, 1, 5), 1),
          rot=[-6, 0, 0], pivot=[0, 12.2, 1.9])
    for s, t in ((1, "r"), (-1, "l")):
        x0, x1 = sorted((2.5 * s, 3.1 * s))
        m.box("saia_f", f"saia_lado_{t}", (x0, 7.8, -1.8), (x1, 12.2, 1.8), hem(cloth(SLATE, 2), (2, 5, 0, 4, 1), s + 1),
              rot=[0, 0, 7 * s], pivot=[2.8 * s, 12.2, 0])

    # ---- duas rosas murchas (no lado esquerdo dele)
    rose = pal("0a070c", "151018", "241c28", "3d3042")
    core = [".oaa..", "oaaaoo", "oaooaa", "aaooao", "ooaaao", "..aoo."]
    for n, (cx, cy, cz) in enumerate(((-1.9, 16.6, -2.45), (-1.7, 12.5, -2.6))):
        b = "body"
        m.cbox(b, f"rosa{n}", (cx, cy, cz), (2.6, 2.6, 1.1),
               pixmap(core, {"o": "171019", "a": "55404f"}, cloth(rose, 0, False)), rot=[0, 0, 12 - 25 * n])
        m.cbox(b, f"rosa{n}_volta", (cx, cy, cz + .15), (2.2, 2.2, 1.0), cloth(rose, 1, False), rot=[0, 0, 57 - 25 * n])
        m.cbox(b, f"rosa{n}_folha", (cx - 1.3, cy - 1.1, cz + .2), (1.6, .9, .5), cloth(THORN, 0, False), rot=[0, 0, 34])
        m.cbox(b, f"rosa{n}_folha2", (cx + 1.3, cy - .9, cz + .2), (1.5, .8, .5), cloth(THORN, 1, False), rot=[0, 0, -30])

    # ---- cabeça: rosto triste de olhos fechados, veios, coroa de espinhos
    face = ["............",
            "............",
            "....d.......",
            ".....d......",
            "..bb....bb..",
            ".b........b.",
            "..kkk..kkk..",
            ".kddk..kddk.",
            "..t..ll..t..",
            "..t..ll..t..",
            "..d......d..",
            "....kkkk....",
            "...k....k...",
            "............"]
    colors = {"k": "2a1b36", "d": "735c84", "b": "6c567e", "t": "7a6290", "l": "d2bfda"}
    side_veins = pixmap(["............", "............", "...d........", "....d.......", "....d.......", ".....dd.....",
                         "............", "............", "........d...", ".......d....", "......d.....", "............",
                         "............", "............"], colors, cloth(SKIN, 1, False))
    m.box("head", "cranio", (-3.0, 20.5, -3.0), (3.0, 27.4, 2.8),
          per(side_veins, north=pixmap(face, colors, cloth(SKIN, 0, False)), up=cloth(SKIN, 0, False), down=cloth(SKIN, 1, False)))
    for s, t in ((1, "r"), (-1, "l")):
        x0, x1 = sorted((2.95 * s, 4.1 * s))
        m.box("head", f"orelha_{t}", (x0, 22.8, -.4), (x1, 25.2, .2),
              pixmap(["o.", "oo", "po", "pp", ".p"] if s > 0 else [".o", "oo", "op", "pp", "p."],
                     {"o": "c2adcc", "p": "85708f"}, cloth(SKIN, 0, False)), rot=[0, 26 * s, 0], pivot=[3 * s, 24, 0])
    bk = cloth(THORN, 0, False)
    m.cbox("head", "coroa_topo", (-.6, 27.45, .1), (.8, .5, 6.6), bk, rot=[0, 34, 0])
    m.cbox("head", "coroa_topo2", (.8, 27.5, -.3), (.8, .5, 6.0), bk, rot=[0, -48, 0])
    m.box("head", "coroa_f", (-3.7, 25.9, -3.7), (3.7, 27.0, -2.9), links(THORN, horiz=True))
    m.box("head", "coroa_b", (-3.7, 26.1, 2.7), (3.7, 27.2, 3.5), links(THORN, horiz=True, phase=1))
    for s, t in ((1, "r"), (-1, "l")):
        x0, x1 = sorted((2.9 * s, 3.7 * s))
        m.box("head", f"coroa_{t}", (x0, 26.0, -3.0), (x1, 27.1, 2.8), links(THORN, horiz=True, phase=2))
    m.cbox("head", "coroa_trama", (-1.1, 26.7, -3.75), (4.8, .7, .6), bk, rot=[0, 0, 13])
    m.cbox("head", "coroa_trama2", (1.5, 26.5, -3.8), (4.2, .7, .5), bk, rot=[0, 0, -16])
    for i, (x, z, h, rz, rx) in enumerate(((-3.4, -3.2, 2.2, 34, 14), (-1.5, -3.4, 1.4, -24, 18), (.6, -3.4, 2.0, 18, 16),
                                           (2.4, -3.3, 1.3, 38, 12), (3.4, -3.0, 2.4, -36, 10), (-3.4, .2, 1.8, 40, 0),
                                           (3.4, -.4, 1.6, -42, 0), (-2.0, 3.0, 2.3, 20, -20), (1.2, 3.1, 1.7, -28, -16),
                                           (3.2, 2.8, 2.0, -34, -14))):
        m.box("head", f"espinho{i}", (x - .28, 26.6, z - .28), (x + .28, 26.8 + h, z + .28), cloth(THORN, 0, False),
              rot=[rx, 0, rz], pivot=[x, 26.8, z])

    # ---- braços e pernas finos, com veios
    def veined(seed):
        return pixmap([[". .", "d..", ".d.", ".d.", "..d", "...", "...", "..."],
                       ["...", "...", "..d", ".d.", "d..", "d..", "...", "..."],
                       ["...", ".d.", "...", "...", "d..", ".d.", "..d", "..."]][seed % 3], {"d": "7a6290", " ": "a48cb0"},
                      cloth(SKIN, seed, False))
    for side, s, t in SIDES:
        sh, el, ha = (m.bones[f"{side}Arm"]["pivot"], m.bones[f"{side}Forearm"]["pivot"], m.bones[f"{side}Forearm"]["tip"])
        a, fa = f"{side}Arm", f"{side}Forearm"
        m.seg(a, f"braco_{t}", sh, el, 1.9, 1.9, veined(1 + s), .4)
        m.seg(a, f"manga_{t}", sh, add(sh, [q - p for p, q in zip(sh, el)], .55), 2.5, 2.7, hem(cloth(SLATE, 2 + s), (0, 3, 1, 4), s), .5)
        m.seg(fa, f"antebraco_{t}", el, ha, 1.75, 1.75, veined(2 + s), .3)
        m.cbox(fa, f"mao_{t}", (ha[0], ha[1] - .5, ha[2]), (1.9, 2.2, 1.6), cloth(SKIN, 3, False))
        x = 1.55 * s
        m.box(f"{side}Leg", f"coxa_{t}", (x - 1.1, 5.8, -1.15), (x + 1.1, 11.4, 1.15), veined(0 + s))
        m.box(f"{side}Shin", f"canela_{t}", (x - 1.0, 1.0, -1.0), (x + 1.0, 6.4, 1.0), veined(1 + s))
        m.box(f"{side}Foot", f"pe_{t}", (x - 1.1, 0, -2.2), (x + 1.1, 1.4, 1.1), cloth(SKIN, 1, False))

    # ---- pétalas: três placas recortadas por pétala, cada uma no seu osso, e nervura em volume
    for side, s, t in SIDES:
        for i, (y, phi, L, W, z) in enumerate(PETALS):
            pts = seg_pts[(t, i)]
            for k, (a0, a1) in enumerate(CUTS):
                bone = f"petala_{t}{i}" + ("", "m", "p")[k]
                p = pts[k]
                x0, x1 = sorted((p[0], p[0] + L * (a1 - a0) * s))
                dz = .05 * k
                m.box(bone, f"petala_{t}{i}_{k}", (x0, p[1] - W / 2, p[2] - .3 + dz), (x1, p[1] + W / 2, p[2] + .3 + dz),
                      petal_paint(a0, a1, s, k, i % 2 == 1), rot=[0, CURL[k] * s, phi * s], pivot=list(p))
                if k < 2:
                    ln = L * (a1 - a0) * .92
                    x0, x1 = sorted((p[0], p[0] + ln * s))
                    th = (1.3, .9)[k]
                    m.box(bone, f"nervura_{t}{i}_{k}", (x0, p[1] - th / 2, p[2] + dz), (x1, p[1] + th / 2, p[2] + th * .8 + dz),
                          cloth(PETAL_OUT, k, False), rot=[0, CURL[k] * s, phi * s], pivot=list(p))

    # ---- miolo nas costas e as duas asas
    bud = ["oooooooo", "obbbbbbo", "obaaaabo", "obagGabo", "obaGgabo", "obaaaabo", "obbbbbbo", "oooooooo"]
    m.box("body", "miolo", (-2.3, 14.2, 1.8), (2.3, 18.8, 5.0),
          per(cloth(PETAL_IN, 0, False), south=pixmap(bud, {"o": "140c18", "b": "3b2642", "a": "54385c", "g": "5fd66a", "G": "c8ffd8"},
                                                        cloth(PETAL_IN, 0, False), glow="gG")))
    m.box("body", "miolo_anel", (-1.6, 14.9, 4.8), (1.6, 18.1, 5.7), cloth(PETAL_OUT, 1, False), rot=[0, 0, 45], pivot=[0, 16.5, 5.2])
    for side, s, t in SIDES:
        x0, x1 = sorted((1.2 * s, 14.2 * s))
        m.box(f"{side}Wing", f"asa_{t}", (x0, 19.2, 4.6), (x1, 24.0, 5.0), wing_paint(s), rot=[0, 0, 33 * s], pivot=[1.2 * s, 20.6, 4.8])
        x0, x1 = sorted((1.2 * s, 9.0 * s))
        m.box(f"{side}Wing", f"asa2_{t}", (x0, 16.4, 4.8), (x1, 19.6, 5.2), wing_paint(s), rot=[0, 0, -20 * s], pivot=[1.2 * s, 18.6, 5.0])
        m.cbox(f"{side}Wing", f"asa_raiz_{t}", (2.2 * s, 19.3, 4.7), (2.4, .9, .9), cloth(SKIN, 1, False), rot=[0, 0, 24 * s])
    casulo_anims(m)
    write(m, metals=("st_",))


# poses das pétalas como direções (lado direito: +x para fora, -z para a frente): 3 trechos + largura
def petal_shape(i, dirs, up):
    y, phi = PETALS[i][0], PETALS[i][1]
    Q = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    out = []
    for k, d in enumerate(dirs):
        R = euler((0, CURL[k], phi))
        T = mmul(frame(d, up), mt(frame(mv(R, (1, 0, 0)), mv(R, (0, 1, 0)))))
        out.append(to_euler(mmul(mt(Q), T)))
        Q = T
    return out


def star(angles, z, tip=0):
    shapes = []
    for i, (a, zz) in enumerate(zip(angles, z)):
        c, sn = math.cos(math.radians(a)), math.sin(math.radians(a))
        d = [(c, sn, zz * .4), (c, sn, zz), (c, sn + tip, zz * 1.5)]
        shapes.append(petal_shape(i, d, (-sn, c, 0)))
    return shapes


# guarda: só rotação na base (x, y, z do lado direito), achada por busca para cobrir rosto e tronco de frente e 3/4
GUARD = [[r, (0, 0, 0), (0, 0, 0)] for r in ((-66.7, 53.3, 41.0), (2.6, 89.3, -49.9), (89.8, 59.8, 34.1),
                                              (86.6, 14.5, 24.9), (43.4, 1.9, 1.3))]
SPIRE = [petal_shape(i, ((.12 + .13 * i, 1, .1), (.04 + .05 * i, 1, -.05), (-.42 + .02 * i, .9, -.15)), (-1, .08 + .05 * i, 0))
         for i in range(5)]
BURST = star((76, 40, 3, -34, -64), (-.1, -.18, -.25, -.18, -.1))
LIMP = star((46, 10, -22, -52, -80), (.05, -.05, -.1, -.1, -.1), -.3)
ZERO = [[(0, 0, 0)] * 3 for _ in range(5)]


def pet(shape=None, weight=1.0, **kw):
    """parâmetros das 45 rotações de pétala (lado direito) + outros."""
    out = dict(kw)
    if shape is not None:
        for i in range(5):
            for k in range(3):
                for c in range(3):
                    out[f"e{i}{k}{c}"] = shape[i][k][c] * weight
    return out


CAS_REST = dict(BASE, **pet(ZERO), **{f"{k}{i}": 0 for i in range(5) for k in ("yaw", "tip", "rot")},
                big=1.0, inx=0, inz=0, inzl=0, plift=0, ael=0, afw=0, ain=0, wing=0, wup=0)


def casulo_pose(m):
    def fn(P, prev):
        pose = base_pose(m, P, prev)
        for side, s, t in SIDES:
            # braços: ael = abre para o lado, afw = vai à frente, ain = cruza sobre o peito
            el, ha = m.bones[f"{side}Forearm"]["pivot"], m.bones[f"{side}Forearm"]["tip"]
            sh = m.bones[f"{side}Arm"]["pivot"]
            up = mv(mats((P["afw"], 0, 0), (0, 0, s * P["ael"])), [b - a for a, b in zip(sh, el)])
            lo = mv(mats((P["afw"] + P["ain"] * .9, s * P["ain"] * .9, 0), (0, 0, s * P["ael"] - s * P["ain"] * .55)),
                    [b - a for a, b in zip(el, ha)])
            pose[f"{side}Arm"] = {}
            pose[f"{side}Forearm"] = {}
            M = m.world(pose)["body"][0]
            aim(m, pose, f"{side}Arm", mv(M, unit(up)), prev)
            aim(m, pose, f"{side}Forearm", mv(M, unit(lo)), prev)
            for i, (y, phi, L, W, z) in enumerate(PETALS):
                b = f"petala_{t}{i}"
                e = [[P[f"e{i}{k}0"], s * P[f"e{i}{k}1"], s * P[f"e{i}{k}2"]] for k in range(3)]
                e[0][1] += s * P[f"yaw{i}"]
                e[0][2] += s * P[f"rot{i}"]
                e[2][1] += s * P[f"tip{i}"]
                pose[b] = {"r": e[0], "p": [-s * P["inx"], P["plift"], -(P["inz"] + (P["inzl"] if s < 0 else 0))],
                           "s": [P["big"]] * 3}
                pose[b + "m"] = {"r": e[1]}
                pose[b + "p"] = {"r": e[2]}
            pose[f"{side}Wing"] = {"r": [0, s * -P["wing"], s * P["wup"]]}
        pose["saia_f"] = {"r": [max(0, max(pose["rightLeg"]["r"][0], pose["leftLeg"]["r"][0])) * .8, 0, 0]}
        pose["saia_b"] = {"r": [min(0, min(pose["rightLeg"]["r"][0], pose["leftLeg"]["r"][0])) * .8, 0, 0]}
        for bone in ("saia_f", "saia_b", "rightWing", "leftWing"):
            low = lows(m, pose, lambda c: c["bone"] == bone)
            if low < .1:
                raise_bone(m, pose, bone, .1 - low)
        core = lambda c: not c["bone"].startswith(("petala", "saia"))
        low = lows(m, pose, core)
        if low < -.05:
            pose["root"]["p"][1] -= low
        for side, s, t in SIDES:  # pétalas não atravessam o chão
            for i in range(5):
                b = f"petala_{t}{i}"
                chain = (b, b + "m", b + "p")
                for bone in chain:
                    sub = chain[chain.index(bone):]
                    low = lows(m, pose, lambda c: c["bone"] in sub)
                    if low < .1:
                        raise_bone(m, pose, bone, .1 - low)
        return pose
    return fn


def casulo_anims(m):
    R = dict(CAS_REST)
    TAU = 2 * math.pi

    def idle(t):
        a = TAU * t / 3.0
        br = math.sin(a)
        P = dict(R, bx=-2 + 1.2 * br, hx=-7 + 1.5 * math.sin(a - .8), hr=4 * math.sin(a * .5) * (1 - math.cos(a)) / 2,
                 wing=6 * math.sin(a * 2), wup=2 * br, ael=1.5 * br)
        for i in range(5):
            P[f"yaw{i}"] = 3 * math.sin(a - .5 * i)
            P[f"tip{i}"] = 5 * math.sin(a - .5 * i - .6)
        return P

    def move(t):
        ph = t / 1.0
        a = TAU * ph
        P = dict(R, crouch=1.3 + .3 * math.cos(2 * a), bx=-8, by=6 * math.sin(a), hy=-5 * math.sin(a), hx=-4,
                 wing=14 * math.sin(a * 2), ael=4)
        for i in range(5):
            P[f"yaw{i}"] = -6 + 5 * math.sin(2 * a - .5 * i)
            P[f"tip{i}"] = -8 + 6 * math.sin(2 * a - .5 * i - .8)
            P[f"rot{i}"] = 2.5 * math.sin(2 * a - .4 * i)
        P["rfz"], P["rfy"] = gait(ph, 9.0, 2.4)
        P["lfz"], P["lfy"] = gait(ph + .5, 9.0, 2.4)
        return P

    start = {**R, "bx": -2, "hx": -7}
    home = dict(bx=-2, hx=-7)
    # preparo: as pétalas sobem num botão alto e pontudo acima da cabeça, o corpo fica à mostra e agachado
    spire = pet(SPIRE, big=1.36, plift=3.0, ain=75, afw=25, crouch=2.6, bx=-6, hx=-4, wing=-30, wup=26,
                rfz=-1.6, lfz=1.6, inz=-.6)
    pre = pet(SPIRE, .35, big=1.0, crouch=1.2, ain=30, bx=-4, hx=-12)
    w_end = dict(spire, crouch=3.6, bx=-9, hx=-9, big=1.42, plift=3.6)
    windup = track(R, [(0, home, "lin"), (.2, pre, "io"), (.55, spire, "back"), (.8, w_end, "io")])
    # golpe: desabam e abrem de uma vez, numa estrela chata
    burst = pet(BURST, big=1.45, ael=72, afw=8, bx=9, hx=14, crouch=2.6, rfz=-3.2, lfz=3.2, wing=30, wup=-14, inz=.4, inx=-.6)
    mid = pet(star((84, 66, 46, 22, -8), (-.3, -.4, -.45, -.4, -.3)), big=1.32, ael=40, crouch=3.0, hx=-6, rfz=-2.4, lfz=2.4)
    s_end = dict(burst, crouch=3.0, big=1.38, bx=6, **{f"rot{i}": -4 for i in range(5)})
    attack = track(R, [(0, w_end, "lin"), (.075, mid, "in"), (.15, burst, "lin"), (.35, s_end, "out")])
    # volta: pétalas moles e caídas, corpo tombado para a frente (abertura para bater)
    limp = pet(LIMP, big=1.14, ael=12, bx=-20, hx=-6, crouch=3.6, rfz=-2.6, lfz=2.6, wup=-24)
    recovery = track(R, [(0, s_end, "lin"), (.3, limp, "out"), (.55, dict(limp, bx=-17, hx=-4), "io"),
                         (.75, pet(LIMP, .22, big=1.0, bx=-6, hx=-10, crouch=1.2, rfz=-.8, lfz=.8), "io"),
                         (.9, home, "io")])
    # guarda: casulo fechado à frente. A escala só cresce ao fechar e só diminui ao abrir.
    G = pet(GUARD, inx=-.1, inz=1.78, inzl=-.45, plift=.6, big=1.09, ain=80, afw=26, crouch=2.4, bx=-7, hx=-10,
            wing=-40, wup=-6)
    guard_in = track(R, [(0, home, "lin"), (.34, G, "io"), (.4, G, "lin")])

    def guard(t):
        a = TAU * t / 2.0
        P = {**R, **G}
        P["big"] = G["big"] + .012 * (1 - math.cos(a)) / 2
        P["bx"] = G["bx"] + 1.0 * math.sin(a)
        return P

    guard_out = track(R, [(0, G, "lin"), (.4, home, "io")])
    flinch = pet(LIMP, -.25, bx=15, by=10, hx=-24, hr=10, hz_=1.0, crouch=1.0, ael=26, afw=-20, wing=24, wup=16)
    hit = track(R, [(0, home, "lin"), (.075, flinch, "out"), (.175, dict(flinch, bx=9), "io"), (.35, home, "io")])
    knee = pet(LIMP, .7, crouch=6.4, bx=-16, hx=-30, rfz=4.6, lfz=3.6, ael=14, wup=-20)
    down = pet(LIMP, crouch=8.6, hz_=1.2, bx=-70, hx=-6, hr=20, bz=-7, ael=34, afw=30, rfz=6.0, lfz=5.0, wing=-30,
               wup=-40, big=1.05)
    death = track(R, [(0, home, "lin"), (.2, dict(flinch, bx=18, **pet(BURST, .5, big=1.2)), "out"),
                      (.6, knee, "in"), (.8, dict(knee, bx=-10), "io"), (1.1, down, "in"), (1.2, dict(down, bx=-68), "io")])
    w0 = idle(0)
    bake(m, casulo_pose(m), [("idle", 3.0, "loop", idle, None), ("move", 1.0, "loop", move, "idle"),
                             ("windup", .8, "hold", windup_from(windup, w0), "idle"),
                             ("attack", .35, "hold", attack, "windup"),
                             ("recovery", .9, "once", to_idle(recovery, w0, .9, .25), "attack"),
                             ("hit", .35, "once", to_idle(windup_from(hit, w0), w0, .35, .15), "idle"),
                             ("death", 1.2, "hold", windup_from(death, w0), "idle"),
                             ("guard_in", .4, "hold", windup_from(guard_in, w0), "idle"),
                             ("guard", 2.0, "loop", guard, "guard_in"),
                             ("guard_out", .4, "once", to_idle(guard_out, w0, .4, .2), "guard")])


def windup_from(fn, start, blend=.12):
    """o clipe começa exatamente na pose de idle(0)."""
    def at(t):
        P = fn(t)
        if t >= blend:
            return P
        k = 1 - t / blend
        k = k * k * (3 - 2 * k)
        first = fn(0)
        return {n: P[n] + (start[n] - first[n]) * k for n in P}
    return at


def to_idle(fn, end, length, blend):
    """o clipe termina exatamente na pose de idle(0)."""
    def at(t):
        P = fn(t)
        if t <= length - blend:
            return P
        k = (t - (length - blend)) / blend
        k = k * k * (3 - 2 * k)
        last = fn(length)
        return {n: P[n] + (end[n] - last[n]) * k for n in P}
    return at


# ================================================================ 3. CARCEREIRO BESTEIRO
BLUE = pal("121a30", "192441", "283f68", "36537e")
BLUE_D = pal("0d1324", "131b33", "1c2b4c", "2a4066")
COP = pal("3f241a", "6f4029", "9a5a36", "c4835a")
WOOD = pal("2a1b12", "55371f", "7a532f", "a27a4a")
LEATHER = pal("1f130e", "35221a", "503426", "704b35")
IRON = pal("26252b", "57555e", "85838d", "bebcc6")
GREY = pal("4a4248", "6a5f66", "8a7f86", "ada3a8")
GRIP = (0, 16.0, -1.0)
NUT_COCK, NUT_FREE = (0, 17.4, -2.0), (0, 17.0, -10.0)
BES_REST = dict(BASE, gx=3.6, gy=16.8, gz=-4.4, yaw=40, pitch=-22, roll=0, nut=1.0, shk=1.0, pull=0, drop=0, key=0,
                by=-18, hy=18, mete=0, gsl=0)


def build_besteiro():
    m = Rig("carcereiro_besteiro")
    biped(m, 11.4, 6.7, 2.0, 2.9, 12.2, (0, 22.4, -.3))
    for side, s, t in SIDES:
        sh, el, ha = (5.4 * s, 20.6, 0), (6.6 * s, 15.6, .2), (6.8 * s, 10.4, -.3)
        m.bone(f"{side}Arm", "body", sh, tip=el)
        m.bone(f"{side}Forearm", f"{side}Arm", el, tip=ha)
        m.bone(f"saia_f{t}", "hips", (2.6 * s, 11.8, -2.8))
    m.bone("saia_b", "hips", (0, 11.8, 2.8))
    m.bone("chaves", "body", (4.4, 12.0, -3.4), tip=(4.4, 4, -3.4))
    m.bone("besta", "body", GRIP)
    for side, s, t in SIDES:
        m.bone(f"corda_{t}", "besta", (10.6 * s, 16.6, -5.7))
    m.bone("grilhao", "besta", (0, 16.2, -12.6))

    # ---- capacete de cobre rebitado com fenda
    slit = ["..............", "..............", "..............", "..............", "..............", "..............",
            ".dddddddddddd.", ".kkkkkkkkkkkk.", ".kkGGkkkkGGkk.", ".kkkkkkkkkkkk.", "..............", "..............",
            "..............", "..............", "..............", "..............", "..............", ".............."]
    front = pixmap(slit, {"k": "0c0808", "d": "4a2a1c", "G": "7fd8ff"}, copper(COP, 0, ((.66, .06, 1), (.04, .80, 3)), True), glow="G")
    m.box("head", "cu_elmo", (-3.9, 22.6, -3.5), (3.9, 30.8, 3.3),
          per(copper(COP, 1, ((.15, .5, 2), (.55, .2, 0)), True), north=front))
    m.box("head", "cu_elmo_tampa", (-4.1, 30.2, -3.7), (4.1, 31.6, 3.5), copper(COP, 2, ((.2, .1, 1), (.6, .5, 3))))
    band = pal("5a3322", "8a5032", "b06c42", "e0a270")
    m.box("head", "cu_nasal", (-.75, 22.0, -4.1), (.75, 32.1, -3.4),
          pixmap(["..", "b.", "..", "..", "a.", "..", "..", "b.", "..", ".."], {"a": "5a3322", "b": "e3a86e"}, copper(band, 0, ((0, .7, 2),))))
    m.box("head", "cu_espinha", (-.75, 31.6, -3.6), (.75, 32.3, 3.6), copper(band, 1, ((0, .3, 2),)))
    m.box("head", "cu_espinha_tras", (-.75, 23.2, 3.2), (.75, 31.9, 3.7), copper(band, 2, ((0, .5, 3),), True))
    m.box("head", "cu_elmo_queixo", (-3.4, 21.9, -3.8), (3.4, 23.2, 1.4), copper(pal("2c1a12", "4a2c1d", "6f4029", "9a5a36"), 0, ((.6, .2, 3),)))

    # ---- manto azul-escuro, ombreiras e corrente em diagonal
    m.box("body", "tronco", (-4.5, 12.6, -2.7), (4.5, 22.0, 2.7), cloth(BLUE, 1))
    m.box("body", "gola", (-3.7, 21.2, -3.1), (3.7, 23.2, 3.3), cloth(BLUE_D, 0, False))
    m.box("body", "peito_aba", (-4.7, 17.6, -3.05), (.4, 21.8, -2.6), hem(cloth(BLUE, 3), (0, 2, 1, 1, 2, 0), 0))
    for side, s, t in SIDES:
        x0, x1 = sorted((3.8 * s, 7.6 * s))
        m.box("body", f"ombro_{t}", (x0, 20.4, -3.3), (x1, 23.0, 3.3), cloth(pal("172142", "213158", "304a78", "456596"), 1 + s))
        x0, x1 = sorted((5.2 * s, 8.3 * s))
        m.box(f"{side}Arm", f"ombro2_{t}", (x0, 17.6, -2.7), (x1, 21.2, 2.7), hem(cloth(BLUE, 2 + s), (0, 1, 2, 0, 1), s + 1))
    def chain(bone, name, p0, p1, phase=0, w=1.2, d=.8, p=None):
        m.seg(bone, f"ch_{name}", p0, p1, w, d, links(p or pal("1f120c", "4f2f1f", "70432c", "a86e4a"), phase=phase), .3)
    chain("body", "diag_f", (-5.2, 22.8, -3.5), (3.8, 13.4, -3.3), 0)
    chain("body", "diag_b", (-5.2, 22.8, 3.55), (3.8, 13.4, 3.4), 2)
    m.box("body", "ch_diag_topo", (-5.8, 22.6, -3.6), (-4.6, 23.7, 3.6), links(pal("1f120c", "4f2f1f", "70432c", "a86e4a")))

    # ---- cinto, fivela, grilhões e chave no quadril direito
    m.box("body", "cinto", (-4.8, 11.6, -3.0), (4.8, 13.6, 3.0), cloth(LEATHER, 0, False))
    m.box("body", "st_fivela", (-1.2, 11.4, -3.5), (1.2, 13.8, -2.9),
          pixmap([".....", ".ooo.", ".ooo.", ".ooo.", "....."], {"o": "201f24"}, cloth(IRON, 0, False)))

    def shackle(bone, name, cx, cy, cz, w, h, d=.8, bar=.8):
        ir = cloth(IRON, 0, False)
        m.box(bone, f"st_{name}_t", (cx - w / 2, cy + h / 2 - bar, cz - d / 2), (cx + w / 2, cy + h / 2, cz + d / 2), ir)
        m.box(bone, f"st_{name}_b", (cx - w / 2, cy - h / 2, cz - d / 2), (cx + w / 2, cy - h / 2 + bar, cz + d / 2), ir)
        for s, t in ((1, "r"), (-1, "l")):
            x0, x1 = sorted((cx + s * (w / 2 - bar), cx + s * w / 2))
            m.box(bone, f"st_{name}_{t}", (x0, cy - h / 2 + bar, cz - d / 2), (x1, cy + h / 2 - bar, cz + d / 2), ir)
    chain("chaves", "g1", (5.3, 12.2, -3.3), (6.8, 9.2, -4.5), 1, 1.2, .7)
    shackle("chaves", "gri1", 7.0, 7.2, -4.6, 3.8, 4.4)
    chain("chaves", "g2", (3.7, 12.2, -3.45), (3.6, 7.6, -4.9), 3, 1.2, .7)
    shackle("chaves", "gri2", 3.4, 5.6, -5.0, 3.6, 4.2)
    chain("chaves", "g3", (1.4, 12.0, -3.5), (.4, 6.0, -4.9), 0, .8, .6)
    iron_c = cloth(pal("3a2a20", "6a5040", "8a6a50", "b08c68"), 0, False)
    m.box("chaves", "st_chave_aro", (-.4, 4.6, -5.2), (1.2, 6.2, -4.7), pixmap(["....", ".oo.", ".oo.", "...."], {"o": "231a14"}, iron_c))
    m.box("chaves", "st_chave_haste", (.1, 2.4, -5.1), (.7, 4.8, -4.75), iron_c)
    m.box("chaves", "st_chave_dente", (.6, 2.4, -5.1), (1.5, 3.2, -4.75), iron_c)

    # ---- barra do casaco partida
    for side, s, t in SIDES:
        x0, x1 = sorted((.5 * s, 4.9 * s))
        m.box(f"saia_f{t}", f"saia_f_{t}", (x0, 3.0, -3.3), (x1, 11.8, -2.5), hem(cloth(BLUE, 2 + s), (0, 1, 2, 1, 0, 3, 1), 1 + s, BLUE[0]),
              rot=[5, 0, 9 * s], pivot=[2.6 * s, 11.8, -2.9])
        x0, x1 = sorted((2.8 * s, 5.4 * s))
        m.box(f"saia_f{t}", f"saia_f2_{t}", (x0, 4.2, -3.0), (x1, 11.6, -1.0), hem(cloth(BLUE_D, 1 + s), (1, 0, 2, 1, 3), s + 1),
              rot=[0, 0, 13 * s], pivot=[4 * s, 11.6, -2])
        x0, x1 = sorted((4.2 * s, 5.2 * s))
        m.box("hips", f"saia_lado_{t}", (x0, 5.2, -1.6), (x1, 11.8, 2.6), hem(cloth(BLUE, s + 1), (1, 2, 0, 3, 1), 2),
              rot=[0, 0, 15 * s], pivot=[4.7 * s, 11.8, 0])
    m.box("saia_b", "saia_b", (-4.9, 3.0, 2.3), (4.9, 11.8, 3.3), hem(cloth(BLUE_D, 3), (1, 0, 2, 0, 3, 1), 0, BLUE_D[0]),
          rot=[-6, 0, 0], pivot=[0, 11.8, 2.8])
    m.box("saia_b", "saia_b_pano", (-3.2, 4.6, 3.0), (3.2, 11.6, 3.8), hem(cloth(BLUE, 0), (0, 2, 1, 3), 1),
          rot=[-8, 0, 0], pivot=[0, 11.6, 3.4])
    m.box("hips", "quadril", (-4.0, 9.8, -2.3), (4.0, 12.2, 2.3), cloth(BLUE_D, 0, False))

    # ---- pernas e botas
    for side, s, t in SIDES:
        x = 2.9 * s
        m.box(f"{side}Leg", f"coxa_{t}", (x - 1.6, 6.3, -1.6), (x + 1.6, 11.6, 1.6), cloth(LEATHER, 1))
        m.box(f"{side}Shin", f"canela_{t}", (x - 1.5, 2.0, -1.5), (x + 1.5, 7.0, 1.5), cloth(LEATHER, 2))
        m.box(f"{side}Shin", f"cu_joelho_{t}", (x - 1.8, 5.8, -2.1), (x + 1.8, 7.4, -1.2), copper(COP, s + 1, ((.5, .2, 3),)))
        m.box(f"{side}Foot", f"bota_{t}", (x - 2.0, 0, -2.6), (x + 2.0, 2.8, 2.0), cloth(WOOD, 3, False))
        m.box(f"{side}Foot", f"bota_bico_{t}", (x - 1.7, 0, -3.8), (x + 1.7, 1.8, -2.4), cloth(WOOD, 0, False))
        m.box(f"{side}Foot", f"bota_cano_{t}", (x - 2.2, 2.6, -2.2), (x + 2.2, 3.8, 2.2), cloth(LEATHER, 0, False))

    # ---- braços: o direito nu com traços azuis claros
    zig = ["......", "..GG..", "..GG..", "...GG.", "....G.", "..GGG.", "..G...", "..GG..", "...G..", "......", "......", "......"]
    zag = ["......", "......", "...G..", "..GG..", "..G...", "..GGG.", "....G.", "...GG.", "...G..", "......", "......", "......"]
    trace = lambda rows: pixmap(rows, {"G": "c4fbff"}, cloth(GREY, 0, False), glow="G")
    for side, s, t in SIDES:
        sh, el, ha = (m.bones[f"{side}Arm"]["pivot"], m.bones[f"{side}Forearm"]["pivot"], m.bones[f"{side}Forearm"]["tip"])
        a, fa = f"{side}Arm", f"{side}Forearm"
        m.seg(a, f"braco_{t}", sh, el, 3.0, 3.2, cloth(BLUE, 2 + s), .7)
        if s > 0:
            skin = per(trace(zig), south=trace(zag), east=trace(zig), west=trace(zag), up=cloth(GREY, 0, False), down=cloth(GREY, 0, False))
        else:
            skin = cloth(BLUE_D, 2)
        m.seg(fa, f"antebraco_{t}", el, ha, 2.8, 2.9, skin, .4)
        wr = [p + (q - p) * .72 for p, q in zip(el, ha)]
        m.seg(fa, f"cu_bracal_{t}", [p + (q - p) * .66 for p, q in zip(el, ha)], [p + (q - p) * .9 for p, q in zip(el, ha)], 3.5, 3.6,
              copper(COP, s + 2, ((.2, .1, 3),)), .15)
        m.seg(a, f"manga_{t}", [p + (q - p) * .72 for p, q in zip(sh, el)], [p + (q - p) * 1.05 for p, q in zip(sh, el)], 3.6, 3.8,
              per(trace(zag), north=trace(zig), up=cloth(BLUE, 1), down=cloth(BLUE, 1)) if s > 0 else cloth(BLUE, s + 1), .2)
        m.cbox(fa, f"mao_{t}", (ha[0], ha[1] - .5, ha[2]), (2.7, 2.6, 2.7), cloth(GREY, 1, False))
        m.cbox(fa, f"polegar_{t}", (ha[0] - 1.3 * s, ha[1], ha[2] - 1.0), (.9, 1.6, 1.0), cloth(GREY, 2, False))

    # ---- besta
    wood = cloth(WOOD, 1)
    plank = pixmap(["..........", "..........", ".aa....a..", "..........", "......aaa.", ".........."], {"a": "442c1b"}, cloth(WOOD, 0, False))
    m.box("besta", "coronha", (-1.1, 15.0, -10.6), (1.1, 17.0, .8), per(wood, east=plank, west=plank, up=plank))
    m.box("besta", "coice", (-1.25, 13.6, .4), (1.25, 16.8, 3.0), cloth(WOOD, 2))
    m.box("besta", "cu_coice", (-1.4, 13.4, 2.8), (1.4, 17.0, 3.8), copper(COP, 0, ((.2, .2, 0),)))
    m.box("besta", "trilho", (-.55, 16.9, -10.4), (.55, 17.5, -1.2), cloth(LEATHER, 0, False))
    m.box("besta", "punho", (-.6, 13.0, -.6), (.6, 15.2, .7), cloth(LEATHER, 1, False))
    m.box("besta", "cu_gatilho", (-.4, 13.8, -1.8), (.4, 15.1, -1.1), copper(COP, 3, ()))
    m.box("besta", "cu_abraco", (-1.35, 14.8, -5.6), (1.35, 17.2, -4.2), copper(COP, 1, ((.3, .4, 3),), True))
    m.box("besta", "cu_cabeca", (-1.6, 14.7, -12.0), (1.6, 17.5, -9.8), copper(COP, 2, ((.1, .5, 0), (.6, .1, 3))))
    for s, t in ((1, "r"), (-1, "l")):
        pts = ((1.2 * s, 16.3, -11.0), (5.4 * s, 16.4, -10.7), (8.8 * s, 16.5, -8.8), (10.8 * s, 16.6, -5.6))
        for k, (a, b) in enumerate(zip(pts, pts[1:])):
            c = [(p + q) / 2 for p, q in zip(a, b)]
            ln = math.dist(a, b) + .9
            ang = math.degrees(math.atan2(-(b[2] - a[2]) * s, (b[0] - a[0]) * s))
            w = (2.4, 2.2, 1.9)[k]
            m.cbox("besta", f"arco_{t}{k}", c, (ln, w + .2, w), copper(COP, k, ((.55, .2, 3),)) if k != 1 else cloth(WOOD, k + 1),
                   rot=[0, ang * s, 0], pivot=c)
        m.cbox("besta", f"cu_ponta_{t}", (10.9 * s, 16.6, -5.4), (1.9, 2.8, 1.9), copper(COP, 3, ()))
        # corda de corrente fina: nasce na ponta do arco e mira o nó
        x0, x1 = sorted((10.6 * s, 10.6 * s - 10.0 * s))
        m.box(f"corda_{t}", f"ch_corda_{t}", (x0, 16.2, -6.1), (x1, 17.0, -5.3), links(IRON, horiz=True, phase=1))
    # grilhão quadrado na ponta (some no tiro)
    shackle("grilhao", "boca", 0, 16.2, -14.4, 6.0, 6.0, 1.3, 1.4)
    m.box("grilhao", "st_boca_pino", (-.6, 15.6, -13.8), (.6, 16.8, -11.8), cloth(IRON, 0, False))
    besteiro_anims(m)
    write(m, metals=("cu_", "st_", "ch_"))


def besteiro_pose(m):
    def fn(P, prev):
        pose = base_pose(m, P, prev)
        # besta: posição e rumo no mundo (relativos à raiz)
        Rw = mats((0, P["ry"], 0), (0, P["yaw"], 0), (P["pitch"], 0, 0), (0, 0, P["roll"]))
        root_t = m.world(pose)["root"]
        W = add(mv(root_t[0], (P["gx"], P["gy"], P["gz"])), root_t[1])
        M, t = m.world(pose)["body"]
        loc = mv(mt(M), [a - b for a, b in zip(W, t)])
        pose["besta"] = {"p": [a - b for a, b in zip(loc, GRIP)]}
        orient(m, pose, "besta", Rw, prev)
        nut = [f + (c - f) * P["nut"] for c, f in zip(NUT_COCK, NUT_FREE)]
        for side, s, tag in SIDES:
            b = f"corda_{tag}"
            piv = m.bones[b]["pivot"]
            d = [n - p for n, p in zip(nut, piv)]
            ln = math.hypot(d[0], d[2])
            ang = math.degrees(math.atan2(d[2] * s, -d[0] * s))
            pose[b] = {"r": [0, ang, math.degrees(math.atan2(d[1], ln)) * -s], "s": [ln / 10.0, 1, 1]}
        pose["grilhao"] = {"s": [P["shk"]] * 3, "p": [0, 1.6 * min(1.0, P["gsl"] / 4), P["gsl"]]}
        # mãos presas na besta
        holds = {"right": (.2, 14.4, .2), "left": (-.6, 14.6, -5.0)}
        for side, sg in (("right", 1), ("left", -1)):  # armando: as DUAS mãos na corda, dos lados do trilho
            corda = (1.7 * sg, nut[1] + .5, nut[2])
            holds[side] = [a + (b - a) * P["pull"] for a, b in zip(holds[side], corda)]
        meio = (1.6, 17.6, -12.4 + P["gsl"])  # a mão direita põe o grilhão no trilho
        holds["right"] = [a + (b - a) * P["mete"] for a, b in zip(holds["right"], meio)]
        free = {"right": ((.55, -.82, -.12), (.25, -.85, -.45)), "left": ((-.6, -.8, -.05), (-.3, -.9, -.3))}
        for side, s, tag in SIDES:
            pose[f"{side}Arm"], pose[f"{side}Forearm"] = {}, {}
            sh = m.point(pose, "body", m.bones[f"{side}Arm"]["pivot"])
            a, f = m.bones[f"{side}Arm"], m.bones[f"{side}Forearm"]
            l1, l2 = math.dist(a["pivot"], a["tip"]), math.dist(f["pivot"], f["tip"])
            T = m.point(pose, "besta", holds[side])
            u, v = ik2(sh, T, l1, l2, (1.0, -.12, .35) if s > 0 else (-1.0, -.6, .5))
            k = P["drop"]
            fu, fv = free[side]
            u = unit([x * (1 - k) + y * k for x, y in zip(unit(u), unit(fu))])
            v = unit([x * (1 - k) + y * k for x, y in zip(unit(v), unit(fv))])
            aim(m, pose, f"{side}Arm", u, prev)
            aim(m, pose, f"{side}Forearm", v, prev)
            pose[f"saia_f{tag}"] = {"r": [max(0, pose[f"{side}Leg"]["r"][0]) * .85, 0, 0]}
        pose["saia_b"] = {"r": [min(0, min(pose["rightLeg"]["r"][0], pose["leftLeg"]["r"][0])) * .8, 0, 0]}
        pose["chaves"] = {}
        orient(m, pose, "chaves", mats((0, P["ry"] + P["by"], 0), (P["key"], 0, P["key"] * .4)), prev)
        for bone in ("chaves", "saia_fr", "saia_fl", "saia_b"):
            low = lows(m, pose, lambda c: c["bone"] == bone)
            if low < .1:
                raise_bone(m, pose, bone, .1 - low)
        low = lows(m, pose, lambda c: c["bone"] in ("besta", "grilhao"))
        if low < .05:
            raise_bone(m, pose, "besta", .05 - low)
        core = lambda c: not c["bone"].startswith(("chaves", "saia", "besta", "grilhao", "corda"))
        low = lows(m, pose, core)
        if low < -.05:
            pose["root"]["p"][1] -= low
        return pose
    return fn


def besteiro_anims(m):
    R = dict(BES_REST)
    TAU = 2 * math.pi

    def idle(t):
        a = TAU * t / 3.0
        # besta e tronco parados: o idle continua somado por baixo da mira
        return dict(R, hy=R["hy"] + 3 * math.sin(a), hx=.6 * math.sin(a), key=3 * math.sin(a * 2))

    def move(t):
        ph = t / .9
        a = TAU * ph
        P = dict(R, crouch=1.6 + .35 * math.cos(2 * a), bx=-7, by=R["by"] + 1.5 * math.sin(a), hy=R["hy"] - 1.5 * math.sin(a), hx=4,
                 gy=R["gy"] - .5 + .2 * math.cos(2 * a), key=16 * math.sin(a * 2))
        P["rfz"], P["rfy"] = gait(ph, 9.4, 2.4)
        P["lfz"], P["lfy"] = gait(ph + .5, 9.4, 2.4)
        return P

    # preparo: um gesto só até o ombro direito e parada (os últimos 0,35 s não mexem)
    aimp = dict(gx=3.0, gy=19.8, gz=-4.4, yaw=0, pitch=0, roll=0, bx=-7, by=-40, hy=40, hx=-7, hr=-9, crouch=2.6,
                rfz=2.8, lfz=-3.4, splay=4, key=-4)
    meio = dict(gx=3.4, gy=18.6, gz=-5.2, yaw=14, pitch=-7, bx=-5, by=-30, hy=28, crouch=1.6, rfz=1.6, lfz=-2.0, splay=2)
    windup = track(R, [(0, {}, "lin"), (.34, meio, "in"), (.68, aimp, "out"), (1.1, aimp, "lin")])
    w0 = idle(0)
    w_end = {**R, **aimp}
    shot = dict(aimp, nut=0.0, shk=0.0, gz=-3.0, gy=20.0, pitch=3.5, bx=-3.5, hx=-5, hz_=.6, key=14)
    s_end = dict(shot, gz=-3.6, pitch=1.5, bx=-5, hz_=.3, key=4)
    atk = track(R, [(0, w_end, "lin"), (.025, w_end, "lin"), (.05, shot, "out"), (.2, s_end, "io")])

    def attack(t):
        P = atk(t)
        if t >= .0499:
            P["shk"] = 0.0
            P["nut"] = 0.0
        return P

    # armar: ponta no chão, pé direito no estribo, as duas mãos na corda, o tronco sobe puxando até a trava
    chao = dict(gx=0, gy=11.6, gz=-8.0, yaw=0, pitch=-90, bx=-44, by=0, hy=0, hx=12, crouch=4.4, rfz=-6.2, rfy=1.3, lfz=2.4,
                splay=4, nut=0.0, shk=0.0)
    pega = dict(chao, pull=1.0, bx=-58, crouch=5.6, hx=20)
    trava = dict(chao, pull=1.0, nut=1.0, bx=-12, crouch=1.8, hx=-4)
    sobe = dict(gx=2.6, gy=16.0, gz=-5.6, yaw=16, pitch=-30, bx=-9, by=-10, hy=10, crouch=1.4, rfz=-2.0, lfz=.8, nut=1.0,
                shk=0.0, gsl=9.0, mete=1.0)
    poe = dict(sobe, shk=1.2, gsl=4.0, yaw=24, pitch=-26, by=-13, hy=13, rfz=-.8, lfz=.4)
    rec = track(R, [(0, s_end, "lin"), (.24, chao, "io"), (.34, pega, "io"), (.62, trava, "io"), (.65, trava, "lin"),
                    (.76, sobe, "io"), (.85, poe, "io"), (1.0, dict(shk=1.0, nut=1.0), "io")])
    recovery = to_idle(rec, w0, 1.0, .1)
    # apanhar: o corpo recua sem girar e a besta sobe um palmo, no mesmo rumo
    flinch = dict(bx=13, hx=-17, hr=-8, hz_=1.4, crouch=1.2, gz=R["gz"] + 1.4, gy=R["gy"] + .3, pitch=R["pitch"] + 8, key=-30, rfz=1.6)
    hit = track(R, [(0, {}, "lin"), (.075, flinch, "out"), (.175, dict(flinch, bx=9, key=14), "io"), (.35, {}, "io")])
    knee = dict(crouch=6.6, hz_=-.4, rfz=4.8, lfz=3.0, bx=-12, hx=-20, by=-4, drop=.85, gx=6.5, gy=3.0, gz=-7.0, yaw=40, pitch=-6, roll=18, key=-8)
    down = dict(knee, crouch=8.8, hz_=1.4, bx=-70, hx=4, hr=22, by=10, bz=-7, rfz=6.2, lfz=5.0, drop=1.0, gx=9.5, gy=1.6, gz=-9.0,
                yaw=58, pitch=0, roll=4, key=40, shk=1.0)
    death = track(R, [(0, {}, "lin"), (.2, dict(flinch, bx=17, hx=-24, drop=.25, gy=18, gz=-3.4), "out"), (.58, knee, "in"),
                      (.78, dict(knee, bx=-8), "io"), (1.08, down, "in"), (1.2, dict(down, bx=-68), "io")])
    bake(m, besteiro_pose(m), [("idle", 3.0, "loop", idle, None), ("move", .9, "loop", move, "idle"),
                               ("windup", 1.1, "hold", windup_from(windup, w0), "idle"),
                               ("attack", .2, "hold", attack, "windup"), ("recovery", 1.0, "once", recovery, "attack"),
                               ("hit", .35, "once", to_idle(windup_from(hit, w0), w0, .35, .15), "idle"),
                               ("death", 1.2, "hold", windup_from(death, w0), "idle")])
    sobre_parado(m, ("windup", "attack", "recovery", "hit", "death"))


BUILDERS = {"desbotado_manto": build_manto, "quebra_jura_casulo": build_casulo, "carcereiro_besteiro": build_besteiro}

if __name__ == "__main__":
    for name in (sys.argv[1:] or BUILDERS):
        BUILDERS[name]()
