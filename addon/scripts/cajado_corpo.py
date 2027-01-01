"""Clipes de corpo de quem conjura com CAJADO (chamado por gen_particles.py), com o mesmo esquema das varinhas (varinha_corpo.py):
`conjc_*` / `soltac_*` = mão principal; com `_e`, espelhado para a secundária (magia/conjuracao.ts, `clipeDoFoco`).

Cada quadro diz para onde a haste aponta e onde o pé dela fica; o giro do `rightItem` é calculado (não chutado), e a mão desliza
pela haste para o pé encostar no chão sem atravessá-lo. A mão esquerda vai até a haste na forte e na suprema.
Todos os canais valem zero em 1ª pessoa: lá o gesto é do attachable (art/armas/cajados_gesto.py)."""
import math

import numpy as np

from render_geo import rot_matrix

PE = 12.0                                   # px do punho ao pé da haste (os seis medem de 11,6 a 12,5)
TOMBO = 46                                  # giro do osso `arma` no attachable (gen_armas.DEITA)
SEGURA = -18.0                              # animation.player.holding: o jogo soma isto ao braço que segura
PUNHO = np.array([-6., 14, 0])
P_OMBRO, P_ITEM = np.array([-5., 22, 0]), np.array([-6., 15, 1])
P_OMBRO_E, P_MAO_E = np.array([5., 22, 0]), np.array([6., 12, 0])
P_TRONCO = np.array([0., 24, 0])
R = lambda r: rot_matrix(-r[0], r[1], -r[2])      # giros do arquivo (como em gen_armas e nos attachables)
HASTE = R((TOMBO, 0, 0)) @ np.array([0., 1, 0])   # direção da haste no espaço do rightItem
OSSOS = ("rightArm", "rightItem", "leftArm", "body", "head", "rightLeg", "leftLeg", "root")
TROCA = {"rightArm": "leftArm", "leftArm": "rightArm", "rightItem": "leftItem", "leftItem": "rightItem", "rightLeg": "leftLeg", "leftLeg": "rightLeg"}
NADA3 = (0, 0, 0)


def euler(M):
    ry = math.asin(max(-1, min(1, -M[2, 0]))); rx = math.atan2(M[2, 1], M[2, 2]); rz = math.atan2(M[1, 0], M[0, 0])
    return [-math.degrees(rx), math.degrees(ry), -math.degrees(rz)]


def leva(a, b):
    """o menor giro que leva o vetor a ao b"""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), float(a @ b)
    if c < -.9999: return np.diag([1., -1, -1])
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)


def monta(piv, M, pos=0.0):
    return M, piv - M @ piv + pos


def junta(pai, filho): return pai[0] @ filho[0], pai[0] @ filho[1] + pai[1]


def Q(ra=NADA3, d=None, pe=None, body=NADA3, head=NADA3, pd=NADA3, pl=NADA3, alto=0.0, duas=0.0, desliza=0.0):
    """um quadro: braço, direção da haste (x: negativo = direita do mago; z: negativo = à frente), altura do pé (None = solta),
    tronco, cabeça, pernas, altura do corpo e quanto a mão esquerda vai à haste (0..1)"""
    return {"ra": np.array(ra, float), "d": None if d is None else np.array(d, float), "pe": pe, "body": np.array(body, float),
            "head": np.array(head, float), "pd": np.array(pd, float), "pl": np.array(pl, float), "alto": alto, "duas": duas, "desliza": desliza}


def esqueleto(q):
    """(tronco, braço direito) no espaço do modelo, já com o braço abaixado que o jogo soma"""
    raiz = (np.eye(3), np.array([0., q["alto"], 0]))
    tronco = junta(raiz, monta(P_TRONCO, R(q["body"])))
    braco = junta(tronco, monta(P_OMBRO, R(q["ra"] + [SEGURA, 0, 0])))
    return tronco, braco


def natural(q):
    """para onde a haste aponta sem mexer no pulso"""
    return esqueleto(q)[1][0] @ HASTE


