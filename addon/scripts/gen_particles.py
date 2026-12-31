#!/usr/bin/env python3
"""Gera o atlas de partículas do Fendas e os efeitos (RP/particles/*.json) + animações de conjuração do jogador.
Todos os efeitos são parametrizáveis pelo script via MolangVariableMap:
  variable.color (RGBA), variable.radius, variable.count, variable.speed, variable.size, variable.life
Valores ausentes caem nos padrões (operador ??)."""
import json, math, os, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else Path(__file__).resolve().parent.parent
RP = ROOT / "RP"
ATLAS = "textures/particle/fendas_particles"
AW = AH = 128
rnd = random.Random(42)

# ------------------------------------------------------------------ atlas
atlas = Image.new("RGBA", (AW, AH), (0, 0, 0, 0))

def cell(i):
    return (i % 8) * 16, (i // 8) * 16

def sprite(i, fn):
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    fn(im, ImageDraw.Draw(im))
    atlas.alpha_composite(im, cell(i))

def radial(im, cx, cy, r, power=1.6, peak=255):
    for y in range(im.height):
        for x in range(im.width):
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy) / r
            if d < 1:
                a = int(peak * (1 - d) ** power)
                o = im.getpixel((x, y))
                im.putpixel((x, y), (255, 255, 255, max(o[3], a)))

sprite(0, lambda im, d: radial(im, 8, 8, 8, 1.4))  # brilho
def star(im, d):
    radial(im, 8, 8, 4, 1.2)
    for k in range(16):
        a = int(255 * (1 - abs(k - 7.5) / 8) ** 2)
        im.putpixel((k, 7), (255, 255, 255, max(im.getpixel((k, 7))[3], a)))
        im.putpixel((k, 8), (255, 255, 255, max(im.getpixel((k, 8))[3], a)))
        im.putpixel((7, k), (255, 255, 255, max(im.getpixel((7, k))[3], a)))
        im.putpixel((8, k), (255, 255, 255, max(im.getpixel((8, k))[3], a)))
sprite(1, star)
sprite(2, lambda im, d: (d.ellipse([1, 1, 14, 14], outline=(255, 255, 255, 255), width=2), d.ellipse([3, 3, 12, 12], outline=(255, 255, 255, 90))))
def feather(im, d):
    d.line([(3, 14), (13, 2)], fill=(255, 255, 255, 255))
    for k in range(9):
        x, y = 4 + k, 13 - int(k * 1.2)
        d.line([(x, y), (x - 3, y - 2)], fill=(235, 235, 235, 230))
        d.line([(x, y), (x + 2, y + 2)], fill=(210, 210, 210, 210))
sprite(3, feather)
def leaf(im, d):
    d.polygon([(2, 14), (5, 5), (13, 2), (11, 10)], fill=(220, 220, 220, 255))
    d.line([(3, 13), (12, 3)], fill=(150, 150, 150, 255))
    for k in range(3):
        d.line([(5 + 2 * k, 10 - 2 * k), (8 + 2 * k, 10 - 2 * k)], fill=(170, 170, 170, 255))
sprite(4, leaf)
def petal(im, d):
    d.ellipse([4, 2, 12, 14], fill=(255, 255, 255, 240))
    d.ellipse([6, 4, 10, 9], fill=(255, 255, 255, 255))
    d.line([(8, 6), (8, 13)], fill=(220, 220, 220, 200))
sprite(5, petal)
def smoke(im, d):
    for _ in range(5):
        cx, cy, r = rnd.uniform(5, 11), rnd.uniform(5, 11), rnd.uniform(3, 6)
        radial(im, cx, cy, r, 1.0, 200)
sprite(6, smoke)
sprite(7, lambda im, d: (d.polygon([(8, 0), (12, 7), (8, 15), (4, 7)], fill=(255, 255, 255, 255)), d.polygon([(8, 2), (10, 7), (8, 12)], fill=(200, 200, 200, 255))))
def rune(seed):
    def f(im, d):
        r = random.Random(seed)
        pts = [(r.randint(3, 12), r.randint(2, 13)) for _ in range(5)]
        d.line(pts, fill=(255, 255, 255, 255), width=2)
        d.line([(8, 1), (8, 14)], fill=(255, 255, 255, 255), width=1)
        im2 = im.filter(ImageFilter.GaussianBlur(0.6))
        im.paste(Image.alpha_composite(im2, im))
    return f
sprite(8, rune(1))
sprite(9, rune(2))
sprite(10, rune(3))
sprite(11, lambda im, d: d.line([(9, 0), (5, 6), (10, 8), (4, 15)], fill=(255, 255, 255, 255), width=2))
sprite(12, lambda im, d: radial(im, 8, 8, 4, 0.8))  # brasa
def orb(im, d):
    radial(im, 8, 8, 7, 0.7, 200)
    d.ellipse([4, 4, 7, 7], fill=(255, 255, 255, 255))
sprite(13, orb)
def wisp(im, d):
    for k in range(12):
        x = 8 + int(3 * math.sin(k / 2))
        radial(im, x, 14 - k, 3 - k * 0.18, 1.0, 230 - k * 12)
sprite(14, wisp)
def flake(im, d):
    for a in range(0, 180, 60):
        dx, dy = math.cos(math.radians(a)) * 7, math.sin(math.radians(a)) * 7
        d.line([(8 - dx, 8 - dy), (8 + dx, 8 + dy)], fill=(255, 255, 255, 255))
    radial(im, 8, 8, 3, 1)
sprite(15, flake)
def slash(im, d):
    d.arc([1, 1, 14, 14], start=200, end=340, fill=(255, 255, 255, 255), width=3)
    d.arc([3, 3, 12, 12], start=205, end=335, fill=(255, 255, 255, 160), width=1)
sprite(16, slash)
def streak(im, d):
    # traço horizontal macio (rastro): brilhante no meio, some nas pontas e nas bordas
    for y in range(16):
        for x in range(16):
            fy = abs(y + 0.5 - 8) / 3.2
            fx_ = abs(x + 0.5 - 8) / 8
            if fy < 1 and fx_ < 1:
                a = int(255 * (1 - fy) ** 1.5 * (1 - fx_ ** 2))
                im.putpixel((x, y), (255, 255, 255, a))
sprite(17, streak)
# 18-21: chama (4 quadros de flipbook)
def flame_frame(k):
    def f(im, d):
        r = random.Random(40 + k)
        sway = math.sin(k * 1.7) * 1.2
        for y in range(16):
            for x in range(16):
                fy = min(1.0, max(0.0, (15.5 - y) / 15))  # 0 embaixo, 1 em cima
                w = 5.2 * (1 - fy) ** 0.7 * (0.55 + 0.45 * math.sin(math.pi * min(1, fy * 1.6)))
                cx = 8 + sway * fy ** 1.5 + math.sin(fy * 9 + k * 2) * 0.9 * fy
                dx = abs(x + 0.5 - cx)
                if w > 0.2 and dx < w:
                    a = (1 - (dx / w) ** 2) * (1 - fy ** 2.2)
                    a *= 0.75 + 0.25 * r.random()
                    im.putpixel((x, y), (255, 255, 255, int(255 * max(0, min(1, a * 1.25)))))
        im2 = im.filter(ImageFilter.GaussianBlur(0.5))
        im.paste(Image.alpha_composite(im2, im))
    return f
for k in range(4):
    sprite(18 + k, flame_frame(k))

