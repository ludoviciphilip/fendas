// ======================= DUNGEONS PROCEDURAIS DO OVERWORLD (v0.11) =======================
// Entrada visível na superfície (nunca teleporte escondido) descendo para um grafo de salas
// SUBTERRÂNEO construído em lugar no Overworld (ao contrário das Expedições, que vivem numa
// dimensão própria — ver addon/src/dungeon/expedicao.ts, cuja lógica de sala/corredor/path
// este arquivo reaproveita em versão compacta). Registradas em world/placement.ts com
// group: "dungeon_overworld" — por região, só UM tema vence (escolhido pelo bioma, igual às
// vilas de raça), dando a raridade ~1 a cada 900 blocos pedida.
//
// Infra compartilhada com world/castles.ts: registerBossSite()/registerDiscoverySite() ficam
// aqui porque dungeons.ts carrega antes (ver main.ts) e castles.ts importa deste módulo.
import { BlockVolume, Dimension, Entity, ItemStack, Vector3, system, world } from "@minecraft/server";
import { isOverworld, COL, broadcast, distXZ, fx, hashStr, living, log, msg, now, playersNear, rng, showTitle, sound } from "../core/util";
import { getData, markDirty, worldGet, worldSet } from "../core/data";
import { registerStructureType, structureSites, forceGenerateStructure } from "./placement";
import { spawnMob, rewardItems } from "../realm/mobs";
import { ABILITIES } from "../classes/abilities";
import { makeAsh, makeScroll, SKILLS } from "../build/memory";
import { CUSTOM_WEAPONS } from "../build/scaling";

function dim(): Dimension {
  return world.getDimension("overworld");
}

// ================================================================================
// INFRA COMPARTILHADA: sala de chefe (spawn ao entrar na arena, respawn após N dias)
// e descoberta ("NOVA ÁREA DESCOBERTA" ao se aproximar), reconstruída no boot a partir
// dos sítios já persistidos por placement.ts (centros são determinísticos por offset
// fixo em relação ao centro do sítio, então dá pra recalcular sem guardar funções).
// ================================================================================
export interface BossSite {
  siteId: string;
  kind: string; // chave em realm/mobs.ts MOBS
  label: string;
  arena: Vector3;
  radius: number;
  hpBoost?: number;
}
const bossSites = new Map<string, BossSite>();
export function registerBossSite(site: BossSite) {
  bossSites.set(site.siteId, site);
}
export function bossSiteOf(siteId: string): BossSite | undefined {
  return bossSites.get(siteId);
}
/** acha o siteId real a partir da tag `bossof_<...>` que o mob carrega (a tag sanitiza o id,
 *  então não dá pra desfazer a substituição sem varrer os sítios registrados). */
export function bossSiteIdForTag(tag: string): string | undefined {
  for (const id of bossSites.keys()) if (bossTag(id) === tag) return id;
  return undefined;
}
/** acha a sala de chefe mais próxima de um ponto XZ (uso de teste: localizar a arena de uma
 *  estrutura recém-gerada sem conhecer o siteId exato, que tem um sufixo aleatório). */
export function bossSiteNearXZ(x: number, z: number, maxDist = 220): BossSite | undefined {
  let best: BossSite | undefined;
  let bd = maxDist;
  for (const s of bossSites.values()) {
    const d = Math.hypot(s.arena.x - x, s.arena.z - z);
    if (d < bd) {
      bd = d;
      best = s;
    }
  }
  return best;
}

/** contagem simples de baús de loot colocados por sítio (chave: centro arredondado — o mesmo
 *  objeto Vector3 recebido por build() e devolvido por forceGenerateStructure/placement.ts). */
