/** Pergaminhos: baú de vila sempre com habilidade, e o em branco funciona. Disparo: scriptevent fendas:simpergaminho */
import { GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { SKILLS, learn, scrollSkill } from "../build/memory";
import { habilidadeDoPergaminho } from "../build/pergaminho";
import { getData } from "../core/data";
import { log } from "../core/util";
import { onItemUse } from "../main";
import { RACE_SCHOOL, testaBauDoMestre } from "../world/villages";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simpergaminho]", n, x));
  const dim = world.getDimension("overworld");
  const p = spawnSimulatedPlayer({ dimension: dim, x: TEST_ZONE_X, y: 200, z: TEST_ZONE_Z }, "Andarilho" + (system.currentTick % 1000), GameMode.Creative) as unknown as Player;
  const pos = { x: TEST_ZONE_X + 2, y: 200, z: TEST_ZONE_Z };
  try {
    await new Promise<void>((r) => system.runTimeout(() => r(), 60));
    for (const raca of Object.keys(RACE_SCHOOL)) {
      const maus: string[] = [];
      const vistas = new Set<string>();
      for (let i = 0; i < 20; i++) {
        const its = testaBauDoMestre(dim, pos, raca, i).filter((x) => x.typeId === "fendas:pergaminho");
        const id = scrollSkill(its[0]);
        if (its.length !== 1 || !id || SKILLS[id]?.school !== RACE_SCHOOL[raca]) maus.push(`${i}: ${its.length} ${id}`);
        else vistas.add(id);
      }
      check(`baú do mestre ${raca}`, !maus.length, maus.join(" | ") || [...vistas].join(", "));
    }
    const inv = p.getComponent("minecraft:inventory")!.container!;
    const antes = [...(getData(p).learned ?? [])];
    p.selectedSlotIndex = 0;
    inv.setItem(0, new ItemStack("fendas:pergaminho", 1));
    onItemUse(p, "fendas:pergaminho");
    const novas = getData(p).learned!.filter((x) => !antes.includes(x));
    check("em branco ensina uma e some da mão", novas.length === 1 && !inv.getItem(0), novas.join());
    for (const s of Object.keys(SKILLS)) learn(p, s);
    inv.setItem(0, new ItemStack("fendas:pergaminho", 1));
    onItemUse(p, "fendas:pergaminho");
    check("sabendo tudo, não gasta", !!inv.getItem(0) && !habilidadeDoPergaminho(p, inv.getItem(0)));
  } catch (e) {
    fails++;
    log("ERRO [simpergaminho]", String(e));
  }
  try {
    dim.setBlockType(pos, "minecraft:air");
  } catch {}
  (p as unknown as { disconnect(): void }).disconnect();
  log(`===== SIM (pergaminho) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simpergaminho") void run();
});
