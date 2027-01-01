"""Gestos em 1ª pessoa das técnicas de tiro, equipe polvora (ver tiro_fp.py): GESTOS[arma] = f(G, t) -> ossos.
Deslocamentos pensados na TELA (x direita, y cima, z frente, em px da conta de gen_armas.na_mao) no osso `mao`; `arma` gira a
peça na mão (x negativo levanta o cano). Os tempos são os de POLVORA (classes/tiro_polvora.ts), em segundos.
A baioneta do mosquete nasce aqui: cubos num osso próprio da geometria, visíveis (nas duas câmeras) só durante a técnica."""
import json
import math


def _curva(t, pontos):
    """valor por partes, suave: [(tempo, v)] -> Molang"""
    expr = f"{pontos[-1][1]}"
    for (t0, v0), (t1, v1) in reversed(list(zip(pontos, pontos[1:]))):
        k = f"math.clamp(({t} - {t0}) / {round(t1 - t0, 3)}, 0.0, 1.0)"
        if v0 == v1:
            seg = f"{v0}"
        else:
            seg = f"({v0} + {round(v1 - v0, 3)} * (3.0 * math.pow({k}, 2.0) - 2.0 * math.pow({k}, 3.0)))"
        expr = f"({t} < {t1} ? {seg} : {expr})"
    return expr


def _gesto(G, t, quadros, extra=None):
    """quadros: [(tempo, (x, y, z), giro (x, y, z))] -> ossos `mao` e `arma`"""
    eixo = lambda i, col: _curva(t, [(q[0], q[col][i]) for q in quadros])
    partes = []
    for i in range(3):
        if any(q[1][i] for q in quadros):
            d = [0.0, 0.0, 0.0]
            d[i] = 1.0
            partes.append((eixo(i, 1), tuple(d), None))
    ossos = {"mao": {"position": G["na_mao"](partes)},
             "arma": {"rotation": [eixo(i, 2) if any(q[2][i] for q in quadros) else 0 for i in range(3)]}}
    ossos.update(extra or {})
    return ossos


Z = (0, 0, 0)


def mosquete(G, t):
    lamina(G)
    boca(G, "mosquete")
    return _mira(G, t, "mosquete", [1.17, 1.32], [
        (0.00, Z, Z),
        (0.14, (1.2, 2.8, -2.4), (-4, 0, -10)),        # recolhe para o quadril, a lâmina à vista
        (0.34, (2.2, 2.6, -4.6), (-2, 0, -12)),
        (0.56, (4.0, 1.6, -7.0), (0, 0, -12)),         # o recuo: a arma volta antes de ir
        (0.63, (1.6, 3.4, -1.0), (4, 0, -4)),
        (0.70, (-3.4, 9.0, 9.0), (10, 0, 12)),         # estocada rápida, a lâmina passa rente à mira
        (0.84, (-3.4, 8.6, 8.6), (10, 0, 12)),
        (1.00, (-.6, 3.0, .4), (0, 0, 0)),             # puxa
        (1.17, (-1.4, 4.0, 1.4), (0, 0, 0)),           # mira: o cano vai à cruz (calculado)
        (1.32, (-1.4, 4.0, 1.4), (0, 0, 0)),
        (1.42, (-.6, 4.8, -3.2), (-20, 0, -6)),        # coice, só depois do clarão
        (1.54, (.2, 3.8, -2.0), (-12, 0, -4)),
        (1.70, Z, Z),
    ])


def bacamarte(G, t):
    boca(G, "bacamarte")
    return _mira(G, t, "bacamarte", [.35, .46, .54], [
        (0.00, Z, Z),
        (0.14, (.0, 2.8, -1.0), (-22, 0, -6)),         # ergue
        (0.24, (-.6, 2.4, .2), (-6, 0, -4)),
        (0.35, (1.0, 33.0, 12.0), (22, 0, 10)),        # o cano vira para o chão (calculado)
        (0.46, (1.0, 33.0, 12.0), (22, 0, 10)),
        (0.54, (1.0, 33.0, 12.0), (22, 0, 10)),        # o coice começa depois do clarão
        (0.64, (-1.6, 4.2, -2.6), (-12, 0, -10)),      # coice que atira o corpo para cima
        (0.72, (-.2, 2.6, -1.2), (-18, 0, -16)),
        (1.05, (.0, 2.2, -.4), (4, 0, -8)),            # queda
        (1.18, (-.4, 1.6, -.2), (8, 0, -2)),           # pouso
        (1.40, Z, Z),
    ], alvo=(0, -.97, .25))


