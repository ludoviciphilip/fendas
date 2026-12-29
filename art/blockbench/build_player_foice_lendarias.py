"""Foices lendárias (0.16.4) -> art/blockbench/player_anims_foice_lendarias.bbmodel.
fc_colheita (Última Colheita): enrola, ceifa larga no tick 12, segura a foice estendida, puxa no tick 30 e ergue o aro, onde
as estrelas chegam no tick 38.
fc_badaladas (Três Badaladas): bate o cabo no chão nos ticks 14, 30 e 46; a terceira vem de mais alto e com o corpo inteiro.
Mesma técnica de build_player_foice.py, inclusive a 1ª pessoa desenhada em coordenadas de tela (ARCO_1P); importar este módulo
já acrescenta os arcos dele aos de lá. Rodar: /usr/bin/python3 art/blockbench/build_player_foice_lendarias.py  e depois o build."""
import json

import build_player_foice as fc
from build_player_foice import arco, bp, has

Z = fc.Z
# 1ª pessoa: (tempo, x, y, distância, inclinação, quanto aponta para a frente, fio); tela de 480x270, mira em 240,135
fc.ARCO_1P.update({
    "fc_colheita": [(0, Z), (.30, 500, 108, 23, 40, .34, 1), (.50, 505, 112, 22, 44, .34, 1), (.57, 400, 160, 21, 8, .46, 1),
                    (.62, 260, 172, 20, -20, .46, 1), (.68, 120, 168, 20, -30, .44, 1), (.80, 24, 168, 22, -40, .40, 1),
                    (1.40, 30, 162, 22, -38, .40, 1), (1.52, 250, 190, 21, -10, .42, 1), (1.66, 392, 92, 24, 12, .22, 1),
                    (1.90, 388, 78, 23, 10, .18, 1), (2.20, 390, 86, 23, 12, .20, 1), (2.70, Z)],
    "fc_badaladas": [(0, Z), (.40, 392, 60, 25, 8, .14, 1), (.58, 396, 34, 25, 6, .12, 1), (.70, 384, 120, 23, 4, .14, 1),
                     (.88, 385, 112, 23, 5, .14, 1), (1.20, 394, 56, 25, 9, .14, 1), (1.38, 400, 24, 25, 8, .12, 1),
                     (1.50, 382, 122, 23, 3, .14, 1), (1.68, 383, 114, 23, 4, .14, 1), (2.00, 388, 30, 26, 10, .12, 1),
                     (2.18, 392, -14, 26, 12, .10, 1), (2.30, 372, 140, 22, -2, .16, 1), (2.52, 374, 134, 22, -1, .16, 1), (2.70, Z)],
})


