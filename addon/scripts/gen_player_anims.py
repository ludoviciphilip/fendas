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
import re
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
    "s_run", "s_dodge", "s_charge", "s_charged",
    "a_run", "a_dodge", "a_charge", "a_charged",
    "d_c1", "d_c2", "d_c3", "d_fin", "d_heavy", "d_run", "d_dodge", "d_charge", "d_charged",
    "h_c1", "h_c2", "h_fin", "h_heavy", "h_run", "h_dodge", "h_charge", "h_charged",
    "s_arte", "s_arte2", "a_arte", "sp_arte", "m_arte",
    "sp_run", "sp_dodge", "sp_charge", "sp_charged", "m_c2", "m_run", "m_dodge", "m_charge", "m_charged",
    "arte_giro", "arte_investida", "arte_pisao", "arte_execucao", "arte_vendaval", "arte_fenda", "arte_gancho", "arte_perfura", "arte_chuva",
    "arte_passo", "arte_grito", "arte_contra", "arte_revide", "arte_lunar", "arte_disco", "arte_furia", "arte_sombras", "arte_marca", "arte_lua", "arte_dragao", "arte_sino", "arte_mil", "arte_mare",
    "arte_jardim", "arte_valsa", "arte_racha", "arte_ciclone", "arte_colheita", "arte_punhais", "arte_veu", "arte_veneno", "arte_moinho", "arte_estande", "arte_ceifa", "arte_juizo", "arte_pele", "arte_abalo", "arte_relampago", "arte_andorinha", "arte_olhomar", "arte_arpao", "arte_tormenta", "arte_abraco", "arte_certeiro", "arte_ligeira", "arte_coronha", "arte_chumbo",
    "k_c1", "k_c2", "k_c3", "k_fin", "k_heavy", "k_run", "k_dodge", "k_charge", "k_charged",
    "arte_saque", "arte_flores", "arte_fluxo", "arte_rubra", "arte_embainha", "arte_desvia", "k_arte", "gs_c1", "gs_c2", "gs_fin", "gs_heavy", "gs_run", "gs_dodge", "gs_charge", "gs_charged", "arte_muralha", "arte_rebatida", "arte_enterro", "arte_teimosia", "arte_horizonte", "arte_ariete", "gs_tumulo", "gs_eclipse", "s_rosa", "a_bafo", "d_reflexo", "h_nevasca", "m_gigante", "sp_dragao", "t_abismo", "g_tocata",
    "ar_solta", "arte_estelar", "arte_recuo", "arte_olho", "g_tiro", "g_recarga", "p_tiro", "p_recarga", "ar_puxa", "b_tiro", "o_tiro",
    "ss_c1", "ss_c2", "ss_c3", "ss_fin", "ss_heavy", "ss_run", "ss_dodge", "ss_charge", "ss_charged", "hx_c1", "hx_c2", "hx_c3", "hx_fin", "hx_heavy", "hx_run", "hx_dodge", "hx_charge", "hx_charged", "arte_pomo", "arte_vaivem", "arte_duelo", "arte_tesoura", "arte_legua", "arte_arremesso", "arte_lenha", "arte_rasteira", "arte_ricochete", "arte_crava", "gl_c1", "gl_c2", "gl_c3", "gl_fin", "gl_heavy", "gl_run", "gl_dodge", "gl_charge", "gl_charged", "arte_rajada", "arte_uppercut", "arte_tremor", "arte_agarra", "arte_ossos", "gl_pistao", "tr_c1", "tr_c2", "tr_c3", "tr_fin", "tr_heavy", "tr_run", "tr_dodge", "tr_charge", "tr_charged", "ss_partido", "hx_revoada",
    # instrumentos do Bardo (229..236, a mesma ordem de combat/anim.ts)
    "toca_violino", "toca_tambores", "toca_sinos", "toca_harpa", "forte_violino", "forte_tambores", "forte_sinos", "forte_harpa",
    # Diário e Emblema (237..239): sinal para o modelo na mão, sem clipe de corpo
    "di_abre", "di_fecha", "em_usa",
    # foice (0.16.2), no fim para não mudar o número dos atos já usados
    "fc_c1", "fc_c2", "fc_fin", "fc_heavy", "fc_run", "fc_dodge", "fc_charge", "fc_charged", "fc_lanca", "fc_pega",
    # foices lendárias (0.16.4)
    "fc_colheita", "fc_badaladas",
    # Cinzas da foice (0.16.5)
    "fc_hora", "fc_finca", "fc_sulco", "fc_safra",
    # escudos (0.16.7); hold_esc é postura, não entra aqui
    "esc_ergue", "esc_segura", "esc_parry", "esc_quebra",
    # armas a vapor (0.16.9); vd_ar_volta é só sinal para o modelo na mão
    "vd_bs_tiro", "vd_bs_recarga", "vd_rv_tiro", "vd_rv_descarga", "vd_rv_recarga", "vd_ar_tiro", "vd_ar_volta", "vd_ar_recarga", "vd_mo_tiro", "vd_mo_recarga",
    # técnicas de tiro (0.16.13), no fim: tt_<arma>; duração em art/blockbench/build_player_tiro_<equipe>.py
    "tt_arco_curto", "tt_arco_longo", "tt_arco_roldanas", "tt_besta_manivela", "tt_mosquete", "tt_bacamarte", "tt_pistola", "tt_revolver_engrenagens", "tt_rifle_bobina", "tt_repetidor", "tt_arpao_vapor", "tt_morteiro_mao",
]
BARDO = [a for a in ACTS if a.startswith(("toca_", "forte_"))]
assert ACTS.index("toca_violino") == 229 and len(ACTS) == 282, (ACTS.index("toca_violino"), len(ACTS))
# ids com clipe próprio gerado por este script (as 6 de conjuração ficam no outro arquivo)
GEN_IDS = [a for a in ACTS if a not in BARDO and a not in ("none", "di_abre", "di_fecha", "em_usa", "vd_ar_volta", "cast_forward", "cast_raise", "roar", "slam", "palm", "volley")]

