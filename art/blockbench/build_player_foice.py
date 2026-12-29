"""Foice (0.16.2) -> art/blockbench/player_anims_foice.bbmodel.
Movimento de ceifar: arcos deitados e largos, o corpo gira junto, o final dá a volta inteira e o pesado desce em gancho.
Cada chave diz: tronco, quadril (giro), braço, (cabo, lâmina), braço esquerdo, pernas, passo e altura. A lâmina da foice sai do
alto do cabo para o lado em que o golpe anda (é o "fio" do desenho), então ela puxa o inimigo no fim do arco.
`primeira_pessoa` é chamado no fim de bb_player_anims.py: em 1ª pessoa o mesmo golpe sai menor, para não cobrir a mira.
Rodar: /usr/bin/python3 art/blockbench/build_player_foice.py  e depois o build."""
import json
import build_player_hastes as has
import build_player_machado as mac
from build_player_machado import bp, ae

SOBE, DESCE = (0, 1, .1), (0, -1, .1)
# guarda: as duas mãos, o cabo subindo à frente e a lâmina virada para o inimigo; fora de luta, baixa, com a ponta atrás
has.POSTURAS["fc"] = {
    "guarda": ([4, 28, 0], (.3, -.66, .69), ((-.18, .8, .56), (-.15, -.55, .82)), (-.12, -.55, .82)),
    "descanso": ([2, 8, 0], (.3, -.94, -.1), ((.22, -.3, -.93), (0, -.95, .3)), (-.14, -.98, .1)),
}
CARGA = ([16, 56, 0], 30, (.86, -.4, -.3), ((.7, -.15, -.7), (.7, 0, .7)), (.3, -.45, .84), [38, 0, 12], [-40, 0, -11], 1.6, -1.1)
# clipes que dão a volta: depois dela, o quadril pula 360 no mesmo instante e o fim não desenrola o giro
GIROS = ("fc_fin", "fc_charged")


def fio(h, sentido):
    """para onde a lâmina sai num arco deitado: 90 graus à frente do cabo, no sentido do golpe (1 = da direita para a esquerda)"""
    x, _, z = h
    return (-z * sentido, -.12, x * sentido)


def arco(h, sentido=1):
    return (h, fio(h, sentido))


