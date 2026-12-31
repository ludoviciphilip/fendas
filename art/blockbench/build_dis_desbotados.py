#!/usr/bin/env python3
"""Desbotados (Shadar desbotados): 3 inimigos hostis com textura e clipes de combate.

Alvo: docs/concept/ref_raw/hostil_desbotados_1.webp e docs/concept/turnaround/hostil_desbotados_{0,1,2}.webp.
Frente = -Z, direita do personagem = +X, 2 px por unidade, atlas 256 (empacotador por prateleiras).
Autocontido e determinístico: regrava .bbmodel, manifesto e texturas.
Rodar: /usr/bin/python3 art/blockbench/build_dis_desbotados.py [id ...]

Convenção de rotação do .bbmodel (conferida com bbmodel_sample_pose): R = Rz*Ry*Rx, mão direita;
membro pendurado com x+ vai para a frente, topo do tronco com x- inclina para a frente.
"""
import base64
import io
import json
import math
import sys
import uuid
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
SIZE, PPU = 256, 2
FACES = ("north", "south", "east", "west", "up", "down")
CLIPS = ("idle", "move", "windup", "attack", "recovery", "hit", "death")


# ================================================================ cor e materiais
def hexc(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def tone(c, f):
    t = (232, 228, 240) if f >= 0 else (8, 6, 14)
    f = abs(f)
    return tuple(round(c[i] + (t[i] - c[i]) * f) for i in range(3))


def rnd(*k):
    n = 2166136261
    for v in k:
        n = ((n ^ (int(v) & 0xffff)) * 16777619) & 0xffffffff
    n ^= n >> 13
    n = (n * 1274126177) & 0xffffffff
    return (n >> 7) % 1000 / 1000


def shade(c, f, u, v, W, H, edge=True):
    """luz por face + faixa de topo clara + borda inferior escura."""
    if f == "up":
        return tone(c, .14)
    if f == "down":
        return tone(c, -.3)
    if H > 4 and v < 2:
        c = tone(c, .08)
    if edge and H > 4 and v >= H - 1:
        c = tone(c, -.2)
    if edge and W > 4 and u in (0, W - 1):
        c = tone(c, -.1)
    return c


def mott(h, k=1.0, seed=0, edge=True):
    """manchas de 2x2 px (o 'pixel' do concept)."""
    c = hexc(h)

    def p(f, u, v, W, H):
        r = rnd(u // 2, v // 2, seed, FACES.index(f))
        col = tone(c, k * (-.16 if r < .2 else -.07 if r < .4 else .09 if r > .83 else 0))
        return shade(col, f, u, v, W, H, edge)
    return p


def folds(h, seed=0, k=1.0):
    """pano: dobras verticais de 2 px."""
    c = hexc(h)

    def p(f, u, v, W, H):
        a = (-.02, .1, 0, -.17, .04, -.09)[(u // 2 + seed + FACES.index(f)) % 6]
        r = rnd(u // 2, v // 3, seed)
        col = tone(c, k * (a + (-.08 if r < .18 else .05 if r > .86 else 0)))
        return shade(col, f, u, v, W, H, False)
    return p


def ragged(base, depth=(2, 5, 1, 6, 0, 4, 3, 7, 1, 5), seed=0, hem=True):
    """barra rasgada: dentes de 2 px recortados embaixo."""
    def p(f, u, v, W, H):
        if f == "up":
            return base(f, u, v, W, H)
        d = depth[(u // 2 + seed + FACES.index(f) * 3) % len(depth)]
        d = min(d, max(0, H - 3))
        if f == "down":
            return None
        if v >= H - d:
            return None
        col = base(f, u, v, W, H)
        if hem and col is not None and v >= H - d - 2:
            col = tone(col, -.18)
        return col
    return p


def fade(base, dust, start=.45, seed=0, holes=.2):
    """membro virando pó: clareia para baixo, com buracos na parte de baixo."""
    d = hexc(dust)

    def p(f, u, v, W, H):
        col = base(f, u, v, W, H)
        if col is None or f == "up":
            return col
        t = 1 if f == "down" else (v / max(1, H - 1) - start) / max(.01, 1 - start)
        if t <= 0:
            return col
        r = rnd(u // 2, v // 2, seed, FACES.index(f), 7)
        if r < holes * t and W > 2:
            return None
        if r < .25 + .65 * t:
            return tone(d, (-.14, .04, -.05, .14)[int(rnd(u // 2, v // 2, seed) * 4)])
        return col
    return p


def mail(dark="4a4952", light="8b8a94", seed=0):
    """cota de malha: xadrez de 1 px."""
    a, b = hexc(dark), hexc(light)

    def p(f, u, v, W, H):
        col = b if (u + v) % 2 == 0 else a
        if rnd(u // 2, v // 2, seed) < .14:
            col = tone(col, -.22)
        return shade(col, f, u, v, W, H, True)
    return p


def chain(seed=0, horiz=False):
    """elos alternados claros/escuros com furos (corrente)."""
    lit, mid, dk = hexc("bdbcc6"), hexc("85848f"), hexc("3c3b45")

    def p(f, u, v, W, H):
        along, across, n = (u, v, H) if horiz else (v, u, W)
        k = (along + seed) % 4
        if f in ("up", "down"):
            return mid
        if k == 3:
            return dk
        if k == 1 and n >= 3 and 0 < across < n - 1:
            return None
        return lit if k == 0 else mid
    return p


def cut(rows, pal, glow="", mirror=False):
    """placa recortada: só as faces north/south, desenhada por mapa de caracteres ('.' = vazio)."""
    def p(f, u, v, W, H):
        if f not in ("north", "south"):
            return None
        if f == "south":
            u = W - 1 - u
        if mirror:
            u = W - 1 - u
        row = rows[min(len(rows) - 1, v * len(rows) // H)]
        ch = row[min(len(row) - 1, u * len(row) // W)]
        if ch == ".":
            return None
        col = hexc(pal[ch])
        return (col, True) if ch in glow else col
    return p


def pix(rows, pal, base, glow=""):
    """mapa de caracteres sobre um material ('.' = material)."""
    def p(f, u, v, W, H):
        row = rows[min(len(rows) - 1, v * len(rows) // H)]
        ch = row[min(len(row) - 1, u * len(row) // W)]
        if ch == ".":
            return base(f, u, v, W, H)
        col = hexc(pal[ch])
        return (col, True) if ch in glow else col
    return p


def per(default, **faces):
    return lambda f, u, v, W, H: faces.get(f, default)(f, u, v, W, H)


def dust(seed=0):
    c = hexc(("b4b2bc", "97959f", "c9c7d0", "7f7d88")[seed % 4])
    return lambda f, u, v, W, H: tone(c, .16 if f == "up" else -.26 if f == "down" else -.1 if f in ("east", "west") else 0)


def crystal(seed=0):
    """estilhaço de sombra: negro, fio violeta numa aresta e um coração aceso."""
    def p(f, u, v, W, H):
        if f == "up":
            return (hexc("a45cea"), True)
        if f == "down":
            return hexc("150e22")
        if (u == 0 and v < H * .3) or (u == W - 1 and v > H * .8):
            return (hexc("7a3cc0"), True)
        if abs(v - H // 2) <= 1 and u == W // 2:
            return (hexc("d9a0ff"), True)
        return hexc("1a1128" if (u // 2 + v // 2 + seed) % 3 else "241838")
    return p


# ================================================================ matemática
def mmul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def mv(m, v):
    return [sum(m[i][k] * v[k] for k in range(3)) for i in range(3)]


def mt(m):
    return [list(r) for r in zip(*m)]


I3 = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]


def euler(r):
    x, y, z = (math.radians(a) for a in r)
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    return mmul(mmul([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]], [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]),
                [[1, 0, 0], [0, cx, -sx], [0, sx, cx]])


def to_euler(m, prev=(0, 0, 0)):
    y = math.asin(max(-1, min(1, -m[2][0])))
    if abs(m[2][0]) < .9999:
        x, z = math.atan2(m[2][1], m[2][2]), math.atan2(m[1][0], m[0][0])
    else:
        x, z = math.atan2(-m[1][2], m[1][1]), 0
    a = [math.degrees(v) for v in (x, y, z)]
    b = [a[0] + 180, 180 - a[1], a[2] + 180]
    near = lambda e: [v + 360 * round((p - v) / 360) for v, p in zip(e, prev)]
    return min((near(a), near(b)), key=lambda e: sum(abs(v - p) for v, p in zip(e, prev)))


def unit(v):
    n = math.sqrt(sum(a * a for a in v)) or 1
    return [a / n for a in v]


def rot_between(a, b):
    """menor rotação que leva o vetor a ao vetor b."""
    a, b = unit(a), unit(b)
    v = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
    c = sum(x * y for x, y in zip(a, b))
    if c < -.9999:
        return euler((180, 0, 0))
    k = [[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]
    k2 = mmul(k, k)
    return [[I3[i][j] + k[i][j] + k2[i][j] / (1 + c) for j in range(3)] for i in range(3)]


def frame(a, b):
    """base ortonormal (colunas) com 1º eixo em a e 2º no plano (a, b)."""
    x = unit(a)
    d = sum(p * q for p, q in zip(x, b))
    y = [q - d * p for p, q in zip(x, b)]
    if sum(v * v for v in y) < 1e-6:
        y = [-x[2], 0, x[0]] if abs(x[1]) < .9 else [0, -x[2], x[1]]
    y = unit(y)
    z = [x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0]]
    return mt([x, y, z])


# ================================================================ modelo
class Model:
    def __init__(self, stem):
        self.stem, self.bones, self.cubes, self.clips = stem, {}, [], {}

    def bone(self, name, parent, pivot, rest=(0, 0, 0), tip=None):
        """tip = ponto para onde o osso 'aponta' em repouso (usado por aim)."""
        self.bones[name] = dict(parent=parent, pivot=list(pivot), rest=list(rest), tip=tip)

    def box(self, bone, name, frm, to, paint, rot=None, pivot=None):
        assert bone in self.bones and all(b > a for a, b in zip(frm, to)), name
        frm, to = [round(v, 3) for v in frm], [round(v, 3) for v in to]
        if rot and pivot is None:
            pivot = [(a + b) / 2 for a, b in zip(frm, to)]
        self.cubes.append(dict(bone=bone, name=name, frm=frm, to=to, paint=paint, rot=rot,
                               pivot=[round(v, 3) for v in pivot] if pivot else None))

    def cbox(self, bone, name, c, s, paint, rot=None, pivot=None):
        self.box(bone, name, [a - b / 2 for a, b in zip(c, s)], [a + b / 2 for a, b in zip(c, s)], paint, rot, pivot)

    def seg(self, bone, name, p0, p1, w, d, paint, ext=.5):
        """caixa 'pendurada' de p0 (em cima) até p1."""
        dx, dy, dz = unit([b - a for a, b in zip(p0, p1)])
        ln = math.dist(p0, p1) + 2 * ext
        c = [(a + b) / 2 for a, b in zip(p0, p1)]
        rot = [round(math.degrees(math.asin(-dz)), 2), 0, round(math.degrees(math.atan2(dx, -dy)), 2)]
        self.cbox(bone, name, c, (w, ln, d), paint, rot, c)

    # ---------------------------------------------------------- cinemática
    def world(self, pose):
        """pose: {osso: {'r':(x,y,z), 'p':(x,y,z)}} -> {osso: (M, t)} com ponto' = M*v + t."""
        out = {}

        def get(n):
            if n in out:
                return out[n]
            b = self.bones[n]
            M, t = get(b["parent"]) if b["parent"] else (I3, [0, 0, 0])
            a = pose.get(n, {})
            R = euler([r + s for r, s in zip(b["rest"], a.get("r", (0, 0, 0)))])
            pos = a.get("p", (0, 0, 0))
            piv = b["pivot"]
            rp = mv(R, piv)
            local = [piv[i] + pos[i] - rp[i] for i in range(3)]
            out[n] = (mmul(M, R), [x + y for x, y in zip(mv(M, local), t)])
            return out[n]
        for n in self.bones:
            get(n)
        return out

    def point(self, pose, bone, p):
        M, t = self.world(pose)[bone]
        return [a + b for a, b in zip(mv(M, p), t)]

    def aim(self, pose, bone, direction, prev=None, up=None):
        """gira o osso para que (pivot->tip) aponte para `direction` no mundo."""
        b = self.bones[bone]
        M, _ = self.world(pose)[b["parent"]]
        rest = euler(b["rest"])
        cur = mv(rest, [t - p for t, p in zip(b["tip"], b["pivot"])])
        target = mv(mt(M), direction)
        if up is None:
            R = mmul(rot_between(cur, target), rest)
        else:  # fixa também a torção: o +Y local do osso fica o mais perto possível de `up`
            R = mmul(frame(target, mv(mt(M), up)), mmul(mt(frame(cur, mv(rest, (0, 1, 0)))), rest))
        e = to_euler(R, prev or b["rest"])
        pose.setdefault(bone, {})["r"] = [v - s for v, s in zip(e, b["rest"])]

    def corners(self, c):
        R = euler(c["rot"]) if c["rot"] else I3
        o = c["pivot"] or [0, 0, 0]
        for x in (c["frm"][0], c["to"][0]):
            for y in (c["frm"][1], c["to"][1]):
                for z in (c["frm"][2], c["to"][2]):
                    q = mv(R, [x - o[0], y - o[1], z - o[2]])
                    yield [q[i] + o[i] for i in range(3)]

    def min_y(self, pose, skip):
        w = self.world(pose)
        best = 1e9
        for c in self.cubes:
            if c["name"].startswith(skip):
                continue
            M, t = w[c["bone"]]
            for p in self.corners(c):
                best = min(best, sum(M[1][k] * p[k] for k in range(3)) + t[1])
        return best


# ---------------------------------------------------------- poses e clipes
def solve(m, spec, prev):
    """spec: {osso: {'r'|'p'|'aim'}} -> pose só com r/p; aim resolvido na ordem dos ossos."""
    pose = {n: {k: list(v) for k, v in d.items() if k not in ("aim", "up")} for n, d in spec.items() if n in m.bones}
    for n in m.bones:  # pais sempre declarados antes dos filhos
        d = spec.get(n, {})
        if "aim" in d:
            before = None
            if prev and n in prev and "r" in prev[n]:
                before = [a + b for a, b in zip(prev[n]["r"], m.bones[n]["rest"])]
            m.aim(pose, n, d["aim"], before, d.get("up"))
    return pose


def clip(m, name, length, keys, loop="once", ground=None, lag=None):
    """keys: [(t, spec)]. lag: {osso: atraso} para pano/corrente. ground: prefixos fora do apoio no chão."""
    poses, prev = [], None
    for t, spec in keys:
        pose = solve(m, spec, prev)
        if ground is not None:
            low = m.min_y(pose, ground)
            p = pose.setdefault("root", {}).get("p", [0, 0, 0])
            pose["root"]["p"] = [p[0], p[1] - low, p[2]]
        poses.append((t, pose))
        prev = pose
    tracks = {}
    for bone in m.bones:
        for ch in ("r", "p"):
            vals = [(t, [round(v, 2) for v in ps.get(bone, {}).get(ch, (0, 0, 0))]) for t, ps in poses]
            if all(v == [0, 0, 0] for _, v in vals):
                continue
            d = (lag or {}).get(bone, 0)
            if d and len(vals) > 2:
                vals = [vals[0]] + [(round(min(t + d, length - .02), 3), v) for t, v in vals[1:-1]] + [vals[-1]]
            tracks.setdefault(bone, {})[ch] = vals
    m.clips[name] = (length, loop, tracks)


def sobre_parado(m, nomes=("windup", "attack", "recovery", "hit", "death")):
    """0.16.12: o jogo SOMA o idle (parado) por baixo do clipe de ação, eixo por eixo. Os clipes em `nomes` passam a
    guardar só a diferença para idle(0); no jogo, idle + clipe = a pose desenhada. Subtrair uma constante não muda as
    emendas nem a curva; por isso o fix_acoes.py não pode reescrever esses ângulos (ADITIVOS)."""
    idle = m.clips["idle"][2]
    for nome in nomes:
        length, loop, tracks = m.clips[nome]
        novo = {}
        for bone in m.bones:
            for ch in ("r", "p"):
                base = idle[bone][ch][0][1] if ch in idle.get(bone, {}) else (0, 0, 0)
                vals = tracks.get(bone, {}).get(ch) or [(0, (0, 0, 0)), (length, (0, 0, 0))]
                vals = [(t, [round(a - b, 2) for a, b in zip(v, base)]) for t, v in vals]
                if any(any(v) for _, v in vals):
                    novo.setdefault(bone, {})[ch] = vals
        m.clips[nome] = (length, loop, novo)


def merge(*specs):
    out = {}
    for s in specs:
        for k, v in s.items():
            out[k] = {**out.get(k, {}), **v}
    return out


def R(x=0, y=0, z=0):
    return {"r": (x, y, z)}


def P(x=0, y=0, z=0):
    return {"p": (x, y, z)}


def A(x, y, z):
    return {"aim": (x, y, z)}


def A2(d, up):
    return {"aim": d, "up": up}


def RP(r, p):
    return {"r": r, "p": p}


# ================================================================ gravação
def face_px(c, f):
    dx, dy, dz = (c["to"][i] - c["frm"][i] for i in range(3))
    w, h = {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy),
            "up": (dx, dz), "down": (dx, dz)}[f]
    return max(1, round(w * PPU)), max(1, round(h * PPU))


def pack(m):
    """prateleiras (altura decrescente), 1 px de folga."""
    rects = sorted(((face_px(c, f), i, f) for i, c in enumerate(m.cubes) for f in FACES),
                   key=lambda r: (-r[0][1], -r[0][0], r[1], r[2]))
    shelves, out, top = [], {}, 0
    for (w, h), i, f in rects:
        for s in shelves:
            if s[1] >= h and s[2] + w <= SIZE:
                break
        else:
            assert top + h <= SIZE, f"{m.stem}: atlas cheio em {m.cubes[i]['name']}"
            s = [top, h, 0]
            shelves.append(s)
            top += h + 1
        out[(i, f)] = (s[2], s[0], w, h)
        s[2] += w + 1
    return out, top


def data_url(img):
    b = io.BytesIO()
    img.save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def write(m, metals=()):
    stem = m.stem
    uid = lambda *a: str(uuid.uuid5(uuid.NAMESPACE_URL, "/".join((stem,) + a)))
    rects, used = pack(m)
    color, glow = (Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0)) for _ in range(2))
    mer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 220, 255))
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
                    mer.putpixel((x + u, y + v), (150 if metal else 0, 255 if lit else 0,
                                                  100 if metal else 225, 255))
            faces[f] = {"uv": [x, y, x + w, y + h], "texture": 0}
        e = {"uuid": uid("cube", c["name"]), "name": c["name"], "type": "cube", "color": 0,
             "from": c["frm"], "to": c["to"], "origin": c["pivot"] or m.bones[c["bone"]]["pivot"],
             "box_uv": False, "faces": faces}
        if c["rot"]:
            e["rotation"] = c["rot"]
        elements.append(e)

    groups = [{"uuid": uid("bone", n), "name": n, "origin": b["pivot"], "rotation": b["rest"], "color": 0,
               "export": True, "visibility": True, "isOpen": False} for n, b in m.bones.items()]

    def node(n):
        kids = [node(k) for k, b in m.bones.items() if b["parent"] == n]
        kids += [uid("cube", c["name"]) for c in m.cubes if c["bone"] == n]
        return {"uuid": uid("bone", n), "isOpen": False, "children": kids}

    anims = []
    for name in CLIPS:
        length, loop, tracks = m.clips[name]
        animators = {}
        for bone, chs in tracks.items():
            kfs = []
            for ch, vals in chs.items():
                for k, (t, v) in enumerate(vals):
                    kfs.append({"uuid": uid("kf", name, bone, ch, str(k)),
                                "channel": "rotation" if ch == "r" else "position", "time": t, "color": -1,
                                "interpolation": "catmullrom",
                                "data_points": [dict(zip("xyz", (str(a) for a in v)))]})
            animators[uid("bone", bone)] = {"name": bone, "type": "bone", "keyframes": kfs}
        anims.append({"uuid": uid("anim", name), "name": name, "loop": loop, "length": length, "snapping": 24,
                      "override": False, "selected": False, "anim_time_update": "", "blend_weight": "",
                      "start_delay": "", "loop_delay": "", "animators": animators})

    textures = []
    (HERE / "textures").mkdir(exist_ok=True)
    for k, (img, suffix) in enumerate(((color, ""), (glow, "_glow"), (mer, "_mer"))):
        img.save(HERE / "textures" / f"{stem}{suffix}.png")
        textures.append({"uuid": uid("tex", suffix), "name": stem + suffix, "id": str(k), "width": SIZE,
                         "height": SIZE, "uv_width": SIZE, "uv_height": SIZE, "source": data_url(img),
                         "render_mode": "emissive" if suffix == "_glow" else "default", "render_sides": "auto",
                         "visible": True, "internal": True, "saved": False, "particle": False,
                         "use_as_default": k == 0, "path": "", "relative_path": ""})
    doc = {"meta": {"format_version": "5.0", "model_format": "bedrock", "box_uv": False}, "name": stem,
           "model_identifier": f"geometry.fendas.{stem}", "visible_box": [4, 4, 1.5],
           "resolution": {"width": SIZE, "height": SIZE}, "elements": elements, "groups": groups,
           "outliner": [node("root")], "textures": textures, "animations": anims}
    (HERE / f"{stem}.bbmodel").write_text(json.dumps(doc, indent=1))
    (HERE / f"{stem}.json").write_text(json.dumps({
        "entity": stem, "generator": "art_enemies", "geometry_identifier": f"geometry.fendas.{stem}",
        "animations": list(CLIPS),
        "textures": {"color": stem, "glow": f"{stem}_glow", "mer": f"{stem}_mer"}}, indent=2) + "\n")
    top = max(p[1] for c in m.cubes for p in m.corners(c))
    print(stem, "cubos:", len(elements), "topo:", round(top, 1), "atlas usado:", used)


# ================================================================ paleta
EYE = {"E": "de8cff", "W": "fbe6ff", "k": "0e0b14"}
SKIN, SKIN_L, DUST = "7d7a86", "9c99a4", "b2b0ba"


def dust_cluster(m, bone, name, pts, seed=0):
    """grãos de pó: (x, y, z, lado)."""
    for i, (x, y, z, s) in enumerate(pts):
        m.cbox(bone, f"dust_{name}{i}", (x, y, z), (s, s, s), dust(seed + i), rot=[0, (i * 23 + seed * 11) % 45, 0])


def skeleton(m, hip_y, waist_y, neck, shoulder, elbow, hand, knee, foot, lean=0):
    """raiz, tronco, cabeça, braços (2 ossos) e pernas (2 ossos). x dado para o lado direito (+X)."""
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, waist_y, 0))
    m.bone("head", "body", neck)
    for side, s, Side in (("right", 1, "r"), ("left", -1, "l")):
        sh, el, ha = ([p[0] * s, p[1], p[2]] for p in (shoulder, elbow, hand))
        m.bone(f"{side}Arm", "body", sh, tip=el)
        m.bone(f"{side}Forearm", f"{side}Arm", el, tip=ha)
        hip = [2.4 * s, hip_y, .3]
        kn, ft = ([p[0] * s, p[1], p[2]] for p in (knee, foot))
        m.bone(f"{side}Leg", "root", hip, tip=kn)
        m.bone(f"{side}Shin", f"{side}Leg", kn, tip=ft)


def legs(m, thigh, shin, boot, seed=0, shin_w=3.0):
    """coxa escura, canela pálida desfazendo, bota; grãos ao redor do tornozelo."""
    for side, s, t in (("right", 1, "r"), ("left", -1, "l")):
        hip, kn = m.bones[f"{side}Leg"]["pivot"], m.bones[f"{side}Shin"]["pivot"]
        ft = m.bones[f"{side}Shin"]["tip"]
        m.seg(f"{side}Leg", f"coxa_{t}", hip, kn, 3.6, 3.8, thigh, .6)
        m.cbox(f"{side}Shin", f"joelho_{t}", (kn[0], kn[1], kn[2]), (3.3, 2.6, 3.5), mott("5f5a62", seed=seed + 3))
        m.seg(f"{side}Shin", f"canela_{t}", kn, ft, shin_w, shin_w, fade(shin, DUST, .25, seed + (s > 0), .38), .4)
        x = ft[0]
        m.box(f"{side}Shin", f"bota_{t}", (x - 2.2, 0, ft[2] - 2.0), (x + 2.2, 3.0, ft[2] + 2.2), boot)
        m.box(f"{side}Shin", f"bota_bico_{t}", (x - 1.8, 0, ft[2] - 3.5), (x + 1.8, 1.8, ft[2] - 1.6), boot)
        m.box(f"{side}Shin", f"bota_cano_{t}", (x - 1.8, 2.8, ft[2] - 1.5), (x + 1.8, 4.2, ft[2] + 1.9),
              ragged(mott("8a858c", seed=seed + 5), (1, 0, 2, 0, 1)))
        m.bone(f"dust_{t}", f"{side}Shin", (x, 4, ft[2]))
        dust_cluster(m, f"dust_{t}", f"pe_{t}", (
            (x + 2.1 * s, 4.6, ft[2] - .6, 1.3), (x + 2.6 * s, 6.3, ft[2] + .4, .9), (x - 1.9 * s, 5.2, ft[2] + 1.0, 1.0),
            (x + 3.1 * s, 3.4, ft[2] + 1.4, .7)), seed + (s > 0) * 2)


def walk(m, length, swing, extra, arm=None, ground=("dust", "saia", "cor", "pend", "capa", "ponta")):
    """ciclo de caminhada; extra(fase) devolve o spec adicional (braços, pano)."""
    keys = []
    for i in range(9):
        t = length * i / 8
        a = 2 * math.pi * i / 8
        s, c = math.sin(a), math.cos(a)
        spec = {"rightLeg": R(swing * s), "leftLeg": R(-swing * s),
                "rightShin": R(-swing * 1.1 * max(0, c)), "leftShin": R(-swing * 1.1 * max(0, -c))}
        keys.append((round(t, 3), merge(spec, extra(a, s, c))))
    clip(m, "move", length, keys, "loop", ground=ground)


# ================================================================ 1. LÂMINA
def lamina():
    m = Model("desbotado_lamina")
    skeleton(m, 13, 14.5, (0, 24.2, -3.2), (5.4, 22.8, -1.8), (7.9, 18.4, -1.2), (9.2, 14.4, -3.4),
             (5.0, 8.3, -1.6), (6.0, 2.6, .6))
    m.bone("skirtF", "body", (0, 15, -2.6))
    m.bone("skirtB", "body", (0, 15, 2.6))
    m.bone("skirtR", "body", (3.8, 15, 0))
    m.bone("skirtL", "body", (-3.8, 15, 0))
    m.bone("pend_belt", "body", (4.2, 15.6, -3.3), tip=(4.2, 9, -3.3))
    for side, s, t in (("right", 1, "r"), ("left", -1, "l")):
        hx, hy, hz = m.bones[f"{side}Forearm"]["tip"]
        m.bone(f"dagger_{t}", f"{side}Forearm", (hx, hy, hz), rest=(0, 34 * s, 8 * s), tip=(hx + 8 * s, hy, hz))
        m.bone(f"pend_{t}", f"{side}Forearm", (hx - .1 * s, hy + 1.6, hz - 2.0),
               tip=(hx - .1 * s, hy - 4, hz - 2.0))

    CLOTH, HOOD, TUNIC = "4a4754", "403d49", "2e2c36"
    # tronco inclinado para a frente
    m.box("body", "quadril", (-3.8, 12.6, -2.2), (3.8, 16.0, 2.4), mott("2b2a31", seed=1))
    m.box("body", "ventre", (-3.6, 15.6, -2.9), (3.6, 20.0, 1.8), mott(TUNIC, seed=2), rot=[-10, 0, 0], pivot=[0, 15.6, 0])
    m.box("body", "peito", (-4.4, 18.8, -4.4), (4.4, 24.4, .9), mott(TUNIC, seed=3), rot=[-14, 0, 0], pivot=[0, 19, -1])
    m.box("body", "dorso", (-4.0, 19.6, -.6), (4.0, 25.2, 2.0), mott(HOOD, seed=4), rot=[-22, 0, 0], pivot=[0, 20, 0])
    # capelete: ombros e gola em camadas, barra rasgada
    cape = folds(CLOTH, 1)
    m.box("body", "capa_peito", (-4.9, 20.6, -5.3), (4.9, 25.2, -3.0), ragged(cape, (3, 6, 1, 4, 2, 7, 0, 5)))
    m.box("body", "capa_costas", (-4.8, 18.8, -.4), (4.8, 25.8, 2.4), ragged(folds(CLOTH, 4), (2, 5, 0, 3, 6, 1)),
          rot=[-20, 0, 0], pivot=[0, 25, 0])
    for s, t in ((1, "r"), (-1, "l")):
        m.cbox("body", f"capa_ombro_{t}", (5.0 * s, 23.4, -1.6), (3.8, 2.8, 5.8),
               ragged(folds(CLOTH, 2 + s), (1, 3, 0, 2, 4)), rot=[0, 0, -18 * s])
    m.box("body", "gola", (-3.4, 23.8, -5.0), (3.4, 26.2, .6), folds("34323e", 3))
    # corrente diagonal no peito (ombro direito -> cintura esquerda) e nas costas
    m.cbox("body", "corrente_peito", (.2, 20.2, -5.55), (1.2, 11.0, .6), chain(0), rot=[0, 0, -40])
    m.cbox("body", "corrente_costas", (0, 20.0, 2.9), (1.2, 10.6, .6), chain(2), rot=[-10, 0, 46])
    # cinto de pano + correntes
    m.box("body", "cinto", (-4.3, 14.4, -3.1), (4.3, 16.4, 2.9), mott("4b4450", seed=6))
    m.cbox("body", "corrente_cinto_f", (0, 15.9, -3.35), (9.4, 1.1, .6), chain(1, True), rot=[0, 0, 7])
    m.cbox("body", "corrente_cinto_b", (0, 15.6, 3.15), (9.0, 1.1, .6), chain(3, True), rot=[0, 0, -6])
    m.box("pend_belt", "pend_cinto", (3.6, 9.2, -3.65), (4.8, 15.9, -3.15), chain(0))
    # saia rasgada
    m.box("skirtF", "saia_f_r", (.5, 6.6, -3.1), (4.3, 15.0, -2.1), ragged(folds("37343f", 0), (1, 6, 3, 8, 0, 5)),
          rot=[5, 0, 4], pivot=[2, 15, -2.6])
    m.box("skirtF", "saia_f_l", (-4.3, 6.0, -3.0), (-.8, 15.0, -2.0), ragged(folds("37343f", 3), (5, 1, 7, 2, 8, 0), 2),
          rot=[5, 0, -4], pivot=[-2, 15, -2.6])
    m.box("skirtF", "saia_tira", (-1.1, 8.0, -3.45), (1.1, 14.8, -2.85), ragged(folds("4a4552", 5), (2, 6, 0)))
    m.box("skirtB", "saia_b", (-4.4, 5.6, 2.0), (4.4, 15.2, 3.2), ragged(folds("37343f", 2), (2, 7, 0, 5, 9, 3, 6, 1)),
          rot=[-7, 0, 0], pivot=[0, 15, 2.6])
    m.box("skirtB", "saia_b2", (-3.0, 8.4, 2.8), (3.0, 14.8, 3.7), ragged(folds("45414e", 4), (4, 1, 6, 0, 3)),
          rot=[-9, 0, 0], pivot=[0, 15, 3])
    for s, t, bone in ((1, "r", "skirtR"), (-1, "l", "skirtL")):
        m.cbox(bone, f"saia_lado_{t}", (4.3 * s, 11.2, 0), (1.0, 8.4, 5.0), ragged(folds("3e3b47", 3 + s), (2, 6, 0, 4, 7, 1)),
               rot=[0, 0, 9 * s])

    # cabeça: rosto na sombra, olhos acesos, capuz fundo e alto
    face = pix(["kkkkkkkkkkkk",
                "kkkkkkkkkkkk",
                "kkkkkkkkkkkk",
                "kkkkkkkkkkkk",
                "kWEEkkkkEEWk",
                "kEEEkkkkEEEk",
                "............",
                ".....dd.....",
                "............",
                "...dddddd...",
                "............",
                "............"], {**EYE, "k": "16121d", "d": "2e2a38"}, mott("575164", .7, 9), glow="EW")
    m.box("head", "rosto", (-3.0, 24.2, -7.0), (3.0, 30.0, -2.0), per(mott("3a3644", seed=8), north=face))
    hood = mott(HOOD, 1.0, 11)
    m.box("head", "capuz_topo", (-4.4, 29.8, -7.6), (4.4, 32.0, .6), hood)
    m.box("head", "capuz_pico", (-3.4, 31.6, -5.8), (3.4, 33.2, 1.4), mott("4a4753", seed=12))
    m.box("head", "capuz_fundo", (-3.8, 23.6, -2.4), (3.8, 31.0, 1.2), mott("34323c", seed=13))
    m.box("head", "capuz_coque", (-2.8, 25.4, .8), (2.8, 30.2, 2.6), mott(HOOD, seed=14))
    for s, t in ((1, "r"), (-1, "l")):
        x0, x1 = sorted((2.9 * s, 4.5 * s))
        m.box("head", f"capuz_lado_{t}", (x0, 23.6, -7.4), (x1, 30.4, -.8),
              ragged(mott(HOOD, seed=15 + s), (0, 2, 1, 3, 0)))
        x0, x1 = sorted((2.5 * s, 3.3 * s))
        m.box("head", f"capuz_aba_{t}", (x0, 24.6, -7.75), (x1, 30.0, -7.0), mott("625e6e", seed=17))
    m.box("head", "capuz_testa", (-3.3, 29.2, -7.8), (3.3, 30.4, -7.0), mott("625e6e", seed=18))

    # braços: manga rasgada, antebraço pálido esfarelando, pulseira de corrente, punho
    for side, s, t in (("right", 1, "r"), ("left", -1, "l")):
        sh = m.bones[f"{side}Arm"]["pivot"]
        el = m.bones[f"{side}Forearm"]["pivot"]
        ha = m.bones[f"{side}Forearm"]["tip"]
        a = f"{side}Arm"
        fa = f"{side}Forearm"
        mid = [(p + q) / 2 for p, q in zip(sh, el)]
        m.seg(a, f"braco_{t}", sh, el, 3.0, 3.0, mott(SKIN, seed=20 + s), .7)
        m.seg(a, f"manga_{t}", sh, mid, 3.6, 3.8, ragged(folds(CLOTH, 5 + s), (2, 5, 0, 4, 1, 3)), .9)
        m.seg(fa, f"antebraco_{t}", el, ha, 2.8, 2.8, fade(mott(SKIN_L, seed=22 + s), DUST, .1, 3 + s, .1), .4)
        wr = [p + (q - p) * .68 for p, q in zip(el, ha)]
        m.seg(fa, f"pulseira_{t}", [p + (q - p) * .55 for p, q in zip(el, ha)], wr, 3.5, 3.5, chain(1 + s, True), .2)
        m.cbox(fa, f"punho_{t}", (ha[0], ha[1], ha[2]), (3.0, 2.8, 3.0), mott("6c6875", seed=24 + s))
        m.cbox(fa, f"dedos_{t}", (ha[0], ha[1] - .6, ha[2] - 1.6), (2.6, 1.9, 1.0), mott("8b8793", seed=26 + s))
        m.box(f"pend_{t}", f"pend_pulso_{t}", (ha[0] - .1 * s - .5, ha[1] - 4.2, ha[2] - 2.3),
              (ha[0] - .1 * s + .5, ha[1] + 1.6, ha[2] - 1.8), chain(2 + s))
        # adaga curva (placa recortada) saindo do punho para fora
        blade = ["o.................",
                 ".oo...............",
                 ".obbo.............",
                 "..obbboo..........",
                 "..oBbbbbooo...g...",
                 "...oBBbbbbbooogg..",
                 "....ooBBBbbbbbggkkk",
                 "......oooBBBBBggkkk",
                 ".........oooooogg..",
                 "..............gg..."]
        pal = {"o": "8e7fb8", "b": "4d4368", "B": "332c48", "g": "7d7a86", "k": "241f33"}
        x0, x1 = sorted((ha[0] - .6 * s, ha[0] + 8.8 * s))
        d = f"dagger_{t}"
        m.box(d, f"ponta_lamina_{t}", (x0, ha[1] - 1.6, ha[2] - .9), (x1, ha[1] + 3.4, ha[2] - .5),
              cut(blade, pal, mirror=s < 0))
        m.cbox(d, f"cabo_{t}", (ha[0] - 1.0 * s, ha[1] - .1, ha[2] - .2), (2.6, 1.0, 1.0), mott("2a2438", seed=30))
        m.bone(f"dust_{t}a", fa, el)
        dust_cluster(m, f"dust_{t}a", f"braco_{t}", (
            (el[0] + 2.0 * s, el[1] + .9, el[2] + .4, 1.2), (el[0] + 2.4 * s, el[1] + 2.6, el[2], .8),
            (el[0] + 1.9 * s, el[1] - 1.0, el[2] + 1.4, .9)), 1 + (s > 0))

    legs(m, mott("332f38", seed=31), mott("77737d", seed=32), mott("77726f", seed=33), 40)
    m.bone("dust_head", "head", (4, 30, -2))
    dust_cluster(m, "dust_head", "cabeca", ((5.0, 30.6, -3.0, 1.1), (5.6, 32.0, -2.0, .8), (4.9, 33.0, -.6, .9),
                                            (5.3, 28.6, -1.6, .7)), 5)
    lamina_anims(m)
    write(m, metals=("corrente", "pend", "pulseira"))


def hang(m, names, sway=0):
    """correntes penduradas apontam para baixo no mundo."""
    return {n: A(sway * .012, -1, sway * .006) for n in names if n in m.bones}


def cloth(f=0, b=0, s=0):
    """saia: f = frente (x+ avança), b = trás (x- recua), s = abertura lateral."""
    return {"skirtF": R(f), "skirtB": R(b), "skirtR": R(0, 0, s), "skirtL": R(0, 0, -s)}


def lamina_anims(m):
    ch = ("pend_belt", "pend_r", "pend_l")
    G = ("dust", "saia", "cor", "pend", "capa", "ponta")

    def arms(ru, rf, lu, lf, dr=None, dl=None):
        d = {"rightArm": A(*ru), "rightForearm": A(*rf), "leftArm": A(*lu), "leftForearm": A(*lf)}
        if dr:
            d["dagger_r"] = A2(*dr)
        if dl:
            d["dagger_l"] = A2(*dl)
        return d

    rest = merge(hang(m, ch))
    guard = lambda k: arms((.5 + .04 * k, -.86, .1), (.3, -.85, -.45 - .06 * k),
                           (-.5 - .04 * k, -.86, .1), (-.3, -.85, -.45 - .06 * k))
    # idle: respira baixo, cabeça vira como quem fareja
    clip(m, "idle", 3.0, [
        (0, rest),
        (.75, merge({"body": R(-3), "head": R(3, 8, 0), "root": P(0, -.0, 0)}, guard(1), cloth(2, -2, 2), hang(m, ch, 8),
                    {"dust_head": P(.3, .5, 0), "dust_ra": P(.3, .4, 0), "dust_la": P(-.3, .2, 0)})),
        (1.5, merge({"body": R(-5), "head": R(5, 0, 3)}, guard(2), cloth(3, -3, 3), hang(m, ch, 0),
                    {"dust_head": P(.5, 1.0, 0), "dust_ra": P(.5, .9, 0), "dust_la": P(-.5, .7, 0)})),
        (2.25, merge({"body": R(-2), "head": R(2, -9, 0)}, guard(1), cloth(1, -1, 1), hang(m, ch, -8),
                     {"dust_head": P(.2, .5, 0), "dust_ra": P(.2, .4, 0), "dust_la": P(-.2, .4, 0)})),
        (3.0, rest)], "loop")

    def stride(a, s, c):
        return merge({"body": R(-12 + 2 * math.cos(2 * a), 5 * s, 0), "head": R(9, -4 * s, 0)},
                     arms((.55, -.8, .25 * s), (.35, -.8, -.45 + .25 * s), (-.55, -.8, -.25 * s),
                          (-.35, -.8, -.45 - .25 * s)),
                     cloth(10 * abs(s) + 4, -14 - 6 * abs(c), 4), hang(m, ch, 18 * s))
    walk(m, .9, 30, stride, ground=G)

    # windup: agacha, abre os braços para cima e para trás (telegrafa o X)
    low = {"rightLeg": R(34, 0, 6), "rightShin": R(-58), "leftLeg": R(12, 0, -6), "leftShin": R(-42)}
    wind = merge({"body": R(-16, 0, 0), "head": R(16)}, low,
                 arms((.85, .35, .4), (.45, .85, .25), (-.85, .35, .4), (-.45, .85, .25),
                      ((.75, .6, -.3), (-.6, .8, 0)), ((-.75, .6, -.3), (.6, .8, 0))),
                 cloth(12, -8, 8))
    start = merge(wind, hang(m, ch, -10))
    clip(m, "windup", .5, [
        (0, rest),
        (.12, merge({"body": R(-10), "head": R(8), "rightLeg": R(20, 0, 4), "rightShin": R(-34),
                     "leftShin": R(-24), "leftLeg": R(8, 0, -4)},
                    arms((.7, -.6, -.3), (.1, -.3, -.95), (-.7, -.6, -.3), (-.1, -.3, -.95)), hang(m, ch, 6))),
        (.34, merge(start, {"body": R(-12), "head": R(12)})),
        (.5, start)], ground=G, lag={"skirtF": .04, "skirtB": .05, "pend_belt": .05})
    lunge = {"rightLeg": R(44, 0, 6), "rightShin": R(-52), "leftLeg": R(-24, 0, -6), "leftShin": R(-18)}
    mid = merge({"body": RP((-20, 12, 0), (0, -.5, -2.4)), "head": R(16, -8)}, lunge,
                arms((.15, -.05, -1), (-.55, -.1, -.85), (-.15, -.25, -1), (.55, -.3, -.8),
                      ((-.45, .6, -.65), (0, 1, 0)), ((.45, .25, -.85), (0, 1, 0))),
                cloth(30, -34, 10), hang(m, ch, 25))
    cross = merge({"body": RP((-26, -8, 0), (0, -.8, -2.8)), "head": R(22, 6)}, lunge,
                  arms((-.4, -.5, -.75), (-.95, -.25, -.2), (.4, -.65, -.65), (.95, -.35, -.1),
                       ((-.8, .5, -.3), (.4, 1, 0)), ((.8, .4, -.4), (-.4, 1, 0))),
                  cloth(36, -40, 14), hang(m, ch, 32))
    clip(m, "attack", .25, [(0, start), (.1, mid), (.18, cross), (.25, cross)], ground=G,
         lag={"skirtB": .03, "pend_belt": .03})
    clip(m, "recovery", .6, [
        (0, cross),
        (.18, merge(cross, {"body": RP((-23, -10, 0), (0, -.6, -2.4))}, cloth(20, -18, 6), hang(m, ch, -20))),
        (.42, merge({"body": R(-6), "head": R(5), "rightShin": R(-12), "rightLeg": R(8), "leftShin": R(-8)},
                    guard(1), cloth(-4, 5, 0), hang(m, ch, -8))),
        (.6, rest)], ground=G, lag={"skirtF": .05, "skirtB": .06, "pend_belt": .08, "pend_r": .05, "pend_l": .05})
    clip(m, "hit", .3, [
        (0, rest),
        (.08, merge({"body": RP((16, -8, 5), (0, 0, 1.4)), "head": R(-16, 10, 6), "rightLeg": R(10), "rightShin": R(-16)},
                    arms((.8, -.5, .3), (.7, -.6, -.3), (-.8, -.5, .3), (-.7, -.6, -.3)), cloth(-12, 10, 6),
                    hang(m, ch, -30), {"dust_head": P(1.0, 1.0, 1.0), "dust_ra": P(1.2, .6, .6), "dust_la": P(-1.2, .6, .6)})),
        (.3, rest)], ground=G)
    kneel = {"rightLeg": R(20, 0, 8), "rightShin": R(-105), "leftLeg": R(48, 0, -10), "leftShin": R(-112)}
    motes = lambda k: {"dust_head": P(1.5 * k, 3.5 * k, 1.0 * k), "dust_ra": P(2.0 * k, 2.5 * k, 1.0 * k),
                       "dust_la": P(-2.0 * k, 3.0 * k, 1.0 * k), "dust_r": P(2.0 * k, 1.5 * k, 0),
                       "dust_l": P(-2.0 * k, 1.5 * k, 0)}
    end = merge({"body": RP((-66, 0, 10), (0, -3.0, -1.0)), "head": R(-6, 22, 16)}, kneel,
                arms((.75, -.55, -.35), (.55, -.15, -.85), (-.6, -.7, -.35), (-.35, -.2, -.9),
                      ((.7, 0, -.7), (0, 0, 1)), ((-.6, 0, -.8), (0, 0, 1))),
                cloth(46, -6, 22), hang(m, ch), motes(1))
    clip(m, "death", 1.2, [
        (0, rest),
        (.18, merge({"body": RP((18, 0, -6), (0, 0, 1.2)), "head": R(-22)},
                    arms((.9, -.1, .3), (.7, .4, -.4), (-.9, -.1, .3), (-.7, .4, -.4)), hang(m, ch, -25), motes(.15))),
        (.55, merge({"body": R(-14), "head": R(-12)}, kneel, guard(0), cloth(20, -10, 14), hang(m, ch, 10), motes(.45))),
        (.95, merge(end, {"body": RP((-72, 0, 11), (0, -3.0, -1.0))}, motes(.85))),
        (1.2, end)], "hold", ground=G)


# ================================================================ 2. LANCEIRO
def lanceiro():
    m = Model("desbotado_lanceiro")
    skeleton(m, 13, 14.5, (0, 24.6, -1.0), (5.8, 23.0, -.4), (8.4, 18.2, -.6), (9.4, 14.8, -3.2),
             (5.1, 8.3, -1.2), (6.2, 2.6, .4))
    m.bone("skirtF", "body", (0, 15, -2.6))
    m.bone("skirtB", "body", (0, 15, 2.6))
    m.bone("skirtR", "body", (4.0, 15, 0))
    m.bone("skirtL", "body", (-4.0, 15, 0))
    m.bone("pend_tail", "body", (-4.3, 15.6, -2.6), tip=(-7.5, 10.5, -2.6))
    hx, hy, hz = m.bones["rightForearm"]["tip"]
    m.bone("spear", "rightForearm", (hx, hy, hz), tip=(hx, hy + 20, hz))
    m.bone("banner", "spear", (hx, hy + 18.6, hz), tip=(hx, hy + 8, hz))

    MAIL = mail("45444d", "8e8d97", 1)
    CLOTH = "2b2a31"
    m.box("body", "quadril", (-3.9, 12.6, -2.3), (3.9, 16.0, 2.4), mott(CLOTH, seed=1))
    m.box("body", "ventre", (-3.8, 15.6, -2.4), (3.8, 19.6, 2.2), mail("403f48", "807f89", 2))
    m.box("body", "peito", (-4.8, 18.8, -3.0), (4.8, 25.0, 2.6), MAIL)
    # gola / manto curto escuro sobre os ombros
    m.box("body", "gola", (-3.6, 23.4, -3.6), (3.6, 25.6, 3.0), folds("34323b", 2))
    m.box("body", "gola_bico", (-2.6, 21.2, -3.5), (2.6, 23.8, -2.9), ragged(folds("34323b", 4), (0, 3, 1, 4, 2)))
    m.box("body", "gola_costas", (-4.4, 21.0, 2.3), (4.4, 25.2, 3.1), ragged(folds("34323b", 1), (1, 4, 0, 3, 2, 5)))
    for s, t in ((1, "r"), (-1, "l")):
        m.cbox("body", f"ombreira_{t}", (5.1 * s, 23.9, -.2), (3.6, 2.8, 5.6),
               ragged(folds("2f2e36", 2 + s), (0, 2, 1, 3)), rot=[0, 0, -16 * s])
    m.cbox("body", "corrente_peito", (.1, 20.6, -3.55), (1.2, 11.4, .6), chain(0), rot=[0, 0, -42])
    m.cbox("body", "corrente_costas", (0, 20.4, 3.35), (1.2, 11.2, .6), chain(2), rot=[0, 0, 44])
    m.box("body", "cinto", (-4.4, 14.4, -3.0), (4.4, 16.6, 2.9), mott("56453c", seed=6))
    m.cbox("body", "corrente_cinto_f", (0, 16.0, -3.25), (9.4, 1.1, .6), chain(1, True), rot=[0, 0, 6])
    m.cbox("body", "corrente_cinto_b", (0, 15.6, 3.1), (9.2, 1.1, .6), chain(3, True), rot=[0, 0, -7])
    m.seg("pend_tail", "pend_cauda", (-4.3, 15.6, -3.2), (-7.6, 10.6, -3.2), 1.1, .6, chain(0), .5)
    # saiote: malha nos lados, tabardo de pano rasgado na frente
    m.box("skirtF", "saia_tabardo", (-2.3, 6.4, -3.35), (2.3, 15.0, -2.55), ragged(folds("26252c", 1), (1, 5, 0, 7, 3, 2)))
    for s, t in ((1, "r"), (-1, "l")):
        x0, x1 = sorted((2.1 * s, 4.7 * s))
        m.box("skirtF", f"saia_malha_{t}", (x0, 9.6, -3.0), (x1, 15.0, -2.0),
              ragged(mail("3f3e47", "7f7e88", 3), (0, 2, 4, 1, 3)), rot=[4, 0, 5 * s], pivot=[3 * s, 15, -2.5])
    m.box("skirtB", "saia_b", (-3.2, 6.2, 2.1), (3.2, 15.2, 3.1), ragged(folds("26252c", 3), (2, 7, 0, 5, 3, 6, 1)),
          rot=[-6, 0, 0], pivot=[0, 15, 2.6])
    for s, t, bone in ((1, "r", "skirtR"), (-1, "l", "skirtL")):
        m.cbox(bone, f"saia_lado_{t}", (4.4 * s, 12.0, 0), (1.1, 6.8, 5.4), ragged(mail("3f3e47", "85848e", 4 + s), (0, 3, 1, 4, 2)),
               rot=[0, 0, 9 * s])
        m.cbox(bone, f"saia_pano_{t}", (4.3 * s, 10.6, 1.4), (.8, 8.6, 2.8), ragged(folds("2d2c34", 2 + s), (2, 6, 0, 4)),
               rot=[0, 0, 8 * s])

    # cabeça calva, cinzenta, orelhas pontudas
    skin = mott("8f8c96", .7, 7)
    face = pix(["..............",
                "..............",
                "..............",
                "..............",
                "..............",
                "..bbbb..bbbb..",
                "..............",
                ".WEEE....EEEW.",
                ".EEEE....EEEE.",
                "......nn......",
                "......nn......",
                ".....dddd.....",
                "..............",
                "....mmmmmm....",
                "..............",
                ".............."], {**EYE, "b": "5c5966", "n": "a9a6b0", "d": "6d6a76", "m": "45424e"}, skin, glow="EW")
    m.box("head", "cranio", (-3.7, 24.4, -5.2), (3.7, 32.6, 2.0), per(skin, north=face, up=mott("a4a2ac", .8, 9)))
    m.box("head", "testa", (-3.2, 29.6, -5.5), (3.2, 30.6, -5.0), mott("7a7783", .6, 8))
    ear = ["o.......",
           "oo......",
           ".ooo....",
           ".oppoo..",
           "..opppoo",
           "..oppppo",
           "...ooooo",
           ".....oo."]
    for s, t in ((1, "r"), (-1, "l")):
        x0, x1 = sorted((3.6 * s, 7.4 * s))
        m.box("head", f"orelha_{t}", (x0, 27.0, -1.6), (x1, 31.0, -.9),
              cut(ear, {"o": "a3a1ab", "p": "706c79"}, mirror=s < 0), rot=[0, 24 * s, 0], pivot=[3.6 * s, 28, -1.2])
    m.bone("dust_head", "head", (-3, 31, 1))
    dust_cluster(m, "dust_head", "cabeca", ((-4.4, 31.8, .6, 1.2), (-4.6, 33.2, 1.6, .8), (-3.0, 33.4, 2.4, 1.0),
                                            (-4.5, 29.8, 2.2, .7)), 3)

    # braços: manga de malha, antebraço pálido, braçadeira preta, punho
    for side, s, t in (("right", 1, "r"), ("left", -1, "l")):
        sh = m.bones[f"{side}Arm"]["pivot"]
        el = m.bones[f"{side}Forearm"]["pivot"]
        ha = m.bones[f"{side}Forearm"]["tip"]
        a, fa = f"{side}Arm", f"{side}Forearm"
        mid = [p + (q - p) * .6 for p, q in zip(sh, el)]
        m.seg(a, f"braco_{t}", sh, el, 3.0, 3.0, mott("8a8792", seed=20 + s), .7)
        m.seg(a, f"manga_{t}", sh, mid, 3.9, 4.0, ragged(mail("46454e", "908f99", 5 + s), (0, 2, 3, 1)), .9)
        m.seg(fa, f"antebraco_{t}", el, ha, 2.9, 2.9, fade(mott("93909a", seed=22 + s), DUST, .1, 3 + s, .08), .4)
        m.seg(fa, f"bracadeira_{t}", [p + (q - p) * .5 for p, q in zip(el, ha)],
              [p + (q - p) * .76 for p, q in zip(el, ha)], 3.7, 3.7, mott("2a2830", seed=24 + s), .3)
        m.cbox(fa, f"punho_{t}", tuple(ha), (3.0, 2.8, 3.0), mott("77737f", seed=26 + s))
        m.cbox(fa, f"dedos_{t}", (ha[0], ha[1] - .2, ha[2] - 1.6), (2.8, 2.2, 1.0), mott("96939d", seed=28 + s))
        m.bone(f"dust_{t}a", a, sh)
        dust_cluster(m, f"dust_{t}a", f"braco_{t}", (
            (el[0] + 2.1 * s, el[1] + 1.2, el[2] + .6, 1.2), (el[0] + 2.6 * s, el[1] + 3.0, el[2] + .2, .9),
            (el[0] + 2.0 * s, el[1] - .6, el[2] + 1.8, .8)), 1 + (s > 0))

    # lança: haste, ponta, travessa e estandarte rasgado
    wood = mott("5a4334", .8, 40, False)
    m.box("spear", "haste", (hx - .5, hy - 11.0, hz - .5), (hx + .5, hy + 22.0, hz + .5),
          fade(wood, "8a7e76", .82, 4, .0))
    m.box("spear", "travessa", (hx - 4.2, hy + 18.2, hz - .55), (hx + 4.2, hy + 19.2, hz + .55), mott("4a3629", seed=41))
    m.box("spear", "virola", (hx - .9, hy + 21.0, hz - .9), (hx + .9, hy + 22.6, hz + .9), mott("6d6b75", seed=42))
    tip = ["...l...",
           "...lm..",
           "..llm..",
           "..llmm.",
           ".lllmm.",
           ".lllmmm",
           ".lllmmm",
           "..llmm.",
           "..llmm.",
           "...lm..",
           "..dlmd.",
           "...md.."]
    m.box("spear", "ponta_lanca", (hx - 1.75, hy + 22.2, hz - .3), (hx + 1.75, hy + 28.2, hz + .3),
          cut(tip, {"l": "c8c6d0", "m": "8b8994", "d": "55535e"}))
    m.box("spear", "ponta_lanca_lado", (hx - 1.25, hy + 22.2, hz - .25), (hx + 1.25, hy + 28.2, hz + .25),
          cut(tip, {"l": "a9a7b2", "m": "74727e", "d": "4a4853"}), rot=[0, 90, 0])
    flag = ["aaaaaaaaaaaaaa",
            "abbaabbbaabbaa",
            "abbaabbbaabbaa",
            "abbcabbbaabbaa",
            "abbcaabbaabbaa",
            "abbaaabbcabbaa",
            "abbaabbbcaabaa",
            "aabaabbbcaabaa",
            "aabaabbaaaabaa",
            "aabaabbaaaabaa",
            "aaba.abaaaaba.",
            "aaaa.abaaaaaa.",
            ".aaa.aaa.aaaa.",
            ".aa..aaa..a.a.",
            ".a....a.a.a...",
            ".a....a...a...",
            "......a......."]
    m.box("banner", "estandarte", (hx - 4.1, hy + 8.8, hz - .85), (hx + 4.1, hy + 18.4, hz - .45),
          cut(flag, {"a": "4a4038", "b": "5d5148", "c": "2e2824"}))

    legs(m, mott("34313a", seed=31), mott("7c7883", seed=32), mott("79757a", seed=33), 50)
    lanceiro_anims(m)
    sobre_parado(m)
    write(m, metals=("corrente", "pend", "ponta_lanca", "virola"))


def lanceiro_anims(m):
    G = ("dust", "saia", "cor", "pend", "gola", "haste", "travessa", "virola", "ponta", "estandarte")
    UP = (0, 1, 0)

    def arms(ru, rf, lu, lf, spear, roll=(1, 0, 0), flag=(0, -1, .05)):
        return {"rightArm": A(*ru), "rightForearm": A(*rf), "leftArm": A(*lu), "leftForearm": A(*lf),
                "spear": A2(spear, roll), "banner": A2(flag, roll)}

    def held(k=0, tilt=0, fz=0):
        """guarda: lança em pé ao lado, mão esquerda solta."""
        return arms((.5 + .03 * k, -.85, .05), (.3, -.55, -.75), (-.5 - .03 * k, -.85, .05), (-.25, -.85, -.45),
                    (.07, 1, tilt), flag=(.02, -1, fz))
    pend = lambda sw=0: {"pend_tail": A(-.55 + .012 * sw, -.83, .006 * sw)}
    rest = merge(held(), pend())
    motes = lambda k: {"dust_head": P(-1.0 * k, 3.0 * k, 1.0 * k), "dust_ra": P(1.5 * k, 2.0 * k, .6 * k),
                       "dust_la": P(-1.8 * k, 2.6 * k, .8 * k), "dust_r": P(2.0 * k, 1.5 * k, 0),
                       "dust_l": P(-2.0 * k, 1.5 * k, 0)}
    clip(m, "idle", 3.2, [
        (0, rest),
        (.8, merge({"body": R(-1.5), "head": R(1, -7, 0)}, held(1, -.02, .06), cloth(2, -2, 2), pend(7), motes(.15))),
        (1.6, merge({"body": R(-3), "head": R(3)}, held(2, -.03, .03), cloth(3, -3, 2), pend(0), motes(.32))),
        (2.4, merge({"body": R(-1), "head": R(1, 8, 0)}, held(1, -.01, -.05), cloth(1, -1, 1), pend(-7), motes(.15))),
        (3.2, rest)], "loop")

    def stride(a, s, c):
        return merge({"body": R(-6 + 1.5 * math.cos(2 * a), 5 * s, 0), "head": R(4, -4 * s, 0)},
                     arms((.5, -.83, .1 * s), (.3, -.55, -.75 + .1 * s), (-.45, -.85, -.35 * s),
                          (-.25, -.75, -.5 - .3 * s), (.05, 1, -.1 - .04 * c), flag=(.02, -1, .22 + .12 * c)),
                     cloth(10 * abs(s) + 3, -13 - 5 * abs(c), 3), pend(20 * s))
    walk(m, 1.1, 28, stride, ground=G)

    # windup: recua a lança na horizontal, gira o tronco, pé esquerdo à frente
    brace = {"rightLeg": R(-22, 0, 7), "rightShin": R(-20), "leftLeg": R(36, 0, -7), "leftShin": R(-44)}
    flat_roll = (1, 0, 0)
    drawn = merge({"body": RP((2, -34, 0), (0, 0, 1.2)), "head": R(0, 28, 0)}, brace,
                  arms((.55, -.5, .68), (.05, -.35, -.93), (-.25, -.35, -.9), (.6, -.05, -.8),
                       (-.04, .06, -1), flat_roll, (.0, -1, .1)), cloth(8, -8, 6))
    start = merge(drawn, pend(-6))
    clip(m, "windup", .8, [
        (0, rest),
        (.2, merge({"body": R(-10, -8, 0), "rightLeg": R(-6, 0, 4), "leftLeg": R(14, 0, -4), "leftShin": R(-24),
                    "rightShin": R(-16)},
                   arms((.6, -.75, -.2), (.2, -.2, -.96), (-.5, -.7, -.5), (0, -.5, -.85), (.05, .65, -.75),
                        flat_roll, (0, -1, .2)), pend(8))),
        (.5, merge(start, {"body": RP((4, -30, 0), (0, 0, 1.0))})),
        (.68, merge(start, {"body": RP((5, -38, 0), (0, 0, 1.6))}, pend(-12))),
        (.8, start)], ground=G, lag={"skirtF": .05, "skirtB": .06, "pend_tail": .08})
    lunge = {"rightLeg": R(-36, 0, 6), "rightShin": R(-6), "leftLeg": R(56, 0, -6), "leftShin": R(-58)}
    thrust = merge({"body": RP((-22, 24, 0), (0, -.4, -3.4)), "head": R(16, -20, 0)}, lunge,
                   arms((.28, -.22, -.94), (-.02, -.05, -1), (-.55, -.55, .45), (-.3, -.75, .1),
                        (-.05, -.01, -1), flat_roll, (0, -.55, .85)), cloth(30, -36, 9), pend(30))
    mid = merge({"body": RP((-12, -2, 0), (0, -.3, -1.4)), "head": R(8, 2, 0)},
                {"rightLeg": R(-30, 0, 6), "rightShin": R(-12), "leftLeg": R(50, 0, -6), "leftShin": R(-54)},
                arms((.45, -.5, -.45), (0, -.15, -1), (-.45, -.45, -.5), (.1, -.5, -.85),
                     (-.05, .02, -1), flat_roll, (0, -.75, .65)), cloth(22, -22, 7), pend(14))
    clip(m, "attack", .3, [(0, start), (.08, mid), (.17, merge(thrust, {"body": RP((-25, 28, 0), (0, -.5, -4.0))})),
                           (.3, thrust)], ground=G, lag={"skirtB": .03, "pend_tail": .04})
    clip(m, "recovery", .7, [
        (0, thrust),
        (.2, merge(thrust, {"body": RP((-21, 22, 0), (0, -.4, -3.0))}, cloth(14, -12, 4), pend(-22))),
        (.45, merge({"body": R(-8, 6, 0), "head": R(5, -4, 0), "rightLeg": R(-10, 0, 3), "leftLeg": R(20, 0, -3),
                     "leftShin": R(-24), "rightShin": R(-6)},
                    arms((.45, -.75, -.25), (.15, -.3, -.94), (-.5, -.8, -.1), (-.2, -.8, -.5), (.06, .75, -.65),
                         flat_roll, (0, -1, -.15)), cloth(-4, 5, 0), pend(-8))),
        (.7, rest)], ground=G, lag={"skirtF": .05, "skirtB": .06, "pend_tail": .08, "banner": .05})
    clip(m, "hit", .3, [
        (0, rest),
        (.08, merge({"body": RP((15, 8, -5), (0, 0, 1.4)), "head": R(-18, -10, -6), "rightLeg": R(10), "rightShin": R(-16)},
                    arms((.75, -.65, .15), (.5, -.3, -.8), (-.85, -.4, .35), (-.7, -.6, -.3), (.2, .95, .24),
                         flag=(0, -.9, .45)), cloth(-12, 10, 6), pend(-28), motes(.3))),
        (.3, rest)], ground=G)
    kneel = {"rightLeg": R(16, 0, 9), "rightShin": R(-102), "leftLeg": R(56, 0, -10), "leftShin": R(-108)}
    end = merge({"body": RP((-60, -6, -12), (0, -3.0, -1.0)), "head": R(-12, -20, -18)}, kneel,
                arms((.75, -.6, -.2), (.5, -.2, -.85), (-.55, -.75, -.3), (-.3, -.25, -.9),
                     (.25, .03, -.97), (1, 0, 0), (.9, -.45, 0)), cloth(46, -6, 22), pend(0), motes(1))
    clip(m, "death", 1.2, [
        (0, rest),
        (.2, merge({"body": RP((17, 0, 5), (0, 0, 1.2)), "head": R(-24)},
                   arms((.85, -.3, .2), (.55, .25, -.7), (-.9, -.05, .3), (-.7, .4, -.4), (.25, .95, .15),
                        flag=(.1, -1, .25)), pend(-24), motes(.15))),
        (.6, merge({"body": R(-12, 0, -4), "head": R(-14)}, kneel,
                   arms((.55, -.8, -.1), (.35, -.5, -.8), (-.5, -.85, -.1), (-.3, -.8, -.5), (.35, .8, -.5),
                        flag=(.2, -1, -.2)), cloth(20, -10, 14), pend(10), motes(.45))),
        (.95, merge(end, {"body": RP((-66, -6, -13), (0, -3.0, -1.0))}, motes(.85))),
        (1.2, end)], "hold", ground=G)


# ================================================================ 3. PRANTEADORA
def pranteadora():
    m = Model("desbotado_pranteadora")
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 16, 0))
    m.bone("head", "body", (0, 23.6, 0))
    for side, s in (("right", 1), ("left", -1)):
        el, ha = (7.4 * s, 19.6, -.6), (9.2 * s, 22.0, -4.4)
        m.bone(f"{side}Arm", "body", (4.0 * s, 22.8, 0), tip=el)
        m.bone(f"{side}Forearm", f"{side}Arm", el, tip=ha)
    m.bone("hairB", "body", (0, 28, 3.4))
    m.bone("skirtF", "body", (0, 17, -2.0))
    m.bone("skirtB", "body", (0, 17, 2.0))
    m.bone("skirtR", "body", (2.8, 17, 0))
    m.bone("skirtL", "body", (-2.8, 17, 0))
    m.bone("pend_tail", "body", (-3.4, 15.4, -2.8), tip=(-9, 8.5, -2.8))
    for side, s, t in (("right", 1, "r"), ("left", -1, "l")):
        ha = m.bones[f"{side}Forearm"]["tip"]
        m.bone(f"pend_{t}", f"{side}Forearm", (ha[0], ha[1] - 1.0, ha[2] + .6), tip=(ha[0], ha[1] - 8, ha[2] + .6))
        m.bone(f"shards_{t}", "body", (ha[0] + .4 * s, ha[1] + 7.4, ha[2]))
    m.bone("dust", "root", (0, 3, 0))
    m.bone("dust_head", "head", (3.5, 30, 1))

    DRESS, DRESS_L = "3c3945", "534f5d"
    skin = mott("aba7b4", .5, 7)
    # tronco fino: corpete, cintura, decote pálido
    colo = pix(["............", ".ssssssssss.", "..ssssssss..", "...ssssss...", "....ssss....", ".....ss.....",
                "............", "............", "............", "............"],
               {"s": "7c7884"}, folds("3a3744", 2, .8))
    m.box("body", "peito", (-3.6, 19.2, -2.4), (3.6, 24.0, 2.2), per(folds("3a3744", 2, .8), north=colo))
    m.box("body", "cintura", (-2.9, 16.2, -2.0), (2.9, 19.6, 1.9), mott(DRESS, seed=2))
    m.box("body", "faixa", (-3.2, 16.0, -2.3), (3.2, 17.4, 2.2), mott("4a4553", seed=3))
    m.box("body", "quadril", (-3.6, 13.0, -2.2), (3.6, 16.6, 2.2), folds(DRESS, 1))
    for s, t in ((1, "r"), (-1, "l")):
        m.cbox("body", f"ombro_{t}", (4.0 * s, 22.9, 0), (2.6, 2.6, 4.2), mott("3d3448", seed=4 + s), rot=[0, 0, -14 * s])
    m.cbox("body", "corrente_peito", (-.2, 19.6, -2.75), (1.1, 10.4, .6), chain(0), rot=[0, 0, -40])
    m.cbox("body", "corrente_cinto", (0, 16.0, -2.6), (7.0, 1.0, .6), chain(1, True), rot=[0, 0, -7])
    m.seg("pend_tail", "pend_cauda", (-3.2, 15.4, -3.9), (-9.6, 7.6, -3.9), 1.1, .6, chain(2), .5)
    m.seg("body", "corrente_quadril", (-.6, 17.2, -2.7), (-3.4, 15.0, -3.9), 1.1, .6, chain(3), .4)

    # corpo desfeito por baixo da saia: um toco pálido que vira pó
    m.box("body", "nucleo", (-2.0, 8.0, -1.4), (2.0, 13.6, 1.4), fade(mott("6f6b78", seed=5), DUST, .3, 2, .1))
    m.box("body", "nucleo_ponta", (-1.3, 4.6, -1.0), (1.3, 8.4, 1.0),
          ragged(fade(mott("85818d", seed=6), DUST, .1, 4, .3), (0, 3, 1, 5, 2), hem=False))

    # saia longa em camadas de tiras, abrindo em sino; frente fendida
    def strips(shade_h, seed, depth=(3, 7, 1, 9, 5, 0, 6, 2, 8, 4)):
        return ragged(folds(shade_h, seed, 1.1), depth, seed)
    for s, t in ((1, "r"), (-1, "l")):
        m.box("skirtF", f"saia_f_{t}", (min(.3 * s, 3.9 * s), 8.0, -2.7), (max(.3 * s, 3.9 * s), 16.6, -1.8),
              strips("423f4c", 1 + s), rot=[13, 0, 7 * s], pivot=[2 * s, 16.6, -2.2])
        m.cbox("skirtF", f"saia_f_barra_{t}", (4.0 * s, 8.6, -3.4), (3.6, 9.4, .8), strips(DRESS_L, 4 + s),
               rot=[21, 0, 22 * s])
        bone = "skirtR" if s > 0 else "skirtL"
        m.cbox(bone, f"saia_lado_{t}", (4.5 * s, 11.0, 0), (1.3, 12.4, 4.8), strips(DRESS, 2 + s), rot=[0, 0, 19 * s])
        m.cbox(bone, f"saia_aba_{t}", (6.5 * s, 8.4, .4), (1.0, 9.4, 4.2), strips("433f4c", 5 + s), rot=[0, 0, 33 * s])
    m.box("skirtF", "saia_tira_f", (-.9, 9.0, -2.55), (.9, 16.4, -2.0), strips(DRESS_L, 6, (1, 5, 3)),
          rot=[7, 0, 0], pivot=[0, 16.4, -2.2])
    m.box("skirtB", "saia_b", (-3.9, 8.0, 1.6), (3.9, 16.8, 2.6), strips("423f4c", 3), rot=[-15, 0, 0], pivot=[0, 16.8, 2])
    m.box("skirtB", "saia_b2", (-5.0, 5.4, 3.0), (5.0, 13.2, 3.9), strips(DRESS, 7, (2, 8, 0, 11, 4, 6, 1, 9)),
          rot=[-25, 0, 0], pivot=[0, 13.2, 3.4])
    m.box("skirtB", "saia_b3", (-2.6, 9.0, 2.7), (2.6, 15.8, 3.5), strips(DRESS_L, 5), rot=[-12, 0, 0], pivot=[0, 15.8, 3])

    # cabeça: rosto pálido, cabelo preto liso, diadema de corrente, orelhas
    face = pix(["............",
                "hhhhhhhhhhhh",
                "hhhhhhhhhhhh",
                "hhhh.hhhhhhh",
                "hhh..h.hh.hh",
                "h.bbb..bbb.h",
                "h.WEE..EEW.h",
                "..EEE..EEE..",
                ".....nn.....",
                "............",
                "....mmmm....",
                "............",
                "............",
                "............"], {**EYE, "h": "1b1922", "b": "57525f", "n": "b4b0bc", "m": "5d5668"}, skin, glow="EW")
    hair = folds("24222c", 9, 1.2)
    m.box("head", "rosto", (-3.1, 23.8, -3.4), (3.1, 30.8, 2.0), per(skin, north=face, up=hair))
    m.box("head", "pescoco", (-1.3, 22.8, -1.3), (1.3, 24.4, 1.3), mott("85818d", seed=8))
    m.box("head", "cabelo_topo", (-3.8, 30.2, -3.9), (3.8, 32.4, 3.2), hair)
    m.box("head", "cabelo_nuca", (-3.6, 23.2, 1.6), (3.6, 30.8, 3.6), hair)
    for s, t in ((1, "r"), (-1, "l")):
        x0, x1 = sorted((2.8 * s, 3.9 * s))
        m.box("head", f"cabelo_lado_{t}", (x0, 21.0, -3.6), (x1, 30.8, 1.8), ragged(folds("2a2833", 2 + s), (3, 0, 5, 1, 4)))
        x0, x1 = sorted((2.4 * s, 3.5 * s))
        m.box("head", f"mecha_frente_{t}", (x0, 18.4, -3.85), (x1, 29.0, -3.25), ragged(folds("2d2b36", 4 + s), (0, 6, 2)))
        ear = ["o.....", "ooo...", ".oppo.", "..oppo", "...ooo"]
        x0, x1 = sorted((3.7 * s, 5.5 * s))
        m.box("head", f"orelha_{t}", (x0, 26.0, -.6), (x1, 28.8, 0), cut(ear, {"o": "b0acb8", "p": "7a7582"}, mirror=s < 0),
              rot=[0, 26 * s, 0], pivot=[3.7 * s, 27, -.3])
    tiara = chain(1, True)
    m.box("head", "corrente_diadema_f", (-4.0, 30.3, -4.2), (4.0, 31.4, -3.7), tiara)
    m.box("head", "corrente_diadema_b", (-4.0, 30.3, 3.4), (4.0, 31.4, 3.9), tiara)
    for s, t in ((1, "r"), (-1, "l")):
        x0, x1 = sorted((3.6 * s, 4.1 * s))
        m.box("head", f"corrente_diadema_{t}", (x0, 30.3, -4.0), (x1, 31.4, 3.7), tiara)
    m.box("hairB", "cabelo_longo", (-3.8, 17.0, 3.0), (3.8, 29.6, 4.4),
          ragged(fade(folds("33303d", 1, 1.3), "6a6673", .6, 3, .05), (2, 7, 0, 4, 9, 1, 5)), rot=[-6, 0, 0], pivot=[0, 28, 3.4])
    m.box("hairB", "cabelo_ponta", (-2.6, 12.6, 3.9), (2.6, 22.0, 4.8),
          ragged(fade(folds("302e3a", 5, 1.3), "77737f", .5, 5, .1), (1, 8, 3, 10, 0, 5)), rot=[-9, 0, 0], pivot=[0, 22, 4.3])
    dust_cluster(m, "dust_head", "cabeca", ((4.6, 31.8, .6, 1.1), (5.2, 33.0, 1.6, .8), (4.4, 32.6, 2.8, .9),
                                            (4.9, 30.0, 2.2, .7)), 2)

    # braços: manga larga rasgada, punho de corrente, mãos abertas para cima
    for side, s, t in (("right", 1, "r"), ("left", -1, "l")):
        sh = m.bones[f"{side}Arm"]["pivot"]
        el = m.bones[f"{side}Forearm"]["pivot"]
        ha = m.bones[f"{side}Forearm"]["tip"]
        a, fa = f"{side}Arm", f"{side}Forearm"
        m.seg(a, f"braco_{t}", sh, el, 2.5, 2.6, folds("34303e", 3 + s), .7)
        m.seg(fa, f"antebraco_{t}", el, ha, 2.0, 2.0, mott("8d8996", seed=22 + s), .3)
        wr = [p + (q - p) * .66 for p, q in zip(el, ha)]
        m.seg(fa, f"manga_{t}", el, wr, 3.3, 3.3, folds("2c2a35", 5 + s), .5)
        m.cbox(fa, f"manga_queda_{t}", (el[0] + .9 * s, el[1] - 2.0, el[2] - .9), (1.2, 4.6, 2.8),
               ragged(folds("34303e", 1 + s), (0, 4, 2)))
        m.seg(fa, f"pulseira_{t}", [p + (q - p) * .68 for p, q in zip(el, ha)],
              [p + (q - p) * .82 for p, q in zip(el, ha)], 2.8, 2.8, chain(1 + s, True), .2)
        # palma virada para cima e dedos curvados
        m.cbox(fa, f"palma_{t}", (ha[0], ha[1] + .1, ha[2] - .2), (3.2, 1.3, 2.8), mott("a09ca9", seed=24 + s))
        for n, dx in enumerate((-1.1, 0, 1.1)):
            m.cbox(fa, f"dedo{n}_{t}", (ha[0] + dx, ha[1] + 1.4, ha[2] - 1.7), (.8, 2.2, .8), mott("aeaab6", seed=26 + n),
                   rot=[-18, 0, -dx * 9])
        m.cbox(fa, f"polegar_{t}", (ha[0] - 1.9 * s, ha[1] + .9, ha[2] + .2), (.8, 1.8, .9), mott("aeaab6", seed=29),
               rot=[0, 0, 28 * s])
        px, py, pz = m.bones[f"pend_{t}"]["pivot"]
        m.box(f"pend_{t}", f"pend_pulso_{t}", (px - .5, py - 7.0, pz - .3), (px + .5, py + .4, pz + .3), chain(2 + s))

        # estilhaços de sombra: um grande e três lascas, flutuando sobre a mão
        cx, cy, cz = m.bones[f"shards_{t}"]["pivot"]
        for n, (dx, dy, dz, w, h, rz) in enumerate(((0, .6, 0, 1.8, 4.4, -6), (2.6, -2.2, .6, 1.0, 2.4, -24),
                                                   (-2.4, -1.8, -.4, 1.0, 2.2, 26), (.6, -3.7, -.8, .9, 1.4, 10),
                                                   (-1.6 if s > 0 else 2.0, 4.4, .2, .9, 1.6, 18))):
            m.cbox(f"shards_{t}", f"shard_{t}{n}", (cx + dx * s, cy + dy, cz + dz), (w, h, w * .8), crystal(n + s),
                   rot=[0, 20, rz * s])
            if h > 2.5:
                m.cbox(f"shards_{t}", f"shard_{t}{n}p", (cx + dx * s, cy + dy, cz + dz), (w * .5, h + 1.4, w * .5),
                       crystal(n + 7), rot=[0, 20, rz * s])

    # nuvem de pó sob a barra
    dust_cluster(m, "dust", "chao", (
        (-5.6, 4.2, -2.4, 1.6), (-2.8, 2.6, -3.2, 1.2), (.4, 3.0, -2.6, 2.0), (3.6, 2.2, -2.0, 1.4),
        (6.4, 4.4, -1.0, 1.2), (-7.0, 6.2, .8, 1.0), (7.4, 6.8, 1.4, .9), (-4.0, 1.4, 1.6, 1.0),
        (-.8, 1.0, .6, 1.3), (2.4, .8, 2.8, 1.0), (5.0, 2.8, 3.4, 1.5), (-5.6, 3.0, 4.0, 1.1),
        (-1.6, 3.6, 4.6, 1.7), (1.6, 4.4, 1.0, .8), (-2.2, 5.6, -2.8, .7), (4.6, 6.0, -3.0, .7)), 1)
    pranteadora_anims(m)
    write(m, metals=("corrente", "pend", "pulseira"))


def pranteadora_anims(m):
    G = ("saia", "dust", "shard", "pend", "cabelo", "mecha")

    def arms(ru, rf, lu, lf):
        return {"rightArm": A(*ru), "rightForearm": A(*rf), "leftArm": A(*lu), "leftForearm": A(*lf)}

    UP = lambda k=0: arms((.8, -.55 + .05 * k, -.12), (.36, .48 + .04 * k, -.8),
                          (-.8, -.55 + .05 * k, -.12), (-.36, .48 + .04 * k, -.8))

    def hands(spec):
        """posição das mãos (mundo do corpo) numa pose, para os estilhaços seguirem."""
        pose = solve(m, {k: v for k, v in spec.items() if "Arm" in k or "Forearm" in k}, None)
        return {t: m.point(pose, f"{s}Forearm", m.bones[f"{s}Forearm"]["tip"]) for s, t in (("right", "r"), ("left", "l"))}

    def shards(spec, spin=0, lift=0, spread=0, push=0):
        h, out = hands(spec), {}
        for s, t, side in ((1, "r", "right"), (-1, "l", "left")):
            tip = m.bones[f"{side}Forearm"]["tip"]
            d = [h[t][i] - tip[i] for i in range(3)]
            out[f"shards_{t}"] = RP((0, spin * s, 0), (d[0] + spread * s, d[1] + lift, d[2] - push))
        return out

    def hang_(sw=0):
        return {"pend_r": A(sw * .012, -1, sw * .006), "pend_l": A(sw * .012, -1, sw * .006),
                "pend_tail": A(-.62 + sw * .012, -.78, sw * .006)}

    def flow(f=0, b=0, s=0, hair=0):
        return {"skirtF": R(f), "skirtB": R(b), "skirtR": R(0, 0, s), "skirtL": R(0, 0, -s), "hairB": R(hair)}

    # idle: flutua, estilhaços orbitam (volta completa no loop)
    keys = []
    for i in range(9):
        a = 2 * math.pi * i / 8
        base = merge({"root": P(0, 1.0 * math.sin(a), 0), "body": R(2 * math.sin(a + 1)), "head": R(3 * math.sin(a - .8), 4 * math.sin(a), 4)},
                     UP(math.sin(a - .5)))
        keys.append((round(3.6 * i / 8, 3), merge(
            base, shards(base, 45 * i, .7 * math.sin(2 * a)), hang_(7 * math.sin(a - 1)),
            flow(3 * math.sin(a - 1.2), -4 * math.sin(a - 1.2), 3 + 3 * math.sin(a - 1.6), -4 - 4 * math.sin(a - 1.6)),
            {"dust": RP((0, 6 * math.sin(a), 0), (0, .6 * math.sin(a - 1.4), 0)), "dust_head": P(.3, .7 * (1 - math.cos(a)) / 2, 0)})))
    clip(m, "idle", 3.6, keys, "loop")
    keys = []
    for i in range(9):
        a = 2 * math.pi * i / 8
        base = merge({"root": P(0, .8 * math.sin(a), 0), "body": R(-13 + 2 * math.cos(a)), "head": R(10)},
                     UP(.4 * math.sin(a)))
        keys.append((round(1.6 * i / 8, 3), merge(
            base, shards(base, 45 * i, .6 * math.sin(a + 1), push=-1.2), hang_(22 + 6 * math.sin(a)),
            flow(-4 + 5 * math.sin(a), -22 - 6 * math.sin(a - .6), 8 + 3 * math.sin(a), -16 - 6 * math.sin(a - 1)),
            {"dust": RP((0, 8 * math.sin(a), 0), (0, .5 * math.sin(a), 2.0)), "dust_head": P(.3, .4, .8)})))
    clip(m, "move", 1.6, keys, "loop")
    rest = merge({"body": R(2 * math.sin(1)), "head": R(3 * math.sin(-.8), 0, 4)}, UP(math.sin(-.5)))
    rest = merge(rest, shards(rest), hang_(7 * math.sin(-1)),
                 flow(3 * math.sin(-1.2), -4 * math.sin(-1.2), 3 + 3 * math.sin(-1.6), -4 - 4 * math.sin(-1.6)), {"dust": P(0, .6 * math.sin(-1.4), 0)})

    # windup: os dois braços sobem acima da cabeça, abertos em V (lê de frente, de onde o jogador olha), e o corpo arqueia
    pull = arms((.82, .57, .05), (.22, .97, .02), (-.82, .57, .05), (-.22, .97, .02))
    wind = merge({"root": P(0, 3.6, 0), "body": RP((15, 0, 0), (0, 0, 1.2)), "head": R(16)}, pull)
    start = merge(wind, shards(wind, 540, 2.6, 1.6, -1.0), hang_(-12), flow(8, -4, 14, 12),
                  {"dust": RP((0, 60, 0), (0, 2.2, 0)), "dust_head": P(.6, 1.6, .6)})
    early = merge({"root": P(0, -.6, 0), "body": R(-6), "head": R(-10)}, UP(-2))
    half = merge({"root": P(0, 2.0, 0), "body": RP((8, 0, 0), (0, 0, .6)), "head": R(8)},
                 arms((1, .05, -.1), (.55, .83, -.1), (-1, .05, -.1), (-.55, .83, -.1)))
    clip(m, "windup", 1.0, [
        (0, rest),
        (.2, merge(early, shards(early, 60, -.8, -.6), hang_(5), flow(-3, 3, 0, -3))),
        (.55, merge(half, shards(half, 250, 2.0, 2.2), hang_(-6), flow(5, -3, 9, 7), {"dust": RP((0, 30, 0), (0, 1.2, 0))})),
        (.85, start), (1.0, start)], ground=None, lag={"skirtF": .05, "skirtB": .06, "hairB": .07, "pend_tail": .07})
    # golpe: os braços desabam para os lados e para baixo, o tronco se dobra por cima deles
    cast = arms((.86, -.42, -.3), (.62, -.6, -.5), (-.86, -.42, -.3), (-.62, -.6, -.5))
    fwd = merge({"root": P(0, -.8, 0), "body": RP((-30, 0, 0), (0, 0, -2.4)), "head": R(22)}, cast)
    end = merge(fwd, shards(fwd, 810, -4.0, -3.6, 11.0), hang_(30), flow(-6, -34, 12, -26),
                {"dust": RP((0, 90, 0), (0, .6, 1.6)), "dust_head": P(.4, .6, 1.4)})
    clip(m, "attack", .3, [
        (0, start),
        (.1, merge(fwd, shards(fwd, 650, -1.0, 0, 3.0), hang_(18), flow(0, -20, 14, -12))),
        (.2, merge(end, {"body": RP((-34, 0, 0), (0, 0, -3.0))})), (.3, end)], lag={"skirtB": .03, "hairB": .04})
    # volta: exausta, os braços pendem (é a abertura para bater)
    back = merge({"root": P(0, -.6, 0), "body": R(-12), "head": R(-8)},
                 arms((.4, -.91, -.05), (.12, -.99, -.1), (-.4, -.91, -.05), (-.12, -.99, -.1)))
    clip(m, "recovery", .6, [
        (0, end),
        (.15, merge(end, shards(fwd, 860, -4.5, -3.0, 9.0), hang_(-18), flow(2, -12, 5, -6))),
        (.4, merge(back, shards(back, 990, -.6), hang_(-8), flow(4, 4, 0, 5))),
        (.6, merge(rest, shards(rest, 1080)))], lag={"skirtF": .05, "skirtB": .06, "hairB": .08, "pend_tail": .08})
    flinch = merge({"root": P(0, -.6, 0), "body": RP((19, -10, 6), (0, 0, 1.6)), "head": R(-20, 12, 8)},
                   arms((.95, -.2, .2), (.7, .2, -.6), (-.95, -.2, .2), (-.7, .2, -.6)))
    clip(m, "hit", .3, [
        (0, rest),
        (.08, merge(flinch, shards(flinch, 35, 1.4, 2.0), hang_(-30), flow(-12, 10, 8, 12),
                    {"dust": P(0, 1.0, 1.0), "dust_head": P(1.0, 1.2, 1.0)})),
        (.3, rest)])
    # morte: os estilhaços caem, o corpo desce e tomba de bruços, a saia se espalha
    jolt = merge({"root": P(0, 2.4, 0), "body": R(17), "head": R(-26)},
                 arms((.9, .2, .1), (.6, .7, -.3), (-.9, .2, .1), (-.6, .7, -.3)))
    sink = merge({"root": P(0, -3.0, 0), "body": R(-14, 0, -5), "head": R(-24)},
                 arms((.6, -.8, -.1), (.35, -.6, -.7), (-.6, -.8, -.1), (-.35, -.6, -.7)))
    down = merge({"body": RP((-76, 8, -6), (0, 0, 0)), "head": R(34, 26, 10)},
                 arms((.85, .1, -.5), (.4, .1, -.9), (-.85, .1, -.5), (-.4, .1, -.9)))

    # o corpo está preso à raiz; como os estilhaços são filhos dele, resolve a posição no referencial do corpo
    def on_floor(spec, k):
        pose = solve(m, spec, None)
        low = m.min_y(pose, G)
        pose.setdefault("root", {})["p"] = [0, -low, 0]
        M, t = m.world(pose)["body"]
        out = {}
        for s, tag in ((1, "r"), (-1, "l")):
            piv = m.bones[f"shards_{tag}"]["pivot"]
            want = [13.0 * s, 2.6, -7.0 - 2 * s]
            local = mv(mt(M), [a - b for a, b in zip(want, t)])
            flat = to_euler(mmul(mt(M), euler((0, 0, 84 * s))))
            out[f"shards_{tag}"] = RP(tuple(v * k for v in flat), tuple((a - b) * k for a, b in zip(local, piv)))
        return out

    end_d = merge(down, on_floor(down, 1), {"pend_r": A(.25, -.05, -1), "pend_l": A(-.25, -.05, -1), "pend_tail": A(-.7, 0, .7)},
                  flow(-20, -6, 30, -10),
                  {"dust": RP((0, 30, 0), (0, -.6, 0)), "dust_head": P(1.5, 3.0, 1.5)})
    clip(m, "death", 1.2, [
        (0, rest),
        (.2, merge(jolt, shards(jolt, 120, 3.0, 2.5), hang_(-24), flow(-10, 8, 16, 14),
                   {"dust": P(0, 1.6, 0), "dust_head": P(.8, 1.5, .8)})),
        (.6, merge(sink, shards(sink, 200, -6.0, 3.0), hang_(14), flow(24, -14, 26, -8),
                   {"dust": P(0, .8, 0), "dust_head": P(1.2, 2.4, 1.2)})),
        (.95, merge(end_d, {"body": RP((-82, 8, -6), (0, 0, 0))})),
        (1.2, end_d)], "hold")
    # assenta o corpo no chão nas duas últimas chaves
    length, loop, tracks = m.clips["death"]
    ys = []
    for i in (-2, -1):
        pose = {b: {c: list(v[i][1]) for c, v in ch.items()} for b, ch in tracks.items()}
        pose.pop("root", None)
        ys.append(-m.min_y(pose, G))
    root = tracks["root"]["p"]
    for i, y in zip((-2, -1), ys):
        root[i] = (root[i][0], [0, round(y, 2), 0])
        t, v = tracks["dust"]["p"][i]  # o pó é filho da raiz: compensa a descida e fica no chão
        tracks["dust"]["p"][i] = (t, [v[0], round(-y - .4, 2), v[2]])


BUILDERS = {"desbotado_lamina": lamina, "desbotado_lanceiro": lanceiro, "desbotado_pranteadora": pranteadora}

if __name__ == "__main__":
    for name in (sys.argv[1:] or BUILDERS):
        BUILDERS[name]()
