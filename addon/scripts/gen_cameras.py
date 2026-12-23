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


def acao(plano, raio, lado, altura):  # medidas repetidas em MEDIDAS (camera_acao.ts); altura a partir dos olhos
    return preset(f"fendas:acao_{plano}", radius=raio, view_offset=[lado, 0.0], entity_offset=[0.0, altura, 0.0], player_effects=True)


PRESETS = [
    # v0.13.4: câmera de ação (combat/camera_acao.ts escolhe o plano)
    acao("explora", 3.4, 0.9, 1.25),
    acao("luta", 4.3, 0.7, 1.35),
    acao("chefe", 6.2, 0.35, 1.75),
    acao("carga", 2.9, 0.95, 1.2),
    # folhas e paredes atrás do jogador: mais perto e menos para o lado
    acao("perto3", 3.0, 0.7, 0.75),
    acao("perto2", 2.0, 0.6, 0.4),
    acao("perto1", 1.2, 0.45, 0.15),
    # Protótipo da câmera presa no alvo: livre, e o personagem anda em relação a ela.
    {
        "format_version": FORMAT_VERSION,
        "minecraft:camera_preset": {
            "identifier": "fendas:trava", "inherit_from": "minecraft:free", "player_effects": True, "control_scheme": "camera_relative",
        },
    },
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
