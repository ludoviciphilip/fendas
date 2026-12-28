#!/usr/bin/env python3
"""0.15.55: os 18 ícones 16x16 dos frascos (poções e preparos da Alquimia), desenhados à mão (grades de letras), com a mesma
silhueta dos modelos 3D (art/armas/frascos.py). Cada família tem a sua: poção = frasco quadrado com rolha; elixir = garrafa alta
em armação de ouro; óleo = pote baixo e escuro com pincel; arremesso = bola na rede com pavio; bruxa = cabaça torta com cordão;
borra = tigela. Roda depois do gen_assets.py e do art_items.py. Os itens, nomes e o item_texture saem do gen_assets.py."""
import os, sys
from pathlib import Path
from PIL import Image

ADDON = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else Path(__file__).resolve().parent.parent

# o contorno é #; . vazio. a/b/c = líquido claro/médio/escuro; o resto está em CORES
FORMAS = {
    "cura1": [
        "................", "................", "................", "................",
        "......####......", "......#oO#......", ".....##gv##.....", ".....#tTtT#.....",
        "....##gggv##....", "...#gvvvvvvv#...", "...#gwaaaabv#...", "...#gwaaaabv#...",
        "...#gaaaabbv#...", "...#vbbbbbcv#...", "....########....", "................",
    ],
    "cura2": [
        "................", "................", "......####......", "......#oO#......",
        ".....##oO##.....", ".....#KLKy#.....", ".....#KKKK#.....", "....##gggv##....",
        "..##gvvvvvvv##..", "..#gwaaaaaabv#..", "..#gwaaaaaabv#..", "..#gaaaaaabbv#..",
        "..#gaaaaabbbv#..", "..#vbbbbbbccv#..", "...##########...", "................",
    ],
    "cura3": [
        "................", "......####......", "......#oO#......", ".....#yYYy#.....",
        ".....#KLKy#.....", ".....##gv##.....", "..###gggvv###...", ".#yYgvvvvvvYy#..",
        ".#Ygwaaaaaabv#..", ".#gwaaFaFaabv#..", ".#gaaaFFFabbv#..", ".#gaaaaFabbbv#..",
        ".#Yvbbbbbbccvy#.", ".#yYvvvvvvvvYy#.", "..############..", "................",
    ],
    "mana": [
        "................", ".......##.......", "......#wa#......", ".....#waab#.....",
        "......#ab#......", ".....#sSSs#.....", "......#gv#......", "...#.##gv##.#...",
        "..#s#gvvvvv#s#..", "..##gwaaaabv##..", "...#gwaaaabv#...", "...#gaaaabbv#...",
        "...#gaaabbbv#...", "...#vbbbbbcv#...", "....########....", "................",
    ],
    "folego": [
        "................", "......####......", "......#oO#......", "......#oO#......",
        ".....##gv##.....", ".....#tTtT###...", "......#gv##gv#..", "..##.##gv##.#g#.",
        ".#wp##gvvvv##g#.", ".#wp#gwaaabv#v#.", "..#pp#waaabv##..", "..#p#gaaabbv#...",
        "...##gaabbbv#...", "....#vbbbbcv#...", ".....########...", "................",
    ],
    "elixir_prata": [
        ".....###........", "....#yY#........", "....#Y#.##......", "....#yY#yY#.....",
        ".....#yYY#......", "..####DD####....", ".#yYYY#DYYYy#...", "..####DD####....",
        "......#DD#......", "....##DDDd##....", "...#yYYYYYYy#...", "...#YwaaaabY#...",
        "...#YwaaaabY#...", "...#YaawabbY#...", "...#yYYYYYYy#...", "....########....",
    ],
    "elixir_coruja": [
        "....#.....#.....", "...#y#...#y#....", "...#yY###Yy#....", "...#YaaKaaY#....",
        "....#YaaaY#.....", "..####DD####....", ".#yYYY#DYYYy#...", "..####DD####....",
        "......#DD#......", "....##DDDd##....", "...#yYYYYYYy#...", "...#YwaaaabY#...",
        "...#YwaaaabY#...", "...#YaawabbY#...", "...#yYYYYYYy#...", "....########....",
    ],
    "oleo": [
        "................", "................", "................", "....######......",
        "...#kkKKKK#.....", "...#KKKKKK#.....", "....#DddD#......", "...#tTtTtT##....",
        "..#DDDDDDDD#L#..", ".#DdwwddddddL#..", ".#DdaaaaaabdM#..", ".#DdaaaaaabdM#..",
        ".#DdabbbbbcduU#.", ".#DDbbbbbccDuU#.", "..#########.##..", "................",
    ],
    "frasco": [
        "..........#E#...", ".........#r#....", "........#r#.....", "......##oO#.....",
        "......#oOO#.....", ".....#gggvv#....", "....#TtTtTtT#...", "...#aTaaaabTb#..",
        "..#awaTaabTbbb#.", "..#awaaTTbbbbc#.", "..#aaaaTTbbbbc#.", "..#baaTbbTbbcc#.",
        "...#bTbbbbTcc#..", "....#TtTtTtT#...", ".....########...", "................",
    ],
    "bruxa": [
        "..........h.h...", ".........hHhHh..", "..........hHH...", ".........#oO#...",
        "........#gv#....", ".......#gv#.....", ".....##awbb#....", ".....#awabbc#...",
        "......#abbc#....", ".....#FfFfF#....", "....#aaFabbb##..", "...#awaaaabbbc#.",
        "...#awaaaabbbc#.", "...#baaaabbbcc#.", "....#bbbbbccc#..", ".....########...",
    ],
    "borra": [
        "................", "..........##....", "..#v#......#h#..", "..###.....#h#...",
        "......###.#h#...", "...###aav##h###.", "..#MMaavaaahMM#.", ".#MaaaaaaaaaaaM#",
        ".#mMMMMMMMMMMtt#", ".#mnnnnnnnnnNt#.", "..#mnnnnnnnNNt#.", "..#nnnnnnnNNN#t.",
        "...#NnnnnNNN#.t.", "....#NNNNNN#....", ".....######.....", "................",
    ],
}
LINHA = "#1c1424"
CORES = {"g": "#d8f2e8", "v": "#6d968a", "o": "#c89a6c", "O": "#8a5a34", "t": "#c2a672", "T": "#5a421f", "K": "#3a2414", "L": "#a87444",
         "y": "#ffe98a", "Y": "#c8941c", "s": "#eef5fc", "S": "#8496a9", "w": "#ffffff", "p": "#a3b6c2", "F": "#d9323c", "f": "#8a1620",
         "D": "#33448a", "d": "#1b2656", "r": "#d8a060", "E": "#ffd84a", "h": "#c4ac62", "H": "#806426", "k": "#4a4762",
         "M": "#98684a", "m": "#704832", "n": "#4c2e1f", "N": "#321d12", "u": "#f2e6c4", "U": "#b9a57e"}
