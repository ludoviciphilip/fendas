"""O gesto da varinha ao conjurar, em 1ª pessoa (lá o cliente só vê o attachable). Ligado por varinhas.py.

Ossos: `mao` > gv0 > gv > gv1 > `arma`. gv0 e gv1 são giros fixos que se anulam e deixam `gv` mexer nos eixos da CÂMERA
(x direita, y cima, z frente), em volta do punho. Fora do `mao` fica o HUD da conjuração, que não se mexe junto.

Tudo sai de `fendas:conj` e `fendas:conj_t` (magia/conjuracao.ts), sem propriedade nova. Estados em v.fendas_vg_e:
0 repouso, 1 juntando, 2 soltando, 3 desfeita, 4 sustentando. O tempo é a soma de query.delta_time e, ao trocar de estado,
cada canal parte de onde estava: nada salta, a qualquer FPS. O avanço do gesto é medido em fração da conjuração, então a
varinha (30% mais curta) e a maestria não cortam o desenho."""
import json
import math

import numpy as np
from PIL import Image

from render_geo import rot_matrix

V = "v.fendas_vg_"
# X, Y, Z = punho (px do modelo, eixos da câmera); A = tomba (negativo = ponta para a frente); B = inclina (positivo = direita)
CANAIS = ("x", "y", "z", "a", "b")
DUR_SOLTA, DUR_CAI = .68, .7
# poses achadas pela posição na tela (punho e ponta): a ponta nunca passa por cima da mira
BASE = (-1.6, 1.35, 0, -24, 34)             # onde o gesto acontece: fora do canto, abaixo e à direita da mira
MIRA = (-1.65, 1.4, 1.0, -43, 13)            # magia contínua: firme à frente
GOLPE = (-2.0, 1.45, 2.0, -41, 1)            # fim da chicotada: a ponta no alvo
RECUO = (-1.1, 1.2, -.6, -20, 37)
CAIDA = (.6, -1.5, 0, -30, 100)              # cancelada: mole
# cor do rastro por domínio, na ordem de SINAIS (src/magia/sinais.ts)
CORES = ("ff8a2a", "8fe4ff", "fff06a", "3f8dff", "b07bff", "fff2b0", "7a3fc0", "ffd870", "b0f040", "6fe0a0", "d8c8ff", "ff6a8a",
         "ff9ae0", "e0a040", "70ffe0")
RASTROS = (80, 50, 36, 27, 21, 16, 12)      # quão depressa cada nó do rastro alcança a ponta (1/s)

s_ = lambda u: f"({u}) * ({u}) * (3.0 - 2.0 * ({u}))"          # suave nas duas pontas
r4 = lambda v: round(float(v), 4)


