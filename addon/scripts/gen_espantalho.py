#!/usr/bin/env python3
"""Espantalho (Cinza da foice, classes/foice_cinzas.ts): entidade, modelo em caixas, textura e clipes.
Uma estaca com roupa de lavoura, saco de estopa na cabeça, palha nos punhos e uma foice velha. Sem loot, sem experiência, sem
empurrar ninguém; some sozinho por tempo mesmo que o script pare."""
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(os.environ.get("FENDAS_ADDON_ROOT", Path(__file__).resolve().parent.parent))
BP, RP = ROOT / "BP", ROOT / "RP"
NOME = "espantalho"
TW = TH = 128


def w(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")


hexa = lambda s: [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in s.split()]
# cada material: sombra, base, luz, fio
PAL = {
    "madeira": hexa("2c1d12 4a3320 6b4c2e 8a6a44"),
    "trapo": hexa("2b2620 463e34 625848 7d7260"),
    "remendo": hexa("3a1d1a 5c2e26 7c4234 96604a"),
    "estopa": hexa("5a4a30 8a7448 ab9460 c4b07c"),
    "palha": hexa("7a5c1e b08c30 d8b450 f0d87a"),
    "chapeu": hexa("1c1612 30261e 463828 5c4c36"),
    "ferro": hexa("33302e 57524e 7e7872 a8a29a"),
    "ferrugem": hexa("40251a 6a3a22 8e5430 a87048"),
}


class Atlas:
    def __init__(self):
        self.im = np.zeros((TH, TW, 4), np.uint8)
        self.x = self.y = self.alta = 0
        self.rng = np.random.default_rng(7)

    def lugar(self, lw, lh):
        if self.x + lw > TW:
            self.x, self.y, self.alta = 0, self.y + self.alta + 1, 0
        assert self.y + lh <= TH, "atlas cheio"
        p = (self.x, self.y)
        self.x += lw + 1
        self.alta = max(self.alta, lh)
        return p

    def face(self, mat, fw, fh, face, extra):
        """uma face: faixas planas de sombra e luz, com poucos fios; sem ruído fino"""
        fw, fh = max(1, fw), max(1, fh)
        px, py = self.lugar(fw, fh)
        s, b, l, f = PAL[mat]
        a = np.zeros((fh, fw, 4), np.uint8)
        a[..., 3] = 255
        base = {"up": l, "down": s}.get(face, b)
        a[..., :3] = base
        if face not in ("up", "down"):
            a[-max(1, fh // 5):, :, :3] = s
            if fw > 2:
                a[:, 0, :3] = s
                a[:, -1, :3] = s
            if fh > 3:
                a[0, :, :3] = l
        if mat in ("trapo", "estopa", "chapeu", "remendo"):
            for x in range(1, fw - 1, 3):                                   # dobras do pano
                y0 = int(self.rng.integers(0, max(1, fh // 2)))
                a[y0:y0 + max(2, fh // 2), x, :3] = s
        if mat == "palha":
            for x in range(fw):                                             # fios em pé
                a[:, x, :3] = (b, l, s, f)[int(self.rng.integers(0, 4))]
        if mat == "madeira":
            for x in range(0, fw, 2):
                a[:, x, :3] = s
        if extra:
            extra(a, face, self.rng)
        self.im[py:py + fh, px:px + fw] = a
        return {"uv": [px, py], "uv_size": [fw, fh]}


ATLAS = Atlas()


def cubo(origem, tam, mat, extra=None, pivo=None, giro=None):
    x, y, z = tam
    ix, iy, iz = (max(1, int(round(v))) for v in tam)
    tams = {"north": (ix, iy), "south": (ix, iy), "east": (iz, iy), "west": (iz, iy), "up": (ix, iz), "down": (ix, iz)}
    c = {"origin": list(origem), "size": [x, y, z], "uv": {f: ATLAS.face(mat, *t, f, extra) for f, t in tams.items()}}
    if giro:
        c["pivot"], c["rotation"] = list(pivo), list(giro)
    return c


def rasgado(a, face, rng):
    """barra em dentes: pixels vazios na bainha"""
    if face in ("up", "down"):
        a[..., 3] = 0 if face == "down" else 255
        return
    H, W = a.shape[:2]
    for x in range(W):
        n = int(rng.integers(0, max(2, H * 2 // 3)))
        if n:
            a[H - n:, x, 3] = 0


def rosto(a, face, rng):
    if face != "north":
        return
    escuro, fio = (24, 16, 10), (206, 180, 120)
    for cx in (2, 6):                                                        # olhos costurados em X
        for d in (-1, 0, 1):
            a[3 + d, cx + d - (1 if cx == 6 else 0) + (1 if cx == 2 else 0) - 1, :3] = escuro
            a[3 + d, cx - d - (1 if cx == 6 else 0) + (1 if cx == 2 else 0) - 1, :3] = escuro
    for x in range(1, 8):                                                    # boca em pontos
        a[6 + (x % 2), x, :3] = escuro
    a[0, :, :3] = fio


def costura(a, face, rng):
    if face != "north":
        return
    H, W = a.shape[:2]
    for y in range(1, H - 1, 2):
        a[y, W // 2, :3] = (168, 148, 104)


def ossos():
    return [
        {"name": "raiz", "pivot": [0, 0, 0]},
        {"name": "estaca", "parent": "raiz", "pivot": [0, 0, 0], "cubes": [cubo((-1, 0, 0), (2, 24, 2), "madeira")]},
        {"name": "corpo", "parent": "raiz", "pivot": [0, 12, 1], "cubes": [
            cubo((-5, 13, -2), (10, 11, 5), "trapo", costura),
            cubo((-3.5, 15, -2.3), (3, 4, 1), "remendo", pivo=(-2, 17, -2), giro=(0, 0, 9)),
            cubo((-5.4, 13.2, -2.4), (10.8, 2, 5.8), "madeira"),                  # corda na cintura
            cubo((-5, 7, -2.2), (10, 6, 0.6), "trapo", rasgado),
            cubo((-5, 8, 2.6), (10, 5, 0.6), "trapo", rasgado),
            cubo((-5.4, 8, -2), (0.6, 5, 4.4), "trapo", rasgado),
            cubo((4.8, 8, -2), (0.6, 5, 4.4), "trapo", rasgado),
            cubo((-12, 21, -0.5), (24, 2, 2), "madeira"),                          # travessa dos braços
            cubo((-11, 19.5, -1.5), (6, 4, 4), "trapo", pivo=(-5, 22, 0), giro=(0, 0, 6)),
            cubo((5, 19.5, -1.5), (6, 4, 4), "trapo", pivo=(5, 22, 0), giro=(0, 0, -4)),
            cubo((-13.6, 18.4, -1.4), (3, 5, 3.6), "palha", rasgado),
            cubo((10.6, 19, -1.4), (3, 5, 3.6), "palha", rasgado),
            cubo((-4.5, 22.8, -2.6), (9, 2.4, 6), "palha", rasgado),              # gola de palha
            cubo((-3, 9.5, -2.6), (2, 4, 0.6), "palha", rasgado),
            cubo((2, 8.5, -2.6), (2, 5, 0.6), "palha", rasgado),
        ]},
        {"name": "cabeca", "parent": "corpo", "pivot": [0, 24, 0.5], "rotation": [7, 0, -9], "cubes": [
            cubo((-4.5, 24.5, -4), (9, 8, 8), "estopa", rosto),
            cubo((-7, 31.5, -6.5), (14, 1, 13), "chapeu"),
            cubo((-4, 32.5, -3.5), (8, 3, 7), "chapeu"),
            cubo((-2.5, 35, -2), (5, 2, 5), "chapeu", pivo=(0, 35, 0), giro=(0, 0, -16)),
            cubo((-4.2, 32.4, -3.7), (8.4, 1, 7.4), "remendo"),
            cubo((-6, 28, -3), (1.6, 4, 6), "palha", rasgado),
            cubo((4.4, 27, -3), (1.6, 5, 6), "palha", rasgado),
        ]},
        # a foice velha, pendurada no braço: cabo torto, lâmina enferrujada com o fio gasto
        {"name": "foice", "parent": "corpo", "pivot": [11, 21, -2], "rotation": [0, 0, 8], "cubes": [
            cubo((10.6, 3, -2.4), (1.4, 30, 1.4), "madeira"),
            cubo((10.2, 31.5, -2.6), (2.2, 2.4, 1.8), "ferrugem"),
            cubo((4, 32.6, -2.2), (7, 2.2, 0.8), "ferro"),
            cubo((-1, 31.2, -2.2), (6, 2, 0.8), "ferrugem", pivo=(5, 33, -2), giro=(0, 0, 8)),
            cubo((-4.5, 28.6, -2.2), (5, 1.6, 0.8), "ferro", pivo=(0, 30, -2), giro=(0, 0, 30)),
            cubo((-5.8, 26.4, -2.2), (2.6, 1, 0.8), "ferrugem", pivo=(-3.5, 27.5, -2), giro=(0, 0, 55)),
        ]},
    ]


def main():
    bones = ossos()
    w(RP / f"models/entity/fendas_{NOME}.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [{"description": {
        "identifier": f"geometry.fendas.{NOME}", "texture_width": TW, "texture_height": TH,
        "visible_bounds_width": 3, "visible_bounds_height": 3.5, "visible_bounds_offset": [0, 1.4, 0]}, "bones": bones}]})
    (RP / "textures/entity").mkdir(parents=True, exist_ok=True)
    Image.fromarray(ATLAS.im).save(RP / f"textures/entity/{NOME}.png")
    w(RP / f"animations/{NOME}.animation.json", {"format_version": "1.8.0", "animations": {f"animation.fendas.{NOME}.vive": {
        "loop": True, "animation_length": 8, "bones": {
            # crava: cai de cima e assenta; depois balança no vento e estremece quando apanha
            "raiz": {"position": [0, "query.life_time < 0.2 ? 6.0 - query.life_time * 30.0 : 0.0", 0],
                     "rotation": ["query.hurt_time > 0 ? math.sin(query.hurt_time * 90.0) * 9.0 : 0.0", 0,
                                  "query.life_time < 0.6 ? math.sin(query.life_time * 900.0) * (0.6 - query.life_time) * 12.0 : 0.0"]},
            "corpo": {"rotation": [0, 0, "math.sin(query.life_time * 110.0) * 2.5"]},
            "cabeca": {"rotation": ["math.sin(query.life_time * 70.0) * 3.0", "math.sin(query.life_time * 45.0) * 7.0", 0]},
            "foice": {"rotation": [0, 0, "math.sin(query.life_time * 110.0 - 60.0) * 3.0"]},
        }}}})
    w(RP / f"render_controllers/{NOME}.rc.json", {"format_version": "1.8.0", "render_controllers": {
        f"controller.render.fendas_{NOME}": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}}})
    w(RP / f"entity/{NOME}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": f"fendas:{NOME}", "materials": {"default": "entity_alphatest"}, "textures": {"default": f"textures/entity/{NOME}"},
        "geometry": {"default": f"geometry.fendas.{NOME}"}, "animations": {"vive": f"animation.fendas.{NOME}.vive"},
        "scripts": {"animate": ["vive"]}, "render_controllers": [f"controller.render.fendas_{NOME}"]}}})
    w(BP / f"entities/{NOME}.json", {"format_version": "1.26.0", "minecraft:entity": {
        "description": {"identifier": f"fendas:{NOME}", "is_spawnable": False, "is_summonable": True, "is_experimental": False},
        "components": {
            "minecraft:health": {"value": 30, "max": 30},
            "minecraft:collision_box": {"width": 0.6, "height": 2.0},
            "minecraft:physics": {},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:fire_immune": {},
            "minecraft:nameable": {"allow_name_tag_renaming": False, "always_show": False},
            "minecraft:loot": {"table": "loot_tables/empty.json"},
            "minecraft:type_family": {"family": ["fendas_companheiro", "fendas_espantalho"]},
            # mesmo sem o script (servidor que caiu), não fica no mundo
            "minecraft:timer": {"looping": False, "time": 8, "time_down_event": {"event": "fendas:some"}},
        },
        "component_groups": {"fendas:some": {"minecraft:instant_despawn": {}}},
        "events": {"fendas:some": {"add": {"component_groups": ["fendas:some"]}}}}})
    print(f"espantalho: {sum(len(b.get('cubes', [])) for b in bones)} caixas")


if __name__ == "__main__":
    main()
