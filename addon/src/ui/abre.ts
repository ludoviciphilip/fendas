/**
 * Passagem única de todo formulário do Fendas. O cliente leva uns instantes para fechar a janela em que se clicou; outra que
 * chega no meio disso às vezes abre vazia: a HUD some, o mouse aparece e só o ESC resolve (visto com a Taboa, 28/12, com o
 * servidor na mesma máquina, onde a resposta chega na hora). Por isso, a seguinte espera a anterior terminar de sair.
 * Teste: fendas:simconversas
 */
import { Player, system, world } from "@minecraft/server";

/** ticks entre a resposta de uma janela e a abertura da seguinte */
export const PAUSA = 5;
const fechouEm = new Map<string, number>();
world.afterEvents.playerLeave.subscribe((ev) => void fechouEm.delete(ev.playerId));

export async function abreForm<R>(p: Player, f: { show(p: any): Promise<R> }): Promise<R> {
  const id = p.id; // depois da espera o jogador pode ter saído
  const falta = (fechouEm.get(id) ?? -PAUSA) + PAUSA - system.currentTick;
  if (falta > 0) await system.waitTicks(falta);
  try {
    return await f.show(p);
  } finally {
    fechouEm.set(id, system.currentTick);
  }
}