def pistola(G, t):
    boca(G, "pistola")
    return _mira(G, t, "pistola", [.16, .33], [
        (0.00, Z, Z),
        (0.08, (1.0, -1.6, -1.6), (-30, 0, -14)),      # recolhe com o cano ao alto
        (0.16, (-2.0, .9, 2.2), (0, 0, 0)),            # estalo: o braço estica rumo à mira
        (0.33, (-2.0, .9, 2.4), (0, 0, 0)),
        (0.39, (-1.2, 1.6, -1.8), (-24, 0, 2)),        # o cano salta
        (0.48, (-.8, 1.0, -.8), (-14, 0, 0)),
        (0.60, Z, Z),
    ])


def revolver_engrenagens(G, t):
    boca(G, "revolver_engrenagens")
    q = [
        (0.00, Z, Z),
        (0.16, (-.4, -1.2, -.8), (14, 0, -10)),
        (0.34, (1.6, .7, -.4), (0, 3, 11)),            # a mira passeia: o revólver deita um pouco
        (0.66, (2.4, .7, -.4), (0, -4, 11)),
        (0.98, (1.5, .7, -.4), (0, 3, 11)),
        (1.20, (1.4, .5, -.4), (0, 0, 8)),
    ]
    for i in range(6):
        a = round(1.30 + i * 0.20, 2)
        q += [(a, (.9, .3, -.2), (0, 0, 0)), (round(a + 0.11, 2), (.9, .3, -.2), (0, 0, 0)), (round(a + 0.16, 2), (-.8 + (.4 if i % 2 else -.4), .5, -1.2), (-13, 0, 3 if i % 2 else 13))]
    q += [(2.40, (.4, -.4, .0), (-24, 0, -10)), (2.58, (.4, -.3, .0), (-26, 0, -10)), (2.80, Z, Z)]
    return _mira(G, t, "revolver_engrenagens", [round(1.30 + i * .2 + d, 2) for i in range(6) for d in (0, .11)], q, vira=.22)


# ------------------------------------------------------------------ o cano aponta para a cruz
S_PX = 1.0147 / 3.0


def _ossos(G, arma):
    g = json.loads((G["RP"] / f"models/entity/fendas_arma_{arma}.geo.json").read_text())["minecraft:geometry"][0]
    return {b["name"]: b for b in g["bones"]}


def _da_arma(ossos, nome):
    while nome:
        if nome == "arma":
            return True
        nome = ossos[nome].get("parent")
    return False


def _boca(ossos):
    """(osso, ponto) da boca do cano: a face mais alta (ao longo do cano) entre os cubos da arma"""
    cubos = [(c["origin"][1] + c["size"][1], n, c) for n, b in ossos.items() if n != "baioneta" and _da_arma(ossos, n) for c in b.get("cubes", [])]
    topo, nome, c = max(cubos, key=lambda q: q[0])
    return nome, (c["origin"][0] + c["size"][0] / 2, topo, c["origin"][2] + c["size"][2] / 2)


