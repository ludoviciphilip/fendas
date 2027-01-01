"""Arte conceitual, modelos do jogo, galeria, dissidentes e estruturas da Wiki Fendas.

Usado por build_wiki.py. Só biblioteca padrão + Pillow. Nomes e números saem do
TypeScript do mod; os textos aqui descrevem, não repetem valores.
"""
from __future__ import annotations

import html
import json
import re
import shutil
from pathlib import Path

try:
    from PIL import Image, ImageChops
except Exception:  # sem Pillow: usa só o que já está em site/assets
    Image = ImageChops = None

SITE = Path(__file__).resolve().parent
REPO = SITE.parent
SRC = REPO / "addon" / "src"
DOCS = REPO / "docs"
ART = REPO / "art"
OUT = SITE / "public"
CACHE = SITE / "assets" / "concept"

FULL_W, THUMB_W = 1000, 640

RACAS = ["herdeiro", "feerico", "shadar", "mudapele", "ventano", "forjado"]
PAPEIS = ["Mercador", "Mestre de Habilidades", "Doador de Missões", "Morador", "Morador", "Guarda"]

_warn = print


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8")
    except Exception as e:
        _warn(f"não consegui ler {p}: {e}")
        return ""


def need(m, what: str):
    if not m:
        _warn(f"não encontrei no código: {what}")
    return m


# ======================================================================================
# Imagens
# ======================================================================================
def _save_jpg(im, dst: Path, width: int, quality: int):
    im = im.convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst, "JPEG", quality=quality, optimize=True, progressive=True)


ALVO_FAMILIA = {
    "desbotado_protetor": "desbotado_manto", "sem_volta_atirador": "sem_volta_abutre", "quebra_jura_protetor": "quebra_jura_casulo",
    "carcereiro_atirador": "carcereiro_besteiro", "oco_atirador": "oco_catapulta", "neve_andarilho": "procissao_andarilho",
    "neve_lanterneiro": "procissao_lanterneiro", "neve_carregador": "procissao_carregador", "neve_lider": "procissao_guia",
    "costa_marujo": "mare_marujo", "costa_arpoador": "mare_arpoador", "costa_casco": "mare_casco", "costa_capitao": "mare_capitao",
}


def concept_images() -> dict:
    """{chave: {src, thumb, w, h}}. Converte ref_raw e turnaround para site/assets/concept
    (cache commitado; turnarounds ganham o prefixo turn_) e gera miniaturas no build."""
    CACHE.mkdir(parents=True, exist_ok=True)
    if Image:
        for folder, prefix in ((DOCS / "concept" / "ref_raw", ""), (DOCS / "concept" / "turnaround", "turn_")):
            for f in sorted(folder.glob("*.webp")) if folder.is_dir() else []:
                dst = CACHE / f"{prefix}{f.stem}.jpg"
                if not dst.exists():
                    try:
                        _save_jpg(Image.open(f), dst, FULL_W, 85)
                    except Exception as e:
                        _warn(f"falha ao converter {f.name}: {e}")
        for alvo, mid in ALVO_FAMILIA.items():
            dst = CACHE / f"fam_{mid}.jpg"
            if not dst.exists():
                im = Image.open(DOCS / "concept" / "familias" / f"escolhido_{alvo}.png").convert("RGB")
                _save_jpg(_trim(im, [im.getpixel((3, 3))], .06, 30), dst, FULL_W, 88)
    out = {}
    for f in sorted(CACHE.glob("*.jpg")):
        dst = OUT / "assets" / "concept" / f.name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(f, dst)
        rel = f"assets/concept/{f.name}"
        info = {"src": rel, "thumb": rel, "w": 1000, "h": 562}
        if Image:
            im = Image.open(f)
            info["w"], info["h"] = im.size
            _save_jpg(im, OUT / "assets" / "concept" / "thumbs" / f.name, THUMB_W, 80)
            info["thumb"] = f"assets/concept/thumbs/{f.name}"
        out[f.stem] = info
    return out


def _trim(im, ignore: list[tuple], pad: float = 0.04, tol: int = 14):
    """Recorta no conteúdo que difere das cores de fundo em `ignore`."""
    im = im.convert("RGB")
    mask = None
    for cor in ignore:
        d = ImageChops.difference(im, Image.new("RGB", im.size, cor))
        r, g, b = d.split()
        m = ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v > tol else 0)
        mask = m if mask is None else ImageChops.darker(mask, m)
    box = mask.getbbox()
    if not box:
        return im
    px, py = int((box[2] - box[0]) * pad) + 4, int((box[3] - box[1]) * pad) + 4
    return im.crop((max(0, box[0] - px), max(0, box[1] - py), min(im.width, box[2] + px), min(im.height, box[3] + py)))


def _bands(im, is_bg, x: int, min_h: int) -> list[tuple[int, int]]:
    """Faixas horizontais em que o pixel da coluna x NÃO é fundo."""
    out, start = [], None
    for y in range(im.height + 1):
        ink = y < im.height and not is_bg(im.getpixel((x, y)))
        if ink and start is None:
            start = y
        elif not ink and start is not None:
            if y - start >= min_h:
                out.append((start, y))
            start = None
    return out


def _near(a, b, tol=8):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def _jogo(name: str, im, width: int = 760) -> str:
    _save_jpg(im, OUT / "assets" / "jogo" / f"{name}.jpg", width, 86)
    return f"assets/jogo/{name}.jpg"


FOLHAS_FIXAS = {
    "sem_volta": ((1560, 3984), [(830, 1285), (2150, 2625), (3500, 3978)]),
    "carcereiros": ((1588, 1692), [(312, 715), (748, 1150), (1185, 1690)]),
}


# largura da vista de frente quando as quatro vistas não têm colunas iguais
COLUNA_FRENTE = {"sem_volta": [305, 432, 375]}


