"""Efeito da Sarça (magia/sarca.ts), a magia de espinhos do começo do Druida. Chamado pelo gen_vfx.py.
Uma touceira de ramos em caixas que rompe a terra, segura e se parte; nove quadros com a seiva âmbar subindo pela casca.
Todo nome começa com `dr_`."""
import math

import numpy as np
from PIL import Image

PREFIXO = "dr_"
EFEITOS: dict = {}

QUADROS = 9
DURA = 24  # ticks
# amostras de 16x16 numa textura 64x64
AMOSTRAS = ["casca", "lenho", "verde", "ponta", "farpa", "terra", "racha", "folha", "bico0", "bico1"]


def registra(V):
    def cor(s):
        return np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], float)

    def pele(k):
        rng = np.random.default_rng(1231)
        im, mer = np.zeros((64, 64, 4), np.uint8), np.zeros((64, 64, 4), np.uint8)
        mer[..., 1:] = (0, 230, 255)
        # a seiva acende no rompimento, respira e apaga quando a sarça seca
        forca = [1.0, 1.0, .92, .72, .85, .68, .55, .34, .2][k]
        ambar, ambar_claro = cor("c98a24"), cor("f0b84a")

        def poe(n, base, claro, escuro, mascara=None, veio=0.0):
            i = AMOSTRAS.index(n)
            x0, y0 = i % 4 * 16, i // 4 * 16
            a = np.tile(cor(base), (16, 16, 1))
            r = rng.random((16, 16))
            a[r < .22] = cor(escuro)
            a[r > .84] = cor(claro)
            a[:, 0::5] = a[:, 0::5] * .78          # sulcos da casca
            if veio:
                for y in range(16):
                    x = 1 + (y // 4) % 2
                    onda = .5 + .5 * math.cos((y + k * 3) / 16 * 2 * math.pi)   # o pulso sobe quadro a quadro
                    g = forca * (.35 + .65 * onda)
                    a[y, x] = a[y, x] * (1 - g * veio) + (ambar_claro if onda > .8 else ambar) * g * veio
            alfa = np.full((16, 16), 255) if mascara is None else np.where(mascara, 255, 0)
            im[y0:y0 + 16, x0:x0 + 16, :3] = np.clip(a, 0, 255)
            im[y0:y0 + 16, x0:x0 + 16, 3] = alfa

        poe("casca", "2f2a18", "453a20", "1f1a0e", veio=.75)
        poe("lenho", "3b4a20", "52632a", "2a3416", veio=.55)
        poe("verde", "356128", "4a7d34", "24441b", veio=.45)
        # o bico: madeira escura, depois osso, e âmbar fundo só no último degrau (a única luz da sarça)
        poe("bico0", "57401f", "6b5130", "443019")
        poe("bico1", "b4a078", "ccba94", "968260")
        poe("farpa", "856538", "9d7c4a", "6a4e2b")
        i = AMOSTRAS.index("ponta")
        x0, y0 = i % 4 * 16, i // 4 * 16
        sobe = np.linspace(1.0, 0.0, 16)[:, None, None]          # linha 0 = bico
        grad = cor("6e5a3a") * (1 - sobe) + cor("bd6c1e") * (.74 + .26 * forca) * sobe
        im[y0:y0 + 16, x0:x0 + 16, :3] = np.clip(grad, 0, 255)
        im[y0:y0 + 16, x0:x0 + 16, 3] = 255
        mer[y0:y0 + 16, x0:x0 + 16, 1] = np.clip(sobe[:, :, 0] ** .4 * (170 + 85 * forca), 0, 255)
        poe("terra", "4d3624", "67492f", "35251a")
        yy, xx = np.mgrid[0:16, 0:16] - 7.5
        ang, raio = np.arctan2(yy, xx), np.hypot(xx, yy)
        risco = np.zeros((16, 16), bool)
        for j, a0 in enumerate((-2.7, -1.5, -.4, .7, 1.8, 2.8)):
            torto = a0 + np.sin(raio * 1.1 + j) * .22
            d = np.abs(np.angle(np.exp(1j * (ang - torto)))) * np.maximum(raio, 1)
            risco |= (d < .75) & (raio < 7.8 - (j % 3))
        poe("racha", "24170e", "38251a", "170e08", mascara=risco | (raio < 2.6))
        folha = (np.abs(xx) / 7.5 + np.abs(yy) / 4.0) < 1.0
        poe("folha", "677f47", "869e5e", "485a31", mascara=folha)
        return Image.fromarray(im), Image.fromarray(mer)

    def cx(mat, x, y, z, w, hh, d, rot=None, piv=None):
        i = AMOSTRAS.index(mat)
        u0, v0 = i % 4 * 16, i // 4 * 16

        def face(a, b):
            if mat == "ponta":
                return {"uv": [u0, v0], "uv_size": [2, 16]}      # o degradê inteiro em cada face
            if mat in ("racha", "folha"):
                return {"uv": [u0, v0], "uv_size": [16, 16]}
            return {"uv": [u0, v0], "uv_size": [max(1, min(16, round(a * 2))), max(2, min(16, round(b * 2)))]}
        c = {"origin": [round(x, 2), round(y, 2), round(z, 2)], "size": [w, hh, d],
             "uv": {"north": face(w, hh), "south": face(w, hh), "east": face(d, hh), "west": face(d, hh), "up": face(w, d), "down": face(w, d)}}
        if rot:
            c["rotation"] = list(rot)
            c["pivot"] = [round(v, 2) for v in piv]
        return c

    ossos = [V.RAIZ]
    anim = {}
    t = "query.life_time"

    # o chão racha antes de tudo
    ossos.append({"name": "racha", "parent": "raiz", "pivot": [0, 0, 0], "cubes": [
        {"origin": [-9, .35, -9], "size": [18, 0, 18], "uv": {"up": {"uv": [AMOSTRAS.index("racha") % 4 * 16, 16], "uv_size": [16, 16]}}}]})
    anim["racha"] = {"scale": f"{t} < 0.08 ? 0.45 + {t} * 7.0 : ({t} < 0.95 ? 1.0 : math.max(0.0, 1.0 - ({t} - 0.95) * 4.0))"}

    # ramos: (x, z, giro, tombo para fora, escala, atraso)
    RAMOS = [(0.0, 0.0, 10, 10, 1.0, 0.0), (-5.0, -2.0, -75, 34, .82, .03), (5.0, -1.0, 80, 30, .86, .05),
             (-2.0, 3.6, -160, 38, .66, .07)]
    for n, (x, z, giro, tombo, k, atraso) in enumerate(RAMOS):
        u = f"math.max(0.0, {t} - {atraso})"
        sai = f"math.max(0.0, {t} - {0.82 + atraso})"           # quando se parte
        pe = f"e{n}"
        ossos.append({"name": pe + "g", "parent": "raiz", "pivot": [x, 0, z], "rotation": [0, giro, 0]})
        ossos.append({"name": pe, "parent": pe + "g", "pivot": [x, 0, z], "rotation": [-tombo, 0, 0], "cubes": []})
        # sobe rápido, passa um pouco do ponto e assenta
        sobe = f"{u} < 0.11 ? -14.0 + {u} * 145.0 : ({u} < 0.2 ? 1.95 - ({u} - 0.11) * 21.6 : -{sai} * {sai} * 90.0)"
        anim[pe] = {"position": [0, sobe, 0], "scale": f"{t} < {atraso} ? 0.0 : ({sai} < 0.22 ? 1.0 : math.max(0.0, 1.0 - ({sai} - 0.22) * 7.0))"}
        y, pai = 0.0, pe
        larg = [3.1 * k, 2.3 * k, 1.5 * k]
        alto = [5.4 * k, 4.6 * k, 3.8 * k]
        curva = [0, 17, 24]
        for s, mat in enumerate(("casca", "lenho", "verde")):
            nome = f"{pe}s{s}"
            w, hh = round(larg[s], 2), round(alto[s], 2)
            cubos = [cx(mat, x - w / 2, y - .7, z - w / 2, w, round(hh + 1.0, 2), w)]
            # um acúleo por gomo: pé grosso enterrado na casca e bico fino, os dois no mesmo giro, virados para a ponta do ramo
            lado = 1 if (n + s // 2) % 2 == 0 else -1
            fy = y + hh * (.55, .45, .4)[s]
            g1, g2 = round(max(.75, 1.0 * k), 2), round(max(.35, .45 * k), 2)
            c1, c2 = round(1.2 * k + .45, 2), round(1.25 * k, 2)
            no_x = (s + n) % 2 == 0
            borda = (x if no_x else z) + lado * (w / 2 - .25)
            for mat, ini, comp, gr, alto_ in (("farpa", 0.0, c1, g1, fy), ("bico1", c1 - .1, c2, g2, fy + g1 - g2)):
                de = borda + ini if lado > 0 else borda - ini - comp
                if no_x:
                    cubos.append(cx(mat, de, alto_, z - gr / 2, comp, gr, gr, (0, 0, -lado * 38), (borda, fy, z)))
                else:
                    cubos.append(cx(mat, x - gr / 2, alto_, de, gr, gr, comp, (lado * 38, 0, 0), (x, fy, borda)))
            ossos.append({"name": nome, "parent": pai, "pivot": [x, round(y, 2), z], "cubes": cubos})
            if s:
                sinal = 1 if (n + s) % 3 else -1
                anim[nome] = {"rotation": [f"-{curva[s]} * math.min(1.0, {u} / 0.3) + math.sin({u} * 520.0 + {n * 70 + s * 40}) * 2.5 - {sai} * {150 + 60 * s}", 0,
                                           f"{sinal * 13} * math.min(1.0, {u} / 0.3) + {sai} * {sinal * 190}"],
                              "position": [0, f"-{sai} * {sai} * {22 * s}", 0]}
            y += hh
            pai = nome
        sinal = 1 if (n + 2) % 3 else -1
        for j, (mat, gr, comp) in enumerate((("bico0", 1.05, 1.3), ("bico1", .7, 1.15), ("ponta", .4, 1.25))):
            gr, comp = round(max(.3, gr * k), 2), round(comp * k, 2)
            nome = f"{pe}p{j}"
            ossos.append({"name": nome, "parent": pai, "pivot": [x, round(y, 2), z], "rotation": [-7 - 3 * j, 0, sinal * 5], "cubes": [
                cx(mat, x - gr / 2, y - .3, z - gr / 2, gr, round(comp + .3, 2), gr)]})
            y += comp
            pai = nome
        if n < 3:
            fy = (4.2, 2.8, 3.6)[n] * k
            lado = -1 if n == 2 else 1
            px = x + lado * 1.1 * k
            ossos.append({"name": pe + "f", "parent": pe, "pivot": [px, round(fy, 2), z], "cubes": [
                cx("folha", px if lado > 0 else px - 6.6, fy, z - 3.3, 6.6, 0, 6.6, (0, 0, -lado * 16), (px, fy, z))]})
            anim[pe + "f"] = {"scale": f"math.min(1.0, math.max(0.0, {u} - 0.12) * 6.0)"}

    # torrões que saltam quando o chão abre
    rng = np.random.default_rng(77)
    for n in range(7):
        a = n / 7 * 2 * math.pi + rng.uniform(-.3, .3)
        lado = round(float(rng.uniform(.9, 1.7)), 2)
        x, z = round(math.cos(a) * 4.0, 2), round(math.sin(a) * 4.0, 2)
        alc, alt, dur = float(rng.uniform(5, 10)), float(rng.uniform(4, 8)), float(rng.uniform(.26, .4))
        o = f"t{n}"
        ossos.append({"name": o, "parent": "raiz", "pivot": [x, lado / 2, z], "cubes": [cx("terra", x - lado / 2, 0, z - lado / 2, lado, lado, lado)]})
        u = f"math.min(1.0, {t} / {dur:.2f})"
        anim[o] = {"position": [f"{math.cos(a) * alc:.2f} * {u}", f"{alt * 4:.2f} * {u} * (1.0 - {u})", f"{math.sin(a) * alc:.2f} * {u}"],
                   "rotation": [f"{u} * {200 + n * 40}", f"{u} * {90 + n * 25}", 0],
                   "scale": f"{t} < {dur:.2f} ? 1.0 : math.max(0.0, 1.0 - ({t} - {dur:.2f}) * 2.5)"}

    peles = [pele(k) for k in range(QUADROS)]
    EFEITOS["dr_espinhos"] = dict(quadros=[p[0] for p in peles], mers=[p[1] for p in peles], tam=(64, 64), dura=DURA, material="entity_alphatest", bones=ossos, anim=anim)
