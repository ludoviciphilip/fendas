#!/usr/bin/python3
"""Iluminação da Academia (world/academia_luz.ts): textura e as partículas. Roda no build.sh.

Textura 256x256, toda branca (a cor vem de cada peça): halo 64x64, aro 128x128 (tirado dos blocos do anel), vidraças
em pé (32x128) e deitadas (128x32), o brilho redondo e o tubo da estufa e as poças ao pé das lanternas. Tudo some antes da borda. Os feixes reaproveitam a textura da Abadia (gen_abadia_luz.py).
As partículas de longe (brilho, aro, feixe) nascem nos olhos de quem vê, com deslocamento, como o sino da Abadia."""
import json
import math
from pathlib import Path

from PIL import Image, ImageFilter

from gen_abadia_luz import RP, TEX as TEX_ABADIA, TH as ABADIA_TH, TW as ABADIA_TW, particula, suave

TEX = "textures/particle/fendas_acad_luz"
LADO = (256, 256)
# os blocos do anel vistos de frente (art/vilas/academia_luz.py): a luz sai das pedras que existem
ANEL = Path(__file__).resolve().parents[2] / "art/vilas/academia_anel.json"


def pinta(w, h, fn):
    im = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    for y in range(h):
        for x in range(w):
            a = fn((x + .5) / w * 2 - 1, (y + .5) / h * 2 - 1)
            im.putpixel((x, y), (255, 255, 255, int(255 * max(0, min(1, a)))))
    return im


def halo(u, v):
    """miolo pequeno, halo largo"""
    r = math.hypot(u, v)
    return 0 if r >= .97 else .6 * (1 - r / .97) ** 1.5 + .4 * max(0, 1 - r / .45) ** 1.4


