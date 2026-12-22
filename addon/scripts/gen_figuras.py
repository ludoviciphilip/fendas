#!/usr/bin/python3
"""Figuras de corpo inteiro (raças) e ícones das origens para as telas de escolha. Uso manual, como gen_retratos.py.
Saída: RP/textures/ui/fendas/fig_r<raça>p<papel>.png (escolhidas em FIGURA) e fig_org<n>.png
  --todas <folha.png>   só monta uma folha com os 36 NPCs, para escolher quem representa cada povo
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
from gen_retratos import OUT, RACAS, REPO, render

FIGURA = {0: 1, 1: 0, 2: 2, 3: 0, 4: 3, 5: 4}  # papel que representa cada povo; igual a FIGURA em src/ui/menu.ts
W, H = 240, 320
CONCEITO = REPO / "docs/privado/ui/origem_1.webp"


def figura(i, p):
    im = render(f"npc/npc_{RACAS[i]}_r{p}.bbmodel")
    k = min((W - 8) / im.width, (H - 8) / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.Resampling.LANCZOS)
    s = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    s.paste(im, ((W - im.width) // 2, H - 4 - im.height))
    return s


def icones():
    """os nove ícones saem do concept aprovado, reduzidos à grade de pixels dele"""
    im = Image.open(CONCEITO).convert("RGB")
    k = im.width / 1376
    for n in range(9):
        x, y = 133 + 160.3 * (n % 3), 143 + 176.8 * (n // 3)
        c = im.crop([round(v * k) for v in (x + 11, y + 11, x + 123, y + 123)]).resize((40, 40), Image.Resampling.BOX).convert("RGBA")
        c.putdata([(r, g, b, 0) if max(r, g, b) < 52 else (r, g, b, 255) for r, g, b, _ in c.getdata()])
        if n == 1:  # no concept o Mago está selecionado: tira a moldura acesa e o fundo claro da borda
            for px in range(40):
                for py in range(40):
                    r, g, b, _ = c.getpixel((px, py))
                    if min(px, py, 39 - px, 39 - py) < 4 or max(r, g, b) < 75:
                        c.putpixel((px, py), (r, g, b, 0))
        c.resize((160, 160), Image.Resampling.NEAREST).save(OUT / f"fig_org{n}.png", optimize=True)


if __name__ == "__main__":
    todas = "--todas" in sys.argv
    fila = [(i, p) for i in range(6) for p in range(6)] if todas else list(FIGURA.items())
    with ThreadPoolExecutor(3) as ex:
        figs = list(ex.map(lambda t: figura(*t), fila))
    if todas:
        S = Image.new("RGB", (6 * 160, 6 * 213), (5, 9, 20))
        for (i, p), f in zip(fila, figs):
            f = f.resize((160, 213))
            S.paste(f, (p * 160, i * 213), f)
        S.save(sys.argv[-1])
    else:
        for f in OUT.glob("fig_r*.png"):
            f.unlink()
        for (i, p), f in zip(fila, figs):
            f.save(OUT / f"fig_r{i}p{p}.png", optimize=True)
        icones()
    print(len(figs), "figuras")