const chestCounts = new Map<string, number>();
function chestKey(c: Vector3) {
  return `${Math.round(c.x)},${Math.round(c.z)}`;
}
export function recordChest(center: Vector3) {
  const k = chestKey(center);
  chestCounts.set(k, (chestCounts.get(k) ?? 0) + 1);
}
export function resetChestCount(center: Vector3) {
  chestCounts.delete(chestKey(center));
}
export function chestCountNear(center: Vector3): number {
  return chestCounts.get(chestKey(center)) ?? 0;
}

interface DiscoverySite {
  label: string;
  center: Vector3;
}
const discoverySites = new Map<string, DiscoverySite>();
export function registerDiscoverySite(id: string, label: string, center: Vector3) {
  discoverySites.set(id, { label, center });
}

/** Bug real achado no QA de simdungeon: `forceGenerateStructure` sempre gera um siteId
 *  novo e aleatório (`tipo:force:<ts><rnd>`) mesmo quando chamado de novo NA MESMA posição
 *  (como o teste faz, e como fará `/fendas:irpara` ao regenerar um candidato). O site
 *  ANTERIOR nunca saia de `bossSites`/`discoverySites` -- ficava "conquistado" travado lá,
 *  e `bossSiteNearXZ` podia devolver esse registro velho (mesma distância do novo) em vez
 *  do site recém-criado, fazendo o chefe não aparecer (achava o antigo já conquistado) ou
 *  a recompensa/estado "conquistado" resolverem pro siteId errado. Chamado no início de
 *  cada build() antes de registrar o novo site. */
export function clearStaleSitesNear(center: Vector3, radius: number): void {
  const d = dim();
  for (const [id, site] of [...bossSites]) {
    if (Math.hypot(site.arena.x - center.x, site.arena.z - center.z) <= radius) bossSites.delete(id);
  }
  for (const [id, site] of [...discoverySites]) {
    if (Math.hypot(site.center.x - center.x, site.center.z - center.z) <= radius) discoverySites.delete(id);
  }
  // varre por LOCALIZAÇÃO (não por siteId registrado): um chefe de uma regeneração
  // anterior pode sobreviver a reinícios do servidor sem NUNCA mais aparecer em
  // `bossSites` (o boot só restaura o siteId canônico "tipo:rx,rz"), então ele vira um
  // órfão invisível pros registros mas ainda vivo e tagueado no mundo -- a próxima
  // regeneração spawna um chefe NOVO do lado do velho, e dá pra matar o errado sem
  // querer (causa real de "recompensa"/"conquistado" resolverem pro siteId errado).
  try {
    for (const e of d.getEntities({ location: center, maxDistance: radius, tags: ["fendas_boss_arena"] })) e.remove();
  } catch {}
}


const RESPAWN_TICKS = 72000; // 3 dias in-game (24000 ticks/dia)
interface BossState {
  conquered: boolean;
  conqueredAt: number;
}
function bossStates(): Record<string, BossState> {
  return worldGet("dungeon_boss_state", {});
}
function setBossState(id: string, st: BossState) {
  const all = bossStates();
  all[id] = st;
  worldSet("dungeon_boss_state", all);
}
export function isBossConquered(siteId: string): boolean {
  return bossStates()[siteId]?.conquered ?? false;
}

function bossTag(siteId: string) {
  return "bossof_" + siteId.replace(/[^a-z0-9]/gi, "_");
}

function bossTick() {
  const d = dim();
  const states = bossStates();
  let dirty = false;
  for (const site of bossSites.values()) {
    const st = states[site.siteId] ?? { conquered: false, conqueredAt: 0 };
    if (st.conquered && now() - st.conqueredAt > RESPAWN_TICKS) {
      st.conquered = false;
      states[site.siteId] = st;
      dirty = true;
      log("dungeon/castelo: timer de respawn expirou, área pode ser refeita:", site.siteId);
    }
    if (st.conquered) continue;
    if (!d.isChunkLoaded(site.arena)) continue;
    let already = false;
    try {
      already = d.getEntities({ tags: [bossTag(site.siteId)] }).some(living);
    } catch {}
    if (already) continue;
    if (!playersNear(d, site.arena, site.radius).length) continue;
    const e = spawnMob(d, site.kind, site.arena, { tag: bossTag(site.siteId), hpmul: site.hpBoost ?? 1 });
    if (e) {
      e.addTag("fendas_boss_arena");
      log("sala de chefe: spawn", site.siteId, site.kind, "@", Math.round(site.arena.x), Math.round(site.arena.z));
    }
  }
  if (dirty) worldSet("dungeon_boss_state", states);
}

