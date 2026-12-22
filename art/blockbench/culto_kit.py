"""Kit do culto: tecido em segmentos, pose/clipes sobre o bandidos_kit e materiais em faixas limpas."""
import math
import sys

sys.dont_write_bytecode = True
import bandidos_kit as K
import build_bandidos as B
import build_dis_desbotados as D
from bandidos_kit import add, arm_pose, body_pose, ground, held, rot, sub, unit
from build_dis_desbotados import hexc, mv, rnd, tone

CLOTH = ("cape", "skirt", "stole", "veil", "sleeve", "tail", "loin")


def is_cloth(c):
    return c["bone"].startswith(CLOTH)


# ================================================================ materiais
def robe(h, seed=0, trim=None, edge=True, k=1.0):
    """pano: dobras largas em 3 tons, luz no alto, friso claro na barra (sem ruído)."""
    c = hexc(h)
    t = hexc(trim) if trim else None

    def p(f, u, v, W, H):
        fi = K.FACES.index(f)
        a = (0, .07, 0, -.11, 0, .04, -.07)[(u // 2 + seed * 3 + fi) % 7]
        if rnd(u // 2, v // 3, seed, fi) < .1:
            a -= .06
        col = tone(c, a * k)
        if f == "up":
            return tone(col, .09)
        if f == "down":
            return tone(col, -.3)
        if H > 5 and v >= H * .72:
            col = tone(col, -.07)
        if t and H > 4 and v >= H - 2:
            return tone(t, a * k * .6)
        if edge and H > 3 and v == 0:
            col = tone(col, .12)
        if edge and W > 4 and u in (0, W - 1):
            col = tone(col, -.2)
        return col
    return p


def tatter(base, depth, seed=0, lip=None, holes=0.0, rows=2):
    """barra em tiras rasgadas (recorte alphatest), com um fio de luz na ponta."""
    lc = hexc(lip) if lip else None

    def p(f, u, v, W, H):
        if f == "down":
            return None
        if f == "up":
            return base(f, u, v, W, H)
        fi = K.FACES.index(f)
        d = min(depth[(u // 2 + seed + fi * 3) % len(depth)], max(0, H - 3))
        if v >= H - d:
            return None
        if holes and W > 6 and H * .35 < v < H - d - 3 and rnd(u // 2, v // 3, seed + 31) < holes:
            return None
        col = base(f, u, v, W, H)
        if lc and col is not None and v >= H - d - rows:
            return lc
        return col
    return p


def overlay(base, rows, pal, glow="", faces=("north",), at=(.5, .5), mirror=False):
    """desenho em pixels (1 caractere = 1 px) centrado na face; '.' = material."""
    def p(f, u, v, W, H):
        if f in faces:
            rw, rh = len(rows[0]), len(rows)
            x0, y0 = round((W - rw) * at[0]), round((H - rh) * at[1])
            i, j = u - x0, v - y0
            if mirror:
                i = rw - 1 - i
            if 0 <= i < rw and 0 <= j < rh and rows[j][i] != ".":
                col = hexc(pal[rows[j][i]])
                return (col, True) if rows[j][i] in glow else col
        return base(f, u, v, W, H)
    return p


def solid(h, lit=False, k=.12):
    c = hexc(h)

    def p(f, u, v, W, H):
        col = tone(c, k if f == "up" else -k * 2 if f == "down" else -k if f in ("east", "west") else 0)
        return (col, True) if lit else col
    return p


def bone_mat(h="d9cba6"):
    c = hexc(h)

    def p(f, u, v, W, H):
        col = tone(c, .1 if (f == "up" or v == 0) else -.3 if f == "down" else -.16 if f in ("east", "west") else 0)
        if H > 2 and v == H - 1:
            col = tone(col, -.24)
        return col
    return p


def gem(base="a94cf0", lit="e7b8ff", seed=0):
    """cristal aceso: facetas em três tons."""
    a, b = hexc(base), hexc(lit)

    def p(f, u, v, W, H):
        k = (u + v // 2 + seed + K.FACES.index(f)) % 4
        col = b if k == 0 or (f == "up") else tone(a, -.18) if k == 2 else a
        return (col, True)
    return p


# ================================================================ pose
def drape(m, pose, q, chains):
    """chains: [(osso_alto, osso_baixo|None, lados, 'f'|'b'|'s', ganho)]: a aba acompanha a coxa e dobra."""
    fwd = {}
    for side in ("right", "left"):
        M = m.world(pose)[f"{side}Leg"][0]
        root = m.world(pose)["root"][0]
        L = m.limbs[side]
        d0 = sub(L["kn"], L["hp"])
        d = mv(K.mt(root), mv(M, d0))
        fwd[side] = math.degrees(math.atan2(-d[2], -d[1]) - math.atan2(-d0[2], -d0[1]))
    bx = q["body_r"][0]
    lie = max(0.0, 1.0 - abs(q["root_r"][0]) / 80.0)  # deitado: as abas assentam no corpo
    for up, low, sides, kind, gain in chains:
        legs = [fwd[s] for s in sides]
        if kind == "f":
            a = max(0.0, min(70, (max(legs) - bx) * gain))
        elif kind == "b":
            a = min(0.0, max(-70, (min(legs) - bx) * gain)) - q.get("flare", 0.0)
        else:
            a = -bx * .8
        z = 0.0
        if kind == "s":
            z = (1 if sides[0] == "right" else -1) * q.get("flare", 0.0) * .7
        a, z = a * lie, z * lie
        pose[up] = {"r": [a, 0, z]}
        if low:
            bend = -a * .34 if kind == "f" else -q.get("flare", 0.0) * .5 - a * .18
            pose[low] = {"r": [bend * lie + q.get("swing", 0.0) * lie, 0, z * .5]}


def lift_cloth(m, pose):
    """barra que passaria do chão sobe (o pano encolhe para dentro do segmento de cima): contínuo, sem estalo."""
    for bone, b in m.bones.items():
        if not bone.startswith(CLOTH):
            continue
        low = K.low_of(m, pose, lambda c, n=bone: c["bone"] == n)
        if low < .02:
            M = m.world(pose)[b["parent"]][0]
            d = mv(K.mt(M), [0, .02 - low, 0])
            p = pose.setdefault(bone, {}).get("p", [0, 0, 0])
            pose[bone]["p"] = [x + y for x, y in zip(p, d)]


# clipe que continua outro: parte da última pose dele, para os ângulos de Euler seguirem (o jogo mistura número a número)
AFTER = {"attack": "windup", "recovery": "attack", "attack_spikes": "windup_spikes", "cast_summon": "windup_summon",
         "attack_lance": "windup_lance"}


def bake_chained(m, name, length, loop, qfn, posefn):
    before = AFTER.get(name)
    frames, prev = [], dict(m.clips[before][2][-1][1]) if before else {}
    for t in K.times(length):
        q = qfn(t)
        pose = posefn(q, prev)
        frames.append((t, pose, q))
        prev = pose
    m.clips[name] = (length, loop, frames)


def make_clips(m, clips, *, arms=True, weapons=(), extra=None, chains=(), drops=(), after=None, floats=False):
    """clips: {nome: (duração, loop, fn(t)->q, morto)}; weapons: [(osso, lado, eixo, fio, chave_q)]."""
    wbones = {w[0] for w in weapons} | {"staff", "crystal"}
    weapon_pick = lambda c: c["bone"] in wbones

    def posefn(dead):
        def build(q, prev):
            pose = body_pose(m, q, prev)
            arm_pose(m, pose, prev, "right", q["rh"], q["rp"])
            arm_pose(m, pose, prev, "left", q["lh"], q["lp"])
            for bone, side, axis, edge, key in weapons:
                fore = K.mmul(K.euler(pose[f"{side}Arm"]["r"]), K.euler(pose[f"{side}Forearm"]["r"]))
                held(m, pose, prev, bone, fore, axis, edge, q[f"wa{key}"], q[f"we{key}"])
            if extra:
                extra(m, pose, prev, q)
            drape(m, pose, q, chains)
            if dead:
                pick = lambda c: not is_cloth(c) and not weapon_pick(c) and not c["name"].startswith("orb")
                if not floats or K.low_of(m, pose, pick) < 0:  # quem flutua só é apoiado quando chega ao chão
                    ground(m, pose, pick)
                if q["drop"] > 0:
                    for fn in drops:
                        fn(m, pose, prev, q)
                lift_cloth(m, pose)
            else:
                lift_cloth(m, pose)
                for bone, *_ in (() if after else weapons):  # quem tem `after` cuida do chão sozinho
                    B.raise_weapon(m, pose, prev, bone, lambda c, b=bone: c["bone"] == b)
            if after:
                after(m, pose, prev, q, dead)
            return pose
        return build

    for name, (length, loop, fn, dead) in clips.items():
        bake_chained(m, name, length, loop, fn, posefn(dead))


def measure(m, weapon, body, contact_speed, joins):
    """bandidos_kit.measure + emenda entre clipes encadeados (maior diferença de junta, em graus)."""
    out = K.measure(m, weapon, body, contact_speed)
    for a, b in joins:
        x, y = m.clips[a][2][-1][1], m.clips[b][2][0][1]
        gap = max(K.angle(rot(*add(m.bones[n]["rest"], x.get(n, {}).get("r", (0, 0, 0)))),
                          rot(*add(m.bones[n]["rest"], y.get(n, {}).get("r", (0, 0, 0))))) for n in m.bones)
        out[a]["junta_com_" + b] = round(gap, 1)
    return out
