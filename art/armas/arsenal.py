#!/usr/bin/python3
"""Arsenal (0.13.33/34): armas marcantes tiradas do concept escolhido (docs/concept/arsenal) para a grade de pixels do mod.
Escreve <id>_{frente,costas}.png; rodar de novo desfaz retoques à mão. A espessura sai da distância até a borda (`volume`)."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as nd

AQUI = Path(__file__).parent
C = AQUI.parents[1] / "docs/concept/arsenal"
# id: concept, faixa horizontal (fração), altura em pixels do modelo, cores, espelha
FONTE = {
    "noctambula": ("katana_lua", (.13, .34), 104, 22, True),
    "rosa_negra": ("espada_rosa", (.42, .60), 96, 24, False),
    "goela_fornalha": ("machado_fornalha", (.69, .98), 84, 26, False),
    "estilhaco": ("adaga_espelho", (.415, .60), 60, 20, False),
    "ceifa_inverno": ("alabarda_inverno", (.05, .38), 108, 24, False),
    "punho_colosso": ("maca_colosso", (.35, .62), 74, 26, False),
    "espinha_dragao": ("lanca_dragao", (.40, .60), 118, 22, False),
    "coral_abissal": ("tridente_abissal", (.09, .335), 116, 24, False),
    "asa_osso": ("arco_asas", (.70, .91), 92, 26, False),
    "epitafio": ("espadona_lapide", (.375, .625), 118, 26, False),
    "sol_morto": ("espadona_eclipse", (.40, .60), 118, 26, False),
    "orgao": ("fogo_orgao", (.44, .57), 100, 26, False),
}


CLAREIA = {"sol_morto": .74, "rosa_negra": .68, "goela_fornalha": .8, "orgao": .8, "coral_abissal": .88, "estilhaco": .92}   # gama: as escuras precisam ler à noite

FECHA = {"punho_colosso": 11, "epitafio": 1, "sol_morto": 1}


def tira(nome):
    f, (a, b), alto, cores, vira = FONTE[nome]
    im = np.asarray(Image.open(next(C.glob(f"{f}_1.*"))).convert("RGB")).astype(float)
    im = im[:, int(a * im.shape[1]):int(b * im.shape[1])]
    bg = np.median(np.concatenate([im[:12].reshape(-1, 3), im[:, :6].reshape(-1, 3), im[:, -6:].reshape(-1, 3)]), 0)
    dif = np.abs(im - bg).sum(2)
    croma = im.max(2) - im.min(2)
    lum = im.mean(2)
    borda = nd.generic_gradient_magnitude(lum, nd.sobel)
    sombra = (croma < 16) & (lum < bg.mean() + 6) & (lum > 62) & (nd.uniform_filter(borda, 9) < 34)   # sombra no chão: cinza e lisa
    m = (dif > 46) & ~sombra
    m = nd.binary_opening(nd.binary_closing(m, iterations=2), iterations=1)
    lab, n = nd.label(nd.binary_dilation(m, iterations=9))
    tam = nd.sum(m, lab, range(1, n + 1))
    m &= lab == 1 + int(np.argmax(tam))
    ys, xs = np.where(m)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    p = (y1 - y0) / alto
    # pedra cinza sobre fundo cinza: fecha o que a máscara comeu; vão grande é desenho (meia-lua, moldura)
    if nome in FECHA: m = nd.binary_fill_holes(nd.binary_closing(np.pad(m, 40), iterations=FECHA[nome])[40:-40, 40:-40])
    if nome != "asa_osso":
        furo, k = nd.label(nd.binary_fill_holes(m) & ~m)
        area = nd.sum(furo > 0, furo, range(1, k + 1))
        m |= np.isin(furo, 1 + np.where(area < 4 * p * p)[0])
    W = int(np.ceil((x1 - x0) / p))
    O = np.zeros((alto, W, 4), np.uint8)
    for j in range(alto):
        for i in range(W):
            s = np.s_[int(y0 + j * p):max(int(y0 + j * p) + 1, int(y0 + (j + 1) * p)), int(x0 + i * p):max(int(x0 + i * p) + 1, int(x0 + (i + 1) * p))]
            q = m[s]
            if q.size and q.mean() > .5: O[j, i] = [*np.median(im[s][q], 0), 255]
    lab, n = nd.label(O[..., 3] > 0, np.ones((3, 3)))
    for k in range(1, n + 1):
        if (lab == k).sum() < 2: O[lab == k] = 0
    O[..., :3] = np.clip(255 * (O[..., :3] / 255.) ** CLAREIA.get(nome, 1), 0, 255)
    rgb = Image.fromarray(O[..., :3]).quantize(cores, method=Image.Quantize.MAXCOVERAGE, dither=0).convert("RGB")   # poucas cores: pixel limpo
    O[..., :3] = np.asarray(rgb); O[O[..., 3] == 0] = 0
    return O[:, ::-1] if vira else O


def volume(alfa, teto, passo=.8, fio=.7):
    """meia espessura por pixel: fina na borda, cheia no miolo, em poucos níveis para juntar caixas"""
    d = nd.distance_transform_edt(np.pad(alfa > 0, 1))[1:-1, 1:-1]
    e = np.minimum(teto, fio + (d - 1) * passo)
    return np.round(e / .6) * .6


if __name__ == "__main__":
    for n in sys.argv[1:] or FONTE:
        O = tira(n)
        Image.fromarray(O).save(AQUI / f"{n}_frente.png"); Image.fromarray(O[:, ::-1]).save(AQUI / f"{n}_costas.png")
        print(n, O.shape[:2])