def _junta():
    """alvo de cada canal enquanto junta, por força: (linhas auxiliares, {força: [5 expressões]})"""
    p, t = V + "p", V + "t"
    x0, y0, z0, a0, b0 = BASE
    aux = [f"{V}p = math.clamp({t} * 20.0 / math.max(1.0, {V}n), 0.0, 1.0);",
           f"{V}f = math.mod({V}c - 1.0, 5.0);"]
    lin = lambda nome, expr: aux.append(f"{V}{nome} = {expr};")
    # barreira: recolhe para baixo e estala para cima, passando um pouco do ponto
    lin("u1", f"math.clamp({p} / 0.45, 0.0, 1.0)")
    lin("u2", f"math.clamp(({p} - 0.45) / 0.45, 0.0, 1.0) - 1.0")
    lin("k2", f"1.0 + 2.7 * {V}u2 * {V}u2 * {V}u2 + 1.7 * {V}u2 * {V}u2")
    lin("dn", f"{s_(V + 'u1')} * (1.0 - math.clamp(({p} - 0.45) * 5.0, 0.0, 1.0))")
    barreira = [f"{x0} + 0.5 * {V}dn - 0.5 * {V}k2", f"{y0} - 1.6 * {V}dn + 1.9 * {V}k2", f"{z0}",
                f"{a0} - 20.0 * {V}dn + 30.0 * {V}k2", f"{b0} - 10.0 * {V}dn + 4.0 * {V}k2"]
    # rápida: um giro curto, com contragiro antes e passando um pouco no fim
    lin("w", f"math.clamp({p} / 0.82, 0.0, 1.0)")
    lin("an", f"math.sin(180.0 * math.clamp({p} / 0.24, 0.0, 1.0))")
    lin("pa", f"math.sin(180.0 * math.clamp(({p} - 0.7) / 0.3, 0.0, 1.0))")
    lin("o1", f"360.0 * {s_(V + 'w')} - 40.0 * {V}an + 30.0 * {V}pa")
    rapida = [f"{x0} + 0.6 * {V}an + 2.1 * math.sin({V}o1) + 0.7 * math.sin(180.0 * {V}w)", f"{y0} + 1.5 * (1.0 - math.cos({V}o1))", f"{z0}",
              f"{a0} + 9.0 * (1.0 - math.cos({V}o1))", f"{b0} + 28.0 * math.sin({V}o1) + 9.0 * math.sin(180.0 * {V}w)"]
    # média: um laço (trocoide: entra pela esquerda, dá a volta no alto e sai pela direita)
    lin("q", f"-0.2 + 1.4 * {s_(V + 'w')} - 0.07 * {V}an")
    lin("o2", f"360.0 * {V}q")
    media = [f"{x0} + 1.1 * math.sin(180.0 * {V}w) + 3.4 * ({V}q - 0.5) - 1.9 * math.sin({V}o2)", f"{y0} - 0.2 + 1.7 * (1.0 - math.cos({V}o2)) * 0.9", f"{z0}",
             f"{a0} + 10.0 * (1.0 - math.cos({V}o2))", f"{b0} + 12.0 * math.sin(180.0 * {V}w) + 34.0 * ({V}q - 0.5) - 24.0 * math.sin({V}o2)"]
    # forte: um oito deitado, largo e lento
    lin("w8", f"math.clamp({p} / 0.92, 0.0, 1.0)")
    lin("o3", f"360.0 * {s_(V + 'w8')} - 28.0 * math.sin(180.0 * math.clamp({p} / 0.2, 0.0, 1.0))")
    lin("e8", f"math.clamp({p} / 0.2, 0.0, 1.0)")
    forte = [f"{x0} + 1.2 * {V}e8 + 2.9 * math.sin({V}o3)", f"{y0} + 0.7 * {V}e8 + 1.7 * math.sin(2.0 * {V}o3)", f"{z0}",
             f"{a0} + 4.0 * {V}e8 + 12.0 * math.sin(2.0 * {V}o3)", f"{b0} + 10.0 * {V}e8 + 32.0 * math.sin({V}o3)"]
    # suprema: ergue alto, três voltas cada vez mais largas e mais rápidas, treme no fim
    lin("h1", f"math.clamp({p} / 0.2, 0.0, 1.0)")
    lin("u", f"math.clamp(({p} - 0.16) / 0.74, 0.0, 1.0)")
    lin("o4", f"1080.0 * (0.55 * {V}u + 0.45 * {V}u * {V}u)")
    lin("rr", f"(0.6 + 2.2 * {V}u) * math.clamp({V}u * 8.0, 0.0, 1.0)")
    lin("tr", f"math.clamp(({p} - 0.76) / 0.2, 0.0, 1.0)")
    lin("hh", s_(V + "h1"))
    suprema = [f"{x0} + 0.9 * {V}hh + {V}rr * math.sin({V}o4) + 0.35 * {V}tr * math.sin({t} * 2900.0)",
               f"{y0} - 1.0 * math.sin(180.0 * math.clamp({p} / 0.12, 0.0, 1.0)) + 3.5 * {V}hh + 0.45 * {V}rr * (math.cos({V}o4) - 1.0) + 0.28 * {V}tr * math.sin({t} * 2300.0)",
               f"{z0}",
               f"{a0} + 34.0 * {V}hh + 6.0 * {V}rr * (math.cos({V}o4) - 1.0) + 2.5 * {V}tr * math.sin({t} * 2600.0)",
               f"{b0} + 7.0 * {V}hh + 13.0 * {V}rr * math.sin({V}o4) + 4.0 * {V}tr * math.sin({t} * 3300.0)"]
    return aux, (barreira, rapida, media, forte, suprema)


