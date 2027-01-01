#!/usr/bin/env python3
"""
build_wiki.py — gerador estático da Wiki Fendas (pt-BR).

Lê as fontes de verdade do mod (addon/src, addon/BP, addon/RP, docs/) e gera um
site estático em site/public/, com tema "souls-like" escuro. Usa apenas a
biblioteca padrão do Python 3 + Pillow (PIL) para imagens.

Rodar:  python3 site/build_wiki.py   (a partir da raiz do repo, ou de qualquer lugar)
"""
from __future__ import annotations
import json, os, re, sys, html, shutil, unicodedata, warnings
from pathlib import Path

try:
    from PIL import Image
    HAVE_PIL = True
except Exception:
    HAVE_PIL = False

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wiki_arte as arte
import versao_011
import versao_012, versao_013, versao_014, versao_015, versoes_comum, historia
import wiki_jogo as jogo

# --------------------------------------------------------------------------------------
# Caminhos
# --------------------------------------------------------------------------------------
SITE_DIR = Path(__file__).resolve().parent
REPO = SITE_DIR.parent
ADDON = REPO / "addon"
DOCS = REPO / "docs"
OUT = SITE_DIR / "public"
ASSETS_SRC = SITE_DIR / "assets"          # imagens pré-renderizadas commitadas (fallback)
CONTENT = SITE_DIR / "content"

WARNINGS: list[str] = []


def warn(msg: str):
    WARNINGS.append(msg)
    print(f"[aviso] {msg}", file=sys.stderr)


def read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except Exception as e:
        warn(f"não consegui ler {path}: {e}")
        return None


arte.init(warn)
jogo.init(warn)


# --------------------------------------------------------------------------------------
# Mini-parser de "objetos" estilo TS/JS: dado um texto e um nome de array/record,
# devolve os blocos top-level balanceados por chaves, tolerando aninhamento.
# Não é um parser de TS de verdade — é regex + contagem de chaves "o suficiente"
# para estes arquivos bem formatados do mod.
# --------------------------------------------------------------------------------------

def find_block(text: str, marker_regex: str) -> str | None:
    """Acha `export const X = [` ou `= {` via regex e devolve o conteúdo balanceado."""
    m = re.search(marker_regex, text)
    if not m:
        return None
    start = m.end() - 1  # posição do '[' ou '{' de abertura
    opener = text[start]
    closer = "]" if opener == "[" else "}"
    depth = 0
    i = start
    in_str = None
    while i < len(text):
        c = text[i]
        if in_str:
            if c == "\\":
                i += 2
                continue
            if c == in_str:
                in_str = None
        elif c in "\"'`":
            in_str = c
        elif c == opener:
            depth += 1
        elif c == closer:
            depth -= 1
            if depth == 0:
                return text[start + 1 : i]
        i += 1
    return None


def split_top_objects(block: str) -> list[str]:
    """Divide um bloco (conteúdo de array ou record) em entradas top-level `{ ... }`."""
    out = []
    depth = 0
    start = None
    in_str = None
    i = 0
    while i < len(block):
        c = block[i]
        if in_str:
            if c == "\\":
                i += 2
                continue
            if c == in_str:
                in_str = None
        elif c in "\"'`":
            in_str = c
        elif c == "{":
            if depth == 0:
                start = i
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0 and start is not None:
                out.append(block[start : i + 1])
                start = None
        i += 1
    return out


def split_keyed_objects(block: str) -> list[tuple[str | None, str]]:
    """Como split_top_objects, mas também devolve a chave (`chave: { ... }`) que precede cada bloco,
    tolerando objetos aninhados (ex.: `sc: {...}` dentro do valor) sem confundi-los com entradas top-level."""
    out = []
    depth = 0
    start = None
    in_str = None
    key = None
    i = 0
    n = len(block)
    while i < n:
        c = block[i]
        if in_str:
            if c == "\\":
                i += 2
                continue
            if c == in_str:
                in_str = None
        elif c in "\"'`":
            in_str = c
        elif c == "{":
            if depth == 0:
                start = i
                j = i - 1
                while j >= 0 and block[j] in " \t\n\r":
                    j -= 1
                if j >= 0 and block[j] == ":":
                    j -= 1
                    while j >= 0 and block[j] in " \t\n\r":
                        j -= 1
                    end_key = j + 1
                    if j >= 0 and block[j] == '"':
                        j -= 1
                        k2 = j
                        j -= 1
                        while j >= 0 and block[j] != '"':
                            j -= 1
                        key = block[j + 1 : k2 + 1]
                    else:
                        while j >= 0 and (block[j].isalnum() or block[j] == "_" or block[j] == ":" or block[j] == "."):
                            j -= 1
                        key = block[j + 1 : end_key]
                else:
                    key = None
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0 and start is not None:
                out.append((key, block[start : i + 1]))
                start = None
        i += 1
    return out


def qstr(pattern_field: str, obj: str, default=None):
    m = re.search(pattern_field + r'\s*:\s*"((?:[^"\\]|\\.)*)"', obj)
    if m:
        return m.group(1).replace('\\"', '"')
    return default


def qnum(pattern_field: str, obj: str, default=None):
    m = re.search(pattern_field + r"\s*:\s*(-?\d+(?:\.\d+)?)", obj)
    if m:
        return float(m.group(1)) if "." in m.group(1) else int(m.group(1))
    return default


def strarr(pattern_field: str, obj: str) -> list[str]:
    m = re.search(pattern_field + r"\s*:\s*\[(.*?)\]", obj, re.S)
    if not m:
        return []
    return re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(1))


def obj_field(pattern_field: str, obj: str) -> str | None:
    """Pega um sub-objeto `{...}` aninhado para um campo (ex.: attrs: { ... })."""
    m = re.search(pattern_field + r"\s*:\s*\{", obj)
    if not m:
        return None
    sub = find_block(obj[m.start():], pattern_field + r"\s*:\s*(\{)")
    return sub


def kv_numbers(block: str) -> dict:
    """Para blocos tipo `{ for: 7, des: 2 }` -> {"for":7,"des":2}"""
    if not block:
        return {}
    return {k: (float(v) if "." in v else int(v)) for k, v in re.findall(r'(\w+)\s*:\s*(-?\d+(?:\.\d+)?)', block)}


def kv_letters(block: str) -> dict:
    """Para `{ for: "C", des: "C" }` -> {"for":"C","des":"C"}"""
    if not block:
        return {}
    return dict(re.findall(r'(\w+)\s*:\s*"([^"]+)"', block))


ATTR_NAMES = jogo.ATTR  # os nomes do próprio jogo (core/data.ts)
SCHOOL_NAMES = {"tecnica": "Técnica", "feitico": "Feitiço", "milagre": "Milagre", "encantamento": "Encantamento", "racial": "Racial"}


# --------------------------------------------------------------------------------------
# Versão do mod
# --------------------------------------------------------------------------------------

def get_version() -> str:
    t = read(ADDON / "scripts" / "gen_assets.py") or ""
    m = re.search(r"VERSION\s*=\s*\[(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\]", t)
    if m:
        return f"{m.group(1)}.{m.group(2)}.{m.group(3)}"
    warn("não consegui ler VERSION de gen_assets.py")
    return "?"


# --------------------------------------------------------------------------------------
# Itens (addon/BP/items/*.json + ícones)
# --------------------------------------------------------------------------------------

