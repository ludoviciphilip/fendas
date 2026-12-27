#!/usr/bin/env python3
"""Parte RP do Reitor que o bb_import.py não escreve: materiais, textura da fase 3 e render controllers.

O gerador (gen_reitor.py), ao montar a entidade cliente, faz:

    import reitor_rp
    descricao.update(reitor_rp.gera_rp(RP))

gera_rp copia as texturas de art/blockbench/textures para RP/textures/entity, grava
RP/render_controllers/reitor.rc.json e devolve "materials", "textures" e "render_controllers" da entidade.
Geometria, clipes, _mer e texture_set continuam vindo do bb_import.py.

A entidade BP precisa das propriedades fendas:estado (int 0 a 14), fendas:fase (int 1 a 3) e
fendas:velas (int 0 a 8), todas com "client_sync": true.

Velas: a vela n arde enquanto velas >= n; apagam da 8 para a 1 (a mais alta, por último).
Luz à noite: o passe emissivo troca de textura com o número de velas (reitor_glow_v1 a v8 somam uma luz quente
fraca no rosto, na gola e na borda do nicho); com 0 velas ou na fase 3 fica reitor_glow (só chamas e olhos).

No clipe "morre" a última chama se apaga pelo próprio clipe: o script deve deixar velas em 1 até o fim dele.
"""
import json
import shutil
from pathlib import Path

NOME = "reitor"
ARTE = Path(__file__).resolve().parents[2] / "art" / "blockbench" / "textures"
FASE = "q.property('fendas:fase')"
VELAS = "q.property('fendas:velas')"


def visiveis():
    """rosto e raízes por fase (ossos f1_*/f2_*/f3_*), chama de cada vela acesa e fumaça das apagadas na fase 2."""
    partes = [{f"f{n}_*": f"{FASE} == {n}"} for n in (1, 2, 3)]
    partes += [{f"chama{n}": f"{VELAS} >= {n}"} for n in range(1, 9)]
    partes += [{f"fumo{n}": f"{FASE} == 2 && {VELAS} < {n}"} for n in range(1, 9)]
    return partes


def gera_rp(rp):
    rp = Path(rp)
    destino = rp / "textures" / "entity"
    destino.mkdir(parents=True, exist_ok=True)
    for suf in ["", "_glow", "_f3"] + [f"_glow_v{n}" for n in range(1, 9)]:
        shutil.copyfile(ARTE / f"{NOME}{suf}.png", destino / f"{NOME}{suf}.png")

    def controlador(material, textura):
        return {"geometry": "Geometry.default", "materials": [{"*": f"Material.{material}"}],
                "textures": [textura], "part_visibility": [{"*": True}] + visiveis()}

    base = f"controller.render.{NOME}"
    controladores = {f"{base}_base": controlador("default", "Array.tex[" + FASE + " == 3 ? 1 : 0]"),
                     f"{base}_glow": controlador("glow", f"Array.luz[{FASE} == 3 ? 0 : {VELAS}]")}
    controladores[f"{base}_base"]["arrays"] = {"textures": {"Array.tex": ["Texture.default", "Texture.f3"]}}
    luz = ["Texture.glow"] + [f"Texture.glow_v{n}" for n in range(1, 9)]
    controladores[f"{base}_glow"]["arrays"] = {"textures": {"Array.luz": luz}}
    arq = rp / "render_controllers" / f"{NOME}.rc.json"
    arq.parent.mkdir(parents=True, exist_ok=True)
    arq.write_text(json.dumps({"format_version": "1.10.0", "render_controllers": controladores}, indent=2) + "\n")
    return {"materials": {"default": "entity_alphatest", "glow": "entity_emissive_alpha"},
            "textures": {"default": f"textures/entity/{NOME}", "f3": f"textures/entity/{NOME}_f3",
                         "glow": f"textures/entity/{NOME}_glow",
                         **{f"glow_v{n}": f"textures/entity/{NOME}_glow_v{n}" for n in range(1, 9)}},
            "render_controllers": list(controladores)}
