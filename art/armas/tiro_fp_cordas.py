"""Gestos em 1ª pessoa das técnicas de tiro, equipe cordas (ver tiro_fp.py): GESTOS[arma] = f(G, t) -> ossos.

O corpo fica parado em 1ª pessoa: quem faz o gesto é o arco (ou a besta) na tela. A posição é pensada na tela
(x direita, y cima, z frente, em px do modelo) e a corda dos arcos é puxada pelos mesmos ossos da puxada normal."""
import math

from tiro_fp_cordas_fx import com_camada


def curva(t, pontos):
    """molang: liga os pontos (segundos, valor) por retas; fora deles vale a ponta"""
    r = f"{pontos[-1][1]}"
    for (t0, v0), (t1, v1) in reversed(list(zip(pontos, pontos[1:]))):
        trecho = f"{v0}" if v1 == v0 else f"({v0} + ({t} - {t0}) * {round((v1 - v0) / (t1 - t0), 4)})"
        r = f"({t} < {t1} ? {trecho} : {r})"
    return r


def arco(nome, mao, rola, inclina, puxa, treme=None):
    """mao: [(t, x, y, z)] px na tela; rola/inclina: [(t, graus)] do arco; puxa: [(t, 0..1)] da corda"""
    def faz(G, t):
        eixos = [curva(t, [(p[0], p[i]) for p in mao]) for i in (1, 2, 3)]
        partes = [(f"({e})", tuple(1.0 if i == k else 0.0 for i in range(3)), None) for k, e in enumerate(eixos)]
        if treme:
            ini, fim = treme
            onda = (f"math.sin({t} * 3100.0)", f"math.sin({t} * 4300.0)", "0.0")
            partes.append((f"(({t} > {ini} && {t} < {fim}) ? 1.0 : 0.0)", (.12, .09, 0), onda))
        ossos = {"mao": {"position": G["na_mao"](partes)},
                 "arma": {"rotation": [curva(t, inclina), 0, curva(t, rola)]}}
        roldanas = nome == "arco_roldanas"
        if roldanas:  # o de roldanas é do kit a vapor: corda em vd_corda_* e as duas rodas giram juntas
            import vapor as V
            H, zt, pre, u = V.ARCO_Y, V.ARCO_CORDA, "vd_", V.ARMAS[nome]().u
        else:
            A = G["ARMAS"][nome]
            (H, zt), pre, u = G["_dis"].CORDA[nome], "", A["ponta"] / A["topo"]
        recuo = min(17, H * .55, 11 / u - zt)
        ang = round(math.degrees(math.atan(recuo / H)), 2)
        k = curva(t, puxa)
        for osso, s in (("corda_s", 1), ("corda_i", -1)):
            ossos[pre + osso] = {"rotation": [f"({k}) * {s * ang}", 0, 0], "scale": [1, f"1.0 / math.cos(({k}) * {ang})", 1]}
        if roldanas:
            ossos["vd_roda_s"] = {"rotation": [f"({k}) * -140.0", 0, 0]}
            ossos["vd_roda_i"] = {"rotation": [f"({k}) * 140.0", 0, 0]}
        return ossos
    return faz


def besta(G, t):
    """a besta desce e tomba para cravar o tripé (sem sair da tela), dá um tranco no chão e volta"""
    mao = [(0, 0, 0, 0), (.14, -.6, 1.2, -1.0), (.30, -3.2, -1.6, -.6), (.40, -3.6, -2.4, .6), (.50, -3.2, -1.4, -.4), (.58, -3.0, -1.7, 0), (.8, 0, 0, 0)]
    eixos = [curva(t, [(p[0], p[i]) for p in mao]) for i in (1, 2, 3)]
    partes = [(f"({e})", tuple(1.0 if i == k else 0.0 for i in range(3)), None) for k, e in enumerate(eixos)]
    return {"mao": {"position": G["na_mao"](partes)},
            "arma": {"rotation": [curva(t, [(0, 0), (.14, -8), (.30, 16), (.40, 24), (.50, 14), (.8, 0)]), 0,
                                  curva(t, [(0, 0), (.30, -14), (.50, 10), (.58, -8), (.8, 0)])]},
            # duas voltas de manivela enquanto a cópia se arma no chão
            "vd_manivela": {"rotation": [curva(t, [(0, 0), (.40, 0), (.70, 720), (.8, 720)]), 0, 0]}}