def _cena(G, arma, desloca, giro):
    """(boca, direção do cano) na câmera em 1ª pessoa, já com o desvio do cliente (o que se segura aparece .21 abaixo)"""
    import numpy as np
    import fp_cena as F
    from render_geo import rot_matrix as rm
    d = json.loads((G["RP"] / f"attachables/{arma}.json").read_text())["minecraft:attachable"]["description"]
    nome = d["animations"]["primeira"]
    for f in (G["RP"] / "animations").glob("*.json"):
        a = json.loads(f.read_text()).get("animations", {}).get(nome)
        if a:
            break
    mao = a["bones"]["mao"]
    ossos = _ossos(G, arma)
    pac = type("P", (), {"anims": {}})()
    pos = np.array([float(x) for x in mao["position"]]) + rm(-95, -45, -115).T @ np.array(desloca, float)
    e = mao.get("scale", 1)
    e = [float(x) for x in e] if isinstance(e, list) else [float(e)] * 3
    M = F.corpo(pac, None, 0, 0, {}) @ F.monta(pos, [float(x) for x in mao["rotation"]], e, ossos["mao"]["pivot"])
    M = M @ F.monta((0, 0, 0), np.array(ossos["arma"].get("rotation", (0, 0, 0))) + giro, piv=ossos["arma"]["pivot"])
    _, boca = _boca(ossos)
    v = lambda w: np.array((w[0], w[1] - F.DESVIO / F.FOCO * w[2], w[2]))
    a0 = v(M[:3, :3] @ boca + M[:3, 3] - F.CAM)
    a1 = v(M[:3, :3] @ (np.array(boca) + (0, 6, 0)) + M[:3, 3] - F.CAM)
    u = (a1 - a0) / np.linalg.norm(a1 - a0)
    return a0, u


def _erro(G, arma, desloca, giro, alvo=None):
    """graus entre o cano e a direção da boca até a cruz, a 8 blocos"""
    import numpy as np
    boca, u = _cena(G, arma, desloca, giro)
    d = np.array((0, 0, 128.0)) - boca if alvo is None else np.array(alvo, float)
    return math.degrees(math.acos(max(-1.0, min(1.0, float(u @ d / np.linalg.norm(d))))))


def resolve(G, arma, desloca, alvo=None):
    """o giro (x, 0, z) do osso `arma` que aponta o cano para a cruz"""
    import numpy as np
    melhor, passo = np.zeros(3), 16.0
    while passo > .2:
        viz = [melhor + np.array((i * passo, j * passo, k * passo)) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)]
        novo = min(viz, key=lambda g: _erro(G, arma, desloca, g, alvo) + .002 * float(np.abs(g).sum()))
        if np.allclose(novo, melhor):
            passo /= 2
        melhor = novo
    print(f"tiro_fp_polvora: {arma} cano a {_erro(G, arma, desloca, melhor, alvo):.1f} graus da cruz com giro {melhor.round(1)}")
    return tuple(round(float(x), 1) for x in melhor)


def _mira(G, t, arma, tempos, quadros, vira=0.0, alvo=None):
    """nos `tempos` do disparo troca o giro do quadro pelo calculado; `vira`: parte do desvio do alvo que o cano acompanha"""
    feitos = {}
    for i, (tq, p, g) in enumerate(quadros):
        if tq in tempos:
            if p not in feitos:
                feitos[p] = resolve(G, arma, p, alvo)
            quadros[i] = (tq, p, feitos[p])
    ossos = _gesto(G, t, quadros)
    if vira:
        # para que lado o giro y leva o cano: medido, não adivinhado
        p, g = next(iter(feitos.items()))
        sinal = 1 if _cena(G, arma, p, (g[0], g[1] + 8, g[2]))[1][0] > _cena(G, arma, p, g)[1][0] else -1
        r = ossos["arma"]["rotation"]
        r[1] = f"({r[1]}) + {sinal * vira} * v.tp_rel * ({t} >= 1.25 && {t} < 2.42)"
    return ossos


