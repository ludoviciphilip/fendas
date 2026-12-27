#!/usr/bin/python3
"""Fogo verde do coven (bloco fendas:luz_fogo_coven) e a iluminação própria (quatro partículas, world/coven.ts).
Roda no build.sh DEPOIS de gen_atmos.py e gen_feixe.py: acrescenta entradas ao que eles gravam.

O fogo é cenário: sem colisão, sem caixa de seleção, sem dano e sem espalhar. O nome começa em luz_ de propósito,
para mira, projétil e câmera o tratarem como vazio."""
import json, math, os
from pathlib import Path
from PIL import Image

from gen_abadia_luz import particula

ROOT = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else Path(__file__).resolve().parent.parent
BP, RP = ROOT / "BP", ROOT / "RP"
ID, TEX = "fendas:luz_fogo_coven", "fendas_fogo_coven"
L, QUADROS = 32, 8
VERDE_LUZ = "#7CFF8A"


def quadro(k):
    """três línguas de chama, miolo quase branco e borda verde escura; a volta fecha em QUADROS"""
    im = Image.new("RGBA", (L, L))
    f = 2 * math.pi * k / QUADROS
    linguas = ((15.5, 30, 6.5, 0.0), (7.5, 19, 4.6, 2.1), (24, 22, 4.8, 4.2))
    for x in range(L):
        for y in range(L):
            alto = L - y - .5                       # 0 no chão
            melhor = 0.0
            for cx, h, meia, fase in linguas:
                h2 = h * (.86 + .14 * math.sin(f + fase))
                if alto > h2:
                    continue
                t = alto / h2
                centro = cx + math.sin(f * 1 + fase + t * 5.5) * 2.3 * t
                larg = meia * (1 - t) ** .75 * (1.0 + .25 * math.sin(t * 9 - f + fase)) + .5
                d = abs(x + .5 - centro) / larg
                if d < 1:
                    melhor = max(melhor, (1 - d) * .65 + (1 - t) * .45)
            if melhor <= 0:
                continue
            cor = (236, 255, 222) if melhor > .82 else (178, 255, 170) if melhor > .58 else (104, 232, 128) if melhor > .34 else (48, 168, 92)
            im.putpixel((x, y), (*cor, 255))
    # fagulhas soltas acima das línguas
    for i in range(5):
        x = 4 + (i * 11 + 3) % 25
        y = (26 - ((k * 4 + i * 7) % 24)) % L
        if im.getpixel((x, y))[3] == 0:
            im.putpixel((x, y), (170, 255, 170, 255))
    return im


def tira():
    im = Image.new("RGBA", (L, L * QUADROS))
    for k in range(QUADROS):
        im.paste(quadro(k), (0, k * L))
    return im


def pinta(fn):
    im = Image.new("RGBA", (64, 64))
    for y in range(64):
        for x in range(64):
            cor, a = fn((x + .5) / 32 - 1, (y + .5) / 32 - 1)
            im.putpixel((x, y), (*cor, int(255 * max(0, min(1, a)))))
    return im


def halo():
    """clarão verde em volta do fogo"""
    return pinta(lambda u, v: ((188, 255, 184) if math.hypot(u, v) < .3 else (104, 240, 130), max(0, 1 - math.hypot(u, v)) ** 1.7))


def poca():
    """luz no chão: aro largo que morre antes da borda, mais fraca no miolo para não cobrir quem luta"""
    def f(u, v):
        r = math.hypot(u, v)
        return (96, 232, 128), max(0, 1 - r) ** .8 * (.55 + .45 * min(1, r / .5))
    return pinta(f)


def parede():
    """o fogo lambendo a pedra: forte embaixo (v = 1), some para cima e para os lados"""
    def f(u, v):
        alto = (v + 1) / 2
        veios = .82 + .18 * math.sin(u * 11 + math.sin(v * 4) * 1.7)
        return (110, 244, 134), max(0, 1 - abs(u) ** 1.7) * alto ** 1.4 * min(1, (1 - alto) * 8 + .15) * veios
    return pinta(f)


def ambar():
    return pinta(lambda u, v: ((255, 214, 140) if math.hypot(u, v) < .22 else (255, 158, 64), max(0, 1 - math.hypot(u, v)) ** 2.0))


FOLHA = (halo, poca, parede, ambar)
TEX_LUZ, LADO_LUZ = "textures/particle/fendas_coven_luz", (256, 64)
PARTICULAS = (("coven_brilho", {"facing_camera_mode": "rotate_xyz"}),
              ("coven_poca", {"facing_camera_mode": "emitter_transform_xz"}),
              ("coven_parede", {"facing_camera_mode": "direction_z", "direction": {"mode": "custom_direction", "custom_direction": ["variable.dx", 0, "variable.dz"]}}),
              ("coven_ambar", {"facing_camera_mode": "rotate_xyz"}))


