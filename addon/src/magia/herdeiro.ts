/** Quem recebe a maldição de um inimigo que morreu. Preenchido por realm/armaduras_magia.ts (Bruxa do Pântano). */
import type { Entity, Player, Vector3 } from "@minecraft/server";
export const herdeiro: { f?: (dono: Player, morto: string, onde: Vector3) => Entity | undefined } = {};
