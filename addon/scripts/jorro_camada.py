#!/usr/bin/python3
"""O jorro das magias contínuas nasce na ponta do cajado ou da varinha que está na mão (chamado pelo gen_aura.py).

3ª pessoa (qualquer um que olhe): camada no jogador, presa ao rightItem/leftItem na ponta medida no attachable; o giro é
relativo à entidade, então os braços não desviam o jorro: ele segue o olhar (ou a direção ditada pelo script).
1ª pessoa (o dono): as mesmas placas no attachable, filhas do osso `arma`, apontadas para um ponto abaixo da mira.
A arte é a de gen_vfx.py; só muda de onde nasce. Dano, alcance e colisão continuam em magia/continuas.ts, saindo do olho."""
import json, math, sys
from pathlib import Path
import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import anim_eval as ae
import lamina
from confere_1a_pessoa import canal, molang, CAM, BRACO_ROT, BRACO_POS
from render_geo import rot_matrix as rm

JORROS = ("mg_rajada", "mg_jato_gelo", "mg_feixe_raio", "mg_mare")   # a ordem é a de JORROS em magia/continuas.ts
CLIPES = ("sopro", "feixe", "arco", "onda")                          # o `gesto` de cada uma
CAJADOS = ("cajado_aprendiz", "cajado_erudito", "cajado_tormenta", "cajado_ossos", "cajado_familiares", "cajado_ventania")
VARINHAS = ("varinha_aprendiz", "varinha_bruxa", "varinha_estrelas", "varinha_lua")
ITENS = CAJADOS + VARINHAS
COMP = 96                       # px do comprimento das placas
UNID = 16 / .9375               # o jogador é desenhado em 0,9375: px do modelo por bloco
# 1ª pessoa: o jorro vai da ponta para a frente e passa TANGENTE à mira, a FP_RAIO graus dela (por baixo), seguindo até
# FP_VAI graus de tela: comprido o bastante para se ver e sem nunca passar por cima. Jorro curto afina (o fim fica perto do olho)
FP_RAIO, FP_VAI, FP_LONGE = 7.0, 30.0, 8.0
FP_LARG = {"mg_rajada": .2, "mg_jato_gelo": .4, "mg_feixe_raio": .45, "mg_mare": .24}
INI, INI_3P, INI_1P = 7, 22.0, 4.5   # quadros do clarão de abertura (a arte de antes) e o lado dele em px
R = lambda r: rm(-r[0], r[1], -r[2])
RY180 = np.diag([-1.0, 1.0, -1.0])
r4 = lambda v: round(float(v), 4)
PLAYER = {"root": (None, (0, 0, 0)), "waist": ("root", (0, 12, 0)), "body": ("waist", (0, 24, 0)), "rightarm": ("body", (-5, 22, 0)),
          "rightitem": ("rightarm", (-6, 15, 1)), "leftarm": ("body", (5, 22, 0)), "leftitem": ("leftarm", (6, 15, 1))}
LADOS = (("", "rightItem", -6, "main_hand"), ("_l", "leftItem", 6, "off_hand"))


def euler(M):
    """giros do arquivo que valem a matriz M"""
    ry = math.asin(max(-1, min(1, -M[2, 0]))); rx = math.atan2(M[2, 1], M[2, 2]); rz = math.atan2(M[1, 0], M[0, 0])
    e = [r4(-math.degrees(rx)), r4(math.degrees(ry)), r4(-math.degrees(rz))]
    assert np.allclose(R(e), M, atol=1e-3), e
    return e


