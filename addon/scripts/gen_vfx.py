#!/usr/bin/python3
"""Efeitos em entidade (0.13.21): malhas grandes com textura desenhada quadro a quadro, no estilo dos cortes de anime.
Cada efeito = modelo + N quadros PNG + entidade que troca de quadro pelo tempo de vida e some sozinha (src/core/vfx.ts).
Pixels duros e emissivos (entity_emissive_alpha); o último quadro é vazio. Chamado no build.sh."""
import json, os
from pathlib import Path
import numpy as np
from PIL import Image

ADDON = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else Path(__file__).resolve().parent.parent
BP, RP = ADDON / "BP", ADDON / "RP"
TEX = RP / "textures/entity/vfx"
FPS = 24
h = lambda s: [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in s.split()]
# do mais quente (frente do corte) ao mais frio (fiapos)
VENTO = h("ffffff e4fff6 a8f7dc 5fdcc0 2fa3a0 1d6478")


def pinta(calor, pal):
    """calor 0..1 por pixel (0 = vazio) -> RGBA de pixels duros"""
    n = len(pal)
    i = np.clip(((1 - calor) * n).astype(int), 0, n - 1)
    out = np.zeros(calor.shape + (4,), np.uint8)
    out[..., :3] = np.array(pal, np.uint8)[i]
    out[..., 3] = np.where(calor > 0, 255, 0)
    out[calor <= 0] = 0
    return Image.fromarray(out)


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def fios(rng, n):
    """por fio: atraso, comprimento e força; fios vizinhos parecidos formam mechas"""
    r = np.convolve(rng.random(n + 4), np.ones(3) / 3, "same")[2:-2]
    return rng.random(n) * .22, .45 + r * .75, .45 + .55 * rng.random(n)


def lua(N=11, T=112, arco=215, seed=3):
    """corte em lua: a frente varre o arco e o rastro se rasga em fiapos; a borda de fora é a mais quente"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:T, 0:T] + .5
    dx, dy = x - T / 2, T / 2 - y
    raio = np.hypot(dx, dy) / (T / 2)
    # 0 no começo do corte (direita), 1 no fim (esquerda), com a frente do jogador em cima
    ang = ((np.degrees(np.arctan2(dy, dx)) + (arco - 180) / 2) % 360) / arco
    F = 34
    faixa = np.clip((raio * F).astype(int), 0, F - 1)
    atraso, comp, forca = fios(rng, F)
    ruido = rng.random((F, 48))
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        frente = suave(0, .42, t + .1) * 1.25
        solta = suave(.3, 1, t)
        a = ang + atraso[faixa] * .35
        atras = (frente - a) / (comp[faixa] * (1.15 - .3 * solta))       # 0 na frente, 1 na ponta do rastro
        larg = .5 + .5 * np.sin(np.clip(ang, 0, 1) * np.pi) ** .6         # afina nas pontas
        dentro = 1 - .56 * larg * (1 - .35 * solta)
        vivo = (ang <= 1) & (atras >= 0) & (atras <= 1) & (raio <= .985) & (raio >= dentro)
        fundo = np.clip((raio - dentro) / np.maximum(.985 - dentro, .01), 0, 1)          # 0 dentro, 1 na borda
        calor = (1 - atras) * .55 + fundo ** 1.5 * .6 - .55 * solta * (1 - fundo * .5)
        n = ruido[faixa, np.clip((ang * 47).astype(int), 0, 47)]
        some = n * forca[faixa] < (atras * .45 + solta * .72 - fundo * .3)  # rasga primeiro por dentro e atrás
        calor = np.where(vivo & ~some, np.clip(calor, .03, 1), 0)
        quadros.append(pinta(calor, VENTO))
    return quadros + [Image.new("RGBA", (T, T))]


def faixa(N=12, W=128, H=20, seed=5, voltas=1):
    """cinta que envolve um cilindro (emenda nas pontas): riscos de vento correndo, para o funil e a broca"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W]
    fase, comp, forca = rng.random(H), .25 + .5 * rng.random(H), rng.random(H)
    fase2 = rng.random(H)
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        vida = suave(0, .18, t + .06) * (1 - suave(.62, 1, t))
        calor = np.zeros((H, W))
        for f, c, m in ((fase, comp, 1), (fase2, comp * .5, .8)):
            u = (x / W * voltas + f[y] + y * .035 - t * 1.7 * m) % 1      # inclinados: sobem enrolando
            p = 1 - u / np.maximum(c[y] * vida, .001)
            calor = np.maximum(calor, np.where((p > 0) & (forca[y] > .22 + .6 * (1 - vida)), .15 + .85 * p, 0))
        quadros.append(pinta(np.clip(calor, 0, 1), VENTO))
    return quadros + [Image.new("RGBA", (W, H))]


