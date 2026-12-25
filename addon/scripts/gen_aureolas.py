#!/usr/bin/python3
"""Luz das auréolas (0.13.44): duas rodas de raios em sentidos opostos e fagulhas em órbita atrás do disco do elmo. Tudo no cliente, sem
custo no servidor. Roda no build.sh DEPOIS de gen_cabelos.py. Conjunto novo com auréola: uma linha em AUREOLAS."""
import json, math, sys, warnings
from pathlib import Path
from PIL import Image

ADDON = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ADDON.parent / "art/armaduras"), str(ADDON.parent / "art/cabelos"), str(ADDON / "scripts")]
import kit
from gen_armaduras import NUMEROS, acende, w
from gen_cabelos import ABERTOS, DISCO

warnings.filterwarnings("ignore", category=DeprecationWarning)
RP = ADDON / "RP"
# id do elmo: centro y, z logo atrás do disco, raio do disco, cores do raio (raiz, meio, ponta)
AUREOLAS = {
    "catedral": (33.0, 5.8, 9.0, ("fffbe0", "ffd977", "d99a34")),
    "catedral_f": (30.2, 6.9, 8.6, ("fff0c8", "ff8a78", "c42a48")),
    "sol_morto": (30.8, 6.5, 9.6, ("fff0b0", "ffa030", "c44a10")),
    "sol_morto_f": (29.0, 6.4, 10.6, ("fff6c0", "ffb838", "d8601a")),
    "vidraca_2": (30.2, 6.2, 10.4, ("ffe6a0", "d08c2e", "c42c46")),
    "vidraca_2_f": (32.6, 6.7, 10.6, ("ffe6a0", "d08c2e", "c42c46")),
}
LADO = 96


def roda(raio, alcance, n, fase, cores):
    """raios finos de comprimentos alternados, com falhas perto da ponta; nada por dentro do disco"""
    im = Image.new("RGBA", (LADO, LADO)); esc = alcance / (LADO / 2); C = [kit.hexc(c) for c in cores]
    for y in range(LADO):
        for x in range(LADO):
            px, py = (x + .5 - LADO / 2) * esc, (LADO / 2 - y - .5) * esc; r, a = math.hypot(px, py), math.degrees(math.atan2(py, px)) - fase
            k = round(a / (360 / n)); fim = raio + (alcance - raio) * (1.0, .5, .78, .42)[k % 4]
            if not raio * .96 < r < fim: continue
            t = (r - raio) / (fim - raio); meia = .62 * (1 - max(0, t)) + .12
            if abs(r * math.sin(math.radians(a - k * 360 / n))) > meia: continue
            if t > .55 and kit.acaso("aur", x, y, n) < (t - .55) * 1.3: continue
            im.putpixel((x, y), C[0 if t < .22 else 1 if t < .62 else 2] + (255,))
    return im


