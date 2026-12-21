/** Reconstrói uma vila da zona de teste (nunca a de jogador). scriptevent fendas:simrefaz [raca] */
import { system, world } from "@minecraft/server";
import { log } from "../core/util";
import { allVillages, rebuildVillage } from "../world/villages";
import { withArea } from "../realm/arquipelago";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));

async function run(raca: string) {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simrefaz]", n, x ? "— " + x : ""));
  log("===== SIM (refaz) =====");
  const dim = world.getDimension("overworld");
  const v = allVillages().find((q) => q.raceId === raca && q.center.x > 50000);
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
      const it = dim.getEntities({ type: "minecraft:item", location: c, maxDistance: 45 });
      check("sem itens caídos", it.length === 0, it.slice(0, 6).map((e) => (e.getComponent("minecraft:item") as { itemStack?: { typeId: string } } | undefined)?.itemStack?.typeId + "@" + Math.round(Math.hypot(e.location.x - c.x, e.location.z - c.z))).join(","));
    });
  }
  log(`===== SIM (refaz) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simrefaz") run(ev.message || "mudapele").catch((e) => log("===== SIM (refaz) FALHOU", String(e)));
});
