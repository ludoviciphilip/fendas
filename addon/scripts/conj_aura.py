"""Desenho da conjuração no jogador (chamado por gen_aura.py): 3ª pessoa no corpo, 1ª pessoa no cajado e no selo.

O servidor diz só duas coisas (magia/conjuracao.ts):
  fendas:conj    0 = nada; 1 + domínio * 5 + força enquanto conjura (ou sustenta)
  fendas:conj_t  quantos ticks a conjuração dura (o cliente mede o avanço); 201 + domínio * 5 + força = acabou de soltar
Todo o resto é Molang: um relógio próprio (delta_time somado desde a última mudança), sem controlador de animação.
1ª pessoa: o jogo só dá um lugar calibrado para desenhar, o attachable do item na mão (ver_primeira.py). As placas ficam
presas ao osso `mao`, desviradas para encarar a câmera e postas em coordenadas de tela; o centro nunca é coberto."""
import json
import math

import numpy as np

N, DT = 6, .1
FIO, PE, ALTO = (10, 48), (16, 16), (24, 64)
BRACO, MOLDURA, PECA = (8, 24), (12, 16), (16, 16)
Y_PE, Y_ALTO = FIO[1], FIO[1] + PE[1]
Y_BRACO = Y_ALTO + ALTO[1]
Y_PECA, Y_CACO = Y_BRACO + BRACO[1], Y_BRACO + BRACO[1] + PECA[1]
TW, TH = ALTO[0] * N, Y_CACO + PECA[1]
X_MOLDURA = BRACO[0] * N

# o que cada recorte do atlas é: (u do quadro q, v, largura, altura)
TEX = {"fio": lambda q: (q * FIO[0], 0, *FIO), "pe": lambda q: (q * PE[0], Y_PE, *PE), "alto": lambda q: (q * ALTO[0], Y_ALTO, *ALTO),
       "braco": lambda q: (q * BRACO[0], Y_BRACO, *BRACO), "moldura": lambda q: (X_MOLDURA, Y_BRACO, *MOLDURA),
       "peca": lambda q: (q * PECA[0], Y_PECA, *PECA), "caco": lambda q: (q * PECA[0], Y_CACO, *PECA)}

PROP, PROP_T = "query.property('fendas:conj')", "query.property('fendas:conj_t')"
r3 = lambda v: round(float(v), 3)


def relogio(p=PROP, pt=PROP_T):
    """pre_animation comum ao jogador e aos attachables (relógio por delta_time). v.fendas_cj_: c conj, n conj_t, s segundos desde a mudança,
    v domínio*5+força, f força, p avanço 0..1, fim clímax 0..1 (último meio segundo), sol clarão de soltar 0..1 (1 = acabou),
    caco estilhaço da cancelada 0..1"""
    V = "variable.fendas_cj_"
    casa = f"({V}c > 0 && {V}n > 0 && {V}n <= 200)"
    return [
        f"{V}c = {p};",
        f"{V}n = {pt};",
        f"{V}key = {V}c * 1024 + {V}n;",
        f"{V}novo = {V}key != ({V}k ?? 0);",
        # sumiu no meio do canto, sem clarão de soltar: a magia foi cancelada
        f"{V}des = {V}novo ? ({V}key == 0 && ({V}vivo ?? 0) > 0) : ({V}des ?? 0);",
        f"{V}k = {V}key;",
        f"{V}vivo = {casa};",
        f"{V}s = {V}novo ? 0.0 : ({V}s ?? 0.0) + query.delta_time;",
        f"{V}v = {V}n > 200 ? {V}n - 201 : ({V}c > 0 ? {V}c - 1 : ({V}v ?? 0));",
        f"{V}f = math.mod({V}v, 5);",
        f"{V}p = {casa} ? math.clamp({V}s * 20 / math.max(1, {V}n), 0, 1) : 1;",
        f"{V}fim = {casa} ? math.clamp(({V}s - {V}n / 20 + 0.5) * 2.5, 0, 1) : 0;",
        f"{V}sol = {V}n > 200 ? math.clamp({V}s / 0.35, 0, 1) : 1;",
        f"{V}caco = {V}des ? math.clamp({V}s / 0.4, 0, 1) : 1;",
        f"{V}on = {V}c > 0 || {V}sol < 1 || {V}caco < 1;",
    ]


