#!/usr/bin/env python3
"""Mede o topo do desenho de cada criatura do mod (geometria x escala) e grava src/combat/alturas.ts, para a marca da trava
ficar acima da cabeça. Rodar depois de criar ou mudar um modelo, sobre um pacote já gerado:
    FENDAS_ADDON_ROOT=<pacote> /usr/bin/python3 scripts/gen_alturas.py <saida.ts>"""
import json, os, re, sys
from pathlib import Path
import numpy as np
from render_geo import rot_matrix

ADDON = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else Path(__file__).resolve().parent.parent
RP, BP = ADDON / "RP", ADDON / "BP"
FORA = re.compile(r"^fendas:(vfx_|vassoura_|bloco_|selo_)|player")


def le(p):
    t = re.sub(r'("(?:\\.|[^"\\])*")|//[^\n]*|/\*.*?\*/', lambda m: m[1] or "", p.read_text(), flags=re.S)
    return json.loads(t)


def topo(g):
    ossos = {b["name"]: b for b in g.get("bones", [])}
    R = lambda r: rot_matrix(-r[0], r[1], -r[2])
    alto = 0.0
    for b in ossos.values():
        for c in b.get("cubes", []):
            o, s = np.array(c["origin"], float), np.array(c["size"], float)
            v = np.array([o + s * (i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)])
            if c.get("rotation"):
                pv = np.array(c.get("pivot", o + s / 2), float)
                v = (v - pv) @ R(c["rotation"]).T + pv
            no = b
            while no:
                if no.get("rotation"):
                    pv = np.array(no.get("pivot", (0, 0, 0)), float)
                    v = (v - pv) @ R(no["rotation"]).T + pv
                no = ossos.get(no.get("parent"))
            alto = max(alto, float(v[:, 1].max()))
    return alto


def main(saida):
    geos = {}
    for p in (RP / "models").rglob("*.json"):
        for g in le(p).get("minecraft:geometry", []):
            geos[g["description"]["identifier"]] = g
    escala = {}
    for p in (BP / "entities").rglob("*.json"):
        e = le(p).get("minecraft:entity", {})
        escala[e.get("description", {}).get("identifier")] = e.get("components", {}).get("minecraft:scale", {}).get("value", 1.0)
    T = {}
    for p in (RP / "entity").rglob("*.json"):
        d = le(p)["minecraft:client_entity"]["description"]
        ident = d["identifier"]
        if FORA.search(ident) or not ident.startswith("fendas:"):
            continue
        k = d.get("scripts", {}).get("scale", 1.0)
        try:
            k = float(k)
        except ValueError:
            k = 1.0
        alto = max((topo(geos[n]) for n in d.get("geometry", {}).values() if n in geos), default=0.0)
        if alto > 0:
            T[ident] = round(alto / 16 * k * float(escala.get(ident, 1.0)), 2)
    linhas = "".join(f'  "{i}": {v},\n' for i, v in sorted(T.items()))
    Path(saida).write_text("// gerado por scripts/gen_alturas.py: topo do desenho de cada criatura do mod, em blocos\nexport const ALTURA_MOD: Record<string, number> = {\n" + linhas + "};\n")
    print(len(T), "criaturas")


if __name__ == "__main__":
    main(sys.argv[1])
