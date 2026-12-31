#!/usr/bin/python3
"""Goela da Fornalha: o sopro nasce na boca do machado (classes/arsenal.ts, `bafo_fornalha`).

gen_goela.py boca    -> src/combat/goela_boca.ts: a boca a cada tick do clipe, para fumaça, brasas e luz do servidor.
gen_goela.py pacote  -> (1) o corpo vira com o olhar durante o sopro (osso `root` do a_bafo, só 3ª pessoa);
                        (2) a chama em camada no jogador, presa aos ossos da arma (3ª pessoa, para quem quer que olhe);
                        (3) a chama no attachable do machado (1ª pessoa do dono).
`pacote` roda depois de todos os que leem clipes (eles não entendem a fórmula) e dos que mexem no jogador.
`fendas:jorro` 9 = segue o olhar; 10 = direção ditada em `fendas:jorro_y` (alvo travado ou pego pela mira)."""
import json, math, os, sys
from pathlib import Path
import numpy as np

AQUI = Path(__file__).resolve().parent
ADDON = Path(os.environ.get("FENDAS_ADDON_ROOT") or AQUI.parent)
RP = ADDON / "RP"
sys.path.insert(0, str(AQUI))
import anim_eval as ae
import lamina
from render_geo import rot_matrix as rm

ITEM, NOME = "fendas:goela_fornalha", "goela_fornalha"
# o meio da boca aberta no desenho (art/armas/goela_fornalha_frente.png): coluna e linha
PIXEL_BOCA = (4.0, 21.0)
EIXO, PUNHO_LINHA, PONTA = 28.0, 62, 20.5          # os mesmos números de gen_armas.ARMAS
PUNHO = np.array([-6.0, 14.0, 0.0])                # gen_armas.PUNHO
INCL = 64.0                                        # 90 - gen_armas.INCLINA
_u = PONTA / (PUNHO_LINHA + .5)
BOCA = PUNHO + np.array([0.0, (PUNHO_LINHA + .5 - PIXEL_BOCA[1]) * _u, (PIXEL_BOCA[0] - EIXO) * _u])
R = lambda r: rm(-r[0], r[1], -r[2])               # giro como está no arquivo

# a chama é o efeito `jato` (gen_vfx.py): 3 placas de 62 x 112, `tam` 0.98, giro de 220°/s; 8 baforadas, uma a cada 4 ticks
TAM = .98
LARG, COMP = 62 * TAM / .9375, 112 * TAM / .9375   # em px do modelo do jogador (desenhado em 0,9375)
TW, TH, GIRO = 72, 128, 220
N, INICIO, CADA, VIDA = 8, .5, .2, .45             # baforadas, a 1ª no tick 10, de 4 em 4, 9 ticks cada
COPIAS = 3                                         # quantas convivem
# 1ª pessoa: a chama vai da boca para um ponto abaixo da mira, mais fina, para não tapá-la
FP_ALVO = np.array([0.0, -3.0, 6.0]) * 16          # do olho: direita, cima, frente (blocos)
FP_LARG, FP_COMP = .36, .8

# ---------------- o corpo vira com o olhar ----------------
ENTRA, SAI = (.18, .45), (2.02, 2.42)
ON = "query.property('fendas:jorro')"
DITO = f"math.mod(query.property('fendas:jorro_y') - query.body_y_rotation + 900.0, 360.0) - 180.0"
ALVO = f"({ON} == 10 ? {DITO} : query.target_y_rotation)"


def peso(t):
    s = lambda a, b: (lambda x: x * x * (3 - 2 * x))(min(1.0, max(0.0, (t - a) / (b - a))))
    return s(*ENTRA) * (1 - s(*SAI))


def gira_corpo(A):
    feitos = []
    for nome in ("animation.fendas.a_bafo", "animation.fendas.a_bafo_saia"):
        if nome not in A: continue
        ossos = A[nome]["bones"]
        root = ossos.setdefault("root", {})
        tr = root.get("rotation", [0, 0, 0])
        if "target_y_rotation" in json.dumps(tr): continue
        L = float(A[nome]["animation_length"])
        novo = {}
        for i in range(int(round(L / .025)) + 1):
            t = round(min(L, i * .025), 3)
            v = [round(float(x), 2) for x in ae.track(tr, t)]
            w = round(peso(t), 4)
            if w: v[1] = f"v.is_first_person ? {v[1]} : ({v[1]} + {w} * {ALVO})"
            novo[str(float(t))] = v
        root["rotation"] = novo
        feitos.append(nome)
    return feitos


