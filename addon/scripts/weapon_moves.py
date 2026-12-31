"""v0.5.8 — golpes de ARMA escritos à mão (substituem os arquétipos de gen_player_anims para s/a/m/sp/t).

Ideia central: durante o golpe o bone `rightItem` gira +90° em X, deixando a lâmina NA LINHA do braço.
Assim o arco do braço vira o arco da lâmina (antes a espada ficava "em pé" enquanto o braço abanava).

Convenções (conferidas com a prévia scripts/preview_anim.py e com as animações vanilla):
  braço  x: -90 = apontando para a frente, -180 = para cima;  y: + = para a direita do jogador, - = para a esquerda
  corpo  x: + = inclina para a frente;  y: + = torce para a direita
  rightItem x: 0 = lâmina perpendicular ao braço (pose vanilla), 90 = lâmina na linha do braço
Cada clipe: (duração, {bone: [(t, [x,y,z]), ...]}). Combos começam e terminam na guarda da família.
"""

def _g(arm, item, left, body):
    return {"rightArm": arm, "rightItem": item, "leftArm": left, "body": body}

GUARD = {
    "s": _g([-50, 20, 0], [45, 0, 0], [-25, -15, 0], [0, 10, 0]),
    "a": _g([-60, 15, 0], [55, 0, 0], [-45, -25, 0], [0, 12, 0]),
    "m": _g([-45, 20, 0], [40, 0, 0], [-20, -15, 0], [0, 10, 0]),
    "sp": _g([-70, 10, 0], [90, 0, 0], [-60, -35, 0], [0, 25, 0]),
    "t": _g([-70, 10, 0], [90, 0, 0], [-60, -35, 0], [0, 25, 0]),
}


def _legs(keys):
    """v0.6: pernas acompanham o golpe — recua o pé de trás na preparação, avança a esquerda no impacto.
    Golpes verticais (corpo inclinado > 20°) abrem a base."""
    out = []
    for i, (t, pose) in enumerate(keys):
        if "rightLeg" in pose or "leftLeg" in pose:
            out.append((t, pose))
            continue
        lean = (pose.get("body") or [0, 0, 0])[0]
        pose = dict(pose)
        if i == 0:
            pose["rightLeg"], pose["leftLeg"] = [14, 0, 2], [-6, 0, -2]
        elif lean > 20:
            pose["rightLeg"], pose["leftLeg"] = [26, 0, 9], [-34, 0, -9]
        else:
            pose["rightLeg"], pose["leftLeg"] = [20, 0, 3], [-28, 0, -3]
        out.append((t, pose))
    return out


def clip(fam, L, keys, start_guard=True, end_guard=True, extra=None):
    """keys: lista de (t, pose_dict) com poses parciais; preenche guarda no início/fim."""
    gd = dict(GUARD[fam], rightLeg=[0, 0, 0], leftLeg=[0, 0, 0])
    keys = _legs(keys)
    bones = {}
    seq = []
    if start_guard:
        seq.append((0.0, gd))
    seq += keys
    if end_guard:
        seq.append((L, gd))
    for t, pose in seq:
        for b, v in pose.items():
            bones.setdefault(b, []).append((t, v))
    if extra:
        for b, kfs in extra.items():
            bones[b] = kfs
    out = {}
    for b, kfs in bones.items():
        rot = {f"{t:.2f}": [round(float(x), 1) for x in v] for t, v in kfs}
        out[b] = {"rotation": rot}
    # sem override_previous_animation: com ele o /playanimation não aparecia no cliente (0.5.8)
    return round(L, 2), out


def P(arm=None, item=None, left=None, body=None):
    d = {}
    if arm is not None:
        d["rightArm"] = arm
    if item is not None:
        d["rightItem"] = item
    if left is not None:
        d["leftArm"] = left
    if body is not None:
        d["body"] = body
    return d


IN = [90, 0, 0]  # lâmina na linha do braço

