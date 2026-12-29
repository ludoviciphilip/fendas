#!/usr/bin/env python3
"""0.15.60: Diário e Emblema do Andarilho em 3D (modelos e ícones em art/armas/andarilho.py).

Roda depois do art_items.py e do gen_armas.py (reescreve os ícones 16x16 dos dois). Escreve os attachables, geometrias,
texturas, clipes, o render controller do brilho e os ícones 32x32.

Ossos: `rightItem` > X_mao (1ª pessoa: põe no canto) > X_pose (3ª pessoa: à frente do punho) > X_ges (gesto) > peças. A mão
esquerda é a mesma cadeia espelhada, com `_l`. Depois do X_mao os eixos do modelo são quase os da câmera.

Sinais (combat/anim.ts, sinalDoGesto): `fendas:act` = di_abre mantém o diário aberto, qualquer outro valor o fecha; em_usa +
troca de `fendas:act_n` dá o puxão do emblema. Todo o resto é estado do cliente (v.fendas_di_ e v.fendas_em_)."""
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent.parent / "art/armas")]
import andarilho as A  # noqa: E402
import gen_armas as GA  # noqa: E402

RP = GA.RP
FUNDO, DESVIO = 16.0, .21  # no cliente tudo aparece ~0,21 da tela abaixo da calibração (gen_artefatos.DESVIO)
TEX = "textures/entity/andarilho"
DI, EM = "v.fendas_di_", "v.fendas_em_"
# os índices de fendas:act saem da própria lista das regras
_ACTS = re.findall(r'"(\w+)"', re.sub(r"//.*", "", (GA.ADDON / "src/combat/anim.ts").read_text().split("export const ACTS = [")[1].split("] as const")[0]))
DI_ABRE, EM_USA = _ACTS.index("di_abre"), _ACTS.index("em_usa")
# 1ª pessoa: onde se quer VER a pega (unidades = altura da tela, a partir do centro), escala, cima e face
PRIMEIRA = {"diario": (.56, -.33, .56, (-.1, 1, .16), (.92, 0, -.39)), "emblema": (.55, -.015, .54, (-.03, 1, .03), (.93, 0, -.36))}
# 3ª pessoa: deslocamento a partir do punho e escala
TERCEIRA = {"diario": ((-1.2, .3, -2.4), .74), "emblema": ((-2.2, -.2, -2.9), .68)}
PEGA = {"diario": (0, 3.0, 0), "emblema": (0, 12.4, 0)}  # ponto do modelo que vai para a mão


def smooth(v, x): return [f"{v}h = math.clamp({x}, 0.0, 1.0);", f"{{n}} = {v}h * {v}h * (3.0 - 2.0 * {v}h);"]


def passo(v, nome, x): return [a.replace("{n}", v + nome) for a in smooth(v, x)]


PRE_DI = [
    f"{DI}dt = math.min(query.delta_time, 0.05);",
    f"{DI}alvo = (c.item_slot == 'main_hand' && (c.owning_entity -> q.property('fendas:act')) == {DI_ABRE}) ? 1.0 : 0.0;",
    f"{DI}k = math.clamp({DI}k + ({DI}alvo > 0.5 ? 1.0 : -1.0) * {DI}dt / 0.32, 0.0, 1.0);",
    *passo(DI, "cinta", f"{DI}k / 0.45"),                      # a cinta solta primeiro
    *passo(DI, "capa", f"({DI}k - 0.2) / 0.7"),                # a capa abre
    *passo(DI, "folha", f"({DI}k - 0.5) / 0.5"),               # uma folha vira
    f"{DI}mv = math.clamp((c.owning_entity -> q.modified_move_speed) * 4.0, 0.0, 1.0);",
]
INI_DI = [f"{DI}{n} = 0.0;" for n in ("dt", "alvo", "k", "h", "cinta", "capa", "folha", "mv")]

