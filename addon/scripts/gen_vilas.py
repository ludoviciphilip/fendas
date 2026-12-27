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
    for fn in getattr(mod, "TUDO", []):  # posição do baú sai do próprio desenho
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
# os lugares de quem ensina têm marcos próprios (world/alq_dados.ts): ficam fora de MARCOS
ALQ = {"casa_alquimica": "CASA_ALQ", "circulo_druida": "CIRCULO"}
marcos = {f.name[:-12]: json.loads(f.read_text()) for f in sorted((ROOT / "art/vilas").glob("*_marcos.json")) if f.name[:-12] not in ALQ}
# uma obra pode ter marcos só dela (o laboratório): aqui vão os que este arquivo descreve
marcos = {n: {k: v for k, v in m.items() if k in ("chests", "boss", "guards", "entrance", "landing")} for n, m in marcos.items()}
(ROOT / "addon/src/world/vila_layouts.ts").write_text("""// GERADO por scripts/gen_vilas.py a partir de art/vilas/*_layout.json: não editar à mão.
import type { VilaLayout } from "./estruturas";
/** ponto relativo ao centro da estrutura; dy 1 = em pé no chão */
export interface Marco { dx: number; dy: number; dz: number; radius?: number }
export interface Marcos { chests: Marco[]; boss: Marco | null; guards: Marco[]; entrance: Marco; landing?: Marco }
export const MARCOS: Record<string, Marcos> = """ + json.dumps(marcos, ensure_ascii=False, separators=(", ", ": ")) + """;
export const VILA_LAYOUTS: Record<string, VilaLayout> = """ + json.dumps(out, ensure_ascii=False, separators=(", ", ": ")) + ";\n")
print({k: len(v["places"]) for k, v in out.items()})


def base_de(nome):
    """colunas que a obra ocupa no chão ou abaixo dele: é ali que o terreno se abre e se preenche por baixo"""
    spec = importlib.util.spec_from_file_location(nome, ROOT / f"art/vilas/{nome}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    c = mod.montar()
    cx, cz = (mod.CX, mod.CZ) if hasattr(mod, "CX") else (mod.C, mod.C)
    cols = {(x, z) for (x, y, z), (n, _) in c.g.b.items() if y <= mod.G and n != "minecraft:air"}
    linhas = ["".join("#" if (x, z) in cols else "." for x in range(c.W)) for z in range(c.D)]
    return {"tamanho": [c.W, c.H, c.D], "x0": -cx, "z0": -cz, "fundo": mod.G, "base": linhas}


ts = "// GERADO por scripts/gen_vilas.py a partir de art/vilas/{casa_alquimica,circulo_druida}: não editar à mão.\n"
ts += "// Posições relativas ao centro da obra; dy 0 é a camada do chão.\n"
for nome, const in ALQ.items():
    d = {**base_de(nome), **json.loads((ROOT / f"art/vilas/{nome}_marcos.json").read_text())}
    d.pop("boss"), d.pop("guards")
    ts += f"export const {const} = " + json.dumps(d, ensure_ascii=False, separators=(", ", ": ")) + ";\n"
(ROOT / "addon/src/world/alq_dados.ts").write_text(ts)
