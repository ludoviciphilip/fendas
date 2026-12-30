#!/usr/bin/env python3
"""brilho.py -- o que acende à noite no Vibrant Visuals.

Regra INFERIDA de oito peças vistas no jogo (Luis, 27/12; docs/BRILHO.md), sem outra prova: com duas camadas no mesmo
lugar (base e passe emissivo), vale o MER da BASE. Base sem verde fica apagada, mesmo com o passe em 255.

Por isso cada entrada de TRATAMENTO dá à base um MER com verde só onde o passe desenha. Onde a peça foi aprovada com o
tratamento completo, o passe também ganha o mesmo MER e o alpha do nível (serve a quem joga sem Vibrant Visuals: no
entity_emissive_alpha o pixel brilha na proporção da transparência; 12 brilha cheio, 255 é superfície comum).
Nenhuma cor muda.

É o ÚLTIMO passo do build.sh: os geradores e o bb_import regravam as texturas e este script aplica por cima.
Também escreve os manequins fendas:brilho_<peça>_a/_b/_c do /fendas:teste → Comparar brilho e src/ui/brilho_dados.ts.

  brilho.py                aplica em FENDAS_ADDON_ROOT (ou addon/)
  brilho.py --lista X.md   só escreve a lista do estado das texturas (rode sobre um addon gerado, sem brilho)
"""
import colorsys
import json
import os
import re
import shutil
import sys
from pathlib import Path

from PIL import Image

ADDON = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else Path(__file__).resolve().parent.parent
RP, BP = ADDON / "RP", ADDON / "BP"
ENT = "textures/entity/"
# abaixo disto o pixel é "preto": fica em 255 e não emite, porque aceso é quase igual e com alpha baixo arriscaria sumir
ESCURO = 24
ALPHA_CHEIO = 12
# intensidade do alpha do passe (só sem Vibrant Visuals). 0.3 só existe para desfazer a amostra da 0.15.45
ALFA_MEDIO, ALFA_FORTE = 0.6, 1.0
ALFAS = (0.3, ALFA_MEDIO, ALFA_FORTE)
ANTES, FORTE = ENT + "brilho_antes/", ENT + "brilho_forte/"
VELHAS = (ENT + "brilho_mer/",)  # pasta da amostra anterior
MARCA = "_mer_b"  # nome dos MER daqui: é como se sabe que o texture_set no lugar já é nosso
VERDE_FORTE = 200  # a letra "mais forte" da comparação

# ------------------------------------------------------------------ material da base: (onde, metal, rugosidade)
# Fora das regras a base fica em metal 0 e rugosidade 255, o mesmo que o jogo usa sem texture_set.
# "pano": capa, saia, cauda e fitas nunca viram metal (vem da geometria, não da cor).
OURO = ("ouro", 220, 80)
PRATA = ("prata", 220, 75)
MATERIAL_ARMADURA = {
    "netherite": [("chapa", 180, 110)],
    # aprovada no jogo pelo dono: não mexer
    "sol_morto": [("placa", 180, 120), ("quente", 255, 70)],
    "catedral": [OURO],                        # marfim é pano; ouro velho é metal
    "colosso": [("bronze", 200, 110)],         # pedra fosca, faixas de bronze
    "coracao_bosque": [],                      # galhos e folhas
    "dragao": [],                              # osso e escama
    "inverno": [("gelo", 0, 50)],              # gelo polido; marinho e pelo são pano
    "opera_tempestade": [PRATA],               # casaca de pano com prata
    "pistoleiro": [("latao", 220, 90)],        # couro e pano não viram metal
    "rainha_lua": [PRATA, ("gelo", 0, 40)],    # prata das fases da lua, cristal liso
    "rainha_lua_cristal": [PRATA, ("gelo", 0, 40)],
    "rainha_lua_sangue": [PRATA, ("gelo", 0, 40)],
    "astronomo": [("latao", 220, 90)],         # aros de latão
    "bruxa_pantano": [],                       # pano
    "vidraca": [],                             # pano e pedra; o vidro é o próprio brilho
    "viuva_lua": [PRATA],                      # beiras de prata
    # trajes de mago: só o fio de ouro e a prata dos fechos viram metal; o pano fica fosco
    "mago_astronomo": [OURO, PRATA], "mago_astronomo_f": [OURO],
    "mago_viajante": [PRATA], "mago_viajante_f": [PRATA],
    "mago_arquimago": [OURO], "mago_arquimago_f": [OURO],
    # cortes femininos da Rainha: o vestido é pano claro (nunca metal); o cristal é liso
    "rainha_lua_f": [("gelo", 0, 40)],
    "rainha_lua_cristal_f": [("gelo", 0, 40)],
    "rainha_lua_sangue_f": [],
}