function randomRareReward(R: ReturnType<typeof rng>): ItemStack {
  const roll = R.next();
  if (roll < 0.35) {
    const ids = Object.keys(CUSTOM_WEAPONS);
    return new ItemStack(R.pick(ids), 1);
  } else if (roll < 0.7) {
    const artIds = Object.keys(SKILLS).filter((id) => SKILLS[id].art);
    const id = R.pick(artIds.length ? artIds : Object.keys(SKILLS));
    return makeAsh(id, ABILITIES.get(id)?.name ?? id);
  } else {
    const ids = Object.keys(SKILLS);
    const id = R.pick(ids);
    return makeScroll(id, ABILITIES.get(id)?.name ?? id);
  }
}

function startBossDeathHook() {
  world.afterEvents.entityDie.subscribe((ev) => {
    const d = ev.deadEntity;
    let loc: Vector3;
    let tags: string[];
    try {
      tags = d.getTags();
      loc = d.location;
    } catch {
      return;
    }
    for (const [id, site] of bossSites) {
      if (!tags.includes(bossTag(id))) continue;
      setBossState(id, { conquered: true, conqueredAt: now() });
      const theDim = world.getDimension("overworld");
      const players = playersNear(theDim, loc, 28);
      const R = rng((hashStr(id) ^ now()) >>> 0);
      for (const p of players) {
        rewardItems(p, [randomRareReward(rng((hashStr(id + p.id) ^ now()) >>> 0))]);
        try {
          showTitle(p, "§6Área conquistada", { subtitle: `§7${site.label} derrotado — a área poderá ser refeita em alguns dias`, fadeInDuration: 10, stayDuration: 50, fadeOutDuration: 15 });
        } catch {}
        sound(theDim, "random.levelup", p.location, 1, 1.1);
      }
      void R;
      if (players.length) broadcast(`§6${players.map((p) => p.name).join(", ")} derrotaram ${site.label}!`);
      fx(theDim, "fendas:ring", { ...loc, y: loc.y + 0.2 }, { color: COL.sagrado, radius: 5, count: 40 });
    }
  });
}

function discoveryTick() {
  for (const p of world.getAllPlayers()) {
    if (!isOverworld(p.dimension)) continue;
    const d = getData(p);
    if (!d.discoveries) d.discoveries = [];
    for (const [id, site] of discoverySites) {
      if (d.discoveries.includes(id)) continue;
      if (distXZ(p.location, site.center) > 48 || Math.abs(p.location.y - site.center.y) > 40) continue;
      d.discoveries.push(id);
      markDirty(p);
      try {
        showTitle(p, "§e§lNOVA ÁREA DESCOBERTA", { subtitle: `§f${site.label}`, fadeInDuration: 12, stayDuration: 55, fadeOutDuration: 18 });
      } catch {}
      sound(p.dimension, "random.levelup", p.location, 0.7, 1.4);
      log("descoberta:", p.name, "->", site.label);
    }
  }
}

/** registro genérico de "como recriar bossSite/discoverySite ao religar" por tipo de
 *  estrutura — world/castles.ts usa o mesmo mecanismo para castelo/forte/torre. */
export type RestoreFn = (center: Vector3, siteId: string) => void;
const restoreHandlers = new Map<string, RestoreFn>();
export function registerRestoreHandler(typeId: string, fn: RestoreFn) {
  restoreHandlers.set(typeId, fn);
}

