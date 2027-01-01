#!/usr/bin/python3
"""O jorro das magias contínuas nasce na ponta do cajado ou da varinha que está na mão (chamado pelo gen_aura.py).

3ª pessoa (qualquer um que olhe): camada no jogador, presa ao rightItem/leftItem na ponta medida no attachable; o giro é
relativo à entidade, então os braços não desviam o jorro: ele segue o olhar (ou a direção ditada pelo script).
1ª pessoa (o dono): uma placa de frente para a câmera, filha do osso `arma`, da ponta até a borda do círculo livre em volta da mira (ou o alvo);
o catalisador desce para o canto enquanto dura. A forma de cada magia é desenhada aqui (`texturas_1p`).
O corpo em 3ª pessoa é outra camada do cliente (braço erguido). Dano, alcance e colisão continuam em magia/continuas.ts, saindo do olho."""
import json, math, re, sys
from pathlib import Path
import numpy as np
from PIL import Image

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import anim_eval as ae
import lamina
from confere_1a_pessoa import canal, molang, CAM, FOCO, BRACO_ROT, BRACO_POS
from render_geo import rot_matrix as rm

JORROS = ("mg_rajada", "mg_jato_gelo", "mg_feixe_raio", "mg_mare")   # a ordem é a de JORROS em magia/continuas.ts
CLIPES = ("sopro", "feixe", "arco", "onda")                          # o `gesto` de cada uma
CAJADOS = ("cajado_aprendiz", "cajado_erudito", "cajado_tormenta", "cajado_ossos", "cajado_familiares", "cajado_ventania")
VARINHAS = ("varinha_aprendiz", "varinha_bruxa", "varinha_estrelas", "varinha_lua")
ITENS = CAJADOS + VARINHAS
COMP = 96                       # px do comprimento das placas
UNID = 16 / .9375               # o jogador é desenhado em 0,9375: px do modelo por bloco
# 1ª pessoa (medidas em frações da ALTURA da tela, a partir da mira; x para a direita, y para cima). Com a ponta em repouso quase
# no meio da tela, o jorro fugia reto para longe e sumia na perspectiva. Agora, enquanto dura, o catalisador desce para o canto da
# mão (ponta em FP_PONTA) e o jorro é UMA placa de frente para a câmera (sem perspectiva, sem emenda), da ponta até a borda do
# círculo livre (raio FP_LIVRE) ou até o alvo ditado pelo script. A forma de cada magia é desenhada na textura.
FP_PONTA = {"v": (.43, -.23), "c": (.45, -.16)}    # varinha, cajado (a cabeça é grande: mais alta, para aparecer)
FP_LIVRE = .085
FP_COMP, FP_MEIA = .40, .13                       # o que a textura representa: comprimento e meia largura
FP_TW, FP_TH = 96, 144
OLHO = 1.62                                       # altura do olho, em blocos
FP_COR = {"mg_rajada": ((120, 26, 6), (246, 122, 24), (255, 250, 214)),          # (borda, corpo, núcleo)
          "mg_jato_gelo": ((38, 98, 170), (112, 196, 232), (250, 255, 255)),
          "mg_feixe_raio": ((22, 30, 140), (58, 118, 255), (255, 255, 255)),
          "mg_mare": ((6, 42, 108), (28, 118, 196), (226, 252, 255))}
# 3ª pessoa: o braço que segura fica no ângulo do gesto (graus no mundo; -90 = na linha do ombro), seja qual for o passo
AGACHA = 28.0                   # quanto animation.player.sneaking inclina o corpo todo (o braço desconta)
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
             "variable.fendas_conj": 1.0 if lancando else 0.0,
             # o attachable escreve `v.fendas_conj ?? 0.0`: sem esta chave o tombo da varinha em 3ª pessoa ficava de fora, e o jorro
             # nascia onde a ponta estaria sem ele (no peito), com a varinha desenhada na cintura
             "v.fendas_conj": 1.0 if lancando else 0.0}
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

    corpo_3p(ADDON, RP, D, anim, ligado)
    primeira_pessoa(V, G, RP, focos, nomes, tabela(ADDON, RP, focos))
    return anim, pre