def onda(N=11, T=128, seed=9):
    """anel que abre no chão e se quebra em labaredas"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:T, 0:T] + .5
    dx, dy = x - T / 2, y - T / 2
    raio, ang = np.hypot(dx, dy) / (T / 2), (np.arctan2(dy, dx) / (2 * np.pi)) % 1
    A = 90
    setor = (((ang + raio * .22) % 1) * A).astype(int) % A                # labaredas curvadas pelo giro
    alto = np.convolve(np.tile(rng.random(A), 3), np.ones(3) / 3, "same")[A:2 * A]
    corta = rng.random((A, 24))
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        borda = .12 + .86 * (1 - (1 - t) ** 2.4)
        solta = suave(.35, 1, t)
        cauda = (.16 + .5 * alto[setor]) * (1 - .3 * t)
        p = (borda - raio) / cauda
        vivo = (p >= 0) & (p <= 1)
        some = corta[setor, np.clip((raio * 23).astype(int), 0, 23)] < p * .55 + solta * .8
        quadros.append(pinta(np.where(vivo & ~some, np.clip(1.05 - p * .9 - solta * .5, .03, 1), 0), VENTO))
    return quadros + [Image.new("RGBA", (T, T))]


def plano(nome, lado, tex, inclina=(0, 0, 0), y=0, pai=None):
    """folha deitada, vista dos dois lados; o alto da textura aponta para a frente da entidade"""
    uv = {"uv": [0, 0], "uv_size": [tex, tex]}
    return {"name": nome, **({"parent": pai} if pai else {}), "pivot": [0, y, 0], "rotation": list(inclina),
            "cubes": [{"origin": [-lado / 2, y, -lado / 2], "size": [lado, 0, lado], "uv": {"up": uv}}]}  # uma face só: o material já mostra os dois lados


def aro(nome, raio, alto, y, W, H, lados=16, pai=None):
    """cilindro de placas com a cinta em volta"""
    w = 2 * raio * np.tan(np.pi / lados) * 1.01
    s = W / lados
    return {"name": nome, **({"parent": pai} if pai else {}), "pivot": [0, y, 0], "cubes": [
        {"origin": [round(-w / 2, 3), y, round(-raio, 3)], "size": [round(w, 3), alto, 0], "pivot": [0, y, 0], "rotation": [0, i * 360 / lados, 0],
         "uv": {"north": {"uv": [i * s, 0], "uv_size": [s, H]}}} for i in range(lados)]}


def giro(v): return {"rotation": [0, f"query.life_time * {v}", 0]}


def cresce(de, em_t): return {"scale": f"math.lerp({de}, 1.0, math.min(1.0, query.life_time / {em_t}))"}


FAIXA = (128, 20)
funil_r = [(9, 0), (13, 13), (19, 26), (27, 39), (36, 52)]
broca_r = [(26, 0), (21, 18), (16, 36), (11, 54), (7, 72), (3.5, 90)]
EFEITOS = {
    # corte: três folhas quase juntas dão espessura; `fendas:rola` tomba o corte
    "corte": dict(quadros=lua(), tam=(112, 112), dura=11, bones=[{"name": "raiz", "pivot": [0, 0, 0]}] + [
        plano("a", 92, 112, (0, 0, 0), 0, "raiz"), plano("b", 84, 112, (5, 0, 3), 1.5, "raiz"), plano("c", 76, 112, (-5, 0, -4), -1.5, "raiz")],
        anim={"raiz": {"rotation": [0, 0, "query.property('fendas:rola')"], "scale": "math.lerp(0.72, 1.06, math.min(1.0, query.life_time * 4.0))"}}),
    "funil": dict(quadros=faixa(), tam=FAIXA, dura=20, bones=[{"name": "raiz", "pivot": [0, 0, 0]}] + [
        b for i, (r, y) in enumerate(funil_r) for b in (aro(f"f{i}", r, 15, y, *FAIXA, pai="raiz"), aro(f"d{i}", r * .66, 15, y + 3, *FAIXA, pai="raiz"))],
        anim={"raiz": cresce(.25, .22), **{f"f{i}": giro(900 - i * 110) for i in range(5)}, **{f"d{i}": giro(1200 - i * 120) for i in range(5)}}),
    # broca: o mesmo vento num cone comprido, deitado para a frente
    "broca": dict(quadros=faixa(seed=8), tam=FAIXA, dura=13, bones=[{"name": "raiz", "pivot": [0, 0, 0]}, {"name": "deita", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [90, 0, 0]}] + [
        aro(f"f{i}", r, 20, y, *FAIXA, pai="deita") for i, (r, y) in enumerate(broca_r)],
        anim={"raiz": {"scale": ["1.0", "1.0", "math.lerp(0.2, 1.0, math.min(1.0, query.life_time / 0.13))"]}, **{f"f{i}": giro(1100 + i * 160) for i in range(6)}}),
    "onda": dict(quadros=onda(), tam=(128, 128), dura=11, bones=[{"name": "raiz", "pivot": [0, 0, 0]}, plano("a", 128, 128, y=1, pai="raiz"), plano("b", 104, 128, (0, 40, 0), 5, "raiz")],
                 anim={"raiz": giro(90)}),
}


def grava(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=1) + "\n")


def main():
    TEX.mkdir(parents=True, exist_ok=True)
    rcs, anims, dura = {}, {}, {}
    for n, E in EFEITOS.items():
        N = len(E["quadros"])
        for k, q in enumerate(E["quadros"]):
            q.save(TEX / f"{n}_{k}.png")
            grava(TEX / f"{n}_{k}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": f"{n}_{k}", "metalness_emissive_roughness": [0, 255, 255]}})
        seg = E["dura"] / 20
        dura[n] = E["dura"]
        grava(RP / f"models/entity/fendas_vfx_{n}.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [{"description": {
            "identifier": f"geometry.fendas.vfx_{n}", "texture_width": E["tam"][0], "texture_height": E["tam"][1],
            "visible_bounds_width": 14, "visible_bounds_height": 12, "visible_bounds_offset": [0, 2, 0]}, "bones": E["bones"]}]})
        rcs[f"controller.render.fendas_vfx_{n}"] = {
            "arrays": {"textures": {"Array.q": [f"Texture.q{k}" for k in range(N)]}}, "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
            "textures": [f"Array.q[math.min({N - 1}, math.floor(query.life_time * {round((N - 1) / (seg - .05), 2)}))]"]}
        anims[f"animation.fendas.vfx_{n}"] = {"loop": True, "animation_length": 10, "bones": E["anim"]}
        grava(RP / f"entity/vfx_{n}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
            "identifier": f"fendas:vfx_{n}", "materials": {"default": "entity_emissive_alpha"}, "textures": {f"q{k}": f"textures/entity/vfx/{n}_{k}" for k in range(N)},
            "geometry": {"default": f"geometry.fendas.vfx_{n}"}, "animations": {"vive": f"animation.fendas.vfx_{n}"},
            "scripts": {"scale": "query.property('fendas:tam')", "animate": ["vive"]}, "render_controllers": [f"controller.render.fendas_vfx_{n}"]}}})
        grava(BP / f"entities/vfx_{n}.json", {"format_version": "1.21.60", "minecraft:entity": {"description": {
            "identifier": f"fendas:vfx_{n}", "is_spawnable": False, "is_summonable": True, "is_experimental": False, "properties": {
                "fendas:rola": {"type": "float", "range": [-180.0, 180.0], "default": 0.0, "client_sync": True},
                "fendas:tam": {"type": "float", "range": [0.1, 6.0], "default": 1.0, "client_sync": True}}},
            "components": {"minecraft:type_family": {"family": ["fendas_vfx", "inanimate"]}, "minecraft:collision_box": {"width": 0.01, "height": 0.01}, "minecraft:health": {"value": 1, "max": 1},
                           "minecraft:physics": {"has_gravity": False, "has_collision": False}, "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                           "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]}, "minecraft:fire_immune": {},
                           "minecraft:timer": {"looping": False, "time": 3, "time_down_event": {"event": "fendas:some"}}},
            "component_groups": {"fendas:some": {"minecraft:instant_despawn": {}}}, "events": {"fendas:some": {"add": {"component_groups": ["fendas:some"]}}}}})
    grava(RP / "render_controllers/fendas_vfx.rc.json", {"format_version": "1.10.0", "render_controllers": rcs})
    grava(RP / "animations/fendas_vfx.animation.json", {"format_version": "1.8.0", "animations": anims})
    (ADDON / "src/core/vfx_dados.ts").write_text("// gerado por scripts/gen_vfx.py: duração de cada efeito, em ticks\nexport const VFX_DURA = " + json.dumps(dura) + " as const;\n")
    print("gen_vfx:", ", ".join(f"{n} {len(E['quadros'])} quadros" for n, E in EFEITOS.items()))


def folha(p):
    linhas = [[q.resize((q.width * 150 // q.width, q.height * 150 // q.width), 0) for q in E["quadros"][:-1]] for E in EFEITOS.values()]
    S = Image.new("RGB", (155 * 11, 640), (38, 44, 66)); y = 4
    for L in linhas:
        for i, q in enumerate(L): S.paste(q, (i * 155 + 2, y), q)
        y += L[0].height + 8
    S.crop((0, 0, S.width, y)).save(p)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1: folha(sys.argv[1])
    else: main()
