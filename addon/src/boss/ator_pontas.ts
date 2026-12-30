/**
 * Medidas do corpo do Último Ator: clipes, impactos e de onde sai cada golpe. TUDO que depende do modelo mora aqui.
 * As PONTAS são ESTIMATIVAS (o modelo estava sendo feito junto): trocar pelas medidas do art/blockbench/ator no encaixe.
 * Os tempos vêm do contrato e não mudam.
 */
import { Vector3 } from "@minecraft/server";

/** valores de fendas:acao (contrato) */
export const ACAO = {
  livre: 0, intro: 1, duplo: 2, finta_prep: 3, finta_corte: 4, estocada: 5, mesura: 6, resposta: 7, arrasto: 8, lagrimas: 9,
  poca: 10, tres: 11, mergulho: 12, arremesso: 13, grito: 14, troca_choro: 15, troca_furia: 16, abalo: 17, morte: 18, hit: 19,
  /** sentado na beira do palco (laço) */
  espera: 20,
} as const;

/** duração dos clipes, em passos do jogo (20 = 1 s) */
export const CLIPE = {
  intro: 80, duplo: 36, finta_prep: 16, finta_corte: 20, estocada: 32, mesura: 20, resposta: 24, arrasto: 40, lagrimas: 40,
  poca: 44, tres: 48, mergulho: 48, arremesso: 30, grito: 40, troca_choro: 60, troca_furia: 60, abalo: 52, morte: 80, hit: 6,
} as const;

/** passo do impacto, contado do começo do clipe */
export const IMPACTO = {
  duplo: [15, 25], finta_corte: 5, estocada: 17, resposta: 8, arrasto: 19, lagrimas: 20, poca: 22,
  tres: [11, 21, 33], mergulho: 29, arremesso: 10, grito: 19, troca: 32,
} as const;

/** ESTIMATIVA: [blocos à frente, altura, para a direita dele], no instante do impacto. Corpo de 3,0 blocos */
export const PONTAS = {
  duplo: [2.5, 1.1, 0.3],
  finta: [2.5, 1.0, 0.2],
  estocada: [2.8, 1.4, 0.2],
  arrasto: [4.6, 0.15, 0],
  tres: [2.6, 1.2, 0],
  /** ponta da lâmina erguida no preparo da finta: onde o brilho estala */
  erguida: [0.2, 3.6, 0.5],
  boca: [0.35, 2.55, 0],
  cintura: [0.35, 1.25, 0.35],
  mangas: [0.6, 2.8, 0.8],
  rosto: [0.35, 2.65, 0],
  alto: [0, 3.2, 0],
} as const satisfies Record<string, readonly [number, number, number]>;
export type Ponta = keyof typeof PONTAS;

/** quanto o golpe alcança além da ponta desenhada: o corpo do alvo */
const FOLGA = 0.75;
const decimo = (n: number) => Math.round(n * 10) / 10;
const de = (p: Ponta) => decimo(Math.hypot(PONTAS[p][0], PONTAS[p][2]) + FOLGA);
export const ALCANCE = {
  duplo: de("duplo"),
  finta: de("finta"),
  /** além do lugar onde o avanço termina */
  estocada: de("estocada"),
  arrasto: de("arrasto"),
  tres: de("tres"),
  /** áreas do contrato e de magia (não dependem do corpo) */
  resposta: 3.5,
  lagrimas: 1.6,
  mergulho: 2.8,
  grito: 8,
};
/** meio ângulo do leque de cada corte, em graus a partir da frente */
export const LEQUE = { duplo: 75, finta: 90, arrasto: 100, tres: 75, grito: 35 };

/** a ponta no mundo, para quem está em `o` virado para `d` (no plano) */
export function pontaEm(o: Vector3, d: Vector3, qual: Ponta): Vector3 {
  const [f, h, r] = PONTAS[qual];
  return { x: o.x + d.x * f - d.z * r, y: o.y + h, z: o.z + d.z * f + d.x * r };
}
