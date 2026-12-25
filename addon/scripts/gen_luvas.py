#!/usr/bin/python3
"""Luvas de combate (0.13.48): art/armas/{luvas,luvas_pistao}.py. No corpo, o JOGADOR as desenha (como armaduras e cabelos), e por isso
o próprio golpe move os dedos: a geometria é o punho fechado, uma animação constante abre a mão, e cada soco desconta essa abertura.
Em 1ª pessoa quem aparece é o attachable do item: a mão direita presa ao rightItem e a esquerda ao rightArm, e o soco vem do próprio
clipe do jogador (canais de 1ª pessoa do rightArm e do rightItem). Os ossos do attachable levam o prefixo `luva1`: osso com o mesmo nome
de um do jogador segue o do jogador, e as luvas sumiam da 1ª pessoa (0.15.9). Roda no build.sh DEPOIS de gen_cabelos.py."""
import json, math, re, sys
from pathlib import Path
import numpy as np
from PIL import Image

ADDON = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ADDON.parent / "art/armaduras"), str(ADDON.parent / "art/armas"), str(ADDON / "scripts")]
import kit, luvas, luvas_pistao
from confere_1a_pessoa import canal
from gen_armaduras import w
from render_geo import rot_matrix as rm

RP = ADDON / "RP"
IDS = [*(f"luvas_{m}" for m in luvas.MATERIAL), "luvas_pistao"]
METAL = {"madeira": (0, 225), "pedra": (0, 205), "cobre": (150, 115), "ferro": (150, 110), "ouro": (200, 80), "diamante": (60, 50), "netherite": (130, 110), "pistao": (150, 110)}
ABRE = {"d1": -4, "d2": -26, "d3": -44, "pol": -10}   # graus em que a mão relaxada abre cada fileira
PAI = {"d1": None, "d2": "d1", "d3": "d2", "pol": None, "eng": None}
C = np.array([-6.1, 12.0, 0.0])                       # meio da mão direita, a âncora da 1ª pessoa
R = lambda r: rm(-r[0], r[1], -r[2])
PUNHO1 = {"r": ((8.8, 16.0, 17.0), (-.35, .65, .68), (-.55, .6, -.58)), "l": ((-10.8, 16.0, 17.0), (.35, .65, .68), (.55, .6, -.58))}
ESCALA1 = .8
SEMI = .15                                            # quanto o punho já está fechado na guarda em 1ª pessoa
SOCO1 = {"r": np.array([-4.0, 3.0, 7.0]), "l": np.array([4.6, 3.0, 7.0])}   # para onde a mão vai no golpe inteiro, em 1ª pessoa
ALCANCE = 5.0                                         # px que a mão anda para a frente na 3ª pessoa para o soco inteiro em 1ª


def carrega(i):
    A = kit.Armadura(i); luvas_pistao.monta(A) if i == "luvas_pistao" else luvas.monta(A, i[6:]); return A, (luvas_pistao if i == "luvas_pistao" else luvas).JUNTAS


def cubo(c, q):
    o = {"origin": [round(v, 3) for v in c["de"]], "size": [round(b - a, 3) for a, b in zip(c["de"], c["ate"])], "uv": kit._para_o_jogo(q)}
    if c["giro"]:
        o["rotation"] = [c["giro"][0], -c["giro"][1], -c["giro"][2]]; o["pivot"] = c["pivo"] or [round((a + b) / 2, 3) for a, b in zip(c["de"], c["ate"])]
    return o