# ---------------- 3ª pessoa: o corpo de quem segura o jorro ----------------
def terceira(x):
    """o lado de 3ª pessoa de `v.is_first_person ? 0.0 : (x)`"""
    m = re.fullmatch(r"v\.is_first_person \? 0\.0 : \((-?[\d.]+)\)", x) if isinstance(x, str) else None
    return float(m[1]) if m else float(x)


def corpo_3p(ADDON, RP, D, anim, ligado):
    """A pose do corpo vira camada do cliente, presa à MESMA propriedade do desenho do jorro. Um /playanimation é um aviso único:
    quem trocava de câmera depois de lançar via o jorro com o braço caído (e, de vestido longo, o nome do clipe nem existia).
    O braço que segura é absoluto (`x - this`): o passo, o `holding` do jogo e o agachar não o derrubam."""
    A = json.loads((RP / "animations/fendas_player.animation.json").read_text())["animations"]
    longas = re.search(r"SAIAS_LONGAS = new Set<number>\(\[([\d, ]*)\]\)", (ADDON / "src/realm/armaduras_dados.ts").read_text())[1]
    saia = " || ".join(f"query.property('fendas:arm_calca') == {n.strip()}" for n in longas.split(",")) or "0.0"
    i, e = "variable.fendas_jr_i", "variable.fendas_jr_e"
    TIPOS = (("c", f"{i} >= 0 && {i} < {len(CAJADOS)}", ("", "_e")), ("v", f"{i} >= {len(CAJADOS)}", ("", "_e")), ("", f"{i} < 0", ("",)))
    tempo = "math.sin(query.life_time * 420.0) * 1.5"
    for k, c in enumerate(CLIPES):
        for tipo, qual_tipo, lados in TIPOS:
            for suf in lados:
                clipe = A[f"animation.fendas.conj{tipo}_{c}{suf}"]
                braco = "leftArm" if suf else "rightArm"
                # na onda de cajado as duas mãos seguram a haste
                absolutos = {braco} | ({"rightArm", "leftArm"} if tipo == "c" and c == "onda" else set())
                bones = {}
                for osso, canais in clipe["bones"].items():
                    for nome_canal, faixa in canais.items():
                        v = [terceira(x) for x in (faixa[min(faixa, key=float)] if isinstance(faixa, dict) else faixa)]
                        if osso in absolutos and nome_canal == "rotation":
                            v = [f"{r4(v[0] - 18.0)} - this - {AGACHA} * query.is_sneaking + {tempo}", f"{r4(v[1])} - this", f"{r4(v[2])} - this"]
                        elif osso.endswith("Leg"):        # saia até o chão: passo curto
                            v = [f"({r4(x)}) * (({saia}) ? 0.3 : 1.0)" if x else 0.0 for x in v]
                        else:
                            v = [r4(x) for x in v]
                        bones.setdefault(osso, {})[nome_canal] = v
                nome = f"fendas_luz_jp_{c}{tipo}{suf}"
                anim[f"animation.fendas.camada_jorro_corpo_{c}{tipo}{suf}"] = {"loop": True, "bones": bones}
                D["animations"][nome] = f"animation.fendas.camada_jorro_corpo_{c}{tipo}{suf}"
                mao = f"{e} > 0.5" if suf else (f"{e} < 0.5" if tipo else "1.0")
                cond = (f"(!variable.is_first_person && {ligado} && math.mod(query.property('fendas:jorro') - 1, 4) == {k}"
                        f" && {qual_tipo} && {mao}) ? math.min(1.0, variable.fendas_jr * 8.0) : 0.0")
                D["scripts"]["animate"].append({nome: cond})


