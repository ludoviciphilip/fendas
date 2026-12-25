#!/usr/bin/env python3
"""Gera os blocos celestes do Arquipélago (BP/blocks, RP/textures/blocks, RP/models/blocks,
RP/blocks.json, RP/textures/terrain_texture.json, texture_set.json p/ Vibrant Visuals/RTX,
receitas e lang). Rodar DEPOIS de gen_assets.py (ele reescreve RP/texts/*.lang a cada build):
    /usr/bin/python3 addon/scripts/gen_blocks.py
Idempotente, seed fixa. Paleta: azuis de tempestade, branco-céu, pedra pálida, cobre oxidado,
runas cianas brilhantes, dourado suave.
"""
import json, random
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
BP, RP = ROOT / "BP", ROOT / "RP"


def w(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def wpng(path: Path, img: Image.Image):
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)


def clamp(v):
    return max(0, min(255, int(round(v))))


def shade(c, f):
    a = c[3] if len(c) > 3 else 255
    return (clamp(c[0] * f), clamp(c[1] * f), clamp(c[2] * f), a)


def lerp(c1, c2, t):
    a1 = c1[3] if len(c1) > 3 else 255
    a2 = c2[3] if len(c2) > 3 else 255
    return (clamp(c1[0] + (c2[0] - c1[0]) * t), clamp(c1[1] + (c2[1] - c1[1]) * t),
            clamp(c1[2] + (c2[2] - c1[2]) * t), clamp(a1 + (a2 - a1) * t))


def paint(fn, size=16):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    for y in range(size):
        for x in range(size):
            img.putpixel((x, y), fn(x, y, size, size))
    return img


# ---------------------------------------------------------- paleta -----
SKY_WHITE = (232, 240, 250, 255)
STORM_BLUE = (74, 108, 158, 255)
STORM_BLUE_D = (46, 70, 112, 255)
PALE_STONE = (182, 190, 200, 255)
PALE_STONE_D = (148, 156, 168, 255)
COPPER = (118, 168, 140, 255)
COPPER_D = (82, 126, 104, 255)
COPPER_RAW = (176, 120, 86, 255)
CYAN_GLOW = (120, 240, 255, 255)
GOLD = (236, 200, 96, 255)
GOLD_D = (184, 150, 64, 255)
MARBLE = (226, 230, 238, 255)
MARBLE_VEIN = (120, 160, 210, 255)


# ------------------------------------------------------ pintores -------
def stone_tex(rng, base, dark, vein=None, vein_density=0.05):
    def f(x, y, w_, h_):
        n = (rng.random() - 0.5) * 0.16
        c = shade(base, 1 + n) if rng.random() > 0.35 else shade(dark, 1 + n)
        if vein and rng.random() < vein_density:
            c = vein
        return c
    return f