def golpes(b, C):
    c = {}
    # 1: ceifa de fora a fora, da direita para a esquerda; o quadril puxa e o aço vem atrasado
    c["fc_c1"] = (0.90, "once", b([
        (0.00, "guard"),
        (0.14, [8, 48, 0], 22, (.82, -.2, .1), arco((.9, .2, -.38)), (.35, -.25, .9), [20, 0, 8], [-18, 0, -7], 1.6, -.2),
        (0.26, [10, 56, 0], 26, (.86, -.18, -.1), arco((.82, .2, -.54)), (.4, -.2, .9), [24, 0, 9], [-24, 0, -8], 2.0, -.4),
        (0.33, [14, 20, 0], 9, (.66, -.3, .68), arco((.98, -.12, .2)), (.1, -.35, .93), [34, 0, 10], [-40, 0, -9], -1.6, -.6),
        (0.39, [17, -14, 0], -8, (.08, -.32, .94), arco((.3, -.24, .92)), (-.3, -.45, .84), [42, 0, 11], [-48, 0, -10], -3.8, -.7),
        (0.47, [18, -46, 0], -26, (-.45, -.36, .82), arco((-.8, -.24, .55)), (-.62, -.45, .64), [46, 0, 12], [-50, 0, -11], -4.6, -.7),
        (0.62, [16, -52, 0], -30, (-.52, -.45, .72), arco((-.92, -.34, -.15)), (-.62, -.55, .56), [40, 0, 11], [-44, 0, -10], -4.0, -.5),
        (0.90, "guard"),
    ]))
    # 2: a volta, da esquerda para a direita, mais baixa, rente aos joelhos
    c["fc_c2"] = (0.92, "once", b([
        (0.00, [16, -50, 0], -28, (-.5, -.45, .74), arco((-.9, -.35, -.2), -1), (-.6, -.55, .58), [36, 0, 10], [-40, 0, -9], -3.4, -.4),
        (0.16, [18, -58, 0], -32, (-.58, -.3, .7), arco((-.8, -.15, -.56), -1), (-.66, -.4, .6), [22, 0, 8], [-26, 0, -8], -.8, -.3),
        (0.28, [20, -40, 0], -18, (-.45, -.42, .78), arco((-.94, -.3, .15), -1), (-.55, -.5, .66), [-16, 0, 8], [20, 0, -8], -1.6, -.6),
        (0.34, [20, -8, 0], -4, (-.05, -.45, .9), arco((-.4, -.38, .83), -1), (-.4, -.55, .72), [-34, 0, 9], [36, 0, -9], -3.2, -.8),
        (0.40, [18, 20, 0], 10, (.36, -.4, .84), arco((.34, -.34, .88), -1), (-.12, -.5, .85), [-44, 0, 10], [44, 0, -10], -4.2, -.9),
        (0.50, [14, 50, 0], 28, (.8, -.3, .5), arco((.94, -.16, .28), -1), (.2, -.45, .86), [-46, 0, 10], [44, 0, -11], -4.6, -.7),
        (0.66, [10, 56, 0], 30, (.82, -.3, .3), arco((.9, .06, -.42), -1), (.25, -.45, .85), [-34, 0, 8], [32, 0, -9], -3.0, -.4),
        (0.92, "guard"),
    ]))
    # final: enrola para um lado e dá a volta inteira com o cabo esticado; a lâmina termina à esquerda, jogando para lá
    c["fc_fin"] = (1.36, "once", b([
        (0.00, [10, 46, 0], 24, (.82, -.3, .3), arco((.9, .06, -.42)), (.25, -.45, .85), [-28, 0, 8], [26, 0, -9], -2.4, -.3),
        (0.22, [18, 56, 0], 46, (.9, -.3, -.1), arco((.8, -.12, -.6)), (.4, -.4, .82), [30, 0, 12], [-30, 0, -11], .8, -1.4),
        (0.34, [12, 36, 0], -40, (.96, -.02, .26), arco((.98, .06, -.16)), (-.2, -.25, .95), [-18, 0, 10], [26, 0, -10], -.6, .8),
        (0.45, [8, 26, 0], -185, (.97, .02, .24), arco((.99, .08, .06)), (-.45, -.2, .87), [24, 0, 10], [-24, 0, -10], -1.6, 1.6),
        (0.55, [14, 8, 0], -300, (.8, -.14, .58), arco((.94, -.02, .34)), (-.4, -.35, .85), [36, 0, 11], [-40, 0, -10], -2.8, .2),
        (0.63, [18, -20, 0], -372, (.0, -.25, .97), arco((.05, -.18, .98)), (-.5, -.45, .74), [46, 0, 12], [-50, 0, -11], -4.4, -.8),
        (0.73, [20, -48, 0], -386, (-.55, -.3, .78), arco((-.9, -.18, .4)), (-.68, -.45, .58), [50, 0, 12], [-52, 0, -11], -4.8, -1.0),
        (0.98, [18, -52, 0], -382, (-.58, -.4, .7), arco((-.95, -.28, -.12)), (-.66, -.52, .54), [44, 0, 11], [-46, 0, -10], -4.0, -.8),
        (1.36, "guard"),
    ]))
    # pesado: ergue por trás do ombro, crava longe lá na frente e arrasta de volta, em gancho
    c["fc_heavy"] = (1.38, "once", b([
        (0.00, "guard"),
        (0.22, [-8, 40, 0], 18, (.5, .6, .62), ((.32, .9, -.3), (.1, .3, .95)), (-.1, .55, .83), [16, 0, 8], [-20, 0, -7], 1.4, .6),
        (0.40, [-22, 32, 0], 14, (.3, .93, .2), ((.14, .62, -.77), (0, .77, .62)), (-.08, .88, .46), [20, 0, 9], [-34, 0, -8], 2.4, 1.4),
        (0.50, [6, 8, 0], 3, (.12, .55, .83), ((.04, .9, .43), (0, -.43, .9)), (-.14, .5, .85), [34, 0, 10], [-52, 0, -9], -1.8, 1.6),
        (0.57, [34, -8, 0], -5, (.02, -.12, .99), ((-.02, .02, 1), (0, -1, .02)), (-.2, -.16, .96), [50, 0, 12], [-58, 0, -11], -5.0, -.2),
        (0.66, [42, -10, 0], -6, (.02, -.5, .87), ((-.02, -.3, .95), (0, -.95, -.3)), (-.2, -.56, .8), [54, 0, 13], [-58, 0, -12], -5.0, -1.0),
        (0.86, [10, 4, 0], 2, (.3, -.66, .69), ((.04, -.2, .98), (0, -.98, -.2)), (-.1, -.7, .7), [34, 0, 11], [-40, 0, -10], -1.6, -1.2),
        (1.04, [-6, 16, 0], 8, (.55, -.8, .22), ((.14, -.18, .97), (0, -.98, -.18)), (.04, -.85, .52), [20, 0, 9], [-28, 0, -8], .4, -.6),
        (1.38, "guard"),
    ]))
    # correndo: a foice vem arrastada lá atrás e abre um arco baixo passando
    c["fc_run"] = (1.06, "once", b([
        (0.00, [22, 40, 0], 16, (.7, -.68, -.2), arco((.45, -.4, -.8)), (.2, -.6, .77), [38, 0, 5], [-36, 0, -5], 0, -.3),
        (0.18, [28, 54, 0], 28, (.82, -.55, -.15), arco((.66, -.3, -.69)), (.3, -.55, .78), [-36, 0, 6], [36, 0, -6], -2.0, -1.0),
        (0.30, [26, 22, 0], 10, (.66, -.46, .6), arco((.98, -.2, .05)), (.05, -.5, .86), [46, 0, 11], [-48, 0, -10], -4.4, -1.2),
        (0.37, [22, -16, 0], -8, (.02, -.4, .92), arco((.16, -.36, .92)), (-.32, -.5, .8), [56, 0, 13], [-60, 0, -12], -6.4, -1.2),
        (0.48, [16, -52, 0], -30, (-.58, -.3, .76), arco((-.9, -.12, .42)), (-.65, -.4, .64), [56, 0, 13], [-60, 0, -12], -6.8, -1.0),
        (0.70, [14, -50, 0], -28, (-.55, -.38, .74), arco((-.93, -.24, -.2)), (-.62, -.5, .6), [44, 0, 11], [-48, 0, -10], -5.0, -.6),
        (1.06, "guard"),
    ]))
    # contra-ataque: meia ceifa curta, saindo agachado da esquiva
    c["fc_dodge"] = (0.76, "once", b([
        (0.00, [26, 48, 0], 22, (.82, -.55, .1), arco((.85, -.2, -.48)), (.3, -.5, .8), [44, 0, 14], [-46, 0, -13], .2, -1.0),
        (0.12, [26, 30, 0], 14, (.76, -.45, .46), arco((.97, -.15, .15)), (.1, -.45, .88), [46, 0, 14], [-48, 0, -13], -1.4, -1.0),
        (0.22, [22, -4, 0], -2, (.2, -.36, .91), arco((.45, -.25, .86)), (-.2, -.42, .88), [48, 0, 13], [-52, 0, -12], -3.4, -.8),
        (0.32, [16, -42, 0], -22, (-.45, -.3, .84), arco((-.75, -.15, .64)), (-.6, -.42, .68), [44, 0, 11], [-48, 0, -10], -4.2, -.4),
        (0.76, "guard"),
    ]))
    c["fc_charge"] = (2.0, "loop", b([(0.0, *C), (1.0, [18, 59, 0], *C[1:]), (2.0, *C)]))
    # carregado: duas voltas rasteiras, sem tirar o aço de perto do chão
    c["fc_charged"] = (1.58, "once", b([
        (0.00, *C),
        (0.14, [22, 60, 0], 56, (.9, -.42, -.1), arco((.76, -.2, -.62)), (.4, -.45, .8), [40, 0, 13], [-42, 0, -12], 1.0, -1.7),
        (0.28, [18, 36, 0], -60, (.95, -.25, .2), arco((.98, -.12, -.12)), (-.2, -.45, .87), [-20, 0, 11], [28, 0, -11], -.8, -.6),
        (0.42, [16, 24, 0], -280, (.96, -.2, .2), arco((.99, -.1, .06)), (-.45, -.4, .8), [26, 0, 11], [-26, 0, -11], -1.6, -.4),
        (0.56, [18, 22, 0], -520, (.96, -.2, .2), arco((.99, -.1, .06)), (-.45, -.4, .8), [-24, 0, 11], [28, 0, -11], -2.4, -.6),
        (0.68, [22, -4, 0], -680, (.3, -.34, .89), arco((.5, -.26, .83)), (-.4, -.45, .8), [46, 0, 12], [-50, 0, -11], -4.2, -1.0),
        (0.80, [22, -46, 0], -746, (-.55, -.34, .76), arco((-.9, -.2, .38)), (-.66, -.46, .6), [50, 0, 13], [-52, 0, -12], -4.8, -1.1),
        (1.14, [20, -50, 0], -742, (-.58, -.44, .68), arco((-.94, -.3, -.14)), (-.64, -.52, .56), [44, 0, 12], [-46, 0, -11], -4.2, -.9),
        (1.58, "guard"),
    ]))
    return c