class Foco:
    """um catalisador montado como o jogo monta: ossos do attachable + as animações dele num estado"""

    def __init__(self, RP, nome):
        self.RP, self.nome = RP, nome
        self.ap = RP / f"attachables/{nome}.json"
        self.doc = json.loads(self.ap.read_text())
        self.d = self.doc["minecraft:attachable"]["description"]
        g = json.loads((RP / f"models/entity/fendas_arma_{nome}.geo.json").read_text())["minecraft:geometry"][0]
        self.ossos = {b["name"]: b for b in g["bones"]}
        self.anims = {}
        for f in (RP / "animations").glob("*.json"):
            a = json.loads(f.read_text()).get("animations", {})
            self.anims.update({k: v for k, v in a.items() if k in self.d["animations"].values()})

    def variaveis(self, primeira, lado, lancando):
        v = {"context.is_first_person": float(primeira), "variable.is_first_person": float(primeira), "context.item_slot": lado,
             "variable.fendas_conj": 1.0 if lancando else 0.0}
        if self.nome in CAJADOS:      # o gesto parado na contínua (art/armas/cajados_gesto.py, estado 4)
            v.update({"variable.fendas_cg_x": -.1, "variable.fendas_cg_y": .7, "variable.fendas_cg_z": 2.2,
                      "variable.fendas_cg_a": -38.0, "variable.fendas_cg_b": -2.8, "variable.fendas_cg_e": 4.0})
        else:
            sys.path.insert(0, str(AQUI.parent.parent / "art/armas"))
            import varinhas_gesto as VG
            v.update({f"variable.fendas_vg_{c}": float(VG.MIRA[i]) for i, c in enumerate(VG.CANAIS)})
            v["variable.fendas_vg_e"] = 4.0
        return v

    def mundo(self, osso, primeira, lado="main_hand", lancando=True):
        """(M, T) do osso: em 3ª pessoa no espaço do rightItem/leftItem; em 1ª, no da câmera de confere_1a_pessoa"""
        v = self.variaveis(primeira, lado, lancando)
        meus = {}
        for a in self.d["scripts"]["animate"]:
            nome, cond = (a, "1.0") if isinstance(a, str) else next(iter(a.items()))
            if not molang(cond, v): continue
            anim = self.anims.get(self.d["animations"].get(nome), {})
            for k, x in anim.get("bones", {}).items(): meus.setdefault(k.lower(), []).append(x)
        ossos = {k.lower(): b for k, b in self.ossos.items()}

        def rec(n):
            if n in PLAYER:
                pai, piv = PLAYER[n]
                rot, pos, esc = np.zeros(3), np.zeros(3), np.ones(3)
                if primeira and n == "rightarm": rot, pos = np.array(BRACO_ROT, float), np.array(BRACO_POS, float)
                if primeira and n == "rightitem": pos = np.array([0, 0, -1.0])
            else:
                b = ossos[n]; pai, piv = b.get("parent", "").lower() or None, b.get("pivot", [0, 0, 0])
                rot, pos, esc = np.array(b.get("rotation", [0, 0, 0]), float), np.zeros(3), np.ones(3)
                for a in meus.get(n, []):
                    rot = rot + canal(a.get("rotation"), 0.0, v, (0, 0, 0))
                    pos = pos + canal(a.get("position"), 0.0, v, (0, 0, 0))
                    esc = esc * canal(a.get("scale"), 0.0, v, (1, 1, 1))
            piv = np.array(piv, float)
            L = R(rot) * esc
            M, T = L, piv - L @ piv + pos
            if pai:
                Mp, Tp = rec(pai)
                return Mp @ M, Mp @ T + Tp
            return M, T

        return rec(osso.lower())

    def ponta(self, suf):
        """a ponta, nas coordenadas do osso `arma` parado: o meio do que está nos 4 px de cima (cabeça do cajado)"""
        arma = "arma" + suf
        filhos = {arma}
        for _ in range(4): filhos |= {n for n, b in self.ossos.items() if b.get("parent") in filhos}
        cs = [c for n in filhos for c in self.ossos[n].get("cubes", [])]
        topo = max(c["origin"][1] + c["size"][1] for c in cs)
        alto = [c for c in cs if c["origin"][1] + c["size"][1] > topo - 4]
        lo = min(c["origin"][0] for c in alto); hi = max(c["origin"][0] + c["size"][0] for c in alto)
        zl = min(c["origin"][2] for c in alto); zh = max(c["origin"][2] + c["size"][2] for c in alto)
        return np.array([(lo + hi) / 2, topo - 1.0, (zl + zh) / 2])

    def ponta_em(self, suf, primeira, lado, lancando=True):
        M, T = self.mundo("arma" + suf, primeira, lado, lancando)
        return M @ self.ponta(suf) + T


def placas(V, nome, base, pai, suf):
    """as placas da arte original, com o pé em `base`"""
    ossos = []
    for i, b in enumerate(b for b in V.EFEITOS[nome]["bones"] if b.get("cubes")):
        larg = b["cubes"][0]["size"][0] * UNID / 16
        tw, th = V.EFEITOS[nome]["tam"]
        c = {"origin": [r4(base[0] - larg / 2), r4(base[1]), r4(base[2])], "size": [r4(larg), COMP, 0], "uv": {"north": {"uv": [0, 0], "uv_size": [tw, th]}}}
        ossos.append({"name": f"jr_p{i}{suf}", "parent": pai, "pivot": [r4(v) for v in base], "rotation": b["rotation"], "cubes": [c]})
    return ossos


