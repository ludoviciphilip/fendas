#!/usr/bin/python3
"""A Lua da Viúva (magia/lua_viuva.ts) desenhada no PRÓPRIO jogador, então anda com ele sem atraso.

`fendas:lua`: 1 = canto (a lua cresce atrás e acima da cabeça), 2 = completou (halo curto, depois pequena atrás do ombro direito),
3 = minguando. Em primeira pessoa nada é desenhado. Lua crescente prateada de face escura, véu de névoa preta e luz azul pálida.
Roda no build.sh DEPOIS de gen_artefatos.py."""
import json, math, os, random
from pathlib import Path
from PIL import Image

AQUI = Path(__file__).resolve().parent
ADDON = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else AQUI.parent
RP = ADDON / "RP"
PREFIXO, RC = "fendas_lua_", "controller.render.fendas_lua"

# +x = esquerda do jogador, +z = atrás (px do modelo; o topo da cabeça fica em y 32)
GRANDE, D_GRANDE = (0.0, 44.0, 9.0), 22.0     # centro e diâmetro da lua do canto
PEQUENA, D_PEQUENA = (-11.0, 32.0, 5.0), 10.0  # a dos 20 s, fora do ombro direito (o artefato fica no esquerdo)
CANTO_S, MINGUA_S = 3.0, 5.0                  # força "suprema" e LUA.mingua
# quanto a sombra se afasta do disco em cada fase: 0 = crescente cheio, 5 = um fio
FASES = (13.0, 10.0, 7.5, 5.3, 3.4, 1.7)

TW, TH = 96, 80
UV_LUA, UV_NEVOA, UV_VEU, UV_HALO = (0, 0, 32, 32), (32, 0, 32, 32), (64, 0, 32, 32), (0, 32, 48, 48)


def rgb(h, a=255):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def lua(fase):
    """(cor, luz) de 32x32: o crescente fica do lado de fora (direita de quem olha as costas), embaixo"""
    cor, luz = Image.new("RGBA", (32, 32)), Image.new("RGBA", (32, 32))
    r, c = 15.0, 16.0
    d = FASES[fase]
    sx, sy = c - d * .88, c - d * .47
    crateras = ((10, 9, 3.2), (19, 14, 2.2), (9, 20, 2.0), (22, 23, 2.6), (15, 25, 1.6), (24, 12, 1.5), (14, 15, 1.2))
    for y in range(32):
        for x in range(32):
            px, py = x + .5, y + .5
            dist = math.hypot(px - c, py - c)
            if dist > r:
                continue
            cr = any(math.hypot(px - a, py - b) < q for a, b, q in crateras)
            borda = dist > r - 1.1
            sombra = math.hypot(px - sx, py - sy)
            if sombra > r:
                fundo = sombra - r            # quanto o ponto está dentro da parte acesa
                k = "f4f8ff" if borda else "dbe4f6" if fundo > 2.2 else "a9b5d3"
                if cr and not borda:
                    k = "aab6d4" if fundo > 2.2 else "8793b4"
                cor.putpixel((x, y), rgb(k))
                luz.putpixel((x, y), rgb(k))
            else:
                k = "0d0f18" if cr else "181b2a"
                if (x + y) % 2 == 0 and sombra > r - 1.6:
                    k = "424c72"              # penumbra em xadrez
                if borda:
                    k = "5f7ab8"              # fio azul pálido: a face escura continua lendo como lua
                    luz.putpixel((x, y), rgb("4d68a8"))
                cor.putpixel((x, y), rgb(k))
    return cor, luz


def nevoa():
    """faixas de névoa preta e lisa, com o dorso arroxeado e as pontas finas; duas fagulhas azuis"""
    cor, luz = Image.new("RGBA", (32, 32)), Image.new("RGBA", (32, 32))
    for y0, amp, larg, x0, x1, ralo in ((17, 3.0, 3.4, 1, 30, False), (24, 1.5, 1.8, 8, 27, True)):
        for x in range(x0, x1 + 1):
            u = (x - x0 + .5) / (x1 - x0 + 1)
            meio = y0 + amp * math.sin(u * math.tau)
            cima, baixo = round(meio - larg * math.sin(math.pi * u)), round(meio + larg * math.sin(math.pi * u) * .7)
            for y in range(cima, baixo + 1):
                if (x + y) % 2 and (ralo or y >= baixo - 1 or u < .2 or u > .8):
                    continue
                cor.putpixel((x, y), rgb("48446a" if y == cima else "24213a" if y == cima + 1 else "0b0a12"))
    for x, y in ((5, 9), (27, 29)):
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            k = "dbe8ff" if not (dx or dy) else "6f92d8"
            cor.putpixel((x + dx, y + dy), rgb(k))
            luz.putpixel((x + dx, y + dy), rgb(k))
    return cor, luz