def lancamento(b):
    """arremesso e volta: saem pelo botão de usar, sem o golpe do Minecraft somado por cima"""
    c = {}
    c["fc_lanca"] = (0.80, "once", b([
        (0.00, "guard"),
        (0.14, [6, 52, 0], 26, (.84, .05, -.3), arco((.7, .4, -.6)), (.2, -.1, .97), [20, 0, 9], [-18, 0, -8], 1.6, .2),
        (0.24, [-4, 62, 0], 30, (.7, .3, -.64), arco((.5, .5, -.7)), (.3, .05, .95), [24, 0, 9], [-28, 0, -8], 2.2, .4),
        (0.33, [16, -12, 0], -8, (.1, .05, .99), arco((.15, .1, .98)), (-.5, -.4, .76), [48, 0, 12], [-54, 0, -11], -4.6, -.5),
        (0.46, [22, -34, 0], -16, (-.3, -.3, .9), arco((-.45, -.3, .84)), (-.6, -.5, .62), [46, 0, 12], [-52, 0, -11], -4.4, -.6),
        (0.80, "guard"),
    ]))
    c["fc_pega"] = (0.50, "once", b([
        (0.00, [4, 4, 0], 2, (.25, -.05, .97), ((0, .7, .71), (0, -.71, .7)), (-.2, -.3, .93), [30, 0, 8], [-32, 0, -7], -2.6, 0),
        (0.14, [-6, 44, 0], 20, (.75, -.3, .2), ((.1, .85, -.5), (0, .5, .86)), (.2, -.45, .87), [22, 0, 9], [-24, 0, -8], .6, -.5),
        (0.50, "guard"),
    ]))
    return c


