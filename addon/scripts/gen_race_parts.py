#!/usr/bin/python3
"""v0.9.1 — OPÇÃO B (TESTE): peças de raça no modelo do jogador.
Uso: gen_race_parts.py <pasta_RP_destino>
Gera, na pasta dada (build/RPT no pacote de teste):
  models/entity/fendas_race_parts.geo.json   — geometria com os mesmos bones do humanoide (anima junto)
  textures/entity/fendas_race_parts.png      — paleta/arte das peças
  render_controllers/fendas_race.rc.json     — mostra só as peças da raça (query.property('fendas:race'))
  entity/player.entity.json                  — cópia do vanilla + o render controller acima
Raças (fendas:race = idx+1): 1 Herdeiro (nada), 2 Shadar, 3 Mudapele, 4 Feérico, 5 Ventano, 6 Forjado.
"""
import json, sys, pathlib, random
from PIL import Image, ImageDraw

DST = pathlib.Path(sys.argv[1])
ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
VANILLA = ROOT / "ref" / "vanilla_rp" / "entity" / "player.entity.json"

TW, TH = 64, 64
tex = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
dr = ImageDraw.Draw(tex)
SW = {}  # nome → (u, v, w, h)
slot = [0, 0]


def swatch(name, base, w=8, h=8, fn=None):
    """reserva um bloco de textura; fn(x,y,w,h)->rgba opcional (senão cor com leve ruído/sombra)"""
    u, v = slot
    if u + w > TW:
        u, v = 0, v + 8
    rng = random.Random(name)
    for y in range(h):
        for x in range(w):
            if fn:
                c = fn(x, y, w, h)
            else:
                f = 1.08 - 0.22 * (y / max(1, h - 1)) + rng.uniform(-0.05, 0.05)
                c = tuple(max(0, min(255, int(ch * f))) for ch in base[:3]) + (base[3] if len(base) > 3 else 255,)
            tex.putpixel((u + x, v + y), c)
    SW[name] = (u, v, w, h)
    slot[0], slot[1] = u + w, v
    return name


swatch("horn", (40, 32, 52))
swatch("horn_tip", (150, 90, 210))
swatch("antler", (150, 115, 80))
swatch("fur", (120, 85, 55))
swatch("skin_ear", (235, 200, 185))
swatch("wing", (0, 0, 0), 8, 8, lambda x, y, w, h: (255, 170, 230, int(150 * (1 - y / h) + 60)) if (x + y) % 5 else (255, 230, 250, 220))
swatch("feather", (240, 245, 255))
swatch("feather_tip", (90, 150, 220))
swatch("plate", (110, 115, 125))
swatch("plate_edge", (170, 150, 90))
swatch("core", (0, 0, 0), 8, 8, lambda x, y, w, h: (120, 240, 255, 255) if 2 <= x <= 5 and 2 <= y <= 5 else (60, 120, 150, 255))
swatch("shadow_cloth", (35, 20, 50))


def cube(origin, size, sw, rotation=None, pivot=None, inflate=0):
    u, v, w, h = SW[sw]
    face = {"uv": [u, v], "uv_size": [w, h]}
    c = {"origin": origin, "size": size, "uv": {f: dict(face) for f in ("north", "south", "east", "west", "up", "down")}}
    if rotation:
        c["rotation"] = rotation
        c["pivot"] = pivot or origin
    if inflate:
        c["inflate"] = inflate
    return c


bones = [
    {"name": "root", "pivot": [0, 0, 0]},
    {"name": "waist", "parent": "root", "pivot": [0, 12, 0]},
    {"name": "body", "parent": "waist", "pivot": [0, 24, 0]},
    {"name": "head", "parent": "body", "pivot": [0, 24, 0]},
    {"name": "rightArm", "parent": "body", "pivot": [-5, 22, 0]},
    {"name": "leftArm", "parent": "body", "pivot": [5, 22, 0]},
]
PARTS = {}  # raça → lista de bones