def cruz(nome, pai, base, lado, tam):
    """o clarão de abertura: três planos cruzados na ponta"""
    f = {"uv": [0, 0], "uv_size": list(tam)}
    x, y, z = base; h = lado / 2
    cubos = [{"origin": [r4(x - h), r4(y - h), r4(z)], "size": [r4(lado), r4(lado), 0], "uv": {"north": f}},
             {"origin": [r4(x), r4(y - h), r4(z - h)], "size": [0, r4(lado), r4(lado)], "uv": {"east": f}},
             {"origin": [r4(x - h), r4(y), r4(z - h)], "size": [r4(lado), 0, r4(lado)], "uv": {"up": f}}]
    return {"name": nome, "parent": pai, "pivot": [r4(v) for v in base], "cubes": cubos}


def geo(G, idg, tw, th, ossos, rel):
    G.grava(G.RP / rel, {"format_version": "1.16.0", "minecraft:geometry": [{"description": {
        "identifier": idg, "texture_width": tw, "texture_height": th, "visible_bounds_width": 44, "visible_bounds_height": 44,
        "visible_bounds_offset": [0, 1.5, 0]}, "bones": ossos}]})
    return idg


def escolhe(var, valores):
    s = "0.0"
    for i in range(len(valores) - 1, -1, -1): s = f"{var} == {i} ? {r4(valores[i])} : ({s})"
    return s


