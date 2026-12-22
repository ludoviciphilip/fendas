"""Kit de construções do Fendas: desenha em Python, valida contra a lista oficial de blocos, exporta
.mcstructure (NBT little-endian) e renderiza uma prévia com as texturas vanilla.

Convenções: x = largura, y = altura, z = profundidade. A PORTA fica na aresta z = 0 (norte).
y = 0 é a camada que SUBSTITUI o chão (piso); as paredes começam em y = 1.
Posição não definida = não mexe no mundo (structure void). Use "air" para abrir espaço de propósito.
Referências (fora do git): ref/bedrock-samples (blocks.json, texturas, mojang-blocks.json).
"""
import json, math, struct
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
BS = ROOT / "ref/bedrock-samples"
_mod = json.loads((BS / "metadata/vanilladata_modules/mojang-blocks.json").read_text())
PROPS = {p["name"]: [v["value"] for v in p["values"]] for p in _mod["block_properties"]}
BLOCKS = {i["name"]: [p["name"] for p in i["properties"]] for i in _mod["data_items"]}
VERSION = (1 << 24) | (26 << 16) | (70 << 8) | 3
# lado ALTO da escada -> weirdo_direction
STAIR = {"e": 0, "w": 1, "s": 2, "n": 3}


class Build:
    def __init__(self, name, w, h, d):
        self.name, self.size, self.b = name, (w, h, d), {}

    def set(self, x, y, z, block, **st):
        """set(1,0,2,"oak_log",pillar_axis="x"). Estados com ':' via dict: set(..., **{"minecraft:vertical_half":"top"})"""
        x, y, z = int(x), int(y), int(z)
        w, h, d = self.size
        if not (0 <= x < w and 0 <= y < h and 0 <= z < d):
            raise ValueError(f"{self.name}: ({x},{y},{z}) fora de {self.size}")
        n = "minecraft:" + block.replace("minecraft:", "")
        if n not in BLOCKS:
            raise ValueError(f"bloco inexistente: {n}")
        for k, v in st.items():
            if k not in BLOCKS[n]:
                raise ValueError(f"{n} não tem o estado {k}; tem {BLOCKS[n]}")
            if v not in PROPS[k]:
                raise ValueError(f"{k}={v} inválido; opções {PROPS[k]}")
        self.b[x, y, z] = (n, tuple(sorted(st.items())))

    def get(self, x, y, z):
        return self.b.get((x, y, z), (None,))[0]

    def fill(self, x0, y0, z0, x1, y1, z1, block, **st):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for y in range(min(y0, y1), max(y0, y1) + 1):
                for z in range(min(z0, z1), max(z0, z1) + 1):
                    self.set(x, y, z, block, **st)

    def mix(self, x0, y0, z0, x1, y1, z1, blocks, rng):
        """preenche sorteando de {bloco: peso}, para paredes sem cara de cor chapada"""
        ks, ws = list(blocks), list(blocks.values())
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for y in range(min(y0, y1), max(y0, y1) + 1):
                for z in range(min(z0, z1), max(z0, z1) + 1):
                    self.set(x, y, z, rng.choices(ks, ws)[0])

    def stair(self, x, y, z, block, high, top=False):
        """high = lado alto (n/s/e/w); top=True deixa de cabeça para baixo"""
        self.set(x, y, z, block, weirdo_direction=STAIR[high], upside_down_bit=top)

    def slab(self, x, y, z, block, top=False):
        self.set(x, y, z, block, **{"minecraft:vertical_half": "top" if top else "bottom"})

    # ---------------- exportação ----------------
    def save(self, path):
        w, h, d = self.size
        pal, idx = {}, []
        for x in range(w):
            for y in range(h):
                for z in range(d):
                    c = self.b.get((x, y, z))
                    idx.append(-1 if c is None else pal.setdefault(c, len(pal)))
        s = lambda t: struct.pack("<H", len(t.encode())) + t.encode()
        tag = lambda t, n, p: bytes([t]) + s(n) + p
        ints = lambda a: bytes([3]) + struct.pack("<i", len(a)) + struct.pack(f"<{len(a)}i", *a)
        def states(st):
            out = b""
            for k, v in st:
                out += tag(1, k, bytes([v])) if isinstance(v, bool) else tag(3, k, struct.pack("<i", v)) if isinstance(v, int) else tag(8, k, s(v))
            return out + b"\0"
        plist = b"".join(tag(8, "name", s(n)) + tag(10, "states", states(st)) + tag(3, "version", struct.pack("<i", VERSION)) + b"\0" for n, st in pal)
        default = tag(9, "block_palette", bytes([10]) + struct.pack("<i", len(pal)) + plist) + tag(10, "block_position_data", b"\0") + b"\0"
        layers = bytes([9]) + struct.pack("<i", 2) + ints(idx) + ints([-1] * len(idx))
        body = tag(9, "block_indices", layers) + tag(9, "entities", bytes([10]) + struct.pack("<i", 0)) + tag(10, "palette", tag(10, "default", default) + b"\0") + b"\0"
        root = tag(3, "format_version", struct.pack("<i", 1)) + tag(9, "size", ints([w, h, d])) + tag(10, "structure", body) + tag(9, "structure_world_origin", ints([0, 0, 0])) + b"\0"
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_bytes(tag(10, "", root))


