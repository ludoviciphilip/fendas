import { BlockVolume, Dimension, EquipmentSlot, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { getData, markDirty, worldGet, worldSet } from "../core/data";
import { alive, COL, DIM_ARQ, DIM_EXP, distXZ, fx, living, log, msg, now, particle, playersNear, rand, rng, sound, hashStr, showTitle } from "../core/util";
import { xpPenalty } from "../combat/state";
import { setFallHandler } from "../combat/combat";
import { createNemesis, livingNemesisEntities, nemesisAll, nemesisVictory, rewardItems, spawnMob, spawnNemesis, Nemesis } from "./mobs";
import { BRIDGE_PAIRS, buildBridge, COLMEIAS, ISLAND_BUILDERS, MINA, NEW_ISLANDS, NINHO } from "./islands_v2";

export interface Island {
  id: string;
  name: string;
  c: Vector3;
  r: number;
  depth: number;
  kind: "santuario" | "recurso" | "trono" | "decor";
  mobs?: [string, number][];
  trees?: string[];
  ores?: number;
}

export const ISLANDS: Island[] = [
  { id: "santuario", name: "Santuário dos Ventos", c: { x: 0, y: 100, z: 0 }, r: 22, depth: 26, kind: "santuario", trees: ["minecraft:fancy_oak_tree_feature"] },
  // v0.10: ilhas de recurso redesenhadas, bem maiores e com identidade própria — ver realm/islands_v2.ts
  NINHO,
  MINA,
  COLMEIAS,
  { id: "trono", name: "Ilha do Trono", c: { x: 0, y: 176, z: -120 }, r: 24, depth: 20, kind: "trono" },
  { id: "d1", name: "Ilhota", c: { x: 30, y: 110, z: 40 }, r: 5, depth: 7, kind: "decor" },
  { id: "d2", name: "Ilhota", c: { x: -35, y: 140, z: 10 }, r: 4, depth: 6, kind: "decor" },
  { id: "d3", name: "Ilhota", c: { x: 40, y: 150, z: -80 }, r: 6, depth: 8, kind: "decor" },
  { id: "d4", name: "Ilhota", c: { x: -45, y: 105, z: 70 }, r: 5, depth: 7, kind: "decor" },
  { id: "d5", name: "Ilhota", c: { x: 85, y: 135, z: 30 }, r: 4, depth: 6, kind: "decor" },
  { id: "d6", name: "Ilhota", c: { x: -80, y: 128, z: -80 }, r: 5, depth: 7, kind: "decor" },
  ...NEW_ISLANDS,
];
export const ISLAND_BY_ID = new Map(ISLANDS.map((i) => [i.id, i]));
export const TRONO = ISLAND_BY_ID.get("trono")!;
export const SANT = ISLAND_BY_ID.get("santuario")!;

export const SANT_SPAWN = { x: 0.5, y: 101, z: 3.5 };
export const BOARD_POS = { x: 5, y: 101, z: -3 };
export const ALTAR_POS = { x: -5, y: 101, z: -3 };
export const SHOP_POS = { x: 6, y: 101, z: 5 };
export const RING_C = { x: 0, y: 104, z: -11 };
export const BELL_POS = { x: TRONO.c.x, y: TRONO.c.y + 1, z: TRONO.c.z + 15 };
export const PILLARS = [
  { x: TRONO.c.x + 17, y: TRONO.c.y + 1, z: TRONO.c.z },
  { x: TRONO.c.x - 17, y: TRONO.c.y + 1, z: TRONO.c.z },
  { x: TRONO.c.x, y: TRONO.c.y + 1, z: TRONO.c.z + 17 },
  { x: TRONO.c.x, y: TRONO.c.y + 1, z: TRONO.c.z - 17 },
];

interface PadDef {
  id: string;
  x: number;
  y: number;
  z: number;
  to: string;
  island: string;
}
// pads: [ilha de origem, deslocamento relativo ao centro, id destino]
const PAD_LAYOUT: [string, string, number, number, string][] = [
  ["s_ninho", "santuario", 15, -4, "ninho_s"],
  ["s_mina", "santuario", -15, -4, "mina_s"],
  ["s_colmeias", "santuario", 0, 15, "colmeias_s"],
  ["s_trono", "santuario", 11, 11, "trono_s"],
  ["ninho_s", "ninho", -16, 6, "s_ninho"],
  ["mina_s", "mina", 16, 6, "s_mina"],
  ["colmeias_s", "colmeias", 3, -16, "s_colmeias"],
  ["trono_s", "trono", 0, 20, "s_trono"],
];

export const GEN_VERSION = 2;
let genPromise: Promise<void> | undefined;

export function arqDim(): Dimension {
  return world.getDimension(DIM_ARQ);
}
export const isGenerated = () => worldGet<number>("arq_gen", 0) >= GEN_VERSION;

export function awaitJob(gen: Generator<void, void, void>): Promise<void> {
  return new Promise((resolve) => {
    function* wrap() {
      try {
        yield* gen;
      } catch (e) {
        log("erro no job:", String(e));
      }
      resolve();
    }
    system.runJob(wrap());
  });
}

export async function withArea(dim: Dimension, id: string, from: Vector3, to: Vector3, fn: () => Promise<void>) {
  const tam = world.tickingAreaManager;
  const opts = { dimension: dim, from, to };
  try {
    if (tam.hasTickingArea(id)) tam.removeTickingArea(id);
    if (!tam.hasCapacity(opts)) log("ticking area sem capacidade:", id, `${tam.chunkCount}/${tam.maxChunkCount}`);
    const t0 = system.currentTick;
    let timedOut = false;
    await Promise.race([
      tam.createTickingArea(id, opts),
      new Promise<void>((r) => system.runTimeout(() => ((timedOut = true), r()), 60)),
    ]);
    if (timedOut) {
      log("ticking area demorou >3 s, tentando de novo:", id);
      tam.removeTickingArea(id);
      await system.waitTicks(10);
      let again = false;
      await Promise.race([
        tam.createTickingArea(id, opts).then(() => (again = true)),
        new Promise<void>((r) => system.runTimeout(() => r(), 400)),
      ]);
      if (!again) log("ticking area não carregou:", id);
    }
    else if (system.currentTick - t0 > 40) log("ticking area lenta:", id, system.currentTick - t0, "ticks");
  } catch (e) {
    log("ticking area falhou", id, String(e));
  }
  try {
    await fn();
  } finally {
    try {
      tam.removeTickingArea(id);
    } catch {}
  }
}

/** formato da ilha: retorna topo e fundo da coluna, ou undefined fora da ilha */
function column(is: Island, dx: number, dz: number) {
  const seed = hashStr(is.id);
  const ph = (seed % 1000) / 159;
  const d = Math.hypot(dx, dz) / is.r;
  const a = Math.atan2(dz, dx);
  const edge = 1 + 0.16 * Math.sin(a * 3 + ph) + 0.08 * Math.sin(a * 7 + ph * 2);
  if (d > edge) return undefined;
  const flat = is.kind === "santuario" || is.kind === "trono";
  const bump = flat ? 0 : Math.round(1.4 * Math.sin(dx * 0.31 + ph) * Math.cos(dz * 0.27 - ph));
  const top = is.c.y + bump;
  const k = 1 - d / edge;
  const noise = ((Math.sin(dx * 1.7 + ph) + Math.cos(dz * 1.3 - ph)) * 0.5 + 1) * 1.5;
  const depth = Math.max(1, Math.round(is.depth * Math.pow(k, 0.65) + noise));
  return { top, bottom: top - depth };
}

function* buildIsland(dim: Dimension, is: Island): Generator<void, void, void> {
  const R = Math.ceil(is.r * 1.25);
  const top = is.kind === "trono" ? "fendas:sky_marble_bricks" : "fendas:celestial_turf";
  const under = is.kind === "trono" ? "fendas:cloudstone_bricks" : "fendas:cloudstone";
  const body = is.id === "mina" ? "minecraft:tuff" : "fendas:cloudstone";
  let n = 0;
  for (let dx = -R; dx <= R; dx++) {
    for (let dz = -R; dz <= R; dz++) {
      const col = column(is, dx, dz);
      if (!col) continue;
      const x = is.c.x + dx;
      const z = is.c.z + dz;
      const { top: t, bottom: b } = col;
      if (b <= t - 4) dim.fillBlocks(new BlockVolume({ x, y: b, z }, { x, y: t - 4, z }), body);
      dim.fillBlocks(new BlockVolume({ x, y: Math.max(b, t - 3), z }, { x, y: t - 1, z }), under);
      dim.setBlockType({ x, y: t, z }, top);
      if (++n % 40 === 0) yield;
    }
  }
  // minérios
  const r = rng(hashStr(is.id + ":ores"));
  const ores =
    is.id === "mina"
      ? ["minecraft:iron_ore", "minecraft:iron_ore", "minecraft:coal_ore", "minecraft:copper_ore", "minecraft:gold_ore", "minecraft:lapis_ore", "minecraft:diamond_ore", "minecraft:redstone_ore"]
      : ["minecraft:coal_ore", "minecraft:iron_ore", "minecraft:copper_ore"];
  for (let i = 0; i < (is.ores ?? 0); i++) {
    const dx = r.int(-is.r, is.r);
    const dz = r.int(-is.r, is.r);
    const col = column(is, dx, dz);
    if (!col || col.bottom > col.top - 5) continue;
    const y = r.int(col.bottom, col.top - 4);
    const ore = r.pick(ores);
    for (let j = 0; j < r.int(2, 5); j++) {
      const p = { x: is.c.x + dx + r.int(-1, 1), y: y + r.int(-1, 1), z: is.c.z + dz + r.int(-1, 1) };
      const b = dim.getBlock(p);
      if (b && (b.typeId === body || b.typeId === "fendas:cloudstone")) b.setType(ore);
    }
    yield;
  }
}

function* decorateSantuario(dim: Dimension): Generator<void, void, void> {
  const c = SANT.c;
  for (let dx = -10; dx <= 10; dx++)
    for (let dz = -10; dz <= 10; dz++) {
      const d = Math.hypot(dx, dz);
      if (d > 10.4) continue;
      const id = d > 9.2 ? "fendas:gold_trim" : (dx + dz) % 5 === 0 ? "fendas:rune_copper_bricks" : "fendas:sky_marble_bricks";
      dim.setBlockType({ x: c.x + dx, y: c.y, z: c.z + dz }, id);
    }
  yield;
  // anel de retorno (Fenda para casa)
  for (let i = 0; i < 48; i++) {
    const a = (i / 48) * Math.PI * 2;
    const x = Math.round(RING_C.x + Math.cos(a) * 3.4);
    const y = Math.round(RING_C.y + Math.sin(a) * 3.4);
    if (y <= c.y) continue;
    dim.setBlockType({ x, y, z: RING_C.z }, "minecraft:crying_obsidian");
  }
  dim.setBlockType({ x: RING_C.x - 4, y: c.y + 1, z: RING_C.z }, "minecraft:soul_lantern");
  dim.setBlockType({ x: RING_C.x + 4, y: c.y + 1, z: RING_C.z }, "minecraft:soul_lantern");
  yield;
  dim.setBlockType(BOARD_POS, "minecraft:lectern");
  dim.setBlockType(ALTAR_POS, "minecraft:lodestone");
  dim.setBlockType(SHOP_POS, "minecraft:barrel");
  for (const [x, z] of [[-7, -7], [7, -7], [-7, 7], [7, 7]]) {
    dim.setBlockType({ x, y: c.y + 1, z }, "minecraft:oak_fence");
    dim.setBlockType({ x, y: c.y + 2, z }, "minecraft:lantern");
  }
  yield;
}

function* decorateTrono(dim: Dimension): Generator<void, void, void> {
  const c = TRONO.c;
  // limpa o céu da arena e desenha o piso
  for (let dx = -TRONO.r - 6; dx <= TRONO.r + 6; dx++) {
    for (let dz = -TRONO.r - 6; dz <= TRONO.r + 6; dz++) {
      const d = Math.hypot(dx, dz);
      if (d <= 22.5) {
        const id = d > 21 ? "fendas:gold_trim" : Math.floor(d) % 6 === 0 ? "fendas:storm_crystal" : "fendas:sky_marble_bricks";
        dim.setBlockType({ x: c.x + dx, y: c.y, z: c.z + dz }, id);
      }
    }
    yield;
  }
  for (const p of PILLARS) {
    dim.fillBlocks(new BlockVolume({ x: p.x - 1, y: c.y, z: p.z - 1 }, { x: p.x + 1, y: c.y, z: p.z + 1 }), "fendas:rune_copper_bricks");
    try {
      dim.setBlockType({ x: p.x, y: c.y + 1, z: p.z }, "minecraft:waxed_lightning_rod"); // não oxida
    } catch {
      dim.setBlockType({ x: p.x, y: c.y + 1, z: p.z }, "minecraft:lightning_rod");
    }
    yield;
  }
  dim.setBlockType(BELL_POS, "minecraft:bell");
}

function* decorateFlourish(dim: Dimension, is: Island): Generator<void, void, void> {
  if (is.kind === "trono") return; // o Trono já tem mármore, ouro e cristal no piso
  const r = rng(hashStr(is.id + ":flourish"));
  let n = 0;
  // grama-de-pena e flor-estelar nas bordas, sobre o topo da ilha
  for (let i = 0; i < Math.round(is.r * 0.8); i++) {
    const a = r.next() * Math.PI * 2;
    const rr = r.next() * is.r * 0.85;
    const dx = Math.round(Math.cos(a) * rr);
    const dz = Math.round(Math.sin(a) * rr);
    const col = column(is, dx, dz);
    if (!col) continue;
    const p = { x: is.c.x + dx, y: col.top + 1, z: is.c.z + dz };
    const b = dim.getBlock(p);
    if (b && b.typeId === "minecraft:air") b.setType(r.chance(0.3) ? "fendas:starflower" : "fendas:feather_grass");
    if (++n % 20 === 0) yield;
  }
  // cravos de cristal da tempestade, cravados perto da borda do corpo da ilha
  for (let i = 0; i < Math.max(1, Math.round(is.r / 8)); i++) {
    const a = r.next() * Math.PI * 2;
    const rr = is.r * (0.5 + r.next() * 0.4);
    const dx = Math.round(Math.cos(a) * rr);
    const dz = Math.round(Math.sin(a) * rr);
    const col = column(is, dx, dz);
    if (!col) continue;
    const y = col.top - 1 - Math.floor(r.next() * 2);
    try {
      dim.setBlockType({ x: is.c.x + dx, y, z: is.c.z + dz }, "fendas:storm_crystal");
    } catch {}
    yield;
  }
  // nuvens soltas pendendo sob a ilha, flutuando no vazio
  for (let i = 0; i < Math.max(2, Math.round(is.r / 4)); i++) {
    const a = r.next() * Math.PI * 2;
    const rr = r.next() * is.r * 0.9;
    const dx = Math.round(Math.cos(a) * rr);
    const dz = Math.round(Math.sin(a) * rr);
    const col = column(is, dx, dz);
    if (!col) continue;
    const y = col.bottom - 2 - Math.floor(r.next() * 4);
    try {
      dim.setBlockType({ x: is.c.x + dx, y, z: is.c.z + dz }, "fendas:cloud_block");
    } catch {}
    if (++n % 10 === 0) yield;
  }
}

function padSurface(dim: Dimension, x: number, z: number, fallbackY: number) {
  try {
    const b = dim.getTopmostBlock({ x, z });
    if (b) return b.y;
  } catch {}
  return fallbackY;
}

async function generateAll() {
  const dim = arqDim();
  log("gerando o Arquipélago…");
  const t0 = Date.now();
  // v0.10: ilhas de recurso agora grandes e bem espalhadas — gerar cada uma
  // na sua própria área ticando (em vez de uma área gigante cobrindo tudo)
  // para não estourar o limite de chunks do tickingAreaManager.
  const pads: PadDef[] = [];
  for (const is of ISLANDS) {
    const R = Math.ceil(is.r * 1.3) + 4;
    const yUp = is.kind === "recurso" ? 42 : 20;
    const from = { x: is.c.x - R, y: is.c.y - is.depth - 10, z: is.c.z - R };
    const to = { x: is.c.x + R, y: is.c.y + yUp, z: is.c.z + R };
    await withArea(dim, "fendas_gen_" + is.id, from, to, async () => {
      if (!dim.isChunkLoaded(is.c)) throw new Error(`área de geração de ${is.id} não carregou`);
      const builder = ISLAND_BUILDERS[is.id];
      if (builder) {
        await awaitJob(builder(dim, is));
      } else {
        await awaitJob(buildIsland(dim, is));
        if (is.kind === "santuario") await awaitJob(decorateSantuario(dim));
        if (is.kind === "trono") await awaitJob(decorateTrono(dim));
        await awaitJob(decorateFlourish(dim, is));
      }
      // árvores
      if (is.trees) {
        const r = rng(hashStr(is.id + ":trees"));
        const count = is.kind === "santuario" ? 3 : is.kind === "recurso" ? 10 : 5;
        for (let i = 0; i < count; i++) {
          const a = r.next() * Math.PI * 2;
          const rr = is.kind === "santuario" ? r.int(13, 17) : r.int(5, is.r - 5);
          const x = Math.round(is.c.x + Math.cos(a) * rr);
          const z = Math.round(is.c.z + Math.sin(a) * rr);
          const y = padSurface(dim, x, z, is.c.y) + 1;
          try {
            dim.placeFeature(r.pick(is.trees), { x, y, z });
          } catch (e) {
            log("árvore falhou", String(e));
          }
        }
      }
      // ladrilhos de viagem desta ilha
      for (const [id, isl, ox, oz, to] of PAD_LAYOUT) {
        if (isl !== is.id) continue;
        const x = is.c.x + ox;
        const z = is.c.z + oz;
        const y = is.kind === "trono" || is.kind === "santuario" ? is.c.y : padSurface(dim, x, z, is.c.y);
        dim.fillBlocks(new BlockVolume({ x: x - 1, y, z: z - 1 }, { x: x + 1, y, z: z + 1 }), "minecraft:light_blue_glazed_terracotta");
        dim.fillBlocks(new BlockVolume({ x: x - 1, y: y + 1, z: z - 1 }, { x: x + 1, y: y + 3, z: z + 1 }), "minecraft:air");
        pads.push({ id, x, y, z, to, island: is.id });
      }
    });
  }
  worldSet("arq_pads", pads);
  // pontes de pedra flutuante entre ilhotas próximas (puramente decorativas/de exploração)
  for (const [, a, , b] of BRIDGE_PAIRS) {
    const x0 = Math.min(a.x, b.x) - 3, x1 = Math.max(a.x, b.x) + 3;
    const z0 = Math.min(a.z, b.z) - 3, z1 = Math.max(a.z, b.z) + 3;
    const y0 = Math.min(a.y, b.y) - 6, y1 = Math.max(a.y, b.y) + 4;
    await withArea(dim, "fendas_gen_bridge", { x: x0, y: y0, z: z0 }, { x: x1, y: y1, z: z1 }, async () => {
      await awaitJob(buildBridge(dim, a, b));
    });
  }
  worldSet("arq_gen", GEN_VERSION);
  if (isGenerated()) log(`Arquipélago gerado em ${((Date.now() - t0) / 1000).toFixed(1)} s`);
  else log("FALHA ao gerar o Arquipélago");
}

export function ensureGenerated(): Promise<void> {
  if (isGenerated()) return Promise.resolve();
  if (!genPromise) genPromise = generateAll().finally(() => (genPromise = undefined));
  return genPromise;
}

// ---------------- viagem ----------------
export async function tpCustom(p: Player, dim: Dimension, loc: Vector3) {
  const id = "fendas_tp_" + p.id.replace(/[^a-z0-9]/gi, "");
  await withArea(dim, id, { x: loc.x - 6, y: loc.y - 4, z: loc.z - 6 }, { x: loc.x + 6, y: loc.y + 4, z: loc.z + 6 }, async () => {
    try {
      p.teleport(loc, { dimension: dim });
    } catch (e) {
      log("tp falhou", String(e));
    }
  });
}

export async function goArq(p: Player) {
  const d = getData(p);
  const cur = p.dimension.id;
  if (cur !== DIM_ARQ && cur !== DIM_EXP) {
    d.home = { x: p.location.x, y: p.location.y, z: p.location.z, d: cur };
    markDirty(p);
  }
  if (!isGenerated()) {
    msg(p, "§bO Arquipélago está se formando… §7(leva alguns segundos na primeira vez)");
    await ensureGenerated();
  }
  sound(p.dimension, "portal.travel", p.location, 0.3, 1.4);
  await tpCustom(p, arqDim(), SANT_SPAWN);
  try {
    showTitle(p, "§bArquipélago Celeste", { subtitle: "§7Santuário dos Ventos", fadeInDuration: 10, stayDuration: 50, fadeOutDuration: 20 });
  } catch {}
}

export function toSantuario(p: Player) {
  return tpCustom(p, arqDim(), SANT_SPAWN);
}

export function goHome(p: Player) {
  const d = getData(p);
  const h = d.home;
  try {
    if (h) {
      p.teleport({ x: h.x, y: h.y, z: h.z }, { dimension: world.getDimension(h.d) });
    } else {
      const sp = p.getSpawnPoint();
      if (sp) p.teleport({ x: sp.x, y: sp.y, z: sp.z }, { dimension: sp.dimension });
      else {
        const ds = world.getDefaultSpawnLocation();
        const ow = world.getDimension("overworld");
        p.teleport({ x: ds.x + 0.5, y: ds.y > 320 ? 100 : ds.y, z: ds.z + 0.5 }, { dimension: ow, checkForBlocks: false });
        if (ds.y > 320) p.addEffect("slow_falling", 400, { amplifier: 0 });
      }
    }
  } catch (e) {
    log("goHome", String(e));
  }
}

/** resgate (queda no vazio ou "morte" nas Fendas) */
export function rescue(p: Player, reason: string) {
  const loss = xpPenalty(p);
  void tpCustom(p, arqDim(), SANT_SPAWN).then(() => {
    try {
      const h = p.getComponent("minecraft:health");
      if (h) h.setCurrentValue(Math.max(h.currentValue, h.effectiveMax * 0.5));
      p.addEffect("slowness", 100, { amplifier: 1 });
      p.addEffect("weakness", 200, { amplifier: 0 });
      p.extinguishFire();
      showTitle(p, "§cVocê caiu", { subtitle: `§7${reason} §8(-${loss} XP)`, fadeInDuration: 5, stayDuration: 50, fadeOutDuration: 20 });
    } catch {}
  });
}

// ---------------- laço do Reino ----------------
const padCd = new Map<string, number>();

// v0.10: o ladrilho só ativa AGACHANDO em cima dele, com 1 s de carga (cancela se sair ou tomar dano)
const padCharge = new Map<string, { pad: string; t0: number; hp: number }>();
const PAD_CHARGE = 20;
let padHintAt = new Map<string, number>();
function padAt(pads: PadDef[], loc: Vector3) {
  return pads.find((q) => Math.abs(q.x + 0.5 - loc.x) <= 1.8 && Math.abs(q.z + 0.5 - loc.z) <= 1.8 && Math.abs(q.y + 1 - loc.y) <= 1.2);
}
function onPad(p: Player, pads: PadDef[]) {
  const t = now();
  const loc = p.location;
  const pad = padAt(pads, loc);
  const ch = padCharge.get(p.id);
  if (!pad) {
    padCharge.delete(p.id);
    return;
  }
  if ((padCd.get(p.id) ?? 0) > t) return;
  const dest = pads.find((q) => q.id === pad.to);
  if (!dest) return;
  if (!p.isSneaking) {
    if (ch) {
      padCharge.delete(p.id);
      p.onScreenDisplay.setActionBar("§7Viagem cancelada.");
    } else if ((padHintAt.get(p.id) ?? 0) < t) {
      padHintAt.set(p.id, t + 60);
      p.onScreenDisplay.setActionBar(`§bLadrilho de vento → §f${ISLAND_BY_ID.get(dest.island)!.name} §7(agache para viajar)`);
    }
    return;
  }
  if (dest.island === "trono" && !canEnterThrone(p)) {
    padCd.set(p.id, t + 60);
    msg(p, "§7A corrente de vento te rejeita. §bTraga 3 Selos do Vento §7(dropados por Nomeados).");
    return;
  }
  const hp = p.getComponent("minecraft:health")?.currentValue ?? 0;
  if (!ch || ch.pad !== pad.id) {
    padCharge.set(p.id, { pad: pad.id, t0: t, hp });
    sound(p.dimension, "mob.breeze.charge", loc, 0.5, 1.4);
    return;
  }
  if (hp < ch.hp - 0.01) {
    padCharge.delete(p.id);
    padCd.set(p.id, t + 20);
    p.onScreenDisplay.setActionBar("§cViagem interrompida pelo ataque!");
    return;
  }
  const k = (t - ch.t0) / PAD_CHARGE;
  const bar = "§b" + "▮".repeat(Math.round(k * 10)) + "§8" + "▮".repeat(10 - Math.round(k * 10));
  p.onScreenDisplay.setActionBar(`${bar} §7${ISLAND_BY_ID.get(dest.island)!.name}`);
  fx(p.dimension, "fendas:spiral", loc, { color: COL.vento, radius: 0.7 + k * 0.6, count: 10, speed: 2 + k * 3 });
  if (t - ch.t0 < PAD_CHARGE) return;
  padCharge.delete(p.id);
  padCd.set(p.id, t + 50);
  const is = ISLAND_BY_ID.get(dest.island)!;
  const toC = { x: is.c.x - dest.x, z: is.c.z - dest.z };
  const l = Math.hypot(toC.x, toC.z) || 1;
  const arrive = { x: dest.x + 0.5 + (toC.x / l) * 3, y: dest.y + 1, z: dest.z + 0.5 + (toC.z / l) * 3 };
  fx(p.dimension, "fendas:spiral", loc, { color: COL.vento, radius: 1, count: 40, speed: 4 });
  fx(p.dimension, "fendas:feathers", { ...loc, y: loc.y + 1 }, { color: COL.branco, count: 8, speed: 2 });
  p.teleport(arrive, { facingLocation: { x: is.c.x, y: arrive.y, z: is.c.z } });
  sound(p.dimension, "mob.breeze.jump", arrive, 0.8, 1.2);
  try {
    showTitle(p, " ", { subtitle: `§b${is.name}`, fadeInDuration: 5, stayDuration: 30, fadeOutDuration: 10 });
  } catch {}
}

export function canEnterThrone(p: Player) {
  if (worldGet<boolean>("zefira_derrotada", false)) return true;
  const inv = p.getComponent("minecraft:inventory")?.container;
  let n = 0;
  if (inv)
    for (let i = 0; i < inv.size; i++) {
      const it = inv.getItem(i);
      if (it?.typeId === "fendas:selo_vento") n += it.amount;
    }
  return n >= 3;
}

export const visitHooks: ((p: Player, islandId: string) => void)[] = [];
/** missões de Nomeado pendentes: o módulo de missões registra quem deve aparecer onde */
export let pendingNemesis: () => { n: Nemesis; island: string }[] = () => [];
export function setPendingNemesis(f: () => { n: Nemesis; island: string }[]) {
  pendingNemesis = f;
}

function countMobs(dim: Dimension, is: Island) {
  try {
    return dim.getEntities({ location: is.c, maxDistance: is.r + 12, tags: ["fendas_mob"] }).length;
  } catch {
    return 99;
  }
}

const islandCd = new Map<string, number>();
/** v0.10: áreas seguras — Santuário inteiro e a chegada de cada ladrilho */
export function inSafeZone(loc: Vector3): boolean {
  if (distXZ(loc, SANT.c) < SANT.r + 12 && Math.abs(loc.y - SANT.c.y) < 40) return true;
  for (const q of worldGet<PadDef[]>("arq_pads", [])) if (q.island !== "santuario" && distXZ(loc, { x: q.x, y: q.y, z: q.z }) < 9) return true;
  return false;
}
function sweepSafe() {
  const dim = arqDim();
  if (!dim.getPlayers().length) return;
  for (const e of dim.getEntities({ location: SANT.c, maxDistance: SANT.r + 14 })) {
    try {
      if (e.typeId === "minecraft:player" || e.hasTag("fendas_nomeado") || e.hasTag("fendas_teste") || e.typeId === "fendas:zefira") continue;
      if (!e.hasTag("fendas_mob") && !e.matches({ families: ["monster"] })) continue;
      fx(dim, "fendas:smoke", { ...e.location, y: e.location.y + 1 }, { color: [0.9, 0.95, 1, 0.6], count: 8 });
      e.remove();
    } catch {}
  }
}

export function spawnTick() {
  if (!isGenerated()) return;
  const dim = arqDim();
  const players = dim.getPlayers();
  if (!players.length) return;
  const alive = livingNemesisEntities(dim);
  for (const is of ISLANDS) {
    if (!is.mobs) continue;
    const near = players.filter((p) => distXZ(p.location, is.c) < is.r + 40);
    if (!near.length) continue;
    // Nomeado de missão
    for (const pend of pendingNemesis()) {
      if (pend.island !== is.id) continue;
      if (alive.some((e) => e.getDynamicProperty("fendas:nemesis") === pend.n.id)) continue;
      if (!near.some((p) => distXZ(p.location, is.c) < is.r + 10)) continue;
      const loc = randomSurface(dim, is);
      if (loc) spawnNemesis(dim, pend.n, loc);
    }
    // v0.10: menos mobs, em ondas: teto pequeno, pausa entre spawns e longe dos jogadores e da chegada
    const cap = 2 + near.length;
    if (countMobs(dim, is) >= cap) continue;
    if ((islandCd.get(is.id) ?? 0) > now()) continue;
    const loc = randomSurface(dim, is);
    if (!loc) continue;
    if (near.some((p) => distXZ(p.location, loc) < 14)) continue;
    if (inSafeZone(loc)) continue;
    islandCd.set(is.id, now() + 160 + Math.floor(Math.random() * 120));
    if (!alive.length && Math.random() < 0.03) {
      const all = Object.values(nemesisAll()).filter((n) => !n.defeated);
      const n = all.length && Math.random() < 0.6 ? rand.pick(all) : createNemesis();
      spawnNemesis(dim, n, loc);
      continue;
    }
    const kind = rand.weighted(is.mobs);
    spawnMob(dim, kind, loc);
  }
}

function randomSurface(dim: Dimension, is: Island): Vector3 | undefined {
  for (let i = 0; i < 6; i++) {
    const a = Math.random() * Math.PI * 2;
    const rr = Math.random() * is.r * 0.75;
    const x = Math.round(is.c.x + Math.cos(a) * rr);
    const z = Math.round(is.c.z + Math.sin(a) * rr);
    try {
      const b = dim.getTopmostBlock({ x, z });
      if (b && b.y > is.c.y - 6 && !b.typeId.includes("leaves") && !b.typeId.includes("log")) return { x: x + 0.5, y: b.y + 1, z: z + 0.5 };
    } catch {}
  }
  return undefined;
}

// ================================================================================
// v0.11: covis de mini-chefe do Arquipélago (Matriarca do Ninho, Vagoneta Devoradora,
// Rainha de Mel-Cristal) — 1 por ilha, ponto fixo perto do centro, spawna quando um
// jogador se aproxima, respawn após 1 dia in-game (24000 ticks), título de descoberta
// + recompensa em baú (co-op: cada jogador por perto rola o próprio drop). Versão
// enxuta do padrão registerBossSite/bossTick de world/dungeons.ts (não reaproveitado
// diretamente porque aquele módulo está travado na dimensão overworld — ver dim() lá).
// ================================================================================
interface Lair {
  id: string;
  kind: string;
  island: string;
  pos: Vector3;
  radius: number;
  label: string;
}
const LAIR_RESPAWN_TICKS = 24000; // 1 dia in-game
export const LAIRS: Lair[] = [
  { id: "matriarca_ninho", kind: "matriarca_ninho", island: "ninho", pos: { x: NINHO.c.x, y: NINHO.c.y + 3, z: NINHO.c.z }, radius: 40, label: "Ninho da Matriarca" },
  { id: "vagoneta_devoradora", kind: "vagoneta_devoradora", island: "mina", pos: { x: MINA.c.x, y: MINA.c.y + 2, z: MINA.c.z }, radius: 42, label: "Jazida da Vagoneta Devoradora" },
  { id: "rainha_mel_cristal", kind: "rainha_mel_cristal", island: "colmeias", pos: { x: COLMEIAS.c.x, y: COLMEIAS.c.y + 3, z: COLMEIAS.c.z }, radius: 38, label: "Trono da Rainha de Mel-Cristal" },
];
export function lairTag(id: string) {
  return "lairof_" + id;
}
interface LairState {
  conquered: boolean;
  conqueredAt: number;
}
export function lairStates(): Record<string, LairState> {
  return worldGet("arq_lair_state", {});
}
export function setLairState(id: string, st: LairState) {
  const all = lairStates();
  all[id] = st;
  worldSet("arq_lair_state", all);
}
function lairRareReward(): ItemStack {
  // reliquiário simples do mini-boss: Penas + Cristais já cobertos pelo drop normal da morte
  // (MOBS[...].drops, ver mobs.ts) -- a recompensa extra do baú é só um "plus" de Selo do Vento.
  return new ItemStack("fendas:selo_vento", 1);
}
// v0.11: SimulatedPlayer (sim de teste) e, em tese, qualquer jogador que chegue ao
// covil por teletransporte instantâneo (admin, atalhos futuros) em vez de andar até
// lá NÃO carregam o chunk sozinhos -- um SimulatedPlayer não é um cliente de rede de
// verdade, então ele não aciona a distância de simulação normal do servidor; o chunk
// do covil pode ficar descarregado indefinidamente mesmo com o jogador bem no meio
// dele (causa real da Matriarca "nascer" e sumir de novo antes do teste conseguir
// vê-la: FALHA [bestiario] covil). Criar/remover uma ticking area a cada aproximação
// tem corrida (chunk cai no meio da checagem seguinte) -- muito mais simples e barato
// manter os 3 covis SEMPRE carregados (3 áreas pequenas e fixas, bem abaixo do limite
// de 10 áreas / 100 chunks persistentes do servidor), uma vez, no boot do Arquipélago.
let lairAreasReady = false;
const lastLairSpawn = new Map<string, number>();
function ensureLairAreasRegistered(dim: Dimension) {
  if (lairAreasReady) return;
  lairAreasReady = true;
  const tam = world.tickingAreaManager;
  for (const lair of LAIRS) {
    const id = "fendas_lair_" + lair.id;
    const from = { x: lair.pos.x - 8, y: lair.pos.y - 8, z: lair.pos.z - 8 };
    const to = { x: lair.pos.x + 8, y: lair.pos.y + 8, z: lair.pos.z + 8 };
    try {
      if (tam.hasTickingArea(id)) tam.removeTickingArea(id);
    } catch {}
    tam
      .createTickingArea(id, { dimension: dim, from, to })
      .catch((e) => log("covil do Arquipélago: ticking area falhou", lair.id, String(e)));
  }
}
export function lairTick() {
  if (!isGenerated()) return;
  const dim = arqDim();
  ensureLairAreasRegistered(dim);
  const states = lairStates();
  let dirty = false;
  for (const lair of LAIRS) {
    const st = states[lair.id] ?? { conquered: false, conqueredAt: 0 };
    if (st.conquered && now() - st.conqueredAt > LAIR_RESPAWN_TICKS) {
      st.conquered = false;
      states[lair.id] = st;
      dirty = true;
      log("covil do Arquipélago: timer de respawn expirou:", lair.id);
    }
    if (st.conquered) continue;
    const hasPlayersNear = playersNear(dim, lair.pos, lair.radius).length > 0;
    if (!dim.isChunkLoaded(lair.pos)) continue;
    let already = false;
    try {
      already = dim.getEntities({ tags: [lairTag(lair.id)] }).some(living);
    } catch {}
    if (already) continue;
    if (!hasPlayersNear) continue;
    // guarda contra corrida: o lairTick de fundo (interval) e chamadas manuais
    // (testes, comandos) podem cair no mesmo intervalo curto antes da tag do spawn
    // anterior aparecer em getEntities() -- sem isso, dois Matriarcas nasciam juntos.
    const lastSpawnAt = lastLairSpawn.get(lair.id) ?? -Infinity;
    if (now() - lastSpawnAt < 20) continue;
    lastLairSpawn.set(lair.id, now());
    const e = spawnMob(dim, lair.kind, lair.pos, { tag: lairTag(lair.id) });
    if (e) {
      e.addTag("fendas_boss_arena");
      log("covil do Arquipélago: spawn", lair.id, lair.kind, "@", Math.round(lair.pos.x), Math.round(lair.pos.z));
    }
  }
  if (dirty) worldSet("arq_lair_state", states);
}
export function lairDiscoveryTick() {
  for (const p of world.getAllPlayers()) {
    if (p.dimension.id !== DIM_ARQ) continue;
    const d = getData(p);
    if (!(d as any).lairDiscoveries) (d as any).lairDiscoveries = [];
    const disc: string[] = (d as any).lairDiscoveries;
    for (const lair of LAIRS) {
      if (disc.includes(lair.id)) continue;
      if (distXZ(p.location, lair.pos) > lair.radius) continue;
      disc.push(lair.id);
      markDirty(p);
      try {
        showTitle(p, "§e§lNOVA ÁREA DESCOBERTA", { subtitle: `§f${lair.label}`, fadeInDuration: 12, stayDuration: 55, fadeOutDuration: 18 });
      } catch {}
      sound(p.dimension, "random.levelup", p.location, 0.7, 1.4);
    }
  }
}
function startLairDeathHook() {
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
    for (const lair of LAIRS) {
      if (!tags.includes(lairTag(lair.id))) continue;
      setLairState(lair.id, { conquered: true, conqueredAt: now() });
      const dim = arqDim();
      const players = playersNear(dim, loc, 28);
      for (const p of players) {
        rewardItems(p, [lairRareReward()]);
        try {
          showTitle(p, "§6Mini-chefe derrotado", { subtitle: `§7${lair.label} — a área poderá ser refeita em 1 dia`, fadeInDuration: 10, stayDuration: 50, fadeOutDuration: 15 });
        } catch {}
        sound(dim, "random.levelup", p.location, 1, 1.1);
      }
      if (players.length) broadcast_lair(players.map((p) => p.name).join(", "), lair.label);
      fx(dim, "fendas:ring", { ...loc, y: loc.y + 0.2 }, { color: COL.sagrado, radius: 5, count: 40 });
    }
  });
}
function broadcast_lair(names: string, label: string) {
  for (const p of world.getAllPlayers()) msg(p, `§6${names} derrotaram ${label}!`);
}
export function startLairs() {
  startLairDeathHook();
  system.runInterval(() => {
    try {
      lairTick();
    } catch (e) {
      log("covil do Arquipélago: tick falhou", String(e));
    }
  }, 40);
  system.runInterval(() => {
    try {
      lairDiscoveryTick();
    } catch (e) {
      log("covil do Arquipélago: descoberta falhou", String(e));
    }
  }, 30);
}

