/**
 * Sonda da janela de meio segundo do jogo com mais de um atacante: quanto do dano de cada um chega. Só mede.
 * scriptevent fendas:simjanela
 */
import { Entity, EntityDamageCause, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { SimulatedPlayer, spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { getRT, maxSt, setClass } from "../combat/state";
import { getData } from "../core/data";
import { danoDoMod, dealDamage, health, log } from "../core/util";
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
    const mede = async (n: number, arma: string, junto = true) => {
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
      const pausa = [0, 0, 0];
      let total = 0, antes = hp.currentValue;
      for (let t = 0; t < TEMPO; t++) {
        for (let i = 0; i < n; i++) {
          const { p, s } = gente[i];
          Object.assign(getRT(p), { st: maxSt(getData(p)), exhaustedUntil: 0, weakUntil: 0 });
          // cada um no seu ritmo, como gente de verdade
          // junto: quase no mesmo compasso (o pior caso). Solto: começa em hora diferente e às vezes para um pouco, como gente
          if (junto ? t % 3 === i : t >= i * 5 && t >= pausa[i]) {
            s.attack();
            if (!junto && Math.random() < 0.08) pausa[i] = t + 4 + Math.floor(Math.random() * 14);
          }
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
      log(`[simjanela] MEDIDA ${arma} x${n} ${junto ? "junto" : "solto"}: golpes ${golpes.join("+")}, feriram ${feriu.slice(0, n).join("+")}, vida tirada ${total.toFixed(2)}`);
      return { total, golpes: golpes.reduce((a, b) => a + b, 0), feriu: feriu.reduce((a, b) => a + b, 0) };
    };
    for (const arma of ["minecraft:iron_sword", "fendas:espadona_ferro"]) {
      for (const junto of [true, false]) {
      const um = await mede(1, arma, junto), dois = await mede(2, arma, junto), tresJ = await mede(3, arma, junto);
      log(`[simjanela] RESULTADO ${arma} ${junto ? "junto" : "solto"}: dano com 2 = ${(dois.total / um.total).toFixed(2)}x, com 3 = ${(tresJ.total / um.total).toFixed(2)}x; feriram ${um.feriu}/${um.golpes}, ${dois.feriu}/${dois.golpes}, ${tresJ.feriu}/${tresJ.golpes}`);
      check(`mediu: ${arma}`, um.total > 0 && dois.total > 0 && tresJ.total > 0);
      }
    }
    // ---- que tipo de dano entra dentro da janela? O 1º golpe sai pelo caminho do mod (o do jogo é recusado sem a mão bater) ----
    for (const { p } of gente) p.teleport(T.em(14, 14));
    const naJanela = async (nome: string, segundo: (e: Entity) => unknown) => {
      T.limpa();
      const e = await T.alvo(0, 0);
      e.setDynamicProperty("fendas:couraca", 0);
      const hp = health(e)!;
      hp.resetToMaxValue();
      await wait(14);
      let eventos = 0;
      const h = world.afterEvents.entityHurt.subscribe((ev) => void (ev.hurtEntity.id === e.id && eventos++));
      const v0 = hp.currentValue;
      dealDamage(e, 4, T.p, "entityAttack");
      await wait(3);
      const v1 = hp.currentValue;
      let volta = "";
      try {
        volta = String(segundo(e));
      } catch (x) {
        volta = "erro " + String(x).slice(0, 60);
      }
      await wait(1);
      const v2 = e.isValid ? hp.currentValue : 0;
      world.afterEvents.entityHurt.unsubscribe(h);
      log(`[simjanela] ENTRA ${nome}: primeiro ${(v0 - v1).toFixed(2)}, segundo ${(v1 - v2).toFixed(2)}, eventos ${eventos}, resposta ${volta}`);
      return v0 - v1;
    };
    const base = await naJanela("nada", () => "");
    check("o primeiro golpe conta (senão a tabela não vale)", base > 0, base.toFixed(2));
    await naJanela("mod, igual, mesmo jogador", (e) => dealDamage(e, 4, T.p, "entityAttack"));
    await naJanela("mod, igual, outro jogador", (e) => dealDamage(e, 4, gente[1].p, "entityAttack"));
    await naJanela("mod, menor, outro jogador", (e) => dealDamage(e, 2, gente[1].p, "entityAttack"));
    await naJanela("mod, o dobro, outro jogador", (e) => dealDamage(e, 8, gente[1].p, "entityAttack"));
    for (const causa of Object.values(EntityDamageCause))
      await naJanela(`causa ${causa}`, (e) => {
        danoDoMod.agora = true;
        try {
          return e.applyDamage(4, { cause: causa, damagingEntity: gente[1].p });
        } finally {
          danoDoMod.agora = false;
        }
      });
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simjanela") void run();
});