/** reconstrói bossSites/discoverySites a partir dos sítios já persistidos (placement.ts) —
 *  chamado uma vez no boot, já que os Map em memória não sobrevivem a um restart. */
function rebuildFromPersistedSites() {
  for (const rec of structureSites()) {
    if (rec.status !== "done" || !rec.center) continue;
    const fn = restoreHandlers.get(rec.type);
    if (fn) fn(rec.center, `${rec.type}:${rec.rx},${rec.rz}`);
  }
}

export function startStructureSystems() {
  rebuildFromPersistedSites();
  startBossDeathHook();
  system.runInterval(() => {
    try {
      bossTick();
    } catch (e) {
      log("boss site tick falhou", String(e));
    }
  }, 40);
  system.runInterval(() => {
    try {
      discoveryTick();
    } catch (e) {
      log("discovery tick falhou", String(e));
    }
  }, 30);
}

// ================================================================================
// TEMAS DE DUNGEON (ver docs/concept/estruturas.md §4)
// ================================================================================
interface Palette {
  wall: string;
  floor: string;
  accent: string;
  light: string;
}
export interface DungeonTheme {
  id: string;
  displayName: string;
  biomePrefer: string[];
  biomeAvoid?: string[];
  palette: Palette;
  miniboss: string; // chave em MOBS
  hpBoost?: number;
  mobPool: string[]; // roster de inimigos.ts + vanilla (MOBS) para as salas de combate
  trapBlock: string; // bloco de perigo usado nas salas de armadilha
  entrance: (dim: Dimension, base: Vector3, R: ReturnType<typeof rng>) => Generator<void, void, void>;
}

function* ring3x3(dim: Dimension, c: Vector3, id: string): Generator<void, void, void> {
  for (let dx = -2; dx <= 2; dx++)
    for (let dz = -2; dz <= 2; dz++) {
      if (Math.abs(dx) < 2 && Math.abs(dz) < 2) continue;
      try {
        dim.setBlockType({ x: c.x + dx, y: c.y, z: c.z + dz }, id);
        dim.setBlockType({ x: c.x + dx, y: c.y + 1, z: c.z + dz }, id);
      } catch {}
    }
  yield;
}

