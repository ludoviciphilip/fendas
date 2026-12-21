// ======================= GRANDES ESTRUTURAS RARAS DO OVERWORLD (v0.11) =======================
// Castelo em Ruínas (chefe Rei Sitiado), Forte de Bandidos (mini-chefe Capitão Bandido) e Torre
// do Mago Abandonada (feitiços raros, sem chefe). Ver docs/concept/estruturas.md §5.
// Reaproveita a infra de sala-de-chefe/descoberta de world/dungeons.ts (registerBossSite,
// registerDiscoverySite, registerRestoreHandler) — não duplica o sistema de spawn/respawn.
import { BlockVolume, Dimension, ItemStack, Vector3 } from "@minecraft/server";
import { COL, fx, hashStr, log, rng, sound } from "../core/util";
import { registerStructureType } from "./placement";
import { spawnMob } from "../realm/mobs";
import { ABILITIES } from "../classes/abilities";
import { makeScroll, SKILLS } from "../build/memory";
import { registerBossSite, registerDiscoverySite, registerRestoreHandler, recordChest, clearStaleSitesNear, resetChestCount } from "./dungeons";

function box(dim: Dimension, a: Vector3, b: Vector3, id: string) {
  try {
    dim.fillBlocks(new BlockVolume(a, b), id);
  } catch {}
}
function set(dim: Dimension, p: Vector3, id: string) {
  try {
    dim.setBlockType(p, id);
  } catch {}
}
function ringXZ(dim: Dimension, c: Vector3, r: number, id: string, h: number, gapAngle?: number, gapWidth = 0.5) {
  const n = Math.max(24, Math.round(r * 3));
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2;
    if (gapAngle !== undefined) {
      let d = Math.abs(((a - gapAngle + Math.PI) % (Math.PI * 2)) - Math.PI);
      if (d < gapWidth) continue;
    }
    const x = Math.round(c.x + Math.cos(a) * r);
    const z = Math.round(c.z + Math.sin(a) * r);
    for (let y = 0; y < h; y++) set(dim, { x, y: c.y + y, z }, id);
  }
}

