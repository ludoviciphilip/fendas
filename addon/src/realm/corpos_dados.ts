// Gerado por scripts/gen_corpos.py. Não editar. Os índices ficam salvos no jogador: as listas só crescem no fim.
export interface PovoCorpo { n: number; nome: string; peles: string[]; rostos: string[]; olhos: string[]; tatuagens: string[] }
export const POVOS_CORPO: Record<string, PovoCorpo> = {
  "shadar": {
    "n": 2,
    "nome": "Shadar-kai",
    "peles": [
      "Névoa",
      "Ardósia",
      "Ardósia azul",
      "Crepúsculo",
      "Carvão"
    ],
    "rostos": [
      "Sereno",
      "Severo",
      "Melancólico",
      "Suave"
    ],
    "olhos": [
      "Violeta",
      "Ametista",
      "Fenda",
      "Prata",
      "Vazio"
    ],
    "tatuagens": [
      "Nenhuma",
      "Fios do Véu",
      "Diadema",
      "Lágrimas",
      "Lua partida"
    ]
  }
};
export const PORTES: string[] = [
  "Esguio",
  "Médio",
  "Forte"
];
export const ALTURAS: string[] = [
  "Baixa",
  "Média",
  "Alta"
];
