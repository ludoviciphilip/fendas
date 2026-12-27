#!/usr/bin/python3
"""Iluminação das casas de bruxa (world/casas_bruxa.ts): textura e três partículas. Roda no build.sh.

Textura 192x64: a mancha de janela, o halo do caldeirão e o reflexo comprido das lanternas (64x64 cada)."""
import json
import math

from PIL import Image

from gen_abadia_luz import RP, particula, suave

TEX = "textures/particle/fendas_casa_luz"
LADO = (192, 64)


def pinta(fn):
    im = Image.new("RGBA", (64, 64))
    for y in range(64):
        for x in range(64):
            cor, a = fn((x + .5) / 32 - 1, (y + .5) / 32 - 1)
            im.putpixel((x, y), (*cor, int(255 * max(0, min(1, a)))))
    return im


def janela(u, v):
    """mancha de luz de janela: quadrada de cantos macios, cortada pela cruz do caixilho"""
    d = max(abs(u), abs(v)) * .5 + math.hypot(u, v) * .5
    a = 1 - suave(.3, .95, d)
    a *= .55 + .45 * suave(.04, .16, min(abs(u), abs(v)))
    return (255, 176, 84), a


def halo(u, v):
    r = math.hypot(u, v)
    return ((214, 255, 170) if r < .3 else (168, 232, 110)), max(0, 1 - r) ** 1.6


def reflexo(u, v):
    """um risco de luz partido em ondas, comprido no eixo v"""
    onda = .55 + .45 * max(0, math.sin(v * 17 + math.sin(v * 5) * 2))
    larg = .35 + .55 * abs(math.sin(v * 8.3 + 1))
    a = max(0, 1 - abs(u) / larg) * (1 - suave(.25, 1, abs(v))) * onda
    return (255, 190, 100), a


def main():
    (RP / "textures/particle").mkdir(parents=True, exist_ok=True)
    (RP / "particles").mkdir(parents=True, exist_ok=True)
    im = Image.new("RGBA", LADO)
    for i, fn in enumerate((janela, halo, reflexo)):
        im.paste(pinta(fn), (64 * i, 0))
    im.save(RP / f"{TEX}.png")
    for i, (nome, modo) in enumerate((("casa_janela", "emitter_transform_xz"), ("casa_brasa", "rotate_xyz"), ("casa_reflexo", "emitter_transform_xz"))):
        d = particula(f"fendas:{nome}", [64 * i, 0], [64, 64], ["variable.rx", "variable.rz"], [1, 1, 1],
                      {"facing_camera_mode": modo}, tex=TEX, lado=LADO)
        (RP / f"particles/{nome}.json").write_text(json.dumps(d, indent=1) + "\n")
    print("luz das casas de bruxa: textura e 3 partículas")


if __name__ == "__main__":
    main()
