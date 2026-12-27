#!/usr/bin/python3
"""art/vilas/laboratorio_marcos.json -> src/world/laboratorio_dados.ts (a arena da luta e os pontos da obra).

Roda no build.sh junto do gen_vilas. Sem o _marcos.json (a arte ainda não foi juntada) o arquivo que já existe fica.
Outro arquivo de marcos pode ser passado como argumento.
"""
import json
import sys
from pathlib import Path

ADDON = Path(__file__).resolve().parents[1]
SAIDA = ADDON / "src/world/laboratorio_dados.ts"


def gera(m):
    arena = m["arena"]
    c = arena["centro"]
    meio = (arena["ate"]["dx"] - arena["de"]["dx"]) // 2
    assert meio == (arena["ate"]["dz"] - arena["de"]["dz"]) // 2, "a arena livre tem de ser quadrada"
    boca = m["bocas"][0]
    assert len(m["bocas"]) == 1 and boca["de"]["dz"] == boca["ate"]["dz"] < arena["de"]["dz"], "uma boca só, na frente"

    def rel(p, clampa=None):
        """do centro da obra para o centro da arena"""
        x, z = p["dx"] - c["dx"], p["dz"] - c["dz"]
        if clampa is not None:
            x, z = max(-clampa, min(clampa, x)), max(-clampa, min(clampa, z))
        return {"dx": round(x, 1), "dz": round(z, 1)}

    def centro(a):
        return {k: (a["de"][k] + a["ate"][k]) / 2 for k in ("dx", "dy", "dz")}

    coberturas = [{**rel(centro(a)), "raio": round(max(a["ate"]["dx"] - a["de"]["dx"], a["ate"]["dz"] - a["de"]["dz"]) / 2 + 0.6, 1)}
                  for a in m["coberturas"]]
    pocas, celulas, cristais = {}, [], {}
    for p in m["pocas"]:
        el = p["elemento"]
        celulas += [{**q, "el": el} for q in p["celulas"][::7]]
        if el == "neutro":
            continue
        n = len(p["celulas"])
        pocas[el] = rel({k: round(sum(q[k] for q in p["celulas"]) / n) for k in ("dx", "dz")}, meio - 1.6)
    for el in ("fogo", "gelo", "raio"):
        baixos = [g for g in m["cristais"] if g["elemento"] == el and g["de"]["dy"] <= 2]
        assert baixos, f"sem cristal baixo de {el}"
        g = sorted(baixos, key=lambda g: g["cor"] != el)[0]
        cristais[el] = rel(centro(g), meio - 2)
    saida = centro(m["saida_tanque"])
    alavanca = {"dx": 5, "dz": meio - 2}
    for q in coberturas:
        assert max(abs(q["dx"] - alavanca["dx"]), abs(q["dz"] - alavanca["dz"])) > q["raio"] + 1, "cobertura em cima da alavanca"

    luta = {"meio": meio, "altura": arena["ate"]["dy"] - arena["de"]["dy"] + 2, "tanque": rel(saida), "alavanca": {**alavanca, "dy": 0},
            "pocas": pocas, "cristais": cristais, "coberturas": coberturas,
            # o que conta como dentro na obra de verdade: a beira irregular até a boca
            "limites": {"x0": -(meio + 7), "x1": meio + 7, "z0": boca["de"]["dz"] - c["dz"], "z1": meio + 4}}
    obra = {"footprint": 47, "raio": 35, "fundo": -6,
            "arena": {"dx": c["dx"], "dy": 1, "dz": c["dz"]},
            "alavanca": {"dx": c["dx"] + alavanca["dx"], "dy": 1, "dz": c["dz"] + alavanca["dz"]},
            "boca": boca, "saida": m["saida_tanque"], "entrance": m["entrance"], "entradaCasinha": m["entrada_casinha"], "chests": m["chests"],
            "coberturas": m["coberturas"], "celulas": celulas, "fumaca": m["fumaca"], "luzes": m["luzes"],
            "escuro": m["luzes_invisiveis"], "brilhos": m["luzes_cristais"]}
    j = lambda o: json.dumps(o, ensure_ascii=False, separators=(", ", ": "))
    return f"""// GERADO por scripts/gen_laboratorio.py a partir de art/vilas/laboratorio_marcos.json: não editar à mão.
export interface Marco {{
  dx: number;
  dz: number;
  /** altura acima do piso, se o marco não estiver no chão */
  dy?: number;
}}
export interface Ponto {{
  dx: number;
  dy: number;
  dz: number;
}}
export type Elemento = "fogo" | "gelo" | "raio";

/** a arena da luta, relativa ao centro dela; y = 0 é o piso em que se pisa */
export const LABORATORIO: {{
  /** meio lado do piso livre: 15 = 31 x 31 */
  meio: number;
  altura: number;
  /** a boca do tanque gigante, de onde ele sai */
  tanque: Marco;
  alavanca: Marco;
  pocas: Record<Elemento, Marco>;
  cristais: Record<Elemento, Marco>;
  coberturas: (Marco & {{ raio: number }})[];
  limites: {{ x0: number; x1: number; z0: number; z1: number }};
}} = {j(luta)};

/** a obra no mundo, relativa ao centro dela; dy 0 é a camada do chão */
export const OBRA: {{
  footprint: number;
  /** meio lado da planta */
  raio: number;
  /** a camada mais funda do desenho */
  fundo: number;
  arena: Ponto;
  alavanca: Ponto;
  boca: {{ de: Ponto; ate: Ponto }};
  saida: {{ de: Ponto; ate: Ponto }};
  /** pé da escada da frente à esquerda */
  entrance: Ponto;
  /** pé da escada da direita; uma trilha de chão liga as duas */
  entradaCasinha: Ponto;
  chests: Ponto[];
  coberturas: {{ de: Ponto; ate: Ponto }}[];
  /** algumas células de cada poça, para as bolhas */
  celulas: (Ponto & {{ el: string }})[];
  fumaca: Ponto[];
  luzes: (Ponto & {{ cor: string }})[];
  escuro: Ponto[];
  brilhos: (Ponto & {{ cor: string }})[];
}} = {j(obra)};
"""


def main():
    arq = Path(sys.argv[1]) if len(sys.argv) > 1 else ADDON.parent / "art/vilas/laboratorio_marcos.json"
    if not arq.exists():
        print("laboratorio: sem _marcos.json, os dados de antes ficam")
        return
    SAIDA.write_text(gera(json.loads(arq.read_text())))
    print("laboratorio: dados gerados de", arq.name)


if __name__ == "__main__":
    main()
