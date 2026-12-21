#!/usr/bin/python3
"""v0.6 — gera src/combat/blade_paths.ts: posição do cabo e da ponta da arma a cada tick (20/s) de cada golpe
e de cada postura, em (direita, cima, frente) blocos relativos aos pés do jogador. O rastro e a aura de
encantamento usam isso para seguir a lâmina de verdade. Rodar depois de gen_player_anims.py."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anim_eval as ae

HERE = os.path.dirname(os.path.abspath(__file__))
A = json.load(open(os.path.join(HERE, "..", "RP/animations/fendas_player_acts.animation.json")))["animations"]
out = {}
for full, anim in A.items():
    name = full.split(".")[-1]
    if name.startswith("react_") or name == "clear":
        continue
    L = float(anim.get("animation_length", 0.5))
    n = 1 if anim.get("loop") else int(round(L * 20)) + 1
    samples = []
    for i in range(n):
        b, t = ae.blade_at(anim, min(L, i / 20))
        samples.append(b + t)
    out[name] = samples
lens = {}
for f in ("fendas_player_acts.animation.json", "fendas_player.animation.json"):
    for full, anim in json.load(open(os.path.join(HERE, "..", "RP/animations", f)))["animations"].items():
        if not anim.get("loop"):
            lens[full.split(".")[-1]] = int(round(float(anim.get("animation_length", 0.5)) * 20))
src = "// GERADO por scripts/gen_blade_paths.py — não editar à mão\n"
src += "// [cabo(direita,cima,frente), ponta(direita,cima,frente)] por tick\n"
src += "export const BLADE: Record<string, number[][]> = " + json.dumps(out, separators=(",", ":")) + ";\n"
src += "export const ANIM_TICKS: Record<string, number> = " + json.dumps(lens, separators=(",", ":")) + ";\n"
open(os.path.join(HERE, "..", "src/combat/blade_paths.ts"), "w").write(src)
print("blade paths:", len(out))
