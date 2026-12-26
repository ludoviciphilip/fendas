"""Rainha da Lua: os cinco efeitos da luz e do gelo lunar (as regras decidem quando usar; src/core/vfx.ts e magia/vfx_segue.ts).

mg_estrela_lua  estrela de quatro pontas parada no ar (laço; `apaga` tira)
mg_feixe_lua    fio de gelo entre duas estrelas (laço; `estica`, até 24 blocos)
mg_queda_lua    lança de cristal que cai e crava no ponto (nasça no chão)
mg_espinho_lua  espinhos de gelo brotando em volta do ponto, o miolo fica vazio (nasça no chão)
mg_arco_lua     arco curto de gelo à frente do cajado (nasça nos olhos; `estica(..., false)` inclina com a mira)
Nada deitado no chão em círculo e nada cheio: quem está no alvo continua à vista."""
import importlib.util, math
from pathlib import Path
from PIL import Image

_s = importlib.util.spec_from_file_location("mg_comum", Path(__file__).with_name("mg_comum.py"))
mg_comum = importlib.util.module_from_spec(_s); _s.loader.exec_module(mg_comum)
TAU = math.tau
GELO = "ffffff e8f8ff bfe6fb 84bdea 5484c4 2b4478"


def _cor(h, a=255): return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


P = [_cor(c) for c in GELO.split()]


def _tela(w, h): return Image.new("RGBA", (w, h))


def _ponto(im, x, y, c):
    if 0 <= x < im.width and 0 <= y < im.height: im.putpixel((int(x), int(y)), c)


def estrela(N=8, T=32):
    """quatro pontas finas com miolo branco; respira e solta um brilho que gira"""
    qs = []
    for k in range(N):
        im = _tela(T, T); f = k / N; r = 13.0 + 2.2 * math.sin(TAU * f)
        for y in range(T):
            for x in range(T):
                px, py = x + .5 - T / 2, y + .5 - T / 2; ax, ay = abs(px), abs(py)
                v = max(1 - ay / r - ax * .34, 1 - ax / (r * .82) - ay * .34)          # as quatro pontas
                m = 1 - (ax + ay) / (5.2 + .8 * math.sin(TAU * f + 1))                 # o miolo em losango
                d = max(v, m)
                if d > 0: _ponto(im, x, y, P[0] if m > .3 else P[1] if d > .45 else P[2] if d > .2 else P[3])
                elif (ax + ay) < r * .72 and abs(ax - ay) < .8 and (x + y) % 2 == 0: _ponto(im, x, y, P[3])   # raios curtos nas diagonais
        for i in range(3):
            a = TAU * (f + i / 3); _ponto(im, T / 2 + math.cos(a) * 9, T / 2 + math.sin(a) * 9, P[1])
        qs.append(im)
    return qs


def feixe(N=8, W=8, H=16):
    """um elo de 1 bloco: fio branco no meio, casca azul rala e cacos que correm"""
    qs = []
    for k in range(N):
        im = _tela(W, H); d = int(k * H / N)
        for y in range(H):
            v = (y + d) % H
            meia = 1.6 + .7 * math.sin(TAU * v / 8)
            for x in range(W):
                ax = abs(x + .5 - W / 2)
                if ax < 1: _ponto(im, x, y, P[0] if v % 8 < 5 else P[1])
                elif ax < meia: _ponto(im, x, y, P[2])
                elif ax < meia + 1 and (x + v) % 2 == 0: _ponto(im, x, y, P[4])
        for x, v, c in ((0, 3, 1), (7, 11, 1), (1, 9, 3), (6, 1, 3)):
            _ponto(im, x, (v - d) % H, P[c]); _ponto(im, x, (v - d + 1) % H, P[c])
        qs.append(im)
    return qs


def _cristal(im, cx, topo, base, meia, ponta_cima=False, brilho=0):
    """prisma facetado: metade clara, metade funda, aresta branca e contorno; `ponta` embaixo (ou em cima)"""
    alto = base - topo
    for y in range(int(topo), int(base)):
        k = (y + .5 - topo) / alto
        if ponta_cima: k = 1 - k
        # k = 0 no cabo, 1 na ponta
        m = meia * (min(1, (1 - k) * 2.6) if k > .55 else min(1, .55 + k * 2.2))
        for x in range(int(cx - meia - 1), int(cx + meia + 2)):
            dx = x + .5 - cx
            if abs(dx) > m: continue
            c = P[5] if abs(dx) > m - 1 else P[0] if abs(dx + m * .12) < .6 else P[1] if dx < 0 else P[3]
            if 0 < abs(dx) < m - 1 and int(k * 9 + (dx < 0) * .5 + brilho) % 4 == 0 and dx > 0: c = P[2]
            _ponto(im, x, y, c)


