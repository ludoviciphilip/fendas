#!/usr/bin/env python3
"""Famílias 0.16.10, lote B: sem_volta_abutre (atira) e oco_catapulta (atira).

Frente = -Z, direita do personagem = +X, 16 unidades = 1 bloco. Rotações no espaço do .bbmodel
(mão direita, Rz*Ry*Rx): x+ leva o topo para trás e o que pende para a frente.
Atlas 256 pintado em regiões chapadas (3 ou 4 tons e emendas de 1 px, sem ruído), passe _glow separado.
Matemática, modelo e empacotador vêm de build_dis_desbotados.py.
Animação: chaves de PARÂMETROS amostradas a 40 quadros por segundo e resolvidas por IK/FK.
Rodar: /usr/bin/python3 art/blockbench/build_dis_familias_b.py [id ...]
"""
import json
import math
import sys
import uuid
from pathlib import Path

sys.dont_write_bytecode = True
import build_dis_desbotados as d  # noqa: E402
from build_dis_desbotados import FACES, I3, Image, Model, data_url, euler, hexc, mmul, mt, mv, to_euler, unit  # noqa: E402

HERE = Path(__file__).resolve().parent
SIZE = 256
FPS = 40  # 40 divide o snapping 120 e acerta todos os tempos do contrato


# ================================================================ pintura
def pal(*hs):
    """rampa do escuro ao claro."""
    return [hexc(h) for h in hs]


# manchas desenhadas à mão em coordenadas 0..1: (salto de tom, x0, y0, x1, y1)
BLOTS = (
    ((1, .06, .10, .46, .34), (-1, .56, .58, .96, .80), (-1, .12, .72, .34, .92)),
    ((-1, .52, .08, .92, .28), (1, .10, .46, .38, .70), (-1, .62, .66, .80, .96)),
    ((-1, .04, .38, .30, .62), (1, .48, .14, .86, .36), (1, .62, .36, .76, .52), (-1, .36, .80, .74, .98)),
    ((1, .60, .50, .94, .66), (-1, .18, .04, .44, .22), (-1, .08, .60, .26, .78)),
    ((-1, .34, .42, .66, .56), (1, .04, .04, .30, .18), (-1, .72, .10, .96, .44)),
)


def tone_at(x, y, k):
    t = 0
    for dt, x0, y0, x1, y1 in BLOTS[k % len(BLOTS)]:
        if x0 <= x < x1 and y0 <= y < y1:
            t += dt
    return t


def flat(ramp, var=0, base=1, seam=True, blots=True):
    """material chapado: base, manchas fixas, luz por face e emenda de 1 px."""
    def p(f, u, v, W, H):
        i = base + (tone_at((u + .5) / W, (v + .5) / H, var + FACES.index(f)) if blots and W > 2 and H > 2 else 0)
        i += 1 if f == "up" else -1 if f == "down" else 0
        i = max(0, min(len(ramp) - 1, i))
        if seam and W > 2 and H > 2:
            if v == H - 1 or (u == W - 1 and f != "up"):
                i = max(0, i - 1)
            elif v == 0:
                i = min(len(ramp) - 1, i + 1)
        return ramp[i]
    return p


def per(default, **faces):
    return lambda f, u, v, W, H: faces.get(f, default)(f, u, v, W, H)


def seg_dist(px, py, a, b):
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    k = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(px - ax - k * dx, py - ay - k * dy)


def lines(base, segs, col, faces=("north",), glow=(), gcol=None):
    """traços de 1 px (veias, rachaduras) por cima de `base`; `glow` = índices de traço que brilham."""
    def p(f, u, v, W, H):
        if f in faces:
            for n, (a, b) in enumerate(segs):
                if seg_dist(u + .5, v + .5, (a[0] * W, a[1] * H), (b[0] * W, b[1] * H)) < .55:
                    return (gcol or col, True) if n in glow else col
        return base(f, u, v, W, H)
    return p


HEMS = ((.0, .34, .12, .55, .22, .05, .42, .18), (.28, .04, .46, .16, .0, .52, .10, .36),
        (.14, .50, .08, .30, .44, .02, .24, .60), (.40, .12, .0, .24, .56, .30, .06, .18))


