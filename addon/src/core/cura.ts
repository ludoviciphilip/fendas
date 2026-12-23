/** cura de habilidade, com ganchos (o conjunto da Catedral divide as curas com o grupo) */
import { Entity } from "@minecraft/server";
export const aoCurar: ((e: Entity, quanto: number) => void)[] = [];
export function cura(e: Entity, quanto: number) {
  const h = e.getComponent("minecraft:health");
  if (!h) return;
  h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + quanto));
  for (const f of aoCurar) f(e, quanto);
}