def desliza_de(q):
    """quanto a mão sobe (+) ou desce pela haste para o pé ficar na altura pedida"""
    if q["pe"] is None: return q["desliza"]
    _, braco = esqueleto(q)
    d = q["d"] / np.linalg.norm(q["d"])
    Ri = braco[0].T @ leva(braco[0] @ HASTE, d) @ braco[0]
    punho = braco[0] @ (Ri @ (PUNHO - P_ITEM) + P_ITEM) + braco[1]
    return (q["pe"] - punho[1]) / d[1] + PE


def resolve(q, s):
    """canais do clipe num quadro: o `rightItem` que aponta a haste em q['d'] deslizada de `s`, e o braço esquerdo"""
    tronco, braco = esqueleto(q)
    d = q["d"] / np.linalg.norm(q["d"])
    Ri = braco[0].T @ leva(braco[0] @ HASTE, d) @ braco[0]
    punho = braco[0] @ (Ri @ (PUNHO - P_ITEM) + P_ITEM) + braco[1]
    if d[1] > .3: s = max(s, PE - punho[1] / d[1])           # o pé nunca entra no chão
    pos = braco[0].T @ (d * s)
    punho = punho + d * s
    la = np.zeros(3)
    if q["duas"] > 0:
        ombro = tronco[0] @ P_OMBRO_E + tronco[1]
        # o ponto da haste que o braço esquerdo (comprimento fixo) alcança melhor, sem ficar em cima da direita
        L = np.linalg.norm(P_MAO_E - P_OMBRO_E)
        ks = [k for k in np.arange(-9, 12.1, .5) if abs(k) >= 3.0 and k - s >= -PE + 1]
        k = min(ks, key=lambda k: abs(np.linalg.norm(punho + d * (k - s) - ombro) - L) + .02 * abs(k - 5))
        alvo = punho + d * (k - s)
        base = tronco[0]
        M = base.T @ leva(base @ (P_MAO_E - P_OMBRO_E), alvo - ombro) @ base
        la = np.array(euler(M)) * q["duas"]
    else:
        la = q.get("la", np.zeros(3))
    return {"rightArm": q["ra"], "rightItem": np.array(euler(Ri)), "rightItem_pos": pos, "leftArm": la, "body": q["body"], "head": q["head"],
            "rightLeg": q["pd"], "leftLeg": q["pl"], "root": np.array([0, q["alto"], 0])}


suave = lambda u: u * u * (3 - 2 * u)
CURVAS = {None: suave, "bate": lambda u: u ** 3, "solta": lambda u: 1 - (1 - u) ** 2}
ZERO = {o: np.zeros(3) for o in OSSOS + ("rightItem_pos",)}


def _completa(q):
    if q is None: return None
    if q["d"] is None: q["d"] = natural(q)
    return q


def pose_em(t, quadros):
    """canais no instante t; quadros = [(t, Q ou None = parado sem gesto, curva)]"""
    par = [(x[0], _completa(x[1]), x[2] if len(x) > 2 else None) for x in quadros]
    for (a, A, _), (b, B, curva) in zip(par, par[1:]):
        if t <= b:
            u = CURVAS[curva](max(0.0, min(1.0, (t - a) / (b - a))))
            break
    else:
        A = B = par[-1][1]; u = 1.0
    if A is None and B is None: return {o: v.copy() for o, v in ZERO.items()}
    if A is None or B is None:
        # entrando no gesto ou saindo dele: os canais vão de zero até a pose resolvida
        q = A or B; c = resolve(q, desliza_de(q))
        k = u if A is None else 1 - u
        return {o: v * k for o, v in c.items()}
    q = {k: (A[k] + (B[k] - A[k]) * u) if isinstance(A[k], np.ndarray) else (A[k] if k in ("pe", "duas", "desliza", "alto") else None) for k in A}
    q["alto"] = A["alto"] + (B["alto"] - A["alto"]) * u
    q["duas"] = A["duas"] + (B["duas"] - A["duas"]) * u
    q["pe"], q["desliza"] = None, 0.0
    sa, sb = desliza_de(A), desliza_de(B)
    c = resolve({**q, "duas": 1.0 if q["duas"] > 0 else 0}, sa + (sb - sa) * u)
    if q["duas"] > 0: c["leftArm"] = c["leftArm"] * q["duas"]
    return c


