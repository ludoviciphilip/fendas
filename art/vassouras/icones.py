"""Ícones 32x32 das vassouras, na diagonal: a ponta no alto à direita, as cerdas no canto de baixo (mesma tela e mesma
luz de art/armas/focos_icones.py).

Uso: /usr/bin/python3 icones.py <folha.png> [pasta_dos_icones]"""
import sys
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "armas"))
from focos_icones import Tela  # noqa: E402


def bruxa():
    t = Tela(); galho = "3a2c20 5e4c39 78644b 9a8264"; palha = "6e5430 a98a52 c4a566 e6ca8c"
    t.linha([(11, 21), (14, 17), (17, 17), (19, 12), (23, 10), (24, 7), (28, 4)], galho, 3)
    t.poli([(9, 19), (13, 23), (10, 31), (6, 28), (4, 29), (1, 24), (3, 22), (1, 20)], palha)
    for p in ([(10, 22), (4, 27)], [(9, 21), (3, 23)], [(11, 23), (8, 29)]): t.linha(p, "8a6c3e", 1, True)
    t.linha([(8, 19), (13, 24)], "8a6c42 cfae74 e8d098", 2)
    t.poli([(13, 16), (17, 13), (21, 18), (19, 21), (18, 20), (17, 22), (15, 20), (14, 21)], "42706c 5f8f8a 7fb0a4")   # pano
    t.poli([(16, 17), (18, 16), (20, 19), (18, 20)], "a98f66 cbb692 e4d4ae")
    t.linha([(21, 11), (21, 15)], "8a6c42", 1, True)                       # frasco violeta
    t.poli([(19, 16), (23, 16), (23, 20), (19, 20)], "4a2288 9a4ae0 e6baff")
    t.linha([(26, 7), (27, 11)], "8a6c42", 1, True)                        # frasco verde
    t.poli([(25, 12), (29, 12), (29, 16), (25, 16)], "1f6a42 54c878 c8ffd2")
    t.pontos([(20, 17), (26, 13)], "ffffff")
    t.pontos([(2, 16), (5, 14), (15, 29), (30, 20)], "9ff5dc")
    return t


def lua():
    t = Tela(); cristal = "1c1240 33245e 4a3690 8c78cc"; cerda = "161a40 2c3470 4a4890 8088c0"
    t.linha([(11, 21), (26, 6)], cristal, 3)
    t.poli([(24, 5), (30, 1), (27, 8), (26, 9), (23, 6)], "3a2870 6a4aa8 b098e8")
    t.pontos([(17, 15), (21, 11), (14, 18)], "a890e0")
    t.poli([(8, 19), (13, 23), (8, 30), (6, 27), (3, 29), (3, 25), (1, 23), (4, 21)], cerda)
    for p in ([(9, 22), (5, 27)], [(8, 21), (3, 24)]): t.linha(p, "7078b8", 1, True)
    t.linha([(7, 18), (13, 24)], "5c6484 aab4cc e8eefc", 2)
    t.poli([(13, 16), (17, 13), (21, 18), (17, 21)], "222c54 35477e 4a60a0")
    t.linha([(13, 16), (17, 12)], "aab4cc dce4f2", 1)
    t.linha([(18, 20), (20, 23)], "2a3766", 1, True)
    t.linha([(19, 24), (23, 24), (23, 26), (19, 26), (19, 24)], "aab4cc", 1, True)
    for x, y in ((14, 6), (20, 2)):                                        # luas: cheia e meia
        t.disco(x, y + 1, 2, "aab4e0 eef2ff ffffff")
    t.pontos([(19, 3), (19, 4), (18, 3)], "39448a")
    t.pontos([(26, 13), (25, 14), (25, 15), (26, 16), (27, 16), (27, 13)], "eef2ff")
    t.disco(29, 21, 2, "39448a 46529c 6a76c0"); t.pontos([(28, 20), (28, 21), (28, 22)], "eef2ff")
    t.pontos([(2, 17), (1, 30), (12, 30), (7, 15)], "e8eaff")
    return t


