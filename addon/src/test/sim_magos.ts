/**
 * O Andarilho: nasce onde deve, conta rumores, troca, faz um pedido e some se atacado, sem se ferir.
 * scriptevent fendas:simmagos
 */
import { BlockVolume, Entity, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { worldGet, worldSet } from "../core/data";
import { dealDamage, distXZ, log, zonasSemSpawn } from "../core/util";
import { PEDIDOS, TIPO_ANDARILHO, TROCAS, atacado, encontraAndarilho, entrega, notasAndarilho, pede, pedidoDe, rumor, troca } from "../quests/andarilho";
import { withArea } from "../realm/arquipelago";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simmagos]", n, x ? "— " + x : ""));
  const dim = world.getDimension("overworld");
  const o = { x: TEST_ZONE_X - 5000, y: 200, z: TEST_ZONE_Z + 3200 };
  // monstro que entra na arena atrapalha: sai a cada passo
  const espera = async (t: number) => {
    for (let i = 0; i < t; i += 2) {
      await new Promise<void>((r) => system.runTimeout(() => r(), 2));
      for (const x of dim.getEntities({ families: ["monster"], location: o, maxDistance: 70 })) x.remove();
    }
  };
  const dia = worldGet<number>("andarilho_dia", -1);
  try {
    await withArea(dim, "simmagos", { x: o.x - 44, y: 199, z: o.z - 44 }, { x: o.x + 44, y: 206, z: o.z + 44 }, async () => {
      dim.fillBlocks(new BlockVolume({ x: o.x - 44, y: 199, z: o.z - 44 }, { x: o.x + 44, y: 199, z: o.z + 44 }), "minecraft:stone");
      const limpa = () => dim.getEntities({ type: TIPO_ANDARILHO, location: o, maxDistance: 80 }).forEach((e) => e.remove());
      limpa();
      const p = spawnSimulatedPlayer({ dimension: dim, x: o.x + 0.5, y: 200, z: o.z + 0.5 }, "Andarilho" + (system.currentTick % 1000), GameMode.Survival) as unknown as Player;
      await espera(30);
      const inv = p.getComponent("minecraft:inventory")!.container;
      const tem = (id: string) => {
        let n = 0;
        for (let i = 0; i < inv.size; i++) if (inv.getItem(i)?.typeId === id) n += inv.getItem(i)!.amount;
        return n;
      };
      const da = (id: string, n: number) => inv.addItem(new ItemStack(id, n));
      worldSet("andarilho_dia", -1);

      zonasSemSpawn.push(() => true);
      check("não aparece em lugar pacífico nem perto de vila", !encontraAndarilho(p, { chance: 1, bioma: "minecraft:plains" }));
      zonasSemSpawn.pop();
      check("não aparece fora de estrada e campo", !encontraAndarilho(p, { chance: 1, bioma: "minecraft:swamp" }));
      const e = encontraAndarilho(p, { chance: 1, bioma: "minecraft:plains" });
      check("aparece num campo", !!e?.isValid);
      if (e) {
        await espera(10);
        const d = distXZ(e.location, p.location);
        check("nunca em cima do jogador, e com nome", d >= 20 && e.nameTag.includes("Andarilho"), `${d.toFixed(1)} blocos, ${e.nameTag}`);
        check("um por dia de jogo", !encontraAndarilho(p, { chance: 1, bioma: "minecraft:plains" }));
        check("tem um rumor para contar", rumor(p).length > 20, rumor(p));

        const q = pede(p);
        check("faz um pedido curto", !!q && pedidoDe(p)?.item === q.item && notasAndarilho(p).length === 1, q?.nome);
        check("sem as coisas, não aceita a entrega", !entrega(p) && !!pedidoDe(p));
        if (q) {
          da(q.item, q.n + 1);
          const penas = tem("fendas:pena_celeste");
          check("entrega: leva o pedido e paga", entrega(p) && tem(q.item) === 1 && tem("fendas:pena_celeste") === penas + 4, `sobrou ${tem(q.item)}, penas ${tem("fendas:pena_celeste")}`);
        }
        check("um pedido por dia", !pede(p) && !pedidoDe(p) && !notasAndarilho(p).length);

        for (let i = 0; i < inv.size; i++) if (inv.getItem(i)?.typeId === "fendas:pena_celeste") inv.setItem(i, undefined);
        check("sem penas não há troca", troca(e, p, 0) === "falta");
        da("fendas:pena_celeste", 20);
        const pao = tem(TROCAS[0].item);
        check("troca coisas pequenas, com limite", troca(e, p, 0) === "ok" && troca(e, p, 0) === "ok" && troca(e, p, 0) === "acabou" && tem(TROCAS[0].item) === pao + 8 && tem("fendas:pena_celeste") === 14, `pães ${tem(TROCAS[0].item)}, penas ${tem("fendas:pena_celeste")}`);
        check("nada do que ele vende é magia", TROCAS.every((t) => t.item.startsWith("minecraft:")) && PEDIDOS.every((x) => x.item.startsWith("minecraft:")));

        const vida = () => (e.isValid ? e.getComponent("minecraft:health")?.currentValue : undefined);
        const antes = vida();
        dealDamage(e, 40, undefined, "entityAttack");
        await espera(30);
        check("monstro ou queda não o ferem nem o espantam", e.isValid && vida() === antes, `${antes} -> ${vida()}`);
        dealDamage(e, 40, p, "entityAttack");
        await espera(4);
        const sumindo = e.isValid ? Number(e.getProperty("fendas:estado")) : -1;
        check("atacado: protesta sem perder vida", sumindo === 3 && vida() === antes, `estado ${sumindo}, vida ${vida()}`);
        atacado(e, p);
        await espera(30);
        check("e some num clarão", !e.isValid);
      }
      limpa();
      (p as unknown as { disconnect(): void }).disconnect();
    });
  } catch (err) {
    check("sem erro no teste", false, String(err));
  } finally {
    worldSet("andarilho_dia", dia);
  }
  log(`===== SIM (magos) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simmagos") void run();
});
