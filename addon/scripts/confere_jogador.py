#!/usr/bin/python3
"""Trava do build: o que o jogador usa tem de existir no pacote FINAL. O servidor não valida nada do pacote de recursos.
Uso: confere_jogador.py <RP> <BP>"""
import json, re, sys
from pathlib import Path
RP, BP = Path(sys.argv[1]), Path(sys.argv[2])
D = json.loads((RP / "entity/player.entity.json").read_text())["minecraft:client_entity"]["description"]
erros = []
rcs, geos, anims = {}, set(), set()
for f in (RP / "render_controllers").glob("*.json"): rcs.update(json.loads(f.read_text())["render_controllers"])
for f in (RP / "models").rglob("*.json"): geos.update(re.findall(r'"identifier": *"(geometry[^"]+)"', f.read_text()))
for f in (RP / "animations").glob("*.json"): anims.update(json.loads(f.read_text()).get("animations", {}))
usados = {next(iter(r)) if isinstance(r, dict) else r for r in D["render_controllers"]}
for p in ("elmo", "peito", "calca", "bota"):
    if f"controller.render.fendas_arm_{p}" not in usados: erros.append(f"jogador não desenha a peça {p}")
if "controller.render.fendas_cabelo" not in usados: erros.append("jogador não desenha o cabelo")
if "controller.render.fendas_lua" not in usados: erros.append("jogador não desenha a Lua da Viúva")
if "controller.render.fendas_rainha_lua" not in usados: erros.append("jogador não desenha a Lua da Rainha")
for r in sorted(u for u in usados if "fendas" in u):
    if r not in rcs: erros.append(f"falta {r}"); continue
    t = json.dumps(rcs[r])
    for tipo, chave in (("Geometry", "geometry"), ("Texture", "textures"), ("Material", "materials")):
        for n in set(re.findall(tipo + r"\.(\w+)", t)):
            if n not in D[chave]: erros.append(f"{r}: {tipo}.{n} não existe no jogador")
for n, g in D["geometry"].items():
    if "fendas" in g and g not in geos: erros.append(f"geometria {g} ({n})")
for n, t in D["textures"].items():
    if (n.startswith(("arm_", "cab_", "aur_")) or "fendas" in n) and not (RP / (t + ".png")).exists(): erros.append(f"textura {t}")
for n, a in D["animations"].items():
    if a.startswith("animation.fendas") and a not in anims: erros.append(f"animação {a}")
P = json.loads((BP / "entities/player.json").read_text())["minecraft:entity"]["description"]["properties"]
for q in set(re.findall(r"query\.property\('([^']+)'\)", json.dumps(D) + "".join(json.dumps(rcs[r]) for r in usados if r in rcs))):
    if not P.get(q, {}).get("client_sync"): erros.append(f"propriedade {q} não chega ao cliente")
saia = {a[:-5] for a in anims if a.startswith("animation.fendas.") and a.endswith("_saia")}
if len(saia) < 100 or saia - anims: erros.append(f"clipes de saia: {len(saia)}, órfãos {sorted(saia - anims)[:3]}")
# o HUD da conjuração em 1ª pessoa mora nos attachables dos cajados e selos (conj_aura.py)
rcs_todos = dict(rcs)
hud = 0
for f in sorted((RP / "attachables").glob("*.json")):
    d = json.loads(f.read_text())["minecraft:attachable"]["description"]
    if "cj" not in d.get("geometry", {}): continue
    hud += 1
    if d["geometry"]["cj"] not in geos: erros.append(f"{f.name}: geometria da conjuração")
    for n, t in d["textures"].items():
        if n.startswith("cj_") and not (RP / (t + ".png")).exists(): erros.append(f"{f.name}: textura {t}")
    for n, a in d["animations"].items():
        if n.startswith("cj_") and a not in anims: erros.append(f"{f.name}: animação {a}")
    if "controller.render.fendas_cj_hud" not in rcs_todos: erros.append("falta controller.render.fendas_cj_hud")
    for q in set(re.findall(r"q\.property\('([^']+)'\)", json.dumps(d["scripts"]))):
        if not P.get(q, {}).get("client_sync"): erros.append(f"{f.name}: propriedade {q} não chega ao cliente")
