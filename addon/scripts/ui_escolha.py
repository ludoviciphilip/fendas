"""Telas de escolha: povo (concept A2) e origem (concept Origem 1). Usado por gen_ui.py.

Os botões do formulário têm lugar fixo pelo índice, e alguns "botões" só carregam texto ou ícone (nunca viram botão na tela).
Índices iguais aos de src/ui/escolha.ts:
  povo   frac:  0-5 linhas | 6 confirmar | 7 voltar | 8 troca de página | 9 caixa
  origem forg:  0-9 grade  | 10 confirmar | 11 voltar | 12 habilidade | 13-16 kit | 17 frase | 18 troca de página
O controle só rola seguindo o foco dos botões, então cada página deve caber inteira, mesmo em 427x240 (ver_tela.py avisa "rola").
"parada" (só no Diário): marca focável no fim do texto.
"""
import ui_diario
import ui_votacao

TEXTO = [0.91, 0.88, 0.8]
DOURADO = [0.86, 0.69, 0.36]


def telas(g):
    T, FOCO, TITULO, CABECA = g.T, g.FOCO, g.TITULO, g.CABECA
    ve, imagem, canto = g.ve, g.imagem, g.canto
    col = {"binding_type": "collection", "binding_collection_name": "form_buttons"}
    marcado = f"(not ((#form_button_text - '{FOCO}') = #form_button_text))"

    def rotulo(texto="#form_button_text", **k):
        return {"type": "label", "text": texto, "size": ["100%", "default"], "layer": 5, "color": TEXTO, "shadow": True, "text_alignment": "left",
                "bindings": [{**col, "binding_name": "#form_button_text"}], **k}

    def icone(tam, **k):
        return {"type": "image", "size": tam, "layer": 5, "bindings": [
            {**col, "binding_name": "#form_button_texture", "binding_name_override": "#texture"},
            {**col, "binding_name": "#form_button_texture_file_system", "binding_name_override": "#texture_file_system"},
            ve("(not ((#texture = '') or (#texture = 'loading')))", "#visible"),
        ], **k}

    def clique(conteudo, sel, base="dlg_botao", prec=10, quadro=("100%", "100%"), onde="center"):
        """botão em duas cópias: comum e escolhido (moldura de ouro acesa, foco inicial do controle)"""
        def q(tex):
            return {"type": "panel", "size": ["100%", "100%"], "controls": [{"q": imagem(tex, list(quadro), layer=1, **canto(onde))}]}
        return {"botao@common.button": {
            "$pressed_button_name": "button.form_button_click", "size": ["100%", "100%"], "$button_focus_precedence": prec if sel else 0,
            "bindings": [
                {"binding_type": "collection_details", "binding_collection_name": "form_buttons"},
                {**col, "binding_name": "#form_button_text"},
                ve(marcado if sel else f"(not {marcado})", "#visible"),
            ],
            "controls": [{"default": q("esc_marcado" if sel else base)}, {"hover": q("dlg_botao_foco")}, {"pressed": q("dlg_botao_aperta")}, *conteudo(sel)],
        }}

    def dupla(conteudo, **k):
        return {"type": "panel", "size": ["100%", "100%"], "controls": [
            {"comum": {"type": "panel", "size": ["100%", "100%"], "controls": [clique(conteudo, False, **k)]}},
            {"escolhido": {"type": "panel", "size": ["100%", "100%"], "controls": [clique(conteudo, True, **k)]}},
        ]}

    def nome(sel, **k):
        b = [{**col, "binding_name": "#form_button_text"}]
        return rotulo("#texto", **{"bindings": b + [ve(f"(#form_button_text - '{FOCO}')", "#texto")], **k}) if sel else rotulo(**k)

    def fixo(indice, modelo, tam, **k):
        """um lugar da coleção; o filho direto recebe o índice"""
        return {"type": "stack_panel", "orientation": "vertical", "size": tam, "collection_name": "form_buttons",
                "controls": [{f"i{indice}@server_form.{modelo}": {"collection_index": indice}}], **k}

    def painel(tam, dentro, cantos="1234"):
        r = {"1": ("dlg_racha_e", "top_left", [1, 1]), "2": ("dlg_racha_d", "top_right", [-1, 1]), "3": ("jan_racha_e", "bottom_left", [1, -1]), "4": ("jan_racha_d", "bottom_right", [-1, -1])}
        return {**imagem("dlg_painel", tam, layer=1), "controls": [
            {"ceu": imagem("jan_ceu", ["100% - 8px", "100% - 8px"], layer=2, keep_ratio=False)},
            *({f"racha{c}": imagem(r[c][0], [56, 40], layer=3, offset=r[c][2], **canto(r[c][1]))} for c in cantos),
            *dentro,
        ]}

    def vao(n, em="v"):
        return {"type": "panel", "size": ["100%", n] if em == "v" else [n, "100%"]}

    def rolagem(lista):
        return {"type": "panel", "size": ["100%", "fill"], "controls": [{"painel@common.scrolling_panel": {
            **canto("top_left"), "$show_background": False, "size": ["100%", "100%"], "$scrolling_content": f"server_form.{lista}",
            "$always_handle_scrolling": True,  # o analógico direito rola mesmo sem foco na lista (como nas notas de atualização do jogo)
            "$scroll_size": [3, "100%"], "$scrolling_pane_size": ["100%", "100%"], "$scroll_bar_right_padding_size": [0, 0],
            "$scroll_track_image_control": "server_form.fjan_trilho", "$scroll_box_mouse_image_control": "server_form.fjan_alca",
        }}]}

    corpo = {"type": "label", "text": "#form_text", "size": ["100%", "default"], "layer": 3, "color": TEXTO, "line_padding": 1, "text_alignment": "left"}
    titulo = {"type": "label", "text": "#nome", "size": ["100%", "default"], "layer": 5, "color": DOURADO, "shadow": True, "bindings": [TITULO, ve(f"(#title_text - {CABECA})", "#nome")]}

    def figura(marca, tam, **k):
        return {"type": "image", "texture": "#texture", "size": tam, "layer": 6, "bindings": [TITULO, ve(f"('{T}fig_' + ({CABECA} - '{marca}'))", "#texture")], **k}

    def tela(partes, tam):
        return {"type": "panel", "size": ["100%", "100%"], "controls": [
            {"sombra": {"type": "image", "texture": "textures/ui/Black", "size": ["100%", "100%"], "alpha": 0.5, "layer": 0}},
            {"partes": {"type": "stack_panel", "orientation": "horizontal", "size": ["96%", "94%"], "max_size": tam, "layer": 1, "controls": partes}},
        ]}

    def coluna(controles, folga=(16, 16)):
        return {"type": "stack_panel", "orientation": "vertical", "size": [f"100% - {folga[0]}px", f"100% - {folga[1]}px"], "layer": 5, "controls": controles}

    def placa(txt):
        return {**imagem("dlg_botao", ["100%", 19], layer=1), "controls": [{"t": {"type": "label", "text": txt, "size": ["default", "default"], "layer": 2, "color": DOURADO, "shadow": True}}]}

    return {
        **ui_diario.telas({**locals()}),
        **ui_votacao.telas({**locals()}),
        # ---------- modelos ----------
        "fesc_acao": dupla(lambda sel: [{"texto": nome(sel, size=["default", "default"])}], base="esc_marcado"),
        "fesc_volta": dupla(lambda sel: [{"texto": nome(sel, size=["default", "default"], color=[0.66, 0.66, 0.7])}]),
        # depois de trocar de página o foco fica no botão, e não volta para a lista
        "fesc_pagina": dupla(lambda sel: [{"texto": nome(sel, size=["default", "default"], color=[.86, .69, .36])}], prec=20),
        "fesc_caixa_se": {"type": "panel", "size": ["100%", "100%c"], "bindings": [{**col, "binding_name": "#form_button_text"}, ve("(not (#form_button_text = '-'))", "#visible")],
                          "controls": [{"c@server_form.fesc_caixa": {}}]},
        "fesc_texto": {"type": "panel", "size": ["100%", "100%c"], "controls": [{"t": rotulo(line_padding=1, shadow=False)}]},
        "fesc_caixa": {**imagem("dlg_botao", ["100%", "100%c + 10px"], layer=1), "controls": [
            {"linha": {"type": "stack_panel", "orientation": "horizontal", "size": ["100% - 10px", "100%c"], "controls": [
                {"lugar": {"type": "panel", "size": [24, 22], "controls": [{"icone": icone([20, 20], **canto("top_left"))}]}},
                # largura em conta fechada: com "fill" o cliente mede o texto antes de saber a largura e a caixa sobra embaixo
                {"escrito": {"type": "panel", "size": ["100% - 24px", "100%c"], "controls": [{"t": rotulo(line_padding=1, shadow=False)}]}},
            ]}},
        ]},
        "fesc_parada": dupla(lambda sel: [{"ponto": imagem("dlg_traco", ["100% - 40px", 1], layer=5, keep_ratio=False)}], base="esc_vazio"),
        "fesc_vaga": {"type": "panel", "size": ["100%", "100%"], "bindings": [{**col, "binding_name": "#form_button_text"}, ve("(not (#form_button_text = '-'))", "#visible")],
                      "controls": [{"q": imagem("dlg_botao", ["100%", "100%"], layer=1)}, {"icone": icone([16, 16])}]},
        # ---------- povo ----------
        "frac_linha": dupla(lambda sel: [
            {"rosto": icone(["100%y - 3px", "100% - 3px"], offset=[3, 0], **canto("left_middle"))},
            {"lado": {"type": "stack_panel", "orientation": "horizontal", "size": ["100% - 6px", "100%"], "layer": 4, "controls": [
                {"vao": {"type": "panel", "size": ["100%y", "100%"]}},
                {"escrito": {"type": "panel", "size": ["fill", "100%"], "controls": [{"texto": nome(sel, **canto("left_middle"))}]}},
            ]}},
        ]),
        "frac_lista": {"type": "stack_panel", "orientation": "vertical", "size": ["100% - 6px", "100%c"], **canto("top_left"), "controls": [
            {"corpo": corpo}, {"v1": vao(1)},
            {"caixa": fixo(9, "fesc_caixa_se", ["100%", "100%c"])},
        ]},
        "frac_conteudo": tela([
            {"lista": painel(["27%", "100%"], [{"coluna": coluna([
                {"placa": placa("Povos")}, {"v": vao(4)},
                {"linhas": {"type": "stack_panel", "orientation": "vertical", "size": ["100%", "fill"], "collection_name": "form_buttons", "controls": [
                    {f"l{i}": {"type": "panel", "size": ["100%", "16.6%"], "controls": [{"c": fixo(i, "frac_linha", ["100%", "100% - 3px"], **canto("top_left"))}]}} for i in range(6)
                ]}},
            ], (12, 12))}], "34")},
            {"v1": vao(5, "h")},
            {"meio": painel(["29%", "100%"], [
                {"arcos": imagem("jan_arcos", [96, 30], layer=3, offset=[0, 1], **canto("top_middle"))},
                {"chao": imagem("esc_chao", ["84%", 12], layer=4, offset=[0, -9], keep_ratio=False, **canto("bottom_middle"))},
                {"figura": figura("frac:", ["100% - 8px", "133.3%x"], offset=[0, -11], keep_ratio=True, **canto("bottom_middle"))},
            ])},
            {"v2": vao(5, "h")},
            {"direita": painel(["fill", "100%"], [{"coluna": coluna([
                {"nome": titulo}, {"v1": vao(3)}, {"traco": imagem("dlg_traco", ["100%", 1], layer=2, keep_ratio=False)}, {"v2": vao(5)},
                {"rola": rolagem("frac_lista")}, {"v3": vao(4)},
                {"sim": fixo(6, "fesc_acao", ["100%", 20])}, {"v4": vao(3)},
                {"baixo": {"type": "stack_panel", "orientation": "horizontal", "size": ["100%", 18], "controls": [
                    {"pagina": fixo(8, "fesc_pagina", ["50% - 2px", "100%"])}, {"v": vao(4, "h")}, {"nao": fixo(7, "fesc_volta", ["50% - 2px", "100%"])},
                ]}},
            ])}], "24")},
        ], [640, 350]),
        # ---------- origem ----------
        "forg_celula": dupla(lambda sel: [
            {"icone": icone(["100%y - 16px", "100% - 16px"], offset=[0, 2], **canto("top_middle"))},
            {"texto": nome(sel, size=["default", "default"], font_scale_factor=0.8, offset=[0, -1], **canto("bottom_middle"))},
        ], quadro=("100%y - 12px", "100% - 12px"), onde="top_middle"),
        "forg_lista": {"type": "stack_panel", "orientation": "vertical", "size": ["100% - 6px", "100%c"], **canto("top_left"), "controls": [
            {"corpo": corpo}, {"v1": vao(3)},
            {"kit": {"type": "stack_panel", "orientation": "horizontal", "size": ["100%", 22], "controls": [
                {"rotulo": {"type": "panel", "size": [24, "100%"], "controls": [{"t": {"type": "label", "text": "Kit", "size": ["default", "default"], "layer": 3, "color": [1.0, 0.67, 0.0], **canto("left_middle")}}]}},
                *({f"k{i}": {"type": "panel", "size": [25, 22], "controls": [{"c": fixo(13 + i, "fesc_vaga", [22, 22], **canto("left_middle"))}]}} for i in range(4)),
            ]}}, {"v2": vao(1)},
            {"habilidade": fixo(12, "fesc_caixa_se", ["100%", "100%c"])},
        ]},
        "forg_conteudo": tela([
            {"grade": painel(["45%", "100%"], [{"coluna": coluna([
                {"placa": placa("Origens")}, {"v": vao(5)},
                {"linhas": {"type": "stack_panel", "orientation": "vertical", "size": ["100%", "fill"], "controls": [
                    {f"f{y}": {"type": "stack_panel", "orientation": "horizontal", "size": ["100%", "25%"], "controls": [
                        {f"c{x}": {"type": "panel", "size": ["33.3%", "100%"], "controls": [{"c": fixo(y * 3 + x, "forg_celula", ["100% - 2px", "100% - 3px"])}] if y * 3 + x < 10 else []}} for x in range(3)
                    ]}} for y in range(4)
                ]}},
            ], (12, 12))}], "34")},
            {"v1": vao(6, "h")},
            {"detalhe": painel(["fill", "100%"], [
                {"coluna": coluna([
                    {"alto": {"type": "stack_panel", "orientation": "horizontal", "size": ["100%", 52], "controls": [
                        {"quadro": {**imagem("dlg_retrato", [52, 52], layer=1), "controls": [{"figura": figura("forg:", [42, 42])}]}},
                        {"v": vao(8, "h")},
                        {"escrito": {"type": "stack_panel", "orientation": "vertical", "size": ["fill", "100%"], "controls": [
                            {"v0": vao(3)}, {"nome": titulo}, {"v1": vao(3)}, {"traco": imagem("dlg_traco", ["100%", 1], layer=2, keep_ratio=False)}, {"v2": vao(4)},
                            {"frase": fixo(17, "fesc_texto", ["100%", "100%c"])},
                        ]}},
                    ]}},
                    {"v1": vao(6)}, {"rola": rolagem("forg_lista")}, {"v2": vao(4)},
                    {"sim": fixo(10, "fesc_acao", ["100%", 19])}, {"v3": vao(3)},
                    {"botoes": {"type": "stack_panel", "orientation": "horizontal", "size": ["100%", 18], "controls": [
                        {"pagina": fixo(18, "fesc_pagina", ["50% - 2px", "100%"])}, {"v": vao(4, "h")}, {"nao": fixo(11, "fesc_volta", ["50% - 2px", "100%"])},
                    ]}},
                ]),
                }], "24")},
        ], [600, 350]),
    }
