#!/usr/bin/python3
"""Gera os 6 NPCs de raca de Fendas: geometrias, texturas (pixel art procedural),
animacoes, entity client/behaviour e render controller. Deterministico e idempotente.
Rodar com /usr/bin/python3 (PIL + numpy).

Saidas (relativas a addon/):
  RP/models/entity/npc_<race>.geo.json
  RP/textures/entity/npc/<race>.png
  RP/animations/npc.animation.json
  RP/entity/npc.entity.json
  RP/render_controllers/npc.rc.json
  BP/entities/npc.json
  art_previews/npc_<race>.png (gerado chamando render_geo.py)
"""
import json, math, os, zlib, subprocess, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
_ADDON_OVERRIDE = os.environ.get("FENDAS_ADDON_ROOT")
ADDON = _ADDON_OVERRIDE if _ADDON_OVERRIDE else os.path.dirname(HERE)
RP = os.path.join(ADDON, "RP")
BP = os.path.join(ADDON, "BP")
PREV = os.path.join(ADDON, "art_previews")

RES = 4          # pixels por unidade de bloco na textura (densidade pixel-art)
TEXW = 256       # largura fixa da folha de textura de cada raca

RACES = ["herdeiro", "shadar", "mudapele", "feerico", "ventano", "forjado"]

# ----------------------------------------------------------------------------
# utilidades deterministicas
# ----------------------------------------------------------------------------

def seed_of(name):
    return zlib.crc32(name.encode("utf-8")) & 0xFFFFFFFF


def rng_of(name):
    return np.random.default_rng(seed_of(name))


