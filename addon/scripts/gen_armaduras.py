#!/usr/bin/python3
"""Armaduras (0.13.36): modelos de art/armaduras/<id>.py viram geometria, textura, ícone, item e a tabela do jogo.
Roda no build.sh depois de gen_race_parts.py (que recria RP/entity/player.entity.json).

O visual fica na entidade do jogador, escolhido pelas propriedades fendas:arm_<peça>, e não no item: é isso que deixa vestir um
conjunto e mostrar outro (src/realm/armaduras.ts). As armaduras do Minecraft somem só no jogador; zumbis e esqueletos ficam iguais.
Conjunto sem arquivo de modelo ainda não entra no jogo.
"""
import re, json, math, sys, warnings
from pathlib import Path
from PIL import Image

ADDON = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ADDON.parent / "art" / "armaduras"))
import kit

warnings.filterwarnings("ignore", category=DeprecationWarning)

BP, RP = ADDON / "BP", ADDON / "RP"
PECAS = {"elmo": ("Elmo", "head", "helmet"), "peito": ("Peitoral", "chest", "chestplate"), "calca": ("Calças", "legs", "leggings"), "bota": ("Botas", "feet", "boots")}
# id: (número da propriedade, nome, item do Minecraft) -- o número nunca muda: ele fica salvo no mundo
COMUNS = {"couro": (1, "Couro", "leather"), "malha": (2, "Malha", "chainmail"), "ferro": (3, "Ferro", "iron"),
          "ouro": (4, "Ouro", "golden"), "diamante": (5, "Diamante", "diamond"), "netherite": (6, "Netherite", "netherite"),
          "cobre": (28, "Cobre", "copper")}
LEVE, MEDIA, PESADA = (3, 7, 5, 2), (3, 8, 6, 2), (3, 8, 6, 3)
# id: (número, nome do conjunto, complemento das peças, proteção, durabilidade base, material do chefe)
ESPECIAIS = {
    "rei_sitiado": (7, "Rei Sitiado", "do Rei Sitiado", PESADA, 33, "ferro_coroado"),
    "samurai_lua": (8, "Samurai da Lua", "do Samurai da Lua", MEDIA, 30, "coracao_geada"),
    "rosa_negra": (9, "Rosa Negra", "da Rosa Negra", MEDIA, 30, "espinho_ancestral"),
    "sol_morto": (10, "Sol Morto", "do Sol Morto", PESADA, 33, "relicario_profanado"),
    "cacador": (11, "Caçador do Crepúsculo", "do Caçador do Crepúsculo", LEVE, 28, "espinho_ancestral"),
    "catedral": (12, "Penitente da Catedral", "do Penitente", MEDIA, 30, "relicario_profanado"),
    "inverno": (13, "Guardião do Inverno", "do Guardião do Inverno", PESADA, 33, "coracao_geada"),
    "colosso": (14, "Colosso", "do Colosso", PESADA, 40, "carapaca_verme"),
    "dragao": (15, "Último Dragão", "do Último Dragão", MEDIA, 33, "carapaca_verme"),
    "pistoleiro": (16, "Pistoleiro Mecânico", "do Pistoleiro", LEVE, 28, "engrenagem_roubada"),
    # 0.15: magos, feiticeiros, bruxas e druidas
    "viuva_lua": (36, "Viúva da Lua", "da Viúva da Lua", LEVE, 30, "relicario_profanado"),
    "rainha_lua": (37, "Rainha da Lua", "da Rainha da Lua", MEDIA, 30, "coracao_geada"),
    "astronomo": (38, "Astrônomo Cego", "do Astrônomo Cego", LEVE, 30, "engrenagem_roubada"),
    "vidraca": (39, "Vidraça Partida", "da Vidraça Partida", MEDIA, 28, "ferro_coroado"),
    "bruxa_pantano": (40, "Bruxa do Pântano", "do Pântano", LEVE, 28, "espinho_ancestral"),
    "coracao_bosque": (41, "Coração do Bosque", "do Coração do Bosque", MEDIA, 33, "espinho_ancestral"),
    "pele_estacoes": (42, "Pele das Estações", "da Pele das Estações", LEVE, 30, "carapaca_verme"),
    # bardos
    "opera_tempestade": (56, "Ópera da Tempestade", "da Ópera da Tempestade", LEVE, 30, "coracao_geada"),
    "carrilhao": (57, "Carrilhão", "do Carrilhão", MEDIA, 30, "ferro_coroado"),
    "fiandeira": (58, "Fiandeira de Cordas", "da Fiandeira de Cordas", LEVE, 30, "espinho_ancestral"),
}
# trajes clássicos de mago (0.15.53): roupa, com menos proteção que o ferro e sem a dureza das armaduras. Ganham-se explorando
# (src/realm/trajes.ts), não no ferreiro. id: (número, nome, complemento das peças, o que conserta na bigorna)
TECIDO = (2, 4, 3, 1)
TRAJES = {
    "mago_astronomo": (62, "Cartógrafo da Meia-Noite", "da Meia-Noite", ["fendas:pena_celeste", "minecraft:blue_wool"]),
    "mago_viajante": (63, "Mago Viajante", "do Viajante", ["minecraft:purple_wool", "minecraft:leather"]),
    "mago_arquimago": (64, "Arquimago da Corte", "do Arquimago", ["fendas:pena_celeste", "minecraft:purple_wool"]),
}
NOME_ROUPA = {"elmo": "Chapéu", "peito": "Manto", "calca": "Vestes", "bota": "Botas"}
DUR_ROUPA = 14
# receita do traje do Viajante, o único que se costura (P = lã roxa, C = couro): não repete nenhuma do jogo
RECEITAS = {"elmo": [" P ", "PCP"], "peito": ["P P", "PCP", "PPP"], "calca": ["PCP", "P P", "P P"], "bota": ["C C", "P P"]}
# cortes femininos (art/armaduras/<id>_f.py): só desenho; item, proteção e habilidade são os do conjunto. Número também nunca muda
FEMININOS = {"rosa_negra_f": 17, "samurai_lua_f": 18, "sol_morto_f": 19, "catedral_f": 20, "inverno_f": 21, "dragao_f": 22, "cacador_f": 23,
             "pistoleiro_f": 24, "colosso_f": 25, "rei_sitiado_f": 26, "rei_sitiado_2_f": 27,
             # as comuns (28 é o cobre, em COMUNS)
             "couro_f": 29, "malha_f": 30, "ferro_f": 31, "ouro_f": 32, "diamante_f": 33, "netherite_f": 34, "cobre_f": 35,
             "viuva_lua_f": 43, "rainha_lua_f": 44, "astronomo_f": 45, "vidraca_f": 46, "bruxa_pantano_f": 47, "coracao_bosque_f": 48, "pele_estacoes_f": 49,
             "vidraca_2_f": 50, "bruxa_pantano_2_f": 51, "bruxa_pantano_3_f": 52,
             "opera_tempestade_f": 59, "carrilhao_f": 60, "fiandeira_f": 61,
             "mago_astronomo_f": 65, "mago_viajante_f": 66, "mago_arquimago_f": 67}
