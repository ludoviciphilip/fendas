/**
 * v0.11.10: geração NATURAL do Mundo Vivo, pelo mesmo caminho de um jogador de verdade (sem forceGenerate).
 * Existe porque os outros testes forçavam a construção e não viram que nada nascia sozinho.
 * Disparo: scriptevent fendas:simnatural
 */
import { GameMode, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { isOverworld, log } from "../core/util";
import { nearbySites, structureSites } from "../world/placement";
import { allVillages } from "../world/villages";
import { irParaLocal } from "../main";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));

export async function runSimNatural() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simnatural]", n, x ? "— " + x : ""));
  log("===== SIM (natural) =====");
  const ow = world.getDimension("overworld");
  const bx = TEST_ZONE_X + 20000 + Math.floor(Math.random() * 20000);
  const bz = TEST_ZONE_Z;
  const p = spawnSimulatedPlayer({ dimension: ow, x: bx, y: 200, z: bz }, "Andarilho" + (system.currentTick % 1000), GameMode.Creative) as unknown as Player;
  try {
    await wait(40);
    check("dimensão reconhecida como Overworld", isOverworld(p.dimension), p.dimension.id);
    await wait(80);
    check("candidatos registrados só de estar no mundo", structureSites().some((s) => Math.abs(s.cx - bx) < 4000), `${structureSites().length} registros`);
    const targets = nearbySites({ x: bx, y: 0, z: bz }, { group: "vila", regions: 1 }).filter((t) => t.status === "pending").slice(0, 3);
    /** a região foi examinada e o terreno não serve: não é falha da geração */
    const recusada = (t: { cx: number; cz: number }) => !nearbySites({ x: t.cx, y: 0, z: t.cz }, { group: "vila", regions: 1 }).some((s) => Math.hypot(s.cx - t.cx, s.cz - t.cz) < 420);
    let ok = 0, recusadas = 0;
    for (const t of targets) {
      const n0 = allVillages().length;
      const t0 = system.currentTick;
      p.teleport({ x: t.cx - 240, y: 180, z: t.cz }, { dimension: ow }); // chega perto, sem passar por cima
      while (system.currentTick - t0 < 2400 && allVillages().length === n0 && !recusada(t)) await wait(20);
      const v = allVillages()[n0];
      if (v) {
        ok++;
        p.teleport({ x: v.center.x, y: v.center.y + 25, z: v.center.z }, { dimension: ow });
        const area = "simnat_vila";
        const tam = world.tickingAreaManager;
        if (tam.hasTickingArea(area)) tam.removeTickingArea(area);
        await Promise.race([tam.createTickingArea(area, { dimension: ow, from: { x: v.center.x - 40, y: 0, z: v.center.z - 40 }, to: { x: v.center.x + 40, y: 100, z: v.center.z + 40 } }), wait(400)]);
        const count = () => { try { return ow.getEntities({ type: "fendas:npc", tags: ["vila:" + v.id] }); } catch { return []; } };
        for (let i = 0; i < 20 && count().length < v.posts.length; i++) await wait(20);
        const npcs = count();
        // folhas naturais (sem persistent_bit) sobrando no ar dentro da vila
        let folhas = 0;
        for (let dx = -26; dx <= 26; dx += 2)
          for (let dz = -26; dz <= 26; dz += 2)
            for (let y = 4; y < 32; y += 2) {
              const b = ow.getBlock({ x: v.center.x + dx, y: v.center.y + y, z: v.center.z + dz });
              if (b?.typeId.endsWith("leaves") && b.permutation.getState("persistent_bit") === false) folhas++;
            }
        check(`vila ${v.raceId}: sem copa natural flutuando`, folhas === 0, String(folhas));
        const roof = v.posts.filter((q) => {
          const y = Math.round(q.pos.y);
          for (let k = 2; k < 14; k++) if (!(ow.getBlock({ x: q.pos.x, y: y + k, z: q.pos.z })?.isAir ?? true)) return false; // tem teto em cima
          return y - v.center.y > 3;
        });
        check(`vila ${v.raceId}: ninguém no telhado`, roof.length === 0, roof.map((q) => q.role + "@" + Math.round(q.pos.y - v.center.y)).join(","));
        log("[simnatural] postos", v.posts.map((q) => `${q.role}@${Math.round(q.pos.y - v.center.y)} carregado=${ow.isChunkLoaded(q.pos)}`).join(" "), "| jogador", Math.round(p.location.x), Math.round(p.location.y), Math.round(p.location.z), "| npcs perto", ow.getEntities({ type: "fendas:npc", location: v.center, maxDistance: 60 }).length);
        check(`vila ${v.raceId} nasceu ao chegar a 240 blocos`, npcs.length > 0, `${Math.round((system.currentTick - t0) / 20)} s, ${npcs.length} NPCs, dist. do ponto ${Math.round(Math.hypot(v.center.x - t.cx, v.center.z - t.cz))}`);
      } else if (recusada(t)) recusadas++, log("[simnatural] terreno recusado (mar, por exemplo) em", t.cx, t.cz);
      else log("[simnatural] sem vila em", t.cx, t.cz, "bioma", (() => { try { return ow.getBiome({ x: t.cx - 240, y: 64, z: t.cz }).id; } catch { return "?"; } })());
    }
    check("ao menos 2 de 3 regiões geram vila", ok >= Math.min(2, targets.length - recusadas), `${ok}/${targets.length}, ${recusadas} recusada(s) pelo terreno`);
    const c0 = { ...p.location };
    await irParaLocal(p, "vila_shadar");
    await wait(20);
    check("irpara vila_shadar leva até uma vila Shadar", allVillages().some((v) => v.raceId === "shadar" && Math.hypot(v.center.x - p.location.x, v.center.z - p.location.z) < 10), `andou ${Math.round(Math.hypot(p.location.x - c0.x, p.location.z - c0.z))}`);
    const by: Record<string, number> = {};
    for (const s of structureSites()) by[`${s.type.split("_")[0]}:${s.status}`] = (by[`${s.type.split("_")[0]}:${s.status}`] ?? 0) + 1;
    log("[simnatural] registros", by);
  } catch (e) {
    fails++;
    log("ERRO NA SIM (natural):", String(e), (e as Error)?.stack ?? "");
  }
  try {
    (p as unknown as { disconnect(): void }).disconnect();
  } catch {}
  log(`===== SIM (natural) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simnatural") void runSimNatural();
});
