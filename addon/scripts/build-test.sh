#!/usr/bin/env bash
# Pacote de TESTE (Beta APIs + jogadores simulados). Nunca usar no mundo real.
set -euo pipefail
cd "$(dirname "$0")/.."
./scripts/build.sh >/dev/null
rm -rf build/BPT build/RPT && mkdir -p build && cp -r BP build/BPT && cp -r RP build/RPT
# o RP já traz as peças de raça e as armaduras; recriar o jogador aqui apagava as armaduras (0.13.36 saiu sem elas no corpo)
/usr/bin/python3 scripts/confere_jogador.py build/RPT build/BPT || { echo "aviso: error, pacote reprovado"; rm -rf build/BPT build/RPT; exit 1; }
/usr/bin/python3 scripts/confere_1a_pessoa.py build/RPT || { echo "aviso: error, item de mão invisível em 1ª pessoa"; rm -rf build/BPT build/RPT; exit 1; }
/usr/bin/python3 scripts/confere_artefato.py build/RPT || { echo "aviso: error, artefato preso ao jogador ou fora da tela em 1ª pessoa"; rm -rf build/BPT build/RPT; exit 1; }
npx esbuild src/test-entry.ts --bundle --format=esm --target=es2022 \
  --external:@minecraft/server --external:@minecraft/server-ui --external:@minecraft/server-gametest \
  --outfile=build/BPT/scripts/main.js --log-level=warning
node scripts/confere_carga.mjs build/BPT/scripts/main.js || { echo "aviso: error, o mod não ligaria"; rm -rf build/BPT build/RPT; exit 1; }
/usr/bin/python3 - <<'PY'
import json, pathlib
U = json.loads(pathlib.Path("scripts/uuids.json").read_text())
m = json.loads(pathlib.Path("build/BPT/manifest.json").read_text())
m["header"]["name"] = "Fendas BP (TESTE)"
m["header"]["uuid"] = U["bpt_header"]
m["modules"][0]["uuid"] = U["bpt_data"]
m["modules"][1]["uuid"] = U["bpt_script"]
m["dependencies"] = [d for d in m["dependencies"] if "module_name" not in d] + [
    {"module_name": "@minecraft/server", "version": "2.13.0-beta"},
    {"module_name": "@minecraft/server-ui", "version": "2.5.0-beta"},
    {"module_name": "@minecraft/server-gametest", "version": "1.0.0-beta"},
]
pathlib.Path("build/BPT/manifest.json").write_text(json.dumps(m, indent=2))
# v0.9.1 — OPÇÃO B (teste): propriedade da raça no jogador; RP de teste com peças de raça
pj = pathlib.Path("build/BPT/entities/player.json")
e = json.loads(pj.read_text())
e["minecraft:entity"]["description"].setdefault("properties", {})["fendas:race"] = {"type": "int", "range": [0, 6], "default": 0, "client_sync": True}
pj.write_text(json.dumps(e, indent=2))
r = json.loads(pathlib.Path("build/RPT/manifest.json").read_text())
r["header"]["name"] = "Fendas RP (TESTE)"
r["header"]["uuid"] = U["rpt_header"]
r["modules"][0]["uuid"] = U["rpt_res"]
pathlib.Path("build/RPT/manifest.json").write_text(json.dumps(r, indent=2))
m["dependencies"] = [d for d in m["dependencies"] if "module_name" in d] + [{"uuid": U["rpt_header"], "version": r["header"]["version"]}]
pathlib.Path("build/BPT/manifest.json").write_text(json.dumps(m, indent=2))
PY
echo "build-test ok"
