/** Pistas nas construções: gera cada tipo, confere se toda pista coube, não duplica e ensina. scriptevent fendas:simpistas */
import { GameMode, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { getData } from "../core/data";
import { log } from "../core/util";
import { PISTAS_MUNDO, ancora, garante, idDiario, le, pistaEm } from "../quests/pistas_mundo";
import { withArea } from "../realm/arquipelago";
import { ESTRUTURAS } from "../world/castles";
import { forceGenerateStructure } from "../world/placement";
import { VILA_LAYOUTS } from "../world/vila_layouts";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simpistas]", n, x));
  const dim = world.getDimension("overworld");
  const p = spawnSimulatedPlayer({ dimension: dim, x: TEST_ZONE_X, y: 200, z: TEST_ZONE_Z }, "Andarilho" + (system.currentTick % 1000), GameMode.Creative) as unknown as Player;
  let k = 0;
  try {
    await wait(20);
    Object.assign(getData(p), { pistas: [], pistasNovas: [] });
    for (const arte of [...new Set(PISTAS_MUNDO.map((q) => q.arte))]) {
      const tipo = Object.entries(ESTRUTURAS).find(([, E]) => E.arte === arte)?.[0] ?? (arte === "abadia" ? "abadia_alagada" : "dungeon_" + arte);
      const F = VILA_LAYOUTS[arte].footprint;
      let alvo: { x: number; z: number } | undefined;
      for (let t = 0; t < 14 && !alvo; t++) {
        const q = { x: TEST_ZONE_X + 9000 + k++ * 240, z: TEST_ZONE_Z + 7400 };
        await withArea(dim, "simpis_p", { x: q.x - F, y: 60, z: q.z - F }, { x: q.x + F, y: 70, z: q.z + F }, async () => {
          await wait(10);
          if ([[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]].every(([a, b]) => {
            const t = dim.getTopmostBlock({ x: q.x + a * F, z: q.z + b * F });
            return !!t && !/water|kelp|seagrass|ice/.test(t.typeId) && t.y > 60;
          })) alvo = q;
        });
      }
      const c = alvo && (await forceGenerateStructure(tipo, { ...alvo, y: 80 }));
      check(`${arte}: gerou`, !!c);
      if (!c) continue;
      await withArea(dim, "simpis", { x: c.x - 66, y: c.y - 40, z: c.z - 66 }, { x: c.x + 66, y: c.y + 40, z: c.z + 66 }, async () => {
        await wait(60);
        for (const q of PISTAS_MUNDO.filter((v) => v.arte === arte)) {
          const pos = garante(dim, q, c);
          const a = ancora(q, c);
          check(`${q.id}: colocada`, !!pos && dim.getBlock(pos)?.typeId === "fendas:" + q.forma, pos ? `${pos.x},${pos.y},${pos.z} sobre ${dim.getBlock(pos)?.below(1)?.typeId}, a ${a ? Math.round(Math.hypot(pos.x - a.x, pos.z - a.z)) : "?"} blocos` : `âncora ${JSON.stringify(a)}`);
          if (!pos) continue;
          const de_novo = garante(dim, q, c);
          check(`${q.id}: não duplica`, JSON.stringify(de_novo) === JSON.stringify(pos) && pistaEm(pos) === q);
          check(`${q.id}: ensina`, le(p, pos) && !!getData(p).pistas?.includes(idDiario(q)));
        }
      });
    }
  } catch (e) {
    fails++;
    log("ERRO [simpistas]", String(e), (e as Error)?.stack ?? "");
  }
  (p as unknown as { disconnect(): void }).disconnect();
  log(`===== SIM (pistas) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simpistas") void run();
});
