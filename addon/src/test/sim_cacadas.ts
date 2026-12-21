/**
 * v0.11.12: TODAS as missões de caça, em vilas reais, matando os alvos de verdade (sem chamar o killHook na mão).
 * Disparo: scriptevent fendas:simcacadas
 */
import { GameMode, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { distXZ, log } from "../core/util";
import { getData, markDirty } from "../core/data";
import { CHAINS, activeChainLines, chainSpawnTag, chainState, startChain } from "../quests/chains";
import { RACE_CHAIN_ORDER } from "../quests/side_quests";
import { ensureNearest } from "../world/placement";
import { allVillages } from "../world/villages";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));

export async function runSimCacadas() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simcacadas]", n, x ? "— " + x : ""));
  log("===== SIM (cacadas) =====");
  const ow = world.getDimension("overworld");
  const p = spawnSimulatedPlayer({ dimension: ow, x: TEST_ZONE_X + 28000, y: 200, z: TEST_ZONE_Z }, "Cacador" + (system.currentTick % 1000), GameMode.Creative) as unknown as Player;
  try {
    await wait(60);
    for (const [race, order] of Object.entries(RACE_CHAIN_ORDER)) {
      const c = await ensureNearest("vila_" + race, p.location);
      check(`vila ${race} encontrada`, !!c);
      if (!c) continue;
      p.teleport({ x: c.x + 0.5, y: c.y + 12, z: c.z + 0.5 }, { dimension: ow });
const tam = world.tickingAreaManager; // jogador simulado não carrega chunks longe dele
      if (tam.hasTickingArea("simcaca")) tam.removeTickingArea("simcaca");
      await Promise.race([tam.createTickingArea("simcaca", { dimension: ow, from: { x: c.x - 72, y: 0, z: c.z - 72 }, to: { x: c.x + 72, y: 100, z: c.z + 72 } }), wait(600)]);
      const cantos = [[-60, -60], [60, -60], [-60, 60], [60, 60]].filter(([dx, dz]) => ow.isChunkLoaded({ x: c.x + dx, y: c.y, z: c.z + dz })).length;
      log("[simcacadas]", race, "cantos carregados", cantos, "/ 4");
      if (race === "mudapele") {
        await wait(60);
        const vil = allVillages().find((q) => q.raceId === race && distXZ(q.center, c) < 5);
        const presos = (vil?.posts ?? []).filter((q) => [[1, 0], [-1, 0], [0, 1], [0, -1]].some(([dx, dz]) => ow.getBlock({ x: q.pos.x + dx, y: q.pos.y, z: q.pos.z + dz })?.typeId === "minecraft:campfire"));
        check("mudapele: nenhuma fogueira na porta", !!vil && presos.length === 0, `${vil?.posts.length} postos`);
      }
      for (const id of order) {
        const def = CHAINS.get(id)!;
        const idx = def.steps.findIndex((s) => s.type === "kill");
        if (idx < 0) continue;
        const need = def.steps[idx].need ?? 1;
        startChain(p, id, c);
        const s = chainState(p, id)!;
        s.step = idx;
        s.have = 0;
        markDirty(p);
        let killed = 0;
        let dmin = 999;
        let dy = 0;
        const t0 = system.currentTick;
        while (s.step === idx && !s.done && system.currentTick - t0 < 900) {
          await wait(20);
          for (const e of ow.getEntities({ tags: [chainSpawnTag(id)] })) {
            dmin = Math.min(dmin, distXZ(e.location, c));
            dy = Math.max(dy, Math.abs(e.location.y - c.y));
            e.applyDamage(100000, { damagingEntity: p as never, cause: "entityAttack" as never });
            killed++;
          }
        }
        check(`${id}: caçada termina`, s.step > idx || s.done, `${killed} golpes, need ${need}, ${Math.round((system.currentTick - t0) / 20)} s, alvo a ${Math.round(dmin)} do centro, desnível ${Math.round(dy)}`);
        await wait(10);
        check(`${id}: sem alvos sobrando`, ow.getEntities({ tags: [chainSpawnTag(id)] }).length === 0);
        s.done = true;
      }
    }
    log("[simcacadas] diário", activeChainLines(p).length);
  } catch (e) {
    fails++;
    log("ERRO NA SIM (cacadas):", String(e), (e as Error)?.stack ?? "");
  }
  try {
    if (world.tickingAreaManager.hasTickingArea("simcaca")) world.tickingAreaManager.removeTickingArea("simcaca");
    getData(p).chains = {};
    (p as unknown as { disconnect(): void }).disconnect();
  } catch {}
  log(`===== SIM (cacadas) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simcacadas") void runSimCacadas();
});
