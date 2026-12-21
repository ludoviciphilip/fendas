#!/usr/bin/env python3
"""v0.5 — animações de combate do jogador (combo/finalizador/pesado por
família de arma + esquiva/investida/deslize/mantle/parry).

Gera:
  RP/animations/fendas_player_acts.animation.json   (os clipes)
  RP/animation_controllers/fendas_player_acts.animation_controllers.json
    (controller.animation.fendas.player_acts: lê fendas:act / fendas:act_n
    via query.property e toca o clipe certo, sobrepondo os bones do braço/
    corpo/pernas por cima do controller vanilla do jogador)

Roda DEPOIS de gen_particles.py (build.sh ainda não chama este script —
rodar manualmente durante o dev: ver combat/anim.ts e o relatório da task).

Os ids de ação (ACTS) têm que casar 1:1, na mesma ordem, com
addon/src/combat/anim.ts — índice = valor da entity property int
`fendas:act`.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RP = ROOT / "RP"

ACTS = [
    "none",
    "s_c1", "s_c2", "s_c3", "s_fin", "s_heavy",
    "a_c1", "a_c2", "a_fin", "a_heavy",
    "m_c1", "m_fin", "m_heavy",
    "sp_c1", "sp_c2", "sp_c3", "sp_fin", "sp_heavy",
    "t_c1", "t_c2", "t_fin", "t_heavy",
    "f_c1", "f_c2", "f_c3", "f_fin", "f_heavy",
    "dodge", "dash", "slide", "mantle", "parry",
    "cast_forward", "cast_raise", "roar", "slam", "palm", "volley",  # já existem em fendas_player.animation.json
]
# ids com clipe próprio gerado por este script (as 6 de conjuração ficam no outro arquivo)
GEN_IDS = [a for a in ACTS if a not in ("none", "cast_forward", "cast_raise", "roar", "slam", "palm", "volley")]

# ------------------------------------------------------------ keyframes
def kf(*pairs):
    """pairs = (t, [x,y,z]) ; t em segundos (absoluto)."""
    return {f"{t:.3f}": v for t, v in pairs}

def bone(rot_pairs=None, pos_pairs=None):
    b = {}
    if rot_pairs:
        b["rotation"] = kf(*rot_pairs)
    if pos_pairs:
        b["position"] = kf(*pos_pairs)
    return b

def mirror_to_item(bones):
    """aproxima o swing em 1ª pessoa: copia a rotação do rightArm para o
    bone rightItem (o item segurado), que é o que o render first_person
    realmente mostra. Aproximação — ver observações no relatório."""
    if "rightArm" in bones and "rotation" in bones["rightArm"]:
        bones = dict(bones)
        bones["rightItem"] = {"rotation": bones["rightArm"]["rotation"]}
    return bones

def anim_def(length, bones, loop=False):
    # rightItem é FILHO de rightArm: copiar a rotação dobrava o giro. Braços/corpo sobrescrevem o vanilla durante a ação.
    bones = {k: dict(v) for k, v in bones.items()}
    for b in ("rightArm", "leftArm"):
        if b in bones:
            bones[b]["override_previous_animation"] = True
    d = {"animation_length": length, "bones": bones}
    if loop:
        d["loop"] = True
    return d

# ------------------------------------------------------------ arquétipos
# cada um recebe (L, m) onde L=duração(s), m=multiplicador de amplitude
# (golpes leves m~0.85-1, finalizador/pesado m~1.25-1.6) e devolve o dict
# de bones. anticipação curta -> golpe rápido -> recuperação suave.

def slash_lr(L, m, two_handed=True):
    t1, t2 = L * 0.22, L * 0.55
    bones = {
        "rightArm": bone([(0, [0, 0, 0]), (t1, [-90 * m, 25 * m, 30 * m]), (t2, [-10, -25 * m, -20 * m]), (L, [0, 0, 0])]),
        "body": bone([(0, [0, 0, 0]), (t1, [6, 14 * m, 0]), (t2, [2, -10 * m, 0]), (L, [0, 0, 0])]),
        "head": bone([(0, [0, 0, 0]), (t1, [4, 10, 0]), (t2, [0, -8, 0]), (L, [0, 0, 0])]),
    }
    if two_handed:
        bones["leftArm"] = bone([(0, [0, 0, 0]), (t1, [-35 * m, -15, 0]), (L, [0, 0, 0])])
    return bones

def slash_rl(L, m, two_handed=True):
    t1, t2 = L * 0.2, L * 0.52
    bones = {
        "rightArm": bone([(0, [0, 0, 0]), (t1, [-95 * m, -30 * m, -25 * m]), (t2, [-15, 28 * m, 22 * m]), (L, [0, 0, 0])]),
        "body": bone([(0, [0, 0, 0]), (t1, [6, -14 * m, 0]), (t2, [2, 10 * m, 0]), (L, [0, 0, 0])]),
        "head": bone([(0, [0, 0, 0]), (t1, [4, -10, 0]), (t2, [0, 8, 0]), (L, [0, 0, 0])]),
    }
    if two_handed:
        bones["leftArm"] = bone([(0, [0, 0, 0]), (t1, [-35 * m, 15, 0]), (L, [0, 0, 0])])
    return bones

def thrust(L, m, lunge=0.0):
    t1, t2 = L * 0.28, L * 0.5
    bones = {
        "rightArm": bone([(0, [0, 0, 0]), (t1, [-130, 10, 0]), (t2, [-170 * min(m, 1.2), 0, 0]), (L, [0, 0, 0])]),
        "leftArm": bone([(0, [0, 0, 0]), (t1, [-120, -10, 0]), (t2, [-150, 0, 0]), (L, [0, 0, 0])]),
        "body": bone([(0, [0, 0, 0]), (t1, [-6, 0, 0]), (t2, [10 * m, 0, 0]), (L, [0, 0, 0])],
                      [(0, [0, 0, 0]), (t2, [0, 0, lunge * m]), (L, [0, 0, 0])] if lunge else None),
    }
    return bones

def double_thrust(L, m):
    t1, t2, t3, t4 = L * 0.18, L * 0.38, L * 0.6, L * 0.8
    return {
        "rightArm": bone([(0, [0, 0, 0]), (t1, [-150, 5, 0]), (t2, [-100, -5, 0]), (t3, [-160, 5, 0]), (t4, [-100, 0, 0]), (L, [0, 0, 0])]),
        "leftArm": bone([(0, [0, 0, 0]), (t1, [-130, 0, 0]), (t4, [-130, 0, 0]), (L, [0, 0, 0])]),
        "body": bone([(0, [0, 0, 0]), (t1, [4, 0, 0]), (t3, [6, 0, 0]), (L, [0, 0, 0])]),
    }

def sweep_arc(L, m):
    t1, t2 = L * 0.24, L * 0.6
    return {
        "rightArm": bone([(0, [0, 0, 0]), (t1, [-70, 45 * m, 10]), (t2, [-60, -70 * m, -10]), (L, [0, 0, 0])]),
        "leftArm": bone([(0, [0, 0, 0]), (t1, [-60, 20, 0]), (t2, [-60, -20, 0]), (L, [0, 0, 0])]),
        "body": bone([(0, [0, 0, 0]), (t1, [2, 22 * m, 0]), (t2, [2, -22 * m, 0]), (L, [0, 0, 0])]),
        "head": bone([(0, [0, 0, 0]), (t1, [0, 16, 0]), (t2, [0, -16, 0]), (L, [0, 0, 0])]),
    }

def overhead_chop(L, m):
    t1, t2 = L * 0.3, L * 0.5
    return {
        "rightArm": bone([(0, [0, 0, 0]), (t1, [-178, 0, 8]), (t2, [-35 * min(m, 1.3), 0, -5]), (L, [0, 0, 0])]),
        "leftArm": bone([(0, [0, 0, 0]), (t1, [-150, 0, -8]), (t2, [-20, 0, 5]), (L, [0, 0, 0])]),
        "body": bone([(0, [0, 0, 0]), (t1, [-14, 0, 0]), (t2, [22 * m, 0, 0]), (L, [0, 0, 0])]),
        "head": bone([(0, [0, 0, 0]), (t1, [-18, 0, 0]), (t2, [10, 0, 0]), (L, [0, 0, 0])]),
    }

def leap_slam(L, m):
    t1, t2, t3 = L * 0.32, L * 0.5, L * 0.7
    return {
        "rightArm": bone([(0, [0, 0, 0]), (t1, [-178, 0, 10]), (t2, [-30, 0, -10]), (t3, [-15, 0, 0]), (L, [0, 0, 0])]),
        "leftArm": bone([(0, [0, 0, 0]), (t1, [-160, 0, -10]), (t2, [-15, 0, 10]), (L, [0, 0, 0])]),
        "body": bone([(0, [0, 0, 0]), (t1, [-16, 0, 0]), (t2, [28 * m, 0, 0]), (t3, [8, 0, 0]), (L, [0, 0, 0])]),
        "rightLeg": bone([(0, [0, 0, 0]), (t1, [-25, 0, 0]), (t2, [30, 0, 0]), (L, [0, 0, 0])]),
        "leftLeg": bone([(0, [0, 0, 0]), (t1, [-25, 0, 0]), (t2, [-30, 0, 0]), (L, [0, 0, 0])]),
        "head": bone([(0, [0, 0, 0]), (t1, [-20, 0, 0]), (t2, [14, 0, 0]), (L, [0, 0, 0])]),
    }

def wind_smash(L, m):
    t1, t2 = L * 0.4, L * 0.55
    return {
        "rightArm": bone([(0, [0, 0, 0]), (t1, [-150, 30, 25]), (t2, [-20, -10, -10]), (L, [0, 0, 0])]),
        "leftArm": bone([(0, [0, 0, 0]), (t1, [-140, -20, -20]), (t2, [-20, 5, 10]), (L, [0, 0, 0])]),
        "body": bone([(0, [0, 0, 0]), (t1, [-10, 20, 0]), (t2, [20 * m, -14, 0]), (L, [0, 0, 0])]),
    }

def ground_pound(L, m):
    t1, t2, t3 = L * 0.35, L * 0.55, L * 0.75
    return {
        "rightArm": bone([(0, [0, 0, 0]), (t1, [-178, 0, 0]), (t2, [10, 0, 0]), (t3, [0, 0, 0]), (L, [0, 0, 0])]),
        "leftArm": bone([(0, [0, 0, 0]), (t1, [-178, 0, 0]), (t2, [10, 0, 0]), (L, [0, 0, 0])]),
        "body": bone([(0, [0, 0, 0]), (t1, [-18, 0, 0]), (t2, [34 * m, 0, 0]), (t3, [10, 0, 0]), (L, [0, 0, 0])]),
        "rightLeg": bone([(0, [0, 0, 0]), (t1, [-20, 0, -10]), (t2, [18, 0, 10]), (L, [0, 0, 0])]),
        "leftLeg": bone([(0, [0, 0, 0]), (t1, [-20, 0, 10]), (t2, [18, 0, -10]), (L, [0, 0, 0])]),
        "head": bone([(0, [0, 0, 0]), (t1, [-22, 0, 0]), (t2, [16, 0, 0]), (L, [0, 0, 0])]),
    }

def spin_finisher(L, m):
    t1, t2, t3 = L * 0.18, L * 0.45, L * 0.7
    return {
        "rightArm": bone([(0, [0, 0, 0]), (t1, [-90, -40, 0]), (t2, [-90, 160, 0]), (t3, [-30, 40, 0]), (L, [0, 0, 0])]),
        "leftArm": bone([(0, [0, 0, 0]), (t1, [-60, 30, 0]), (t2, [-60, -160, 0]), (L, [0, 0, 0])]),
        "body": bone(None, [(0, [0, 0, 0]), (t2, [0, 0, 0]), (L, [0, 0, 0])]),
        # giro completo do corpo (yaw) via rotação do bone body; dá a sensação de spin
        "body_spin_placeholder": None,
    }

def jab(L, m):
    t1 = L * 0.4
    return {
        "rightArm": bone([(0, [0, 0, 0]), (t1, [-100 * m, 0, 0]), (L, [0, 0, 0])]),
        "body": bone([(0, [0, 0, 0]), (t1, [0, 10, 0]), (L, [0, 0, 0])]),
    }

def cross(L, m):
    t1 = L * 0.4
    return {
        "leftArm": bone([(0, [0, 0, 0]), (t1, [-100 * m, 0, 0]), (L, [0, 0, 0])]),
        "rightArm": bone([(0, [0, 0, 0]), (t1, [-20, 0, 0]), (L, [0, 0, 0])]),
        "body": bone([(0, [0, 0, 0]), (t1, [0, -14, 0]), (L, [0, 0, 0])]),
    }

def hook(L, m):
    t1 = L * 0.45
    return {
        "rightArm": bone([(0, [0, 0, 0]), (t1, [-70, -70 * m, 60]), (L, [0, 0, 0])]),
        "body": bone([(0, [0, 0, 0]), (t1, [0, 25, 0]), (L, [0, 0, 0])]),
        "head": bone([(0, [0, 0, 0]), (t1, [0, 15, 0]), (L, [0, 0, 0])]),
    }

def palm_strike(L, m):
    t1, t2 = L * 0.25, L * 0.45
    return {
        "rightArm": bone([(0, [0, 0, 0]), (t1, [-40, 35, 0]), (t2, [-95 * m, -10, 0]), (L, [0, 0, 0])]),
        "leftArm": bone([(0, [0, 0, 0]), (t1, [-30, -20, 0]), (L, [0, 0, 0])]),
        "body": bone([(0, [0, 0, 0]), (t1, [0, 25, 0]), (t2, [6, -22, 0]), (L, [0, 0, 0])]),
    }

def uppercut(L, m):
    t1, t2 = L * 0.35, L * 0.55
    return {
        "rightArm": bone([(0, [0, 0, 0]), (t1, [10, 0, 20]), (t2, [-150 * min(m, 1.2), 0, -10]), (L, [0, 0, 0])]),
        "body": bone([(0, [0, 0, 0]), (t1, [14, 0, 0]), (t2, [-18, 0, 0]), (L, [0, 0, 0])]),
        "leftArm": bone([(0, [0, 0, 0]), (t1, [-20, 0, -10]), (L, [0, 0, 0])]),
    }

def dodge_roll(L, m):
    t1 = L * 0.3
    return {
        "body": bone([(0, [0, 0, 0]), (t1, [35, 0, 0]), (L, [0, 0, 0])]),
        "head": bone([(0, [0, 0, 0]), (t1, [25, 0, 0]), (L, [0, 0, 0])]),
        "rightArm": bone([(0, [0, 0, 0]), (t1, [55, 0, 25]), (L, [0, 0, 0])]),
        "leftArm": bone([(0, [0, 0, 0]), (t1, [55, 0, -25]), (L, [0, 0, 0])]),
        "rightLeg": bone([(0, [0, 0, 0]), (t1, [-55, 0, 0]), (L, [0, 0, 0])]),
        "leftLeg": bone([(0, [0, 0, 0]), (t1, [-55, 0, 0]), (L, [0, 0, 0])]),
    }

def dash_lean(L, m):
    t1 = L * 0.35
    return {
        "body": bone([(0, [0, 0, 0]), (t1, [22, 0, 0]), (L, [0, 0, 0])]),
        "head": bone([(0, [0, 0, 0]), (t1, [-10, 0, 0]), (L, [0, 0, 0])]),
        "rightLeg": bone([(0, [0, 0, 0]), (t1, [40, 0, 0]), (L, [0, 0, 0])]),
        "leftLeg": bone([(0, [0, 0, 0]), (t1, [-40, 0, 0]), (L, [0, 0, 0])]),
        "rightArm": bone([(0, [0, 0, 0]), (t1, [-20, 0, 10]), (L, [0, 0, 0])]),
        "leftArm": bone([(0, [0, 0, 0]), (t1, [-20, 0, -10]), (L, [0, 0, 0])]),
    }

def slide_crouch(L, m):
    t1 = L * 0.25
    return {
        "body": bone([(0, [0, 0, 0]), (t1, [45, 0, 0]), (L * 0.85, [40, 0, 0]), (L, [0, 0, 0])]),
        "head": bone([(0, [0, 0, 0]), (t1, [-25, 0, 0]), (L, [0, 0, 0])]),
        "rightLeg": bone([(0, [0, 0, 0]), (t1, [-60, 0, 12]), (L, [0, 0, 0])]),
        "leftLeg": bone([(0, [0, 0, 0]), (t1, [-60, 0, -12]), (L, [0, 0, 0])]),
        "rightArm": bone([(0, [0, 0, 0]), (t1, [15, 0, 20]), (L, [0, 0, 0])]),
        "leftArm": bone([(0, [0, 0, 0]), (t1, [15, 0, -20]), (L, [0, 0, 0])]),
    }

def mantle_push(L, m):
    t1 = L * 0.4
    return {
        "rightArm": bone([(0, [0, 0, 0]), (t1, [-155, 0, 0]), (L, [0, 0, 0])]),
        "leftArm": bone([(0, [0, 0, 0]), (t1, [-155, 0, 0]), (L, [0, 0, 0])]),
        "body": bone([(0, [0, 0, 0]), (t1, [-18, 0, 0]), (L, [0, 0, 0])]),
        "head": bone([(0, [0, 0, 0]), (t1, [-15, 0, 0]), (L, [0, 0, 0])]),
    }

def parry_pose(L, m):
    t1 = L * 0.35
    return {
        "rightArm": bone([(0, [0, 0, 0]), (t1, [-90, -20, -20]), (L, [-80, -15, -15])]),
        "leftArm": bone([(0, [0, 0, 0]), (t1, [-70, 15, 15]), (L, [-60, 10, 10])]),
        "body": bone([(0, [0, 0, 0]), (t1, [8, 0, 0]), (L, [8, 0, 0])]),
    }

# ------------------------------------------------------------ montagem por id de ação
# (duration, builder, amplitude_mult)
MOVES = {
    "s_c1": (0.26, slash_lr, 0.9), "s_c2": (0.24, slash_rl, 1.0), "s_c3": (0.22, thrust, 0.9),
    "s_fin": (0.42, spin_finisher, 1.3), "s_heavy": (0.5, overhead_chop, 1.3),
    "a_c1": (0.3, sweep_arc, 1.05), "a_c2": (0.3, overhead_chop, 1.0), "a_fin": (0.45, leap_slam, 1.3),
    "a_heavy": (0.55, leap_slam, 1.6),
    "m_c1": (0.34, wind_smash, 1.1), "m_fin": (0.5, ground_pound, 1.35), "m_heavy": (0.6, ground_pound, 1.7),
    "sp_c1": (0.2, thrust, 0.85), "sp_c2": (0.22, double_thrust, 0.9), "sp_c3": (0.24, sweep_arc, 0.95),
    "sp_fin": (0.3, thrust, 1.3), "sp_heavy": (0.4, sweep_arc, 1.45),
    "t_c1": (0.24, thrust, 0.95), "t_c2": (0.26, sweep_arc, 1.0), "t_fin": (0.4, spin_finisher, 1.25),
    "t_heavy": (0.45, thrust, 1.4),
    "f_c1": (0.18, jab, 0.95), "f_c2": (0.18, cross, 1.0), "f_c3": (0.2, hook, 1.05),
    "f_fin": (0.3, palm_strike, 1.3), "f_heavy": (0.4, uppercut, 1.4),
    "dodge": (0.35, dodge_roll, 1.0), "dash": (0.25, dash_lean, 1.0), "slide": (0.4, slide_crouch, 1.0),
    "mantle": (0.3, mantle_push, 1.0), "parry": (0.3, parry_pose, 1.0),
}
LUNGE = {"s_fin": 0.5, "sp_fin": 0.9, "a_fin": 0.3, "t_fin": 0.35}

anims = {}
for act in GEN_IDS:
    L, builder, m = MOVES[act]
    kwargs = {}
    if builder is thrust and act in LUNGE:
        kwargs["lunge"] = LUNGE[act]
    bones = builder(L, m, **kwargs)
    bones.pop("body_spin_placeholder", None)
    anims[f"animation.fendas.{act}"] = anim_def(L, bones)

(RP / "animations").mkdir(parents=True, exist_ok=True)
(RP / "animations" / "fendas_player_acts.animation.json").write_text(
    json.dumps({"format_version": "1.8.0", "animations": anims}, indent=1)
)

# ------------------------------------------------------------ animation controller
# Nomes CURTOS (fendas_<ação>) — controllers só enxergam o mapa "animations" da entidade cliente;
# por isso este script também registra os nomes em RP/entity/player.entity.json.
# Disparo por MUDANÇA: chave = act*2 + act_n; v.fendas_key guarda a última tocada.
SHORT = {act: f"fendas_{act}" for act in ACTS if act != "none"}
KEY = "(query.property('fendas:act') * 2 + query.property('fendas:act_n'))"

def enter_cond(i, p):
    return f"query.property('fendas:act') == {i} && query.property('fendas:act_n') == {p} && {KEY} != v.fendas_key"

states = {
    "default": {
        "transitions": [{f"act_{i}_{p}": enter_cond(i, p)} for i, act in enumerate(ACTS) if act != "none" for p in (0, 1)],
    }
}
for i, act in enumerate(ACTS):
    if act == "none":
        continue
    for p in (0, 1):
        tr = [{"default": "q.any_animation_finished"}]
        for j, act2 in enumerate(ACTS):
            if act2 == "none":
                continue
            for q in (0, 1):
                if (j, q) != (i, p):
                    tr.append({f"act_{j}_{q}": enter_cond(j, q)})
        states[f"act_{i}_{p}"] = {
            "animations": [SHORT[act]],
            "on_entry": [f"v.fendas_key = {i * 2 + p};"],
            "blend_transition": 0.06,
            "transitions": tr,
        }

ac = {
    "format_version": "1.10.0",
    "animation_controllers": {
        "controller.animation.fendas.player_acts": {"initial_state": "default", "states": states}
    },
}
(RP / "animation_controllers").mkdir(parents=True, exist_ok=True)
(RP / "animation_controllers" / "fendas_player_acts.animation_controllers.json").write_text(json.dumps(ac, indent=1))

# registra os nomes curtos + inicialização na entidade cliente do jogador (idempotente)
pe = RP / "entity" / "player.entity.json"
ent = json.loads(pe.read_text())
desc = ent["minecraft:client_entity"]["description"]
anims_map = desc.setdefault("animations", {})
for act, short in SHORT.items():
    anims_map[short] = f"animation.fendas.{act}"
anims_map["fendas_acts"] = "controller.animation.fendas.player_acts"
scr = desc.setdefault("scripts", {})
init = scr.setdefault("initialize", [])
if not any("fendas_key" in x for x in init):
    init.append("v.fendas_key = -1;")
anim_list = scr.setdefault("animate", [])
if "fendas_acts" not in anim_list:
    anim_list.append("fendas_acts")
pe.write_text(json.dumps(ent, indent=1))

print("animações de combate geradas:", len(anims), "| estados do controller:", len(states))
