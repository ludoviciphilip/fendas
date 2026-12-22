"""Diário em constelação (concept docs/privado/ui/diario_1). Usado por gen_ui.py; conteúdo em src/ui/diario.ts.

Título: fdia:<figura, 4 letras><título da anotação>. Índices dos botões (iguais aos de src/ui/diario.ts):
  0-5 abas (só ícone) | 6-12 estrelas (texto + ícone da estrela) | 13 ação | 14 fechar | 15 caixa do texto (ou troca de página) | 16-21 fios entre as estrelas | 22 sétima aba
"""
from PIL import Image, ImageDraw

# posição horizontal de cada estrela na zona do mapa (fração), como no concept
# igual a PAGINAS em src/ui/diario.ts: False = o texto rola; True = páginas trocadas por botão (plano B)
PAGINAS = False
XS = [.16, .70, .52, .20, .08, .84, .44]
OURO, LUZ, APAGADO = (214, 172, 88), (255, 226, 140), (92, 94, 108)
ICONES = {  # 16x16, desenhados à mão
    "espada": ["................", ".............##.", "............###.", "...........###..", "..........###...", ".........###....", "........###.....", ".......###......", "..#...###.......", "..##.###........", "...####.........", "....##..........", "...#.##.........", ".##...##........", ".##.............", "................"],
    "chave": ["................", "..........####..", ".........##..##.", ".........#....#.", ".........#....#.", ".........##..##.", "........######..", ".......##.......", "......##........", ".....##.........", "....###.........", "...##.##........", "..###..#........", ".##.##..........", ".#...#..........", "................"],
    "olho": ["................", "................", "................", ".....######.....", "...##......##...", "..#...####...#..", ".#...##..##...#.", "#....#.##.#....#", "#....#.##.#....#", ".#...##..##...#.", "..#...####...#..", "...##......##...", ".....######.....", "................", "................", "................"],
    "espiral": ["................", ".....######.....", "...##......##...", "..#..........#..", ".#....####....#.", ".#...#....#...#.", "#...#..##..#..#.", "#...#.#..#.#..#.", "#...#.#....#..#.", "#...#..####..#..", ".#...#......#...", ".#....######....", "..#.............", "...##......#....", ".....######.....", "................"],
    "lua": ["................", "......#####.....", "....###.........", "...###..........", "..###...........", "..##............", ".###............", ".###............", ".###............", ".###............", "..##............", "..###........#..", "...###.....##...", "....########....", "......####......", "................"],
    "caveira": ["................", ".....######.....", "...##......##...", "..#..........#..", ".#............#.", ".#..###..###..#.", ".#..###..###..#.", ".#..###..###..#.", ".#.....##.....#.", "..#....##....#..", "...##......##...", "....#.#..#.#....", "....#.#..#.#....", "....########....", "................", "................"],
    "balanca": ["................", ".......##.......", ".......##.......", "..############..", "..#....##....#..", ".#.#...##...#.#.", ".#.#...##...#.#.", "#...#..##..#...#", "#...#..##..#...#", "#####..##..#####", ".###...##...###.", ".......##.......", ".......##.......", ".....######.....", "....########....", "................"],
}


