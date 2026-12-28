#!/usr/bin/python3
"""Artefatos flutuantes (art/artefatos): a forma de repouso desenhada no PRÓPRIO jogador, ao lado do ombro esquerdo, e os ícones dos itens.

A propriedade `fendas:artefato` (1 fogo, 2 gelo, 3 raio, 4 sombra, 5 arcano) escolhe geometria e textura; `fendas:artefato_some` encolhe a
forma pequena enquanto a de ataque (entidade fendas:vfx_art_*, gen_vfx.py) está em cena. Roda no build.sh DEPOIS de gen_aura.py.

Os itens têm attachable próprio (sem ele o jogo desenha o ícone chapado na mão): na secundária nada em 3ª pessoa e o modelo pequeno
girando no canto em 1ª; na principal, o modelo na mão."""
import copy, json, math, os, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ADDON = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else AQUI.parent
BP, RP = ADDON / "BP", ADDON / "RP"
sys.path.append(str(AQUI.parent.parent / "art/artefatos"))
import comum as C
import icones
import icones_historia
icones.ICONES.update(icones_historia.ICONES)
import numpy as np
import gen_armas as GA
from gen_armaduras import NUMEROS
from render_geo import rot_matrix

# ordem = número da propriedade (arcano = Centelha do Aprendiz; do sexto em diante, os de história)
HISTORIA = ("tempo", "maldicao", "musica", "vida", "destino", "almas", "mascara")
ELEMENTOS = ("fogo", "gelo", "raio", "sombra", "arcano") + HISTORIA
PASSO = 16   # `fendas:artefato` = número + PASSO x movimento
# +x = esquerda do jogador, +z = atrás. Centro da forma, em px do modelo
ONDE = (15.0, 31.0, 12.0)
# recuo a mais (px em +z) para o que não cabe em ONDE; vale o MAIOR entre elmo, peitoral, raça e forma. Medido nas geometrias geradas,
# com os quatro artefatos, balanço inteiro, folga >= 1 px (armadura nova ou mais funda: medir e pôr aqui)
RECUO_ELMO = {3: ("sol_morto", "astronomo", "bruxa_pantano", "sol_morto_f", "catedral", "catedral_f", "bruxa_pantano_f", "bruxa_pantano_2",
                  "bruxa_pantano_2_f", "bruxa_pantano_3_f", "vidraca_2", "vidraca_2_f"),
              5: ("rainha_lua_f", "astronomo_f", "catedral_f", "sol_morto_f")}
RECUO_PEITO = {3: ("vidraca",), 7: ("vidraca_f",)}
RECUO_FEERICO, RECUO_ASAS = 10, 3   # asas de libélula (raça) e asas da forma (fendas:forma 2)
ESCALA = {"fogo": .82, "gelo": .82, "raio": .82, "sombra": .72, "arcano": .7,
          "tempo": .68, "maldicao": .62, "musica": .68, "vida": .68, "destino": .68, "almas": .68, "mascara": .68}
SEM_MAO_3P = ("arcano",)   # nada na mão em 3ª pessoa, mesmo na principal: só a forma que flutua
PREFIXO, RC = "fendas_art_", "controller.render.fendas_art"


def grava(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=1) + "\n")


def forma(el):
    """geometria, texturas e clipe `flutua` com os ossos renomeados (os clipes do jogador valem por nome) e presos à âncora"""
    d = C.carrega(el).repouso()
    cor, luz, uv, lado, _ = C.atlas(d, 256)
    geo = C.geometria(d, uv, lado, f"repouso_{el}")
    anc = f"art_{el}_ancora"
    nome = {o["name"]: f"art_{el}_{o['name']}" for o in d["ossos"]}
    soma = lambda v: [C.r2(a + b) for a, b in zip(v, ONDE)]
    ossos = [{"name": "root", "pivot": [0, 0, 0]}, {"name": anc, "parent": "root", "pivot": list(ONDE)}]
    for b in geo["minecraft:geometry"][0]["bones"]:
        b["name"] = nome[b["name"]]
        b["parent"] = nome[b["parent"].removeprefix(f"art_{el}_")] if b.get("parent") else anc
        b["pivot"] = soma(b["pivot"])
        for c in b.get("cubes", []):
            c["origin"] = soma(c["origin"])
            if "pivot" in c: c["pivot"] = soma(c["pivot"])
        ossos.append(b)
    g = geo["minecraft:geometry"][0]
    g["bones"] = ossos
    g["description"].update(visible_bounds_width=7, visible_bounds_height=6)
    clipe = copy.deepcopy(d["clipes"]["flutua"])
    clipe["bones"] = {nome[o]: v for o, v in clipe["bones"].items()}
    falta = [o for o in golpe(el) if f"art_{el}_{o}" not in nome.values()]
    assert not falta, (el, "golpe cita osso que não existe", falta)
    return geo, cor, luz, clipe