def parse_items():
    items = []
    items_dir = ADDON / "BP" / "items"
    if not items_dir.is_dir():
        warn("addon/BP/items não encontrado")
        return items
    for f in sorted(items_dir.glob("*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            mi = d["minecraft:item"]
            ident = mi["description"]["identifier"]
            comps = mi.get("components", {})
            name = comps.get("minecraft:display_name", {}).get("value", ident.split(":")[-1])
            stack = comps.get("minecraft:max_stack_size", 64)
            icon_key = comps.get("minecraft:icon")
            if isinstance(icon_key, dict):
                icon_key = icon_key.get("texture")
            items.append({"id": ident, "name": name, "stack": stack, "icon_key": icon_key, "file": f.stem})
        except Exception as e:
            warn(f"item {f.name}: falha ao parsear ({e})")
    return items


def build_item_icons(items: list[dict]):
    """Faz upscale nearest-neighbor 16->64 dos ícones de item para site/assets/icons/."""
    icons_src = ADDON / "RP" / "textures" / "items"
    out_dir = OUT / "assets" / "icons"
    out_dir.mkdir(parents=True, exist_ok=True)
    for it in items:
        src = icons_src / f"{it['file']}.png"
        if not src.exists():
            warn(f"ícone ausente para item {it['id']}: {src.name}")
            it["icon_rel"] = None
            continue
        dst = out_dir / f"{it['file']}.png"
        if HAVE_PIL:
            try:
                im = Image.open(src).convert("RGBA")
                im = im.resize((im.width * 4, im.height * 4), Image.NEAREST)
                im.save(dst)
            except Exception as e:
                warn(f"falha ao converter ícone {it['id']}: {e}")
                shutil.copy(src, dst)
        else:
            shutil.copy(src, dst)
        it["icon_rel"] = f"assets/icons/{it['file']}.png"


# --------------------------------------------------------------------------------------
# Armas e catalisadores (addon/src/build/scaling.ts)
# --------------------------------------------------------------------------------------

def parse_weapons_catalysts():
    t = read(ADDON / "src" / "build" / "scaling.ts") or ""
    weapons, catalysts = [], []
    block = find_block(t, r"CUSTOM_WEAPONS\s*:\s*Record<string,\s*\{[^}]*\}>\s*=\s*(\{)")
    if block:
        for ident, sub in split_keyed_objects(block):
            if not ident:
                continue
            name = qstr("name", sub, ident)
            kind = qstr("kind", sub, "")
            sc = kv_letters(obj_field("sc", sub) or "")
            weapons.append({"id": ident, "name": name, "kind": kind, "sc": sc})
    else:
        warn("CUSTOM_WEAPONS não encontrado em scaling.ts")

    cblock = find_block(t, r"CATALYSTS\s*:\s*Record<string,\s*Catalyst>\s*=\s*(\{)")
    if cblock:
        for sub in split_top_objects(cblock):
            ident = qstr("id", sub)
            name = qstr("name", sub, ident)
            kind = qstr("kind", sub, "")
            sc = kv_letters(obj_field("sc", sub) or "")
            cost = qnum("costMult", sub)
            catalysts.append({"id": ident, "name": name, "kind": kind, "sc": sc, "costMult": cost})
    else:
        warn("CATALYSTS não encontrado em scaling.ts")

    # tabela base de armas genéricas (WEAPON_SCALING)
    wblock = find_block(t, r"WEAPON_SCALING\s*:\s*Record<string,\s*\{[^}]*\}>\s*=\s*(\{)")
    base_weapons = []
    if wblock:
        for kind, sub in split_keyed_objects(wblock):
            if not kind:
                continue
            name = qstr("name", sub, kind)
            sc = kv_letters(obj_field("sc", sub) or "")
            base_weapons.append({"kind": kind, "name": name, "sc": sc})
    return weapons, catalysts, base_weapons


# --------------------------------------------------------------------------------------
# Habilidades/Memória (addon/src/build/memory.ts SKILLS + abilities.ts def())
# --------------------------------------------------------------------------------------

def parse_abilities_names():
    t = "\n".join(read(ADDON / "src" / "classes" / f) or "" for f in ("abilities.ts", "cinzas.ts", "cinzas2.ts", "cinzas3.ts", "cinzas4.ts", "../magia/elementos.ts"))
    out = {}
    for m in re.finditer(r"def\(\{(.*?)\n\}\);?", t, re.S):
        sub = m.group(1)
        ident = qstr("id", sub)
        if not ident:
            continue
        out[ident] = {
            "name": qstr("name", sub, ident),
            "desc": qstr("desc", sub, ""),
            "mp": qnum("mp", sub),
            "st": qnum("st", sub),
            "cd": qnum("cd", sub),
            "racial": "racial: true" in sub,
        }
    if not out:
        warn("nenhuma habilidade extraída de abilities.ts (regex def({...}) falhou)")
    return out


def parse_skills():
    t = read(ADDON / "src" / "build" / "memory.ts") or ""
    names = parse_abilities_names()
    block = find_block(t, r"SKILLS\s*:\s*Record<string,\s*SkillMeta>\s*=\s*(\{)")
    skills = []
    if block:
        for ident, sub in split_keyed_objects(block):
            if not ident:
                continue
            school = qstr("school", sub, "")
            req = kv_numbers(obj_field("req", sub) or "")
            weapon = qstr("weapon", sub)
            base = qnum("base", sub, 0)
            art = "art: true" in sub
            meta = names.get(ident, {})
            skills.append({
                "id": ident, "school": school, "req": req, "weapon": weapon, "base": base, "art": art,
                "name": meta.get("name", ident), "desc": meta.get("desc", ""),
                "mp": meta.get("mp"), "st": meta.get("st"), "cd": meta.get("cd"),
            })
    else:
        warn("SKILLS não encontrado em memory.ts")

    origin_skill = {}
    osb = find_block(t, r"ORIGIN_SKILL\s*:\s*Record<string,\s*string>\s*=\s*(\{)")
    if osb:
        origin_skill = dict(re.findall(r'(\w+)\s*:\s*"(\w+)"', osb))

    origin_kit = {}
    okb = find_block(t, r"ORIGIN_KIT\s*:\s*Record<string,\s*string\[\]>\s*=\s*(\{)")
    if okb:
        for m in re.finditer(r'(\w+)\s*:\s*\[(.*?)\]', okb, re.S):
            origin_kit[m.group(1)] = re.findall(r'"([\w:]+)"', m.group(2))
    return skills, origin_skill, origin_kit, names


# --------------------------------------------------------------------------------------
# Origens / classes (addon/src/classes/defs.ts)
# --------------------------------------------------------------------------------------

def parse_origins(origin_skill, origin_kit, ability_names):
    t = read(ADDON / "src" / "classes" / "defs.ts") or ""
    block = find_block(t, r"CLASSES\s*:\s*ClassDef\[\]\s*=\s*(\[)")
    origins = []
    if not block:
        warn("CLASSES não encontrado em classes/defs.ts")
        return origins
    for sub in split_top_objects(block):
        ident = qstr("id", sub)
        if not ident:
            continue
        name = qstr("name", sub, ident)
        role = qstr("role", sub, "")
        fantasy = qstr("fantasy", sub, "")
        magic = "magic: true" in sub
        attrs = kv_numbers(obj_field("attrs", sub) or "")
        passive = qstr("passive", sub, "")
        abilities_m = re.search(r"abilities\s*:\s*\[(.*?)\]", sub, re.S)
        ability_ids = re.findall(r'"(\w+)"', abilities_m.group(1)) if abilities_m else []
        origins.append({
            "id": ident, "name": name, "role": role, "fantasy": fantasy, "magic": magic,
            "attrs": attrs, "passive": passive,
            "abilities": [{"id": a, "name": ability_names.get(a, {}).get("name", a), "desc": ability_names.get(a, {}).get("desc", "")} for a in ability_ids],
            "starting_skill": origin_skill.get(ident),
            "kit": origin_kit.get(ident, []),
        })
    return origins


# --------------------------------------------------------------------------------------
# Raças (addon/src/races/defs.ts)
# --------------------------------------------------------------------------------------

def parse_races():
    t = read(ADDON / "src" / "races" / "defs.ts") or ""
    block = find_block(t, r"RACES\s*:\s*RaceDef\[\]\s*=\s*(\[)")
    races = []
    if not block:
        warn("RACES não encontrado em races/defs.ts")
        return races
    for sub in split_top_objects(block):
        ident = qstr("id", sub)
        if not ident:
            continue
        name = qstr("name", sub, ident)
        plural = qstr("plural", sub, name)
        color = qstr("color", sub, "")
        tagline = qstr("tagline", sub, "")
        lore = qstr("lore", sub, "")
        attrs = kv_numbers(obj_field("attrs", sub) or "")
        traits_m = re.search(r"traits\s*:\s*\[(.*?)\]\s*,\s*\n\s*ability", sub, re.S)
        traits = []
        if traits_m:
            traits = [list(p) for p in re.findall(r'\[\s*"((?:[^"\\]|\\.)*)"\s*,\s*"((?:[^"\\]|\\.)*)"\s*\]', traits_m.group(1))]
        ability = qstr("ability", sub, "")
        home = qstr("home", sub, "")
        speech = qstr("speech", sub, "")
        shop_block = obj_field("shop", sub) if False else None
        shop_m = re.search(r"shop\s*:\s*\[(.*)\]\s*,?\s*\}\s*,?\s*$", sub, re.S)
        shop = []
        if shop_m:
            for so in split_top_objects("[" + shop_m.group(1) + "]"):
                shop.append({
                    "name": qstr("name", so, ""),
                    "item": qstr("item", so, ""),
                    "amount": qnum("amount", so, 1),
                    "price": qnum("price", so, 0),
                    "rep": qnum("rep", so),
                })
        races.append({
            "id": ident, "name": name, "plural": plural, "color": color, "tagline": tagline,
            "lore": lore, "attrs": attrs, "traits": traits, "ability": ability, "home": home,
            "speech": speech, "shop": shop,
        })
    return races


# --------------------------------------------------------------------------------------
# Inimigos (addon/src/realm/mobs.ts MOBS)
# --------------------------------------------------------------------------------------

def parse_mobs():
    t = read(ADDON / "src" / "realm" / "mobs.ts") or ""
    block = find_block(t, r"MOBS\s*:\s*Record<string,\s*MobKind>\s*=\s*(\{)")
    mobs = []
    if not block:
        warn("MOBS não encontrado em realm/mobs.ts")
        return mobs
    for m in re.finditer(r'(\w+)\s*:\s*(\{(?:[^{}]|\{[^{}]*\})*\})', block):
        ident, sub = m.group(1), m.group(2)
        name = qstr("name", sub, ident)
        etype = qstr("type", sub, "")
        hpmul = qnum("hpmul", sub, 1)
        dmgmul = qnum("dmgmul", sub, 1)
        postmax = qnum("postmax", sub)
        xp = qnum("xp", sub, 0)
        drops = []
        dm = re.search(r"drops\s*:\s*\[(.*?)\]\s*,?\s*\}\s*$", sub, re.S)
        if dm:
            for d in re.findall(r'\[\s*"([\w:]+)"\s*,\s*([\d.]+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\]', dm.group(1)):
                drops.append({"item": d[0], "chance": float(d[1]), "min": int(d[2]), "max": int(d[3])})
        mobs.append({"id": ident, "name": name, "type": etype, "hpmul": hpmul, "dmgmul": dmgmul, "postmax": postmax, "xp": xp, "drops": drops})
    # penas dos inimigos do mundo comum: tabela à parte, somada em código
    penas = re.search(r"PENAS_DO_MUNDO[^=]*= \{(.*?)\n\};", t, re.S)
    if not penas:
        warn("PENAS_DO_MUNDO não encontrado em realm/mobs.ts")
    por = {i: (float(c), int(a), int(b)) for i, c, a, b in re.findall(r"(\w+): \[([\d.]+), (\d+), (\d+)\]", penas.group(1) if penas else "")}
    for m in mobs:
        if m["id"] in por:
            c, a, b = por[m["id"]]
            m["drops"].append({"item": "fendas:pena_celeste", "chance": c, "min": a, "max": b})
    return mobs


# --------------------------------------------------------------------------------------
# Markdown -> HTML (conversor simples, feito à mão)
# --------------------------------------------------------------------------------------

def md_inline(s: str) -> str:
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', s)
    return s


def juntar_linhas(md: str) -> list[str]:
    """Quebra simples de linha continua o parágrafo, item, citação ou figcaption anterior (como no Markdown)."""
    out: list[str] = []
    cod = False
    especial = re.compile(r"^\s*(#{1,4}\s|[-*]\s+|\d+\.\s+|\||```|:::|-{3,}\s*$|</?[a-zA-Z])")
    for ln in md.replace("\r\n", "\n").split("\n"):
        ant = out[-1] if out else ""
        if ln.strip().startswith("```"):
            cod = not cod
        elif not cod and ln.strip() and ant.strip():
            aberto = ant.lstrip().startswith("<figcaption") and "</figcaption>" not in ant
            fechado = re.match(r"^\s*(#{1,4}\s|\||```|:::|-{3,}\s*$|</?[a-zA-Z])", ant)
            if aberto or (ln.startswith(">") and ant.startswith(">") and ln.strip("> ")):
                out[-1] = ant.rstrip() + " " + ln.lstrip("> ").strip()
                continue
            if not especial.match(ln) and not ln.startswith(">") and not fechado:
                out[-1] = ant.rstrip() + " " + ln.strip()
                continue
        out.append(ln)
    return out


def md_to_html(md: str) -> str:
    lines = juntar_linhas(md)
    out = []
    in_ul = in_ol = in_code = in_quote = False
    in_table = False

    def close_lists():
        nonlocal in_ul, in_ol
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False

    def close_quote():
        nonlocal in_quote
        if in_quote:
            out.append("</blockquote>")
            in_quote = False

    i = 0
    in_callout = False
    while i < len(lines):
        line = lines[i]
        if in_table and not line.startswith("|"):
            out.append("</table>")
            in_table = False
        callout_m = re.match(r"^:::(dica|aviso|perigo)\s*$", line.strip())
        if callout_m and not in_callout:
            close_lists(); close_quote()
            out.append(f'<div class="callout callout-{callout_m.group(1)}">')
            in_callout = True
            i += 1
            continue
        if in_callout and line.strip() == ":::":
            close_lists(); close_quote()
            out.append("</div>")
            in_callout = False
            i += 1
            continue
        if line.strip().startswith("```"):
            close_lists(); close_quote()
            if not in_code:
                out.append("<pre><code>")
                in_code = True
            else:
                out.append("</code></pre>")
                in_code = False
            i += 1
            continue
        if in_code:
            out.append(html.escape(line))
            i += 1
            continue
        if not line.strip():
            close_lists(); close_quote()
            i += 1
            continue
        h = re.match(r"^(#{1,4})\s+(.*)$", line)
        if h:
            close_lists(); close_quote()
            lvl = len(h.group(1))
            text = h.group(2).strip()
            selo_m = re.search(r'\s*<span class="status">[^<]*</span>$', text)  # selo "Em produção" no título
            selo = selo_m.group(0) if selo_m else ""
            text = text[: selo_m.start()] if selo_m else text
            slug = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()).strip("-")
            out.append(f'<h{lvl} id="{slug}">{md_inline(text)}{selo}</h{lvl}>')
            i += 1
            continue
        if line.startswith(">"):
            if not in_quote:
                out.append("<blockquote>")
                in_quote = True
            out.append(f"<p>{md_inline(line.lstrip('> ').strip())}</p>")
            i += 1
            continue
        close_quote()
        if re.match(r"^\s*[-*]\s+", line):
            if not in_ul:
                close_lists()
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{md_inline(re.sub(r'^\s*[-*]\s+', '', line))}</li>")
            i += 1
            continue
        if re.match(r"^\s*\d+\.\s+", line):
            if not in_ol:
                close_lists()
                out.append("<ol>")
                in_ol = True
            out.append(f"<li>{md_inline(re.sub(r'^\s*\d+\.\s+', '', line))}</li>")
            i += 1
            continue
        if line.startswith("|"):
            if not in_table:
                out.append('<table class="md-table">')
                in_table = True
            cells = [c.strip() for c in line.strip("|").split("|")]
            if all(re.match(r"^:?-+:?$", c) for c in cells):
                i += 1
                continue
            tag = "th" if i == 0 or (i > 0 and not lines[i-1].startswith("|")) else "td"
            out.append("<tr>" + "".join(f"<{tag}>{md_inline(c)}</{tag}>" for c in cells) + "</tr>")
            i += 1
            continue
        else:
            if in_table:
                out.append("</table>")
                in_table = False
        close_lists()
        if re.match(r"^-{3,}$", line.strip()):
            close_lists(); close_quote()
            out.append("<hr>")
            i += 1
            continue
        if re.match(r"^\s*</?[a-zA-Z]", line):
            # linha de HTML cru (ex.: <details>, <summary>, <div>) — repassa sem escapar
            out.append(line)
            i += 1
            continue
        out.append(f"<p>{md_inline(line.strip())}</p>")
        i += 1
    close_lists(); close_quote()
    if in_table:
        out.append("</table>")
    return "\n".join(out)


# --------------------------------------------------------------------------------------
# Renderização de imagens (ícones já tratados acima; raças/criaturas via render_geo.py)
# --------------------------------------------------------------------------------------

def crop_front_view(sheet_path: Path, dst_path: Path):
    """render_geo.py gera uma folha de 4 ângulos lado a lado; recorta a 1ª coluna (3/4 frontal)."""
    if not HAVE_PIL:
        shutil.copy(sheet_path, dst_path)
        return
    im = Image.open(sheet_path)
    w, h = im.size
    col_w = w // 4
    crop = im.crop((0, 0, col_w, h))
    crop.save(dst_path)


def try_render_geo(geo: Path, tex: Path, dst_sheet: Path) -> bool:
    if not (geo.exists() and tex.exists()):
        return False
    try:
        sys.path.insert(0, str(ADDON / "scripts"))
        import importlib
        rg = importlib.import_module("render_geo")
        rg.render(str(geo), str(tex), str(dst_sheet))
        return dst_sheet.exists()
    except Exception as e:
        warn(f"render_geo falhou para {geo.name}: {e}")
        return False


def build_mob_renders(mobs: list[dict]):
    out_dir = OUT / "assets" / "renders"
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_dir = ASSETS_SRC / "renders"
    cache_dir.mkdir(parents=True, exist_ok=True)
    for m in mobs:
        etype = m["type"]
        if not etype.startswith("fendas:"):
            m["render"] = None
            continue
        base = etype.split(":")[-1]
        name = f"mob_{base}"
        dst = out_dir / f"{name}.png"
        cached = cache_dir / f"{name}.png"
        if cached.exists():
            shutil.copy(cached, dst)
            m["render"] = f"assets/renders/{name}.png"
            continue
        geo = ADDON / "RP" / "models" / "entity" / f"{base}.geo.json"
        tex = ADDON / "RP" / "textures" / "entity" / f"{base}.png"
        sheet = out_dir / f"{name}_sheet.png"
        if try_render_geo(geo, tex, sheet):
            crop_front_view(sheet, dst)
            sheet.unlink(missing_ok=True)
            shutil.copy(dst, cached)
            m["render"] = f"assets/renders/{name}.png"
        else:
            m["render"] = None


NPC_ROLES = [("mercador", "Mercador"), ("mestre", "Mestre de Habilidades"), ("missoes", "Doador de Missões"),
             ("morador_a", "Morador A"), ("morador_b", "Morador B"), ("guarda", "Guarda")]


def build_npc_portraits(races: list[dict]) -> dict:
    """Copia os retratos 3/4 pré-renderizados (site/assets/renders/npc_<raça>_<papel>.webp) para o build.
    Gerados por um script de render fora do addon (não altera addon/RP)."""
    out_dir = OUT / "assets" / "renders"
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_dir = ASSETS_SRC / "renders"
    result = {}
    for r in races:
        items = []
        for role, label in NPC_ROLES:
            name = f"npc_{r['id']}_{role}"
            cached = cache_dir / f"{name}.webp"
            if cached.exists():
                shutil.copy(cached, out_dir / f"{name}.webp")
                items.append((role, label, f"assets/renders/{name}.webp"))
            else:
                warn(f"sem retrato de NPC para {r['id']}/{role}")
        result[r["id"]] = items
    return result


BOSS_IDS = ["rei_sitiado", "capitao_bandido", "cleriga_corrompida", "guardiao_gelo",
            "devorador_selva", "irma_hag", "irma_triste", "irma_majestosa", "experimento", "reitor", "ator",
            "matriarca_ninho", "vagoneta_devoradora", "rainha_mel_cristal"]
# formas de uma luta que não ganham cartão próprio (seria contar o que acontece nela)
SEM_CARTAO = {"irma_hag_brejo"}

# (arquivo de origem em docs/concept, regex do cabeçalho "### N. Nome")
BOSS_SOURCE = {
    "capitao_bandido": ("inimigos.md", r"###\s*3\.\s*Capit[aã]o Bandido"),
    "cleriga_corrompida": ("inimigos.md", r"###\s*6\.\s*Cl[ée]riga Corrompida"),
    "guardiao_gelo": ("inimigos.md", r"###\s*10\.\s*Guardi[aã]o de Gelo"),
    "devorador_selva": ("inimigos.md", r"###\s*11\.\s*Devorador da Selva"),
    "rei_sitiado": ("inimigos.md", r"###\s*12\.\s*O Rei Sitiado"),
    "matriarca_ninho": ("bestiario_arquipelago.md", r"###\s*3\.\s*Matriarca do Ninho"),
    "vagoneta_devoradora": ("bestiario_arquipelago.md", r"###\s*7\.\s*Vagoneta Devoradora"),
    "rainha_mel_cristal": ("bestiario_arquipelago.md", r"###\s*10\.\s*Rainha de Mel-Cristal"),
}


def extract_section(md: str, heading_pattern: str) -> str:
    m = re.search(heading_pattern, md)
    if not m:
        return ""
    rest = md[m.end():]
    nxt = re.search(r"\n#{1,3}\s", rest)
    body = rest[: nxt.start()] if nxt else rest
    return body.strip()


def build_boss_renders(mobs: list[dict]) -> dict:
    """Copia os renders Blockbench (3/4, iluminados, fundo removido) dos 8 chefes."""
    out_dir = OUT / "assets" / "renders"
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_dir = ASSETS_SRC / "renders"
    renders = {}
    lore = {}
    for bid in BOSS_IDS:
        cached = cache_dir / f"boss_{bid}.webp"
        if cached.exists():
            shutil.copy(cached, out_dir / f"boss_{bid}.webp")
            renders[bid] = f"assets/renders/boss_{bid}.webp"
        else:
            warn(f"sem render de chefe para {bid}")
        src_name, pat = BOSS_SOURCE.get(bid, (None, None))
        if src_name:
            md = read(DOCS / "concept" / src_name) or ""
            lore[bid] = extract_section(md, pat)
    return renders, lore


# --------------------------------------------------------------------------------------
# Layout HTML
# --------------------------------------------------------------------------------------

NAV = [
    ("index", "Início", "🏠"),
    ("novidades", "Novidades", "🆕"),
    ("primeiros-passos", "Primeiros Passos", "🧭"),
    ("combate", "Combate", "⚔️"),
    ("builds", "Builds", "🪄"),
    ("magia", "Magia", "🔮"),
    ("magias", "Todas as magias", "✨"),
    ("catalisadores", "Catalisadores e artefatos", "🧹"),
    ("alquimia", "Alquimia", "⚗"),
    ("lugares", "Lugares de magia", "🕯"),
    ("tecnicas", "Técnicas e Cinzas", "🔥"),
    ("armas", "Armas", "🗡"),
    ("armaduras", "Armaduras", "🛡"),
    ("receitas", "Receitas", "📜"),
    ("itens", "Itens", "🎒"),
    ("oficios", "Ofícios", "🔨"),
    ("origens", "Origens", "🎭"),
    ("racas", "Povos", "👥"),
    ("inimigos", "Inimigos", "💀"),
    ("dissidentes", "Dissidentes", "🎗"),
    ("arquipelago", "O Arquipélago", "☁️"),
    ("mundo-vivo", "O Mundo Vivo", "🌲"),
    ("missoes", "Missões", "📯"),
    ("estruturas", "Estruturas", "🏛"),
    ("galeria", "Galeria", "🖼"),
    ("historia", "História das versões", "📖"),
    ("versao-0-11", "Especial: a versão 0.11", "🌟"),
    ("versao-0-12", "Especial: a versão 0.12", "🌟"),
    ("versao-0-13", "Especial: a versão 0.13", "🌟"),
    ("versao-0-14", "Especial: a versão 0.14", "🌟"),
    ("versao-0-15", "Especial: a versão 0.15", "🌟"),
    ("comandos", "Comandos", "⌨"),
]

# Lutas em linguagem de jogador (dos cabeçalhos de addon/src/boss/*.ts)
LUTAS = {
    "rei_sitiado": ["Três fases, e cada uma muda o que você precisa fazer.", "Primeiro: ler o golpe e esquivar.", "Depois: não ficar parado no lugar.", "No fim: escolher o alvo certo."],
    "capitao_bandido": ["Duelo rápido e com fintas: cortes, investida, punhal e aparo.", "Com pouco mais da metade da vida, joga areia nos olhos e chama um arqueiro.", "Perto do fim, emenda tudo de uma vez e depois fica ofegante."],
    "cleriga_corrompida": ["Lanças de sombra, espinhos, varrida de cajado; ela some e reaparece.", "Depois começa um ritual: enquanto houver selo de pé, quase não se fere e se cura.", "No fim, chuva de lanças e correntes."],
    "guardiao_gelo": ["Lento e enorme: esmagada, varrida, sopro em cone e bloco de gelo em quem foge.", "Depois o chão congela em anéis, sempre com um anel seguro ao alcance. O deslize dele, contra a parede, o atordoa.", "No fim a couraça racha e os golpes vêm em cadeia."],
    "devorador_selva": ["Puxa, morde, chicoteia e dá botes: cuidado com a distância.", "Depois passa a engolir: sozinho, golpeie por dentro; em grupo, os outros ajudam.", "No fim, raízes em linha e botes seguidos."],
    "irma_hag": ["As três lutam juntas, no Coven: uma ataca, outra apoia e a terceira observa de cima da pedra, onde se fere bem menos.",
                 "Carminda avança com braçadas largas e golpes segurados no alto, e deixa poças do brejo.",
                 "Os feitiços e as investidas marcam no chão a área que vão ferir; os golpes de braço avisam só com o corpo."],
    "irma_triste": ["Dalvina golpeia com a lanterna de perto e manda, de longe, anéis de lamento, luzes lentas e uma chuva que enfraquece.",
                    "Ela também protege as irmãs com um véu; acertá-la desfaz a proteção."],
    "irma_majestosa": ["Belmira desenha fogo em cruz e depois na diagonal, faz galhos brotarem sob os pés e julga quem fica parado.",
                       "Quando uma irmã cai, as que ficam herdam um golpe dela."],
    "experimento": ["Muda de elemento durante a luta: o que machucava há pouco pode passar a não machucar.",
                    "Para trocar, ele manca até a poça e bebe. É a hora de atrapalhar.",
                    "Quem só tem arma pode levá-lo até os cristais do laboratório.",
                    "Mais para o fim, os elementos se misturam e quase não há pausa."],
    "reitor": ["Começa sentado no salão do fundo, e a luta começa na vela diante do trono.",
               "Troca de escola de magia a cada fase, e a fraqueza muda junto. Apagar as velas o enfraquece.",
               "De tempos em tempos aponta para uma pessoa e faz uma pergunta: responda com o corpo.",
               "Persegue quem foge, adivinha para onde você vai e castiga quem se cura bem na frente dele."],
    "ator": ["Espera sentado no palco de um teatro em ruínas. A luta começa quando alguém pisa na arena.",
             "Usa três máscaras, riso, choro e fúria, e cada uma muda o jeito de lutar.",
             "No riso ele finge golpes: espere o de verdade. No choro, olhe onde pisa. Na fúria quase não há pausa.",
             "Quem se afasta ou voa também é alcançado."],
}

# Seção -> banner (procura site/assets/banners/<chave>.jpg; cai para arte de conceito abaixo).
BANNER_SECTION = {
    "index": "inicio", "primeiros-passos": "primeiros-passos", "combate": "combate",
    "builds": "builds", "oficios": "oficios", "magia": "builds", "arquipelago": "arquipelago",
    "mundo-vivo": "mundo-vivo", "inimigos": "bestiario", "versao-0-11": "versao-0-11",
    **{f"versao-0-{n}": f"versao-0-{n}" for n in (12, 13, 14, 15)},
}
BANNER_FALLBACK_CONCEPT = {
    "inicio": "shadar_village_1", "primeiros-passos": "herdeiro_village_1", "combate": "enemy_bandit_captain_1",
    "builds": "enemy_sieged_king_1", "oficios": "forjado_village_1", "arquipelago": "arq_colmeias_lineup_1",
    "mundo-vivo": "feerico_village_1", "versao-0-11": "feerico_village_1", "bestiario": "arq_matriarca_ninho_1",
}
BANNER_FALLBACK_SLUG = {
    "dissidentes": "estr_cripta_afundada_1", "galeria": "ventano_village_1", "racas": "herdeiro_village_1", "armas": "enemy_cult_cleric_1", "habilidades": "enemy_ice_guardian_1",
    "origens": "ventano_lineup_1", "receitas": "forjado_village_1", "estruturas": "estr_castelo_ruinas_1",
    "missoes": "enemy_sieged_king_1", "novidades": "forjado_village_1", "magias": "enemy_cult_cleric_1",
    "catalisadores": "feerico_village_1", "alquimia": "forjado_village_1", "lugares": "estr_torre_mago_1", "tecnicas": "enemy_sieged_king_1", "armaduras": "enemy_bandit_captain_1", "itens": "herdeiro_village_1",
}


def banner_for(slug: str, concept_imgs: dict) -> str | None:
    """Devolve a URL (relativa) do banner de uma página: arquivo gerado pelo Flow > arte de conceito."""
    section = BANNER_SECTION.get(slug)
    if section:
        banner_file = SITE_DIR / "assets" / "banners" / f"{section}.jpg"
        if banner_file.exists():
            return f"assets/banners/{section}.jpg"
        key = BANNER_FALLBACK_CONCEPT.get(section)
        if key and key in concept_imgs:
            return concept_imgs[key]["src"]
        return None
    key = BANNER_FALLBACK_SLUG.get(slug)
    if key and key in concept_imgs:
        return concept_imgs[key]["src"]
    return None

CSS = """
@font-face{font-family:'Cinzel';src:url('assets/fonts/Cinzel.woff2') format('woff2');font-weight:400 900;font-display:swap;}
@font-face{font-family:'EB Garamond';src:url('assets/fonts/EBGaramond.woff2') format('woff2');font-weight:400 800;font-style:normal;font-display:swap;}
@font-face{font-family:'EB Garamond';src:url('assets/fonts/EBGaramond-Italic.woff2') format('woff2');font-weight:400 800;font-style:italic;font-display:swap;}
:root{
  --bg:#0b0b0d; --bg2:#121214; --panel:#17171a; --panel2:#1c1b17; --ink:#e7dfc9; --ink-dim:#a89f88;
  --gold:#d4af37; --gold-dim:#8a7527; --cyan:#5fe1ff; --border:#2a2a2e;
  --serif: 'Cinzel', Georgia, 'Times New Roman', Cambria, serif;
  --body: 'EB Garamond', Georgia, 'Times New Roman', Cambria, serif;
  --sans: -apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
html,body{margin:0;padding:0;background:
  radial-gradient(ellipse 1200px 800px at 15% -10%, #1b1a1d 0%, transparent 60%),
  var(--bg);color:var(--ink);font-family:var(--body);font-size:17px;line-height:1.65;}
body{min-height:100vh;
  background-image:
    radial-gradient(ellipse 1200px 800px at 15% -10%, #1b1a1d 0%, transparent 60%),
    repeating-linear-gradient(0deg, rgba(255,255,255,.012) 0px, rgba(255,255,255,.012) 1px, transparent 1px, transparent 3px);
}
a{color:var(--cyan);text-decoration:none;transition:color .15s}
a:hover{color:#bdf2ff;text-decoration:underline}
h1,h2,h3,h4{font-family:var(--serif);color:var(--gold);letter-spacing:.03em;font-weight:600;line-height:1.3}
h1{font-size:2.1rem;border-bottom:1px solid var(--border);padding-bottom:.5em;display:flex;align-items:center;gap:.5rem}
h2{font-size:1.5rem;margin-top:2.2rem;position:relative;padding-bottom:.3rem}
h2::after{content:"";display:block;width:4.5rem;height:2px;margin-top:.45rem;
  background:linear-gradient(90deg,var(--gold),transparent)}
h3{font-size:1.18rem}
p,li{color:var(--ink)}
strong{color:#f3e9c9}
.divider,hr{border:none;height:1px;margin:2.2rem 0;
  background:linear-gradient(90deg,transparent,var(--gold-dim) 20%,var(--gold) 50%,var(--gold-dim) 80%,transparent);
  position:relative}
.divider::before,hr::before{content:"❖";position:absolute;left:50%;top:-.75rem;transform:translateX(-50%);
  color:var(--gold);background:var(--bg);padding:0 .6rem;font-size:.85rem}
.layout{display:flex;min-height:100vh}
.sidebar{
  width:272px;flex-shrink:0;background:linear-gradient(180deg,var(--bg2),var(--bg));
  border-right:1px solid var(--border);padding:1.3rem 1rem;position:sticky;top:0;height:100vh;overflow-y:auto;
}
.sidebar h2{font-size:1.25rem;margin:0 0 .15rem;display:flex;align-items:center;gap:.4rem}
.sidebar .ver{color:var(--ink-dim);font-size:.72rem;margin-bottom:1rem;font-family:var(--sans)}
.sidebar nav a{display:flex;align-items:center;gap:.55rem;padding:.42rem .55rem;border-radius:5px;
  color:var(--ink-dim);font-size:.93rem;font-family:var(--sans);border-left:2px solid transparent}
.sidebar nav a .ic{width:1.3em;text-align:center;flex-shrink:0}
.sidebar nav a:hover{background:#1e1e22;color:var(--ink);text-decoration:none}
.sidebar nav a.active{color:var(--gold);border-left-color:var(--gold);background:#1e1e22}
#search{width:100%;padding:.55rem .6rem;margin:.6rem 0 1rem;background:#0e0e10;border:1px solid var(--border);
  color:var(--ink);border-radius:5px;font-family:var(--sans)}
#search-results{margin-bottom:1rem}
#search-results a{display:block;padding:.3rem .4rem;font-size:.85rem;border-bottom:1px solid var(--border);font-family:var(--sans)}
.content-col{flex:1;min-width:0}
main{padding:0 3rem 3rem;max-width:980px}
.breadcrumbs{font-family:var(--sans);font-size:.82rem;color:var(--ink-dim);padding:1rem 3rem 0;max-width:980px}
.breadcrumbs a{color:var(--ink-dim)}
.breadcrumbs a:hover{color:var(--cyan)}
.page-banner{position:relative;height:260px;margin-bottom:0;overflow:hidden;
  background:radial-gradient(ellipse at center,#232227 0%,var(--bg) 75%)}
.page-banner img{width:100%;height:100%;object-fit:cover;object-position:center 35%;
  filter:saturate(1.05) contrast(1.05);transform:scale(1.02)}
.page-banner .overlay{position:absolute;inset:0;
  background:linear-gradient(180deg,rgba(11,11,13,.15) 0%,rgba(11,11,13,.55) 60%,var(--bg) 100%)}
.page-banner .banner-title{position:absolute;left:3rem;bottom:1.3rem;right:1.5rem;margin:0;border:none;padding:0;
  font-size:2.3rem;text-shadow:0 2px 14px rgba(0,0,0,.8)}
.hero{position:relative;min-height:62vh;display:flex;align-items:flex-end;overflow:hidden;
  border-bottom:1px solid var(--border);margin:0 0 2rem}
.hero img.hero-bg{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:center 30%}
.hero .overlay{position:absolute;inset:0;
  background:linear-gradient(180deg,rgba(11,11,13,.2) 0%,rgba(11,11,13,.55) 55%,var(--bg) 100%)}
.hero-inner{position:relative;padding:3rem 3rem 2.6rem;max-width:980px}
.hero h1{border:none;font-size:3rem;margin:0 0 .5rem;text-shadow:0 3px 18px rgba(0,0,0,.85);padding:0}
.hero .subtitle{font-family:var(--body);font-style:italic;color:var(--ink-dim);font-size:1.15rem;max-width:40rem;
  text-shadow:0 2px 10px rgba(0,0,0,.8)}
.tag-school{font-size:.72rem;padding:.1rem .5rem;border-radius:3px;border:1px solid var(--border);font-family:var(--sans)}
.badge{display:inline-block;background:#1e1e22;border:1px solid var(--border);color:var(--ink-dim);
  padding:.1rem .6rem;border-radius:12px;font-size:.75rem;margin-left:.6rem;vertical-align:middle;font-family:var(--sans)}
.card{background:linear-gradient(160deg,var(--panel),var(--panel2) 140%);border:1px solid var(--border);
  border-radius:9px;padding:1.1rem 1.3rem;margin:1rem 0;transition:transform .18s,border-color .18s,box-shadow .18s}
.grid .card{margin:0}
.grid .card:hover{transform:translateY(-3px);border-color:var(--gold-dim);
  box-shadow:0 10px 26px rgba(0,0,0,.45),0 0 0 1px rgba(212,175,55,.15)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:1.1rem;margin:1.2rem 0}
.item-icon{image-rendering:pixelated;width:48px;height:48px;vertical-align:middle;margin-right:.6rem;
  background:#0e0e10;border:1px solid var(--border);border-radius:4px;padding:4px}
.card .weapon-icon{image-rendering:pixelated;width:72px;height:72px;display:block;float:left;margin:0 .9rem .6rem 0;
  background:#0e0e10;border:1px solid var(--gold-dim);border-radius:6px;padding:6px}
.card .weapon-glyph{width:72px;height:72px;display:flex;align-items:center;justify-content:center;float:left;
  margin:0 .9rem .6rem 0;background:#0e0e10;border:1px solid var(--border);border-radius:6px;font-size:2.4rem}
.card h3.with-icon{overflow:hidden}
.render-img{max-width:100%;width:260px;display:block;margin:.6rem auto .8rem;border:1px solid var(--border);
  border-radius:8px;background:radial-gradient(ellipse at 50% 30%,#1d1d20,#0e0e10);image-rendering:pixelated;padding:.5rem}
figure.fig{margin:1.4rem 0}
figure.fig img{width:auto;max-width:min(100%,460px);max-height:420px;margin:0 auto;border:1px solid var(--border);border-radius:8px;display:block}
figure.fig figcaption{font-family:var(--sans);font-size:.82rem;color:var(--ink-dim);margin-top:.45rem;text-align:center}
.concept-img{max-width:100%;border:1px solid var(--border);border-radius:6px;margin:.6rem 0;transition:transform .2s}
.gallery-item{position:relative;overflow:hidden;border-radius:8px;border:1px solid var(--border)}
.gallery-item img{width:100%;display:block;transition:transform .35s}
.gallery-item:hover img{transform:scale(1.06)}
.gallery-item .cap{position:absolute;left:0;right:0;bottom:0;padding:.5rem .7rem;font-family:var(--sans);font-size:.78rem;
  color:var(--ink);background:linear-gradient(0deg,rgba(0,0,0,.85),transparent)}
.npc-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(118px,1fr));gap:.8rem;margin:1rem 0}
.npc-grid .npc-item{text-align:center;font-family:var(--sans)}
.npc-grid .npc-item img{width:100%;border-radius:6px;border:1px solid var(--border);
  background:radial-gradient(ellipse at 50% 30%,#1d1d20,#0e0e10);image-rendering:pixelated}
.npc-grid .npc-item .lbl{font-size:.72rem;color:var(--ink-dim);margin-top:.3rem;line-height:1.2}
.npc-grid .npc-item .race{color:var(--gold);display:block;font-size:.68rem;letter-spacing:.03em;text-transform:uppercase}
.boss-card{display:grid;grid-template-columns:220px 1fr;gap:1.5rem;padding:1.5rem;margin:1.6rem 0;
  border-color:var(--gold-dim);background:linear-gradient(160deg,#1c1a17,#17171a 140%)}
.boss-card img{width:100%;border-radius:8px;border:1px solid var(--gold-dim);
  background:radial-gradient(ellipse at 50% 30%,#241f12,#0e0e10);image-rendering:pixelated}
.boss-card h3{font-size:1.45rem;margin-top:0}
.boss-card .boss-meta{font-family:var(--sans);font-size:.78rem;color:var(--ink-dim);margin-bottom:.6rem}
.boss-card .boss-lore{font-size:.92rem;color:var(--ink-dim)}
@media (max-width:720px){.boss-card{grid-template-columns:1fr}.boss-card img{max-width:220px;margin:0 auto}}
.inline-img{max-width:440px;width:100%;display:block;margin:1.1rem auto;border:1px solid var(--border);border-radius:8px}
.inline-row{display:flex;flex-wrap:wrap;gap:.9rem;margin:1rem 0;align-items:flex-end}
.inline-row .ic{text-align:center;font-family:var(--sans);font-size:.7rem;color:var(--ink-dim)}
.inline-row img{height:64px;display:block;border:1px solid var(--border);border-radius:6px;background:#0e0e10;
  padding:4px;image-rendering:pixelated;margin:0 auto .3rem}
.structure-gallery{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:1.1rem;margin:1.1rem 0}
.structure-gallery figure{margin:0}
.structure-gallery img{width:100%;border-radius:8px;border:1px solid var(--border);display:block}
.structure-gallery figcaption{font-family:var(--sans);font-size:.78rem;color:var(--ink-dim);margin-top:.4rem;text-align:center}
table{border-collapse:collapse;width:100%;margin:1rem 0}
table.md-table th,table.md-table td,table:not(.md-table) th, table:not(.md-table) td{
  border:1px solid var(--border);padding:.5rem .7rem;text-align:left;font-size:.94rem}
table tr:hover td{background:#19191c}
table th{color:var(--gold);background:#1a1a1d;font-family:var(--serif);font-weight:600;letter-spacing:.02em}
code{background:#0e0e10;border:1px solid var(--border);padding:.05rem .3rem;border-radius:3px;color:var(--cyan);
  font-size:.88em;font-family:ui-monospace,Consolas,monospace}
pre{background:#0e0e10;border:1px solid var(--border);padding:.8rem;border-radius:6px;overflow-x:auto}
blockquote{border-left:3px solid var(--gold);margin:1.3rem 0;padding:.6rem 1.2rem;color:var(--ink-dim);
  font-style:italic;background:rgba(212,175,55,.05);border-radius:0 6px 6px 0}
.callout{border-radius:8px;padding:.9rem 1.2rem;margin:1.3rem 0;border:1px solid var(--border);
  font-family:var(--body);position:relative;padding-left:2.6rem}
.callout::before{position:absolute;left:1rem;top:.85rem;font-size:1.1rem}
.callout-dica{background:rgba(95,225,255,.07);border-color:#2e5862}
.callout-dica::before{content:"💡"}
.callout-aviso{background:rgba(212,175,55,.08);border-color:var(--gold-dim)}
.callout-aviso::before{content:"⚠"}
.callout-perigo{background:rgba(255,80,80,.07);border-color:#6b2a2a}
.callout-perigo::before{content:"☠"}
.letter{display:inline-block;min-width:1.6em;text-align:center;font-weight:bold;border-radius:4px;padding:.05rem .4rem;margin-right:.3rem;font-family:var(--sans)}
.letter-E{background:#3a3a3a;color:#ccc} .letter-D{background:#444;color:#fff} .letter-C{background:#2d4d2d;color:#9f9}
.letter-B{background:#204d55;color:var(--cyan)} .letter-A{background:#4a2d55;color:#e3b3ff}
.letter-S{background:#5c4512;color:var(--gold)} .letter-Splus{background:#5c1212;color:#ff9b9b}
.spoiler{border:1px dashed var(--gold);border-radius:8px;margin:1.3rem 0;overflow:hidden;background:rgba(212,175,55,.03)}
.spoiler summary{cursor:pointer;padding:.7rem 1.1rem;color:var(--gold);font-family:var(--serif);background:#1c1a12;
  list-style:none;transition:background .15s}
.spoiler summary:hover{background:#231f15}
.spoiler summary::-webkit-details-marker{display:none}
.spoiler summary::before{content:"▸ ";}
.spoiler[open] summary::before{content:"▾ ";}
.spoiler .inner{padding:.3rem 1.3rem 1.1rem}
.prevnext{display:flex;justify-content:space-between;gap:1rem;margin-top:2.6rem;font-family:var(--sans)}
.prevnext a{flex:1;border:1px solid var(--border);border-radius:8px;padding:.8rem 1rem;background:var(--panel);
  transition:border-color .15s}
.prevnext a:hover{border-color:var(--gold-dim);text-decoration:none}
.prevnext .lbl{display:block;font-size:.72rem;color:var(--ink-dim);text-transform:uppercase;letter-spacing:.06em}
.prevnext .next{text-align:right}
.toc{columns:2;gap:2rem}
footer{margin-top:3rem;padding-top:1rem;border-top:1px solid var(--border);color:var(--ink-dim);font-size:.8rem;font-family:var(--sans)}
::selection{background:var(--gold);color:#1a1300}
::-webkit-scrollbar{width:10px}
::-webkit-scrollbar-track{background:var(--bg)}
::-webkit-scrollbar-thumb{background:#333;border-radius:5px}
.sc-tecnica{color:#ffd866}.sc-feitico{color:#8ab4ff}.sc-milagre{color:#d4af37}.sc-encantamento{color:#e59bff}.sc-racial{color:#8aff9b}
@media (max-width:900px){
  .layout{flex-direction:column}
  .sidebar{position:static;height:auto;width:auto;border-right:none;border-bottom:1px solid var(--border)}
  main{padding:0 1.2rem 2rem}
  .breadcrumbs{padding:1rem 1.2rem 0}
  .hero-inner{padding:2rem 1.2rem}
  .hero h1{font-size:2.1rem}
  .hero{min-height:44vh}
  .page-banner{height:160px}
  .page-banner .banner-title{left:1.2rem;font-size:1.5rem}
  .toc{columns:1}
  .prevnext{flex-direction:column}
}
"""

SEARCH_JS = """
(function(){
  var box = document.getElementById('search');
  var results = document.getElementById('search-results');
  if(!box) return;
  var index = [];
  fetch('search-index.json').then(r=>r.json()).then(d=>{index=d;});
  box.addEventListener('input', function(){
    var q = box.value.trim().toLowerCase();
    results.innerHTML = '';
    if(q.length < 2) return;
    var hits = index.filter(function(e){ return e.t.toLowerCase().indexOf(q)>=0 || e.b.toLowerCase().indexOf(q)>=0; }).slice(0,20);
    hits.forEach(function(h){
      var a = document.createElement('a');
      a.href = h.u; a.textContent = h.t;
      results.appendChild(a);
    });
  });
})();
"""

LETTER_CLASS = {"E": "letter-E", "D": "letter-D", "C": "letter-C", "B": "letter-B", "A": "letter-A", "S": "letter-S", "S+": "letter-Splus"}


def letter_badge(k, v):
    cls = LETTER_CLASS.get(v, "letter-D")
    return f'<span class="letter {cls}">{v}</span> {ATTR_NAMES.get(k, k.upper())}'


def page_shell(slug: str, title: str, body_html: str, version: str, search_entries: list, concept_imgs: dict | None = None) -> str:
    concept_imgs = concept_imgs or {}
    nav_links = "\n".join(
        f'<a href="{s}.html" class="{"active" if s == slug else ""}"><span class="ic">{ic}</span>{t}</a>'
        for s, t, ic in NAV
    )
    slugs = [n[0] for n in NAV]
    idx = slugs.index(slug) if slug in slugs else -1
    prevnext = ""
    if idx >= 0:
        prev_html = ""
        next_html = ""
        if idx > 0:
            ps, pt, _ = NAV[idx - 1]
            prev_html = f'<a class="prev" href="{ps}.html"><span class="lbl">← Anterior</span>{html.escape(pt)}</a>'
        if idx < len(NAV) - 1:
            ns, nt, _ = NAV[idx + 1]
            next_html = f'<a class="next" href="{ns}.html"><span class="lbl">Próximo →</span>{html.escape(nt)}</a>'
        if prev_html or next_html:
            prevnext = f'<div class="prevnext">{prev_html or "<span></span>"}{next_html or "<span></span>"}</div>'

    banner_url = banner_for(slug, concept_imgs)

    if slug == "index":
        breadcrumbs = ""
        hero_or_banner = f"""<div class="hero">
  {f'<img class="hero-bg" src="{banner_url}" alt="Céu de tempestade sobre o mundo do Fendas">' if banner_url else ""}
  <div class="overlay"></div>
  <div class="hero-inner">
    <h1>🗡 Wiki Fendas</h1>
    <p class="subtitle">Um RPG cooperativo para Minecraft Bedrock: povos, origens, magia, combate de stamina e o Arquipélago Celeste.</p>
  </div>
</div>"""
    else:
        crumb_title = html.escape(title)
        breadcrumbs = f'<div class="breadcrumbs"><a href="index.html">Início</a> › {crumb_title}</div>'
        hero_or_banner = (
            f'<div class="page-banner"><img src="{banner_url}" alt="Ilustração de abertura: {crumb_title}"><div class="overlay"></div>'
            f'<h1 class="banner-title">{crumb_title}</h1></div>'
            if banner_url else ""
        )

    if slug == "index" or banner_url:  # o título já está no topo
        body_html = re.sub(r"^\s*<h1[^>]*>.*?</h1>", "", body_html, count=1)

    body_html = re.sub(r"<table.*?</table>", lambda m: f'<div class="scroll">{m.group(0)}</div>', body_html, flags=re.S)

    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} — Wiki Fendas</title>