GESTOS = {
    # recua puxando, o arco sobe e tomba para o meio; três trancos secos, um por flecha (0,35 / 0,45 / 0,55 s)
    "arco_curto": com_camada("arco_curto", arco("arco_curto",
        mao=[(0, 0, 0, 0), (.14, .8, -1.4, -2.0), (.28, -2.8, 2.0, -.4), (.35, -2.4, 2.6, 1.8), (.42, -2.9, 2.0, -.2), (.45, -2.5, 2.6, 1.8),
             (.52, -2.9, 2.0, -.2), (.55, -2.4, 2.7, 2.0), (.70, -1.0, .2, -.6), (.9, 0, 0, 0)],
        rola=[(0, 0), (.14, 8), (.28, -24), (.55, -28), (.70, -6), (.9, 0)],
        inclina=[(0, 0), (.14, 10), (.28, -2), (.35, -11), (.42, 0), (.45, -11), (.52, 0), (.55, -14), (.70, 6), (.9, 0)],
        puxa=[(0, 0), (.14, .3), (.30, 1), (.35, .1), (.41, .9), (.45, .1), (.51, .9), (.55, 0), (.9, 0)])),
    # sobe e se aproxima devagar, treme cheio, dá o coice pesado em 1,0 s e volta
    "arco_longo": com_camada("arco_longo", arco("arco_longo",
        mao=[(0, 0, 0, 0), (.22, .4, 2.6, -.8), (.50, -2.2, 1.6, -1.4), (.80, -3.2, 2.0, -2.2), (1.0, -3.4, 2.1, -2.5), (1.06, -2.0, 3.4, 3.2),
             (1.20, -1.8, 2.2, 2.4), (1.45, -.8, -.8, .6), (1.8, 0, 0, 0)],
        rola=[(0, 0), (.22, 6), (.50, -10), (1.0, -14), (1.06, -4), (1.45, 8), (1.8, 0)],
        inclina=[(0, 0), (.22, -14), (.50, 0), (1.0, 0), (1.06, -22), (1.20, -10), (1.45, 12), (1.8, 0)],
        puxa=[(0, 0), (.22, .1), (.50, .6), (.80, .95), (1.0, 1), (1.03, 0), (1.8, 0)], treme=(.6, 1.0))),
    # puxa firme, solta em 0,4 s e dá um floreio girando o arco enquanto a flecha salta
    "arco_roldanas": com_camada("arco_roldanas", arco("arco_roldanas",
        mao=[(0, 0, 0, 0), (.14, .6, -1.0, -1.0), (.34, -1.2, -.6, -1.8), (.40, -.8, -.2, 2.4), (.55, -1.0, -1.6, .8), (.75, -.6, -.8, .4),
             (1.0, -.2, .4, 0), (1.3, .4, -.4, 0), (1.6, 0, 0, 0)],
        rola=[(0, 0), (.34, -8), (.40, -4), (.55, -16), (.75, -10), (1.0, 10), (1.3, 3), (1.6, 0)],
        inclina=[(0, 0), (.14, 8), (.34, 0), (.40, -16), (.55, -6), (.75, -10), (1.0, 6), (1.6, 0)],
        puxa=[(0, 0), (.14, .2), (.34, 1), (.40, 1), (.43, 0), (1.6, 0)])),
    "besta_manivela": com_camada("besta_manivela", besta),
}
