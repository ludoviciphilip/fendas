// ======================= VILAS DE RAÇA (v0.11 — "O Mundo Vivo") =======================
// Framework de vila: layout procedural (prédios pluggáveis + caminhos + marco central),
// postos de NPC com papel (mercador/mestre/missões/morador/guarda), ligado às lojas de
// raça (RACES[].shop, em Penas Celestes) e à reputação (PlayerData.rep). NPCs são mantidos
// por script como em realm/santuario_npcs.ts: recriados se sumirem, fixados com
// `fendas:fixar`, marcados com tags "fendas_vila" + "vila:<id>" + "vila_role:<role>".
//
// ---------------------------------------------------------------------------------------
// INTERFACE DO PRÉDIO (para o arquiteto de estruturas) — registerBuilding():
//   build(dim, origin, facing): Generator<void, void, void>
//     - origin: canto SUDOESTE, AO NÍVEL DO CHÃO (já nivelado por world/placement.ts antes
//       de build() rodar) do footprint do prédio, em coordenadas de bloco inteiras.
//     - facing: 0..3, rotação em passos de 90° (0 = entrada para +Z/sul, 1 = +X, 2 = -Z/norte,
//       3 = -X). Os construtores placeholder abaixo IGNORAM facing e sempre abrem a porta no
//       lado sul (menor Z) — o arquiteto pode usar facing ao substituir os builders.
//     - w/d/h no registro: footprint aproximado (X/Z) e altura, só para o layout calcular
//       espaçamento e onde fica a porta (centro do lado sul) — a construção em si pode ser
//       irregular dentro dessa caixa.
//   Troque só o campo `build` dos registros abaixo; villages.ts não precisa mudar.
//
// ---------------------------------------------------------------------------------------
// INTERFACE PARA MODELADORES / entidade NPC:
//   Todo NPC de vila é `fendas:npc` com o evento de variante `fendas:set_raca_<idx>` da raça
//   dona da vila (idx em races/defs.ts) e o evento `fendas:fixar` (parado no posto). Tags:
//     fendas_vila                — todo NPC de vila
//     vila:<siteId>              — qual vila (siteId vem de world/placement.ts)
//     vila_role:<role>           — mercador | mestre | missoes | morador | guarda
//     vila_post:<siteId>:<i>     — tag única do posto (para achar o NPC específico)
//   Nenhum modelo/variante novo é necessário agora; quando houver modelos dedicados por
//   papel (ex.: guarda com armadura), basta trocar o entity id/variant no spawn abaixo.
import { BlockVolume, Dimension, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { ActionFormData, MessageFormData } from "@minecraft/server-ui";
import { getData, markDirty, worldGet, worldSet } from "../core/data";
import { hashStr, log, msg, rand, rng } from "../core/util";
import { RACE_BY_ID, RACES } from "../races/defs";
import { School, SCHOOL_NAME } from "../build/scaling";
import { SKILLS, makeScroll } from "../build/memory";
import { ABILITIES } from "../classes/abilities";
import { countItem, takeItem } from "../ui/menu";
import { registerStructureType, StructureTypeDef } from "./placement";
import { CHAINS, chainState, startChain, tryCollectTurnIn, tryTalkAdvance } from "../quests/chains";

// ---------------- prédios pluggáveis ----------------
export interface BuildingDef {
  id: string;
  w: number;
  d: number;
  h: number;
  build: (dim: Dimension, origin: Vector3, facing: 0 | 1 | 2 | 3) => Generator<void, void, void>;
}
export const BUILDINGS = new Map<string, BuildingDef>();
export function registerBuilding(def: BuildingDef) {
  BUILDINGS.set(def.id, def);
}

function fillBox(dim: Dimension, from: Vector3, to: Vector3, id: string) {
  try {
    dim.fillBlocks(new BlockVolume(from, to), id);
  } catch (e) {
    log("villages: fillBlocks falhou", id, String(e));
  }
}

/** casa retangular simples: piso, paredes ocas, teto plano, porta no sul, 2 janelas */
function* simpleHouse(dim: Dimension, origin: Vector3, w: number, d: number, h: number, wall: string, floor: string, roof: string): Generator<void, void, void> {
  const { x: x0, y: y0, z: z0 } = origin;
  fillBox(dim, { x: x0, y: y0, z: z0 }, { x: x0 + w - 1, y: y0, z: z0 + d - 1 }, floor);
  yield;
  fillBox(dim, { x: x0, y: y0 + 1, z: z0 }, { x: x0 + w - 1, y: y0 + h, z: z0 + d - 1 }, wall);
  yield;
  if (w > 2 && d > 2) fillBox(dim, { x: x0 + 1, y: y0 + 1, z: z0 + 1 }, { x: x0 + w - 2, y: y0 + h - 1, z: z0 + d - 2 }, "minecraft:air");
  yield;
  fillBox(dim, { x: x0, y: y0 + h + 1, z: z0 }, { x: x0 + w - 1, y: y0 + h + 1, z: z0 + d - 1 }, roof);
  yield;
  const doorX = x0 + Math.floor(w / 2);
  fillBox(dim, { x: doorX, y: y0 + 1, z: z0 }, { x: doorX, y: y0 + 2, z: z0 }, "minecraft:air");
  try {
    dim.setBlockType({ x: x0, y: y0 + 2, z: z0 + Math.floor(d / 2) }, "minecraft:glass_pane");
    dim.setBlockType({ x: x0 + w - 1, y: y0 + 2, z: z0 + Math.floor(d / 2) }, "minecraft:glass_pane");
  } catch {}
  yield;
}

registerBuilding({
  id: "herdeiro_casa",
  w: 7,
  d: 7,
  h: 4,
  build: function* (dim, origin) {
    yield* simpleHouse(dim, origin, 7, 7, 4, "minecraft:oak_planks", "minecraft:stone_bricks", "minecraft:spruce_stairs");
    try {
      dim.setBlockType({ x: origin.x + 1, y: origin.y + 1, z: origin.z + 1 }, "minecraft:torch");
    } catch {}
  },
});
registerBuilding({
  id: "herdeiro_forja",
  w: 6,
  d: 6,
  h: 4,
  build: function* (dim, origin) {
    yield* simpleHouse(dim, origin, 6, 6, 4, "minecraft:cobblestone", "minecraft:stone", "minecraft:cobblestone_wall");
    try {
      dim.setBlockType({ x: origin.x + 2, y: origin.y + 1, z: origin.z + 4 }, "minecraft:furnace");
      dim.setBlockType({ x: origin.x + 3, y: origin.y + 1, z: origin.z + 4 }, "minecraft:anvil");
      dim.setBlockType({ x: origin.x + 1, y: origin.y + 1, z: origin.z + 4 }, "minecraft:smoker");
    } catch {}
    yield;
  },
});
registerBuilding({
  id: "herdeiro_moinho",
  w: 5,
  d: 5,
  h: 8,
  build: function* (dim, origin) {
    const { x: x0, y: y0, z: z0 } = origin;
    fillBox(dim, { x: x0, y: y0, z: z0 }, { x: x0 + 4, y: y0, z: z0 + 4 }, "minecraft:cobblestone");
    yield;
    fillBox(dim, { x: x0, y: y0 + 1, z: z0 }, { x: x0 + 4, y: y0 + 8, z: z0 + 4 }, "minecraft:stripped_spruce_log");
    yield;
    fillBox(dim, { x: x0 + 1, y: y0 + 1, z: z0 + 1 }, { x: x0 + 3, y: y0 + 7, z: z0 + 3 }, "minecraft:air");
    yield;
    const doorX = x0 + 2;
    fillBox(dim, { x: doorX, y: y0 + 1, z: z0 }, { x: doorX, y: y0 + 2, z: z0 }, "minecraft:air");
    // "pás" do moinho: anéis de fardos de feno nas 4 faces do topo
    for (const [dx, dz] of [[2, -1], [2, 5], [-1, 2], [5, 2]] as const) {
      try {
        dim.setBlockType({ x: x0 + dx, y: y0 + 7, z: z0 + dz }, "minecraft:hay_block");
      } catch {}
    }
    yield;
  },
});
registerBuilding({
  id: "herdeiro_poco",
  w: 5,
  d: 5,
  h: 1,
  build: function* (dim, origin) {
    const { x: x0, y: y0, z: z0 } = origin;
    fillBox(dim, { x: x0, y: y0, z: z0 }, { x: x0 + 4, y: y0, z: z0 + 4 }, "minecraft:cobblestone");
    yield;
    fillBox(dim, { x: x0 + 1, y: y0, z: z0 + 1 }, { x: x0 + 3, y: y0 - 2, z: z0 + 3 }, "minecraft:water");
    yield;
    fillBox(dim, { x: x0 + 1, y: y0 + 1, z: z0 + 1 }, { x: x0 + 3, y: y0 + 1, z: z0 + 3 }, "minecraft:cobblestone_wall");
    fillBox(dim, { x: x0 + 1, y: y0 + 2, z: z0 + 2 }, { x: x0 + 3, y: y0 + 2, z: z0 + 2 }, "minecraft:cobblestone_wall");
    try {
      dim.setBlockType({ x: x0 + 2, y: y0 + 3, z: z0 + 2 }, "minecraft:lantern");
    } catch {}
    yield;
  },
});

registerBuilding({
  id: "feerico_cogumelo",
  w: 7,
  d: 7,
  h: 6,
  build: function* (dim, origin) {
    const { x: x0, y: y0, z: z0 } = origin;
    fillBox(dim, { x: x0, y: y0, z: z0 }, { x: x0 + 6, y: y0, z: z0 + 6 }, "minecraft:mycelium");
    yield;
    // tronco (stem) central oco até a "copa"
    fillBox(dim, { x: x0 + 2, y: y0 + 1, z: z0 + 2 }, { x: x0 + 4, y: y0 + 4, z: z0 + 4 }, "minecraft:mushroom_stem");
    fillBox(dim, { x: x0 + 3, y: y0 + 1, z: z0 + 3 }, { x: x0 + 3, y: y0 + 4, z: z0 + 3 }, "minecraft:air");
    yield;
    // copa-casca de cogumelo
    fillBox(dim, { x: x0, y: y0 + 4, z: z0 }, { x: x0 + 6, y: y0 + 6, z: z0 + 6 }, "minecraft:red_mushroom_block");
    fillBox(dim, { x: x0 + 1, y: y0 + 4, z: z0 + 1 }, { x: x0 + 5, y: y0 + 5, z: z0 + 5 }, "minecraft:air");
    yield;
    const doorX = x0 + 3;
    fillBox(dim, { x: doorX, y: y0 + 1, z: z0 + 2 }, { x: doorX, y: y0 + 2, z: z0 + 2 }, "minecraft:air");
    try {
      dim.setBlockType({ x: x0 + 3, y: y0 + 2, z: z0 + 3 }, "minecraft:shroomlight");
    } catch {}
    yield;
  },
});
registerBuilding({
  id: "feerico_clareira",
  w: 7,
  d: 7,
  h: 1,
  build: function* (dim, origin) {
    const { x: x0, y: y0, z: z0 } = origin;
    fillBox(dim, { x: x0, y: y0, z: z0 }, { x: x0 + 6, y: y0, z: z0 + 6 }, "minecraft:grass_block");
    yield;
    const flowers = ["minecraft:allium", "minecraft:azure_bluet", "minecraft:pink_tulip"];
    const r = rng(hashStr(`${x0},${z0}:clareira`));
    for (let i = 0; i < 10; i++) {
      try {
        dim.setBlockType({ x: x0 + r.int(0, 6), y: y0 + 1, z: z0 + r.int(0, 6) }, r.pick(flowers));
      } catch {}
      if (i % 4 === 0) yield;
    }
    for (const [dx, dz] of [[0, 0], [6, 0], [0, 6], [6, 6], [3, 3]] as const) {
      try {
        dim.setBlockType({ x: x0 + dx, y: y0 + 1, z: z0 + dz }, "minecraft:shroomlight");
      } catch {}
    }
    yield;
  },
});

/** caminho de terra batida em linha reta entre dois pontos, na altura y */
function* path(dim: Dimension, a: Vector3, b: Vector3, y: number): Generator<void, void, void> {
  const steps = Math.max(1, Math.round(Math.hypot(b.x - a.x, b.z - a.z)));
  for (let i = 0; i <= steps; i++) {
    const x = Math.round(a.x + ((b.x - a.x) * i) / steps);
    const z = Math.round(a.z + ((b.z - a.z) * i) / steps);
    try {
      dim.setBlockType({ x, y, z }, "minecraft:dirt_path");
    } catch {}
    if (i % 6 === 0) yield;
  }
}

// ---------------- escola favorita de cada raça (para o Mestre vender pergaminhos) ----------------
export const RACE_SCHOOL: Record<string, School> = {
  herdeiro: "tecnica",
  shadar: "encantamento",
  mudapele: "tecnica",
  feerico: "milagre",
  ventano: "feitico",
  forjado: "encantamento",
};

// ---------------- layout da vila ----------------
export type NpcRole = "mercador" | "mestre" | "missoes" | "morador" | "guarda";
interface BuildingPlacement {
  buildingId: string;
  dx: number;
  dz: number;
}
interface PostDef {
  role: NpcRole;
  dx: number;
  dz: number;
  chainId?: string;
}
export interface VillagePlan {
  raceId: string;
  landmarkBuilding: string;
  buildings: BuildingPlacement[];
  posts: PostDef[];
  footprint?: number;
  biomePrefer?: string[];
}

interface VillagePost {
  tag: string;
  role: NpcRole;
  pos: Vector3;
  name: string;
  chainId?: string;
}
interface VillageRecord {
  id: string;
  raceId: string;
  center: Vector3;
  posts: VillagePost[];
}

function villages(): VillageRecord[] {
  return worldGet<VillageRecord[]>("villages", []);
}
function saveVillages(v: VillageRecord[]) {
  worldSet("villages", v);
}

function registerVillageRecord(plan: VillagePlan, center: Vector3, siteId: string) {
  const dim = world.getDimension("overworld");
  const race = RACE_BY_ID.get(plan.raceId)!;
  const r = rng(hashStr(siteId + ":posts"));
  const posts: VillagePost[] = plan.posts.map((p, i) => {
    const x = Math.round(center.x + p.dx);
    const z = Math.round(center.z + p.dz);
    let y = Math.round(center.y);
    try {
      const top = dim.getTopmostBlock({ x, z });
      if (top && top.y < 310) y = top.y + 1;
    } catch {}
    return { tag: `vila_post:${siteId}:${i}`, role: p.role, pos: { x: x + 0.5, y, z: z + 0.5 }, name: r.pick(race.names), chainId: p.chainId };
  });
  const list = villages();
  list.push({ id: siteId, raceId: plan.raceId, center, posts });
  saveVillages(list);
  log(`vila gerada: ${siteId} (${race.name}) @ ${Math.round(center.x)},${Math.round(center.y)},${Math.round(center.z)} — ${posts.length} postos`);
}

export function registerVillage(plan: VillagePlan) {
  const def: StructureTypeDef = {
    id: "vila_" + plan.raceId,
    footprint: plan.footprint ?? 28,
    biomePrefer: plan.biomePrefer,
    build: function* (dim, center) {
      const groundY = Math.round(center.y) - 1;
      const cx = Math.round(center.x);
      const cz = Math.round(center.z);
      const lm = BUILDINGS.get(plan.landmarkBuilding);
      if (lm) {
        const origin = { x: cx - Math.floor(lm.w / 2), y: groundY, z: cz - Math.floor(lm.d / 2) };
        yield* lm.build(dim, origin, 0);
      }
      for (const bp of plan.buildings) {
        const b = BUILDINGS.get(bp.buildingId);
        if (!b) continue;
        const origin = { x: Math.round(cx + bp.dx - b.w / 2), y: groundY, z: Math.round(cz + bp.dz - b.d / 2) };
        yield* b.build(dim, origin, 0);
        const door = { x: origin.x + Math.floor(b.w / 2), y: groundY, z: origin.z - 2 };
        yield* path(dim, { x: cx, y: groundY, z: cz }, door, groundY);
      }
    },
    onDone: (center, siteId) => registerVillageRecord(plan, center, siteId),
  };
  registerStructureType(def);
}

// ---------------- manutenção dos NPCs (como realm/santuario_npcs.ts) ----------------
const ROLE_LABEL: Record<NpcRole, string> = {
  mercador: "Mercador",
  mestre: "Mestre",
  missoes: "Posto de Missões",
  morador: "Morador",
  guarda: "Guarda",
};

function npcLabel(raceId: string, post: VillagePost): string {
  const race = RACE_BY_ID.get(raceId)!;
  return `${race.color}${post.name}§r §7— ${ROLE_LABEL[post.role]}\n§8${race.plural}`;
}

function ensureNpcs() {
  const dim = world.getDimension("overworld");
  for (const v of villages()) {
    const race = RACE_BY_ID.get(v.raceId);
    if (!race) continue;
    for (const post of v.posts) {
      try {
        if (!dim.isChunkLoaded(post.pos)) continue;
        const found = dim.getEntities({ tags: [post.tag] });
        if (found.length > 1) found.slice(1).forEach((e) => e.remove());
        let e = found[0];
        if (!e) {
          e = dim.spawnEntity("fendas:npc", post.pos);
          e.addTag(post.tag);
          e.addTag("fendas_vila");
          e.addTag(`vila:${v.id}`);
          e.addTag(`vila_role:${post.role}`);
          e.triggerEvent(`fendas:set_raca_${race.idx}`);
        }
        if (!e.hasTag("fendas_fixo")) {
          e.triggerEvent("fendas:fixar");
          e.addTag("fendas_fixo");
          e.teleport(post.pos);
        }
        e.nameTag = npcLabel(v.raceId, post);
        const d = Math.hypot(e.location.x - post.pos.x, e.location.z - post.pos.z);
        if (d > 2.5) e.teleport(post.pos);
      } catch {}
    }
  }
}

// ---------------- lojas e mestre ----------------
function give(p: Player, it: ItemStack) {
  const left = p.getComponent("minecraft:inventory")?.container?.addItem(it);
  if (left) p.dimension.spawnItem(left, p.location);
}

/** compra sem UI (usado pela loja e por testes): confere reputação, preço e entrega o item */
export function tryBuyRaceShopItem(p: Player, raceId: string, itemIndex: number): string {
  const race = RACE_BY_ID.get(raceId);
  const s = race?.shop[itemIndex];
  if (!race || !s) return "§citem inexistente";
  const rep = getData(p).rep[raceId] ?? 0;
  if (s.rep && rep < s.rep) return "§creputação insuficiente";
  if (countItem(p, "fendas:pena_celeste") < s.price) return "§cpenas insuficientes";
  if (!takeItem(p, "fendas:pena_celeste", s.price)) return "§cpenas insuficientes";
  give(p, new ItemStack(s.item, s.amount));
  return "ok";
}

export async function raceShopMenu(p: Player, raceId: string): Promise<void> {
  const race = RACE_BY_ID.get(raceId)!;
  const d = getData(p);
  const rep = d.rep[raceId] ?? 0;
  const penas = countItem(p, "fendas:pena_celeste");
  const avail = race.shop.filter((s) => !s.rep || rep >= s.rep);
  const locked = race.shop.filter((s) => s.rep && rep > s.rep);
  const f = new ActionFormData().title(`Mercador — ${race.name}`).body(`§7Você tem §e${penas} Penas Celestes§7 · reputação §b${rep}/100§7.`);
  for (const s of avail) f.button(`${s.name}\n${penas >= s.price ? "§2" : "§4"}${s.price} penas`);
  for (const s of locked) f.button(`§8${s.name}\n§4requer reputação ${s.rep}`);
  f.button("§7Voltar");
  const res = await f.show(p);
  if (res.canceled || res.selection === undefined) return;
  if (res.selection >= avail.length) {
    if (res.selection < avail.length + locked.length) msg(p, "§7Reputação insuficiente para esse item.");
    return;
  }
  const s = avail[res.selection];
  if (penas < s.price) {
    msg(p, "§cPenas insuficientes.");
    return raceShopMenu(p, raceId);
  }
  const conf = await new MessageFormData().title("Confirmar compra").body(`Comprar §e${s.name}§r por ${s.price} Penas Celestes?`).button1("§aComprar").button2("§7Cancelar").show(p);
  if (conf.canceled || conf.selection !== 0) return raceShopMenu(p, raceId);
  const bought = tryBuyRaceShopItem(p, raceId, race.shop.indexOf(s));
  if (bought !== "ok") {
    msg(p, "§cPenas insuficientes.");
    return raceShopMenu(p, raceId);
  }
  msg(p, `§aComprou: ${s.name}`);
  return raceShopMenu(p, raceId);
}

function sellableSkills(raceId: string) {
  const school = RACE_SCHOOL[raceId];
  return Object.entries(SKILLS)
    .filter(([, m]) => m.school === school && !m.art)
    .map(([id, m]) => {
      const name = ABILITIES.get(id)?.name ?? id;
      const top = Math.max(0, ...Object.values(m.req).map((v) => v ?? 0));
      const price = 15 + Math.max(0, top - 8) * 2;
      return { id, name, price };
    });
}

export async function mestreMenu(p: Player, raceId: string): Promise<void> {
  const penas = countItem(p, "fendas:pena_celeste");
  const items = sellableSkills(raceId);
  const f = new ActionFormData().title("Mestre da vila").body(`§7Pergaminhos de ${SCHOOL_NAME[RACE_SCHOOL[raceId]]}. Você tem §e${penas} Penas Celestes§7.`);
  for (const it of items) f.button(`Pergaminho: ${it.name}\n${penas >= it.price ? "§2" : "§4"}${it.price} penas`);
  f.button("§7Voltar");
  const res = await f.show(p);
  if (res.canceled || res.selection === undefined || res.selection >= items.length) return;
  const it = items[res.selection];
  const bought = tryBuyMestreSkill(p, raceId, it.id);
  if (bought !== "ok") {
    msg(p, "§cPenas insuficientes.");
    return mestreMenu(p, raceId);
  }
  msg(p, `§aComprou: Pergaminho de ${it.name}`);
  return mestreMenu(p, raceId);
}

/** compra sem UI (usado pelo Mestre e por testes): confere preço e entrega o pergaminho */
export function tryBuyMestreSkill(p: Player, raceId: string, skillId: string): string {
  const it = sellableSkills(raceId).find((x) => x.id === skillId);
  if (!it) return "§chabilidade não vendida por este mestre";
  if (countItem(p, "fendas:pena_celeste") < it.price) return "§cpenas insuficientes";
  if (!takeItem(p, "fendas:pena_celeste", it.price)) return "§cpenas insuficientes";
  give(p, makeScroll(it.id, it.name));
  return "ok";
}

// ---------------- interação ----------------
function greetLine(p: Player, raceId: string): string {
  const race = RACE_BY_ID.get(raceId)!;
  const rep = getData(p).rep[raceId] ?? 0;
  const tier = rep >= 67 ? 2 : rep >= 34 ? 1 : 0;
  return `${race.color}${rand.pick(race.greet[tier])}§r §8(reputação: ${rep}/100)`;
}

function handleInteract(p: Player, rec: VillageRecord, post: VillagePost) {
  const race = RACE_BY_ID.get(rec.raceId);
  if (!race) return;
  msg(p, greetLine(p, rec.raceId));
  switch (post.role) {
    case "mercador":
      void raceShopMenu(p, rec.raceId);
      return;
    case "mestre":
      void mestreMenu(p, rec.raceId);
      return;
    case "missoes": {
      const chainId = post.chainId ?? rec.id + ":chain";
      tryTalkAdvance(p, post.tag);
      if (!chainState(p, chainId)) {
        if (CHAINS.has(chainId)) startChain(p, chainId);
        else msg(p, "§7Nada de novo por aqui, por enquanto.");
        return;
      }
      const res = tryCollectTurnIn(p, chainId);
      if (res) {
        msg(p, res);
        return;
      }
      const s = chainState(p, chainId)!;
      const def = CHAINS.get(chainId)!;
      msg(p, s.done ? "§7Obrigado por tudo que fez pela vila." : `§7${def.steps[s.step].text}`);
      return;
    }
    default:
      tryTalkAdvance(p, post.tag);
      msg(p, `${race.color}${rand.pick(race.talk)}`);
  }
}

export function startVillages() {
  system.runInterval(ensureNpcs, 20);
  world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
    const tags = ev.target.getTags();
    const roleTag = tags.find((t) => t.startsWith("vila_role:"));
    const villageTag = tags.find((t) => t.startsWith("vila:"));
    const postTag = tags.find((t) => t.startsWith("vila_post:"));
    if (!roleTag || !villageTag || !postTag) return;
    ev.cancel = true;
    const p = ev.player;
    const villageId = villageTag.slice(5);
    const rec = villages().find((v) => v.id === villageId);
    if (!rec) return;
    const post = rec.posts.find((x) => x.tag === postTag);
    if (!post) return;
    system.run(() => handleInteract(p, rec, post));
  });
}