# ------------------------------------------------------------ keyframes
def kf(*pairs):
    """pairs = (t, [x,y,z]) ; t em segundos (absoluto)."""
    return {f"{t:.2f}": v for t, v in pairs}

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

STRETCH = 1.6  # ⚖ golpes ficaram rápidos demais no cliente (pareciam cortados)
HOLD = 0.10    # ⚖ segura a pose do impacto antes de recuperar

def _stretch_hold(length, bones):
    """estica o tempo e congela a pose de impacto (keyframe de maior amplitude do braço/corpo)."""
    def times(b):
        return sorted({float(t) for ch in ("rotation", "position") for t in b.get(ch, {})})
    ref = bones.get("rightArm") or next(iter(bones.values()))
    rot = ref.get("rotation", {})
    peak_t = max(rot, key=lambda t: sum(abs(x) for x in rot[t])) if rot else None
    peak = float(peak_t) if peak_t is not None else length / 2
    out = {}
    for name, b in bones.items():
        nb = {}
        for ch in ("rotation", "position"):
            if ch not in b:
                continue
            kfs = {}
            items = sorted(((float(t), v) for t, v in b[ch].items()), key=lambda x: x[0])
            for t, v in items:
                nt = t * STRETCH + (HOLD if t > peak + 1e-6 else 0)
                kfs[f"{nt:.2f}"] = v
                if abs(t - peak) < 1e-6:
                    kfs[f"{t * STRETCH + HOLD:.2f}"] = v  # segura o impacto
            nb[ch] = kfs
        for k, v in b.items():
            if k not in ("rotation", "position"):
                nb[k] = v
        out[name] = nb
    return round(length * STRETCH + HOLD, 2), out

# postura de guarda por família: combos começam e terminam nela, então um golpe "emenda" no outro
GUARD = {
    "s": {"rightArm": [-35, 10, 8], "leftArm": [-20, -10, -4], "body": [0, -8, 0]},
    "a": {"rightArm": [-45, 0, 12], "leftArm": [-40, 20, 0], "body": [0, -6, 0]},
    "m": {"rightArm": [-30, 0, 12], "leftArm": [-15, 0, -4], "body": [0, -4, 0]},
    "sp": {"rightArm": [-55, -15, 0], "leftArm": [-50, 25, 0], "body": [0, -12, 0]},
    "t": {"rightArm": [-50, -10, 0], "leftArm": [-40, 20, 0], "body": [0, -10, 0]},
    "f": {"rightArm": [-70, -12, 0], "leftArm": [-75, 12, 0], "body": [0, -5, 0]},
}

