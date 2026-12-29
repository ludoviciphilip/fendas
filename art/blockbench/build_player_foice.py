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
# Para o dono, o golpe é outro desenho, feito para a mira: corpo, quadril e pernas parados, e o braço leva a foice num arco
# pela parte de BAIXO da tela. Tempo (s) -> (x, y da posição do braço; giro x; giro y). Zero = a arma parada.
# x negativo leva para a esquerda, y negativo para baixo.
_DIR = (4, 1, 0, -12)        # enrolado à direita
_PASSA = (-6, -12, 8, 4)     # cruzando por baixo da mira
_ESQ = (-13, -10, 10, 10)    # fim do arco, à esquerda
Z = (0, 0, 0, 0)
_VOLTA = (3, -13, 6, -6)      # volta por baixo: primeiro vai para a direita, só depois sobe
ARCO_1P = {
    "fc_c1": [(0, Z), (.22, _DIR), (.39, _PASSA), (.52, _ESQ), (.66, _ESQ), (.78, _VOLTA), (.90, Z)],
    "fc_c2": [(0, _ESQ), (.20, _ESQ), (.40, _PASSA), (.54, _DIR), (.68, _DIR), (.92, Z)],
    "fc_fin": [(0, Z), (.22, _DIR), (.40, _PASSA), (.48, _ESQ), (.54, (4, -12, 8, -8)), (.65, _PASSA), (.75, _ESQ), (1.00, _ESQ), (1.18, _VOLTA), (1.36, Z)],
    "fc_heavy": [(0, Z), (.40, (5, 4, -8, -10)), (.57, (-3, -11, 14, 0)), (.68, (-3, -15, 16, 0)), (1.04, (4, -10, 4, -6)), (1.38, Z)],
    "fc_run": [(0, _DIR), (.20, _DIR), (.37, _PASSA), (.50, _ESQ), (.72, _ESQ), (.90, _VOLTA), (1.06, Z)],
    "fc_dodge": [(0, _DIR), (.12, _DIR), (.22, _PASSA), (.34, _ESQ), (.50, _ESQ), (.64, _VOLTA), (.76, Z)],
    "fc_charged": [(0, _DIR), (.14, _DIR), (.30, _PASSA), (.38, _ESQ), (.46, (3, -14, 8, -8)), (.54, _PASSA), (.62, _ESQ), (.70, _PASSA), (.82, _ESQ), (1.14, _ESQ), (1.36, _VOLTA), (1.58, Z)],
    "fc_lanca": [(0, Z), (.24, (5, 4, -6, -12)), (.33, (-2, -9, 10, 0)), (.50, (-2, -12, 10, 0)), (.80, Z)],
    "fc_pega": [(0, (-2, -9, 8, 0)), (.14, (4, -3, 0, -8)), (.50, Z)],
}


def _linha(pts, t):
    if t <= pts[0][0]:
        return pts[0][1]
    for (a, va), (b_, vb) in zip(pts, pts[1:]):
        if a <= t <= b_:
            k = (t - a) / ((b_ - a) or 1)
            return tuple(x + (y - x) * k for x, y in zip(va, vb))
    return pts[-1][1]


def primeira_pessoa(A):
    """A = animações do arquivo final: cada canal dos golpes vira 'em 1ª pessoa ? o arco de baixo : o movimento do corpo'"""
    for chave, anim in A.items():
        nome = chave.split(".")[-1]
        golpe = nome.replace("_hit", "")
        if golpe not in ARCO_1P:
            continue
        ossos = anim["bones"]
        giro = ossos["rightArm"]["rotation"]
        # o arco de baixo tem os instantes dele: o braço ganha quadros a cada 0,04 s, com o movimento de 3ª pessoa igual
        L = max(map(float, giro))
        ts = sorted({float(t) for t in giro} | {round(i * .04, 3) for i in range(int(L / .04) + 1)} | {t for t, _ in ARCO_1P[golpe] if t <= L})
        ossos["rightArm"]["rotation"] = {str(float(t)): {"post": [round(float(x), 2) for x in ae.track(giro, t)], "lerp_mode": "linear"} for t in ts}
        ossos["rightArm"]["position"] = {str(float(t)): [0.0, 0.0, 0.0] for t in ts}
        for osso, canais in ossos.items():
            for canal, trilha in canais.items():
                # as pernas ficam em números: não aparecem em 1ª pessoa, e gen_armaduras.py as lê para a versão de vestido
                if canal == "scale" or osso in ("rightLeg", "leftLeg") or not isinstance(trilha, dict):
                    continue
                for t, q in trilha.items():
                    x, y, rx, ry = _linha(ARCO_1P[golpe], float(t))
                    fp = [0.0, 0.0, 0.0]
                    if osso == "rightArm":
                        fp = [round(x, 2), round(y, 2), 0.0] if canal == "position" else [round(rx, 2), round(ry, 2), 0.0]

                    def troca(v, fp=fp):
                        return [f"v.is_first_person ? {a} : ({float(b_)})" for a, b_ in zip(fp, v)]
                    trilha[t] = {k: troca(w) if k in ("pre", "post") else w for k, w in q.items()} if isinstance(q, dict) else troca(q)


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
    voltas(GIROS)
    print(json.dumps({k: v[0] for k, v in {**c, **d}.items()}))


if __name__ == "__main__":
    main()
