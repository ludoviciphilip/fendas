#!/usr/bin/python3
"""Atmosfera da casa alquímica e do círculo druida (world/alq_luz.ts): textura e partículas. Roda no build.sh.

Textura 192x32, seis quadros de 32: baforada, gota de espuma, pétala, folha, floco e halo de luz."""
import json
import math

from PIL import Image

from gen_abadia_luz import RP, particula, suave

TEX = "textures/particle/fendas_alq"
LADO = (192, 32)
COR = ["variable.r", "variable.g", "variable.b"]


def pinta(fn):
    im = Image.new("RGBA", (32, 32))
    for y in range(32):
        for x in range(32):
            a = fn((x + .5) / 16 - 1, (y + .5) / 16 - 1)
            im.putpixel((x, y), (255, 255, 255, int(255 * max(0, min(1, a)))))
    return im


def baforada(u, v):
    r = math.hypot(u, v) + .12 * math.sin(u * 7 + v * 3) * math.sin(v * 6)
    return 1 - suave(.35, .95, r)


def gota(u, v):
    return 1 - suave(.35, .7, math.hypot(u, v))


def petala(u, v):
    u, v = (u + v) * .7071, (v - u) * .7071
    return 1 if (u / .42) ** 2 + (v / .75) ** 2 <= 1 and not (abs(u) < .1 and v < -.55) else 0


def folha(u, v):
    u, v = (u + v) * .7071, (v - u) * .7071
    meio = abs(u) < .5 * max(0, 1 - (v / .85) ** 2) + .06 * math.sin(v * 14)
    return (0 if abs(u) < .05 else 1) if meio and abs(v) < .85 else (1 if abs(u) < .06 and .8 < v < 1 else 0)


def floco(u, v):
    d = abs(u) + abs(v)
    return 1 if d < .45 else (.7 if (abs(u) < .09 or abs(v) < .09) and d < .8 else 0)


def halo(u, v):
    return max(0, 1 - math.hypot(u, v)) ** 1.7


def solta(nome, quadro, material, n, raio, vida, tamanho, velocidade, direcao, aceleracao, arrasto, alfa, giro=True):
    """partículas que se movem: `n` por pedido, numa caixa de meia largura `raio`"""
    comps = {
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_rate_instant": {"num_particles": n},
        "minecraft:emitter_shape_box": {"half_dimensions": [raio, raio * .35, raio], "direction": direcao},
        "minecraft:particle_initial_speed": velocidade,
        "minecraft:particle_lifetime_expression": {"max_lifetime": f"{vida} * math.random(0.85, 1.15)"},
        "minecraft:particle_motion_dynamic": {"linear_acceleration": aceleracao, "linear_drag_coefficient": arrasto},
        "minecraft:particle_appearance_billboard": {
            "size": [tamanho, tamanho], "facing_camera_mode": "rotate_xyz",
            "uv": {"texture_width": LADO[0], "texture_height": LADO[1], "uv": [32 * quadro, 0], "uv_size": [32, 32]}},
        "minecraft:particle_appearance_tinting": {"color": [*COR, alfa]},
    }
    if giro:
        comps["minecraft:particle_initial_spin"] = {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-90, 90)"}
    return {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": "fendas:" + nome, "basic_render_parameters": {"material": material, "texture": TEX}},
        "components": comps}}


def main():
    (RP / "textures/particle").mkdir(parents=True, exist_ok=True)
    (RP / "particles").mkdir(parents=True, exist_ok=True)
    im = Image.new("RGBA", LADO)
    for i, fn in enumerate((baforada, gota, petala, folha, floco, halo)):
        im.paste(pinta(fn), (32 * i, 0))
    im.save(RP / f"{TEX}.png")
    idade = "(variable.particle_age / variable.particle_lifetime)"
    some = f"math.clamp(math.min({idade} * 6, (1 - {idade}) * 2.5), 0, 1)"
    queda = ["math.random(-0.5, 0.5)", -1, "math.random(-0.5, 0.5)"]
    balanco = lambda y: [f"math.sin(variable.particle_age * 140 + variable.particle_random_1 * 360) * 0.5", y,
                         f"math.cos(variable.particle_age * 110 + variable.particle_random_2 * 360) * 0.5"]
    P = {
        "alq_fumaca": solta("alq_fumaca", 0, "particles_blend", 1, 0.25, 3.2, f"0.35 + 0.75 * {idade}", 0.3,
                            ["math.random(-0.2, 0.2)", 1, "math.random(-0.2, 0.2)"], [0.18, 0.25, 0.06], 0.3, f"0.55 * {some}"),
        "alq_espuma": solta("alq_espuma", 1, "particles_blend", 3, 0.7, 0.9, "0.09 + variable.particle_random_1 * 0.07", 1.4,
                            ["math.random(-1, 1)", 1.2, "math.random(-1, 1)"], [0, -4.5, 0], 0.5, f"0.9 * {some}", giro=False),
        "alq_petala": solta("alq_petala", 2, "particles_alpha", 2, 4.0, 4.5, "0.12", 0.3, queda, balanco(-0.35), 1.1, "1"),
        "alq_folha": solta("alq_folha", 3, "particles_alpha", 2, 4.0, 4.5, "0.15", 0.3, queda, balanco(-0.5), 1.0, "1"),
        "alq_neve": solta("alq_neve", 4, "particles_blend", 2, 4.0, 4.5, "0.09", 0.2, queda, balanco(-0.25), 1.2, some),
        "alq_vagalume": solta("alq_vagalume", 5, "particles_add", 1, 6.0, 4.0, "0.16", 0.25,
                              ["math.random(-1, 1)", "math.random(-0.3, 0.6)", "math.random(-1, 1)"], balanco(0.05), 0.8,
                              f"{some} * (0.55 + 0.45 * math.sin(variable.particle_age * 420 + variable.particle_random_3 * 360))", giro=False),
        "alq_halo": particula("fendas:alq_halo", [160, 0], [32, 32], ["variable.rx", "variable.rz"], COR,
                              {"facing_camera_mode": "rotate_xyz"}, tex=TEX, lado=LADO),
        "alq_poca": particula("fendas:alq_poca", [160, 0], [32, 32], ["variable.rx", "variable.rz"], COR,
                              {"facing_camera_mode": "emitter_transform_xz"}, tex=TEX, lado=LADO),
    }
    for nome, d in P.items():
        (RP / f"particles/{nome}.json").write_text(json.dumps(d, indent=1) + "\n")
    print("atmosfera dos lugares de ensino: textura e", len(P), "partículas")


if __name__ == "__main__":
    main()