# ---------------------------------------------------------------- os gestos

PERNAS = dict(pd=(7, 0, 4), pl=(-9, 0, -4))
PASSO = dict(pd=(20, 0, 4), pl=(-24, 0, -4))
PE_NO_CHAO = (-.04, 1, .2)               # a cabeça tomba um nada para trás: o pé fica à frente, longe das pernas e da saia

# barreira: ergue um palmo e bate o pé no chão
B_ARMA = Q((-66, 8, 10), PE_NO_CHAO, 5.0, body=(-4, -6, 0), head=(-6, 0, 0), **PERNAS)
B_BATE = Q((-42, 12, 12), PE_NO_CHAO, 0.0, body=(6, -8, 0), head=(8, 0, 0), alto=-.4, **PERNAS)

# rápida: recua e estoca à frente
R_RECUA = Q((-28, 14, 16), (-.1, .42, -.9), body=(0, 22, 0), head=(0, -14, 0), **PERNAS)
R_ESTOCA = Q((-86, 14, 6), (-.02, .1, -1), body=(6, -20, 0), head=(0, 14, 0), desliza=6.0, **PASSO)

# média: ergue a haste em pé (o attachable a gira) e aponta
M_GIRA = Q((-72, -6, 14), (-.05, 1, -.12), body=(-3, 14, 0), head=(-6, -10, 0), **PERNAS)
M_ALTO = Q((-104, -10, 12), (.06, 1, -.2), body=(-6, 6, 0), head=(-14, -4, 0), **PERNAS, alto=.4)
M_APONTA = Q((-96, 14, 4), (-.02, .34, -.94), body=(5, -18, 0), head=(0, 12, 0), desliza=6.0, **PASSO)

# forte: junta as mãos na haste, ergue pesado e desce cravando
F_PEGA = Q((-62, -18, 4), (.2, 1, .2), 0.0, body=(7, 6, 0), head=(10, 0, 0), duas=1.0, **PERNAS, alto=-.5)
F_ERGUE = Q((-146, -24, 0), (.1, 1, .22), body=(-7, 5, 0), head=(-18, 0, 0), duas=1.0, **PERNAS, alto=.5)
F_TOPO = Q((-156, -24, 0), (.1, 1, .34), body=(-8, 6, 0), head=(-22, 0, 0), duas=1.0, **PERNAS, alto=.9)
F_DESCE = Q((-70, -24, 0), (.06, 1, .2), 0.0, body=(8, -6, 0), head=(12, 0, 0), duas=1.0, **PASSO, alto=-.6)

# suprema: crava no chão, segura enquanto a luz sobe, e ergue o cristal
S_LEVANTA = Q((-92, -16, 4), (.05, 1, .1), 6.0, body=(-6, 0, 0), head=(-10, 0, 0), duas=1.0, **PERNAS, alto=.6)
S_CRAVA = Q((-55, -24, 2), (.06, 1, .2), 0.0, body=(8, 0, 0), head=(14, 0, 0), duas=1.0, **PERNAS, alto=-.6)
S_APERTA = Q((-54, -24, 2), (.06, 1, .2), 0.0, body=(8, 0, 0), head=(-4, 0, 0), duas=1.0, **PERNAS, alto=-.7)
S_ERGUE = Q((-164, -12, 2), (.04, 1, .06), body=(-8, 0, 0), head=(-30, 0, 0), duas=1.0, **PERNAS, alto=1.0)

CONJ = {
    "barreira": (.25, [(0, None), (.1, B_ARMA, "solta"), (.18, B_BATE, "bate"), (.25, B_BATE)]),
    "rapida": (.4, [(0, None), (.25, R_RECUA, "solta"), (.4, R_ESTOCA, "bate")]),
    "media": (1.0, [(0, None), (.2, M_GIRA), (.72, M_ALTO), (.82, M_ALTO), (1.0, M_APONTA, "bate")]),
    "forte": (1.8, [(0, None), (.34, F_PEGA), (1.06, F_ERGUE, "solta"), (1.55, F_TOPO), (1.8, F_DESCE, "bate")]),
    "suprema": (3.0, [(0, None), (.22, S_LEVANTA, "solta"), (.48, S_CRAVA, "bate"), (2.1, S_APERTA), (2.34, S_CRAVA), (2.85, S_ERGUE, "solta"), (3.0, S_ERGUE)]),
}

