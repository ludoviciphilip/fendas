// GERADO por scripts/gen_dissidentes.py: não editar à mão.
export interface Dissidente { name: string; type: string; kind: "melee" | "ranged" | "aoe" | "pull"; range: number; radius: number; dmg: number; windup: number; attack: number; recovery: number; cor: "sombra" | "sangue" | "feerico" | "natureza" | "vento" | "fogo"; xp: number; vida: number; investida?: { min: number; max: number; dmg: number; start: number; hit: number; impacto: number; dura: number; cd: number; vel: number } }
/** só os que já têm modelo; tempos em segundos */
export const DISSIDENTES: Record<string, Dissidente> = {
  desbotado_lamina: { name: "Desbotado da Lâmina", type: "fendas:desbotado_lamina", kind: "melee", range: 3, radius: 0, dmg: 5, windup: 0.5, attack: 0.25, recovery: 0.6, cor: "sombra", xp: 12, vida: 20 },
  desbotado_lanceiro: { name: "Desbotado Lanceiro", type: "fendas:desbotado_lanceiro", kind: "melee", range: 4.5, radius: 0, dmg: 7, windup: 0.8, attack: 0.3, recovery: 0.7, cor: "sombra", xp: 14, vida: 26 },
  desbotado_pranteadora: { name: "Pranteadora Desbotada", type: "fendas:desbotado_pranteadora", kind: "ranged", range: 16, radius: 0, dmg: 6, windup: 1.0, attack: 0.3, recovery: 0.6, cor: "sombra", xp: 16, vida: 22 },
  sem_volta_fera: { name: "Fera Sem-Volta", type: "fendas:sem_volta_fera", kind: "melee", range: 3, radius: 0, dmg: 6, windup: 0.5, attack: 0.25, recovery: 0.6, cor: "sangue", xp: 13, vida: 24 },
  sem_volta_chifrudo: { name: "Chifrudo Sem-Volta", type: "fendas:sem_volta_chifrudo", kind: "aoe", range: 4, radius: 3.5, dmg: 12, windup: 1.0, attack: 0.4, recovery: 0.9, cor: "sangue", xp: 32, vida: 72 },
  sem_volta_espreitador: { name: "Espreitador Sem-Volta", type: "fendas:sem_volta_espreitador", kind: "melee", range: 3, radius: 0, dmg: 6, windup: 0.4, attack: 0.2, recovery: 0.7, cor: "sangue", xp: 13, vida: 22 },
  quebra_jura_trapaceiro: { name: "Trapaceiro Quebra-Juras", type: "fendas:quebra_jura_trapaceiro", kind: "melee", range: 3, radius: 0, dmg: 5, windup: 0.5, attack: 0.25, recovery: 0.6, cor: "feerico", xp: 12, vida: 20 },
  quebra_jura_arqueiro: { name: "Arqueiro Quebra-Juras", type: "fendas:quebra_jura_arqueiro", kind: "ranged", range: 18, radius: 0, dmg: 6, windup: 0.9, attack: 0.2, recovery: 0.6, cor: "feerico", xp: 15, vida: 24 },
  quebra_jura_enredadeira: { name: "Enredadeira Quebra-Juras", type: "fendas:quebra_jura_enredadeira", kind: "pull", range: 7, radius: 0, dmg: 8, windup: 1.0, attack: 0.4, recovery: 0.7, cor: "natureza", xp: 20, vida: 36 },
  carcereiro_corrente: { name: "Carcereiro das Correntes", type: "fendas:carcereiro_corrente", kind: "pull", range: 6, radius: 0, dmg: 7, windup: 0.8, attack: 0.3, recovery: 0.7, cor: "vento", xp: 16, vida: 28 },
  carcereiro_escudo: { name: "Carcereiro do Portão", type: "fendas:carcereiro_escudo", kind: "melee", range: 3.5, radius: 0, dmg: 8, windup: 0.9, attack: 0.35, recovery: 0.9, cor: "vento", xp: 22, vida: 52 },
  carcereiro_diretor: { name: "Diretor da Prisão", type: "fendas:carcereiro_diretor", kind: "melee", range: 4.5, radius: 0, dmg: 11, windup: 1.1, attack: 0.4, recovery: 0.8, cor: "vento", xp: 34, vida: 64 },
  oco_sentinela: { name: "Sentinela Oca", type: "fendas:oco_sentinela", kind: "melee", range: 3, radius: 0, dmg: 6, windup: 0.7, attack: 0.3, recovery: 0.7, cor: "fogo", xp: 13, vida: 26 },
  oco_colosso: { name: "Colosso Oco", type: "fendas:oco_colosso", kind: "aoe", range: 4.5, radius: 4, dmg: 14, windup: 1.2, attack: 0.4, recovery: 1.0, cor: "fogo", xp: 40, vida: 90 },
  oco_rastejante: { name: "Rastejante Oco", type: "fendas:oco_rastejante", kind: "melee", range: 3, radius: 0, dmg: 6, windup: 0.6, attack: 0.3, recovery: 0.8, cor: "fogo", xp: 12, vida: 20 },
};
