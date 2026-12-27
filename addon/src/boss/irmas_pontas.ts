/**
 * Medidas tiradas dos modelos das Três Irmãs (art/blockbench/irma_*). Mudou o braço de alguma? É só aqui: os efeitos
 * saem destas pontas, e o alcance do corpo a corpo cresce junto com elas.
 */
export type Forma = "hag" | "brejo" | "triste" | "maj";
export type Clipe = "golpe1" | "golpe2" | "solta" | "area";
/** tick do impacto contado do começo do clipe (0,6 s; 0,8 s; 0,25 s; 1,1 s) */
export const IMPACTO: Record<Clipe, number> = { golpe1: 12, golpe2: 16, solta: 5, area: 22 };

/** no instante do impacto: [blocos à frente, altura, para a direita dela] */
export const PONTAS: Record<Forma, Record<Clipe, [number, number, number]>> = {
  maj: { golpe1: [0.62, 1.7, 0], golpe2: [0.81, 1.49, 0], solta: [0.95, 1.6, 0], area: [0.43, 1.23, 0.74] },
  triste: { golpe1: [0.78, 0.88, 0], golpe2: [1.04, 0.21, 0], solta: [1.17, 0.95, 0], area: [0, 1.7, 0.66] },
  // ponta dos dedos
  hag: { golpe1: [2.14, 1.15, 0], golpe2: [1.35, 0.5, 0], solta: [1.33, 1.07, 0], area: [0.91, 0.18, 0] },
  brejo: { golpe1: [0.91, 0.48, 0], golpe2: [1.11, 0.38, 0], solta: [1.33, 1.7, 0], area: [0.94, 0.48, 0] },
};
/** formas cujo golpe de área sai das duas mãos, uma de cada lado */
export const DUAS_MAOS: Forma[] = ["maj"];
/** a chama na galhada da majestosa: [à frente, altura, direita] */
export const COROA: [number, number, number] = [0.3, 2.5, 0];
