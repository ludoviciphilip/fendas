#!/usr/bin/python3
"""Luvas de combate (0.13.48): art/armas/{luvas,luvas_pistao}.py. No corpo, o JOGADOR as desenha (como armaduras e cabelos), e por isso
o próprio golpe move os dedos: a geometria é o punho fechado, uma animação constante abre a mão, e cada soco desconta essa abertura.
Em 1ª pessoa quem aparece é o attachable do item, com as duas mãos presas ao item. Roda no build.sh DEPOIS de gen_cabelos.py."""
import json, math, re, sys
from pathlib import Path
import numpy as np
from PIL import Image

ADDON = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ADDON.parent / "art/armaduras"), str(ADDON.parent / "art/armas"), str(ADDON / "scripts")]
import kit, luvas, luvas_pistao
from gen_armaduras import w
from render_geo import rot_matrix as rm

RP = ADDON / "RP"
IDS = [*(f"luvas_{m}" for m in luvas.MATERIAL), "luvas_pistao"]
METAL = {"madeira": (0, 225), "pedra": (0, 205), "cobre": (150, 115), "ferro": (150, 110), "ouro": (200, 80), "diamante": (60, 50), "netherite": (130, 110), "pistao": (150, 110)}
ABRE = {"d1": -4, "d2": -26, "d3": -44, "pol": -10}   # graus em que a mão relaxada abre cada fileira
PAI = {"d1": None, "d2": "d1", "d3": "d2", "pol": None, "eng": None}
C = np.array([-6.1, 12.0, 0.0])                       # meio da mão direita, a âncora da 1ª pessoa
R = lambda r: rm(-r[0], r[1], -r[2])
PUNHO1 = {"r": ((7.4, 14.6, 17.5), (-.34, .3, .9), (.15, .95, -.3)), "l": ((-7.6, 13.6, 18.5), (.34, .34, .88), (-.15, .95, -.3))}
ESCALA1 = .8


def carrega(i):
    A = kit.Armadura(i); luvas_pistao.monta(A) if i == "luvas_pistao" else luvas.monta(A, i[6:]); return A, (luvas_pistao if i == "luvas_pistao" else luvas).JUNTAS


def cubo(c, q):
    o = {"origin": [round(v, 3) for v in c["de"]], "size": [round(b - a, 3) for a, b in zip(c["de"], c["ate"])], "uv": kit._para_o_jogo(q)}
    if c["giro"]:
        o["rotation"] = [c["giro"][0], -c["giro"][1], -c["giro"][2]]; o["pivot"] = c["pivo"] or [round((a + b) / 2, 3) for a, b in zip(c["de"], c["ate"])]
    return o


def ossos(A, uv, J, primeira=False):
    base = [{"name": n, "pivot": p, **({"parent": q} if q else {})} for n, (q, p) in kit.OSSOS.items() if n in ("root", "waist", "body", "rightArm", "leftArm")]
    if primeira: base.append({"name": "rightItem", "parent": "rightArm", "pivot": [-6, 15, 1]})
    for lado, osso, s in (("r", "rightArm", 1), ("l", "leftArm", -1)):
        pai = osso
        if primeira:
            pai = f"luva1_{lado}"; base.append({"name": pai, "parent": "rightItem", "pivot": [s * C[0], C[1], C[2]]})
        fixos = [cubo(c, q) for c, q in zip(A.cubos, uv) if c["osso"] == osso and not c.get("parte")]
        base.append({"name": f"luva_{lado}", "parent": pai, "pivot": [s * -5, 22, 0], "cubes": fixos})
        for n, (x, y, z) in J.items():
            base.append({"name": f"luva_{n}_{lado}", "parent": f"luva_{PAI[n]}_{lado}" if PAI[n] else f"luva_{lado}", "pivot": [round(s * x, 3), y, z],
                         "cubes": [cubo(c, q) for c, q in zip(A.cubos, uv) if c["osso"] == osso and c.get("parte") == n]})
    return base


def geo(ident, bones, lado):
    return {"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": ident, "texture_width": lado, "texture_height": lado, "visible_bounds_width": 5,
            "visible_bounds_height": 5, "visible_bounds_offset": [0, 1.5, 0]}, "bones": bones}]}