def cinzas(b):
    """gestos das Cinzas da foice (0.16.5); a Lua Minguante reaproveita o combo (fc_c1, fc_c2, fc_fin)"""
    c = {}
    # Hora Marcada: ergue a foice e desce o gancho apontando o escolhido, e segura
    c["fc_hora"] = (0.90, "once", b([
        (0.00, "guard"),
        (0.18, [-12, 28, 0], 12, (.45, .84, .3), ((.2, .92, -.35), (-.2, .35, .9)), (-.2, -.35, .9), [12, 0, 8], [-16, 0, -7], .8, .5),
        (0.36, [16, -6, 0], -4, (.12, .06, .99), ((.02, .42, .9), (-.1, -.9, .42)), (-.45, -.5, .74), [30, 0, 10], [-40, 0, -9], -3.2, -.4),
        (0.62, [18, -8, 0], -5, (.1, .02, .99), ((.02, .36, .93), (-.1, -.93, .36)), (-.45, -.52, .72), [30, 0, 10], [-40, 0, -9], -3.4, -.5),
        (0.90, "guard"),
    ]))
    # Espantalho: ergue o cabo de pé e finca no chão, agachando junto
    c["fc_finca"] = (1.00, "once", b([
        (0.00, "guard"),
        (0.22, [-8, 10, 0], 4, (.12, .5, .86), ((0, 1, .05), (-1, 0, 0)), (-.12, .45, .88), [10, 0, 7], [-14, 0, -7], .4, .8),
        (0.42, [30, 0, 0], 0, (.08, -.55, .83), ((0, .99, .14), (-1, 0, 0)), (-.1, -.55, .83), [42, 0, 12], [-46, 0, -11], -2.6, -2.2),
        (0.66, [33, 0, 0], 0, (.08, -.62, .78), ((0, .98, .18), (-1, 0, 0)), (-.1, -.62, .78), [44, 0, 12], [-48, 0, -11], -2.8, -2.4),
        (1.00, "guard"),
    ]))
    # Sulco: deitado para a frente, a lâmina arrastando atrás; no fim levanta o corte
    c["fc_sulco"] = (1.10, "once", b([
        (0.00, "guard"),
        (0.18, [32, 40, 0], 20, (.72, -.66, -.22), ((.45, -.55, -.7), (-.2, -.8, .56)), (.1, -.45, .89), [40, 0, 10], [-42, 0, -10], -1.2, -1.8),
        (0.45, [36, 44, 0], 22, (.74, -.64, -.2), ((.48, -.52, -.7), (-.2, -.82, .54)), (.14, -.4, .9), [-38, 0, 10], [40, 0, -10], -2.6, -1.8),
        (0.72, [36, 42, 0], 20, (.72, -.66, -.22), ((.45, -.55, -.7), (-.2, -.8, .56)), (.1, -.45, .89), [42, 0, 10], [-44, 0, -10], -3.4, -1.8),
        (0.88, [6, -26, 0], -14, (-.1, .3, .95), ((-.3, .72, .62), (-.9, -.1, -.4)), (-.5, -.4, .76), [36, 0, 11], [-40, 0, -10], -3.0, .2),
        (1.10, "guard"),
    ]))
    # Última Safra: levanta a foice deitada com as duas mãos e a segura no alto, como quem mostra a colheita
    c["fc_safra"] = (1.20, "once", b([
        (0.00, "guard"),
        (0.30, [-12, 14, 0], 6, (.28, .9, .34), ((-.92, .34, .1), (0, -.25, .97)), (-.3, .88, .36), [10, 0, 9], [-12, 0, -9], .4, .4),
        (0.56, [-18, 0, 0], 0, (.2, .96, .18), ((-.98, .18, 0), (0, -.1, .99)), (-.22, .95, .2), [14, 0, 11], [-16, 0, -11], .6, .9),
        (0.82, [-16, -8, 0], -4, (.2, .95, .22), ((-.97, .2, .1), (0, -.15, .99)), (-.22, .94, .26), [14, 0, 11], [-16, 0, -11], .6, .8),
        (1.20, "guard"),
    ]))
    return c


