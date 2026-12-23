/** Arcos do mod e armas de fogo (0.13.30): só números. Quem dispara é combat/distancia.ts. */
import type { Tipo } from "../realm/afinidades";

export interface Tiro {
  nome: string;
  dano: number;
  st: number;
  postura: number;
  /** ar = arco, g = arma longa, p = pistola: posturas e clipes */
  pf: "ar" | "g" | "p";
  /** arco: ticks até a corda chegar ao fim e velocidade da flecha */
  puxa?: number;
  vel?: number;
  /** fogo */
  alcance?: number;
  municao?: string;
  /** tiros por carga, tiros por unidade de munição, ticks de recarga e entre tiros */
  pente?: number;
  rende?: number;
  recarga?: number;
  ritmo?: number;
  auto?: boolean;
  /** abertura do cone (cosseno); sem ela, é um tiro reto */
  cone?: number;
  atravessa?: boolean;
  tipo?: Tipo;
}
const BALA = "fendas:bala_chumbo";
export const TIROS: Record<string, Tiro> = {
  "fendas:arco_curto": { nome: "Arco Curto", pf: "ar", dano: 5, st: 7, postura: 6, puxa: 10, vel: 2.4 },
  "fendas:arco_longo": { nome: "Arco Longo", pf: "ar", dano: 14, st: 16, postura: 22, puxa: 30, vel: 3 },
  "fendas:asa_osso": { nome: "Asa e Osso", pf: "ar", dano: 11, st: 11, postura: 14, puxa: 18, vel: 2.9 },
  "fendas:orgao": { nome: "Órgão da Catedral", pf: "g", dano: 7, st: 8, postura: 12, alcance: 36, municao: BALA, pente: 5, rende: 1, recarga: 44, ritmo: 11, atravessa: true, tipo: "sagrado" },
  "fendas:mosquete": { nome: "Mosquete", pf: "g", dano: 19, st: 14, postura: 30, alcance: 40, municao: BALA, pente: 1, rende: 1, recarga: 44, ritmo: 12 },
  "fendas:bacamarte": { nome: "Bacamarte", pf: "g", dano: 22, st: 18, postura: 40, alcance: 9, municao: BALA, pente: 1, rende: 0.5, recarga: 44, ritmo: 12, cone: 0.88 },
  "fendas:pistola": { nome: "Pistola de Pederneira", pf: "p", dano: 10, st: 8, postura: 14, alcance: 22, municao: BALA, pente: 1, rende: 1, recarga: 24, ritmo: 10 },
  "fendas:rifle_bobina": { nome: "Rifle de Bobina", pf: "g", dano: 10, st: 13, postura: 18, alcance: 44, municao: "fendas:celula_raio", pente: 3, rende: 1, recarga: 44, ritmo: 18, atravessa: true, tipo: "tempestade" },
  "fendas:repetidor": { nome: "Repetidor a Vapor", pf: "g", dano: 2, st: 2.6, postura: 3, alcance: 24, municao: BALA, pente: 24, rende: 4, recarga: 44, ritmo: 4, auto: true },
};
/** dano das flechas do mod, por id da flecha: combat.ts troca o dano do jogo por este */
export const danoFlecha = new Map<string, number>();
/** quem está com a corda puxada ou mirando: weaponfx.ts escolhe a postura por aqui */
export const mirando = new Map<string, number>();
/** Mão Ligeira: tiros mais fortes até este tick */
export const maoQuente = new Map<string, number>();