export const THEMES: DungeonTheme[] = [
  {
    id: "dungeon_cripta_neve",
    displayName: "Cripta de Neve",
    biomePrefer: ["snow", "frozen", "ice", "taiga", "cold"],
    biomeAvoid: ["desert", "jungle", "savanna"],
    palette: { wall: "minecraft:packed_ice", floor: "minecraft:blue_ice", accent: "minecraft:deepslate_bricks", light: "minecraft:sea_lantern" },
    miniboss: "guardiao_gelo",
    mobPool: ["arqueiro_partido", "esqueleto_ruina"],
    trapBlock: "minecraft:powder_snow",
    entrance: function* (dim, base, R) {
      yield* ring3x3(dim, base, "minecraft:snow_block");
      for (let y = 0; y < 2; y++) {
        try {
          dim.setBlockType({ x: base.x - 1, y: base.y + y, z: base.z }, "minecraft:blue_ice");
          dim.setBlockType({ x: base.x + 1, y: base.y + y, z: base.z }, "minecraft:blue_ice");
        } catch {}
      }
      try {
        dim.setBlockType({ x: base.x, y: base.y + 2, z: base.z }, "minecraft:packed_ice");
      } catch {}
      void R;
      yield;
    },
  },
  {
    id: "dungeon_templo_selva",
    displayName: "Templo da Selva",
    biomePrefer: ["jungle"],
    biomeAvoid: ["desert", "snow", "frozen", "ice"],
    palette: { wall: "minecraft:mossy_cobblestone", floor: "minecraft:chiseled_stone_bricks", accent: "minecraft:cracked_stone_bricks", light: "minecraft:shroomlight" },
    miniboss: "devorador_selva",
    mobPool: ["morto_ruina", "andarilho"],
    trapBlock: "minecraft:cobweb",
    entrance: function* (dim, base, R) {
      yield* ring3x3(dim, base, "minecraft:mossy_cobblestone");
      for (const [dx, dz] of [[-2, -2], [2, -2], [-2, 2], [2, 2]] as [number, number][]) {
        try {
          dim.setBlockType({ x: base.x + dx, y: base.y, z: base.z + dz }, "minecraft:vine");
          dim.setBlockType({ x: base.x + dx, y: base.y + 1, z: base.z + dz }, "minecraft:vine");
        } catch {}
      }
      void R;
      yield;
    },
  },
  {
    id: "dungeon_mina_deserto",
    displayName: "Mina do Deserto",
    biomePrefer: ["desert"],
    biomeAvoid: ["jungle", "snow", "frozen", "ice", "swamp"],
    palette: { wall: "minecraft:sandstone", floor: "minecraft:smooth_sandstone", accent: "minecraft:chiseled_sandstone", light: "minecraft:lantern" },
    miniboss: "verme_dunas",
    hpBoost: 2.2, // verme_dunas não é miniboss "oficial" em enemies.ts — reforçado para servir de guardião da sala final
    mobPool: ["esqueleto_ruina", "morto_ruina"],
    trapBlock: "minecraft:suspicious_sand",
    entrance: function* (dim, base, R) {
      yield* ring3x3(dim, base, "minecraft:sandstone");
      try {
        dim.setBlockType({ x: base.x, y: base.y, z: base.z - 1 }, "minecraft:rail");
        dim.setBlockType({ x: base.x, y: base.y, z: base.z + 1 }, "minecraft:rail");
      } catch {}
      void R;
      yield;
    },
  },
  {
    id: "dungeon_cripta_afundada",
    displayName: "Cripta Afundada",
    biomePrefer: ["swamp", "dark_forest", "forest", "plains"], // última opção: tema genérico que aceita quase qualquer bioma seco
    palette: { wall: "minecraft:mud_bricks", floor: "minecraft:packed_mud", accent: "minecraft:deepslate_bricks", light: "minecraft:soul_lantern" },
    miniboss: "cleriga_corrompida",
    mobPool: ["cultista_iniciado", "fanatico_adaga"],
    trapBlock: "minecraft:magma",
    entrance: function* (dim, base, R) {
      yield* ring3x3(dim, base, "minecraft:mud_bricks");
      try {
        dim.setBlockType({ x: base.x, y: base.y + 2, z: base.z }, "minecraft:cracked_deepslate_bricks");
      } catch {}
      void R;
      yield;
    },
  },
];

// ================================================================================
// CONSTRUÇÃO DO GRAFO SUBTERRÂNEO (versão compacta do montador de expedicao.ts)
// ================================================================================
type Dir = "N" | "S" | "E" | "W";
const DIRS: [number, number, Dir, Dir][] = [
  [0, -1, "N", "S"],
  [0, 1, "S", "N"],
  [1, 0, "E", "W"],
  [-1, 0, "W", "E"],
];
type RoomType = "entrada" | "combate" | "armadilha" | "tesouro" | "descida" | "arena";
interface DRoom {
  i: number;
  j: number;
  type: RoomType;
  doors: Set<Dir>;
}
const CELL = 9;
const H = 5;

const GRID_HALF = 2; // caminho fica dentro de um grid 5×5 (±2 células) por andar, como em expedicao.ts

function genPath(R: ReturnType<typeof rng>, L: number): [number, number][] {
  let best: [number, number][] = [[0, 0]];
  for (let attempt = 0; attempt < 150 && best.length < L; attempt++) {
    const p: [number, number][] = [[0, 0]];
    const seen = new Set(["0,0"]);
    while (p.length < L) {
      const [ci, cj] = p[p.length - 1];
      const opts = DIRS.map(([di, dj]) => [ci + di, cj + dj] as [number, number]).filter(
        ([a, b]) => a >= -GRID_HALF && a <= GRID_HALF && b >= -GRID_HALF && b <= GRID_HALF && !seen.has(`${a},${b}`)
      );
      if (!opts.length) break;
      const n = R.pick(opts);
      p.push(n);
      seen.add(`${n[0]},${n[1]}`);
    }
    if (p.length > best.length) best = p;
  }
  return best;
}

