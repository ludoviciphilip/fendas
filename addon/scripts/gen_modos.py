#!/usr/bin/python3
"""Rainha da Lua: as três luas do traje e a Lua atrás dela. Roda no build.sh DEPOIS de gen_cabelos.py.

`fendas:lua` (só lida; quem escreve são as regras): 4 = Radiante, 5 = Radiante em cristal, 6 = Sangue; 0 = Radiante sem lua.
Peles: cada variante é um modelo de art/armaduras com o mesmo esqueleto, posto no fim das listas dos render controllers das
armaduras; o índice sai de fendas:arm_<peça> e fendas:lua. Lua: camada do jogador presa ao tronco, nunca em 1ª pessoa; grande,
acima e em volta do leque. Vista de trás (a câmera do próprio jogador) vira um disco translúcido menor e mais baixo, que deixa a
mira livre. Em noite de lua cheia o halo abre mais (lido no aparelho, sem propriedade nova)."""
import json, math, sys, warnings
from pathlib import Path
from PIL import Image

ADDON = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ADDON.parent / "art/armaduras"), str(ADDON.parent / "art/cabelos"), str(ADDON / "scripts")]
import kit
from gen_armaduras import NUMEROS, PECAS, acende, icone, w
from gen_cabelos import ABERTOS, alarga

warnings.filterwarnings("ignore", category=DeprecationWarning)
RP = ADDON / "RP"
L = "query.property('fendas:lua')"
# conjunto base -> {valor de fendas:lua: modelo}
PELES = {"rainha_lua_f": {5: "rainha_lua_cristal_f", 6: "rainha_lua_sangue_f"}, "rainha_lua": {5: "rainha_lua_cristal", 6: "rainha_lua_sangue"}}
ICONES = ("rainha_lua", "rainha_lua_f")          # os ícones do conjunto saem do desenho aprovado (o vestido)


