"""Artefato do fogo (concept opção 1): incensário de pedra com brasa e pedrinhas; ataque: serpente-dragão em S."""
import math
import numpy as np
from comum import Modelo, direcao_para_giro, hexc, juntas, liso, placa, rot_arquivo

PEDRA = placa("62473a", "7c432a", .1, 1)
ESCURA = placa("3d2a26", None, .1, 2)
FERRO = liso("4a3a38")
CLARA = placa("7d6658", "94502e", .1, 3)
PLACA = placa("4b3430", "5e3b2e", .1, 4)
PRESA = liso("f4e2c0", False)


def _fogo(cores, borda="6a1c06"):
    """magma: faixas de 3 tons que brilham, dentro de um fio escuro que não brilha"""
    a, b, c = (hexc(x) for x in cores); e = hexc(borda)

    def p(f, u, v, W, H):
        if W > 3 and H > 3 and (u in (0, W - 1) or v in (0, H - 1)): return e
        onda = (v + (u // 5) % 2 * 2) / max(1, H - 1)
        col = c if .3 < onda < .62 else b if onda <= .3 or onda < .82 else a
        if f == "up": col = b
        if f == "down": col = c
        return (col, True)
    return p


BRASA = _fogo(("f6700c", "fca81e", "ffd45a"), "8a2606")
LAVA = _fogo(("c4420a", "ee6a0c", "fba31e"))
BARRIGA = _fogo(("ea6c0c", "f99a1c", "ffc648"), "8a2c06")
LINGUA = _fogo(("a01c06", "c82c08", "e8480c"))
OLHO = lambda f, u, v, W, H: ((hexc("fff6b0"), True) if f in ("north", "east", "west") else hexc("2a1410"))


# ---------------------------------------------------------------- repouso
def repouso():
    m = Modelo()
    m.osso("lanterna", pivo=(0, 0, 0))
    m.cx("lanterna", (0, -4.9, 0), (2.8, 1.0, 2.8), ESCURA)          # pé
    m.cx("lanterna", (0, -3.9, 0), (3.6, 1.2, 3.6), PEDRA)
    m.cx("lanterna", (0, -2.7, 0), (5.2, 1.4, 5.2), PEDRA)           # bacia
    m.cx("lanterna", (0, -1.75, 0), (6.0, .8, 6.0), CLARA)           # aro da bacia
    for x in (-1, 1):                                                # duas colunas atrás: a frente fica aberta para a brasa
        m.cx("lanterna", (x * 2.3, -.15, 2.3), (1.3, 2.9, 1.3), PEDRA)
        m.cx("lanterna", (x * 2.45, -.8, -2.45), (1.2, 1.3, 1.2), ESCURA)   # dentes da borda quebrada
        m.cx("lanterna", (x * 2.6, -1.1, .2), (.9, 1.1, 1.5), PEDRA)
    m.cx("lanterna", (.3, -1.05, -2.65), (1.2, .9, .8), CLARA)
    m.osso("tampa", "lanterna", (0, 1.5, 2.3), (-9, 0, 6))           # tampa entreaberta, levantada na frente
    m.cx("tampa", (0, 1.6, 0), (6.6, .9, 6.6), CLARA)                # beiral
    m.cx("tampa", (0, 2.45, 0), (5.2, 1.0, 5.2), PEDRA)
    m.cx("tampa", (0, 3.3, 0), (3.8, .9, 3.8), CLARA)
    m.cx("tampa", (0, 4.05, 0), (2.4, .8, 2.4), ESCURA)
    m.osso("argola", "tampa", (0, 4.4, 0))
    m.cx("argola", (-1.0, 4.9, 0), (.7, 1.4, .9), FERRO)
    m.cx("argola", (1.0, 4.9, 0), (.7, 1.4, .9), FERRO)
    m.cx("argola", (0, 5.55, 0), (2.9, .8, 1.1), FERRO)
    m.osso("brasa", "lanterna", (0, -1.2, 0))
    m.cx("brasa", (0, -.9, -.2), (3.6, 1.6, 3.6), BRASA)
    m.cx("brasa", (.2, .2, -.3), (2.2, 1.4, 2.2), BRASA, giro=(0, 45, 0))
    m.cx("brasa", (-.15, 1.05, -.4), (.9, 1.3, .9), BARRIGA, giro=(0, 45, 0))
    pedras = [(-5.6, 2.4, -.6, 1.3), (-6.2, -1.4, .8, 1.6), (-4.4, -3.9, -1.6, 1.0), (5.4, 3.4, .6, 1.1), (6.3, -.6, -.9, 1.3),
              (5.0, -3.5, 1.4, 1.8), (.8, 2.0, 6.0, 1.2), (-1.2, -2.2, -6.0, .9)]
    for n, (x, y, z, t) in enumerate(pedras):
        m.osso(f"pedra_{n}", m.osso(f"orbita_{n}"), (x, y, z))
        m.cx(f"pedra_{n}", (x, y, z), (t, t, t), PEDRA if n % 2 else ESCURA, giro=(20 + 9 * n, 35 + 23 * n, 8 * n))
    B = {"lanterna": {"position": [0, "math.sin(query.anim_time*90)*0.5", 0], "rotation": [0, "math.sin(query.anim_time*45)*14", "math.sin(query.anim_time*90+40)*3"]},
         "argola": {"rotation": ["math.sin(query.anim_time*180)*12", 0, 0]},
         "tampa": {"position": [0, "math.sin(query.anim_time*180)*0.25", 0]},
         "brasa": {"scale": ["1+math.sin(query.anim_time*360)*0.12", "1+math.sin(query.anim_time*540)*0.2", "1+math.sin(query.anim_time*360)*0.12"],
                   "rotation": [0, "query.anim_time*90", 0]}}
    for n in range(8):
        v = 45 if n % 3 else 90
        B[f"orbita_{n}"] = {"rotation": [0, f"query.anim_time*{v}", 0], "position": [0, f"math.sin(query.anim_time*135+{n * 47})*0.7", 0]}
        B[f"pedra_{n}"] = {"rotation": [f"query.anim_time*{45 * (1 + n % 3)}", f"query.anim_time*{-45 if n % 2 else 45}", 0]}
    return m.forma({"flutua": {"loop": True, "animation_length": 8.0, "bones": B}})


# ---------------------------------------------------------------- ataque: serpente
N = 13
COMP = [6.5] * 9 + [6.0, 5.6, 5.2, 4.8]
LARG = [6.2, 6.7, 7.2, 7.6, 7.9, 7.6, 7.2, 6.7, 6.1, 5.3, 4.4, 3.5, 2.6]
CAB = 1.2  # escala da cabeça
# do pescoço (junto da cabeça) à ponta da cauda
REPOUSO = [(-11, 30, -12), (-9, 30, -7), (-6, 22, -6), (-3, 10, -8), (3, 5.2, -8), (9, 5.2, -3), (7, 6, 4), (0, 6, 7), (1, 6.5, 13), (7, 12, 15), (9, 24, 15)]
ARMADO = [(-8, 35, 0), (-6, 33, 6), (0, 23, 3), (-1, 11, -5), (4, 5.2, -7), (9, 5.2, -1), (7, 6, 6), (0, 6, 9), (1, 6.5, 15), (7, 12, 17), (9, 25, 17)]
BOTE = [(-2, 15, -33), (-1, 20, -25), (0, 20, -16), (2, 11, -8), (5, 5.2, -1), (-5, 5.2, 3), (-6, 5.2, 11), (2, 6, 14), (6, 9, 20), (3, 17, 22), (2, 28, 25)]
# (instante, pontos, direção do focinho, boca aberta em graus)
TEMPOS = [(0.0, REPOUSO, (-.3, -.08, -1), 22), (.15, REPOUSO, (-.3, -.08, -1), 26), (.35, ARMADO, (-.1, .2, -1), 44), (.40, None, None, 56),
          (.45, BOTE, (0, -.22, -1), 4), (.60, BOTE, (0, -.3, -1), 0), (.75, BOTE, (0, -.3, -1), 10), (.90, BOTE, (0, -.3, -1), 16)]
BOCA = 20  # abertura na pose de repouso do osso


def ataque():
    m = Modelo()
    m.osso("corpo")
    J = juntas(REPOUSO, COMP)
    giros = [direcao_para_giro(J[i] - J[i + 1]) for i in range(N)]     # cada segmento aponta para a cabeça
    for i in range(N):
        L, w = COMP[i], LARG[i]; p = J[i]
        nome = m.osso(f"seg_{i}", "corpo", p, giros[i])                # junta da frente; o corpo se estende para +z local
        meio = p + (0, 0, L / 2)
        par = i % 2 * .4
        m.cx(nome, meio, (w - .5 - par, w - par, L + 1.3), LAVA)
        m.cx(nome, meio + (0, -w * .34, 0), (w - 1.9 - par, w * .5, L + .7), BARRIGA)
        if i < 11:
            t = 1 if i % 2 else -1
            m.cx(nome, meio + (0, w / 2 + .15, .2), (w * .74, 1.8 + par, L * .74), PLACA, giro=(-8, 9 * t, 0), pivo=tuple(meio + (0, w / 2, .2)))
            m.cx(nome, meio + (t * .4, w / 2 + 1.8, L * .14), (w * .2, w * .48, L * .34), ESCURA, giro=(-34, 0, -10 * t))
            if i % 2 == 0 and 0 < i < 9:
                for s in (-1, 1):
                    m.cx(nome, meio + (s * (w / 2 - .1), .5 * s, .3), (1.4, w * .46, L * .52), PLACA, giro=(12 * s, 0, 9 * s))
    m.cx(f"seg_{N - 1}", J[N - 1] + (0, 0, COMP[-1] + 1.9), (1.7, 2.1, 3.6), BRASA)

    # cabeça: pivô no pescoço, focinho para -z local
    cg = direcao_para_giro((-.3, -.08, -1)); o = J[0]
    m.osso("cabeca", "corpo", o, cg)

    def cab(x, y, z, sx, sy, sz, tinta, giro=None, osso="cabeca", base=o):
        m.cx(osso, base + np.array((x, y, z)) * CAB, (sx * CAB, sy * CAB, sz * CAB), tinta, giro)

    def barra(a, b, l, p, tinta): m.barra("cabeca", o + np.array(a) * CAB, o + np.array(b) * CAB, l * CAB, p * CAB, tinta)

    cab(0, .7, -3.0, 7.6, 5.4, 6.4, LAVA)               # crânio
    cab(0, .5, -8.0, 5.0, 3.0, 4.6, LAVA)               # focinho
    cab(0, 1.0, -10.6, 3.8, 2.6, 1.8, BARRIGA)          # ponta
    cab(0, 2.4, -7.6, 2.4, 1.2, 3.8, PLACA)             # cana do nariz
    for s in (-1, 1):
        cab(s * 1.35, 2.0, -10.8, 1.1, 1.1, 1.3, ESCURA)                          # narinas
        cab(s * 3.95, 1.5, -4.6, .9, 1.5, 2.2, OLHO)
        cab(s * 3.6, 3.0, -4.4, 2.0, 1.3, 3.6, ESCURA, giro=(14, 0, s * -18))     # sobrancelha
        barra((s * 2.4, 3.0, -1.6), (s * 4.2, 6.6, 2.6), 1.9, 1.9, ESCURA)        # chifre
        barra((s * 4.2, 6.4, 2.4), (s * 4.8, 7.4, 8.0), 1.2, 1.2, CLARA)
        barra((s * 3.6, .2, -1.0), (s * 6.4, 1.4, 3.6), 1.1, 1.8, PLACA)          # espinho da bochecha
        cab(s * 1.9, -1.45, -9.3, .8, 1.7, .8, PRESA)
        cab(s * 2.1, -1.2, -6.9, .7, 1.2, .7, PRESA)
    cab(0, 3.75, -2.2, 3.6, 1.4, 4.2, PLACA, giro=(-12, 0, 0))
    barra((0, 3.6, -.4), (0, 6.8, 3.8), 1.2, 2.0, ESCURA)
    boca = o + np.array((0, -1.6, -1.2)) * CAB
    m.osso("mandibula", "cabeca", boca, (BOCA, 0, 0))
    j = dict(osso="mandibula", base=boca)
    cab(0, -1.0, -3.2, 5.4, 1.8, 6.6, LAVA, **j)
    cab(0, -1.1, -7.6, 3.6, 1.4, 2.8, BARRIGA, **j)
    cab(0, -.0, -4.2, 2.0, .6, 6.0, LINGUA, **j)
    cab(0, -2.2, -2.6, 3.0, .9, 3.4, PLACA, **j)                                   # queixo de pedra
    for s in (-1, 1):
        cab(s * 1.45, .35, -8.2, .7, 1.5, .7, PRESA, **j)

    return m.forma({"ataca": _clipe(J, giros, o, cg)})


def _clipe(J0, giros, o0, cg0):
    B = {f"seg_{i}": {"rotation": {}, "position": {}, "scale": {}} for i in range(N)}
    B["cabeca"] = {"rotation": {}, "position": {}, "scale": {}}
    B["mandibula"] = {"rotation": {}}
    ant = list(giros) + [cg0]
    for t, pts, mira, boca in TEMPOS:
        B["mandibula"]["rotation"][str(t)] = rot_arquivo((boca - BOCA, 0, 0))
        if pts is None: continue
        J = juntas(pts, COMP)
        for i, nome in enumerate([f"seg_{i}" for i in range(N)] + ["cabeca"]):
            cabeca = i == N
            g = direcao_para_giro(mira if cabeca else J[i] - J[i + 1]); base = cg0 if cabeca else giros[i]
            g[1] += 360 * round((ant[i][1] - g[1]) / 360); ant[i] = g
            pos = J[0] - o0 if cabeca else J[i] - J0[i]
            esc = 1.0
            if t >= .75:      # desfaz: os pedaços se soltam, sobem e encolhem, da cauda para a cabeça
                k = (t - .6) / .3; atraso = 0 if cabeca else i / N
                pos = pos + np.array([math.sin(i * 2.3) * 5, 3 + math.cos(i * 1.7) * 4, math.sin(i * 1.3) * 4]) * k
                esc = max(0.0, 1 - k * (.6 + .5 * atraso)) if t < .9 else 0.0
            B[nome]["rotation"][str(t)] = rot_arquivo([g[k] - base[k] for k in range(3)])
            B[nome]["position"][str(t)] = [round(float(v), 2) for v in pos]
            B[nome]["scale"][str(t)] = [round(esc, 2)] * 3
    B["art_raiz"] = {"scale": {"0.0": [0, 0, 0], "0.1": [1.08, 1.08, 1.08], "0.15": [1, 1, 1], "0.9": [1, 1, 1]}}
    return {"loop": "hold_on_last_frame", "animation_length": .9, "bones": B}


YAW_TIRA = 70