# ---------------- os golpes: o artefato se mexe ----------------
# `fendas:artefato` = número (1 a 12) + 16 x movimento: 1 e 2 tiro, 3 e 4 forma de perto, 5 preparo do forte (magia/artefatos.ts).
# Variáveis (só destes dois lugares, jogador e attachable), todas com o prefixo variable.fendas_art_g:
#   _g movimento e _t segundos desde que começou; _a avanço (-1 recua, +1 à frente); _c juntando força; _s solta; _k preparo do forte;
#   _b batida (o coração); _w giro em graus (a lágrima)
G = "variable.fendas_art_g"


def gesto_molang(prop):
    t = f"{G}_t"
    tiro, perto = f"({G}_n == 1.0 || {G}_n == 2.0)", f"({G}_n == 3.0 || {G}_n == 4.0)"
    return [
        f"{G}_n = math.floor(({prop}) / {PASSO}.0);",
        f"{t} = ({G}_n != ({G} ?? 0.0)) ? 0.0 : (({t} ?? 9.0) + query.delta_time);",
        f"{G} = {G}_n;",
        # tiro: recua em 0,07 s, está à frente em 0,13 s (quando o projétil sai) e volta balançando até 0,55 s
        # forma de perto: bote curto, segura enquanto o desenho grande está em cena e balança na volta
        f"{G}_a = {tiro} ? ({t} < 0.07 ? -{t} / 0.07 : ({t} < 0.13 ? -1.0 + ({t} - 0.07) / 0.03 : ({t} < 0.55 ? math.cos(({t} - 0.13) * 900.0) * math.pow(1.0 - ({t} - 0.13) / 0.42, 2.0) : 0.0))) : "
        f"({perto} ? ({t} < 0.15 ? 1.5 * math.sin({t} * 600.0) : ({t} < 0.9 ? 1.5 : ({t} < 1.25 ? 1.5 * math.cos(({t} - 0.9) * 900.0) * math.pow(1.0 - ({t} - 0.9) / 0.35, 2.0) : 0.0))) : 0.0);",
        f"{G}_c = {tiro} ? ({t} < 0.07 ? {t} / 0.07 : ({t} < 0.13 ? 1.0 - ({t} - 0.07) / 0.06 : 0.0)) : 0.0;",
        f"{G}_s = {tiro} ? ({t} < 0.07 ? 0.0 : ({t} < 0.13 ? ({t} - 0.07) / 0.06 : math.max(0.0, 1.0 - ({t} - 0.13) / 0.3))) : "
        f"({perto} && {t} < 0.25 ? math.sin({t} * 720.0) : 0.0);",
        f"{G}_k = {G}_n == 5.0 ? math.min(1.0, {t} / 0.8) : math.max(0.0, ({G}_k ?? 0.0) - query.delta_time * 6.0);",
        f"{G}_b = {tiro} ? math.max(0.0, 1.0 - math.abs({t} - 0.12) / 0.07) + 0.7 * math.max(0.0, 1.0 - math.abs({t} - 0.3) / 0.07) : "
        f"({perto} ? math.max(0.0, 1.0 - math.abs({t} - 0.12) / 0.1) : {G}_k * math.max(0.0, math.sin({t} * {t} * 700.0 + {t} * 360.0)));",
        f"{G}_w = {tiro} ? math.sin(math.min({t} / 0.34, 1.0) * 90.0) * 360.0 : ({G}_k > 0.0 ? {G}_k * {t} * 540.0 : 0.0);",
    ]


# escala do conjunto e tremor do preparo, iguais nas duas câmeras
INCHA = f"(1.0 + 0.38 * {G}_s - 0.2 * {G}_c + 0.55 * {G}_k)"
TREME = (f"math.sin(query.life_time * 2900.0) * {G}_k", f"math.sin(query.life_time * 2300.0 + 90.0) * {G}_k")


