"""Efeitos dos bardos (magia/bardo*.ts chama por estes nomes). Tudo fino e vazado: nada tapa o inimigo, nem em 1ª pessoa.
O gerador lê este módulo sozinho (art/vfx/magia_*.py). Os efeitos nascem nos pés de quem toca, virados para onde ele olha."""
import math
import numpy as np


def efeitos(V):
    h = V.h
    TEMPESTADE = h("ffffff f0dcff c894ff 9c56ee 6c2cb8 3c1672")
    BRONZE = h("fffbe8 ffe9a8 f4c254 c48a28 7e5410 3e2806")
    LINHO = h("ffffff fff6e2 eedfc0 d8a878 a0502e 601e10")

    def grade(W, H):
        y, x = np.mgrid[0:H, 0:W] + .5
        return x, y

    def quadros(n, W, H, calor, pal, vazio=True):
        out = [V.pinta(np.clip(calor(k, k / max(1, n - 1)), 0, 1), pal) for k in range(n)]
        return out + [V.Image.new("RGBA", (W, H))] if vazio else out

    def poe(c, mascara, v): c[:] = np.where(mascara, np.maximum(c, v), c)

    def plano_em(nome, lado, tex, y, z):
        """folha deitada com o centro `z` px à frente (z negativo) do ponto em que o efeito nasce"""
        p = V.plano(nome, lado, tex, y=y, pai="raiz")
        p["cubes"][0]["origin"][2] += z
        p["pivot"] = [0, y, z]
        return p

    # ---------------- acorde: arcos de som que saem em leque, deitados na altura do peito ----------------
    T = 96

    def cone(k, t):
        x, y = grade(T, T)
        dx, dy = x - T / 2, T - y                       # o alto da textura aponta para a frente
        r, a = np.hypot(dx, dy), np.degrees(np.arctan2(dx, np.maximum(dy, 1e-3)))
        c = np.zeros((T, T))
        for i, (atraso, forca) in enumerate(((0.0, 1.0), (.2, .7), (.4, .45))):
            raio = (t - atraso) * 1.15 * (T - 6)
            if raio < 6 or raio > T - 3: continue
            onda = raio + 1.6 * np.sin(np.radians(a * 11 + i * 90))
            poe(c, (np.abs(r - onda) < 1.5) & (np.abs(a) < 36), forca)
            poe(c, (np.abs(r - onda + 2.6) < .8) & (np.abs(a) < 30), forca * .45)
            for lado in (-36, 36):                      # as pontas do leque, em raio
                px, py = T / 2 + math.sin(math.radians(lado)) * raio, T - math.cos(math.radians(lado)) * raio
                poe(c, (np.abs(x - px) < 1.6) & (np.abs(y - py) < 3.4), 1.0 * forca)
        return c

    # ---------------- tambores: um anel fino que corre rente ao chão ----------------
    R = 128

    def anel(k, t):
        x, y = grade(R, R)
        dx, dy = x - R / 2, y - R / 2
        r, a = np.hypot(dx, dy), np.arctan2(dy, dx)
        c = np.zeros((R, R))
        raio = (.12 + .86 * (1 - (1 - t) ** 2)) * (R / 2 - 4)
        treme = 1.7 * np.sign(np.sin(a * 17 + k * 2)) * np.abs(np.sin(a * 7 + k))
        poe(c, np.abs(r - raio - treme) < 1.3, 1.0 - .5 * t)
        poe(c, (np.abs(r - raio * .82) < .7) & (np.sin(a * 12 + k) > .2), .6 - .3 * t)
        if t > .7: c = np.where(np.sin(a * 23) > 1.4 - t * 1.6, c, 0)
        return c

    # ---------------- sinos: a badalada à frente, aros que se abrem e um sininho por cima ----------------
    S = 80

    def badalada(k, t):
        x, y = grade(S, S)
        dx, dy = x - S / 2, y - S / 2
        r, a = np.hypot(dx, dy), np.arctan2(dy, dx)
        c = np.zeros((S, S))
        for atraso, forca in ((0.0, .9), (.3, .55)):
            raio = 6 + (t - atraso) * 42
            if t < atraso or raio > S / 2 - 2: continue
            poe(c, (np.abs(r - raio) < .8) & (np.abs(np.sin(a * 2 + atraso * 9)) > .34), forca)
        return c

    B = 32

    def sininho(k, t):
        x, y = grade(B, B)
        dx = x - B / 2 - math.sin(k * 1.5) * 3 * (y / B)
        meia = 4 + 7 * np.clip((y - 8) / 16, 0, 1) ** 2
        c = np.zeros((B, B))
        corpo = (y > 8) & (y < 24) & (np.abs(dx) < meia)
        poe(c, corpo & (np.abs(dx) > meia - 2), .85)
        poe(c, corpo & (y < 11), .9)
        poe(c, (y >= 24) & (y < 26.5) & (np.abs(dx) < 13), 1.0)
        poe(c, np.hypot(dx, y - 29) < 2.4, .7)
        poe(c, (np.hypot(dx, y - 6) < 3.4) & (np.hypot(dx, y - 6) > 1.6), .6)
        if t > .7: c = np.where(((x // 2 + y // 2) % 2) == 0, c, 0)
        return c

    # ---------------- corda: um fio esticado entre dois alvos, vibrando ----------------
    CW, CH = 16, 128

    def fio(k, t):
        x, y = grade(CW, CH)
        c = np.zeros((CH, CW))
        fase = k * math.pi / 2
        env = np.sin(math.pi * y / CH)
        eixo = CW / 2 + 3.6 * env * np.sin(y / CH * math.pi * 6) * math.cos(fase)
        poe(c, np.abs(x - eixo) < 1.1, .92)
        poe(c, np.abs(x - eixo) < .55, 1.0)
        poe(c, (np.abs(x - CW / 2) < .5) & ((y.astype(int) // 3) % 2 == 0), .42)
        for q in (0, 1, 2):                                        # nós de luz que correm pelo fio
            yy = ((k / 6 + q / 3) % 1) * CH
            poe(c, (np.abs(y - yy) < 2.5) & (np.abs(x - eixo) < 2.6 - np.abs(y - yy) * .7), 1.0)
        return c

    # ---------------- pauta: três linhas de música com notas, girando em volta de quem toca ----------------
    PW, PH = 192, 32

    def pauta(k, t):
        x, y = grade(PW, PH)
        c = np.zeros((PH, PW))
        ond = 3.0 * np.sin((x / PW * 4 + k / 8) * 2 * math.pi)
        for i, yl in enumerate((12, 18, 24)):
            poe(c, (np.abs(y - yl - ond) < .6) & (((x + i * 17) % 48) < 30), .5)
        for i in range(8):
            px = i * PW / 8 + 9
            py = (12, 24, 18, 12, 18, 24, 12, 18)[i] + 3.0 * math.sin((px / PW * 4 + k / 8) * 2 * math.pi) - (2 if (k + i * 3) % 8 < 4 else 0)
            cabeca = ((x - px) / 2.8) ** 2 + ((y - py) / 2.1) ** 2 < 1
            poe(c, cabeca, 1.0)
            poe(c, (np.abs(x - px - 2.4) < .7) & (y > py - 10) & (y <= py), .9)
            if i % 3 == 0: poe(c, (x > px + 2.4) & (x < px + 6.5) & (np.abs(y - (py - 10 + (x - px - 2.4))) < 1.1), .9)
        return c

    out = {}
    out["mg_acorde"] = dict(quadros=quadros(8, T, T, cone, TEMPESTADE), tam=(T, T), dura=9, anim={"raiz": {"scale": 1.0}},
                            bones=[V.RAIZ, plano_em("a", 96, T, 17, -32)])
    out["mg_onda_tambor"] = dict(quadros=quadros(9, R, R, anel, TEMPESTADE), tam=(R, R), dura=10, anim={"raiz": {"scale": 1.0}},
                                 bones=[V.RAIZ, plano_em("a", 128, R, 1.2, 0)])
    out["mg_sino"] = dict(quadros=quadros(9, S, S, badalada, BRONZE), tam=(S, S), dura=11, anim={"raiz": {"scale": 1.0}},
                          bones=[V.RAIZ, V.pe("a", 42, 42, S, S, 0, (0, -1, 0))])
    # a corda é comprida: segue a mira e estica até o outro alvo (magia/efeitos.ts liga)
    out["mg_corda"] = dict(quadros=quadros(4, CW, CH, fio, LINHO, vazio=False), laco=14, tam=(CW, CH), dura=16, longo=True,
                           anim={"deita": {"rotation": ["query.property('fendas:inclina')", 0, 0]},
                                 "estica": {"scale": [1.0, "query.property('fendas:longe') * 16.0 / 64.0", 1.0]}},
                           bones=[V.RAIZ, {"name": "deita", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [90, 0, 0]},
                                  {"name": "estica", "parent": "deita", "pivot": [0, 0, 0]}] + [V.pe(f"p{i}", 6, 64, CW, CH, g, pai="estica") for i, g in enumerate((0, 90))])
    out["mg_pauta"] = dict(quadros=quadros(8, PW, PH, pauta, TEMPESTADE, vazio=False), laco=8, tam=(PW, PH), dura=24,
                           bones=[V.RAIZ, V.aro("a", 17, 9, 5, PW, PH, 16, "raiz")], anim={"raiz": V.giro(55)})
    # o sininho é um segundo efeito dentro do mesmo: vai na própria textura da badalada, no alto
    base = out["mg_sino"]["quadros"]
    for k, q in enumerate(base[:-1]):
        s = V.pinta(np.clip(sininho(k, k / 8), 0, 1), BRONZE).resize((24, 24), 0)
        q.alpha_composite(s, ((S - 24) // 2, 0))
    return out
