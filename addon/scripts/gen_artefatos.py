#!/usr/bin/python3
"""Artefatos flutuantes (art/artefatos): a forma de repouso desenhada no PRÓPRIO jogador, ao lado do ombro esquerdo, e os ícones dos itens.

A propriedade `fendas:artefato` (1 fogo, 2 gelo, 3 raio, 4 sombra) escolhe geometria e textura; `fendas:artefato_some` encolhe a
forma pequena enquanto a de ataque (entidade fendas:vfx_art_*, gen_vfx.py) está em cena. Roda no build.sh DEPOIS de gen_aura.py."""
import copy, json, os, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ADDON = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else AQUI.parent
BP, RP = ADDON / "BP", ADDON / "RP"
sys.path.append(str(AQUI.parent.parent / "art/artefatos"))
import comum as C
import icones

ELEMENTOS = ("fogo", "gelo", "raio", "sombra")   # ordem = número da propriedade
# +x = esquerda do jogador, +z = atrás. Centro da forma, em px do modelo
ONDE = (11.0, 30.0, 4.0)
ESCALA = {"fogo": .82, "gelo": .82, "raio": .82, "sombra": .72}
PREFIXO, RC = "fendas_art_", "controller.render.fendas_art"


def grava(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=1) + "\n")


def forma(el):
    """geometria, texturas e clipe `flutua` com os ossos renomeados (os clipes do jogador valem por nome) e presos à âncora"""
    d = C.carrega(el).repouso()
    cor, luz, uv, lado, _ = C.atlas(d, 256)
    geo = C.geometria(d, uv, lado, f"repouso_{el}")
    anc = f"art_{el}_ancora"
    nome = {o["name"]: f"art_{el}_{o['name']}" for o in d["ossos"]}
    soma = lambda v: [C.r2(a + b) for a, b in zip(v, ONDE)]
    ossos = [{"name": "root", "pivot": [0, 0, 0]}, {"name": anc, "parent": "root", "pivot": list(ONDE)}]
    for b in geo["minecraft:geometry"][0]["bones"]:
        b["name"] = nome[b["name"]]
        b["parent"] = nome[b["parent"].removeprefix(f"art_{el}_")] if b.get("parent") else anc
        b["pivot"] = soma(b["pivot"])
        for c in b.get("cubes", []):
            c["origin"] = soma(c["origin"])
            if "pivot" in c: c["pivot"] = soma(c["pivot"])
        ossos.append(b)
    g = geo["minecraft:geometry"][0]
    g["bones"] = ossos
    g["description"].update(visible_bounds_width=7, visible_bounds_height=6)
    clipe = copy.deepcopy(d["clipes"]["flutua"])
    clipe["bones"] = {nome[o]: v for o, v in clipe["bones"].items()}
    return geo, cor, luz, clipe


def pairar(el, k):
    """balanço de leve da âncora e o encolher de quando a forma vira ataque"""
    s = f"variable.fendas_art * {ESCALA[el]}"
    return {"loop": True, "bones": {f"art_{el}_ancora": {
        "position": [f"math.sin(query.life_time * 55.0 + {k * 40}) * 0.4", f"math.sin(query.life_time * 105.0) * 0.8", 0],
        # a câmera fica atrás: o olho vigia as costas do dono, senão só se veria a pedra
        **({"rotation": [0, "180.0 + math.sin(query.life_time * 40.0) * 32.0", 0]} if el == "sombra" else {}),
        "scale": [s, s, s]}}}


def main():
    ep = RP / "entity/player.entity.json"
    ent = json.loads(ep.read_text()); D = ent["minecraft:client_entity"]["description"]
    for k in ("geometry", "textures", "animations"):
        D[k] = {n: v for n, v in D[k].items() if not n.startswith(PREFIXO)}
    D["render_controllers"] = [r for r in D["render_controllers"] if not (next(iter(r)) if isinstance(r, dict) else r).startswith(RC)]
    S = D["scripts"]
    S["animate"] = [a for a in S["animate"] if not (isinstance(a, dict) and next(iter(a)).startswith(PREFIXO))]
    D["materials"]["fendas_art"] = "entity_alphatest"
    D["materials"]["fendas_luz"] = "entity_emissive_alpha"
    P = "query.property('fendas:artefato')"
    anims = {}
    TEX = RP / "textures/entity/artefatos"
    TEX.mkdir(parents=True, exist_ok=True)
    for k, el in enumerate(ELEMENTOS, 1):
        geo, cor, luz, clipe = forma(el)
        grava(RP / f"models/entity/artefatos/repouso_{el}.geo.json", geo)
        cor.save(TEX / f"{el}.png"); luz.save(TEX / f"{el}_luz.png")
        grava(TEX / f"{el}_luz.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": f"{el}_luz", "metalness_emissive_roughness": [0, 255, 255]}})
        D["geometry"][PREFIXO + el] = geo["minecraft:geometry"][0]["description"]["identifier"]
        D["textures"][PREFIXO + el] = f"textures/entity/artefatos/{el}"
        D["textures"][PREFIXO + el + "_luz"] = f"textures/entity/artefatos/{el}_luz"
        for nome, a in (("flutua", clipe), ("pairar", pairar(el, k))):
            anims[f"animation.fendas.art_{el}_{nome}"] = a
            D["animations"][f"{PREFIXO}{el}_{nome}"] = f"animation.fendas.art_{el}_{nome}"
            S["animate"].append({f"{PREFIXO}{el}_{nome}": f"!variable.is_first_person && {P} == {k}"})
        icones.ICONES[el]().save(RP / f"textures/items/artefato_{el}.png")

    S["pre_animation"] = [x for x in S.get("pre_animation", []) if "variable.fendas_art" not in x]
    # 0,2 s para sumir ou voltar
    S["pre_animation"].append("variable.fendas_art = math.clamp((variable.fendas_art ?? 1.0) + (query.property('fendas:artefato_some') ? -5.0 : 5.0) * query.delta_time, 0.0, 1.0);")

    # as mesmas condições das outras camadas (gen_aura.py)
    ver = f"!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && !query.is_invisible && query.is_alive && {P} > 0"
    i = f"math.clamp({P} - 1, 0, 3)"
    rcs = {}
    for suf, mat in (("", "fendas_art"), ("_luz", "fendas_luz")):
        rcs[RC + suf] = {"arrays": {"geometries": {"Array.g": [f"Geometry.{PREFIXO}{e}" for e in ELEMENTOS]},
                                    "textures": {"Array.t": [f"Texture.{PREFIXO}{e}{suf}" for e in ELEMENTOS]}},
                         "geometry": f"Array.g[{i}]", "materials": [{"*": f"Material.{mat}"}], "textures": [f"Array.t[{i}]"],
                         **({"ignore_lighting": True} if suf else {})}
        D["render_controllers"].append({RC + suf: ver})
    grava(RP / "render_controllers/fendas_artefatos.rc.json", {"format_version": "1.10.0", "render_controllers": rcs})
    grava(RP / "animations/fendas_artefatos.animation.json", {"format_version": "1.8.0", "animations": anims})
    ep.write_text(json.dumps(ent, indent=1))
    print("artefatos:", ", ".join(ELEMENTOS))


if __name__ == "__main__":
    main()