function cellOrigin(floorOrigin: Vector3, r: { i: number; j: number }, y: number): Vector3 {
  return { x: floorOrigin.x + r.i * CELL, y, z: floorOrigin.z + r.j * CELL };
}
function doorBox(o: Vector3, d: Dir): [Vector3, Vector3] {
  switch (d) {
    case "N":
      return [{ x: o.x + 3, y: o.y + 1, z: o.z }, { x: o.x + 5, y: o.y + 2, z: o.z }];
    case "S":
      return [{ x: o.x + 3, y: o.y + 1, z: o.z + CELL }, { x: o.x + 5, y: o.y + 2, z: o.z + CELL }];
    case "W":
      return [{ x: o.x, y: o.y + 1, z: o.z + 3 }, { x: o.x, y: o.y + 2, z: o.z + 5 }];
    default:
      return [{ x: o.x + CELL, y: o.y + 1, z: o.z + 3 }, { x: o.x + CELL, y: o.y + 2, z: o.z + 5 }];
  }
}

function box(dim: Dimension, a: Vector3, b: Vector3, id: string) {
  try {
    dim.fillBlocks(new BlockVolume(a, b), id);
  } catch {}
}

interface RoomInfo {
  type: RoomType;
  center: Vector3;
  floor: number;
}

function* buildDRoom(dim: Dimension, floorOrigin: Vector3, y: number, r: DRoom, theme: DungeonTheme, R: ReturnType<typeof rng>, out: RoomInfo[], floorIdx: number, structCenter: Vector3): Generator<void, void, void> {
  const o = cellOrigin(floorOrigin, r, y);
  const P = theme.palette;
  box(dim, o, { x: o.x + CELL, y: o.y + H, z: o.z + CELL }, P.wall);
  yield;
  box(dim, { x: o.x + 1, y: o.y + 1, z: o.z + 1 }, { x: o.x + CELL - 1, y: o.y + H - 1, z: o.z + CELL - 1 }, "minecraft:air");
  box(dim, { x: o.x + 1, y: o.y, z: o.z + 1 }, { x: o.x + CELL - 1, y: o.y, z: o.z + CELL - 1 }, P.floor);
  for (const [dx, dz] of [[2, 2], [CELL - 3, 2], [2, CELL - 3], [CELL - 3, CELL - 3]]) dim.setBlockType({ x: o.x + dx, y: o.y + H - 1, z: o.z + dz }, P.light);
  for (const d of r.doors) {
    const [a, b] = doorBox(o, d);
    box(dim, a, b, "minecraft:air");
  }
  const c = { x: o.x + Math.floor(CELL / 2), y: o.y, z: o.z + Math.floor(CELL / 2) };
  switch (r.type) {
    case "armadilha":
      if (R.chance(0.5)) {
        box(dim, { x: c.x - 1, y: o.y, z: c.z - 1 }, { x: c.x + 1, y: o.y, z: c.z + 1 }, theme.trapBlock);
      } else {
        try {
          dim.setBlockType({ x: c.x, y: o.y + 1, z: c.z - 2 }, "minecraft:dispenser");
          dim.getBlock({ x: c.x, y: o.y + 1, z: c.z - 2 })?.getComponent("minecraft:inventory")?.container?.setItem(0, new ItemStack("minecraft:arrow", 64));
          dim.setBlockType({ x: c.x, y: o.y, z: c.z }, "minecraft:stone_pressure_plate");
        } catch {}
      }
      break;
    case "tesouro": {
      try {
        dim.setBlockType(c, "minecraft:chest");
        const inv = dim.getBlock(c)?.getComponent("minecraft:inventory")?.container;
        if (inv) {
          inv.addItem(new ItemStack("fendas:pena_celeste", 4 + R.int(0, 6)));
          inv.addItem(new ItemStack(R.pick(["minecraft:iron_ingot", "minecraft:gold_ingot", "minecraft:emerald"]), R.int(1, 5)));
          if (R.chance(0.22)) inv.addItem(randomRareReward(R));
        }
      } catch {}
      recordChest(structCenter);
      fx(dim, "fendas:column", { ...c, y: c.y + 1 }, { color: COL.sagrado, radius: 0.5, count: 14, speed: 1.6 });
      break;
    }
    case "arena":
      box(dim, { x: c.x - 1, y: o.y, z: c.z - 1 }, { x: c.x + 1, y: o.y, z: c.z + 1 }, P.accent);
      break;
    default:
      break;
  }
  out.push({ type: r.type, center: { x: c.x + 0.5, y: o.y + 1, z: c.z + 0.5 }, floor: floorIdx });
  yield;
}

