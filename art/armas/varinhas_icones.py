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


ICONES = {"varinha_aprendiz": aprendiz, "varinha_lua": lua}


def icone(nome): return ICONES[nome]().imagem()
