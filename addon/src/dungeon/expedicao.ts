import { BlockPermutation, BlockVolume, Dimension, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { worldGet, worldSet } from "../core/data";
import { COL, DIM_EXP, alive, fx, broadcast, living, log, msg, now, particle, playersNear, ring, rng, sound, showTitle } from "../core/util";
import { KeyInfo, MODIFIERS, makeKey } from "../core/items";
import { awaitJob, setExpFallHandler, toSantuario, withArea } from "../realm/arquipelago";
import { rewardItems, spawnMob } from "../realm/mobs";
import { chanceRara } from "../combat/pressagio";
import { lutou } from "../combat/xp";
import { addXp, getRT, maxMp, maxSt, xpPenalty } from "../combat/state";
import { getData } from "../core/data";

export type RoomType = "entrada" | "combate" | "elite" | "plataformas" | "armadilha" | "puzzle" | "tesouro" | "descanso" | "guardiao";
type Dir = "N" | "S" | "E" | "W";

interface Room {
  k: number;
  i: number;
  j: number;
  type: RoomType;
  doors: Set<Dir>;
  entered: boolean;
  cleared: boolean;
  sealed: boolean;
  wave: number;
  order?: number[];
  step?: number;
  levers?: Vector3[];
  mimic?: boolean;
  rested: Set<string>;
}

export interface Expedition {
  id: string;
  slot: number;
  origin: Vector3;
  lvl: number;
  mods: string[];
  seed: number;
  party: string[];
  rooms: Room[];
  grid: Map<string, Room>;
  start: number;
  done: boolean;
  doneAt: number;
  absentTicks: number;
  palette: Palette;
}

interface Palette {
  wall: string;
  floor: string;
  light: string;
  accent: string;
}
const PALETTES: Palette[] = [
  { wall: "minecraft:stone_bricks", floor: "minecraft:polished_andesite", light: "minecraft:sea_lantern", accent: "minecraft:mossy_stone_bricks" },
  { wall: "minecraft:quartz_bricks", floor: "minecraft:smooth_quartz", light: "minecraft:sea_lantern", accent: "minecraft:light_blue_stained_glass" },
  { wall: "minecraft:deepslate_bricks", floor: "minecraft:polished_deepslate", light: "minecraft:shroomlight", accent: "minecraft:cracked_deepslate_bricks" },
  { wall: "minecraft:prismarine_bricks", floor: "minecraft:dark_prismarine", light: "minecraft:sea_lantern", accent: "minecraft:prismarine" },
];

const CELL = 16;
const H = 10;
const GRID = 5;
const MOB_POOL = ["morto_ruina", "esqueleto_ruina", "andarilho", "brisante", "arqueiro_partido"];

const exps = new Map<string, Expedition>();
export const expeditions = () => [...exps.values()];

export const expHooks: ((players: Player[], e: Expedition) => void)[] = [];

const key = (i: number, j: number) => `${i},${j}`;
const dimE = () => world.getDimension(DIM_EXP);

function cellOrigin(e: Expedition, r: Room): Vector3 {
  return { x: e.origin.x + r.i * CELL, y: e.origin.y, z: e.origin.z + r.j * CELL };
}
function roomCenter(e: Expedition, r: Room): Vector3 {
  const o = cellOrigin(e, r);
  return { x: o.x + 8.5, y: o.y + 1, z: o.z + 8.5 };
}

// ---------------- layout ----------------
export function planLayout(lvl: number, seed: number) {
  const R = rng(seed);
  const L = Math.min(12, 5 + lvl);
  const dirs: [number, number, Dir, Dir][] = [
    [0, -1, "N", "S"],
    [0, 1, "S", "N"],
    [1, 0, "E", "W"],
    [-1, 0, "W", "E"],
  ];
  let path: [number, number][] = [];
  for (let attempt = 0; attempt < 400 && path.length < L; attempt++) {
    const start: [number, number] = [R.int(0, GRID - 1), R.int(0, GRID - 1)];
    const p: [number, number][] = [start];
    const seen = new Set([key(...start)]);
    while (p.length < L) {
      const [ci, cj] = p[p.length - 1];
      const opts = dirs.map(([di, dj]) => [ci + di, cj + dj] as [number, number]).filter(([a, b]) => a >= 0 && b >= 0 && a < GRID && b < GRID && !seen.has(key(a, b)));
      if (!opts.length) break;
      const n = R.pick(opts);
      p.push(n);
      seen.add(key(...n));
    }
    if (p.length > path.length) path = p;
  }
  const rooms: Room[] = [];
  const grid = new Map<string, Room>();
  const mk = (i: number, j: number, type: RoomType): Room => {
    const r: Room = { k: rooms.length, i, j, type, doors: new Set(), entered: false, cleared: false, sealed: false, wave: 0, rested: new Set() };
    rooms.push(r);
    grid.set(key(i, j), r);
    return r;
  };
  const link = (a: Room, b: Room) => {
    for (const [di, dj, d, od] of dirs)
      if (a.i + di === b.i && a.j + dj === b.j) {
        a.doors.add(d);
        b.doors.add(od);
      }
  };
  const mid = Math.floor(path.length / 2);
  path.forEach(([i, j], idx) => {
    let t: RoomType;
    if (idx === 0) t = "entrada";
    else if (idx === path.length - 1) t = "guardiao";
    else if (idx === mid) t = "descanso";
    else
      t = R.weighted<RoomType>([
        ["combate", 5],
        ["elite", lvl >= 2 ? 2 : 0.5],
        ["plataformas", 2],
        ["armadilha", 2],
      ]);
    const r = mk(i, j, t);
    if (idx > 0) link(rooms[idx - 1], r);
  });
  // ramos
  const branches = lvl >= 3 ? 2 : 1;
  for (let b = 0; b < branches; b++) {
    for (let tries = 0; tries < 20; tries++) {
      const host = rooms[R.int(1, Math.max(1, path.length - 2))];
      const [di, dj] = R.pick(dirs);
      const ni = host.i + di;
      const nj = host.j + dj;
      if (ni < 0 || nj < 0 || ni >= GRID || nj >= GRID || grid.has(key(ni, nj))) continue;
      const r = mk(ni, nj, R.chance(0.55) ? "tesouro" : "puzzle");
      link(host, r);
      break;
    }
  }
  return { rooms, grid, palette: R.pick(PALETTES), rand: R };
}

// ---------------- construção ----------------
function doorBox(o: Vector3, d: Dir): [Vector3, Vector3] {
  switch (d) {
    case "N":
      return [{ x: o.x + 7, y: o.y + 1, z: o.z }, { x: o.x + 9, y: o.y + 3, z: o.z }];
    case "S":
      return [{ x: o.x + 7, y: o.y + 1, z: o.z + CELL }, { x: o.x + 9, y: o.y + 3, z: o.z + CELL }];
    case "W":
      return [{ x: o.x, y: o.y + 1, z: o.z + 7 }, { x: o.x, y: o.y + 3, z: o.z + 9 }];
    default:
      return [{ x: o.x + CELL, y: o.y + 1, z: o.z + 7 }, { x: o.x + CELL, y: o.y + 3, z: o.z + 9 }];
  }
}

function setDoors(e: Expedition, r: Room, block: string) {
  const dim = dimE();
  const o = cellOrigin(e, r);
  for (const d of r.doors) {
    const [a, b] = doorBox(o, d);
    try {
      dim.fillBlocks(new BlockVolume(a, b), block);
    } catch {}
  }
  r.sealed = block !== "minecraft:air";
}

const LEVER_COLORS = ["minecraft:red_wool", "minecraft:lime_wool", "minecraft:blue_wool"];

function* buildRoom(e: Expedition, r: Room, R: ReturnType<typeof rng>): Generator<void, void, void> {
  const dim = dimE();
  const o = cellOrigin(e, r);
  const P = e.palette;
  const box = (a: Vector3, b: Vector3, id: string) => dim.fillBlocks(new BlockVolume(a, b), id);
  box(o, { x: o.x + CELL, y: o.y + H, z: o.z + CELL }, P.wall);
  yield;
  box({ x: o.x + 1, y: o.y + 1, z: o.z + 1 }, { x: o.x + CELL - 1, y: o.y + H - 1, z: o.z + CELL - 1 }, "minecraft:air");
  box({ x: o.x + 1, y: o.y, z: o.z + 1 }, { x: o.x + CELL - 1, y: o.y, z: o.z + CELL - 1 }, P.floor);
  // detalhes nas paredes
  for (let k = 0; k < 6; k++) {
    const side = R.int(0, 3);
    const t = R.int(2, CELL - 2);
    const y = o.y + R.int(1, 5);
    const pos = side === 0 ? { x: o.x + t, y, z: o.z } : side === 1 ? { x: o.x + t, y, z: o.z + CELL } : side === 2 ? { x: o.x, y, z: o.z + t } : { x: o.x + CELL, y, z: o.z + t };
    dim.setBlockType(pos, P.accent);
  }
  for (const [dx, dz] of [[4, 4], [12, 4], [4, 12], [12, 12]]) dim.setBlockType({ x: o.x + dx, y: o.y + H, z: o.z + dz }, P.light);
  yield;
  for (const d of r.doors) {
    const [a, b] = doorBox(o, d);
    box(a, b, "minecraft:air");
  }
  const c = { x: o.x + 8, y: o.y, z: o.z + 8 };
  switch (r.type) {
    case "entrada":
    case "guardiao":
      if (r.type === "entrada") box({ x: c.x - 1, y: c.y, z: c.z - 1 }, { x: c.x + 1, y: c.y, z: c.z + 1 }, "minecraft:light_blue_glazed_terracotta");
      else box({ x: c.x - 2, y: c.y, z: c.z - 2 }, { x: c.x + 2, y: c.y, z: c.z + 2 }, "minecraft:chiseled_stone_bricks");
      break;
    case "plataformas": {
      box({ x: o.x + 2, y: o.y, z: o.z + 2 }, { x: o.x + CELL - 2, y: o.y, z: o.z + CELL - 2 }, "minecraft:air");
      box({ x: c.x - 1, y: c.y, z: c.z - 1 }, { x: c.x + 1, y: c.y, z: c.z + 1 }, P.floor);
      for (const d of r.doors) {
        const [a] = doorBox(o, d);
        const sx = Math.sign(c.x - a.x);
        const sz = Math.sign(c.z - (a.z + (d === "W" || d === "E" ? 1 : 0)));
        for (let s = 2; s <= 6; s += 2) {
          const px = d === "W" || d === "E" ? a.x + sx * s : c.x + R.int(-1, 1);
          const pz = d === "N" || d === "S" ? a.z + sz * s : c.z + R.int(-1, 1);
          box({ x: px, y: c.y, z: pz }, { x: px + 1, y: c.y, z: pz + 1 }, P.floor);
        }
      }
      break;
    }
    case "armadilha":
      for (let z = o.z + 3; z <= o.z + CELL - 3; z += 4) box({ x: o.x + 1, y: o.y, z }, { x: o.x + CELL - 1, y: o.y, z }, "minecraft:magma");
      break;
    case "puzzle": {
      const order = [0, 1, 2];
      for (let k = 2; k > 0; k--) {
        const m = R.int(0, k);
        [order[k], order[m]] = [order[m], order[k]];
      }
      r.order = order;
      r.step = 0;
      r.levers = [];
      for (let k = 0; k < 3; k++) {
        const lp = { x: o.x + 5 + k * 3, y: o.y + 1, z: o.z + 9 };
        dim.setBlockType({ ...lp, y: o.y }, LEVER_COLORS[k]);
        try {
          dim.getBlock(lp)?.setPermutation(BlockPermutation.resolve("minecraft:lever", { lever_direction: "up_north_south", open_bit: false }));
        } catch (err) {
          log("alavanca", String(err));
        }
        r.levers.push(lp);
        // pista na parede norte (ordem da esquerda para a direita)
        dim.setBlockType({ x: o.x + 6 + k * 2, y: o.y + 5, z: o.z + 1 }, LEVER_COLORS[order[k]]);
      }
      dim.setBlockType({ x: o.x + 8, y: o.y + 6, z: o.z + 1 }, "minecraft:glowstone");
      break;
    }
    case "tesouro":
      r.mimic = R.chance(0.15);
      placeChest(e, r, R);
      break;
    case "descanso":
      dim.setBlockType({ x: c.x, y: c.y + 1, z: c.z }, "minecraft:campfire");
      for (const [dx, dz] of [[-2, 0], [2, 0], [0, -2], [0, 2]]) dim.setBlockType({ x: c.x + dx, y: c.y + 1, z: c.z + dz }, "minecraft:oak_log");
      break;
  }
  yield;
}

function lootFor(p: Player, lvl: number, R: ReturnType<typeof rng>): ItemStack[] {
  const out: ItemStack[] = [new ItemStack("fendas:pena_celeste", 3 + lvl * 2 + R.int(0, 3))];
  const pool: [string, number, number][] = [
    ["minecraft:iron_ingot", 3, 8],
    ["minecraft:gold_ingot", 2, 6],
    ["minecraft:diamond", 1, Math.max(1, Math.floor(lvl / 2))],
    ["minecraft:emerald", 2, 6],
    ["minecraft:golden_apple", 1, 2],
    ["minecraft:ender_pearl", 1, 3],
    ["fendas:cristal_brisa", 1, 4],
    ["minecraft:experience_bottle", 3, 8],
  ];
  for (let k = 0; k < 2 + Math.floor(lvl / 3); k++) {
    const [id, lo, hi] = R.pick(pool);
    out.push(new ItemStack(id, R.int(lo, hi)));
  }
  if (lvl >= 4 && R.chance(chanceRara(p, 0.08 * lvl))) out.push(new ItemStack("minecraft:netherite_scrap", 1));
  return out;
}

// ---------------- baús compartilhados ----------------
// Cada membro do grupo abre o MESMO baú e recebe a própria rolagem de loot (nada de "quem chegar primeiro").
interface SharedChest {
  exp: string;
  lvl: number;
  seed: number;
  room: Room;
  claimed: Set<string>;
}
const chests = new Map<string, SharedChest>();
export const isSharedChest = (v: Vector3) => chests.has(ckey(v));
export const sharedChestAt = (v: Vector3) => chests.get(ckey(v));
const ckey = (v: Vector3) => `${Math.floor(v.x)},${Math.floor(v.y)},${Math.floor(v.z)}`;

function placeChest(e: Expedition, r: Room, R: ReturnType<typeof rng>) {
  const dim = dimE();
  const c = roomCenter(e, r);
  const pos = { x: Math.floor(c.x), y: Math.floor(c.y), z: Math.floor(c.z) };
  dim.setBlockType(pos, "minecraft:chest");
  chests.set(ckey(pos), { exp: e.id, lvl: e.lvl, seed: R.int(0, 0x7fffffff), room: r, claimed: new Set() });
  fx(dim, "fendas:column", pos, { color: COL.sagrado, radius: 0.6, count: 20, speed: 2 });
}

function hashId(s: string) {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
}

export function openSharedChest(p: Player, pos: Vector3, ch: SharedChest) {
  const e = exps.get(ch.exp);
  if (ch.room.mimic && e) {
    ch.room.mimic = false;
    spawnWave(e, ch.room, 1, ["andarilho"], { name: "§5Mímico", hpmul: 2 });
    for (const pl of dimE().getPlayers({ location: pos, maxDistance: 40 })) msg(pl, "§5O baú tinha dentes! §7Derrotem o Mímico e o baú continua aí.");
    return;
  }
  if (ch.claimed.has(p.id)) {
    p.onScreenDisplay.setActionBar("§7Você já pegou a sua parte deste baú.");
    return;
  }
  ch.claimed.add(p.id);
  const items = lootFor(p, ch.lvl, rng((ch.seed ^ hashId(p.id)) >>> 0));
  rewardItems(p, items);
  const at = { x: pos.x + 0.5, y: pos.y + 1, z: pos.z + 0.5 };
  fx(p.dimension, "fendas:burst", at, { color: COL.sagrado, count: 24, speed: 3 });
  fx(p.dimension, "fendas:mote", at, { color: COL.branco, count: 10, speed: 1 });
  sound(p.dimension, "random.chestopen", at, 0.8, 1);
  sound(p.dimension, "random.orb", at, 0.6, 1.3);
  const names = items.map((it) => `${it.amount}× ${it.typeId.replace(/^\w+:/, "").replace(/_/g, " ")}`).join("§7, §f");
  msg(p, `§6Sua parte do baú: §f${names}`);
  const party = e?.party.length ?? 1;
  const left = Math.max(0, party - ch.claimed.size);
  p.onScreenDisplay.setActionBar(left ? `§eLoot compartilhado: §7faltam ${left} do grupo abrirem` : "§aTodo o grupo pegou sua parte.");
}

// ---------------- início ----------------
function scaling(e: Expedition) {
  const n = Math.max(1, e.party.length);
  return {
    hpmul: (1 + 0.15 * e.lvl) * (1 + 0.35 * (n - 1)) * (e.mods.includes("blindados") ? 1.3 : 1),
    dmgmul: 1 + 0.1 * e.lvl,
  };
}

let building = false;

export async function startExpedition(party: Player[], info: KeyInfo): Promise<boolean> {
  if (building) {
    for (const p of party) msg(p, "§7Outra expedição está sendo montada. Tente em alguns segundos.");
    return false;
  }
  building = true;
  try {
    const slot = worldGet<number>("exp_slot", 0);
    worldSet("exp_slot", (slot + 1) % 1024);
    const origin = { x: (slot % 32) * 512 + 256, y: 64, z: Math.floor(slot / 32) * 512 + 256 };
    const plan = planLayout(info.lvl, info.seed);
    const e: Expedition = {
      id: "e" + slot,
      slot,
      origin,
      lvl: info.lvl,
      mods: info.mods,
      seed: info.seed,
      party: party.map((p) => p.id),
      rooms: plan.rooms,
      grid: plan.grid,
      start: now(),
      done: false,
      doneAt: 0,
      absentTicks: 0,
      palette: plan.palette,
    };
    const dim = dimE();
    const t0 = Date.now();
    await withArea(dim, "fendas_exp_" + slot, { x: origin.x - 2, y: origin.y - 2, z: origin.z - 2 }, { x: origin.x + GRID * CELL + 2, y: origin.y + H + 2, z: origin.z + GRID * CELL + 2 }, async () => {
      // limpa sobras de uma expedição antiga neste slot
      await awaitJob(
        (function* () {
          for (let i = 0; i < GRID; i++)
            for (let j = 0; j < GRID; j++) {
              const o = { x: origin.x + i * CELL, y: origin.y, z: origin.z + j * CELL };
              dim.fillBlocks(new BlockVolume(o, { x: o.x + CELL, y: o.y + H, z: o.z + CELL }), "minecraft:air");
              yield;
            }
        })()
      );
      await awaitJob(
        (function* () {
          for (const r of e.rooms) yield* buildRoom(e, r, plan.rand);
        })()
      );
    });
    exps.set(e.id, e);
    log(`expedição ${e.id} Nv${e.lvl} montada: ${e.rooms.length} salas em ${((Date.now() - t0) / 1000).toFixed(1)} s`, e.rooms.map((r) => r.type).join(","));
    const entrance = e.rooms[0];
    const c = roomCenter(e, entrance);
    for (const p of party) {
      try {
        p.teleport({ x: c.x + 2.5, y: c.y, z: c.z }, { dimension: dim });
        if (e.mods.includes("sem_folego")) p.addTag("fendas_sem_folego");
        showTitle(p, `§bExpedição Nv ${e.lvl}`, {
          subtitle: e.mods.length ? "§c" + e.mods.map((m) => MODIFIERS[m].name).join(" · ") : "§7Ruínas Celestes",
          fadeInDuration: 10,
          stayDuration: 60,
          fadeOutDuration: 20,
        });
      } catch {}
    }
    return true;
  } catch (err) {
    log("falha ao montar expedição", String(err));
    return false;
  } finally {
    building = false;
  }
}

// ---------------- execução ----------------
function roomOf(e: Expedition, loc: Vector3): Room | undefined {
  const i = Math.floor((loc.x - e.origin.x) / CELL);
  const j = Math.floor((loc.z - e.origin.z) / CELL);
  const r = e.grid.get(key(i, j));
  if (!r) return undefined;
  const o = cellOrigin(e, r);
  // dentro do miolo (evita disparar na porta)
  if (loc.x < o.x + 1.5 || loc.x > o.x + CELL - 0.5 || loc.z < o.z + 1.5 || loc.z > o.z + CELL - 0.5) return undefined;
  return r;
}

/** os dois dentro da mesma expedição (pausa do PvP) */
export const mesmaExpedicao = (a: Player, b: Player) => a.dimension.id === DIM_EXP && b.dimension.id === DIM_EXP && !!expOf(a) && expOf(a) === expOf(b);

function expOf(p: Player): Expedition | undefined {
  for (const e of exps.values()) if (e.party.includes(p.id)) return e;
  // jogador entrou depois (ex.: reconexão) — acha pela posição
  for (const e of exps.values()) {
    const l = p.location;
    if (l.x >= e.origin.x - 4 && l.x <= e.origin.x + GRID * CELL + 4 && l.z >= e.origin.z - 4 && l.z <= e.origin.z + GRID * CELL + 4) return e;
  }
  return undefined;
}

function spawnPoints(e: Expedition, r: Room, n: number): Vector3[] {
  const c = roomCenter(e, r);
  const out: Vector3[] = [];
  for (let k = 0; k < n; k++) {
    const a = (k / n) * Math.PI * 2 + Math.random();
    const rr = 3 + Math.random() * 3.5;
    out.push({ x: c.x + Math.cos(a) * rr, y: c.y, z: c.z + Math.sin(a) * rr });
  }
  return out;
}

const roomTag = (e: Expedition, r: Room) => `${e.id}_r${r.k}`;

function spawnWave(e: Expedition, r: Room, count: number, kinds: string[], extra?: { name?: string; hpmul?: number }) {
  const dim = dimE();
  const { hpmul, dmgmul } = scaling(e);
  for (const pt of spawnPoints(e, r, count)) {
    particle(dim, "minecraft:large_explosion", pt);
    spawnMob(dim, kinds[Math.floor(Math.random() * kinds.length)], pt, { hpmul: hpmul * (extra?.hpmul ?? 1), dmgmul, tag: roomTag(e, r), name: extra?.name });
  }
  for (const pl of dim.getEntities({ tags: [roomTag(e, r)] })) pl.addTag("exp_mob");
}

function roomMobs(e: Expedition, r: Room) {
  try {
    return dimE().getEntities({ tags: [roomTag(e, r)] }).filter(living);
  } catch {
    return [];
  }
}

function onEnter(e: Expedition, r: Room, p: Player) {
  r.entered = true;
  const n = Math.max(1, e.party.length);
  switch (r.type) {
    case "combate":
      setDoors(e, r, "minecraft:iron_bars");
      spawnWave(e, r, 2 + Math.floor(e.lvl / 2) + n, MOB_POOL);
      r.wave = 1;
      msg(p, "§cEmboscada! §7As portas se fecharam.");
      break;
    case "elite":
      setDoors(e, r, "minecraft:iron_bars");
      spawnWave(e, r, 1, [e.lvl >= 5 ? "andarilho" : "sentinela"], { name: "§cElite das Ruínas", hpmul: 3 });
      r.wave = 1;
      break;
    case "guardiao":
      setDoors(e, r, "minecraft:iron_bars");
      spawnWave(e, r, 1, [e.lvl >= 6 ? "colosso" : "guardiao"], { name: `§4Guardião Nv ${e.lvl}` });
      spawnWave(e, r, Math.floor(e.lvl / 3), MOB_POOL);
      r.wave = 1;
      for (const pl of playersNear(dimE(), p.location, 40))
        try {
          showTitle(pl, "§4Guardião", { subtitle: "§7Derrote-o para concluir a expedição", fadeInDuration: 5, stayDuration: 40, fadeOutDuration: 10 });
        } catch {}
      break;
    case "armadilha":
      spawnWave(e, r, 2, ["esqueleto_ruina"]);
      r.cleared = true;
      msg(p, "§6Cuidado com o chão quente e com as rajadas.");
      break;
    case "puzzle":
      msg(p, "§eAs cores na parede indicam a ordem das alavancas (da esquerda para a direita).");
      break;
    default:
      r.cleared = true;
  }
}

function completeRoom(e: Expedition, r: Room) {
  r.cleared = true;
  setDoors(e, r, "minecraft:air");
  sound(dimE(), "random.levelup", roomCenter(e, r), 0.6, 1.4);
  if (r.type === "guardiao") completeExpedition(e, r);
}

function completeExpedition(e: Expedition, r: Room) {
  if (e.done) return;
  e.done = true;
  e.doneAt = now();
  const dim = dimE();
  const c = roomCenter(e, r);
  const o = cellOrigin(e, r);
  dim.fillBlocks(new BlockVolume({ x: o.x + 7, y: o.y, z: o.z + 11 }, { x: o.x + 9, y: o.y, z: o.z + 13 }), "minecraft:light_blue_glazed_terracotta");
  placeChest(e, r, rng(e.seed ^ 0xbeef));
  const elapsedMin = (now() - e.start) / 1200;
  const timed = e.mods.includes("tempo") && elapsedMin <= 8 + 2 * e.lvl;
  const bonus = 1 + e.mods.reduce((s, m) => s + (m === "tempo" ? (timed ? MODIFIERS[m].bonus : 0) : MODIFIERS[m].bonus), 0);
  const players = dim.getPlayers({ location: c, maxDistance: 120 }).filter((p) => expOf(p) === e);
  for (const p of players) {
    // só quem lutou há pouco: ficar parado na entrada não rende
    if (lutou(p, 3600)) addXp(p, (100 + 60 * e.lvl) * bonus, "Expedição");
    rewardItems(p, [new ItemStack("fendas:pena_celeste", Math.round((4 + 2 * e.lvl) * bonus)), makeKey(Math.min(10, e.lvl + 1))]);
    try {
      showTitle(p, "§aExpedição concluída", {
        subtitle: `§7${((now() - e.start) / 1200).toFixed(1)} min${timed ? " §a(no tempo!)" : ""} · pise no portal azul para voltar`,
        fadeInDuration: 10,
        stayDuration: 70,
        fadeOutDuration: 20,
      });
    } catch {}
  }
  for (const h of expHooks) h(players, e);
  broadcast(`§b${players.map((p) => p.name).join(", ")} concluíram uma Expedição Nv ${e.lvl}.`);
}

function cleanup(e: Expedition) {
  exps.delete(e.id);
  for (const [k, ch] of chests) if (ch.exp === e.id) chests.delete(k);
  const dim = dimE();
  const o = e.origin;
  void withArea(dim, "fendas_expc_" + e.slot, { x: o.x - 2, y: o.y - 2, z: o.z - 2 }, { x: o.x + GRID * CELL + 2, y: o.y + H + 2, z: o.z + GRID * CELL + 2 }, async () => {
    try {
      for (const ent of dim.getEntities({ location: { x: o.x + 40, y: o.y + 5, z: o.z + 40 }, maxDistance: 70 }))
        if (ent.typeId !== "minecraft:player") ent.remove();
    } catch {}
    await awaitJob(
      (function* () {
        for (const r of e.rooms) {
          const c = cellOrigin(e, r);
          dim.fillBlocks(new BlockVolume(c, { x: c.x + CELL, y: c.y + H, z: c.z + CELL }), "minecraft:air");
          yield;
        }
      })()
    );
  });
  log("expedição limpa:", e.id);
}

function leave(p: Player) {
  p.removeTag("fendas_sem_folego");
  void toSantuario(p);
}

const lastSafe = new Map<string, Vector3>();
let tickN = 0;

function tick() {
  tickN++;
  const dim = dimE();
  const players = dim.getPlayers();
  // jogadores perdidos na dimensão (servidor reiniciou etc.)
  for (const p of players) if (!expOf(p)) leave(p);

  for (const e of [...exps.values()]) {
    const inside = players.filter((p) => expOf(p) === e);
    if (!inside.length) {
      e.absentTicks += 10;
      if (e.absentTicks > (e.done ? 200 : 2400)) cleanup(e);
      continue;
    }
    e.absentTicks = 0;
    for (const p of inside) {
      const l = p.location;
      // queda no vazio
      if (l.y < e.origin.y - 6) {
        const safe = lastSafe.get(p.id) ?? roomCenter(e, e.rooms[0]);
        p.teleport(safe);
        p.applyDamage(3, { cause: "fall" as any });
        continue;
      }
      if (p.isOnGround) lastSafe.set(p.id, { ...l });
      const r = roomOf(e, l);
      if (!r) continue;
      if (!r.entered) onEnter(e, r, p);
      // saída
      if ((r.type === "entrada" || (r.type === "guardiao" && e.done)) && Math.abs(l.y - (e.origin.y + 1)) < 1.2) {
        const c = roomCenter(e, r);
        const pz = r.type === "guardiao" ? c.z + 4 : c.z;
        if (Math.abs(l.x - c.x) < 1.6 && Math.abs(l.z - pz) < 1.6) {
          leave(p);
          continue;
        }
      }
      if (r.type === "descanso" && !r.rested.has(p.id)) {
        const c = roomCenter(e, r);
        if (Math.hypot(l.x - c.x, l.z - c.z) < 3) {
          r.rested.add(p.id);
          const d = getData(p);
          const rt = getRT(p);
          rt.st = maxSt(d);
          rt.mp = maxMp(d);
          const h = p.getComponent("minecraft:health");
          if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * 0.5));
          msg(p, "§6A fogueira te aquece. §7(+50% vida, stamina e mana cheias)");
          ring(dim, "minecraft:basic_flame_particle", { ...c, y: c.y + 0.5 }, 1.5, 12);
        }
      }
      // armadilha: rajadas
      if (r.type === "armadilha" && tickN % 6 === 0) {
        const c = roomCenter(e, r);
        ring(dim, "minecraft:white_smoke_particle", { ...c, y: c.y + 0.5 }, 6, 20);
        system.runTimeout(() => {
          if (!alive(p)) return;
          try {
            p.applyKnockback({ x: Math.random() < 0.5 ? 0.9 : -0.9, z: 0 }, 0.2);
          } catch {}
        }, 15);
      }
    }
    // salas ativas
    for (const r of e.rooms) {
      if (!r.entered || r.cleared) continue;
      if (r.type === "combate" || r.type === "elite" || r.type === "guardiao") {
        if (roomMobs(e, r).length) continue;
        if (r.type === "combate" && r.wave < 2) {
          r.wave++;
          spawnWave(e, r, 2 + Math.floor(e.lvl / 2) + Math.max(1, e.party.length), MOB_POOL);
        } else completeRoom(e, r);
      }
    }
    // modificadores
    if (e.mods.includes("ventos") && tickN % 10 === 0) {
      for (const p of inside) {
        particle(dim, "minecraft:wind_explosion_emitter", p.location);
        system.runTimeout(() => {
          if (!alive(p)) return;
          const a = Math.random() * Math.PI * 2;
          try {
            p.applyKnockback({ x: Math.cos(a) * 0.8, z: Math.sin(a) * 0.8 }, 0.25);
          } catch {}
        }, 15);
      }
    }
    if (e.mods.includes("escuridao") && tickN % 30 === 0) for (const p of inside) p.addEffect("darkness", 80, { amplifier: 0 });
  }
}

