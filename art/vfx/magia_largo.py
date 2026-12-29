"""Rastro largo (0.16.1, peça D; src/combat/rastro_largo.ts): a faixa do golpe final, do carregado e das técnicas de corte.

São seis arcos deitados (70 a 330 graus) e um traço de estocada. O script ajusta um círculo ao caminho real da lâmina e
deita a malha nele com o giro da entidade, `fendas:inclina` (tombo) e `fendas:rola` (rolagem); o raio vai em `fendas:tam`.
A cor é escolhida por `fendas:longe`: a textura de cada quadro traz todas as paletas lado a lado e só o osso da escolhida
aparece (0..17 = faixa inteira; 18..35 = só a fita da ponta, para a câmera clássica). A ordem de PALETAS é a do script."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mg_largo_arte as A

# branco da frente, claro, a cor da arma, escuro e o mais escuro da mesma cor
PALETAS = {
    "aco": "ffffff e4eef4 b4c6d4 7d90a3 51606f",
    "ceu": "ffffff dcefff 9edbff 4a7fe0 2c3f96",
    "runa": "ffffff bdf6ff 33d9ff 1681a8 124866",
    "vento": "ffffff dcfff3 9ff5d8 3fb39c 1d6478",
    "espectro": "f4fffd b9fff0 73f2e6 24a3a3 135560",
    "ouro": "ffffff fff0b8 ffcd5c d9801a 7a3a10",
    "violeta": "ffffff e3caff a659ff 6428b8 34125f",
    "sangue": "ffffff ffb9a8 ff423d b01d28 640f1e",
    "brasa": "ffffff ffe3a0 ff9e38 d4501c 7e2416",
    "espelho": "ffffff efe4ff dbc2ff 8f78d8 4a3890",
    "gelo": "ffffff e2fbff b8f0ff 58aed0 24607f",
    "pedra": "ffffff d8dace 9a9e8a 66695a 44463c",
    "mar": "ffffff c8fbf4 66ebe0 1f9aa8 145069",
    "noite": "ffffff cfe0ff 80adff 3c50c4 1c2068",
    "veneno": "fbffe4 dcf78c 8fd63f 468f34 204a24",
    "arcano": "ffffff ffd0f6 f06ad8 a02e9c 571860",
    "raio": "ffffff fdfbd0 ffe66b 4f94e8 2c429c",
    "sorte": "ffffff d8ffe4 58e68a 1f9a52 0e5230",
}
NOMES = list(PALETAS)
P = len(NOMES)
COLUNAS = 6
T = A.T
W, H = COLUNAS * T, T * ((2 * P + COLUNAS - 1) // COLUNAS)


def folha(fora, dentro):
    """um quadro: cada paleta em duas células (as P de fora primeiro, depois as P de dentro)"""
    im = np.zeros((H, W, 4), np.uint8)
    for i, nome in enumerate(NOMES):
        cores = np.array([[0, 0, 0, 0]] + [[int(c[j:j + 2], 16) for j in (0, 2, 4)] + [255] for c in PALETAS[nome].split()], np.uint8)
        for n, k in ((i, fora), (P + i, dentro)):
            x, y = (n % COLUNAS) * T, (n // COLUNAS) * T
            im[y:y + T, x:x + T] = cores[k]
    return Image.fromarray(im)


def _visivel(i, fino):
    q = "query.property('fendas:longe')"
    e = f"math.abs({q} - {i}) < 0.5"
    if fino:
        e = f"{e} || math.abs({q} - {i + P}) < 0.5"
    return f"({e}) ? 1.0 : 0.0"


def geometria(cruzada=False):
    """um osso por célula, todos deitados no mesmo lugar; `cruzada` (estocada) ganha também a folha em pé"""
    lado = T
    ossos = [{"name": "raiz", "pivot": [0, 0, 0]},
             {"name": "mira", "parent": "raiz", "pivot": [0, 0, 0]},
             {"name": "gira", "parent": "mira", "pivot": [0, 0, 0]}]
    anim = {"mira": {"rotation": ["query.property('fendas:inclina')", 0, 0]},
            "gira": {"rotation": [0, 0, "query.property('fendas:rola')"]}}
    for n in range(2 * P):
        x, y = (n % COLUNAS) * T, (n // COLUNAS) * T
        uv = {"up": {"uv": [x + T, y + T], "uv_size": [-T, -T]}}
        cubo = {"origin": [-lado / 2, 0, -lado / 2], "size": [lado, 0, lado], "uv": uv}
        nome = f"c{n}"
        escala = _visivel(n % P, n < P)
        ossos.append({"name": nome, "parent": "gira", "pivot": [0, 0, 0], "cubes": [cubo]})
        anim[nome] = {"scale": escala}
        if cruzada:
            ossos.append({"name": nome + "v", "parent": "gira", "pivot": [0, 0, 0], "rotation": [0, 0, 90], "cubes": [cubo]})
            anim[nome + "v"] = {"scale": escala}
    return ossos, anim


def efeitos(V):
    out = {}
    formas = [(f"largo_a{a}", (lambda a: lambda ate, solta: A.arco(a, ate, solta))(a), False) for a in A.ARCOS]
    formas.append(("largo_estoca", A.estocada, True))
    for nome, desenha, cruzada in formas:
        q = [folha(f, d) for f, d in A.quadros(desenha)] + [Image.new("RGBA", (W, H))]
        ossos, anim = geometria(cruzada)
        # `longo` dá fendas:inclina e fendas:longe; o verde do MER fica moderado, para a cor não virar um clarão branco
        out[nome] = dict(quadros=q, tam=(W, H), dura=len(q), longo=True, bones=ossos, anim=anim, mer=[0, 130, 255])
    return out
