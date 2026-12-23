/** Feixes de luz: gera a construção e confere a coluna. scriptevent fendas:simfeixes */
import { GameMode, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { ABRE, FEIXES, ergueFeixe, feixeEm } from "../world/atmosfera";
import { ESTRUTURAS } from "../world/castles";
import { forceGenerateStructure } from "../world/placement";
import { VILA_LAYOUTS } from "../world/vila_layouts";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simfeixes]", n, x));
  const dim = world.getDimension("overworld");
  const p = spawnSimulatedPlayer({ dimension: dim, x: TEST_ZONE_X, y: 200, z: TEST_ZONE_Z }, "Andarilho" + (system.currentTick % 1000), GameMode.Creative) as unknown as Player;
  let k = 0;
  try {
    await wait(20);
    for (const [arte, F0] of Object.entries(FEIXES)) {
      const bloco = `fendas:feixe${F0.cor ?? ""}`;
      const tipo = Object.entries(ESTRUTURAS).find(([, E]) => E.arte === arte)?.[0] ?? "dungeon_" + arte;
      const F = VILA_LAYOUTS[arte].footprint;
      let alvo: { x: number; z: number } | undefined;
      for (let t = 0; t < 14 && !alvo; t++) {
        const q = { x: TEST_ZONE_X + 9000 + k++ * 240, z: TEST_ZONE_Z + 8600 };
        await withArea(dim, "simfei_p", { x: q.x - F, y: 60, z: q.z - F }, { x: q.x + F, y: 70, z: q.z + F }, async () => {
          await wait(10);
          if ([[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]].every(([a, b]) => {
            const t = dim.getTopmostBlock({ x: q.x + a * F, z: q.z + b * F });
            return !!t && !/water|kelp|seagrass|ice/.test(t.typeId) && t.y > 60;
          })) alvo = q;
        });
      }
      const c = alvo ? await forceGenerateStructure(tipo, { ...alvo, y: 80 }) : undefined;
      check(`${arte}: gerou`, !!c);
      if (!c) continue;
      await withArea(dim, "simfei", { x: c.x - 66, y: c.y - 10, z: c.z - 66 }, { x: c.x + 66, y: c.y + 60, z: c.z + 66 }, async () => {
        await wait(60);
        ergueFeixe(dim, arte, c);
        // torre visitada antes da 0.12.12: a base reta tem de ser trocada
        const b0 = feixeEm(arte, c);
        dim.getBlock({ ...b0, y: b0.y + 3 })?.setType(bloco);
        check(`${arte}: base antiga é trocada`, ergueFeixe(dim, arte, c) === 1);
        const { x, y: y0, z } = b0;
        const ids = Array.from({ length: 320 - y0 }, (_, i) => dim.getBlock({ x, y: y0 + i, z })?.typeId ?? "?");
        check(`${arte}: coluna inteira`, ids.every((q, i) => q === (i < ABRE ? `${bloco}_base` : bloco)), `${ids.length} blocos de y ${y0} a 319; ${[...new Set(ids)].join(",")}`);
        check(`${arte}: sai da ponta`, F0.cor ? /snow|prismarine|ice/.test(dim.getBlock({ x, y: y0 - 1, z })?.typeId ?? "") : dim.getBlock({ x, y: y0 - 1, z })?.typeId === "minecraft:end_rod", dim.getBlock({ x, y: y0 - 1, z })?.typeId);
        check(`${arte}: não repete`, ergueFeixe(dim, arte, c) === 0);
      });
    }
  } catch (e) {
    fails++;
    log("ERRO [simfeixes]", String(e), (e as Error)?.stack ?? "");
  }
  (p as unknown as { disconnect(): void }).disconnect();
  log(`===== SIM (feixes) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simfeixes") void run();
});
