// GERADO por scripts/gen_laboratorio.py a partir de art/vilas/laboratorio_marcos.json: não editar à mão.
export interface Marco {
  dx: number;
  dz: number;
  /** altura acima do piso, se o marco não estiver no chão */
  dy?: number;
}
export interface Ponto {
  dx: number;
  dy: number;
  dz: number;
}
export type Elemento = "fogo" | "gelo" | "raio";

/** a arena da luta, relativa ao centro dela; y = 0 é o piso em que se pisa */
export const LABORATORIO: {
  /** meio lado do piso livre: 15 = 31 x 31 */
  meio: number;
  altura: number;
  /** a boca do tanque gigante, de onde ele sai */
  tanque: Marco;
  alavanca: Marco;
  pocas: Record<Elemento, Marco>;
  cristais: Record<Elemento, Marco>;
  coberturas: (Marco & { raio: number })[];
  limites: { x0: number; x1: number; z0: number; z1: number };
} = {"meio": 15, "altura": 8, "tanque": {"dx": -1.0, "dz": 18.0}, "alavanca": {"dx": 5, "dz": 13, "dy": 0}, "pocas": {"fogo": {"dx": -13, "dz": -7}, "gelo": {"dx": 13.4, "dz": 10}, "raio": {"dx": -13.4, "dz": 9}}, "cristais": {"fogo": {"dx": -13, "dz": 1.5}, "gelo": {"dx": 13, "dz": 12.5}, "raio": {"dx": -13, "dz": 12.5}}, "coberturas": [{"dx": 9.5, "dz": -4.5, "raio": 2.1}, {"dx": -10.5, "dz": -4.5, "raio": 1.1}, {"dx": 10.5, "dz": 6.0, "raio": 1.6}, {"dx": -10.5, "dz": 6.5, "raio": 1.1}], "limites": {"x0": -22, "x1": 22, "z0": -18, "z1": 19}};