export function allVillages(): VillageRecord[] {
  return villages();
}

// ---------------- cadeias de missões de exemplo (1 por vila placeholder) ----------------
registerChain_herdeiro();
registerChain_feerico();
function registerChain_herdeiro() {
  CHAINS.set("vila_herdeiro:chain", {
    id: "vila_herdeiro:chain",
    title: "Problemas na vila",
    steps: [
      { type: "talk", text: "Converse com um morador para saber o que aflige a vila.", npcTag: "*" },
      { type: "kill", text: "Zumbis andam rondando a vila à noite. Elimine 5.", mobMatch: "minecraft:zombie", need: 5 },
      { type: "collect", text: "Leve 3 Trigos ao posto de Missões, para ajudar no estoque de inverno.", item: "minecraft:wheat", need: 3 },
    ],
    rewardXp: 150,
    rewardItems: [["minecraft:bread", 6]],
    rewardRep: { race: "herdeiro", amount: 10 },
  });
}
function registerChain_feerico() {
  CHAINS.set("vila_feerico:chain", {
    id: "vila_feerico:chain",
    title: "O favor da Corte",
    steps: [
      { type: "talk", text: "Converse com um feérico da clareira sobre o favor pedido.", npcTag: "*" },
      { type: "kill", text: "Aranhas assustam os visitantes da clareira. Elimine 5.", mobMatch: "minecraft:spider", need: 5 },
      { type: "collect", text: "Leve 3 Bagas Brilhantes ao posto de Missões, como prova de boa vontade.", item: "minecraft:glow_berries", need: 3 },
    ],
    rewardXp: 150,
    rewardItems: [["minecraft:glow_berries", 8]],
    rewardRep: { race: "feerico", amount: 10 },
  });
}