// ================================================================================
// 1) CASTELO EM RUÍNAS — chefe Rei Sitiado (3 fases, ver world/enemies.ts ENEMY_AI.rei_sitiado)
// ================================================================================
function* buildCastelo(dim: Dimension, center: Vector3, siteId: string): Generator<void, void, void> {
  const R = rng(hashStr(siteId));
  clearStaleSitesNear(center, 90);
  resetChestCount(center);
  const c = { x: Math.floor(center.x), y: Math.floor(center.y) - 1, z: Math.floor(center.z) };
  const gapAngle = R.next() * Math.PI * 2;
  // muralha externa quebrada com brecha óbvia de entrada
  ringXZ(dim, c, 40, "minecraft:cobblestone", 1, undefined, 0);
  ringXZ(dim, c, 40, "minecraft:cracked_stone_bricks", 6, gapAngle, 0.45);
  ringXZ(dim, c, 40, "minecraft:mossy_stone_bricks", 7, gapAngle, 0.45);
  yield;
  // pátio nivelado + destroços
  box(dim, { x: c.x - 38, y: c.y, z: c.z - 38 }, { x: c.x + 38, y: c.y, z: c.z + 38 }, "minecraft:cobblestone");
  for (let k = 0; k < 18; k++) {
    const x = c.x + R.int(-34, 34);
    const z = c.z + R.int(-34, 34);
    if (Math.hypot(x - c.x, z - c.z) < 16) continue;
    set(dim, { x, y: c.y + 1, z }, R.pick(["minecraft:cobblestone", "minecraft:mossy_cobblestone", "minecraft:cracked_stone_bricks"]));
  }
  yield;
  // torres nos 4 cantos (quebradas em alturas diferentes)
  for (const [dx, dz] of [[-34, -34], [34, -34], [-34, 34], [34, 34]] as [number, number][]) {
    const h = R.int(10, 16);
    box(dim, { x: c.x + dx - 2, y: c.y, z: c.z + dz - 2 }, { x: c.x + dx + 2, y: c.y + h, z: c.z + dz + 2 }, "minecraft:stone_bricks");
    box(dim, { x: c.x + dx - 1, y: c.y + 1, z: c.z + dz - 1 }, { x: c.x + dx + 1, y: c.y + h - 1, z: c.z + dz + 1 }, "minecraft:air");
    yield;
  }
  // salão principal: anel interno levando ao trono
  box(dim, { x: c.x - 16, y: c.y, z: c.z - 16 }, { x: c.x + 16, y: c.y + 8, z: c.z + 16 }, "minecraft:stone_bricks");
  box(dim, { x: c.x - 15, y: c.y + 1, z: c.z - 15 }, { x: c.x + 15, y: c.y + 7, z: c.z + 15 }, "minecraft:air");
  box(dim, { x: c.x - 15, y: c.y, z: c.z - 15 }, { x: c.x + 15, y: c.y, z: c.z + 15 }, "minecraft:deepslate_tiles");
  for (const [dx, dz] of [[-14, 0], [14, 0], [0, -14], [0, 14]]) box(dim, { x: c.x + dx - 1, y: c.y + 1, z: c.z + dz - 1 }, { x: c.x + dx + 1, y: c.y + 3, z: c.z + dz + 1 }, "minecraft:air");
  for (let k = 0; k < 6; k++) set(dim, { x: c.x + R.int(-13, 13), y: c.y + 1, z: c.z + R.int(-13, 13) }, "minecraft:cobweb");
  yield;
  // sala do trono: arena circular do Rei Sitiado, pilares (caem na fase III via efeito visual)
  const throne = { x: c.x, y: c.y + 1, z: c.z };
  box(dim, { x: throne.x - 2, y: c.y, z: throne.z - 2 }, { x: throne.x + 2, y: c.y, z: throne.z + 2 }, "minecraft:chiseled_stone_bricks");
  for (const [dx, dz] of [[-9, -9], [9, -9], [-9, 9], [9, 9]]) box(dim, { x: c.x + dx - 1, y: c.y, z: c.z + dz - 1 }, { x: c.x + dx + 1, y: c.y + 8, z: c.z + dz + 1 }, "minecraft:cracked_stone_bricks");
  for (let k = 0; k < 4; k++) {
    const a = (Math.PI / 2) * k + Math.PI / 4;
    set(dim, { x: Math.round(c.x + Math.cos(a) * 12), y: c.y + 1, z: Math.round(c.z + Math.sin(a) * 12) }, "minecraft:soul_torch");
  }
  yield;
  // baú de loot no pátio (saque do castelo além da recompensa do chefe)
  const castleChest = { x: c.x + 10, y: c.y + 1, z: c.z + 10 };
  set(dim, castleChest, "minecraft:chest");
  try {
    const inv = dim.getBlock(castleChest)?.getComponent("minecraft:inventory")?.container;
    if (inv) {
      inv.addItem(new ItemStack("fendas:pena_celeste", 10 + R.int(0, 10)));
      inv.addItem(new ItemStack("minecraft:gold_ingot", R.int(2, 5)));
      inv.addItem(new ItemStack("minecraft:iron_ingot", R.int(2, 6)));
    }
  } catch {}
  recordChest(center);
  yield;
  // guardas de patrulha no pátio
  for (let k = 0; k < 2; k++) {
    const a = R.next() * Math.PI * 2;
    spawnMob(dim, "bandido_raso", { x: c.x + Math.cos(a) * 24, y: c.y + 1, z: c.z + Math.sin(a) * 24 }, { tag: "fendas_castle_mob:" + siteId });
  }
  registerBossSite({ siteId, kind: "rei_sitiado", label: "O Rei Sitiado (Castelo em Ruínas)", arena: { x: throne.x + 0.5, y: throne.y, z: throne.z + 0.5 }, radius: 11 });
  registerDiscoverySite(siteId, "Castelo em Ruínas", { x: c.x + 0.5, y: c.y, z: c.z + 0.5 });
  log(`castelo em ruínas (${siteId}) montado @ ${c.x},${c.z}`);
  yield;
}
function restoreCastelo(center: Vector3, siteId: string) {
  const c = { x: Math.floor(center.x), y: Math.floor(center.y) - 1, z: Math.floor(center.z) };
  registerBossSite({ siteId, kind: "rei_sitiado", label: "O Rei Sitiado (Castelo em Ruínas)", arena: { x: c.x + 0.5, y: c.y + 1, z: c.z + 0.5 }, radius: 11 });
  registerDiscoverySite(siteId, "Castelo em Ruínas", { x: c.x + 0.5, y: c.y, z: c.z + 0.5 });
}
registerStructureType({
  id: "castelo_ruinas",
  regionSize: 3000,
  triggerRadius: 200,
  footprint: 44,
  biomeAvoid: ["ocean", "river", "beach", "swamp", "jungle", "mushroom_fields"],
  build: buildCastelo,
});
registerRestoreHandler("castelo_ruinas", restoreCastelo);

