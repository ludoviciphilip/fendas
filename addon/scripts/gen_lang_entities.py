#!/usr/bin/env python3
"""v0.11.2: nomes de todas as entidades fendas:* nos .lang (a barra de chefe nativa mostra "Unknown" sem isso).
Fonte do nome: MOBS em src/realm/mobs.ts (campo name do kind cujo type é a entidade); fallback: id formatado.
Rodar no fim do build.sh (depois de gen_assets/gen_blocks, que reescrevem os .lang)."""
import json, os, re
from pathlib import Path

ROOT = Path(os.environ.get("FENDAS_ADDON_ROOT", Path(__file__).resolve().parent.parent))
SRC = Path(__file__).resolve().parent.parent / "src" / "realm" / "mobs.ts"

names = {}
src = SRC.read_text(encoding="utf-8") + (SRC.parent.parent / "world" / "dissidentes_dados.ts").read_text(encoding="utf-8")
for m in re.finditer(r'name:\s*"([^"]+)"\s*,\s*type:\s*"(fendas:[a-z_0-9]+)"', src):
    names.setdefault(m.group(2), m.group(1))
EXTRA = {"fendas:npc": "Morador", "fendas:zefira": "Zéfira, a Rainha da Tempestade",
         "fendas:selo_ritual": "Selo do Ritual", "fendas:mago_andarilho": "Andarilho",
         "fendas:fam_lobo": "Cria da Penumbra", "fendas:fam_lume": "Lume do Orvalho", "fendas:fam_vigia": "Pequeno Vigia",
         "fendas:fam_gralha": "Gralha do Vento", "fendas:fam_passaro": "Trinco", "fendas:servo_ossos": "Servo de Ossos", "fendas:golem_lua": "Golem de Gelo", "fendas:sapo_brejo": "Sapo do Brejo", "fendas:nuvem_estimacao": "Nuvem de Estimação", "fendas:sombra_desobediente": "Sombra Desobediente", "fendas:semente_travessa": "Semente Travessa", "fendas:livro_faminto": "Livro Faminto", "fendas:miragem": "Miragem",
         "fendas:npc_bruxa_zulmira": "Zulmira", "fendas:npc_bruxa_candeia": "Vó Candeia", "fendas:npc_bruxa_taboa": "Taboa",
         "fendas:npc_alquimista": "Silvério", "fendas:npc_guardiao_druida": "Aroeira", "fendas:reitor_vela": "Vela"}

ids = []
for f in sorted((ROOT / "BP" / "entities").glob("*.json")):
    try:
        ident = json.loads(f.read_text(encoding="utf-8"))["minecraft:entity"]["description"]["identifier"]
    except Exception:
        continue
    if ident.startswith("fendas:"):
        ids.append(ident)

# barra de chefe: sem "name" no componente o cliente mostra "Unknown" (o nameTag não basta)
for f in sorted((ROOT / "BP" / "entities").glob("*.json")):
    d = json.loads(f.read_text(encoding="utf-8")); e = d.get("minecraft:entity", {}); i = e.get("description", {}).get("identifier", "")
    n = names.get(i) or EXTRA.get(i)
    blocos = [e.get("components", {})] + list(e.get("component_groups", {}).values())
    if n and any("minecraft:boss" in c for c in blocos):
        for c in blocos:
            if "minecraft:boss" in c: c["minecraft:boss"]["name"] = n
        f.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")

def nice(i):
    return i.split(":", 1)[1].replace("_", " ").title()

for code in ("pt_BR", "en_US"):
    p = ROOT / "RP" / "texts" / f"{code}.lang"
    lines = p.read_text(encoding="utf-8").splitlines() if p.exists() else []
    have = {l.split("=", 1)[0] for l in lines if "=" in l}
    add = []
    for i in ids:
        n = names.get(i) or EXTRA.get(i) or nice(i)
        if f"entity.{i}.name" not in have:
            add.append(f"entity.{i}.name={n}")
        if f"item.spawn_egg.entity.{i}.name" not in have:
            add.append(f"item.spawn_egg.entity.{i}.name=Invocar {n}")
    if add:
        p.write_text("\n".join(lines + ["## entidades (gen_lang_entities.py)"] + add) + "\n", encoding="utf-8")
print(f"lang: {len(ids)} entidades")
