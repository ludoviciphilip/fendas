#!/usr/bin/python3
"""Dissidentes hostis (v0.11.20): 5 grupos x 3 inimigos modelados no Blockbench (art/blockbench/build_dis_*.py).
FONTE ÚNICA dos números: esta tabela gera as entidades (BP + RP) e src/world/dissidentes_dados.ts (IA, nomes, prontos).
Só entram no jogo os ids que já têm .bbmodel + manifest. Roda no build.sh ANTES do tsc e do bb_import.py.
"""
import json
from pathlib import Path
from types import SimpleNamespace

import anim_lib
import art_enemies as A

# id: (nome, vida, velocidade, (larg, alt), tipo, alcance, raio, dano, windup, attack, recovery, cor, xp, ovo)
D = {
    "desbotado_lamina": ("Desbotado da Lâmina", 20, .31, (.6, 1.9), "melee", 3, 0, 5, .5, .25, .6, "sombra", 12, ("#2b2a33", "#8a4dff")),
    "desbotado_lanceiro": ("Desbotado Lanceiro", 26, .26, (.7, 2.0), "melee", 4.5, 0, 7, .8, .3, .7, "sombra", 14, ("#8d8c94", "#8a4dff")),
    "desbotado_pranteadora": ("Pranteadora Desbotada", 22, .22, (.7, 2.0), "ranged", 16, 0, 6, 1.0, .3, .6, "sombra", 16, ("#17161c", "#b07cff")),
    "sem_volta_fera": ("Fera Sem-Volta", 24, .34, (.9, 1.3), "melee", 3, 0, 6, .5, .25, .6, "sangue", 13, ("#1d1a1c", "#d9cdb4")),
    "sem_volta_chifrudo": ("Chifrudo Sem-Volta", 72, .26, (1.3, 2.7), "aoe", 4, 3.5, 12, 1.0, .4, .9, "sangue", 32, ("#1d1a1c", "#c8402c")),
    "sem_volta_espreitador": ("Espreitador Sem-Volta", 22, .34, (.7, 1.9), "melee", 3, 0, 6, .4, .2, .7, "sangue", 13, ("#2a2422", "#d9cdb4")),
    "quebra_jura_trapaceiro": ("Trapaceiro Quebra-Juras", 20, .33, (.6, 1.9), "melee", 3, 0, 5, .5, .25, .6, "feerico", 12, ("#8b8296", "#8dffb0")),
    "quebra_jura_arqueiro": ("Arqueiro Quebra-Juras", 24, .25, (.7, 2.4), "ranged", 18, 0, 6, .9, .2, .6, "feerico", 15, ("#6d6478", "#8dffb0")),
    "quebra_jura_enredadeira": ("Enredadeira Quebra-Juras", 36, .18, (.9, 2.2), "pull", 7, 0, 8, 1.0, .4, .7, "natureza", 20, ("#1f1a20", "#9a4dc8")),
    "carcereiro_corrente": ("Carcereiro das Correntes", 28, .25, (.7, 2.0), "pull", 6, 0, 7, .8, .3, .7, "vento", 16, ("#2a3a5a", "#c07a48")),
    "carcereiro_escudo": ("Carcereiro do Portão", 52, .21, (1.0, 2.2), "melee", 3.5, 0, 8, .9, .35, .9, "vento", 22, ("#c07a48", "#2a3a5a")),
    "carcereiro_diretor": ("Diretor da Prisão", 64, .24, (.8, 2.3), "melee", 4.5, 0, 11, 1.1, .4, .8, "vento", 34, ("#c07a48", "#6fd0ff")),
    "oco_sentinela": ("Sentinela Oca", 26, .24, (.7, 1.7), "melee", 3, 0, 6, .7, .3, .7, "fogo", 13, ("#4f8f7c", "#e08a3c")),
    "oco_colosso": ("Colosso Oco", 90, .18, (1.6, 2.9), "aoe", 4.5, 4, 14, 1.2, .4, 1.0, "fogo", 40, ("#4f8f7c", "#3a3a38")),
    "oco_rastejante": ("Rastejante Oco", 20, .28, (1.0, 1.1), "melee", 3, 0, 6, .6, .3, .8, "fogo", 12, ("#3a3a38", "#e08a3c")),
}
ACOES = {1: "windup", 2: "attack", 3: "recovery", 4: "hit", 5: "death"}

