"""Attachables, poses e gestos dos frascos (frascos.py), e o frasco em voo.

Ossos: `rightItem` > fr_mao (1ª pessoa: põe no canto) > fr_pose (3ª pessoa: em pé, à frente do punho) > fr_ges (gesto, gira na
boca do frasco) > fr_corpo > peças (fr_liq, fr_rolha, fr_anel, fr_pend, fr_pincel, fr_bol*...). A mão esquerda é a mesma
cadeia espelhada, com `_l`. Depois do fr_mao os eixos do modelo são quase os da câmera (x direita, y cima, z frente).

Estado só no cliente (pre_animation, prefixo v.fendas_fr_): `p` = andamento do uso (query.main_hand_item_use_duration), `w` = peso
do gesto, `a` = inclinação do líquido (mola puxada pelo passo e pelo giro do dono). Sem as variáveis, tudo vale 0 = repouso."""
import json

import numpy as np

import frascos as F

V = "v.fendas_fr_"
# 1ª pessoa: onde se quer VER a pega (unidades = altura da tela, a partir do centro); no cliente tudo aparece ~0,21 abaixo da
# calibração (ver gen_artefatos.DESVIO), então o desvio entra na conta
DESVIO, FUNDO = .21, 16.0
# forma: (u, v, escala)
PRIMEIRA = {"pocao": (.57, -.34, .72), "elixir": (.57, -.34, .62), "oleo": (.56, -.35, .7), "arremesso": (.57, -.34, .7),
            "bruxa": (.58, -.35, .62), "borra": (.54, -.36, .66)}
# 3ª pessoa: (x, y, z) a partir do punho, giro em x para ficar em pé com o braço na pose de segurar (-18°), escala
TERCEIRA = {"pocao": ((-.6, .2, -2.2), 18, .95), "elixir": ((-.6, .2, -2.0), 18, .85), "oleo": ((-.8, .2, -2.3), 18, .9),
            "arremesso": ((-.8, .2, -2.4), 18, .9), "bruxa": ((-.8, .2, -2.3), 18, .85), "borra": ((-.8, .4, -2.8), 18, .85)}

PRE = [
    f"{V}dt = math.min(query.delta_time, 0.05);",
    f"{V}usa = (c.item_slot == 'main_hand' && query.main_hand_item_use_duration > 0.0) ? 1.0 : 0.0;",
    f"{V}p = {V}usa > 0.5 ? math.clamp((query.main_hand_item_max_duration - query.main_hand_item_use_duration + query.frame_alpha) / math.max(1.0, query.main_hand_item_max_duration), 0.0, 1.0) : {V}p;",
    f"{V}w = math.clamp({V}w + ({V}usa > 0.5 ? 9.0 : -6.0) * {V}dt, 0.0, 1.0);",
    f"{V}p = {V}w > 0.0 ? {V}p : 0.0;",
    # destampa (0 a 15%), leva à boca (10 a 32%), o nível desce (30 a 95%)
    f"{V}h = math.clamp({V}p / 0.15, 0.0, 1.0);",
    f"{V}tampa = {V}h * {V}h * (3.0 - 2.0 * {V}h) * {V}w;",
    f"{V}h = math.clamp(({V}p - 0.1) / 0.22, 0.0, 1.0);",
    f"{V}boca = {V}h * {V}h * (3.0 - 2.0 * {V}h) * {V}w;",
    f"{V}gole = math.clamp(({V}p - 0.3) / 0.65, 0.0, 1.0) * {V}w;",
    # óleo: o pincel sai do pote (0 a 20%) e passa três vezes (20 a 95%)
    f"{V}h = math.clamp({V}p / 0.2, 0.0, 1.0);",
    f"{V}saca = {V}h * {V}h * (3.0 - 2.0 * {V}h) * {V}w;",
    f"{V}passa = math.clamp(({V}p - 0.2) / 0.75, 0.0, 1.0);",
    f"{V}vai = math.sin({V}passa * 1080.0 - 90.0) * {V}saca;",
    # balanço do líquido: mola puxada pelo giro do corpo e pelo passo do dono
    f"{V}yaw = c.owning_entity -> q.body_y_rotation;",
    f"{V}dy = math.clamp(math.mod({V}yaw - {V}yaw0 + 540.0, 360.0) - 180.0, -15.0, 15.0);",
    f"{V}yaw0 = {V}yaw;",
    f"{V}mv = math.clamp((c.owning_entity -> q.modified_move_speed) * 4.0, 0.0, 1.0);",
    f"{V}vel = math.clamp({V}vel + (-90.0 * {V}a - 5.0 * {V}vel + 420.0 * {V}mv * math.sin(query.life_time * 560.0)) * {V}dt - {V}dy * 3.0, -200.0, 200.0);",
    f"{V}a = math.clamp({V}a + {V}vel * {V}dt, -9.0, 9.0);",
]
INICIA = [f"{V}{n} = 0.0;" for n in ("dt", "usa", "p", "w", "h", "tampa", "boca", "gole", "saca", "passa", "vai", "yaw", "yaw0", "dy", "mv", "vel", "a")]


