"""O gesto dos seis cajados ao conjurar, no attachable (em 1ª pessoa o cliente só vê ele). Segue varinhas_gesto.py.

Ossos: `mao` > gv0 > gv > gv1 > gvs0 > gvs > gvs1 > `arma`. `gv` mexe nos eixos da CÂMERA (x direita, y cima, z frente), em volta
do punho, só em 1ª pessoa; `gvs` gira a haste em volta dela mesma (1ª e 3ª pessoa). Parado, tudo vale zero: o repouso não muda.
A luz (`gvluz`) corre pela haste em 1ª e 3ª pessoa; o fio de rastro é só de 1ª. Em 3ª pessoa o braço vem de cajado_corpo.py.

Tudo sai de `fendas:conj` e `fendas:conj_t`. Estados em v.fendas_cj_e: 0 repouso, 1 juntando, 2 soltando, 3 desfeita,
4 sustentando. O avanço é medido em fração da conjuração, então a maestria não corta o desenho."""
import json

import numpy as np
from PIL import Image

import varinhas_gesto as vg

V = "v.fendas_cj_"
CANAIS = ("x", "y", "z", "a", "b", "s")   # punho, a (negativo = ponta à frente), b (positivo = direita), s = giro na haste
DUR_SOLTA, DUR_CAI = .75, .7
FORCAS = ("barreira", "rapida", "media", "forte", "suprema")
Z = (0, 0, 0, 0, 0, 0)
r4 = lambda v: round(float(v), 4)

# juntando: (fração da conjuração, pose, curva)
JUNTA = {
    # ergue um palmo e desce a haste seco: para no lugar
    "barreira": [(0, Z), (.34, (0.6, 2.6, -0.5, 7, -1.6, 0), "solta"), (.68, (-1, -6.4, 1, 1, -0.8, 0), "bate")],
    # recua e estoca: a estocada chega junto com a magia
    "rapida": [(0, Z), (.62, (0.8, -0.6, -3.2, 12, 5, 0), "solta"), (1.0, (-0.4, 0.5, 3.6, -40, -2.4, 0), "bate")],
    # contragiro, a haste roda duas voltas com a cabeça desenhando um círculo, e aponta
    "media": [(0, Z), (.16, (-0.4, -0.8, -1, 8, 6, -50), "solta"), (.74, (0, 1.6, -0.4, -6, -3.2, 720)), (1.0, (-0.2, 0.7, 2.6, -42, -2.8, 720), "bate")],
    # afunda, ergue pesado, segura no alto e começa a descida no fim
    "forte": [(0, Z), (.15, (0.4, -2.2, 0.2, -10, 5, 0)), (.56, (-1.4, 5.4, -1, -12, -4.4, 0), "solta"), (.85, (-1.6, 6.2, -1.6, -2, -4.8, 0)),
              (1.0, (-1.3, -0.4, 2.2, -34, -3.6, 0), "bate")],
    # crava, a luz sobe pela haste, e o cristal é erguido
    "suprema": [(0, Z), (.07, (0, 2.8, -0.2, 5, -2.4, 0), "solta"), (.15, (-1.4, -6.6, 1, 1, -2, 0), "bate"), (.72, (-1.4, -6.6, 1, 1, -2, 0)),
                (.8, (-1.4, -7.4, 0.8, -2, -2, 0)), (.95, (-1.6, 5.2, 0, -12, -4, 0), "solta"), (1.0, (-1.6, 5.6, 0, -13, -4, 0))],
}
# soltando: (segundos, pose, curva); o primeiro quadro é a pose em que estava e o último é a volta (repouso ou mira)
SOLTA = {
    "barreira": [(.05, (-1, -5.6, 1, 3, -0.8, 0), "solta"), (.11, (-1, -6.6, 1, 1, -0.8, 0), "bate"), (.36, (-1, -6.6, 1, 1, -0.8, 0))],
    "rapida": [(.07, (-1.1, 0.9, 5.6, -50, -3.2, 0), "solta"), (.17, (-1.1, 0.9, 5.6, -50, -3.2, 0)), (.32, (0.2, 0.4, 2.4, -30, -1.2, 0))],
    "media": [(.07, (-0.8, 1, 4.2, -52, -3.6, 0), "solta"), (.18, (-0.8, 1, 4.2, -52, -3.6, 0)), (.36, (0.4, 0.6, 1.2, -30, -1.6, 0))],
    "forte": [(.09, (-1.3, -5.2, 3.4, -58, -3.6, 0), "bate"), (.16, (-1.3, -4, 3.2, -49, -3.6, 0), "solta"), (.23, (-1.3, -4.9, 3.3, -55, -3.6, 0)),
              (.45, (-1.2, -4.6, 3.2, -52, -3.6, 0))],
    "suprema": [(.08, (-1.6, 1.4, -1.4, -4, -4, 0), "solta"), (.18, (-1.2, 2.2, 4.4, -46, -4, 0), "bate"), (.45, (-1.2, 2, 4, -43, -4, 0))],
}
MIRA = (-0.1, 0.7, 2.2, -38, -2.8, 0)                                                    # magia contínua: firme à frente
CAIDA = [(.2, (1, -6, 0, 8, 26, 0), "bate"), (.33, (1, -5, 0, 12, 17, 0), "solta"), (.46, (1, -5.8, 0, 9, 23, 0))]   # mole
RASTROS = (40, 28, 21, 16, 12, 9)                       # mais lentos que os da varinha: a haste pesa
CURVA = {None: "{u} * {u} * (3.0 - 2.0 * {u})", "bate": "{u} * {u} * {u}", "solta": "{u} * (2.0 - {u})"}


