// ======================= CADEIAS DE MISSÕES SECUNDÁRIAS (v0.11) =======================
// Framework simples para cadeias lineares de N passos, independente do Quadro de Missões
// diário (quests/quests.ts). Usado pelas vilas (world/villages.ts) para a missão "cadeia de
// 3 passos" de cada posto de Missões, mas qualquer código pode registerChain() e usar
// startChain()/tryTalkAdvance()/tryCollectTurnIn() — os ganchos de "kill" e "reach" já
// avançam sozinhos (startChains() liga no killHooks global e numa checagem periódica).
import { entregaDoLugar } from "../magia/artefatos_dados";
import { Dimension, Entity, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { getData, markDirty } from "../core/data";
import { distXZ, foraDeCena, isOverworld, log, msg, rand } from "../core/util";
import { addXp } from "../combat/state";
import { MOBS, killHooks, spawnMob } from "../realm/mobs";
import { nearbySites } from "../world/placement";
import { scrollSkill } from "../build/memory";
import { saiEmPergaminho } from "../magia/onde_aprende";

export type ChainStepType = "talk" | "kill" | "collect" | "reach" | "boss" | "reach_site";

export interface ChainStep {
  type: ChainStepType;
  /** texto em pt-BR mostrado no Diário e nas mensagens de progresso */
  text: string;
  /** talk: tag do NPC que avança este passo ao ser interagido */
  npcTag?: string;
  /** talk: só avança falando com um NPC desta raça (missões que mandam a outra vila) */
  npcRace?: string;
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
  /** kill (v0.11.12): a missão cria os próprios alvos, em ondas de até 3, na borda da vila onde foi
   *  aceita. Mobs naturais são proibidos perto de vilas, então sem isto a caçada não tinha alvo.
   *  Contam os alvos da missão (de qualquer jogador na mesma missão) e mobs naturais de `mobMatch`. */
  spawn?: { kind: string; dist?: [number, number]; name?: string; elite?: boolean };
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
  /** pedido fora de vila: como chamar o lugar, e sem recado no posto de Missões */
  lugar?: string;
  /** falas ao iniciar/concluir, contadas no posto de Missões (as demais ficam em falas_vilas.ts) */
  dialogue?: { start?: string; end?: string };
}

export interface ChainState {
  step: number;
  have: number;
  done: boolean;
  /** âncora opcional gravada ao iniciar a cadeia (ex. centro da vila mais próxima);
   *  usada por passos "kill" com nearStart=true. */
  loc?: Vector3;
  /** acabou, mas o jogador ainda não ouviu o fim */
  recado?: boolean;
  /** respostas dadas nas conversas, por passo */
  resp?: Record<number, number>;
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
  return true;
}

export function chainState(p: Player, chainId: string): ChainState | undefined {
  return chainsOf(p)[chainId];
}

/** a caçada só acontece com o jogador a até esta distância da vila que deu a missão */
const HUNT_RANGE = 90;
export function rumo(dx: number, dz: number): string {
  const n = ["leste", "sudeste", "sul", "sudoeste", "oeste", "noroeste", "norte", "nordeste"];
  return n[((Math.round(Math.atan2(dz, dx) / (Math.PI / 4)) % 8) + 8) % 8];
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
    let onde = "";
    if (step.type === "kill" && s.loc) {
      const d = distXZ(p.location, s.loc);
      onde = d > HUNT_RANGE ? ` §e(volte ${def.lugar ?? "à vila"}: ${Math.round(d)} blocos ao ${rumo(s.loc.x - p.location.x, s.loc.z - p.location.z)}, X ${Math.round(s.loc.x)} Z ${Math.round(s.loc.z)})` : " §e(os alvos estão por perto)";
    }
    out.push(`§6${def.title}§7: ${step.text}${prog}${onde}`);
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

/** a Caixinha espera quem terminar uma missão do povo feérico */
const ajudouFeericos = (def: ChainDef) => [def.rewardRep ?? []].flat().some((r) => r.race === "feerico");
// quem já tinha terminado antes da caixinha existir a recebe ao entrar
world.afterEvents.playerSpawn.subscribe((ev) => {
  if (!ev.initialSpawn) return;
  const p = ev.player;
  system.runTimeout(() => {
    if (p.isValid && Object.entries(chainsOf(p)).some(([id, st]) => st.done && CHAINS.has(id) && ajudouFeericos(CHAINS.get(id)!))) entregaDoLugar(p, "vila_feerico");
  }, 200);
});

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
  if (ajudouFeericos(def)) entregaDoLugar(p, "vila_feerico");
  msg(p, `§a✔ Cadeia concluída: §f${def.title}§7! §a+${def.rewardXp} XP`);
  // o fim é ouvido numa conversa, nunca numa janela no meio da luta (quests/vila_conversa.ts)
  if (def.lugar) return;
  st[id].recado = true;
  msg(p, "§7Passe no posto de Missões da vila: há um recado para você.");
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

/** avança um passo que a própria missão controla (quests/passaro_missao.ts) */
export function passoAdiante(p: Player, id: string) {
  const s = chainState(p, id);
  const def = CHAINS.get(id);
  if (def && s && !s.done) nextStep(p, id, def);
}

/** missões ativas cujo passo atual é falar com este NPC. Sem npcRace, vale só o povo que pediu a missão */
export function falaCom(p: Player, npcTag: string, raceId?: string): string[] {
  return Object.entries(chainsOf(p))
    .filter(([id, s]) => {
      const def = CHAINS.get(id);
      const step = def?.steps[s.step];
      if (s.done || !def || step?.type !== "talk" || (step.npcTag !== npcTag && step.npcTag !== "*")) return false;
      const povo = step.npcRace ?? def.raceId ?? /^vila_(\w+):/.exec(id)?.[1];
      return !raceId || !povo || povo === raceId;
    })
    .map(([id]) => id);
}

/** avança os passos "talk" com este NPC (`so`: apenas esta missão) */
export function tryTalkAdvance(p: Player, npcTag: string, raceId?: string, so?: string) {
  for (const id of falaCom(p, npcTag, raceId)) if (!so || so === id) nextStep(p, id, CHAINS.get(id)!);
}

/** dá para gastar este item numa entrega? O que não volta por sorteio (prêmio único) fica com a pessoa */
export function podeEntregar(it: ItemStack): boolean {
  const id = scrollSkill(it);
  return !id || saiEmPergaminho(id);
}
/** quantos do item pedido podem ser entregues e quantos ficam guardados por serem únicos */
export function contaEntrega(p: Player, typeId: string): { comuns: number; unicos: number } {
  const inv = p.getComponent("minecraft:inventory")?.container;
  const n = { comuns: 0, unicos: 0 };
  for (let i = 0; inv && i < inv.size; i++) {
    const it = inv.getItem(i);
    if (it?.typeId === typeId) n[podeEntregar(it) ? "comuns" : "unicos"] += it.amount;
  }
  return n;
}
export const SO_UNICO = "§7O pergaminho que você leva é raro e fica com você: traga um comum.";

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
  const { comuns, unicos } = contaEntrega(p, step.item);
  if (comuns < need) return unicos ? SO_UNICO : `§7Você tem ${comuns}/${need} para entregar.`;
  let left = need;
  for (let i = 0; i < inv.size && left > 0; i++) {
    const it = inv.getItem(i);
    if (it?.typeId !== step.item || !podeEntregar(it)) continue;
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
    let pos: Vector3;
    try {
      pos = dead.location;
    } catch {
      pos = killer.location;
    }
    for (const p of world.getAllPlayers()) {
      // em grupo: quem está perto e na mesma missão também recebe
      const near = p.id === killer.id || (p.dimension.id === killer.dimension.id && distXZ(p.location, pos) <= 48);
      if (!near) continue;
      for (const [id, s] of Object.entries(chainsOf(p))) {
        if (s.done) continue;
        const def = CHAINS.get(id);
        const step = def?.steps[s.step];
        if (!def || step?.type !== "kill") continue;
        let match = !!step.mobMatch && kind === step.mobMatch && p.id === killer.id;
        const tag = step.mobMatch?.startsWith("tag:") ? step.mobMatch.slice(4) : step.spawn ? chainSpawnTag(id) : undefined;
        if (!match && tag) {
          try {
            match = dead.hasTag(tag);
          } catch {}
        }
        if (!match) continue;
        const need = step.need ?? 1;
        const n = Math.min(need, s.have + 1);
        if (need > 1) msg(p, `§e${def.title}§7: ${n}/${need}`);
        advanceCounted(p, id, def);
      }
    }
  });
  system.runInterval(() => {
    for (const p of world.getAllPlayers()) {
      if (!isOverworld(p.dimension)) continue;
      let guided = false; // uma indicação por vez na tela
      for (const [id, s] of Object.entries(chainsOf(p))) {
        if (s.done) continue;
        const def = CHAINS.get(id);
        const step = def?.steps[s.step];
        if (!def || !step) continue;
        if (step.type === "kill" && step.spawn) {
          const t = huntTick(p, id, s, step);
          if (t && !guided) {
            guided = true;
            const d = distXZ(p.location, t.location);
            if (d > 10) bar(p, `§c${huntName(step)} §f${s.have}/${step.need ?? 1} §7· ${Math.round(d)} blocos ao §f${rumo(t.location.x - p.location.x, t.location.z - p.location.z)}`);
          }
        } else if (step.type === "reach" && step.loc) {
          const r = step.radius ?? 5;
          if (distXZ(p.location, step.loc) < r && Math.abs(p.location.y - step.loc.y) < r) nextStep(p, id, def);
        } else if (step.type === "reach_site" && step.siteType) {
          // o mais próximo, já construído ou ainda por nascer (nasce quando o jogador chega perto)
          const site = nearbySites(p.location, { type: step.siteType, regions: 3 })[0];
          if (!site || (site.status === "done" && site.dist < (step.siteRadius ?? 16))) nextStep(p, id, def);
          else if (!guided) {
            guided = true;
            bar(p, `§6${def.title}§7 · ${Math.round(site.dist)} blocos ao §f${rumo(site.cx - p.location.x, site.cz - p.location.z)}`);
          }
        }
      }
    }
  }, 30);
}