MOVES = {
    # ---------------- espada: diagonal, revés, horizontal, estocada-corte vertical, giro carregado
    "s_c1": clip("s", 0.55, [
        (0.12, P([-160, 45, 0], IN, [-45, -25, 0], [0, 28, 0])),
        (0.21, P([-50, -50, 0], IN, [-10, 15, 0], [0, -22, 0])),
        (0.30, P([-30, -62, 0], [75, 0, 0], [-5, 20, 0], [0, -28, 0])),
    ]),
    "s_c2": clip("s", 0.52, [
        (0.11, P([-60, -70, 0], IN, [-15, 20, 0], [0, -30, 0])),
        (0.20, P([-125, 60, 0], IN, [-45, -25, 0], [0, 26, 0])),
        (0.28, P([-140, 72, 0], [80, 0, 0], [-45, -30, 0], [0, 30, 0])),
    ]),
    "s_c3": clip("s", 0.52, [
        (0.11, P([-92, 78, 0], IN, [-40, -30, 0], [0, 32, 0])),
        (0.19, P([-88, -58, 0], IN, [-10, 25, 0], [0, -30, 0])),
        (0.27, P([-82, -78, 0], IN, [-5, 30, 0], [0, -36, 0])),
    ]),
    "s_fin": clip("s", 0.8, [
        (0.17, P([-190, 5, 0], IN, [-170, -10, 0], [-10, 0, 0])),
        (0.29, P([-25, 0, 0], IN, [-25, 0, 0], [24, 0, 0])),
        (0.45, P([-22, 0, 0], IN, [-22, 0, 0], [26, 0, 0])),
    ]),
    "s_heavy": clip("s", 0.95, [
        (0.30, P([-95, 95, 0], IN, [-30, -40, 0], [0, 45, 0])),
        (0.42, P([-88, -95, 0], IN, [-5, 40, 0], [0, -50, 0])),
        (0.58, P([-84, -100, 0], IN, [-5, 40, 0], [0, -52, 0])),
    ]),
    # ---------------- machado: mais lento, mais peso no corpo
    "a_c1": clip("a", 0.62, [
        (0.16, P([-165, 50, 0], IN, [-150, 30, 0], [-6, 30, 0])),
        (0.27, P([-40, -45, 0], IN, [-35, -50, 0], [18, -25, 0])),
        (0.37, P([-28, -55, 0], IN, [-30, -55, 0], [20, -28, 0])),
    ]),
    "a_c2": clip("a", 0.62, [
        (0.16, P([-95, 85, 0], IN, [-80, 60, 0], [0, 38, 0])),
        (0.26, P([-90, -70, 0], IN, [-85, -90, 0], [0, -36, 0])),
        (0.36, P([-85, -82, 0], IN, [-80, -95, 0], [0, -40, 0])),
    ]),
    "a_fin": clip("a", 0.88, [
        (0.22, P([-195, 0, 0], IN, [-195, 0, 0], [-14, 0, 0])),
        (0.34, P([-15, 0, 0], IN, [-15, 0, 0], [32, 0, 0])),
        (0.52, P([-12, 0, 0], IN, [-12, 0, 0], [34, 0, 0])),
    ]),
    "a_heavy": clip("a", 1.05, [
        (0.35, P([-200, 0, 0], IN, [-200, 0, 0], [-18, 0, 0])),
        (0.48, P([-10, 0, 0], IN, [-10, 0, 0], [38, 0, 0])),
        (0.70, P([-8, 0, 0], IN, [-8, 0, 0], [40, 0, 0])),
    ], end_guard=False, extra=None),
    # ---------------- maça: martelada
    "m_c1": clip("m", 0.66, [
        (0.18, P([-175, 30, 0], IN, [-40, -20, 0], [-8, 20, 0])),
        (0.30, P([-30, -20, 0], IN, [-10, 15, 0], [22, -15, 0])),
        (0.42, P([-25, -22, 0], IN, [-10, 15, 0], [24, -16, 0])),
    ]),
    "m_fin": clip("m", 0.95, [
        (0.25, P([-200, 0, 0], IN, [-190, 0, 0], [-15, 0, 0])),
        (0.38, P([-5, 0, 0], IN, [-5, 0, 0], [36, 0, 0])),
        (0.60, P([-5, 0, 0], IN, [-5, 0, 0], [38, 0, 0])),
    ]),
    "m_heavy": clip("m", 1.1, [
        (0.35, P([-205, 0, 0], IN, [-200, 0, 0], [-20, 0, 0])),
        (0.50, P([0, 0, 0], IN, [0, 0, 0], [40, 0, 0])),
        (0.75, P([0, 0, 0], IN, [0, 0, 0], [42, 0, 0])),
    ], end_guard=False),
    # ---------------- lança: estocadas (a lâmina já fica na linha do braço na guarda)
    "sp_c1": clip("sp", 0.45, [
        (0.10, P([-80, 15, 0], IN, [-55, -40, 0], [0, 32, 0])),
        (0.18, P([-92, -5, 0], IN, [-80, -20, 0], [10, -10, 0])),
        (0.26, P([-92, -5, 0], IN, [-80, -20, 0], [10, -10, 0])),
    ], extra=None),
    "sp_c2": clip("sp", 0.48, [
        (0.09, P([-75, 20, 0], IN, [-50, -45, 0], [0, 35, 0])),
        (0.16, P([-95, -2, 0], IN, [-82, -18, 0], [10, -12, 0])),
        (0.24, P([-80, 15, 0], IN, [-55, -40, 0], [0, 30, 0])),
        (0.31, P([-98, -8, 0], IN, [-85, -15, 0], [12, -15, 0])),
    ]),
    "sp_c3": clip("sp", 0.52, [
        (0.12, P([-92, 80, 0], IN, [-60, 40, 0], [0, 40, 0])),
        (0.21, P([-88, -65, 0], IN, [-80, -70, 0], [0, -35, 0])),
        (0.29, P([-85, -75, 0], IN, [-80, -80, 0], [0, -40, 0])),
    ]),
    "sp_fin": clip("sp", 0.62, [
        (0.16, P([-70, 25, 0], IN, [-45, -50, 0], [-6, 40, 0])),
        (0.26, P([-95, -10, 0], IN, [-90, -10, 0], [22, -20, 0])),
        (0.40, P([-95, -10, 0], IN, [-90, -10, 0], [22, -20, 0])),
    ]),
    "sp_heavy": clip("sp", 0.8, [
        (0.25, P([-100, 100, 0], IN, [-60, 50, 0], [0, 50, 0])),
        (0.38, P([-85, -100, 0], IN, [-80, -90, 0], [0, -55, 0])),
        (0.52, P([-82, -105, 0], IN, [-80, -95, 0], [0, -56, 0])),
    ]),
    # ---------------- tridente
    "t_c1": clip("t", 0.5, [
        (0.11, P([-78, 18, 0], IN, [-52, -42, 0], [0, 34, 0])),
        (0.20, P([-94, -6, 0], IN, [-82, -18, 0], [12, -12, 0])),
        (0.28, P([-94, -6, 0], IN, [-82, -18, 0], [12, -12, 0])),
    ]),
    "t_c2": clip("t", 0.55, [
        (0.13, P([-150, 55, 0], IN, [-60, -20, 0], [-5, 30, 0])),
        (0.23, P([-50, -45, 0], IN, [-30, 20, 0], [16, -25, 0])),
        (0.32, P([-40, -55, 0], IN, [-25, 25, 0], [18, -28, 0])),
    ]),
    "t_fin": clip("t", 0.8, [
        (0.20, P([-185, 0, 0], IN, [-170, 0, 0], [-12, 0, 0])),
        (0.32, P([-60, 0, 0], IN, [-40, 0, 0], [30, 0, 0])),
        (0.50, P([-58, 0, 0], IN, [-40, 0, 0], [30, 0, 0])),
    ]),
    "t_heavy": clip("t", 0.85, [
        (0.28, P([-60, 30, 0], IN, [-40, -55, 0], [-8, 45, 0])),
        (0.40, P([-100, -12, 0], IN, [-95, -12, 0], [26, -24, 0])),
        (0.58, P([-100, -12, 0], IN, [-95, -12, 0], [26, -24, 0])),
    ], end_guard=False),
}

