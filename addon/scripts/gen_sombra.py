#!/usr/bin/env python3
"""Entidade da Sombra Desobediente (magia/sombra.ts move por script): a silhueta do inimigo em preto, de olhos claros.

É um desenho nosso com seis formas (vulto, esqueleto, aranha, creeper, quadrúpede, brutamontes) em vez de uma cópia do
bicho: assim não há saque, experiência, som nem chefe duplicado. fendas:forma escolhe qual aparece, fendas:porte o
tamanho, fendas:estado o clipe: 0 ronda, 1 surge, 2 golpe, 3 deboche, 4 some, 5 golpe errado.
"""
from ent_leve import RP, caixa, controlador, entidade, geometria, inteiro, osso, paleta, png, w

NOME = "sombra_desobediente"
CLIPES = ("ronda", "surge", "golpe", "deboche", "some", "errado")
BREU, ROXO, OLHO = range(3)

entidade(NOME, {"fendas:estado": inteiro(5), "fendas:forma": inteiro(5),
                "fendas:porte": {"type": "float", "range": [0.5, 2.0], "default": 1.0, "client_sync": True}})

ossos = [osso("sombra", [0, 0, 0])]


def olhos(y, z, x=1, t=1.4):
    return [caixa([-x - t, y, z - .2], [t, t * .8, .2], OLHO), caixa([x, y, z - .2], [t, t * .8, .2], OLHO)]


def parte(f, nome, pivo, caixas, pai="sombra"):
    ossos.append(osso(f"f{f}_{nome}", pivo, caixas, pai))


def bipede(f, cabeca, tronco, braco, perna, alto_perna, alto_tronco, largo):
    ombro = alto_perna + alto_tronco
    parte(f, "tronco", [0, alto_perna, 0], [caixa([-largo / 2, alto_perna, -tronco / 2], [largo, alto_tronco, tronco], BREU)])
    parte(f, "cabeca", [0, ombro, 0], [caixa([-cabeca / 2, ombro, -cabeca / 2], [cabeca, cabeca, cabeca], BREU)] + olhos(ombro + cabeca * .45, -cabeca / 2))
    for lado, x in (("e", -largo / 2 - braco), ("d", largo / 2)):
        parte(f, f"braco_{lado}", [x + braco / 2, ombro - 1, 0], [caixa([x, alto_perna - 1, -braco / 2], [braco, alto_tronco + 1, braco], BREU)])
    for lado, x in (("e", -perna - .2), ("d", .2)):
        parte(f, f"perna_{lado}", [x + perna / 2, alto_perna, 0], [caixa([x, 0, -perna / 2], [perna, alto_perna, perna], ROXO)])


bipede(0, 8, 4, 4, 3.8, 11, 12, 8)
bipede(1, 8, 2, 2, 2, 12, 11, 7)
bipede(5, 9, 8, 6, 5.5, 10, 14, 15)
# aranha
parte(2, "tronco", [0, 8, 0], [caixa([-5, 5, 0], [10, 8, 12], BREU), caixa([-3, 6, -4], [6, 6, 4], ROXO)])
parte(2, "cabeca", [0, 9, -4], [caixa([-4, 5, -12], [8, 8, 8], BREU)] + olhos(9, -12, .6, 2))
for lado, s in (("e", -1), ("d", 1)):
    for i, z in enumerate((-3, 0, 3, 6)):
        x = s * 4 if s > 0 else -18
        ossos.append(osso(f"f2_perna_{lado}{i}", [s * 4, 9, z], [caixa([x, 8, z - 1], [14, 2, 2], ROXO)], "sombra", [0, s * (30 - i * 20), s * 28]))
# creeper
parte(3, "tronco", [0, 6, 0], [caixa([-4, 6, -2], [8, 12, 4], BREU)])
parte(3, "cabeca", [0, 18, 0], [caixa([-4, 18, -4], [8, 8, 8], BREU)] + olhos(22, -4, 1, 2))
for nome, x, z in (("e", -4, -6), ("d", 0, -6), ("e2", -4, 2), ("d2", 0, 2)):
    parte(3, f"perna_{nome}", [x + 2, 6, z + 2], [caixa([x, 0, z], [4, 6, 4], ROXO)])
# quadrúpede
parte(4, "tronco", [0, 10, 0], [caixa([-5, 9, -8], [10, 9, 17], BREU), caixa([-1, 14, 9], [2, 2, 8], ROXO)])
parte(4, "cabeca", [0, 14, -8], [caixa([-4, 12, -15], [8, 8, 7], BREU), caixa([-2, 12, -18], [4, 4, 3], ROXO), caixa([-4, 20, -12], [2, 3, 2], BREU), caixa([2, 20, -12], [2, 3, 2], BREU)] + olhos(16.5, -15))
for nome, x, z in (("braco_e", -5, -8), ("braco_d", 2, -8), ("perna_e", -5, 5), ("perna_d", 2, 5)):
    parte(4, nome, [x + 1.5, 10, z + 1.5], [caixa([x, 0, z], [3, 10, 3], ROXO)])

