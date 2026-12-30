#!/usr/bin/python3
"""Dissidentes hostis (v0.11.20): 5 grupos x 3 inimigos modelados no Blockbench (art/blockbench/build_dis_*.py).
0.16.10: mais as 13 criaturas das famílias (protetor, atirador, avanço e líder), na mesma tabela.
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
    # ---- 0.16.10: famílias (contrato: familias1610/CONTRATO.md). Vida, caixa, tempos, alcances e dano são do contrato ----
    "desbotado_manto": ("Desbotado do Manto", 48, .22, (.9, 1.9), "melee", 3, 0, 7, .8, .3, .8, "sombra", 22, ("#26242c", "#8a4dff")),
    "sem_volta_abutre": ("Abutre Sem-Volta", 22, .25, (.8, 1.9), "ranged", 16, 0, 5, 1.0, .3, .7, "natureza", 15, ("#1d1a1c", "#9bbf4a")),
    "quebra_jura_casulo": ("Casulo Quebra-Juras", 44, .22, (.9, 1.9), "aoe", 3, 2.5, 8, .8, .35, .9, "feerico", 22, ("#3a3040", "#8dffb0")),
    "carcereiro_besteiro": ("Carcereiro Besteiro", 28, .23, (.8, 1.9), "ranged", 18, 0, 5, 1.1, .2, 1.0, "vento", 16, ("#2a3a5a", "#c07a48")),
    "oco_catapulta": ("Catapulta Oca", 34, .18, (1.1, 1.9), "arco", 20, 2.5, 9, 1.3, .4, 1.1, "fogo", 20, ("#4f8f7c", "#e08a3c")),
    "procissao_andarilho": ("Andarilho da Procissão", 22, .32, (.6, 1.9), "melee", 3, 0, 4, .5, .5, .7, "gelo", 12, ("#c8d2dc", "#4a5a78")),
    "procissao_lanterneiro": ("Lanterneiro da Procissão", 24, .22, (.7, 1.9), "ranged", 15, 0, 5, 1.0, .3, .7, "gelo", 15, ("#8a96aa", "#9fe8ff")),
    "procissao_carregador": ("Carregador da Procissão", 56, .19, (1.1, 1.9), "melee", 3.5, 0, 8, .9, .35, .9, "gelo", 24, ("#5a4a3c", "#c8d2dc")),
    "procissao_guia": ("Guia da Procissão", 85, .23, (.9, 1.9), "varre", 4, 0, 9, .9, .35, .8, "gelo", 36, ("#e8eef4", "#c8a85a")),
    "mare_marujo": ("Marujo da Maré", 24, .31, (.6, 1.9), "melee", 3, 0, 6, .5, .25, .6, "alma", 13, ("#8a9aa8", "#d8745a")),
    "mare_arpoador": ("Arpoador da Maré", 26, .23, (.7, 1.9), "ranged", 17, 0, 6, 1.0, .3, .9, "alma", 16, ("#7a8a98", "#c8b890")),
    "mare_casco": ("Casco da Maré", 60, .19, (1.1, 1.9), "melee", 3.5, 0, 8, .9, .35, .9, "alma", 24, ("#4a5a62", "#d8745a")),
    "mare_capitao": ("Capitão da Maré", 90, .23, (.9, 1.9), "aoe", 4.5, 4, 10, 1.0, .45, .9, "alma", 38, ("#2a3a48", "#7ad8c8")),
}
ACOES = {1: "windup", 2: "attack", 3: "recovery", 4: "hit", 5: "death"}

# corrida até o jogador (clipes charge_start, charge, charge_hit): de, até (blocos), dano, tempos em s, nível de velocidade
INVESTIDA = {"sem_volta_chifrudo": dict(min=6, max=20, dmg=13, start=.7, hit=.6, impacto=.25, dura=3, cd=7, vel=4)}
ACOES_INV = {6: "charge_start", 7: "charge", 8: "charge_hit"}
# segundo golpe de perto (clipes swipe_windup, swipe_attack): dano por impacto, tempos em s
SEGUNDO = {"sem_volta_chifrudo": dict(range=4, dmg=7, windup=.5, attack=.5, impactos=[.15, .38])}
ACOES_SEG = {9: "swipe_windup", 10: "swipe_attack"}
# catapulta: o contrato dá os números. Líderes: o contrato não dá; só entram se o modelo tiver os clipes swipe_*
SEGUNDO.update({
    "oco_catapulta": dict(range=3, dmg=6, windup=.7, attack=.4, impactos=[.2]),
    "procissao_guia": dict(range=3, dmg=6, windup=.5, attack=.35, impactos=[.15]),
    "mare_capitao": dict(range=3, dmg=7, windup=.55, attack=.4, impactos=[.18]),
})

# ---------------- 0.16.10: o que é só das famílias ----------------
FAMILIAS = ["desbotado_manto", "sem_volta_abutre", "quebra_jura_casulo", "carcereiro_besteiro", "oco_catapulta",
            "procissao_andarilho", "procissao_lanterneiro", "procissao_carregador", "procissao_guia",
            "mare_marujo", "mare_arpoador", "mare_casco", "mare_capitao"]
# segundos depois do começo do clipe de ataque em que o dano sai (no atirador, quando o tiro sai)
IMPACTO = {"desbotado_manto": [.15], "sem_volta_abutre": [.1], "quebra_jura_casulo": [.15], "carcereiro_besteiro": [.05],
           "oco_catapulta": [.2], "procissao_andarilho": [.15, .38], "procissao_lanterneiro": [.1], "procissao_carregador": [.18],
           "procissao_guia": [.18], "mare_marujo": [.12], "mare_arpoador": [.12], "mare_casco": [.18], "mare_capitao": [.22]}
# tiro visível: forma, blocos por tick (catapulta: segundos no ar), boca [altura, à frente], lentidão em s, poça, distância mínima
TIRO = {
    "sem_volta_abutre": dict(forma="cuspe", vel=.6, boca=[1.5, .7], poca=True),
    "carcereiro_besteiro": dict(forma="grilhao", vel=.8, boca=[1.35, .7], lento=1.5),
    "oco_catapulta": dict(forma="brasa", vel=.8, boca=[2.3, .3], min=6),
    "procissao_lanterneiro": dict(forma="luz", vel=.55, boca=[1.9, .6], lento=1.2),
    "mare_arpoador": dict(forma="arpao", vel=.8, boca=[1.4, .7]),
}
# golpe especial dos líderes (clipes special_windup, special_attack, special_recovery)
ESPECIAL = {
    "procissao_guia": dict(kind="onda", min=0, range=4.5, radius=4.5, dmg=10, windup=1.4, attack=.4, recovery=1.1, impacto=.1),
    "mare_capitao": dict(kind="linha", min=3.5, range=10, radius=0, dmg=7, windup=1.2, attack=.5, recovery=1.1, impacto=.2),
}
ACOES_ESP = {14: "special_windup", 15: "special_attack", 16: "special_recovery"}
# guarda (clipes guard_in, guard, guard_out): "volta" protege de todos os lados; "atras" protege quem está atrás de tiro e magia
GUARDA = {"desbotado_manto": dict(volta=False, atras=True), "quebra_jura_casulo": dict(volta=True, atras=False),
          "procissao_carregador": dict(volta=False, atras=True), "mare_casco": dict(volta=False, atras=True)}
ACOES_GUARDA = {11: "guard_in", 12: "guard", 13: "guard_out"}

prontos, investe, segundo, especial, guarda = [], {}, {}, {}, {}
for i, (nome, vida, vel, (lar, alt), tipo, alc, raio, dano, w, a, r, cor, xp, ovo) in D.items():
    if anim_lib.bb_manifest(i) is None:
        continue
    prontos.append(i)
    if i in INVESTIDA and set(ACOES_INV.values()) <= set(anim_lib.bb_manifest(i)["animations"]): investe[i] = INVESTIDA[i]
    clipes = set(anim_lib.bb_manifest(i)["animations"])
    if i in SEGUNDO and set(ACOES_SEG.values()) <= clipes: segundo[i] = SEGUNDO[i]
    if i in ESPECIAL and set(ACOES_ESP.values()) <= clipes: especial[i] = ESPECIAL[i]
    if i in GUARDA and set(ACOES_GUARDA.values()) <= clipes: guarda[i] = GUARDA[i]
    familia = i in FAMILIAS
    A.write_entity_full(i, SimpleNamespace(ident=f"geometry.fendas.{i}"), None, {"idle": None, "move": None}, {}, {**ACOES, **(ACOES_INV if i in investe else {}), **(ACOES_SEG if i in segundo else {}), **(ACOES_ESP if i in especial else {}), **(ACOES_GUARDA if i in guarda else {})}, spawn_egg=ovo)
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
    atira = tipo in ("ranged", "arco")
    if atira:
        comps["minecraft:behavior.avoid_mob_type"] = {"priority": 1, "entity_types": [{"filters": {"test": "is_family", "subject": "other", "value": "player"}, "max_dist": 6, "sprint_speed_multiplier": 1.2}]}
    # atirador das famílias também persegue: o script o segura quando há alcance e linha livre
    if not atira or familia:
        comps["minecraft:behavior.melee_attack"] = {"priority": 3, "speed_multiplier": 1.0, "track_target": True}
    A.write_bp(i, comps, {"properties": {"fendas:acao": {"type": "int", "range": [0, 16 if familia else 10], "default": 0, "client_sync": True}}})

L = ["// GERADO por scripts/gen_dissidentes.py: não editar à mão.",
     'export interface Dissidente { name: string; type: string; kind: "melee" | "ranged" | "aoe" | "pull" | "arco" | "varre"; range: number; radius: number; dmg: number; windup: number; attack: number; recovery: number; cor: "sombra" | "sangue" | "feerico" | "natureza" | "vento" | "fogo" | "gelo" | "alma"; xp: number; vida: number; investida?: { min: number; max: number; dmg: number; start: number; hit: number; impacto: number; dura: number; cd: number; vel: number }; segundo?: { range: number; dmg: number; windup: number; attack: number; impactos: number[] }; familia?: boolean; impactos?: number[]; tiro?: { forma: "cuspe" | "grilhao" | "brasa" | "luz" | "arpao"; vel: number; boca: number[]; lento?: number; poca?: boolean; min?: number }; especial?: { kind: "onda" | "linha"; min: number; range: number; radius: number; dmg: number; windup: number; attack: number; recovery: number; impacto: number }; guarda?: { volta: boolean; atras: boolean } }',
     "/** só os que já têm modelo; tempos em segundos */", "export const DISSIDENTES: Record<string, Dissidente> = {"]
for i in prontos:
    nome, vida, _, _, tipo, alc, raio, dano, w, a, r, cor, xp, _ = D[i]
    extra = {}
    if i in FAMILIAS: extra = {"familia": True, "impactos": IMPACTO[i]}
    if i in TIRO: extra["tiro"] = TIRO[i]
    if i in especial: extra["especial"] = especial[i]
    if i in guarda: extra["guarda"] = guarda[i]
    mais = "".join(f", {k}: {json.dumps(v)}" for k, v in extra.items())
    L.append(f'  {i}: {{ name: "{nome}", type: "fendas:{i}", kind: "{tipo}", range: {alc}, radius: {raio}, dmg: {dano}, windup: {w}, attack: {a}, recovery: {r}, cor: "{cor}", xp: {xp}, vida: {vida}{", investida: " + json.dumps(investe[i]) if i in investe else ""}{", segundo: " + json.dumps(segundo[i]) if i in segundo else ""}{mais} }},')
(Path(__file__).resolve().parent.parent / "src/world/dissidentes_dados.ts").write_text("\n".join(L + ["};", ""]))
print("dissidentes prontos:", len(prontos), "/", len(D))
