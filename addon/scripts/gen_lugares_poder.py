#!/usr/bin/python3
"""Blocos, texturas e partículas dos quatro lugares de poder (world/lugares_poder_obra.ts). Roda no build.sh depois do
gen_feixe (que reescreve o flipbook_textures.json) e do gen_focos.

- fendas:brasa_fenda: a brasa lenta de dentro da fenda (não fere nem põe fogo)
- fendas:veio_raio: a luz violeta que sobe devagar por dentro do tronco (4 fases encadeadas: y % 4)
- fendas:gelo_manso: chão da poça congelada, sem escorregar nem derreter
- fendas:luz_foco_{brasa,geada,raio,lua,breu}: luz pontual invisível
- partículas fendas:poder_*
"""
import json
import math
import random

from PIL import Image

from gen_abadia_luz import RP, particula
from gen_alq_luz import pinta, solta

BP = RP.parent / "BP"
TEX = "textures/particle/fendas_poder"
LADO = (128, 32)
COR = ["variable.r", "variable.g", "variable.b"]
QUADROS = 24
FASES = 4

# nome -> (cor, nível)
FOCOS = {"brasa": ("#FF6418", 15), "geada": ("#6FE4FF", 15), "raio": ("#9A4DFF", 15), "lua": ("#C4D2FF", 13), "breu": ("#B49CFF", 14), "geada_fraca": ("#6FE4FF", 14), "lua_fraca": ("#D8E2FF", 14)}
# pontual (com sombra) só nos pontos fortes, um ou dois por lugar; o apoio é estático, que custa menos
APOIO = ("breu", "geada_fraca", "lua_fraca")


def grava(p, o):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(o, indent=1, ensure_ascii=False) + "\n")


def mistura(a, b, k):
    k = max(0.0, min(1.0, k))
    return tuple(int(x + (y - x) * k) for x, y in zip(a, b))


def rampa(cores, k):
    k = max(0.0, min(0.999, k)) * (len(cores) - 1)
    i = int(k)
    return mistura(cores[i], cores[i + 1], k - i)


def granulos(semente, escala):
    """ruído 16x16 que emenda nas bordas"""
    r = random.Random(semente)
    n = 16 // escala
    g = [[r.random() for _ in range(n)] for _ in range(n)]

    def em(x, y):
        fx, fy = x / escala, y / escala
        i, j = int(fx), int(fy)
        a, b = fx - i, fy - j
        v = lambda p, q: g[q % n][p % n]
        return (v(i, j) * (1 - a) + v(i + 1, j) * a) * (1 - b) + (v(i, j + 1) * (1 - a) + v(i + 1, j + 1) * a) * b
    return em


def brasa(fase, q):
    """carvão rachado com o fundo em brasa; respira devagar, cada fase num tempo"""
    n1, n2 = granulos(11 + fase, 4), granulos(29 + fase, 2)
    im = Image.new("RGBA", (16, 16))
    t = q / QUADROS * math.tau + fase * 1.7
    for y in range(16):
        for x in range(16):
            k = n1(x, y) * .65 + n2(x, y) * .35
            sopro = .09 * math.sin(t + n1(y, x) * 6)
            v = (k - .22) * 1.55 + sopro
            im.putpixel((x, y), (*rampa([(38, 12, 8), (105, 24, 6), (196, 58, 8), (246, 118, 18), (255, 196, 70)], v), 255))
    return im


