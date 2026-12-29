#!/usr/bin/env python3
"""0.16.0, peça A: clarão branco no alvo atingido (o script é src/combat/clarao.ts).

Roda no FIM do build.sh, sobre os render controllers já prontos; rodar de novo não repete nada.
- Clipes `clarao_fraco` / `clarao_forte`: sem ossos, só linha do tempo, gravam a força em variáveis do alvo.
- Inimigos do Fendas: toda entidade cujo comportamento tem a família `monster` (o critério de isEnemy) ganha
  `overlay_color` e `is_hurt_color` em todas as camadas; `this` devolve a cor do jogo fora do clarão.
  NPCs, companheiros, vassouras, efeitos e o jogador não têm a família e ficam de fora.
- Monstros do Minecraft: só o render controller (nunca a entidade), e só os simples. Texturas e
  geometrias continuam sendo as do jogo, por nome curto.
Uso: gen_clarao.py   (FENDAS_ADDON_ROOT troca a pasta do addon)
"""
import json, os, re
from pathlib import Path

from confere_clarao import confere

ADDON = Path(os.environ.get("FENDAS_ADDON_ROOT") or Path(__file__).resolve().parent.parent)
RP, BP = ADDON / "RP", ADDON / "BP"

# força gravada pelo clipe e quanto dela vira mistura com o branco
FORCA = {"fraco": 0.55, "forte": 1.0}
BRANCO = 0.75
APAGA, FIM = "0.1", 0.15  # segundos
LIGADO = "((v.fendas_clarao ?? 0.0) > 0.0 && q.time_stamp - (v.fendas_clarao_ts ?? 0.0) < 4.0)"  # 4 ticks: rede se o apagar falhar
ALFA = f"v.fendas_clarao * {BRANCO}"
CAMPOS = ("overlay_color", "is_hurt_color")


def cor(campo_antes=None):
    """O campo com o clarão por cima; fora dele, o que já havia (ou `this`, a cor que o jogo daria)."""
    sai = {}
    for k in "rgba":
        antes = (campo_antes or {}).get(k, "this")
        if "fendas_clarao" in str(antes):  # já passou por aqui: refaz sobre o original, sem repetir
            antes = antes.split(" : (", 1)[1][:-1]
        sai[k] = f"{LIGADO} ? {ALFA if k == 'a' else '1.0'} : ({antes})"
    return sai


def clareia(rc):
    for campo in CAMPOS:
        rc[campo] = cor(rc.get(campo))
    return rc


def clipes():
    return {"format_version": "1.8.0", "animations": {
        f"animation.fendas.clarao_{nome}": {"animation_length": FIM, "timeline": {
            "0.0": f"v.fendas_clarao = {forca}; v.fendas_clarao_ts = q.time_stamp;",
            APAGA: "v.fendas_clarao = 0.0;"}}
        for nome, forca in FORCA.items()}}


# ---------------- monstros do Minecraft ----------------
def simples(geo="Geometry.default", tex="Texture.default", mat="Material.default", **extra):
    return {"geometry": geo, "materials": [{"*": mat}], "textures": [tex], **extra}


BEBE = simples("query.is_baby ? Geometry.baby : Geometry.default", "query.is_baby ? Texture.baby : Texture.default")
ROUPA = simples("Geometry.overlay", "Texture.overlay", "Material.overlay", rebuild_animation_matrices=True)


def invisivel():
    return {"arrays": {"materials": {"Array.materials": ["Material.default", "Material.invisible"]}},
            **simples(mat="Array.materials[query.is_invisible]")}


