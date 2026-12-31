#!/usr/bin/python3
"""Onde fica a boca de cada arma de fogo na mão -> src/combat/tiro_boca.ts (depois de gen_armas e dos clipes).

1ª pessoa: para que lado da mira ela aparece (tangentes: direita, cima); o script põe o clarão nessa linha de visada.
3ª pessoa: (direita, cima, frente) em blocos a partir dos pés, com o clipe do disparo (os braços não seguem o olhar)."""
import json, os, sys
from pathlib import Path
import numpy as np

AQUI = Path(__file__).resolve().parent
ADDON = Path(os.environ.get("FENDAS_ADDON_ROOT") or AQUI.parent)
RP = ADDON / "RP"
sys.path.insert(0, str(AQUI))
import anim_eval as ae
import lamina
from confere_1a_pessoa import canal, molang, CAM, BRACO_ROT, BRACO_POS
from render_geo import rot_matrix as rm

R = lambda r: rm(-r[0], r[1], -r[2])
# arma -> clipe do corpo no disparo (combat/distancia_modelo.ts)
ARMAS = {"orgao": "o_tiro", "mosquete": "g_tiro", "bacamarte": "b_tiro", "pistola": "p_tiro", "rifle_bobina": "g_tiro", "repetidor": "g_tiro",
         "besta_manivela": "vd_bs_tiro", "revolver_engrenagens": "vd_rv_tiro", "arpao_vapor": "vd_ar_tiro", "morteiro_mao": "vd_mo_tiro"}
FORA = ("baioneta", "tv_quente", "vd_arpao")          # o que passa do cano mas não é a boca
PLAYER = {"root": (None, (0, 0, 0)), "waist": ("root", (0, 12, 0)), "body": ("waist", (0, 24, 0)), "rightarm": ("body", (-5, 22, 0)),
          "rightitem": ("rightarm", (-6, 15, 1))}


def monta(nome, primeira):
    """mundo(osso) -> (M, T) da arma parada na mão: 1ª pessoa no espaço da câmera, 3ª no do rightItem"""
    d = json.loads((RP / f"attachables/{nome}.json").read_text())["minecraft:attachable"]["description"]
    g = json.loads((RP / f"models/entity/fendas_arma_{nome}.geo.json").read_text())["minecraft:geometry"][0]
    ossos = {b["name"].lower(): b for b in g["bones"]}
    anims = {}
    for f in (RP / "animations").glob("*.json"):
        a = json.loads(f.read_text()).get("animations", {})
        anims.update({k: v for k, v in a.items() if k in d["animations"].values()})
    v = {"context.is_first_person": float(primeira), "variable.is_first_person": float(primeira), "context.item_slot": "main_hand", "variable.tt_t": 99.0}
    meus = {}
    for a in d["scripts"]["animate"]:
        chave, cond = (a, "1.0") if isinstance(a, str) else next(iter(a.items()))
        if not molang(cond, v): continue
        for k, x in anims.get(d["animations"].get(chave), {}).get("bones", {}).items(): meus.setdefault(k.lower(), []).append(x)

    def mundo(n):
        if n in PLAYER:
            pai, piv = PLAYER[n]
            rot, pos, esc = np.zeros(3), np.zeros(3), np.ones(3)
            if primeira and n == "rightarm": rot, pos = np.array(BRACO_ROT, float), np.array(BRACO_POS, float)
            if primeira and n == "rightitem": pos = np.array([0, 0, -1.0])
            if not primeira: return np.eye(3), np.zeros(3)      # a mão do jogador entra depois, com o clipe
        else:
            b = ossos[n]; pai, piv = (b.get("parent") or "").lower() or None, b.get("pivot", [0, 0, 0])
            rot, pos, esc = np.array(b.get("rotation", [0, 0, 0]), float), np.zeros(3), np.ones(3)
            for a in meus.get(n, []):
                rot = rot + canal(a.get("rotation"), 0.0, v, (0, 0, 0))
                pos = pos + canal(a.get("position"), 0.0, v, (0, 0, 0))
                esc = esc * canal(a.get("scale"), 0.0, v, (1, 1, 1))
        piv = np.array(piv, float)
        L = R(rot) * esc
        M, T = L, piv - L @ piv + pos
        if pai:
            Mp, Tp = mundo(pai)
            return Mp @ M, Mp @ T + Tp
        return M, T

    return ossos, mundo


def terceira(x):
    """no build os clipes ainda trazem fórmulas (`v.is_first_person ? 0.0 : (y)`): aqui vale o número da 3ª pessoa"""
    if isinstance(x, dict): return {k: (v if k == "lerp_mode" else terceira(v)) for k, v in x.items()}
    if isinstance(x, list): return [terceira(v) for v in x]
    return molang(x, {}) if isinstance(x, str) else x


def boca_local(ossos):
    """o fim do cano no osso `arma`: o meio das caixas que chegam mais alto"""
    filhos = {"arma"}
    for _ in range(4): filhos |= {n for n, b in ossos.items() if (b.get("parent") or "").lower() in filhos and n not in FORA}
    cs = [c for n in filhos for c in ossos[n].get("cubes", [])]
    topo = max(c["origin"][1] + c["size"][1] for c in cs)
    fim = [c for c in cs if c["origin"][1] + c["size"][1] > topo - 1.0]
    return np.array([np.mean([c["origin"][0] + c["size"][0] / 2 for c in fim]), topo, np.mean([c["origin"][2] + c["size"][2] / 2 for c in fim])])


def bocas():
    A = json.loads((RP / "animations/fendas_player_acts.animation.json").read_text())["animations"]
    A = {k: {**a, "bones": terceira(a.get("bones", {}))} for k, a in A.items()}
    out = {}
    for nome, clipe in ARMAS.items():
        ossos, m = monta(nome, True)
        p = boca_local(ossos)
        M, T = m("arma")
        q = M @ p + T - CAM
        ossos, m = monta(nome, False)
        M, T = m("arma")
        Mh, Th = ae.world_tf("rightItem", lamina.pose_jogo(A[f"animation.fendas.{clipe}"], 0.0, False), {})
        tres = ae.to_rel(Mh @ (M @ p + T) + Th)
        out["fendas:" + nome] = {"mira": [round(float(q[0] / q[2]), 4), round(float(q[1] / q[2]), 4)], "corpo": [round(float(x), 3) for x in tres]}
    return out


def main():
    (ADDON / "src/combat/tiro_boca.ts").write_text(
        "// Gerado por scripts/gen_boca.py. Não editar.\n"
        "/** `mira`: onde a boca aparece em 1ª pessoa (tangentes para a direita e para cima da mira); `corpo`: em 3ª, (direita, cima, frente) dos pés */\n"
        "export const TIRO_BOCA: Record<string, { mira: readonly number[]; corpo: readonly number[] }> = "
        f"{json.dumps(bocas(), separators=(',', ':'))};\n")


if __name__ == "__main__":
    main()