# pesados terminam em pose neutra (o jogo mistura de volta para o vanilla)
for k in ("a_heavy", "m_heavy", "t_heavy"):
    L, bones = MOVES[k]
    for b in bones.values():
        b["rotation"][f"{L:.2f}"] = [0, 0, 0]


# ---------------- v0.6: posturas paradas/andando (loop), tocadas no mesmo canal dos golpes ----------------
# "carry" = fora de combate (espada no ombro, lança em pé); "guard" = em combate (igual à guarda dos combos,
# então o golpe sai da postura sem salto). "-this + v" anula o balanço vanilla do braço (truque das animações vanilla).
def _abs(v, breath=0.0):
    x, y, z = v
    bx = f" + math.sin(query.anim_time * 140) * {breath}" if breath else ""
    return [f"-this + ({x}){bx}", f"-this + ({y})", f"-this + ({z})"]


CARRY = {
    "s": {"rightArm": [-30, 0, 5], "rightItem": [-110, 0, 0]},
    "a": {"rightArm": [-34, 0, 6], "rightItem": [-115, 0, 0]},
    "m": {"rightArm": [-30, 0, 6], "rightItem": [-112, 0, 0]},
    "sp": {"rightArm": [-15, 0, 5], "rightItem": [-75, 0, 0]},
    "t": {"rightArm": [-15, 0, 5], "rightItem": [-75, 0, 0]},
}
FIST_GUARD = {"rightArm": [-70, -12, 0], "leftArm": [-75, 12, 0], "body": [0, -5, 0]}