def veu():
    """o véu de luto: tiras de renda que escorrem por baixo da lua, rasgadas na barra"""
    cor = Image.new("RGBA", (32, 32))
    for x0, fim in ((1, 20), (6, 28), (11, 24), (17, 31), (22, 25), (27, 19)):
        for y in range(fim):
            for x in range(x0, x0 + 4):
                beira = x in (x0, x0 + 3)
                if y > fim - 4 and beira:
                    continue
                if (x + y) % 2 == 0 and y > fim * .35:
                    continue
                cor.putpixel((x, y), rgb("4a4a62" if x == x0 else "14131f"))
    return cor


def halo():
    """aro fino com oito raios em ponta: longos nos eixos, curtos nas diagonais"""
    cor = Image.new("RGBA", (48, 48))
    for y in range(48):
        for x in range(48):
            px, py = x + .5 - 24, y + .5 - 24
            r = math.hypot(px, py)
            a = math.degrees(math.atan2(py, px))
            eixo = round(a / 45)
            fim = 23.8 if eixo % 2 == 0 else 21.5
            fora = abs(r * math.sin(math.radians(a - eixo * 45)))
            if 17.5 <= r < 18.8:
                cor.putpixel((x, y), rgb("e8f1ff"))
            elif 15.6 <= r < 16.4 and (x + y) % 2:
                cor.putpixel((x, y), rgb("7fa4e8"))
            elif 18.8 <= r < fim and fora < 1.6 * (fim - r) / (fim - 18.8) + .35:
                cor.putpixel((x, y), rgb("a9c4f5"))
    return cor


def atlas(fase):
    cor, luz = Image.new("RGBA", (TW, TH)), Image.new("RGBA", (TW, TH))
    for (u, v, _, _), (a, b) in ((UV_LUA, lua(fase)), (UV_NEVOA, nevoa()), (UV_VEU, (veu(), None)), (UV_HALO, (halo(), halo()))):
        cor.paste(a, (u, v))
        if b:
            luz.paste(b, (u, v))
    return cor, luz


def plano(cx, cy, z, w, h, uv, espelha=False):
    """placa em pé, vista das costas (south) e da frente (north); a frente espelha para o crescente ficar do mesmo lado do mundo"""
    u, v, tw, th = uv
    direto, inverso = {"uv": [u, v], "uv_size": [tw, th]}, {"uv": [u + tw, v], "uv_size": [-tw, th]}
    if espelha:
        direto, inverso = inverso, direto
    return {"origin": [round(cx - w / 2, 3), round(cy - h / 2, 3), round(z, 3)], "size": [w, h, 0], "uv": {"south": direto, "north": inverso}}


def geometria():
    osso = lambda nome, pai, pivo, cubos=(): {"name": nome, "parent": pai, "pivot": list(pivo), **({"cubes": list(cubos)} if cubos else {})}
    x, y, z = GRANDE
    a, b, c = PEQUENA
    D, d = D_GRANDE, D_PEQUENA
    ossos = [
        {"name": "root", "pivot": [0, 0, 0]},
        osso("lua_grande", "root", GRANDE, [plano(x, y, z, D, D, UV_LUA)]),
        # véu e névoa ficam atrás do disco (mais perto do corpo); só um fio de névoa cruza a barra de baixo
        osso("lua_veu", "lua_grande", (x, y - 2, z - .5), [plano(x, y - D * .56, z - .5, D * .9, D * .66, UV_VEU)]),
        osso("lua_nevoa_a", "lua_grande", (x, y - 6, z), [plano(x - 3, y - 8, z - .3, D * 1.1, D * .9, UV_NEVOA)]),
        osso("lua_nevoa_b", "lua_grande", (x, y - 11, z), [plano(x + 3, y - 12, z + .4, D * .65, D * .45, UV_NEVOA, True)]),
        osso("lua_halo", "root", GRANDE, [plano(x, y, z - 1.4, D * 1.55, D * 1.55, UV_HALO)]),
        osso("lua_pequena", "root", PEQUENA, [{**plano(a, b, c, d, d, UV_LUA), "pivot": [a, b, c], "rotation": [0, 24, 0]}]),
        osso("lua_nevoa_p", "lua_pequena", (a, b - 3, c), [plano(a - .5, b - 3.2, c + .25, d * 1.25, d * .8, UV_NEVOA)]),
    ]
    return {"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": "geometry.fendas.lua_viuva", "texture_width": TW, "texture_height": TH,
            "visible_bounds_width": 6, "visible_bounds_height": 7, "visible_bounds_offset": [0, 2, 0]}, "bones": ossos}]}


P = "query.property('fendas:lua')"
T = "variable.fendas_lua_t"
# fase do desenho: no canto o fio engrossa até o crescente; no fim volta a afinar
FASE = (f"{P} == 1 ? 5 - math.floor(math.min(1.0, {T} / {CANTO_S - .4}) * 5.0) : "
        f"({P} == 3 ? math.min(5, math.floor({T} / {MINGUA_S} * 6.0)) : 0)")


