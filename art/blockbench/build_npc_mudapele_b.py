#!/usr/bin/env python3
"""Fonte dos NPCs Mudapele de vila: moradora curtidora (r3), rastreador agachado (r4) e
guarda (r5), seguindo docs/concept/turnaround/mudapele_r{3,4,5}.webp (frente, lado, costas).

Mesma escala, empacotador e pintura de base do build_npc_santuario.py (2 px por unidade,
atlas 256). Autoria no sistema da folha (x = x da tela na vista de frente, frente = -Z);
`mirror` leva a direita do personagem para +X no fim. Pintura aceita None = recorte
(pelagem e barras desfiadas). Bones extras: tail (tail_sway).
Rodar: /usr/bin/python3 art/blockbench/build_npc_mudapele_b.py
"""
import json
import math
import uuid

from PIL import Image

from build_npc_santuario import FACES, HERE, SIZE, Model, data_url, hexc, pack, per, pixmap, tone
from build_npc_ventano import mirror


# ---------------------------------------------------------------- materiais
# manchas 2x2 fixas (desenhadas a mao), repetidas em 16x14: o "pixel" do concept
MOTTLE = [
    "0010020001002000",
    "0000001000000010",
    "2001000020010200",
    "0000200000000001",
    "0100001001200000",
    "0002000000001020",
    "1000010200100000",
]


