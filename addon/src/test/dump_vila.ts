/**
 * Debug SÓ de teste: dump visual (ASCII/top-down + cortes verticais) das vilas geradas, para o
 * arquiteto renderizar com PIL fora do jogo e conferir floating/escuridão/variedade.
 * Disparo: scriptevent fendas:dumpvila (usa as vilas já registradas por `allVillages()`).
 */
import { Dimension, Vector3, system, world } from "@minecraft/server";
import { log } from "../core/util";
import { allVillages } from "../world/villages";

function charFor(id: string): string {
  if (id === "minecraft:air") return ".";
  if (id.includes("water")) return "~";
  if (id.includes("dirt_path") || id.includes("scaffolding")) return ":";
  if (id.includes("farmland") || id === "minecraft:wheat") return "f";
  if (id.includes("mycelium") || id.includes("moss_block") || id.includes("grass") || id.includes("coarse_dirt") || id.includes("mud") || id.includes("dirt") || id.includes("podzol")) return ",";
  if (id.includes("sand") || id.includes("gravel")) return "s";
  if (id.includes("moss_carpet")) return ";";
  if (id.includes("lantern") || id.includes("shroomlight") || id.includes("sea_pickle") || id.includes("glowstone") || id.includes("end_rod") || id.includes("copper_bulb")) return "*";
  if (id.includes("mushroom")) return "m";
  if (id.includes("fence") || id.includes("wall") || id.includes("iron_bars")) return "|";
  if (id.includes("leaves") || id.includes("azalea")) return "L";
  if (id.includes("copper")) return "c";
  if (id.includes("amethyst")) return "A";
  if (id.includes("wool") || id.includes("bone_block") || id.includes("bamboo")) return "b";
  if (id.includes("glass") || id.includes("tinted_glass")) return "g";
  if (id.includes("terracotta") || id.includes("red_sand")) return "T";
  if (id.includes("vine") || id.includes("fern") || id.includes("sapling") || id.includes("dripleaf") || id.includes("bush") || id.includes("spore") || id.includes("fungus") || id.includes("nylium") || id.includes("roots_block")) return "L";
  if (id.includes("log") || id.includes("planks") || id.includes("hay") || id.includes("slab") || id.includes("stairs") || id.includes("trapdoor") || id.includes("roots")) return "w";
  if (id.includes("stone") || id.includes("cobble") || id.includes("calcite") || id.includes("tuff") || id.includes("quartz") || id.includes("deepslate") || id.includes("concrete")) return "#";
  if (id.includes("chest") || id.includes("barrel") || id.includes("furnace") || id.includes("anvil") || id.includes("smoker") || id.includes("crafting") || id.includes("cartography") || id.includes("loom") || id.includes("lectern") || id.includes("bookshelf") || id.includes("smithing") || id.includes("composter") || id.includes("cauldron") || id.includes("bell") || id.includes("lightning_rod")) return "C";
  if (id.includes("bed")) return "B";
  if (id.includes("flower") || id.includes("allium") || id.includes("cornflower") || id.includes("petals") || id.includes("bluet") || id.includes("tulip")) return "F";
  if (id.includes("ladder") || id.includes("trapdoor") || id.includes("sign") || id.includes("door") || id.includes("chain")) return "d";
  if (id.includes("dripstone") || id.includes("lily_pad")) return "p";
  if (id.includes("campfire")) return "^";
  if (id.includes("coral")) return "~";
  if (id.includes("granite") || id.includes("diorite") || id.includes("andesite") || id.includes("clay")) return "#";
  if (id.includes("snow") || id.includes("ice")) return "n";
  if (id.includes("_ore")) return "o";
  return "?";
}

function topChar(dim: Dimension, x: number, z: number, capY: number): string {
  try {
    const top = dim.getTopmostBlock({ x, z });
    if (!top || top.y > capY + 40) return "?";
    return charFor(top.typeId);
  } catch {
    return "?";
  }
}

function sliceChar(dim: Dimension, x: number, y: number, z: number): string {
  try {
    return charFor(dim.getBlock({ x, y, z })?.typeId ?? "minecraft:air");
  } catch {
    return "?";
  }
}