def _segmentos(L, nome, relogio, quadros, ini=0.0):
    """uma variável 0..1 (já com a curva) por trecho entre quadros"""
    out, a = [], ini
    for i, q in enumerate(quadros):
        b, curva = q[0], q[2] if len(q) > 2 else None
        u = f"{V}{nome}{i}"
        L.append(f"{u} = math.clamp(({relogio} - {a}) / {r4(b - a)}, 0.0, 1.0);")
        L.append(f"{u} = {CURVA[curva].format(u=u)};")
        out.append(u); a = b
    return out


def _soma(partida, alvos, us):
    """partida + (q1 - partida) * u1 + (q2 - q1) * u2 ... : os trechos não se cruzam, então a soma é o caminho"""
    s, ant = partida, partida
    for q, u in zip(alvos, us):
        if str(q) != str(ant): s += f" + ({q} - ({ant})) * {u}"
        ant = q
    return s


def pre(focos, q, base, topo):
    """pre_animation; `q` = punho -> cristal (eixos da câmera), `base`/`topo` = pé e cabeça da haste (px do osso `arma`)"""
    c, n, t, e, p = V + "c", V + "n", V + "t", V + "e", V + "p"
    itens = ", ".join(f"'{i}'" for i in focos)
    L = [f"{V}dir = c.item_slot == 'main_hand';",
         f"{c} = c.owning_entity -> q.property('fendas:conj');",
         f"{n} = c.owning_entity -> q.property('fendas:conj_t');",
         f"{V}mao = {V}dir > 0.5 ? 1.0 : (c.owning_entity -> q.is_item_name_any('slot.weapon.mainhand', 0, {itens}) ? 0.0 : 1.0);",
         f"{V}junta = {V}mao > 0.5 && {c} > 0 && {n} > 0 && {n} <= 200;",
         f"{V}solta = {V}mao > 0.5 && {n} > 200;",
         f"{V}cont = {V}mao > 0.5 && {c} > 0 && {n} == 0;",
         f"{V}novo = {V}junta && {e} != 1 ? 1.0 : (({V}solta && {V}ant < 0.5) ? 2.0 : (({e} == 1 && !{V}junta && !{V}solta) ? ({V}cont ? 4.0 : 3.0) : "
         f"(({e} == 2 && {t} >= {DUR_SOLTA}) ? ({V}cont ? 4.0 : 0.0) : (({e} == 3 && {t} >= {DUR_CAI}) ? 0.0 : (({e} == 4 && !{V}cont) ? 0.0 : (({e} == 0 && {V}cont) ? 4.0 : {e}))))));",
         f"{V}ant = {V}solta ? 1.0 : 0.0;",
         f"{V}muda = {V}novo != {e};"]
    # ao trocar de estado, cada canal parte de onde estava; o giro guarda só o que passa da volta inteira
    L += [f"{V}f{k} = {V}muda ? {V}{k} : {V}f{k};" for k in CANAIS[:5]]
    L += [f"{V}fs = {V}muda ? math.mod({V}s + 540.0, 360.0) - 180.0 : {V}fs;",
          f"{V}fg = {V}muda ? {V}g : {V}fg;",
          f"{t} = {V}muda ? 0.0 : {t} + query.delta_time;",
          f"{e} = {V}novo;",
          f"{V}dom = {c} > 0 ? math.floor(({c} - 1.0) / 5.0) : ({n} > 200 ? math.floor(({n} - 201.0) / 5.0) : {V}dom);",
          f"{V}forca = {c} > 0 ? math.mod({c} - 1.0, 5.0) : ({n} > 200 ? math.mod({n} - 201.0, 5.0) : {V}forca);",
          f"{p} = math.clamp({t} * 20.0 / math.max(1.0, {n}), 0.0, 1.0);"]
    por_forca = lambda exprs: f"{V}forca < 0.5 ? ({exprs[0]}) : ({V}forca < 1.5 ? ({exprs[1]}) : ({V}forca < 2.5 ? ({exprs[2]}) : ({V}forca < 3.5 ? ({exprs[3]}) : ({exprs[4]}))))"
    # juntando
    J = []
    for f, nome in enumerate(FORCAS):
        qs = JUNTA[nome]
        us = _segmentos(L, f"j{f}_", p, qs[1:], qs[0][0])
        J.append([_soma(f"{V}f{k}", [str(q[1][i]) for q in qs[1:]], us) for i, k in enumerate(CANAIS)])
    # o que se soma por cima: o círculo da média e o tremor de quem segura peso ou força
    L += [f"{V}w = math.clamp(({p} - 0.16) / 0.58, 0.0, 1.0);",
          f"{V}ci = {V}forca > 1.5 && {V}forca < 2.5 ? math.sin(180.0 * {V}w) : 0.0;",
          f"{V}tr = {V}forca < 0.5 ? ({p} > 0.68 ? 1.0 : 0.0) : ({V}forca > 3.5 ? ({p} > 0.2 && {p} < 0.8 ? 0.8 : ({p} > 0.95 ? 1.0 : 0.0)) : "
          f"({V}forca > 2.5 && {p} > 0.55 && {p} < 0.85 ? 0.8 : 0.0));"]
    treme = (f"0.2 * math.sin({t} * 2300.0)", f"0.16 * math.sin({t} * 1900.0 + 40.0)", "0.0", f"1.3 * math.sin({t} * 2700.0)", f"0.7 * math.sin({t} * 3100.0)", "0.0")
    circulo = ("0.0", "0.0", "0.0", f"13.0 * math.sin(720.0 * {V}w)", f"15.0 * (math.cos(720.0 * {V}w) - 1.0)", "0.0")
    for i, k in enumerate(CANAIS):
        extra = "" if k == "s" else f" + {treme[i]} * {V}tr"
        if circulo[i] != "0.0": extra += f" + {circulo[i]} * {V}ci"
        L.append(f"{V}j{k} = ({por_forca([J[f][i] for f in range(5)])}){extra};")
    # soltando
    S = []
    for f, nome in enumerate(FORCAS):
        qs = SOLTA[nome] + [(DUR_SOLTA, None)]
        us = _segmentos(L, f"s{f}_", t, qs)
        S.append([_soma(f"{V}f{k}", [str(q[1][i]) for q in qs[:-1]] + [(f"({V}cont ? {MIRA[i]} : " + "0.0)")], us)
                  for i, k in enumerate(CANAIS)])
    for i, k in enumerate(CANAIS):
        L.append(f"{V}k{k} = {por_forca([S[f][i] for f in range(5)])};")
    # desfeita: cai mole, balança e volta
    qs = CAIDA + [(DUR_CAI, Z)]
    us = _segmentos(L, "c", t, qs)
    for i, k in enumerate(CANAIS):
        L.append(f"{V}d{k} = {_soma(f'{V}f{k}', [str(q[1][i]) for q in qs], us)};")
    for i, k in enumerate(CANAIS):
        L.append(f"{V}m{k} = {MIRA[i]}" + (f" + {treme[i]} * 0.7;" if k != "s" else ";"))
    L += [f"{V}tin = {e} == 1 ? math.clamp({n} * 0.01, 0.04, 0.12) : 0.3;",
          f"{V}u = math.clamp({t} / {V}tin, 0.0, 1.0);",
          f"{V}mix = ({e} == 2 || {e} == 3) ? 1.0 : {V}u * {V}u * (3.0 - 2.0 * {V}u);"]
    for k in CANAIS:
        # juntando já parte de v.f (os quadros saem dele)
        L.append(f"{V}{k} = {e} == 1 ? {V}j{k} : ({e} == 2 ? {V}k{k} : ({e} == 3 ? {V}d{k} : {V}f{k} + (({e} == 4 ? {V}m{k} : 0.0) - {V}f{k}) * {V}mix));")
    # a luz: h = altura na haste (0 pé, 1 cabeça), g = tamanho
    L += [f"{V}sobe = math.clamp(({p} - 0.2) / 0.52, 0.0, 1.0);",
          f"{V}h = {e} == 1 && {V}forca > 3.5 ? {V}sobe : 1.0;",
          f"{V}pis = math.sin({t} * 2900.0);",
          f"{V}gj = {V}forca < 0.5 ? ({p} > 0.68 ? 1.3 + 0.55 * {V}pis : 0.4 * {p}) : ({V}forca > 3.5 ? ({p} > 0.17 ? 1.2 + 0.15 * {V}pis + 0.6 * math.clamp(({p} - 0.72) * 5.0, 0.0, 1.0) : 0.0) : "
          f"{p} * (0.8 + 0.2 * {V}forca));",
          f"{V}g = {e} == 1 ? {V}gj : ({e} == 2 ? (1.3 + 0.25 * {V}forca) * math.clamp(1.0 - {t} / 0.5, 0.0, 1.0) : "
          f"({e} == 3 ? {V}fg * math.clamp(1.0 - {t} / 0.2, 0.0, 1.0) : ({e} == 4 ? 0.8 + 0.2 * {V}pis : 0.0)));",
          f"{V}ly = {r4(base)} + {r4(topo - base)} * {V}h;"]
    # rastro: nós que correm atrás do cristal, ligados por um fio
    qx, qy, qz = (r4(v) for v in q)

    def no(i, pref):
        a, b = f"{V}{pref}a", f"{V}{pref}b"
        L.append(f"{V}y1 = math.cos({a}) * {qy} + math.sin({a}) * {qz};")
        L.append(f"{V}p{i}x = {V}{pref}x + math.cos({b}) * {qx} + math.sin({b}) * {V}y1;")
        L.append(f"{V}p{i}y = {V}{pref}y - math.sin({b}) * {qx} + math.cos({b}) * {V}y1;")
        L.append(f"{V}p{i}z = {V}{pref}z - math.sin({a}) * {qy} + math.cos({a}) * {qz};")
    no(0, "")
    for i, v in enumerate(RASTROS):
        L.append(f"{V}hh = math.min(1.0, query.delta_time * {v});")
        L += [f"{V}r{i}{k} = {V}r{i}{k} + ({V}{k} - {V}r{i}{k}) * {V}hh;" for k in CANAIS[:5]]
        no(i + 1, f"r{i}")
    for i in range(len(RASTROS)):
        L += [f"{V}dx = {V}p{i}x - {V}p{i + 1}x;", f"{V}dy = {V}p{i}y - {V}p{i + 1}y;",
              f"{V}len = math.sqrt({V}dx * {V}dx + {V}dy * {V}dy);",
              f"{V}g{i}x = ({V}p{i}x + {V}p{i + 1}x) * 0.5 - {qx};", f"{V}g{i}y = ({V}p{i}y + {V}p{i + 1}y) * 0.5 - {qy};",
              f"{V}g{i}z = ({V}p{i}z + {V}p{i + 1}z) * 0.5 - {qz};", f"{V}g{i}a = math.atan2({V}dy, {V}dx);",
              f"{V}g{i}l = {V}len > 0.2 && {e} > 0 && {e} < 3 ? {V}len + 0.12 : 0.0;",
              f"{V}g{i}e = {V}g{i}l > 0.0 ? {r4(.5 - .06 * i)} : 0.0;"]
    return L