def pre(focos, q):
    """pre_animation da varinha; `focos` = itens que são catalisador (para a mão secundária), `q` = punho -> ponta (eixos da câmera)"""
    c, n, t, e = V + "c", V + "n", V + "t", V + "e"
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
    L += [f"{V}f{k} = {V}muda ? {V}{k} : {V}f{k};" for k in CANAIS]
    L += [f"{t} = {V}muda ? 0.0 : {t} + query.delta_time;",
          f"{e} = {V}novo;",
          f"{V}dom = {c} > 0 ? math.floor(({c} - 1.0) / 5.0) : ({n} > 200 ? math.floor(({n} - 201.0) / 5.0) : {V}dom);",
          f"{V}forca = {c} > 0 ? math.mod({c} - 1.0, 5.0) : ({n} > 200 ? math.mod({n} - 201.0, 5.0) : {V}forca);"]
    aux, junta = _junta()
    L += aux
    # soltar: recua um nada, chicoteia, para no impacto, recua e volta (ao repouso ou à mira da contínua)
    k = lambda nome, ini, dur: [f"{V}h = math.clamp(({t} - {ini}) / {dur}, 0.0, 1.0);", f"{V}{nome} = {s_(V + 'h')};"]
    L += k("k1", 0.0, 0.07)
    L += [f"{V}h = math.clamp(({t} - 0.07) / 0.07, 0.0, 1.0);", f"{V}k2s = {V}h * {V}h * (2.0 - {V}h);",
          f"{V}tq = math.sin(180.0 * math.clamp(({t} - 0.14) / 0.09, 0.0, 1.0));"]
    L += k("k3", 0.27, 0.13) + k("k4", 0.38, 0.3)
    L += [f"{V}m = 0.85 + 0.07 * {V}forca;",
          f"{V}g = math.clamp({t} / 0.2, 0.0, 1.0);", f"{V}g = {V}g * {V}g;",
          f"{V}bal = math.sin(math.max(0.0, {t} - 0.18) * 1000.0) * math.clamp(1.0 - ({t} - 0.18) / 0.4, 0.0, 1.0) * ({t} > 0.18);"]
    L += k("kv", 0.34, 0.34)
    recolhe = (.5, .2, -1.1, 20, -6)
    treme = (f"0.12 * math.sin({t} * 2300.0)", f"0.1 * math.sin({t} * 1900.0 + 40.0)", "0.0", f"1.1 * math.sin({t} * 2700.0)", "0.0")
    sobra = (-.2, -.15, .25, -5, 1.5)             # o tranco que passa do ponto na parada
    mole = (0, 0, 0, 3, 11)
    alvo = {}
    for i, ch in enumerate(CANAIS):
        f = V + "f" + ch
        alvo[ch] = f"{V}f < 0.5 ? ({junta[0][i]}) : ({V}f < 1.5 ? ({junta[1][i]}) : ({V}f < 2.5 ? ({junta[2][i]}) : ({V}f < 3.5 ? ({junta[3][i]}) : ({junta[4][i]}))))"
        L.append(f"{V}j{ch} = {alvo[ch]};")
        fim = f"({V}cont ? {MIRA[i]} : 0.0)"
        L.append(f"{V}s = {f} + ({recolhe[i]}) * {V}k1;")
        L.append(f"{V}s = {V}s + ({GOLPE[i]} * {V}m - {V}s) * {V}k2s + ({sobra[i]}) * {V}tq;")
        L.append(f"{V}s = {V}s + ({RECUO[i]} - {V}s) * {V}k3;")
        L.append(f"{V}s{ch} = {V}s + ({fim} - {V}s) * {V}k4;")
        L.append(f"{V}d{ch} = ({f} + ({CAIDA[i]} - {f}) * {V}g + ({mole[i]}) * {V}bal) * (1.0 - {V}kv);")
        L.append(f"{V}m{ch} = {MIRA[i]} + {treme[i]};")
    L += [f"{V}tin = {e} == 1 ? math.clamp({V}n * 0.02, 0.06, 0.22) : 0.26;",
          f"{V}h = math.clamp({t} / {V}tin, 0.0, 1.0);",
          f"{V}mix = ({e} == 2 || {e} == 3) ? 1.0 : {s_(V + 'h')};"]
    for ch in CANAIS:
        L.append(f"{V}{ch} = {V}f{ch} + (({e} == 1 ? {V}j{ch} : ({e} == 2 ? {V}s{ch} : ({e} == 3 ? {V}d{ch} : ({e} == 4 ? {V}m{ch} : 0.0)))) - {V}f{ch}) * {V}mix;")
    # rastro: nós que correm atrás da ponta, ligados por um fio. Cada trecho é uma placa deitada entre dois nós
    qx, qy, qz = (r4(v) for v in q)
    def no(i, pref):
        a, b = f"{V}{pref}a", f"{V}{pref}b"
        L.append(f"{V}y1 = math.cos({a}) * {qy} + math.sin({a}) * {qz};")
        L.append(f"{V}p{i}x = {V}{pref}x + math.cos({b}) * {qx} + math.sin({b}) * {V}y1;")
        L.append(f"{V}p{i}y = {V}{pref}y - math.sin({b}) * {qx} + math.cos({b}) * {V}y1;")
        L.append(f"{V}p{i}z = {V}{pref}z - math.sin({a}) * {qy} + math.cos({a}) * {qz};")
    no(0, "")
    for i, v in enumerate(RASTROS):
        L.append(f"{V}h = math.min(1.0, query.delta_time * {v});")
        L += [f"{V}r{i}{ch} = {V}r{i}{ch} + ({V}{ch} - {V}r{i}{ch}) * {V}h;" for ch in CANAIS]
        no(i + 1, f"r{i}")
    for i in range(len(RASTROS)):
        L += [f"{V}dx = {V}p{i}x - {V}p{i + 1}x;", f"{V}dy = {V}p{i}y - {V}p{i + 1}y;",
              f"{V}len = math.sqrt({V}dx * {V}dx + {V}dy * {V}dy);",
              f"{V}g{i}x = ({V}p{i}x + {V}p{i + 1}x) * 0.5 - {qx};", f"{V}g{i}y = ({V}p{i}y + {V}p{i + 1}y) * 0.5 - {qy};",
              f"{V}g{i}z = ({V}p{i}z + {V}p{i + 1}z) * 0.5 - {qz};", f"{V}g{i}a = math.atan2({V}dy, {V}dx);",
              f"{V}g{i}l = {V}len > 0.12 && {e} > 0 && {e} < 3 ? {V}len + 0.12 : 0.0;",
              f"{V}g{i}e = {V}g{i}l > 0.0 ? {r4(.55 - .06 * i)} : 0.0;"]
    return L