def golpe(el):
    """o jeito de cada um soltar o golpe, nos ossos do próprio modelo (somado ao `flutua`)"""
    c, s, k, b, w = (f"{G}_{x}" for x in "cskbw")
    abre = f"math.max({s}, {k})"
    esc = lambda e: {"scale": [e] * 3}
    if el == "fogo":   # o braseiro cospe: a tampa salta, o vaso tomba para a frente e a brasa pula para fora
        return {"lanterna": {"rotation": [f"-10.0 * {c} + 26.0 * {s} + 8.0 * {k}", 0, 0]},
                "tampa": {"position": [0, f"-0.8 * {c} + 3.2 * {abre}", f"1.2 * {s}"], "rotation": [f"-28.0 * {s} - 12.0 * {k}", 0, 0]},
                "brasa": {"position": [0, f"2.2 * {abre}", f"-4.0 * {s}"], "scale": [f"1.0 + 1.1 * {abre}", f"1.0 - 0.3 * {c} + 1.8 * {abre}", f"1.0 + 1.1 * {abre}"]}}
    if el == "gelo":   # a lágrima aperta, gira e estala; os aros se abrem
        return {"gota": {"rotation": [0, w, 0], "scale": [f"1.0 - 0.25 * {c} + 0.45 * {s}", f"1.0 + 0.35 * {c} + 0.1 * {s}", f"1.0 - 0.25 * {c} + 0.45 * {s}"]},
                **{f"aro{i}_eixo": esc(f"1.0 - 0.18 * {c} + 0.28 * {abre}") for i in range(3)}}
    if el == "raio":   # o coração bate forte
        return {"nucleo": esc(f"1.0 - 0.15 * {c} + 0.55 * {b}"), "orbita": esc(f"1.0 - 0.22 * {c} + 0.3 * {abre} + 0.1 * {b}")}
    if el == "sombra":   # o olho aperta e depois se arregala
        return {"palpebra_sup": {"position": [0, f"-0.9 * {c} + 1.5 * {abre}", 0]}, "palpebra_inf": {"position": [0, f"0.9 * {c} - 1.5 * {abre}", 0]},
                "iris": {"scale": [f"1.0 + 0.3 * {abre}", f"1.0 - 0.5 * {c} + 0.4 * {abre}", 1]},
                "pupila": {"scale": [f"1.0 - 0.6 * {abre}", f"1.0 + 0.2 * {abre}", 1]},
                "olho": esc(f"1.0 + 0.18 * {s}"), "lascas": esc(f"1.0 - 0.15 * {c} + 0.35 * {abre}")}
    if el in HISTORIA:
        return golpe_historia(el, abre, c, s, k, b)
    return {"cristal": esc(f"1.0 - 0.2 * {c} + 0.45 * {b} + 0.25 * {s} + 0.2 * {k}"),   # a centelha pulsa e os aros se afastam
            "aro_cima": {"position": [0, f"-0.6 * {c} + 1.8 * {abre} + 0.5 * {b}", 0]}, "aro_baixo": {"position": [0, f"0.6 * {c} - 1.8 * {abre} - 0.5 * {b}", 0]}}


def golpe_historia(el, abre, c, s, k, b):
    esc = lambda e: {"scale": [e] * 3}
    pulsa = lambda base: esc(f"1.0 - 0.18 * {c} + 0.4 * {abre}" if base else f"1.0 + 0.3 * {b} + 0.25 * {abre}")
    if el == "tempo":   # a ampulheta vira e a areia espirra
        return {"corpo": {"rotation": [0, 0, f"180.0 * {abre}"]}, "graos": pulsa(False)}
    if el == "maldicao":   # os alfinetes recuam e cravam
        return {f"pino_{i}": esc(f"1.0 + 0.35 * {c} - 0.45 * {s} + 0.3 * {k}") for i in range(5)} | {"corpo": {"rotation": [0, 0, f"-14.0 * {s} + 8.0 * {c}"]}}
    if el == "musica":   # a tampa abre e a bailarina salta
        return {"dama": {"position": [0, f"3.0 * {abre}", 0], "rotation": [0, f"360.0 * {abre}", 0]}, "tampa": {"rotation": [0, 0, f"22.0 * {abre} - 8.0 * {c}"]}}
    if el == "vida":   # o botão incha e a gaiola se abre
        return {"botao": pulsa(False), "gaiola": {"scale": [f"1.0 + 0.45 * {abre}", f"1.0 - 0.2 * {abre}", f"1.0 + 0.45 * {abre}"]}}
    if el == "destino":   # as cartas escorregam para os lados
        return {f"carta_{i}": {"position": [f"{(i - 2) * 2.2} * {abre}", f"{(2 - abs(i - 2)) * .9} * {abre}", 0], "rotation": [0, 0, f"{(i - 2) * -16} * {abre}"]} for i in range(5)}
    if el == "almas":   # a chama sai pela frente
        return {"chama": {"position": [0, f"3.0 * {abre}", f"-5.0 * {s}"], "scale": [f"1.0 + 0.7 * {abre}"] * 3}, "lados": pulsa(True), "topo": {"position": [0, f"2.4 * {abre}", 0]}}
    return {"alto": {"position": [0, f"2.4 * {abre}", 0]}, "queixo": {"position": [0, f"-2.6 * {abre}", 0]}, "cacos": pulsa(True)}   # a máscara se abre