# v0.11 — 3 partículas novas da 1ª leva (docs/concept/skills_v2.md §0 / §7)
# 22. rachadura (fissura em zigue-zague, "deitada" como circle/alert): fan de 3-4 linhas
# divergindo de um ponto, núcleo quente
def crack(im, d):
    r = random.Random(77)
    radial(im, 8, 13, 3, 1.4, 230)
    for branch in range(4):
        x, y = 8 + r.uniform(-1, 1), 13.5
        ang = -90 + r.uniform(-35, 35)
        pts = [(x, y)]
        for _ in range(4):
            ang += r.uniform(-28, 28)
            x += math.cos(math.radians(ang)) * 2.6
            y += math.sin(math.radians(ang)) * 2.6
            pts.append((max(0, min(15, x)), max(0, min(15, y))))
        d.line(pts, fill=(255, 255, 255, 240), width=1)
sprite(22, crack)
# 23. elo de corrente (dois arcos sobrepostos, visto de lado)
def chain_link(im, d):
    d.ellipse([2, 4, 10, 12], outline=(255, 255, 255, 255), width=2)
    d.ellipse([6, 4, 14, 12], outline=(255, 255, 255, 255), width=2)
sprite(23, chain_link)
# 24. barra sólida (feixe esticado): núcleo brilhante só com falloff vertical — horizontal
# fica cheio de propósito, pra esticar sem "repetir" quando o quad vira um feixe longo
def beam_tex(im, d):
    for y in range(16):
        fy = abs(y + 0.5 - 8) / 8
        if fy < 1:
            a = int(255 * (1 - fy) ** 1.2)
            for x in range(16):
                im.putpixel((x, y), (255, 255, 255, a))
sprite(24, beam_tex)

# círculo mágico (64x64 em 0,64) e anel de alerta (64x64 em 64,64)
def magic_circle():
    im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([1, 1, 62, 62], outline=(255, 255, 255, 255), width=2)
    d.ellipse([7, 7, 56, 56], outline=(255, 255, 255, 200), width=1)
    d.ellipse([18, 18, 45, 45], outline=(255, 255, 255, 230), width=1)
    # runas entre os anéis
    r = random.Random(9)
    for k in range(16):
        a = k / 16 * math.tau
        cx, cy = 32 + math.cos(a) * 26, 32 + math.sin(a) * 26
        for _ in range(2):
            d.line([(cx + r.uniform(-2, 2), cy + r.uniform(-2, 2)), (cx + r.uniform(-2, 2), cy + r.uniform(-2, 2))], fill=(255, 255, 255, 255))
    # estrela de 6 pontas
    pts = [(32 + math.cos(k * math.tau / 6) * 22, 32 + math.sin(k * math.tau / 6) * 22) for k in range(6)]
    d.polygon([pts[0], pts[2], pts[4]], outline=(255, 255, 255, 220))
    d.polygon([pts[1], pts[3], pts[5]], outline=(255, 255, 255, 220))
    glow = im.filter(ImageFilter.GaussianBlur(1.2))
    return Image.alpha_composite(glow, im)
atlas.alpha_composite(magic_circle(), (0, 64))
def alert_ring():
    im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([2, 2, 61, 61], outline=(255, 255, 255, 255), width=3)
    for k in range(24):
        a = k / 24 * math.tau
        d.line([(32 + math.cos(a) * 26, 32 + math.sin(a) * 26), (32 + math.cos(a) * 22, 32 + math.sin(a) * 22)], fill=(255, 255, 255, 180), width=1)
    d.ellipse([8, 8, 55, 55], fill=(255, 255, 255, 40))
    return Image.alpha_composite(im.filter(ImageFilter.GaussianBlur(0.8)), im)
atlas.alpha_composite(alert_ring(), (64, 64))
(RP / "textures" / "particle").mkdir(parents=True, exist_ok=True)
atlas.save(RP / "textures" / "particle" / "fendas_particles.png")

# ------------------------------------------------------------------ efeitos
OUT = RP / "particles"
OUT.mkdir(parents=True, exist_ok=True)
C = "variable.color"
# v0.6: "núcleo quente" — começa quase branco e satura na cor conforme envelhece (brilho de energia)
_HOT = "math.pow(1 - variable.particle_age / variable.particle_lifetime, 4) * 0.55"
COLOR = {"color": [f"({C}.r ?? 1) + (1 - ({C}.r ?? 1)) * {_HOT}", f"({C}.g ?? 1) + (1 - ({C}.g ?? 1)) * {_HOT}", f"({C}.b ?? 1) + (1 - ({C}.b ?? 1)) * {_HOT}", f"({C}.a ?? 1) * (1 - variable.particle_age / variable.particle_lifetime)"]}
COLOR_SOLID_FADE_LATE = {"color": [f"{C}.r ?? 1", f"{C}.g ?? 1", f"{C}.b ?? 1", f"({C}.a ?? 1) * math.clamp(2 - 2 * variable.particle_age / variable.particle_lifetime, 0, 1)"]}

def uv_cell(i):
    x, y = cell(i)
    return {"texture_width": AW, "texture_height": AH, "uv": [x, y], "uv_size": [16, 16]}

def uv_flip(i, frames=None):
    return uv_cell(i)

def effect(ident, material, comps):
    data = {"format_version": "1.10.0", "particle_effect": {"description": {"identifier": ident, "basic_render_parameters": {"material": material, "texture": ATLAS}}, "components": comps}}
    (OUT / (ident.split(":")[1] + ".json")).write_text(json.dumps(data, indent=1))

def bb(size, i, mode="rotate_xyz", shrink=True):
    s = f"({size}) * (1 - 0.6 * variable.particle_age / variable.particle_lifetime)" if shrink else size
    return {"size": [s, s], "facing_camera_mode": mode, "uv": uv_cell(i)}

once = {"minecraft:emitter_lifetime_once": {"active_time": 0.05}}

def instant(n):
    return {"minecraft:emitter_rate_instant": {"num_particles": f"variable.count ?? {n}"}}