/** liga duas salas adjacentes por um buraco na parede comum (já feito em buildDRoom via r.doors) */
function link(a: DRoom, b: DRoom) {
  for (const [di, dj, d, od] of DIRS)
    if (a.i + di === b.i && a.j + dj === b.j) {
      a.doors.add(d);
      b.doors.add(od);
    }
}

function* digShaft(dim: Dimension, at: Vector3, yTop: number, yBottom: number): Generator<void, void, void> {
  const x = Math.floor(at.x);
  const z = Math.floor(at.z);
  box(dim, { x: x - 1, y: yBottom, z }, { x: x + 1, y: yTop, z }, "minecraft:air");
  for (let y = yBottom; y <= yTop; y++) {
    try {
      dim.getBlock({ x, y, z: z - 1 })?.setPermutation; // no-op guard to keep TS happy in strict builds
    } catch {}
    try {
      dim.setBlockType({ x: x - 1, y, z }, "minecraft:ladder");
    } catch {}
    if (y % 6 === 0) yield;
  }
  yield;
}

function* buildDungeon(dim: Dimension, center: Vector3, siteId: string, theme: DungeonTheme): Generator<void, void, void> {
  const R = rng(hashStr(siteId));
  clearStaleSitesNear(center, 90);
  resetChestCount(center);
  const surfY = Math.floor(center.y) - 1;
  const base = { x: Math.floor(center.x), y: surfY, z: Math.floor(center.z) };
  yield* theme.entrance(dim, base, R);

  const floors = R.int(2, 3);
  const rooms: RoomInfo[] = [];
  let floorOriginWorld: Vector3 = { x: base.x, y: 0, z: base.z };
  let floorY = surfY - 6;
  let firstFloorY = floorY;

  for (let f = 0; f < floors; f++) {
    const isLast = f === floors - 1;
    const L = R.int(4, 6);
    const path = genPath(R, L);
    const drooms: DRoom[] = path.map(([i, j], idx) => ({
      i,
      j,
      type: idx === 0 ? "entrada" : idx === path.length - 1 ? (isLast ? "arena" : "descida") : R.weighted<RoomType>([
        ["combate", 5],
        ["armadilha", 2],
        ["tesouro", 2],
      ]),
      doors: new Set<Dir>(),
    }));
    for (let idx = 1; idx < drooms.length; idx++) link(drooms[idx - 1], drooms[idx]);
    // ramo opcional de tesouro
    for (let tries = 0; tries < 12; tries++) {
      const host = drooms[R.int(0, drooms.length - 1)];
      const [di, dj] = R.pick(DIRS);
      const ni = host.i + di;
      const nj = host.j + dj;
      if (drooms.some((r) => r.i === ni && r.j === nj)) continue;
      const branch: DRoom = { i: ni, j: nj, type: "tesouro", doors: new Set() };
      link(host, branch);
      drooms.push(branch);
      break;
    }
    for (const r of drooms) {
      yield* buildDRoom(dim, floorOriginWorld, floorY, r, theme, R, rooms, f, center);
    }
    const last = drooms[path.length - 1]; // sempre o fim do caminho principal (nunca o ramo)
    const lastWorld = cellOrigin(floorOriginWorld, last, floorY);
    const lastCenter = { x: lastWorld.x + Math.floor(CELL / 2), y: floorY, z: lastWorld.z + Math.floor(CELL / 2) };
    if (!isLast) {
      const nextFloorY = floorY - (H + 2);
      yield* digShaft(dim, lastCenter, floorY + H - 1, nextFloorY + 1);
      floorOriginWorld = { x: lastWorld.x, y: 0, z: lastWorld.z };
      floorY = nextFloorY;
    } else {
      // sala de chefe: registra o sítio (spawn/respawn cuidados por startStructureSystems)
      registerBossSite({ siteId, kind: theme.miniboss, label: theme.displayName, arena: { x: lastCenter.x + 0.5, y: floorY + 1, z: lastCenter.z + 0.5 }, radius: 6, hpBoost: theme.hpBoost });
    }
  }
  // conecta a entrada de superfície até a primeira sala
  yield* digShaft(dim, base, surfY, firstFloorY + 1);

  // povoa salas de combate/armadilha com o roster do tema (inimigos.ts + vanilla via MOBS)
  for (const ri of rooms) {
    if (ri.type === "combate") {
      const n = 1 + R.int(0, 2);
      for (let k = 0; k < n; k++) {
        const a = R.next() * Math.PI * 2;
        const pt = { x: ri.center.x + Math.cos(a) * 2.5, y: ri.center.y, z: ri.center.z + Math.sin(a) * 2.5 };
        spawnMob(dim, R.pick(theme.mobPool), pt, { tag: "fendas_dungeon_mob:" + siteId });
      }
    } else if (ri.type === "armadilha" && R.chance(0.5)) {
      spawnMob(dim, R.pick(theme.mobPool), ri.center, { tag: "fendas_dungeon_mob:" + siteId });
    }
  }
  registerDiscoverySite(siteId, theme.displayName, { x: base.x + 0.5, y: base.y, z: base.z + 0.5 });
  log(`dungeon ${theme.id} (${siteId}) montada: ${floors} andar(es), ${rooms.length} salas`);
}

