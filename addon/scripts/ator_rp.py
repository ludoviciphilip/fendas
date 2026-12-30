#!/usr/bin/env python3
"""Parte RP do Último Ator que o bb_import.py não escreve: materiais, texturas e render controllers.

O gerador (gen_ator.py), ao montar a entidade cliente, faz:

    import ator_rp
    descricao.update(ator_rp.gera_rp(RP))

Geometria, clipes, textura, _glow, _mer e texture_set vêm do bb_import.py (art/blockbench/ator.*). Aqui só se diz o que
aparece em cada máscara (propriedade fendas:mascara: 0 riso, 1 choro, 2 fúria), pelos ossos de nome fixo do contrato.
Um render controller só liga e desliga: o osso `lamina` não é tocado (os clipes mandam); `reserva_a`/`reserva_b` somem
enquanto as máscaras de voo existem (fendas:sem_mascaras).
"""
import json
from pathlib import Path

NOME = "ator"
M = "q.property('fendas:mascara')"


def visiveis():
    # curinga: cada peça tem ossos filhos (rachaduras, gomos do casaco, gotas). Nas duas trocas (acao 15 e 16) tudo fica
    # visível e é o clipe que esconde por escala o que não vale
    troca = "q.property('fendas:acao') == 15 || q.property('fendas:acao') == 16"
    partes = {"mascara_riso*": f"{M} == 0", "mascara_choro*": f"{M} == 1", "mascara_furia*": f"{M} == 2",
              "casaco_fechado*": f"{M} != 2", "casaco_asas*": f"{M} == 2", "agua*": f"{M} == 1"}
    # as da cintura: os clipes mexem nelas, e some-as quem sabe se as de voo ainda existem
    cintura = [{osso: "!q.property('fendas:sem_mascaras')"} for osso in ("reserva_a", "reserva_b")]
    return [{"*": True}] + [{parte: f"{cond} || {troca}"} for parte, cond in partes.items()] + cintura


def gera_rp(rp):
    rp = Path(rp)
    base = f"controller.render.{NOME}"

    def controlador(material, textura):
        return {"geometry": "Geometry.default", "materials": [{"*": f"Material.{material}"}],
                "textures": [f"Texture.{textura}"], "part_visibility": visiveis()}

    controladores = {f"{base}_base": controlador("default", "default"), f"{base}_glow": controlador("glow", "glow")}
    arq = rp / "render_controllers" / f"{NOME}.rc.json"
    arq.parent.mkdir(parents=True, exist_ok=True)
    arq.write_text(json.dumps({"format_version": "1.10.0", "render_controllers": controladores}, indent=2) + "\n")
    return {"materials": {"default": "entity_alphatest", "glow": "entity_emissive_alpha"},
            "textures": {"default": f"textures/entity/{NOME}", "glow": f"textures/entity/{NOME}_glow"},
            "render_controllers": list(controladores)}
