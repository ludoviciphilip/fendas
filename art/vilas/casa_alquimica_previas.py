"""Folhas de revisão da casa alquímica.
    /usr/bin/python3 art/vilas/casa_alquimica_previas.py [pasta prefixo quais...]
quais: silhueta conceito vistas interiores jogador (padrão: todas)"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import casa_alquimica as C
import alq_previas as P
from estr_comum import PREV

CONCEITO = Path("/home/luis/Projects/fendas/docs/concept/magia_mundo/casa_alquimica_1_1.webp")
ALVO = (17, 15, 14)
CAM = (-15, 20, 90, 40)         # yaw, pitch, distância, abertura: o ângulo do desenho
F, S = C.F, C.S


def main(pasta, pre, quais):
    pasta = Path(pasta)
    c = C.montar()
    cheia = P.Cena(c)
    olho = P.orbita(ALVO, *CAM[:3])
    if "silhueta" in quais:
        alvo = Image.open(CONCEITO).convert("L").convert("RGB").resize((760, 424))
        chapa = np.asarray(cheia.quadro(olho, ALVO, CAM[3], 760, 424, fundo=(255, 0, 255))).astype(int)
        fora = np.abs(chapa - np.array((255, 0, 255))).sum(-1) < 12
        sil = Image.fromarray(np.where(fora[..., None], 200, 30).astype(np.uint8).repeat(3, -1))
        cinza = cheia.quadro(olho, ALVO, CAM[3], 760, 424).convert("L").convert("RGB")
        P.folha(pasta / f"{pre}casa_silhueta.png", [("desenho em cinza | silhueta", [alvo, sil]),
                                                    ("desenho pequeno | construcao pequena", [alvo.resize((380, 212)), cinza.resize((380, 212))])])
    if "conceito" in quais:
        alvo = Image.open(CONCEITO).convert("RGB").resize((1100, 614))
        noite = cheia.quadro(olho, ALVO, CAM[3], 1100, 614, noite=True)
        dia = cheia.quadro(olho, ALVO, CAM[3], 1100, 614)
        P.folha(pasta / f"{pre}casa_conceito.png", [("DESENHO  |  CONSTRUCAO (noite)", [alvo, noite]), ("construcao de dia", [dia])])
    if "vistas" in quais:
        def v(yaw, pitch=18, dist=92):
            return cheia.quadro(P.orbita(ALVO, yaw, pitch, dist), ALVO, 38, 760, 560)
        topo = cheia.quadro((17.01, 96, 14.9), (17, 6, 15), 30, 760, 660)
        P.folha(pasta / f"{pre}casa_vistas.png", [("frente | costas", [v(0, 8), v(180)]),
                                                  ("lado esquerdo (estufa) | lado direito (alambique)", [v(90), v(-90)]),
                                                  ("de cima | 3/4 de tras", [topo, v(145, 30).resize((760, 560))])])
    if "interiores" in quais:
        def corte(filtro, alvo, yaw, pitch, dist, noite=False):
            return P.Cena(c, filtro).quadro(P.orbita(alvo, yaw, pitch, dist), alvo, 40, 760, 560, noite=noite)
        casa = lambda u, v: 11 <= u <= 27 and 9 <= v <= 23
        terreo = corte(lambda u, y, v: casa(u, v) and F <= y <= F + 3, (19, F, 17), 0, 64, 29)
        cima = corte(lambda u, y, v: casa(u, v) and S <= y <= S + 2, (19, S, 16), 0, 64, 29)
        porao = corte(lambda u, y, v: casa(u, v) and C.G - 1 <= y <= F - 2, (19, C.G, 17), 0, 64, 28)
        estufa = corte(lambda u, y, v: u <= 12 and 9 <= v <= 23 and F <= y <= F + 4, (6.5, F, 16), 0, 55, 24)
        plat = P.Cena(c, lambda u, y, v: u >= 27 and 10 <= v <= 23).quadro(P.orbita((31, F + 7, 15), -25, 16, 40), (31, F + 7, 15), 36, 760, 560)
        roda = cheia.quadro(P.orbita((24, F, 10), -8, 12, 24), (24, F, 10), 42, 760, 560)
        P.folha(pasta / f"{pre}casa_interiores.png", [("terreo: bancada, circulo e loja | andar de cima: quarto", [terreo, cima]),
                                                      ("porao | estufa por dentro", [porao, estufa]),
                                                      ("alambique e plataforma | roda e queda d'agua", [plat, roda])])
    if "jogador" in quais:
        def j(olho_, alvo, noite=True, fov=80):
            return cheia.quadro(olho_, alvo, fov, 760, 500, noite=noite)
        P.folha(pasta / f"{pre}casa_jogador.png", [
            ("chegada pela ponte | no terraco, olhando as portas", [j((9.5, C.G + 2.6, -5), (17, 14, 14), False), j((8.2, F + 2.6, 7.8), (15, F + 3, 14), False)]),
            ("terreo: da porta para o caldeirao | do caldeirao para a bancada", [j((13.3, F + 2.6, 13.6), (19, F + 1.4, 19)), j((19, F + 2.6, 15), (12, F + 2, 18))]),
            ("quarto: cama e estudo | quarto: a janela", [j((20, S + 2.6, 12.6), (13, S + 1.4, 20)), j((13.5, S + 2.6, 19.5), (19, S + 1.6, 12))]),
            ("porao: fonte e mesa | porao: o canto trancado", [j((13.5, C.G + 2.6, 19.5), (20, C.G + 1.4, 13)), j((18, C.G + 2.6, 15), (26, C.G + 1.6, 21))]),
            ("estufa: da passagem | plataforma do alambique", [j((9.8, F + 2.6, 16.8), (2, F + 3, 15)), j((28.5, F + 2.6, 19.4), (32, F + 6, 13))])])


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0] if a else PREV, a[1] if len(a) > 1 else "alquimia_", a[2:] or ["conceito", "vistas", "interiores", "jogador"])
