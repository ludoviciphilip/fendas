#!/usr/bin/env python3
"""Gera RP/font/glyph_E1.png: spritesheet 16x16 (células de 16x16 px) para os
glifos customizados da HUD "Souls" (ui/hud.ts), ocupando o bloco Unicode
U+E100..U+E1FF (plano de uso privado). Convenção Bedrock: um arquivo
glyph_XX.png cobre o bloco U+XX00..U+XXFF; o cliente escolhe a página pelo
codepoint automaticamente, sem precisar declarar nada em font/default8.png
nem em nenhum outro json.

Rodar: /usr/bin/python3 scripts/gen_hud.py
Chamar DEPOIS de gen_assets.py no build.sh (ele regrava RP/font se existir
algo com o mesmo nome; não há conflito hoje, mas mantém a ordem previsível).

Para afinar cores/tamanhos depois, mexa só nas constantes no topo
(CELL, barra de cores, altura do preenchimento) e rode de novo.
"""
import json
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
RP = ROOT / "RP"
CELL = 16  # px por célula, grade 16x16 -> imagem 256x256 (igual aos glyph_* vanilla)
SHEET = CELL * 16

# índice -> (nome, desenhador). Índice = byte baixo do codepoint (U+E100 + i).
CELLS = {}


def cell_xy(i):
    return (i % 16) * CELL, (i // 16) * CELL


def register(i, name):
    def deco(fn):
        CELLS[i] = (name, fn)
        return fn

    return deco


def seg(draw, color, w=14, h=8):
    """retângulo de preenchimento de barra, quase ocupando a célula inteira
    (pouca margem lateral) para os segmentos ficarem visualmente colados uns
    nos outros quando repetidos em sequência numa label."""
    x0 = (CELL - w) // 2
    y0 = (CELL - h) // 2
    draw.rectangle([x0, y0, x0 + w - 1, y0 + h - 1], fill=color)


def cap(draw, side, color=(30, 30, 34, 255)):
    """moldura fina na ponta esquerda/direita da barra (2px)."""
    if side == "L":
        draw.rectangle([5, 3, 6, 12], fill=color)
    else:
        draw.rectangle([9, 3, 10, 12], fill=color)


def pip(draw, color, filled=True):
    if filled:
        draw.ellipse([4, 4, 11, 11], fill=color)
    else:
        draw.ellipse([4, 4, 11, 11], outline=(90, 90, 90, 255), width=1)


@register(0x00, "cap_left")
def _(d):
    cap(d, "L")


@register(0x01, "cap_right")
def _(d):
    cap(d, "R")


@register(0x02, "hp_full")
def _(d):
    seg(d, (196, 32, 32, 255))


@register(0x03, "hp_empty")
def _(d):
    seg(d, (40, 14, 14, 230))


@register(0x04, "mp_full")
def _(d):
    seg(d, (40, 110, 220, 255))


@register(0x05, "mp_empty")
def _(d):
    seg(d, (14, 22, 42, 230))


@register(0x06, "st_full")
def _(d):
    seg(d, (60, 170, 70, 255))


@register(0x07, "st_empty")
def _(d):
    seg(d, (18, 36, 18, 230))


@register(0x08, "st_flash")  # stamina zerada: segmento "aceso" vermelho (pisca por ser trocado com st_empty a cada chamada)
def _(d):
    seg(d, (220, 70, 40, 255))


@register(0x09, "overcharge_full")
def _(d):
    pip(d, (210, 90, 230, 255), True)


@register(0x0A, "overcharge_empty")
def _(d):
    pip(d, None, False)


@register(0x0B, "level_badge")
def _(d):
    # escudo simples
    d.polygon([(8, 2), (13, 4), (13, 9), (8, 14), (3, 9), (3, 4)], fill=(230, 200, 60, 255))
    d.polygon([(8, 4), (11, 5.5), (11, 9), (8, 12), (5, 9), (5, 5.5)], fill=(60, 50, 15, 255))


@register(0x0C, "racial_star")
def _(d):
    cx, cy, r1, r2 = 8, 8, 6, 2.6
    import math

    pts = []
    for k in range(10):
        ang = -math.pi / 2 + k * math.pi / 5
        rad = r1 if k % 2 == 0 else r2
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    d.polygon(pts, fill=(250, 220, 90, 255))


@register(0x0D, "ability_ready")
def _(d):
    d.polygon([(8, 3), (12, 8), (8, 13), (4, 8)], fill=(156, 124, 66, 255))
    d.polygon([(8, 5), (10, 8), (8, 11), (6, 8)], fill=(255, 214, 110, 255))


@register(0x0E, "beast_paw")
def _(d):
    d.ellipse([5, 7, 10, 12], fill=(140, 200, 120, 255))
    for ox, oy in [(4, 5), (7, 4), (10, 5), (12, 7)]:
        d.ellipse([ox, oy, ox + 2, oy + 2], fill=(140, 200, 120, 255))


def build():
    img = Image.new("RGBA", (SHEET, SHEET), (0, 0, 0, 0))
    manifest = {"codepoint_base": "U+E100", "cells": {}}
    for i, (name, fn) in CELLS.items():
        cell_img = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
        fn(ImageDraw.Draw(cell_img))
        img.alpha_composite(cell_img, cell_xy(i))
        manifest["cells"][f"U+E1{i:02X}"] = name
    # 0xFF (U+E1FF) fica totalmente transparente: é o marcador privado usado
    # por ui/hud.ts (HUD_MARK) e detectado em RP/ui/hud_screen.json.
    manifest["cells"]["U+E1FF"] = "hud_private_marker (transparent)"
    out = RP / "font" / "glyph_E1.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    (RP / "font" / "glyph_E1.manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    print(f"gerado {out} ({SHEET}x{SHEET}, {len(CELLS)} glifos desenhados)")


if __name__ == "__main__":
    build()
