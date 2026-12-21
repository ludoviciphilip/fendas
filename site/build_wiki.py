#!/usr/bin/env python3
"""
build_wiki.py — gerador estático da Wiki Fendas (pt-BR).

Lê as fontes de verdade do mod (addon/src, addon/BP, addon/RP, docs/) e gera um
site estático em site/public/, com tema "souls-like" escuro. Usa apenas a
biblioteca padrão do Python 3 + Pillow (PIL) para imagens.

Rodar:  python3 site/build_wiki.py   (a partir da raiz do repo, ou de qualquer lugar)
"""
from __future__ import annotations
import json, os, re, sys, html, shutil, warnings
from pathlib import Path

try:
    from PIL import Image
    HAVE_PIL = True
except Exception:
    HAVE_PIL = False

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


ATTR_NAMES = {"vig": "Vigor", "fol": "Fôlego", "men": "Mente", "for": "Força", "des": "Destreza", "int": "Inteligência", "fe": "Fé"}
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
    t = read(ADDON / "src" / "classes" / "abilities.ts") or ""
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
    return mobs


# --------------------------------------------------------------------------------------
# Receitas (addon/BP/recipes/*.json)
# --------------------------------------------------------------------------------------

def parse_recipes():
    recipes = []
    rdir = ADDON / "BP" / "recipes"
    if not rdir.is_dir():
        warn("addon/BP/recipes não encontrado")
        return recipes
    for f in sorted(rdir.glob("*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            rk = next((k for k in d if k.startswith("minecraft:recipe")), None)
            if not rk:
                warn(f"receita {f.name}: tipo desconhecido")
                continue
            r = d[rk]
            ident = r["description"]["identifier"]
            result = r.get("result", {})
            result_item = result.get("item") if isinstance(result, dict) else (result[0].get("item") if result else None)
            result_count = result.get("count", 1) if isinstance(result, dict) else 1
            ingredients = []
            if "pattern" in r:
                key = r.get("key", {})
                for sym, info in key.items():
                    item = info.get("item") if isinstance(info, dict) else None
                    count = sum(row.count(sym) for row in r["pattern"])
                    if item:
                        ingredients.append({"item": item, "count": count})
            elif "ingredients" in r:
                for ing in r["ingredients"]:
                    ingredients.append({"item": ing.get("item"), "count": ing.get("count", 1)})
            recipes.append({"id": ident, "result": result_item, "result_count": result_count,
                             "tags": r.get("tags", []), "ingredients": ingredients, "kind": rk.split(":")[-1]})
        except Exception as e:
            warn(f"receita {f.name}: falha ao parsear ({e})")
    return recipes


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


def md_to_html(md: str) -> str:
    lines = md.replace("\r\n", "\n").split("\n")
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
            slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
            out.append(f'<h{lvl} id="{slug}">{md_inline(text)}</h{lvl}>')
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


def build_race_renders(races: list[dict]):
    out_dir = OUT / "assets" / "renders"
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_dir = ASSETS_SRC / "renders"
    cache_dir.mkdir(parents=True, exist_ok=True)
    for r in races:
        name = f"raca_{r['id']}"
        dst = out_dir / f"{name}.png"
        cached = cache_dir / f"{name}.png"
        if cached.exists():
            shutil.copy(cached, dst)
            r["render"] = f"assets/renders/{name}.png"
            continue
        geo = ADDON / "RP" / "models" / "entity" / f"npc_{r['id']}_r0.geo.json"
        tex = ADDON / "RP" / "textures" / "entity" / "npc" / f"{r['id']}_r0.png"
        sheet = out_dir / f"{name}_sheet.png"
        if try_render_geo(geo, tex, sheet):
            crop_front_view(sheet, dst)
            sheet.unlink(missing_ok=True)
            shutil.copy(dst, cached)
            r["render"] = f"assets/renders/{name}.png"
        else:
            warn(f"sem render para raça {r['id']} (modelo/textura ausente) — página sem imagem")
            r["render"] = None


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


def build_concept_images():
    """Converte docs/concept/ref_raw/*.webp -> jpg ~1000px de largura."""
    out_dir = OUT / "assets" / "concept"
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_dir = ASSETS_SRC / "concept"
    cache_dir.mkdir(parents=True, exist_ok=True)
    src_dir = DOCS / "concept" / "ref_raw"
    mapping = {}
    if not src_dir.is_dir():
        return mapping
    for f in sorted(src_dir.glob("*.webp")):
        name = f.stem + ".jpg"
        dst = out_dir / name
        cached = cache_dir / name
        if cached.exists():
            shutil.copy(cached, dst)
            mapping[f.stem] = f"assets/concept/{name}"
            continue
        if HAVE_PIL:
            try:
                im = Image.open(f).convert("RGB")
                if im.width > 1000:
                    ratio = 1000 / im.width
                    im = im.resize((1000, int(im.height * ratio)))
                im.save(dst, "JPEG", quality=85)
                shutil.copy(dst, cached)
                mapping[f.stem] = f"assets/concept/{name}"
            except Exception as e:
                warn(f"falha ao converter imagem de conceito {f.name}: {e}")
        else:
            warn("Pillow ausente: pulando conversão de imagens de conceito")
    return mapping


NPC_ROLES = [("mercador", "Mercador"), ("mestre", "Mestre de Ofício"), ("missoes", "Doador de Missões"),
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
            "devorador_selva", "matriarca_ninho", "vagoneta_devoradora", "rainha_mel_cristal"]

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
    ("primeiros-passos", "Primeiros Passos", "🧭"),
    ("combate", "Combate", "⚔️"),
    ("builds", "Builds", "🪄"),
    ("oficios", "Ofícios", "🔨"),
    ("itens", "Itens", "🎒"),
    ("armas", "Armas & Catalisadores", "🗡"),
    ("habilidades", "Habilidades", "✨"),
    ("origens", "Origens", "🎭"),
    ("racas", "Povos (Raças)", "👥"),
    ("receitas", "Receitas", "📜"),
    ("inimigos", "Inimigos & Criaturas", "💀"),
    ("arquipelago", "O Arquipélago", "☁️"),
    ("mundo-vivo", "O Mundo Vivo", "🌲"),
    ("estruturas", "Estruturas", "🏛"),
    ("missoes", "Missões", "📯"),
    ("galeria", "Galeria de Arte", "🖼"),
    ("comandos", "Comandos", "⌨"),
]

# Seção -> banner (procura site/assets/banners/<chave>.jpg; cai para arte de conceito abaixo).
BANNER_SECTION = {
    "index": "inicio", "primeiros-passos": "primeiros-passos", "combate": "combate",
    "builds": "builds", "oficios": "oficios", "arquipelago": "arquipelago",
    "mundo-vivo": "mundo-vivo", "inimigos": "bestiario",
}
BANNER_FALLBACK_CONCEPT = {
    "inicio": "shadar_village_1", "primeiros-passos": "herdeiro_village_1", "combate": "enemy_bandit_captain_1",
    "builds": "enemy_sieged_king_1", "oficios": "forjado_village_1", "arquipelago": "arq_colmeias_lineup_1",
    "mundo-vivo": "feerico_village_1", "bestiario": "arq_matriarca_ninho_1",
}
BANNER_FALLBACK_SLUG = {
    "racas": "shadar_lineup_1", "armas": "enemy_cult_cleric_1", "habilidades": "enemy_ice_guardian_1",
    "origens": "ventano_lineup_1", "receitas": "forjado_village_1", "estruturas": "herdeiro_village_1",
    "missoes": "enemy_sieged_king_1",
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
            return concept_imgs[key]
        return None
    key = BANNER_FALLBACK_SLUG.get(slug)
    if key and key in concept_imgs:
        return concept_imgs[key]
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
figure.fig img{width:100%;border:1px solid var(--border);border-radius:8px;display:block}
figure.fig figcaption{font-family:var(--sans);font-size:.82rem;color:var(--ink-dim);margin-top:.45rem;text-align:center}
.concept-img{max-width:100%;border:1px solid var(--border);border-radius:6px;margin:.6rem 0;transition:transform .2s}
.gallery-item{position:relative;overflow:hidden;border-radius:8px;border:1px solid var(--border)}
.gallery-item img{width:100%;display:block;transition:transform .35s}
.gallery-item:hover img{transform:scale(1.06)}
.gallery-item .cap{position:absolute;left:0;right:0;bottom:0;padding:.5rem .7rem;font-family:var(--sans);font-size:.78rem;
  color:var(--ink);background:linear-gradient(0deg,rgba(0,0,0,.85),transparent)}
.npc-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(112px,1fr));gap:.8rem;margin:1rem 0}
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
  {f'<img class="hero-bg" src="{banner_url}" alt="">' if banner_url else ""}
  <div class="overlay"></div>
  <div class="hero-inner">
    <h1>🗡 Wiki Fendas</h1>
    <p class="subtitle">Um RPG cooperativo soulslike para Minecraft Bedrock — povos, origens, combate de stamina e o Arquipélago Celeste.</p>
  </div>
