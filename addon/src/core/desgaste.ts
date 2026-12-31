/**
 * Arma especial ou única não some ao gastar: nos dois últimos pontos de durabilidade ela para de funcionar até ser consertada,
 * como os escudos especiais (combat/guarda.ts). Arma comum continua quebrando.
 */
import { EquipmentSlot, ItemStack, Player, system, world } from "@minecraft/server";
import { UNICAS } from "../build/scaling";
import { marcasDe } from "./marcas";

/** o desgaste do próprio jogo pode vir de 2 em 2 (bloco quebrado com espada): essa folga nunca se gasta */
export const RESERVA = 2;
export function eUnica(it: ItemStack): boolean {
  if (UNICAS.has(it.typeId)) return true;
  return /fendas:(lamina|arco|asa)\b/.test(marcasDe(it));
}
export function estaGasta(it: ItemStack | undefined): boolean {
  if (!it) return false;
  try {
    const d = it.getComponent("minecraft:durability");
    return !!d && d.damage >= d.maxDurability - RESERVA && eUnica(it);
  } catch {
    return false;
  }
}
export const armaGasta = (p: Player) => estaGasta(p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand));
/** pode ser chamada de dentro de um beforeEvent */
export function avisaGasta(p: Player) {
  system.run(() => {
    if (p.isValid) p.onScreenDisplay.setActionBar("§eSua arma precisa de conserto para voltar a funcionar.");
  });
}

// o desgaste do próprio jogo (quebrar bloco, soltar o arco do jogo) não pode levar o que sobra
const trava = (ev: { cancel: boolean }, p: Player) => {
  if (!armaGasta(p)) return;
  ev.cancel = true;
  avisaGasta(p);
};
world.beforeEvents.playerBreakBlock.subscribe((ev) => trava(ev, ev.player));
world.beforeEvents.itemUse.subscribe((ev) => {
  if (ev.itemStack?.typeId === "minecraft:bow") trava(ev, ev.source);
});