// ---------------- vilas placeholder: Herdeiros e Feéricos ----------------
registerVillage({
  raceId: "herdeiro",
  landmarkBuilding: "herdeiro_poco",
  biomePrefer: ["plains", "meadow", "savanna"],
  buildings: [
    { buildingId: "herdeiro_casa", dx: 14, dz: 0 },
    { buildingId: "herdeiro_casa", dx: -14, dz: 0 },
    { buildingId: "herdeiro_forja", dx: 0, dz: 14 },
    { buildingId: "herdeiro_moinho", dx: 0, dz: -14 },
  ],
  posts: [
    { role: "morador", dx: 16, dz: -3 },
    { role: "morador", dx: -16, dz: -3 },
    { role: "mestre", dx: 2, dz: 16 }, // forja = mestre de técnicas
    { role: "mercador", dx: 2, dz: -16 }, // moinho = mercador
    { role: "missoes", dx: 4, dz: 4, chainId: "vila_herdeiro:chain" },
    { role: "guarda", dx: -4, dz: 4 },
  ],
});

registerVillage({
  raceId: "feerico",
  landmarkBuilding: "feerico_clareira",
  biomePrefer: ["forest", "flower", "dark_forest", "cherry"],
  buildings: [
    { buildingId: "feerico_cogumelo", dx: 14, dz: 0 },
    { buildingId: "feerico_cogumelo", dx: -14, dz: 0 },
    { buildingId: "feerico_cogumelo", dx: 0, dz: 14 },
    { buildingId: "feerico_cogumelo", dx: 0, dz: -14 },
  ],
  posts: [
    { role: "morador", dx: 16, dz: -3 },
    { role: "morador", dx: -16, dz: -3 },
    { role: "mestre", dx: 3, dz: 16 },
    { role: "mercador", dx: 3, dz: -16 },
    { role: "missoes", dx: 4, dz: 4, chainId: "vila_feerico:chain" },
    { role: "guarda", dx: -4, dz: 4 },
  ],
});
