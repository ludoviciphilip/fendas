#!/usr/bin/python3
"""Tela de diálogo (concept A) e janela central (concept B) do Fendas: texturas + RP/ui/server_form.json.

A tela só aparece quando o título do ActionForm começa com a marca `fdlg:` (ver src/ui/dialogo.ts):
    fdlg:<retrato, 4 letras><nome>       ex.: fdlg:r2p3Zora, mascate
Qualquer outro formulário continua usando o long_form original do jogo, sem mudança.
Textos de binding só em ASCII e nada de chave de topo que não seja objeto: o cliente descarta o arquivo inteiro em silêncio.
"""
import json, os, random, re, sys
from pathlib import Path
from PIL import Image, ImageDraw
import ui_diario
import ui_votacao
import ui_escolha

ADDON = Path(os.environ.get("FENDAS_ADDON_ROOT", Path(__file__).resolve().parents[1]))
RP = ADDON / "RP"
TEX = RP / "textures/ui/fendas"
T = "textures/ui/fendas/"

MARCA = "fdlg:"
MARCA_C = "fcmp:"  # a mesma janela com linhas baixas
MARCA_J = "fjan:"  # janela central (src/ui/janela.ts); mesmo tamanho de marca
MARCA_L = "fcri:"  # a de linhas baixas encostada à direita: criador de personagem, que aparece ao lado
N = len(MARCA) + 4  # marca + chave do retrato
ALTURA_MIN = 118    # px virtuais; em telas grandes o painel ocupa 32% da altura, como no concept

