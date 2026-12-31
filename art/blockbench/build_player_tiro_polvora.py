"""Clipes do corpo das técnicas de tiro, equipe polvora -> art/blockbench/player_anims_tiro_polvora.bbmodel.
Rodar: /usr/bin/python3 art/blockbench/build_player_tiro_polvora.py  (e commitar o .bbmodel).
Para mudar a DURAÇÃO: troque o número em DURA, rode este arquivo e ajuste o `dura` (ticks = segundos x 20) no
classes/tiro_polvora.ts. O gerador do pacote lê DURA daqui e recusa o .bbmodel com outra duração.
Os tempos dos golpes (ticks / 20) são os de POLVORA em classes/tiro_polvora.ts."""
import json

import build_player_tiro_comum as tiro

DURA = {"tt_mosquete": 1.7, "tt_bacamarte": 1.4, "tt_pistola": 0.6, "tt_revolver_engrenagens": 2.8}  # segundos
D = (0, -1, .1)          # barriga da coronha para baixo


def primeira_pessoa(anims):
    tiro.primeira_pessoa(anims, DURA)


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
        (0.70, [30, -14, 0], -10, (-.06, -.14, .98), ((-.02, .02, 1), D), (.12, -.2, .97), [52, 0, 9], [-58, 0, -8], -4.2, -1.8),
        (0.82, [28, -16, 0], -11, (-.08, -.16, .98), ((-.02, .0, 1), D), (.1, -.22, .97), [52, 0, 9], [-58, 0, -8], -4.3, -1.8),
        # puxa a lâmina e encosta o cano
        (1.04, [14, 26, 0], 10, (.12, -.42, .9), ((-.05, .06, 1), D), (.36, -.2, .9), [34, 0, 8], [-38, 0, -7], -2.6, -1.4),
        (1.18, [12, 34, 0], 13, (-.08, -.24, .97), ((-.04, .02, 1), D), (.36, -.14, .92), [32, 0, 8], [-36, 0, -7], -2.4, -1.2),
        # o tiro: o coice joga o ombro e o tronco para trás
        (1.26, [-22, 52, 0], 20, (.06, .26, .96), ((.02, .55, .83), D), (.2, .3, .9), [20, 0, 9], [-48, 0, -8], .8, -.6),
        (1.40, [-16, 48, 0], 18, (.02, .16, .98), ((0, .4, .9), D), (.26, .2, .92), [30, 0, 8], [-40, 0, -7], .6, -1.0),
        (1.54, [6, 38, 0], 12, (-.1, -.2, .96), ((-.05, -.06, 1), D), (.36, -.18, .92), [24, 0, 6], [-28, 0, -6], .2, -.6),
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
        # o coice arranca o corpo: braços para cima, joelhos recolhidos
        (0.48, [-20, 4, 0], 0, (.6, .5, .62), ((.2, .7, .68), (0, -.7, .7)), (-.55, .6, .58), [-54, 0, 10], [-28, 0, -10], .8, .6),
        (0.72, [-6, 8, 0], 2, (.55, .1, .83), ((.15, .2, .97), D), (-.7, .2, .68), [-30, 0, 12], [-52, 0, -12], .2, .4),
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
        (0.16, [6, -52, 0], -22, (.02, -.02, 1), ((0, .02, 1), D), (-.45, -.8, -.4), [30, 0, 8], [-40, 0, -7], -1.6, -1.2),
        (0.20, [6, -54, 0], -23, (.02, .0, 1), ((0, .0, 1), D), (-.45, -.8, -.4), [30, 0, 8], [-40, 0, -7], -1.8, -1.3),
        (0.26, [-10, -38, 0], -15, (.08, .55, .83), ((.04, .96, .28), (0, -.28, .96)), (-.55, -.7, -.45), [28, 0, 7], [-36, 0, -6], -1.2, -1.0),
        (0.38, [-6, -40, 0], -16, (.08, .42, .9), ((.04, .85, .52), (0, -.52, .85)), (-.5, -.75, -.4), [26, 0, 7], [-34, 0, -6], -1.2, -.9),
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
        Q += [
            (t, [6, g, 0], g // 3, (.02, .0, 1), ((0, .02, 1), D), (.52, -.3, .8), [32, 0, 9], [-36, 0, -9], -.8, -1.9),
            (round(t + 0.06, 2), [-9 - i, g + 9, 0], g // 3 + 3, (.1, .45, .89), ((.04, .88, .47), (0, -.47, .88)), (.62, -.45, .64), [30, 0, 9], [-36, 0, -9], -.2, -1.7),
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