# ---------------- 1ª pessoa: no attachable ----------------
class Tela:
    """a textura de um quadro, em frações da altura da tela: `u` ao longo do jorro (0 = ponta, 1 = fim) e `x` para o lado"""

    def __init__(self):
        x = (np.arange(FP_TW) + .5) / FP_TW * 2 * FP_MEIA - FP_MEIA
        s = (1 - (np.arange(FP_TH) + .5) / FP_TH) * FP_COMP
        self.x, self.s = np.meshgrid(x, s)
        self.cor = np.zeros((FP_TH, FP_TW, 4), np.uint8)
        self.luz = np.zeros((FP_TH, FP_TW), np.uint8)

    def fita(self, pontos):
        """quanto cada pixel está para dentro (> 0) de uma fita que passa por [(u, x, meia largura)]"""
        dentro = np.full(self.x.shape, -9.0)
        for (u0, x0, r0), (u1, x1, r1) in zip(pontos, pontos[1:]):
            ax, ay, bx, by = x0, u0 * FP_COMP, x1 - x0, (u1 - u0) * FP_COMP
            k = np.clip(((self.x - ax) * bx + (self.s - ay) * by) / max(bx * bx + by * by, 1e-12), 0, 1)
            dentro = np.maximum(dentro, r0 + (r1 - r0) * k - np.hypot(self.x - ax - bx * k, self.s - ay - by * k))
        return dentro

    def bola(self, u, x, r):
        return r - np.hypot(self.x - x, self.s - u * FP_COMP)

    def losango(self, u, x, meio, lado):
        """cristal solto: comprido no sentido do jorro"""
        return lado * (1 - np.abs(self.s - u * FP_COMP) / meio) - np.abs(self.x - x)

    def poe(self, mascara, rgb, luz):
        self.cor[mascara] = (*rgb, 255)
        self.luz[mascara] = luz


BORDA = .0075


