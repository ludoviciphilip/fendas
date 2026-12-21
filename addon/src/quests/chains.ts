// ======================= CADEIAS DE MISSÕES SECUNDÁRIAS (v0.11) =======================
// Framework simples para cadeias lineares de N passos, independente do Quadro de Missões
// diário (quests/quests.ts). Usado pelas vilas (world/villages.ts) para a missão "cadeia de
// 3 passos" de cada posto de Missões, mas qualquer código pode registerChain() e usar
// startChain()/tryTalkAdvance()/tryCollectTurnIn() — os ganchos de "kill" e "reach" já
// avançam sozinhos (startChains() liga no killHooks global e numa checagem periódica).
import { ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { getData, markDirty } from "../core/data";
import { distXZ, log, msg } from "../core/util";
import { addXp } from "../combat/state";
import { killHooks } from "../realm/mobs";

export type ChainStepType = "talk" | "kill" | "collect" | "reach" | "boss";

export interface ChainStep {
  type: ChainStepType;
  /** texto em pt-BR mostrado no Diário e nas mensagens de progresso */
  text: string;
  /** talk: tag do NPC que avança este passo ao ser interagido */
  npcTag?: string;
  /** kill/boss: typeId do mob (ex. "minecraft:zombie") OU "tag:xxx" para casar por tag */
  mobMatch?: string;
  /** collect: typeId do item a entregar no posto de Missões */
  item?: string;
  /** kill/collect: quantidade necessária (padrão 1) */
  need?: number;
  /** reach: local e raio (padrão 5 blocos) */
  loc?: Vector3;
  radius?: number;
}

export interface ChainDef {
  id: string;
  title: string;
  steps: ChainStep[];
  rewardXp: number;
  rewardItems?: [string, number][];
  rewardRep?: { race: string; amount: number };
}

export interface ChainState {
  step: number;
  have: number;
  done: boolean;
}

export const CHAINS = new Map<string, ChainDef>();
export function registerChain(def: ChainDef) {
  CHAINS.set(def.id, def);
}

function chainsOf(p: Player): Record<string, ChainState> {
  const d = getData(p);
  if (!d.chains) d.chains = {};
  return d.chains;
}

/** inicia a cadeia para o jogador, se ele ainda não a tiver. Retorna false se já tinha ou se o id não existe. */
export function startChain(p: Player, chainId: string): boolean {
  const def = CHAINS.get(chainId);
  if (!def) return false;
  const st = chainsOf(p);
  if (st[chainId]) return false;
  st[chainId] = { step: 0, have: 0, done: false };
  markDirty(p);
  msg(p, `§6Nova cadeia de missões: §f${def.title}`);
  msg(p, `§7${def.steps[0].text}`);
  return true;
}

export function chainState(p: Player, chainId: string): ChainState | undefined {
  return chainsOf(p)[chainId];
}

/** linhas prontas para o Diário: cadeia ativa + texto do próximo passo */
export function activeChainLines(p: Player): string[] {
  const st = chainsOf(p);
  const out: string[] = [];
  for (const [id, s] of Object.entries(st)) {
    if (s.done) continue;
    const def = CHAINS.get(id);
    if (!def) continue;
    const step = def.steps[s.step];
    if (!step) continue;
    const prog = step.need && step.need > 1 ? ` §8(${s.have}/${step.need})` : "";
    out.push(`§6${def.title}§7: ${step.text}${prog}`);
  }
  return out;
}

function addChainRep(p: Player, race: string, amount: number) {
  const d = getData(p);
  d.rep[race] = Math.max(0, Math.min(100, (d.rep[race] ?? 0) + amount));
  markDirty(p);
}

function give(p: Player, it: ItemStack) {
  const left = p.getComponent("minecraft:inventory")?.container?.addItem(it);
  if (left) p.dimension.spawnItem(left, p.location);
}

function completeChain(p: Player, id: string, def: ChainDef) {
  const st = chainsOf(p);
  st[id].done = true;
  markDirty(p);
  addXp(p, def.rewardXp, "Cadeia de missões");
  for (const [item, n] of def.rewardItems ?? []) {
    try {
      give(p, new ItemStack(item, n));
    } catch (e) {
      log("chains: item de recompensa inválido", item, String(e));
    }
  }
  if (def.rewardRep) addChainRep(p, def.rewardRep.race, def.rewardRep.amount);
  msg(p, `§a✔ Cadeia concluída: §f${def.title}§7! §a+${def.rewardXp} XP`);
}

function nextStep(p: Player, id: string, def: ChainDef) {
  const st = chainsOf(p);
  const s = st[id];
  s.step++;
  s.have = 0;
  markDirty(p);
  if (s.step >= def.steps.length) completeChain(p, id, def);
  else msg(p, `§7Próximo passo de "${def.title}": ${def.steps[s.step].text}`);
}

function advanceCounted(p: Player, id: string, def: ChainDef, amount = 1) {
  const st = chainsOf(p);
  const s = st[id];
  if (!s || s.done) return;
  const step = def.steps[s.step];
  const need = step.need ?? 1;
  s.have = Math.min(need, s.have + amount);
  if (s.have >= need) nextStep(p, id, def);
  else markDirty(p);
}

/** chamado pela interação com um NPC marcado com npcTag — avança passos do tipo "talk" */
export function tryTalkAdvance(p: Player, npcTag: string) {
  const st = chainsOf(p);
  for (const [id, s] of Object.entries(st)) {
    if (s.done) continue;
    const def = CHAINS.get(id);
    if (!def) continue;
    const step = def.steps[s.step];
    if (step?.type === "talk" && (step.npcTag === npcTag || step.npcTag === "*")) nextStep(p, id, def);
  }
}

/** chamado pelo posto de Missões — entrega o item do passo "collect" se já tiver o suficiente.
 *  Retorna uma mensagem para mostrar ao jogador, ou undefined se o passo atual não é "collect". */
export function tryCollectTurnIn(p: Player, chainId: string): string | undefined {
  const def = CHAINS.get(chainId);
  const s = chainState(p, chainId);
  if (!def || !s || s.done) return undefined;
  const step = def.steps[s.step];
  if (step.type !== "collect" || !step.item) return undefined;
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!inv) return undefined;
  const need = step.need ?? 1;
  let have = 0;
  for (let i = 0; i < inv.size; i++) if (inv.getItem(i)?.typeId === step.item) have += inv.getItem(i)!.amount;
  if (have < need) return `§7Você tem ${have}/${need} para entregar.`;
  let left = need;
  for (let i = 0; i < inv.size && left > 0; i++) {
    const it = inv.getItem(i);
    if (it?.typeId !== step.item) continue;
    const take = Math.min(left, it.amount);
    left -= take;
    if (take >= it.amount) inv.setItem(i, undefined);
    else {
      it.amount -= take;
      inv.setItem(i, it);
    }
  }
  nextStep(p, chainId, def);
  return "§aEntregue!";
}

export function startChains() {
  killHooks.push((killer, dead, kind) => {
    const st = chainsOf(killer);
    for (const [id, s] of Object.entries(st)) {
      if (s.done) continue;
      const def = CHAINS.get(id);
      if (!def) continue;
      const step = def.steps[s.step];
      if (!step || step.type !== "kill" || !step.mobMatch) continue;
      const match = step.mobMatch.startsWith("tag:") ? (() => { try { return dead.hasTag(step.mobMatch!.slice(4)); } catch { return false; } })() : kind === step.mobMatch;
      if (match) advanceCounted(killer, id, def);
    }
  });
  system.runInterval(() => {
    for (const p of world.getAllPlayers()) {
      const st = chainsOf(p);
      for (const [id, s] of Object.entries(st)) {
        if (s.done) continue;
        const def = CHAINS.get(id);
        if (!def) continue;
        const step = def.steps[s.step];
        if (step?.type === "reach" && step.loc) {
          const r = step.radius ?? 5;
          if (distXZ(p.location, step.loc) < r && Math.abs(p.location.y - step.loc.y) < r) nextStep(p, id, def);
        }
      }
    }
  }, 30);
}
