#!/usr/bin/python3
"""anim_preview.py -- renderiza um clipe de animação gerado (geo+textura+anim
Bedrock, incl. keyframes catmullrom reais) como um GIF animado, reaproveitando
o renderizador ortográfico de render_geo.py por frame.

Uso:
  anim_preview.py <entidade> <clipe> [saida.gif] [--fps=12] [--view=250] [--root=ADDON_ROOT]

  <entidade>: nome do arquivo (ex.: capitao_bandido) -- lê
    RP/models/entity/<entidade>.geo.json, RP/textures/entity/<entidade>.png,
    RP/animations/<entidade>.animation.json, clipe
    "animation.fendas.<entidade>.<clipe>".
  --root: raiz do addon (default: addon/ do repo, ou $FENDAS_ADDON_ROOT).

Serve para comparar "antes" (fórmula molang em trapézio) e "depois" (keyframes
anim_lib) de um golpe sem abrir o jogo. Para gerar o "antes" de comparação,
aponte --root para uma cópia do addon gerada com uma versão anterior do
gerador (git worktree/checkout antigo) ou renderize com `--raw-trapezoid`
(recria a curva antiga em memória, ver `legacy_trapezoid_pose`).
"""
import argparse
import json
import math
import os
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import anim_lib  # noqa: E402
import render_geo as rg  # noqa: E402


def addon_root(explicit=None):
    if explicit:
        return Path(explicit)
    env = os.environ.get("FENDAS_ADDON_ROOT")
    if env:
        return Path(env)
    return HERE.parent  # addon/


def legacy_trapezoid_pose(anim_before_refactor_dir, entity, clip, t):
    """Avalia a pose 'antes' (fórmula molang em trapézio linear) a partir de um
    snapshot do RP gerado pela versão ANTERIOR do gerador (sem anim_lib) --
    usa o avaliador de render_geo.eval_pose, que já sabe ler fórmulas molang
    simples com query.anim_time/clamp (o formato antigo)."""
    anim_path = Path(anim_before_refactor_dir) / "RP" / "animations" / f"{entity}.animation.json"
    return rg.eval_pose(str(anim_path), f"animation.fendas.{entity}.{clip}", t)


def render_clip_gif(entity, clip, dst, root=None, fps=12, view=250, scale=8, before_root=None):
    root = addon_root(root)
    geo = str(root / "RP" / "models" / "entity" / f"{entity}.geo.json")
    tex = str(root / "RP" / "textures" / "entity" / f"{entity}.png")
    anim_file = root / "RP" / "animations" / f"{entity}.animation.json"
    anim_json = json.load(open(anim_file))
    full_name = f"animation.fendas.{entity}.{clip}"
    anim = anim_json["animations"][full_name]
    length = float(anim.get("animation_length", 0.5))
    n = max(8, round(length * fps))
    tmp_dir = Path(os.environ.get("TMPDIR", "/tmp")) / "fendas_anim_preview"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    frames = []
    for i in range(n):
        t = length * i / max(1, n - 1)
        if before_root:
            pose = legacy_trapezoid_pose(before_root, entity, clip, t)
        else:
            pose = anim_lib.eval_bedrock_pose(anim, t)
        f = str(tmp_dir / f"{entity}_{clip}_{i}.png")
        rg.render(geo, tex, f, pose=pose, scale=scale, views=(view,))
        im = Image.open(f).convert("RGBA")
        ImageDraw.Draw(im).text((4, 4), f"t={t:.3f}", fill=(255, 255, 0, 255))
        frames.append(im)
    bg = None
    rgb_frames = []
    for f in frames:
        b = Image.new("RGBA", f.size, (48, 52, 64, 255))
        rgb_frames.append(Image.alpha_composite(b, f).convert("RGB"))
    # uniformiza o tamanho (pose pode mudar levemente a caixa delimitadora/frame a frame)
    maxw = max(im.width for im in rgb_frames)
    maxh = max(im.height for im in rgb_frames)
    padded = []
    for im in rgb_frames:
        if im.size != (maxw, maxh):
            canvas = Image.new("RGB", (maxw, maxh), (48, 52, 64))
            canvas.paste(im, ((maxw - im.width) // 2, (maxh - im.height) // 2))
            im = canvas
        padded.append(im)
    rgb_frames = padded
    dur = int(1000 / fps)
    rgb_frames[0].save(dst, save_all=True, append_images=rgb_frames[1:], duration=dur, loop=0)
    return dst, len(frames), length


def contact_sheet(entity, clip, dst, root=None, n=8, view=250, scale=8, before_root=None):
    """Grade estática (contact sheet) de `n` frames igualmente espaçados --
    para revisão com visão (o GIF por si só não dá pra inspecionar com `vision_analyze`)."""
    root = addon_root(root)
    geo = str(root / "RP" / "models" / "entity" / f"{entity}.geo.json")
    tex = str(root / "RP" / "textures" / "entity" / f"{entity}.png")
    anim_file = root / "RP" / "animations" / f"{entity}.animation.json"
    anim_json = json.load(open(anim_file))
    full_name = f"animation.fendas.{entity}.{clip}"
    anim = anim_json["animations"][full_name]
    length = float(anim.get("animation_length", 0.5))
    tmp_dir = Path(os.environ.get("TMPDIR", "/tmp")) / "fendas_anim_preview"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    frames = []
    for i in range(n):
        t = length * i / max(1, n - 1)
        pose = legacy_trapezoid_pose(before_root, entity, clip, t) if before_root else anim_lib.eval_bedrock_pose(anim, t)
        f = str(tmp_dir / f"sheet_{entity}_{clip}_{i}.png")
        rg.render(geo, tex, f, pose=pose, scale=scale, views=(view,))
        im = Image.open(f).convert("RGBA")
        ImageDraw.Draw(im).text((4, 4), f"t={t:.3f}", fill=(255, 255, 0, 255))
        frames.append(im)
    w, h = frames[0].size
    cols = n
    sheet = Image.new("RGBA", (w * cols, h), (48, 52, 64, 255))
    for i, im in enumerate(frames):
        sheet.paste(im, (i * w, 0))
    sheet.convert("RGB").save(dst)
    return dst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entity")
    ap.add_argument("clip")
    ap.add_argument("dst", nargs="?", default=None)
    ap.add_argument("--fps", type=int, default=12)
    ap.add_argument("--view", type=int, default=250)
    ap.add_argument("--scale", type=int, default=8)
    ap.add_argument("--root", default=None)
    ap.add_argument("--before-root", default=None, help="raiz de um RP gerado pela versão ANTERIOR (trapézio molang)")
    ap.add_argument("--sheet", action="store_true", help="gera contact sheet (PNG) em vez de GIF")
    ap.add_argument("--n", type=int, default=8)
    args = ap.parse_args()
    dst = args.dst or f"/tmp/{args.entity}_{args.clip}.gif"
    if args.sheet:
        dst = args.dst or f"/tmp/{args.entity}_{args.clip}_sheet.png"
        out = contact_sheet(args.entity, args.clip, dst, root=args.root, n=args.n, view=args.view,
                             scale=args.scale, before_root=args.before_root)
        print(out)
    else:
        out, nframes, length = render_clip_gif(args.entity, args.clip, dst, root=args.root, fps=args.fps,
                                                 view=args.view, scale=args.scale, before_root=args.before_root)
        print(out, nframes, "frames", f"{length:.2f}s")


if __name__ == "__main__":
    main()