export function startRealm() {
  setFallHandler((p, killer) => {
    if (killer && alive(killer) && killer.hasTag("fendas_nomeado")) nemesisVictory(killer, p);
    if (p.dimension.id === DIM_EXP && expFallHandler(p)) return;
    rescue(p, killer ? "Derrubado em combate" : "Derrubado");
  });

  let k = 0;
  system.runInterval(() => {
    if (!isGenerated()) return;
    k++;
    const pads = worldGet<PadDef[]>("arq_pads", []);
    for (const p of world.getPlayers({})) {
      try {
        if (p.dimension.id !== DIM_ARQ) continue;
        const loc = p.location;
        if (loc.y < 45) {
          rescue(p, "O vazio te engoliu");
          continue;
        }
        onPad(p, pads);
        // anel de retorno
        if (Math.abs(loc.z - (RING_C.z + 0.5)) < 0.9 && Math.abs(loc.x - (RING_C.x + 0.5)) < 2.6 && loc.y < RING_C.y + 3) {
          if ((padCd.get(p.id) ?? 0) <= now()) {
            padCd.set(p.id, now() + 60);
            goHome(p);
            continue;
          }
        }
        // ilhas visitadas
        const d = getData(p);
        for (const is of ISLANDS) {
          if (is.kind === "decor") continue;
          if (distXZ(loc, is.c) < is.r + 3) {
            if (!d.visited.includes(is.id)) {
              d.visited.push(is.id);
              markDirty(p);
            }
            for (const h of visitHooks) h(p, is.id);
          }
        }
        // Asa de Zéfira não se desgasta aqui
        if (k % 8 === 0) {
          const eq = p.getComponent("minecraft:equippable");
          const chest = eq?.getEquipment(EquipmentSlot.Chest);
          if (chest && chest.getLore().some((l) => l.includes("fendas:asa"))) {
            const dur = chest.getComponent("minecraft:durability");
            if (dur && dur.damage > 0) {
              dur.damage = 0;
              eq!.setEquipment(EquipmentSlot.Chest, chest);
            }
          }
        }
      } catch {}
    }
  }, 5);

  world.afterEvents.entitySpawn.subscribe((ev) => {
    const e = ev.entity;
    try {
      if (!e.isValid || e.dimension.id !== DIM_ARQ || e.typeId === "minecraft:player" || e.hasTag("fendas_nomeado")) return;
      if (!e.matches({ families: ["monster"] }) && !e.typeId.startsWith("fendas:")) return;
      if (e.typeId.startsWith("fendas:npc") || e.typeId === "fendas:zefira") return;
      if (inSafeZone(e.location)) system.run(() => e.isValid && !e.hasTag("fendas_nomeado") && !e.hasTag("fendas_teste") && e.remove());
    } catch {}
  });
  system.runInterval(() => {
    try {
      sweepSafe();
    } catch {}
  }, 20);
  system.runInterval(() => {
    try {
      spawnTick();
    } catch (e) {
      log("spawnTick", String(e));
    }
  }, 40);
}