def recuo_molang():
    """pre_animation: o alvo do recuo pelas mesmas propriedades de aparência, e a âncora chega nele suave"""
    q = lambda n: f"query.property('fendas:{n}')"
    niveis = {}
    for peca, tabela in (("arm_elmo", RECUO_ELMO), ("arm_peito", RECUO_PEITO)):
        for z, ids in tabela.items():
            niveis.setdefault(z, []).extend(f"{q(peca)} == {NUMEROS[i]}" for i in ids)
    niveis.setdefault(RECUO_FEERICO, []).append(f"({q('race')} == 4 && !query.is_item_name_any('slot.armor.chest', 'minecraft:elytra'))")
    niveis.setdefault(RECUO_ASAS, []).append(f"{q('forma')} == 2")
    alvo = "0.0"
    for z in sorted(niveis):
        alvo = f"(({' || '.join(niveis[z])}) ? {z:.1f} : {alvo})"
    # olhando para cima o chapéu e os aros deitam para trás: a âncora recua junto (medido até 45 graus)
    olha = f"({q('arm_elmo')} > 0 ? math.clamp(query.target_x_rotation * -0.2, 0.0, 10.0) : 0.0)"
    return [f"temp.fendas_art_z = {alvo} + {olha};",
            "variable.fendas_art_z = (variable.fendas_art_z ?? temp.fendas_art_z) + (temp.fendas_art_z - (variable.fendas_art_z ?? temp.fendas_art_z)) * math.clamp(query.delta_time * 6.0, 0.0, 1.0);"]


# ---------------- na mão: attachable ----------------
# 1ª pessoa, na calibração do ver_primeira.py: fração da altura da tela a partir do centro (x, y), altura na tela e distância (px)
CANTO = {"off_hand": (-.60, -.29, .075), "main_hand": (.46, -.24, .18)}
FUNDO = 18.0
# no cliente tudo o que se segura aparece mais baixo que na calibração: 0,18 a 0,21 da altura da tela, medido em varinha, violino,
# tambores e artefato (dois personagens, 26 e 27/12). CANTO é onde se QUER ver; o desvio entra aqui
DESVIO = .21
# formas de corpo inteiro (gen_formas.INTEIRAS): o modelo solto não herda a escala 0 que elas dão ao leftItem, então ele mesmo se esconde
INTEIRAS = (1, 3, 5, 8, 9)
NA_MAO_3P = (.55, (-6.0, 12.0, -3.0))   # escala e centro na mão principal, em 3ª pessoa (pose parada)
PIVO = {"off_hand": (6.0, 15.0, 1.0), "main_hand": (-6.0, 15.0, 1.0)}   # leftItem / rightItem
RC_MAO = "controller.render.fendas_art_mao"


def mira_tela(mao, altura_modelo):
    """(centro no mundo da 1ª pessoa, escala) para o modelo aparecer no canto pedido"""
    u, v, alto = CANTO[mao]
    d = FUNDO
    alvo = GA._CAM + np.array([u * d / .803, (v + DESVIO) * d / .803, d])
    return alvo, alto * d / (.803 * altura_modelo)


