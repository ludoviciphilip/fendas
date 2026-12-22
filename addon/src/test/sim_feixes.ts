/** Feixes de luz: gera as três construções e confere se cada feixe passa pelo ar. scriptevent fendas:simfeixes */
import { GameMode, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { FEIXES, feixes, pedacosDe } from "../world/atmosfera";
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
  const hora = world.getTimeOfDay();
  let k = 0;
  try {
    await wait(20);
    for (const [arte, L] of Object.entries(FEIXES)) {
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
        L.forEach((f, i) => {
          const bate: string[] = [];
          for (const q of pedacosDe(f, c))
            for (let s = -q.meio; s < q.meio; s++) {
              const pos = { x: q.loc.x + q.dir.x * s, y: q.loc.y + q.dir.y * s, z: q.loc.z + q.dir.z * s };
              const b = pos.y < 318 ? dim.getBlock(pos) : undefined;
              if (b && !b.isAir && !/leaves|vine|luz_|light_block|end_rod/.test(b.typeId)) bate.push(`${b.typeId.replace("minecraft:", "")}@${Math.round(pos.x - c.x)},${Math.round(pos.y - c.y + 1)},${Math.round(pos.z - c.z)}`);
            }
          check(`${arte} ${i}: passa pelo ar`, bate.length === 0, bate.join(" "));
        });
        const manda = async (t: number, d = 0) => {
          world.setTimeOfDay(t);
          p.teleport({ x: c.x + d, y: c.y + 60, z: c.z }, { dimension: dim });
          await wait(10);
          return feixes(p, [{ raceId: arte, center: c }]);
        };
        const dia = await manda(6000), noite = await manda(18000), longe = await manda(18000, L[0].longe + 30);
        const q = L[0].quando;
        check(`${arte}: horário e distância`, dia > 0 === (q !== "noite") && noite > 0 === (q !== "dia") && longe === 0, `dia ${dia}, noite ${noite}, longe ${longe}`);
      });
    }
  } catch (e) {
    fails++;
    log("ERRO [simfeixes]", String(e), (e as Error)?.stack ?? "");
  }
  world.setTimeOfDay(hora);
  (p as unknown as { disconnect(): void }).disconnect();
  log(`===== SIM (feixes) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simfeixes") void run();
});
