#!/usr/bin/env python3
"""Entidade do Livro Faminto (magia/livro.ts move por script). Contrato com o modelo em docs/MAGIA.md.

Aqui sai o BP. O lado visual do modelo vem de livro_rp.py (`livro_rp.gera_rp(RP)`), e o bb_import.py, que roda depois,
exporta geometria, textura e clipes. Sem livro_rp.py, vale o desenho provisório feito aqui, em caixas.
"""
import importlib.util

from ent_leve import HERE, RP, caixa, controlador, entidade, geometria, inteiro, osso, paleta, w

NOME = "livro_faminto"
# fendas:estado 0..6 -> clipe
CLIPES = ("idle", "surge", "voa", "morde", "fecha", "estoura", "some")
GULA = "query.property('fendas:gula')"

entidade(NOME, {"fendas:estado": inteiro(6), "fendas:gula": inteiro(8)})
def provisorio():
    CAPA, FOLHA, DENTE, OLHO, PUPILA, FITA = range(6)
    # o livro é uma boca: duas capas presas atrás (+z), abrindo para a frente (-z)
    cima = [caixa([-7, 9, -6], [14, 2, 11], CAPA), caixa([-6, 7, -5], [12, 2, 9], FOLHA)]
    cima += [caixa([x, 5.5, -5], [1.5, 1.5, 1], DENTE) for x in (-5, -2, 1, 4)]
    cima += [caixa([x, 11, -4], [3, 2, 3], OLHO) for x in (-5, 2)]
    cima += [caixa([x + 1, 11.5, -4.3], [1, 1.2, .4], PUPILA) for x in (-5, 2)]
    baixo = [caixa([-7, 2, -6], [14, 2, 11], CAPA), caixa([-6, 4, -5], [12, 1.5, 9], FOLHA)]
    baixo += [caixa([x, 5.5, -5], [1.5, 1.5, 1], DENTE) for x in (-3.5, -.5, 2.5)]
    ossos = [osso("livro", [0, 6, 0]),
             osso("lombada", [0, 6, 5], [caixa([-7, 2, 5], [14, 9, 2], CAPA), caixa([-1, 0, 6], [2, 4, .5], FITA)], "livro"),
             osso("capa_cima", [0, 6.5, 5], cima, "livro"), osso("capa_baixo", [0, 6, 5], baixo, "livro")]
    for i in range(1, 9):
        lado = -1 if i % 2 else 1
        ossos.append(osso(f"pagina_{i}", [lado * 6, 6, 0], [caixa([lado * 8 - 2.5, 3 + (i - 1) // 2 * 1.8, -3 + i % 3], [5, .3, 4], FOLHA)], "livro", [0, 0, lado * (8 + i * 3)]))
    geometria(NOME, ossos)
    paleta(RP / "textures" / "entity" / f"{NOME}.png", [(96, 36, 118, 255), (240, 230, 204, 255), (255, 255, 246, 255), (255, 214, 90, 255), (30, 12, 36, 255), (200, 50, 60, 255)])

    def boca(a):
        return {"rotation": [-a, 0, 0]}, {"rotation": [a, 0, 0]}

    def clipe(tempo, quadros, laco=False, extra=None):
        c, b = {}, {}
        for t, a in quadros:
            c[str(t)], b[str(t)] = [-a, 0, 0], [a, 0, 0]
        d = {"loop": laco or "hold_on_last_frame", "animation_length": tempo, "bones": {"capa_cima": {"rotation": c}, "capa_baixo": {"rotation": b}}}
        if extra:
            d["bones"]["livro"] = extra
        return d

    treme = {str(round(i * .1, 1)): [0, 0, 8 if i % 2 else -8] for i in range(9)}
    anim = {
        "idle": clipe(1.2, ((0, 4), (.6, 10), (1.2, 4)), True, {"position": {"0.0": [0, 0, 0], "0.6": [0, 1, 0], "1.2": [0, 0, 0]}}),
        "surge": clipe(.6, ((0, 0), (.35, 40), (.6, 14)), extra={"scale": {"0.0": .1, "0.45": 1.15, "0.6": 1}, "rotation": {"0.0": [0, 360, 0], "0.6": [0, 0, 0]}}),
        "voa": clipe(.5, ((0, 4), (.25, 30), (.5, 4)), True),
        "morde": clipe(.4, ((0, 45), (.1, 50), (.15, 0), (.4, 6)), extra={"position": {"0.0": [0, 0, 2], "0.15": [0, 0, -4], "0.4": [0, 0, 0]}}),
        "fecha": clipe(.8, ((0, 6), (.15, 0), (.8, 0)), extra={"rotation": treme, "scale": {"0.0": 1, "0.8": 1.3}}),
        "estoura": clipe(.4, ((0, 0), (.1, 70), (.4, 60)), extra={"scale": {"0.0": 1.3, "0.1": 1.45, "0.4": .9}}),
        "some": clipe(.6, ((0, 20), (.6, 0)), extra={"scale": {"0.0": .9, "0.6": 0}, "rotation": {"0.0": [0, 0, 0], "0.6": [0, 540, 0]}}),
    }
    w(RP / "animations" / f"{NOME}.animation.json", {"format_version": "1.8.0", "animations": {f"animation.fendas.{NOME}.{k}": v for k, v in anim.items()}})

    ac = controlador(NOME, CLIPES)
    rc = f"controller.render.{NOME}"
    w(RP / "render_controllers" / f"{NOME}.rc.json", {"format_version": "1.8.0", "render_controllers": {rc: {
        "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"],
        "part_visibility": [{f"pagina_{i}": f"{GULA} >= {i}"} for i in range(1, 9)]}}})
    w(RP / "entity" / f"{NOME}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": f"fendas:{NOME}", "materials": {"default": "entity_alphatest"},
        "textures": {"default": f"textures/entity/{NOME}"}, "geometry": {"default": f"geometry.fendas.{NOME}"},
        "animations": {**{c: f"animation.fendas.{NOME}.{c}" for c in CLIPES}, "estado": ac},
        # quanto mais comeu, mais inchado
        "scripts": {"animate": ["estado"], "scale": f"1 + {GULA} * 0.035"},
        "render_controllers": [rc]}}})


if importlib.util.find_spec("livro_rp") or (HERE / "livro_rp.py").exists():
    import livro_rp

    livro_rp.gera_rp(RP)
    print("livro faminto: entidade e visual do modelo")
else:
    provisorio()
    print("livro faminto: entidade e visual provisório")
