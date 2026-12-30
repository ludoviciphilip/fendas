#!/usr/bin/python3
"""O Último Ator (chefe do anfiteatro): entidade, controladores, o material que ele deixa e um visual PROVISÓRIO.

Roda no build.sh ANTES do bb_import. Quando existir art/blockbench/ator.bbmodel com o ator.json, o bb_import grava por cima
geometria, clipes e texturas; os materiais e o que aparece em cada máscara vêm do ator_rp.py. Sem o modelo, sai um boneco
de caixas com os ossos e os clipes do contrato, para a luta já se ler.

`gen_ator.py espera` roda DEPOIS do bb_import: se o modelo não trouxer o clipe `espera`, faz um laço parado com o
primeiro quadro da intro (que é ele sentado). Com o clipe no modelo, não mexe em nada.

Contrato (entidade fendas:ator, frente para -z):
  fendas:acao    -> 0 laços (idle_/move_ da máscara), 1 a 19, o clipe (lista CLIPES), e 20 espera (sentado, laço)
  fendas:mascara -> 0 riso, 1 choro, 2 fúria
  fendas:anda    -> no laço, andando ou parado (o corpo é levado por teleporte: o cliente não sabe a velocidade)
"""
import json
import os
import sys
from pathlib import Path

from PIL import Image

import ator_rp

ADDON = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else Path(__file__).resolve().parent.parent
BP, RP = ADDON / "BP", ADDON / "RP"
ARTE = Path(__file__).resolve().parents[2] / "art" / "blockbench"
NOME = "ator"
MASCARAS = ("riso", "choro", "furia")
# (clipe, segundos, segura o último quadro): o índice + 1 é o fendas:acao
CLIPES = [("intro", 4.0, False), ("duplo", 1.8, False), ("finta_prep", .8, True), ("finta_corte", 1.0, False), ("estocada", 1.6, False),
          ("mesura", 1.0, True), ("resposta", 1.2, False), ("arrasto", 2.0, False), ("lagrimas", 2.0, False), ("poca", 2.2, False),
          ("tres", 2.4, False), ("mergulho", 2.4, False), ("arremesso", 1.5, False), ("grito", 2.0, False), ("troca_choro", 3.0, False),
          ("troca_furia", 3.0, False), ("abalo", 2.6, False), ("morte", 4.0, True), ("hit", .3, False)]
LACOS = [f"{t}_{m}" for m in MASCARAS for t in ("idle", "move")]
# clipes que o modelo também traz com o casaco em asas (fendas_mascara == 2)
FURIA = ("estocada", "arremesso")
# impacto de cada clipe (só para o boneco provisório)
IMPACTOS = {"duplo": .75, "finta_corte": .25, "estocada": .85, "resposta": .4, "arrasto": .95, "lagrimas": 1.0, "poca": 1.1,
            "tres": .55, "mergulho": 1.45, "arremesso": .5, "grito": .95, "troca_choro": 1.6, "troca_furia": 1.6}