# ------------------------------------------------------------------ o que é tratado
# verde: emissivo na base onde o passe desenha. alfa: None = passe fica como o gerador fez.
# passe: o passe também ganha o MER. origem: de qual base emprestar o MER quando a variante não tem.


def _t(texturas, verde, alfa=None, passe=False, **k):
    return dict({"texturas": texturas, "verde": verde, "alfa": alfa, "passe": passe}, **k)


TRATAMENTO = {
    # pedido do dono: o mesmo tratamento aprovado na Sol Morto, em todas as armaduras com passe de brilho
    "armaduras": _t(["armaduras/*_glow"], 100, ALFA_MEDIO, True),
    # olhos e máscaras do Último Ator têm de ler a 15 blocos, de noite
    # o friso dourado vem do modelo com alpha 229 (build_ator.py, ALFA_FRISO) e acende fraco; brilho() só mexe em alpha 255,
    # então o 229 sobrevive e rodar duas vezes dá o mesmo resultado
    "ator": _t(["ator_glow"], 100, ALFA_MEDIO, True, fraco=(229, 18)),
    # a base não emitia em lugar nenhum
    "experimento": _t(["experimento*_glow"], 100, ALFA_MEDIO, True, origem="experimento"),
    "aroeira": _t(["guardiao_druida_glow"], 40, None, True),  # adorada: discreto, sem mudar cor nem material
    "semente": _t(["semente_travessa_glow"], 200, ALFA_FORTE, True),
    "sombra": _t(["sombra_desobediente_glow"], 100, ALFA_MEDIO, True),
    # mesma causa, antes classificadas como "no máximo" (o passe tinha MER, a base não): só a base muda
    "artefatos": _t(["artefatos/*_luz"], 100),
    "lua": _t(["lua/lua_?_luz"], 100),
    "formas": _t(["formas/*_glow"], 200),
    "vassouras": _t(["vassouras/vassoura_bruxa_luz", "vassouras/vassoura_vento_luz"], 200),
    "vassoura_lua": _t(["vassouras/vassoura_lua_luz"], 100),
    # magia: o nível que o passe já pedia, igual ao das outras magias
    "artes": _t(["vfx/art_*_luz", "vfx/tiro_art_*_luz"], 255),
}
# passe único (sem base): o emissivo vai só nos pixels do osso indicado. (geometria, osso, verde, alfa)
SOZINHAS = {"reitor_vela": ("reitor_vela", "chama", 200, ALFA_FORTE)}

# ------------------------------------------------------------------ comparação no jogo
# letra A, B, C de cada peça -> v: como era, n: novo (o que o build entrega), f: novo com verde 200
ORDEM = {"netherite": "nfv", "astronomo": "vnf", "rainha": "fvn", "aroeira": "nvf"}
COMPARA_ARMADURA = {"netherite": "netherite", "astronomo": "astronomo_f", "rainha": "rainha_lua_f"}
DRUIDA = "guardiao_druida"


def alvo(intensidade):
    if not 0 <= intensidade <= 1:
        raise ValueError(f"intensidade fora de 0..1: {intensidade}")
    return round(255 - intensidade * (255 - ALPHA_CHEIO))


def pixels(img):
    return zip(*[iter(img.tobytes())] * 4)


