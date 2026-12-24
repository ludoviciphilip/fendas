"""2. Pele de rapina: um par grande de asas nas costas, sobre a skin, o corpo do Fendas ou a armadura. Os braços ficam livres.
Ossos as_r (braço da asa), as2_r (antebraço), as3_r (mão com as rêmiges) e o espelho. O repouso do arquivo é a asa toda aberta."""
from base import *

ARCO = "3a281c 4c3524 61452e 8a6a48"


def penas(cor, ponta, barra, larg=3, queda=5, semente=0):
    """fileira de penas: cada uma com `larg` px, separadas por sulco, pontas desiguais em bico; faixa escura perto da ponta"""
    c, p, b = hexc(cor), hexc(ponta), hexc(barra)

    def pinta(f, u, v, W, H):
        if f in ("up", "down"): return tom(c, -.1 if f == "up" else -.35)
        if f in ("east", "west"): return None
        k, i = divmod(u + semente, larg)
        fim = H - 1 - int(acaso("pe", semente, k) * queda * .6)
        if i in (0, larg - 1): fim -= max(1, queda // 2)
        if v > fim: return None
        col = p if v >= fim - 1 else b if fim - 6 <= v < fim - 3 else c
        if i == 0: col = tom(col, -.3)
        elif i == 1: col = tom(col, .08)
        if v < 2: col = tom(col, -.12)
        return col
    return pinta


def remige(cor="3b2a1e", ponta="1a120e", faixa="c9a77a"):
    """uma pena longa da mão: nasce em cima, afina e termina em bico"""
    c, p, x = hexc(cor), hexc(ponta), hexc(faixa)

    def pinta(f, u, v, W, H):
        if f in ("up", "down"): return tom(c, -.1)
        if f in ("east", "west"): return None
        resta = H - 1 - v
        if resta < 3 and not (W // 2 - resta // 2 - (W > 2) <= u <= W // 2 + resta // 2): return None
        col = p if resta < H * .3 else x if H * .3 <= resta < H * .3 + 2 else c
        if u == W // 2: col = tom(col, .2)
        elif u in (0, W - 1): col = tom(col, -.28)
        return col
    return pinta


braco = pelo(ARCO, semente=2, ponta=.3)
cobertas = penas("7a5636", "d8bd8c", "55391f", 3, 3, 1)
medias = penas("8c6a45", "ece0c0", "3f2b1b", 3, 4, 2)
secund = penas("5a4029", "cdb080", "2c1d13", 3, 4, 0)
unha = osso("d6c8a6", racha=False)


def monta(A):
    A.osso("root", None, (0, 0, 0))
    A.osso("waist", "root", (0, 12, 0))
    A.osso("body", "waist", (0, 24, 0))
    A.par_osso("as_r", "body", (-2.2, 20.5, 3.8))
    A.par_osso("as2_r", "as_r", (-12, 24.5, 4.2))
    A.par_osso("as3_r", "as2_r", (-23, 24.5, 4.4))
    # raiz nas costas: um volume de penas que esconde a junta
    A.box("body", (-4.4, 16.5, 2.9), (4.4, 23.5, 4.6), penas("6a4a30", "bfa274", "4a321f", 3, 3, 4))

    A.par_seg("as_r", (-2.2, 20.5, 3.8), (-12, 24.5, 4.2), 2.6, 2.4, braco, .7)
    A.par("as_r", (-12.5, 17.5, 3.9), (-2.6, 23.4, 4.7), cobertas, [0, 0, 8])
    A.par("as_r", (-12.6, 11.5, 4.3), (-2.4, 21, 4.9), secund, [0, 0, 6])

    A.par_seg("as2_r", (-12, 24.5, 4.2), (-23, 24.5, 4.4), 2.2, 2, braco, .7)
    A.par("as2_r", (-23.2, 19.6, 4.2), (-11.6, 24, 5), cobertas)
    A.par("as2_r", (-23, 15.5, 4.6), (-11.8, 22.5, 5.2), medias)
    A.par("as2_r", (-23.4, 9.5, 5), (-11.4, 20, 5.6), secund)

    A.par_seg("as3_r", (-23, 24.5, 4.4), (-27.5, 24, 4.4), 1.7, 1.6, braco, .6)
    A.par_seg("as3_r", (-27.4, 24.2, 4.2), (-28.6, 25.8, 3.6), .9, .9, unha, .2)          # a unha do dedo da asa
    A.par("as3_r", (-28, 19.5, 4.4), (-22.6, 24, 5.1), medias, [0, 0, -6])
    for i, (x, comp, ang, z) in enumerate(((-23, 15, -8, 5.2), (-24.6, 17, -30, 5.4), (-26, 17.5, -52, 5.0), (-27, 16, -73, 5.6), (-27.6, 13, -93, 4.8))):
        # ang: quanto a pena sai da vertical para fora (z+ = para a direita do personagem)
        A.par("as3_r", (x - 2, 23.6 - comp, z), (x + 2, 23.8, z + .6), remige(), [0, 0, -ang], (x, 23.6, z))


def clipes():
    def asa(r, r2, r3):
        """(ry, rz) da asa direita em cada junta; a esquerda espelha"""
        o = {}
        for n, (rx, ry, rz) in (("as_r", r), ("as2_r", r2), ("as3_r", r3)):
            o[n] = {"r": [rx, ry, rz]}
        o.update(espelha(dict(o)))
        return o

    def bate(L, chaves):
        """chaves = [(t, r, r2, r3)]"""
        o = {}
        for i, n in enumerate(("as_r", "as2_r", "as3_r")):
            o[n] = {"r": {c[0] * L: list(c[1 + i]) for c in chaves}}
        o.update(espelha(dict(o)))
        return o

    def troca(c, osso, chaves):
        """o clipe já está no formato do jogo: o canal é `rotation` ("r" aqui fazia o Minecraft recusar as formas todas)"""
        c["bones"][osso]["rotation"] = {f"{t:.3f}": q for t, q in chaves.items()}

    # no chão: dobradas e recolhidas atrás das costas, punhos acima dos ombros
    chao = clipe(3.0, asa((0, 28, 46), (0, 4, -118), (0, -4, -20)), loop=True)
    troca(chao, "as_r", onda(3.0, (0, 1.5, 2), 0, (0, 28, 46)))
    troca(chao, "as_l", onda(3.0, (0, -1.5, -2), 0, (0, -28, -46)))
    plana = clipe(2.4, asa((0, 14, 8), (0, -6, -8), (0, -4, -6)), loop=True)
    troca(plana, "as_r", onda(2.4, (0, 0, 3.5), 0, (0, 14, 8)))
    troca(plana, "as_l", onda(2.4, (0, 0, -3.5), 0, (0, -14, -8)))
    troca(plana, "as3_r", onda(2.4, (0, 0, 4), -.2, (0, -4, -6)))
    troca(plana, "as3_l", onda(2.4, (0, 0, -4), -.2, (0, 4, 6)))
    # batida: desce rápido e aberta, sobe devagar e meio fechada, com a ponta atrasada
    sobe = clipe(.72, bate(.72, [
        (0, (0, 6, 46), (0, 0, 8), (0, 0, 10)),
        (.22, (0, -20, 6), (0, -10, -4), (0, -6, 14)),
        (.42, (0, -26, -30), (0, -12, -18), (0, -6, -16)),
        (.66, (0, 8, -8), (0, 8, -46), (0, 4, -30)),
        (.84, (0, 16, 26), (0, 4, -24), (0, 0, -16)),
        (1.0, (0, 6, 46), (0, 0, 8), (0, 0, 10)),
    ]), loop=True)
    mergulha = clipe(.5, asa((0, -4, -44), (0, 2, -36), (0, 0, -16)), loop=True)   # recolhidas para os pés, rente ao corpo deitado
    troca(mergulha, "as3_r", onda(.5, (0, 0, 3), 0, (0, 0, -16)))
    troca(mergulha, "as3_l", onda(.5, (0, 0, -3), 0, (0, 0, 16)))
    # o corpo deita no ar. A passagem entre os estados é a mistura do controlador; no chão nada disto existe
    deita(sobe, "(18.0 + math.clamp(query.ground_speed * 2.5, 0.0, 18.0))", (16, 24), (-20, 8), sobe_y=f"math.sin(query.life_time * 500.0) * 0.8")
    deita(plana, "(8.0 + math.clamp(query.ground_speed * 6.5, 0.0, 58.0))", (22, 20), (-13, 9), sobe_y="math.sin(query.life_time * 150.0) * 0.7")
    deita(mergulha, "(88.0 + math.clamp(query.ground_speed * 1.5, 0.0, 14.0))", (8, 10), (-3, 3), sobe_y="0.0")
    return {"laco": {}, "estado": {"chao": chao, "sobe": sobe, "plana": plana, "mergulha": mergulha}, "golpe": {}}


PIVO = 14.0   # o corpo gira em torno do quadril, não dos pés


def deita(c, t, bracos, pernas, sobe_y):
    """inclina o corpo `t` graus (root), endireita a cabeça e solta braços (para trás, abertos) e pernas (desencontradas).
    "-this" tira a passada e o braço de item que o jogo somaria no ar; durante o golpe (attack_time) os braços são dele."""
    g = lambda v: f"v.is_first_person ? 0.0 : ({v})"
    s = f"math.sin({t})"
    atras, abre = bracos
    B = c["bones"]
    B["root"] = {"rotation": [g(t), 0, 0], "position": [0, g(f"{PIVO} * (1.0 - math.cos({t})) + {sobe_y}"), g(f"{PIVO} * {s}")]}
    B["head"] = {"rotation": [g(f"-{t}"), 0, 0], "position": [0, g(f"{s} * 1.6"), g(f"{s} * -0.4")]}
    for osso, lado, fase in (("rightArm", 1, 0), ("leftArm", -1, 70)):
        v = (f"{atras} + math.sin(query.life_time * 130.0 + {fase}) * 4.0", "0.0", f"{lado * abre} + math.sin(query.life_time * 130.0 + {fase}) * {lado * 3}")
        B[osso] = {"rotation": [g(f"variable.attack_time > 0.0 ? 0.0 : (-this + {q})") for q in v]}
    for osso, x, z, fase in (("rightLeg", pernas[0], 2.5, 0), ("leftLeg", pernas[1], -2.5, 140)):
        B[osso] = {"rotation": [g(f"-this + {x} + math.sin(query.life_time * 120.0 + {fase}) * 4.0"), g("-this"), g(f"-this + {z}")]}
