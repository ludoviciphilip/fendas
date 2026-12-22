/** Reconstrói uma vila da zona de teste (nunca a de jogador). scriptevent fendas:simrefaz [raca] */
import { GameMode, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { neblinaDe } from "../world/atmosfera";
import { log } from "../core/util";
import { allVillages, rebuildVillage } from "../world/villages";
import { localToVila } from "../world/estruturas";
import { VILA_LAYOUTS } from "../world/vila_layouts";
import { withArea } from "../realm/arquipelago";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));

async function run(raca: string) {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simrefaz]", n, x ? "— " + x : ""));
  log("===== SIM (refaz) =====");
  const dim = world.getDimension("overworld");
  const v = allVillages().find((q) => q.raceId === raca && q.center.x > 50000 && !q.id.includes(":force:"));
  check("vila de teste encontrada", !!v, v?.id);
  if (v) {
    const c = v.center;
    const box = [{ x: c.x - 45, y: c.y, z: c.z - 45 }, { x: c.x + 45, y: c.y + 30, z: c.z + 45 }] as const;
    const mark = { x: Math.round(c.x) + 9, y: Math.round(c.y) + 12, z: Math.round(c.z) + 9 };
    await withArea(dim, "simrefaz", box[0], box[1], async () => void dim.setBlockType(mark, "minecraft:diamond_block"));
    const t0 = system.currentTick;
    check("reconstrução terminou", await rebuildVillage(v.id), `${Math.round((system.currentTick - t0) / 20)} s`);
    await withArea(dim, "simrefaz", box[0], box[1], async () => {
      await wait(80);
      check("bloco antigo sumiu", dim.getBlock(mark)?.typeId !== "minecraft:diamond_block", dim.getBlock(mark)?.typeId);
      const now = allVillages().filter((q) => q.id === v.id);
      check("um registro só", now.length === 1);
      const npcs = dim.getEntities({ tags: ["vila:" + v.id] });
      check("um NPC por posto", npcs.length === now[0]?.posts.length, `${npcs.length}/${now[0]?.posts.length}`);
      check("NPCs no nível do chão", now[0]?.posts.every((q) => Math.abs(q.pos.y - Math.round(c.y)) <= 1), now[0]?.posts.map((q) => q.pos.y - c.y).join(","));
      if (raca in VILA_LAYOUTS) {
        const L = VILA_LAYOUTS[raca];
        const X = Math.round(c.x - 0.5), Z = Math.round(c.z - 0.5), Y = Math.round(c.y) - 1;
        let cheios = 0;
        const com = L.places.filter((q) => q.chest);
        for (const q of com) {
          const o = localToVila(q, q.chest![0], q.chest![2]);
          const inv = dim.getBlock({ x: X + o.dx, y: Y + q.chest![1], z: Z + o.dz })?.getComponent("minecraft:inventory")?.container;
          if (inv && inv.emptySlotsCount < inv.size) cheios++;
        }
        check("baús no lugar e com itens", cheios === com.length, `${cheios}/${com.length}`);
        const livres = L.places.filter((q) => q.role).filter((q) => [0, -1, -2].every((lz) => [1, 2].every((y) => {
          const o = localToVila(q, Math.floor(q.size[0] / 2), lz);
          const b = dim.getBlock({ x: X + o.dx, y: Y + y, z: Z + o.dz });
          return !b || b.isAir || /carpet|grass$|fern|mushroom|bush/.test(b.typeId);
        })));
        let luzes = 0;
        for (let dx = -14; dx <= 14; dx++) for (let dz = -14; dz <= 14; dz++) for (let y = 2; y < 17; y++) if (dim.getBlock({ x: X + dx, y: Y + y, z: Z + dz })?.typeId.startsWith("fendas:luz_")) luzes++;
        check("luzes coloridas acesas", luzes >= 2, String(luzes));
        const bot = spawnSimulatedPlayer({ dimension: dim, x: c.x, y: c.y + 30, z: c.z - 30 }, "Andarilho" + (system.currentTick % 1000), GameMode.Creative) as unknown as Player;
        await wait(40);
        check("neblina da vila aplicada", neblinaDe(bot) === raca, String(neblinaDe(bot)));
        let cmd = "";
        try {
          cmd = String(bot.runCommand(`fog @s push fendas:vila_${raca} teste`).successCount);
          bot.runCommand("fog @s remove teste");
        } catch (e) {
          cmd = String(e);
        }
        check("comando de neblina aceito", cmd === "1", cmd);
        bot.teleport({ x: c.x + 90, y: c.y + 30, z: c.z });
        await wait(30);
        check("neblina sai ao deixar a vila", neblinaDe(bot) === "", String(neblinaDe(bot)));
        (bot as unknown as { disconnect(): void }).disconnect();
        check("entradas livres", livres.length === L.places.filter((q) => q.role).length, L.places.filter((q) => q.role && !livres.includes(q)).map((q) => q.id).join(","));
      }
      const it = dim.getEntities({ type: "minecraft:item", location: c, maxDistance: VILA_LAYOUTS[raca]?.footprint ?? 36 });
      check("sem itens caídos", it.length === 0, it.slice(0, 6).map((e) => (e.getComponent("minecraft:item") as { itemStack?: { typeId: string } } | undefined)?.itemStack?.typeId + "@" + Math.round(Math.hypot(e.location.x - c.x, e.location.z - c.z))).join(","));
    });
  }
  log(`===== SIM (refaz) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simrefaz") run(ev.message || "mudapele").catch((e) => log("===== SIM (refaz) FALHOU", String(e)));
});