def iniciais():
    nomes = ["e", "t", "ant", "dom", "forca", "n", "c", "g", "fg", "h", "ly"]
    nomes += [f"{p}{k}" for p in ("", "f") for k in CANAIS] + [f"r{i}{k}" for i in range(len(RASTROS)) for k in CANAIS[:5]]
    return [f"{V}{n} = 0.0;" for n in nomes]


ANIM = "animation.fendas_cajado.gesto"


def animacao():
    so1 = lambda x: f"context.is_first_person == 1.0 ? {x} : 0.0"
    bones = {}
    for suf, sx in (("", 1), ("_l", -1)):
        m = "" if sx > 0 else "-"
        lado = f"{V}dir" if sx > 0 else f"(1.0 - {V}dir)"
        bones["gv" + suf] = {"position": [so1(f"{m}{V}x"), so1(f"{V}y"), so1(f"{V}z")], "rotation": [so1(f"{V}a"), 0.0, so1(f"{m}{V}b")]}
        bones["gvs" + suf] = {"rotation": [0.0, f"{m}{V}s", 0.0]}
        bones["gvluz" + suf] = {"position": [0.0, f"{V}ly", 0.0], "rotation": [0.0, f"{V}t * 420.0", 0.0], "scale": [f"{V}g * {lado}"] * 3}
        for i in range(len(RASTROS)):
            g = f"{V}g{i}"
            bones[f"gvg{i}{suf}"] = {"position": [f"{m}{g}x", f"{g}y", f"{g}z"], "rotation": [0.0, 0.0, f"-{g}a" if sx > 0 else f"{g}a"],
                                     "scale": [so1(f"{g}l * {lado}"), so1(f"{g}e * {lado}"), 1.0]}
    return {ANIM: {"loop": True, "bones": bones}}


