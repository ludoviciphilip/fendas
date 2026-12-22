"""art/vilas/<raça>_layout.json (+ <raça>_mata.json) -> src/world/vila_layouts.ts. Roda antes do tsc no build.sh."""
import importlib.util, json, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
ST = ROOT / "addon/BP/structures/fendas"


def size(i):
    d = (ST / f"{i}.mcstructure").read_bytes(); k = d.index(b"\x09\x04\x00size") + 7
    assert d[k] == 3
    return list(struct.unpack("<3i", d[k + 5:k + 17]))


out = {}
for f in sorted((ROOT / "art/vilas").glob("*_layout.json")):
    race = f.name[:-12]; L = json.loads(f.read_text())
    m = f.with_name(race + "_mata.json"); M = json.loads(m.read_text()) if m.exists() else {}
    spec = importlib.util.spec_from_file_location(race, f.with_name(race + ".py")); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    chests = {}
    for fn in mod.TUDO:  # posição do baú sai do próprio desenho
        q = fn()
        c = [k for k, v in q.b.items() if v[0] == "minecraft:chest"]
        if c: chests[q.name] = c[0]
    pl = []
    for b in L["buildings"] + L["props"] + M.get("props", []):
        q = {"id": b["id"], "size": size(b["id"]), "dx": b["dx"], "dz": b["dz"], "facing": b.get("facing", 0)}
        if b.get("dy"): q["dy"] = b["dy"]
        if chests.get(b["id"]): q["chest"] = list(chests[b["id"]])
        role = b["id"].split("_")[-1].rstrip("0123456789")
        if role in ("mercador", "mestre", "missoes", "guarda", "morador") and b in L["buildings"]: q["role"] = role
        pl.append(q)
    g = [[x["block"], x["weight"]] for x in L["ground"]]
    out[race] = {"footprint": M.get("footprint", L["footprint"]), "places": pl, "ground": g, "paths": [[*p["from"], *p["to"], p["block"]] for p in L["paths"]]}
marcos = {f.name[:-12]: json.loads(f.read_text()) for f in sorted((ROOT / "art/vilas").glob("*_marcos.json"))}
(ROOT / "addon/src/world/vila_layouts.ts").write_text("""// GERADO por scripts/gen_vilas.py a partir de art/vilas/*_layout.json: não editar à mão.
import type { VilaLayout } from "./estruturas";
/** ponto relativo ao centro da estrutura; dy 1 = em pé no chão */
export interface Marco { dx: number; dy: number; dz: number; radius?: number }
export interface Marcos { chests: Marco[]; boss: Marco | null; guards: Marco[]; entrance: Marco; landing?: Marco }
export const MARCOS: Record<string, Marcos> = """ + json.dumps(marcos, ensure_ascii=False, separators=(", ", ": ")) + """;
export const VILA_LAYOUTS: Record<string, VilaLayout> = """ + json.dumps(out, ensure_ascii=False, separators=(", ", ": ")) + ";\n")
print({k: len(v["places"]) for k, v in out.items()})
