#!/usr/bin/python3
"""Atmosfera (v0.11.14): luz colorida por bloco (Vibrant Visuals), neblina por povo e a névoa rasteira.
Roda no build.sh depois de gen_blocks.py e gen_particles.py.
- RP/local_lighting/local_lighting.json: cor da luz estática (recurso estável desde a 1.26.10; sem VV a luz fica branca)
- BP/blocks/luz_*.json: blocos invisíveis que só emitem luz colorida
- RP/fogs/vila_*.json: aplicadas por jogador com /fog push (src/world/atmosfera.ts)
- RP/particles/nevoa.json: bolsões grandes e lentos rente ao chão
"""
import copy, json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
BP, RP = ROOT / "BP", ROOT / "RP"


def w(p, o):
    p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(o, indent=1, ensure_ascii=False) + "\n")


TEAL, VIOLETA, AMBAR, FOGO, TURQUESA, FRIA, VERDE = "#1FD6D0", "#9A4DFF", "#FFB347", "#FF8A36", "#3FF0B8", "#A9D8FF", "#8BE86A"
LUZES = {"luz_teal": TEAL, "luz_violeta": VIOLETA, "luz_ambar": AMBAR, "luz_turquesa": TURQUESA, "luz_fria": FRIA, "luz_sino": AMBAR}
FRACAS = {"luz_sino": 11}                    # o sino da Abadia: brilho baixo, sem brigar com a rosácea
VANILLA = {
    TEAL: ["soul_lantern", "soul_torch", "soul_campfire", "soul_fire", "warped_fungus"],
    VIOLETA: ["amethyst_cluster", "large_amethyst_bud", "medium_amethyst_bud", "small_amethyst_bud", "crying_obsidian", "pearlescent_froglight"],
    FOGO: ["torch", "lantern", "campfire", "fire", "lava", "flowing_lava", "lit_furnace", "lit_blast_furnace", "lit_smoker", "jack_o_lantern", "lit_pumpkin", "magma"],
    AMBAR: ["glowstone", "shroomlight", "ochre_froglight", "lit_redstone_lamp"] + [p + "copper_bulb" for p in ("", "exposed_", "weathered_", "oxidized_", "waxed_", "waxed_exposed_", "waxed_weathered_", "waxed_oxidized_")],
    TURQUESA: ["glow_lichen", "sea_pickle", "verdant_froglight"],
    FRIA: ["sea_lantern", "end_rod", "beacon"],
}
ok = {i["name"] for i in json.loads((ROOT.parent / "ref/bedrock-samples/metadata/vanilladata_modules/mojang-blocks.json").read_text())["data_items"]}
loc = {}
for cor, ids in VANILLA.items():
    for i in ids:
        if "minecraft:" + i in ok: loc["minecraft:" + i] = {"light_color": cor, "light_type": "static_light"}
        else: print("ignorado (não existe):", i)
for i, cor in LUZES.items():
    loc["fendas:" + i] = {"light_color": cor, "light_type": "static_light"}
loc["fendas:feixe"] = loc["fendas:feixe_base"] = {"light_color": "#7A2BFF", "light_type": "static_light"}
loc["fendas:feixe_mar"] = loc["fendas:feixe_mar_base"] = {"light_color": "#2BE0D0", "light_type": "static_light"}
for _el, _cor in {"fogo": "#FF7A2A", "gelo": "#6FD6F0", "raio": "#9A4DFF", "sombra": "#6B52B0"}.items():
    loc[f"fendas:feixe_lp_{_el}_base"] = {"light_color": _cor, "light_type": "static_light"}
w(RP / "local_lighting/local_lighting.json", {"format_version": "1.21.120", "minecraft:local_light_settings": loc})