def _lados(bones):
    """os mesmos canais na mão esquerda, espelhados (x da posição, y e z do giro)"""
    def neg(e):
        if isinstance(e, (int, float)): return -e
        return f"-({e})"
    out = dict(bones)
    for o, c in bones.items():
        e = dict(c)
        if "position" in e: e["position"] = [neg(e["position"][0]), *e["position"][1:]]
        if "rotation" in e: e["rotation"] = [e["rotation"][0], neg(e["rotation"][1]), neg(e["rotation"][2])]
        out[o + "_l"] = e
    return out


def _fp(a, b):
    """a em 1ª pessoa, b em 3ª"""
    return f"context.is_first_person == 1.0 ? ({a}) : ({b})"


# óleo em 3ª pessoa: ângulos dos braços do jogador (graus, no arquivo). A direita segura o pote à frente; a esquerda leva o pincel.
# esquerda = centro + vai * passada; o pincel é posto na mão esquerda por conta (pincel3), não a olho
OLEO_DIR = (-52.0, -14.0, 0.0)
OLEO_ESQ, OLEO_PASSA = (-62.0, 34.0, 0.0), (13.0, 7.0, 0.0)
OLEO_GIRA = 62.0            # giro do pincel na mão (cerdas para o pote)
OL = "v.fendas_ol_"
OLEOS = ("oleo_fogo", "oleo_gelo", "oleo_sagrado")


def pincel3(G):
    """deslocamento do osso fr_pincel que o deixa na mão esquerda: (centro, por unidade de `vai`)"""
    from render_geo import rot_matrix as rm
    R = lambda r: rm(-r[0], r[1], -r[2])
    m, info = F.modelo("oleo_fogo")
    P = np.array(G["PUNHO"], float); base = P - [0, info["pega"], 0]
    piv = base + np.array(m.ossos["fr_pincel"]["pivot"])
    pos, rx, e = TERCEIRA["oleo"]
    ombro_d, ombro_e = np.array([-5., 22, 0]), np.array([5., 22, 0])
    A = R(OLEO_DIR); C = R((rx - 18 - OLEO_DIR[0], 0, 0)) * e
    def no_corpo(q):        # mundo -> eixos do frasco
        q = A.T @ (q - ombro_d) + ombro_d
        return np.linalg.inv(C) @ (q - P - np.array(pos)) + P
    mao = lambda v: R([c + v * p for c, p in zip(OLEO_ESQ, OLEO_PASSA)]) @ (np.array([6., 12.6, -1.6]) - ombro_e) + ombro_e
    a, b = (no_corpo(mao(v)) - piv for v in (-1, 1))
    return (a + b) / 2, (b - a) / 2