def voltas(nomes):
    """o mesmo acerto que build_player_espada.write faz nos giros dele, para os daqui"""
    d = json.load(open(bp.BB))
    for a in d["animations"]:
        if a["name"] not in nomes:
            continue
        for an in a["animators"].values():
            if an["name"] != "root":
                continue
            q = [k for k in an["keyframes"] if k["channel"] == "rotation"]
            y = float(q[-2]["data_points"][0]["y"])
            q[-2]["data_points"] = [{"x": "0.0", "y": str(y), "z": "0.0"}, {"x": "0.0", "y": str(y + 360 * round(-y / 360)), "z": "0.0"}]
            for k in q:
                k["interpolation"] = "linear"
    open(bp.BB, "w").write(json.dumps(d, indent=2, ensure_ascii=False) + "\n")


# ---------------- 1ª pessoa ----------------
# Para o dono, o golpe é outro desenho: a lâmina entra por um lado, cruza a tela por baixo e pelo meio e sai pelo outro,
# com o fio à frente. Cada chave diz ONDE NA TELA fica o alto do cabo (tela de 480x270, mira em 240,135) e para onde a arma
# aponta; o giro e a posição do braço saem da conta (a mesma do confere_1a_pessoa). Corpo, quadril e pernas parados.
# (tempo, x, y, distância, inclinação do cabo na tela em graus [+ = cabeça para a direita], quanto aponta para a frente, fio)
# fio: 1 = virado para a esquerda do cabo (corte da direita para a esquerda), -1 = para a direita
import math

import numpy as np

import confere_1a_pessoa as fp
from gen_impacto import IMPACTO, PARADA

# a foice parada em 1ª pessoa (pose "foice" do gen_armas): punho, cabo e fio no referencial da câmera
_G0 = np.array([12.852, -10.224, 17.084])
_H0 = np.array([0.0905, 0.6422, 0.624])
_E0 = np.array([-0.6956, -0.3446, 0.4555])
_CABO = 25.5 * np.linalg.norm(_H0)                # do punho ao alto do cabo
_MA = fp.R(fp.BRACO_ROT)                          # o braço da pose de mão do jogo
_PIV = np.array([-5.0, 22, 0])
_TA = _PIV - _MA @ _PIV + np.array(fp.BRACO_POS, float)
_PUNHO = _MA.T @ (_G0 + fp.CAM - _TA)             # o punho no referencial do braço
_K = fp.FOCO * fp.H