# ------------------------------------------------------------------ clarão, faíscas e engrenagem presos ao cano
#: por arma: as camadas presas ao cano, com as folhas do gen_vfx (scripts/vfx_tiro_polvora.py).
#: ("tiro", efeito, sinal depois do começo (None = todos), segundos, largura, comprimento): clarão do disparo
#: ("antes", efeito, de, até (s desde o começo do gesto), largura, comprimento, forma): o que se junta na arma
#: formas: "disco" (atravessado no cano, de frente), "lamina" (ao longo da baioneta)
BOCAS = {
    "mosquete": (("antes", "brasa", .08, 1.68, 6.5, 14, "lamina"), ("antes", "po", .1, .55, 5.0, 5.0, "disco"), ("tiro", "estocada", 1, .3, 7, 22), ("tiro", "estouro", 2, .45, 11, 17)),
    "bacamarte": (("antes", "po", .03, .36, 7.5, 7.5, "disco"), ("tiro", "estouro", 1, .45, 13, 17)),
    "pistola": (("antes", "lema", .02, .2, 4.5, 4.5, "disco"), ("tiro", "final", 1, .35, 6, 15)),
    "revolver_engrenagens": (("antes", "tambor", .06, 2.55, 4.0, 4.0, "disco"), ("tiro", "boca", None, .17, 5, 8)),
}
TAMBOR_RECUA = 4.0     # px do modelo atrás da boca: em 1ª pessoa o aro não chega perto da mira
FP_TAM = .95           # em 1ª pessoa o cano é visto quase de ponta: as lâminas encurtam na tela
QUADROS = {"brasa": 13, "po": 10, "lema": 7, "tambor": 8, "estocada": 9, "estouro": 9, "final": 9, "boca": 9}
TAMANHO = {"brasa": (16, 48), "po": (24, 24), "lema": (24, 24), "tambor": (32, 32), "estocada": (24, 64), "estouro": (40, 56), "final": (24, 48), "boca": (24, 40)}


def _placas(ef, forma, ponto, larg, comp):
    x, y, z = (round(v, 4) for v in ponto)
    W, H = TAMANHO[ef]
    cheio = {"uv": [0, 0], "uv_size": [W, H]}
    if forma == "disco":                         # de face para quem atira, atravessado no cano
        return [{"origin": [x - larg / 2, y, z - larg / 2], "size": [larg, 0, larg], "uv": {"up": cheio}}]
    return [{"origin": [x - larg / 2, y, z], "size": [larg, comp, 0], "uv": {"north": cheio}},
            {"origin": [x, y, z - larg / 2], "size": [0, comp, larg], "uv": {"east": cheio}}]


