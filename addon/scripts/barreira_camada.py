#!/usr/bin/python3
"""Barreiras (Véu de Aprendiz, Bolha, Barreira Arcana e Juramento da Luz) como camada no PRÓPRIO jogador (chamado por gen_aura.py). Uma entidade teleportada pelo
servidor ficava 1 a 2 blocos atrás de quem andava. O desenho é o mesmo de art/vfx (gen_vfx já gravou os quadros); o
script só diz qual mostrar por `fendas:barreira` (core/camadas.ts): 0 nada, 1 a 3 fitas do Véu, 4 bolha, 5 a 7 as
placas da Barreira Arcana (conforme racham) e 8 a 10 os arcos do Juramento.

1ª pessoa: a camada do corpo não aparece. Com um catalisador na mão, o attachable dele desenha nos cantos de baixo da
tela as fitas (ou o aro da bolha), pelo mesmo caminho do HUD da conjuração (conj_aura.py): o meio fica livre."""
import json

import conj_aura as CJ

ESC = 16 / 15                    # o jogador é desenhado em 0,9375; a entidade do efeito era em 1,0
P = "query.property('fendas:barreira')"
MAE = "c.owning_entity -> q.property('fendas:barreira')"
NV, NB = 8, 12                   # quadros do pano do véu e do aro da bolha
TAM = (208, 44)                  # atlas do véu: pano + fita
FITA_UV = ((200, 0), (8, 44))
# nome, efeito em art/vfx, primeiro número da propriedade, forma (largura/altura) do desenho
PLACAS = (("arcana", "mg_barr", 5, 32 / 48), ("jura", "mg_jura", 8, 40 / 64))
NP = 8                           # quadros de cada fase das placas
QUADROS_P = f"math.mod(math.floor(q.life_time * 8), {NP})"
QUADROS_V = f"math.mod(math.floor(q.life_time * 6), {NV})"
QUADROS_B = f"math.mod(math.floor(q.life_time * 10), {NB})"


def _ossos(E, pre):
    """os ossos do efeito com nome próprio, pendurados no `root` do jogador"""
    out = []
    for b in E["bones"]:
        b = dict(b, name=pre + b["name"])
        b["parent"] = pre + b["parent"] if b.get("parent") else "root"
        out.append(b)
    return out


def _anim(E, pre, relogio=None):
    out = {}
    for n, canais in E["anim"].items():
        canais = dict(canais)
        if n == "raiz":
            s = canais["scale"]
            s = s if isinstance(s, list) else [s] * 3
            if relogio:          # nasce crescendo a cada vez que acende, não uma vez na vida do jogador
                s = [str(x).replace("query.life_time", relogio) for x in s]
            canais["scale"] = [f"{ESC:.4f} * ({x})" for x in s]
        out[pre + n] = canais
    return out


