/**
 * Ferramentas de depuração do Arquipélago (SÓ pacote de TESTE).
 * - `scriptevent fendas:regenrealm` — apaga a área de uma ou todas as ilhas e
 *   força regeneração completa (sem precisar derrubar o mundo de teste).
 * - `scriptevent fendas:heightmap <ilhaId>` — despeja o mapa de alturas da
 *   ilha no log (linhas "HM|id|dz|y0,y1,y2,...") para virar PNG fora do jogo.
 */
import { BlockVolume, system } from "@minecraft/server";
import { log } from "../core/util";
import { worldSet } from "../core/data";
import { arqDim, ensureGenerated, ISLANDS, ISLAND_BY_ID, withArea, awaitJob } from "../realm/arquipelago";

function* clearIsland(dim: ReturnType<typeof arqDim>, is: (typeof ISLANDS)[number]): Generator<void, void, void> {
  const R = Math.ceil(is.r * 1.4) + 6;
  const x0 = is.c.x - R, x1 = is.c.x + R;
  const z0 = is.c.z - R, z1 = is.c.z + R;
  const y0 = is.c.y - is.depth - 12, y1 = is.c.y + 45;
  let n = 0;
  for (let x = x0; x <= x1; x += 16) {
    const xe = Math.min(x + 15, x1);
    for (let z = z0; z <= z1; z += 16) {
      const ze = Math.min(z + 15, z1);
      try {
        dim.fillBlocks(new BlockVolume({ x, y: y0, z }, { x: xe, y: y1, z: ze }), "minecraft:air");
      } catch (e) {
        log("clearIsland falhou", is.id, String(e));
      }
      if (++n % 2 === 0) yield;
    }
  }
}

async function regenRealm(which: string) {
  const dim = arqDim();
  const targets = which && which !== "tudo" ? ISLANDS.filter((i) => i.id === which) : ISLANDS;
  if (!targets.length) {
    log("regenrealm: ilha desconhecida", which);
    return;
  }
  log(`regenrealm: limpando ${targets.length} ilha(s)…`);
  for (const is of targets) {
    const R = Math.ceil(is.r * 1.4) + 8;
    await withArea(dim, "fendas_clear_" + is.id, { x: is.c.x - R, y: is.c.y - is.depth - 12, z: is.c.z - R }, { x: is.c.x + R, y: is.c.y + 45, z: is.c.z + R }, async () => {
      await awaitJob(clearIsland(dim, is));
    });
  }
  worldSet("arq_gen", 0); // < GEN_VERSION força generateAll() inteiro na próxima ensureGenerated()
  log("regenrealm: regenerando tudo…");
  await ensureGenerated();
}

async function dumpHeightmap(id: string) {
  const is = ISLAND_BY_ID.get(id);
  if (!is) {
    log("heightmap: ilha desconhecida", id);
    return;
  }
  const dim = arqDim();
  const R = Math.ceil(is.r * 1.3) + 2;
  await withArea(dim, "fendas_hm", { x: is.c.x - R, y: is.c.y - is.depth - 12, z: is.c.z - R }, { x: is.c.x + R, y: is.c.y + 45, z: is.c.z + R }, async () => {
    for (let dz = -R; dz <= R; dz++) {
      const row: number[] = [];
      for (let dx = -R; dx <= R; dx++) {
        try {
          const b = dim.getTopmostBlock({ x: is.c.x + dx, z: is.c.z + dz });
          row.push(b ? b.y : -999);
        } catch {
          row.push(-999);
        }
      }
      log(`HM|${id}|${dz}|${row.join(",")}`);
      await new Promise<void>((r) => system.runTimeout(() => r(), 1));
    }
  });
  log(`heightmap: concluído para ${id} (R=${R})`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:regenrealm") void regenRealm(ev.message.trim());
  if (ev.id === "fendas:heightmap") void dumpHeightmap(ev.message.trim());
});
