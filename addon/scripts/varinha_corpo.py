"""Clipes de corpo de quem conjura com VARINHA (chamado por gen_particles.py): o braço e o pulso (`rightItem`) desenham o mesmo
gesto que o attachable faz em 1ª pessoa (art/armas/varinhas_gesto.py) e chicoteiam ao soltar. As durações são as dos clipes de
cajado; como a varinha conjura 30% mais depressa, o desenho acaba aos 65% do clipe e a pose final segura o resto.

`conjv_*` / `soltav_*` = mão principal; com `_e`, espelhado para a secundária (magia/conjuracao.ts, `clipeDoFoco`).
Todos os canais valem zero em 1ª pessoa: lá o braço é do attachable e a câmera não se mexe."""
import math

OSSOS = ("rightArm", "rightItem", "leftArm", "leftItem", "body", "head", "rightLeg", "leftLeg", "root")
TROCA = {"rightArm": "leftArm", "leftArm": "rightArm", "rightItem": "leftItem", "leftItem": "rightItem", "rightLeg": "leftLeg", "leftLeg": "rightLeg"}
suave = lambda u: (lambda k: k * k * (3 - 2 * k))(max(0.0, min(1.0, u)))
sobe = lambda t, a, b: suave((t - a) / (b - a))
S, C = (lambda g: math.sin(math.radians(g))), (lambda g: math.cos(math.radians(g)))


def P(ra=(0, 0, 0), ri=(0, 0, 0), la=(0, 0, 0), body=(0, 0, 0), head=(0, 0, 0), pd=(0, 0, 0), pe=(0, 0, 0), alto=0.0):
    return {"rightArm": list(ra), "rightItem": list(ri), "leftArm": list(la), "leftItem": [0, 0, 0], "body": list(body), "head": list(head),
            "rightLeg": list(pd), "leftLeg": list(pe), "root": [0, alto, 0]}


def mistura(a, b, k):
    return {o: [x + (y - x) * k for x, y in zip(a[o], b[o])] for o in OSSOS}


def soma(p, **d):
    q = {o: list(v) for o, v in p.items()}
    for o, v in d.items(): q[o] = [x + y for x, y in zip(q[o], v)]
    return q


def chaves(t, quadros):
    """pose no instante t entre [(tempo, pose, curva)]; curva: suave (padrão), "bate" (acelera) ou "solta" (assenta)"""
    for (a, A, *_), (b, B, *c) in zip(quadros, quadros[1:]):
        if t <= b:
            u = max(0.0, min(1.0, (t - a) / (b - a)))
            k = u * u * u if c == ["bate"] else 1 - (1 - u) ** 2 if c == ["solta"] else suave(u)
            return mistura(A, B, k)
    return quadros[-1][1]


NADA = P()
PERNAS = dict(pd=(8, 0, 3), pe=(-10, 0, -3))
# prontos para desenhar: braço da varinha meio erguido à frente, o outro aberto, tronco de lado
PRONTO = P((-72, 8, 4), (0, 0, 0), (-18, -8, -18), (-2, 12, 0), (-3, -9, 0), **PERNAS)
ALTO = P((-164, 6, 14), (58, 0, 0), (-42, -10, -62), (-14, 4, 0), (-28, 0, 0), (12, 0, 5), (-6, 0, -5), 4.0)
MIRA = P((-94, -6, 0), (8, 0, 0), (-20, -14, -22), (6, -14, 0), (0, 12, 0), (16, 0, 3), (-20, 0, -3))


def barreira(t):
    q = chaves(t, [(0, NADA), (.07, P((-46, 0, 8), (34, 0, 0), (-30, -10, -14), (9, 0, 0), (6, 0, 0), **PERNAS)),
                   (.16, P((-126, 6, 6), (-42, 0, 0), (-44, -14, -30), (-7, 0, 0), (-10, 0, 0), **PERNAS, alto=.6), "bate"),
                   (.25, P((-112, 6, 6), (-24, 0, 0), (-40, -12, -26), (-4, 0, 0), (-6, 0, 0), **PERNAS), "solta")])
    return q


def rapida(t):
    q = chaves(t, [(0, NADA), (.09, PRONTO), (.4, PRONTO)])
    o = 360 * sobe(t, .04, .27) - 45 * S(180 * min(1, t / .1))
    k = sobe(t, 0, .09)
    return soma(q, rightArm=(16 * (C(o) - 1) * k, 20 * S(o) * k, 0), rightItem=(24 * (C(o) - 1) * k, 0, 34 * S(o) * k),
                body=(0, 6 * S(o) * k, 0))


