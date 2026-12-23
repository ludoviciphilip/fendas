/** Vida que volta (0.13.47). A regeneração do Minecraft cura pontos fixos, feita para 20 de vida, e fica lenta demais com Vigor alto.
 *  Aqui tudo é porcentagem da vida total: descanso fora de combate, com a barra de comida cheia o bastante, e comida que cura em poucos segundos. */
import { ItemStack, Player, system, world } from "@minecraft/server";
import { getRT } from "../combat/state";
import { health, living, log } from "./util";

/** calma: ticks sem lutar; fome: mínimo na barra (de 20); porSegundo: fração da vida; custo: fração curada por ponto de fome */
export const DESCANSO = { calma: 160, fome: 14, porSegundo: 0.04, custo: 0.2 };
/** porNutricao: fração da vida por ponto de comida (pão 5, carne 8); emLuta: quanto rende em combate; segundos: duração da cura */
export const COMIDA = { porNutricao: 0.05, emLuta: 0.5, segundos: 6 };

/** o jogo se recusa a informar a nutrição de várias comidas dele: valores do Minecraft */
const NUTRE: Record<string, number> = {
  apple: 4, golden_apple: 4, enchanted_golden_apple: 4, bread: 5, porkchop: 3, cooked_porkchop: 8, beef: 3, cooked_beef: 8, chicken: 2, cooked_chicken: 6,
  mutton: 2, muttonraw: 2, cooked_mutton: 6, muttoncooked: 6, rabbit: 3, cooked_rabbit: 5, rabbit_stew: 10, cod: 2, cooked_cod: 5, salmon: 2, cooked_salmon: 6,
  tropical_fish: 1, pufferfish: 1, carrot: 3, golden_carrot: 6, potato: 1, baked_potato: 5, poisonous_potato: 2, beetroot: 1, beetroot_soup: 6, mushroom_stew: 6,
  suspicious_stew: 6, melon_slice: 2, sweet_berries: 2, glow_berries: 2, cookie: 2, pumpkin_pie: 8, honey_bottle: 6, dried_kelp: 1, chorus_fruit: 4, rotten_flesh: 4, spider_eye: 2,
};
export function nutricao(i: ItemStack): number {
  const v = NUTRE[i.typeId.replace("minecraft:", "")];
  if (v !== undefined && i.typeId.startsWith("minecraft:")) return v;
  try {
    return i.getComponent("minecraft:food")?.nutrition ?? 0;
  } catch {
    return 0;
  }
}

const cura = new Map<string, { resta: number; passo: number }>();
const gasto = new Map<string, number>();
const ferido = new Map<string, number>();
const lutando = (p: Player) => system.currentTick - Math.max(getRT(p).lastCombat, ferido.get(p.id) ?? -9999) < DESCANSO.calma;

export function comeu(p: Player, nutricao: number) {
  const total = Math.min(1, nutricao * COMIDA.porNutricao) * (lutando(p) ? COMIDA.emLuta : 1);
  const resta = Math.min(1, (cura.get(p.id)?.resta ?? 0) + total);
  if (resta > 0) cura.set(p.id, { resta, passo: resta / COMIDA.segundos / 2 });
}

/** duas vezes por segundo */
function pulsa(p: Player) {
  const h = health(p);
  if (!h || !living(p)) return void cura.delete(p.id);
  const falta = h.effectiveMax - h.currentValue;
  const c = cura.get(p.id);
  let f = 0;
  if (c) {
    f = Math.min(c.passo, c.resta);
    c.resta -= f;
    if (c.resta <= 0.0001) cura.delete(p.id);
  }
  if (falta <= 0) return;
  const fome = p.getComponent("minecraft:player.hunger");
  if (fome && fome.currentValue >= DESCANSO.fome && !lutando(p)) {
    const d = DESCANSO.porSegundo / 2;
    f += d;
    const g = (gasto.get(p.id) ?? 0) + d / DESCANSO.custo;
    gasto.set(p.id, g % 1);
    if (g >= 1) fome.setCurrentValue(Math.max(0, fome.currentValue - 1));
  }
  if (f > 0) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + f * h.effectiveMax));
}

export function startSustento() {
  world.gameRules.naturalRegeneration = false; // a daqui substitui a do jogo, que gasta fome à parte
  world.afterEvents.itemCompleteUse.subscribe((ev) => {
    const n = nutricao(ev.itemStack);
    if (n > 0) comeu(ev.source, n);
  });
  world.afterEvents.entityHurt.subscribe((ev) => void (ev.hurtEntity instanceof Player && ferido.set(ev.hurtEntity.id, system.currentTick)));
  world.afterEvents.playerLeave.subscribe((ev) => [cura, gasto, ferido].forEach((m) => m.delete(ev.playerId)));
  system.runInterval(() => {
    for (const p of world.getAllPlayers())
      try {
        pulsa(p);
      } catch (e) {
        log("sustento:", String(e));
      }
  }, 10);
}
export const sustentoTeste = { zera: (p: Player) => [cura, gasto, ferido].forEach((m) => m.delete(p.id)), ferido };
