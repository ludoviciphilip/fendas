/** Agachar + usar solta; segurar troca entre a técnica própria e a Cinza. scriptevent fendas:simtectroca (SÓ no mundo de teste) */
import { EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { engrave, semRequisito } from "../build/memory";
import { ABILITIES, abilitiesFor, selectedFor } from "../classes/abilities";
import { getRT, maxSt, setClass } from "../combat/state";
import { getData } from "../core/data";
import { log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simtectroca]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 1300, 220, TEST_ZONE_Z + 500];
  let q: Player | undefined;
  try {
    await withArea(dim, "simtroca", { x: X - 8, y: Y - 2, z: Z - 8 }, { x: X + 8, y: Y + 8, z: Z + 8 }, async () => {
      await wait(20);
      for (let x = -8; x <= 8; x++) for (let z = -8; z <= 8; z++) dim.getBlock({ x: X + x, y: Y - 1, z: Z + z })?.setType("minecraft:stone");
      const s = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z + 0.5 }, "Cacador" + (system.currentTick % 1000), GameMode.Survival);
      const p = (q = s as unknown as Player);
      await wait(20);
      setClass(p, "guerreiro");
      semRequisito.add(p.id);
      p.addEffect("resistance", 20000, { amplifier: 4, showParticles: false });
      const r = getRT(p), d = getData(p);
      for (const [arma, cinza] of [["fendas:arco_longo", "leque_flechas"], ["fendas:revolver_engrenagens", "bala_explosiva"], ["fendas:asa_osso", "leque_flechas"], ["fendas:mosquete", ""]] as [string, string][]) {
        const it = new ItemStack(arma, 1);
        if (cinza) engrave(it, cinza, ABILITIES.get(cinza)?.name ?? cinza);
        p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, it);
        const inv = p.getComponent("minecraft:inventory")!.container;
        inv.setItem(9, new ItemStack("minecraft:arrow", 16));
        inv.setItem(10, new ItemStack("fendas:bala_chumbo", 16));
        if (d.abilSel) delete d.abilSel.arma;
        const pronto = async () => {
          s.isSneaking = true;
          await wait(12);
          r.cd.clear();
          Object.assign(r, { st: maxSt(d), exhaustedUntil: 0, livreEm: 0 });
        };
        const toca = async () => {
          s.useItemInSlot(p.selectedSlotIndex);
          await wait(2);
          s.stopUsingItem();
          await wait(4);
        };
        const ids = () => abilitiesFor(p).map((a) => a.id);
        const um = selectedFor(p)?.id ?? "";
        check(`${arma}: lista`, ids().length === (cinza ? 2 : 1) && !!um, ids().join());
        await pronto();
        s.useItemInSlot(p.selectedSlotIndex);
        await wait(2);
        s.stopUsingItem();
        await wait(4);
        check(`${arma}: toque solta a escolhida`, r.cd.has(um) && selectedFor(p)?.id === um, `${um}; em recarga: ${[...r.cd.keys()].join()}`);
        if (cinza) {
          // em todas: tocar de novo com a escolhida em recarga passa para a outra, sem soltá-la
          await wait(70);
          s.isSneaking = true;
          await wait(12);
          r.cd.clear();
          r.cd.set(um, system.currentTick + 100);
          await toca();
          check(`${arma}: tocar na recarga passa para a outra`, selectedFor(p)?.id === cinza && !r.cd.has(cinza), `${selectedFor(p)?.id}; em recarga: ${[...r.cd.keys()].join()}`);
          await wait(8);
          await toca();
          check(`${arma}: o toque seguinte solta a outra`, r.cd.has(cinza), [...r.cd.keys()].join());
          await wait(70);
          await pronto();
          delete d.abilSel!.arma;
        }
        if (cinza && arma !== "fendas:revolver_engrenagens") {
          await pronto();
          s.useItemInSlot(p.selectedSlotIndex);
          await wait(14);
          s.stopUsingItem();
          await wait(4);
          const dois = selectedFor(p)?.id;
          check(`${arma}: segurar troca e não solta`, dois === cinza && !r.cd.size, `${um} > ${dois}; em recarga: ${[...r.cd.keys()].join() || "nada"}`);
          await pronto();
          s.useItemInSlot(p.selectedSlotIndex);
          await wait(2);
          s.stopUsingItem();
          await wait(4);
          check(`${arma}: depois da troca, a Cinza sai`, r.cd.has(cinza), [...r.cd.keys()].join());
        }
        s.isSneaking = false;
        await wait(70);
      }
    });
  } catch (e) {
    fails++;
    log("ERRO [simtectroca]", String(e), (e as Error).stack ?? "");
  }
  try {
    if (q) semRequisito.delete(q.id);
    (q as unknown as { disconnect(): void })?.disconnect();
  } catch {}
  log(`===== SIM (tectroca) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simtectroca") void run();
});
