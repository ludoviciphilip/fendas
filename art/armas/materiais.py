#!/usr/bin/python3
"""Espadas dos outros materiais, a partir da de ferro aprovada: mesma forma, outra matéria (concept arma_espada_materiais_a).
Escreve espada_<material>_{frente,costas}.png. Rodar de novo desfaz retoques à mão nesses arquivos."""
import numpy as np
from pathlib import Path
from PIL import Image

P = Path(__file__).parent
F = np.asarray(Image.open(P / "espada_ferro_frente.png").convert("RGBA")).copy()
H, W = F.shape[:2]
h = lambda s: [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in s.split()]
# rampas do escuro ao claro: lâmina, guarda e pomo
M = {
    "madeira": (h("3f2a17 553a20 6b4a2a 80603a 94714a"), h("38240f 4a321a 5f4324 755633")),
    "pedra": (h("4b4d4e 616364 787a7a 8e9090 a5a7a6"), h("424445 575959 6e7070 868888")),
    "cobre": (h("7a3a29 9c4f38 bd664a d5805f eaa283"), h("6b3324 8d4732 ad5d43 c97a5b")),
    "ouro": (h("7a5a1e a37c2c c79f42 dfbf62 f1dc92"), h("6c4e19 91702a b58f3a d3b257")),
    "diamante": (h("2b7f8a 45a5ae 6cc8cd 9be2e2 d2f6f3"), h("20292f 303c43 44535a 5d6e74")),
    "netherite": (h("2a2329 3d343b 51464e 6d6069 95858e"), h("241e23 342c32 473d44 62555d")),
}


def rampa(cs, t):
    x = max(0, min(1, t)) * (len(cs) - 1)
    return cs[int(round(x))]


def main():
    for nome, (lam, gua) in M.items():
        rng = np.random.default_rng(sum(map(ord, nome)))
        O = np.zeros_like(F)
        for j in range(H):
            for i in range(W):
                p = F[j, i]
                if not p[3]: continue
                d, lum = abs(i - 13), float(p[:3].mean())
                azul = p[2] > p[0] * 1.15 and j >= 60
                if j < 55 and d <= 3:
                    t = (lum - 92) / 112
                    if d == 0 and j >= 9: t = .05 + .06 * np.sin(j * .8)          # sulco
                    elif nome == "madeira": t = .3 + .45 * t + .22 * np.sin(j * .33 + i * 2.6)     # veios ao comprido
                    elif nome == "pedra": t = .5 * t + .25 + rng.choice([-.22, 0, 0, .2])
                    elif nome in ("diamante", "ouro"): t = t * .7 + .3 * ((j + i * 2) % 17 < 5) + .05   # reflexo em diagonal
                    if nome == "netherite" and d == 3: t = max(t, .85)  # fio claro: some menos no escuro
                    c = rampa(lam, t)
                elif j < 60 or j >= 77:  # guarda (as pontas sobem acima da linha 55) e pomo
                    c = rampa(gua, (lum - 45) / 85)
                elif azul:                                              # o pano azul é só da de ferro
                    if d > 3: continue
                    c = [(58, 36, 24), (74, 46, 30), (92, 58, 38)][(j + i) % 3]
                else:
                    c = tuple(p[:3])
                if nome == "cobre" and d and (j < 60 or j >= 77) and np.sin(j * .47 + i * 1.3) + np.sin(j * .21 - i * .9) > 1.62:
                    c = [(74, 140, 116), (98, 166, 138)][(i + j) % 2]   # azinhavre
                O[j, i] = [*c, 255]
        Image.fromarray(O).save(P / f"espada_{nome}_frente.png")
        Image.fromarray(O[:, ::-1]).save(P / f"espada_{nome}_costas.png")


if __name__ == "__main__":
    main()