def ragged(base, var=0, depth=.45, col_w=2):
    """barra rasgada em dentes de alturas desiguais (recorte)."""
    teeth = HEMS[var % len(HEMS)]

    def p(f, u, v, W, H):
        if f == "down":
            return None
        if f != "up":
            k = (u // col_w) % len(teeth)
            cut = int(round(H * depth * teeth[k] / .6))
            if v >= H - cut:
                return None
            if cut and v == H - cut - 1:
                c = base(f, u, v, W, H)
                return tuple(int(x * .72) for x in c) if len(c) == 3 else c
        return base(f, u, v, W, H)
    return p


# ---------------------------------------------------------------- abutre
FEATHER = pal("0e0e12", "18191d", "24262b", "36383f")
FEATHER_W = pal("121013", "1f1b1e", "2d282a", "41393a")  # penas gastas, um pouco quentes
SKIN = pal("2c2222", "463534", "5e4a45", "7b625a")
BONE = pal("6b6151", "998d74", "c3b797", "ded4b6")
BEAK = pal("4a3f33", "71644f", "9d8e70", "c3b797")
PANTS = pal("2b2c1f", "43432f", "5a583a", "747049")
ROPE = pal("3d3222", "5f4f34", "83704a", "a8936a")
PAPO = pal("0b0507", "180a0d", "291015", "441b22")
VEIN, VEIN_HI = hexc("641519"), hexc("a82628")
CLAW = pal("2e2822", "544a3c", "8a7d63", "b9ac8c")
DARK = pal("070505", "100b0b", "181111")


def feather(var=0, ramp=FEATHER, tip=True):
    """uma pena: haste clara fora do centro, borda clara de um lado, ponta chanfrada."""
    shaft = (.55, .38, .62, .45)[var % 4]
    bite = ((.30, .62), (.55, .28), (.18, .80), (.70, .45))[var % 4]

    def p(f, u, v, W, H):
        if f == "up":
            return ramp[2]
        if f == "down":
            return None
        x, y = (u + .5) / W, (v + .5) / H
        side = f in ("east", "west")
        if tip and H > 4:
            # ponta: dois degraus desiguais
            left = int(W * .5) if W > 2 else 0
            if v >= H - 2 and (u < left if var % 2 else u >= W - left):
                return None
            if v >= H - 3 and W > 3 and (u == 0 if var % 2 else u == W - 1):
                return None
        if side:
            return ramp[0]
        i = 1
        if W > 2 and u == int(W * shaft):
            i = 2
        if (u == 0) != bool(var % 2) and W > 2 and u in (0, W - 1):
            i = 0
        if W > 2 and u == (W - 1 if var % 2 == 0 else 0):
            i = 0
        if abs(y - bite[0]) < .5 / H and x < .5:
            i = 0
        if abs(y - bite[1]) < .5 / H and x > .5:
            i = 0
        if y > .82 and i:
            i = 2 if var % 3 else 3
        if y < .14:
            i = max(0, i - 1)
        return ramp[i]
    return p


def mantle_panel(var):
    """fundo do manto: penas pintadas em comprimentos desiguais e barra em pontas."""
    cols = ((2, .55, .20), (3, .82, .46), (2, .34, .70), (3, .66, .28), (2, .92, .52), (2, .45, .14), (3, .74, .60))
    hems = (.00, .26, .09, .34, .15, .04, .30, .20, .11)

    def p(f, u, v, W, H):
        if f in ("up",):
            return FEATHER[2]
        if f == "down":
            return None
        if f in ("east", "west"):
            return FEATHER[0]
        x, acc, n = u, 0, var
        while True:
            w, a, b = cols[n % len(cols)]
            if x < acc + w:
                break
            acc += w
            n += 1
        cut = int(H * hems[(n + var) % len(hems)])
        if v >= H - cut or (v >= H - cut - 2 and x - acc == (0 if n % 2 else w - 1)):
            return None
        i = 1
        if x == acc:
            i = 0
        for k in (a, b):
            r = int(H * k) + (x - acc)  # ponta de cada pena: sombra diagonal e brilho acima
            if v == r:
                i = 0
            elif v == r - 1 and x != acc:
                i = 2
        return FEATHER[i]
    return p


def plume(var):
    """camada de penas vista de perfil: penas de larguras desiguais, ponta própria e barra em dentes fundos."""
    widths = ((3, 2, 3, 2), (2, 3, 2, 3), (3, 3, 2, 2), (2, 2, 3, 3))[var % 4]
    drops = (.02, .34, .12, .46, .20, .06, .40)
    knees = (.52, .30, .68, .40, .60)

    def p(f, u, v, W, H):
        if f in ("up", "down"):
            return FEATHER[1] if f == "up" else None
        if f in ("north", "south"):
            return FEATHER[0] if v < H * .55 else None
        x = u if f == "east" else W - 1 - u
        acc, n = 0, 0
        while x >= acc + widths[n % 4]:
            acc += widths[n % 4]
            n += 1
        w, at = widths[n % 4], x - acc
        cut = int(H * drops[(n * 2 + var) % len(drops)])
        point = 0 if (n + var) % 2 else w - 1
        cut += 0 if at == point else 2 + (abs(at - point) > 1)
        if v >= H - cut:
            return None
        i = 0 if at == 0 else 2 if n % 2 else 1
        r = int(H * knees[(n + var) % len(knees)]) + at
        if v == r:
            i = 0
        elif v == r - 1 and at:
            i = 2
        if v >= H - cut - 2 and at == point:
            i = 3
        return FEATHER[i]
    return p


def ribcage(f, u, v, W, H):
    base = flat(SKIN, 1)(f, u, v, W, H)
    if f in ("north", "east", "west") and H > 4:
        x = abs(u + .5 - W / 2) if f == "north" else u
        r = (v + int(x * .34)) % 3
        if f == "north" and x < 1:
            return SKIN[0] if v % 3 == 2 else SKIN[2]
        if r == 1 and v < H - 1 and (f != "north" or x < W * .44):
            return SKIN[3]
        if r == 2:
            return SKIN[0]
    return base


def eye(f, u, v, W, H):
    if u >= W // 2 - 1 and u <= W // 2 and v <= H // 2:
        return (hexc("ff2a16"), True)
    return (hexc("b80008") if v < H - 1 else hexc("6e0006"), True)


PAPO_MAPS = (
    ("..v.......", "..vv......", "...v....v.", ".......vv.", ".......v..", "v.........", "vv.....V..", "...v......"),
    (".......v..", ".hh...vv..", ".h....v...", "..........", "..v.......", "..vv....v.", "...V....vv", "........s."),
    ("......v...", ".......v..", ".v.....vv.", ".vv.......", "..V.......", "......v...", ".....vv...", ".........."),
)


def papo_mat(var):
    """couro escuro inchado: claro em cima, escuro embaixo, ramos curtos de veia sem formar desenho."""
    rows = PAPO_MAPS[var % len(PAPO_MAPS)]

    def p(f, u, v, W, H):
        if f == "up":
            return PAPO[3] if (u + 2 * var) % 5 else PAPO[2]
        y = (v + .5) / H
        r = math.hypot((u + .5) / W - .38, y - .30)
        base = PAPO[3] if r < .24 else PAPO[2] if r < .50 else PAPO[1] if r < .74 else PAPO[0]
        c = rows[min(len(rows) - 1, int(y * len(rows)))][min(9, int((u + .5) / W * 10))]
        if c == "v":
            return VEIN
        if c == "V":
            return (VEIN_HI, True)
        if c == "h":
            return PAPO[3]
        if c == "s":
            return PAPO[0]
        return base
    return p


def rope(f, u, v, W, H):
    k = (u + v) % 3
    i = 2 if k == 0 else 1 if k == 1 else 0
    return ROPE[min(3, i + (1 if f == "up" else 0))]


def cloth(var, depth=0.0):
    """calça puída: dobras verticais e remendos."""
    base = flat(PANTS, var)

    def p(f, u, v, W, H):
        c = base(f, u, v, W, H)
        if f in ("north", "south", "east", "west") and W > 3:
            if u == (W * (2 + var % 3)) // 7:
                return PANTS[0]
            if u == (W * (2 + var % 3)) // 7 + 1:
                return PANTS[2]
        return c
    return ragged(p, var, depth) if depth else p


def shin_skin(var):
    def p(f, u, v, W, H):
        if f not in ("up", "down") and v % 4 == (3 if var % 2 else 1):
            return SKIN[0]
        return flat(SKIN, var)(f, u, v, W, H)
    return p


# ---------------------------------------------------------------- catapulta
# cobre oxidado dos irmãos Ocos (6b946c / 4c654d), puxado para o verde-azulado do alvo
CU = pal("182e24", "2c5241", "3f7058", "5c9274")
CU_L = pal("21402f", "3f7058", "579070", "78ab8a")
CU_D = pal("101f18", "1d382c", "2b4d3b", "3f6a52")
RUST = pal("3a2116", "5e3a26", "8d6345", "b0805a")
WOOD = pal("1c140d", "37271a", "533a26", "6f5035")
COPPER = pal("4e2e1e", "7d4c32", "a96b47", "cd9066")
MOSS = pal("33421d", "4a5e26", "60762f", "768c3a")
COAL = pal("08060a", "120e12", "1e171b", "30242a")
EMBER = pal("9c3a14", "e0621e", "ff9a3c", "ffd36a")
VOID = hexc("0b0807")

RUSTS = (((.05, .62, .30, .86), (.62, .08, .84, .22)), ((.60, .55, .95, .74), (.66, .74, .80, .92)),
         ((.08, .12, .24, .40), (.40, .78, .70, .96)), ((.70, .30, .88, .60), (.10, .80, .34, .94)),
         ((.34, .44, .52, .62), (.02, .02, .22, .14)))
DRIPS = ((.30, .12, .18, .52, .22, .08, .40, .16), (.14, .46, .10, .24, .06, .34, .18, .58),
         (.08, .20, .62, .14, .28, .48, .12, .22), (.50, .16, .24, .08, .38, .12, .30, .10))


def cu(var, ramp=CU, moss=0.0, rust=True, rivets=False, base=1):
    """placa de cobre: chapada, bisel de 1 px, mancha de ferrugem desenhada e musgo escorrendo."""
    body = flat(ramp, var, base)

    def p(f, u, v, W, H):
        c = body(f, u, v, W, H)
        x, y = (u + .5) / W, (v + .5) / H
        if rust and W > 4 and H > 4:
            for n, (x0, y0, x1, y1) in enumerate(RUSTS[(var + FACES.index(f)) % len(RUSTS)]):
                if x0 <= x < x1 and y0 <= y < y1:
                    c = RUST[2 if n == 0 and y < y0 + .1 else 1]
        if rivets and W > 7 and H > 7 and u in (1, W - 3) and v in (1, H - 3):
            c = COPPER[3]
        if moss:
            if f == "up":
                if (x + var * .17) % 1 < moss and (y * 2 + var * .31) % 1 < .8:
                    c = MOSS[3 if (u // 3 + v // 2) % 3 == 0 else 2]
            elif f != "down":
                n = DRIPS[(var + FACES.index(f)) % len(DRIPS)]
                depth = int(round(H * moss * n[(u // 2) % len(n)]))
                if moss > .5:
                    depth += 1
                if v < depth:
                    c = MOSS[3 if v == 0 else 2 if v < depth * .6 else 1]
                elif v == depth and depth:
                    c = ramp[0]
        return c
    return p


def wood(var, mossy=False):
    """madeira: veios longos ao comprimento da peça."""
    def p(f, u, v, W, H):
        long_u = W >= H
        a, b, A, B = (u, v, W, H) if long_u else (v, u, H, W)
        i = 2 if f == "up" else 0 if f == "down" else 1
        if B > 2 and b == 0:
            i += 1
        if B > 2 and b == B - 1:
            i -= 1
        if b == B // 2 and (a + var * 3) % 11 < 6:
            i -= 1
        if (a, b) == ((var * 5 + 3) % max(1, A), B // 3):
            i = 0
        c = WOOD[max(0, min(3, i))]
        if mossy and f in ("up", "north", "east", "west") and (a + var * 4) % 13 < 4 and b < max(1, B // 2):
            c = MOSS[2 if b == 0 else 1]
        return c
    return p


def vine(var):
    """cipós: fios de 1-2 px com folhas, comprimentos desiguais (recorte)."""
    lens = ((.95, .0, .55, .0, .75, .40, .0, .85), (.45, .80, .0, 1.0, .0, .60, .30, .0),
            (.0, .70, .35, .0, .90, .0, .50, .65), (.80, .0, .0, .45, .60, .95, .0, .30))[var % 4]

    def p(f, u, v, W, H):
        if f not in ("north", "south"):
            return None
        k = u if f == "north" else W - 1 - u
        n = H * lens[k % len(lens)]
        if v == 0:
            return MOSS[2]
        if v >= n:
            return None
        if v >= n - 2:
            return MOSS[3]
        return MOSS[0 if (v + k) % 5 == 0 else 1 if k % 2 else 2]
    return p


def visor_face(f, u, v, W, H):
    """placa do rosto: fenda em T preta com duas brasas fracas, como os olhos dos irmãos."""
    x, y = (u + .5) / W, (v + .5) / H
    bar = .26 <= y < .48 and .10 < x < .90
    stem = .40 < x < .60 and .26 <= y < .88
    if bar or stem:
        if bar and .34 <= y < .42 and (.18 < x < .28 or .72 < x < .82):
            return (EMBER[1], True)
        return VOID
    if (.20 <= y < .26 and .08 < x < .92) or (.48 <= y < .55 and (.10 < x < .40 or .60 < x < .90)):
        return CU[1]
    return flat(CU_L, 2, 2)(f, u, v, W, H)


def furnace(f, u, v, W, H):
    """fundo do peito: brasa em faixas irregulares."""
    if f != "north":
        return VOID
    hs = (.30, .55, .42, .72, .60, .80, .50, .66, .38, .48, .26)
    k = hs[u % len(hs)]
    y = 1 - (v + .5) / H
    if y < k * .42:
        return (EMBER[3], True)
    if y < k * .72:
        return (EMBER[2], True)
    if y < k:
        return (EMBER[1], True)
    if y < k + .12:
        return (EMBER[0], True)
    return VOID


def rim(mat, inner, glow=False):
    """moldura do buraco: face de dentro escura com reflexo de brasa."""
    def p(f, u, v, W, H):
        if f == inner:
            if glow and u % 3 != 0:
                return (EMBER[0], True)
            return COAL[1]
        c = mat(f, u, v, W, H)
        if f == "north":
            edge = {"down": v == H - 1, "up": v == 0, "west": u == W - 1, "east": u == 0}[inner]
            if edge:
                return RUST[0]
        return c
    return p


def coal(var):
    segs = ((((.1, .2), (.4, .5)), ((.4, .5), (.3, .9)), ((.4, .5), (.8, .4))),
            (((.6, .1), (.5, .5)), ((.5, .5), (.9, .8)), ((.1, .7), (.5, .5))),
            (((.2, .8), (.6, .6)), ((.6, .6), (.9, .2)), ((.6, .6), (.7, .95))))[var % 3]
    return lines(flat(COAL, var), segs, EMBER[1], faces=FACES, glow=(0, 1, 2), gcol=EMBER[1])


def flame(var):
    """labareda: três línguas em degraus (recorte, tudo brilha)."""
    tongues = ((.45, .80, .55, 1.0, .70, .35, .60, .25), (.30, .55, 1.0, .75, .40, .85, .50, .20))[var % 2]

    def p(f, u, v, W, H):
        if f not in ("north", "south", "east", "west"):
            return None
        k = tongues[u % len(tongues)]
        y = 1 - (v + .5) / H
        if y > k:
            return None
        i = 3 if y < .22 and 1 < u < W - 2 else 2 if y < k * .55 else 1 if y < k - .12 else 0
        return (EMBER[i], True)
    return p


# ================================================================ modelo
def new(stem):
    m = Model(stem)
    m.clips = {}
    return m


def bx(m, bone, name, x0, x1, y0, y1, z0, z1, paint, rot=None, pivot=None):
    m.box(bone, name, (min(x0, x1), min(y0, y1), min(z0, z1)), (max(x0, x1), max(y0, y1), max(z0, z1)), paint,
          rot, pivot)


SIDES = (("right", 1), ("left", -1))


def add(a, b):
    return [p + q for p, q in zip(a, b)]


# ---------------------------------------------------------------- cinemática
def wpos(m, bone, local_pivot=None):
    """posição no mundo, em repouso, de um ponto do osso."""
    return m.point({}, bone, local_pivot or m.bones[bone]["pivot"])


def ik(m, pose, upper, lower, end, target, pole, prev):
    """2 ossos: `end` é o ponto final em repouso (no espaço do osso de baixo)."""
    up, lo = m.bones[upper], m.bones[lower]
    off = pose.get(upper, {}).get("p", (0, 0, 0))
    S = m.point(pose, up["parent"], [a + b for a, b in zip(up["pivot"], off)])
    L1, L2 = math.dist(up["pivot"], lo["pivot"]), math.dist(lo["pivot"], end)
    v = [t - s for t, s in zip(target, S)]
    n = unit(v)
    dist = math.sqrt(sum(a * a for a in v))
    dist = max(abs(L1 - L2) + .05, min(L1 + L2 - .02, dist))
    a = (L1 * L1 - L2 * L2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(0, L1 * L1 - a * a))
    k = sum(p * q for p, q in zip(pole, n))
    side = unit([q - k * r for q, r in zip(pole, n)])
    E = [S[i] + n[i] * a + side[i] * h for i in range(3)]
    T = [S[i] + n[i] * dist for i in range(3)]
    for name, direction in ((upper, [E[i] - S[i] for i in range(3)]), (lower, [T[i] - E[i] for i in range(3)])):
        before = [x + y for x, y in zip(prev.get(name, {}).get("r", (0, 0, 0)), m.bones[name]["rest"])]
        m.aim(pose, name, direction, before)


def level(m, pose, bone, pitch, prev, yaw=0.0):
    """deixa o osso com orientação `pitch` no mundo (pé plano, mão no chão)."""
    b = m.bones[bone]
    M, _ = m.world(pose)[b["parent"]]
    before = [x + y for x, y in zip(prev.get(bone, {}).get("r", (0, 0, 0)), b["rest"])]
    e = to_euler(mmul(mt(M), euler((pitch, yaw, 0))), before)
    pose.setdefault(bone, {})["r"] = [x - y for x, y in zip(e, b["rest"])]


def min_y(m, pose, pick=lambda c: True):
    w = m.world(pose)
    best = 1e9
    for c in m.cubes:
        if not pick(c):
            continue
        M, t = w[c["bone"]]
        sc, piv = pose.get(c["bone"], {}).get("s", (1, 1, 1)), m.bones[c["bone"]]["pivot"]
        for q in m.corners(c):
            p = [piv[k] + (q[k] - piv[k]) * sc[k] for k in range(3)]
            best = min(best, sum(M[1][k] * p[k] for k in range(3)) + t[1])
    return best


# ---------------------------------------------------------------- clipes
def ease(k, kind):
    if kind == "in":
        return k * k * k
    if kind == "out":
        return 1 - (1 - k) ** 3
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
            k = ease(max(0, min(1, (t - t0) / (t1 - t0))), kind)
            return {n: lerp(a[n], b[n], k) for n in a}
    return dict(keys[-1][1])


def K(base, t, kind="", **kw):
    bad = set(kw) - set(base)
    assert not bad, bad
    return (t, {**base, **kw}, kind)


def unwrap(a, ref):
    return [x + 360 * round((y - x) / 360) for x, y in zip(a, ref)]


def bake(m, fn, name, length, loop, keys, prev_pose, lag=()):
    """lag: ((param_destino, param_origem, atraso_s, ganho), ...) movimento secundário."""
    n = round(length * FPS)
    times = [round(length * i / n, 4) for i in range(n + 1)]
    poses, prev = [], prev_pose or {}
    for t in times:
        p = sample(keys, t)
        for dst, src, delay, gain in lag:
            past = sample(keys, (t - delay) % length if loop == "loop" else max(0, t - delay))
            fade = 1 if loop == "loop" else max(0, min(1, t / .08, (length - t) / .12))
            p[dst] = p[dst] + max(-25, min(25, (past[src] - p[src]) * gain)) * fade
        pose = fn(p, prev)
        for b, v in pose.items():
            if "r" in v and b in prev and "r" in prev[b]:
                v["r"] = unwrap(v["r"], prev[b]["r"])
        poses.append(pose)
        prev = pose
    m.clips[name] = (length, loop, times, poses)
    return poses


# ---------------------------------------------------------------- gravação
def write(m, order, metals=()):
    stem = m.stem
    uid = lambda *a: str(uuid.uuid5(uuid.NAMESPACE_URL, "/".join((stem,) + a)))
    for ppu in (2, 1.75, 1.5, 1.25):
        d.PPU = ppu
        try:
            rects, used = d.pack(m)
            break
        except AssertionError:
            continue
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
                    iron = metal and col not in MOSS and not lit
                    mer.putpixel((x + u, y + v), (110 if iron else 0, 255 if lit else 0, 130 if iron else 225, 255))
            faces[f] = {"uv": [x, y, x + w, y + h], "texture": 0}
        e = {"uuid": uid("cube", c["name"]), "name": c["name"], "type": "cube", "color": 0, "from": c["frm"],
             "to": c["to"], "origin": c["pivot"] or m.bones[c["bone"]]["pivot"], "box_uv": False, "faces": faces}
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
    for name in order:
        length, loop, times, poses = m.clips[name]
        animators = {}
        for bone in m.bones:
            kfs = []
            for ch, long, zero in (("r", "rotation", 0), ("p", "position", 0), ("s", "scale", 1)):
                vals = [[round(v, 2) + 0.0 for v in ps.get(bone, {}).get(ch, (zero,) * 3)] for ps in poses]
                if all(v == [zero] * 3 for v in vals):
                    continue
                for k, (t, v) in enumerate(zip(times, vals)):
                    kfs.append({"uuid": uid("kf", name, bone, ch, str(k)), "channel": long, "time": t,
                                "color": -1, "interpolation": "linear",
                                "data_points": [dict(zip("xyz", (str(a) for a in v)))]})
            if kfs:
                animators[uid("bone", bone)] = {"name": bone, "type": "bone", "keyframes": kfs}
        anims.append({"uuid": uid("anim", name), "name": name, "loop": loop, "length": length, "snapping": 120,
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
           "model_identifier": f"geometry.fendas.{stem}", "visible_box": [6, 5, 2],
           "resolution": {"width": SIZE, "height": SIZE}, "elements": elements, "groups": groups,
           "outliner": [node("root")], "textures": textures, "animations": anims}
    (HERE / f"{stem}.bbmodel").write_text(json.dumps(doc, separators=(",", ":")))
    (HERE / f"{stem}.json").write_text(json.dumps({
        "entity": stem, "generator": "art_enemies", "geometry_identifier": f"geometry.fendas.{stem}",
        "animations": list(order),
        "textures": {"color": stem, "glow": f"{stem}_glow", "mer": f"{stem}_mer"}}, indent=2) + "\n")
    top = max(p[1] for c in m.cubes for p in m.corners(c))
    w = m.world({})
    tops = max(sum(w[c["bone"]][0][1][k] * p[k] for k in range(3)) + w[c["bone"]][1][1]
               for c in m.cubes if c["bone"] not in ("ember", "flame") for p in m.corners(c))
    print(f"{stem}: cubos {len(elements)}, ppu {ppu}, atlas usado {used}/256, altura sem brasa {tops:.1f}, "
          f"base {min_y(m, {}):.2f}, topo bruto {top:.1f}")


def resize(m, bones, pivot, k, move=(0, 0, 0)):
    """escala em torno de `pivot` e desloca cubos e pivôs de `bones`."""
    f = lambda q: [round(pivot[i] + (q[i] - pivot[i]) * k + move[i], 3) for i in range(3)]
    for c in m.cubes:
        if c["bone"] in bones:
            c["frm"], c["to"] = f(c["frm"]), f(c["to"])
            if c["pivot"]:
                c["pivot"] = f(c["pivot"])
    for b in bones:
        m.bones[b]["pivot"] = f(m.bones[b]["pivot"])


# ================================================================ geometria comum: pernas
def leg_bones(m, hip, knee, ankle):
    for side, s in SIDES:
        h, k, a = ([p[0] * s, p[1], p[2]] for p in (hip, knee, ankle))
        m.bone(side + "Leg", "root", h, tip=k)
        m.bone(side + "Shin", side + "Leg", k, tip=a)
        m.bone(side + "Foot", side + "Shin", a)


def legs_pose(m, pose, p, prev, ankle, pole_x=.12):
    for side, s, key in (("right", 1, "footR"), ("left", -1, "footL")):
        dx, dy, dz, pitch = p[key]
        target = [(ankle[0] + dx) * s, ankle[1] + dy, ankle[2] + dz]
        ik(m, pose, side + "Leg", side + "Shin", [ankle[0] * s, ankle[1], ankle[2]], target,
           (pole_x * s, 0, -1), prev)
        level(m, pose, side + "Foot", pitch, prev)


def walk_foot(u, duty, stride, lift, toe):
    """u em 0..1: apoio anda para trás em velocidade constante; balanço levanta e volta."""
    u %= 1
    if u < duty:
        return (0, 0, -stride / 2 + stride * u / duty, 0)
    q = (u - duty) / (1 - duty)
    s = math.sin(math.pi * q)
    return (0, lift * s, stride / 2 - stride * ease(q, "io"), -toe * s)


# ================================================================ 1. ABUTRE SEM-VOLTA
AB_ANKLE = (3.4, 2.0, 1.1)
NAPE_A, NAPE_B = (0, 28.0, .9), (0, 32.4, -4.8)
GULLET_A, GULLET_B = (0, 26.6, -1.4), (0, 31.6, -6.2)


def abutre():
    m = new("sem_volta_abutre")
    m.bone("root", None, (0, 0, 0))
    leg_bones(m, (2.3, 17.0, 1.8), (3.1, 10.2, -2.6), AB_ANKLE)
    m.bone("body", "root", (0, 17, 1.8))
    m.bone("chest", "body", (0, 19.5, 1.8), rest=(-24, 0, 0))
    m.bone("neck", "chest", (0, 29.6, .6), rest=(10, 0, 0))
    m.bone("head", "neck", (0, 31.4, -2.6), rest=(14, 0, 0))
    m.bone("jaw", "head", (0, 30.6, -4.8))
    m.bone("papo", "chest", (0, 27.6, .2))
    # nuca e gorja: nascem dentro do peito e esticam até a cabeça em todo quadro (ver abutre_clips)
    m.bone("nape", "chest", NAPE_A)
    m.bone("gullet", "chest", GULLET_A)
    m.bone("mantle", "chest", (0, 28.8, 3.6), rest=(15, 0, 0))
    m.bone("mantleLow", "mantle", (0, 20.5, 5.6), rest=(-9, 0, 0))
    for side, s in SIDES:
        m.bone(side + "Arm", "chest", (4.7 * s, 27.6, 1.0), rest=(24, 0, 0))
        m.bone(side + "Forearm", side + "Arm", (6.0 * s, 20.4, 1.8))
        m.bone(side + "Hand", side + "Forearm", (6.3 * s, 13.4, -.4))
        m.bone(side + "Wing", side + "Arm", (5.2 * s, 26.6, 2.2))
        m.bone(side + "Tip", side + "Forearm", (6.2 * s, 20.0, 2.8))

    # ---- quadril, calça e corda
    bx(m, "body", "quadril", -3.3, 3.3, 14.8, 19.0, -.4, 3.8, cloth(1))
    bx(m, "body", "corda", -3.6, 3.6, 17.9, 19.1, -.8, 4.2, rope)
    bx(m, "body", "no", -.3, 1.7, 17.4, 19.5, -1.5, -.7, rope)
    bx(m, "body", "ponta_a", .1, .9, 13.6, 17.8, -1.35, -.85, rope, [0, 0, -5], [.5, 17.8, -1.1])
    bx(m, "body", "tanga", -2.5, 1.7, 11.6, 15.2, -.55, .2, cloth(2, .6))
    bx(m, "body", "tanga_t", -2.9, 2.9, 11.2, 15.2, 3.4, 4.1, cloth(0, .55))
    # ---- ventre magro, costelas, ombros
    bx(m, "chest", "ventre", -2.0, 2.0, 19.2, 23.4, .2, 3.0, per(flat(SKIN, 2), north=lines(
        flat(SKIN, 2), (((.5, .0), (.5, .7)), ((.12, .35), (.38, .42)), ((.62, .42), (.88, .35))), SKIN[0])))
    bx(m, "chest", "costelas", -3.3, 3.3, 23.0, 27.0, -.6, 3.8, ribcage)
    bx(m, "chest", "peito", -3.9, 3.9, 26.6, 29.0, -.8, 4.0, per(flat(SKIN, 0), north=ribcage))
    for side, s in SIDES:
        bx(m, "chest", f"trapezio_{side}", 2.6 * s, 5.2 * s, 27.6, 30.0, .2, 3.8, flat(SKIN, 3),
           [0, 0, -18 * s], [2.6 * s, 29.0, 2])
    bx(m, "chest", "corcova", -3.2, 3.2, 27.4, 31.0, 2.2, 5.0, mantle_panel(3))

    # ---- pescoço e crânio
    bx(m, "head", "cranio", -2.2, 2.2, 30.6, 34.2, -5.0, -1.2, flat(BONE, 0, 2))
    bx(m, "head", "cocuruto", -1.7, 1.7, 34.1, 35.0, -4.6, -1.6, flat(BONE, 2, 2))
    bx(m, "head", "nuca_osso", -1.8, 1.8, 31.0, 33.6, -1.4, -.5, per(flat(BONE, 3, 1), south=lines(
        flat(BONE, 3, 1), (((.5, .1), (.45, .55)), ((.45, .55), (.62, .9))), BONE[0], faces=("south",))))
    bx(m, "head", "testa", -2.4, 2.4, 33.1, 34.4, -5.7, -4.4, lines(
        flat(BONE, 1, 2), (((.62, .0), (.55, .5)), ((.55, .5), (.64, 1.0))), BONE[0]))
    bx(m, "head", "ponte_alta", -.7, .7, 31.0, 33.4, -5.6, -4.8, flat(BONE, 4, 2))
    for side, s in SIDES:
        bx(m, "head", f"orbita_{side}", .65 * s, 2.3 * s, 31.2, 33.2, -5.25, -4.6, flat(DARK, 0, 1, False))
        bx(m, "head", f"olho_{side}", .95 * s, 2.15 * s, 31.6, 32.8, -5.5, -5.0, eye)
        bx(m, "head", f"olho_lado_{side}", 2.05 * s, 2.35 * s, 31.6, 32.8, -5.2, -4.2, eye)
        bx(m, "head", f"arco_{side}", 2.0 * s, 2.7 * s, 30.8, 33.4, -5.5, -3.6, flat(BONE, 2, 1))
        bx(m, "head", f"zigoma_{side}", 1.3 * s, 2.5 * s, 30.2, 31.2, -5.6, -3.2, flat(BONE, 0, 1))
    # bico longo que desce: três gomos e gancho
    bx(m, "head", "bico_base", -1.25, 1.25, 30.4, 32.0, -7.0, -4.8, per(flat(BONE, 1, 2), east=lines(
        flat(BONE, 1, 2), (((.25, .3), (.6, .35)),), DARK[0], faces=("east",)), west=lines(
        flat(BONE, 1, 2), (((.4, .35), (.75, .3)),), DARK[0], faces=("west",))))
    m.seg("head", "bico_meio", (0, 31.3, -6.8), (0, 29.7, -9.6), 1.75, 1.55, flat(BONE, 3, 2), .5)
    m.seg("head", "bico_ponta", (0, 29.9, -9.4), (0, 27.8, -11.3), 1.35, 1.2, flat(BEAK, 2, 2), .4)
    m.seg("head", "bico_gancho", (0, 28.0, -11.3), (0, 26.4, -10.8), 1.05, .95, flat(BEAK, 0, 1), .3)
    m.seg("jaw", "mandibula", (0, 30.4, -5.0), (0, 29.0, -8.4), 1.3, .8, flat(BEAK, 1, 1), .4)
    m.seg("jaw", "mandibula_ponta", (0, 29.1, -8.3), (0, 27.9, -9.6), .85, .7, flat(BEAK, 4, 0), .2)
    bx(m, "jaw", "goela", -.9, .9, 29.6, 30.5, -5.2, -3.0, flat(PAPO, 2, 2))

    # ---- papo: bolsa redonda que sai de dentro do peito (fundo sempre enterrado, em qualquer escala)
    bx(m, "papo", "papo", -3.2, 3.2, 23.2, 27.3, -5.6, .4, papo_mat(0))
    bx(m, "papo", "papo_frente", -2.2, 2.2, 23.3, 27.0, -6.5, -5.5, papo_mat(1))
    bx(m, "papo", "papo_bojo", -1.2, 1.2, 23.9, 26.2, -7.1, -6.4, papo_mat(2))
    bx(m, "papo", "papo_baixo", -2.3, 2.3, 22.0, 23.3, -5.3, .3, papo_mat(2))
    bx(m, "papo", "papo_fundo", -1.3, 1.3, 21.2, 22.1, -4.7, -.2, papo_mat(1))
    bx(m, "papo", "papo_alto", -2.3, 2.3, 27.2, 28.6, -4.8, .3, papo_mat(0))

    resize(m, ("head", "jaw"), m.bones["head"]["pivot"], 1.12, (0, .5, -2.6))
    for bone, start, anchor, name, hw, hd, paint in (
            ("nape", NAPE_A, NAPE_B, "pescoco", 1.0, 1.1, shin_skin(0)),
            ("gullet", GULLET_A, GULLET_B, "gorja", 1.8, 1.3, papo_mat(1))):
        M, t = m.world({})["chest"]
        way = [q - o for q, o in zip(mv(mt(M), [e - f for e, f in zip(m.point({}, "head", anchor), t)]), start)]
        length = math.hypot(*way)
        x, y, z = start
        m.bones[bone]["tip"] = [x, y + length, z]
        m.bones[bone]["rest"] = [round(math.degrees(math.atan2(way[2], way[1])), 3), 0, 0]
        bx(m, bone, name, -hw, hw, y - .8, y + length + .2, z - hd, z + hd, paint)

    # ---- braços, garras e penas dos braços
    for side, s in SIDES:
        a, f, h = (side + n for n in ("Arm", "Forearm", "Hand"))
        sh, el, wr = (m.bones[n]["pivot"] for n in (a, f, h))
        bx(m, a, f"ombro_{side}", 3.6 * s, 5.9 * s, 26.0, 28.8, -.3, 2.4, flat(SKIN, 1))
        m.seg(a, f"braco_{side}", sh, el, 1.7, 1.8, shin_skin(0), .4)
        m.seg(f, f"antebraco_{side}", el, wr, 1.45, 1.55, shin_skin(1), .4)
        bx(m, h, f"palma_{side}", wr[0] - 1.3, wr[0] + 1.3, wr[1] - 2.2, wr[1], wr[2] - 1.0, wr[2] + .7,
           flat(SKIN, 3))
        for i, (dx, ln) in enumerate(((-.9, 3.0), (.1, 3.6), (1.0, 2.6))):
            p0 = (wr[0] + dx * s, wr[1] - 1.8, wr[2] - .4)
            p1 = (wr[0] + dx * s * 1.45, wr[1] - 1.8 - ln, wr[2] - 1.5)
            m.seg(h, f"dedo_{side}{i}", p0, p1, .75, .85, flat(SKIN, i, 2), .25)
            m.seg(h, f"unha_{side}{i}", p1, (p1[0], p1[1] - 1.1, p1[2] + .5), .5, .6, flat(CLAW, i, 1), .1)
        # penas do braço: (x, topo, z, largura, comprimento, abertura, deita, variante)
        for i, (x, y, z, w, ln, rz, rx, var) in enumerate((
                (5.2, 28.2, 1.9, 2.6, 8.6, 9, -6, 0), (6.6, 26.4, 2.6, 2.2, 10.4, 15, -12, 1),
                (4.8, 26.8, 3.1, 2.4, 11.6, 3, -10, 2))):
            bx(m, side + "Wing", f"asa_{side}{i}", (x - w * .65) * s, (x + w * .65) * s, y - ln, y, z - .3, z + .3,
               feather(var + (s < 0)), [rx, 0, rz * s], [x * s, y, z])
        for i, (x, y, z, w, ln, rz, rx, var) in enumerate((
                (6.9, 21.8, 2.3, 2.2, 9.8, 6, -4, 2), (7.7, 19.8, 1.9, 1.6, 8.0, 16, 2, 1),
                (6.2, 19.0, 2.9, 2.0, 11.2, -2, -8, 3))):
            bx(m, side + "Tip", f"rem_{side}{i}", (x - w * .68) * s, (x + w * .68) * s, y - ln, y, z - .25, z + .25,
               feather(var + (s > 0), FEATHER_W if i % 2 else FEATHER), [rx, 0, rz * s], [x * s, y, z])

    # ---- manto das costas: fundo rasgado em três folhas e penas soltas em camadas desiguais
    bx(m, "mantle", "manto_c", -3.3, 3.3, 17.0, 29.2, 3.8, 4.5, mantle_panel(0))
    bx(m, "mantle", "manto_r", 2.4, 5.8, 18.6, 29.0, 2.9, 3.6, mantle_panel(2), [-3, 0, 7], [3.0, 29, 3.2])
    bx(m, "mantle", "manto_l", -5.8, -2.4, 17.6, 29.0, 3.0, 3.7, mantle_panel(4), [-3, 0, -8], [-3.0, 29, 3.2])
    bx(m, "mantleLow", "manto_baixo", -3.6, 3.0, 9.6, 21.0, 4.9, 5.5, mantle_panel(5), [-6, 0, 0], [0, 21, 5.2])
    # (x, topo, z, largura, comprimento, abertura, deita, variante)
    high = ((-3.9, 30.8, 3.2, 2.2, 5.6, -26, -10, 0), (-1.6, 32.0, 4.2, 2.8, 6.4, -9, -16, 1),
            (1.6, 31.4, 4.6, 2.6, 7.4, 8, -20, 2), (4.1, 30.4, 3.0, 2.0, 6.2, 28, -8, 1))
    mid = ((-3.9, 28.0, 4.7, 2.3, 9.4, -16, -8, 3), (-.8, 27.0, 5.4, 2.9, 8.4, -4, -12, 0),
           (2.6, 28.0, 5.0, 2.4, 10.8, 10, -6, 1), (-5.0, 23.4, 3.9, 1.9, 10.8, -26, -4, 1),
           (5.1, 22.8, 3.8, 1.7, 10.2, 25, -4, 3))
    low = ((-4.3, 20.4, 5.4, 2.0, 10.4, -18, -6, 2), (-1.7, 21.4, 6.2, 2.6, 13.6, -6, -8, 3),
           (2.0, 20.2, 6.3, 2.8, 11.0, 7, -12, 1), (4.3, 19.0, 5.2, 1.8, 9.0, 22, -5, 0))
    for bone, tag, rows in (("mantle", "alta", high), ("mantle", "meio", mid), ("mantleLow", "baixa", low)):
        for i, (x, y, z, w, ln, rz, rx, var) in enumerate(rows):
            bx(m, bone, f"pena_{tag}{i}", x - w * .68, x + w * .68, y - ln, y, z - .3, z + .3,
               feather(var, FEATHER_W if (var == 2 and tag != "alta") else FEATHER), [rx, 0, rz], [x, y, z])

    # ---- camadas de perfil (finas em X): comprimento, ângulo e fundo diferentes, barra em dentes
    for side, s in SIDES:
        k = 0 if s > 0 else 3
        # (osso, x, topo, z, largura em z, comprimento, deita, abre, variante)
        for i, (bone, x, y, z, w, ln, rx, rz, var) in enumerate((
                ("mantle", 4.9, 31.0, 3.8, 4.6, 7.4, -52, 10, 0), ("mantle", 6.1, 27.8, 4.8, 4.8, 10.8, -30, 7, 1),
                ("mantle", 5.5, 23.8, 5.6, 5.4, 10.0, -42, 4, 2), ("mantleLow", 4.6, 19.8, 6.0, 4.8, 11.6, -20, 5, 4),
                (side + "Wing", 6.1, 27.4, 2.2, 3.0, 9.8, -21, 8, 3), (side + "Tip", 6.7, 20.6, 2.4, 2.6, 10.4, -12, 6, 5))):
            ln, rx = ln + (s < 0) * (1.0 if i % 2 else -1.0), rx + (s < 0) * (6 if i % 2 else -5)
            bx(m, bone, f"leque_{side}{i}", x * s - .2, x * s + .2, y - ln, y, z - w / 2, z + w / 2,
               plume(var + k), [rx, 0, rz * s], [x * s, y, z])

    # ---- pernas de ave
    for side, s in SIDES:
        leg, sh, ft = (side + n for n in ("Leg", "Shin", "Foot"))
        hip, knee, ank = (m.bones[n]["pivot"] for n in (leg, sh, ft))
        m.seg(leg, f"coxa_{side}", hip, knee, 2.9, 3.2, cloth(1 if s > 0 else 2), .7)
        m.seg(leg, f"calca_{side}", [hip[0] + .15 * s, hip[1] - 2.6, hip[2] - 1.1],
              [knee[0] + .1 * s, knee[1] - .2, knee[2]], 3.4, 3.7, cloth(3 if s > 0 else 0, .35), .5)
        m.seg(sh, f"canela_{side}", knee, ank, 1.35, 1.45, shin_skin(0 if s > 0 else 1), .5)
        bx(m, sh, f"barra_{side}", knee[0] - 1.5, knee[0] + 1.5, knee[1] - 3.6, knee[1] + .2, knee[2] - 1.5,
           knee[2] + 1.7, cloth(2 if s > 0 else 1, .7))
        x = ank[0]
        bx(m, ft, f"tarso_{side}", x - .9, x + .9, .6, 2.6, ank[2] - .9, ank[2] + .9, flat(SKIN, 2))
        bx(m, ft, f"pe_{side}", x - 1.3, x + 1.3, 0, 1.3, ank[2] - 1.8, ank[2] + .8, flat(SKIN, 4))
        for i, (dx, dz, yaw) in enumerate(((-1.25, 3.4, 22), (0, 4.0, 0), (1.25, 3.4, -22))):
            px, pz = x + dx * s, ank[2] - 1.5
            piv = [px, .5, pz]
            bx(m, ft, f"artelho_{side}{i}", px - .45, px + .45, 0, .95, pz - dz + 1.0, pz + .2, flat(SKIN, i, 2),
               [0, yaw * s, 0], piv)
            bx(m, ft, f"garra_{side}{i}", px - .35, px + .35, 0, .8, pz - dz, pz - dz + 1.2, flat(CLAW, i, 2),
               [0, yaw * s, 0], piv)
        bx(m, ft, f"artelho_t_{side}", x - .45, x + .45, 0, .9, ank[2] + .6, ank[2] + 2.6, flat(SKIN, 1, 1))

    abutre_clips(m)
    write(m, ("idle", "move", "windup", "attack", "recovery", "hit", "death"))
    return m


def abutre_clips(m):
    m.bones["head"]["tip"] = [0, m.bones["head"]["pivot"][1] - 2.0, m.bones["head"]["pivot"][2] - 7.5]
    for side, s in SIDES:
        a, f, h = (side + n for n in ("Arm", "Forearm", "Hand"))
        m.bones[a]["tip"], m.bones[f]["tip"] = m.bones[f]["pivot"], m.bones[h]["pivot"]
        m.bones[h]["tip"] = [q - (4.0 if i == 1 else 0) for i, q in enumerate(m.bones[h]["pivot"])]
    base = dict(by=0.0, bz=0.0, bx=0.0, byaw=0.0, broll=0.0, hips=0.0, chest=0.0, cyaw=0.0, neck=0.0, head=0.0,
                hyaw=0.0, hroll=0.0, jaw=0.0, papo=1.0, papow=1.0, papod=0.0, neckz=0.0, lunge=0.0, ly=25.0, lz=-15.5,
                armR=(0.0, 0.0, 0.0), armL=(0.0, 0.0, 0.0), foreR=(0.0, 0.0), foreL=(0.0, 0.0), hand=0.0,
                wing=0.0, tipw=0.0, mantle=0.0, low=0.0,
                footR=(0.0, 0.0, 0.0, 0.0), footL=(0.0, 0.0, 0.0, 0.0), fall=0.0, tip=0.0)

    def fn(p, prev):
        pose = {"root": {"r": [0, 0, 0], "p": [0, 0, 0]},
                "body": {"r": [p["hips"], p["byaw"], p["broll"]], "p": [p["bx"], p["by"], p["bz"]]},
                "chest": {"r": [p["chest"], p["cyaw"], 0]},
                "neck": {"r": [p["neck"], 0, 0], "p": [0, 0, p["neckz"]]},
                "head": {"r": [p["head"], p["hyaw"], p["hroll"]]},
                "jaw": {"r": [-p["jaw"], 0, 0]},
                "papo": {"s": [p["papo"] * p["papow"], p["papo"], p["papo"]], "p": [0, -p["papod"], 0]},
                "mantle": {"r": [p["mantle"], 0, 0]}, "mantleLow": {"r": [p["low"], 0, 0]}}
        for side, s, key, fk in (("right", 1, "armR", "foreR"), ("left", -1, "armL", "foreL")):
            ax, ay, az = p[key]  # az+ abre o braço para fora nos dois lados
            fx, fz = p[fk]
            pose[side + "Arm"] = {"r": [ax, ay * s, az * s]}
            pose[side + "Forearm"] = {"r": [fx, 0, fz * s]}
            pose[side + "Hand"] = {"r": [p["hand"], 0, 0]}
            pose[side + "Wing"] = {"r": [0, 0, -p["wing"] * s]}
            pose[side + "Tip"] = {"r": [0, 0, -p["tipw"] * s]}
        if p["lunge"]:
            nat = m.point(pose, "head", m.bones["head"]["pivot"])
            M, _t = m.world(pose)["chest"]
            way = mv(mt(M), [(t - n) * p["lunge"] for t, n in zip((0, p["ly"], p["lz"]), nat)])
            pose["neck"]["p"] = [o + q for o, q in zip(pose["neck"]["p"], way)]
        # o quadril carrega as pernas (são filhas da raiz)
        hipw = m.point(pose, "body", [0, 17, 1.8])
        for side in ("right", "left"):
            pose[side + "Leg"] = {"p": [hipw[0], hipw[1] - 17, hipw[2] - 1.8]}
        k = p["fall"]
        legs_pose(m, pose, p, prev, AB_ANKLE)
        if k:
            # desaba para a frente: raiz tomba, pernas dobram soltas, depois assenta no chão
            limp = {"rightLeg": (58, 0, 6), "rightShin": (-112, 0, 0), "rightFoot": (30, 0, 0),
                    "leftLeg": (40, 0, -8), "leftShin": (-96, 0, 0), "leftFoot": (34, 0, 0)}
            for b, v in limp.items():
                pose[b]["r"] = list(lerp(pose[b]["r"], v, min(1, k * 1.3)))
        if p["tip"]:
            flat_legs = {"Leg": (-6, 0, 9), "Shin": (-6, 0, 0), "Foot": (-96, 0, 0)}
            g = min(1, p["tip"] / -74) ** 2
            for side, sx in SIDES:
                for part, v in flat_legs.items():
                    b = side + part
                    pose[b]["r"] = list(lerp(pose[b]["r"], (v[0], v[1], v[2] * sx), g))
        pose["root"]["r"] = [p["tip"], 0, 0]
        pose["root"]["p"][2] = -p["tip"] * -.17
        g = min(1, p["tip"] / -74) ** 2
        loose = ("Wing", "Tip", "nape", "gullet") + (("Arm", "Forearm", "Hand", "head", "jaw", "papo") if g > .3 else ())
        low = min_y(m, pose, lambda c: not c["bone"].endswith(loose) and c["bone"] not in ("mantle", "mantleLow"))
        if k or low < -.02:
            pose["root"]["p"][1] = -low if k >= .5 else max(0, -low)
        if g:
            old = list(pose["head"].get("r", (0, 0, 0)))
            before = [x + y for x, y in zip(prev.get("head", {}).get("r", (0, 0, 0)), m.bones["head"]["rest"])]
            drop = m.point(pose, "head", m.bones["head"]["pivot"])[1] - 2.6
            m.aim(pose, "head", (.55, -min(.8, drop / 9.0), -.62), before, up=(0, 1, 0))
            pose["head"]["r"] = list(lerp(old, unwrap(pose["head"]["r"], old), g))
            for side, sx in SIDES:
                a, f, h = (side + n for n in ("Arm", "Forearm", "Hand"))
                drop = m.point(pose, a, m.bones[a]["pivot"])[1] - 1.4
                for bone, way in ((a, (.62 * sx, -min(.75, drop / 8.0), .40)), (f, (.50 * sx, -.12, -.60)),
                                  (h, (.15 * sx, -.02, -1.0))):
                    old = list(pose.get(bone, {}).get("r", (0, 0, 0)))
                    before = [x + y for x, y in zip(prev.get(bone, {}).get("r", (0, 0, 0)), m.bones[bone]["rest"])]
                    m.aim(pose, bone, way, before, up=(0, 1, 0) if bone == h else None)
                    pose[bone]["r"] = list(lerp(old, unwrap(pose[bone]["r"], old), g))
                # penas das asas deitadas no chão: -Y local aponta para fora, +Z local para cima
                for bone, out in ((side + "Wing", (.55 * sx, 0, .83)), (side + "Tip", (.90 * sx, 0, .44))):
                    y = unit([-q for q in out])
                    z = [0, 1, 0]
                    x = [y[1] * z[2] - y[2] * z[1], y[2] * z[0] - y[0] * z[2], y[0] * z[1] - y[1] * z[0]]
                    M, _t = m.world(pose)[m.bones[bone]["parent"]]
                    R = mmul(mt(M), [[x[i], y[i], z[i]] for i in range(3)])
                    old = list(pose.get(bone, {}).get("r", (0, 0, 0)))
                    rest = m.bones[bone]["rest"]
                    before = [a + b for a, b in zip(prev.get(bone, {}).get("r", (0, 0, 0)), rest)]
                    new_r = [a - b for a, b in zip(to_euler(R, before), rest)]
                    pose[bone] = {"r": list(lerp(old, unwrap(new_r, old), g))}
        def lift(bone):
            for _ in range(2):
                sink = min_y(m, pose, lambda c: c["bone"] == bone)
                if sink >= -.02:
                    break
                M, _t = m.world(pose)[m.bones[bone]["parent"]]
                old = pose.setdefault(bone, {}).get("p", (0, 0, 0))
                pose[bone]["p"] = [o + q for o, q in zip(old, mv(mt(M), [0, -sink, 0]))]

        for side in ("right", "left"):
            for part in ("Arm", "Forearm", "Hand", "Wing", "Tip"):
                lift(side + part)
        for bone in ("mantle", "mantleLow", "papo", "head", "jaw"):
            lift(bone)
        for bone, anchor in (("nape", NAPE_B), ("gullet", GULLET_B)):
            rest_len = math.dist(m.bones[bone]["pivot"], m.bones[bone]["tip"])
            start = m.point(pose, "chest", m.bones[bone]["pivot"])
            end = m.point(pose, "head", anchor)
            before = [x + y for x, y in zip(prev.get(bone, {}).get("r", (0, 0, 0)), m.bones[bone]["rest"])]
            m.aim(pose, bone, [e - b for e, b in zip(end, start)], before)
            pose[bone]["s"] = [1, math.dist(start, end) / rest_len, 1]
        return pose

    def idle(a):
        return dict(by=-.25 + .25 * math.sin(a), chest=1.4 * math.sin(a), neck=-1.5 * math.sin(a - .6),
                    head=2.0 * math.sin(a - .9), hyaw=7 * math.sin(a), hroll=3 * math.sin(2 * a),
                    papo=1.0 + .045 * math.sin(2 * a), jaw=2.5 + 2.5 * math.sin(2 * a),
                    armR=(5 + 2 * math.sin(a - .4), 0, 7.0 + 1.5 * math.sin(a)),
                    armL=(5 + 2 * math.sin(a - .7), 0, 7.0 + 1.5 * math.sin(a)),
                    foreR=(3 + 2 * math.sin(a - .8), 0), foreL=(3 + 2 * math.sin(a - 1.1), 0),
                    mantle=1.2 * math.sin(a - 1.0), low=2.0 * math.sin(a - 1.6))

    def cyc(length, n, f, kind="lin"):
        return [K(base, round(length * i / n, 4), kind, **f(i / n)) for i in range(n + 1)]

    idle_keys = cyc(2.4, 24, lambda u: idle(2 * math.pi * u))
    T, duty, stride = .9, .60, 11.0

    def move(u):
        w = 2 * math.pi * u
        c2 = math.cos(2 * w)
        swing = math.cos(w)  # pé direito à frente em u=0, braço direito atrás
        return dict(by=-.9 - .55 * c2, bx=.7 * math.sin(w), byaw=6 * swing, broll=-2.5 * math.sin(w),
                    chest=-5 + 2.2 * math.cos(2 * w - 1), cyaw=-10 * swing, neck=-6 + 5 * math.cos(2 * w - 1.4),
                    head=7 - 5 * math.cos(2 * w - 1.9), neckz=-.6 - .6 * math.cos(2 * w - 1.6),
                    papo=1.0 + .06 * math.cos(2 * w - 2.2), jaw=5,
                    armR=(-24 * swing, 0, 10), armL=(24 * swing, 0, 10),
                    foreR=(14 - 12 * swing, 0), foreL=(14 + 12 * swing, 0), wing=6,
                    mantle=-6 + 4 * math.cos(2 * w - 2), low=-9 + 7 * math.cos(2 * w - 2.6),
                    footR=walk_foot(u, duty, stride, 3.6, 30), footL=walk_foot(u + .5, duty, stride, 3.6, 30))

    base.update(idle(0))
    i0 = dict(base)
    move_keys = cyc(T, 36, move)
    crouch = dict(by=-2.6, chest=-14, neck=-4, head=8, papo=1.06, armR=(-6, 0, 14), armL=(-6, 0, 14),
                  foreR=(18, 0), foreL=(18, 0), wing=4, mantle=-4)
    # inchado: tronco levantado, asas abertas e altas, cabeça recolhida para trás e por cima do papo
    swell = dict(by=-.4, bz=1.6, chest=30, neck=16, head=-30, neckz=1.6, papo=1.36, jaw=8,
                 armR=(-14, 0, 104), armL=(-14, 0, 104), foreR=(10, 34), foreL=(10, 34), hand=-20,
                 wing=62, tipw=92, mantle=-10, low=-6, footR=(.9, 0, -2.6, 0), footL=(.9, 0, 2.2, 0))
    peak = {**swell, "chest": 34, "neck": 19, "head": -34, "papo": 1.42, "armR": (-18, 0, 112),
            "armL": (-18, 0, 112), "jaw": 16, "by": .2, "bz": 2.0}
    # cuspe: o pescoço dispara para a frente na altura do jogador; o tronco só passa 19 graus do repouso
    spit = dict(by=-1.8, bz=-2.4, hips=-3, chest=-16, neck=-8, head=52, lunge=1.0, ly=24.6, lz=-15.5, jaw=60,
                papo=1.14, papow=1.45, papod=2.4, armR=(-40, 0, 42), armL=(-40, 0, 42), foreR=(16, 12), foreL=(16, 12), hand=14, wing=28,
                tipw=38, mantle=12, low=10, footR=(.9, 0, -4.6, 0), footL=(.9, 0, 3.0, 0))
    drool = {**spit, "by": -2.0, "chest": -17, "head": 46, "jaw": 38, "papo": .72, "papow": 1.5, "papod": 1.9, "lunge": .92, "ly": 24.0,
             "mantle": -5, "low": -8, "armR": (-24, 0, 28), "armL": (-24, 0, 28), "hand": 0}
    spent = dict(by=-2.2, bz=-1.4, chest=-14, neck=-10, head=20, neckz=-1.0, lunge=.5, ly=23.0, lz=-14.0, jaw=34,
                 papo=.70, papow=1.1, papod=.4,
                 armR=(2, 0, 8), armL=(2, 0, 8), foreR=(20, 0), foreL=(20, 0), wing=4, mantle=2, low=3,
                 footR=(.5, 0, -3.0, 0), footL=(.5, 0, 2.0, 0))
    flinch = dict(by=-1.2, bz=2.0, chest=17, cyaw=-12, neck=12, head=16, hroll=16, jaw=34, papo=1.14,
                  armR=(30, 0, 36), armL=(12, 0, 24), foreR=(26, 0), foreL=(34, 0), wing=20, tipw=30, mantle=-12)

    def k(t, kind, pose):
        return (t, {**base, **pose}, kind)

    # de bruços: tronco quase deitado, cabeça virada de lado, asas espalhadas pelo chão
    down = dict(by=-7.0, bz=.0, hips=-6, chest=10, neck=14, head=20, hyaw=34, hroll=34, jaw=28, papo=.55,
                armR=(-4, 0, 66), armL=(16, 0, 74), foreR=(26, 14), foreL=(8, 6), hand=0, wing=60, tipw=70,
                mantle=-6, low=4, fall=1.0, tip=-78)
    keys = {
        "idle": (2.4, "loop", idle_keys),
        "move": (.9, "loop", move_keys),
        "windup": (1.0, "once", [k(0, "", i0), k(.18, "out", crouch), k(.62, "", swell), k(.86, "out", peak),
                                 k(.93, "", {**peak, "papo": 1.36, "head": -30}), k(1.0, "", peak)]),
        "attack": (.3, "once", [
            k(0, "", peak), k(.05, "lin", {**peak, "chest": 8, "head": 4, "neck": 2, "papo": 1.32, "neckz": 0,
                                          "lunge": .45, "ly": 27.0, "lz": -13.0, "papow": 1.2, "papod": 1.0}),
            k(.1, "in", spit), k(.2, "out", {**spit, "head": 50, "jaw": 52, "papo": .88, "papod": 2.0}), k(.3, "", drool)]),
        "recovery": (.7, "once", [k(0, "", drool), k(.3, "", spent),
                                  k(.46, "", {**spent, "papo": .86, "head": 14, "hyaw": 10, "lunge": .2}),
                                  k(.7, "", i0)]),
        "hit": (.35, "once", [k(0, "", i0), k(.075, "out", flinch), k(.15, "lin", flinch), k(.35, "", i0)]),
        "death": (1.2, "hold", [
            k(0, "", i0), k(.18, "out", flinch),
            k(.42, "", dict(by=-4.0, bz=.6, chest=12, neck=6, head=-12, jaw=40, papo=.9, armR=(20, 0, 40),
                            armL=(20, 0, 40), foreR=(20, 0), foreL=(20, 0), wing=30, fall=.6)),
            k(.82, "in", down), k(.94, "out", {**down, "tip": -72, "head": 8, "mantle": -14}), k(1.06, "in", down),
            k(1.2, "", down)]),
    }
    idle_p = bake(m, fn, "idle", *keys["idle"], None)
    idle_p[-1] = idle_p[0]
    mv_p = bake(m, fn, "move", *keys["move"], idle_p[0])
    mv_p[-1] = mv_p[0]
    wind = bake(m, fn, "windup", *keys["windup"], idle_p[0])
    att = bake(m, fn, "attack", *keys["attack"], wind[-1])
    rec = bake(m, fn, "recovery", *keys["recovery"], att[-1])
    rec[0] = att[-1]
    rec[-1] = idle_p[0]
    att[0] = wind[-1]
    bake(m, fn, "hit", *keys["hit"], idle_p[0])
    bake(m, fn, "death", *keys["death"], idle_p[0])
    m.info = {"stride_speed": stride / (duty * T) / 16}


# ================================================================ 2. CATAPULTA OCA
OC_ANKLE = (4.7, 2.4, .8)
OC_CHEST_REST = -28.0


def catapulta():
    m = new("oco_catapulta")
    m.bone("root", None, (0, 0, 0))
    leg_bones(m, (3.6, 15.2, 2.4), (4.9, 9.0, -1.6), OC_ANKLE)
    m.bone("body", "root", (0, 15.2, 2.4))
    m.bone("chest", "body", (0, 17.2, 2.4), rest=(OC_CHEST_REST, 0, 0))
    m.bone("head", "chest", (0, 29.6, -1.8), rest=(22, 0, 0))
    m.bone("catapult", "chest", (0, 28.2, 5.0), rest=(-OC_CHEST_REST - 4, 0, 0))
    for side, s in SIDES:
        # braço com orientação neutra no mundo: ombro -> cotovelo -> punho
        sh = [8.6 * s, 26.0, -.4]
        S = m.point({}, "chest", sh)
        T = [10.6 * s, 5.7, -7.6]
        L1, L2 = 10.6, 10.4
        n = unit([t - q for t, q in zip(T, S)])
        dist = min(L1 + L2 - .05, math.dist(S, T))
        along = (L1 * L1 - L2 * L2 + dist * dist) / (2 * dist)
        h = math.sqrt(max(0, L1 * L1 - along * along))
        pole = [.35 * s, 0, 1]
        dot = sum(q * r for q, r in zip(pole, n))
        side_v = unit([q - dot * r for q, r in zip(pole, n)])
        d_el = [n[i] * along + side_v[i] * h for i in range(3)]
        el = [sh[i] + d_el[i] for i in range(3)]
        wr = [sh[i] + n[i] * dist for i in range(3)]
        m.bone(side + "Arm", "chest", sh, rest=(-OC_CHEST_REST, 0, 0), tip=el)
        m.bone(side + "Forearm", side + "Arm", el, tip=wr)
        m.bone(side + "Hand", side + "Forearm", wr)

    # ---- quadril e cintura (juntas escuras entre as placas)
    bx(m, "body", "cu_bacia", -4.4, 4.4, 13.0, 16.6, -.6, 5.0, cu(1, rivets=True))
    bx(m, "body", "cu_bacia_aba", -2.3, 2.3, 10.8, 13.4, -.9, .4, cu(2, moss=.3))
    bx(m, "body", "cintura", -2.7, 2.7, 16.4, 19.6, .0, 4.4, cu(3, CU_D, rust=False))
    bx(m, "body", "cu_cinto", -3.6, 3.6, 16.2, 17.6, -.7, 5.1, flat(RUST, 0, 1))

    # ---- peito com forja: fundo, moldura e brasa
    bx(m, "chest", "cu_ventre", -4.6, 4.6, 18.2, 20.6, -3.4, 4.4, cu(4, moss=.12))
    bx(m, "chest", "fornalha", -3.3, 3.3, 20.3, 25.8, -2.4, -1.8, furnace)
    bx(m, "chest", "cu_nucleo", -5.6, 5.6, 20.4, 28.6, -1.9, 4.6, cu(0, rivets=True))
    bx(m, "chest", "cu_cima", -5.8, 5.8, 25.7, 28.8, -4.4, -1.8, rim(cu(2, CU_L, moss=.4), "down"))
    bx(m, "chest", "cu_baixo", -5.4, 5.4, 19.4, 20.5, -4.4, -1.8, rim(cu(1), "up", True))
    for side, s in SIDES:
        bx(m, "chest", f"cu_flanco_{side}", 3.2 * s, 5.8 * s, 20.4, 25.8, -4.4, -1.8,
           rim(cu(3 if s > 0 else 4, moss=.15), "west" if s > 0 else "east", True))
    # dentes quebrados do buraco, cada um de um tamanho
    for i, (x0, x1, y0, y1) in enumerate(((-3.3, -1.9, 24.3, 25.8), (1.8, 3.3, 24.8, 25.8), (-3.3, -2.3, 20.4, 21.6),
                                          (2.2, 3.3, 20.4, 22.4))):
        bx(m, "chest", f"cu_dente{i}", x0, x1, y0, y1, -4.2, -2.4, rim(cu(i, CU_D), "west" if x0 > 0 else "east", True))
    for i, (x, y, w) in enumerate(((-1.2, 20.4, 1.8), (.9, 20.5, 1.4))):
        bx(m, "chest", f"tico{i}", x - w / 2, x + w / 2, y, y + w * .7, -3.4, -2.3, coal(i))
    bx(m, "chest", "cu_lombo", -4.9, 4.9, 28.4, 30.2, -2.6, 4.2, cu(4, moss=.6))
    bx(m, "chest", "cu_costas_alta", -4.4, 4.4, 23.6, 28.0, 4.4, 5.6, cu(1, CU_L, moss=.3, rivets=True))
    bx(m, "chest", "cu_costas_meio", -3.8, 3.8, 20.2, 23.8, 4.4, 5.3, cu(3, moss=.15, rivets=True))
    bx(m, "chest", "cu_costas_baixa", -3.0, 3.0, 17.8, 20.4, 4.0, 4.9, cu(0))
    bx(m, "chest", "pescoco", -1.9, 1.9, 27.4, 31.0, -3.4, -1.4, flat(COAL, 1, 2))

    # ---- cabeça: caixote de cobre com a fenda em T
    bx(m, "head", "cu_elmo", -2.9, 2.9, 28.0, 34.0, -5.6, -.8, per(cu(2, moss=.3), north=visor_face))
    bx(m, "head", "cu_testeira", -3.2, 3.2, 33.6, 34.8, -5.9, -1.2, cu(0, CU_L, moss=.5))
    bx(m, "head", "cu_queixo", -2.2, 2.2, 27.3, 28.2, -5.4, -2.2, cu(3, CU_D))
    for side, s in SIDES:
        bx(m, "head", f"cu_orelha_{side}", 2.8 * s, 3.5 * s, 29.6, 32.2, -4.0, -2.0, flat(RUST, 1, 2))

    resize(m, ("head",), m.bones["head"]["pivot"], 1.14, (0, .2, -.4))

    # ---- braços compridos com mãos de três dedos e polegar
    for side, s in SIDES:
        a, f, h = (side + n for n in ("Arm", "Forearm", "Hand"))
        sh, el, wr = (m.bones[n]["pivot"] for n in (a, f, h))
        sv = 1 if s > 0 else 3
        x = sh[0]
        bx(m, a, f"cu_ombreira_{side}", x - 2.7, x + 2.7, sh[1] - 2.6, sh[1] + 2.4, sh[2] - 2.7, sh[2] + 2.7,
           cu(sv, moss=.45, rivets=True), [0, 0, -8 * s], [x, sh[1], sh[2]])
        m.seg(a, f"cu_braco_{side}", [sh[0], sh[1] - 1.6, sh[2] + .2], el, 2.7, 2.9, cu(sv + 1, moss=.1), .3)
        bx(m, a, f"cotovelo_{side}", el[0] - 1.25, el[0] + 1.25, el[1] - 1.2, el[1] + 1.2, el[2] - 1.9, el[2] + 1.9,
           flat(RUST, sv, 1))
        m.seg(f, f"cu_antebraco_{side}", el, wr, 2.9, 3.1, cu(sv + 2, CU_L, moss=.2), .3)
        m.seg(f, f"cu_manga_{side}", [p + (q - p) * .45 for p, q in zip(el, wr)],
              [p + (q - p) * .92 for p, q in zip(el, wr)], 3.7, 3.9, cu(sv, moss=.3), .2)
        x, y, z = wr
        bx(m, h, f"cu_palma_{side}", x - 2.2, x + 2.2, y - 3.0, y + .3, z - 1.9, z + 1.6, cu(sv + 1, rivets=True))
        for i, dx in enumerate((-1.45, 0, 1.45)):
            bx(m, h, f"cu_dedo_{side}{i}", x + dx - .62, x + dx + .62, y - 5.2, y - 2.8, z - 2.2, z - .6,
               cu(i, CU_D if i == 1 else CU, rust=False))
            bx(m, h, f"cu_ponta_{side}{i}", x + dx - .52, x + dx + .52, y - 5.7, y - 4.6, z - 1.3, z + .4,
               cu(i + 2, CU, rust=False))
        bx(m, h, f"cu_polegar_{side}", x - 3.1 * s, x - 2.0 * s, y - 3.6, y - .8, z - 2.0, z - .5, cu(4, CU_D))
        # cipós pendurados
        bx(m, a, f"cipo_o_{side}", sh[0] - 1.8, sh[0] + 1.8, sh[1] - 8.2, sh[1] - 2.4, sh[2] - 2.95, sh[2] - 2.75,
           vine(0 if s > 0 else 2))
        bx(m, f, f"cipo_a_{side}", el[0] - 1.6, el[0] + 1.6, el[1] - 8.0, el[1] - .8, el[2] + 1.9, el[2] + 2.1,
           vine(1 if s > 0 else 3))
    bx(m, "chest", "cipo_peito_r", 1.8, 5.4, 14.0, 20.2, -4.65, -4.45, vine(1))
    bx(m, "chest", "cipo_peito_l", -5.0, -2.2, 15.4, 20.2, -4.6, -4.4, vine(2))
    bx(m, "chest", "cipo_costas", -4.6, -.6, 14.6, 21.0, 5.5, 5.7, vine(3))

    # ---- pernas
    for side, s in SIDES:
        leg, sh, ft = (side + n for n in ("Leg", "Shin", "Foot"))
        hip, knee, ank = (m.bones[n]["pivot"] for n in (leg, sh, ft))
        sv = 2 if s > 0 else 0
        m.seg(leg, f"cu_coxa_{side}", hip, knee, 3.0, 3.4, cu(sv, moss=.25), .4)
        bx(m, sh, f"joelho_{side}", knee[0] - 1.9, knee[0] + 1.9, knee[1] - 1.3, knee[1] + 1.3, knee[2] - 1.9,
           knee[2] + 1.9, flat(RUST, sv, 1))
        m.seg(sh, f"cu_canela_{side}", knee, ank, 2.5, 2.7, cu(sv + 1, CU_D), .3)
        x = ank[0]
        bx(m, sh, f"cu_greva_{side}", x - 1.9, x + 1.9, 3.2, 7.4, ank[2] - 2.6, ank[2] + 1.2, cu(sv + 2, moss=.3,
                                                                                           rivets=True))
        bx(m, ft, f"tornozelo_{side}", x - 1.2, x + 1.2, 1.6, 3.4, ank[2] - 1.0, ank[2] + 1.2, flat(COAL, 2, 2))
        bx(m, ft, f"cu_pe_{side}", x - 2.0, x + 2.0, 0, 1.9, ank[2] - 3.0, ank[2] + 2.2, cu(sv, CU_L))
        bx(m, ft, f"cu_bico_{side}", x - 1.6, x + 1.6, 0, 1.2, ank[2] - 4.0, ank[2] - 2.8, cu(sv + 1))

    # ---- catapulta (coordenadas no espaço do osso, que fica nivelado no mundo)
    cy, cz = 28.2, 5.0
    for side, s in SIDES:
        bx(m, "catapult", f"viga_{side}", 3.6 * s, 5.2 * s, cy + .4, cy + 2.0, cz - 5.6, cz + 5.6,
           wood(1 if s > 0 else 2, True))
        bx(m, "catapult", f"cu_tampa_f_{side}", 3.4 * s, 5.4 * s, cy + .2, cy + 2.2, cz - 6.4, cz - 5.0,
           flat(COPPER, 1, 1))
        bx(m, "catapult", f"cu_tampa_t_{side}", 3.4 * s, 5.4 * s, cy + .2, cy + 2.2, cz + 5.0, cz + 6.2,
           flat(COPPER, 2, 1))
        m.seg("catapult", f"escora_f_{side}", (4.4 * s, cy + 1.4, cz - 4.4), (3.6 * s, cy + 6.4, cz - .2), 1.3, 1.3,
              wood(3, s > 0), .3)
        m.seg("catapult", f"escora_t_{side}", (4.4 * s, cy + 1.4, cz + 3.8), (3.6 * s, cy + 6.4, cz - .2), 1.2, 1.2,
              wood(4, s < 0), .3)
        bx(m, "catapult", f"cu_no_{side}", 2.9 * s, 4.4 * s, cy + 5.7, cy + 7.4, cz - 1.0, cz + .7, flat(COPPER, 3, 1))
    bx(m, "catapult", "travessa_f", -5.5, 5.5, cy + .9, cy + 2.3, cz - 4.6, cz - 3.2, wood(5, True))
    bx(m, "catapult", "travessa_t", -5.5, 5.5, cy + .9, cy + 2.3, cz + 3.0, cz + 4.4, wood(6))
    bx(m, "catapult", "travessa_topo", -4.5, 4.5, cy + 6.0, cy + 7.1, cz - .7, cz + .4, wood(7, True))
    bx(m, "catapult", "xis_a", -.55, .55, cy - 3.8, cy + 2.6, cz + 4.5, cz + 5.2, wood(8), [0, 0, 44],
       [0, cy - .6, cz + 4.8])
    bx(m, "catapult", "xis_b", -.55, .55, cy - 3.8, cy + 2.6, cz + 4.9, cz + 5.6, wood(9, True), [0, 0, -44],
       [0, cy - .6, cz + 5.2])

    # ---- braço da catapulta (osso próprio), colher e brasa
    piv = [0, cy + 4.0, cz - 1.2]
    end = [0, cy + 5.6, cz + 8.2]
    m.bone("lever", "catapult", piv)
    m.bone("ember", "lever", [0, end[1] + .6, end[2] + .8])
    m.bone("flame", "ember", [0, end[1] + 4.0, end[2] + .8])
    bx(m, "lever", "eixo", -3.9, 3.9, piv[1] - .55, piv[1] + .55, piv[2] - .55, piv[2] + .55, wood(10))
    m.seg("lever", "haste", (0, piv[1] - .7, piv[2] - 3.0), end, 1.5, 1.5, wood(11, True), .4, )
    bx(m, "lever", "cu_cinta", -1.1, 1.1, piv[1] - .2, piv[1] + 2.0, piv[2] + 1.8, piv[2] + 3.2, flat(COPPER, 4, 1),
       [-12, 0, 0])
    bx(m, "lever", "cu_colher", -2.6, 2.6, end[1] - .4, end[1] + .8, end[2] - 1.8, end[2] + 3.4, flat(COPPER, 0, 1))
    for i, (x0, x1, z0, z1) in enumerate(((-2.9, -2.2, -2.0, 3.6), (2.2, 2.9, -2.0, 3.6), (-2.9, 2.9, 3.0, 3.7),
                                          (-2.9, 2.9, -2.2, -1.5))):
        bx(m, "lever", f"cu_aba{i}", x0, x1, end[1] + .2, end[1] + 1.7, end[2] + z0, end[2] + z1, flat(COPPER, i, 2))
    bx(m, "lever", "cipo_colher", -1.6, 1.6, end[1] - 4.8, end[1] - .4, end[2] + 3.3, end[2] + 3.5, vine(0))
    ey, ez = end[1] + .8, end[2] + .8
    bx(m, "ember", "brasa", -2.0, 2.0, ey, ey + 3.4, ez - 1.9, ez + 1.9, coal(0))
    bx(m, "ember", "brasa_lasca", -1.2, 1.4, ey + 3.3, ey + 4.1, ez - 1.0, ez + 1.2, coal(1))
    bx(m, "flame", "chama_a", -2.0, 2.0, ey + 3.2, ey + 8.0, ez - .1, ez + .1, flame(0))
    bx(m, "flame", "chama_b", -.1, .1, ey + 3.2, ey + 7.2, ez - 1.8, ez + 1.8, flame(1))

    catapulta_clips(m)
    write(m, ("idle", "move", "windup", "attack", "recovery", "swipe_windup", "swipe_attack", "hit", "death"),
          metals=("cu_",))
    return m


def catapulta_clips(m):
    # mãos: posição do punho no mundo (x para fora de cada lado)
    base = dict(by=0.0, bz=0.0, bx=0.0, byaw=0.0, broll=0.0, hips=0.0, chest=0.0, cyaw=0.0, head=0.0, hyaw=0.0,
                hroll=0.0, handR=(10.6, 5.7, -7.6), handL=(10.6, 5.7, -7.6), poleR=(.35, 0, 1.0), poleL=(.35, 0, 1.0),
                wristR=-6.0, wristL=-6.0, lever=0.0, cata=0.0, ember=1.0, flame=1.0,
                footR=(0.0, 0.0, 0.0, 0.0), footL=(0.0, 0.0, 0.0, 0.0), fall=0.0)

    def fn(p, prev):
        pose = {"root": {"r": [0, 0, 0], "p": [0, 0, 0]},
                "body": {"r": [p["hips"], p["byaw"], p["broll"]], "p": [p["bx"], p["by"], p["bz"]]},
                "chest": {"r": [p["chest"], p["cyaw"], 0]},
                "head": {"r": [p["head"], p["hyaw"], p["hroll"]]},
                "catapult": {"r": [p["cata"], 0, 0]},
                "lever": {"r": [p["lever"], 0, 0]},
                "ember": {"s": [p["ember"]] * 3},
                "flame": {"s": [1.0 + (p["flame"] - 1) * .5, p["flame"], 1.0 + (p["flame"] - 1) * .5]}}
        hipw = m.point(pose, "body", [0, 15.2, 2.4])
        for side in ("right", "left"):
            pose[side + "Leg"] = {"p": [hipw[0], hipw[1] - 15.2, hipw[2] - 2.4]}
        k = p["fall"]
        legs_pose(m, pose, p, prev, OC_ANKLE, .3)
        for side, s, hk, pk, wk in (("right", 1, "handR", "poleR", "wristR"), ("left", -1, "handL", "poleL", "wristL")):
            a, f, h = (side + n for n in ("Arm", "Forearm", "Hand"))
            x, y, z = p[hk]
            px, py, pz = p[pk]
            ik(m, pose, a, f, m.bones[h]["pivot"], [x * s, y, z], (px * s, py, pz), prev)
            level(m, pose, h, p[wk], prev)
        if k:
            limp = {"rightLeg": (62, 0, 10), "rightShin": (-116, 0, 0), "rightFoot": (40, 0, 0),
                    "leftLeg": (48, 0, -12), "leftShin": (-104, 0, 0), "leftFoot": (42, 0, 0)}
            for b, v in limp.items():
                pose[b]["r"] = list(lerp(pose[b]["r"], v, min(1, k * 1.3)))
        soft = lambda c: c["bone"] not in ("lever", "ember", "flame") and not c["name"].startswith("cipo")
        low = min_y(m, pose, soft)
        if k >= .5 or low < -.02:
            pose["root"]["p"][1] = -low
        # garra que passar do chão: sobe o punho
        for side in ("right", "left"):
            h = side + "Hand"
            for _ in range(2):
                sink = min_y(m, pose, lambda c: c["bone"] == h)
                if sink >= -.05:
                    break
                M, _t = m.world(pose)[side + "Forearm"]
                old = pose[h].get("p", (0, 0, 0))
                pose[h]["p"] = [o + q for o, q in zip(old, mv(mt(M), [0, -sink, 0]))]
        return pose

    def k(t, kind, pose):
        return (t, {**base, **pose}, kind)

    def cyc(length, n, f):
        return [K(base, round(length * i / n, 4), "lin", **f(i / n)) for i in range(n + 1)]

    def idle(u):
        w = 2 * math.pi * u
        return dict(by=-.2 + .2 * math.sin(w), chest=1.1 * math.sin(w), head=-1.2 * math.sin(w - .7),
                    hyaw=8 * math.sin(w), handR=(10.6 + .15 * math.sin(w), 5.7 + .3 * math.sin(w - .5), -7.6),
                    handL=(10.6 + .15 * math.sin(w), 5.7 + .3 * math.sin(w - .9), -7.6),
                    lever=-1.6 * math.sin(2 * w), ember=1.0 + .05 * math.sin(3 * w), flame=1.0 + .18 * math.sin(5 * w))

    idle_keys = cyc(2.4, 48, idle)
    base.update(idle(0))
    i0 = dict(base)
    T, duty, stride = 1.3, .62, 12.0

    def move(u):
        w = 2 * math.pi * u
        c2 = math.cos(2 * w)
        sw = math.cos(w)
        return dict(by=-1.0 - .6 * c2, bx=.9 * math.sin(w), byaw=5 * sw, broll=-3.0 * math.sin(w),
                    chest=-3 + 2 * math.cos(2 * w - 1.2), cyaw=-8 * sw, head=3 - 3 * math.cos(2 * w - 2), hyaw=3 * sw,
                    handR=(10.8, 6.6 + 2.0 * max(0, math.sin(w)), -6.6 + 6.0 * sw),
                    handL=(10.8, 6.6 + 2.0 * max(0, -math.sin(w)), -6.6 - 6.0 * sw),
                    wristR=-6 - 14 * math.sin(w), wristL=-6 + 14 * math.sin(w),
                    lever=-4 * math.cos(2 * w - 2.4), cata=1.5 * math.cos(2 * w - 1.8),
                    flame=1.0 + .2 * math.sin(4 * w),
                    footR=walk_foot(u, duty, stride, 3.2, 24), footL=walk_foot(u + .5, duty, stride, 3.2, 24))

    move_keys = cyc(T, 52, move)
    brace = dict(by=-3.0, bz=.6, chest=-10, head=10, handR=(14.6, 6.6, -10.6), handL=(14.6, 6.6, -10.6),
                 poleR=(1, .5, .4), poleL=(1, .5, .4), lever=6, flame=1.2, ember=1.1,
                 footR=(1.2, 0, -1.6, 0), footL=(1.2, 0, 1.6, 0))
    # morteiro armado: agachado, braços cravados bem abertos, cabeça baixa, máquina erguida e brasa inchada
    cocked = dict(by=-5.0, bz=1.6, chest=-19, head=20, handR=(17.4, 5.6, -10.0), handL=(17.4, 5.6, -10.0),
                  poleR=(1, .9, .2), poleL=(1, .9, .2), wristR=0, wristL=0, lever=17, cata=4, ember=1.34, flame=1.55,
                  footR=(2.4, 0, -2.6, 0), footL=(2.4, 0, 2.4, 0))
    cocked2 = {**cocked, "by": -5.4, "chest": -20, "lever": 20, "ember": 1.42, "flame": 1.75}
    loose = {**cocked, "by": -3.0, "chest": -2, "head": 2, "lever": -56, "cata": -2, "ember": 1.3, "flame": 1.4}
    fired = {**cocked, "by": -2.0, "bz": 3.0, "chest": 10, "head": -12, "lever": -108, "cata": -5, "ember": 0.0,
             "flame": 0.0, "handR": (15.6, 6.2, -9.0), "handL": (15.6, 6.2, -9.0)}
    # pose gasta: fim comum de attack e swipe_attack, começo da recovery
    spent = dict(by=-3.2, bz=.4, chest=-13, head=-4, handR=(11.8, 5.7, -11.0), handL=(11.8, 5.7, -11.0),
                 poleR=(.6, .2, .8), poleL=(.6, .2, .8), lever=-100, cata=0, ember=0.0, flame=0.0,
                 footR=(1.4, 0, -2.0, 0), footL=(1.4, 0, 1.6, 0))
    # golpe de perto: braço direito puxado aberto para fora e para trás, tronco torcido
    gather = dict(by=-2.6, chest=2, cyaw=-22, byaw=-10, head=-2, hyaw=26, handR=(24.0, 27.0, 0.0),
                  poleR=(.2, -.2, 1), handL=(9.0, 6.4, -13.0), poleL=(1, .3, .6), wristR=-30,
                  footR=(1.4, 0, 2.4, 0), footL=(1.0, 0, -2.6, 0))
    drawn = {**gather, "cyaw": -34, "byaw": -14, "hyaw": 40, "handR": (24.0, 33.0, 4.0), "chest": 6, "by": -2.2,
             "lever": 6}
    mid = dict(by=-4.0, bz=-3.0, chest=-18, cyaw=4, byaw=2, head=8, hyaw=-4, handR=(2.0, 14.0, -28.0),
               poleR=(1, 0, .4), handL=(14.0, 8.0, -4.0), poleL=(1, .3, .6), wristR=-50, lever=5, ember=1.0,
               footR=(1.4, 0, -4.6, 0), footL=(1.4, 0, 2.6, 0))
    past = dict(by=-4.4, bz=-3.0, chest=-20, cyaw=32, byaw=10, head=8, hyaw=-30, handR=(-13.0, 11.0, -21.0),
                poleR=(1, .2, .2), handL=(14.0, 9.0, 0.0), poleL=(1, .3, .6), wristR=-30, lever=-14, ember=1.0,
                flame=1.3, footR=(1.4, 0, -4.6, 0), footL=(1.4, 0, 2.6, 0))
    flinch = dict(by=-1.4, bz=2.4, chest=15, cyaw=-10, head=14, hroll=14, handR=(12.8, 11.0, -4.0),
                  handL=(12.0, 8.0, -6.0), lever=-22, flame=.6, ember=.94)

    wk = [k(0, "", i0), k(.25, "", brace), k(.72, "", cocked), k(.9, "out", cocked2),
          k(1.0, "", {**cocked2, "bx": .5, "ember": 1.36}), k(1.1, "", {**cocked2, "bx": -.5, "ember": 1.46}),
          k(1.2, "", {**cocked2, "bx": .4, "ember": 1.38}), k(1.3, "", cocked2)]
    ak = [k(0, "", cocked2), k(.1, "lin", {**cocked2, "lever": 24, "by": -5.6}), k(.175, "in", loose),
          k(.2, "lin", fired), k(.275, "out", {**fired, "lever": -118, "chest": 12}),
          k(.325, "", {**fired, "lever": -104, "chest": 5}), k(.4, "", spent)]
    rk = [k(0, "", spent), k(.3, "", {**spent, "by": -3.6, "chest": -16, "head": -10, "lever": -104}),
          k(.55, "", {**spent, "by": -2.6, "chest": -8, "lever": -62, "head": 4}),
          k(.72, "", {**i0, "lever": -14, "ember": 0.0, "flame": 0.0, "by": -1.4, "chest": -4}),
          k(.875, "out", {**i0, "lever": 5, "ember": 1.22, "flame": 1.5, "by": -.8}),
          k(1.1, "", i0)]
    swk = [k(0, "", i0), k(.34, "", gather), k(.55, "out", drawn), k(.7, "", {**drawn, "handR": (24.0, 34.0, 5.0)})]
    sak = [k(0, "", {**drawn, "handR": (24.0, 34.0, 5.0)}), k(.1, "lin", {**drawn, "handR": (24.0, 22.0, -8.0),
                                                                        "cyaw": -16, "byaw": -6, "bz": -1.0}),
           k(.2, "in", mid), k(.275, "out", past), k(.325, "", {**past, "lever": -56, "ember": .8, "flame": .5}),
           k(.4, "", spent)]
    hk = [k(0, "", i0), k(.075, "out", flinch), k(.15, "lin", flinch), k(.35, "", i0)]
    down = dict(by=-9.0, bz=-1.0, hips=-22, chest=-30, head=-6, hroll=22, handR=(15.0, 3.4, -13.0),
                handL=(14.0, 3.4, -9.0), poleR=(1, 1, .2), poleL=(1, 1, .2), wristR=-70, wristL=-60, lever=-84,
                cata=-8, ember=0.0, flame=0.0, fall=1.0)
    dk = [k(0, "", i0), k(.18, "out", flinch),
          k(.45, "", dict(by=-4.4, chest=6, head=-14, hroll=-10, handR=(13.0, 7.0, -8.0), handL=(12.0, 6.0, -5.0),
                          lever=-30, ember=.7, flame=.4, fall=.3)),
          k(.82, "in", down), k(.94, "out", {**down, "by": -8.2, "lever": -62, "head": 4, "chest": -27}),
          k(1.06, "in", down), k(1.2, "", down)]

    idle_p = bake(m, fn, "idle", 2.4, "loop", idle_keys, None)
    idle_p[-1] = idle_p[0]
    mv_p = bake(m, fn, "move", T, "loop", move_keys, idle_p[0])
    mv_p[-1] = mv_p[0]
    wind = bake(m, fn, "windup", 1.3, "once", wk, idle_p[0])
    att = bake(m, fn, "attack", .4, "once", ak, wind[-1])
    att[0] = wind[-1]
    rec = bake(m, fn, "recovery", 1.1, "once", rk, att[-1])
    rec[0] = att[-1]
    rec[-1] = idle_p[0]
    swi = bake(m, fn, "swipe_windup", .7, "once", swk, idle_p[0])
    sat = bake(m, fn, "swipe_attack", .4, "once", sak, swi[-1])
    sat[0] = swi[-1]
    sat[-1] = att[-1]
    bake(m, fn, "hit", .35, "once", hk, idle_p[0])
    bake(m, fn, "death", 1.2, "hold", dk, idle_p[0])
    m.info = {"stride_speed": stride / (duty * T) / 16}


BUILD = {"sem_volta_abutre": abutre, "oco_catapulta": catapulta}

if __name__ == "__main__":
    for key in sys.argv[1:] or BUILD:
        model = BUILD[key]()
        print(f"{key}: passo natural {model.info['stride_speed']:.2f} blocos/s")
