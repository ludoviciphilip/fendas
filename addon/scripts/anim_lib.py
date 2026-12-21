#!/usr/bin/python3
"""anim_lib.py -- biblioteca de easing para animações Bedrock (v0.11).

Bedrock (format_version 1.8.0+) aceita por keyframe um valor simples
(lista [x,y,z], interpolado linear) OU um objeto:
    {"pre": [x,y,z], "post": [x,y,z], "lerp_mode": "linear"|"catmullrom"|"step"}
"pre" é o valor ao CHEGAR no keyframe, "post" o valor ao SAIR dele (permite
"degraus"/pops); "lerp_mode" controla a curva até o PRÓXIMO keyframe.
Bedrock NÃO tem bezier com tangentes livres -- para alcançar uma curva
ease-in/ease-out explícita nós AMOSTRAMOS pontos extras ao longo de uma curva
de easing matemática (cúbica) e escrevemos cada ponto como keyframe catmullrom;
a spline catmullrom resultante passa suavemente por todos eles. É a técnica
"emulate by sampling extra keyframes" citada no pedido.

Verificado em bedrock.dev/docs (Schemas, actor_animation:1.8.0) e confirmado
contra exporters de terceiros (ex.: Blockbench): schema exatamente o acima.

Convenções deste projeto (ver art_enemies.py): rotação em graus, eixo x do
braço -90=frente/-180=cima; usar `query.anim_time` implícito (os keyframes
já estão em segundos absolutos dentro do clipe).
"""
import json
import math
import os
from pathlib import Path

# ===================================================== Blockbench overrides =
# Shared by art_enemies.py / art_bestiario.py / art_mobs.py (all import this
# module): if a hand-built `art/blockbench/<id>.bbmodel` + sidecar
# `art/blockbench/<id>.json` manifest exist for an entity id, that id's
# geometry/texture/animation are owned by Blockbench and must NOT be
# overwritten by the procedural generators -- `bb_import.py` (run right after
# the art generators in build.sh) writes those files instead, using the exact
# names/identifiers declared in the manifest. See art/blockbench/README.md.
_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
BLOCKBENCH_DIR = _REPO_ROOT / "art" / "blockbench"


def bb_manifest(entity_id):
    """Returns the parsed manifest dict for `entity_id` if both
    art/blockbench/<entity_id>.bbmodel and the sidecar .json manifest exist,
    else None. A missing .bbmodel with a present .json (or vice-versa) is
    treated as "not ready yet" (None), not an error, so WIP assets don't
    silently break the build mid-edit."""
    bbmodel = BLOCKBENCH_DIR / f"{entity_id}.bbmodel"
    manifest = BLOCKBENCH_DIR / f"{entity_id}.json"
    if not (bbmodel.exists() and manifest.exists()):
        return None
    with open(manifest, "r", encoding="utf-8") as f:
        data = json.load(f)
    data.setdefault("entity", entity_id)
    return data


LERP_LINEAR = "linear"
LERP_SMOOTH = "catmullrom"
LERP_STEP = "step"


# ============================================================= easing (math)
def ease_out_cubic(x):
    return 1 - (1 - x) ** 3


def ease_in_cubic(x):
    return x ** 3


def ease_in_out_cubic(x):
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def ease_out_back(x, overshoot=1.70158):
    c1 = overshoot
    c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def damped_sine(x, decay=3.2, freq=2.4):
    """0..1 -> oscilação amortecida que termina em 0 (usar na fase de assentamento)."""
    return math.exp(-decay * x) * math.sin(2 * math.pi * freq * x)


# =========================================================== track building
def lerp3(a, b, t):
    return [a[i] + (b[i] - a[i]) * t for i in range(3)]


def vec(x=0.0, y=0.0, z=0.0):
    return [float(x), float(y), float(z)]


def _fmt_t(t):
    s = f"{round(t, 4):.4f}".rstrip("0").rstrip(".")
    return s if s not in ("", "-0") else "0"


def track_from_points(points, lerp_mode=LERP_SMOOTH, first_last_linear=True):
    """points: [(t, [x,y,z]), ...] tempos crescentes em segundos (absolutos no clipe).
    Gera o dict de keyframes no formato bedrock. Catmullrom precisa de vizinhos
    dos dois lados para curvar de verdade; o primeiro/último ponto do clipe
    inteiro ficam lineares por padrão (não há vizinho de fora do clipe)."""
    pts = sorted(points, key=lambda p: p[0])
    out = {}
    n = len(pts)
    for i, (t, v) in enumerate(pts):
        mode = lerp_mode
        if first_last_linear and (i == 0 or i == n - 1):
            mode = LERP_LINEAR
        key = _fmt_t(t)
        if mode == LERP_LINEAR and n <= 2:
            out[key] = [round(float(x), 4) for x in v]
        else:
            out[key] = {"post": [round(float(x), 4) for x in v], "lerp_mode": mode}
    return out


