// ======================= CADEIAS DE MISSÕES SECUNDÁRIAS (v0.11) =======================
// Framework simples para cadeias lineares de N passos, independente do Quadro de Missões
// diário (quests/quests.ts). Usado pelas vilas (world/villages.ts) para a missão "cadeia de
// 3 passos" de cada posto de Missões, mas qualquer código pode registerChain() e usar
// startChain()/tryTalkAdvance()/tryCollectTurnIn() — os ganchos de "kill" e "reach" já
// avançam sozinhos (startChains() liga no killHooks global e numa checagem periódica).
import { Entity, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { getData, markDirty } from "../core/data";
import { distXZ, log, msg, rand } from "../core/util";
import { addXp } from "../combat/state";
import { killHooks, spawnMob } from "../realm/mobs";
import { structureSites } from "../world/placement";

export type ChainStepType = "talk" | "kill" | "collect" | "reach" | "boss" | "reach_site";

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
  /** reach: local e raio (padrão 5 blocos). kill: quando definido (ou nearStart=true), SÓ conta
   *  mortes dentro deste raio — corrige a limitação de "kill N conta em qualquer lugar". */
  loc?: Vector3;
  radius?: number;
  /** kill: em vez de loc fixo (que não escala quando a mesma cadeia tem várias vilas geradas),
   *  usa a âncora gravada no início da cadeia (ver startChain(..., anchor)) — ex. o centro da
   *  vila mais próxima no momento em que o jogador aceitou a missão. */
  nearStart?: boolean;
  /** reach_site: resolve em runtime o sítio mais próximo (world/placement.ts) de `siteType`
   *  (ex. "acampamento_bandidos"); se nenhum existir ainda em lugar algum, o passo é concluído
   *  automaticamente (degrada com graça em vez de travar a cadeia). */
  siteType?: string;
  siteRadius?: number;
  /** kill: quando o alvo exigido não existe naturalmente perto do jogador no Overworld (ex. mobs
   *  exclusivos do Arquipélago, ou um mob raro demais para contar com sorte de spawn), faz este
   *  passo SPAWNAR o próprio alvo assim que vira o passo ativo. `kind` é uma chave de MOBS
   *  (realm/mobs.ts); os mobs nascem perto da âncora da cadeia (ou da posição do jogador, na
   *  primeira vez) marcados com uma tag exclusiva desse jogador+cadeia, então só contam para a
   *  própria cadeia (não interferem com mobs \"de verdade\" nem com a de outro jogador). São
   *  repostos se morrerem/descarregarem antes da contagem bater, e removidos ao avançar o passo
   *  ou concluir a cadeia. Quando `spawn` está definido, `mobMatch`/`nearStart`/`radius` são
   *  ignorados para a contagem (o match é sempre pela tag de spawn), mas `need` continua valendo. */
  spawn?: { kind: string; count?: number; dist?: [number, number]; name?: string };
}

export interface ChainDef {
  id: string;
  title: string;
  steps: ChainStep[];
  rewardXp: number;
  rewardItems?: [string, number][];
  rewardRep?: { race: string; amount: number } | { race: string; amount: number }[];
  /** raça "dona" da cadeia, para listar/ofertar pelo posto de Missões daquela vila (ver villages.ts) */
  raceId?: string;
  /** falas da NPC mostradas num diálogo (ActionFormData) ao iniciar/concluir a cadeia */
  dialogue?: { start?: string; end?: string };
}

