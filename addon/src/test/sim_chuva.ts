/** Chuva de Flechas (0.16.3): dano num alvo sozinho, por sorteio (como era) e com as duas flechas certas. scriptevent fendas:simchuva */
import { EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { castSelected } from "../classes/abilities";
import { CHUVA } from "../classes/cinzas";
import { engrave } from "../build/memory";
import { getRT, maxSt, setClass } from "../combat/state";
import { getData } from "../core/data";
import { health, log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const VEZES = 30;

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simchuva]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 1200, 220, TEST_ZONE_Z + 500];
  const novo = { ...CHUVA };
  let p: Player | undefined;
  log("----- sim chuva começou -----");
  try {
    await withArea(dim, "simchuva", { x: X - 14, y: Y - 2, z: Z - 14 }, { x: X + 14, y: Y + 12, z: Z + 14 }, async () => {
      await wait(20);
      for (let x = -13; x <= 13; x++) for (let z = -13; z <= 13; z++) dim.getBlock({ x: X + x, y: Y - 1, z: Z + z })?.setType("minecraft:stone");
      const s = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z - 6.5 }, "Arqueiro" + (system.currentTick % 1000), GameMode.Survival);
      p = s as unknown as Player;
      const q = p;
      await wait(20);
      setClass(q, "paladino");
      const d = getData(q);
      for (const k of Object.keys(d.attr)) (d.attr as Record<string, number>)[k] = 30;
      const arco = new ItemStack("minecraft:bow", 1);
      engrave(arco, "chuva_flechas", "Chuva de Flechas");
      q.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, arco);
      const r = getRT(q);
      const mede = async () => {
        const danos: number[] = [];
        for (let v = 0; v < VEZES; v++) {
          const e = spawnMob(dim, "sentinela", { x: X + 0.5, y: Y, z: Z + 0.5 }, { tag: "fendas_teste" })!;
          for (const k of ["head", "chest", "legs", "feet"]) e.runCommand(`replaceitem entity @s slot.armor.${k} 0 air`);
          for (const ef of ["weakness", "slowness"]) e.addEffect(ef, 2000, { amplifier: 10 });
          q.teleport({ x: X + 0.5, y: Y, z: Z - 6.5 });
          await wait(4);
          s.lookAtEntity(e);
          await wait(8);
          r.cd.clear();
          Object.assign(r, { exhaustedUntil: 0, livreEm: 0, st: maxSt(d) });
          d.abilSel = { ...(d.abilSel ?? {}), arma: "chuva_flechas" };
          const h0 = health(e)!.currentValue;
          castSelected(q);
          await wait(62);
          danos.push(h0 - (e.isValid ? (health(e)?.currentValue ?? 0) : 0));
          if (e.isValid) e.remove();
        }
        return danos;
      };
      const media = (l: number[]) => l.reduce((a, b) => a + b, 0) / l.length;
      Object.assign(CHUVA, { certas: [], noMirado: 1 });
      const antes = await mede();
      Object.assign(CHUVA, novo);
      const agora = await mede();
      const txt = (l: number[]) => `média ${media(l).toFixed(2)} (${l.map((x) => x.toFixed(1)).join(" ")})`;
      log("[simchuva] sorteio:", txt(antes));
      log("[simchuva] com as certas:", txt(agora));
      check("nunca erra o mirado", agora.every((x) => x > 0), `menor ${Math.min(...agora).toFixed(1)}`);
      check("o dano médio fica perto do de antes", Math.abs(media(agora) / media(antes) - 1) < 0.25, `${(media(agora) / media(antes)).toFixed(2)} vez`);
    });
  } catch (e) {
    fails++;
    log("ERRO [simchuva]", String(e), (e as Error).stack ?? "");
  }
  Object.assign(CHUVA, novo);
  try {
    (p as unknown as { disconnect(): void } | undefined)?.disconnect();
  } catch {}
  log(`===== SIM (chuva) ${fails ? "FALHOU" : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simchuva") void run();
});