def raio_1p(T, k, borda, meio, nucleo):
    """relâmpago: tronco em zigue-zague (as dobras mudam a cada 2 quadros) e ramos curtos abertos para os lados"""
    s = np.random.default_rng(70 + k // 2)
    tremor = np.random.default_rng(700 + k)
    n = 4 + (k // 2) % 2                                       # 4 ou 5 dobras
    us = (np.arange(1, n + 1) + s.uniform(-.25, .25, n)) / (n + 1)
    lado = (1 if (k // 2) % 2 else -1) * (-1.0) ** np.arange(n)
    xs = lado * s.uniform(.032, .054, n) * np.where(us > .8, .55, 1.0)
    grossura = lambda u: np.interp(u, [0, .15, .5, .75, 1], [.015, .027, .034, .021, .002]) * tremor.uniform(.9, 1.08)
    tronco = [(0.0, 0.0, grossura(0))] + [(u, x, grossura(u)) for u, x in zip(us, xs)] + [(1.0, 0.0, .0015)]
    corpo_ = T.fita(tronco)
    ramos = []
    # 2 ou 3 ramos que saem das dobras de trás, para a frente e para fora (longe da mira)
    for i in s.choice(3, 2 + (k // 2) % 2, replace=False):
        u, x, r = tronco[i + 1]
        fora = 1.0 if x >= 0 else -1.0
        x1, u1 = x + fora * s.uniform(.036, .048), u + s.uniform(.05, .09)
        x2, u2 = fora * min(.121, abs(x1) + s.uniform(.022, .036)), u1 + s.uniform(.05, .11)
        ramos.append([(u, x, r * .65), (u1, x1, r * .42), (u2, x2, .0012)])
    for ramo in ramos: corpo_ = np.maximum(corpo_, T.fita(ramo))
    miolo = T.fita([(u, x, max(.0028, r * .42)) for u, x, r in tronco])
    for ramo in ramos: miolo = np.maximum(miolo, T.fita([(u, x, r * .3) for u, x, r in ramo]))
    T.poe(corpo_ > -BORDA, borda, 110)
    T.poe(corpo_ > 0, meio, 180)
    T.poe(miolo > -.004, (170, 220, 255), 230)
    T.poe(miolo > 0, nucleo, 255)


def gelo_1p(T, k, borda, meio, nucleo):
    """jato reto e estreito, com cristais angulosos na borda, que afina e acaba em estilhaços soltos"""
    s = np.random.default_rng(170 + k // 2)
    perfil = lambda u: float(np.interp(u, [0, .2, .5, .7, .8], [.016, .027, .034, .020, .002]))
    corpo_ = T.fita([(u, 0.0, perfil(u)) for u in (0, .2, .5, .7, .8)])
    for i, u in enumerate(np.arange(.1, .68, .085)):           # cristais em ponta, para fora e para a frente
        for lado in (-1, 1):
            u0 = u + (.04 if lado > 0 else 0) + s.uniform(-.015, .015) + (k % 2) * .012
            r, sai = perfil(u0), s.uniform(.024, .042)
            corpo_ = np.maximum(corpo_, T.fita([(u0, lado * r * .5, .012), (u0 + s.uniform(.07, .11), lado * (r + sai), .0004)]))
    for i in range(9):                                         # estilhaços soltos no fim
        u = .78 + .027 * i + s.uniform(-.01, .01) + (k % 2) * .01
        x = (-1) ** (i + k // 2) * s.uniform(.016, .05) * (1 - i / 12)
        corpo_ = np.maximum(corpo_, T.losango(min(u, .975), x, .021 - .0013 * i, .014 - .001 * i))
    T.poe(corpo_ > -BORDA, borda, 100)
    T.poe(corpo_ > 0, meio, 165)
    T.poe((corpo_ > .002) & (T.x < 0), (172, 230, 250), 190)    # faceta clara de um lado: lê como cristal
    T.poe((corpo_ > 0) & (np.abs(T.x) < np.interp(T.s / FP_COMP, [0, .5, .8], [.006, .010, .001])) & (T.s / FP_COMP < .8), nucleo, 245)


def fogo_1p(T, k, borda, meio, nucleo):
    """cone que se desfaz em línguas pontudas e onduladas, de comprimentos diferentes a cada quadro, e fagulhas"""
    s = np.random.default_rng(270 + k)
    corpo_ = T.fita([(0, 0, .019), (.2, 0, .040), (.4, .004 * (-1) ** k, .058), (.55, 0, .052)])
    linguas = []
    for i, x0 in enumerate((-.048, -.024, .002, .028, .050)):
        fim = s.uniform(.76, 1.0) if i != 2 else s.uniform(.9, 1.0)
        onda = s.uniform(.012, .022) * (1 if (i + k) % 2 else -1)
        x_fim = x0 * s.uniform(.5, 1.5)
        linguas.append([(.38, x0 * .7, .029), (.58, x0 * 1.15 + onda, .020), ((.58 + fim) / 2, x0 * 1.2 - onda * .6, .010), (fim, x_fim, .0006)])
    for l in linguas: corpo_ = np.maximum(corpo_, T.fita(l))
    for i in range(6):                                         # fagulhas e labaredas soltas
        u, x = s.uniform(.72, .97), s.uniform(-.08, .08)
        corpo_ = np.maximum(corpo_, T.fita([(u, x, .0085), (min(1, u + .05), x * 1.08, .0005)]))
    T.poe(corpo_ > -BORDA, borda, 90)
    T.poe(corpo_ > 0, (222, 62, 14), 130)
    T.poe(corpo_ > .009, meio, 170)
    T.poe(corpo_ > .021, (255, 200, 52), 220)
    miolo = T.fita([(0, 0, .010), (.18, 0, .017), (.36, .006 * (-1) ** k, .013), (.52, -.004, .001)])
    T.poe(miolo > 0, nucleo, 255)


def mare_1p(T, k, borda, meio, nucleo):
    """torrente de água: cristas redondas com espuma nas bordas, veios que correm, pontas arredondadas e gotas soltas"""
    s = np.random.default_rng(370 + k)
    perfil = lambda u: float(np.interp(u, [0, .2, .45, .65], [.017, .036, .050, .046]))
    corpo_ = T.fita([(u, 0.0, perfil(u)) for u in (0, .2, .45, .65)])
    espuma = np.full(T.x.shape, -9.0)
    for i, u in enumerate((.18, .34, .50, .64)):               # cristas: bolas que rolam para a frente
        for lado in (-1, 1):
            v = u + (.07 if lado > 0 else 0) + (k % 4) * .022
            r = s.uniform(.017, .024)
            x = lado * (perfil(min(v, .65)) - .004)
            corpo_ = np.maximum(corpo_, T.bola(v, x, r))
            espuma = np.maximum(espuma, np.minimum(T.bola(v, x, r), -T.bola(v - .025, x - lado * .006, r * .95)))
    for i, x0 in enumerate((-.034, .002, .036)):               # três línguas de ponta redonda
        fim = s.uniform(.74, .90)
        x1 = x0 * s.uniform(.9, 1.6)
        corpo_ = np.maximum(corpo_, T.fita([(.55, x0, .022), (fim, x1, .010)]))
        espuma = np.maximum(espuma, T.bola(fim, x1, .010))
        u = fim + s.uniform(.045, .065)
        for j in range(3):                                     # gotas
            r = .010 - .0022 * j
            if u * FP_COMP + r > FP_COMP: break
            g = T.bola(u, x1 + s.uniform(-.012, .012), r)
            corpo_ = np.maximum(corpo_, g)
            u += .05
    T.poe(corpo_ > -BORDA, borda, 90)
    T.poe(corpo_ > 0, meio, 140)
    fase = (T.s / FP_COMP * 5.0 - k * .25 + np.abs(T.x) * 22) % 1.0
    T.poe((corpo_ > .006) & (fase < .26), (104, 200, 232), 175)
    T.poe((espuma > 0) & (corpo_ > 0), nucleo, 235)
    T.poe(T.fita([(0, 0, .007), (.25, .006 * (-1) ** (k // 2), .010), (.5, -.006 * (-1) ** (k // 2), .006), (.66, .004, .001)]) > 0, (170, 232, 250), 225)


FORMAS = {"mg_rajada": fogo_1p, "mg_jato_gelo": gelo_1p, "mg_feixe_raio": raio_1p, "mg_mare": mare_1p}


def texturas_1p(G, RP):
    """a forma de cada jorro em 1ª pessoa, 8 quadros (só a 1ª pessoa usa)"""
    pasta = RP / "textures/entity/vfx1p"
    pasta.mkdir(parents=True, exist_ok=True)
    for n, forma in FORMAS.items():
        for k in range(8):
            T = Tela()
            forma(T, k, *FP_COR[n])
            mer = np.zeros((FP_TH, FP_TW, 3), np.uint8)
            mer[..., 1], mer[..., 2] = T.luz, 255
            Image.fromarray(T.cor).save(pasta / f"{n}_{k}.png")
            Image.fromarray(mer).save(pasta / f"{n}_{k}_mer.png")
            G.grava(pasta / f"{n}_{k}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": f"{n}_{k}", "metalness_emissive_roughness": f"{n}_{k}_mer"}})


def placa(F, suf, lado):
    """(giro que deixa os eixos na tela, desvio do catalisador no espaço de gv0, px do modelo por fração de tela, ponta na tela)"""
    M, T = F.mundo("arma" + suf, True, lado)
    U, S, Vt = np.linalg.svd(M)
    Mo, esc = U @ Vt, float(S.mean())
    q = M @ F.ponta(suf) + T - CAM
    px, py = FP_PONTA["v" if F.nome in VARINHAS else "c"]
    na_tela = np.array([-px if suf else px, py])
    boca = np.array([*(na_tela * q[2] / FOCO), q[2]])          # a ponta já no canto, na mesma profundidade
    pai = F.ossos["gv0" + suf]["parent"]
    Mp, _ = F.mundo(pai, True, lado)
    return euler(Mo.T @ RY180), np.linalg.solve(Mp, boca - q), q[2] / FOCO / esc, na_tela


def onde(P, dono, pontas, boca):
    """Molang: para onde o jorro vai na tela (`ang`, e `sy` = comprimento). Sem alvo, rumo à mira. Com a direção ditada (jorro > 4),
    o alvo é reconstruído da ponta de 3ª pessoa (de onde o servidor mede) e visto do olho. Nunca entra no círculo livre."""
    V = "variable.fendas_jr_"
    por = lambda i: "context.item_slot == 'off_hand' ? (" + escolhe(V + "tipo", [p[i] for p in pontas[1]]) + ") : (" + escolhe(V + "tipo", [p[i] for p in pontas[0]]) + ")"
    L, vx, vy = f"{V}longe", f"({V}bx)", f"({V}by)"
    ax, ay = f"math.clamp({V}ax, -60.0, 60.0)", f"math.clamp({V}ay, -60.0, 60.0)"
    return [
        f"{V}bx = context.item_slot == 'off_hand' ? {r4(boca[1][0])} : {r4(boca[0][0])};",
        f"{V}by = {r4(boca[0][1])};",
        f"{V}p = {P('jorro_x')};",
        f"{V}g = {P('jorro_y')} - {dono('q.body_y_rotation')};",
        f"{V}d = ({por(0)}) + {L} * math.cos({V}p) * math.sin({V}g);",
        f"{V}f = ({por(2)}) + {L} * math.cos({V}p) * math.cos({V}g);",
        f"{V}h = ({por(1)}) - {OLHO} - {L} * math.sin({V}p);",
        f"{V}ay = math.mod(math.atan2({V}d, {V}f) - {dono('q.target_y_rotation')} + 900.0, 360.0) - 180.0;",
        f"{V}ax = 0.0 - math.atan2({V}h, math.sqrt({V}d * {V}d + {V}f * {V}f)) - {dono('q.target_x_rotation')};",
        f"{V}tx = {V}on > 4.0 ? {FOCO} * math.sin({ay}) / math.cos({ay}) : 0.0;",
        f"{V}ty = {V}on > 4.0 ? 0.0 - {FOCO} * math.sin({ax}) / math.cos({ax}) : 0.0;",
        f"{V}n = math.max(0.001, math.sqrt(({V}tx - {vx}) * ({V}tx - {vx}) + ({V}ty - {vy}) * ({V}ty - {vy})));",
        f"{V}ux = ({V}tx - {vx}) / {V}n;",
        f"{V}uy = ({V}ty - {vy}) / {V}n;",
        f"{V}pr = 0.0 - ({vx} * {V}ux + {vy} * {V}uy);",                          # até o ponto mais perto da mira
        f"{V}q = {vx} * {vx} + {vy} * {vy} - {V}pr * {V}pr;",                      # a que distância passa dela (ao quadrado)
        f"{V}c = ({V}pr > 0.0 && {V}q < {r4((FP_LIVRE + .05) ** 2)}) ? {V}pr - math.sqrt(math.max(0.0, {r4(FP_LIVRE ** 2)} - {V}q)) : 9.0;",
        f"{V}sy = math.clamp(math.min({V}n, {V}c), 0.05, 0.9) / {FP_COMP};",
        f"{V}r = math.sqrt(math.max(0.0, {V}q));",
        f"{V}sx = {V}pr > 0.0 ? math.clamp(math.max(({V}r - 0.08) / 0.085, (0.085 - {V}r) / 0.05), 0.35, 1.0) : 1.0;",
        f"{V}ang = math.atan2(0.0 - {V}ux, {V}uy);"]


def primeira_pessoa(V, G, RP, focos, nomes, tres):
    dono = lambda q: f"(c.owning_entity -> {q})"
    P = lambda n: dono(f"q.property('fendas:{n}')")
    tam_ini = V.EFEITOS[JORROS[0] + "_ini"]["tam"]
    texturas_1p(G, RP)
    rcs = {}
    for nome, F in focos.items():
        d = F.d
        base_ossos = [{k: v for k, v in b.items() if k != "cubes"} for b in F.ossos.values()]
        monta, placas_, desvio, boca, esc_ini = [], [], {}, [], {}
        for suf, _, _, lado in LADOS:
            giro, desvio[suf], px, na_tela = placa(F, suf, lado)
            boca.append(na_tela)
            M, _ = F.mundo("arma" + suf, True, lado)
            esc_ini[suf] = float(np.linalg.svd(M)[1].mean())
            tip = F.ponta(suf)
            piv = [r4(v) for v in tip]
            monta += [{"name": "jr_boca" + suf, "parent": "arma" + suf, "pivot": piv},
                      {"name": "jr_fixo" + suf, "parent": "jr_boca" + suf, "pivot": piv, "rotation": giro},
                      {"name": "jr_mira" + suf, "parent": "jr_fixo" + suf, "pivot": piv},
                      {"name": "jr_estica" + suf, "parent": "jr_mira" + suf, "pivot": piv}]
            larg, comp = 2 * FP_MEIA * px, FP_COMP * px
            placas_.append({"name": "jr_p" + suf, "parent": "jr_estica" + suf, "pivot": piv, "cubes": [
                {"origin": [r4(tip[0] - larg / 2), r4(tip[1]), r4(tip[2])], "size": [r4(larg), r4(comp), 0],
                 "uv": {"north": {"uv": [0, 0], "uv_size": [FP_TW, FP_TH]}}}]})
        d["geometry"].pop("jr_mg_rajada", None)
        gid = geo(G, f"geometry.fendas_arma_{nome}_jr", FP_TW, FP_TH, base_ossos + monta + placas_, f"models/entity/fendas_jr_{nome}.geo.json")
        for n in JORROS:
            d["geometry"].pop(f"jr_{n}", None)
            for k in range(8): d["textures"][f"jr_{n}_{k}"] = f"textures/entity/vfx1p/{n}_{k}"
            for k in range(INI): d["textures"][f"jr_{n}_ini{k}"] = f"textures/entity/vfx/{n}_ini_{k}"
        d["geometry"]["jr"] = gid
        B = base_ossos + [{**b} for b in monta] + [cruz("jr_ini" + suf, "jr_boca" + suf, F.ponta(suf), INI_1P / esc_ini[suf], tam_ini) for suf, _, _, _ in LADOS]
        d["geometry"]["jr_ini"] = geo(G, f"geometry.fendas_arma_{nome}_jr_ini", *tam_ini, B, f"models/entity/fendas_jr_{nome}_ini.geo.json")
        abre = "math.min(1.0, 0.2 + variable.fendas_jr * 4.0)"
        bones, pose = {}, {}
        for suf, _, _, _ in LADOS:
            bones["jr_mira" + suf] = {"rotation": [0, 0, "variable.fendas_jr_ang"]}
            bones["jr_estica" + suf] = {"scale": [f"variable.fendas_jr_sx * {abre}", f"variable.fendas_jr_sy * {abre}", abre]}
            pose["gv0" + suf] = {"position": [f"{r4(v)} * variable.fendas_jr_k" for v in desvio[suf]]}
        anim, anim_pose = f"animation.fendas_jr.{nome}", f"animation.fendas_jr.{nome}_pose"
        G.grava(RP / f"animations/fendas_jr_{nome}.animation.json", {"format_version": "1.8.0", "animations": {
            anim: {"loop": True, "bones": bones}, anim_pose: {"loop": True, "bones": pose}}})
        d["animations"].update(jorro=anim, jorro_pose=anim_pose)
        d["materials"]["jr"] = "entity_emissive_alpha"
        ligado = "variable.fendas_jr_on > 0.0 && variable.fendas_jr_on <= 8.0"
        da_mao = (f"(context.item_slot == 'main_hand' || "
                  f"!{dono(f'q.is_item_name_any(' + chr(39) + 'slot.weapon.mainhand' + chr(39) + ', 0, ' + nomes(ITENS) + ')')})")
        cond = f"context.is_first_person == 1.0 && ({ligado}) && {da_mao}"
        s = d["scripts"]
        s.setdefault("initialize", [])
        variaveis = ("", "_on", "_longe", "_tipo", "_k", "_sx", "_sy", "_ang")
        s["initialize"] = [x for x in s["initialize"] if "fendas_jr" not in x] + [f"variable.fendas_jr{k} = 0.0;" for k in variaveis]
        s["pre_animation"] = [x for x in s.get("pre_animation", []) if "fendas_jr" not in x] + [
            f"variable.fendas_jr_on = {P('jorro')};",
            f"variable.fendas_jr_longe = {P('jorro_longe')};",
            "variable.fendas_jr_tipo = math.mod(math.max(0, variable.fendas_jr_on - 1), 4);",
            f"variable.fendas_jr = {ligado} ? variable.fendas_jr + query.delta_time : 0.0;",
            # o catalisador desce para o canto e volta sem salto
            f"variable.fendas_jr_k = variable.fendas_jr_k + ((({ligado}) && {da_mao} ? 1.0 : 0.0) - variable.fendas_jr_k) * math.min(1.0, query.delta_time * 12.0);",
        ] + onde(P, dono, [[tres["fendas:" + nome][i][j] for j in range(4)] for i in (0, 1)], boca)
        s["animate"] = [x for x in s["animate"] if not (isinstance(x, dict) and ("jorro" in x or "jorro_pose" in x))] + [
            {"jorro": cond}, {"jorro_pose": "context.is_first_person == 1.0"}]
        r1, r2 = f"controller.render.fendas_jr_{nome}", f"controller.render.fendas_jr_ini_{nome}"
        base = {"materials": [{"*": "Material.jr"}], "ignore_lighting": True}
        rcs[r1] = {"arrays": {"textures": {"Array.t": [f"Texture.jr_{n}_{k}" for n in JORROS for k in range(8)]}},
                   "geometry": "Geometry.jr", "textures": ["Array.t[variable.fendas_jr_tipo * 8 + math.mod(math.floor(query.life_time * 16), 8)]"], **base}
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
    return out