def corpo(V, D, rcs, grava_geo, esqueleto):
    """camada de 3ª pessoa: devolve (entradas de render_controllers, animações, {nome: (animação, condição)})"""
    lista, anims, liga = [], {}, {}
    D["materials"]["fendas_veu"] = "entity_alphablend"      # meia transparência de verdade, como era
    ve = "!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && !query.is_invisible && query.is_alive"
    veus = [V.EFEITOS[f"mg_veu_{n}"] for n in (1, 2, 3)]
    bolha = V.EFEITOS["mg_bolha"]
    assert len(veus[0]["quadros"]) == NV and len(bolha["quadros"]) == NB, "quadros mudaram"

    def texturas(nome, efeito, n):
        for k in range(n):
            D["textures"][f"fendas_luz_{nome}_{k}"] = f"textures/entity/vfx/{efeito}_{k}"
        return [f"Texture.fendas_luz_{nome}_{k}" for k in range(n)]

    def geo(nome, tam, ossos):
        D["geometry"][f"fendas_luz_{nome}"] = grava_geo(nome, tam[0], tam[1], esqueleto("root") + ossos)
        return f"Geometry.fendas_luz_{nome}"

    rc = "controller.render.fendas_luz_veu"
    rcs[rc] = {"arrays": {"geometries": {"Array.g": [geo(f"veu_{n}", TAM, _ossos(E, "bv_")) for n, E in zip((1, 2, 3), veus)]},
                          "textures": {"Array.t": texturas("veu", "mg_veu_1", NV)}},          # o pano é igual nos três
               "geometry": f"Array.g[math.clamp({P} - 1, 0, 2)]", "materials": [{"*": "Material.fendas_veu"}],
               "textures": [f"Array.t[math.mod(math.floor(query.life_time * {veus[0]['laco']}), {NV})]"], "ignore_lighting": True}
    lista.append({rc: f"{ve} && {P} >= 1 && {P} <= 3"})

    rc = "controller.render.fendas_luz_bolha"
    rcs[rc] = {"arrays": {"textures": {"Array.t": texturas("bolha", "mg_bolha", NB)}},
               "geometry": geo("bolha", bolha["tam"], _ossos(bolha, "bb_")), "materials": [{"*": "Material.fendas_luz"}],
               "textures": [f"Array.t[math.mod(math.floor(query.life_time * {bolha['laco']}), {NB})]"]}
    lista.append({rc: f"{ve} && {P} == 4"})

    for nome, efeito, base, _ in PLACAS:
        fases = [V.EFEITOS[f"{efeito}_{n}"] for n in (1, 2, 3)]
        assert all(len(E["quadros"]) == NP for E in fases), "quadros mudaram"
        texs = []
        for n in (1, 2, 3):
            texs += texturas(f"{nome}{n}", f"{efeito}_{n}", NP)
        rc = f"controller.render.fendas_luz_{nome}"
        rcs[rc] = {"arrays": {"textures": {"Array.t": texs}}, "geometry": geo(nome, fases[0]["tam"], _ossos(fases[0], f"b{nome}_")),
                   "materials": [{"*": "Material.fendas_luz"}],
                   "textures": [f"Array.t[math.clamp({P} - {base}, 0, 2) * {NP} + math.mod(math.floor(query.life_time * {fases[0]['laco']}), {NP})]"]}
        lista.append({rc: f"{ve} && {P} >= {base} && {P} <= {base + 2}"})
        anims[f"animation.fendas.camada_{nome}"] = {"loop": True, "bones": _anim(fases[0], f"b{nome}_", "variable.fendas_br")}
        liga[nome] = (f"animation.fendas.camada_{nome}", f"!variable.is_first_person && {P} >= {base} && {P} <= {base + 2}")

    anims["animation.fendas.camada_veu"] = {"loop": True, "bones": _anim(veus[0], "bv_", "variable.fendas_br")}
    anims["animation.fendas.camada_bolha"] = {"loop": True, "bones": _anim(bolha, "bb_")}
    liga["veu"] = ("animation.fendas.camada_veu", f"!variable.is_first_person && {P} >= 1 && {P} <= 3")
    liga["bolha"] = ("animation.fendas.camada_bolha", f"!variable.is_first_person && {P} == 4")
    D["scripts"]["pre_animation"] = [x for x in D["scripts"]["pre_animation"] if "variable.fendas_br" not in x] + [
        f"variable.fendas_br = {P} > 0 ? (variable.fendas_br ?? 0.0) + query.delta_time : 0.0;"]
    return lista, anims, liga


def _hud(G, A, esquerda):
    """placas nos cantos de baixo da tela, presas à mão que segura o catalisador"""
    T = CJ.Tela(G, A, esquerda)
    suf = "_l" if esquerda else ""
    if esquerda:
        base = [{"name": "leftArm", "pivot": [5, 22, 0]}, {"name": "leftItem", "parent": "leftArm", "pivot": [6, 15, 1]},
                {"name": "mao_l", "parent": "leftItem", "pivot": [-G.PUNHO[0], *G.PUNHO[1:]]}]
    else:
        base = [{"name": "rightArm", "pivot": [-5, 22, 0]}, {"name": "rightItem", "parent": "rightArm", "pivot": [-6, 15, 1]},
                {"name": "mao", "parent": "rightItem", "pivot": list(G.PUNHO)}]
    r = CJ.r3
    hud = "br_hud" + suf
    ossos = base + [{"name": hud, "parent": "mao" + suf, "pivot": [r(v) for v in T.P], "rotation": [r(v) for v in T.rot]}]
    anims = {}

    def placa(nome, sx, sy, h, uv, tam, forma=None):
        alt = h * T.uy / T.e
        lar = alt * (forma or tam[0] / tam[1])
        c = T.ponto(sx, sy)
        ossos.append({"name": nome + suf, "parent": hud, "pivot": [r(c[0]), r(c[1] + alt), r(c[2])], "cubes": [
            {"origin": [r(c[0] - lar / 2), r(c[1]), r(c[2])], "size": [r(lar), r(alt), 0],
             "uv": {"north": {"uv": list(uv), "uv_size": list(tam)}}}]})

    # uma fita por golpe que o véu ainda segura, penduradas perto dos cantos
    for i, sx in enumerate((-.86, .86, -.7)):
        placa(f"br_f{i}", sx, -1.04, .42, *FITA_UV)
        anims[f"br_f{i}{suf}"] = {"rotation": [0, 0, f"math.sin(q.life_time * 140 + {i * 110}) * 6"]}
    # a bolha: dois aros grandes com o centro nos cantos, só um quarto de cada um entra na tela. A textura é 64x64,
    # mas o UV é proporcional ao tamanho declarado (208x44): a imagem inteira numa placa quadrada
    for i, sx in enumerate((-1.0, 1.0)):
        placa(f"br_b{i}", sx, -1.45, .9, (0, 0), TAM, 1.0)
    # placas e arcos: um em cada canto de baixo, abaixo da mira
    for nome, _, _, forma in PLACAS:
        for i, sx in enumerate((-.9, .9)):
            placa(f"br_{nome}{i}", sx, -1.08, .5, (0, 0), TAM, forma)
            anims[f"br_{nome}{i}{suf}"] = {"position": [0, f"math.sin(q.life_time * 150 + {i * 180}) * 0.15", 0]}
    liga = "context.is_first_person == 1.0 && " + (
        "c.item_slot == 'main_hand'" if not esquerda else
        "c.item_slot == 'off_hand' && !(c.owning_entity -> q.is_item_name_any('slot.weapon.mainhand', 0, {itens}))")
    anims[hud] = liga
    return ossos, anims