function bar(p: Player, t: string) {
  if (foraDeCena.has(p.id)) return;
  try {
    p.onScreenDisplay.setActionBar(t);
  } catch {}
}

// ------------------- alvos das missões de caça -------------------
/** tag dos alvos de uma missão (compartilhada por quem está na mesma missão) */
export function chainSpawnTag(id: string) {
  return `fendas_chainspawn_${id}`;
}
function huntName(step: ChainStep): string {
  return step.spawn?.name ?? MOBS[step.spawn!.kind]?.name ?? "Alvo";
}
function huntMobs(dim: Dimension, id: string, anchor: Vector3): Entity[] {
  try {
    return dim.getEntities({ tags: [chainSpawnTag(id)] }).filter((e) => e.isValid && distXZ(e.location, anchor) < HUNT_RANGE + 20);
  } catch {
    return [];
  }
}

/** ao sair do passo, some com os alvos que sobraram, a menos que outro jogador ainda os cace */
function cleanupChainSpawn(p: Player, id: string) {
  const mine = chainsOf(p)[id];
  const step = CHAINS.get(id)?.steps[mine.step];
  if (!step?.spawn) return;
  for (const o of world.getAllPlayers()) {
    const s = o.id === p.id ? undefined : chainsOf(o)[id];
    if (s && !s.done && s.step === mine.step) return;
  }
  for (const e of huntMobs(world.getDimension("overworld"), id, mine.loc ?? p.location)) {
    try {
      e.remove();
    } catch {}
  }
}

