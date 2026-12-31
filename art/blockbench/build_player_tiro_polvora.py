"""Clipes do corpo das técnicas de tiro, equipe polvora -> art/blockbench/player_anims_tiro_polvora.bbmodel.
Rodar: /usr/bin/python3 art/blockbench/build_player_tiro_polvora.py  (e commitar o .bbmodel).
Para mudar a DURAÇÃO: troque o número em DURA, rode este arquivo e ajuste o `dura` (ticks = segundos x 20) no
classes/tiro_polvora.ts. O gerador do pacote lê DURA daqui e recusa o .bbmodel com outra duração.
Os tempos dos golpes (ticks / 20) são os de POLVORA em classes/tiro_polvora.ts."""
import json
import math

import build_player_tiro_comum as tiro

DURA = {"tt_mosquete": 1.7, "tt_bacamarte": 1.4, "tt_pistola": 0.6, "tt_revolver_engrenagens": 2.8}  # segundos
D = (0, -1, .1)          # barriga da coronha para baixo


#: quando o braço segue a direção do tiro (fendas:jorro_x/y, ditada por classes/tiro_polvora.ts): [início, fim] em segundos
SEGUE = {"tt_mosquete": (.56, 1.40), "tt_bacamarte": None, "tt_pistola": (.12, .36), "tt_revolver_engrenagens": (1.22, 2.40)}


#: (início, fim, elevação do cano em graus) em segundos: no disparo o cano fica na linha do tiro e o coice sobe só depois
CANO = {"tt_mosquete": [(1.16, 1.34, 0), (1.40, 1.46, 19)],
        "tt_bacamarte": [(.35, .50, -76), (.525, .60, -54)],
        "tt_pistola": [(.16, .34, 0), (.38, .42, 21)],
        "tt_revolver_engrenagens": [q for i in range(6) for q in ((round(1.30 + i * .2, 2), round(1.41 + i * .2, 2), 0),
                                                                   (round(1.46 + i * .2, 2), round(1.46 + i * .2, 2), 15))]}


def aponta_cano(anims):
    """resolve o `rightItem` para o cano (arma girada 64 graus na mão) apontar onde o tiro vai, com a conta do modelo que o
    jogo usa: raiz, tronco, braço (mais os -18 de quem segura um item) e a mão"""
    import numpy as np
    import anim_lib
    import fp_cena as F
    from build_player_machado import bp
    hum = {b["name"]: b for b in json.load(open(bp.W + "/ref/vanilla_rp/models/entity/humanoid.custom.geo.json"))["minecraft:geometry"][0]["bones"]}

    def valor(c, t):
        if c is None:
            return np.zeros(3)
        if isinstance(c, dict):
            return np.array([float(x) for x in anim_lib.eval_keyframe_track(c, t)])
        return np.array([float(x) for x in c])

    def cano(ossos, t, item):
        M = np.eye(4)
        for nome in ("root", "waist", "body", "rightArm", "rightItem"):
            if nome not in hum:
                continue
            ch = ossos.get(nome, {})
            r = item if nome == "rightItem" else valor(ch.get("rotation"), t) + (np.array((-18.0, 0, 0)) if nome == "rightArm" else 0)
            M = M @ F.monta(valor(ch.get("position"), t), r + np.array(hum[nome].get("rotation", (0, 0, 0))), (1, 1, 1), hum[nome].get("pivot", (0, 0, 0)))
        u = M[:3, :3] @ F.R((64, 0, 0)) @ np.array((0, 1.0, 0))
        return u / np.linalg.norm(u)

    for nome, janelas in CANO.items():
        ossos = anims[f"animation.fendas.{nome}"]["bones"]
        q = ossos["rightItem"]["rotation"]
        L = DURA[nome]
        ts = sorted({round(i * .025, 3) for i in range(int(round(L / .025)) + 1)} | {t for j in janelas for t in j[:2]})
        base = {t: valor(q, t) for t in ts}
        novo = dict(base)
        for ini, fim, elev in janelas:
            e = math.radians(elev)
            alvo = np.array((0.0, math.sin(e), -math.cos(e)))  # frente do modelo = -z
            meio = (ini + fim) / 2
            x, passo = np.array(valor(q, meio)), 32.0
            erro = lambda v: float(np.sum((cano(ossos, meio, v) - alvo) ** 2)) + 1e-7 * float(np.sum((v - valor(q, meio)) ** 2))
            while passo > .3:
                v = min((x + np.array((i, j, k)) * passo for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)), key=erro)
                if np.allclose(v, x):
                    passo /= 2
                x = v
            graus = math.degrees(math.acos(max(-1, min(1, float(cano(ossos, meio, x) @ alvo)))))
            print(f"{nome} {ini}-{fim}: cano a {graus:.1f} graus da linha (elevação {elev})")
            for t in ts:
                if ini - 1e-6 <= t <= fim + 1e-6:
                    # em cada quadro da janela o corpo se mexe um pouco: resolve de novo a partir do mesmo ponto
                    y, p = x.copy(), 4.0
                    er = lambda v: float(np.sum((cano(ossos, t, v) - alvo) ** 2))
                    while p > .3:
                        v = min((y + np.array((i, j, k)) * p for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)), key=er)
                        if np.allclose(v, y):
                            p /= 2
                        y = v
                    novo[t] = y
        ossos["rightItem"]["rotation"] = {str(float(t)): [round(float(c), 2) for c in novo[t]] for t in ts}


