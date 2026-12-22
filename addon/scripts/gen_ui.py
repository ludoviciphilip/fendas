#!/usr/bin/python3
"""Tela de diálogo do Fendas (concept A): texturas + RP/ui/server_form.json.

A tela só aparece quando o título do ActionForm começa com a marca `fdlg:` (ver src/ui/dialogo.ts):
    fdlg:<retrato, 4 letras><nome>       ex.: fdlg:r2p3Zora, mascate
Qualquer outro formulário continua usando o long_form original do jogo, sem mudança.
Textos de binding só em ASCII e nada de chave de topo que não seja objeto: o cliente descarta o arquivo inteiro em silêncio.
"""
import json, os, random
from pathlib import Path
from PIL import Image, ImageDraw

ADDON = Path(os.environ.get("FENDAS_ADDON_ROOT", Path(__file__).resolve().parents[1]))
RP = ADDON / "RP"
TEX = RP / "textures/ui/fendas"
T = "textures/ui/fendas/"

MARCA = "fdlg:"
N = len(MARCA) + 4  # marca + chave do retrato
ALTURA_MIN = 118    # px virtuais; em telas grandes o painel ocupa 32% da altura, como no concept

FUNDO = (6, 10, 24, 238)
OURO = (156, 124, 66, 255)
OURO_ESC = (92, 72, 40, 255)
OURO_LUZ = (255, 214, 110, 255)


def nove(nome: str, im: Image.Image, corte: int):
    im.save(TEX / f"{nome}.png", optimize=True)
    (TEX / f"{nome}.json").write_text(json.dumps({"nineslice_size": corte, "base_size": list(im.size)}) + "\n")


