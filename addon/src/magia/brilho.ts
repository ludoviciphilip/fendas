/**
 * `fendas:conjura` (client_sync): liga o comportamento de conjuração do cajado ou selo na mão (attachables).
 * Só visual. Apaga sozinha no fim do prazo, na morte, na saída, ao trocar de dimensão ou o que está nas mãos.
 */
import { EquipmentSlot, Player, system, world } from "@minecraft/server";

export const PROP = "fendas:conjura";
interface Aceso {
  p: Player;
  ate: number;
  chave: string;
}
const acesos = new Map<string, Aceso>();

function chave(p: Player): string {
  const eq = p.getComponent("minecraft:equippable");
  return [p.dimension.id, p.selectedSlotIndex, eq?.getEquipment(EquipmentSlot.Mainhand)?.typeId, eq?.getEquipment(EquipmentSlot.Offhand)?.typeId].join("|");
}
function grava(p: Player, v: boolean) {
  try {
    if (p.isValid) p.setProperty(PROP, v);
  } catch {}
}

/** acende por `ticks` (Infinity = até `apaga`); nunca encurta um prazo em curso */
export function brilha(p: Player, ticks: number) {
  if (!p.isValid) return;
  const ate = system.currentTick + ticks;
  acesos.set(p.id, { p, ate: Math.max(ate, acesos.get(p.id)?.ate ?? 0), chave: chave(p) });
  grava(p, true);
}
export function apaga(p: Player) {
  acesos.delete(p.id);
  grava(p, false);
}

export function startBrilho() {
  system.runInterval(() => {
    for (const [id, a] of acesos) {
      let fim = !a.p.isValid || system.currentTick >= a.ate;
      try {
        fim ||= chave(a.p) !== a.chave || (a.p.getComponent("minecraft:health")?.currentValue ?? 1) <= 0;
      } catch {
        fim = true;
      }
      if (!fim) continue;
      acesos.delete(id);
      grava(a.p, false);
    }
  }, 1);
  // a propriedade fica salva no jogador: quem saiu (ou o servidor caiu) no meio de uma magia volta apagado
  world.afterEvents.playerSpawn.subscribe((ev) => apaga(ev.player));
}
