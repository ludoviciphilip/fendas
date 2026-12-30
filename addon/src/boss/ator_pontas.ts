/**
 * Medidas do corpo do Último Ator: clipes, impactos e de onde sai cada golpe. TUDO que depende do modelo mora aqui.
 * Medidas do art/blockbench/ator (build_ator.py). Se a arte retocar uma pose, é só aqui que se mexe. Os tempos vêm do
 * contrato e não mudam.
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

/** [blocos à frente, altura, para a direita dele] no instante em que se usa; do pé dele, já com o que o clipe anda */
export const PONTAS = {
  /** ponta da lâmina erguida no preparo da finta: onde o brilho estala */
  erguida: [0.17, 4.7, 0.83],
  /** boca no impacto do grito */
  boca: [0.56, 2.17, 0],
  cintura: [0.35, 1.3, -0.2],
  /** a mão esquerda no instante em que as máscaras saem (0,50 s) */
  mao_e: [1.0, 2.34, -0.2],
  mangas: [0.3, 2.25, 1.0],
  rosto: [0.3, 2.3, -0.3],
  alto: [0, 3.2, 0],
} as const satisfies Record<string, readonly [number, number, number]>;
export type Ponta = keyof typeof PONTAS;

/** até onde a lâmina desenhada chega, em blocos a partir do pé dele, na varrida de cada corte */
export const LAMINA = { duplo: 2.4, finta: 2.25, estocada: 3.2, resposta: 2.5, arrasto: 2.5, tres: 2.4 };
/** altura do rastro de cada corte (a da lâmina no impacto, sem passar muito da cabeça de quem leva) */
export const ALTURA = { duplo: [1.75, 2.4], finta: 1.0, estocada: 1.9, tres: [1.2, 2.5, 0.6] };
/** quanto o próprio clipe leva o corpo para a frente: o script desconta */
export const NO_CLIPE = { estocada: 0.6, mergulho: 0.6 };
/** altura do salto que o script soma (o clipe já sobe 1,5) */
export const SALTO = 1.5;
/** enquanto mira, ele chega até `ate` do alvo, no máximo `passo` blocos por passo do jogo */
export const APROXIMA = { duplo: { ate: 2.1, passo: 0.2 }, finta: { ate: 2.0, passo: 0.12 }, arrasto: { ate: 2.2, passo: 0.28 }, tres: { ate: 2.1, passo: 0.25 } };

/** quanto o golpe alcança além da ponta desenhada: o corpo do alvo */
const FOLGA = 0.75;
const de = (p: keyof typeof LAMINA) => Math.round((LAMINA[p] + FOLGA) * 100) / 100;
export const ALCANCE = {
  duplo: de("duplo"),
  finta: de("finta"),
  /** a partir de onde o avanço do script termina (a ponta já conta o que o clipe anda) */
  estocada: de("estocada"),
  arrasto: de("arrasto"),
  tres: de("tres"),
  resposta: de("resposta"),
  /** magia: não depende do corpo */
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
