#!/usr/bin/env python3
"""Parte RP da Nuvem de Estimação. Na junção, o gen_nuvem.py faz: `import nuvem_rp; nuvem_rp.gera_rp(RP)` (RP = pasta do pacote).
O BP (do gen_nuvem) precisa declarar fendas:estado (int 0..5) e fendas:cansada (bool), as duas com client_sync.
Geometria, clipes e textura base saem de art/blockbench/build_nuvem.py pelo bb_import.py, que roda depois dos geradores.
"""
import json
import shutil
from pathlib import Path

ARTE = Path(__file__).resolve().parents[2] / "art" / "blockbench" / "textures"
NOME = "nuvem_estimacao"
# fendas:estado 0..5 -> clipe
CLIPES = ("idle", "surge", "chove", "incha", "raio", "some")
# o coice e o susto entram secos; a chuva entra macia
MISTURA = {"idle": .2, "surge": 0.0, "chove": .2, "incha": .08, "raio": .04, "some": .08}
# pele: chave -> sufixo do arquivo. A ordem é o índice do Array no render controller.
PELES = (("normal", ""), ("palida", "_palida"), ("furiosa", "_furiosa"))
ESTADO = "query.property('fendas:estado')"
# a cara pálida e o corpo caído não valem enquanto incha (3) ou solta o raio (4)
CANSADA = f"(query.property('fendas:cansada') && ({ESTADO} < 3 || {ESTADO} > 4))"
PELE = f"{CANSADA} ? 1 : (({ESTADO} == 3 || {ESTADO} == 4) ? 2 : 0)"


def _grava(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")


def gera_rp(rp):
    """Escreve em `rp` a entidade cliente, o controlador pelos 6 estados, os render controllers
    (corpo alphatest + brilho emissivo, textura normal/pálida/furiosa) e as texturas extras."""
    rp = Path(rp)
    ac = f"controller.animation.{NOME}.estado"
    _grava(rp / "animation_controllers" / f"{NOME}.ac.json", {"format_version": "1.10.0", "animation_controllers": {ac: {
        "initial_state": "idle",
        "states": {c: {"animations": [c], "blend_transition": MISTURA[c],
                       "transitions": [{outro: f"{ESTADO} == {i}"} for i, outro in enumerate(CLIPES) if outro != c]}
                   for c in CLIPES}}}})

    camadas = (("corpo", "entity_alphatest", ""), ("brilho", "entity_emissive_alpha", "_glow"))
    rc = f"controller.render.{NOME}"
    _grava(rp / "render_controllers" / f"{NOME}.rc.json", {"format_version": "1.8.0", "render_controllers": {
        f"{rc}_{camada}": {
            "arrays": {"textures": {f"Array.{camada}": [f"Texture.{camada}_{pele}" for pele, _ in PELES]}},
            "geometry": "Geometry.default",
            "materials": [{"*": f"Material.{camada}"}],
            "textures": [f"Array.{camada}[{PELE}]"],
        } for camada, _, _ in camadas}})

    _grava(rp / "entity" / f"{NOME}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": f"fendas:{NOME}",
        "materials": {camada: material for camada, material, _ in camadas},
        "textures": {f"{camada}_{pele}": f"textures/entity/{NOME}{var}{suf}"
                     for camada, _, suf in camadas for pele, var in PELES},
        "geometry": {"default": f"geometry.fendas.{NOME}"},
        "animations": {**{c: f"animation.fendas.{NOME}.{c}" for c in CLIPES + ("cansada",)}, "estado": ac},
        "scripts": {"animate": ["estado", {"cansada": CANSADA}]},
        "render_controllers": [f"{rc}_{camada}" for camada, _, _ in camadas],
    }}})

    # o bb_import copia só a pele normal (cor, brilho, mer); as outras duas vão por aqui
    destino = rp / "textures" / "entity"
    destino.mkdir(parents=True, exist_ok=True)
    for _, var in PELES[1:]:
        for suf in ("", "_glow", "_mer"):
            shutil.copyfile(ARTE / f"{NOME}{var}{suf}.png", destino / f"{NOME}{var}{suf}.png")
        _grava(destino / f"{NOME}{var}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {
            "color": f"{NOME}{var}", "metalness_emissive_roughness": f"{NOME}{var}_mer"}})
    print("nuvem de estimação: entidade, controlador, render controllers e peles")