# 1. brilho solto (rastros, motes)
effect("fendas:mote", "particles_add", {
    **instant(1), **once,
    "minecraft:emitter_shape_point": {"offset": ["math.random(-0.08, 0.08)", "math.random(-0.08, 0.08)", "math.random(-0.08, 0.08)"], "direction": ["math.random(-1, 1)", "math.random(0, 1)", "math.random(-1, 1)"]},
    "minecraft:particle_initial_speed": "variable.speed ?? 0.3",
    "minecraft:particle_lifetime_expression": {"max_lifetime": "(variable.life ?? 0.6) * math.random(0.7, 1.2)"},
    "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.4, 0], "linear_drag_coefficient": 2.5},
    "minecraft:particle_appearance_billboard": bb("(variable.size ?? 0.12)", 0),
    "minecraft:particle_appearance_tinting": COLOR,
})
# 2. explosão de faíscas (esfera)
effect("fendas:burst", "particles_add", {
    **instant(24), **once,
    "minecraft:emitter_shape_sphere": {"radius": "(variable.radius ?? 0.3) * 0.3", "direction": "outwards"},
    "minecraft:particle_initial_speed": "(variable.speed ?? 4) * math.random(0.5, 1.2)",
    "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.35, 0.8)"},
    "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -3, 0], "linear_drag_coefficient": 3.5},
    "minecraft:particle_appearance_billboard": {
        "size": ["(variable.size ?? 0.14) * 2.6 * (1 - 0.6 * variable.particle_age / variable.particle_lifetime)", "(variable.size ?? 0.14) * 0.55 * (1 - 0.6 * variable.particle_age / variable.particle_lifetime)"],
        "facing_camera_mode": "lookat_direction",
        "direction": {"mode": "derive_from_velocity", "min_speed_threshold": 0.01},
        "uv": uv_cell(17)},
    "minecraft:particle_appearance_tinting": COLOR,
})
# 3. anel que se expande no chão (onda de choque)
effect("fendas:ring", "particles_add", {
    **instant(40), **once,
    "minecraft:emitter_shape_disc": {"radius": "(variable.radius ?? 3) * 0.15", "surface_only": True, "plane_normal": "y", "direction": "outwards"},
    "minecraft:particle_initial_speed": "(variable.radius ?? 3) * 2.6",
    "minecraft:particle_lifetime_expression": {"max_lifetime": 0.42},
    "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 3},
    "minecraft:particle_appearance_billboard": bb("(variable.size ?? 0.22)", 0),
    "minecraft:particle_appearance_tinting": COLOR,
})
# 4. círculo mágico no chão (decal girando)
effect("fendas:circle", "particles_add", {
    **instant(1), **once,
    "minecraft:emitter_shape_point": {},
    "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": 80},
    "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life ?? 0.9"},
    "minecraft:particle_appearance_billboard": {
        "size": ["(variable.radius ?? 1.5) * math.min(1, variable.particle_age * 6)", "(variable.radius ?? 1.5) * math.min(1, variable.particle_age * 6)"],
        "facing_camera_mode": "emitter_transform_xz",
        "uv": {"texture_width": AW, "texture_height": AH, "uv": [0, 64], "uv_size": [64, 64]},
    },
    "minecraft:particle_appearance_tinting": COLOR_SOLID_FADE_LATE,
})
# 5. anel de alerta (telegrafia de ataque, estático)
effect("fendas:alert", "particles_blend", {
    **instant(1), **once,
    "minecraft:emitter_shape_point": {"offset": [0, 0.05, 0]},
    "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life ?? 0.3"},
    "minecraft:particle_appearance_billboard": {
        "size": ["(variable.radius ?? 2)", "(variable.radius ?? 2)"],
        "facing_camera_mode": "emitter_transform_xz",
        "uv": {"texture_width": AW, "texture_height": AH, "uv": [64, 64], "uv_size": [64, 64]},
    },
    "minecraft:particle_appearance_tinting": {"color": [f"{C}.r ?? 1", f"{C}.g ?? 0.2", f"{C}.b ?? 0.2", f"({C}.a ?? 0.9) * (0.6 + 0.4 * math.sin(variable.particle_age * 1400))"]},
})
# 6. coluna subindo (cura, nível, invocação)
effect("fendas:column", "particles_add", {
    **instant(30), **once,
    "minecraft:emitter_shape_disc": {"radius": "variable.radius ?? 0.8", "plane_normal": "y", "direction": [0, 1, 0]},
    "minecraft:particle_initial_speed": "(variable.speed ?? 2.5) * math.random(0.4, 1.2)",
    "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.6, 1.3)"},
    "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 1.5, 0], "linear_drag_coefficient": 1.2},
    "minecraft:particle_appearance_billboard": bb("(variable.size ?? 0.13)", 1),
    "minecraft:particle_appearance_tinting": COLOR,
})
# 7. espiral de vento (partículas orbitando e subindo)
effect("fendas:spiral", "particles_add", {
    "minecraft:emitter_rate_steady": {"spawn_rate": "(variable.count ?? 40) * 2.5", "max_particles": 200},
    "minecraft:emitter_lifetime_once": {"active_time": 0.4},
    "minecraft:emitter_shape_point": {},
    "minecraft:particle_lifetime_expression": {"max_lifetime": 0.8},
    "minecraft:particle_initial_speed": 0,
    "minecraft:particle_motion_parametric": {"relative_position": [
        "math.cos(variable.particle_age * 900 + variable.particle_random_1 * 360) * (variable.radius ?? 1.2) * (0.4 + variable.particle_age)",
        "variable.particle_age * (variable.speed ?? 3)",
        "math.sin(variable.particle_age * 900 + variable.particle_random_1 * 360) * (variable.radius ?? 1.2) * (0.4 + variable.particle_age)"]},
    "minecraft:particle_appearance_billboard": bb("(variable.size ?? 0.12)", 0),
    "minecraft:particle_appearance_tinting": COLOR,
})
# 8. runas subindo em volta (conjuração)
effect("fendas:runes", "particles_add", {
    **instant(8), **once,
    "minecraft:emitter_shape_disc": {"radius": "variable.radius ?? 1.2", "surface_only": True, "plane_normal": "y", "direction": [0, 1, 0]},
    "minecraft:particle_initial_speed": 0.9,
    "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.7, 1.1)"},
    "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 1.0},
    "minecraft:particle_appearance_billboard": {"size": ["(variable.size ?? 0.2)", "(variable.size ?? 0.2)"], "facing_camera_mode": "lookat_y",
        "uv": {"texture_width": AW, "texture_height": AH, "uv": ["32 + math.floor(variable.particle_random_2 * 3) * 16", 16], "uv_size": [16, 16]}},
    "minecraft:particle_appearance_tinting": COLOR_SOLID_FADE_LATE,
})
# 9. fumaça (sombra, esquiva)
effect("fendas:smoke", "particles_blend", {
    **instant(10), **once,
    "minecraft:emitter_shape_sphere": {"radius": "variable.radius ?? 0.5", "direction": "outwards"},
    "minecraft:particle_initial_speed": "(variable.speed ?? 0.8) * math.random(0.4, 1)",
    "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-60, 60)"},
    "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.6, 1.2)"},
    "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.6, 0], "linear_drag_coefficient": 2},
    "minecraft:particle_appearance_billboard": {"size": ["(variable.size ?? 0.45) * (0.6 + variable.particle_age)", "(variable.size ?? 0.45) * (0.6 + variable.particle_age)"], "facing_camera_mode": "rotate_xyz", "uv": uv_cell(6)},
    "minecraft:particle_appearance_tinting": {"color": [f"{C}.r ?? 0.2", f"{C}.g ?? 0.1", f"{C}.b ?? 0.25", f"({C}.a ?? 0.85) * (1 - variable.particle_age / variable.particle_lifetime)"]},
})
# 9b. vapor do disparo (0.16.11): tiras finas que saem do cano na direção de variable.d*, freiam logo e somem
effect("fendas:jato_cano", "particles_blend", {
    **instant(6), **once,
    "minecraft:emitter_shape_point": {"offset": ["math.random(-0.04, 0.04)", "math.random(-0.04, 0.04)", "math.random(-0.04, 0.04)"],
                                      "direction": ["(variable.dx ?? 0) + math.random(-0.22, 0.22)", "(variable.dy ?? 0) + math.random(-0.18, 0.22)", "(variable.dz ?? 1) + math.random(-0.22, 0.22)"]},
    "minecraft:particle_initial_speed": "math.random(3.0, 6.0)",
    "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.2, 0.38)"},
    "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.8, 0], "linear_drag_coefficient": 7},
    "minecraft:particle_appearance_billboard": {"size": ["0.09 + variable.particle_age * 0.2", 0.022], "facing_camera_mode": "lookat_direction",
                                                "direction": {"mode": "derive_from_velocity", "min_speed_threshold": 0.01}, "uv": uv_cell(6)},
    "minecraft:particle_appearance_tinting": {"color": [f"{C}.r ?? 0.8", f"{C}.g ?? 0.8", f"{C}.b ?? 0.8", "0.55 * (1 - variable.particle_age / variable.particle_lifetime)"]},
})
# 9c. quadradinho de rastro de bala: parado, um pixel cheio do atlas
effect("fendas:grao", "particles_add", {
    **instant(1), **once,
    "minecraft:emitter_shape_point": {},
    "minecraft:particle_initial_speed": 0,
    "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life ?? 0.15"},
    "minecraft:particle_appearance_billboard": {"size": ["variable.size ?? 0.045", "variable.size ?? 0.045"], "facing_camera_mode": "rotate_xyz",
                                                "uv": {"texture_width": AW, "texture_height": AH, "uv": [cell(12)[0] + 7, cell(12)[1] + 7], "uv_size": [2, 2]}},
    "minecraft:particle_appearance_tinting": {"color": [f"{C}.r ?? 1", f"{C}.g ?? 0.7", f"{C}.b ?? 0.3", "1 - 0.6 * variable.particle_age / variable.particle_lifetime"]},
})
# 10. brasas (aura de fogo, Forma Bestial)
effect("fendas:embers", "particles_add", {
    **instant(3), **once,
    "minecraft:emitter_shape_sphere": {"radius": "variable.radius ?? 0.12"},
    "minecraft:particle_initial_speed": "math.random(0.2, 0.7)",
    "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.4, 0.9)"},
    "minecraft:particle_motion_dynamic": {"linear_acceleration": ["math.random(-0.5,0.5)", 1.8, "math.random(-0.5,0.5)"], "linear_drag_coefficient": 1.5},
    "minecraft:particle_appearance_billboard": bb("(variable.size ?? 0.07)", 12),
    "minecraft:particle_appearance_tinting": {"color": {"gradient": {"0.0": "#FFFFF0A0", "0.35": "#FFFFA030", "0.75": "#FFE04010", "1.0": "#00601008"}, "interpolant": "variable.particle_age / variable.particle_lifetime"}},
})
# 11-15. objetos caindo/rodopiando com textura (pena, folha, pétala, cristal, floco)
for ident, idx, grav, mat in [("fendas:feathers", 3, -0.6, "particles_alpha"), ("fendas:leaves", 4, -0.5, "particles_alpha"), ("fendas:petals", 5, -0.35, "particles_alpha"), ("fendas:shards", 7, -6, "particles_add"), ("fendas:flakes", 15, -0.3, "particles_add")]:
    effect(ident, mat, {
        **instant(10), **once,
        "minecraft:emitter_shape_sphere": {"radius": "variable.radius ?? 0.6", "direction": "outwards"},
        "minecraft:particle_initial_speed": "(variable.speed ?? 1.5) * math.random(0.4, 1.1)",
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-200, 200)"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.9, 1.8)" if grav > -1 else "math.random(0.4, 0.8)"},
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [f"math.sin(variable.particle_age * 300 + variable.particle_random_1 * 360) * 0.8", grav, 0], "linear_drag_coefficient": 2.2 if grav > -1 else 1.5},
        "minecraft:particle_appearance_billboard": {"size": ["(variable.size ?? 0.16)", "(variable.size ?? 0.16)"], "facing_camera_mode": "rotate_xyz", "uv": uv_cell(idx)},
        "minecraft:particle_appearance_tinting": COLOR_SOLID_FADE_LATE,
    })