function dumpVillage(label: string, center: Vector3, radius: number) {
  const dim = world.getDimension("overworld");
  const cx = Math.round(center.x);
  const cz = Math.round(center.z);
  const groundY = Math.round(center.y) - 1;
  log(`VDUMP meta ${label} cx=${cx} cz=${cz} groundY=${groundY} radius=${radius}`);
  for (let dz = -radius; dz <= radius; dz++) {
    let row = "";
    for (let dx = -radius; dx <= radius; dx++) row += topChar(dim, cx + dx, cz + dz, groundY);
    log(`VDUMP top ${label} ${dz} ${row}`);
  }
  // corte vertical 1: ao longo de X, em z = cz (passando pelo marco central)
  for (let dy = 14; dy >= -2; dy--) {
    let row = "";
    for (let dx = -radius; dx <= radius; dx++) row += sliceChar(dim, cx + dx, groundY + dy, cz);
    log(`VDUMP sliceX ${label} ${dy} ${row}`);
  }
  // corte vertical 2: ao longo de Z, em x = cx
  for (let dy = 14; dy >= -2; dy--) {
    let row = "";
    for (let dz = -radius; dz <= radius; dz++) row += sliceChar(dim, cx, groundY + dy, cz + dz);
    log(`VDUMP sliceZ ${label} ${dy} ${row}`);
  }
  log(`VDUMP done ${label}`);
}

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));

const RADIUS_BY_RACE: Record<string, number> = {
  herdeiro: 44,
  feerico: 35,
  shadar: 42,
  mudapele: 35,
  ventano: 45,
  forjado: 38,
};

async function dumpAll() {
  const vs = allVillages();
  if (vs.length === 0) {
    log("VDUMP: nenhuma vila registrada ainda — rode fendas:simvila / fendas:simvila2 antes");
    return;
  }
  const dim = world.getDimension("overworld");
  const tam = world.tickingAreaManager;
  const areas: string[] = [];
  const latest = new Map<string, (typeof vs)[number]>();
  for (const v of vs) latest.set(v.raceId, v); // allVillages() está em ordem de criação — pega a última de cada raça
  for (const [raceId, v] of latest) {
    const radius = RADIUS_BY_RACE[raceId] ?? 40;
    const id = "dumpvila_" + raceId;
    areas.push(id);
    try {
      if (tam.hasTickingArea(id)) tam.removeTickingArea(id);
      await Promise.race([
        tam.createTickingArea(id, { dimension: dim, from: { x: v.center.x - radius - 2, y: v.center.y - 10, z: v.center.z - radius - 2 }, to: { x: v.center.x + radius + 2, y: v.center.y + 20, z: v.center.z + radius + 2 } }),
        wait(100),
      ]);
    } catch {}
  }
  await wait(20);
  for (const [raceId, v] of latest) dumpVillage(raceId, v.center, RADIUS_BY_RACE[raceId] ?? 40);
  for (const id of areas) {
    try {
      if (tam.hasTickingArea(id)) tam.removeTickingArea(id);
    } catch {}
  }
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id !== "fendas:dumpvila") return;
  void dumpAll();
});

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id !== "fendas:dumpdebug") return;
  void (async () => {
    const vs = allVillages();
    const vH = vs.filter((v) => v.raceId === "herdeiro").pop();
    if (!vH) return;
    const dim = world.getDimension("overworld");
    const tam = world.tickingAreaManager;
    const id = "dumpdebug_H";
    try {
      if (tam.hasTickingArea(id)) tam.removeTickingArea(id);
      await Promise.race([
        tam.createTickingArea(id, { dimension: dim, from: { x: vH.center.x - 46, y: vH.center.y - 10, z: vH.center.z - 46 }, to: { x: vH.center.x + 46, y: vH.center.y + 20, z: vH.center.z + 46 } }),
        wait(100),
      ]);
    } catch {}
    await wait(20);
    const cx = Math.round(vH.center.x);
    const cz = Math.round(vH.center.z);
    const seen = new Set<string>();
    for (let dx = -44; dx <= 44; dx += 3) {
      for (let dz = -44; dz <= 44; dz += 3) {
        try {
          const top = dim.getTopmostBlock({ x: cx + dx, z: cz + dz });
          if (top) seen.add(top.typeId);
        } catch {}
      }
    }
    log("VDEBUG ids: " + [...seen].join(","));
    try {
      if (tam.hasTickingArea(id)) tam.removeTickingArea(id);
    } catch {}
  })();
});
