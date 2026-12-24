"""Catalisadores comuns: Cajado do Aprendiz e Selo Sagrado. Sóbrios, gastos, feitos à mão. Em caixas, como redondas.py.
Medidas em px do modelo a partir do meio da mão: y ao longo do item, z- = frente, x = lado. `rx` deita a caixa (graus, o topo
vai à frente) em torno de `em`; `osso` manda a caixa para um osso próprio (o laço do selo some em 1ª pessoa)."""
import numpy as np
from PIL import Image
from materiais import h
from redondas import ESPECIAIS, caixa, ruido

ESPECIAIS.update({
    "lenho": ruido(h("3f2a1b 533823 68482c 7c5a37"), .1, .4), "polido": ruido(h("6e4c2e 886139 a07848 b8915c"), .08, .3),
    "no": ruido(h("2a1c13 362418 442e1f"), .25), "tira": ruido(h("3a241c 50332a 66443a"), .3), "fibra": ruido(h("8c7c5c a8976f c2b189 d4c6a0"), .3, .2),
    "lasca": ruido(h("58709a 7690b8 9db6d6 c6d9ee"), .35), "lascaclara": ruido(h("a9c0dd cfe0f3 eef6ff"), .35),
    "bronze": ruido(h("6b5a33 86713f a18a4e b9a262"), .25), "patinado": ruido(h("37382a 494832 5a573b"), .3),
    "gasto": ruido(h("b59c5e ccb676 dfcc90"), .2), "osso_conta": ruido(h("a89c82 c4b99c d8cfb4"), .25),
})

# comprimento em px; `ponta` = `topo`, então 1 unidade = 1 px do modelo
CAJADO = 21.0
SELO = 6.0


def bloco(x, y, z, sx, sy, sz, mat, rx=0, em=None, osso=None):
    """caixa pelo centro"""
    c = caixa(y - sy / 2, sy, z - sz / 2, sz, x - sx / 2, sx, mat)
    if rx: c.update(rx=rx, em=em or (x, y, z))
    if osso: c["osso"] = osso
    return c


def cajado():
    C = []
    # haste torta: trechos que se sobrepõem, cada um um pouco fora do eixo e de grossura própria
    for y0, y1, x, z, e, mat in ((-11.0, -6.6, .30, .34, 1.16, "lenho"), (-7.0, -2.8, .06, .10, 1.34, "lenho"), (-3.2, 3.6, -.06, -.02, 1.50, "polido"),
                                 (3.2, 7.4, .12, .20, 1.30, "lenho"), (7.0, 11.2, .34, .46, 1.44, "lenho"), (10.8, 14.6, .14, .12, 1.24, "lenho")):
        C.append(bloco(x, (y0 + y1) / 2, z, e, y1 - y0, e * 1.1, mat))
    C += [bloco(.28, -11.3, .32, 1.4, .9, 1.46, "no"),                      # pé batido no chão
          bloco(.62, 8.3, .72, .8, 1.2, .9, "no"), bloco(-.66, -5.2, .0, .5, .8, .7, "no")]
    # a forquilha: um galho comprido que passa por cima da lasca e um toco curto atrás
    C += [bloco(.10, 15.6, .62, 1.02, 3.0, 1.12, "lenho", rx=-24), bloco(.04, 18.1, .86, .9, 3.0, .98, "lenho"),
          bloco(-.02, 19.9, .34, .78, 2.0, .86, "lenho", rx=38), bloco(-.06, 20.7, -.34, .64, 1.1, .7, "no", rx=68),
          bloco(.22, 15.0, -.74, .84, 2.4, .9, "lenho", rx=34)]
    # a lasca: presa torta, um lado maior que o outro
    em = (.0, 16.2, -.1)
    C += [bloco(.0, 16.2, -.14, 1.28, 2.8, 1.06, "lasca", rx=11, em=em), bloco(-.06, 18.0, -.10, .96, 1.1, .80, "lasca", rx=11, em=em),
          bloco(-.14, 18.8, -.04, .56, .9, .50, "lascaclara", rx=11, em=em), bloco(.34, 17.0, -.34, .78, 1.7, .56, "lascaclara", rx=11, em=em),
          bloco(-.46, 15.6, .06, .62, 1.5, .62, "lasca", rx=-9)]
    # amarras de fibra, frouxas e desencontradas, com a sobra pendurada e uma conta de osso
    C += [bloco(.12, 14.5, .04, 1.84, .56, 2.12, "fibra", rx=8), bloco(.16, 13.7, .12, 1.72, .50, 1.98, "fibra", rx=-7),
          bloco(.10, 13.0, .08, 1.62, .44, 1.86, "tira"),
          bloco(1.06, 12.0, -.22, .30, 2.1, .34, "fibra"), bloco(1.14, 10.3, -.16, .36, 1.6, .40, "fibra"), bloco(1.14, 9.1, -.16, .66, .9, .70, "osso_conta")]
    # empunhadura: duas tiras de couro gasto e um nó
    C += [bloco(-.06, 2.4, -.02, 1.74, .9, 1.88, "tira", rx=6), bloco(-.06, -1.9, -.02, 1.70, .8, 1.84, "tira", rx=-5),
          bloco(.86, 2.3, -.1, .4, .6, .6, "tira")]
    return desencosta(C)


