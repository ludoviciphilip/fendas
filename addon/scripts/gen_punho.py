#!/usr/bin/python3
"""Onde está o punho que bate (e a engrenagem da Luva de Pistão no Soco a Vapor) -> src/combat/punho.ts.
A luva é desenhada no jogador (gen_luvas.py): a conta é a da própria geometria dela com os clipes (lamina.pose_jogo)."""
import json, os, re, sys
from pathlib import Path
import numpy as np

AQUI = Path(__file__).resolve().parent
ADDON = Path(os.environ.get("FENDAS_ADDON_ROOT") or AQUI.parent)
RP = ADDON / "RP"
sys.path.insert(0, str(AQUI))
import anim_eval as ae
import lamina
from gen_boca import terceira

PISTAO_FIM = 22                          # o tick em que o Soco a Vapor sai (classes/luvas.ts)
NO = (("rightArm", -6.2, "r"), ("leftArm", 6.2, "l"))
PUNHO_Y, ENG = 8.0, (6.2, 12.15, -3.2)   # o meio dos nós dos dedos e o eixo da engrenagem, na geometria da luva


def clipes():
    A = json.loads((RP / "animations/fendas_player.animation.json").read_text())["animations"]
    A.update(json.loads((RP / "animations/fendas_player_acts.animation.json").read_text())["animations"])
    return {k: {**a, "bones": terceira(a.get("bones", {}))} for k, a in A.items()}


def impactos():
    t = (ADDON / "src/combat/golpes.ts").read_text().split("export const IMPACTO")[1].split("};")[0]
    return {k: int(v) for k, v in re.findall(r"\b(gl_\w+): (\d+)", t)}


def no_braco(anim, tick, golpe, osso, ponto):
    M, T = ae.world_tf(osso, lamina.pose_jogo(anim, min(float(anim["animation_length"]), tick / 20), golpe), {})
    return [round(float(x), 3) for x in ae.to_rel(M @ np.array(ponto, float) + T)]


def punhos():
    """por golpe, o punho que está mais à frente no impacto"""
    A = clipes()
    out = {}
    for act, tick in [*impactos().items(), ("gl_pistao", PISTAO_FIM)]:
        a = A["animation.fendas." + act]
        lados = [no_braco(a, tick, act != "gl_pistao", osso, (x, PUNHO_Y, 0)) for osso, x, _ in NO]
        out[act] = max(lados, key=lambda p: p[2])
    return out


def carga():
    """a engrenagem do braço direito a cada tick da carga do Soco a Vapor"""
    a = clipes()["animation.fendas.gl_pistao"]
    return [no_braco(a, k, False, "rightArm", (-ENG[0], ENG[1], ENG[2])) for k in range(PISTAO_FIM + 1)]


def main():
    (ADDON / "src/combat/punho.ts").write_text(
        "// Gerado por scripts/gen_punho.py. Não editar.\n"
        "/** o punho que bate, no impacto de cada golpe de luva, em (direita, cima, frente) blocos a partir dos pés */\n"
        f"export const PUNHO: Record<string, readonly number[]> = {json.dumps(punhos(), separators=(',', ':'))};\n"
        "/** a engrenagem do antebraço a cada tick do gl_pistao */\n"
        f"export const PISTAO_ENG: readonly (readonly number[])[] = {json.dumps(carga(), separators=(',', ':'))};\n")


if __name__ == "__main__":
    main()