def texturas(tex, moldura):
    moldura("dia_pagina", (27, 31, 43, 255), (52, 58, 76, 255), (52, 58, 76, 255))
    for n, d in enumerate(ICONES.values()):
        assert len(d) == 16 and all(len(l) == 16 for l in d), n
        for s, cor in enumerate(((150, 120, 66), LUZ)):
            im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
            for y, l in enumerate(d):
                for x, c in enumerate(l):
                    if c == "#":
                        im.putpixel((x, y), (*cor, 255))
            im.save(tex / f"dia_aba{n}{'ab'[s]}.png")
    # estrelas: a apagada, b conhecida, c escolhida, d nova
    for nome, raio, cor in (("a", 2, APAGADO), ("b", 4, OURO), ("c", 7, LUZ), ("d", 5, (150, 214, 255))):
        im = Image.new("RGBA", (15, 15), (0, 0, 0, 0))
        for k in range(-raio, raio + 1):
            a = int(255 * (1 - abs(k) / (raio + 1)) ** .6)
            for x, y in ((7 + k, 7), (7, 7 + k)):
                im.putpixel((x, y), (*cor, a))
        if raio > 3:
            for x, y in ((6, 6), (8, 6), (6, 8), (8, 8)):
                im.putpixel((x, y), (*cor, 200))
        im.putpixel((7, 7), (255, 250, 232, 255) if raio > 2 else (*cor, 255))
        im.save(tex / f"dia_estrela_{nome}.png")
    W, H = 96, 280
    for i in range(6):
        for nome, cor, passo in (("a", (70, 74, 92, 150), 3), ("b", (*OURO, 235), 1)):
            im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            x0, y0, x1, y1 = XS[i] * W, (i + .5) * H / 7, XS[i + 1] * W, (i + 1.5) * H / 7
            n = int(max(abs(x1 - x0), abs(y1 - y0)))
            for k in range(8, n - 7):  # não encosta na estrela
                if k % 4 < (3 if passo == 1 else 1):
                    im.putpixel((min(W - 1, round(x0 + (x1 - x0) * k / n)), round(y0 + (y1 - y0) * k / n)), cor)
            im.save(tex / f"dia_fio{i}{nome}.png")
    # mancha de noite atrás da ilustração
    import random
    r = random.Random(5)
    im = Image.new("RGBA", (120, 80), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for _ in range(420):
        a, b = r.gauss(0, .36), r.gauss(0, .34)
        if a * a + b * b < .8:
            x, y, s = int(60 + a * 58) // 4 * 4, int(40 + b * 38) // 4 * 4, r.choice((4, 8, 12))
            d.rectangle((x, y, min(119, x + s - 1), min(79, y + s - 1)), fill=(6, 8, 18, 255))
    for _ in range(46):
        x, y = r.randrange(120), r.randrange(80)
        if im.getpixel((x, y))[3]:
            im.putpixel((x, y), (190, 186, 170, r.randrange(90, 255)))
    im.save(tex / "dia_noite.png")
    im = Image.new("RGBA", (320, 180), (0, 0, 0, 0))
    for _ in range(70):
        im.putpixel((r.randrange(320), r.randrange(180)), (170, 174, 196, r.randrange(30, 110)))
    im.save(tex / "dia_ceu.png")
    Image.new("RGBA", (4, 4), (0, 0, 0, 0)).save(tex / "fig_nada.png")


def telas(h):
    """h: componentes de ui_escolha.telas"""
    fixo, dupla, clique, nome, icone, imagem, canto, vao, painel, coluna, rolagem, corpo, titulo, figura, ve, col, FOCO = (h[k] for k in (
        "fixo", "dupla", "clique", "nome", "icone", "imagem", "canto", "vao", "painel", "coluna", "rolagem", "corpo", "titulo", "figura", "ve", "col", "FOCO"))
    some = [{**col, "binding_name": "#form_button_text"}, ve("(not (#form_button_text = '-'))", "#visible")]

    def livro(tam, dentro):
        """a moldura das outras janelas, com um céu só de estrelas soltas: linhas de enfeite confundiam com a constelação"""
        q = painel(tam, dentro, "")
        next(c for c in q["controls"] if "ceu" in c)["ceu"]["texture"] = imagem("dia_ceu", [1, 1])["texture"]
        return q

    def linha(sel, i):
        return [
            {"nome": {"type": "panel", "size": ["66%", "100%"], **canto("top_left"), "controls": [{"t": nome(sel, size=["100% - 8px", "default"], offset=[7, 0], **canto("left_middle"))}]}},
            {"zona": {"type": "stack_panel", "orientation": "horizontal", "size": ["34%", "100%"], **canto("top_right"), "controls": [
                {"v": {"type": "panel", "size": [f"{round(XS[i] * 100)}% - 7px", "100%"]}},
                {"lugar": {"type": "panel", "size": [15, "100%"], "controls": [{"e": icone([15, 15])}]}},
            ]}},
        ]

    return {
        "fdia_aba": dupla(lambda sel: [{"icone": icone([16, 16])}]),
        **{f"fdia_linha{i}": dupla(lambda sel, i=i: linha(sel, i), base="esc_vazio") for i in range(7)},
        # casa vazia não aparece nem recebe foco
        **{f"fdia_casa{i}": {"type": "panel", "size": ["100%", "100%"], "bindings": some, "controls": [{f"b@server_form.fdia_linha{i}": {}}]} for i in range(7)},
        "fdia_pagina": {"type": "panel", "size": ["100%", "100%"], "bindings": some, "controls": [{"b@server_form.fesc_pagina": {}}]},
        # caixa do texto: com ela em foco, cima e baixo rolam; esquerda e direita saem. Sem ação ao apertar
        "fdia_caixa": {"type": "panel", "size": ["100%", "100%"], "bindings": some, "controls": [{"botao@common.button": {
            "size": ["100%", "100%"], "$focus_wrap_enabled": False,
            "button_mappings": [{"from_button_id": f"button.menu_{d}", "to_button_id": f"button.scroll_{d}", "mapping_type": "focused"} for d in ("up", "down")],
            "controls": [{n: {"type": "panel", "size": ["100%", "100%"], "controls": [{"q": imagem(t, ["100% + 6px", "100% + 4px"], layer=1)}]}}
                         for n, t in (("default", "esc_vazio"), ("hover", "dlg_botao_foco"), ("pressed", "dlg_botao_foco"))],
        }}]},
        "fdia_fio": icone(["100%", "100%"], keep_ratio=False),
        "fdia_botao": dupla(lambda sel: [{"texto": nome(sel, size=["default", "default"], color=[.86, .69, .36])}]),
        "fdia_acao": {"type": "panel", "size": ["100%", "100%"], "bindings": some, "controls": [{"b@server_form.fdia_botao": {}}]},
        "fdia_lista": {"type": "stack_panel", "orientation": "vertical", "size": ["100% - 6px", "100%c"], **canto("top_left"), "controls": [
            {"corpo": corpo},
        ]},
        "fdia_conteudo": {"type": "panel", "size": ["100%", "100%"], "controls": [
            {"sombra": {"type": "image", "texture": "textures/ui/Black", "size": ["100%", "100%"], "alpha": .5, "layer": 0}},
            {"partes": {"type": "stack_panel", "orientation": "horizontal", "size": ["97%", "94%"], "max_size": [620, 340], "layer": 1, "controls": [
                {"abas": {"type": "stack_panel", "orientation": "vertical", "size": [27, "100%"], "controls": [
                    {"v0": vao(8)},
                    *({f"a{i}": {"type": "panel", "size": ["100%", "13.2%"], "controls": [{"b": fixo(i if i < 6 else 22, "fdia_aba", ["100% - 1px", "100% - 4px"])}]}} for i in range(7)),
                ]}},
                {"livro": livro(["fill", "100%"], [
                    {"folhas": {"type": "stack_panel", "orientation": "horizontal", "size": ["100% - 12px", "100% - 12px"], "layer": 5, "controls": [
                        {"esquerda": {"type": "panel", "size": ["50%", "100%"], "controls": [
                            {"fios": {"type": "panel", "size": ["34%", "100%"], "layer": 1, **canto("top_right"), "controls": [
                                {f"f{i}": fixo(16 + i, "fdia_fio", ["100%", "100%"])} for i in range(6)
                            ]}},
                            {"linhas": {"type": "stack_panel", "orientation": "vertical", "size": ["100%", "100%"], "layer": 3, "controls": [
                                {f"l{i}": {"type": "panel", "size": ["100%", "14.28%"], "controls": [{"b": fixo(6 + i, f"fdia_casa{i}", ["100%", "100% - 3px"])}]}} for i in range(7)
                            ]}},
                        ]}},
                        {"v": vao(4, "h")},
                        {"direita": {**imagem("dia_pagina", ["50% - 4px", "100%"], layer=1), "controls": [{"coluna": coluna([
                            {"arte": {"type": "panel", "size": ["100%", "28%"], "controls": [
                                {"noite": imagem("dia_noite", ["100%", "100%"], layer=1)}, {"figura": figura("fdia:", ["100%", "100% - 6px"])},
                            ]}},
                            {"v0": vao(4)}, {"nome": titulo}, {"v1": vao(3)}, {"traco": imagem("dlg_traco", ["100%", 1], layer=2, keep_ratio=False)}, {"v2": vao(4)},
                            *([{"rola": rolagem("fdia_lista")}, {"v3": vao(3)},
                               {"pagina": {"type": "panel", "size": ["100%", 18], "controls": [{"b": fixo(15, "fdia_pagina", ["100%", "100%"])}]}}, {"v4": vao(3)}] if PAGINAS else
                              [{"texto": {"type": "panel", "size": ["100%", "fill"], "controls": [
                                  {"caixa": fixo(15, "fdia_caixa", ["100%", "100%"], layer=1)}, {"rola": {**rolagem("fdia_lista"), "size": ["100%", "100%"], "layer": 4}},
                              ]}}, {"v3": vao(5)}]),
                            {"botoes": {"type": "stack_panel", "orientation": "horizontal", "size": ["100%", 19], "controls": [
                                {"acao": fixo(13, "fdia_acao", ["62%", "100%"])}, {"v": vao(4, "h")}, {"fecha": fixo(14, "fesc_volta", ["38% - 4px", "100%"])},
                            ]}},
                        ], (16, 12))}]}},
                    ]}},
                ])},
            ]}},
        ]},
    }