def ossos(A, uv, J, primeira=False):
    base = [{"name": n, "pivot": p, **({"parent": q} if q else {})} for n, (q, p) in kit.OSSOS.items() if n in ("root", "waist", "body", "rightArm", "leftArm")]
    if primeira: base = [b for b in base if b["name"] != "leftArm"] + [{"name": "rightItem", "parent": "rightArm", "pivot": [-6, 15, 1]}]
    for lado, osso, s in (("r", "rightArm", 1), ("l", "leftArm", -1)):
        pai = osso
        if primeira:
            pai = f"luva1_{lado}"; base.append({"name": pai, "parent": "rightItem" if lado == "r" else "rightArm", "pivot": [s * C[0], C[1], C[2]]})
        nome = lambda n: f"luva1_{n}_{lado}" if primeira else (f"luva_{lado}" if n == "mao" else f"luva_{n}_{lado}")
        fixos = [cubo(c, q) for c, q in zip(A.cubos, uv) if c["osso"] == osso and not c.get("parte")]
        base.append({"name": nome("mao"), "parent": pai, "pivot": [s * -5, 22, 0], "cubes": fixos})
        if primeira:   # o antebraço segue até sair da tela: no soco a luva sozinha parecia solta no ar
            i = max((i for i, c in enumerate(A.cubos) if c["osso"] == "rightArm"), key=lambda i: ("couro" in A.cubos[i]["tinta"].__name__, -i))   # o couro do pulso
            x = sorted((s * C[0] - 1.8, s * C[0] + 1.8))
            base[-1]["cubes"].append(cubo({"de": [x[0], 18.6, -1.8], "ate": [x[1], 32.0, 1.8], "giro": None}, uv[i]))
        for n, (x, y, z) in J.items():
            base.append({"name": nome(n), "parent": nome(PAI[n] or "mao"), "pivot": [round(s * x, 3), y, z],
                         "cubes": [cubo(c, q) for c, q in zip(A.cubos, uv) if c["osso"] == osso and c.get("parte") == n]})
    return base


def geo(ident, bones, lado):
    return {"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": ident, "texture_width": lado, "texture_height": lado, "visible_bounds_width": 5,
            "visible_bounds_height": 5, "visible_bounds_offset": [0, 1.5, 0]}, "bones": bones}]}


def pose1(lado):
    """posição e giro do osso luva1_<lado> na pose de 1ª pessoa do jogo (mesma conta de gen_armas.primeira)"""
    s = 1 if lado == "r" else -1; alvo, dedos, costas = (np.array(v, float) for v in PUNHO1[lado])
    M, piv = BRACO, np.array([-5., 22, 0]); T = piv - M @ piv + np.array([13.5, -10, 12])
    if lado == "r": T += M @ np.array([0, 0, -1.])       # só a direita passa pelo rightItem, que a pose recua 1 px
    dedos /= np.linalg.norm(dedos); costas -= dedos * (costas @ dedos); costas /= np.linalg.norm(costas)
    a, b = np.array([0, -1., 0]), np.array([0, 0, -1.])
    Q = M.T @ np.column_stack([dedos, costas, np.cross(dedos, costas)]) @ np.column_stack([a, b, np.cross(a, b)]).T
    ry = math.asin(max(-1, min(1, -Q[2, 0]))); rx = math.atan2(Q[2, 1], Q[2, 2]); rz = math.atan2(Q[1, 0], Q[0, 0])
    rot = [-math.degrees(rx), math.degrees(ry), -math.degrees(rz)]; assert np.allclose(R(rot), Q, atol=1e-6)
    return {"position": [round(float(v), 2) for v in M.T @ (alvo - T) - C * [s, 1, 1]], "rotation": [round(float(v), 2) for v in rot], "scale": ESCALA1}


BRACO = R((95, -45, 115))                             # rightArm na pose de 1ª pessoa de mão vazia


def _frente(clipe, t, lado):
    """onde está a mão na 3ª pessoa (tronco e braço; a raiz leva as duas juntas e não conta)"""
    s, M, T = 1 if lado == "r" else -1, np.eye(3), np.zeros(3)
    for n, piv in (("body", (0, 24, 0)), ("rightArm" if s > 0 else "leftArm", (-5 * s, 22, 0))):
        b, v = clipe["bones"].get(n, {}), {"variable.is_first_person": 0.0}
        r, p, piv = R(canal(b.get("rotation"), t, v, (0, 0, 0))), canal(b.get("position"), t, v, (0, 0, 0)), np.array(piv, float)
        M, T = M @ r, M @ (piv - r @ piv + p) + T
    return M @ np.array([-6 * s, 12, 0]) + T


