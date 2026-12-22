#!/usr/bin/env python3
"""Folhas de revisao das bestas: concept, 4 angulos e poses-chave.
Uso: /usr/bin/python3 art/blockbench/build_bestas_sheets.py <id> [saida.png]"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
TOOL = Path.home() / "Projects/tools/blockbench-mcp-plugin"
TMP = Path(os.environ.get("TMPDIR", "/tmp")).parent / "scratch" / "tmp_bestas" / "root"
BG = (176, 176, 178)

CONCEPT = {"verme_dunas": ["turnaround/verme_dunas.webp", "ref_raw/enemy_dune_worm_1.webp"],
           "urso_musgo": ["ref_raw/enemy_moss_bear_1.webp"],
           "alcateia_sombra": ["ref_raw/enemy_shadow_wolf_1.webp"]}
POSES = {"verme_dunas": [("idle", 0), ("windup", .7917), ("attack", .125), ("recovery", .4167), ("move", .25),
                         ("death", .9)],
         "urso_musgo": [("idle", 0), ("windup", 1.0), ("attack", .125), ("attack", .25), ("move", .1667),
                        ("death", 1.0)],
         "alcateia_sombra": [("idle", 0), ("windup", .5), ("attack", .0417), ("attack", .125), ("move", .1667),
                             ("death", .6)]}


def anchored(stem):
    """copia com dois cubos transparentes nos extremos: mesma escala em todas as poses."""
    bb = json.loads((HERE / f"{stem}.bbmodel").read_text())
    for k, (lo, hi) in enumerate((((-.5, 0, -40), (.5, .01, -39.9)), ((-.5, 47, 30), (.5, 47.1, 30.1)))):
        bb["elements"].append({"uuid": f"00000000-0000-0000-0000-00000000000{k}", "name": f"anchor{k}",
                               "type": "cube", "origin": [0, 0, 0], "from": list(lo), "to": list(hi),
                               "box_uv": False,
                               "faces": {f: {"uv": [255, 255, 256, 256], "texture": 0}
                                         for f in ("north", "south", "east", "west", "up", "down")}})
    (TMP / f"{stem}_anc.bbmodel").write_text(json.dumps(bb))
    return f"{stem}_anc.bbmodel"


def render(file, view, clip=None, time=0.0, size=(520, 520)):
    args = {"file": file, "view": view, "orthographic": True, "transparent": True, "lighting": "flat", "width": size[0], "height": size[1]}
    if clip:
        args.update(clip=clip, time=time)
    r = subprocess.run([str(TOOL / "node_modules/.bin/bun"), "run", "headless/call.ts", "--root", str(TMP),
                        "bbmodel_render", json.dumps(args)], cwd=TOOL, capture_output=True, text=True, timeout=150)
    path = re.findall(r"(/[^\"\s]+\.png)", r.stdout)
    if not path:
        raise SystemExit(r.stdout[-2000:] + r.stderr[-2000:])
    img = Image.open(path[-1]).convert("RGBA")
    flat = Image.new("RGB", img.size, BG)
    flat.paste(img, mask=img.split()[3])
    return flat


def label(img, text):
    ImageDraw.Draw(img).text((6, 4), text, fill=(20, 20, 20))
    return img


def main(stem, out):
    TMP.mkdir(parents=True, exist_ok=True)
    (TMP / f"{stem}.bbmodel").write_text((HERE / f"{stem}.bbmodel").read_text())
    W = 1560
    rows = []
    refs = []
    for c in CONCEPT[stem]:
        im = Image.open(ROOT / "docs/concept" / c).convert("RGB")
        refs.append(im.resize((round(im.width * 440 / im.height), 440)))
    total = sum(r.width for r in refs)
    k = min(1.0, W / total)
    row = Image.new("RGB", (W, round(440 * k)), BG)
    x = 0
    for r in refs:
        r = r.resize((round(r.width * k), round(r.height * k)))
        row.paste(r, (x, 0))
        x += r.width
    rows.append(row)
    row = Image.new("RGB", (W, 390), BG)
    for i, v in enumerate(("front", "three-quarter", "right", "back")):
        row.paste(label(render(f"{stem}.bbmodel", v, size=(390, 390)), v), (i * 390, 0))
    rows.append(row)
    anc = anchored(stem)
    for view in ("right", "three-quarter"):
        row = Image.new("RGB", (W, 260), BG)
        for i, (clip, t) in enumerate(POSES[stem]):
            row.paste(label(render(anc, view, clip, t, (260, 260)), f"{clip} {t:.2f}s"), (i * 260, 0))
        rows.append(row)
    sheet = Image.new("RGB", (W, sum(r.height for r in rows) + 4 * len(rows)), (60, 60, 60))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height + 4
    sheet.save(out)
    print(out)


if __name__ == "__main__":
    stem = sys.argv[1]
    main(stem, sys.argv[2] if len(sys.argv) > 2 else str(HERE / "previews" / f"bestas_{stem}.png"))
