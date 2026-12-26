/** Confere no motor real que as .mcstructure carregam, giram e mantêm os estados. scriptevent fendas:simestruturas */
import { system, world } from "@minecraft/server";
import { log } from "../core/util";
import { VILA_LAYOUTS } from "../world/vila_layouts";
import { connectChains, placeBuilding } from "../world/estruturas";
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
    const ids = world.structureManager.getPackStructureIds();
    const semPeca = VILA_LAYOUTS.abadia.places.filter((q) => !ids.includes("fendas:" + q.id)).map((q) => q.id);
    check("peças da Abadia carregadas", !semPeca.length, semPeca.join());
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
      // varal de orvalho 9x6x3: 7 correntes deitadas, 5 com fio pendurado, 2 encostadas em postes
      const w = { x: at.x, y: o.y + 12, z: at.z };
      placeBuilding(dim, "feerico_orvalho", w, f);
      await wait(5);
      connectChains(dim, w, { x: w.x + (f % 2 ? 2 : 8), y: w.y + 5, z: w.z + (f % 2 ? 8 : 2) });
      const states = [0, 1, 2, 3, 4, 5, 6].map((i) => dim.getBlock(f % 2 ? { x: w.x + 1, y: w.y + 4, z: w.z + 1 + i } : { x: w.x + 1 + i, y: w.y + 4, z: w.z + 1 })?.permutation);
      const ours = states.filter((q) => q?.type.id === "fendas:corrente");
      const st2 = (k: string, v: unknown) => ours.filter((q) => (q as any).getState(k) === v).length;
      const res = [ours.length, st2("fendas:queda", true), st2("fendas:ponta", true), st2("fendas:eixo", f % 2 ? "z" : "x")].join("/");
      check(`facing ${f}: correntes conectadas`, res === "5/5/2/5", res);
    }
  } catch (e) {
    fails++;
    log("ERRO", String(e));
  }
  if (tam.hasTickingArea("simestr")) tam.removeTickingArea("simestr");
  log(`===== SIM (estruturas) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
