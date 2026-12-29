#!/usr/bin/python3
"""Foice Lançada (0.16.2): a foice que voa girando é o MODELO DA ARMA, lido da geometria que o gen_armas.py acabou de gravar
(mesmas caixas, mesma textura, mesmo balanço da estrela e do sino). Uma entidade `fendas:vfx_foice_voa_<arma>` por foice.
Roda no build depois do gen_armas.py; um desenho novo na arma entra aqui sozinho."""
import copy
import json
import os
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ADDON = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else HERE.parent
RP, BP = ADDON / "RP", ADDON / "BP"
# a lista e a duração vivem no script (src/combat/foice_base.ts)
_TS = (ADDON / "src/combat/foice_base.ts").read_text()
FOICES = json.loads(re.search(r"export const FOICES = (\[.*?\]);", _TS)[1])
DURA = int(re.search(r"export const VOA_DURA = (\d+);", _TS)[1])
TOMBO = -52   # deitada de todo ela sumia de quina na altura dos olhos de quem arremessa
GIRO = 1440   # graus por segundo; o alto do cabo vai com o fio à frente


def grava(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=1) + "\n")


def ossos_da_arma(nome):
    """(osso das caixas, ossos presos nele), já com o meio da arma na origem"""
    g = json.loads((RP / f"models/entity/fendas_arma_{nome}.geo.json").read_text())["minecraft:geometry"][0]
    arma = next(b for b in g["bones"] if b["name"] == "arma")
    partes = [b for b in g["bones"] if b.get("parent") == "arma"]
    cubos = [c for b in [arma, *partes] for c in b.get("cubes", [])]
    meio = [arma["pivot"][0]] + [(min(c["origin"][k] for c in cubos) + max(c["origin"][k] + c["size"][k] for c in cubos)) / 2 for k in (1, 2)]
    tira = lambda v: [round(v[k] - meio[k], 4) for k in range(3)]

    def muda(b, pai):
        out = {"name": b["name"], "parent": pai, "pivot": tira(b["pivot"]), "cubes": copy.deepcopy(b.get("cubes", []))}
        for c in out["cubes"]:
            c["origin"] = tira(c["origin"])
            if "pivot" in c:
                c["pivot"] = tira(c["pivot"])
        return out
    deita = muda(arma, "gira")
    deita.update(name="deita", pivot=[0, 0, 0], rotation=[0, 0, 90])
    return g["description"], deita, [muda(b, "deita") for b in partes]


def main():
    molde = json.loads((BP / "entities/vfx_fio_aco.json").read_text())
    rcs, anims = {}, {
    }
    rc, rg = "controller.render.fendas_foice_voa", "controller.render.fendas_foice_voa_glow"
    rcs[rc] = {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}
    rcs[rg] = {"geometry": "Geometry.default", "materials": [{"*": "Material.glow"}], "textures": ["Texture.glow"]}
    for nome in FOICES:
        desc, deita, partes = ossos_da_arma(nome)
        n = f"foice_voa_{nome}"
        grava(RP / f"models/entity/fendas_vfx_{n}.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [{
            "description": {"identifier": f"geometry.fendas.vfx_{n}", "texture_width": desc["texture_width"], "texture_height": desc["texture_height"],
                            "visible_bounds_width": 8, "visible_bounds_height": 6, "visible_bounds_offset": [0, 0, 0]},
            "bones": [{"name": "raiz", "pivot": [0, 0, 0]}, {"name": "tomba", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [TOMBO, 0, 0]},
                      {"name": "gira", "parent": "tomba", "pivot": [0, 0, 0]}, deita, *partes]}]})
        bones = {"gira": {"rotation": [0, f"query.life_time * {GIRO}.0", 0]}}
        balanco = RP / f"animations/fendas_foice_{nome}.animation.json"
        if balanco.exists():
            bones.update(json.loads(balanco.read_text())["animations"][f"animation.fendas_foice.{nome}"]["bones"])
        anims[f"animation.fendas.vfx_{n}"] = {"loop": True, "animation_length": 10, "bones": bones}
        # a mesma textura da arma na mão, sem cópia
        mats, tex, usa = {"default": "entity_alphatest"}, {"default": f"textures/entity/armas/{nome}"}, [rc]
        if (RP / f"textures/entity/armas/{nome}_glow.png").exists():
            mats["glow"], tex["glow"] = "entity_emissive_alpha", f"textures/entity/armas/{nome}_glow"
            usa.append(rg)
        grava(RP / f"entity/vfx_{n}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
            "identifier": f"fendas:vfx_{n}", "materials": mats, "textures": tex, "geometry": {"default": f"geometry.fendas.vfx_{n}"},
            "animations": {"vive": f"animation.fendas.vfx_{n}"}, "scripts": {"scale": "query.property('fendas:tam')", "animate": ["vive"]}, "render_controllers": usa}}})
        e = copy.deepcopy(molde)
        e["minecraft:entity"]["description"]["identifier"] = f"fendas:vfx_{n}"
        e["minecraft:entity"]["components"]["minecraft:timer"]["time"] = DURA / 20 + 1
        grava(BP / f"entities/vfx_{n}.json", e)
    grava(RP / "render_controllers/fendas_foice_voa.rc.json", {"format_version": "1.10.0", "render_controllers": rcs})
    grava(RP / "animations/fendas_foice_voa.animation.json", {"format_version": "1.8.0", "animations": anims})
    print("gen_foice_voa:", len(FOICES), "foices")


if __name__ == "__main__":
    main()
