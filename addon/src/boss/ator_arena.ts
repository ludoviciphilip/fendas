/**
 * A arena do Último Ator (anfiteatro). PARTE DE CIMA = MÓDULO FALSO, com a assinatura do contrato. Na junção com a arena,
 * apagar do começo até "FIM DO FALSO" e pôr no lugar:
 *   import { ANFITEATRO } from "../world/anfiteatro_dados";
 *   import { Sitio, acendeMascara, anfiteatros, pontoNoMundo } from "../world/anfiteatro";
 *   export { ANFITEATRO, acendeMascara, anfiteatros, pontoNoMundo };
 *   export type { Sitio };
 * e conferir `arenaDe` (supõe pontos locais {dx, dy, dz}, centro do círculo em dx = dz = 0 e `chefe` na altura dos pés).
 */
import { Vector3 } from "@minecraft/server";
import type { Porta } from "./nevoa";

export interface Sitio {
  key: string;
  center: Vector3;
}
export interface Ponto {
  dx: number;
  dy: number;
  dz: number;
}
export type Mascara = "riso" | "choro" | "furia";

export const ANFITEATRO = {
  raio: 14,
  /** beira do palco, ao fundo */
  chefe: { dx: 0, dy: 0, dz: 10 } as Ponto,
  entrada: { de: { dx: -2, dy: 0, dz: -15 } as Ponto, ate: { dx: 2, dy: 4, dz: -15 } as Ponto },
  mascaras: { riso: [] as Ponto[], choro: [] as Ponto[], furia: [] as Ponto[] },
  bau: { dx: 6, dy: 0, dz: 12 } as Ponto,
  luzes: [] as Ponto[],
};
/** sítios falsos (teste) */
export const falsos: Sitio[] = [];
export const anfiteatros = (): Sitio[] => [...falsos];
export const pontoNoMundo = (s: Sitio, p: Ponto): Vector3 => ({ x: s.center.x + p.dx, y: s.center.y + p.dy, z: s.center.z + p.dz });
/** o que o falso "acendeu", por sítio, para o teste */
export const acesa = new Map<string, Mascara | undefined>();
export function acendeMascara(s: Sitio, qual: Mascara | undefined): void {
  acesa.set(s.key, qual);
}
// ------------------------------------------------------------------ FIM DO FALSO

/** a arena como a luta a quer */
export interface Arena {
  key: string;
  /** meio do círculo, na altura em que se pisa */
  center: Vector3;
  raio: number;
  /** onde ele começa */
  inicio: Vector3;
  porta?: Porta;
  sitio?: Sitio;
}
export function arenaDe(s: Sitio): Arena {
  const A = ANFITEATRO;
  const a = pontoNoMundo(s, A.entrada.de),
    b = pontoNoMundo(s, A.entrada.ate);
  const min = { x: Math.floor(Math.min(a.x, b.x)), y: Math.floor(Math.min(a.y, b.y)), z: Math.floor(Math.min(a.z, b.z)) };
  const max = { x: Math.floor(Math.max(a.x, b.x)), y: Math.floor(Math.max(a.y, b.y)), z: Math.floor(Math.max(a.z, b.z)) };
  return {
    key: s.key,
    center: pontoNoMundo(s, { dx: 0, dy: A.chefe.dy, dz: 0 }),
    raio: A.raio,
    inicio: pontoNoMundo(s, A.chefe),
    porta: { min, max, eixo: max.x - min.x >= max.z - min.z ? "x" : "z" },
    sitio: s,
  };
}
