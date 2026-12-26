#!/usr/bin/python3
"""A lua vermelha do céu (magia/lua_ceu.ts): textura e as duas partículas. Roda no build.sh depois de gen_particles.py.

Textura 256x192: as 8 fases do disco (64x64, na ordem de world.getMoonPhase) e, embaixo, o halo. O disco é opaco e cobre a
lua do jogo inteira em qualquer fase; a parte sem sol é vermelho escuro. Na lua nova não há disco no jogo para cobrir: a
vermelha aparece escura com a borda acesa, como num eclipse, para o efeito não sumir uma noite em cada oito."""
import json, math, os, random
from pathlib import Path
from PIL import Image

ROOT = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else Path(__file__).resolve().parent.parent
RP = ROOT / "RP"
TEX = "textures/particle/fendas_lua_sangue"
N, TW, TH = 64, 256, 192
R = 31.0
CRATERAS = ((20, 19, 7.0), (42, 28, 4.5), (17, 42, 4.0), (45, 47, 5.5), (32, 52, 3.0), (50, 22, 2.8), (29, 32, 2.4), (35, 11, 2.6), (11, 28, 2.0), (54, 37, 2.0), (30, 43, 1.6), (44, 13, 1.5))
MARES = ((25, 22, 13, 10), (40, 41, 10, 12), (18, 45, 8, 7), (45, 17, 7, 6))
# (claro, mar, fundo, beira acesa, limbo)
ACESO = ((184, 28, 34), (146, 16, 26), (96, 8, 18), (232, 82, 66), (206, 44, 44))
SOMBRA = ((74, 9, 18), (62, 7, 15), (46, 4, 11), (98, 18, 26), (84, 12, 22))
FIO = (240, 74, 62)


def rgba(c, a=255):
    return (*c, a)


def disco(fase):
    """fase 0 = cheia; 4 = nova. Antes da nova a luz fica de um lado; depois, do outro"""
    rnd = random.Random(7)
    grao = [[rnd.random() for _ in range(N)] for _ in range(N)]
    im = Image.new("RGBA", (N, N))
    k = math.cos(fase / 8 * math.tau)  # 1 cheia, -1 nova
    lado = -1 if fase < 4 else 1
    for y in range(N):
        for x in range(N):
            px, py = x + .5 - N / 2, y + .5 - N / 2
            d = math.hypot(px, py)
            if d > R:
                continue
            corda = math.sqrt(max(0.0, R * R - py * py))
            aceso = fase == 0 or (fase != 4 and px * lado > -k * corda)
            claro, mar, fundo, beira, limbo = ACESO if aceso else SOMBRA
            c = claro
            for a, b, rx, ry in MARES:
                e = ((x + .5 - a) / rx) ** 2 + ((y + .5 - b) / ry) ** 2
                if e < 1 and (e < .72 or (x + y) % 2):
                    c = mar
            if grao[y // 2 * 2][x // 2 * 2] > .9:
                c = mar if c == claro else claro
            if d > R - 5 and (d > R - 3 or (x + y) % 2):
                c = limbo
            for a, b, q in CRATERAS:
                e = math.hypot(x + .5 - a, y + .5 - b)
                if e > q + 1:
                    continue
                virado = (x + .5 - a) + (y + .5 - b)
                if e > q - 1.1:                     # aro: aceso embaixo à direita, sombra em cima
                    c = beira if virado > 0 else fundo
                else:
                    c = fundo if virado < -q * .3 else mar
            if d > R - 1.3:
                c = FIO if fase == 4 or aceso else limbo
            im.putpixel((x, y), rgba(c))
    return im


def halo():
    """brilho que cai para fora; o miolo fica vazio, para não lavar o disco (o raio do disco é 64 / LUA_CEU.halo)"""
    im = Image.new("RGBA", (N, N))
    borda = 32 / 2.3
    for y in range(N):
        for x in range(N):
            d = math.hypot(x + .5 - 32, y + .5 - 32)
            if d < borda - 1.5 or d >= 32:
                continue
            q = max(0.0, 1 - (d - borda) / (32 - borda))
            a = min(1.0, (d - borda + 1.5) / 1.5) * q ** 2.2
            im.putpixel((x, y), (215, 30, 34, int(150 * min(1.0, a))))
    return im


def atlas():
    im = Image.new("RGBA", (TW, TH))
    for f in range(8):
        im.paste(disco(f), (f % 4 * N, f // 4 * N))
    im.paste(halo(), (0, 2 * N))
    return im


def particula(ident, material, uv, tam, alfa, vida):
    return {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": ident, "basic_render_parameters": {"material": material, "texture": TEX}},
        "components": {
            "minecraft:emitter_lifetime_once": {"active_time": 0.05},
            "minecraft:emitter_rate_instant": {"num_particles": 1},
            "minecraft:emitter_shape_point": {"offset": ["variable.ox", "variable.oy", "variable.oz"],
                                              "direction": ["variable.vx", "variable.vy", "variable.vz"]},
            "minecraft:particle_initial_speed": "variable.v",       # anda junto com o jogador
            "minecraft:particle_motion_dynamic": {},
            "minecraft:particle_lifetime_expression": {"max_lifetime": vida},
            "minecraft:particle_appearance_billboard": {"size": [tam, tam], "facing_camera_mode": "rotate_xyz",
                                                        "uv": {"texture_width": TW, "texture_height": TH, "uv": uv, "uv_size": [N, N]}},
            "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, alfa]},
        }}}


def main():
    (RP / "textures/particle").mkdir(parents=True, exist_ok=True)
    (RP / "particles").mkdir(parents=True, exist_ok=True)
    atlas().save(RP / f"{TEX}.png")
    P = {
        # opaco: duas partículas sobrepostas na troca parecem uma só
        "lua_sangue": particula("fendas:lua_sangue", "particles_blend", ["math.mod(variable.fase, 4) * 64", "math.floor(variable.fase / 4) * 64"],
                                f"variable.raio * {N / 2 / R:.4f}", "variable.alfa", "variable.vida"),
        # soma de luz: a subida de um completa a descida do anterior, sem piscar
        "lua_sangue_halo": particula("fendas:lua_sangue_halo", "particles_add", [0, 2 * N], "variable.halo",
                                     "variable.alfa * 0.5 * (1 - math.abs(2 * variable.particle_age / variable.particle_lifetime - 1))", 0.4),
    }
    for nome, d in P.items():
        (RP / f"particles/{nome}.json").write_text(json.dumps(d, indent=1) + "\n")
    print("lua do céu: 8 fases e 2 partículas")


if __name__ == "__main__":
    main()