if hud < 9: erros.append(f"conjuração em 1ª pessoa só em {hud} catalisadores")
# efeitos longos no corpo (efeitos_camada.py)
for n in ("ossos", "hino", "pedrinhas", "forca", "amparo", "asas", "halo", "egide", "pressa"):
    if f"fendas_luz_ef_{n}" not in D["animations"] or f"controller.render.fendas_luz_ef_{n}" not in usados: erros.append(f"falta a camada do efeito: {n}")
# o Trinco no ombro (passaro_camada.py)
for n in ("lugar", "ombro", "grasna"):
    if f"fendas_luz_pas_{n}" not in D["animations"]: erros.append(f"falta a animação do Trinco no ombro: {n}")
for n in ("", "_glow"):
    if f"controller.render.fendas_luz_pas{n}" not in usados: erros.append(f"jogador não desenha o Trinco no ombro{n}")
# óleo: sem isto o jogo leva o pote à boca
if D["animations"].get("use_item_progress") != "animation.fendas_frasco.jogador_usa" or not any("fendas_oleo" in a for a in D["scripts"]["animate"] if isinstance(a, dict)):
    erros.append("jogador sem o gesto do óleo")
# barreiras: camada no corpo e, em 1ª pessoa, nos attachables dos catalisadores
for n in ("veu", "bolha", "arcana", "jura"):
    if f"fendas_luz_{n}" not in D["animations"]: erros.append(f"falta a camada da barreira: {n}")
br = 0
for f in sorted((RP / "attachables").glob("*.json")):
    d = json.loads(f.read_text())["minecraft:attachable"]["description"]
    if "br" not in d.get("geometry", {}): continue
    br += 1
    if d["geometry"]["br"] not in geos: erros.append(f"{f.name}: geometria da barreira")
    for n, t in d["textures"].items():
        if n.startswith("br_") and not (RP / (t + ".png")).exists(): erros.append(f"{f.name}: textura {t}")
    if d["animations"].get("br_anda") not in anims: erros.append(f"{f.name}: animação da barreira")
    for r in ("veu", "bolha", "arcana", "jura"):
        if f"controller.render.fendas_br_{r}" not in rcs_todos: erros.append(f"falta controller.render.fendas_br_{r}")
if br != hud: erros.append(f"barreira em 1ª pessoa em {br} de {hud} catalisadores")
# um canal ou tempo que o jogo não conhece faz ele recusar o arquivo inteiro, sem avisar (as formas ficaram paradas na 0.14.0)
for f in sorted((RP / "animations").glob("*.json")):
    for k, a in json.loads(f.read_text()).get("animations", {}).items():
        for o, canais in (a.get("bones") or {}).items():
            for c, v in canais.items():
                if c not in ("rotation", "position", "scale", "relative_to"): erros.append(f"{f.name}: {k}, osso {o}: canal {c!r}"); continue
                if not isinstance(v, dict) or c == "relative_to": continue
                try: t = [float(x) for x in v]
                except ValueError: erros.append(f"{f.name}: {k}, osso {o}: tempo inválido"); continue
                if t != sorted(set(t)): erros.append(f"{f.name}: {k}, osso {o}: tempos fora de ordem")
# artefatos: sem attachable o jogo volta a desenhar o ícone chapado na mão
for el in ("fogo", "gelo", "raio", "sombra"):
    f = RP / f"attachables/artefato_{el}.json"
    if not f.exists(): erros.append(f"falta o attachable do artefato {el}"); continue
    a = json.loads(f.read_text())["minecraft:attachable"]["description"]
    erros += [f"artefato {el}: geometria {g}" for g in a["geometry"].values() if g not in geos]
    erros += [f"artefato {el}: textura {t}" for t in a["textures"].values() if "artefatos" in t and not (RP / (t + ".png")).exists()]
    erros += [f"artefato {el}: animação {x}" for x in a["animations"].values() if x not in anims]
    erros += [f"artefato {el}: desenho {r}" for r in a["render_controllers"] if "fendas" in r and r not in rcs]
if erros: sys.exit("JOGADOR QUEBRADO:\n  " + "\n  ".join(erros))
print("jogador ok:", len(usados), "desenhos,", len(D["geometry"]), "geometrias")