def animacoes(G):
    w, a, gole, tampa, boca = V + "w", V + "a", V + "gole", V + "tampa", V + "boca"
    T = "query.life_time"
    out = {}
    out["lado"] = {"fr_mao": {"scale": "context.item_slot == 'main_hand' ? 1.0 : 0.0"}, "fr_mao_l": {"scale": "context.item_slot == 'off_hand' ? 1.0 : 0.0"}}
    for f, (u, v, e) in PRIMEIRA.items():
        alvo = G["_CAM"] + np.array([u * FUNDO / .803, (v + DESVIO) * FUNDO / .803, FUNDO])
        b = {}
        for suf, esq in (("", False), ("_l", True)):
            # a tigela se inclina para a câmera, para o caldo aparecer
            cima = (-.06, .9, -.43) if f == "borra" else (-.06, 1, .03)
            pos, rot = G["primeira"](1, alvo, cima, (.93, 0, -.36), 0, esq)
            b["fr_mao" + suf] = {"position": pos, "rotation": rot, "scale": e}
        out[f"primeira_{f}"] = b
        pos, rx, e3 = TERCEIRA[f]
        out[f"terceira_{f}"] = _lados({"fr_pose": {"position": list(pos), "rotation": [rx, 0, 0], "scale": e3}})
    balanco = {"rotation": [f"math.sin({T} * 190.0) * {V}mv * 2.0", 0, f"{a} * 0.8"]}
    out["vivo"] = _lados({
        "fr_liq": balanco,
        "fr_anel": {"rotation": [f"math.sin({T} * 70.0) * 5.0", f"{T} * 45.0", f"{a} * 0.6"], "position": [0, f"math.sin({T} * 110.0) * 0.18", 0]},
        "fr_pend": {"rotation": [f"math.sin({T} * 130.0 + 40.0) * (2.0 + {V}mv * 10.0)", 0, f"{a} * 2.2 + math.sin({T} * 95.0) * 3.0"]},
        "fr_pavio": {"rotation": [0, 0, f"{a} * 0.7"]},
        "fr_brasa": {"scale": f"0.85 + 0.2 * math.sin({T} * 900.0) * math.sin({T} * 370.0)"},
        "fr_bol1": {"position": [0, f"math.abs(math.sin({T} * 47.0)) * 1.3 * (1.0 - {gole})", 0], "scale": f"math.clamp(1.0 - {gole} * 2.0, 0.0, 1.0)"},
        "fr_bol2": {"position": [0, f"math.abs(math.sin({T} * 61.0 + 70.0)) * 1.6 * (1.0 - {gole})", 0], "scale": f"math.clamp(1.0 - {gole} * 2.0, 0.0, 1.0)"},
    })
    # beber: a rolha salta e some de lado; o frasco vira em volta da boca; o nível desce até o fim
    out["beber"] = _lados({
        "fr_rolha": {"position": [f"{tampa} * 2.6", f"{tampa} * 3.0 - {boca} * 1.5", 0], "rotation": [0, 0, f"-{tampa} * 80.0"],
                     "scale": f"1.0 - math.clamp(({tampa} - 0.75) * 4.0, 0.0, 1.0)"},
        "fr_ges": {"rotation": [_fp(f"-{boca} * 24.0 - {gole} * 12.0", f"{boca} * 28.0 + {gole} * 18.0"), 0, _fp(f"-{boca} * 48.0 - {gole} * 28.0", f"{boca} * 18.0")],
                   "position": [_fp(f"-{boca} * 2.2", f"{boca} * 1.2"), _fp(f"{boca} * 1.4", f"-{boca} * 0.6"), _fp("0.0", f"{boca} * 0.8")]},
        "fr_liq": {"scale": [1.0, f"math.max(0.0, 1.0 - {gole} * 1.04)", 1.0]},
    })
    # borra: a tigela vira pela beira; o caldo baixa
    out["borra"] = _lados({
        "fr_ges": {"rotation": [_fp(f"-{boca} * 30.0 - {gole} * 14.0", f"{boca} * 24.0 + {gole} * 16.0"), 0, _fp(f"-{boca} * 18.0", "0.0")],
                   "position": [_fp(f"-{boca} * 3.0", f"{boca} * 1.0"), _fp(f"{boca} * 1.6", "0.0"), 0]},
        "fr_liq": {"position": [0, f"-{gole} * 0.7", 0], "scale": [f"1.0 - {gole} * 0.25", f"math.max(0.0, 1.0 - {gole} * 1.04)", f"1.0 - {gole} * 0.25"]},
        "fr_ar1": {"position": [0, f"math.mod({T} * 0.9, 1.6)", 0], "scale": f"(1.0 - {gole}) * math.clamp(1.6 - math.mod({T} * 0.9, 1.6), 0.0, 1.0)"},
        "fr_ar2": {"position": [0, f"math.mod({T} * 0.7 + 0.8, 1.6)", 0], "scale": f"(1.0 - {gole}) * math.clamp(1.6 - math.mod({T} * 0.7 + 0.8, 1.6), 0.0, 1.0)"},
    })
    # óleo: o pincel sai do pote e passa na arma (à frente e para o meio), o pote tomba um pouco
    saca, vai, passa = V + "saca", V + "vai", V + "passa"
    out["oleo"] = _lados({
        "fr_rolha": {"position": [f"-{saca} * 2.6", f"{saca} * 1.4", f"{saca} * 1.0"], "rotation": [0, 0, f"{saca} * 34.0"]},
        "fr_pose": {"rotation": [_fp("0.0", f"{w} * {-18 - OLEO_DIR[0]:.1f}"), 0, 0]},
        "fr_pincel": {"position": [_fp(p1, f"{saca} * ({c:.2f}) + {vai} * ({k:.2f})") for p1, c, k in zip(
                          (f"-{saca} * 8.0 + {vai} * 2.8", f"{saca} * 4.2 - {vai} * 1.6", f"-{saca} * 1.2"), *pincel3(G))],
                      "rotation": [0, 0, _fp(f"{saca} * 52.0 + {vai} * 22.0", f"{saca} * {OLEO_GIRA} + {vai} * 14.0")], "scale": f"1.0 + {saca} * 0.25"},
        "fr_gota": {"scale": [f"1.0 + {saca} * 0.3", f"1.0 + {saca} * (0.6 + 0.9 * math.abs(math.sin({passa} * 540.0)))", 1.0]},
        "fr_ges": {"rotation": [0, 0, _fp(f"{saca} * 7.0 + {vai} * 3.0", "0.0")]},
        "fr_liq": {"scale": [1.0, f"1.0 - {passa} * {w} * 0.3", 1.0]},
    })
    # no corpo do jogador (gen_oleo.py): o jogo só reconhece o pincel dele, e todo outro item em uso ia à boca
    pesa = lambda alvo, passo, k: f"({alvo:.1f} + {OL}vai * {passo:.1f} - this) * {OL}{k}"
    out["jogador_oleo"] = {"rightArm": {"rotation": [pesa(x, 0, "w") for x in OLEO_DIR]},
                           "leftArm": {"rotation": [pesa(x, p, "saca") for x, p in zip(OLEO_ESQ, OLEO_PASSA)]}}
    usa = lambda a, b: f"(variable.use_item_startup_progress * {a} + variable.use_item_interval_progress * {b}) * (1.0 - {OL}e)"
    out["jogador_usa"] = {"rightArm": {"rotation": [usa(-60.0, 11.25), usa(-22.5, 11.25), usa(-5.625, 11.25)]}}
    nome = lambda k: f"animation.fendas_frasco.{k}"
    G["grava"](G["RP"] / "animations/fendas_frascos.animation.json", {"format_version": "1.8.0", "animations": {
        nome(k): {"loop": True, "bones": b} for k, b in out.items()}})
    return nome