def golpes(b):
    c = {}
    PUXA = (.3, .06, .95)
    c["fc_colheita"] = (2.70, "once", b([
        (0.00, "guard"),
        # preparo: o corpo enrola para a direita e a lâmina vai lá para trás, bem à vista
        (0.22, [14, 46, 0], 22, (.8, -.3, .2), arco((.92, .1, -.3)), (.3, -.3, .9), [20, 0, 9], [-18, 0, -8], 1.4, -.6),
        (0.45, [12, 62, 0], 32, (.88, -.12, -.2), arco((.76, .28, -.58)), (.42, -.14, .9), [26, 0, 10], [-28, 0, -9], 2.2, -.8),
        # ceifa: o quadril puxa e a lâmina cruza a frente toda
        (0.56, [15, 16, 0], 6, (.66, -.28, .7), arco((.99, -.08, .1)), (.08, -.34, .94), [36, 0, 11], [-42, 0, -10], -2.0, -.8),
        (0.62, [18, -20, 0], -12, (.0, -.3, .95), arco((.22, -.2, .96)), (-.34, -.45, .82), [44, 0, 12], [-50, 0, -11], -4.2, -.9),
        (0.72, [20, -50, 0], -30, (-.52, -.34, .78), arco((-.9, -.18, .4)), (-.66, -.44, .6), [48, 0, 12], [-52, 0, -11], -4.8, -.9),
        # pausa: parado, a foice esticada para o lado, respirando
        (0.92, [18, -52, 0], -30, (-.56, -.4, .72), arco((-.95, -.24, .1)), (-.66, -.5, .56), [44, 0, 11], [-48, 0, -10], -4.2, -.8),
        (1.38, [20, -54, 0], -31, (-.56, -.44, .7), arco((-.95, -.28, .04)), (-.66, -.52, .54), [44, 0, 11], [-48, 0, -10], -4.2, -.9),
        # puxada: o corpo joga para trás e o aro sobe à frente do peito
        (1.52, [-8, -8, 0], -4, PUXA, ((.05, .84, .54), (-1, -.1, .1)), (-.25, -.1, .96), [24, 0, 10], [-30, 0, -9], -1.0, -.2),
        (1.66, [-14, 12, 0], 6, (.32, .26, .9), ((.02, .99, .12), (-1, -.1, .1)), (-.2, .16, .96), [18, 0, 10], [-24, 0, -9], .6, .2),
        # chegada: o tranco das estrelas no aro
        (1.90, [-10, 10, 0], 5, (.32, .34, .88), ((.02, .99, .08), (-1, -.1, .1)), (-.2, .24, .95), [18, 0, 10], [-24, 0, -9], .6, .2),
        (1.98, [-19, 16, 0], 8, (.36, .24, .9), ((.08, .93, -.36), (-1, -.1, .1)), (-.16, .14, .97), [24, 0, 11], [-30, 0, -10], 1.8, -.4),
        (2.20, [-8, 14, 0], 6, (.34, .08, .93), ((.02, .98, .18), (-1, -.1, .1)), (-.18, -.04, .98), [20, 0, 10], [-24, 0, -9], .8, -.2),
        (2.70, "guard"),
    ]))
    # o cabo em pé, a lâmina alta virada para a esquerda dele
    EM_PE = ((.02, 1, .1), (-1, -.08, .15))
    CAIDO = ((-.04, .99, .2), (-1, -.08, .15))

    def ergue(t, forte=0.0):
        return (t, [-8 - 10 * forte, 8, 0], 3, (.3, .06 + .34 * forte, .95), EM_PE, (-.22, -.02 + .34 * forte, .97),
                [8, 0, 9], [-10, 0, -8], .2, .4 + .9 * forte)

    def crava(t, forte=0.0, assenta=0.0):
        return (t, [20 + 12 * forte - 5 * assenta, 6, 0], 2, (.3, -.72 - .08 * forte + .08 * assenta, .62), CAIDO,
                (-.2, -.66, .72), [30 + 16 * forte, 0, 10], [-36 - 16 * forte, 0, -9], -1.6 - forte, -1.4 - 1.6 * forte + .4 * assenta)
    c["fc_badaladas"] = (2.70, "once", b([
        (0.00, "guard"),
        ergue(.36), ergue(.56, .15),
        crava(.70), crava(.86, assenta=1.0),
        ergue(1.20, .25), ergue(1.36, .4),
        crava(1.50, .25), crava(1.66, .25, 1.0),
        ergue(1.98, .8), ergue(2.16, 1.0),
        crava(2.30, 1.0), crava(2.50, 1.0, .5),
        (2.70, "guard"),
    ]))
    return c


def main():
    base = json.load(open(bp.W + "/art/blockbench/player_anims_machado.bbmodel"))
    bp.BB = f"{bp.W}/art/blockbench/player_anims_foice_lendarias.bbmodel"
    open(bp.BB, "w").write(json.dumps({**base, "name": "player_anims_foice_lendarias", "animations": []}))
    has.guarda("fc")
    bp.denso = lambda quadros, osso, L: quadros   # sai pelo botão de usar: sem o golpe do Minecraft somado por cima
    c = golpes(bp.build)
    bp.NAMES = tuple(c)
    bp.write(c)
    print(json.dumps({k: v[0] for k, v in c.items()}))


if __name__ == "__main__":
    main()
