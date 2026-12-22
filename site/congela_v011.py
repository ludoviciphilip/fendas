#!/usr/bin/python3
"""Congela as imagens da página da versão 0.11 em site/assets/historia/v011/ (rodado uma vez; a página conta como era na época).
Uso: congela_v011.py <prints.json>   (lista de prints do Luis, na ordem em que chegaram)
"""
import io, json, subprocess, sys
from pathlib import Path
from PIL import Image

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "site/assets/historia/v011"
FUNDO = (30, 32, 39)
MOBS = "bandido_raso bandido_arqueiro capitao_bandido verme_dunas urso_musgo alcateia_sombra cultista_iniciado fanatico_adaga cleriga_corrompida devorador_selva guardiao_gelo rei_sitiado".split()
GERACOES = {"1": "9798f7c", "2": "cb71bb5", "3": "v0.11.41"}
# nome: (índice, recorte em frações: esquerda, topo, direita, base)
PRINTS = {
    "vila_pilar": (4, (0, 0, 1, 1)), "vila_caixa": (15, (.0, .0, 1, .97)), "vila_mudapele": (16, (.015, .02, .985, .975)),
    "vila_shadar": (18, (.012, .02, .985, .975)), "vila_feerico": (20, (.012, .025, .985, .975)), "vila_feerico_noite": (23, (.012, .025, .985, .975)),
    "forte_noite": (32, (.01, .02, .985, .97)), "hud_antiga": (17, (.012, .025, .55, .5)), "hud_nova": (32, (.01, .005, .55, .48)),
    "dialogo": (31, (.012, .02, .985, .97)), "caravana": (28, (0, 0, 1, 1)), "loja": (34, (.012, .02, .985, .97)), "povo": (38, (.012, .02, .985, .975)),
    "origem": (39, (.01, .02, .99, .97)), "bug_janelas": (36, (.012, .02, .985, .975)), "bug_magenta": (14, (0, 0, 1, 1)),
}


def quadro(im, w=480, h=440):
    im = im.convert("RGB")
    bg = im.getpixel((2, 2))
    im = im.crop((0, 0, im.width, im.height))
    m = Image.new("L", im.size, 0)
    m.putdata([255 if max(abs(a - b) for a, b in zip(p, bg)) > 12 else 0 for p in im.getdata()])
    if im.width < im.height * 1.02 and im.width < 600:  # a 1ª geração tem um rótulo no canto de baixo
        m.paste(0, (0, int(im.height * .93), im.width, im.height))
    c = im.crop(m.getbbox())
    k = min(w * .9 / c.width, h * .92 / c.height)
    c = c.resize((round(c.width * k), round(c.height * k)), Image.Resampling.LANCZOS)
    s = Image.new("RGB", (w, h), bg)
    s.paste(c, ((w - c.width) // 2, (h - c.height) // 2))
    return s


OUT.mkdir(parents=True, exist_ok=True)
for g, ref in GERACOES.items():
    for i in MOBS:
        b = subprocess.run(["git", "show", f"{ref}:site/assets/renders/mob_{i}.png"], cwd=REPO, capture_output=True, check=True).stdout
        quadro(Image.open(io.BytesIO(b))).save(OUT / f"{i}_{g}.webp", quality=86)
L = json.loads(Path(sys.argv[1]).read_text())
for nome, (n, (x0, y0, x1, y1)) in PRINTS.items():
    im = Image.open(L[n]).convert("RGB")
    im = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
    im.thumbnail((1440, 1440), Image.Resampling.LANCZOS)
    im.save(OUT / f"{nome}.jpg", quality=84, optimize=True, progressive=True)
print(len(list(OUT.iterdir())), "imagens,", sum(f.stat().st_size for f in OUT.iterdir()) // 1024, "KB")