HOLDS = {}
# v0.6.3: no jogo a rotação do rightItem não bateu com a prévia (arma saía de lado). Enquanto calibramos
# (/fendas:animteste → poses A–F), as posturas mexem só braço/corpo e deixam a arma na pegada vanilla.
for fam in GUARD:
    g = GUARD[fam]
    HOLDS[f"hold_{fam}_guard"] = {b: {"rotation": _abs(v, 1.5) if b in ("rightArm", "leftArm") else v} for b, v in g.items() if b != "rightItem"}
    HOLDS[f"hold_{fam}_guard"]["rightArm"] = {"rotation": _abs([-30, 8, 0], 1.5)}
HOLDS["hold_f_guard"] = {b: {"rotation": _abs(v, 1.5) if b != "body" else v} for b, v in FIST_GUARD.items()}
# calibração: braço da "espada no ombro" + rotações candidatas do item (3 s cada)
CALIB = {"a": [-110, 0, 0], "b": [0, -110, 0], "c": [0, 0, -110], "d": [0, 0, 110], "e": [0, 110, 0], "f": [110, 0, 0]}
for k, v in CALIB.items():
    HOLDS[f"calib_{k}"] = {"rightArm": {"rotation": [-30, 0, 5]}, "rightItem": {"rotation": v}}