def jogador(RP):
    """liga o gesto do óleo no jogador; os outros itens em uso seguem com o gesto do jogo"""
    p = RP / "entity/player.entity.json"
    ent = json.loads(p.read_text()); D = ent["minecraft:client_entity"]["description"]; S = D["scripts"]
    D["animations"]["use_item_progress"] = "animation.fendas_frasco.jogador_usa"
    D["animations"]["fendas_oleo"] = "animation.fendas_frasco.jogador_oleo"
    quais = ", ".join(f"'fendas:{o}'" for o in OLEOS)
    pre = [f"{OL}e = query.is_item_name_any('slot.weapon.mainhand', 0, {quais}) ? 1.0 : 0.0;",
           f"{OL}usa = ({OL}e > 0.5 && query.main_hand_item_use_duration > 0.0) ? 1.0 : 0.0;"]
    # mesmas contas do frasco (PRE), para mão e pincel andarem juntos
    pre += [l.replace(V, OL) for l in PRE if l.split(" = ")[0].replace(V, "") in ("dt", "p", "w", "saca", "passa", "vai")]
    h = f"{OL}h = math.clamp({OL}p / 0.2, 0.0, 1.0);"
    pre.insert(next(i for i, l in enumerate(pre) if l.startswith(f"{OL}saca")), h)
    S["pre_animation"] = [l for l in S["pre_animation"] if not l.startswith(OL)] + pre
    S["initialize"] = [l for l in S["initialize"] if not l.startswith(OL)] + [f"{OL}{n} = 0.0;" for n in ("e", "dt", "usa", "p", "w", "h", "saca", "passa", "vai")]
    S["animate"] = [a for a in S["animate"] if not (isinstance(a, dict) and "fendas_oleo" in a)]
    S["animate"].append({"fendas_oleo": f"!variable.is_first_person && {OL}w > 0.0"})
    p.write_text(json.dumps(ent, indent=1))
    return pre


