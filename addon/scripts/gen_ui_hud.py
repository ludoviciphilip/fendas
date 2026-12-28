#!/usr/bin/python3
"""HUD do Fendas no estilo da tela de diálogo: texturas + RP/ui/hud_screen.json.

src/ui/hud.ts manda um título com campos de largura fixa (só ASCII até o campo final). Os cortes aqui e lá precisam bater:
    fhud: | vida 2 | rastro 2 | mana 2 | stamina 2 | tamanhos 3 (a-d) | fôlego 1 (n/x) | textos 16+16+16 | nível 7 | xp 2 | texto do xp 20 | bússola 1 (a-h, z) | resto livre
Nenhum campo pode COMEÇAR com dígito: o cliente transforma o pedaço em número e ele some do texto e das contas (visto em jogo,
barras vazias). Por isso o preenchimento é um código de duas letras (aa = 0 ... dw = 100) que escolhe a textura hud_f_<código>,
e os números vêm depois do nome da barra.
"""
import json, math, os
from pathlib import Path
from PIL import Image, ImageDraw

ADDON = Path(os.environ.get("FENDAS_ADDON_ROOT", Path(__file__).resolve().parents[1]))
RP = ADDON / "RP"
TEX = RP / "textures/ui/fendas"
T = "textures/ui/fendas/"
MARCA = "fhud:"
CAMPOS = [("hp", 2), ("lag", 2), ("mp", 2), ("st", 2), ("thp", 1), ("tmp", 1), ("tst", 1), ("exh", 1), ("xhp", 16), ("xmp", 16), ("xst", 16), ("lvl", 7), ("xp", 2), ("xxp", 20), ("bus", 1)]
COR = {"hp": (0.80, 0.16, 0.20), "mp": (0.27, 0.49, 0.95), "st": (0.42, 0.70, 0.38), "exh": (0.94, 0.43, 0.18), "lag": (0.98, 0.86, 0.58), "xp": (0.96, 0.78, 0.34)}
PASSOS = 100
BW, LINHA, CHEFE_Y = 170, 24, 12  # barra de chefe: largura (cabe ao lado da HUD em 427 px), altura de cada uma, distância do alto da tela
LARGURA = {"a": 84, "b": 104, "c": 126, "d": 150}
OURO, OURO_ESC, LUZ = (156, 124, 66, 255), (92, 72, 40, 255), (255, 214, 110, 255)

pos, n = {}, len(MARCA)
for nome, w in CAMPOS:
    pos[nome] = (n, n + w)
    n += w
FIM = n