def jwrite(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


# ----------------------------------------------------------------------------
# empacotador de UV (shelf packer) -- garante que nenhuma regiao se sobreponha
# ----------------------------------------------------------------------------

class Packer:
    def __init__(self, width):
        self.width = width
        self.shelves = []  # [y, height, x_cursor]
        self.y = 0

    def alloc(self, w, h):
        w = max(1, int(round(w)))
        h = max(1, int(round(h)))
        for s in self.shelves:
            if s[1] >= h and s[2] + w <= self.width:
                x = s[2]
                s[2] += w
                return x, s[0]
        x = 0
        y = self.y
        self.shelves.append([y, h, w])
        self.y += h
        return x, y

    @property
    def height(self):
        return max(1, self.y)


class Tex:
    """Uma folha de textura por raca: cada chamada a face() aloca um retangulo
    unico e registra a funcao que vai pintar aqueles pixels."""

    def __init__(self, name, width=TEXW):
        self.name = name
        self.width = width
        self.packer = Packer(width)
        self.cells = []
        self.rng = rng_of(name)

    def face(self, w, h, paint):
        w = max(1, int(round(w)))
        h = max(1, int(round(h)))
        x, y = self.packer.alloc(w, h)
        self.cells.append((x, y, w, h, paint))
        return {"uv": [x, y], "uv_size": [w, h]}

    def render(self):
        h = int(math.ceil(self.packer.height / 2.0) * 2)
        arr = np.full((h, self.width, 4), 255, dtype=np.uint8)
        arr[..., 0] = 255
        arr[..., 1] = 0
        arr[..., 2] = 255  # magenta = "esqueci de pintar" (nao deve sobrar nenhum)
        for x, y, w, hh, paint in self.cells:
            paint(arr, x, y, w, hh, self.rng)
        return arr

    def save(self, path):
        arr = self.render()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        Image.fromarray(arr, "RGBA").save(path)
        return arr.shape[1], arr.shape[0]


# ----------------------------------------------------------------------------
# pintores (operam direto no numpy array, in-place) -- pixel art de verdade:
# ruido + sombreamento + AO + detalhes, nunca cor chapada.
# ----------------------------------------------------------------------------

def _clip(a):
    return np.clip(a, 0, 255)


def noisy(color, var=10, alpha=255, light=14, ao=True, horiz=False):
    """preenchimento base com ruido de pixel + gradiente de luz + AO nas bordas."""
    def p(arr, x, y, w, h, rng):
        base = np.array(color, dtype=np.float32).reshape(1, 1, 3)
        var_i = max(1, int(round(var)))
        noise = rng.integers(-var_i, var_i + 1, size=(h, w, 1)).astype(np.float32)
        rgb = base + noise
        if h > 1 and not horiz:
            grad = np.linspace(light, -light * 0.7, h).reshape(h, 1, 1)
            rgb = rgb + grad
        if w > 1 and horiz:
            grad = np.linspace(light, -light * 0.7, w).reshape(1, w, 1)
            rgb = rgb + grad
        if ao:
            if h > 2:
                rgb[0, :, :] -= 20
                rgb[-1, :, :] -= 10
            if w > 2:
                rgb[:, 0, :] -= 14
                rgb[:, -1, :] -= 14
        arr[y:y + h, x:x + w, :3] = _clip(rgb).astype(np.uint8)
        arr[y:y + h, x:x + w, 3] = alpha
    return p


def combine(*painters):
    def p(arr, x, y, w, h, rng):
        for f in painters:
            f(arr, x, y, w, h, rng)
    return p


def stripes(color, period=3, strength=18, vertical=True):
    def p(arr, x, y, w, h, rng):
        if vertical:
            idx = np.arange(w).reshape(1, w, 1)
        else:
            idx = np.arange(h).reshape(h, 1, 1)
        mask = (idx % period == 0).astype(np.float32) * strength
        sub = arr[y:y + h, x:x + w, :3].astype(np.float32)
        sign = -1 if sum(color) > 380 else 1
        sub = _clip(sub + mask * sign)
        arr[y:y + h, x:x + w, :3] = sub.astype(np.uint8)
    return p


def fur_strokes(dark, light_c, density=0.55):
    def p(arr, x, y, w, h, rng):
        sub = arr[y:y + h, x:x + w, :3].astype(np.float32)
        for i in range(max(3, int(w * h * density / 6))):
            px = rng.integers(0, w)
            py = rng.integers(0, h)
            ln = rng.integers(1, max(2, h // 3))
            col = np.array(light_c if rng.random() > 0.5 else dark, dtype=np.float32)
            for k in range(ln):
                yy = py + k
                if 0 <= yy < h:
                    sub[yy, px] = sub[yy, px] * 0.3 + col * 0.7
        arr[y:y + h, x:x + w, :3] = _clip(sub).astype(np.uint8)
    return p


def eyes_overlay(color, glow_alpha=None, ew=0.16, eh=0.14, yf=0.40, gap=0.10):
    def p(arr, x, y, w, h, rng):
        ewp = max(1, round(w * ew))
        ehp = max(1, round(h * eh))
        ey = y + round(h * yf)
        gapp = max(1, round(w * gap))
        cx = x + w // 2
        lx = cx - gapp // 2 - ewp
        rx = cx + gapp // 2
        for ex in (lx, rx):
            arr[ey:ey + ehp, ex:ex + ewp, 0] = color[0]
            arr[ey:ey + ehp, ex:ex + ewp, 1] = color[1]
            arr[ey:ey + ehp, ex:ex + ewp, 2] = color[2]
            arr[ey:ey + ehp, ex:ex + ewp, 3] = glow_alpha if glow_alpha is not None else 255
    return p


def face_full(skin, iris, pupil, brow=(60, 45, 40), sclera=(248, 248, 250), mouth=(110, 60, 60),
              ew=0.15, eh=0.15, yf=0.40, gap=0.12, brow_yf=0.26, mouth_yf=0.74, pupil_glow=None):
    """Rosto completo: sobrancelhas + olhos (esclera+iris+pupila) + nariz + boca.
    Muito mais legivel que um ponto preto solto num quadrado de pele lisa."""
    def p(arr, x, y, w, h, rng):
        ewp = max(2, round(w * ew))
        ehp = max(2, round(h * eh))
        ey = y + round(h * yf)
        gapp = max(1, round(w * gap))
        cx = x + w // 2
        lx = cx - gapp // 2 - ewp
        rx = cx + gapp // 2
        for ex in (lx, rx):
            # esclera (branco do olho)
            arr[ey:ey + ehp, ex:ex + ewp, :3] = sclera
            arr[ey:ey + ehp, ex:ex + ewp, 3] = 255
            # iris centralizada
            iw, ih = max(1, round(ewp * 0.62)), max(1, round(ehp * 0.78))
            ix, iy = ex + (ewp - iw) // 2, ey + (ehp - ih) // 2
            arr[iy:iy + ih, ix:ix + iw, :3] = iris
            if pupil_glow is not None:
                arr[iy:iy + ih, ix:ix + iw, 3] = pupil_glow
            # pupila
            pw, ph = max(1, round(iw * 0.5)), max(1, round(ih * 0.55))
            px, py = ix + (iw - pw) // 2, iy + (ih - ph) // 2
            arr[py:py + ph, px:px + pw, :3] = pupil
            # sombra sob o olho (contorno inferior)
            if ey + ehp < y + h:
                arr[ey + ehp, ex:ex + ewp, :3] = (
                    np.clip(np.array(skin, dtype=np.float32) - 24, 0, 255).astype(np.uint8))
        # sobrancelhas acima dos olhos
        by_ = y + round(h * brow_yf)
        bh = max(1, round(h * 0.07))
        for ex in (lx, rx):
            arr[by_:by_ + bh, ex - round(ewp * 0.05):ex + ewp + round(ewp * 0.1), :3] = brow
        # nariz: leve sombra vertical central entre os olhos e a boca
        nw = max(1, round(w * 0.08))
        nx = x + w // 2 - nw // 2
        ny0 = ey + ehp
        ny1 = y + round(h * mouth_yf) - 1
        if ny1 > ny0:
            sub = arr[ny0:ny1, nx:nx + nw, :3].astype(np.float32)
            arr[ny0:ny1, nx:nx + nw, :3] = np.clip(sub - 14, 0, 255).astype(np.uint8)
        # boca
        my = y + round(h * mouth_yf)
        mw = max(2, round(w * 0.34))
        mx = x + w // 2 - mw // 2
        mh = max(1, round(h * 0.035))
        arr[my:my + mh, mx:mx + mw, :3] = mouth
        # sombra labial inferior (volume)
        if my + mh < y + h:
            arr[my + mh, mx:mx + mw, :3] = np.clip(np.array(skin, dtype=np.float32) - 18, 0, 255).astype(np.uint8)
    return p


def mouth_overlay(color=(90, 55, 55), yf=0.72, wf=0.32, hpx=1):
    def p(arr, x, y, w, h, rng):
        mw = max(1, round(w * wf))
        mx = x + w // 2 - mw // 2
        my = y + round(h * yf)
        arr[my:my + hpx, mx:mx + mw, :3] = color
    return p


def nose_shade(yf=0.5, hf=0.18, strength=16):
    def p(arr, x, y, w, h, rng):
        nh = max(1, round(h * hf))
        ny = y + round(h * yf) - nh // 2
        nw = max(1, round(w * 0.1))
        nx = x + w // 2 - nw // 2
        sub = arr[ny:ny + nh, nx:nx + nw, :3].astype(np.float32)
        sub = _clip(sub - strength)
        arr[ny:ny + nh, nx:nx + nw, :3] = sub.astype(np.uint8)
    return p


def freckles(color=(150, 95, 70), count=10):
    def p(arr, x, y, w, h, rng):
        for _ in range(count):
            px = x + rng.integers(0, w)
            py = y + rng.integers(0, h)
            arr[py, px, :3] = color
    return p


def stitches(color=(60, 45, 30), rows=2):
    def p(arr, x, y, w, h, rng):
        for r in range(rows):
            ry = y + round((r + 1) * h / (rows + 1))
            for sx in range(x, x + w, 3):
                arr[ry, min(sx, x + w - 1), :3] = color
    return p


def buckle(color=(190, 160, 70), ring=(230, 200, 110)):
    def p(arr, x, y, w, h, rng):
        cx, cy = x + w // 2, y + h // 2
        rw, rh = max(1, w // 2), max(1, h // 2)
        arr[cy - rh // 2:cy + rh // 2 + 1, cx - rw // 2:cx + rw // 2 + 1, :3] = ring
        if rw > 2 and rh > 2:
            arr[cy - rh // 4 - 1:cy + rh // 4, cx - rw // 4 - 1:cx + rw // 4, :3] = color
    return p


def rune_marks(color=(190, 230, 255), glow_alpha=170, count=4):
    def p(arr, x, y, w, h, rng):
        for _ in range(count):
            px = x + rng.integers(1, max(2, w - 1))
            py = y + rng.integers(1, max(2, h - 1))
            ln = rng.integers(1, max(2, min(w, h) // 3) + 1)
            horiz = rng.random() > 0.5
            for k in range(ln):
                xx = min(w - 1, max(0, px + (k if horiz else 0)))
                yy = min(h - 1, max(0, py + (0 if horiz else k)))
                arr[y + yy, x + xx, :3] = color
                arr[y + yy, x + xx, 3] = glow_alpha
    return p


def tattoo_lines(color=(150, 210, 255), glow_alpha=180, count=3):
    def p(arr, x, y, w, h, rng):
        for _ in range(count):
            py = y + rng.integers(0, h)
            length = rng.integers(w // 3, max(w // 3 + 1, w - 1))
            sx = x + rng.integers(0, max(1, w - length))
            for k in range(length):
                yy = py + round(math.sin(k * 0.6) * 1)
                yy = min(y + h - 1, max(y, yy))
                arr[yy, sx + k, :3] = color
                arr[yy, sx + k, 3] = glow_alpha
    return p


def moss_patches(color=(70, 110, 60), count=3):
    def p(arr, x, y, w, h, rng):
        for _ in range(count):
            pw = rng.integers(2, max(3, w // 2))
            ph = rng.integers(1, max(2, h // 3))
            px = x + rng.integers(0, max(1, w - pw))
            py = y + rng.integers(0, max(1, h - ph))
            sub = arr[py:py + ph, px:px + pw, :3].astype(np.float32)
            sub = sub * 0.25 + np.array(color, dtype=np.float32) * 0.75
            arr[py:py + ph, px:px + pw, :3] = _clip(sub).astype(np.uint8)
    return p


def plate_seams(color, seam=(30, 25, 25), cols=2, rows=3):
    def p(arr, x, y, w, h, rng):
        noisy(color, var=12, light=18)(arr, x, y, w, h, rng)
        for c in range(1, cols):
            sx = x + round(c * w / cols)
            arr[y:y + h, min(sx, x + w - 1), :3] = seam
        for r in range(1, rows):
            sy = y + round(r * h / rows)
            arr[min(sy, y + h - 1), x:x + w, :3] = seam
    return p


def crystal_core(glow_color=(110, 195, 255), glow_alpha=150, dark=(40, 40, 50)):
    def p(arr, x, y, w, h, rng):
        cy, cx = y + h / 2, x + w / 2
        yy, xx = np.mgrid[y:y + h, x:x + w]
        dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / (max(w, h) / 2 + 0.001)
        dist = np.clip(dist, 0, 1)
        t = (1 - dist)[..., None]
        base = np.array(dark, dtype=np.float32)
        glow = np.array(glow_color, dtype=np.float32)
        rgb = base * (1 - t) + glow * t
        arr[y:y + h, x:x + w, :3] = _clip(rgb).astype(np.uint8)
        a = (255 - t[..., 0] * (255 - glow_alpha)).astype(np.uint8)
        arr[y:y + h, x:x + w, 3] = a
    return p


def wing_membrane(base=(225, 245, 245), vein=(170, 210, 220), glow_alpha=190):
    def p(arr, x, y, w, h, rng):
        noisy(base, var=6, light=10, ao=False)(arr, x, y, w, h, rng)
        yy, xx = np.mgrid[0:h, 0:w]
        vmask = ((xx % 3 == 0) | (yy % 5 == 0))
        sub = arr[y:y + h, x:x + w, :3]
        sub[vmask] = vein
        # estipulado fino para sugerir translucidez sem quebrar o material
        dot_mask = ((xx + yy) % 4 == 0)
        arr[y:y + h, x:x + w, 3] = np.where(dot_mask, glow_alpha, 215).astype(np.uint8)
    return p


def feather_rows(c1, c2, rows=None):
    def p(arr, x, y, w, h, rng):
        noisy(c1, var=10, light=16)(arr, x, y, w, h, rng)
        n = rows or max(2, h // 3)
        for r in range(n):
            ry = y + round(r * h / n)
            rh = max(1, h // n - 1)
            col = c2 if r % 2 == 0 else c1
            sub = arr[ry:ry + rh, x:x + w, :3].astype(np.float32)
            sub = sub * 0.3 + np.array(col, dtype=np.float32) * 0.7
            arr[ry:ry + rh, x:x + w, :3] = _clip(sub).astype(np.uint8)
    return p


def leaf_pattern(base, dark):
    def p(arr, x, y, w, h, rng):
        noisy(base, var=10, light=12)(arr, x, y, w, h, rng)
        for _ in range(max(2, (w * h) // 24)):
            px = x + rng.integers(0, w)
            py = y + rng.integers(0, h)
            r = rng.integers(1, 3)
            y0, y1 = max(y, py - r), min(y + h, py + r)
            x0, x1 = max(x, px - r), min(x + w, px + r)
            arr[y0:y1, x0:x1, :3] = dark
    return p


def petal_hair(c1, c2):
    def p(arr, x, y, w, h, rng):
        noisy(c1, var=8, light=18)(arr, x, y, w, h, rng)
        for _ in range(max(2, (w * h) // 10)):
            px = x + rng.integers(0, w)
            py = y + rng.integers(0, h)
            arr[py, px, :3] = c2
    return p


def bone_mask(color=(225, 215, 195), hole=(25, 20, 20)):
    def p(arr, x, y, w, h, rng):
        noisy(color, var=8, light=14)(arr, x, y, w, h, rng)
        face_full(color, iris=hole, pupil=(255, 230, 160), brow=(140, 130, 110), sclera=(40, 34, 30),
                  mouth=(60, 48, 40), ew=0.17, eh=0.15, yf=0.4, gap=0.13, pupil_glow=220)(arr, x, y, w, h, rng)
    return p


def teeth_necklace(skin, count=5):
    def p(arr, x, y, w, h, rng):
        noisy(skin, var=10, light=12)(arr, x, y, w, h, rng)
        n = min(count, w)
        for i in range(n):
            px = x + round((i + 0.5) * w / n)
            py = y + round(h * 0.25)
            arr[py:py + max(1, h // 4), px, :3] = (235, 230, 215)
    return p


def bracelet(color=(190, 120, 70), hi=(225, 165, 110)):
    def p(arr, x, y, w, h, rng):
        noisy(color, var=10, light=20, ao=False)(arr, x, y, w, h, rng)
        arr[y, x:x + w, :3] = hi
        arr[y + h - 1, x:x + w, :3] = (120, 70, 40)
    return p


def lantern_glow(glass=(255, 215, 120), frame=(70, 70, 75), glow_alpha=140):
    def p(arr, x, y, w, h, rng):
        noisy(frame, var=8, light=14)(arr, x, y, w, h, rng)
        gw, gh = max(1, w // 2), max(1, h // 2)
        gx, gy = x + (w - gw) // 2, y + (h - gh) // 2
        arr[gy:gy + gh, gx:gx + gw, :3] = glass
        arr[gy:gy + gh, gx:gx + gw, 3] = glow_alpha
    return p


# ----------------------------------------------------------------------------
# construcao de geometria
# ----------------------------------------------------------------------------

def cube(tex, origin, size, paints, pivot=None, rotation=None, inflate=0):
    sx, sy, sz = size
    if rotation is not None and pivot is None:
        pivot = (origin[0] + sx / 2, origin[1] + sy / 2, origin[2] + sz / 2)
    dims = {"up": (sx, sz), "down": (sx, sz), "north": (sx, sy),
            "south": (sx, sy), "east": (sz, sy), "west": (sz, sy)}
    uv = {}
    default = paints.get("*", noisy((150, 150, 150)))
    for f, (w, h) in dims.items():
        paint = paints.get(f, default)
        uv[f] = tex.face(max(1, w) * RES, max(1, h) * RES, paint)
    c = {"origin": [round(v, 3) for v in origin], "size": [round(v, 3) for v in size], "uv": uv}
    if pivot is not None:
        c["pivot"] = [round(v, 3) for v in pivot]
    if rotation is not None:
        c["rotation"] = [round(v, 3) for v in rotation]
    if inflate:
        c["inflate"] = inflate
    return c


def bone(name, parent, pivot, cubes=None, rotation=None):
    b = {"name": name, "pivot": [round(v, 3) for v in pivot]}
    if parent:
        b["parent"] = parent
    if rotation:
        b["rotation"] = [round(v, 3) for v in rotation]
    if cubes:
        b["cubes"] = cubes
    return b


def humanoid_core(tex, hd, bd, ad, ld, paints, gap=0.0):
    """Monta body/head/rightArm/leftArm/rightLeg/leftLeg com proporcoes dadas.
    hd/bd/ad/ld = (largura, altura, profundidade). Retorna (bones[], info)."""
    hw, hh, hz = hd
    bw, bh, bz = bd
    aw, ah, az = ad
    lw, lh, lz = ld

    leg_y1 = lh
    body_y0 = leg_y1
    body_y1 = body_y0 + bh
    head_y0 = body_y1
    arm_y1 = body_y1
    arm_y0 = arm_y1 - ah

    c_body = cube(tex, (-bw / 2, body_y0, -bz / 2), (bw, bh, bz), paints["body"], pivot=(0, body_y1, 0))
    c_head = cube(tex, (-hw / 2, head_y0, -hz / 2), (hw, hh, hz), paints["head"], pivot=(0, head_y0, 0))
    c_rarm = cube(tex, (-bw / 2 - aw, arm_y0, -az / 2), (aw, ah, az), paints["arm"], pivot=(-bw / 2, arm_y1, 0))
    c_larm = cube(tex, (bw / 2, arm_y0, -az / 2), (aw, ah, az), paints["arm"], pivot=(bw / 2, arm_y1, 0))
    c_rleg = cube(tex, (-gap / 2 - lw, 0, -lz / 2), (lw, lh, lz), paints["leg"], pivot=(-gap / 2 - lw / 2, leg_y1, 0))
    c_lleg = cube(tex, (gap / 2, 0, -lz / 2), (lw, lh, lz), paints["leg"], pivot=(gap / 2 + lw / 2, leg_y1, 0))

    bones = [
        bone("root", None, (0, 0, 0)),
        bone("body", "root", (0, body_y1, 0), cubes=[c_body]),
        bone("head", "body", (0, head_y0, 0), cubes=[c_head]),
        bone("rightArm", "body", (-bw / 2, arm_y1, 0), cubes=[c_rarm]),
        bone("leftArm", "body", (bw / 2, arm_y1, 0), cubes=[c_larm]),
        bone("rightLeg", "root", (-gap / 2 - lw / 2, leg_y1, 0), cubes=[c_rleg]),
        bone("leftLeg", "root", (gap / 2 + lw / 2, leg_y1, 0), cubes=[c_lleg]),
    ]
    info = dict(bw=bw, bh=bh, bz=bz, hw=hw, hh=hh, hz=hz, aw=aw, ah=ah, az=az, lw=lw, lh=lh, lz=lz,
                body_y0=body_y0, body_y1=body_y1, head_y0=head_y0, head_y1=head_y0 + hh,
                arm_y0=arm_y0, arm_y1=arm_y1, leg_y1=leg_y1, gap=gap)
    return bones, info


# ----------------------------------------------------------------------------
# raca 0: Herdeiros do Chao
# ----------------------------------------------------------------------------

def build_herdeiro():
    name = "herdeiro"
    tex = Tex(f"npc_{name}")
    skin = (215, 170, 130)
    cloth = (110, 95, 68)
    leather = (96, 68, 46)
    metal = (140, 140, 148)
    hat_c = (82, 60, 38)

    head_paints = {
        "north": combine(noisy(skin, var=10), face_full(skin, iris=(92, 62, 40), pupil=(32, 22, 16),
                 brow=(90, 65, 45), sclera=(250, 245, 235), mouth=(150, 78, 65)), freckles()),
        "*": noisy(skin, var=10),
    }
    body_paints = {"*": combine(noisy(cloth, var=10), stitches())}
    arm_paints = {"*": noisy(cloth, var=10)}
    leg_paints = {"*": combine(noisy((70, 60, 45), var=10), stitches())}
    hair_c = (120, 86, 52)

    bones, info = humanoid_core(
        tex, hd=(8, 8, 8), bd=(8, 12, 4), ad=(4, 12, 4), ld=(4, 12, 4),
        paints={"head": head_paints, "body": body_paints, "arm": arm_paints, "leg": leg_paints},
    )

    # cabelo curto aparecendo sob a aba do chapeu
    hair_back = cube(tex, (-3.6, info["head_y1"] - 2.2, 2.6), (7.2, 2.6, 1.6), {"*": noisy(hair_c, var=10)})
    hair_sides_r = cube(tex, (-4.4, info["head_y1"] - 3, -2), (0.8, 3, 4), {"*": noisy(hair_c, var=10)})
    hair_sides_l = cube(tex, (3.6, info["head_y1"] - 3, -2), (0.8, 3, 4), {"*": noisy(hair_c, var=10)})
    bones.append(bone("hair", "head", (0, 0, 0), cubes=[hair_back, hair_sides_r, hair_sides_l]))

    # avental de couro na frente (identidade de mercador)
    apron_c = (118, 86, 54)
    apron = cube(tex, (-3.2, info["body_y0"] + 0.5, -2.3), (6.4, 8, 0.4), {"*": combine(noisy(apron_c, var=10), stitches(rows=2))})
    apron_pocket = cube(tex, (-2, info["body_y0"] + 1, -2.6), (4, 2.6, 0.3), {"*": noisy((96, 68, 42), var=8)})
    bones.append(bone("apron", "body", (0, 0, 0), cubes=[apron, apron_pocket]))

    # chapeu de aba larga
    hat_brim = cube(tex, (-7, info["head_y1"] - 1, -7), (14, 1, 14), {"*": noisy(hat_c, var=8)})
    hat_top = cube(tex, (-4.2, info["head_y1"] - 1, -4.2), (8.4, 4, 8.4), {"*": combine(noisy(hat_c, var=8), buckle((60, 45, 28), (120, 95, 60)))}, inflate=0.1)
    bones.append(bone("hat", "head", (0, info["head_y1"], 0), cubes=[hat_brim, hat_top]))

    # mochila com panela pendurada
    backpack = cube(tex, (-3, info["body_y0"] + 2, 1.6), (6, 9, 3), {"*": combine(noisy(leather, var=10), stitches(rows=3))})
    strap_l = cube(tex, (-3.6, info["body_y1"] - 1, -2), (1, 10, 4.2), {"*": noisy(leather, var=10)})
    strap_r = cube(tex, (2.6, info["body_y1"] - 1, -2), (1, 10, 4.2), {"*": noisy(leather, var=10)})
    bones.append(bone("backpack", "body", (0, info["body_y1"], 1.6), cubes=[backpack, strap_l, strap_r]))

    pan_base = info["body_y0"] + 2
    pan = cube(tex, (-2, pan_base - 1, 1.5), (4, 1, 3), {"*": combine(noisy(metal, var=14), buckle((90, 90, 95), (180, 180, 185)))}, rotation=(12, 0, 0))
    pan_handle = cube(tex, (-0.3, pan_base, 1.5), (0.6, 1.2, 0.6), {"*": noisy((70, 50, 35))})
    bones.append(bone("pan", "backpack", (0, pan_base, 2.5), cubes=[pan, pan_handle]))

    # lanterna no cinto
    lant_y = info["body_y0"] + 3
    lantern = cube(tex, (info["bw"] / 2, lant_y, -1), (2, 3, 2), {"*": lantern_glow()})
    bones.append(bone("lantern", "body", (info["bw"] / 2 + 1, lant_y + 1.5, 0), cubes=[lantern]))

    # capa de lona nas costas
    cloak = cube(tex, (-4.2, info["body_y0"] - 0.5, 2), (8.4, 12.5, 1), {"*": combine(noisy((95, 82, 58), var=12), stitches(rows=4))}, pivot=(0, info["body_y1"], 2), rotation=(8, 0, 0))
    bones.append(bone("cloak", "body", (0, info["body_y1"], 2), cubes=[cloak]))

    # cinto + bolsa
    belt = cube(tex, (-4.1, info["body_y0"] + 5.5, -2.1), (8.2, 1.4, 4.2), {"*": combine(noisy((70, 50, 32), var=8), buckle())})
    pouch = cube(tex, (-1.5, info["body_y0"] + 1, -3), (3, 2.4, 1.6), {"*": noisy(leather, var=10)})
    bones.append(bone("belt", "body", (0, 0, 0), cubes=[belt, pouch]))

    # botas com cano
    boot_r = cube(tex, (-4, 0, -2.1), (4, 3, 4.2), {"*": noisy((55, 38, 26), var=8)}, pivot=(-2, info["leg_y1"], 0))
    boot_l = cube(tex, (0, 0, -2.1), (4, 3, 4.2), {"*": noisy((55, 38, 26), var=8)}, pivot=(2, info["leg_y1"], 0))
    bones.append(bone("boots", "rightLeg", (0, 0, 0), cubes=[boot_r]))
    bones.append(bone("bootsL", "leftLeg", (0, 0, 0), cubes=[boot_l]))

    # gola e orelhas (pequeno detalhe)
    collar = cube(tex, (-2.2, info["body_y1"] - 0.6, -2.2), (4.4, 1.2, 4.4), {"*": noisy((150, 130, 95), var=8)})
    bones.append(bone("collar", "body", (0, 0, 0), cubes=[collar]))
    ear_r = cube(tex, (-4.4, info["head_y0"] + 3.5, -0.8), (0.6, 1.6, 1.6), {"*": noisy(skin, var=8)})
    ear_l = cube(tex, (3.8, info["head_y0"] + 3.5, -0.8), (0.6, 1.6, 1.6), {"*": noisy(skin, var=8)})
    bones.append(bone("ears", "head", (0, 0, 0), cubes=[ear_r, ear_l]))

    return tex, bones, info, name


# ----------------------------------------------------------------------------
# raca 1: Shadar-kai
# ----------------------------------------------------------------------------

def build_shadar():
    name = "shadar"
    tex = Tex(f"npc_{name}")
    skin = (95, 98, 110)
    hair = (225, 225, 235)
    mantle = (32, 28, 40)
    silver = (195, 195, 205)
    eye = (150, 40, 220)

    head_paints = {
        "north": combine(noisy(skin, var=8), face_full(skin, iris=eye, pupil=(12, 8, 18), brow=(170, 170, 185),
                 sclera=(205, 200, 215), mouth=(55, 48, 62), pupil_glow=180)),
        "*": noisy(skin, var=8),
    }
    body_paints = {"*": combine(noisy(mantle, var=10), rune_marks(silver, glow_alpha=255, count=3))}
    arm_paints = {"*": noisy(skin, var=8)}
    leg_paints = {"*": combine(noisy(mantle, var=10))}

    # shadar-kai sao altos e esguios: body/pernas mais compridos, mais estreitos
    bones, info = humanoid_core(
        tex, hd=(7, 8, 7), bd=(7, 14, 3.5), ad=(3.4, 13, 3.4), ld=(3.4, 15, 3.4),
        paints={"head": head_paints, "body": body_paints, "arm": arm_paints, "leg": leg_paints},
    )

    # orelhas longas com argolas
    ear_r = cube(tex, (-4.6, info["head_y0"] + 4, -0.5), (1.1, 3.2, 1.6), {"*": combine(noisy(skin, var=8), buckle(silver, (230, 230, 235)))})
    ear_l = cube(tex, (3.5, info["head_y0"] + 4, -0.5), (1.1, 3.2, 1.6), {"*": combine(noisy(skin, var=8), buckle(silver, (230, 230, 235)))})
    bones.append(bone("ears", "head", (0, 0, 0), cubes=[ear_r, ear_l]))

    # cabelo prateado
    hair_top = cube(tex, (-3.6, info["head_y1"] - 0.5, -3.6), (7.2, 2.5, 7.2), {"*": noisy(hair, var=8)}, inflate=0.1)
    hair_back = cube(tex, (-3.6, info["head_y0"] + 1, 2.8), (7.2, 7, 1.6), {"*": combine(noisy(hair, var=10), stripes(hair, period=2))})
    bones.append(bone("hair", "head", (0, 0, 0), cubes=[hair_top, hair_back]))

    # manto escuro com correntes e detalhes prata
    mantle_back = cube(tex, (-4, info["body_y0"] - 1, 1.6), (8, 15, 1), {"*": combine(noisy(mantle, var=10), rune_marks(silver, glow_alpha=255, count=5))}, pivot=(0, info["body_y1"], 1.6), rotation=(6, 0, 0))
    bones.append(bone("mantle", "body", (0, info["body_y1"], 1.6), cubes=[mantle_back]))

    chain_l = cube(tex, (-4.3, info["body_y0"] + 3, -1), (0.8, 7, 0.8), {"*": combine(noisy(silver, var=10, ao=False))})
    chain_r = cube(tex, (3.5, info["body_y0"] + 3, -1), (0.8, 7, 0.8), {"*": combine(noisy(silver, var=10, ao=False))})
    bones.append(bone("chains", "body", (0, info["body_y1"] - 1, -1), cubes=[chain_l, chain_r]))

    # veu / capuz
    hood = cube(tex, (-4.2, info["head_y1"] - 1.5, -2.5), (8.4, 2.5, 7), {"*": noisy(mantle, var=10)}, inflate=0.15)
    bones.append(bone("hood", "head", (0, 0, 0), cubes=[hood]))

    # ombreiras e detalhes extras
    pauldron_r = cube(tex, (-info["bw"] / 2 - 0.8, info["body_y1"] - 2.5, -2), (1, 2, 4), {"*": combine(noisy(mantle, var=10), rune_marks(silver, glow_alpha=255, count=2))})
    pauldron_l = cube(tex, (info["bw"] / 2 - 0.2, info["body_y1"] - 2.5, -2), (1, 2, 4), {"*": combine(noisy(mantle, var=10), rune_marks(silver, glow_alpha=255, count=2))})
    bones.append(bone("pauldrons", "body", (0, 0, 0), cubes=[pauldron_r, pauldron_l]))

    ring_belt = cube(tex, (-4.1, info["body_y0"] + 1, -1.9), (8.2, 1, 3.8), {"*": combine(noisy((40, 35, 48), var=8), buckle(silver, (220, 220, 230)))})
    bones.append(bone("waistRing", "body", (0, 0, 0), cubes=[ring_belt]))

    boot_r = cube(tex, (-info["lw"] - info["gap"] / 2, 0, -info["lz"] / 2 - 0.2), (info["lw"], 2.5, info["lz"] + 0.4), {"*": noisy((20, 18, 26), var=8)})
    boot_l = cube(tex, (info["gap"] / 2, 0, -info["lz"] / 2 - 0.2), (info["lw"], 2.5, info["lz"] + 0.4), {"*": noisy((20, 18, 26), var=8)})
    bones.append(bone("bootsR", "rightLeg", (0, 0, 0), cubes=[boot_r]))
    bones.append(bone("bootsL", "leftLeg", (0, 0, 0), cubes=[boot_l]))

    return tex, bones, info, name


# ----------------------------------------------------------------------------
# raca 2: Mudapeles
# ----------------------------------------------------------------------------

def build_mudapele():
    name = "mudapele"
    tex = Tex(f"npc_{name}")
    fur = (112, 86, 58)
    fur_dark = (68, 50, 34)
    bone_c = (224, 212, 190)
    claw = (40, 36, 32)

    head_paints = {"*": bone_mask(bone_c, hole=(20, 16, 14))}
    body_paints = {"*": combine(noisy(fur, var=14), fur_strokes(fur_dark, (150, 120, 85)), teeth_necklace(fur))}
    arm_paints = {"*": combine(noisy(fur, var=14), fur_strokes(fur_dark, (150, 120, 85)))}
    leg_paints = {"*": combine(noisy(fur_dark, var=10), fur_strokes((40, 30, 22), fur))}

    # hunched: corpo levemente curvado para frente, pernas curtas e grossas
    bones, info = humanoid_core(
        tex, hd=(7, 7, 7.5), bd=(8, 10, 5), ad=(4, 10, 4.2), ld=(4.4, 9, 4.4),
        paints={"head": head_paints, "body": body_paints, "arm": arm_paints, "leg": leg_paints},
    )
    # curva (hunch) no corpo e pescoco para frente
    for b in bones:
        if b["name"] == "body":
            b["rotation"] = [18, 0, 0]
        if b["name"] == "head":
            b["rotation"] = [-22, 0, 0]

    # chifres
    antler_r = cube(tex, (-3, info["head_y1"] - 1, 0), (0.8, 3.5, 0.8), {"*": noisy(bone_c, var=8)}, pivot=(-2.6, info["head_y1"], 0.5), rotation=(0, 0, -18))
    antler_l = cube(tex, (2.2, info["head_y1"] - 1, 0), (0.8, 3.5, 0.8), {"*": noisy(bone_c, var=8)}, pivot=(2.6, info["head_y1"], 0.5), rotation=(0, 0, 18))
    antler_tip_r = cube(tex, (-3.4, info["head_y1"] + 2, -0.5), (0.7, 1.6, 0.7), {"*": noisy(bone_c, var=8)}, rotation=(0, 0, -34))
    antler_tip_l = cube(tex, (2.7, info["head_y1"] + 2, -0.5), (0.7, 1.6, 0.7), {"*": noisy(bone_c, var=8)}, rotation=(0, 0, 34))
    bones.append(bone("antlers", "head", (0, 0, 0), cubes=[antler_r, antler_l, antler_tip_r, antler_tip_l]))

    # orelhas de animal: encostadas na lateral da cabeca (pivot na borda => nao flutuam)
    hw_, hh_ = info["hw"], info["hh"]
    ear_d, ear_h, ear_w = 1.3, 2.4, 1.8
    ear_y = info["head_y0"] + hh_ * 0.42
    ear_r = cube(tex, (-hw_ / 2 - ear_d, ear_y, -ear_w / 2), (ear_d, ear_h, ear_w), {"*": noisy(fur, var=10)},
                 pivot=(-hw_ / 2, ear_y + ear_h * 0.3, 0), rotation=(0, 0, -32))
    ear_l = cube(tex, (hw_ / 2, ear_y, -ear_w / 2), (ear_d, ear_h, ear_w), {"*": noisy(fur, var=10)},
                 pivot=(hw_ / 2, ear_y + ear_h * 0.3, 0), rotation=(0, 0, 32))
    bones.append(bone("earsAnim", "head", (0, 0, 0), cubes=[ear_r, ear_l]))

    # cauda
    tail_base = info["body_y0"] + 2
    tail_a = cube(tex, (-1, tail_base - 4, 2), (2, 4, 2), {"*": combine(noisy(fur, var=12), fur_strokes(fur_dark, (150, 120, 85)))})
    tail_b = cube(tex, (-0.8, tail_base - 7, 2.6), (1.6, 3, 1.6), {"*": combine(noisy(fur_dark, var=10))})
    bones.append(bone("tail", "body", (0, tail_base, 2), cubes=[tail_a, tail_b]))

    # pes de garra (ponteiras nas pernas)
    claw_r = cube(tex, (-2.2, -1, -3), (2, 1.2, 1.6), {"*": noisy(claw, var=8)}, pivot=(0, 0, 0))
    claw_l = cube(tex, (0.2, -1, -3), (2, 1.2, 1.6), {"*": noisy(claw, var=8)}, pivot=(0, 0, 0))
    bones.append(bone("clawsR", "rightLeg", (0, 0, 0), cubes=[claw_r]))
    bones.append(bone("clawsL", "leftLeg", (0, 0, 0), cubes=[claw_l]))

    # braceletes de osso e brincos extras
    bone_ring_r = cube(tex, (-info["bw"] / 2 - info["aw"] - 0.3, info["arm_y0"] + 1, -info["az"] / 2), (0.6, 1.2, info["az"]), {"*": noisy(bone_c, var=8)})
    bone_ring_l = cube(tex, (info["bw"] / 2 - 0.3, info["arm_y0"] + 1, -info["az"] / 2), (0.6, 1.2, info["az"]), {"*": noisy(bone_c, var=8)})
    bones.append(bone("armBandsR", "rightArm", (0, 0, 0), cubes=[bone_ring_r]))
    bones.append(bone("armBandsL", "leftArm", (0, 0, 0), cubes=[bone_ring_l]))

    tuft_r = cube(tex, (-info["bw"] / 2 - 0.5, info["body_y1"] - 1.5, -2), (1, 1.4, 4), {"*": fur_strokes(fur_dark, (150, 120, 85))})
    tuft_l = cube(tex, (info["bw"] / 2 - 0.5, info["body_y1"] - 1.5, -2), (1, 1.4, 4), {"*": fur_strokes(fur_dark, (150, 120, 85))})
    bones.append(bone("shoulderTufts", "body", (0, 0, 0), cubes=[tuft_r, tuft_l]))

    return tex, bones, info, name


# ----------------------------------------------------------------------------
# raca 3: Feericos da Corte do Orvalho (fay, pequeno)
# ----------------------------------------------------------------------------

def build_feerico():
    name = "feerico"
    tex = Tex(f"npc_{name}")
    skin = (182, 148, 206)
    leaf = (92, 140, 90)
    leaf_dark = (55, 95, 55)
    petal = (235, 170, 200)
    wing_base = (225, 245, 245)

    head_paints = {
        "north": combine(noisy(skin, var=8), face_full(skin, iris=(60, 35, 90), pupil=(20, 12, 35),
                 brow=(120, 95, 150), sclera=(240, 225, 248), mouth=(130, 75, 125))),
        "*": noisy(skin, var=8),
    }
    body_paints = {"*": leaf_pattern(leaf, leaf_dark)}
    arm_paints = {"*": noisy(skin, var=8)}
    leg_paints = {"*": leaf_pattern(leaf_dark, leaf)}

    bones, info = humanoid_core(
        tex, hd=(6, 6, 6), bd=(5.5, 8, 3), ad=(2.6, 8, 2.6), ld=(2.6, 7, 2.6),
        paints={"head": head_paints, "body": body_paints, "arm": arm_paints, "leg": leg_paints},
    )

    # cabelo de petalas + coroa de cogumelo/orvalho
    hair = cube(tex, (-3.2, info["head_y1"] - 0.5, -3.2), (6.4, 2, 6.4), {"*": petal_hair(petal, (250, 220, 235))}, inflate=0.1)
    crown_stem = cube(tex, (-0.5, info["head_y1"] + 1, 0), (1, 1.4, 1), {"*": noisy((235, 235, 230), var=6)})
    crown_cap = cube(tex, (-1.2, info["head_y1"] + 2.2, -0.3), (2.4, 1.2, 2.4), {"*": combine(noisy((200, 60, 60), var=10), stripes((245, 245, 240), period=1))})
    bones.append(bone("crown", "head", (0, 0, 0), cubes=[hair, crown_stem, crown_cap]))

    # asas de libelula translucidas (grandes, silhueta marcante)
    wing_r = cube(tex, (-9, info["body_y1"] - 1, -0.3), (8.5, 0.3, 5), {"*": wing_membrane(wing_base)}, pivot=(-0.5, info["body_y1"] - 1, 0), rotation=(0, 0, 18))
    wing_l = cube(tex, (0.5, info["body_y1"] - 1, -0.3), (8.5, 0.3, 5), {"*": wing_membrane(wing_base)}, pivot=(0.5, info["body_y1"] - 1, 0), rotation=(0, 0, -18))
    wing_r2 = cube(tex, (-7, info["body_y1"] - 4, -0.2), (6.5, 0.3, 3.6), {"*": wing_membrane(wing_base)}, pivot=(-0.5, info["body_y1"] - 4, 0), rotation=(0, 0, 28))
    wing_l2 = cube(tex, (0.5, info["body_y1"] - 4, -0.2), (6.5, 0.3, 3.6), {"*": wing_membrane(wing_base)}, pivot=(0.5, info["body_y1"] - 4, 0), rotation=(0, 0, -28))
    bones.append(bone("wings", "body", (0, info["body_y1"] - 1, 0), cubes=[wing_r, wing_l, wing_r2, wing_l2]))

    # roupa de folha extra (saiote)
    skirt = cube(tex, (-3.2, info["body_y0"] - 1, -2), (6.4, 2, 4), {"*": leaf_pattern(leaf, leaf_dark)})
    bones.append(bone("skirt", "body", (0, 0, 0), cubes=[skirt]))

    # pulseiras finas e coleira de folhas
    wrist_r = cube(tex, (-info["bw"] / 2 - info["aw"] - 0.2, info["arm_y0"] + 1, -info["az"] / 2), (0.4, 1, info["az"]), {"*": noisy(leaf, var=8, ao=False)})
    wrist_l = cube(tex, (info["bw"] / 2 - 0.2, info["arm_y0"] + 1, -info["az"] / 2), (0.4, 1, info["az"]), {"*": noisy(leaf, var=8, ao=False)})
    bones.append(bone("wristbands", "body", (0, 0, 0), cubes=[wrist_r, wrist_l]))
    collar = cube(tex, (-2.1, info["head_y0"] - 1, -2.1), (4.2, 1, 4.2), {"*": leaf_pattern(leaf_dark, leaf)})
    bones.append(bone("collar", "head", (0, 0, 0), cubes=[collar]))

    # orelhas pontudas de fada
    ear_r = cube(tex, (-info["hw"] / 2 - 1.1, info["head_y0"] + info["hh"] * 0.45, -0.3), (1.1, 1.8, 1.1),
                 {"*": noisy(skin, var=8)}, pivot=(-info["hw"] / 2, info["head_y0"] + info["hh"] * 0.45, 0), rotation=(0, 0, -36))
    ear_l = cube(tex, (info["hw"] / 2, info["head_y0"] + info["hh"] * 0.45, -0.3), (1.1, 1.8, 1.1),
                 {"*": noisy(skin, var=8)}, pivot=(info["hw"] / 2, info["head_y0"] + info["hh"] * 0.45, 0), rotation=(0, 0, 36))
    bones.append(bone("ears", "head", (0, 0, 0), cubes=[ear_r, ear_l]))

    return tex, bones, info, name


# ----------------------------------------------------------------------------
# raca 4: Ventanos
# ----------------------------------------------------------------------------

def build_ventano():
    name = "ventano"
    tex = Tex(f"npc_{name}")
    skin = (190, 140, 95)
    hair = (72, 46, 30)
    feather1 = (210, 205, 180)
    feather2 = (120, 165, 155)
    copper = (190, 120, 70)
    tattoo = (150, 210, 255)

    head_paints = {
        "north": combine(noisy(skin, var=8), face_full(skin, iris=(80, 52, 32), pupil=(30, 20, 14),
                 brow=(70, 46, 30), sclera=(248, 238, 220), mouth=(150, 82, 68)), tattoo_lines(tattoo, glow_alpha=190, count=1)),
        "*": noisy(skin, var=8),
    }
    cloth = (56, 104, 122)
    cloth_d = (36, 74, 92)
    body_paints = {
        "north": combine(feather_rows(cloth, feather2, rows=4), stripes(cloth_d, period=6, strength=14)),
        "*": feather_rows(cloth, cloth_d, rows=4),
    }
    arm_paints = {"*": combine(noisy(skin, var=8), bracelet(copper), tattoo_lines(tattoo, glow_alpha=190, count=1))}
    leg_paints = {"*": noisy((150, 110, 80), var=10)}

    bones, info = humanoid_core(
        tex, hd=(8, 8, 8), bd=(8, 12, 4), ad=(4, 12, 4), ld=(4, 12, 4),
        paints={"head": head_paints, "body": body_paints, "arm": arm_paints, "leg": leg_paints},
    )

    # cabelo trancado com penas
    braid = cube(tex, (-1, info["head_y0"] - 5, 3), (2, 5, 2), {"*": combine(noisy(hair, var=8), stripes(hair, period=2))})
    hair_top = cube(tex, (-4.1, info["head_y1"] - 0.5, -4.1), (8.2, 1.5, 8.2), {"*": noisy(hair, var=8)}, inflate=0.05)
    feather_pin = cube(tex, (-0.8, info["head_y0"] - 9, 3.4), (1.6, 3.5, 0.4), {"*": feather_rows(feather1, (200, 90, 70))})
    bones.append(bone("braid", "head", (0, 0, 0), cubes=[hair_top, braid, feather_pin]))

    # manto em camadas (como asas) nas costas
    mantle_a = cube(tex, (-4.6, info["body_y0"] + 2, 1.8), (9.2, 9, 0.6), {"*": feather_rows(feather1, feather2)})
    mantle_b = cube(tex, (-3.6, info["body_y0"], 2.3), (7.2, 7, 0.6), {"*": feather_rows(feather2, feather1)}, rotation=(10, 0, 0))
    bones.append(bone("mantle", "body", (0, info["body_y1"], 1.8), cubes=[mantle_a, mantle_b]))

    # pulseiras de cobre extra no tornozelo
    anklet_r = cube(tex, (-3.8, 2, -1.8), (3.6, 1, 3.6), {"*": bracelet(copper)})
    anklet_l = cube(tex, (0.2, 2, -1.8), (3.6, 1, 3.6), {"*": bracelet(copper)})
    bones.append(bone("ankletR", "rightLeg", (0, 0, 0), cubes=[anklet_r]))
    bones.append(bone("ankletL", "leftLeg", (0, 0, 0), cubes=[anklet_l]))

    # tatuagens extras nas pernas + cinto trancado
    leg_tattoo_r = cube(tex, (-4.05, 4, -2.05), (4.1, 3, 4.1), {"*": combine(noisy(skin, var=10, ao=False), tattoo_lines(tattoo, glow_alpha=210, count=1))})
    bones.append(bone("legTattooR", "rightLeg", (0, 0, 0), cubes=[leg_tattoo_r]))
    belt = cube(tex, (-4.1, info["body_y0"] + 5.2, -2.1), (8.2, 1.2, 4.2), {"*": combine(noisy(hair, var=8), buckle(copper, (225, 165, 110)))})
    bones.append(bone("belt", "body", (0, 0, 0), cubes=[belt]))

    return tex, bones, info, name


# ----------------------------------------------------------------------------
# raca 5: Forjados
# ----------------------------------------------------------------------------

def build_forjado():
    name = "forjado"
    tex = Tex(f"npc_{name}")
    stone = (120, 122, 128)
    stone_dark = (80, 82, 88)
    copper = (82, 142, 112)
    moss = (70, 110, 60)
    glow = (110, 195, 255)

    head_paints = {
        "north": combine(plate_seams(stone, cols=3, rows=2), eyes_overlay(glow, glow_alpha=180, ew=0.24, eh=0.12, yf=0.4),
                 mouth_overlay((40, 42, 48), yf=0.68, wf=0.4, hpx=2)),
        "*": plate_seams(stone, cols=2, rows=2),
    }
    body_paints = {
        "north": combine(plate_seams(stone, cols=3, rows=3), rune_marks((200, 230, 255), glow_alpha=170, count=3), moss_patches(moss, count=2)),
        "*": combine(plate_seams(stone, cols=2, rows=3), moss_patches(moss, count=1)),
    }
    arm_paints = {"*": combine(plate_seams(stone_dark, cols=1, rows=3), moss_patches(moss, count=1))}
    leg_paints = {"*": plate_seams(stone_dark, cols=1, rows=3)}

    # volumoso: corpo e membros bem mais largos/grossos
    bones, info = humanoid_core(
        tex, hd=(9, 9, 9), bd=(12, 14, 6.5), ad=(5.5, 13, 5.5), ld=(5.5, 12, 5.5),
        paints={"head": head_paints, "body": body_paints, "arm": arm_paints, "leg": leg_paints},
    )

    # nucleo de cristal azul no peito (pulsa na animacao)
    core_y = info["body_y0"] + 7
    core = cube(tex, (-2, core_y - 2, -info["bz"] / 2 - 1.1), (4, 4, 1.1), {"*": crystal_core(glow)})
    bones.append(bone("core", "body", (0, core_y, -info["bz"] / 2), cubes=[core]))

    # musgo nos ombros
    moss_r = cube(tex, (-info["bw"] / 2 - 0.3, info["body_y1"] - 1.5, -2), (1.4, 1.4, 4), {"*": noisy(moss, var=14, ao=False)})
    moss_l = cube(tex, (info["bw"] / 2 - 1.1, info["body_y1"] - 1.5, -2), (1.4, 1.4, 4), {"*": noisy(moss, var=14, ao=False)})
    bones.append(bone("mossShoulders", "body", (0, 0, 0), cubes=[moss_r, moss_l]))

    # placas extras nos ombros (bulky)
    pad_r = cube(tex, (-info["bw"] / 2 - info["aw"] - 0.5, info["body_y1"] - 3, -3), (2, 3, 6), {"*": plate_seams(stone, cols=1, rows=2)})
    pad_l = cube(tex, (info["bw"] / 2 - 1.5, info["body_y1"] - 3, -3), (2, 3, 6), {"*": plate_seams(stone, cols=1, rows=2)})
    bones.append(bone("shoulderPads", "body", (0, 0, 0), cubes=[pad_r, pad_l]))

    # runas nas pernas
    rune_r = cube(tex, (-4.5, 2, -3.3), (0.3, 3, 1.5), {"*": combine(noisy(stone_dark, var=10), rune_marks((200, 230, 255), glow_alpha=170, count=2))})
    rune_l = cube(tex, (4.2, 2, -3.3), (0.3, 3, 1.5), {"*": combine(noisy(stone_dark, var=10), rune_marks((200, 230, 255), glow_alpha=170, count=2))})
    bones.append(bone("legRunesR", "rightLeg", (0, 0, 0), cubes=[rune_r]))
    bones.append(bone("legRunesL", "leftLeg", (0, 0, 0), cubes=[rune_l]))

    # placas de antebraco e grade de ventilacao nas costas
    forearm_r = cube(tex, (-info["bw"] / 2 - info["aw"] - 0.2, info["arm_y0"], -info["az"] / 2 - 0.2), (info["aw"] + 0.4, 4, info["az"] + 0.4), {"*": plate_seams(stone_dark, cols=1, rows=1)})
    forearm_l = cube(tex, (info["bw"] / 2 - 0.2, info["arm_y0"], -info["az"] / 2 - 0.2), (info["aw"] + 0.4, 4, info["az"] + 0.4), {"*": plate_seams(stone_dark, cols=1, rows=1)})
    bones.append(bone("forearmR", "rightArm", (0, 0, 0), cubes=[forearm_r]))
    bones.append(bone("forearmL", "leftArm", (0, 0, 0), cubes=[forearm_l]))
    vent = cube(tex, (-2.5, info["body_y0"] + 2, info["bz"] / 2), (5, 5, 0.6), {"*": combine(plate_seams(stone_dark, cols=3, rows=3), moss_patches(moss, count=2))})
    bones.append(bone("backVent", "body", (0, 0, 0), cubes=[vent]))

    return tex, bones, info, name


BUILDERS = [build_herdeiro, build_shadar, build_mudapele, build_feerico, build_ventano, build_forjado]


# ----------------------------------------------------------------------------
# escrita de geometria / textura
# ----------------------------------------------------------------------------

def count_cubes(bones):
    return sum(len(b.get("cubes", [])) for b in bones)


def write_geometry(name, bones, tw, th):
    path = os.path.join(RP, "models", "entity", f"npc_{name}.geo.json")
    data = {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": f"geometry.fendas.npc_{name}",
                "texture_width": tw,
                "texture_height": th,
                "visible_bounds_width": 3,
                "visible_bounds_height": 3.6,
                "visible_bounds_offset": [0, 1, 0],
            },
            "bones": bones,
        }],
    }
    jwrite(path, data)
    return path


# ----------------------------------------------------------------------------
# animacoes compartilhadas
# ----------------------------------------------------------------------------

def write_animations():
    path = os.path.join(RP, "animations", "npc.animation.json")
    anims = {
        "animation.fendas.npc.idle": {
            "loop": True,
            "bones": {
                "body": {"rotation": [0, 0, "math.sin(query.life_time*70)*1.2"],
                         "position": [0, "math.sin(query.life_time*110)*0.5", 0]},
                "head": {"rotation": ["math.sin(query.life_time*65)*1.5", 0, 0]},
                "rightArm": {"rotation": ["math.sin(query.life_time*75)*2", 0, 0]},
                "leftArm": {"rotation": ["math.sin(query.life_time*75+180)*2", 0, 0]},
            },
        },
        "animation.fendas.npc.walk": {
            "loop": True,
            "bones": {
                "rightLeg": {"rotation": ["math.sin(query.modified_distance_moved*40)*30*query.modified_move_speed", 0, 0]},
                "leftLeg": {"rotation": ["math.sin(query.modified_distance_moved*40+180)*30*query.modified_move_speed", 0, 0]},
                "rightArm": {"rotation": ["math.sin(query.modified_distance_moved*40+180)*25*query.modified_move_speed", 0, 0]},
                "leftArm": {"rotation": ["math.sin(query.modified_distance_moved*40)*25*query.modified_move_speed", 0, 0]},
                "body": {"rotation": [0, 0, "math.sin(query.modified_distance_moved*40)*2*query.modified_move_speed"]},
            },
        },
        "animation.fendas.npc.look": {
            "bones": {
                "head": {"rotation": ["query.target_x_rotation", "query.target_y_rotation", 0]},
            },
        },
        "animation.fendas.npc.talk": {
            "loop": True,
            "bones": {
                "rightArm": {"rotation": ["math.sin(query.life_time*160)*6", 0, "math.sin(query.life_time*90)*3"]},
                "leftArm": {"rotation": ["math.sin(query.life_time*160+200)*6", 0, "math.sin(query.life_time*90+180)*3"]},
                "head": {"rotation": [0, "math.sin(query.life_time*55)*4", 0]},
            },
        },
        "animation.fendas.npc.wing_flutter": {
            "loop": True,
            "bones": {
                "wings": {"rotation": [0, 0, "math.sin(query.life_time*900)*14"]},
            },
        },
        "animation.fendas.npc.tail_sway": {
            "loop": True,
            "bones": {
                "tail": {"rotation": ["math.sin(query.life_time*140)*10", "math.sin(query.life_time*90)*8", 0]},
            },
        },
        "animation.fendas.npc.mantle_flutter": {
            "loop": True,
            "bones": {
                "mantle": {"rotation": ["math.sin(query.life_time*100)*5", 0, 0]},
            },
        },
        "animation.fendas.npc.cloak_sway": {
            "loop": True,
            "bones": {
                "cloak": {"rotation": ["math.sin(query.life_time*85)*4", 0, 0]},
                "chains": {"rotation": ["math.sin(query.life_time*150)*8", 0, "math.sin(query.life_time*120)*6"]},
            },
        },
        "animation.fendas.npc.lantern_swing": {
            "loop": True,
            "bones": {
                "lantern": {"rotation": [0, 0, "math.sin(query.life_time*130)*12"]},
            },
        },
        "animation.fendas.npc.core_pulse": {
            "loop": True,
            "bones": {
                "core": {"scale": "1 + 0.12*math.sin(query.life_time*400)"},
            },
        },
    }
    jwrite(path, {"format_version": "1.10.0", "animations": anims})
    return path


ANIM_KEYS = ["idle", "walk", "look", "talk", "wing_flutter", "tail_sway", "mantle_flutter",
             "cloak_sway", "lantern_swing", "core_pulse"]


# ----------------------------------------------------------------------------
# client entity
# ----------------------------------------------------------------------------

def write_client_entity():
    path = os.path.join(RP, "entity", "npc.entity.json")
    geometry = {r: f"geometry.fendas.npc_{r}" for r in RACES}
    textures = {r: f"textures/entity/npc/{r}" for r in RACES}
    animations = {k: f"animation.fendas.npc.{k}" for k in ANIM_KEYS}
    data = {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "fendas:npc",
                "materials": {"default": "entity_emissive_alpha"},
                "textures": textures,
                "geometry": geometry,
                "animations": animations,
                "scripts": {"animate": ANIM_KEYS},
                "render_controllers": ["controller.render.npc"],
                "spawn_egg": {"base_color": "#8a7a62", "overlay_color": "#3f6b8a"},
            }
        },
    }
    jwrite(path, data)
    return path


def write_render_controller():
    path = os.path.join(RP, "render_controllers", "npc.rc.json")
    geo_array = [f"Geometry.{r}" for r in RACES]
    tex_array = [f"Texture.{r}" for r in RACES]
    data = {
        "format_version": "1.10.0",
        "render_controllers": {
            "controller.render.npc": {
                "arrays": {
                    "geometries": {"array.geo": geo_array},
                    "textures": {"array.tex": tex_array},
                },
                "geometry": "array.geo[query.variant]",
                "textures": ["array.tex[query.variant]"],
                "materials": [{"*": "Material.default"}],
            }
        },
    }
    jwrite(path, data)
    return path


# ----------------------------------------------------------------------------
# behaviour
# ----------------------------------------------------------------------------

def write_behavior():
    path = os.path.join(BP, "entities", "npc.json")
    component_groups = {}
    events = {}
    for i in range(6):
        grp = {"minecraft:variant": {"value": i}}
        if i == 3:  # feerico menor
            grp["minecraft:scale"] = {"value": 0.7}
        component_groups[f"fendas:raca_{i}"] = grp
        remove = [f"fendas:raca_{j}" for j in range(6) if j != i]
        events[f"fendas:set_raca_{i}"] = {
            "add": {"component_groups": [f"fendas:raca_{i}"]},
            "remove": {"component_groups": remove},
        }

    # v0.10.3: NPC de posto (Mercador, Oráculo): não anda, só olha para os jogadores
    component_groups["fendas:fixo"] = {"minecraft:movement": {"value": 0}}
    events["fendas:fixar"] = {"add": {"component_groups": ["fendas:fixo"]}}

    data = {
        "format_version": "1.26.0",
        "minecraft:entity": {
            "description": {
                "identifier": "fendas:npc",
                "is_spawnable": True,
                "is_summonable": True,
                "is_experimental": False,
            },
            "component_groups": component_groups,
            "events": events,
            "components": {
                "minecraft:type_family": {"family": ["npc_fendas", "mob"]},
                "minecraft:health": {"value": 20, "max": 20},
                "minecraft:collision_box": {"width": 0.6, "height": 1.8},
                "minecraft:physics": {},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": True},
                "minecraft:damage_sensor": {
                    "triggers": [{"cause": "all", "deals_damage": "no"}]
                },
                "minecraft:nameable": {"always_show": True, "allow_name_tag_renaming": False},
                "minecraft:persistent": {},
                "minecraft:movement": {"value": 0.2},
                "minecraft:movement.basic": {},
                "minecraft:navigation.walk": {"can_path_over_water": False, "avoid_water": True, "avoid_damage_blocks": True},
                "minecraft:jump.static": {},
                "minecraft:variant": {"value": 0},
                "minecraft:behavior.look_at_player": {"priority": 1, "look_distance": 8, "probability": 0.5},
                "minecraft:behavior.random_look_around": {"priority": 2},
                "minecraft:home": {"restriction_radius": 6, "restriction_type": "random_movement"},
                "minecraft:behavior.move_towards_home_restriction": {"priority": 3, "speed_multiplier": 0.8},
                "minecraft:behavior.random_stroll": {"priority": 4, "speed_multiplier": 0.5, "interval": 180},
            },
        },
    }
    jwrite(path, data)
    return path


# ----------------------------------------------------------------------------
# previews
# ----------------------------------------------------------------------------

def render_preview(name):
    geo = os.path.join(RP, "models", "entity", f"npc_{name}.geo.json")
    tex = os.path.join(RP, "textures", "entity", "npc", f"{name}.png")
    out = os.path.join(PREV, f"npc_{name}.png")
    os.makedirs(PREV, exist_ok=True)
    renderer = os.path.join(HERE, "render_geo.py")
    subprocess.run([sys.executable, renderer, geo, tex, out], check=True)
    return out


# ----------------------------------------------------------------------------
# main
# ----------------------------------------------------------------------------

def main():
    report = []
    for build in BUILDERS:
        tex, bones, info, name = build()
        tw, th = tex.save(os.path.join(RP, "textures", "entity", "npc", f"{name}.png"))
        write_geometry(name, bones, tw, th)
        extra_bones = [b["name"] for b in bones if b["name"] not in
                       ("root", "body", "head", "rightArm", "leftArm", "rightLeg", "leftLeg")]
        report.append((name, count_cubes(bones), (tw, th), extra_bones))

    write_animations()
    write_client_entity()
    write_render_controller()
    write_behavior()

    for name, *_ in report:
        try:
            render_preview(name)
        except Exception as e:
            print(f"[WARN] preview falhou para {name}: {e}")

    print("=== resumo ===")
    for name, cubes, size, extra in report:
        print(f"{name}: {cubes} cubos, textura {size[0]}x{size[1]}, bones extras: {extra}")


if __name__ == "__main__":
    main()