export interface ChainState {
  step: number;
  have: number;
  done: boolean;
  /** âncora opcional gravada ao iniciar a cadeia (ex. centro da vila mais próxima);
   *  usada por passos "kill" com nearStart=true. */
  loc?: Vector3;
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

/** inicia a cadeia para o jogador, se ele ainda não a tiver. Retorna false se já tinha ou se o id não existe.
 *  `anchor` (opcional): ponto gravado no estado da cadeia (ex. centro da vila onde foi aceita) — usado por
 *  passos "kill" com `nearStart: true` para restringir a área sem precisar de coordenadas fixas no ChainDef. */
export function startChain(p: Player, chainId: string, anchor?: Vector3): boolean {
  const def = CHAINS.get(chainId);
  if (!def) return false;
  const st = chainsOf(p);
  if (st[chainId]) return false;
  st[chainId] = { step: 0, have: 0, done: false, loc: anchor };
  markDirty(p);
  msg(p, `§6Nova cadeia de missões: §f${def.title}`);
  msg(p, `§7${def.steps[0].text}`);
  if (def.dialogue?.start) showDialogue(p, def.title, def.dialogue.start);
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
  const reps = Array.isArray(def.rewardRep) ? def.rewardRep : def.rewardRep ? [def.rewardRep] : [];
  for (const r of reps) addChainRep(p, r.race, r.amount);
  msg(p, `§a✔ Cadeia concluída: §f${def.title}§7! §a+${def.rewardXp} XP`);
  if (def.dialogue?.end) showDialogue(p, def.title, def.dialogue.end);
}

/** diálogo da NPC num form simples (usado ao iniciar/concluir cadeias com dialogue.start/end) */
function showDialogue(p: Player, title: string, body: string) {
  try {
    new ActionFormData()
      .title(title)
      .body(body)
      .button("§7Continuar")
      .show(p)
      .catch((e) => log("chains: diálogo falhou (jogador saiu?)", String(e)));
  } catch (e) {
    log("chains: diálogo falhou", String(e));
  }
}

function nextStep(p: Player, id: string, def: ChainDef) {
  const st = chainsOf(p);
  const s = st[id];
  cleanupChainSpawn(p, id); // remove mobs spawnados do passo que está terminando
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
      if (!step || step.type !== "kill") continue;
      let match: boolean;
      if (step.spawn) {
        // passo com spawn: só conta o mob que ESTA cadeia deste jogador spawnou, nunca mobs reais
        match = (() => {
          try {
            return dead.hasTag(chainSpawnTag(id, killer.id));
          } catch {
            return false;
          }
        })();
      } else {
        if (!step.mobMatch) continue;
        match = step.mobMatch.startsWith("tag:") ? (() => { try { return dead.hasTag(step.mobMatch!.slice(4)); } catch { return false; } })() : kind === step.mobMatch;
        if (match && (step.loc || step.nearStart)) {
          const anchor = step.loc ?? s.loc;
          if (anchor) {
            let pos: Vector3 | undefined;
            try {
              pos = dead.location;
            } catch {
              pos = killer.location;
            }
            const r = step.radius ?? 48;
            if (!pos || distXZ(pos, anchor) > r) match = false; // fora da área exigida: não conta
          }
        }
      }
      if (!match) continue;
      advanceCounted(killer, id, def);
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
        if (step?.type === "kill" && step.spawn) {
          ensureChainSpawn(p, id, s, step.spawn);
        } else if (step?.type === "reach" && step.loc) {
          const r = step.radius ?? 5;
          if (distXZ(p.location, step.loc) < r && Math.abs(p.location.y - step.loc.y) < r) nextStep(p, id, def);
        } else if (step?.type === "reach_site" && step.siteType) {
          const sites = structureSites().filter((x) => x.type === step.siteType && x.status === "done" && x.center);
          if (sites.length === 0) {
            // nenhum sítio desse tipo existe ainda em lugar nenhum: degrada com graça (não trava a cadeia)
            nextStep(p, id, def);
            continue;
          }
          let bestD = Infinity;
          for (const site of sites) {
            const dd = distXZ(p.location, site.center!);
            if (dd < bestD) bestD = dd;
          }
          if (bestD < (step.siteRadius ?? 16)) nextStep(p, id, def);
        }
      }
    }
  }, 30);
}

// ------------------- passos "kill" com spawn do próprio alvo -------------------
// cadeias que exigem um mob que não existe de verdade perto do jogador no Overworld (mobs do
// Arquipélago, alvos únicos demais) spawnam o seu próprio alvo tageado só para si: nunca conta
// kill de outro jogador nem de mob "de verdade", e nunca trava a cadeia esperando sorte de spawn.
interface ChainSpawnState {
  step: number;
  anchor: Vector3;
  mobs: Entity[];
}
const chainSpawns = new Map<string, ChainSpawnState>();
function chainSpawnKey(id: string, playerId: string) {
  return `${playerId}|${id}`;
}
/** tag exclusiva do spawn de um passo (exportada para os sims chamarem o killHook com o alvo real) */
export function chainSpawnTag(id: string, playerId: string) {
  return `fendas_chainspawn_${id}_${playerId}`;
}

function despawnChainMobs(st: ChainSpawnState) {
  for (const e of st.mobs) {
    try {
      if (e.isValid) e.remove();
    } catch {}
  }
  st.mobs = [];
}

/** chamado ao sair de um passo (avançou ou a cadeia foi concluída/abandonada): some com os mobs
 *  que sobraram daquele passo para não deixar "Nomeados" fantasmas vagando pelo mundo. */
function cleanupChainSpawn(p: Player, id: string) {
  const key = chainSpawnKey(id, p.id);
  const st = chainSpawns.get(key);
  if (!st) return;
  despawnChainMobs(st);
  chainSpawns.delete(key);
}

function ensureChainSpawn(p: Player, id: string, s: ChainState, spawn: NonNullable<ChainStep["spawn"]>) {
  const key = chainSpawnKey(id, p.id);
  let st = chainSpawns.get(key);
  if (st && st.step !== s.step) {
    despawnChainMobs(st);
    chainSpawns.delete(key);
    st = undefined;
  }
  if (!st) {
    let anchor: Vector3;
    try {
      anchor = s.loc ?? p.location;
    } catch {
      return;
    }
    st = { step: s.step, anchor, mobs: [] };
    chainSpawns.set(key, st);
  }
  st.mobs = st.mobs.filter((e) => {
    try {
      return e.isValid;
    } catch {
      return false;
    }
  });
  const need = spawn.count ?? 1;
  if (st.mobs.length >= need) return;
  let dim;
  try {
    dim = p.dimension;
  } catch {
    return;
  }
  const [dmin, dmax] = spawn.dist ?? [25, 45];
  const tag = chainSpawnTag(id, p.id);
  for (let i = st.mobs.length; i < need; i++) {
    const ang = rand.next() * Math.PI * 2;
    const dist = dmin + rand.next() * (dmax - dmin);
    const loc: Vector3 = { x: st.anchor.x + Math.cos(ang) * dist, y: st.anchor.y, z: st.anchor.z + Math.sin(ang) * dist };
    try {
      const e = spawnMob(dim, spawn.kind, loc, { tag, name: spawn.name });
      if (e) {
        e.addTag("fendas_nomeado"); // flavor: conta como alvo nomeado p/ sistemas que já reagem a essa tag
        st.mobs.push(e);
      }
    } catch (e) {
      log("chains: spawn de alvo da cadeia falhou", id, String(e));
    }
  }
}