# soltar: o acento, o peso da chegada e a volta
SOLTA = {
    "barreira": (.55, [(0, B_BATE), (.07, Q((-54, 10, 12), PE_NO_CHAO, 2.4, body=(0, -8, 0), head=(0, 0, 0), **PERNAS), "solta"),
                       (.13, B_BATE, "bate"), (.34, B_BATE), (.55, None)]),
    "rapida": (.55, [(0, R_ESTOCA), (.07, Q((-98, 16, 4), (-.02, .04, -1), body=(8, -26, 0), head=(0, 18, 0), desliza=8.0, **PASSO), "solta"),
                     (.24, R_ESTOCA), (.55, None)]),
    "media": (.55, [(0, M_APONTA), (.08, Q((-108, 16, 2), (-.02, .2, -.98), body=(8, -22, 0), head=(0, 15, 0), desliza=7.5, **PASSO), "solta"),
                    (.3, M_APONTA), (.55, None)]),
    "forte": (.55, [(0, F_DESCE), (.08, Q((-64, -24, 0), (.06, 1, .17), 0.0, body=(8, -8, 0), head=(16, 0, 0), duas=1.0, **PASSO, alto=-.9), "solta"),
                    (.34, F_DESCE), (.55, None)]),
    "suprema": (.8, [(0, S_ERGUE), (.1, Q((-176, -12, 2), (.04, 1, .2), body=(-8, 0, 0), head=(-34, 0, 0), duas=1.0, **PERNAS, alto=1.4), "solta"),
                     (.24, Q((-112, -4, 4), (.04, .72, -.7), body=(8, 0, 0), head=(4, 0, 0), duas=1.0, desliza=6.0, **PASSO, alto=-.6), "bate"),
                     (.55, Q((-116, -4, 4), (.04, .76, -.65), body=(6, 0, 0), head=(0, 0, 0), duas=1.0, desliza=6.0, **PASSO, alto=-.4)), (.8, None)]),
}

MOLE = Q((-44, 22, 30), (-.16, .95, .26), 0.0, body=(8, -5, 0), head=(22, 0, 8), pd=(8, 0, 3), pl=(-8, 0, -3))
DESFEITA = (.6, [(0, Q((-96, 14, 8), (0, .8, -.6), desliza=5.0)), (.16, MOLE, "bate"), (.34, Q((-48, 20, 22), (-.1, .96, .24), 0.0, body=(7, -4, 0), head=(20, 0, 6)), "solta"), (.6, None)])

# contínuas: braço erguido e a haste apontada para a frente, firmes e trêmulas. ALVO = inclinação do braço NO MUNDO (graus; -90 =
# na linha do ombro); o clipe desconta o tronco e o SEGURA que o jogo soma, e o braço acompanha a torção para não abrir de lado.
ALVO = {"sopro": -92, "feixe": -92, "arco": -101, "onda": -90}


def braco(nome, body):
    return (ALVO[nome] - body[0] - SEGURA, -body[1], 4)


def _continua(nome, d, body, **k):
    return Q(braco(nome, body), d, body=body, **k)


CONTINUAS = {
    "sopro": _continua("sopro", (-.02, .06, -1), (8, -10, 0), head=(0, 8, 0), desliza=6.0, **PASSO),
    "feixe": _continua("feixe", (-.02, .06, -1), (5, -16, 0), head=(0, 12, 0), desliza=6.0, **PASSO),
    "arco": _continua("arco", (-.02, .24, -.97), (-6, -14, 0), head=(-8, 10, 0), desliza=5.0, **PERNAS),
    "onda": _continua("onda", (.02, .06, -1), (8, 0, 0), head=(4, 0, 0), duas=1.0, desliza=5.0, **PASSO),
}
for _q in (CONTINUAS["sopro"], CONTINUAS["feixe"], CONTINUAS["arco"]):
    _q["la"] = np.array([-24., -10, -28])