def mott(h, k=1.0, shade=True, seed=0):
    """pelo/couro: faixas de tom (luz em cima, sombra embaixo) + manchas 2x2."""
    c = hexc(h)

    def p(f, u, v, W, H):
        t = v / max(1, H - 1)
        col = c
        if f == "up":
            col = tone(c, .13)
        elif f == "down":
            col = tone(c, -.34)
        elif shade and H > 3:
            col = tone(c, .09) if t < .25 else (c if t < .7 else tone(c, -.13))
        s = MOTTLE[(v // 2 + seed * 3) % 7][(u // 2 + seed * 5) % 16]
        if s == "1":
            col = tone(col, -.17 * k)
        elif s == "2":
            col = tone(col, .13 * k)
        if shade and W > 4 and H > 4 and f not in ("up", "down") and (u in (0, W - 1) or v == H - 1):
            col = tone(col, -.16)
        return col
    return p


def ragged(base, depth=(1, 3, 0, 2, 4, 1, 0, 3, 2, 0, 1), top=False, ss=0):
    """recorta a barra em dentes de 2 px de largura (nas 4 faces laterais)."""
    def p(f, u, v, W, H):
        if f in ("up",):
            return base(f, u, v, W, H)
        d = depth[(u // 2 + ss + (3 if f == "south" else 0)) % len(depth)]
        d = min(d, max(0, H - 2))
        if f == "down":
            return base(f, u, v, W, H) if d == 0 else None
        if (not top and v >= H - d) or (top and v < d):
            return None
        col = base(f, u, v, W, H)
        if (not top and v == H - d - 1) or (top and v == d):
            col = tone(col, -.14)
        return col
    return p


def tufts(h, tip=None, ss=0):
    """pelagem longa: mechas verticais de 2 px com pontas desfiadas."""
    c = hexc(h)
    t = hexc(tip) if tip else tone(c, .2)

    def base(f, u, v, W, H):
        k = (u // 2 + ss) % 5
        col = tone(c, (0, -.18, .1, -.08, -.26)[k])
        w = (v + (u // 2) * 3) % 8
        if w in (5, 6):
            col = tone(col, -.2)
        elif w == 0:
            col = tone(t, -.06 * k)
        if f == "up":
            col = tone(col, .12)
        return col
    return ragged(base, (0, 3, 1, 5, 2, 4, 1), ss=ss)


def bone_p(h="d9cbaa", seed=0):
    c = hexc(h)

    def p(f, u, v, W, H):
        col = c
        if f == "up":
            col = tone(c, .22)
        elif f == "down":
            col = tone(c, -.34)
        elif v == 0:
            col = tone(c, .2)
        elif v == H - 1 and H > 2:
            col = tone(c, -.24)
        elif (u in (0, W - 1) and W > 3):
            col = tone(c, -.14)
        s = MOTTLE[(v // 2 + seed + 2) % 7][(u // 2 + seed * 7) % 16]
        if s == "1":
            col = tone(col, -.12)
        elif s == "2":
            col = tone(col, .1)
        return col
    return p


def horn(h="a89674"):
    """chifre anelado: aneis atravessam o comprimento (eixo y local)."""
    c = hexc(h)

    def p(f, u, v, W, H):
        col = tone(c, (.18, .03, -.04, -.3)[(v + 1) % 4])
        if f in ("up", "down"):
            col = tone(c, .2 if f == "up" else -.25)
        elif u == 0 and W > 2:
            col = tone(col, .1)
        elif u == W - 1 and W > 2:
            col = tone(col, -.2)
        return col
    return p


def flat1(h):
    c = hexc(h)
    return lambda f, u, v, W, H: tone(c, .14 if f == "up" else -.3 if f == "down" else 0)


def stains(base, spots, col="5e2a1c"):
    """manchas de curtume: lista de (u, v, w, h) em fracoes da face."""
    s = hexc(col)

    def p(f, u, v, W, H):
        out = base(f, u, v, W, H)
        if f in ("north", "south") and out is not None:
            x, y = (u // 2 * 2) / W, (v // 2 * 2) / H
            for i, (a, b, w, h) in enumerate(spots):
                if a <= x < a + w and b <= y < b + h:
                    return tone(s, (-.1, .06, -.02)[(u // 2 + v // 2 + i) % 3])
        return out
    return p


def dipped(skin, blood, start, seed=0):
    """braco tingido: pele em cima, tinta de curtume subindo em degraus 2x2."""
    a, b = mott(skin, .8, seed=seed), mott(blood, 1.0, seed=seed + 1)

    def p(f, u, v, W, H):
        if f == "up":
            return a(f, u, v, W, H) if start > 0 else b(f, u, v, W, H)
        if f == "down":
            return b(f, u, v, W, H)
        edge = H * start + (0, 3, -1, 2, -3, 1)[(u // 2 + seed + (2 if f in ("east", "west") else 0)) % 6]
        if (v // 2) * 2 >= edge:
            col = b(f, u, v, W, H)
            if (v // 2) * 2 >= H * start + 6:
                col = tone(col, -.12)
            return col
        if (v // 2) * 2 >= edge - 3 and (u // 2 + v // 2) % 2:
            return tone(b(f, u, v, W, H), .2)
        return a(f, u, v, W, H)
    return p


# ---------------------------------------------------------------- pecas
def seg_xy(m, bone, name, p0, p1, z, w, d, paint, ext=.5):
    """segmento no plano XY (chifres, orelhas): caixa em pe girada em z de p0 ate p1."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    ln = math.hypot(dx, dy)
    cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    ang = round(math.degrees(math.atan2(-dx, dy)), 1)
    m.box(bone, name, (cx - w / 2, cy - ln / 2 - ext, z - d / 2), (cx + w / 2, cy + ln / 2 + ext, z + d / 2),
          paint, rot=[0, 0, ang], pivot=[cx, cy, z])


def seg_yz(m, bone, name, p0, p1, x, w, d, paint, ext=.5):
    """segmento no plano YZ (pernas digitigradas, cauda): caixa em pe girada em x.
    p = (y, z); o paint ve v=0 no lado de p1."""
    dy, dz = p1[0] - p0[0], p1[1] - p0[1]
    if dy < 0:
        p0, p1, dy, dz = p1, p0, -dy, -dz
    ln = math.hypot(dy, dz)
    cy, cz = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    ang = round(math.degrees(math.atan2(dz, dy)), 1)
    m.box(bone, name, (x - w / 2, cy - ln / 2 - ext, cz - d / 2), (x + w / 2, cy + ln / 2 + ext, cz + d / 2),
          paint, rot=[ang, 0, 0], pivot=[x, cy, cz])


def skeleton(m, body, head, shoulder, sy, sz, hip, hy, hz):
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", body)
    m.bone("head", "body", head)
    m.bone("rightArm", "body", (-shoulder, sy, sz))
    m.bone("leftArm", "body", (shoulder, sy, sz))
    m.bone("rightLeg", "root", (-hip, hy, hz))
    m.bone("leftLeg", "root", (hip, hy, hz))


SIDES = (("r", -1, "rightArm", "rightLeg"), ("l", 1, "leftArm", "leftLeg"))


def bands(h, strap, at, period, seed=0):
    """couro com uma correia pintada perto do punho."""
    a, b = mott(h, seed=seed), mott(strap, .5)

    def p(f, u, v, W, H):
        if f not in ("up", "down") and H - at - 1 <= v < H - at + 1:
            return b(f, u, v, W, H)
        return a(f, u, v, W, H)
    return p


def fingers(h):
    """tres dedos num bloco: frestas recortadas na metade de baixo."""
    a = mott(h, .6)

    def p(f, u, v, W, H):
        if f in ("north", "south") and v >= 1 and u in (W // 3, 2 * W // 3):
            return None if v > H // 3 else tone(hexc(h), -.3)
        return a(f, u, v, W, H)
    return p


def side_box(m, bone, name, sx, a, b, y0, y1, z0, z1, paint, rot=None, pivot=None):
    """a/b = distancia do eixo central; sx escolhe o lado (rot y/z e pivot x espelhados)."""
    r = [rot[0], rot[1] * sx, rot[2] * sx] if rot else None
    p = [pivot[0] * sx, pivot[1], pivot[2]] if pivot else None
    m.box(bone, f"{name}_{'r' if sx < 0 else 'l'}", (min(a * sx, b * sx), y0, z0),
          (max(a * sx, b * sx), y1, z1), paint, r, p)


def write(m, stem, metals=(), splay=0):
    """como o write do santuario, mas cria o .bbmodel e aceita recorte (None)."""
    path = HERE / "npc" / f"{stem}.bbmodel"
    old = json.loads((HERE / "npc" / "npc_ventano_r0.bbmodel").read_text())
    uid = lambda *a: str(uuid.uuid5(uuid.NAMESPACE_URL, "/".join((stem,) + a)))
    rects = pack(m)
    color, glow = (Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0)) for _ in range(2))
    mer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 200, 255))
    elements, names = [], set()
    for i, c in enumerate(m.cubes):
        assert c["name"] not in names, c["name"]
        names.add(c["name"])
        faces = {}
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
                    color.putpixel((x + u, y + v), col + (255,))
                    if lit:
                        glow.putpixel((x + u, y + v), col + (255,))
                    metal = bool(metals) and c["name"].startswith(metals)
                    mer.putpixel((x + u, y + v), (150 if metal else 0, 255 if lit else 0,
                                                  100 if metal else 215, 255))
            faces[f] = {"uv": [x, y, x + w, y + h], "texture": 0}
        e = {"uuid": uid("cube", c["name"]), "name": c["name"], "type": "cube",
             "origin": c["pivot"] or m.bones[c["bone"]][1], "color": 0,
             "from": [round(n, 3) for n in c["frm"]], "to": [round(n, 3) for n in c["to"]],
             "box_uv": False, "faces": faces}
        if c["rot"]:
            if c["pivot"] is None:
                e["origin"] = [(a + b) / 2 for a, b in zip(c["frm"], c["to"])]
            e["rotation"] = c["rot"]
        elements.append(e)
    tmpl = old["groups"][0]
    groups = [dict(tmpl, uuid=uid("bone", n), name=n, origin=p) for n, (_, p) in m.bones.items()]

    def node(n):
        kids = [node(k) for k, (par, _) in m.bones.items() if par == n]
        kids += [uid("cube", c["name"]) for c in m.cubes if c["bone"] == n]
        return {"uuid": uid("bone", n), "isOpen": False, "children": kids}

    for g in groups:
        g["rotation"] = [0, 0, {"rightArm": splay, "leftArm": -splay}.get(g["name"], 0)]
    old.update(name=stem, model_identifier=f"geometry.fendas.{stem}", elements=elements, groups=groups,
               outliner=[node("root")], resolution={"width": SIZE, "height": SIZE}, visible_box=[3, 4, 1.5])
    for t, img, suffix in zip(old["textures"], (color, glow, mer), ("", "_glow", "_mer")):
        t.update(name=stem + suffix, uuid=uid("tex", suffix), width=SIZE, height=SIZE, uv_width=SIZE,
                 uv_height=SIZE, source=data_url(img))
        img.save(HERE / "textures" / f"{stem}{suffix}.png")
    path.write_text(json.dumps(old, indent=1))
    short = stem[len("npc_"):]
    (HERE / "npc" / f"{stem}.json").write_text(json.dumps({
        "entity": stem, "generator": "art_npcs", "geometry_identifier": f"geometry.fendas.{stem}",
        "animations": [], "textures": {"color": f"npc/{short}", "glow": f"npc/{short}_glow",
                                       "mer": f"npc/{short}_mer"}}, indent=2) + "\n")
    print(stem, "cubos:", len(elements), "altura do atlas usada:", max(y + h for _, y, _, h in rects.values()))


def painted(rows, pal, base, glow=""):
    return pixmap(rows, pal, glow=glow, base=base)


# ================================================================ r3 CURTIDORA
def curtidora():
    m = Model()
    skeleton(m, (0, 14, 1), (0, 28.5, -1.5), 6.2, 27.5, 0, 2.7, 14, .5)
    m.bone("tail", "body", (0, 14, 3))
    SKIN, FUR, FUR_D = "b98d76", "5e4434", "3b2a21"
    BLOOD, LEATHER, LEATHER_D, HIDE = "6a2420", "8b5630", "5f371f", "a96c40"
    BONE = "dccfae"

    # tronco: quadril, barriga, peito largo e corcova
    m.box("body", "quadril", (-4.6, 11.6, -2.4), (4.6, 16, 3.0), mott(FUR_D))
    m.box("body", "barriga", (-4.7, 15.4, -2.8), (4.7, 22.6, 3.2), mott(SKIN, seed=1))
    m.box("body", "peito", (-5.6, 22, -3.4), (5.6, 29, 3.4), mott(SKIN, seed=2))
    m.box("body", "corcova", (-4.4, 25, 2.6), (4.4, 29.8, 4.6), mott("a87c66", seed=3))
    m.pair(("body", "body"), "trapezio", (-5.4, 28.4, -2.0), (-2.6, 30.2, 3.6), mott(SKIN, seed=4),
           rot=[0, 0, 12], pivot=[-2.6, 29, 0])
    # juba curta da nuca ate o meio das costas
    m.box("body", "juba_nuca", (-3.4, 26.4, 3.0), (3.4, 31.4, 5.4), tufts("6e5444", "8c735c"))
    m.box("body", "juba_meio", (-2.2, 23.4, 3.8), (2.2, 27.4, 5.1), tufts(FUR_D, FUR, 2))
    m.pair(("body", "body"), "juba_ombro", (-6.3, 27.6, .4), (-4.0, 30.8, 3.6), tufts(FUR, None, 3),
           rot=[0, 0, 24], pivot=[-4.4, 29.6, 2])

    # avental de couro: peitilho, alcas, saia em dois andares
    apron = stains(mott(LEATHER, .9), [(.12, .08, .2, .22), (.62, .3, .24, .2), (.72, .5, .14, .3), (.24, .7, .14, .18)])
    skirt = stains(mott(LEATHER, .9, seed=2), [(.1, .12, .18, .25), (.55, .45, .2, .22), (.7, .08, .2, .2)])
    m.box("body", "av_peito", (-4.0, 18, -4.3), (4.0, 26.6, -3.3), apron)
    strap = mott(LEATHER_D, .6)
    m.pair(("body", "body"), "av_alca", (-4.0, 26.2, -4.0), (-2.6, 30.0, -3.2), strap)
    m.pair(("body", "body"), "av_alca_cima", (-4.0, 29.0, -3.6), (-2.6, 30.4, 3.8), strap)
    buck = painted(["gggg", "gwgg", "gggd", "gddd"], {"g": "8d9088", "w": "c4c8c0", "d": "4e5250"}, None)
    m.pair(("body", "body"), "av_fivela", (-3.8, 24.8, -4.75), (-2.2, 26.4, -4.2), buck)
    m.box("body", "av_saia", (-5.0, 10.6, -4.8), (5.0, 17.4, -3.5), skirt)
    m.box("body", "av_barra", (-4.8, 6.8, -4.9), (4.8, 11.0, -4.0),
          ragged(stains(mott(LEATHER, .9, seed=4), [(.2, .1, .2, .5), (.68, .3, .18, .4)]), (0, 1, 2, 0, 3, 1, 0, 2, 0, 1)))
    m.pair(("body", "body"), "av_lado", (-5.6, 9.6, -4.0), (-4.4, 16.4, .2), ragged(mott(LEATHER_D, .8), (0, 2, 1, 3)))
    m.box("body", "tanga_tras", (-4.4, 9.2, 2.6), (4.4, 16.0, 3.8), ragged(mott(FUR, 1.1, seed=5), (1, 3, 0, 2, 4)))
    # alcas cruzadas nas costas + cinta
    for n, a in (("a", 38), ("b", -38)):
        z = 4.55 if n == "a" else 4.75
        m.box("body", f"cruz_{n}", (-.8, 18.2, z - .5), (.8, 31.0, z + .25), strap, rot=[0, 0, a], pivot=[0, 24.6, z])
    m.pair(("body", "body"), "cruz_pino", (-4.5, 17.4, 4.7), (-3.0, 19.2, 5.3), buck)
    m.box("body", "cinta_tras", (-5.0, 17.8, 2.8), (5.0, 19.4, 5.0), strap)
    m.box("body", "no_cinta", (-1.0, 14.2, 4.4), (.4, 18.2, 5.2), ragged(strap, (0, 2, 1)))
    # cinto de ferramentas
    m.box("body", "cinto", (-5.6, 15.9, -5.1), (5.6, 18.0, 3.6), mott("744526", .6))
    steel = painted(["wggg", "ggdg", "gggd", "gggd", "dddd"], {"g": "969a92", "w": "d0d4cc", "d": "5a5f5c"}, None)
    wood = painted(["bb", "lb", "kk", "lb", "lb", "db"], {"b": "a97a48", "l": "c29660", "d": "6e4a2a", "k": "3a3c3a"}, None)
    m.box("body", "faca_a_cabo", (-4.4, 13.8, -5.6), (-3.2, 17.4, -5.0), wood)
    m.box("body", "faca_a", (-4.4, 10.8, -5.55), (-3.2, 14.0, -5.0), ragged(steel, (0, 2)))
    m.box("body", "raspa_cabo", (-2.6, 14.4, -5.7), (-1.4, 17.6, -5.1), wood)
    m.box("body", "raspa", (-3.2, 11.6, -5.7), (-1.0, 14.6, -5.1), steel)
    m.box("body", "pa_cabo", (1.4, 13.6, -5.7), (2.4, 18.2, -5.1), flat1("7c807a"))
    m.box("body", "pa", (.9, 9.8, -5.75), (3.1, 13.8, -5.1), steel)
    m.box("body", "furador", (3.7, 12.4, -5.6), (4.7, 18.4, -5.0), wood)

    # bracos: ombro nu, biceps, antebraco tingido, punho e dedos
    for s, sx, arm, _ in SIDES:
        d = 0 if sx < 0 else 3
        side_box(m, arm, "ombro", sx, 5.2, 10.0, 24.4, 29.6, -2.6, 2.8, mott(SKIN, seed=d))
        side_box(m, arm, "braco", sx, 6.2, 10.0, 20.2, 25.2, -2.2, 2.2, dipped(SKIN, BLOOD, 1.0, d))
        side_box(m, arm, "antebraco", sx, 6.4, 10.6, 14.6, 21.0, -2.7, 1.9, dipped(SKIN, BLOOD, .3, d + 1))
        side_box(m, arm, "punho", sx, 6.4, 10.0, 11.8, 15.0, -3.0, 1.4, mott("511c1c", 1.0, seed=d))
        side_box(m, arm, "dedos", sx, 6.7, 9.7, 10.6, 12.2, -3.2, -.6, painted(["kk.kk.", "......", "......"], {"k": "2c0e0e"}, mott("5c2420", .5)))
        side_box(m, arm, "polegar", sx, 5.7, 6.8, 11.4, 13.8, -3.3, -1.6, mott("5c2420", .5))
        side_box(m, arm, "pelo_ombro", sx, 8.4, 9.9, 25.4, 28.4, 0, 3.2, tufts(FUR, None, d))

    for c in m.cubes:
        if c["name"].rsplit("_", 1)[0] in ("antebraco", "punho", "dedos", "polegar"):
            sx = -1 if c["name"].endswith("_r") else 1
            c["rot"], c["pivot"] = [12, 0, 0], [8 * sx, 20.6, 0]

    # couro esticado na mao esquerda (x+ na folha): placa + abas recortadas
    hide = mott(HIDE, 1.1, shade=False, seed=3)
    la = "leftArm"
    m.box(la, "couro", (7.0, 3.8, -3.9), (12.4, 12.2, -3.2), stains(hide, [(.55, .15, .25, .2), (.15, .6, .2, .18)], "8a4a2a"))
    m.box(la, "couro_topo", (7.8, 11.9, -3.85), (11.4, 13.6, -3.25), ragged(hide, (2, 0, 1, 3), top=True))
    m.box(la, "couro_barra", (7.2, 1.9, -3.85), (12.2, 4.1, -3.25), ragged(mott("955c36", 1.0, shade=False), (0, 3, 1, 2, 0)))
    m.box(la, "couro_aba_a", (12.1, 9.0, -3.8), (13.4, 11.6, -3.3), hide)
    m.box(la, "couro_aba_b", (12.1, 3.0, -3.8), (13.2, 5.6, -3.3), hide)
    m.box(la, "couro_aba_c", (6.0, 3.4, -3.8), (7.3, 6.0, -3.3), hide)

    for c in m.cubes:
        if c["name"].startswith("couro"):
            c["frm"][2] -= 1.2
            c["to"][2] -= 1.2
            c["rot"], c["pivot"] = [0, 28, 0], [8.4, 12, -4.7]

    # pernas: coxa, calca verde escura, tornozelo, pata
    pants = mott("3d4438", .9)
    for s, sx, _, leg in SIDES:
        d = 0 if sx < 0 else 2
        side_box(m, leg, "coxa", sx, .6, 4.6, 8.6, 14.6, -2.2, 2.6, mott(FUR_D, seed=d))
        side_box(m, leg, "calca", sx, .4, 5.2, 4.8, 10.4, -2.6, 3.0, ragged(pants, (0, 1, 0, 2), ss=d))
        side_box(m, leg, "tornozelo", sx, 1.0, 4.6, 2.0, 6.0, -1.9, 2.5, mott("5a3426", seed=d))
        side_box(m, leg, "pata", sx, .7, 5.0, 0, 2.6, -3.0, 2.6, mott("6b2e26", .9, seed=d))
        side_box(m, leg, "dedos_pata", sx, .9, 4.8, 0, 1.6, -4.3, -2.8,
                 painted(["..k..k..", "..k..k..", "..k..k.."], {"k": "2a0f0d"}, flat1("6b2e26")))

    # cabeca: cranio de pelo, mascara de boi, focinho rosado, barba, orelhas e chifres
    h = "head"
    m.box(h, "cranio", (-4.0, 28.6, -5.4), (4.0, 36.4, 1.8), mott(FUR, seed=6))
    m.box(h, "nuca", (-3.6, 27.8, -1.0), (3.6, 34.6, 2.8), tufts("77604e", "95806a", 1))
    m.box(h, "tira_mascara", (-4.25, 32.6, -5.4), (4.25, 33.8, 3.0), mott(LEATHER_D, .6))
    mask = painted([
        "LLLLLLLLLLLLLLLL",
        "bbbbbbbbbbbbbbbb",
        "bbsbbbbbbbbbbsbb",
        "bkkkkbbbbbbkkkkb",
        "kkkkkkbbbbkkkkkk",
        "bkkAAkbbbbkAAkkb",
        "bbkkkbbssbbkkkbb",
        "sbbbbbbssbbbbbbs",
        "ddssbbbbbbbbssdd",
        "ddddsbsbbsbsdddd",
    ], {"L": "f2e8cc", "b": BONE, "s": "bfae8a", "d": "8d7c60", "k": "15100c", "A": "e0a030"}, None, glow="A")
    m.box(h, "mascara", (-4.1, 30.8, -6.6), (4.1, 36.0, -5.2), per(bone_p(BONE), north=mask))
    m.box(h, "testa", (-3.4, 35.2, -6.9), (3.4, 36.6, -4.8), bone_p(BONE, 2))
    m.pair((h, h), "osso_face", (-4.3, 29.4, -6.4), (-2.3, 31.2, -4.8), bone_p("cdbd98", 3))
    nose = painted(["bbbbbbbb", "bbbbbbbb", "bbbbbbbb", "bkbbbbkb"], {"b": BONE, "k": "3a281c"}, None)
    m.box(h, "focinho_osso", (-1.8, 29.8, -7.8), (1.8, 32.4, -6.0), per(bone_p(BONE, 1), north=nose))
    m.box(h, "boca", (-1.9, 28.0, -7.0), (1.9, 30.0, -5.2),
          painted(["pppppppp", "pmmmmmmp", "pppppppp", "qqqqqqqq"], {"p": "b9766e", "m": "5a2420", "q": "8e5450"}, mott("b9766e", .4)))
    m.box(h, "barba", (-3.0, 25.6, -5.8), (3.0, 29.4, -3.6), tufts(FUR_D, "5e4434", 4))
    for s, sx in (("r", -1), ("l", 1)):
        d = 0 if sx < 0 else 2
        side_box(m, h, "barba_lado", sx, 2.6, 4.4, 26.6, 31.0, -5.6, -2.6, tufts(FUR, None, d))
        side_box(m, h, "orelha", sx, 3.8, 6.4, 31.4, 33.8, -2.4, -1.0,
                 per(mott(FUR, .8), north=painted(["ffffff", "fppppp", "fppqqp", "ffpppf"], {"f": "7a5540", "p": "b06a62", "q": "8a453f"}, None)),
                 [0, 0, -14], [3.8, 32.6, -1.7])
        side_box(m, h, "orelha_ponta", sx, 6.0, 7.6, 31.8, 33.2, -2.2, -1.2, mott("9a625a", .6),
                 [0, 0, -14], [3.8, 32.6, -1.7])
        seg_xy(m, h, f"chifre_base_{s}", (2.4 * sx, 35.4), (5.4 * sx, 36.8), -1.6, 2.6, 2.6, horn("8f7b5c"), .5)
        seg_xy(m, h, f"chifre_meio_{s}", (5.3 * sx, 36.5), (6.2 * sx, 39.4), -1.6, 2.0, 2.0, horn("a8946e"), .4)
        seg_xy(m, h, f"chifre_ponta_{s}", (6.2 * sx, 39.3), (4.8 * sx, 41.0), -1.6, 1.3, 1.4, horn("c4b08a"), .35)
    m.box(h, "topete", (-2.6, 35.8, -4.2), (2.6, 37.2, 1.0), mott(FUR, seed=2))
    write(mirror(m), "npc_mudapele_r3", metals=("av_fivela", "faca_a", "raspa", "pa", "cruz_pino"), splay=5)


def spike(h, tip, seed=0):
    """mecha pontuda: recorte que afina para a ponta (v=0 em cima = ponta)."""
    c, t = hexc(h), hexc(tip)

    def p(f, u, v, W, H):
        if f == "down":
            return tone(c, -.3)
        if f == "up":
            return None
        k = 1 - v / max(1, H - 1)          # 1 na ponta
        lo = int(k * W * .5 + (.6 if (v + seed) % 3 == 0 else 0))
        hi = W - int(k * W * .35 + (.6 if (v + seed) % 4 == 1 else 0))
        if not lo <= u < max(hi, lo + 1):
            return None
        col = t if k > .6 else (tone(t, -.12) if k > .35 else c)
        return tone(col, -.18) if (u // 2 + seed) % 2 else col
    return p


# ================================================================ r4 RASTREADOR
def rastreador():
    m = Model()
    A, HIP = 30, (13.0, 2.4)

    def T(y, z):
        """ponto do tronco em pe -> posicao inclinada para a frente em torno do quadril."""
        a = math.radians(A)
        dy, dz = y - HIP[0], z - HIP[1]
        return round(HIP[0] + dy * math.cos(a) + dz * math.sin(a), 2), round(HIP[1] + dz * math.cos(a) - dy * math.sin(a), 2)

    sy, sz = T(23.0, .6)
    hy, hz = T(25.6, -.6)
    skeleton(m, (0, HIP[0], HIP[1]), (0, hy, hz + 1), 5.8, sy, sz, 2.7, 13.4, 2.2)
    m.bone("tail", "body", (0, 13.4, 4.2))
    FUR, FUR_D, FUR_L, BELLY = "755640", "523d2c", "a87f55", "927660"
    CLOTH, BONE, CLAW = "8a6038", "ddd0b2", "d3c29c"
    TORSO, ARM, ARM_IN = "583e2d", "9a7654", "a98a6c"       # ~25% de valor entre braco e tronco

    def tilt(name, x, y0, y1, z0, z1, paint, extra=0):
        m.box("body", name, (-x, y0, z0), (x, y1, z1), paint, rot=[-A - extra, 0, 0], pivot=[0, *HIP])

    # tronco inclinado: quadril, ventre, caixa do peito, peitoral claro
    m.box("body", "quadril", (-4.2, 11.2, .0), (4.2, 15.4, 5.0), mott(FUR_D))
    tilt("ventre", 3.8, 13.6, 19.6, -.4, 4.4, mott(TORSO, seed=1))
    tilt("peito", 5.2, 18.6, 25.4, -2.0, 4.8, mott(TORSO, seed=2))
    tilt("peitoral", 3.6, 19.6, 24.6, -2.8, -1.4, mott(BELLY, 1.1, seed=3))
    tilt("barriga", 2.4, 14.6, 20.0, -1.0, .4, mott(BELLY, 1.0, seed=4))
    tilt("corcova", 4.4, 20.4, 26.2, 3.8, 6.4, mott(FUR, seed=5))
    # juba em camadas, desfiada, caindo pelas costas
    tilt("juba_alta", 5.4, 22.6, 27.2, 4.8, 7.4, tufts("b59066", "d0ac7e"), 4)
    tilt("juba_media", 4.0, 19.4, 24.4, 6.0, 7.8, tufts("a57e56", "c49c6e", 2), 8)
    tilt("juba_baixa", 2.8, 16.0, 21.2, 5.6, 7.0, tufts("96704a", None, 4), 10)
    tilt("juba_espinha", 1.6, 13.6, 18.4, 4.6, 6.0, tufts(FUR_D, FUR, 1), 12)
    tilt("juba_crista", 2.6, 25.4, 28.4, 3.0, 6.6, tufts("8a6644", "b89066", 3), -6)
    for s, sx in (("r", -1), ("l", 1)):
        d = 0 if sx < 0 else 3
        side_box(m, "body", "juba_flanco", sx, 3.6, 6.2, 20.0, 26.4, 3.0, 6.6, tufts(FUR_D, FUR, d),
                 [-A - 6, 0, 0], [0, *HIP])
        side_box(m, "body", "juba_gola", sx, 2.4, 5.6, 20.6, 25.4, -2.9, -1.6, tufts(FUR_L, None, d + 1),
                 [-A, 0, 0], [0, *HIP])
    # mechas pontudas e desiguais: crista, costas e ombros quebram o contorno
    # (x, y e z no tronco em pe; phi = 0 aponta para cima, 90 para tras)
    for i, (x, y, z, w, ln, phi, rz) in enumerate((
            (-3.6, 26.4, 5.4, 2.4, 3.8, 18, 24), (-.6, 27.4, 4.6, 2.2, 4.6, 8, -6), (2.8, 26.0, 5.6, 2.6, 3.4, 34, -28),
            (-2.0, 23.6, 6.8, 2.4, 4.0, 62, 14), (2.0, 21.6, 6.8, 2.6, 3.2, 92, -18), (-.4, 18.4, 6.0, 2.2, 3.8, 112, 8),
            (-4.6, 24.6, 4.6, 2.4, 3.8, 20, 48), (4.8, 24.0, 4.6, 2.2, 4.4, 30, -46), (.8, 27.4, 1.8, 2.0, 2.8, -22, -14))):
        wy, wz = T(y, z - .5)
        m.box("body", f"mecha_{i}", (x - w / 2, wy, wz - .7), (x + w / 2, wy + ln, wz + .7),
              spike("8a6644", "cfa97a", i), rot=[phi - A, 0, rz], pivot=[x, wy, wz])
    # correia no peito com dente
    tilt("correia", 5.4, 19.0, 20.2, -3.0, 5.0, mott("5a3a22", .5))
    tilt("dente_cordao", .7, 16.8, 19.2, -3.5, -2.8, ragged(bone_p(BONE), (0, 2, 2)))

    # cinto e tanga desfiada
    m.box("body", "cinto", (-4.9, 13.0, -.7), (4.9, 15.0, 5.5), mott("66492c", .8))
    m.box("body", "cinto_fivela", (-1.2, 12.8, -1.3), (1.2, 15.0, -.6), bone_p("b9a67e", 4))
    m.box("body", "tanga_frente", (-2.2, 6.8, -1.4), (2.2, 13.4, -.4), ragged(mott(CLOTH, 1.2, seed=1), (1, 3, 0, 4, 2)),
          rot=[6, 0, 0], pivot=[0, 13.4, -.9])
    m.box("body", "tanga_tras", (-3.8, 6.0, 4.9), (3.8, 13.4, 5.8), ragged(mott(CLOTH, 1.2, seed=3), (2, 0, 4, 1, 3)),
          rot=[-12, 0, 0], pivot=[0, 13.4, 5.3])
    for s, sx in (("r", -1), ("l", 1)):
        d = 0 if sx < 0 else 3
        side_box(m, "body", "tanga_lado", sx, 3.4, 5.4, 7.6, 13.6, -.8, 4.6, ragged(mott("9c7044", 1.2, seed=d), (0, 3, 1, 4, 2), ss=d),
                 [0, 0, 6], [4.4, 13.6, 2])

    # cauda: tres gomos para baixo e para tras, ponta clara
    seg_yz(m, "tail", "cauda_a", (13.4, 4.4), (9.4, 8.6), 0, 3.0, 3.0, mott(FUR, seed=2), .8)
    seg_yz(m, "tail", "cauda_b", (9.6, 8.4), (6.6, 12.0), 0, 2.6, 2.6, mott(FUR_L, seed=4), .7)
    seg_yz(m, "tail", "cauda_c", (6.8, 11.8), (6.0, 15.4), 0, 1.7, 1.7, mott("b8a084", .7), .6)
    seg_yz(m, "tail", "cauda_pelo", (11.4, 7.0), (7.8, 11.2), 0, 3.6, 3.8, tufts(FUR_D, FUR_L, 2), 0)

    # bracos longos: ombro peludo, braco, antebraco para a frente, mao com garras
    for s, sx, arm, _ in SIDES:
        d = 0 if sx < 0 else 3
        side_box(m, arm, "ombro", sx, 4.8, 8.8, sy - 3.0, sy + 2.2, sz - 2.4, sz + 2.6, mott(ARM, seed=d))
        side_box(m, arm, "ombro_pelo", sx, 5.0, 9.5, sy - 2.2, sy + 2.9, sz - 2.8, sz + 3.0, tufts("b08a62", "d0ac7e", d))
        seg_yz(m, arm, f"braco_{s}", (sy - 2.0, sz), (sy - 8.0, sz + 1.2), 7.8 * sx, 2.9, 3.0, mott(ARM_IN, seed=d), .6)
        seg_yz(m, arm, f"antebraco_{s}", (sy - 7.6, sz + 1.2), (sy - 12.0, sz - 2.4), 8.4 * sx, 3.4, 3.4, mott(ARM, seed=d + 1), .6)
        side_box(m, arm, "cotovelo", sx, 7.4, 9.4, sy - 9.0, sy - 5.6, sz + 1.8, sz + 4.2, tufts(FUR_D, None, d))
        ky, kz = sy - 12.4, sz - 2.8
        side_box(m, arm, "mao", sx, 6.7, 10.1, ky - 2.2, ky + .8, kz - 1.8, kz + 1.4, mott("a5846a", .7, seed=d))
        for n, a in enumerate((6.7, 7.95, 9.2)):
            side_box(m, arm, f"dedo{n}", sx, a, a + .9, ky - 4.0, ky - 1.8, kz - 1.9, kz - .5, mott("6d5244", .5))
            side_box(m, arm, f"garra{n}", sx, a + .1, a + .8, ky - 5.2, ky - 3.8, kz - 2.3, kz - 1.2, bone_p(CLAW, n))

    # pernas digitigradas: coxa para a frente, canela para tras, pe em pe, pata
    for s, sx, _, leg in SIDES:
        d = 0 if sx < 0 else 3
        x = 3.5 * sx
        seg_yz(m, leg, f"coxa_{s}", (13.4, 2.4), (8.2, -1.0), x, 3.6, 4.0, mott(FUR, seed=d), .8)
        seg_yz(m, leg, f"canela_{s}", (8.4, -1.0), (4.0, 3.0), x, 2.8, 2.8, mott(FUR_D, seed=d + 1), .7)
        seg_yz(m, leg, f"jarrete_{s}", (4.2, 3.0), (1.2, 1.2), x, 2.3, 2.3, mott(BELLY, seed=d), .6)
        side_box(m, leg, "pata", sx, 1.6, 5.6, 0, 2.0, -2.2, 2.6, mott("8a6b55", .8, seed=d))
        side_box(m, leg, "unhas", sx, 1.8, 5.4, 0, 1.2, -3.4, -2.0,
                 painted(["c.cc.cc.", "c.cc.cc."], {"c": CLAW}, flat1("3a2a20")))

    # cabeca baixa e projetada: cranio-mascara, mandibula aberta com presas
    h = "head"
    y0, z0 = hy - 1.2, hz - 1.0          # base / face do cranio
    m.box(h, "pescoco", (-2.4, y0 - 2.4, z0 - 1.6), (2.4, y0 + 2.8, z0 + 4.2), mott(FUR_D, seed=2))
    m.box(h, "cranio", (-4.0, y0, z0 - 4.6), (4.0, y0 + 7.0, z0 + 1.0), mott(FUR, seed=6))
    f = z0 - 4.6
    mask = painted([
        "ssbbbbLLLLbbbbss",
        "bbbbbbbbbdbbbbbb",
        "ddsbbbbbbbdbbsdd",
        "kkkkddbbbbddkkkk",
        "kkkkkbbbbbbkkkkk",
        "bkkAAkbbbbkAAkkb",
        "bbkkkbbssbbkkkbb",
        "sbbbbbssssbbbbbs",
    ], {"L": "f4ead0", "b": BONE, "s": "bba882", "d": "8d7a5c", "k": "140e0a", "A": "ffb028"}, None, glow="A")
    m.box(h, "mascara", (-4.0, y0 + 2.8, f - 1.0), (4.0, y0 + 7.0, f + .2), per(bone_p(BONE), north=mask))
    for s, sx in (("r", -1), ("l", 1)):
        side_box(m, h, "sobrancelha", sx, .3, 3.9, y0 + 5.8, y0 + 7.0, f - 1.5, f - .6, bone_p("b9a67f", 3),
                 [0, 0, 16], [.3, y0 + 6.2, f - 1])
    snout = painted(["bbbbbbbb", "bkkkkkkb", "bbkkkkbb", "sbbkkbbs", "tstsstst"],
                    {"b": BONE, "s": "bba882", "k": "1c120e", "t": "f6efdc"}, None)
    m.box(h, "focinho", (-2.1, y0 + 2.0, f - 4.2), (2.1, y0 + 4.6, f - .8), per(bone_p(BONE, 1), north=snout))
    fangs = painted(["wwwwww", "w.ww.w", "w....w", "......"], {"w": "f6efdc"}, None)
    teeth_hi = lambda ff, u, v, W, H: fangs(ff, u, v, W, H) if fangs.__name__ else None

    def teeth(rows):
        def p(ff, u, v, W, H):
            ch = rows[min(v * len(rows) // H, len(rows) - 1)]
            ch = ch[min(u * len(ch) // W, len(ch) - 1)]
            return None if ch == "." else hexc("f4ecd6")
        return p
    m.box(h, "dentes_cima", (-2.0, y0 + .7, f - 4.1), (2.0, y0 + 2.1, f - 3.5), teeth(["wwwwwwww", "ww.ww.ww", "w......w"]))
    throat = painted(["rrrrrr", "rmmmmr", "rmttmr", "rrttrr"], {"r": "7a2420", "m": "3c0e0e", "t": "b4544e"}, None)
    m.box(h, "goela", (-2.2, y0 - 1.0, f - .8), (2.2, y0 + 2.4, f + .2), per(flat1("5a1a18"), north=throat))
    m.box(h, "mandibula", (-2.0, y0 - 2.2, f - 3.6), (2.0, y0 - .6, f + .4),
          per(mott(FUR_L, .6), up=flat1("8a2c28"), north=painted(["gggggggg", "ffffffff", "ffffffff"], {"g": "8a2c28", "f": "b08c68"}, None)))
    m.box(h, "dentes_baixo", (-1.9, y0 - .7, f - 3.5), (1.9, y0 + .4, f - 3.0), teeth(["w......w", "ww.ww.ww"]))
    for s, sx in (("r", -1), ("l", 1)):
        d = 0 if sx < 0 else 2
        side_box(m, h, "bochecha", sx, 2.0, 4.8, y0 - .8, y0 + 3.4, f - .6, f + 3.0, tufts(FUR_L, "b89066", d))
        side_box(m, h, "orelha", sx, 3.6, 6.4, y0 + 4.0, y0 + 7.0, f + 2.0, f + 3.4,
                 per(mott(FUR, .8), north=painted(["ffffff", "fppppf", "fpqqpf", "fppppf", "fffpff", "ffffff"],
                                                 {"f": "7a5a41", "p": "bd756c", "q": "8a453f"}, None)),
                 [0, 0, 20], [3.8, y0 + 4.4, f + 2.6])
        side_box(m, h, "orelha_ponta", sx, 5.6, 7.2, y0 + 6.6, y0 + 8.4, f + 2.2, f + 3.2, mott(FUR_D, .7),
                 [0, 0, 20], [3.8, y0 + 4.4, f + 2.6])
        top = y0 + 6.6
        seg_xy(m, h, f"chifre_base_{s}", (2.2 * sx, top), (3.8 * sx, top + 2.6), f + 2.8, 2.5, 2.5, horn("75664c"), .5)
        seg_xy(m, h, f"chifre_meio_{s}", (3.7 * sx, top + 2.4), (3.4 * sx, top + 5.0), f + 4.0, 1.9, 1.9, horn("8d7c5c"), .4)
        seg_xy(m, h, f"chifre_ponta_{s}", (3.4 * sx, top + 4.8), (1.9 * sx, top + 6.2), f + 5.0, 1.2, 1.3, horn("ab9a78"), .35)
    m.box(h, "topete", (-2.4, y0 + 6.4, f + .8), (2.4, y0 + 8.0, z0 + 1.6), tufts(FUR_L, None, 1))
    write(mirror(m), "npc_mudapele_r4", splay=9)


# ================================================================ r5 GUARDA
def guarda():
    m = Model()
    skeleton(m, (0, 18, 1), (0, 33, -1.5), 7.6, 32, 0, 3.4, 18, 1)
    m.bone("tail", "body", (0, 18, 4))
    HIDE, HIDE_D, PELT, BONE, BONE_D = "55392b", "3f2b21", "7a6342", "dacdae", "bfae8c"

    # tronco em V, curvado: quadril estreito, abdomen, peito largo, dorso alto
    m.box("body", "quadril", (-4.8, 15.0, -2.4), (4.8, 20.4, 3.2), mott(HIDE_D))
    m.box("body", "abdomen", (-4.6, 19.8, -2.6), (4.6, 24.6, 3.4), mott(HIDE, seed=1))
    m.box("body", "peito", (-6.6, 24.0, -3.6), (6.6, 33.0, 3.8), mott(HIDE, seed=2))
    m.box("body", "dorso", (-5.6, 27.0, 3.0), (5.6, 34.2, 5.4), mott(HIDE_D, seed=3))
    # estola de pelo sobre os ombros e peito
    m.box("body", "gola", (-6.0, 30.6, -4.6), (6.0, 34.4, 1.0), tufts(PELT, "96805a"))
    m.box("body", "gola_bico", (-2.6, 27.0, -4.7), (2.6, 31.2, -3.4), tufts("665033", PELT, 3))
    # juba espetada nas costas
    m.box("body", "juba_alta", (-5.0, 30.4, 3.6), (5.0, 36.0, 6.8), tufts("5a4130", PELT, 1))
    m.box("body", "juba_meio", (-3.6, 26.8, 5.0), (3.6, 32.0, 6.6), tufts("43301f", "5a4130", 4), rot=[-14, 0, 0], pivot=[0, 32, 5.4])
    # mechas de pelo em alturas e saliencias diferentes: o perfil das costas deixa de ser reto
    for i, (x, y, z, w, ln, rx, rz) in enumerate((
            (-3.0, 34.2, 5.6, 2.6, 4.0, 44, 16), (2.2, 33.0, 6.0, 2.4, 4.8, 62, -14), (-3.4, 29.4, 6.2, 2.4, 4.2, 112, 16),
            (1.2, 28.4, 6.0, 2.8, 4.6, 134, -8))):
        m.box("body", f"mecha_{i}", (x - w / 2, y, z - .7), (x + w / 2, y + ln, z + .7),
              spike("5a4130", "9a8260", i), rot=[rx, 0, rz], pivot=[x, y, z])
    # costelas de osso na frente e atras, coluna de vertebras
    for i, (y, x1) in enumerate(((27.6, 6.9), (25.2, 6.4), (22.8, 5.6))):
        z = -4.6 if i < 2 else -3.6
        m.pair(("body", "body"), f"costela{i}", (-x1, y, z), (-1.4, y + 1.4, z + 1.4), bone_p(BONE, i),
               rot=[0, 0, -7], pivot=[-1.4, y + .7, z])
        zb = 5.6 if i < 2 else 3.4
        m.pair(("body", "body"), f"costela_tras{i}", (-x1 + .6, y - .4, zb - .8), (-1.0, y + .9, zb + .6), bone_p(BONE_D, i + 2),
               rot=[0, 0, -12], pivot=[-1.0, y + .2, zb])
    for i, y in enumerate((23.0, 25.4, 27.8)):
        m.box("body", f"vertebra{i}", (-1.1, y, 3.2 if i < 1 else 5.8), (1.1, y + 1.6, 7.4), bone_p(BONE, i))
    # cinto, tanga de pele com losango, abas
    m.box("body", "cinto", (-5.4, 18.6, -3.4), (5.4, 21.0, 4.0), mott("80532f", .7))
    emblem = painted(["bbbbbbbbbb", "bsbbbbbbsb", "bbbbssbbbb", ".bbsppsbb.", "..bbssbb..", "...bbbb...", "....bb....", "...."
                      "......"], {"b": "c7b690", "s": "8f7c58", "p": "6a5538"}, ragged(mott(PELT), (0,)))
    m.box("body", "tanga_broche", (-3.0, 15.8, -4.2), (3.0, 20.0, -3.2), per(mott(PELT), north=emblem))
    m.box("body", "tanga_frente", (-2.8, 8.6, -3.8), (2.8, 16.4, -2.8), ragged(mott(PELT, 1.2, seed=2), (4, 2, 0, 3, 5)))
    m.box("body", "tanga_tras", (-4.2, 9.0, 3.2), (4.2, 19.0, 4.4), ragged(mott("665033", 1.2, seed=4), (2, 0, 4, 1, 3)))
    for s, sx in (("r", -1), ("l", 1)):
        d = 0 if sx < 0 else 3
        side_box(m, "body", "tanga_lado", sx, 3.6, 5.8, 10.8, 19.4, -3.0, 2.8, ragged(mott("6e5838", 1.2, seed=d), (0, 4, 1, 3, 2), ss=d),
                 [0, 0, 7], [4.6, 19.4, 0])

    # bracos: ombreira de cranio, braceletes de osso, mao com tres garras curvas
    def plate(h, seed=0):
        """placa de osso: aresta clara em cima, nervura central, sombra funda na barra em bicos."""
        c = hexc(h)

        def p(f, u, v, W, H):
            if f == "up":
                return tone(c, .24 if 0 < u < W - 1 else .05)
            if f == "down":
                return tone(c, -.45)
            cut = 1 if H > 3 and W > 4 and u in (0, W - 1) else 0      # so os cantos de baixo arredondados
            if v >= H - cut:
                return None
            if v >= H - cut - 1:
                return tone(c, -.46)
            if v == 0:
                return tone(c, .26)
            if v >= H - cut - 2 and H > 4:
                return tone(c, -.2)
            col = tone(c, .08 if v < H * .4 else -.08)
            if u == W // 2 and W > 4:
                col = tone(col, .16)
            elif u == W // 2 + 1 and W > 4:
                col = tone(col, -.18)
            return col
        return p
    for s, sx, arm, _ in SIDES:
        d = 0 if sx < 0 else 3
        side_box(m, arm, "ombro", sx, 6.2, 10.6, 27.6, 33.0, -2.8, 3.0, mott(HIDE, seed=d))
        # tres placas sobrepostas, cada uma mais larga e caida que a de cima
        for n, (xa, xb, ya, yb, hz, col, ang) in enumerate((
                (6.2, 10.4, 33.0, 35.6, 2.8, "e6dabc", -10), (7.0, 12.2, 30.8, 33.8, 3.8, "dacdae", -20),
                (8.6, 13.4, 28.4, 31.6, 3.3, "c6b591", -30))):
            side_box(m, arm, f"ombreira{n}", sx, xa, xb, ya, yb, -hz - .2, hz, plate(col, n + d),
                     [0, 0, ang], [xa, yb, 0])
        side_box(m, arm, "braco", sx, 7.4, 11.0, 22.8, 28.6, -2.2, 2.2, mott(HIDE, seed=d + 1))
        side_box(m, arm, "antebraco", sx, 7.8, 12.4, 17.4, 23.8, -2.8, 2.2, bands(HIDE_D, "80532f", 5, 6, seed=d))
        side_box(m, arm, "bracadeira", sx, 11.2, 13.2, 17.8, 25.0, -2.4, 1.8, ragged(bone_p(BONE, d + 1), (0, 2, 0, 1)))
        side_box(m, arm, "mao", sx, 8.0, 12.4, 14.6, 17.8, -3.2, 1.4, mott("5e4a3c", .8, seed=d))
        side_box(m, arm, "dedos", sx, 8.0, 12.3, 12.4, 15.0, -3.3, -1.5, fingers("4a382c"))
        for n, a in enumerate((8.0, 9.55, 11.1)):
            side_box(m, arm, f"garra{n}", sx, a + .15, a + 1.05, 10.4, 12.8, -3.9, -2.6, bone_p(BONE, n),
                     [18, 0, 0], [a, 12.6, -2.6])

    # pernas: coxa grossa, joelheira de cranio, canela recuada, pata com garras
    for s, sx, _, leg in SIDES:
        d = 0 if sx < 0 else 3
        x = 3.6 * sx
        seg_yz(m, leg, f"coxa_{s}", (18.0, 1.0), (10.6, -.8), x, 4.8, 5.0, mott(HIDE, seed=d), .8)
        seg_yz(m, leg, f"canela_{s}", (10.8, -.8), (4.6, 2.4), x, 3.8, 4.0, mott(HIDE_D, seed=d + 1), .8)
        seg_yz(m, leg, f"jarrete_{s}", (4.8, 2.4), (1.4, .8), x, 3.4, 3.4, mott(HIDE, seed=d), .6)
        side_box(m, leg, "joelheira_a", sx, 2.0, 5.4, 11.0, 13.8, -4.3, -2.6, plate("e6dabc", d), [-14, 0, 0], [3.6, 12.4, -3.4])
        side_box(m, leg, "joelheira_b", sx, 1.5, 5.9, 8.2, 11.6, -4.9, -2.8, plate("cdbd99", d + 1), [8, 0, 0], [3.6, 10.0, -3.8])
        side_box(m, leg, "pata", sx, 1.2, 6.0, 0, 2.4, -2.6, 2.8, mott("4a2f26", .8, seed=d))
        for n, a in enumerate((1.2, 2.95, 4.7)):
            side_box(m, leg, f"unha{n}", sx, a, a + 1.3, 0, 1.4, -4.6, -2.4, bone_p(BONE, n))

    # cabeca: cranio longo com queixo, pelagem em volta, chifres grandes simetricos
    h = "head"
    m.box(h, "cranio", (-4.4, 31.4, -5.6), (4.4, 39.6, 2.0), mott(HIDE_D, seed=6))
    m.box(h, "capuz_pelo", (-4.9, 30.4, -3.6), (4.9, 38.4, 2.8), tufts("665033", PELT, 2))
    mask = painted([
        "LLLLLLLLLLLLLLLL",
        "bbbbbbbbbbbbbbbb",
        "bsbbbbbssbbbbbsb",
        "bbbbbbbssbbbbbbb",
        "bkkkkkbbbbkkkkkb",
        "bkkRRkbbbbkRRkkb",
        "bbkkkbbbbbbkkkbb",
        "sbbbbbbssbbbbbbs",
        "ssbbbbbbbbbbbbss",
        "dssbbbbbbbbbbssd",
    ], {"L": "f4ead2", "b": BONE, "s": BONE_D, "d": "8d7c60", "k": "150d0a", "R": "e83a30"}, None, glow="R")
    m.box(h, "mascara", (-4.0, 33.4, -6.9), (4.0, 38.6, -5.4), per(bone_p(BONE), north=mask))
    m.box(h, "testa", (-2.8, 38.0, -6.6), (2.8, 40.4, -4.4), bone_p(BONE, 2))
    nose = painted(["bbbbbb", "bkkkkb", "bbkkbb", "sbssbs", "s.ss.s"], {"b": BONE, "s": BONE_D, "k": "1c110c"}, bone_p(BONE))
    m.box(h, "focinho", (-2.2, 30.4, -8.0), (2.2, 34.4, -5.8), per(bone_p(BONE, 1), north=nose))
    m.pair((h, h), "presa", (-2.5, 28.2, -7.4), (-1.3, 31.0, -6.2), ragged(bone_p(BONE, 3), (2, 0)))
    m.box(h, "queixo_pelo", (-2.0, 27.2, -6.2), (2.0, 31.0, -4.2), tufts("665033", PELT, 4))
    for s, sx in (("r", -1), ("l", 1)):
        d = 0 if sx < 0 else 2
        side_box(m, h, "costeleta", sx, 3.6, 5.6, 29.6, 36.0, -5.0, -1.0, tufts(PELT, "96805a", d))
        side_box(m, h, "orelha", sx, 4.2, 6.8, 35.0, 36.8, -2.0, -.6, mott("6a3a32", .8), [0, 0, -18], [4.4, 36, -1.3])
        seg_xy(m, h, f"chifre_a_{s}", (2.8 * sx, 38.4), (6.6 * sx, 39.8), -3.0, 3.4, 3.4, horn("a69470"), .6)
        seg_xy(m, h, f"chifre_b_{s}", (6.4 * sx, 39.5), (8.2 * sx, 43.0), -2.0, 2.7, 2.7, horn("bdab86"), .6)
        seg_xy(m, h, f"chifre_c_{s}", (8.2 * sx, 42.8), (7.4 * sx, 46.0), -.5, 2.0, 2.0, horn("d0bf9a"), .5)
        seg_xy(m, h, f"chifre_d_{s}", (7.4 * sx, 45.9), (5.6 * sx, 47.4), .8, 1.3, 1.4, horn("e0d2b0"), .4)
    # curvatura: tronco alto, bracos e cabeca avancam; o quadril fica atras
    def forward(c, dz):
        c["frm"][2] -= dz
        c["to"][2] -= dz
        if c["pivot"]:
            c["pivot"] = [c["pivot"][0], c["pivot"][1], c["pivot"][2] - dz]
    for c in m.cubes:
        if c["bone"] == "head":
            forward(c, 3.0)
        elif c["bone"] in ("rightArm", "leftArm"):
            forward(c, 1.2)
        elif c["bone"] == "body" and c["frm"][1] >= 22:
            forward(c, 1.4)
    for n in ("head", "rightArm", "leftArm"):
        par, (x, y, z) = m.bones[n]
        m.bones[n] = (par, [x, y, z - (3.0 if n == "head" else 1.2)])
    write(mirror(m), "npc_mudapele_r5", splay=6)


if __name__ == "__main__":
    curtidora()
    rastreador()
    guarda()