def apply_guard(act, length, bones):
    """combos: 1º keyframe = guarda; recuperação termina na guarda aos ~80% e segura até o fim."""
    pfx, _, kind = act.partition("_")
    if pfx not in GUARD or not (kind.startswith("c") or kind == "fin"):
        return bones
    gd = GUARD[pfx]
    settle = round(length * 0.8, 2)
    out = {k: {kk: (dict(vv) if isinstance(vv, dict) else vv) for kk, vv in v.items()} for k, v in bones.items()}
    for bname, pose in gd.items():
        b = out.setdefault(bname, {})
        rot = b.setdefault("rotation", {})
        if not rot:
            rot["0.00"] = [0, 0, 0]
        keys = sorted(rot, key=float)
        if kind != "c1" or True:
            rot[keys[0]] = pose  # começa já em guarda (o anterior termina nela)
        # tira keyframes depois do "assentar" e fecha em guarda
        for k in keys:
            if float(k) >= settle - 1e-6 and k != keys[0]:
                rot.pop(k)
        rot[f"{settle:.2f}"] = pose
        rot[f"{length:.2f}"] = pose
    return out

def anim_def(length, bones, loop=False, act=""):
    length, bones = _stretch_hold(length, bones)
    bones = apply_guard(act, length, bones)
    # rightItem é FILHO de rightArm: copiar a rotação dobrava o giro. Braços/corpo sobrescrevem o vanilla durante a ação.
    bones = {k: dict(v) for k, v in bones.items()}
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

import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parent))
from weapon_moves import MOVES as WEAPON, HOLDS  # golpes de arma escritos à mão (v0.5.8) + posturas (v0.6)

# escudos: as poses vêm da arte (o .bbmodel delas substitui estas em bb_player_anims.py)
_sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "art/blockbench"))
from build_player_escudo import clipes as _clipes_escudo
ESCUDO = _clipes_escudo()

anims = {}
for act in GEN_IDS:
    if act in ESCUDO:
        anims[f"animation.fendas.{act}"] = ESCUDO[act]
        continue
    if act in HOLDS:  # postura em loop (s_charge): entra no laço de HOLDS
        continue
    if act in WEAPON:
        L, bones = WEAPON[act]
        anims[f"animation.fendas.{act}"] = {"animation_length": L, "bones": bones}
        continue
    L, builder, m = MOVES[act]
    kwargs = {}
    if builder is thrust and act in LUNGE:
        kwargs["lunge"] = LUNGE[act]
    bones = builder(L, m, **kwargs)
    bones.pop("body_spin_placeholder", None)
    anims[f"animation.fendas.{act}"] = anim_def(L, bones, act=act)

for name, bones in HOLDS.items():
    anims[f"animation.fendas.{name}"] = {"loop": True, "animation_length": 2.0, "bones": bones}
anims["animation.fendas.hold_esc"] = ESCUDO["hold_esc"]
from voo_anims import CLIPES as VOO  # voo mágico: corpo inclinado, fora do laço de golpes (sem arma)
anims.update({f"animation.fendas.{n}": a for n, a in VOO.items()})
anims["animation.fendas.clear"] = {"animation_length": 0.05, "bones": {"body": {"rotation": [0, 0, 0]}}}

# ---------- reações dos inimigos (v0.6): root/body/head existem em todos os mobs do Fendas e nos humanoides vanilla
def _r(L, keys):
    bones = {}
    for t, pose in keys:
        for b, v in pose.items():
            bones.setdefault(b, {}).setdefault("rotation", {})[f"{t:.2f}"] = v
    return {"animation_length": L, "bones": bones}