def sample_curve(t0, t1, v0, v1, ease_fn, n=5):
    """Amostra `n` pontos (incl. extremos) de v0->v1 entre t0..t1 seguindo ease_fn(0..1)->0..1.
    Usado para 'emular' uma curva de easing arbitrária como spline catmullrom."""
    pts = []
    for i in range(n):
        f = i / (n - 1) if n > 1 else 1.0
        e = ease_fn(f)
        pts.append((t0 + (t1 - t0) * f, lerp3(v0, v1, e)))
    return pts


# ================================================================ builders ==
def anticipation(axis_peak, rise, frac=0.28, amount_frac=-0.16):
    """Pequeno contramovimento antes do golpe principal (puxar para trás antes
    de avançar). `axis_peak` é o pico final (grau ou bloco) do golpe nesse eixo;
    retorna [(t, delta)] relativo, para somar à trajetória em `rise`."""
    if not axis_peak or rise <= 0.06:
        return []
    t_a = rise * frac
    return [(t_a, axis_peak * amount_frac)]


def strike(axis_peak, t_rise_start, t_rise_end, overshoot=0.14, settle_t=None):
    """Keyframes do golpe em si: sobe até ALÉM do alvo (overshoot) e cai de volta
    exatamente no alvo -- dá a sensação de impacto "pesado" em vez de parar seco.
    settle_t: tempo (abs) em que o valor volta a `axis_peak` depois do overshoot;
    default = t_rise_end + 12% da duração da subida."""
    if not axis_peak:
        return [(t_rise_end, 0.0)]
    dur = max(1e-4, t_rise_end - t_rise_start)
    if settle_t is None:
        settle_t = min(t_rise_end + dur * 0.18, t_rise_end + 0.12)
    peak_over = axis_peak * (1 + overshoot)
    return [(t_rise_end, peak_over), (settle_t, axis_peak)]


def settle(axis_from, t_start, length, decay=3.4, freq=2.2, amp=0.22, n=6):
    """Oscilação amortecida de `axis_from` até 0, usada na recuperação/pouso
    (ex.: corpo balança e para depois de um golpe pesado)."""
    if not axis_from or length <= 0.05:
        return [(t_start + length, 0.0)]
    pts = []
    for i in range(1, n):
        f = i / n
        v = axis_from * damped_sine(f, decay, freq) * amp + axis_from * (1 - f)
        pts.append((t_start + length * f, v))
    pts.append((t_start + length, 0.0))
    return pts


def follow_through(parent_points, lag=0.08, falloff=0.85, extra_amp=1.0):
    """Movimento secundário (capa, rabo, cabelo, antena): copia a trajetória do
    bone-pai com atraso de fase `lag` segundos e amplitude reduzida (`falloff`),
    emulando inércia -- o apêndice continua se movendo um instante depois do
    corpo principal parar."""
    out = []
    for t, v in parent_points:
        if isinstance(v, (list, tuple)):
            out.append((t + lag, [x * falloff * extra_amp for x in v]))
        else:
            out.append((t + lag, v * falloff * extra_amp))
    return out


def breathing_idle(amplitude=1.4, period=2.6, axis="x"):
    """Ciclo de respiração suave para idle (catmullrom fechado -- início/fim
    no mesmo valor para looping sem solavanco). Retorna pontos (t, valor)."""
    n = 8
    pts = []
    for i in range(n + 1):
        f = i / n
        v = amplitude * math.sin(2 * math.pi * f)
        pts.append((period * f, v))
    return pts


def heavy_walk_leg(stride_deg=22, period=0.9, lift=0.0, phase=0.0):
    """Ciclo de caminhada "pesada": perna some de -stride a +stride, com uma
    pausa (hold) breve no contato com o chão em vez de um seno puro -- dá peso
    (compare ao seno puro usado antes, que balança sem nunca "pisar fundo")."""
    n = 10
    pts = []
    for i in range(n + 1):
        f = (i / n + phase) % 1.0
        # seno "achatado" perto dos extremos (contato) via ease_in_out em blocos
        raw = math.sin(2 * math.pi * f)
        shaped = math.copysign(ease_in_out_cubic(abs(raw)), raw)
        pts.append((period * (i / n), stride_deg * shaped))
    return pts


