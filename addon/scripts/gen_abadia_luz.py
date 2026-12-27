#!/usr/bin/python3
"""Iluminação da Abadia (world/abadia.ts): textura e as três partículas. Roda no build.sh.

Textura 256x192: o feixe (256x64, o comprimento na horizontal), a flor de oito pétalas do reflexo (128x128) e o
brilho do sino (64x64). Tudo some antes da borda, para não aparecer o retângulo.

Cada peça é UMA partícula parada no mundo, renovada na metade da vida: a força sobe e desce em triângulo, e a soma
de duas em sequência fica constante (não pisca)."""
import json, math, os
from pathlib import Path
from PIL import Image, ImageFilter

ROOT = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else Path(__file__).resolve().parent.parent
RP = ROOT / "RP"
TEX = "textures/particle/fendas_abadia_luz"
TW, TH = 256, 192


def suave(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def feixe():
    """meia-luz que nasce fina na rosácea, abre um pouco e some antes do chão; fios ao longo"""
    im = Image.new("RGBA", (256, 64))
    for x in range(256):
        t = (x + .5) / 256
        ao_longo = suave(0, .16, t) * (1 - suave(.55, 1, t)) * (1 - .2 * t)
        larg = .68 + .32 * t
        for y in range(64):
            d = abs(y + .5 - 32) / (31 * larg)
            if d >= 1:
                continue
            # três fios de luz dentro de um véu: lê como raios, não como uma faixa lisa
            v = (y + .5 - 32) / (31 * larg)
            fios = sum(p * math.exp(-((v - c) / s) ** 2) for c, s, p in ((-.46, .13, .75), (.04, .2, 1.0), (.52, .11, .65)))
            a = ((1 - d * d) ** 2 * .45 + fios * (1 - d ** 4) * .65) * ao_longo
            im.putpixel((x, y), (232, 240, 255, int(255 * max(0, min(1, a)))))
    return im


AZUL, VIOLETA, BRANCO = (132, 172, 255), (178, 150, 255), (232, 240, 255)


def flor():
    """a rosácea no chão: oito pétalas, quatro azul-frio e quatro com um toque de violeta, miolo branco"""
    n = 128
    im = Image.new("RGBA", (n, n), (*AZUL, 0))
    for y in range(n):
        for x in range(n):
            px, py = (x + .5) / n * 2 - 1, (y + .5) / n * 2 - 1
            r = math.hypot(px, py)
            if r >= .98:
                continue
            a = math.atan2(py, px)
            k = round(a / (math.pi / 4)) % 8
            da = a - round(a / (math.pi / 4)) * (math.pi / 4)
            ao, de_lado = r * math.cos(da), r * math.sin(da)
            petala = ((ao - .56) / .34) ** 2 + (de_lado / .17) ** 2
            cor, f = AZUL, 0.0
            if petala < 1:
                cor, f = (AZUL if k % 2 == 0 else VIOLETA), .92
                if petala < .28:                            # o vidro claro no meio da pétala
                    cor = BRANCO
                    f = 1.0
            if r < .19:
                cor, f = BRANCO, 1.0
            elif .84 < r < .93 and f == 0:                  # o aro de pedra deixa passar um fio
                cor, f = AZUL, .38
            elif f == 0 and r < .84:
                cor, f = AZUL, .08                          # véu que une a flor
            f *= 1 - suave(.86, .98, r)
            im.putpixel((x, y), (*cor, int(255 * f)))
    return im.filter(ImageFilter.GaussianBlur(2.2))


def brilho():
    """luz âmbar do campanário: miolo pequeno, halo largo"""
    im = Image.new("RGBA", (64, 64))
    for y in range(64):
        for x in range(64):
            r = math.hypot(x + .5 - 32, y + .5 - 32) / 31
            if r >= 1:
                continue
            a = .55 * (1 - r) ** 1.6 + .45 * max(0, 1 - r / .34) ** 1.2
            cor = (255, 208, 130) if r < .18 else (255, 168, 72)
            im.putpixel((x, y), (*cor, int(255 * min(1, a))))
    return im


def atlas():
    im = Image.new("RGBA", (TW, TH))
    im.paste(feixe(), (0, 0))
    im.paste(flor(), (0, 64))
    im.paste(brilho(), (128, 64))
    return im


# alfa: variable.alfa em triângulo ao longo da vida
ALFA = "variable.alfa * (1 - math.abs(2 * variable.particle_age / variable.particle_lifetime - 1))"


def particula(ident, uv, uv_size, tamanho, cor, extra=None, offset=None, tex=TEX, lado=(TW, TH)):
    comps = {
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_rate_instant": {"num_particles": 1},
        "minecraft:emitter_shape_point": {"offset": offset} if offset else {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.vida"},
        "minecraft:particle_appearance_billboard": {"size": tamanho, **(extra or {}),
                                                    "uv": {"texture_width": lado[0], "texture_height": lado[1], "uv": uv, "uv_size": uv_size}},
        "minecraft:particle_appearance_tinting": {"color": [*cor, ALFA]},
    }
    return {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": ident, "basic_render_parameters": {"material": "particles_add", "texture": tex}},
        "components": comps}}


def main():
    (RP / "textures/particle").mkdir(parents=True, exist_ok=True)
    (RP / "particles").mkdir(parents=True, exist_ok=True)
    atlas().save(RP / f"{TEX}.png")
    P = {
        # o eixo fica preso na direção do feixe (não é cartaz virado para a câmera): só a largura acompanha a vista
        "abadia_feixe": particula("fendas:abadia_feixe", [0, 0], [256, 64], ["variable.meio", "variable.larg"], [.66, .78, 1],
                                  {"facing_camera_mode": "lookat_direction",
                                   "direction": {"mode": "custom_direction", "custom_direction": ["variable.dx", "variable.dy", "variable.dz"]}}),
        # deitada no chão, parada: x = largura, z = comprimento
        "abadia_reflexo": particula("fendas:abadia_reflexo", [0, 64], [128, 128], ["variable.rx", "variable.rz"], [1, 1, 1],
                                    {"facing_camera_mode": "emitter_transform_xz"}),
        "abadia_sino": particula("fendas:abadia_sino", [128, 64], [64, 64], ["variable.raio", "variable.raio"], [1, 1, 1],
                                 {"facing_camera_mode": "rotate_xyz"}, ["variable.ox", "variable.oy", "variable.oz"]),
    }
    for nome, d in P.items():
        (RP / f"particles/{nome}.json").write_text(json.dumps(d, indent=1) + "\n")
    print("luz da Abadia: textura e", len(P), "partículas")


if __name__ == "__main__":
    main()