def _em_1a(x, fp):
    """'na 1ª pessoa vale fp, nas outras o que já estava' (aceita canal já embrulhado)"""
    m = re.fullmatch(r"v\.is_first_person \? [-\d.]+ : \((.*)\)", str(x))
    return f"v.is_first_person ? {round(float(fp), 2) + 0.0} : ({m[1] if m else x})"


def _chave(q, fp):
    if isinstance(q, dict): return {k: (_chave(x, fp) if k in ("pre", "post") else x) for k, x in q.items()}
    return [_em_1a(x, f) for x, f in zip(q if isinstance(q, list) else [q] * 3, fp)]


def primeira_pessoa(clipe, guarda):
    """o soco em 1ª pessoa, no ritmo do próprio clipe: cada mão avança o quanto avança na 3ª. A esquerda é filha do rightArm e a
    direita do rightItem, então o rightArm leva a esquerda e o rightItem desconta isso e leva a direita. O resto fica parado"""
    B = clipe["bones"]
    for n in ("root", "waist", "body", "leftArm", "rightArm", "rightItem"):
        for k, c in list(B.get(n, {}).items()):
            if k in ("rotation", "position"):
                B[n][k] = {t: _chave(q, (0, 0, 0)) for t, q in c.items()} if isinstance(c, dict) else _chave(c, (0, 0, 0))
    base = {n: json.loads(json.dumps(B.get(n, {}))) for n in ("rightArm", "rightItem")}
    tempos = sorted({t for n in ("rightArm", "leftArm", "body") for c in B.get(n, {}).values() if isinstance(c, dict) for t in c}, key=float)
    saida = {"rightArm": {}, "rightItem": {}}
    for t in tempos:
        d = {}
        for lado in "rl":
            sobe = _frente(clipe, float(t), lado) - guarda[lado]
            e = float(np.clip(-sobe[2] / ALCANCE, -.35, 1))
            d[lado] = SOCO1[lado] * e + [0, 3 * float(np.clip((sobe[1] - 8) / 8, 0, 1)), 0]
        for n, fp in (("rightArm", d["l"]), ("rightItem", BRACO.T @ (d["r"] - d["l"]))):
            c = base[n].get("position")
            antes = canal(c, float(t), {"variable.is_first_person": 0.0}, (0, 0, 0)) if c is not None else np.zeros(3)
            v = c.get(t) if isinstance(c, dict) else None
            q = _chave(v if v is not None else [round(float(x), 3) for x in antes], fp)
            saida[n][t] = q
    for n, c in saida.items():
        if c: B.setdefault(n, {})["position"] = c


def fecha(f):
    """desconto da abertura: f = 0 mão relaxada, 1 punho cerrado"""
    return {n: [round(-a * f, 1), 0, 0] for n, a in ABRE.items()}