# corrida até o jogador (clipes charge_start, charge, charge_hit): de, até (blocos), dano, tempos em s, nível de velocidade
INVESTIDA = {"sem_volta_chifrudo": dict(min=6, max=20, dmg=13, start=.7, hit=.6, impacto=.25, dura=3, cd=7, vel=4)}
ACOES_INV = {6: "charge_start", 7: "charge", 8: "charge_hit"}
# segundo golpe de perto (clipes swipe_windup, swipe_attack): dano por impacto, tempos em s
SEGUNDO = {"sem_volta_chifrudo": dict(range=4, dmg=7, windup=.5, attack=.5, impactos=[.15, .38])}
ACOES_SEG = {9: "swipe_windup", 10: "swipe_attack"}

prontos, investe, segundo = [], {}, {}
for i, (nome, vida, vel, (lar, alt), tipo, alc, raio, dano, w, a, r, cor, xp, ovo) in D.items():
    if anim_lib.bb_manifest(i) is None:
        continue
    prontos.append(i)
    if i in INVESTIDA and set(ACOES_INV.values()) <= set(anim_lib.bb_manifest(i)["animations"]): investe[i] = INVESTIDA[i]
    if i in SEGUNDO and set(ACOES_SEG.values()) <= set(anim_lib.bb_manifest(i)["animations"]): segundo[i] = SEGUNDO[i]
    A.write_entity_full(i, SimpleNamespace(ident=f"geometry.fendas.{i}"), None, {"idle": None, "move": None}, {}, {**ACOES, **(ACOES_INV if i in investe else {}), **(ACOES_SEG if i in segundo else {})}, spawn_egg=ovo)
    comps = {
        **A.base_targeting(24, 24),
        "minecraft:attack": {"damage": 0},  # o dano sai do script, sincronizado com o golpe
        "minecraft:behavior.random_stroll": {"priority": 7, "speed_multiplier": 0.8},
        "minecraft:behavior.random_look_around": {"priority": 8},
        "minecraft:collision_box": {"width": lar, "height": alt},
        "minecraft:movement": {"value": vel}, "minecraft:movement.basic": {},
        "minecraft:navigation.walk": {"can_path_over_water": True, "avoid_damage_blocks": True},
        "minecraft:jump.static": {}, "minecraft:nameable": {}, "minecraft:physics": {},
        "minecraft:pushable": {"is_pushable": vida < 50, "is_pushable_by_piston": True},
        "minecraft:health": {"value": vida, "max": vida},
        "minecraft:follow_range": {"value": 28, "max": 28},
        "minecraft:persistent": {},
        "minecraft:loot": {"table": A.LOOT_EMPTY_PATH},
        "minecraft:type_family": {"family": ["monster", "fendas_inimigo", "fendas_dissidente", i]},
    }
    if vida >= 50: comps["minecraft:knockback_resistance"] = {"value": 0.7}
    if tipo == "ranged":
        comps["minecraft:behavior.avoid_mob_type"] = {"priority": 1, "entity_types": [{"filters": {"test": "is_family", "subject": "other", "value": "player"}, "max_dist": 6, "sprint_speed_multiplier": 1.2}]}
    else:
        comps["minecraft:behavior.melee_attack"] = {"priority": 3, "speed_multiplier": 1.0, "track_target": True}
    A.write_bp(i, comps, {"properties": {"fendas:acao": {"type": "int", "range": [0, 10], "default": 0, "client_sync": True}}})

L = ["// GERADO por scripts/gen_dissidentes.py: não editar à mão.",
     'export interface Dissidente { name: string; type: string; kind: "melee" | "ranged" | "aoe" | "pull"; range: number; radius: number; dmg: number; windup: number; attack: number; recovery: number; cor: "sombra" | "sangue" | "feerico" | "natureza" | "vento" | "fogo"; xp: number; vida: number; investida?: { min: number; max: number; dmg: number; start: number; hit: number; impacto: number; dura: number; cd: number; vel: number }; segundo?: { range: number; dmg: number; windup: number; attack: number; impactos: number[] } }',
     "/** só os que já têm modelo; tempos em segundos */", "export const DISSIDENTES: Record<string, Dissidente> = {"]
for i in prontos:
    nome, vida, _, _, tipo, alc, raio, dano, w, a, r, cor, xp, _ = D[i]
    L.append(f'  {i}: {{ name: "{nome}", type: "fendas:{i}", kind: "{tipo}", range: {alc}, radius: {raio}, dmg: {dano}, windup: {w}, attack: {a}, recovery: {r}, cor: "{cor}", xp: {xp}, vida: {vida}{", investida: " + json.dumps(investe[i]) if i in investe else ""}{", segundo: " + json.dumps(segundo[i]) if i in segundo else ""} }},')
(Path(__file__).resolve().parent.parent / "src/world/dissidentes_dados.ts").write_text("\n".join(L + ["};", ""]))
print("dissidentes prontos:", len(prontos), "/", len(D))