def fp(x):
    return 0.0 if abs(x) < .005 else f"v.is_first_person ? 0.0 : ({round(float(x), 2)})"


def espelha(c):
    out = {}
    for o, v in c.items():
        nome, pos = (o[:-4], True) if o.endswith("_pos") else (o, False)
        nome = TROCA.get(nome, nome)
        if o == "root": w = [-v[0], v[1], v[2]]
        elif pos: w = [-v[0], v[1], v[2]]
        else: w = [v[0], -v[1], -v[2]]
        out[nome + ("_pos" if pos else "")] = np.array(w)
    return out


def _desenrola(ant, r):
    """o par de ângulos (dos dois que valem o mesmo giro) mais perto do quadro anterior, sem saltos de 360"""
    opcoes = [np.array(r), np.array([r[0] + 180, 180 - r[1], r[2] + 180])]
    opcoes = [o - 360 * np.round((o - ant) / 360) for o in opcoes]
    return min(opcoes, key=lambda o: np.abs(o - ant).sum())


def clipe(dur, quadros, laco, treme=0.0):
    tempos = sorted({round(dur * i / max(2, int(dur * 30 + .5)), 3) for i in range(max(2, int(dur * 30 + .5)) + 1)} | {round(q[0], 3) for q in quadros})
    cru = []
    ant = np.zeros(3)
    for i, t in enumerate(tempos):
        c = pose_em(t, quadros)
        if treme and t > 0:
            s = 1 if i % 2 else -1
            c["rightArm"] = c["rightArm"] + [s * treme, 0, s * treme * .4]
            c["leftArm"] = c["leftArm"] + [s * treme, 0, 0]
        ant = c["rightItem"] = _desenrola(ant, c["rightItem"])
        cru.append((t, c))
    # o último quadro que volta ao repouso é zero de verdade (não um múltiplo de 360)
    if quadros[-1][1] is None: cru[-1][1]["rightItem"] = np.zeros(3)
    out = {}
    for esq in (False, True):
        faixas = {}
        for t, c in cru:
            c = espelha(c) if esq else c
            for o, v in c.items():
                nome, canal = (o[:-4], "position") if o.endswith("_pos") else (o, "position" if o == "root" else "rotation")
                faixas.setdefault((nome, canal), {})[f"{t:.3f}"] = [fp(x) for x in v]
        bones = {}
        for (o, canal), f in faixas.items():
            if any(x != 0.0 for v in f.values() for x in v): bones.setdefault(o, {})[canal] = f
        out["_e" if esq else ""] = {"loop": laco, "animation_length": dur, "bones": bones}
    return out


def clipes():
    """nome -> (dur, quadros, laço, tremor)"""
    C = {}
    for f, (dur, qs) in CONJ.items():
        C[f"conjc_{f}"] = (dur, qs, "hold_on_last_frame", {"forte": 1.6, "suprema": 1.8}.get(f, 0.0))
    for f, (dur, qs) in SOLTA.items():
        C[f"soltac_{f}"] = (dur, qs, False, 0.0)
    C["conjc_desfeita"] = (*DESFEITA, False, 0.0)
    for f, q in CONTINUAS.items():
        C[f"conjc_{f}"] = (.4, [(0, q), (.2, {**q, "alto": q["alto"] - .15}), (.4, q)], True, 2.2)
    C["conjc_fim"] = (.45, [(0, CONTINUAS["sopro"]), (.45, None)], False, 0.0)
    return C


def acrescenta(anims):
    for nome, (dur, qs, laco, treme) in clipes().items():
        base = anims.get("animation.fendas." + nome.replace("conjc_", "conj_").replace("soltac_", "solta_"))
        assert base and (nome.split("_", 1)[1] in ("sopro", "feixe", "arco", "onda", "fim") or base["animation_length"] == dur), (nome, dur)
        for suf, a in clipe(dur, qs, laco, treme).items():
            anims[f"animation.fendas.{nome}{suf}"] = a