def w(p, o):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(o, indent=1, ensure_ascii=False) + "\n")


def le(p, vazio):
    return json.loads(p.read_text()) if p.exists() else vazio


def geometria(ident, altura):
    """duas chapas cruzadas em diagonal"""
    face = {"uv": [0, 0], "uv_size": [16, 16]}
    cubos = [{"origin": [-8, 0, 0], "size": [16, altura, 0], "pivot": [0, 0, 0], "rotation": [0, g, 0], "uv": {"north": face, "south": face}} for g in (45, -45)]
    return {"description": {"identifier": ident, "texture_width": 16, "texture_height": 16, "visible_bounds_width": 3, "visible_bounds_height": 3,
                            "visible_bounds_offset": [0, 1, 0]}, "bones": [{"name": "fogo", "pivot": [0, 0, 0], "cubes": cubos}]}


def main():
    (RP / "textures/blocks").mkdir(parents=True, exist_ok=True)
    (RP / "textures/particle").mkdir(parents=True, exist_ok=True)
    tira().save(RP / f"textures/blocks/{TEX}.png")
    w(RP / f"textures/blocks/{TEX}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": TEX, "metalness_emissive_roughness": [0, 190, 255]}})

    tt = le(RP / "textures/terrain_texture.json", {"texture_data": {}})
    tt["texture_data"][TEX] = {"textures": f"textures/blocks/{TEX}"}
    w(RP / "textures/terrain_texture.json", tt)
    fb = [e for e in le(RP / "textures/flipbook_textures.json", []) if e["atlas_tile"] != TEX]
    fb.append({"flipbook_texture": f"textures/blocks/{TEX}", "atlas_tile": TEX, "ticks_per_frame": 3, "blend_frames": False})
    w(RP / "textures/flipbook_textures.json", fb)
    w(RP / "models/blocks/fogo_coven.geo.json", {"format_version": "1.21.0", "minecraft:geometry": [
        geometria("geometry.fendas.fogo_coven", 15), geometria("geometry.fendas.fogo_coven_alto", 29)]})
    w(BP / "blocks/fogo_coven.json", {"format_version": "1.26.0", "minecraft:block": {
        "description": {"identifier": ID, "menu_category": {"category": "none"}, "states": {"fendas:alto": [False, True]}},
        "components": {
            "minecraft:geometry": "geometry.fendas.fogo_coven",
            "minecraft:material_instances": {"*": {"texture": TEX, "render_method": "alpha_test", "ambient_occlusion": False, "face_dimming": False}},
            "minecraft:collision_box": False, "minecraft:selection_box": False,
            "minecraft:light_emission": 15, "minecraft:light_dampening": 0,
            "minecraft:destructible_by_mining": False, "minecraft:destructible_by_explosion": False},
        "permutations": [{"condition": "q.block_state('fendas:alto') == true", "components": {"minecraft:geometry": "geometry.fendas.fogo_coven_alto"}}]}})
    bj = le(RP / "blocks.json", {})
    bj[ID] = {"sound": "glass"}
    w(RP / "blocks.json", bj)
    ll = le(RP / "local_lighting/local_lighting.json", {"format_version": "1.21.120", "minecraft:local_light_settings": {}})
    ll["minecraft:local_light_settings"][ID] = {"light_color": VERDE_LUZ, "light_type": "static_light"}
    w(RP / "local_lighting/local_lighting.json", ll)

    # pares que se cruzam: a soma das duas não muda, então não pisca (mesma receita da Abadia)
    atlas = Image.new("RGBA", LADO_LUZ)
    for i, fn in enumerate(FOLHA):
        atlas.paste(fn(), (64 * i, 0))
    atlas.save(RP / f"{TEX_LUZ}.png")
    (RP / "particles").mkdir(parents=True, exist_ok=True)
    for i, (nome, extra) in enumerate(PARTICULAS):
        w(RP / f"particles/{nome}.json", particula(f"fendas:{nome}", [64 * i, 0], [64, 64], ["variable.rx", "variable.rz"], [1, 1, 1], extra, tex=TEX_LUZ, lado=LADO_LUZ))
    print("coven: fogo verde (bloco, textura, luz) e", len(PARTICULAS), "partículas de luz")


if __name__ == "__main__":
    main()