/** a obra no mundo, relativa ao centro dela; dy 0 é a camada do chão */
export const OBRA: {
  footprint: number;
  /** meio lado da planta */
  raio: number;
  /** a camada mais funda do desenho */
  fundo: number;
  arena: Ponto;
  alavanca: Ponto;
  boca: { de: Ponto; ate: Ponto };
  saida: { de: Ponto; ate: Ponto };
  /** pé da escada da frente à esquerda */
  entrance: Ponto;
  /** pé da escada da direita; uma trilha de chão liga as duas */
  entradaCasinha: Ponto;
  chests: Ponto[];
  coberturas: { de: Ponto; ate: Ponto }[];
  /** algumas células de cada poça, para as bolhas */
  celulas: (Ponto & { el: string })[];
  fumaca: Ponto[];
  luzes: (Ponto & { cor: string })[];
  escuro: Ponto[];
  brilhos: (Ponto & { cor: string })[];
} = {"footprint": 47, "raio": 35, "fundo": -6, "arena": {"dx": -1, "dy": 1, "dz": -11}, "alavanca": {"dx": 4, "dy": 1, "dz": 2}, "boca": {"de": {"dx": -3, "dy": 1, "dz": -29}, "ate": {"dx": 1, "dy": 5, "dz": -29}}, "saida": {"de": {"dx": -4, "dy": 1, "dz": 6}, "ate": {"dx": 0, "dy": 6, "dz": 8}}, "entrance": {"dx": 27, "dy": 1, "dz": -32}, "entradaCasinha": {"dx": -25, "dy": 1, "dz": -34}, "chests": [{"dx": 9, "dy": 9, "dz": 21}, {"dx": -33, "dy": 9, "dz": -8}], "coberturas": [{"de": {"dx": 7, "dy": 1, "dz": -16}, "ate": {"dx": 10, "dy": 2, "dz": -15}}, {"de": {"dx": -12, "dy": 1, "dz": -16}, "ate": {"dx": -11, "dy": 3, "dz": -15}}, {"de": {"dx": 9, "dy": 1, "dz": -6}, "ate": {"dx": 10, "dy": 2, "dz": -4}}, {"de": {"dx": -12, "dy": 1, "dz": -5}, "ate": {"dx": -11, "dy": 3, "dz": -4}}], "celulas": [{"dx": 20, "dy": 0, "dz": -13, "el": "neutro"}, {"dx": 18, "dy": 0, "dz": -20, "el": "neutro"}, {"dx": 17, "dy": 0, "dz": -21, "el": "neutro"}, {"dx": 17, "dy": 0, "dz": -13, "el": "neutro"}, {"dx": 16, "dy": 0, "dz": -17, "el": "neutro"}, {"dx": 16, "dy": 0, "dz": -10, "el": "neutro"}, {"dx": 15, "dy": 0, "dz": -16, "el": "neutro"}, {"dx": 14, "dy": 0, "dz": -20, "el": "neutro"}, {"dx": 14, "dy": 0, "dz": -12, "el": "neutro"}, {"dx": 13, "dy": 0, "dz": -16, "el": "neutro"}, {"dx": 12, "dy": 0, "dz": -18, "el": "neutro"}, {"dx": 11, "dy": 0, "dz": -20, "el": "neutro"}, {"dx": 10, "dy": 0, "dz": -22, "el": "neutro"}, {"dx": 9, "dy": 0, "dz": -24, "el": "neutro"}, {"dx": 8, "dy": 0, "dz": -22, "el": "neutro"}, {"dx": 7, "dy": 0, "dz": -19, "el": "neutro"}, {"dx": -8, "dy": 0, "dz": -23, "el": "fogo"}, {"dx": -9, "dy": 0, "dz": -19, "el": "fogo"}, {"dx": -10, "dy": 0, "dz": -18, "el": "fogo"}, {"dx": -11, "dy": 0, "dz": -17, "el": "fogo"}, {"dx": -12, "dy": 0, "dz": -19, "el": "fogo"}, {"dx": -13, "dy": 0, "dz": -21, "el": "fogo"}, {"dx": -13, "dy": 0, "dz": -14, "el": "fogo"}, {"dx": -14, "dy": 0, "dz": -17, "el": "fogo"}, {"dx": -15, "dy": 0, "dz": -19, "el": "fogo"}, {"dx": -16, "dy": 0, "dz": -21, "el": "fogo"}, {"dx": -16, "dy": 0, "dz": -14, "el": "fogo"}, {"dx": -17, "dy": 0, "dz": -15, "el": "fogo"}, {"dx": -18, "dy": 0, "dz": -17, "el": "fogo"}, {"dx": -19, "dy": 0, "dz": -16, "el": "fogo"}, {"dx": -20, "dy": 0, "dz": -15, "el": "fogo"}, {"dx": 19, "dy": 0, "dz": -1, "el": "gelo"}, {"dx": 17, "dy": 0, "dz": -4, "el": "gelo"}, {"dx": 16, "dy": 0, "dz": -6, "el": "gelo"}, {"dx": 16, "dy": 0, "dz": 1, "el": "gelo"}, {"dx": 15, "dy": 0, "dz": -3, "el": "gelo"}, {"dx": 14, "dy": 0, "dz": -6, "el": "gelo"}, {"dx": 14, "dy": 0, "dz": 1, "el": "gelo"}, {"dx": 13, "dy": 0, "dz": -2, "el": "gelo"}, {"dx": 13, "dy": 0, "dz": 5, "el": "gelo"}, {"dx": 12, "dy": 0, "dz": 1, "el": "gelo"}, {"dx": 11, "dy": 0, "dz": -3, "el": "gelo"}, {"dx": 11, "dy": 0, "dz": 4, "el": "gelo"}, {"dx": 10, "dy": 0, "dz": 5, "el": "gelo"}, {"dx": -10, "dy": 0, "dz": 2, "el": "raio"}, {"dx": -11, "dy": 0, "dz": 2, "el": "raio"}, {"dx": -12, "dy": 0, "dz": -1, "el": "raio"}, {"dx": -13, "dy": 0, "dz": -5, "el": "raio"}, {"dx": -13, "dy": 0, "dz": 2, "el": "raio"}, {"dx": -14, "dy": 0, "dz": -1, "el": "raio"}, {"dx": -15, "dy": 0, "dz": -5, "el": "raio"}, {"dx": -15, "dy": 0, "dz": 2, "el": "raio"}, {"dx": -16, "dy": 0, "dz": -1, "el": "raio"}, {"dx": -17, "dy": 0, "dz": -5, "el": "raio"}, {"dx": -18, "dy": 0, "dz": -8, "el": "raio"}, {"dx": -18, "dy": 0, "dz": 0, "el": "raio"}, {"dx": -20, "dy": 0, "dz": -8, "el": "raio"}, {"dx": -21, "dy": 0, "dz": -5, "el": "raio"}], "fumaca": [{"dx": -33, "dy": 28, "dz": -3}, {"dx": -18, "dy": 38, "dz": 25}, {"dx": -23, "dy": 35, "dz": 18}, {"dx": -31, "dy": 30, "dz": 9}], "luzes": [{"dx": 15, "dy": 2, "dz": -24, "cor": "verde"}, {"dx": -16, "dy": 2, "dz": -24, "cor": "laranja"}, {"dx": 16, "dy": 2, "dz": 0, "cor": "gelo"}, {"dx": -18, "dy": 2, "dz": -1, "cor": "ambar"}, {"dx": -2, "dy": 8, "dz": 14, "cor": "verde"}, {"dx": 2, "dy": 6, "dz": 6, "cor": "gelo"}, {"dx": -6, "dy": 6, "dz": 6, "cor": "ambar"}, {"dx": -27, "dy": 12, "dz": -11, "cor": "ambar"}], "escuro": [{"dx": -1, "dy": 4, "dz": -7}, {"dx": -1, "dy": 4, "dz": 21}, {"dx": 11, "dy": 9, "dz": -32}, {"dx": -25, "dy": 11, "dz": -26}, {"dx": -26, "dy": 5, "dz": 4}, {"dx": 22, "dy": -2, "dz": -32}, {"dx": 17, "dy": 12, "dz": -25}, {"dx": 16, "dy": 7, "dz": -30}, {"dx": 26, "dy": 9, "dz": -10}, {"dx": -29, "dy": 6, "dz": 11}, {"dx": 28, "dy": 7, "dz": 16}, {"dx": 27, "dy": 6, "dz": -2}, {"dx": -30, "dy": -4, "dz": -29}, {"dx": -26, "dy": 6, "dz": -22}, {"dx": 27, "dy": 7, "dz": -15}, {"dx": -31, "dy": 5, "dz": -24}, {"dx": -29, "dy": 5, "dz": 18}, {"dx": 30, "dy": 6, "dz": -8}, {"dx": 29, "dy": 5, "dz": 6}, {"dx": -32, "dy": 6, "dz": 0}, {"dx": 33, "dy": 6, "dz": 12}, {"dx": 32, "dy": 2, "dz": -18}, {"dx": -33, "dy": 6, "dz": 7}, {"dx": 33, "dy": 6, "dz": 0}, {"dx": -34, "dy": 3, "dz": -9}, {"dx": -5, "dy": 4, "dz": -33}, {"dx": 0, "dy": 4, "dz": -27}, {"dx": -34, "dy": 6, "dz": 14}, {"dx": 33, "dy": 2, "dz": 18}], "brilhos": [{"dx": 33, "dy": 28, "dz": 13, "cor": "arcano"}, {"dx": 25, "dy": 28, "dz": 6, "cor": "arcano"}, {"dx": 23, "dy": 28, "dz": 14, "cor": "fogo"}, {"dx": 16, "dy": 28, "dz": 26, "cor": "fogo"}, {"dx": 13, "dy": 27, "dz": 19, "cor": "gelo"}, {"dx": 6, "dy": 27, "dz": 34, "cor": "gelo"}, {"dx": -18, "dy": 23, "dz": 22, "cor": "raio"}, {"dx": -26, "dy": 23, "dz": 34, "cor": "raio"}, {"dx": 32, "dy": 8, "dz": -13, "cor": "arcano"}, {"dx": 25, "dy": 8, "dz": -12, "cor": "arcano"}, {"dx": 30, "dy": 10, "dz": -23, "cor": "gelo"}, {"dx": 24, "dy": 10, "dz": -12, "cor": "gelo"}, {"dx": 19, "dy": 5, "dz": -12, "cor": "arcano"}, {"dx": 19, "dy": 5, "dz": -12, "cor": "arcano"}, {"dx": -18, "dy": 5, "dz": -11, "cor": "fogo"}, {"dx": -18, "dy": 5, "dz": -11, "cor": "fogo"}, {"dx": 18, "dy": 5, "dz": 0, "cor": "gelo"}, {"dx": 18, "dy": 5, "dz": 0, "cor": "gelo"}, {"dx": -19, "dy": 5, "dz": -5, "cor": "raio"}, {"dx": -19, "dy": 5, "dz": -5, "cor": "raio"}]};
