// Gerado por scripts/gen_corpos.py. Não editar. Os índices ficam salvos no jogador: as listas só crescem no fim.
export interface PovoCorpo { n: number; nome: string; peles: string[]; rostos: string[]; olhos: string[]; tatuagens: string[] }
export const POVOS_CORPO: Record<string, PovoCorpo> = {
  "herdeiro": {
    "n": 1,
    "nome": "Herdeiro",
    "peles": [
      "Porcelana",
      "Areia",
      "Trigo",
      "Oliva",
      "Canela",
      "Ébano"
    ],
    "rostos": [
      "Estradeiro",
      "Barbudo",
      "Sardenta",
      "Talhado",
      "Vivido",
      "Padeira"
    ],
    "olhos": [
      "Castanho",
      "Mel",
      "Verde",
      "Azul",
      "Cinza"
    ],
    "tatuagens": [
      "Nenhuma",
      "Sardas",
      "Cicatriz",
      "Faixa de ocre",
      "Fuligem"
    ]
  },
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
  },
  "mudapele": {
    "n": 3,
    "nome": "Mudapele",
    "peles": [
      "Pardo",
      "Castanho",
      "Ruivo",
      "Cinza",
      "Breu"
    ],
    "rostos": [
      "Cervo",
      "Lobo",
      "Carneiro",
      "Raposa"
    ],
    "olhos": [
      "Âmbar",
      "Brasa",
      "Folha",
      "Geada",
      "Lua"
    ],
    "tatuagens": [
      "Nenhuma",
      "Pintura do rio",
      "Garra vermelha",
      "Sol de ocre",
      "Noite sem lua"
    ]
  },
  "feerico": {
    "n": 4,
    "nome": "Feérico",
    "peles": [
      "Lilás pálido",
      "Lilás",
      "Ameixa",
      "Broto",
      "Musgo",
      "Musgo fundo"
    ],
    "rostos": [
      "Curioso",
      "Risonha",
      "Sonhador",
      "Travessa"
    ],
    "olhos": [
      "Água",
      "Orvalho",
      "Mel de flor",
      "Rosa",
      "Folha"
    ],
    "tatuagens": [
      "Nenhuma",
      "Orvalho nas faces",
      "Coroa de gotas",
      "Sereno",
      "Gota que cai"
    ]
  },
  "ventano": {
    "n": 5,
    "nome": "Ventano",
    "peles": [
      "Areia queimada",
      "Bronze claro",
      "Bronze",
      "Cobre escuro",
      "Nogueira"
    ],
    "rostos": [
      "Calmo",
      "Vigia",
      "Cantora",
      "Ancião"
    ],
    "olhos": [
      "Âmbar",
      "Terra",
      "Céu",
      "Verde-mar",
      "Tempestade"
    ],
    "tatuagens": [
      "Nenhuma",
      "Sopro",
      "Corrente de ar",
      "Testa do vento",
      "Plumas"
    ]
  },
  "forjado": {
    "n": 6,
    "nome": "Forjado",
    "peles": [
      "Pedra",
      "Ardósia",
      "Cobre novo",
      "Cobre oxidado",
      "Arenito"
    ],
    "rostos": [
      "Sentinela",
      "Grade",
      "Cristal",
      "Musgoso"
    ],
    "olhos": [
      "Brisa",
      "Âmbar",
      "Jade",
      "Violeta",
      "Brasa"
    ],
    "tatuagens": [
      "Nenhuma",
      "Vigília",
      "Elos",
      "Ventos",
      "Sementes"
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
