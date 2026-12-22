#!/usr/bin/env python3
"""Folhas de revisão dos chefes: concept ao lado de 4 ângulos e poses-chave.
Uso: /usr/bin/python3 art/blockbench/build_chefes_sheets.py <id> [--views] [--clip nome t,t,..] [-o saida.png]
Um render por vez (memória curta). Sem clareamento."""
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
TMP = Path.home() / ".hermes/cache/scratch/tmp_chefes/root"
BG = (150, 150, 156)
CONCEPT = {"devorador_selva": ("enemy_jungle_devourer_1", (150, 40, 1350, 900)),
           "guardiao_gelo": ("enemy_ice_guardian_1", (100, 40, 1450, 860)),
           "rei_sitiado": ("enemy_sieged_king_1", (380, 60, 1140, 860))}
POSES = {
    "devorador_selva": [("idle", 0), ("windup", .875), ("attack", .1667), ("recovery", .125), ("recovery", .625),
                        ("move", .25), ("death", 1.1)],
    "guardiao_gelo": [("idle", 0), ("windup_cone", .9583), ("attack_cone", .0833), ("recovery_cone", .5), ("move", .25),
                      ("death", .5), ("death", 1.3)],
    "rei_sitiado": [("windup_slash", .5833), ("attack_slash", .125), ("windup_summon", .9583), ("cast_summon", .25),
                    ("windup_shout", .9583), ("attack_shout", .5833), ("windup_charge", .9583),
                    ("attack_charge", .2083), ("recovery_slash", .1667), ("recovery_shout", .1667), ("enrage_phase2", .5),
                    ("enrage_phase3", .5), ("death", .75), ("death", 2.0)],
}
# caixa (largura, altura, profundidade) usada para todas as poses terem a mesma escala
ANCH = {"devorador_selva": (-36, 62, -52, 36), "guardiao_gelo": (-30, 66, -34, 30), "rei_sitiado": (-30, 66, -32, 30)}


def render(file, view, clip=None, time=0.0, size=(520, 520)):
    args = {"file": file, "view": view, "orthographic": True, "transparent": True, "lighting": "flat",
            "width": size[0], "height": size[1]}
    if clip:
        args.update(clip=clip, time=time)
    r = subprocess.run([str(TOOL / "node_modules/.bin/bun"), "run", "headless/call.ts", "--root", str(TMP),
                        "bbmodel_render", json.dumps(args)], cwd=TOOL, capture_output=True, text=True, timeout=150)
    path = re.findall(r"(/[^\"\s\\]+\.png)", r.stdout)
    if not path:
        raise SystemExit(r.stdout[-2000:] + r.stderr[-2000:])
    img = Image.open(path[-1]).convert("RGBA")
    flat = Image.new("RGB", img.size, BG)
    flat.paste(img, mask=img.split()[3])
    return flat


def label(img, text):
    ImageDraw.Draw(img).text((6, 4), text, fill=(10, 10, 10))
    return img


def anchored(stem):
    bb = json.loads((HERE / f"{stem}.bbmodel").read_text())
    x, top, z0, z1 = ANCH[stem]
    for k, (lo, hi) in enumerate((((x, 0, z0), (x + .1, .1, z0 + .1)), ((-x, top, z1), (-x + .1, top + .1, z1 + .1)))):
        bb["elements"].append({"uuid": f"00000000-0000-0000-0000-00000000000{k}", "name": f"anchor{k}", "type": "cube",
                               "origin": [0, 0, 0], "from": list(lo), "to": list(hi), "box_uv": False,
                               "faces": {f: {"uv": [255, 255, 256, 256], "texture": 0}
                                         for f in ("north", "south", "east", "west", "up", "down")}})
    (TMP / f"{stem}_anc.bbmodel").write_text(json.dumps(bb))
    return f"{stem}_anc.bbmodel"


def concept(stem, height):
    name, box = CONCEPT[stem]
    im = Image.open(ROOT / "docs/concept/ref_raw" / f"{name}.webp").convert("RGB").crop(box)
    return im.resize((round(im.width * height / im.height), height))


def stack(rows, W):
    sheet = Image.new("RGB", (W, sum(r.height for r in rows) + 4 * (len(rows) - 1)), (40, 40, 44))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height + 4
    return sheet


def views_row(stem, W, h, names=("front", "three-quarter", "right", "back")):
    row = Image.new("RGB", (W, h), BG)
    n = len(names)
    for i, v in enumerate(names):
        row.paste(label(render(f"{stem}.bbmodel", v, "idle", 0.0, size=(W // n, h)), v), (i * (W // n), 0))
    return row


def poses_rows(stem, view, poses, cell=222, per_row=7):
    anc = anchored(stem)
    rows = []
    for k in range(0, len(poses), per_row):
        row = Image.new("RGB", (cell * per_row, cell), BG)
        for i, (clip, t) in enumerate(poses[k:k + per_row]):
            row.paste(label(render(anc, view, clip, t, (cell, cell)), f"{clip} {t:.2f}"), (i * cell, 0))
        rows.append(row)
    return rows


def main(argv):
    stem = argv[0]
    TMP.mkdir(parents=True, exist_ok=True)
    (TMP / f"{stem}.bbmodel").write_text((HERE / f"{stem}.bbmodel").read_text())
    out = argv[argv.index("-o") + 1] if "-o" in argv else str(HERE / "previews" / f"chefes_{stem}.png")
    W = 1554
    if "--views" in argv:
        top = Image.new("RGB", (W, 500), BG)
        c = concept(stem, 500)
        top.paste(c, (0, 0))
        rest = W - c.width
        top.paste(render(f"{stem}.bbmodel", "three-quarter", "idle", 0.0, size=(rest, 500)), (c.width, 0))
        rows = [top, views_row(stem, W, 420, ("front", "right", "back"))]
    elif "--clip" in argv:
        i = argv.index("--clip")
        poses = [(argv[i + 1], float(t)) for t in argv[i + 2].split(",")]
        rows = poses_rows(stem, "right", poses) + poses_rows(stem, "three-quarter", poses)
    else:
        top = Image.new("RGB", (W, 440), BG)
        c = concept(stem, 440)
        top.paste(c, (0, 0))
        rest = W - c.width
        top.paste(label(render(f"{stem}.bbmodel", "three-quarter", "idle", 0.0, size=(rest, 440)), "three-quarter"), (c.width, 0))
        rows = [top, views_row(stem, W, 370, ("front", "right", "back"))]
        rows += poses_rows(stem, "three-quarter", POSES[stem])
    sheet = stack(rows, W)
    if sheet.height > 1400:
        k = 1400 / sheet.height
        sheet = sheet.resize((round(sheet.width * k), 1400))
    sheet.save(out)
    print(out, sheet.size)


if __name__ == "__main__":
    main(sys.argv[1:])