v_ = lambda n: f"v.fendas_cj_{n}"
P_, F_, S_, FIM, SOL, CACO = v_("p"), v_("f"), v_("s"), v_("fim"), v_("sol"), v_("caco")
VIVO = f"({v_('c')} > 0)"
SOLTOU = f"({SOL} < 1)"
cresce = lambda de, ate, base=0.0: f"({r3(base)} + {r3(1 - base)} * math.clamp(({P_} - {de}) / {r3(ate - de)}, 0, 1))"


def quadros_chave(i):
    um, zero = [1, 1, 1], [0, 0, 0]
    k = {"0.0": um if i == 0 else zero}
    if i: k[f"{i * DT:.2f}"] = {"pre": zero, "post": um}
    if i < N - 1: k[f"{(i + 1) * DT:.2f}"] = {"pre": um, "post": zero}
    return k


def face_uv(tex, q):
    u, v, w, h = TEX[tex](q)
    return {"uv": [u, v], "uv_size": [w, h]}


class Modelo:
    """junta ossos; `peca` cria um grupo que se mexe (nome) e, dentro, um osso por quadro de textura"""

    def __init__(self):
        self.ossos, self.quadros = [], {}

    def osso(self, nome, pai, pivo, cubos=(), rot=None):
        b = {"name": nome, "pivot": [r3(x) for x in pivo]}
        if pai: b["parent"] = pai
        if rot is not None: b["rotation"] = [r3(x) for x in rot]
        if cubos: b["cubes"] = list(cubos)
        self.ossos.append(b)
        return nome

    def peca(self, nome, pai, pivo, cubos, anima=True, fase=0):
        """cubos(q) -> lista de cubos com a textura do quadro q"""
        self.osso(nome, pai, pivo)
        if not anima:
            self.osso(f"{nome}_0", nome, pivo, cubos(fase % N))
            return nome
        for q in range(N):
            self.osso(f"{nome}_q{q}", nome, pivo, cubos((q + fase) % N))
            self.quadros[f"{nome}_q{q}"] = {"scale": quadros_chave(q)}
        return nome


def placa(x, y, z, w, h, tex, q, face="north"):
    """plano de pé: (x, y, z) = meio da base. north: largura em x; east: largura em z"""
    f = face_uv(tex, q)
    if face == "north": return {"origin": [r3(x - w / 2), r3(y), r3(z)], "size": [r3(w), r3(h), 0], "uv": {"north": f}}
    return {"origin": [r3(x), r3(y), r3(z - w / 2)], "size": [0, r3(h), r3(w)], "uv": {"east": f}}


def giro_y(cubo, ang, pivo=(0, 0, 0)):
    cubo["rotation"], cubo["pivot"] = [0, r3(ang), 0], [r3(x) for x in pivo]
    return cubo


# ================================================================ 3ª pessoa
PARTES = {"head": ("body", [0, 24, 0], [-4, 24, -4], [8, 8, 8]), "body": ("waist", [0, 24, 0], [-4, 12, -2], [8, 12, 4]),
          "rightArm": ("body", [-5, 22, 0], [-8, 12, -2], [4, 12, 4]), "leftArm": ("body", [5, 22, 0], [4, 12, -2], [4, 12, 4]),
          "rightLeg": ("root", [-1.9, 12, 0], [-3.9, 0, -2], [4, 12, 4]), "leftLeg": ("root", [1.9, 12, 0], [-.1, 0, -2], [4, 12, 4])}