# outros visuais do corte masculino (<id>_2, <id>_3): também só desenho
OUTROS = {"vidraca_2": 53, "bruxa_pantano_2": 54, "bruxa_pantano_3": 55}
# todo desenho -> número, para os outros geradores
NUMEROS = {**{i: v[0] for i, v in {**COMUNS, **ESPECIAIS, **TRAJES}.items()}, **FEMININOS, **OUTROS}
# os cortes comuns são de calça e abas curtas: cada lado acompanha a perna, com a passada inteira
kit.SAIA_CURTA |= {f"{i}_f" for i in COMUNS}
# graus: o máximo que a perna abre dentro de cada vestido longo ; o pano abre junto (kit.faixas)
PASSO = {"rosa_negra_f": 15, "samurai_lua_f": 15, "sol_morto_f": 12, "catedral_f": 16, "inverno_f": 15, "dragao_f": 14, "pistoleiro_f": 15, "colosso_f": 15, "rei_sitiado_f": 13, "rei_sitiado_2_f": 14,
         "mago_astronomo": 14, "mago_viajante": 14, "mago_arquimago": 14, "mago_astronomo_f": 13, "mago_viajante_f": 13, "mago_arquimago_f": 13}
CAPA_LONGA = ("sol_morto_f", "rei_sitiado_f", "rainha_lua", "opera_tempestade", "opera_tempestade_f", "mago_astronomo")
CURTOS = kit.SAIA_CURTA   # anda com a passada inteira
# material: (nome, chefe que entrega, cores do ícone: escura, média, clara, brilho)
MATERIAIS = {
    "coracao_geada": ("Coração de Geada", "guardiao_gelo", ("1d3a5c", "5b9cc9", "bfe6f7", "ffffff")),
    "espinho_ancestral": ("Espinho Ancestral", "devorador_selva", ("23301c", "4f6a34", "8fa04e", "c4375a")),
    "carapaca_verme": ("Carapaça do Verme", "verme_dunas", ("4a3524", "96703f", "d0ab6a", "f3dfa8")),
    "relicario_profanado": ("Relicário Profanado", "cleriga_corrompida", ("3a2416", "a8792e", "e6c264", "c22f3c")),
    "ferro_coroado": ("Ferro Coroado", "rei_sitiado", ("26262c", "5e5c60", "c49a44", "f0d58a")),
    "engrenagem_roubada": ("Engrenagem Roubada", "capitao_bandido", ("3b2414", "9a6230", "d99a4e", "63d8c8")),
}
DUR = {"elmo": 11, "peito": 16, "calca": 15, "bota": 13}
# desenho 16x16 dos materiais: d m c b = escura, média, clara, brilho
ICONE = {
    "coracao_geada": ["................", "................", "...ddd...ddd....", "..dmmcd.dmmmd...", ".dmccbmdmmmmmd..", ".dmcbbcmmmmmmd..", ".dmcbccbmmcmmd..", ".dmmccbmmccmmd..", "..dmmcmmccmmd...", "..dmmmmccmmmd...", "...dmmcccmmd....", "....dmccmmd.....", ".....dmmmd......", "......dmd.......", ".......d........", "................"],
    "espinho_ancestral": ["................", ".............dd.", "............dcd.", "...........dcmd.", "..........dcmd..", ".........dcmmd..", "....d...dcmmd...", "...dcd.dcmmd....", "...dmmdcmmdd....", "....dmcmmdcd....", ".....dmmmmmd....", "....dcmmdddd....", "...dbbmd........", "..dbbbd.........", "..dbbd..........", "...dd..........."],
    "carapaca_verme": ["................", "................", ".....dddddd.....", "...ddccccccdd...", "..dccbbcccmmcd..", "..dcbbccmmmmmd..", ".dddddddddddddd.", ".dccccccmmmmmmd.", ".dcbcccmmmmmmmd.", ".dddddddddddddd.", "..dcccmmmmmmmd..", "..dccmmmmmmmdd..", "...dddddddddd...", "....dmmmmmmd....", ".....dddddd.....", "................"],
    "relicario_profanado": [".......dd.......", "......dccd......", ".....ddccdd.....", ".......cc.......", "....dddccddd....", "...dccccccccd...", "...dcmddddmcd...", "...dcdbbbbdcd...", "...dcdbbcbdcd...", "...dcdbbbbdcd...", "...dcddbbddcd...", "...dcmdbbdmcd...", "...dcmmddmmcd...", "..ddccccccccdd..", "..dmmmmmmmmmmd..", "..dddddddddddd.."],
    "ferro_coroado": ["................", "................", ".d.....d.....d..", "dcd...dcd...dcd.", "dcd..dcbcd..dcd.", "dccd.dcbcd.dccd.", "dmccddcccddccmd.", "dmcccccccccccmd.", "dmmcccbbbcccmmd.", "dmmmccbbbccmmmd.", "dddddddddddddd..", "dccccmmmmmccccd.", "ddmmmmdmmmmmmd..", "..ddddd.ddddd...", "................", "................"],
    "engrenagem_roubada": ["......dddd......", "......dccd......", "..dd.ddccdd.dd..", ".dccdccccccdccd.", ".dcccccmmccccmd.", "..dccmdddddccd..", ".ddcmddbbddmcdd.", "dcccmdbbbbdmcccd", "dcmcmdbbbbdmcmmd", ".ddcmddbbddmcdd.", "..dccmdddddcmd..", ".dcccmmmmmmccmd.", ".dmmdmmmmmmdmmd.", "..dd.ddmmdd.dd..", "......dmmd......", "......dddd......"],
}