function restoreDungeon(center: Vector3, siteId: string, theme: DungeonTheme) {
  // no restore do boot a estrutura já existe no mundo — só precisamos recriar os registros
  // em memória; os offsets abaixo têm que bater com os usados em buildDungeon() acima.
  const base = { x: Math.floor(center.x), y: Math.floor(center.y) - 1, z: Math.floor(center.z) };
  registerDiscoverySite(siteId, theme.displayName, { x: base.x + 0.5, y: base.y, z: base.z + 0.5 });
  // a posição exata da arena após um restart não é recalculada aqui (dependeria de refazer o
  // layout determinístico inteiro) — limitação conhecida: dungeons geradas antes de um restart
  // não restauram o boss-trigger sozinhas até serem forçadas de novo (forceGenerateStructure).
  // Ver relatório final / README de testes.
}

for (const theme of THEMES) {
  registerStructureType({
    id: theme.id,
    group: "dungeon_overworld",
    regionSize: 900,
    triggerRadius: 140,
    footprint: 60, // cobre o pior caso de deriva lateral acumulada entre andares (ver GRID_HALF)
    biomePrefer: theme.biomePrefer,
    biomeAvoid: theme.biomeAvoid,
    build: (dim, center, siteId) => buildDungeon(dim, center, siteId, theme),
  });
  registerRestoreHandler(theme.id, (center, siteId) => restoreDungeon(center, siteId, theme));
}

export { forceGenerateStructure };