def corpo(V, G, RP, ADDON, D, desenha_rc, esqueleto):
    """camada no jogador (devolve as animações e a condição) e placas nos attachables"""
    focos = {n: Foco(RP, n) for n in ITENS}
    nomes = lambda l: ", ".join(f"'fendas:{n}'" for n in l)
    for n in JORROS:
        q = len(V.EFEITOS[n]["quadros"]); assert q == 8, (n, q)
        for k in range(q): D["textures"][f"fendas_luz_{n}_{k}"] = f"textures/entity/vfx/{n}_{k}"
        for k in range(INI): D["textures"][f"fendas_luz_{n}_ini{k}"] = f"textures/entity/vfx/{n}_ini_{k}"

    # ---- 3ª pessoa: a ponta de cada item no espaço da mão
    pontas = {suf: [focos[n].ponta_em(suf, False, lado) for n in ITENS] for suf, _, _, lado in LADOS}

    def esq_jorro():
        ossos = esqueleto("root", "rightItem", "leftItem")
        for suf, mao, x, _ in LADOS:
            P = [x, 14, 0]
            ossos += [{"name": "jr_mao" + suf, "parent": mao, "pivot": P}, {"name": "jr_raiz" + suf, "parent": "jr_mao" + suf, "pivot": P},
                      {"name": "jr_deita" + suf, "parent": "jr_raiz" + suf, "pivot": P, "rotation": [90, 0, 0]},
                      {"name": "jr_estica" + suf, "parent": "jr_deita" + suf, "pivot": P}]
        return ossos

    geos, geos_ini = [], []
    for n in JORROS:
        tw, th = V.EFEITOS[n]["tam"]
        B = esq_jorro()
        for suf, _, x, _ in LADOS: B += placas(V, n, [x, 14, 0], "jr_estica" + suf, suf)
        D["geometry"][f"fendas_luz_jorro_{n}"] = geo(G, f"geometry.fendas.jorro_{n}", tw, th, B, f"models/entity/camadas/jorro_{n}.geo.json")
        geos.append(f"Geometry.fendas_luz_jorro_{n}")
    tam_ini = V.EFEITOS[JORROS[0] + "_ini"]["tam"]
    B = esq_jorro() + [cruz("jr_ini" + suf, "jr_mao" + suf, [x, 14, 0], INI_3P, tam_ini) for suf, _, x, _ in LADOS]
    D["geometry"]["fendas_luz_jorro_ini"] = geo(G, "geometry.fendas.jorro_ini", *tam_ini, B, "models/entity/camadas/jorro_ini.geo.json")

    P = lambda n: f"query.property('fendas:{n}')"
    ligado = f"{P('jorro')} > 0 && {P('jorro')} <= 8"
    jr = f"math.mod(math.max(0, {P('jorro')} - 1), 4)"
    desenha_rc("jorro", f"Array.g[{jr}]", f"Array.t[{jr} * 8 + math.mod(math.floor(query.life_time * 16), 8)]", ligado,
               {"geometries": {"Array.g": geos}, "textures": {"Array.t": [f"Texture.fendas_luz_{n}_{k}" for n in JORROS for k in range(8)]}})
    desenha_rc("jorro_ini", "Geometry.fendas_luz_jorro_ini", f"Array.t[{jr} * {INI} + math.min({INI - 1}, math.floor(variable.fendas_jr * 20))]",
               f"{ligado} && variable.fendas_jr < {INI / 20}", {"textures": {"Array.t": [f"Texture.fendas_luz_{n}_ini{k}" for n in JORROS for k in range(INI)]}})

    dita = f"{P('jorro')} > 4"
    abre = "math.min(1.0, 0.2 + variable.fendas_jr * 4.0)"
    ossos = {}
    for suf, _, x, _ in LADOS:
        usa = "variable.fendas_jr_e" if suf else "(1.0 - variable.fendas_jr_e)"
        d = [p - np.array([x, 14, 0.0]) for p in pontas[suf]]
        var = "variable.fendas_jr_i"
        ossos["jr_mao" + suf] = {"position": [escolhe(var, [q[k] for q in d]) for k in range(3)]}
        ossos["jr_raiz" + suf] = {"relative_to": {"rotation": "entity"}, "rotation": [0, f"{dita} ? {P('jorro_y')} - query.body_y_rotation : query.target_y_rotation", 0]}
        ossos["jr_deita" + suf] = {"rotation": [f"{dita} ? {P('jorro_x')} : query.target_x_rotation", 0, 0]}
        ossos["jr_estica" + suf] = {"scale": [f"{abre} * {usa}", f"{P('jorro_longe')} * {UNID / COMP:.5f} * {abre} * {usa}", f"{abre} * {usa}"]}
        ossos["jr_ini" + suf] = {"scale": usa}
    anim = {"animation.fendas.camada_jorro": {"loop": True, "bones": ossos}}
    qual = lambda slot: "".join(f"query.is_item_name_any('{slot}', 0, 'fendas:{n}') ? {i} : (" for i, n in enumerate(ITENS)) + "-1" + ")" * len(ITENS)
    pre = [f"variable.fendas_jr_e = query.is_item_name_any('slot.weapon.mainhand', 0, {nomes(ITENS)}) ? 0.0 : 1.0;",
           f"variable.fendas_jr_i = variable.fendas_jr_e > 0.5 ? ({qual('slot.weapon.offhand')}) : ({qual('slot.weapon.mainhand')});",
           f"variable.fendas_jr = {ligado} ? (variable.fendas_jr ?? 0.0) + query.delta_time : 0.0;"]

    primeira_pessoa(V, G, RP, focos, nomes)
    tabela(ADDON, RP, focos)
    return anim, pre


# ---------------- 1ª pessoa: no attachable ----------------
def resolve(d):
    """(x, y) do giro que leva a frente do modelo (-z) até d"""
    ay, ax = math.degrees(math.asin(max(-1, min(1, d[1])))), math.degrees(math.atan2(d[0], -d[2]))
    melhor = min(([p, y, 0] for p in (ay, -ay) for y in (ax, -ax)), key=lambda r: np.linalg.norm(R(r) @ [0, 0, -1.0] - d))
    assert np.linalg.norm(R(melhor) @ [0, 0, -1.0] - d) < 1e-6
    return melhor


def fuga(ponta):
    """para onde o jorro foge na tela (em tangentes): pela reta que sai da ponta e só encosta no círculo da mira"""
    r, d = math.tan(math.radians(FP_RAIO)), float(np.linalg.norm(ponta))
    a, vai = math.atan2(ponta[1], ponta[0]), math.tan(math.radians(FP_VAI))
    if d <= r * 1.02:                                       # ponta já junto da mira: sai para fora dela
        return ponta + ponta / d * vai
    ab = math.acos(r / d)
    toque = min((np.array([math.cos(a + s * ab), math.sin(a + s * ab)]) * r for s in (1, -1)), key=lambda t: t[1])
    u = (toque - ponta) / np.linalg.norm(toque - ponta)
    return ponta + u * vai