def iniciais():
    nomes = ["e", "t", "ant", "dom", "forca", "n", "c"]
    nomes += [f"{p}{k}" for p in ("", "f") for k in CANAIS] + [f"r{i}{k}" for i in range(len(RASTROS)) for k in CANAIS]
    return [f"{V}{n} = 0.0;" for n in nomes]


def _euler(M):
    """giros do arquivo que valem a matriz M (R(r) = rot_matrix(-x, y, -z))"""
    ry = math.asin(max(-1, min(1, -M[2, 0]))); rx = math.atan2(M[2, 1], M[2, 2]); rz = math.atan2(M[1, 0], M[0, 0])
    return [r4(-math.degrees(rx)), r4(math.degrees(ry)), r4(-math.degrees(rz))]


def base_camera(G, A):
    """K: do osso `mao` para os eixos da câmera (a mesma conta de gen_armas.primeira)"""
    R = lambda r: rot_matrix(-r[0], r[1], -r[2])
    _, cima, face, vira, _ = G["POSE1"][A["primeira"]]
    cima = np.array(cima, float); cima /= np.linalg.norm(cima)
    face = np.array(face, float) * vira; face -= cima * (face @ cima); face /= np.linalg.norm(face)
    local = R((G["deita"](A), 0, 0))
    X, Y = local @ [1, 0, 0], local @ [0, 1, 0]
    return np.column_stack([face, cima, np.cross(face, cima)]) @ np.column_stack([X, Y, np.cross(X, Y)]).T


def ossos(G, A, soltos):
    """gv0 > gv > gv1 entre `mao` e `arma`: devolve a lista de ossos da geometria com eles no lugar"""
    K = base_camera(G, A)
    out = []
    for b in soltos:
        if b["name"] == "arma":
            P = list(G["PUNHO"])
            out += [{"name": "gv0", "parent": "mao", "pivot": P, "rotation": _euler(K.T)},
                    {"name": "gv", "parent": "gv0", "pivot": P},
                    {"name": "gv1", "parent": "gv", "pivot": P, "rotation": _euler(K)}]
            b = {**b, "parent": "gv1"}
        out.append(b)
    return out


ANIM = "animation.fendas_varinha.gesto"


def animacao():
    bones = {}
    for suf, sx in (("", 1), ("_l", -1)):
        def canal(prefixo):
            x = f"{V}{prefixo}x" if sx > 0 else f"-{V}{prefixo}x"
            b = f"{V}{prefixo}b" if sx > 0 else f"-{V}{prefixo}b"
            return {"position": [x, f"{V}{prefixo}y", f"{V}{prefixo}z"], "rotation": [f"{V}{prefixo}a", 0.0, b]}
        bones["gv" + suf] = canal("")
        lado = f"{V}dir" if sx > 0 else f"(1.0 - {V}dir)"
        for i in range(len(RASTROS)):
            g = f"{V}g{i}"
            bones[f"gvg{i}{suf}"] = {"position": [f"{g}x" if sx > 0 else f"-{g}x", f"{g}y", f"{g}z"],
                                     "rotation": [0.0, 0.0, f"-{g}a" if sx > 0 else f"{g}a"],
                                     "scale": [f"{g}l * {lado}", f"{g}e * {lado}", 1.0]}
    return {ANIM: {"loop": True, "bones": bones}}


