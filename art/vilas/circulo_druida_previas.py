"""Folhas de revisão do círculo druida.
    /usr/bin/python3 art/vilas/circulo_druida_previas.py [pasta prefixo quais...]
quais: conceito vistas interiores jogador (padrão: todas)"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import circulo_druida as C
import alq_previas as P_
from estr_comum import PREV

CONCEITO = Path("/home/luis/Projects/fendas/docs/concept/magia_mundo/circulo_druida_2_1.webp")
P, G = C.P, C.G
ALVO = (24.5, P + 9, 24)


def main(pasta, pre, quais):
    pasta = Path(pasta)
    c = C.montar()
    cheia = P_.Cena(c)
    if "conceito" in quais:
        alvo = Image.open(CONCEITO).convert("RGB").resize((1100, 614))
        cam = P_.orbita(ALVO, -4, 19, 136)
        dia = cheia.quadro(cam, ALVO, 39, 1100, 614, fundo=(108, 112, 120))
        noite = cheia.quadro(cam, ALVO, 39, 1100, 614, noite=True)
        P_.folha(pasta / f"{pre}druida_conceito.png", [("DESENHO  |  CONSTRUCAO", [alvo, dia]), ("construcao de noite", [noite])])
    if "vistas" in quais:
        def v(yaw, pitch=14, dist=150):
            return cheia.quadro(P_.orbita(ALVO, yaw, pitch, dist), ALVO, 36, 760, 620)
        topo = cheia.quadro((24.51, 185, 24.4), (24.5, P, 24.5), 22, 760, 760)
        P_.folha(pasta / f"{pre}druida_vistas.png", [("frente | costas", [v(0), v(180)]), ("lado esquerdo (primavera) | lado direito (inverno)", [v(90), v(-90)]),
                                                     ("de cima | 3/4", [topo, v(-38, 28).resize((760, 620))])])
    if "interiores" in quais:
        def corte(filtro, alvo, yaw, pitch, dist, noite=False):
            return P_.Cena(c, filtro).quadro(P_.orbita(alvo, yaw, pitch, dist), alvo, 40, 760, 560, noite=noite)
        sala = corte(lambda u, y, v: 15 <= u <= 33 and 20 <= v <= 39 and P - 1 <= y <= P + 3, (24, P, 29), 0, 68, 26)
        patio = corte(lambda u, y, v: y <= P + 6, (24, P, 18), 0, 55, 50)
        agua = corte(lambda u, y, v: y <= P + 3 and 26 <= u <= 41 and 21 <= v <= 38, (33, P, 30), 20, 55, 27)
        casa = corte(lambda u, y, v: u <= 18 and v <= 15, (11.5, G + 7, 9), 15, 22, 24)
        P_.folha(pasta / f"{pre}druida_interiores.png", [("sala no tronco | clareira e ruinas", [sala, patio]),
                                                         ("agua do verao e neve do inverno | casinha", [agua, casa])])
    if "jogador" in quais:
        def j(olho, alvo, noite=False, fov=80):
            return cheia.quadro(olho, alvo, fov, 760, 500, noite=noite)
        P_.folha(pasta / f"{pre}druida_jogador.png", [
            ("ao pe do morro | no alto do caminho", [j((32.5, G + 2.6, -6), (24, P + 9, 26)), j((26.5, P + 2.6, 8), (23, P + 6, 26))]),
            ("diante da porta | dentro da sala", [j((24.5, P + 2.6, 16.5), (24.5, P + 3, 28)), j((24.5, P + 2.6, 26.2), (24, P + 1.8, 34), True)]),
            ("clareira olhando a primavera | olhando o inverno", [j((27, P + 2.6, 13), (12, P + 14, 24)), j((21, P + 2.6, 15), (40, P + 10, 24))]),
            ("agua e neve | sob o verao e o outono", [j((38.5, P + 5.5, 23), (31, P, 30)), j((24.5, P + 2.6, 10), (25, P + 24, 33))])])


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0] if a else PREV, a[1] if len(a) > 1 else "alquimia_", a[2:] or ["conceito", "vistas", "interiores", "jogador"])
