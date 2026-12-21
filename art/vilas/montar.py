"""Prévia da vila como o jogo monta (layout + mata): python3 art/vilas/montar.py mudapele"""
import importlib, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "addon/scripts"))
from vila_kit import Build, render, ROOT
from PIL import Image
race = sys.argv[1]
mod = importlib.import_module(race); L = json.loads((ROOT / f"art/vilas/{race}_layout.json").read_text())
B = {b.name: b for b in (f() for f in mod.TUDO)}; props = L["buildings"] + L["props"]
m = ROOT / f"art/vilas/{race}_mata.json"
if m.exists():
    mt = importlib.import_module(race + "_mata"); B |= {b.name: b for b in (mt.arvore("mudapele_arvore1", 11, 24), mt.arvore("mudapele_arvore2", 29, 20))}
    props += json.loads(m.read_text())["props"]
H = 50; v = Build(race, 2 * H, 40, 2 * H)
for x in range(2 * H):
    for z in range(2 * H): v.b[x, 4, z] = ("minecraft:grass_block", ())
import random; r = random.Random(1)
for p in L["paths"]:
    (x0, z0), (x1, z1) = p["from"], p["to"]; n = max(abs(x1 - x0), abs(z1 - z0), 1)
    for i in range(n + 1):
        for a in (0, 1):
            for c in (0, 1): v.b[H + round(x0 + (x1 - x0) * i / n) + a, 4, H + round(z0 + (z1 - z0) * i / n) + c] = (p["block"], ())
for p in props:
    w, d, g = mod.girar(B[p["id"]], p.get("facing", 0))
    for (x, y, z), c in g.items():
        k = (H + p["dx"] - w // 2 + x, 4 + p.get("dy", 0) + y, H + p["dz"] - d // 2 + z)
        if all(0 <= q < s for q, s in zip(k, v.size)): v.b[k] = c
im = render(v, 12, 30, 14, ground=False, bg=(40, 58, 66)); out = ROOT / f"art/vilas/previews/{race}_vila_mata.png"
im.resize((im.width * 2 // 3, im.height * 2 // 3), Image.LANCZOS).save(out); print(out, im.size)