def peles(ent, D):
    rp = RP / "render_controllers/fendas_armaduras.rc.json"; rc = json.loads(rp.read_text()); R = rc["render_controllers"]
    tdir = RP / "textures/entity/armaduras"
    total = len(R["controller.render.fendas_arm_elmo"]["arrays"]["geometries"]["Array.g"])
    indice = {}                                     # (base, lua) -> posição nas listas
    for base, mapa in PELES.items():
        for lua, nome in mapa.items():
            indice[base, lua] = total + len(indice)
    brilham = {p: set() for p in PECAS}
    modelos = {}
    for base, mapa in PELES.items():
        for nome in [base, *mapa.values()]:
            A = kit.carrega(nome); cor, br, uv, lado = A.atlas()
            modelos[nome] = (uv, lado)
            cor.save(tdir / f"{nome}.png"); br.save(tdir / f"{nome}_glow.png"); acende(tdir / f"{nome}_glow.png")
            D["textures"][f"arm_{nome}"] = f"textures/entity/armaduras/{nome}"; D["textures"][f"arm_{nome}_glow"] = f"textures/entity/armaduras/{nome}_glow"
            for p in PECAS:
                g = A.geometria(p, uv, lado)
                w(RP / f"models/entity/armaduras/{nome}_{p}.geo.json", g)
                D["geometry"][f"arm_{nome}_{p}"] = f"geometry.fendas.arm_{nome}_{p}"
                if br.getbbox(): brilham[p].add(NUMEROS[base])
    for p in PECAS:
        nomes = [f"controller.render.fendas_arm_{p}", f"controller.render.fendas_arm_{p}_luz"]
        if nomes[1] not in R:                        # peça sem brilho no resto: o controller da luz nasce aqui
            R[nomes[1]] = json.loads(json.dumps(R[nomes[0]])); R[nomes[1]]["materials"] = [{"*": "Material.arm_luz"}]
            R[nomes[1]]["arrays"]["textures"]["Array.t"] = ["Texture.default"] * total
            D["render_controllers"].append({nomes[1]: "false"})
        for n in nomes:
            C = R[n]; luz = n.endswith("_luz"); arr = C["arrays"]
            G, T = arr["geometries"]["Array.g"], arr["textures"]["Array.t"]
            largo = arr["geometries"].get("Array.c")
            suf = "_glow" if luz else ""
            for base, mapa in PELES.items():
                if luz: T[NUMEROS[base]] = f"Texture.arm_{base}_glow"
                for lua, nome in mapa.items():
                    G.append(f"Geometry.arm_{nome}_{p}"); T.append(f"Texture.arm_{nome}{suf}")
                    if largo is not None:
                        g = f"Geometry.arm_{nome}_{p}"
                        if base in ABERTOS:
                            uv, lado = modelos[nome]
                            gc = alarga(kit.carrega(nome)).geometria("elmo", uv, lado)
                            gc["minecraft:geometry"][0]["description"]["identifier"] = f"geometry.fendas.arm_{nome}_elmo_cab"
                            w(RP / f"models/entity/armaduras/{nome}_elmo_cab.geo.json", gc)
                            D["geometry"][f"arm_{nome}_elmo_cab"] = f"geometry.fendas.arm_{nome}_elmo_cab"
                            g = f"Geometry.arm_{nome}_elmo_cab"
                        largo.append(g)
            q, v = f"query.property('fendas:arm_{p}')", f"variable.fendas_pele_{p}"
            C["geometry"] = C["geometry"].replace(f"[{q}]", f"[{v}]")
            C["textures"] = [t.replace(f"[{q}]", f"[{v}]") for t in C["textures"]]
        q = f"query.property('fendas:arm_{p}')"
        conta = q
        for (base, lua), k in indice.items():
            conta = f"({q} == {NUMEROS[base]} && {L} == {lua}) ? {k} : ({conta})"
        D["scripts"]["pre_animation"].append(f"variable.fendas_pele_{p} = {conta};")
        # a luz precisa aparecer também quando só a variante brilha
        for e in D["render_controllers"]:
            if not isinstance(e, dict) or nomes[1] not in e: continue
            cond = e[nomes[1]]
            faltam = [k for k in sorted(brilham[p]) if f"{q} == {k} " not in cond + " " and f"{q} == {k})" not in cond and f"{q} == {k} |" not in cond]
            if cond == "false":
                cond = f"!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && !query.is_invisible && ({' || '.join(f'{q} == {k}' for k in sorted(brilham[p]))})"
            elif faltam:
                assert cond.endswith(")"), cond
                cond = cond[:-1] + "".join(f" || {q} == {k}" for k in faltam) + ")"
            e[nomes[1]] = cond
    w(rp, rc)


def icones():
    A = kit.carrega("rainha_lua_f")
    A.cubos = [c for c in A.cubos if c["osso"] != "cauda"]          # a cauda deixaria a saia minúscula no ícone
    cor, _, uv, lado = A.atlas()
    for p in PECAS:
        icone(A.geometria(p, uv, lado), cor, p).save(RP / f"textures/items/arm_rainha_lua_{p}.png")


# ---------------------------------------------------------------- a Lua
CENTRO = (0.0, 44.0, 10.0)                       # px do modelo: atrás da cabeça (y 24..32) e do leque (até y ~47, z até 9)
# vista de trás: a mira da câmera de ação passa a ~1 bloco daqui; este tamanho e esta altura a deixam de fora
CENTRO_A = (0.0, 39.0, 10.0)
DISCO, DISCO_A = 37.0, 30.0                      # diâmetros
TW, TH = 192, 68
UV = {"disco": (0, 0, 48, 48), "halo": (48, 0, 68, 68), "aro": (120, 0, 58, 58)}
TONS = {"r": dict(base="e6edfa", mar="c6d3ec", fundo="94a6cc", luz="ffffff", limbo="d2e0f8", fio="ffffff", halo=("ffffff", "bcd8ff", "7fa8e8")),
        "s": dict(base="8e1521", mar="6a0c17", fundo="3a0409", luz="d8414a", limbo="a81c28", fio="f2525a", halo=("e23c44", "a01622", "640a12"))}