def cerra(A, guarda):
    """grava o punho em cada soco: já meio fechado na guarda, cerrado antes do impacto, solto só no fim"""
    imp = {k: int(v) for k, v in re.findall(r"(\w+): (\d+)", re.search(r"IMPACTO: Record<string, number> = \{(.*?)\};", (ADDON / "src/combat/golpes.ts").read_text(), re.S)[1])}
    n = 0
    for nome, clipe in A.items():
        m = re.fullmatch(r"animation\.fendas\.((?:hold_)?gl_\w+?|arte_(?:rajada|uppercut|tremor|agarra|ossos))((?:_hit)?(?:_saia)?)", nome)
        if not m: continue
        ac, L = m[1], float(clipe["animation_length"])
        if ac == "hold_gl_descanso": continue
        if ac == "hold_gl_guard": q = [(0, .6), (L, .6)]
        elif clipe.get("loop") is True or "_hit" in m[2]: q = [(0, 1), (L, 1)] if clipe.get("loop") is True else [(0, 1), (L * .7, 1), (L, .6)]
        elif ac == "arte_agarra": q = [(0, .6), (.12, 0), (.33, 0), (.4, 1), (.98, 1), (1.08, 0), (L, .6)]     # abre para pegar e para soltar
        elif ac == "gl_pistao": q = [(0, .6), (.25, 0), (.85, 1), (1.4, 1), (L, .6)]
        else: q = [(0, .6), (max(.04, imp.get(ac, 5) / 20 * .6), 1), (L * .72, 1), (L, .6)]
        for lado in "rl":
            for o in ABRE:
                atraso = {"d1": .0, "d2": .1, "d3": .2, "pol": .3}[o] if ac == "gl_pistao" else 0
                clipe["bones"][f"luva_{o}_{lado}"] = {"rotation": {f"{min(L, t + (atraso if .2 < t < 1 else 0)):.2f}": fecha(f)[o] for t, f in q}}
        if ac == "gl_pistao": clipe["bones"]["luva_eng_r"] = {"rotation": {"0.00": [0, 0, 0], "0.25": [0, 0, 0], "0.90": [0, 0, 400], "1.08": [0, 0, 520], "1.15": [0, 0, 160], f"{L:.2f}": [0, 0, 0]}}
        if not ac.startswith("hold_"): primeira_pessoa(clipe, guarda)    # as posturas já ficam paradas em 1ª pessoa
        n += 1
    return n


