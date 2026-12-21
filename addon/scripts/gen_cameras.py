#!/usr/bin/env python3
"""Gera BP/cameras/presets/*.json (câmeras custom do Fendas v0.5).

Presets baseados em minecraft:follow_orbit, ESTÁVEL desde 1.21.40 (sem
precisar do toggle experimental "Creator Cameras: New Third Person
Presets" — isso só é exigido por minecraft:third_person_boom, que por
isso NÃO é usado aqui). Campos usados (radius, view_offset, entity_offset,
player_effects) são documentados na página "stable" da Microsoft Learn.

Rodar depois de gen_assets.py (build.sh chama na ordem certa). Idempotente.
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "BP" / "cameras" / "presets"
OUT.mkdir(parents=True, exist_ok=True)

FORMAT_VERSION = "1.21.40"


def preset(identifier: str, **fields) -> dict:
    return {
        "format_version": FORMAT_VERSION,
        "minecraft:camera_preset": {
            "identifier": identifier,
            "inherit_from": "minecraft:follow_orbit",
            **fields,
        },
    }


PRESETS = [
    # Ombro direito: câmera um pouco à direita e um pouco acima da cabeça,
    # radius curto para não perder o personagem atrás de paredes/mobs.
    preset(
        "fendas:ombro",
        radius=3.6,
        view_offset=[1.0, 0.0],
        entity_offset=[0.0, 1.2, 0.0],  # v0.6: mais baixa (estava alta demais)
        player_effects=True,
    ),
    # Espelho: ombro esquerdo.
    preset(
        "fendas:ombro_esq",
        radius=3.6,
        view_offset=[-1.0, 0.0],
        entity_offset=[0.0, 1.2, 0.0],  # v0.6: mais baixa (estava alta demais)
        player_effects=True,
    ),
    # Câmera de batalha (Zéfira): mais larga/recuada para enquadrar o boss,
    # ativada automaticamente e opcional (ver core/camera.ts).
    preset(
        "fendas:batalha",
        radius=6.0,
        view_offset=[0.0, 0.5],
        entity_offset=[0.0, 1.8, 0.0],
        player_effects=True,
    ),
]

for p in PRESETS:
    ident = p["minecraft:camera_preset"]["identifier"].split(":")[1]
    (OUT / f"{ident}.json").write_text(json.dumps(p, indent=2) + "\n", encoding="utf-8")

print(f"gen_cameras: {len(PRESETS)} presets em {OUT}")
