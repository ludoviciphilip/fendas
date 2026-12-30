"""Armas a vapor (0.16.9): clipes do corpo -> art/blockbench/player_anims_vapor.bbmodel.
Cada clipe começa e termina na mira; as durações são as do contrato das regras. Em 1ª pessoa o corpo fica parado
(`primeira_pessoa`): quem faz o gesto é o próprio modelo (art/armas/vapor_jogo.py).
Rodar: /usr/bin/python3 art/blockbench/build_player_vapor.py"""
import json
import build_player_artes as art
import build_player_distancia as dst
import build_player_machado as mac
from build_player_machado import bp

D = dst.D
# nome: duração (a mesma em weapon_moves.py)
DURA = {"vd_bs_tiro": .35, "vd_bs_recarga": 2.5, "vd_rv_tiro": .5, "vd_rv_descarga": 1.0, "vd_rv_recarga": 3.0,
        "vd_ar_tiro": .6, "vd_ar_recarga": 6.0, "vd_mo_tiro": .7, "vd_mo_recarga": 3.5}
# recargas andando: as pernas ficam com a caminhada
SEM_PERNAS = ("vd_bs_recarga", "vd_rv_recarga", "vd_ar_recarga", "vd_mo_recarga")

BASE_G = ([2, 34, 0], 10, (-.12, -.16, .98), ((-.05, .02, 1), D), (.36, -.1, .93))
BASE_P = ([0, -26, 0], -8, (.02, 0, 1), ((0, .02, 1), D), (-.2, -.95, .15))


def g(t, tronco, quadril, braco, lamina, esq, z=0, y=0, pd=(22, 0, 6), pe=(-24, 0, -6)):
    return (t, tronco, quadril, braco, lamina, esq, list(pd), list(pe), z, y)


def longas(b):
    """besta, arpão e morteiro (duas mãos, postura `g`)"""
    c = {}
    mira = lambda t: g(t, *BASE_G)
    perto = ((-.34, .30, .89), D)   # a arma deitada atravessada na frente do peito
    # besta: tranco curto, seis seguidos sem sair da mira
    c["vd_bs_tiro"] = b([mira(0.00),
        g(0.05, [-5, 37, 0], 11, (-.1, -.08, .98), ((-.05, .16, .98), D), (.34, -.02, .94), .5),
        g(0.14, [-2, 35, 0], 10, (-.11, -.12, .98), ((-.05, .08, 1), D), (.35, -.06, .93), .3),
        (0.35, "guard")])
    # manivela: a arma desce atravessada e a esquerda roda três voltas junto da roda
    voltas = []
    for i in range(12):
        t = .5 + i * .14
        dx, dy = ((0, .16), (.14, 0), (0, -.16), (-.14, 0))[i % 4]
        voltas.append(g(round(t, 2), [14, 22 + dy * 14, 0], 7, (.02, -.55, .83), perto, (.55 + dx, -.45 + dy, .70), 0, -.5))
    c["vd_bs_recarga"] = b([(0.00, "guard"), g(0.30, [12, 20, 0], 6, (.04, -.52, .85), perto, (.55, -.45, .70), 0, -.4),
        *voltas, g(2.25, [8, 28, 0], 9, (-.06, -.3, .95), ((-.1, .2, .97), D), (.4, -.2, .9)), (2.50, "guard")])
    # arpão: a válvula solta e o corpo vai para trás com o cano
    c["vd_ar_tiro"] = b([mira(0.00),
        g(0.06, [-16, 46, 0], 16, (.0, .16, .97), ((0, .46, .89), D), (.24, .24, .94), 2.4),
        g(0.16, [-12, 44, 0], 15, (-.02, .10, .98), ((-.02, .36, .93), D), (.28, .16, .94), 2.2, -.4),
        g(0.34, [6, 36, 0], 11, (-.1, -.2, .97), ((-.05, -.06, 1), D), (.36, -.16, .92), .8, -.6),
        (0.60, "guard")])
    # seis segundos: baixa o cano, abre a válvula (vapor), espera a caldeira e recolhe
    baixo = lambda t, esq, y=-.6, tr=12: g(t, [tr, 20, 0], 6, (.08, -.66, .74), ((-.16, .34, .93), D), esq, 0, y)
    c["vd_ar_recarga"] = b([(0.00, "guard"), baixo(.45, (.36, -.34, .87)),
        baixo(1.0, (.56, -.04, .83)), baixo(1.35, (.44, .10, .89), -.8, 14), baixo(1.7, (.58, -.08, .81)), baixo(2.05, (.44, .10, .89), -.8, 14),
        baixo(2.6, (-.05, -.97, .2), -.4, 8), baixo(3.6, (-.05, -.97, .2), -.6, 10), baixo(4.4, (-.05, -.97, .2), -.4, 8),
        baixo(4.9, (.36, -.55, .75)), baixo(5.3, (.50, -.30, .81), -.8, 14),
        g(5.7, [4, 30, 0], 10, (-.08, -.3, .95), ((-.1, .12, .99), D), (.36, -.18, .92)), (6.00, "guard")])
    # morteiro: coice de arrancar o pé do chão
    c["vd_mo_tiro"] = b([mira(0.00),
        g(0.07, [-30, 56, 0], 22, (.12, .38, .91), ((.05, .78, .62), D), (.08, .46, .88), 3.6, .3, (18, 0, 8), (-50, 0, -8)),
        g(0.20, [-22, 52, 0], 20, (.14, .30, .94), ((.05, .70, .70), D), (-.2, .40, .89), 4.2, -.9, (34, 0, 9), (-48, 0, -9)),
        g(0.44, [12, 40, 0], 13, (.06, -.42, .90), ((-.08, -.08, .99), D), (.32, -.40, .86), 2.2, -1.6, (34, 0, 8), (-36, 0, -8)),
        (0.70, "guard")])
    # quebra a culatra, pega a granada no cinto, enfia, fecha com um tranco
    quebra = ((-.28, .10, .95), D)
    aberto = lambda t, esq, y=-.6: g(t, [14, 24, 0], 8, (.0, -.5, .86), quebra, esq, 0, y)
    c["vd_mo_recarga"] = b([(0.00, "guard"), aberto(.45, (.36, -.3, .88)), aberto(.9, (.42, -.1, .9)),
        aberto(1.35, (-.1, -.98, .15), -.9), aberto(1.75, (-.1, -.96, .25), -1.0), aberto(2.25, (.38, .22, .9)), aberto(2.6, (.48, -.3, .82), -1.0),
        g(2.95, [-6, 34, 0], 10, (-.08, .02, 1), ((-.05, .5, .87), D), (.36, .08, .93), .6),
        g(3.15, [6, 34, 0], 10, (-.12, -.22, .97), ((-.05, -.04, 1), D), (.36, -.16, .92)), (3.50, "guard")])
    return c


