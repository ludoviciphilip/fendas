/** Castelo, forte, torre e acampamento no motor: peças, baús, guardas, chefe. scriptevent fendas:simraras */
import { system, world } from "@minecraft/server";
import { living, log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { ESTRUTURAS, marcoPos } from "../world/castles";
import { bossSiteNearXZ } from "../world/dungeons";
import { forceGenerateStructure } from "../world/placement";
import { MARCOS, VILA_LAYOUTS } from "../world/vila_layouts";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simraras]", n, x ? "— " + x : ""));
  log("===== SIM (raras) =====");
  const dim = world.getDimension("overworld");
  let k = 0;
  for (const [id, E] of Object.entries(ESTRUTURAS)) {
    const t0 = system.currentTick;
    const c = await forceGenerateStructure(id, { x: TEST_ZONE_X + 9000 + k++ * 300, y: 80, z: TEST_ZONE_Z + 3000 });
    check(`${id}: gerou`, !!c, c ? `${c.x},${c.y},${c.z} em ${Math.round((system.currentTick - t0) / 20)} s` : "");
    if (!c) continue;
    const M = MARCOS[E.arte], F = VILA_LAYOUTS[E.arte].footprint;
    await withArea(dim, "simraras", { x: c.x - F, y: c.y, z: c.z - F }, { x: c.x + F, y: c.y + 30, z: c.z + F }, async () => {
      await wait(60);
      const cheios = M.chests.filter((m) => {
        const inv = dim.getBlock(marcoPos(c, m))?.getComponent("minecraft:inventory")?.container;
        return !!inv && inv.emptySlotsCount < inv.size;
      });
      check(`${id}: baús com itens`, cheios.length === M.chests.length, `${cheios.length}/${M.chests.length}`);
      const pontos = [...M.guards, ...(M.boss ? [M.boss] : [])];
      const ruins = pontos.filter((m) => {
        const p = marcoPos(c, m);
        const chao = dim.getBlock({ ...p, y: p.y - 1 });
        return !chao || chao.isAir || [0, 1].some((h) => { const b = dim.getBlock({ ...p, y: p.y + h }); return !b || !(b.isAir || /carpet|grass$|fern|bush|luz_/.test(b.typeId)); });
      });
      check(`${id}: guardas e chefe com piso e espaço`, !ruins.length, JSON.stringify(ruins));
      const g = dim.getEntities({ location: c, maxDistance: F + 40 }).filter((e) => living(e) && e.getTags().some((t) => t.startsWith(E.tag)));
      check(`${id}: guardas vivos`, g.length >= M.guards.length, `${g.length}/${M.guards.length} alturas ${g.map((e) => Math.round(e.location.y - c.y)).join(",")}`);
      const s = bossSiteNearXZ(c.x, c.z, F + 10);
      check(`${id}: chefe registrado`, !!s === !!E.boss, s?.kind);
      const it = dim.getEntities({ type: "minecraft:item", location: c, maxDistance: F });
      check(`${id}: sem itens caídos`, !it.length, it.slice(0, 6).map((e) => (e.getComponent("minecraft:item") as { itemStack?: { typeId: string } } | undefined)?.itemStack?.typeId).join(","));
    });
  }
  log(`===== SIM (raras) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simraras") run().catch((e) => log("===== SIM (raras) FALHOU", String(e)));
});
