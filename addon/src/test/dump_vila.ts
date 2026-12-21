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
  if (id.includes("dirt_path")) return ":";
  if (id.includes("farmland") || id === "minecraft:wheat") return "f";
  if (id.includes("mycelium") || id.includes("moss_block") || id.includes("grass") || id.includes("coarse_dirt") || id.includes("mud") || id.includes("dirt") || id.includes("podzol")) return ",";
  if (id.includes("sand") || id.includes("gravel")) return "s";
  if (id.includes("moss_carpet")) return ";";
  if (id.includes("lantern") || id.includes("shroomlight") || id.includes("sea_pickle") || id.includes("glowstone")) return "*";
  if (id.includes("mushroom")) return "m";
  if (id.includes("fence") || id.includes("wall")) return "|";
  if (id.includes("leaves") || id.includes("azalea")) return "L";
  if (id.includes("log") || id.includes("planks") || id.includes("hay") || id.includes("slab") || id.includes("stairs") || id.includes("trapdoor")) return "w";
  if (id.includes("stone") || id.includes("cobble")) return "#";
  if (id.includes("chest") || id.includes("barrel") || id.includes("furnace") || id.includes("anvil") || id.includes("smoker") || id.includes("crafting") || id.includes("cartography") || id.includes("loom") || id.includes("lectern") || id.includes("bookshelf")) return "C";
  if (id.includes("bed")) return "B";
  if (id.includes("flower") || id.includes("allium") || id.includes("cornflower") || id.includes("petals") || id.includes("bluet") || id.includes("tulip")) return "F";
  if (id.includes("ladder") || id.includes("trapdoor") || id.includes("sign") || id.includes("door") || id.includes("chain")) return "d";
  if (id.includes("dripstone") || id.includes("lily_pad")) return "p";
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

async function dumpAll() {
  const vs = allVillages();
  const vH = vs.filter((v) => v.raceId === "herdeiro").pop();
  const vF = vs.filter((v) => v.raceId === "feerico").pop();
  if (!vH && !vF) {
    log("VDUMP: nenhuma vila registrada ainda — rode fendas:simvila antes");
    return;
  }
  const dim = world.getDimension("overworld");
  const tam = world.tickingAreaManager;
  const areas: string[] = [];
  for (const [label, v, radius] of [
    ["H", vH, 44],
    ["F", vF, 35],
  ] as const) {
    if (!v) continue;
    const id = "dumpvila_" + label;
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
  if (vH) dumpVillage("herdeiro", vH.center, 44);
  if (vF) dumpVillage("feerico", vF.center, 35);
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