def curtas(b):
    """revólver (uma mão, postura `p`)"""
    c = {}
    P = lambda t, tronco, quadril, braco, lamina, esq, z=0, y=0: (t, tronco, quadril, braco, lamina, esq, [14, 0, 4], [-14, 0, -4], z, y)
    mira = lambda t: P(t, *BASE_P)
    coice = lambda t, i=0: P(t, [-9, -16, 0], -5, (.1, .40, .91), ((.04, .93, .36), D), (-.4, -.88, .0), 1.3)
    volta = lambda t: P(t, [0, -24, 0], -7, (.04, .08, 1), ((0, .2, .98), D), (-.25, -.93, .15), .5)
    c["vd_rv_tiro"] = b([mira(0.00), coice(.05), P(.14, [-6, -18, 0], -5, (.08, .32, .94), ((.03, .75, .66), D), (-.35, -.9, .05), 1.0),
        volta(.28), (0.50, "guard")])
    # descarrega: o braço estica, a outra mão bate o cão, seis trancos
    quadros = [mira(0.00)]
    for i in range(6):
        t = .03 + i * .11
        quadros += [P(round(t, 2), [-7, -30 + 3 * (i % 2), 0], -9, (-.02, .24 + .02 * i, .97), ((0, .72, .70), D), (.55, -.05, .83), 1.2 + .12 * i),
                    P(round(t + .05, 2), [-2, -28, 0], -8, (.0, .08 + .02 * i, 1), ((0, .3, .95), D), (.66, -.22, .72), 1.0)]
    c["vd_rv_descarga"] = b(quadros + [P(.8, [-10, -18, 0], -5, (.12, .45, .88), ((.04, .93, .36), D), (-.3, -.93, .1), 1.6), (1.0, "guard")])
    # três segundos: arma junto do peito de cano para cima, tambor aberto, seis balas e o giro
    perto = ((-.34, .76, .55), D)
    carrega = lambda t, esq, y=-.4: P(t, [12, -6, 0], -2, (.04, -.46, .89), perto, esq, 0, y)
    quadros = [(0.00, "guard"), carrega(.35, (.40, -.45, .80))]
    for i in range(6):
        t = .55 + i * .3
        quadros += [carrega(round(t, 2), (.10, -.93, .35)), carrega(round(t + .17, 2), (.55, -.20, .81), -.5)]
    c["vd_rv_recarga"] = b(quadros + [carrega(2.45, (.62, -.3, .72)), P(2.7, [2, -20, 0], -6, (.04, -.05, 1), ((0, .5, .87), D), (-.25, -.95, .15)), (3.0, "guard")])
    return c


def clipes():
    bp.denso = lambda quadros, osso, L: quadros
    c = {}
    for pf, faz in (("g", longas), ("p", curtas)):
        bp.GUARD = {**mac.pose(dst.POSTURAS[pf]["mira"]), **art.ZERO}
        for n, q in faz(bp.build).items():
            assert abs(q[-1][0] - DURA[n]) < .001, (n, q[-1][0])
            c[n] = (DURA[n], "once", q)
    return c


NOMES = tuple(DURA)


def primeira_pessoa(anims):
    """corpo parado em 1ª pessoa (depois do bb_player_anims; assa_formulas.py transforma em quadros simples no fim)"""
    fp = lambda v: [f"v.is_first_person ? 0.0 : ({x})" if x not in (0, 0.0) else 0.0 for x in v]
    for n in NOMES:
        ossos = anims[f"animation.fendas.{n}"]["bones"]
        if n in SEM_PERNAS:
            for o in ("rightLeg", "leftLeg"): ossos.pop(o, None)
        for canais in ossos.values():
            for c, q in canais.items():
                canais[c] = fp(q) if isinstance(q, list) else {t: ({k: fp(x) if k in ("pre", "post") else x for k, x in v.items()} if isinstance(v, dict) else fp(v)) for t, v in q.items()}


def main():
    base = json.load(open(bp.W + "/art/blockbench/player_anims_machado.bbmodel"))
    bp.BB = bp.W + "/art/blockbench/player_anims_vapor.bbmodel"
    open(bp.BB, "w").write(json.dumps({**base, "name": "player_anims_vapor", "animations": []}))
    c = clipes()
    bp.NAMES = tuple(c)
    bp.write(c)
    print(", ".join(f"{k} {v[0]}" for k, v in c.items()))


if __name__ == "__main__":
    main()
