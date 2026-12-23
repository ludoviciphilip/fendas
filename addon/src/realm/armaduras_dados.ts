// Gerado por scripts/gen_armaduras.py. Não editar.
export type Peca = "elmo" | "peito" | "calca" | "bota";
export const CONJUNTOS: Record<string, { n: number; nome: string; mc?: string; material?: string; prot?: number[]; dureza?: number; fem?: number[] }> = {
  "couro": {
    "n": 1,
    "nome": "Couro",
    "mc": "leather"
  },
  "malha": {
    "n": 2,
    "nome": "Malha",
    "mc": "chainmail"
  },
  "ferro": {
    "n": 3,
    "nome": "Ferro",
    "mc": "iron"
  },
  "ouro": {
    "n": 4,
    "nome": "Ouro",
    "mc": "golden"
  },
  "diamante": {
    "n": 5,
    "nome": "Diamante",
    "mc": "diamond"
  },
  "netherite": {
    "n": 6,
    "nome": "Netherite",
    "mc": "netherite"
  },
  "rei_sitiado": {
    "n": 7,
    "nome": "Rei Sitiado",
    "material": "fendas:ferro_coroado",
    "prot": [
      3,
      8,
      6,
      3
    ],
    "dureza": 3,
    "fem": [
      26,
      27
    ]
  },
  "samurai_lua": {
    "n": 8,
    "nome": "Samurai da Lua",
    "material": "fendas:coracao_geada",
    "prot": [
      3,
      8,
      6,
      2
    ],
    "dureza": 2,
    "fem": [
      18
    ]
  },
  "rosa_negra": {
    "n": 9,
    "nome": "Rosa Negra",
    "material": "fendas:espinho_ancestral",
    "prot": [
      3,
      8,
      6,
      2
    ],
    "dureza": 2,
    "fem": [
      17
    ]
  },
  "sol_morto": {
    "n": 10,
    "nome": "Sol Morto",
    "material": "fendas:relicario_profanado",
    "prot": [
      3,
      8,
      6,
      3
    ],
    "dureza": 3,
    "fem": [
      19
    ]
  },
  "cacador": {
    "n": 11,
    "nome": "Caçador do Crepúsculo",
    "material": "fendas:espinho_ancestral",
    "prot": [
      3,
      7,
      5,
      2
    ],
    "dureza": 2,
    "fem": [
      23
    ]
  },
  "catedral": {
    "n": 12,
    "nome": "Penitente da Catedral",
    "material": "fendas:relicario_profanado",
    "prot": [
      3,
      8,
      6,
      2
    ],
    "dureza": 2,
    "fem": [
      20
    ]
  },
  "inverno": {
    "n": 13,
    "nome": "Guardião do Inverno",
    "material": "fendas:coracao_geada",
    "prot": [
      3,
      8,
      6,
      3
    ],
    "dureza": 3,
    "fem": [
      21
    ]
  },
  "colosso": {
    "n": 14,
    "nome": "Colosso",
    "material": "fendas:carapaca_verme",
    "prot": [
      3,
      8,
      6,
      3
    ],
    "dureza": 3,
    "fem": [
      25
    ]
  },
  "dragao": {
    "n": 15,
    "nome": "Último Dragão",
    "material": "fendas:carapaca_verme",
    "prot": [
      3,
      8,
      6,
      2
    ],
    "dureza": 2,
    "fem": [
      22
    ]
  },
  "pistoleiro": {
    "n": 16,
    "nome": "Pistoleiro Mecânico",
    "material": "fendas:engrenagem_roubada",
    "prot": [
      3,
      7,
      5,
      2
    ],
    "dureza": 2,
    "fem": [
      24
    ]
  }
};
export const MATERIAIS_CHEFE: Record<string, { nome: string; chefe: string }> = {
  "fendas:coracao_geada": {
    "nome": "Coração de Geada",
    "chefe": "guardiao_gelo"
  },
  "fendas:espinho_ancestral": {
    "nome": "Espinho Ancestral",
    "chefe": "devorador_selva"
  },
  "fendas:carapaca_verme": {
    "nome": "Carapaça do Verme",
    "chefe": "verme_dunas"
  },
  "fendas:relicario_profanado": {
    "nome": "Relicário Profanado",
    "chefe": "cleriga_corrompida"
  },
  "fendas:ferro_coroado": {
    "nome": "Ferro Coroado",
    "chefe": "rei_sitiado"
  },
  "fendas:engrenagem_roubada": {
    "nome": "Engrenagem Roubada",
    "chefe": "capitao_bandido"
  }
};
