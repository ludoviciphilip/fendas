"""Fim da aura de conjuração, parado no lugar: `mg_aura_solta_<domínio>` (a explosão ao soltar) e `mg_aura_desfaz`
(o golpe quebrando a magia). A aura em si é camada do jogador (scripts/gen_aura.py), que anda junto sem atraso."""
import importlib.util
import math
from pathlib import Path

from PIL import Image

TAU = math.tau
W, H = 32, 48


def _arte():
    e = importlib.util.spec_from_file_location("mg_aura_arte", Path(__file__).parent / "mg_aura_arte.py")
    m = importlib.util.module_from_spec(e)
    e.loader.exec_module(m)
    return m


def efeitos(V):
    A = _arte()
    vazio = Image.new("RGBA", (W, H))

    def roda(raio, larg, alt):
        """placas em volta do corpo, nunca no meio dele: em primeira pessoa o clarão fica nas bordas"""
        return [V.RAIZ] + [{"name": f"p{i}", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [0, i * 60 + 30, 0],
                            "cubes": [{"origin": [-larg / 2, -2, -raio], "size": [larg, alt, 0], "uv": {"north": {"uv": [0, 0], "uv_size": [W, H]}}}]} for i in range(6)]

    def solta(dom, k):
        c, t = V.Tela(W, H), k / 6
        sobe = 1 - (1 - t) ** 2
        for i, x in enumerate((7, 16, 25)):
            y = H - 8 - sobe * (22 + 10 * (i == 1))
            if k < 5:
                c.linha([(x, H - 4 - sobe * 8), (x, y + 6)], V.T3 if k < 3 else V.T4, 3 - k // 2)
            A.motivo(V, c, dom, x, y, (5.5 if i == 1 else 4) * (1 - t * .55), t * TAU + i)
        for i, x in enumerate((2, 12, 21, 30)):               # peças menores entre as três, para o clarão fechar a volta
            y = H - 6 - sobe * (12 + 7 * (i % 2))
            A.motivo(V, c, dom, x, y, 3 * (1 - t * .7), t * TAU + i * 2)
        if k < 4:
            for d in (0, 1):                                  # duas fitas de luz varrendo para fora
                y = H - 12 - sobe * 14 - d * 8
                c.linha([(x, y + abs(x - 16) * .25 * (1 - t)) for x in range(0, W, 4)], V.T2 if d == 0 else V.T3, 3 - k // 2)
        if k < 3:
            c.linha([(0, H - 4), (W - 1, H - 4)], V.T2, 3 - k)
        return c

    def desfaz(k):
        c, t = V.Tela(W, H), k / 7
        for i in range(9):
            x = 3 + (i * 11) % 27
            y = 6 + (i * 7) % 22 + 26 * t * t
            r = (3.4 - (i % 3) * .6) * (1 - t * .7)
            V.cristal(c, x, y + r, r * 2.2, r * .7, i * 1.3 + t * 3 * (-1) ** i)
        if k < 2:
            V.raio_(c, [(4, 10), (14, 18), (11, 24), (24, 34)], 1)
        return c

    out = {}
    for dom, pal in A.paletas(V).items():
        out[f"mg_aura_solta_{dom}"] = dict(quadros=[solta(dom, k).rgba(pal) for k in range(6)] + [vazio], tam=(W, H), dura=10, bones=roda(14, 14, 30),
                                           anim={"raiz": {"scale": "math.lerp(0.65, 1.5, math.min(1.0, query.life_time * 2.6))"}})
    cinza = V.h("ffffff e6e0f0 b9aecd 8a7ba6 5c4d7a 2c2440")
    out["mg_aura_desfaz"] = dict(quadros=[desfaz(k).rgba(cinza) for k in range(7)] + [vazio], tam=(W, H), dura=12, bones=roda(11, 13, 30), anim={"raiz": {"scale": 1.0}})
    return out
