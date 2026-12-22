#!/usr/bin/python3
"""Roda depois do bb_import.py. 1) golpes seguram a última pose (o controlador troca pelo valor de fendas:acao);
2) FALHA o build se um controlador usa animação que a entidade não declara (o jogo só ignora, sem erro no log)."""
import json, sys
from pathlib import Path

RP = Path(__file__).resolve().parent.parent / "RP"
load = lambda f: json.loads(f.read_text())
ctr, arq = {}, {}
for f in (RP / "animation_controllers").glob("*.json"):
    ctr.update(load(f)["animation_controllers"])
clipes = {}
for f in (RP / "animations").glob("*.json"):
    for k in load(f)["animations"]: clipes[k] = f
erros, segura = [], {}
for f in sorted((RP / "entity").glob("*.json")):
    d = load(f)["minecraft:client_entity"]["description"]; an = d.get("animations", {})
    for a in d.get("scripts", {}).get("animate", []):
        for k in a if isinstance(a, dict) else [a]:
            if k not in an: erros.append(f"{f.name}: animate usa {k}, não declarado")
    for apelido, c in an.items():
        if c not in ctr: 
            if d["identifier"].startswith("fendas:") and c.startswith("animation.fendas.") and c not in clipes: erros.append(f"{f.name}: clipe {c} não existe")
            continue
        for st in ctr[c]["states"].values():
            for q in st.get("animations", []):
                k = q if isinstance(q, str) else next(iter(q))
                if k not in an: erros.append(f"{f.name}: {c} usa {k}, não declarado")
                elif c.endswith(".acao") and an[k] in clipes: segura.setdefault(clipes[an[k]], set()).add(an[k])
for f, ids in segura.items():
    d = load(f)
    for i in ids:
        # a corrida no jogo é mais rápida que a passada do clipe (~9,5 blocos/s): acelera o galope para as patas não deslizarem
        if i.endswith(".charge"): d["animations"][i]["anim_time_update"] = "query.anim_time + query.delta_time * 1.15"
        if d["animations"][i].get("loop") is not True: d["animations"][i]["loop"] = "hold_on_last_frame"
    f.write_text(json.dumps(d, indent=1))
if erros: sys.exit("ANIMAÇÕES QUEBRADAS:\n" + "\n".join(erros))
print("ações ok:", sum(map(len, segura.values())), "clipes")