# 16. raio (segmentos elétricos)
effect("fendas:bolt", "particles_add", {
    **instant(2), **once,
    "minecraft:emitter_shape_sphere": {"radius": 0.15},
    "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)"},
    "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.12, 0.25)"},
    "minecraft:particle_appearance_billboard": {"size": ["(variable.size ?? 0.28)", "(variable.size ?? 0.28)"], "facing_camera_mode": "rotate_xyz", "uv": uv_cell(11)},
    "minecraft:particle_appearance_tinting": COLOR,
})
# 17. alma/fantasma subindo (maldição)
effect("fendas:wisp", "particles_add", {
    **instant(3), **once,
    "minecraft:emitter_shape_sphere": {"radius": "variable.radius ?? 0.5"},
    "minecraft:particle_initial_speed": 0.4,
    "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.8, 1.4)"},
    "minecraft:particle_motion_dynamic": {"linear_acceleration": ["math.sin(variable.particle_age * 500) * 1.2", 1.2, "math.cos(variable.particle_age * 500) * 1.2"], "linear_drag_coefficient": 1.5},
    "minecraft:particle_appearance_billboard": bb("(variable.size ?? 0.3)", 14, "lookat_y"),
    "minecraft:particle_appearance_tinting": COLOR,
})
# 18. orbe grande (núcleo do projétil)
effect("fendas:orb", "particles_add", {
    **instant(1), **once,
    "minecraft:emitter_shape_point": {},
    "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": 300},
    "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life ?? 0.12"},
    "minecraft:particle_appearance_billboard": {"size": ["(variable.size ?? 0.35)", "(variable.size ?? 0.35)"], "facing_camera_mode": "rotate_xyz", "uv": uv_cell(13)},
    "minecraft:particle_appearance_tinting": {"color": [f"{C}.r ?? 1", f"{C}.g ?? 1", f"{C}.b ?? 1", f"{C}.a ?? 1"]},
})
# ------------------------------------------------------------------ marca da trava: asas douradas com rubi (folha própria)
# cinco quadros de 32 px, das asas fechadas às abertas; cores chapadas (nada de soma, que lava o dourado)
_CL, _OU, _SO, _PT = (255, 236, 170, 255), (226, 176, 74, 255), (138, 92, 34, 255), (24, 16, 22, 255)
_VE, _VC, _VS = (214, 42, 48, 255), (255, 128, 112, 255), (122, 16, 30, 255)


def _marca(abre):
    """`abre` = graus em que cada asa está girada para baixo no ombro (0 = aberta, o desenho aprovado)"""
    asa = Image.new("RGBA", (32, 32)); p = asa.load()
    for k in range(11):
        for t in range(3 if k < 8 else 2):
            x, y = 12 - k, 17 - k + t
            if 0 <= x and 0 <= y: p[x, y] = _CL if t == 0 else _OU if t == 1 else _SO
    for k in range(6):
        x, y = 11 - k, 21 - k
        p[x, y] = _OU; p[x, y + 1] = _SO
    if abre: asa = asa.rotate(abre, resample=Image.NEAREST, center=(12, 17))
    meia = asa.crop((0, 0, 16, 32))
    im = Image.new("RGBA", (32, 32))
    im.alpha_composite(meia, (0, 0)); im.alpha_composite(meia.transpose(Image.FLIP_LEFT_RIGHT), (15, 0)); p = im.load()
    for y in range(32):
        for x in range(32):
            d = abs(x - 15) + abs(y - 14)
            if d <= 5: p[x, y] = _VS if d > 4 and (x > 15 or y > 14) else _VC if (x < 15 and y <= 14 and d > 3) else _VE
    for k in range(6):
        for s in range(-(5 - k) // 2 + 0, (5 - k) // 2 + 1): p[15 + s, 22 + k] = _OU if s < 1 else _SO
    q = im.copy(); o = q.load()
    for y in range(32):
        for x in range(32):
            if p[x, y][3] == 0 and any(0 <= x + i < 32 and 0 <= y + j < 32 and p[x + i, y + j][3] for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))): o[x, y] = _PT
    return q


MARCA_ABRE = (78, 52, 26, -9, 0)   # fecha, abre, passa um pouco e assenta
folha_marca = Image.new("RGBA", (32 * len(MARCA_ABRE), 32))
for _i, _g in enumerate(MARCA_ABRE): folha_marca.alpha_composite(_marca(_g), (32 * _i, 0))
folha_marca.save(RP / "textures" / "particle" / "fendas_marca_trava.png")
(OUT / "marca_trava.json").write_text(json.dumps({"format_version": "1.10.0", "particle_effect": {
    "description": {"identifier": "fendas:marca_trava", "basic_render_parameters": {"material": "particles_alpha", "texture": "textures/particle/fendas_marca_trava"}},
    "components": {
        **instant(1), **once, "minecraft:emitter_rate_instant": {"num_particles": 1},
        "minecraft:emitter_shape_point": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": 0.1},
        "minecraft:particle_motion_parametric": {"relative_position": [f"(variable.{e} ?? 0) * variable.particle_age" for e in ("vx", "vy", "vz")]},
        # de frente para a câmera e sem giro
        "minecraft:particle_appearance_billboard": {"size": ["variable.size ?? 0.3", "variable.size ?? 0.3"], "facing_camera_mode": "lookat_xyz",
                                                    "uv": {"texture_width": 32 * len(MARCA_ABRE), "texture_height": 32, "uv": ["math.floor(variable.quadro ?? 4) * 32", 0], "uv_size": [32, 32]}},
    }}}, indent=1))