def terceira():
    """-> (ossos, bones das animações)"""
    M, A = Modelo(), {}
    M.osso("root", None, [0, 0, 0]); M.osso("waist", "root", [0, 12, 0]); M.osso("body", "waist", [0, 24, 0])
    for nome, (pai, pivo, _, _) in PARTES.items():
        if nome != "body": M.osso(nome, pai, pivo)

    def esc(nome, x, y=None, z=None): A.setdefault(nome, {})["scale"] = [x, x if y is None else y, x if z is None else z]
    def rot(nome, y): A.setdefault(nome, {})["rotation"] = [0, y, 0]
    def pos(nome, x, y, z): A.setdefault(nome, {})["position"] = [x, y, z]

    # barreira: lampejo de contorno, preso a cada parte do corpo (segue a pose; não troca roupa nem cabelo)
    for nome, (pai, pivo, o, s) in PARTES.items():
        meio = [o[i] + s[i] / 2 for i in range(3)]
        cubo = {"origin": o, "size": s, "inflate": .9, "uv": {f: face_uv("moldura", 0) for f in ("north", "south", "east", "west", "up", "down")}}
        n = M.peca(f"cj_mold_{nome}", nome, meio, lambda q, c=cubo: [c], anima=False)
        esc(n, f"(1.0 + 0.3 * (1 - math.clamp({P_} * 1.6, 0, 1))) * {VIVO}")
    # energia do domínio subindo pelos braços (a partir da mão): nasce já na metade
    for lado, x in (("r", -6), ("l", 6)):
        pai = "rightArm" if lado == "r" else "leftArm"
        def bra(q, x=x):
            return [placa(x, 10, z, 8.5, 16, "braco", q) for z in (-2.9, 2.9)] + [placa(x + d, 10, 0, 8.5, 16, "braco", q, "east") for d in (-2.9, 2.9)]
        n = M.peca(f"cj_bra{lado}", pai, [x, 11, 0], bra)
        esc(n, VIVO, f"{cresce(0, .55, .55)} * {VIVO}", VIVO)
        def mao(q, x=x):
            # três planos cruzados: com o braço estendido, o deitado é o que encara quem está à frente
            deitado = {"origin": [x - 5, 11, -5], "size": [10, 0, 10], "uv": {"up": face_uv("peca", q)}}
            return [placa(x, 7, 0, 10, 10, "peca", q), placa(x, 7, 0, 10, 10, "peca", q, "east"), deitado]
        n = M.peca(f"cj_mao{lado}", pai, [x, 12, 0], mao, fase=3 if lado == "r" else 0)
        esc(n, f"{cresce(0, .7, .6)} * (0.85 + 0.15 * {F_}) * {VIVO}")

    # e sobe pelos ombros: é o que a câmera de trás vê, com os braços estendidos à frente
    for lado, x in (("r", -7), ("l", 7)):
        def ombro(q, x=x):
            return [giro_y(placa(x, 20, .5, 7, 13, "braco", (q + d) % N), g, (x, 20, .5)) for d, g in ((0, 25 if x < 0 else -25), (3, 90))]
        n = M.peca(f"cj_ombro{lado}", "body", [x, 20, .5], ombro, fase=0 if lado == "r" else 2)
        esc(n, VIVO, f"{cresce(.05, .7, .35)} * (0.8 + 0.15 * {F_}) * {VIVO}", VIVO)

    def roda(nome, n, raio, y, larg, alt, tex, y_alt=0, fase=0):
        M.osso(nome, "root", [0, y, 0])
        for i in range(n):
            M.peca(f"{nome}_{i}", nome, [0, y, 0], lambda q, i=i: [giro_y(placa(0, y + (i % 2) * y_alt, -raio, larg, alt, tex, q), fase + i * 360 / n)], fase=i * 2)

    # média: o corpo envolto
    roda("cj_corpo", 7, 9.5, -1, 6.5, 24, "fio", 3)
    esc("cj_corpo", f"(0.8 + 0.2 * {P_}) * {VIVO}", f"{cresce(0, .8, .45)} * {VIVO}", f"(0.8 + 0.2 * {P_}) * {VIVO}")
    rot("cj_corpo", f"query.life_time * 150")
    roda("cj_pes", 8, 9, -.5, 7.5, 8.5, "pe")
    esc("cj_pes", f"{cresce(0, .35, .6)} * {VIVO}")
    rot("cj_pes", "query.life_time * -60")
    # forte: aura alta e fragmentos subindo
    # altas só dos lados: na frente e atrás ficam baixas, para o mago e o alvo continuarem à vista
    def muro(nome, n, raio, larg, baixo, alto, tex, fase=0):
        M.osso(nome, "root", [0, -1, 0])
        for i in range(n):
            a = fase + i * 360 / n
            h = baixo + (alto - baixo) * math.sin(math.radians(a)) ** 2
            M.peca(f"{nome}_{i}", nome, [0, -1, 0], lambda q, a=a, h=h: [giro_y(placa(0, -1, -raio, larg, h, tex, q), a)], fase=i * 2)
    muro("cj_fora", 8, 12.5, 7, 20, 40, "fio", 0)
    esc("cj_fora", f"(0.85 + 0.15 * {P_}) * {VIVO}", f"{cresce(.15, 1, .3)} * {VIVO}", f"(0.85 + 0.15 * {P_}) * {VIVO}")
    rot("cj_fora", "math.sin(query.life_time * 170) * -20")
    M.osso("cj_frag", "root", [0, 0, 0])
    for i in range(9):
        ang = i * 137.5
        r = 10 + (i % 3) * 3
        x, z = r * math.sin(math.radians(ang)), r * math.cos(math.radians(ang))
        def frag(q, x=x, z=z, i=i):
            s = 4.5 + (i % 3)
            return [giro_y(placa(x, -s / 2, z, s, s, "peca", q), g, (x, 0, z)) for g in (0, 90)]
        n = M.peca(f"cj_frag{i}", "cj_frag", [x, 0, z], frag, fase=i)
        pos(n, 0, f"math.mod({S_} * {20 + i % 4 * 4} + {i * 11}, 40)", 0)
        esc(n, f"math.clamp(1.3 - math.mod({S_} * {20 + i % 4 * 4} + {i * 11}, 40) / 40, 0, 1) * {VIVO}")
    # as altas ficam atrás (+z): quem olha para a frente não as vê
    M.osso("cj_costas", "root", [0, -1, 0])
    for j, (x, z, w, h) in enumerate(((0, 11, 10, 24), (-13, 8, 11, 34), (13, 8, 11, 34))):
        M.peca(f"cj_costas_{j}", "cj_costas", [x, -1, z], lambda q, x=x, z=z, w=w, h=h: [placa(x, -1, z, w, h, "alto", q)], fase=j * 2)
    esc("cj_costas", VIVO, f"{cresce(.2, 1, .2)} * {VIVO}", VIVO)
    # suprema: a coluna nasce larga e se fecha; no último meio segundo aperta, sobe e coroa
    muro("cj_col", 8, 15, 7.5, 18, 50, "alto", 22)
    fecha = f"(1.65 - 0.65 * {P_} - 0.22 * {FIM})"
    esc("cj_col", f"{fecha} * {VIVO}", f"({cresce(0, 1, .25)} + 0.35 * {FIM}) * {VIVO}", f"{fecha} * {VIVO}")
    # a coluna não gira inteira (os lados altos parariam na frente): balança, e dá meia volta no clímax
    rot("cj_col", f"math.sin(query.life_time * 130) * 16 + 180 * {FIM} * {FIM}")
    roda("cj_coroa", 6, 9, 35, 6, 9, "pe")
    esc("cj_coroa", f"math.clamp({P_} * 4 - 2.6, 0, 1) * (1 + 0.5 * {FIM}) * {VIVO}")
    rot("cj_coroa", f"query.life_time * 90")
    roda("cj_cume", 4, 6, 40, 5, 14, "alto", 0, 45)
    esc("cj_cume", f"math.clamp({FIM} * 3, 0, 1) * {VIVO}", f"{FIM} * {VIVO}", f"math.clamp({FIM} * 3, 0, 1) * {VIVO}")

    # ---- soltar: estouro no peito e uma onda curta à frente (-z)
    k = f"(1 - (1 - {SOL}) * (1 - {SOL}))"
    apaga = f"{SOLTOU} * (1 - {SOL} * {SOL})"
    M.osso("cj_estouro", "root", [0, 18, 0])
    for i in range(8):
        a = i * math.tau / 8
        n = M.peca(f"cj_est{i}", "cj_estouro", [0, 18, 0], lambda q: [giro_y(placa(0, 13, 0, 10, 10, "peca", q), g, (0, 18, 0)) for g in (0, 90)], anima=False, fase=i)
        d = f"(6 + (12 + 3 * {F_}) * {k})"
        pos(n, f"{r3(math.cos(a))} * {d}", f"{r3(math.sin(a) * .8)} * {d}", 0)
        esc(n, f"(0.6 + 0.2 * {F_}) * {apaga}")
    M.osso("cj_onda", "root", [0, 18, -8])
    for i, x in enumerate((-13, -6.5, 0, 6.5, 13)):
        ang = x * 2.6
        cubo = lambda q, x=x, ang=ang: [giro_y(placa(x, 10, -8 + abs(x) * .45, 8, 16, "braco", q), -ang, (x, 18, -8))]
        M.peca(f"cj_onda_{i}", "cj_onda", [x, 18, -8], cubo, anima=False, fase=i)
    pos("cj_onda", 0, 0, f"-(6 + (14 + 6 * {F_}) * {k})")
    esc("cj_onda", f"(0.5 + 0.22 * {F_} + 0.35 * {k}) * {SOLTOU}", f"(0.6 + 0.2 * {F_}) * (1 - {SOL} * 0.8) * {SOLTOU}", SOLTOU)
    return M, A


