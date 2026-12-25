"""A ponta viva das varinhas, no formato de focos_vfx.py: `camadas(nome)` (placas com quadros, filhas das peças) e
`movimentos(nome)` (repouso, conjuração, giro). Os desenhos e a troca de quadros são os de focos_vfx.
Cores: aprendiz azul, lua prata-azulado, bruxa verde, estrelas dourado."""
import math
import focos_vfx as F
from focos_vfx import CICLO, CONJ, V, animacao, brilho, camada, espelha_mov, faiscas, fios, pontos, pulso, quadros_chave, s, tri
from varinhas import ARM, OLHO, PEROLA

REP = 8.0   # repouso lento: os aros dão meia volta (o octógono repete) e o olho pisca duas vezes

AZUL = V.NOITE
PRATA = V.h("ffffff eef6ff c6dcf4 98b4da 6a84b0 46587c")
VERDE = V.h("f6ffe0 c8ff9a 7cf06a 34b044 1f6a30 0e331c")
OURO = V.OURO


def _ponta(pai, x, y, cores, tam, seed):
    """brilho e partículas em volta da ponta: placas no meio da peça (z 0), de frente e de lado, para não tapar o desenho"""
    q = [[.55 + .35 * math.sin(f / 12 * 6.283)] for f in range(12)]
    return [
        camada("halo", pai, (x, y, 0), (tam, tam), brilho(tam, tam, [(.5, .5, tam * .36)], q, cores), .2, planos="fl"),
        camada("po", "arma", (x, y + 1.0, -1.7), (7, 8), pontos(7, 8, cores, qtd=4, seed=seed, gordo=0), .2),
        camada("clarao", pai, (x, y, 0), (11, 11), faiscas(11, 11, qtd=12, pal=cores, raio0=.3, seed=seed + 1, grosso=1), .1, planos="fl", conj=True),
        camada("onda", pai, (x, y, -.05), (12, 12), pulso(12, 12, cores, r=.95), .1, conj=True),
        camada("sobe", "arma", (x, y + 3.0, -1.2), (9, 12), pontos(9, 12, cores, qtd=10, seed=seed + 2), .1, conj=True),
    ]


def camadas(nome):
    if nome == "varinha_aprendiz": return _ponta("cristal", 0, 8.8, AZUL, 6, 21)
    if nome == "varinha_lua": return _ponta("perola", PEROLA[0], PEROLA[1], PRATA, 4, 31)
    if nome == "varinha_bruxa": return _ponta("olho", OLHO[0], OLHO[1], VERDE, 5, 41)
    if nome == "varinha_estrelas": return _ponta("nucleo", 0, ARM, OURO, 4, 51)
    raise KeyError(nome)


def _pisca(t):
    return [1, .12 if min(abs(t - 3.0), abs(t - 6.6)) < .05 else 1, 1]


def _olhar(t):
    """para num lado, desliza, para no outro: (-1 .. 1)"""
    v = math.sin(6.283185 * t / REP)
    return max(-1, min(1, 1.7 * v))


def movimentos(nome):
    R, K, G = {}, {}, {}
    if nome == "varinha_aprendiz":
        R["cristal"] = {"scale": lambda t: [1 + .07 * tri(t, 4)] * 3}
        K["cristal"] = {"scale": lambda t: [1.1 + .08 * tri(t, .4)] * 3, "position": lambda t: [0, .25, 0]}
    elif nome == "varinha_lua":
        R["perola"] = {"position": lambda t: [0, s(t, 4, .28), 0], "rotation": lambda t: [0, 360 * t / REP, 0]}
        K["perola"] = {"scale": lambda t: [1.12 + .06 * tri(t, .4)] * 3, "rotation": lambda t: [0, 360 * t / CONJ, 0]}
    elif nome == "varinha_bruxa":
        R["olho"] = {"position": lambda t: [.22 * _olhar(t), s(t, 4, .08), 0], "rotation": lambda t: [0, 13 * _olhar(t), 0], "scale": _pisca}
        K["olho"] = {"scale": lambda t: [1.14, 1.14 + s(t, .4, .05), 1.14], "position": lambda t: [s(t, .3, .08), 0, 0]}
    elif nome == "varinha_estrelas":
        R["aro_a"] = {"rotation": lambda t: [0, 180 * t / REP, 0]}
        R["aro_b"] = {"rotation": lambda t: [180 * t / REP, 0, 0]}
        R["aro_c"] = {"rotation": lambda t: [0, 0, -180 * t / REP]}
        R["nucleo"] = {"rotation": lambda t: [0, -180 * t / REP, 0], "scale": lambda t: [1 + .1 * tri(t, 4)] * 3}
        K["aro_a"] = {"rotation": lambda t: [0, 180 * t / CONJ, 0]}
        K["aro_b"] = {"rotation": lambda t: [180 * t / CONJ, 0, 0]}
        K["aro_c"] = {"rotation": lambda t: [0, 0, -180 * t / CONJ]}
        K["nucleo"] = {"scale": lambda t: [1.2 + .1 * tri(t, .4)] * 3}
    else:
        raise KeyError(nome)
    return R, K, G