# ---------------- v0.13: espada longa, golpes contextuais ----------------
# Reserva do gerador (poses-chave). A versão final é a do art/blockbench/player_anims_espada.bbmodel
# (bb_player_anims.py substitui); os tempos de duração e impacto têm que ser os mesmos.
# Impactos: s_run 0,30 · s_dodge 0,18 · s_charged 0,34. s_charge é postura em loop (2 s).
_B = ("rightArm", "rightItem", "leftArm", "body", "rightLeg", "leftLeg")
MOVES["s_run"] = clip("s", 0.7, [
    (0.00, dict(zip(_B, ([-17.6, 100.0, 12.4], [51.4, 45.0, 0.0], [-52.8, -30.3, -30.6], [18.0, 24.0, 0.0], [34.0, 0.0, 3.0], [-30.0, 0.0, -3.0])))),
    (0.12, dict(zip(_B, ([-47.0, 81.6, 0.0], [70.1, 45.0, 0.0], [-60.8, -44.7, -40.0], [23.0, 40.0, 0.0], [24.0, 0.0, 3.0], [-46.0, 0.0, -3.0])))),
    (0.22, dict(zip(_B, ([-43.0, 34.9, 4.7], [62.3, 13.1, 0.0], [-49.2, -22.3, -35.0], [24.0, 8.0, 0.0], [36.0, 0.0, 5.0], [-50.0, 0.0, -5.0])))),
    (0.30, dict(zip(_B, ([-102.2, 20.5, 11.2], [56.4, -8.8, 0.0], [-8.3, -34.0, -40.0], [22.0, -20.0, 0.0], [44.0, 0.0, 7.0], [-52.0, 0.0, -6.0])))),
    (0.40, dict(zip(_B, ([-135.0, 44.3, 29.1], [48.0, -36.9, 0.0], [-22.3, -67.3, -40.0], [9.0, -34.0, 0.0], [42.0, 0.0, 7.0], [-48.0, 0.0, -6.0])))),
    (0.50, dict(zip(_B, ([-135.0, 28.9, 22.8], [46.9, -34.0, 0.0], [-19.2, -71.7, -36.0], [8.0, -28.0, 0.0], [32.0, 0.0, 5.0], [-38.0, 0.0, -5.0])))),
], start_guard=False)
MOVES["s_dodge"] = clip("s", 0.5, [
    (0.00, dict(zip(_B, ([-73.8, -16.9, 40.0], [11.6, -45.0, 0.0], [-32.6, -31.6, -39.4], [28.0, -44.0, 0.0], [46.0, 0.0, 14.0], [-50.0, 0.0, -14.0])))),
    (0.08, dict(zip(_B, ([-84.5, -9.9, 40.0], [5.4, -45.0, 0.0], [-31.7, -39.8, -40.0], [31.0, -52.0, 0.0], [50.0, 0.0, 15.0], [-52.0, 0.0, -15.0])))),
    (0.18, dict(zip(_B, ([-99.7, -3.2, 1.2], [73.3, -5.0, 0.0], [-4.2, -49.8, -40.0], [25.0, 2.0, 0.0], [46.0, 0.0, 14.0], [-52.0, 0.0, -14.0])))),
    (0.25, dict(zip(_B, ([-107.8, 0.1, -29.1], [53.7, 45.0, 0.0], [28.4, -39.4, -40.0], [17.0, 36.0, 0.0], [40.0, 0.0, 13.0], [-46.0, 0.0, -13.0])))),
    (0.33, dict(zip(_B, ([-111.2, 0.9, -36.9], [24.5, 45.0, 0.0], [31.5, -43.8, -37.0], [16.0, 42.0, 0.0], [36.0, 0.0, 12.0], [-42.0, 0.0, -12.0])))),
], start_guard=False)
MOVES["s_charged"] = clip("s", 1.0, [
    (0.00, dict(zip(_B, ([-111.9, 90.6, 20.6], [105.0, -45.0, 0.0], [-98.4, 21.8, 15.6], [-7.0, 36.0, 0.0], [22.0, 0.0, 8.0], [-26.0, 0.0, -6.0])))),
    (0.14, dict(zip(_B, ([-135.0, 20.5, -18.1], [8.9, 45.0, 0.0], [-110.6, 3.0, 23.8], [-13.0, 44.0, 0.0], [16.0, 0.0, 8.0], [-40.0, 0.0, -6.0])))),
    (0.25, dict(zip(_B, ([-135.0, 46.2, 26.2], [79.5, 15.0, 0.0], [-133.4, 22.5, 5.6], [4.0, 14.0, 0.0], [24.0, 0.0, 7.0], [-52.0, 0.0, -7.0])))),
    (0.34, dict(zip(_B, ([-98.5, 1.9, -11.4], [105.0, 45.0, 0.0], [-96.7, 47.4, -20.8], [27.0, -28.0, 0.0], [42.0, 0.0, 9.0], [-50.0, 0.0, -9.0])))),
    (0.44, dict(zip(_B, ([-94.3, 0.2, -16.2], [105.0, 45.0, 0.0], [-87.3, 48.6, -15.2], [29.0, -31.0, 0.0], [43.0, 0.0, 9.0], [-50.0, 0.0, -9.0])))),
    (0.60, dict(zip(_B, ([-83.6, -6.7, -13.3], [98.3, 45.0, 0.0], [-80.3, 38.3, -19.4], [35.0, -33.0, 0.0], [44.0, 0.0, 10.0], [-48.0, 0.0, -10.0])))),
    (0.80, dict(zip(_B, ([-58.6, -6.7, 6.1], [53.3, 1.9, 0.0], [-57.9, 26.7, -38.1], [17.0, -10.0, 0.0], [24.0, 0.0, 6.0], [-28.0, 0.0, -6.0])))),
], start_guard=False)
HOLDS["s_charge"] = {
    "rightArm": {"rotation": ['-111.9 + math.sin(query.anim_time * 180) * 1.6', 90.6, 20.6]},
    "rightItem": {"rotation": [105.0, -45.0, 0.0]},
    "leftArm": {"rotation": ['-98.4 + math.sin(query.anim_time * 180) * 1.6', 21.8, 15.6]},
    "body": {"rotation": [-7.0, 36.0, 0.0]},
    "head": {"rotation": [4.2, -25.9, 0.0]},
    "rightLeg": {"rotation": [22.0, 0.0, 8.0]},
    "leftLeg": {"rotation": [-26.0, 0.0, -6.0]},
}
# machado (v0.13.17): reservas com a duração certa; os clipes de verdade vêm de art/blockbench/player_anims_machado.bbmodel
for _n, _de, _L in (("a_run", "s_run", 0.75), ("a_dodge", "s_dodge", 0.55), ("a_charged", "s_charged", 1.05)):
    MOVES[_n] = (_L, MOVES[_de][1])
