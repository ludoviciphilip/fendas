/** Que caixa o servidor aceita em calculateClosestBiomeFromSeed, o que devolve e quanto custa. scriptevent fendas:simbioma */
import { system, world } from "@minecraft/server";
import { log } from "../core/util";
import { caixaDeBioma } from "../world/placement";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function run() {
  log("===== SIM (bioma) =====");
  const dim = world.getDimension("overworld");
  let serve = 0;
  const mede = (rotulo: string, bioma: string, y: number, caixa?: { x: number; y: number; z: number }) => {
    const t = Date.now();
    try {
      const h = dim.calculateClosestBiomeFromSeed({ x: 0, y, z: 0 }, bioma, caixa ? { boundingSize: caixa } : undefined);
      serve++;
      log(`BIOMA ${rotulo} ${bioma} y=${y}: ${h ? `${Math.round(h.x)},${Math.round(h.y)},${Math.round(h.z)}` : "nada"} em ${Date.now() - t} ms`);
    } catch (e) {
      log(`BIOMA ${rotulo} ${bioma} y=${y}: ERROU ${String(e).slice(0, 120)}`);
    }
  };
  for (const y of [1, 8, 16, 32, 63, 64, 65, 128, 256, 319, 320, 384, 385, 512]) {
    mede(`1500x${y}`, "minecraft:swampland", 64, { x: 1500, y, z: 1500 });
    await wait(4);
  }
  for (const x of [256, 750, 1024, 1500, 2048, 4096, 6400]) {
    mede(`${x}x384`, "minecraft:swampland", 64, { x, y: 384, z: x });
    await wait(4);
  }
  for (const b of ["minecraft:swampland", "minecraft:mangrove_swamp", "minecraft:roofed_forest", "minecraft:taiga", "minecraft:jungle", "minecraft:ice_plains"]) {
    mede("sem caixa", b, 64);
    await wait(10);
  }
  // a caixa que o jogo usa, nos dois tamanhos de região
  serve = 0;
  for (const lado of [750, 1500]) mede("do jogo", "minecraft:taiga", 64, caixaDeBioma(lado));
  serve = serve === 2 ? 1 : 0;
  log(`===== SIM (bioma) ${serve ? "OK" : "FALHOU (1)"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simbioma") void run();
});
