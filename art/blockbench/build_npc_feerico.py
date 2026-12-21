#!/usr/bin/env python3
"""Fonte dos NPCs Feericos r0 (mercador), r1 (mestre) e r5 (guarda), seguindo as figuras 1, 2 e 6 de
docs/concept/ref_raw/feerico_lineup_1.webp (a imagem vale mais que o texto).

Mesma escala/pintura dos Herdeiros e Ventanos (2 px por unidade, atlas 256). O jogo aplica
minecraft:scale 0.66 aos Feericos, entao o modelo e' feito em escala cheia.
Desenho em "coordenadas de quem olha" (-X = esquerda da figura na tela, frente = -Z); no fim
espelhar() passa para o Blockbench, onde rightArm fica em +X.
Asas: placas finas com recorte por alpha 0/255 (o NPC usa entity_alphatest: sem meia transparencia).
Rodar: /usr/bin/python3 art/blockbench/build_npc_feerico.py
"""
import json
import uuid

from PIL import Image

from build_npc_santuario import (FACES, HERE, SIZE, Model, cloth, data_url, flat, hair, hexc, leather,
                                 metal, pack, per, pixmap, tone, wood, worn, _band)

LEGS = ("rightLeg", "leftLeg")


# ---------------------------------------------------------------- pinceis
def stained(h, moss, amount=1.0, ragged=False):
    """pano com dobras e manchas de musgo que sobem da barra."""
    base, m = worn(cloth(h), -.16, .08), hexc(moss)
    drip = (5, 4, 2, 0, 1, 3, 6, 4, 1, 0, 0, 2, 3)

    def p(f, u, v, W, H):
        col = base(f, u, v, W, H)
        if f in ("up", "down"):
            return col
        d = drip[(u + 4 * (f == "south") + 7 * (f == "east")) % 13] * amount
        if v >= H - d:
            col = tone(m, .1 if v == int(H - d) + 1 else (-.2 if u % 3 == 0 else -.04))
        if ragged and v >= H - 2 and (u * 5 + 1) % 7 < 3:
            col = tone(col, -.4)
        return col
    return p


def rows_spots(h, spot, spots, step=(15, 9), under=None):
    """chapeu de cogumelo: banda de tom + pintas quadradas (posicoes fixas)."""
    c, s = hexc(h), hexc(spot)

    def p(f, u, v, W, H):
        if f == "down" and under:
            return under(f, u, v, W, H)
        col = _band(c, f, u, v, W, H, outline=False)
        if f == "up":
            col = tone(c, .04)
        elif f != "down":
            col = tone(c, .12) if v == 0 else (tone(c, -.3) if v == H - 1 else col)
        x = (u + {"south": 5, "east": 9, "west": 2}.get(f, 0)) % step[0]
        y = v % step[1]
        for sx, sy, sw, sh in spots:
            if sx <= x < sx + sw and sy <= y < sy + sh:
                return tone(s, .0 if y == sy else -.14)
        return col
    return p


def gills(h, line):
    """lamelas: raios partindo do centro (embaixo) e riscos verticais na borda."""
    c, l = hexc(h), hexc(line)

    def p(f, u, v, W, H):
        if f in ("up", "down"):
            x, y = u - (W - 1) / 2, v - (H - 1) / 2
            import math
            k = int((math.atan2(y, x) + math.pi) * 7) % 2
            return tone(l if k else c, -.06)
        return l if u % 3 == 0 else tone(c, .1 if v == 0 else -.08)
    return p


def web(base="58406a", line="d4d0de", mist="7a6c8a", phase=0):
    """teia sobre o vestido: fios claros radiais/aneis, vaos meio escuros (translucidez pintada)."""
    b, l, m = hexc(base), hexc(line), hexc(mist)

    def p(f, u, v, W, H):
        a = u + phase + 3 * (f == "south")
        x, y = a % 12 - 6, v % 12 - 6
        r = abs(x) + abs(y)
        col = m if (u // 3 + v // 3) % 3 == 0 else b
        if x == 0 or y == 0 or abs(x) == abs(y):
            col = tone(l, -.1)
        if r == 5 or (r == 9 and (abs(x) > 2 and abs(y) > 2)):
            col = tone(l, -.16)
        if f not in ("up", "down") and v == H - 1:
            col = tone(l, -.05) if u % 3 == 0 else tone(b, -.2)
        if f == "down":
            col = tone(col, -.2)
        return col
    return p


def scales(h):
    """cupula de bolota: escamas em losango com borda escura e ponta clara."""
    c = hexc(h)

    def p(f, u, v, W, H):
        row = v // 3
        x, y = (u + 2 * (row % 2)) % 4, v % 3
        col = tone(c, .06)
        if y == 0:
            col = tone(c, .28 if x in (1, 2) else -.04)
        if y == 2:
            col = tone(c, -.34 if x in (0, 3) else -.14)
        elif x == 0:
            col = tone(c, -.28)
        if f == "down":
            col = tone(col, -.3)
        return col
    return p


def bark(h, moss="7c8a48", edge=True):
    """placa de casca/musgo: filete claro, borda escura, manchas de liquen."""
    c, m = hexc(h), hexc(moss)
    spots = {(1, 2), (2, 2), (2, 3), (7, 6), (8, 6), (8, 7), (4, 9), (5, 9), (10, 1)}

    def p(f, u, v, W, H):
        col = _band(c, f, u, v, W, H, outline=False)
        if ((u + 4 * (f == "south") + 2 * (f == "east")) % 11, v % 11) in spots:
            col = tone(m, .04 if v % 2 else -.12)
        if W > 2 and H > 2 and f not in ("up", "down"):
            if edge and v == 0:
                col = tone(col, .3)
            elif v == H - 1 or u in (0, W - 1):
                col = tone(c, -.42)
        return col
    return p


def thorn_wood(h):
    base = wood(h)
    return lambda f, u, v, W, H: tone(base(f, u, v, W, H), .14) if (u == 0 and v % 5 < 2) else base(f, u, v, W, H)


def wing(pts, veins, side, tip="d6f6f4", root="8cc4d0", line="4e8c9e"):
    """asa recortada. pts/veins em (t = raiz->ponta, s = cima->baixo); side -1 esquerda, +1 direita."""
    tipc, rootc, lc = hexc(tip), hexc(root), hexc(line)

    def inside(t, s):
        hit = False
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            if (y0 > s) != (y1 > s) and t < x0 + (s - y0) * (x1 - x0) / (y1 - y0):
                hit = not hit
        return hit

    def p(f, u, v, W, H):
        if f not in ("north", "south"):
            return None
        # u=0 no norte e' a esquerda de quem olha de frente; no sul, a direita
        k = u if f == "north" else W - 1 - u
        t_of = lambda k: (W - 1 - k + .5) / W if side < 0 else (k + .5) / W
        s_of = lambda v: (v + .5) / H
        t, s = t_of(k), s_of(v)
        if not inside(t, s):
            return None
        if any(not inside(t_of(k + i), s_of(v + j)) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            return tone(lc, .05), False
        col = tone(rootc, .1) if t < .3 else (tone(rootc, .45) if t < .62 else tipc)
        if (u * 3 + v * 5) % 17 == 0:
            col = tone(col, .5)
        for (ax, ay), (bx, by) in veins:
            px, py, dx, dy = (t - ax) * W, (s - ay) * H, (bx - ax) * W, (by - ay) * H
            q = max(0, min(1, (px * dx + py * dy) / (dx * dx + dy * dy)))
            if (px - q * dx) ** 2 + (py - q * dy) ** 2 < .34:
                return tone(lc, .3), True
        return col
    return p


UPPER = [(0, .66), (.2, .36), (.5, .12), (.74, 0), (.93, .03), (1, .18), (.95, .42), (.74, .64), (.42, .82), (0, .94)]
UPPER_V = [((0, .8), (.92, .12)), ((.3, .6), (.62, .16)), ((.3, .6), (.9, .45)), ((0, .84), (.6, .72))]
LOWER = [(0, .06), (.45, .02), (.78, .16), (.98, .46), (1, .72), (.84, .96), (.6, 1), (.34, .76), (0, .42)]
LOWER_V = [((0, .2), (.94, .7)), ((.3, .34), (.82, .28)), ((.34, .38), (.66, .92))]


# ---------------------------------------------------------------- pecas comuns
def skeleton(m):
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 22.5, 0))
    m.bone("head", "body", (0, 23, 0))
    m.bone("rightArm", "body", (-5.5, 21, 0))
    m.bone("leftArm", "body", (5.5, 21, 0))
    m.bone("rightLeg", "root", (-2.2, 11, 0))
    m.bone("leftLeg", "root", (2.2, 11, 0))


