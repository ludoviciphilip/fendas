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

# v0.12.1: migracao para Blockbench (fase 1, Herdeiro+Feerico). Um papel de
# NPC passa a ser dono do Blockbench quando existem os dois arquivos abaixo
# (mesma regra de art/blockbench/README.md) -- quando dono, este gerador NAO
# escreve geo/textura/preview daquele papel (fica a cargo de bb_import.py),
# mas continua escrevendo tudo o resto (animations/entity/render_controller/
# BP), que ja referencia os mesmos nomes/identificadores em qualquer caso.
_REPO_ROOT = os.path.dirname(os.path.dirname(HERE))
_BB_NPC_DIR = os.path.join(_REPO_ROOT, "art", "blockbench", "npc")


def bb_npc_owns(name):
    """True se art/blockbench/npc/npc_<name>.bbmodel + .json (manifest) existem."""
    bb = os.path.join(_BB_NPC_DIR, f"npc_{name}.bbmodel")
    mf = os.path.join(_BB_NPC_DIR, f"npc_{name}.json")
    return os.path.isfile(bb) and os.path.isfile(mf)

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
    unico e registra a funcao que vai pintar aqueles pixels.

    Glow (v0.12): durante render(), para cada celula ativamos _GLOW["arr"]
    apontando para uma segunda folha (mesmo layout de UV) do mesmo tamanho.
    Pintores que marcam brilho (eyes_overlay, rune_marks, tattoo_lines,
    crystal_core, wing_membrane, lantern_glow, face_full/pupil_glow) escrevem
    nessa folha via _glow_mark(); o resto do pintor nunca toca nela, entao a
    folha de glow comeca 100% transparente e so acende onde ha brilho real."""

    def __init__(self, name, width=TEXW):
        self.name = name
        self.width = width
        self.packer = Packer(width)
        self.cells = []
        self.rng = rng_of(name)
        self.last_glow = None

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
        garr = np.zeros((h, self.width, 4), dtype=np.uint8)  # camada emissiva, comeca vazia
        for x, y, w, hh, paint in self.cells:
            _GLOW["arr"] = garr
            try:
                paint(arr, x, y, w, hh, self.rng)
            finally:
                _GLOW["arr"] = None
        self.last_glow = garr
        return arr

    def has_glow(self):
        return self.last_glow is not None and bool(self.last_glow[..., 3].any())

    def save(self, path):
        arr = self.render()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        Image.fromarray(arr, "RGBA").save(path)
        return arr.shape[1], arr.shape[0]

    def save_glow(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        Image.fromarray(self.last_glow, "RGBA").save(path)
        return self.last_glow.shape[1], self.last_glow.shape[0]


# ----------------------------------------------------------------------------
# contexto global de glow (v0.12): camada emissiva real (2a textura + material
# entity_emissive_alpha num 2o render pass), igual ao padrao de art_mobs.py/
# art_enemies.py -- NUNCA mais alpha baixo na textura base (isso so lia como
# transparencia no cliente, nao como luz). Pintores de brilho escrevem a cor
# acesa, em alpha=255, na folha de glow via _glow_mark(); a folha base
# permanece sempre opaca (alpha=255) nessas mesmas regioes.
# ----------------------------------------------------------------------------
_GLOW = {"arr": None}


def _glow_mark(arr, x, y, w, h, mask, color):
    """Pinta color (alpha=255) na folha de glow atual, so onde mask e True."""
    g = _GLOW["arr"]
    if g is None:
        return
    region = g[y:y + h, x:x + w]
    if np.isscalar(mask) or mask is True:
        region[..., 0] = color[0]
        region[..., 1] = color[1]
        region[..., 2] = color[2]
        region[..., 3] = 255
        return
    region[..., 0][mask] = color[0]
    region[..., 1][mask] = color[1]
    region[..., 2][mask] = color[2]
    region[..., 3][mask] = 255


# ----------------------------------------------------------------------------
# pintores (operam direto no numpy array, in-place) -- pixel art de verdade:
# ruido + sombreamento + AO + detalhes, nunca cor chapada.
# ----------------------------------------------------------------------------

def _clip(a):
    return np.clip(a, 0, 255)


def _darken(color, f=0.6):
    return tuple(int(max(0, min(255, c * f))) for c in color)


def _lighten(color, amt=30):
    return tuple(int(max(0, min(255, c + amt))) for c in color)


def _posterize_shade(h, w, bands, light, horiz):
    """gradiente de luz discretizado em degraus (bandas de tom), luz vindo do
    canto superior-esquerdo -- pixel art de verdade usa bandas, nao gradiente continuo."""
    n = w if horiz else h
    if n <= 1:
        return np.zeros((h, w, 1), dtype=np.float32)
    bands = max(2, int(bands))
    idx = (np.arange(n) * bands // max(1, n))
    step = (2.0 * light) / max(1, bands - 1)
    vals = light - idx * step
    if horiz:
        return np.broadcast_to(vals.reshape(1, n, 1), (h, w, 1)).astype(np.float32).copy()
    return np.broadcast_to(vals.reshape(n, 1, 1), (h, w, 1)).astype(np.float32).copy()


def noisy(color, var=10, alpha=255, light=14, ao=True, horiz=False, bands=4, folds=True):
    """preenchimento base pixel-art: cor chapada + bandas de sombreamento (luz top-left),
    contorno 1px mais escuro nas bordas (silhueta limpa), dobras como linhas 1px deliberadas
    e so um traco muito sutil de dithering em xadrez (nunca ruido aleatorio por pixel)."""
    def p(arr, x, y, w, h, rng):
        base = np.array(color, dtype=np.float32).reshape(1, 1, 3)
        shade = _posterize_shade(h, w, bands, light, horiz)
        rgb = base + shade
        if var:
            yy, xx = np.mgrid[0:h, 0:w]
            dither_mask = ((xx % 3 == 0) & (yy % 3 == 1)).astype(np.float32)
            rgb = rgb - dither_mask[..., None] * min(6, max(2, int(var) // 3))
        if folds and h > 10 and not horiz:
            for frac in (0.34, 0.66):
                fy = int(h * frac)
                if 0 < fy < h:
                    rgb[fy, :, :] -= 18
        if ao:
            if h >= 2:
                rgb[0, :, :] += light * 0.5
                rgb[-1, :, :] -= 26
            if w >= 2:
                rgb[:, 0, :] += light * 0.25
                rgb[:, -1, :] -= 20
        arr[y:y + h, x:x + w, :3] = _clip(rgb).astype(np.uint8)
        arr[y:y + h, x:x + w, 3] = alpha
    return p


def hair_overlay(color, top_frac=0.30, side_frac=0.14, part=False):
    """volume de cabelo sobre a cabeca: franja (bangs) cobrindo a testa com borda
    serrilhada deliberada + laterais cobrindo as orelhas. Pintar ANTES do rosto."""
    def p(arr, x, y, w, h, rng):
        base_h = max(1, round(h * top_frac))
        dark = _darken(color, 0.82)
        for col in range(w):
            jit = (1 if col % 3 == 1 else (-1 if col % 5 == 0 else 0))
            hgt = max(1, min(h - 1, base_h + jit))
            c = dark if (part and col == w // 2) else color
            arr[y:y + hgt, x + col, :3] = c
            arr[y:y + hgt, x + col, 3] = 255
        sw = max(1, round(w * side_frac))
        arr[y:y + h, x:x + sw, :3] = color
        arr[y:y + h, x + w - sw:x + w, :3] = color
    return p


def sleeve_cuff(cloth, skin, cuff_frac=0.76, trim_frac=0.08):
    """braco = manga com punho (cuff) + mao de pele visivel na ponta."""
    def p(arr, x, y, w, h, rng):
        noisy(cloth, var=10)(arr, x, y, w, h, rng)
        cy = y + round(h * cuff_frac)
        if cy >= y + h:
            return
        th = max(1, round((y + h - cy) * trim_frac * 4))
        th = min(th, y + h - cy)
        arr[cy:cy + th, x:x + w, :3] = _darken(cloth, 0.72)
        arr[cy:cy + th, x:x + w, 3] = 255
        hy = cy + th
        if hy < y + h:
            arr[hy:y + h, x:x + w, :3] = skin
            arr[hy:y + h, x:x + w, 3] = 255
            arr[hy, x:x + w, :3] = _darken(skin, 0.82)
    return p


def trouser_boot(cloth, boot, boot_frac=0.80):
    """perna = calca + cano da bota marcado com linha de contorno."""
    def p(arr, x, y, w, h, rng):
        noisy(cloth, var=10)(arr, x, y, w, h, rng)
        by = y + round(h * boot_frac)
        if by < y + h:
            noisy(boot, var=8, light=10, folds=False)(arr, x, by, w, y + h - by, rng)
            arr[by, x:x + w, :3] = _darken(boot, 0.6)
    return p


def blush(color=(235, 140, 150), alpha=140, yf=0.52, wf=0.14, gap=0.30):
    """bochechas rosadas discretas, abaixo dos olhos."""
    def p(arr, x, y, w, h, rng):
        bw = max(1, round(w * wf))
        bh = max(1, round(h * 0.08))
        by = y + round(h * yf)
        gapp = max(1, round(w * gap))
        cx = x + w // 2
        for bx in (cx - gapp // 2 - bw, cx + gapp // 2):
            sub = arr[by:by + bh, bx:bx + bw, :3].astype(np.float32)
            blend = sub * (1 - alpha / 255.0) + np.array(color, dtype=np.float32) * (alpha / 255.0)
            arr[by:by + bh, bx:bx + bw, :3] = _clip(blend).astype(np.uint8)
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


def deer_face(fur, muzzle_c, eye=(42, 30, 20), ew=0.20, eh=0.18, yf=0.24, gap=0.30):
    """Rosto bicho-cervo: pelagem no rosto todo + mancha de focinho mais clara na
    parte inferior (acima do box de focinho separado) + olhos GRANDES, bem
    afastados para as laterais (anatomia de cervideo, nunca pontinhos pretos
    soltos num quadrado liso): anel claro ao redor + glint no canto."""
    def p(arr, x, y, w, h, rng):
        my0 = y + round(h * 0.58)
        arr[my0:y + h, x:x + w, :3] = muzzle_c
        arr[my0:y + h, x:x + w, 3] = 255
        arr[my0, x:x + w, :3] = _darken(muzzle_c, 0.78)
        ewp = max(2, round(w * ew))
        ehp = max(2, round(h * eh))
        ey = y + round(h * yf)
        gapp = max(1, round(w * gap))
        cx = x + w // 2
        lx = max(x, cx - gapp // 2 - ewp)
        rx = min(x + w - ewp, cx + gapp // 2)
        ring = _lighten(fur, 70)
        for ex in (lx, rx):
            ry0, ry1 = max(y, ey - 1), min(y + h, ey + ehp + 1)
            rx0, rx1 = max(x, ex - 1), min(x + w, ex + ewp + 1)
            arr[ry0:ry1, rx0:rx1, :3] = ring  # anel claro -- olho grande e legivel
            arr[ry0:ry1, rx0:rx1, 3] = 255
            arr[ey:ey + ehp, ex:ex + ewp, :3] = eye
            arr[ey:ey + ehp, ex:ex + ewp, 3] = 255
            arr[ey, ex, :3] = (255, 255, 255)  # glint
            _glow_mark(arr, ex, ey, 1, 1, True, (255, 248, 210))  # glint ambar acende de verdade
            by_ = max(y, ey - max(1, ehp // 3))
            arr[by_:ey, max(x, ex - 1):ex + ewp + 1, :3] = _darken(fur, 0.55)
    return p


def nostril_dots(color=(40, 30, 25)):
    """Nariz grande tipo cervo/alce: almofada escura cobrindo a ponta do
    focinho + duas narinas bem marcadas (nunca so 2 pontinhos soltos)."""
    def p(arr, x, y, w, h, rng):
        ny = y + round(h * 0.34)
        nh = max(2, (y + h) - ny)
        arr[ny:ny + nh, x:x + w, :3] = color
        arr[ny:ny + nh, x:x + w, 3] = 255
        arr[ny, x:x + w, :3] = _lighten(color, 22)
        gap = max(2, round(w * 0.26))
        cx = x + w // 2
        for nx in (cx - gap // 2 - 1, cx + gap // 2):
            nx = max(x, min(x + w - 2, nx))
            arr[ny + 1:ny + 1 + max(1, round(h * 0.16)), nx:nx + 2, :3] = _darken(color, 0.45)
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
            arr[ey:ey + ehp, ex:ex + ewp, 3] = 255  # base SEMPRE opaca; glow real vai na 2a folha
            if glow_alpha is not None:
                _glow_mark(arr, ex, ey, ewp, ehp, True, color)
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
            arr[iy:iy + ih, ix:ix + iw, 3] = 255  # base opaca; brilho real na folha de glow
            if pupil_glow is not None:
                _glow_mark(arr, ix, iy, iw, ih, True, iris)
            # pupila
            pw, ph = max(1, round(iw * 0.5)), max(1, round(ih * 0.55))
            px, py = ix + (iw - pw) // 2, iy + (ih - ph) // 2
            arr[py:py + ph, px:px + pw, :3] = pupil
            # brilho (highlight) no canto superior-esquerdo da iris -- olho "vivo"
            arr[iy, ix, :3] = (255, 255, 255)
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
        g = _GLOW["arr"]
        for _ in range(count):
            px = x + rng.integers(1, max(2, w - 1))
            py = y + rng.integers(1, max(2, h - 1))
            ln = rng.integers(1, max(2, min(w, h) // 3) + 1)
            horiz = rng.random() > 0.5
            for k in range(ln):
                xx = min(w - 1, max(0, px + (k if horiz else 0)))
                yy = min(h - 1, max(0, py + (0 if horiz else k)))
                arr[y + yy, x + xx, :3] = color
                arr[y + yy, x + xx, 3] = 255  # base opaca
                if g is not None:
                    g[y + yy, x + xx, :3] = color
                    g[y + yy, x + xx, 3] = 255
    return p


def tattoo_lines(color=(150, 210, 255), glow_alpha=180, count=3):
    def p(arr, x, y, w, h, rng):
        g = _GLOW["arr"]
        for _ in range(count):
            py = y + rng.integers(0, h)
            length = rng.integers(w // 3, max(w // 3 + 1, w - 1))
            sx = x + rng.integers(0, max(1, w - length))
            for k in range(length):
                yy = py + round(math.sin(k * 0.6) * 1)
                yy = min(y + h - 1, max(y, yy))
                arr[yy, sx + k, :3] = color
                arr[yy, sx + k, 3] = 255  # base opaca
                if g is not None:
                    g[yy, sx + k, :3] = color
                    g[yy, sx + k, 3] = 255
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
        arr[y:y + h, x:x + w, 3] = 255  # base opaca (sem buraco); nucleo acende na folha de glow
        # miolo (t alto == mais perto do centro) brilha de verdade no 2o pass
        core_mask = (t[..., 0] > 0.35)
        _glow_mark(arr, x, y, w, h, core_mask, glow_color)
    return p


def wing_membrane(base=(225, 245, 245), vein=(170, 210, 220), glow_alpha=190):
    def p(arr, x, y, w, h, rng):
        noisy(base, var=6, light=10, ao=False)(arr, x, y, w, h, rng)
        yy, xx = np.mgrid[0:h, 0:w]
        vmask = ((xx % 3 == 0) | (yy % 5 == 0))
        sub = arr[y:y + h, x:x + w, :3]
        sub[vmask] = vein
        arr[y:y + h, x:x + w, 3] = 255  # base opaca (membrana solida e legivel)
        # pontilhado fino sugere a nervura translucida brilhando por dentro
        dot_mask = ((xx + yy) % 4 == 0)
        _glow_mark(arr, x, y, w, h, dot_mask, vein)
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


def leaf_pattern(base, dark, hem="bottom"):
    """tecido chapado com bainha (hem) em ziguezague deliberado -- nunca manchas
    de ruido aleatorio (isso parecia camuflagem)."""
    def p(arr, x, y, w, h, rng):
        noisy(base, var=8, light=14)(arr, x, y, w, h, rng)
        hy = (y + h - 2) if hem == "bottom" else y
        for col in range(0, w, 2):
            yy = hy + (1 if (col // 2) % 2 == 0 else 0)
            yy = min(y + h - 1, max(y, yy))
            arr[yy, x + col, :3] = dark
            if col + 1 < w:
                arr[yy, x + col + 1, :3] = dark
    return p


def petal_hair(c1, c2):
    """cabelo/petala em tom pastel com estrias verticais deliberadas (nao pontos aleatorios)."""
    def p(arr, x, y, w, h, rng):
        noisy(c1, var=8, light=18)(arr, x, y, w, h, rng)
        for col in range(0, w, 3):
            arr[y:y + h, x + col, :3] = c2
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
            px = x + min(w - 1, round((i + 0.5) * w / n))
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
        arr[gy:gy + gh, gx:gx + gw, 3] = 255  # base opaca; o vidro acende de verdade na folha de glow
        _glow_mark(arr, gx, gy, gw, gh, True, glass)
    return p


def glowing_fill(color, var=6, ao=False, alpha=255):
    """preenchimento solido pixel-art que tambem acende por completo na folha de
    glow -- usado em lentes/cristais pequenos que nao precisam da logica radial
    de crystal_core (ex.: lentes de oculos do Piloto de Rajadas Ventano)."""
    def p(arr, x, y, w, h, rng):
        noisy(color, var=var, ao=ao, alpha=alpha)(arr, x, y, w, h, rng)
        _glow_mark(arr, x, y, w, h, True, color)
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


def antler_branch(tex, side_sign, base, bone_c, scale=1.0, tines=2):
    """Chifre ramificado com VOLUME: roseta/base alargada + haste principal
    grossa + 2-4 pontas que se abrem em angulos bem distintos (e uma forqueta
    extra na ultima ponta) -- nunca um graveto fino unico (le-se como
    cesto/bicho-presa). Varia por papel via `scale`/`tines`."""
    bx, by, bz = base
    cubes = []
    burr = cube(tex, (bx - 0.6 * scale, by - 0.5, bz - 0.6 * scale), (1.2 * scale, 0.7 * scale, 1.2 * scale),
                {"*": noisy(_darken(bone_c, 0.85), var=10, ao=False)},
                pivot=(bx, by, bz), rotation=(0, 0, side_sign * -22))
    cubes.append(burr)
    beam_h = 3.7 * scale
    beam_w = 1.05 * scale
    beam = cube(tex, (bx - beam_w / 2, by, bz - beam_w / 2), (beam_w, beam_h, beam_w),
                {"*": noisy(bone_c, var=8, ao=False)},
                pivot=(bx, by, bz), rotation=(0, 0, side_sign * -22))
    cubes.append(beam)
    tip_y = by + beam_h * 0.55
    n = max(2, tines)
    for i in range(n):
        tscale = scale * (0.84 - i * 0.14)
        th = 2.6 * tscale
        tw_ = max(0.42 * scale, 0.62 * tscale)
        tx = bx + side_sign * (0.6 + 0.55 * i) * scale
        ty = tip_y + i * 1.05 * scale
        tz = bz - 0.25 * i * scale
        tine = cube(tex, (tx - tw_ / 2, ty, tz - tw_ / 2), (tw_, th, tw_),
                    {"*": noisy(bone_c, var=8, ao=False)},
                    pivot=(tx, ty, tz), rotation=(-16 - i * 9, side_sign * (14 + i * 4), side_sign * (-28 - i * 14)))
        cubes.append(tine)
        if i == n - 1:
            # forqueta extra na ponta final -- reforca leitura de galho que se
            # ramifica (nunca uma ponta unica e lisa).
            fw = tw_ * 0.55
            fork = cube(tex, (tx - fw / 2, ty + th * 0.55, tz - fw / 2), (fw, th * 0.55, fw),
                        {"*": noisy(bone_c, var=8, ao=False)},
                        pivot=(tx, ty + th * 0.55, tz), rotation=(-26, side_sign * 30, side_sign * -42))
            cubes.append(fork)
    return cubes


def humanoid_core(tex, hd, bd, ad, ld, paints, gap=0.0, neck=0.0):
    """Monta body/head/rightArm/leftArm/rightLeg/leftLeg com proporcoes dadas.
    hd/bd/ad/ld = (largura, altura, profundidade). Retorna (bones[], info).
    `neck` (v0.12.1, Herdeiro/Feerico): gap vertical entre o topo do tronco e a
    cabeca, preenchido por um cubo fino (bone 'neck') com a paint paints['neck']
    (default = mesma paint da cabeca) -- sem isso a cabeca encostava direto no
    tronco (gap 0), lido como 'sem pescoco'/chapado. default 0.0 preserva o
    comportamento antigo para racas que nao passam o parametro (shadar,
    mudapele, ventano, forjado)."""
    hw, hh, hz = hd
    bw, bh, bz = bd
    aw, ah, az = ad
    lw, lh, lz = ld

    leg_y1 = lh
    body_y0 = leg_y1
    body_y1 = body_y0 + bh
    head_y0 = body_y1 + neck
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
    if neck > 0:
        nw, nz = hw * 0.42, hz * 0.42
        neck_paint = paints.get("neck", paints["head"])
        c_neck = cube(tex, (-nw / 2, body_y1, -nz / 2), (nw, neck, nz), neck_paint)
        bones.append(bone("neck", "body", (0, 0, 0), cubes=[c_neck]))
    info = dict(bw=bw, bh=bh, bz=bz, hw=hw, hh=hh, hz=hz, aw=aw, ah=ah, az=az, lw=lw, lh=lh, lz=lz,
                body_y0=body_y0, body_y1=body_y1, head_y0=head_y0, head_y1=head_y0 + hh,
                arm_y0=arm_y0, arm_y1=arm_y1, leg_y1=leg_y1, gap=gap, neck=neck)
    return bones, info


# ----------------------------------------------------------------------------
# raca 0: Herdeiros do Chao
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
# raca 0: Herdeiros do Chao -- 6 papeis (mark_variant 0..5)
# ----------------------------------------------------------------------------

def _npc_depth_pass(tex, bones, info, trim_c, cuff_c, pad_c=None, buckle_c=None):
    """v0.12.1 (fase Blockbench: Herdeiro + Feerico): camada extra de detalhe
    universal (friso no colarinho, rebites nos punhos, bainha da calca,
    ombreiras finas, fivela do cinto) para elevar a contagem de cubos para a
    faixa 30-70 cubos pedida pelo pipeline Blockbench (bosses como ponto de
    comparacao), sem mudar silhueta/paleta ja aprovadas em docs/concept. Cada
    papel ainda mantem os detalhes UNICOS que ja tinha (chapeu, cajado,
    ferramenta etc.) -- isto e so a camada compartilhada que faltava."""
    pad_c = pad_c or trim_c
    buckle_c = buckle_c or cuff_c
    collar_trim = cube(tex, (-info["bw"] * 0.25, info["body_y1"] - 0.3, -info["bz"] / 2 - 0.02),
                        (info["bw"] * 0.5, 0.35, info["bz"] + 0.04), {"*": noisy(trim_c, var=6, ao=False)})
    bones.append(bone("collarTrimNeck", "body", (0, 0, 0), cubes=[collar_trim]))
    cuff_r = cube(tex, (-info["bw"] / 2 - info["aw"] - 0.05, info["arm_y0"] + 0.1, -info["az"] / 2 - 0.05),
                  (info["aw"] + 0.1, 0.45, info["az"] + 0.1), {"*": noisy(cuff_c, var=6, ao=False)})
    cuff_l = cube(tex, (info["bw"] / 2 - 0.05, info["arm_y0"] + 0.1, -info["az"] / 2 - 0.05),
                  (info["aw"] + 0.1, 0.45, info["az"] + 0.1), {"*": noisy(cuff_c, var=6, ao=False)})
    bones.append(bone("cuffTrimR", "rightArm", (0, 0, 0), cubes=[cuff_r]))
    bones.append(bone("cuffTrimL", "leftArm", (0, 0, 0), cubes=[cuff_l]))
    hem_r = cube(tex, (-info["lw"] - info["gap"] / 2 - 0.05, 0.25, -info["lz"] / 2 - 0.05),
                 (info["lw"] + 0.1, 0.45, info["lz"] + 0.1), {"*": noisy(cuff_c, var=6, ao=False)})
    hem_l = cube(tex, (info["gap"] / 2 - 0.05, 0.25, -info["lz"] / 2 - 0.05),
                 (info["lw"] + 0.1, 0.45, info["lz"] + 0.1), {"*": noisy(cuff_c, var=6, ao=False)})
    bones.append(bone("hemTrimR", "rightLeg", (0, 0, 0), cubes=[hem_r]))
    bones.append(bone("hemTrimL", "leftLeg", (0, 0, 0), cubes=[hem_l]))
    pad_r = cube(tex, (-info["bw"] / 2 - 0.5, info["body_y1"] - 1.4, -info["bz"] / 2 * 0.6),
                 (0.5, 1.1, info["bz"] * 0.6), {"*": noisy(pad_c, var=8, ao=False)})
    pad_l = cube(tex, (info["bw"] / 2, info["body_y1"] - 1.4, -info["bz"] / 2 * 0.6),
                 (0.5, 1.1, info["bz"] * 0.6), {"*": noisy(pad_c, var=8, ao=False)})
    bones.append(bone("shoulderSeamR", "body", (0, 0, 0), cubes=[pad_r]))
    bones.append(bone("shoulderSeamL", "body", (0, 0, 0), cubes=[pad_l]))
    buckle_c_ = cube(tex, (-0.6, info["body_y0"] + info["bh"] * 0.38, -info["bz"] / 2 - 0.1),
                      (1.2, 1.2, 0.3), {"*": combine(noisy(buckle_c, var=6, ao=False), buckle(buckle_c, _lighten(buckle_c, 40)))})
    bones.append(bone("beltBuckleDetail", "body", (0, 0, 0), cubes=[buckle_c_]))
    knee_r = cube(tex, (-info["lw"] - info["gap"] / 2 - 0.05, info["leg_y1"] * 0.42, -info["lz"] / 2 - 0.05),
                  (info["lw"] + 0.1, 0.8, info["lz"] + 0.1), {"*": noisy(trim_c, var=6, ao=False)})
    knee_l = cube(tex, (info["gap"] / 2 - 0.05, info["leg_y1"] * 0.42, -info["lz"] / 2 - 0.05),
                  (info["lw"] + 0.1, 0.8, info["lz"] + 0.1), {"*": noisy(trim_c, var=6, ao=False)})
    bones.append(bone("kneeTrimR", "rightLeg", (0, 0, 0), cubes=[knee_r]))
    bones.append(bone("kneeTrimL", "leftLeg", (0, 0, 0), cubes=[knee_l]))
    back_plate = cube(tex, (-info["bw"] * 0.3, info["body_y1"] - 2, info["bz"] / 2 + 0.02),
                       (info["bw"] * 0.6, 1.6, 0.25), {"*": noisy(pad_c, var=6, ao=False)})
    bones.append(bone("backPlateTrim", "body", (0, 0, 0), cubes=[back_plate]))
    chin_stud = cube(tex, (-0.35, info["head_y1"] * 0.0 + info["body_y1"] + info.get("neck", 0) * 0.4, info["hz"] * -0.52),
                      (0.7, 0.5, 0.2), {"*": noisy(buckle_c, var=4, ao=False)})
    bones.append(bone("collarStud", "body", (0, 0, 0), cubes=[chin_stud]))
    ear_cuff_r = cube(tex, (-info["hw"] / 2 - 0.5, info["head_y0"] + info["hh"] * 0.35, -0.4),
                       (0.45, 0.9, 0.8), {"*": noisy(buckle_c, var=4, ao=False)})
    ear_cuff_l = cube(tex, (info["hw"] / 2 + 0.05, info["head_y0"] + info["hh"] * 0.35, -0.4),
                       (0.45, 0.9, 0.8), {"*": noisy(buckle_c, var=4, ao=False)})
    bones.append(bone("earCuffR", "head", (0, 0, 0), cubes=[ear_cuff_r]))
    bones.append(bone("earCuffL", "head", (0, 0, 0), cubes=[ear_cuff_l]))
    brow_accent = cube(tex, (-info["hw"] * 0.3, info["head_y1"] - info["hh"] * 0.22, -info["hz"] / 2 - 0.03),
                        (info["hw"] * 0.6, info["hh"] * 0.08, 0.15), {"*": noisy(trim_c, var=4, ao=False)})
    bones.append(bone("browAccent", "head", (0, 0, 0), cubes=[brow_accent]))
    return bones


def _herdeiro_core(name, hd=(8, 8, 8), bd=(8, 12, 4), ad=(4, 12, 4), ld=(4, 12, 4),
                    skin=(215, 170, 130), hair_c=(120, 86, 52), face=None, cloth=(110, 95, 68),
                    leg_c=(70, 60, 45), old=False, wrinkle=False):
    tex = Tex(f"npc_{name}")
    face = face or dict(iris=(92, 62, 40), pupil=(32, 22, 16), brow=(90, 65, 45),
                         sclera=(250, 245, 235), mouth=(150, 78, 65))
    if old:
        face = dict(face); face["brow"] = (235, 232, 225)
    def _noop(arr, x, y, w, h, rng):
        return None
    head_paints = {
        "north": combine(noisy(skin, var=10, folds=False), hair_overlay(hair_c),
                          face_full(skin, **face), blush(alpha=60) if not old else _noop,
                          freckles() if not old else _noop),
        "*": noisy(skin, var=10, folds=False),
    }
    body_paints = {"*": combine(noisy(cloth, var=10), stitches())}
    hand_skin = skin
    arm_paints = {"*": sleeve_cuff(cloth, hand_skin)}
    leg_paints = {"*": combine(trouser_boot(leg_c, (55, 38, 26)), stitches(rows=1))}
    neck_paints = {"*": noisy(skin, var=8, folds=False)}
    bones, info = humanoid_core(
        tex, hd=hd, bd=bd, ad=ad, ld=ld,
        paints={"head": head_paints, "body": body_paints, "arm": arm_paints, "leg": leg_paints, "neck": neck_paints},
        neck=round(hd[1] * 0.17, 2),
    )
    if wrinkle:
        for b in bones:
            if b["name"] == "head":
                b["rotation"] = [-6, 0, 0]
    hair_back = cube(tex, (-hd[0] * 0.45, info["head_y1"] - 2.2, hd[2] * 0.3), (hd[0] * 0.9, 2.6, hd[2] * 0.2),
                      {"*": noisy(hair_c, var=10)})
    bones.append(bone("hair", "head", (0, 0, 0), cubes=[hair_back]))
    ear_r = cube(tex, (-hd[0] / 2 - 0.6, info["head_y0"] + hd[1] * 0.42, -0.8), (0.6, 1.6, 1.6), {"*": noisy(skin, var=8)})
    ear_l = cube(tex, (hd[0] / 2, info["head_y0"] + hd[1] * 0.42, -0.8), (0.6, 1.6, 1.6), {"*": noisy(skin, var=8)})
    bones.append(bone("ears", "head", (0, 0, 0), cubes=[ear_r, ear_l]))
    collar = cube(tex, (-hd[0] * 0.28, info["body_y1"] - 0.6, -hd[2] * 0.28), (hd[0] * 0.56, 1.2, hd[2] * 0.56),
                  {"*": noisy((150, 130, 95), var=8)})
    bones.append(bone("collar", "body", (0, 0, 0), cubes=[collar]))
    boot_r = cube(tex, (-ld[0] - info["gap"] / 2, 0, -ld[2] / 2 - 0.2), (ld[0], 3, ld[2] + 0.4), {"*": noisy((55, 38, 26), var=8)})
    boot_l = cube(tex, (info["gap"] / 2, 0, -ld[2] / 2 - 0.2), (ld[0], 3, ld[2] + 0.4), {"*": noisy((55, 38, 26), var=8)})
    bones.append(bone("boots", "rightLeg", (0, 0, 0), cubes=[boot_r]))
    bones.append(bone("bootsL", "leftLeg", (0, 0, 0), cubes=[boot_l]))
    return tex, bones, info


def build_herdeiro_r0():
    """Mercador -- Brom, o Forneiro: chapeu de aba larga, mochila+panela, avental, capa curta, lanterna."""
    name = "herdeiro_r0"
    skin = (215, 170, 130)
    tex, bones, info = _herdeiro_core(name, skin=skin, cloth=(120, 105, 75))
    leather = (118, 86, 54)
    hat_c = (82, 60, 38)
    metal = (200, 154, 60)
    apron = cube(tex, (-3.2, info["body_y0"] + 0.5, -2.3), (6.4, 8, 0.4), {"*": combine(noisy(leather, var=10), stitches(rows=2))})
    apron_pocket = cube(tex, (-2, info["body_y0"] + 1, -2.6), (4, 2.6, 0.3), {"*": noisy((96, 68, 42), var=8)})
    bones.append(bone("apron", "body", (0, 0, 0), cubes=[apron, apron_pocket]))
    hat_brim = cube(tex, (-7, info["head_y1"] - 1, -7), (14, 1, 14), {"*": noisy(hat_c, var=8)})
    hat_band = cube(tex, (-7.1, info["head_y1"] - 0.5, -7.1), (14.2, 0.6, 14.2), {"*": noisy(metal, var=6, ao=False)})
    hat_top = cube(tex, (-4.2, info["head_y1"] - 1, -4.2), (8.4, 4, 8.4),
                   {"*": combine(noisy(hat_c, var=8), buckle((60, 45, 28), metal))}, inflate=0.1)
    bones.append(bone("hat", "head", (0, info["head_y1"], 0), cubes=[hat_brim, hat_band, hat_top]))
    backpack = cube(tex, (-3, info["body_y0"] + 2, 1.6), (6, 9, 3), {"*": combine(noisy(leather, var=10), stitches(rows=3))})
    strap_l = cube(tex, (-3.6, info["body_y1"] - 1, -2), (1, 10, 4.2), {"*": noisy(leather, var=10)})
    strap_r = cube(tex, (2.6, info["body_y1"] - 1, -2), (1, 10, 4.2), {"*": noisy(leather, var=10)})
    bones.append(bone("backpack", "body", (0, info["body_y1"], 1.6), cubes=[backpack, strap_l, strap_r]))
    pan_base = info["body_y0"] + 2
    pan = cube(tex, (-2, pan_base - 1, 1.5), (4, 1, 3), {"*": combine(noisy((160, 90, 55), var=14), buckle((90, 90, 95), (180, 180, 185)))}, rotation=(12, 0, 0))
    bones.append(bone("pan", "backpack", (0, pan_base, 2.5), cubes=[pan]))
    lant_y = info["body_y0"] + 3
    lantern = cube(tex, (info["bw"] / 2, lant_y, -1), (2, 3, 2), {"*": lantern_glow()})
    cage = cube(tex, (info["bw"] / 2 - 0.1, lant_y - 0.1, -1.1), (2.2, 3.2, 2.2), {"*": noisy((60, 58, 62), var=6, ao=False)}, inflate=0.05)
    bones.append(bone("lantern", "body", (info["bw"] / 2 + 1, lant_y + 1.5, 0), cubes=[lantern, cage]))
    cloak = cube(tex, (-4.2, info["body_y0"] + 3.5, 2), (8.4, 9, 1), {"*": combine(noisy((95, 82, 58), var=12), stitches(rows=3))},
                 pivot=(0, info["body_y1"], 2), rotation=(8, 0, 0))
    bones.append(bone("cloak", "body", (0, info["body_y1"], 2), cubes=[cloak]))
    belt = cube(tex, (-4.1, info["body_y0"] + 5.5, -2.1), (8.2, 1.4, 4.2), {"*": combine(noisy((70, 50, 32), var=8), buckle(color=(170,130,40), ring=metal))})
    pouch = cube(tex, (-1.5, info["body_y0"] + 1, -3), (3, 2.4, 1.6), {"*": noisy(leather, var=10)})
    pouch2 = cube(tex, (1.6, info["body_y0"] + 1.2, -2.9), (2, 1.8, 1.4), {"*": combine(noisy(leather, var=10), buckle((170,130,40), metal))})
    bones.append(bone("belt", "body", (0, 0, 0), cubes=[belt, pouch, pouch2]))
    _npc_depth_pass(tex, bones, info, trim_c=metal, cuff_c=leather, buckle_c=metal)
    return tex, bones, info, name


def build_herdeiro_r1():
    """Mestre -- Ilda, a Cartografa: cachecol vermelho, colete verde-oliva, tubo de mapas, oculos, rabo-de-cavalo."""
    name = "herdeiro_r1"
    skin = (203, 155, 115)
    face = dict(iris=(88, 60, 42), pupil=(30, 20, 15), brow=(70, 55, 45), sclera=(248, 242, 232), mouth=(140, 72, 62))
    tex, bones, info = _herdeiro_core(name, hd=(7.5, 7.5, 7.5), bd=(7.5, 11.5, 3.6), ad=(3.6, 11.5, 3.6), ld=(3.8, 12, 3.8),
                                       skin=skin, hair_c=(70, 48, 30), face=face, cloth=(76, 90, 72), leg_c=(60, 55, 48))
    tube = (107, 74, 50)
    scarf = (156, 59, 46)
    tubebone = cube(tex, (-2.6, info["body_y0"] + 1, 2.2), (2.6, 11, 2.6), {"*": combine(noisy(tube, var=10), stitches(rows=3))}, rotation=(14, 0, 10))
    tube_cap_top = cube(tex, (-2.7, info["body_y0"] + 11.5, 2.1), (2.8, 0.8, 2.8), {"*": noisy((60, 48, 40), var=6, ao=False)}, rotation=(14, 0, 10))
    tube_cap_bot = cube(tex, (-2.7, info["body_y0"] + 0.6, 2.3), (2.8, 0.8, 2.8), {"*": noisy((60, 48, 40), var=6, ao=False)}, rotation=(14, 0, 10))
    bones.append(bone("tube", "body", (0, info["body_y1"] - 1, 2.2), cubes=[tubebone, tube_cap_top, tube_cap_bot]))
    scarf1 = cube(tex, (-3, info["body_y1"] - 2, -2.1), (6, 3, 4.2), {"*": combine(noisy(scarf, var=10), stripes((110,30,25), period=4))})
    scarf2 = cube(tex, (-2.6, info["body_y1"] - 4.5, 1.6), (5.2, 4, 1.2), {"*": combine(noisy(scarf, var=10), stripes((110,30,25), period=4))}, rotation=(10, 0, 0))
    knot = cube(tex, (-1.1, info["body_y1"] - 2.6, -2.3), (2.2, 2.2, 1.2), {"*": combine(noisy(_darken(scarf, 0.8), var=8), buckle(_darken(scarf,0.6), _lighten(scarf,30)))})
    bones.append(bone("scarfA", "body", (0, info["body_y1"] - 2, 0), cubes=[scarf1, knot]))
    bones.append(bone("scarfB", "scarfA", (0, info["body_y1"] - 4.5, 1.6), cubes=[scarf2]))
    glasses = cube(tex, (-2.6, info["head_y0"] + info["hh"] * 0.58, -info["hz"]/2 - 0.3), (5.2, 1.4, 0.3), {"*": noisy((190, 160, 70), var=6, ao=False)})
    bones.append(bone("glasses", "head", (0, 0, 0), cubes=[glasses]))
    pony = cube(tex, (-1, info["head_y0"] + 2, 3.2), (2, 5, 2), {"*": combine(noisy((70,48,30), var=10), stripes((70,48,30), period=2))})
    bones.append(bone("ponytail", "head", (0, 0, 0), cubes=[pony]))
    _npc_depth_pass(tex, bones, info, trim_c=(190, 160, 70), cuff_c=(76, 90, 72), buckle_c=(190, 160, 70))
    return tex, bones, info, name


def build_herdeiro_r2():
    """Doador de missoes -- Joaquim, o Postigo: cajado alto com lanterna, capuz solto, prancheta, rugas, cabelo branco."""
    name = "herdeiro_r2"
    skin = (199, 155, 120)
    face = dict(iris=(80, 70, 60), pupil=(30, 25, 20), brow=(235, 232, 225), sclera=(240, 235, 225), mouth=(150, 90, 80))
    tex, bones, info = _herdeiro_core(name, hd=(7.5, 7.5, 7.5), bd=(7, 11.5, 3.8), ad=(3.4, 11.5, 3.4), ld=(3.8, 12.5, 3.8),
                                       skin=skin, hair_c=(225, 225, 220), face=face, cloth=(91, 82, 68), leg_c=(60, 52, 42), old=True, wrinkle=True)
    staff = (90, 65, 42)
    staff_bone = cube(tex, (-1, 0, -1), (2, 34, 2), {"*": combine(noisy(staff, var=10), stripes(staff, period=5))}, pivot=(info["bw"]/2 + 2, 0, 0))
    lant = cube(tex, (-1.5, 32, -1.5), (3, 4, 3), {"*": lantern_glow(glow_alpha=190)})
    lant_cage = cube(tex, (-1.6, 31.9, -1.6), (3.2, 4.2, 3.2), {"*": noisy((55, 50, 48), var=6, ao=False)}, inflate=0.04)
    bones.append(bone("staff", "rightArm", (info["bw"]/2 + 2, info["arm_y0"] + 2, 0), cubes=[staff_bone, lant, lant_cage]))
    hood = cube(tex, (-5, info["body_y1"] - 3, 2), (10, 7, 3.4), {"*": noisy((70,64,54), var=10)}, pivot=(0, info["body_y1"], 2), rotation=(14,0,0))
    bones.append(bone("cloak", "body", (0, info["body_y1"], 2), cubes=[hood]))
    board = cube(tex, (-info["bw"]/2 - 1.2, info["body_y0"] + 4, -1), (1, 5, 3.5), {"*": noisy((150,120,80), var=10)})
    bones.append(bone("board", "body", (0, 0, 0), cubes=[board]))
    belt = cube(tex, (-info["bw"]/2 - 0.1, info["body_y0"] + 5.2, -info["bz"]/2 - 0.1), (info["bw"]+0.2, 1.3, info["bz"]+0.2), {"*": noisy((48, 40, 30), var=8)})
    bones.append(bone("belt", "body", (0, 0, 0), cubes=[belt]))
    hairtop = cube(tex, (-info["hw"]*0.45, info["head_y1"] - 0.3, -info["hz"]*0.45), (info["hw"]*0.9, 1.6, info["hz"]*0.9), {"*": noisy((230,230,225), var=10)})
    bones.append(bone("hairtop", "head", (0,0,0), cubes=[hairtop]))
    _npc_depth_pass(tex, bones, info, trim_c=(150, 120, 80), cuff_c=(91, 82, 68), buckle_c=(200, 154, 60))
    return tex, bones, info, name


def build_herdeiro_r3():
    """Moradora A -- Rosa, a Padeira: avental branco-farinha, lenco vermelho, farinha no rosto."""
    name = "herdeiro_r3"
    skin = (215, 170, 130)
    face = dict(iris=(92, 62, 40), pupil=(32, 22, 16), brow=(90, 65, 45), sclera=(250, 245, 235), mouth=(170, 90, 95))
    tex, bones, info = _herdeiro_core(name, skin=skin, hair_c=(90, 60, 38), face=face, cloth=(138, 111, 78), leg_c=(120, 95, 65))
    flour = (232, 224, 208)
    apron = cube(tex, (-3.2, info["body_y0"] + 0.5, -2.3), (6.4, 10, 0.4), {"*": combine(noisy(flour, var=10), stitches(rows=2))})
    apron_pocket = cube(tex, (-1.8, info["body_y0"] + 1.2, -2.6), (3.6, 2.4, 0.3), {"*": noisy((200, 192, 176), var=8)})
    bones.append(bone("apron", "body", (0, 0, 0), cubes=[apron, apron_pocket]))
    kerchief = cube(tex, (-4.1, info["head_y1"] - 0.5, -4.1), (8.2, 2, 8.2), {"*": noisy((178, 58, 58), var=10)}, inflate=0.08)
    kerchief_knot = cube(tex, (-1, info["head_y1"] + 0.3, 2.6), (2, 1.6, 1.4), {"*": noisy((150, 44, 44), var=8, ao=False)})
    bones.append(bone("kerchief", "head", (0, 0, 0), cubes=[kerchief, kerchief_knot]))
    flour_mark = cube(tex, (-info["aw"] - 0.1, info["arm_y0"], -info["az"]/2 - 0.05), (info["aw"]+0.2, 2, info["az"]+0.1), {"*": combine(noisy(flour, var=10, ao=False))})
    bones.append(bone("flourSleeve", "rightArm", (0, 0, 0), cubes=[flour_mark]))
    _npc_depth_pass(tex, bones, info, trim_c=(178, 58, 58), cuff_c=(138, 111, 78), buckle_c=(200, 154, 60))
    return tex, bones, info, name


def build_herdeiro_r4():
    """Morador B -- Bento, o Aprendiz: corpo menor, camisa fuliginosa, luva assimetrica, oculos na testa, martelo."""
    name = "herdeiro_r4"
    skin = (205, 160, 120)
    face = dict(iris=(80, 55, 35), pupil=(28, 18, 12), brow=(70, 50, 35), sclera=(245, 240, 230), mouth=(140, 72, 62))
    sc = 0.9
    tex, bones, info = _herdeiro_core(name, hd=(7.2, 7.2, 7.2), bd=(7.2*sc, 10.8*sc, 3.6*sc), ad=(3.6*sc, 10.8*sc, 3.6*sc), ld=(3.6, 11, 3.6),
                                       skin=skin, hair_c=(55, 42, 30), face=face, cloth=(70, 68, 62), leg_c=(60, 55, 48))
    glove = (90, 62, 40)
    glove_c = cube(tex, (-info["aw"] - 0.1, info["arm_y0"], -info["az"]/2 - 0.05), (info["aw"]+0.2, 3, info["az"]+0.1), {"*": noisy(glove, var=10)})
    bones.append(bone("glove", "rightArm", (0, 0, 0), cubes=[glove_c]))
    goggles = cube(tex, (-2.6, info["head_y1"] - 1.6, -info["hz"]/2 - 0.2), (5.2, 1.6, 0.3), {"*": noisy((150, 150, 110), var=8, ao=False)})
    bones.append(bone("goggles", "head", (0, 0, 0), cubes=[goggles]))
    hammer_h = cube(tex, (-0.5, info["body_y0"] + 1, -info["bz"]/2 - 1.3), (1, 3, 1), {"*": noisy((90,70,50))})
    hammer_head = cube(tex, (-1.2, info["body_y0"] + 3.6, -info["bz"]/2 - 1.6), (2.4, 1.2, 1.6), {"*": noisy((110,110,115))})
    bones.append(bone("hammer", "body", (0, 0, 0), cubes=[hammer_h, hammer_head]))
    toolpouch = cube(tex, (info["bw"]/2 - 1.6, info["body_y0"] + 1, -info["bz"]/2 - 0.1), (1.6, 2.2, 1.4), {"*": noisy((78, 60, 42), var=10)})
    bones.append(bone("toolPouch", "body", (0, 0, 0), cubes=[toolpouch]))
    _npc_depth_pass(tex, bones, info, trim_c=(150, 150, 110), cuff_c=(70, 68, 62), buckle_c=(90, 62, 40))
    return tex, bones, info, name


def build_herdeiro_r5():
    """Guarda -- Capita Aurelio: peitoral de ferro, ombreiras assimetricas, capa so no ombro direito, lanca."""
    name = "herdeiro_r5"
    skin = (200, 148, 108)
    face = dict(iris=(70, 55, 45), pupil=(25, 18, 14), brow=(60, 45, 35), sclera=(240, 235, 225), mouth=(140, 70, 60))
    tex, bones, info = _herdeiro_core(name, hd=(8, 8, 8), bd=(8.5, 12.5, 4.6), ad=(4, 12.5, 4), ld=(4.2, 13, 4.2),
                                       skin=skin, hair_c=(45, 35, 28), face=face, cloth=(91, 67, 48), leg_c=(60, 48, 35))
    iron = (154, 156, 162)
    chest = cube(tex, (-4, info["body_y0"] + 2, -2.4), (8, 8, 1), {"*": combine(noisy(iron, var=12), plate_seams(iron, cols=2, rows=2))})
    mail_edge = cube(tex, (-4.1, info["body_y0"] + 1.5, -2.5), (8.2, 0.7, 1.2), {"*": noisy((110, 112, 118), var=18, ao=False)})
    bones.append(bone("chest", "body", (0, 0, 0), cubes=[chest, mail_edge]))
    paul_r = cube(tex, (-info["bw"]/2 - 1, info["body_y1"] - 3, -2.5), (1.6, 3, 5), {"*": plate_seams(iron, cols=1, rows=2)})
    paul_r_rivet = cube(tex, (-info["bw"]/2 - 0.55, info["body_y1"] - 1.6, -0.6), (0.7, 0.7, 0.7), {"*": buckle(_lighten(iron, 20), _lighten(iron, 60))})
    paul_l = cube(tex, (info["bw"]/2 - 0.6, info["body_y1"] - 2.5, -2), (1.2, 2.4, 4), {"*": plate_seams(iron, cols=1, rows=2)})
    paul_l_rivet = cube(tex, (info["bw"]/2 - 0.3, info["body_y1"] - 1.3, -0.4), (0.6, 0.6, 0.6), {"*": buckle(_lighten(iron, 20), _lighten(iron, 60))})
    bones.append(bone("paulR", "body", (0, 0, 0), cubes=[paul_r, paul_r_rivet]))
    bones.append(bone("paulL", "body", (0, 0, 0), cubes=[paul_l, paul_l_rivet]))
    cape = cube(tex, (-info["bw"]/2 - 1.2, info["body_y0"] + 2, 1.6), (4.4, 10, 1), {"*": combine(noisy((91, 46, 46), var=12), stitches(rows=3))},
                pivot=(-info["bw"]/2, info["body_y1"], 1.6), rotation=(10, 0, 0))
    bones.append(bone("cloak", "body", (0, info["body_y1"], 1.6), cubes=[cape]))
    spear = cube(tex, (-1, 0, -1), (2, 40, 2), {"*": noisy((90, 70, 50), var=10)})
    spear_tip = cube(tex, (-1.4, 38, -1.4), (2.8, 4, 2.8), {"*": noisy((190, 192, 198), var=10, ao=False)})
    bones.append(bone("spear", "rightArm", (info["bw"]/2 + 1.6, info["arm_y0"], 0), cubes=[spear, spear_tip]))
    shield = cube(tex, (-5, info["body_y0"] + 3, 2), (10, 10, 1), {"*": combine(noisy((110, 82, 54), var=12), buckle((154,156,162), (190,192,198)))})
    bones.append(bone("shield", "body", (0, 0, 0), cubes=[shield]))
    helm = cube(tex, (-4.4, info["head_y1"] - 1.5, -4.4), (8.8, 2, 8.8), {"*": noisy(iron, var=10, ao=False)})
    bones.append(bone("helm", "head", (0, 0, 0), cubes=[helm]))
    _npc_depth_pass(tex, bones, info, trim_c=iron, cuff_c=(91, 67, 48), buckle_c=iron)
    return tex, bones, info, name


HERDEIRO_BUILDERS = [build_herdeiro_r0, build_herdeiro_r1, build_herdeiro_r2,
                      build_herdeiro_r3, build_herdeiro_r4, build_herdeiro_r5]


# ----------------------------------------------------------------------------
# raca 1: Shadar-kai -- 6 papeis (mark_variant 0..5)
# ----------------------------------------------------------------------------

def _shadar_core(name, hd=(7, 8, 7), bd=(7, 14, 3.5), ad=(3.4, 13, 3.4), ld=(3.4, 15, 3.4),
                  skin=(150, 140, 160), hair_c=(238, 236, 246), mantle=(64, 42, 92),
                  silver=(220, 220, 232), eye=(185, 70, 250), mouth=(78, 52, 86), show_face=True):
    tex = Tex(f"npc_{name}")
    if show_face:
        head_paints = {
            "north": combine(noisy(skin, var=8), face_full(skin, iris=eye, pupil=(20, 10, 35), brow=(205, 200, 220),
                     sclera=(222, 215, 232), mouth=mouth, pupil_glow=220)),
            "*": noisy(skin, var=8),
        }
    else:
        head_paints = {"*": combine(noisy(_darken(mantle, 0.55), var=6), eyes_overlay(eye, glow_alpha=245, ew=0.22, eh=0.12, yf=0.42))}
    body_paints = {"*": combine(noisy(mantle, var=10), rune_marks(silver, glow_alpha=255, count=3))}
    arm_paints = {"*": noisy(skin, var=8)}
    leg_paints = {"*": noisy(mantle, var=10)}
    bones, info = humanoid_core(
        tex, hd=hd, bd=bd, ad=ad, ld=ld,
        paints={"head": head_paints, "body": body_paints, "arm": arm_paints, "leg": leg_paints},
    )
    ear_r = cube(tex, (-hd[0]/2 - 1.1, info["head_y0"] + hd[1]*0.5, -0.5), (1.1, 3.2, 1.6),
                 {"*": combine(noisy(skin, var=8), buckle(silver, (230, 230, 235)))})
    ear_l = cube(tex, (hd[0]/2, info["head_y0"] + hd[1]*0.5, -0.5), (1.1, 3.2, 1.6),
                 {"*": combine(noisy(skin, var=8), buckle(silver, (230, 230, 235)))})
    bones.append(bone("ears", "head", (0, 0, 0), cubes=[ear_r, ear_l]))
    boot_r = cube(tex, (-info["lw"] - info["gap"]/2, 0, -info["lz"]/2 - 0.2), (info["lw"], 2.5, info["lz"] + 0.4), {"*": noisy((20, 18, 26), var=8)})
    boot_l = cube(tex, (info["gap"]/2, 0, -info["lz"]/2 - 0.2), (info["lw"], 2.5, info["lz"] + 0.4), {"*": noisy((20, 18, 26), var=8)})
    bones.append(bone("bootsR", "rightLeg", (0, 0, 0), cubes=[boot_r]))
    bones.append(bone("bootsL", "leftLeg", (0, 0, 0), cubes=[boot_l]))
    ring_belt = cube(tex, (-bd[0]/2 - 0.1, info["body_y0"] + 1, -bd[2]/2 + 0.1), (bd[0] + 0.2, 1, bd[2]), {"*": combine(noisy((40, 35, 48), var=8), buckle(silver, (220, 220, 230)))})
    bones.append(bone("waistRing", "body", (0, 0, 0), cubes=[ring_belt]))
    # depth pass v0.12.1: trim de prata bordada no colarinho -- camada externa
    # fina (nunca muda a silhueta) que reforca a identidade "prata = ancora".
    collar_trim = cube(tex, (-bd[0]/2 - 0.05, info["body_y1"] - 0.5, -bd[2]/2 - 0.05), (bd[0] + 0.1, 0.6, bd[2] + 0.1),
                       {"*": noisy(silver, var=6, ao=False)}, inflate=0.05)
    bones.append(bone("collarTrim", "body", (0, 0, 0), cubes=[collar_trim]))
    return tex, bones, info


def build_shadar_r0():
    """Mercador -- Vaelith, Tecela de Veus: manto alargado p/ baixo, correntes cruzadas, capuz solto (rosto a mostra)."""
    name = "shadar_r0"
    tex, bones, info = _shadar_core(name)
    hair_c = (238, 236, 246)
    mantle = (64, 42, 92)
    silver = (220, 220, 232)
    hair_top = cube(tex, (-3.6, info["head_y1"] - 0.5, -3.6), (7.2, 2.5, 7.2), {"*": noisy(hair_c, var=8)}, inflate=0.1)
    hair_back = cube(tex, (-3.6, info["head_y0"] + 1, 2.8), (7.2, 7, 1.6), {"*": combine(noisy(hair_c, var=10), stripes(hair_c, period=2))})
    bones.append(bone("hair", "head", (0, 0, 0), cubes=[hair_top, hair_back]))
    hood = cube(tex, (-4.2, info["head_y1"] - 2, -1), (8.4, 2, 5), {"*": noisy(mantle, var=10)}, inflate=0.1)
    bones.append(bone("hood", "head", (0, 0, 0), cubes=[hood]))
    mantle_a = cube(tex, (-4.4, info["body_y0"] - 1, 1.6), (8.8, 15, 1), {"*": combine(noisy(mantle, var=10), rune_marks(silver, glow_alpha=255, count=5))},
                    pivot=(0, info["body_y1"], 1.6), rotation=(6, 0, 0))
    mantle_b = cube(tex, (-5.6, info["body_y0"] - 3, 1.9), (11.2, 6, 1), {"*": noisy(mantle, var=10)},
                    pivot=(0, info["body_y0"] - 1, 1.9), rotation=(10, 0, 0))
    bones.append(bone("mantle", "body", (0, info["body_y1"], 1.6), cubes=[mantle_a, mantle_b]))
    chain_l = cube(tex, (-3.8, info["body_y0"] + 3, -1), (0.8, 7, 0.8), {"*": noisy(silver, var=10, ao=False)})
    chain_r = cube(tex, (3, info["body_y0"] + 3, -1), (0.8, 7, 0.8), {"*": noisy(silver, var=10, ao=False)})
    bones.append(bone("chains", "body", (0, info["body_y1"] - 1, -1), cubes=[chain_l, chain_r]))
    pauldron_r = cube(tex, (-info["bw"]/2 - 0.8, info["body_y1"] - 2.5, -2), (1, 2, 4), {"*": rune_marks(silver, glow_alpha=255, count=2)})
    pauldron_l = cube(tex, (info["bw"]/2 - 0.2, info["body_y1"] - 2.5, -2), (1, 2, 4), {"*": rune_marks(silver, glow_alpha=255, count=2)})
    bones.append(bone("pauldrons", "body", (0, 0, 0), cubes=[pauldron_r, pauldron_l]))
    # depth pass v0.12.1: espinhos de prata nas ombreiras + elos visiveis da
    # corrente cruzada + friso no capuz -- camadas de detalhe pedidas no concept
    # (pauldron spikes, chain links, hood rim).
    spike_r = cube(tex, (-info["bw"]/2 - 0.9, info["body_y1"] - 1, -1), (0.6, 1.4, 0.6), {"*": noisy(_darken(silver, 0.6), var=6, ao=False)}, rotation=(0, 0, -20))
    spike_l = cube(tex, (info["bw"]/2 - 0.1, info["body_y1"] - 1, -1), (0.6, 1.4, 0.6), {"*": noisy(_darken(silver, 0.6), var=6, ao=False)}, rotation=(0, 0, 20))
    bones.append(bone("pauldronSpikes", "body", (0, 0, 0), cubes=[spike_r, spike_l]))
    chain_link_a = cube(tex, (-4.1, info["body_y0"] + 6, -1.3), (1.4, 1.3, 1.4), {"*": noisy(silver, var=6, ao=False)})
    chain_link_b = cube(tex, (2.7, info["body_y0"] + 6, -1.3), (1.4, 1.3, 1.4), {"*": noisy(silver, var=6, ao=False)})
    bones.append(bone("chainLinks", "chains", (0, 0, 0), cubes=[chain_link_a, chain_link_b]))
    hood_rim = cube(tex, (-4.3, info["head_y1"] - 2.1, -1.1), (8.6, 0.4, 0.4), {"*": noisy(silver, var=6, ao=False)})
    bones.append(bone("hoodRim", "head", (0, 0, 0), cubes=[hood_rim]))
    return tex, bones, info, name


def build_shadar_r1():
    """Mestre -- Ithrae, Cacador de Ecos: capuz fechado (sem rosto), adagas em X nas costas, tiras de couro."""
    name = "shadar_r1"
    tex, bones, info = _shadar_core(name, hd=(6, 7, 6), bd=(5.5, 11.5, 3), ad=(3, 11.5, 3), ld=(3, 13.5, 3),
                                     mantle=(42, 58, 78), show_face=False)
    couro = (46, 40, 52)
    tira = (70, 62, 78)
    silver = (205, 205, 215)
    tat = (150, 210, 255)
    hood = cube(tex, (-3.6, info["head_y1"] - 3, -3.6), (7.2, 3.6, 7.2), {"*": noisy(couro, var=8)}, inflate=0.18)
    bones.append(bone("hoodFull", "head", (0, 0, 0), cubes=[hood]))
    bands = cube(tex, (-info["bw"]/2 - 0.1, info["body_y0"], -info["bz"]/2 - 0.1), (info["bw"]+0.2, info["bh"], info["bz"]+0.2), {"*": combine(noisy(tira, var=8), stripes(couro, period=3))})
    bones.append(bone("strapsBody", "body", (0, 0, 0), cubes=[bands]))
    tat_r = cube(tex, (-info["bw"]/2 - info["aw"] - 0.1, info["arm_y0"], -info["az"]/2 - 0.1), (info["aw"]+0.2, 3, info["az"]+0.2), {"*": combine(noisy(skin:=(150,140,160), var=8), tattoo_lines(tat, glow_alpha=190, count=1))})
    tat_l = cube(tex, (info["bw"]/2 - 0.1, info["arm_y0"], -info["az"]/2 - 0.1), (info["aw"]+0.2, 3, info["az"]+0.2), {"*": combine(noisy((150,140,160), var=8), tattoo_lines(tat, glow_alpha=190, count=1))})
    bones.append(bone("tattooR", "rightArm", (0, 0, 0), cubes=[tat_r]))
    bones.append(bone("tattooL", "leftArm", (0, 0, 0), cubes=[tat_l]))
    dagger_a = cube(tex, (-1.5, info["body_y1"] - 10, 1.4), (1, 10, 0.6), {"*": noisy(silver, var=6, ao=False)}, rotation=(0, 0, 35))
    dagger_b = cube(tex, (0.5, info["body_y1"] - 10, 1.4), (1, 10, 0.6), {"*": noisy(silver, var=6, ao=False)}, rotation=(0, 0, -35))
    bones.append(bone("daggersX", "body", (0, info["body_y1"] - 2, 1.4), cubes=[dagger_a, dagger_b]))
    belt_pouch = cube(tex, (-info["bw"]/2 - 0.1, info["body_y0"] + 1, -1), (1.4, 2, 1.6), {"*": noisy(couro, var=8)})
    bones.append(bone("pouchBelt", "body", (0, 0, 0), cubes=[belt_pouch]))
    # depth pass v0.12.1: cabos das adagas (detalhe separado da lamina) + friso
    # fino na borda do capuz fechado (concept: dagger hilts, hood rim).
    hilt_a = cube(tex, (-2, info["body_y1"] - 10.8, 1.3), (1.6, 1.2, 1), {"*": noisy(tira, var=6, ao=False)}, rotation=(0, 0, 35))
    hilt_b = cube(tex, (0, info["body_y1"] - 10.8, 1.3), (1.6, 1.2, 1), {"*": noisy(tira, var=6, ao=False)}, rotation=(0, 0, -35))
    bones.append(bone("daggerHilts", "body", (0, 0, 0), cubes=[hilt_a, hilt_b]))
    hood_rim = cube(tex, (-4.4, info["head_y1"] - 3.2, -3.9), (8.8, 0.5, 8.2), {"*": noisy(silver, var=6, ao=False)}, inflate=0.1)
    bones.append(bone("hoodRimTrim", "head", (0, 0, 0), cubes=[hood_rim]))
    return tex, bones, info, name


def build_shadar_r2():
    """Missoes -- Moriel, Arauto de Dividas: sino-corrente nas costas, manto liso, pergaminhos no cinto."""
    name = "shadar_r2"
    tex, bones, info = _shadar_core(name)
    mantle = (64, 42, 92)
    silver = (224, 224, 234)
    cape = cube(tex, (-4, info["body_y0"] - 1, 1.6), (8, 15, 0.6), {"*": noisy(mantle, var=10)}, pivot=(0, info["body_y1"], 1.6), rotation=(6, 0, 0))
    bones.append(bone("mantle", "body", (0, info["body_y1"], 1.6), cubes=[cape]))
    hair_top = cube(tex, (-3.6, info["head_y1"] - 0.5, -3.6), (7.2, 2, 7.2), {"*": noisy((238,236,246), var=8)}, inflate=0.1)
    bones.append(bone("hair", "head", (0, 0, 0), cubes=[hair_top]))
    chain = cube(tex, (-0.5, info["body_y1"] - 9, 2), (1, 5, 1), {"*": noisy(silver, var=6, ao=False)})
    bell = cube(tex, (-1.5, info["body_y1"] - 13, 1.5), (3, 4, 3), {"*": combine(noisy(silver, var=6), buckle((230,230,235), (250,250,252)))})
    bones.append(bone("bellChain", "body", (0, info["body_y1"] - 3, -1.8), cubes=[chain, bell]))
    scroll_a = cube(tex, (-info["bw"]/2 - 0.1, info["body_y0"] + 1, -1.6), (1.2, 2.4, 1.2), {"*": noisy((150, 120, 80), var=10)})
    scroll_b = cube(tex, (info["bw"]/2 - 1.1, info["body_y0"] + 1, -1.6), (1.2, 2.4, 1.2), {"*": noisy((150, 120, 80), var=10)})
    bones.append(bone("scrolls", "body", (0, 0, 0), cubes=[scroll_a, scroll_b]))
    # depth pass v0.12.1: rebites no sino de prata + tampas de couro nas pontas
    # dos pergaminhos (concept: identidade sonora/material da raca).
    rivet_a = cube(tex, (-1.3, info["body_y1"] - 11, 1.3), (0.6, 0.6, 0.6), {"*": noisy(_lighten(silver, 20), var=4, ao=False)})
    rivet_b = cube(tex, (0.7, info["body_y1"] - 11, 1.3), (0.6, 0.6, 0.6), {"*": noisy(_lighten(silver, 20), var=4, ao=False)})
    bones.append(bone("bellRivets", "bellChain", (0, 0, 0), cubes=[rivet_a, rivet_b]))
    cap_a = cube(tex, (-info["bw"]/2 - 0.1, info["body_y0"] + 3.3, -1.6), (1.2, 0.3, 1.2), {"*": noisy((90, 70, 50), var=6, ao=False)})
    cap_b = cube(tex, (info["bw"]/2 - 1.1, info["body_y0"] + 3.3, -1.6), (1.2, 0.3, 1.2), {"*": noisy((90, 70, 50), var=6, ao=False)})
    bones.append(bone("scrollCaps", "body", (0, 0, 0), cubes=[cap_a, cap_b]))
    return tex, bones, info, name


def build_shadar_r3():
    """Morador A -- Sereth, Tatuadora de Prata: avental com agulhas, mangas arregacadas, tatuagens visiveis."""
    name = "shadar_r3"
    tex, bones, info = _shadar_core(name)
    silver = (195, 195, 205)
    tat = (150, 210, 255)
    apron = cube(tex, (-3, info["body_y0"] + 0.5, -2), (6, 9, 0.4), {"*": combine(noisy((50, 44, 56), var=10), rune_marks(silver, glow_alpha=255, count=6))})
    bones.append(bone("apron", "body", (0, 0, 0), cubes=[apron]))
    hair_back = cube(tex, (-3.2, info["head_y0"] + 1, 2.6), (6.4, 6, 1.4), {"*": noisy((238,236,246), var=10)})
    bones.append(bone("hairBack", "head", (0, 0, 0), cubes=[hair_back]))
    tat_r = cube(tex, (-info["bw"]/2 - info["aw"] - 0.1, info["arm_y0"], -info["az"]/2 - 0.1), (info["aw"]+0.2, info["ah"], info["az"]+0.2),
                 {"*": combine(noisy((150,140,160), var=8), tattoo_lines(tat, glow_alpha=200, count=2))})
    bones.append(bone("tattooArm", "rightArm", (0, 0, 0), cubes=[tat_r]))
    # depth pass v0.12.1: agulhas de prata espetadas no avental + friso bordado
    # na barra (concept: silver embroidery trim, agulhas presas).
    needle_a = cube(tex, (-1.2, info["body_y0"] + 7.2, -2.1), (0.3, 1.4, 0.3), {"*": noisy(silver, var=4, ao=False)}, rotation=(20, 0, 0))
    needle_b = cube(tex, (0, info["body_y0"] + 7.4, -2.1), (0.3, 1.6, 0.3), {"*": noisy(silver, var=4, ao=False)}, rotation=(-10, 0, 0))
    needle_c = cube(tex, (1.1, info["body_y0"] + 7.1, -2.1), (0.3, 1.3, 0.3), {"*": noisy(silver, var=4, ao=False)}, rotation=(15, 0, 0))
    bones.append(bone("silverNeedles", "apron", (0, 0, 0), cubes=[needle_a, needle_b, needle_c]))
    apron_trim = cube(tex, (-3.1, info["body_y0"] + 0.4, -2.1), (6.2, 0.3, 0.3), {"*": noisy(silver, var=6, ao=False)})
    bones.append(bone("apronTrim", "body", (0, 0, 0), cubes=[apron_trim]))
    return tex, bones, info, name


def build_shadar_r4():
    """Morador B -- Zyrrin, Cantora do Crepusculo: veu facial leve, colar de contas de prata."""
    name = "shadar_r4"
    tex, bones, info = _shadar_core(name, hd=(6.6, 7.6, 6.6), bd=(6.6, 13, 3.3), ad=(3.2, 12.5, 3.2), ld=(3.2, 14.5, 3.2))
    silver = (220, 220, 232)
    hair_top = cube(tex, (-3.4, info["head_y1"] - 0.5, -3.4), (6.8, 2.5, 6.8), {"*": noisy((238,236,246), var=8)}, inflate=0.1)
    hair_back = cube(tex, (-3.4, info["head_y0"] + 1, 2.6), (6.8, 7, 1.4), {"*": noisy((238,236,246), var=10)})
    bones.append(bone("hair", "head", (0, 0, 0), cubes=[hair_top, hair_back]))
    veil = cube(tex, (-2.4, info["head_y0"] + info["hh"]*0.56, -info["hz"]/2 - 0.2), (4.8, 2.2, 0.3), {"*": noisy((70, 70, 85), var=6, ao=False, alpha=190)})
    bones.append(bone("veil", "head", (0, 0, 0), cubes=[veil]))
    necklace = cube(tex, (-2.6, info["body_y1"] - 1.5, -info["bz"]/2 - 0.3), (5.2, 1, 0.4), {"*": noisy(silver, var=6, ao=False)})
    bones.append(bone("necklace", "body", (0, 0, 0), cubes=[necklace]))
    # depth pass v0.12.1: contas individuais no colar + friso na borda do veu
    # (concept: colar de contas de prata, veu facial leve).
    bead_a = cube(tex, (-2.3, info["body_y1"] - 1.8, -info["bz"]/2 - 0.35), (0.7, 0.7, 0.4), {"*": noisy(silver, var=6, ao=False)})
    bead_b = cube(tex, (-0.35, info["body_y1"] - 2, -info["bz"]/2 - 0.4), (0.7, 0.7, 0.4), {"*": noisy(silver, var=6, ao=False)})
    bead_c = cube(tex, (1.6, info["body_y1"] - 1.8, -info["bz"]/2 - 0.35), (0.7, 0.7, 0.4), {"*": noisy(silver, var=6, ao=False)})
    bones.append(bone("necklaceBeads", "necklace", (0, 0, 0), cubes=[bead_a, bead_b, bead_c]))
    veil_trim = cube(tex, (-2.4, info["head_y0"] + info["hh"]*0.56 + 2.1, -info["hz"]/2 - 0.2), (4.8, 0.3, 0.3), {"*": noisy(_darken(silver, 0.6), var=6, ao=False)})
    bones.append(bone("veilTrim", "head", (0, 0, 0), cubes=[veil_trim]))
    return tex, bones, info, name


def build_shadar_r5():
    """Guarda -- Kaelan, Guardiao do Enclave: ombreiras altas em chifre, capa so no ombro, alabarda, elmo aberto."""
    name = "shadar_r5"
    tex, bones, info = _shadar_core(name, hd=(7.5, 8.5, 7.5), bd=(8, 15, 4.4), ad=(3.8, 14, 3.8), ld=(3.8, 16, 3.8))
    iron = (58, 54, 66)
    silver = (205, 205, 218)
    helm = cube(tex, (-4.2, info["head_y1"] - 1.2, -4.2), (8.4, 1.6, 8.4), {"*": noisy(iron, var=8, ao=False)})
    bones.append(bone("helm", "head", (0, 0, 0), cubes=[helm]))
    paul_r = cube(tex, (-info["bw"]/2 - 1.2, info["body_y1"] - 2, -2.5), (1.6, 6, 5), {"*": combine(noisy(iron, var=10), plate_seams(iron, cols=1, rows=3))})
    paul_l = cube(tex, (info["bw"]/2 - 0.4, info["body_y1"] - 1.5, -2), (1.2, 4, 4), {"*": plate_seams(iron, cols=1, rows=2)})
    bones.append(bone("paulR", "body", (0, 0, 0), cubes=[paul_r]))
    bones.append(bone("paulL", "body", (0, 0, 0), cubes=[paul_l]))
    cape = cube(tex, (-info["bw"]/2 - 1.2, info["body_y0"] + 2, 1.6), (4.4, 11, 1), {"*": combine(noisy((50, 36, 66), var=10), rune_marks(silver, glow_alpha=255, count=3))},
                pivot=(-info["bw"]/2, info["body_y1"], 1.6), rotation=(10, 0, 0))
    bones.append(bone("cloak", "body", (0, info["body_y1"], 1.6), cubes=[cape]))
    spear = cube(tex, (-1, 0, -1), (2, 42, 2), {"*": noisy((60, 55, 62), var=8)})
    blade = cube(tex, (-4, 40, -0.7), (8, 5, 1.4), {"*": noisy(silver, var=6, ao=False)}, rotation=(0, 0, 0))
    bones.append(bone("halberd", "rightArm", (info["bw"]/2 + 1.6, info["arm_y0"], 0), cubes=[spear, blade]))
    chest_rune = cube(tex, (-1.6, info["body_y0"] + 7, -info["bz"]/2 - 0.3), (3.2, 2.6, 0.3), {"*": rune_marks((150, 40, 220), glow_alpha=235, count=3)})
    bones.append(bone("chestRune", "body", (0, 0, 0), cubes=[chest_rune]))
    # depth pass v0.12.1: espinhos de armadura nas ombreiras (silhueta de
    # "chifres") + pingente de corrente com runa violeta no cinto.
    spike_r = cube(tex, (-info["bw"]/2 - 0.9, info["body_y1"] + 3, -1.5), (0.8, 2, 0.8), {"*": noisy(_darken(iron, 0.7), var=6, ao=False)})
    spike_l = cube(tex, (info["bw"]/2 + 0.1, info["body_y1"] + 2, -1), (0.6, 1.4, 0.6), {"*": noisy(_darken(iron, 0.7), var=6, ao=False)})
    bones.append(bone("pauldronSpikes", "body", (0, 0, 0), cubes=[spike_r, spike_l]))
    pendant_chain = cube(tex, (-0.4, info["body_y0"] + 1, -info["bz"]/2 - 0.3), (0.8, 2.6, 0.5), {"*": noisy(silver, var=6, ao=False)})
    pendant = cube(tex, (-0.6, info["body_y0"] - 0.6, -info["bz"]/2 - 0.5), (1.2, 1.2, 0.5), {"*": rune_marks((150, 40, 220), glow_alpha=220, count=1)})
    bones.append(bone("beltPendant", "body", (0, 0, 0), cubes=[pendant_chain, pendant]))
    return tex, bones, info, name


SHADAR_BUILDERS = [build_shadar_r0, build_shadar_r1, build_shadar_r2, build_shadar_r3, build_shadar_r4, build_shadar_r5]


# ----------------------------------------------------------------------------
# raca 2: Mudapeles -- 6 papeis (mark_variant 0..5)
# ----------------------------------------------------------------------------

def _mudapele_core(name, hd=(7, 7, 7.5), bd=(8, 10, 5), ad=(4, 10, 4.2), ld=(4.4, 9, 4.4),
                    fur=(112, 86, 58), fur_dark=(68, 50, 34), bone_c=(224, 212, 190), hunch=True,
                    eye=(42, 30, 20), ear_scale=1.0, ruff_c=None, body_extra=None):
    tex = Tex(f"npc_{name}")
    muzzle_c = _lighten(fur, 62)
    head_paints = {
        "north": combine(noisy(fur, var=8, folds=False), deer_face(fur, muzzle_c, eye=eye)),
        "*": noisy(fur, var=8, folds=False),
    }
    body_fill = combine(noisy(fur, var=12), body_extra) if body_extra else noisy(fur, var=12)
    body_paints = {"*": body_fill}
    arm_paints = {"*": noisy(fur, var=12)}
    leg_paints = {"*": noisy(fur_dark, var=10)}
    bones, info = humanoid_core(
        tex, hd=hd, bd=bd, ad=ad, ld=ld,
        paints={"head": head_paints, "body": body_paints, "arm": arm_paints, "leg": leg_paints},
    )
    if hunch:
        # lean sutil (nao diferencial grande entre corpo/cabeca -- isso abria um
        # "V" visivel no pescoco); cabeca afunda um pouco nos ombros p/ nunca
        # deixar costura a mostra mesmo nos angulos 3/4 e perfil.
        for b in bones:
            if b["name"] == "body":
                b["rotation"] = [9, 0, 0]
            if b["name"] == "head":
                b["rotation"] = [-5, 0, 0]
                for c in b["cubes"]:
                    c["origin"][1] -= 0.9
    hw_, hh_, hz_ = info["hw"], info["hh"], info["hz"]
    # focinho/focinheira: box separado SALIENTE na frente da cabeca (snout
    # real, nao rosto chapado) -- bem mais largo/fundo que uma mera mancha,
    # pelagem clara com narinas grandes.
    muz_w, muz_h, muz_d = hw_ * 0.66, hh_ * 0.38, 1.8
    muzzle = cube(tex, (-muz_w / 2, info["head_y0"] + hh_ * 0.04, -hz_ / 2 - muz_d + 0.3),
                  (muz_w, muz_h, muz_d),
                  {"north": combine(noisy(muzzle_c, var=6, folds=False), nostril_dots(_darken(muzzle_c, 0.32))),
                   "*": noisy(muzzle_c, var=6, folds=False)})
    bones.append(bone("muzzle", "head", (0, 0, 0), cubes=[muzzle]))
    # orelhas grandes laterais, com volume (nao chapas finas): duas camadas de
    # profundidade e sombreamento interno mais escuro simulando concha da orelha.
    ear_d, ear_h, ear_w = 1.8 * ear_scale, 3.1 * ear_scale, 2.3 * ear_scale
    ear_y = info["head_y0"] + hh_ * 0.42
    ear_r = cube(tex, (-hw_/2 - ear_d, ear_y, -ear_w/2), (ear_d, ear_h, ear_w),
                 {"west": noisy(_darken(fur, 0.8), var=8), "*": noisy(fur, var=10)},
                 pivot=(-hw_/2, ear_y + ear_h*0.3, 0), rotation=(0, 0, -34))
    ear_l = cube(tex, (hw_/2, ear_y, -ear_w/2), (ear_d, ear_h, ear_w),
                 {"east": noisy(_darken(fur, 0.8), var=8), "*": noisy(fur, var=10)},
                 pivot=(hw_/2, ear_y + ear_h*0.3, 0), rotation=(0, 0, 34))
    bones.append(bone("earsAnim", "head", (0, 0, 0), cubes=[ear_r, ear_l]))
    # ruff de pelagem ao redor do pescoco -- volume que quebra a "caixa" do
    # tronco e reforca leitura de bicho (nunca roupa, pelagem nascida ali).
    ruff_col = ruff_c or _lighten(fur, 26)
    rw, rz = info["bw"] + 2.2, info["bz"] + 2.0
    ruff = cube(tex, (-rw/2, info["body_y1"] - 1.6, -rz/2), (rw, 2.4, rz),
                {"*": combine(noisy(ruff_col, var=12, folds=False), stripes(_darken(ruff_col, 0.8), period=2, strength=10))},
                inflate=0.15)
    bones.append(bone("ruff", "body", (0, 0, 0), cubes=[ruff]))
    # depth pass v0.12.1: tufos de pelagem saindo do ruff -- camada externa que
    # quebra a borda reta do colarete (concept: fur ruff tufts). Precisam
    # ultrapassar a borda ja inflada do ruff (rw/2+0.15) para nao ficarem
    # escondidos dentro do proprio volume do colarete.
    tuft_a = cube(tex, (rw/2 + 0.1, info["body_y1"] - 1.2, -0.6), (0.9, 1.6, 1.2), {"*": noisy(ruff_col, var=10, ao=False)})
    tuft_b = cube(tex, (-rw/2 - 1.0, info["body_y1"] - 1.2, -0.6), (0.9, 1.6, 1.2), {"*": noisy(ruff_col, var=10, ao=False)})
    tuft_c = cube(tex, (-0.5, info["body_y1"] - 0.6, -rz/2 - 0.9), (1, 1.2, 0.8), {"*": noisy(_lighten(ruff_col, 12), var=10, ao=False)})
    bones.append(bone("ruffTufts", "ruff", (0, 0, 0), cubes=[tuft_a, tuft_b, tuft_c]))
    tail_base = info["body_y0"] + 2
    tail_a = cube(tex, (-1, tail_base - 4, 2), (2, 4, 2), {"*": noisy(fur, var=12)})
    tail_b = cube(tex, (-0.8, tail_base - 7, 2.6), (1.6, 3, 1.6), {"*": noisy(fur_dark, var=10)})
    bones.append(bone("tail", "body", (0, tail_base, 2), cubes=[tail_a, tail_b]))
    belt = cube(tex, (-info["bw"]/2 - 0.1, info["body_y0"] + 1, -info["bz"]/2 - 0.1), (info["bw"] + 0.2, 1.4, info["bz"] + 0.2),
                {"*": combine(noisy(_darken(fur_dark, 0.7), var=8, folds=False), stitches(rows=1))})
    bones.append(bone("belt", "body", (0, 0, 0), cubes=[belt]))
    return tex, bones, info


def build_mudapele_r0():
    """Mercador -- Rauk, Farejador-Chefe: chifres assimetricos, colete de couro cru,
    colar de dentes, bolsa de couro, olhos ambar."""
    name = "mudapele_r0"
    amber = (216, 160, 48)
    tex, bones, info = _mudapele_core(name, eye=amber)
    bone_c = (224, 212, 190)
    fur = (112, 86, 58)
    hide = (122, 92, 58)
    antler_base_r = (-info["hw"]/2 - 0.2, info["head_y1"] - 1.4, 0.2)
    antler_base_l = (info["hw"]/2 + 0.2, info["head_y1"] - 1.4, 0.2)
    bones.append(bone("antlers", "head", (0, 0, 0),
                       cubes=antler_branch(tex, -1, antler_base_r, bone_c, scale=1.1, tines=3) +
                             antler_branch(tex, 1, antler_base_l, bone_c, scale=0.68, tines=2)))
    # colete de couro cru sobre a pelagem -- so na frente/costas (laterais
    # continuam mostrando pelagem natural, como pede o concept).
    vest = cube(tex, (-info["bw"]/2 - 0.1, info["body_y0"] + 0.4, -info["bz"]/2 - 0.1), (info["bw"] + 0.2, info["bh"] - 1.2, info["bz"] + 0.2),
                {"north": combine(noisy(hide, var=10, folds=False), stitches(rows=3)),
                 "south": combine(noisy(hide, var=10, folds=False), stitches(rows=2)),
                 "east": noisy(fur, var=10), "west": noisy(fur, var=10),
                 "up": noisy(hide, var=8), "down": noisy(fur, var=10)})
    bones.append(bone("vest", "body", (0, 0, 0), cubes=[vest]))
    necklace = cube(tex, (-2.6, info["body_y1"] - 1.5, -info["bz"]/2 - 0.3), (5.2, 1.4, 0.4), {"*": teeth_necklace(fur)})
    bones.append(bone("necklace", "body", (0, 0, 0), cubes=[necklace]))
    pouch = cube(tex, (-info["bw"]/2 - 0.3, info["body_y0"] + 1, -1), (1.4, 2, 1.8), {"*": noisy((90, 68, 44), var=10)})
    bones.append(bone("pouch", "body", (0, 0, 0), cubes=[pouch]))
    bone_ring_r = cube(tex, (-info["bw"]/2 - info["aw"] - 0.3, info["arm_y0"] + 1, -info["az"]/2), (0.6, 1.2, info["az"]), {"*": noisy(bone_c, var=8)})
    bones.append(bone("armBandR", "rightArm", (0, 0, 0), cubes=[bone_ring_r]))
    # depth pass v0.12.1: contas de osso entre os dentes do colar + tira de
    # couro visivel presa na bolsa (concept: tooth/bone necklace beads, pouch).
    bead_a = cube(tex, (-1.2, info["body_y1"] - 2.2, -info["bz"]/2 - 0.5), (0.6, 0.6, 0.3), {"*": noisy(bone_c, var=6, ao=False)})
    bead_b = cube(tex, (0.6, info["body_y1"] - 2.2, -info["bz"]/2 - 0.5), (0.6, 0.6, 0.3), {"*": noisy(bone_c, var=6, ao=False)})
    bones.append(bone("necklaceBeads", "necklace", (0, 0, 0), cubes=[bead_a, bead_b]))
    pouch_strap = cube(tex, (-info["bw"]/2 - 0.35, info["body_y0"] + 2.9, -1.3), (1.5, 0.3, 0.3), {"*": noisy(_darken(hide, 0.6), var=6, ao=False)})
    bones.append(bone("pouchStrap", "pouch", (0, 0, 0), cubes=[pouch_strap]))
    return tex, bones, info, name


def build_mudapele_r1():
    """Mestre -- Kiva, Xama de Ossos: cajado com cranio, manto de penas/ossos, pintura ritual azul."""
    name = "mudapele_r1"
    tex, bones, info = _mudapele_core(name, hd=(6.6, 6.6, 7), bd=(7.5, 11.5, 4.8), ad=(3.6, 11.5, 4), ld=(4, 9.5, 4),
                                       fur=(86, 68, 48), fur_dark=(56, 44, 30))
    bone_c = (224, 212, 190)
    feather = (216, 200, 160)
    ritual = (64, 152, 200)
    # duas linhas verticais claras sob os olhos (pintura ritual) em vez de um
    # unico bloco solido -- mais legivel como "pintura sobre pelagem".
    ritual_l = cube(tex, (-2.4, info["head_y0"] + info["hh"]*0.08, -info["hz"]/2 - 0.2), (0.9, info["hh"]*0.22, 0.2), {"*": noisy(ritual, var=4, ao=False)})
    ritual_r = cube(tex, (1.5, info["head_y0"] + info["hh"]*0.08, -info["hz"]/2 - 0.2), (0.9, info["hh"]*0.22, 0.2), {"*": noisy(ritual, var=4, ao=False)})
    bones.append(bone("ritualPaint", "head", (0, 0, 0), cubes=[ritual_l, ritual_r]))
    mantle = cube(tex, (-5.2, info["body_y0"] + 1, 1.8), (10.4, 11, 0.6), {"*": feather_rows((140, 112, 64), feather, rows=5)})
    bones.append(bone("featherMantle", "body", (0, info["body_y1"], 1.8), cubes=[mantle]))
    staff = cube(tex, (-1, 0, -1), (2, 20, 2), {"*": noisy((90, 70, 48), var=10)})
    skull = cube(tex, (-2, 19, -2), (4, 4, 4), {"*": bone_mask(bone_c, hole=(20, 16, 14))})
    bones.append(bone("staff", "rightArm", (info["bw"]/2 + 1.6, info["arm_y0"] + 2, 0), cubes=[staff, skull]))
    # depth pass v0.12.1: contas de osso penduradas no manto de penas (concept:
    # manto de penas E ossos -- faltavam os ossos).
    bead_a = cube(tex, (-3.5, info["body_y0"] + 2, 1.5), (0.6, 0.8, 0.3), {"*": noisy(bone_c, var=6, ao=False)})
    bead_b = cube(tex, (3, info["body_y0"] + 2, 1.5), (0.6, 0.8, 0.3), {"*": noisy(bone_c, var=6, ao=False)})
    bones.append(bone("mantleBoneBeads", "featherMantle", (0, 0, 0), cubes=[bead_a, bead_b]))
    return tex, bones, info, name


def build_mudapele_r2():
    """Missoes -- Garrafunda, Contadora de Historias: orelhas grandes, pulseiras de concha, pena no cabelo."""
    name = "mudapele_r2"
    tex, bones, info = _mudapele_core(name, fur=(140, 80, 48), fur_dark=(90, 50, 30), ear_scale=1.5)
    ocre = (232, 208, 96)
    feather_pin = cube(tex, (-0.6, info["head_y1"] + 0.5, 1.5), (1.2, 4.5, 0.4), {"*": feather_rows((216, 200, 160), (140, 112, 64))})
    bones.append(bone("featherPin", "head", (0, 0, 0), cubes=[feather_pin]))
    paint_r = cube(tex, (-info["bw"]/2 - info["aw"] - 0.1, info["arm_y0"], -info["az"]/2 - 0.1), (info["aw"]+0.2, info["ah"], info["az"]+0.2),
                   {"*": combine(noisy((140, 80, 48), var=12), rune_marks(ocre, glow_alpha=255, count=4))})
    bones.append(bone("storyPaint", "rightArm", (0, 0, 0), cubes=[paint_r]))
    bracelet_r = cube(tex, (-info["bw"]/2 - info["aw"] - 0.2, info["arm_y0"] + info["ah"]*0.6, -info["az"]/2), (0.5, 1, info["az"]), {"*": noisy((226, 220, 200), var=6, ao=False)})
    bracelet_l = cube(tex, (info["bw"]/2 - 0.3, info["arm_y0"] + info["ah"]*0.6, -info["az"]/2), (0.5, 1, info["az"]), {"*": noisy((226, 220, 200), var=6, ao=False)})
    bones.append(bone("shellBraceletR", "rightArm", (0, 0, 0), cubes=[bracelet_r]))
    bones.append(bone("shellBraceletL", "leftArm", (0, 0, 0), cubes=[bracelet_l]))
    # depth pass v0.12.1: concha pendurada na pulseira + pintura de historia
    # tambem no braco esquerdo (concept pedia pintura nos dois bracos).
    shell_pendant_r = cube(tex, (-info["bw"]/2 - info["aw"] - 0.5, info["arm_y0"] + info["ah"]*0.5, -info["az"]/2 - 0.3), (0.6, 0.6, 0.4), {"*": noisy((226,220,200), var=6, ao=False)})
    bones.append(bone("shellPendantR", "shellBraceletR", (0, 0, 0), cubes=[shell_pendant_r]))
    story_paint_l = cube(tex, (info["bw"]/2 - 0.1, info["arm_y0"], -info["az"]/2 - 0.1), (info["aw"]+0.2, info["ah"], info["az"]+0.2),
                         {"*": combine(noisy((140, 80, 48), var=12), rune_marks(ocre, glow_alpha=255, count=3))})
    bones.append(bone("storyPaintL", "leftArm", (0, 0, 0), cubes=[story_paint_l]))
    return tex, bones, info, name


def build_mudapele_r3():
    """Morador A -- Tsuli, Curtidora de Peles: bracos manchados de tinta, avental curto c/ bainha, pelagem cinza."""
    name = "mudapele_r3"
    tex, bones, info = _mudapele_core(name, fur=(140, 140, 128), fur_dark=(90, 90, 80))
    apron = cube(tex, (-3, info["body_y0"] + 0.5, -2.7), (6, 6, 0.4), {"*": combine(noisy((96, 68, 42), var=10), stitches(rows=2))})
    bones.append(bone("apron", "body", (0, 0, 0), cubes=[apron]))
    stain = cube(tex, (-info["bw"]/2 - info["aw"] - 0.1, info["arm_y0"], -info["az"]/2 - 0.1), (info["aw"]+0.2, info["ah"], info["az"]+0.2),
                 {"*": combine(noisy((140, 140, 128), var=10, ao=False), rune_marks((160, 90, 50), glow_alpha=255, count=5))})
    bones.append(bone("dyeArm", "rightArm", (0, 0, 0), cubes=[stain]))
    # depth pass v0.12.1: bolsa de ferramentas de curtume + tiras do avental
    # amarradas (concept: pouches, wraps).
    pouch = cube(tex, (-info["bw"]/2 - 0.3, info["body_y0"] + 1, -1), (1.3, 1.8, 1.6), {"*": noisy((90, 68, 44), var=10)})
    bones.append(bone("toolPouch", "body", (0, 0, 0), cubes=[pouch]))
    tie_a = cube(tex, (-2.6, info["body_y0"] + 5.8, -2.8), (0.3, 1.6, 0.3), {"*": noisy((70, 52, 32), var=6, ao=False)})
    tie_b = cube(tex, (2.3, info["body_y0"] + 5.8, -2.8), (0.3, 1.6, 0.3), {"*": noisy((70, 52, 32), var=6, ao=False)})
    bones.append(bone("apronTies", "apron", (0, 0, 0), cubes=[tie_a, tie_b]))
    return tex, bones, info, name


def build_mudapele_r4():
    """Morador B -- Mohr, Rastreador do Bando: postura mais baixa, presas a mostra, pelagem listrada escura, pintura de caca vermelha."""
    name = "mudapele_r4"
    sc = 0.9
    tex, bones, info = _mudapele_core(name, hd=(6.6, 6.6, 7), bd=(7.6*sc, 9*sc, 4.8*sc), ad=(3.8*sc, 9*sc, 4*sc), ld=(4.2, 8, 4.2),
                                       fur=(60, 50, 40), fur_dark=(30, 25, 20),
                                       body_extra=stripes((26, 20, 16), period=3, strength=24))
    for b in bones:
        if b["name"] == "body":
            b["rotation"] = [16, 0, 0]
        if b["name"] == "head":
            b["rotation"] = [-8, 0, 0]
            for c in b["cubes"]:
                c["origin"][1] -= 0.6
    fang_r = cube(tex, (-1.6, info["head_y0"] - 0.5, -info["hz"]/2 - 0.2), (0.6, 1.2, 0.5), {"*": noisy((235, 230, 215), var=4, ao=False)})
    fang_l = cube(tex, (1, info["head_y0"] - 0.5, -info["hz"]/2 - 0.2), (0.6, 1.2, 0.5), {"*": noisy((235, 230, 215), var=4, ao=False)})
    bones.append(bone("fangs", "head", (0, 0, 0), cubes=[fang_r, fang_l]))
    hunt_paint = cube(tex, (-1.8, info["head_y0"] + info["hh"]*0.12, -info["hz"]/2 - 0.2), (1, info["hh"]*0.18, 0.2), {"*": noisy((160, 40, 30), var=4, ao=False)})
    bones.append(bone("huntPaint", "head", (0, 0, 0), cubes=[hunt_paint]))
    # depth pass v0.12.1: pingente de dente/osso no peito + pintura de caca
    # tambem no lado direito do rosto (concept pedia riscos nos dois lados).
    pendant = cube(tex, (-0.6, info["body_y1"] - 1.5, -info["bz"]/2*0.9 - 0.3), (1.2, 1.4, 0.4), {"*": noisy((235, 230, 215), var=4, ao=False)})
    bones.append(bone("toothPendant", "body", (0, 0, 0), cubes=[pendant]))
    hunt_paint_r = cube(tex, (0.8, info["head_y0"] + info["hh"]*0.12, -info["hz"]/2 - 0.2), (1, info["hh"]*0.18, 0.2), {"*": noisy((160, 40, 30), var=4, ao=False)})
    bones.append(bone("huntPaintR", "head", (0, 0, 0), cubes=[hunt_paint_r]))
    return tex, bones, info, name


def build_mudapele_r5():
    """Guarda -- Ossa, Guardia da Garra: chifres grandes simetricos, placas de osso, garras, olhos vermelhos."""
    name = "mudapele_r5"
    tex, bones, info = _mudapele_core(name, hd=(7.5, 7.5, 8), bd=(9, 12, 6), ad=(4.6, 12, 4.6), ld=(5, 10, 5),
                                       fur=(42, 36, 30), fur_dark=(24, 20, 16), eye=(214, 48, 48))
    for b in bones:
        if b["name"] == "body":
            b["rotation"] = [12, 0, 0]
        if b["name"] == "head":
            b["rotation"] = [-6, 0, 0]
            for c in b["cubes"]:
                c["origin"][1] -= 0.6
    bone_c = (216, 208, 184)
    antler_base_r = (-info["hw"]/2 - 0.2, info["head_y1"] - 1.2, 0.2)
    antler_base_l = (info["hw"]/2 + 0.2, info["head_y1"] - 1.2, 0.2)
    bones.append(bone("antlersBig", "head", (0, 0, 0),
                       cubes=antler_branch(tex, -1, antler_base_r, bone_c, scale=1.35, tines=4) +
                             antler_branch(tex, 1, antler_base_l, bone_c, scale=1.35, tines=4)))
    plate = cube(tex, (-5, info["body_y0"] + 3, -3 - 0.1), (10, 7, 0.6), {"*": combine(noisy(bone_c, var=10), plate_seams(bone_c, cols=2, rows=2))})
    bones.append(bone("bonePlate", "body", (0, 0, 0), cubes=[plate]))
    claw_r = cube(tex, (-info["aw"] - 0.1, info["arm_y0"] - 2, -info["az"]/2 - 0.1), (info["aw"]+0.2, 2, info["az"]+0.2), {"*": noisy((40, 36, 32), var=8)})
    claw_l = cube(tex, (info["bw"]/2 - 0.1, info["arm_y0"] - 2, -info["az"]/2 - 0.1), (info["aw"]+0.2, 2, info["az"]+0.2), {"*": noisy((40, 36, 32), var=8)})
    bones.append(bone("clawsR", "rightArm", (0, 0, 0), cubes=[claw_r]))
    bones.append(bone("clawsL", "leftArm", (0, 0, 0), cubes=[claw_l]))
    necklace = cube(tex, (-2.8, info["body_y1"] - 2, -info["bz"]/2 - 0.3), (5.6, 1.6, 0.4), {"*": teeth_necklace((42, 36, 30))})
    bones.append(bone("heavyNecklace", "body", (0, 0, 0), cubes=[necklace]))
    # depth pass v0.12.1: amarras de couro na base das garras + rebites nas
    # placas de osso (concept: wraps on claws, placas de osso amarradas).
    wrap_r = cube(tex, (-info["aw"] - 0.3, info["arm_y0"] - 2.3, -info["az"]/2 - 0.2), (info["aw"]+0.6, 0.8, info["az"]+0.4), {"*": noisy((70, 55, 30), var=8, ao=False)})
    wrap_l = cube(tex, (info["bw"]/2 - 0.3, info["arm_y0"] - 2.3, -info["az"]/2 - 0.2), (info["aw"]+0.6, 0.8, info["az"]+0.4), {"*": noisy((70, 55, 30), var=8, ao=False)})
    bones.append(bone("clawWrapR", "clawsR", (0, 0, 0), cubes=[wrap_r]))
    bones.append(bone("clawWrapL", "clawsL", (0, 0, 0), cubes=[wrap_l]))
    rivet_a = cube(tex, (-2, info["body_y0"] + 4.5, -3.4), (0.7, 0.7, 0.4), {"*": noisy(_lighten(bone_c, 20), var=4, ao=False)})
    rivet_b = cube(tex, (1.4, info["body_y0"] + 4.5, -3.4), (0.7, 0.7, 0.4), {"*": noisy(_lighten(bone_c, 20), var=4, ao=False)})
    bones.append(bone("plateRivets", "bonePlate", (0, 0, 0), cubes=[rivet_a, rivet_b]))
    return tex, bones, info, name


MUDAPELE_BUILDERS = [build_mudapele_r0, build_mudapele_r1, build_mudapele_r2, build_mudapele_r3, build_mudapele_r4, build_mudapele_r5]


# ----------------------------------------------------------------------------
# raca 3: Feericos da Corte do Orvalho (fay, pequeno)
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
# raca 3: Feericos da Corte do Orvalho -- 6 papeis (mark_variant 0..5)
# ----------------------------------------------------------------------------

def _feerico_core(name, hd=(6, 6, 6), bd=(5.5, 8, 3), ad=(2.6, 8, 2.6), ld=(2.6, 7, 2.6),
                   skin=(182, 148, 206), cloth=(92, 140, 90), cloth_dark=(55, 95, 55), face=None,
                   serious=False, hair_c=(235, 205, 225)):
    tex = Tex(f"npc_{name}")
    face = face or dict(iris=(60, 35, 90), pupil=(20, 12, 35), brow=_darken(hair_c, 0.55),
                         sclera=(240, 225, 248), mouth=(130, 75, 125), pupil_glow=190)
    if serious:
        face = dict(face)
        face["mouth"] = (90, 70, 95)
    head_paints = {
        "north": combine(noisy(skin, var=6, folds=False), hair_overlay(hair_c, top_frac=0.26, side_frac=0.16),
                          face_full(skin, **face), blush(color=(240, 150, 170), alpha=120)),
        "*": noisy(skin, var=6, folds=False),
    }
    body_paints = {"*": leaf_pattern(cloth, cloth_dark)}
    arm_paints = {"*": noisy(skin, var=6, folds=False)}
    leg_paints = {"*": leaf_pattern(cloth_dark, cloth)}
    neck_paints = {"*": noisy(skin, var=6, folds=False)}
    bones, info = humanoid_core(
        tex, hd=hd, bd=bd, ad=ad, ld=ld,
        paints={"head": head_paints, "body": body_paints, "arm": arm_paints, "leg": leg_paints, "neck": neck_paints},
        neck=round(hd[1] * 0.19, 2),
    )
    ear_r = cube(tex, (-hd[0] / 2 - 1.1, info["head_y0"] + hd[1] * 0.45, -0.3), (1.1, 1.8, 1.1),
                 {"*": noisy(skin, var=8)}, pivot=(-hd[0] / 2, info["head_y0"] + hd[1] * 0.45, 0), rotation=(0, 0, -36))
    ear_l = cube(tex, (hd[0] / 2, info["head_y0"] + hd[1] * 0.45, -0.3), (1.1, 1.8, 1.1),
                 {"*": noisy(skin, var=8)}, pivot=(hd[0] / 2, info["head_y0"] + hd[1] * 0.45, 0), rotation=(0, 0, 36))
    bones.append(bone("ears", "head", (0, 0, 0), cubes=[ear_r, ear_l]))
    return tex, bones, info


def _feerico_wings(tex, bones, info, base=(225, 245, 245)):
    wing_r = cube(tex, (-9, info["body_y1"] - 1, -0.3), (8.5, 0.3, 5), {"*": wing_membrane(base)}, pivot=(-0.5, info["body_y1"] - 1, 0), rotation=(0, 0, 18))
    wing_l = cube(tex, (0.5, info["body_y1"] - 1, -0.3), (8.5, 0.3, 5), {"*": wing_membrane(base)}, pivot=(0.5, info["body_y1"] - 1, 0), rotation=(0, 0, -18))
    wing_r2 = cube(tex, (-7, info["body_y1"] - 4, -0.2), (6.5, 0.3, 3.6), {"*": wing_membrane(base)}, pivot=(-0.5, info["body_y1"] - 4, 0), rotation=(0, 0, 28))
    wing_l2 = cube(tex, (0.5, info["body_y1"] - 4, -0.2), (6.5, 0.3, 3.6), {"*": wing_membrane(base)}, pivot=(0.5, info["body_y1"] - 4, 0), rotation=(0, 0, -28))
    bones.append(bone("wings", "body", (0, info["body_y1"] - 1, 0), cubes=[wing_r, wing_l, wing_r2, wing_l2]))


def build_feerico_r0():
    """Mercador -- Pervinca, Guardia de Promessas: asas grandes, coroa de cogumelo, vestido em 2 camadas."""
    name = "feerico_r0"
    tex, bones, info = _feerico_core(name)
    _feerico_wings(tex, bones, info)
    petal = (235, 170, 200)
    hair = cube(tex, (-3.2, info["head_y1"] - 0.5, -3.2), (6.4, 2, 6.4), {"*": petal_hair(petal, (250, 220, 235))}, inflate=0.1)
    crown_stem = cube(tex, (-0.5, info["head_y1"] + 1, 0), (1, 1.4, 1), {"*": noisy((235, 235, 230), var=6)})
    crown_cap = cube(tex, (-1.2, info["head_y1"] + 2.2, -0.3), (2.4, 1.2, 2.4), {"*": combine(noisy((200, 60, 60), var=10), stripes((245, 245, 240), period=1))})
    blossoms = []
    for a, (bx, bz) in enumerate([(-1.6, -1.6), (1.6, -1.6), (-1.6, 1.6), (1.6, 1.6)]):
        blossoms.append(cube(tex, (bx, info["head_y1"] + 1.6, bz), (0.9, 0.9, 0.9), {"*": noisy((235, 150, 185), var=8, ao=False)}))
    bones.append(bone("crown", "head", (0, 0, 0), cubes=[hair, crown_stem, crown_cap] + blossoms))
    skirt = cube(tex, (-3.2, info["body_y0"] - 1, -2), (6.4, 2, 4), {"*": leaf_pattern((92,140,90), (55,95,55))})
    skirt2 = cube(tex, (-3.6, info["body_y0"] - 2, -2.3), (7.2, 1.6, 4.6), {"*": petal_hair(petal, (250,220,235))})
    bones.append(bone("skirt", "body", (0, 0, 0), cubes=[skirt, skirt2]))
    pouch = cube(tex, (-info["bw"]/2 - 0.3, info["body_y0"] + 1, -1), (1.2, 1.6, 2), {"*": noisy((110,90,60), var=10)})
    dew_bead = cube(tex, (-info["bw"]/2 - 0.1, info["body_y0"] + 2.7, -0.2), (0.6, 0.6, 0.6), {"*": crystal_core((170, 220, 250), glow_alpha=200)})
    bones.append(bone("pouch", "body", (0, 0, 0), cubes=[pouch, dew_bead]))
    _npc_depth_pass(tex, bones, info, trim_c=petal, cuff_c=(92, 140, 90), buckle_c=(200, 60, 60))
    return tex, bones, info, name


def build_feerico_r1():
    """Mestre -- Salvia-que-Ri: chapeu-cogumelo conico alto, manto de teia translucido, cajado com gota de orvalho."""
    name = "feerico_r1"
    face = dict(iris=(55, 30, 85), pupil=(18, 10, 32), brow=(110, 85, 140), sclera=(238, 222, 246), mouth=(150, 85, 140), pupil_glow=190)
    tex, bones, info = _feerico_core(name, hd=(5.6, 5.6, 5.6), bd=(5, 7.5, 3), ad=(2.4, 7.5, 2.4), ld=(2.4, 6.6, 2.4),
                                      skin=(168, 136, 194), cloth=(74, 112, 80), cloth_dark=(44, 74, 50), face=face)
    moss = (74, 112, 80)
    cone1 = cube(tex, (-3, info["head_y1"] - 0.5, -3), (6, 5, 6), {"*": combine(noisy((150,70,70), var=10), stripes((235,230,225), period=2))}, inflate=0.05)
    cone2 = cube(tex, (-2, info["head_y1"] + 4, -2), (4, 5, 4), {"*": combine(noisy((150,70,70), var=10), stripes((235,230,225), period=2))})
    bones.append(bone("hat", "head", (0, 0, 0), cubes=[cone1, cone2]))
    mantle = cube(tex, (-4, info["body_y0"], 1.6), (8, 9, 0.6), {"*": wing_membrane((200, 232, 224), glow_alpha=150)})
    bones.append(bone("mantle", "body", (0, info["body_y1"], 1.6), cubes=[mantle]))
    leaf_pad_r = cube(tex, (-info["bw"]/2 - 1, info["body_y1"] - 1.6, -1.8), (1, 1.4, 3.2), {"*": leaf_pattern(moss, _darken(moss, 0.7))})
    leaf_pad_l = cube(tex, (info["bw"]/2, info["body_y1"] - 1.6, -1.8), (1, 1.4, 3.2), {"*": leaf_pattern(moss, _darken(moss, 0.7))})
    bones.append(bone("leafPauldrons", "body", (0, 0, 0), cubes=[leaf_pad_r, leaf_pad_l]))
    staff = cube(tex, (-1, 0, -1), (2, 16, 2), {"*": noisy(moss, var=12)})
    drop = cube(tex, (-1.5, 15, -1.5), (3, 3, 3), {"*": crystal_core(glow_color=(140, 224, 240), glow_alpha=190)})
    bones.append(bone("staff", "rightArm", (info["bw"]/2 + 1.6, info["arm_y0"] + 2, 0), cubes=[staff, drop]))
    _npc_depth_pass(tex, bones, info, trim_c=(150, 70, 70), cuff_c=moss, buckle_c=(140, 224, 240))
    return tex, bones, info, name


def build_feerico_r2():
    """Doadora de missoes -- Fiandeira: fuso gigante nas costas com fios coloridos, vestido rosa."""
    name = "feerico_r2"
    face = dict(iris=(55, 35, 70), pupil=(18, 12, 28), brow=(90, 65, 110), sclera=(235, 220, 240), mouth=(95, 60, 70), pupil_glow=190)
    hair_c = (225, 180, 210)
    tex, bones, info = _feerico_core(name, skin=(192, 160, 216), cloth=(216, 140, 176), cloth_dark=(160, 90, 120), face=face, serious=True, hair_c=hair_c)
    bun = cube(tex, (-1.4, info["head_y1"] - 0.4, -0.5), (2.8, 2.2, 2.6), {"*": noisy(hair_c, var=6, folds=False)})
    pin = cube(tex, (0, info["head_y1"] + 1.4, 0), (0.4, 1.6, 0.4), {"*": noisy((235, 235, 230), var=4, ao=False)})
    bones.append(bone("hairBun", "head", (0, 0, 0), cubes=[bun, pin]))
    spindle = cube(tex, (-1, 0, 1.4), (2, 20, 2), {"*": noisy((150, 110, 70), var=10)})
    bones.append(bone("spindle", "body", (0, info["body_y1"] - 1, 2.4), cubes=[spindle]))
    thread_colors = [(200, 60, 60), (60, 140, 200), (230, 200, 60), (90, 200, 120), (170, 90, 200)]
    threads = []
    for i, c in enumerate(thread_colors):
        tx = -2 + i
        threads.append(cube(tex, (tx, 18, 2), (0.6, 6, 0.6), {"*": noisy(c, var=10, ao=False)}))
    bones.append(bone("threads", "spindle", (0, info["body_y1"] - 1, 2.4), cubes=threads))
    apron = cube(tex, (-2.8, info["body_y0"] + 0.5, -2.1), (5.6, 7, 0.4), {"*": combine(noisy((216,216,220), var=10), stripes((180,180,185), period=2))})
    bones.append(bone("apron", "body", (0, 0, 0), cubes=[apron]))
    _npc_depth_pass(tex, bones, info, trim_c=(216, 140, 176), cuff_c=(160, 90, 120), buckle_c=(230, 200, 60))
    return tex, bones, info, name


def build_feerico_r3():
    """Moradora A -- Cardo, Colhedor de Orvalho: cesto com gotas translucidas, chapeu de folha, pele verde-clara."""
    name = "feerico_r3"
    tex, bones, info = _feerico_core(name, skin=(168, 200, 144), cloth=(80, 128, 78), cloth_dark=(50, 84, 50))
    leaf_hat = cube(tex, (-3.4, info["head_y1"] - 0.3, -3.4), (6.8, 1.6, 6.8), {"*": leaf_pattern((80,128,78),(50,84,50))}, inflate=0.1)
    bones.append(bone("hat", "head", (0, 0, 0), cubes=[leaf_hat]))
    basket = cube(tex, (-2.4, info["body_y0"] + 1, 1.8), (4.8, 5, 3), {"*": noisy((120, 95, 60), var=10)})
    drops = []
    for dx, dz in [(-1.6, 2.2), (0, 2.6), (1.4, 2.2)]:
        drops.append(cube(tex, (dx, info["body_y0"]+5, dz), (1, 1, 1), {"*": wing_membrane((168,224,232), glow_alpha=190)}))
    bones.append(bone("basket", "body", (0, info["body_y1"], 1.8), cubes=[basket] + drops))
    leaf_pad = cube(tex, (-info["bw"]/2 - 0.6, info["body_y1"] - 1.4, -1.6), (0.9, 1.2, 2.8), {"*": leaf_pattern((80,128,78), (50,84,50))})
    bones.append(bone("leafPauldron", "body", (0, 0, 0), cubes=[leaf_pad]))
    _npc_depth_pass(tex, bones, info, trim_c=(80, 128, 78), cuff_c=(50, 84, 50), buckle_c=(168, 224, 232))
    return tex, bones, info, name


def build_feerico_r4():
    """Morador B -- Musgoso, Jardineiro de Cogumelos: mais largo, musgo crescendo na roupa, regador."""
    name = "feerico_r4"
    hair_c = (200, 215, 160)
    tex, bones, info = _feerico_core(name, bd=(6.4, 7.6, 3.4), ad=(2.9, 7.6, 2.9), skin=(140, 160, 136), cloth=(96, 118, 86), cloth_dark=(60, 80, 56), hair_c=hair_c)
    hair_back = cube(tex, (-info["hw"] * 0.42, info["head_y1"] - 1.8, info["hz"] * 0.25), (info["hw"] * 0.84, 2.2, info["hz"] * 0.3), {"*": noisy(hair_c, var=6, folds=False)})
    bones.append(bone("hairBack", "head", (0, 0, 0), cubes=[hair_back]))
    moss_r = cube(tex, (-info["bw"]/2 - 0.3, info["body_y1"] - 1.6, -1.8), (1.3, 1.6, 3.6), {"*": noisy((70,110,60), var=14, ao=False)})
    moss_l = cube(tex, (info["bw"]/2 - 1, info["body_y1"] - 1.6, -1.8), (1.3, 1.6, 3.6), {"*": noisy((70,110,60), var=14, ao=False)})
    leaf_tip_r = cube(tex, (-info["bw"]/2 - 0.4, info["body_y1"] - 0.3, -1), (1, 0.9, 2), {"*": leaf_pattern((70,110,60), (45,75,40))})
    leaf_tip_l = cube(tex, (info["bw"]/2 - 0.6, info["body_y1"] - 0.3, -1), (1, 0.9, 2), {"*": leaf_pattern((70,110,60), (45,75,40))})
    bones.append(bone("mossShoulders", "body", (0, 0, 0), cubes=[moss_r, moss_l, leaf_tip_r, leaf_tip_l]))
    can_body = cube(tex, (-1.6, info["body_y0"] + 1, -info["bz"]/2 - 2), (3.2, 2.6, 2), {"*": noisy((120, 128, 110), var=10)})
    can_spout = cube(tex, (1, info["body_y0"] + 2.6, -info["bz"]/2 - 3), (0.6, 0.6, 2), {"*": noisy((120,128,110), var=8, ao=False)})
    bones.append(bone("wateringCan", "rightArm", (0, 0, 0), cubes=[can_body, can_spout]))
    _npc_depth_pass(tex, bones, info, trim_c=(96, 118, 86), cuff_c=(60, 80, 56), buckle_c=(70, 110, 60))
    return tex, bones, info, name


def build_feerico_r5():
    """Guarda -- Tremoco, Guarda de Espinhos: vara de espinhos com leque no topo, armadura de casca, serio."""
    name = "feerico_r5"
    face = dict(iris=(60, 35, 90), pupil=(20, 12, 35), brow=(120, 95, 150), sclera=(240, 225, 248), mouth=(95, 70, 95), pupil_glow=170)
    tex, bones, info = _feerico_core(name, skin=(156, 132, 184), cloth=(107, 74, 50), cloth_dark=(70, 48, 32), face=face, serious=True, hair_c=(90, 70, 60))
    bark = (107, 74, 50)
    plate = cube(tex, (-2.6, info["body_y0"] + 2, -1.6 - 0.1), (5.2, 6, 1), {"*": combine(noisy(bark, var=12), stripes((70,48,32), period=3))})
    studs = []
    for sx in (-1.6, 0, 1.6):
        studs.append(cube(tex, (sx - 0.3, info["body_y0"] + 5, -1.9), (0.6, 0.6, 0.4), {"*": noisy((30, 25, 20), var=6, ao=False)}))
    bones.append(bone("plate", "body", (0, 0, 0), cubes=[plate] + studs))
    hood = cube(tex, (-3.6, info["head_y1"] - 0.5, -3.6), (7.2, 3.4, 7.2), {"*": noisy(bark, var=10)}, inflate=0.08)
    bones.append(bone("hood", "head", (0, 0, 0), cubes=[hood]))
    pole = cube(tex, (-0.8, 0, -0.8), (1.6, 18, 1.6), {"*": noisy((60, 44, 30), var=10)})
    thorns = []
    for a in range(-2, 3):
        thorns.append(cube(tex, (a * 1.4 - 0.4, 17, -0.4), (0.8, 4, 0.8), {"*": noisy((30, 25, 20), var=8, ao=False)}, rotation=(0, 0, a * 10)))
    bones.append(bone("thornStaff", "rightArm", (info["bw"]/2 + 1.3, info["arm_y0"] + 1, 0), cubes=[pole] + thorns))
    _npc_depth_pass(tex, bones, info, trim_c=bark, cuff_c=(70, 48, 32), buckle_c=(30, 25, 20))
    return tex, bones, info, name


FEERICO_BUILDERS = [build_feerico_r0, build_feerico_r1, build_feerico_r2,
                     build_feerico_r3, build_feerico_r4, build_feerico_r5]



# raca 4: Ventanos -- 6 papeis (mark_variant 0..5; r1 ja existe: build_ventano_r1)
# ----------------------------------------------------------------------------

def _ventano_core(name, hd=(8, 8, 8), bd=(8, 12, 4), ad=(4, 12, 4), ld=(4, 12, 4),
                   skin=(190, 140, 95), hair_c=(72, 46, 30), cloth=(56, 104, 122), cloth_d=(36, 74, 92),
                   tattoo=(150, 210, 255)):
    tex = Tex(f"npc_{name}")
    head_paints = {
        "north": combine(noisy(skin, var=8), face_full(skin, iris=(80, 52, 32), pupil=(30, 20, 14),
                 brow=(70, 46, 30), sclera=(248, 238, 220), mouth=(150, 82, 68)), tattoo_lines(tattoo, glow_alpha=190, count=1)),
        "*": noisy(skin, var=8),
    }
    body_paints = {
        "north": combine(feather_rows(cloth, cloth_d, rows=4), stripes(cloth_d, period=6, strength=14)),
        "*": feather_rows(cloth, cloth_d, rows=4),
    }
    arm_paints = {"*": combine(noisy(skin, var=8), bracelet((190, 120, 70)), tattoo_lines(tattoo, glow_alpha=190, count=1))}
    leg_paints = {"*": noisy((150, 110, 80), var=10)}
    bones, info = humanoid_core(
        tex, hd=hd, bd=bd, ad=ad, ld=ld,
        paints={"head": head_paints, "body": body_paints, "arm": arm_paints, "leg": leg_paints},
    )
    hair_top = cube(tex, (-hd[0]*0.51, info["head_y1"] - 0.5, -hd[2]*0.51), (hd[0]*1.02, 1.5, hd[2]*1.02), {"*": noisy(hair_c, var=8)}, inflate=0.05)
    bones.append(bone("hairTop", "head", (0, 0, 0), cubes=[hair_top]))
    belt = cube(tex, (-bd[0]/2 - 0.1, info["body_y0"] + bd[1]*0.42, -bd[2]/2 - 0.1), (bd[0]+0.2, 1.2, bd[2]+0.2), {"*": combine(noisy(hair_c, var=8), buckle((190,120,70),(225,165,110)))})
    bones.append(bone("belt", "body", (0, 0, 0), cubes=[belt]))
    # depth pass v0.12.1: rebites de cobre no cinto -- camada de detalhe comum
    # a todos os Ventanos (material "cobre oxidando" da vila, DESIGN §Ventano).
    # protrusao real (0.3 alem da face frontal do cinto, nao so 0.05) para o
    # rebite nao ficar escondido dentro do volume do proprio cinto.
    rivet_a = cube(tex, (-bd[0]*0.25, info["body_y0"] + bd[1]*0.42 + 0.3, -bd[2]/2 - 0.35), (0.7, 0.7, 0.3), {"*": noisy((190,120,70), var=4, ao=False)})
    rivet_b = cube(tex, (bd[0]*0.25 - 0.7, info["body_y0"] + bd[1]*0.42 + 0.3, -bd[2]/2 - 0.35), (0.7, 0.7, 0.3), {"*": noisy((190,120,70), var=4, ao=False)})
    bones.append(bone("beltRivets", "belt", (0, 0, 0), cubes=[rivet_a, rivet_b]))
    return tex, bones, info


def build_ventano_r0():
    """Mercador -- Aerin, Leitor de Correntes: manto bipartido tipo asas, tranca com 3-4 penas, pulseiras de cobre."""
    name = "ventano_r0"
    tex, bones, info = _ventano_core(name)
    hair = (72, 46, 30)
    feather1 = (210, 205, 180)
    feather2 = (120, 165, 155)
    braid = cube(tex, (-1, info["head_y0"] - 5, 3), (2, 5, 2), {"*": combine(noisy(hair, var=8), stripes(hair, period=2))})
    feather_pin = cube(tex, (-0.8, info["head_y0"] - 9, 3.4), (1.6, 3.5, 0.4), {"*": feather_rows(feather1, (200, 90, 70))})
    feather_pin2 = cube(tex, (0.4, info["head_y0"] - 8, 3.2), (1.2, 2.8, 0.4), {"*": feather_rows(feather2, feather1)})
    bones.append(bone("braid", "head", (0, 0, 0), cubes=[braid, feather_pin, feather_pin2]))
    mantle_a = cube(tex, (-4.6, info["body_y0"] + 2, 1.8), (9.2, 9, 0.6), {"*": feather_rows(feather1, feather2)})
    mantle_b = cube(tex, (-3.6, info["body_y0"], 2.3), (7.2, 7, 0.6), {"*": feather_rows(feather2, feather1)}, rotation=(10, 0, 0))
    tail_feather = cube(tex, (-0.8, info["body_y0"] - 2, 2.6), (1.6, 3, 0.4), {"*": feather_rows((200, 90, 70), feather1)})
    bones.append(bone("mantle", "body", (0, info["body_y1"], 1.8), cubes=[mantle_a, mantle_b, tail_feather]))
    anklet_r = cube(tex, (-3.8, 2, -1.8), (3.6, 1, 3.6), {"*": bracelet((190, 120, 70))})
    anklet_l = cube(tex, (0.2, 2, -1.8), (3.6, 1, 3.6), {"*": bracelet((190, 120, 70))})
    bones.append(bone("ankletR", "rightLeg", (0, 0, 0), cubes=[anklet_r]))
    bones.append(bone("ankletL", "leftLeg", (0, 0, 0), cubes=[anklet_l]))
    # depth pass v0.12.1: contas de cobre na tranca + borlas de pena na ponta
    # do manto (concept: braid beads, lance/manto feather tassels).
    bead_a = cube(tex, (-1.4, info["head_y0"] - 7, 2.3), (0.9, 0.9, 0.4), {"*": noisy((190,120,70), var=4, ao=False)})
    bead_b = cube(tex, (0.6, info["head_y0"] - 4, 2.3), (0.8, 0.8, 0.4), {"*": noisy((190,120,70), var=4, ao=False)})
    bones.append(bone("braidBeads", "braid", (0, 0, 0), cubes=[bead_a, bead_b]))
    tassel = cube(tex, (-0.7, info["body_y0"] - 4.6, 2.9), (1.4, 2.4, 0.5), {"*": feather_rows((200, 90, 70), (210, 205, 180))})
    bones.append(bone("tailTassel", "mantle", (0, 0, 0), cubes=[tassel]))
    return tex, bones, info, name


def build_ventano_r2():
    """Missoes -- Halina, Sineira: sino grande de cobre nas costas, lenco na cabeca, martelinho na mao."""
    name = "ventano_r2"
    tex, bones, info = _ventano_core(name, cloth=(140, 120, 88), cloth_d=(96, 82, 60))
    copper = (180, 112, 60)
    patina = (92, 160, 136)
    kerchief = cube(tex, (-4.1, info["head_y1"] - 0.5, -4.1), (8.2, 2, 8.2), {"*": noisy((140, 120, 88), var=10)}, inflate=0.08)
    bones.append(bone("kerchief", "head", (0, 0, 0), cubes=[kerchief]))
    frame = cube(tex, (-5, info["body_y0"] + 2, 2), (10, 12, 2), {"*": combine(noisy(copper, var=10), stripes(patina, period=5))})
    bell = cube(tex, (-4, info["body_y0"] + 2.5, 2.4), (8, 10, 6), {"*": combine(noisy(copper, var=12), plate_seams(copper, cols=2, rows=2))})
    bones.append(bone("bigBell", "body", (0, info["body_y1"], 2), cubes=[frame, bell]))
    hammer_h = cube(tex, (-0.5, 0, -0.5), (1, 6, 1), {"*": noisy((90, 70, 50))})
    hammer_head = cube(tex, (-1, 5.5, -1), (2, 1.4, 2), {"*": noisy(copper, var=8)})
    bones.append(bone("hammer", "rightArm", (0, info["arm_y0"] + 2, 0), cubes=[hammer_h, hammer_head]))
    # depth pass v0.12.1: rebites de cobre no sino + pingo de patina escorrida
    # (concept: cobre oxidando para patina nas bordas, "gradiente de material").
    rivet_a = cube(tex, (-2, info["body_y0"] + 4, 1.6), (0.8, 0.8, 0.4), {"*": noisy(_lighten(copper, 30), var=4, ao=False)})
    rivet_b = cube(tex, (1.2, info["body_y0"] + 4, 1.6), (0.8, 0.8, 0.4), {"*": noisy(_lighten(copper, 30), var=4, ao=False)})
    bones.append(bone("bellRivets", "bigBell", (0, 0, 0), cubes=[rivet_a, rivet_b]))
    patina_drip = cube(tex, (-1, info["body_y0"] + 2.6, 1.8), (2, 0.8, 0.5), {"*": noisy(patina, var=6, ao=False)})
    bones.append(bone("patinaDrip", "bigBell", (0, 0, 0), cubes=[patina_drip]))
    return tex, bones, info, name


def build_ventano_r3():
    """Morador A -- Soraya, Teceda de Penas: penas penduradas no cinto e punhos, pele clara, roupa clara."""
    name = "ventano_r3"
    tex, bones, info = _ventano_core(name, skin=(200, 152, 104), cloth=(216, 208, 184), cloth_d=(170, 160, 136))
    feather1 = (210, 205, 180)
    feather2 = (120, 165, 155)
    hanging_a = cube(tex, (-4.2, info["body_y0"] - 2, -2), (0.6, 3, 1), {"*": feather_rows(feather1, feather2, rows=3)})
    hanging_b = cube(tex, (-2.4, info["body_y0"] - 2, -2), (0.6, 3, 1), {"*": feather_rows(feather2, feather1, rows=3)})
    hanging_c = cube(tex, (3.6, info["body_y0"] - 2, -2), (0.6, 3, 1), {"*": feather_rows(feather1, feather2, rows=3)})
    bones.append(bone("hangingFeathers", "body", (0, 0, 0), cubes=[hanging_a, hanging_b, hanging_c]))
    cuff_r = cube(tex, (-info["bw"]/2 - info["aw"] - 0.1, info["arm_y0"] + info["ah"]*0.7, -info["az"]/2 - 0.1), (info["aw"]+0.2, 1.4, info["az"]+0.2), {"*": feather_rows(feather1, feather2, rows=2)})
    bones.append(bone("cuffFeatherR", "rightArm", (0, 0, 0), cubes=[cuff_r]))
    # depth pass v0.12.1: punho de penas tambem no braco esquerdo + conta de
    # cobre amarrando a tira (concept: "rodeada por penas penduradas").
    cuff_l = cube(tex, (info["bw"]/2 - 0.1, info["arm_y0"] + info["ah"]*0.7, -info["az"]/2 - 0.1), (info["aw"]+0.2, 1.4, info["az"]+0.2), {"*": feather_rows(feather2, feather1, rows=2)})
    bones.append(bone("cuffFeatherL", "leftArm", (0, 0, 0), cubes=[cuff_l]))
    tie_bead = cube(tex, (-0.4, info["body_y0"] - 2.2, -2.4), (0.8, 0.8, 0.4), {"*": noisy((190,120,70), var=4, ao=False)})
    bones.append(bone("featherTieBead", "hangingFeathers", (0, 0, 0), cubes=[tie_bead]))
    return tex, bones, info, name


def build_ventano_r4():
    """Morador B -- Zaqueu, Guardiao de Ponte: cajado comprido com gancho, mais robusto, roupa escura."""
    name = "ventano_r4"
    tex, bones, info = _ventano_core(name, hd=(8.4, 8.4, 8.4), bd=(8.6, 12.5, 4.4), ad=(4.3, 12.5, 4.3), ld=(4.3, 12, 4.3),
                                      skin=(168, 120, 80), cloth=(40, 50, 60), cloth_d=(26, 34, 42))
    hook_pole = cube(tex, (-0.8, 0, -0.8), (1.6, 36, 1.6), {"*": noisy((90, 70, 50), var=10)})
    hook = cube(tex, (-2, 34, -0.8), (2.8, 3, 1.6), {"*": noisy((150, 150, 155), var=8, ao=False)}, rotation=(0, 0, -30))
    bones.append(bone("hookStaff", "rightArm", (info["bw"]/2 + 1.6, info["arm_y0"] + 2, 0), cubes=[hook_pole, hook]))
    # depth pass v0.12.1: amarras de couro no cajado + bolsa de reparo no cinto
    # (concept: ferramenta de reparo de pontes, "o mais robusto dos Ventanos").
    wrap_a = cube(tex, (-1, 10, -1), (2, 0.6, 2), {"*": noisy((70, 55, 38), var=6, ao=False)})
    wrap_b = cube(tex, (-1, 22, -1), (2, 0.6, 2), {"*": noisy((70, 55, 38), var=6, ao=False)})
    bones.append(bone("poleWraps", "hookStaff", (0, 0, 0), cubes=[wrap_a, wrap_b]))
    pouch = cube(tex, (-info["bw"]/2 - 0.3, info["body_y0"] + 1, -1), (1.3, 1.8, 1.4), {"*": noisy((60, 48, 38), var=8)})
    bones.append(bone("beltPouch", "body", (0, 0, 0), cubes=[pouch]))
    return tex, bones, info, name


def build_ventano_r5():
    """Guarda -- Isaura, Vigia do Alto: manto-asas largo, placas de cobre simetricas, lanca com pena na base."""
    name = "ventano_r5"
    tex, bones, info = _ventano_core(name, hd=(8.4, 8.4, 8.4), bd=(8.4, 14.4, 4.8), ad=(4.2, 14.4, 4.2), ld=(4.2, 14.4, 4.2))
    copper = (180, 112, 60)
    cloth_dk = (44, 72, 88)
    feather1 = (210, 205, 180)
    feather2 = (120, 165, 155)
    helm = cube(tex, (-4.4, info["head_y1"] - 1, -4.4), (8.8, 1.4, 8.8), {"*": noisy(copper, var=8, ao=False)})
    crest = cube(tex, (-0.6, info["head_y1"] + 0.4, -2), (1.2, 3, 4), {"*": feather_rows(feather1, feather2, rows=4)})
    bones.append(bone("helmCrest", "head", (0, 0, 0), cubes=[helm, crest]))
    plate = cube(tex, (-5, info["body_y0"] + 2, -info["bz"]/2 - 0.1), (10, 10, 1), {"*": combine(noisy(copper, var=10), plate_seams(copper, cols=2, rows=2))})
    bones.append(bone("copperPlate", "body", (0, 0, 0), cubes=[plate]))
    mantle_a = cube(tex, (-5.6, info["body_y0"] + 2, 1.8), (11.2, 10, 0.6), {"*": feather_rows(feather1, feather2)})
    mantle_b = cube(tex, (-4.4, info["body_y0"], 2.3), (8.8, 8, 0.6), {"*": feather_rows(feather2, feather1)}, rotation=(10, 0, 0))
    bones.append(bone("mantle", "body", (0, info["body_y1"], 1.8), cubes=[mantle_a, mantle_b]))
    bracelet_r = cube(tex, (-info["bw"]/2 - info["aw"] - 0.2, info["arm_y0"] + info["ah"]*0.6, -info["az"]/2), (0.6, 1.2, info["az"]), {"*": bracelet(copper)})
    bracelet_l = cube(tex, (info["bw"]/2 - 0.4, info["arm_y0"] + info["ah"]*0.6, -info["az"]/2), (0.6, 1.2, info["az"]), {"*": bracelet(copper)})
    bones.append(bone("braceletR", "rightArm", (0, 0, 0), cubes=[bracelet_r]))
    bones.append(bone("braceletL", "leftArm", (0, 0, 0), cubes=[bracelet_l]))
    spear = cube(tex, (-1, 0, -1), (2, 44, 2), {"*": noisy((90, 70, 50), var=10)})
    spear_tip = cube(tex, (-1.4, 42, -1.4), (2.8, 4, 2.8), {"*": noisy((210, 206, 196), var=6, ao=False)})
    spear_feather = cube(tex, (-2, 2, -0.5), (0.6, 5, 1), {"*": noisy((232, 228, 220), var=4, ao=False)})
    bones.append(bone("spear", "rightArm", (info["bw"]/2 + 1.6, info["arm_y0"], 0), cubes=[spear, spear_tip, spear_feather]))
    # depth pass v0.12.1: pena de destaque na BASE da lanca (nao na ponta --
    # detalhe de identidade do concept) + rebites nas placas de cobre simetricas.
    base_feather = cube(tex, (-2.8, 0, -0.7), (0.8, 4, 1.2), {"*": feather_rows((232, 228, 220), (210, 205, 180))})
    bones.append(bone("spearBaseFeather", "spear", (0, 0, 0), cubes=[base_feather]))
    plate_rivet_a = cube(tex, (-3, info["body_y0"] + 4, -info["bz"]/2 - 0.3), (0.6, 0.6, 0.3), {"*": noisy(_lighten(copper, 30), var=4, ao=False)})
    plate_rivet_b = cube(tex, (2.4, info["body_y0"] + 4, -info["bz"]/2 - 0.3), (0.6, 0.6, 0.3), {"*": noisy(_lighten(copper, 30), var=4, ao=False)})
    bones.append(bone("plateRivets", "copperPlate", (0, 0, 0), cubes=[plate_rivet_a, plate_rivet_b]))
    return tex, bones, info, name


def build_ventano_r1():
    """Mestre/Oraculo -- Ciro, Piloto de Rajadas: capa curta de penas, oculos ambar, pena unica no cabelo, velas na perna."""
    name = "ventano_r1"
    tex = Tex(f"npc_{name}")
    skin = (190, 140, 95)
    hair = (72, 46, 30)
    feather1 = (120, 136, 120)
    feather2 = (160, 168, 144)
    amber = (216, 200, 104)

    head_paints = {
        "north": combine(noisy(skin, var=6, folds=False), hair_overlay(hair, top_frac=0.24, side_frac=0.13),
                 face_full(skin, iris=(80, 52, 32), pupil=(30, 20, 14),
                 brow=_darken(hair, 0.7), sclera=(248, 238, 220), mouth=(150, 82, 68))),
        "*": noisy(skin, var=6, folds=False),
    }
    cloth = (74, 120, 136)
    cloth_d = (48, 88, 104)
    body_paints = {
        "north": combine(noisy(cloth, var=10), stripes(cloth_d, period=5, strength=14)),
        "*": noisy(cloth, var=10),
    }
    arm_paints = {"*": sleeve_cuff(cloth, skin)}
    leg_paints = {"*": trouser_boot((150, 110, 80), (60, 44, 32))}

    bones, info = humanoid_core(
        tex, hd=(7.5, 7.5, 7.5), bd=(7.5, 11, 3.6), ad=(3.6, 11, 3.6), ld=(3.8, 11.5, 3.8),
        paints={"head": head_paints, "body": body_paints, "arm": arm_paints, "leg": leg_paints},
    )

    hair_top = cube(tex, (-4, info["head_y1"] - 0.5, -4), (8, 1.5, 8), {"*": noisy(hair, var=8)}, inflate=0.05)
    feather_pin = cube(tex, (-0.6, info["head_y1"] + 1, -3.4), (1.2, 5, 0.4), {"*": feather_rows(feather1, (180, 160, 110))}, rotation=(-14, 0, 0))
    bones.append(bone("hairPin", "head", (0, 0, 0), cubes=[hair_top, feather_pin]))

    goggles = cube(tex, (-2.8, info["head_y0"] + info["hh"] * 0.56, -info["hz"]/2 - 0.3), (5.6, 1.4, 0.3), {"*": noisy((190, 150, 70), var=6, ao=False)})
    lens = cube(tex, (-2.4, info["head_y0"] + info["hh"] * 0.58, -info["hz"]/2 - 0.5), (4.8, 1, 0.2), {"*": glowing_fill(amber, var=4, ao=False)})
    bones.append(bone("goggles", "head", (0, 0, 0), cubes=[goggles, lens]))
    # depth pass v0.12.1: tiras de couro prendendo os oculos de latao (concept:
    # goggles straps) -- camada que contorna a cabeca, nunca so a lente solta.
    strap_a = cube(tex, (-3, info["head_y0"] + info["hh"] * 0.56, -info["hz"]/2), (0.4, 1.4, info["hz"]*0.5), {"*": noisy((90, 70, 50), var=6, ao=False)}, rotation=(0, 20, 0))
    strap_b = cube(tex, (2.6, info["head_y0"] + info["hh"] * 0.56, -info["hz"]/2), (0.4, 1.4, info["hz"]*0.5), {"*": noisy((90, 70, 50), var=6, ao=False)}, rotation=(0, -20, 0))
    bones.append(bone("gogglesStraps", "head", (0, 0, 0), cubes=[strap_a, strap_b]))

    cape = cube(tex, (-5, info["body_y0"] + 4, 1.8), (10, 7, 0.6), {"*": feather_rows(feather1, feather2)})
    bones.append(bone("mantle", "body", (0, info["body_y1"], 1.8), cubes=[cape]))

    sail_r = cube(tex, (-4, 3, -1.8), (0.4, 4, 3.4), {"*": noisy((210, 206, 196), var=8, ao=False)})
    sail_l = cube(tex, (3.6, 3, -1.8), (0.4, 4, 3.4), {"*": noisy((210, 206, 196), var=8, ao=False)})
    bones.append(bone("sailR", "rightLeg", (0, 0, 0), cubes=[sail_r]))
    bones.append(bone("sailL", "leftLeg", (0, 0, 0), cubes=[sail_l]))

    belt = cube(tex, (-4.1, info["body_y0"] + 4.9, -2.1), (8.2, 1.2, 4.2), {"*": combine(noisy(hair, var=8), buckle((190,120,70),(225,165,110)))})
    bones.append(bone("belt", "body", (0, 0, 0), cubes=[belt]))

    return tex, bones, info, name


VENTANO_BUILDERS = [build_ventano_r0, build_ventano_r1, build_ventano_r2, build_ventano_r3, build_ventano_r4, build_ventano_r5]


# ----------------------------------------------------------------------------
# raca 5: Forjados -- 6 papeis (mark_variant 0..5)
# ----------------------------------------------------------------------------

def _forjado_core(name, hd=(9, 9, 9), bd=(12, 14, 6.5), ad=(5.5, 13, 5.5), ld=(5.5, 12, 5.5),
                   stone=(176, 108, 58), stone_dark=(120, 70, 38), moss=(78, 150, 118), glow=(110, 225, 255),
                   eye_w=0.24, eye_h=0.12, rune_on_body=True):
    tex = Tex(f"npc_{name}")
    head_paints = {
        "north": combine(plate_seams(stone, cols=3, rows=2), eyes_overlay(glow, glow_alpha=180, ew=eye_w, eh=eye_h, yf=0.4),
                 mouth_overlay((40, 42, 48), yf=0.68, wf=0.4, hpx=2)),
        "*": plate_seams(stone, cols=2, rows=2),
    }
    if rune_on_body:
        body_paints = {
            "north": combine(plate_seams(stone, cols=3, rows=3), rune_marks((200, 230, 255), glow_alpha=170, count=3), moss_patches(moss, count=2)),
            "*": combine(plate_seams(stone, cols=2, rows=3), moss_patches(moss, count=1)),
        }
    else:
        body_paints = {"*": combine(plate_seams(stone, cols=2, rows=3), moss_patches(moss, count=1))}
    arm_paints = {"*": combine(plate_seams(stone_dark, cols=1, rows=3), moss_patches(moss, count=1))}
    leg_paints = {"*": plate_seams(stone_dark, cols=1, rows=3)}
    bones, info = humanoid_core(
        tex, hd=hd, bd=bd, ad=ad, ld=ld,
        paints={"head": head_paints, "body": body_paints, "arm": arm_paints, "leg": leg_paints},
    )
    moss_r = cube(tex, (-info["bw"]/2 - 0.3, info["body_y1"] - 1.5, -2), (1.4, 1.4, 4), {"*": noisy(moss, var=14, ao=False)})
    moss_l = cube(tex, (info["bw"]/2 - 1.1, info["body_y1"] - 1.5, -2), (1.4, 1.4, 4), {"*": noisy(moss, var=14, ao=False)})
    bones.append(bone("mossShoulders", "body", (0, 0, 0), cubes=[moss_r, moss_l]))
    # depth pass v0.12: profundidade de construto -- testa saliente (sobrancelha de
    # pedra, camada externa) + placa de queixo abaixo da boca, para o rosto nao ficar
    # so um par de olhos acesos numa caixa lisa.
    brow = cube(tex, (-info["hw"]/2 + 0.3, info["head_y1"] - info["hh"]*0.56, -info["hz"]/2 - 0.15),
                (info["hw"] - 0.6, info["hh"]*0.14, 0.4), {"*": plate_seams(stone_dark, cols=2, rows=1)}, inflate=0.08)
    jaw = cube(tex, (-info["hw"]/2 + 0.5, info["head_y0"], -info["hz"]/2 - 0.1),
               (info["hw"] - 1, info["hh"]*0.2, 0.3), {"*": plate_seams(stone_dark, cols=1, rows=1)}, inflate=0.05)
    bones.append(bone("browRidge", "head", (0, 0, 0), cubes=[brow, jaw]))
    # rebites/juntas nos ombros e cotovelos -- camada externa + detalhe legivel a 10 blocos
    rivet_c = _lighten(stone_dark, 40)
    sh_r = cube(tex, (-info["bw"]/2 - 0.55, info["body_y1"] - 1.6, -0.6), (1.1, 1.1, 1.2), {"*": buckle(rivet_c, _lighten(rivet_c, 30))})
    sh_l = cube(tex, (info["bw"]/2 - 0.55, info["body_y1"] - 1.6, -0.6), (1.1, 1.1, 1.2), {"*": buckle(rivet_c, _lighten(rivet_c, 30))})
    el_r = cube(tex, (-info["bw"]/2 - info["aw"]/2 - 0.5, info["arm_y0"] + info["ah"]*0.55, -0.5), (1, 1, 1), {"*": buckle(rivet_c, _lighten(rivet_c, 30))})
    el_l = cube(tex, (info["bw"]/2 + info["aw"]/2 - 0.5, info["arm_y0"] + info["ah"]*0.55, -0.5), (1, 1, 1), {"*": buckle(rivet_c, _lighten(rivet_c, 30))})
    bones.append(bone("jointRivets", "body", (0, 0, 0), cubes=[sh_r, sh_l]))
    bones.append(bone("elbowRivetR", "rightArm", (0, 0, 0), cubes=[el_r]))
    bones.append(bone("elbowRivetL", "leftArm", (0, 0, 0), cubes=[el_l]))
    return tex, bones, info


def build_forjado_r0():
    """Mercador -- Unidade Brosk, Ferreiro de Cobre: avental, martelo nas costas, nucleo azul pulsante."""
    name = "forjado_r0"
    tex, bones, info = _forjado_core(name)
    stone = (176, 108, 58)
    core_y = info["body_y0"] + 7
    core = cube(tex, (-2, core_y - 2, -info["bz"]/2 - 1.1), (4, 4, 1.1), {"*": crystal_core((110, 195, 255))})
    bones.append(bone("core", "body", (0, core_y, -info["bz"]/2), cubes=[core]))
    apron = cube(tex, (-5, info["body_y0"] + 1, -info["bz"]/2 - 0.3), (10, 7, 0.4), {"*": combine(noisy((96, 68, 42), var=10), stitches(rows=2))})
    bones.append(bone("apron", "body", (0, 0, 0), cubes=[apron]))
    hammer_h = cube(tex, (-1, 0, -1), (2, 10, 2), {"*": noisy((90, 70, 50))})
    hammer_head = cube(tex, (-2.5, 9, -2.5), (5, 4, 5), {"*": combine(noisy(stone, var=10), plate_seams(stone, cols=1, rows=1))})
    bones.append(bone("hammerBack", "body", (0, info["body_y1"] - 2, info["bz"]/2 + 1), cubes=[hammer_h, hammer_head]))
    pad_r = cube(tex, (-info["bw"]/2 - info["aw"] - 0.5, info["body_y1"] - 3, -3), (2, 3, 6), {"*": plate_seams(stone, cols=1, rows=2)})
    pad_l = cube(tex, (info["bw"]/2 - 1.5, info["body_y1"] - 3, -3), (2, 3, 6), {"*": plate_seams(stone, cols=1, rows=2)})
    bones.append(bone("shoulderPads", "body", (0, 0, 0), cubes=[pad_r, pad_l]))
    return tex, bones, info, name


def build_forjado_r1():
    """Mestre -- Vigilia, Arquivista de Runas: corpo todo coberto de runas, tabua flutuante num braco mecanico."""
    name = "forjado_r1"
    tex, bones, info = _forjado_core(name, hd=(8, 8, 8), bd=(10.4, 15.2, 6.4), ad=(4.8, 13.6, 4.8), ld=(4.8, 12, 4.8),
                                      stone=(96, 86, 110), stone_dark=(66, 58, 80), eye_w=0.1, eye_h=0.1)
    glow = (200, 230, 255)
    core_y = info["body_y0"] + 7
    core = cube(tex, (-1.5, core_y - 1.5, -info["bz"]/2 - 1.1), (3, 3, 1.1), {"*": crystal_core(glow)})
    bones.append(bone("core", "body", (0, core_y, -info["bz"]/2), cubes=[core]))
    arm_mech = cube(tex, (-1, info["body_y1"] - 10, info["bz"]/2), (2, 10, 2), {"*": plate_seams((100,90,114), cols=1, rows=2)})
    tablet = cube(tex, (-3, info["body_y1"] - 11, info["bz"]/2 + 1.5), (6, 8, 1), {"*": combine(noisy((54, 48, 64), var=8), rune_marks(glow, glow_alpha=220, count=6))})
    bones.append(bone("runeArm", "body", (0, info["body_y1"], info["bz"]/2), cubes=[arm_mech, tablet]))
    rune_r = cube(tex, (-info["bw"]/2 - info["aw"] - 0.1, info["arm_y0"], -info["az"]/2 - 0.1), (info["aw"]+0.2, info["ah"], info["az"]+0.2),
                  {"*": combine(plate_seams(stone_dark:=(66,58,80), cols=1, rows=3), rune_marks(glow, glow_alpha=200, count=3))})
    bones.append(bone("runeArmR", "rightArm", (0, 0, 0), cubes=[rune_r]))
    return tex, bones, info, name


def build_forjado_r2():
    """Missoes -- Crisol, Arauto da Forja: bracos longos, gancho articulado, nucleo amarelado, placa de tarefas."""
    name = "forjado_r2"
    tex, bones, info = _forjado_core(name, hd=(8, 8, 8), bd=(10.4, 14.4, 6.4), ad=(4.8, 17.6, 4.8), ld=(4.8, 12, 4.8))
    stone = (176, 108, 58)
    core_y = info["body_y0"] + 7
    core = cube(tex, (-2, core_y - 2, -info["bz"]/2 - 1.1), (4, 4, 1.1), {"*": crystal_core((255, 210, 122))})
    bones.append(bone("core", "body", (0, core_y, -info["bz"]/2), cubes=[core]))
    board = cube(tex, (-2.5, info["body_y1"] - 4, -info["bz"]/2 - 0.3), (5, 6, 0.3), {"*": combine(noisy((180, 112, 60), var=8), stripes((120, 70, 38), period=3))})
    bones.append(bone("taskPlate", "body", (0, 0, 0), cubes=[board]))
    hook = cube(tex, (-1.5, info["arm_y0"] - 4, -1.5), (3, 4, 3), {"*": noisy((90, 74, 46), var=8, ao=False)})
    bones.append(bone("hookHand", "rightArm", (0, 0, 0), cubes=[hook]))
    return tex, bones, info, name


def build_forjado_r3():
    """Morador A -- Ressoa, Minerador Ressonante: ferramentas de mineracao soldadas, musgo intenso, cabeca baixa."""
    name = "forjado_r3"
    tex, bones, info = _forjado_core(name, hd=(8.6, 8.6, 8.6), bd=(11.4, 13.4, 6.2), ad=(5.2, 12.4, 5.2), ld=(5.2, 11.4, 5.2),
                                      moss=(60, 100, 52))
    for b in bones:
        if b["name"] == "head":
            b["rotation"] = [18, 0, 0]
    pick_h = cube(tex, (-0.6, 0, -0.6), (1.2, 10, 1.2), {"*": noisy((90, 70, 50), var=8)})
    pick_head = cube(tex, (-4, 9, -1), (8, 1.6, 2), {"*": noisy((150, 150, 155), var=8, ao=False)})
    bones.append(bone("pickaxeBack", "body", (0, info["body_y1"] - 2, info["bz"]/2 + 1), cubes=[pick_h, pick_head]))
    moss_extra = cube(tex, (-info["bw"]/2 - 0.1, info["body_y0"] + 1, -info["bz"]/2 - 0.1), (info["bw"]+0.2, 4, info["bz"]+0.2), {"*": noisy((60,100,52), var=16, ao=False)})
    bones.append(bone("mossExtra", "body", (0, 0, 0), cubes=[moss_extra]))
    return tex, bones, info, name


def build_forjado_r4():
    """Morador B -- Bigorna, Estudante de Sentimentos: cabeca vira constantemente, nucleo de pulso irregular."""
    name = "forjado_r4"
    stone_dark = (134, 92, 50)
    tex, bones, info = _forjado_core(name, hd=(8.2, 8.2, 8.2), bd=(10.6, 13.6, 6.2), ad=(5, 12.6, 5), ld=(5, 11.6, 5),
                                      stone=(192, 134, 78), stone_dark=stone_dark, eye_w=0.16, eye_h=0.16)
    core_y = info["body_y0"] + 7
    core = cube(tex, (-1.8, core_y - 1.8, -info["bz"]/2 - 1.1), (3.6, 3.6, 1.1), {"*": crystal_core((170, 220, 255))})
    bones.append(bone("core", "body", (0, core_y, -info["bz"]/2), cubes=[core]))
    # depth pass v0.12: ainda era o NPC mais chapado da raca (so nucleo+musgo) --
    # placa peitoral fina (camada externa), ombreiras pequenas e cinto com fivela,
    # sem mudar silhueta geral (personagem "curioso/desajeitado", nao um guerreiro).
    chest = cube(tex, (-info["bw"]/2 + 0.6, info["body_y1"] - 5.5, -info["bz"]/2 - 0.15), (info["bw"] - 1.2, 4.6, 0.4),
                 {"*": combine(plate_seams(stone_dark, cols=2, rows=2), rune_marks((190, 225, 255), glow_alpha=140, count=2))}, inflate=0.1)
    bones.append(bone("chestPlate", "body", (0, 0, 0), cubes=[chest]))
    pad_r = cube(tex, (-info["bw"]/2 - info["aw"]*0.6 - 0.3, info["body_y1"] - 2.2, -2.4), (1.6, 2.2, 4.8), {"*": plate_seams(stone_dark, cols=1, rows=2)})
    pad_l = cube(tex, (info["bw"]/2 - 1.3, info["body_y1"] - 2.2, -2.4), (1.6, 2.2, 4.8), {"*": plate_seams(stone_dark, cols=1, rows=2)})
    bones.append(bone("smallPads", "body", (0, 0, 0), cubes=[pad_r, pad_l]))
    belt = cube(tex, (-info["bw"]/2 - 0.1, info["body_y0"] + 1.4, -info["bz"]/2 - 0.1), (info["bw"] + 0.2, 1.6, info["bz"] + 0.2),
                {"*": combine(plate_seams(stone_dark, cols=2, rows=1), buckle((205, 170, 90), (235, 205, 130)))})
    bones.append(bone("beltPlate", "body", (0, 0, 0), cubes=[belt]))
    return tex, bones, info, name


def build_forjado_r5():
    """Guarda -- Orvan, Sentinela de Pedra: braco-escudo maciço, nucleo escondido atras de grade, placas grossas."""
    name = "forjado_r5"
    tex, bones, info = _forjado_core(name, hd=(9.6, 9.6, 9.6), bd=(14.4, 17.6, 8), ad=(6.4, 16, 6.4), ld=(6.4, 13.6, 6.4),
                                      stone=(150, 92, 52), stone_dark=(100, 60, 36), eye_w=0.2, eye_h=0.1)
    glow = (110, 225, 255)
    core_y = info["body_y0"] + 8
    grid = cube(tex, (-3, core_y - 3, -info["bz"]/2 - 1.2), (6, 6, 0.5), {"*": combine(noisy((88, 56, 34), var=8), plate_seams((88,56,34), cols=3, rows=3))})
    core = cube(tex, (-2, core_y - 2, -info["bz"]/2 - 0.8), (4, 4, 0.6), {"*": crystal_core(glow, glow_alpha=110)})
    bones.append(bone("coreGrid", "body", (0, 0, 0), cubes=[core, grid]))
    shield = cube(tex, (info["bw"]/2, info["arm_y0"] - 1, -info["az"]*1.4/2), (info["aw"]*2.4, info["ah"]+1, info["az"]*1.4),
                  {"*": combine(noisy(stone_dark:=(100, 60, 36), var=10), plate_seams(stone_dark, cols=2, rows=4), moss_patches((78,150,118), count=3))})
    bones.append(bone("shieldArm", "leftArm", (0, 0, 0), cubes=[shield]))
    pad_r = cube(tex, (-info["bw"]/2 - info["aw"] - 0.5, info["body_y1"] - 3, -3.5), (2.2, 3.4, 7), {"*": plate_seams((150,92,52), cols=1, rows=2)})
    bones.append(bone("shoulderPadR", "body", (0, 0, 0), cubes=[pad_r]))
    return tex, bones, info, name


FORJADO_BUILDERS = [build_forjado_r0, build_forjado_r1, build_forjado_r2, build_forjado_r3, build_forjado_r4, build_forjado_r5]

BUILDERS = HERDEIRO_BUILDERS + SHADAR_BUILDERS + MUDAPELE_BUILDERS + FEERICO_BUILDERS + \
           VENTANO_BUILDERS + FORJADO_BUILDERS

RACE_NAMES = ["herdeiro", "shadar", "mudapele", "feerico", "ventano", "forjado"]
ROLE_COUNT = 6
ROLE_NAMES = ["mercador", "mestre", "missoes", "morador_a", "morador_b", "guarda"]

# nome do asset (geo/textura) usado para cada (raca, papel). Racas sem arte nova
# por papel reaproveitam o mesmo arquivo em todas as 6 entradas (fallback seguro
# para NPCs salvos antigos sem mark_variant == papel 0, ja que o mesmo arquivo
# cobre a entrada 0).
ASSET_BY_ROLE = {
    "herdeiro": [f"herdeiro_r{i}" for i in range(6)],
    "shadar": [f"shadar_r{i}" for i in range(6)],
    "mudapele": [f"mudapele_r{i}" for i in range(6)],
    "feerico": [f"feerico_r{i}" for i in range(6)],
    "ventano": [f"ventano_r{i}" for i in range(6)],
    "forjado": [f"forjado_r{i}" for i in range(6)],
}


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
        "animation.fendas.npc.idle_sway": {
            "loop": True,
            "bones": {
                "root": {"rotation": [0, "math.sin(query.life_time*42)*2.5", 0]},
                "body": {"position": ["math.sin(query.life_time*38)*0.4", 0, 0]},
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
                "wingE": {"rotation": [0, "math.sin(query.life_time*900)*20", 0]},
                "wingD": {"rotation": [0, "-math.sin(query.life_time*900)*20", 0]},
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


ANIM_KEYS = ["idle", "idle_sway", "walk", "look", "talk", "wing_flutter", "tail_sway", "mantle_flutter",
             "cloak_sway", "lantern_swing", "core_pulse"]


# ----------------------------------------------------------------------------
# client entity
# ----------------------------------------------------------------------------

def write_client_entity():
    path = os.path.join(RP, "entity", "npc.entity.json")
    all_assets = sorted({a for lst in ASSET_BY_ROLE.values() for a in lst})
    geometry = {a: f"geometry.fendas.npc_{a}" for a in all_assets}
    textures = {a: f"textures/entity/npc/{a}" for a in all_assets}
    for a in all_assets:
        textures[f"{a}_glow"] = f"textures/entity/npc/{a}_glow"
    animations = {k: f"animation.fendas.npc.{k}" for k in ANIM_KEYS}
    data = {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "fendas:npc",
                "materials": {"default": "entity_alphatest", "glow": "entity_emissive_alpha"},
                "textures": textures,
                "geometry": geometry,
                "animations": animations,
                "scripts": {"animate": ANIM_KEYS},
                "render_controllers": ["controller.render.npc_base", "controller.render.npc_glow"],
                "spawn_egg": {"base_color": "#8a7a62", "overlay_color": "#3f6b8a"},
            }
        },
    }
    jwrite(path, data)
    return path


def write_render_controller():
    path = os.path.join(RP, "render_controllers", "npc.rc.json")
    # arrays indexados por query.variant*6 + query.mark_variant (raca*6 + papel)
    # v0.12: dois render passes, igual ao padrao de art_mobs.py/art_enemies.py --
    # npc_base desenha a textura normal (opaca, entity_alphatest) e npc_glow
    # desenha, por cima, a MESMA geometria com a folha de glow (so os pixels de
    # brilho tem alpha != 0 ali) usando material entity_emissive_alpha, que
    # ignora luz do mundo nesses pixels (brilho real, nao transparencia).
    geo_array = []
    tex_array = []
    glow_tex_array = []
    for race in RACE_NAMES:
        for asset in ASSET_BY_ROLE[race]:
            geo_array.append(f"Geometry.{asset}")
            tex_array.append(f"Texture.{asset}")
            glow_tex_array.append(f"Texture.{asset}_glow")
    data = {
        "format_version": "1.10.0",
        "render_controllers": {
            "controller.render.npc_base": {
                "arrays": {
                    "geometries": {"array.geo": geo_array},
                    "textures": {"array.tex": tex_array},
                },
                "geometry": "array.geo[query.variant*6 + query.mark_variant]",
                "textures": ["array.tex[query.variant*6 + query.mark_variant]"],
                "materials": [{"*": "Material.default"}],
            },
            "controller.render.npc_glow": {
                "arrays": {
                    "geometries": {"array.geo": geo_array},
                    "textures": {"array.glowtex": glow_tex_array},
                },
                "geometry": "array.geo[query.variant*6 + query.mark_variant]",
                "textures": ["array.glowtex[query.variant*6 + query.mark_variant]"],
                "materials": [{"*": "Material.glow"}],
            },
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
        if i == 3:  # feerico menor (0.62-0.7 da altura herdeiro)
            grp["minecraft:scale"] = {"value": 0.66}
        component_groups[f"fendas:raca_{i}"] = grp
        remove = [f"fendas:raca_{j}" for j in range(6) if j != i]
        events[f"fendas:set_raca_{i}"] = {
            "add": {"component_groups": [f"fendas:raca_{i}"]},
            "remove": {"component_groups": remove},
        }

    # papel/role por raca (minecraft:mark_variant) -- 0 mercador, 1 mestre, 2 missoes,
    # 3 morador A, 4 morador B, 5 guarda. NPCs salvos sem papel definido ficam em
    # mark_variant == 0 (default do componente), que e o visual do Mercador/papel 0 --
    # compatibilidade com saves antigos preservada.
    for i in range(6):
        component_groups[f"fendas:papel_{i}"] = {"minecraft:mark_variant": {"value": i}}
        remove = [f"fendas:papel_{j}" for j in range(6) if j != i]
        events[f"fendas:set_papel_{i}"] = {
            "add": {"component_groups": [f"fendas:papel_{i}"]},
            "remove": {"component_groups": remove},
        }

    # v0.10.3: NPC de posto (Mercador, Oraculo): nao anda, so olha para os jogadores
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
                "minecraft:mark_variant": {"value": 0},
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
    bb_owned = []
    for build in BUILDERS:
        tex, bones, info, name = build()
        if bb_npc_owns(name):
            bb_owned.append(name)
            report.append((name, count_cubes(bones), None, None, None))
            continue
        tw, th = tex.save(os.path.join(RP, "textures", "entity", "npc", f"{name}.png"))
        # v0.12: folha emissiva real (2a textura, mesmo layout de UV) + MER/texture_set
        # para Vibrant Visuals/RTX, igual ao padrao de art_mobs.py/art_enemies.py.
        glow_path = os.path.join(RP, "textures", "entity", "npc", f"{name}_glow.png")
        tex.save_glow(glow_path)
        glow_img = Image.open(glow_path).convert("RGBA")
        mer_img = Image.new("RGB", (tw, th), (0, 0, 170))
        glow_px = glow_img.load()
        mer_px = mer_img.load()
        for yy in range(th):
            for xx in range(tw):
                _, _, _, a = glow_px[xx, yy]
                mer_px[xx, yy] = (0, a, 170)
        wpng_path = os.path.join(RP, "textures", "entity", "npc", f"{name}_mer.png")
        os.makedirs(os.path.dirname(wpng_path), exist_ok=True)
        mer_img.save(wpng_path)
        jwrite(os.path.join(RP, "textures", "entity", "npc", f"{name}.texture_set.json"), {
            "format_version": "1.16.100",
            "minecraft:texture_set": {"color": name, "metalness_emissive_roughness": f"{name}_mer"},
        })
        write_geometry(name, bones, tw, th)
        extra_bones = [b["name"] for b in bones if b["name"] not in
                       ("root", "body", "head", "rightArm", "leftArm", "rightLeg", "leftLeg")]
        report.append((name, count_cubes(bones), (tw, th), extra_bones, tex.has_glow()))

    write_animations()
    write_client_entity()
    write_render_controller()
    write_behavior()

    for name, *_ in report:
        if name in bb_owned:
            continue
        try:
            render_preview(name)
        except Exception as e:
            print(f"[WARN] preview falhou para {name}: {e}")

    print("=== resumo ===")
    for name, cubes, size, extra, has_glow in report:
        if name in bb_owned:
            print(f"{name}: {cubes} cubos (fonte: Blockbench, bb_import.py escreve geo/textura)")
            continue
        print(f"{name}: {cubes} cubos, textura {size[0]}x{size[1]}, bones extras: {extra}, glow: {has_glow}")


if __name__ == "__main__":
    main()
