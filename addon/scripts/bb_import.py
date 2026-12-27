#!/usr/bin/env python3
"""bb_import.py -- importa modelos Blockbench (`art/blockbench/<id>.bbmodel`)
para dentro do resource pack, SUBSTITUINDO a geometria/textura/animacao que
o gerador procedural (art_enemies.py/art_bestiario.py/art_mobs.py) teria
escrito para aquele id.

Roda DEPOIS dos geradores de arte no build.sh (eles ja escreveram BP entity,
RP entity.json e animation_controllers/render_controllers referenciando os
nomes/identificadores do manifest -- ver anim_lib.bb_manifest). Este script
so' precisa escrever os arquivos "pesados":
  RP/models/entity/<id>.geo.json
  RP/animations/<id>.animation.json
  RP/textures/entity/<id>.png [+ _glow.png + _mer.png + .texture_set.json]

Para cada par `art/blockbench/<id>.bbmodel` + `art/blockbench/<id>.json`
(manifest): exporta geometria e animacoes via os tools headless do
Blockbench MCP (`bbmodel_export_bedrock_geometry` / `_export_bedrock_animation`,
chamados via `bun run headless/call.ts`) e copia/gera as texturas usando os
MESMOS nomes declarados no manifest (`textures.color/glow/mer`), para que o
RP entity json e os render/animation controllers escritos pelos geradores
continuem batendo.

Rodar: FENDAS_ADDON_ROOT=/caminho/addon python3 addon/scripts/bb_import.py
(idempotente -- roda de novo sempre que o build.sh roda; se nenhum manifest
existir, nao faz nada).

Requer o blockbench-mcp-plugin instalado (ver
references/blockbench-headless.md do skill fendas-minecraft-rpg) em
~/Projects/tools/blockbench-mcp-plugin por padrao, ou em
$BLOCKBENCH_MCP_DIR.
"""
import base64
import io
import json
import os
import subprocess
import tempfile
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent
ART_BLOCKBENCH = REPO_ROOT / "art" / "blockbench"

ADDON_ROOT = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else HERE.parent
RP = ADDON_ROOT / "RP"

BB_TOOL_DIR = Path(os.environ.get("BLOCKBENCH_MCP_DIR", str(Path.home() / "Projects" / "tools" / "blockbench-mcp-plugin")))
BB_CALL = BB_TOOL_DIR / "node_modules" / ".bin" / "bun"


def _call_headless(tool, args):
    """Chama um tool headless do blockbench-mcp-plugin; `--root` e' o
    diretorio `art/` (onde ficam os .bbmodel), paths em `args` sao relativos
    a ele (ex.: file: "blockbench/rei_sitiado.bbmodel")."""
    cmd = [str(BB_CALL), "run", "headless/call.ts", "--root", str(REPO_ROOT / "art"),
           tool, json.dumps(args)]
    # em arquivo, não em pipe: o bun sai antes de esvaziar o pipe e corta a resposta em 64 KB
    with tempfile.TemporaryFile("w+", encoding="utf-8") as saida:
        r = subprocess.run(cmd, cwd=str(BB_TOOL_DIR), stdout=saida, stderr=subprocess.PIPE, text=True, timeout=120)
        saida.seek(0); r.stdout = saida.read()
    if r.returncode != 0:
        raise RuntimeError(f"{tool} failed: {r.stdout}\n{r.stderr}")
    return json.loads(r.stdout)


def _discover_assets():
    """Todo .bbmodel com manifest .json sidecar em art/blockbench/ (recursivo,
    v0.12.1: inclui subpastas como art/blockbench/npc/ para os modelos
    multi-geometria de NPC -- um .bbmodel por papel, nao por entidade)."""
    out = []
    if not ART_BLOCKBENCH.is_dir():
        return out
    for bbmodel in sorted(ART_BLOCKBENCH.rglob("*.bbmodel")):
        if (ART_BLOCKBENCH / "textures") in bbmodel.parents:
            continue
        manifest_path = bbmodel.with_suffix(".json")
        if not manifest_path.exists():
            continue
        manifest = json.loads(manifest_path.read_text())
        manifest.setdefault("entity", bbmodel.stem)
        out.append((bbmodel, manifest))
    return out


def _write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2))


def _png_from_data_url(data_url):
    header, b64 = data_url.split(",", 1)
    return base64.b64decode(b64)


