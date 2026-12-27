/** Pergaminhos: baú de vila sempre com habilidade, e o em branco funciona. Disparo: scriptevent fendas:simpergaminho */
import { GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { SKILLS, learn, scrollSkill } from "../build/memory";
import { habilidadeDoPergaminho } from "../build/pergaminho";
import { getData } from "../core/data";
import { log } from "../core/util";
import { CONQUISTA, sorteaveis } from "../build/fontes";
import { onItemUse } from "../main";
import { RACE_SCHOOL, testaBauDoMestre } from "../world/villages";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simpergaminho]", n, x));
  const dim = world.getDimension("overworld");
  const p = spawnSimulatedPlayer({ dimension: dim, x: TEST_ZONE_X, y: 200, z: TEST_ZONE_Z }, "Andarilho" + (system.currentTick % 1000), GameMode.Creative) as unknown as Player;
  const pos = { x: TEST_ZONE_X + 2, y: 200, z: TEST_ZONE_Z };
  const chave = CONQUISTA.ligada;
  try {
    await new Promise<void>((r) => system.runTimeout(() => r(), 60));
    for (const [ligada, raca] of [false, true].flatMap((l) => Object.keys(RACE_SCHOOL).map((r) => [l, r] as const))) {
      CONQUISTA.ligada = ligada;
      const maus: string[] = [];
      const vistas = new Set<string>();
      for (let i = 0; i < 20; i++) {
        const its = testaBauDoMestre(dim, pos, raca, i).filter((x) => x.typeId === "fendas:pergaminho");
        const id = scrollSkill(its[0]);
        if (its.length !== 1 || !id || SKILLS[id]?.school !== RACE_SCHOOL[raca] || (ligada && !sorteaveis("pergaminho").includes(id))) maus.push(`${i}: ${its.length} ${id}`);
        else vistas.add(id);
      }
      check(`baú do mestre ${raca}, chave ${ligada ? "ligada" : "desligada"}`, !maus.length, maus.join(" | ") || [...vistas].join(", "));
    }
    CONQUISTA.ligada = chave;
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
  CONQUISTA.ligada = chave;
  try {
    dim.setBlockType(pos, "minecraft:air");
  } catch {}
  (p as unknown as { disconnect(): void }).disconnect();
  log(`===== SIM (pergaminho) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simpergaminho") void run();
});
