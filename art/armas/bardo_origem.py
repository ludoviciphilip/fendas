"""Figura da origem Bardo na tela de escolha (fig_org9): violino e arco em madeira, bronze e ouro.
As cores saem dos ícones das outras origens (org0, 1, 4 e 6), para a tela ficar numa paleta só.
/usr/bin/python3 art/armas/bardo_origem.py  -> addon/scripts/ui_icones/org9.png e RP/textures/ui/fendas/fig_org9.png
  --folha <saida.png>   também monta os dez ícones lado a lado"""
import os
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

RAIZ = Path(__file__).resolve().parents[2]
ADDON = Path(os.environ.get("FENDAS_ADDON_ROOT") or RAIZ / "addon")
ICONES = ADDON / "scripts/ui_icones"
N, K = 76, 10          # pixels do desenho final e escala em que ele é pintado
G = N * K
CONTORNO = (22, 14, 10)


def paleta():
    tira = Image.new("RGB", (400, 100))
    for i, n in enumerate((0, 1, 4, 6)):
        im = Image.open(ICONES / f"org{n}.png").convert("RGBA").resize((100, 100), Image.Resampling.NEAREST)
        fundo = Image.new("RGBA", im.size, (110, 70, 34, 255)); fundo.alpha_composite(im)
        tira.paste(fundo.convert("RGB"), (i * 100, 0))
    return tira.quantize(28, method=Image.Quantize.MEDIANCUT)


def luz(mascara, claro, escuro):
    """preenche a máscara do claro (esquerda) ao escuro (direita), com volume na borda"""
    x0, _, x1, _ = mascara.getbbox()
    grad = Image.new("L", (G, 1))
    for x in range(G):
        grad.putpixel((x, 0), int(255 * min(1, max(0, (x1 - x) / max(1, x1 - x0)))))
    cor = Image.composite(Image.new("RGB", (G, G), claro), Image.new("RGB", (G, G), escuro), grad.resize((G, G)))
    miolo = mascara.filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(8))
    cor = Image.composite(cor, Image.new("RGB", (G, G), tuple(int(v * .55) for v in escuro)), miolo)
    cor.putalpha(mascara)
    return cor


def violino():
    im = Image.new("RGBA", (G, G)); m = G // 2

    def forma(f, claro, escuro):
        q = Image.new("L", (G, G)); f(ImageDraw.Draw(q)); im.alpha_composite(luz(q, claro, escuro))

    def corpo(r):
        def f(d):
            d.ellipse((m - 150 + r, 440 + r, m + 150 - r, 730 - r), fill=255)
            d.ellipse((m - 118 + r, 290 + r, m + 118 - r, 510 - r), fill=255)
            d.rectangle((m - 96 + r, 400, m + 96 - r, 560), fill=255)
            for s in (-1, 1):
                d.ellipse((m + s * 128 - 42 - r, 432 - r, m + s * 128 + 42 + r, 532 + r), fill=0)
        return f
    ouro, sombra, ebano, breu = (240, 196, 104), (150, 98, 40), (92, 60, 36), (46, 28, 18)
    forma(corpo(0), ouro, sombra)                            # filete de ouro
    forma(corpo(17), (190, 118, 56), (104, 56, 26))          # tampo de madeira
    forma(lambda d: d.rectangle((m - 25, 90, m + 25, 470), fill=255), ebano, breu)
    forma(lambda d: d.ellipse((m - 40, 28, m + 40, 108), fill=255), ouro, sombra)
    forma(lambda d: d.ellipse((m - 14, 54, m + 14, 82), fill=255), ebano, breu)
    for y in (128, 168):
        forma(lambda d: d.rounded_rectangle((m - 62, y, m + 62, y + 17), 8, fill=255), ouro, sombra)
    forma(lambda d: d.polygon([(m - 24, 620), (m + 24, 620), (m + 15, 706), (m - 15, 706)], fill=255), ebano, breu)
    forma(lambda d: d.rectangle((m - 46, 566, m + 46, 582), fill=255), (240, 214, 150), (190, 140, 70))
    d = ImageDraw.Draw(im)
    for s in (-1, 1):
        d.line([(m + s * 62, 500), (m + s * 74, 530), (m + s * 60, 560), (m + s * 72, 592)], fill=(38, 22, 14, 255), width=12)
        d.line([(m + s * 9, 100), (m + s * 11, 630)], fill=(244, 226, 180, 255), width=7)
    return im.rotate(-42, Image.Resampling.BICUBIC, center=(m, m))


def arco():
    im = Image.new("RGBA", (G, G)); d = ImageDraw.Draw(im); m = G // 2
    d.line([(m + 17, 60), (m + 17, 700)], fill=(236, 220, 184, 255), width=9)
    d.line([(m, 40), (m - 9, 380), (m, 720)], fill=(150, 92, 44, 255), width=17, joint="curve")
    for y0, y1 in ((640, 696), (34, 62)):
        d.rectangle((m - 14, y0, m + 26, y1), fill=(226, 172, 80, 255))
    return im.rotate(40, Image.Resampling.BICUBIC, center=(m, m))


def pequeno(im, pal):
    p = im.resize((N, N), Image.Resampling.BOX)
    alfa = p.getchannel("A").point(lambda v: 255 if v > 110 else 0)
    cor = p.convert("RGB").quantize(palette=pal, dither=Image.Dither.NONE).convert("RGB")
    s = Image.new("RGBA", (N, N))
    s.paste(CONTORNO + (255,), mask=alfa.filter(ImageFilter.MaxFilter(3)))
    s.paste(cor, mask=alfa)
    return s


def figura():
    pal = paleta(); s = pequeno(violino(), pal); s.alpha_composite(pequeno(arco(), pal))
    s = s.crop(s.getbbox())
    return s.resize((s.width * 4, s.height * 4), Image.Resampling.NEAREST)


if __name__ == "__main__":
    alta = figura(); alta.save(ICONES / "org9.png")
    f = alta.copy(); f.thumbnail((240, 240), Image.Resampling.LANCZOS)
    q = Image.new("RGBA", (256, 256)); q.paste(f, ((256 - f.width) // 2, (256 - f.height) // 2))
    q.save(ADDON / "RP/textures/ui/fendas/fig_org9.png")
    if "--folha" in sys.argv:
        folha = Image.new("RGBA", (1300, 540), (6, 9, 22, 255))
        for n in range(10):
            i = Image.open(ICONES / f"org{n}.png").convert("RGBA"); i.thumbnail((220, 220), Image.Resampling.LANCZOS)
            folha.alpha_composite(i, (20 + n % 5 * 256 + (220 - i.width) // 2, 20 + n // 5 * 260 + (220 - i.height) // 2))
        folha.save(sys.argv[sys.argv.index("--folha") + 1])
    print("ok", alta.size)