def import_asset(bbmodel_path, manifest):
    """Exporta geo + animacoes + texturas do .bbmodel para dentro do RP,
    usando os nomes do manifest."""
    entity_id = manifest["entity"]
    rel_file = f"blockbench/{bbmodel_path.relative_to(ART_BLOCKBENCH).as_posix()}"
    tex = manifest.get("textures", {"color": entity_id})

    # ---- geometry ----
    geo_result = _call_headless("bbmodel_export_bedrock_geometry", {"file": rel_file})
    geo_json = geo_result["geometry"]
    geo_out = RP / "models" / "entity" / f"{entity_id}.geo.json"
    _write_json(geo_out, geo_json)

    # sanity: the geometry identifier the generator's RP entity json expects
    # must be one of the identifiers this export actually produced.
    expected_ident = manifest.get("geometry_identifier")
    exported_idents = []
    try:
        exported_idents = [g["description"]["identifier"] for g in geo_json["minecraft:geometry"]]
    except Exception:
        pass
    if expected_ident and exported_idents and expected_ident not in exported_idents:
        print(f"  !! aviso: geometry_identifier do manifest ({expected_ident}) nao bate "
              f"com o exportado ({exported_idents}) para {entity_id}", file=sys.stderr)

    # ---- animations ----
    anim_result = _call_headless("bbmodel_export_bedrock_animation", {"file": rel_file})
    raw_anims = anim_result["animations"] if "animations" in anim_result else anim_result

    # The headless exporter writes clips under their bare Blockbench names
    # (e.g. "windup_slash"); Bedrock format + this project's RP entity json /
    # animation controllers expect fully qualified identifiers
    # ("animation.fendas.<entity>.<short>") -- same convention art_enemies.py
    # uses, so re-key them here.
    # v0.11.7: trava contra "andar arrastando" — se no move as duas pernas (ou braços) têm a MESMA
    # trajetória, o gerador perdeu o sinal do lado esquerdo; inverte o X do esquerdo (passo alternado).
    for short, clip in raw_anims.items():
        if not short.endswith("move"):
            continue
        bones = clip.get("bones", {})
        for r, l in (("rightLeg", "leftLeg"), ("rightArm", "leftArm")):
            R = bones.get(r, {}).get("rotation"); L = bones.get(l, {}).get("rotation")
            if isinstance(R, dict) and isinstance(L, dict) and len(R) > 2 and json.dumps(R, sort_keys=True) == json.dumps(L, sort_keys=True):
                def _n(v):
                    try:
                        return -float(v)
                    except (TypeError, ValueError):
                        return f"-({v})"
                for t, kf in L.items():
                    if isinstance(kf, dict):
                        for kk in ("pre", "post"):
                            if kk in kf:
                                kf[kk] = [_n(kf[kk][0])] + list(kf[kk][1:])
                    elif isinstance(kf, list):
                        L[t] = [_n(kf[0])] + kf[1:]
                print(f"  aviso: {entity_id}.{short}: {l} em fase com {r}, invertido", file=sys.stderr)

    # ritmo pelo deslocamento de verdade: manifest "anim_time_update": {clipe: expressão}
    for short, expr in manifest.get("anim_time_update", {}).items():
        if short in raw_anims:
            raw_anims[short]["anim_time_update"] = expr

    anim_json = {
        "format_version": anim_result.get("format_version", "1.8.0"),
        "animations": {
            f"animation.fendas.{entity_id}.{short}": clip
            for short, clip in raw_anims.items()
        },
    }
    anim_out = RP / "animations" / f"{entity_id}.animation.json"
    _write_json(anim_out, anim_json)

    exported_anim_names = set(raw_anims.keys())
    expected_anims = set(manifest.get("animations", []))
    missing = expected_anims - exported_anim_names
    if missing:
        print(f"  !! aviso: animacoes do manifest nao exportadas para {entity_id}: {sorted(missing)}",
              file=sys.stderr)

    # ---- textures (copy from art/blockbench/textures/, same names as manifest) ----
    tex_src_dir = ART_BLOCKBENCH / "textures"
    out_dir = RP / "textures" / "entity"
    out_dir.mkdir(parents=True, exist_ok=True)

    def _copy_tex(key, suffix=""):
        name = tex.get(key)
        if not name:
            return False
        src = tex_src_dir / f"{bbmodel_path.stem}{suffix}.png"
        if not src.exists():
            # fall back to the manifest-declared name directly
            src = tex_src_dir / f"{name}.png"
        if not src.exists():
            print(f"  !! aviso: textura '{key}' nao encontrada ({src}) para {entity_id}", file=sys.stderr)
            return False
        dst = out_dir / f"{name}.png"
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(src.read_bytes())
        return True

    has_color = _copy_tex("color")
    has_glow = _copy_tex("glow", "_glow")
    has_mer = _copy_tex("mer", "_mer")

    if has_mer:
        color_name = tex.get("color", entity_id)
        mer_name = tex.get("mer")
        tsj = out_dir / f"{color_name}.texture_set.json"
        tsj.parent.mkdir(parents=True, exist_ok=True)
        _write_json(tsj, {
            "format_version": "1.16.100",
            "minecraft:texture_set": {
                "color": Path(color_name).name,  # v0.11.7: relativo à pasta do texture_set (npc/x → npc/npc/x quebrava)
                "metalness_emissive_roughness": Path(mer_name).name,
            },
        })

    return {
        "entity": entity_id,
        "geometry_identifiers": exported_idents,
        "animations_exported": sorted(exported_anim_names),
        "animations_missing": sorted(missing),
        "textures": {"color": has_color, "glow": has_glow, "mer": has_mer},
    }


def main():
    assets = _discover_assets()
    if not assets:
        print("bb_import: nenhum asset Blockbench (art/blockbench/<id>.bbmodel + .json) encontrado.")
        return
    results = []
    for bbmodel_path, manifest in assets:
        print(f"bb_import: {manifest['entity']} <- {bbmodel_path.name}")
        results.append(import_asset(bbmodel_path, manifest))
    for r in results:
        print(f"  {r['entity']}: geo={r['geometry_identifiers']} "
              f"anims={len(r['animations_exported'])} missing={r['animations_missing']} "
              f"tex={r['textures']}")


if __name__ == "__main__":
    main()