Z = None                                          # a arma parada
ARCO_1P = {
    # 1: da direita para a esquerda
    "fc_c1": [(0, Z), (.20, 478, 92, 23, 34, .34, 1), (.29, 405, 132, 22, 12, .42, 1), (.35, 298, 164, 21, -18, .46, 1),
              (.41, 160, 154, 21, -24, .44, 1), (.50, 20, 156, 22, -36, .40, 1), (.60, -90, 191, 23, -70, .38, 1),
              (.74, 150, 420, 22, -30, .40, 1), (.90, Z)],
    # 2: a volta, da esquerda para a direita
    "fc_c2": [(0, Z), (.10, 110, 400, 22, -45, .40, -1), (.19, -10, 181, 22, -42, .40, -1), (.26, 90, 160, 21, -24, .44, -1),
              (.31, 205, 154, 21, 0, .46, -1), (.38, 330, 144, 21, 22, .44, -1), (.46, 450, 136, 22, 42, .40, -1),
              (.58, 580, 161, 23, 58, .38, -1), (.74, 420, 390, 22, 30, .40, -1), (.92, Z)],
    # final: a ceifada grande, mais perto, de um canto ao outro
    "fc_fin": [(0, Z), (.22, 470, 100, 23, 30, .34, 1), (.40, 520, 130, 23, 48, .32, 1), (.50, 440, 126, 21, 22, .40, 1),
               (.60, 285, 158, 19, -18, .46, 1), (.68, 140, 164, 19, -26, .46, 1), (.78, -20, 166, 20, -42, .42, 1),
               (.96, -110, 240, 22, -72, .40, 1), (1.14, 170, 420, 22, -30, .40, 1), (1.36, Z)],
    # pesado: sobe à direita, desce em gancho pelo meio e puxa para baixo
    "fc_heavy": [(0, Z), (.22, 420, 60, 24, 18, .30, 1), (.38, 390, 6, 24, 4, .34, 1), (.44, 325, 40, 22, -28, .46, 1),
                 (.50, 322, 112, 21, -58, .50, 1), (.60, 322, 184, 20, -68, .48, 1), (.78, 345, 236, 19, -52, .42, 1),
                 (1.00, 430, 300, 20, -20, .40, 1), (1.38, Z)],
    # correndo: arco baixo e comprido
    "fc_run": [(0, Z), (.18, 500, 112, 23, 40, .34, 1), (.28, 430, 126, 21, 16, .42, 1), (.35, 290, 160, 20, -20, .46, 1),
               (.42, 130, 164, 20, -28, .44, 1), (.52, -30, 168, 21, -42, .40, 1), (.66, -100, 230, 22, -72, .38, 1),
               (.86, 170, 420, 22, -30, .40, 1), (1.06, Z)],
    # contra-ataque: meia ceifada rápida
    "fc_dodge": [(0, Z), (.10, 470, 120, 22, 28, .38, 1), (.15, 410, 121, 21, 10, .42, 1), (.20, 298, 164, 21, -18, .46, 1),
                 (.27, 140, 158, 21, -26, .44, 1), (.36, -30, 166, 22, -42, .40, 1), (.50, -80, 240, 23, -70, .38, 1),
                 (.62, 170, 410, 22, -30, .40, 1), (.76, Z)],
    # carregando: a foice enrolada à direita, à vista
    "fc_charge": [(0, 462, 116, 23, 38, .34, 1), (1.0, 474, 108, 23, 42, .34, 1), (2.0, 462, 116, 23, 38, .34, 1)],
    # carregado: vai e volta, duas ceifadas rasteiras
    "fc_charged": [(0, 462, 116, 23, 38, .34, 1), (.20, 505, 135, 22, 44, .36, 1), (.38, 430, 136, 20, 18, .44, 1),
                   (.45, 290, 162, 19, -18, .46, 1), (.53, 120, 166, 19, -28, .44, 1), (.64, -70, 172, 21, -44, .40, 1),
                   (.72, -60, 164, 21, -50, .40, -1), (.80, 95, 162, 20, -22, .44, -1), (.87, 235, 158, 20, 4, .46, -1),
                   (.96, 390, 146, 20, 30, .44, -1), (1.10, 580, 156, 22, 55, .38, -1), (1.34, 420, 390, 22, 30, .40, -1), (1.58, Z)],
    # arremesso e pegada
    "fc_lanca": [(0, Z), (.16, 470, 80, 23, 36, .30, 1), (.24, 488, 74, 23, 40, .30, 1), (.33, 320, 172, 22, -16, .55, 1),
                 (.50, 250, 300, 22, -30, .55, 1), (.80, Z)],
    "fc_pega": [(0, 330, 190, 22, -10, .55, 1), (.14, 400, 170, 22, 14, .45, 1), (.50, Z)],
}