<style>{CSS}{arte.CSS}{jogo.CSS}{versoes_comum.CSS if slug.startswith("versao-") else ""}</style>
<script>document.documentElement.className="js"</script>
</head>
<body>
<div class="layout">
  <aside class="sidebar">
    <h2>🗡 Wiki Fendas</h2>
    <div class="ver">versão do mod: v{version}</div>
    <input id="search" type="search" placeholder="Buscar na wiki..." aria-label="Buscar na wiki">
    <div id="search-results"></div>
    <button id="menu-btn" type="button" aria-expanded="false">☰ Menu</button>
    <nav>{nav_links}</nav>
  </aside>
  <div class="content-col">
    {hero_or_banner}
    {breadcrumbs}
    <main>
    {body_html}
    {prevnext}
    <footer>Gerado automaticamente por <code>site/build_wiki.py</code> a partir do código-fonte do mod Fendas · v{version}</footer>
    </main>
  </div>
</div>
<script>{SEARCH_JS}{arte.JS}</script>
</body>
</html>"""


def spoiler(title: str, inner_html: str) -> str:
    return f'<details class="spoiler"><summary>{html.escape(title)} (clique para revelar — contém spoilers)</summary><div class="inner">{inner_html}</div></details>'


# --------------------------------------------------------------------------------------
# Construção das páginas
# --------------------------------------------------------------------------------------

def scaling_html(sc: dict) -> str:
    if not sc:
        return '<span class="letter letter-D">—</span>'
    return " ".join(letter_badge(k, v) for k, v in sc.items())


def pagina_origens(ctx) -> str:
    """Papel, passiva, barras no começo, magias e kit de cada origem, tudo do código."""
    j, origins = ctx["jogo"], ctx["origins"]
    mem = read(ADDON / "src" / "build" / "memory.ts") or ""
    km = re.search(r"KIT_QUANTOS[^=]*= \{(.*?)\}", mem, re.S)
    quantos = {k: int(n) for k, n in re.findall(r'"([\w:]+)": (\d+)', km.group(1) if km else "")}
    eb = re.search(r"ORIGIN_EXTRA[^=]*= \{(.*?)\n\};", mem, re.S)
    veu = re.search(r'id: "(\w+)"', read(ADDON / "src" / "magia" / "veu_dados.ts") or "")
    extras = {}
    for k, v in re.findall(r"^  (\w+): \[(.*?)\],", eb.group(1) if eb else "", re.M):
        extras[k] = re.findall(r'"(\w+)"', v) + ([veu.group(1)] if veu and "VEU.id" in v else [])
    defs = read(ADDON / "src" / "classes" / "defs.ts") or ""
    vidas = {i: int(v) for i, v in re.findall(r'id: "(\w+)",.*?\bvida: (\d+),', defs, re.S)}
    st = read(ADDON / "src" / "combat" / "state.ts") or ""
    mb = re.search(r"MANA_BASE = \{ magica: (\d+), paladino: (\d+), outra: (\d+), porMente: (\d+) \}", st)
    sb = re.search(r"STAMINA_BASE = \{ conjurador: (\d+), outra: (\d+) \}", st)
    if not (mb and sb):
        warn("contas de mana e stamina não encontradas em combat/state.ts")
    cards = []
    for o in origins:
        a = o["attrs"]
        attrs = ", ".join(f"{ATTR_NAMES.get(k, k)} {1 + v}" for k, v in a.items())
        barras = []
        if o["id"] in vidas:
            barras.append(("Vida", vidas[o["id"]] + 2 * a.get("vig", 0)))
        if mb and sb:
            base = int(mb.group(2 if o["id"] == "paladino" else 1 if o["magic"] else 3))
            barras.append(("Mana", base + int(mb.group(4)) * a.get("men", 0)))
            barras.append(("Stamina", int(sb.group(1 if o["magic"] and o["id"] != "paladino" else 2)) + 8 * a.get("fol", 0)))
        sabe = [i for i in [o["starting_skill"], *extras.get(o["id"], [])] if i]
        for i in sabe:
            if i not in j.hab:
                warn(f"habilidade do começo sem texto: {i} ({o['id']})")
        lista = "".join(f"<li><strong>{html.escape(j.hab[i]['name'])}</strong>: {html.escape(j.hab[i]['desc'])}</li>" for i in sabe if i in j.hab)
        kit = ", ".join(j.chip(k) + (f" ×{quantos[k]}" if quantos.get(k, 1) > 1 else "") for k in o["kit"]) or "—"
        cards.append(f"""<div class="card"><h3 id="{o['id']}">{html.escape(o['name'])} <span class="badge">{html.escape(o['role'])}</span></h3>
