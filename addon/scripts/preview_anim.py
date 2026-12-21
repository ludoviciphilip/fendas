#!/usr/bin/python3
"""Tira 'fotos' de uma animação de golpe do jogador (com uma espada de mentira na mão) ao longo do tempo.
Uso: preview_anim.py animation.fendas.s_c1 [saida.png] [--views 160,250] [--n 8]
Serve para revisar arcos de espada sem abrir o jogo (aproximação: sem animações vanilla por cima)."""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import render_geo as rg  # noqa: E402
import anim_eval as ae  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
GEO = os.path.join(ROOT, "ref/vanilla_rp/models/entity/humanoid.custom.geo.json")
TEX = os.path.join(ROOT, "ref/vanilla_rp/steve.png")
ANIMS = os.path.join(HERE, "..", "RP/animations/fendas_player_acts.animation.json")


def lerp_track(track, t):
    if isinstance(track, list):
        return [float(x) for x in track]
    ks = sorted(((float(k), v) for k, v in track.items()), key=lambda x: x[0])
    if t <= ks[0][0]:
        return list(map(float, ks[0][1]))
    for (t0, v0), (t1, v1) in zip(ks, ks[1:]):
        if t0 <= t <= t1:
            a = (t - t0) / (t1 - t0 or 1)
            a = a * a * (3 - 2 * a)  # suave, parecido com catmull
            return [float(x0) + (float(x1) - float(x0)) * a for x0, x1 in zip(v0, v1)]
    return list(map(float, ks[-1][1]))


def pose_at(anim, t):
    out = {}
    for bone, ch in anim["bones"].items():
        r = lerp_track(ch["rotation"], t) if "rotation" in ch else None
        p = lerp_track(ch["position"], t) if "position" in ch else None
        out[bone] = (r, p)
    return out


def build_geo(tmp):
    g = json.load(open(GEO))
    geo = g["minecraft:geometry"][0]
    geo["description"]["texture_width"] = 64
    geo["description"]["texture_height"] = 96
    # espada: cabo na mão, lâmina para a frente (-z), como o item fica em 3ª pessoa com o braço parado
    geo["bones"].append({"name": "sword", "parent": "rightItem", "pivot": [-6, 12, -1], "cubes": [
        {"origin": [-6.5, 11.5, -2], "size": [1, 1, 3], "uv": [0, 82]},           # cabo
        {"origin": [-7.5, 11, -3], "size": [3, 2, 1], "uv": [0, 82]},             # guarda
        {"origin": [-6.5, 11.5, -15], "size": [1, 1, 12], "uv": [0, 64]},         # lâmina
    ]})
    json.dump(g, open(tmp + ".geo.json", "w"))
    base = Image.open(TEX).convert("RGBA").resize((64, 64), Image.NEAREST)
    tex = Image.new("RGBA", (64, 96), (0, 0, 0, 0))
    tex.paste(base, (0, 0))
    ImageDraw.Draw(tex).rectangle([0, 64, 63, 81], fill=(90, 235, 230, 255))
    ImageDraw.Draw(tex).rectangle([0, 82, 63, 95], fill=(110, 70, 40, 255))
    tex.save(tmp + ".png")
    return tmp + ".geo.json", tmp + ".png"


SCALE = 6

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    name = args[0] if args[0].startswith("animation.") else "animation.fendas." + args[0]
    dst = args[1] if len(args) > 1 else f"/tmp/{name.split('.')[-1]}.png"
    views = (160, 250)
    n = 8
    for a in sys.argv[1:]:
        if a.startswith("--views="):
            views = tuple(int(x) for x in a.split("=")[1].split(","))
        if a.startswith("--n="):
            n = int(a.split("=")[1])
    src = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--file=")), ANIMS)
    anim = json.load(open(src))["animations"][name]
    L = float(anim.get("animation_length", 0.5))
    tmp = os.path.join(os.environ.get("TMPDIR", "/tmp"), "fendas_prev")
    geo, tex = build_geo(tmp)
    frames = []
    for i in range(n):
        t = L * i / max(1, n - 1)
        f = tmp + f"_{i}.png"
        rg.render(geo, tex, f, pose=ae.pose_at(anim, t), scale=SCALE, views=views)
        im = Image.open(f)
        ImageDraw.Draw(im).text((4, 4), f"t={t:.2f}", fill=(255, 255, 0, 255))
        frames.append(im)
    w, h = frames[0].size
    cols = max(1, min(n, 1400 // w))
    rows = (n + cols - 1) // cols
    sheet = Image.new("RGBA", (w * cols, h * rows), (0, 0, 0, 255))
    for i, im in enumerate(frames):
        sheet.paste(im, ((i % cols) * w, (i // cols) * h))
    sheet.save(dst)
    print(dst, sheet.size)


if __name__ == "__main__":
    main()
