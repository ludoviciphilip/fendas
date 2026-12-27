#!/usr/bin/env python3
"""Parte RP das Três Irmãs que o bb_import.py não escreve: materiais e render controllers.

O gen_irmas.py, ao montar a entidade cliente de cada irmã, faz:

    import irmas_rp
    descricao.update(irmas_rp.gera_rp(RP, nome))   # nome = "irma_triste", "irma_hag", ...

gera_rp grava RP/render_controllers/<nome>.rc.json e devolve "materials", "textures" e "render_controllers" da
entidade. Textura, geometria e clipes continuam vindo do bb_import.py, pelos nomes do manifest.

A Triste tem o véu translúcido: todo osso de véu começa com "veu". O véu vai num controlador próprio, DEPOIS do
corpo, porque entity_alphablend grava profundidade: desenhado antes, ele esconderia o que está atrás.
"""
import json
from pathlib import Path

# irmãs com ossos translúcidos -> padrão dos nomes desses ossos
TRANSLUCIDOS = {"irma_triste": "veu*"}


def gera_rp(rp, nome):
    veu = TRANSLUCIDOS.get(nome)
    base = f"controller.render.{nome}"

    def controlador(material, textura, ossos=None):
        d = {"geometry": "Geometry.default", "materials": [{"*": f"Material.{material}"}],
             "textures": [f"Texture.{textura}"]}
        if ossos:
            d["part_visibility"] = ossos
        return d

    so_corpo = [{"*": True}, {veu: False}] if veu else None
    controladores = {f"{base}_base": controlador("default", "default", so_corpo)}
    materiais = {"default": "entity_alphatest", "glow": "entity_emissive_alpha"}
    if veu:
        controladores[f"{base}_veu"] = controlador("veu", "default", [{"*": False}, {veu: True}])
        materiais["veu"] = "entity_alphablend"
    controladores[f"{base}_glow"] = controlador("glow", "glow", so_corpo)

    arq = Path(rp) / "render_controllers" / f"{nome}.rc.json"
    arq.parent.mkdir(parents=True, exist_ok=True)
    arq.write_text(json.dumps({"format_version": "1.10.0", "render_controllers": controladores}, indent=2) + "\n")
    return {"materials": materiais,
            "textures": {"default": f"textures/entity/{nome}", "glow": f"textures/entity/{nome}_glow"},
            "render_controllers": list(controladores)}