<p><em>{html.escape(o['fantasy'])}</em></p>
{jogo.fatos(barras)}
<p>Atributos no começo: {attrs}; os outros, 1.</p>
<p><strong>Passiva.</strong> {html.escape(o['passive'])}</p>
<p>Começa sabendo:</p><ul>{lista}</ul>
<p>Kit inicial: {kit}</p></div>""")
    indice = "".join(f'<a href="#{o["id"]}">{html.escape(o["name"])}</a>' for o in origins)
    return f"""<h1>Origens</h1>
<p>A origem é o começo: atributos, vida, uma passiva, o que você já sabe e o equipamento. Depois, qualquer origem aprende
qualquer habilidade. A passiva dá afinidade com um jeito de jogar, não exclusividade.</p>
<p>Vida, mana e stamina abaixo são os do nível 1, antes do bônus do <a href="racas.html">povo</a>. A vida conta meios corações.</p>
<nav class="chips" aria-label="Origens">{indice}</nav>
<div class="grid">{''.join(cards)}</div>"""


def build_pages(ctx):
    pages = {}
    version = ctx["version"]

    # ---- páginas escritas à mão (markdown) ----
    for md_file in sorted(CONTENT.glob("*.md")):
        slug = md_file.stem
        md = read(md_file) or ""
        title_m = re.search(r"^#\s+(.*)$", md, re.M)
        title = title_m.group(1) if title_m else slug
        pages[slug] = (title, md_to_html(md))

    # ---- Receitas, magias, armas, armaduras, itens (wiki_jogo.py) ----
    j = ctx["jogo"]
    pages["receitas"] = ("Receitas", jogo.pagina_receitas(j))
    pages["magias"] = ("Todas as magias", jogo.pagina_grimorio(j))
    pages["catalisadores"] = ("Catalisadores, artefatos e vassouras", jogo.pagina_catalisadores(j))
    pages["alquimia"] = ("Alquimia", jogo.pagina_alquimia(j))
    pages["tecnicas"] = ("Técnicas e Cinzas", jogo.pagina_tecnicas(j))
    pages["armas"] = ("Armas", jogo.pagina_armas(j))
    pages["armaduras"] = ("Armaduras", jogo.pagina_armaduras(j))
    pages["itens"] = ("Itens", jogo.pagina_itens(j))
    blocos = {"COMBINADAS": jogo.bloco_combinadas(), "FAMILIARES": jogo.bloco_familiares(), "MAESTRIA": jogo.bloco_maestria(),
              "ENCANTADOR": jogo.bloco_encantador(j), "ACADEMIA": jogo.bloco_academia(j), "OFICIOS": jogo.bloco_oficios()}
    for slug, (title, body) in list(pages.items()):
        body = re.sub(r"(?:<p>)?\{\{(\w+)\}\}(?:</p>)?", lambda m: blocos.get(m.group(1), m.group(0)), body)
        pages[slug] = (title, body)

    # ---- Origens ----
    pages["origens"] = ("Origens", pagina_origens(ctx))

    # ---- Raças ----
    races = ctx["races"]
    npc_portraits = ctx["npc_portraits"]
    c, vilas, built = ctx["concept_images"], ctx["vilas"], ctx["built"]
    r_cards = []
    for r in races:
        attrs = ", ".join(f"{ATTR_NAMES.get(k,k)} {'+' if v>=0 else ''}{v}" for k, v in r["attrs"].items()) or "—"
        traits = "".join(f"<li><strong>{html.escape(t[0])}</strong> — {html.escape(t[1])}</li>" for t in r["traits"])
        shop_rows = "".join(
            f"<tr><td>{html.escape(s['name'])}</td><td>{int(s['amount'])}</td><td>{int(s['price'])} Penas Celestes</td><td>{int(s['rep']) if s['rep'] else '—'}</td></tr>"
            for s in r["shop"]
        )
        npcs = npc_portraits.get(r["id"], [])
        npc_html = ""
        if npcs:
            npc_items = "".join(
                f'<div class="npc-item"><img src="{path}" alt="{html.escape(r["name"])} — {label}" loading="lazy">'
                f'<div class="lbl">{html.escape(label)}</div></div>'
                for role, label, path in npcs
            )
            npc_html = f'<h4>NPCs do povo</h4><div class="npc-grid">{npc_items}</div>'
        rid = r["id"]
        vila = vilas.get(rid, "")
        turns = "".join(
            arte.zoom(c, f"turn_{rid}_r{i}", f"{r['name']}: {arte.PAPEIS[i]} (frente, lado e costas)")
            for i in range(6) if f"turn_{rid}_r{i}" in c
        )
        turns_html = f'<h4>Folhas de personagem (conceito)</h4><div class="gallery">{turns}</div>' if turns else ""
        r_cards.append(f"""<div class="card"><h2 id="{rid}">{html.escape(r['plural'])}</h2>
{arte.zoom(c, f"{rid}_lineup_1", f"{r['plural']}: o povo (conceito)")}
<p><em>{html.escape(r['tagline'])}</em></p>
<p>{html.escape(r['lore'])}</p>
<p>Atributos iniciais: {attrs}</p>
<h4>Traços</h4><ul>{traits}</ul>
{jogo.poderes(j, rid)}
<h4>Vilarejo: <a href="estruturas.html#vila-{rid}">{html.escape(vila)}</a></h4>
{arte.pair(c, f"{rid}_village_1", built.get(rid), vila)}
<h4>Loja</h4><table><tr><th>Item</th><th>Qtd.</th><th>Preço</th><th>Reputação mín.</th></tr>{shop_rows}</table>
{npc_html}
{turns_html}
</div>""")
    indice = "".join(f'<a href="#{r["id"]}">{html.escape(r["plural"])}</a>' for r in races)
    body = f"""<h1>Povos (Raças)</h1>
