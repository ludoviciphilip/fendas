"""Ícones 32x32 das varinhas, no estilo de focos_icones.py: cabeça grande no alto à direita, cabo até o canto de baixo."""
import numpy as np
from focos_icones import Tela


def aprendiz():
    t = Tela(); madeira = "3a2315 68452a 8b6440 ad8456"; cobre = "7a3420 c06840 ec9c6c"
    t.linha([(3, 29), (7, 25), (7, 22), (12, 20), (15, 15), (18, 14)], madeira, 3)
    t.poli([(17, 11), (21, 5), (29, 2), (27, 10), (21, 15)], "3b64a8 66a2dc 9ad0f2 dff6ff")
    t.linha([(20, 9), (27, 4)], "ffffff", 1, True)
    for x, y in ((13, 15), (15, 13), (17, 11)):
        t.linha([(x, y), (x + 4, y + 4)], cobre, 1)
    t.pontos([(30, 1), (30, 13), (15, 5)], "a8dcff")
    return t


def lua():
    t = Tela(); prata = "56647a 8a9cb4 b4c4d6 eaf2fa"
    t.linha([(2, 30), (15, 17)], prata, 2)
    for x, y in ((3, 29), (8, 24), (13, 19)):
        t.linha([(x - 1, y - 1), (x + 1, y + 1)], "3a4658 66788e 93a6bc", 3)
    t.disco(20, 11, 10.0, prata)
    t.apaga(23, 9, 7.4)
    t.disco(22.5, 9.5, 3.6, "9cacd8 d4e0f8 f4f8ff ffffff")
    t.pontos([(21, 8), (22, 8), (21, 9)], "ffffff")
    t.pontos([(29, 3), (30, 17), (7, 9)], "c6dcf4")
    return t


def bruxa():
    t = Tela(); raiz = "0e0a08 2c231c 4a3c2c"
    t.linha([(2, 30), (7, 27), (7, 22), (13, 21), (13, 17), (17, 15)], raiz, 3)
    t.linha([(7, 22), (3, 19)], raiz, 2); t.linha([(13, 21), (17, 25)], raiz, 2)
    t.disco(21, 11, 8.4, raiz); t.apaga(21, 11, 5.4)
    for a, b in (((15, 6), (12, 2)), ((21, 3), (22, 0)), ((27, 6), (31, 3)), ((29, 13), (31, 17)), ((14, 12), (9, 11))):
        t.linha([a, b], raiz, 2)
    t.disco(21, 11, 5.4, "050703 0b1108")
    t.disco(21, 11, 4.2, "1f8a30 45c84a 8ff07c d8ffc8")
    t.linha([(21, 8), (21, 14)], "04140a", 2, True)
    t.pontos([(19, 9)], "ffffff")
    t.pontos([(15, 16), (16, 17), (16, 18), (27, 16), (28, 15), (14, 7), (15, 5), (8, 23), (9, 22)], "739238")
    return t


def estrelas():
    t = Tela(); latao = "5e421a 9a7632 c8a04c f4d880"
    t.linha([(2, 30), (15, 17)], latao, 2)
    for x, y in ((3, 29), (7, 25), (10, 22), (14, 18)):
        t.linha([(x - 1, y - 1), (x + 1, y + 1)], "7d5c2a c8a04c fbe39a", 3)
    t.disco(21, 11, 9.3, latao); t.apaga(21, 11, 7.2)
    t.linha([(12, 11), (16, 14), (26, 14), (30, 11)], latao, 2)       # aro deitado
    t.linha([(16, 4), (19, 8), (23, 14), (26, 18)], latao, 1)          # aro tombado
    t.disco(21, 10, 3.0, "3f2a12 7d5c2a")
    t.poli([(19, 8), (23, 8), (23, 12), (19, 12)], "e0a030 ffd45a fff0ac ffffff")
    t.pontos([(20, 9), (21, 9), (20, 10), (21, 10)], "fffbe0")
    t.pontos([(21, 1), (20, 1)], "fbe39a")
    t.pontos([(30, 2), (11, 4), (30, 22), (10, 13)], "ffdf7a")
    return t


ICONES = {"varinha_aprendiz": aprendiz, "varinha_lua": lua, "varinha_bruxa": bruxa, "varinha_estrelas": estrelas}


def icone(nome): return ICONES[nome]().imagem()
