"""Clipes do corpo das técnicas de tiro, equipe cordas -> art/blockbench/player_anims_tiro_cordas.bbmodel.
Rodar: /usr/bin/python3 art/blockbench/build_player_tiro_cordas.py  (e commitar o .bbmodel).
Para mudar a DURAÇÃO: troque o número em DURA, rode este arquivo e ajuste o `dura` (ticks = segundos x 20) no
classes/tiro_cordas.ts. O gerador do pacote lê DURA daqui e recusa o .bbmodel com outra duração."""
import json

import build_player_tiro_comum as tiro

DURA = {"tt_arco_curto": 0.9, "tt_arco_longo": 1.8, "tt_arco_roldanas": 1.6, "tt_besta_manivela": 0.8}  # segundos


def primeira_pessoa(anims):
    tiro.primeira_pessoa(anims, DURA)


def clipes(nome, b, D):
    # linha: t, tronco [inclina, gira, tomba], quadril, braço do arco, (eixo dos membros, saída da flecha), braço da corda,
    #        perna dir, perna esq, z (- = frente), y
    UP, FR = ((.04, 1, 0), (0, 0, 1)), (.1, -.02, .99)
    if nome == "tt_arco_curto":
        # agacha, empurra o chão e voa para trás encolhido; três soltas secas no ar; aterrissa baixo
        return b([
            (0.00, "guard"),
            (0.10, [30, -34, 0], -10, (.2, -.55, .8), ((.1, .85, .5), (0, -.5, .85)), (-.05, -.5, .85), [30, 0, 10], [-40, 0, -10], -.4, -3.2),
            (0.22, [-14, -56, 6], -20, (.12, .05, .99), ((-.2, .97, .05), (0, -.05, 1)), (.27, .02, .96), [-48, 0, 10], [-72, 0, -10], 1.0, 1.0),
            (0.35, [-20, -64, 8], -24, (.1, .0, .99), ((-.45, .89, .05), (0, -.05, 1)), (-.75, .15, -.45), [-30, 0, 12], [-66, 0, -10], 1.4, 1.2),
            (0.42, [-12, -60, 4], -22, (.1, -.02, .99), ((-.3, .95, 0), (0, 0, 1)), (.2, .06, .98), [-26, 0, 12], [-58, 0, -10], 1.2, 1.1),
            (0.46, [-21, -66, 8], -25, (.12, .06, .99), ((-.45, .89, -.05), (0, .05, 1)), (-.78, .15, -.45), [-20, 0, 12], [-52, 0, -10], 1.3, .9),
            (0.52, [-12, -60, 4], -22, (.1, -.02, .99), ((-.3, .95, 0), (0, 0, 1)), (.2, .06, .98), [-12, 0, 12], [-44, 0, -10], 1.1, .6),
            (0.57, [-22, -68, 9], -26, (.14, .1, .98), ((-.4, .86, -.3), (0, .33, .94)), (-.85, .2, -.4), [-4, 0, 12], [-36, 0, -10], 1.2, .2),
            (0.70, [28, -44, 0], -16, (.16, -.34, .92), ((.04, .93, .36), (0, -.36, .93)), (-.6, -.45, -.3), [44, 0, 12], [-44, 0, -12], 1.0, -3.0),
            (0.90, "guard"),
        ])
    if nome == "tt_arco_longo":
        # ergue o arco alto, abre a base e desce puxando até o peso todo ficar na perna de trás; o disparo joga o corpo
        return b([
            (0.00, "guard"),
            (0.22, [-10, -30, 0], -8, (.2, .6, .78), ((.1, .78, -.6), (0, .62, .79)), (.0, .55, .84), [24, 0, 8], [-22, 0, -8], -.2, -.6),
            (0.50, [-4, -60, 0], -22, (.1, .1, .99), (UP[0], (0, .08, 1)), (.0, .12, .99), [36, 0, 12], [-36, 0, -12], .4, -2.0),
            (0.80, [-8, -70, 0], -27, (.1, .03, .99), UP, (-.72, .14, -.55), [42, 0, 13], [-44, 0, -13], .9, -3.0),
            (0.98, [-10, -72, 0], -28, (.1, .02, .99), UP, (-.80, .16, -.5), [44, 0, 13], [-46, 0, -13], 1.0, -3.2),
            (1.04, [-24, -82, 0], -33, (.14, .34, .93), ((.04, .84, -.54), (0, .54, .84)), (-.9, .05, -.42), [46, 0, 13], [-54, 0, -13], 3.0, -2.6),
            (1.18, [-19, -76, 0], -30, (.14, .2, .97), ((.04, .72, .69), (0, -.69, .72)), (-.9, -.15, -.4), [44, 0, 13], [-52, 0, -13], 2.8, -2.8),
            (1.45, [4, -62, 0], -22, (.14, -.14, .98), ((.05, .7, .71), (0, -.71, .7)), (-.7, -.55, -.3), [30, 0, 9], [-30, 0, -9], 1.4, -1.4),
            (1.80, "guard"),
        ])
    if nome == "tt_arco_roldanas":
        # puxa torcendo o tronco, solta e gira o arco num floreio acompanhando a flecha saltar
        return b([
            (0.00, "guard"),
            (0.14, [6, -20, 0], -6, (.25, -.45, .85), ((.12, .88, .45), (0, -.45, .9)), (.1, -.35, .93), [22, 0, 7], [-20, 0, -7], 0, -1.0),
            (0.34, [-6, -68, 0], -26, (.1, .06, .99), ((-.25, .97, 0), (0, 0, 1)), (-.75, .15, -.5), [34, 0, 10], [-34, 0, -10], .6, -1.8),
            (0.40, [-13, -76, 0], -30, (.14, .16, .98), ((-.5, .86, -.1), (0, .12, .99)), (-.9, .2, -.4), [36, 0, 10], [-38, 0, -10], 1.4, -1.6),
            (0.55, [-4, -34, -6], -12, (.55, .15, .82), ((.8, .6, 0), (-.05, .06, 1)), (-.75, .45, .35), [24, 0, 9], [-28, 0, -9], .4, -1.0),
            (0.75, [2, -10, -8], -2, (.3, .45, .84), ((.55, -.75, .36), (0, .43, .9)), (-.7, .55, .45), [-14, 0, 8], [-30, 0, -8], -.6, -.8),
            (1.00, [6, -30, 0], -10, (.15, .1, .98), ((-.3, .95, .1), (0, -.1, 1)), (-.35, .2, .9), [10, 0, 8], [-26, 0, -8], -.8, -.6),
            (1.30, [4, -54, 0], -18, (.12, -.1, .99), ((.04, 1, .05), (0, -.05, 1)), (.2, -.2, .96), [20, 0, 6], [-22, 0, -6], -.2, -.4),
            (1.60, "guard"),
        ])
    # besta: ajoelha, crava o tripé no chão, dá corda na manivela e se levanta
    return b([
        (0.00, "guard"),
        (0.14, [-6, 20, 0], 6, (.2, .25, .94), ((-.05, .5, .87), D), (.3, .2, .93), [14, 0, 6], [-22, 0, -6], 0, .2),
        (0.30, [46, 6, 0], 0, (.14, -.72, .68), ((0, -.6, .8), (0, -.8, -.6)), (-.05, -.75, .66), [62, 0, 8], [-58, 0, -8], -1.6, -4.2),
        (0.40, [52, 4, 0], 0, (.12, -.85, .51), ((0, -.78, .62), (0, -.62, -.78)), (-.1, -.85, .5), [66, 0, 8], [-62, 0, -8], -2.0, -4.8),
        (0.50, [46, -16, 0], -6, (.2, -.75, .63), ((0, -.5, .86), (0, -.86, -.5)), (-.55, -.4, .73), [62, 0, 8], [-58, 0, -8], -1.6, -4.4),
        (0.58, [48, 14, 0], 4, (.14, -.8, .58), ((0, -.6, .8), (0, -.8, -.6)), (.2, -.55, .8), [62, 0, 8], [-58, 0, -8], -1.8, -4.4),
        (0.80, "guard"),
    ])


def main():
    import build_player_artes as art
    import build_player_distancia as dst
    import build_player_machado as mac
    from build_player_machado import bp
    bp.denso = lambda quadros, osso, L: quadros
    base = json.load(open(bp.W + "/art/blockbench/player_anims_machado.bbmodel"))
    bp.BB = bp.W + "/art/blockbench/player_anims_tiro_cordas.bbmodel"
    open(bp.BB, "w").write(json.dumps({**base, "name": "player_anims_tiro_cordas", "animations": []}))
    for nome, L in DURA.items():
        pf = "g" if nome == "tt_besta_manivela" else "ar"
        bp.GUARD = {**mac.pose(dst.POSTURAS[pf]["mira"]), **art.ZERO}
        bp.NAMES = (nome,)
        bp.write({nome: (L, "once", clipes(nome, bp.build, dst.D))})
        print(nome, L)


if __name__ == "__main__":
    main()