def w(caminho, dados):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(dados, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def entidade():
    ident = f"fendas:{NOME}"
    inteiro = lambda teto: {"type": "int", "range": [0, teto], "default": 0, "client_sync": True}
    # sem comportamento do jogo (a IA não tem alvo): quem anda, vira e golpeia é o script (boss/ator.ts)
    w(BP / "entities" / f"{NOME}.json", {"format_version": "1.26.0", "minecraft:entity": {
        "description": {"identifier": ident, "is_spawnable": False, "is_summonable": True, "is_experimental": False,
                        "properties": {"fendas:acao": inteiro(len(CLIPES) + 1), "fendas:mascara": inteiro(2),
                                       "fendas:anda": {"type": "bool", "default": False, "client_sync": True}}},
        "components": {
            "minecraft:collision_box": {"width": 0.9, "height": 1.9},
            "minecraft:physics": {},
            "minecraft:persistent": {},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:nameable": {"allow_name_tag_renaming": False, "always_show": False},
            "minecraft:damage_sensor": {"triggers": [{"cause": "fall", "deals_damage": "no"}]},
            "minecraft:health": {"value": 100, "max": 100},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:fire_immune": {},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True},
        },
        "component_groups": {"fendas:luta": {
            "minecraft:type_family": {"family": ["monster", "mob", "fendas_inimigo", "fendas_boss"]},
            "minecraft:boss": {"hud_range": 32, "should_darken_sky": False},
        }},
        "events": {"fendas:luta": {"add": {"component_groups": ["fendas:luta"]}}},
    }})


def controlador():
    """um estado por laço (máscara x parado/andando) e um por clipe. Os clipes de ação são a pose INTEIRA: nada de idle/move
    por baixo; só o `hit` (aditivo) toca por cima do laço. Estocada e arremesso têm a variante de fúria, pela máscara."""
    acao, masc, anda = "query.property('fendas:acao')", "query.property('fendas:mascara')", "query.property('fendas:anda')"
    estados, toca = {}, {}
    lacos = []
    for i, m in enumerate(MASCARAS):
        for tipo, cond in (("idle", f"!{anda}"), ("move", anda)):
            estados[f"{tipo}_{m}"] = f"{acao} == 0 && {masc} == {i} && {cond}"
            toca[f"{tipo}_{m}"] = [f"{tipo}_{m}"]
            lacos.append({f"{tipo}_{m}": f"{masc} == {i} && " + cond})
    for i, (c, _, _) in enumerate(CLIPES):
        cond = f"{acao} == {i + 1}"
        if c == "hit":
            estados[c], toca[c] = cond, lacos + [c]
        elif c in FURIA:
            estados[c], toca[c] = f"{cond} && {masc} != 2", [c]
            estados[f"{c}_furia"], toca[f"{c}_furia"] = f"{cond} && {masc} == 2", [f"{c}_furia"]
        else:
            estados[c], toca[c] = cond, [c]
    estados["espera"], toca["espera"] = f"{acao} == {len(CLIPES) + 1}", ["espera"]
    nome = f"controller.animation.{NOME}.estado"
    # sem mistura na passagem: os clipes começam na pose do laço, e a troca esconde peças por escala (misturar as mostraria)
    w(RP / "animation_controllers" / f"{NOME}.ac.json", {"format_version": "1.10.0", "animation_controllers": {nome: {
        "initial_state": "espera",
        "states": {s: {"animations": toca[s], "blend_transition": 0,
                       "transitions": [{o: cond} for o, cond in estados.items() if o != s]} for s in estados}}}})
    return nome


def cliente():
    manifesto = ARTE / f"{NOME}.json"
    geo = json.loads(manifesto.read_text(encoding="utf-8")).get("geometry_identifier") if manifesto.exists() else None
    ac = controlador()
    nomes = LACOS + [c for c, _, _ in CLIPES] + [f"{c}_furia" for c in FURIA] + ["espera"]
    descricao = {"identifier": f"fendas:{NOME}", "geometry": {"default": geo or f"geometry.fendas.{NOME}"},
                 "animations": {**{c: f"animation.fendas.{NOME}.{c}" for c in nomes}, "estado": ac},
                 "scripts": {"animate": ["estado"]}}
    descricao.update(ator_rp.gera_rp(RP))
    w(RP / "entity" / f"{NOME}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": descricao}})


# ------------------------------------------------------------------ provisório
VINHO, PRETO, OURO, ACO = (102, 24, 40), (26, 22, 26), (196, 156, 62), (112, 116, 128)
# (osso, origem, tamanho, cor, brilho)
CAIXAS = [
    ("rightLeg", [-3.5, 0, -1.5], [3, 22, 3], PRETO, None), ("leftLeg", [.5, 0, -1.5], [3, 22, 3], PRETO, None),
    ("tronco", [-4, 22, -2], [8, 17, 4], PRETO, None),
    ("casaco_fechado", [-5, 8, -2.5], [10, 31, 1], VINHO, None), ("casaco_fechado", [-5, 8, 1.5], [10, 31, 1], VINHO, None),
    ("casaco_asas", [-18, 14, 1.5], [13, 22, 1], VINHO, None), ("casaco_asas", [5, 14, 1.5], [13, 22, 1], VINHO, None),
    ("braco_d", [-7, 20, -1.5], [3, 18, 3], VINHO, None), ("braco_e", [4, 20, -1.5], [3, 18, 3], VINHO, None),
    ("lamina", [-6, 18, -18], [1, 1, 18], ACO, None),
    ("mascara_riso", [-4, 39, -4], [8, 9, 8], (226, 218, 200), (255, 200, 70)),
    ("mascara_choro", [-4, 39, -4], [8, 9, 8], (196, 208, 232), (80, 140, 255)),
    ("mascara_furia", [-4, 39, -4], [8, 9, 8], (168, 36, 30), (255, 128, 20)),
    ("agua", [-7, 14, -1], [1, 5, 1], (60, 90, 180), None), ("agua", [6, 12, -1], [1, 6, 1], (60, 90, 180), None),
    ("reserva_a", [-4.5, 22, -3.5], [3, 4, 1], (226, 218, 200), None), ("reserva_b", [1.5, 22, -3.5], [3, 4, 1], (196, 208, 232), None),
]
OSSOS = {"root": ([0, 0, 0], None), "rightLeg": ([-2, 22, 0], "root"), "leftLeg": ([2, 22, 0], "root"), "tronco": ([0, 22, 0], "root"), "cabeca": ([0, 39, 0], "tronco"),
         "casaco_fechado": ([0, 38, 0], "tronco"), "casaco_asas": ([0, 38, 2], "tronco"), "braco_d": ([-5.5, 37, 0], "tronco"),
         "braco_e": ([5.5, 37, 0], "tronco"), "lamina": ([-5.5, 19, 0], "braco_d"), "mascara_riso": ([0, 39, 0], "cabeca"),
         "mascara_choro": ([0, 39, 0], "cabeca"), "mascara_furia": ([0, 39, 0], "cabeca"), "agua": ([0, 20, 0], "tronco"),
         "reserva_a": ([-3, 24, -3], "tronco"), "reserva_b": ([3, 24, -3], "tronco")}