# o selo na tampa separa os óleos sem depender da cor: chama, floco e cruz (pontos, cor)
SELOS = {"oleo_fogo": ([(6, 2), (6, 3), (7, 3)], "#ff9a3c"), "oleo_gelo": ([(5, 2), (7, 2), (6, 3), (5, 4), (7, 4)], "#e8fbff"),
         "oleo_sagrado": ([(6, 2), (5, 3), (6, 3), (7, 3), (6, 4)], "#ffe478")}
# (forma, líquido claro/médio/escuro, trocas de cor, penduricalho)
ITENS = {
    "pocao_cura_1": ("cura1", "#ff7a6a #d8323a #8c1826", {}, None),
    "pocao_cura_2": ("cura2", "#ff6a60 #cc2634 #82101f", {}, None),
    "pocao_cura_3": ("cura3", "#ff5a5a #c0152a #74061a", {}, None),
    "pocao_mana": ("mana", "#74c4ff #3a6ce0 #24308c", {}, None),
    "pocao_folego": ("folego", "#a6f07c #4cbc62 #1f7250", {}, None),
    "elixir_prata": ("elixir_prata", "#f4f8ff #b4c0d8 #74809c", {}, None),
    "elixir_coruja": ("elixir_coruja", "#ffa434 #d9761c #8a420c", {}, None),
    # o óleo tem vidro verde-escuro no lugar do azul do elixir
    "oleo_fogo": ("oleo", "#ffab3c #e4551c #992012", {"D": "#37604f", "d": "#1c382d", "K": "#242230"}, None),
    "oleo_gelo": ("oleo", "#a4ecfa #45a8dc #235a92", {"D": "#37604f", "d": "#1c382d", "K": "#242230"}, None),
    "oleo_sagrado": ("oleo", "#ffe478 #e0aa24 #946010", {"D": "#37604f", "d": "#1c382d", "K": "#242230"}, None),
    "frasco_nevoa": ("frasco", "#c8c2dc #8f89aa #565072", {}, None),
    "frasco_acido": ("frasco", "#c2f93c #74c416 #3e7610", {}, None),
    "frasco_gelo": ("frasco", "#8ce8fc #3fb0dc #2468a0", {}, None),
    "bruxa_trocapele": ("bruxa", "#dca2f4 #9a54c4 #5a2a78", {"F": "#7d5230", "f": "#402514", "g": "#e6e2f4", "v": "#8d88a8"}, "pele"),
    "bruxa_sapo": ("bruxa", "#a8ec6a #58ac38 #2a6a30", {"F": "#c2a672", "f": "#6a532e", "g": "#e6e2f4", "v": "#8d88a8"}, "sapo"),
    "bruxa_mentira": ("bruxa", "#ffa2cc #e0509a #92245c", {"g": "#e6e2f4", "v": "#8d88a8"}, "mentira"),
    "bruxa_lua": ("bruxa", "#8aa8ff #4560cc #252e78", {"g": "#e6e2f4", "v": "#8d88a8"}, "lua"),
    "borra": ("borra", "#a2ae58 #74802e #4a5420", {"v": "#c8cf84", "t": "#c2a672"}, None),
}
# penduricalho no canto de baixo da cabaça (x0 = 0, y0 = 10): (grade, cores)
PENDENTES = {
    "pele": (["###.....", "#QQ#....", "#zQ#....", ".#Qz#...", "..##...."], {"Q": "#d3dc9c", "z": "#55603a"}),
    "sapo": ([".#..#...", "#E##E#..", "#QQQQ#..", "#zQQz#..", ".####..."], {"Q": "#2b6a28", "z": "#56a844", "E": "#ffd84a"}),
    "mentira": (["#####...", "#QQzz#..", "#KQzQ#..", "#QFzF#..", ".####..."], {"Q": "#ffffff", "z": "#242230", "K": "#14111c", "F": "#d9323c"}),
    "lua": (["..###...", ".#QQ#...", "#QQ#....", "#QQ###..", ".#QQQ#.."], {"Q": "#f2f7ff"}),
}