HOLDS["a_charge"] = HOLDS["s_charge"]
# adaga e alabarda (v0.13.19): reservas; os clipes vêm de art/blockbench/player_anims_{adaga,alabarda}.bbmodel
for _n, _L in {"d_c1": .42, "d_c2": .40, "d_c3": .42, "d_fin": .62, "d_heavy": .70, "d_run": .55, "d_dodge": .42, "d_charged": .80,
               "h_c1": .78, "h_c2": .78, "h_fin": 1.0, "h_heavy": .98, "h_run": .80, "h_dodge": .64, "h_charged": 1.12}.items():
    MOVES[_n] = (_L, MOVES["s_c1"][1])
HOLDS["d_charge"] = HOLDS["h_charge"] = HOLDS["s_charge"]
# técnicas próprias (v0.13.20): reservas; os clipes vêm de art/blockbench/player_anims_artes.bbmodel
for _n, _L in {"s_arte": 1.60, "s_arte2": 1.05, "a_arte": 1.55, "sp_arte": 1.30, "m_arte": 1.75}.items():
    MOVES[_n] = (_L, MOVES["s_c1"][1])
# lança e maça (v0.13.23): reservas; os clipes vêm de art/blockbench/player_anims_{lanca,maca}.bbmodel
for _n, _L in {"sp_c1": .50, "sp_c2": .50, "sp_c3": .66, "sp_fin": .86, "sp_heavy": .96, "sp_run": .76, "sp_dodge": .54, "sp_charged": 1.0,
               "m_c1": .74, "m_c2": .74, "m_fin": 1.06, "m_heavy": 1.20, "m_run": .88, "m_dodge": .64, "m_charged": 1.26}.items():
    MOVES[_n] = (_L, MOVES["s_c1"][1])
HOLDS["sp_charge"] = HOLDS["m_charge"] = HOLDS["s_charge"]
# Cinzas de Guerra (v0.13.24): reservas; os clipes vêm de art/blockbench/player_anims_cinzas.bbmodel
for _n, _L in {'arte_giro': 1.1, 'arte_investida': 0.95, 'arte_pisao': 1.15, 'arte_execucao': 1.3, 'arte_vendaval': 1.05, 'arte_fenda': 1.4, 'arte_gancho': 1.05, 'arte_perfura': 1.0, 'arte_chuva': 1.1}.items():
    MOVES[_n] = (_L, MOVES["s_c1"][1])
# Cinzas da 0.13.29: art/blockbench/player_anims_cinzas2.bbmodel
for _n, _L in {'arte_passo': 0.9, 'arte_grito': 1.2, 'arte_contra': 1.4, 'arte_revide': 0.75, 'arte_lunar': 1.0, 'arte_disco': 1.45, 'arte_furia': 1.1, 'arte_sombras': 1.15, 'arte_marca': 0.8, 'arte_lua': 1.35, 'arte_dragao': 1.75, 'arte_sino': 1.3, 'arte_mil': 1.45, 'arte_mare': 1.2}.items():
    MOVES[_n] = (_L, MOVES["s_c1"][1])
