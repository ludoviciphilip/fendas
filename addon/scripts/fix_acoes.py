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
def encadeia(anims):
    """preparo -> golpe -> volta: reescreve os ângulos de cada clipe na forma mais próxima da última pose do anterior.
    O jogo mistura Euler número a número; duas formas da mesma pose nas pontas fazem o membro piscar na troca."""
    por = {k.rsplit(".", 1)[-1]: v for k, v in anims.items()}
    mud = 0
    for nome in [n for n in por if n.startswith(("attack", "cast"))]:
        suf = nome.split("_", 1)[1] if "_" in nome else ""
        fila = [por.get("windup" + ("_" + suf if suf else "")), por[nome], por.get("recovery" + ("_" + suf if suf else ""))]
        ult = {}
        for clip in filter(None, fila):
            for osso, ch in clip.get("bones", {}).items():
                rot = ch.get("rotation")
                if not isinstance(rot, dict): continue
                for t in sorted(rot, key=float):
                    try: v = [float(q) for q in rot[t]]
                    except (TypeError, ValueError): break  # molang ou chave pre/post: não mexe
                    if osso in ult:
                        a = ult[osso]
                        op = [[b + 360 * round((r - b) / 360) for b, r in zip(c, a)] for c in (v, [v[0] + 180, 180 - v[1], v[2] + 180])]
                        n = min(op, key=lambda c: (round(sum(abs(p - q) for p, q in zip(c, a)), 2), c is not op[0]))
                        if max(abs(p - q) for p, q in zip(n, v)) > .01:
                            rot[t] = [round(q, 3) for q in n]; mud += 1
                        v = n
                    ult[osso] = v
        # a volta tem de terminar perto de zero, a forma da pose parada: troca de forma num quadro só (pre/post), sem interpolar
        for osso, ch in (fila[2] or {}).get("bones", {}).items():
            rot = ch.get("rotation")
            if not isinstance(rot, dict) or not all(isinstance(v, list) for v in rot.values()): continue
            ts = sorted(rot, key=float); alvo, novo = [0, 0, 0], {}
            for t in reversed(ts):
                v = [float(q) for q in rot[t]]
                op = [[b + 360 * round((r - b) / 360) for b, r in zip(c, alvo)] for c in (v, [v[0] + 180, 180 - v[1], v[2] + 180])]
                alvo = novo[t] = min(op, key=lambda c: sum(abs(p - q) for p, q in zip(c, alvo)))
            if max(abs(p - float(q)) for p, q in zip(novo[ts[-1]], rot[ts[-1]])) < 1: continue
            corte = next((t for t in ts if float(t) >= .12), ts[-1])
            for t in ts:
                if float(t) > float(corte): rot[t] = [round(q, 3) for q in novo[t]]
            rot[corte] = {"pre": rot[corte], "post": [round(q, 3) for q in novo[corte]]}; mud += 1
    return mud


for f, ids in segura.items():
    d = load(f)
    n = encadeia(d["animations"])
    if n: print("ângulos encadeados:", f.stem, n)
    for i in ids:
        # a corrida no jogo é mais rápida que a passada do clipe (~9,5 blocos/s): acelera o galope para as patas não deslizarem
        if i.endswith(".charge"): d["animations"][i]["anim_time_update"] = "query.anim_time + query.delta_time * 1.15"
        if d["animations"][i].get("loop") is not True: d["animations"][i]["loop"] = "hold_on_last_frame"
    f.write_text(json.dumps(d, indent=1))
if erros: sys.exit("ANIMAÇÕES QUEBRADAS:\n" + "\n".join(erros))
print("ações ok:", sum(map(len, segura.values())), "clipes")
