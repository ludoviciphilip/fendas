/** Faixas de dificuldade: luta de verdade com personagem novo e no nível 20. scriptevent fendas:simfaixas */
import { EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { getMarks } from "../combat/combat";
import { getRT, maxSt, setClass } from "../combat/state";
import { getData } from "../core/data";
import { dealDamage, health, log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { ALVOS, couracaDe, ehForte, faixaDe } from "../realm/faixas";
import { MOBS, spawnMob } from "../realm/mobs";
import { AFINIDADES, sabido } from "../realm/afinidades";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simfaixas]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 700, 220, TEST_ZONE_Z + 500];
  let q: Player | undefined;
  try {
    await withArea(dim, "simfaixas", { x: X - 10, y: Y - 2, z: Z - 10 }, { x: X + 10, y: Y + 6, z: Z + 10 }, async () => {
      await wait(20);
      for (let x = -8; x <= 8; x++) for (let z = -8; z <= 8; z++) dim.getBlock({ x: X + x, y: Y - 1, z: Z + z })?.setType("minecraft:stone");
      const s = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z - 3.5 }, "Andarilho" + (system.currentTick % 1000), GameMode.Survival);
      const p = (q = s as unknown as Player);
      await wait(20);
      setClass(p, "guerreiro");
      const d = getData(p);
      const r = getRT(p);
      const eq = p.getComponent("minecraft:equippable")!;
      /** golpes leves em sequência; devolve quantos seriam precisos para matar, com a postura sempre inteira */
      const luta = async (kind: string, arma: string, attr: number) => {
        d.attr.for = d.attr.des = attr;
        eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack(arma, 1));
        const e = spawnMob(dim, kind, { x: X + 0.5, y: Y, z: Z + 0.5 }, { tag: "fendas_teste" })!;
        e.addEffect("slowness", 2000, { amplifier: 10, showParticles: false });
        await wait(12);
        const mul = Number(e.getDynamicProperty("fendas:hpmul"));
        const vida = (health(e)?.effectiveMax ?? 0) * mul;
        let soma = 0, n = 0;
        for (let i = 0; i < 9 && e.isValid; i++) {
          p.addEffect("resistance", 60, { amplifier: 4, showParticles: false });
          health(e)?.resetToMaxValue();
          getMarks(e).post = 0;
          getMarks(e).stunUntil = 0;
          const l = e.location;
          p.teleport({ x: l.x, y: Y, z: l.z - 2.3 });
          await wait(3);
          s.lookAtLocation({ x: l.x, y: Y + 1, z: l.z });
          Object.assign(r, { st: maxSt(d), exhaustedUntil: 0, livreEm: 0, fila: undefined, correuEm: -9999, dodgeStartTick: -9999, weakUntil: 0 });
          const h0 = health(e)?.currentValue ?? 0;
          s.attack();
          await wait(16);
          const tirou = h0 - (e.isValid ? (health(e)?.currentValue ?? 0) : 0);
          if (tirou > 0) (soma += tirou * mul), n++;
        }
        if (e.isValid) e.remove();
        await wait(5);
        return { golpes: n ? vida / (soma / n) : Infinity, medio: n ? soma / n : 0, n, vida };
      };
      const metas: [string, [number, number], [number, number]][] = [
        ["bandido_raso", [2, 4], [0.5, 2]],
        ["urso_musgo", [9, 24], [3, 8]],
        ["oco_colosso", [35, 110], [10, 26]],
        ["rei_sitiado", [147, 652], [36, 106]], // vida 460 -> 750 na 0.16.12 (Luis): os limites sobem na mesma proporção
      ];
      for (const [k, novo, forte] of metas) {
        const a = await luta(k, "minecraft:iron_sword", 3);
        const b = await luta(k, "minecraft:diamond_sword", 20);
        const txt = `vida ${a.vida.toFixed(0)}; novo ${a.golpes.toFixed(1)} golpes (${a.medio.toFixed(1)} cada, ${a.n} medidos); nível 20 ${b.golpes.toFixed(1)} (${b.medio.toFixed(1)}, ${b.n})`;
        check(`faixa ${k}`, a.golpes >= novo[0] && a.golpes <= novo[1] && b.golpes >= forte[0] && b.golpes <= forte[1], txt);
      }
      // couraça: some com a postura quebrada; técnica fura metade
      d.attr.for = d.attr.des = 3;
      const c = spawnMob(dim, "oco_colosso", { x: X + 0.5, y: Y, z: Z + 4.5 }, { tag: "fendas_teste" })!;
      c.addEffect("slowness", 2000, { amplifier: 10, showParticles: false });
      await wait(12);
      p.addEffect("resistance", 2000, { amplifier: 4, showParticles: false }); // o Colosso fica solto ao lado dele por vários segundos
      let morreu = "";
      const obs = world.afterEvents.entityDie.subscribe((ev) => {
        if (ev.deadEntity.id === p.id) morreu = `${ev.damageSource.cause} de ${ev.damageSource.damagingEntity?.typeId ?? "ninguém"}`;
      });
      const mul = Number(c.getDynamicProperty("fendas:hpmul"));
      const tira = async (causa: string, atordoado: boolean) => {
        await wait(14);
        getMarks(c).stunUntil = atordoado ? system.currentTick + 5 : 0;
        const h0 = health(c)!.currentValue;
        dealDamage(c, 8, p, causa);
        await wait(1);
        return (h0 - health(c)!.currentValue) * mul;
      };
      for (const [tipo, quer] of [["tempestade", 8 * 1.4 - 1], ["distancia", 8 * 0.65 - 2], ["gelo", 6]] as [string, number][]) {
        await wait(14);
        getMarks(c).stunUntil = 0;
        const h0 = health(c)!.currentValue;
        dealDamage(c, 8, p, "magic", tipo);
        await wait(1);
        const foi = (h0 - health(c)!.currentValue) * mul;
        check(`Colosso contra ${tipo}`, Math.abs(foi - quer) < 0.6, `${foi.toFixed(1)}, esperado ${quer.toFixed(1)}`);
      }
      check("o jogador guarda o que descobriu", ["+tempestade", "-distancia"].every((x) => getData(p).afin?.oco_colosso?.includes(x)) && sabido(p, c).includes("Tempestade"), sabido(p, c));
      const semInimigo = Object.keys(AFINIDADES).filter((k) => k !== "zefira" && !k.startsWith("experimento_") && !k.startsWith("reitor_") && !k.startsWith("ator_") && !(k in MOBS));
      const semFraqueza = Object.keys(ALVOS).filter((k) => !AFINIDADES[k === "experimento" ? "experimento_fogo" : k]?.fraco.length);
      check("toda afinidade é de inimigo que existe", !semInimigo.length, semInimigo.join());
      check("todo forte tem fraqueza", !semFraqueza.length, semFraqueza.join());
      const [inteira, quebrada, tecnica] = [await tira("entityAttack", false), await tira("entityAttack", true), await tira("magic", false)]; // físico no Colosso: 8 x 0,8
      check("postura quebrada abre a couraça", quebrada > inteira + 3, `${inteira.toFixed(1)} > ${quebrada.toFixed(1)}`);
      check("técnica fura metade da couraça", Math.abs(tecnica - 4.4) < 0.6, tecnica.toFixed(1));
      check("faixas e couraça do Colosso", faixaDe(c) === "elite" && couracaDe(c) === 4 && ehForte(c) && c.hasTag("fendas_perigo"));
      c.remove();
      const bd = spawnMob(dim, "bandido_raso", { x: X + 0.5, y: Y, z: Z + 4.5 }, { tag: "fendas_teste" })!;
      check("bandido é comum e pode ser executado", !ehForte(bd) && couracaDe(bd) === 0);
      bd.remove();
      world.afterEvents.entityDie.unsubscribe(obs);
      check("o boneco chega vivo à medida de dano recebido", !morreu && (health(p)?.currentValue ?? 0) > 0, morreu);
      // o quanto eles machucam: um quarto do golpe por vez, para ninguém morrer no meio da medida
      p.removeEffect("resistance");
      p.teleport({ x: X + 7.5, y: Y, z: Z + 7.5 });
      const levou: Record<string, number[]> = {};
      d.attr.vig = 6;
      for (const mat of ["", "iron", "diamond", "netherite"]) {
        for (const [slot, peca] of [[EquipmentSlot.Head, "helmet"], [EquipmentSlot.Chest, "chestplate"], [EquipmentSlot.Legs, "leggings"], [EquipmentSlot.Feet, "boots"]] as [EquipmentSlot, string][]) eq.setEquipment(slot, mat ? new ItemStack(`minecraft:${mat}_${peca}`, 1) : undefined);
        await wait(10);
        for (const [k, dmg] of [["bandido_raso", 4], ["urso_musgo", 10], ["oco_colosso", 14], ["rei_sitiado", 16]] as [string, number][]) {
          const e = spawnMob(dim, k, { x: X - 7, y: Y, z: Z - 7 }, { tag: "fendas_teste" })!;
          e.addEffect("slowness", 2000, { amplifier: 10, showParticles: false });
          p.teleport({ x: X + 4.5, y: Y, z: Z + 4.5 }); // cada golpe empurra: sem isto, ele cai da plataforma
          await wait(14);
          health(p)!.resetToMaxValue();
          const h0 = health(p)!.currentValue;
          const deu = dealDamage(p, dmg / 4, e, "entityAttack");
          if (!deu) log("[simfaixas] recusado:", mat, k, "vida", h0, "inimigo vivo", e.isValid && (health(e)?.currentValue ?? 0) > 0, "jogador em", JSON.stringify(p.location), "efeitos", p.getEffects().map((q) => q.typeId + q.amplifier).join());
          const foi = (h0 - (health(p)?.currentValue ?? 0)) * 4;
          (levou[mat || "sem"] ??= []).push(foi);
          e.remove();
          await wait(12);
        }
        log("[simfaixas] DANO RECEBIDO", mat || "sem armadura", "bandido/urso/colosso/rei:", levou[mat || "sem"].map((x) => x.toFixed(1)).join(" "), "de", (health(p)?.effectiveMax ?? 0).toFixed(0));
      }
      check("armadura protege dos inimigos do Fendas", levou.iron[2] < levou.sem[2] * 0.6 && levou.diamond[2] < levou.iron[2] * 0.8, `Colosso: sem ${levou.sem[2].toFixed(1)}, ferro ${levou.iron[2].toFixed(1)}, diamante ${levou.diamond[2].toFixed(1)}`);
      check("todo alvo da tabela nasce com a vida certa", Object.entries(ALVOS).every(([k, [, v]]) => {
        if (k === "zefira") return true;
        const e = spawnMob(dim, k, { x: X + 0.5, y: Y + 1, z: Z + 0.5 }, { tag: "fendas_teste" });
        const ok = !!e && Math.abs((health(e)?.effectiveMax ?? 0) * Number(e.getDynamicProperty("fendas:hpmul")) - v) < 1;
        if (!ok) log("[simfaixas] vida errada", k);
        e?.remove();
        return ok;
      }));
    });
  } catch (e) {
    fails++;
    log("ERRO [simfaixas]", String(e), (e as Error).stack ?? "");
  }
  try {
    for (const e of dim.getEntities({ tags: ["fendas_teste"], location: { x: X, y: Y, z: Z }, maxDistance: 40 })) e.remove();
    (q as unknown as { disconnect(): void })?.disconnect();
  } catch {}
  log(`===== SIM (faixas) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simfaixas") void run();
});
