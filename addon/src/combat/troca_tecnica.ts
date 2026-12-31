/**
 * Arcos e armas de fogo: agachar + usar solta a técnica escolhida; SEGURAR agachar + usar troca entre a técnica própria e a Cinza.
 * Só há espera quando existe o que trocar, e ela é a do próprio toque: a técnica sai ao soltar o botão.
 */
import { Player, system, world } from "@minecraft/server";
import { abilitiesFor, castSelected, cycleAbility } from "../classes/abilities";

/** ticks com o botão apertado para valer como troca */
export const SEGURA_TROCA = 8;
const apertado = new Set<string>();
const espera = new Set<string>();

export function agachaUsa(p: Player) {
  if (espera.has(p.id)) return;
  if (abilitiesFor(p).length < 2) return castSelected(p);
  espera.add(p.id);
  const id = p.id, t0 = system.currentTick;
  let trocou = false;
  const passo = system.runInterval(() => {
    const segura = apertado.has(id);
    const fim = () => (system.clearRun(passo), void espera.delete(id));
    try {
      if (!p.isValid) return fim();
      // depois da troca, o mesmo aperto não solta nada: espera largar o botão
      if (!segura) {
        fim();
        if (!trocou) castSelected(p);
      } else if (!trocou && system.currentTick - t0 >= SEGURA_TROCA) {
        trocou = true;
        cycleAbility(p);
      } else if (system.currentTick - t0 > 200) fim();
    } catch {
      fim();
    }
  }, 1);
}
export function startTrocaTecnica() {
  world.afterEvents.itemStartUse.subscribe((ev) => void apertado.add(ev.source.id));
  world.afterEvents.itemReleaseUse.subscribe((ev) => void apertado.delete(ev.source.id));
  world.afterEvents.itemStopUse.subscribe((ev) => void apertado.delete(ev.source.id));
  world.afterEvents.playerLeave.subscribe((ev) => (apertado.delete(ev.playerId), void espera.delete(ev.playerId)));
}
