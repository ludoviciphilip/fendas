#!/usr/bin/env python3
"""Entidade da Semente Travessa (magia/sementes.ts move por script): uma sementinha com duas folhas e carinha atrevida.

fendas:estado: 0 quicando, 1 agarrada num pé, 2 flor. Tudo em caixas; a flor é o mesmo desenho com outras partes à vista.
"""
from ent_leve import RP, caixa, controlador, entidade, geometria, inteiro, osso, paleta, w

NOME = "semente_travessa"
CLIPES = ("pula", "agarra", "flor")
ESTADO = "query.property('fendas:estado')"
CASCA, CASCA_ESCURA, FOLHA, OLHO, BOCA, PETALA, MIOLO, BRANCO = range(8)

entidade(NOME, {"fendas:estado": inteiro(2)})

corpo = [caixa([-3, 1, -3], [6, 5, 6], CASCA), caixa([-2, 6, -2], [4, 1.5, 4], CASCA), caixa([-2, 0, -2], [4, 1, 4], CASCA_ESCURA)]
cara = [
    # olhos grandes, um mais fechado que o outro, e um sorriso torto: atrevida
    caixa([-2.2, 3.4, -3.2], [1.4, 1.8, .2], OLHO), caixa([.8, 3.4, -3.2], [1.4, 1.2, .2], OLHO),
    caixa([-1.9, 4.5, -3.3], [.6, .6, .1], BRANCO), caixa([1.1, 4.0, -3.3], [.6, .5, .1], BRANCO),
    caixa([-1.2, 2, -3.2], [2.4, .7, .2], BOCA), caixa([1.2, 2.5, -3.2], [.8, .7, .2], BOCA),
    caixa([.8, 4.9, -3.25], [1.8, .5, .2], CASCA_ESCURA),
]
ossos = [
    osso("semente", [0, 0, 0]),
    osso("corpo", [0, 1, 0], corpo, "semente"),
    osso("cara", [0, 3, -3], cara, "corpo"),
    osso("talo", [0, 7, 0], [caixa([-.5, 7, -.5], [1, 2.5, 1], FOLHA)], "semente"),
    osso("folha_e", [0, 9, 0], [caixa([-4.5, 9, -1.5], [4.5, .6, 3], FOLHA)], "talo", [0, 0, -22]),
    osso("folha_d", [0, 9, 0], [caixa([0, 9, -1.5], [4.5, .6, 3], FOLHA)], "talo", [0, 0, 22]),
]
petalas = [caixa([-2, 9.6, -6], [4, .5, 4], PETALA), caixa([-2, 9.6, 2], [4, .5, 4], PETALA),
           caixa([-6, 9.6, -2], [4, .5, 4], PETALA), caixa([2, 9.6, -2], [4, .5, 4], PETALA), caixa([-2, 9.6, -2], [4, 1.2, 4], MIOLO)]
ossos.append(osso("flor", [0, 9.6, 0], petalas, "talo"))
geometria(NOME, ossos, 2, 2)
paleta(RP / "textures" / "entity" / f"{NOME}.png", [
    (178, 128, 72, 255), (112, 74, 40, 255), (104, 190, 66, 255), (30, 22, 18, 255),
    (90, 30, 30, 255), (248, 158, 205, 255), (255, 214, 80, 255), (255, 255, 255, 255)])


def laco(tempo, ossos_anim):
    return {"loop": True, "animation_length": tempo, "bones": ossos_anim}


def onda(amp, tempo, eixo=2):
    v = lambda a: [a if i == eixo else 0 for i in range(3)]
    return {"0.0": v(-amp), str(tempo / 2): v(amp), str(tempo): v(-amp)}


w(RP / "animations" / f"{NOME}.animation.json", {"format_version": "1.8.0", "animations": {
    # estica no ar e achata no chão
    f"animation.fendas.{NOME}.pula": laco(.4, {"corpo": {"scale": {"0.0": [1.2, .8, 1.2], "0.2": [.88, 1.15, .88], "0.4": [1.2, .8, 1.2]}},
                                               "folha_e": {"rotation": onda(30, .4)}, "folha_d": {"rotation": onda(-30, .4)}}),
    f"animation.fendas.{NOME}.agarra": laco(.5, {"semente": {"rotation": onda(12, .5)}, "folha_e": {"rotation": [0, 0, 55]}, "folha_d": {"rotation": [0, 0, -55]}}),
    f"animation.fendas.{NOME}.flor": laco(2.0, {"talo": {"rotation": onda(7, 2.0)}, "flor": {"rotation": {"0.0": [0, 0, 0], "2.0": [0, 90, 0]}}}),
}})
ac = controlador(NOME, CLIPES, .15)
rc = f"controller.render.{NOME}"
w(RP / "render_controllers" / f"{NOME}.rc.json", {"format_version": "1.8.0", "render_controllers": {rc: {
    "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"],
    "part_visibility": [{"flor": f"{ESTADO} == 2"}]}}})
w(RP / "entity" / f"{NOME}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
    "identifier": f"fendas:{NOME}", "materials": {"default": "entity_alphatest"},
    "textures": {"default": f"textures/entity/{NOME}"}, "geometry": {"default": f"geometry.fendas.{NOME}"},
    "animations": {**{c: f"animation.fendas.{NOME}.{c}" for c in CLIPES}, "estado": ac},
    "scripts": {"animate": ["estado"]}, "render_controllers": [rc]}}})
print("semente travessa: entidade e visual")
