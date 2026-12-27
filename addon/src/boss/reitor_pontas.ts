/**
 * Medidas do Reitor: tempos de impacto dos clipes (contrato do modelo) e de onde cada efeito sai. Mudou o corpo? É só
 * aqui: o alcance do corpo a corpo acompanha a ponta desenhada.
 */
import { Vector3 } from "@minecraft/server";

export type Clipe = "golpe1" | "golpe2" | "aponta" | "solta" | "area" | "coroa";

/** passo do jogo do impacto, contado do começo do clipe (0,6 s; 0,9 s; 0,5 s; 0,3 s; 1,2 s; entra 0,6 s, sai 1,2 s) */
export const IMPACTO = { golpe1: 12, golpe2: 18, aponta: 10, solta: 6, area: 24, entra: 12, sai: 24 } as const;

/** no instante do impacto: [blocos à frente, altura, para a direita dele] */
export const PONTAS: Record<Clipe, [number, number, number]> = {
  golpe1: [2.4, 0.3, 0.9], // ponta da raiz da direita
  golpe2: [1.5, 0.1, 0], // beira do trono que bate
  aponta: [1.2, 2.2, 0.5], // ponta do dedo
  solta: [1.0, 2.0, 0.5], // mão estendida
  area: [0.8, 2.3, 0], // entre as duas mãos
  coroa: [0.1, 3.7, 0], // pavios das velas
};

/** quanto o golpe alcança além da ponta desenhada: o corpo do alvo */
const FOLGA = 0.75;
export const ALCANCE = {
  /** raio do arco da raiz, a partir do centro dele */
  reguada: Math.round((Math.hypot(PONTAS.golpe1[0], PONTAS.golpe1[2]) + FOLGA) * 10) / 10,
  /** em volta de onde o trono bate */
  batida: FOLGA + 2.1,
  /** raízes em volta do trono */
  coroa: 5,
};

/** a ponta no mundo, para quem está em `o` virado para `d` (no plano) */
export function pontaEm(o: Vector3, d: Vector3, clipe: Clipe): Vector3 {
  const [f, h, r] = PONTAS[clipe];
  return { x: o.x + d.x * f - d.z * r, y: o.y + h, z: o.z + d.z * f + d.x * r };
}