def part(race, name, parent, pivot, cubes):
    bn = f"{race}_{name}"
    bones.append({"name": bn, "parent": parent, "pivot": pivot, "cubes": cubes})
    PARTS.setdefault(race, []).append(bn)


# --- Shadar: chifres curvos para trás + gola de sombra
for s in (-1, 1):
    x = 2.2 * s
    part("shadar", f"horn{'L' if s > 0 else 'R'}", "head", [x, 32, 0], [
        cube([x - 0.5, 32, -0.5], [1, 3, 1], "horn", [-25, 0, 12 * s], [x, 32, 0]),
        cube([x - 0.5, 34.4, 0.8], [1, 2, 1], "horn", [-55, 0, 12 * s], [x, 34.5, 1.2]),
        cube([x - 0.4, 35.6, 2.4], [0.8, 1.2, 0.8], "horn_tip", [-80, 0, 12 * s], [x, 35.8, 2.6]),
    ])
part("shadar", "collar", "body", [0, 24, 0], [cube([-4.5, 22, -2.5], [9, 2.5, 5], "shadow_cloth", inflate=0.3)])

# --- Mudapele: galhada + cauda + tufos nas orelhas
for s in (-1, 1):
    x = 2.6 * s
    part("mudapele", f"antler{'L' if s > 0 else 'R'}", "head", [x, 32, 0], [
        cube([x - 0.5, 32, -0.5], [1, 4, 1], "antler", [-10, 0, 22 * s], [x, 32, 0]),
        cube([x + 0.6 * s - 0.5, 34, -0.5], [1, 1, 3], "antler", [0, 30 * s, 22 * s], [x, 34, 0]),
        cube([x + 1.4 * s - 0.5, 35.2, -0.5], [1, 3, 1], "antler", [-10, 0, 40 * s], [x + 1.4 * s, 35.2, 0]),
    ])
    part("mudapele", f"ear{'L' if s > 0 else 'R'}", "head", [4 * s, 30, 0], [cube([4 * s - (0 if s > 0 else 1.5), 29, -0.5], [1.5, 2.5, 1], "fur", [0, 0, -25 * s], [4 * s, 29, 0])])
part("mudapele", "tail", "body", [0, 13, 2], [
    cube([-1, 9, 2], [2, 5, 2], "fur", [35, 0, 0], [0, 13, 2]),
    cube([-0.75, 5.5, 4.2], [1.5, 3, 1.5], "fur", [55, 0, 0], [0, 9, 3]),
])

# --- Feérico: orelhas longas e pontudas + asinhas translúcidas
for s in (-1, 1):
    part("feerico", f"ear{'L' if s > 0 else 'R'}", "head", [4 * s, 28, 0], [
        cube([4 * s - (0 if s > 0 else 3.5), 27.5, -0.5], [3.5, 1.5, 1], "skin_ear", [0, -20 * s, 18 * s], [4 * s, 28, 0]),
    ])
    part("feerico", f"wing{'L' if s > 0 else 'R'}", "body", [1.5 * s, 21, 2], [
        cube([1.5 * s - (0 if s > 0 else 7), 14, 2.2], [7, 9, 0], "wing", [0, 25 * s, 8 * s], [1.5 * s, 21, 2.2]),
    ])

# --- Ventano: crista de penas + penas nos ombros
for i, (ang, h) in enumerate([(-30, 4), (-45, 5), (-60, 4)]):
    part("ventano", f"crest{i}", "head", [0, 32, 1 + i * 1.2], [
        cube([-0.5, 32, 1 + i * 1.2], [1, h, 0.5], "feather", [ang, 0, 0], [0, 32, 1 + i * 1.2]),
        cube([-0.5, 32 + h - 1, 1 + i * 1.2], [1, 1, 0.5], "feather_tip", [ang, 0, 0], [0, 32, 1 + i * 1.2]),
    ])
