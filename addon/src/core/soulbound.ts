import { marcasDe } from "./marcas";
import { ItemStack, Player, system, world } from "@minecraft/server";
import { msg } from "./util";

/** Itens essenciais do Fendas ficam com o jogador ao morrer (ItemStack.keepOnDeath). */
const ESSENTIAL = new Set(["fendas:emblema", "fendas:diario", "fendas:grimorio", "fendas:fragmento_fenda"]);
const LEGEND_MARKS = ["fendas:lamina", "fendas:arco", "fendas:cajado", "fendas:asa"];

export function isSoulbound(it: ItemStack): boolean {
  if (ESSENTIAL.has(it.typeId)) return true;
  try {
    const lore = marcasDe(it);
    return LEGEND_MARKS.some((m) => lore.includes(m));
  } catch {
    return false;
  }
}

/** marca os itens do inventário (inclui itens antigos, de antes da correção) */
export function bindInventory(p: Player) {
  const c = p.getComponent("minecraft:inventory")?.container;
  if (!c) return;
  for (let i = 0; i < c.size; i++) {
    const it = c.getItem(i);
    if (!it || it.keepOnDeath || !isSoulbound(it)) continue;
    it.keepOnDeath = true;
    c.setItem(i, it);
  }
}

function has(p: Player, id: string) {
  const c = p.getComponent("minecraft:inventory")?.container;
  if (!c) return true;
  for (let i = 0; i < c.size; i++) if (c.getItem(i)?.typeId === id) return true;
  return false;
}

/** devolve Emblema/Diário/Grimório (quem já jogava ganha o seu aqui) se o jogador ficou sem eles (perdidos antes da correção, lava, vazio…) */
export function restoreEssentials(p: Player, quiet = false) {
  const back: string[] = [];
  for (const [id, name] of [["fendas:emblema", "Emblema"], ["fendas:diario", "Diário"], ["fendas:grimorio", "Grimório"]] as const) {
    if (has(p, id)) continue;
    // sem vaga, fica para a próxima vez: no chão, cada morte deixaria mais uma cópia
    if (!p.getComponent("minecraft:inventory")?.container?.emptySlotsCount) continue;
    const it = new ItemStack(id, 1);
    it.keepOnDeath = true;
    const left = p.getComponent("minecraft:inventory")?.container?.addItem(it);
    if (left) p.dimension.spawnItem(left, p.location);
    back.push(name);
  }
  if (back.length && !quiet) msg(p, `§7O vento devolveu seu §f${back.join(" e ")}§7.`);
  return back;
}

export function startSoulbound() {
  world.gameRules.keepInventory = true; // pedido do Luis: neste mod ninguém perde os itens ao morrer
  world.afterEvents.playerSpawn.subscribe((ev) => {
    const p = ev.player;
    system.runTimeout(() => {
      try {
        if (!p.isValid) return;
        bindInventory(p);
        restoreEssentials(p);
      } catch {}
    }, ev.initialSpawn ? 60 : 10);
  });
  // varredura leve: itens recém-pegos/comprados/craftados
  system.runInterval(() => {
    for (const p of world.getAllPlayers())
      try {
        bindInventory(p);
      } catch {}
  }, 100);
}
