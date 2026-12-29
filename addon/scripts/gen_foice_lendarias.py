#!/usr/bin/python3
"""Foices lendárias (0.16.4): a arma na mão responde à técnica, sem mudar o modelo (art/armas/foices.py).
Osso `estrela` (Colheita de Estrelas): cresce e pulsa enquanto as outras voltam para o aro. Osso `sino` (Foice do Sineiro):
balança forte a cada badalada. O sinal é o `fendas:act`/`fendas:act_n` do dono (combat/anim.ts, sinalDoGesto).
Roda no build depois do gen_armas.py; soma uma animação ao attachable, por cima do balanço de repouso."""
import json
import os
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ADDON = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else HERE.parent
RP = ADDON / "RP"
ACTS = re.findall(r'"(\w+)"', re.sub(r"//.*", "", (ADDON / "src/combat/anim.ts").read_text().split("export const ACTS = [")[1].split("] as const")[0]))

# `t` = segundos desde o sinal
T = "v.fendas_fl_t"
PECAS = {
    "colheita_estrelas": ("fc_colheita", {"estrela": {
        # voo de 0,4 s, o clarão da chegada e o apagar lento
        "scale": f"{T} < 0.4 ? 1.0 + {T} * 1.6 : ({T} < 0.55 ? 2.5 : ({T} < 1.2 ? 2.5 - ({T} - 0.55) * 2.3 : 1.0))",
        "rotation": [0, f"{T} < 1.2 ? {T} * 600.0 : 0.0", 0]}}),
    "ultimo_sineiro": ("fc_badaladas", {"sino": {
        "rotation": [f"{T} < 0.75 ? math.sin({T} * 900.0) * 48.0 * (1.0 - {T} / 0.75) : 0.0", 0,
                     f"{T} < 0.75 ? math.sin({T} * 700.0) * 14.0 * (1.0 - {T} / 0.75) : 0.0"]}}),
}


def main():
    anims = {}
    for nome, (ato, ossos) in PECAS.items():
        anim = f"animation.fendas_foice_sinal.{nome}"
        anims[anim] = {"loop": True, "bones": ossos}
        ap = RP / f"attachables/{nome}.json"
        a = json.loads(ap.read_text())
        d = a["minecraft:attachable"]["description"]
        dono = "c.owning_entity -> q.property"
        d["animations"]["sinal"] = anim
        s = d.setdefault("scripts", {})
        meus = [f"v.fendas_fl_n = {dono}('fendas:act_n');",
                f"v.fendas_fl_t = (({dono}('fendas:act')) == {ACTS.index(ato)} && v.fendas_fl_n != v.fendas_fl_ant) ? 0.0 : (v.fendas_fl_t ?? 9.0) + q.delta_time;",
                "v.fendas_fl_ant = v.fendas_fl_n;"]
        s["initialize"] = [x for x in s.get("initialize", []) if "fendas_fl_" not in x] + ["v.fendas_fl_t = 9.0;", "v.fendas_fl_ant = -1.0;"]
        s["pre_animation"] = [x for x in s.get("pre_animation", []) if "fendas_fl_" not in x] + meus
        s["animate"] = [x for x in s.get("animate", []) if x != "sinal"] + ["sinal"]
        ap.write_text(json.dumps(a, indent=1) + "\n")
    (RP / "animations/fendas_foice_sinal.animation.json").write_text(json.dumps({"format_version": "1.8.0", "animations": anims}, indent=1) + "\n")
    print("gen_foice_lendarias:", ", ".join(PECAS))


if __name__ == "__main__":
    main()