def cor(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


def icone(nome):
    forma, liquido, trocas, pendente = ITENS[nome]
    g = FORMAS[forma]
    assert len(g) == 16 and all(len(l) == 16 for l in g), (forma, [len(l) for l in g])
    a, b, c = liquido.split()
    pal = {**CORES, **trocas, "#": LINHA, "a": a, "b": b, "c": c}
    im = Image.new("RGBA", (16, 16))
    for y, l in enumerate(g):
        for x, ch in enumerate(l):
            if ch != ".":
                im.putpixel((x, y), cor(pal[ch]))
    pontos, tom = SELOS.get(nome, ((), None))
    for xy in pontos:
        im.putpixel(xy, cor(tom))
    if pendente:
        linhas, cores = PENDENTES[pendente]
        for dy, l in enumerate(linhas):
            for dx, ch in enumerate(l):
                if ch != ".":
                    im.putpixel((dx, 10 + dy), cor(LINHA if ch == "#" else cores[ch]))
    return im


def folha(caminho):
    S = Image.new("RGBA", (6 * 208, 3 * 208), (58, 54, 66, 255))
    for i, nome in enumerate(ITENS):
        big = icone(nome).resize((192, 192), Image.NEAREST)
        S.alpha_composite(big, (i % 6 * 208 + 8, i // 6 * 208 + 8))
        S.alpha_composite(icone(nome).resize((32, 32), Image.NEAREST), (i % 6 * 208 + 4, i // 6 * 208 + 4))
    S.convert("RGB").save(caminho)


def main():
    d = ADDON / "RP/textures/items"
    d.mkdir(parents=True, exist_ok=True)
    for nome in ITENS:
        icone(nome).save(d / f"{nome}.png")
    print("gen_preparos:", len(ITENS), "ícones")


if __name__ == "__main__":
    folha(sys.argv[1]) if len(sys.argv) > 1 else main()
