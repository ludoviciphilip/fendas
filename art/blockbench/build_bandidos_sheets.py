#!/usr/bin/env python3
"""Folhas de revisão dos bandidos (um render por vez).

/usr/bin/python3 art/blockbench/build_bandidos_sheets.py [--quick] <id> [...]
--quick: só as vistas, na pasta temporária.
"""
import io
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TOOL = Path.home() / "Projects/tools/blockbench-mcp-plugin"
TMP = Path(os.environ.get("TMPDIR_BANDIDOS", "/home/luis/.hermes/cache/scratch/tmp_bandidos"))
CONCEPT = {"bandido_raso": "grunt", "bandido_arqueiro": "archer", "capitao_bandido": "captain"}
VIEWS = ("front", "three-quarter", "right", "left", "back")
POSES = {
    "bandido_raso": [("windup", .7), ("attack", 2 / 24), ("attack", .25), ("recovery", .2), ("hit", 2 / 24),
                     ("move", .2083), ("death", .6)],
    "bandido_arqueiro": [("windup", .25), ("windup", .5), ("windup", .8), ("attack", 2 / 24), ("recovery", .25),
                         ("move", .2083), ("death", .6)],
    "capitao_bandido": [("windup_spin", 1.0), ("attack_spin", 3 / 24), ("windup_charge", .8), ("attack_charge", 3 / 24),
                        ("enrage", .5), ("move", .1667), ("death", 1.2)],
}
BG = (150, 152, 156)


def render(mid, view, clip=None, time=0.0, size=480):
    args = {"file": f"blockbench/{mid}.bbmodel", "view": view, "orthographic": view != "three-quarter",
            "lighting": "flat", "width": size, "height": size}
    if clip:
        args.update(clip=clip, time=round(time, 4))
    r = subprocess.run([str(TOOL / "node_modules/.bin/bun"), "run", "headless/call.ts", "--root", str(ROOT),
                        "bbmodel_render", json.dumps(args)], cwd=TOOL, capture_output=True, text=True, timeout=150)
    hit = re.search(r"(/[^\"\s]+\.png)", r.stdout)
    if not hit:
        raise RuntimeError(r.stdout[-1500:] + r.stderr[-1500:])
    im = Image.open(hit.group(1)).convert("RGBA")
    flat = Image.new("RGBA", im.size, BG + (255,))
    corner = im.getpixel((0, 0))
    if corner[3] == 255:
        diff = ImageChops.difference(im.convert("RGB"), Image.new("RGB", im.size, corner[:3])).convert("L")
        im.putalpha(diff.point(lambda v: 255 if v > 3 else 0))
    flat.alpha_composite(im)
    return flat.convert("RGB")


def trim(im, h=600):
    """recorta no modelo e iguala a altura."""
    box = ImageChops.difference(im, Image.new("RGB", im.size, BG)).getbbox()
    im = im.crop((max(0, box[0] - 14), max(0, box[1] - 22), min(im.width, box[2] + 14), min(im.height, box[3] + 10)))
    return im.resize((round(im.width * h / im.height), h), Image.LANCZOS)


def label(im, text):
    ImageDraw.Draw(im).text((6, 4), text, fill=(10, 10, 10), font=ImageFont.load_default(14))
    return im


def row(images, width):
    h = images[0].height
    total = sum(i.width for i in images)
    out = Image.new("RGB", (total, h), BG)
    x = 0
    for i in images:
        out.paste(i, (x, 0))
        x += i.width
    if total != width:
        out = out.resize((width, round(h * width / total)), Image.LANCZOS)
    return out


def sheet(mid, quick):
    W = 1560
    concept = Image.open(HERE.parent.parent / "docs/concept/ref_raw" / f"enemy_bandit_{CONCEPT[mid]}_1.webp").convert("RGB")
    concept = concept.crop((60, 40, 1540, 860)) if mid != "capitao_bandido" else concept.crop((420, 40, 1240, 860))
    views = [label(trim(render(mid, v, size=640)), v) for v in VIEWS]
    if mid == "capitao_bandido":
        top = row([concept.resize((round(concept.width * 600 / concept.height), 600), Image.LANCZOS), views[0], views[1]], W)
        rows = [top, row(views[2:], W)]
    else:
        top = concept.resize((W, round(concept.height * W / concept.width)), Image.LANCZOS)
        rows = [top, row(views, W)]
    if not quick:
        cells = []
        for clip, t in POSES[mid]:
            cells.append(label(render(mid, "three-quarter", clip, t, 390), f"{clip} {t:.2f}s"))
            cells.append(label(render(mid, "right", clip, t, 390), f"{clip} lado"))
        for i in range(0, len(cells), 4):
            chunk = cells[i:i + 4]
            chunk += [Image.new("RGB", (390, 390), BG)] * (4 - len(chunk))
            rows.append(row(chunk, W))
    out = Image.new("RGB", (W, sum(r.height for r in rows)), BG)
    y = 0
    for r in rows:
        out.paste(r, (0, y))
        y += r.height
    path = (TMP / f"{mid}_quick.png") if quick else HERE / "previews" / f"{mid}_comparativo.png"
    out.save(path)
    print(path, out.size)


if __name__ == "__main__":
    quick = "--quick" in sys.argv
    for name in [a for a in sys.argv[1:] if not a.startswith("--")]:
        sheet(name, quick)
