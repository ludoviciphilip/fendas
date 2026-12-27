#!/usr/bin/env python3
"""Parte RP do Experimento que o bb_import.py não escreve: materiais, texturas por elemento e render controllers.

O gerador, ao montar a entidade cliente, faz:

    import experimento_rp
    descricao.update(experimento_rp.gera_rp(RP))

gera_rp copia as texturas por elemento de art/blockbench/textures para RP/textures/entity, grava
RP/render_controllers/experimento.rc.json e devolve "materials", "textures" e "render_controllers" da entidade.
Geometria, clipes e a textura base (vazio) continuam vindo do bb_import.py.

A entidade BP precisa das propriedades fendas:estado, fendas:elemento e fendas:racha com "client_sync": true.

Ordem dos controladores: corpo e figura (alphatest), brilho (emissivo) e, por último, o vidro e o líquido
(entity_alphablend grava profundidade: desenhado antes, esconderia a figura).
"""
import json
import shutil
from pathlib import Path

NOME = "experimento"
ARTE = Path(__file__).resolve().parents[2] / "art" / "blockbench" / "textures"
# índice -> sufixo da textura: 0 vazio, 1 fogo, 2 gelo, 3 raio, 4..6 fases do misturado
SUFIXOS = ("", "_fogo", "_gelo", "_raio", "_misto0", "_misto1", "_misto2")
CHAVES = ("vazio", "fogo", "gelo", "raio", "misto0", "misto1", "misto2")

ELEM = "q.property('fendas:elemento')"
RACHA = "q.property('fendas:racha')"
FASE = "math.mod(math.floor(q.life_time * 3.0), 3)"
INDICE = f"({ELEM} == 4 ? 4 + {FASE} : {ELEM})"


def visiveis():
    """ossos que só aparecem com um elemento, uma trinca ou um estado. No misturado as três famílias se revezam."""
    def parte(el, fase):
        return f"{ELEM} == {el} || ({ELEM} == 4 && {FASE} == {fase})"

    pisca = "math.mod(math.floor(q.life_time * 9.0), 3)"
    return [
        {"fogo_*": parte(1, 0)},
        {"gelo_*": f"{ELEM} == 2 || {ELEM} == 4"},
        {"gelo_b*": f"{ELEM} == 2"},
        {"raio_a*": f"({parte(3, 2)}) && {pisca} != 0"},
        {"raio_b*": f"({parte(3, 2)}) && {pisca} != 1"},
        {"jorro*": "q.property('fendas:estado') == 5"},
        {"racha1_*": f"{RACHA} >= 1"},
        {"racha2_*": f"{RACHA} >= 2"},
    ]


def gera_rp(rp):
    rp = Path(rp)
    destino = rp / "textures" / "entity"
    destino.mkdir(parents=True, exist_ok=True)
    for suf in SUFIXOS:
        for fim in (suf, f"{suf}_glow"):
            shutil.copyfile(ARTE / f"{NOME}{fim}.png", destino / f"{NOME}{fim}.png")

    def controlador(material, prefixo, ossos):
        return {"arrays": {"textures": {"Array.tex": [f"Texture.{prefixo}{c}" for c in CHAVES]}},
                "geometry": "Geometry.default", "materials": [{"*": f"Material.{material}"}],
                "textures": [f"Array.tex[{INDICE}]"], "part_visibility": ossos}

    sem_vidro = [{"*": True}] + visiveis() + [{"vidro*": False}]
    so_vidro = [{"*": False}, {"vidro*": True}]
    base = f"controller.render.{NOME}"
    controladores = {f"{base}_base": controlador("default", "", sem_vidro),
                     f"{base}_glow": controlador("glow", "glow_", sem_vidro),
                     f"{base}_vidro": controlador("vidro", "", so_vidro)}
    arq = rp / "render_controllers" / f"{NOME}.rc.json"
    arq.parent.mkdir(parents=True, exist_ok=True)
    arq.write_text(json.dumps({"format_version": "1.10.0", "render_controllers": controladores}, indent=2) + "\n")
    texturas = {}
    for suf, chave in zip(SUFIXOS, CHAVES):
        texturas[chave] = f"textures/entity/{NOME}{suf}"
        texturas[f"glow_{chave}"] = f"textures/entity/{NOME}{suf}_glow"
    texturas["default"] = f"textures/entity/{NOME}"
    return {"materials": {"default": "entity_alphatest", "glow": "entity_emissive_alpha",
                          "vidro": "entity_alphablend"},
            "textures": texturas, "render_controllers": list(controladores)}