def main():
    ep = RP / "entity/player.entity.json"; ent = json.loads(ep.read_text()); D = ent["minecraft:client_entity"]["description"]
    num = NUMEROS; rcs, an = {}, {}
    ver = "!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && !query.is_invisible"
    (RP / "textures/entity/aureolas").mkdir(parents=True, exist_ok=True)
    for i, (cy, z, raio, cores) in AUREOLAS.items():
        tam = [raio * 1.55, raio * 1.75]; at = Image.new("RGBA", (LADO * 2, LADO + 8))
        at.paste(roda(raio, tam[0], 24, 0, cores), (0, 0)); at.paste(roda(raio, tam[1], 16, 8, cores), (LADO, 0))
        for k, c in enumerate(cores): at.paste(kit.hexc(c) + (255,), (k * 8, LADO, k * 8 + 8, LADO + 8))
        at.save(RP / f"textures/entity/aureolas/{i}.png"); acende(RP / f"textures/entity/aureolas/{i}.png")
        def plano(k, dz):
            a = tam[k]; q = {"uv": [LADO * k, 0], "uv_size": [LADO, LADO]}
            return {"origin": [-a, cy - a, z + dz], "size": [2 * a, 2 * a, 0], "uv": {"north": q, "south": q}}
        fag = []
        for n in range(8):
            g = math.radians(n * 45 + (n % 3) * 9); r = raio * (1.12 + .16 * (n % 3)); l = (.7, .5, .9)[n % 3]; q = {"uv": [(n % 3) * 8 + 1, LADO + 1], "uv_size": [4, 4]}
            x, y = r * math.cos(g), cy + r * math.sin(g)
            fag.append({"origin": [round(x - l / 2, 2), round(y - l / 2, 2), round(z + .5 + .3 * (n % 2), 2)], "size": [l, l, l * .5], "pivot": [round(x, 2), round(y, 2), z + .6], "rotation": [0, 0, 45], "uv": {f: q for f in ("north", "south", "east", "west", "up", "down")}})
        ossos = [{"name": n, "pivot": kit.OSSOS[n][1], **({"parent": kit.OSSOS[n][0]} if kit.OSSOS[n][0] else {})} for n in ("root", "waist", "body", "head")]
        ossos += [{"name": "aur", "parent": "head", "pivot": [0, cy, z]}] + [{"name": n, "parent": "aur", "pivot": [0, cy, z], "cubes": c} for n, c in (("aur_a", [plano(0, .1)]), ("aur_b", [plano(1, .35)]), ("aur_c", fag))]
        w(RP / f"models/entity/aureolas/{i}.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": f"geometry.fendas.aur_{i}", "texture_width": LADO * 2, "texture_height": LADO + 8,
            "visible_bounds_width": 5, "visible_bounds_height": 5, "visible_bounds_offset": [0, 1.5, 0]}, "bones": ossos}]})
        D["geometry"][f"aur_{i}"] = f"geometry.fendas.aur_{i}"; D["textures"][f"aur_{i}"] = f"textures/entity/aureolas/{i}"; aqui = f"query.property('fendas:arm_elmo') == {num[i]}"
        rcs[f"controller.render.fendas_aur_{i}"] = {"geometry": f"Geometry.aur_{i}", "materials": [{"*": "Material.arm_luz"}], "textures": [f"Texture.aur_{i}"]}
        D["render_controllers"].append({f"controller.render.fendas_aur_{i}": f"{ver} && {aqui}"})
        recuo = f"(query.property('fendas:cabelo') > 0 ? {DISCO} : 0.0)" if i in ABERTOS else 0
        an[f"animation.fendas.aur_{i}"] = {"loop": True, "bones": {"aur": {"position": [0, 0, recuo]},
            "aur_a": {"rotation": [0, 0, "query.life_time * 12.0"], "scale": ["1.0 + math.sin(query.life_time * 110.0) * 0.05"] * 2 + [1.0]},
            "aur_b": {"rotation": [0, 0, "query.life_time * -8.0"], "scale": ["0.97 + math.sin(query.life_time * 80.0 + 120.0) * 0.07"] * 2 + [1.0]},
            "aur_c": {"rotation": [0, 0, "query.life_time * 34.0"], "scale": ["1.0 + math.sin(query.life_time * 150.0) * 0.08"] * 2 + [1.0]}}}
        D["animations"][f"fendas_aur_{i}"] = f"animation.fendas.aur_{i}"; D["scripts"]["animate"].append({f"fendas_aur_{i}": f"!variable.is_first_person && {aqui}"})
    w(RP / "render_controllers/fendas_aureolas.rc.json", {"format_version": "1.10.0", "render_controllers": rcs})
    w(RP / "animations/fendas_aureolas.animation.json", {"format_version": "1.8.0", "animations": an})
    (ADDON / "src/realm/aureolas_dados.ts").write_text(f"// Gerado por scripts/gen_aureolas.py. Não editar.\n/** números de fendas:arm_elmo com auréola: quem usa ilumina em volta */\nexport const AUREOLAS = new Set<number>({json.dumps(sorted(num[i] for i in AUREOLAS))});\n")
    ep.write_text(json.dumps(ent, indent=1)); print("auréolas:", ", ".join(AUREOLAS))


if __name__ == "__main__":
    main()
