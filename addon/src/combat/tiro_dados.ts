/** Arcos do mod e armas de fogo (0.13.30; regras e armas novas na 0.16.9): só números. Quem dispara é combat/distancia.ts. */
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
  /** arco que segura cheio sem cansar e não tem o bônus de soltar no ponto */
  firme?: boolean;
  /** fogo */
  alcance?: number;
  /** sem munição, a arma só precisa do tempo de recarga (o arpão volta) */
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
  /** jeito próprio de atirar: tambor (descarrega agachado), arpão, morteiro */
  modo?: "tambor" | "arpao" | "morteiro";
  /** virotes da besta: projétil fino, sem pólvora */
  virote?: boolean;
  tipo?: Tipo;
}
const BALA = "fendas:bala_chumbo";
export const TIROS: Record<string, Tiro> = {
  "fendas:arco_curto": { nome: "Arco Curto", pf: "ar", dano: 5, st: 7, postura: 6, puxa: 10, vel: 2.4 },
  "fendas:arco_longo": { nome: "Arco Longo", pf: "ar", dano: 12, st: 16, postura: 22, puxa: 30, vel: 3 },
  "fendas:asa_osso": { nome: "Asa e Osso", pf: "ar", dano: 9, st: 11, postura: 14, puxa: 18, vel: 2.9 },
  "fendas:arco_roldanas": { nome: "Arco de Roldanas", pf: "ar", dano: 16, st: 16, postura: 22, puxa: 36, vel: 3.2, firme: true },
  "fendas:orgao": { nome: "Órgão da Catedral", pf: "g", dano: 7, st: 8, postura: 12, alcance: 36, municao: BALA, pente: 5, rende: 1, recarga: 44, ritmo: 11, atravessa: true, tipo: "sagrado" },
  "fendas:mosquete": { nome: "Mosquete", pf: "g", dano: 19, st: 14, postura: 30, alcance: 40, municao: BALA, pente: 1, rende: 1, recarga: 44, ritmo: 12 },
  "fendas:bacamarte": { nome: "Bacamarte", pf: "g", dano: 22, st: 18, postura: 40, alcance: 9, municao: BALA, pente: 1, rende: 0.5, recarga: 44, ritmo: 12, cone: 0.88 },
  "fendas:pistola": { nome: "Pistola de Pederneira", pf: "p", dano: 10, st: 8, postura: 14, alcance: 22, municao: BALA, pente: 1, rende: 1, recarga: 24, ritmo: 10 },
  "fendas:rifle_bobina": { nome: "Rifle de Bobina", pf: "g", dano: 10, st: 13, postura: 18, alcance: 44, municao: "fendas:celula_raio", pente: 3, rende: 1, recarga: 44, ritmo: 18, atravessa: true, tipo: "tempestade" },
  "fendas:repetidor": { nome: "Repetidor a Vapor", pf: "g", dano: 2, st: 2.6, postura: 3, alcance: 24, municao: BALA, pente: 24, rende: 4, recarga: 44, ritmo: 4, auto: true },
  "fendas:besta_manivela": { nome: "Besta de Manivela", pf: "g", dano: 5, st: 4, postura: 4, alcance: 28, municao: "minecraft:arrow", pente: 6, rende: 1, recarga: 50, ritmo: 7, auto: true, virote: true },
  "fendas:revolver_engrenagens": { nome: "Revólver de Engrenagens", pf: "p", dano: 6, st: 5, postura: 7, alcance: 20, municao: BALA, pente: 6, rende: 1, recarga: 60, ritmo: 10, modo: "tambor" },
  "fendas:arpao_vapor": { nome: "Arpão a Vapor", pf: "g", dano: 12, st: 18, postura: 14, alcance: 18, pente: 1, recarga: 120, ritmo: 12, modo: "arpao" },
  "fendas:morteiro_mao": { nome: "Morteiro de Mão", pf: "g", dano: 14, st: 22, postura: 16, alcance: 22, municao: BALA, pente: 1, rende: 0.5, recarga: 70, ritmo: 14, modo: "morteiro" },
};
/** atira no clique (tudo que não é arco) */
export const ehFogo = (id: string) => !!TIROS[id] && !TIROS[id].puxa;

/** soltar no ponto: a janela começa quando a corda chega ao fim; o primeiro aviso vem `aviso` ticks antes */
export const PONTO = { dura: 7, aviso: 5, dano: 1.3, postura: 1.5 };
/** quem segura um arco (menos o de roldanas) cheio, passada a janela, perde isto de stamina por tick, sem chegar a zero */
export const CANSA_CHEIO = 0.2;
/**
 * Recarga com ritmo: a janela abre em `inicio` (fração da recarga) e dura `dura` ticks. Acertou: sobra só `resta` do que
 * faltava. Errou: `atraso` da recarga a mais (no mínimo `atrasoMin`). Clique nos primeiros `carencia` ticks, ou a menos de
 * `solto` ticks do clique anterior (botão segurado repetindo), não conta.
 */
export const RITMO_RECARGA = { inicio: 0.5, dura: 7, aviso: 5, resta: 0.35, atraso: 0.2, atrasoMin: 6, carencia: 5, solto: 6 };
/** tiro na cabeça; `forte` vale em chefe, mini-chefe, elite e jogador */
export const CABECA_MULT = { dano: 1.4, postura: 1.5, forteDano: 1.2, fortePostura: 1.2 };
/** soltar no ponto E acertar a cabeça não multiplicam livres: o dano somado para aqui (senão o arco passava o corpo a corpo) */
export const TETO_BONUS = 1.6;
/** parte da postura que um tiro tira de chefe e mini-chefe: de longe não se quebra chefe fácil */
export const POSTURA_TIRO_CHEFE = 0.5;
/** tambor de uma vez: desvio de cada bala em graus [lado, altura], parte do custo por bala e a espera depois */
export const TAMBOR = { desvio: [[-5, 1.5], [4, -1.5], [-1.5, 2.5], [6, -0.5], [-3.5, -2], [1.5, 0.5]] as [number, number][], st: 0.75, ritmo: 20 };
/** arpão: velocidade do puxão do jogador (blocos por tick), onde ele para, e o tempo sem dano de queda depois */
export const ARPAO = { puxa: 0.9, para: 2.6, dura: 30, semQueda: 60, altoPesado: 2.6 };
/** morteiro: velocidade, gravidade por tick, pavio depois de cair, raio e quanto o dano cai na borda */
export const MORTEIRO = { vel: 0.9, sobe: 0.18, gravidade: 0.06, pavio: 10, raio: 3, borda: 0.4, vida: 60 };

export type Flecha = "comum" | "fogo" | "gelo" | "fumaca";
export const FLECHAS: Record<string, Flecha> = { "minecraft:arrow": "comum", "fendas:flecha_fogo": "fogo", "fendas:flecha_gelo": "gelo", "fendas:flecha_fumaca": "fumaca" };
export const FLECHA_DANO: Record<Flecha, number> = { comum: 1, fogo: 1, gelo: 0.9, fumaca: 0.5 };
export const FUMACA = { raio: 3, dura: 80 };

/** dano das flechas do mod, por id da flecha: combat.ts troca o dano do jogo por este */
export const danoFlecha = new Map<string, number>();
/** postura da flecha do mod, por id da flecha */
export const posturaFlecha = new Map<string, number>();
/** quem está com a corda puxada ou mirando: weaponfx.ts escolhe a postura por aqui */
export const mirando = new Map<string, number>();
/** Mão Ligeira: tiros mais fortes até este tick */
export const maoQuente = new Map<string, number>();