def pose_primeira(mao, alvo):
    """(position, rotation) do osso do encaixe: o modelo em pé, de frente para a câmera"""
    R = lambda r: rot_matrix(-r[0], r[1], -r[2])
    if mao == "off_hand":   # osso solto, sem pai no jogador: fica no espaço do modelo, e nenhum clipe de braço ou tronco o arrasta
        return [C.r2(a - b) for a, b in zip(alvo, PIVO[mao])], [0, 0, 0]
    M, piv = R((95, -45, 115)), np.array([-5., 22, 0])   # animation.player.first_person.empty_hand
    T = piv - M @ piv + np.array([13.5, -10, 12]) + M @ np.array([0, 0, -1.])
    Q = M.T
    ry = math.asin(max(-1, min(1, -Q[2, 0]))); rx = math.atan2(Q[2, 1], Q[2, 2]); rz = math.atan2(Q[1, 0], Q[0, 0])
    rot = [-math.degrees(rx), math.degrees(ry), -math.degrees(rz)]
    assert np.allclose(R(rot), Q, atol=1e-6)
    return [C.r2(v) for v in M.T @ (alvo - T) - np.array(PIVO[mao])], [C.r2(v) for v in rot]


def na_mao(el, geo, clipe, golpes):
    """attachable do item: o mesmo modelo para as duas mãos, cada lado só aparece no seu caso. O da mão principal vai preso ao
    rightItem; o da secundária (só 1ª pessoa) é SOLTO: nome que o jogador não tem e sem pai."""
    base = [b for b in geo["minecraft:geometry"][0]["bones"] if b["name"] not in ("root", f"art_{el}_ancora")]
    ys = [y for b in base for c in b.get("cubes", []) for y in (c["origin"][1], c["origin"][1] + c["size"][1])]
    altura = max(ys) - min(ys)
    ossos = [{"name": "root", "pivot": [0, 0, 0]}, {"name": "waist", "parent": "root", "pivot": [0, 12, 0]}, {"name": "body", "parent": "waist", "pivot": [0, 24, 0]},
             {"name": "rightArm", "parent": "body", "pivot": [-5, 22, 0]}, {"name": "rightItem", "parent": "rightArm", "pivot": list(PIVO["main_hand"])},
             {"name": "leftArm", "parent": "body", "pivot": [5, 22, 0]}, {"name": "leftItem", "parent": "leftArm", "pivot": list(PIVO["off_hand"])}]
    lado, primeira, gira, flutua, golpeia = {}, {}, {}, {}, {}
    for mao, p, pai in (("off_hand", "e", None), ("main_hand", "d", "rightItem")):
        piv = list(PIVO[mao])
        ossos += [{"name": f"art_{p}_encaixe", **({"parent": pai} if pai else {}), "pivot": piv}, {"name": f"art_{p}_ver", "parent": f"art_{p}_encaixe", "pivot": piv},
                  {"name": f"art_{p}_gira", "parent": f"art_{p}_ver", "pivot": piv}]
        nome = {b["name"]: f"art_{p}_{b['name']}" for b in base}
        vai = lambda v: [C.r2(a - o + n) for a, o, n in zip(v, ONDE, piv)]
        for b in copy.deepcopy(base):
            b["parent"] = nome.get(b["parent"], f"art_{p}_gira")
            b["name"] = nome[b["name"]]; b["pivot"] = vai(b["pivot"])
            for c in b.get("cubes", []):
                c["origin"] = vai(c["origin"])
                if "pivot" in c: c["pivot"] = vai(c["pivot"])
            ossos.append(b)
        flutua.update({nome[o]: v for o, v in clipe["bones"].items()})
        if mao == "off_hand": golpeia.update({nome[f"art_{el}_{o}"]: v for o, v in golpes.items()})
        alvo, escala = mira_tela(mao, altura)
        pos, rot = pose_primeira(mao, alvo)
        primeira[f"art_{p}_encaixe"] = {"position": pos, **({"rotation": rot} if any(rot) else {})}
        if mao == "off_hand":   # só o dono, em 1ª pessoa, e some enquanto a forma de ataque está em cena
            inteira = " || ".join(f"v.fendas_art_forma == {n}.0" for n in INTEIRAS)
            ver = f"(c.item_slot == 'off_hand' && c.is_first_person && !({inteira})) ? {escala:.4f} * (v.fendas_art_a ?? 1.0) : 0.0"
            volta = "-38.0 + math.sin(query.life_time * 40.0) * 28.0" if el == "sombra" else "query.life_time * 28.0"   # o olho não mostra as costas
            # no golpe: avança para longe e um pouco para o meio da tela (a mira fica livre); no forte sobe, cresce e treme
            gira[f"art_{p}_gira"] = {"rotation": [0, volta, 0], "scale": [INCHA] * 3,
                                     "position": [f"5.0 * {G}_a + 0.6 * {TREME[0]}",
                                                  f"math.sin(query.life_time * 90.0) * 0.6 + 3.0 * {G}_a + 6.0 * {G}_k + 0.6 * {TREME[1]}",
                                                  f"7.0 * {G}_a"]}
        else:
            tres, onde = NA_MAO_3P
            if el in SEM_MAO_3P: tres = 0.0
            ver = f"c.item_slot == 'main_hand' ? (c.is_first_person ? {escala:.4f} : {tres}) : 0.0"
            primeira[f"art_{p}_encaixe"]["position"] = [f"c.is_first_person ? {a} : {C.r2(b - o)}" for a, b, o in zip(pos, onde, piv)]
            primeira[f"art_{p}_encaixe"]["rotation"] = [f"c.is_first_person ? {a} : 0.0" for a in rot]
        lado[f"art_{p}_ver"] = {"scale": [ver] * 3}
    g = copy.deepcopy(geo)
    g["minecraft:geometry"][0]["bones"] = ossos
    g["minecraft:geometry"][0]["description"]["identifier"] = f"geometry.fendas.art_mao_{el}"
    grava(RP / f"models/entity/artefatos/mao_{el}.geo.json", g)
    anims = {"lado": {"loop": True, "bones": lado}, "pose": {"loop": True, "bones": primeira}, "gira": {"loop": True, "bones": gira},
             "flutua": {**{k: v for k, v in clipe.items() if k != "bones"}, "bones": flutua}, "golpe": {"loop": True, "bones": golpeia}}
    grava(RP / f"attachables/artefato_{el}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": {
        "identifier": f"fendas:artefato_{el}",
        "materials": {"default": "entity_alphatest", "enchanted": "entity_alphatest_glint", "luz": "entity_emissive_alpha"},
        "textures": {"default": f"textures/entity/artefatos/{el}", "enchanted": "textures/misc/enchanted_item_glint", "luz": f"textures/entity/artefatos/{el}_luz"},
        "geometry": {"default": f"geometry.fendas.art_mao_{el}"},
        "animations": {n: f"animation.fendas.art_mao_{el}_{n}" for n in anims},
        "scripts": {"initialize": ["v.fendas_art_a = 1.0;"],
                    "pre_animation": gesto_molang("c.owning_entity -> q.property('fendas:artefato')") + ["v.fendas_art_forma = c.owning_entity -> q.property('fendas:forma');",
                                      "v.fendas_art_a = math.clamp((v.fendas_art_a ?? 1.0) + ((c.owning_entity -> q.property('fendas:artefato_some')) ? -5.0 : 5.0) * q.delta_time, 0.0, 1.0);"],
                    "animate": list(anims)},
        "render_controllers": ["controller.render.item_default", RC_MAO]}}})
    return {f"animation.fendas.art_mao_{el}_{n}": a for n, a in anims.items()}