/** o módulo de expedições registra aqui como tratar quedas lá dentro */
let expFallHandler: (p: Player) => boolean = () => false;
export function setExpFallHandler(f: (p: Player) => boolean) {
  expFallHandler = f;
}

// ---------------- /fendas:reskin — converte o palete antigo p/ o celeste ----------------
/** ids vanilla usados pelo gerador ANTES do v0.3 -> blocos celestes equivalentes.
 * Qualquer bloco destes dentro do volume das ilhas (inclusive construções de jogador
 * feitas com os mesmos ids) é convertido — ver riscos no relatório. */
const RESKIN_MAP: Record<string, string> = {
  "minecraft:grass_block": "fendas:celestial_turf",
  "minecraft:dirt": "fendas:cloudstone",
  "minecraft:stone": "fendas:cloudstone",
  "minecraft:polished_deepslate": "fendas:sky_marble_bricks",
  "minecraft:deepslate": "fendas:cloudstone_bricks",
  "minecraft:stone_bricks": "fendas:sky_marble_bricks",
  "minecraft:mossy_stone_bricks": "fendas:rune_copper_bricks",
  "minecraft:chiseled_stone_bricks": "fendas:gold_trim",
  "minecraft:chiseled_quartz_block": "fendas:gold_trim",
  "minecraft:quartz_bricks": "fendas:storm_crystal",
  "minecraft:waxed_copper": "fendas:rune_copper_bricks",
};