def media(t):
    q = chaves(t, [(0, NADA), (.18, PRONTO), (.62, PRONTO), (1.0, P((-104, 4, 4), (-20, 0, 0), (-24, -10, -24), (-6, 8, 0), (-6, -6, 0), **PERNAS), "solta")])
    w = -.2 + 1.4 * sobe(t, .08, .66)
    o = 360 * w
    k = sobe(t, .02, .2) * (1 - sobe(t, .6, .76))
    return soma(q, rightArm=(-22 * (1 - C(o)) * k, (42 * (w - .5) - 24 * S(o)) * k, 0),
                rightItem=(-20 * (1 - C(o)) * k, 0, (30 * (w - .5) - 30 * S(o)) * k), body=(0, 14 * (w - .5) * k, 0))


def forte(t):
    q = chaves(t, [(0, NADA), (.3, PRONTO), (1.14, PRONTO), (1.55, P((-132, 6, 8), (-26, 0, 0), (-60, -12, -40), (-9, 8, 0), (-12, -6, 0), (10, 0, 7), (-12, 0, -7), .6), "solta"), (1.8, P((-138, 6, 8), (-30, 0, 0), (-64, -12, -42), (-10, 8, 0), (-14, -6, 0), (10, 0, 7), (-12, 0, -7), .7))])
    u = sobe(t, .14, 1.16)
    o = 360 * u - 30 * S(180 * min(1, max(0, t / .3)))
    k = sobe(t, .08, .3) * (1 - sobe(t, 1.1, 1.3))
    return soma(q, rightArm=(-30 * S(2 * o) * k, 48 * S(o) * k, 8 * S(o) * k), rightItem=(-22 * S(2 * o) * k, 0, 42 * S(o) * k),
                body=(4 * S(2 * o) * k, 20 * S(o) * k, 0), head=(0, -8 * S(o) * k, 0))


def suprema(t):
    recolhe = P((-30, -20, 0), (30, 0, 0), (-40, 26, 0), (14, 0, 0), (14, 0, 0), (10, 0, 7), (-10, 0, -7), -.4)
    q = chaves(t, [(0, NADA), (.2, recolhe), (.6, ALTO, "solta"), (1.9, ALTO), (3.0, soma(ALTO, rightArm=(-20, 0, 0), head=(-8, 0, 0), body=(-8, 0, 0), root=(0, 1.8, 0)))])
    u = max(0.0, min(1.0, (t - .45) / 1.45))
    o = 1080 * (.55 * u + .45 * u * u)
    r = (.3 + .7 * u) * sobe(u, 0, .14) * (1 - sobe(t, 1.9, 2.15))
    q = soma(q, rightArm=(22 * (C(o) - 1) * r, 0, 30 * S(o) * r), rightItem=(28 * (C(o) - 1) * r, 0, 40 * S(o) * r),
             body=(3 * C(o) * r, 10 * S(o) * r, 0))
    tr = sobe(t, 1.6, 2.0) * (1 if int(t * 20 + .5) % 2 else -1)
    return soma(q, rightArm=(3.5 * tr, 0, 2 * tr), rightItem=(6 * tr, 0, 0), leftArm=(3 * tr, 0, 0))


CONJ = {"barreira": (.25, barreira), "rapida": (.4, rapida), "media": (1.0, media), "forte": (1.8, forte), "suprema": (3.0, suprema)}


def soltar(forca, dur):
    """chicotada: um nada para trás, o golpe seco, a parada no impacto, o recuo e a volta"""
    f = list(CONJ).index(forca)
    ini = CONJ[forca][1](CONJ[forca][0])
    m = .8 + .1 * f
    arma = soma(ini, rightArm=(-24 - 8 * f, 4, 0), rightItem=(-34, 0, 0), body=(-4 - f, 6 + 2 * f, 0))
    golpe = P((-88, -10, 0), (22 * m, 0, 0), (26 * m, -14, -26), (20 * m, -24 * m, 0), (-6, 18 * m, 0),
              (30 * m, 0, 3), (-36 * m, 0, -3), -.5 * m)
    passa = soma(golpe, rightArm=(4, -2, 0), rightItem=(8, 0, 0), body=(2, -2, 0))
    recuo = P((-108, -4, 0), (-6, 0, 0), (-10, -16, -20), (6, -10, 0), (-2, 8, 0), (16, 0, 3), (-20, 0, -3))
    L = [(0, ini), (.06, arma), (.13, golpe, "bate"), (.19, passa, "solta"), (.26, golpe), (.38, recuo, "solta"), (dur, NADA)]
    return lambda t: chaves(t, L)


