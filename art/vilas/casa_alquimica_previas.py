"""Folhas de revisão da casa alquímica.
    /usr/bin/python3 art/vilas/casa_alquimica_previas.py [pasta prefixo quais...]
quais: conceito vistas interiores jogador (padrão: todas)"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import casa_alquimica as C
import alq_previas as P
from estr_comum import PREV

CONCEITO = Path("/home/luis/Projects/fendas/docs/concept/magia_mundo/casa_alquimica_1_1.webp")
ALVO = (17.5, 13.5, 14)
F, S = C.F, C.S


def main(pasta, pre, quais):
    pasta = Path(pasta)
    c = C.montar()
    cheia = P.Cena(c)
    if "conceito" in quais:
        alvo = Image.open(CONCEITO).convert("RGB")
        cam = P.orbita(ALVO, -17, 22, 82)
        noite = cheia.quadro(cam, ALVO, 34, 1100, 614, noite=True)
        dia = cheia.quadro(cam, ALVO, 34, 1100, 614)
        sil = [alvo.resize((1100, 614)).convert("L").convert("RGB"), noite.convert("L").convert("RGB")]
        P.folha(pasta / f"{pre}casa_conceito.png", [("DESENHO  |  CONSTRUCAO (noite)", [alvo.resize((1100, 614)), noite]),
                                                    ("construcao de dia  |  em cinza: desenho e construcao", [dia, *sil])
                                                    if False else ("construcao de dia", [dia])])
    if "vistas" in quais:
        def v(yaw, pitch=18, dist=72, noite=False):
            return cheia.quadro(P.orbita(ALVO, yaw, pitch, dist), ALVO, 38, 760, 560, noite=noite)
        topo = cheia.quadro((17.01, 80, 14.9), (17, 6, 15), 30, 760, 660)
        P.folha(pasta / f"{pre}casa_vistas.png", [("frente | costas", [v(0, 8), v(180)]),
                                                  ("lado esquerdo (estufa) | lado direito (alambique)", [v(90), v(-90)]),
                                                  ("de cima | 3/4 de tras", [topo, v(145, 30).resize((760, 560))])])
    if "interiores" in quais:
        def corte(filtro, alvo, yaw, pitch, dist, noite=True):
            return P.Cena(c, filtro).quadro(P.orbita(alvo, yaw, pitch, dist), alvo, 40, 760, 560, noite=noite)
        casa = lambda u, v: 9 <= u <= 27 and 8 <= v <= 23
        terreo = corte(lambda u, y, v: casa(u, v) and F <= y <= F + 3, (18.5, F, 16), 0, 62, 26, False)
        cima = corte(lambda u, y, v: casa(u, v) and S <= y <= S + 2, (18.5, S, 16), 0, 62, 26, False)
        porao = corte(lambda u, y, v: casa(u, v) and C.G <= y <= F - 2, (18.5, C.G, 17), 0, 62, 24, False)
        estufa = corte(lambda u, y, v: u <= 13 and 9 <= v <= 23 and F <= y <= F + 4, (7.5, F, 16), 0, 55, 24, False)
        plat = corte(lambda u, y, v: u >= 25 and 10 <= v <= 23 and y >= F - 3, (30, F + 6, 15), -35, 25, 34, False)
        erva = corte(lambda u, y, v: u >= 26 and v <= 10, (30, C.G + 1, 6), -20, 45, 20, False)
        P.folha(pasta / f"{pre}casa_interiores.png", [("terreo: caldeirao e 5x5 | andar de cima: quarto", [terreo, cima]),
                                                      ("porao | estufa por dentro", [porao, estufa]),
                                                      ("alambique e plataforma | canteiro", [plat, erva])])
    if "jogador" in quais:
        def j(olho, alvo, noite=True, fov=80):
            return cheia.quadro(olho, alvo, fov, 760, 500, noite=noite)
        P.folha(pasta / f"{pre}casa_jogador.png", [
            ("chegada pela ponte | no terraco, olhando as portas", [j((10.5, C.G + 2.6, -5), (17, 12, 14), False), j((9.2, F + 2.6, 8.4), (16, F + 2, 14), False)]),
            ("terreo: da porta para o caldeirao | do caldeirao para a escada", [j((14.6, F + 2.6, 13.3), (20, F + 1.5, 18)), j((15.3, F + 2.6, 14.2), (23, F + 2.5, 21))]),
            ("andar de cima | porao", [j((22.5, S + 2.6, 15), (13, S + 1.5, 19)), j((22, C.G + 2.6, 18.5), (13, C.G + 1.5, 14))]),
            ("estufa: da passagem | estufa: da porta da frente", [j((10.8, F + 2.6, 16.8), (3, F + 2.5, 15)), j((9.3, F + 2.6, 12.2), (6, F + 2.5, 19))]),
            ("plataforma do alambique | porta do porao, rente a roda", [j((26.3, F + 2.6, 19.4), (31, F + 4, 12)), j((19.5, C.G + 2.6, 6.5), (25, C.G + 2.5, 11), False)])])


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0] if a else PREV, a[1] if len(a) > 1 else "alquimia_", a[2:] or ["conceito", "vistas", "interiores", "jogador"])
