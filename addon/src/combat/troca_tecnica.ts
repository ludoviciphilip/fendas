/**
 * Arcos e armas de fogo: agachar + usar solta a técnica escolhida. Com técnica própria E Cinza:
 * - em todas, tocar de novo enquanto a escolhida recarrega passa para a outra, se ela estiver pronta;
 * - nas que se seguram (arcos, besta, repetidor), segurar o botão também troca, e a técnica sai ao soltar.
 * As que atiram no clique não avisam que o botão continua apertado (só repetem o uso), e esperar para saber atrasaria a técnica.
 */
import { Player, system, world } from "@minecraft/server";
import { abilitiesFor, castSelected, cycleAbility, selectedFor } from "../classes/abilities";
import { getRT } from "./state";
import { TIROS } from "./tiro_dados";

/** ticks com o botão apertado para valer como troca */
export const SEGURA_TROCA = 8;
const apertado = new Set<string>();
const espera = new Set<string>();
/** último uso agachado: botão segurado nas armas de clique chega como usos seguidos, e só o primeiro conta */
const ultimo = new Map<string, number>();
const REPETE = 5;
const seSegura = (id: string) => id === "minecraft:bow" || !!TIROS[id]?.puxa || !!TIROS[id]?.auto;
/** a escolhida recarrega e outra está pronta: escolhe a pronta */
function passaParaPronta(p: Player): boolean {
  const cd = getRT(p).cd, t = system.currentTick;
  const pronta = (id: string | undefined) => !!id && (cd.get(id) ?? 0) <= t;
  const L = abilitiesFor(p);
  if (pronta(selectedFor(p)?.id) || !L.some((a) => pronta(a.id))) return false;
  for (let i = 0; i < L.length && !pronta(selectedFor(p)?.id); i++) cycleAbility(p);
  return true;
}

export function agachaUsa(p: Player, arma: string) {
  if (espera.has(p.id)) return;
  if (abilitiesFor(p).length < 2) return castSelected(p);
  const antes = ultimo.get(p.id) ?? -999;
  ultimo.set(p.id, system.currentTick);
  if (system.currentTick - antes <= REPETE) return;
  if (passaParaPronta(p)) return;
  if (!seSegura(arma)) return castSelected(p);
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
  world.afterEvents.playerLeave.subscribe((ev) => (apertado.delete(ev.playerId), ultimo.delete(ev.playerId), void espera.delete(ev.playerId)));
}
