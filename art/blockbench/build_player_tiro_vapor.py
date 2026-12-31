"""Clipes do corpo das técnicas de tiro, equipe vapor -> art/blockbench/player_anims_tiro_vapor.bbmodel.
Rodar: /usr/bin/python3 art/blockbench/build_player_tiro_vapor.py  (e commitar o .bbmodel).
Para mudar a DURAÇÃO: troque o número em DURA, rode este arquivo e ajuste o `dura` (ticks = segundos x 20) no
classes/tiro_vapor.ts. O gerador do pacote lê DURA daqui e recusa o .bbmodel com outra duração.

Cada quadro: t, tronco [inclina, gira (+ = ombro direito atrás), tomba], quadril, braço da arma, (cano, barriga da coronha),
braço esquerdo, perna direita, perna esquerda, z (- = para a frente), y."""
import json

import build_player_tiro_comum as tiro

DURA = {"tt_rifle_bobina": 1.1, "tt_repetidor": 3.8, "tt_arpao_vapor": 1.2, "tt_morteiro_mao": 2.3}  # segundos

# os instantes das regras (ticks / 20): o laço sai, os tiros da caldeira, o jato, a varrida e as três granadas
LACO = .40
TIROS = [t / 20 for t in (8, 16, 23, 29, 34, 38, 42, 45, 48, 50, 52, 54, 56, 58)]
JATO, VARRE = 3.20, .60
GRANADAS = (.30, .55, .80)
D = (0, -1, .1)
# o cano no rumo do tiro: reto, um pouco para baixo (jato) e o arco do morteiro (25 graus, PASSOS.sobe)
RETO, BAIXO, ARCO = (0, 0, 1), (0, -.06, 1), (0, .4226, .9063)


def primeira_pessoa(anims):
    tiro.primeira_pessoa(anims, DURA)