PARTES3 = [{"*": True}, {"cj_mold*": f"{F_} == 0"}, {"cj_bra*": f"{F_} >= 1"}, {"cj_mao*": f"{F_} >= 1"}, {"cj_ombro*": f"{F_} >= 1"},
           {"cj_corpo*": f"{F_} >= 2"}, {"cj_pes*": f"{F_} >= 2"}, {"cj_fora*": f"{F_} >= 3"}, {"cj_frag*": f"{F_} >= 3"},
           {"cj_costas*": f"{F_} >= 3"}, {"cj_col*": f"{F_} == 4"}, {"cj_coroa*": f"{F_} == 4"}, {"cj_cume*": f"{F_} == 4"},
           {"cj_est*": f"{SOL} < 1"}, {"cj_onda*": f"{SOL} < 1 && {F_} >= 1"}]


# ================================================================ 1ª pessoa
def euler(Q):
    """giros do arquivo do Bedrock que valem a matriz Q (mesma conta de gen_armas.primeira)"""
    ry = math.asin(max(-1, min(1, -Q[2, 0]))); rx = math.atan2(Q[2, 1], Q[2, 2]); rz = math.atan2(Q[1, 0], Q[0, 0])
    return [-math.degrees(rx), math.degrees(ry), -math.degrees(rz)]