PRE_EM = [
    f"{EM}dt = math.min(query.delta_time, 0.05);",
    f"{EM}an = c.owning_entity -> q.property('fendas:act_n');",
    f"{EM}novo = (c.item_slot == 'main_hand' && {EM}an_ant >= 0.0 && {EM}an != {EM}an_ant && (c.owning_entity -> q.property('fendas:act')) == {EM_USA}) ? 1.0 : 0.0;",
    f"{EM}an_ant = {EM}an;",
    f"{EM}t = {EM}novo > 0.5 ? 0.0 : {EM}t + query.delta_time;",
    # o puxão (0,1 s para sair, 0,3 s para voltar) e o acender da estrela
    f"{EM}puxa = math.clamp({EM}t / 0.1, 0.0, 1.0) * math.clamp(1.0 - ({EM}t - 0.14) / 0.3, 0.0, 1.0);",
    f"{EM}luz = math.clamp({EM}t / 0.06, 0.0, 1.0) * math.clamp(1.0 - ({EM}t - 0.3) / 0.25, 0.0, 1.0);",
    # pêndulo: mola puxada pelo passo e pelo giro do dono; o puxão deixa um balanço na volta
    f"{EM}mv = math.clamp((c.owning_entity -> q.modified_move_speed) * 4.0, 0.0, 1.0);",
    f"{EM}yaw = c.owning_entity -> q.body_y_rotation;",
    f"{EM}dy = math.clamp(math.mod({EM}yaw - {EM}yaw0 + 540.0, 360.0) - 180.0, -15.0, 15.0);",
    f"{EM}yaw0 = {EM}yaw;",
    f"{EM}vel = math.clamp({EM}vel + (-70.0 * {EM}a - 2.6 * {EM}vel + 520.0 * {EM}mv * math.sin(query.life_time * 430.0)) * {EM}dt - {EM}dy * 2.5, -220.0, 220.0);",
    f"{EM}a = math.clamp({EM}a + {EM}vel * {EM}dt, -20.0, 20.0);",
    f"{EM}velx = math.clamp({EM}velx + (-80.0 * {EM}b - 3.0 * {EM}velx) * {EM}dt + ({EM}novo > 0.5 ? 150.0 : 0.0), -220.0, 220.0);",
    f"{EM}b = math.clamp({EM}b + {EM}velx * {EM}dt, -22.0, 22.0);",
    # 3ª pessoa: o braço do jogo (holding + passo + agachado) levaria a corrente junto; o contrário dele a deixa a prumo
    f"{EM}passo = math.cos((c.owning_entity -> q.modified_distance_moved) * 38.17) * (c.owning_entity -> q.modified_move_speed) * 57.3;",
    f"{EM}agacha = (c.owning_entity -> q.is_sneaking) ? 5.7 : 0.0;",
]
INI_EM = [f"{EM}{n} = 0.0;" for n in ("dt", "an", "novo", "puxa", "luz", "mv", "yaw", "yaw0", "dy", "vel", "a", "velx", "b", "passo", "agacha")] + [
    f"{EM}an_ant = -1.0;", f"{EM}t = 9.0;"]


def _fp(a, b):
    """a em 1ª pessoa, b em 3ª"""
    return f"context.is_first_person == 1.0 ? ({a}) : ({b})"


def _lados(bones):
    """os mesmos canais na mão esquerda, espelhados (x da posição, y e z do giro)"""
    neg = lambda e: -e if isinstance(e, (int, float)) else f"-({e})"
    out = dict(bones)
    for o, c in bones.items():
        e = dict(c)
        if "position" in e: e["position"] = [neg(e["position"][0]), *e["position"][1:]]
        if "rotation" in e: e["rotation"] = [e["rotation"][0], neg(e["rotation"][1]), neg(e["rotation"][2])]
        out[o + "_l"] = e
    return out


def primeira(nome):
    u, v, e, cima, face = PRIMEIRA[nome]
    alvo = GA._CAM + np.array([u * FUNDO / .803, (v + DESVIO) * FUNDO / .803, FUNDO])
    pre = {"diario": "di", "emblema": "em"}[nome]
    b = {}
    for suf, esq in (("", False), ("_l", True)):
        pos, rot = GA.primeira(1, alvo, cima, face, 0, esq)
        b[f"{pre}_mao{suf}"] = {"position": pos, "rotation": rot, "scale": [e, e, e]}
    return b


def terceira(nome):
    pos, e = TERCEIRA[nome]
    if nome == "diario":
        return _lados({"di_pose": {"position": list(pos), "rotation": [18.0, 0.0, 0.0], "scale": [e, e, e]}})
    base = {"position": list(pos), "scale": [e, e, e]}
    out = {"em_pose": {**base, "rotation": [f"18.0 + {EM}passo * 0.5 + {EM}agacha", 0.0, 0.0]}}
    out["em_pose_l"] = {"position": [-pos[0], pos[1], pos[2]], "scale": [e, e, e], "rotation": [f"18.0 - {EM}passo * 0.5 + {EM}agacha", 0.0, 0.0]}
    return out