def w(p, o):
    p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(o, indent=1, ensure_ascii=False) + "\n")


def icone(geo, cor, peca, giro=28):
    """a própria peça vista de frente, em 3/4, reduzida a 32x32 com contorno"""
    fundo = (255, 0, 255)
    im = kit.previa([(geo, cor)], vistas=(giro,), alto=640, inclina=12, fundo=fundo).convert("RGBA")
    im.putdata([(0, 0, 0, 0) if q[:3] == fundo else q for q in im.getdata()])
    im = im.crop(im.getbbox()); k = 30 / max(im.size)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.BOX)
    im.putdata([q[:3] + (255 if q[3] > 120 else 0,) for q in im.getdata()])
    o = Image.new("RGBA", (32, 32)); o.paste(im, ((32 - im.width) // 2, (32 - im.height) // 2)); s = o.copy()
    for y in range(32):
        for x in range(32):
            if o.getpixel((x, y))[3] == 0 and any(0 <= x + a < 32 and 0 <= y + b < 32 and o.getpixel((x + a, y + b))[3] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))): s.putpixel((x, y), (20, 17, 24, 255))
    return s


def clipes_de_saia():
    """golpes e esquivas para quem usa vestido longo: braço, tronco e tempo iguais, perna dentro do pano. O /playanimation passa por cima de
    arm_passada, então o limite precisa estar no próprio clipe; combat/anim.ts troca o nome"""
    def nums(v, i=0):
        if isinstance(v, dict): return [x for c, q in v.items() if c != "lerp_mode" for x in nums(q)]
        return [abs(float(x)) for x in v if isinstance(x, (int, float)) or str(x).lstrip("-").replace(".", "", 1).isdigit()] if isinstance(v, list) else []
    def vezes(v, k):
        if isinstance(v, dict): return {c: q if c == "lerp_mode" else vezes(q, k) for c, q in v.items()}
        if isinstance(v, list): return [round(x * k, 2) if isinstance(x, (int, float)) else (f"{float(x) * k:.2f}" if x.lstrip("-").replace(".", "", 1).isdigit() else f"({x}) * {k:.3f}") for x in v]
        return v
    R = {}
    for f in ("fendas_player_acts", "fendas_player"):
        for n, a in json.loads((RP / f"animations/{f}.animation.json").read_text())["animations"].items():
            m = max([x for b in ("rightLeg", "leftLeg") for x in nums(a.get("bones", {}).get(b, {}).get("rotation", []))] or [0])
            if m <= kit.GOLPE or n in R: continue
            a = json.loads(json.dumps(a)); k = kit.GOLPE / m
            for b in ("rightLeg", "leftLeg"):
                for canal in ("rotation", "position"):
                    if canal in a["bones"].get(b, {}): a["bones"][b][canal] = vezes(a["bones"][b][canal], k)
            R[n] = a
    import voo_anims  # as pernas do voo são Molang: o limite acima não as vê, a versão de vestido é própria
    R.update({f"animation.fendas.{n}": voo_anims.saia(n) for n in voo_anims.CLIPES})
    (RP / "animations/fendas_player_saia.animation.json").write_text(json.dumps({"format_version": "1.8.0", "animations": {n + "_saia": a for n, a in R.items()}}, separators=(",", ":")) + "\n")
    return [n.split("animation.fendas.")[1] for n in R]


