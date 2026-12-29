#!/usr/bin/env python3
"""Falha se algum inimigo ficou sem o clarão do impacto ou se algum JSON dele está inválido.
Uso: confere_clarao.py [pasta addon]   (sem argumento: FENDAS_ADDON_ROOT ou o addon deste checkout)
"""
import json, os, re, sys
from pathlib import Path

# monstros do Minecraft que têm de piscar -> controllers que o pacote substitui (lista própria, não a do gerador)
ESPERADOS = {
    "zombie": ["zombie.v2"], "husk": ["zombie.v2"], "drowned": ["zombie.v2"],
    "skeleton": ["skeleton"], "wither_skeleton": ["wither_skeleton"], "stray": ["stray", "stray_clothes"],
    "bogged": ["bogged", "bogged_clothes"], "spider": ["spider"], "cave_spider": ["spider"], "creeper": ["creeper"],
    "enderman": ["enderman"], "endermite": ["endermite"], "phantom": ["phantom"], "witch": ["witch"],
    "pillager": ["pillager"], "vindicator": ["vindicator"], "evocation_illager": ["evoker"],
    "piglin": ["piglin.v2"], "piglin_brute": ["piglin_brute"], "zombie_pigman": ["zombie_pigman.v2"],
}
# um mínimo de inimigos do Fendas: se o comportamento sumir da pasta, a conferência não pode passar em branco
MINIMO = ["zefira", "rei_sitiado", "bandido_raso", "brisante", "arqueiro_partido", "gaivoto", "reitor"]


def le(f):
    s = f.read_text(encoding="utf-8-sig")
    try:
        return json.loads(re.sub(r'("(?:\\.|[^"\\])*")|//[^\n]*|/\*.*?\*/', lambda m: m.group(1) or "", s, flags=re.S))
    except ValueError as e:
        sys.exit(f"clarão: JSON inválido em {f}: {e}")


def confere(addon):
    rp, bp = addon / "RP", addon / "BP"
    rcs = {}
    for f in (rp / "render_controllers").glob("*.json"):
        rcs.update(le(f).get("render_controllers", {}))
    maus = []

    def tem(nome, quem):
        rc = rcs.get(nome)
        if rc is None:
            maus.append(f"{quem}: {nome} não está no pacote")
            return
        for campo in ("overlay_color", "is_hurt_color"):
            cor = rc.get(campo, {})
            ruim = [k for k in "rgba" if "v.fendas_clarao" not in str(cor.get(k, ""))
                    or str(cor.get(k)).count("(") != str(cor.get(k)).count(")")]
            if ruim:
                maus.append(f"{quem}: {nome} {campo} sem o clarão em {''.join(ruim)}")

    for mob, nomes in ESPERADOS.items():
        for n in nomes:
            tem(f"controller.render.{n}", mob)

    monstros = set()
    for f in (bp / "entities").rglob("*.json"):
        e = le(f)["minecraft:entity"]
        grupos = [e.get("components", {}), *e.get("component_groups", {}).values()]
        if any("monster" in g.get("minecraft:type_family", {}).get("family", []) for g in grupos):
            monstros.add(e["description"]["identifier"])
    vistos = set()
    for f in (rp / "entity").glob("*.json"):
        d = le(f)["minecraft:client_entity"]["description"]
        if d["identifier"] not in monstros or not d["identifier"].startswith("fendas:"):
            continue
        vistos.add(d["identifier"])
        for r in d.get("render_controllers", []):
            tem(r if isinstance(r, str) else next(iter(r)), d["identifier"])
    maus += [f"fendas:{m}: fora da lista de inimigos (sem entidade ou sem família monster)" for m in MINIMO if f"fendas:{m}" not in vistos]

    clipes = le(rp / "animations/fendas_clarao.animation.json")["animations"] if (rp / "animations/fendas_clarao.animation.json").exists() else {}
    for n in ("fraco", "forte"):
        t = clipes.get(f"animation.fendas.clarao_{n}", {}).get("timeline", {})
        if "v.fendas_clarao =" not in t.get("0.0", "") or "v.fendas_clarao = 0.0;" not in t.values():
            maus.append(f"clipe clarao_{n} não liga ou não apaga")
    if maus:
        sys.exit(f"clarão: {len(maus)} problemas\n " + "\n ".join(maus[:20]))
    print(f"clarão ok: {len(vistos)} inimigos do Fendas e {len(ESPERADOS)} monstros do jogo")


def padrao():
    return Path(os.environ.get("FENDAS_ADDON_ROOT") or Path(__file__).resolve().parent.parent)


if __name__ == "__main__":
    confere(Path(sys.argv[1]) if len(sys.argv) > 1 else padrao())