LADO = 256


def provisorio():
    cor, luz = Image.new("RGBA", (LADO, LADO)), Image.new("RGBA", (LADO, LADO))
    u = v = alto = 0
    uvs = []
    for _, _, (sx, sy, sz), c, brilho in CAIXAS:
        lw, lh = int(2 * (sx + sz) + .99), int(sy + sz + .99)
        if u + lw > LADO:
            u, v, alto = 0, v + alto + 1, 0
        uvs.append([u, v])
        cor.paste((*c, 255), (u, v, u + lw, v + lh))
        if brilho:  # os dois olhos, na face da frente
            x0, y0 = u + int(sz), v + int(sz)
            for ex in (1, 5):
                for im in (cor, luz):
                    im.paste((*brilho, 255), (x0 + ex, y0 + 3, x0 + ex + 2, y0 + 4))
        u, alto = u + lw + 1, max(alto, lh)
    bones = [{"name": o, "pivot": piv, **({"parent": pai} if pai else {}),
              "cubes": [{"origin": cx[1], "size": cx[2], "uv": uv} for cx, uv in zip(CAIXAS, uvs) if cx[0] == o]} for o, (piv, pai) in OSSOS.items()]
    w(RP / "models/entity" / f"{NOME}.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [{"description": {
        "identifier": f"geometry.fendas.{NOME}", "texture_width": LADO, "texture_height": LADO, "visible_bounds_width": 6,
        "visible_bounds_height": 5, "visible_bounds_offset": [0, 2, 0]}, "bones": bones}]})
    (RP / "textures/entity").mkdir(parents=True, exist_ok=True)
    cor.save(RP / f"textures/entity/{NOME}.png")
    luz.save(RP / f"textures/entity/{NOME}_glow.png")
    anims = {f"animation.fendas.{NOME}.{n}": clipe(n, d, hold) for n, d, hold in CLIPES}
    for n, d, hold in CLIPES:
        if n in FURIA:
            anims[f"animation.fendas.{NOME}.{n}_furia"] = clipe(n, d, hold)
    for m in MASCARAS:
        curva = 22 if m == "choro" else 0
        passo = "math.sin(query.anim_time * 360) * 28"
        anims[f"animation.fendas.{NOME}.idle_{m}"] = {"loop": True, "animation_length": 2.0, "bones": {"tronco": {"rotation": [f"{curva} + math.sin(query.anim_time * 180) * 2", 0, 0]}}}
        anims[f"animation.fendas.{NOME}.move_{m}"] = {"loop": True, "animation_length": 1.0, "bones": {
            "tronco": {"rotation": [curva + 6, 0, 0]}, "rightLeg": {"rotation": [passo, 0, 0]}, "leftLeg": {"rotation": [f"-({passo})", 0, 0]}}}
    w(RP / "animations" / f"{NOME}.animation.json", {"format_version": "1.8.0", "animations": anims})