def selo():
    """medalhão de bronze gasto, pendurado logo abaixo do punho e virado para a frente e para baixo; o cordão dá a volta na mão"""
    cx, cy, cz, t = 0.0, -4.1, -2.3, 34
    em = (cx, cy, cz)
    b = lambda dx, dy, sx, sy, sz, mat: bloco(cx + dx, cy + dy, cz, sx, sy, sz, mat, rx=t, em=em)
    C = [b(0, 0, 4.6, 2.5, .72, "patinado"), b(0, 0, 2.5, 4.6, .60, "patinado"), b(0, 0, 3.66, 3.66, .86, "bronze"),
         b(0, 0, 2.66, 2.66, 1.04, "patinado"),                                              # sulco
         b(0, 0, 2.10, 2.10, 1.20, "bronze"), b(0, 0, .56, 1.90, 1.42, "gasto"), b(0, .24, 1.66, .52, 1.56, "gasto"),
         b(-1.3, 1.3, .62, .62, 1.14, "gasto"), b(1.36, -1.28, .50, .50, 1.10, "patinado"),   # rebite e mossa
         b(0, 2.56, 1.20, .74, .92, "bronze")]                                                 # argola
    # dois cordões sobem da argola até a volta no punho
    for x in (-.52, .52):
        C += [bloco(x, -1.38, -2.96, .34, 2.2, .34, "tira", rx=-52)]
    # a volta na mão (some em 1ª pessoa, onde a mão não é desenhada)
    C += [bloco(0, -.72, -2.22, 4.56, .52, .34, "tira", osso="laco"), bloco(0, -.60, 2.22, 4.44, .46, .34, "tira", osso="laco"),
          bloco(2.22, -.66, 0, .34, .40, 4.20, "tira", osso="laco"), bloco(-2.22, -.66, 0, .34, .58, 4.32, "tira", osso="laco"),
          bloco(.9, -.50, -2.42, .76, .84, .42, "fibra", osso="laco")]
    # ponta solta do cordão, com nó e conta, do lado de fora
    C += [bloco(-2.46, -2.0, .5, .30, 2.6, .30, "tira", osso="laco"), bloco(-2.52, -3.5, .56, .56, .62, .56, "fibra", osso="laco"),
          bloco(-2.52, -4.2, .56, .70, .72, .70, "osso_conta", osso="laco")]
    return desencosta(C)


ICONE_SELO = [
    "................",
    ".......ll.......",
    "......l..l......",
    ".....l....l.....",
    ".....l....l.....",
    "......l..l......",
    "......kggk......",
    "....kkPPPPkk....",
    "...kPPbbbbPPk...",
    "...kPbbGGbbPk...",
    "..kPbbGGGGbbPk..",
    "..kPbbbGGbbbPk..",
    "...kPbbGGbbPk...",
    "...kPPbbbbPPk...",
    "....kkPPPPkk....",
    "......kkkk......",
]


def icone_selo():
    cor = {"k": "241d14", "P": "55523a", "b": "a18a4e", "G": "dfcc90", "g": "b9a262", "l": "6a4236"}
    im = np.zeros((16, 16, 4), np.uint8)
    for y, linha in enumerate(ICONE_SELO):
        for x, q in enumerate(linha):
            if q in cor: im[y, x] = [*(int(cor[q][i:i + 2], 16) for i in (0, 2, 4)), 255]
    return Image.fromarray(im)


def desencosta(C):
    """engrossa ou afina em 0,14 px a caixa posterior de cada par com faces coladas, até sobrar a folga"""
    for _ in range(40):
        ruins = confere(C)
        if not ruins: return C
        for i, j, eixo, *_ in ruins[:1]:
            k, t = {"x": ("x", "e"), "y": ("y", "h"), "z": ("z", "w")}[eixo]
            C[j][k] -= .07; C[j][t] += .14
    raise AssertionError(confere(C))


def confere(C, folga=.06):
    """faces quase no mesmo plano entre caixas que se cruzam piscam no jogo. Só compara caixas com a mesma inclinação."""
    ruins = []
    lim = lambda c: ((c["x"], c["x"] + c["e"]), (c["y"], c["y"] + c["h"]), (c["z"], c["z"] + c["w"]))
    for i, a in enumerate(C):
        for j in range(i + 1, len(C)):
            b = C[j]
            if (a.get("rx", 0), a.get("em")) != (b.get("rx", 0), b.get("em")): continue
            A, B = lim(a), lim(b)
            for k in range(3):
                if all(min(A[m][1], B[m][1]) - max(A[m][0], B[m][0]) > 1e-6 for m in range(3) if m != k):
                    for s in (0, 1):
                        if abs(A[k][s] - B[k][s]) < folga - 1e-9: ruins.append((i, j, "xyz"[k], s, round(A[k][s] - B[k][s], 3)))
    return ruins


if __name__ == "__main__":
    for f in (cajado, selo):
        print(f.__name__, len(f()), "faces coladas:", confere(f()))