def brick_tex(rng, mortar, stone, bw=8, bh=4):
    def f(x, y, w_, h_):
        row = y // bh
        off = (bw // 2) if row % 2 else 0
        col = (x + off) % bw
        if col == 0 or y % bh == 0:
            return shade(mortar, 1 + rng.uniform(-0.05, 0.05))
        return shade(stone, 1 + rng.uniform(-0.1, 0.1))
    return f


def pillar_tex(rng, base, dark, col_period=4):
    def f(x, y, w_, h_):
        c = base if (x // col_period) % 2 == 0 else shade(base, 0.9)
        if y % 5 == 0:
            c = shade(dark, 1.0)
        return shade(c, 1 + rng.uniform(-0.05, 0.05))
    return f


def marble_tex(rng, base, vein):
    def f(x, y, w_, h_):
        v = abs(((x * 3 + y * 5) % 17) - 8) < 1.1 or abs(((x * 5 - y * 2) % 13) - 6) < 0.9
        c = vein if v and rng.random() < 0.8 else base
        return shade(c, 1 + rng.uniform(-0.05, 0.05))
    return f


def crystal_tex(rng, base, glow, facets=5):
    def f(x, y, w_, h_):
        cx, cy = w_ / 2, h_ / 2
        d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
        facet = (int(d * facets) % 2) == 0
        t = max(0.0, 1 - d / (w_ * 0.75))
        c = lerp(base, glow, t * (0.55 if facet else 0.85))
        return shade(c, 1 + rng.uniform(-0.05, 0.05))
    return f


def rune_copper_tex(rng, mortar, stone, glow):
    base = brick_tex(rng, mortar, stone, bw=8, bh=8)

    def f(x, y, w_, h_):
        c = base(x, y, w_, h_)
        # runa gravada em cada tijolo (metade superior e inferior), formato de "Y" partido
        bx, by = x % 8, y % 8
        rune_px = {(3, 1), (4, 1), (3, 2), (4, 2), (2, 3), (5, 3), (3, 4), (4, 4), (3, 5), (4, 5), (3, 6), (4, 6)}
        if (bx, by) in rune_px:
            return glow
        return c
    return f


def cloud_tex(rng, base, edge_alpha=190):
    def f(x, y, w_, h_):
        cx, cy = w_ / 2 - 0.5, h_ / 2 - 0.5
        d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
        puffy = 0.35 * (1 if (int(x / 3) + int(y / 3)) % 2 == 0 else -1)
        a = 255 if d < w_ * 0.52 + puffy * 3 else edge_alpha if d < w_ * 0.6 else 0
        a = max(0, min(255, a))
        return shade(base, 1 + rng.uniform(-0.04, 0.08) - d * 0.01)[:3] + (a,)
    return f


def turf_top(rng, grass, grass_d):
    def f(x, y, w_, h_):
        c = grass if rng.random() > 0.3 else grass_d
        return shade(c, 1 + rng.uniform(-0.08, 0.08))
    return f


def turf_side(rng, grass, grass_d, stone):
    def f(x, y, w_, h_):
        if y < 4:
            c = grass if (x + y) % 3 else grass_d
        elif y == 4:
            c = shade(grass_d, 0.8)
        else:
            c = stone if rng.random() > 0.3 else shade(stone, 0.9)
        return shade(c, 1 + rng.uniform(-0.06, 0.06))
    return f


def cross_blade(rng, base, tip, flower=None):
    """v0.10.2: tufos de verdade — lâminas finas e curvas saindo do chão, com ar entre elas."""
    from PIL import Image as _I
    img = _I.new("RGBA", (16, 16), (0, 0, 0, 0))
    blades = []
    xs = [1, 3, 5, 7, 9, 11, 13, 14] if not flower else [2, 4, 11, 13]
    for x0 in xs:
        h = rng.randint(6, 14)
        bend = rng.choice([-1, 1]) * rng.uniform(0.15, 0.45)
        blades.append((x0, h, bend))
    for x0, h, bend in blades:
        for k in range(h):
            y = 15 - k
            x = int(round(x0 + bend * (k * k) / 10))
            if not 0 <= x < 16:
                break
            t = k / max(1, h - 1)
            c = lerp(base, tip, t)
            c = shade(c, 0.8 + 0.25 * t)
            img.putpixel((x, y), c[:3] + (255,))
            # pena: pequenas barbas laterais no terço de cima
            if t > 0.55 and k % 2 == 0:
                for dx in (-1, 1):
                    xx = x + dx
                    if 0 <= xx < 16 and rng.random() < 0.6:
                        img.putpixel((xx, y), shade(tip, 0.95)[:3] + (255,))
    if flower:
        cx, cy = 7, 4
        star = {(0, 0): 1.25, (0, -1): 1.1, (0, 1): 1.1, (-1, 0): 1.1, (1, 0): 1.1,
                (0, -2): 0.95, (0, 2): 0.95, (-2, 0): 0.95, (2, 0): 0.95, (0, -3): 0.8, (-3, 0): 0.8, (3, 0): 0.8,
                (-1, -1): 0.75, (1, -1): 0.75, (-1, 1): 0.75, (1, 1): 0.75}
        for (dx, dy), k in star.items():
            img.putpixel((cx + dx, cy + dy), shade(flower, k)[:3] + (255,))
        img.putpixel((cx, cy), (255, 255, 240, 255))
        for y in range(7, 16):
            img.putpixel((7, y), shade(base, 0.85)[:3] + (255,))
        img.putpixel((8, 11), shade(base, 1.05)[:3] + (255,)); img.putpixel((9, 10), shade(base, 1.05)[:3] + (255,))
        img.putpixel((6, 13), shade(base, 1.05)[:3] + (255,)); img.putpixel((5, 12), shade(base, 1.05)[:3] + (255,))
    def f(x, y, w_, h_):
        return img.getpixel((x, y))
    return f


def glass_tex(rng, base, frame):
    def f(x, y, w_, h_):
        edge = x in (0, w_ - 1) or y in (0, h_ - 1)
        c = frame if edge else shade(base, 1 + rng.uniform(-0.04, 0.1))
        a = 255 if edge else 130
        return c[:3] + (a,)
    return f


def gold_trim_tex(rng, gold, gold_d, stone):
    def f(x, y, w_, h_):
        if y < 3 or y > h_ - 4:
            return shade(gold if (x // 2) % 2 == 0 else gold_d, 1 + rng.uniform(-0.05, 0.05))
        return shade(stone, 1 + rng.uniform(-0.08, 0.08))
    return f


def mer(metal=0, emissive=0, rough=180):
    """imagem MER uniforme (metalness, emissive, roughness nos canais R,G,B)."""
    return Image.new("RGB", (16, 16), (metal, emissive, rough))


def mer_from(fn, metal, rough):
    """MER por-pixel: emissive vem de onde o pintor de cor acendeu runas/cristal (alpha==255 "glow spots" aproximado)."""
    img = Image.new("RGB", (16, 16), (metal, 0, rough))
    return img


# ----------------------------------------------------- escritor --------
BLOCKS = {}  # id -> dict(desc, sound, components, textures{face:name}, item_textures{name:path})
RECIPES = []
LANG = []


def register(bid, name_pt, sound, components, textures, mer_images=None, obtainable=True):
    BLOCKS[bid] = {"sound": sound, "components": components, "textures": textures}
    LANG.append(f"tile.fendas:{bid}.name={name_pt}")
    if mer_images:
        for tex_name, img in mer_images.items():
            wpng(RP / "textures" / "blocks" / f"{tex_name}_mer.png", img)
            w(RP / "textures" / "blocks" / f"{tex_name}.texture_set.json", {
                "format_version": "1.16.100",
                "minecraft:texture_set": {"color": tex_name, "metalness_emissive_roughness": f"{tex_name}_mer"},
            })


def write_block_json(bid):
    data = BLOCKS[bid]
    comps = dict(data["components"])
    if "minecraft:destructible_by_mining" not in comps:
        comps["minecraft:destructible_by_mining"] = {"seconds_to_destroy": 1.4}
    if "minecraft:destructible_by_explosion" not in comps:
        comps["minecraft:destructible_by_explosion"] = {"explosion_resistance": 6}
    if "minecraft:loot" not in comps:
        w(BP / "loot_tables" / "blocks" / f"{bid}.json", {"pools": [{"rolls": 1, "entries": [{"type": "item", "name": f"fendas:{bid}"}]}]})
        comps["minecraft:loot"] = f"loot_tables/blocks/{bid}.json"
    desc = {"identifier": f"fendas:{bid}", "menu_category": {"category": "none"} if data.get("oculto") else {"category": "construction", "group": "minecraft:itemGroup.name.stone"}}
    if "states" in data:
        desc["states"] = data["states"]
    corpo = {"description": desc, "components": comps}
    if "permutations" in data:
        corpo["permutations"] = data["permutations"]
    w(BP / "blocks" / f"{bid}.json", {"format_version": "1.26.0", "minecraft:block": corpo})


def shaped(rid, pattern, key, result, count=1):
    w(BP / "recipes" / f"{rid}.json", {"format_version": "1.21.60", "minecraft:recipe_shaped": {
        "description": {"identifier": f"fendas:{rid}"}, "tags": ["crafting_table"], "pattern": pattern,
        "key": {k: {"item": v} for k, v in key.items()}, "unlock": [{"item": v} for v in list(key.values())[:1]],
        "result": {"item": result, "count": count}}})


def mat(face_textures, render_method="opaque", face_dimming=True):
    """face_textures: str (uniforme) ou dict face->texture_name."""
    if isinstance(face_textures, str):
        inst = {"*": {"texture": face_textures, "render_method": render_method}}
    else:
        inst = {k: {"texture": v, "render_method": render_method} for k, v in face_textures.items()}
    if not face_dimming:
        for v in inst.values():
            v["face_dimming"] = False
    return inst


# =================================================== texturas + blocos ===
def gen_cloudstone():
    rng = random.Random(1)
    img = paint(stone_tex(rng, PALE_STONE, PALE_STONE_D, STORM_BLUE, 0.015))
    wpng(RP / "textures" / "blocks" / "fendas_cloudstone.png", img)
    register("cloudstone", "Pedra-Nuvem", "stone", {
        "minecraft:geometry": "minecraft:geometry.full_block",
        "minecraft:material_instances": mat("fendas_cloudstone"),
        "minecraft:map_color": "#b6bec8",
    }, {"*": "fendas_cloudstone"})


def gen_cloudstone_bricks():
    rng = random.Random(2)
    img = paint(brick_tex(rng, shade(PALE_STONE_D, 0.8), PALE_STONE))
    wpng(RP / "textures" / "blocks" / "fendas_cloudstone_bricks.png", img)
    register("cloudstone_bricks", "Tijolo de Pedra-Nuvem", "stone", {
        "minecraft:geometry": "minecraft:geometry.full_block",
        "minecraft:material_instances": mat("fendas_cloudstone_bricks"),
        "minecraft:map_color": "#a3acb8",
    }, {"*": "fendas_cloudstone_bricks"})


def gen_sky_marble():
    rng = random.Random(3)
    img = paint(marble_tex(rng, MARBLE, MARBLE_VEIN))
    wpng(RP / "textures" / "blocks" / "fendas_sky_marble.png", img)
    register("sky_marble", "Mármore Celeste", "stone", {
        "minecraft:geometry": "minecraft:geometry.full_block",
        "minecraft:material_instances": mat("fendas_sky_marble"),
        "minecraft:map_color": "#e2e6ee",
    }, {"*": "fendas_sky_marble"})


def gen_sky_marble_bricks():
    rng = random.Random(4)
    img = paint(brick_tex(rng, MARBLE_VEIN, MARBLE, bw=8, bh=4))
    wpng(RP / "textures" / "blocks" / "fendas_sky_marble_bricks.png", img)
    register("sky_marble_bricks", "Mármore Celeste Lapidado", "stone", {
        "minecraft:geometry": "minecraft:geometry.full_block",
        "minecraft:material_instances": mat("fendas_sky_marble_bricks"),
        "minecraft:map_color": "#d7dcea",
    }, {"*": "fendas_sky_marble_bricks"})
    shaped("sky_marble_bricks", ["MM", "MM"], {"M": "fendas:sky_marble"}, "fendas:sky_marble_bricks", 4)


def gen_sky_marble_pillar():
    rng = random.Random(5)
    side = paint(pillar_tex(rng, MARBLE, MARBLE_VEIN))
    top = paint(stone_tex(rng, MARBLE, shade(MARBLE, 0.92), MARBLE_VEIN, 0.25))
    wpng(RP / "textures" / "blocks" / "fendas_sky_marble_pillar.png", side)
    wpng(RP / "textures" / "blocks" / "fendas_sky_marble_pillar_top.png", top)
    register("sky_marble_pillar", "Pilar de Mármore Celeste", "stone", {
        "minecraft:geometry": "minecraft:geometry.full_block",
        "minecraft:material_instances": mat({"up": "fendas_sky_marble_pillar_top", "down": "fendas_sky_marble_pillar_top", "*": "fendas_sky_marble_pillar"}),
        "minecraft:map_color": "#dfe3ec",
    }, {"*": "fendas_sky_marble_pillar", "up": "fendas_sky_marble_pillar_top"})
    shaped("sky_marble_pillar", ["M", "M"], {"M": "fendas:sky_marble_bricks"}, "fendas:sky_marble_pillar", 2)


def gen_storm_crystal():
    rng = random.Random(6)
    img = paint(crystal_tex(rng, STORM_BLUE_D, CYAN_GLOW))
    wpng(RP / "textures" / "blocks" / "fendas_storm_crystal.png", img)
    mer_img = Image.new("RGB", (16, 16), (0, 0, 60))
    for y in range(16):
        for x in range(16):
            cx, cy = 8, 8
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
            e = clamp(255 - d * 28)
            mer_img.putpixel((x, y), (20, e, 40))
    register("storm_crystal", "Cristal da Tempestade", "amethyst_cluster", {
        "minecraft:geometry": "minecraft:geometry.full_block",
        "minecraft:material_instances": mat("fendas_storm_crystal", render_method="alpha_test"),
        "minecraft:map_color": "#5ad4ff",
        "minecraft:light_emission": 13,
        "minecraft:destructible_by_mining": {"seconds_to_destroy": 2.2},
    }, {"*": "fendas_storm_crystal"}, mer_images={"fendas_storm_crystal": mer_img})


def gen_rune_copper():
    rng = random.Random(7)
    img = paint(rune_copper_tex(rng, COPPER_D, COPPER, CYAN_GLOW))
    wpng(RP / "textures" / "blocks" / "fendas_rune_copper_bricks.png", img)
    mer_img = Image.new("RGB", (16, 16), (0, 0, 0))
    base = img
    for y in range(16):
        for x in range(16):
            r, g, b, a = base.getpixel((x, y))
            is_rune = (r, g, b) == CYAN_GLOW[:3]
            mer_img.putpixel((x, y), (200, 255 if is_rune else 0, 90))
    register("rune_copper_bricks", "Tijolo de Cobre Rúnico", "copper", {
        "minecraft:geometry": "minecraft:geometry.full_block",
        "minecraft:material_instances": mat("fendas_rune_copper_bricks"),
        "minecraft:map_color": "#5a8c74",
        "minecraft:light_emission": 6,
    }, {"*": "fendas_rune_copper_bricks"}, mer_images={"fendas_rune_copper_bricks": mer_img})
    shaped("rune_copper_bricks", ["CT", "TC"], {"C": "minecraft:copper_ingot", "T": "minecraft:stone_bricks"}, "fendas:rune_copper_bricks", 4)  # 4 barras puras são o alçapão do jogo


def gen_cloud_block():
    rng = random.Random(8)
    img = paint(cloud_tex(rng, SKY_WHITE))
    wpng(RP / "textures" / "blocks" / "fendas_cloud_block.png", img)
    register("cloud_block", "Nuvem Solidificada", "wool", {
        "minecraft:geometry": "minecraft:geometry.full_block",
        "minecraft:material_instances": mat("fendas_cloud_block", render_method="blend", face_dimming=False),
        "minecraft:map_color": "#e8f0fa",
        "minecraft:friction": 0.4,
    }, {"*": "fendas_cloud_block"})


def gen_celestial_turf():
    rng = random.Random(9)
    grass = (150, 210, 190, 255)
    grass_d = (108, 172, 158, 255)
    stone = PALE_STONE
    top = paint(turf_top(rng, grass, grass_d))
    side = paint(turf_side(rng, grass, grass_d, stone))
    bottom = paint(stone_tex(rng, shade(stone, 0.85), shade(stone, 0.7)))
    wpng(RP / "textures" / "blocks" / "fendas_celestial_turf_top.png", top)
    wpng(RP / "textures" / "blocks" / "fendas_celestial_turf_side.png", side)
    wpng(RP / "textures" / "blocks" / "fendas_celestial_turf_bottom.png", bottom)
    register("celestial_turf", "Grama Celeste", "grass", {
        "minecraft:geometry": "minecraft:geometry.full_block",
        "minecraft:material_instances": mat({"up": "fendas_celestial_turf_top", "down": "fendas_celestial_turf_bottom", "*": "fendas_celestial_turf_side"}),
        "minecraft:map_color": "#96d2be",
    }, {"up": "fendas_celestial_turf_top", "down": "fendas_celestial_turf_bottom", "*": "fendas_celestial_turf_side"})


def gen_feather_grass():
    rng = random.Random(10)
    img = paint(cross_blade(rng, (120, 190, 180, 255), (210, 235, 225, 255)))
    wpng(RP / "textures" / "blocks" / "fendas_feather_grass.png", img)
    register("feather_grass", "Grama de Pena", "grass", {
        "minecraft:geometry": "minecraft:geometry.cross",
        "minecraft:material_instances": mat("fendas_feather_grass", render_method="alpha_test"),
        "minecraft:map_color": "#9fd3c4",
        "minecraft:collision_box": False,
        "minecraft:destructible_by_mining": {"seconds_to_destroy": 0},
    }, {"*": "fendas_feather_grass"})


def gen_starflower():
    rng = random.Random(11)
    img = paint(cross_blade(rng, (90, 150, 150, 255), (190, 220, 220, 255), flower=CYAN_GLOW))
    wpng(RP / "textures" / "blocks" / "fendas_starflower.png", img)
    mer_img = Image.new("RGB", (16, 16), (0, 0, 120))
    for y in range(16):
        for x in range(16):
            r, g, b, a = img.getpixel((x, y))
            glow = (r, g, b) == CYAN_GLOW[:3]
            mer_img.putpixel((x, y), (0, 255 if glow else 0, 120))
    register("starflower", "Flor Estelar", "grass", {
        "minecraft:geometry": "minecraft:geometry.cross",
        "minecraft:material_instances": mat("fendas_starflower", render_method="alpha_test"),
        "minecraft:map_color": "#7ee0e8",
        "minecraft:collision_box": False,
        "minecraft:light_emission": 8,
        "minecraft:destructible_by_mining": {"seconds_to_destroy": 0},
    }, {"*": "fendas_starflower"}, mer_images={"fendas_starflower": mer_img})


def gen_aether_glass():
    rng = random.Random(12)
    img = paint(glass_tex(rng, (200, 225, 245, 255), (220, 235, 248, 255)))
    wpng(RP / "textures" / "blocks" / "fendas_aether_glass.png", img)
    register("aether_glass", "Vidro do Éter", "glass", {
        "minecraft:geometry": "minecraft:geometry.full_block",
        "minecraft:material_instances": mat("fendas_aether_glass", render_method="blend", face_dimming=False),
        "minecraft:map_color": "#c8e1f5",
    }, {"*": "fendas_aether_glass"})


def gen_gold_trim():
    rng = random.Random(13)
    img = paint(gold_trim_tex(rng, GOLD, GOLD_D, PALE_STONE))
    wpng(RP / "textures" / "blocks" / "fendas_gold_trim.png", img)
    mer_img = Image.new("RGB", (16, 16), (0, 0, 0))
    for y in range(16):
        for x in range(16):
            is_gold = y < 3 or y > 12
            mer_img.putpixel((x, y), (210, 0, 60) if is_gold else (10, 0, 150))
    register("gold_trim", "Ornamento de Ouro Intemperizado", "stone", {
        "minecraft:geometry": "minecraft:geometry.full_block",
        "minecraft:material_instances": mat("fendas_gold_trim"),
        "minecraft:map_color": "#d9c272",
    }, {"*": "fendas_gold_trim"}, mer_images={"fendas_gold_trim": mer_img})
    shaped("gold_trim", ["GSG"], {"G": "minecraft:gold_ingot", "S": "fendas:sky_marble"}, "fendas:gold_trim", 2)


def gen_pistas():
    """bilhete no chão e pedra marcada (src/quests/pistas_mundo.ts): não quebram, não caem e só o script coloca"""
    rng = random.Random(21)
    papel, papel_d, tinta = (214, 200, 164, 255), (168, 150, 112, 255), (74, 60, 48, 255)

    def folha(x, y, w_, h_):
        if x in (0, 15) or y in (0, 15):
            return papel_d
        if y in (3, 5, 7, 9, 11) and 2 < x < (13 if y != 11 else 8) and rng.random() < 0.82:
            return tinta
        return shade(papel, 1 + rng.uniform(-0.05, 0.04))
    wpng(RP / "textures/blocks/fendas_bilhete.png", paint(folha))
    pedra, pedra_d, ouro = (92, 94, 104, 255), (62, 64, 74, 255), (226, 182, 92, 255)
    glifo = {(7, 3), (8, 3), (5, 5), (10, 5), (5, 6), (10, 6), (7, 7), (8, 7), (7, 10), (8, 10), (6, 12), (9, 12)}

    def face(x, y, w_, h_):
        if (x, y) in glifo:
            return ouro
        if any((x + a, y + b) in glifo for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            return shade(pedra_d, 0.75)
        return shade(pedra_d if x in (0, 15) or y in (0, 15) else pedra, 1 + rng.uniform(-0.09, 0.07))
    img = paint(face)
    wpng(RP / "textures/blocks/fendas_marca.png", img)
    wpng(RP / "textures/blocks/fendas_marca_topo.png", paint(lambda x, y, a, b: shade(pedra, 1 + rng.uniform(-0.1, 0.06))))
    mer_img = Image.new("RGB", (16, 16), (0, 0, 190))
    for q in glifo:
        mer_img.putpixel(q, (0, 200, 120))
    w(BP / "loot_tables/blocks/pista.json", {"pools": []})

    def geo(nome, origem, tam, uv):
        w(RP / f"models/blocks/{nome}.geo.json", {"format_version": "1.21.0", "minecraft:geometry": [{
            "description": {"identifier": f"geometry.fendas.{nome}", "texture_width": 16, "texture_height": 16, "visible_bounds_width": 2, "visible_bounds_height": 2, "visible_bounds_offset": [0, 0.5, 0]},
            "bones": [{"name": "raiz", "pivot": [0, 0, 0], "cubes": [{"origin": origem, "size": tam, "uv": uv}]}]}]})
    lado = {"uv": [0, 0], "uv_size": [16, 1]}
    geo("bilhete", [-5, 0, -6], [10, 0.4, 12], {"up": {"uv": [0, 0], "uv_size": [16, 16]}, **{f: lado for f in ("north", "south", "east", "west")}})
    inteiro = {"uv": [0, 0], "uv_size": [16, 16]}
    geo("marca", [-5, 0, -5], [10, 15, 10], {**{f: inteiro for f in ("north", "south", "east", "west")}, "up": {**inteiro, "material_instance": "topo"}})
    fixo = {"minecraft:destructible_by_mining": False, "minecraft:destructible_by_explosion": False, "minecraft:loot": "loot_tables/blocks/pista.json", "minecraft:light_dampening": 0, "fendas:ler": {}}
    register("bilhete", "Bilhete", "cloth", {
        "minecraft:geometry": "geometry.fendas.bilhete", "minecraft:material_instances": mat("fendas_bilhete"), "minecraft:map_color": "#d6c8a4",
        "minecraft:collision_box": False, "minecraft:selection_box": {"origin": [-6, 0, -7], "size": [12, 3, 14]}, **fixo}, {"*": "fendas_bilhete"})
    register("marca", "Pedra Marcada", "stone", {
        "minecraft:geometry": "geometry.fendas.marca", "minecraft:material_instances": mat({"*": "fendas_marca", "topo": "fendas_marca_topo"}), "minecraft:map_color": "#5c5e68",
        "minecraft:collision_box": {"origin": [-5, 0, -5], "size": [10, 15, 10]}, "minecraft:selection_box": {"origin": [-5, 0, -5], "size": [10, 15, 10]},
        "minecraft:light_emission": 3, **fixo}, {"*": "fendas_marca", "topo": "fendas_marca_topo"}, mer_images={"fendas_marca": mer_img})
    for b in ("bilhete", "marca"):
        BLOCKS[b]["oculto"] = True


# -------------------------------------------- magia da Realidade (src/magia/realidade.ts) ----
# texturas do jogo usadas pelo bloco carregado; a posição é o valor de fendas:tex (VISUAIS em realidade.ts)
BLOCOS_MAO = [None, "stone", "cobblestone", "grass_side_carried", "dirt", "sand", "planks_oak", "planks_spruce", "planks_birch",
              "log_oak", "log_spruce", "log_birch", "gravel", "wool_colored_white", "hardened_clay", "brick", "deepslate/deepslate",
              "sandstone_normal", "glass", "obsidian", "netherrack", "end_stone", "ice", "blackstone", "basalt_side", "snow",
              "stone_andesite", "stone_granite", "stone_diorite", "copper_block"]


def gen_ponte():
    """placa translúcida: meia altura (fendas:alto 0) ou rente ao topo (1); fendas:fraco = está para sumir"""
    for nome, alfa, borda in (("fendas_ponte_mana", 105, 215), ("fendas_ponte_mana_fraca", 45, 120)):
        def placa(x, y, w_, h_, alfa=alfa, borda=borda):
            if x in (0, 15) or y in (0, 15):
                return (190, 244, 255, borda)
            if (x + y) % 7 == 0 or (x - y) % 11 == 0:
                return (150, 228, 255, min(255, alfa + 50))
            return (80, 170, 255, alfa)
        wpng(RP / f"textures/blocks/{nome}.png", paint(placa))
        wpng(RP / f"textures/blocks/{nome}_mer.png", mer(0, 190, 60))
        w(RP / f"textures/blocks/{nome}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": nome, "metalness_emissive_roughness": f"{nome}_mer"}})
    borda = {"uv": [0, 0], "uv_size": [16, 3]}
    cheia = {"uv": [0, 0], "uv_size": [16, 16]}
    for nome, y in (("ponte_baixa", 5), ("ponte_alta", 13)):
        w(RP / f"models/blocks/{nome}.geo.json", {"format_version": "1.21.0", "minecraft:geometry": [{
            "description": {"identifier": f"geometry.fendas.{nome}", "texture_width": 16, "texture_height": 16, "visible_bounds_width": 2, "visible_bounds_height": 2, "visible_bounds_offset": [0, 0.5, 0]},
            "bones": [{"name": "placa", "pivot": [0, 0, 0], "cubes": [{"origin": [-8, y, -8], "size": [16, 3, 16], "uv": {"up": cheia, "down": cheia, **{f: borda for f in ("north", "south", "east", "west")}}}]}]}]})
    w(BP / "loot_tables/blocks/ponte_mana.json", {"pools": []})

    def forma(y):
        return {"origin": [-8, y, -8], "size": [16, 4, 16]}
    material = lambda t: mat(t, render_method="blend", face_dimming=False)
    register("ponte_mana", "Ponte de Mana", "amethyst_block", {
        "minecraft:geometry": "geometry.fendas.ponte_baixa", "minecraft:material_instances": material("fendas_ponte_mana"),
        "minecraft:collision_box": forma(4), "minecraft:selection_box": forma(4), "minecraft:map_color": "#50aaff",
        "minecraft:light_emission": 7, "minecraft:light_dampening": 0, "minecraft:destructible_by_mining": False,
        "minecraft:destructible_by_explosion": False, "minecraft:loot": "loot_tables/blocks/ponte_mana.json",
        "minecraft:tick": {"interval_range": [100, 100], "looping": True}, "fendas:ponte": {}},
        {"*": "fendas_ponte_mana", "fraca": "fendas_ponte_mana_fraca"})
    BLOCKS["ponte_mana"]["oculto"] = True
    BLOCKS["ponte_mana"]["states"] = {"fendas:alto": [0, 1], "fendas:fraco": [False, True]}
    BLOCKS["ponte_mana"]["permutations"] = [
        {"condition": "q.block_state('fendas:alto') == 1", "components": {"minecraft:geometry": "geometry.fendas.ponte_alta", "minecraft:collision_box": forma(12), "minecraft:selection_box": forma(12)}},
        {"condition": "q.block_state('fendas:fraco')", "components": {"minecraft:material_instances": material("fendas_ponte_mana_fraca")}},
    ]


def gen_bloco_mana():
    """o bloco carregado pela mão de mana: miolo com a textura do material dentro de uma casca de mana"""
    n = len(BLOCOS_MAO)
    casca = paint(lambda x, y, a, b: (200, 246, 255, 190) if x in (0, 15) or y in (0, 15) else (90, 180, 255, 60))
    wpng(RP / "textures/entity/bloco_mana_casca.png", casca)
    wpng(RP / "textures/entity/bloco_mana_puro.png", paint(lambda x, y, a, b: (170, 235, 255, 255) if (x + y) % 5 == 0 else (90, 160, 235, 255)))
    w(BP / "entities/bloco_mana.json", {"format_version": "1.21.0", "minecraft:entity": {
        "description": {"identifier": "fendas:bloco_mana", "is_spawnable": False, "is_summonable": True,
                        "properties": {"fendas:tex": {"type": "int", "range": [0, n - 1], "default": 0, "client_sync": True}}},
        "components": {"minecraft:type_family": {"family": ["fendas_bloco"]}, "minecraft:collision_box": {"width": 0.8, "height": 0.8},
                       "minecraft:physics": {"has_gravity": False, "has_collision": False}, "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                       "minecraft:damage_sensor": {"triggers": [{"deals_damage": "no"}]}, "minecraft:health": {"value": 1, "max": 1},
                       "minecraft:fire_immune": {}}}})
    faces = lambda s: {f: {"uv": [0, 0], "uv_size": [16, 16]} for f in ("north", "south", "east", "west", "up", "down")}
    w(RP / "models/entity/bloco_mana.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.fendas.bloco_mana", "texture_width": 16, "texture_height": 16, "visible_bounds_width": 2, "visible_bounds_height": 2, "visible_bounds_offset": [0, 0.5, 0]},
        "bones": [{"name": "miolo", "pivot": [0, 8, 0], "cubes": [{"origin": [-6, 2, -6], "size": [12, 12, 12], "uv": faces(12)}]},
                  {"name": "casca", "pivot": [0, 8, 0], "cubes": [{"origin": [-7.5, 0.5, -7.5], "size": [15, 15, 15], "uv": faces(15)}]}]}]})
    tex = {"casca": "textures/entity/bloco_mana_casca"}
    for i, t in enumerate(BLOCOS_MAO):
        tex[f"m{i}"] = f"textures/blocks/{t}" if t else "textures/entity/bloco_mana_puro"
    w(RP / "render_controllers/bloco_mana.render_controllers.json", {"format_version": "1.10.0", "render_controllers": {
        "controller.render.fendas.bloco_mana_miolo": {"arrays": {"textures": {"Array.tex": [f"Texture.m{i}" for i in range(n)]}},
            "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Array.tex[q.property('fendas:tex')]"],
            "part_visibility": [{"*": False}, {"miolo": True}]},
        "controller.render.fendas.bloco_mana_casca": {"geometry": "Geometry.default", "materials": [{"*": "Material.casca"}], "textures": ["Texture.casca"],
            "part_visibility": [{"*": False}, {"casca": True}], "ignore_lighting": True}}})
    w(RP / "entity/bloco_mana.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "fendas:bloco_mana", "materials": {"default": "entity_alphatest", "casca": "entity_alphablend"}, "textures": tex,
        "geometry": {"default": "geometry.fendas.bloco_mana"},
        "animations": {"gira": "animation.fendas.bloco_mana.gira"}, "scripts": {"animate": ["gira"]},
        "render_controllers": ["controller.render.fendas.bloco_mana_miolo", "controller.render.fendas.bloco_mana_casca"]}}})
    w(RP / "animations/bloco_mana.animation.json", {"format_version": "1.8.0", "animations": {"animation.fendas.bloco_mana.gira": {
        "loop": True, "bones": {"casca": {"rotation": [0, "q.life_time * 40", 0], "scale": "1 + math.sin(q.life_time * 180) * 0.04"}}}}})


