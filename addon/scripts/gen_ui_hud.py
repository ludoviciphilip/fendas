#!/usr/bin/python3
"""HUD do Fendas no estilo da tela de diálogo: texturas + RP/ui/hud_screen.json.

src/ui/hud.ts manda um título com campos de largura fixa (só ASCII até o campo final). Os cortes aqui e lá precisam bater:
    fhud: | vida 4 | rastro 4 | mana 4 | stamina 4 | tamanhos 3 (a-d) | fôlego 1 (n/x) | textos 9+9+9 | nível 6 | resto livre
Barras vão de 1000 (vazia) a 2000 (cheia): sempre 4 dígitos, sem zero à esquerda.
"""
import json, math, os
from pathlib import Path
from PIL import Image, ImageDraw

ADDON = Path(os.environ.get("FENDAS_ADDON_ROOT", Path(__file__).resolve().parents[1]))
RP = ADDON / "RP"
TEX = RP / "textures/ui/fendas"
T = "textures/ui/fendas/"
MARCA = "fhud:"
CAMPOS = [("hp", 4), ("lag", 4), ("mp", 4), ("st", 4), ("thp", 1), ("tmp", 1), ("tst", 1), ("exh", 1), ("xhp", 9), ("xmp", 9), ("xst", 9), ("lvl", 6)]
LARGURA = {"a": 84, "b": 104, "c": 126, "d": 150}
OURO, OURO_ESC, LUZ = (156, 124, 66, 255), (92, 72, 40, 255), (255, 214, 110, 255)

pos, n = {}, len(MARCA)
for nome, w in CAMPOS:
    pos[nome] = (n, n + w)
    n += w
FIM = n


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
    # preenchimentos: brilho em cima, corpo, sombra embaixo
    for nome, c in {"hp": (176, 34, 44), "mp": (56, 104, 206), "st": (88, 148, 82), "exh": (204, 92, 40), "lag": (226, 196, 132)}.items():
        im = Image.new("RGBA", (64, 7))
        for y in range(7):
            k = (1.5, 1.22, 1.05, 1.0, 0.88, 0.74, 0.58)[y]
            for x in range(64):
                q = k * (0.82 + 0.26 * x / 63)
                im.putpixel((x, y), tuple(min(255, int(v * q)) for v in c) + (255,))
        im.save(TEX / f"hud_{nome}.png")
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


TITULO = {"binding_name": "#hud_title_text_string", "binding_type": "global"}


def ve(expr, alvo):
    return {"binding_type": "view", "source_property_name": expr, "target_property_name": alvo}


def campo(nome):
    a, b = pos[nome]
    return f"(('%.{b}s' * #hud_title_text_string) - ('%.{a}s' * #hud_title_text_string))"


def canto(de, para=None):
    return {"anchor_from": de, "anchor_to": para or de}


def cheio(tex, valor, camada, extra=None):
    return {
        "type": "image", "texture": T + tex, "size": ["100% - 2px", "100% - 2px"], "layer": camada,
        "$cheio": 2000.0, "$faixa": 1000.0,
        "clip_direction": "left", "clip_pixelperfect": False,
        "bindings": [TITULO, ve(f"({campo(valor)} * 1)", "#valor"), ve("(($cheio - #valor) / $faixa)", "#clip_ratio")] + (extra or []),
    }


def barra(nome, alt):
    """uma cópia por tamanho; só aparece a que bate com a letra do campo"""
    copias = []
    for letra, larg in LARGURA.items():
        dentro = [{"cheio": cheio(f"hud_{nome}", nome, 3)}]
        if nome == "hp":
            dentro.insert(0, {"rastro": cheio("hud_lag", "lag", 2)})
        if nome == "st":
            dentro = [
                {"cheio": cheio("hud_st", "st", 3, [ve(f"({campo('exh')} = 'n')", "#visible")])},
                {"sem_folego": cheio("hud_exh", "st", 3, [ve(f"({campo('exh')} = 'x')", "#visible")])},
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


def tela():
    marcado = f"((#hud_title_text_string - '{MARCA}') = #hud_title_text_string)"
    esconde = {"modifications": [
        {"array_name": "bindings", "operation": "insert_back", "value": TITULO},
        {"array_name": "bindings", "operation": "insert_back", "value": ve(marcado, "#visible")},
    ]}
    return {
        "namespace": "hud",
        "hud_title_text/title_frame": esconde,
        "hud_title_text/subtitle_frame": esconde,
        "fendas_hud_panel": {
            "type": "panel", "size": [260, 60], "offset": [5, 5], "layer": 5, **canto("top_left"),
            "bindings": [TITULO, ve(f"(not {marcado})", "#visible")],
            "controls": [
                {"veu": {"type": "image", "texture": T + "hud_veu", "size": [260, 60], "layer": 1, "offset": [0, -2], **canto("top_left")}},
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
                    "controls": [{"vida": barra("hp", 10)}, {"mana": barra("mp", 8)}, {"stamina": barra("st", 8)}],
                }},
                {"habilidade": {
                    "type": "label", "text": "#resto", "size": ["default", "default"], "offset": [42, 40], "layer": 5, "localize": False, "shadow": True,
                    "color": [0.91, 0.88, 0.8], **canto("top_left"),
                    "bindings": [TITULO, ve(f"(#hud_title_text_string - ('%.{FIM}s' * #hud_title_text_string))", "#resto")],
                }},
            ],
        },
        "root_panel": {"modifications": [{"array_name": "controls", "operation": "insert_back", "value": [{"fendas_hud_panel@hud.fendas_hud_panel": {}}]}]},
    }


if __name__ == "__main__":
    texturas()
    s = json.dumps(tela(), indent=1, ensure_ascii=True)
    (RP / "ui/hud_screen.json").write_text(s + "\n")
    # o TypeScript precisa usar os mesmos cortes
    ts = (ADDON / "src/ui/hud.ts").read_text()
    quer = f"HUD_CAMPOS = {FIM}"
    assert quer in ts, f"hud.ts precisa de {quer}"
    print("hud ok", FIM)