# ---------------- a boca por tick, para o servidor ----------------
def boca_no_clipe(anim, t):
    """(direita, cima, frente) em blocos, com o corpo de frente: a mesma conta do rastro da lâmina"""
    M, T = ae.world_tf("rightItem", lamina.pose_jogo(anim, t, False), {})
    return ae.to_rel(M @ (R((INCL, 0, 0)) @ (BOCA - PUNHO) + PUNHO) + T)


def boca_ts():
    A = json.loads((RP / "animations/fendas_player_acts.animation.json").read_text())["animations"]["animation.fendas.a_bafo"]
    assert "query." not in json.dumps(A), "rode `boca` antes de `pacote`"
    L = float(A["animation_length"])
    pontos = [[round(float(x), 3) for x in boca_no_clipe(A, min(L, i / 20))] for i in range(int(round(L * 20)) + 1)]
    (ADDON / "src/combat/goela_boca.ts").write_text(
        "// Gerado por scripts/gen_goela.py. Não editar.\n"
        "/** a boca do machado a cada tick do a_bafo, em (direita, cima, frente) blocos a partir dos pés, corpo de frente */\n"
        f"export const GOELA_BOCA: readonly number[][] = {json.dumps(pontos, separators=(',', ':'))};\n")
    print("boca:", len(pontos), "ticks")


# ---------------- a chama ----------------
r4 = lambda v: round(float(v), 4)


def osso(nome, pai, pivo, cubos=(), rot=None):
    b = {"name": nome, "pivot": [r4(v) for v in pivo]}
    if pai: b["parent"] = pai
    if rot: b["rotation"] = list(rot)
    if cubos: b["cubes"] = list(cubos)
    return b


def chama_geo(idg, esqueleto, larg, comp, mao="br_mao"):
    """`mao`: no attachable tem de se chamar `mao`, para a pose de 1ª pessoa da arma mover a chama junto"""
    base = [BOCA[0], BOCA[1], BOCA[2]]
    ossos = list(esqueleto) + [
        osso(mao, "rightItem", PUNHO), osso("br_arma", mao, PUNHO, rot=(INCL, 0, 0)),
        osso("br_boca", "br_arma", BOCA), osso("br_mira", "br_boca", BOCA), osso("br_deita", "br_mira", BOCA, rot=(90, 0, 0))]
    for i in range(COPIAS):
        ossos.append(osso(f"br_gira{i}", "br_deita", base))
        for j in range(3):
            c = {"origin": [r4(base[0] - larg / 2), r4(base[1]), r4(base[2])], "size": [r4(larg), r4(comp), 0], "uv": {"north": {"uv": [0, 0], "uv_size": [TW, TH]}}}
            ossos.append(osso(f"br_p{i}{j}", f"br_gira{i}", base, [c], rot=(0, j * 60, 0)))
    return {"format_version": "1.16.0", "minecraft:geometry": [{"description": {
        "identifier": idg, "texture_width": TW, "texture_height": TH, "visible_bounds_width": 34, "visible_bounds_height": 34, "visible_bounds_offset": [0, 1.5, 0]}, "bones": ossos}]}


def idade(i): return f"math.mod(variable.fendas_bf - {r4(INICIO + CADA * i)}, {r4(CADA * COPIAS)})"


def visivel(i):
    """a cópia i mostra as baforadas i, i+3, i+6..."""
    ini = f"(variable.fendas_bf - {r4(INICIO + CADA * i)})"
    return f"{ini} >= 0.0 && math.floor({ini} / {r4(CADA * COPIAS)}) * {COPIAS} + {i} < {N} && {idade(i)} < {VIDA}"


def quadro(i): return f"math.min(8, math.floor({idade(i)} * 20))"


def giros(): return {f"br_gira{i}": {"rotation": [0, f"{idade(i)} * {GIRO}", 0]} for i in range(COPIAS)}


def controladores(prefixo, cond, geo, tex, mat):
    return {f"controller.render.{prefixo}{i}": ({
        "arrays": {"textures": {"Array.q": [f"Texture.{tex}{k}" for k in range(9)]}}, "geometry": f"Geometry.{geo}",
        "materials": [{"*": f"Material.{mat}"}], "textures": [f"Array.q[{quadro(i)}]"], "ignore_lighting": True,
        "part_visibility": [{"*": True}] + [{f"br_p{k}*": False} for k in range(COPIAS) if k != i]}, f"{cond} && {visivel(i)}") for i in range(COPIAS)}


def grava(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=1) + "\n")


