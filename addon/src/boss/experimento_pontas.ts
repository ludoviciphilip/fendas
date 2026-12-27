/**
 * Medidas tiradas do modelo do Experimento (art/blockbench/experimento). Mudou o corpo? É só aqui: os efeitos saem destas
 * pontas, e o alcance do corpo a corpo acompanha o que está desenhado.
 */
import { Vector3 } from "@minecraft/server";

export type Clipe = "golpe1" | "golpe2" | "solta" | "area" | "salto" | "jorra";

/** tick do impacto contado do começo do clipe (0,6 s; 0,85 s; 0,3 s; 1,2 s; 1,1 s) */
export const IMPACTO = { golpe1: 12, golpe2: 17, solta: 6, area: 24, salto: 22 } as const;
/** o salto sai do chão 0,4 s depois de o clipe começar */
export const SAI_DO_CHAO = 8;

/** no instante do impacto: [blocos à frente, altura, para a direita dele] */
export const PONTAS: Record<Clipe, [number, number, number]> = {
  golpe1: [0.74, 0, 0.45], // pé direito
  golpe2: [2.15, 0.12, 0.19], // ponta da mangueira
  solta: [0.97, 1.49, 0], // boca do tanque
  area: [0.75, 1.27, 0],
  salto: [0.33, 0, 0], // os pés, na queda
  jorra: [0.91, 1.26, 0], // boca, inclinado
};
/** onde o que ele despeja bate no chão */
export const QUEDA_DO_JATO = 1.39;

/** quanto o golpe alcança além da ponta desenhada: o corpo do alvo */
const FOLGA = 0.75;
export const ALCANCE = {
  /** em volta do pé que pisa (o pé tem uns 1,3 bloco) */
  pisada: FOLGA + 0.65,
  /** a partir do centro dele */
  mangueira: Math.round((Math.hypot(PONTAS.golpe2[0], PONTAS.golpe2[2]) + FOLGA) * 10) / 10,
};

/** a ponta no mundo, para quem está em `o` virado para `d` (no plano) */
export function pontaEm(o: Vector3, d: Vector3, clipe: Clipe): Vector3 {
  const [f, h, r] = PONTAS[clipe];
  return { x: o.x + d.x * f - d.z * r, y: o.y + h, z: o.z + d.z * f + d.x * r };
}
