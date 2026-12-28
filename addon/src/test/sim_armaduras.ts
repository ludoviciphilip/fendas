/** Armaduras: aparência, forja e habilidades. scriptevent fendas:simarmaduras. Conjunto ainda sem modelo é pulado e contado. */
import { simCabelos } from "./sim_cabelos";
import { EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { getData } from "../core/data";
import { cura } from "../core/cura";
import { dealDamage, health, log, now } from "../core/util";
import { tryDodge } from "../combat/combat";
import { tiroTeste } from "../combat/distancia";
import { getRT } from "../combat/state";
import { HABILIDADE, PECAS, armTeste, atualiza, conjuntoDe, forja, itemDe, kitArmaduras, materialDoChefe, visuaisDe } from "../realm/armaduras";
import { CONJUNTOS, MATERIAIS_CHEFE } from "../realm/armaduras_dados";
import { spawnMob } from "../realm/mobs";
import { LAR_ESPECIAIS } from "../world/dungeons";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const TODOS = 30;

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x: unknown = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simarmaduras]", n, String(x)));
  const dim = world.getDimension("overworld");
  const X = TEST_ZONE_X + 1300, Y = 180, Z = TEST_ZONE_Z + 2200;
  const p = spawnSimulatedPlayer({ dimension: dim, x: X, y: Y + 1, z: Z }, "Cacador" + (now() % 1000), GameMode.Survival) as unknown as Player;
  let q: Player | undefined;
  try {
    dim.runCommand(`tickingarea add ${X - 16} ${Y - 5} ${Z - 16} ${X + 16} ${Y + 5} ${Z + 16} simarm true`);
    await wait(40);
    dim.runCommand(`fill ${X - 12} ${Y - 1} ${Z - 12} ${X + 12} ${Y - 1} ${Z + 12} minecraft:stone`);
    p.teleport({ x: X + 0.5, y: Y, z: Z + 0.5 });
    p.addEffect("resistance", 20000, { amplifier: 1, showParticles: false });
    p.addEffect("saturation", 20000, { amplifier: 1, showParticles: false });
    await wait(20);
    const eq = p.getComponent("minecraft:equippable")!, inv = p.getComponent("minecraft:inventory")!.container!;
    const d = getData(p);
    const prop = (k: string) => Number(p.getProperty(`fendas:arm_${k}`));
    const ids = Object.keys(CONJUNTOS);
    log("[simarmaduras] conjuntos no jogo:", ids.length, "de", TODOS, ids.join(","));

    // ---- aparência
    eq.setEquipment(EquipmentSlot.Head, new ItemStack("minecraft:iron_helmet", 1));
    await wait(8);
    check("ferro aparece no jogador", prop("elmo") === CONJUNTOS.ferro.n, prop("elmo"));
    check("vestir libera a aparência", !!d.visuais?.includes("ferro:elmo"));
    d.aparencia = { elmo: "nada" };
    await wait(8);
    check("dá para esconder o elmo", prop("elmo") === 0);
    d.aparencia = { peito: "ferro" };
    eq.setEquipment(EquipmentSlot.Head, undefined);
    await wait(8);
    check("aparência vale sem nada vestido", prop("peito") === CONJUNTOS.ferro.n && prop("elmo") === 0);
    eq.setEquipment(EquipmentSlot.Chest, new ItemStack("minecraft:elytra", 1));
    await wait(8);
    check("o élitro não é coberto", prop("peito") === 0);
    eq.setEquipment(EquipmentSlot.Chest, undefined);
    d.aparencia = {};

    // ---- cada conjunto: itens existem, vestem, e só o completo tem habilidade
    for (const id of ids) {
      kitArmaduras(p, id);
      await wait(6);
      const vestiu = PECAS.every((k) => prop(k) === CONJUNTOS[id].n);
      const esperado = HABILIDADE[id] ? id : "";
      const cheio = conjuntoDe(p);
      eq.setEquipment(EquipmentSlot.Feet, new ItemStack("minecraft:leather_boots", 1));
      atualiza(p);
      check(`${id}: veste, e a habilidade pede as quatro`, vestiu && cheio === esperado && conjuntoDe(p) === "", `${PECAS.map(prop).join("/")} "${cheio}"`);
    }
    check("todo material tem chefe com arma especial e conjunto", Object.values(MATERIAIS_CHEFE).every((m) => LAR_ESPECIAIS[m.chefe] && materialDoChefe(m.chefe)));

    // ---- corpo e cortes femininos: muda só o desenho
    const comF = ids.filter((id) => CONJUNTOS[id].fem?.length);
    check("os vinte especiais, os três trajes e as sete comuns têm corte feminino", comF.length === 30, comF.join(","));
    const visuais = { rei_sitiado: [1, 2], vidraca: [2, 2], bruxa_pantano: [3, 3] } as Record<string, number[]>;
    const errados = ids.filter((id) => visuaisDe(id, "m").length !== (visuais[id]?.[0] ?? 1) || visuaisDe(id, "f").length !== (visuais[id]?.[1] ?? 1));
    check("cada conjunto tem os visuais certos", !errados.length, errados.join(","));
    const numeros = ids.flatMap((id) => [...visuaisDe(id, "m"), ...visuaisDe(id, "f")]);
    check("nenhum desenho repete número", new Set(numeros).size === numeros.length);
    kitArmaduras(p, "bruxa_pantano", "m3");
    await wait(6);
    check("terceira bruxa masculina", prop("elmo") === visuaisDe("bruxa_pantano", "m")[2] && conjuntoDe(p) === "bruxa_pantano", prop("elmo"));
    for (const id of comF) {
      kitArmaduras(p, id, "f");
      await wait(6);
      const um = PECAS.every((k) => prop(k) === CONJUNTOS[id].fem![0]);
      check(`${id}: corte feminino aparece e a habilidade é a mesma`, um && conjuntoDe(p) === (CONJUNTOS[id].mc ? "" : id) && PECAS.every((k) => !!eq.getEquipment({ elmo: EquipmentSlot.Head, peito: EquipmentSlot.Chest, calca: EquipmentSlot.Legs, bota: EquipmentSlot.Feet }[k])), PECAS.map(prop).join("/"));
    }
    kitArmaduras(p, "rei_sitiado", "f2");
    await wait(6);
    check("segundo vestido da Rainha", prop("peito") === CONJUNTOS.rei_sitiado.fem![1], prop("peito"));
    d.corte = "m";
    await wait(8);
    check("corpo feminino pode usar o corte comum", prop("peito") === CONJUNTOS.rei_sitiado.n, prop("peito"));
    kitArmaduras(p, "ferro", "f");
    await wait(6);
    check("armadura comum também muda de corte", prop("peito") === CONJUNTOS.ferro.fem![0], prop("peito"));
    Object.assign(d, { corpo: undefined, corte: undefined, visual: undefined });

    // ---- cabelos
    fails += await simCabelos(p);

    // ---- forja
    const esp = ids.find((id) => CONJUNTOS[id].material);
    if (esp) {
      inv.clearAll();
      check("sem material não forja", forja(p, esp, "peito") !== "ok" && !inv.getItem(0));
      for (const [it, n] of [[CONJUNTOS[esp].material!, 2], ["minecraft:iron_ingot", 8], ["minecraft:diamond", 4], ["fendas:pena_celeste", 10]] as [string, number][]) inv.addItem(new ItemStack(it, n));
      const ok = forja(p, esp, "peito");
      const sobra = Array.from({ length: inv.size }, (_, i) => inv.getItem(i)?.typeId).filter(Boolean);
      check("forja entrega a peça e gasta tudo", ok === "ok" && sobra.length === 1 && sobra[0] === itemDe(esp, "peito"), `${ok} ${sobra.join(",")}`);
      inv.clearAll();
    }

    // ---- habilidades
    const alvo = async (perto = 2) => {
      dim.getEntities({ tags: ["simarm"] }).forEach((e) => e.remove());
      p.teleport({ x: X + 0.5, y: Y, z: Z + 0.5 });
      health(p)!.resetToMaxValue();
      const e = spawnMob(dim, "bandido_raso", { x: X + 0.5, y: Y, z: Z + 0.5 + perto }, { tag: "fendas_teste", hpmul: 20 })!;
      e.addTag("simarm");
      e.addEffect("weakness", 9999, { amplifier: 5, showParticles: false });
      await wait(12);
      return e;
    };
    const tira = async (e: import("@minecraft/server").Entity, causa: string, tipo?: string) => {
      const h0 = health(e)!.currentValue;
      dealDamage(e, 10, p, causa, tipo);
      const h1 = health(e)!.currentValue;
      await wait(12);
      return (h0 - h1) * 20;
    };
    const flechada = async (e: import("@minecraft/server").Entity) => {
      const f = dim.spawnEntity("minecraft:arrow", { x: X + 8, y: Y + 3, z: Z + 8 });
      const h0 = health(e)!.currentValue;
      e.applyDamage(10, { damagingProjectile: f, damagingEntity: p });
      const h1 = health(e)!.currentValue;
      if (f.isValid) f.remove();
      await wait(12);
      return (h0 - h1) * 20;
    };
    const veste = async (id: string) => {
      const tem = !!CONJUNTOS[id];
      if (tem) kitArmaduras(p, id), await wait(6);
      else log("[simarmaduras] pulado, sem modelo:", id);
      return tem;
    };
    // diário: numa rodada o boneco parou de levar dano sem motivo conhecido
    const efs = (e: import("@minecraft/server").Entity) => e.getEffects().map((x) => `${x.typeId.replace("minecraft:", "")}${x.amplifier}`).join("+") || "nenhum";
    log("[simarmaduras] DIÁRIO", p.name, "modo", p.getGameMode(), "vida", health(p)?.currentValue, "efeitos", efs(p), "classe", d.cls, "povo", d.race, "nível", d.lvl, "| perto:",
      dim.getEntities({ location: p.location, maxDistance: 40 }).map((e) => e.typeId.replace("minecraft:", "")).join(","));
    let anotados = 0;
    const ouve = world.afterEvents.entityHurt.subscribe((ev) => {
      if (anotados++ < 70) log("[simarmaduras] DIÁRIO dano", ev.hurtEntity.typeId, ev.damage.toFixed(2), ev.damageSource.cause, "de", ev.damageSource.damagingEntity?.typeId ?? "ninguém");
    });
    system.runTimeout(() => world.afterEvents.entityHurt.unsubscribe(ouve), 900);
    if (await veste("rei_sitiado")) {
      let e = await alvo();
      const um = await tira(e, "entityAttack");
      const outros = [1, 2, 3, 4].map((k) => spawnMob(dim, "bandido_raso", { x: X - 3 + k, y: Y, z: Z - 3 }, { tag: "fendas_teste", hpmul: 20 })!);
      outros.forEach((o) => o.addTag("simarm"));
      await wait(10);
      const cinco = await tira(e, "entityAttack");
      check("Cerco: mais inimigos, mais dano", cinco > um * 1.1, `${um.toFixed(1)} > ${cinco.toFixed(1)}`);
    }
    if (await veste("samurai_lua")) {
      const e = await alvo();
      const antes = await tira(e, "entityAttack");
      getRT(p).mp = 10;
      getRT(p).st = 100;
      tryDodge(p);
      await wait(1);
      dealDamage(p, 4, e, "entityAttack");
      await wait(1);
      const mp = getRT(p).mp;
      getRT(p).perfectBonusUntil = 0; // só o bônus do conjunto
      const depois = await tira(e, "entityAttack");
      check("Maré de Lua: mana e golpe forte depois da esquiva certa", mp >= 23 && depois > antes * 1.2, `mana ${mp.toFixed(0)}, ${antes.toFixed(1)} > ${depois.toFixed(1)}`);
    }
    if (await veste("rosa_negra")) {
      const e = await alvo();
      const h0 = health(e)!.currentValue;
      dealDamage(p, 6, e, "entityAttack");
      await wait(1);
      const v0 = health(p)!.currentValue;
      await wait(50);
      check("Espinhos: quem bate sangra e a vida volta", health(e)!.currentValue < h0 - 0.2 && health(p)!.currentValue > v0 + 1, `inimigo ${((h0 - health(e)!.currentValue) * 20).toFixed(1)}, vida ${v0.toFixed(1)} > ${health(p)!.currentValue.toFixed(1)}`);
    }
    if (await veste("sol_morto")) {
      const e = await alvo();
      for (let i = 0; i < 4; i++) dealDamage(p, 8, e, "entityAttack"), await wait(12);
      const q0 = armTeste.calor.get(p.id) ?? 0;
      const h0 = health(e)!.currentValue;
      getRT(p).heavyUntil = now() + 8;
      dealDamage(e, 1, p, "entityAttack");
      await wait(20);
      check("Calor Guardado: apanha, acumula e explode no pesado", q0 >= 6 && !armTeste.calor.get(p.id) && (h0 - health(e)!.currentValue) * 20 > q0 * 0.5, `calor ${q0.toFixed(1)}, tirou ${((h0 - health(e)!.currentValue) * 20).toFixed(1)}`);
    }
    if (await veste("cacador")) {
      const e = await alvo(4);
      const antes = await flechada(e);
      getRT(p).st = 100;
      tryDodge(p);
      await wait(14);
      const depois = await flechada(e);
      const terceiro = await flechada(e);
      check("Revoar: um tiro forte depois da esquiva, e só um", depois > antes * 1.3 && terceiro < antes * 1.1, `${antes.toFixed(1)} > ${depois.toFixed(1)} > ${terceiro.toFixed(1)}`);
    }
    if (await veste("catedral")) {
      q = spawnSimulatedPlayer({ dimension: dim, x: X + 3, y: Y, z: Z }, "Questeiro" + (now() % 1000), GameMode.Survival) as unknown as Player;
      await wait(20);
      health(q)!.setCurrentValue(8);
      const h0 = health(q)!.currentValue;
      cura(p, 6);
      const h1 = health(q)!.currentValue;
      check("Coro: a cura alcança o amigo", h1 - h0 > 3 && h1 - h0 < 4, `${h0} > ${h1}`);
    }
    if (await veste("inverno")) {
      const e = await alvo(1.8);
      const nivel: string[] = [];
      let max = -1, perto = 0;
      for (let k = 0; k < 7; k++) {
        await wait(10);
        const dist = Math.hypot(e.location.x - p.location.x, e.location.z - p.location.z);
        const a = e.getEffect("slowness")?.amplifier ?? -1;
        max = Math.max(max, a);
        if (dist < 3.5) perto++;
        nivel.push(`${dist.toFixed(1)}:${a}`);
        // os golpes dele empurram o boneco: volta para perto
        if (dist > 2.5) e.teleport({ x: p.location.x, y: p.location.y, z: p.location.z + 1.8 });
      }
      check("Geada Viva: deixa lento aos poucos", max >= 1 && max <= 2, `conjunto "${conjuntoDe(p)}", perto ${perto}/7, distância:nível ${nivel.join(" ")}`);
    }
    if (await veste("colosso")) {
      const e = await alvo();
      // mesmo golpe, com e sem o conjunto completo, e empurrão de verdade
      const leva = async (dano: number) => {
        p.teleport({ x: X + 0.5, y: Y, z: Z + 0.5 });
        health(p)!.resetToMaxValue();
        await wait(14);
        const l0 = { ...p.location }, h0 = health(p)!.currentValue;
        dealDamage(p, dano, e, "entityAttack");
        const foi = h0 - health(p)!.currentValue;
        await wait(12);
        return { foi, andou: Math.hypot(p.location.x - l0.x, p.location.z - l0.z) };
      };
      const pedra = await leva(12);
      getRT(p).st = 60;
      tryDodge(p);
      const gasto = 60 - getRT(p).st;
      await wait(30);
      eq.setEquipment(EquipmentSlot.Feet, new ItemStack("minecraft:netherite_boots", 1));
      await wait(6);
      const solto = await leva(12);
      check("Raiz de Pedra: sofre menos, quase não é empurrado, esquiva cara", pedra.foi < solto.foi * 0.88 && pedra.andou < solto.andou * 0.6 && gasto > 28, `dano ${pedra.foi.toFixed(2)} contra ${solto.foi.toFixed(2)}, andou ${pedra.andou.toFixed(2)} contra ${solto.andou.toFixed(2)}, esquiva ${gasto.toFixed(0)}`);
      // o bandido perto acerta o boneco por conta própria, e o jogo desconta esse golpe do seguinte: vale a medida com ele longe
      const medida: Record<string, number> = {};
      let meu = false, intrusos: string[] = [];
      const ouve = world.afterEvents.entityHurt.subscribe((ev) => {
        if (ev.hurtEntity.id === p.id && !meu) intrusos.push(`${system.currentTick}:${ev.damage.toFixed(1)}`);
      });
      for (const longe of [false, true]) {
        const linha: string[] = [];
        for (const k of ["ferro", "diamante", "netherite", "cacador", "samurai_lua", "inverno"]) {
          kitArmaduras(p, k);
          if (longe) e.addEffect("slowness", 9999, { amplifier: 250, showParticles: false }), e.teleport({ x: X + 0.5, y: Y, z: Z + 10.5 });
          p.teleport({ x: X + 0.5, y: Y, z: Z + 0.5 });
          await wait(20);
          health(p)!.resetToMaxValue();
          const h0 = health(p)!.currentValue, t = system.currentTick, antes = intrusos.filter((q) => t - Number(q.split(":")[0]) <= 12);
          meu = true;
          dealDamage(p, 20, e, "entityAttack");
          const foi = h0 - health(p)!.currentValue;
          await wait(2);
          meu = false;
          if (longe) medida[k] = foi;
          linha.push(`${k} ${foi.toFixed(2)}${antes.length ? ` (intruso ${antes.map((q) => `${t - Number(q.split(":")[0])}t ${q.split(":")[1]}`).join(" ")})` : ""}`);
          await wait(12);
        }
        log(`[simarmaduras] GOLPE DE 20, bandido ${longe ? "longe" : "perto"}:`, linha.join(", "));
      }
      world.afterEvents.entityHurt.unsubscribe(ouve);
      check("especiais protegem entre o ferro e o netherite", medida.cacador < medida.ferro && medida.samurai_lua < medida.ferro && medida.inverno <= medida.diamante * 1.03 && medida.inverno >= medida.netherite * 0.95);
    }
    if (await veste("dragao")) {
      const e = await alvo();
      const cheio = await tira(e, "entityAttack");
      health(p)!.setCurrentValue(health(p)!.effectiveMax * 0.3);
      dealDamage(e, 10, p, "entityAttack");
      await wait(4);
      check("Última Brasa: queima com pouca vida", !!e.getComponent("minecraft:onfire"), cheio.toFixed(1));
    }
    if (await veste("pistoleiro")) {
      inv.setItem(0, new ItemStack("fendas:pistola", 1));
      p.selectedSlotIndex = 0;
      await wait(4);
      const K = tiroTeste.k(p, "fendas:pistola");
      tiroTeste.carga.set(K, 0);
      getRT(p).st = 100;
      getRT(p).dodgeUntil = 0;
      tryDodge(p);
      await wait(2);
      check("Dedo Leve: a esquiva põe uma bala", tiroTeste.carga.get(K) === 1, tiroTeste.carga.get(K));
    }
  } catch (e) {
    fails++;
    log("ERRO [simarmaduras]", String(e), (e as Error)?.stack ?? "");
  }
  dim.getEntities({ tags: ["simarm"] }).forEach((e) => e.remove());
  try {
    dim.runCommand("tickingarea remove simarm");
  } catch {}
  for (const x of [p, q]) (x as unknown as { disconnect(): void } | undefined)?.disconnect();
  log(`===== SIM (armaduras) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simarmaduras") void run();
});
