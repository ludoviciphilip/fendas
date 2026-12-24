"""Couro, corte feminino (andarilha): o mesmo capuz; espartilho de couro atado com cordão, gola de pele baixa, uma ombreira só de pele,
capelet num ombro, abas pontudas nos quadris e botas altas justas com cano de pele. Aqui também ficam os ajudantes dos sete cortes comuns."""
from kit import *
import couro as orig
from couro import pernas, tira, trapo


def elmo_de(A, mod):
    """o elmo é o mesmo do conjunto: modela o original à parte e fica só com as caixas do elmo"""
    T = Armadura(A.nome); mod.monta(T)
    A.cubos += [c for c in T.cubos if c["peca"] == "elmo"]


def talhe(base, y1, cintura=16.0, alto=4.0, corte=5.0, fora="17100c", debrum=None):
    """cintura marcada: na frente e atrás os flancos viram roupa escura, num arco em volta de `cintura` (o tronco da skin não afina);
    `y1` = topo da caixa"""
    c, d = hexc(fora), hexc(debrum) if debrum else None

    def p(f, u, v, W, H):
        aperto = max(0.0, 1 - ((y1 - (v + .5) / PPU - cintura) / alto) ** 2)
        if f in ("north", "south"):
            meia = (W - 1) / 2 - aperto * corte
            m = abs(u - (W - 1) / 2)
            if m > meia: return tom(c, .07) if m < meia + 1 else c
            if d and aperto > 0 and m > meia - 1: return d
        elif f in ("east", "west") and aperto > .3: return c
        return base(f, u, v, W, H)
    return p


def bico(base, fundo=None, curva=1.0):
    """barra em ponta: corta os dois cantos de baixo em diagonal (só nas faces largas)"""
    def p(f, u, v, W, H):
        if f == "down": return None
        if f != "up":
            k = fundo if fundo is not None else H // 2
            m = abs(u - (W - 1) / 2) / max(1, (W - 1) / 2)
            if v >= H - k * m ** curva: return None
        return base(f, u, v, W, H)
    return p


