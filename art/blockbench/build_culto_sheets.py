#!/usr/bin/env python3
"""Folhas do culto (um render por vez). Rodar: /usr/bin/python3 art/blockbench/build_culto_sheets.py [--quick] <id> [...]

--quick: só concept + vistas na pasta temporária. --poses <clip:quadro,...>: tira de poses na pasta temporária.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageChops

sys.dont_write_bytecode = True
os.environ.setdefault("TMPDIR_BANDIDOS", "/home/luis/.hermes/cache/scratch/tmp_culto")
import build_bandidos_sheets as S

HERE = Path(__file__).resolve().parent
TMP = Path("/home/luis/.hermes/cache/scratch/tmp_culto")
CONCEPT = {"cultista_iniciado": ("enemy_cult_initiate_1", (60, 40, 1040, 900)),
           "fanatico_adaga": ("enemy_dagger_fanatic_1", (60, 80, 1060, 850)),
           "cleriga_corrompida": ("enemy_cult_cleric_1", (480, 40, 1180, 780))}
POSES = {
    "cultista_iniciado": [("windup", 24), ("windup", 7), ("attack", 3), ("move", 6), ("death", 17)],
    "fanatico_adaga": [("windup", 12), ("attack", 2), ("recovery", 6), ("move", 4), ("death", 14)],
    "cleriga_corrompida": [("windup_spikes", 29), ("attack_spikes", 4), ("windup_summon", 36), ("cast_summon", 6),
                           ("windup_lance", 12), ("attack_lance", 2), ("float_idle", 18), ("death", 36)],
}
BG = S.BG


def render(mid, view, clip=None, time=0.0, size=480):
    """render com fundo transparente de verdade (recortar pela cor do canto furava panos escuros)."""
    args = {"file": f"blockbench/{mid}.bbmodel", "view": view, "orthographic": view != "three-quarter",
            "lighting": "flat", "width": size, "height": size, "transparent": True}
    if clip:
        args.update(clip=clip, time=round(time, 4))
    r = subprocess.run([str(S.TOOL / "node_modules/.bin/bun"), "run", "headless/call.ts", "--root", str(S.ROOT),
                        "bbmodel_render", json.dumps(args)], cwd=S.TOOL, capture_output=True, text=True, timeout=150)
    hit = re.search(r"(/[^\"\s]+\.png)", r.stdout)
    if not hit:
        raise RuntimeError(r.stdout[-1500:] + r.stderr[-1500:])
    flat = Image.new("RGBA", (size, size), BG + (255,))
    flat.alpha_composite(Image.open(hit.group(1)).convert("RGBA").resize((size, size)))
    return flat.convert("RGB")


S.render = render


def fit(im, w, h):
    k = min(w / im.width, h / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    out = Image.new("RGB", (w, h), BG)
    out.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    return out


def crop(im, pad=12):
    box = ImageChops.difference(im, Image.new("RGB", im.size, BG)).getbbox()
    return im.crop((max(0, box[0] - pad), max(0, box[1] - pad), min(im.width, box[2] + pad), min(im.height, box[3] + pad)))


def sheet(mid, quick):
    name, box = CONCEPT[mid]
    concept = Image.open(HERE.parent.parent / "docs/concept/ref_raw" / f"{name}.webp").convert("RGB").crop(box)
    W = 1560
    T = {v: crop(S.render(mid, v, size=640), 8) for v in ("front", "three-quarter", "right", "back")}

    def cell(im, w, h, text):
        return S.label(fit(im, w, h), text)

    head = S.render(mid, "front", size=1000)
    hb = crop(head, 0)
    head = hb.crop((int(hb.width * .5 - hb.height * .19), 0, int(hb.width * .5 + hb.height * .19), int(hb.height * .38)))
    rows = [[cell(concept, 760, 480, "concept"), cell(T["front"], 400, 480, "front"), cell(T["three-quarter"], 400, 480, "three-quarter")],
            [cell(T["right"], 390, 420, "side"), cell(T["back"], 390, 420, "back"), cell(head.resize((380, 380 * head.height // head.width), Image.NEAREST), 390, 420, "face")]]
    if not quick:
        cells = [cell(crop(S.render(mid, "three-quarter", c, f / 24, 520), 8), 390, 390, f"{c} q{f}") for c, f in POSES[mid]]
        rows[1].append(cells[0])
        rows.append(cells[1:5])
        if len(cells) > 5:
            extra = cells[5:]
            rows.append(extra)
    heights = [r[0].height for r in rows]
    if sum(heights) > 1400:  # folhas com mais poses: encolhe as linhas de pose
        k = (1400 - heights[0] - heights[1]) / sum(heights[2:])
        rows[2:] = [[fit(c, 390, int(c.height * k)) for c in r] for r in rows[2:]]
    out = Image.new("RGB", (W, sum(r[0].height for r in rows)), BG)
    y = 0
    for r in rows:
        x = 0
        for c in r:
            out.paste(c, (x, y))
            x += c.width
        y += r[0].height
    path = TMP / f"{mid}_quick.png" if quick else HERE / "previews" / f"{mid}_comparativo.png"
    out.save(path)
    print(path, out.size)


def strip(mid, spec, view):
    cells = []
    for item in spec.split(","):
        c, f = item.split(":")
        cells.append(S.label(S.render(mid, view, c, int(f) / 24, 390), f"{c} q{f}"))
    cols = 4
    out = Image.new("RGB", (cols * 390, ((len(cells) + cols - 1) // cols) * 390), BG)
    for i, c in enumerate(cells):
        out.paste(c, ((i % cols) * 390, (i // cols) * 390))
    path = TMP / f"{mid}_poses.png"
    out.save(path)
    print(path, out.size)


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--poses" in args:
        i = args.index("--poses")
        strip(args[i + 2], args[i + 1], args[i + 3] if len(args) > i + 3 else "three-quarter")
    else:
        quick = "--quick" in args
        for name in [a for a in args if not a.startswith("--")]:
            sheet(name, quick)
