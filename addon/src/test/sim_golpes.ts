/** Espada longa: golpe correndo, depois da esquiva, carregado, alcance e parede. scriptevent fendas:simgolpes */
import { EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { lastAct } from "../combat/anim";
import { CARGA, TIPOS, agendaImpacto, gastoDe, impactoDe, mao, naFrente } from "../combat/golpes";
import { getRT, maxSt, setClass } from "../combat/state";
import { getData } from "../core/data";
import { health, log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simgolpes]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 500, 220, TEST_ZONE_Z + 500];
  let p: Player | undefined;
  try {
    await withArea(dim, "simgolpes", { x: X - 10, y: Y - 2, z: Z - 10 }, { x: X + 10, y: Y + 4, z: Z + 10 }, async () => {
      await wait(20);
      const piso = (id: string) => {
        for (let x = -8; x <= 8; x++) for (let z = -8; z <= 8; z++) dim.getBlock({ x: X + x, y: Y - 1, z: Z + z })?.setType(id);
      };
      piso("minecraft:stone");
      const s = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z - 3.5 }, "Andarilho" + (system.currentTick % 1000), GameMode.Survival);
      p = s as unknown as Player;
      const q = p;
      await wait(20);
      setClass(q, "paladino");
      const r = getRT(q);
      let armadura = "";
      const novo = async (dist: number, dx = 0) => {
        const e = spawnMob(dim, "sentinela", { x: X + 0.5 + dx, y: Y, z: Z - 3.5 + dist }, { tag: "fendas_teste" })!;
        e.addEffect("slowness", 2000, { amplifier: 10 });
        // alguns nascem com armadura sorteada, e aí o dano não dá para comparar
        for (const [k, v] of [["head", "helmet"], ["chest", "chestplate"], ["legs", "leggings"], ["feet", "boots"]]) e.runCommand(`replaceitem entity @s slot.armor.${k} 0 ${armadura ? `${armadura}_${v}` : "air"}`);
        e.addEffect("weakness", 2000, { amplifier: 10 });
        return e;
      };
      /** posiciona os dois, prepara e clica no vazio; devolve o dano do alvo */
      const golpe = async (dist: number, prepara: () => Promise<void> | void, espera = 14) => {
        const e = await novo(dist);
        q.teleport({ x: X + 0.5, y: Y, z: Z - 3.5 });
        q.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("minecraft:iron_sword", 1));
        await wait(14);
        s.lookAtLocation({ x: X + 0.5, y: Y + 1.2, z: Z + 6 });
        r.st = maxSt(getData(q));
        Object.assign(r, { dodgeStartTick: -9999, correuEm: -9999, carga: 0, comboStep: 0, exhaustedUntil: 0, weakUntil: 0 });
        await wait(3);
        await prepara();
        const h0 = health(e)?.currentValue ?? 0;
        const n0 = r.golpe;
        const ordem: string[] = [];
        const o1 = world.beforeEvents.entityHurt.subscribe((ev) => void (ev.hurtEntity.id === e.id && ordem.push(`dano@${system.currentTick - t0}${r.doMod ? " do mod" : ""}`)));
        const o2 = world.afterEvents.playerSwingStart.subscribe((ev) => void (ev.player.id === q.id && ordem.push(`clique@${system.currentTick - t0}`)));
        let bateu = -1;
        const o3 = world.afterEvents.entityHurt.subscribe((ev) => void (ev.hurtEntity.id === e.id && bateu < 0 && (bateu = system.currentTick - t0)));
        const t0 = system.currentTick;
        s.attack();
        await wait(espera);
        world.beforeEvents.entityHurt.unsubscribe(o1);
        world.afterEvents.entityHurt.unsubscribe(o3);
        const gasto = gastoDe(mao(q));
        world.afterEvents.playerSwingStart.unsubscribe(o2);
        const dano = h0 - (e.isValid ? (health(e)?.currentValue ?? 0) : 0);
        const act = lastAct.get(q.id) ?? "";
        s.isSneaking = false;
        if (e.isValid) e.remove();
        await wait(8);
        return { dano, act, saiu: r.golpe > n0, vezes: r.golpe - n0, bateu, gasto, ordem: ordem.join(", ") };
      };
      const leve = await golpe(3.7, () => {});
      check("clique no vazio gera golpe", leve.saiu, JSON.stringify(leve));
      check("leve alcança 3,7", leve.act === "s_c1" && leve.dano > 0, JSON.stringify(leve));
      const longe = await golpe(5.6, () => {});
      check("leve não alcança 5,6", longe.dano === 0, JSON.stringify(longe));
      const corre = await golpe(4.4, () => void (r.correuEm = system.currentTick));
      check("correndo: animação e alcance", corre.act === "s_run" && corre.dano > leve.dano, JSON.stringify(corre));
      const contra = await golpe(3.4, () => void (r.dodgeStartTick = system.currentTick - 9));
      check("depois da esquiva", contra.act === "s_dodge" && contra.dano > leve.dano, JSON.stringify(contra));
      const carga = await golpe(4.2, async () => {
        r.lastCombat = system.currentTick;
        s.isSneaking = true;
        await wait(CARGA + 4);
      }, 16);
      check("carregado", carga.act === "s_charged" && carga.dano > corre.dano, JSON.stringify(carga));
      const curto = await golpe(3, async () => {
        r.lastCombat = system.currentTick;
        s.isSneaking = true;
        await wait(4);
      });
      check("agachar pouco dá o pesado comum, com mais dano que o leve", curto.act === "s_heavy" && curto.dano > leve.dano, JSON.stringify(curto));

      check("cada clique conta uma vez", [leve, corre, contra, carga, curto].every((g) => g.vezes === 1), [leve, corre, contra, carga, curto].map((g) => g.vezes).join());
      const perto = await golpe(2.6, () => {});
      armadura = "iron";
      const armLonge = await golpe(3.7, () => {});
      const armPerto = await golpe(2.6, () => {});
      armadura = "";
      check("armadura desconta uma vez só", armLonge.dano < leve.dano * 0.8 && Math.abs(armLonge.dano - armPerto.dano) < 0.15, `sem ${leve.dano.toFixed(2)}, longe ${armLonge.dano.toFixed(2)}, perto ${armPerto.dano.toFixed(2)}`);
      check("leve de perto: mesmo dano, sem golpe duplo", Math.abs(perto.dano - leve.dano) < 0.2 && perto.vezes === 1, JSON.stringify(perto));

      const todos = [leve, corre, contra, carga, curto, perto];
      check("o dano sai quando a lâmina passa", todos.every((g) => Math.abs(g.bateu - impactoDe(g.act)) <= 1), todos.map((g) => `${g.act} ${g.bateu}/${impactoDe(g.act)}`).join(", "));
      check("cada acerto gasta a espada uma vez", todos.every((g) => g.gasto === 1), todos.map((g) => g.gasto).join());

      const [a, b, c] = [await novo(3), await novo(3.4, 1.2), await novo(-2.5)];
      await wait(5);
      s.lookAtLocation({ x: X + 0.5, y: Y + 1.2, z: Z + 6 });
      await wait(3);
      const L = naFrente(q, 4.4, 45);
      check("a área pega quem está na frente, não atrás", L.includes(a) && L.includes(b) && !L.includes(c), String(L.length));
      for (const y of [0, 1, 2]) for (let x = -2; x <= 2; x++) dim.getBlock({ x: X + x, y: Y + y, z: Z - 2 })?.setType("minecraft:stone");
      await wait(3);
      check("parede protege", !naFrente(q, 4.4, 45).includes(a));
      for (const y of [0, 1, 2]) for (let x = -2; x <= 2; x++) dim.getBlock({ x: X + x, y: Y + y, z: Z - 2 })?.setType("minecraft:air");
      const h = health(a)!.currentValue;
      agendaImpacto(q, "sword", "s_charged", TIPOS.sword.especiais.carregado, () => {});
      r.acertouEm = system.currentTick;
      r.acertouQuem = a.id;
      await wait(12);
      check("quem o clique já acertou não apanha duas vezes", health(a)!.currentValue === h);
      for (const e of [a, b, c]) if (e.isValid) e.remove();
      piso("minecraft:air");
    });
  } catch (e) {
    fails++;
    log("ERRO [simgolpes]", String(e), (e as Error)?.stack ?? "");
  }
  (p as unknown as { disconnect(): void } | undefined)?.disconnect();
  log(`===== SIM (golpes) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simgolpes") void run();
});
