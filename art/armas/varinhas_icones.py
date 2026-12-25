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


ICONES = {"varinha_aprendiz": aprendiz}


def icone(nome): return ICONES[nome]().imagem()