<p>{len(races)} povos jogáveis, cada um com a sua vila. Cada povo tem cinco poderes: o primeiro vem com o povo e os outros
pedem nível, reputação e uma provação na vila. O que cada provação pede você descobre jogando.</p>
<nav class="chips" aria-label="Povos">{indice}</nav>
{''.join(r_cards)}
<div class="callout callout-dica"><p>Há três povos novos em estudo. Eles ainda <strong>não</strong> são jogáveis: veja
<a href="galeria.html#futuras">Raças futuras</a> na Galeria.</p></div>"""
    pages["racas"] = ("Povos (Raças)", body)

    # ---- Inimigos ----
    mobs = ctx["mobs"]
    boss_renders = ctx["boss_renders"]
    boss_lore = ctx["boss_lore"]
    boss_set = set(BOSS_IDS)
    common_mobs = [m for m in mobs if m["id"] not in boss_set and m["id"] not in SEM_CARTAO]
    boss_mobs = [m for m in mobs if m["id"] in boss_set]
    c = ctx["concept_images"]
    by_id = {m["id"]: m for m in mobs}

    def conceito(mid):
        keys = [k for k in c if arte.mob_of(k, by_id) == mid]
        keys.sort(key=lambda k: not k.startswith("turn_"))
        return keys[0] if keys else ""

    def nome_drop(i):
        return next((it["name"] for it in ctx["items"] if it["id"] == i), arte.ITENS.get(i, i))

    def drops_html(m):
        d = "".join(f"<li>{html.escape(j.nome(d['item']))} ({int(d['chance']*100)}%, {d['min'] if d['min'] == d['max'] else f"{d['min']}–{d['max']}"})</li>" for d in m["drops"])
        return f"<p>Deixa cair:</p><ul>{d}</ul>" if d else ""

    def stats(m):
        post = m["postmax"] if m.get("postmax") is not None else "—"
        xp = f'<div><dt>XP</dt><dd>{m["xp"]}</dd></div>' if m["xp"] else ""
        return f'<dl class="stats"><div><dt>Postura</dt><dd>{post}</dd></div>{xp}</dl>'

    def mob_card(m):
        key = conceito(m["id"])
        vis = arte.pair(c, key, m.get("render"), m["name"]) if key or m.get("render") else ""
        return f'<article class="card"><h3 id="{m["id"]}">{html.escape(m["name"])}</h3>{vis}{stats(m)}{drops_html(m)}</article>'

    com_arte = [m for m in common_mobs if m["type"].startswith("fendas:") or conceito(m["id"])]
    vanilla = [m for m in common_mobs if m not in com_arte]
    boss_cards = []
    for bid in BOSS_IDS:
        m = by_id.get(bid)
        if not m:
            continue
        img = boss_renders.get(bid) or m.get("render")
        luta = LUTAS.get(bid)
        lore_html = spoiler("Como é a luta", "<ul>" + "".join(f"<li>{x}</li>" for x in luta) + "</ul>") if luta else ""
        boss_cards.append(f'<article class="card boss"><h3 id="{bid}">{html.escape(m["name"])}</h3>'
                          f'{arte.pair(c, conceito(bid), img, m["name"])}{stats(m)}{drops_html(m)}{lore_html}</article>')
    body = f"""<h1>Inimigos & Criaturas</h1>
