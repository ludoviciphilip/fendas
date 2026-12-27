/**
 * O que o Livro Faminto, as Sementes Travessas e a Sombra Desobediente dividem: quem vale como alvo, o golpe sem
 * empurrão e a limpeza quando o dono morre, sai ou troca de dimensão. Reinício do servidor: seguidores.ts varre.
 */
import { Entity, Player, Vector3, system, world } from "@minecraft/server";
import { podeFerir } from "../combat/pvp";
import { alive, isEnemy, living } from "../core/util";

/** sozinhas, só monstro; jogador entra pela regra do PvP */
export const inimigoDe = (p: Player, e: Entity) => (e.typeId === "minecraft:player" ? podeFerir(p, e) : isEnemy(e));
export const plano = (a: Vector3, b: Vector3) => Math.hypot(a.x - b.x, a.z - b.z);
export const vivoPerto = (p: Player, e: Entity | undefined, max: number): e is Entity =>
  !!e && alive(e) && living(e) && e.dimension.id === p.dimension.id && !e.hasTag("fendas_engolido") && plano(e.location, p.location) <= max;
export const yawPara = (de: Vector3, q: Vector3) => (Math.atan2(-(q.x - de.x), q.z - de.z) * 180) / Math.PI;
export function vira(e: Entity, q: Vector3) {
  try {
    e.setRotation({ x: 0, y: yawPara(e.location, q) });
  } catch {}
}
/** nenhum golpe daqui empurra: para na hora e no instante seguinte */
export function firma(e: Entity) {
  const para = () => void (alive(e) && e.clearVelocity());
  para();
  system.run(para);
}
export function poeProp(e: Entity, nome: string, v: number) {
  try {
    if (e.isValid && e.getProperty(nome) !== v) e.setProperty(nome, v);
  } catch {}
}
/** o dono morreu, saiu ou mudou de dimensão */
export function aoPerderDono(encerra: (dono: string) => void) {
  world.afterEvents.worldLoad.subscribe(() =>
    system.run(() => {
      world.afterEvents.entityDie.subscribe((ev) => {
        if (ev.deadEntity.typeId === "minecraft:player") encerra(ev.deadEntity.id);
      });
      world.afterEvents.playerDimensionChange.subscribe((ev) => encerra(ev.player.id));
      world.afterEvents.playerLeave.subscribe((ev) => encerra(ev.playerId));
    }),
  );
}