def model_crops(dissidentes: dict) -> dict:
    """Vista de frente de cada dissidente, recortada das folhas de art/blockbench/previews.
    Nas folhas, as linhas de modelo têm fundo cinza médio; a ordem é a de DISSIDENTES."""
    out = {}
    if not Image:
        return out
    for g in dissidentes.values():  # criaturas da 0.16.10: render do modelo, sem folha
        for mid in g["membros"]:
            r = CACHE.parent / "renders" / f"mob_{mid}.png"
            if mid in ALVO_FAMILIA.values():
                if r.exists():
                    out[mid] = _jogo(mid, Image.open(r), 640)
                else:
                    _warn(f"sem render de {mid}: rodar site/render_modelos.py mob:{mid}")
    for gid, g in dissidentes.items():
        antigos = [i for i in g["membros"] if i not in ALVO_FAMILIA.values()]
        if not antigos:
            continue
        sheet = ART / "blockbench" / "previews" / f"dis_{gid.replace('quebra_juras', 'quebrajuras').replace('sem_volta', 'semvolta')}.png"
        if not sheet.exists():
            _warn(f"sem folha de modelos: {sheet.name}")
            continue
        im = Image.open(sheet).convert("RGB")
        if gid in FOLHAS_FIXAS:  # folhas sem fundo próprio nas linhas de modelo
            tamanho, rows = FOLHAS_FIXAS[gid]
            if im.size != tamanho:
                _warn(f"{sheet.name} mudou de tamanho: revisar FOLHAS_FIXAS")
                continue
        else:
            cinza = lambda p: 140 <= p[0] <= 175 and abs(p[0] - p[1]) < 10
            rows = _bands(im, lambda p: not cinza(p), im.width - 3, 80)
            rows = [(y0 + 18, y1 - 2) for y0, y1 in rows]  # pula o rótulo
        if len(rows) != len(antigos):
            _warn(f"{sheet.name}: esperava {len(antigos)} linhas de modelo, achei {len(rows)}")
            continue
        larguras = COLUNA_FRENTE.get(gid, [im.width // 4] * len(rows))
        for mid, (y0, y1), larg in zip(antigos, rows, larguras):
            cel = im.crop((0, y0, larg, y1))
            out[mid] = _jogo(mid, _trim(cel, [cel.getpixel((cel.width - 3, cel.height - 3))], 0.06), 480)
    return out


# recorte de cada render montado, em frações (esquerda, topo, direita, base); a câmera é a mesma em todos
RECORTE_VILA = {
    "acampamento": (.33, .50, .67, .81), "forte": (.28, .46, .72, .83), "torre_mago": (.33, .34, .67, .79),
    "herdeiro": (.12, .39, .86, .89), "feerico": (.13, .22, .87, .88), "shadar": (.10, .32, .89, .88),
    "mudapele": (.12, .28, .89, .88), "ventano": (.07, .23, .93, .91), "forjado": (.07, .28, .92, .91),
}


def built_structures() -> dict:
    """Render do que o jogo constrói: vilas e construções abertas vêm de *_vila_mata.png;
    castelo e masmorras, do painel "montada" de *_folha.png."""
    out = {}
    if not Image:
        return out
    prev = ART / "vilas" / "previews"
    for key in RECORTE_VILA:
        f = prev / f"{key}_vila_mata.png"
        if not f.exists():
            _warn(f"sem render montado: {f.name}")
            continue
        im = Image.open(f).convert("RGB")
        x0, y0, x1, y1 = RECORTE_VILA[key]
        cel = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
        out[key] = _jogo(f"estr_{key}", cel)
    for key in ["castelo", "cripta_neve", "cripta_afundada", "mina_deserto", "templo_selva"]:
        f = prev / f"{key}_folha.png"
        if not f.exists():
            _warn(f"sem folha: {f.name}")
            continue
        im = Image.open(f).convert("RGB")
        gutter = (28, 29, 33)
        if key == "castelo":
            # concept em cima, sem margem; o render começa onde a cor de fundo do rodapé aparece
            bg = im.getpixel((2, im.height - 3))
            y0 = next((y for y in range(im.height) if _near(im.getpixel((2, y)), bg, 2) and _near(im.getpixel((im.width - 3, y)), bg, 2) and y > im.height * 0.3), None)
            if y0 is None:
                _warn(f"{f.name}: painel montado não encontrado")
                continue
            cel = _trim(im.crop((0, y0 + 2, im.width, im.height)), [bg], 0.05)
        else:
            # linha é vazia quando as duas bordas são margem escura
            rows, start = [], None
            for y in range(im.height + 1):
                ink = y < im.height and any(not _near(im.getpixel((x, y)), gutter, 6) for x in range(im.width // 4, im.width * 3 // 4, 25))
                if ink and start is None:
                    start = y
                elif not ink and start is not None:
                    if y - start > 200:
                        rows.append((start, y))
                    start = None
            if len(rows) < 2:
                _warn(f"{f.name}: painel montado não encontrado")
                continue
            y0, y1 = rows[1]
            xs = [x for x in range(im.width) if not _near(im.getpixel((x, y1 - 3)), gutter, 6)]
            cel = im.crop((xs[0], y0, xs[-1] + 1, y1)) if xs else im.crop((0, y0, im.width, y1))
        out[key] = _jogo(f"estr_{key}", cel)
    return out


# ---------------- componentes HTML ----------------
def zoom(c: dict, key: str, cap: str, tag: str = "") -> str:
    """Miniatura que abre no visor (sem JavaScript, abre a imagem)."""
    i = c.get(key)
    if not i:
        _warn(f"imagem de conceito ausente: {key}")
        return ""
    badge = f'<span class="status">{esc(tag)}</span>' if tag else ""
    return (f'<figure class="shot"><a class="zoom" href="{i["src"]}" data-cap="{esc(cap)}">'
            f'<img src="{i["thumb"]}" alt="{esc(cap)}" width="{i["w"]}" height="{i["h"]}" loading="lazy"></a>'
            f'<figcaption>{esc(cap)}{badge}</figcaption></figure>')


def zoom_jogo(rel: str | None, cap: str) -> str:
    if not rel:
        return ""
    size = ""
    if Image and (OUT / rel).exists():
        w, h = Image.open(OUT / rel).size
        size = f' width="{w}" height="{h}"'
    return (f'<figure class="shot"><a class="zoom" href="{rel}" data-cap="{esc(cap)}">'
            f'<img src="{rel}" alt="{esc(cap)}"{size} loading="lazy"></a><figcaption>{esc(cap)}</figcaption></figure>')


def pair(c: dict, key: str, ingame: str | None, name: str) -> str:
    a = zoom(c, key, f"{name}: conceito") if key else ""
    b = zoom_jogo(ingame, f"{name}: no jogo")
    cls = "pair" if a and b else "pair solo"
    return f'<div class="{cls}">{a}{b}</div>'


# ======================================================================================
# Leitura do TypeScript
# ======================================================================================
GRUPOS = {
    "desbotados": ("Desbotados", "shadar", "Shadar-kai",
                   "Shadar-kai que perderam o Véu, o pedaço de sombra que os segurava inteiros. Perderam a cor junto."),
    "sem_volta": ("Sem-Volta", "mudapele", "Mudapeles",
                  "Mudapeles que ficaram presos na forma de fera e não conseguem mais voltar a ser gente."),
    "quebra_juras": ("Quebra-Juras", "feerico", "Feéricos",
                     "Feéricos que vivem de promessas rompidas, numa corte em que a palavra dada vale tudo."),
    "carcereiros": ("Carcereiros", "ventano", "Ventanos",
                    "Ventanos que querem Zéfira acorrentada de novo, custe o que custar."),
    "ocos": ("Ocos", "forjado", "Forjados",
             "Forjados de núcleo apagado, que continuam cumprindo ordens antigas."),
    # os dois seguintes não são dissidentes de um povo
    "procissao": ("Procissão", "", "", "Peregrinos cobertos de gelo que atravessam a neve em silêncio. As lanternas azuis se veem de longe."),
    "mare": ("Tripulação da Maré", "", "", "Marinheiros pálidos, com coral e cracas na pele, que sobem à praia e ao mangue com a maré."),
}
VISUAL = {
    "desbotado_lamina": "Encapuzado, uma lâmina curva em cada mão.",
    "desbotado_lanceiro": "Lança com um estandarte rasgado.",
    "desbotado_pranteadora": "Flutua, com magia escura nas mãos.",
    "sem_volta_fera": "Um lobo grande com máscara de osso.",
    "sem_volta_chifrudo": "O maior do bando: chifres e garras compridas.",
    "sem_volta_espreitador": "Magro, anda curvado e tem cauda.",
    "quebra_jura_trapaceiro": "Asas rasgadas e duas facas.",
    "quebra_jura_arqueiro": "Alto e magro, com um arco de galhos.",
    "quebra_jura_enredadeira": "Arrasta um emaranhado de raízes no lugar das pernas.",
    "carcereiro_corrente": "Correntes com grilhões nas mãos.",
    "carcereiro_escudo": "Usa uma porta de cela como escudo.",
    "carcereiro_diretor": "Elmo alto e uma alabarda em forma de chave.",
    "oco_sentinela": "Construto pequeno com um buraco no peito.",
    "oco_colosso": "Construto enorme que arrasta um martelo.",
    "oco_rastejante": "Anda curvado, apoiado nos braços.",
    "desbotado_manto": "Abre um manto pesado como se fosse um muro.",
    "sem_volta_abutre": "Bico de osso comprido e um papo que incha antes de cuspir.",
    "quebra_jura_casulo": "Pétalas murchas saem das costas e se fecham em volta do corpo.",
    "carcereiro_besteiro": "Capacete de cobre e uma besta pesada que lança grilhões.",
    "oco_catapulta": "Construto curvado com uma catapulta nas costas.",
    "procissao_andarilho": "Magro e descalço, com um machado de gelo em cada mão.",
    "procissao_lanterneiro": "Corcunda, com um cajado e uma lanterna de chama azul.",
    "procissao_carregador": "Enorme, leva uma porta de santuário nas costas.",
    "procissao_guia": "O mais alto, com o rosto coberto de gelo e um sino no cajado.",
    "mare_marujo": "Gorro azul, gancho enferrujado e algas no lugar de uma das mãos.",
    "mare_arpoador": "Magro e curvado, com um barril de arpões nas costas.",
    "mare_casco": "Carrega um pedaço de casco de navio no braço.",
    "mare_capitao": "Casaco longo, perna de pau e uma âncora presa à corrente.",
}
BIOMAS = {
    "dark_forest": "floresta escura", "roofed": "floresta escura", "swamp": "pântano", "pale": "jardim pálido",
    "forest": "florestas", "plains": "planícies", "taiga": "taiga", "jungle": "selva", "savanna": "savana",
    "grove": "bosque nevado", "flower": "floresta florida", "birch": "bétulas", "cherry": "cerejeiras",
    "meadow": "campina", "lush": "biomas exuberantes", "hills": "colinas", "mountain": "montanhas", "peaks": "picos",
    "slopes": "encostas", "windswept": "relevo ventoso", "plateau": "planalto", "desert": "deserto",
    "mesa": "ermos (badlands)", "badlands": "ermos (badlands)", "stony": "terreno rochoso", "gravelly": "terreno de cascalho",
    "snow": "neve", "frozen": "congelados", "ice": "gelo", "cold": "frios", "ocean": "oceano", "river": "rio",
    "beach": "praia", "snowy": "neve", "jagged": "picos recortados", "cold_taiga": "taiga fria", "cold_beach": "praia gelada",
    "stone_beach": "praia de pedra", "stony_shore": "costa rochosa", "mangrove": "mangue", "mushroom_fields": "campos de cogumelos",
}


def biomas_pt(ids) -> str:
    out = []
    for b in ids:
        if b not in BIOMAS:
            _warn(f"bioma sem tradução: {b}")
        nome = BIOMAS.get(b, b)
        if nome not in out:
            out.append(nome)
    return ", ".join(out)


def num(v) -> str:
    return f"{v:g}".replace(".", ",")


def parse_dissidentes() -> tuple[dict, dict, dict]:
    """(inimigos, grupos, regras de bando)."""
    dados = {}
    t = read(SRC / "world" / "dissidentes_dados.ts")
    for mid, corpo in re.findall(r"^  (\w+): \{ (name: .*?) \},$", t, re.M):
        d = {}
        for k, v in re.findall(r"(\w+): (\{[^{}]*\}|\[[^\[\]]*\])", corpo):
            d[k] = json.loads(v)
        corpo = re.sub(r"\w+: (\{[^{}]*\}|\[[^\[\]]*\])", "", corpo)
        for k, v in re.findall(r'(\w+): ("[^"]*"|-?[\d.]+)', corpo):
            d[k] = v.strip('"') if v.startswith('"') else float(v)
        dados[mid] = d
    if not dados:
        _warn("DISSIDENTES não encontrado")

    e = read(SRC / "world" / "enemies.ts")
    grupos = {}
    for m in re.finditer(r'^  (\w+): \{ biomas: \[(.*?)\],(?: menos: \[.*?\],)? quando: "(\w+)", comuns: \[(.*?)\], forte: "(\w+)"(.*?) \},', e, re.M):
        gid, biomas, quando, comuns, forte, papeis = m.groups()
        ids = re.findall(r'"(\w+)"', comuns) + [forte] + re.findall(r'(?:protetor|atirador): "(\w+)"', papeis)
        grupos[gid] = {"biomas": re.findall(r'"(\w+)"', biomas), "quando": quando, "forte": forte,
                       "membros": [i for i in dados if i in ids]}
    if set(grupos) != set(GRUPOS):
        _warn(f"grupos de dissidentes mudaram no código: {sorted(grupos)}")
    soltos = sorted(set(dados) - {i for g in grupos.values() for i in g["membros"]})
    if soltos:
        _warn(f"dissidentes sem bando na wiki: {soltos}")
    regras = {}
    m = need(re.search(r"const n = rand\.int\((\d+), (\d+)\);\s*\n\s*const forte = ", e), "tamanho do bando")
    if m:
        regras = {"min": m.group(1), "max": m.group(2), "forte": round(float(need(re.search(r"const CHANCE_FORTE = ([\d.]+);", e), "chance do forte").group(1)) * 100)}
    return dados, {k: grupos[k] for k in GRUPOS if k in grupos}, regras


def reacao(d: dict) -> tuple[str, str]:
    """(o que ele faz, como reagir)"""
    r, k = num(d["range"]), d["kind"]
    impacto = num(round(d["windup"] + d["attack"] * 0.4, 1))
    rec = num(d["recovery"])
    if k == "aoe":
        faz = f"Golpe em área: acerta todos num raio de {num(d['radius'])} blocos."
        como = "Saia do círculo durante o preparo. Ir para as costas dele não basta."
    elif k == "arco":
        faz = f"Brasa em arco: cai onde você está (de {num(d['tiro']['min'])} a {r} blocos) e explode num raio de {num(d['radius'])}. O chão mostra onde."
        como = "Saia da marca no chão. De perto ele não consegue lançar."
    elif k == "varre":
        faz = f"Varre a frente inteira com o cajado (alcance de {r} blocos)."
        como = "Recue ou esquive no fim do preparo; dar um passo para o lado não basta."
    elif k == "pull":
        faz = f"Puxão: arrasta o jogador mais próximo (até {r} blocos) e bate em seguida."
        como = "Fique fora do alcance ou esquive quando o preparo estiver acabando."
    elif k == "ranged":
        faz = f"Disparo de longe (até {r} blocos) na direção em que você está."
        como = "Ande de lado para sair da linha. Encurte a distância: ele tenta recuar quando você chega perto."
    else:
        faz = f"Golpe de perto (alcance de {r} blocos)."
        como = "Recue um passo ou esquive (agachar + pular) no fim do preparo."
    if d.get("impactos"):
        impacto = num(round(d["windup"] + d["impactos"][0], 1))
        if len(d["impactos"]) > 1:
            faz += f" São {len(d['impactos'])} golpes seguidos."
    if d.get("tiro", {}).get("lento"):
        faz += " Quem é atingido fica lento por um instante."
    if d.get("tiro", {}).get("poca"):
        faz += " No chão sobra uma poça pequena por pouco tempo."
    faz += f" O dano sai cerca de {impacto} s depois do aviso."
    como += f" Depois do golpe ele leva {rec} s para se recompor: é a hora de bater."
    return faz, como


def page_dissidentes(c, dados, grupos, regras, crops) -> str:
    quando = {"noite": "à noite", "dia": "de dia", "sempre": "de dia e de noite"}
    blocos = []
    for gid, g in grupos.items():
        nome, raca, povo, lore = GRUPOS[gid]
        cards = []
        for mid in g["membros"]:
            d = dados[mid]
            turn = f"fam_{mid}" if mid in ALVO_FAMILIA.values() else f"turn_hostil_{gid}_{list(g['membros']).index(mid)}"
            faz, como = reacao(d)
            inv = d.get("investida")
            extra = (f'<p><strong>Investida:</strong> entre {inv["min"]} e {inv["max"]} blocos ele cai de quatro, corre até você e bate em área '
                     f'(dano {inv["dmg"]}). Saia da frente; se ele errar a corrida, fica aberto.</p>') if inv else ""
            seg = d.get("segundo")
            if d.get("guarda"):
                if d["guarda"]["volta"]:
                    extra += ("<p><strong>Guarda:</strong> de tempos em tempos se fecha inteiro e quase não sofre dano, de lado nenhum. "
                              "Insistir gasta a postura dele e abre a guarda; esperar também serve.</p>")
                else:
                    extra += ("<p><strong>Guarda:</strong> de tempos em tempos ergue a proteção, que segura golpe, tiro e magia pela frente e "
                              "cobre quem está logo atrás. Dê a volta, ou insista até quebrar a postura.</p>")
            esp = d.get("especial")
            if esp and esp["kind"] == "onda":
                extra += (f'<p><strong>Toque do sino:</strong> uma onda corre pelo chão num raio de {num(esp["radius"])} blocos (dano {num(esp["dmg"])}). '
                          "Afaste-se quando ele erguer o sino.</p>")
            elif esp and esp["kind"] == "linha":
                extra += (f'<p><strong>Âncora lançada:</strong> sai em linha reta até {num(esp["range"])} blocos (dano {num(esp["dmg"])}) e puxa quem acerta. '
                          "Ande para o lado durante o preparo.</p>")
            if seg and mid in ALVO_FAMILIA.values():
                extra += f'<p><strong>De perto</strong> (até {num(seg["range"])} blocos) ele tem um golpe curto e mais rápido, de dano {num(seg["dmg"])}.</p>'
            elif seg:
                extra += (f'<p><strong>Garras duplas:</strong> de perto (até {num(seg["range"])} blocos), um braço vai para trás e vêm '
                          f'{len(seg["impactos"])} golpes seguidos (dano {num(seg["dmg"])} cada). Se esquivar cedo demais, você leva o segundo.</p>')
            forte = '<span class="badge">o forte do bando</span>' if mid == g["forte"] else ""
            cards.append(f'<article class="card foe"><h3 id="{mid}">{esc(d["name"])}{forte}</h3>'
                         f'{pair(c, turn, crops.get(mid), d["name"])}'
                         f'<p><em>{esc(VISUAL.get(mid, ""))}</em></p>'
                         f'<dl class="stats"><div><dt>Vida</dt><dd>{num(d["vida"])}</dd></div><div><dt>Dano</dt><dd>{num(d["dmg"])}</dd></div>'
                         f'<div><dt>XP</dt><dd>{num(d["xp"])}</dd></div></dl>'
                         f'<p><strong>Ataque:</strong> {faz}</p><p><strong>Como reagir:</strong> {como}</p>{extra}</article>')
        origem = f' <a href="racas.html#{raca}">Povo de origem: {povo}</a>.' if raca else ""
        grupo_img = zoom(c, f"hostil_{gid}_1", f"{nome}: o grupo (conceito)") if raca else ""
        blocos.append(f'<h2 id="{gid}">{nome}</h2><p>{lore}{origem}</p>'
                      f'<p class="where"><strong>Quando:</strong> {quando.get(g["quando"], g["quando"])} · '
                      f'<strong>Onde:</strong> {biomas_pt(g["biomas"])}.</p>'
                      f'{grupo_img}{"".join(cards)}')
    indice = "".join(f'<a href="#{gid}">{GRUPOS[gid][0]}</a>' for gid in grupos)
    total = sum(len(g["membros"]) for g in grupos.values())
    return f"""<h1>Dissidentes</h1>
<p>Cada povo tem gente que se perdeu. Os dissidentes são um bando hostil de <strong>um</strong> povo, com motivo próprio.
Não representam o povo: nos vilarejos, a mesma gente vende, ensina e pede ajuda. Os Herdeiros têm os bandidos
(ver <a href="inimigos.html">Inimigos</a>). Duas famílias à parte não pertencem a povo nenhum: a <a href="#procissao">Procissão</a>,
na neve, e a <a href="#mare">Tripulação da Maré</a>, na costa.</p>
<p>São {len(grupos)} grupos e {total} inimigos. Andam em bandos de {regras.get("min", "?")} a {regras.get("max", "?")}; em
{regras.get("forte", "?")}% dos bandos, um deles é o forte. Aparecem no Overworld, longe de vilarejos, do ponto de partida do mundo e da água.</p>
:::como-ler
<nav class="chips" aria-label="Grupos">{indice}</nav>
{"".join(blocos)}""".replace(":::como-ler", '<div class="callout callout-dica"><p>Todo golpe tem aviso: um brilho e um som no inimigo. '
                                             'Ele só começa o golpe quando você está ao alcance. A esquiva feita bem no começo do impacto é a '
                                             '<a href="combate.html">esquiva perfeita</a>.</p></div>')


# ======================================================================================
# Estruturas
# ======================================================================================
ITENS = {
    "fendas:pena_celeste": "Pena Celeste", "minecraft:diamond": "diamante", "minecraft:gold_ingot": "lingote de ouro",
    "minecraft:iron_ingot": "lingote de ferro", "minecraft:bread": "pão", "minecraft:arrow": "flecha",
    "minecraft:amethyst_shard": "fragmento de ametista", "minecraft:book": "livro", "minecraft:lapis_lazuli": "lápis-lazúli",
    "minecraft:torch": "tocha", "minecraft:emerald": "esmeralda",
}
BLOCOS = {
    "minecraft:powder_snow": "neve fofa", "minecraft:cobweb": "teias", "minecraft:suspicious_sand": "areia suspeita",
    "minecraft:magma": "magma",
}
# estrutura do código -> (chave da arte em art/vilas, chave do concept)
SITIOS = {
    "castelo_ruinas": ("castelo", "estr_castelo_ruinas_1"),
    "forte_bandidos": ("forte", "estr_forte_bandidos_1"),
    "torre_mago": ("torre_mago", "estr_torre_mago_1"),
    "acampamento_bandidos": ("acampamento", "estr_acampamento_bandidos_1"),
    "dungeon_cripta_neve": ("cripta_neve", "estr_cripta_neve_1"),
    "dungeon_templo_selva": ("templo_selva", "estr_templo_selva_1"),
    "dungeon_mina_deserto": ("mina_deserto", "estr_mina_deserto_1"),
    "dungeon_cripta_afundada": ("cripta_afundada", "estr_cripta_afundada_1"),
}


def faixa(expr: str) -> str:
    """"12 + r.int(0, 10)" -> "12–22"; "8" -> "8"."""
    lo = hi = 0
    for a, b in re.findall(r"[rR]\.int\((\d+), (\d+)\)", expr):
        lo, hi = lo + int(a), hi + int(b)
    resto = re.sub(r"[rR]\.int\(\d+, \d+\)", "", expr)
    fixo = sum(int(n) for n in re.findall(r"\d+", resto))
    lo, hi = lo + fixo, hi + fixo
    return f"{lo}" if lo == hi else f"{lo}–{hi}"


def nome_item(i: str) -> str:
    if i not in ITENS:
        _warn(f"item de saque sem tradução: {i}")
    return ITENS.get(i, i)


def lista_saque(corpo: str) -> str:
    partes = []
    p = re.search(r"pergaminhos\(r, (\d+)\)", corpo)
    if p:
        partes.append(f"{p.group(1)} pergaminhos de feitiço ou encantamento")
    partes += [f"{nome_item(i)} ×{faixa(q)}" for i, q in re.findall(r'item\("([\w:]+)", (\d+(?: \+ r\.int\(\d+, \d+\))?|r\.int\(\d+, \d+\))\)', corpo)]
    return "; ".join(partes)


def parse_sitios(mobs: dict) -> dict:
    t = read(SRC / "world" / "castles.ts")
    d = read(SRC / "world" / "dungeons.ts")
    p = read(SRC / "world" / "placement.ts")
    out = {}
    nome_mob = lambda k: mobs.get(k, {}).get("name", k)

    for m in re.finditer(r"^  (\w+): \{\n    arte: .*?^  \},$", t, re.M | re.S):
        sid, sub = m.group(1), m.group(0)
        boss = re.search(r'boss: \{\s*kind: "(\w+)"', sub)
        saque = sub[sub.find("saque:"): sub.find("guarda:")]
        listas = re.findall(r"\[((?:[^\[\]])*item\((?:[^\[\]])*)\]", saque)
        out[sid] = {
            "nome": re.search(r'label: "([^"]+)"', sub).group(1),
            "regiao": re.search(r"regionSize: (\d+)", sub).group(1),
            "evita": re.findall(r'"(\w+)"', re.search(r"biomeAvoid: \[(.*?)\]", sub).group(1)),
            "boss": nome_mob(boss.group(1)) if boss else None,
            "saque": [lista_saque(x) for x in listas],
        }

    regiao_d = need(re.search(r'group: "dungeon_overworld",\s*regionSize: (\d+)', d), "região das masmorras")
    for m in re.finditer(r'^  \{\n    id: "(dungeon_\w+)",.*?^  \},$', d, re.M | re.S):
        sid, sub = m.group(1), m.group(0)
        pref = re.search(r"biomePrefer: \[(.*?)\]", sub)
        out[sid] = {
            "nome": re.search(r'displayName: "([^"]+)"', sub).group(1),
            "regiao": regiao_d.group(1) if regiao_d else "?",
            "prefere": re.findall(r'"(\w+)"', pref.group(1)) if pref else [],
            "boss": nome_mob(re.search(r'miniboss: "(\w+)"', sub).group(1)),
            "salas": [nome_mob(k) for k in re.findall(r'"(\w+)"', re.search(r"mobPool: \[(.*?)\]", sub).group(1))],
            "armadilha": re.search(r'trapBlock: "([\w:]+)"', sub).group(1),
        }
    if set(out) != set(SITIOS):
        _warn(f"estruturas mudaram no código: {sorted(set(out) ^ set(SITIOS))}")

    for sid, s in out.items():
        arte = SITIOS.get(sid, (None,))[0]
        try:
            mk = json.loads((ART / "vilas" / f"{arte}_marcos.json").read_text())
            s["baus"], s["guardas"] = len(mk.get("chests", [])), len(mk.get("guards", []))
        except Exception as e:
            _warn(f"marcos de {arte}: {e}")

    comum = {}
    m = need(re.search(r"DEFAULT_REGION_SIZE = (\d+)", p), "região padrão")
    comum["vila_regiao"] = m.group(1) if m else "?"
    m = need(re.search(r"SPAWN_PROTECT_DIST = (\d+)", p), "proteção do spawn")
    comum["spawn"] = m.group(1) if m else "?"
    m = need(re.search(r"RESPAWN_TICKS = (\d+)", d), "respawn de chefe")
    comum["respawn"] = num(int(m.group(1)) / 24000) if m else "?"
    m = need(re.search(r"const floors = R\.int\((\d+), (\d+)\)", d), "andares")
    comum["andares"] = f"{m.group(1)} a {m.group(2)}" if m else "?"
    m = need(re.search(r"genPath\(R, R\.int\((\d+), (\d+)\)\)", read(SRC / "world" / "arenas.ts")), "salas por andar")
    comum["salas"] = f"{m.group(1)} a {m.group(2)}" if m else "?"
    m = need(re.search(r'roll < ([\d.]+)\).*?roll < ([\d.]+)\)', d, re.S), "recompensa do chefe")
    if m:
        a, b = float(m.group(1)), float(m.group(2))
        comum["premio"] = (f"um prêmio sorteado (arma do Fendas {round(a * 100)}%, Cinza de Guerra {round((b - a) * 100)}% "
                           f"ou pergaminho {round((1 - b) * 100)}%), material de armadura do chefe e a chance de uma arma especial. "
                           "A primeira vitória também pode dar artefato ou varinha")
    m = need(re.search(r'case "tesouro".*?pena_celeste", (\d+ \+ R\.int\(\d+, \d+\)).*?R\.chance\(([\d.]+)\)', d, re.S), "sala do tesouro")
    if m:
        comum["tesouro"] = (f"Pena Celeste ×{faixa(m.group(1))}, um punhado de ferro, ouro ou esmeralda e "
                            f"{round(float(m.group(2)) * 100)}% de chance de um prêmio raro")
    return {"sitios": out, "comum": comum}


def parse_vilas() -> dict:
    t = read(SRC / "world" / "villages.ts")
    nomes = {r.lower().rstrip("s") if r != "SHADAR" else "shadar": n
             for r, n in re.findall(r'^// (HERDEIROS|FEÉRICOS|SHADAR|MUDAPELE|VENTANO|FORJADO) — "([^"]+)"', t, re.M)}
    if "feérico" in nomes:
        nomes["feerico"] = nomes.pop("feérico")
    faltam = [r for r in RACAS if r not in nomes]
    if faltam:
        _warn(f"sem nome de vilarejo no código: {faltam}")
    return nomes


def page_estruturas(c, info, vilas, races, built) -> str:
    comum = info["comum"]
    nome_raca = {r["id"]: r["plural"] for r in races}
    vcards = []
    for rid in RACAS:
        nome = vilas.get(rid, rid)
        vcards.append(f'<article class="card"><h3 id="vila-{rid}">{esc(nome)} <span class="badge">{esc(nome_raca.get(rid, rid))}</span></h3>'
                      f'{pair(c, f"{rid}_village_1", built.get(rid), nome)}</article>')

    def card(sid):
        s = info["sitios"].get(sid)
        if not s:
            return ""
        arte, key = SITIOS[sid]
        linhas = []
        if "prefere" in s:
            linhas.append(f"<li><strong>Bioma preferido:</strong> {biomas_pt(s['prefere'])}</li>")
            linhas.append(f"<li><strong>Nas salas:</strong> {', '.join(s['salas'])}; armadilhas de {BLOCOS.get(s['armadilha'], s['armadilha'])} ou dardos</li>")
        else:
            linhas.append(f"<li><strong>Não aparece em:</strong> {biomas_pt(s['evita'])}</li>")
        linhas.append(f"<li><strong>Raridade:</strong> no máximo um por região de {s['regiao']} × {s['regiao']} blocos"
                      f"{' (um tema de masmorra por região)' if 'prefere' in s else ''}</li>")
        if "baus" in s:
            linhas.append(f"<li><strong>Na superfície:</strong> {s['baus']} {'baú' if s['baus'] == 1 else 'baús'}, "
                          f"{s['guardas']} {'guarda' if s['guardas'] == 1 else 'guardas'}</li>")
        dentro = [f"<li><strong>Chefe:</strong> {s['boss']}</li>" if s.get("boss") else "<li>Sem chefe fixo.</li>"]
        saque = s.get("saque", [])
        if len(saque) == 2:
            dentro.append(f"<li><strong>Baú principal:</strong> {saque[0]}</li><li><strong>Outros baús:</strong> {saque[1]}</li>")
        elif len(saque) == 1:
            dentro.append(f"<li><strong>Baús:</strong> {saque[0]}</li>")
        elif arte == "torre_mago":
            _warn("saque da torre não lido")
        spoiler = (f'<details class="spoiler"><summary>Chefe e saque (clique para revelar)</summary><div class="inner"><ul>{"".join(dentro)}</ul></div></details>')
        return (f'<article class="card"><h3 id="{sid}">{esc(s["nome"])}</h3>{pair(c, key, built.get(arte), s["nome"])}'
                f'<ul>{"".join(linhas)}</ul>{spoiler}</article>')

    grandes = "".join(card(s) for s in SITIOS if not s.startswith("dungeon_"))
    masmorras = "".join(card(s) for s in SITIOS if s.startswith("dungeon_"))
    return f"""<h1>Estruturas</h1>
<p>As construções do Overworld são montadas quando alguém chega perto, em terreno seco e plano o bastante, a mais de
{comum["spawn"]} blocos do ponto de partida do mundo. Cada cartão mostra a arte conceitual e o que o jogo constrói
(render da construção, fora do jogo).</p>
<nav class="chips" aria-label="Seções"><a href="#vilarejos">Vilarejos</a><a href="#castelo-e-cia">Castelo, forte, torre e acampamento</a><a href="#masmorras">Masmorras</a></nav>
<h2 id="vilarejos">Vilarejos</h2>
<p>Há no máximo um vilarejo por região de {comum["vila_regiao"]} × {comum["vila_regiao"]} blocos. No Diário, a página dos Povos
dá pistas com direção e distância.</p>
{"".join(vcards)}
<h2 id="castelo-e-cia">Castelo, forte, torre e acampamento</h2>
{grandes}
<h2 id="masmorras">Masmorras</h2>
<p>A entrada fica à vista, na superfície, e uma escada desce para salas sorteadas: {comum["andares"]} andares, com
{comum["salas"]} salas no caminho principal de cada um, mais salas de tesouro. O chefe espera na última.</p>
<details class="spoiler"><summary>Recompensas (clique para revelar)</summary><div class="inner"><ul>
<li><strong>Sala de tesouro:</strong> {comum.get("tesouro", "?")}.</li>
<li><strong>Ao vencer o chefe, cada jogador que estiver no mundo recebe:</strong> {comum.get("premio", "?")}.</li>
<li>A área pode ser refeita depois de {comum["respawn"]} dias de jogo (vale também para castelo e forte).</li></ul></div></details>
{masmorras}"""


# ======================================================================================
# Galeria
# ======================================================================================
ARQ_NOMES = {"colmeias": "Ilha das Colmeias", "mina": "Mina Flutuante", "ninho": "Ninho Partido"}
AV_NOMES = {
    "av_boss_coracao_raiz_1": "Coração-Raiz (chefe de região)",
    "av_boss_devoradora_das_profundezas_1": "Devoradora das Profundezas (chefe de região)",
    "av_boss_senhor_da_tempestade_1": "Senhor da Tempestade (chefe de região)",
    "av_dungeon_colmeia_masmorra_1": "Colmeia-Masmorra",
    "av_dungeon_naufragio_de_nuvem_1": "Naufrágio de Nuvem",
    "av_dungeon_templo_flutuante_1": "Templo Flutuante",
    "av_dungeon_torre_de_tempestade_1": "Torre de Tempestade",
    "av_region_bosque_de_nuvem_1": "Bosque de Nuvem",
    "av_region_campos_de_pena_1": "Campos de Pena",
    "av_region_colmeias_de_ambar_1": "Colmeias de Âmbar",
    "av_region_mar_de_nuvens_1": "Mar de Nuvens",
    "av_region_picos_de_tempestade_1": "Picos de Tempestade",
    "av_region_ruinas_de_marmore_1": "Ruínas de Mármore",
}
# concept de criatura -> id em MOBS
CONCEITO_MOB = {
    "enemy_bandit_grunt_1": "bandido_raso", "enemy_bandit_archer_1": "bandido_arqueiro", "enemy_bandit_captain_1": "capitao_bandido",
    "enemy_cult_initiate_1": "cultista_iniciado", "enemy_dagger_fanatic_1": "fanatico_adaga", "enemy_cult_cleric_1": "cleriga_corrompida",
    "enemy_shadow_wolf_1": "alcateia_sombra", "enemy_dune_worm_1": "verme_dunas", "enemy_moss_bear_1": "urso_musgo",
    "enemy_ice_guardian_1": "guardiao_gelo", "enemy_jungle_devourer_1": "devorador_selva", "enemy_sieged_king_1": "rei_sitiado",
    "arq_brisante_refinado_1": "brisante", "turn_verme_dunas": "verme_dunas", "turn_espectro_vento": "espectro_vento",
}
FUTURAS = {"cirio": "Círios", "unissono": "Uníssonos", "miriade": "Miríades"}
CATEGORIAS = [
    ("povos", "Povos"), ("vilarejos", "Vilarejos"), ("npcs", "NPCs"), ("inimigos", "Inimigos"),
    ("dissidentes", "Dissidentes"), ("chefes", "Chefes"), ("estruturas", "Estruturas e masmorras"),
    ("arquipelago", "Arquipélago"), ("armas", "Armas"), ("futuras", "Raças futuras"), ("outros", "Outros"),
]


def mob_of(key: str, mobs: dict) -> str | None:
    if key in CONCEITO_MOB:
        return CONCEITO_MOB[key]
    m = re.match(r"arq_(\w+)_1$", key)
    return m.group(1) if m and m.group(1) in mobs else None


def classificar(key: str, mobs, chefes, dados, grupos, races, vilas, info) -> tuple[str, str, str]:
    """(categoria, legenda, selo)"""
    povo = {r["id"]: r["name"] for r in races}
    plural = {r["id"]: r["plural"] for r in races}
    if m := re.match(r"(\w+?)_(lineup|village)_1$", key):
        rid, tipo = m.groups()
        if rid in povo:
            return ("povos", plural[rid], "") if tipo == "lineup" else ("vilarejos", f"{vilas.get(rid, povo[rid])} ({plural[rid]})", "")
        if rid in FUTURAS:
            return "futuras", f"{FUTURAS[rid]}: {'o povo' if tipo == 'lineup' else 'o vilarejo'}", "Em breve"
    if (m := re.match(r"turn_(\w+)_r(\d)$", key)) and m.group(1) in povo and int(m.group(2)) < 6:
        return "npcs", f"{povo[m.group(1)]}: {PAPEIS[int(m.group(2))]} (frente, lado e costas)", ""
    if (m := re.match(r"(turn_)?hostil_(\w+)_(\d)$", key)) and m.group(2) in grupos:
        turn, gid, i = m.groups()
        if not turn:
            return "dissidentes", f"{GRUPOS[gid][0]}: o grupo", ""
        membros = grupos[gid]["membros"]
        if int(i) < len(membros):
            return "dissidentes", f"{dados[membros[int(i)]]['name']} (frente, lado e costas)", ""
    if key.startswith("fam_") and key[4:] in dados:
        return "dissidentes", dados[key[4:]]["name"], ""
    if mid := mob_of(key, mobs):
        if mid in mobs:
            nome = mobs[mid]["name"] + (" (frente, lado e costas)" if key.startswith("turn_") else "")
            return ("chefes" if mid in chefes else "inimigos"), nome, ""
    if m := re.match(r"estr_(\w+)_1$", key):
        for sid, (_, k) in SITIOS.items():
            if k == key and sid in info["sitios"]:
                return "estruturas", info["sitios"][sid]["nome"], ""
    if m := re.match(r"arq_(\w+)_lineup_1$", key):
        if m.group(1) in ARQ_NOMES:
            return "arquipelago", f"Criaturas: {ARQ_NOMES[m.group(1)]}", ""
    if m := re.match(r"(?:turn_)?arma_(\w+?)(?:_[ab])?(?:_1)?$", key):
        return "armas", re.sub(r"^(armas|espada) (\w+)$", r"\1 de \2", m.group(1).replace("_", " ")).replace("maca", "maça").replace("lanca", "lança").replace("runico", "rúnico").capitalize() \
            .replace("Espada de celeste", "Espada Celeste").replace("Lança ventos", "Lança dos Ventos") \
            .replace("Maça aurora", "Maça da Aurora").replace("Machado rúnico", "Machado Rúnico"), ""
    if key in AV_NOMES:
        return ("chefes" if key.startswith("av_boss") else "arquipelago"), AV_NOMES[key], "Em produção"
    _warn(f"concept sem categoria/legenda: {key} (vai para 'Outros')")
    return "outros", key.replace("_", " "), ""


def page_galeria(c, mobs, chefes, dados, grupos, races, vilas, info) -> str:
    grupos_img: dict[str, list] = {k: [] for k, _ in CATEGORIAS}
    ordem = lambda k: (k.startswith("av_"), RACAS.index(k.split("_")[0]) if k.split("_")[0] in RACAS else 99, k)
    for key in sorted(c, key=ordem):
        cat, cap, selo = classificar(key, mobs, chefes, dados, grupos, races, vilas, info)
        grupos_img[cat].append(zoom(c, key, cap, selo))
    ideias = dict(re.findall(r"^- \*\*(Círios|Uníssonos|Miríades):\*\* (.+)$", read(DOCS / "ROADMAP.md"), re.M))
    notas = {
        "arquipelago": "<p>As ilhas com criaturas próprias já estão no jogo. O que tem o selo <strong>Em produção</strong> (regiões e masmorras novas) só existe como arte.</p>",
        "chefes": "<p>Os chefes com o selo <strong>Em produção</strong> ainda não estão no jogo.</p>",
        "futuras": "<p><strong>Em breve.</strong> Estes povos ainda não são jogáveis. O que está aqui é a ideia e a arte.</p><ul>"
                   + "".join(f"<li><strong>{n}:</strong> {esc(t)}</li>" for n, t in ideias.items()) + "</ul>",
    }
    chips, secoes = [], []
    for cat, titulo in CATEGORIAS:
        if not grupos_img[cat]:
            continue
        chips.append(f'<a href="#{cat}">{titulo} <small>{len(grupos_img[cat])}</small></a>')
        selo = ' <span class="status">Em breve</span>' if cat == "futuras" else ""
        secoes.append(f'<h2 id="{cat}">{titulo}{selo}</h2>{notas.get(cat, "")}<div class="gallery">{"".join(grupos_img[cat])}</div>')
    return (f'<h1>Galeria</h1><p>Toda a arte conceitual do Fendas, {len(c)} imagens. Toque numa imagem para ampliar; '
            f'no teclado, as setas passam e Esc fecha. O jogo nem sempre sai igual ao desenho.</p>'
            f'<nav class="chips" aria-label="Categorias">{"".join(chips)}</nav>{"".join(secoes)}')


CSS = """
.shot{margin:0;min-width:0}
.shot a{display:block;border:1px solid var(--border);border-radius:8px;overflow:hidden;background:#0e0e10}
.shot a:hover,.shot a:focus-visible{border-color:var(--gold);outline:none}
a.zoom:focus-visible{box-shadow:0 0 0 3px var(--gold)}
.shot img{display:block;width:100%;height:auto;aspect-ratio:16/9;object-fit:contain}
.shot figcaption{font-family:var(--sans);font-size:.8rem;color:var(--ink-dim);text-align:center;margin-top:.4rem;line-height:1.35}
.gallery{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:1.1rem;margin:1.1rem 0}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:.8rem;margin:.8rem 0;align-items:start}
.pair.solo{grid-template-columns:minmax(0,560px)}
.pair .shot img{aspect-ratio:4/3}
.pair .shot:only-child img{aspect-ratio:16/9}
.chips{display:flex;flex-wrap:wrap;gap:.5rem;margin:1.2rem 0;font-family:var(--sans);font-size:.85rem}
.chips a{border:1px solid var(--border);border-radius:20px;padding:.3rem .9rem;background:var(--panel)}
.chips a:hover{border-color:var(--gold-dim);text-decoration:none}
.chips small{color:var(--ink-dim)}
.status{display:inline-block;border:1px solid var(--gold-dim);color:var(--gold);border-radius:12px;padding:0 .55rem;margin-left:.4rem;
  font-family:var(--sans);font-size:.68rem;letter-spacing:.04em;text-transform:uppercase;vertical-align:middle;white-space:nowrap}
.stats{display:flex;gap:.6rem;margin:.6rem 0;font-family:var(--sans)}
.stats div{border:1px solid var(--border);border-radius:6px;padding:.25rem .8rem;text-align:center;background:#0e0e10}
.stats dt{font-size:.68rem;color:var(--ink-dim);text-transform:uppercase}.stats dd{margin:0;color:var(--gold);font-weight:600}
.scroll{overflow-x:auto;max-width:100%}
main{overflow-wrap:break-word}
h2[id],h3[id]{scroll-margin-top:1rem}
dialog#lightbox{border:none;padding:0;background:transparent;max-width:100vw;max-height:100vh;width:100vw;height:100vh;height:100dvh;color:var(--ink)}
dialog#lightbox::backdrop{background:rgba(5,5,7,.97)}
#lightbox[open]{display:grid;grid-template-rows:auto minmax(0,1fr) auto;gap:.6rem;padding:.8rem;touch-action:pan-y pinch-zoom}
#lightbox img{width:100%;height:100%;object-fit:contain}
#lightbox p{margin:0;text-align:center;font-family:var(--sans);font-size:.9rem}
#lightbox .bar{display:flex;justify-content:center;gap:.6rem}
#lightbox .top{justify-content:flex-end}
#lightbox button{background:var(--panel);color:var(--gold);border:1px solid var(--gold-dim);border-radius:6px;padding:.55rem 1.1rem;
  font-family:var(--sans);font-size:.9rem;cursor:pointer;min-width:44px;min-height:44px}
#menu-btn{display:none}
@media (max-width:900px){
  #menu-btn{display:block;width:100%;padding:.55rem;background:var(--panel);color:var(--gold);border:1px solid var(--border);
    border-radius:5px;font-family:var(--serif);font-size:1rem;cursor:pointer;margin-top:.4rem;min-height:44px}
  .js .sidebar nav{display:none}.js .sidebar nav.open{display:grid;grid-template-columns:1fr 1fr}
  .sidebar .ver{margin-bottom:.4rem}#search{margin:.6rem 0 0}
  .grid{grid-template-columns:minmax(0,1fr)}
}
@media (max-width:600px){
  .pair{grid-template-columns:minmax(0,1fr)}
  .gallery{grid-template-columns:minmax(0,1fr)}
  .card{padding:.9rem}
  .boss-card{padding:1rem}
}
"""

JS = """
(function(){
  var btn=document.getElementById('menu-btn'), nav=document.querySelector('.sidebar nav');
  if(btn) btn.addEventListener('click',function(){var o=nav.classList.toggle('open');btn.setAttribute('aria-expanded',o);});
  var links=[].slice.call(document.querySelectorAll('a.zoom'));
  if(!links.length || !window.HTMLDialogElement) return;
  var d=document.createElement('dialog'); d.id='lightbox'; d.setAttribute('aria-label','Imagem ampliada');
  d.innerHTML='<div class="bar top"><button type="button" data-a="x" aria-label="Fechar">✕ Fechar</button></div><img alt="">'
    +'<div><p aria-live="polite"></p><div class="bar"><button type="button" data-a="-1" aria-label="Imagem anterior">‹ Anterior</button>'
    +'<button type="button" data-a="1" aria-label="Próxima imagem">Próxima ›</button></div></div>';
  document.body.appendChild(d);
  var img=d.querySelector('img'), cap=d.querySelector('p'), cur=0;
  function show(i){cur=(i+links.length)%links.length;var a=links[cur];img.src=a.href;img.alt=a.dataset.cap;
    cap.textContent=a.dataset.cap+' ('+(cur+1)+' de '+links.length+')';}
  links.forEach(function(a,i){a.addEventListener('click',function(e){e.preventDefault();show(i);d.showModal();});});
  d.addEventListener('click',function(e){var b=e.target.closest('button');
    if(b){if(b.dataset.a==='x')d.close();else show(cur+Number(b.dataset.a));} else if(e.target===d||e.target===img)d.close();});
  d.addEventListener('keydown',function(e){if(e.key==='ArrowRight')show(cur+1);if(e.key==='ArrowLeft')show(cur-1);});
  d.addEventListener('close',function(){links[cur].focus();});
  var x=null;
  d.addEventListener('touchstart',function(e){x=e.touches.length===1?e.touches[0].clientX:null;},{passive:true});
  d.addEventListener('touchend',function(e){if(x===null)return;var dx=e.changedTouches[0].clientX-x;x=null;
    if(Math.abs(dx)>60)show(cur+(dx<0?1:-1));},{passive:true});
})();
"""


def init(warn):
    global _warn
    _warn = warn
