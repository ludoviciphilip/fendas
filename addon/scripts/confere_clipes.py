#!/usr/bin/env python3
"""Confere o formato dos clipes: o cliente recusa o arquivo inteiro, calado, e o modelo fica parado (Grimório, 0.15.47 a 0.15.54).
Instante de quadro sempre com ponto ("0.0", nunca "0") e valor de quadro sempre em lista.
Quadro linear com "post" precisa do "pre": sem ele o osso cai a zero e volta, e o golpe pisca (foice, 0.16.2). Uso: confere_clipes.py [pasta RP]"""
import json, sys
from pathlib import Path

RP = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "RP"
maus = []
for f in sorted((RP / "animations").glob("*.json")):
    for nome, an in json.loads(f.read_text()).get("animations", {}).items():
        for osso, canais in an.get("bones", {}).items():
            for canal, v in canais.items():
                if not isinstance(v, dict) or canal not in ("rotation", "position", "scale"): continue
                for t, q in v.items():
                    if t in ("pre", "post", "lerp_mode"): continue
                    if "." not in t: maus.append(f"{f.name}: {nome} {osso}.{canal}: instante {t!r} sem ponto")
                    if isinstance(q, dict) and ("pre" in q) != ("post" in q) and q.get("lerp_mode") != "catmullrom": maus.append(f"{f.name}: {nome} {osso}.{canal} em {t}: linear sem pre ou sem post")
                    if isinstance(q, dict) and "is_first_person" in json.dumps(q): maus.append(f"{f.name}: {nome} {osso}.{canal} em {t}: fórmula fora de lista simples (assa_formulas.py)")
                    if not isinstance(q, (list, dict)): maus.append(f"{f.name}: {nome} {osso}.{canal} em {t}: valor solto {q!r}")
if maus: sys.exit(f"clipes: {len(maus)} quadros que o cliente recusa\n " + "\n ".join(maus[:12]))
print("clipes ok")