FUNDO = 18.0  # distância das placas à câmera, em px da pose de 1ª pessoa


class Tela:
    """coordenadas de tela: x -1..1 (esquerda..direita), y -1..1 (baixo..cima), em 16:9"""

    def __init__(self, G, A, esquerda):
        from render_geo import rot_matrix as rm
        R = lambda r: rm(-r[0], r[1], -r[2])
        alvo, cima, face, vira = G.pose1(A)
        cima = np.array(cima, float); cima /= np.linalg.norm(cima)
        face = np.array(face, float) * vira; face -= cima * (face @ cima); face /= np.linalg.norm(face)
        B = np.column_stack([face, cima, np.cross(face, cima)])
        Q = B @ R((G.deita(A), 0, 0)).T           # do osso `mao` (antes do giro da mão) para a câmera
        self.alvo, self.P = np.array(alvo, float), np.array(G.PUNHO, float)
        CAM = np.array(G._CAM, float)
        if esquerda:
            S = np.diag([-1., 1, 1]); Q = S @ Q @ S
            self.alvo = S @ (self.alvo - CAM) + CAM
            self.P = S @ self.P
        self.CAM, self.e = CAM, G.escala1(A)
        self.rot = euler(Q.T)
        foco = .803  # ver_primeira.py
        self.ux, self.uy = FUNDO * 8 / 9 / foco, FUNDO * .5 / foco

    def px(self, v):
        """ponto da câmera -> coordenada do osso `hud`"""
        return self.P + (np.array(v, float) - self.alvo) / self.e

    def ponto(self, sx, sy, z=0.0):
        k = (FUNDO + z) / FUNDO          # mais perto ou mais longe, no mesmo lugar da tela
        return self.px(self.CAM + np.array([sx * self.ux * k, sy * self.uy * k, FUNDO + z]))

    def mao(self):
        """onde o punho aparece na tela"""
        w = self.alvo - self.CAM
        k = FUNDO / w[2]
        return float(w[0] * k / self.ux), float(w[1] * k / self.uy)