# arcos e armas de fogo (0.13.30): art/blockbench/player_anims_distancia.bbmodel
for _n, _L in {'ar_puxa': 0.5, 'b_tiro': 1.0, 'o_tiro': 0.7, 'ar_solta': 0.7, 'arte_estelar': 1.7, 'arte_recuo': 0.95, 'arte_olho': 0.95, 'g_tiro': 0.8, 'g_recarga': 2.2, 'p_tiro': 0.65, 'p_recarga': 1.2}.items():
    MOVES[_n] = (_L, MOVES["s_c1"][1])
# armas a vapor (0.16.9): art/blockbench/player_anims_vapor.bbmodel
for _n, _L in {'vd_bs_tiro': .35, 'vd_bs_recarga': 2.5, 'vd_rv_tiro': .5, 'vd_rv_descarga': 1.0, 'vd_rv_recarga': 3.0, 'vd_ar_tiro': .6, 'vd_ar_recarga': 6.0, 'vd_mo_tiro': .7, 'vd_mo_recarga': 3.5}.items():
    MOVES[_n] = (_L, MOVES["s_c1"][1])
# Cinzas da 0.13.32: art/blockbench/player_anims_cinzas3.bbmodel
for _n, _L in {'arte_jardim': 1.45, 'arte_valsa': 1.65, 'arte_racha': 1.3, 'arte_ciclone': 2.45, 'arte_colheita': 1.25, 'arte_punhais': 0.85, 'arte_veu': 0.9, 'arte_veneno': 1.05, 'arte_moinho': 2.25, 'arte_estande': 1.3, 'arte_ceifa': 1.35, 'arte_juizo': 1.65, 'arte_pele': 1.0, 'arte_abalo': 2.1, 'arte_relampago': 1.1, 'arte_andorinha': 1.25, 'arte_olhomar': 1.2, 'arte_arpao': 1.05, 'arte_tormenta': 1.5, 'arte_abraco': 1.35, 'arte_certeiro': 1.55, 'arte_ligeira': 0.75, 'arte_coronha': 0.8, 'arte_chumbo': 1.4}.items():
    MOVES[_n] = (_L, MOVES["s_c1"][1])
# katana (0.13.33): art/blockbench/player_anims_{katana,cinzas4}.bbmodel
for _n, _L in {"k_c1": .52, "k_c2": .50, "k_c3": .56, "k_fin": .96, "k_heavy": .92, "k_run": .70, "k_dodge": .50, "k_charged": 1.02,
               "arte_saque": 1.45, "arte_flores": 1.95, "arte_fluxo": 1.15, "arte_rubra": 1.25, "arte_embainha": 1.35, "arte_desvia": 2.15, "k_arte": 1.75}.items():
    MOVES[_n] = (_L, MOVES["s_c1"][1])
HOLDS["k_charge"] = HOLDS["s_charge"]
# técnicas do arsenal (0.13.34): art/blockbench/player_anims_arsenal.bbmodel
for _n, _L in {"s_rosa": 2.30, "a_bafo": 2.45, "d_reflexo": 1.75, "h_nevasca": 2.00, "m_gigante": 2.05, "sp_dragao": 1.55, "t_abismo": 2.15, "g_tocata": 2.30}.items():
    MOVES[_n] = (_L, MOVES["s_c1"][1])
# espadona (0.13.35): art/blockbench/player_anims_{espadona,cinzas5}.bbmodel
for _n, _L in {'gs_c1': 1.04, 'gs_c2': 1.06, 'gs_fin': 1.5, 'gs_heavy': 1.52, 'gs_run': 1.14, 'gs_dodge': 0.84, 'gs_charged': 1.66, 'arte_muralha': 2.95, 'arte_rebatida': 1.42, 'arte_enterro': 1.6, 'arte_teimosia': 1.35, 'arte_horizonte': 2.35, 'arte_ariete': 1.6, 'gs_tumulo': 2.4, 'gs_eclipse': 2.95}.items():
    MOVES[_n] = (_L, MOVES["s_c1"][1])