def rel(expr): return f"variable.fendas_bf = {expr} >= 9 ? (variable.fendas_bf ?? 0.0) + query.delta_time : 0.0;"


TEXTURAS = {f"fendas_bafo{k}": f"textures/entity/vfx/jato_{k}" for k in range(9)}


def camada_no_jogador():
    ep = RP / "entity/player.entity.json"
    ent = json.loads(ep.read_text()); D = ent["minecraft:client_entity"]["description"]
    geo = "geometry.fendas.bafo"
    esq = [osso("root", None, [0, 0, 0]), osso("waist", "root", [0, 12, 0]), osso("body", "waist", [0, 24, 0]),
           osso("rightArm", "body", [-5, 22, 0]), osso("rightItem", "rightArm", [-6, 15, 1])]
    grava(RP / "models/entity/camadas/bafo.geo.json", chama_geo(geo, esq, LARG, COMP))
    D["geometry"]["fendas_bafo"] = geo
    D["materials"]["fendas_bafo"] = "entity_emissive_alpha"
    D["textures"].update(TEXTURAS)
    cond = (f"!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && !query.is_invisible && query.is_alive && "
            f"(query.property('fendas:forma') == 0 || query.property('fendas:forma') == 2 || query.property('fendas:forma') == 4) && "
            f"query.is_item_name_any('slot.weapon.mainhand', 0, '{ITEM}') && {ON} >= 9")
    rcs = controladores("fendas_bafo", cond, "fendas_bafo", "fendas_bafo", "fendas_bafo")
    grava(RP / "render_controllers/fendas_bafo.rc.json", {"format_version": "1.10.0", "render_controllers": {k: v[0] for k, v in rcs.items()}})
    D["render_controllers"] = [r for r in D["render_controllers"] if not (isinstance(r, dict) and next(iter(r)) in rcs)] + [{k: v[1]} for k, v in rcs.items()]
    # horizontal como o dano e como o efeito de antes; `relative_to entity`: os giros do braço e do machado não a desviam
    grava(RP / "animations/fendas_bafo.animation.json", {"format_version": "1.8.0", "animations": {"animation.fendas.camada_bafo": {"loop": True, "bones": {
        "br_mira": {"relative_to": {"rotation": "entity"}, "rotation": [0, ALVO, 0]}, **giros()}}}})
    D["animations"]["fendas_bafo"] = "animation.fendas.camada_bafo"
    anima = [a for a in D["scripts"]["animate"] if not (isinstance(a, dict) and "fendas_bafo" in a)]
    D["scripts"]["animate"] = anima + [{"fendas_bafo": f"!variable.is_first_person && {ON} >= 9"}]
    pre = [x for x in D["scripts"].get("pre_animation", []) if "fendas_bf " not in x]
    D["scripts"]["pre_animation"] = pre + [rel(ON)]
    ep.write_text(json.dumps(ent, indent=1))


# ---- 1ª pessoa: a arma é desenhada pelo attachable, com o braço na pose do jogo (a mesma de confere_1a_pessoa.py)
BRACO_ROT, BRACO_POS = (95, -45, 115), (13.5, -10, 12)
ESQ_FP = [("root", None, (0, 0, 0)), ("waist", "root", (0, 12, 0)), ("body", "waist", (0, 24, 0)), ("rightArm", "body", (-5, 22, 0)), ("rightItem", "rightArm", (-6, 15, 1))]


def mao_fp(clipe, t, parada):
    """matriz e deslocamento do osso br_arma em 1ª pessoa no instante t do clipe; `parada` = a animação `primeira` da arma"""
    M, T = np.eye(3), np.zeros(3)
    ossos = {k.lower(): v for k, v in clipe.items()}

    def canal(c, padrao):
        if c is None: return np.array(padrao, float)
        if isinstance(c, (int, float)): return np.array([c] * 3, float)
        return np.array(ae.track(c, t), float)

    def junta(piv, rot, pos, esc):
        nonlocal M, T
        L = R(rot) * esc
        T = M @ (piv - L @ piv + pos) + T
        M = M @ L

    for nome, _, piv in ESQ_FP:
        base_r, base_p = {"rightArm": (BRACO_ROT, BRACO_POS), "rightItem": ((0, 0, 0), (0, 0, -1))}.get(nome, ((0, 0, 0), (0, 0, 0)))
        c = ossos.get(nome.lower(), {})
        junta(np.array(piv, float), np.array(base_r) + canal(c.get("rotation"), (0, 0, 0)), np.array(base_p) + canal(c.get("position"), (0, 0, 0)), np.ones(3))
    junta(PUNHO, canal(parada.get("rotation"), (0, 0, 0)), canal(parada.get("position"), (0, 0, 0)), canal(parada.get("scale", 1), (1, 1, 1)))
    junta(PUNHO, (INCL, 0, 0), np.zeros(3), np.ones(3))
    return M, T