// ================================================================================
// 2) FORTE DE BANDIDOS — mini-chefe Capitão Bandido
// ================================================================================
function* buildForte(dim: Dimension, center: Vector3, siteId: string): Generator<void, void, void> {
  const R = rng(hashStr(siteId));
  clearStaleSitesNear(center, 60);
  resetChestCount(center);
  const c = { x: Math.floor(center.x), y: Math.floor(center.y) - 1, z: Math.floor(center.z) };
  const gapAngle = R.next() * Math.PI * 2;
  ringXZ(dim, c, 16, "minecraft:oak_log", 4, gapAngle, 0.4);
  ringXZ(dim, c, 16, "minecraft:cobblestone", 1, undefined, 0);
  yield;
  // torres de vigia nos cantos da paliçada
  for (const a of [Math.PI / 4, (3 * Math.PI) / 4, (5 * Math.PI) / 4, (7 * Math.PI) / 4]) {
    const x = Math.round(c.x + Math.cos(a) * 16);
    const z = Math.round(c.z + Math.sin(a) * 16);
    box(dim, { x: x - 1, y: c.y, z: z - 1 }, { x: x + 1, y: c.y + 6, z: z + 1 }, "minecraft:oak_log");
    box(dim, { x: x - 1, y: c.y + 4, z: z - 1 }, { x: x + 1, y: c.y + 4, z: z + 1 }, "minecraft:oak_planks");
  }
  yield;
  // jaulas de prisioneiros (gancho de side-quest de resgate)
  box(dim, { x: c.x - 8, y: c.y, z: c.z + 4 }, { x: c.x - 4, y: c.y + 2, z: c.z + 8 }, "minecraft:iron_bars");
  box(dim, { x: c.x - 7, y: c.y + 1, z: c.z + 5 }, { x: c.x - 5, y: c.y + 1, z: c.z + 7 }, "minecraft:air");
  yield;
  // fogueiras espalhadas sem organização ("cada bandido fez seu canto")
  for (let k = 0; k < 4; k++) set(dim, { x: c.x + R.int(-12, 12), y: c.y + 1, z: c.z + R.int(-12, 12) }, "minecraft:campfire");
  // baú de loot perto das jaulas (saque do forte)
  const forteChest = { x: c.x - 8, y: c.y + 1, z: c.z + 2 };
  set(dim, forteChest, "minecraft:chest");
  try {
    const inv = dim.getBlock(forteChest)?.getComponent("minecraft:inventory")?.container;
    if (inv) {
      inv.addItem(new ItemStack("fendas:pena_celeste", 6 + R.int(0, 8)));
      inv.addItem(new ItemStack("minecraft:arrow", 16));
      inv.addItem(new ItemStack("minecraft:iron_ingot", R.int(1, 3)));
    }
  } catch {}
  recordChest(center);
  // tenda do capitão (arena final, espaço aberto)
  const tent = { x: c.x, y: c.y + 1, z: c.z - 6 };
  box(dim, { x: tent.x - 5, y: c.y, z: tent.z - 5 }, { x: tent.x + 5, y: c.y, z: tent.z + 5 }, "minecraft:red_wool");
  box(dim, { x: tent.x - 4, y: c.y, z: tent.z - 4 }, { x: tent.x + 4, y: c.y, z: tent.z + 4 }, "minecraft:cobblestone");
  yield;
  for (let k = 0; k < 2 + R.int(0, 1); k++) {
    const a = R.next() * Math.PI * 2;
    spawnMob(dim, R.chance(0.3) ? "bandido_arqueiro" : "bandido_raso", { x: c.x + Math.cos(a) * 12, y: c.y + 1, z: c.z + Math.sin(a) * 12 }, { tag: "fendas_fort_mob:" + siteId });
  }
  registerBossSite({ siteId, kind: "capitao_bandido", label: "Capitão Bandido (Forte de Bandidos)", arena: { x: tent.x + 0.5, y: tent.y, z: tent.z + 0.5 }, radius: 8 });
  registerDiscoverySite(siteId, "Forte de Bandidos", { x: c.x + 0.5, y: c.y, z: c.z + 0.5 });
  log(`forte de bandidos (${siteId}) montado @ ${c.x},${c.z}`);
  yield;
}
function restoreForte(center: Vector3, siteId: string) {
  const c = { x: Math.floor(center.x), y: Math.floor(center.y) - 1, z: Math.floor(center.z) };
  const tent = { x: c.x, y: c.y + 1, z: c.z - 6 };
  registerBossSite({ siteId, kind: "capitao_bandido", label: "Capitão Bandido (Forte de Bandidos)", arena: { x: tent.x + 0.5, y: tent.y, z: tent.z + 0.5 }, radius: 8 });
  registerDiscoverySite(siteId, "Forte de Bandidos", { x: c.x + 0.5, y: c.y, z: c.z + 0.5 });
}
registerStructureType({
  id: "forte_bandidos",
  regionSize: 1200,
  triggerRadius: 150,
  footprint: 22,
  biomeAvoid: ["ocean", "river", "beach", "swamp", "jungle", "frozen", "snow", "ice"],
  build: buildForte,
});
registerRestoreHandler("forte_bandidos", restoreForte);

