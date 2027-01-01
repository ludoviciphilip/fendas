"""Páginas de jogo da Wiki Fendas: receitas, magias, catalisadores, armaduras, armas, técnicas e itens.

Tudo sai do código do mod. Receitas, itens e blocos nascem em `addon/scripts/gen_assets.py` e `gen_blocks.py`
na montagem do pacote e quase nada deles está no Git: este módulo roda os dois numa pasta temporária (só
precisam do Pillow) e lê o que eles escrevem. Assim o checkout limpo do CI mostra a mesma lista do jogo.
"""
from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    from PIL import Image
except Exception:
    Image = None

SITE = Path(__file__).resolve().parent
REPO = SITE.parent
ADDON = REPO / "addon"
SRC = ADDON / "src"
CONCEPT = REPO / "docs" / "concept"
OUT = SITE / "public"

_warn = print


def init(warn):
    global _warn
    _warn = warn


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8")
    except Exception as e:
        _warn(f"não consegui ler {p}: {e}")
        return ""


def achar(padrao: str, texto: str, oque: str, flags=re.S):
    m = re.search(padrao, texto, flags)
    if not m:
        _warn(f"não encontrei no código: {oque}")
    return m


def num(v) -> str:
    return f"{round(float(v), 2):g}".replace(".", ",")


def seg(ticks) -> str:
    return f"{num(float(ticks) / 20)} s"


def sem_cor(s: str) -> str:
    return re.sub(r"§.", "", s)


STR = r'"((?:[^"\\]|\\.)*)"'


def texto(s: str) -> str:
    return s.replace('\\"', '"').replace("\\n", " ")


def campo(nome: str, obj: str):
    m = re.search(rf"\b{nome}:\s*{STR}", obj)
    return texto(m.group(1)) if m else None


def campo_n(nome: str, obj: str):
    m = re.search(rf"\b{nome}:\s*(-?\d+(?:\.\d+)?)\b", obj)
    return float(m.group(1)) if m else None


# ======================================================================================
# Nomes
# ======================================================================================
MC = {
    "stick": "Graveto", "stone_bricks": "Tijolos de pedra", "feather": "Pena", "lapis_lazuli": "Lápis-lazúli", "ender_pearl": "Pérola do Fim",
    "gold_ingot": "Lingote de ouro", "gold_nugget": "Pepita de ouro", "book": "Livro", "string": "Linha",
    "leather": "Couro", "amethyst_shard": "Fragmento de ametista", "iron_nugget": "Pepita de ferro",
    "gunpowder": "Pólvora", "copper_ingot": "Lingote de cobre", "redstone": "Pó de redstone", "iron_ingot": "Lingote de ferro",
    "flint_and_steel": "Pederneira e aço", "dark_oak_log": "Tronco de carvalho escuro", "spruce_log": "Tronco de pinheiro",
    "copper_block": "Bloco de cobre", "lightning_rod": "Para-raios", "redstone_block": "Bloco de redstone",
    "diamond": "Diamante", "iron_block": "Bloco de ferro", "blast_furnace": "Alto-forno", "piston": "Pistão",
    "netherite_ingot": "Lingote de netherite", "netherite_upgrade_smithing_template": "Molde de melhoria de netherite",
    "glass_bottle": "Frasco de vidro", "apple": "Maçã", "red_mushroom": "Cogumelo vermelho", "sugar": "Açúcar",
    "iron_sword": "Espada de ferro", "shield": "Escudo", "bow": "Arco", "arrow": "Flecha", "leather_chestplate": "Túnica de couro",
    "golden_apple": "Maçã dourada", "bread": "Pão", "emerald": "Esmeralda", "honeycomb": "Favo de mel", "bone": "Osso",
    "coal": "Carvão", "torch": "Tocha", "cooked_beef": "Bife", "golden_carrot": "Cenoura dourada", "experience_bottle": "Frasco de experiência",
    "honey_bottle": "Frasco de mel", "glowstone_dust": "Pó de pedra luminosa", "amethyst_block": "Bloco de ametista",
    "iron_axe": "Machado de ferro", "name_tag": "Etiqueta", "lead": "Guia", "saddle": "Sela", "ender_eye": "Olho do Fim",
    "cooked_porkchop": "Carne de porco assada", "glow_berries": "Bagas luminosas", "slime_ball": "Bola de gosma",
    "phantom_membrane": "Membrana de phantom", "rabbit_foot": "Pé de coelho", "spider_eye": "Olho de aranha",
    "sweet_berries": "Bagas doces", "carrot": "Cenoura", "potato": "Batata", "wheat": "Trigo", "compass": "Bússola", "map": "Mapa",
    "cookie": "Biscoito", "mushroom_stew": "Ensopado de cogumelos", "pumpkin_pie": "Torta de abóbora", "clock": "Relógio",
    "spyglass": "Luneta", "bucket": "Balde", "flint": "Pederneira", "obsidian": "Obsidiana", "quartz": "Quartzo",
    "snowball": "Bola de neve", "dark_oak_planks": "Tábuas de carvalho escuro", "ice": "Gelo", "packed_ice": "Gelo compactado", "blue_ice": "Gelo azul", "nautilus_shell": "Concha de náutilo",
    "totem_of_undying": "Totem da imortalidade", "anvil": "Bigorna", "crossbow": "Besta", "fishing_rod": "Vara de pesca",
    "raw_copper": "Cobre bruto", "raw_iron": "Ferro bruto", "raw_gold": "Ouro bruto", "amethyst_cluster": "Aglomerado de ametista",
    "lantern": "Lanterna", "soul_lantern": "Lanterna das almas", "campfire": "Fogueira", "cobweb": "Teia",
    "oak_planks": "Tábuas de carvalho", "purple_wool": "Lã roxa", "blue_wool": "Lã azul",
}
TAGS = {"minecraft:planks": "Qualquer tábua", "minecraft:stone_tool_materials": "Pedregulho, ardósia-abissal ou pedra-negra"}
MATERIAL_ARMA = ["madeira", "pedra", "cobre", "ferro", "ouro", "diamante", "netherite"]
TIPO_DANO = {"fisico": "Físico", "distancia": "À distância", "sagrado": "Sagrado", "trevas": "Trevas", "fogo": "Fogo",
             "gelo": "Gelo", "tempestade": "Tempestade", "arcano": "Arcano"}
FAMILIA = {"sword": "Espada", "axe": "Machado", "dagger": "Adaga", "katana": "Katana", "greatsword": "Espadona",
           "shortsword": "Espada curta", "hatchet": "Machadinha", "gauntlet": "Luvas", "halberd": "Alabarda",
           "mace": "Maça", "scythe": "Foice", "spear": "Lança", "trident": "Tridente", "fists": "Punhos", "bow": "Arco", "gun": "Arma de fogo",
           "melee": "Qualquer arma corpo a corpo"}
CHEFE = {"rei_sitiado": ("O Rei Sitiado", "Castelo em Ruínas"), "capitao_bandido": ("Capitão Bandido", "Forte de Bandidos"),
         "cleriga_corrompida": ("Clériga Corrompida", "Cripta Afundada"), "guardiao_gelo": ("Guardião de Gelo", "Cripta de Neve"),
         "devorador_selva": ("Devorador da Selva", "Templo da Selva"), "verme_dunas": ("Verme das Dunas", "Mina do Deserto"),
         "zefira": ("Zéfira", "Arquipélago Celeste"),
         "reitor": ("O Reitor", "ala em ruínas da Academia"), "tres_irmas": ("As Três Irmãs", "Coven"),
         "experimento": ("O Experimento", "Laboratório"), "ator": ("O Último Ator", "Anfiteatro")}


def chefe_de(c: str) -> tuple[str, str]:
    """(nome, lugar) de um chefe; chefe que a wiki ainda não conhece avisa e não derruba a montagem."""
    if c not in CHEFE:
        _warn(f"chefe sem nome na wiki: {c}")
        return (c.replace("_", " ").capitalize(), "lugar ainda sem nome")
    return CHEFE[c]


