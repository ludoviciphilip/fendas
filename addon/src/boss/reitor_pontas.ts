/**
 * Medidas do modelo do Reitor (art/blockbench/reitor): tempos de impacto dos clipes e de onde cada efeito sai. Mudou o
 * corpo? É só aqui: o alcance do corpo a corpo acompanha o que está desenhado.
 */
import { Vector3 } from "@minecraft/server";

export type Ponta = "golpe1" | "golpe2" | "base" | "beira" | "aponta" | "solta" | "maoD" | "maoE" | "coroa";

/** passo do jogo do impacto, contado do começo do clipe (0,6 s; 0,9 s; 0,5 s; 0,3 s; 1,2 s; entra 0,6 s, sai 1,2 s) */
export const IMPACTO = { golpe1: 12, golpe2: 18, aponta: 10, solta: 6, area: 24, entra: 12, sai: 24 } as const;

/** largura do trono: 24 px */
const TRONO = 1.5;
const BASE: [number, number, number] = [0.19, 0.21, 0];
/** no instante do impacto: [blocos à frente, altura, para a direita dele] */
export const PONTAS: Record<Ponta, [number, number, number]> = {
  golpe1: [2.06, 0.12, 0.27], // ponta da raiz da direita
  golpe2: [2.23, 0.21, 0.96], // ponta da raiz quando o trono bate
  base: BASE,
  beira: [BASE[0] + TRONO / 2, BASE[1], 0], // frente do trono
  aponta: [1.44, 2.61, 0.2], // ponta do dedo
  solta: [1.42, 2.36, 0.16], // mão estendida
  maoD: [0.67, 1.09, 0.74], // no impacto de "area" as mãos estão baixas, batendo no trono
  maoE: [0.67, 1.1, -0.73],
  coroa: [0.32, 3.77, 0], // vela mais alta
};

/** quanto o golpe alcança além da ponta desenhada: o corpo do alvo */
const FOLGA = 0.75;
const decimo = (n: number) => Math.round(n * 10) / 10;
export const ALCANCE = {
  /** raio do arco da raiz, a partir do centro dele */
  reguada: decimo(Math.hypot(PONTAS.golpe1[0], PONTAS.golpe1[2]) + FOLGA),
  /** em volta da base do trono, até a ponta da raiz que bate junto */
  batida: decimo(Math.hypot(PONTAS.golpe2[0] - BASE[0], PONTAS.golpe2[2] - BASE[2]) + FOLGA),
  /** raízes em volta do trono */
  coroa: 5,
};
/** o arco da raiz, em graus a partir da frente (+ = direita dele): sai da direita e cruza para a esquerda */
export const ARCO = { de: 100, ate: -60 };

/** a ponta no mundo, para quem está em `o` virado para `d` (no plano) */
export function pontaEm(o: Vector3, d: Vector3, qual: Ponta): Vector3 {
  const [f, h, r] = PONTAS[qual];
  return { x: o.x + d.x * f - d.z * r, y: o.y + h, z: o.z + d.z * f + d.x * r };
}
