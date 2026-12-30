/**
 * A arena do Último Ator: o anfiteatro (world/anfiteatro.ts e anfiteatro_dados.ts, gerado por art/vilas/anfiteatro.py),
 * traduzido para o que a luta usa. Raio, assento e entrada vêm dos dados gerados.
 */
import { Vector3 } from "@minecraft/server";
import { Sitio, anfiteatros, pontoNoMundo } from "../world/anfiteatro";
import { ANFITEATRO } from "../world/anfiteatro_dados";
import type { Porta } from "./nevoa";

export { acendeMascara, anfiteatros, gancho } from "../world/anfiteatro";
export type { Mascara, Sitio } from "../world/anfiteatro";

/** a figura sentada: o pé dela fica no chão, a beira do assento 0,10 atrás (o assento é meio bloco: beira em dz - 0,5) */
const PES_NO_ASSENTO = 0.6;

/** a arena como a luta a quer */
export interface Arena {
  key: string;
  /** meio do círculo, na altura em que se pisa */
  center: Vector3;
  raio: number;
  /** onde ele espera sentado e de onde se levanta */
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
    center: pontoNoMundo(s, { dx: 0, dy: 0, dz: 0 }),
    raio: A.raio,
    inicio: pontoNoMundo(s, { dx: A.assento.dx, dy: 0, dz: A.assento.dz - PES_NO_ASSENTO }),
    porta: { min, max, eixo: max.x - min.x >= max.z - min.z ? "x" : "z" },
    sitio: s,
  };
}