// ================================================================================
// 3) TORRE DO MAGO ABANDONADA — feitiços raros, sem chefe (cultistas guardando o topo)
// ================================================================================
const TOWER_FLOORS = 5;
const TOWER_FLOOR_H = 4;

function* buildTorre(dim: Dimension, center: Vector3, siteId: string): Generator<void, void, void> {
  const R = rng(hashStr(siteId));
  clearStaleSitesNear(center, 30);
  resetChestCount(center);
  const c = { x: Math.floor(center.x), y: Math.floor(center.y) - 1, z: Math.floor(center.z) };
  const RAD = 5;
  const totalH = TOWER_FLOORS * TOWER_FLOOR_H + 2;
  // casco externo (quartzo/purpur arcano)
  for (let y = 0; y < totalH; y++) {
    const shell = y % (TOWER_FLOOR_H * 2) < TOWER_FLOOR_H ? "minecraft:quartz_bricks" : "minecraft:purpur_block";
    for (let i = 0; i < 28; i++) {
      const a = (i / 28) * Math.PI * 2;
      set(dim, { x: Math.round(c.x + Math.cos(a) * RAD), y: c.y + y, z: Math.round(c.z + Math.sin(a) * RAD) }, shell);
    }
    if (y % 6 === 0) yield;
  }
  // oco por dentro + piso de cada andar + escada em caracol (alavancas de puzzle no andar do meio)
  box(dim, { x: c.x - RAD + 1, y: c.y, z: c.z - RAD + 1 }, { x: c.x + RAD - 1, y: c.y + totalH, z: c.z + RAD - 1 }, "minecraft:air");
  for (let f = 0; f <= TOWER_FLOORS; f++) {
    const fy = c.y + f * TOWER_FLOOR_H;
    box(dim, { x: c.x - RAD + 1, y: fy, z: c.z - RAD + 1 }, { x: c.x + RAD - 1, y: fy, z: c.z + RAD - 1 }, f === TOWER_FLOORS ? "minecraft:purpur_pillar" : "minecraft:end_stone_bricks");
    // abertura central (escada em caracol via vacuidade + escadas decorativas)
    box(dim, { x: c.x - 1, y: fy, z: c.z - 1 }, { x: c.x + 1, y: fy, z: c.z + 1 }, "minecraft:air");
    if (f < TOWER_FLOORS) set(dim, { x: c.x, y: fy + 1, z: c.z }, "minecraft:end_rod");
    const ang = f * 1.3;
    for (let s = 0; s < TOWER_FLOOR_H; s++) {
      const a = ang + s * 0.5;
      set(dim, { x: Math.round(c.x + Math.cos(a) * 2), y: fy + s, z: Math.round(c.z + Math.sin(a) * 2) }, "minecraft:purpur_slab");
    }
    // decoração arcana por andar: estantes, luz, vidro colorido
    for (let k = 0; k < 2; k++) {
      const a = R.next() * Math.PI * 2;
      set(dim, { x: Math.round(c.x + Math.cos(a) * (RAD - 2)), y: fy + 1, z: Math.round(c.z + Math.sin(a) * (RAD - 2)) }, R.pick(["minecraft:bookshelf", "minecraft:amethyst_block", "minecraft:purple_stained_glass"]));
    }
    if (f === 2) {
      // andar do puzzle: alavanca decorativa (reaproveita o tipo "puzzle" das Expedições em miniatura)
      set(dim, { x: c.x + 2, y: fy + 1, z: c.z }, "minecraft:lever");
    }
    if (f >= 1 && f < TOWER_FLOORS && R.chance(0.6)) spawnMob(dim, "cultista_iniciado", { x: c.x + 2.5, y: fy + 1, z: c.z }, { tag: "fendas_tower_mob:" + siteId });
    yield;
  }
  // topo: biblioteca com baú de feitiços raros + 1-2 guardas
  const topY = c.y + TOWER_FLOORS * TOWER_FLOOR_H + 1;
  box(dim, { x: c.x - RAD + 1, y: topY, z: c.z - RAD + 1 }, { x: c.x + RAD - 1, y: topY, z: c.z + RAD - 1 }, "minecraft:end_stone_bricks");
  box(dim, { x: c.x - 1, y: topY - 1, z: c.z - 1 }, { x: c.x + 1, y: topY - 1, z: c.z + 1 }, "minecraft:end_stone_bricks"); // fecha a abertura central no topo
  for (let k = 0; k < 4; k++) {
    const a = (Math.PI / 2) * k;
    set(dim, { x: Math.round(c.x + Math.cos(a) * 3), y: topY + 1, z: Math.round(c.z + Math.sin(a) * 3) }, "minecraft:lectern");
  }
  const chestPos = { x: c.x, y: topY + 1, z: c.z };
  set(dim, chestPos, "minecraft:chest");
  try {
    const inv = dim.getBlock(chestPos)?.getComponent("minecraft:inventory")?.container;
    if (inv) {
      const spellIds = Object.keys(SKILLS).filter((id) => SKILLS[id].school === "feitico" || SKILLS[id].school === "encantamento");
      const picks = new Set<string>();
      while (picks.size < Math.min(2, spellIds.length)) picks.add(R.pick(spellIds));
      let slot = 0;
      for (const id of picks) inv.setItem(slot++, makeScroll(id, ABILITIES.get(id)?.name ?? id));
      inv.setItem(slot, new ItemStack("minecraft:amethyst_shard", 2 + R.int(0, 3)));
    }
  } catch {}
  recordChest(center);
  fx(dim, "fendas:column", { ...chestPos, y: chestPos.y + 1 }, { color: COL.arcano, radius: 0.8, count: 30, speed: 2 });
  sound(dim, "random.orb", chestPos, 0.8, 1.2);
  for (let k = 0; k < 2; k++) {
    const a = R.next() * Math.PI * 2;
    spawnMob(dim, "cultista_iniciado", { x: c.x + Math.cos(a) * 2, y: topY + 1, z: c.z + Math.sin(a) * 2 }, { tag: "fendas_tower_mob:" + siteId });
  }
  registerDiscoverySite(siteId, "Torre do Mago Abandonada", { x: c.x + 0.5, y: c.y, z: c.z + 0.5 });
  log(`torre do mago abandonada (${siteId}) montada @ ${c.x},${c.z}, baú em ${chestPos.x},${chestPos.y},${chestPos.z}`);
  yield;
}
function restoreTorre(center: Vector3, siteId: string) {
  const c = { x: Math.floor(center.x), y: Math.floor(center.y) - 1, z: Math.floor(center.z) };
  registerDiscoverySite(siteId, "Torre do Mago Abandonada", { x: c.x + 0.5, y: c.y, z: c.z + 0.5 });
}
registerStructureType({
  id: "torre_mago",
  regionSize: 1500,
  triggerRadius: 150,
  footprint: 10,
  biomeAvoid: ["ocean", "river", "beach"],
  build: buildTorre,
});
registerRestoreHandler("torre_mago", restoreTorre);