def vivo_diario():
    capa, cinta, folha, mv, T = DI + "capa", DI + "cinta", DI + "folha", DI + "mv", "query.life_time"
    return _lados({
        # aberto: 1ª pessoa sobe um pouco e deita a página para os olhos; 3ª vira as folhas para quem lê
        "di_ges": {"position": [_fp(f"-{capa} * 0.4", f"-{capa} * 2.6"), _fp(f"{capa} * 1.2", f"{capa} * 1.6"), _fp("0.0", f"-{capa} * 3.4")],
                   "rotation": [_fp(f"{capa} * 9.0", f"{capa} * 24.0"), _fp(f"-{capa} * 8.0", f"35.0 + {capa} * 105.0"), _fp(f"{capa} * 3.0", "0.0")]},
        "di_corpo": {"position": [0.0, f"math.sin({T} * 95.0) * 0.14", 0.0], "rotation": [0.0, 0.0, f"math.sin({T} * 70.0) * 0.8"]},
        "di_capa": {"rotation": [0.0, f"{capa} * 156.0", 0.0]},
        "di_cinta": {"rotation": [0.0, f"-{cinta} * 55.0", f"{cinta} * 68.0"], "position": [f"{cinta} * 0.5", f"-{cinta} * 0.6", 0.0]},
        "di_folha": {"rotation": [0.0, f"{folha} * 138.0 + {folha} * math.sin({T} * 260.0) * 4.0", 0.0],
                     "position": [0.0, 0.0, f"-{folha} * 0.1"]},
        "di_fita": {"rotation": [f"math.sin({T} * 120.0) * (2.0 + {mv} * 6.0)", 0.0, f"math.sin({T} * 83.0 + 40.0) * (4.0 + {mv} * 12.0)"]},
    })


def vivo_emblema():
    a, b, puxa, luz, mv, T = EM + "a", EM + "b", EM + "puxa", EM + "luz", EM + "mv", "query.life_time"
    return _lados({
        "em_ges": {"position": [_fp(f"-{puxa} * 2.4", f"{puxa} * 0.3"), _fp(f"{puxa} * 2.0", f"{puxa} * 1.6"), _fp(f"{puxa} * 3.0", f"-{puxa} * 2.6")]},
        "em_corr": {"rotation": [_fp(f"{b} * 0.7 + {puxa} * 14.0", f"-{b} * 0.9 - {puxa} * 16.0"), 0.0, f"math.sin({T} * 105.0) * 3.2 + {a} * 0.65"]},
        "em_med": {"rotation": [_fp(f"{b} * 0.35", f"-{b} * 0.35"), f"math.sin({T} * 57.0) * 11.0 * (1.0 - {puxa})", f"math.sin({T} * 105.0 - 55.0) * 2.2 + {a} * 0.45"]},
        "em_clarao": {"scale": [f"{luz} * (1.0 + {puxa} * 0.1)", f"{luz} * (1.0 + {puxa} * 0.1)", f"math.min(1.0, {luz} * 8.0)"]},
    })


def ossos(q, nome, cub):
    """esqueleto com as duas mãos"""
    pre = {"diario": "di", "emblema": "em"}[nome]
    P = [float(v) for v in GA.PUNHO]
    base = [P[k] - PEGA[nome][k] for k in range(3)]
    pt = lambda p: [round(float(base[k] + p[k]), 4) for k in range(3)]
    meus = lambda o: [c for c, d in zip(cub, q.C) if d["osso"] == o]
    B = [{"name": f"{pre}_mao", "parent": "rightItem", "pivot": P}, {"name": f"{pre}_pose", "parent": f"{pre}_mao", "pivot": P},
         {"name": f"{pre}_ges", "parent": f"{pre}_pose", "pivot": P}]
    for o, d in q.ossos.items():
        B.append({"name": o, "parent": d["pai"], "pivot": pt(d["pivot"]), **({"cubes": meus(o)} if meus(o) else {})})
    assert {c["osso"] for c in q.C} <= set(q.ossos)
    E = []
    for b in B:
        e = json.loads(json.dumps(b))
        e.update(name=b["name"] + "_l", parent="leftItem" if b["parent"] == "rightItem" else b["parent"] + "_l", pivot=[-b["pivot"][0], *b["pivot"][1:]])
        if "cubes" in e: e["cubes"] = [GA.espelha_cubo(c) for c in e["cubes"]]
        E.append(e)
    return GA.OSSOS + B + [{"name": "leftArm", "parent": "body", "pivot": [5, 22, 0]}, {"name": "leftItem", "parent": "leftArm", "pivot": [6, 15, 1]}] + E, base