# v0.13.11: o corpo trava no golpe (junto com a parada da lâmina) e só depois volta
anims["animation.fendas.react_flinch"] = _r(0.46, [
    (0, {"root": [0, 0, 0], "body": [0, 0, 0], "head": [0, 0, 0]}),
    (0.04, {"root": [-8, 0, 2], "body": [-13, 0, 5], "head": [-20, 0, 3]}),
    (0.14, {"root": [-9, 0, 2], "body": [-15, 0, 6], "head": [-22, 0, 4]}),
    (0.28, {"root": [-3, 0, 0], "body": [-4, 0, 1], "head": [6, 0, 0]}),
    (0.46, {"root": [0, 0, 0], "body": [0, 0, 0], "head": [0, 0, 0]})])
anims["animation.fendas.react_heavy"] = _r(0.75, [
    (0, {"root": [0, 0, 0], "body": [0, 0, 0], "head": [0, 0, 0]}),
    (0.04, {"root": [-15, 0, 5], "body": [-20, 0, 8], "head": [-30, 0, 5]}),
    (0.24, {"root": [-18, 0, 6], "body": [-23, 0, 9], "head": [-34, 0, 6]}),
    (0.45, {"root": [-9, 0, 2], "body": [4, 0, 2], "head": [14, 0, 0]}),
    (0.75, {"root": [0, 0, 0], "body": [0, 0, 0], "head": [0, 0, 0]})])
anims["animation.fendas.react_stagger"] = _r(1.4, [
    (0, {"root": [0, 0, 0], "body": [0, 0, 0], "head": [0, 0, 0]}),
    (0.1, {"root": [-12, 0, 8], "body": [18, 0, -6], "head": [25, 0, 0]}),
    (0.4, {"root": [-6, 0, -8], "body": [24, 0, 8], "head": [32, 10, 0]}),
    (0.75, {"root": [-8, 0, 7], "body": [22, 0, -7], "head": [30, -10, 0]}),
    (1.1, {"root": [-4, 0, -3], "body": [14, 0, 3], "head": [18, 0, 0]}),
    (1.4, {"root": [0, 0, 0], "body": [0, 0, 0], "head": [0, 0, 0]})])

# ---------- Bardo: o corpo só em 3ª pessoa (em 1ª, quem toca é o attachable; bardos_gesto.py). O braço direito sustenta o instrumento
# e o esquerdo toca no ar. toca_: o som sai em 0,15 s; forte_: arma até 0,9 s e solta.
def _bardo(L, braco_d, braco_e, tronco, cabeca=None):
    fp = lambda v: [x if x == 0 else f"v.is_first_person ? 0.0 : ({x})" for x in v]
    ossos = {"rightArm": braco_d, "leftArm": braco_e, "body": tronco, **({"head": cabeca} if cabeca else {})}
    return {"animation_length": L, "bones": {o: {"rotation": {f"{t:.2f}": fp(v) for t, v in q}} for o, q in ossos.items()}}


Z = [0, 0, 0]
_TOCA = {
    # violino: ergue ao ombro e a mão do arco corre atravessada
    "violino": ([(0, Z), (.08, [-62, -12, 0]), (.3, [-64, -10, 0]), (.5, Z)],
                [(0, Z), (.07, [-58, 46, 0]), (.15, [-66, 8, 0]), (.3, [-62, 30, 0]), (.5, Z)],
                [(0, Z), (.15, [-3, -12, 0]), (.3, [-2, -8, 0]), (.5, Z)], [(0, Z), (.15, [6, -10, 8]), (.5, Z)]),
    # tambores: duas batidas, uma mão depois da outra
    "tambores": ([(0, Z), (.07, [-95, 8, 0]), (.15, [-42, 4, 0]), (.26, [-70, 6, 0]), (.5, Z)],
                 [(0, Z), (.07, [-40, 6, 0]), (.17, [-100, -8, 0]), (.25, [-42, -4, 0]), (.5, Z)],
                 [(0, Z), (.15, [8, 0, 0]), (.25, [6, 0, 0]), (.5, Z)]),
    # sinos: puxa e sacode para a frente
    "sinos": ([(0, Z), (.08, [-38, -20, 0]), (.15, [-95, 4, 0]), (.27, [-82, 8, 0]), (.5, Z)],
              [(0, Z), (.15, [18, 0, -14]), (.5, Z)],
              [(0, Z), (.08, [-5, 14, 0]), (.15, [8, -10, 0]), (.3, [5, -6, 0]), (.5, Z)]),
    # harpa: os dedos varrem as cordas de um lado ao outro
    "harpa": ([(0, Z), (.08, [-58, -8, 0]), (.3, [-60, -8, 0]), (.5, Z)],
              [(0, Z), (.06, [-70, 4, 0]), (.15, [-62, 40, 0]), (.28, [-55, 18, -8]), (.5, Z)],
              [(0, Z), (.15, [2, 8, 0]), (.5, Z)], [(0, Z), (.15, [8, 6, -6]), (.5, Z)]),
}
for n, q in _TOCA.items():
    anims[f"animation.fendas.toca_{n}"] = _bardo(.5, *q)