# 19. arco de corte (combos de golpes leves)
effect("fendas:slash", "particles_add", {
    **instant(1), **once,
    "minecraft:emitter_shape_point": {},
    "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": 0},
    "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life ?? 0.18"},
    "minecraft:particle_appearance_billboard": {"size": ["(variable.size ?? 0.4)", "(variable.size ?? 0.4)"], "facing_camera_mode": "rotate_xyz", "uv": uv_cell(16)},
    "minecraft:particle_appearance_tinting": COLOR,
})

# 20. rastro: ponto de brilho parado que some (seguro em qualquer versão; forma a fita do golpe)
effect("fendas:trail", "particles_add", {
    **instant(1), **once,
    "minecraft:emitter_shape_point": {},
    "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life ?? 0.22"},
    "minecraft:particle_appearance_billboard": bb("(variable.size ?? 0.2)", 0, "lookat_xyz"),
    "minecraft:particle_appearance_tinting": COLOR,
})
# 21. risco direcional (alinhado à direção variable.dx/dy/dz): fita do golpe e linhas de velocidade do dash
effect("fendas:streak", "particles_add", {
    **instant(1), **once,
    "minecraft:emitter_shape_point": {"direction": ["variable.dx ?? 1", "variable.dy ?? 0", "variable.dz ?? 0"]},
    "minecraft:particle_initial_speed": 0.6,
    "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life ?? 0.22"},
    "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 12},
    "minecraft:particle_appearance_billboard": {
        "size": ["(variable.radius ?? 0.5) * (1 - 0.5 * variable.particle_age / variable.particle_lifetime)", "(variable.size ?? 0.1) * (1 - 0.7 * variable.particle_age / variable.particle_lifetime)"],
        "facing_camera_mode": "lookat_direction",
        "direction": {"mode": "derive_from_velocity", "min_speed_threshold": 0.001},
        "uv": uv_cell(17),
    },
    "minecraft:particle_appearance_tinting": COLOR,
})

# 22. chama (aura de arma em fogo, magias de fogo) — flipbook de 4 quadros, sobe e apaga do branco à cor ao escuro
_t = "variable.particle_age / variable.particle_lifetime"
effect("fendas:flame", "particles_add", {
    **instant(1), **once,
    "minecraft:emitter_shape_sphere": {"radius": "variable.radius ?? 0.05", "direction": [0, 1, 0]},
    "minecraft:particle_initial_speed": "(variable.speed ?? 0.4) * math.random(0.6, 1.2)",
    "minecraft:particle_initial_spin": {"rotation": "math.random(-15, 15)"},
    "minecraft:particle_lifetime_expression": {"max_lifetime": "(variable.life ?? 0.45) * math.random(0.7, 1.2)"},
    "minecraft:particle_motion_dynamic": {"linear_acceleration": ["math.random(-0.4,0.4)", 2.2, "math.random(-0.4,0.4)"], "linear_drag_coefficient": 2.2},
    "minecraft:particle_appearance_billboard": {
        "size": [f"(variable.size ?? 0.25) * (0.7 + 0.6 * {_t}) * (1 - 0.55 * {_t})", f"(variable.size ?? 0.25) * 1.3 * (0.7 + 0.6 * {_t}) * (1 - 0.4 * {_t})"],
        "facing_camera_mode": "lookat_y",
        "uv": {"texture_width": AW, "texture_height": AH, "flipbook": {"base_UV": list(cell(18)), "size_UV": [16, 16], "step_UV": [16, 0], "frames_per_second": 12, "max_frame": 4, "stretch_to_lifetime": True, "loop": False}}},
    "minecraft:particle_appearance_tinting": {"color": [
        f"({C}.r ?? 1) + (1 - ({C}.r ?? 1)) * math.pow(1 - {_t}, 5) * 0.8", f"(({C}.g ?? 0.5) + (1 - ({C}.g ?? 0.5)) * math.pow(1 - {_t}, 5) * 0.8) * (1 - 0.45 * {_t})",
        f"(({C}.b ?? 0.1) + (1 - ({C}.b ?? 0.1)) * math.pow(1 - {_t}, 5) * 0.8) * (1 - 0.6 * {_t})", f"({C}.a ?? 1) * math.min(1, (1 - {_t}) * 1.6)"]},
})
# 23. halo de brilho (luz em volta de mãos, orbes, impactos) — cresce um pouco e some
effect("fendas:glow", "particles_add", {
    **instant(1), **once,
    "minecraft:emitter_shape_point": {},
    "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life ?? 0.15"},
    "minecraft:particle_appearance_billboard": {"size": [f"(variable.size ?? 0.6) * (0.85 + 0.3 * {_t})", f"(variable.size ?? 0.6) * (0.85 + 0.3 * {_t})"], "facing_camera_mode": "rotate_xyz", "uv": uv_cell(0)},
    "minecraft:particle_appearance_tinting": {"color": [f"{C}.r ?? 1", f"{C}.g ?? 1", f"{C}.b ?? 1", f"({C}.a ?? 0.6) * (1 - {_t})"]},
})
# 24. energia convergindo (carregar magia): nasce numa esfera e corre para o centro
effect("fendas:converge", "particles_add", {
    "minecraft:emitter_rate_steady": {"spawn_rate": "variable.count ?? 40", "max_particles": 80},
    "minecraft:emitter_lifetime_once": {"active_time": "variable.life ?? 0.4"},
    "minecraft:emitter_shape_sphere": {"radius": "variable.radius ?? 1.4", "surface_only": True, "direction": "inwards"},
    "minecraft:particle_initial_speed": "(variable.radius ?? 1.4) / 0.28",
    "minecraft:particle_lifetime_expression": {"max_lifetime": 0.28},
    "minecraft:particle_appearance_billboard": {
        "size": ["(variable.size ?? 0.07) * 3", "(variable.size ?? 0.07)"], "facing_camera_mode": "lookat_direction",
        "direction": {"mode": "derive_from_velocity", "min_speed_threshold": 0.01}, "uv": uv_cell(17)},
    "minecraft:particle_appearance_tinting": {"color": [f"{C}.r ?? 1", f"{C}.g ?? 1", f"{C}.b ?? 1", f"({C}.a ?? 1) * math.min(1, {_t} * 3)"]},
})
# 25. selo vertical (círculo mágico em pé, virado para variable.dx/dy/dz) — sai na frente da mão ao lançar
effect("fendas:sigil", "particles_add", {
    **instant(1), **once,
    "minecraft:emitter_shape_point": {"direction": ["variable.dx ?? 0", "variable.dy ?? 0", "variable.dz ?? 1"]},
    "minecraft:particle_initial_speed": 0.05,
    "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": 220},
    "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 20},
    "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life ?? 0.45"},
    "minecraft:particle_appearance_billboard": {
        "size": [f"(variable.radius ?? 1.2) * math.min(1, {_t} * 5)", f"(variable.radius ?? 1.2) * math.min(1, {_t} * 5)"],
        "facing_camera_mode": "direction_z",
        "direction": {"mode": "derive_from_velocity", "min_speed_threshold": 0.0001},
        "uv": {"texture_width": AW, "texture_height": AH, "uv": [0, 64], "uv_size": [64, 64]}},
    "minecraft:particle_appearance_tinting": COLOR_SOLID_FADE_LATE,
})
# 26. cintilar (estrela que pisca — encantamentos de corte/sorte)
effect("fendas:twinkle", "particles_add", {
    **instant(1), **once,
    "minecraft:emitter_shape_sphere": {"radius": "variable.radius ?? 0.06"},
    "minecraft:particle_initial_spin": {"rotation": "math.random(0, 90)", "rotation_rate": 90},
    "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life ?? 0.35"},
    "minecraft:particle_appearance_billboard": {"size": [f"(variable.size ?? 0.18) * math.sin({_t} * 180)", f"(variable.size ?? 0.18) * math.sin({_t} * 180)"], "facing_camera_mode": "rotate_xyz", "uv": uv_cell(1)},
    "minecraft:particle_appearance_tinting": {"color": [f"{C}.r ?? 1", f"{C}.g ?? 1", f"{C}.b ?? 1", f"{C}.a ?? 1"]},
})
# 27. poeira estelar / brasa flutuante (ambiente em volta de armas encantadas): ponto pequeno que deriva e pisca
effect("fendas:drift", "particles_add", {
    **instant(1), **once,
    "minecraft:emitter_shape_sphere": {"radius": "variable.radius ?? 0.8"},
    "minecraft:particle_initial_speed": "(variable.speed ?? 0.25) * math.random(0.3, 1)",
    "minecraft:particle_lifetime_expression": {"max_lifetime": "(variable.life ?? 1.4) * math.random(0.6, 1.2)"},
    "minecraft:particle_motion_dynamic": {"linear_acceleration": ["math.sin(variable.particle_age * 200 + variable.particle_random_1 * 360) * 0.3", "variable.rise ?? 0.35", "math.cos(variable.particle_age * 200 + variable.particle_random_2 * 360) * 0.3"], "linear_drag_coefficient": 1.2},
    "minecraft:particle_appearance_billboard": {"size": ["(variable.size ?? 0.05)", "(variable.size ?? 0.05)"], "facing_camera_mode": "rotate_xyz", "uv": uv_cell(0)},
    "minecraft:particle_appearance_tinting": {"color": [f"{C}.r ?? 1", f"{C}.g ?? 1", f"{C}.b ?? 1", f"({C}.a ?? 1) * math.sin({_t} * 180) * (0.6 + 0.4 * math.sin(variable.particle_age * 1500 + variable.particle_random_3 * 360))"]},
})
# 28. névoa (gelo, sombra): mancha macia que se espalha devagar, mistura normal
effect("fendas:mist", "particles_blend", {
    **instant(1), **once,
    "minecraft:emitter_shape_sphere": {"radius": "variable.radius ?? 0.1", "direction": "outwards"},
    "minecraft:particle_initial_speed": "(variable.speed ?? 0.3) * math.random(0.5, 1)",
    "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-40, 40)"},
    "minecraft:particle_lifetime_expression": {"max_lifetime": "(variable.life ?? 0.9) * math.random(0.7, 1.2)"},
    "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -0.15, 0], "linear_drag_coefficient": 2.5},
    "minecraft:particle_appearance_billboard": {"size": [f"(variable.size ?? 0.35) * (0.5 + 1.2 * {_t})", f"(variable.size ?? 0.35) * (0.5 + 1.2 * {_t})"], "facing_camera_mode": "rotate_xyz", "uv": uv_cell(6)},
    "minecraft:particle_appearance_tinting": {"color": [f"{C}.r ?? 0.8", f"{C}.g ?? 0.95", f"{C}.b ?? 1", f"({C}.a ?? 0.5) * math.sin({_t} * 180)"]},
})