def ossos(G, m, info, cubos):
    """esqueleto com as duas mãos"""
    P = list(G["PUNHO"])
    base = (P[0], P[1] - info["pega"], P[2])
    pt = lambda p: [F.r4(base[k] + p[k]) for k in range(3)]
    meus = lambda o: [q for q, c in zip(cubos, m.C) if c.get("osso") == o]
    B = [{"name": "fr_mao", "parent": "rightItem", "pivot": P}, {"name": "fr_pose", "parent": "fr_mao", "pivot": P},
         {"name": "fr_ges", "parent": "fr_pose", "pivot": pt((0, info["boca"], 0))},
         {"name": "fr_corpo", "parent": "fr_ges", "pivot": P, "cubes": meus(None)}]
    for o, d in m.ossos.items():
        B.append({"name": o, "parent": d["pai"], "pivot": pt(d["pivot"]), "cubes": meus(o)})
    usados = {c.get("osso") for c in m.C} - {None}
    assert usados <= set(m.ossos), usados - set(m.ossos)
    E = []
    for b in B:
        e = json.loads(json.dumps(b))
        e.update(name=b["name"] + "_l", parent="leftItem" if b["parent"] == "rightItem" else b["parent"] + "_l", pivot=[-b["pivot"][0], *b["pivot"][1:]])
        if "cubes" in e: e["cubes"] = [G["espelha_cubo"](c) for c in e["cubes"]]
        E.append(e)
    return G["OSSOS"] + B + [{"name": "leftArm", "parent": "body", "pivot": [5, 22, 0]}, {"name": "leftItem", "parent": "leftArm", "pivot": [6, 15, 1]}] + E


GESTO = {"pocao": "beber", "elixir": "beber", "bruxa": "beber", "oleo": "oleo", "borra": "borra", "arremesso": None}


def gera(G):
    RP = G["RP"]
    T = RP / "textures/entity/frascos"
    nome = animacoes(G)
    G["grava"](RP / "render_controllers/fendas_frascos.rc.json", {"format_version": "1.10.0", "render_controllers": {
        "controller.render.fendas_frasco_glow": {"geometry": "Geometry.default", "materials": [{"*": "Material.glow"}], "textures": ["Texture.glow"]}}})
    for n in F.FRASCOS:
        m, info = F.modelo(n)
        cor, mer, glow, uvs, lado = F.atlas(m.C)
        P = G["PUNHO"]
        cub = F.cubos(m.C, uvs, (P[0], P[1] - info["pega"], P[2]))
        idg = f"fendas_frasco_{n}"
        G["grava"](RP / f"models/entity/{idg}.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [{
            "description": {"identifier": f"geometry.{idg}", "texture_width": lado, "texture_height": lado, "visible_bounds_width": 4,
                            "visible_bounds_height": 4, "visible_bounds_offset": [0, 1.5, 0]},
            "bones": ossos(G, m, info, cub)}]})
        F.grava_tex(G, T, n, cor, mer, glow)
        forma, g = info["forma"], GESTO[info["forma"]]
        anims = {"lado": nome("lado"), "primeira": nome(f"primeira_{forma}"), "terceira": nome(f"terceira_{forma}"), "vivo": nome("vivo")}
        animate = ["lado", {"primeira": "context.is_first_person == 1.0"}, {"terceira": "context.is_first_person == 1.0 ? 0.0 : 1.0"}, "vivo"]
        if g:
            anims["gesto"] = nome(g)
            animate.append("gesto")
        G["grava"](RP / f"attachables/{n}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": {
            "identifier": f"fendas:{n}",
            "materials": {"default": "entity_alphatest", "glow": "entity_emissive_alpha"},
            "textures": {"default": f"textures/entity/frascos/{n}", "glow": f"textures/entity/frascos/{n}_glow"},
            "geometry": {"default": f"geometry.{idg}"}, "animations": anims,
            "scripts": {"initialize": INICIA, "pre_animation": PRE, "animate": animate},
            "render_controllers": ["controller.render.item_default", "controller.render.fendas_frasco_glow"]}}})
        print(n, len(m.C), "caixas", lado)


