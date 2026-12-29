#!/usr/bin/python3
"""v0.13.11: versão "acertou" de cada golpe corpo a corpo (<golpe>_hit), criada a partir do próprio clipe.
A lâmina para no corpo do inimigo, treme um pouco e só então termina o corte. O jogo troca para ela quando o dano sai.
Chamado no fim de bb_player_anims.py. PARADA também vai para blade_paths.ts (gen_blade_paths.py)."""
import json, math, os, re, sys
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anim_eval as ae
from lamina import ADIANTA, padrao

HERE = Path(__file__).resolve().parent
ADDON = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else HERE.parent
# ticks parado no impacto: é o peso da arma e do golpe
PARADA = {  # 0.13.13: +1 a +2 ticks; o Luis achou a primeira versão um pouco curta
    "s_c1": 3, "s_c2": 3, "s_c3": 4, "s_fin": 5, "s_heavy": 6, "s_run": 4, "s_dodge": 3, "s_charged": 7,
    "a_c1": 4, "a_c2": 4, "a_fin": 6, "a_heavy": 8, "a_run": 6, "a_dodge": 4, "a_charged": 9,
    "d_c1": 2, "d_c2": 2, "d_c3": 2, "d_fin": 3, "d_heavy": 4, "d_run": 3, "d_dodge": 2, "d_charged": 6,
    "h_c1": 4, "h_c2": 4, "h_fin": 7, "h_heavy": 6, "h_run": 5, "h_dodge": 4, "h_charged": 7,
    "sp_c1": 3, "sp_c2": 3, "sp_c3": 3, "sp_fin": 5, "sp_heavy": 6, "sp_run": 5, "sp_dodge": 3, "sp_charged": 7,
    "k_c1": 3, "k_c2": 3, "k_c3": 3, "k_fin": 5, "k_heavy": 6, "k_run": 4, "k_dodge": 3, "k_charged": 7,
    "gs_c1": 7, "gs_c2": 7, "gs_fin": 10, "gs_heavy": 11, "gs_run": 8, "gs_dodge": 6, "gs_charged": 13,
    "ss_c1": 2, "ss_c2": 2, "ss_c3": 3, "ss_fin": 4, "ss_heavy": 5, "ss_run": 3, "ss_dodge": 2, "ss_charged": 6,
    "hx_c1": 3, "hx_c2": 3, "hx_c3": 3, "hx_fin": 5, "hx_heavy": 6, "hx_run": 4, "hx_dodge": 3, "hx_charged": 7,
    "gl_c1": 2, "gl_c2": 3, "gl_c3": 3, "gl_fin": 6, "gl_heavy": 7, "gl_run": 4, "gl_dodge": 3, "gl_charged": 8,
    "tr_c1": 3, "tr_c2": 3, "tr_c3": 4, "tr_fin": 6, "tr_heavy": 7, "tr_run": 5, "tr_dodge": 3, "tr_charged": 7,
    "fc_c1": 5, "fc_c2": 5, "fc_fin": 8, "fc_heavy": 8, "fc_run": 6, "fc_dodge": 4, "fc_charged": 10,
    "m_c1": 6, "m_c2": 6, "m_fin": 9, "m_heavy": 10, "m_run": 7, "m_dodge": 5, "m_charged": 11,
}
IMPACTO = {k: int(v) for k, v in re.findall(r"(\w+): (\d+)", re.search(r"IMPACTO: Record<string, number> = \{(.*?)\};", (HERE.parent / "src/combat/golpes.ts").read_text(), re.S)[1])}


def soma(pose, t, sinal):
    """o Minecraft soma o golpe padrão nos primeiros 0,3 s: + mostra a pose vista, - desconta para gravar"""
    ax, ay, by = padrao((t + ADIANTA) / .3)
    for osso, d in (("rightArm", (ax, ay, 0)), ("leftArm", (ax / 3, 0, 0)), ("body", (0, by, 0))):
        if osso in pose and pose[osso][0]:
            pose[osso] = ([v + sinal * x for v, x in zip(pose[osso][0], d)], pose[osso][1])
    return pose


def cria(anim, ti, parada):
    L = float(anim["animation_length"])
    H = parada / 20
    fim = H + (L - ti) / .92
    ts, s = [], 0.0
    while s < fim - 1e-6:
        ts.append(round(s, 3))
        s += .02 if s < H + .06 else .035
    ts.append(round(fim, 3))
    bones = {}
    for s in ts:
        t = ti if s <= H else min(L, ti + (s - H) * (.92 if s > H + .1 else .75 + 1.7 * (s - H)))
        p = soma({k: v for k, v in ae.pose_at(anim, t).items()}, t, 1)
        if s < H:  # a lâmina morde e treme; o corpo empurra por cima dela
            k = 1 - s / H
            tremor = math.sin(s * 2 * math.pi * 12) * k * (1 + parada * .5)
            for osso, d in (("rightArm", (tremor, tremor * .6, 0)), ("body", (1.2 * parada * math.sin(math.pi * s / H), 0, 0))):
                if osso in p and p[osso][0]:
                    p[osso] = ([a + b for a, b in zip(p[osso][0], d)], p[osso][1])
        p = soma(p, ti + s, -1)
        for osso, (r, q) in p.items():
            for canal, v in (("rotation", r), ("position", q)):
                if v is None:
                    continue
                v = [float(x) for x in v]
                if canal == "rotation":  # quem deu a volta continua de onde está, sem desenrolar o giro
                    v[1] = v[1] + 360 if v[1] < -180 else v[1] - 360 if v[1] > 180 else v[1]
                bones.setdefault(osso, {}).setdefault(canal, {})[f"{s:.3f}"] = [round(x, 2) for x in v]
    return {"animation_length": round(fim, 3), "bones": bones}


def main():
    f = ADDON / "RP/animations/fendas_player_acts.animation.json"
    d = json.loads(f.read_text())
    A = d["animations"]
    for act, par in PARADA.items():
        A[f"animation.fendas.{act}_hit"] = cria(A[f"animation.fendas.{act}"], IMPACTO[act] / 20, par)
    f.write_text(json.dumps(d, indent=1))
    print("gen_impacto:", len(PARADA), "clipes")


if __name__ == "__main__":
    main()