_FORTE = {
    "violino": ([(0, Z), (.3, [-80, -14, 0]), (.82, [-88, -16, 0]), (.9, [-72, -6, 0]), (1.05, [-70, -6, 0]), (1.35, Z)],
                [(0, Z), (.3, [-66, 34, 0]), (.8, [-92, 66, 0]), (.9, [-58, -18, 0]), (1.05, [-54, -22, 0]), (1.35, Z)],
                [(0, Z), (.8, [-10, 20, 0]), (.9, [10, -22, 0]), (1.05, [9, -20, 0]), (1.35, Z)], [(0, Z), (.8, [-12, 14, 0]), (.9, [10, -12, 8]), (1.35, Z)]),
    "tambores": ([(0, Z), (.5, [-150, 14, 0]), (.82, [-168, 18, 0]), (.9, [-38, 4, 0]), (1.08, [-34, 4, 0]), (1.35, Z)],
                 [(0, Z), (.5, [-150, -14, 0]), (.82, [-168, -18, 0]), (.9, [-38, -4, 0]), (1.08, [-34, -4, 0]), (1.35, Z)],
                 [(0, Z), (.82, [-14, 0, 0]), (.9, [20, 0, 0]), (1.08, [18, 0, 0]), (1.35, Z)], [(0, Z), (.82, [-14, 0, 0]), (.9, [14, 0, 0]), (1.35, Z)]),
    "sinos": ([(0, Z), (.45, [-20, -46, 0]), (.82, [-12, -56, 10]), (.9, [-100, 12, 0]), (1.08, [-96, 14, 0]), (1.35, Z)],
              [(0, Z), (.82, [-30, 20, 0]), (.9, [24, 0, -22]), (1.35, Z)],
              [(0, Z), (.82, [-8, 30, 0]), (.9, [12, -18, 0]), (1.08, [10, -15, 0]), (1.35, Z)]),
    "harpa": ([(0, Z), (.3, [-78, -10, 0]), (.9, [-84, -12, 0]), (1.05, [-70, -8, 0]), (1.35, Z)],
              [(0, Z), (.35, [-70, -26, 0]), (.82, [-76, -34, 0]), (.9, [-64, 52, 0]), (1.08, [-50, 56, -10]), (1.35, Z)],
              [(0, Z), (.82, [-8, -16, 0]), (.9, [6, 18, 0]), (1.35, Z)], [(0, Z), (.82, [-10, -8, 0]), (.9, [6, 8, 0]), (1.35, Z)]),
}
for n, q in _FORTE.items():
    anims[f"animation.fendas.forte_{n}"] = _bardo(1.35, *q)

# `fendas:act` tem de alcançar o último ato: as regras gravam o índice e o attachable do instrumento lê
_pj = ROOT / "BP/entities/player.json"
_t = _pj.read_text()
_novo = re.sub(r'("fendas:act":\s*\{[^}]*?"range":\s*\[\s*0,\s*)\d+', lambda m: m[1] + str(len(ACTS) - 1), _t)
if _novo != _t:
    _pj.write_text(_novo)

(RP / "animations").mkdir(parents=True, exist_ok=True)
(RP / "animations" / "fendas_player_acts.animation.json").write_text(
    json.dumps({"format_version": "1.8.0", "animations": anims}, indent=1)
)

print("animações de combate geradas:", len(anims))