def primeira_pessoa(G, RP):
    """prende o desenho de 1ª pessoa a cada cajado e selo (depois de gen_armas)"""
    focos = {n: A for n, A in G.ARMAS.items() if A.get("foco")}
    itens = ", ".join(f"'{A['item']}'" for A in focos.values())
    rv, rb = "controller.render.fendas_br_veu", "controller.render.fendas_br_bolha"
    for nome, A in focos.items():
        ossos, anims = [], {}
        for esq in (False, True):
            o, a = _hud(G, A, esq)
            hud = "br_hud" + ("_l" if esq else "")
            cond = a.pop(hud).replace("{itens}", itens)
            anims[hud] = {"scale": [f"({cond}) ? 1.0 : 0.0"] * 3}
            ossos += o
            anims.update(a)
        idg = f"geometry.fendas_arma_{nome}_br"
        G.grava(RP / f"models/entity/fendas_arma_{nome}_br.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [{
            "description": {"identifier": idg, "texture_width": TAM[0], "texture_height": TAM[1], "visible_bounds_width": 8,
                            "visible_bounds_height": 8, "visible_bounds_offset": [0, 1.5, 0]}, "bones": ossos}]})
        an = f"animation.fendas_br.{nome}"
        G.grava(RP / f"animations/fendas_br_{nome}.animation.json", {"format_version": "1.8.0", "animations": {an: {"loop": True, "bones": anims}}})
        ap = RP / f"attachables/{nome}.json"
        a = json.loads(ap.read_text())
        d = a["minecraft:attachable"]["description"]
        d["materials"].update(br_veu="entity_alphablend", br_luz="entity_emissive_alpha")
        d["geometry"]["br"] = idg
        for k in range(NV):
            d["textures"][f"br_v{k}"] = f"textures/entity/vfx/mg_veu_1_{k}"
        for k in range(NB):
            d["textures"][f"br_b{k}"] = f"textures/entity/vfx/mg_bolha_{k}"
        d["animations"]["br_anda"] = an
        for p, efeito, _, _ in PLACAS:
            for f in range(3):
                for k in range(NP):
                    d["textures"][f"br_{p}{f * NP + k}"] = f"textures/entity/vfx/{efeito}_{f + 1}_{k}"
        sc = d["scripts"]
        sc["pre_animation"] = [x for x in sc.get("pre_animation", []) if "v.fendas_br" not in x] + [f"v.fendas_br = {MAE};"]
        sc["animate"] = [x for x in sc["animate"] if x != "br_anda"] + ["br_anda"]
        d["render_controllers"] = [r for r in d["render_controllers"] if not (isinstance(r, dict) and any(x.startswith("controller.render.fendas_br_") for x in r))] + [
            {rv: "context.is_first_person == 1.0 && v.fendas_br >= 1 && v.fendas_br <= 3"},
            {rb: "context.is_first_person == 1.0 && v.fendas_br == 4"}] + [
            {f"controller.render.fendas_br_{p}": f"context.is_first_person == 1.0 && v.fendas_br >= {base} && v.fendas_br <= {base + 2}"}
            for p, _, base, _ in PLACAS]
        G.grava(ap, a)
    G.grava(RP / "render_controllers/fendas_br.rc.json", {"format_version": "1.10.0", "render_controllers": {
        rv: {"arrays": {"textures": {"Array.v": [f"Texture.br_v{k}" for k in range(NV)]}}, "geometry": "Geometry.br",
             "materials": [{"*": "Material.br_veu"}], "textures": [f"Array.v[{QUADROS_V}]"], "ignore_lighting": True,
             "part_visibility": [{"*": False}] + [{f"br_f{i}*": f"v.fendas_br > {i}"} for i in range(3)]},
        rb: {"arrays": {"textures": {"Array.b": [f"Texture.br_b{k}" for k in range(NB)]}}, "geometry": "Geometry.br",
             "materials": [{"*": "Material.br_luz"}], "textures": [f"Array.b[{QUADROS_B}]"],
             "part_visibility": [{"*": False}, {"br_b*": True}]},
        **{f"controller.render.fendas_br_{p}": {
            "arrays": {"textures": {"Array.p": [f"Texture.br_{p}{k}" for k in range(3 * NP)]}}, "geometry": "Geometry.br",
            "materials": [{"*": "Material.br_luz"}], "textures": [f"Array.p[math.clamp(v.fendas_br - {base}, 0, 2) * {NP} + {QUADROS_P}]"],
            "part_visibility": [{"*": False}, {f"br_{p}*": True}]} for p, _, base, _ in PLACAS}}})
    return len(focos)