def primeira_pessoa(anims):
    """corpo parado em 1ª pessoa; em 3ª, o braço do cano vira (até 40 graus) e inclina para o alvo na hora do disparo"""
    import anim_lib
    nomes = [n for n, j in SEGUE.items() if j]
    antes = {n: json.loads(json.dumps(anims[f"animation.fendas.{n}"]["bones"]["rightArm"]["rotation"])) for n in nomes}
    aponta_cano(anims)
    tiro.primeira_pessoa(anims, DURA)
    x = "math.clamp(query.property('fendas:jorro_x'), -30.0, 30.0)"
    y = "math.clamp(math.mod(query.property('fendas:jorro_y') - query.body_y_rotation + 900.0, 360.0) - 180.0, -40.0, 40.0)"
    for n in nomes:
        ini, fim = SEGUE[n]
        L, q = DURA[n], antes[n]
        lista = {}
        for i in range(int(round(L / .025)) + 1):
            t = round(min(L, i * .025), 3)
            if isinstance(q, dict):
                v = [float(c) for c in anim_lib.eval_keyframe_track(q, t)]
            else:
                v = [float(c) for c in q]
            w = round(max(0.0, min(1.0, (t - ini + .08) / .08, (fim + .08 - t) / .08)), 3)
            terceira = [f"({v[0]:.2f} + {w} * {x})" if w else f"{v[0]:.2f}", f"({v[1]:.2f} + {w} * {y})" if w else f"{v[1]:.2f}", f"{v[2]:.2f}"]
            lista[str(float(t))] = [f"v.is_first_person ? 0.0 : {c}" for c in terceira]
        anims[f"animation.fendas.{n}"]["bones"]["rightArm"]["rotation"] = lista


# cada linha: t, tronco [inclina, gira, tomba], quadril, braço, (cano, barriga), braço esq, perna dir, perna esq, z (- = frente), y
def mosquete():
    """Baioneta Calada: recolhe no quadril, avança baixo, estoca com o corpo inteiro (0,7 s) e atira colado (1,2 s)"""
    return [
        (0.00, "guard"),
        # antecipação: a arma vai para o quadril direito, o tronco torce e o peso cai na perna de trás
        (0.14, [6, 48, 0], 20, (.55, -.5, -.3), ((-.1, .05, 1), D), (.1, -.3, .95), [24, 0, 8], [-14, 0, -6], 1.4, -1.0),
        (0.28, [10, 52, 0], 22, (.5, -.55, -.45), ((-.08, .03, 1), D), (.05, -.35, .94), [30, 0, 9], [-22, 0, -7], 1.8, -1.8),
        # investida: corpo deitado para a frente, passada larga
        (0.42, [24, 34, 0], 14, (.35, -.66, -.2), ((-.06, -.02, 1), D), (.22, -.38, .9), [42, 0, 7], [-56, 0, -7], -1.6, -1.6),
        (0.56, [26, 30, 0], 12, (.3, -.66, -.1), ((-.05, -.02, 1), D), (.24, -.36, .9), [-30, 0, 6], [28, 0, -6], -2.6, -1.0),
        # estocada: os dois braços se esticam, o quadril vira e o pé da frente finca
        (0.70, [18, -14, 0], -10, (-.08, .2, .98), ((-.02, .06, 1), D), (.14, .08, .98), [46, 0, 9], [-52, 0, -8], -4.2, -1.1),
        (0.82, [17, -16, 0], -11, (-.1, .17, .98), ((-.02, .04, 1), D), (.12, .06, .98), [46, 0, 9], [-52, 0, -8], -4.3, -1.1),
        # puxa a lâmina e leva a coronha ao ombro
        (1.02, [10, 26, 0], 10, (-.02, -.16, .98), ((-.02, .02, 1), D), (.34, -.1, .93), [34, 0, 8], [-38, 0, -7], -2.6, -1.4),
        # o tiro: cano na horizontal, firme
        (1.16, [8, 34, 0], 13, (-.1, -.06, .99), ((0, 0, 1), D), (.34, -.02, .94), [32, 0, 8], [-36, 0, -7], -2.4, -1.2),
        (1.34, [8, 34, 0], 13, (-.1, -.06, .99), ((0, 0, 1), D), (.34, -.02, .94), [32, 0, 8], [-36, 0, -7], -2.4, -1.2),
        # o coice só agora: o cano sobe uns 20 graus
        (1.46, [-8, 44, 0], 17, (-.02, .1, .99), ((0, .36, .93), D), (.3, .14, .94), [26, 0, 8], [-40, 0, -7], -.8, -1.0),
        (1.56, [2, 38, 0], 12, (-.1, -.12, .98), ((-.02, .06, 1), D), (.36, -.14, .92), [24, 0, 6], [-28, 0, -6], -.2, -.8),
        (1.70, "guard"),
    ]