HOLDS["gs_charge"] = HOLDS["s_charge"]
# foice (0.16.2): art/blockbench/player_anims_foice.bbmodel
for _n, _L in {'fc_c1': .90, 'fc_c2': .92, 'fc_fin': 1.36, 'fc_heavy': 1.38, 'fc_run': 1.06, 'fc_dodge': .76, 'fc_charged': 1.58, 'fc_lanca': .80, 'fc_pega': .50}.items():
    MOVES[_n] = (_L, MOVES["s_c1"][1])
HOLDS["fc_charge"] = HOLDS["s_charge"]
# foices lendárias (0.16.4): art/blockbench/player_anims_foice_lendarias.bbmodel
for _n, _L in {"fc_colheita": 2.70, "fc_badaladas": 2.70}.items():
    MOVES[_n] = (_L, MOVES["s_c1"][1])
# Cinzas da foice (0.16.5): os clipes também vêm de player_anims_foice.bbmodel
for _n, _L in {'fc_hora': .90, 'fc_finca': 1.00, 'fc_sulco': 1.10, 'fc_safra': 1.20}.items():
    MOVES[_n] = (_L, MOVES["s_c1"][1])
# Foice Lançada: a mão fica vazia no desenho (o item continua no inventário). classes/foice.ts repõe enquanto ela voa
HOLDS["fc_vazia"] = {"rightItem": {"scale": [0.0, 0.0, 0.0]}}
# espada curta, machadinha, luvas e tridente (0.13.48): art/blockbench/player_anims_{curtas,cinzas6,luvas,cinzas7,tridente,unicas48}.bbmodel
for _n, _L in {'ss_c1': 0.6, 'ss_c2': 0.6, 'ss_c3': 0.66, 'ss_fin': 0.96, 'ss_heavy': 1.0, 'ss_run': 0.8, 'ss_dodge': 0.6, 'ss_charged': 1.0, 'hx_c1': 0.66, 'hx_c2': 0.66, 'hx_c3': 0.7, 'hx_fin': 1.04, 'hx_heavy': 1.06, 'hx_run': 0.84, 'hx_dodge': 0.62, 'hx_charged': 1.06, 'arte_pomo': 0.9, 'arte_vaivem': 1.4, 'arte_duelo': 1.0, 'arte_tesoura': 1.1, 'arte_legua': 1.2, 'arte_arremesso': 1.3, 'arte_lenha': 1.5, 'arte_rasteira': 1.0, 'arte_ricochete': 1.0, 'arte_crava': 1.4, 'gl_c1': 0.5, 'gl_c2': 0.52, 'gl_c3': 0.6, 'gl_fin': 0.96, 'gl_heavy': 1.1, 'gl_run': 0.8, 'gl_dodge': 0.56, 'gl_charged': 1.1, 'arte_rajada': 1.7, 'arte_uppercut': 1.1, 'arte_tremor': 1.3, 'arte_agarra': 1.6, 'arte_ossos': 1.2, 'gl_pistao': 1.8, 'tr_c1': 0.8, 'tr_c2': 0.8, 'tr_c3': 0.9, 'tr_fin': 1.24, 'tr_heavy': 1.3, 'tr_run': 0.96, 'tr_dodge': 0.74, 'tr_charged': 1.2, 'ss_partido': 1.9, 'hx_revoada': 1.8}.items():
    MOVES[_n] = (_L, MOVES["s_c1"][1])
for _p in ("ss", "hx", "gl", "tr"): HOLDS[f"{_p}_charge"] = HOLDS["s_charge"]
for _p in ("gl", "tr"): HOLDS[f"hold_{_p}_guard"] = HOLDS[f"hold_{_p}_descanso"] = HOLDS["s_charge"]   # trocadas pelas do Blockbench

# técnicas de tiro (0.16.13): a duração de cada `tt_<arma>` mora no construtor da equipe (art/blockbench/build_player_tiro_*.py);
# o clipe daqui é só a reserva, que o .bbmodel do construtor substitui em bb_player_anims.py
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2] / "art/blockbench"))
for _equipe in ("cordas", "polvora", "vapor"):
    for _n, _L in __import__(f"build_player_tiro_{_equipe}").DURA.items():
        MOVES[_n] = (_L, MOVES["s_c1"][1])