<p>Cada cartão mostra a arte conceitual ao lado do modelo do jogo, quando os dois existem. Os bandos hostis de cada povo
têm página própria: <a href="dissidentes.html">Dissidentes</a>.</p>
<nav class="chips" aria-label="Seções"><a href="#chefes">Chefes e mini-chefes</a><a href="#comuns">Criaturas</a><a href="#vanilla">Outros</a></nav>
<h2 id="chefes">Chefes e mini-chefes</h2>
<ul>
<li>A arena fecha com uma <strong>porta de névoa</strong>: quem começou a luta só sai vencendo ou caindo; quem está fora pode entrar.</li>
<li>Em grupo, o chefe tem mais vida e postura e troca de alvo.</li>
<li>Sem ninguém de pé, a luta recomeça do início. Trocar de fase não poupa quem fica parado.</li>
<li>Voar não é refúgio: os chefes alcançam quem está no ar, sempre avisando antes.</li>
<li>Vencer pode dar material de <a href="armaduras.html">armadura</a>, <a href="armas.html#especiais">arma especial</a>, <a href="catalisadores.html#artefatos">artefato</a> ou varinha.</li>
<li>Nível recomendado, com armadura de ferro completa: Clériga Corrompida 15, o Experimento 16, Devorador da Selva, as Três Irmãs e o Reitor 18.</li>
<li>Os guardiões dos <a href="lugares.html#lugares-de-poder">lugares de poder</a> e os <a href="lugares.html#magos-do-mundo">magos do mundo</a> estão em Lugares de magia.</li>
</ul>
{''.join(boss_cards)}
<h2 id="comuns">Criaturas do Fendas</h2>
{''.join(mob_card(m) for m in com_arte)}
<h2 id="vanilla">Inimigos com corpo do Minecraft</h2>
<p>Usam modelos do próprio Minecraft, com nome e atributos do Fendas.</p>
<table><tr><th>Nome</th><th>Postura</th><th>XP</th></tr>{''.join(f"<tr><td>{html.escape(m['name'])}</td><td>{m['postmax'] if m.get('postmax') is not None else '—'}</td><td>{m['xp']}</td></tr>" for m in vanilla)}</table>
"""
    pages["inimigos"] = ("Inimigos & Criaturas", body)

    # ---- Dissidentes e Estruturas ----
    dados, grupos, regras = ctx["dissidentes"]
    pages["dissidentes"] = ("Dissidentes", arte.page_dissidentes(c, dados, grupos, regras, ctx["crops"]))
    pages["estruturas"] = ("Estruturas", arte.page_estruturas(c, ctx["sitios"], ctx["vilas"], ctx["races"], built=ctx["built"]))

    # ---- Missões ----
    body = """<h1>Missões</h1>
