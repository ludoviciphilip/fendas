"""Golpes do tridente -> art/blockbench/player_anims_tridente.bbmodel; técnicas do Rei Partido e da Asa do Corvo -> player_anims_unicas48.bbmodel.
O tridente gira, prende e joga para o lado, em onda (a lança é a estocada reta).
Ticks: tr_c1 5, tr_c2 5, tr_c3 6, tr_fin 9, tr_heavy 10, tr_run 6, tr_dodge 4, tr_charged 6; ss_partido 8/16/28; hx_revoada solta 8 e pega 30.
Cada chave diz braço, haste, plano das pontas e mão esquerda (H = presa na haste). Os quadros saem a cada 0,02 s: o rightItem é calculado
(não procurado) e a mão esquerda segue a haste em todos eles.
Rodar: /usr/bin/python3 art/blockbench/build_player_tridente.py"""
import json, math
import numpy as np
import build_player_hastes as has  # noqa: F401  (carrega espada -> machado -> hastes na ordem certa)
from build_player_machado import bp, FIO
import anim_lib

ae, LAMINA = bp.ae, bp.LAMINA
H = "H"                                   # mão esquerda na haste
PUNHO = np.array([-6.0, 14.0, 0.0])       # punho da arma (gen_armas.py)
MAO_E = np.array([6.0, 13.0, 0.0])
HASTE = np.r_[np.arange(-7.5, -2.9, .5), np.arange(3.0, 13.1, .5)]  # px do punho: onde a esquerda pode pegar
PASSO = .02                                # só nos primeiros 0,3 s, onde o golpe padrão é descontado
Z3 = [0, 0, 0]


