#!/usr/bin/env bash
# Pacote de TESTE (Beta APIs + jogadores simulados). Nunca usar no mundo real.
set -euo pipefail
cd "$(dirname "$0")/.."
./scripts/build.sh >/dev/null
rm -rf build/BPT && mkdir -p build && cp -r BP build/BPT
npx esbuild src/test-entry.ts --bundle --format=esm --target=es2022 \
  --external:@minecraft/server --external:@minecraft/server-ui --external:@minecraft/server-gametest \
  --outfile=build/BPT/scripts/main.js --log-level=warning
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
PY
echo "build-test ok"
