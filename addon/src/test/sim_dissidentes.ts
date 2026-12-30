/** Cada dissidente: nasce, anda até o alvo, telegrafa, acerta, morre. scriptevent fendas:simdissidentes */
import { BlockVolume, Entity, GameMode, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { distXZ, living, log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { activeProjectiles } from "../combat/projectiles";
import { DISSIDENTES } from "../world/dissidentes_dados";
import { BANDOS, bandosPara, spawnBando } from "../world/enemies";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simdissidentes]", n, x ? "— " + x : ""));
  log("===== SIM (dissidentes) =====");
  const dim = world.getDimension("overworld");
  const o = { x: TEST_ZONE_X - 3000, y: 200, z: TEST_ZONE_Z + 2400 };
  await withArea(dim, "simdis", { x: o.x - 16, y: 199, z: o.z - 16 }, { x: o.x + 16, y: 206, z: o.z + 16 }, async () => {
    for (let dx = -14; dx <= 14; dx++) dim.fillBlocks(new BlockVolume({ x: o.x + dx, y: 199, z: o.z - 14 }, { x: o.x + dx, y: 199, z: o.z + 14 }), "minecraft:stone");
    // muro invisível: a chifrada arremessa, e o alvo caía da plataforma
    for (const [a, b, c, d] of [[-15, -15, 15, -15], [-15, 15, 15, 15], [-15, -14, -15, 14], [15, -14, 15, 14]]) dim.fillBlocks(new BlockVolume({ x: o.x + a, y: 199, z: o.z + b }, { x: o.x + c, y: 206, z: o.z + d }), "minecraft:barrier");
    const p = spawnSimulatedPlayer({ dimension: dim, x: o.x + 0.5, y: 200, z: o.z + 0.5 }, "Cacador" + (system.currentTick % 1000), GameMode.Survival) as unknown as Player;
    await wait(30);
    const hp = () => p.getComponent("minecraft:health")?.currentValue ?? 0;
    for (const [id, d] of Object.entries(DISSIDENTES)) {
      if (d.familia) continue; // 0.16.10: fendas:simfamilias
      for (const e of dim.getEntities({ tags: ["fendas_mob"], location: o, maxDistance: 40 })) e.remove();
      p.addEffect("resistance", 1200, { amplifier: 2, showParticles: false }); // os fortes matam em 1 ou 2 golpes quem está sem armadura
      p.getComponent("minecraft:health")?.resetToMaxValue();
      p.teleport({ x: o.x + 0.5, y: 200, z: o.z + 0.5 });
      await wait(5);
      const e = spawnMob(dim, id, { x: o.x + (d.investida ? 5 : 10.5), y: 200, z: o.z + 0.5 }, { tag: "fendas_teste" }) as Entity | undefined;
      if (!e) {
        check(`${id}: nasce`, false);
        continue;
      }
      const visto = new Set<number>(),
        intrusos = new Set<string>();
      let dano = 0, perto = 99, antes = hp(), voo = 0;
      for (let t = 0; t < 240 && !(dano && visto.has(3)); t += 2) {
        await wait(2);
        if (!living(e)) break;
        for (const x of dim.getEntities({ families: ["monster"], location: o, maxDistance: 40 }))
          if (x.id !== e.id && !x.hasTag("fendas_teste")) {
            intrusos.add(x.typeId);
            x.remove();
          }
        voo = Math.max(voo, activeProjectiles());
        visto.add(Number(e.getProperty("fendas:acao")));
        perto = Math.min(perto, distXZ(e.location, p.location));
        const h = hp();
        if (h < antes) dano += antes - h;
        antes = h;
        if (h < 10) p.getComponent("minecraft:health")?.resetToMaxValue(), (antes = hp());
      }
      const lugar = (x: Entity | Player) => [x.location.x - o.x, x.location.y, x.location.z - o.z].map((v) => v.toFixed(1)).join();
      const fim = living(e) ? `a ${distXZ(e.location, p.location).toFixed(1)} do alvo; ele em ${lugar(e)}, alvo em ${lugar(p)}` : "morreu";
      if (intrusos.size) log("[simdissidentes] intrusos varridos:", id, [...intrusos].join());
      check(`${id}: chega ao alcance`, perto <= d.range + 0.6, perto.toFixed(1));
      check(`${id}: prepara, golpeia e se recupera`, visto.has(3) && ([1, 2].every((q) => visto.has(q)) || [9, 10].every((q) => visto.has(q))), `${[...visto].join(",")} — ${fim}`);
      check(`${id}: acerta o jogador`, dano > 0, `dano ${dano.toFixed(1)} de ${d.dmg}, projéteis ${voo}`);
      if (living(e)) e.applyDamage(9999);
      await wait(4);
      check(`${id}: morre`, !living(e));
    }
    // investida e segundo golpe: o alvo começa longe e depois fica parado perto
    for (const [id, d] of Object.entries(DISSIDENTES)) {
      if (!d.investida) continue;
      for (const e of dim.getEntities({ tags: ["fendas_mob"], location: o, maxDistance: 40 })) e.remove();
      p.addEffect("resistance", 1200, { amplifier: 3, showParticles: false });
      p.teleport({ x: o.x - 11.5, y: 200, z: o.z + 0.5 });
      const e = spawnMob(dim, id, { x: o.x + 5.5, y: 200, z: o.z + 0.5 }, { tag: "fendas_teste" });
      if (!e) continue;
      const visto = new Set<number>();
      let vmax = 0, ant = e.location, danoCorrida = 0, h0 = hp();
      for (let k = 0; k < 700; k += 2) {
        await wait(2);
        if (!living(e)) break;
        const a = Number(e.getProperty("fendas:acao"));
        visto.add(a);
        if (k % 100 === 0) log(`[simdissidentes] t=${k} acao=${a} inimigo ${e.location.x.toFixed(1)},${e.location.y.toFixed(1)},${e.location.z.toFixed(1)} jogador ${p.location.x.toFixed(1)},${p.location.y.toFixed(1)},${p.location.z.toFixed(1)} vida ${hp().toFixed(0)}`);
        if (a === 7) vmax = Math.max(vmax, distXZ(e.location, ant) * 10);
        ant = e.location;
        if (a === 8) danoCorrida += Math.max(0, h0 - hp());
        h0 = hp();
        if (h0 < 12) p.getComponent("minecraft:health")?.resetToMaxValue(), (h0 = hp());
      }
      check(`${id}: investida completa`, [6, 7, 8].every((q) => visto.has(q)) && danoCorrida > 0, `ações ${[...visto].join(",")}, até ${vmax.toFixed(1)} blocos/s, dano ${danoCorrida.toFixed(1)}`);
      if (d.segundo) check(`${id}: usa os dois golpes de perto`, [1, 2, 9, 10].every((q) => visto.has(q)));
      e.remove();
    }
    for (const id of Object.keys(BANDOS)) if (BANDOS[id].comuns.every((q) => q in DISSIDENTES)) {
      const g = spawnBando(dim, id, { x: o.x + 5, y: 200, z: o.z + 5 }, "fendas_teste");
      check(`bando ${id}`, g.length >= 2, g.map((e) => e.typeId.slice(7)).join(","));
      for (const e of g) e.remove();
    }
    log("[simdissidentes] floresta à noite:", bandosPara("minecraft:forest", true).join(","), "| planície de dia:", bandosPara("minecraft:plains", false).join(","));
    (p as unknown as { disconnect(): void }).disconnect();
  });
  log(`===== SIM (dissidentes) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simdissidentes") run().catch((e) => log("===== SIM (dissidentes) FALHOU", String(e)));
});
