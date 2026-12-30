/** scriptevent fendas:simsondatiro (SÓ no mundo de teste): 240 tiros iguais; em cada um que não fere, o log diz por quê. */
import { Entity, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { enemiesAlong, rayReach } from "../classes/abilities";
import { dispara, tiroTeste } from "../combat/distancia";
import { getRT, maxSt, setClass } from "../combat/state";
import { TIROS } from "../combat/tiro_dados";
import { getData } from "../core/data";
import { health, log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function run() {
  const diz = (...x: unknown[]) => log("[simsondatiro]", ...x);
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 900, 220, TEST_ZONE_Z + 500];
  let s: ReturnType<typeof spawnSimulatedPlayer> | undefined;
  let falhas = 0, tiros = 0, erro = "";
  let golpes: string[] = [];
  const ouve = world.afterEvents.entityHurt.subscribe((ev) => void golpes.push(`${ev.hurtEntity.typeId} ${ev.damage.toFixed(1)} ${ev.damageSource.cause}`));
  try {
    await withArea(dim, "simdist", { x: X - 14, y: Y - 2, z: Z - 14 }, { x: X + 14, y: Y + 8, z: Z + 14 }, async () => {
      await wait(20);
      for (let x = -12; x <= 12; x++) for (let z = -12; z <= 12; z++) dim.getBlock({ x: X + x, y: Y - 1, z: Z + z })?.setType("minecraft:stone");
      s = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z - 9.5 }, "Sonda" + (system.currentTick % 1000), GameMode.Survival);
      const p = s as unknown as Player;
      await wait(20);
      setClass(p, "guerreiro");
      const d = getData(p), r = getRT(p);
      d.attr.for = d.attr.des = d.attr.int = 3;
      p.addEffect("resistance", 200000, { amplifier: 4, showParticles: false });
      for (let i = 0; i < 240; i++) {
        const id = i % 2 ? "fendas:mosquete" : "fendas:revolver_engrenagens";
        const e: Entity = spawnMob(dim, "sentinela", { x: X + 0.5, y: Y, z: Z - 2 }, { tag: "fendas_teste" })!;
        e.addEffect("slowness", 20000, { amplifier: 10, showParticles: false });
        await wait(8);
        p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack(id, 1));
        p.teleport({ x: X + 0.5, y: Y, z: Z - 9.5 });
        Object.assign(r, { st: maxSt(d), exhaustedUntil: 0, livreEm: 0, dodgeUntil: 0 });
        await wait(4);
        s!.lookAtLocation({ x: e.location.x, y: e.location.y + 1.2, z: e.location.z });
        await wait(4);
        tiroTeste.recarga.delete(p.id);
        tiroTeste.carga.set(tiroTeste.k(p, id), TIROS[id].pente!);
        health(e)!.resetToMaxValue();
        const h0 = health(e)!.currentValue;
        const o = p.getHeadLocation(), v = p.getViewDirection();
        const q = { x: e.location.x - o.x, y: e.location.y + 1.2 - o.y, z: e.location.z - o.z };
        const torta = (Math.acos(Math.min(1, (q.x * v.x + q.y * v.y + q.z * v.z) / Math.hypot(q.x, q.y, q.z))) * 180) / Math.PI;
        const L = rayReach(p, o, v, TIROS[id].alcance!);
        const linha = enemiesAlong(dim, o, v, L, 0.55, p).map((a) => (a.id === e.id ? "ALVO" : a.typeId));
        const perto = dim.getEntities({ location: p.location, maxDistance: 14 }).filter((a) => a.id !== p.id && a.id !== e.id && a.getComponent("minecraft:health")).map((a) => `${a.typeId}@${(a.location.x - X).toFixed(1)}/${(a.location.z - Z).toFixed(1)}`);
        golpes = [];
        const antes = { st: r.st, livre: r.livreEm - system.currentTick };
        const saiu = dispara(p, id);
        const curva: number[] = [];
        for (let t = 0; t < 8; t++) {
          await wait(1);
          curva.push(e.isValid ? (health(e)?.currentValue ?? 0) : 0);
        }
        tiros++;
        if (!(curva[2] < h0)) {
          falhas++;
          const u = e.isValid ? e.location : { x: 0, y: 0, z: 0 };
          diz(`FALHOU tiro ${i} ${TIROS[id].nome}: saiu ${saiu}, mira torta ${torta.toFixed(1)}, livre até ${L.toFixed(1)}, na linha [${linha.join()}], perto [${perto.join()}], alvo em ${(u.x - X).toFixed(2)}/${(u.y - Y).toFixed(2)}/${(u.z - Z).toFixed(2)}, vida ${h0} -> ${curva.map((c) => c.toFixed(1)).join(" ")}, golpes [${golpes.join("; ")}], fôlego ${antes.st.toFixed(0)}, preso ${antes.livre}, etiquetas ${e.isValid ? e.getTags().join() : "-"}`);
        }
        if (e.isValid) e.remove();
        await wait(6);
      }
    });
  } catch (e) {
    erro = String((e as Error).stack ?? e);
    diz("ERRO", erro);
  } finally {
    world.afterEvents.entityHurt.unsubscribe(ouve);
    s?.disconnect();
  }
  diz(`tiros ${tiros}, sem ferir ${falhas}`);
  log(`===== SIM (sondatiro) ${falhas || erro ? `FALHOU (${falhas || 1})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simsondatiro") void run();
});
