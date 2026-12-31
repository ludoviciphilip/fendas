/**
 * Sonda da janela de meio segundo do jogo com mais de um atacante: quanto do dano de cada um chega. Só mede.
 * scriptevent fendas:simjanela
 */
import { Entity, EntityDamageCause, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { SimulatedPlayer, spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { getRT, maxSt, setClass } from "../combat/state";
import { getData } from "../core/data";
import { health, log } from "../core/util";
import { palco, wait } from "./sim_poderes_shadar";

async function run() {
  await palco("janela", "", 23300, async (T) => {
    const { check } = T;
    const tres = spawnSimulatedPlayer({ dimension: T.dim, ...T.em(6, 6) }, `Sim_Tres${system.currentTick % 1000}`, GameMode.Survival);
    await wait(15);
    const gente: { p: Player; s: SimulatedPlayer }[] = [T.eu, T.amigo, { p: tres as unknown as Player, s: tres }];
    for (const { p } of gente) {
      setClass(p, "guerreiro");
      getData(p).race = "";
      for (const k of Object.keys(getData(p).attr)) (getData(p).attr as Record<string, number>)[k] = 20;
      p.addEffect("resistance", 20000, { amplifier: 4, showParticles: false });
    }
    const TEMPO = 300;
    const mede = async (n: number, arma: string) => {
      T.limpa();
      const e: Entity = await T.alvo(0, 0);
      e.setDynamicProperty("fendas:couraca", 0);
      e.setDynamicProperty("fendas:postmax", 1e6); // a guarda aberta mudaria o dano no meio da conta
      const casa = { ...e.location };
      const lugar = gente.map((_, i) => T.em(Math.sin((i * 2 * Math.PI) / 3) * 2.2, -Math.cos((i * 2 * Math.PI) / 3) * 2.2));
      gente.forEach(({ p, s }, i) => {
        p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, i < n ? new ItemStack(arma, 1) : undefined);
        p.teleport(i < n ? lugar[i] : T.em(14, 14 - i));
        s.lookAtLocation({ ...casa, y: casa.y + 1.2 });
      });
      await wait(20);
      const n0 = gente.map(({ p }) => getRT(p).golpe);
      const feriu = [0, 0, 0];
      const h = world.afterEvents.entityHurt.subscribe((ev) => {
        const i = gente.findIndex(({ p }) => p.id === ev.damageSource.damagingEntity?.id);
        if (ev.hurtEntity.id === e.id && i >= 0) feriu[i]++;
      });
      const hp = health(e)!;
      hp.resetToMaxValue();
      let total = 0, antes = hp.currentValue;
      for (let t = 0; t < TEMPO; t++) {
        for (let i = 0; i < n; i++) {
          const { p, s } = gente[i];
          Object.assign(getRT(p), { st: maxSt(getData(p)), exhaustedUntil: 0, weakUntil: 0 });
          // cada um no seu ritmo, como gente de verdade
          if (t % 3 === i) s.attack();
          if (t % 4 === 0) {
            p.teleport(lugar[i], { keepVelocity: false, facingLocation: { ...casa, y: casa.y + 1.2 } });
            health(p)?.resetToMaxValue();
          }
        }
        if (t % 4 === 0) e.teleport(casa);
        await wait(1);
        const v = hp.currentValue;
        total += Math.max(0, antes - v);
        if (v < hp.effectiveMax * 0.5) hp.resetToMaxValue();
        antes = hp.currentValue;
      }
      world.afterEvents.entityHurt.unsubscribe(h);
      const golpes = gente.slice(0, n).map(({ p }, i) => getRT(p).golpe - n0[i]);
      log(`[simjanela] MEDIDA ${arma} x${n}: golpes ${golpes.join("+")}, feriram ${feriu.slice(0, n).join("+")}, vida tirada ${total.toFixed(2)}`);
      return { total, golpes: golpes.reduce((a, b) => a + b, 0), feriu: feriu.reduce((a, b) => a + b, 0) };
    };
    for (const arma of ["minecraft:iron_sword", "fendas:espadona_ferro"]) {
      const um = await mede(1, arma), dois = await mede(2, arma), tresJ = await mede(3, arma);
      log(`[simjanela] RESULTADO ${arma}: dano com 2 = ${(dois.total / um.total).toFixed(2)}x, com 3 = ${(tresJ.total / um.total).toFixed(2)}x; feriram ${um.feriu}/${um.golpes}, ${dois.feriu}/${dois.golpes}, ${tresJ.feriu}/${tresJ.golpes}`);
      check(`mediu: ${arma}`, um.total > 0 && dois.total > 0 && tresJ.total > 0);
    }
    // ---- que tipo de dano entra dentro da janela? ----
    for (const { p } of gente) p.teleport(T.em(14, 14));
    for (const causa of Object.values(EntityDamageCause)) {
      T.limpa();
      const e = await T.alvo(0, 0);
      e.setDynamicProperty("fendas:couraca", 0);
      e.setDynamicProperty("fendas:hpmul", 1);
      const hp = health(e)!;
      hp.resetToMaxValue();
      await wait(14);
      const v0 = hp.currentValue;
      e.applyDamage(4, { cause: EntityDamageCause.entityAttack, damagingEntity: T.p });
      await wait(3);
      const v1 = hp.currentValue;
      let volta = "";
      try {
        volta = String(e.applyDamage(4, { cause: causa, damagingEntity: T.p }));
      } catch (x) {
        volta = "erro " + String(x).slice(0, 60);
      }
      await wait(1);
      const v2 = e.isValid ? hp.currentValue : 0;
      log(`[simjanela] CAUSA ${causa}: primeiro ${(v0 - v1).toFixed(2)}, segundo 3 ticks depois ${(v1 - v2).toFixed(2)}, resposta ${volta}`);
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simjanela") void run();
});