# ======================================================================================
# Dados gerados (itens, blocos, receitas)
# ======================================================================================
def gerados() -> tuple[dict, dict, dict]:
    """(itens {id: {nome, stack, file}}, blocos {id: nome}, receitas {id: json})."""
    itens, blocos, receitas = {}, {}, {}
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        shutil.copytree(ADDON / "scripts", t / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        for s in ("gen_assets.py", "gen_blocks.py"):
            r = subprocess.run([sys.executable, str(t / "scripts" / s)], capture_output=True, text=True, timeout=240)
            if r.returncode:
                _warn(f"{s} falhou: {r.stderr.strip().splitlines()[-1:]}")
        # o que está no Git entra primeiro; o recém-gerado vence
        for base in (ADDON, t):
            for f in sorted((base / "BP" / "items").glob("*.json")):
                mi = json.loads(f.read_text(encoding="utf-8"))["minecraft:item"]
                c = mi.get("components", {})
                nome = c.get("minecraft:display_name", {}).get("value")
                if nome:
                    itens[mi["description"]["identifier"]] = {"nome": nome, "stack": c.get("minecraft:max_stack_size", 64), "file": f.stem}
            for f in sorted((base / "BP" / "recipes").glob("*.json")):
                d = json.loads(f.read_text(encoding="utf-8"))
                k = next(k for k in d if k.startswith("minecraft:recipe"))
                receitas[d[k]["description"]["identifier"].split(":")[-1]] = (k.split(":")[-1], d[k])
        for f in sorted((t / "RP" / "texts").glob("pt_BR.lang")):
            blocos.update({f"fendas:{a}": b.strip() for a, b in re.findall(r"^tile\.fendas:(\w+)\.name=([^\n#\t]+)", read(f), re.M)})
    if not receitas:
        _warn("nenhuma receita gerada")
    return itens, blocos, receitas


# ======================================================================================
# Leitura do TypeScript
# ======================================================================================
def constantes(arquivos: list) -> dict[str, str]:
    """NOME ou OBJ.id -> texto, para os registros que não escrevem o id na linha."""
    out: dict = {}
    for f in arquivos:
        t = read(f)
        for n, v in re.findall(r'\bconst (\w+)(?:: string)? = "(\w+)";', t):
            out[n] = v
        for n, v in re.findall(r'\bexport const (\w+) = \{\s*id: "(\w+)",', t):
            out[f"{n}.id"] = v
    return out


def texto_modelo(d: str, t: str) -> str:
    """Resolve o `${...}` dos textos em modelo com os números do próprio código."""
    veu = read(SRC / "magia" / "veu_dados.ts")

    def vale(m):
        e = m.group(1).strip()
        r = re.fullmatch(r"reservaDoVeu\((\d)\)", e)
        if r:
            lista = re.search(r"\breserva: \[([^\]]+)\]", veu)
            if lista:
                return lista.group(1).split(",")[int(r.group(1)) - 1].strip()
        c = re.search(rf"\bconst {re.escape(e)} = (\d+(?:\.\d+)?)\b", t) if re.fullmatch(r"\w+", e) else None
        if c:
            return c.group(1).replace(".", ",")
        _warn(f"texto de habilidade com conta que a wiki não sabe fazer: {e}")
        return ""

    return re.sub(r"\$\{([^{}]*)\}", vale, d)


def tecnicas_tiro() -> dict:
    """{id: {arma, nome, st, cd, aprende}} das técnicas próprias de arcos e armas de fogo."""
    t = read(SRC / "build" / "tecnicas_tiro.ts")
    L = re.findall(r'^    t\("(\w+)", "(\w+)", "([^"]+)", \d+, (\d+), (\d+)(, false)?\),', t, re.M)
    if not L:
        _warn("técnicas de arcos e armas de fogo não encontradas")
    return {i: {"arma": f"fendas:{a}", "nome": n, "st": float(st), "cd": float(cd), "aprende": not falso} for i, a, n, st, cd, falso in L}


def habilidades() -> dict:
    """{id: {name, desc, mp, st, cd (ticks), mps (mana por segundo)}} de tudo que o jogo registra."""
    out: dict = {}
    todos = [f for f in sorted(SRC.rglob("*.ts")) if "test" not in f.parts]
    ids = constantes(todos)
    for f in todos:
        t = read(f)
        for m in re.finditer(rf'\bid:\s*(?:"(\w+)"|([A-Z_]+(?:\.id)?)),(?:[ \t]*//[^\n]*)?\s*(?:(?:raca|ordem|provacao):[^\n]*\n\s*)*name:\s*{STR}', t):
            ident = m.group(1) or ids.get(m.group(2))
            if not ident:
                continue
            sub = t[m.start(): m.start() + 1600]
            fim = re.search(r"\bcast\s*[:(]", sub)
            sub = sub[: fim.start()] if fim else sub
            desc = campo("desc", sub)
            if desc is None:
                modelo = re.search(r"\bdesc:\s*`([^`]*)`", sub)
                desc = texto_modelo(modelo.group(1), t) if modelo else None
            if desc and ident not in out:
                cd = campo_n("cd", sub)
                nomeado = re.search(r"\bcd: ([A-Z_]+(?:\.cd)?)\b", sub)
                mp = campo_n("mp", sub)
                veu = re.search(r"\bm(?:p|ana): VEU\.mana", sub)
                if veu or "VEU.cd" in sub:
                    dados = read(SRC / "magia" / "veu_dados.ts")
                    mp, cd = campo_n("mana", dados), campo_n("cd", dados)
                if cd is None and nomeado:
                    valor = re.search(rf"\bconst {re.escape(nomeado.group(1))} = (\d+)", t)
                    cd = float(valor.group(1)) if valor else None
                campo_obj = re.search(r"\bcd: ([A-Z_]+)\.(\w+)\b", sub)
                if cd is None and campo_obj:
                    obj = re.search(rf"\bconst {campo_obj.group(1)}\b[^=]*= \{{(.*?)\n\}};", t, re.S)
                    cd = campo_n(campo_obj.group(2), obj.group(1)) if obj else None
                if ident == "constelacao" or (cd is None and "cd: cdDe" not in sub):
                    fechada = re.search(r"\bdescanso: (\d+),", t) if ident == "constelacao" else None
                    cd = float(fechada.group(1)) if fechada else cd
                out[ident] = {"name": texto(m.group(3)), "desc": desc, "mp": mp, "st": campo_n("st", sub), "cd": cd}
        for m in re.finditer(rf'\bregistra\(\s*"(\w+)",\s*{STR}', t):
            x = tecnicas_tiro().get(m.group(1))
            if x:
                out.setdefault(m.group(1), {"name": x["nome"], "desc": texto(m.group(2)), "mp": None, "st": x["st"], "cd": x["cd"]})
        for m in re.finditer(rf'\b(?:def|propria)\("(\w+)",\s*{STR},\s*{STR},\s*(\d+),\s*(\d+)', t):
            out.setdefault(m.group(1), {"name": texto(m.group(2)), "desc": texto(m.group(3)), "mp": None, "st": float(m.group(4)), "cd": float(m.group(5))})
    cont = read(SRC / "magia" / "continuas.ts")
    for m in re.finditer(rf'^\s*\["(\w+)", (\w+), (\d+), {STR}\],', cont, re.M):
        ident, const, mp, desc = m.groups()
        c = achar(rf'const {const}: Continua = \{{\s*nome: "([^"]+)",\s*mana: (\d+)', cont, f"contínua {ident}")
        if c:
            out[ident] = {"name": c.group(1), "desc": texto(desc), "mp": float(mp), "st": None, "cd": 40.0, "mps": float(c.group(2))}
    lua = read(SRC / "magia" / "lua_viuva.ts")
    l = achar(r'export const LUA = \{.*?nome: "([^"]+)".*?mana: (\d+),\s*descanso: (\d+),', lua, "Lua da Viúva")
    d = achar(rf"ABILITIES\.set\(LUA\.id, \{{.*?desc: {STR}", lua, "texto da Lua da Viúva")
    if l and d:
        out["lua_viuva"] = {"name": l.group(1), "desc": texto(d.group(1)), "mp": float(l.group(2)), "st": None, "cd": float(l.group(3))}
    custos_sustentados(out)
    for h in out.values():
        h["desc"] = limpa_desc(h["desc"])
    return out


def custos_sustentados(out: dict) -> None:
    """Magias que se sustentam fora de continuas.ts: custo para começar e por segundo."""
    real = read(SRC / "magia" / "realidade.ts")
    c = {k: dict((a, float(b)) for a, b in re.findall(r"(\w+): ([\d.]+)", v))
         for k, v in re.findall(r"^  (ponte|mao|flutuar|voar): \{(.*?)\},", real, re.M)}
    if len(c) != 4:
        _warn("não encontrei no código: custos de ponte, mão e voo")
        return
    tr = achar(r"TRILHA_MANA = ([\d.]+)", read(SRC / "magia" / "elementos.ts"), "mana da trilha de gelo")
    au = achar(r"\bmana: ([\d.]+),", read(SRC / "magia" / "selos.ts"), "mana da Coluna de Aurora")
    mao = [v for k, v in c["mao"].items() if k != "inicio"]
    linhas = {
        "ponte_mana": (c["ponte"]["inicio"], f"a partir de {num(c['ponte']['base'])} por segundo, mais quanto maior a ponte"),
        "mao_mana": (c["mao"]["inicio"], f"{num(min(mao))} a {num(max(mao))} por segundo, conforme o que carrega"),
        "flutuar": (c["flutuar"]["inicio"], f"{num(c['flutuar']['base'])} por segundo"),
        "voar": (c["voar"]["inicio"], f"{num(c['voar']['base'])} por segundo, {num(c['voar']['base'] + c['voar']['rapido'])} acelerando"),
    }
    for ident, (inicio, resto) in linhas.items():
        if ident in out:
            out[ident]["mp"], out[ident]["por_segundo"] = inicio, resto
    for ident, m in (("trilha_gelo", tr), ("coluna_aurora", au)):
        if ident in out and m:
            out[ident]["por_segundo"] = f"{num(m.group(1))} por segundo"


def limpa_desc(d: str) -> str:
    """Tira as contas que alguns textos do jogo ainda mostram."""
    d = re.sub(r"\s*\d+ × \d+ × potência\.", "", d)
    d = re.sub(r" Dano \d+ × (?:arma|arco)(?: por flecha)?\.", "", d)
    d = re.sub(r" Dano \d+ × arma e ", " Causa ", d)
    d = re.sub(r": dano \d+ × arma, ", ": ", d)
    d = d.replace("(root + 2 de dano/s)", "(prende no lugar e causa 2 de dano por segundo)")
    d = d.replace(" Dano por tick.", "").replace("0,6× dano da arma", "com 60% do dano da arma").replace("(2,5× em elites/chefes)", "(2,5 vezes em elites e chefes)")
    d = re.sub(r"\bDano (\d+(?:,\d+)?) × potência", r"Causa \1 de dano", d)
    return re.sub(r"\s*× (potência|arma|arco)", "", d)


def skills() -> dict:
    t = read(SRC / "build" / "memory.ts")
    m = achar(r"export const SKILLS: Record<string, SkillMeta> = \{(.*?)\n\};", t, "SKILLS")
    out = {}
    for s in re.finditer(r"^  (\w+): \{ (school: .*?) \},$", m.group(1) if m else "", re.M):
        ident, corpo = s.groups()
        req = dict((k, int(v)) for k, v in re.findall(r"(\w+): (\d+)", (re.search(r"req: \{(.*?)\}", corpo) or [None, ""])[1]))
        out[ident] = {"school": campo("school", corpo), "weapon": campo("weapon", corpo), "req": req,
                      "base": campo_n("base", corpo) or 0, "art": "art: true" in corpo}
    return out


def dominios() -> dict:
    """id da magia -> domínio (o "sinal" do código)."""
    t = read(SRC / "magia" / "sinais.ts")
    m = achar(r"export const SINAL_DE: Record<string, Sinal> = \{(.*?)\n\};", t, "SINAL_DE")
    out = dict(re.findall(r'(\w+): "(\w+)"', m.group(1) if m else ""))
    for f in (SRC / "magia").glob("*.ts"):
        out.update(dict(re.findall(r'^registraSinal\("(\w+)", "(\w+)"\)', read(f), re.M)))
    return out


def forcas() -> tuple[dict, dict]:
    """(id -> força, força -> ticks de conjuração)."""
    t = read(SRC / "magia" / "forcas.ts")
    tm = achar(r"export const TEMPOS: Record<Forca, number> = \{(.*?)\}", t, "TEMPOS")
    tempos = {k: int(v) for k, v in re.findall(r"(\w+): (\d+)", tm.group(1) if tm else "")}
    de = {}
    for f, ids in re.findall(r'^  (barreira|rapida|forte|suprema): "([^"]+)",', t, re.M):
        for i in ids.split():
            de[i] = f
    return de, tempos


FORCA_NOME = {"barreira": "barreira", "rapida": "rápida", "media": "média", "forte": "forte", "suprema": "suprema"}
DOMINIOS = [
    ("fogo", "Fogo"), ("agua", "Água"), ("gelo", "Gelo"), ("raio", "Raio"), ("realidade", "Arcano e Realidade"),
    ("luz", "Luz"), ("sombra", "Sombra"), ("bencao", "Bênçãos"), ("maldicao", "Maldições"), ("necromancia", "Necromancia"),
    ("tempo", "Tempo"), ("vida", "Vida"), ("ilusao", "Ilusão"), ("transmutacao", "Transmutação"), ("adivinhacao", "Adivinhação"),
    ("cancao", "Canções"),
]
def atributos() -> dict[str, str]:
    m = achar(r"export const ATTR_NAMES: Record<AttrKey, string> = \{(.*?)\};", read(SRC / "core" / "data.ts"), "nomes dos atributos")
    return dict(re.findall(r'(\w+): "([^"]+)"', m.group(1))) if m else {}


ATTR = atributos()
ESCOLA = {"feitico": ("Feitiço", "cajado ou varinha"), "milagre": ("Milagre", "selo"), "encantamento": ("Encantamento", "cajado, varinha ou selo"),
          "cancao": ("Canção", "instrumento"), "aprendiz": ("Magia de Aprendiz", "cajado, varinha, selo ou instrumento")}


def preco(m: dict) -> int:
    top = max(m["req"].values() or [0])
    return int(15 + max(0, top - 8) * 2 + (10 if m["art"] else 0))


def requisito(m: dict) -> str:
    return ", ".join(f"{ATTR.get(k, k)} {v}" for k, v in m["req"].items()) or "nenhum"


def onde_aprende(j) -> dict[str, tuple[str, str]]:
    """{magia: (lugar, frase)}, a mesma conta de addon/src/magia/onde_aprende.ts."""
    t = read(SRC / "magia" / "onde_aprende.ts")
    basicas = re.findall(r'"(\w+)"', achar(r"const BASICAS = \[(.*?)\];", t, "magias básicas do Mercador").group(1))
    corte = int(achar(r"v \?\? 0\)\) <= (\d+)\) return \"mercador\"", t, "exigência máxima das magias do Mercador").group(1))
    extra = float(achar(r"exclusiva\(id\) \? ([\d.]+) : 1", t, "acréscimo das exclusivas").group(1))
    premio = {sk: ch for ch, sk in re.findall(r'(\w+): "(\w+)"', achar(r"SUPREMA_DO_CHEFE[^=]*= \{(.*?)\};", read(SRC / "magia" / "supremas.ts"), "supremas dos chefes").group(1))}
    mestre = {"feitico": "Ventanos", "encantamento": "Shadar-kai ou dos Forjados", "milagre": "Feéricos", "cancao": "Feéricos", "aprendiz": "Ventanos"}
    fortes, _ = forcas()
    out = {}
    for i, m in j.skills.items():
        if m["school"] not in ESCOLA:
            continue
        p, povo = preco(m), mestre[m["school"]]
        if fortes.get(i) == "suprema":
            if i in premio:
                como = f"primeira vitória contra {chefe_de(premio[i])[0]}"
            else:
                como = {"meteoro": "prova final da Academia de Magia", "tempestade": "fundo da ala em ruínas da Academia de Magia"}.get(i, "")
                if not como:
                    como = "explorando o mundo"
            out[i] = ("suprema", f"Não está à venda. Uma por jogador: {como}")
        elif i in basicas or max([0, *m["req"].values()]) <= corte:
            out[i] = ("mercador", f"Mercador do Santuário e Mestre dos {povo}: {p} Penas")
        elif m["school"] == "milagre":
            out[i] = ("milagre", f"Mestre dos {povo}: {p} Penas")
        elif fortes.get(i) == "forte":
            out[i] = ("academia", f"Só na Academia de Magia: aula de {int(p * extra + .5)} Penas")
        else:
            out[i] = ("academia", f"Academia de Magia ou Mestre dos {povo}: {p} Penas")
    return out


def bloco_academia(j) -> str:
    """Desenho aprovado e a construção de verdade (painel da direita da prévia de art/vilas)."""
    f = REPO / "art" / "vilas" / "previews" / "academia_dia.png"
    obra = ""
    if f.exists() and Image:
        dst = OUT / "assets" / "magia" / "academia_no_jogo.jpg"
        dst.parent.mkdir(parents=True, exist_ok=True)
        im = Image.open(f).convert("RGB")
        im = im.crop((im.width // 2 + 6, 18, im.width - 2, im.height - 8))
        im.save(dst, "JPEG", quality=84, optimize=True, progressive=True)
        leg = "Academia de Magia: a construção do jogo"
        obra = (f'<figure class="shot desenho"><a class="zoom" href="assets/magia/{dst.name}" data-cap="{leg}"><img src="assets/magia/{dst.name}" alt="{leg}" '
                f'width="{im.width}" height="{im.height}" loading="lazy"></a><figcaption>{leg} (render, fora do jogo)</figcaption></figure>')
    else:
        _warn("prévia da Academia ausente")
    return f'<div class="grid">{j.conceito("magia_mundo/academia_1_1.webp", "Academia de Magia: arte conceitual", 900)}{obra}</div>'


def precos_pocoes() -> dict[str, int]:
    t = read(SRC / "ui" / "menu.ts")
    return {f"fendas:pocao_{i}": int(p) for i, p in re.findall(r'\["(\w+)", "Poção[^"]*", (\d+)\]', t)}


def lista_loja() -> dict:
    """Preço fixo, em Penas Celestes, do que o Mercador vende (fora os pergaminhos e Cinzas)."""
    t = read(SRC / "ui" / "menu.ts")
    m = achar(r"const SHOP: LinhaLoja\[\] = \[(.*?)\n\];", t, "loja do Mercador")
    corpo = m.group(1) if m else ""
    out = {f"fendas:{i}": int(p) for i, p in re.findall(r'\["(\w+)", "[^"]+", (\d+)\]', corpo) if not i.startswith(("cura_", "mana", "folego"))}
    for _, p, ident in re.findall(r'\["([^"]*)", (\d+), "textures/items/(\w+)"', corpo):
        out[f"fendas:{ident}"] = int(p)
    for p, n in re.findall(r'\["Chave de Expedição Nv (\d)", (\d+),', corpo)[::-1]:
        out[f"chave:{p}"] = int(n)
    for nome, ident in (("Fragmento de Fenda", "fragmento_fenda"), ("Cristal de Brisa", "cristal_brisa")):
        x = achar(rf'\["{nome}", (\d+),', corpo, f"preço de {nome}")
        if x:
            out[f"fendas:{ident}"] = int(x.group(1))
    return out


def varinhas() -> list[dict]:
    t = read(SRC / "magia" / "varinhas_dados.ts")
    nums = {k: float(v) for k, v in re.findall(r"^  (\w+): ([\d.]+),$", t, re.M)}
    m = achar(r"export const VARINHAS: Varinha\[\] = \[(.*?)\n\];", t, "VARINHAS")
    out = []
    for bloco in re.split(r"(?=id: \"fendas:varinha_)", m.group(1) if m else "")[1:]:
        p = re.search(r"price: (?:VARINHA\.)?(\w+)", bloco).group(1)
        sc = re.search(r"sc: \{(.*?)\}", bloco).group(1)
        out.append({"id": campo("id", bloco), "nome": campo("name", bloco), "sc": dict(re.findall(r'(\w+): "([^"]+)"', sc)),
                    "preco": int(nums.get(p, 0)), "chefe": campo("chefe", bloco), "efeito": campo("efeito", bloco)})
    return out


def artefatos() -> list[dict]:
    t = read(SRC / "magia" / "artefatos_dados.ts")
    p = achar(r"PRECO_ARTEFATO = (\d+)", t, "preço dos artefatos")
    geral = int(p.group(1)) if p else 0
    bloco = achar(r"export const ARTEFATOS: Artefato\[\] = \[(.*?)\n\];", t, "ARTEFATOS")
    out = []
    for linha in (bloco.group(1) if bloco else "").splitlines():
        if not linha.strip().startswith("{"):
            continue
        ident = campo("id", linha) or ("fendas:artefato_arcano" if "id: CENTELHA" in linha else None)
        nome, el = campo("nome", linha), campo("el", linha)
        if not (ident and nome and el):
            _warn(f"artefato que a wiki não soube ler: {linha.strip()[:60]}")
            continue
        historia = campo("historia", linha)
        preco = campo_n("preco", linha)
        out.append({"id": ident, "el": el, "nome": nome, "chefe": campo("chefe", linha), "historia": historia,
                    "lugar": campo("lugar", linha), "lore": campo("lore", linha), "preco": 0 if historia else int(preco or geral)})
    return out


def vassouras() -> tuple[list[dict], dict]:
    t = read(SRC / "magia" / "vassouras_dados.ts")
    lista = [{"id": f"fendas:item_vassoura_{tp}", "tipo": tp, "nome": n, "preco": int(p), "nivel": int(nv), "traco": d}
             for tp, n, p, nv, d in re.findall(r'v\("(\w+)", "([^"]+)", (\d+), (\d+), "([^"]+)"\)', t)]
    m = achar(r"export const VOO = \{(.*?)\n\};", t, "números do voo")
    voo = {k: float(v) for k, v in re.findall(r"^  (\w+): ([\d.]+),", m.group(1) if m else "", re.M)}
    return lista, voo


def armaduras() -> dict:
    t = read(SRC / "realm" / "armaduras_dados.ts")
    conj = json.loads(achar(r"export const CONJUNTOS: .*?\}> = (\{.*?\n\});", t, "CONJUNTOS").group(1))
    mats = json.loads(achar(r"export const MATERIAIS_CHEFE: .*?= (\{.*?\n\});", t, "MATERIAIS_CHEFE").group(1))
    a = read(SRC / "realm" / "armaduras.ts")
    hab = {i: (n, texto(d)) for i, n, d in re.findall(rf'^  (\w+): \{{ nome: "([^"]+)", desc: {STR},', a, re.M)}
    forja = {q: dict(zip(("mat", "ferro", "dima", "penas"), map(int, v)))
             for q, *v in re.findall(r"^  (elmo|peito|calca|bota): \{ mat: (\d+), ferro: (\d+), dima: (\d+), penas: (\d+) \},", a, re.M)}
    pv = achar(r"MATERIAL_POR_VITORIA = (\d+)", a, "material por vitória")
    tr = read(SRC / "realm" / "trajes.ts")
    ids = dict(re.findall(r'\b([A-Z]+) = "(mago_\w+)"', tr))
    pecas = {}
    for const, corpo in re.findall(r"^  \[([A-Z]+)\]: \{\n(.*?)^  \},", tr, re.M | re.S):
        pecas[ids.get(const, const)] = {q: texto(n) for q, n in re.findall(r'(elmo|peito|calca|bota): \["([^"]+)",', corpo)}
    return {"conj": conj, "mats": mats, "hab": hab, "forja": forja, "vitoria": int(pv.group(1)) if pv else 0, "pecas": pecas}


def especiais() -> dict:
    """arma especial -> chefe que a guarda."""
    t = read(SRC / "world" / "dungeons.ts")
    m = achar(r"export const LAR_ESPECIAIS: Record<string, string\[\]> = \{(.*?)\n\};", t, "LAR_ESPECIAIS")
    out = {}
    for chefe, ids in re.findall(r"^  (\w+): \[(.*?)\],", m.group(1) if m else "", re.M):
        for i in re.findall(r'"([\w:]+)"', ids):
            out[i] = chefe
    return out


# ======================================================================================
# Contexto
# ======================================================================================
A_DESCOBRIR = {"fendas:ultimo_sineiro": "tres_badaladas"}


class Jogo:
    def __init__(self):
        self.itens, self.blocos, self.receitas = gerados()
        self.hab = habilidades()
        self.skills = skills()
        # prêmios que se descobrem jogando: nem o item nem a técnica dele aparecem na wiki
        for item, tecnica in A_DESCOBRIR.items():
            self.itens.pop(item, None)
            self.skills.pop(tecnica, None)
            self.hab.pop(tecnica, None)
        self.arm = armaduras()
        for i, c in self.arm["conj"].items():
            if c.get("roupa"):
                for q, n in self.arm["pecas"].get(i, {}).items():
                    self.itens.setdefault(f"fendas:arm_{i}_{q}", {"nome": n, "stack": 1, "file": f"arm_{i}_{q}"})
            if "material" not in c:
                continue
            for q, n in (("elmo", "Elmo"), ("peito", "Peitoral"), ("calca", "Calças"), ("bota", "Botas")):
                self.itens.setdefault(f"fendas:arm_{i}_{q}", {"nome": f"{n}: {c['nome']}", "stack": 1, "file": f"arm_{i}_{q}"})
        for m, v in self.arm["mats"].items():
            self.itens.setdefault(m, {"nome": v["nome"], "stack": 64, "file": m.split(":")[1]})
        self.vassouras, self.voo = vassouras()
        for v in self.vassouras:
            self.itens.setdefault(v["id"], {"nome": v["nome"], "stack": 1, "file": v["id"].split(":")[1]})
        self.varinhas = varinhas()
        self.artefatos = artefatos()
        self.loja = lista_loja()
        self.loja.update({v["id"]: v["preco"] for v in self.varinhas + self.artefatos + self.vassouras if v["preco"]})
        self.especiais = especiais()
        self.onde = onde_aprende(self)
        self._icones: dict = {}
        faltam = sorted(i for i in self.skills if i not in self.hab)
        if faltam:
            _warn(f"habilidades sem texto: {faltam}")

    # ---------------- nomes e ícones ----------------
    def nome(self, ident: str) -> str:
        if ident in TAGS:
            return TAGS[ident]
        ns, _, base = ident.partition(":")
        if ns == "fendas":
            if ident in self.itens:
                return self.itens[ident]["nome"]
            if ident in self.blocos:
                return self.blocos[ident]
        elif base in MC:
            return MC[base]
        _warn(f"item sem nome em português: {ident}")
        return base.replace("_", " ")

    def icone(self, ident: str) -> str | None:
        """Ícone do próprio mod (nunca textura do Minecraft)."""
        if not ident.startswith("fendas:"):
            return None
        if ident in self._icones:
            return self._icones[ident]
        base = ident.split(":")[1]
        rp = ADDON / "RP" / "textures"
        src = next((p for p in (rp / "items" / f"{base}.png", rp / "blocks" / f"fendas_{base}.png", rp / "blocks" / f"fendas_{base}_side.png") if p.exists()), None)
        rel = None
        if src and Image:
            dst = OUT / "assets" / "icons" / f"{base}.png"
            dst.parent.mkdir(parents=True, exist_ok=True)
            im = Image.open(src).convert("RGBA")
            k = max(1, 64 // max(im.size))
            im.resize((im.width * k, im.height * k), Image.NEAREST).save(dst)
            rel = f"assets/icons/{base}.png"
        self._icones[ident] = rel
        return rel

    def chip(self, ident: str) -> str:
        i = self.icone(ident)
        img = f'<img class="mini" src="{i}" alt="" loading="lazy">' if i else icone_mc(ident, True)
        return f"{img}{esc(self.nome(ident))}"

    def conceito(self, rel: str, legenda: str, largura: int = 560) -> str:
        """Desenho aprovado de docs/concept, reduzido na montagem."""
        f = CONCEPT / rel
        if not f.exists() or not Image:
            _warn(f"desenho ausente: {rel}")
            return ""
        nome = re.sub(r"[/.]", "_", rel) + ".jpg"
        dst = OUT / "assets" / "magia" / nome
        dst.parent.mkdir(parents=True, exist_ok=True)
        im = Image.open(f).convert("RGB")
        im.thumbnail((largura, largura))
        im.save(dst, "JPEG", quality=80, optimize=True, progressive=True)
        return (f'<figure class="shot desenho"><a class="zoom" href="assets/magia/{nome}" data-cap="{esc(legenda)}">'
                f'<img src="assets/magia/{nome}" alt="{esc(legenda)}" width="{im.width}" height="{im.height}" loading="lazy"></a>'
                f"<figcaption>{esc(legenda)}</figcaption></figure>")


def tabela(cabeca: list[str], linhas: list[list[str]]) -> str:
    h = "".join(f"<th>{c}</th>" for c in cabeca)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in l) + "</tr>" for l in linhas)
    return f"<table><tr>{h}</tr>{b}</table>"


def chips(pares) -> str:
    return '<nav class="chips" aria-label="Seções">' + "".join(f'<a href="#{a}">{b}</a>' for a, b in pares) + "</nav>"


def fatos(pares) -> str:
    return '<dl class="stats">' + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in pares) + "</dl>"


# ======================================================================================
# Receitas
# ======================================================================================
def celula(j: Jogo, ident: str | None, classe: str = "", rotulo: str = "") -> str:
    if ident is None and not rotulo:
        return '<span class="cel vazia"></span>'
    if rotulo:
        return f'<span class="cel {classe}">{esc(rotulo)}</span>'
    nome = j.nome(ident)
    i = j.icone(ident)
    if i:
        return f'<span class="cel {classe}" title="{esc(nome)}"><img src="{i}" alt="{esc(nome)}" loading="lazy"></span>'
    return f'<span class="cel {classe}" title="{esc(nome)}">{icone_mc(ident) or esc(nome)}</span>'


_MC = json.loads((Path(__file__).resolve().parent / "icones_mc.json").read_text(encoding="utf-8"))


def icone_mc(ident: str, mini: bool = False) -> str:
    """Ícone de item do Minecraft: endereço no repositório oficial da Mojang, sem cópia. Se a imagem falhar, aparece o nome."""
    arqs = _MC["icones"].get(ident.split(":")[-1])
    if not arqs:
        return ""
    nome = esc(MC.get(ident.split(":")[-1]) or TAGS.get(ident, ""))
    troca = "" if mini else ' onerror="this.closest(\'.cel\').textContent=this.closest(\'.cel\').title"'
    img = lambda a, c="", alt="": f'<img{c} src="{_MC["base"]}{a}" alt="{alt}" loading="lazy" referrerpolicy="no-referrer"{troca or " onerror=" + chr(34) + "this.remove()" + chr(34)}>'
    if len(arqs) == 1:
        return img(arqs[0], ' class="mini mc"' if mini else ' class="mc"', "" if mini else nome)
    faces = "".join(img(a, f' class="f{i}"', nome if i == 0 and not mini else "") for i, a in enumerate(arqs))
    return f'<span class="cubo{" mini" if mini else ""}">{faces}</span>'


def ingrediente(v) -> str:
    return v.get("item") or v.get("tag") if isinstance(v, dict) else v


def grade(j: Jogo, rid: str, r: tuple, titulo: str | None = None, material: str | None = None, ids: list | None = None, nota: str = "") -> str:
    """Uma receita de bancada em 3×3. `material` troca o ingrediente "M" por um rótulo genérico."""
    tipo, d = r
    res = d["result"]["item"] if isinstance(d["result"], dict) else d["result"]
    n = d["result"].get("count", 1) if isinstance(d["result"], dict) else 1
    celulas = []
    if tipo == "recipe_shaped":
        pad = [l.ljust(3) for l in d["pattern"]] + ["   "] * (3 - len(d["pattern"]))
        for linha in pad:
            for s in linha:
                if s == " ":
                    celulas.append(celula(j, None))
                elif material and s == "M":
                    celulas.append(celula(j, "x", "mat", material))
                else:
                    celulas.append(celula(j, ingrediente(d["key"][s])))
        usados = [(ingrediente(v), sum(l.count(s) for l in d["pattern"])) for s, v in d["key"].items() if not (material and s == "M")]
        if material:
            usados.insert(0, (None, sum(l.count("M") for l in d["pattern"])))
        forma = ""
    else:
        ings = [ingrediente(v) for v in d["ingredients"]]
        celulas = [celula(j, i) for i in ings] + [celula(j, None)] * (9 - len(ings))
        usados = [(i, ings.count(i)) for i in dict.fromkeys(ings)]
        forma = " Em qualquer posição."
    lista = ", ".join(f"{q}× {esc(j.nome(i)) if i else material.lower()}" for i, q in usados)
    ferro = next((f"fendas:{i}" for i in ids or [] if i.endswith("_ferro")), None) if material else None  # a de ferro representa todas
    saida = celula(j, ferro or (None if material else res), "saida", titulo if material and not ferro else "")
    quantos = f" ×{n}" if n > 1 else ""
    return (f'<article class="card craft" data-receitas="{" ".join(ids or [rid])}"><h3>{esc(titulo or j.nome(res))}{quantos}</h3>'
            f'<div class="bancada"><div class="grade">{"".join(celulas)}</div><span class="seta">→</span>{saida}</div>'
            f'<p class="leva">{lista}.{forma}{nota}</p></article>')


def pagina_receitas(j: Jogo) -> str:
    R = j.receitas
    usadas: set = set()

    def bloco(ids):
        out = []
        for i in ids:
            if i not in R:
                _warn(f"receita esperada não existe: {i}")
                continue
            usadas.add(i)
            out.append(grade(j, i, R[i]))
        return '<div class="receitas">' + "".join(out) + "</div>"

    armas: dict[str, list] = {}
    ferraria: list = []
    for rid, (tipo, d) in R.items():
        m = re.match(rf"(\w+)_({'|'.join(MATERIAL_ARMA)})$", rid)
        if not m or m.group(1) == "escudo":  # escudo_ferro não é arma por material
            continue
        (ferraria.append(rid) if tipo == "recipe_smithing_transform" else armas.setdefault(m.group(1), []).append(rid))
    cards = []
    for arma, ids in sorted(armas.items(), key=lambda a: j.nome(f"fendas:{a[0]}_ferro")):
        ids.sort(key=lambda i: MATERIAL_ARMA.index(i.rsplit("_", 1)[1]))
        base = f"{arma}_ferro" if f"{arma}_ferro" in R else ids[0]
        formas = {json.dumps(R[i][1]["pattern"]) for i in ids}
        if len(formas) != 1:
            _warn(f"{arma}: o desenho da receita muda com o material")
        usadas.update(ids)
        titulo = j.nome(f"fendas:{base}").rsplit(" de ", 1)[0]
        icones = "".join(f'<img class="mini" src="{j.icone(f"fendas:{i}")}" alt="{esc(j.nome(f"fendas:{i}"))}" title="{esc(j.nome(f"fendas:{i}"))}" loading="lazy">'
                         for i in ids if j.icone(f"fendas:{i}"))
        cards.append(grade(j, base, R[base], titulo, "Material", ids, f'</p><p class="leva">{icones}'))
    mats = []
    exemplo = sorted(armas.get("katana") or next(iter(armas.values()), []), key=lambda i: MATERIAL_ARMA.index(i.rsplit("_", 1)[1]))
    for i in exemplo:
        chave = ingrediente(R[i][1]["key"]["M"])
        mats.append([j.nome(f"fendas:{i}").rsplit(" de ", 1)[1], icone_mc(chave, True) + esc(j.nome(chave))])

    netherite = ""
    if ferraria:
        usadas.update(ferraria)
        d = R[sorted(ferraria)[0]][1]
        pecas = [(d["template"], "Molde"), ("fendas:katana_diamante", "Arma de diamante"), (d["addition"], "Netherite")]
        cels = "".join(celula(j, i) if i else celula(j, "x", "mat", r) for i, r in pecas)
        lista = "".join(f"<li>{j.chip(f'fendas:{i}')}</li>" for i in sorted(ferraria))
        netherite = (f'<h2 id="netherite">Netherite, na bancada de ferraria</h2>'
                     f'<article class="card craft" data-receitas="{" ".join(sorted(ferraria))}"><h3>Melhoria para netherite</h3>'
                     f'<div class="bancada"><div class="grade ferraria">{cels}</div><span class="seta">→</span>{celula(j, "fendas:katana_netherite", "saida")}</div>'
                     f'<p class="leva">Molde de melhoria de netherite, a arma de diamante e 1 lingote de netherite. No exemplo, a katana.</p></article>'
                     f"<p>Vale para estas armas:</p><ul class=\"colunas\">{lista}</ul>")

    essenciais = bloco(["emblema", "diario", "fragmento_fenda"])
    catal = bloco(["cajado_aprendiz", "selo_sagrado", "varinha_aprendiz", "artefato_arcano"])
    pocoes = bloco([i for i in R if i.startswith("pocao_")])
    inst = bloco([i for i in R if re.match(r"(violino|tambores|sinos|harpa)_", i)])
    trajes = bloco([i for i in sorted(R) if i.startswith("mago_")])
    tiro = bloco(["arco_curto", "arco_longo", "besta_manivela", "flecha_fogo", "flecha_gelo", "flecha_fumaca", "revolver_engrenagens", "pistola", "mosquete", "bacamarte", "repetidor", "rifle_bobina", "bala_chumbo", "celula_raio"])
    transporte = bloco(["item_vassoura_bruxa"])
    escudos = bloco(["escudo_madeira", "escudo_ferrado", "escudo_ferro", "escudo_broquel", "escudo_cavaleiro", "escudo_torre"])
    resto = sorted(i for i in R if i not in usadas)
    blocos = bloco(resto)
    for i in resto:
        if f"fendas:{i}" not in j.blocos:
            _warn(f"receita sem grupo (caiu em Blocos): {i}")
    faltou = sorted(set(R) - usadas)
    if faltou:
        _warn(f"receitas fora da página: {faltou}")

    return f"""<h1>Receitas e como conseguir</h1>
<p>Os itens básicos do Fendas são feitos na bancada. São <strong>{len(R)} receitas</strong>. O que não tem receita está na
tabela <a href="#como-conseguir">Como conseguir</a>. Passe o mouse num ícone para ver o nome do item.</p>
<p class="leva">Ícones de itens do Minecraft: Mojang, exibidos a partir do repositório oficial. O Fendas não é um produto oficial do Minecraft.</p>
{chips([("essenciais", "Essenciais"), ("catalisadores", "Catalisadores"), ("instrumentos", "Instrumentos"), ("trajes", "Traje do Viajante"), ("escudos", "Escudos"), ("transporte", "Transporte"), ("pocoes", "Poções"), ("armas", "Armas"), ("netherite", "Netherite"), ("tiro", "Tiro e munição"), ("blocos", "Blocos"), ("como-conseguir", "Como conseguir")])}
<h2 id="essenciais">Itens essenciais</h2>{essenciais}
<h2 id="catalisadores">Catalisadores básicos</h2>
<p>Só os básicos têm receita. Os outros estão em <a href="catalisadores.html">Catalisadores e artefatos</a>.</p>{catal}
<h2 id="instrumentos">Instrumentos</h2>{inst}
<h2 id="trajes">Traje do Viajante</h2><p>O resto sobre os trajes está em <a href="armaduras.html#trajes">Armaduras</a>.</p>{trajes}
<h2 id="escudos">Escudos</h2><p>Agache com o escudo na mão esquerda para se defender.</p>{escudos}
<h2 id="transporte">Transporte</h2><p>As outras vassouras estão em <a href="catalisadores.html#vassouras">Vassouras</a>.</p>{transporte}
<h2 id="pocoes">Poções</h2><p>O efeito de cada uma está em <a href="catalisadores.html#pocoes">Poções</a>.</p>{pocoes}
<h2 id="armas">Armas, por material</h2>
<p>O desenho é o mesmo em todos os materiais. No lugar de <strong>Material</strong>, use um destes:</p>
{tabela(["Arma de", "Material na bancada"], mats)}
<p>Espadas e machados comuns são os do Minecraft, com as receitas de sempre.</p>
<div class="receitas">{"".join(cards)}</div>
{netherite}
<h2 id="tiro">Tiro e munição</h2>{tiro}
<h2 id="blocos">Blocos</h2>{blocos}
<h2 id="como-conseguir">Como conseguir o que não tem receita</h2>
{como_conseguir(j)}"""


def como_conseguir(j: Jogo) -> str:
    L = j.loja
    merc = lambda i: f"Mercador do Santuário: {L[i]} Penas Celestes" if i in L else None
    chefe = lambda c: "{} ({})".format(*chefe_de(c))
    pronto: set = {(d["result"]["item"] if isinstance(d["result"], dict) else d["result"]) for _, d in j.receitas.values()}
    grupos: list[tuple[str, list]] = []
    feitos: set = set(pronto)

    def grupo(nome, pares):
        linhas = []
        for ident, como in pares:
            feitos.add(ident)
            linhas.append([j.chip(ident), como])
        if linhas:
            grupos.append((nome, linhas))

    cat = [i for i in re.findall(r'"(fendas:(?:cajado|selo)_\w+)": \{ id:', read(SRC / "build" / "scaling.ts")) if i not in pronto]
    grupo("Cajados e selos", [(i, merc(i)) for i in cat if merc(i)])
    grupo("Instrumentos", [(i, merc(i)) for i in ("fendas:sinos_carrilhao", "fendas:harpa_fiandeira") if i not in pronto and merc(i)])
    grupo("Varinhas", [(v["id"], merc(v["id"]) + (f". De graça na primeira vitória contra {chefe(v['chefe'])}" if v["chefe"] else "") if merc(v["id"]) else "Explorando o mundo")
                       for v in j.varinhas if v["id"] not in pronto])
    grupo("Artefatos flutuantes", [(a["id"], f"Primeira vitória contra {chefe(a['chefe'])}, ou Mercador: {a['preco']} Penas Celestes") for a in j.artefatos if a["chefe"]])
    grupo("Artefatos de história", [(a["id"], LUGAR_ARTEFATO.get(a["lugar"], "explorando o mundo").capitalize().replace("feérico", "Feérico").replace("círculo druida", "Círculo druida")
                                     .replace("reitor", "Reitor").replace("três irmãs", "Três Irmãs").replace("coven", "Coven").replace("academia", "Academia")
                                     .replace("torre do mago", "Torre do Mago").replace("cripta afundada", "Cripta Afundada").replace("castelo em ruínas", "Castelo em Ruínas"))
                                    for a in j.artefatos if a["historia"]])
    grupo("Alquimia", [(i, 'Feito no <a href="alquimia.html">caldeirão</a>') for i, *_ in lista_preparos() if i in j.itens])
    grupo("Vassouras", [(v["id"], f"Mercador: {v['preco']} Penas Celestes, a partir do nível {v['nivel']}") for v in j.vassouras if v["id"] not in pronto])
    grupo("Armas especiais", [(i, f"Recompensa de {chefe(c)}") for i, c in sorted(j.especiais.items(), key=lambda a: (a[1], a[0]))])
    # sem lugar nem pista de propósito; o nome vai por extenso porque nem todas têm cartão na wiki
    feitos.update(("fendas:escudo_portao", "fendas:escudo_lua"))
    grupos.append(("A descobrir", [[n, "A descobrir, jogando."] for n in ("Foice do Sineiro", "Portão do Carcereiro", "Escudo da Meia-Lua")]))
    grupo("Materiais de chefe", [(m, f"{chefe(v['chefe'])}: {j.arm['vitoria']} por vitória, para cada jogador que estiver no mundo") for m, v in j.arm["mats"].items()])
    grupo("Itens de aventura", [
        ("fendas:pena_celeste", "Inimigos do mod no mundo comum e no Arquipélago, chefes, missões e expedições. É a moeda das lojas"),
        ("fendas:cristal_brisa", f"Brisantes e chefes das ilhas. {merc('fendas:cristal_brisa')}"),
        ("fendas:selo_vento", "Nomeados e chefes das ilhas do Arquipélago"),
        ("fendas:coracao_tempestade", "Recompensa de Zéfira"),
        ("fendas:pedra_memoria", "Recompensa de Zéfira"),
        ("fendas:chave_expedicao", f"Missões, expedições concluídas e Mercador (nível 1: {L.get('chave:1', '?')}, nível 2: {L.get('chave:2', '?')}, nível 3: {L.get('chave:3', '?')} Penas)"),
        ("fendas:pergaminho", "Baús e expedições. O Mercador só vende o começo de cada caminho"),
        ("fendas:cinza_guerra", "Conquistas pelo mundo, baús e o Mercador (só as primeiras)"),
        ("fendas:grimorio", "De todo personagem, como o Diário"),
        ("fendas:pagina_perdida", "Baús de masmorra e de outros lugares do mundo"),
        ("fendas:cajado_ventania", "Um dos itens lendários que Zéfira pode deixar"),
    ])
    out = "".join(f"<h3>{n}</h3>{tabela(['Item', 'Como conseguir'], l)}" for n, l in grupos)
    armadura = ('<h3>Armaduras de chefe e de mago</h3><p>São forjadas pelo Ferreiro do Santuário com o material do chefe, ferro, diamante e Penas. '
                'Custos em <a href="armaduras.html#ferreiro">Armaduras</a>.</p>')
    soltos = sorted(i for i in j.itens if i not in feitos and not i.startswith("fendas:arm_") and i not in j.blocos and i != "fendas:artefato_arcano")
    if soltos:
        _warn(f"itens sem receita nem origem na tabela: {soltos}")
    return out + armadura


# ======================================================================================
# Magias
# ======================================================================================
def mapa_num(t: str, nome: str) -> dict[str, float]:
    m = achar(rf"const {nome}\b[^=]*= \{{(.*?)\}};", t, nome)
    return {k: float(v) for k, v in re.findall(r"(\w+): ([\d.]+)", m.group(1))} if m else {}


def recarga_no_comeco(ident: str, cd: float) -> float:
    """Recarga de quem está no nível 1 de maestria: a mesma conta de addon/src/magia/maestria.ts."""
    t = read(SRC / "magia" / "maestria.ts")
    r = mapa_num(t, "RECARGA_1")
    propria = mapa_num(t, "RECARGA")
    apoio = {k: float(v.split(",")[0]) for k, v in re.findall(r"(\w+): \[([\d., ]+)\]", (achar(r"const RECARGA_APOIO[^=]*= \{(.*?)\};", t, "RECARGA_APOIO") or [None, ""])[1])}
    veu = achar(r"const RECARGA_VEU = \[([\d.]+),", t, "RECARGA_VEU")
    if ident in apoio:
        return cd * apoio[ident]
    if ident in propria:
        return cd * propria[ident]
    if ident == "veu_aprendiz" and veu:
        return cd * float(veu.group(1))
    if len(r) != 4:
        return cd
    base = 200 if ident == "constelacao" else cd
    if forcas()[0].get(ident) == "suprema":
        return cd * r["vezesSuprema"]
    if base <= r["curta"]:
        return cd * r["vezesCurta"]
    return cd * max(r["vezesLonga"], r["vezesCurta"] * r["curta"] / base)


def card_magia(j: Jogo, ident: str) -> str:
    h, m = j.hab[ident], j.skills.get(ident)
    de, tempos = forcas()
    f = de.get(ident, "media")
    ritual = dict(re.findall(r'(\w+): "(\w+)"', (achar(r"const RITUAL: Record<string, Forca> = \{(.*?)\};", read(SRC / "magia" / "forcas.ts"), "RITUAL") or [None, ""])[1]))
    f = ritual.get(ident, f)
    custo = num(h["mp"]) if h["mp"] else "sem custo"
    if h.get("mps"):
        custo += f" e {num(h['mps'])} por segundo"
    if h.get("por_segundo"):
        custo += f" e {h['por_segundo']}"
    if h["cd"] is None:
        _warn(f"recarga não lida: {ident}")
    recarga = seg(recarga_no_comeco(ident, h["cd"])) if h["cd"] is not None else "não informada"
    dados = [("Mana", custo), ("Recarga", recarga), ("Conjura em", f"{seg(tempos.get(f, 20))} ({FORCA_NOME.get(f, f)})")]
    if m:
        escola, cat = ESCOLA.get(m["school"], (m["school"], "o catalisador certo"))
        onde = j.onde.get(ident, ("", "explorando o mundo"))[1]
        pe = f"<p class=\"leva\">{escola}: pede {cat}. Requisito: {requisito(m)}.</p><p class=\"leva\">Onde aprender: {onde}.</p>"
    else:
        pe = "<p class=\"leva\">Magia do conjunto Viúva da Lua: não se aprende nem ocupa memória.</p>"
    return f'<article class="card magia" data-magia="{ident}"><h3 id="{ident}">{esc(h["name"])}</h3><p>{esc(h["desc"])}</p>{fatos(dados)}{pe}</article>'


def pagina_grimorio(j: Jogo) -> str:
    dom = dominios()
    ids = [i for i, m in j.skills.items() if m["school"] != "tecnica"] + ["lua_viuva"]
    grupos: dict[str, list] = {}
    for i in ids:
        if i not in j.hab:
            _warn(f"magia sem texto, ficou fora da página: {i}")
            continue
        school = j.skills.get(i, {}).get("school")
        if school and school not in ESCOLA:
            _warn(f"escola de magia sem nome na wiki: {school} ({i})")
        d = "cancao" if school == "cancao" else dom.get(i, "realidade")
        grupos.setdefault(d, []).append(i)
    nomes = list(DOMINIOS)
    for d in sorted(set(grupos) - {d for d, _ in nomes}):
        _warn(f"domínio sem nome: {d}")
        nomes.append((d, d.capitalize()))
    secoes, indice = [], []
    for d, nome in nomes:
        lst = sorted(grupos.get(d, []), key=lambda i: (sum(j.skills.get(i, {}).get("req", {}).values()), j.hab[i]["name"]))
        if not lst:
            continue
        indice.append((f"dom-{d}", f"{nome} <small>{len(lst)}</small>"))
        secoes.append(f'<h2 id="dom-{d}">{nome}</h2><div class="grid">{"".join(card_magia(j, i) for i in lst)}</div>')
    total = sum(len(v) for v in grupos.values())
    return f"""<h1>Todas as magias</h1>
<p>São <strong>{total} magias e canções</strong>, separadas por domínio. Qualquer personagem aprende qualquer uma: para usar,
precisa dos atributos pedidos e do catalisador certo na mão. O custo, a recarga e o tempo mostrados são os de quem ainda
está no primeiro nível de <a href="magia.html#maestria">maestria</a>, com selo ou instrumento; <a href="builds.html#varinha-cajado-selo-e-instrumento">varinha
e cajado</a> mudam esses números. Como a conjuração funciona: <a href="magia.html">Magia</a>.</p>
<h2 id="onde">Onde aprender</h2>
<p>Explorando o mundo.</p>
{chips(indice)}{"".join(secoes)}"""


# ======================================================================================
# Técnicas e Cinzas
# ======================================================================================
def pagina_tecnicas(j: Jogo) -> str:
    grupos: dict[str, list] = {}
    for i, m in j.skills.items():
        if m["school"] == "tecnica" and i in j.hab:
            grupos.setdefault(m["weapon"] or "livre", []).append(i)
    proprias = dict(re.findall(r'^  (\w+): \{ item: "(fendas:\w+)", base: \d+ \},', read(SRC / "build" / "memory.ts"), re.M))

    def card(i, extra):
        h = j.hab[i]
        d = []
        if h["st"]:
            d.append(("Stamina", num(h["st"])))
        if h["mp"]:
            d.append(("Mana", num(h["mp"])))
        if h["cd"] is not None:
            d.append(("Recarga", seg(h["cd"])))
        return f'<article class="card magia" data-magia="{i}"><h3 id="{i}">{esc(h["name"])}</h3><p>{esc(h["desc"])}</p>{fatos(d)}<p class="leva">{extra}</p></article>'

    secoes, indice = [], []
    ordem = ["livre"] + sorted(set(grupos) - {"livre"}, key=lambda k: FAMILIA.get(k, k))
    for k in ordem:
        if k not in grupos:
            continue
        nome = "Sem arma específica" if k == "livre" else FAMILIA.get(k, k)
        cards = []
        for i in grupos[k]:
            m = j.skills[i]
            como = "Cinza de Guerra" if m["art"] else "Pergaminho ou kit de origem"
            cards.append(card(i, f"{como}. Requisito: {requisito(m)}. No Mercador: {preco(m)} Penas."))
        indice.append((f"arma-{k}", f"{nome} <small>{len(cards)}</small>"))
        secoes.append(f'<h2 id="arma-{k}">{nome}</h2><div class="grid">{"".join(cards)}</div>')
    esp = [card(i, f"Já vem em: {j.chip(item)}.") for i, item in proprias.items() if i in j.hab]
    faltam = [i for i in proprias if i not in j.hab and i not in A_DESCOBRIR.values()]
    if faltam:
        _warn(f"técnicas próprias sem texto: {faltam}")
    tt = tecnicas_tiro()
    sem = [i for i in tt if i not in j.hab]
    if sem:
        _warn(f"técnicas de tiro sem texto: {sem}")
    # o lugar não aparece: fica para descobrir jogando
    tiro = [card(i, f"{j.chip(x['arma'])}. " + ("Precisa ser aprendida. Onde: a descobrir, jogando." if x["aprende"] else "Já vem com a arma."))
            for i, x in tt.items() if i in j.hab]
    indice.append(("tiro", f"Arcos e armas de fogo <small>{len(tiro)}</small>"))
    indice.append(("proprias", f"Armas especiais <small>{len(esp)}</small>"))
    return f"""<h1>Técnicas e Cinzas de Guerra</h1>
<p>Técnicas são os golpes especiais das armas e gastam stamina. A maioria vem numa <strong>Cinza de Guerra</strong>: use a Cinza
e escolha em qual arma gravar. Cada arma leva uma por vez, e a anterior volta para você. A Cinza não ocupa vaga de
<a href="builds.html#memoria">Memória</a>. As magias estão em <a href="magias.html">Todas as magias</a>.</p>
{chips(indice)}{"".join(secoes)}
<h2 id="proprias">Técnicas das armas especiais</h2>
<p>Cada arma especial já vem com uma técnica só dela. Ela não se aprende nem ocupa vaga, e a arma ainda aceita uma Cinza.</p>
<div class="grid">{"".join(esp)}</div>
<h2 id="tiro">Técnicas dos arcos e armas de fogo</h2>
<p>Cada uma é de uma arma só e sai com agachar + usar. Não ocupa vaga, e a arma ainda aceita uma Cinza.</p>
<div class="grid">{"".join(tiro)}</div>"""


# ======================================================================================
# Catalisadores, artefatos, vassouras e poções
# ======================================================================================
def letras(sc: dict) -> str:
    return " ".join(f'<span class="letter letter-{v}">{v}</span> {ATTR.get(k, k)}' for k, v in sc.items())


def pagina_catalisadores(j: Jogo) -> str:
    t = read(SRC / "build" / "scaling.ts")
    cats = re.findall(r'"(fendas:\w+)": \{ id: "[^"]+", name: "([^"]+)", kind: "(\w+)", sc: \{(.*?)\}(?:, costMult: ([\d.]+))? \}', t)
    feito = {(d["result"]["item"] if isinstance(d["result"], dict) else "") for _, d in j.receitas.values()}
    menu = read(SRC / "ui" / "menu.ts")
    nivel_inst = dict(re.findall(r'"(fendas:\w+)": (\d+)', (achar(r"NIVEL_INSTRUMENTO[^=]*= \{(.*?)\};", menu, "nível dos instrumentos") or [None, ""])[1]))

    def como(i, chefe=None):
        partes = []
        if i in feito:
            partes.append('<a href="receitas.html#catalisadores">bancada</a>')
        if i in j.loja:
            nv = f", a partir do nível {nivel_inst[i]}" if i in nivel_inst else ""
            partes.append(f"Mercador ({j.loja[i]} Penas{nv})")
        if i == "fendas:cajado_ventania":
            partes.append("um dos itens lendários que Zéfira pode deixar")
        if chefe:
            partes.append(f"primeira vitória contra {chefe_de(chefe)[0]}")
        if not partes:
            _warn(f"catalisador sem origem conhecida: {i}")
            partes.append("explorando o mundo")
        return "Como conseguir: " + ", ".join(partes) + "."

    def card(i, nome, sc, extra):
        ic = j.icone(i)
        img = f'<img class="weapon-icon" src="{ic}" alt="" loading="lazy">' if ic else ""
        base = i.split(":")[1]
        arq = f"catalisadores/{base}_1.webp"
        if "varinha" in i:
            arq = f"varinhas_vassouras/{base}_1.webp"
        desenho = j.conceito(arq, f"{nome}: desenho") if (CONCEPT / arq).exists() else ""
        return f'<article class="card"><h3>{esc(nome)}</h3>{desenho}{img}<p>{letras(sc)}</p>{extra}</article>'

    secoes_tipo = [("cajado", "cajados", "Cajados", ""), ("selo", "selos", "Selos", ""),
                   ("instrumento", "instrumentos", "Instrumentos",
                    '<p>Os instrumentos do Bardo vão na mão principal e tocam só <a href="magias.html#dom-cancao">canções</a>. Golpear toca um acorde; '
                    'agachar e golpear prepara o acorde forte. Quando a nota aparece na tela, golpear no ritmo faz o acorde sair mais forte. '
                    'Sem mana ele sai com metade da força e sem prender ninguém. Nas outras origens o instrumento rende menos.</p>')]
    por: dict[str, list] = {k: [] for k, *_ in secoes_tipo}
    for i, nome, kind, sc, custo in cats:
        extra = f'<p class="como">{como(i)}</p>'
        if custo:
            extra = f"<p>As magias custam {round((1 - float(custo)) * 100)}% menos mana.</p>" + extra
        if kind not in por:
            _warn(f"tipo de catalisador novo: {kind} ({i})")
            por[kind] = []
            secoes_tipo.append((kind, kind, kind.capitalize(), ""))
        por[kind].append(card(i, nome, dict(re.findall(r'(\w+): "([^"]+)"', sc)), extra))
    for i in sorted(set(re.findall(r'"(fendas:\w+)": \{ id:', t)) - {c[0] for c in cats}):
        _warn(f"catalisador que a wiki não soube ler: {i}")
    var = [card(v["id"], v["nome"], v["sc"], (f"<p>{esc(v['efeito'])}</p>" if v["efeito"] else "") + f'<p class="como">{como(v["id"], v["chefe"])}</p>') for v in j.varinhas]

    vt = read(SRC / "magia" / "varinhas_dados.ts")

    def bloco_vt(nome):
        m = achar(rf"export const {nome} = \{{(.*?)\n\}};", vt, nome)
        return {k: float(v) for k, v in re.findall(r"^  (\w+): ([\d.]+),", m.group(1) if m else "", re.M)}

    VAR, CAJ = bloco_vt("VARINHA"), bloco_vt("CAJADO")
    pc = lambda v: f"{abs(round((v - 1) * 100))}%"

    at = read(SRC / "magia" / "artefatos.ts")
    custo = achar(r"export const CUSTO = \{ tiro: ([\d.]+), forma: ([\d.]+),", at, "custo do artefato") or [None, "0", "0"]
    F = {k: float(v) for k, v in re.findall(r"(\w+): ([\d.]+)", (achar(r"export const FORTE = \{(.*?)\};", at, "ataque forte do artefato") or [None, ""])[1])}
    efeito_el = {"fogo": "Fogo", "gelo": "Gelo", "raio": "Raio", "sombra": "Sombra", "arcano": "Arcano", "luz": "Luz"}

    def el(a):
        if a["el"] not in efeito_el:
            _warn(f"elemento de artefato sem nome: {a['el']}")
        return efeito_el.get(a["el"], a["el"])

    arte = []
    for a in j.artefatos:
        if a["historia"]:
            continue
        desenho = j.conceito(f"artefatos/artefato_{a['el']}_1.webp", a["nome"] + ": desenho") if a["chefe"] else ""
        onde = (f"Primeira vitória contra {chefe_de(a['chefe'])[0]}, ou Mercador ({a['preco']} Penas)" if a["chefe"]
                else f"Já vem com várias origens de magia. Também na bancada ou no Mercador ({a['preco']} Penas)")
        arte.append(f'<article class="card"><h3>{esc(a["nome"])}</h3>{desenho}<p>Elemento: {el(a)}.</p><p>{onde}.</p></article>')

    historia = []
    for a in j.artefatos:
        h = a["historia"]
        if not h:
            continue
        info = HISTORIA.get(h)
        if not info:
            _warn(f"artefato de história sem texto na wiki: {a['nome']}")
        golpe, forte, desenho = info or ("", "", "")
        lugar = LUGAR_ARTEFATO.get(a["lugar"])
        if not lugar:
            _warn(f"lugar de artefato sem nome: {a['lugar']}")
        arq = f"v1553/{desenho}_1.webp"
        img = j.conceito(arq, a["nome"] + ": desenho") if desenho and (CONCEPT / arq).exists() else ""
        ic = j.icone(a["id"])
        icone = f'<img class="weapon-icon" src="{ic}" alt="" loading="lazy">' if ic else ""
        texto_golpe = f"<p><strong>Golpe:</strong> {golpe}</p><p><strong>Ataque forte:</strong> {forte}</p>" if golpe else ""
        historia.append(f'<article class="card"><h3>{esc(a["nome"])}</h3>{img}{icone}<p><em>{esc(a["lore"] or "")}</em></p>'
                        f'{texto_golpe}<p class="como">Onde conseguir: {lugar or "explorando o mundo"}.</p></article>')

    V = j.voo
    vass = "".join(
        f'<article class="card"><h3>{esc(v["nome"])}</h3>{j.conceito("varinhas_vassouras/vassoura_" + v["tipo"] + "_1.webp", v["nome"] + ": desenho")}'
        f'<p>{esc(v["traco"])}</p><p>Mercador: {v["preco"]} Penas Celestes{", nível " + str(v["nivel"]) if v["nivel"] > 1 else ""}.</p></article>' for v in j.vassouras)

    pt = read(SRC / "magia" / "pocoes.ts")
    intervalo = dict(re.findall(r"(\w+): (\d+)", achar(r"export const INTERVALO.*?\{(.*?)\}", pt, "intervalo das poções").group(1)))
    venda = precos_pocoes()
    nome_gole = {"cura": "vida", "mana": "mana", "folego": "stamina"}
    poc = [[j.chip(i), f"{round(float(p) * 100)}% da {nome_gole[tp]} máxima", f"{intervalo[tp]} s", f"Academia: {venda[i]} Penas, ou bancada" if i in venda else "Bancada"]
           for i, tp, p in re.findall(r'"(fendas:pocao_\w+)": \{ tipo: "(\w+)", parte: ([\d.]+)', pt)]

    tipos = "".join(f'<h2 id="{ancora}">{titulo}</h2>{nota}<div class="grid">{"".join(por[k])}</div>' for k, ancora, titulo, nota in secoes_tipo if por[k])
    indice = [(ancora, titulo) for k, ancora, titulo, _ in secoes_tipo if por[k]]
    indice += [("varinhas", "Varinhas"), ("artefatos", "Artefatos"), ("artefatos-de-historia", "Artefatos de história"), ("vassouras", "Vassouras"), ("pocoes", "Poções")]
    return f"""<h1>Catalisadores, artefatos e vassouras</h1>
<p>Sem catalisador a magia não sai. <strong>Cajado</strong> e <strong>varinha</strong> lançam feitiços, <strong>selo</strong> lança milagres,
<strong>instrumento</strong> toca canções, e cajado, varinha ou selo lançam encantamentos. As letras dizem quanto cada atributo
aumenta a força (de E, fraco, até S).</p>
{chips(indice)}
{tipos}
<h2 id="varinhas">Varinhas</h2>
<p>Ocupam uma mão só. São rápidas: conjuram em {pc(VAR.get("tempo", 1))} menos tempo, com recarga {pc(VAR.get("recarga", 1))} menor e
{pc(VAR.get("mana", 1))} menos mana, mas as magias médias e fortes saem com {pc(VAR.get("poder", 1))} menos força. O cajado é o lado lento e
pesado: {pc(CAJ.get("tempo", 1))} mais demorado, com magias médias e fortes {pc(CAJ.get("poder", 1))} mais fortes e de alcance maior.
Com uma varinha na mão principal, é ela que lança, mesmo que a outra mão tenha algo mais forte.</p>
<div class="grid">{"".join(var)}</div>
<h2 id="artefatos">Artefatos flutuantes</h2>
<p>Vão na <strong>mão secundária</strong>, com cajado ou varinha na principal, e flutuam em volta de você. Dão um ataque básico no
botão de atacar: de longe sai um projétil; com um inimigo perto, o artefato toma a forma de um golpe.
O golpe de longe gasta {custo[1]} de mana e o de perto, {custo[2]}. Sem mana ele ainda sai, com metade
da força e sem o efeito do elemento.</p>
<p><strong>Ataque forte:</strong> agachar e atacar. Depois de {seg(F.get("preparo", 0))} de preparo, a forma nasce grande em cima do alvo e fere
quem estiver em volta. Gasta {num(F.get("mana", 0))} de mana e descansa {seg(F.get("ritmo", 0))}. Esquivar no preparo desiste sem gastar.</p>
<p>A <strong>Centelha do Aprendiz</strong> é a de quem está começando: mais fraca, sem ataque forte, e a única que também funciona com
selo. De perto, ela solta um pulso que fere e afasta quem estiver em volta.</p>
<div class="grid">{"".join(arte)}</div>
<h2 id="artefatos-de-historia">Artefatos de história</h2>
<p>Cada um conta uma ideia e golpeia do seu jeito. Qualquer origem usa qualquer um. Não se vendem: cada pessoa ganha o seu uma vez.
Gastam mana como os outros.</p>
<div class="grid">{"".join(historia)}</div>
<h2 id="vassouras">Vassouras voadoras</h2>
<p>Use a vassoura para montar e use de novo para guardar. A <strong>Remendada</strong> é a de quem está começando: feita na
<a href="receitas.html#transporte">bancada</a>, sem nível mínimo. O voo gasta {num(V["consumo"])} de mana por segundo, e com a Remendada {num(round(V["consumo"] * V["remendada"], 1))};
parada no ar gasta metade, e no chão não gasta. Para decolar é preciso ter {round(V["minimo"] * 100)}% da mana, os pés no chão,
espaço acima e {seg(V["semCombate"])} sem lutar.</p>
<ul>
<li>Um golpe que tire {round(V["golpeForte"] * 100)}% da sua vida derruba você.</li>
<li>Sem mana, a vassoura desce devagar até o chão.</li>
<li>No mundo comum ela sobe até {int(V["altura"])} blocos acima do terreno.</li>
<li>Não voa perto de chefe, dentro de masmorra ou de expedição.</li>
</ul>
<div class="grid">{vass}</div>
<h2 id="pocoes">Poções</h2>
<p>Segure para beber. O efeito é sempre uma parte do máximo, então continua valendo no personagem forte. Cada tipo tem o seu
intervalo entre goles, e as três poções de cura dividem o mesmo. Receitas em <a href="receitas.html#pocoes">Receitas</a>.
Elixires, óleos e frascos vêm do caldeirão: <a href="alquimia.html">Alquimia</a>.</p>
{tabela(["Poção", "Devolve", "Intervalo", "Onde conseguir"], poc)}"""


HISTORIA = {
    "tempo": ("Areia que atrasa o inimigo; de perto, o disco da ampulheta varre a frente.", "um disco de areia no chão, que deixa lento quem está nele.", "art_ampulheta"),
    "maldicao": ("Um alfinete que fica cravado e dói por um tempo; eles se acumulam.", "aperta de uma vez todos os alfinetes cravados por perto.", "art_boneco"),
    "musica": ("Três notas em leque.", "a bailarina dança por alguns segundos e dá força, pressa e magia mais forte aos aliados.", "art_caixinha"),
    "vida": ("Um espinho de luz.", "a flor se abre, prende os inimigos e cura quem está junto.", "art_semente"),
    "destino": ("Uma carta sorteada: a cor diz o efeito.", "as cinco cartas de uma vez, repartidas entre os inimigos.", "art_baralho"),
    "almas": ("A alma sai, fere e volta.", "o fantasma persegue sozinho por alguns segundos.", "art_lanterna"),
    "mascara": ("Riso, choro e fúria, nesta ordem: um atordoa, outro enfraquece o inimigo, o último fere mais.", "as três faces juntas.", "art_mascara"),
}
LUGAR_ARTEFATO = {
    "reitor": "vitória contra o Reitor, na ala em ruínas da Academia", "tres_irmas": "vitória contra as Três Irmãs, no Coven",
    "vila_feerico": "ajudando o povo Feérico numa missão", "circulo_druida": "um baú do Círculo druida", "torre": "um baú da Torre do Mago",
    "cripta_afundada": "o baú do fundo da Cripta Afundada", "castelo": "um baú do Castelo em Ruínas",
    "ator": "explorando o mundo",  # fica para descobrir jogando
}


# ======================================================================================
# Armaduras
# ======================================================================================
MAGOS = ["viuva_lua", "rainha_lua", "astronomo", "vidraca", "bruxa_pantano", "coracao_bosque", "pele_estacoes"]
BARDOS = ["opera_tempestade", "carrilhao", "fiandeira"]
ONDE_TRAJE = {
    "mago_astronomo": "Um baú da Academia de Magia, ou vencendo o guardião de um lugar de poder.",
    "mago_viajante": "Baús de masmorra, das casas de bruxa e da Torre do Mago. As peças também se fazem na bancada.",
    "mago_arquimago": "Vencendo o Reitor: cada vitória entrega peças que ainda faltam.",
}


def pagina_armaduras(j: Jogo) -> str:
    A = j.arm
    conj = {i: c for i, c in A["conj"].items() if "material" in c}
    trajes = {i: c for i, c in A["conj"].items() if c.get("roupa")}
    for i in [*MAGOS, *BARDOS]:
        if i not in conj:
            _warn(f"conjunto esperado não existe: {i}")

    def card(i):
        c = A["conj"][i]
        nome_hab, desc = A["hab"].get(i, ("", ""))
        if not desc:
            _warn(f"conjunto sem habilidade descrita: {i}")
        desenhos = []
        if i in MAGOS:
            # o desenho feminino da Rainha da Lua será refeito: fica sem imagem
            if i != "rainha_lua":
                for s, r in (("f", "feminino"), ("m", "masculino")):
                    desenhos.append(j.conceito(f"armaduras_magia/{i}_{s}_1.webp", f"{c['nome']}: desenho {r}"))
        elif i == "mago_viajante":
            for s, r in (("f", "feminino"), ("m", "masculino")):
                desenhos.append(j.conceito(f"v1553/traje_mago_{s}_1.webp", f"{c['nome']}: desenho {r}"))
        elif i not in BARDOS and i not in trajes:
            desenhos.append(j.conceito(f"armaduras/escolhidas/{i}.png", f"{c['nome']}: desenho"))
        ic = "".join(f'<img class="mini" src="{j.icone(f"fendas:arm_{i}_{q}")}" alt="" loading="lazy">'
                     for q in ("elmo", "peito", "calca", "bota") if j.icone(f"fendas:arm_{i}_{q}"))
        visuais = max(len(c.get("fem") or []), 1 + len(c.get("masc") or []))
        extra = " Tem mais de um visual: troque no Ferreiro." if visuais > 1 else ""
        fatos_ = [("Pontos de armadura", sum(c["prot"]))]
        if "material" in c:
            fatos_.append(("Material", esc(A["mats"][c["material"]]["nome"])))
            chefe = chefe_de(A["mats"][c["material"]]["chefe"])
            origem = f"Material de {chefe[0]} ({chefe[1]}).{extra}"
        else:
            if i not in ONDE_TRAJE:
                _warn(f"traje sem origem na wiki: {i}")
            origem = ONDE_TRAJE.get(i, "Explorando o mundo.")
        hab = f'<p><strong>{esc(nome_hab)}:</strong> {esc(desc)}</p>' if desc else ""
        return (f'<article class="card" data-conjunto="{i}"><h3 id="{i}">{esc(c["nome"])}</h3>{"".join(desenhos)}<p>{ic}</p>'
                f'{hab}{fatos(fatos_)}<p class="leva">{origem}</p></article>')

    forja = [[n, A["forja"][q]["mat"], A["forja"][q]["ferro"], A["forja"][q]["dima"], A["forja"][q]["penas"]]
             for q, n in (("elmo", "Elmo"), ("peito", "Peitoral"), ("calca", "Calças"), ("bota", "Botas"))]
    total = sum(f["mat"] for f in A["forja"].values())
    corpo = [i for i in conj if i not in MAGOS and i not in BARDOS]
    grid = lambda ids: f'<div class="grid">{"".join(card(i) for i in ids)}</div>'
    return f"""<h1>Armaduras</h1>
<p>Há <strong>{len(conj)} conjuntos de chefe</strong> ({len(corpo)} para quem luta de perto ou atira, {len([i for i in MAGOS if i in conj])} para quem usa magia e
{len([i for i in BARDOS if i in conj])} para bardos) e <strong>{len(trajes)} trajes de mago</strong>, que se ganham explorando.
A habilidade só funciona com as <strong>quatro peças</strong> do mesmo conjunto vestidas.</p>
<ul>
<li><strong>Aparência livre:</strong> vista um conjunto e mostre outro. A proteção e a habilidade são do que você veste.
Cada peça vestida uma vez fica liberada para a aparência.</li>
<li>Há corte feminino e masculino. É só visual.</li>
<li>Os conjuntos de chefe aguentam golpes fortes como o diamante ou o netherite. Os trajes protegem menos que o ferro.</li>
</ul>
{chips([("trajes", "Trajes de mago"), ("magos", "Magos"), ("bardos", "Bardos"), ("combate", "Combate"), ("ferreiro", "Ferreiro"), ("comuns", "Armaduras comuns")])}
<h2 id="trajes">Trajes de mago</h2>
<p>Três roupas leves, uma peça por vez e sem repetir. Cada conjunto completo dá uma ajuda pequena e diferente.</p>{grid(trajes)}
<h2 id="magos">Conjuntos de mago</h2>{grid([i for i in MAGOS if i in conj])}
<h2 id="bardos">Conjuntos de bardo</h2>{grid([i for i in BARDOS if i in conj])}
<h2 id="combate">Conjuntos de combate</h2>{grid(corpo)}
<h2 id="ferreiro">Forjar no Ferreiro</h2>
<p>O Ferreiro fica no Santuário do <a href="arquipelago.html">Arquipélago</a>. Cada vitória contra o chefe entrega {A["vitoria"]} do material
a cada jogador que estiver no mundo. Um conjunto inteiro pede {total}, além do ferro, dos diamantes e das Penas.</p>
{tabela(["Peça", "Material do chefe", "Lingotes de ferro", "Diamantes", "Penas Celestes"], forja)}
<h2 id="comuns">Armaduras comuns</h2>
<p>Couro, malha, ferro, ouro, diamante, netherite e cobre continuam com as receitas do Minecraft e ganharam desenho novo no corpo.</p>"""


# ======================================================================================
# Armas
# ======================================================================================
def pagina_armas(j: Jogo) -> str:
    sc_t = read(SRC / "build" / "scaling.ts")
    fam = re.findall(r'^  (\w+): \{ name: "([^"]+)", sc: \{(.*?)\} \},', sc_t, re.M)
    proprias = re.findall(r'"(fendas:\w+)": \{ kind: "(\w+)", name: "([^"]+)", sc: \{(.*?)\} \},', sc_t)
    kv = lambda s: dict(re.findall(r'(\w+): "([^"]+)"', s))
    cb = read(SRC / "combat" / "combat.ts")
    folego = {k: float(v) for k, v in re.findall(r'^  (\w+): \{ id: "\w+",.*?folego: ([\d.]+)', cb, re.M)}
    base = achar(r"export const COST = \{ light: (\d+), heavy: (\d+)", cb, "custo dos golpes")
    leve, pesado = int(base.group(1)), int(base.group(2))
    custo = lambda k, v: str(int(v * folego.get(k, 1) + 0.5))
    linhas = [[FAMILIA.get(k, n), letras(kv(s)), custo(k, leve), custo(k, pesado)] for k, n, s in fam if k not in ("bow", "gun")]

    ti = read(SRC / "combat" / "tiro_dados.ts")
    tiros = []
    escalas = {i: kv(s) for i, _, _, s in proprias}
    for ident, corpo in re.findall(r'^  "(fendas:\w+)": \{ (nome: .*?) \},$', ti, re.M):
        if ident in j.especiais:
            continue
        municao = campo("municao", corpo) or ("fendas:bala_chumbo" if "municao: BALA" in corpo else None)
        tiros.append([j.chip(ident), letras(escalas.get(ident, {})), num(campo_n("dano", corpo)), num(campo_n("st", corpo)),
                      esc(j.nome(municao)) if municao else "Flechas"])

    tipos_t = read(SRC / "realm" / "afinidades.ts")
    m = achar(r"export const TIPO_ARMA: Record<string, Tipo> = \{(.*?)\};", tipos_t, "tipos das armas")
    tipo_arma = dict(re.findall(r'"(fendas:\w+)": "(\w+)"', m.group(1) if m else ""))
    mem = read(SRC / "build" / "memory.ts")
    tec = {item: i for i, item in re.findall(r'^  (\w+): \{ item: "(fendas:\w+)", base: \d+ \},', mem, re.M)}
    cards = []
    for ident, chefe in sorted(j.especiais.items(), key=lambda a: list(CHEFE).index(a[1]) if a[1] in CHEFE else 99):
        p = next((x for x in proprias if x[0] == ident), None)
        if not p:
            _warn(f"especial sem escalonamento: {ident}")
            continue
        _, kind, nome, s = p
        ic = j.icone(ident)
        t = tec.get(ident)
        tecnica = f'<p>Técnica: <a href="tecnicas.html#{t}">{esc(j.hab[t]["name"])}</a>.</p>' if t in j.hab else ""
        cards.append(f'<article class="card"><h3>{esc(nome)}</h3>' + (f'<img class="weapon-icon" src="{ic}" alt="" loading="lazy">' if ic else "")
                     + f'<p>{FAMILIA.get(kind, kind)} · {"segundo tipo de dano: " + TIPO_DANO[tipo_arma[ident]] if tipo_arma.get(ident) in TIPO_DANO else "um só tipo de dano"}</p><p>{letras(kv(s))}</p>{tecnica}'
                     f'<p class="leva">Recompensa de {chefe_de(chefe)[0]}.</p></article>')
    return f"""<h1>Armas</h1>
<p>Cada tipo de arma tem golpes e animações próprios, e paga pela sua força: quem bate mais gasta mais stamina. As letras
dizem quanto cada atributo aumenta o dano (de E até S). Como lutar: <a href="combate.html">Combate</a>.</p>
{chips([("tipos", "Tipos"), ("tiro", "Arcos e armas de fogo"), ("especiais", "Armas especiais")])}
<h2 id="tipos">Tipos de arma</h2>
{tabela(["Tipo", "Atributos", "Stamina do golpe leve", "Do pesado"], linhas)}
<ul>
<li><strong>Katana:</strong> rápida e de bom alcance, abala pouco a postura.</li>
<li><strong>Espadona:</strong> a que mais bate, a mais lenta; todo golpe comum varre a frente.</li>
<li><strong>Adaga e espada curta:</strong> baratas em stamina e rápidas.</li>
<li><strong>Luvas:</strong> são vestidas nas mãos, e o punho fecha no soco.</li>
<li><strong>Alabarda:</strong> alcance longo. <strong>Maça:</strong> a melhor de uma mão para quebrar postura.</li>
</ul>
<p>Adaga, alabarda, maça, katana, espadona, espada curta, machadinha e luvas existem em sete materiais:
veja as <a href="receitas.html#armas">receitas</a>.</p>
<h2 id="tiro">Arcos e armas de fogo</h2>
<p>Com a mira presa, a flecha parte para o alvo. Armas de fogo acertam na hora, gastam munição e recarregam; trocar de arma
ou esquivar interrompe a recarga. O arco e a besta do Minecraft também valem.</p>
{tabela(["Arma", "Atributos", "Dano base", "Stamina", "Munição"], tiros)}
<h2 id="especiais">Armas especiais</h2>
<p>São {len(cards)}, cada uma com efeito próprio e uma técnica que já vem nela. Não se vendem: cada chefe guarda as suas.
A primeira vitória de cada lugar garante uma; depois, a chance é de {chance_especial()}%.</p>
<div class="grid">{"".join(cards)}</div>"""


def chance_especial() -> int:
    m = achar(r"CHANCE_ESPECIAL = ([\d.]+)", read(SRC / "world" / "dungeons.ts"), "chance de arma especial")
    return round(float(m.group(1)) * 100) if m else 0


# ======================================================================================
# Itens, povos (poderes), ofícios, maestria, encantador, combinadas
# ======================================================================================
def pagina_itens(j: Jogo) -> str:
    cat = {"Essenciais": [], "Catalisadores, instrumentos, artefatos e vassouras": [], "Alquimia": [], "Armas por material": [],
           "Armas especiais e de tiro": [], "Armaduras": [], "Materiais, poções e outros": []}
    preparos = {p[0] for p in lista_preparos()}
    for i in sorted(j.itens, key=j.nome):
        base = i.split(":")[1]
        if i in j.blocos:
            continue
        if base in ("emblema", "diario", "fragmento_fenda", "grimorio"):
            k = "Essenciais"
        elif re.match(r"(cajado|selo_sagrado|selo_aurora|selo_eclipse|varinha|artefato|item_vassoura|violino|tambores|sinos|harpa)", base):
            k = "Catalisadores, instrumentos, artefatos e vassouras"
        elif i in preparos:
            k = "Alquimia"
        elif re.search(rf"_({'|'.join(MATERIAL_ARMA)})$", base):
            k = "Armas por material"
        elif base.startswith("arm_"):
            k = "Armaduras"
        elif i in j.especiais or base in ("arco_curto", "arco_longo", "mosquete", "bacamarte", "pistola", "rifle_bobina", "repetidor", "arco_roldanas",
                                               "besta_manivela", "revolver_engrenagens", "arpao_vapor", "morteiro_mao"):
            k = "Armas especiais e de tiro"
        else:
            k = "Materiais, poções e outros"
        cat[k].append(f"<li>{j.chip(i)}</li>")
    blocos = "".join(f"<li>{j.chip(i)}</li>" for i in j.blocos if i.split(":")[1] in j.receitas)
    corpo = "".join(f'<h2>{k}</h2><ul class="colunas">{"".join(v)}</ul>' for k, v in cat.items())
    return f"""<h1>Itens</h1>
<p>Os itens do Fendas, por grupo. Como conseguir cada um: <a href="receitas.html">Receitas e como conseguir</a>.</p>
{corpo}<h2>Blocos com receita</h2><ul class="colunas">{blocos}</ul>"""


def poderes(j: Jogo, raca: str) -> str:
    """Os cinco poderes de um povo, na ordem, com o que cada um pede (nunca o que a provação faz)."""
    t = read(SRC / "races" / "poderes.ts")
    exige = {int(o): (int(n), int(r)) for o, n, r in re.findall(r"^  (\d): \{ nivel: (\d+), rep: (\d+) \},", t, re.M)}
    ordem = {i: int(o) for i, r, o in re.findall(r'\["(\w+)", \{ raca: "(\w+)", ordem: (\d) \}\]', t) if r == raca}
    pt = read(SRC / "races" / f"poderes_{raca}.ts")
    for bloco in re.findall(r"^poder\(\{(.*?)^\}\);", pt, re.M | re.S):
        o = re.search(r"\bordem: (\d)", bloco)
        if o and campo("id", bloco):
            ordem[campo("id", bloco)] = int(o.group(1))
    if len(ordem) != 5:
        _warn(f"{raca}: esperava 5 poderes, achei {len(ordem)}")
    li = []
    for i, o in sorted(ordem.items(), key=lambda a: a[1]):
        h = j.hab.get(i)
        if not h:
            _warn(f"poder sem texto: {i}")
            continue
        n, r = exige.get(o, (0, 0))
        pede = "vem com o povo" if o == 1 else f"nível {n}, {r} de reputação e a provação"
        if o == 5:
            pede += "; só depois de vencer Zéfira"
        custo = [f"{num(h['st'])} de stamina"] if h["st"] else []
        custo += [f"{num(h['mp'])} de mana"] if h["mp"] else []
        custo += [f"recarga {seg(h['cd'])}"] if h["cd"] and i != "remontar" else []
        li.append(f'<li><strong>{esc(h["name"])}</strong> <small>({pede})</small><br>{esc(h["desc"])}'
                  f'{"<br><small>" + ", ".join(custo) + "</small>" if custo else ""}</li>')
    return f"<h4>Poderes do povo</h4><ol class=\"poderes\">{''.join(li)}</ol>"


def bloco_oficios() -> str:
    t = read(SRC / "oficios" / "oficios.ts")
    out = []
    for bloco in re.findall(r'^  \{\n    id: "\w+",(.*?)^  \},', t, re.M | re.S):
        perks = "".join(f"<li><strong>Nível {n}, {esc(a)}:</strong> {esc(sem_cor(texto(d)).replace(' (Mestre)', ' (só Mestre)'))}</li>"
                        for n, a, d in re.findall(rf'\{{ lvl: (\d+), name: "([^"]+)", desc: {STR} \}}', bloco))
        out.append(f'<article class="card"><h3>{esc(campo("name", bloco))}</h3><p>{esc(campo("how", bloco))}</p><ul>{perks}</ul></article>')
    if not out:
        _warn("Ofícios não lidos")
    return f'<div class="grid">{"".join(out)}</div>'


def bloco_maestria() -> str:
    t = read(SRC / "magia" / "maestria.ts")
    pontos = [int(x) for x in re.findall(r"\d+", (achar(r"export const PONTOS = \[(.*?)\]", t, "pontos de maestria") or [None, ""])[1])]
    ganho = dict(re.findall(r"(\w+): (\d+)", (achar(r"const GANHO.*?\{(.*?)\}", t, "ganho de maestria") or [None, ""])[1]))
    niv = achar(r"export const NIVEIS = \{(.*?)\n\};", t, "o que cada nível de maestria vale")
    v = {k: [float(x) for x in s.split(",")] for k, s in re.findall(r"(\w+): \[([\d., ]+)\]", niv.group(1) if niv else "")}
    if not (pontos and niv and ganho):
        return ""
    g = int(ganho["media"])
    pc = lambda x: f"{round(x * 100)}%"
    linhas = [[n + 1, -(-pontos[n] // g), pc(v["recarga"][n]), pc(v["mana"][n]), pc(v["poder"][n]), pc(v["tempo"][n])] for n in range(len(pontos))]
    cam = re.findall(r'\b([ab]): \{ nome: "([^"]+)", desc: "([^"]+)" \}', t)
    cams = lambda ls: "".join(f"<li><strong>{n}:</strong> {d}</li>" for _, n, d in ls)
    return (tabela(["Nível", "Usos de uma magia média", "Recarga", "Mana", "Força", "Tempo de conjurar"], linhas)
            + "<p>Os valores são a parte do que a magia pede no primeiro nível; na força, a parte da força cheia dela. "
              "Magias de cura e de barreira já começam com a força inteira.</p>"
            + "<p>No nível 5 você escolhe um de dois caminhos (dá para trocar num lugar de descanso). Algumas magias, como o Véu, o Sapo do Brejo, "
              "a Nuvem de Estimação e a Constelação, têm caminhos próprios.</p>"
            + f"<p>Magias com força:</p><ul>{cams(cam[:2])}</ul><p>As outras:</p><ul>{cams(cam[2:4])}</ul>")


def bloco_encantador(j: Jogo) -> str:
    t = read(SRC / "realm" / "encantador.ts")
    altos = re.findall(r'^  (\w+): \{ nome: "([^"]+)", max: (\d), material: M\("(\w+)"\)', t, re.M)
    precos = re.findall(r"^  (\d): \{ si: \{ material: (\d+), cristais: (\d+), int: (\d+) \}, grupo: \{ material: (\d+), cristais: (\d+), int: (\d+) \} \},", t, re.M)
    if not altos or not precos:
        _warn("Encantador não lido")
    nomes = {4: "IV", 5: "V"}
    p = [[nomes[int(n)], f"{a} {'material' if str(a) == '1' else 'materiais'}, {b} Cristais de Brisa, Intelecto {c}", f"{d} {'material' if str(d) == '1' else 'materiais'}, {e} Cristais de Brisa, Intelecto {f}"]
         for n, a, b, c, d, e, f in precos]
    a = [[n, nomes.get(int(mx), mx), j.chip(f"fendas:{m}")] for _, n, mx, m in altos]
    return tabela(["Nível", "No seu item", "No item de um amigo ao lado"], p) + tabela(["Encantamento", "Vai até", "Material de chefe"], a)


def bloco_familiares() -> str:
    t = read(SRC / "magia" / "familiares.ts")
    linhas = re.findall(r'nome: "([^"]+)",\s*tipo: "[^"]+",\s*cor: \[[^\]]*\],\s*voa: [\d.]+,\s*papel: "([^"]+)"', t)
    nomes = re.findall(r'^    nome: "([^"]+)",', t, re.M)
    for n in sorted(set(nomes) - {n for n, _ in linhas}):
        _warn(f"familiar que a wiki não soube ler: {n}")
    return tabela(["Familiar", "O que faz"], [[f"<strong>{n}</strong>", d] for n, d in linhas])


def bloco_combinadas() -> str:
    t = read(SRC / "magia" / "combinadas.ts")
    nomes = {"fogo": "Fogo", "agua": "Água", "gelo": "Gelo", "raio": "Raio", "luz": "Luz", "sombra": "Sombra"}
    efeito = {"Tornado em Chamas": "Um funil de fogo que anda devagar e puxa os inimigos para dentro.",
              "Tempestade Viva": "Uma nuvem que molha e solta raios nos inimigos da área.",
              "Eclipse": "O sol se apaga, puxa todos para o centro e volta num clarão que fere e deixa lentos.",
              "Nevasca": "Uma área de neve que fere e congela quem fica nela.",
              "Choque Térmico": "Uma explosão única, muito forte, que abala a postura.",
              "Gêiser": "Jatos de água fervente que jogam os inimigos para o alto."}
    linhas = []
    for n, a, b in re.findall(r'nome: "([^"]+)",\s*de: \["(\w+)", "(\w+)"\],', t):
        if n not in efeito:
            _warn(f"magia combinada sem descrição: {n}")
        linhas.append([f"<strong>{n}</strong>", f"{nomes.get(a, a)} + {nomes.get(b, b)}", efeito.get(n, "")])
    if not linhas:
        _warn("magias combinadas não lidas")
    return tabela(["Magia", "Junta", "O que faz"], linhas)


def lista_preparos() -> list[tuple[str, str, str]]:
    """[(id, nome, tipo)] dos preparos do caldeirão. Nada de receita nem de ingrediente sai daqui."""
    t = read(SRC / "magia" / "preparos_dados.ts")
    return re.findall(r'\{ id: "(fendas:\w+)", nome: "([^"]+)", tipo: "(\w+)" \}', t)


def pagina_alquimia(j: Jogo) -> str:
    """Caldeirão, maestria e os preparos. Receitas, propriedades de cada ingrediente e quem ensina o quê ficam no jogo."""
    a = read(SRC / "magia" / "alquimia_dados.ts")
    ef = read(SRC / "magia" / "preparos_efeitos.ts")

    def lista(nome):
        m = achar(rf"export const {nome} = \[(.*?)\];", a, nome)
        return [float(x) for x in m.group(1).split(",")] if m else [0] * 5

    def um(nome):
        m = achar(rf"export const {nome} = ([\d.]+);", a, nome)
        return float(m.group(1)) if m else 0

    bloco = achar(r"export const NUM = \{(.*?)\n\};", ef, "números dos preparos")
    N = bloco.group(1) if bloco else ""

    def trio(padrao):
        m = re.search(padrao + r": \[([\d., ]+)\]", N)
        if not m:
            _warn(f"número de preparo não lido: {padrao}")
            return [0, 0, 0]
        return [float(x) for x in m.group(1).split(",")]

    def n1(padrao):
        m = re.search(padrao + r": ([\d.]+)", N)
        if not m:
            _warn(f"número de preparo não lido: {padrao}")
            return 0
        return float(m.group(1))

    s3 = lambda v: " / ".join(num(x / 20) for x in v) + " s"
    n3 = lambda v: " / ".join(num(x) for x in v)
    golpes, tempo_oleo = trio("oleoGolpes"), trio("oleoTicks")
    oleo = f"por {n3(golpes)} golpes ou {' / '.join(num(x / 1200) for x in tempo_oleo)} min"
    lua_m = lambda k: round(abs(n1(r"lua:[^\n]*?\b" + k) - 1) * 100)
    F = {
        "fendas:elixir_prata": ("A próxima magia que levaria um golpe não se desfaz.", f"espera {s3(trio('prata'))}", "nenhum"),
        "fendas:elixir_coruja": (f"Mostra só a você os inimigos a até {num(n1('corujaRaio'))} blocos, mesmo escondidos, e os baús por perto.", s3(trio("coruja")), "nenhum"),
        "fendas:oleo_fogo": ("Passado na arma ou no arco, soma fogo e acende o alvo.", f"+{n3(trio('fogo'))} de dano, {oleo}", "nenhum"),
        "fendas:oleo_gelo": ("Soma gelo e deixa o alvo gelado.", f"+{n3(trio('gelo'))} de dano, {oleo}", "nenhum"),
        "fendas:oleo_sagrado": ("Só fere a mais mortos-vivos e quem é fraco ao sagrado.", f"+{n3(trio('sagrado'))} de dano, {oleo}", "nenhum"),
        "fendas:frasco_nevoa": (f"Arremesso: numa área de {num(n1(r'nevoa: { raio'))} blocos, os inimigos comuns perdem de vista quem está dentro.", s3(trio(r"nevoa:[^\n]*ticks")), "nenhum"),
        "fendas:frasco_acido": (f"Arremesso: área de {num(n1(r'acido: { raio'))} blocos que fere, corrói a postura e faz o alvo sofrer mais dano.", s3(trio(r"acido:[^\n]*ticks")), "nenhum"),
        "fendas:frasco_gelo": (f"Arremesso: área de {num(n1(r'gelo: { raio'))} blocos que gela e atrasa. Quem está molhado congela.", s3(trio(r"gelo: { raio: [\d.]+, ticks")), "nenhum"),
        "fendas:bruxa_trocapele": ("O tipo de inimigo mais perto não vê nem fere você, até você bater.", s3(trio(r"trocapele: { ticks")),
                                   f"{round((n1(r'trocapele:[^\n]*dor') - 1) * 100)}% a mais de dano recebido por {num(n1(r'trocapele:[^\n]*preco') / 20)} s"),
        "fendas:bruxa_sapo": ("Pulo alto, sem dano de queda, e um lodo onde você cai.", s3(trio(r"sapo: { ticks")), f"depois, as pernas pesam por {num(n1(r'pernas') / 20)} s"),
        "fendas:bruxa_mentira": ("Uma cópia sua, parada, atrai os inimigos comuns.", s3(trio(r"mentira: { ticks")),
                                 f"{round(n1(r'mentira:[^\n]*vida') * 100)}% da vida que você tem na hora"),
        "fendas:bruxa_lua": (f"Só à noite: as magias custam {lua_m('mana')}% menos, ferem {lua_m('poder')}% mais e a mana volta {lua_m('volta')}% mais depressa.",
                             s3(trio(r"lua: { ticks")), f"depois, {num(n1('cansaco') / 20)} s de cansaço: magia fraca, mana lenta e passo pesado"),
    }
    vb = achar(r"const VANTAGEM_BRUXA = ([\d.]+);", ef, "vantagem da bruxa")
    vantagem = round((float(vb.group(1)) - 1) * 100) if vb else 0
    tipos = {"elixir": "Elixires", "oleo": "Óleos de arma", "frasco": "Frascos de arremesso", "bruxa": "Poções de bruxa"}
    secoes, indice = [], []
    preparos = lista_preparos()
    for i, nome, tipo in preparos:
        if i not in F and tipo != "borra":
            _warn(f"preparo sem texto na wiki: {nome}")
        if tipo not in tipos and tipo != "borra":
            _warn(f"tipo de preparo novo: {tipo}")
            tipos[tipo] = tipo.capitalize()
    for tipo, titulo in tipos.items():
        linhas = [[j.chip(i), *F.get(i, ("", "", ""))] for i, _, tp in preparos if tp == tipo]
        if linhas:
            indice.append((tipo, titulo))
            secoes.append(f'<h2 id="{tipo}">{titulo}</h2>' + tabela(["Preparo", "O que faz", "Força 1 / 2 / 3", "Preço"], linhas))
    pontos, uma, poupa, forca = lista("PONTOS"), lista("UM_A_MAIS"), lista("POUPA"), lista("FORCA_POR_NIVEL")
    maestria = [[n + 1, num(pontos[n]), num(forca[n]), f"{round(uma[n] * 100)}%", f"{round(poupa[n] * 100)}%"] for n in range(len(pontos))]
    quantos = len([1 for _, _, tp in preparos if tp != "borra"])
    indice += [("borra", "Borra"), ("maestria-de-alquimia", "Maestria")]
    return f"""<h1>Alquimia</h1>
<p>No caldeirão se fazem coisas que o suporte de poções não faz: elixires, óleos para armas, frascos de arremesso e poções de
bruxa. São {quantos} preparos.</p>
<h2 id="o-caldeirao">O caldeirão</h2>
<ul>
<li>É o do próprio Minecraft, <strong>com água e fogo embaixo</strong> (fogueira acesa, fogo ou magma). Os das casas de bruxa, da casa
alquímica e do Coven servem como estão.</li>
<li>Abra com a mão vazia ou segurando um ingrediente. Agachado, ou com balde, garrafa, tinta ou couro na mão, ele funciona como sempre.</li>
<li>Entram <strong>três ingredientes diferentes</strong>. Cada um carrega duas propriedades, que você só conhece depois de usar. Algumas se
anulam, e o que sobra com mais força decide o que sai.</li>
<li>Nada fica guardado no caldeirão: os ingredientes só saem da mochila quando o preparo entra. Uma pessoa por vez.</li>
<li>Quais misturas dão o quê, você descobre misturando, ouvindo quem entende do assunto no mundo ou lendo o que se anotou em baús.
O que você aprende fica no Diário, em <strong>Ofícios e Alquimia</strong>.</li>
</ul>
{chips(indice)}
<p>Um elixir e uma poção de bruxa por vez: o novo troca o anterior, mas o preço já começado continua. Morrer apaga o efeito e o
preço. Um óleo por arma. Chefes e inimigos de elite não caem em névoa, disfarce nem cópia. Entre jogadores valem as regras de
<a href="combate.html#pvp">PvP</a>.</p>
{"".join(secoes)}
<h2 id="borra">Borra do Caldeirão</h2>
<p>Mistura sem resultado vira Borra: um efeito bobo e inofensivo quando usada, ou um adubo fraco na plantação. Quando a mistura
chega perto de alguma coisa, o caldeirão dá um sinal.</p>
<h2 id="maestria-de-alquimia">Maestria</h2>
<p>Descobrir uma receita dá {num(um("DESCOBERTA"))} pontos. Repetir dá {num(um("REPETIR"))}, só nas {num(um("REPETICOES"))} primeiras repetições de cada uma.</p>
{tabela(["Nível", "Pontos", "Força do preparo", "Chance de render um a mais", "Chance de poupar um ingrediente"], maestria)}
<p>O conjunto <a href="armaduras.html#bruxa_pantano">Bruxa do Pântano</a> completo soma {round(um("BONUS_BRUXA") * 100)}% às duas chances nas poções de bruxa e
faz o efeito delas durar {vantagem}% mais.</p>"""


CSS = """
.receitas{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,330px),1fr));gap:1rem;margin:1rem 0}
.craft{margin:0}
.craft h3{margin:.1rem 0 .7rem}
.bancada{display:flex;align-items:center;gap:.6rem}
.grade{display:grid;grid-template-columns:repeat(3,3.5rem);grid-auto-rows:3.5rem;gap:3px}
.cel{display:flex;align-items:center;justify-content:center;text-align:center;border:1px solid #3a3a40;border-radius:4px;background:#0e0e10;
  font-family:var(--sans);font-size:.6rem;line-height:1.1;padding:2px;hyphens:auto;overflow:hidden}
.cel.vazia{opacity:.45}
.cel img{width:80%;height:80%;object-fit:contain;image-rendering:pixelated}
.cubo{position:relative;display:block;width:2.6rem;height:2.6rem;--l:1.32rem}
.cubo img,.cel .cubo img{position:absolute;left:50%;top:50%;width:var(--l);height:var(--l);margin:0;object-fit:fill;image-rendering:pixelated;transform-origin:0 0}
.cubo .f0{transform:matrix(.866,.5,-.866,.5,0,-21)}
.cubo .f1{transform:matrix(.866,.5,0,1,-18.3,-10.5);filter:brightness(.78)}
.cubo .f2{transform:matrix(.866,-.5,0,1,0,0);filter:brightness(.58)}
.cubo.mini{display:inline-block;width:24px;height:24px;--l:21px;zoom:.62;margin:0 1rem 0 .5rem;vertical-align:middle}
.cel img[src$="lightning_rod.png"]{transform:translateX(38%)}
.cel.mat{border-color:var(--gold);color:var(--gold);font-weight:600}
.cel.saida{width:4.2rem;height:4.2rem;flex-shrink:0;border-color:var(--gold-dim)}
.seta{color:var(--gold);font-size:1.3rem}
.leva{font-family:var(--sans);font-size:.8rem;color:var(--ink-dim);margin:.6rem 0 0;line-height:1.45}
.mini{width:24px;height:24px;object-fit:contain;image-rendering:pixelated;vertical-align:middle;margin-right:.35rem}
ul.colunas{columns:3 190px;list-style:none;padding:0;font-size:.95rem}
ul.colunas li{break-inside:avoid;margin:.15rem 0}
.magia p{margin:.4rem 0}
.card p.como{clear:both}
@media (max-width:500px){table th,table td,table:not(.md-table) th,table:not(.md-table) td{padding:.35rem .35rem;font-size:.84rem}}
.magia .stats{flex-wrap:wrap;gap:.4rem}
.magia .stats div{padding:.2rem .55rem;font-size:.82rem}
.desenho{margin:.5rem 0}
.shot.desenho img{aspect-ratio:auto;max-height:340px}
.poderes li{margin:.6rem 0}
.poderes small,li small{color:var(--ink-dim);font-family:var(--sans)}
.md-table td{vertical-align:top}
"""
