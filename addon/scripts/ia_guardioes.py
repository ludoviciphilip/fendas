#!/usr/bin/env python3
"""Guardiões dos lugares de poder (0.16.8): grupo que tira o alvo da IA do jogo, para só o script (world/guardioes.ts) virar o corpo.
Roda depois de gen_dissidentes.py e art_bestiario.py, que regravam as duas entidades."""
import json, os
from pathlib import Path

ADDON = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else Path(__file__).resolve().parent.parent
NINGUEM = [{"filters": {"test": "is_family", "subject": "other", "value": "fendas_ninguem"}, "max_dist": 1}]
IA = {
    "minecraft:behavior.nearest_attackable_target": {"priority": 2, "within_radius": 1, "entity_types": NINGUEM},
    "minecraft:behavior.hurt_by_target": {"priority": 1, "entity_types": NINGUEM},
    "minecraft:behavior.avoid_mob_type": {"priority": 1, "entity_types": NINGUEM},
    "minecraft:behavior.random_stroll": {"priority": 7, "speed_multiplier": 0.8, "interval": 1000000},
    "minecraft:behavior.random_look_around": {"priority": 8, "probability": 0.0},
}
for nome in ("espectro_vento", "desbotado_pranteadora"):
    p = ADDON / f"BP/entities/{nome}.json"
    d = json.loads(p.read_text())
    e = d["minecraft:entity"]
    grupo = {k: v for k, v in IA.items() if k in e["components"]}
    assert "minecraft:behavior.nearest_attackable_target" in grupo, nome
    e["component_groups"] = {**e.get("component_groups", {}), "fendas:guarda": grupo}
    e["events"] = {**e.get("events", {}), "fendas:vira_guarda": {"add": {"component_groups": ["fendas:guarda"]}}}
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