_FUSO = "((variable.flash == 0.0) || (query.swelling_dir < 0.0)) ? this : "
# cópias dos controllers de Mojang/bedrock-samples v1.26.70.3 (só nomes curtos, nenhuma textura)
VANILLA = {
    "zombie.v2": BEBE,  # zumbi, husk e afogado
    "zombie_pigman.v2": BEBE,
    "piglin.v2": BEBE,
    "piglin_brute": simples(),
    "skeleton": simples(),
    "wither_skeleton": simples(),
    "stray": simples(rebuild_animation_matrices=True),
    "stray_clothes": ROUPA,
    "bogged": simples(rebuild_animation_matrices=True, part_visibility=[{"mushrooms": "!query.is_sheared"}]),
    "bogged_clothes": ROUPA,
    "spider": invisivel(),  # aranha e aranha das cavernas
    "enderman": invisivel(),
    "phantom": invisivel(),
    "endermite": simples(),
    # o pavio do creeper continua piscando; a camada da carga (creeper_armor) não é tocada
    "creeper": simples(overlay_color={"r": _FUSO + "1.0", "g": _FUSO + "1.0", "b": _FUSO + "1.0", "a": _FUSO + "0.5"}),
    "witch": simples(),
    "pillager": simples(),
    "vindicator": simples(part_visibility=[
        {"rightArm": "query.is_angry || query.is_celebrating"}, {"leftArm": "query.is_angry || query.is_celebrating"},
        {"rightItem": "query.is_angry"}, {"arms": "!(query.is_angry || query.is_celebrating)"}]),
    "evoker": simples(part_visibility=[
        {"*": True}, {"arms": "!(query.is_casting || query.is_celebrating)"},
        {"leftarm": "query.is_casting || query.is_celebrating"}, {"rightarm": "query.is_casting || query.is_celebrating"}]),
}


def le(f):
    s = f.read_text(encoding="utf-8-sig")
    return json.loads(re.sub(r'("(?:\\.|[^"\\])*")|//[^\n]*|/\*.*?\*/', lambda m: m.group(1) or "", s, flags=re.S))


def grava(f, d):
    f.parent.mkdir(parents=True, exist_ok=True)
    texto = json.dumps(d, indent=2, ensure_ascii=False) + "\n"
    if not f.exists() or f.read_text() != texto:
        f.write_text(texto)


def monstros():
    """ids do Fendas com a família `monster` no comportamento"""
    ids = set()
    for f in (BP / "entities").rglob("*.json"):
        e = le(f)["minecraft:entity"]
        grupos = [e.get("components", {}), *e.get("component_groups", {}).values()]
        if any("monster" in g.get("minecraft:type_family", {}).get("family", []) for g in grupos):
            ids.add(e["description"]["identifier"])
    return {i for i in ids if i.startswith("fendas:")}


def nome_rc(r):
    return r if isinstance(r, str) else next(iter(r))


def inimigos():
    """{id: (arquivo da entidade cliente, [render controllers])}"""
    alvo, fora = monstros(), {}
    for f in sorted((RP / "entity").glob("*.json")):
        d = le(f)["minecraft:client_entity"]["description"]
        if d["identifier"] in alvo:
            fora[d["identifier"]] = (f, [nome_rc(r) for r in d.get("render_controllers", [])])
    return fora


def main():
    grava(RP / "animations/fendas_clarao.animation.json", clipes())

    # o controller.render.default é do jogo e serve meio mundo: quem o usa ganha um próprio, igual
    proprio = "controller.render.fendas_clarao_default"
    quero = set()
    for f, rcs in inimigos().values():
        if "controller.render.default" in rcs:
            d = le(f)
            desc = d["minecraft:client_entity"]["description"]
            desc["render_controllers"] = [proprio if r == "controller.render.default" else r for r in desc["render_controllers"]]
            grava(f, d)
            rcs = [nome_rc(r) for r in desc["render_controllers"]]
        quero.update(rcs)
    grava(RP / "render_controllers/fendas_clarao.rc.json",
          {"format_version": "1.8.0", "render_controllers": {proprio: clareia(simples())}})

    feitos = {proprio}
    for f in sorted((RP / "render_controllers").glob("*.json")):
        d = le(f)
        meus = quero & set(d.get("render_controllers", {}))
        for k in meus:
            clareia(d["render_controllers"][k])
        if meus:
            grava(f, d)
            feitos |= meus
    faltam = quero - feitos
    if faltam:
        raise SystemExit(f"clarão: render controllers de inimigo sem arquivo: {sorted(faltam)}")

    grava(RP / "render_controllers/fendas_clarao_vanilla.rc.json", {"format_version": "1.8.0", "render_controllers": {
        f"controller.render.{k}": clareia(json.loads(json.dumps(v))) for k, v in VANILLA.items()}})
    print(f"clarão: {len(inimigos())} inimigos do Fendas ({len(quero)} camadas) e {len(VANILLA)} controllers do jogo")
    confere(ADDON)


if __name__ == "__main__":
    main()