# Cinzas da foice (0.16.5): a arma sempre longe da mira
ARCO_1P.update({
    "fc_hora": [(0, Z), (.18, 440, 70, 23, 24, .32, 1), (.36, 392, 96, 22, -18, .52, 1), (.62, 386, 100, 22, -22, .52, 1), (.90, Z)],
    "fc_finca": [(0, Z), (.22, 402, 54, 24, 6, .30, 1), (.42, 392, 176, 22, 4, .30, 1), (.66, 392, 190, 22, 2, .30, 1), (1.00, Z)],
    "fc_sulco": [(0, Z), (.18, 426, 214, 22, 62, .52, -1), (.72, 432, 218, 22, 66, .52, -1), (.88, 426, 128, 23, 20, .40, 1), (1.10, Z)],
    "fc_safra": [(0, Z), (.30, 392, 58, 24, -58, .24, 1), (.56, 370, 42, 25, -70, .22, 1), (.82, 372, 46, 25, -68, .22, 1), (1.20, Z)],
})


def _quat(B):
    w = math.sqrt(max(0, 1 + B[0, 0] + B[1, 1] + B[2, 2])) / 2
    x = math.sqrt(max(0, 1 + B[0, 0] - B[1, 1] - B[2, 2])) / 2
    y = math.sqrt(max(0, 1 - B[0, 0] + B[1, 1] - B[2, 2])) / 2
    z = math.sqrt(max(0, 1 - B[0, 0] - B[1, 1] + B[2, 2])) / 2
    return np.array([w, math.copysign(x, B[2, 1] - B[1, 2]), math.copysign(y, B[0, 2] - B[2, 0]), math.copysign(z, B[1, 0] - B[0, 1])])


def _matriz(q):
    w, x, y, z = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def _base(h, e):
    h = h / np.linalg.norm(h)
    e = e - h * (e @ h)
    e = e / np.linalg.norm(e)
    return np.column_stack([h, e, np.cross(h, e)])


_B0 = _base(_H0, _E0)
_REPOUSO = (_G0 + _H0 / np.linalg.norm(_H0) * _CABO, _quat(np.eye(3)))


def _chave(k):
    """chave -> (alto do cabo na câmera, giro a partir da arma parada)"""
    if k[1] is Z:
        return _REPOUSO
    _, sx, sy, d, ang, frente, fio = k
    alto = np.array([(sx - fp.W / 2) * d / _K, (fp.H / 2 - sy) * d / _K, d])
    s, c = math.sin(math.radians(ang)), math.cos(math.radians(ang))
    r = math.sqrt(1 - frente * frente)
    h = np.array([s * r, c * r, frente])
    e = np.array([-c, s, 0]) * fio
    return alto, _quat(_base(h, e) @ _B0.T)


def _pose(chaves, t):
    """(alto do cabo, giro) no instante t: curva suave pelas chaves"""
    ts = [k[0] for k in chaves]
    P = [_chave(k) for k in chaves]
    i = max(0, min(len(ts) - 2, sum(1 for x in ts[1:-1] if x <= t)))
    f = max(0.0, min(1.0, (t - ts[i]) / ((ts[i + 1] - ts[i]) or 1)))
    (a, qa), (b_, qb) = P[i], P[i + 1]
    d = ts[i + 1] - ts[i]

    def tang(j):
        a_, c_ = max(0, j - 1), min(len(ts) - 1, j + 1)
        return (P[c_][0] - P[a_][0]) / ((ts[c_] - ts[a_]) or 1) if 0 < j < len(ts) - 1 else np.zeros(3)
    f2, f3 = f * f, f * f * f
    alto = (2 * f3 - 3 * f2 + 1) * a + (f3 - 2 * f2 + f) * d * tang(i) + (-2 * f3 + 3 * f2) * b_ + (f3 - f2) * d * tang(i + 1)
    if qa @ qb < 0:
        qb = -qb
    q = qa * (1 - f) + qb * f
    return alto, q / np.linalg.norm(q)


def _braco(alto, q, antes):
    """rotação e posição a somar ao braço; dos dois jeitos de escrever o giro, o mais perto do quadro anterior"""
    D = _matriz(q)
    h = D @ _H0 / np.linalg.norm(_H0)
    M = D @ _MA
    T = alto - h * _CABO + fp.CAM - M @ _PUNHO
    pos = T - _PIV + M @ _PIV - np.array(fp.BRACO_POS, float)
    ry = math.asin(max(-1, min(1, -M[2, 0])))
    rx, rz = math.atan2(M[2, 1], M[2, 2]), math.atan2(M[1, 0], M[0, 0])
    opcoes = []
    for a, b_, c in ((rx, ry, rz), (rx + math.pi, math.pi - ry, rz + math.pi)):
        rot = np.array([-math.degrees(a), math.degrees(b_), -math.degrees(c)]) - np.array(fp.BRACO_ROT, float)
        rot += 360 * np.round((antes - rot) / 360)
        opcoes.append(rot)
    rot = min(opcoes, key=lambda r: np.abs(r - antes).sum())
    return rot, pos