def vetor_ponta(G, A):
    """do punho à ponta, nos eixos da câmera (px do osso `mao`)"""
    u = A["ponta"] / A["topo"]
    return base_camera(G, A) @ rot_matrix(-G["deita"](A), 0, 0) @ np.array([0, A["topo"] * u, 0])


def rastro(G, nome, A):
    """geometria e textura do fio de luz: um trecho por par de nós, nos eixos da câmera"""
    K = base_camera(G, A)
    P = np.array(G["PUNHO"], float)
    ponta = vetor_ponta(G, A)
    n = len(CORES)
    base = G["OSSOS"] + [{"name": "mao", "parent": "rightItem", "pivot": list(G["PUNHO"])},
                         {"name": "leftArm", "parent": "body", "pivot": [5, 22, 0]}, {"name": "leftItem", "parent": "leftArm", "pivot": [6, 15, 1]},
                         {"name": "mao_l", "parent": "leftItem", "pivot": [-P[0], P[1], P[2]]}]
    B = []
    for suf, sx in (("", 1), ("_l", -1)):
        S = np.diag([sx, 1., 1.])
        piv = [r4(v) for v in S @ P]
        B.append({"name": "gv0" + suf, "parent": "mao" + suf, "pivot": piv, "rotation": _euler(S @ K.T @ S)})
        tip = S @ P + S @ ponta
        for i in range(len(RASTROS)):
            face = {"uv": [1, 1], "uv_size": [2, 2]}
            B.append({"name": f"gvg{i}{suf}", "parent": "gv0" + suf, "pivot": [r4(v) for v in tip],
                      "cubes": [{"origin": [r4(tip[0] - .5), r4(tip[1] - .5), r4(tip[2])], "size": [1, 1, 0], "uv": {"north": face}}]})
    idg = f"geometry.fendas_arma_{nome}_rastro"
    G["grava"](G["RP"] / f"models/entity/fendas_arma_{nome}_rastro.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [{
        "description": {"identifier": idg, "texture_width": 4 * n, "texture_height": 4, "visible_bounds_width": 8, "visible_bounds_height": 8,
                        "visible_bounds_offset": [0, 1.5, 0]}, "bones": base + B}]})
    a = np.zeros((4, 4 * n, 4), np.uint8)
    for d, h in enumerate(CORES):
        c = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)])
        a[:, 4 * d:4 * d + 4] = [*c, 255]
        a[1:3, 4 * d + 1:4 * d + 3, :3] = (c + np.array([255, 255, 255]) * 2) // 3      # miolo quase branco
    T = G["RP"] / "textures/entity/armas"
    Image.fromarray(a).save(T / "varinha_rastro.png")
    G["grava"](T / "varinha_rastro.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": "varinha_rastro", "metalness_emissive_roughness": [0, 255, 255]}})
    G["grava"](G["RP"] / "render_controllers/fendas_varinha.rc.json", {"format_version": "1.10.0", "render_controllers": {"controller.render.fendas_varinha_rastro": {
        "geometry": "Geometry.rastro", "materials": [{"*": "Material.fx"}], "textures": ["Texture.rastro"],
        "uv_anim": {"offset": [f"{V}dom / {n}.0", 0.0], "scale": [1.0, 1.0]}, "ignore_lighting": True}}})
    return idg


def liga_attachable(G, nome, d):
    """acrescenta o gesto e o rastro à descrição do attachable de uma varinha"""
    A = G["ARMAS"][nome]
    focos = [B["item"] for B in G["ARMAS"].values() if B.get("foco")]
    d["geometry"]["rastro"] = rastro(G, nome, A)
    d["textures"]["rastro"] = "textures/entity/armas/varinha_rastro"
    d["animations"]["gesto"] = ANIM
    sc = d["scripts"]
    sc["initialize"] = sc["initialize"] + iniciais()
    # o peso da conjuração (`conjura` e `aponta`) passa a subir pelo tempo, não por quadro
    sc["pre_animation"] = [x.replace("* 0.2;", "* math.min(1.0, query.delta_time * 13.0);") for x in sc["pre_animation"]] + pre(focos, vetor_ponta(G, A))
    sc["animate"].append({"gesto": "context.is_first_person == 1.0"})
    d["render_controllers"].append({"controller.render.fendas_varinha_rastro": f"context.is_first_person == 1.0 && {V}e > 0 && {V}e < 3"})