def espelhar(m):
    """+X do Blockbench = esquerda de quem olha de frente (lado direito do personagem)."""
    for c in m.cubes:
        c["frm"][0], c["to"][0] = -c["to"][0], -c["frm"][0]
        if c["rot"]:
            c["rot"] = [c["rot"][0], -c["rot"][1], -c["rot"][2]]
        if c["pivot"]:
            c["pivot"] = [-c["pivot"][0], c["pivot"][1], c["pivot"][2]]
        inner = c["paint"]
        c["paint"] = (lambda q: lambda f, u, v, W, H: q({"east": "west", "west": "east"}.get(f, f), u, v, W, H))(inner)
    for n, (par, piv) in list(m.bones.items()):
        m.bones[n] = (par, [-piv[0], piv[1], piv[2]])


def disc(m, bone, name, w, d, y0, y1, paint, cz=0.0, cx=0.0):
    """degrau arredondado: duas caixas cruzadas (planta octogonal)."""
    cut = max(1.2, round(min(w, d) * .11, 1))
    m.box(bone, name + "_a", (cx - w / 2, y0, cz - d / 2 + cut), (cx + w / 2, y1, cz + d / 2 - cut), paint)
    m.box(bone, name + "_b", (cx - w / 2 + cut, y0 + .05, cz - d / 2), (cx + w / 2 - cut, y1 - .05, cz + d / 2), paint)


def write(m, stem, metals=()):
    """grava atlas (com recorte), glow, MER e a geometria no .bbmodel existente."""
    path = HERE / "npc" / f"{stem}.bbmodel"
    old = json.loads(path.read_text())
    uid = lambda *a: str(uuid.uuid5(uuid.NAMESPACE_URL, "/".join((stem,) + a)))
    rects = pack(m)
    color = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    glow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    mer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 200, 255))
    elements, names = [], set()
    for i, c in enumerate(m.cubes):
        assert c["name"] not in names, c["name"]
        names.add(c["name"])
        faces = {}
        is_metal = bool(metals) and c["name"].startswith(metals)
        for f in FACES:
            x, y, w, h = rects[(i, f)]
            for v in range(h):
                for u in range(w):
                    col = c["paint"](f, u, v, w, h)
                    if col is None:
                        continue
                    lit = len(col) == 2
                    col, lit = (col[0], col[1]) if lit else (col, False)
                    color.putpixel((x + u, y + v), col + (255,))
                    if lit:
                        glow.putpixel((x + u, y + v), col + (255,))
                    mer.putpixel((x + u, y + v), (170 if is_metal else 0, (90 if c["name"].startswith("asa") else 255)
                                                  if lit else 0, 90 if is_metal else 200, 255))
            faces[f] = {"uv": [x, y, x + w, y + h], "texture": 0}
        e = {"uuid": uid("cube", c["name"]), "name": c["name"], "type": "cube",
             "origin": c["pivot"] or m.bones[c["bone"]][1], "color": 0, "from": [round(a, 3) for a in c["frm"]],
             "to": [round(a, 3) for a in c["to"]], "box_uv": False, "faces": faces}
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

    old["elements"], old["groups"], old["outliner"] = elements, groups, [node("root")]
    old["resolution"] = {"width": SIZE, "height": SIZE}
    old["visible_box"] = [3, 4, 1.5]
    for t, img, suffix in zip(old["textures"], (color, glow, mer), ("", "_glow", "_mer")):
        t.update(width=SIZE, height=SIZE, uv_width=SIZE, uv_height=SIZE, source=data_url(img))
        img.save(HERE / "textures" / f"{stem}{suffix}.png")
    path.write_text(json.dumps(old, indent=1))
    print(stem, "cubos:", len(elements), "altura do atlas usada:", max(y + h for _, y, _, h in rects.values()))