<ul>
<li><strong>Quadro de Missões</strong> (Púlpito do Santuário): missões do dia.</li>
<li><strong>Vilas:</strong> o Doador de Missões de cada povo oferece histórias próprias, que dão Penas Celestes e reputação. Você pode recusar.</li>
<li><strong>Estrada:</strong> viajantes às vezes pedem ajuda.</li>
<li><strong>Provações:</strong> liberam os poderes do seu <a href="racas.html">povo</a>.</li>
<li><strong>Favores:</strong> quem mora nos <a href="lugares.html">lugares de magia</a> pede coisas pequenas, às vezes em troca de uma receita.</li>
</ul>
<h2 id="licoes">Lições: habilidade se conquista</h2>
<p>O Mercador do Santuário vende só o começo de cada caminho. O resto está pelo mundo: em lições com quem sabe fazer, em baús e
em vitórias sobre chefes.</p>
<ul>
<li>Uma lição é uma tarefa, não uma compra: não custa Penas. A magia, quando é preciso, é emprestada enquanto dura.</li>
<li>Pede os mesmos atributos da habilidade. Quem é de um povo (guardas e mestres das vilas) pede também reputação: guarda ensina a quem
é Conhecido, e os golpes mais exigentes e os mestres, só a Amigos.</li>
<li>Muitas podem ser feitas em grupo, e quem está junto no fim ganha. Morrer, sair ou se afastar encerra só a tentativa.</li>
</ul>
<p>As missões em andamento ficam no Diário. O que elas contam, e como se resolvem, você descobre jogando.</p>"""
    pages["missoes"] = ("Missões", body)

    # ---- Galeria ----
    pages["galeria"] = ("Galeria", arte.page_galeria(c, by_id, boss_set, dados, grupos, ctx["races"], ctx["vilas"], ctx["sitios"]))

    # ---- Especial da 0.11 ----
    pages[versao_011.SLUG] = versao_011.pagina(c, ctx["built"], ctx["vilas"], ctx["races"], OUT, arte)
    for m in (versao_012, versao_013, versao_014, versao_015):
        pages[m.SLUG] = m.pagina(c, OUT, arte)
    pages[historia.SLUG] = historia.pagina(OUT, arte, pages)

    return pages


# --------------------------------------------------------------------------------------
# Conquistar em vez de comprar: o "como conseguir" sai de addon/src/build/fontes.ts.
# Só vale com a chave CONQUISTA.ligada (ou FENDAS_CONQUISTA=1, para conferir antes). Habilidade surpresa não aparece
# nas páginas de magias e técnicas, e a montagem para se alguma vazar.
# --------------------------------------------------------------------------------------
def ler_fontes() -> tuple[bool, dict, dict]:
    t = read(ADDON / "src" / "build" / "fontes.ts") or ""
    chave = re.search(r"export const CONQUISTA = \{ ligada: (true|false) \}", t)
    if not chave:
        raise SystemExit("wiki: não achei a chave CONQUISTA em fontes.ts")
    ligada = chave.group(1) == "true" or os.environ.get("FENDAS_CONQUISTA") == "1"
    str_ = r'"((?:[^"\\]|\\.)*)"'
    lugares = {k: n for k, n, _ in re.findall(rf"^  (\w+): \{{ nome: {str_}, pista: {str_} \}},$", t, re.M)}
    fontes = {}
    for ident, corpo in re.findall(r"^  (\w+): \{ (destino: .*) \},$", t, re.M):
        campos = dict(re.findall(rf"\b(destino|molde|tarefa|pista): {str_}", corpo))
        campos = {k: v.replace('\\"', '"') for k, v in campos.items()}
        preco = re.search(r"\bpreco: (\d+)", corpo)
        fontes[ident] = dict(campos, preco=int(preco.group(1)) if preco else None,
                             sorteio="sorteio: true" in corpo, surpresa="surpresa: true" in corpo)
    return ligada, fontes, lugares


# o nome e o efeito aparecem; o lugar fica para descobrir jogando
LUGAR_A_DESCOBRIR = {"Lua Minguante", "Hora Marcada", "Espantalho", "Sulco", "Última Safra"}


def como_conquistar(f: dict, lugares: dict, cinza: bool) -> str:
    """Só o lugar, em termos gerais: a tarefa e a pista do registro ficam para o jogo."""
    if f["destino"] == "mercador" and f.get("preco") is not None:
        return f'<p class="leva">Vendida pelo Mercador do Santuário: {f["preco"] + (10 if cinza else 0)} Penas.</p>'
    lugar = lugares.get(f["destino"])
    if not lugar:
        warn(f"lugar de conquista sem nome: {f['destino']}")
        lugar = "Explorando o mundo"
    if lugar.startswith("Chefe: "):
        como = f"Vitória contra {lugar.removeprefix('Chefe: ')}"
    else:
        como = f"{'Baú ou prêmio' if f.get('molde') == 'nenhum' else 'Lição'} em: {lugar}"
    sorte = " Também pode sair ao acaso em baús." if f["sorteio"] else ""
    return f'<p class="leva">Onde se conquista. {html.escape(como)}.{sorte}</p>'


def _trocar(pages: dict, slug: str, padrao: str, novo: str, oque: str):
    titulo, corpo = pages[slug]
    corpo, n = re.subn(padrao, lambda _: novo, corpo, count=1, flags=re.S)
    if n != 1:
        warn(f"não achei para trocar em {slug}: {oque}")
    pages[slug] = (titulo, corpo)


def completar_fontes(j, fontes: dict):
    """Habilidade sem registro fica escondida como surpresa (o seguro), e a montagem avisa."""
    for ident in sorted(set(j.skills) - set(fontes)):
        warn(f"habilidade sem registro em fontes.ts, fica escondida: {ident}")
        fontes[ident] = {"destino": "", "tarefa": "", "pista": "", "preco": None, "sorteio": False, "surpresa": True}
    for ident in sorted(set(fontes) - set(j.skills)):
        warn(f"registro em fontes.ts sem habilidade: {ident}")


def aplicar_conquistas(pages: dict, j, fontes: dict, lugares: dict):
    completar_fontes(j, fontes)
    for slug in ("magias", "tecnicas"):
        titulo, corpo = pages[slug]

        def cartao(m):
            ident, miolo = m.group(1), m.group(2)
            f = fontes.get(ident)
            if not f:  # técnica própria de arma e magia de conjunto: não se aprendem
                return m.group(0)
            if f["surpresa"]:
                return '<article class="card magia"><h3>Conquista a descobrir</h3><p class="leva">Procure pelo mundo.</p></article>'
            como = como_conquistar(f, lugares, j.skills[ident]["art"])
            if j.hab.get(ident, {}).get("name") in LUGAR_A_DESCOBRIR:
                como = '<p class="leva">Onde se conquista. A descobrir, explorando o mundo.</p>'
            if slug == "magias":
                miolo, n = re.subn(r'<p class="leva">Onde aprender: .*?</p>', lambda _: como, miolo, flags=re.S)
            else:
                miolo, n = re.subn(r"\s*No Mercador: \d+ Penas\.</p>", lambda _: "</p>" + como, miolo)
            if n != 1:
                warn(f"cartão sem lugar para o como conseguir: {ident}")
            return f'<article class="card magia" data-magia="{ident}">{miolo}</article>'

        pages[slug] = (titulo, re.sub(r'<article class="card magia" data-magia="(\w+)">(.*?)</article>', cartao, corpo, flags=re.S))

    acertar_nomes(pages)
    _trocar(pages, "magias", r'<h2 id="onde">.*?(?=<(?:div|p|nav) class="chips|<h2 id="dom-)',
            '<h2 id="onde">Onde aprender</h2>\n<p>O Mercador do Santuário só vende o começo de cada caminho. O resto se conquista '
            'explorando e jogando: no jogo, o Diário dá as direções. Cada cartão diz o lugar em termos gerais; o que se faz lá, '
            'você descobre. Os cartões escondidos são as surpresas.</p>\n', "onde aprender")
    conferir_surpresas(pages, j, fontes, lugares)


# nomes de itens, povos, chefes e combinações que contêm a palavra de uma habilidade sem serem ela
NOMES_PARECIDOS = ("Coração da Tempestade", "Violino da Tempestade", "Tambores da Tempestade", "Ópera da Tempestade", "Tempestade Viva",
                   "Olho da Tempestade", "Senhor da Tempestade", "Torre de Tempestade", "Picos de Tempestade", "Gralha-Tempestade",
                   "Gralha da Tempestade", "Marcha da Tempestade", "Lâmina Tempestuosa", "Céu de tempestade")


def acertar_nomes(pages: dict):
    """Os tipos de dano vão em minúscula ("dano de Tempestade" não é nome próprio), e o atributo se chama Intelecto
    mesmo nos textos do jogo que ainda dizem Inteligência."""
    for slug, (titulo, corpo) in pages.items():
        corpo = re.sub(r"(dano de |tipo de dano: )(Tempestade|Sagrado|Gelo|Fogo|Trevas|Arcano)\b",
                       lambda m: m.group(1) + m.group(2).lower(), corpo)
        pages[slug] = (titulo, corpo.replace("a Inteligência", "o Intelecto").replace("Inteligência", "Intelecto"))


def conferir_surpresas(pages: dict, j, fontes: dict, lugares: dict):
    """Para a montagem se uma surpresa vazar: nome nas páginas de habilidades, tarefa ou pista em qualquer página,
    ou o nome junto do lugar no mesmo parágrafo, item ou linha."""
    limpo = lambda s: html.unescape(re.sub(r"<[^>]+>", " ", s))
    surpresas = {i: f for i, f in fontes.items() if f["surpresa"]}
    abertas = [f for f in fontes.values() if not f["surpresa"]]
    repetidas = {v for f in abertas for v in (f.get("tarefa"), f.get("pista"))}
    nome = lambda i: re.compile(rf"(?<![\wÀ-ú]){re.escape(j.hab[i]['name'])}(?![\wÀ-ú])")
    vazou = []
    for slug, (_, corpo) in pages.items():
        texto = limpo(corpo)
        blocos = [limpo(b) for b in re.findall(r"<(?:p|li|tr)\b[^>]*>.*?</(?:p|li|tr)>", corpo, re.S)]
        for i, f in surpresas.items():
            if i not in j.hab:
                continue
            if slug in ("magias", "tecnicas") and (nome(i).search(texto) or f'"{i}"' in corpo):
                vazou.append(f"{slug}: {i} (nome)")
            vazou += [f"{slug}: {i} (texto do registro)" for v in (f.get("tarefa"), f.get("pista")) if v and v not in repetidas and v in texto]
            lugar = lugares.get(f.get("destino"), "").removeprefix("Chefe: ")
            vazou += [f"{slug}: {i} (nome e lugar: {b.strip()[:90]})" for b in blocos if lugar and nome(i).search(b) and lugar in b]
    # o nome de uma surpresa não aparece em página nenhuma; antes da procura saem só os nomes de OUTRAS coisas que o contêm
    for slug, (titulo, corpo) in pages.items():
        texto = f"{titulo} {limpo(corpo)}"
        for outro in NOMES_PARECIDOS:
            texto = texto.replace(outro, " ")
        if slug != "versao-0-11":
            vazou += [f"{slug}: {i} (nome em página)" for i in surpresas if i in j.hab and nome(i).search(texto)]
    if vazou:
        raise SystemExit("wiki: surpresa vazando, montagem parada:\n - " + "\n - ".join(sorted(set(vazou))))


def build_search_index(pages: dict):
    entries = []
    for slug, (title, body) in pages.items():
        text = re.sub(r"<[^>]+>", " ", body)
        text = re.sub(r"§[0-9a-v]", "", re.sub(r"\s+", " ", text).strip())
        entries.append({"u": f"{slug}.html", "t": title, "b": text})
    return entries


def main():
    shutil.rmtree(OUT, ignore_errors=True)  # só artefato de build (ignorado no git)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "assets").mkdir(exist_ok=True)

    version = get_version()
    items = parse_items()
    build_item_icons(items)
    weapons, catalysts, base_weapons = parse_weapons_catalysts()
    skills, origin_skill, origin_kit, ability_names = parse_skills()
    origins = parse_origins(origin_skill, origin_kit, ability_names)
    races = parse_races()
    mobs = parse_mobs()
    build_mob_renders(mobs)
    concept_images = arte.concept_images()
    dissidentes = arte.parse_dissidentes()
    crops = arte.model_crops(dissidentes[1])
    built = arte.built_structures()
    sitios = arte.parse_sitios({m["id"]: m for m in mobs})
    vilas = arte.parse_vilas()
    npc_portraits = build_npc_portraits(races)
    boss_renders, boss_lore = build_boss_renders(mobs)

    ctx = dict(version=version, jogo=jogo.Jogo(), items=items, weapons=weapons, catalysts=catalysts, base_weapons=base_weapons,
               skills=skills, origin_skill=origin_skill, origin_kit=origin_kit, ability_names=ability_names,
               origins=origins, races=races, mobs=mobs, concept_images=concept_images,
               dissidentes=dissidentes, crops=crops, built=built, sitios=sitios, vilas=vilas,
               npc_portraits=npc_portraits, boss_renders=boss_renders, boss_lore=boss_lore)

    pages = build_pages(ctx)
    ligada, fontes, lugares = ler_fontes()
    if ligada:
        aplicar_conquistas(pages, ctx["jogo"], fontes, lugares)
    search_entries = build_search_index(pages)
    (OUT / "search-index.json").write_text(json.dumps(search_entries, ensure_ascii=False), encoding="utf-8")

    # ---- fontes self-hosted (Cinzel, EB Garamond — OFL) ----
    fonts_src = SITE_DIR / "assets" / "fonts"
    fonts_out = OUT / "assets" / "fonts"
    if fonts_src.is_dir():
        fonts_out.mkdir(parents=True, exist_ok=True)
        for f in fonts_src.glob("*"):
            shutil.copy(f, fonts_out / f.name)

    # ---- banners de seção gerados pelo Google Flow (site/assets/banners/<secao>.jpg), se existirem ----
    banners_src = SITE_DIR / "assets" / "banners"
    banners_out = OUT / "assets" / "banners"
    if banners_src.is_dir():
        banners_out.mkdir(parents=True, exist_ok=True)
        for f in banners_src.glob("*"):
            shutil.copy(f, banners_out / f.name)

    for slug, (title, body) in pages.items():
        html_out = re.sub(r"§[0-9a-v]", "", page_shell(slug, title, body, version, search_entries, concept_images))  # códigos de cor do jogo
        (OUT / f"{slug}.html").write_text(html_out, encoding="utf-8")

    # index.html = cópia de "Início" se existir, senão placeholder
    if "index" not in pages:
        warn("não há content/index.md — gerando página inicial mínima")
        (OUT / "index.html").write_text(page_shell("index", "Início", "<h1>Wiki Fendas</h1><p>Conteúdo em construção.</p>", version, search_entries, concept_images), encoding="utf-8")

    print(f"Build concluído. {len(pages)} páginas geradas em {OUT}")
    if WARNINGS:
        print(f"\n{len(WARNINGS)} avisos durante o build:")
        for w in WARNINGS:
            print(" -", w)


if __name__ == "__main__":
    main()