def primeira(G, A, esquerda):
    """ossos e animações do HUD de uma mão. A altura `h` é em meias-telas; a largura segue o desenho"""
    M, an = Modelo(), {}
    suf = "_l" if esquerda else ""
    T = Tela(G, A, esquerda)
    pai = "mao" + suf
    hud = M.osso("cj_hud" + suf, pai, T.P, rot=T.rot)

    def quad(nome, sx, sy, h, tex, fase=0, anima=True, larg=1.0, espelha=False, z=0.0):
        """placa com a base em (sx, sy)"""
        tw, th = TEX[tex](0)[2:]
        alt = h * T.uy / T.e * (FUNDO + z) / FUNDO
        lar = alt * tw / th * larg
        c = T.ponto(sx, sy, z)

        def cubos(q):
            u, v, w, hh = TEX[tex](q)
            f = {"uv": [u + w, v], "uv_size": [-w, hh]} if espelha else {"uv": [u, v], "uv_size": [w, hh]}
            return [{"origin": [r3(c[0] - lar / 2), r3(c[1]), r3(c[2])], "size": [r3(lar), r3(alt), 0], "uv": {"north": f}}]
        return M.peca(f"cj_{nome}{suf}", hud, c, cubos, anima=anima, fase=fase)

    # deslocamento na tela -> posição do osso (o x do arquivo anda ao contrário)
    dx = lambda s: f"({r3(-T.ux / T.e)} * ({s}))"
    dy = lambda s: f"({r3(T.uy / T.e)} * ({s}))"
    def esc(n, x, y=None): an.setdefault(n, {})["scale"] = [x, x if y is None else y, 1]
    def pos(n, x, y): an.setdefault(n, {})["position"] = [x, y, 0]
    pisca = lambda i, v=7: f"(0.9 + 0.1 * math.sin({S_} * {v * 60} + {i * 97}))"

    hx, hy = T.mao()
    hx, hy = max(-.6, min(.6, hx)), max(-.74, min(-.56, hy))  # o punho costuma sair pela borda de baixo
    # ---- em volta da mão e do cajado: peças do domínio que sobem em roda
    for i in range(6):
        n = quad(f"mao{i}", hx, hy - .06, .2, "peca", fase=i, z=-6)
        ang = f"({S_} * {150 + 20 * (i % 3)} + {i * 60})"
        sobe = f"math.mod({S_} * {0.55 + .07 * (i % 3)} + {r3(i / 6)}, 1.0)"
        pos(n, dx(f"math.cos({ang}) * (0.16 + 0.012 * {F_}) * {(12 / 18):.4f}"), dy(f"(math.sin({ang}) * 0.09 + {sobe} * (0.2 + 0.035 * {F_})) * {(12 / 18):.4f}"))
        esc(n, f"{cresce(0, .6, .55)} * (0.75 + 0.1 * {F_}) * (1 - {sobe} * 0.5) * {VIVO}")
    for lado, s in (("e", -1), ("d", 1)):
        # ---- barreira: cantoneira que pisca nos quatro cantos
        for alto, yy in (("b", -.98), ("c", .72)):
            n = quad(f"canto{lado}{alto}", s * .9, yy, .3, "moldura", anima=False)
            esc(n, f"(1.0 + 0.25 * (1 - {P_})) * {VIVO}")
        # ---- rápida em diante: fios de energia subindo pelas bordas de baixo
        for j, (x, h) in enumerate(((.92, .9), (.78, .64), (.66, .4))):
            n = quad(f"fio{lado}{j}", s * x, -1.04, h, "braco" if j == 2 else "fio", fase=j * 2 + (s > 0), larg=1.15 if j == 2 else 1.5, espelha=s > 0)
            esc(n, f"{VIVO} * {pisca(j)}", f"{cresce(j * .1, .6 + j * .15, .5)} * (0.8 + 0.12 * {F_}) * {VIVO}")
        # ---- forte: labaredas altas nas laterais e fragmentos subindo
        n = quad(f"alto{lado}", s * .92, -1.03, 1.55, "alto", fase=2 + s, espelha=s > 0, z=.3)
        esc(n, f"(0.85 + 0.15 * {P_}) * {VIVO}", f"{cresce(.15, 1, .35)} * {pisca(1, 5)} * {VIVO}")
        for i in range(3):
            n = quad(f"frag{lado}{i}", s * (.9 - .07 * i), -1.0, .17, "peca", fase=i * 2)
            sobe = f"math.mod({S_} * {0.5 + .12 * i} + {r3(i * .31 + (s > 0) * .17)}, 1.0)"
            pos(n, dx(f"math.sin({sobe} * 360 + {i * 80}) * 0.03"), dy(f"{sobe} * (0.9 + 0.15 * {F_})"))
            esc(n, f"(1.1 - {sobe} * 0.6) * {VIVO}")
        # ---- suprema: segunda fileira que se fecha e, no fim, os cantos de cima
        n = quad(f"sup{lado}", s * .72, -1.05, 1.05, "alto", fase=4 + s, espelha=s < 0, z=.5)
        pos(n, dx(f"{-s * .1} * {FIM}"), dy("0"))
        esc(n, VIVO, f"({cresce(.3, 1, .1)} + 0.3 * {FIM}) * {VIVO}")
        n = quad(f"cume{lado}", s * .9, .55, .42, "peca", fase=1)
        esc(n, f"math.clamp({FIM} * 2, 0, 1) * (1 + 0.3 * math.sin({S_} * 1400)) * {VIVO}")
        for i in range(3):
            n = quad(f"chao{lado}{i}", s * (.56 - .12 * i), -1.03 - .02 * i, .25 - .04 * i, "pe", fase=i * 2)
            esc(n, f"math.clamp(({P_} - {r3(.2 + .2 * i)}) * 3, 0, 1) * (1 + 0.5 * {FIM}) * {VIVO}")
        # ---- soltar: clarão curto nas bordas
        for i, yy in enumerate((-.9, -.45, 0)):
            n = quad(f"sollado{lado}{i}", s * .88, yy - .1, .5 - .06 * i, "peca", anima=False, fase=i)
            pos(n, dx(f"{s * .09} * {SOL}"), dy(f"0.08 * {SOL}"))
            esc(n, f"(0.55 + 0.14 * {F_}) * (1 - {SOL}) * ({F_} >= {i}) * {SOLTOU}")
    # ---- soltar: o que estava na mão estoura para fora, contornando a mira
    for i, a in enumerate((10, 45, 82, 120, 158, 195, -18)):
        n = quad(f"solmao{i}", hx, hy, .28, "peca", anima=False, fase=i)
        d = f"(0.08 + 0.3 * (1 - (1 - {SOL}) * (1 - {SOL})))"
        pos(n, dx(f"{r3(math.cos(math.radians(a)) * .75)} * {d}"), dy(f"{r3(math.sin(math.radians(a)) * .45)} * {d}"))
        esc(n, f"(0.6 + 0.15 * {F_}) * (1 - {SOL} * {SOL}) * {SOLTOU}")
    # ---- cancelada: cacos que caem da mão e das bordas
    for i in range(10):
        x0 = hx + (i - 2) * .09 if i < 5 else (-1) ** i * (.92 - .05 * (i % 3))
        y0 = hy + .12 * (i % 3) if i < 5 else -.75 + .16 * (i % 4)
        n = quad(f"caco{i}", x0, y0, .24, "caco", anima=False, fase=i)
        pos(n, dx(f"{r3((-1) ** i * .06)} * {CACO}"), dy(f"{r3(.12 + .03 * (i % 3))} * {CACO} - 0.55 * {CACO} * {CACO}"))
        an.setdefault(n, {})["rotation"] = [0, 0, f"{(-1) ** i * (90 + 30 * (i % 3))} * {CACO}"]
        esc(n, f"(1 - {CACO} * 0.6) * ({CACO} < 1)")
    return M, an