def bacamarte():
    """Chão de Pólvora: ergue, finca o cano no chão (0,35 s), sobe encolhido, abre no alto e desce de pernas prontas"""
    pc = (0, -.1, -1)          # cano para baixo: a barriga olha para trás
    return [
        (0.00, "guard"),
        # antecipação: levanta a arma acima do ombro
        (0.14, [-14, 20, 0], 8, (.25, .55, .8), ((0, .9, .45), (0, -.45, .9)), (.2, .5, .85), [14, 0, 6], [-16, 0, -6], .4, .2),
        (0.24, [6, 14, 0], 6, (.2, .1, .97), ((0, .05, 1), D), (.3, .05, .95), [-18, 0, 8], [-30, 0, -8], 0, -1.4),
        # o tiro: dobrado, o cano aponta o chão entre os pés
        (0.35, [34, 6, 0], 2, (.04, -.82, .57), ((-.02, -.96, .28), pc), (.34, -.72, .6), [-44, 0, 12], [-52, 0, -12], -.4, -3.6),
        (0.46, [34, 6, 0], 2, (.04, -.82, .57), ((-.02, -.96, .28), pc), (.34, -.72, .6), [-44, 0, 12], [-52, 0, -12], -.4, -3.6),
        # o coice arranca o corpo: braços para cima, joelhos recolhidos
        (0.58, [-20, 4, 0], 0, (.6, .5, .62), ((.2, .7, .68), (0, -.7, .7)), (-.55, .6, .58), [-54, 0, 10], [-28, 0, -10], .8, .6),
        (0.80, [-6, 8, 0], 2, (.55, .1, .83), ((.15, .2, .97), D), (-.7, .2, .68), [-30, 0, 12], [-52, 0, -12], .2, .4),
        # na descida: pernas abertas para pousar, arma à frente
        (1.02, [10, 18, 0], 7, (.15, -.45, .88), ((-.08, -.2, .98), D), (.3, -.4, .86), [18, 0, 12], [-20, 0, -12], 0, -.2),
        (1.16, [26, 22, 0], 9, (.1, -.6, .8), ((-.1, -.35, .93), D), (.34, -.55, .76), [-30, 0, 11], [-38, 0, -11], -.4, -2.6),
        (1.40, "guard"),
    ]


def pistola():
    """Palavra Final: meio passo de lado, braço esticado num estalo (0,2 s) e o cano salta"""
    return [
        (0.00, "guard"),
        (0.08, [4, -6, 0], -2, (.45, -.5, .2), ((.05, .75, .65), D), (-.3, -.7, .65), [16, 0, 5], [-12, 0, -4], .4, -.6),
        # o braço estica e fica firme durante o disparo
        (0.16, [6, -52, 0], -22, (.02, .0, 1), ((0, 0, 1), D), (-.45, -.8, -.4), [30, 0, 8], [-40, 0, -7], -1.6, -1.2),
        (0.34, [6, -54, 0], -23, (.02, .0, 1), ((0, 0, 1), D), (-.45, -.8, -.4), [30, 0, 8], [-40, 0, -7], -1.8, -1.3),
        # o salto do cano vem depois: uns 22 graus
        (0.42, [-6, -44, 0], -18, (.05, .2, .98), ((.02, .38, .92), (0, -.92, .38)), (-.5, -.75, -.45), [28, 0, 7], [-36, 0, -6], -1.2, -1.0),
        (0.50, [-3, -40, 0], -16, (.05, .1, .99), ((.02, .2, .98), (0, -.98, .2)), (-.5, -.75, -.4), [26, 0, 7], [-34, 0, -6], -1.2, -.9),
        (0.60, "guard"),
    ]