def animacao():
    tres = lambda s: [s, s, s]
    grande = f"{P} == 1 ? 0.3 + 0.7 * math.min(1.0, {T} / {CANTO_S}) : ({P} == 2 ? math.clamp((0.75 - {T}) * 4.0, 0.0, 1.0) : 0.0)"
    pequena = f"{P} == 2 ? math.min(1.0, {T} / 0.6) : ({P} == 3 ? 1.0 - 0.3 * math.min(1.0, {T} / {MINGUA_S}) : 0.0)"
    halo_ = f"{P} == 2 ? (0.6 + 0.6 * math.min(1.0, {T} / 0.8)) * math.clamp((1.1 - {T}) * 3.0, 0.0, 1.0) : 0.0"
    boia = lambda amp: [0, f"math.sin(query.life_time * 90.0) * {amp}", 0]
    return {"loop": True, "bones": {
        "lua_grande": {"scale": tres(grande), "position": boia(.5)},
        "lua_halo": {"scale": tres(halo_), "rotation": [0, 0, f"{T} * 40.0"]},
        "lua_pequena": {"scale": tres(pequena), "position": boia(.6)},
        "lua_nevoa_a": {"rotation": [0, 0, "math.sin(query.life_time * 42.0) * 9.0"]},
        "lua_nevoa_b": {"rotation": [0, 0, "math.sin(query.life_time * 33.0 + 140.0) * 11.0"]},
        "lua_nevoa_p": {"rotation": [0, 0, "math.sin(query.life_time * 55.0) * 14.0"]},
        "lua_veu": {"rotation": [0, 0, "math.sin(query.life_time * 60.0) * 3.0"]},
    }}


def grava(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=1) + "\n")


def main():
    ep = RP / "entity/player.entity.json"
    ent = json.loads(ep.read_text())
    D = ent["minecraft:client_entity"]["description"]
    for k in ("geometry", "textures", "animations"):
        D[k] = {n: v for n, v in D[k].items() if not n.startswith(PREFIXO)}
    D["render_controllers"] = [r for r in D["render_controllers"] if not (next(iter(r)) if isinstance(r, dict) else r).startswith(RC)]
    S = D["scripts"]
    S["animate"] = [a for a in S["animate"] if not (isinstance(a, dict) and next(iter(a)).startswith(PREFIXO))]
    D["materials"]["fendas_lua"] = "entity_alphatest"
    D["materials"]["fendas_luz"] = "entity_emissive_alpha"

    grava(RP / "models/entity/lua/lua_viuva.geo.json", geometria())
    D["geometry"][PREFIXO + "viuva"] = "geometry.fendas.lua_viuva"
    TEX = RP / "textures/entity/lua"
    TEX.mkdir(parents=True, exist_ok=True)
    for k in range(len(FASES)):
        cor, luz = atlas(k)
        cor.save(TEX / f"lua_{k}.png")
        luz.save(TEX / f"lua_{k}_luz.png")
        grava(TEX / f"lua_{k}_luz.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": f"lua_{k}_luz", "metalness_emissive_roughness": [0, 255, 255]}})
        D["textures"][f"{PREFIXO}{k}"] = f"textures/entity/lua/lua_{k}"
        D["textures"][f"{PREFIXO}{k}_luz"] = f"textures/entity/lua/lua_{k}_luz"

    grava(RP / "animations/fendas_lua.animation.json", {"format_version": "1.8.0", "animations": {"animation.fendas.lua_viuva": animacao()}})
    D["animations"][PREFIXO + "viuva"] = "animation.fendas.lua_viuva"
    S["animate"].append({PREFIXO + "viuva": f"!variable.is_first_person && {P} > 0 && {P} < 4"})
    # o relógio de cada estado é do aparelho: zera quando a propriedade muda
    S["pre_animation"] = [x for x in S.get("pre_animation", []) if "variable.fendas_lua_" not in x]
    S["pre_animation"] += [f"{T} = (variable.fendas_lua_e ?? 0) == {P} ? ({T} ?? 0.0) + query.delta_time : 0.0;",
                           f"variable.fendas_lua_e = {P};"]

    # as mesmas condições das outras camadas (gen_aura.py)
    ver = f"!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && !query.is_invisible && query.is_alive && {P} > 0 && {P} < 4"
    rcs = {}
    for suf, mat in (("", "fendas_lua"), ("_luz", "fendas_luz")):
        rcs[RC + suf] = {"arrays": {"textures": {"Array.t": [f"Texture.{PREFIXO}{k}{suf}" for k in range(len(FASES))]}},
                         "geometry": f"Geometry.{PREFIXO}viuva", "materials": [{"*": f"Material.{mat}"}], "textures": [f"Array.t[{FASE}]"],
                         **({"ignore_lighting": True} if suf else {})}
        D["render_controllers"].append({RC + suf: ver})
    grava(RP / "render_controllers/fendas_lua.rc.json", {"format_version": "1.10.0", "render_controllers": rcs})
    ep.write_text(json.dumps(ent, indent=1))
    print("lua da viúva:", len(FASES), "fases")


if __name__ == "__main__":
    main()
