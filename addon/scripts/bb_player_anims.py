#!/usr/bin/env python3
"""v0.11.3: clipes do jogador autorados no Blockbench (art/blockbench/player_anims_<familia>.bbmodel)
substituem os mesmos clipes gerados por gen_player_anims.py em RP/animations/fendas_player_acts.animation.json.

Os clipes do jogador foram autorados direto na convenção do arquivo Bedrock (a mesma do gerador antigo,
calibrada no jogo: rightItem x=+90, braço erguido = X negativo). O exportador do Blockbench espelha
rotação X/Y e posição X; aqui desfazemos esse espelho para manter a convenção que já funciona no cliente.
Rodar DEPOIS de gen_player_anims.py e ANTES de gen_blade_paths.py (o rastro da lâmina lê este arquivo)."""
import json, os, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
ADDON = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else HERE.parent
ACTS = ADDON / "RP" / "animations" / "fendas_player_acts.animation.json"
BB = Path.home() / "Projects" / "tools" / "blockbench-mcp-plugin"


def export(rel):
    cmd = [str(BB / "node_modules/.bin/bun"), "run", "headless/call.ts", "--root", str(REPO / "art"),
           "bbmodel_export_bedrock_animation", json.dumps({"file": rel})]
    r = subprocess.run(cmd, cwd=str(BB), capture_output=True, text=True, timeout=120)
    if r.returncode:
        raise RuntimeError(r.stdout + r.stderr)
    d = json.loads(r.stdout)
    return d.get("animations", d)


def neg(v):
    if isinstance(v, (int, float)):
        return -v
    s = str(v).strip()
    try:
        return -float(s)
    except ValueError:
        return f"-({s})"


def unmirror_vec(vec, axes):
    return [neg(x) if i in axes else x for i, x in enumerate(vec)]


def unmirror_track(tr, axes):
    if isinstance(tr, list):
        return unmirror_vec(tr, axes)
    out = {}
    for t, v in tr.items():
        if isinstance(v, dict):
            v = dict(v)
            for k in ("pre", "post"):
                if k in v:
                    v[k] = unmirror_vec(v[k], axes)
            out[t] = v
        else:
            out[t] = unmirror_vec(v, axes)
    return out


def main():
    files = sorted((REPO / "art" / "blockbench").glob("player_anims_*.bbmodel"))
    if not files or not ACTS.exists():
        return
    acts = json.loads(ACTS.read_text())
    n = 0
    for f in files:
        clips = export(f"blockbench/{f.name}")
        for name, clip in clips.items():
            short = name.split(".")[-1]
            key = f"animation.fendas.{short}"
            if key not in acts["animations"]:
                print(f"  aviso: {short} não existe no gerador, ignorado", file=sys.stderr)
                continue
            old = acts["animations"][key]
            if abs(float(clip.get("animation_length", 0)) - float(old.get("animation_length", 0))) > 0.011:
                print(f"  aviso: {short} com duração diferente ({clip.get('animation_length')} vs {old.get('animation_length')}), ignorado", file=sys.stderr)
                continue
            bones = {}
            for b, ch in clip.get("bones", {}).items():
                nb = {}
                if "rotation" in ch:
                    nb["rotation"] = unmirror_track(ch["rotation"], (0, 1))
                if "position" in ch:
                    nb["position"] = unmirror_track(ch["position"], (0,))
                if "scale" in ch:
                    nb["scale"] = ch["scale"]
                bones[b] = nb
            new = {k: v for k, v in old.items() if k != "bones"}
            new["bones"] = bones
            acts["animations"][key] = new
            n += 1
    ACTS.write_text(json.dumps(acts, indent=1))
    print(f"bb_player_anims: {n} clipes do Blockbench")


if __name__ == "__main__":
    main()