def boca(G, arma):
    """põe no attachable os efeitos presos ao cano: geometria com o mesmo esqueleto da arma (os gestos os levam junto), nas
    duas câmeras. O preparo segue o relógio do gesto (v.tt_t); o disparo, o sinal (fendas:act_n muda sem fendas:act mudar)"""
    import vapor_jogo
    RP, grava = G["RP"], G["grava"]
    ossos = _ossos(G, arma)
    pai, ponto = _boca(ossos)
    i = vapor_jogo.atos()[f"tt_{arma}"]
    extras, rcs, giros = {"materials": {"tp_fx": "entity_emissive_alpha"}, "textures": {}, "geometry": {}}, {}, {}
    for camada in BOCAS[arma]:
        tipo, ef = camada[:2]
        N = QUADROS[ef]
        no, onde, forma = pai, ponto, "feixe"
        if tipo == "tiro":
            sinal, dura, larg, comp = camada[2:]
            cond = f"v.tp_f < {dura}" + (f" && v.tp_n == {sinal}.0" if sinal else "")
            quadro = f"math.min({N - 1}, math.floor(v.tp_f * {round((N - 1) / dura, 2)}))"
        else:
            de, ate, larg, comp, forma = camada[2:]
            onde = (ponto[0], ponto[1] + .6, ponto[2])
            cond = f"v.tt_a == {i} && v.tt_t >= {de} && v.tt_t < {ate}"
            quadro = f"math.min({N - 1}, math.floor((v.tt_t - {de}) * {round((N - 1) / (ate - de), 2)}))"
            if ef == "tambor":           # uma câmara por marca feita (o script conta); cada bala apaga uma
                quadro = "math.max(0, math.min(6, v.tp_m) - v.tp_n)"
                onde = (ponto[0], ponto[1] - TAMBOR_RECUA, ponto[2])
                giros[f"tp_{ef}"] = {"rotation": [0, "v.tp_n * 60.0 + math.min(v.tt_t, 1.25) * 170.0", 0]}
            if forma == "lamina":        # do pescoço à ponta, no plano da baioneta (ver lamina())
                no = "arma"
                px, py, pz = ossos["arma"]["pivot"]
                s = 1.0147 / 3.0
                onde = (px, py + 66 * s - comp * 4 / 48, pz + 4.4 * s)
        cadeia, n = [], no
        while n:
            cadeia.append({k: v for k, v in ossos[n].items() if k != "cubes"})
            n = ossos[n].get("parent")
        cadeia.reverse()
        for vista, f in (("3", 1.0), ("1", FP_TAM)):
            ident = f"geometry.fendas_tp_{arma}_{ef}_{vista}"
            cubos = _placas(ef, forma, onde, larg * f, comp * f)
            if vista == "1" and forma != "disco":   # mais duas lâminas cruzadas: uma estrela na boca, não um risco
                pivo = [round(v, 4) for v in onde]
                cubos = cubos + [{**c, "pivot": pivo, "rotation": [0, 45, 0]} for c in cubos]
            placas = {"name": f"tp_{ef}", "parent": no, "pivot": [round(v, 4) for v in onde], "cubes": cubos}
            grava(RP / f"models/entity/fendas_tp_{arma}_{ef}_{vista}.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [{"description": {
                "identifier": ident, "texture_width": TAMANHO[ef][0], "texture_height": TAMANHO[ef][1], "visible_bounds_width": 8, "visible_bounds_height": 8,
                "visible_bounds_offset": [0, 1.5, 0]}, "bones": cadeia + [placas]}]})
            extras["geometry"][f"tp_{ef}_{vista}"] = ident
        for k in range(N):
            extras["textures"][f"tp_{ef}{k}"] = f"textures/entity/vfx/tp_{ef}_{k}"
        rcs[f"controller.render.fendas_tp_{arma}_{ef}"] = ({
            "arrays": {"textures": {"Array.q": [f"Texture.tp_{ef}{k}" for k in range(N)]}, "geometries": {"Array.g": [f"Geometry.tp_{ef}_3", f"Geometry.tp_{ef}_1"]}},
            "geometry": "Array.g[context.is_first_person == 1.0 ? 1 : 0]", "materials": [{"*": "Material.tp_fx"}],
            "textures": [f"Array.q[{quadro}]"], "ignore_lighting": True}, cond)
    grava(RP / f"render_controllers/fendas_tp_{arma}.rc.json", {"format_version": "1.10.0", "render_controllers": {k: v[0] for k, v in rcs.items()}})
    if giros:
        grava(RP / f"animations/fendas_tp_giro_{arma}.animation.json", {"format_version": "1.8.0", "animations": {f"animation.fendas_tec.{arma}_giro": {"loop": True, "bones": giros}}})
    dono = "c.owning_entity -> q."
    # quantas marcas dos Seis Nomes já foram feitas: vai no `fendas:jorro_longe`, parado enquanto não há jorro
    conta = [f"v.tp_m = {dono}property('fendas:jorro_longe');"] if "tambor" in [c[1] for c in BOCAS[arma]] else []

    # o attachable é gravado logo depois do gesto (tiro_fp.aplica): as camadas entram nessa gravação
    def com_boca(caminho, obj):
        if caminho.name == f"{arma}.json" and "minecraft:attachable" in obj:
            d = obj["minecraft:attachable"]["description"]
            for chave, v in extras.items():
                d.setdefault(chave, {}).update(v)
            s = d["scripts"]
            if giros:
                d["animations"]["tp_giro"] = f"animation.fendas_tec.{arma}_giro"
                s["animate"] = s["animate"] + ["tp_giro"]
            s["initialize"] += ["v.tp_a = -1.0;", "v.tp_b = -1.0;", "v.tp_n = 0.0;", "v.tp_f = 99.0;", "v.tp_rel = 0.0;"]
            pre = s["pre_animation"]
            if conta:
                s["initialize"] += ["v.tp_m = 0.0;"]
                pre += conta
            # o gesto recomeça só quando o ato muda; o mesmo ato com act_n novo é um disparo
            j = next(k for k, x in enumerate(pre) if x.startswith("v.tt_novo"))
            pre[j] = f"v.tt_novo = (v.tt_a_ant >= 0.0 && v.tt_a == {i} && v.tt_a != v.tt_a_ant) ? 1.0 : 0.0;"
            pre += [f"v.tp_novo = (v.tt_a == {i} && v.tp_a == {i} && v.tt_b != v.tp_b) ? 1.0 : 0.0;",
                    f"v.tp_n = (v.tt_a == {i} && v.tp_a == {i}) ? v.tp_n + v.tp_novo : 0.0;",
                    f"v.tp_f = v.tp_novo > 0.5 ? 0.0 : ((v.tt_a == {i}) ? v.tp_f + math.min(query.delta_time, 0.05) : 99.0);",
                    "v.tp_a = v.tt_a;", "v.tp_b = v.tt_b;",
                    f"v.tp_rel = math.clamp(math.mod({dono}property('fendas:jorro_y') - {dono}body_y_rotation - {dono}target_y_rotation + 900.0, 360.0) - 180.0, -40.0, 40.0);"]
            d["render_controllers"] += [{k: v[1]} for k, v in rcs.items()]
            G["grava"] = grava
        grava(caminho, obj)

    G["grava"] = com_boca


