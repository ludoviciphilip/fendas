/** Cinzas da espadona: cada uma faz o que a descrição promete. scriptevent fendas:simespadona */
import { Entity, EntityDamageCause, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { castSelected, enemiesAlong, rayReach } from "../classes/abilities";
import { espadonaTeste } from "../classes/espadona";
import { launch } from "../combat/projectiles";
import { SKILLS, engrave } from "../build/memory";
import { lastAct } from "../combat/anim";
import { getMarks } from "../combat/combat";
import { dispara, tiroTeste } from "../combat/distancia";
import { getRT, maxSt, setClass } from "../combat/state";
import { TIROS, maoQuente } from "../combat/tiro_dados";
import { getData } from "../core/data";
import { dealDamage, distXZ, health, log } from "../core/util";
import { couracaDe } from "../realm/faixas";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simespadona]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 1300, 220, TEST_ZONE_Z + 500];
  let q: Player | undefined;
  let parar = () => {};
  try {
    await withArea(dim, "simespadona", { x: X - 16, y: Y - 2, z: Z - 16 }, { x: X + 16, y: Y + 12, z: Z + 16 }, async () => {
      await wait(20);
      const pronto = () => [[-14, -14], [-14, 14], [14, -14], [14, 14], [0, 0]].every(([x, z]) => {
        try {
          return !!dim.getBlock({ x: X + x, y: Y - 1, z: Z + z });
        } catch {
          return false;
        }
      });
      for (let i = 0; i < 60 && !pronto(); i++) await wait(10);
      check("terreno carregado", pronto());
      for (let x = -14; x <= 14; x++) for (let z = -14; z <= 14; z++) dim.getBlock({ x: X + x, y: Y - 1, z: Z + z })?.setType("minecraft:stone");
      const s = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z - 6 }, "Cacador" + (system.currentTick % 1000), GameMode.Survival);
      const p = (q = s as unknown as Player);
      await wait(20);
      setClass(p, "guerreiro");
      const d = getData(p);
      const r = getRT(p);
      for (const k of Object.keys(d.attr)) (d.attr as Record<string, number>)[k] = 20;
      const eq = p.getComponent("minecraft:equippable")!;
      const firme = () => p.addEffect("resistance", 400, { amplifier: 4, showParticles: false });
      const limpa = () => {
        for (const e of dim.getEntities({ tags: ["fendas_teste"], location: { x: X, y: Y, z: Z }, maxDistance: 50 })) e.remove();
      };
      const mul = (e: Entity) => Number(e.getDynamicProperty("fendas:hpmul") ?? 1);
      const cria = (x: number, z: number, kind = "sentinela") => {
        const e = spawnMob(dim, kind, { x: X + 0.5 + x, y: Y, z: Z - 6 + z }, { tag: "fendas_teste" })!;
        e.addEffect("slowness", 4000, { amplifier: 10, showParticles: false });
        e.addEffect("weakness", 4000, { amplifier: 10, showParticles: false });
        return e;
      };
      /** arma na mão, alvos em volta, e a Cinza sai */
      const usa = async (id: string, arma: string, onde: [number, number][], ticks: number, antes?: (L: Entity[]) => void) => {
        limpa();
        firme();
        const it = new ItemStack(arma, 1);
        engrave(it, id, id);
        eq.setEquipment(EquipmentSlot.Mainhand, it);
        p.teleport({ x: X + 0.5, y: Y, z: Z - 6 });
        await wait(3);
        const L = onde.map(([x, z]) => cria(x, z));
        await wait(8);
        if (L[0]) s.lookAtLocation({ x: L[0].location.x, y: Y + 1.2, z: L[0].location.z });
        await wait(5);
        r.cd.clear();
        Object.assign(r, { st: maxSt(d), exhaustedUntil: 0, livreEm: 0, dodgeUntil: 0 });
        d.abilSel = { ...(d.abilSel ?? {}), arma: id };
        antes?.(L);
        const h0 = L.map((e) => health(e)!.currentValue), m = L.map(mul), p0 = L.map((e) => distXZ(e.location, p.location));
        let alto = 0, vfxs = 0, perto = 99, junto = 99;
        const alvo0 = L[0] ? { ...L[0].location } : undefined;
        castSelected(p);
        for (let i = 0; i < ticks; i++) {
          await wait(1);
          for (const e of L) if (e.isValid) alto = Math.max(alto, e.location.y - Y);
          if (L[0]?.isValid) junto = Math.min(junto, distXZ(L[0].location, p.location));
          if (alvo0) perto = Math.min(perto, distXZ(p.location, alvo0));
          if (i % 3 === 0) vfxs = Math.max(vfxs, dim.getEntities({ families: ["fendas_vfx"] }).length);
        }
        return { L, foi: L.map((e, i) => (h0[i] - (e.isValid ? (health(e)?.currentValue ?? 0) : 0)) * m[i]), p0, p1: L.map((e) => (e.isValid ? distXZ(e.location, p.location) : 0)), alto, vfxs, perto, junto, z: p.location.z - (Z - 6), usou: r.cd.has(id) };
      };
      const S = "minecraft:iron_sword", A = "minecraft:iron_axe", G = "fendas:adaga_ferro", H = "fendas:alabarda_ferro", M = "fendas:maca_ferro", LA = "fendas:gale_spear", TR = "minecraft:trident", MO = "fendas:mosquete";
      // de noite nascem zumbis na plataforma e empurram o boneco
      const varre = system.runInterval(() => {
        for (const e of dim.getEntities({ families: ["monster"], location: { x: X, y: Y, z: Z }, maxDistance: 50 })) if (!e.hasTag("fendas_teste")) e.remove();
      }, 4);
      parar = () => system.clearRun(varre);
      const danos: string[] = [];
      const fere = async (id: string, arma: string, onde: [number, number][], ticks: number, clipe: string, quantos: number, extra?: (x: Awaited<ReturnType<typeof usa>>) => [boolean, string]) => {
        const x = await usa(id, arma, onde, ticks);
        const pegos = x.foi.filter((v) => v > 1).length;
        const [ok, txt] = extra ? extra(x) : [true, ""];
        danos.push(`${id} ${x.foi[0].toFixed(1)}`);
        check(`${SKILLS[id].weapon} ${id}`, x.usou && pegos >= quantos && ok && x.vfxs >= 1 && lastAct.get(p.id) === clipe, `dano ${x.foi.map((v) => v.toFixed(1)).join("/")}; ${txt} até ${x.vfxs} efeitos; ${lastAct.get(p.id)}`);
        await wait(12);
      };

      const E = "fendas:espadona_ferro";
      const limpo = async (id: string, onde: [number, number][], kind = "sentinela") => {
        limpa();
        firme();
        const it = new ItemStack(E, 1);
        engrave(it, id, id);
        eq.setEquipment(EquipmentSlot.Mainhand, it);
        p.teleport({ x: X + 0.5, y: Y, z: Z - 6 });
        await wait(3);
        const L = onde.map(([x, z]) => cria(x, z, kind));
        await wait(8);
        s.lookAtLocation({ x: X + 0.5, y: Y + 1.2, z: Z });
        await wait(5);
        health(p)!.resetToMaxValue();
        r.cd.clear();
        Object.assign(r, { st: maxSt(d), exhaustedUntil: 0, livreEm: 0, dodgeUntil: 0 });
        d.abilSel = { ...(d.abilSel ?? {}), arma: id };
        return L;
      };
      const levou = async (de: Entity, v = 8, em: Player = p) => {
        em.removeEffect("resistance");
        await wait(11);
        health(em)!.resetToMaxValue();
        const h0 = health(em)!.currentValue;
        dealDamage(em, v, de, "entityAttack");
        await wait(1);
        return h0 - health(em)!.currentValue;
      };
      // ---- muralha: frente quase nada, costas inteiro, amigo atrás protegido, arranque no fim ----
      {
        const [f, c] = await limpo("muralha", [[0, 4], [0, -4]]);
        const solto = await levou(f);
        castSelected(p);
        await wait(10);
        const frente = await levou(f);
        const costas = await levou(c);
        const g = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z - 7.6 }, "Andarilho" + (system.currentTick % 1000), GameMode.Survival) as unknown as Player;
        await wait(12);
        r.cd.clear();
        await wait(20);
        const h0 = health(f)!.effectiveMax, z0 = Z - 2;
        const gs = await levou(f, 8, g);
        Object.assign(r, { st: maxSt(d), exhaustedUntil: 0, livreEm: 0 });
        r.cd.clear();
        // o primeiro arranque jogou o inimigo longe
        f.teleport({ x: X + 0.5, y: Y, z: Z - 2 });
        health(f)!.resetToMaxValue();
        castSelected(p);
        await wait(10);
        const gp = await levou(f, 8, g);
        await wait(34);
        check("muralha: segura a frente, não as costas", frente < solto * 0.25 && costas > solto * 0.7, `solto ${solto.toFixed(1)}, frente ${frente.toFixed(1)}, costas ${costas.toFixed(1)}`);
        check("muralha: protege quem está atrás", gp < gs * 0.6, `${gs.toFixed(1)} > ${gp.toFixed(1)}`);
        check("muralha: o arranque fere e empurra", h0 > (health(f)?.currentValue ?? 0) && f.location.z > z0 + 0.8, `andou ${(f.location.z - z0).toFixed(1)}`);
        danos.push(`muralha ${((h0 - (health(f)?.currentValue ?? 0)) * mul(f)).toFixed(1)}`);
        (g as unknown as { disconnect(): void }).disconnect();
      }
      // ---- rebatida: voa, fere quem encontra, e apanha de novo na parede ----
      await fere("rebatida", E, [[0, 2.6], [0, 7]], 40, "arte_rebatida", 2, (x) => [x.p1[0] > 6.5, `o primeiro foi parar a ${x.p1[0].toFixed(1)};`]);
      const livre = Number(danos[danos.length - 1].split(" ")[1]);
      const muro = (tipo: string) => {
        for (let x = -3; x <= 3; x++) for (let y = 0; y < 5; y++) dim.getBlock({ x: X + x, y: Y + y, z: Z + 1 })?.setType(tipo);
      };
      muro("minecraft:stone");
      await fere("rebatida", E, [[0, 2.6]], 40, "arte_rebatida", 1);
      {
        const v = Number(danos.pop()!.split(" ")[1]);
        check("rebatida: a parede fere de novo", v > livre * 1.3, `${livre} livre, ${v} na parede`);
      }
      // ---- aríete: com parede e sem ----
      await fere("ariete", E, [[0, 3]], 44, "arte_ariete", 1);
      const comMuro = Number(danos.pop()!.split(" ")[1]);
      muro("minecraft:air");
      await fere("ariete", E, [[0, 3], [0.8, 4.5]], 44, "arte_ariete", 2, (x) => [x.z > 5, `correu ${x.z.toFixed(1)};`]);
      check("ariete: na parede, muito mais dano", comMuro >= 49.9 || comMuro > Number(danos[danos.length - 1].split(" ")[1]) * 1.5, `${danos[danos.length - 1]} livre, ${comMuro} na parede`);
      // ---- enterro: preso e mais frágil; chefe solta logo ----
      {
        const [e] = await limpo("enterro", [[0, 2.8]]);
        const bate = async () => {
          await wait(12);
          health(e)!.resetToMaxValue();
          const h0 = health(e)!.currentValue;
          dealDamage(e, 4, p, "entityAttack");
          await wait(1);
          return (h0 - health(e)!.currentValue) * mul(e);
        };
        const antes = await bate();
        await wait(10);
        r.cd.clear();
        const h0 = health(e)!.currentValue;
        castSelected(p);
        await wait(20);
        danos.push(`enterro ${((h0 - health(e)!.currentValue) * mul(e)).toFixed(1)}`);
        const q = { ...e.location };
        try {
          e.applyKnockback({ x: 0, z: 3 }, 0.3);
        } catch {}
        const preso = await bate();
        await wait(8);
        const saiu = distXZ(e.location, q);
        check("enterro: preso, não sai do lugar e sofre 25% a mais", saiu < 1 && Math.abs(preso / antes - 1.25) < 0.08, `saiu ${saiu.toFixed(1)}; ${antes.toFixed(1)} > ${preso.toFixed(1)}`);
        await wait(70);
        check("enterro: termina", !espadonaTeste.covas.has(e.id));
      }
      // ---- teimosia: cada golpe levado fortalece o próximo ----
      {
        const [e] = await limpo("teimosia", [[0, 3]]);
        const bate = async () => {
          await wait(12);
          health(e)!.resetToMaxValue();
          const h0 = health(e)!.currentValue;
          dealDamage(e, 4, p, "entityAttack");
          await wait(1);
          return (h0 - health(e)!.currentValue) * mul(e);
        };
        const a = await bate();
        const v0 = await levou(e, 5);
        castSelected(p);
        await wait(16);
        const v1 = await levou(e, 5);
        for (let i = 0; i < 5; i++) await levou(e, 5);
        const b = await bate();
        await wait(2);
        const c = await bate();
        check("teimosia: sofre 20% menos", Math.abs(v1 / v0 - 0.8) < 0.08, `${v0.toFixed(1)} > ${v1.toFixed(1)}`);
        check("teimosia: o próximo golpe dobra, e só ele", Math.abs(b / a - 2) < 0.12 && Math.abs(c / a - 1) < 0.08, `${a.toFixed(1)} > ${b.toFixed(1)} > ${c.toFixed(1)}`);
        espadonaTeste.teimosos.clear();
        firme();
      }
      await fere("horizonte", E, [[0, 7], [-6, 1], [5, 4]], 44, "arte_horizonte", 3);
      {
        const [e] = await limpo("horizonte", [[0, -4]]);
        const h0 = health(e)!.currentValue;
        castSelected(p);
        await wait(40);
        check("horizonte: não acerta as costas", health(e)!.currentValue === h0);
      }
      // ---- todo golpe comum varre a frente ----
      {
        const L = await limpo("horizonte", [[0, 3], [1.6, 3], [-1.6, 3]]);
        // nascem virados para qualquer lado, e golpe pelas costas dá 50% a mais: todos de frente para o jogador
        for (const e of L) e.teleport(e.location, { facingLocation: p.location });
        await wait(1);
        const h0 = L.map((e) => health(e)!.currentValue);
        Object.assign(r, { comboStep: 0, correuEm: -9999, dodgeStartTick: -9999, carga: 0, fila: undefined });
        s.attack();
        await wait(22);
        const v = L.map((e, i) => (h0[i] - (health(e)?.currentValue ?? 0)) * mul(e));
        check("golpe leve varre a frente", v.every((x) => x > 1) && v[1] < v[0], v.map((x) => x.toFixed(1)).join("/"));
      }
      log("[simespadona] DANO com 20 em tudo:", danos.join(", "));
      limpa();
    });
  } catch (e) {
    fails++;
    log("ERRO [simespadona]", String(e), (e as Error).stack ?? "");
  }
  parar();
  try {
    for (const e of dim.getEntities({ tags: ["fendas_teste"], location: { x: X, y: Y, z: Z }, maxDistance: 60 })) e.remove();
    (q as unknown as { disconnect(): void })?.disconnect();
  } catch {}
  log(`===== SIM (espadona) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simespadona") void run();
});