# v0.11 — 3 novos efeitos (docs/concept/skills_v2.md §0): fissura, corrente, feixe
# 29. rachadura (fissura "deitada" no chão, núcleo quente esvaindo pra cor do efeito)
effect("fendas:crack", "particles_add", {
    **instant(1), **once,
    "minecraft:emitter_shape_point": {"offset": [0, 0.03, 0]},
    "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life ?? 0.5"},
    "minecraft:particle_appearance_billboard": {
        "size": [f"(variable.radius ?? 1.2) * math.min(1, variable.particle_age * 10)", f"(variable.radius ?? 1.2) * math.min(1, variable.particle_age * 10)"],
        "facing_camera_mode": "emitter_transform_xz",
        "uv": uv_cell(22),
    },
    "minecraft:particle_appearance_tinting": {"color": [
        f"({C}.r ?? 1) + (1 - ({C}.r ?? 1)) * math.pow(1 - {_t}, 3) * 0.6", f"({C}.g ?? 1) + (1 - ({C}.g ?? 1)) * math.pow(1 - {_t}, 3) * 0.6",
        f"({C}.b ?? 1) + (1 - ({C}.b ?? 1)) * math.pow(1 - {_t}, 3) * 0.6", f"({C}.a ?? 1) * (1 - {_t})"]},
})
# 30. elo de corrente (chamado em sequência via line() pra formar a corrente toda)
effect("fendas:chain", "particles_add", {
    **instant(1), **once,
    "minecraft:emitter_shape_point": {},
    "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)"},
    "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life ?? 0.4"},
    "minecraft:particle_appearance_billboard": {"size": ["(variable.size ?? 0.22)", "(variable.size ?? 0.22)"], "facing_camera_mode": "lookat_xyz", "uv": uv_cell(23)},
    "minecraft:particle_appearance_tinting": COLOR_SOLID_FADE_LATE,
})
# 31. feixe sustentado (um único quad comprido, length = variable.radius, direção fixa via variable.dx/dy/dz)
effect("fendas:beam", "particles_add", {
    **instant(1), **once,
    "minecraft:emitter_shape_point": {},
    "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life ?? 0.15"},
    "minecraft:particle_appearance_billboard": {
        "size": ["(variable.radius ?? 3)", "(variable.size ?? 0.12)"],
        "facing_camera_mode": "lookat_direction",
        "direction": {"mode": "custom_direction", "custom_direction": ["variable.dx ?? 1", "variable.dy ?? 0", "variable.dz ?? 0"]},
        "uv": uv_cell(24),
    },
    "minecraft:particle_appearance_tinting": COLOR,
})

# ------------------------------------------------------------------ animações do jogador (conjuração)
def anim(length, bones):
    return {"animation_length": length, "bones": bones}
def kf(*pairs):
    return {f"{t:.2f}": v for t, v in pairs}