def espelho(b):
    e = json.loads(json.dumps(b))
    e.update(name=b["name"] + "_l", parent=b["parent"] + "_l", pivot=[-b["pivot"][0], *b["pivot"][1:]])
    if "rotation" in e: e["rotation"] = [e["rotation"][0], -e["rotation"][1], -e["rotation"][2]]
    return e


def poe_ossos(G, nome, A):
    """põe os ossos do gesto entre `mao` e `arma`, nos dois lados; vale para o desenho e para as placas de efeito"""
    gp = G["RP"] / f"models/entity/fendas_arma_{nome}.geo.json"
    g = json.loads(gp.read_text())
    B = g["minecraft:geometry"][0]["bones"]
    cadeia = vg.ossos(G, A, [next(b for b in B if b["name"] == "arma")])
    arma = cadeia.pop()
    P, incl = list(G["PUNHO"]), G["deita"](A)
    cadeia += [{"name": "gvs0", "parent": "gv1", "pivot": P, "rotation": [incl, 0, 0]},
               {"name": "gvs", "parent": "gvs0", "pivot": P},
               {"name": "gvs1", "parent": "gvs", "pivot": P, "rotation": [-incl, 0, 0]}]
    lados = cadeia + [espelho(b) for b in cadeia]
    pais = {"arma": "gvs1", "arma_l": "gvs1_l"}
    B = [{**b, "parent": pais[b["name"]]} if b["name"] in pais else b for b in B]
    i = next(k for k, b in enumerate(B) if b["name"] == "arma")
    g["minecraft:geometry"][0]["bones"] = B[:i] + lados + B[i:]
    G["grava"](gp, g)