def mascara_de(img):
    return [a > 0 and max(r, g, b) >= ESCURO for r, g, b, a in pixels(img)]


def brilho(img, intensidade, mascara=None):
    """devolve a textura com o alpha do nível. Só muda pixel 100% opaco e não preto (e dentro da máscara, se houver):
    cor, pixel vazio e alpha intermediário (feito de propósito) ficam como estão, e nenhum pixel desenhado vira 0."""
    a = alvo(intensidade)
    out = img.convert("RGBA").copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, al = px[x, y]
            if al == 255 and max(r, g, b) >= ESCURO and (mascara is None or mascara[y * out.width + x]):
                px[x, y] = (r, g, b, a)
    return out


def _derivada(cur, orig):
    """cur é orig já passado por brilho() em algum nível?"""
    if cur.size != orig.size:
        return False
    alvos = {alvo(i) for i in ALFAS}
    a, b = cur.tobytes(), orig.tobytes()
    return all(a[i:i + 3] == b[i:i + 3] and (a[i + 3] == b[i + 3] or (b[i + 3] == 255 and a[i + 3] in alvos))
               for i in range(0, len(a), 4))


def le(p):
    return json.loads(re.sub(r"^\s*//.*$", "", p.read_text(), flags=re.M))


def grava(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n")


def controladores():
    out = {}
    for p in sorted((RP / "render_controllers").rglob("*.json")):
        out.update(le(p).get("render_controllers", {}))
    return out


def usos():
    """textura -> materiais que a desenham, em entidades e attachables (menos os manequins)"""
    rcs, uso = controladores(), {}
    for pasta in ("entity", "attachables"):
        for p in sorted((RP / pasta).rglob("*.json")):
            if p.name.startswith("brilho_"):
                continue
            d = le(p)
            desc = (d.get("minecraft:client_entity") or d.get("minecraft:attachable"))["description"]
            mats = {k.lower(): v for k, v in desc.get("materials", {}).items()}
            texs = {k.lower(): v for k, v in desc.get("textures", {}).items()}
            for rc in desc.get("render_controllers", []):
                c = rcs.get(rc if isinstance(rc, str) else next(iter(rc)))
                if not c:
                    continue  # controladores do jogo (item_default, armor)
                ms = {mats.get(v.split(".", 1)[-1].lower(), v) for m in c.get("materials", []) for v in m.values()}
                nomes = []
                for t in c.get("textures", []):
                    if t.lower().startswith("texture."):
                        nomes.append(t.split(".", 1)[1])
                        continue
                    arr = t.split("[")[0].lower()
                    for k, lista in c.get("arrays", {}).get("textures", {}).items():
                        if k.lower() == arr:
                            nomes += [x.split(".", 1)[1] for x in lista]
                for n in nomes:
                    if n.lower() in texs:
                        uso.setdefault(texs[n.lower()], set()).update(ms)
    return uso


def arquivos(globs):
    base = RP / "textures/entity"
    out = []
    for g in globs:
        achados = sorted((p for p in base.glob(g + ".png") if not p.stem.endswith((MARCA, "_mer"))),
                         key=lambda p: [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", p.stem)])
        if not achados:
            raise SystemExit(f"brilho: nenhuma textura para {g}")
        out += achados
    return out


def rel_de(p):
    return p.relative_to(RP).with_suffix("").as_posix()


def noutra(pasta, p):
    return RP / (pasta + p.relative_to(RP / "textures/entity").as_posix())


def base_de(p):
    base = p.with_name(re.sub(r"_(glow|luz)$", "", p.stem) + ".png")
    if base == p or not base.exists():
        raise SystemExit(f"brilho: {rel_de(p)} não tem a textura de base")
    return base


def armaduras():
    """nome do desenho -> (passe, base) de toda armadura com passe de brilho"""
    return {p.stem[:-5]: (p, base_de(p)) for p in arquivos(TRATAMENTO["armaduras"]["texturas"])}


# ------------------------------------------------------------------ MER (Vibrant Visuals)
def le_mer(p, tam):
    """o MER do texture_set ao lado de p, como imagem RGB; None se não houver"""
    ts = p.with_suffix(".texture_set.json")
    if not ts.exists():
        return None
    d = le(ts)["minecraft:texture_set"]
    v = d.get("metalness_emissive_roughness", d.get("metalness_emissive_roughness_subsurface"))
    if v is None:
        return None
    if isinstance(v, list):
        return Image.new("RGB", tam, tuple(v[:3]))
    f = next((p.parent / f"{v}{e}" for e in (".tga", ".png") if (p.parent / f"{v}{e}").exists()), None)
    if f is None:
        raise SystemExit(f"brilho: {ts} aponta para um MER que não existe")
    im = Image.open(f).convert("RGB")
    return im if im.size == tam else im.resize(tam, Image.NEAREST)


def grava_mer(p, mer):
    p.parent.mkdir(parents=True, exist_ok=True)
    mer.save(p.parent / f"{p.stem}{MARCA}.png")
    grava(p.with_suffix(".texture_set.json"), {"format_version": "1.16.100", "minecraft:texture_set": {
        "color": p.stem, "metalness_emissive_roughness": p.stem + MARCA}})


def guarda_original(p):
    """copia p (cor e texture_set) para brilho_antes. Chame depois de limpa(), com p ainda como o gerador deixou."""
    copia = noutra(ANTES, p)
    copia.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(p, copia)
    ts = p.with_suffix(".texture_set.json")
    if ts.exists() and MARCA not in ts.read_text():
        shutil.copyfile(ts, copia.with_suffix(".texture_set.json"))
        for k, v in le(ts)["minecraft:texture_set"].items():
            if k != "color" and isinstance(v, str):
                for e in (".tga", ".png"):
                    if (p.parent / f"{v}{e}").exists():
                        shutil.copyfile(p.parent / f"{v}{e}", copia.parent / f"{v}{e}")
    return copia


def limpa():
    """tira o que uma rodada anterior deixou numa árvore não regerada: devolve os originais guardados (inclusive os da
    amostra da 0.15.45: forjado, nova, clériga, guardião, cajado, raio) e apaga manequins e cópias"""
    antes = RP / ANTES
    for copia in sorted(antes.rglob("*.png")) if antes.is_dir() else []:
        p = RP / "textures/entity" / copia.relative_to(antes)
        if copia.stem.endswith((MARCA, "_mer")) or not p.exists():
            continue
        if _derivada(Image.open(p).convert("RGBA"), Image.open(copia).convert("RGBA")):
            shutil.copyfile(copia, p)
        ts, ts_c = p.with_suffix(".texture_set.json"), copia.with_suffix(".texture_set.json")
        if ts.exists() and MARCA in ts.read_text():
            (p.parent / f"{p.stem}{MARCA}.png").unlink(missing_ok=True)
            if ts_c.exists():
                shutil.copyfile(ts_c, ts)
            else:
                ts.unlink()
    for pasta in (ANTES, FORTE) + VELHAS:
        shutil.rmtree(RP / pasta, ignore_errors=True)
    for p in [*(RP / "entity").glob("brilho_*.entity.json"), *(BP / "entities").glob("brilho_*.json")]:
        p.unlink()


# ------------------------------------------------------------------ material
def _onde(nome, c):
    h, s, v = colorsys.rgb_to_hsv(c[0] / 255, c[1] / 255, c[2] / 255)
    if nome == "quente":
        return 0.03 <= h <= 0.16 and s > 0.45 and v > 0.3
    if nome == "placa":
        return s < 0.3 and v < 0.45
    if nome == "chapa":  # o metal quase preto da netherite; o forro e a capa são mais escuros
        return s < 0.3 and 0.17 <= v < 0.5
    if nome == "ouro":
        return 0.085 <= h <= 0.16 and s > 0.42 and v > 0.4
    if nome == "latao":  # couro marrom tem matiz mais baixo (0.06)
        return 0.085 <= h <= 0.16 and s > 0.4 and v > 0.38
    if nome == "bronze":
        return 0.04 <= h <= 0.12 and s > 0.45 and v > 0.3
    if nome == "prata":
        return s < 0.22 and v > 0.58
    if nome == "gelo":
        return 0.48 <= h <= 0.64 and 0.08 <= s <= 0.6 and v > 0.72
    raise ValueError(nome)


def pano_de(nome, tam):
    """pixels do atlas que são só de capa, saia, cauda e fitas"""
    pano = bytearray(tam[0] * tam[1])
    for f in (RP / "models/entity/armaduras").glob(f"{nome}_*.geo.json"):
        if f.name[len(nome) + 1:-len(".geo.json")] not in ("elmo", "peito", "calca", "bota"):
            continue
        for osso in le(f)["minecraft:geometry"][0]["bones"]:
            if not re.match(r"capa|saia|cauda|fita", osso["name"]):
                continue
            for cubo in osso.get("cubes", []):
                for face in cubo["uv"].values():
                    (u, v), (w, h) = face["uv"], face["uv_size"]
                    for y in range(int(min(v, v + h)), int(max(v, v + h))):
                        for x in range(int(min(u, u + w)), int(max(u, u + w))):
                            pano[y * tam[0] + x] = 1
    return pano


def material(cor, mer, mascara, regras, verde, rug_brilho=None, pano=None):
    """regras de metal e rugosidade sobre o MER; onde o passe acende, o verde é `verde`"""
    out = bytearray(mer.tobytes())
    for i, c in enumerate(pixels(cor)):
        if not c[3]:
            continue
        for onde, metal, rug in regras:
            if _onde(onde, c) and not (metal and pano and pano[i]):
                out[3 * i], out[3 * i + 2] = metal, rug
        if mascara[i]:
            out[3 * i + 1] = verde
            if rug_brilho is not None:
                out[3 * i + 2] = rug_brilho
    return Image.frombytes("RGB", cor.size, bytes(out))


def _so_verde(mer, mascara, verde):
    r, _, b = mer.split()
    g = Image.new("L", mer.size)
    g.putdata([verde if m else 0 for m in mascara])
    return Image.merge("RGB", (r, g, b))


def _com_verde(mer, onde, verde):
    r, g, b = mer.split()
    g.putdata([verde if o else v for v, o in zip(g.tobytes(), onde)])
    return Image.merge("RGB", (r, g, b))


def _sem_outro_uso(uso, p):
    outros = {m for m in uso.get(rel_de(p), set()) if "emissive" not in m}
    if outros:
        # passe base ou alphablend: baixar o alpha abriria buraco ou mudaria a transparência
        raise SystemExit(f"brilho: {rel_de(p)} também é desenhada com {sorted(outros)}")


def mascara_osso(geometria, osso, img):
    """pixels desenhados nas caixas (box uv) do osso"""
    dentro = bytearray(img.width * img.height)
    for b in le(RP / f"models/entity/{geometria}.geo.json")["minecraft:geometry"][0]["bones"]:
        if b["name"] != osso:
            continue
        for c in b["cubes"]:
            (u, v), (w, h, d) = c["uv"], (int(n) for n in c["size"])
            for y in range(v, v + d + h):
                for x in range(u, u + 2 * (w + d)):
                    dentro[y * img.width + x] = 1
    out = [bool(d and m) for d, m in zip(dentro, mascara_de(img))]
    if not any(out):
        raise SystemExit(f"brilho: o osso {osso} de {geometria} não desenha nada")
    return out


def aplica():
    """devolve [(grupo, passe, base, máscara, verde)]"""
    uso = usos()
    feitas = []
    for grupo, cfg in TRATAMENTO.items():
        emprestado = None
        if "origem" in cfg:  # lido antes de qualquer escrita
            o = RP / f"textures/entity/{cfg['origem']}.png"
            emprestado = le_mer(o, Image.open(o).size)
        for p in arquivos(cfg["texturas"]):
            base = base_de(p)
            img = Image.open(p).convert("RGBA")
            cor = Image.open(base).convert("RGBA")
            if img.size != cor.size:
                raise SystemExit(f"brilho: {rel_de(p)} e a base têm tamanhos diferentes")
            mascara = mascara_de(img)
            mer = le_mer(base, cor.size) or (emprestado and emprestado.copy()) or Image.new("RGB", cor.size, (0, 0, 255))
            if grupo == "armaduras":
                nome = p.stem[:-5]
                # o MER gravado pode ser de um desenho anterior da peça: o verde dele não vale, só o do passe de agora
                vr, _, vb = mer.convert("RGB").split()
                mer = Image.merge("RGB", (vr, Image.new("L", cor.size, 0), vb))
                desenho = re.sub(r"(_[23])?(_f)?$", "", nome)
                if desenho not in MATERIAL_ARMADURA:
                    raise SystemExit(f"brilho: a armadura {nome} tem brilho e não tem material em MATERIAL_ARMADURA")
                sol = desenho == "sol_morto"
                mer = material(cor, mer, mascara, MATERIAL_ARMADURA.get(nome, MATERIAL_ARMADURA[desenho]), cfg["verde"], 40,
                               None if sol else pano_de(nome, cor.size))
            else:
                mer = material(cor, mer, mascara, [], cfg["verde"])
            # pixels de brilho fraco, marcados pelo alpha da textura do modelo (lido antes de brilho() regravar)
            alfa_fraco, verde_fraco = cfg.get("fraco", (None, 0))
            fraco = [m and a == alfa_fraco for m, a in zip(mascara, img.getchannel("A").tobytes())]
            mer = _com_verde(mer, fraco, verde_fraco)
            grava_mer(base, mer)
            if cfg["passe"]:
                grava_mer(p, _com_verde(_so_verde(mer, mascara, cfg["verde"]), fraco, verde_fraco))
            if cfg["alfa"] is not None:
                _sem_outro_uso(uso, p)
                brilho(img, cfg["alfa"]).save(p)
            feitas.append((grupo, p, base, mascara, cfg["verde"]))
    for nome, (geometria, osso, verde, alfa) in SOZINHAS.items():
        p = RP / f"textures/entity/{nome}.png"
        img = Image.open(p).convert("RGBA")
        mascara = mascara_osso(geometria, osso, img)
        grava_mer(p, _so_verde(Image.new("RGB", img.size, (0, 0, 255)), mascara, verde))
        _sem_outro_uso(uso, p)
        brilho(img, alfa, mascara).save(p)
        feitas.append((nome, p, p, mascara, verde))
    return feitas


# peças que no desenho aprovado não têm luz nenhuma em repouso (o brilho delas só vem no golpe)
APAGADAS = {"mascara_luz"}


def confere(feitas):
    """a regra, medida nos arquivos gravados: a base emite em todo pixel que o passe desenha sobre ela, e em nenhum
    outro. Devolve {armadura: (pixels do brilho, deles emitindo na base, pixels fora emitindo)}"""
    tabela = {}
    for grupo, p, base, mascara, _ in feitas:
        cor = Image.open(base).convert("RGBA")
        mer = le_mer(base, cor.size)
        if mer is None:
            raise SystemExit(f"brilho: {rel_de(base)} ficou sem MER")
        verde = mer.getchannel("G").tobytes()
        alfa = cor.getchannel("A").tobytes()
        debaixo = sum(1 for i, m in enumerate(mascara) if m and alfa[i])
        emitem = sum(1 for i, m in enumerate(mascara) if m and alfa[i] and verde[i])
        fora = sum(1 for i, m in enumerate(mascara) if not m and verde[i])
        # o Experimento herda o verde que a base de origem já tinha (aprovado assim no jogo)
        if emitem != debaixo or (not emitem) != (p.stem in APAGADAS) or (fora and grupo != "experimento"):
            raise SystemExit(f"brilho: {rel_de(base)}: {emitem}/{debaixo} do brilho emitem, {fora} fora")
        if grupo == "armaduras":
            tabela[p.stem[:-5]] = (debaixo, emitem, fora)
    return tabela


def grava_dados(tabela):
    """o que o simbrilho confere no jogo (ele não lê PNG)"""
    linhas = "".join(f"  {k}: [{a}, {b}, {c}],\n" for k, (a, b, c) in sorted(tabela.items()))
    texto = ("// Gerado por scripts/brilho.py. Não editar.\n"
             "/** armadura -> [pixels do passe de brilho, deles com verde no MER da base, pixels fora do brilho com verde] */\n"
             f"export const ARMADURAS_BRILHO: Record<string, [number, number, number]> = {{\n{linhas}}};\n")
    f = ADDON / "src/ui/brilho_dados.ts"
    if f.parent.is_dir() and (not f.exists() or f.read_text() != texto):
        f.write_text(texto)


# ------------------------------------------------------------------ manequins para comparar no jogo
def guarda_comparacao():
    """originais (letra "como era") das peças comparadas; antes de aplica()"""
    todas = armaduras()
    pares = [todas[n] for n in COMPARA_ARMADURA.values()]
    d = RP / f"textures/entity/{DRUIDA}_glow.png"
    pares.append((d, base_de(d)))
    for par in pares:
        for p in par:
            guarda_original(p)
    return pares


def faz_fortes(pares):
    """cópias do que o build entrega, com verde 200 no lugar do verde do nível"""
    for p, base in pares:
        for t in (p, base):
            f = noutra(FORTE, t)
            f.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(t, f)
            mer = le_mer(t, Image.open(t).size)
            r, g, b = mer.split()
            grava_mer(f, Image.merge("RGB", (r, g.point(lambda v: VERDE_FORTE if v else 0), b)))


def _versao(texturas, v):
    """v: como era; n: o que o build entrega; f: o mesmo com verde 200"""
    pasta = {"v": ANTES, "n": ENT, "f": FORTE}[v]
    out = {k: pasta + t[len(ENT):] for k, t in texturas.items()}
    faltam = [t for t in out.values() if not (RP / (t + ".png")).exists()]
    if faltam:
        raise SystemExit(f"brilho: comparação sem textura: {faltam}")
    return out


def pecas():
    """peça -> (descrição do cliente sem identificador, altura)"""
    rcs, out = {}, {}
    for peca, i in COMPARA_ARMADURA.items():
        d = {"materials": {"default": "entity_alphatest", "luz": "entity_emissive_alpha"},
             "textures": {"default": f"{ENT}armaduras/{i}", "luz": f"{ENT}armaduras/{i}_glow"},
             "geometry": {}, "render_controllers": []}
        for p in ("elmo", "peito", "calca", "bota"):
            d["geometry"][p] = f"geometry.fendas.arm_{i}_{p}"
            for camada, mat, tex in (("", "default", "default"), ("_luz", "luz", "luz")):
                rc = f"controller.render.brilho_{p}{camada}"
                rcs[rc] = {"geometry": f"Geometry.{p}", "materials": [{"*": f"Material.{mat}"}], "textures": [f"Texture.{tex}"]}
                d["render_controllers"].append(rc)
        out[peca] = (d, 2.4)
    d = dict(le(RP / f"entity/npc_{DRUIDA}.entity.json")["minecraft:client_entity"]["description"])
    d.pop("spawn_egg", None)
    d["scripts"] = {"animate": ["idle"]}  # só o repouso, igual nas três
    out["aroeira"] = (d, 2.4)
    grava(RP / "render_controllers/brilho_compara.rc.json", {"format_version": "1.10.0", "render_controllers": rcs})
    (RP / "animations/brilho_compara.animation.json").unlink(missing_ok=True)  # o raio em pé da amostra anterior
    return out


def comparacao():
    ids = []
    for peca, (desc, altura) in pecas().items():
        for letra, versao in zip("abc", ORDEM[peca]):
            ident = f"fendas:brilho_{peca}_{letra}"
            d = dict(desc, identifier=ident, textures=_versao(desc["textures"], versao))
            grava(RP / f"entity/brilho_{peca}_{letra}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": d}})
            descricao = {"identifier": ident, "is_spawnable": False, "is_summonable": True, "is_experimental": False}
            # sem IA, sem física, sem dano e sem acerto: é só um manequim
            comp = {"minecraft:type_family": {"family": ["fendas_brilho", "inanimate"]},
                    "minecraft:collision_box": {"width": 0.1, "height": altura},
                    "minecraft:custom_hit_test": {"hitboxes": [{"width": 0.0, "height": 0.0, "pivot": [0, -60, 0]}]},
                    "minecraft:health": {"value": 1, "max": 1},
                    "minecraft:physics": {"has_gravity": False, "has_collision": False},
                    "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                    "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
                    "minecraft:knockback_resistance": {"value": 1.0},
                    "minecraft:nameable": {"always_show": True, "allow_name_tag_renaming": False},
                    "minecraft:fire_immune": {}}
            grava(BP / f"entities/brilho_{peca}_{letra}.json", {"format_version": "1.21.60", "minecraft:entity": {"description": descricao, "components": comp}})
            ids.append(ident)
    return ids


# ------------------------------------------------------------------ lista do estado de cada textura
def _estado(p, tam, acesos):
    """(texto, verde médio nos pixels acesos ou None) do MER ao lado de p"""
    mer = le_mer(p, tam)
    if mer is None:
        return "sem texture_set", None
    g = mer.getchannel("G").tobytes()
    media = round(sum(g[i] for i in acesos) / max(1, len(acesos)))
    cobre = round(100 * sum(1 for i in acesos if g[i]) / max(1, len(acesos)))
    return f"mapa G {media} em {cobre}%", media


def lista(saida):
    linhas = {}
    for rel, mats in sorted(usos().items()):
        p = RP / (rel + ".png")
        if not any("emissive" in m for m in mats) or not p.exists():
            continue
        im = Image.open(p).convert("RGBA")
        acesos = [i for i, m in enumerate(mascara_de(im)) if m]
        if not acesos:
            continue
        proprio, _ = _estado(p, im.size, acesos)
        base = p.with_name(re.sub(r"_(glow|luz)(_v\d)?$", "", p.stem) + ".png")
        da_base = "-"
        if base != p and base.exists() and Image.open(base).size == im.size:
            da_base = _estado(base, im.size, acesos)[0]
        linhas.setdefault(re.sub(r"_\d+$", "", rel) if "/vfx/" in rel else rel, [0, proprio, da_base])[0] += 1
    L = [f"| {k[len(ENT):]}{f' ({q} quadros)' if q > 1 else ''} | {a} | {b} |" for k, (q, a, b) in sorted(linhas.items())]
    Path(saida).write_text("| textura | MER do passe | MER da base |\n|---|---|---|\n" + "\n".join(L) + "\n")
    return len(L)


def confere_chave():
    """a chave que o botão revela (src/ui/brilho_compara.ts) tem de ser a daqui"""
    ts = ADDON / "src/ui/brilho_compara.ts"
    if not ts.exists():
        return
    no_jogo = dict(re.findall(r'^  (\w+): \["[^"]+", "([vnf]{3})"', ts.read_text(), re.M))
    if no_jogo != ORDEM:
        raise SystemExit(f"brilho: PECAS do brilho_compara.ts não bate com ORDEM: {no_jogo}")


def main():
    confere_chave()
    if "--lista" in sys.argv:
        print("lista:", lista(sys.argv[sys.argv.index("--lista") + 1]), "linhas")
        return
    limpa()
    pares = guarda_comparacao()
    feitas = aplica()
    tabela = confere(feitas)
    grava_dados(tabela)
    faz_fortes(pares)
    ids = comparacao()
    for grupo in [*TRATAMENTO, *SOZINHAS]:
        print(f"brilho: {grupo}: {sum(1 for f in feitas if f[0] == grupo)} texturas")
    print(f"brilho: {len(tabela)} armaduras conferidas, {len(feitas)} no total, {len(ids)} manequins")


if __name__ == "__main__":
    main()