def queda(N=16):
    """atlas 72x96: a lança (0..24) e o estilhaço no chão (24..72, 72..96); cai nos primeiros 0,3 s"""
    qs = []
    seg = 1.6
    for k in range(N - 1):
        t = k * (seg - .05) / (N - 1)
        im = _tela(72, 96)
        some = max(0.0, (t - 1.05) / .45)
        _cristal(im, 12, 14, 96, 8.0, brilho=k * .3)
        _cristal(im, 4.5, 30, 62, 3.0, ponta_cima=True)                        # farpas do cabo
        _cristal(im, 19.5, 24, 56, 3.0, ponta_cima=True)
        for y in range(0, 16):                                                  # rastro de luz na queda
            if t < .35:
                for x in (6, 11, 12, 17):
                    if (y + x + k) % 3: _ponto(im, x, y, P[1] if x in (11, 12) else P[3])
        if some:
            for y in range(96):
                for x in range(24):
                    if ((x // 2) * 7 + (y // 3) * 13) % 10 < some * 10: _ponto(im, x, y, (0, 0, 0, 0))
        if t >= .28:
            a = min(1.0, (t - .28) / .45)
            for i, (lado, alt, inc) in enumerate(((-1, 17, 1.0), (1, 15, .9), (-1, 9, 2.2), (1, 10, 2.0), (-1, 22, .45), (1, 20, .5))):
                comp = alt * min(1, a * 1.8)
                for s in range(int(comp)):
                    x = 48 + lado * (4 + s * inc * .55 + a * 5); y = 95 - s
                    if a > .75 and (s + i) % 3 == 0: continue
                    g = max(1, int((1 - s / max(1, comp)) * 3))
                    for q in range(g): _ponto(im, x + lado * q, y, P[0] if s < comp * .25 else P[1] if q == 0 else P[3])
            if a < .5:
                for x in range(27, 70, 2): _ponto(im, x, 95, P[0]); _ponto(im, x + 1, 94, P[2])
        qs.append(im)
    return qs + [_tela(72, 96)]


def espinho(N=14, W=16, H=32):
    qs = []
    for k in range(N - 1):
        im = _tela(W, H); f = k / (N - 2)
        _cristal(im, 8, 1, H, 5.0, ponta_cima=True, brilho=k * .4)
        _cristal(im, 3.5, 17, H, 2.6, ponta_cima=True)
        _cristal(im, 12.8, 20, H, 2.4, ponta_cima=True)
        if f > .72:      # desfaz-se de cima para baixo
            corte = (f - .72) / .28
            for y in range(H):
                for x in range(W):
                    if ((x // 2) * 5 + (y // 2) * 11) % 9 < corte * 11 - y / H * 3: _ponto(im, x, y, (0, 0, 0, 0))
        qs.append(im)
    return qs + [_tela(W, H)]


def arco(N=8, W=64, H=32):
    """crescente fino que varre da direita para a esquerda, pontas em agulha"""
    qs = []
    for k in range(N - 1):
        im = _tela(W, H); f = k / (N - 2)
        cabeca = min(1.0, .35 + f * 1.3); cauda = max(0.0, f * 1.35 - .45)
        for y in range(H):
            for x in range(W):
                px, py = x + .5 - W / 2, y + .5
                d = math.hypot(px / 1.0, py - 36)                              # arco de raio 33 centrado embaixo
                u = (math.degrees(math.atan2(36 - py, -px))) / 180.0           # 0 na direita da tela ... 1 na esquerda
                if not (.08 < u < .92): continue
                s = (u - .08) / .84
                if not cauda <= s <= cabeca: continue
                largo = 7.5 * math.sin(math.pi * min(1, max(0, (s - cauda) / max(.05, cabeca - cauda)))) ** .8 * (1 - f * .55)
                q = 33 - d
                if not 0 <= q < largo: continue
                if f > .55 and (x * 7 + y * 3) % 11 < (f - .55) * 18: continue
                _ponto(im, x, y, P[0] if q < 1.6 else P[1] if q < largo * .45 else P[2] if q < largo * .72 else P[4])
        for i in range(5):
            u = .15 + i * .17
            if cauda < u < cabeca + .1:
                a = math.pi * (1 - (.08 + u * .84)); r = 35 + (i % 2) * 2 + f * 3
                _ponto(im, W / 2 + math.cos(a) * r, 36 - math.sin(a) * r, P[1])
        qs.append(im)
    return qs + [_tela(W, H)]


def efeitos(V):
    K = mg_comum.carrega(V); R = V.RAIZ
    face = lambda u, v, w, h: {"north": {"uv": [u, v], "uv_size": [w, h]}}

    def placa(nome, pai, x, y, z, larg, alt, uv, giro=0, inclina=0, pivo=None, rola=0):
        return {"name": nome, "parent": pai, "pivot": list(pivo or (x, y, z)), "rotation": [inclina, giro, rola],
                "cubes": [{"origin": [x - larg / 2, y, z], "size": [larg, alt, 0], "uv": face(*uv)}]}

    vida = "query.life_time"
    nasce = lambda ent=.18: f"math.min(1.0, {vida} / {ent})"

    # estrela: centrada no ponto em que nasce
    estrelinha = dict(quadros=estrela(), laco=10, tam=(32, 32), dura=240,
                      bones=[R, K.osso("corpo")] + [placa(f"p{i}", "corpo", 0, -10, 0, 20, 20, (0, 0, 32, 32), giro=i * 90, pivo=(0, 0, 0)) for i in range(2)],
                      anim={"corpo": {"scale": f"{K.nasce_morre(240, .25, .3)} * (1.0 + math.sin({vida} * 260.0) * 0.07)",
                                      "rotation": [0, f"{vida} * 25.0", 0], "position": [0, f"math.sin({vida} * 110.0) * 0.6", 0]}})

    fio = K.liame(feixe(), 5, 8, 16, 240, n=24)

    lanca = dict(quadros=queda(), tam=(72, 96), dura=32,
                 bones=[R, K.osso("cai")] + [placa(f"l{i}", "cai", 0, -6, -12, 21, 72, (0, 0, 24, 96), giro=i * 90 + 20, pivo=(0, 0, -12)) for i in range(2)]
                 + [K.osso("chao")] + [placa(f"e{i}", "chao", 0, 0, 0, 34, 17, (24, 72, 48, 24), giro=i * 90 + 65, pivo=(0, 0, 0)) for i in range(2)],
                 anim={"cai": {"position": [0, f"math.max(0.0, 1.0 - {vida} / 0.3) * math.max(0.0, 1.0 - {vida} / 0.3) * 150.0 + math.max(0.0, 1.0 - {vida} / 0.3) * 20.0", 0],
                               "rotation": [0, 0, f"{vida} < 0.3 ? 0.0 : math.sin({vida} * 2200.0) * math.max(0.0, 0.55 - {vida}) * 9.0"]},
                       "chao": {"scale": f"{vida} < 0.28 ? 0.0 : math.min(1.0, 0.45 + ({vida} - 0.28) * 4.0)"}})

    # espinhos em roda: o miolo (onde está o alvo) fica livre
    ossos, anim = [R], {}
    for i, (ang, raio, alt, t0) in enumerate(((38, 25, 24, .00), (78, 29, 18, .07), (122, 24, 27, .03), (180, 27, 22, .10), (238, 24, 26, .02), (282, 30, 19, .08), (322, 24, 21, .05))):
        a = math.radians(ang); x, z = round(math.sin(a) * raio, 2), round(math.cos(a) * raio, 2)
        ossos.append({"name": f"s{i}", "parent": "raiz", "pivot": [x, 0, z], "rotation": [14, ang, 0]})   # tombado para fora
        ossos += [placa(f"s{i}_{n}", f"s{i}", x, -1, z, alt * .5, alt, (0, 0, 16, 32), giro=n * 90) for n in range(2)]
        sobe = f"math.clamp(({vida} - {t0}) / 0.14, 0.0, 1.0)"
        anim[f"s{i}"] = {"scale": [f"{vida} < {t0} ? 0.0 : 1.0", f"{sobe} * (1.0 + 0.25 * math.sin({sobe} * 180.0))", f"{vida} < {t0} ? 0.0 : 1.0"]}
    espinhos = dict(quadros=espinho(), tam=(16, 32), dura=30, bones=ossos, anim=anim)

    # arco: placa em pé à frente, abaixo da mira; `mira` acompanha a inclinação
    cajado = dict(quadros=arco(), tam=(64, 32), dura=8, longo=True,
                  bones=[R, K.osso("mira"), K.osso("vai", "mira"), placa("a", "vai", 0, -20, -26, 30, 14, (0, 0, 64, 32), inclina=-14, pivo=(0, -13, -26))],
                  anim={"mira": {"rotation": ["query.property('fendas:inclina')", 0, 0]},
                        "vai": {"position": [0, 0, f"-math.min(1.0, {vida} / 0.3) * 10.0"], "scale": f"math.min(1.0, 0.7 + {vida} * 2.0)"}})

    return {"mg_estrela_lua": estrelinha, "mg_feixe_lua": fio, "mg_queda_lua": lanca, "mg_espinho_lua": espinhos, "mg_arco_lua": cajado}