def pose1(lado):
    """posição e giro do osso luva1_<lado> na pose de 1ª pessoa do jogo (mesma conta de gen_armas.primeira)"""
    s = 1 if lado == "r" else -1; alvo, dedos, costas = (np.array(v, float) for v in PUNHO1[lado])
    M, piv = R((95, -45, 115)), np.array([-5., 22, 0]); T = piv - M @ piv + np.array([13.5, -10, 12]) + M @ np.array([0, 0, -1.])
    dedos /= np.linalg.norm(dedos); costas -= dedos * (costas @ dedos); costas /= np.linalg.norm(costas)
    a, b = np.array([0, -1., 0]), np.array([0, 0, -1.])
    Q = M.T @ np.column_stack([dedos, costas, np.cross(dedos, costas)]) @ np.column_stack([a, b, np.cross(a, b)]).T
    ry = math.asin(max(-1, min(1, -Q[2, 0]))); rx = math.atan2(Q[2, 1], Q[2, 2]); rz = math.atan2(Q[1, 0], Q[0, 0])
    rot = [-math.degrees(rx), math.degrees(ry), -math.degrees(rz)]; assert np.allclose(R(rot), Q, atol=1e-6)
    return {"position": [round(float(v), 2) for v in M.T @ (alvo - T) - C * [s, 1, 1]], "rotation": [round(float(v), 2) for v in rot], "scale": ESCALA1}


def fecha(f):
    """desconto da abertura: f = 0 mão relaxada, 1 punho cerrado"""
    return {n: [round(-a * f, 1), 0, 0] for n, a in ABRE.items()}


def cerra(A):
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
            "scripts": {"animate": [{"primeira": "context.is_first_person == 1.0"}, {"corpo": "context.is_first_person == 0.0"}]}, "render_controllers": rc1}}})
        # ícone: a mão direita, 3/4
        s = {**geo("x", [b for b in ossos(A, uv, J) if not b["name"].endswith("_l")], lado)}
        v = kit.previa([(s, cor)], vistas=(-28,), alto=256, inclina=12, fundo=(255, 0, 255), centro=13, vao=16).convert("RGBA"); v.putdata([(0, 0, 0, 0) if q[:3] == (255, 0, 255) else q for q in v.getdata()]); v = v.crop(v.getbbox())
        f = 30 / max(v.size); v = v.resize((max(1, round(v.width * f)), max(1, round(v.height * f))), Image.BOX); v.putalpha(v.getchannel("A").point(lambda q: 255 if q > 120 else 0))
        o = Image.new("RGBA", (32, 32)); o.paste(v, ((32 - v.width) // 2, (32 - v.height) // 2)); o.save(RP / f"textures/items/{i}.png")
    w(RP / "render_controllers/fendas_luvas.rc.json", {"format_version": "1.10.0", "render_controllers": rcs})
    abre = {f"luva_{o}_{s}": {"rotation": [a, 0, 0]} for o, a in ABRE.items() for s in "rl"}
    w(RP / "animations/fendas_luvas.animation.json", {"format_version": "1.8.0", "animations": {
        "animation.fendas.luva_mao": {"loop": True, "bones": abre},
        "animation.fendas_luva.primeira": {"loop": True, "bones": {f"luva1_{s}": pose1(s) for s in "rl"}},
        "animation.fendas_luva.corpo": {"loop": True, "bones": {f"luva1_{s}": {"scale": 0.0} for s in "rl"}}}})
    D["animations"]["fendas_luva_mao"] = "animation.fendas.luva_mao"
    D["scripts"]["animate"].append({"fendas_luva_mao": "!variable.is_first_person && query.is_item_name_any('slot.weapon.mainhand', 0, " + ", ".join(f"'fendas:{x}'" for x in IDS) + ")"})
    n = 0
    for f in sorted((RP / "animations").glob("fendas_player*.animation.json")):
        d = json.loads(f.read_text()); k = cerra(d["animations"]); n += k
        if k: f.write_text(json.dumps(d, indent=1))
    ep.write_text(json.dumps(ent, indent=1)); print("luvas:", len(IDS), "modelos,", n, "clipes com o punho")


if __name__ == "__main__":
    main()