def clipe(nome, dur, segura):
    """poses simples: ergue até pouco antes do impacto do contrato e bate nele"""
    t = lambda s: str(round(max(0.0, min(dur, s)), 2))
    ri = IMPACTOS.get(nome, dur / 2)
    braco = {t(0): [0, 0, 0], t(ri - .2): [-150, 0, 20], t(ri): [-45, 0, -20], t(dur): [-45, 0, -20] if segura else [0, 0, 0]}
    ossos = {"braco_d": {"rotation": braco}}
    if nome in ("intro", "mesura"):
        ossos = {"tronco": {"rotation": {t(0): [0, 0, 0], t(dur * .7): [45, 0, 0], t(dur): [45 if segura else 0, 0, 0]}},
                 "braco_e": {"rotation": [0, 0, -70]}}
    if nome == "intro":  # sentado na beira do palco, levanta aos 1,2 s
        sentado = lambda v: {"rotation" if v == -90 else "position": {t(0): [v, 0, 0] if v == -90 else [0, v, 0], t(.6): [v, 0, 0] if v == -90 else [0, v, 0], t(1.2): [0, 0, 0]}}
        ossos.update({"root": sentado(-11), "rightLeg": sentado(-90), "leftLeg": sentado(-90)})
    elif nome == "finta_prep":
        ossos = {"braco_d": {"rotation": {t(0): [0, 0, 0], t(dur): [-165, 0, 15]}}}
    elif nome == "morte":
        ossos = {"root": {"rotation": {t(0): [0, 0, 0], t(1.5): [12, 0, 0], t(3.0): [-88, 0, 0], t(dur): [-90, 0, 0]}}}
    elif nome == "abalo":
        ossos = {"tronco": {"rotation": {t(0): [0, 0, 0], t(.4): [40, 0, 0], t(2.0): [40, 0, 0], t(dur): [0, 0, 0]}}}
    return {"loop": "hold_on_last_frame" if segura else False, "animation_length": dur, "bones": ossos}


def primeiro(v):
    """o valor de um canal no começo do clipe"""
    if isinstance(v, dict):
        if "post" in v or "pre" in v:
            v = v.get("pre", v.get("post"))
        else:
            v = v[min(v, key=float)]
            return primeiro(v)
    return v


def espera():
    arq = RP / "animations" / f"{NOME}.animation.json"
    d = json.loads(arq.read_text(encoding="utf-8"))
    nome = f"animation.fendas.{NOME}.espera"
    if nome in d["animations"]:
        return print("ator: espera vem do modelo")
    ossos = {o: {c: primeiro(v) for c, v in canais.items()} for o, canais in d["animations"][f"animation.fendas.{NOME}.intro"].get("bones", {}).items()}
    d["animations"][nome] = {"loop": True, "animation_length": 3.0, "bones": ossos}
    w(arq, d)
    print("ator: espera feita do primeiro quadro da intro")


def material():
    """o Retalho do Último Ato: material que só ele deixa"""
    nome = "retalho_do_ator"
    w(BP / "items" / f"{nome}.json", {"format_version": "1.21.40", "minecraft:item": {
        "description": {"identifier": f"fendas:{nome}", "menu_category": {"category": "items"}},
        "components": {"minecraft:icon": f"fendas:{nome}", "minecraft:display_name": {"value": "§eRetalho do Último Ato"},
                       "minecraft:max_stack_size": 16, "minecraft:glint": True}}})
    linhas = ["................", "..oooo..........", "..ovvvoooo......", "..ovvvvvvvooo...", "..ovVvvvvvvvvo..", "...ovVvvvvvvvo..",
              "...ovvVvvvvvvo..", "...ovvvVvvvvo...", "..ovvvvvVvvvo...", "..ovvdvvvVvvo...", "..ovddvvvvVvo...", ".ovvdoovvvvooo..",
              ".ovdo..ovvo.....", ".oo....ovo......", "........o.......", "................"]
    cores = {"o": OURO, "v": VINHO, "V": (138, 36, 54), "d": (64, 14, 28)}
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, linha in enumerate(linhas):
        for x, c in enumerate(linha):
            if c in cores:
                im.putpixel((x, y), (*cores[c], 255))
    (RP / "textures/items").mkdir(parents=True, exist_ok=True)
    im.save(RP / f"textures/items/{nome}.png")
    atlas = RP / "textures/item_texture.json"
    d = json.loads(atlas.read_text()) if atlas.exists() else {"resource_pack_name": "fendas", "texture_name": "atlas.items", "texture_data": {}}
    d["texture_data"][f"fendas:{nome}"] = {"textures": f"textures/items/{nome}"}
    w(atlas, d)


def main():
    entidade()
    cliente()
    if not (ARTE / f"{NOME}.bbmodel").exists():
        provisorio()
    material()
    print("ator: entidade, controladores e material")


if __name__ == "__main__":
    espera() if "espera" in sys.argv[1:] else main()