# =================================================== integração com make_action_anim
def weighted_axis_points(peak, rise, hold, fall, overshoot=0.14, settle_amp=0.22):
    """Pontos (t,valor) para UM eixo de UM bone de um clipe golpe (windup/attack/
    recovery), cobrindo rise->hold->fall com antecipação + overshoot de impacto +
    assentamento amortecido, SEM alterar a duração total (rise+hold+fall) --
    o AI em enemies.ts depende dela."""
    length = rise + hold + fall
    if not peak:
        return [(0.0, 0.0), (length, 0.0)]
    pts = [(0.0, 0.0)]
    for t, v in anticipation(peak, rise):
        pts.append((t, v))
    t_rise_end = rise
    for t, v in strike(peak, pts[-1][0] if len(pts) > 1 else 0.0, t_rise_end, overshoot=overshoot):
        pts.append((min(t, rise + hold * 0.4), v))
    t_hold_end = rise + hold
    pts.append((t_hold_end, peak))
    fall_start = t_hold_end
    if fall > 0.08:
        for t, v in settle(peak, fall_start, fall, amp=settle_amp):
            pts.append((t, v))
    else:
        pts.append((length, 0.0))
    # garante monotonicamente crescente e termina exatamente em `length`
    pts = sorted(pts, key=lambda p: p[0])
    dedup = []
    for t, v in pts:
        t = max(0.0, min(length, t))
        if dedup and abs(t - dedup[-1][0]) < 1e-4:
            dedup[-1] = (t, v)
        else:
            dedup.append((t, v))
    if dedup[-1][0] < length - 1e-4:
        dedup.append((length, 0.0))
    return dedup


def weighted_action_bones(bone_tracks, rise, hold, fall, secondary=None):
    """Substituto 'pesado' (keyframes catmullrom reais) para a antiga fórmula
    molang em trapézio linear. Mesma assinatura de entrada/saída que o antigo
    `trapezoid`-based builder: bone_tracks = {bone: {"rotation"/"position": (x,y,z)}}.
    `secondary`: opcional {bone_secundario: (bone_pai, lag, falloff)} para capas/
    rabos -- copia a curva do bone pai com atraso de fase (ver follow_through)."""
    bones = {}
    axis_points_cache = {}  # (bone, channel) -> {axis_idx: points} p/ secondary motion
    for bone, tr in bone_tracks.items():
        entry = {}
        for channel in ("rotation", "position"):
            if channel not in tr:
                continue
            peaks = tr[channel]
            axis_tracks = []
            axis_points_cache[(bone, channel)] = {}
            for ai, peak in enumerate(peaks):
                pts = weighted_axis_points(peak, rise, hold, fall)
                axis_points_cache[(bone, channel)][ai] = pts
                axis_tracks.append(pts)
            merged = _merge_axis_tracks(axis_tracks)
            entry[channel] = merged
        bones[bone] = entry
    if secondary:
        for sec_bone, (parent_bone, lag, falloff) in secondary.items():
            parent_rot = axis_points_cache.get((parent_bone, "rotation"))
            if not parent_rot:
                continue
            length = rise + hold + fall
            axis_tracks = []
            for ai in range(3):
                pp = parent_rot.get(ai, [(0.0, 0.0), (length, 0.0)])
                fp = [(min(length, t), v) for t, v in follow_through(pp, lag=lag, falloff=falloff)]
                if fp[-1][0] < length - 1e-4:
                    fp.append((length, fp[-1][1]))
                axis_tracks.append(fp)
            bones.setdefault(sec_bone, {})["rotation"] = _merge_axis_tracks(axis_tracks)
    return bones


def _merge_axis_tracks(axis_tracks):
    """axis_tracks: lista de 3 listas (t,v) (uma por eixo x/y/z) -> dict bedrock
    'rotation'/'position' no formato {time_str: [x,y,z] | {post,lerp_mode}}.
    Une os timestamps das 3 trilhas (ou usa literal 0 se a trilha só tem 2 pontos
    zero-a-zero, i.e. o eixo não é usado)."""
    all_flat = all(len(t) == 2 and t[0][1] == 0 and t[1][1] == 0 for t in axis_tracks)
    if all_flat:
        return [0, 0, 0]
    times = sorted({round(t, 4) for track in axis_tracks for t, _ in track})

    def value_at(track, t):
        # keyframes explícitos já cobrem os pontos de interesse; para os tempos
        # que vieram de OUTRO eixo fazemos interpolação linear simples (o jogo
        # fará o catmullrom de verdade; isso é só para preencher o eixo "parado"
        # nesse instante, cujo valor real é constante entre seus dois pontos).
        pts = sorted(track, key=lambda p: p[0])
        if t <= pts[0][0]:
            return pts[0][1]
        if t >= pts[-1][0]:
            return pts[-1][1]
        for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
            if t0 <= t <= t1:
                a = (t - t0) / (t1 - t0 or 1)
                return v0 + (v1 - v0) * a
        return pts[-1][1]

    merged_points = []
    for t in times:
        merged_points.append((t, [value_at(axis_tracks[0], t), value_at(axis_tracks[1], t), value_at(axis_tracks[2], t)]))
    return track_from_points(merged_points)


