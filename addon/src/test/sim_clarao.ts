/** 0.16.0, peça A: clarão no alvo. Golpe comum pede o fraco, final, pesado e técnica pedem o forte, dano
 *  contínuo não pede e desligado não pede nada. O branco em si só o cliente mostra.
 *  scriptevent fendas:simclarao (SÓ no mundo de teste) */
import { BlockVolume, Entity, EntityComponentTypes, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { actNow, lastAct } from "../combat/anim";
import { CLARAO, claraoTeste } from "../combat/clarao";
import { getRT } from "../combat/state";
import { dealDamage, health, log, now } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simclarao]", n, x ? "— " + x : ""));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 400, 180, TEST_ZONE_Z + 1900];
  const gente: Player[] = [];
  const alvos: Entity[] = [];
  log("----- sim clarão começou -----");
  try {
    await withArea(dim, "simclarao", { x: X - 20, y: Y - 2, z: Z - 20 }, { x: X + 20, y: Y + 8, z: Z + 20 }, async () => {
      await wait(20);
      const caixa = (y1: number, y2: number, b: string) => dim.fillBlocks(new BlockVolume({ x: X - 10, y: Y + y1, z: Z - 10 }, { x: X + 10, y: Y + y2, z: Z + 10 }), b);
      caixa(0, 5, "minecraft:air");
      caixa(-1, -1, "minecraft:stone");
      caixa(6, 6, "minecraft:stone"); // teto: o alvo morto-vivo não pega fogo sozinho
      const p = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z - 1.5 }, "Clarao" + (system.currentTick % 1000), GameMode.Survival);
      const q = p as unknown as Player;
      gente.push(q);
      await wait(30);

      const alvo = async (dz = 1.5) => {
        for (const e of alvos.splice(0)) if (e.isValid) e.remove();
        const e = dim.spawnEntity("minecraft:husk", { x: X + 0.5, y: Y, z: Z - 1.5 + dz });
        e.addTag("fendas_teste");
        e.addEffect("slowness", 600, { amplifier: 250, showParticles: false });
        e.addEffect("weakness", 600, { amplifier: 250, showParticles: false });
        alvos.push(e);
        await wait(10);
        claraoTeste.pedidos.length = 0;
        return e;
      };
      const vida = (e: Entity) => health(e)!.currentValue;
      const cheia = (e: Entity) => health(e)!.setCurrentValue(health(e)!.effectiveMax);
      /** um golpe de script no alvo, com o gesto em curso dado */
      const golpe = async (e: Entity, gesto: string, dano: number, causa = "entityAttack", miudo = false) => {
        cheia(e);
        lastAct.set(q.id, gesto);
        actNow.set(q.id, { name: gesto, start: now(), until: now() + 10 });
        claraoTeste.pedidos.length = 0;
        const antes = vida(e);
        dealDamage(e, dano, q, causa, undefined, miudo);
        await wait(12);
        return { feriu: !e.isValid || vida(e) < antes, n: claraoTeste.pedidos.length, forte: claraoTeste.pedidos[0]?.forte };
      };
      const conta = (r: { feriu: boolean; n: number; forte?: boolean }) => `feriu ${r.feriu}, pedidos ${r.n}, forte ${r.forte}`;
      const pede = async (nome: string, forte: boolean | undefined, gesto: string, dano: number, causa?: string, miudo?: boolean) => {
        const r = await golpe(await alvo(), gesto, dano, causa, miudo);
        check(nome, r.feriu && (forte === undefined ? r.n === 0 : r.n === 1 && r.forte === forte), conta(r));
      };

      await pede("golpe comum pede o fraco", false, "s_c1", 5);
      await pede("golpe comum que tira muita vida continua fraco", false, "a_c2", 12);
      await pede("golpe final pede o forte", true, "s_fin", 5);
      await pede("golpe pesado pede o forte", true, "a_heavy", 5);
      await pede("golpe carregado pede o forte", true, "gs_charged", 5);
      await pede("técnica de corpo pede o forte", true, "arte_lua", 5);
      await pede("técnica de magia pede o forte", true, "s_arte", 6, "magic");
      await pede("magia pequena pede o fraco", false, "cast_forward", 5, "magic");
      await pede("magia contínua não pisca", undefined, "cast_forward", 6, "magic", true);

      const e = await alvo();
      await golpe(e, "s_c1", 12);
      await wait(2);
      const eco = await golpe(e, "cast_forward", 2, "magic");
      check("sobra pequena (brasa, sangramento) não pisca", eco.feriu && eco.n === 0, conta(eco));

      const f = await alvo();
      cheia(f);
      claraoTeste.pedidos.length = 0;
      const antesFogo = vida(f);
      f.setOnFire(3, true);
      await wait(70);
      check("fogo não pisca", vida(f) < antesFogo && claraoTeste.pedidos.length === 0, `${antesFogo} -> ${vida(f)}, pedidos ${claraoTeste.pedidos.length}`);

      const g = await alvo();
      lastAct.set(q.id, "g_tiro");
      actNow.delete(q.id);
      const flecha = dim.spawnEntity("minecraft:arrow", { x: X + 4.5, y: Y + 3, z: Z });
      const acertou = g.applyDamage(4, { damagingProjectile: flecha, damagingEntity: q });
      await wait(12);
      check("flecha comum pede o fraco", acertou && claraoTeste.pedidos.length === 1 && !claraoTeste.pedidos[0].forte, `acertou ${acertou}, pedidos ${claraoTeste.pedidos.length}`);
      if (flecha.isValid) flecha.remove();

      // de ponta a ponta: clique de verdade com a espada, pelo caminho do combate
      q.getComponent(EntityComponentTypes.Inventory)!.container!.setItem(0, new ItemStack("minecraft:iron_sword"));
      p.selectedSlotIndex = 0;
      const h = await alvo();
      getRT(q).heavyUntil = 0;
      getRT(q).comboStep = 0;
      getRT(q).livreEm = 0;
      p.lookAtEntity(h);
      await wait(10);
      const antes = vida(h);
      p.attackEntity(h);
      await wait(30);
      const pedidos = claraoTeste.pedidos;
      check("clique de espada de verdade pede o fraco", vida(h) < antes && pedidos.length === 1 && !pedidos[0].forte, `${antes} -> ${vida(h)}, ${JSON.stringify(pedidos.map((x) => x.forte))}, ${lastAct.get(q.id)}`);

      CLARAO.ligado = false;
      try {
        await pede("desligado não pede nada", undefined, "s_fin", 5);
      } finally {
        CLARAO.ligado = true;
      }
    });
  } catch (e) {
    fails++;
    log("ERRO [simclarao]", String(e), (e as Error).stack ?? "");
  }
  CLARAO.ligado = true;
  for (const e of alvos) if (e.isValid) e.remove();
  for (const p of gente)
    try {
      (p as unknown as { disconnect(): void }).disconnect();
    } catch {}
  log(`===== SIM (clarao) ${fails ? "FALHOU" : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simclarao") void run();
});