</div>"""
    else:
        crumb_title = html.escape(title)
        breadcrumbs = f'<div class="breadcrumbs"><a href="index.html">Início</a> › {crumb_title}</div>'
        hero_or_banner = (
            f'<div class="page-banner"><img src="{banner_url}" alt=""><div class="overlay"></div>'
            f'<h1 class="banner-title">{crumb_title}</h1></div>'
            if banner_url else ""
        )

    if slug == "index":
        body_html = re.sub(r"^\s*<h1[^>]*>.*?</h1>", "", body_html, count=1)

    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} — Wiki Fendas</title>
<style>{CSS}</style>
</head>
<body>
<div class="layout">
  <aside class="sidebar">
    <h2>🗡 Wiki Fendas</h2>
    <div class="ver">versão do mod: v{version}</div>
    <input id="search" type="search" placeholder="Buscar na wiki...">
    <div id="search-results"></div>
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
<script>{SEARCH_JS}</script>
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

    # ---- Itens ----
    rows = []
    for it in ctx["items"]:
        icon = f'<img class="item-icon" src="{it["icon_rel"]}" alt="">' if it.get("icon_rel") else ""
        rows.append(f"<tr><td>{icon}{html.escape(it['name'])}</td><td><code>{it['id']}</code></td><td>{it['stack']}</td></tr>")
    body = f"""<h1>Itens</h1>