def gem(m, name, x, y, z, c, hi, dk, d=1.2):
    """joia lapidada hexagonal (brilha)."""
    pal = {"c": c, "w": hi, "d": dk}
    mid = pixmap(["ccccc", "cwwcd", "cwccd", "ccccd", "cccdd", "ddddd"], pal, glow="cw")
    tip = pixmap(["cwcd", "cccd"], pal, glow="cw")
    m.box("body", name, (x - 1.3, y, z), (x + 1.3, y + 2.6, z + d), mid)
    m.box("body", name + "_topo", (x - .8, y + 2.6, z + .05), (x + .8, y + 3.4, z + d - .05), tip)
    m.box("body", name + "_ponta", (x - .8, y - .8, z + .05), (x + .8, y, z + d - .05), tip)


# ================================================================ r0 MERCADORA
def mercadora():
    m = Model()
    skeleton(m)
    # um osso por lado, com a dobradiça na base: a animação bate as asas em sentidos opostos
    m.bone("wingE", "body", (-3.4, 19.5, 4.4))
    m.bone("wingD", "body", (3.4, 19.5, 4.4))
    SKIN, HAIR, ROBE, MOSS = "e0a892", "6c5a30", "776684", "58702c"
    skin = flat(SKIN)
    robe = stained(ROBE, MOSS)
    hem = stained("665674", MOSS, 1.3, True)
    robe_l = stained("867492", MOSS, .6)
    locks = hair(HAIR, "a09056")
    rope = leather("7a6238", "c8ac6c")
    strap = leather("76582c", "c8a864")
    pack_c = worn(leather("7c6034", "c0a466"))
    pack_d = worn(leather("644a28", "a88c54"))
    wrap = stained("b4a078", "7c7048", .4)

    # pernas: pes descalcos com ataduras
    m.pair(LEGS, "canela", (-3.5, 1.8, -1.6), (-.9, 11.4, 1.6), skin)
    m.pair(LEGS, "pe", (-3.9, 0, -3.0), (-.6, 1.9, 1.9), flat("dca894"))
    m.pair(LEGS, "dedos", (-3.8, 0, -3.9), (-.8, 1.2, -3.0),
           pixmap(["sssksk", "sssksk"], {"s": "e2b09c", "k": "a87464"}))
    m.pair(LEGS, "atadura", (-3.8, 2.0, -1.9), (-.6, 3.6, 1.9), wrap)

    # tunica: saia em dois degraus, abertura na frente, barra rasgada
    m.box("body", "anagua", (-3.6, 6.8, -1.9), (3.6, 13, 1.9), cloth("4c3c54"))
    def fenda(base):
        def q(f, u, v, W, H):
            if f == "north" and abs(u - W // 2 - (v > H // 2)) < 1 + (v > H * .6):
                return tone(hexc("4c3c54"), -.1)
            return base(f, u, v, W, H)
        return q
    m.box("body", "saia_alta", (-4.9, 8.4, -3.0), (4.9, 13.2, -1.9), robe_l)
    m.box("body", "saia_baixa", (-5.4, 3.8, -3.25), (5.4, 8.6, -2.1), fenda(robe))
    for i, (x, w, y) in enumerate(((-5.4, 1.8, 2.6), (-2.6, 2.4, 2.9), (.5, 1.9, 2.7), (3.6, 1.8, 2.4))):
        m.box("body", f"farrapo_{i}", (x, y, -3.2), (x + w, 4.0, -2.4), hem)
    m.pair(("body", "body"), "saia_lado", (-5.2, 4.4, -2.3), (-4.0, 13.2, 2.4), robe)
    m.box("body", "saia_tras_alta", (-4.8, 8.4, 1.9), (4.8, 13.2, 3.0), robe_l)
    m.box("body", "saia_tras", (-5.4, 3.6, 2.1), (5.4, 8.6, 3.3), hem)

    m.box("body", "torso", (-4.4, 13, -2.6), (4.4, 22.4, 2.6), robe)
    neck = pixmap(["ssssssss", "lssssssl", ".lssssl.", ".llssll.", "..lkkl..", "...kk..."],
                  {"s": SKIN, "l": "b4a6bc", "k": "4c3c54"}, base=robe_l)
    m.box("body", "gola", (-2.4, 19.2, -2.95), (2.4, 22.5, -2.6), neck)
    m.pair(("body", "body"), "lapela", (-4.6, 20.8, -2.9), (-2.4, 22.8, 2.7), robe_l)

    # cinto de corda com no e pontas
    m.box("body", "cinto", (-5.35, 12.3, -3.4), (5.35, 13.8, 3.45), rope)
    m.box("body", "cinto_no", (.6, 11.9, -4.1), (2.8, 14.1, -3.4), rope)
    m.box("body", "cinto_ponta_a", (.9, 7.6, -3.85), (1.8, 12.0, -3.2), rope)
    m.box("body", "cinto_ponta_b", (2.1, 8.8, -3.8), (2.9, 12.0, -3.2), rope)

    # alcas da mochila + tiracolo da bolsa
    m.pair(("body", "body"), "alca", (-4.3, 13.8, -3.15), (-2.9, 22.9, -2.6), strap)
    m.pair(("body", "body"), "alca_cima", (-4.3, 22.2, -3.0), (-2.9, 23.1, 3.0), strap)
    m.box("body", "tiracolo", (-.6, 10.8, -3.55), (.6, 24.2, -3.1), leather("8a6c34", "dcc078"),
          rot=[0, 0, -34], pivot=[0, 17.5, -3.3])
    gem(m, "joia", .3, 17.6, -4.3, "d8283c", "ffc0c0", "861428")

    # bolsa no quadril (esquerda de quem olha)
    m.box("body", "bolsa", (-7.6, 7.8, -4.4), (-2.8, 12.0, -2.6), pack_c)
    m.box("body", "bolsa_tampa", (-7.75, 10.2, -4.7), (-2.65, 12.4, -2.5), leather("8c6c3a", "d0b474"))
    m.box("body", "bolsa_fecho", (-5.9, 9.4, -5.0), (-4.5, 11.0, -4.7), metal("d0a84c"))
    m.box("body", "bolsa_folha", (-7.0, 12.0, -4.2), (-5.4, 13.2, -3.6), flat(MOSS))

    # mochila de mascate com mantimentos
    m.box("body", "mochila", (-7.0, 11.4, 2.6), (5.2, 22.0, 6.4), pack_c)
    m.box("body", "mochila_tampa", (-7.3, 19.4, 2.7), (5.5, 22.8, 6.8), pack_d)
    m.box("body", "mochila_bolso", (-4.4, 12.4, 6.4), (2.6, 17.6, 7.6), pack_d)
    m.box("body", "mochila_fivela", (-1.7, 16.6, 7.6), (-.1, 18.2, 7.95), metal("d0a84c"))
    m.box("body", "rolo", (-5.0, 22.6, 3.2), (3.4, 25.2, 5.8), stained("a48a5c", "6c5c34", .5))
    m.box("body", "cenoura", (-6.8, 22.6, 3.4), (-5.0, 25.4, 5.2), flat("d8742c"))
    m.box("body", "cenoura_rama", (-7.4, 25.2, 3.8), (-6.2, 27.0, 4.6), flat("5c9438", False))

    # asas
    for n, side, x0, x1 in (("e", -1, -14.5, -3.4), ("d", 1, 3.4, 14.0)):
        m.box(f"wing{n.upper()}", f"asa_cima_{n}", (x0, 18.0, 4.3), (x1, 29.5, 4.55), wing(UPPER, UPPER_V, side))
        m.box(f"wing{n.upper()}", f"asa_baixo_{n}", (x0 + (1.0 if side < 0 else 0), 11.6, 4.7),
              (x1 - (0 if side < 0 else 1.0), 19.0, 4.95), wing(LOWER, LOWER_V, side))

    # braco esquerdo da tela: dobrado, mao segurando a alca
    a = "rightArm"
    m.box(a, "manga_r", (-7.4, 15.6, -1.7), (-4.4, 22.2, 1.7), robe_l)
    m.box(a, "antebraco_r", (-7.2, 14.8, -4.2), (-4.6, 17.6, .4), robe)
    m.box(a, "punho_r", (-6.6, 15.4, -4.9), (-4.4, 18.4, -3.4), stained("6c5c78", MOSS, .5))
    m.box(a, "mao_r", (-4.8, 16.2, -5.0), (-2.6, 18.8, -3.1),
          pixmap(["ssss", "skkk", "ssss", "skkk", "ssss"], {"s": "e8b8a4", "k": "b07c6c"}))
    # braco direito da tela: solto
    a = "leftArm"
    m.box(a, "manga_l", (4.4, 15.8, -1.7), (7.4, 22.2, 1.7), robe_l)
    m.box(a, "manga_baixo_l", (4.7, 13.4, -1.8), (7.8, 16.4, 1.8), robe)
    m.box(a, "boca_manga_l", (4.6, 12.6, -2.0), (8.0, 14.0, 2.0), stained("6c5c78", MOSS, .5, True))
    m.box(a, "mao_l", (5.2, 10.4, -1.4), (7.2, 12.8, 1.2), skin)

    # cabeca
    m.box("body", "pescoco", (-1.9, 22.2, -1.7), (1.9, 23.4, 1.7), flat("c89484"))
    face = pixmap([
        "hhhhhhhhhhhhhhhhhh",
        "hhhhhhhhhhhhhhhhhh",
        "hhhhhhhhhhhhhhhhhh",
        "hhhhhhhhhhhhhhhhhh",
        "hhhsssshhsssshhhhh",
        "hhsssssssssssssshh",
        "hhsBBBssssssBBBshh",
        "hhsWEEssssssEEWshh",
        "hhsEEEssssssEEEshh",
        "hhsEEEssssssEEEshh",
        "hsccsssssSsssscchh",
        "hsssssssssssssssSh",
        "hsssssMssssMsssssh",
        "hSssssmMMMMmssssSh",
        "SSSSSSSmmSSSSSSSSS",
    ], {"h": HAIR, "s": SKIN, "S": "c48c7c", "B": "5c4428", "W": "fff4ec", "E": "4a2818", "c": "ec9490",
        "M": "a04c4c", "m": "8a3c40"})
    face_g = (lambda q: lambda f, u, v, W, H: ((q(f, u, v, W, H), True) if v == 7 and u in (3, 14) else q(f, u, v, W, H)))(face)
    m.box("head", "cabeca", (-4.5, 23.2, -4.2), (4.5, 30.6, 4.2), per(skin, north=face_g, south=locks, up=locks, east=locks, west=locks))
    m.box("head", "nariz", (-.6, 24.9, -4.6), (.6, 25.9, -4.2), flat("d89c8c", False))
    for n, x0, x1, y0 in (("a", -4.6, -2.9, 27.7), ("b", -2.9, -1.0, 28.4), ("c", -1.0, .6, 27.8),
                          ("d", .6, 2.8, 28.6), ("e", 2.8, 4.6, 27.6)):
        m.box("head", f"franja_{n}", (x0, y0, -4.75), (x1, 30.0, -4.2), locks)
    m.pair(("head", "head"), "mecha", (-5.0, 23.0, -4.5), (-3.7, 29.6, -3.0), locks)
    m.pair(("head", "head"), "mecha_ponta", (-4.8, 21.8, -4.45), (-3.9, 23.0, -3.4), locks)
    m.pair(("head", "head"), "cabelo_lado", (-4.95, 24.6, -1.0), (-4.2, 29.8, 4.4), locks)
    m.box("head", "cabelo_tras", (-4.8, 23.4, 3.4), (4.8, 30.0, 4.9), locks)
    m.box("head", "cabelo_nuca", (-3.4, 22.2, 3.6), (3.4, 23.6, 4.8), locks)
    ear = pixmap(["SSSSSS", "skkksS", "sskksS", "SSSSSS"], {"s": SKIN, "k": "a85c58", "S": "b47c68"}, base=skin)
    m.pair(("head", "head"), "orelha", (-6.4, 25.0, -2.0), (-4.4, 27.4, -.6), per(skin, north=ear))
    m.pair(("head", "head"), "orelha_meio", (-7.4, 26.2, -1.8), (-6.2, 28.0, -.8), flat("e0a892"))
    m.pair(("head", "head"), "orelha_ponta", (-8.2, 27.4, -1.7), (-7.2, 28.6, -.9), flat("cc9078"))

    # chapeu: lamelas + cupula vermelha em 4 degraus
    under = gills("dcc4a0", "a8845c")
    disc(m, "head", "lamelas", 14.8, 14.4, 29.2, 30.5, under)
    spots = [(2, 1, 3, 3), (13, 5, 3, 3)]
    cap = rows_spots("a01c1c", "f4ecdc", spots, (21, 13), under=under)
    disc(m, "head", "cupula_1", 16.0, 15.6, 30.4, 32.2, cap)
    disc(m, "head", "cupula_2", 13.4, 13.0, 32.2, 34.0, rows_spots("ac201c", "f4ecdc", spots, (19, 11)))
    disc(m, "head", "cupula_3", 10.0, 9.8, 34.0, 35.4, rows_spots("b82820", "f4ecdc", spots, (18, 9)))
    m.box("head", "cupula_topo", (-2.8, 35.3, -2.8), (2.8, 36.2, 2.8), rows_spots("c43424", "f4ecdc", [(3, 3, 3, 2)]))
    pinta = lambda f, u, v, W, H: (tone(hexc("fff8e8"), 0 if f == "up" else -.12), f == "up")
    for i, (x, y, z) in enumerate(((-6.4, 32.1, -3.4), (2.6, 33.9, -3.8))):
        m.box("head", f"pinta_{i}", (x, y, z), (x + 1.9, y + .45, z + 1.9), pinta)
    espelhar(m)
    write(m, "npc_feerico_r0", metals=("bolsa_fecho", "mochila_fivela"))


# ================================================================ r1 MESTRA
def mestra():
    m = Model()
    skeleton(m)
    m.bone("mantle", "body", (0, 22.4, 2.8))
    SKIN, HAIR, DRESS = "b892c0", "807a88", "58365c"
    skin = flat(SKIN)
    dress = worn(cloth(DRESS), -.18, .1)
    dress_d = worn(cloth("432a48"), -.18, .1)
    hem = stained("5a3a5e", "70584c", .4, True)
    locks = hair(HAIR, "b0acb8")
    rope = leather("8a6c3c", "d0b070")
    boot = worn(leather("704a30", "bc8c58"))
    boot_d = leather("5a3a26", "a87c50")
    buckle = pixmap(["ggg", "gkg", "ggg"], {"g": "e8bc58", "k": "5a3a20"})

    # pernas e botas de bico revirado
    m.pair(LEGS, "canela", (-3.4, 3.4, -1.5), (-1.0, 11.4, 1.5), skin)
    m.pair(LEGS, "bota", (-4.0, 0, -2.4), (-.6, 3.6, 2.2), boot)
    m.pair(LEGS, "bico", (-3.8, 0, -4.2), (-.9, 1.8, -2.4), boot)
    m.pair(LEGS, "bico_ponta", (-4.2, .8, -5.0), (-2.6, 2.4, -4.0), boot_d)
    m.pair(LEGS, "fivela", (-3.1, 2.2, -2.75), (-1.5, 3.8, -2.4), buckle)

    # vestido
    m.box("body", "torso", (-4.2, 13, -2.5), (4.2, 22.4, 2.5), dress)
    patch = pixmap(["......", "......", ".gGg..", ".GggG.", "..gG.."], {"g": "7c9444", "G": "5c7430"}, base=dress)
    m.box("body", "saia_alta", (-4.8, 9.0, -3.0), (4.8, 13.2, 3.0), dress)
    m.box("body", "saia_meio", (-5.4, 6.2, -3.3), (5.4, 9.2, 3.3), per(dress_d, north=patch))
    for i, (x, w, y) in enumerate(((-5.6, 2.6, 4.2), (-2.9, 2.2, 5.0), (-.7, 2.4, 3.9), (1.8, 1.8, 4.8),
                                   (3.6, 2.0, 4.1))):
        m.box("body", f"barra_{i}", (x, y, -3.4), (x + w, 6.4, -2.6), hem)
    m.pair(("body", "body"), "barra_lado", (-5.55, 4.8, -2.7), (-4.6, 6.4, 3.0), hem)
    m.box("body", "barra_tras", (-5.2, 4.4, 2.5), (5.2, 6.4, 3.4), hem)
    m.box("body", "gola", (-2.2, 21.4, -2.85), (2.2, 22.6, 2.7), dress_d)

    # cinto de corda, bolsinha e cipo
    m.box("body", "cinto", (-5.0, 12.2, -3.45), (5.0, 13.6, 3.3), rope)
    m.box("body", "bolsa_no", (-3.3, 11.6, -4.0), (-1.7, 13.2, -3.4), rope)
    sack = worn(leather("9a7c48", "d8bc80"))
    m.box("body", "bolsa", (-4.3, 8.0, -4.6), (-.9, 10.8, -3.2), sack)
    m.box("body", "bolsa_boca", (-3.6, 10.6, -4.3), (-1.6, 11.8, -3.3), sack)
    vine = flat("6c8c38")
    m.box("body", "cipo_no", (1.6, 12.0, -3.9), (3.0, 13.8, -3.4), vine)
    m.box("body", "cipo_a", (1.8, 8.4, -3.8), (2.5, 12.2, -3.2), vine)
    m.box("body", "cipo_b", (2.4, 7.2, -3.75), (3.1, 9.2, -3.15), flat("86a848"))
    gem(m, "joia", 0, 18.0, -4.5, "a040d8", "f0c8ff", "58187c", 2.0)

    # manto de teia (mantle_flutter)
    mb = "mantle"
    for n, x0, x1, side in (("e", -5.6, -2.2, 0), ("d", 2.2, 5.6, 5)):
        m.box(mb, f"teia_peito_{n}", (x0, 18.6, -3.7), (x1, 22.6, -2.5), web(phase=side))
    m.pair((mb, mb), "teia_ombro", (-8.2, 19.6, -3.0), (-4.0, 23.0, 3.6), web(phase=3))
    m.pair((mb, mb), "teia_queda", (-8.8, 14.0, -.4), (-7.4, 19.8, 3.8), web(phase=8))
    m.box(mb, "teia_costas_alta", (-7.4, 16.0, 3.0), (7.4, 22.6, 4.2), web())
    m.box(mb, "teia_costas_meio", (-8.0, 10.0, 3.4), (8.0, 16.2, 4.6), web(phase=4))
    for i, (x, w, y) in enumerate(((-8.4, 3.0, 5.6), (-4.6, 2.4, 7.4), (-1.4, 3.0, 6.0), (2.4, 2.4, 7.8),
                                   (5.4, 3.0, 5.0))):
        m.box(mb, f"teia_barra_{i}", (x, y, 3.8), (x + w, 10.2, 4.8), web(phase=i * 3))

    # braco esquerdo da tela: solto, manga larga
    a = "rightArm"
    m.box(a, "manga_r", (-7.3, 15.8, -1.7), (-4.2, 22.0, 1.7), dress)
    m.box(a, "boca_manga_r", (-7.8, 13.6, -2.1), (-4.4, 16.2, 2.1), hem)
    m.box(a, "mao_r", (-7.0, 11.2, -1.4), (-5.0, 13.8, 1.2), skin)
    # braco direito da tela: antebraco para a frente com o galho
    a = "leftArm"
    m.box(a, "manga_l", (4.2, 16.0, -1.7), (7.3, 22.0, 1.7), dress)
    m.box(a, "antebraco_l", (5.4, 14.6, -3.6), (8.8, 17.6, 1.0), dress)
    m.box(a, "boca_manga_l", (6.2, 14.2, -4.6), (9.6, 18.0, -2.8), hem)
    m.box(a, "mao_l", (7.4, 14.6, -6.4), (10.2, 17.2, -4.3),
          pixmap(["ssssss", "kkkkss", "ssssss", "kkkkss", "ssssss"], {"s": SKIN, "k": "94709c"}))
    tw = wood("6c4a30")
    m.box(a, "galho_pe", (8.2, 10.4, -6.0), (9.3, 16.0, -4.9), tw)
    m.box(a, "galho_meio", (8.6, 15.8, -5.95), (9.7, 21.4, -4.95), tw)
    m.box(a, "galho_alto", (9.2, 21.2, -5.9), (10.2, 25.8, -5.0), tw)
    m.box(a, "galho_ponta", (9.8, 25.6, -5.8), (10.6, 27.8, -5.1), tw)
    m.box(a, "ramo_a", (9.4, 19.6, -5.85), (12.0, 20.5, -5.05), tw)
    m.box(a, "ramo_a_ponta", (11.4, 20.4, -5.8), (12.3, 23.2, -5.1), tw)
    m.box(a, "ramo_b", (7.6, 22.2, -5.85), (9.4, 23.1, -5.05), tw)
    m.box(a, "ramo_b_ponta", (7.0, 22.9, -5.8), (7.9, 25.0, -5.1), tw)
    leaf = pixmap(["..g.", ".gGg", "gGGg", "gGg.", ".g.."], {"g": "84ac3c", "G": "b4d860"}, base=flat("6c9030", False))
    m.box(a, "folha", (6.2, 24.6, -5.8), (7.8, 26.8, -5.2), leaf)

    # cabeca
    m.box("body", "pescoco", (-1.9, 22.2, -1.7), (1.9, 23.4, 1.7), flat("a884b0"))
    face = pixmap([
        "hhhhhhhhhhhhhhhhhh",
        "hhhhhhhhhhhhhhhhhh",
        "hhhhsshhhhhsshhhhh",
        "hhsssssssssssssshh",
        "hhsBBBssssssBBBshh",
        "hhsssssssssssssshh",
        "hhskkkssssssskkkhh",
        "hhkssskssssskssskh",
        "hsccsssssSsssscchh",
        "hsccsMMMMMMMMsccSh",
        "hssssMWWWWWWMssssh",
        "hsssssMMMMMMsssssh",
        "hSsssssMttMsssssSh",
        "SSSSSSSSMMSSSSSSSS",
    ], {"h": HAIR, "s": SKIN, "S": "a07ca8", "B": "7a7484", "k": "3a1c40", "c": "e08cac", "M": "6c1c34",
        "W": "fff8f4", "t": "d8586c"})
    m.box("head", "cabeca", (-4.5, 23.2, -4.2), (4.5, 30.4, 4.2), per(skin, north=face, south=locks, up=locks, east=locks, west=locks))
    m.box("head", "nariz", (-.6, 25.6, -4.6), (.6, 26.6, -4.2), flat("b48cbc", False))
    for n, x0, x1, y0 in (("a", -4.6, -2.4, 27.2), ("b", -2.4, -.8, 28.2), ("c", -.8, .5, 27.0),
                          ("d", 2.4, 4.6, 27.8)):
        m.box("head", f"franja_{n}", (x0, y0, -4.75), (x1, 29.8, -4.2), locks)
    m.pair(("head", "head"), "mecha", (-5.1, 20.4, -4.6), (-3.8, 29.6, -3.0), locks)
    m.pair(("head", "head"), "cabelo_lado", (-5.0, 22.6, -.6), (-4.2, 29.8, 4.4), locks)
    m.box("head", "cabelo_tras", (-4.9, 22.4, 3.0), (4.9, 29.8, 4.9), locks)
    m.box("head", "cabelo_longo", (-3.8, 19.6, 4.3), (3.8, 22.6, 5.1), locks)
    ear = pixmap(["ssssss", "skkkss", "sskkss", "ssssss"], {"s": SKIN, "k": "a86c94"}, base=skin)
    m.pair(("head", "head"), "orelha", (-6.4, 24.6, -1.4), (-4.4, 27.0, 0), per(skin, north=ear))
    m.pair(("head", "head"), "orelha_meio", (-7.6, 25.8, -1.2), (-6.2, 27.6, -.2), skin)
    m.pair(("head", "head"), "orelha_ponta", (-8.4, 26.8, -1.1), (-7.4, 28.2, -.3), flat("b48cbc"))

    # chapeu conico de cogumelo, ponta curvada
    under = gills("b09064", "6c5038")
    spots = [(1, 1, 3, 3), (9, 3, 2, 2), (5, 6, 2, 2), (12, 0, 2, 2)]
    tan = lambda h, st: rows_spots(h, "ecd8a4", spots, st, under=under)
    disc(m, "head", "aba_lamelas", 16.0, 15.6, 28.9, 29.7, under)
    disc(m, "head", "aba", 17.6, 17.0, 29.6, 30.6, tan("80603f", (16, 12)))
    disc(m, "head", "cone_1", 10.6, 10.2, 30.6, 32.6, tan("74563c", (13, 9)))
    disc(m, "head", "cone_2", 8.6, 8.4, 32.6, 34.6, tan("826446", (11, 8)))
    disc(m, "head", "cone_3", 6.6, 6.4, 34.6, 36.4, tan("8e7050", (10, 7)))
    m.box("head", "cone_4", (-2.6, 36.3, -2.3), (2.0, 38.0, 2.3), tan("987a58", (9, 7)))
    m.box("head", "cone_5", (-3.8, 37.4, -1.7), (.2, 39.2, 1.7), tan("a08260", (9, 9)))
    m.box("head", "cone_bico", (-6.0, 37.6, -1.2), (-3.6, 39.0, 1.2), flat("947654"))
    m.box("head", "cone_gancho", (-7.0, 35.2, -.9), (-5.6, 38.2, .9), flat("80603f"))
    espelhar(m)
    write(m, "npc_feerico_r1", metals=("fivela",))


# ================================================================ r5 GUARDA
def guarda():
    m = Model()
    skeleton(m)
    SKIN, ARMOR, GREEN = "d8a07c", "62663c", "2c7038"
    skin = flat(SKIN)
    iron = bark(ARMOR, "7c8844")
    iron_l = bark("7a7a4c", "929c54")
    iron_d = bark("46442c", "566430")
    strap = leather("70482a", "c49a5c")
    pants = cloth("5a4030")
    green = stained(GREEN, "1c5028", .7)
    green_r = stained("26602e", "1c4824", .8, True)
    wd = thorn_wood("6e4c30")
    thorn = flat("c4a878", False)
    brass = metal("b09c6c")

    # pernas
    m.pair(LEGS, "calca", (-4.0, 6.0, -1.9), (-.6, 11.4, 1.9), pants)
    m.pair(LEGS, "bota", (-4.3, 0, -2.6), (-.4, 3.0, 2.4), iron_d)
    m.pair(LEGS, "biqueira", (-4.2, 0, -4.2), (-.5, 2.2, -2.6), iron)
    m.pair(LEGS, "greva", (-4.4, 2.9, -2.8), (-.3, 6.4, 2.4), iron)
    m.pair(LEGS, "joelheira", (-4.2, 5.8, -3.4), (-.6, 8.4, -1.7), iron_l)

    # quadril: escarcelas e pano verde
    m.box("body", "quadril", (-4.4, 10.4, -2.3), (4.4, 13.2, 2.3), pants)
    for n, y0, y1, z, p in (("a", 10.8, 12.8, -3.2, iron), ("b", 9.0, 11.0, -3.45, iron_l), ("c", 7.4, 9.2, -3.7, iron)):
        m.pair(("body", "body"), f"escarcela_{n}", (-5.6, y0, z), (-2.3, y1, -1.9), p)
    m.pair(("body", "body"), "escarcela_lado", (-5.9, 8.8, -2.0), (-4.6, 12.8, 2.3), iron_d)
    m.box("body", "escarcela_tras", (-4.8, 8.8, 2.0), (4.8, 12.8, 3.2), iron_d)
    m.box("body", "tabardo", (-2.2, 7.6, -3.75), (2.2, 12.8, -2.3), green)
    m.box("body", "tabardo_ponta_a", (-2.0, 5.8, -3.65), (-.2, 7.7, -2.9), green_r)
    m.box("body", "tabardo_ponta_b", (-.3, 6.6, -3.7), (1.7, 7.7, -2.95), green_r)

    # tronco
    m.box("body", "torso", (-4.8, 13, -2.7), (4.8, 22.0, 2.7), iron_d)
    m.box("body", "peitoral", (-4.6, 16.4, -3.6), (4.6, 21.0, -2.7), iron_l)
    m.box("body", "ventre", (-4.2, 14.2, -3.35), (4.2, 16.6, -2.7), iron)
    m.box("body", "costas", (-4.4, 15.0, 2.7), (4.4, 21.0, 3.5), iron)
    m.box("body", "cinto", (-5.2, 12.4, -3.95), (5.2, 14.3, 3.55), strap)
    buckle = pixmap(["bbbbb", "bkkkb", "bkbbb", "bkkkb", "bbbbb"], {"b": "d8c488", "k": "3a2818"})
    m.box("body", "fivela", (-1.2, 12.1, -4.5), (1.3, 14.6, -3.95), buckle)
    m.box("body", "tiracolo", (-.75, 13.6, -4.4), (.75, 23.0, -3.55), strap, rot=[0, 0, -40], pivot=[0, 18.3, -3.8])
    m.box("body", "tiracolo_fivela", (-.9, 17.6, -4.75), (.9, 19.4, -4.4), buckle, rot=[0, 0, -40], pivot=[0, 18.5, -4.2])
    # cachecol verde
    m.box("body", "cachecol", (-4.6, 21.2, -3.9), (4.6, 23.3, 3.5), green)
    m.box("body", "cachecol_dobra", (-3.4, 19.8, -4.25), (3.0, 21.4, -3.6), green)
    m.box("body", "cachecol_bico", (-2.0, 18.6, -4.15), (1.0, 20.0, -3.6), green_r)

    # bracos, ombreiras com espinhos
    for bone, sx, s in (("rightArm", -1, "r"), ("leftArm", 1, "l")):
        def box(n, a, b, y0, y1, z0, z1, paint):
            m.box(bone, f"{n}_{s}", (min(a * sx, b * sx), y0, z0), (max(a * sx, b * sx), y1, z1), paint)
        box("manga", 4.8, 7.6, 15.4, 21.4, -1.6, 1.6, pants)
        box("ombreira", 4.4, 8.8, 20.4, 23.4, -3.0, 3.0, iron_l)
        box("ombreira_topo", 5.0, 7.8, 23.2, 24.4, -2.2, 2.2, iron)
        box("ombreira_lamina", 6.0, 9.2, 18.8, 20.6, -2.6, 2.6, iron_d)
        box("cravo_a", 8.6, 10.6, 22.0, 23.2, -2.2, -1.0, thorn)
        box("cravo_b", 8.6, 10.6, 22.0, 23.2, .8, 2.0, thorn)
        box("cravo_c", 6.6, 7.8, 24.2, 26.4, -.7, .5, thorn)
    # braco esquerdo da tela: antebraco a frente, punho na haste
    a = "rightArm"
    m.box(a, "antebraco_r", (-8.0, 14.6, -3.6), (-5.0, 17.4, 1.2), strap)
    m.box(a, "bracal_r", (-8.6, 14.3, -4.4), (-5.4, 17.8, -1.6), iron)
    m.box(a, "manopla_r", (-10.4, 14.4, -6.6), (-7.0, 17.4, -3.8),
          pixmap(["ssssss", "kkkkkk", "ssssss", "kkkkkk", "ssssss", "ssssss"], {"s": "a06c48", "k": "5a3824"}))
    # braco direito da tela: solto
    a = "leftArm"
    m.box(a, "antebraco_l", (5.2, 12.8, -1.5), (7.8, 16.0, 1.5), strap)
    m.box(a, "bracal_l", (5.0, 12.4, -1.9), (8.4, 15.6, 1.9), iron)
    m.box(a, "bracal_cravo_l", (8.2, 13.4, -.5), (9.6, 14.4, .5), thorn)
    m.box(a, "manopla_l", (5.0, 9.8, -1.7), (8.0, 12.6, 1.7), leather("8a5c3c", "d0a870"))

    # vara de espinhos com gancho em espiral
    a = "rightArm"
    for n, x0, y0, x1, y1 in (("pe", -9.0, 0, -7.9, 7.0), ("meio_a", -9.4, 6.8, -8.3, 13.0),
                              ("meio_b", -9.3, 12.8, -8.1, 22.0), ("alto", -9.9, 21.8, -8.7, 28.0),
                              ("topo", -9.4, 27.8, -8.1, 32.6)):
        m.box(a, f"vara_{n}", (x0, y0, -5.9), (x1, y1, -4.7), wd)
    m.box(a, "vara_faixa", (-9.6, 13.4, -6.15), (-7.9, 19.8, -4.45), stained(GREEN, "1e4824", 1.2))
    dk = thorn_wood("5a3c26")
    m.box(a, "gancho_cima", (-12.6, 32.2, -5.95), (-8.1, 33.6, -4.65), dk)
    m.box(a, "gancho_fora", (-13.8, 29.0, -5.9), (-12.4, 33.0, -4.7), dk)
    m.box(a, "gancho_baixo", (-12.6, 28.2, -5.85), (-10.6, 29.4, -4.75), dk)
    m.box(a, "gancho_volta", (-11.6, 29.2, -5.8), (-10.6, 30.8, -4.8), dk)
    for i, (x, y, w, h) in enumerate(((-8.2, 4.0, 1.2, .8), (-10.2, 9.6, 1.1, .8),
                                      (-11.0, 23.2, 1.3, .9), (-8.2, 30.0, 1.3, .8), (-11.6, 33.4, .8, 1.3),
                                      (-15.0, 30.8, 1.3, .8), (-9.0, 33.4, .8, 1.2))):
        m.box(a, f"espinho_{i}", (x, y, -5.6), (x + w, y + h, -5.0), thorn)

    # cabeca e elmo
    face = pixmap([
        "kkkkkkkkkkkkkkkkkk",
        "kkkkkkkkkkkkkkkkkk",
        "kkkkkkkkkkkkkkkkkk",
        "kkkkkkkkkkkkkkkkkk",
        "kkkkssssssssssSkkk",
        "kkksssssssssssskkk",
        "kkkBBssssssssBBkkk",
        "kkksBBBssssBBBskkk",
        "kkksWEEssssEEWskkk",
        "kkksEEEssssEEEskkk",
        "kkksssssssssssskkk",
        "kkksssssSSssssskkk",
        "kkkssssssssssssSkk",
        "kkkSsssMMMMsssSkkk",
        "kkkSSMMssssMMSSkkk",
    ], {"k": "33301e", "s": SKIN, "S": "b88060", "B": "3c2414", "W": "fff2e4", "E": "3a2010", "M": "7c3c2c"})
    face_g = (lambda q: lambda f, u, v, W, H: ((q(f, u, v, W, H), True) if v == 8 and u in (4, 13) else q(f, u, v, W, H)))(face)
    m.box("body", "pescoco", (-1.9, 22.2, -1.7), (1.9, 23.6, 1.7), flat("b88060"))
    m.box("head", "cabeca", (-4.5, 23.2, -4.2), (4.5, 30.8, 4.2), per(skin, north=face_g, south=iron_d, up=iron_d, east=iron_d, west=iron_d))
    m.box("head", "nariz", (-.6, 24.8, -4.6), (.6, 25.8, -4.2), flat("cc9470", False))
    m.pair(("head", "head"), "face_placa", (-4.9, 23.0, -4.9), (-3.0, 28.8, -3.4), iron)
    m.pair(("head", "head"), "queixeira", (-3.2, 23.0, -4.75), (-2.2, 24.6, -3.8), iron_l)
    m.pair(("head", "head"), "elmo_lado", (-5.0, 23.2, -3.6), (-4.2, 29.8, 4.4), iron)
    m.box("head", "elmo_nasal", (-.7, 26.4, -5.2), (.7, 29.4, -4.2), iron_l)
    m.box("head", "elmo_nuca", (-4.7, 23.0, 3.6), (4.7, 29.8, 4.9), iron)
    m.box("head", "elmo_nuca_aba", (-5.2, 22.8, 3.4), (5.2, 24.0, 5.3), iron_d)

    # bolota
    cup = scales("7c5024")
    under = gills("6c4a28", "4c321c")
    disc(m, "head", "bolota_aba", 13.6, 13.2, 29.0, 30.6, per(scales("66401e"), down=under))
    disc(m, "head", "bolota_1", 12.6, 12.2, 30.6, 32.4, cup)
    disc(m, "head", "bolota_2", 10.4, 10.0, 32.4, 33.9, scales("885a2a"))
    disc(m, "head", "bolota_3", 7.0, 6.8, 33.9, 35.1, scales("946630"))
    m.box("head", "talo", (-.9, 35.0, -.9), (.9, 37.0, .9), wood("7a542c"))
    m.box("head", "talo_ponta", (.1, 36.6, -.8), (2.0, 38.0, .8), wood("8a6434"))
    espelhar(m)
    write(m, "npc_feerico_r5", metals=("fivela", "tiracolo_fivela"))


if __name__ == "__main__":
    mercadora()
    mestra()
    guarda()
