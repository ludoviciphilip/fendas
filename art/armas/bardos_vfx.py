"""Luz viva dos instrumentos (mesmo formato de focos_vfx): placas com quadros presas às peças. O movimento das peças é do
gesto (bardos_gesto.py), por isso `movimentos` é vazio."""
import focos_vfx as F
from focos_vfx import CICLO, CONJ, V, animacao, brilho, camada, espelha_mov, faiscas, pontos, pulso, quadros_chave, raio

REP = 4.0
VIOLETA = V.h("ffffff f0dcff c894ff 9c56ee 6c2cb8 3c1672")
BRONZE = V.h("fffbe8 ffe9a8 f4c254 c48a28 7e5410 3e2806")
LINHO = V.h("ffffff fff6e2 eedfc0 c8a888 a0502e 601e10")


def camadas(nome):
    if nome == "violino_tempestade":
        return [
            camada("arco1", "arma", (0, 8.0, -1.9), (8, 14), raio(8, 14, (.3, .08), (.7, .92), ramos=1, pal=VIOLETA, seed=5), .1),
            camada("po", "arma", (0, 8.5, -2.2), (11, 15), pontos(11, 15, VIOLETA, qtd=5, seed=12, gordo=0), .2),
            camada("tempestade", "arma", (0, 8.0, -2.0), (16, 17), raio(16, 17, (.1, .2), (.9, .8), ramos=3, pal=VIOLETA, seed=21), .1, conj=True),
            camada("clarao", "arma", (0, ARCO, -2.4), (13, 13), faiscas(13, 13, qtd=12, pal=VIOLETA, raio0=.3, seed=23, grosso=1), .1, conj=True),
        ]
    if nome == "tambores_tempestade":
        return [
            camada("elo", "arma", (0, 7.6, -2.0), (9, 6), raio(9, 6, (.05, .8), (.95, .2), ramos=1, pal=VIOLETA, seed=31), .1),
            camada("po", "arma", (0, 9.0, -1.0), (15, 14), pontos(15, 14, VIOLETA, qtd=5, seed=32, gordo=0), .2),
            camada("choque_a", "arma", (-3.2, 8.0, -3.0), (10, 8), faiscas(10, 8, qtd=11, pal=VIOLETA, raio0=.3, seed=33, grosso=1), .1, conj=True),
            camada("choque_b", "arma", (3.0, 10.8, -2.0), (10, 8), faiscas(10, 8, qtd=11, pal=VIOLETA, raio0=.3, seed=34, grosso=1), .1, conj=True),
            camada("raios", "arma", (0, 8.5, -2.6), (16, 11), raio(16, 11, (.05, .6), (.95, .4), ramos=3, pal=VIOLETA, seed=35), .1, conj=True),
        ]
    if nome == "sinos_carrilhao":
        return [
            camada("po", "arma", (0, 8.0, -1.8), (16, 14), pontos(16, 14, BRONZE, qtd=5, seed=41, gordo=0), .2),
            camada("badalo", "arma", (.2, 9.3, -2.2), (16, 16), pulso(16, 16, BRONZE, r=.95), .1, conj=True),
            camada("sobe", "arma", (0, 11.0, -2.0), (15, 12), pontos(15, 12, BRONZE, qtd=10, seed=42), .1, conj=True),
        ]
    if nome == "harpa_fiandeira":
        return [
            camada("po", "arma", (0, 8.0, -1.8), (12, 14), pontos(12, 14, LINHO, qtd=5, seed=51, gordo=0), .2),
            camada("notas", "arma", (-.2, 8.5, -2.4), (11, 13), pontos(11, 13, LINHO, qtd=11, seed=52), .1, conj=True),
            camada("brilha", "arma", (-.2, 8.0, -2.0), (12, 12), faiscas(12, 12, qtd=9, pal=LINHO, raio0=.35, seed=53, grosso=0), .1, conj=True),
        ]
    raise KeyError(nome)


ARCO = 6.4


def movimentos(nome): return {}, {}, {}