FUNDO = (6, 10, 24, 251)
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
    moldura("esc_marcado", (17, 23, 48, 240), (214, 172, 88, 255), OURO, brilho=True)
    im = Image.new("RGBA", (96, 12), (0, 0, 0, 0))
    for x in range(96):
        for y in range(12):
            d2 = ((x - 47.5) / 48) ** 2 + ((y - 5.5) / 6) ** 2
            if d2 < 1:
                im.putpixel((x, y), (156, 124, 66, int(90 * (1 - d2))))
    im.save(TEX / "esc_chao.png")
    Image.new("RGBA", (4, 4), (0, 0, 0, 0)).save(TEX / "esc_vazio.png")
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
    # janela central: céu em pé, arcos partidos no alto, rachaduras de baixo e barra de rolagem
    im = Image.new("RGBA", (270, 300), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for _ in range(70):
        d.point((r.randrange(270), r.randrange(300)), fill=(170, 184, 220, r.randrange(30, 95)))
    for pts in ([(18, 96), (44, 62), (92, 78), (74, 108)], [(182, 74), (214, 54), (240, 66), (244, 96), (256, 118), (236, 132)], [(30, 236), (62, 214), (84, 246), (120, 238)], [(196, 262), (222, 220), (250, 232)]):
        d.line(pts, fill=(120, 134, 176, 34))
        for x, y in pts:
            d.point((x, y), fill=(214, 222, 246, 130))
    d.arc((206, 78, 226, 88), 10, 170, fill=(140, 154, 196, 70))
    im.save(TEX / "jan_ceu.png", optimize=True)
    im = Image.new("RGBA", (96, 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for cx, a0, a1 in ((36, 200, 350), (60, 190, 340)):
        d.arc((cx - 26, 3, cx + 26, 55), a0, a1, fill=OURO, width=2)
        d.arc((cx - 21, 8, cx + 21, 50), a0 + 14, a1 - 20, fill=OURO_ESC)
    d.arc((22, -40, 74, 12), 20, 160, fill=OURO, width=2)
    im.putpixel((48, 9), OURO_LUZ)
    im.save(TEX / "jan_arcos.png", optimize=True)
    for lado in "ed":
        Image.open(TEX / f"dlg_racha_{lado}.png").transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(TEX / f"jan_racha_{lado}.png", optimize=True)
    Image.new("RGBA", (4, 4), (40, 46, 70, 150)).save(TEX / "jan_trilho.png")
    Image.new("RGBA", (4, 4), OURO).save(TEX / "jan_alca.png")
    im = Image.new("RGBA", (9, 9), (0, 0, 0, 0))
    ImageDraw.Draw(im).line((1, 1, 7, 7), fill=OURO_LUZ)
    ImageDraw.Draw(im).line((7, 1, 1, 7), fill=OURO_LUZ)
    im.save(TEX / "jan_fecha.png")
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


FOCO = "~f~"  # src/ui/janela.ts: botão que abre selecionado, para o controle não voltar ao primeiro


def botao(foco):
    col = {"binding_type": "collection", "binding_collection_name": "form_buttons"}
    marcado = f"(not ((#form_button_text - '{FOCO}') = #form_button_text))"
    return {
        "type": "panel", "size": ["100%", "100%"],
        "controls": [{"botao@common.button": {
                "$pressed_button_name": "button.form_button_click",
                "size": ["100%", 33],
                "$button_focus_precedence": 10 if foco else 0,
                "bindings": [
                    {"binding_type": "collection_details", "binding_collection_name": "form_buttons"},
                    {**col, "binding_name": "#form_button_text"},
                    ve(marcado if foco else f"(not {marcado})", "#visible"),
                ],
                "controls": [
                    {"default": estado("dlg_botao")},
                    {"hover": estado("dlg_botao_foco")},
                    {"pressed": estado("dlg_botao_aperta")},
                    {"linha": {
                        "type": "stack_panel", "orientation": "horizontal", "size": ["100% - 14px", "100%"], "layer": 4,
                        "controls": [
                            {"lugar": {
                                "type": "panel", "size": [27, "100%"],
                                "bindings": [{"binding_type": "view", "source_control_name": "icone", "resolve_sibling_scope": True, "source_property_name": "(not (#texture = ''))", "target_property_name": "#visible"}],
                                "controls": [{"icone": {
                                    "type": "image", "size": [20, 20], "layer": 2, **canto("left_middle"),
                                    "bindings": [
                                        {**col, "binding_name": "#form_button_texture", "binding_name_override": "#texture"},
                                        {**col, "binding_name": "#form_button_texture_file_system", "binding_name_override": "#texture_file_system"},
                                        ve("(not ((#texture = '') or (#texture = 'loading')))", "#visible"),
                                    ],
                                }}],
                            }},
                            {"escrito": {
                                "type": "panel", "size": ["fill", "100%"],
                                "controls": [{"texto": {
                                    "type": "label", "text": "#texto" if foco else "#form_button_text", "size": ["100%", "default"], "layer": 2,
                                    "color": [0.91, 0.88, 0.8], "shadow": True, "text_alignment": "left", **canto("left_middle"),
                                    "bindings": [{**col, "binding_name": "#form_button_text"}] + ([ve(f"(#form_button_text - '{FOCO}')", "#texto")] if foco else []),
                                }}],
                            }},
                        ],
                    }},
                ],
            }}],
    }


def compacta(j):
    """mesma janela com linhas baixas e sem texto (Atributos, Opções)"""
    c = json.loads(json.dumps(j).replace("fjan_", "fcmp_").replace(MARCA_J, MARCA_C))
    c["fcmp_botao"]["size"][1] = 20  # oito atributos sem rolar na menor tela
    for n in ("fcmp_clique", "fcmp_clique_foco"):
        c[n]["controls"][0]["botao@common.button"]["size"][1] = 18
    some = {"bindings": [{"binding_name": "#form_text"}, ve("(not (#form_text = ''))", "#visible")]}
    for item in c["fcmp_lista"]["controls"][:2]:
        next(iter(item.values())).update(some)
    return c


def janela():
    sem_rosto = f"(({CABECA} - '{MARCA_J}') = 'nada')"
    return {
        "fjan_conteudo": {
            "type": "panel", "size": ["100%", "100%"],
            "controls": [
                {"sombra": {"type": "image", "texture": "textures/ui/Black", "size": ["100%", "100%"], "alpha": 0.45, "layer": 0}},
                {"janela": {
                    **imagem("dlg_painel", [290, "94%"], layer=1), "max_size": [290, 400],
                    "controls": [
                        {"ceu": imagem("jan_ceu", ["100% - 8px", "100% - 8px"], layer=2, keep_ratio=False)},
                        {"racha_1": imagem("dlg_racha_e", [56, 40], layer=3, offset=[1, 1], **canto("top_left"))},
                        {"racha_2": imagem("dlg_racha_d", [56, 40], layer=3, offset=[-1, 1], **canto("top_right"))},
                        {"racha_3": imagem("jan_racha_e", [56, 40], layer=3, offset=[1, -1], **canto("bottom_left"))},
                        {"racha_4": imagem("jan_racha_d", [56, 40], layer=3, offset=[-1, -1], **canto("bottom_right"))},
                        {"arcos": imagem("jan_arcos", [96, 30], layer=3, offset=[0, 1], **canto("top_middle"))},
                        {"fecha@common.button": {
                            "$pressed_button_name": "button.menu_exit", "$focus_enabled": False,
                            "size": [17, 17], "offset": [-4, 4], "layer": 12, **canto("top_right"),
                            "controls": [
                                {"default": imagem("jan_fecha", [9, 9], alpha=0.6)},
                                {"hover": imagem("jan_fecha", [9, 9])},
                                {"pressed": imagem("jan_fecha", [9, 9], offset=[0, 1])},
                            ],
                        }},
                        {"coluna": {
                            "type": "stack_panel", "orientation": "vertical", "size": ["100% - 22px", "100% - 18px"], "layer": 5,
                            "controls": [
                                {"alto": {"type": "panel", "size": ["100%", 18]}},
                                {"quadro": {
                                    "type": "panel", "size": ["100%", "27%"],
                                    "bindings": [TITULO, ve(f"(not {sem_rosto})", "#visible")],
                                    "controls": [{"moldura": {
                                        **imagem("dlg_retrato", ["100%", "100%"], layer=1),
                                        "controls": [{"rosto": {
                                            "type": "image", "texture": "#texture", "size": ["100%y", "100% - 3px"], "layer": 2, "offset": [0, -1], **canto("bottom_middle"),
                                            "bindings": [TITULO, ve(f"('{T}ret_' + ({CABECA} - '{MARCA_J}'))", "#texture")],
                                        }}],
                                    }}],
                                }},
                                {"vao1": {"type": "panel", "size": ["100%", 4]}},
                                {"placa": {
                                    **imagem("dlg_botao", ["100%", 19], layer=1),
                                    "controls": [{"nome": {
                                        "type": "label", "text": "#nome", "size": ["default", "default"], "color": [0.86, 0.69, 0.36], "shadow": True, "layer": 2,
                                        "bindings": [TITULO, ve(f"(#title_text - {CABECA})", "#nome")],
                                    }}],
                                }},
                                {"vao2": {"type": "panel", "size": ["100%", 5]}},
                                {"rolagem": {
                                    "type": "panel", "size": ["100%", "fill"],
                                    "controls": [{"painel@common.scrolling_panel": {
                                        **canto("top_left"), "$show_background": False, "size": ["100%", "100%"],
                                        "$scrolling_content": "server_form.fjan_lista",
                                        "$scroll_size": [3, "100%"], "$scrolling_pane_size": ["100%", "100%"], "$scroll_bar_right_padding_size": [0, 0],
                                        "$scroll_track_image_control": "server_form.fjan_trilho", "$scroll_box_mouse_image_control": "server_form.fjan_alca",
                                    }}],
                                }},
                            ],
                        }},
                    ],
                }},
            ],
        },
        "fjan_trilho": imagem("jan_trilho", [3, "100%"], layer=3, keep_ratio=False),
        "fjan_alca": imagem("jan_alca", [3, "100%"], layer=4, keep_ratio=False),
        "fjan_lista": {
            "type": "stack_panel", "orientation": "vertical", "size": ["100% - 4px", "100%c"], **canto("top_left"),
            "controls": [
                {"texto": {
                    "type": "panel", "size": ["100%", "100%c"],
                    "controls": [{"corpo": {
                        "type": "label", "text": "#form_text", "size": ["100% - 6px", "default"], "offset": [3, 0], "color": [0.91, 0.88, 0.8], "layer": 2,
                        "line_padding": 1, "text_alignment": "left", **canto("top_left"),
                    }}],
                }},
                {"vao": {"type": "panel", "size": ["100%", 7]}},
                {"botoes": {
                    "type": "stack_panel", "orientation": "vertical", "size": ["100%", "100%c"],
                    "factory": {"name": "buttons", "control_ids": {
                        "button": "server_form.fjan_botao",
                        "label": "@server_form.dynamic_label",
                        "header": "@server_form.dynamic_header",
                        "divider": "@settings_common.option_group_section_divider",
                    }},
                    "collection_name": "form_buttons",
                    "bindings": [{"binding_name": "#form_button_contents", "binding_name_override": "#collection_length"}],
                }},
            ],
        },
        "fjan_botao": {
            "type": "panel", "size": ["100%", 36],
            "controls": [{"comum@server_form.fjan_clique": {}}, {"focado@server_form.fjan_clique_foco": {}}],
        },
        "fjan_clique": botao(False),
        "fjan_clique_foco": botao(True),
    }


def lateral(j):
    """a janela de linhas baixas, estreita, à direita e sem escurecer a tela"""
    c = json.loads(json.dumps(j).replace("fcmp_", "fcri_").replace(MARCA_C, MARCA_L))
    sombra, painel = c["fcri_conteudo"]["controls"]
    sombra["sombra"]["alpha"] = 0
    painel["janela"].update(size=[200, "96%"], max_size=[200, 400], offset=[-6, 0], **canto("right_middle"))
    # o criador mantém as linhas de sempre
    c["fcri_botao"]["size"][1] = 22
    for n in ("fcri_clique", "fcri_clique_foco"):
        c[n]["controls"][0]["botao@common.button"]["size"][1] = 20
    return c


def so_sem(marcas):
    """a janela padrão do jogo, só quando o título não tem nenhuma das marcas. Uma condição por painel e sempre nesta forma:
    com "and" ou com dupla negação o cliente ignorou a regra e abriu as duas janelas (0.11.37 e 0.12.7)"""
    dentro = {"form@server_form.long_form": {}}
    for m in reversed(marcas):
        dentro = {"sem_" + m[:-1]: {"type": "panel", "size": ["100%", "100%"],
                                    "bindings": [TITULO, ve(f"((#title_text - '{m}') = #title_text)", "#visible")], "controls": [dentro]}}
    return next(iter(dentro.values()))


def tela():
    marcado = f"(not ((#title_text - '{MARCA}') = #title_text))"
    marcado_c = f"(not ((#title_text - '{MARCA_C}') = #title_text))"
    marcado_j = f"(not ((#title_text - '{MARCA_J}') = #title_text))"
    marcado_l = f"(not ((#title_text - '{MARCA_L}') = #title_text))"
    return {
        "namespace": "server_form",
        **janela(),
        **compacta(janela()),
        **lateral(compacta(janela())),
        **ui_escolha.telas(sys.modules[__name__]),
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
                {"original": so_sem([MARCA, MARCA_J, MARCA_C, MARCA_L, "frac:", "forg:", "fdia:", "fvot:"])},
                {"dialogo": {
                    "type": "panel", "size": ["100%", "100%"],
                    "bindings": [TITULO, ve(marcado, "#visible")],
                    "controls": [{"conteudo@server_form.fdlg_conteudo": {}}],
                }},
                {"central": {
                    "type": "panel", "size": ["100%", "100%"],
                    "bindings": [TITULO, ve(marcado_j, "#visible")],
                    "controls": [{"conteudo@server_form.fjan_conteudo": {}}],
                }},
                {"compacta": {
                    "type": "panel", "size": ["100%", "100%"],
                    "bindings": [TITULO, ve(marcado_c, "#visible")],
                    "controls": [{"conteudo@server_form.fcmp_conteudo": {}}],
                }},
                {"lateral": {
                    "type": "panel", "size": ["100%", "100%"],
                    "bindings": [TITULO, ve(marcado_l, "#visible")],
                    "controls": [{"conteudo@server_form.fcri_conteudo": {}}],
                }},
                *({f"escolha_{m}": {
                    "type": "panel", "size": ["100%", "100%"],
                    "bindings": [TITULO, ve(f"(not ((#title_text - '{m}:') = #title_text))", "#visible")],
                    "controls": [{f"conteudo@server_form.{m}_conteudo": {}}],
                }} for m in ("frac", "forg", "fdia", "fvot")),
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


def sem_traducao(o):
    """o cliente trata "%" como começo de código de tradução e some com ele"""
    if isinstance(o, dict):
        if o.get("type") == "label":
            o["localize"] = False
        for v in o.values():
            sem_traducao(v)
    elif isinstance(o, list):
        for v in o:
            sem_traducao(v)
    return o


def confere_regras(o):
    """no máximo um and/or por par de parênteses: o cliente descarta o resto sem avisar"""
    if isinstance(o, dict):
        e = o.get("source_property_name")
        if isinstance(e, str):
            conta = [0]
            for t in re.findall(r"\(|\)|\band\b|\bor\b", re.sub(r"'[^']*'", "''", e)):
                if t == "(":
                    conta.append(0)
                elif t == ")":
                    conta.pop()
                else:
                    conta[-1] += 1
                    assert conta[-1] < 2, f"agrupe em pares: {e}"
        for v in o.values():
            confere_regras(v)
    elif isinstance(o, list):
        for v in o:
            confere_regras(v)


if __name__ == "__main__":
    texturas()
    ui_diario.texturas(TEX, moldura)
    ui_votacao.texturas(TEX, moldura)
    confere_regras(tela())
    regras = re.findall(r'"source_property_name": "([^"]*)"', json.dumps(tela()["fendas_long_form"]["controls"][0]))
    assert len(regras) == 8 and not any(" and " in q or "not" in q for q in regras), regras
    s = json.dumps(sem_traducao(tela()), indent=2, ensure_ascii=True)
    (RP / "ui").mkdir(exist_ok=True)
    (RP / "ui/server_form.json").write_text(s + "\n")
    # confere referências de textura
    for t in set(re.findall(rf'"({T}[a-z_]+)"', s)):
        assert (RP / f"{t}.png").exists(), t
    faltam = [f"ret_r{i}p{p}" for i in range(6) for p in range(6) if not (TEX / f"ret_r{i}p{p}.png").exists()]
    faltam += [f"ret_{k}" for k in ("bzul", "bcan", "btab", "alqu", "drui", "trin") if not (TEX / f"ret_{k}.png").exists()]
    assert not faltam, f"rode gen_retratos.py: {faltam}"
    faltam = [f for f in [*(f"fig_org{n}" for n in range(10)), *(f"fig_{k}" for k in re.findall(r'"(r\dp\d)"', (ADDON / "src/ui/menu.ts").read_text().split("FIGURA_POVO")[1].split(";")[0]))] if not (TEX / f"{f}.png").exists()]
    assert not faltam, f"rode gen_figuras.py: {faltam}"
    faltam = [f for f in sorted(set(re.findall(r'"(d[col][abc]\d)"', (ADDON / "src/ui/diario.ts").read_text() + (ADDON / "src/ui/menu.ts").read_text()))) if not (TEX / f"fig_{f}.png").exists()]
    assert not faltam, f"ilustrações do Diário ausentes: {faltam}"
    print("tela de diálogo ok")