def medidas(G, nome):
    """pé e cabeça da haste, em px do osso `arma` a partir do punho (antes do tombo)"""
    g = json.loads((G["RP"] / f"models/entity/fendas_arma_{nome}.geo.json").read_text())["minecraft:geometry"][0]
    ys = [y - G["PUNHO"][1] for b in g["bones"] if not b["name"].endswith("_l")
          for c in b.get("cubes", []) for y in (c["origin"][1], c["origin"][1] + c["size"][1])]
    return min(ys), max(ys)


def camada(G, nome, A, base, cabeca):
    """geometria do fio de luz e do anel que sobe pela haste"""
    K = vg.base_camera(G, A)
    P = np.array(G["PUNHO"], float)
    ponta = vg.base_camera(G, A) @ vg.rot_matrix(-G["deita"](A), 0, 0) @ np.array([0, cabeca, 0])
    n = len(vg.CORES)
    geo = json.loads((G["RP"] / f"models/entity/fendas_arma_{nome}.geo.json").read_text())["minecraft:geometry"][0]
    ossos = [{k: v for k, v in b.items() if k != "cubes"} for b in geo["bones"]]
    B = []
    face = {"uv": [0, 0], "uv_size": [4, 4]}
    miolo = {"uv": [1, 1], "uv_size": [2, 2]}
    cubo = lambda c, tam, uv: {"origin": [r4(c[k] - tam[k] / 2) for k in range(3)], "size": list(tam),
                               "uv": {f: uv for f in ("north", "south", "east", "west", "up", "down")}}
    for suf, sx in (("", 1), ("_l", -1)):
        S = np.diag([sx, 1., 1.])
        piv = [r4(v) for v in S @ P]
        B.append({"name": "gvt0" + suf, "parent": "mao" + suf, "pivot": piv, "rotation": vg._euler(S @ K.T @ S)})
        tip = S @ P + S @ ponta
        for i in range(len(RASTROS)):
            B.append({"name": f"gvg{i}{suf}", "parent": "gvt0" + suf, "pivot": [r4(v) for v in tip],
                      "cubes": [{"origin": [r4(tip[0] - .5), r4(tip[1] - .5), r4(tip[2])], "size": [1, 1, 0], "uv": {"north": miolo}}]})
        B.append({"name": "gvluz" + suf, "parent": "arma" + suf, "pivot": piv,
                  "cubes": [cubo(piv, (3.4, .8, 3.4), face), cubo(piv, (6.4, .45, .45), miolo), cubo(piv, (.45, .45, 6.4), miolo), cubo(piv, (.45, 5.0, .45), miolo)]})
    idg = f"geometry.fendas_arma_{nome}_gesto"
    G["grava"](G["RP"] / f"models/entity/fendas_arma_{nome}_gesto.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [{
        "description": {"identifier": idg, "texture_width": 4 * n, "texture_height": 4, "visible_bounds_width": 8, "visible_bounds_height": 8,
                        "visible_bounds_offset": [0, 1.5, 0]}, "bones": ossos + B}]})
    return idg


