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
