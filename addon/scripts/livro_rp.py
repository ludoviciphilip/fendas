#!/usr/bin/env python3
"""Parte RP do Livro Faminto. O gen_livro.py faz: `import livro_rp; livro_rp.gera_rp(RP)` (RP = pasta do pacote),
antes do bb_import.py, que exporta geometria, clipes e textura de art/blockbench/build_livro.py.

O BP (do gen_livro) precisa declarar, as duas com client_sync:
  fendas:estado int 0..6 (idle, surge, voa, morde, fecha, estoura, some)
  fendas:gula   int 0..8
A gula é um clipe à parte, em molang (o bb_import regrava livro_faminto.animation.json).
"""
import json
from pathlib import Path

NOME = "livro_faminto"
# fendas:estado 0..6 -> clipe
CLIPES = ("idle", "surge", "voa", "morde", "fecha", "estoura", "some")
# o acordar, o bote e o estouro entram secos
MISTURA = {"idle": .2, "surge": 0.0, "voa": .15, "morde": .05, "fecha": .1, "estoura": .03, "some": .05}

# ---------------- gula: quanto cada ponto mexe (coordenadas do .bbmodel: +X = direita da criatura)
CIMA_Y, BAIXO_Y = .18, -.10           # as capas se afastam (nunca se aproximam: os dentes não atravessam)
FOLHAS_X = .012                       # escala em x dos blocos de páginas
LOMBADA_S, LOMBADA_Y = .026, .04      # a lombada estica junto
MIOLO_X, MIOLO_Y = .012, .085         # o recheio de quando fecha
# folhas que saem, na ordem: a folha k aparece no ponto de gula k (deslocamento, giro)
FOLHAS = (
    ("pag1", (4.2, 0.0, 0.0), (0, 14, -8)),
    ("pag2", (-4.2, 0.0, 0.0), (0, -12, -7)),
    ("pag3", (-4.3, 0.0, 0.0), (0, 10, 9)),
    ("pag4", (4.2, 0.0, 0.0), (0, -16, 8)),
    ("pag5", (-2.4, 0.0, -3.6), (6, 26, 9)),
    ("pag6", (2.2, 0.0, -3.8), (-6, -24, -9)),
    ("pag7", (4.1, 0.0, 0.0), (0, 18, -11)),
    ("pag8", (-4.1, 0.0, 0.0), (0, -20, 11)),
)


def pose_gula(g):
    """a pose que a gula soma à do clipe (mesmo formato dos quadros de build_livro.py), para as prévias."""
    pose = {"cima": {"p": [0, CIMA_Y * g, 0]}, "baixo": {"p": [0, BAIXO_Y * g, 0]},
            "folhas_c": {"s": [1 + FOLHAS_X * g, 1, 1]}, "folhas_b": {"s": [1 + FOLHAS_X * g, 1, 1]},
            "lombada": {"s": [1, 1 + LOMBADA_S * g, 1], "p": [0, LOMBADA_Y * g, 0]},
            "miolo": {"s": [1 + MIOLO_X * g, 1 + MIOLO_Y * g, 1], "p": [0, LOMBADA_Y * g, 0]}}
    for k, (osso, d, r) in enumerate(FOLHAS):
        a = max(0.0, min(1.0, g - k))
        pose[osso] = {"p": [v * a for v in d], "r": [v * a for v in r]}
    return pose


def _molang_gula():
    """o mesmo de pose_gula, nas coordenadas do Bedrock (posição x e rotações x, y trocam de sinal)."""
    g = "v.gula"
    linear = lambda c, base=0.0: f"{base} + {c} * {g}" if c else base
    bones = {
        "cima": {"position": [0, linear(CIMA_Y), 0]},
        "baixo": {"position": [0, linear(BAIXO_Y), 0]},
        "folhas_c": {"scale": [linear(FOLHAS_X, 1.0), 1, 1]},
        "folhas_b": {"scale": [linear(FOLHAS_X, 1.0), 1, 1]},
        "lombada": {"scale": [1, linear(LOMBADA_S, 1.0), 1], "position": [0, linear(LOMBADA_Y), 0]},
        "miolo": {"scale": [linear(MIOLO_X, 1.0), linear(MIOLO_Y, 1.0), 1], "position": [0, linear(LOMBADA_Y), 0]},
    }
    for k, (osso, d, r) in enumerate(FOLHAS):
        a = f"math.clamp({g} - {k}, 0.0, 1.0)"
        por = lambda v: f"{v} * {a}" if v else 0
        bones[osso] = {"position": [por(-d[0]), por(d[1]), por(d[2])],
                       "rotation": [por(-r[0]), por(-r[1]), por(r[2])]}
    return bones


def _grava(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")


def gera_rp(rp):
    """Escreve em `rp` a entidade cliente, o controlador pelos 7 estados, o clipe da gula e os render
    controllers (corpo alphatest + brilho emissivo do olho)."""
    rp = Path(rp)
    ac = f"controller.animation.{NOME}.estado"
    estado = "query.property('fendas:estado')"
    _grava(rp / "animation_controllers" / f"{NOME}.ac.json", {"format_version": "1.10.0", "animation_controllers": {ac: {
        "initial_state": "idle",
        "states": {c: {"animations": [c], "blend_transition": MISTURA[c],
                       "transitions": [{outro: f"{estado} == {i}"} for i, outro in enumerate(CLIPES) if outro != c]}
                   for c in CLIPES}}}})

    _grava(rp / "animations" / f"{NOME}_gula.animation.json", {"format_version": "1.8.0", "animations": {
        f"animation.fendas.{NOME}.gula": {"loop": True, "bones": _molang_gula()}}})

    camadas = (("default", "entity_alphatest", NOME), ("glow", "entity_emissive_alpha", f"{NOME}_glow"))
    rc = f"controller.render.{NOME}"
    _grava(rp / "render_controllers" / f"{NOME}.rc.json", {"format_version": "1.8.0", "render_controllers": {
        f"{rc}_{k}": {"geometry": "Geometry.default", "materials": [{"*": f"Material.{k}"}], "textures": [f"Texture.{k}"]}
        for k, _, _ in camadas}})

    _grava(rp / "entity" / f"{NOME}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": f"fendas:{NOME}",
        "materials": {k: mat for k, mat, _ in camadas},
        "textures": {k: f"textures/entity/{tex}" for k, _, tex in camadas},
        "geometry": {"default": f"geometry.fendas.{NOME}"},
        "animations": {**{c: f"animation.fendas.{NOME}.{c}" for c in CLIPES}, "estado": ac,
                       "gula": f"animation.fendas.{NOME}.gula"},
        # a gula chega em degraus: v.gula corre atrás para as folhas saírem deslizando
        "scripts": {"initialize": ["v.gula = 0.0;"],
                    "pre_animation": ["v.gula = math.lerp(v.gula, query.property('fendas:gula'), "
                                      "math.min(1.0, query.delta_time * 10.0));"],
                    "animate": ["estado", "gula"]},
        "render_controllers": [f"{rc}_{k}" for k, _, _ in camadas],
    }}})
    print("livro faminto: entidade, controlador, gula e brilho do olho")