CRATERAS = ((15, 14, 5.0), (31, 21, 3.4), (13, 31, 3.0), (34, 35, 4.2), (24, 39, 2.4), (37, 16, 2.6), (22, 24, 1.8), (25, 7, 3.4), (8, 21, 2.6),
            (41, 28, 3.0), (10, 11, 2.2), (35, 7, 2.0), (43, 17, 1.8), (6, 30, 1.6))
MARES = ((19, 17, 9, 7), (29, 30, 8, 9), (14, 33, 6, 5), (33, 13, 5, 4))
# quanto cada tom deixa ver o que está atrás, na vista de costas (0 a 255)
ALFA = {"base": 96, "mar": 118, "limbo": 120, "luz": 175, "fundo": 165, "fio": 235}


def rgb(h, a=255): return kit.hexc(h) + (a,)


def disco(tom, fantasma):
    T = TONS[tom]; im = Image.new("RGBA", (48, 48)); r = 23.6
    for y in range(48):
        for x in range(48):
            px, py = x + .5, y + .5; d = math.hypot(px - 24, py - 24)
            if d > r: continue
            cr = next((c for c in CRATERAS if math.hypot(px - c[0], py - c[1]) < c[2] + .5), None)
            k = "base"
            for a, b, rx, ry in MARES:
                e = ((px - a) / rx) ** 2 + ((py - b) / ry) ** 2
                if e < 1 and (e < .7 or (x + y) % 2): k = "mar"
            if d > r - 3.5 and (d > r - 2 or (x + y) % 2): k = "limbo"
            if cr:              # cratera: sombra em cima à esquerda, beira acesa embaixo à direita
                q = math.hypot(px - cr[0], py - cr[1]); lado = (px - cr[0]) + (py - cr[1])
                if q > cr[2] - .9: k = "luz" if lado > 0 else "fundo"
                else: k = "fundo" if lado < -cr[2] * .3 else "mar"
            if kit.acaso("lg", x // 2, y // 2) > .93: k = "mar" if k == "base" else k
            if d > r - 1.0: k = "fio"
            im.putpixel((x, y), rgb(T[k], ALFA[k] if fantasma else 255))
    return im


def halo(tom, fantasma):
    """anéis em pontilhado que rareiam para fora; de costas, só um véu fino junto à borda"""
    T = TONS[tom]; n = 68; im = Image.new("RGBA", (n, n)); R = 24  # raio do disco em texels
    for y in range(n):
        for x in range(n):
            px, py = x + .5 - n / 2, y + .5 - n / 2; d = math.hypot(px, py)
            if not R - .5 < d < n / 2 - .2: continue
            k = (d - R) / (n / 2 - R)
            if fantasma:
                if d < R + 2.6: im.putpixel((x, y), rgb(T["halo"][1], int(110 - 30 * max(0.0, d - R))))
                continue
            if d < R + 1.2: cor = T["halo"][0 if tom == "s" else 1]
            elif k < .42: cor = T["halo"][1] if (x + y) % 2 == 0 else None
            elif k < .72: cor = T["halo"][2] if (x % 2 == 0 and y % 2 == 0) else None
            else: cor = T["halo"][2] if (x % 4 == 0 and y % 4 == 0) else None
            if cor: im.putpixel((x, y), rgb(cor))
    return im


def aro(tom, fantasma):
    """coroa de gotas de luz que pulsa: na lua de sangue sempre; na radiante, só em noite de lua cheia"""
    T = TONS[tom]; n = 58; im = Image.new("RGBA", (n, n))
    for y in range(n):
        for x in range(n):
            px, py = x + .5 - n / 2, y + .5 - n / 2; d = math.hypot(px, py); a = math.degrees(math.atan2(py, px))
            if 24.3 < d < 25.5 and (not fantasma or (x + y) % 2): im.putpixel((x, y), rgb(T["halo"][0], 150 if fantasma else 255))
            elif not fantasma and 25.5 <= d < 26.2 + 2 * max(0, math.cos(math.radians(a * 12))) ** 6: im.putpixel((x, y), rgb(T["halo"][1]))
    return im


def atlas(tom, fantasma):
    im = Image.new("RGBA", (TW, TH))
    for k, f in (("disco", disco), ("halo", halo), ("aro", aro)):
        im.paste(f(tom, fantasma), UV[k][:2])
    return im


def geometria(atras=False):
    """cada vista usa uma só face: duas faces no mesmo plano somariam a transparência"""
    centro, diam = (CENTRO_A, DISCO_A) if atras else (CENTRO, DISCO)
    cx, cy, z = centro
    def plano(k, dz):
        u, v, a, b = UV[k]; d = diam * a / 48
        return {"origin": [cx - d / 2, cy - d / 2, z + dz], "size": [d, d, 0], "uv": {"south" if atras else "north": {"uv": [u, v], "uv_size": [a, b]}}}
    osso = lambda n, pai, piv, c=None: {"name": n, "parent": pai, "pivot": list(piv), **({"cubes": [c]} if c else {})}
    ossos = [{"name": "root", "pivot": [0, 0, 0]}, osso("waist", "root", [0, 12, 0]), osso("body", "waist", [0, 24, 0]),
             osso("rl_lua", "body", centro), osso("rl_disco", "rl_lua", centro, plano("disco", 0)),
             osso("rl_halo", "rl_lua", centro, plano("halo", .25)), osso("rl_aro", "rl_lua", centro, plano("aro", -.15))]
    nome = "geometry.fendas.lua_rainha" + ("_atras" if atras else "")
    return {"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": nome, "texture_width": TW, "texture_height": TH,
            "visible_bounds_width": 6, "visible_bounds_height": 9, "visible_bounds_offset": [0, 2.5, 0]}, "bones": ossos}]}


