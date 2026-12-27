#!/usr/bin/env python3
"""brilho.py -- o quanto cada peça acende à noite.

Dois caminhos, ambos aplicados só nas peças de AMOSTRA:

1. Vibrant Visuals (o que o dono usa): quem manda é o MER do texture_set (verde = emissivo, vermelho = metal,
   azul = rugosidade). Cada passe de brilho ganha texture_set próprio e a base ganha metal/rugosidade por material.
2. Sem Vibrant Visuals: no material entity_emissive_alpha o pixel brilha na proporção da TRANSPARÊNCIA
   (Bedrock Wiki, visuals/glowing-texture): 12 brilha cheio, 255 é superfície comum, 0 é descartado.

É o ÚLTIMO passo do build.sh: os geradores e o bb_import regravam as texturas e este script aplica por cima.
Também escreve os manequins fendas:brilho_<peça>_a/_b/_c do /fendas:teste → Comparar brilho.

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

# nível -> (intensidade do alpha, verde do MER). Na Mojang os olhos ficam em 5 a 64 (enderman 32, phantom 64).
NIVEIS = {"fraco": (0.3, 40), "medio": (0.6, 100), "forte": (1.0, 200)}
# abaixo disto o pixel é "preto": fica em 255 e não emite, porque aceso é quase igual e com alpha baixo arriscaria sumir
ESCURO = 24
ALPHA_CHEIO = 12
ANTES, SO_MER = "textures/entity/brilho_antes/", "textures/entity/brilho_mer/"
MARCA = "_mer_b"  # nome dos MER daqui: é como se sabe que o texture_set no lugar já é nosso

# peça -> nível, passes de brilho (globs sob textures/entity/) e material da base: (onde, metal, rugosidade)
# onde: brilho (pixels que acendem), metal (já metálicos), quente (ouro/cobre/latão), placa (cinza), vidro (translúcido)
AMOSTRA = {
    "cleriga": {"nivel": "forte", "texturas": ["cleriga_corrompida_glow"], "material": [("brilho", None, 30)]},
    "experimento": {"nivel": "medio", "texturas": ["experimento*_glow"], "mer_de": "experimento",
                    "material": [("quente", 255, 90), ("vidro", 0, 20), ("brilho", 0, 30)]},
    "forjado": {"nivel": "medio", "texturas": ["npc/forjado_r1_glow"], "material": [("metal", None, 70), ("brilho", None, 30)]},
    "guardiao": {"nivel": "forte", "texturas": ["guardiao_gelo_glow"], "material": [("tudo", None, 100), ("brilho", None, 20)]},
    "cajado": {"nivel": "medio", "texturas": ["armas/cajado_erudito_fx"], "base": ["armas/cajado_erudito"],
               "material": [("quente", 255, 80)]},
    "armadura": {"nivel": "medio", "texturas": ["armaduras/sol_morto_glow", "armaduras/sol_morto_f_glow"],
                 "material": [("placa", 180, 120), ("quente", 255, 70), ("brilho", None, 40)]},
    "nova": {"nivel": "fraco", "texturas": ["vfx/mg_nova_*"], "material": []},
    "raio": {"nivel": "medio", "texturas": ["vfx/mg_raio_liga_*"], "material": []},
}
# letra A, B, C de cada peça -> v: como era, m: só o MER novo, n: MER novo e alpha novo (o que o build entrega)
ORDEM = {"cleriga": "vnm", "experimento": "nvm", "forjado": "mvn", "guardiao": "nmv",
         "cajado": "vmn", "armadura": "mnv", "nova": "nvm", "raio": "vnm"}


def alvo(intensidade):
    if not 0 <= intensidade <= 1:
        raise ValueError(f"intensidade fora de 0..1: {intensidade}")
    return round(255 - intensidade * (255 - ALPHA_CHEIO))


def brilho(img, intensidade):
    """devolve a textura com o alpha do nível. Só muda pixel 100% opaco e não preto: cor, pixel vazio e alpha
    intermediário (feito de propósito) ficam como estão, e nenhum pixel desenhado vira 0."""
    a = alvo(intensidade)
    out = img.convert("RGBA").copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, al = px[x, y]
            if al == 255 and max(r, g, b) >= ESCURO:
                px[x, y] = (r, g, b, a)
    return out


def _derivada(cur, orig):
    """cur é orig já passado por brilho() em algum nível? (rodar duas vezes, ou trocar o nível sem regerar)"""
    if cur.size != orig.size:
        return False
    alvos = {alvo(i) for i, _ in NIVEIS.values()}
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


def guarda_original(p):
    """copia p (cor e texture_set) para brilho_antes. O texture_set só é copiado enquanto ainda for o do gerador."""
    copia = noutra(ANTES, p)
    copia.parent.mkdir(parents=True, exist_ok=True)
    cur = Image.open(p).convert("RGBA")
    if not (copia.exists() and _derivada(cur, Image.open(copia).convert("RGBA"))):
        cur.save(copia)
    ts, ts_c = p.with_suffix(".texture_set.json"), copia.with_suffix(".texture_set.json")
    if ts.exists() and MARCA in ts.read_text():
        return copia
    ts_c.unlink(missing_ok=True)
    if ts.exists():
        shutil.copyfile(ts, ts_c)
        for k, v in le(ts)["minecraft:texture_set"].items():
            if k != "color" and isinstance(v, str):
                for e in (".tga", ".png"):
                    if (p.parent / f"{v}{e}").exists():
                        shutil.copyfile(p.parent / f"{v}{e}", copia.parent / f"{v}{e}")
    return copia


def grava_mer(p, mer):
    mer.save(p.parent / f"{p.stem}{MARCA}.png")
    grava(p.with_suffix(".texture_set.json"), {"format_version": "1.16.100", "minecraft:texture_set": {
        "color": p.stem, "metalness_emissive_roughness": p.stem + MARCA}})


def _onde(nome, c, m, aceso):
    if nome == "tudo":
        return True
    if nome == "brilho":
        return aceso
    if nome == "metal":
        return m[0] > 0
    if nome == "vidro":
        return c[3] < 255
    h, s, v = colorsys.rgb_to_hsv(c[0] / 255, c[1] / 255, c[2] / 255)
    if nome == "quente":
        return 0.03 <= h <= 0.16 and s > 0.45 and v > 0.3
    if nome == "placa":
        return s < 0.3 and v < 0.45
    raise ValueError(nome)


def material(cor, mer, mascara, regras, verde):
    """aplica as regras sobre o MER; onde o passe de brilho acende, o verde é o do nível"""
    out = bytearray(mer.tobytes())
    for i, c in enumerate(zip(*[iter(cor.tobytes())] * 4)):
        if not c[3]:
            continue
        aceso = mascara is not None and mascara[i]
        m = out[3 * i:3 * i + 3]
        for onde, metal, rug in regras:
            if _onde(onde, c, m, aceso):
                if metal is not None:
                    out[3 * i] = metal
                if rug is not None:
                    out[3 * i + 2] = rug
        if aceso:
            out[3 * i + 1] = verde
    return Image.frombytes("RGB", cor.size, bytes(out))


def mascara_de(img):
    return [a > 0 and max(r, g, b) >= ESCURO for r, g, b, a in zip(*[iter(img.tobytes())] * 4)]


def aplica():
    uso = usos()
    feitas = {}
    for peca, cfg in AMOSTRA.items():
        intensidade, verde = NIVEIS[cfg["nivel"]]
        bases = arquivos(cfg.get("base", []))
        for p in arquivos(cfg["texturas"]):
            rel = rel_de(p)
            outros = {m for m in uso.get(rel, set()) if "emissive" not in m}
            if outros:
                # passe base ou alphablend: baixar o alpha abriria buraco ou mudaria a transparência
                raise SystemExit(f"brilho: {rel} também é desenhada com {sorted(outros)}")
            copia = guarda_original(p)
            orig = Image.open(copia).convert("RGBA")
            mascara = mascara_de(orig)
            # passe de brilho: emite onde há desenho; metal e rugosidade iguais aos da base por baixo
            base = p.with_name(re.sub(r"_glow$", "", p.stem) + ".png")
            mer_passe = Image.new("RGB", orig.size, (0, 0, 255))
            if p.stem.endswith("_glow") and base.exists() and Image.open(base).size == orig.size:
                antes_base = guarda_original(base)
                mer = le_mer(antes_base, orig.size)
                if mer is None and "mer_de" in cfg:
                    mer = le_mer(guarda_original(base.with_name(cfg["mer_de"] + ".png")), orig.size)
                if mer is None:
                    mer = Image.new("RGB", orig.size, (0, 0, 255))
                mer = material(Image.open(antes_base).convert("RGBA"), mer, mascara, cfg["material"], verde)
                grava_mer(base, mer)
                mer_passe = mer
            r, _, b = mer_passe.split()
            g = Image.new("L", orig.size)
            g.putdata([verde if m else 0 for m in mascara])
            grava_mer(p, Image.merge("RGB", (r, g, b)))
            novo = brilho(orig, intensidade)
            novo.save(p)
            # a versão "só Vibrant": alpha de antes, MER novo
            so = noutra(SO_MER, p)
            so.parent.mkdir(parents=True, exist_ok=True)
            orig.save(so)
            grava_mer(so, Image.merge("RGB", (r, g, b)))
            alfas = novo.getchannel("A").tobytes()
            feitas[rel] = (cfg["nivel"], alfas.count(alvo(intensidade)), alfas.count(255))
        for p in bases:  # base sem passe próprio com o mesmo desenho (cajado): só material
            copia = guarda_original(p)
            cor = Image.open(copia).convert("RGBA")
            mer = le_mer(copia, cor.size) or Image.new("RGB", cor.size, (0, 0, 255))
            grava_mer(p, material(cor, mer, None, cfg["material"], verde))
    return feitas


# ------------------------------------------------------------------ manequins para comparar no jogo
def _versao(texturas, v):
    """v: tudo de antes; m: brilho com MER novo e alpha de antes (a base já é a nova); n: o que o build entrega"""
    passes = {rel_de(p) for c in AMOSTRA.values() for p in arquivos(c["texturas"])}

    def troca(t):
        if v == "v" and (RP / (ANTES + t[len("textures/entity/"):] + ".png")).exists():
            return ANTES + t[len("textures/entity/"):]
        if v == "m" and t in passes:
            return SO_MER + t[len("textures/entity/"):]
        return t

    return {k: troca(t) for k, t in texturas.items()}


def _pico(globs):
    """o quadro com mais pixels desenhados"""
    return rel_de(max(arquivos(globs), key=lambda p: sum(Image.open(p).convert("RGBA").getchannel("A").histogram()[1:])))


def _cliente(nome):
    return le(RP / f"entity/{nome}.entity.json")["minecraft:client_entity"]["description"]


def _criatura(nome):
    d = dict(_cliente(nome))
    d.pop("spawn_egg", None)
    # só o repouso, igual em todos
    scripts = {k: v for k, v in d.get("scripts", {}).items() if k != "animate"}
    if "idle" in d.get("animations", {}):
        scripts["animate"] = ["idle"]
    d["scripts"] = scripts
    return d


def pecas():
    """peça -> (descrição do cliente sem identificador, altura, propriedades, componentes)"""
    peca = "controller.render.brilho_peca"
    rcs = {peca: {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}}
    out = {}
    out["cleriga"] = (_criatura("cleriga_corrompida"), 2.6, {"fendas:acao": [0, 21, 0]}, {})
    # elemento 1 (fogo): o frasco aceso mostra mais brilho que o vazio
    out["experimento"] = (_criatura("experimento"), 3.3, {"fendas:estado": [0, 13, 0], "fendas:elemento": [0, 4, 1], "fendas:racha": [0, 2, 0]}, {})
    out["forjado"] = (_criatura("npc"), 2.2, {}, {"minecraft:variant": {"value": 5}, "minecraft:mark_variant": {"value": 1}})
    out["guardiao"] = (_criatura("guardiao_gelo"), 3.7, {"fendas:acao": [0, 30, 0]}, {})

    cajado = le(RP / "attachables/cajado_erudito.json")["minecraft:attachable"]["description"]
    out["cajado"] = ({
        "materials": {"default": "entity_alphatest", "fx": "entity_emissive_alpha"},
        "textures": {k: cajado["textures"][k] for k in ("default", "fx")},
        "geometry": {k: cajado["geometry"][k] for k in ("default", "fx")},
        "animations": {k: cajado["animations"][k] for k in ("repouso", "quadros")},
        "scripts": {"animate": ["repouso", "quadros"]},
        "render_controllers": [peca, "controller.render.fendas_foco_fx"],
    }, 2.4, {}, {})

    d = {"materials": {"default": "entity_alphatest", "luz": "entity_emissive_alpha"},
         "textures": {"default": "textures/entity/armaduras/sol_morto", "luz": "textures/entity/armaduras/sol_morto_glow"},
         "geometry": {}, "render_controllers": []}
    for p in ("elmo", "peito", "calca", "bota"):
        d["geometry"][p] = f"geometry.fendas.arm_sol_morto_{p}"
        for camada, mat, tex in (("", "default", "default"), ("_luz", "luz", "luz")):
            rc = f"controller.render.brilho_{p}{camada}"
            rcs[rc] = {"geometry": f"Geometry.{p}", "materials": [{"*": f"Material.{mat}"}], "textures": [f"Texture.{tex}"]}
            d["render_controllers"].append(rc)
    out["armadura"] = (d, 2.4, {}, {})

    # o raio nasce deitado para voar; em pé cabe ao lado dos outros
    grava(RP / "animations/brilho_compara.animation.json", {"format_version": "1.8.0", "animations": {
        "animation.fendas.brilho_em_pe": {"loop": True, "bones": {"deita": {"rotation": [-90, 0, 0]}}}}})
    for k, efeito, tam, altura in (("nova", "vfx_mg_nova", 0.2, 1.6), ("raio", "vfx_mg_raio_liga", 0.6, 2.6)):
        e = _cliente(efeito)
        out[k] = ({"materials": e["materials"], "textures": {"default": _pico(AMOSTRA[k]["texturas"])},
                   "geometry": e["geometry"], "scripts": {"scale": str(tam)}, "render_controllers": [peca]}, altura, {}, {})
    out["raio"][0]["animations"] = {"em_pe": "animation.fendas.brilho_em_pe"}
    out["raio"][0]["scripts"]["animate"] = ["em_pe"]
    grava(RP / "render_controllers/brilho_compara.rc.json", {"format_version": "1.10.0", "render_controllers": rcs})
    return out


def comparacao():
    ids = []
    for peca, (desc, altura, props, extras) in pecas().items():
        for letra, versao in zip("abc", ORDEM[peca]):
            ident = f"fendas:brilho_{peca}_{letra}"
            d = dict(desc, identifier=ident, textures=_versao(desc["textures"], versao))
            grava(RP / f"entity/brilho_{peca}_{letra}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": d}})
            descricao = {"identifier": ident, "is_spawnable": False, "is_summonable": True, "is_experimental": False}
            if props:
                descricao["properties"] = {k: {"type": "int", "range": [lo, hi], "default": ini, "client_sync": True} for k, (lo, hi, ini) in props.items()}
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
                    "minecraft:fire_immune": {}, **extras}
            grava(BP / f"entities/brilho_{peca}_{letra}.json", {"format_version": "1.21.60", "minecraft:entity": {"description": descricao, "components": comp}})
            ids.append(ident)
    return ids


# ------------------------------------------------------------------ lista do estado de cada textura
AREA = r"onda|explosao|nova|chuva|muralha|estandarte|nevoa|aura|circulo|zona|campo|lua_cheia|sol|veu|domo|funil|moinho|meteoro|pilar"


def nivel_sugerido(rel, vivos):
    n = rel[len("textures/entity/"):]
    if n.startswith("vfx/"):
        return "fraco" if re.search(AREA, n) else "médio"
    if n.startswith(("armas/", "armaduras/", "aureolas/", "luvas/")):
        return "médio"
    return "forte" if "olho" in n or vivos < 1500 else "médio"


def _estado(p, tam, acesos):
    """(texto, verde médio nos pixels acesos ou None) do MER ao lado de p"""
    ts = p.with_suffix(".texture_set.json")
    mer = le_mer(p, tam)
    if mer is None:
        return "sem texture_set", None
    g = mer.getchannel("G").tobytes()
    media = round(sum(g[i] for i in acesos) / max(1, len(acesos)))
    cobre = round(100 * sum(1 for i in acesos if g[i]) / max(1, len(acesos)))
    v = le(ts)["minecraft:texture_set"].get("metalness_emissive_roughness")
    if isinstance(v, list):
        return f"uniforme G {v[1]}", media
    return f"mapa G {media} em {cobre}%", media


def lista(saida):
    linhas, conta = {}, {}
    for rel, mats in sorted(usos().items()):
        p = RP / (rel + ".png")
        if not any("emissive" in m for m in mats) or not p.exists():
            continue
        im = Image.open(p).convert("RGBA")
        px = list(zip(*[iter(im.tobytes())] * 4))
        acesos = [i for i, t in enumerate(px) if t[3] and max(t[:3]) >= ESCURO]
        if not acesos:
            continue
        proprio, g = _estado(p, im.size, acesos)
        base = p.with_name(re.sub(r"_glow(_v\d)?$", "", p.stem) + ".png")
        da_base = "-"
        g_base = None
        if base != p and base.exists() and Image.open(base).size == im.size:
            da_base, g_base = _estado(base, im.size, acesos)
            mer = le_mer(base, im.size)
            if mer is not None:
                lisos = [n for n, c in zip(("metal", "rugosidade"), (mer.getchannel("R"), mer.getchannel("B"))) if len(set(c.tobytes())) == 1]
                if lisos:
                    da_base += f"; {' e '.join(lisos)} uniforme"
        if g is None:
            diag = "A: passe sem MER" + (", base emite" if g_base else " e a base não emite: apagado no VV")
        elif g == 0:
            diag = "A: emissivo zerado"
        elif g < 32:
            diag = "B: emissivo fraco"
        elif proprio.startswith("uniforme") and g >= 250:
            diag = "C: no máximo e uniforme (pode ofuscar)"
        else:
            diag = "-"
        chave = re.sub(r"_\d+$", "", rel) if "/vfx/" in rel else rel
        if chave in linhas:
            linhas[chave]["q"] += 1
            continue
        cuidados = []
        outros = sorted(m for m in mats if "emissive" not in m)
        if outros:
            cuidados.append(f"(a/d) também é {', '.join(outros)}")
        escuros = sum(1 for t in px if t[3] and max(t[:3]) < ESCURO)
        if escuros:
            cuidados.append(f"(b) {escuros} px pretos")
        meio = sum(1 for t in px if 0 < t[3] < 255)
        if meio:
            cuidados.append(f"(g) {meio} px com alpha intermediário")
        linhas[chave] = {"q": 1, "rel": rel, "proprio": proprio, "base": da_base, "diag": diag,
                         "nivel": nivel_sugerido(rel, len(acesos)), "cuidados": "; ".join(cuidados) or "-"}
    feitas = {rel_de(p): c["nivel"] for c in AMOSTRA.values() for p in arquivos(c["texturas"])}
    L = []
    for chave, e in sorted(linhas.items(), key=lambda kv: (kv[1]["diag"] == "-", kv[1]["diag"], kv[0])):
        nome = chave[len("textures/entity/"):] + (f" ({e['q']} quadros)" if e["q"] > 1 else "")
        nivel = "amostra: " + feitas[e["rel"]] if e["rel"] in feitas else e["nivel"]
        L.append(f"| {nome} | {e['proprio']} | {e['base']} | {e['diag']} | {nivel} | {e['cuidados']} |")
        conta[e["diag"]] = conta.get(e["diag"], 0) + e["q"]
    resumo = "\n".join(f"- {n} texturas: {d if d != '-' else 'sem problema aparente nos números'}" for d, n in sorted(conta.items()))
    Path(saida).write_text(CABECA.replace("RESUMO", resumo) + "\n".join(L) + "\n")
    return len(L)


CABECA = """# Brilho noturno

