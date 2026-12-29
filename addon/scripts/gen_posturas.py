#!/usr/bin/python3
"""v0.13.15: posturas da espada longa. `hold_s_descanso` (fora de luta: braço solto, lâmina baixa) e a guarda nova, mais fechada.
Os golpes já aprovados não mudam: só o começo e o fim são levados da guarda antiga para a nova.
Em 1ª pessoa as posturas não mexem na arma. Chamado em bb_player_anims.py, antes de gen_impacto.py."""
import json, os, sys
from pathlib import Path
import numpy as np
AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parents[1] / "art/blockbench")]
import build_player_espada as bp
_solve, _GUARD = bp.solve, dict(bp.GUARD)
import build_player_hastes as has
import build_player_distancia as dst
import build_player_curtas as cur
import build_player_machado as mac  # troca solve e GUARD do módulo da espada; aqui ficam guardados os dois
import build_player_foice  # noqa: F401  põe a postura "fc" em has.POSTURAS

ADDON = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else AQUI.parent
VELHA = {k: _GUARD[k] for k in ("rightArm", "rightItem", "leftArm", "body")}
# direções (direita, cima, frente): tronco, braço direito, lâmina, braço esquerdo
GUARDA = ([0, 10, 0], (.22, -.82, .52), (-.12, .74, .66), (-.3, -.9, .3))
DESCANSO = ([0, 0, 0], (.2, -.97, .08), (.2, -.42, .88), (-.12, -.99, .02))


def pose(d):
    body, arm, blade, left = d
    ra, ri, la = _solve(body, arm, blade, left, _GUARD)
    return {"rightArm": ra, "rightItem": ri, "leftArm": la, "body": body}


def postura(p, freio):
    """respira de leve; `freio` = quanto do balanço da caminhada a postura segura no braço da arma"""
    fora = lambda e: f"v.is_first_person ? 0.0 : ({e})"
    o = {}
    for osso, r in p.items():
        x, y, z = r
        folego = {"rightArm": 1.5, "leftArm": 1.0}.get(osso, 0)
        ex = f"{x} + math.sin(query.anim_time * 180.0) * {folego}"
        if osso == "rightArm" and freio: ex += f" + (this + 18.0) * -{freio}"
        o[osso] = {"rotation": [fora(ex), fora(f"{y} + 0.0"), fora(f"{z} + 0.0")]}  # todos os ossos: o giro do tronco tirava a adaga da tela
    return {"loop": True, "animation_length": 2.0, "bones": o}


def desloca(anim, delta, comeco):
    L = float(anim["animation_length"])
    for osso, d in delta.items():
        tr = anim["bones"].get(osso, {}).get("rotation")
        if not isinstance(tr, dict): continue
        ultimo = max(map(float, tr))
        for t, v in tr.items():
            f = float(t)
            w = max(0, 1 - (ultimo - f) / min(.16, L / 3))
            if comeco: w = max(w, 1 - f / .1)
            w = w * w * (3 - 2 * w)
            if w <= 0: continue
            soma = lambda q: [round(float(a) + b * w, 2) for a, b in zip(q, d)]
            tr[t] = {k: soma(x) if k in ("pre", "post") else x for k, x in v.items()} if isinstance(v, dict) else soma(v)


def main():
    f = ADDON / "RP/animations/fendas_player_acts.animation.json"
    d = json.loads(f.read_text()); A = d["animations"]
    g, r = pose(GUARDA), pose(DESCANSO)
    delta = {k: np.subtract(g[k], VELHA[k]) for k in g}
    for n in ("s_c1", "s_c2", "s_c3", "s_fin", "s_heavy", "s_run", "s_dodge", "s_charged"):
        desloca(A[f"animation.fendas.{n}"], delta, n in ("s_c1", "s_heavy"))
    A["animation.fendas.hold_s_guard"] = postura(g, 0)
    A["animation.fendas.hold_s_descanso"] = postura(r, 0.85)
    A["animation.fendas.hold_a_guard"] = postura({k: mac.bp.GUARD[k] for k in VELHA}, 0)
    for pf, P in has.POSTURAS.items():
        A[f"animation.fendas.hold_{pf}_guard"] = postura(mac.pose(P["guarda"]), 0)
        A[f"animation.fendas.hold_{pf}_descanso"] = postura(mac.pose(P["descanso"]), 0.85)
    for pf, P in dst.POSTURAS.items():  # arcos e armas de fogo
        for q, nome in (("guarda", "guard"), ("descanso", "descanso"), ("mira", "mira")):
            A[f"animation.fendas.hold_{pf}_{nome}"] = postura(mac.pose(P[q]), 0.85 if q == "descanso" else 0)
    A["animation.fendas.hold_a_descanso"] = postura(mac.pose(mac.DESCANSO), 0.85)
    for pf, (body, arm, alvo, left) in cur.GUARDAS.items():  # espada curta e machadinha
        ra, ri, la = cur.solve(body, arm, alvo, left, _GUARD)
        A[f"animation.fendas.hold_{pf}_guard"] = postura({"rightArm": ra, "rightItem": ri, "leftArm": la, "body": body}, 0)
        A[f"animation.fendas.hold_{pf}_descanso"] = postura(mac.pose(has.POSTURAS["d"]["descanso"]), 0.85)
    fp = lambda q: [f"v.is_first_person ? 0.0 : ({x})" for x in q]
    for pf in ("gl", "tr"):  # desenhadas quadro a quadro: em 1ª pessoa não mexem na arma, e as pernas ficam com a caminhada
        for q in ("guard", "descanso"):
            bones = A[f"animation.fendas.hold_{pf}_{q}"]["bones"]
            for b in ("rightLeg", "leftLeg"): bones.pop(b, None)
            for canais in bones.values():
                for c, tr in canais.items():
                    if isinstance(tr, dict): canais[c] = {t: ({k: fp(x) if k in ("pre", "post") else x for k, x in v.items()} if isinstance(v, dict) else fp(v)) for t, v in tr.items()}
                    elif isinstance(tr, list): canais[c] = fp(tr)
    f.write_text(json.dumps(d, indent=1))
    print("gen_posturas:", g, r)


if __name__ == "__main__":
    main()