def acende(png):
    """textura toda emissiva no Vibrant Visuals: sem este arquivo, a parte acesa fica apagada no escuro"""
    w(png.with_suffix(".texture_set.json"), {"format_version": "1.16.100", "minecraft:texture_set": {"color": png.stem, "metalness_emissive_roughness": [0, 255, 255]}})


def saia_molang(A, passo):
    """a saia abre com o giro real da perna direita (o mesmo de arm_passada), e não com a velocidade: a perna chega ao máximo já andando devagar"""
    L = f"math.clamp(variable.tcos0 * 0.49, -{passo}.0, {passo}.0)"; r = {}
    parado = "(query.is_riding || query.is_swimming || query.is_gliding)"
    for n, d in A.faixas()[1].items():
        if d["tipo"] == "gira":
            frente = "_f_" in n; meu = "<" if (d["lado"] == "r") == frente else ">"
            v = f"math.max(0.0, math.abs({L}) * ({L} {meu} 0.0 ? 1.0 : 0.7) - {math.degrees((d['z'] - A.pe) / 12) - kit.GOLPE:.2f})"
            r[n] = {"rotation": [f"{parado} ? 0.0 : {'-' if frente else ''}{v}", 0, 0]}
        else:
            r[n] = {"scale": [1.0, 1.0, f"{parado} ? 1.0 : math.max(1.0, ({d['h']:.2f} * math.sin(math.abs({L}) + {kit.GOLPE}) + {A.pe:.2f}) / {d['z']:.2f})"]}
    return r