def codigo(n):
    return chr(97 + n // 26) + chr(97 + n % 26)


def texturas():
    TEX.mkdir(parents=True, exist_ok=True)
    # moldura das barras: linha de ouro, cantos abertos, fundo azul-noite
    im = Image.new("RGBA", (16, 9), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 15, 8), fill=(6, 10, 24, 225), outline=OURO)
    for x, y in ((0, 0), (15, 0), (0, 8), (15, 8)):
        im.putpixel((x, y), OURO_ESC)
    im.save(TEX / "hud_barra.png")
    (TEX / "hud_barra.json").write_text(json.dumps({"nineslice_size": 2, "base_size": [16, 9]}) + "\n")
    # ponta: losango de ouro no fim da barra
    im = Image.new("RGBA", (7, 7), (0, 0, 0, 0))
    ImageDraw.Draw(im).polygon([(3, 0), (6, 3), (3, 6), (0, 3)], fill=OURO, outline=OURO_ESC)
    im.putpixel((3, 3), LUZ)
    im.putpixel((3, 2), LUZ)
    im.save(TEX / "hud_ponta.png")
    # preenchimento em tons de cinza, tingido por barra: brilho em cima, corpo, sombra embaixo
    for f in TEX.glob("hud_f_*.png"):
        f.unlink()
    for n in range(PASSOS + 1):
        im = Image.new("RGBA", (PASSOS, 7), (0, 0, 0, 0))
        for y in range(7):
            k = (1.0, 0.92, 0.84, 0.8, 0.7, 0.6, 0.48)[y]
            for x in range(n):
                v = int(255 * k * (0.8 + 0.2 * x / PASSOS))
                im.putpixel((x, y), (v, v, v, 255))
        im.save(TEX / f"hud_f_{codigo(n)}.png", optimize=True)
    # medalhão do nível: anel duplo com quatro raios de estrela
    L = 40
    G = 4
    im = Image.new("RGBA", (L * G, L * G), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = L * G / 2
    for a in range(4):
        t = a * math.pi / 2
        dx, dy = math.cos(t), math.sin(t)
        d.polygon([(c + dx * 79, c + dy * 79), (c - dy * 14 + dx * 56, c + dx * 14 + dy * 56), (c + dy * 14 + dx * 56, c - dx * 14 + dy * 56)], fill=OURO)
    d.ellipse((c - 66, c - 66, c + 66, c + 66), fill=OURO)
    d.ellipse((c - 61, c - 61, c + 61, c + 61), fill=(8, 13, 30, 255))
    d.ellipse((c - 54, c - 54, c + 54, c + 54), outline=OURO_ESC, width=4)
    im = im.resize((L, L), Image.Resampling.BOX)
    for x, y in ((13, 12), (27, 11), (12, 27), (26, 29), (20, 9)):
        im.putpixel((x, y), (190, 202, 236, 190))
    im.save(TEX / "hud_medalhao.png")
    # véu atrás de tudo: segura a leitura na neve e some nas bordas
    im = Image.new("RGBA", (130, 28))
    for x in range(130):
        for y in range(28):
            a = min(1, x / 10) * min(1, (129 - x) / 45) * min(1, y / 5) * min(1, (27 - y) / 5)
            im.putpixel((x, y), (6, 10, 24, int(165 * a)))
    im.save(TEX / "hud_veu.png")


def texturas_chefe():
    # moldura longa com pontas de lança, trilho escuro e preenchimento carmesim (o jogo corta pela vida)
    im = Image.new("RGBA", (BW, 9), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((4, 1, BW - 5, 7), fill=(6, 10, 24, 230), outline=OURO)
    for lado in (0, 1):
        X = (lambda x: BW - 1 - x) if lado else (lambda x: x)
        for x in range(8):
            r = min(x, 7 - x, 4)
            for y in range(4 - r, 5 + r):
                im.putpixel((X(x), y), OURO_ESC if y in (4 - r, 4 + r) else OURO)
        for x, y in ((3, 4), (4, 4), (3, 3)):
            im.putpixel((X(x), y), LUZ)
    im.save(TEX / "hud_chefe.png")
    im = Image.new("RGBA", (BW - 18, 5))
    for x in range(im.width):
        for y in range(5):
            k = (1.0, 0.86, 0.74, 0.62, 0.48)[y] * (0.78 + 0.22 * x / im.width)
            im.putpixel((x, y), (int(214 * k), int(38 * k), int(48 * k), 255))
    im.save(TEX / "hud_chefe_vida.png")
    im = Image.new("RGBA", (BW + 20, 28))
    for x in range(im.width):
        for y in range(28):
            a = min(1, x / 45, (im.width - 1 - x) / 45) * min(1, y / 8, (27 - y) / 8)
            im.putpixel((x, y), (6, 10, 24, int(150 * a)))
    im.save(TEX / "hud_chefe_veu.png")


# letras de 5x7 da bússola
LETRAS = {"N": ("X...X", "XX..X", "XX..X", "X.X.X", "X..XX", "X..XX", "X...X"), "L": ("X....", "X....", "X....", "X....", "X....", "X....", "XXXXX"),
          "S": (".XXXX", "X....", "X....", ".XXX.", "....X", "....X", "XXXX."), "O": (".XXX.", "X...X", "X...X", "X...X", "X...X", "X...X", ".XXX.")}
BUS_W, BUS_H = 98, 10


def texturas_bussola():
    """Uma fita por rumo (a = norte ... h = noroeste), 45 graus a cada 16 px, e a vazia (z). A letra da frente vai no meio, em ouro claro;
    olhando em diagonal, as duas vizinhas ficam em ouro. Cabe acima das barras e da barra de chefe nos 427 px do Switch."""
    c = BUS_W // 2
    for i, letra in enumerate("abcdefghz"):
        im = Image.new("RGBA", (BUS_W, BUS_H), (0, 0, 0, 0))
        if letra != "z":
            for x in range(BUS_W):
                a = min(1.0, x / 18, (BUS_W - 1 - x) / 18)
                for y in range(BUS_H - 1):
                    im.putpixel((x, y), (6, 10, 24, int(170 * a)))
                im.putpixel((x, BUS_H - 1), (*OURO[:3], int(255 * a)))
            # riscos a cada 45 graus sem letra
            for graus in range(0, 360, 45):
                d = (graus - i * 45 + 180) % 360 - 180
                x = c + d // 45 * 16
                if abs(d) > 112:
                    continue
                if graus % 90:
                    for y in (3, 4, 5):
                        im.putpixel((x, y), (190, 202, 236, 150))
                    continue
                nome = "NLSO"[graus // 90]
                cor = LUZ if d == 0 else (222, 186, 108, 255) if abs(d) == 45 else (132, 142, 178, 200)
                for y, linha in enumerate(LETRAS[nome]):
                    for dx, q in enumerate(linha):
                        if q == "X":
                            im.putpixel((x - 2 + dx + 1, y + 2), (0, 0, 0, 200))
                            im.putpixel((x - 2 + dx, y + 1), cor)
            # o ponto da frente, no traço de ouro
            for dx, dy in ((-1, 0), (0, 0), (1, 0), (0, -1)):
                im.putpixel((c + dx, BUS_H - 1 + dy), LUZ)
        im.save(TEX / f"hud_bus_{letra}.png")


def bussola():
    return {"type": "image", "texture": "#texture", "keep_ratio": False, "size": [BUS_W, BUS_H], "offset": [0, 0], "layer": 6, **canto("top_middle"),
            "bindings": [TITULO, ve(f"('{T}hud_bus_' + {campo('bus')})", "#texture"), ve(f"(not {MARCADO})", "#visible")]}


TITULO = {"binding_name": "#hud_title_text_string", "binding_type": "global"}


# verdadeiro quando o título NÃO é o da HUD
MARCADO = f"((#hud_title_text_string - '{MARCA}') = #hud_title_text_string)"


def ve(expr, alvo):
    return {"binding_type": "view", "source_property_name": expr, "target_property_name": alvo}


def campo(nome):
    a, b = pos[nome]
    return f"(('%.{b}s' * #hud_title_text_string) - ('%.{a}s' * #hud_title_text_string))"


def canto(de, para=None):
    return {"anchor_from": de, "anchor_to": para or de}


def cheio(cor, valor, camada, extra=None):
    return {
        "type": "image", "texture": "#texture", "keep_ratio": False, "color": list(COR[cor]), "size": ["100% - 2px", "100% - 2px"], "layer": camada,
        "bindings": [TITULO, ve(f"('{T}hud_f_' + {campo(valor)})", "#texture")] + (extra or []),
    }


def barra(nome, alt):
    """uma cópia por tamanho; só aparece a que bate com a letra do campo"""
    copias = []
    for letra, larg in LARGURA.items():
        dentro = [{"cheio": cheio(nome, nome, 3)}]
        if nome == "hp":
            dentro.insert(0, {"rastro": cheio("lag", "lag", 2)})
        if nome == "st":
            dentro = [
                {"cheio": cheio("st", "st", 3, [ve(f"({campo('exh')} = 'n')", "#visible")])},
                {"sem_folego": cheio("exh", "st", 3, [ve(f"({campo('exh')} = 'x')", "#visible")])},
            ]
        dentro += [
            {"ponta": {"type": "image", "texture": T + "hud_ponta", "size": [7, 7], "layer": 5, "offset": [3, 0], **canto("right_middle")}},
            {"numero": {
                "type": "label", "text": "#numero", "size": ["default", "default"], "offset": [7, 0], "layer": 5, "font_scale_factor": 0.8,
                "color": [0.91, 0.88, 0.8], "shadow": True, "localize": False, **canto("right_middle", "left_middle"),
                "bindings": [TITULO, ve(campo("x" + nome), "#numero")],
            }},
        ]
        copias.append({f"{nome}_{letra}": {
            "type": "image", "texture": T + "hud_barra", "size": [larg, alt], "layer": 1, **canto("left_middle"),
            "bindings": [TITULO, ve(f"({campo('t' + nome)} = '{letra}')", "#visible")],
            "controls": dentro,
        }})
    return {"type": "panel", "size": [210, alt + 2], "controls": copias}


def barra_xp():
    """fio de ouro sob a stamina: quanto do nível já foi"""
    return {"type": "panel", "size": [210, 8], "controls": [{"xp_fio": {
        "type": "image", "texture": T + "hud_barra", "size": [LARGURA["a"], 5], "layer": 1, **canto("left_middle"),
        "controls": [{"cheio": cheio("xp", "xp", 3)}, {"numero": {
            "type": "label", "text": "#numero", "size": ["default", "default"], "offset": [7, 0], "layer": 5, "font_scale_factor": 0.7,
            "color": [0.93, 0.76, 0.4], "shadow": True, "localize": False, **canto("right_middle", "left_middle"),
            "bindings": [TITULO, ve(campo("xxp"), "#numero")],
        }}],
    }}]}


def da_barra(nome, alvo=None):
    b = {"binding_name": nome, "binding_type": "collection", "binding_collection_name": "boss_bars"}
    return {**b, "binding_name_override": alvo} if alvo else b


def chefe():
    """uma linha: nome e vida vêm do próprio jogo, por chefe"""
    return {
        "type": "panel", "size": [BW, LINHA], **canto("top_middle"), "bindings": [da_barra("#bar_visible", "#visible")],
        "controls": [
            {"veu": {"type": "image", "texture": T + "hud_chefe_veu", "keep_ratio": False, "size": [BW + 20, 28], "offset": [0, -3], "layer": 1, **canto("top_middle")}},
            {"nome": {
                "type": "label", "text": "#bossName", "color": [0.93, 0.84, 0.62], "shadow": True, "layer": 4, "offset": [10, 0], "enable_profanity_filter": True,
                "size": ["default", "default"], **canto("top_left"), "bindings": [da_barra("#bossName")],
            }},
            {"moldura": {"type": "image", "texture": T + "hud_chefe", "keep_ratio": False, "size": [BW, 9], "offset": [0, 11], "layer": 2, **canto("top_middle")}},
            {"vida": {
                "type": "image", "texture": T + "hud_chefe_vida", "keep_ratio": False, "size": [BW - 18, 5], "offset": [0, 13], "layer": 3, **canto("top_middle"),
                "clip_direction": "left", "clip_pixelperfect": False, "bindings": [da_barra("#progress_percentage", "#clip_ratio")],
            }},
        ],
    }


def chefes():
    """canto superior direito, na altura da HUD; duas cabem acima dos ícones de efeito"""
    return {
        "type": "panel", "size": [BW, LINHA * 6], "offset": [-9, CHEFE_Y], **canto("top_right"),
        "controls": [{"grade": {
            "type": "grid", "grid_dimension_binding": "#boss_grid_dimension", "grid_item_template": "hud.fendas_chefe", "grid_fill_direction": "vertical",
            "collection_name": "boss_bars", "size": ["100%", "100%"], **canto("top_middle"),
            "bindings": [{"binding_name": "(not #on_new_death_screen)", "binding_name_override": "#visible"}],
        }}],
    }


def reserva():
    """Mantém carregados todos os níveis das barras. Sem isto, cada nível novo podia aparecer vazio até a textura carregar,
    e a stamina, que muda muito rápido, piscava. Ficam escondidos atrás do medalhão."""
    return {"type": "panel", "size": [1, 1], "offset": [20, 20], "layer": 1, **canto("top_left"), "controls": [
        {f"nivel_{codigo(n)}": {"type": "image", "texture": f"{T}hud_f_{codigo(n)}", "keep_ratio": False, "size": [1, 1], "layer": 1}} for n in range(PASSOS + 1)] + [
        {f"rumo_{k}": {"type": "image", "texture": f"{T}hud_bus_{k}", "keep_ratio": False, "size": [1, 1], "layer": 1}} for k in "abcdefgh"]}


# modo cinema (só no pacote de teste): título só de códigos de cor, invisível; com ele no ar somem chat e barras de chefe
CINE = "§c§i§n§e"
SEM_CINE = f"((#hud_title_text_string - '{CINE}') = #hud_title_text_string)"


def tela():
    marcado = MARCADO
    esconde = {"modifications": [
        {"array_name": "bindings", "operation": "insert_back", "value": TITULO},
        {"array_name": "bindings", "operation": "insert_back", "value": ve(marcado, "#visible")},
    ]}
    return {
        "namespace": "hud",
        # cinema: com fundo de texto ligado nas opções, título e legenda vazios deixavam quadrados escuros na gravação.
        # Uma condição simples por painel: o cliente ignora as compostas
        "hud_title_text": {"bindings": [TITULO, ve(SEM_CINE, "#visible")]},
        "hud_title_text/title_frame": esconde,
        "hud_title_text/subtitle_frame": esconde,
        "fendas_hud_panel": {
            "type": "panel", "size": [260, 67], "offset": [5, 5], "layer": 5, **canto("top_left"),
            "bindings": [TITULO, ve(f"(not {marcado})", "#visible")],
            "controls": [
                {"veu": {"type": "image", "texture": T + "hud_veu", "keep_ratio": False, "size": [260, 67], "layer": 1, "offset": [0, -2], **canto("top_left")}},
                {"reserva": reserva()},
                {"medalhao": {
                    "type": "image", "texture": T + "hud_medalhao", "size": [40, 40], "layer": 4, **canto("top_left"),
                    "controls": [{"nivel": {
                        "type": "label", "text": "#nivel", "size": ["default", "default"], "layer": 2, "font_scale_factor": 0.9, "localize": False,
                        "color": [0.93, 0.76, 0.4], "shadow": True, "text_alignment": "center",
                        "bindings": [TITULO, ve(campo("lvl"), "#nivel")],
                    }}],
                }},
                {"barras": {
                    "type": "stack_panel", "orientation": "vertical", "size": [210, "100%c"], "offset": [37, 5], "layer": 2, **canto("top_left"),
                    "controls": [{"vida": barra("hp", 10)}, {"mana": barra("mp", 8)}, {"stamina": barra("st", 8)}, {"xp": barra_xp()}],
                }},
                {"habilidade": {
                    "type": "label", "text": "#resto", "size": ["default", "default"], "offset": [42, 47], "layer": 5, "localize": False, "shadow": True,
                    "color": [0.91, 0.88, 0.8], **canto("top_left"),
                    "bindings": [TITULO, ve(f"(#hud_title_text_string - ('%.{FIM}s' * #hud_title_text_string))", "#resto")],
                }},
            ],
        },
        "fendas_bussola": bussola(),
        "fendas_chefe": chefe(),
        "fendas_chefes": {**chefes(), "bindings": [TITULO, ve(SEM_CINE, "#visible")]},
        "root_panel/boss_health_panel": {"visible": False},
        # o jogo só reserva o espaço do bonequinho enquanto ele aparece; com a HUD ligada, coordenadas e chat descem por conta dela
        "root_panel/chat_stack": {"bindings": [TITULO, ve(SEM_CINE, "#visible")], "modifications": [{"array_name": "controls", "operation": "insert_front", "value": [{"fendas_espaco": {
            "type": "panel", "size": ["100%", 67], "bindings": [TITULO, ve(f"(not {marcado})", "#visible")],
        }}]}]},
        "root_panel/chat_stack/paper_doll_padding": {"modifications": [
            {"array_name": "bindings", "operation": "insert_back", "value": TITULO},
            {"array_name": "bindings", "operation": "insert_back", "value": ve(f"((#paper_doll_visible and not #editor_chat_layout_active) and {marcado})", "#visible")},
        ]},
        "root_panel": {"modifications": [{"array_name": "controls", "operation": "insert_back", "value": [{"fendas_hud_panel@hud.fendas_hud_panel": {}}, {"fendas_chefes@hud.fendas_chefes": {}}, {"fendas_bussola@hud.fendas_bussola": {}}]}]},
    }


if __name__ == "__main__":
    texturas()
    texturas_chefe()
    texturas_bussola()
    s = json.dumps(tela(), indent=1, ensure_ascii=True)
    (RP / "ui/hud_screen.json").write_text(s + "\n")
    # o TypeScript precisa usar os mesmos cortes
    ts = (ADDON / "src/ui/hud.ts").read_text()
    quer = f"HUD_CAMPOS = {FIM}"
    assert quer in ts, f"hud.ts precisa de {quer}"
    print("hud ok", FIM)
