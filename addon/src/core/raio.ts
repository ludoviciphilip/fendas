/**
 * Raio de bloco com o alcance em blocos de distância reta. O maxDistance do jogo conta blocos atravessados: na diagonal ele
 * desiste antes e diz "livre" com pedra na frente (medido no servidor, docs/COMBATE_016.md). Aqui o limite do jogo é folgado
 * e a distância até a face é conferida. Só importa tipos: qualquer módulo pode usar.
 */
import type { Block, BlockRaycastOptions, Dimension, Direction, Vector3 } from "@minecraft/server";

export interface AcertoBloco {
  block: Block;
  face: Direction;
  faceLocation: Vector3;
  /** onde o raio encostou, em coordenadas do mundo */
  ponto: Vector3;
  /** de `de` até `ponto` */
  dist: number;
}

/**
 * O primeiro bloco em `dir` (não precisa vir normalizada) a até `max` blocos de `de`. Direção nula ou alcance nulo: nada.
 * Com `de` dentro do próprio bloco acertado, ele vale mesmo que a face informada passe de `max`.
 * Não engole exceção (pedaço do mundo descarregado): quem chama decide.
 */
export function raioBloco(dim: Dimension, de: Vector3, dir: Vector3, max: number, opts?: BlockRaycastOptions): AcertoBloco | undefined {
  const n = Math.hypot(dir.x, dir.y, dir.z);
  if (!(n > 1e-6) || !(max > 0)) return undefined;
  const u = { x: dir.x / n, y: dir.y / n, z: dir.z / n };
  const h = dim.getBlockFromRay(de, u, { ...opts, maxDistance: Math.ceil(max * (Math.abs(u.x) + Math.abs(u.y) + Math.abs(u.z))) + 3 });
  if (!h) return undefined;
  const b = h.block.location, f = h.faceLocation;
  const ponto = { x: b.x + f.x, y: b.y + f.y, z: b.z + f.z };
  const dist = Math.hypot(ponto.x - de.x, ponto.y - de.y, ponto.z - de.z);
  if (dist > max && !(Math.floor(de.x) === b.x && Math.floor(de.y) === b.y && Math.floor(de.z) === b.z)) return undefined;
  return { block: h.block, face: h.face, faceLocation: f, ponto, dist };
}