def veio(fase, q):
    """a carne da árvore em luz violeta, com fios brancos tortos; a faixa clara sobe e passa para o bloco de cima"""
    n1, n2, n3 = granulos(41 + fase, 4), granulos(53 + fase, 2), granulos(67, 8)
    im = Image.new("RGBA", (16, 16))
    for y in range(16):
        for x in range(16):
            # altura dentro da volta de 4 blocos: 0 no pé da fase 0
            alt = (fase * 16 + (15 - y)) / 64
            onda = max(0, math.cos((alt - q / QUADROS) * math.tau)) ** 3
            torto = x + (n3(x, y) - .5) * 9
            fio = n1(int(torto) % 16, y // 2) * .6 + n2(x, y) * .4
            k = (fio - .34) * 1.9 + onda * .45
            im.putpixel((x, y), (*rampa([(48, 24, 64), (96, 48, 156), (170, 112, 240), (226, 196, 255), (255, 252, 255)], k), 255))
    return im


def claro(fase):
    """gelo que sobe: pálido, com fios verticais"""
    n1, n2 = granulos(91 + fase, 2), granulos(17 + fase, 8)
    im = Image.new("RGBA", (16, 16))
    for y in range(16):
        for x in range(16):
            k = n1(x, y // 4) * .65 + n2(x, y) * .35
            im.putpixel((x, y), (*rampa([(144, 210, 234), (182, 232, 246), (214, 246, 253), (242, 254, 255)], (k - .15) * 1.3), 255))
    return im


def gelo(fase):
    """gelo de poça: liso, com rachaduras brancas"""
    n1, n2 = granulos(5 + fase, 8), granulos(77 + fase, 2)
    r = random.Random(100 + fase)
    im = Image.new("RGBA", (16, 16))
    for y in range(16):
        for x in range(16):
            c = rampa([(92, 156, 212), (122, 186, 232), (156, 212, 244)], n1(x, y) * .8 + n2(x, y) * .2)
            im.putpixel((x, y), (*c, 255))
    for _ in range(1 + fase % 3):
        x, y = r.randrange(16), r.randrange(16)
        dx, dy = r.choice((1, -1)), r.choice((1, -1))
        for i in range(r.randint(5, 11)):
            im.putpixel((x % 16, y % 16), (214, 240, 255, 255))
            x, y = x + (dx if r.random() < .8 else 0), y + (dy if r.random() < .5 else 0)
    return im


BLOCOS = {
    # nome: (quadros por fase ou 1, emissão, ticks por quadro, MER, função)
    "brasa_fenda": (QUADROS, 9, 5, [0, 190, 220], brasa),
    "veio_raio": (QUADROS, 11, 3, [0, 200, 200], veio),
    "gelo_manso": (1, 0, 1, [30, 6, 60], lambda f, q: gelo(f)),
    "gelo_alto": (1, 9, 1, [0, 70, 70], lambda f, q: claro(f)),
}


NOMES = {"brasa_fenda": "Brasa da fenda", "veio_raio": "Veio do raio", "gelo_manso": "Gelo manso", "gelo_alto": "Gelo que sobe"}


def main():
    tt = json.loads((RP / "textures/terrain_texture.json").read_text())
    bj = json.loads((RP / "blocks.json").read_text())
    pf = RP / "textures/flipbook_textures.json"
    fb = [e for e in (json.loads(pf.read_text()) if pf.exists() else []) if not e["atlas_tile"].startswith(("fendas_brasa_fenda", "fendas_veio_raio"))]
    luz = json.loads((RP / "local_lighting/local_lighting.json").read_text())
    for nome, (quadros, emissao, ticks, mer, fn) in BLOCOS.items():
        for f in range(FASES):
            n = f"fendas_{nome}_{f}"
            tira = Image.new("RGBA", (16, 16 * quadros))
            for q in range(quadros):
                tira.paste(fn(f, q), (0, 16 * q))
            tira.save(RP / f"textures/blocks/{n}.png")
            grava(RP / f"textures/blocks/{n}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": n, "metalness_emissive_roughness": mer}})
            tt["texture_data"][n] = {"textures": f"textures/blocks/{n}"}
            if quadros > 1:
                fb.append({"flipbook_texture": f"textures/blocks/{n}", "atlas_tile": n, "ticks_per_frame": ticks})
        mat = lambda f: {"*": {"texture": f"fendas_{nome}_{f}", "render_method": "opaque"}}
        comps = {"minecraft:geometry": "minecraft:geometry.full_block", "minecraft:material_instances": mat(0),
                 "minecraft:destructible_by_mining": {"seconds_to_destroy": 2}, "minecraft:map_color": "#3a2030"}
        comps["minecraft:display_name"] = NOMES[nome]
        if emissao:
            comps["minecraft:light_emission"] = emissao
        grava(BP / f"blocks/{nome}.json", {"format_version": "1.26.0", "minecraft:block": {
            "description": {"identifier": "fendas:" + nome, "menu_category": {"category": "none"}, "states": {"fendas:fase": list(range(FASES))}},
            "components": comps,
            "permutations": [{"condition": f"q.block_state('fendas:fase') == {f}", "components": {"minecraft:material_instances": mat(f)}} for f in range(1, FASES)]}})
        bj["fendas:" + nome] = {"sound": "glass" if nome.startswith("gelo") else "stone"}
    for cor, (hexa, nivel) in FOCOS.items():
        ident = "fendas:luz_foco_" + cor
        grava(BP / f"blocks/luz_foco_{cor}.json", {"format_version": "1.26.0", "minecraft:block": {
            "description": {"identifier": ident, "menu_category": {"category": "none"}},
            "components": {
                "minecraft:geometry": "minecraft:geometry.full_block",
                "minecraft:material_instances": {"*": {"texture": "fendas_vazio", "render_method": "alpha_test", "ambient_occlusion": False, "face_dimming": False}},
                "minecraft:collision_box": False, "minecraft:selection_box": False,
                "minecraft:light_emission": nivel, "minecraft:light_dampening": 0, "minecraft:replaceable": {},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0}, "minecraft:destructible_by_explosion": {"explosion_resistance": 0}}}})
        luz["minecraft:local_light_settings"][ident] = {"light_color": hexa, "light_type": "static_light" if cor in APOIO else "point_light"}
        bj[ident] = {"textures": "fendas_vazio", "sound": "glass"}
    for ident, cor in (("fendas:brasa_fenda", "#FF6418"), ("fendas:veio_raio", "#9A4DFF"), ("fendas:gelo_alto", "#8FEFFF")):
        luz["minecraft:local_light_settings"][ident] = {"light_color": cor, "light_type": "static_light"}
    grava(RP / "textures/terrain_texture.json", tt)
    grava(pf, fb)
    grava(RP / "blocks.json", bj)
    grava(RP / "local_lighting/local_lighting.json", luz)
    particulas()
    print("lugares de poder:", len(BLOCOS), "blocos,", len(FOCOS), "focos de luz")


