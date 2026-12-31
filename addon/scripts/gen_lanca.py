#!/usr/bin/python3
"""A ponta da Espinha do Dragão no tick do impacto de cada golpe (e no tick 10 do Fôlego) -> src/combat/lanca_ponta.ts.
Medida no próprio attachable, com a mesma pose dos rastros (lamina.pose_jogo)."""
import json, os, re, sys
from pathlib import Path
import numpy as np

AQUI = Path(__file__).resolve().parent
ADDON = Path(os.environ.get("FENDAS_ADDON_ROOT") or AQUI.parent)
RP = ADDON / "RP"
sys.path.insert(0, str(AQUI))
import anim_eval as ae
import lamina
from gen_boca import monta, terceira

ARMA, FOLEGO = "espinha_dragao", ("sp_dragao", 10)     # o crânio se solta 10 ticks depois (classes/arsenal.ts)


def ponta_local(ossos):
    """o meio das caixas mais altas do osso `arma` e do que está preso nele"""
    filhos = {"arma"}
    for _ in range(4): filhos |= {n for n, b in ossos.items() if (b.get("parent") or "").lower() in filhos}
    cs = [c for n in filhos for c in ossos[n].get("cubes", [])]
    topo = max(c["origin"][1] + c["size"][1] for c in cs)
    fim = [c for c in cs if c["origin"][1] + c["size"][1] > topo - 1.0]
    return np.array([np.mean([c["origin"][0] + c["size"][0] / 2 for c in fim]), topo, np.mean([c["origin"][2] + c["size"][2] / 2 for c in fim])])


def impactos():
    t = (ADDON / "src/combat/golpes.ts").read_text()
    bloco = t.split("export const IMPACTO")[1].split("};")[0]
    return {k: int(v) for k, v in re.findall(r"\b(sp_\w+): (\d+)", bloco)}


def pontas():
    A = json.loads((RP / "animations/fendas_player.animation.json").read_text())["animations"]
    A.update(json.loads((RP / "animations/fendas_player_acts.animation.json").read_text())["animations"])
    A = {k: {**a, "bones": terceira(a.get("bones", {}))} for k, a in A.items()}
    ossos, m = monta(ARMA, False)
    M, T = m("arma")
    p = M @ ponta_local(ossos) + T
    out = {}
    for act, tick, golpe in [(a, k, True) for a, k in impactos().items()] + [(*FOLEGO, False)]:
        Mh, Th = ae.world_tf("rightItem", lamina.pose_jogo(A[f"animation.fendas.{act}"], tick / 20, golpe), {})
        out[act] = [round(float(x), 3) for x in ae.to_rel(Mh @ p + Th)]
    return out


def main():
    (ADDON / "src/combat/lanca_ponta.ts").write_text(
        "// Gerado por scripts/gen_lanca.py. Não editar.\n"
        "/** a ponta da Espinha do Dragão no impacto de cada golpe (sp_dragao: quando o crânio se solta), em (direita, cima, frente) dos pés */\n"
        f"export const LANCA_PONTA: Record<string, readonly number[]> = {json.dumps(pontas(), separators=(',', ':'))};\n")


if __name__ == "__main__":
    main()