def clipes(b):
    c = {}
    # ---- Bobina Presa: baixa o rifle e arma o carretel com a mão livre, ergue, dispara o laço e o coice gira o ombro
    c["tt_rifle_bobina"] = b([
        (0.00, "guard"),
        (0.16, [16, 14, 0], 6, (.18, -.62, .76), ((-.25, .12, .96), D), (-.02, -.62, .78), [30, 0, 5], [-24, 0, -5], .2, -1.2),
        (0.26, [8, 26, 0], 12, (.3, -.45, .84), ((-.2, .25, .95), D), (.3, -.42, .86), [26, 0, 6], [-22, 0, -5], .8, -.8),
        (0.34, [-4, 40, 0], 15, (-.06, -.08, .99), (RETO, D), (.42, -.06, .9), [24, 0, 7], [-30, 0, -6], .6, -.4),
        (LACO, [2, 34, 0], 12, (-.12, -.12, .99), (RETO, D), (.36, -.08, .93), [28, 0, 7], [-34, 0, -6], -.8, -.6),
        # o coice entra pelo corpo e recua a arma; o cano segue reto enquanto o laço sai
        (0.48, [-14, 46, -2], 17, (-.02, -.04, 1), (RETO, D), (.3, 0, .95), [24, 0, 8], [-40, 0, -7], 2.4, -.2),
        (0.56, [-18, 52, -4], 20, (.0, .0, 1), (RETO, D), (.26, .08, .96), [22, 0, 8], [-44, 0, -7], 3.2, 0),
        (0.66, [-17, 52, -3], 19, (.04, .2, .98), ((.02, .42, .9), D), (.26, .28, .92), [26, 0, 8], [-42, 0, -7], 3.0, -.3),
        (0.82, [10, 30, 0], 9, (-.14, -.3, .94), ((-.06, -.14, .99), D), (.34, -.24, .9), [28, 0, 6], [-28, 0, -6], .8, -.9),
        (1.10, "guard"),
    ])
    # ---- Caldeira no Vermelho: planta os pés, arma na cintura, cada tiro empurra o corpo (e mais forte), jato e coice
    base = [(0.00, "guard"), (0.22, [18, 26, 0], 10, (.02, -.55, .84), (RETO, D), (.36, -.5, .8), [34, 0, 9], [-30, 0, -8], -.4, -1.6)]
    for i, t in enumerate(TIROS):
        k = i / (len(TIROS) - 1)
        lado = (1, -1)[i % 2]
        curvado, giro = 15 - 9 * k, 30 + 6 * k
        base.append((round(t, 2), [curvado - 5 - 9 * k, giro + 4 + 8 * k, lado * 3 * k], 12 + 4 * k, (.02, -.3, .95), (RETO, D), (.34, -.28, .9),
                     [34, 0, 9], [-36, 0, -8], .4 + 1.6 * k, -1.4 + .4 * k))
        # o intervalo encolhe: só há tempo de assentar o coice enquanto os tiros são lentos
        prox = TIROS[i + 1] if i + 1 < len(TIROS) else None
        if prox and prox - t > .16:
            base.append((round(t + (prox - t) * .6, 2), [curvado, giro, 0], 11, (.02, -.4, .92), (RETO, D), (.36, -.36, .86), [34, 0, 9], [-32, 0, -8], -.2 + k, -1.6))
    c["tt_repetidor"] = b(base + [
        (3.06, [22, 44, 0], 18, (.24, -.55, .8), (RETO, D), (.24, -.5, .83), [42, 0, 10], [-24, 0, -8], 1.6, -2.6),
        (JATO, [20, 8, 0], 2, (-.06, -.14, .99), (BAIXO, D), (.34, -.12, .93), [40, 0, 9], [-52, 0, -8], -3.0, -1.6),
        (3.28, [2, 24, 0], 10, (.0, -.06, 1), (BAIXO, D), (.33, -.05, .94), [34, 0, 10], [-50, 0, -9], .4, -1.0),
        (3.36, [-18, 40, -3], 18, (.04, .2, .98), (BAIXO, D), (.3, .16, .94), [28, 0, 10], [-48, 0, -9], 2.8, -.4),
        (3.52, [-15, 37, -2], 15, (.02, .16, .99), ((.0, .4, .92), D), (.32, .14, .94), [30, 0, 9], [-44, 0, -8], 2.6, -.6),
        (3.80, "guard"),
    ])
    # ---- Arrastão: o cabo roda por cima da cabeça, o corpo torce inteiro, varre da direita para a esquerda e recolhe
    c["tt_arpao_vapor"] = b([
        (0.00, "guard"),
        (0.14, [-4, 30, 0], 12, (.45, .55, .7), ((.3, .9, .3), D), (-.3, -.2, .93), [24, 0, 7], [-20, 0, -6], .2, -.6),
        (0.26, [-10, -18, 0], -6, (-.35, .85, .4), ((-.75, .45, .48), D), (.6, -.3, .74), [20, 0, 7], [-24, 0, -6], 0, -.4),
        (0.38, [-12, 26, 0], 12, (.3, .93, .2), ((.35, .6, -.72), D), (.2, -.1, .97), [26, 0, 8], [-28, 0, -7], .6, -.6),
        (0.48, [-16, 62, -5], 30, (.88, .25, -.4), ((.75, .25, -.6), D), (-.45, -.1, .89), [18, 0, 9], [-40, 0, -8], 2.2, -1.0),
        (VARRE, [22, -8, 4], -8, (.05, -.25, .97), (RETO, D), (.7, -.4, .6), [44, 0, 9], [-48, 0, -8], -3.2, -1.4),
        # a boca segue no tiro enquanto o laço varre; o corpo é que passa por trás dela
        (0.68, [24, -22, 4], -12, (-.2, -.28, .94), (RETO, D), (.73, -.45, .5), [43, 0, 9], [-47, 0, -8], -3.1, -1.6),
        (0.76, [26, -36, 4], -18, (-.45, -.3, .84), (RETO, D), (.75, -.5, .42), [42, 0, 9], [-46, 0, -8], -3.0, -1.8),
        (0.90, [-18, 30, 0], 14, (.4, -.5, .77), ((-.2, -.05, .98), D), (.05, -.55, .83), [20, 0, 10], [-44, 0, -9], 2.4, -1.2),
        (1.02, [-10, 32, 0], 13, (.34, -.55, .76), ((-.2, -.02, .98), D), (.08, -.6, .8), [22, 0, 8], [-36, 0, -8], 1.6, -.8),
        (1.20, "guard"),
    ])
    # ---- Três Passos: finca a base, o cano sobe em arco e cada granada empurra mais; a terceira arrasta o pé
    alto = (-.06, .1, .99)
    cano = (ARCO, D)
    mao = (.34, .1, .93)
    quadros = [(0.00, "guard"), (0.14, [20, 24, 0], 10, (.1, -.5, .86), ((-.1, .15, .98), D), (.34, -.48, .8), [36, 0, 8], [-32, 0, -7], 0, -2.0)]
    # cada granada: finca, dispara com o cano no rumo do arco, e o corpo leva o coice (a terceira arrasta o pé)
    for t, f in zip(GRANADAS, (.6, .8, 1.3)):
        quadros += [
            (round(t - .05, 2), [8, 30, 0], 12, alto, cano, mao, [36, 0, 8], [-34, 0, -7], .2, -1.4),
            (t, [6, 32, 0], 13, alto, cano, mao, [34, 0, 8], [-34, 0, -7], 0, -1.2),
            (round(t + .09, 2), [8 - 18 * f, 32 + 16 * f, -3 * f], 14 + 8 * f, (.02, .14, .99), cano, (.3, .14, .94), [30, 0, 9], [-36 - 8 * f, 0, -8], 3.0 * f, -.8),
            (round(t + .15, 2), [8 - 22 * f, 32 + 20 * f, -4 * f], 14 + 10 * f, (.04, .16, .99), cano, (.28, .16, .94), [26, 0, 9], [-36 - 10 * f, 0, -8], 3.4 * f, -.7),
        ]
    c["tt_morteiro_mao"] = b(quadros + [
        (1.10, [-18, 58, -4], 24, (.2, .45, .87), ((.1, .8, .6), D), (-.1, .1, 1), [20, 0, 9], [-46, 0, -8], 3.8, -1.0),
        # acompanha as granadas com o olhar, com o cano fumegando baixo
        (1.50, [8, 24, 0], 10, (.18, -.45, .87), ((-.1, -.1, .99), D), (.2, -.8, .57), [30, 0, 7], [-28, 0, -6], 1.2, -1.2),
        (1.90, [6, 26, 0], 10, (.18, -.55, .82), ((-.25, .1, .96), D), (.2, -.75, .63), [28, 0, 6], [-24, 0, -5], .6, -.8),
        (2.30, "guard"),
    ])
    return c


def main():
    import build_player_artes as art
    import build_player_distancia as dst
    import build_player_machado as mac
    from build_player_machado import bp
    bp.denso = lambda quadros, osso, L: quadros
    base = json.load(open(bp.W + "/art/blockbench/player_anims_machado.bbmodel"))
    bp.BB = bp.W + "/art/blockbench/player_anims_tiro_vapor.bbmodel"
    open(bp.BB, "w").write(json.dumps({**base, "name": "player_anims_tiro_vapor", "animations": []}))
    bp.GUARD = {**mac.pose(dst.POSTURAS["g"]["mira"]), **art.ZERO}
    c = clipes(bp.build)
    for nome, L in DURA.items():
        bp.NAMES = (nome,)
        bp.write({nome: (L, "once", c[nome])})
        print(nome, L)


if __name__ == "__main__":
    main()