geometria(NOME, ossos, 4, 4)
paleta(RP / "textures" / "entity" / f"{NOME}.png", [(14, 8, 22, 255), (34, 20, 52, 255), (222, 246, 255, 255)])
# passe de brilho: só o quadrado dos olhos
png(RP / "textures" / "entity" / f"{NOME}_glow.png", 64, lambda x, y: (222, 246, 255, 255) if 32 <= x < 48 and y < 16 else (0, 0, 0, 0))

nomes = [o["name"] for o in ossos]
quais = lambda fim: [n for n in nomes if n.endswith(fim)]


def laco(tempo, bones, repete=True):
    return {"loop": True if repete else "hold_on_last_frame", "animation_length": tempo, "bones": bones}


def de(fins, chaves):
    return {n: {"rotation": chaves} for fim in fins for n in quais(fim)}


flutua = {"position": {"0.0": [0, 0, 0], "0.6": [0, 1.2, 0], "1.2": [0, 0, 0]}}
golpe = {"0.0": [0, 0, 0], "0.2": [-150, 0, 0], "0.35": [-30, 0, 10], "0.5": [0, 0, 0]}
anim = {
    "ronda": laco(1.2, {"sombra": flutua, **de(("braco_d",), {"0.0": [-8, 0, 4], "0.6": [8, 0, 8], "1.2": [-8, 0, 4]}),
                        **de(("braco_e",), {"0.0": [8, 0, -4], "0.6": [-8, 0, -8], "1.2": [8, 0, -4]})}),
    # sai do chão
    "surge": laco(.6, {"sombra": {"scale": {"0.0": [1.6, .05, 1.6], "0.35": [.9, 1.15, .9], "0.6": [1, 1, 1]}}}, False),
    "golpe": laco(.5, {"sombra": {"position": {"0.0": [0, 0, 0], "0.3": [0, 0, -6], "0.5": [0, 0, 0]}}, **de(("braco_d", "f2_cabeca", "f3_cabeca"), golpe)}, False),
    # balança a cabeça e dá de ombros
    "deboche": laco(.8, {**de(("cabeca",), {"0.0": [0, 0, 0], "0.2": [0, 0, 22], "0.4": [0, 0, -22], "0.6": [0, 0, 22], "0.8": [0, 0, 0]}),
                         **de(("braco_d",), {"0.0": [0, 0, 0], "0.3": [0, 0, 60], "0.8": [0, 0, 0]}), **de(("braco_e",), {"0.0": [0, 0, 0], "0.3": [0, 0, -60], "0.8": [0, 0, 0]})}),
    "some": laco(.6, {"sombra": {"scale": {"0.0": [1, 1, 1], "0.6": [1.8, .02, 1.8]}}}, False),
    # golpeia o vento, de lado, e quase cai
    "errado": laco(.6, {"sombra": {"rotation": {"0.0": [0, 0, 0], "0.3": [0, 60, 14], "0.6": [0, 0, 0]}}, **de(("braco_e",), golpe)}, False),
}
w(RP / "animations" / f"{NOME}.animation.json", {"format_version": "1.8.0", "animations": {f"animation.fendas.{NOME}.{k}": v for k, v in anim.items()}})
ac = controlador(NOME, CLIPES, .12)
formas = [{f"f{i}_*": f"query.property('fendas:forma') == {i}"} for i in range(6)]
rcs = [f"controller.render.{NOME}", f"controller.render.{NOME}_olhos"]
w(RP / "render_controllers" / f"{NOME}.rc.json", {"format_version": "1.8.0", "render_controllers": {
    rc: {"geometry": "Geometry.default", "materials": [{"*": f"Material.{m}"}], "textures": [f"Texture.{m}"], "part_visibility": formas}
    for rc, m in zip(rcs, ("default", "brilho"))}})
w(RP / "entity" / f"{NOME}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
    "identifier": f"fendas:{NOME}", "materials": {"default": "entity_alphatest", "brilho": "entity_emissive_alpha"},
    "textures": {"default": f"textures/entity/{NOME}", "brilho": f"textures/entity/{NOME}_glow"},
    "geometry": {"default": f"geometry.fendas.{NOME}"},
    "animations": {**{c: f"animation.fendas.{NOME}.{c}" for c in CLIPES}, "estado": ac},
    "scripts": {"animate": ["estado"], "scale": "query.property('fendas:porte')"}, "render_controllers": rcs}}})
print("sombra desobediente: entidade e visual")