def primeira_pessoa(V, G, RP, focos, nomes):
    deita = next(a for a in (90, -90) if np.allclose(R((a, 0, 0)) @ [0, 1.0, 0], [0, 0, -1.0]))
    assert deita == 90, "o sinal do deita mudou: conferir a camada de 3ª pessoa"
    dono = lambda q: f"(c.owning_entity -> {q})"
    P = lambda n: dono(f"q.property('fendas:{n}')")
    tam_ini = V.EFEITOS[JORROS[0] + "_ini"]["tam"]
    rcs = {}
    for nome, F in focos.items():
        d = F.d
        base_ossos = [{k: v for k, v in b.items() if k != "cubes"} for b in F.ossos.values()]
        monta, mira = [], {}
        for suf, _, x, lado in LADOS:
            M, T = F.mundo("arma" + suf, True, lado)
            U, S, Vt = np.linalg.svd(M)
            Mo, esc = U @ Vt, float(S.mean())
            tip = F.ponta(suf)
            q = M @ tip + T - CAM
            alvo = CAM + np.array([*fuga(q[:2] / q[2]), 1.0]) * FP_LONGE * 16
            dcam = alvo - (M @ tip + T)
            dmod = RY180 @ (dcam / np.linalg.norm(dcam))
            mira[suf] = (resolve(dmod), esc)
            piv = [r4(v) for v in tip]
            monta += [{"name": "jr_boca" + suf, "parent": "arma" + suf, "pivot": piv},
                      {"name": "jr_fixo" + suf, "parent": "jr_boca" + suf, "pivot": piv, "rotation": euler(Mo.T @ RY180)},
                      {"name": "jr_mira" + suf, "parent": "jr_fixo" + suf, "pivot": piv},
                      {"name": "jr_deita" + suf, "parent": "jr_mira" + suf, "pivot": piv, "rotation": [deita, 0, 0]},
                      {"name": "jr_estica" + suf, "parent": "jr_deita" + suf, "pivot": piv}]
        gs = []
        for n in JORROS:
            tw, th = V.EFEITOS[n]["tam"]
            B = base_ossos + monta
            for suf, _, _, _ in LADOS: B += placas(V, n, F.ponta(suf), "jr_estica" + suf, suf)
            d["geometry"][f"jr_{n}"] = geo(G, f"geometry.fendas_arma_{nome}_jr_{n}", tw, th, B, f"models/entity/fendas_jr_{nome}_{n}.geo.json")
            gs.append(f"Geometry.jr_{n}")
            for k in range(8): d["textures"][f"jr_{n}_{k}"] = f"textures/entity/vfx/{n}_{k}"
            for k in range(INI): d["textures"][f"jr_{n}_ini{k}"] = f"textures/entity/vfx/{n}_ini_{k}"
        B = base_ossos + [{**b} for b in monta] + [cruz("jr_ini" + suf, "jr_boca" + suf, F.ponta(suf), INI_1P / mira[suf][1], tam_ini) for suf, _, _, _ in LADOS]
        d["geometry"]["jr_ini"] = geo(G, f"geometry.fendas_arma_{nome}_jr_ini", *tam_ini, B, f"models/entity/fendas_jr_{nome}_ini.geo.json")
        abre = "math.min(1.0, 0.2 + variable.fendas_jr * 4.0)"
        longe = "math.min(16.0, variable.fendas_jr_longe)"
        bones = {}
        for suf, _, _, _ in LADOS:
            (p, y, _), esc = mira[suf]
            larg = escolhe("variable.fendas_jr_tipo", [FP_LARG[n] / esc for n in JORROS]) + ") * math.clamp(variable.fendas_jr_longe / 10.0, 0.35, 1.0"
            bones["jr_mira" + suf] = {"rotation": [f"{r4(p)} + variable.fendas_jr_dx", f"{r4(y)} + variable.fendas_jr_dy", 0]}
            bones["jr_estica" + suf] = {"scale": [f"({larg}) * {abre}", f"{longe} * {16 / COMP / esc:.5f} * {abre}", f"({larg}) * {abre}"]}
        anim = f"animation.fendas_jr.{nome}"
        G.grava(RP / f"animations/fendas_jr_{nome}.animation.json", {"format_version": "1.8.0", "animations": {anim: {"loop": True, "bones": bones}}})
        d["animations"]["jorro"] = anim
        d["materials"]["jr"] = "entity_emissive_alpha"
        ligado = "variable.fendas_jr_on > 0.0 && variable.fendas_jr_on <= 8.0"
        cond = (f"context.is_first_person == 1.0 && ({ligado}) && (context.item_slot == 'main_hand' || "
                f"!{dono(f'q.is_item_name_any(' + chr(39) + 'slot.weapon.mainhand' + chr(39) + ', 0, ' + nomes(ITENS) + ')')})")
        s = d["scripts"]
        s.setdefault("initialize", [])
        s["initialize"] = [x for x in s["initialize"] if "fendas_jr" not in x] + [f"variable.fendas_jr{k} = 0.0;" for k in ("", "_on", "_longe", "_tipo", "_dx", "_dy")]
        dita = "variable.fendas_jr_on > 4.0"
        s["pre_animation"] = [x for x in s.get("pre_animation", []) if "fendas_jr" not in x] + [
            f"variable.fendas_jr_on = {P('jorro')};",
            f"variable.fendas_jr_longe = {P('jorro_longe')};",
            "variable.fendas_jr_tipo = math.mod(math.max(0, variable.fendas_jr_on - 1), 4);",
            f"variable.fendas_jr = {ligado} ? variable.fendas_jr + query.delta_time : 0.0;",
            f"variable.fendas_jr_dx = {dita} ? {P('jorro_x')} - {dono('q.target_x_rotation')} : 0.0;",
            f"variable.fendas_jr_dy = {dita} ? math.mod({P('jorro_y')} - {dono('q.body_y_rotation')} - {dono('q.target_y_rotation')} + 900.0, 360.0) - 180.0 : 0.0;"]
        s["animate"] = [x for x in s["animate"] if not (isinstance(x, dict) and "jorro" in x)] + [{"jorro": cond}]
        r1, r2 = f"controller.render.fendas_jr_{nome}", f"controller.render.fendas_jr_ini_{nome}"
        base = {"materials": [{"*": "Material.jr"}], "ignore_lighting": True}
        rcs[r1] = {"arrays": {"geometries": {"Array.g": gs}, "textures": {"Array.t": [f"Texture.jr_{n}_{k}" for n in JORROS for k in range(8)]}},
                   "geometry": "Array.g[variable.fendas_jr_tipo]", "textures": ["Array.t[variable.fendas_jr_tipo * 8 + math.mod(math.floor(query.life_time * 16), 8)]"], **base}
        rcs[r2] = {"arrays": {"textures": {"Array.t": [f"Texture.jr_{n}_ini{k}" for n in JORROS for k in range(INI)]}},
                   "geometry": "Geometry.jr_ini", "textures": [f"Array.t[variable.fendas_jr_tipo * {INI} + math.min({INI - 1}, math.floor(variable.fendas_jr * 20))]"], **base}
        d["render_controllers"] = [r for r in d["render_controllers"] if not (isinstance(r, dict) and next(iter(r)) in (r1, r2))] + [
            {r1: cond}, {r2: f"{cond} && variable.fendas_jr < {INI / 20}"}]
        G.grava(F.ap, F.doc)
    G.grava(RP / "render_controllers/fendas_jr.rc.json", {"format_version": "1.10.0", "render_controllers": rcs})