O grupo joga com o **Vibrant Visuals** (VV). A correção do alpha fica para quem jogar sem ele.
**Nada aqui foi confirmado no jogo.** O teste é `/fendas:teste` → Comparar brilho.

## Como o brilho funciona no VV

Documentação:

- O emissivo vem do mapa MER/MERS do `texture_set`: verde 0 não emite, 255 emite ao máximo; vermelho é metal,
  azul é rugosidade. Vale para mobs, itens e partículas.
  (Microsoft Learn, *Overview of Physically Based Rendering* e *Texture Sets Introduction*)
- Textura sem `texture_set` usa o padrão de `pbr/global.json`; o exemplo de atores é `[0, 0, 255, 0]`: não emite.
  (Microsoft Learn, *Light Sources*)
- A Mojang, no `bedrock-samples`, faz as DUAS coisas nos olhos: alpha baixo na cor e verde no MERS
  (enderman alpha 3 / verde 32; blaze 90 / 6 a 15; phantom 18 / 64; o warden usa alpha 255).

Hipóteses, sem fonte que confirme:

- H1: o alpha do passe `entity_emissive_alpha` não muda nada no VV. Os arquivos da Mojang não decidem.
- H2: o passe de brilho, desenhado sobre a base e sem `texture_set`, troca o MER daqueles pixels pelo padrão
  (verde 0) e apaga o emissivo que a base tinha. Se for verdade, criaturas, moradores e armas acesas estão hoje
  apagadas no VV.