# ======================= prévia =======================
_bj = json.loads((BS / "resource_pack/blocks.json").read_text())
_tt = json.loads("\n".join(l for l in (BS / "resource_pack/textures/terrain_texture.json").read_text().splitlines() if not l.strip().startswith("//")))["texture_data"]
_cache = {}
TINT = {"leaves": (92, 140, 60), "vine": (80, 130, 50), "short_grass": (110, 160, 70), "tall_grass": (110, 160, 70), "fern": (90, 140, 60), "waterlily": (50, 120, 50)}
NOTINT = ("azalea", "cherry", "pale_oak")
EMISSIVE = ("lantern", "glow", "shroomlight", "campfire", "torch", "bulb", "froglight", "end_rod", "amethyst_cluster", "beacon", "magma", "fire", "sea_pickle")


def _load(path):
    for ext in (".png", ".tga"):
        f = BS / "resource_pack" / (path + ext)
        if f.exists():
            return np.asarray(Image.open(f).convert("RGBA"))
    return None


def tex(block, face):
    if (block, face) in _cache:
        return _cache[block, face]
    n, _, bits = block.replace("minecraft:", "").partition("#")
    e = _bj.get(n) or _bj.get({"grass_block": "grass"}.get(n, "")) or {}
    t = e.get("carried_textures") if "leaves" in n and "carried_textures" in e else e.get("textures")
    if isinstance(t, dict):
        t = t.get(face) or t.get("side" if face not in ("up", "down") else face) or next(iter(t.values()))
    im = None
    if t:
        q = _tt.get(t, {}).get("textures")
        if isinstance(q, list): q = q[int(bits if bits.isdigit() else 0) % len(q)]
        if isinstance(q, dict): q = (q.get("variations") or [q])[0].get("path") if "variations" in q else q.get("path")
        if q: im = _load(q)
    if n == "iron_chain": im = _load("textures/blocks/chain1")
    if n.endswith("copper_chain"): im = _load("textures/blocks/" + n.replace("waxed_", "") + "1")
    if n.endswith("copper_bulb") and bits == "lit": im = _load("textures/blocks/" + n.replace("waxed_", "") + "_lit")
    if n == "campfire_fire": im = _load("textures/blocks/campfire")
    if im is None: im = _load("textures/blocks/" + n)
    if im is None:
        print("prévia sem textura:", n, face)
        im = np.full((16, 16, 4), (255, 0, 255, 255), np.uint8)
    if n == "grass_block" and face == "up": im = np.dstack([im[..., :3].mean(2, keepdims=True) / 170.0 * np.array([98, 138, 62]), np.full(im.shape[:2], 255)]) if np.ptp(im[..., :3], axis=2).mean() < 12 else im
    im = im[: im.shape[1]].astype(np.float32).copy()  # 1º quadro de texturas animadas
    # blocos finos usam só um pedaço do atlas: estica esse pedaço, senão a caixa amostra pixels vazios
    recorte = (0, 0, 3, 16) if n in ("iron_chain", "end_rod") or n.endswith("copper_chain") else (0, 2, 6, 9) if n.endswith("lantern") and n not in ("sea_lantern", "jack_o_lantern") else None
    if recorte:
        a, c, d, e = recorte
        parte = im[c:e, a:d]
        im = parte[np.arange(16) * parte.shape[0] // 16][:, np.arange(16) * parte.shape[1] // 16]
    for k, c in TINT.items():
        if k in n and not any(a in n for a in NOTINT) and np.ptp(im[..., :3], axis=2).mean() < 12:
            im[..., :3] *= np.array(c) / 170.0
    if n == "water": im[..., :3] *= np.array([.28, .52, .72]); im[..., 3] = 255
    _cache[block, face] = im.clip(0, 255)
    return _cache[block, face]


FULL = [(0, 0, 0, 1, 1, 1)]


def shape(b, pos):
    """caixas (x0,y0,z0,x1,y1,z1) do bloco; aproximação suficiente para julgar a forma"""
    n, st = b.b[pos]; n = n[10:]; st = dict(st); x, y, z = pos
    if n.endswith("_stairs"):
        up = st.get("upside_down_bit", False)
        lo, hi = ((.5, 1), (0, .5)) if up else ((0, .5), (.5, 1))
        q = {0: (.5, 0, 1, 1), 1: (0, 0, .5, 1), 2: (0, .5, 1, 1), 3: (0, 0, 1, .5)}[st.get("weirdo_direction", 0)]
        return [(0, lo[0], 0, 1, lo[1], 1), (q[0], hi[0], q[1], q[2], hi[1], q[3])]
    if n.endswith("_slab") and "double" not in n:
        t = st.get("minecraft:vertical_half") == "top"
        return [(0, .5 if t else 0, 0, 1, 1 if t else .5, 1)]
    if "trapdoor" in n:
        if st.get("open_bit"):
            return [{0: (0, 0, 0, .19, 1, 1), 1: (.81, 0, 0, 1, 1, 1), 2: (0, 0, 0, 1, 1, .19), 3: (0, 0, .81, 1, 1, 1)}[st.get("direction", 0)]]
        return [(0, .81, 0, 1, 1, 1)] if st.get("upside_down_bit") else [(0, 0, 0, 1, .19, 1)]
    if n == "rail": return [(0, 0, 0, 1, .07, 1)]
    if n == "anvil":
        box = [(.12, 0, .12, .88, .25, .88), (.3, .25, .25, .7, .65, .75), (0, .65, .18, 1, 1, .82)]
        return box if st.get("minecraft:cardinal_direction") in ("east", "west") else [(c, b_, a, f, e, d) for a, b_, c, d, e, f in box]
    if ("fence" in n and "gate" not in n) or n.endswith("_wall") or "pane" in n or n.endswith("_bars"):
        r = .25 if n.endswith("_wall") else .06 if "pane" in n or n.endswith("_bars") else .125
        out = [(.5 - r, 0, .5 - r, .5 + r, 1, .5 + r)]
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            m = b.get(x + dx, y, z + dz)
            if m and m != "minecraft:air" and not any(k in m for k in ("carpet", "lantern", "campfire", "slab", "stairs", "vine")):
                q = r * .7
                out.append((.5 if dx > 0 else 0, .2, .5 - q, 1 if dx > 0 else .5, .9, .5 + q) if dx else (.5 - q, .2, .5 if dz > 0 else 0, .5 + q, .9, 1 if dz > 0 else .5))
        return out
    if n.endswith("chain") or n == "end_rod" or n.endswith("lightning_rod"):
        a = st.get("pillar_axis") or {2: "z", 3: "z", 4: "x", 5: "x"}.get(st.get("facing_direction"), "y"); l, h = .42, .58
        return [{"y": (l, 0, l, h, 1, h), "x": (0, l, l, 1, h, h), "z": (l, l, 0, h, h, 1)}[a]]
    if "lantern" in n and n not in ("sea_lantern", "jack_o_lantern"): return [(.31, .1 if st.get("hanging") else 0, .31, .69, .6, .69)]
    if "campfire" in n:  # duas toras embaixo, duas cruzadas em cima; o fogo sai em quads()
        return [(.06, 0, .06, .31, .25, .94), (.69, 0, .06, .94, .25, .94), (.06, .19, .06, .94, .44, .31), (.06, .19, .69, .94, .44, .94)]
    if n.endswith("candle"):
        return [(x0, 0, z0, x0 + .14, .4, z0 + .14) for x0, z0 in ((.42, .42), (.2, .6), (.65, .25), (.65, .65))[: st.get("candles", 0) + 1]]
    if n in ("cauldron", "composter"):
        return [(0, 0, 0, 1, .25, 1), (0, .25, 0, .15, 1, 1), (.85, .25, 0, 1, 1, 1), (.15, .25, 0, .85, 1, .15), (.15, .25, .85, .85, 1, 1)]
    if n == "chest": return [(.06, 0, .06, .94, .87, .94)]
    if n == "water": return [(0, 0, 0, 1, .88, 1)]
    if "carpet" in n or n in ("snow_layer", "waterlily", "leaf_litter", "pink_petals"): return [(0, 0, 0, 1, .07, 1)]
    if n in ("dirt_path", "farmland"): return [(0, 0, 0, 1, .94, 1)]
    if n.endswith("_door"): return [(0, 0, 0, 1, 1, .19)]
    if n.endswith("button"): return [(.35, .4, .9, .65, .6, 1)]
    return FULL


CROSS = ("short_grass", "tall_grass", "fern", "sapling", "flower", "tulip", "dandelion", "poppy", "roots", "cluster", "amethyst_bud", "torch", "web", "bush", "bluet", "daisy", "orchid", "allium", "cornflower", "sprouts", "hanging_moss", "spore_blossom", "lily_of", "dripleaf", "sea_pickle", "berries")
VINEISH = ("vine", "glow_lichen", "ladder", "sign", "banner", "resin_clump")


def quads(b):
    solid = {p for p, (n, _) in b.b.items() if n != "minecraft:air" and shape(b, p) is FULL and not any(k in n for k in CROSS + VINEISH + ("glass", "leaves", "grate"))}
    for p, (n, st) in b.b.items():
        if n == "minecraft:air": continue
        x, y, z = p; s = n[10:]
        if s == "glow_lichen":
            m = dict(st).get("multi_face_direction_bits", 0)
            for bit, o, u, vv in ((1, (0, .03, 0), (1, 0, 0), (0, 0, 1)), (2, (0, .97, 0), (1, 0, 0), (0, 0, 1)),
                                  (4, (0, 1, .97), (1, 0, 0), (0, -1, 0)), (8, (.03, 1, 0), (0, 0, 1), (0, -1, 0)),
                                  (16, (0, 1, .03), (1, 0, 0), (0, -1, 0)), (32, (.97, 1, 0), (0, 0, 1), (0, -1, 0))):
                if m & bit:
                    yield n, "side", tuple(a + c for a, c in zip(p, o)), u, vv, 1, (0, 0, 1, 1)
            continue
        if s in ("brown_mushroom", "red_mushroom") or any(k in s for k in CROSS) and not s.endswith("_block") and s not in ("mangrove_roots", "muddy_mangrove_roots"):
            for a, c in (((0, 0), (1, 1)), ((0, 1), (1, 0))):
                yield n, "side", (x + a[0], y + 1, z + a[1]), (c[0] - a[0], 0, c[1] - a[1]), (0, -1, 0), 1, (0, 0, 1, 1)
            continue
        if any(k in s for k in VINEISH):
            yield n, "side", (x, y + 1, z + .95), (1, 0, 0), (0, -1, 0), .9, (0, 0, 1, 1)
            yield n, "side", (x + .95, y + 1, z), (0, 0, 1), (0, -1, 0), .8, (0, 0, 1, 1)
            continue
        if s == "campfire" and not dict(st).get("extinguished"):
            for a, c in (((.1, .1), (.9, .9)), ((.1, .9), (.9, .1))):
                yield "minecraft:campfire_fire", "side", (x + a[0], y + 1.15, z + a[1]), (c[0] - a[0], 0, c[1] - a[1]), (0, -.95, 0), 1.15, (0, 0, 1, 1)
        ax = dict(st).get("pillar_axis", "y")
        for x0, y0, z0, x1, y1, z1 in shape(b, p):
            F = [("up", (x0, y1, z0), (x1 - x0, 0, 0), (0, 0, z1 - z0), 1.0, (0, 1, 0), (x0, z0, x1, z1)),
                 ("down", (x0, y0, z0), (x1 - x0, 0, 0), (0, 0, z1 - z0), .45, (0, -1, 0), (x0, z0, x1, z1)),
                 ("north", (x1, y1, z0), (x0 - x1, 0, 0), (0, y0 - y1, 0), .82, (0, 0, -1), (1 - x1, 1 - y1, 1 - x0, 1 - y0)),
                 ("south", (x0, y1, z1), (x1 - x0, 0, 0), (0, y0 - y1, 0), .82, (0, 0, 1), (x0, 1 - y1, x1, 1 - y0)),
                 ("west", (x0, y1, z0), (0, 0, z1 - z0), (0, y0 - y1, 0), .65, (-1, 0, 0), (z0, 1 - y1, z1, 1 - y0)),
                 ("east", (x1, y1, z1), (0, 0, z0 - z1), (0, y0 - y1, 0), .65, (1, 0, 0), (1 - z1, 1 - y1, 1 - z0, 1 - y0))]
            for f, o, u, v, sh, nrm, uv in F:
                edge = {"up": y1 == 1, "down": y0 == 0, "north": z0 == 0, "south": z1 == 1, "west": x0 == 0, "east": x1 == 1}[f]
                if edge and (x + nrm[0], y + nrm[1], z + nrm[2]) in solid: continue
                if s in ("lantern", "soul_lantern"): uv = (0, .125, .375, .56)  # o miolo da textura é transparente
                tf = f
                if s == "rail" and f == "up" and dict(st).get("rail_direction") == 1: tf = "up*"
                if n.endswith("chain") or n == "minecraft:end_rod":  # desenho ocupa só a faixa esquerda da textura
                    uv = (0, 0, 3 / 16, 1)
                if ax == "x": tf = {"west": "up", "east": "up", "up": "side", "down": "side"}.get(f, "side*")
                elif ax == "z": tf = {"north": "up", "south": "up", "up": "side*", "down": "side*"}.get(f, "side*" if f in ("up", "down") else "side")
                bits = dict(st).get("huge_mushroom_bits")
                if s.endswith("copper_bulb") and dict(st).get("lit"): bits = "lit"
                yield n if bits is None else f"{n}#{bits}", tf, tuple(a + c for a, c in zip(p, o)), u, v, sh, uv


def render(b, yaw=35, pitch=28, scale=22, ground=True, cut=None, bg=(120, 134, 150)):
    """ortográfico com z-buffer. yaw=0 olha a fachada (z=0) de frente; cut=y esconde tudo acima (ver interior)"""
    w, h, d = b.size
    v = Build(b.name, w + 8, h, d + 8)
    if ground:
        for x in range(w + 8):
            for z in range(d + 8): v.b[x, 0, z] = ("minecraft:grass_block", ())
    for (x, y, z), c in b.b.items():
        if cut is None or y <= cut: v.b[x + 4, y, z + 4] = c
    a, t = math.radians(yaw), math.radians(pitch)
    # f aponta para a câmera; yaw = 0 fica do lado z negativo (fachada)
    f = np.array([math.sin(a) * math.cos(t), math.sin(t), -math.cos(a) * math.cos(t)])
    right = np.array([f[2], 0, -f[0]]) / math.hypot(f[0], f[2])
    R = np.array([right, np.cross(f, right), f])
    W, H, D = v.size
    cs = np.array([[x, y, z] for x in (0, W) for y in (0, H) for z in (0, D)]) @ R.T
    mn, mx = cs.min(0), cs.max(0)
    iw, ih = int((mx[0] - mn[0]) * scale) + 4, int((mx[1] - mn[1]) * scale) + 4
    img = np.tile(np.array(bg, np.float32), (ih, iw, 1)); zb = np.full((ih, iw), -1e9)
    for n, face, o, u, vv, sh, uv in quads(v):
        rot = face.endswith("*"); T = tex(n, face.rstrip("*"))
        O, U, V = (R @ np.array(q, float) for q in (o, u, vv))
        px, py = (O[0] - mn[0]) * scale + 2, (mx[1] - O[1]) * scale + 2
        ux, uy, vx, vy = U[0] * scale, -U[1] * scale, V[0] * scale, -V[1] * scale
        det = ux * vy - uy * vx
        if abs(det) < 1e-6: continue
        X = [px, px + ux, px + vx, px + ux + vx]; Y = [py, py + uy, py + vy, py + uy + vy]
        x0, x1, y0, y1 = max(0, int(min(X))), min(iw, int(max(X)) + 2), max(0, int(min(Y))), min(ih, int(max(Y)) + 2)
        if x0 >= x1 or y0 >= y1: continue
        gx, gy = np.meshgrid(np.arange(x0, x1) + .5 - px, np.arange(y0, y1) + .5 - py)
        s = (gx * vy - gy * vx) / det; r = (gy * ux - gx * uy) / det
        z = O[2] + s * U[2] + r * V[2]
        m = (s >= -1e-6) & (s <= 1 + 1e-6) & (r >= -1e-6) & (r <= 1 + 1e-6) & (z > zb[y0:y1, x0:x1] + 1e-6)
        if not m.any(): continue
        th, tw = T.shape[:2]
        a1, a2 = uv[0] + s * (uv[2] - uv[0]), uv[1] + r * (uv[3] - uv[1])
        if rot: a1, a2 = a2, a1
        c = T[(a2 * th).astype(int).clip(0, th - 1), (a1 * tw).astype(int).clip(0, tw - 1)]
        m &= c[..., 3] > 100
        k = 1.12 if any(e in n for e in EMISSIVE) and (n != "minecraft:campfire" or face == "up") else sh
        img[y0:y1, x0:x1][m] = (c[..., :3] * k)[m]; zb[y0:y1, x0:x1][m] = z[m]
    return Image.fromarray(img.clip(0, 255).astype(np.uint8))


def sheet(b, path, scale=22, concept=None, cut=None):
    """folha de revisão: 3/4 da frente, 3/4 de trás, fachada e interior (cortado em `cut`)"""
    ims = [render(b, 35, 28, scale), render(b, 215, 28, scale), render(b, 0, 8, scale), render(b, 35, 55, scale, cut=b.size[1] // 2 if cut is None else cut)]
    if concept: ims.insert(0, Image.open(concept).convert("RGB"))
    H = max(i.height for i in ims[-4:])
    ims = [i if i.height <= H and k + 4 >= len(ims) else i.resize((int(i.width * H / i.height), H)) for k, i in enumerate(ims)]
    s = Image.new("RGB", (sum(i.width for i in ims) + 8 * (len(ims) - 1), H), (30, 32, 36)); x = 0
    for i in ims: s.paste(i, (x, 0)); x += i.width + 8
    Path(path).parent.mkdir(parents=True, exist_ok=True); s.save(path)


# ======================= rotação (prévia da vila montada) =======================
GIRO_LADO = ["north", "east", "south", "west"]


def girar_estado(k, v, n):
    lado = lambda nome: GIRO_LADO[(GIRO_LADO.index(nome) + n) % 4]
    if k == "weirdo_direction":
        nome = {0: "east", 1: "west", 2: "south", 3: "north"}[v]
        return k, {"east": 0, "west": 1, "south": 2, "north": 3}[lado(nome)]
    if k == "huge_mushroom_bits":
        for _ in range(n):  # posição na grade 3x3 da capa (1=NO .. 9=SE)
            v = {1: 3, 3: 9, 9: 7, 7: 1, 2: 6, 6: 8, 8: 4, 4: 2}.get(v, v)
        return k, v
    if k == "multi_face_direction_bits":
        lados = {4: "south", 8: "west", 16: "north", 32: "east"}
        inv = {a: c for c, a in lados.items()}
        return k, (v & 3) + sum(inv[lado(lados[i])] for i in lados if v & i)
    if k == "rail_direction" and v < 2:
        return k, (v + n) % 2
    if k == "direction":  # alçapões: mesma ordem das escadas
        lados = ["east", "south", "west", "north"]
        nome = {0: "east", 1: "west", 2: "south", 3: "north"}[v]
        return k, {"east": 0, "west": 1, "south": 2, "north": 3}[lados[(lados.index(nome) + n) % 4]]
    if k == "pillar_axis" and n % 2:
        return k, {"x": "z", "z": "x"}.get(v, v)
    if k == "minecraft:cardinal_direction" or (k == "minecraft:block_face" and v in GIRO_LADO):
        return k, lado(v)
    if k == "facing_direction" and v > 1:
        return k, {"north": 2, "south": 3, "west": 4, "east": 5}[lado({2: "north", 3: "south", 4: "west", 5: "east"}[v])]
    if k == "vine_direction_bits":
        bits = {1: "south", 2: "west", 4: "north", 8: "east"}
        inv = {a: c for c, a in bits.items()}
        return k, sum(inv[lado(bits[i])] for i in bits if v & i)
    if k.startswith(("minecraft:connection_", "wall_connection_type_")):
        pre, nome = k.rsplit("_", 1)
        return pre + "_" + lado(nome), v
    return k, v


def girar(b, facing):
    """devolve (largura, profundidade, blocos) com a porta voltada para `facing`"""
    w, _, d = b.size
    n = {0: 0, 3: 1, 2: 2, 1: 3}[facing]  # quartos de volta no sentido horário
    pos = [lambda x, z: (x, z), lambda x, z: (d - 1 - z, x), lambda x, z: (w - 1 - x, d - 1 - z), lambda x, z: (z, w - 1 - x)][n]
    out = {}
    for (x, y, z), (nome, st) in b.b.items():
        X, Z = pos(x, z)
        if "trapdoor" in nome:  # "direction" do alçapão gira como o das escadas
            st = [(("direction", girar_estado("weirdo_direction", v, n)[1]) if k == "direction" else (k, v)) for k, v in st]
        out[X, y, Z] = (nome, tuple(sorted(girar_estado(k, v, n) for k, v in st)))
    return (d, w, out) if n % 2 else (w, d, out)