# ---------------------------------------------------------------- o frasco no ar (efeito pr_voa_<qual>, gen_vfx.py)

def voo(n, grava, RP, TEX):
    """geometria, texturas e descrição do frasco arremessado: gira no voo e deixa um rastro curto da cor.
    Frente = -Z; `fendas:inclina` segue o arco (preparos_efeitos.ts). Devolve (render controllers, clipe, cliente)"""
    nome = f"frasco_{n}"
    m, info = F.modelo(nome)
    # o rastro: contas da cor, cada vez menores, atrás (+z); ficam fora do giro
    R = F.M()
    for k, (z, e) in enumerate(((4.6, 2.2), (7.6, 1.7), (10.2, 1.25), (12.5, .85), (14.4, .55))):
        R.b((.5, -.6, .35, -.3, .2)[k], (-.4, .3, -.5, .45, -.2)[k] - e / 2, z, e, e, e, f"liq_{nome}", "rastro")
    cor, mer, glow, uvs, lado = F.atlas(m.C + R.C)
    cub = F.cubos(m.C, uvs[:len(m.C)], (0, -info["pega"], 0))
    rast = F.cubos(R.C, uvs[len(m.C):], (0, 0, 0))
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": f"geometry.fendas.vfx_pr_voa_{n}",
           "texture_width": lado, "texture_height": lado, "visible_bounds_width": 6, "visible_bounds_height": 6, "visible_bounds_offset": [0, 0, 0]},
           "bones": [{"name": "raiz", "pivot": [0, 0, 0]}, {"name": "mira", "parent": "raiz", "pivot": [0, 0, 0]},
                     {"name": "gira", "parent": "mira", "pivot": [0, 0, 0], "cubes": cub},
                     {"name": "rastro", "parent": "mira", "pivot": [0, 0, 0], "cubes": rast}]}]}
    grava(RP / f"models/entity/fendas_vfx_pr_voa_{n}.geo.json", geo)
    grava_tex({"grava": grava}, TEX, f"pr_voa_{n}", cor, mer, glow)
    base = f"controller.render.fendas_vfx_pr_voa_{n}"
    rcs = {base: {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]},
           base + "_luz": {"geometry": "Geometry.default", "materials": [{"*": "Material.luz"}], "textures": ["Texture.luz"]}}
    clipe = {"loop": True, "animation_length": 10, "bones": {
        "mira": {"rotation": ["query.property('fendas:inclina')", 0, 0]},
        "gira": {"rotation": ["query.life_time * 760.0", 0, "math.sin(query.life_time * 400.0) * 14.0"]},
        "rastro": {"scale": ["1.0", "1.0", "math.min(1.0, query.life_time * 7.0)"], "position": [0, "math.sin(query.life_time * 900.0) * 0.25", 0]}}}
    cliente = {"materials": {"default": "entity_alphatest", "luz": "entity_emissive_alpha"},
               "textures": {"default": f"textures/entity/vfx/pr_voa_{n}", "luz": f"textures/entity/vfx/pr_voa_{n}_glow"},
               "render_controllers": list(rcs)}
    return rcs, clipe, cliente


def grava_tex(G, T, nome, cor, mer, glow):
    F.grava_tex(G, T, nome, cor, mer, glow)