def main():
    ep = RP / "entity/player.entity.json"; ent = json.loads(ep.read_text()); D = ent["minecraft:client_entity"]["description"]
    T = RP / "textures/entity/luvas"; T.mkdir(parents=True, exist_ok=True)
    com = lambda i: f"query.is_item_name_any('slot.weapon.mainhand', 0, 'fendas:{i}')"
    ver = "!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && !query.is_invisible"
    rcs, i = {}, None
    for i in IDS:
        A, J = carrega(i); cor, luz, uv, lado = A.atlas(); m, asp = METAL[i[6:]]
        w(RP / f"models/entity/luvas/{i}.geo.json", geo(f"geometry.fendas.{i}", ossos(A, uv, J), lado))
        w(RP / f"models/entity/luvas/{i}_1.geo.json", geo(f"geometry.fendas.{i}_1", ossos(A, uv, J, True), lado))
        cor.save(T / f"{i}.png"); a, l = np.asarray(cor), np.asarray(luz); mer = np.zeros((*a.shape[:2], 3), np.uint8)
        couro = (a[..., 0].astype(int) - a[..., 2] > 30) & (i not in ("luvas_ouro", "luvas_cobre", "luvas_pistao", "luvas_madeira"))
        mer[...] = (m, 0, asp); mer[couro] = (0, 0, 215); mer[l[..., 3] > 0] = (0, 230, 90); mer[a[..., 3] == 0] = 0
        Image.fromarray(mer).save(T / f"{i}_mer.png"); w(T / f"{i}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": i, "metalness_emissive_roughness": f"{i}_mer"}})
        D["geometry"][i] = f"geometry.fendas.{i}"; D["textures"][f"fendas_{i}"] = f"textures/entity/luvas/{i}"
        mats, tex, rc1 = {"default": "entity_alphatest", "enchanted": "entity_alphatest_glint"}, {"default": f"textures/entity/luvas/{i}", "enchanted": "textures/misc/enchanted_item_glint"}, ["controller.render.item_default"]
        rcs[f"controller.render.{i}"] = {"geometry": f"Geometry.{i}", "materials": [{"*": "Material.default"}], "textures": [f"Texture.fendas_{i}"]}
        D["render_controllers"].append({f"controller.render.{i}": f"{ver} && {com(i)}"})
        if l[..., 3].any():
            luz.save(T / f"{i}_glow.png"); D["textures"][f"fendas_{i}_glow"] = f"textures/entity/luvas/{i}_glow"; D["materials"].setdefault("fendas_luva_luz", "entity_emissive_alpha")
            rcs[f"controller.render.{i}_luz"] = {"geometry": f"Geometry.{i}", "materials": [{"*": "Material.fendas_luva_luz"}], "textures": [f"Texture.fendas_{i}_glow"]}
            D["render_controllers"].append({f"controller.render.{i}_luz": f"{ver} && {com(i)}"})
            mats["glow"], tex["glow"] = "entity_emissive_alpha", f"textures/entity/luvas/{i}_glow"; rc1.append("controller.render.fendas_arma_glow")
        w(RP / f"attachables/{i}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": {"identifier": f"fendas:{i}", "materials": mats, "textures": tex,
            "geometry": {"default": f"geometry.fendas.{i}_1"}, "animations": {"primeira": "animation.fendas_luva.primeira", "corpo": "animation.fendas_luva.corpo"},
            "scripts": {"initialize": ["v.fendas_punho = 0.0;"],
            # o punho cerra no golpe (balanço do braço) e solta devagar
            "pre_animation": ["v.fendas_punho = (v.attack_time ?? 0.0) > 0.0 ? 1.0 : math.max(0.0, v.fendas_punho - q.delta_time * 3.0);"],
            "animate": [{"primeira": "context.is_first_person == 1.0"}, {"corpo": "context.is_first_person == 0.0"}]}, "render_controllers": rc1}}})
        # ícone: a mão direita, 3/4
        s = {**geo("x", [b for b in ossos(A, uv, J) if not b["name"].endswith("_l")], lado)}
        v = kit.previa([(s, cor)], vistas=(-28,), alto=256, inclina=12, fundo=(255, 0, 255), centro=13, vao=16).convert("RGBA"); v.putdata([(0, 0, 0, 0) if q[:3] == (255, 0, 255) else q for q in v.getdata()]); v = v.crop(v.getbbox())
        f = 30 / max(v.size); v = v.resize((max(1, round(v.width * f)), max(1, round(v.height * f))), Image.BOX); v.putalpha(v.getchannel("A").point(lambda q: 255 if q > 120 else 0))
        o = Image.new("RGBA", (32, 32)); o.paste(v, ((32 - v.width) // 2, (32 - v.height) // 2)); o.save(RP / f"textures/items/{i}.png")
    w(RP / "render_controllers/fendas_luvas.rc.json", {"format_version": "1.10.0", "render_controllers": rcs})
    abre = {f"luva_{o}_{s}": {"rotation": [a, 0, 0]} for o, a in ABRE.items() for s in "rl"}
    w(RP / "animations/fendas_luvas.animation.json", {"format_version": "1.8.0", "animations": {
        "animation.fendas.luva_mao": {"loop": True, "bones": abre},
        "animation.fendas_luva.primeira": {"loop": True, "bones": {
            **{f"luva1_{s}": pose1(s) for s in "rl"},
            **{f"luva1_{o}_{s}": {"rotation": [f"{round(a * (1 - SEMI), 1)} * (1.0 - v.fendas_punho)", 0, 0]} for o, a in ABRE.items() for s in "rl"}}},
        "animation.fendas_luva.corpo": {"loop": True, "bones": {f"luva1_{s}": {"scale": 0.0} for s in "rl"}}}})
    D["animations"]["fendas_luva_mao"] = "animation.fendas.luva_mao"
    D["scripts"]["animate"].append({"fendas_luva_mao": "!variable.is_first_person && query.is_item_name_any('slot.weapon.mainhand', 0, " + ", ".join(f"'fendas:{x}'" for x in IDS) + ")"})
    n = 0
    g = json.loads((RP / "animations/fendas_player_acts.animation.json").read_text())["animations"]["animation.fendas.hold_gl_guard"]
    guarda = {lado: _frente(g, 0.0, lado) for lado in "rl"}                      # os clipes de saia moram em outro arquivo
    for f in sorted((RP / "animations").glob("fendas_player*.animation.json")):
        d = json.loads(f.read_text()); k = cerra(d["animations"], guarda); n += k
        if k: f.write_text(json.dumps(d, indent=1))
    ep.write_text(json.dumps(ent, indent=1)); print("luvas:", len(IDS), "modelos,", n, "clipes com o punho")


if __name__ == "__main__":
    main()