def quadros_1p(golpe, tempos):
    """{tempo do clipe: (rotação, posição)} do braço em 1ª pessoa, na ordem, para o giro não saltar"""
    out, antes = {}, np.zeros(3)
    for t in tempos:
        rot, pos = _braco(*_pose(ARCO_1P[golpe], t), antes)
        antes = rot
        out[t] = (rot, pos)
    return out


def _no_golpe(golpe, s):
    """o clipe `_hit` começa no impacto, fica parado PARADA ticks e termina o corte (gen_impacto.cria)"""
    ti, H = IMPACTO[golpe] / 20, PARADA[golpe] / 20
    return ti if s <= H else ti + (s - H) * .92


def primeira_pessoa(A):
    """A = animações do arquivo final: cada canal dos golpes vira 'em 1ª pessoa ? o arco da tela : o movimento do corpo'"""
    for chave, anim in A.items():
        nome = chave.split(".")[-1]
        golpe = nome.replace("_hit", "")
        if golpe not in ARCO_1P:
            continue
        ossos = anim["bones"]
        giro = ossos["rightArm"]["rotation"]
        L = max(map(float, giro))
        # o arco tem os instantes dele: o braço ganha quadros a cada 0,025 s, com o movimento de 3ª pessoa igual
        ts = sorted({float(t) for t in giro} | {round(i * .025, 3) for i in range(int(L / .025) + 1)})
        tres = ossos["rightArm"].get("position")
        # lista simples, que já é linear: quadro linear só com "post" faz o jogo tomar o "pre" que falta como zero, e o braço
        # caía e voltava a cada quadro (a foice piscava na 0.16.2)
        ossos["rightArm"]["rotation"] = {str(t): [round(float(x), 2) for x in ae.track(giro, t)] for t in ts}
        ossos["rightArm"]["position"] = {str(t): [round(float(x), 2) for x in ae.track(tres, t)] if tres else [0.0, 0.0, 0.0] for t in ts}
        fim = ARCO_1P[golpe][-1][0]
        fonte = [min(fim, _no_golpe(golpe, t) if nome.endswith("_hit") else t) for t in ts]
        q = quadros_1p(golpe, sorted(set(fonte)))
        for osso, canais in ossos.items():
            for canal, trilha in canais.items():
                # as pernas ficam em números: não aparecem em 1ª pessoa, e gen_armaduras.py as lê para a versão de vestido
                if canal == "scale" or osso in ("rightLeg", "leftLeg") or not isinstance(trilha, dict):
                    continue
                for t, v_ in trilha.items():
                    vista = [0.0, 0.0, 0.0]
                    if osso == "rightArm":
                        rot, pos = q[min(q, key=lambda x: abs(x - (min(fim, _no_golpe(golpe, float(t))) if nome.endswith("_hit") else min(fim, float(t)))))]
                        vista = [round(float(x), 2) for x in (rot if canal == "rotation" else pos)]

                    def troca(v, vista=vista):
                        return [f"v.is_first_person ? {a} : ({float(b_)})" for a, b_ in zip(vista, v)]
                    trilha[t] = {k: troca(w) if k in ("pre", "post") else w for k, w in v_.items()} if isinstance(v_, dict) else troca(v_)


def main():
    base = json.load(open(bp.W + "/art/blockbench/player_anims_machado.bbmodel"))
    bp.BB = f"{bp.W}/art/blockbench/player_anims_foice.bbmodel"
    open(bp.BB, "w").write(json.dumps({**base, "name": "player_anims_foice", "animations": []}))
    has.guarda("fc")
    c = golpes(bp.build, CARGA)
    bp.NAMES = tuple(c)
    bp.write(c)
    bp.denso = lambda quadros, osso, L: quadros
    d = lancamento(bp.build)
    bp.NAMES = tuple(d)
    bp.write(d)
    e = cinzas(bp.build)
    bp.NAMES = tuple(e)
    bp.write(e)
    voltas(GIROS)
    print(json.dumps({k: v[0] for k, v in {**c, **d, **e}.items()}))


if __name__ == "__main__":
    main()
