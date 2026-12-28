#!/usr/bin/env python3
"""0.15.54: ícones 16x16 dos preparos da Alquimia, desenhados à mão (grades de letras). Cada tipo tem a sua silhueta:
elixir = ampola alta com tampa de metal; óleo = almotolia chata com bico; frasco = bomba redonda com pavio;
poção de bruxa = cabaça torta com rolha; borra = tigela de barro. Roda depois do gen_assets.py.
Os itens, nomes e o item_texture saem do gen_assets.py."""
import os, sys
from pathlib import Path
from PIL import Image

ADDON = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else Path(__file__).resolve().parent.parent

# o contorno é #; . vazio
FORMAS = {
    "elixir": [
        "................",
        "......####......",
        ".....#MmmN#.....",
        "......####......",
        "......#gv#......",
        "......#gv#......",
        ".....#gvvv#.....",
        "....#gaaaab#....",
        "....#gaaaab#....",
        "....#aaEEab#....",
        "....#aaEEab#....",
        "....#aaaabb#....",
        "....#abbbbc#....",
        ".....#bccc#.....",
        "......####......",
        "................",
    ],
    "oleo": [
        "................",
        "................",
        "..........##....",
        ".........#mN#...",
        "....####..#mN#..",
        "...#MmmN#..##...",
        "....#gv#..#.....",
        "..###gv###......",
        ".#gaaaaaaab#....",
        "#gaaaEEaaaab#...",
        "#gaaEEEEaaab##..",
        "#aaaaEEaaabbN#..",
        "#baaaaaaabbb##..",
        ".#bbbbbbbbc#....",
        "..##########....",
        "................",
    ],
    "frasco": [
        "..........#E#...",
        ".........#E#....",
        "........#r#.....",
        "......##r##.....",
        "......#MmN#.....",
        "....###gv###....",
        "...#gggaaaab#...",
        "..#ggaaaaaaab#..",
        "..#gaaaaaaaab#..",
        "..#rrrrrrrrrr#..",
        "..#aaaaEEaaab#..",
        "..#aaaaaaaabb#..",
        "...#baaaaabb#...",
        "....#bbbbbc#....",
        ".....######.....",
        "................",
    ],
    "bruxa": [
        ".........##.....",
        "........#Rr#....",
        ".......#Rr#.....",
        ".......#gv#.....",
        "......#gv#......",
        ".....#gaab#.#...",
        "....#gaaaab#t#..",
        ".....#aaab##TT#.",
        "......#ab#..##..",
        "....##gaab##....",
        "...#ggaaaaab#...",
        "..#gaaEEEEaab#..",
        "..#aaaEEEEaab#..",
        "..#baaaaaabbc#..",
        "...#bbbbbbcc#...",
        "....########....",
    ],
    "borra": [
        "................",
        "................",
        "......##........",
        ".....#gv#.......",
        "......##...##...",
        "..........#vv#..",
        "....######.##...",
        "..##aaaaaa##....",
        ".#ggaabaaaaa##..",
        "#MMMMMMMMMMMMm#.",
        "#mmnnnnnnnnnnN#.",
        ".#mnnEnnnEnnN#..",
        ".#NnnnnnnnnNN#..",
        "..#NNnnnnNNN#...",
        "...#########....",
        "................",
    ],
}
LINHA = "#1c1424"
VIDRO = {"g": "#f4fbff", "v": "#b9d3e8", "M": "#f2c96a", "m": "#b98a37", "N": "#73501f", "r": "#d8c49a", "R": "#b0733f", "t": "#c9b48a", "T": "#8a7250"}
# (forma, líquido claro/médio/escuro, emblema, pontos do emblema que ficam apagados)
ITENS = {
    "elixir_prata": ("elixir", "#cfd9e8 #93a1ba #5d6880", "#ffffff", {}),
    "elixir_coruja": ("elixir", "#d9761c #b45c14 #7a340c", "#fff2c0", {}),
    "oleo_fogo": ("oleo", "#ff9a3c #d9481f #8c1f14", "#ffe88a", {}),
    "oleo_gelo": ("oleo", "#8fe3f6 #3f9bd1 #235a92", "#ffffff", {}),
    "oleo_sagrado": ("oleo", "#f2c84a #c8901c #855510", "#fffdf0", {}),
    "frasco_nevoa": ("frasco", "#aaa4c0 #7a7494 #4d4868", "#f4f2ff", {}),
    "frasco_acido": ("frasco", "#8fd12a #5a9a16 #335f10", "#f2ffb0", {}),
    "frasco_gelo": ("frasco", "#6fd0ee #3a98c4 #235a86", "#ffffff", {}),
    "bruxa_trocapele": ("bruxa", "#c98fe0 #8b4bb0 #54286f", "#e8d5b0", {}),
    "bruxa_sapo": ("bruxa", "#8fd65a #4b9a35 #28602f", "#fff27a", {}),
    "bruxa_mentira": ("bruxa", "#ff8fc0 #d4478a #8a2257", "#ffffff", {}),
    "bruxa_lua": ("bruxa", "#6f8cf0 #3b4fb8 #232c70", "#eef4ff", {}),
    "borra": ("borra", "#8a9a4a #63702f #454e22", "#3a2418", {}),
}
BARRO = {"M": "#c98a5a", "m": "#a8663c", "n": "#8a4e30", "N": "#62341f", "g": "#cfe07a", "v": "#94a83e"}
# o desenho dentro do líquido distingue os irmãos de mesma forma (além da cor); (x, y) do canto, por forma
CANTO = {"elixir": (5, 8), "oleo": (3, 9), "frasco": (5, 10), "bruxa": (4, 11)}
EMBLEMAS = {
    "elixir_prata": ["..XX..", "..XX..", ".XXXX.", ".XXXX.", "..XX.."], "elixir_coruja": ["XXXXXX", "X#XX#X", "XXXXXX", "..##.."],
    "oleo_fogo": ["..X...", "..XX..", ".XXXX.", "..XX.."], "oleo_gelo": ["X.X.X.", ".XXX..", "XXXXX.", ".XXX..", "X.X.X."], "oleo_sagrado": ["..X...", "XXXXX.", "..X...", "..X..."],
    "frasco_nevoa": [".XXX..", "X...X.", "..XXX."], "frasco_acido": ["..X...", ".XXX..", "..X..."], "frasco_gelo": ["X.X.X.", ".XXX..", "X.X.X."],
    "bruxa_trocapele": ["X.....X", ".X.X.X.", "..X.X.."], "bruxa_sapo": ["XX...XX", "X#...#X", ".XXXXX."], "bruxa_mentira": ["XXX.XXX", "X#X.X#X", ".X...X."], "bruxa_lua": ["..XXX..", ".XX....", "..XXX.."],
}