def main():
    T = RP / TEX
    T.mkdir(parents=True, exist_ok=True)
    anims = {}
    GA.grava(RP / "render_controllers/fendas_andarilho.rc.json", {"format_version": "1.10.0", "render_controllers": {
        "controller.render.fendas_andarilho_glow": {"geometry": "Geometry.default", "materials": [{"*": "Material.glow"}], "textures": ["Texture.glow"]}}})
    for nome, modelo, pre, ini, vivo, sig in (("diario", A.diario, PRE_DI, INI_DI, vivo_diario, "di"), ("emblema", A.emblema, PRE_EM, INI_EM, vivo_emblema, "em")):
        q = modelo()
        cor, mer, glow, uvs, lado, tx = A.atlas(q.C, *([(5.0, 4.6, 4.2, 3.6, 3.0, 2.6)] if nome == "emblema" else []))
        B, base = ossos(q, nome, A.cubos(q.C, uvs, [GA.PUNHO[k] - PEGA[nome][k] for k in range(3)]))
        brilha = glow[..., 3].any()
        Image.fromarray(cor).save(T / f"{nome}.png")
        Image.fromarray(mer).save(T / f"{nome}_mer.png")
        for n, c in ((nome, nome), (f"{nome}_glow", f"{nome}_glow")):
            if n.endswith("_glow"):
                if not brilha: continue
                Image.fromarray(glow).save(T / f"{n}.png")
            GA.grava(T / f"{n}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": c, "metalness_emissive_roughness": f"{nome}_mer"}})
        idg = f"fendas_andarilho_{nome}"
        GA.grava(RP / f"models/entity/{idg}.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [{
            "description": {"identifier": f"geometry.{idg}", "texture_width": lado, "texture_height": lado, "visible_bounds_width": 4,
                            "visible_bounds_height": 4, "visible_bounds_offset": [0, 1.5, 0]}, "bones": B}]})
        an = lambda k: f"animation.fendas_andarilho.{nome}_{k}"
        anims[an("lado")] = {"loop": True, "bones": {f"{sig}_mao": {"scale": "context.item_slot == 'main_hand' ? 1.0 : 0.0"},
                                                     f"{sig}_mao_l": {"scale": "context.item_slot == 'off_hand' ? 1.0 : 0.0"}}}
        anims[an("primeira")] = {"loop": True, "bones": primeira(nome)}
        anims[an("terceira")] = {"loop": True, "bones": terceira(nome)}
        anims[an("vivo")] = {"loop": True, "bones": vivo()}
        texturas, materiais, rcs = {"default": f"{TEX}/{nome}"}, {"default": "entity_alphatest"}, ["controller.render.item_default"]
        if brilha:
            texturas["glow"], materiais["glow"] = f"{TEX}/{nome}_glow", "entity_emissive_alpha"
            rcs.append("controller.render.fendas_andarilho_glow")
        GA.grava(RP / f"attachables/{nome}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": {
            "identifier": f"fendas:{nome}", "materials": materiais, "textures": texturas, "geometry": {"default": f"geometry.{idg}"},
            "animations": {k: an(k) for k in ("lado", "primeira", "terceira", "vivo")},
            "scripts": {"initialize": ini, "pre_animation": pre,
                        "animate": ["lado", {"primeira": "context.is_first_person == 1.0"}, {"terceira": "context.is_first_person != 1.0"}, "vivo"]},
            "render_controllers": rcs}}})
        print(nome, len(q.C), "caixas, atlas", lado, "a", tx, "texels por px")
    GA.grava(RP / "animations/fendas_andarilho.animation.json", {"format_version": "1.8.0", "animations": anims})
    for nome, im in (("diario", A.icone_diario()), ("emblema", A.icone_emblema())):
        (RP / "textures/items").mkdir(parents=True, exist_ok=True)
        im.save(RP / f"textures/items/{nome}.png")


if __name__ == "__main__":
    main()