def aro():
    """luar nas pedras partidas: os blocos do anel borrados largo, com as mesmas falhas e força desigual, sem fio"""
    d = json.loads(ANEL.read_text())
    meio, px = d["meio"], 4
    n = meio * 2 * px
    im = Image.new("L", (n, n), 0)
    for a, b in d["celulas"]:                                    # a = u - centro (direita), b = y - centro (alto)
        x, y = (a + meio) * px, (meio - b) * px
        im.paste(255, (x - px // 2, y - px // 2, x + px // 2, y + px // 2))
    perto = im.filter(ImageFilter.GaussianBlur(px * .9)).load()
    largo = im.filter(ImageFilter.GaussianBlur(px * 2.2)).load()
    bruto = []
    for y in range(n):
        for x in range(n):
            dx, dy = (x + .5) / px - meio, meio - (y + .5) / px
            t = math.atan2(dy, dx)
            forca = .66 + .22 * math.sin(t * 3 + 1.3) + .16 * math.sin(t * 7 + .4) + .1 * math.sin(dx * .9) * math.sin(dy * 1.1 + 2)
            beira = 1 - suave(.86, .99, max(abs(dx), abs(dy)) / meio)
            bruto.append((perto[x, y] * .45 + largo[x, y] * .75) * max(.18, forca) * beira)
    topo = max(bruto)
    out = Image.new("RGBA", (n, n), (255, 255, 255, 0))
    out.putdata([(255, 255, 255, int(255 * q / topo)) for q in bruto])
    return out.resize((128, 128), Image.BILINEAR)


def lume(u, v):
    """brilho redondo e macio"""
    return 1 - suave(.2, .98, math.hypot(u, v))


def tubo(u, v):
    """luz comprida (u) e igual de ponta a ponta, macia nas beiras"""
    return (1 - suave(.7, .99, abs(u))) * (1 - suave(.3, .99, abs(v)))


def pes(u, v):
    """duas poças que saem das lanternas, uma de cada ponta (eixo v), alongadas para o meio e macias"""
    def pe(t):                                                   # t: 0 ao pé da lanterna, cresce para o meio
        larg = .95 - .4 * min(1, t)
        return (1 - suave(0, 1.15, t)) * suave(-.02, .2, t) * max(0, 1 - (u / larg) ** 2) ** 1.5
    return max(pe((v + 1) * .95), pe((1 - v) * .95))


def vidraca(largo, comprido):
    """uma vidraça: cantos redondos, cortada pela cruz do caixilho; `largo` e `comprido` em -1..1"""
    d = max(abs(largo), abs(comprido)) * .6 + math.hypot(largo, comprido) * .4
    a = 1 - suave(.45, .98, d)
    return a * (.3 + .7 * suave(.05, .2, min(abs(largo), abs(comprido))))


def fileira():
    """cinco vidraças ao longo de 128 px (uma a cada 4 blocos de estufa), 32 px de largura"""
    im = Image.new("RGBA", (32, 128), (255, 255, 255, 0))
    for y in range(128):
        t = (y + .5) / 25.6 % 1 * 2 - 1
        for x in range(32):
            a = vidraca((x + .5) / 16 - 1, t / .86) if abs(t) < .86 else 0
            im.putpixel((x, y), (255, 255, 255, int(255 * a)))
    return im.filter(ImageFilter.GaussianBlur(.7))


def atlas():
    im = Image.new("RGBA", LADO, (255, 255, 255, 0))
    im.paste(pinta(64, 64, halo), (0, 0))
    im.paste(aro(), (64, 0))
    im.paste(pinta(64, 64, lume), (0, 64))
    im.paste(pinta(64, 64, tubo), (192, 128))
    im.paste(pinta(64, 64, pes), (0, 192))
    f = fileira()
    im.paste(f, (192, 0))
    im.paste(f.transpose(Image.ROTATE_90), (0, 128))
    return im


COR = ["variable.cr", "variable.cg", "variable.cb"]
DESLOCA = ["variable.ox", "variable.oy", "variable.oz"]
TAMANHO = ["variable.rx", "variable.rz"]


def particulas():
    def nova(nome, uv, uv_size, modo, offset=None, tamanho=TAMANHO, tex=TEX, lado=LADO, cor=COR):
        return particula(f"fendas:{nome}", uv, uv_size, tamanho, cor, modo, offset, tex=tex, lado=lado)

    deitada = {"facing_camera_mode": "emitter_transform_xz"}
    return {
        "acad_brilho": nova("acad_brilho", [0, 0], [64, 64], {"facing_camera_mode": "rotate_xyz"}, DESLOCA),
        # em pé no plano do anel; o script põe dz virado para quem olha
        "acad_aro": nova("acad_aro", [64, 0], [128, 128],
                         {"facing_camera_mode": "direction_z", "direction": {"mode": "custom_direction", "custom_direction": [0, 0, "variable.dz"]}}, DESLOCA),
        "acad_feixe": nova("acad_feixe", [0, 0], [256, 64],
                           {"facing_camera_mode": "lookat_direction", "direction": {"mode": "custom_direction", "custom_direction": ["variable.dx", "variable.dy", "variable.dz"]}},
                           DESLOCA, ["variable.meio", "variable.larg"], TEX_ABADIA, (ABADIA_TW, ABADIA_TH), [.68, .80, 1]),
        "acad_chao": nova("acad_chao", [0, 0], [64, 64], deitada),
        "acad_lume": nova("acad_lume", [0, 64], [64, 64], {"facing_camera_mode": "rotate_xyz"}, DESLOCA),
        # comprimento no eixo variable.dx/dy/dz; a largura vira para quem olha
        "acad_tubo": nova("acad_tubo", [192, 128], [64, 64],
                          {"facing_camera_mode": "lookat_direction", "direction": {"mode": "custom_direction", "custom_direction": ["variable.dx", "variable.dy", "variable.dz"]}},
                          DESLOCA, ["variable.meio", "variable.larg"]),
        "acad_pes": nova("acad_pes", [0, 192], [64, 64], deitada),
        "acad_reflexo_aro": nova("acad_reflexo_aro", [64, 0], [128, 128], deitada),
        # `corte` = quantos px da fileira usar (25,6 por vidraça de 4 blocos)
        "acad_vidraca_z": nova("acad_vidraca_z", [192, 0], [32, "variable.corte"], deitada),
        "acad_vidraca_x": nova("acad_vidraca_x", [0, 128], ["variable.corte", 32], deitada),
    }


def main():
    (RP / "textures/particle").mkdir(parents=True, exist_ok=True)
    (RP / "particles").mkdir(parents=True, exist_ok=True)
    atlas().save(RP / f"{TEX}.png")
    P = particulas()
    for nome, d in P.items():
        (RP / f"particles/{nome}.json").write_text(json.dumps(d, indent=1) + "\n")
    print("luz da Academia: textura e", len(P), "partículas")


if __name__ == "__main__":
    main()
