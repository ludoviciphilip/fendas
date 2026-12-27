"""Folhas de revisão do laboratório.
    /usr/bin/python3 art/vilas/laboratorio_previas.py pasta prefixo quais...
quais: silhueta conceito vistas interiores jogador"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import laboratorio as C
import alq_previas as P
import vila_kit
from estr_comum import PREV

vila_kit.TINT["leaves"] = (50, 72, 52)          # prévia: folha de abeto é escura no jogo
CONCEITO = Path("/mnt/jogos/fendas-trabalho/tmp_exp/concept/laboratorio.png")
ALVO = (34, 22, 34)
CAM = (-6, 33, 195, 36)         # yaw, pitch, distância, abertura: o ângulo do desenho
G, Y = C.G, C.P
FUNDO = (58, 68, 82)


def main(pasta, pre, quais):
    pasta = Path(pasta)
    c = C.montar()
    cheia = P.Cena(c)
    W = c.g.size[0]
    for (u, y, v), _ in C.luzes_cristais(c):          # simula as fendas:luz dos feixes (marcos "luzes_cristais")
        for a in range(-7, 8):
            for b in range(-7, 8):
                for d in range(-7, 8):
                    x, yy, z = W - 1 - (u + a), y + b, v + d
                    if 0 <= x < W and 0 <= yy < cheia.luz.shape[1] and 0 <= z < cheia.luz.shape[2]:
                        cheia.luz[x, yy, z] = max(cheia.luz[x, yy, z], 14 - (abs(a) + abs(b) + abs(d)))
    olho = P.orbita(ALVO, *CAM[:3])
    if "silhueta" in quais:
        alvo = Image.open(CONCEITO).convert("L").convert("RGB").resize((760, 424))
        chapa = np.asarray(cheia.quadro(olho, ALVO, CAM[3], 760, 424, fundo=(255, 0, 255))).astype(int)
        fora = np.abs(chapa - np.array((255, 0, 255))).sum(-1) < 12
        sil = Image.fromarray(np.where(fora[..., None], 200, 30).astype(np.uint8).repeat(3, -1))
        cinza = cheia.quadro(olho, ALVO, CAM[3], 760, 424, fundo=(150, 150, 150)).convert("L").convert("RGB")
        P.folha(pasta / f"{pre}lab_silhueta.png", [("desenho em cinza | silhueta", [alvo, sil]),
                                                   ("desenho | construcao em cinza", [alvo, cinza])])
    if "conceito" in quais:
        alvo = Image.open(CONCEITO).convert("RGB").resize((1376, 768))
        noite = cheia.quadro(olho, ALVO, CAM[3], 1376, 768, noite=True, fundo=FUNDO)
        dia = cheia.quadro(olho, ALVO, CAM[3], 1376, 768)
        P.folha(pasta / f"{pre}lab_conceito.png", [("DESENHO", [alvo]), ("CONSTRUCAO (noite)", [noite])], larg=1100)
        P.folha(pasta / f"{pre}lab_dia.png", [("CONSTRUCAO (dia)", [dia])], larg=1376)
    if "vistas" in quais:
        def v(yaw, pitch=22, dist=150):
            return cheia.quadro(P.orbita(ALVO, yaw, pitch, dist), ALVO, 36, 760, 520)
        topo = cheia.quadro((34.01, 190, 33.8), (34, 6, 34), 26, 760, 740)
        P.folha(pasta / f"{pre}lab_vistas.png", [("frente baixa | costas", [v(0, 8), v(180)]),
                                                 ("lado esquerdo | lado direito", [v(90), v(-90)]),
                                                 ("de cima (frente embaixo) | 3/4 da direita", [topo, v(-40, 30).resize((760, 740))])])
    if "interiores" in quais:
        def corte(filtro, alvo, yaw, pitch, dist, fov=40):
            return P.Cena(c, filtro).quadro(P.orbita(alvo, yaw, pitch, dist), alvo, fov, 760, 560, fundo=FUNDO)
        casa = lambda u, v: 5 <= u <= 27 and 43 <= v <= 57
        terreo = corte(lambda u, y, v: casa(u, v) and Y <= y <= Y + 4, (16, Y, 50), 0, 62, 40)
        cima = corte(lambda u, y, v: 5 <= u <= 15 and 43 <= v <= 55 and Y + 6 <= y <= Y + 9, (10, Y + 6, 49), 0, 62, 24)
        casinha = corte(lambda u, y, v: 56 <= u <= 67 and 19 <= v <= 31 and Y <= y <= Y + 4, (61.5, Y, 25), 0, 64, 24)
        piso = corte(lambda u, y, v: 14 <= u <= 56 and 0 <= v <= 56 and y <= Y - 2, (35, G, 26), 0, 68, 84)
        P.folha(pasta / f"{pre}lab_interiores.png", [("predio: terreo (torre + oficina + quartinho) | escritorio da torre", [terreo, cima]),
                                                     ("casinha por dentro | arena sem as passarelas (planta)", [casinha, piso])])
    if "jogador" in quais:
        def j(o, a, fov=80, noite=True):
            return cheia.quadro(o, a, fov, 760, 480, noite=noite, fundo=FUNDO)
        P.folha(pasta / f"{pre}lab_jogador.png", [
            ("chegada, do chao | topo da escada de chegada", [j((1, G + 2.6, -6), (18, Y, 8)), j((17.5, Y + 2.6, 9), (36, Y - 4, 34))]),
            ("passarela da frente: a arena antes de descer | passarela do fundo", [j((38, Y + 2.6, 5.5), (33, G, 34)), j((49, Y + 2.6, 37.5), (34, G + 8, 48))]),
            ("centro da arena: para o tanque | para a boca", [j((35, G + 2.6, 22), (35, G + 9, 49), 90), j((35, G + 2.6, 28), (35, G + 5, 4), 90)]),
            ("centro da arena: para a esquerda | para a direita", [j((36, G + 2.6, 24), (8, G + 9, 34), 90), j((34, G + 2.6, 24), (62, G + 9, 30), 90)]),
            ("descida | saindo da boca", [j((20.8, Y + 2.6, 2.8), (31, G, 3)), j((35, G + 2.6, 3), (35, G + 3, 40))])])
    if "tanque" in quais:
        def j(o, a):
            return cheia.quadro(o, a, 78, 760, 760, noite=True, fundo=FUNDO)
        P.folha(pasta / f"{pre}lab_tanque.png", [("do centro da arena para o tanque | de mais atras",
                                                  [j((36.5, G + 2.6, 24.5), (36.5, G + 15, 44)), j((36.5, G + 2.6, 12), (36.5, G + 13, 44))])], larg=1500)
    if "salas" in quais:
        def j(o, a):
            return cheia.quadro(o, a, 85, 760, 500, noite=True, fundo=FUNDO)
        P.folha(pasta / f"{pre}lab_salas.png", [
            ("torre: laboratorio | escritorio", [j((13.3, Y + 2.6, 44.6), (6, Y + 1.5, 53)), j((13.5, Y + 8.6, 53.5), (7, Y + 7, 45))]),
            ("oficina | quartinho escondido", [j((16.5, Y + 2.6, 46.5), (26, Y + 2, 52)), j((17.3, Y + 2.6, 54.5), (26, Y + 1.3, 56))]),
            ("casinha: da porta | casinha: o fundo", [j((58.2, Y + 2.6, 24), (66, Y + 1, 29)), j((64, Y + 2.6, 29.5), (59, Y + 1, 21))])])


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0] if a else PREV, a[1] if len(a) > 1 else "lab_", a[2:] or ["conceito", "vistas", "interiores", "jogador"])