def previa_lua(modo, atras, pulso=0.0, cheia=False):
    """(geometria, textura) para as folhas de prévia, com a escala da animação no alto do pulso `pulso` (0..1)"""
    g = geometria(atras)
    centro = CENTRO_A if atras else CENTRO
    if modo == "r" and not cheia:
        g["minecraft:geometry"][0]["bones"] = [b for b in g["minecraft:geometry"][0]["bones"] if b["name"] != "rl_aro"]
    for b in g["minecraft:geometry"][0]["bones"]:
        k = {"rl_halo": (1 + .07 * pulso) * (1.18 if cheia else 1), "rl_aro": 1 + .07 * pulso}.get(b["name"])
        if k:
            for c in b.get("cubes", []):
                d = c["size"][0] * k
                c["origin"] = [centro[0] - d / 2, centro[1] - d / 2, c["origin"][2]]; c["size"] = [d, d, 0]
    return g, atlas(modo, atras)


T = "variable.fendas_rl_t"
TEM = f"({L} >= 4 && {L} <= 6)"


def lua(ent, D):
    for atras in (False, True):
        n = "lua_rainha" + ("_atras" if atras else "")
        w(RP / f"models/entity/lua/{n}.geo.json", geometria(atras))
        D["geometry"][f"fendas_rl{'_atras' if atras else ''}"] = f"geometry.fendas.{n}"
    tdir = RP / "textures/entity/lua"; tdir.mkdir(parents=True, exist_ok=True)
    nomes = []
    for tom in ("r", "s"):
        for atras in (False, True):
            n = f"rainha_{tom}{'_atras' if atras else ''}"; atlas(tom, atras).save(tdir / f"{n}.png")
            if not atras: acende(tdir / f"{n}.png")
            D["textures"][f"fendas_rl_{n}"] = f"textures/entity/lua/{n}"; nomes.append(f"Texture.fendas_rl_{n}")
    D["materials"]["fendas_rl"] = "entity_emissive_alpha"
    D["materials"]["fendas_rl_veu"] = "entity_alphablend"
    # entra crescendo (e saindo de trás da cabeça); o halo respira em 6 s; o aro pulsa em 2,4 s
    k = f"math.min(1.0, {T} / 0.9)"
    cresce = f"0.15 + 0.85 * {k} * (2.0 - {k})"
    voando = "(query.is_gliding || query.is_swimming)"
    w(RP / "animations/fendas_lua_rainha.animation.json", {"format_version": "1.8.0", "animations": {"animation.fendas.lua_rainha": {"loop": True, "bones": {
        "rl_lua": {"scale": [f"{voando} ? 0.0 : {cresce}"] * 3, "position": [0, f"-7.0 * (1.0 - {k}) + math.sin(query.life_time * 45.0) * 0.25", 0]},
        "rl_halo": {"scale": [f"(1.0 + math.sin(query.life_time * 60.0) * 0.07) * (variable.fendas_rl_cheia ? 1.18 : 1.0)"] * 2 + [1.0]},
        "rl_aro": {"scale": [f"({L} == 6 || variable.fendas_rl_cheia) ? 1.0 + math.max(0.0, math.sin(query.life_time * 150.0)) * 0.07 : 0.0"] * 2 + [1.0]}}}}})
    D["animations"]["fendas_rl"] = "animation.fendas.lua_rainha"
    D["scripts"]["animate"].append({"fendas_rl": f"!variable.is_first_person && {TEM}"})
    # o relógio é do aparelho: recomeça ao vestir e ao trocar de Radiante para Sangue (o cristal é a mesma lua)
    chave = f"({TEM} ? ({L} == 6 ? 2 : 1) : 0)"
    D["scripts"]["pre_animation"] += [f"{T} = (variable.fendas_rl_e ?? 0) == {chave} ? ({T} ?? 0.0) + query.delta_time : 0.0;",
                                      f"variable.fendas_rl_e = {chave};",
                                      "variable.fendas_rl_atras = query.distance_from_camera < 9.0 && math.abs(math.min_angle(query.camera_rotation(1) - query.body_y_rotation)) < 80.0;",
                                      # noite de lua cheia: meia-noite = 0, amanhecer = 0,25
                                      "variable.fendas_rl_cheia = query.moon_phase == 0.0 && (query.time_of_day > 0.79 || query.time_of_day < 0.21);"]
    w(RP / "render_controllers/fendas_lua_rainha.rc.json", {"format_version": "1.10.0", "render_controllers": {"controller.render.fendas_rainha_lua": {
        "arrays": {"textures": {"Array.t": nomes}, "geometries": {"Array.g": ["Geometry.fendas_rl", "Geometry.fendas_rl_atras"]},
                   "materials": {"Array.m": ["Material.fendas_rl", "Material.fendas_rl_veu"]}},
        "geometry": "Array.g[variable.fendas_rl_atras]", "materials": [{"*": "Array.m[variable.fendas_rl_atras]"}],
        "textures": [f"Array.t[({L} == 6 ? 2 : 0) + variable.fendas_rl_atras]"], "ignore_lighting": True}}})
    D["render_controllers"].append({"controller.render.fendas_rainha_lua":
        f"!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && !query.is_invisible && query.is_alive && {TEM}"})


def main():
    ep = RP / "entity/player.entity.json"; ent = json.loads(ep.read_text()); D = ent["minecraft:client_entity"]["description"]
    D["scripts"].setdefault("pre_animation", [])
    assert "fendas_rl" not in D["geometry"], "gen_modos já rodou: recrie o jogador (gen_race_parts.py) antes"
    peles(ent, D)
    lua(ent, D)
    ep.write_text(json.dumps(ent, indent=1))
    icones()
    print("rainha da lua:", sum(len(v) for v in PELES.values()), "peles, lua e ícones")


if __name__ == "__main__":
    main()