def monta(A):
    c, p = A.caixa, A.par
    cm, ce, cc, pele, roupa = couro(orig.M), couro(orig.ME), couro(orig.MC), couro(orig.TAN), pano(orig.PANO, 5)
    elmo_de(A, orig)
    # ---- espartilho: forro, corpete atado com cordão em X, busto em duas peças e gola de pele baixa
    CORDAO = ["ee.......ee", "ee..t.t..ee", "ee...t...ee", "ee..t.t..ee", "ee.......ee", "ee..t.t..ee", "ee...t...ee", "ee..t.t..ee", "ee.......ee"]
    esp = desenho(CORDAO, {"t": "d0aa74", "e": "3a291c"}, base=liso("6e5236", False))
    c("peito", "body", (-4.3, 13.1, -2.35), (4.3, 24.15, 2.35), roupa)
    c("peito", "body", (-4.42, 13.3, -2.75), (4.42, 20.4, 2.7), talhe(por(cc, north=esp), 20.4, 16.0, 4.6, 5, "0e0a08", orig.TAN))
    p("peito", "body", (-4.15, 18.7, -3.55), (-.35, 21.5, -2.6), bico(couro(orig.MC, "8a6a45"), 2))     # busto moldado
    c("peito", "body", (-.35, 18.9, -3.2), (.35, 22.4, -2.55), couro(orig.TIRA))
    c("peito", "body", (-3.4, 23.2, -2.9), (3.4, 24.45, 2.95), ce)                                        # gola
    p("peito", "body", (-4.45, 22.2, -3.3), (-1.2, 24.3, -2.6), trapo(pele, None, 3, 3, 2), [0, 0, -12], [-2.8, 23.4, -3])
    c("peito", "body", (-4.55, 14.9, -3.0), (4.55, 15.75, 2.95), tira(1))                                  # cinto duplo na cintura
    c("peito", "body", (-4.52, 13.85, -3.05), (4.52, 14.5, 3.0), tira(9), [0, 0, 4], [0, 14.2, 0])
    fivela = desenho(["aaaa", "a..a", "aaaa"], {"a": orig.AP}, base=couro(orig.TIRA))
    c("peito", "body", (-1.0, 14.55, -3.45), (1.0, 16.1, -2.9), fivela)
    # ---- capelet: só o ombro direito tem pele em camadas; o esquerdo, uma alça de couro
    c("peito", "rightArm", (-9.05, 22.1, -2.8), (-4.3, 24.75, 2.8), pele)
    c("peito", "rightArm", (-9.25, 20.3, -2.95), (-4.2, 22.3, 2.95), trapo(cc, orig.ME, 2, 5, 2, 1))
    c("peito", "rightArm", (-8.4, 24.75, -2.1), (-4.85, 25.45, 2.1), cc)
    c("peito", "leftArm", (3.7, 22.7, -2.55), (8.45, 24.5, 2.55), cm)
    c("peito", "leftArm", (3.65, 22.0, -2.65), (8.55, 22.85, 2.65), tira(1))
    # ---- mangas justas e braçadeira comprida atada
    p("peito", "rightArm", (-8.25, 16.9, -2.3), (-3.7, 24.2, 2.3), cm)
    p("peito", "rightArm", (-8.45, 16.7, -2.45), (-3.65, 17.7, 2.45), trapo(pele, None, 1, 4, 2))
    p("peito", "rightArm", (-8.35, 12.9, -2.4), (-3.68, 16.9, 2.4), desenho(["......", "......", "kkkkkk", "......", "......", "kkkkkk", "......", "......"], {"k": "1c140f"}, base=cc))
    p("peito", "rightArm", (-8.3, 11.55, -2.35), (-3.75, 13.0, 2.35), ce)
    # ---- capa de um ombro, estreita, acabando em duas pontas; correia atravessada segura nela
    capa = couro("4b3725")
    c("peito", "capa", (-4.6, 13.4, 3.15), (2.6, 23.9, 3.6), capa)
    c("peito", "capa", (-4.75, 7.6, 3.2), (-1.3, 13.6, 3.55), bico(capa, 6, .8))
    c("peito", "capa", (-1.1, 9.8, 3.25), (2.4, 13.6, 3.62), bico(capa, 5, .8))
    c("peito", "capa", (-4.7, 21.2, 3.6), (3.4, 24.1, 4.1), bico(pele, 4))
    c("peito", "body", (-.55, 15.6, -3.75), (.55, 24.2, -3.4), couro(orig.TIRA, orig.TACHA), [0, 0, 40], [0, 20, -3.6])
    # ---- calça: cintura, faixa de quadril e abas em ponta que abrem para os lados
    c("calca", "body", (-4.3, 11.6, -2.35), (4.3, 14.0, 2.35), roupa)
    pernas(c, "calca", (-4.2, 6, -2.3), (.32, 12.1, 2.3), roupa)
    pernas(c, "calca", (-4.15, .4, -2.25), (.3, 6, 2.25), roupa)
    c("calca", "body", (-4.85, 11.7, -2.8), (4.85, 13.15, 2.8), tira(1))
    p("calca", "saia_r", (-5.4, 6.6, -3.0), (-4.5, 12.9, 3.0), bico(trapo(cc, orig.TAN, 0, 2, 2), 4), [0, 0, -23], [-4.5, 12.9, 0])
    p("calca", "saia_r", (-5.6, 9.2, -3.25), (-4.6, 13.3, 3.25), bico(trapo(pele, None, 0, 6), 3), [0, 0, -30], [-4.6, 13.2, 0])
    p("calca", "saia_r", (-5.6, 7.6, -3.2), (-2.1, 12.75, -2.6), bico(trapo(cm, orig.TAN, 0, 4), 6), [-4, 0, -17], [-3.6, 12.75, -2.8])
    p("calca", "saia_r", (-5.5, 6.2, 2.55), (-.8, 12.8, 3.1), bico(trapo(cm, orig.TAN, 0, 9), 7), [5, 0, -13], [-3, 12.8, 2.8])
    p("calca", "rightLeg", (-4.4, 8.2, -2.5), (.0, 8.95, 2.5), tira(9))
    # ---- botas altas justas, cano de pele virado em bico, salto
    pernas(c, "bota", (-4.25, -.08, -2.35), (.36, 5.6, 2.35), pano("1d1712", 5))
    p("bota", "rightLeg", (-4.35, .1, -2.5), (-.35, 6.6, 2.5), cm)
    p("bota", "rightLeg", (-4.6, 5.8, -2.75), (-.2, 7.7, 2.75), trapo(pele, None, 2, 13, 2))
    p("bota", "rightLeg", (-3.7, 6.4, -3.05), (-1.0, 9.0, -2.55), bico(couro("66492f"), 2))
    for y in (1.9, 3.5):
        p("bota", "rightLeg", (-4.45, y, -2.62), (-.28, y + .6, 2.62), tira(9))
    p("bota", "rightLeg", (-4.2, -.05, -3.65), (-.7, 1.3, -2.4), cc)
    p("bota", "rightLeg", (-4.45, -.02, 1.3), (-.4, 1.0, 2.8), ce)
