#!/usr/bin/env python3
"""Gera manifestos, itens, entidade da Zéfira, dimensões, receitas, textos e texturas do Fendas.
Rodar: /usr/bin/python3 scripts/gen_assets.py   (idempotente; UUIDs ficam em scripts/uuids.json)"""
import json, os, random, uuid
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
BP, RP = ROOT / "BP", ROOT / "RP"
VERSION = [0, 16, 16]
MIN_ENGINE = [1, 26, 70]

uf = ROOT / "scripts" / "uuids.json"
U = json.loads(uf.read_text()) if uf.exists() else {}
for k in ["bp_header", "bp_data", "bp_script", "rp_header", "rp_res"]:
    U.setdefault(k, str(uuid.uuid4()))
uf.write_text(json.dumps(U, indent=2))


def w(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# ---------------- manifestos ----------------
w(BP / "manifest.json", {
    "format_version": 2,
    "header": {"name": "Fendas BP", "description": "Fendas — RPG cooperativo (lógica)", "uuid": U["bp_header"], "version": VERSION, "min_engine_version": MIN_ENGINE},
    "modules": [
        {"type": "data", "uuid": U["bp_data"], "version": VERSION},
        {"type": "script", "language": "javascript", "entry": "scripts/main.js", "uuid": U["bp_script"], "version": VERSION},
    ],
    "dependencies": [
        {"uuid": U["rp_header"], "version": VERSION},
        {"module_name": "@minecraft/server", "version": "2.12.0"},
        {"module_name": "@minecraft/server-ui", "version": "2.4.0"},
    ],
})
w(RP / "manifest.json", {
    "format_version": 2,
    "header": {"name": "Fendas RP", "description": "Fendas — RPG cooperativo (visual)", "uuid": U["rp_header"], "version": VERSION, "min_engine_version": MIN_ENGINE},
    "modules": [{"type": "resources", "uuid": U["rp_res"], "version": VERSION}],
    # Visuais Vibrantes (pbr) e RTX (raytraced) continuam ativáveis com o pack
    "capabilities": ["pbr", "raytraced"],
    "metadata": {"authors": ["Fendas"], "product_type": "addon"},
})

# ---------------- dimensões ----------------
for ident, biome, clouds in [("fendas:arquipelago", "minecraft:plains", 84), ("fendas:expedicoes", "minecraft:plains", None)]:
    comps = {
        "minecraft:dimension_height": {"min_y": 0, "height_range": 320},
        "minecraft:generation": {"generator_type": "void"},
        "minecraft:default_biome": {"biome": biome},
    }
    if clouds is not None:
        comps["minecraft:clouds"] = {"height": clouds}
    w(BP / "dimensions" / (ident.split(":")[1] + ".json"), {"format_version": "1.26.50", "minecraft:dimension": {"description": {"identifier": ident}, "components": comps}})

# ---------------- itens ----------------
def WEAPON(dmg, slot, dur):
    return {
        "minecraft:damage": {"value": dmg},
        "minecraft:hand_equipped": True,
        "minecraft:durability": {"max_durability": dur},
        "minecraft:enchantable": {"slot": slot, "value": 14},
        "minecraft:rarity": "rare",
    }

ITEMS = {
    # id: (nome, stack, extra components)
    "emblema": ("Emblema do Andarilho", 1, {"minecraft:cooldown": {"category": "fendas_emblema", "duration": 0.3}}),
    "diario": ("Diário do Andarilho", 1, {}),
    "grimorio": ("Grimório", 1, {}),  # ícones: gen_grimorio.py
    "pagina_perdida": ("Página Perdida", 1, {}),
    "fragmento_fenda": ("Fragmento de Fenda", 16, {"minecraft:cooldown": {"category": "fendas_fragmento", "duration": 3}, "minecraft:glint": True}),
    "chave_expedicao": ("Chave de Expedição", 1, {}),
    "pena_celeste": ("Pena Celeste", 64, {}),
    "cristal_brisa": ("Cristal de Brisa", 64, {}),
    "selo_vento": ("Selo do Vento", 16, {"minecraft:glint": True}),
    "coracao_tempestade": ("Coração da Tempestade", 16, {"minecraft:glint": True, "minecraft:rarity": "epic"}),
    "cajado_ventania": ("Cajado da Ventania", 1, {"minecraft:allow_off_hand": True, "minecraft:hand_equipped": True, "minecraft:rarity": "epic"}),
    # v0.8 — catalisadores, pergaminhos, memória
    "cajado_aprendiz": ("Cajado do Aprendiz", 1, {"minecraft:allow_off_hand": True, "minecraft:hand_equipped": True}),
    "selo_sagrado": ("Selo Sagrado", 1, {"minecraft:allow_off_hand": True, "minecraft:hand_equipped": True}),
    "pergaminho": ("Pergaminho de Habilidade", 1, {"minecraft:glint": True, "minecraft:rarity": "uncommon"}),
    "pedra_memoria": ("Pedra da Memória", 16, {"minecraft:glint": True, "minecraft:rarity": "rare"}),
    # v0.9 — catalisadores, Cinzas de Guerra, armas
    "cajado_erudito": ("Cajado do Erudito", 1, {"minecraft:allow_off_hand": True, "minecraft:hand_equipped": True, "minecraft:rarity": "rare"}),
    "cajado_tormenta": ("Cajado da Tormenta", 1, {"minecraft:allow_off_hand": True, "minecraft:hand_equipped": True, "minecraft:rarity": "rare"}),
    "cajado_ossos": ("Cajado dos Ossos", 1, {"minecraft:allow_off_hand": True, "minecraft:hand_equipped": True, "minecraft:rarity": "rare"}),
    "cajado_familiares": ("Cajado dos Companheiros", 1, {"minecraft:allow_off_hand": True, "minecraft:hand_equipped": True, "minecraft:rarity": "rare"}),
    "selo_aurora": ("Selo da Aurora", 1, {"minecraft:allow_off_hand": True, "minecraft:hand_equipped": True, "minecraft:rarity": "rare"}),
    "selo_eclipse": ("Selo do Eclipse", 1, {"minecraft:allow_off_hand": True, "minecraft:hand_equipped": True, "minecraft:rarity": "rare"}),
    # 0.15.11 — varinhas: uma mão, sem recarga de item
    **{f"varinha_{k}": (n, 1, {"minecraft:allow_off_hand": True, "minecraft:hand_equipped": True, **({"minecraft:rarity": "rare"} if k != "aprendiz" else {})})
       for k, n in (("aprendiz", "Varinha do Aprendiz"), ("lua", "Varinha da Lua Minguante"), ("bruxa", "Varinha do Olho do Brejo"), ("estrelas", "Varinha das Estrelas"))},
    "cinza_guerra": ("Cinza de Guerra", 1, {"minecraft:glint": True, "minecraft:rarity": "rare"}),
    "celeste_sword": ("Espada Celeste", 1, {**WEAPON(10, "sword", 1400), "minecraft:rarity": "epic", "minecraft:tags": {"tags": ["minecraft:is_sword"]}}),
    "runic_axe": ("Machado Rúnico", 1, {**WEAPON(9, "axe", 1400), "minecraft:rarity": "epic", "minecraft:tags": {"tags": ["minecraft:is_axe"]}}),
    "gale_spear": ("Lança dos Ventos", 1, {**WEAPON(10, "sword", 1300), "minecraft:rarity": "epic"}),
    "noctambula": ("Noctâmbula", 1, {**WEAPON(9, "sword", 1400), "minecraft:rarity": "epic", "minecraft:tags": {"tags": ["minecraft:is_sword"]}}),
    "rosa_negra": ("Rosa Negra", 1, {**WEAPON(10, "sword", 1400), "minecraft:rarity": "epic", "minecraft:tags": {"tags": ["minecraft:is_sword"]}}),
    "goela_fornalha": ("Goela da Fornalha", 1, {**WEAPON(9, "axe", 1400), "minecraft:rarity": "epic", "minecraft:tags": {"tags": ["minecraft:is_axe"]}}),
    "estilhaco": ("Estilhaço do Espelho", 1, {**WEAPON(7, "sword", 1300), "minecraft:rarity": "epic"}),
    "ceifa_inverno": ("Ceifadora do Inverno", 1, {**WEAPON(10, "sword", 1500), "minecraft:rarity": "epic"}),
    "punho_colosso": ("Punho do Colosso", 1, {**WEAPON(10, "sword", 1600), "minecraft:rarity": "epic"}),
    "espinha_dragao": ("Espinha do Dragão", 1, {**WEAPON(10, "sword", 1400), "minecraft:rarity": "epic"}),
    "coral_abissal": ("Coral Abissal", 1, {**WEAPON(9, "sword", 1400), "minecraft:rarity": "epic"}),
    "epitafio": ("Epitáfio", 1, {**WEAPON(13, "sword", 1700), "minecraft:rarity": "epic", "minecraft:tags": {"tags": ["minecraft:is_sword"]}}),
    "sol_morto": ("Sol Morto", 1, {**WEAPON(12, "sword", 1700), "minecraft:rarity": "epic", "minecraft:tags": {"tags": ["minecraft:is_sword"]}}),
    "rei_partido": ("Rei Partido", 1, {**WEAPON(8, "sword", 1400), "minecraft:rarity": "epic", "minecraft:tags": {"tags": ["minecraft:is_sword"]}}),
    "asa_corvo": ("Asa do Corvo", 1, {**WEAPON(8, "sword", 1400), "minecraft:rarity": "epic", "minecraft:tags": {"tags": ["minecraft:is_sword"]}}),
    "luvas_pistao": ("Pistão", 1, {**WEAPON(7, "sword", 1500), "minecraft:rarity": "epic", "minecraft:tags": {"tags": ["minecraft:is_sword"]}}),
    "dawn_mace": ("Maça da Aurora", 1, {**WEAPON(10, "sword", 1500), "minecraft:rarity": "epic"}),
}
# 0.16.7: escudos de mão esquerda (modelo e ícone: gen_escudos.py; bloquear e aparar são das regras). Sem minecraft:cooldown
for _id, _nome, _dur, _raro, _rep in (("broquel", "Broquel", 250, "common", "iron_ingot"), ("cavaleiro", "Escudo de Cavaleiro", 420, "uncommon", "iron_ingot"),
                                      ("torre", "Escudo de Torre", 640, "uncommon", "iron_ingot"), ("portao", "Portão do Carcereiro", 900, "epic", "iron_ingot"),
                                      ("lua", "Escudo da Meia-Lua", 800, "epic", "amethyst_shard")):
    ITEMS[f"escudo_{_id}"] = (_nome, 1, {"minecraft:allow_off_hand": True, "minecraft:durability": {"max_durability": _dur}, "minecraft:rarity": _raro,
                                         "minecraft:repairable": {"repair_items": [{"items": [f"minecraft:{_rep}"], "repair_amount": _dur // 4}]}})
# 0.16.14: os três escudos simples; o de madeira conserta com qualquer tábua
for _id, _nome, _dur, _rep in (("madeira", "Escudo de Madeira", 125, {"tags": "q.any_tag('minecraft:planks')"}), ("ferrado", "Escudo Ferrado", 250, "minecraft:iron_ingot"),
                               ("ferro", "Escudo de Ferro", 330, "minecraft:iron_ingot")):
    ITEMS[f"escudo_{_id}"] = (_nome, 1, {"minecraft:allow_off_hand": True, "minecraft:durability": {"max_durability": _dur}, "minecraft:rarity": "common",
                                         "minecraft:repairable": {"repair_items": [{"items": [_rep], "repair_amount": _dur // 4}]}})
# artefatos flutuantes: sem cooldown e sem modelo na mão (o que flutua é desenhado no jogador, gen_artefatos.py)
for _id, _nome in (("fogo", "Braseiro da Serpente"), ("gelo", "Lágrima da Lua Partida"), ("raio", "Coração do Trovão"), ("sombra", "Olho do Abismo"), ("arcano", "Centelha do Aprendiz")):
    ITEMS[f"artefato_{_id}"] = (_nome, 1, {"minecraft:allow_off_hand": True, "minecraft:rarity": "common" if _id == "arcano" else "epic"})
# 0.15.53: os artefatos de história (conquistados, nunca vendidos)
for _id, _nome in (("tempo", "A Hora Que Faltou"), ("maldicao", "Boneco das Mágoas"), ("musica", "Caixinha da Última Valsa"), ("vida", "Botão da Primeira Manhã"),
                   ("destino", "As Cinco Sinas"), ("almas", "Lanterna da Alma Só"), ("mascara", "Rosto do Último Ato")):
    ITEMS[f"artefato_{_id}"] = (_nome, 1, {"minecraft:allow_off_hand": True, "minecraft:rarity": "epic"})
# instrumentos do Bardo (src/magia/bardo.ts): só na mão principal
for _id, _nome, _raro in (("violino_tempestade", "Violino da Tempestade", "common"), ("tambores_tempestade", "Tambores da Tempestade", "uncommon"),
                          ("sinos_carrilhao", "Sinos do Carrilhão", "rare"), ("harpa_fiandeira", "Harpa da Fiandeira", "rare")):
    ITEMS[_id] = (_nome, 1, {"minecraft:hand_equipped": True, "minecraft:rarity": _raro})
# adaga e alabarda (0.13.19): material -> (nome, dano da espada, durabilidade, ingrediente)
MATERIAIS = {
    "madeira": ("Madeira", 5, 60, {"tag": "minecraft:planks"}), "pedra": ("Pedra", 6, 132, {"tag": "minecraft:stone_tool_materials"}),
    "cobre": ("Cobre", 6, 191, {"item": "minecraft:copper_ingot"}), "ferro": ("Ferro", 7, 251, {"item": "minecraft:iron_ingot"}),
    "ouro": ("Ouro", 5, 33, {"item": "minecraft:gold_ingot"}), "diamante": ("Diamante", 8, 1562, {"item": "minecraft:diamond"}),
    "netherite": ("Netherite", 9, 2032, {"item": "minecraft:netherite_ingot"}),
}
for _m, (_nome, _dano, _dur, _ing) in MATERIAIS.items():
    for _arma, _n, _d in (("adaga", "Adaga", -2), ("alabarda", "Alabarda", 1), ("maca", "Maça", 1), ("katana", "Katana", 0), ("espadona", "Espadona", 2), ("espada_curta", "Espada Curta", -1), ("machadinha", "Machadinha", -1), ("luvas", "Luvas", -2), ("foice", "Foice", 1)):
        _tags = ["minecraft:is_sword"] + (["minecraft:transformable_items"] if _m == "diamante" else [])
        _rep = {"items": [_ing["item"] if "item" in _ing else {"tags": f"q.any_tag('{_ing['tag']}')"}], "repair_amount": round(_dur / 4)}
        ITEMS[f"{_arma}_{_m}"] = (f"{_n} de {_nome}", 1, {**WEAPON(_dano + _d, "sword", _dur), "minecraft:rarity": "common", "minecraft:repairable": {"repair_items": [_rep]},
                                                          "minecraft:tags": {"tags": _tags}})
# 0.16.2: foices lendárias, com a raridade e a durabilidade da Ceifadora do Inverno. Sem baú, loja nem receita até o Luis aprovar o lugar delas
for _id, _nome in (("colheita_estrelas", "Colheita de Estrelas"), ("ultimo_sineiro", "Foice do Sineiro")):
    ITEMS[_id] = (_nome, 1, {**WEAPON(10, "sword", 1500), "minecraft:rarity": "epic"})
# arcos e armas de fogo (0.13.30): quem dispara é o script (src/combat/distancia.ts)
def DISPARA(slot, dur, usa=None, raro="common"):
    return {"minecraft:durability": {"max_durability": dur}, "minecraft:enchantable": {"slot": slot, "value": 10}, "minecraft:rarity": raro,
            **({"minecraft:use_modifiers": {"use_duration": usa, "movement_modifier": 0.55}} if usa else {})}
ITEMS.update({
    "arco_curto": ("Arco Curto", 1, DISPARA("bow", 420, 3600.0)),
    "arco_longo": ("Arco Longo", 1, DISPARA("bow", 520, 3600.0)),
    "mosquete": ("Mosquete", 1, DISPARA("bow", 360, None, "uncommon")),
    "bacamarte": ("Bacamarte", 1, DISPARA("bow", 320, None, "uncommon")),
    "pistola": ("Pistola de Pederneira", 1, DISPARA("bow", 300, None, "uncommon")),
    "rifle_bobina": ("Rifle de Bobina", 1, DISPARA("bow", 640, None, "rare")),
    "repetidor": ("Repetidor a Vapor", 1, DISPARA("bow", 900, 3600.0, "rare")),
    "asa_osso": ("Asa e Osso", 1, DISPARA("bow", 900, 3600.0, "epic")),
    "orgao": ("Órgão da Catedral", 1, DISPARA("bow", 900, None, "epic")),
    # 0.16.9
    "arco_roldanas": ("Arco de Roldanas", 1, DISPARA("bow", 640, 3600.0, "rare")),
    "besta_manivela": ("Besta de Manivela", 1, DISPARA("bow", 700, 3600.0, "uncommon")),
    "revolver_engrenagens": ("Revólver de Engrenagens", 1, DISPARA("bow", 600, None, "uncommon")),
    "arpao_vapor": ("Arpão a Vapor", 1, DISPARA("bow", 500, None, "rare")),
    "morteiro_mao": ("Morteiro de Mão", 1, DISPARA("bow", 400, None, "rare")),
    "flecha_fogo": ("Flecha de Fogo", 64, {}),
    "flecha_gelo": ("Flecha de Gelo", 64, {}),
    "flecha_fumaca": ("Flecha de Fumaça", 64, {}),
    "bala_chumbo": ("Bala de Chumbo", 64, {}),
    "celula_raio": ("Célula de Raio", 64, {}),
})
# 0.15: poções. Comida sem nutrição para o "segurar e beber" existir em toda plataforma; o efeito é de src/magia/pocoes.ts
for _id, _nome, _tipo in (("pocao_cura_1", "Poção de Cura Menor", "cura"), ("pocao_cura_2", "Poção de Cura", "cura"), ("pocao_cura_3", "Poção de Cura Maior", "cura"),
                          ("pocao_mana", "Poção de Mana", "mana"), ("pocao_folego", "Poção de Fôlego", "folego")):
    ITEMS[_id] = (_nome, 8, {
        "minecraft:food": {"nutrition": 0, "saturation_modifier": 0.0, "can_always_eat": True},
        "minecraft:use_animation": "drink",
        "minecraft:use_modifiers": {"use_duration": 1.2, "movement_modifier": 0.5},
        "minecraft:cooldown": {"category": f"fendas_pocao_{_tipo}", "duration": 0.05},
    })

# 0.15.54: preparos da Alquimia (efeitos em src/magia/preparos_efeitos.ts; ícones em gen_preparos.py).
# Um por vaga: a força (FORCA_ITEM) fica na propriedade dinâmica do item, e o jogo só a aceita no que não empilha.
def _BEBE(seg, gesto="drink"):
    return {"minecraft:food": {"nutrition": 0, "saturation_modifier": 0.0, "can_always_eat": True},
            "minecraft:use_animation": gesto, "minecraft:use_modifiers": {"use_duration": seg, "movement_modifier": 0.5}}
_ARREMESSA = {"minecraft:cooldown": {"category": "fendas_frasco", "duration": 1.5}}
for _id, _nome, _extra in (
    ("elixir_prata", "Sangue de Prata", _BEBE(1.2)), ("elixir_coruja", "Olho de Coruja", _BEBE(1.2)),
    ("oleo_fogo", "Óleo de Brasa", _BEBE(1.6, "brush")), ("oleo_gelo", "Óleo de Geada", _BEBE(1.6, "brush")), ("oleo_sagrado", "Óleo Sagrado", _BEBE(1.6, "brush")),
    ("frasco_nevoa", "Frasco de Névoa", _ARREMESSA), ("frasco_acido", "Frasco de Ácido", _ARREMESSA), ("frasco_gelo", "Frasco de Gelo", _ARREMESSA),
    ("bruxa_trocapele", "Troca-Pele", _BEBE(1.6)), ("bruxa_sapo", "Beijo do Sapo", _BEBE(1.6)), ("bruxa_mentira", "Filtro da Mentira", _BEBE(1.6)), ("bruxa_lua", "Lágrima da Lua", _BEBE(1.6)),
    ("borra", "Borra do Caldeirão", _BEBE(1.6)),
):
    ITEMS[_id] = (_nome, 1, _extra)

# 0.16.9: até o desenho próprio existir, o ícone é o de um item parecido
# conserto na bigorna. Especiais: o material do chefe que as guarda (metade) ou diamante (um quarto); as outras, o da receita
def _conserto(iid, lista):
    ITEMS[iid][2]["minecraft:repairable"] = {"repair_items": [
        {"items": [mat], "repair_amount": ITEMS[iid][2]["minecraft:durability"]["max_durability"] // parte} for mat, parte in lista]}

for _mat, _armas in (("coracao_geada", "ceifa_inverno gale_spear noctambula"), ("espinho_ancestral", "rosa_negra asa_osso runic_axe"),
                     ("carapaca_verme", "espinha_dragao punho_colosso sol_morto"), ("relicario_profanado", "orgao coral_abissal dawn_mace asa_corvo colheita_estrelas"),
                     ("ferro_coroado", "celeste_sword estilhaco epitafio rei_partido ultimo_sineiro"), ("engrenagem_roubada", "goela_fornalha luvas_pistao arco_roldanas arpao_vapor morteiro_mao")):
    for _a in _armas.split():
        _conserto(_a, [(f"fendas:{_mat}", 2), ("minecraft:diamond", 4)])
for _mat, _armas in (("string", "arco_curto arco_longo"), ("iron_ingot", "besta_manivela mosquete pistola repetidor"), ("copper_ingot", "bacamarte revolver_engrenagens rifle_bobina")):
    for _a in _armas.split():
        _conserto(_a, [(f"minecraft:{_mat}", 4)])

for iid, (name, stack, extra) in ITEMS.items():
    comps = {"minecraft:icon": f"fendas_{iid}", "minecraft:display_name": {"value": name}, "minecraft:max_stack_size": stack}
    comps.update(extra)
    w(BP / "items" / f"{iid}.json", {"format_version": "1.21.60", "minecraft:item": {"description": {"identifier": f"fendas:{iid}", "menu_category": {"category": "items"}}, "components": comps}})

# ---------------- receitas ----------------
def shaped(rid, pattern, key, result, count=1):
    w(BP / "recipes" / f"{rid}.json", {"format_version": "1.21.60", "minecraft:recipe_shaped": {
        "description": {"identifier": f"fendas:{rid}"}, "tags": ["crafting_table"], "pattern": pattern,
        "key": {k: {"item": v} for k, v in key.items()}, "unlock": [{"item": v} for v in list(key.values())[:1]],
        "result": {"item": result, "count": count}}})

def sem_forma(rid, ingredientes, result):
    w(BP / "recipes" / f"{rid}.json", {"format_version": "1.21.60", "minecraft:recipe_shapeless": {
        "description": {"identifier": f"fendas:{rid}"}, "tags": ["crafting_table"],
        "ingredients": [{"item": f"minecraft:{i}"} for i in ingredientes], "unlock": [{"item": "minecraft:glass_bottle"}],
        "result": {"item": result, "count": 1}}})

# espelhadas em POCOES (src/magia/pocoes.ts); a sim fabrica cada uma
for _id, _ing in (("pocao_cura_1", ["apple"]), ("pocao_cura_2", ["apple", "red_mushroom"]), ("pocao_cura_3", ["apple", "red_mushroom", "gold_nugget"]),
                  ("pocao_mana", ["lapis_lazuli"]), ("pocao_folego", ["sugar"])):
    sem_forma(_id, ["glass_bottle", *_ing], f"fendas:{_id}")

shaped("fragmento_fenda", ["FLF", "LPL", "FLF"], {"F": "minecraft:feather", "L": "minecraft:lapis_lazuli", "P": "minecraft:ender_pearl"}, "fendas:fragmento_fenda")
shaped("emblema", [" G ", "GBG", " G "], {"G": "minecraft:gold_ingot", "B": "minecraft:book"}, "fendas:emblema")
shaped("diario", ["FB"], {"F": "minecraft:feather", "B": "minecraft:book"}, "fendas:diario")

_V = lambda **k: {a: f"minecraft:{b}" for a, b in k.items()}
shaped("arco_curto", [" SF", "SGF", " SF"], _V(S="stick", F="string", G="gold_nugget"), "fendas:arco_curto")
shaped("arco_longo", ["SF ", "L F", "SF "], _V(S="stick", F="string", L="leather"), "fendas:arco_longo")
# catalisadores básicos: os outros vêm do Mercador e dos chefes
shaped("cajado_aprendiz", ["  A", " S ", "S  "], _V(A="amethyst_shard", S="stick"), "fendas:cajado_aprendiz")
shaped("selo_sagrado", [" F ", "NGN", " N "], _V(G="gold_ingot", F="string", N="gold_nugget"), "fendas:selo_sagrado")
shaped("varinha_aprendiz", ["A", "F", "S"], _V(A="amethyst_shard", F="feather", S="stick"), "fendas:varinha_aprendiz")
shaped("artefato_arcano", [" C ", "SAS", " C "], _V(A="amethyst_shard", C="copper_ingot", S="stick"), "fendas:artefato_arcano")
shaped("item_vassoura_bruxa", [" S ", " T ", "WFW"], _V(S="stick", T="string", W="wheat", F="feather"), "fendas:item_vassoura_bruxa")
shaped("bala_chumbo", ["IP", "PI"], _V(I="iron_nugget", P="gunpowder"), "fendas:bala_chumbo", 8)
shaped("celula_raio", [" C ", "RAR", " C "], _V(C="copper_ingot", R="redstone", A="amethyst_shard"), "fendas:celula_raio", 8)
shaped("mosquete", ["  I", "FI ", "LG "], _V(I="iron_ingot", F="flint_and_steel", L="dark_oak_log", G="gold_ingot"), "fendas:mosquete")
shaped("bacamarte", [" CC", "FC ", "L  "], _V(C="copper_ingot", F="flint_and_steel", L="spruce_log"), "fendas:bacamarte")
shaped("pistola", ["FI", "LG"], _V(I="iron_ingot", F="flint_and_steel", L="dark_oak_log", G="gold_ingot"), "fendas:pistola")
shaped("rifle_bobina", [" BC", "RDB", "IR "], _V(B="copper_block", C="lightning_rod", R="redstone_block", D="diamond", I="iron_block"), "fendas:rifle_bobina")
shaped("repetidor", ["III", "BFD", "LP "], _V(I="iron_block", B="copper_block", F="blast_furnace", D="diamond", L="dark_oak_log", P="piston"), "fendas:repetidor")

# 0.16.9: a besta e o revólver têm receita; roldanas, arpão e morteiro esperam um lugar no mundo (GUARDADAS)
shaped("besta_manivela", ["ISI", "FCF", " L "], _V(I="iron_ingot", S="stick", F="string", C="copper_ingot", L="spruce_log"), "fendas:besta_manivela")
shaped("revolver_engrenagens", ["CII", "FC ", "L  "], _V(C="copper_ingot", I="iron_ingot", F="flint_and_steel", L="dark_oak_log"), "fendas:revolver_engrenagens")
# flechas especiais: quatro flechas em volta do ingrediente
for _id, _ing in (("flecha_fogo", "coal"), ("flecha_gelo", "snowball"), ("flecha_fumaca", "gunpowder")):
    shaped(_id, [" A ", "AXA", " A "], _V(A="arrow", X=_ing), f"fendas:{_id}", 4)

shaped("violino_tempestade", [" AS", " TS", "P  "], _V(A="amethyst_shard", S="stick", T="string", P="copper_ingot"), "fendas:violino_tempestade")
shaped("tambores_tempestade", ["LLL", "PCP", "PPP"], {"L": "minecraft:leather", "P": "minecraft:oak_planks", "C": "minecraft:copper_ingot"}, "fendas:tambores_tempestade")

# 0.16.7: só os três escudos comuns têm receita; os especiais esperam um lugar no mundo (GUARDADAS em build/scaling.ts)
shaped("escudo_broquel", [" I ", "ILI", " I "], _V(I="iron_ingot", L="leather"), "fendas:escudo_broquel")
shaped("escudo_cavaleiro", ["ILI", "III", " I "], _V(I="iron_ingot", L="leather"), "fendas:escudo_cavaleiro")
shaped("escudo_torre", ["IPI", "IBI", "IPI"], _V(I="iron_ingot", P="dark_oak_planks", B="iron_block"), "fendas:escudo_torre")
# 0.16.14: os simples. Tábua é por etiqueta (qualquer madeira, até misturada). Nenhum repete padrão do jogo: o ["PIP","PPP"," P "] é o escudo dele
for _id, _padrao, _chaves, _abre in (("madeira", ["SPS", "PPP", " P "], "SP", "stick"), ("ferrado", ["PPP", "III", " P "], "PI", "iron_ingot"),
                                     ("ferro", ["I I", "I I", " I "], "I", "iron_ingot")):
    _ing = {"P": {"tag": "minecraft:planks"}, "S": {"item": "minecraft:stick"}, "I": {"item": "minecraft:iron_ingot"}}
    w(BP / "recipes" / f"escudo_{_id}.json", {"format_version": "1.21.60", "minecraft:recipe_shaped": {
        "description": {"identifier": f"fendas:escudo_{_id}"}, "tags": ["crafting_table"], "pattern": _padrao,
        "key": {k: _ing[k] for k in _chaves}, "unlock": [{"item": f"minecraft:{_abre}"}], "result": {"item": f"fendas:escudo_{_id}", "count": 1}}})

def receita_arma(rid, padrao, ing):
    w(BP / "recipes" / f"{rid}.json", {"format_version": "1.21.60", "minecraft:recipe_shaped": {
        "description": {"identifier": f"fendas:{rid}"}, "tags": ["crafting_table"], "pattern": padrao,
        "key": {"M": ing, "S": {"item": "minecraft:stick"}}, "unlock": [{"item": "minecraft:stick"}], "result": {"item": f"fendas:{rid}", "count": 1}}})

for _m, (_nome, _dano, _dur, _ing) in MATERIAIS.items():
    for _arma, _padrao in (("adaga", [" M", "S "]), ("alabarda", ["MM ", "MSM", " S "]), ("maca", ["MMM", "MSM", " S "]), ("katana", ["  M", " M ", "S  "]), ("espadona", [" MM", "MMM", "SM "]), ("espada_curta", ["M ", "MS"]), ("machadinha", ["MM", "S "]), ("luvas", ["M M", "S S"]), ("foice", ["MMM", "  S", "  S"])):
        if _m != "netherite":
            receita_arma(f"{_arma}_{_m}", _padrao, _ing)
            continue
        w(BP / "recipes" / f"{_arma}_netherite.json", {"format_version": "1.21.60", "minecraft:recipe_smithing_transform": {
            "description": {"identifier": f"fendas:{_arma}_netherite"}, "tags": ["smithing_table"], "template": "minecraft:netherite_upgrade_smithing_template",
            "base": f"fendas:{_arma}_diamante", "addition": "minecraft:netherite_ingot", "result": f"fendas:{_arma}_netherite"}})

# ---------------- entidade: Zéfira ----------------
w(BP / "entities" / "zefira.json", {
    "format_version": "1.21.60",
    "minecraft:entity": {
        "description": {"identifier": "fendas:zefira", "is_spawnable": True, "is_summonable": True, "is_experimental": False},
        "components": {
            "minecraft:type_family": {"family": ["zefira", "monster", "mob", "boss"]},
            "minecraft:health": {"value": 300, "max": 300},
            "minecraft:attack": {"damage": 7},
            "minecraft:movement": {"value": 0.27},
            "minecraft:movement.basic": {},
            "minecraft:jump.static": {},
            "minecraft:navigation.walk": {"can_path_over_water": False, "avoid_water": True, "avoid_damage_blocks": True},
            "minecraft:collision_box": {"width": 1.1, "height": 3.6},
            "minecraft:scale": {"value": 1.0},
            "minecraft:physics": {},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:fire_immune": {},
            "minecraft:persistent": {},
            "minecraft:follow_range": {"value": 48, "max": 48},
            "minecraft:boss": {"should_darken_sky": False, "hud_range": 48},
            "minecraft:nameable": {"always_show": True, "allow_name_tag_renaming": False},
            "minecraft:behavior.nearest_attackable_target": {"priority": 1, "must_see": False, "reselect_targets": True, "within_radius": 40,
                "entity_types": [{"filters": {"test": "is_family", "subject": "other", "value": "player"}, "max_dist": 40}]},
            "minecraft:behavior.hurt_by_target": {"priority": 1},
            "minecraft:behavior.melee_attack": {"priority": 2, "speed_multiplier": 1.15, "track_target": True},
            "minecraft:behavior.look_at_player": {"priority": 7, "look_distance": 16},
            "minecraft:behavior.random_stroll": {"priority": 8, "speed_multiplier": 0.7},
        },
    },
})

# geometria original: rainha alada flutuando (sem pernas), textura 128x64
def cube(origin, size, uv, pivot=None, rot=None, inflate=0):
    c = {"origin": origin, "size": size, "uv": uv}
    if inflate: c["inflate"] = inflate
    return c

geo = {
    "format_version": "1.12.0",
    "minecraft:geometry": [{
        "description": {"identifier": "geometry.fendas.zefira", "texture_width": 128, "texture_height": 64,
                        "visible_bounds_width": 4, "visible_bounds_height": 5, "visible_bounds_offset": [0, 3, 0]},
        "bones": [
            {"name": "root", "pivot": [0, 0, 0]},
            {"name": "robe", "parent": "root", "pivot": [0, 14, 0], "cubes": [
                cube([-5, 4, -3], [10, 10, 6], [0, 32]),
                cube([-3, 0, -3], [6, 4, 6], [64, 48]),
            ]},
            {"name": "body", "parent": "root", "pivot": [0, 26, 0], "cubes": [cube([-4, 14, -2], [8, 12, 4], [16, 16])]},
            {"name": "head", "parent": "body", "pivot": [0, 26, 0], "cubes": [
                cube([-4, 26, -4], [8, 8, 8], [0, 0]),
                cube([-3, 34, -1], [1, 5, 1], [32, 0]),
                cube([-0.5, 34, -1], [1, 6, 1], [36, 0]),
                cube([2, 34, -1], [1, 5, 1], [40, 0]),
            ]},
            {"name": "rightArm", "parent": "body", "pivot": [-5, 24, 0], "cubes": [cube([-7, 13, -2], [3, 12, 4], [40, 16])]},
            {"name": "leftArm", "parent": "body", "pivot": [5, 24, 0], "cubes": [cube([4, 13, -2], [3, 12, 4], [40, 32])]},
            {"name": "rightWing", "parent": "body", "pivot": [-2, 24, 2], "rotation": [0, -25, 0], "cubes": [cube([-3, 10, 2], [1, 16, 10], [64, 0])]},
            {"name": "leftWing", "parent": "body", "pivot": [2, 24, 2], "rotation": [0, 25, 0], "cubes": [cube([2, 10, 2], [1, 16, 10], [88, 0])]},
        ],
    }],
}
w(RP / "models" / "entity" / "zefira.geo.json", geo)

w(RP / "animations" / "zefira.animation.json", {
    "format_version": "1.8.0",
    "animations": {
        "animation.fendas.zefira.idle": {"loop": True, "bones": {
            "root": {"position": [0, "math.sin(query.life_time * 90) * 1.2 + 2", 0]},
            "robe": {"rotation": ["math.sin(query.life_time * 120) * 4", 0, "math.cos(query.life_time * 100) * 3"]},
            "rightWing": {"rotation": [0, "-25 - math.sin(query.life_time * 160) * 18", 0]},
            "leftWing": {"rotation": [0, "25 + math.sin(query.life_time * 160) * 18", 0]},
            "rightArm": {"rotation": ["math.sin(query.life_time * 80) * 6", 0, "10 + math.sin(query.life_time * 70) * 4"]},
            "leftArm": {"rotation": ["-math.sin(query.life_time * 80) * 6", 0, "-10 - math.sin(query.life_time * 70) * 4"]},
        }},
        "animation.fendas.zefira.move": {"loop": True, "bones": {
            "body": {"rotation": ["query.modified_move_speed * 15", 0, 0]},
            "robe": {"rotation": ["query.modified_move_speed * 25", 0, 0]},
        }},
        "animation.fendas.zefira.look": {"loop": True, "bones": {
            "head": {"rotation": ["query.target_x_rotation", "query.target_y_rotation", 0]},
        }},
        "animation.fendas.zefira.attack": {"loop": True, "bones": {
            "rightArm": {"rotation": ["-math.sin(variable.attack_time * 180) * 120", 0, 0]},
            "leftArm": {"rotation": ["-math.sin(variable.attack_time * 180) * 120", 0, 0]},
        }},
    },
})

w(RP / "entity" / "zefira.entity.json", {
    "format_version": "1.10.0",
    "minecraft:client_entity": {"description": {
        "identifier": "fendas:zefira",
        "materials": {"default": "entity_alphatest"},
        "textures": {"default": "textures/entity/zefira"},
        "geometry": {"default": "geometry.fendas.zefira"},
        "animations": {"idle": "animation.fendas.zefira.idle", "move": "animation.fendas.zefira.move",
                       "look": "animation.fendas.zefira.look", "attack": "animation.fendas.zefira.attack"},
        "scripts": {"scale": "1.7", "animate": ["idle", "move", "look", "attack"]},
        "render_controllers": ["controller.render.default"],
        "spawn_egg": {"base_color": "#cfe8ff", "overlay_color": "#2b4a7a"},
    }},
})

# ---------------- textos ----------------
names = {iid: n for iid, (n, _s, _e) in ITEMS.items()}
lang = [f"item.fendas:{k}.name={v}" for k, v in names.items()]
lang += ["entity.fendas:zefira.name=Zéfira, a Rainha da Tempestade", "item.spawn_egg.entity.fendas:zefira.name=Invocar Zéfira",
         "dimension.fendas:arquipelago=Arquipélago Celeste", "dimension.fendas:expedicoes=Ruínas Celestes"]
for code in ["pt_BR", "en_US"]:
    p = RP / "texts" / f"{code}.lang"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(lang) + "\n", encoding="utf-8")
w(RP / "texts" / "languages.json", ["pt_BR", "en_US"])

# ---------------- texturas ----------------
w(RP / "textures" / "item_texture.json", {"resource_pack_name": "fendas", "texture_name": "atlas.items",
    "texture_data": {f"fendas_{k}": {"textures": f"textures/items/{k}"} for k in ITEMS}})

rnd = random.Random(7)

def px(img, pts, color):
    for x, y in pts:
        if 0 <= x < img.width and 0 <= y < img.height:
            img.putpixel((x, y), color)

def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3]) + ((c[3],) if len(c) == 4 else (255,))

def save_item(name, draw_fn):
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    draw_fn(img, ImageDraw.Draw(img))
    p = RP / "textures" / "items" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.save(p)

OUT = (30, 30, 40, 255)

def emblema(img, d):
    d.polygon([(8, 1), (14, 4), (13, 11), (8, 15), (3, 11), (2, 4)], fill=(214, 170, 60, 255), outline=OUT)
    d.polygon([(8, 4), (11, 6), (10, 10), (8, 12), (6, 10), (5, 6)], fill=(70, 130, 200, 255))
    px(img, [(8, 6), (8, 7), (7, 8), (9, 8), (8, 9)], (230, 240, 255, 255))
save_item("emblema", emblema)

def diario(img, d):
    d.rectangle([3, 2, 12, 14], fill=(120, 72, 40, 255), outline=OUT)
    d.rectangle([4, 3, 4, 13], fill=(90, 52, 28, 255))
    d.rectangle([6, 5, 11, 7], fill=(220, 200, 150, 255))
    d.line([(13, 1), (10, 9)], fill=(240, 240, 250, 255))
    px(img, [(14, 1), (12, 3)], (200, 220, 240, 255))
save_item("diario", diario)

def fragmento(img, d):
    d.polygon([(8, 0), (12, 6), (9, 15), (5, 9), (6, 4)], fill=(120, 60, 200, 255), outline=OUT)
    d.polygon([(8, 2), (10, 6), (8, 12), (7, 6)], fill=(110, 220, 255, 255))
    px(img, [(8, 4), (8, 5)], (255, 255, 255, 255))
save_item("fragmento_fenda", fragmento)

def chave(img, d):
    d.ellipse([1, 1, 7, 7], fill=(190, 200, 215, 255), outline=OUT)
    d.ellipse([3, 3, 5, 5], fill=(60, 160, 230, 255))
    d.line([(6, 6), (14, 14)], fill=(190, 200, 215, 255), width=2)
    px(img, [(12, 14), (13, 12), (10, 12), (11, 10)], (150, 160, 175, 255))
save_item("chave_expedicao", chave)

def pena(img, d):
    d.polygon([(12, 1), (14, 3), (9, 10), (5, 12), (4, 11), (6, 7)], fill=(175, 215, 250, 255), outline=(70, 110, 160, 255))
    d.line([(13, 2), (3, 14)], fill=(245, 250, 255, 255))
    px(img, [(10, 5), (8, 8), (11, 3)], (120, 170, 230, 255))
save_item("pena_celeste", pena)

def cristal(img, d):
    d.polygon([(8, 1), (13, 7), (8, 15), (3, 7)], fill=(120, 230, 240, 255), outline=OUT)
    d.polygon([(8, 3), (10, 7), (8, 12), (6, 7)], fill=(200, 255, 255, 255))
save_item("cristal_brisa", cristal)

def selo(img, d):
    d.ellipse([1, 1, 14, 14], fill=(50, 90, 160, 255), outline=OUT)
    d.ellipse([4, 4, 11, 11], outline=(180, 220, 255, 255))
    d.arc([5, 5, 10, 10], 0, 270, fill=(255, 255, 255, 255))
save_item("selo_vento", selo)

def coracao(img, d):
    d.polygon([(8, 14), (2, 7), (3, 3), (6, 2), (8, 4), (10, 2), (13, 3), (14, 7)], fill=(60, 90, 170, 255), outline=OUT)
    d.line([(9, 3), (7, 8), (10, 8), (7, 13)], fill=(255, 225, 90, 255))
save_item("coracao_tempestade", coracao)

def cajado(img, d):
    d.line([(3, 14), (11, 4)], fill=(110, 80, 50, 255), width=2)
    d.ellipse([9, 0, 15, 6], fill=(110, 220, 255, 255), outline=OUT)
    px(img, [(12, 2)], (255, 255, 255, 255))
save_item("cajado_ventania", cajado)

def cajado_apr(img, d):
    d.line([(3, 14), (11, 5)], fill=(130, 95, 60, 255), width=2)
    d.line([(10, 3), (13, 2)], fill=(130, 95, 60, 255))
    d.ellipse([10, 1, 14, 5], fill=(140, 120, 255, 255), outline=OUT)
    px(img, [(12, 2)], (235, 225, 255, 255))
    px(img, [(6, 11), (8, 9)], (90, 65, 40, 255))
save_item("cajado_aprendiz", cajado_apr)

def selo_sag(img, d):
    d.ellipse([2, 3, 13, 14], fill=(205, 165, 60, 255), outline=OUT)
    d.ellipse([4, 5, 11, 12], fill=(250, 225, 120, 255))
    d.line([(7, 6), (7, 11)], fill=(255, 250, 220, 255))
    d.line([(5, 8), (9, 8)], fill=(255, 250, 220, 255))
    d.line([(7, 0), (7, 3)], fill=(120, 80, 40, 255))
save_item("selo_sagrado", selo_sag)

def pergaminho(img, d):
    d.rectangle([3, 3, 12, 12], fill=(230, 210, 160, 255), outline=(120, 90, 50, 255))
    d.rectangle([2, 2, 13, 3], fill=(170, 120, 70, 255))
    d.rectangle([2, 12, 13, 13], fill=(170, 120, 70, 255))
    for y in (5, 7, 9):
        d.line([(5, y), (10, y)], fill=(120, 80, 140, 255))
    px(img, [(11, 10)], (200, 40, 40, 255))
save_item("pergaminho", pergaminho)

def pedra_mem(img, d):
    d.polygon([(8, 1), (14, 6), (12, 14), (4, 14), (2, 6)], fill=(70, 60, 120, 255), outline=OUT)
    d.polygon([(8, 4), (11, 7), (10, 11), (6, 11), (5, 7)], fill=(150, 200, 255, 255))
    px(img, [(8, 6), (7, 8)], (255, 255, 255, 255))
save_item("pedra_memoria", pedra_mem)

def staff(gem, glow, wood=(110, 80, 55, 255)):
    def f(img, d):
        d.line([(3, 14), (11, 5)], fill=wood, width=2)
        d.line([(9, 3), (14, 2)], fill=shade(wood, 0.8))
        d.line([(10, 1), (13, 6)], fill=shade(wood, 0.8))
        d.ellipse([10, 1, 14, 5], fill=gem, outline=OUT)
        px(img, [(12, 2)], glow)
    return f
save_item("cajado_erudito", staff((90, 140, 255, 255), (230, 240, 255, 255), (70, 55, 90, 255)))
save_item("cajado_tormenta", staff((120, 230, 255, 255), (255, 255, 200, 255), (60, 70, 90, 255)))

def seal(rim, face, mark):
    def f(img, d):
        d.ellipse([2, 3, 13, 14], fill=rim, outline=OUT)
        d.ellipse([4, 5, 11, 12], fill=face)
        d.ellipse([6, 7, 9, 10], fill=mark)
        d.line([(7, 0), (7, 3)], fill=(120, 80, 40, 255))
    return f
save_item("cajado_ossos", staff((200, 220, 192, 255), (240, 252, 230, 255), (205, 190, 150, 255)))
save_item("cajado_familiares", staff((212, 112, 44, 255), (255, 191, 46, 255), (85, 64, 42, 255)))
# provisórios: o gen_armas grava por cima o ícone 32x32 de cada uma
for _k, _gema in (("aprendiz", (100, 170, 230, 255)), ("lua", (225, 235, 255, 255)), ("bruxa", (90, 210, 90, 255)), ("estrelas", (255, 215, 90, 255))):
    save_item(f"varinha_{_k}", staff(_gema, (255, 255, 255, 255)))
save_item("selo_aurora", seal((235, 190, 80, 255), (255, 235, 170, 255), (255, 140, 60, 255)))
save_item("selo_eclipse", seal((60, 50, 90, 255), (25, 20, 40, 255), (230, 200, 120, 255)))

def cinza(img, d):
    d.ellipse([3, 6, 13, 14], fill=(70, 65, 70, 255), outline=OUT)
    d.ellipse([5, 7, 11, 11], fill=(130, 120, 125, 255))
    px(img, [(7, 8), (9, 9), (8, 10)], (255, 170, 60, 255))
    px(img, [(8, 5), (9, 3), (7, 2)], (200, 200, 210, 160))
save_item("cinza_guerra", cinza)

def blade(color, edge, guard, hilt=(90, 60, 40, 255)):
    def f(img, d):
        for k in range(10):
            x, y = 4 + k, 11 - k
            px(img, [(x, y), (x + 1, y)], color)
            px(img, [(x + 1, y - 1)], edge)
        d.line([(2, 10), (6, 14)], fill=guard, width=2)
        d.line([(1, 14), (4, 11)], fill=hilt, width=2)
    return f
save_item("celeste_sword", blade((150, 215, 255, 255), (235, 250, 255, 255), (230, 190, 90, 255)))

def axe_icon(img, d):
    d.line([(3, 14), (11, 4)], fill=(90, 60, 40, 255), width=2)
    d.polygon([(9, 1), (15, 3), (14, 9), (10, 7)], fill=(120, 130, 150, 255), outline=OUT)
    px(img, [(12, 4), (13, 6), (12, 7)], (110, 220, 255, 255))
save_item("runic_axe", axe_icon)

def spear_icon(img, d):
    d.line([(2, 15), (11, 5)], fill=(150, 120, 80, 255), width=1)
    d.polygon([(10, 4), (15, 0), (13, 6)], fill=(220, 240, 255, 255), outline=OUT)
    px(img, [(8, 8), (7, 9)], (240, 250, 255, 255))
    px(img, [(9, 5), (8, 4)], (200, 230, 255, 200))
save_item("gale_spear", spear_icon)

def mace_icon(img, d):
    d.line([(3, 14), (9, 7)], fill=(120, 90, 50, 255), width=2)
    d.ellipse([8, 1, 15, 8], fill=(240, 200, 90, 255), outline=OUT)
    px(img, [(11, 3), (12, 4), (10, 5)], (255, 250, 210, 255))
save_item("dawn_mace", mace_icon)

# Zéfira 128x64 — pinta cada cubo pelo layout de box-UV
tex = Image.new("RGBA", (128, 64), (0, 0, 0, 0))

def paint_box(u, v, w_, h, d_, faces):
    """faces: dict top,bottom,right,front,left,back -> callable(x0,y0,w,h) ou cor"""
    rects = {
        "top": (u + d_, v, w_, d_), "bottom": (u + d_ + w_, v, w_, d_),
        "right": (u, v + d_, d_, h), "front": (u + d_, v + d_, w_, h),
        "left": (u + d_ + w_, v + d_, d_, h), "back": (u + 2 * d_ + w_, v + d_, w_, h),
    }
    for name, (x0, y0, ww, hh) in rects.items():
        f = faces.get(name, faces.get("all"))
        for yy in range(hh):
            for xx in range(ww):
                col = f(xx, yy, ww, hh) if callable(f) else f
                tex.putpixel((x0 + xx, y0 + yy), col)

def noisy(base, amt=0.08):
    return lambda x, y, w_, h_: shade(base, 1 + rnd.uniform(-amt, amt))

SKIN = (222, 233, 246, 255)
HAIR = (200, 212, 228, 255)
ROBE = (43, 74, 122, 255)
TRIM = (111, 168, 220, 255)
GOLD = (242, 209, 92, 255)

def head_front(x, y, w_, h_):
    if y < 2:
        return shade(HAIR, 1 + rnd.uniform(-0.06, 0.06))
    if y == 4 and x in (1, 2, 5, 6):
        return (120, 240, 255, 255)  # olhos brilhando
    if y == 3 and x in (1, 2, 5, 6):
        return shade(SKIN, 0.8)
    if y == 6 and 3 <= x <= 4:
        return shade(SKIN, 0.75)
    if x in (0, 7) and y > 1:
        return shade(HAIR, 0.95)
    return shade(SKIN, 1 + rnd.uniform(-0.03, 0.03))

paint_box(0, 0, 8, 8, 8, {"front": head_front, "all": lambda x, y, w_, h_: shade(HAIR, 1 + rnd.uniform(-0.1, 0.1) - (0.15 if (x + y) % 5 == 0 else 0))})
for u in (32, 36, 40):
    paint_box(u, 0, 1, 5, 1, {"all": noisy(GOLD, 0.1)})

def body_front(x, y, w_, h_):
    if x in (3, 4):
        return GOLD if y % 3 else shade(GOLD, 0.8)
    if y < 2:
        return shade(TRIM, 1.05)
    return shade(ROBE, 1 + rnd.uniform(-0.07, 0.07))
paint_box(16, 16, 8, 12, 4, {"front": body_front, "all": noisy(ROBE)})

def arm(x, y, w_, h_):
    if y >= h_ - 3:
        return shade(SKIN, 1 + rnd.uniform(-0.03, 0.03))
    if y == h_ - 4:
        return GOLD
    return shade(TRIM if y < 3 else ROBE, 1 + rnd.uniform(-0.07, 0.07))
paint_box(40, 16, 3, 12, 4, {"all": arm})
paint_box(40, 32, 3, 12, 4, {"all": arm})

def robe(x, y, w_, h_):
    if y >= h_ - 2:
        return shade(TRIM, 1 + rnd.uniform(-0.05, 0.05))
    if (x + y * 2) % 7 == 0:
        return shade(ROBE, 1.25)
    return shade(ROBE, 0.9 + y * 0.02 + rnd.uniform(-0.05, 0.05))
paint_box(0, 32, 10, 10, 6, {"all": robe})

def cloud(x, y, w_, h_):
    a = 255 if rnd.random() > 0.15 else 0
    return shade((235, 242, 250, a), 1 - y * 0.05)
paint_box(64, 48, 6, 4, 6, {"all": cloud})

def wing(x, y, w_, h_):
    t = y / max(1, h_ - 1)
    base = (245, 250, 255, 255)
    tip = (120, 180, 235, 255)
    col = tuple(int(base[i] * (1 - t) + tip[i] * t) for i in range(3)) + (255,)
    if (x + y) % 4 == 0:
        col = shade(col, 0.85)
    if y == h_ - 1 and x % 2:
        col = (0, 0, 0, 0)
    return col
paint_box(64, 0, 1, 16, 10, {"all": wing})
paint_box(88, 0, 1, 16, 10, {"all": wing})

(RP / "textures" / "entity").mkdir(parents=True, exist_ok=True)
tex.save(RP / "textures" / "entity" / "zefira.png")

# ícones provisórios dos instrumentos (a arte substitui depois)
def _violino(img, d):
    d.ellipse([3, 8, 10, 15], fill=(120, 60, 50, 255), outline=OUT)
    d.line([(7, 10), (13, 1)], fill=(230, 210, 170, 255), width=2)
save_item("violino_tempestade", _violino)

def _tambores(img, d):
    d.rectangle([2, 6, 13, 13], fill=(90, 70, 130, 255), outline=OUT)
    d.ellipse([2, 3, 13, 8], fill=(220, 200, 160, 255), outline=OUT)
save_item("tambores_tempestade", _tambores)

def _sinos(img, d):
    d.polygon([(8, 2), (12, 6), (13, 12), (3, 12), (4, 6)], fill=(214, 170, 60, 255), outline=OUT)
    px(img, [(7, 13), (8, 13), (8, 14)], (120, 90, 40, 255))
save_item("sinos_carrilhao", _sinos)

def _harpa(img, d):
    d.polygon([(3, 2), (13, 5), (4, 14)], outline=(214, 170, 60, 255))
    for x in (5, 7, 9):
        d.line([(x, 4), (x, 16 - x)], fill=(200, 230, 255, 255))
save_item("harpa_fiandeira", _harpa)

# figura provisória da origem Bardo (gen_figuras.py desenha as outras)
_fig = RP / "textures" / "ui" / "fendas" / "fig_org9.png"
if not _fig.exists() and (_fig.parent / "fig_org1.png").exists():
    _fig.write_bytes((_fig.parent / "fig_org1.png").read_bytes())

# ícones dos packs
icon = Image.new("RGBA", (64, 64), (20, 32, 60, 255))
di = ImageDraw.Draw(icon)
for i in range(40):
    x, y = rnd.randint(0, 63), rnd.randint(0, 63)
    di.point((x, y), fill=(200, 220, 255, 255))
di.polygon([(32, 6), (42, 26), (34, 58), (24, 34), (26, 18)], fill=(120, 60, 200, 255))
di.polygon([(32, 12), (37, 26), (32, 48), (28, 28)], fill=(110, 220, 255, 255))
icon.save(BP / "pack_icon.png")
icon.save(RP / "pack_icon.png")
print("ok:", BP, RP)
