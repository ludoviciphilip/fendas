/** Descanso e comida: a vida toda volta, também acima de 20. scriptevent fendas:simsustento */
import { ORIGIN_KIT, originKit } from "../build/memory";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { applyVigor, getRT } from "../combat/state";
import { getData } from "../core/data";
import { comeu, nutricao, sustentoTeste } from "../core/sustento";
import { health, log } from "../core/util";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x: unknown = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simsustento]", n, String(x)));
  const dim = world.getDimension("overworld"), X = TEST_ZONE_X + 1700, Y = 200, Z = TEST_ZONE_Z;
  dim.runCommand(`tickingarea add circle ${X} ${Y} ${Z} 2 simsust true`);
  await wait(60);
  dim.runCommand(`fill ${X - 4} ${Y - 1} ${Z - 4} ${X + 4} ${Y - 1} ${Z + 4} stone`);
  const p = spawnSimulatedPlayer({ dimension: dim, x: X, y: Y, z: Z }, "Cacador77", GameMode.Survival) as unknown as Player;
  try {
    await wait(40);
    // pelo Vigor, e não por efeito solto: o mod recalcula o bônus e tiraria o efeito
    getData(p).cls = "assassino"; // sem origem a vida é sempre 20, e o Vigor não conta
    getData(p).bonus.vig = 18;
    getRT(p).vigorApplied = -1;
    applyVigor(p);
    await wait(20);
    const h = () => health(p)!, fome = p.getComponent("minecraft:player.hunger")!, sat = p.getComponent("minecraft:player.saturation")!;
    const M = h().effectiveMax;
    const pct = (v: number) => (100 * v) / M;
    check("boneco com mais de 50 de vida", M > 50, M);
    check("regeneração do jogo desligada", !world.gameRules.naturalRegeneration);
    check("inventário mantido ao morrer", world.gameRules.keepInventory);
    for (const [c, ids] of Object.entries(ORIGIN_KIT)) {
      const k = originKit(c);
      check(`kit ${c}: tudo existe e cabe na tela`, k.length === ids.length && ids.length <= 4, k.map((i) => `${i.typeId} x${i.amount}`).join(", "));
    }
    const mede = async (vida: number, f: number, luta: boolean, t: number, come = 0) => {
      sustentoTeste.zera(p);
      h().setCurrentValue(vida);
      fome.setCurrentValue(f);
      sat.setCurrentValue(0);
      getRT(p).lastCombat = luta ? system.currentTick : -9999;
      if (come) comeu(p, come);
      for (let i = 0; i < t; i += 10) {
        if (luta) getRT(p).lastCombat = system.currentTick;
        await wait(10);
      }
      return h().currentValue - vida;
    };
    const so = await mede(24, 13, false, 200);
    check("com pouca comida na barra, nada volta sozinho", Math.abs(so) < 1, so.toFixed(1));
    const desc = await mede(24, 20, false, 200);
    check("descanso cura uns 40% em 10 s, acima de 20 de vida", pct(desc) > 34 && pct(desc) < 45, `${desc.toFixed(1)} de ${M}, fome ${fome.currentValue}`);
    const tudo = await mede(2, 20, false, 700);
    check("descanso enche a vida toda", h().currentValue === M, `${tudo.toFixed(1)}, fome ${fome.currentValue}`);
    const luta = await mede(24, 20, true, 200);
    check("em combate não há descanso", luta < 3, luta.toFixed(1));
    const carne = await mede(24, 13, false, 140, 8);
    check("carne cura uns 40% da vida", pct(carne) > 37 && pct(carne) < 43, carne.toFixed(1));
    const carneLuta = await mede(24, 13, true, 140, 8);
    check("carne em combate rende a metade", pct(carneLuta) > 17 && pct(carneLuta) < 23, carneLuta.toFixed(1));
    const n = ["bread", "cooked_beef", "golden_carrot", "apple"].map((i) => nutricao(new ItemStack(`minecraft:${i}`, 1)));
    check("cada comida tem seu valor", n.every((v) => v > 0), n.join("/"));
    sustentoTeste.zera(p);
    getRT(p).lastCombat = -9999; // a medida anterior era em combate e valia por mais 8 s
    h().setCurrentValue(10);
    fome.setCurrentValue(10);
    const pao = new ItemStack("minecraft:cooked_beef", 2);
    p.getComponent("minecraft:inventory")!.container!.setItem(0, pao);
    p.selectedSlotIndex = 0;
    await wait(5);
    (p as unknown as { useItemInSlot(n: number): boolean }).useItemInSlot(0);
    await wait(190);
    check("comer de verdade dispara a cura", h().currentValue > 28, `${h().currentValue.toFixed(1)}, fome ${fome.currentValue}`);
    const d = getData(p);
    d.bonus.vig = 18;
    getRT(p).vigorApplied = -1;
    applyVigor(p);
    await wait(10);
    const max = h().effectiveMax;
    h().setCurrentValue(max);
    getRT(p).vigorApplied = -1;
    applyVigor(p);
    await wait(10);
    check("reaplicar o Vigor não custa vida", max > 40 && h().currentValue === max, `${h().currentValue} de ${max}`);
    const eventos: string[] = [];
    const ouve = world.afterEvents.playerSpawn.subscribe((ev) => void (ev.player.name === p.name && eventos.push(`spawn inicial=${ev.initialSpawn}`)));
    const ouve2 = world.afterEvents.entityHurt.subscribe((ev) => void (ev.hurtEntity.id === p.id && eventos.push(`dano ${ev.damage.toFixed(1)} ${ev.damageSource.cause}`)));
    p.kill();
    await wait(40);
    check("o /kill mata mesmo com Vigor alto", (health(p)?.currentValue ?? 0) <= 0, eventos.join(", "));
    eventos.push("| renasce");
    (p as unknown as { respawn(): boolean }).respawn();
    for (let k = 0; k < 10; k++) {
      await wait(4);
      eventos.push(`${h()?.currentValue.toFixed(1)}/${h()?.effectiveMax} y${p.location.y.toFixed(0)}`);
    }
    world.afterEvents.playerSpawn.unsubscribe(ouve);
    world.afterEvents.entityHurt.unsubscribe(ouve2);
    log("[simsustento] renascer:", eventos.join(", "));
    check("renascer com a vida cheia", h().effectiveMax === max && h().currentValue === max, `${h().currentValue} de ${h().effectiveMax}`);
  } catch (e) {
    fails++;
    log("ERRO [simsustento]", String(e), (e as Error)?.stack ?? "");
  }
  try {
    dim.runCommand("tickingarea remove simsust");
  } catch {}
  (p as unknown as { disconnect(): void }).disconnect();
  log(`===== SIM (sustento) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simsustento") void run();
});