def revolver():
    """Seis Nomes: braço estendido varrendo o campo (até 1,2 s) e seis coices regulares a partir de 1,3 s, com a mão livre
    abanando o cão"""
    BASE = ([28, 0, 8], [-30, 0, -8])
    Q = [
        (0.00, "guard"),
        (0.14, [6, -14, 0], -5, (.3, -.5, .8), ((.1, .5, .86), D), (-.1, -.55, .83), [18, 0, 6], [-20, 0, -6], 0, -.6),
        # a mira passeia: o tronco gira de um lado ao outro, joelhos dobrados, a outra mão espera junto do tambor
        (0.34, [4, -44, 0], -16, (-.12, .02, .99), ((0, .02, 1), D), (.4, -.45, .8), *BASE, -.6, -1.4),
        (0.66, [4, -12, 0], -4, (.2, .0, .98), ((.05, .02, 1), D), (.55, -.45, .7), *BASE, -.6, -1.6),
        (0.98, [4, -46, 0], -18, (-.14, .02, .99), ((0, .02, 1), D), (.3, -.45, .84), *BASE, -.6, -1.5),
        (1.18, [8, -30, 0], -12, (.02, -.04, 1), ((0, .02, 1), D), (.5, -.35, .79), [32, 0, 9], [-36, 0, -9], -.8, -1.9),
    ]
    for i in range(6):                       # um coice a cada 0,2 s: cada bala gira o tronco um pouco para um lado
        t = round(1.30 + i * 0.20, 2)
        g = -30 + (-7 if i % 2 else 7)
        mira = lambda quando: (quando, [6, g, 0], g // 3, (.02, .0, 1), ((0, 0, 1), D), (.52, -.3, .8), [32, 0, 9], [-36, 0, -9], -.8, -1.9)
        Q += [
            mira(t), mira(round(t + 0.11, 2)),
            (round(t + 0.16, 2), [0, g + 4, 0], g // 3 + 1, (.04, .14, .99), ((.02, .26, .97), (0, -.97, .26)), (.6, -.4, .69), [31, 0, 9], [-36, 0, -9], -.5, -1.8),
        ]
    Q += [
        # o cano sobe junto do rosto, um sopro, e volta
        (2.46, [-6, -12, 0], -4, (.35, -.45, .82), ((.02, .98, .2), (0, -.2, .98)), (-.2, -.9, .3), [16, 0, 5], [-18, 0, -5], 0, -.6),
        (2.60, [-6, -12, 0], -4, (.35, -.45, .82), ((.02, .98, .2), (0, -.2, .98)), (-.2, -.9, .3), [16, 0, 5], [-18, 0, -5], 0, -.6),
        (2.80, "guard"),
    ]
    return Q


CLIPES = {"tt_mosquete": ("g", mosquete), "tt_bacamarte": ("g", bacamarte), "tt_pistola": ("p", pistola), "tt_revolver_engrenagens": ("p", revolver)}


def main():
    import build_player_artes as art
    import build_player_distancia as dst
    import build_player_machado as mac
    from build_player_machado import bp
    bp.denso = lambda quadros, osso, L: quadros
    base = json.load(open(bp.W + "/art/blockbench/player_anims_machado.bbmodel"))
    bp.BB = bp.W + "/art/blockbench/player_anims_tiro_polvora.bbmodel"
    open(bp.BB, "w").write(json.dumps({**base, "name": "player_anims_tiro_polvora", "animations": []}))
    for nome, (pf, faz) in CLIPES.items():
        bp.GUARD = {**mac.pose(dst.POSTURAS[pf]["mira"]), **art.ZERO}
        bp.NAMES = (nome,)
        L = DURA[nome]
        bp.write({nome: (L, "once", bp.build(faz()))})
        print(nome, L)


if __name__ == "__main__":
    main()