# ---------------- partículas ----------------
def halo(u, v):
    return max(0, 1 - math.hypot(u, v)) ** 1.7


def facho(u, v):
    """facho do luar: miolo firme, borda macia, pontas quase inteiras (os trechos se emendam)"""
    ponta = min(1, (1 - abs(u)) * 5 + .25)
    return (max(0, 1 - abs(v)) ** 1.3 * .75 + (.5 if abs(v) < .2 else 0)) * ponta


def baforada(u, v):
    r = math.hypot(u, v) + .14 * math.sin(u * 6 + v * 4) * math.sin(v * 7)
    t = max(0, min(1, (r - .2) / .75))
    return 1 - t * t * (3 - 2 * t)


def pedra_img():
    n = granulos(9, 2)
    im = Image.new("RGBA", (32, 32))
    for y in range(32):
        for x in range(32):
            u, v = abs(x - 15.5), abs(y - 15.5)
            if u < 12 and v < 12 and u + v < 20:
                k = .55 + .45 * n(x // 2, y // 2) - (.2 if y > 20 else 0) + (.2 if y < 9 else 0)
                im.putpixel((x, y), (int(112 * k), int(108 * k), int(124 * k), 255))
    return im


def particulas():
    (RP / "textures/particle").mkdir(parents=True, exist_ok=True)
    (RP / "particles").mkdir(parents=True, exist_ok=True)
    im = Image.new("RGBA", LADO)
    for i, q in enumerate((pinta(halo), pinta(facho), pinta(baforada), pedra_img())):
        im.paste(q, (32 * i, 0))
    im.save(RP / f"{TEX}.png")
    idade = "(variable.particle_age / variable.particle_lifetime)"
    some = f"math.clamp(math.min({idade} * 5, (1 - {idade}) * 3), 0, 1)"

    def mover(nome, quadro, material, raio, vida, tamanho, vel, direcao, acel, arrasto, alfa, giro=False):
        d = solta(nome, 0, material, 1, raio, vida, tamanho, vel, direcao, acel, arrasto, alfa, giro=giro)
        d["particle_effect"]["description"]["basic_render_parameters"]["texture"] = TEX
        d["particle_effect"]["components"]["minecraft:particle_appearance_billboard"]["uv"] = {
            "texture_width": LADO[0], "texture_height": LADO[1], "uv": [32 * quadro, 0], "uv_size": [32, 32]}
        return d

    P = {
        "poder_halo": particula("fendas:poder_halo", [0, 0], [32, 32], ["variable.rx", "variable.rz"], COR,
                                {"facing_camera_mode": "rotate_xyz"}, tex=TEX, lado=LADO),
        "poder_facho": particula("fendas:poder_facho", [32, 0], [32, 32], ["variable.meio", "variable.larg"], COR,
                                 {"facing_camera_mode": "lookat_direction",
                                  "direction": {"mode": "custom_direction", "custom_direction": ["variable.dx", "variable.dy", "variable.dz"]}}, tex=TEX, lado=LADO),
        "poder_brasa": mover("poder_brasa", 0, "particles_add", 1.2, 4.0, "0.1 + variable.particle_random_1 * 0.08", 0.5,
                             ["math.random(-0.3, 0.3)", 1, "math.random(-0.3, 0.3)"], [0, 0.12, 0], 0.25, some),
        "poder_nevoa": mover("poder_nevoa", 2, "particles_blend", 0.8, 8.0, "2.2 + 1.2 * variable.particle_random_1", 0.12,
                             ["math.random(-1, 1)", "0.15", "math.random(-1, 1)"], [0, 0, 0], 0.15, f"0.3 * {some}"),
        "poder_faisca": mover("poder_faisca", 0, "particles_add", 1.0, 1.2, "0.13", 0.9,
                              ["math.random(-1, 1)", "math.random(-0.2, 1)", "math.random(-1, 1)"], [0, 0, 0], 1.0, some),
        "poder_pedra": mover("poder_pedra", 3, "particles_alpha", 0.1, 8.0, "0.22 + 0.16 * variable.particle_random_1", 0.0,
                             [0, 1, 0], [0, "0.16 * math.cos(variable.particle_age * 45)", 0], 0.0, "1"),
    }
    for nome, d in P.items():
        (RP / f"particles/{nome}.json").write_text(json.dumps(d, indent=1) + "\n")


if __name__ == "__main__":
    main()
