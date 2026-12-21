/** Confere no motor real que as .mcstructure carregam, giram e mantêm os estados. scriptevent fendas:simestruturas */
import { system, world } from "@minecraft/server";
import { log } from "../core/util";
import { placeBuilding } from "../world/estruturas";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simestruturas") void run();
});
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simestruturas]", n, x ? "— " + x : ""));
  log("===== SIM (estruturas) =====");
  const dim = world.getDimension("overworld");
  const tam = world.tickingAreaManager;
  const o = { x: TEST_ZONE_X, y: 200, z: TEST_ZONE_Z + 500 };
  try {
    if (tam.hasTickingArea("simestr")) tam.removeTickingArea("simestr");
    await Promise.race([tam.createTickingArea("simestr", { dimension: dim, from: o, to: { x: o.x + 80, y: 220, z: o.z + 16 } }), wait(600)]);
    log("[simestruturas] ids", world.structureManager.getPackStructureIds().filter((i) => i.startsWith("fendas:")).join(","));
    const S = 11; // tenda 11x11; fogueira em (9,1,0), baú em (8,1,8)
    const rot = (x: number, z: number, f: number) => (f === 0 ? [x, z] : f === 1 ? [z, S - 1 - x] : f === 2 ? [S - 1 - x, S - 1 - z] : [S - 1 - z, x]);
    for (const f of [0, 1, 2, 3] as const) {
      const at = { x: o.x + f * 18, y: o.y, z: o.z };
      placeBuilding(dim, "mudapele_tenda", at, f);
      await wait(5);
      const get = (x: number, y: number, z: number) => {
        const [rx, rz] = rot(x, z, f);
        return dim.getBlock({ x: at.x + rx, y: at.y + y, z: at.z + rz });
      };
      check(`facing ${f}: fogueira no lugar`, get(9, 1, 0)?.typeId === "minecraft:campfire", get(9, 1, 0)?.typeId);
      check(`facing ${f}: baú no lugar`, get(8, 1, 8)?.typeId === "minecraft:chest", get(8, 1, 8)?.typeId);
      const st = get(1, 3, 3);
      // lado alto aponta para dentro (+x local)
      const dir = [0, 3, 1, 2][f];
      check(`facing ${f}: escada virada para dentro`, st?.typeId === "minecraft:spruce_stairs" && st.permutation.getState("weirdo_direction") === dir, `${st?.typeId} ${st?.permutation.getState("weirdo_direction")} esperado ${dir}`);
      check(`facing ${f}: vazio não apaga`, get(0, 5, 0)?.isAir === true);
    }
  } catch (e) {
    fails++;
    log("ERRO", String(e));
  }
  if (tam.hasTickingArea("simestr")) tam.removeTickingArea("simestr");
  log(`===== SIM (estruturas) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