# ================================================== avaliador (p/ anim_preview)
def _molang_scalar(v, t):
    """Avalia um valor de eixo simples: número, ou string molang básica
    (mesmo subconjunto de render_geo.eval_pose: query.anim_time/life_time)."""
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).replace("query.anim_time", str(t)).replace("query.life_time", str(t))
    s = s.replace("query.modified_distance_moved", str(t * 4)).replace("query.modified_move_speed", "1")
    s = s.replace("Math.", "math.")
    env = {"math": type("M", (), {
        "sin": staticmethod(lambda x: math.sin(math.radians(x))),
        "cos": staticmethod(lambda x: math.cos(math.radians(x))),
        "abs": abs, "clamp": staticmethod(lambda v_, a, b: max(a, min(b, v_))),
    })}
    try:
        return float(eval(s, env))
    except Exception:
        return 0.0


def _catmullrom(p0, p1, p2, p3, f):
    """Catmull-Rom (centripetal padrão uniforme) escalar, f em 0..1 entre p1 e p2."""
    f2, f3 = f * f, f * f * f
    return 0.5 * ((2 * p1) + (-p0 + p2) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f2 + (-p0 + 3 * p1 - 3 * p2 + p3) * f3)


def eval_keyframe_track(track, t, axis_default=0.0):
    """Avalia um canal (rotation/position) de UM bone no instante `t`.
    `track` pode ser:
      - número/lista de 3 (molang por eixo, canal "constante"/legado) -> _molang_scalar
      - dict {time_str: [x,y,z] | {"pre"/"post", "lerp_mode"}} -> schema real de
        keyframes do Bedrock, com catmullrom/linear/step por segmento.
    Retorna [x,y,z] float."""
    if isinstance(track, (list, tuple)) and not isinstance(track, dict):
        if track and isinstance(track[0], dict):
            pass  # não deveria acontecer (track sempre list aqui é o formato antigo)
        else:
            return [_molang_scalar(x, t) for x in track]
    if not isinstance(track, dict):
        return [0.0, 0.0, 0.0]
    keys = sorted(((float(k), v) for k, v in track.items()), key=lambda p: p[0])
    if not keys:
        return [axis_default] * 3

    def post_val(v):
        if isinstance(v, dict):
            vv = v.get("post", v.get("pre", [0, 0, 0]))
        else:
            vv = v
        return [float(x) for x in vv]

    def pre_val(v):
        if isinstance(v, dict):
            vv = v.get("pre", v.get("post", [0, 0, 0]))
        else:
            vv = v
        return [float(x) for x in vv]

    def mode_of(v):
        return v.get("lerp_mode", LERP_LINEAR) if isinstance(v, dict) else LERP_LINEAR

    if t <= keys[0][0]:
        return post_val(keys[0][1])
    if t >= keys[-1][0]:
        return pre_val(keys[-1][1])
    for i in range(len(keys) - 1):
        t0, v0 = keys[i]
        t1, v1 = keys[i + 1]
        if t0 <= t <= t1:
            f = (t - t0) / ((t1 - t0) or 1e-9)
            mode = mode_of(v1)  # lerp_mode no keyframe de CHEGADA controla o segmento (convenção deste avaliador)
            a = post_val(v0)
            b = pre_val(v1)
            if mode == LERP_STEP:
                return a
            if mode == LERP_SMOOTH:
                p0 = post_val(keys[i - 1][1]) if i - 1 >= 0 else a
                p3 = pre_val(keys[i + 2][1]) if i + 2 < len(keys) else b
                return [_catmullrom(p0[j], a[j], b[j], p3[j], f) for j in range(3)]
            return [a[j] + (b[j] - a[j]) * f for j in range(3)]
    return pre_val(keys[-1][1])


def eval_bedrock_pose(anim, t):
    """Avalia a pose completa (todos os bones) de um clipe no instante `t`.
    Usado por anim_preview.py para renderizar GIFs fiéis ao schema real
    (em vez da aproximação smoothstep de preview_anim.py, que é só p/ o jogador)."""
    out = {}
    for bone, ch in anim.get("bones", {}).items():
        r = eval_keyframe_track(ch["rotation"], t) if "rotation" in ch else None
        p = eval_keyframe_track(ch["position"], t) if "position" in ch else None
        out[bone] = (r, p)
    return out