Z3 = [0, 0, 0]
anims = {
    # v0.6: conjurações com corpo e pernas (passo à frente, inclinação, braço de apoio)
    "animation.fendas.cast_forward": anim(0.6, {
        "rightArm": {"rotation": kf((0, [-100, 10, 0]), (0.08, [-125, 20, 0]), (0.16, [-92, -4, 0]), (0.36, [-90, -4, 0]), (0.6, Z3))},
        "leftArm": {"rotation": kf((0, [-70, -10, 0]), (0.08, [-20, -25, -20]), (0.36, [-15, -20, -25]), (0.6, Z3))},
        "body": {"rotation": kf((0, Z3), (0.08, [-6, 18, 0]), (0.16, [10, -16, 0]), (0.36, [8, -12, 0]), (0.6, Z3))},
        "head": {"rotation": kf((0, Z3), (0.16, [5, 10, 0]), (0.6, Z3))},
        "rightLeg": {"rotation": kf((0, Z3), (0.16, [22, 0, 3]), (0.4, [18, 0, 3]), (0.6, Z3))},
        "leftLeg": {"rotation": kf((0, Z3), (0.16, [-26, 0, -3]), (0.4, [-22, 0, -3]), (0.6, Z3))}}),
    "animation.fendas.cast_raise": anim(0.8, {
        "rightArm": {"rotation": kf((0, Z3), (0.22, [-175, 0, 22]), (0.55, [-170, 0, 26]), (0.8, Z3))},
        "leftArm": {"rotation": kf((0, Z3), (0.22, [-175, 0, -22]), (0.55, [-170, 0, -26]), (0.8, Z3))},
        "body": {"rotation": kf((0, Z3), (0.22, [-12, 0, 0]), (0.8, Z3))},
        "head": {"rotation": kf((0, Z3), (0.22, [-30, 0, 0]), (0.8, Z3))},
        "rightLeg": {"rotation": kf((0, Z3), (0.22, [-6, 0, 8]), (0.8, Z3))},
        "leftLeg": {"rotation": kf((0, Z3), (0.22, [-6, 0, -8]), (0.8, Z3))}}),
    # canalizar (0,45 s): mãos se juntam na frente do peito e sobem, corpo recua; termina pronto p/ cast_forward
    "animation.fendas.channel": anim(0.45, {
        "rightArm": {"rotation": kf((0, Z3), (0.15, [-70, 30, 0]), (0.45, [-100, 10, 0]))},
        "leftArm": {"rotation": kf((0, Z3), (0.15, [-70, -30, 0]), (0.45, [-70, -10, 0]))},
        "body": {"rotation": kf((0, Z3), (0.45, [-5, 8, 0]))},
        "head": {"rotation": kf((0, Z3), (0.45, [-6, 0, 0]))},
        "rightLeg": {"rotation": kf((0, Z3), (0.45, [8, 0, 6]))},
        "leftLeg": {"rotation": kf((0, Z3), (0.45, [-4, 0, -6]))}}),
    "animation.fendas.roar": anim(0.9, {
        "rightArm": {"rotation": kf((0, Z3), (0.15, [-20, 0, 75]), (0.65, [-25, 0, 80]), (0.9, Z3))},
        "leftArm": {"rotation": kf((0, Z3), (0.15, [-20, 0, -75]), (0.65, [-25, 0, -80]), (0.9, Z3))},
        "body": {"rotation": kf((0, Z3), (0.15, [-14, 0, 0]), (0.9, Z3))},
        "head": {"rotation": kf((0, Z3), (0.15, [-34, 0, 0]), (0.9, Z3))},
        "rightLeg": {"rotation": kf((0, Z3), (0.15, [0, 0, 12]), (0.9, Z3))},
        "leftLeg": {"rotation": kf((0, Z3), (0.15, [0, 0, -12]), (0.9, Z3))}}),
    "animation.fendas.slam": anim(0.7, {
        "rightArm": {"rotation": kf((0, Z3), (0.22, [-185, 0, 10]), (0.34, [-25, 0, 10]), (0.7, Z3))},
        "leftArm": {"rotation": kf((0, Z3), (0.22, [-185, 0, -10]), (0.34, [-25, 0, -10]), (0.7, Z3))},
        "body": {"rotation": kf((0, Z3), (0.22, [-12, 0, 0]), (0.34, [28, 0, 0]), (0.55, [24, 0, 0]), (0.7, Z3))},
        "rightLeg": {"rotation": kf((0, Z3), (0.34, [25, 0, 10]), (0.7, Z3))},
        "leftLeg": {"rotation": kf((0, Z3), (0.34, [-30, 0, -10]), (0.7, Z3))}}),
    "animation.fendas.palm": anim(0.5, {
        "rightArm": {"rotation": kf((0, Z3), (0.08, [-40, 35, 0]), (0.16, [-95, -10, 0]), (0.32, [-92, -8, 0]), (0.5, Z3))},
        "leftArm": {"rotation": kf((0, Z3), (0.16, [-20, -10, -20]), (0.5, Z3))},
        "body": {"rotation": kf((0, Z3), (0.08, [0, 30, 0]), (0.16, [8, -28, 0]), (0.5, Z3))},
        "rightLeg": {"rotation": kf((0, Z3), (0.16, [22, 0, 2]), (0.5, Z3))},
        "leftLeg": {"rotation": kf((0, Z3), (0.16, [-30, 0, -2]), (0.5, Z3))}}),
    "animation.fendas.volley": anim(0.65, {
        "leftArm": {"rotation": kf((0, Z3), (0.1, [-90, 15, 0]), (0.45, [-90, 15, 0]), (0.65, Z3))},
        "rightArm": {"rotation": kf((0, Z3), (0.1, [-90, -30, 0]), (0.3, [-85, -60, 0]), (0.35, [-90, -10, 0]), (0.65, Z3))},
        "body": {"rotation": kf((0, Z3), (0.1, [0, -20, 0]), (0.65, Z3))},
        "rightLeg": {"rotation": kf((0, Z3), (0.1, [15, 0, 4]), (0.65, Z3))},
        "leftLeg": {"rotation": kf((0, Z3), (0.1, [-18, 0, -4]), (0.65, Z3))}}),
    # v0.5: combo/finalizador/pesado por família de arma e movimentação
    # (dodge/dash/slide/mantle/parry) migraram para
    # scripts/gen_player_anims.py + RP/animations/fendas_player_acts.animation.json,
    # disparados via entity properties (ver combat/anim.ts). Os nomes antigos
    # (combo1/2/3, finisher, heavy, dodge, dash, slide, mantle) não são mais
    # gerados aqui — só as animações de conjuração abaixo continuam.
}

# ------------------------------------------------------------------ conjuração com peso (magia/conjuracao.ts)
# um clipe por força, com a duração igual ao tempo de magia/forcas.ts: nunca acelerar um clipe curto
def pose(rd, ld, corpo, cabeca=Z3, pd=Z3, pe=Z3, alto=0):
    return {"rightArm": rd, "leftArm": ld, "body": corpo, "head": cabeca, "rightLeg": pd, "leftLeg": pe, "root": [0, alto, 0]}
def clipe(quadros, treme=0, desde=0.0, laco="hold_on_last_frame"):
    """quadros = [(t, pose)]; `treme` = graus de tremor nos braços a partir de `desde` (a magia juntando força)"""
    dur = quadros[-1][0]
    def em(t, osso):
        for (t0, a), (t1, b) in zip(quadros, quadros[1:]):
            if t0 <= t <= t1:
                k = (t - t0) / (t1 - t0); k = k * k * (3 - 2 * k)
                return [round(x + (y - x) * k, 2) for x, y in zip(a[osso], b[osso])]
        return list(quadros[-1][1][osso])
    tempos = {round(t, 2) for t, _ in quadros}
    n = int(dur / .1 + .5)
    tempos |= {round(dur * i / max(1, n), 2) for i in range(n + 1)}
    out = {}
    for osso in quadros[0][1]:
        canal = "position" if osso == "root" else "rotation"
        faixa = {}
        for i, t in enumerate(sorted(tempos)):
            v = em(t, osso)
            if treme and t >= desde and t < dur - .01 and osso in ("rightArm", "leftArm"):
                s = 1 if i % 2 else -1
                v = [round(v[0] + s * treme, 2), v[1], round(v[2] - s * treme * .6 * (1 if osso == "rightArm" else -1), 2)]
            faixa[f"{t:.2f}"] = v
        out[osso] = {canal: faixa}
    return {"loop": laco, "animation_length": dur, "bones": out}

NADA = pose(Z3, Z3, Z3)
GUARDA = pose([-95, -38, 0], [-95, 38, 0], [6, 0, 0], [8, 0, 0], [8, 0, 5], [-10, 0, -5])
APONTA = pose([-118, 10, 6], [-55, -22, -14], [-6, 16, 0], [-4, -8, 0], [10, 0, 3], [-12, 0, -3])
JUNTA0 = pose([-55, -30, 0], [-55, 30, 0], [8, 0, 0], [10, 0, 0], [8, 0, 6], [-8, 0, -6])
JUNTA1 = pose([-108, -16, 0], [-108, 16, 0], [-9, 0, 0], [-10, 0, 0], [12, 0, 7], [-10, 0, -7])
ABRE = pose([-28, 0, 62], [-28, 0, -62], [8, 0, 0], [12, 0, 0], [6, 0, 10], [-6, 0, -10])
SOBE = pose([-165, 8, 30], [-150, -8, -34], [-13, 6, 0], [-24, 0, 0], [6, 0, 11], [-8, 0, -11], .8)
RECOLHE = pose([-48, -34, 0], [-48, 34, 0], [16, 0, 0], [16, 0, 0], [10, 0, 7], [-10, 0, -7], -.4)
LARGO = pose([-42, 10, 78], [-42, -10, -78], [-4, 0, 0], [-6, 0, 0], [4, 0, 9], [-4, 0, -9], 1.2)
ERGUE = pose([-176, 0, 10], [-112, -20, -60], [-15, 0, 0], [-28, 0, 0], [8, 0, 6], [-4, 0, -5], 3.6)
ARCO = pose([-196, -4, 6], [-138, -14, -52], [-24, 0, 0], [-38, 0, 0], [14, 0, 5], [-2, 0, -4], 6.0)

