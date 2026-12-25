"""Voo mágico: o que fica no mundo (o que envolve o corpo é camada do jogador, em scripts/gen_aura.py)."""
import importlib.util, math
from pathlib import Path
import numpy as np

_s = importlib.util.spec_from_file_location("mg_comum", Path(__file__).with_name("mg_comum.py"))
_c = importlib.util.module_from_spec(_s); _s.loader.exec_module(_c)
TAU = math.tau


def salto(K, N=12):
    """estouro da decolagem: coluna de fios que sobe e se abre em estrelas"""
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        t = K.tela(64, 80)
        for i in range(9):
            x = 8 + i * 6 + (i - 4) * 10 * u
            topo = 72 - 62 * min(1, u * 1.5 + (i % 3) * .08)
            pe = 74 - 50 * K.V.suave(.3, 1, u)
            if pe > topo:
                t.linha([(x, pe), (x + (i - 4) * 2 * u, topo)], .7 if i % 2 else .5, 2 if i % 2 else 1)
                t.estrela(x + (i - 4) * 2 * u, topo, 6 * (1 - u) + 1, .95)
        q.append(K.pinta(t, K.V.RUNA, some=K.V.suave(.6, 1, u) * .8, seed=k))
    return K.fim(q)


def anel(K, N=10, T=96):
    """anel no chão que abre, com poeira de estrelas em volta"""
    rng = np.random.default_rng(71)
    P = [(rng.random() * TAU, rng.uniform(.6, 1.15), rng.uniform(2, 5)) for _ in range(22)]
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        t = K.tela(T, T)
        r = 8 + 36 * (1 - (1 - u) ** 2)
        aro = [(T / 2 + math.cos(a) * r, T / 2 + math.sin(a) * r) for a in np.linspace(0, TAU, 40)]
        t.linha(aro, .75 - .35 * u, max(1, round(4 * (1 - u))))
        for a, d, g in P:
            x, y = T / 2 + math.cos(a + u) * r * d, T / 2 + math.sin(a + u) * r * d
            t.estrela(x, y, g * (1 - u * .7), .95)
        q.append(K.pinta(t, K.V.RUNA, some=K.V.suave(.65, 1, u) * .75, seed=k))
    return K.fim(q)


def poeira(K, N=14):
    """estrelas que ficam suspensas e caem devagar"""
    rng = np.random.default_rng(83)
    P = [(rng.uniform(5, 43), rng.uniform(4, 30), rng.uniform(2.5, 6), rng.random()) for _ in range(9)]
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        t = K.tela(48, 48)
        for x, y, g, f in P:
            pisca = .55 + .45 * math.sin((u * 2 + f) * TAU)
            t.estrela(x + math.sin(u * 4 + f * 6) * 2, y + u * 14, g * pisca * (1 - u * .5), .95)
        q.append(K.pinta(t, K.V.RUNA, borda=False, some=K.V.suave(.6, 1, u) * .8, seed=k))
    return K.fim(q)


def efeitos(V):
    K = _c.carrega(V)
    R = V.RAIZ
    PARADA = {"raiz": {"scale": 1.0}}
    cruz = lambda larg, alt, W, H, y: [K.placa(f"p{i}", larg, alt, (0, 0), (W, H), (0, y, 0), i * 90) for i in range(2)]
    return {
        "mg_voo_salto": dict(quadros=salto(K), tam=(64, 80), dura=18, bones=[R] + cruz(34, 42, 64, 80, -2), anim=PARADA),
        "mg_voo_anel": dict(quadros=anel(K), tam=(96, 96), dura=16, bones=[R, V.plano("a", 52, 96, y=1, pai="raiz")], anim=PARADA),
        "mg_voo_po": dict(quadros=poeira(K), tam=(48, 48), dura=24, bones=[R] + cruz(22, 22, 48, 48, -11), anim=PARADA),
    }