# ---- blocos de luz invisíveis ----
Image.new("RGBA", (16, 16), (0, 0, 0, 0)).save(RP / "textures/blocks/fendas_vazio.png")
tt = json.loads((RP / "textures/terrain_texture.json").read_text())
tt["texture_data"]["fendas_vazio"] = {"textures": "textures/blocks/fendas_vazio"}
w(RP / "textures/terrain_texture.json", tt)
bj = json.loads((RP / "blocks.json").read_text())
for i in LUZES:
    w(BP / f"blocks/{i}.json", {"format_version": "1.26.0", "minecraft:block": {
        "description": {"identifier": "fendas:" + i, "menu_category": {"category": "none"}},
        "components": {
            "minecraft:geometry": "minecraft:geometry.full_block",
            "minecraft:material_instances": {"*": {"texture": "fendas_vazio", "render_method": "alpha_test", "ambient_occlusion": False, "face_dimming": False}},
            "minecraft:collision_box": False, "minecraft:selection_box": False,
            "minecraft:light_emission": FRACAS.get(i, 15), "minecraft:light_dampening": 0, "minecraft:replaceable": {},
            "minecraft:destructible_by_mining": {"seconds_to_destroy": 0}, "minecraft:destructible_by_explosion": {"explosion_resistance": 0}}}})
    bj["fendas:" + i] = {"textures": "fendas_vazio", "sound": "glass"}
w(RP / "blocks.json", bj)

# ---- as máscaras do anfiteatro: blocos cheios que brilham na própria cor (world/anfiteatro.ts troca um pelo outro) ----
for nome, rgb, cor in (("riso", (255, 196, 58), "#FFC43A"), ("choro", (70, 150, 255), "#4696FF"), ("furia", (255, 98, 24), "#FF6218")):
    n = "mascara_" + nome
    img = Image.new("RGBA", (16, 16))
    for x in range(16):
        for y in range(16):
            k = 1 - .28 * (((x - 7.5) ** 2 + (y - 7.5) ** 2) ** .5 / 10.6)
            img.putpixel((x, y), tuple(max(0, min(255, int(c * k + 90 * (k - .72)))) for c in rgb) + (255,))
    img.save(RP / f"textures/blocks/fendas_{n}.png")
    w(RP / f"textures/blocks/fendas_{n}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": "fendas_" + n, "metalness_emissive_roughness": [0, 200, 255]}})
    tt["texture_data"]["fendas_" + n] = {"textures": "textures/blocks/fendas_" + n}
    w(BP / f"blocks/{n}.json", {"format_version": "1.26.0", "minecraft:block": {
        "description": {"identifier": "fendas:" + n, "menu_category": {"category": "none"}},
        "components": {
            "minecraft:geometry": "minecraft:geometry.full_block",
            "minecraft:material_instances": {"*": {"texture": "fendas_" + n, "render_method": "opaque", "ambient_occlusion": False, "face_dimming": False}},
            # luz curta: forte demais, lavava a pedra da própria máscara
            "minecraft:light_emission": 9,
            "minecraft:destructible_by_mining": False, "minecraft:destructible_by_explosion": False}}})
    bj["fendas:" + n] = {"textures": "fendas_" + n, "sound": "stone"}
    loc["fendas:" + n] = {"light_color": cor, "light_type": "static_light"}
w(RP / "textures/terrain_texture.json", tt)
w(RP / "blocks.json", bj)
w(RP / "local_lighting/local_lighting.json", {"format_version": "1.21.120", "minecraft:local_light_settings": loc})

