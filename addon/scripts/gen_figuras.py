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
W, H = 480, 640
ICONES = REPO / "addon/scripts/ui_icones"  # nove ícones em alta, fundo já recortado


def figura(i, p):
    im = render(f"npc/npc_{RACAS[i]}_r{p}.bbmodel", 1500, preset="icon")  # "icon" não projeta sombra: a borda dela entortava o corpo
    k = min((W - 8) / im.width, (H - 8) / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.Resampling.LANCZOS)
    s = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    s.paste(im, ((W - im.width) // 2, H - 4 - im.height))
    return s


def icones():
    for n in range(10):
        im = Image.open(ICONES / f"org{n}.png").convert("RGBA")
        im = im.crop(im.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox())
        im.thumbnail((240, 240), Image.Resampling.LANCZOS)
        q = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
        q.paste(im, ((256 - im.width) // 2, (256 - im.height) // 2))
        q.save(OUT / f"fig_org{n}.png", optimize=True)
    # o escudo do Minecraft não tem ícone de item, só a silhueta apagada do espaço vazio
    P = {"o": (58, 38, 20), "m": (142, 100, 52), "l": (176, 130, 74), "f": (150, 152, 158), "b": (208, 210, 216)}
    D = ["  oooooooooooo  ", "  offffffffffo  ", "  oflllmmlllfo  ", "  oflmmmmmmlfo  ", "  oflmmbbmmlfo  ", "  oflmbffbmlfo  ", "  oflmbffbmlfo  ", "  oflmmbbmmlfo  ",
         "  oflmmmmmmlfo  ", "  oflmmmmmmlfo  ", "  offlmmmmlffo  ", "   offlmmlffo   ", "    offllffo    ", "     offffo     ", "      oooo      ", "                "]
    e = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, l in enumerate(D):
        for x, c in enumerate(l):
            if c != " ":
                e.putpixel((x, y), (*P[c], 255))
    e.save(OUT / "kit_escudo.png")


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