A amostra dá MER às duas camadas (passe e base), o que serve com H2 verdadeira ou falsa.

## Níveis (`addon/scripts/brilho.py`)

| nível | verde do MER | alpha (sem VV) | serve a |
|---|---|---|---|
| fraco | 40 | 182 | magia grande ou de área, que não pode esconder inimigo |
| médio | 100 | 109 | arma na mão em 1ª pessoa, armadura, brilho em muita área, traço de magia |
| forte | 200 | 12 | olho, cristal, runa, núcleo: poucos pixels |

Os verdes são proposta: hoje o projeto usa 160 a 255, e a Mojang 5 a 64. Metal e rugosidade por material
estão em `AMOSTRA` (cristal liso, ouro e cobre metálicos, gelo polido).

## Cuidados

- (a) textura usada também por passe opaco: baixar o alpha abriria buracos. O script recusa.
- (b) pixel preto: fica com alpha 255 e verde 0.
- (c) efeito que muda com o tempo: cada quadro é tratado à parte; alpha intermediário não muda.
- (d) `entity_alphablend` é transparência de verdade: o alpha nunca é mexido. O script recusa.
- (e) MER: só o das peças da amostra muda. O resto fica como está.
- (f) geradores e `bb_import.py` regravam tudo; por isso o `brilho.py` é o último passo do `build.sh`.
- (g) alpha intermediário feito de propósito (Reitor, armas especiais, Zéfira etc.) fica como está.