def moldura(nome, fundo, linha, sombra, brilho=False):
    """linha de 1 px com cantos chanfrados e um cravo em cada canto"""
    L = 24
    im = Image.new("RGBA", (L, L), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((1, 1, L - 2, L - 2), fill=fundo)
    if brilho:
        d.rectangle((2, 2, L - 3, L - 3), outline=linha[:3] + (110,))
        d.rectangle((3, 3, L - 4, L - 4), outline=linha[:3] + (40,))
    d.rectangle((0, 0, L - 1, L - 1), outline=linha)
    for x, y, sx, sy in ((0, 0, 1, 1), (L - 1, 0, -1, 1), (0, L - 1, 1, -1), (L - 1, L - 1, -1, -1)):
        im.putpixel((x, y), (0, 0, 0, 0))
        im.putpixel((x + sx, y + sy), linha)
        im.putpixel((x + 2 * sx, y + 2 * sy), sombra)
    nove(nome, im, 5)


def rachadura(d, r, x, y, dx, dy, n, cor):
    """linha quebrada de ouro que perde força no caminho"""
    for i in range(n):
        a = int(255 * (1 - i / n) ** 0.7)
        c = OURO_LUZ if i < n * 0.25 else cor
        d.point((x, y), fill=c[:3] + (a,))
        if r.random() < 0.62:
            x += dx
        if r.random() < 0.62:
            y += dy
        if i > 4 and r.random() < 0.09:
            rachadura(d, r, x, y, -dx if r.random() < 0.5 else dx, dy, n // 3, cor)


def texturas():
    TEX.mkdir(parents=True, exist_ok=True)
    moldura("dlg_painel", FUNDO, OURO, OURO_ESC)
    moldura("dlg_retrato", (10, 16, 34, 255), OURO, OURO_ESC)
    moldura("dlg_botao", (8, 12, 28, 225), OURO_ESC, (60, 48, 30, 255))
    moldura("dlg_botao_foco", (20, 28, 60, 245), OURO_LUZ, OURO, brilho=True)
    moldura("dlg_botao_aperta", (44, 40, 52, 250), OURO_LUZ, OURO_LUZ, brilho=True)
    r = random.Random(11)
    for nome, lado in (("dlg_racha_e", 1), ("dlg_racha_d", -1)):
        W, H = 56, 40
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        x0 = 0 if lado > 0 else W - 1
        rachadura(d, r, x0, 14 if lado > 0 else 10, lado, 1 if lado < 0 else -1, 26, OURO)
        rachadura(d, r, x0 + lado * 18, 0, lado, 1, 34 if lado < 0 else 20, OURO)
        im.save(TEX / f"{nome}.png", optimize=True)
    # céu: constelações quase apagadas e a linha fechada entre as estrelas
    im = Image.new("RGBA", (260, 100), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for _ in range(46):
        d.point((r.randrange(260), r.randrange(100)), fill=(170, 184, 220, r.randrange(40, 120)))
    for pts in ([(96, 34), (112, 8), (150, 32), (138, 10), (172, 6)], [(196, 14), (228, 18), (246, 9)], [(196, 84), (240, 78), (252, 42), (196, 84)], [(108, 92), (128, 68), (140, 64)]):
        d.line(pts, fill=(120, 134, 176, 46))
        for x, y in pts:
            d.point((x, y), fill=(214, 222, 246, 170))
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                d.point((x + a, y + b), fill=(170, 184, 220, 60))
    d.arc((60, 6, 82, 18), 10, 170, fill=(140, 154, 196, 90))
    im.save(TEX / "dlg_ceu.png", optimize=True)
    # traço sob o nome, some para a direita
    im = Image.new("RGBA", (128, 1))
    for x in range(128):
        im.putpixel((x, 0), OURO[:3] + (int(255 * (1 - x / 128)),))
    im.save(TEX / "dlg_traco.png")
    # estrela da resposta selecionada
    im = Image.new("RGBA", (9, 9), (0, 0, 0, 0))
    for y, l in enumerate(["....#....", "....#....", "...###...", "#########", ".#######.", "..#####..", "..#####..", ".##...##.", ".#.....#."]):
        for x, c in enumerate(l):
            if c == "#":
                im.putpixel((x, y), OURO_LUZ if y < 5 else (222, 170, 74, 255))
    im.save(TEX / "dlg_estrela.png")
    # narração sem ninguém falando: estrela dentro de dois arcos partidos
    im = Image.new("RGBA", (40, 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.arc((3, 3, 36, 36), 20, 160, fill=OURO)
    d.arc((3, 3, 36, 36), 200, 340, fill=OURO)
    d.arc((9, 9, 30, 30), 110, 250, fill=OURO_ESC)
    d.arc((9, 9, 30, 30), 290, 70, fill=OURO_ESC)
    est = Image.open(TEX / "dlg_estrela.png")
    im.paste(est, (15, 15), est)
    im.resize((160, 160), Image.NEAREST).save(TEX / "ret_nada.png", optimize=True)


TITULO = {"binding_name": "#title_text"}
CABECA = f"('%.{N}s' * #title_text)"


def ve(expr, alvo):
    return {"binding_type": "view", "source_property_name": expr, "target_property_name": alvo}


def imagem(tex, tam, **k):
    return {"type": "image", "texture": T + tex, "size": tam, **k}


def canto(a, **k):
    return {"anchor_from": a, "anchor_to": a, **k}


def estado(tex, estrela=False):
    c = imagem(tex, ["100%", "100%"], layer=1)
    if estrela:
        c["controls"] = [{"estrela": imagem("dlg_estrela", [9, 9], layer=3, offset=[7, 0], **canto("left_middle"))}]
    return c


def tela():
    marcado = f"(not ((#title_text - '{MARCA}') = #title_text))"
    return {
        "namespace": "server_form",
        # troca só quem o jogo chama para o ActionForm; o long_form original vai dentro, intacto
        "main_screen_content": {
            "size": ["100%", "100%"],
            "controls": [{"server_form_factory": {
                "type": "factory",
                "size": ["100%", "100%"],
                "control_ids": {"long_form": "@server_form.fendas_long_form", "custom_form": "@server_form.custom_form"},
            }}],
        },
        "fendas_long_form": {
            "type": "panel", "size": ["100%", "100%"], "layer": 2,
            "controls": [
                {"original": {
                    "type": "panel", "size": ["100%", "100%"],
                    "bindings": [TITULO, ve(f"((#title_text - '{MARCA}') = #title_text)", "#visible")],
                    "controls": [{"form@server_form.long_form": {}}],
                }},
                {"dialogo": {
                    "type": "panel", "size": ["100%", "100%"],
                    "bindings": [TITULO, ve(marcado, "#visible")],
                    "controls": [{"conteudo@server_form.fdlg_conteudo": {}}],
                }},
            ],
        },
        # de baixo para cima: painel da fala e, sobre ele, as respostas alinhadas à direita
        "fdlg_conteudo": {
            "type": "stack_panel", "orientation": "vertical", "size": ["96%", "100%"], "offset": [0, -8], **canto("bottom_middle"),
            "controls": [
                {"alto": {"type": "panel", "size": ["100%", "fill"]}},
                # a pilha ignora a âncora horizontal dos filhos: o painel é que encosta as respostas à direita
                {"lado": {"type": "panel", "size": ["100%", "100%c"], "controls": [{"respostas@server_form.fdlg_respostas": {}}]}},
                {"vao": {"type": "panel", "size": ["100%", 5]}},
                {"moldura": {
                    "type": "panel", "size": ["100%", "32%"], "min_size": ["100%", ALTURA_MIN],
                    "controls": [{"painel@server_form.fdlg_painel": {}}],
                }},
            ],
        },
        "fdlg_painel": {
            **imagem("dlg_painel", ["100%", "100%"], layer=1),
            "controls": [
                {"ceu": imagem("dlg_ceu", [260, 100], layer=2, offset=[-14, 0], **canto("right_middle"))},
                {"racha_e": imagem("dlg_racha_e", [56, 40], layer=3, offset=[1, 1], **canto("top_left"))},
                {"racha_d": imagem("dlg_racha_d", [56, 40], layer=3, offset=[-1, 1], **canto("top_right"))},
                {"linha": {
                    "type": "stack_panel", "orientation": "horizontal", "size": ["100% - 24px", "100% - 24px"], "layer": 4,
                    "controls": [
                        {"retrato@server_form.fdlg_retrato": {}},
                        {"vao": {"type": "panel", "size": [14, "100%"]}},
                        {"fala@server_form.fdlg_fala": {}},
                    ],
                }},
            ],
        },
        "fdlg_retrato": {
            **imagem("dlg_retrato", ["100%y", "100%"], layer=1),
            "controls": [{"rosto": {
                "type": "image", "texture": "#texture", "size": ["100% - 4px", "100% - 4px"], "layer": 2,
                "bindings": [TITULO, ve(f"('{T}ret_' + ({CABECA} - '{MARCA}'))", "#texture")],
            }}],
        },
        "fdlg_fala": {
            "type": "stack_panel", "orientation": "vertical", "size": ["fill", "100%"],
            "controls": [
                {"nome": {
                    "type": "label", "text": "#nome", "size": ["100%", 12], "color": [0.86, 0.69, 0.36], "shadow": True, "layer": 2,
                    "font_scale_factor": 1.1, "text_alignment": "left",
                    "bindings": [TITULO, ve(f"(#title_text - {CABECA})", "#nome")],
                }},
                {"traco": imagem("dlg_traco", [128, 1], layer=2, **canto("top_left"))},
                {"vao": {"type": "panel", "size": ["100%", 6]}},
                {"texto": {
                    "type": "label", "text": "#form_text", "size": ["100%", "default"], "color": [0.91, 0.88, 0.8], "layer": 2,
                    "line_padding": 1, "text_alignment": "left",
                }},
            ],
        },
        "fdlg_respostas": {
            "type": "stack_panel", "orientation": "vertical", "size": [240, "100%c"],
            **canto("top_right"),
            "factory": {"name": "buttons", "control_ids": {
                "button": "server_form.fdlg_resposta",
                "label": "@server_form.dynamic_label",
                "header": "@server_form.dynamic_header",
                "divider": "@settings_common.option_group_section_divider",
            }},
            "collection_name": "form_buttons",
            "bindings": [{"binding_name": "#form_button_contents", "binding_name_override": "#collection_length"}],
        },
        "fdlg_resposta": {
            "type": "panel", "size": ["100%", 25],
            "controls": [{"botao@common.button": {
                "$pressed_button_name": "button.form_button_click",
                "size": ["100%", 22],
                "bindings": [{"binding_type": "collection_details", "binding_collection_name": "form_buttons"}],
                "controls": [
                    {"default": estado("dlg_botao")},
                    {"hover": estado("dlg_botao_foco", True)},
                    {"pressed": estado("dlg_botao_aperta", True)},
                    {"texto": {
                        "type": "label", "text": "#form_button_text", "size": ["100% - 28px", "default"], "offset": [21, 0], "layer": 4,
                        "color": [0.91, 0.88, 0.8], "shadow": True, "text_alignment": "left", **canto("left_middle"),
                        "bindings": [{"binding_name": "#form_button_text", "binding_type": "collection", "binding_collection_name": "form_buttons"}],
                    }},
                ],
            }}],
        },
    }


if __name__ == "__main__":
    texturas()
    s = json.dumps(tela(), indent=2, ensure_ascii=True)
    (RP / "ui").mkdir(exist_ok=True)
    (RP / "ui/server_form.json").write_text(s + "\n")
    # confere referências de textura
    import re
    for t in set(re.findall(rf'"({T}[a-z_]+)"', s)):
        assert (RP / f"{t}.png").exists(), t
    faltam = [f"ret_r{i}p{p}" for i in range(6) for p in range(6) if not (TEX / f"ret_r{i}p{p}.png").exists()]
    assert not faltam, f"rode gen_retratos.py: {faltam}"
    print("tela de diálogo ok")
