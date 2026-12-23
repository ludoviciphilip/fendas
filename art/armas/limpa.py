#!/usr/bin/python3
"""Uma vez só: fecha buracos da extração e alinha frente e costas. Depois disto, retoque os PNG à mão."""
import numpy as np
from pathlib import Path
from PIL import Image
P = Path(__file__).parent
le = lambda n: np.asarray(Image.open(P / f"{n}.png")).copy()
def viz(S, j, i, prop=None):
    v = [S[y, x, :3] for y in range(max(0, j - 2), min(len(S), j + 3)) for x in range(max(0, i - 1), min(S.shape[1], i + 2)) if S[y, x, 3] and (prop is None or prop(S[y, x]))]
    return np.median(v, 0) if v else (150, 158, 170)
# ferro: a lâmina ocupa as colunas 10 a 16; os dentes escuros viram falhas de verdade
F = le("espada_ferro_frente"); O = F.copy(); H, W = F.shape[:2]
claro = lambda p: p[:3].mean() > 105
for j in range(55):
    xs = np.where(F[j, :, 3])[0]
    a, b = (xs.min(), xs.max()) if j < 8 else (10, 16)
    for i in range(a, b + 1):
        if not F[j, i, 3]:
            c = np.array(viz(O, j, i, claro)); s = {0: .93, 1: .86, 2: .97}.get(abs(i - 13), 1.03)
            F[j, i] = [*np.clip(c * s * (1 + .05 * np.sin(j * 1.9 + i * 2.3)), 0, 255), 255]
for j in range(9, 54):
    F[j, 13] = [*(np.array([92, 101, 114]) * (1 + .06 * np.sin(j * .8))), 255]
    for i in (10, 16):
        if F[j, i, :3].mean() < 100: F[j, i] = 0
for j in range(62, 78):
    for i in range(11, 16):
        if not F[j, i, 3]: F[j, i] = [*viz(O, j, i), 255]
Image.fromarray(F).save(P / "espada_ferro_frente.png"); Image.fromarray(F[:, ::-1]).save(P / "espada_ferro_costas.png")
# celeste: simétrica em torno da coluna 9
F = le("espada_celeste_frente"); C = le("espada_celeste_costas"); H, W = F.shape[:2]
N = np.zeros((H, 19, 4), np.uint8); N[:] = F[:, :19]
for _ in range(2):
    O = N.copy()
    for j in range(36, H - 1):
        for i in range(1, 18):
            if not O[j, i, 3] and sum(bool(O[j + b, i + a, 3]) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) >= 3: N[j, i] = [*viz(O, j, i), 255]
for j in range(H):  # um lado completa o outro
    for i in range(19):
        if not N[j, i, 3] and N[j, 18 - i, 3] and j >= 36: N[j, i] = N[j, 18 - i]
B = N[:, ::-1].copy()
for j in range(51, 63):
    for i in range(5, 14):
        if i < C.shape[1] and C[j, i, 3] and B[j, i, 3]: B[j, i] = C[j, i]
Image.fromarray(N).save(P / "espada_celeste_frente.png"); Image.fromarray(B).save(P / "espada_celeste_costas.png"); print(F.shape, N.shape)