## Chave da comparação

Cada peça aparece em A, B e C. v = como era; m = só o MER novo; n = MER novo e alpha novo (o que o build entrega).
Clériga A=v B=n C=m. Experimento A=n B=v C=m. Forjado A=m B=v C=n. Guardião A=n B=m C=v.
Cajado A=v B=m C=n. Armadura A=m B=n C=v. Nova A=n B=v C=m. Raio A=v B=n C=m.

## Estado de cada textura emissiva, antes da amostra

Gerado com `brilho.py --lista` sobre um addon completo. "G" é o verde médio nos pixels que o passe desenha.
"Base" é a textura de baixo, de mesmo desenho. Ordem: os problemas primeiro. O nível é sugestão pelo nome e
tamanho. Attachables desenhados só por controladores do jogo não aparecem.

RESUMO

| textura (sob textures/entity/) | MER do passe | MER da base | diagnóstico VV | nível | cuidados |
|---|---|---|---|---|---|
"""


def confere_chave():
    """a chave que o botão revela (src/ui/brilho_compara.ts) tem de ser a daqui"""
    ts = ADDON / "src/ui/brilho_compara.ts"
    if not ts.exists():
        return
    no_jogo = dict(re.findall(r'^  (\w+): \["[^"]+", "([vmn]{3})"', ts.read_text(), re.M))
    if no_jogo != ORDEM:
        raise SystemExit(f"brilho: PECAS do brilho_compara.ts não bate com ORDEM: {no_jogo}")


def main():
    confere_chave()
    if "--lista" in sys.argv:
        print("lista:", lista(sys.argv[sys.argv.index("--lista") + 1]), "linhas")
        return
    feitas = aplica()
    ids = comparacao()
    for rel, (nivel, mudados, mantidos) in feitas.items():
        print(f"brilho: {rel} {nivel}: {mudados} px com alpha do nível, {mantidos} em 255")
    print(f"brilho: {len(feitas)} passes, {len(ids)} manequins")


if __name__ == "__main__":
    main()
