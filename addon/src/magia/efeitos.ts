/** Ajuda para os efeitos em entidade das magias: apontar, ligar dois pontos, seguir alguém e tirar antes da hora. */
import { Dimension, Entity, Player, Vector3, system } from "@minecraft/server";
import { Vfx, apaga, vfx } from "../core/vfx";
import { basisFromYaw } from "../core/util";

const FRENTE: Vector3 = { x: 0, y: 0, z: 1 };
export const yawDe = (d: Vector3) => (Math.atan2(-d.x, d.z) * 180) / Math.PI;
export const inclina = (d: Vector3) => (-Math.atan2(d.y, Math.hypot(d.x, d.z)) * 180) / Math.PI;

export const solto = (dim: Dimension, qual: Vfx, pos: Vector3, tam?: number, dir: Vector3 = FRENTE) => vfx(dim, qual, pos, dir, { tam });
export const tira = apaga;
function ajusta(e: Entity, dir: Vector3, longe: number) {
  try {
    e.setProperty("fendas:inclina", inclina(dir));
    e.setProperty("fendas:longe", Math.max(0, Math.min(64, longe)));
  } catch {} // efeito sem direção (não é `longo`)
}
/** deitado na direção `dir`; `longe` = blocos que percorre (projétil) ou comprimento (ligação) */
export function aponta(dim: Dimension, qual: Vfx, de: Vector3, dir: Vector3, longe = 64): Entity | undefined {
  const e = vfx(dim, qual, de, dir);
  if (e) ajusta(e, dir, longe);
  return e;
}
export function liga(dim: Dimension, qual: Vfx, de: Vector3, ate: Vector3): Entity | undefined {
  const d = { x: ate.x - de.x, y: ate.y - de.y, z: ate.z - de.z };
  return aponta(dim, qual, de, d, Math.hypot(d.x, d.y, d.z));
}
export function move(e: Entity | undefined, pos: Vector3, dir?: Vector3, longe = 64) {
  if (!e?.isValid) return;
  try {
    e.teleport(pos, dir ? { rotation: { x: 0, y: yawDe(dir) } } : undefined);
    if (dir) ajusta(e, dir, longe);
  } catch {} // destino fora do mundo carregado
}
/** leva o efeito junto de `onde` a cada tick; devolve quem o tira (também sai sozinho depois de `ticks`). `vira` = guinada a copiar */
export function segue(e: Entity | undefined, onde: () => Vector3 | undefined, ticks: number, vira?: () => number): () => void {
  if (!e) return () => {};
  let t = 0;
  let id: number | undefined = undefined;
  const fim = () => {
    if (id === undefined) return;
    system.clearRun(id);
    id = undefined;
    tira(e);
  };
  id = system.runInterval(() => {
    let q: Vector3 | undefined;
    try {
      q = onde();
    } catch {
      q = undefined; // o alvo saiu do mundo
    }
    if (!q || !e.isValid || ++t > ticks) return fim();
    if (!vira) return move(e, q);
    try {
      e.teleport(q, { rotation: { x: 0, y: vira() } });
    } catch {} // destino fora do mundo carregado
  }, 1);
  return fim;
}
/** onde fica a mão que conjura: baixo e à direita, para não tampar a mira em primeira pessoa */
export function maoDe(p: Player): Vector3 {
  const { fwd, right } = basisFromYaw(p.getRotation().y);
  const l = p.location;
  return { x: l.x + right.x * 0.4 + fwd.x * 0.8, y: l.y + 1.12, z: l.z + right.z * 0.4 + fwd.z * 0.8 };
}
