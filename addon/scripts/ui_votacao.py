"""Tela de votação do grupo (concept docs/privado/ui/votacao_1). Usado por gen_ui.py; regras em src/quests/votacao.ts.

Título: fvot:nada<pergunta>. Botões: 0-2 cartas (com duas opções, a do meio é "-") | 3 confirmar | 4 fechar | 5-7 pontos do placar
"""
from PIL import Image, ImageDraw


def texturas(tex, moldura):
    moldura("vot_carta", (17, 23, 43, 255), (150, 118, 62, 255), (92, 72, 40, 255))
    # pálpebra de estrelas ao fundo, bem fraca
    import random
    r = random.Random(12)
    im = Image.new("RGBA", (320, 180), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for _ in range(80):
        im.putpixel((r.randrange(320), r.randrange(180)), (170, 174, 196, r.randrange(30, 120)))
    P = [(42, 70), (78, 38), (124, 22), (160, 19), (204, 27), (246, 51), (272, 68), (242, 84), (212, 88), (182, 76)]
    Q = [(42, 70), (62, 74), (72, 81), (98, 86), (116, 82), (130, 74)]
    for L in (P, Q):
        for a, b in zip(L, L[1:]):
            d.line((*a, *b), fill=(120, 130, 165, 46))
        for x, y in L:
            for k in (-1, 0, 1):
                im.putpixel((x + k, y), (190, 205, 240, 150 if k else 230))
                im.putpixel((x, y + k), (190, 205, 240, 150 if k else 230))
    im.save(tex / "vot_ceu.png")


def telas(h):
    fixo, dupla, nome, rotulo, icone, imagem, canto, vao, painel, coluna, corpo, titulo, ve, col = (h[k] for k in (
        "fixo", "dupla", "nome", "rotulo", "icone", "imagem", "canto", "vao", "painel", "coluna", "corpo", "titulo", "ve", "col"))
    some = [{**col, "binding_name": "#form_button_text"}, ve("(not (#form_button_text = '-'))", "#visible")]

    def so_se(modelo):
        return {"type": "panel", "size": ["100%", "100%"], "bindings": some, "controls": [{f"b@server_form.{modelo}": {}}]}

    def linha(prefixo, base, modelo, tam):
        return {"type": "stack_panel", "orientation": "horizontal", "size": tam, "controls": [
            {f"{prefixo}{i}": {"type": "panel", "size": ["33.3%", "100%"], "controls": [{"b": fixo(base + i, modelo, ["84%", "100%"])}]}} for i in range(3)]}

    fundo = painel(["96%", "94%"], [{"coluna": coluna([
        {"v0": vao(4)},
        {"nome": {**titulo, "text_alignment": "center"}},
        {"v1": vao(4)}, {"traco": imagem("dlg_traco", ["100%", 1], layer=2, keep_ratio=False)}, {"v2": vao(5)},
        {"texto": {"type": "panel", "size": ["100%", "fill"], "controls": [{"t": {**corpo, "size": ["88%", "default"], "text_alignment": "center", **canto("top_middle")}}]}},
        {"cartas": linha("c", 0, "fvot_carta", ["100%", "44%"])},
        {"v3": vao(3)},
        {"pontos": linha("p", 5, "fvot_pontos", ["100%", 11])},
        {"v4": vao(3)},
        {"botoes": {"type": "stack_panel", "orientation": "horizontal", "size": ["100%", 19], "controls": [
            {"e": vao("20%", "h")}, {"sim": fixo(3, "fvot_sim", ["34%", "100%"])}, {"m": vao("2%", "h")}, {"nao": fixo(4, "fesc_volta", ["24%", "100%"])}]}},
    ], (20, 14))}], "")
    fundo["max_size"] = [560, 320]
    next(c for c in fundo["controls"] if "ceu" in c)["ceu"]["texture"] = imagem("vot_ceu", [1, 1])["texture"]
    return {
        "fvot_carta_b": dupla(lambda sel: [
            {"icone": icone(["100% - 14px", "66%"], offset=[0, 5], **canto("top_middle"))},
            {"nome": {"type": "panel", "size": ["100% - 6px", "30%"], **canto("bottom_middle"), "controls": [{"t": nome(sel, size=["100%", "default"], text_alignment="center")}]}},
        ], base="vot_carta"),
        "fvot_carta": so_se("fvot_carta_b"),
        "fvot_ponto_t": {"type": "panel", "size": ["100%", "100%"], "controls": [{"t": rotulo(text_alignment="center", color=[.95, .77, .38])}]},
        "fvot_pontos": so_se("fvot_ponto_t"),
        "fvot_sim": so_se("fdia_botao"),
        "fvot_conteudo": {"type": "panel", "size": ["100%", "100%"], "controls": [
            {"sombra": {"type": "image", "texture": "textures/ui/Black", "size": ["100%", "100%"], "alpha": .6, "layer": 0}},
            {"fundo": fundo},
        ]},
    }