/** chão de verdade na coluna, atravessando copa, tronco e plantas (florestas densas só têm folha no topo) */
export function groundSpot(dim: Dimension, x: number, z: number): Vector3 | undefined {
  try {
    const top = dim.getTopmostBlock({ x, z });
    if (!top || top.y > 310) return undefined;
    for (let y = top.y; y > top.y - 40; y--) {
      const b = dim.getBlock({ x, y, z });
      if (!b) return undefined;
      if (b.isLiquid) return undefined;
      if (b.isAir || /fendas:luz_|leaves|_log|_wood|mushroom|vine|bamboo|grass$|fern|flower|bush|snow_layer|sapling|petals|litter/.test(b.typeId)) continue;
      return b.above(1)?.isLiquid || !b.above(2)?.isAir ? undefined : { x: x + 0.5, y: y + 1, z: z + 0.5 };
    }
  } catch {}
  return undefined;
}

const nextWave = new Map<string, number>();
/** mantém a caçada viva perto do jogador e devolve o alvo mais próximo dele */
function huntTick(p: Player, id: string, s: ChainState, step: ChainStep): Entity | undefined {
  if (!s.loc) {
    s.loc = { x: Math.round(p.location.x), y: Math.round(p.location.y), z: Math.round(p.location.z) };
    markDirty(p);
  }
  const anchor = s.loc;
  if (distXZ(p.location, anchor) > HUNT_RANGE) return undefined;
  const mobs = huntMobs(p.dimension, id, anchor);
  if (mobs.length) return mobs.sort((a, b) => distXZ(a.location, p.location) - distXZ(b.location, p.location))[0];
  const key = `${id}:${Math.round(anchor.x)},${Math.round(anchor.z)}`;
  if ((nextWave.get(key) ?? 0) > system.currentTick) return undefined;
  nextWave.set(key, system.currentTick + 100); // 5 s de respiro entre ondas
  const spawn = step.spawn!;
  const [lo, hi] = spawn.dist ?? [44, 58]; // fora das casas (vilas têm raio 33 a 42)
  let spot: Vector3 | undefined;
  for (let i = 0; i < 24 && !spot; i++) {
    const a = rand.next() * Math.PI * 2;
    const r = lo + rand.next() * (hi - lo);
    const c = { x: Math.floor(anchor.x + Math.cos(a) * r), z: Math.floor(anchor.z + Math.sin(a) * r) };
    if (distXZ({ ...c, y: 0 }, p.location) < 14) continue; // não brota em cima do jogador
    spot = groundSpot(p.dimension, c.x, c.z);
  }
  for (let i = 0; i < 24 && !spot; i++) spot = groundSpot(p.dimension, Math.floor(p.location.x + rand.int(-20, 20)), Math.floor(p.location.z + rand.int(-20, 20)));
  if (!spot) {
    log("chains: sem chão para os alvos de", id, "perto de", Math.round(anchor.x), Math.round(anchor.z));
    return undefined;
  }
  const n = Math.min(3, (step.need ?? 1) - s.have);
  let first: Entity | undefined;
  for (let i = 0; i < n; i++) {
    const at = (i && groundSpot(p.dimension, Math.floor(spot.x) + rand.int(-3, 3), Math.floor(spot.z) + rand.int(-3, 3))) || spot;
    const e = spawnMob(p.dimension, spawn.kind, at, { tag: chainSpawnTag(id), name: spawn.name && "§c" + spawn.name });
    if (e && spawn.elite) e.addTag("fendas_nomeado");
    first ??= e;
  }
  if (first) msg(p, `§c${huntName(step)}§7: avistado a ${Math.round(distXZ(p.location, spot))} blocos ao §f${rumo(spot.x - p.location.x, spot.z - p.location.z)}§7.`);
  return first;
}
