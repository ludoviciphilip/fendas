/** Poções (0.15): receita de bancada com coisas do começo do jogo. Tudo em porcentagem, para valer com Vigor alto.
 *  O item é uma comida sem nutrição (scripts/gen_assets.py): assim o "segurar para beber" funciona no toque, no controle e no Switch.
 *  A poção de cura do Minecraft não passa por aqui. */
import { GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { exhausted, getRT, maxMp, maxSt } from "../combat/state";
import { cura } from "../core/cura";
import { getData } from "../core/data";
import { fx, health, living, log, msg, RGBA, sound } from "../core/util";

export type Gole = "cura" | "mana" | "folego";
export interface Pocao {
  tipo: Gole;
  /** fração do máximo que volta */
  parte: number;
  cor: RGBA;
  /** espelho da receita de gen_assets.py; a sim põe num fabricador e confere que sai a poção */
  receita: string[];
}
const F = "minecraft:glass_bottle";
export const POCOES: Record<string, Pocao> = {
  "fendas:pocao_cura_1": { tipo: "cura", parte: 0.25, cor: [1, 0.38, 0.34, 1], receita: [F, "minecraft:apple"] },
  "fendas:pocao_cura_2": { tipo: "cura", parte: 0.5, cor: [1, 0.38, 0.34, 1], receita: [F, "minecraft:apple", "minecraft:red_mushroom"] },
  "fendas:pocao_cura_3": { tipo: "cura", parte: 0.75, cor: [1, 0.38, 0.34, 1], receita: [F, "minecraft:apple", "minecraft:red_mushroom", "minecraft:gold_nugget"] },
  "fendas:pocao_mana": { tipo: "mana", parte: 0.5, cor: [0.45, 0.65, 1, 1], receita: [F, "minecraft:lapis_lazuli"] },
  "fendas:pocao_folego": { tipo: "folego", parte: 0.7, cor: [0.6, 1, 0.55, 1], receita: [F, "minecraft:sugar"] },
};
/** segundos entre goles do mesmo tipo (qualquer força de cura divide o mesmo) */
export const INTERVALO: Record<Gole, number> = { cura: 20, mana: 20, folego: 20 };

const livreEm = new Map<string, number>();
const chave = (p: Player, t: Gole) => `${p.id}:${t}`;

/** motivo para não beber agora, ou "" */
export function recusa(p: Player, id: string): string {
  const q = POCOES[id];
  if (!q) return "";
  const falta = (livreEm.get(chave(p, q.tipo)) ?? 0) - system.currentTick;
  if (falta > 0) return `§7Ainda não. Espere ${Math.ceil(falta / 20)} s para outro gole.`;
  const h = health(p);
  if (q.tipo === "cura" && h && h.currentValue >= h.effectiveMax - 0.01) return "§7Sua vida já está cheia.";
  if (q.tipo === "mana" && getRT(p).mp >= maxMp(getData(p)) - 0.5) return "§7Sua mana já está cheia.";
  if (q.tipo === "folego" && !exhausted(p) && getRT(p).st >= maxSt(getData(p)) - 0.5) return "§7Seu fôlego já está inteiro.";
  return "";
}

function bebe(p: Player, q: Pocao) {
  livreEm.set(chave(p, q.tipo), system.currentTick + INTERVALO[q.tipo] * 20);
  const h = health(p), r = getRT(p), d = getData(p);
  if (q.tipo === "cura" && h) cura(p, h.effectiveMax * q.parte);
  else if (q.tipo === "mana") r.mp = Math.min(maxMp(d), r.mp + maxMp(d) * q.parte);
  else if (q.tipo === "folego") {
    r.st = Math.min(maxSt(d), r.st + maxSt(d) * q.parte);
    r.exhaustedUntil = 0; // tira da pausa sem fôlego (state.exhaust percebe e solta o jogador)
  }
  const l = p.location;
  fx(p.dimension, "fendas:mote", { x: l.x, y: l.y + 1.1, z: l.z }, { color: q.cor, count: 10, speed: 0.6, size: 0.08 });
  sound(p.dimension, "random.orb", l, 0.35, q.tipo === "cura" ? 0.8 : q.tipo === "mana" ? 1.3 : 1.05);
  // o desenho de espera no item; depois do gole, para não competir com o recarregamento do próprio item
  system.run(() => {
    try {
      if (p.isValid) p.startItemCooldown(`fendas_pocao_${q.tipo}`, INTERVALO[q.tipo] * 20);
    } catch (e) {
      log("poção: espera no item", String(e));
    }
  });
}

function devolve(p: Player, id: string) {
  if (p.getGameMode() === GameMode.Creative) return; // no criativo o jogo não gasta
  const resto = p.getComponent("minecraft:inventory")?.container?.addItem(new ItemStack(id, 1));
  if (resto) p.dimension.spawnItem(resto, p.location);
}

let ligado = false;
export function startPocoes() {
  if (ligado) return;
  ligado = true;
  world.beforeEvents.itemUse.subscribe((ev) => {
    const p = ev.source, id = ev.itemStack.typeId;
    if (!POCOES[id]) return;
    const nao = recusa(p, id);
    if (!nao) return;
    ev.cancel = true;
    system.run(() => p.isValid && p.onScreenDisplay.setActionBar(nao));
  });
  world.afterEvents.itemCompleteUse.subscribe((ev) => {
    const p = ev.source, id = ev.itemStack.typeId, q = POCOES[id];
    if (!q) return;
    try {
      if (!living(p)) return;
      // algo pode ter curado durante o gole: o frasco volta em vez de se perder
      const nao = recusa(p, id);
      if (nao) {
        msg(p, nao);
        devolve(p, id);
      } else bebe(p, q);
    } catch (e) {
      log("poção:", id, String(e), (e as Error)?.stack ?? "");
      msg(p, "§cA poção não fez efeito. O frasco voltou para a mochila.");
      devolve(p, id);
    }
  });
  world.afterEvents.playerLeave.subscribe((ev) => {
    for (const t of Object.keys(INTERVALO)) livreEm.delete(`${ev.playerId}:${t}`);
  });
}
export const pocoesTeste = {
  zera(p: Player) {
    for (const t of Object.keys(INTERVALO) as Gole[]) {
      livreEm.delete(chave(p, t));
      try {
        p.startItemCooldown(`fendas_pocao_${t}`, 0);
      } catch (e) {
        log("poção (teste): não zerou a espera no item", String(e));
      }
    }
  },
  espera: (p: Player, t: Gole) => (livreEm.get(chave(p, t)) ?? 0) - system.currentTick,
};