def mira_fp(M, T):
    """o giro (x, y, 0) do br_mira que leva a chama da boca ao ponto FP_ALVO"""
    from confere_1a_pessoa import CAM
    d = CAM + FP_ALVO - (M @ BOCA + T)
    U, _, V = np.linalg.svd(M)
    l = (U @ V).T @ (d / np.linalg.norm(d))
    return [round(math.degrees(math.asin(max(-1, min(1, -l[1])))), 2), round(math.degrees(math.atan2(-l[0], -l[2])), 2), 0]


def primeira_pessoa():
    ap = RP / f"attachables/{NOME}.json"
    a = json.loads(ap.read_text()); d = a["minecraft:attachable"]["description"]
    A = json.loads((RP / "animations/fendas_player_acts.animation.json").read_text())["animations"]["animation.fendas.a_bafo"]
    # o root do clipe já tem a fórmula do olhar: em 1ª pessoa vale o número de antes dela
    import re
    bones = json.loads(re.sub(r'"v\.is_first_person \? (-?[\d.]+) : [^"]*"', r"\1", json.dumps(A["bones"])))
    parada = json.loads((RP / "animations/fendas_arma.animation.json").read_text())["animations"][d["animations"]["primeira"]]["bones"]["mao"]
    L = float(A["animation_length"])
    quadros = {}
    for i in range(int(round(L / .05)) + 1):
        t = round(min(L, i * .05), 3)
        quadros[str(float(t))] = mira_fp(*mao_fp(bones, t, parada))
    geo = "geometry.fendas.bafo_1p"
    esq = [osso("rightArm", None, [-5, 22, 0]), osso("rightItem", "rightArm", [-6, 15, 1])]
    grava(RP / "models/entity/fendas_bafo_1p.geo.json", chama_geo(geo, esq, LARG * FP_LARG, COMP * FP_COMP, "mao"))
    grava(RP / "animations/fendas_bafo_1p.animation.json", {"format_version": "1.8.0", "animations": {"animation.fendas.bafo_1p": {
        "loop": True, "animation_length": L, "anim_time_update": "variable.fendas_bf", "bones": {"br_mira": {"rotation": quadros}, **giros()}}}})
    d["materials"]["bafo"] = "entity_emissive_alpha"
    d["geometry"]["bafo"] = geo
    d["textures"].update(TEXTURAS)
    d["animations"]["bafo"] = "animation.fendas.bafo_1p"
    dono = "c.owning_entity -> q.property('fendas:jorro')"
    cond = f"context.is_first_person == 1.0 && context.item_slot == 'main_hand' && ({dono}) >= 9"
    s = d["scripts"]
    s["pre_animation"] = [x for x in s.get("pre_animation", []) if "fendas_bf " not in x] + [rel(f"({dono})")]
    s["animate"] = [x for x in s["animate"] if not (isinstance(x, dict) and "bafo" in x)] + [{"bafo": cond}]
    rcs = controladores("fendas_bafo_1p", cond, "bafo", "fendas_bafo", "bafo")
    grava(RP / "render_controllers/fendas_bafo_1p.rc.json", {"format_version": "1.10.0", "render_controllers": {k: v[0] for k, v in rcs.items()}})
    d["render_controllers"] = [r for r in d["render_controllers"] if not (isinstance(r, dict) and next(iter(r)) in rcs)] + [{k: v[1]} for k, v in rcs.items()]
    grava(ap, a)


def pacote():
    feitos = []
    for f in ("fendas_player_acts.animation.json", "fendas_player_saia.animation.json"):
        p = RP / "animations" / f
        if not p.exists(): continue
        bruto = p.read_text()
        doc = json.loads(bruto); n = gira_corpo(doc["animations"])
        if n:
            p.write_text(json.dumps(doc, indent=1) if bruto.startswith("{\n") else json.dumps(doc, separators=(",", ":")) + "\n")
            feitos += n
    camada_no_jogador()
    primeira_pessoa()
    print("goela: corpo gira em", len(feitos), "clipes; chama no jogador e no attachable")


if __name__ == "__main__":
    {"boca": boca_ts, "pacote": pacote}[sys.argv[1]]()
