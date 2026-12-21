#!/usr/bin/env python3
"""Fonte dos NPCs Mudapele de vila: mercador (r0), mestre (r1) e missoes (r2), seguindo
docs/concept/turnaround/mudapele_r{0,1,2}.webp (frente, lado e costas).

Mesma escala e empacotador do build_npc_santuario.py (2 px por unidade, atlas 256). Pelo em blocos
de 2x2 com faixas de tom; barras esfarrapadas sao recorte alfa (entity_alphatest).
Escrito com a figura da esquerda em -X e espelhado no fim: rightArm termina em +X.
Bones: root/body/head/bracos/pernas + tail (tail_sway), mantle (mantle_flutter), earsAnim.
Rodar: /usr/bin/python3 art/blockbench/build_npc_mudapele_a.py
"""
import json
import math
import uuid
import zlib

from PIL import Image

from build_npc_santuario import FACES, HERE, PPU, SIZE, Model, data_url, hexc, pack, pixmap, tone
from build_npc_ventano import mirror

LEGS, ARMS = ("rightLeg", "leftLeg"), ("rightArm", "leftArm")


# ---------------------------------------------------------------- materiais
def _h(*a):
    return zlib.crc32(repr(a).encode())


def fur(h, amp=1.0):
    """pelo: blocos 2x2 em tres tons, claro em cima e escuro embaixo, mechas de 1 px."""
    c, seed = hexc(h), int(h, 16)
    steps = (-.17, -.08, 0, 0, 0, .09)

    def p(f, u, v, W, H):
        if f == "up":
            base = .10
        elif f == "down":
            base = -.34
        else:
            t = v / max(1, H - 1)
            base = .07 if t < .25 else (0 if t < .7 else -.11)
        k = steps[_h(seed, f, u // 2, (v + (u // 2) % 2) // 2) % len(steps)] * amp
        col = tone(c, max(-.6, min(.5, base + k)))
        if f not in ("up", "down") and W > 3 and u in (0, W - 1):
            col = tone(col, -.16)
        return col
    return p


def tipped(h, tip, rows=2):
    """pelo com pontas claras na barra (mechas)."""
    a, b = fur(h), fur(tip, .6)

    def p(f, u, v, W, H):
        edge = H - rows - (1 if (u // 2) % 2 else 0) - (1 if u % 5 == 2 else 0)
        if f not in ("up", "down") and v >= edge:
            return b(f, u, v, W, H)
        return a(f, u, v, W, H)
    return p


_CUTS = (0, 1, 3, 1, 0, 0, 2, 2, 0, 1, 1, 3, 0, 2)


def ragged(base, depth=1.0, off=0):
    """recorta a barra em dentes; None = transparente."""
    def p(f, u, v, W, H):
        if f == "down":
            return None
        if f != "up" and H > 2:
            x = {"north": u, "south": W - 1 - u, "east": u + 5, "west": u + 9}[f] + off
            cut = min(H - 2, round(_CUTS[x % len(_CUTS)] * depth))
            if v >= H - cut:
                return None
        return base(f, u, v, W, H)
    return p


def flat(h):
    return fur(h, .0)


def soft(h):
    return fur(h, .45)


def bone_(h="d9c9a0"):
    """osso: claro em cima, base amarelada, poucas fissuras."""
    c = hexc(h)

    def p(f, u, v, W, H):
        t = v / max(1, H - 1)
        col = tone(c, .2 if t < .2 else (0 if t < .7 else -.14))
        if f == "up":
            col = tone(c, .28)
        elif f == "down":
            col = tone(c, -.34)
        if W > 2 and H > 2 and u in (0, W - 1):
            col = tone(col, -.14)
        if _h(u // 2, v // 2, W, H) % 7 == 0:
            col = tone(col, -.13)
        return col
    return p


def bands(h, dark, period=4, thick=2, start=1):
    """faixas de couro enroladas."""
    a, b = fur(h, .6), fur(dark, .4)

    def p(f, u, v, W, H):
        if f not in ("up", "down") and (v - start) % period < thick:
            return b(f, u, v, W, H)
        return a(f, u, v, W, H)
    return p


def strap(h="4a2a18", edge="8a5c34"):
    c, e = hexc(h), hexc(edge)

    def p(f, u, v, W, H):
        if W >= H:
            return tone(e, -.05) if v == 0 else tone(c, -.12 if (u % 5 == 4) else 0)
        return tone(e, -.05) if u == 0 else tone(c, -.12 if (v % 5 == 4) else 0)
    return p


def per(default, **faces):
    return lambda f, u, v, W, H: faces.get(f, default)(f, u, v, W, H)


def painted(base, rows, pal, faces=("north",), glow=""):
    """pinta por cima de um material; rows em qualquer resolucao, '.' = base."""
    pm = pixmap(rows, pal, glow=glow, base=base)
    return lambda f, u, v, W, H: (pm if f in faces else base)(f, u, v, W, H)


def stripes_at(base, color, marks):
    """pintura ritual: tracos (x0, y0, x1, y1) em fracoes da face."""
    c = hexc(color)

    def p(f, u, v, W, H):
        if f not in ("up", "down"):
            x, y = (u + .5) / W, (v + .5) / H
            for x0, y0, x1, y1 in marks:
                if x0 <= x < x1 and y0 <= y < y1:
                    return tone(c, -.12 if (u // 2 + v // 2) % 3 == 0 else .02)
        return base(f, u, v, W, H)
    return p


# ---------------------------------------------------------------- gravacao
def write(m, stem, metals=(), gain=1.0):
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
                    color.putpixel((x + u, y + v), tuple(min(255, round(k * gain)) for k in col) + (255,))
                    metal = c["name"].startswith(metals) if metals else False
                    mer.putpixel((x + u, y + v), (170 if metal else 0, 255 if lit else 0,
                                                  90 if metal else 220, 255))
            faces[f] = {"uv": [x, y, x + w, y + h], "texture": 0}
        e = {"uuid": uid("cube", c["name"]), "name": c["name"], "type": "cube",
             "origin": c["pivot"] or m.bones[c["bone"]][1], "color": 0, "from": c["frm"], "to": c["to"],
             "box_uv": False, "faces": faces}
        if c["rot"]:
            if c["pivot"] is None:
                e["origin"] = [(a + b) / 2 for a, b in zip(c["frm"], c["to"])]
            e["rotation"] = c["rot"]
        elements.append(e)

    groups = [{"uuid": uid("bone", n), "name": n, "origin": p, "rotation": [0, 0, 0], "export": True,
               "visibility": True, "mirror_uv": False, "reset": False, "color": 0, "autouv": 0, "shade": True,
               "locked": False} for n, (_, p) in m.bones.items()]

    def node(n):
        kids = [node(k) for k, (par, _) in m.bones.items() if par == n]
        kids += [uid("cube", c["name"]) for c in m.cubes if c["bone"] == n]
        return {"uuid": uid("bone", n), "isOpen": False, "children": kids}

    textures = []
    for k, (img, suffix) in enumerate(((color, ""), (glow, "_glow"), (mer, "_mer"))):
        name = stem + suffix
        img.save(HERE / "textures" / f"{name}.png")
        textures.append({"uuid": uid("tex", name), "name": name, "path": "", "width": SIZE, "height": SIZE,
                         "uv_width": SIZE, "uv_height": SIZE, "folder": "", "namespace": "", "id": str(k),
                         "particle": False, "use_as_default": k == 0, "render_mode": "default",
                         "render_sides": "auto", "visible": True, "internal": True, "saved": False,
                         "source": data_url(img)})
    doc = {"meta": {"format_version": "5.0", "model_format": "bedrock", "box_uv": False}, "name": stem,
           "model_identifier": f"geometry.fendas.{stem}", "visible_box": [3, 4, 1.5],
           "resolution": {"width": SIZE, "height": SIZE}, "elements": elements, "groups": groups,
           "outliner": [node("root")], "textures": textures, "animations": []}
    (HERE / "npc" / f"{stem}.bbmodel").write_text(json.dumps(doc, indent=1))
    short = stem[len("npc_"):]
    manifest = {"entity": stem, "generator": "art_npcs", "geometry_identifier": f"geometry.fendas.{stem}",
                "animations": [], "textures": {"color": f"npc/{short}", "glow": f"npc/{short}_glow",
                                               "mer": f"npc/{short}_mer"}}
    (HERE / "npc" / f"{stem}.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(stem, "cubos:", len(elements), "atlas:", max(y + h for _, y, _, h in rects.values()))


def skeleton(m, head_z=-1.5):
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 24, 0))
    m.bone("head", "body", (0, 24.5, head_z))
    m.bone("rightArm", "body", (-6.5, 23.5, 0))
    m.bone("leftArm", "body", (6.5, 23.5, 0))
    m.bone("rightLeg", "root", (-2.8, 13, 0))
    m.bone("leftLeg", "root", (2.8, 13, 0))


def side_of(sx):
    return ("rightArm", "r") if sx < 0 else ("leftArm", "l")


def armbox(m, sx, name, a, b, y0, y1, z0, z1, paint, rot=None, pivot=None):
    """caixa de braco escrita com x "para fora" (positivo) dos dois lados."""
    bone, s = side_of(sx)
    m.box(bone, f"{name}_{s}", (min(a * sx, b * sx), y0, z0), (max(a * sx, b * sx), y1, z1), paint, rot, pivot)


# ================================================================ r0 MERCADOR
def mercador():
    m = Model()
    skeleton(m)
    m.bone("tail", "body", (0, 13.5, 2.4))
    m.bone("earsAnim", "head", (0, 28.5, -1))
    DARK, MID, TAN, LIGHT = "4a3526", "6b4c34", "8f7152", "b59a73"
    PANTS, LEATHER = "4a4a2e", "704626"
    ivory = bone_("e0cfa4")

    # pernas: patas, canelas listradas, calca verde esfarrapada (joelho a frente)
    m.pair(LEGS, "pata", (-5.2, 0, -3.6), (-.9, 2.2, 2.0), fur("6e4c38"))
    m.pair(LEGS, "dedos", (-5.0, 0, -4.4), (-1.1, 1.4, -3.6), bands("8a6450", "3e281c", 9, 1, 0))
    m.pair(LEGS, "canela", (-4.8, 1.8, -1.4), (-1.3, 7.0, 2.0), bands("80543a", "462a1c", 4, 2),
           rot=[-7, 0, 0], pivot=[-3, 2, .3])
    m.pair(LEGS, "calca_barra", (-5.4, 4.8, -2.7), (-.6, 8.2, 2.3), ragged(tipped(PANTS, "77724a", 2), 1.2, 3))
    m.pair(LEGS, "coxa", (-5.0, 7.4, -2.4), (-.7, 13.4, 2.1), fur(PANTS), rot=[5, 0, 0], pivot=[-3, 13, 0])

    # tronco curvado: quadril, ventre, peito para a frente, corcova
    coat = fur("69492f")
    m.box("body", "quadril", (-4.8, 12.2, -2.6), (4.8, 15.6, 2.8), fur(DARK))
    m.box("body", "ventre", (-4.9, 15.2, -2.9), (4.9, 20.4, 2.9), coat)
    m.box("body", "peito", (-6.0, 19.4, -3.8), (6.0, 25.2, 2.6), coat)
    m.box("body", "corcova", (-5.2, 22.6, 0), (5.2, 26.6, 3.8), fur(DARK))
    m.pair(("body", "body"), "colete", (-5.6, 15.4, -4.2), (-2.0, 24.2, -3.6), ragged(tipped(MID, TAN, 1), .7))
    m.box("body", "gola_pelo", (-3.6, 21.8, -4.4), (3.6, 24.8, -3.6), stripes_at(ragged(fur(DARK), 1.4, 5), "8a5c34", [(0, 0, 1, .2)]))
    m.pair(("body", "body"), "alca", (-4.6, 16.0, -4.7), (-3.2, 25.6, -4.1), strap())
    m.pair(("body", "body"), "alca_cima", (-4.6, 25.0, -4.4), (-3.2, 26.8, 3.4), strap())
    # colar de dentes (cordao pintado na gola)
    for n, x, y, ln, a in (("a", -3.4, 20.3, 1.8, -28), ("b", -2.0, 19.6, 2.0, -14), ("c", -.6, 18.6, 2.8, 0),
                           ("d", .8, 19.6, 2.0, 14), ("e", 2.2, 20.3, 1.8, 28)):
        m.box("body", f"dente_{n}", (x, y, -5.05), (x + 1.2, y + ln, -3.7), ivory, rot=[0, 0, a],
              pivot=[x + .6, y + ln, -4.9])
    m.box("body", "cinto", (-5.7, 14.4, -4.5), (5.7, 16.4, 3.4), strap(LEATHER, "9a6a40"))
    m.box("body", "fivela", (-1.6, 14.0, -5.0), (1.6, 16.8, -4.5),
          pixmap(["mmmmmm", "mmmmmm", "mkkkkm", "mkkkkm", "mmmmmm"], {"m": "a9a8a0", "k": "4a3426"}))
    m.pair(("body", "body"), "bolsa", (-7.4, 12.4, -4.9), (-4.0, 16.2, -2.4), fur("6e3c20", .6))
    m.pair(("body", "body"), "bolsa_aba", (-7.6, 14.6, -5.2), (-3.8, 16.8, -2.4), painted(fur("8a4e28", .5), ["......", "..mm..", "..mm..", "......"], {"m": "a8a69c"}))
    # casaco: abas da frente e traseira compridas
    m.pair(("body", "body"), "aba", (-5.6, 7.6, -3.9), (-2.0, 14.8, -3.0), ragged(tipped(MID, LIGHT, 2), 1.3, 1),
           rot=[4, 0, -3], pivot=[-3.8, 14.8, -3.4])
    m.pair(("body", "body"), "aba_lado", (-5.9, 8.4, -3.2), (-4.9, 14.8, 3.0), ragged(tipped(MID, TAN, 2), 1.3, 7))
    m.box("body", "aba_tras", (-5.2, 7.2, 2.4), (5.2, 14.8, 3.5), ragged(tipped("523a2a", LIGHT, 2), 1.5, 4))
    m.box("tail", "rabo", (-1.3, 8.4, 2.6), (1.3, 13.8, 4.6), ragged(tipped(DARK, LIGHT, 3), 1.0),
          rot=[-14, 0, 0], pivot=[0, 13.5, 2.6])

    # mochila: corpo, tampas, fivelas, bolsos laterais, saco de pelo cinza, rolo de cobertor
    pack_ = fur("7b5230", .7)
    m.box("body", "mochila", (-5.4, 13.8, 3.6), (5.4, 26.0, 8.4), pack_)
    m.box("body", "moch_aba_cima", (-5.0, 21.4, 7.8), (5.0, 25.6, 9.4), fur("8c6038", .6))
    m.box("body", "moch_aba_baixo", (-4.6, 14.8, 7.8), (4.6, 20.2, 9.6), fur("865a34", .6))
    def buckled(f, u, v, W, H):
        """tira com as duas fivelas de prata pintadas."""
        if f == "south":
            for y in (17.4, 22.0):
                top = round((26.2 - (y + 1.8)) / 11.8 * H)
                if top <= v < top + 4:
                    return hexc("c4c2b8" if v in (top, top + 3) or u in (0, W - 1) else "7a5a40")
        return strap()(f, u, v, W, H)
    for n, x in (("e", -3.6), ("d", 2.2)):
        m.box("body", f"moch_tira_{n}", (x, 14.4, 9.3), (x + 1.4, 26.2, 10.0), buckled)
    m.pair(("body", "body"), "moch_bolso", (-6.8, 14.8, 4.4), (-5.4, 20.0, 7.8), fur("8a5a32", .6))
    m.box("body", "moch_pelego", (-7.4, 15.4, 5.0), (-6.6, 19.4, 8.2), ragged(fur("a89c88"), 1.1))

    def roll(f, u, v, W, H):
        c = hexc("b09064")
        if f in ("east", "west"):
            r = min(u, v, W - 1 - u, H - 1 - v)
            return tone(c, (.18, -.34, .08, -.28, .12, -.2)[min(r, 5)])
        return fur("a5845a", .8)(f, u, v, W, H)
    m.box("body", "rolo", (-7.6, 26.0, 3.8), (7.6, 30.8, 8.6), roll)
    for n, x in (("e", -4.4), ("d", 3.0)):
        m.box("body", f"rolo_tira_{n}", (x, 25.6, 3.5), (x + 1.4, 31.2, 8.9), strap())

    # bracos: ombreira de pele, pelo escuro, punho claro, mao rosada
    for sx in (-1, 1):
        piv = [sx * 6.5, 23.5, 0]
        armbox(m, sx, "ombro_pele", 5.4, 9.8, 20.4, 26.0, -3.0, 2.8, ragged(tipped(TAN, "a98a64", 2), 1.3, sx + 2),
               [0, 0, 9 * sx], piv)
        armbox(m, sx, "braco", 6.0, 9.0, 17.0, 23.6, -2.0, 1.8, fur("402c20"))
        armbox(m, sx, "antebraco", 6.2, 9.4, 12.0, 18.0, -2.6, 1.0, fur("4c3426"))
        armbox(m, sx, "punho_pele", 5.8, 9.8, 12.8, 16.0, -3.0, 1.4, ragged(tipped("6b4c34", LIGHT, 3), 1.2, 6))
        armbox(m, sx, "mao", 6.2, 9.3, 9.6, 12.4, -2.7, .7, fur("8c604c"))

    # feixe de lenha na mao: toras separadas (secao em cruz = ponta redonda), comprimentos variados
    def log(bark, cut):
        k, c = hexc(bark), hexc(cut)

        def p(f, u, v, W, H):
            if f in ("north", "south"):
                dx, dy = abs(u + .5 - W / 2) / (W / 2), abs(v + .5 - H / 2) / (H / 2)
                r = max(dx, dy)
                if r > .76:
                    return tone(k, .04 if v < H / 2 else -.22)
                if r < .25:
                    return tone(c, -.22)
                return tone(c, .2 if v < H / 2 else .02)
            col = tone(k, .24 if f == "up" else -.3 if f == "down" else 0)
            if f in ("east", "west"):
                col = tone(col, .14 if v == 0 else -.34 if v == H - 1 else 0)
            return tone(col, -.18) if (u // 3 + v * 2) % 5 == 0 else col
        return p
    rope = fur("d6bc84", .4)
    for n, x, y, z0, z1, bark in (("a", -10.6, 3.4, -6.8, 1.0, "68401f"), ("b", -7.9, 3.5, -5.2, 2.4, "8c5e34"),
                                  ("c", -11.0, 6.0, -5.4, 3.0, "94663a"), ("e", -8.3, 6.1, -7.8, .4, "5e3a22"),
                                  ("g", -9.6, 8.4, -5.0, 1.4, "805030")):
        paint = log(bark, "d8a866")
        m.box("rightArm", f"lenha_{n}_h", (x - 1.25, y - .72, z0), (x + 1.25, y + .72, z1), paint)
        m.box("rightArm", f"lenha_{n}_v", (x - .72, y - 1.25, z0 + .1), (x + .72, y + 1.25, z1 - .1), paint)
    for n, z in (("f", -4.2), ("t", -.6)):
        m.box("rightArm", f"corda_{n}", (-12.45, 2.0, z), (-6.55, 9.8, z + .7),
              lambda f, u, v, W, H: None if f in ("north", "south") else rope(f, u, v, W, H))

    def handle(f, u, v, W, H):
        if f in ("north", "south"):
            off = abs(u + .5 - W / 2) - (v / max(1, H - 1)) * (W / 2 - 1)
            return rope(f, u, v, W, H) if -1.2 <= off <= .8 or v == 0 and abs(u + .5 - W / 2) < 1.5 else None
        return rope(f, u, v, W, H) if f == "up" else None
    m.box("rightArm", "alca_feixe", (-10.4, 9.4, -2.0), (-7.2, 11.4, -1.2), handle)

    # cabeca: pelo escuro, mascara de cranio saliente, orelhas laterais, galhada
    hood = fur("56392a")
    m.box("head", "cabeca", (-4.4, 23.6, -5.0), (4.4, 32.0, 2.4), hood)
    mask = pixmap([".aaaaaaaaaaaa.", "aaaaaaaaaaaaaa", "aaaaaaaaaaaaaa", "bkkkkbaabkkkkb", "akkkkkaakkkkka",
                   "aqkkkbaabkkkqa", "aaabbbaabbbaaa", ".aaaaakkaaaaa.", "..baaakkaaab.."],
                  {"a": "e4d3a8", "b": "bfa97e", "k": "1a100a", "q": "e8a830"}, glow="q",
                  base=lambda *a: None)
    m.box("head", "mascara", (-3.5, 26.6, -6.0), (3.5, 31.2, -5.0), per(ivory, north=mask))
    m.box("head", "focinho", (-2.0, 24.6, -7.0), (2.0, 27.8, -5.4),
          painted(ivory, ["........", "..kkkk..", "..kkkk..", "...kk...", "........", "bkbbbbkb"],
                  {"k": "24140c", "b": "b29a70"}))
    m.pair(("head", "head"), "presa", (-1.8, 22.8, -6.8), (-.7, 24.8, -5.8), ivory)
    m.pair(("head", "head"), "bochecha", (-4.8, 23.4, -5.4), (-2.8, 26.6, -2.0), ragged(fur(MID), 1.2))
    m.pair(("earsAnim", "earsAnim"), "orelha", (-7.6, 28.2, -2.6), (-4.2, 30.6, -.6),
           painted(fur("7a5040"), ["......", ".pppp.", "..ppp.", "......"], {"p": "a4705c"}), rot=[0, 0, -18],
           pivot=[-4.3, 29, -1.6])
    def antler(h):
        """galhada continua: sem bordas nas pontas de cada trecho, so um lado em sombra."""
        c = hexc(h)

        def p(f, u, v, W, H):
            if f in ("up", "down"):
                return c
            return tone(c, .1 if u == 0 else -.14 if u == W - 1 else 0)
        return p
    horn, tip = antler("a07c4e"), antler("b4925f")

    def seg(name, p0, p1, w, mat):
        """galho: barra de p0 ate p1 no plano da frente, sobrando meia largura em cada ponta."""
        (x0, y0), (x1, y1) = p0, p1
        ln = math.hypot(x1 - x0, y1 - y0) + w * .8
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        m.pair(("head", "head"), "chifre_" + name, (cx - w / 2, cy - ln / 2, -2.2 - w / 2),
               (cx + w / 2, cy + ln / 2, -2.2 + w / 2), mat,
               rot=[0, 0, round(math.degrees(math.atan2(x0 - x1, y1 - y0)), 1)], pivot=[cx, cy, -2.2])
    seg("base", (-2.6, 31.4), (-4.6, 34.2), 1.6, horn)
    seg("haste", (-4.6, 34.2), (-6.8, 36.6), 1.5, horn)
    seg("alto", (-6.8, 36.6), (-6.8, 39.6), 1.3, horn)
    seg("bico", (-6.8, 39.6), (-5.6, 41.4), 1.0, tip)
    seg("ramo_fora", (-6.8, 36.6), (-9.6, 37.0), 1.1, horn)
    seg("ramo_fora_p", (-9.6, 37.0), (-10.0, 39.4), 1.0, tip)
    seg("ramo_dentro", (-4.6, 34.2), (-4.2, 38.0), 1.1, tip)
    write(mirror(m), "npc_mudapele_r0", metals=("fivela",), gain=1.17)


# ================================================================ r1 MESTRE
def mestre():
    m = Model()
    skeleton(m)
    m.bone("tail", "body", (0, 13.5, 2.0))
    m.bone("earsAnim", "head", (0, 31, -1))
    m.bone("mantle", "body", (0, 25.5, 2.6))
    SKIN, PELT, PELT_D, BLUE = "9c7c66", "7e5232", "55371f", "3f6c9c"
    ivory = bone_("ded0a8")

    def paint(marks, base=SKIN):
        return stripes_at(soft(base), BLUE, marks)

    # pernas nuas pintadas, joelho a frente, tornozelos enrolados
    m.pair(LEGS, "pata", (-4.9, 0, -3.6), (-1.0, 2.0, 1.8), soft("a08068"))
    m.pair(LEGS, "dedos", (-4.6, 0, -4.4), (-1.3, 1.2, -3.6), bands("a08068", "6e5040", 9, 1, 0))
    m.pair(LEGS, "canela", (-4.3, 1.6, -.9), (-1.5, 7.6, 2.1),
           paint([(.1, .3, .55, .45), (.55, .5, .9, .62)]), rot=[-14, 0, 0], pivot=[-2.9, 2, .6])
    m.pair(LEGS, "tornozelo", (-4.7, 2.2, -1.1), (-1.1, 4.6, 2.4), bands("6a442a", "3a2214", 3, 1, 1))
    m.pair(LEGS, "coxa", (-4.9, 6.6, -2.7), (-.9, 13.2, 1.5),
           paint([(.1, .15, .45, .28), (.45, .28, .65, .55), (.65, .55, .9, .68)]),
           rot=[12, 0, 0], pivot=[-2.9, 13, 0])

    # tronco nu pintado
    m.box("body", "quadril", (-4.3, 12.2, -2.3), (4.3, 15.4, 2.5), soft(SKIN))
    m.box("body", "ventre", (-4.0, 15.0, -2.6), (4.0, 20.4, 2.4),
          paint([(0, .15, .3, .35), (.7, .15, 1, .35), (.12, .55, .38, .72), (.62, .55, .88, .72)]))
    m.box("body", "peito", (-5.6, 19.6, -3.4), (5.6, 25.2, 2.4), paint([(.05, .5, .3, .66), (.7, .5, .95, .66)]))
    m.box("body", "colete", (-5.9, 21.0, -3.8), (5.9, 25.4, 2.8), ragged(fur(PELT_D), 1.5, 3))
    m.pair(("body", "body"), "colete_tira", (-4.8, 18.0, -3.9), (-3.0, 22.0, -3.1), ragged(fur(PELT), 1.0, 8))
    m.box("body", "tira_peito", (-4.6, 18.0, -3.1), (4.6, 19.0, 2.8), strap("5a3018", "7a4a28"))
    # colar de presas com pingente azul
    m.pair(("body", "body"), "cordao", (-3.8, 21.4, -4.5), (-.2, 22.1, -3.8), strap("3a2014", "5a3418"),
           rot=[0, 0, -24], pivot=[-.2, 21.7, -4.1])
    for n, x, y, a in (("a", -3.9, 21.2, -40), ("b", -2.5, 20.0, -20), ("d", 1.3, 20.0, 20), ("e", 2.7, 21.2, 40)):
        m.box("body", f"presa_colar_{n}", (x, y, -4.8), (x + 1.2, y + 2.2, -4.1), ivory, rot=[0, 0, a],
              pivot=[x + .6, y + 1.8, -4.4])
    m.box("body", "pingente", (-.9, 17.8, -4.4), (.9, 21.6, -3.3),
          painted(ivory, ["....", "....", "bbbb", "....", "....", "....", "...."], {"b": "4a88b8"}))

    # cinto de contas de osso, bolsa, tanga longa, abas
    m.box("body", "cinto", (-5.0, 13.8, -3.4), (5.0, 15.8, 3.2), strap("55301a", "7c4c2a"))
    for i, x in enumerate((-3.4, -1.2, 1.0)):
        m.box("body", f"conta_{i}", (x, 14.3, -3.8), (x + 1.2, 15.3, -3.4), ivory)
        m.box("body", f"conta_tras_{i}", (x, 14.3, 3.2), (x + 1.2, 15.3, 3.6), ivory)
    m.pair(("body", "body"), "osso_cinto", (-4.6, 11.8, -4.1), (-3.6, 15.0, -3.4), ivory, rot=[0, 0, 8],
           pivot=[-4.1, 15, -3.7])
    m.box("body", "osso_no_a", (2.6, 13.2, -4.2), (5.2, 14.4, -3.5), ivory)
    m.box("body", "bolsa", (-6.8, 11.6, -3.0), (-4.6, 15.4, 0), fur("5a2e18", .6))
    m.box("body", "tanga", (-3.0, 9.0, -3.7), (3.0, 14.0, -2.9), ragged(fur(PELT), .8, 1))
    m.box("body", "tanga_ponta", (-1.8, 6.0, -3.8), (1.8, 9.6, -3.0), ragged(fur(PELT), 1.6, 5))
    m.pair(("body", "body"), "saia_lado", (-5.4, 8.6, -3.1), (-2.8, 14.2, -2.3), ragged(fur(PELT_D), 1.5, 2),
           rot=[0, 0, -6], pivot=[-4, 14, -2.7])
    m.pair(("body", "body"), "saia_flanco", (-5.2, 8.8, -2.5), (-4.4, 14.2, 2.7), ragged(fur(PELT), 1.5, 9))
    m.box("body", "tanga_tras", (-4.4, 9.4, 2.4), (4.4, 14.2, 3.4), ragged(fur(PELT), 1.0, 6))
    m.box("body", "tanga_tras_ponta", (-2.2, 6.2, 2.6), (2.2, 10.0, 3.3), ragged(fur(PELT), 1.6, 2))
    m.box("tail", "rabo", (-1.0, 6.6, 1.6), (1.0, 13.6, 2.6), ragged(fur(PELT_D), 1.2))

    # manto de pele nas costas
    m.box("mantle", "manto_cima", (-5.4, 20.2, 2.4), (5.4, 26.0, 4.6), ragged(fur(PELT), 1.2, 4))
    m.box("mantle", "manto_baixo", (-4.0, 17.4, 3.0), (4.0, 22.0, 4.3), ragged(fur(PELT), 1.6, 11))

    # bracos pintados com faixas; o braco da figura a esquerda avanca e segura o cajado
    arm_paint = paint([(0, .2, 1, .36), (.45, .36, 1, .48)])
    fore_paint = paint([(.3, .05, .8, .18)])
    wrap = bands("6a3c22", "c4ac80", 4, 1, 1)
    for sx in (-1, 1):
        piv = [sx * 6.5, 23.5, 0]
        armbox(m, sx, "ombro_pele", 5.0, 9.6, 21.2, 26.2, -2.8, 2.8, ragged(fur(PELT), 1.3, sx + 4),
               [0, 0, 12 * sx], piv)
        armbox(m, sx, "braco", 5.8, 8.6, 17.0, 23.6, -1.6, 1.6, arm_paint)
        dx = 1.2 if sx < 0 else 0
        ang = 58 if sx < 0 else 8
        rot, elbow = [ang, 0, 0], [sx * 7.2, 17.6, 0]
        armbox(m, sx, "antebraco", 5.9 + dx, 8.5 + dx, 12.2, 18.0, -1.3, 1.3, fore_paint, rot, elbow)
        armbox(m, sx, "bracadeira", 5.6 + dx, 8.8 + dx, 12.4, 15.6, -1.65, 1.65, wrap, rot, elbow)
        armbox(m, sx, "mao", 5.6 + dx, 8.9 + dx, 9.4, 12.6, -1.7, 1.6, soft("a88870"), rot, elbow)

    # cajado: canela de osso embaixo, haste enrolada, cranio com bico em cima
    a = math.radians(58)
    hy, hz = 17.6 - 6.6 * math.cos(a), -6.6 * math.sin(a)
    x, z = -9.6, round(hz - .2, 2)

    def shaft(n, y0, y1, r, mat):
        m.box("rightArm", n, (x - r, y0, z - r), (x + r, y1, z + r), mat)
    shaft("cajado_pe", 0, 1.4, 1.1, ivory)
    shaft("cajado_osso", 1.2, 9.4, .6, ivory)
    shaft("cajado_no", 8.8, 10.2, 1.0, ivory)
    shaft("cajado_haste", 10.0, 29.0, .7, bands("5c3820", "2e1a0e", 4, 2, 0))
    shaft("cajado_faixa_a", 22.6, 24.2, 1.0, ivory)
    shaft("cajado_faixa_b", 26.4, 28.0, 1.05, ivory)
    m.box("rightArm", "cajado_conta", (x - 2.0, 20.6, z - .4), (x - 1.0, 24.4, z + .4), ivory)
    m.box("rightArm", "cajado_conta_fio", (x - 1.6, 23.6, z - .3), (x - .6, 24.6, z + .3), ivory)
    skull = painted(ivory, [".........", ".........", ".kkk.kkk.", ".kkk.kkk.", ".kk...kk.", ".........", "........."],
                    {"k": "1c100a"})
    side = painted(ivory, ["..........", "..........", ".kkk......", ".kkk......", "..........", "..........",
                           ".........."], {"k": "1c100a"}, faces=("east",))
    side_w = painted(ivory, ["..........", "..........", "......kkk.", "......kkk.", "..........", "..........",
                             ".........."], {"k": "1c100a"}, faces=("west",))
    m.box("rightArm", "cranio", (x - 2.4, 28.8, z - 2.4), (x + 2.4, 33.6, z + 2.0),
          per(ivory, north=skull, east=side, west=side_w))
    m.box("rightArm", "cranio_bico", (x - 1.1, 28.2, z - 4.8), (x + 1.1, 30.6, z - 2.4),
          painted(bone_("c4ae7c"), ["kkkk", "....", ".kk.", "....", "kwwk"], {"k": "2a1a10", "w": "eee0bc"}))
    m.box("rightArm", "cranio_dente", (x - .8, 27.0, z - 4.2), (x + .8, 28.4, z - 2.0), ivory)

    # cabeca: capuz de pele com faixa amarrada, mascara pintada, orelhas altas
    hood = fur(PELT)
    m.box("head", "cabeca", (-3.8, 23.8, -4.6), (3.8, 31.8, 1.8), soft(SKIN))
    m.box("head", "capuz_topo", (-4.4, 30.6, -4.6), (4.4, 32.8, 2.8), hood)
    m.box("head", "capuz_tras", (-4.4, 24.6, 1.2), (4.4, 31.0, 3.4), ragged(hood, 1.4, 1))
    m.pair(("head", "head"), "capuz_lado", (-4.5, 25.0, -3.6), (-3.6, 31.0, 1.4), ragged(hood, 1.5, 6))
    m.box("head", "faixa", (-4.7, 29.0, -4.0), (4.7, 30.2, 3.7), strap("4a2414", "6e3c20"))
    m.box("head", "faixa_no", (-1.0, 28.6, 3.6), (1.0, 30.4, 4.3), strap("5a2c18", "7c4422"))
    m.pair(("head", "head"), "faixa_ponta", (-1.6, 26.4, 3.5), (-.6, 29.2, 4.0), strap("4a2414", "6e3c20"),
           rot=[0, 0, -18], pivot=[-.8, 29, 3.7])
    m.pair(("head", "head"), "cordel", (-5.0, 22.0, -4.6), (-4.2, 29.4, -3.8), bands("5a3018", "ded0a8", 9, 2, 8))
    mask = pixmap(["aaaabaaaabaaaa", "aabaaabbaaabaa", "aaabaaaaaabaaa", "aabaabaabaabaa", "akkkkkaakkkkka",
                   "akkkqkaakqkkka", "akkkkkaakkkkka", "aaabaaaaaabaaa", "aabaaakkaaabaa", "aaaaaakkaaaaaa"],
                  {"a": "e2d2a8", "b": BLUE, "k": "160e0a", "q": "58b0e8"}, glow="q")
    m.box("head", "mascara", (-3.5, 26.2, -5.6), (3.5, 31.4, -4.6), per(ivory, north=mask))
    m.box("head", "focinho", (-1.8, 23.4, -6.2), (1.8, 26.6, -4.6),
          painted(ivory, ["ab....ba", ".b....b.", "........", "........", "..k..k..", "kkbkkbkk"],
                  {"a": "4a78a8", "b": "4a78a8", "k": "2a1a10"}))
    m.pair(("head", "head"), "presa", (-1.6, 22.0, -5.9), (-.6, 23.6, -5.0), ivory)
    m.box("head", "queixo", (-2.4, 22.8, -4.8), (2.4, 24.6, -3.8), paint([(.1, .2, .35, .7), (.65, .2, .9, .7)]))
    piv = [-3.2, 32, -1]
    m.pair(("earsAnim", "earsAnim"), "orelha", (-5.2, 32.0, -2.2), (-2.4, 35.0, -.4),
           painted(fur(PELT), ["......", "..ii..", "..iii.", "..iii.", "...ii.", "......"], {"i": "4a2820"}),
           rot=[0, 0, 22], pivot=piv)
    m.pair(("earsAnim", "earsAnim"), "orelha_meio", (-5.0, 34.8, -1.9), (-3.0, 36.6, -.7), fur("8a5c40"),
           rot=[0, 0, 22], pivot=piv)
    m.pair(("earsAnim", "earsAnim"), "orelha_ponta", (-4.8, 36.4, -1.7), (-3.6, 38.0, -.9), fur("9a7054"),
           rot=[0, 0, 22], pivot=piv)
    m.box("earsAnim", "brinco_osso", (5.2, 32.4, -2.5), (6.8, 33.4, -1.2), ivory, rot=[0, 0, 18],
          pivot=[5.4, 33, -1.8])
    write(mirror(m), "npc_mudapele_r1", gain=1.13)


# ================================================================ r2 MISSOES (raposa)
def raposa():
    m = Model()
    skeleton(m, head_z=-1.0)
    m.bone("mantle", "body", (0, 24.5, 2.6))
    m.bone("tail", "body", (0, 15.0, 2.4))
    m.bone("earsAnim", "head", (0, 32, -.5))
    ORANGE, ORANGE_D, CREAM, BROWN, TIP = "d4701f", "a85018", "eaddc2", "5a2e14", "2a170e"
    CAPE, CAPE_D, OLIVE = "7a6a50", "5e503a", "5e5039"
    orange, cream = fur(ORANGE, .8), fur(CREAM, .5)
    dip = tipped(ORANGE, BROWN, 6)

    # pernas digitigradas: pata escura, canela laranja/marrom, calca oliva esfarrapada
    m.pair(LEGS, "pata", (-4.6, 0, -3.8), (-1.2, 1.8, 1.0), fur(BROWN))
    m.pair(LEGS, "dedos", (-4.3, 0, -4.5), (-1.5, 1.1, -3.8), bands(BROWN, TIP, 9, 1, 0))
    m.pair(LEGS, "jarrete", (-4.0, 1.4, -.8), (-1.8, 5.0, 1.8), fur("6e3616"), rot=[-22, 0, 0],
           pivot=[-2.9, 1.6, .5])
    m.pair(LEGS, "canela", (-4.2, 4.2, -.6), (-1.6, 8.4, 2.4), tipped(ORANGE_D, BROWN, 4), rot=[22, 0, 0],
           pivot=[-2.9, 6.4, .9])
    m.pair(LEGS, "calca_barra", (-5.0, 6.2, -2.8), (-.8, 9.4, 1.8), ragged(fur("4a3c28"), 1.4, 2))
    m.pair(LEGS, "coxa", (-4.8, 8.4, -2.4), (-.9, 13.4, 2.0), fur(OLIVE))

    # tronco laranja com peito creme
    m.box("body", "quadril", (-4.3, 12.2, -2.3), (4.3, 15.4, 2.5), fur(OLIVE))
    m.box("body", "ventre", (-4.2, 15.0, -2.7), (4.2, 20.4, 2.4), orange)
    m.box("body", "peito", (-5.2, 19.6, -3.2), (5.2, 24.8, 2.6), orange)
    m.box("body", "creme_baixo", (-2.6, 16.6, -3.1), (2.6, 20.4, -2.6), ragged(cream, .5, 3))
    m.box("body", "creme_cima", (-3.4, 19.4, -3.7), (3.4, 23.6, -3.1), ragged(cream, 1.0, 8))
    m.box("body", "cinto", (-4.9, 14.4, -3.5), (4.9, 16.8, 3.0), strap("46301c", "6a4a2a"))
    m.box("body", "cinto_fivela", (1.6, 14.8, -3.9), (3.2, 16.2, -3.5), flat("8a7038"))
    # saia: abas claras na frente, panos oliva dos lados e atras
    for sx_name, off in (("frente", 1),):
        m.pair(("body", "body"), "aba_" + sx_name, (-5.0, 9.4, -3.7), (-1.4, 14.8, -2.8),
               ragged(tipped(OLIVE, "a58560", 3), 1.4, off), rot=[3, 0, -4], pivot=[-3.2, 14.8, -3.2])
    m.pair(("body", "body"), "aba_clara", (-5.3, 11.0, -3.9), (-3.4, 14.6, -3.3), ragged(fur("9c7c58"), 1.3, 4),
           rot=[0, 0, -10], pivot=[-4.2, 14.6, -3.6])
    m.pair(("body", "body"), "aba_flanco", (-5.4, 8.8, -3.0), (-4.3, 14.8, 2.8), ragged(fur(OLIVE), 1.5, 7))
    m.box("body", "aba_tras", (-4.6, 8.8, 2.3), (4.6, 14.8, 3.2), ragged(fur("4c3f2c"), 1.6, 5))

    # capuz caido, gola, broche e capa rasgada
    hoodc = fur(CAPE, .9)
    m.box("body", "gola", (-4.8, 22.6, -4.0), (4.8, 25.6, 3.4), hoodc)
    m.box("body", "gola_bico", (-2.0, 20.2, -4.4), (2.8, 23.4, -3.6), ragged(fur(CAPE_D), 1.6, 1))
    m.pair(("body", "body"), "pelerine", (-6.4, 21.4, -4.2), (-1.8, 24.6, -3.4), ragged(hoodc, 1.1, 6),
           rot=[0, 0, 12], pivot=[-2, 24.4, -3.8])
    m.box("body", "broche", (-.9, 22.4, -4.9), (.9, 24.0, -4.3),
          pixmap(["gggg", "gddg", "gggg"], {"g": "c4a24c", "d": "6a5020"}))
    m.box("mantle", "capuz_dobra", (-4.6, 22.0, 3.2), (4.6, 25.4, 5.6), hoodc)
    m.box("mantle", "capuz_fundo", (-3.2, 20.6, 3.4), (3.2, 22.4, 5.0), fur(CAPE_D))
    m.box("mantle", "capa", (-6.0, 14.4, 2.7), (6.0, 23.0, 3.5), ragged(fur(CAPE), 1.8, 3))
    m.pair(("mantle", "mantle"), "capa_aba", (-7.2, 12.4, 1.8), (-4.8, 21.8, 2.7), ragged(fur(CAPE_D), 2.0, 10),
           rot=[0, 0, -5], pivot=[-5.6, 21.8, 2.2])

    # bracos: ombro de pano, laranja com antebraco e mao escuros
    for sx in (-1, 1):
        piv = [sx * 6.0, 23.0, 0]
        armbox(m, sx, "ombro_pano", 4.8, 9.2, 20.2, 24.8, -2.6, 2.6, ragged(hoodc, 1.0, sx + 6), [0, 0, 14 * sx], piv)
        rot = [0, 0, 8 * sx]
        armbox(m, sx, "braco", 5.4, 8.0, 16.4, 22.8, -1.6, 1.5, orange, rot, piv)
        armbox(m, sx, "antebraco", 5.3, 8.1, 12.0, 17.4, -2.0, 1.1, dip, rot, piv)
        armbox(m, sx, "luva_pelo", 5.1, 8.3, 11.2, 14.0, -2.3, 1.4, ragged(fur(BROWN), .8, 4), rot, piv)
        armbox(m, sx, "mao", 5.3, 8.1, 9.4, 12.0, -2.4, .9, fur("46220f"), rot, piv)

    # rabo grosso em tres trechos com ponta branca, curvado para a direita da figura
    m.box("tail", "rabo_raiz", (-1.0, 12.6, 2.2), (2.2, 15.8, 6.4), orange, rot=[34, 20, 0], pivot=[0, 14.4, 2.4])
    m.box("tail", "rabo_meio", (.2, 8.0, 3.8), (4.8, 12.8, 9.4), orange, rot=[30, 22, 0], pivot=[2.2, 11, 5.0])
    m.box("tail", "rabo_bojo", (2.0, 6.6, 7.0), (6.8, 11.4, 11.4), tipped(ORANGE, CREAM, 3), rot=[8, 28, 0],
          pivot=[4.0, 9, 7.6])
    m.box("tail", "rabo_ponta", (3.8, 6.8, 10.2), (8.0, 11.0, 14.0), fur("efe8da", .5), rot=[-6, 30, 0],
          pivot=[5.6, 9, 10.4])
    m.box("tail", "rabo_fim", (5.0, 7.8, 13.0), (7.4, 10.2, 15.4), fur("f4efe4", .5), rot=[-6, 30, 0],
          pivot=[5.6, 9, 10.4])

    # cabeca: larga, mascara creme em aros, tufos brancos, focinho com boca aberta
    face = painted(orange, ["..................", "..................", "..................", ".........a........",
                            "..................", "..................", "..................", "..................",
                            "..................", "..................", "aaaaaaa....aaaaaaa", "aaaaaaaa..aaaaaaaa",
                            "aaaaaaaaaaaaaaaaaa", "aaaaaaaaaaaaaaaaaa"], {"a": CREAM})
    m.box("head", "cabeca", (-4.6, 25.0, -4.4), (4.6, 32.4, 3.0), per(orange, north=face))
    eye = pixmap(["aaaaaaa", "aooooaa", "aqkkkoa", "akkkkoa", "akkkkoa", "aaaaaaa"],
                 {"a": "ecdcb0", "o": ORANGE_D, "k": "170c08", "q": "f4c050"}, glow="q")
    eye_l = pixmap(["aaaaaaa", "aaooooa", "aokkkqa", "aokkkka", "aokkkka", "aaaaaaa"],
                   {"a": "ecdcb0", "o": ORANGE_D, "k": "170c08", "q": "f4c050"}, glow="q")
    m.box("head", "aro_olho_r", (-4.3, 28.0, -5.0), (-.9, 31.0, -4.4), per(cream, north=eye))
    m.box("head", "aro_olho_l", (.9, 28.0, -5.0), (4.3, 31.0, -4.4), per(cream, north=eye_l))
    m.box("head", "ponte", (-1.2, 27.4, -5.4), (1.2, 29.6, -4.4), orange)
    m.box("head", "focinho", (-1.7, 26.6, -8.2), (1.7, 28.4, -4.4),
          painted(per(orange, down=fur("5a1c1c", .3)), ["......", "......", "cccccc", "cccccc"], {"c": CREAM},
                  faces=("north", "east", "west")))
    m.box("head", "nariz", (-.9, 27.4, -8.7), (.9, 28.8, -7.8), flat("18100c"))
    m.box("head", "boca_fundo", (-1.4, 23.8, -5.4), (1.4, 26.8, -4.4),
          painted(fur("5a1c1c", .3), ["ww..ww", "......", "......", "..rr..", ".rrrr.", "rrrrrr"], {"w": "f4efe4", "r": "a8484a"}))
    m.pair(("head", "head"), "dente", (-1.5, 25.8, -7.8), (-.8, 26.8, -7.0), flat("f4efe4"))
    m.box("head", "mandibula", (-1.3, 23.2, -7.2), (1.3, 24.3, -4.2),
          painted(cream, ["r..r..", "......"], {"r": "7a2a2a"}, faces=("up",)), rot=[-9, 0, 0],
          pivot=[0, 25, -4.4])
    m.pair(("head", "head"), "tufo_a", (-6.4, 25.6, -4.6), (-3.2, 27.8, -1.4), cream)
    m.pair(("head", "head"), "tufo_b", (-7.4, 26.0, -4.0), (-6.2, 27.0, -2.0), cream)
    m.pair(("head", "head"), "tufo_c", (-5.4, 24.4, -4.8), (-1.6, 26.0, -2.8), ragged(cream, 1.0, 5))
    piv = [-3.0, 31.8, -.8]
    inner = painted(fur(ORANGE), ["ooooooooo.", "oooooccoo.", "ooocccccoo", "ooocccccoo", "oooccbccoo",
                                  "oooobbbcoo", "oooobbboo.", "oooooooooo"], {"o": ORANGE, "c": CREAM, "b": "c8a488"})
    m.pair(("earsAnim", "earsAnim"), "orelha", (-6.0, 31.4, -1.6), (-1.8, 35.6, .2), inner, rot=[0, 0, 24],
           pivot=piv)
    m.pair(("earsAnim", "earsAnim"), "orelha_meio", (-5.6, 35.4, -1.4), (-2.6, 37.8, 0),
           painted(fur(ORANGE), ["..cc..", "..cc..", ".cccc.", ".cccc.", ".cccc."], {"c": CREAM}), rot=[0, 0, 24],
           pivot=piv)
    m.pair(("earsAnim", "earsAnim"), "orelha_preta", (-5.2, 37.6, -1.2), (-2.8, 39.6, -.1), fur(TIP), rot=[0, 0, 24],
           pivot=piv)
    m.pair(("earsAnim", "earsAnim"), "orelha_ponta", (-4.6, 39.4, -1.0), (-3.2, 41.0, -.3), fur(TIP), rot=[0, 0, 24],
           pivot=piv)
    write(mirror(m), "npc_mudapele_r2", metals=("broche", "cinto_fivela"), gain=1.08)


if __name__ == "__main__":
    mercador()
    mestre()
    raposa()
