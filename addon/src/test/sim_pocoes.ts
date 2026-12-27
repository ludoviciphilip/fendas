/** Poções: porcentagem com Vigor alto, intervalo, vida cheia, beber de verdade e receitas num fabricador. scriptevent fendas:simpocoes */
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { applyVigor, exhaust, exhausted, getRT, maxMp, maxSt } from "../combat/state";
import { getData } from "../core/data";
import { health, log, now } from "../core/util";
import { INTERVALO, POCOES, pocoesTeste, recusa } from "../magia/pocoes";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x: unknown = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simpocoes]", n, String(x)));
  const dim = world.getDimension("overworld"), X = TEST_ZONE_X + 1900, Y = 200, Z = TEST_ZONE_Z;
  dim.runCommand(`tickingarea add circle ${X} ${Y} ${Z} 2 simpoc true`);
  await wait(60);
  dim.runCommand(`fill ${X - 4} ${Y - 1} ${Z - 4} ${X + 4} ${Y - 1} ${Z + 4} stone`);
  const p = spawnSimulatedPlayer({ dimension: dim, x: X, y: Y, z: Z }, "Cacador" + (now() % 1000), GameMode.Survival) as unknown as Player;
  try {
    await wait(40);
    getData(p).cls = "assassino"; // sem origem a vida é sempre 20, e o Vigor não conta
    getData(p).bonus.vig = 18;
    getRT(p).vigorApplied = -1;
    applyVigor(p);
    await wait(20);
    const h = () => health(p)!, fome = p.getComponent("minecraft:player.hunger")!, inv = p.getComponent("minecraft:inventory")!.container!;
    const M = h().effectiveMax;
    check("boneco com mais de 50 de vida", M > 50, M);
    const tem = () => inv.getItem(0)?.amount ?? 0;
    /** bebe de verdade, segurando o item até o fim; a fome baixa impede o descanso de curar junto */
    const bebe = async (id: string, novo = true) => {
      if (novo) inv.setItem(0, new ItemStack(id, 3));
      p.selectedSlotIndex = 0;
      fome.setCurrentValue(10);
      await wait(5);
      (p as unknown as { useItemInSlot(n: number): boolean }).useItemInSlot(0);
      await wait(40);
      (p as unknown as { stopUsingItem?: () => void }).stopUsingItem?.();
      await wait(3);
    };
    for (const [id, q] of Object.entries(POCOES).filter(([, q]) => q.tipo === "cura")) {
      pocoesTeste.zera(p);
      h().setCurrentValue(4);
      await bebe(id);
      const pct = (100 * (h().currentValue - 4)) / M;
      check(`${id}: cura ${q.parte * 100} por cento da vida total`, Math.abs(pct - q.parte * 100) < 3 && tem() === 2, `${pct.toFixed(1)}, sobraram ${tem()}`);
    }
    // intervalo: a última cura acabou de ser bebida
    h().setCurrentValue(4);
    check("o intervalo está contando", pocoesTeste.espera(p, "cura") > (INTERVALO.cura - 5) * 20, pocoesTeste.espera(p, "cura"));
    await bebe("fendas:pocao_cura_1");
    check("dentro do intervalo não cura nem gasta", h().currentValue < 6 && tem() === 3, `${h().currentValue.toFixed(1)}, ${tem()}`);
    check("e a recusa explica", recusa(p, "fendas:pocao_cura_2").includes("Espere"), recusa(p, "fendas:pocao_cura_2"));
    pocoesTeste.zera(p);
    h().setCurrentValue(M);
    await bebe("fendas:pocao_cura_2");
    check("com a vida cheia não gasta", tem() === 3 && pocoesTeste.espera(p, "cura") <= 0, `${tem()}`);
    const r = getRT(p), d = getData(p);
    pocoesTeste.zera(p);
    r.mp = 0;
    r.lastCombat = system.currentTick;
    await bebe("fendas:pocao_mana");
    check("mana volta pela metade (mais o que se recupera sozinho)", r.mp >= maxMp(d) * 0.5 && r.mp < maxMp(d) * 0.7 && tem() === 2, `${r.mp.toFixed(1)} de ${maxMp(d)}`);
    pocoesTeste.zera(p);
    exhaust(p);
    await wait(5);
    await bebe("fendas:pocao_folego");
    check("fôlego volta e tira da pausa", r.st >= maxSt(d) * 0.7 && !exhausted(p) && tem() === 2, `${r.st.toFixed(1)} de ${maxSt(d)}`);
    // receitas: o fabricador é a bancada que o script consegue operar
    const c = { x: X + 2, y: Y, z: Z + 2 };
    for (const [id, q] of Object.entries(POCOES)) {
      dim.runCommand(`kill @e[type=item,x=${X},y=${Y},z=${Z},r=10]`);
      dim.setBlockType(c, "minecraft:air");
      dim.setBlockType({ ...c, x: c.x + 1 }, "minecraft:air");
      dim.setBlockType(c, "minecraft:crafter");
      await wait(2);
      // o script não enxerga a caixa do fabricador: vai por comando
      q.receita.forEach((i, k) => dim.runCommand(`replaceitem block ${c.x} ${c.y} ${c.z} slot.container ${k} ${i} 1`));
      await wait(2);
      dim.setBlockType({ ...c, x: c.x + 1 }, "minecraft:redstone_block");
      await wait(20);
      const saiu = dim.getEntities({ type: "minecraft:item", location: c, maxDistance: 6 }).map((e) => e.getComponent("minecraft:item")!.itemStack.typeId);
      check(`${id}: a receita existe`, saiu.includes(id), saiu.join(",") || "nada saiu");
    }
    dim.setBlockType(c, "minecraft:air");
    dim.setBlockType({ ...c, x: c.x + 1 }, "minecraft:air");
    dim.runCommand(`kill @e[type=item,x=${X},y=${Y},z=${Z},r=10]`);
  } catch (e) {
    fails++;
    log("ERRO [simpocoes]", String(e), (e as Error)?.stack ?? "");
  }
  try {
    dim.runCommand("tickingarea remove simpoc");
  } catch (e) {
    log("[simpocoes] área", String(e));
  }
  (p as unknown as { disconnect(): void }).disconnect();
  log(`===== SIM (poções) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simpocoes") void run();
});