def liga_attachable(G, nome, A):
    base, topo = medidas(G, nome)
    cabeca = topo - 4.0                     # o meio da cabeça do cajado
    poe_ossos(G, nome, A)
    ap = G["RP"] / f"attachables/{nome}.json"
    a = json.loads(ap.read_text())
    d = a["minecraft:attachable"]["description"]
    focos = [B["item"] for B in G["ARMAS"].values() if B.get("foco")]
    q = vg.base_camera(G, A) @ vg.rot_matrix(-G["deita"](A), 0, 0) @ np.array([0, cabeca, 0])
    d["geometry"]["gesto"] = camada(G, nome, A, base, cabeca)
    d["textures"]["gesto"] = "textures/entity/armas/cajado_gesto"
    d["animations"]["gesto"] = ANIM
    sc = d["scripts"]
    sc["initialize"] = sc["initialize"] + iniciais()
    sc["pre_animation"] = sc["pre_animation"] + pre(focos, q, base + 3.0, cabeca)
    sc["animate"] = sc["animate"] + ["gesto"]
    d["render_controllers"] = d["render_controllers"] + [{"controller.render.fendas_cajado_gesto": f"{V}e > 0"}]
    G["grava"](ap, a)
    G["grava"](G["RP"] / "animations/fendas_cajado.animation.json", {"format_version": "1.8.0", "animations": animacao()})
    n = len(vg.CORES)
    im = np.zeros((4, 4 * n, 4), np.uint8)
    for k, h in enumerate(vg.CORES):
        c = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)])
        im[:, 4 * k:4 * k + 4] = [*c, 255]
        im[1:3, 4 * k + 1:4 * k + 3, :3] = (c + np.array([255, 255, 255]) * 2) // 3
    T = G["RP"] / "textures/entity/armas"
    Image.fromarray(im).save(T / "cajado_gesto.png")
    G["grava"](T / "cajado_gesto.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": "cajado_gesto", "metalness_emissive_roughness": [0, 255, 255]}})
    G["grava"](G["RP"] / "render_controllers/fendas_cajado.rc.json", {"format_version": "1.10.0", "render_controllers": {"controller.render.fendas_cajado_gesto": {
        "geometry": "Geometry.gesto", "materials": [{"*": "Material.fx"}], "textures": ["Texture.gesto"],
        "uv_anim": {"offset": [f"{V}dom / {n}.0", 0.0], "scale": [1.0, 1.0]}, "ignore_lighting": True}}})


def liga(G):
    """G = globals() de gen_armas: depois das placas de efeito de cada cajado, entra o gesto"""
    efeitos = G["efeitos"]

    def efx(nome, A):
        if not nome.startswith("cajado_"): return efeitos(nome, A)
        efeitos(nome, A)
        liga_attachable(G, nome, A)
        # as placas copiaram o esqueleto antigo: recebem os mesmos ossos
        for suf in ("fx", "fxc"):
            gp = G["RP"] / f"models/entity/fendas_arma_{nome}_{suf}.geo.json"
            g = json.loads(gp.read_text())
            base = json.loads((G["RP"] / f"models/entity/fendas_arma_{nome}.geo.json").read_text())["minecraft:geometry"][0]["bones"]
            esq = [{k: v for k, v in b.items() if k != "cubes"} for b in base]
            nomes = {b["name"] for b in esq}
            g["minecraft:geometry"][0]["bones"] = esq + [b for b in g["minecraft:geometry"][0]["bones"] if b["name"] not in nomes]
            G["grava"](gp, g)

    G["efeitos"] = efx