export function startExpeditions() {
  setExpFallHandler((p) => {
    const e = expOf(p);
    if (!e) return false;
    const loss = xpPenalty(p);
    const c = roomCenter(e, e.rooms[0]);
    p.teleport({ x: c.x + 2.5, y: c.y, z: c.z });
    const h = p.getComponent("minecraft:health");
    if (h) h.setCurrentValue(h.effectiveMax * 0.5);
    p.addEffect("slowness", 100, { amplifier: 1 });
    try {
      showTitle(p, "§cVocê caiu", { subtitle: `§7De volta à entrada §8(-${loss} XP)`, fadeInDuration: 5, stayDuration: 40, fadeOutDuration: 10 });
    } catch {}
    return true;
  });

  world.afterEvents.leverAction.subscribe((ev) => {
    if (ev.dimension.id !== DIM_EXP || !ev.isPowered) return;
    const b = ev.block;
    for (const e of exps.values())
      for (const r of e.rooms) {
        if (r.type !== "puzzle" || r.cleared || !r.levers) continue;
        const idx = r.levers.findIndex((l) => l.x === b.x && l.y === b.y && l.z === b.z);
        if (idx < 0) continue;
        if (r.order![r.step!] === idx) {
          r.step!++;
          sound(ev.dimension, "note.pling", b.location, 1, 1 + r.step! * 0.25);
          if (r.step === 3) {
            r.cleared = true;
            placeChest(e, r, rng(e.seed ^ r.k));
            sound(ev.dimension, "random.levelup", b.location, 1, 1.2);
            msg(ev.player, "§aO mecanismo destrava. Um baú aparece!");
          }
        } else {
          r.step = 0;
          sound(ev.dimension, "note.bass", b.location, 1, 0.5);
          system.runTimeout(() => {
            for (const lp of r.levers!)
              try {
                ev.dimension.getBlock(lp)?.setPermutation(BlockPermutation.resolve("minecraft:lever", { lever_direction: "up_north_south", open_bit: false }));
              } catch {}
          }, 10);
          spawnWave(e, r, 2, ["morto_ruina"]);
          msg(ev.player, "§cOrdem errada! §7As alavancas voltaram.");
        }
      }
  });

  // baús compartilhados: abrir = receber a própria rolagem; não dá para quebrar
  world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
    if (ev.block.dimension.id !== DIM_EXP) return;
    const ch = chests.get(ckey(ev.block.location));
    if (!ch) return;
    ev.cancel = true;
    if (!ev.isFirstEvent) return;
    const p = ev.player;
    const pos = { ...ev.block.location };
    system.run(() => {
      try {
        openSharedChest(p, pos, ch);
      } catch (err) {
        log("baú", String(err));
      }
    });
  });
  world.beforeEvents.playerBreakBlock.subscribe((ev) => {
    if (ev.block.dimension.id === DIM_EXP && chests.has(ckey(ev.block.location))) ev.cancel = true;
  });

  world.afterEvents.entityDie.subscribe((ev) => {
    const d = ev.deadEntity;
    let loc: Vector3;
    try {
      if (!d.hasTag("exp_mob")) return;
      loc = d.location;
    } catch {
      return;
    }
    for (const e of exps.values()) {
      if (!e.mods.includes("sangue")) continue;
      if (Math.abs(loc.x - e.origin.x - 40) > 60 || Math.abs(loc.z - e.origin.z - 40) > 60) continue;
      particle(dimE(), "minecraft:lava_particle", loc);
      system.runTimeout(() => {
        try {
          dimE().createExplosion(loc, 2, { breaksBlocks: false });
        } catch {}
      }, 20);
    }
  });

  system.runInterval(() => {
    try {
      tick();
    } catch (err) {
      log("exp tick", String(err));
    }
  }, 10);
}