def vento():
    t = Tela(); mad = "34221a 5c3f2c 7c5a40 a07a58"; pena = "241812 4e3628 6c4c36 8a684a"
    t.linha([(11, 21), (21, 11), (23, 10)], mad, 3)
    t.poli([(10, 19), (13, 23), (12, 30), (9, 27), (7, 30), (6, 26), (2, 28), (3, 24), (1, 21), (6, 22), (4, 17)], pena)
    for p in ([(10, 22), (8, 28)], [(9, 21), (3, 26)], [(8, 20), (3, 21)]): t.linha(p, "8a684a", 1, True)
    t.linha([(8, 19), (13, 24)], mad, 2)
    t.poli([(14, 15), (9, 11), (5, 5), (9, 7), (10, 5), (13, 9), (15, 8), (19, 13)], "432c20 6b4a34 9c7a58")   # asa de cima
    t.poli([(18, 18), (22, 22), (29, 25), (25, 24), (26, 27), (21, 24), (20, 27), (15, 21)], "432c20 6b4a34 9c7a58")
    t.linha([(10, 9), (16, 14)], "3e2a20", 1, True); t.linha([(23, 23), (18, 19)], "3e2a20", 1, True)
    t.poli([(21, 7), (25, 5), (28, 8), (27, 11), (23, 13), (20, 11)], mad)           # cabeça
    t.linha([(20, 7), (23, 4)], mad, 2)
    t.poli([(27, 6), (30, 8), (31, 11), (29, 13), (29, 11), (26, 9)], "6a645e 948e86 bcb6ae")   # bico
    t.pontos([(25, 8)], "ffc040"); t.pontos([(24, 8), (25, 7), (26, 8)], "1e130c")
    return t


def viva():
    t = Tela(); casca = "3e2a18 52391f 6a4a28"; osso = "8a7a54 c8b894 e8dcc0 f8f0dc"
    t.linha([(11, 21), (27, 5)], casca, 3)
    t.pontos([(25, 7), (24, 7), (23, 9), (20, 12), (19, 12), (21, 11), (27, 5)], "7d9238")
    t.linha([(22, 9), (18, 6), (17, 1)], osso, 2)                          # galhada
    t.linha([(19, 6), (14, 5), (13, 2)], osso, 1)
    t.linha([(23, 10), (26, 13), (30, 13)], osso, 2)
    t.linha([(26, 13), (27, 17), (30, 19)], osso, 1)
    t.linha([(27, 13), (29, 9)], osso, 1)
    t.poli([(9, 19), (13, 23), (12, 29), (10, 27), (8, 31), (6, 27), (2, 29), (3, 25), (1, 22), (4, 21), (2, 17), (7, 19)], "6a1e0e 9a3418 c2521c")
    t.poli([(8, 21), (10, 23), (7, 27), (4, 24)], "ac4a18 d2701e eca02c")
    t.pontos([(5, 27), (3, 22), (11, 26), (6, 20)], "f0c440")
    t.linha([(8, 19), (13, 24)], "5a3416 9a5c2c c08048", 2)
    t.poli([(13, 16), (17, 13), (21, 18), (17, 21)], "6a2a18 8a3e22 b4603a")
    t.pontos([(13, 17), (14, 18), (17, 13), (18, 15), (16, 14), (15, 19)], "62782c")
    t.pontos([(4, 12), (5, 11), (15, 30), (1, 14)], "e8781e")
    return t


ICONES = {"bruxa": bruxa, "lua": lua, "vento": vento, "viva": viva}


def icone(nome): return ICONES[nome]().imagem()


if __name__ == "__main__":
    S = Image.new("RGB", (len(ICONES) * 200, 240), (48, 48, 52))
    for i, n in enumerate(ICONES):
        im = icone(n)
        g = im.resize((192, 192), Image.NEAREST); S.paste(g, (i * 200 + 4, 4), g)
        S.paste((139, 139, 139), (i * 200 + 82, 200, i * 200 + 118, 236)); S.paste(im, (i * 200 + 84, 202), im)
        if len(sys.argv) > 2: im.save(Path(sys.argv[2]) / f"vassoura_{n}.png")
    S.save(sys.argv[1])
