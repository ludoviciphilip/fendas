"""Kit dos chefes: caixas orientadas, pintura, correntes de ossos (cipós, capa), IK, gravação e medições.

Base: bandidos_kit.py (cinemática, IK de dois ossos, cozimento a 24 q/s, gravação). Frente = -Z,
direita do personagem = +X. Pintores aqui têm assinatura p(face, u, v, W, H, semente) -> (r,g,b) | None
(recorte) | ((r,g,b), True) (aceso).
"""
import json
import math
import sys
import zlib

sys.dont_write_bytecode = True
import bandidos_kit as K
import build_dis_desbotados as D
from bandidos_kit import (FPS, HERE, add, cross, dot, ease, lerp, mixv, sub, two_bone, set_rot, times, track)
from build_dis_desbotados import FACES, I3, euler, mmul, mt, mv, rot_between, to_euler, unit

TAU = 2 * math.pi


def rot(x=0, y=0, z=0):
    return euler((x, y, z))


# ================================================================ cor
def hexc(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def tone(c, f):
    """f>0 clareia (luz quente clara), f<0 escurece (sombra fria)."""
    t = (248, 248, 240) if f >= 0 else (14, 12, 24)
    f = min(1.0, abs(f))
    return tuple(round(c[i] + (t[i] - c[i]) * f) for i in range(3))


def rnd(*a):
    h = zlib.crc32(repr(a).encode())
    h = ((h ^ (h >> 16)) * 0x45d9f3b) & 0xffffffff
    h = ((h ^ (h >> 16)) * 0x45d9f3b) & 0xffffffff
    return ((h >> 8) & 0xffff) / 0x10000


def bevel(col, f, u, v, W, H, hi=.22, lo=-.28):
    """quina clara em cima/esquerda, escura embaixo/direita; luz por face."""
    if f == "up":
        col = tone(col, .10)
    elif f == "down":
        col = tone(col, -.30)
    elif f in ("east", "west"):
        col = tone(col, -.06)
    if H >= 3 and v == 0:
        col = tone(col, hi)
    elif H >= 3 and v == H - 1:
        col = tone(col, lo)
    elif W >= 3 and u == 0:
        col = tone(col, hi * .45)
    elif W >= 3 and u == W - 1:
        col = tone(col, lo * .6)
    return col


def flat(h, var=.07, cell=2, hi=.2, lo=-.26):
    """material liso com manchas cell x cell e quina."""
    c = hexc(h)

    def p(f, u, v, W, H, s):
        r = rnd(s, f, u // cell, v // cell)
        col = tone(c, -var if r < .2 else var if r > .82 else 0)
        return bevel(col, f, u, v, W, H, hi, lo)
    return p


def lit(h, core=None):
    """pixels acesos (vão para a camada emissiva)."""
    c = hexc(h)
    k = hexc(core) if core else None

    def p(f, u, v, W, H, s):
        if k and abs(u - (W - 1) / 2) <= W * .22 and abs(v - (H - 1) / 2) <= H * .22:
            return (k, True)
        return (c, True)
    return p


def per(default, **faces):
    return lambda f, u, v, W, H, s: faces.get(f, default)(f, u, v, W, H, s)


# ================================================================ modelo
class Boss(K.Rig):
    def __init__(self, stem):
        super().__init__(stem)

    def box(self, bone, name, frm, to, paint, rot=None, pivot=None, k=1.0):
        s = zlib.crc32(name.encode()) % 9973
        D.Model.box(self, bone, name, frm, to, lambda f, u, v, W, H: paint(f, u, v, W, H, s),
                    [round(a, 2) for a in rot] if rot else None, pivot)
        self.cubes[-1]["k"] = k

    def cb(self, bone, name, c, size, paint, rot=None, pivot=None, k=1.0):
        """caixa centrada em c (rot em graus, gira em torno de pivot ou do centro)."""
        self.box(bone, name, [a - b / 2 for a, b in zip(c, size)], [a + b / 2 for a, b in zip(c, size)], paint,
                 rot, pivot or (list(c) if rot else None), k)

    def seg(self, bone, name, p0, p1, w, d, paint, ext=.4, k=1.0, roll=0):
        """caixa de p0 até p1 (eixo Y local de cima para baixo: topo da textura em p0)."""
        v = unit(sub(p1, p0))
        R = rot_between([0, -1, 0], v)
        if roll:
            R = mmul(R, rot(0, roll, 0))
        c = [(a + b) / 2 for a, b in zip(p0, p1)]
        ln = math.dist(p0, p1) + 2 * ext
        self.cb(bone, name, c, (w, ln, d), paint, to_euler(R), c, k)

    def spike(self, bone, name, base, tip, w, paint, mid=.55, k=1.0, t=.45):
        """estaca em dois degraus: base larga e ponta fina."""
        m = lerp(base, tip, mid)
        self.seg(bone, name + "_a", base, m, w, w, paint, ext=.3, k=k)
        self.seg(bone, name + "_b", m, tip, w * t, w * t, paint, ext=.2, k=k)


# ---------------------------------------------------------- atlas
_PPU = [2.0]


def face_px(c, f):
    ppu = _PPU[0] * c.get("k", 1.0)
    dx, dy, dz = (c["to"][i] - c["frm"][i] for i in range(3))
    w, h = {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy), "up": (dx, dz), "down": (dx, dz)}[f]
    return max(1, round(w * ppu)), max(1, round(h * ppu))


def fit_atlas(m):
    D.face_px = face_px
    for p in (2.0, 1.85, 1.7, 1.55, 1.45, 1.35, 1.25, 1.15, 1.05, 1.0, .9):
        _PPU[0] = p
        try:
            D.pack(m)
            return p
        except AssertionError:
            continue
    raise SystemExit("atlas cheio: " + m.stem)


def save(m, order, metals=(), visible=(5, 5, 1.6)):
    ppu = fit_atlas(m)
    K.write(m, order, metals)
    path = HERE / f"{m.stem}.bbmodel"
    bb = json.loads(path.read_text())
    bb["visible_box"] = list(visible)
    path.write_text(json.dumps(bb, indent=1))
    print(f"  {ppu} px/unidade")


# ---------------------------------------------------------- correntes de ossos
def world_of(m, pose, bone, p):
    M, t = m.world(pose)[bone]
    return add(mv(M, p), t)


def chain(m, pose, prev, bones, dirs, rest_dir, floor=None, stretch=1.0, heading=1.0):
    """orienta cada osso da corrente para dirs[i] (mundo). rest_dir = direção das caixas sem rotação.
    floor = altura mínima de cada junta (ou None): direções que afundariam são levantadas.
    stretch alonga a corrente no eixo rest_dir (escala no primeiro osso; use só com a corrente reta)."""
    PM, pt = m.world(pose)[m.bones[bones[0]]["parent"]]
    start = add(mv(PM, m.bones[bones[0]]["pivot"]), pt)
    if bones[0] in pose and "p" in pose[bones[0]]:
        start = add(start, mv(PM, pose[bones[0]]["p"]))
    axis = max(range(3), key=lambda i: abs(rest_dir[i]))
    for i, (bone, d) in enumerate(zip(bones, dirs)):
        d = unit(d)
        nxt = bones[i + 1] if i + 1 < len(bones) else None
        if nxt:
            ln = math.dist(m.bones[bone]["pivot"], m.bones[nxt]["pivot"])
        else:
            ln = m.bones[bone].get("len", 4.0)
        ln *= stretch
        if floor is not None:
            need = (floor - start[1]) / ln
            if d[1] < need:
                need = min(.98, max(-1.0, need))
                hx, hz = d[0], d[2]
                if math.hypot(hx, hz) < .35:  # quase a prumo: o rumo não pode virar de um quadro para o outro
                    hz += heading * .35
                f = math.sqrt(max(0, 1 - need * need)) / (math.hypot(hx, hz) or 1)
                d = [hx * f, need, hz * f]
        Mw = rot_between(rest_dir, d)
        set_rot(m, pose, bone, mmul(mt(PM), Mw), prev)
        PM = Mw
        start = add(start, d, ln)
    if stretch != 1.0:
        s = [1.0, 1.0, 1.0]
        s[axis] = stretch
        pose.setdefault(bones[0], {})["s"] = s
    return start


def rest_chain(m, bones, dirs, rest_dir):
    """rotações de repouso (na geometria) que curvam a corrente."""
    PM = I3
    for bone, d in zip(bones, dirs):
        Mw = rot_between(rest_dir, unit(d))
        m.bones[bone]["rest"] = [round(v, 2) for v in to_euler(mmul(mt(PM), Mw))]
        PM = Mw


def sphere(yaw, pitch):
    """direção: yaw 0 = frente (-Z), positivo para +X; pitch positivo sobe."""
    y, p = math.radians(yaw), math.radians(pitch)
    return [math.sin(y) * math.cos(p), math.sin(p), -math.cos(y) * math.cos(p)]


def place(m, pose, prev, bone, R_world, P_world):
    """coloca um osso com orientação e pivô dados no mundo."""
    PM, pt = m.world(pose)[m.bones[bone]["parent"]]
    set_rot(m, pose, bone, mmul(mt(PM), R_world), prev)
    pose[bone]["p"] = sub(mv(mt(PM), sub(P_world, pt)), m.bones[bone]["pivot"])


def limb(m, pose, prev, upper, lower, S, target, pole, elbow, hand, reach=0.0):
    """IK de um membro no espaço do pai de `upper` (ossos sem rotação de repouso)."""
    ln = math.dist(m.bones[upper]["pivot"], elbow) + math.dist(elbow, hand)
    over = math.dist(S, target) - (ln - .05)
    if over > 0 and reach:
        S = add(S, unit(sub(target, S)), min(reach, over))
    p = sub(S, m.bones[upper]["pivot"])
    if any(abs(v) > 1e-6 for v in p):
        pose.setdefault(upper, {})["p"] = p
    a = m.bones[upper]["pivot"]
    u = unit(sub(hand, a))
    v = sub(elbow, a)
    pole_rest = unit(add(v, u, -dot(v, u)))
    return two_bone(m, pose, prev, upper, lower, S, target, pole, elbow, hand, pole_rest)


def bake(m, name, length, loop, qfn, posefn, after=None):
    """after = clipe anterior: os ângulos de Euler continuam a partir da última pose dele (o jogo mistura
    número por número, então a mesma orientação com outro trio pisca o membro)."""
    frames, prev = [], m.clips[after][2][-1][1] if after else {}
    for t in times(length):
        q = qfn(t)
        prev = posefn(q, prev)
        frames.append((t, prev, q))
    m.clips[name] = (length, loop, frames)


def euler_report(m, chains, guard):
    """maior diferença por componente entre última e primeira chave (r em graus, p em unidades, como
    gravadas) e, no fim da recuperação, contra a guarda (primeiro quadro de `guard`)."""
    def val(pose, bone, ch):
        one = 1.0 if ch == "s" else 0.0
        return [round(v, 2) for v in pose.get(bone, {}).get(ch, (one,) * 3)]

    def diff(a, b, ch):
        return max((abs(x - y), bone) for bone in m.bones for x, y in zip(val(a, bone, ch), val(b, bone, ch)))

    base = m.clips[guard][2][0][1]
    for seq in chains:
        out = []
        for a, b in zip(seq, seq[1:]):
            x, y = m.clips[a][2][-1][1], m.clips[b][2][0][1]
            r, p, s = diff(x, y, "r"), diff(x, y, "p"), diff(x, y, "s")
            out.append(f"{a}>{b}: r={r[0]:.2f} p={p[0]:.2f} s={s[0]:.2f}")
        end = m.clips[seq[-1]][2][-1][1]
        r, p = diff(end, base, "r"), diff(end, base, "p")
        out.append(f"fim {seq[-1]} vs guarda: r={r[0]:.2f} ({r[1]}) p={p[0]:.2f}")
        print("  euler " + " | ".join(out))


def wave(t, period, phase=0.0):
    return math.sin(TAU * (t / period + phase))


def gait(u, stride, lift, duty):
    """(dz, dy): apoio recua em velocidade constante; voo volta por cima."""
    u %= 1
    if u < duty:
        return -stride / 2 + stride * u / duty, 0.0
    q = (u - duty) / (1 - duty)
    s = q * q * (3 - 2 * q)
    return stride / 2 - stride * s, lift * math.sin(math.pi * q) ** .9


def low_of(m, pose, pick):
    w = m.world(pose)
    best = 1e9
    for c in m.cubes:
        if pick(c):
            M, t = w[c["bone"]]
            sc = pose.get(c["bone"], {}).get("s")
            if sc:
                continue
            best = min(best, min(sum(M[1][k] * p[k] for k in range(3)) for p in m.corners(c)) + t[1])
    return best


# ---------------------------------------------------------- medições
def measure(m, feet=(), weapon=None, body=None, stretchy=None, joins=()):
    """feet: [(osso, ponto local)]; weapon/body/stretchy: filtros de cubos; joins: [(clipe, próximo)]."""
    out = {}
    stretchy = stretchy or (lambda c: False)
    for name, (length, loop, frames) in m.clips.items():
        worst, floor, floor_w, slide, cross_d, cross_at = (0, "", 0), 1e9, 1e9, 0.0, 0.0, ""
        prev = None
        speeds = []
        for t, pose, q in frames:
            w = m.world(pose)
            floor = min(floor, low_of(m, pose, lambda c: not stretchy(c) and not (weapon and weapon(c))))
            if weapon:
                floor_w = min(floor_w, low_of(m, pose, weapon))
                for wc in [c for c in m.cubes if weapon(c)]:
                    A = K.obb(m, w, wc)
                    for bc in [c for c in m.cubes if body and body(c)]:
                        d = K.overlap(A, K.obb(m, w, bc))
                        if d > cross_d:
                            cross_d, cross_at = d, f"{wc['name']}x{bc['name']}@{t}"
            pos = [add(mv(w[b][0], p), w[b][1]) for b, p in feet]
            if prev:
                pt, pp, pf = prev
                for bone in m.bones:
                    rest = m.bones[bone]["rest"]
                    a = K.angle(rot(*add(rest, pp.get(bone, {}).get("r", (0, 0, 0)))),
                                rot(*add(rest, pose.get(bone, {}).get("r", (0, 0, 0)))))
                    if a > worst[0]:
                        worst = (a, bone, t)
                for (b, p), a, z in zip(feet, pf, pos):
                    if a[1] <= p[1] + .06 and z[1] <= p[1] + .06 and name != "death":
                        if name == "move":
                            speeds.append((z[2] - a[2]) / (t - pt))
                            slide = max(slide, abs(z[0] - a[0]))
                        else:
                            slide = max(slide, math.hypot(z[0] - a[0], z[2] - a[2]))
            prev = (t, pose, pos)
        seam = 0.0
        if loop == "loop":
            a, b = frames[0][1], frames[-1][1]
            for bone in set(a) | set(b):
                for ch in ("r", "p"):
                    seam = max(seam, max(abs(x - y) for x, y in zip(a.get(bone, {}).get(ch, (0, 0, 0)),
                                                                     b.get(bone, {}).get(ch, (0, 0, 0)))))
        r = dict(quadros=len(frames), giro=round(worst[0], 1), osso=f"{worst[1]}@{worst[2]}", chao=round(floor, 2),
                 desliza=round(slide, 3), emenda=round(seam, 3))
        if weapon:
            r.update(chao_arma=round(floor_w, 2), cruza=round(cross_d, 2), onde=cross_at)
        if speeds:
            r["v_apoio"] = (round(min(speeds), 1), round(max(speeds), 1))
        out[name] = r
    for a, b in joins:
        x, y = m.clips[a][2][-1][1], m.clips[b][2][0][1]
        out[a]["junta_com_" + b] = round(max(K.angle(rot(*add(m.bones[n]["rest"], x.get(n, {}).get("r", (0, 0, 0)))),
                                                     rot(*add(m.bones[n]["rest"], y.get(n, {}).get("r", (0, 0, 0)))))
                                             for n in m.bones), 1)
    return out


def report(m, res):
    print(f"{m.stem}: {len(m.cubes)} cubos")
    for n, r in res.items():
        print(f"  {n:14s} " + " ".join(f"{k}={v}" for k, v in r.items()))


# ---------------------------------------------------------- arma na mão
def hold(m, pose, prev, bone, fore, hand_pt, axis_body, edge_body, length, plant=0.0, floor=1.4):
    """arma montada ao longo de -Y: eixo/fio dados no espaço do tronco; a ponta nunca passa de `floor`.
    plant=1 encosta a ponta em `floor`."""
    w = m.world(pose)
    BM = w["body"][0]
    FM, ft = w[fore]
    hand = add(mv(FM, hand_pt), ft)
    a = unit(mv(BM, unit(axis_body)))
    need = max(-.99, min(.99, (floor - hand[1]) / length))
    dy = max(need, a[1] + (need - a[1]) * plant)
    h = math.hypot(a[0], a[2])
    if h < 1e-6:
        a, h = [a[0], a[1], -1.0], 1.0
    k = math.sqrt(max(0, 1 - dy * dy)) / h
    a = [a[0] * k, dy, a[2] * k]
    Mw = K.orient([0, -1, 0], [1, 0, 0], a, mv(BM, edge_body))
    set_rot(m, pose, bone, mmul(mt(FM), Mw), prev)


def on_floor(m, pose, skip=()):
    """sobe a raiz se algo (fora `skip`) atravessar o chão; devolve quanto subiu."""
    low = low_of(m, pose, lambda c: c["bone"] not in skip)
    if low < 0:
        p = pose["root"].get("p", [0, 0, 0])
        pose["root"]["p"] = [p[0], p[1] - low, p[2]]
        return -low
    return 0.0


def rest_from(m, pose, bones):
    """a pose de guarda vira a rotação de repouso da geometria (só ossos orientados por set_rot)."""
    for b in bones:
        r = pose.get(b, {}).get("r")
        if r:
            m.bones[b]["rest"] = [round(a + v, 2) for a, v in zip(m.bones[b]["rest"], r)]


def track4(base, keys, t, feet, step_lift=0.0):
    """como bandidos_kit.track, para qualquer conjunto de pés: keys [(t, mudanças, easing)]."""
    full = [(k[0], {**base, **k[1]}, k[2] if len(k) > 2 else "io") for k in keys]
    if t <= full[0][0]:
        return dict(full[0][1])
    for (t0, a, _), (t1, b, e) in zip(full, full[1:]):
        if t <= t1 + 1e-9:
            x = min(1.0, (t - t0) / (t1 - t0))
            q = {n: mixv(a[n], b[n], ease(x, e)) for n in a}
            for n in feet:
                if math.dist((a[n][0], a[n][2]), (b[n][0], b[n][2])) > .2:
                    up = max(0.0, step_lift * min(1.0, math.sin(math.pi * x) * 2.2))
                    q[n] = [q[n][0], q[n][1] + up, q[n][2]]
            return q
    return dict(full[-1][1])