def lamina(G):
    """põe a baioneta no mosquete: três peças de aço e o anel de latão, num osso próprio, escondido fora da técnica"""
    RP, grava = G["RP"], G["grava"]
    geo = RP / "models/entity/fendas_arma_mosquete.geo.json"
    g = json.loads(geo.read_text())
    ossos = g["minecraft:geometry"][0]["bones"]
    arma = next(b for b in ossos if b["name"] == "arma")
    if any(b["name"] == "baioneta" for b in ossos):
        return
    s = 1.0147 / 3.0                                   # px do desenho -> px do modelo
    px, py, pz = arma["pivot"]
    # as faces do cano (aço) e de uma braçadeira (latão) já pintadas no atlas
    por = lambda dy, dz: min(arma["cubes"], key=lambda c: abs(c["size"][1] - dy * s) + abs(c["size"][2] - dz * s))
    aco, latao = por(62, 2.6), por(1.8, 5.8)

    def peca(x, dx, y, dy, z, dz, de):
        uv = {f: {"uv": v["uv"], "uv_size": [min(abs(v["uv_size"][0]), 3), v["uv_size"][1] if f not in ("up", "down") else min(v["uv_size"][1], 3)]} for f, v in de["uv"].items()}
        return {"origin": [round(px + x * s, 4), round(py + y * s, 4), round(pz + z * s, 4)], "size": [round(dx * s, 4), round(dy * s, 4), round(dz * s, 4)], "uv": uv}

    ossos.append({"name": "baioneta", "parent": "arma", "pivot": [px, round(py + 66 * s, 4), round(pz + 1.6 * s, 4)], "cubes": [
        peca(-2.2, 4.4, 62.4, 4.0, -.3, 3.8, latao),   # anel no cano
        peca(-.8, 1.6, 66, 4, 3.0, 2.4, latao),        # pescoço
        peca(-.55, 1.1, 69, 17, 2.9, 3.0, aco),        # lâmina em três passos
        peca(-.45, .9, 86, 9, 3.2, 2.1, aco),
        peca(-.35, .7, 95, 6, 3.5, 1.2, aco),
    ]})
    grava(geo, g)
    anim = RP / "animations/fendas_tec_lamina.animation.json"
    grava(anim, {"format_version": "1.8.0", "animations": {"animation.fendas_tec.mosquete_lamina": {"loop": True, "bones": {
        "baioneta": {"scale": "(v.tt_t >= 0.08 && v.tt_t < 1.68) ? 1.0 : 0.0"}}}}})
    # o attachable é gravado logo depois desta função pelo tiro_fp.aplica: a lâmina entra nessa gravação
    def com_lamina(caminho, obj):
        if caminho.name == "mosquete.json" and "minecraft:attachable" in obj:
            d = obj["minecraft:attachable"]["description"]
            d["animations"]["lamina"] = "animation.fendas_tec.mosquete_lamina"
            d["scripts"]["animate"].append("lamina")
        grava(caminho, obj)

    G["grava"] = com_lamina


GESTOS = {"mosquete": mosquete, "bacamarte": bacamarte, "pistola": pistola, "revolver_engrenagens": revolver_engrenagens}