# ---- neblinas: (cor, início, fim, densidade, espalhamento, absorção) ----
NEBLINA = {
    "shadar": ("#2A1C48", 8, 110, .075, [.30, .20, .55], [.20, .26, .08]),
    "feerico": ("#5E8F8A", 24, 170, .05, [.22, .42, .38], [.14, .05, .07]),
    "mudapele": ("#4E5A3C", 30, 190, .04, [.26, .28, .16], [.06, .05, .12]),
    "herdeiro": ("#C9A27C", 48, 260, .022, [.34, .25, .17], [.02, .05, .09]),
    "ventano": ("#B9D3E6", 40, 240, .03, [.34, .40, .48], [.07, .04, .02]),
    "forjado": ("#7A5A44", 26, 180, .045, [.34, .24, .16], [.08, .11, .14]),
    "castelo": ("#2B3444", 14, 130, .065, [.24, .29, .40], [.14, .11, .07]),
    "torre_mago": ("#3A2658", 18, 140, .06, [.32, .22, .52], [.13, .18, .06]),
    "forte": ("#6B6258", 34, 200, .035, [.30, .27, .23], [.07, .08, .10]),
    "cripta_neve": ("#7FA9C4", 16, 130, .06, [.34, .46, .56], [.12, .05, .03]),
    "templo_selva": ("#3E5E44", 16, 130, .06, [.22, .36, .24], [.10, .05, .11]),
    "mina_deserto": ("#D08A4A", 34, 210, .035, [.48, .30, .15], [.03, .08, .14]),
    "cripta_afundada": ("#1E3B3A", 10, 105, .075, [.18, .36, .34], [.17, .09, .10]),
    "acampamento": ("#4A4038", 30, 170, .035, [.30, .24, .18], [.08, .09, .12]),
    "academia": ("#2C3A66", 24, 170, .045, [.22, .28, .50], [.16, .12, .05]),
    "academia_ruina": ("#3B1F5E", 8, 90, .08, [.36, .18, .58], [.14, .24, .06]),
    "abadia": ("#26344E", 14, 125, .06, [.24, .32, .48], [.14, .10, .06]),
    "abadia_capela": ("#14505C", 8, 85, .075, [.16, .46, .52], [.20, .08, .06]),
    "casa_alquimica": ("#2E3A4A", 22, 150, .045, [.22, .34, .36], [.12, .08, .08]),
    "circulo_druida": ("#2F4250", 30, 180, .035, [.22, .36, .34], [.10, .06, .08]),
    "laboratorio": ("#2F3A38", 24, 160, .045, [.20, .34, .28], [.12, .08, .10]),
    "anfiteatro": ("#2C3852", 26, 170, .03, [.20, .27, .44], [.10, .08, .05]),
    "coven": ("#38245A", 16, 120, .055, [.30, .18, .52], [.14, .18, .06]),
    "coven_ritual": ("#46296C", 12, 100, .07, [.36, .20, .60], [.15, .21, .06]),
}
for n, (cor, a, b, dens, sc, ab) in NEBLINA.items():
    ar = {"fog_start": a, "fog_end": b, "fog_color": cor, "render_distance_type": "fixed"}
    w(RP / f"fogs/vila_{n}.json", {"format_version": "1.21.90", "minecraft:fog_settings": {
        "description": {"identifier": "fendas:vila_" + n},
        "distance": {"air": ar, "weather": ar},
        "volumetric": {"density": {"air": {"max_density": dens, "zero_density_height": 320.0, "max_density_height": 320.0}},
                       "media_coefficients": {"air": {"scattering": sc, "absorption": ab}},
                       "henyey_greenstein_g": {"air": {"henyey_greenstein_g": .45}}}}})

# ---- névoa rasteira ----
p = copy.deepcopy(json.loads((RP / "particles/mist.json").read_text())); e = p["particle_effect"]; c = e["components"]
e["description"]["identifier"] = "fendas:nevoa"
c.pop("minecraft:emitter_shape_sphere")
c["minecraft:emitter_shape_box"] = {"half_dimensions": ["variable.radius ?? 3", 0.3, "variable.radius ?? 3"], "direction": ["math.random(-1, 1)", 0.05, "math.random(-1, 1)"]}
c["minecraft:particle_initial_speed"] = "(variable.speed ?? 0.25) * math.random(0.5, 1)"
# faixa larga e baixa, sem giro: quadrada, uma baforada sozinha parecia uma bola
c.pop("minecraft:particle_initial_spin", None)
c["minecraft:particle_lifetime_expression"] = {"max_lifetime": "(variable.life ?? 7) * math.random(0.8, 1.2)"}
c["minecraft:particle_motion_dynamic"] = {}
t = "(variable.size ?? 1.6) * (0.8 + 0.5 * variable.particle_age / variable.particle_lifetime)"
c["minecraft:particle_appearance_billboard"]["size"] = [f"2.1 * {t}", f"0.55 * {t}"]
w(RP / "particles/nevoa.json", p)
print(len(loc), "luzes,", len(NEBLINA), "neblinas")