def main():
    pronto = lambda i: (Path(kit.__file__).with_name(i + ".py")).exists()
    todos = {i: v[0] for i, v in {**COMUNS, **ESPECIAIS, **TRAJES}.items() if pronto(i)}
    fem = {i: v for i, v in {**FEMININOS, **OUTROS}.items() if pronto(i)}   # tudo o que é só desenho
    ent_p = RP / "entity/player.entity.json"; ent = json.loads(ent_p.read_text()); D = ent["minecraft:client_entity"]["description"]
    itex_p = RP / "textures/item_texture.json"; itex = json.loads(itex_p.read_text())
    n = max([*todos.values(), *fem.values(), 0]) + 1
    vazio = {"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": "geometry.fendas.arm_vazio", "texture_width": 16, "texture_height": 16}, "bones": [{"name": "root", "pivot": [0, 0, 0]}]}]}
    w(RP / "models/entity/armaduras/vazio.geo.json", vazio)
    D["geometry"]["arm_vazio"] = "geometry.fendas.arm_vazio"
    geos = {p: ["Geometry.arm_vazio"] * n for p in PECAS}; tex = ["Texture.default"] * n; luz = ["Texture.default"] * n; brilham = {p: [] for p in PECAS}
    for i, k in {**todos, **fem}.items():
        A = kit.carrega(i); cor, br, uv, lado = A.atlas()
        d = RP / "textures/entity/armaduras"; d.mkdir(parents=True, exist_ok=True); cor.save(d / f"{i}.png")
        D["textures"][f"arm_{i}"] = f"textures/entity/armaduras/{i}"; tex[k] = f"Texture.arm_{i}"
        if br.getbbox():
            br.save(d / f"{i}_glow.png"); acende(d / f"{i}_glow.png"); D["textures"][f"arm_{i}_glow"] = f"textures/entity/armaduras/{i}_glow"; luz[k] = f"Texture.arm_{i}_glow"
        for p, (nome, slot, mc) in PECAS.items():
            g = A.geometria(p, uv, lado); w(RP / f"models/entity/armaduras/{i}_{p}.geo.json", g)
            D["geometry"][f"arm_{i}_{p}"] = f"geometry.fendas.arm_{i}_{p}"; geos[p][k] = f"Geometry.arm_{i}_{p}"
            if any(br.crop((min(q["uv"][0], q["uv"][0] + q["uv_size"][0]), q["uv"][1], max(q["uv"][0], q["uv"][0] + q["uv_size"][0]), q["uv"][1] + q["uv_size"][1])).getbbox() for b in g["minecraft:geometry"][0]["bones"] for c in b.get("cubes", []) for q in c["uv"].values()): brilham[p].append(k)
            if i in fem: continue
            ic = icone(g, cor, p, 0 if i in TRAJES and p == "elmo" else 28)
            if i in COMUNS:
                # o do couro é .tga no jogo: a tinta só pega onde o alfa é 3 (medido no original), e o nosso é todo opaco
                ic.save(RP / f"textures/items/{COMUNS[i][2].replace('golden', 'gold')}_{mc}.{'tga' if i == 'couro' else 'png'}")
                continue
            ic.save(RP / f"textures/items/arm_{i}_{p}.png"); itex["texture_data"][f"fendas_arm_{i}_{p}"] = {"textures": f"textures/items/arm_{i}_{p}"}
            if i in TRAJES:
                _, _, compl, conserta = TRAJES[i]; prot, dur, raro, nome = TECIDO, DUR_ROUPA, "rare", NOME_ROUPA[p]
                reparo = [{"items": [c], "repair_amount": DUR[p] * dur // (1 if k == 0 else 3)} for k, c in enumerate(conserta)]
                if i == "mago_viajante":
                    chave = {c: {"item": q} for c, q in (("P", "minecraft:purple_wool"), ("C", "minecraft:leather")) if any(c in l for l in RECEITAS[p])}
                    w(BP / f"recipes/{i}_{p}.json", {"format_version": "1.21.60", "minecraft:recipe_shaped": {
                        "description": {"identifier": f"fendas:{i}_{p}"}, "tags": ["crafting_table"], "pattern": RECEITAS[p], "key": chave,
                        "unlock": [{"item": "minecraft:purple_wool"}], "result": {"item": f"fendas:arm_{i}_{p}", "count": 1}}})
            else:
                _, _, compl, prot, dur, mat = ESPECIAIS[i]; raro = "epic"
                reparo = [{"items": [f"fendas:{mat}"], "repair_amount": DUR[p] * dur}, {"items": ["minecraft:diamond"], "repair_amount": DUR[p] * dur // 4}]
            w(BP / f"items/arm_{i}_{p}.json", {"format_version": "1.21.60", "minecraft:item": {
                "description": {"identifier": f"fendas:arm_{i}_{p}", "menu_category": {"category": "equipment", "group": f"minecraft:itemGroup.name.{mc}"}},
                "components": {"minecraft:icon": f"fendas_arm_{i}_{p}", "minecraft:display_name": {"value": f"{nome} {compl}"}, "minecraft:max_stack_size": 1, "minecraft:rarity": raro,
                               "minecraft:wearable": {"slot": f"slot.armor.{slot}", "protection": prot[list(PECAS).index(p)]}, "minecraft:durability": {"max_durability": DUR[p] * dur},
                               "minecraft:enchantable": {"slot": f"armor_{ {'chest': 'torso'}.get(slot, slot)}", "value": 12},
                               "minecraft:repairable": {"repair_items": reparo}}}})
    # as do Minecraft: somem só no jogador, porque quem desenha é o render controller abaixo
    for i, (_, _, mc) in COMUNS.items():
        for p, (_, _, sufixo) in PECAS.items():
            if i in todos:
                w(RP / f"attachables/{mc}_{sufixo}.player.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": {
                    "identifier": f"minecraft:{mc}_{sufixo}.player", "item": {f"minecraft:{mc}_{sufixo}": "query.owner_identifier == 'minecraft:player'"},
                    "materials": {"default": "armor", "enchanted": "armor_enchanted"}, "textures": {"default": f"textures/entity/armaduras/{i}", "enchanted": "textures/misc/enchanted_actor_glint"},
                    "geometry": {"default": "geometry.fendas.arm_vazio"}, "render_controllers": ["controller.render.armor"]}}})
    for m, (nome, _, cores) in MATERIAIS.items():
        im = Image.new("RGBA", (16, 16)); c = dict(zip("dmcb", map(kit.hexc, cores)))
        for y, l in enumerate(ICONE[m]):
            for x, ch in enumerate(l[:16]):
                if ch != ".": im.putpixel((x, y), c[ch] + (255,))
        im.save(RP / f"textures/items/{m}.png"); itex["texture_data"][f"fendas_{m}"] = {"textures": f"textures/items/{m}"}
        w(BP / f"items/{m}.json", {"format_version": "1.21.60", "minecraft:item": {"description": {"identifier": f"fendas:{m}", "menu_category": {"category": "items"}}, "components": {
            "minecraft:icon": f"fendas_{m}", "minecraft:display_name": {"value": nome}, "minecraft:max_stack_size": 64, "minecraft:rarity": "rare"}}})
    w(itex_p, itex)
    # ---- desenho no jogador
    rcs = {}
    D["materials"]["arm_luz"] = "entity_emissive_alpha"
    for p in PECAS:
        q = f"query.property('fendas:arm_{p}')"
        base = {"arrays": {"geometries": {"Array.g": geos[p]}, "textures": {"Array.t": tex}}, "geometry": f"Array.g[{q}]", "materials": [{"*": "Material.default"}], "textures": [f"Array.t[{q}]"]}
        rcs[f"controller.render.fendas_arm_{p}"] = base
        D["render_controllers"].append({f"controller.render.fendas_arm_{p}": f"!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && !query.is_invisible && {q} > 0"})
        if brilham[p]:
            rcs[f"controller.render.fendas_arm_{p}_luz"] = {**base, "arrays": {"geometries": {"Array.g": geos[p]}, "textures": {"Array.t": luz}}, "materials": [{"*": "Material.arm_luz"}]}
            D["render_controllers"].append({f"controller.render.fendas_arm_{p}_luz": f"!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && !query.is_invisible && ({' || '.join(f'{q} == {k}' for k in brilham[p])})"})
    w(RP / "render_controllers/fendas_armaduras.rc.json", {"format_version": "1.10.0", "render_controllers": rcs})
    # chifres, crista e placas da raça saem de cena sob o elmo e o peitoral
    rp = RP / "render_controllers/fendas_race.rc.json"; rc = json.loads(rp.read_text()); C = rc["render_controllers"]["controller.render.fendas_race"]
    pai = {b["name"]: b.get("parent") for b in json.loads((RP / "models/entity/fendas_race_parts.geo.json").read_text())["minecraft:geometry"][0]["bones"]}
    for v in C["part_visibility"]:
        (b, cond), = v.items()
        if isinstance(cond, str) and "tail" not in b and "wing" not in b and "fendas:arm_" not in cond:
            v[b] = f"{cond} && query.property('fendas:arm_{'elmo' if pai.get(b) == 'head' else 'peito'}') == 0"
    w(rp, rc)
    # capa e abas balançam com o passo
    w(RP / "animations/fendas_armaduras.animation.json", {"format_version": "1.8.0", "animations": {"animation.fendas.arm_pano": {"loop": True, "bones": {
        "capa": {"rotation": ["5.0 + math.clamp(query.modified_move_speed, 0.0, 1.2) * 34.0 + math.sin(query.life_time * 70.0) * 1.6 + math.sin(query.modified_distance_moved * 60.0) * math.clamp(query.modified_move_speed, 0.0, 1.0) * 4.0 + (query.is_sneaking ? 14.0 : 0.0)", 0, "math.sin(query.life_time * 47.0) * 1.2"]},
        "saia_r": {"rotation": ["math.sin(query.life_time * 60.0) * 0.8", 0, "math.clamp(query.modified_move_speed, 0.0, 1.0) * 3.0"]},
        "saia_l": {"rotation": ["math.sin(query.life_time * 60.0 + 90.0) * 0.8", 0, "math.clamp(query.modified_move_speed, 0.0, 1.0) * -3.0"]}}}}})
    D["animations"]["fendas_arm_pano"] = "animation.fendas.arm_pano"
    # fitas em corrente (ossos fita_<fita><segmento>, filhos de `capa`): onda que desce atrasada de segmento em segmento; ao andar,
    # cada junta abre um pouco para trás, nunca para dentro do corpo
    com_fita = {i: (k, A_) for i, k in {**todos, **fem}.items() for A_ in [kit.carrega(i)] if any(o.startswith("fita_") for o in A_.extras)}
    if com_fita:
        anda = "math.clamp(query.modified_move_speed, 0.0, 1.0)"
        ossos = {o for _, A_ in com_fita.values() for o in A_.extras if o.startswith("fita_")}
        B = {}
        for o in sorted(ossos):
            fase = {"d": 0, "e": 140, "m": 250}[o[-2]] + int(o[-1]) * 62
            B[o] = {"rotation": [f"math.sin(query.life_time * (120.0 + {anda} * 190.0) - {fase}.0) * (2.4 + {anda} * 2.6) + {anda} * 2.6", 0,
                                 f"math.sin(query.life_time * 80.0 - {fase}.0) * 2.0"]}
        # agachado, o tronco leva a cauda para trás e um pouco para cima; a saia fica. Sem isto as línguas do chão se soltavam
        B["cauda"] = {"position": [0, "query.is_sneaking ? -1.3 : 0.0", "query.is_sneaking ? -4.6 : 0.0"]}
        an_p = RP / "animations/fendas_armaduras.animation.json"; an = json.loads(an_p.read_text())
        an["animations"]["animation.fendas.arm_fitas"] = {"loop": True, "bones": B}; w(an_p, an)
        D["animations"]["fendas_arm_fitas"] = "animation.fendas.arm_fitas"
        D["scripts"]["animate"].append({"fendas_arm_fitas": "!variable.is_first_person && (" + " || ".join(f"query.property('fendas:arm_peito') == {k}" for k, _ in com_fita.values()) + ")"})
    # vestido longo: a saia é uma peça só, presa ao quadril (kit.saia_inteira), e as pernas andam por dentro dela, com passo curto
    compridos = {i: v for i, v in {**todos, **fem}.items() if kit.longa(i)}; longos = list(compridos.values())
    q = "query.property('fendas:arm_calca')"
    longo = "(" + " || ".join(f"{q} == {v}" for v in longos) + ")"
    if longos:
        f = RP / "animations/fendas_armaduras.animation.json"; an = json.loads(f.read_text()); AN = an["animations"]; B = AN["animation.fendas.arm_pano"]["bones"]
        AN["animation.fendas.arm_saia_solta"] = {"loop": True, "bones": {o: B.pop(o) for o in ("saia_r", "saia_l")}}
        # agachado, o jogo inclina o corpo todo 28 graus e desvira as pernas; o pano desvira junto. Montado, ele acompanha as pernas
        desvira, anda = "(query.is_sneaking ? -28.0 : 0.0)", "math.clamp(query.modified_move_speed, 0.0, 1.0)"
        # capa até o chão: uma peça só, com balanço curto (até uns 20 graus, contra 46 das comuns)
        arrasta = "(" + " || ".join(f"query.property('fendas:arm_peito') == {({**todos, **fem})[i]}" for i in CAPA_LONGA if i in fem or i in todos) + ")"
        curta = B["capa"]["rotation"]
        B["capa"] = {"rotation": [f"{arrasta} ? (3.0 + math.clamp(query.modified_move_speed, 0.0, 1.2) * 15.0 + math.sin(query.life_time * 70.0) * 0.8 + (query.is_sneaking ? -8.0 : 0.0)) : ({curta[0]})", *curta[1:]]}
        # a capa acompanha o passo (gira com os ombros), e o braço que volta para trás para antes dela, em vez de atravessá-la
        B["capa"]["rotation"][1] = f"variable.tcos0 * -0.08"
        com_capa = [k for i, k in {**todos, **fem}.items() if any(c["osso"] == "capa" for c in kit.carrega(i).cubos)]
        qp = "query.property('fendas:arm_peito')"
        volta = f"(({arrasta} ? 3.0 + math.clamp(query.modified_move_speed, 0.0, 1.2) * 15.0 : 5.0 + math.clamp(query.modified_move_speed, 0.0, 1.2) * 30.0))"
        AN["animation.fendas.arm_braco_capa"] = {"loop": True, "bones": {"rightArm": {"rotation": [f"-math.max(0.0, -variable.tcos0 - {volta})", 0, 0]}, "leftArm": {"rotation": [f"-math.max(0.0, variable.tcos0 - {volta})", 0, 0]}}}
        D["animations"]["fendas_arm_braco_capa"] = "animation.fendas.arm_braco_capa"
        D["scripts"]["animate"].append({"fendas_arm_braco_capa": f"!variable.is_first_person && !query.is_riding && !query.is_swimming && !query.is_gliding && variable.attack_time <= 0.0 && ({' || '.join(f'{qp} == {k}' for k in com_capa)})"})
        B["cauda"] = {"rotation": [f"{desvira} + {anda} * 9.0 + math.sin(query.life_time * 65.0) * 1.2", "math.sin(query.life_time * 45.0) * 1.5", 0]}
        pano = {"rotation": [f"(query.is_riding ? -68.0 : {desvira} + math.sin(query.life_time * 60.0) * 0.6)", 0, f"math.cos(query.modified_distance_moved * 38.17) * {anda} * 1.6"]}
        for i in compridos:
            AN[f"animation.fendas.arm_saia_{i}"] = {"loop": True, "bones": {"saia_r": pano, "saia_l": pano, **saia_molang(kit.carrega(i), PASSO.get(i, 15))}}
            D["animations"][f"fendas_saia_{i}"] = f"animation.fendas.arm_saia_{i}"; D["scripts"]["animate"].append({f"fendas_saia_{i}": f"!variable.is_first_person && {q} == {compridos[i]}"})
        base = "(query.is_sneaking ? 28.0 : 0.0)"
        lim = "(" + " + ".join(f"({q} == {v}) * {PASSO.get(i, 15)}.0" for i, v in compridos.items()) + ")"
        AN["animation.fendas.arm_passada"] = {"loop": True, "bones": {o: {"rotation": [f"math.clamp((this + {base}) * 0.35, -{lim}, {lim}) - {base} - this", 0, 0]} for o in ("rightLeg", "leftLeg")}}
        w(f, an)
        for n in ("passada", "saia_solta"): D["animations"][f"fendas_arm_{n}"] = f"animation.fendas.arm_{n}"
        D["scripts"]["animate"] += [{"fendas_arm_passada": f"!variable.is_first_person && !query.is_riding && !query.is_swimming && !query.is_gliding && {longo}"},
                                    {"fendas_arm_saia_solta": f"!variable.is_first_person && !{longo}"}]
    D["scripts"]["animate"].append({"fendas_arm_pano": "!variable.is_first_person"})
    ent_p.write_text(json.dumps(ent, indent=1))
    # ---- tabela do jogo
    T = {i: {"n": v[0], "nome": v[1], "mc": v[2]} for i, v in COMUNS.items() if i in todos}
    T.update({i: {"n": v[0], "nome": v[1], "material": f"fendas:{v[5]}", "prot": list(v[3]), "dureza": 3 if v[3] is PESADA else 2} for i, v in ESPECIAIS.items() if i in todos})
    T.update({i: {"n": v[0], "nome": v[1], "prot": list(TECIDO), "dureza": 0, "roupa": True} for i, v in TRAJES.items() if i in todos})
    for i, v in fem.items(): T[re.sub(r"(_[23])?(_f)?$", "", i)].setdefault("fem" if i.endswith("_f") else "masc", []).append(v)
    M = {f"fendas:{m}": {"nome": v[0], "chefe": v[1]} for m, v in MATERIAIS.items()}
    (ADDON / "src/realm/armaduras_dados.ts").write_text(
        "// Gerado por scripts/gen_armaduras.py. Não editar.\nexport type Peca = \"elmo\" | \"peito\" | \"calca\" | \"bota\";\n"
        f"export const CONJUNTOS: Record<string, {{ n: number; nome: string; mc?: string; material?: string; prot?: number[]; dureza?: number; roupa?: boolean; fem?: number[]; masc?: number[] }}> = {json.dumps(T, ensure_ascii=False, indent=2)};\n"
        f"/** números de fendas:arm_calca com saia até o chão, e os clipes que têm versão de passo curto (<nome>_saia) */\nexport const SAIAS_LONGAS = new Set<number>({json.dumps(longos)});\n"
        f"export const CLIPES_SAIA = new Set<string>({json.dumps(clipes_de_saia())});\n"
        f"export const MATERIAIS_CHEFE: Record<string, {{ nome: string; chefe: string }}> = {json.dumps(M, ensure_ascii=False, indent=2)};\n")
    print("armaduras:", ", ".join(todos), "| femininas:", ", ".join(fem), "| brilho:", brilham)


if __name__ == "__main__":
    main()