def main():
    for fn in [gen_cloudstone, gen_cloudstone_bricks, gen_sky_marble, gen_sky_marble_bricks, gen_sky_marble_pillar,
               gen_storm_crystal, gen_rune_copper, gen_cloud_block, gen_celestial_turf, gen_feather_grass,
               gen_starflower, gen_aether_glass, gen_gold_trim, gen_pistas, gen_ponte, gen_bloco_mana]:
        fn()

    for bid in BLOCKS:
        write_block_json(bid)

    # RP/textures/terrain_texture.json — um nome lógico por textura usada
    tex_data = {}
    for data in BLOCKS.values():
        for name in data["textures"].values():
            tex_data[name] = {"textures": f"textures/blocks/{name}"}
    terrain_path = RP / "textures" / "terrain_texture.json"
    terrain = json.loads(terrain_path.read_text()) if terrain_path.exists() else {
        "resource_pack_name": "fendas", "texture_name": "atlas.terrain", "padding": 8, "num_mip_levels": 4, "texture_data": {}}
    terrain["texture_data"].update(tex_data)
    w(terrain_path, terrain)

    # RP/blocks.json — sons
    blocks_json_path = RP / "blocks.json"
    bj = json.loads(blocks_json_path.read_text()) if blocks_json_path.exists() else {"format_version": [1, 1, 0]}
    for bid, data in BLOCKS.items():
        bj[f"fendas:{bid}"] = {"sound": data["sound"]}
    w(blocks_json_path, bj)

    # lang: acrescenta às línguas já escritas pelo gen_assets.py (nunca duplica)
    for code in ["pt_BR", "en_US"]:
        p = RP / "texts" / f"{code}.lang"
        existing = p.read_text(encoding="utf-8") if p.exists() else ""
        lines = existing.splitlines()
        have = set(lines)
        new_lines = [l for l in LANG if l not in have]
        if new_lines:
            p.write_text(existing.rstrip("\n") + "\n" + "\n".join(new_lines) + "\n", encoding="utf-8")

    print(f"OK: {len(BLOCKS)} blocos — {', '.join(BLOCKS)}")


if __name__ == "__main__":
    main()