def desfeita(t):
    mole = P((-22, 14, 26), (78, 0, -40), (-8, -6, -30), (-10, -5, 0), (22, 0, 8), (-6, 0, 3), (10, 0, -3))
    q = chaves(t, [(0, P((-96, 0, 8), (0, 0, 0), (-40, 0, -20))), (.16, mole, "bate"), (.34, soma(mole, rightArm=(-8, 0, -8), rightItem=(-16, 0, 14))), (.6, NADA)])
    return q


def fp(x):
    return 0.0 if abs(x) < .005 else f"v.is_first_person ? 0.0 : ({round(x, 2)})"


def espelha(p):
    q = {}
    for o in OSSOS:
        v = p[TROCA.get(o, o)]
        q[o] = [-v[0], v[1], v[2]] if o == "root" else [v[0], -v[1], -v[2]]
    return q


def clipe(dur, pose, laco):
    n = max(2, int(dur * 30 + .5))
    tempos = [round(dur * i / n, 3) for i in range(n + 1)]
    out = {}
    for esq in (False, True):
        faixas = {}
        for t in tempos:
            p = pose(t)
            if esq: p = espelha(p)
            for o in OSSOS: faixas.setdefault(o, {})[f"{t:.3f}"] = [fp(x) for x in p[o]]
        usa = {o: f for o, f in faixas.items() if any(x != 0.0 for v in f.values() for x in v)}
        out["_e" if esq else ""] = {"loop": laco, "animation_length": dur, "bones": {o: {"position" if o == "root" else "rotation": f} for o, f in usa.items()}}
    return out


def em_1a(anim):
    """clipe de cajado (contínuas, fim) zerado em 1ª pessoa, e o espelho dele"""
    def valor(o, v, esq):
        if esq: v = [-v[0], v[1], v[2]] if o == "root" else [v[0], -v[1], -v[2]]
        return [fp(x) for x in v]
    out = {}
    for esq in (False, True):
        bones = {}
        for o, canais in anim["bones"].items():
            bones[TROCA.get(o, o) if esq else o] = {c: {t: valor(o, v, esq) for t, v in faixa.items()} for c, faixa in canais.items()}
        out["_e" if esq else ""] = {**anim, "bones": bones}
    return out


# o attachable tomba a varinha: DEITA (gen_armas) + APONTA (art/armas/varinhas.py)
EIXO = (62 + 90, 0, 0)


def apontada(nome, anim):
    """a contínua com varinha: braço erguido na linha do ombro e o pulso calculado para a ponta olhar para a frente"""
    import numpy as np
    import cajado_corpo as cj
    tronco = anim["bones"]["body"]["rotation"]["0.00"]
    ra = cj.braco(nome, tronco)
    P_ = cj.R(tronco) @ cj.R((ra[0] + cj.SEGURA, ra[1], ra[2]))
    u = cj.R(EIXO) @ np.array([0., 1, 0])
    alvo = np.array([0., .07, -1])
    ri = [round(x, 2) for x in cj.euler(P_.T @ cj.leva(P_ @ u, alvo) @ P_)]
    bones = dict(anim["bones"])
    faixa = bones["rightArm"]["rotation"]
    meio = faixa["0.00"][0]
    bones["rightArm"] = {"rotation": {t: [round(ra[0] + v[0] - meio, 2), ra[1], ra[2]] for t, v in faixa.items()}}
    bones["rightItem"] = {"rotation": {t: ri for t in faixa}}
    return {**anim, "bones": bones}


def acrescenta(anims):
    def poe(nome, par):
        for suf, a in par.items(): anims[f"animation.fendas.{nome}{suf}"] = a
    for forca, (dur, pose) in CONJ.items():
        poe(f"conjv_{forca}", clipe(dur, pose, "hold_on_last_frame"))
    for forca, dur in (("barreira", .55), ("rapida", .55), ("media", .55), ("forte", .55), ("suprema", .8)):
        assert anims[f"animation.fendas.solta_{forca}"]["animation_length"] == dur
        poe(f"soltav_{forca}", clipe(dur, soltar(forca, dur), False))
    poe("conjv_desfeita", clipe(.6, desfeita, False))
    for n in ("sopro", "feixe", "arco", "onda", "fim"):
        a = anims[f"animation.fendas.conj_{n}"]
        poe(f"conjv_{n}", em_1a(a if n == "fim" else apontada(n, a)))
