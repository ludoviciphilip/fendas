// Gerado por scripts/gen_armaduras.py. Não editar.
export type Peca = "elmo" | "peito" | "calca" | "bota";
export const CONJUNTOS: Record<string, { n: number; nome: string; mc?: string; material?: string }> = {
  "ferro": {
    "n": 3,
    "nome": "Ferro",
    "mc": "iron"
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
