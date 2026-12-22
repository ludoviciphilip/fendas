// GERADO por scripts/gen_dissidentes.py: não editar à mão.
export interface Dissidente { name: string; type: string; kind: "melee" | "ranged" | "aoe" | "pull"; range: number; radius: number; dmg: number; windup: number; attack: number; recovery: number; cor: "sombra" | "sangue" | "feerico" | "natureza" | "vento" | "fogo"; xp: number; vida: number }
/** só os que já têm modelo; tempos em segundos */
export const DISSIDENTES: Record<string, Dissidente> = {
  desbotado_lamina: { name: "Desbotado da Lâmina", type: "fendas:desbotado_lamina", kind: "melee", range: 3, radius: 0, dmg: 5, windup: 0.5, attack: 0.25, recovery: 0.6, cor: "sombra", xp: 12, vida: 20 },
  desbotado_lanceiro: { name: "Desbotado Lanceiro", type: "fendas:desbotado_lanceiro", kind: "melee", range: 4.5, radius: 0, dmg: 7, windup: 0.8, attack: 0.3, recovery: 0.7, cor: "sombra", xp: 14, vida: 26 },
  desbotado_pranteadora: { name: "Pranteadora Desbotada", type: "fendas:desbotado_pranteadora", kind: "ranged", range: 16, radius: 0, dmg: 6, windup: 1.0, attack: 0.3, recovery: 0.6, cor: "sombra", xp: 16, vida: 22 },
  sem_volta_fera: { name: "Fera Sem-Volta", type: "fendas:sem_volta_fera", kind: "melee", range: 3, radius: 0, dmg: 6, windup: 0.5, attack: 0.25, recovery: 0.6, cor: "sangue", xp: 13, vida: 24 },
  sem_volta_chifrudo: { name: "Chifrudo Sem-Volta", type: "fendas:sem_volta_chifrudo", kind: "aoe", range: 4, radius: 3.5, dmg: 12, windup: 1.0, attack: 0.4, recovery: 0.9, cor: "sangue", xp: 32, vida: 72 },
  sem_volta_espreitador: { name: "Espreitador Sem-Volta", type: "fendas:sem_volta_espreitador", kind: "melee", range: 3, radius: 0, dmg: 6, windup: 0.4, attack: 0.2, recovery: 0.7, cor: "sangue", xp: 13, vida: 22 },
};