anims["animation.fendas.conj_barreira"] = clipe([(0, NADA), (.15, GUARDA), (.25, GUARDA)])
anims["animation.fendas.conj_rapida"] = clipe([(0, NADA), (.18, pose([-62, 18, 14], [-40, -20, -8], [-2, 10, 0])), (.4, APONTA)])
anims["animation.fendas.conj_media"] = clipe([(0, NADA), (.3, JUNTA0), (1.0, JUNTA1)], 3, .35)
anims["animation.fendas.conj_forte"] = clipe([(0, NADA), (.4, ABRE), (1.1, pose([-108, 6, 50], [-108, -6, -50], [-4, 0, 0], [-10, 0, 0], [6, 0, 11], [-7, 0, -11], .4)), (1.8, SOBE)], 3.5, .9)
anims["animation.fendas.conj_suprema"] = clipe([(0, NADA), (.45, RECOLHE), (1.2, LARGO), (2.1, ERGUE), (3.0, ARCO)], 3.5, 1.6)

VOLTA = NADA
anims["animation.fendas.solta_barreira"] = clipe([(0, GUARDA), (.1, pose([-82, 46, 26], [-82, -46, -26], [-6, 0, 0], [-4, 0, 0], [10, 0, 6], [-12, 0, -6])), (.3, pose([-80, 40, 24], [-80, -40, -24], [-4, 0, 0])), (.55, VOLTA)], laco=False)
anims["animation.fendas.solta_rapida"] = clipe([(0, APONTA), (.05, pose([-72, -2, 0], [-22, -20, -20], [-4, -6, 0], [0, 4, 0], [8, 0, 3], [-10, 0, -3])), (.11, pose([-94, -8, 0], [-12, -22, -26], [19, -24, 0], [2, 18, 0], [28, 0, 3], [-34, 0, -3])), (.33, pose([-90, -6, 0], [-16, -20, -24], [11, -15, 0], [3, 11, 0], [20, 0, 3], [-24, 0, -3])), (.55, VOLTA)], laco=False)
anims["animation.fendas.solta_media"] = clipe([(0, JUNTA1), (.06, pose([-66, -20, 0], [-66, 20, 0], [-9, 0, 0], [4, 0, 0], [8, 0, 4], [-10, 0, -4])), (.13, pose([-96, -8, 0], [-96, 8, 0], [27, 0, 0], [-12, 0, 0], [34, 0, 5], [-40, 0, -5])), (.36, pose([-90, -12, 0], [-90, 12, 0], [15, 0, 0], [-4, 0, 0], [23, 0, 4], [-27, 0, -4])), (.55, VOLTA)], laco=False)
anims["animation.fendas.solta_forte"] = clipe([(0, SOBE), (.07, pose([-188, -4, 14], [-188, 4, -14], [-16, 0, 0], [-14, 0, 0], [10, 0, 7], [-10, 0, -7])), (.17, pose([-54, -8, 16], [-54, 8, -16], [36, 0, 0], [-18, 0, 0], [36, 0, 10], [-42, 0, -10])), (.38, pose([-60, -8, 14], [-60, 8, -14], [27, 0, 0], [-10, 0, 0], [29, 0, 9], [-33, 0, -9])), (.55, VOLTA)], laco=False)
anims["animation.fendas.solta_suprema"] = clipe([(0, ARCO), (.1, pose([-212, -6, 6], [-160, -12, -44], [-30, 0, 0], [-40, 0, 0], [20, 0, 6], [6, 0, -6], 6.6)), (.24, pose([-34, -10, 16], [-30, 14, -48], [34, 0, 0], [-18, 0, 0], [30, 0, 10], [-38, 0, -10], -.6)), (.55, pose([-40, -10, 16], [-34, 12, -44], [28, 0, 0], [-14, 0, 0], [26, 0, 10], [-32, 0, -10])), (.8, VOLTA)], laco=False)

def laco(base, mexe, treme=2.5, dur=1.0, n=10):
    """pose sustentada em laço: `mexe` graus de vaivém do tronco e dos braços e um tremor curto"""
    out = {}
    for osso, v in base.items():
        canal = "position" if osso == "root" else "rotation"
        faixa = {}
        for i in range(n + 1):
            f = math.sin(i / n * math.tau)
            t = (1 if i % 2 else -1) if i not in (0, n) else 0
            q = list(v)
            if osso in ("rightArm", "leftArm"): q = [round(v[0] + f * mexe + t * treme, 2), v[1], v[2]]
            elif osso == "body": q = [round(v[0] + f * mexe * .5, 2), v[1], v[2]]
            faixa[f"{i * dur / n:.2f}"] = q
        out[osso] = {canal: faixa}
    return {"loop": True, "animation_length": dur, "bones": out}

# contínuas: cajado apontado (o olhar do jogo vira a cabeça)
anims["animation.fendas.conj_sopro"] = laco(pose([-86, -10, 0], [-78, 26, 0], [13, 0, 0], Z3, [18, 0, 5], [-22, 0, -5]), 2.5, 3.0)
anims["animation.fendas.conj_feixe"] = laco(pose([-94, 0, 0], [-72, 40, 0], [6, 16, 0], [0, -10, 0], [14, 0, 4], [-18, 0, -4]), 1.5, 1.2)
anims["animation.fendas.conj_arco"] = laco(pose([-104, -4, 8], [-48, -16, -58], [-8, 18, 0], [-4, -12, 0], [10, 0, 8], [-14, 0, -8]), 3.0, 4.5, .8)
anims["animation.fendas.conj_onda"] = laco(pose([-78, 12, 14], [-78, -12, -14], [14, 0, 0], Z3, [20, 0, 7], [-24, 0, -7]), 12.0, 1.0, 1.2)
anims["animation.fendas.conj_fim"] = clipe([(0, pose([-80, -6, 0], [-60, 14, 0], [8, 0, 0])), (.45, NADA)], laco=False)
anims["animation.fendas.conj_desfeita"] = clipe([(0, pose([-110, 0, 10], [-90, 0, -10], [0, 0, 0])), (.14, pose([-60, 30, 70], [-30, -20, -76], [-20, -8, 0], [22, 0, 8], [-10, 0, 4], [16, 0, -4])), (.34, pose([-28, 18, 44], [-12, -10, -48], [-12, -5, 0], [20, 0, 6], [-6, 0, 3], [10, 0, -3])), (.6, NADA)], laco=False)
# quem conjura com varinha balança o pulso: clipes próprios, com as mesmas durações
import varinha_corpo
varinha_corpo.acrescenta(anims)
# quem conjura com cajado usa o peso da haste: clipes próprios, com as mesmas durações
import cajado_corpo
cajado_corpo.acrescenta(anims)
(RP / "animations").mkdir(parents=True, exist_ok=True)
(RP / "animations" / "fendas_player.animation.json").write_text(json.dumps({"format_version": "1.8.0", "animations": anims}, indent=1))
print("partículas:", len(list(OUT.glob("*.json"))), "animações do jogador:", len(anims))