def pairar(el, k):
    """balanço de leve da âncora, o encolher de quando a forma vira ataque e o avanço dos golpes (-z é a frente)"""
    s = f"variable.fendas_art * {ESCALA[el]} * {INCHA}"
    return {"loop": True, "bones": {f"art_{el}_ancora": {
        "position": [f"math.sin(query.life_time * 55.0 + {k * 40}) * 0.4 + 0.7 * {TREME[0]}",
                     f"math.sin(query.life_time * 105.0) * 0.8 + 2.2 * {G}_a - 1.5 * {G}_c + 7.0 * {G}_k + 0.7 * {TREME[1]}",
                     f"(variable.fendas_art_z ?? 0.0) - 7.0 * {G}_a"],
        # a câmera fica atrás: o olho vigia as costas do dono, senão só se veria a pedra
        **({"rotation": [0, "180.0 + math.sin(query.life_time * 40.0) * 32.0", 0]} if el == "sombra" else {}),
        "scale": [s, s, s]}}}


def main():
    ep = RP / "entity/player.entity.json"
    ent = json.loads(ep.read_text()); D = ent["minecraft:client_entity"]["description"]
    for k in ("geometry", "textures", "animations"):
        D[k] = {n: v for n, v in D[k].items() if not n.startswith(PREFIXO)}
    D["render_controllers"] = [r for r in D["render_controllers"] if not (next(iter(r)) if isinstance(r, dict) else r).startswith(RC)]
    S = D["scripts"]
    S["animate"] = [a for a in S["animate"] if not (isinstance(a, dict) and next(iter(a)).startswith(PREFIXO))]
    D["materials"]["fendas_art"] = "entity_alphatest"
    D["materials"]["fendas_luz"] = "entity_emissive_alpha"
    VALOR = "query.property('fendas:artefato')"
    P = f"math.mod({VALOR}, {PASSO}.0)"   # só o número do artefato; o resto é o movimento em curso
    anims = {}
    TEX = RP / "textures/entity/artefatos"
    TEX.mkdir(parents=True, exist_ok=True)
    for k, el in enumerate(ELEMENTOS, 1):
        geo, cor, luz, clipe = forma(el)
        grava(RP / f"models/entity/artefatos/repouso_{el}.geo.json", geo)
        cor.save(TEX / f"{el}.png"); luz.save(TEX / f"{el}_luz.png")
        grava(TEX / f"{el}_luz.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": f"{el}_luz", "metalness_emissive_roughness": [0, 255, 255]}})
        D["geometry"][PREFIXO + el] = geo["minecraft:geometry"][0]["description"]["identifier"]
        D["textures"][PREFIXO + el] = f"textures/entity/artefatos/{el}"
        D["textures"][PREFIXO + el + "_luz"] = f"textures/entity/artefatos/{el}_luz"
        golpes = golpe(el)
        no_corpo = {"loop": True, "bones": {f"art_{el}_{o}": v for o, v in golpes.items()}}
        for nome, a in (("flutua", clipe), ("pairar", pairar(el, k)), ("golpe", no_corpo)):
            anims[f"animation.fendas.art_{el}_{nome}"] = a
            D["animations"][f"{PREFIXO}{el}_{nome}"] = f"animation.fendas.art_{el}_{nome}"
            S["animate"].append({f"{PREFIXO}{el}_{nome}": f"!variable.is_first_person && {P} == {k}"})
        icones.ICONES[el]().save(RP / f"textures/items/artefato_{el}.png")
        anims.update(na_mao(el, geo, clipe, golpes))

    S["pre_animation"] = [x for x in S.get("pre_animation", []) if "fendas_art" not in x]
    # 0,2 s para sumir ou voltar
    S["pre_animation"].append("variable.fendas_art = math.clamp((variable.fendas_art ?? 1.0) + (query.property('fendas:artefato_some') ? -5.0 : 5.0) * query.delta_time, 0.0, 1.0);")

    S["pre_animation"] += recuo_molang()
    S["pre_animation"] += gesto_molang(VALOR)

    # as mesmas condições das outras camadas (gen_aura.py)
    ver = f"!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && !query.is_invisible && query.is_alive && {P} > 0"
    i = f"math.clamp({P} - 1, 0, {len(ELEMENTOS) - 1})"
    rcs = {}
    for suf, mat in (("", "fendas_art"), ("_luz", "fendas_luz")):
        rcs[RC + suf] = {"arrays": {"geometries": {"Array.g": [f"Geometry.{PREFIXO}{e}" for e in ELEMENTOS]},
                                    "textures": {"Array.t": [f"Texture.{PREFIXO}{e}{suf}" for e in ELEMENTOS]}},
                         "geometry": f"Array.g[{i}]", "materials": [{"*": f"Material.{mat}"}], "textures": [f"Array.t[{i}]"],
                         **({"ignore_lighting": True} if suf else {})}
        D["render_controllers"].append({RC + suf: ver})
    rcs[RC_MAO] = {"geometry": "Geometry.default", "materials": [{"*": "Material.luz"}], "textures": ["Texture.luz"], "ignore_lighting": True}
    grava(RP / "render_controllers/fendas_artefatos.rc.json", {"format_version": "1.10.0", "render_controllers": rcs})
    grava(RP / "animations/fendas_artefatos.animation.json", {"format_version": "1.8.0", "animations": anims})
    ep.write_text(json.dumps(ent, indent=1))
    print("artefatos:", ", ".join(ELEMENTOS))


if __name__ == "__main__":
    main()
