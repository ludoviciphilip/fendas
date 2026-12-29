#!/usr/bin/env python3
"""0.16.1, peça F: os algarismos do número de dano (o script é src/combat/numeros.ts).

Atlas próprio (textures/particle/fendas_numeros.png) e o efeito fendas:numero. Cada algarismo é UMA partícula,
e todas as de um número nascem no MESMO ponto: quem as põe lado a lado é o recorte da textura. O quadro tem
4 algarismos de largura e o desenho é deslizado dentro dele (v.i = posição, v.n = quantos), então o número
fica em linha de qualquer lado que se olhe, sem o servidor saber para onde está a câmera de ninguém.
Uso: gen_numeros.py   (FENDAS_ADDON_ROOT troca a pasta do addon)
"""
import json, os
from pathlib import Path

from PIL import Image

ROOT = Path(os.environ.get("FENDAS_ADDON_ROOT") or Path(__file__).resolve().parent.parent)
RP = ROOT / "RP"
TEXTURA = "textures/particle/fendas_numeros"

# algarismos 6x9 serifados; "#" é o corpo, o contorno de 1 px sai sozinho
ALGARISMOS = """
.####. ..##.. .####. .####. ....## ###### ..###. ###### .####. .####.
##..## .###.. ##..## ##..## ...### ##...# .##... #...## ##..## ##..##
##..## ####.. #...## #...## ..#### ##.... ##.... ....## ##..## ##..##
##..## ..##.. ....## ...##. .#.##. #####. #####. ...##. ##..## ##..##
##..## ..##.. ...##. ..###. #..##. ....## ##..## ...##. .####. .#####
##..## ..##.. ..##.. ....## ###### ....## ##..## ..##.. ##..## ....##
##..## ..##.. .##... ....## ...##. ....## ##..## ..##.. ##..## ....##
##..## ..##.. ##...# ##..## ...##. ##..## ##..## ..##.. ##..## ...##.
.####. ###### ###### .####. ..#### .####. .####. .####. .####. .###..
"""

LARG, ALT = 8, 11  # o algarismo com o contorno
PASSO = 7  # os contornos vizinhos se sobrepõem em 1 px
MAXIMO = 4
QUADRO = 32  # px de textura na largura da partícula: cabem 4 algarismos
FAIXA_X = 24  # onde o desenho fica em cada linha do atlas: 22 px vazios de cada lado
AW, AH = 64, 128
VIDA = 0.75
# o corpo é claro (a cor do script tinge) e um pouco mais escuro embaixo; o contorno quase preto não tinge
TOM = [255, 255, 255, 250, 245, 232, 222, 212, 205]
CONTORNO = (22, 14, 10, 255)


def algarismos():
    linhas = [l.split() for l in ALGARISMOS.strip().splitlines()]
    return [[l[d] for l in linhas] for d in range(10)]


def atlas():
    img = Image.new("RGBA", (AW, AH), (0, 0, 0, 0))
    for d, forma in enumerate(algarismos()):
        cheio = {(x + 1, y + 1) for y, linha in enumerate(forma) for x, c in enumerate(linha) if c == "#"}
        for x in range(LARG):
            for y in range(ALT):
                if (x, y) in cheio:
                    t = TOM[y - 1]
                    img.putpixel((FAIXA_X + x, d * ALT + y), (t, t, t, 255))
                elif any((x + i, y + j) in cheio for i in (-1, 0, 1) for j in (-1, 0, 1)):
                    img.putpixel((FAIXA_X + x, d * ALT + y), CONTORNO)
    return img


def uv_u():
    """canto esquerdo do recorte, em px: o desenho vai para a posição v.i de v.n"""
    return f"{FAIXA_X + LARG / 2 - QUADRO / 2} - (v.i - (v.n - 1) / 2) * {PASSO}"


def particula():
    idade = "v.particle_age"
    tamanho = f"v.size * ({idade} < 0.1 ? 1.4 - 4 * {idade} : 1.0)"  # estala ao nascer
    return {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": "fendas:numero", "basic_render_parameters": {"material": "particles_blend", "texture": TEXTURA}},
        "components": {
            "minecraft:emitter_rate_instant": {"num_particles": 1},
            "minecraft:emitter_lifetime_once": {"active_time": 0.05},
            "minecraft:emitter_shape_point": {"direction": ["v.dx", 1, "v.dz"]},
            "minecraft:particle_initial_speed": "v.speed",
            "minecraft:particle_lifetime_expression": {"max_lifetime": VIDA},
            "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -5.5, 0], "linear_drag_coefficient": 0.6},
            "minecraft:particle_appearance_billboard": {
                "size": [f"{tamanho} * {QUADRO / ALT:.4f}", tamanho], "facing_camera_mode": "rotate_xyz",
                "uv": {"texture_width": AW, "texture_height": AH, "uv": [uv_u(), f"v.d * {ALT}"], "uv_size": [QUADRO, ALT]},
            },
            # sem `particle_appearance_lighting`: lê de noite igual; o branco é 0,9 para não estourar
            "minecraft:particle_appearance_tinting": {"color": [
                "v.color.r", "v.color.g", "v.color.b", f"math.clamp(({VIDA} - {idade}) / 0.2, 0, 1)"]},
        },
    }}


def main():
    (RP / "textures/particle").mkdir(parents=True, exist_ok=True)
    (RP / "particles").mkdir(parents=True, exist_ok=True)
    atlas().save(RP / (TEXTURA + ".png"))
    (RP / "particles/numero.json").write_text(json.dumps(particula(), indent=1) + "\n")
    print("números ok")


if __name__ == "__main__":
    main()