<p>Lista gerada a partir de <code>addon/BP/items/*.json</code> ({len(ctx['items'])} itens), com ícones extraídos de
<code>addon/RP/textures/items/</code> (upscale nearest-neighbor 16px → 64px).</p>
<table><tr><th>Item</th><th>ID</th><th>Empilhamento</th></tr>{''.join(rows)}</table>"""
    pages["itens"] = ("Itens", body)

    # ---- Armas & catalisadores ----
    weapons, catalysts, base_weapons = ctx["weapons"], ctx["catalysts"], ctx["base_weapons"]
    icon_by_id = {it["id"]: it["icon_rel"] for it in ctx["items"] if it.get("icon_rel")}
    FAMILY_GLYPH = {"sword": "⚔️", "axe": "🪓", "mace": "🔨", "spear": "🔱", "trident": "🔱", "bow": "🏹", "fists": "👊"}
    FAMILY_REPRESENTATIVE = {"sword": "fendas:celeste_sword", "axe": "fendas:runic_axe",
                              "mace": "fendas:dawn_mace", "spear": "fendas:gale_spear"}

    def weapon_icon_html(item_id: str) -> str:
        icon = icon_by_id.get(item_id)
        if icon:
            return f'<img class="weapon-icon" src="{icon}" alt="">'
        return ""

    def family_icon_html(kind: str) -> str:
        rep_id = FAMILY_REPRESENTATIVE.get(kind)
        icon = icon_by_id.get(rep_id) if rep_id else None
        if icon:
            return f'<img class="weapon-icon" src="{icon}" alt="">'
        return f'<div class="weapon-glyph">{FAMILY_GLYPH.get(kind, "🗡")}</div>'

    w_cards = "".join(
        f'<div class="card">{weapon_icon_html(w["id"])}<h3 class="with-icon">{html.escape(w["name"])}</h3>'
        f'<p><code>{w["id"]}</code> · família: {w["kind"]}</p><p>{scaling_html(w["sc"])}</p></div>'
        for w in weapons
    )
    base_rows = "".join(
        f'<tr><td>{family_icon_html(w["kind"])}{html.escape(w["name"])}</td><td>{scaling_html(w["sc"])}</td></tr>'
        for w in base_weapons
    )
    c_cards = "".join(
        f'<div class="card">{weapon_icon_html(c["id"])}<h3 class="with-icon">{html.escape(c["name"])}</h3><p><code>{c["id"]}</code> · tipo: {c["kind"]}'
        + (f' · custo ×{c["costMult"]}' if c.get("costMult") else "") + f'</p><p>{scaling_html(c["sc"])}</p></div>'
        for c in catalysts
    )
    body = f"""<h1>Armas & Catalisadores</h1>
<p>Escalonamento de dano: letras <strong>E–S+</strong> por atributo (quanto melhor a letra, mais o atributo multiplica o dano/potência).
Extraído de <code>addon/src/build/scaling.ts</code> (<code>CUSTOM_WEAPONS</code>, <code>CATALYSTS</code>, <code>WEAPON_SCALING</code>).</p>
<h2>Armas próprias do Fendas</h2>
<div class="grid">{w_cards}</div>
<h2>Famílias de arma (base)</h2>
<table><tr><th>Família</th><th>Escalonamento</th></tr>{base_rows}</table>
<h2>Catalisadores</h2>
<p>Cajado = feitiços · Selo = milagres · qualquer um dos dois = encantamentos.</p>
<div class="grid">{c_cards}</div>"""
    pages["armas"] = ("Armas & Catalisadores", body)

    # ---- Habilidades ----
    skills, origin_skill, origin_kit, ability_names = ctx["skills"], ctx["origin_skill"], ctx["origin_kit"], ctx["ability_names"]
    skill_cards = []
    for s in skills:
        req = ", ".join(f"{ATTR_NAMES.get(k,k)} {v}" for k, v in s["req"].items()) or "—"
        extra = []
        if s.get("weapon"):
            extra.append(f"arma exigida: {s['weapon']}")
        if s.get("art"):
            extra.append("Cinza de Guerra (presa à arma, não ocupa vaga de Memória)")
        if s.get("mp"):
            extra.append(f"custo: {s['mp']} mana")
        if s.get("st"):
            extra.append(f"custo: {s['st']} stamina")
        extra_html = f"<p>{'; '.join(extra)}</p>" if extra else ""
        skill_cards.append(f"""<div class="card"><h3>{html.escape(s['name'])} <span class="tag-school sc-{s['school']}">{SCHOOL_NAMES.get(s['school'], s['school'])}</span></h3>
<p>{html.escape(s['desc'])}</p><p>Requisitos: {req}</p>{extra_html}</div>""")
    body = f"""<h1>Habilidades (Memória)</h1>
<p>Sistema sem classes: qualquer personagem pode aprender qualquer habilidade (pergaminhos, kits de origem, chefes).
Para <strong>equipar e usar</strong> é preciso ter os atributos pedidos e, nas magias, o catalisador certo na mão.
3 vagas de Memória ativas + níveis 10/20/30/40 + Pedras da Memória (até 4). Fonte: <code>addon/src/build/memory.ts</code> (SKILLS) +
<code>addon/src/classes/abilities.ts</code> (nomes/descrições).</p>
<div class="grid">{''.join(skill_cards)}</div>"""
    pages["habilidades"] = ("Habilidades", body)

    # ---- Origens ----
    origins = ctx["origins"]
    o_cards = []
    for o in origins:
        attrs = ", ".join(f"{ATTR_NAMES.get(k,k)} +{v}" for k, v in o["attrs"].items())
        ab_list = "".join(f"<li><strong>{html.escape(a['name'])}</strong> — {html.escape(a['desc'])}</li>" for a in o["abilities"])
        kit = ", ".join(f"<code>{k}</code>" for k in o["kit"]) or "—"
        o_cards.append(f"""<div class="card"><h3>{html.escape(o['name'])} <span class="badge">{o['role']}</span></h3>
<p><em>{html.escape(o['fantasy'])}</em></p>
<p>Atributos iniciais: {attrs}</p>
<p>Passiva: {html.escape(o['passive'])}</p>
<p>Kit inicial: {kit}</p>
<p>Habilidades (desbloqueio nos níveis 1/5/10/15):</p><ul>{ab_list}</ul></div>""")
    body = f"""<h1>Origens</h1>
<p>A Origem define atributos iniciais, passiva e o kit (arma/catalisador) de partida — qualquer habilidade
pode ser aprendida depois por qualquer Origem. Fonte: <code>addon/src/classes/defs.ts</code> (CLASSES) +
<code>ORIGIN_KIT</code>/<code>ORIGIN_SKILL</code> de <code>build/memory.ts</code>.</p>
<div class="grid">{''.join(o_cards)}</div>"""
    pages["origens"] = ("Origens", body)

    # ---- Raças ----
    races = ctx["races"]
    npc_portraits = ctx["npc_portraits"]
    r_cards = []
    for r in races:
        attrs = ", ".join(f"{ATTR_NAMES.get(k,k)} {'+' if v>=0 else ''}{v}" for k, v in r["attrs"].items()) or "—"
        traits = "".join(f"<li><strong>{html.escape(t[0])}</strong> — {html.escape(t[1])}</li>" for t in r["traits"])
        shop_rows = "".join(
            f"<tr><td>{html.escape(s['name'])}</td><td><code>{s['item']}</code></td><td>{s['amount']}</td><td>{s['price']} Penas Celestes</td><td>{s['rep'] or '—'}</td></tr>"
            for s in r["shop"]
        )
        img = f'<img class="render-img" src="{r["render"]}" alt="{html.escape(r["name"])}">' if r.get("render") else ""
        npcs = npc_portraits.get(r["id"], [])
        npc_html = ""
        if npcs:
            npc_items = "".join(
                f'<div class="npc-item"><img src="{path}" alt="{html.escape(r["name"])} — {label}" loading="lazy">'
                f'<div class="lbl">{html.escape(label)}</div></div>'
                for role, label, path in npcs
            )
            npc_html = f'<h4>NPCs do povo</h4><div class="npc-grid">{npc_items}</div>'
        r_cards.append(f"""<div class="card"><h3>{html.escape(r['name'])}</h3>
{img}
<p><em>{html.escape(r['tagline'])}</em></p>
<p>{html.escape(r['lore'])}</p>
<p>Atributos iniciais: {attrs}</p>
<p>Habilidade racial (Emblema): <code>{r['ability']}</code></p>
<p>Lar: {html.escape(r['home'])}</p>
<h4>Traços</h4><ul>{traits}</ul>
<h4>Loja</h4><table><tr><th>Item</th><th>ID</th><th>Qtd.</th><th>Preço</th><th>Reputação mín.</th></tr>{shop_rows}</table>
{npc_html}
</div>""")
    # Galeria "Povos e seus NPCs" — os 36 NPCs (6 povos × 6 papéis) num grid único com nome do papel
    all_npc_items = []
    for r in races:
        for role, label, path in npc_portraits.get(r["id"], []):
            all_npc_items.append(
                f'<div class="npc-item"><img src="{path}" alt="{html.escape(r["name"])} — {label}" loading="lazy">'
                f'<div class="lbl"><span class="race">{html.escape(r["name"])}</span>{html.escape(label)}</div></div>'
            )
    povos_npcs_section = f"""<h2 id="povos-e-seus-npcs">Povos e seus NPCs</h2>
<p>Cada povo tem 6 papéis de NPC fixos no vilarejo: Mercador, Mestre de Ofício, Doador de Missões e dois Moradores,
além do Guarda. Retratos 3/4 renderizados a partir de <code>addon/RP/models/entity/npc_&lt;raça&gt;_r0..r5.geo.json</code>.</p>
<div class="npc-grid">{''.join(all_npc_items)}</div>"""
    body = f"""<h1>Povos (Raças)</h1>
<p>6 povos jogáveis. Fonte: <code>addon/src/races/defs.ts</code>. Imagens renderizadas a partir dos modelos
(<code>addon/RP/models/entity/npc_&lt;raça&gt;_r0.geo.json</code>) com <code>addon/scripts/render_geo.py</code>.</p>
{''.join(r_cards)}
{povos_npcs_section}"""
    pages["racas"] = ("Povos (Raças)", body)

    # ---- Receitas ----
    recipes = ctx["recipes"]
    rec_rows = []
    for r in recipes:
        ing = ", ".join(f"{i['count']}× <code>{i['item']}</code>" for i in r["ingredients"]) or "—"
        rec_rows.append(f"<tr><td><code>{r['result']}</code> ×{r['result_count']}</td><td>{ing}</td><td>{', '.join(r['tags']) or '—'}</td></tr>")
    body = f"""<h1>Receitas</h1>
<p>Extraídas de <code>addon/BP/recipes/*.json</code> ({len(recipes)} receitas).</p>
<table><tr><th>Resultado</th><th>Ingredientes</th><th>Bancada</th></tr>{''.join(rec_rows)}</table>"""
    pages["receitas"] = ("Receitas", body)

    # ---- Inimigos ----
    mobs = ctx["mobs"]
    boss_renders = ctx["boss_renders"]
    boss_lore = ctx["boss_lore"]
    boss_set = set(BOSS_IDS)
    common_mobs = [m for m in mobs if m["id"] not in boss_set]
    boss_mobs = [m for m in mobs if m["id"] in boss_set]
    m_cards = []
    for m in common_mobs:
        drops = "".join(f"<li><code>{d['item']}</code> ({int(d['chance']*100)}%, {d['min']}–{d['max']})</li>" for d in m["drops"])
        img = f'<img class="render-img" src="{m["render"]}" alt="{html.escape(m["name"])}">' if m.get("render") else ""
        m_cards.append(f"""<div class="card"><h3>{html.escape(m['name'])}</h3>{img}
<p>Entidade base: <code>{m['type']}</code> · multiplicador de vida ×{m['hpmul']} · dano ×{m['dmgmul']} · postura máx. {m['postmax'] if m.get('postmax') is not None else '—'} · XP {m['xp']}</p>
{'<p>Drops:</p><ul>' + drops + '</ul>' if drops else ''}</div>""")
    boss_cards = []
    for bid in BOSS_IDS:
        m = next((mm for mm in boss_mobs if mm["id"] == bid), None)
        if not m:
            continue
        drops = "".join(f"<li><code>{d['item']}</code> ({int(d['chance']*100)}%, {d['min']}–{d['max']})</li>" for d in m["drops"])
        img = boss_renders.get(bid) or m.get("render")
        img_html = f'<img src="{img}" alt="{html.escape(m["name"])}" loading="lazy">' if img else ""
        lore_raw = boss_lore.get(bid, "")
        lore_html = md_to_html(lore_raw) if lore_raw else ""
        boss_cards.append(f"""<div class="card boss-card"><div>{img_html}</div><div>
<h3>{html.escape(m['name'])}</h3>
<div class="boss-meta">Entidade: <code>{m['type']}</code> · vida ×{m['hpmul']} · dano ×{m['dmgmul']} ·
postura máx. {m['postmax'] if m.get('postmax') is not None else '—'} · XP {m['xp']}</div>
{'<p>Drops:</p><ul>' + drops + '</ul>' if drops else ''}
<div class="boss-lore">{spoiler('Fases, telegrafias e papel no combate (spoiler)', lore_html) if lore_html else ''}</div>
</div></div>""")
    bestiario_md = read(DOCS / "concept" / "bestiario_arquipelago.md") or ""
    inimigos_md = read(DOCS / "concept" / "inimigos.md") or ""
    concept_imgs = ctx["concept_images"]
    bestiario_gallery = "".join(
        f'<img class="concept-img" src="{concept_imgs[k]}" alt="{k}">' for k in concept_imgs if k.startswith("arq_")
    )
    enemy_gallery = "".join(
        f'<img class="concept-img" src="{concept_imgs[k]}" alt="{k}">' for k in concept_imgs if k.startswith("enemy_")
    )
    body = f"""<h1>Inimigos & Criaturas</h1>
<p>Lista gerada a partir de <code>addon/src/realm/mobs.ts</code> (MOBS) — {len(mobs)} tipos — com renders dos modelos
próprios do Fendas quando disponíveis. Lore e conceito vêm de <code>docs/concept/bestiario_arquipelago.md</code> e
<code>docs/concept/inimigos.md</code>.</p>
<h2>Chefes e mini-chefes</h2>
<p>Os 8 chefes do jogo, modelados à mão no Blockbench (ver <code>art/blockbench/</code>) e renderizados em 3/4 com
luz de estúdio.</p>
{''.join(boss_cards)}
<h2>Inimigos comuns</h2>
<div class="grid">{''.join(m_cards)}</div>
<h2>Referências visuais — bestiário do Arquipélago</h2>
<div class="grid">{bestiario_gallery}</div>
<h2>Referências visuais — inimigos do Overworld</h2>
<div class="grid">{enemy_gallery}</div>
<h2>Lore do bestiário do Arquipélago</h2>
{spoiler('Lore completa (bestiário do Arquipélago)', md_to_html(bestiario_md))}
<h2>Notas de design — inimigos do Mundo Vivo</h2>
{md_to_html(inimigos_md)}"""
    pages["inimigos"] = ("Inimigos & Criaturas", body)

    # ---- Estruturas ----
    estruturas_md = read(DOCS / "concept" / "estruturas.md") or ""
    concept_imgs = ctx["concept_images"]
    races = ctx["races"]
    village_caps = {
        "herdeiro": "Vilarejo raro dos Herdeiros", "feerico": "Clareira fúngica dos Feéricos",
        "shadar": "Torres de blackstone dos Shadar", "mudapele": "Acampamento selvagem dos Mudapeles",
        "ventano": "Posto cliffside dos Ventano", "forjado": "Oficina de cobre dos Forjados",
    }
    village_items = []
    for r in races:
        key = f"{r['id']}_village_1"
        if key in concept_imgs:
            cap = village_caps.get(r["id"], r["name"])
            village_items.append(f'<figure><img src="{concept_imgs[key]}" alt="{html.escape(cap)}" loading="lazy"><figcaption>{html.escape(cap)}</figcaption></figure>')
    dungeon_keys = {
        "av_dungeon_templo_flutuante_1": "Templo Flutuante — masmorra do Arquipélago",
        "arq_mina_lineup_1": "Mina Flutuante — masmorra de túneis e trilhos",
        "arq_ninho_lineup_1": "Ninho Partido — masmorra de falésias e ninhos",
        "enemy_sieged_king_1": "Castelo em Ruínas — arena do Rei Sitiado",
        "enemy_ice_guardian_1": "Cripta de Neve — arena do Guardião de Gelo",
        "enemy_jungle_devourer_1": "Templo da Selva — arena do Devorador da Selva",
        "enemy_cult_cleric_1": "Cripta cultista — arena da Clériga Corrompida",
    }
    dungeon_items = []
    for key, cap in dungeon_keys.items():
        if key in concept_imgs:
            dungeon_items.append(f'<figure><img src="{concept_imgs[key]}" alt="{html.escape(cap)}" loading="lazy"><figcaption>{html.escape(cap)}</figcaption></figure>')
    body = f"""<h1>Estruturas</h1>
<h2>Vilarejos raros por povo</h2>
<p>Cada povo gera um vilarejo raro próprio (~1 a cada 1500 blocos), com arquitetura e paleta exclusivas.</p>
<div class="structure-gallery">{''.join(village_items)}</div>
<h2>Masmorras e castelo</h2>
<p>Cada tema de masmorra tem um chefe ou mini-chefe próprio no fim (ver <a href="inimigos.html">Inimigos & Criaturas</a>).</p>
<div class="structure-gallery">{''.join(dungeon_items)}</div>
{md_to_html(estruturas_md)}"""
    pages["estruturas"] = ("Estruturas", body)

    # ---- Missões ----
    quests_md = read(DOCS / "concept" / "side-quests.md") or ""
    body = f"""<h1>Missões</h1>
<p>Fonte: <code>docs/concept/side-quests.md</code> + <code>addon/src/quests/side_quests.ts</code>.</p>
{spoiler('Conteúdo completo das cadeias de missão (contém spoilers de enredo)', md_to_html(quests_md))}"""
    pages["missoes"] = ("Missões", body)

    # ---- Galeria de Arte ----
    concept_imgs = ctx["concept_images"]
    gallery_captions = {
        "herdeiro_lineup_1": "Herdeiros — povo humano, vida simples de vilarejo",
        "feerico_lineup_1": "Feéricos — pequena corte da fada do musgo e orvalho",
        "shadar_lineup_1": "Shadar — elfos-sombra de correntes e tatuagens rúnicas",
        "mudapele_lineup_1": "Mudapeles — metamorfos ferais com máscaras de osso",
        "ventano_lineup_1": "Ventano — sacerdotes do vento com mantos de pena",
        "forjado_lineup_1": "Forjados — golens de pedra e cobre com núcleo de cristal",
        "herdeiro_village_1": "Vilarejo raro dos Herdeiros",
        "feerico_village_1": "Clareira fúngica dos Feéricos",
        "shadar_village_1": "Torres de blackstone dos Shadar",
        "mudapele_village_1": "Acampamento selvagem dos Mudapeles",
        "ventano_village_1": "Posto cliffside dos Ventano",
        "forjado_village_1": "Oficina de cobre dos Forjados",
        "enemy_bandit_captain_1": "Capitão bandido — mini-chefe do Overworld",
        "enemy_cult_cleric_1": "Clériga corrompida — mini-chefe cultista",
        "enemy_ice_guardian_1": "Guardião de gelo — mini-chefe de masmorra",
        "enemy_jungle_devourer_1": "Devorador da selva — mini-chefe de templo",
        "enemy_dune_worm_1": "Verme das dunas — ameaça do deserto",
        "enemy_sieged_king_1": "O Rei Sitiado — chefe de castelo",
        "av_region_bosque_de_nuvem_1": "Bosque de Nuvem — região do Arquipélago",
        "av_region_campos_de_pena_1": "Campos de Pena — região do Arquipélago",
    }
    gallery_items = []
    for key, rel in concept_imgs.items():
        if key.startswith("arq_"):
            continue
        if key in gallery_captions:
            cap = gallery_captions[key]
        else:
            pretty = re.sub(r"_\d+$", "", key).replace("av_region_", "").replace("_", " ")
            cap = pretty[:1].upper() + pretty[1:]
        gallery_items.append(f'<div class="gallery-item"><img src="{rel}" alt="{html.escape(cap)}" loading="lazy"><div class="cap">{html.escape(cap)}</div></div>')
    body = f"""<h1>Galeria de Arte Conceitual</h1>
<p>Arte de conceito usada para guiar a direção visual do Fendas (souls-like sombrio, dourado <code>#d4af37</code> e
ciano-tempestade <code>#5fe1ff</code>) — povos, vilarejos raros e inimigos mini-chefe. Ver também a
<a href="inimigos.html">galeria do bestiário do Arquipélago</a> na página de Inimigos.</p>
<div class="grid">{''.join(gallery_items)}</div>"""
    pages["galeria"] = ("Galeria de Arte", body)

    return pages


def build_search_index(pages: dict):
    entries = []
    for slug, (title, body) in pages.items():
        text = re.sub(r"<[^>]+>", " ", body)
        text = re.sub(r"\s+", " ", text).strip()
        entries.append({"u": f"{slug}.html", "t": title, "b": text[:4000]})
    return entries


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "assets").mkdir(exist_ok=True)

    version = get_version()
    items = parse_items()
    build_item_icons(items)
    weapons, catalysts, base_weapons = parse_weapons_catalysts()
    skills, origin_skill, origin_kit, ability_names = parse_skills()
    origins = parse_origins(origin_skill, origin_kit, ability_names)
    races = parse_races()
    build_race_renders(races)
    mobs = parse_mobs()
    build_mob_renders(mobs)
    recipes = parse_recipes()
    concept_images = build_concept_images()
    npc_portraits = build_npc_portraits(races)
    boss_renders, boss_lore = build_boss_renders(mobs)

    ctx = dict(version=version, items=items, weapons=weapons, catalysts=catalysts, base_weapons=base_weapons,
               skills=skills, origin_skill=origin_skill, origin_kit=origin_kit, ability_names=ability_names,
               origins=origins, races=races, mobs=mobs, recipes=recipes, concept_images=concept_images,
               npc_portraits=npc_portraits, boss_renders=boss_renders, boss_lore=boss_lore)

    pages = build_pages(ctx)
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
        html_out = page_shell(slug, title, body, version, search_entries, concept_images)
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