PARTES1 = [{"*": True}, {"cj_canto*": f"{F_} == 0"}, {"cj_mao*": f"{F_} >= 1"}, {"cj_fio*": f"{F_} >= 1"},
           {"cj_fioe0*": f"{F_} >= 2"}, {"cj_fiod0*": f"{F_} >= 2"}, {"cj_alto*": f"{F_} >= 3"}, {"cj_frag*": f"{F_} >= 3"},
           {"cj_sup*": f"{F_} == 4"}, {"cj_cume*": f"{F_} == 4"}, {"cj_chao*": f"{F_} >= 2"},
           {"cj_sol*": f"{SOL} < 1"}, {"cj_caco*": f"{CACO} < 1"}]


def attachables(G, RP, dominios):
    """prende o HUD da conjuração a cada cajado e selo (depois de gen_armas)"""
    focos = {n: A for n, A in G.ARMAS.items() if A.get("foco")}
    itens = ", ".join(f"'{A['item']}'" for A in focos.values())
    # a mão que desenha: a principal; a secundária só se a principal não for catalisador (mão vazia + selo)
    mao = {"": "c.item_slot == 'main_hand'",
           "_l": f"(c.item_slot == 'off_hand' && !(c.owning_entity -> q.is_item_name_any('slot.weapon.mainhand', 0, {itens})))"}
    for nome, A in focos.items():
        ossos, anims = [], {}
        quadros = {}
        for esq in (False, True):
            suf = "_l" if esq else ""
            M, an = primeira(G, A, esq)
            base = [{"name": "rightArm", "pivot": [-5, 22, 0]}, {"name": "rightItem", "parent": "rightArm", "pivot": [-6, 15, 1]},
                    {"name": "mao", "parent": "rightItem", "pivot": list(G.PUNHO)}]
            if esq:
                base = [{"name": "leftArm", "pivot": [5, 22, 0]}, {"name": "leftItem", "parent": "leftArm", "pivot": [6, 15, 1]},
                        {"name": "mao_l", "parent": "leftItem", "pivot": [-G.PUNHO[0], *G.PUNHO[1:]]}]
            ossos += base + M.ossos
            anims.update(an)
            quadros.update(M.quadros)
            liga = f"(context.is_first_person == 1.0 && {mao[suf]}) ? 1.0 : 0.0"
            anims[f"cj_hud{suf}"] = {"scale": [liga, liga, liga]}
        idg = f"geometry.fendas_arma_{nome}_cj"
        G.grava(RP / f"models/entity/fendas_arma_{nome}_cj.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [{
            "description": {"identifier": idg, "texture_width": TW, "texture_height": TH, "visible_bounds_width": 8, "visible_bounds_height": 8,
                            "visible_bounds_offset": [0, 1.5, 0]}, "bones": ossos}]})
        an_id = f"animation.fendas_cj.{nome}"
        (RP / f"animations/fendas_cj_{nome}.animation.json").write_text(json.dumps({"format_version": "1.8.0", "animations": {
            f"{an_id}.anda": {"loop": True, "bones": anims}, f"{an_id}.quadros": {"loop": True, "animation_length": N * DT, "bones": quadros}}},
            separators=(",", ":")) + "\n")
        ap = RP / f"attachables/{nome}.json"
        a = json.loads(ap.read_text())
        d = a["minecraft:attachable"]["description"]
        d["materials"]["fx"] = "entity_emissive_alpha"
        d["geometry"]["cj"] = idg
        for dom in dominios:
            d["textures"][f"cj_{dom}"] = f"textures/entity/camadas/conj_{dom}"
        d["animations"].update(cj_anda=f"{an_id}.anda", cj_quadros=f"{an_id}.quadros")
        sc = d["scripts"]
        sc["pre_animation"] = [x for x in sc.get("pre_animation", []) if "fendas_cj_" not in x] + relogio(
            "c.owning_entity -> q.property('fendas:conj')", "c.owning_entity -> q.property('fendas:conj_t')")
        sc["animate"] = [x for x in sc["animate"] if not (isinstance(x, str) and x.startswith("cj_"))] + ["cj_anda", "cj_quadros"]
        rc = "controller.render.fendas_cj_hud"
        d["render_controllers"] = [r for r in d["render_controllers"] if not (isinstance(r, dict) and rc in r)] + [
            {rc: "context.is_first_person == 1.0 && v.fendas_cj_on"}]
        G.grava(ap, a)
    G.grava(RP / "render_controllers/fendas_cj.rc.json", {"format_version": "1.10.0", "render_controllers": {"controller.render.fendas_cj_hud": {
        "arrays": {"textures": {"Array.t": [f"Texture.cj_{d}" for d in dominios]}},
        "geometry": "Geometry.cj", "materials": [{"*": "Material.fx"}], "textures": [f"Array.t[math.floor({v_('v')} / 5)]"],
        "ignore_lighting": True, "part_visibility": PARTES1}}})
    return len(focos)