function* reskinIsland(dim: Dimension, is: Island, report: (s: string) => void): Generator<void, void, void> {
  const R = Math.ceil(is.r * 1.25);
  let n = 0;
  let changed = 0;
  for (let dx = -R; dx <= R; dx++) {
    for (let dz = -R; dz <= R; dz++) {
      const col = column(is, dx, dz);
      if (!col) continue;
      const x = is.c.x + dx;
      const z = is.c.z + dz;
      for (let y = col.bottom; y <= col.top; y++) {
        const b = dim.getBlock({ x, y, z });
        if (!b) continue;
        const to = RESKIN_MAP[b.typeId];
        if (to) {
          b.setType(to);
          changed++;
        }
      }
      if (++n % 25 === 0) yield;
    }
  }
  report(`  ${is.name}: ${changed} blocos reconvertidos`);
}

/** Admin: reconverte os blocos vanilla usados pelas versões antigas do gerador
 * (dentro do volume de cada ilha) para os novos blocos celestes. Idempotente —
 * rodar de novo não faz nada se já estiver tudo convertido. */
export async function reskinArchipelago(report: (s: string) => void = log): Promise<void> {
  const dim = arqDim();
  report("reskin: iniciando conversão do Arquipélago para o palete celeste…");
  const t0 = Date.now();
  for (const is of ISLANDS) {
    const R = Math.ceil(is.r * 1.3) + 2;
    const from = { x: is.c.x - R, y: is.c.y - is.depth - 4, z: is.c.z - R };
    const to = { x: is.c.x + R, y: is.c.y + 20, z: is.c.z + R };
    await withArea(dim, "fendas_reskin_" + is.id, from, to, async () => {
      await awaitJob(reskinIsland(dim, is, report));
    });
  }
  report(`reskin: concluído em ${((Date.now() - t0) / 1000).toFixed(1)} s`);
}