for s, arm in ((-1, "rightArm"), (1, "leftArm")):
    x = 5 * s
    part("ventano", f"pauldron{'L' if s > 0 else 'R'}", arm, [x, 22, 0], [
        cube([x - 2, 23.5, -2.5], [4, 1, 5], "feather", [0, 0, 18 * s], [x, 23.5, 0]),
        cube([x - 1.5, 22.6, -2.2], [3, 1, 4.4], "feather_tip", [0, 0, 30 * s], [x, 23, 0]),
    ])

# --- Forjado: ombreiras de metal, núcleo rúnico no peito, placa na testa
for s, arm in ((-1, "rightArm"), (1, "leftArm")):
    x = 5 * s
    part("forjado", f"shoulder{'L' if s > 0 else 'R'}", arm, [x, 22, 0], [
        cube([x + (0 if s > 0 else -1) - 2, 22, -3], [5, 2.5, 6], "plate", inflate=0.25),
        cube([x + (0 if s > 0 else -1) - 2, 24.3, -3], [5, 0.5, 6], "plate_edge", inflate=0.25),
    ])
part("forjado", "core", "body", [0, 20, -2], [cube([-1.5, 18.5, -2.7], [3, 3, 1], "core")])
part("forjado", "brow", "head", [0, 30, -4], [cube([-4, 29.5, -4.6], [8, 1.2, 1], "plate_edge")])

RACE_IDX = {"herdeiro": 1, "shadar": 2, "mudapele": 3, "feerico": 4, "ventano": 5, "forjado": 6}

geo = {"format_version": "1.12.0", "minecraft:geometry": [{
    "description": {"identifier": "geometry.fendas.race_parts", "texture_width": TW, "texture_height": TH,
                    "visible_bounds_width": 3, "visible_bounds_height": 3.5, "visible_bounds_offset": [0, 1.5, 0]},
    "bones": bones}]}
(DST / "models" / "entity").mkdir(parents=True, exist_ok=True)
(DST / "models" / "entity" / "fendas_race_parts.geo.json").write_text(json.dumps(geo, indent=1))
(DST / "textures" / "entity").mkdir(parents=True, exist_ok=True)
tex.save(DST / "textures" / "entity" / "fendas_race_parts.png")

vis = [{"*": False}]
for race, bns in PARTS.items():
    for bn in bns:
        vis.append({bn: f"query.property('fendas:race') == {RACE_IDX[race]}"})
rc = {"format_version": "1.10.0", "render_controllers": {"controller.render.fendas_race": {
    "geometry": "Geometry.fendas_race",
    "materials": [{"*": "Material.default"}, {"feerico_wing*": "Material.fendas_blend"}],
    "textures": ["Texture.fendas_race"],
    "part_visibility": vis,
}}}
(DST / "render_controllers").mkdir(parents=True, exist_ok=True)
(DST / "render_controllers" / "fendas_race.rc.json").write_text(json.dumps(rc, indent=1))

ent = json.loads(VANILLA.read_text())
desc = ent["minecraft:client_entity"]["description"]
desc["materials"]["fendas_blend"] = "entity_alphablend"
desc["textures"]["fendas_race"] = "textures/entity/fendas_race_parts"
desc["geometry"]["fendas_race"] = "geometry.fendas.race_parts"
desc["render_controllers"].append({"controller.render.fendas_race": "!variable.is_first_person && !query.is_spectator && !query.is_invisible"})
(DST / "entity").mkdir(parents=True, exist_ok=True)
_t = json.dumps(ent, indent=1)
_v = "v.melee_spear_equipped = query.equipped_item_any_tag('slot.weapon.mainhand', 'minecraft:is_spear');"
assert _t.count(_v) == 1
# v0.13.23: a pose de lança do Minecraft só entra ao segurar o botão direito; no resto valem as nossas
_t = _t.replace(_v, _v[:-1] + " && query.main_hand_item_use_duration > 0.0;")
(DST / "entity" / "player.entity.json").write_text(_t)
print("peças de raça:", {k: len(v) for k, v in PARTS.items()})