def cor(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


def icone(nome):
    forma, liquido, emblema, _ = ITENS[nome]
    g = FORMAS[forma]
    assert len(g) == 16 and all(len(l) == 16 for l in g), forma
    a, b, c = liquido.split()
    pal = {**VIDRO, "#": LINHA, "a": a, "b": b, "c": c, "E": emblema}
    if forma == "borra":
        pal.update(BARRO, a=a, b=b, E=emblema)
    im = Image.new("RGBA", (16, 16))
    desenho = EMBLEMAS.get(nome)
    for y, l in enumerate(g):
        for x, ch in enumerate(l):
            if ch == ".":
                continue
            if ch == "E" and forma != "borra":
                ch = "a"
            im.putpixel((x, y), cor(pal[ch]))
    if desenho:
        x0, y0 = CANTO[forma]
        for dy, l in enumerate(desenho):
            for dx, ch in enumerate(l):
                x, y = x0 + dx, y0 + dy
                if ch != "." and y < 16 and g[y][x] in "aEbgr":
                    im.putpixel((x, y), cor(emblema if ch == "X" else LINHA))
    return im


def folha(caminho):
    S = Image.new("RGBA", (5 * 208, 3 * 208), (58, 54, 66, 255))
    for i, nome in enumerate(ITENS):
        big = icone(nome).resize((192, 192), Image.NEAREST)
        S.alpha_composite(big, (i % 5 * 208 + 8, i // 5 * 208 + 8))
        S.alpha_composite(icone(nome).resize((32, 32), Image.NEAREST), (i % 5 * 208 + 4, i // 5 * 208 + 4))
    S.convert("RGB").save(caminho)


def main():
    d = ADDON / "RP/textures/items"
    d.mkdir(parents=True, exist_ok=True)
    for nome in ITENS:
        icone(nome).save(d / f"{nome}.png")
    print("gen_preparos:", len(ITENS), "ícones")


if __name__ == "__main__":
    folha(sys.argv[1]) if len(sys.argv) > 1 else main()