# ---------------- a ponta no mundo, para o servidor ----------------
def tabela(ADDON, RP, focos):
    """(direita, cima, frente) em blocos a partir dos pés, corpo de frente, em 3ª pessoa com o gesto da magia"""
    A = json.loads((RP / "animations/fendas_player.animation.json").read_text())["animations"]
    out = {}
    for nome, F in focos.items():
        tipo = "v" if nome in VARINHAS else "c"
        linhas = []
        for suf, mao, _, lado in LADOS:
            p = F.ponta_em(suf, False, lado)
            pts = []
            for c in CLIPES:
                clipe = A[f"animation.fendas.conj{tipo}_{c}" + ("_e" if suf else "")]
                M, T = ae.world_tf(mao, lamina.pose_jogo(clipe, 0.0, False), {})
                pts.append([round(float(x), 3) for x in ae.to_rel(M @ p + T)])
            linhas.append(pts)
        out["fendas:" + nome] = linhas
    (ADDON / "src/magia/jorro_ponta.ts").write_text(
        "// Gerado por scripts/jorro_camada.py (gen_aura.py). Não editar.\n"
        "/** por item: [mão principal, secundária][rajada, jato, raio, maré] = a ponta em (direita, cima, frente) blocos a partir dos pés */\n"
        f"export const JORRO_PONTA: Record<string, readonly (readonly (readonly number[])[])[]> = {json.dumps(out, separators=(',', ':'))};\n")