def norm(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def quadro_de(u, e):
    """base ortonormal (haste, pontas, normal) no espaço do modelo"""
    u = norm(u)
    e = norm(np.asarray(e, float) - u * np.dot(e, u))
    return np.column_stack([u, e, np.cross(u, e)])


LOCAL = quadro_de(LAMINA, FIO)


def tf(nome, pose):
    """pose no padrão do jogo (sem o golpe padrão) -> (M, T)"""
    p = {k: (bp.game(v), None) for k, v in pose.items()}
    if "rightArm" in p:
        a = pose["rightArm"]
        p["rightArm"] = (bp.game([a[0] + bp.SEGURA, a[1], a[2]]), None)
    return ae.world_tf(nome, p, {})


def item_para(body, arm, u, e, ant):
    """rightItem exato para a haste apontar em `u` com as pontas em `e`; escolhe o par de ângulos mais perto do anterior"""
    A, _ = tf("rightArm", {"body": body, "rightArm": arm})
    Q = A.T @ quadro_de(bp.model(u), bp.model(e)) @ LOCAL.T
    ry = math.asin(max(-1, min(1, -Q[2, 0])))
    rx, rz = math.atan2(Q[2, 1], Q[2, 2]), math.atan2(Q[1, 0], Q[0, 0])
    x, y, z = -math.degrees(rx), math.degrees(ry), -math.degrees(rz)
    opcoes = [[v + 360 * round((a - v) / 360) for v, a in zip(s, ant)] for s in ((x, y, z), (x + 180, 180 - y, z + 180))]
    return min(opcoes, key=lambda s: sum(abs(v - a) for v, a in zip(s, ant)))


def arma(body, arm, item):
    pose = {"body": body, "rightArm": arm, "rightItem": item}
    M, T = tf("rightItem", pose)
    return M @ PUNHO + T, M @ LAMINA


def mao_esq(body, left):
    M, T = tf("leftArm", {"body": body, "leftArm": left})
    return M @ MAO_E + T


def dentro(p, lo, hi):
    """quanto cada ponto entra na caixa (px)"""
    return np.maximum(0, np.minimum(p - lo, hi - p).min(1))


def invasao(body, g, u, comp):
    s = np.arange(-comp[0], comp[1] + .1, 1.5)
    s = s[np.abs(s) > 2.0]
    P = g + np.outer(s, u)
    M, T = tf("body", {"body": body})
    local = (P - T) @ M                    # inversa do tronco
    return (dentro(local, np.array([-4.6, 12, -2.6]), np.array([4.6, 23.5, 2.6])).max()
            + dentro(local, np.array([-4.4, 23.5, -4.4]), np.array([4.4, 32.5, 4.4])).max()
            + dentro(P, np.array([-4.2, -1, -2.4]), np.array([4.2, 11, 2.4])).max()
            + max(0, 1.0 - P[:, 1].min()))


def busca(x0, lo, hi, custo, passo=16.0):
    """descida local a partir do quadro anterior: sem saltos, sem tremor"""
    x = np.clip(np.array(x0, float), lo, hi)
    c = custo(x)
    while passo > .3:
        moveu = False
        for i in range(len(x)):
            for d in (passo, -passo):
                y = x.copy(); y[i] = min(hi[i], max(lo[i], y[i] + d))
                cy = custo(y)
                if cy < c - 1e-6:
                    x, c, moveu = y, cy, True
                    break
        if not moveu:
            passo *= .5
    return x


ALO, AHI = np.array([-140., -90, -50]), np.array([55., 100, 50])
ELO, EHI = np.array([-145., -90, -45]), np.array([60., 85, 45])
ARMA = {"tr": (8.0, 27.9), "ss": (3.0, 18.0), "hx": (4.5, 13.8)}  # px atrás e à frente do punho


def resolve_braco(body, arm_t, u, e, duas, ant, comp):
    at = bp.model(arm_t)

    def custo(x):
        a = bp.vecs({"body": body, "rightArm": list(x)})[0]
        item = item_para(body, list(x), u, e, ant["rightItem"])
        g, d = arma(body, list(x), item)
        c = .12 * (x[2] / 45) ** 2 + 2 * np.sum((a - at) ** 2) + .1 * np.sum(((x - ant["rightArm"]) / 180) ** 2) + .03 * invasao(body, g, d, comp) ** 2
        if duas:
            M, T = tf("body", {"body": body})
            ombro = M @ np.array([5.0, 22, 0]) + T
            alcance = np.linalg.norm(MAO_E - np.array([5.0, 22, 0]))
            falta = np.abs(np.linalg.norm(g + np.outer(HASTE, d) - ombro, axis=1) - alcance).min()
            c += .3 * max(0, falta - .8) ** 2
        return c
    r = bp.search(np.array(ant["rightArm"], float), ALO, AHI, custo)
    return [float(v) for v in r]


def resolve_esq(body, alvo, ant, comp, g=None, u=None, passo=16.0, peso=.0006):
    if alvo is None:                       # na haste
        def custo(x):
            f = mao_esq(body, list(x))
            d = np.linalg.norm(g + np.outer(HASTE, u) - f, axis=1).min()
            M, T = tf("body", {"body": body})
            entra = dentro(((f - T) @ M)[None], np.array([-4, 12, -2]), np.array([4, 24, 2]))[0]
            return max(0, d - .5) ** 2 + .3 * entra ** 2 + peso * np.sum(((x - ant) / 10) ** 2)
    else:
        lt = bp.model(alvo)

        def custo(x):
            return np.sum((bp.vecs({"body": body, "leftArm": list(x)})[2] - lt) ** 2) + .08 * np.sum(((x - ant) / 180) ** 2)
    if passo > 16:
        return [float(v) for v in bp.search(np.array(ant, float), ELO, EHI, custo)]
    return [float(v) for v in busca(ant, ELO, EHI, custo, passo)]


def ler_duas(chaves, ts, t):
    i = max(j for j, a in enumerate(ts) if a <= t + 1e-9)
    j = min(i + 1, len(ts) - 1)
    return chaves[i]["esq"] is H and (chaves[j]["esq"] is H or t <= ts[i] + 1e-9)


def falta_alcance(body, g, d):
    M, T = tf("body", {"body": body})
    ombro = M @ np.array([5.0, 22, 0]) + T
    alcance = np.linalg.norm(MAO_E - np.array([5.0, 22, 0]))
    return np.abs(np.linalg.norm(g + np.outer(HASTE, d) - ombro, axis=1) - alcance).min()


def aproxima(body, arm, u, e, desvio, comp, item_ant):
    base = np.array(arm, float)

    def custo(x):
        g, d = arma(body, list(x), item_para(body, list(x), u, e, item_ant))
        return (np.sum(((x - base) / 45) ** 2) + np.sum(((x - base - desvio) / 14) ** 2)
                + 1.2 * max(0, falta_alcance(body, g, d) - .9) ** 2 + .25 * invasao(body, g, d, comp) ** 2)
    return [float(v) for v in busca(base + desvio, ALO, AHI, custo, 8)]


def curva(ts, vals, t, modo):
    tr = {f"{a}": {"post": [float(x) for x in v], "lerp_mode": "catmullrom" if modo else "linear"} for a, v in zip(ts, vals)}
    return anim_lib.eval_keyframe_track(tr, t)


def cabeca(body, root):
    olha = body[1] + (root if abs(root) < 60 else 0)
    return [max(-20, min(14, -.6 * body[0])), max(-50, min(50, -.75 * olha)), 0]


def monta(L, linhas, G, pf):
    """linhas: (t, tronco, quadril, braço, haste, pontas, esquerda, perna dir, perna esq, z, y) ou (t, "guard")"""
    comp, ant = ARMA[pf], G["ant"]
    chaves = []
    for r in linhas:
        if r[1] == "guard":
            r = (r[0], *G["linha"])
            chaves.append({"t": r[0], **G["chave"]})
            ant = G["ant"]
            continue
        t, body, root, arm_t, u, e, esq, rl, ll, z, y = r
        u, e = norm(u), norm(np.asarray(e, float) - norm(u) * np.dot(norm(u), e))
        arm = resolve_braco(body, arm_t, u, e, esq is H, ant, comp)
        item = item_para(body, arm, u, e, ant["rightItem"])
        g, d = arma(body, arm, item)
        left = resolve_esq(body, None if esq is H else esq, ant["leftArm"], comp, g, d, passo=40, peso=.0002)
        k = {"t": t, "body": list(body), "root": root, "rightArm": arm, "leftArm": left, "u": u, "e": e, "esq": esq,
             "rightLeg": list(rl), "leftLeg": list(ll), "z": z, "y": y}
        chaves.append(k)
        ant = {"rightArm": arm, "rightItem": item, "leftArm": left}
    ts = [k["t"] for k in chaves]
    assert abs(ts[-1] - L) < 1e-9 and ts == sorted(ts), ts
    if L == 2.0:                            # laços (respiração): poucos quadros bastam
        tempos = [round(i * .2, 2) for i in range(11)]
    else:
        tempos = sorted({round(i * PASSO, 2) for i in range(16)} | {round(i * .04, 2) for i in range(int(round(L / .04)) + 1)}
                        | {round(t, 2) for t in ts})
    ler = lambda nome, t: curva(ts, [np.resize(k[nome], 3) for k in chaves], t, True)
    item_ant, esq_ant = G["ant"]["rightItem"], None
    item_ant = item_para(chaves[0]["body"], chaves[0]["rightArm"], chaves[0]["u"], chaves[0]["e"], G["ant"]["rightItem"])
    out = []
    desvio = np.zeros(3)

    def quadro(t):
        nonlocal desvio, item_ant, esq_ant
        body, arm = ler("body", t), ler("rightArm", t)
        root, z, y = ler("root", t)[0], ler("z", t)[0], max(0, ler("y", t)[0])  # os pés já saem no chão: y só pula
        u, e = ler("u", t), ler("e", t)
        if ler_duas(chaves, ts, t):          # ajusta o braço da arma só o que a mão esquerda pede (a haste não muda de direção)
            arm = aproxima(body, arm, u, e, desvio, comp, item_ant)
            desvio = np.subtract(arm, ler("rightArm", t))
        else:
            desvio = desvio * .5
            arm = [float(v) for v in np.add(arm, desvio)]
        item = item_para(body, arm, u, e, item_ant)
        item_ant = item
        g, d = arma(body, arm, item)
        # esquerda: na haste entre duas chaves H; fora dela, segue a curva das chaves
        if ler_duas(chaves, ts, t):
            esq_ant = resolve_esq(body, None, esq_ant or chaves[0]["leftArm"], comp, g, d, passo=8 if esq_ant else 40)
            left = esq_ant
        else:
            left = ler("leftArm", t)
            esq_ant = left
        p = {"body": body, "rightArm": arm, "rightItem": item, "leftArm": left, "head": cabeca(body, root),
             "rightLeg": ler("rightLeg", t), "leftLeg": ler("leftLeg", t)}
        p["_bp"], p["_rp"] = bp.positions(p, z)
        p["_rp"][1] = round(p["_rp"][1] + y, 2)
        p["_rr"] = [0, root, 0]
        for k in ("body", "rightArm", "rightItem", "leftArm", "head", "rightLeg", "leftLeg", "_rr"):
            p[k] = [round(float(v), 2) + 0.0 for v in p[k]]
        return p

    def avanca(t):
        """se a reta entre dois quadros tira a haste do caminho (perto do travamento dos eixos), põe um quadro no meio"""
        nonlocal desvio, item_ant, esq_ant
        estado = desvio, item_ant, esq_ant
        p = quadro(t)
        if out and t - out[-1][0] > .011:
            t0, p0 = out[-1]
            meio = lambda k: [(a + b) / 2 for a, b in zip(p0[k], p[k])]
            tm = round((t0 + t) / 2, 3)
            d = arma(meio("body"), meio("rightArm"), meio("rightItem"))[1]
            if d @ norm(bp.model(norm(ler("u", tm)))) < math.cos(math.radians(7)):
                desvio, item_ant, esq_ant = estado
                avanca(tm)
                avanca(t)
                return
        out.append((t, p))

    for t in tempos:
        avanca(t)
    return out


# ---------------------------------------------------------------- guardas
P0 = [0, 0, 0]


def guarda(pf, body, arm, u, e, esq):
    semente = {"rightArm": [-20., 5, 0], "rightItem": [20., 0, 0], "leftArm": [-40., -20, 0]}
    linha = (body, 0, arm, u, e, esq, P0, P0, 0, 0)
    arm_s = resolve_braco(body, arm, u, e, esq is H, semente, ARMA[pf])
    item = item_para(body, arm_s, u, e, semente["rightItem"])
    g, d = arma(body, arm_s, item)
    left = resolve_esq(body, None if esq is H else esq, semente["leftArm"], ARMA[pf], g, d, passo=40, peso=.0002)
    u = norm(u)
    e = norm(np.asarray(e, float) - u * np.dot(u, e))
    ant = {"rightArm": arm_s, "rightItem": item, "leftArm": left}
    chave = {"body": list(body), "root": 0, "rightArm": arm_s, "leftArm": left, "u": u, "e": e, "esq": esq, "rightLeg": P0, "leftLeg": P0, "z": 0, "y": 0}
    return {"linha": linha, "ant": ant, "chave": chave}


GUARDA_TR = ([6, 30, 0], (.34, -.86, .32), (-.24, .18, .95), (.8, .55, .1), H)
DESCANSO_TR = ([0, 0, 0], (.34, -.93, .14), (.1, .99, .1), (1, -.1, 0), (-.12, -.99, .02))
GUARDA_1M = ([3, 14, 0], (.28, -.8, .52), (-.08, .62, .78), (0, -.78, .62), (-.48, -.2, .86))  # arma no quadril, ponta à frente e acima; esquerda no peito


def postura(g, G):
    """laço de 2 s: o peito enche e a arma sobe um nada"""
    body, _, arm, u, e, esq = g[:6]
    enche = ([body[0] - 1.6, body[1], body[2]], 0, (arm[0], arm[1] + .02, arm[2] + .01), (u[0], u[1] + .025, u[2]), e,
             esq if esq is H else (esq[0] - .02, esq[1] + .02, esq[2]), P0, P0, 0, 0)
    return (2.0, "loop", monta(2.0, [(0.0, "guard"), (1.0, *enche), (2.0, "guard")], G, "tr"))


# ---------------------------------------------------------------- tridente
def L_(x, z=0):
    return [x, 0, z]


def golpes():
    G = guarda("tr", *GUARDA_TR)
    R = lambda L, linhas: (L, "once", monta(L, linhas, G, "tr"))
    c = {"hold_tr_guard": postura(G["linha"], G),
         "hold_tr_descanso": None}
    D = guarda("tr", *DESCANSO_TR)
    c["hold_tr_descanso"] = postura(D["linha"], D)
    # t, tronco, quadril, braço, haste, pontas, esquerda, perna dir, perna esq, z (- = frente), y
    # 1: as pontas entram rente ao joelho e sobem em onda, torcendo
    c["tr_c1"] = R(.80, [
        (0.00, "guard"),
        (0.11, [16, 40, 0], 18, (.5, -.82, -.1), (-.12, -.3, .95), (1, 0, .1), H, L_(24, 7), L_(-22, -6), 1.2, 0),
        (0.19, [24, 10, 0], 4, (.2, -.85, .5), (-.1, -.32, .94), (1, .1, .1), H, L_(34, 8), L_(-34, -7), -2.0, 0),
        (0.25, [16, -12, 0], -8, (.08, -.4, .92), (0, -.04, 1), (.8, .6, 0), H, L_(42, 8), L_(-44, -7), -4.2, 0),
        (0.31, [4, -18, 0], -10, (.05, .0, 1), (-.04, .42, .9), (.1, .9, -.4), H, L_(42, 8), L_(-44, -7), -4.4, 0),
        (0.38, [-6, -16, 0], -9, (.1, .15, .98), (-.1, .66, .74), (-.5, .65, -.6), H, L_(38, 8), L_(-40, -7), -4.0, .2),
        (0.54, [2, 4, 0], 0, (.25, -.4, .86), (-.25, .62, .74), (.2, .7, -.6), H, L_(22, 6), L_(-24, -5), -2.2, 0),
        (0.80, "guard"),
    ])
    # 2: varre de dentro para fora com as pontas deitadas, o quadril puxando
    c["tr_c2"] = R(.80, [
        (0.00, "guard"),
        (0.13, [10, -34, 0], -18, (-.1, -.62, .78), (-.9, .05, .42), (.42, 0, .9), H, L_(-14, 9), L_(16, -9), -.8, 0),
        (0.20, [12, -20, 0], -11, (.1, -.55, .83), (-.6, .02, .8), (.8, 0, .6), H, L_(-6, 10), L_(8, -10), -1.8, 0),
        (0.26, [12, 6, 0], 3, (.3, -.45, .84), (.06, .02, 1), (1, 0, -.06), H, L_(18, 11), L_(-20, -11), -3.2, 0),
        (0.32, [8, 28, 0], 15, (.55, -.35, .75), (.72, .12, .68), (.68, 0, -.72), H, L_(26, 11), L_(-28, -11), -3.6, 0),
        (0.39, [4, 38, 0], 20, (.68, -.3, .66), (.95, .22, .2), (.2, -.2, -.96), H, L_(28, 11), L_(-30, -11), -3.6, 0),
        (0.54, [4, 36, 0], 17, (.58, -.45, .66), (.66, .42, .62), (.6, .2, -.77), H, L_(20, 9), L_(-22, -9), -2.4, 0),
        (0.80, "guard"),
    ])
    # 3: o moinho ao lado do corpo e a estocada de cima, por sobre o ombro
    c["tr_c3"] = R(.90, [
        (0.00, "guard"),
        (0.07, [4, 36, 0], 14, (.62, -.45, .62), (.55, .38, .74), (.6, -.75, -.1), H, L_(8, 6), L_(-10, -6), .2, 0),
        (0.12, [-4, 46, 0], 20, (.72, .1, .2), (.55, .8, -.2), (-.3, -.1, -.95), H, L_(14, 7), L_(-16, -6), 1.2, .2),
        (0.17, [-10, 42, 0], 18, (.6, .65, .1), (.02, .85, -.5), (-1, 0, 0), H, L_(18, 7), L_(-22, -6), 1.4, .8),
        (0.23, [-6, 40, 0], 16, (.35, .85, .35), (-.45, .05, .89), (-.6, .6, -.5), H, L_(22, 7), L_(-28, -6), .2, 1.0),
        (0.30, [22, 4, 0], 0, (.15, .38, .91), (-.22, -.46, .86), (-.95, .2, -.2), H, L_(46, 9), L_(-48, -8), -4.4, 0),
        (0.38, [28, 0, 0], -3, (.12, .15, .98), (-.18, -.52, .83), (-.9, .4, .05), H, L_(46, 9), L_(-48, -8), -4.6, 0),
        (0.56, [14, 14, 0], 6, (.3, -.45, .85), (-.3, -.12, .95), (.2, 1, .2), H, L_(26, 7), L_(-28, -6), -2.4, 0),
        (0.90, "guard"),
    ])
    # final: ergue, prende por cima, torce as pontas e arremessa para a direita
    c["tr_fin"] = R(1.24, [
        (0.00, "guard"),
        (0.15, [-8, 20, 0], 8, (.3, .0, .95), (-.3, .66, .69), (1, .3, .1), H, L_(16, 6), L_(-16, -6), .6, .3),
        (0.27, [24, -18, 0], -11, (-.05, -.45, .9), (-.34, -.2, .92), (.94, 0, .35), H, L_(40, 9), L_(-42, -9), -3.4, 0),
        (0.35, [26, -22, 0], -13, (-.08, -.5, .86), (-.36, -.24, .9), (.2, .97, .3), H, L_(42, 10), L_(-44, -10), -3.6, 0),
        (0.40, [18, -14, 0], -8, (.1, -.35, .93), (-.3, -.02, .95), (-.6, .8, -.1), H, L_(38, 11), L_(-40, -11), -3.6, 0),
        (0.45, [6, 8, 0], 5, (.45, -.05, .89), (.16, .3, .94), (-.9, .4, .05), H, L_(30, 12), L_(-32, -12), -3.2, .2),
        (0.54, [-8, 36, 0], 24, (.72, .25, .5), (.9, .42, .15), (-.4, .9, -.1), H, L_(10, 14), L_(-14, -13), -2.2, .6),
        (0.62, [-10, 44, 0], 29, (.75, .3, .25), (.93, .36, -.1), (-.35, .9, -.1), H, L_(4, 14), L_(-10, -13), -1.6, .4),
        (0.86, [2, 38, 0], 20, (.5, -.25, .83), (.65, .42, .63), (.2, .7, -.7), H, L_(8, 10), L_(-10, -9), -1.0, 0),
        (1.24, "guard"),
    ])
    # pesado: a haste roda inteira acima da cabeça e desaba de ponta
    c["tr_heavy"] = R(1.30, [
        (0.00, "guard"),
        (0.11, [-4, 22, 0], 8, (.35, .35, .87), (-.5, .45, .74), (.8, 0, .55), H, L_(12, 8), L_(-12, -8), .4, -.4),
        (0.17, [-6, 10, 0], 4, (.2, .85, .5), (.1, .42, .9), (1, 0, -.1), H, L_(14, 9), L_(-14, -9), .4, 0),
        (0.22, [-6, -6, 0], -4, (.1, .92, .35), (.93, .36, .05), (.05, 0, -1), H, L_(14, 10), L_(-14, -10), .4, .4),
        (0.27, [-10, 4, 0], 2, (.15, .97, .15), (.2, .6, -.78), (-1, 0, -.2), H, L_(12, 10), L_(-16, -10), .8, .8),
        (0.32, [-8, 24, 0], 12, (.2, .93, .3), (-.83, .56, -.05), (-.1, 0, 1), H, L_(12, 10), L_(-18, -10), 1.0, 1.0),
        (0.37, [-10, 22, 0], 10, (.2, .9, .4), (-.15, .6, .78), (1, 0, .15), H, L_(14, 10), L_(-20, -10), 1.0, 1.4),
        (0.43, [-20, 10, 0], 5, (.15, .95, .25), (.0, .92, .38), (1, 0, 0), H, L_(20, 9), L_(-30, -8), .4, 1.8),
        (0.50, [30, -8, 0], -6, (.05, .0, 1), (-.06, -.4, .91), (1, 0, 0), H, L_(48, 10), L_(-50, -9), -4.8, 0),
        (0.58, [42, -10, 0], -7, (.05, -.5, .86), (-.08, -.39, .92), (1, 0, 0), H, L_(50, 11), L_(-52, -10), -5.2, 0),
        (0.82, [40, -9, 0], -6, (.05, -.5, .86), (-.08, -.37, .93), (.9, .4, 0), H, L_(48, 11), L_(-50, -10), -5.0, 0),
        (1.02, [16, 14, 0], 6, (.3, -.6, .75), (-.25, .0, .97), (.8, .55, 0), H, L_(20, 7), L_(-22, -6), -2.0, 0),
        (1.30, "guard"),
    ])
    # correndo: a onda — as pontas mergulham, passam e levantam o inimigo
    c["tr_run"] = R(.96, [
        (0.00, [18, 26, 0], 10, (.45, -.85, .15), (-.15, .05, .99), (.9, .4, 0), H, L_(38, 4), L_(-36, -4), 0, 0),
        (0.15, [14, 42, 0], 20, (.6, -.7, -.3), (-.05, .3, .95), (1, 0, 0), H, L_(-32, 5), L_(32, -5), -.8, -.3),
        (0.23, [30, 16, 0], 7, (.3, -.88, .3), (-.08, -.3, .95), (.9, -.4, 0), H, L_(20, 7), L_(-22, -7), -3.4, -.3),
        (0.30, [28, -16, 0], -9, (.08, -.55, .83), (-.02, -.1, .99), (.9, .4, 0), H, L_(52, 9), L_(-56, -8), -5.8, 0),
        (0.39, [8, -22, 0], -12, (.05, .05, 1), (-.12, .48, .87), (.2, .9, -.45), H, L_(52, 9), L_(-56, -8), -6.2, .2),
        (0.48, [-6, -16, 0], -9, (.15, .3, .94), (-.15, .75, .65), (-.5, .6, -.7), H, L_(44, 8), L_(-48, -7), -5.8, .6),
        (0.66, [10, 6, 0], 2, (.3, -.45, .84), (.2, .45, .87), (.6, .6, -.45), H, L_(24, 6), L_(-26, -5), -3.0, 0),
        (0.96, "guard"),
    ])
    # contra-ataque: agachado, engancha de dentro e levanta para fora
    c["tr_dodge"] = R(.74, [
        (0.00, [24, -20, 0], -10, (.1, -.75, .65), (-.75, -.1, .65), (.65, 0, .75), H, L_(40, 12), L_(-42, -12), -.6, -.8),
        (0.09, [24, -28, 0], -14, (.0, -.7, .72), (-.8, -.14, .58), (.5, .5, .7), H, L_(42, 13), L_(-44, -13), -1.0, -.9),
        (0.20, [18, 0, 0], 0, (.25, -.6, .76), (-.04, -.06, 1), (.7, .7, 0), H, L_(44, 13), L_(-46, -12), -3.4, -.6),
        (0.27, [2, 24, 0], 13, (.55, -.2, .8), (.62, .42, .66), (-.3, .9, -.3), H, L_(34, 12), L_(-38, -11), -3.6, 0),
        (0.35, [-4, 34, 0], 18, (.65, .0, .75), (.82, .52, .25), (-.55, .8, -.1), H, L_(28, 11), L_(-32, -10), -3.4, .3),
        (0.50, [6, 32, 0], 14, (.5, -.55, .66), (.35, .5, .8), (.6, .6, -.5), H, L_(18, 8), L_(-20, -7), -2.0, 0),
        (0.74, "guard"),
    ])
    # carga: tridente ao lado da orelha, pontas para a frente, como quem vai arremessar
    carga = ([-6, 50, 0], 20, (.82, .45, .1), (-.18, .12, .98), (.9, .4, .1), H, L_(24, 9), L_(-28, -8), 1.4, 0)
    respira = ([-8, 52, 0], 20, (.82, .48, .08), (-.18, .15, .97), (.9, .4, .1), H, L_(24, 9), L_(-28, -8), 1.5, 0)
    c["tr_charge"] = (2.0, "loop", monta(2.0, [(0.0, *carga), (1.0, *respira), (2.0, *carga)], G, "tr"))
    # carregado: o corpo inteiro vai atrás das pontas, torcendo no fim
    c["tr_charged"] = R(1.20, [
        (0.00, *carga),
        (0.13, [-10, 58, 0], 28, (.8, .45, -.15), (-.2, .14, .97), (.9, .4, 0), H, L_(32, 10), L_(-30, -9), 2.6, -.6),
        (0.22, [14, 24, 0], 8, (.45, .2, .87), (-.16, .0, .99), (.6, .8, 0), H, L_(20, 10), L_(-30, -9), -1.6, 0),
        (0.30, [34, -26, 0], -18, (-.02, -.12, .99), (-.06, -.12, .99), (-.1, 1, 0), H, L_(58, 10), L_(-60, -9), -7.0, 0),
        (0.40, [35, -30, 0], -20, (-.04, -.18, .98), (-.04, -.16, .98), (-.8, .6, 0), H, L_(58, 10), L_(-60, -9), -7.2, 0),
        (0.58, [33, -28, 0], -19, (-.02, -.22, .97), (-.04, -.14, .99), (-.9, .35, 0), H, L_(56, 10), L_(-58, -9), -7.0, 0),
        (0.84, [16, 0, 0], -3, (.2, -.55, .81), (-.25, .2, .95), (-.1, 1, 0), H, L_(30, 8), L_(-32, -7), -3.4, 0),
        (1.20, "guard"),
    ])
    return c


# ---------------------------------------------------------------- técnicas (botão direito: sem golpe padrão por cima)
def tecnicas():
    c = {}
    peito = (-.48, -.2, .86)
    G = guarda("ss", *GUARDA_1M)
    # Rei Partido: dois cortes com a lâmina quebrada; no terceiro a lâmina fantasma completa o golpe
    c["ss_partido"] = (1.90, "once", monta(1.90, [
        (0.00, "guard"),
        (0.22, [-8, 40, 0], 18, (.68, .5, .1), (.4, .72, -.57), (.2, .6, .76), (-.3, -.1, .95), L_(18, 6), L_(-16, -5), 1.6, .2),
        (0.33, [2, 24, 0], 10, (.6, .35, .72), (.45, .65, .6), (-.4, -.55, .73), (-.45, -.2, .87), L_(24, 7), L_(-28, -6), -.6, .2),
        (0.40, [18, -16, 0], -9, (.0, -.2, .98), (-.15, -.08, .98), (-.7, -.7, -.15), (-.2, -.5, .84), L_(36, 8), L_(-40, -7), -3.0, 0),
        (0.47, [22, -36, 0], -17, (-.3, -.6, .74), (-.8, -.4, .45), (-.4, -.4, -.82), (.3, -.6, .74), L_(38, 9), L_(-42, -8), -3.4, 0),
        # 2: volta de revés, sem parar o quadril
        (0.62, [14, -46, 0], -22, (-.35, -.5, .79), (-.8, -.45, -.4), (.0, -.66, .75), (.1, -.5, .86), L_(24, 7), L_(-28, -6), -2.4, 0),
        (0.73, [8, -18, 0], -9, (-.05, -.25, .97), (-.6, -.15, .79), (.75, .35, .55), (-.15, -.35, .92), L_(-18, 7), L_(20, -7), -3.2, 0),
        (0.80, [4, 14, 0], 6, (.35, .0, .94), (.1, .16, .98), (.95, .25, -.14), (-.4, -.3, .87), L_(-32, 8), L_(32, -8), -4.0, .2),
        (0.88, [-4, 40, 0], 18, (.75, .3, .6), (.85, .48, .2), (.3, -.1, -.95), (-.55, -.2, .8), L_(-36, 8), L_(34, -9), -4.2, .4),
        # 3: ergue com o corpo todo e sustenta enquanto a fantasma completa a lâmina
        (1.08, [-16, 18, 0], 8, (.3, .93, .15), (.06, .95, -.3), (0, .3, .95), (-.3, .1, .95), L_(14, 7), L_(-18, -7), -.6, .6),
        (1.27, [-24, 12, 0], 6, (.25, .95, -.15), (.04, .7, -.71), (0, .71, .7), (-.3, .45, .84), L_(20, 8), L_(-28, -8), .6, 1.4),
        (1.34, [-4, 4, 0], 2, (.15, .8, .58), (0, .9, .43), (0, .43, -.9), (-.45, .0, .9), L_(30, 9), L_(-36, -9), -1.8, 1.2),
        (1.40, [34, -10, 0], -7, (.02, -.05, 1), (-.02, -.28, .96), (0, -1, .28), (.2, -.75, .63), L_(50, 11), L_(-54, -10), -5.0, 0),
        (1.47, [44, -12, 0], -8, (.02, -.55, .83), (-.04, -.42, .9), (0, -.9, -.42), (.35, -.85, .4), L_(52, 12), L_(-56, -11), -5.4, 0),
        (1.62, [42, -11, 0], -8, (.02, -.56, .83), (-.04, -.42, .9), (0, -.9, -.42), (.35, -.85, .4), L_(50, 12), L_(-54, -11), -5.2, 0),
        (1.90, "guard"),
    ], G, "ss"))
    # Asa do Corvo: arremesso com o corpo inteiro (solta no 8), mão que comanda o voo, recebida no alto (pega no 30)
    G = guarda("hx", *GUARDA_1M)
    c["hx_revoada"] = (1.80, "once", monta(1.80, [
        (0.00, "guard"),
        (0.14, [-6, 44, 0], 20, (.75, -.1, -.3), (.3, .5, -.8), (.2, .8, .55), (-.3, -.1, .95), L_(20, 7), L_(-16, -6), 1.8, 0),
        (0.26, [-16, 56, 0], 28, (.62, .72, -.3), (.2, .35, -.92), (.1, .93, .35), (-.2, .1, .97), L_(28, 8), L_(-30, -7), 2.6, -.4),
        (0.34, [2, 20, 0], 8, (.5, .8, .35), (.15, .98, -.1), (0, .1, 1), (-.3, -.1, .95), L_(30, 9), L_(-36, -8), -1.0, .4),
        (0.40, [22, -22, 0], -13, (.12, .2, .97), (-.02, .55, .83), (0, -.83, .55), (.25, -.6, .76), L_(44, 10), L_(-48, -9), -4.4, 0),
        (0.52, [32, -42, 0], -22, (-.35, -.5, .79), (-.4, -.2, .9), (.2, -.95, -.2), (.45, -.55, .7), L_(48, 11), L_(-50, -10), -4.8, 0),
        (0.72, [10, -20, 0], -11, (.0, .02, 1), (-.05, .5, .86), (0, -.86, .5), (-.1, -.7, .7), L_(32, 10), L_(-36, -10), -3.4, 0),
        (0.94, [4, 14, 0], 8, (.55, .12, .83), (.3, .65, .7), (.2, -.75, .65), (-.45, -.45, .77), L_(22, 10), L_(-26, -10), -2.4, 0),
        (1.16, [2, -16, 0], -7, (-.1, .25, .96), (-.2, .7, .68), (0, -.7, .7), (-.2, -.55, .8), L_(22, 10), L_(-26, -10), -2.2, 0),
        (1.36, [-12, 6, 0], 2, (.25, .92, .3), (.0, .95, .3), (0, -.3, .95), (-.55, -.2, .8), L_(10, 8), L_(-12, -8), -.8, .5),
        (1.50, [-18, 10, 0], 4, (.25, .96, -.1), (.0, .8, -.6), (0, .6, .8), (-.7, -.15, .7), L_(8, 9), L_(-10, -9), -.2, .9),
        (1.58, [14, 16, 0], 6, (.4, .45, .8), (.05, .95, -.3), (0, .3, .95), (-.5, -.35, .79), L_(26, 12), L_(-28, -12), -.8, -1.0),
        (1.80, "guard"),
    ], G, "hx"))
    return c


def fecha_voltas(arq):
    """o punho vai em linha reta de quadro em quadro (curva suave nos ângulos estoura perto do travamento dos eixos);
    se deu a volta, o último quadro salta para o valor equivalente sem desenrolar"""
    d = json.load(open(arq))
    for a in d["animations"]:
        for an in a["animators"].values():
            q = [k for k in an["keyframes"] if k["channel"] == "rotation"]
            if an["name"] != "rightItem" or not q:
                continue
            for k in q:
                k["interpolation"] = "linear"
            v = [float(q[-1]["data_points"][0][x]) for x in "xyz"]
            w = [round(x - 360 * round(x / 360), 2) + 0.0 for x in v]
            if w != v and a["loop"] != "loop":
                q[-1]["data_points"] = [q[-1]["data_points"][0], {x: str(n) for x, n in zip("xyz", w)}]
    open(arq, "w").write(json.dumps(d, indent=2, ensure_ascii=False) + "\n")


def grava(nome, clipes, golpe_padrao):
    base = json.load(open(bp.W + "/art/blockbench/player_anims_machado.bbmodel"))
    bp.BB = f"{bp.W}/art/blockbench/player_anims_{nome}.bbmodel"
    open(bp.BB, "w").write(json.dumps({**base, "name": f"player_anims_{nome}", "animations": []}))
    if not golpe_padrao:
        bp.denso = lambda quadros, osso, L: quadros
    bp.NAMES = tuple(clipes)
    bp.write(clipes)
    fecha_voltas(bp.BB)
    print(nome, ", ".join(f"{k} {v[0]}" for k, v in clipes.items()))


def main():
    import sys
    quais = sys.argv[1:] or ["tridente", "unicas48"]
    if "tridente" in quais:
        grava("tridente", golpes(), True)
    if "unicas48" in quais:
        grava("unicas48", tecnicas(), False)


if __name__ == "__main__":
    main()
