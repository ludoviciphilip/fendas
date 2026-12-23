#!/usr/bin/python3
"""v0.13.13: clipe `folego`. A stamina zerou: o jogador se curva, respira fundo duas vezes e se ergue.
A duração é a mesma de FOLEGO (32 ticks) em src/combat/state.ts. Chamado no fim de bb_player_anims.py."""
import json, os
from pathlib import Path
ADDON = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else Path(__file__).resolve().parent.parent
L = 1.6


def main():
    f = ADDON / "RP/animations/fendas_player_acts.animation.json"
    d = json.loads(f.read_text())
    T = [0, .22, .5, .78, 1.06, 1.25, L]          # de pé, curva, inspira, solta, inspira, solta, de pé
    R = lambda *v: {f"{t:.3f}": {"post": list(x), "lerp_mode": "catmullrom"} for t, x in zip(T, v)}
    z = (0, 0, 0)
    ossos = {
        "waist": {"rotation": R(z, (34, 0, 0), (25, 0, 0), (35, 0, 0), (24, 0, 0), (30, 0, 0), z)},
        "head": {"rotation": R(z, (20, 0, 0), (2, 0, 0), (22, 0, 0), (0, 0, 0), (12, 0, 0), z)},
        "rightArm": {"rotation": R(z, (2, 0, 6), (8, 0, 10), (1, 0, 6), (9, 0, 10), (4, 0, 6), z)},
        "leftArm": {"rotation": R(z, (-52, 0, -4), (-44, 0, -9), (-53, 0, -4), (-43, 0, -9), (-48, 0, -4), z)},
        "rightLeg": {"rotation": R(z, (-9, 0, 5), (-7, 0, 5), (-9, 0, 5), (-7, 0, 5), (-8, 0, 5), z)},
        "leftLeg": {"rotation": R(z, (10, 0, -5), (8, 0, -5), (10, 0, -5), (8, 0, -5), (9, 0, -5), z)},
    }
    d["animations"]["animation.fendas.folego"] = {"animation_length": L, "bones": ossos}
    f.write_text(json.dumps(d, indent=1))
    print("gen_folego: ok")


if __name__ == "__main__":
    main()
