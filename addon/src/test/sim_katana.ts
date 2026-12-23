/** Cinzas da katana: cada uma faz o que a descrição promete. scriptevent fendas:simkatana */
import { Entity, EntityDamageCause, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { castSelected, enemiesAlong, rayReach } from "../classes/abilities";
import { cinzas5Teste } from "../classes/cinzas5";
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
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simkatana]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 1420, 220, TEST_ZONE_Z + 500];
  let q: Player | undefined;
  let parar = () => {};
  try {
    await withArea(dim, "simkatana", { x: X - 16, y: Y - 2, z: Z - 16 }, { x: X + 16, y: Y + 12, z: Z + 16 }, async () => {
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
        const furos = () => {
          let n = 0;
          let onde = "";
          for (let x = -14; x <= 14; x++) for (let z = -14; z <= 14; z++) {
            const b = dim.getBlock({ x: X + x, y: Y - 1, z: Z + z });
            if (b?.typeId !== "minecraft:stone") n++, (onde = `${x},${z} ${b?.typeId}`);
          }
          return `${n} furos ${onde}`;
        };
        log("[chao] antes", id, furos(), "p", p.location.y.toFixed(1), L.map((e) => e.location.y.toFixed(1)).join());
        castSelected(p);
        for (let i = 0; i < ticks; i++) {
          await wait(1);
          if (i % 6 === 0) log("[chao]", i, furos().slice(0, 40), "p", p.location.x.toFixed(1), p.location.y.toFixed(1), p.location.z.toFixed(1), L.map((e) => (e.isValid ? `${e.location.x.toFixed(1)}/${e.location.y.toFixed(1)}/${e.location.z.toFixed(1)}` : "x")).join(" "));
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

      const K = "fendas:katana_ferro", N = "fendas:noctambula";
      await fere("saque_relampago", K, [[0, 4], [0, 6]], 36, "arte_saque", 2, (x) => [x.z > 5.5, `atravessou até ${x.z.toFixed(1)};`]);
      await fere("flores_aco", K, [[0, 6], [1.5, 7]], 50, "arte_flores", 2);
      {
        const pouco = danos[danos.length - 1];
        d.attr.int = 5;
        await fere("flores_aco", K, [[0, 6]], 50, "arte_flores", 1);
        d.attr.int = 20;
        const [a, b] = [pouco, danos.pop()!].map((v) => Number(v.split(" ")[1]));
        check("flores_aco cresce com Inteligência", a > b * 1.15, `INT 5: ${b}; INT 20: ${a}`);
      }
      await fere("ultimo_clique", K, [[0, 3]], 30, "arte_embainha", 0, (x) => [x.foi[0] < 1, "sem corte guardado, não fere;"]);
      const bate = async (e: Entity, v = 4) => {
        await wait(12);
        const h0 = health(e)!.currentValue;
        dealDamage(e, v, p, "entityAttack");
        await wait(1);
        return (h0 - health(e)!.currentValue) * mul(e);
      };
      const cinza = async (id: string) => {
        const it = new ItemStack(K, 1);
        engrave(it, id, id);
        eq.setEquipment(EquipmentSlot.Mainhand, it);
        await wait(3);
        r.cd.clear();
        Object.assign(r, { st: maxSt(d), exhaustedUntil: 0, livreEm: 0 });
        d.abilSel = { ...(d.abilSel ?? {}), arma: id };
        castSelected(p);
      };
      // ---- último clique: seis cortes guardados em um, dois no outro ----
      {
        limpa();
        firme();
        p.teleport({ x: X + 0.5, y: Y, z: Z - 6 });
        const [e, f] = [cria(0, 3, "oco_colosso"), cria(5, 6, "oco_colosso")];
        eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack(K, 1));
        await wait(10);
        for (let i = 0; i < 6; i++) await bate(e, 1);
        for (let i = 0; i < 2; i++) await bate(f, 1);
        await wait(12);
        const h = [e, f].map((x) => health(x)!.currentValue);
        await cinza("ultimo_clique");
        await wait(24);
        const v = [e, f].map((x, i) => (h[i] - health(x)!.currentValue) * mul(x));
        check("ultimo_clique: abre os guardados, mais em quem tem mais", v[1] > 1 && v[0] > v[1] * 2, `${v[0].toFixed(1)} (6) e ${v[1].toFixed(1)} (2)`);
        check("ultimo_clique: gasta os cortes", ![...cinzas5Teste.fios.values()].some((x) => x.dono === p.id && x.n > 1));
      }
      // ---- água corrente ----
      {
        limpa();
        const e = cria(0, 3);
        await wait(8);
        await cinza("agua_corrente");
        await wait(14);
        const L: number[] = [];
        r.st = 10;
        for (let i = 0; i < 10; i++) {
          health(e)!.resetToMaxValue();
          L.push(await bate(e, 6));
        }
        check("agua_corrente: cresce até 40%", Math.abs(L[9] / L[0] - 1.4) < 0.08, L.map((v) => v.toFixed(1)).join(" "));
        check("agua_corrente: devolve stamina", r.st > 50, r.st.toFixed(0));
        p.removeEffect("resistance");
        dealDamage(p, 1, e, "entityAttack");
        await wait(2);
        firme();
        check("agua_corrente: apanhar zera", cinzas5Teste.agua.get(p.id)?.n === 0);
        cinzas5Teste.agua.clear();
      }
      // ---- pacto: paga vida e cada golpe solta a lâmina, até no vazio ----
      {
        limpa();
        p.teleport({ x: X + 0.5, y: Y, z: Z - 6 });
        const e = cria(0, 7);
        health(p)!.resetToMaxValue();
        const v0 = health(p)!.currentValue;
        await wait(6);
        s.lookAtLocation({ x: X + 0.5, y: Y + 1.2, z: Z + 1 });
        await cinza("pacto_rubro");
        await wait(24);
        const v1 = health(p)!.currentValue;
        check("pacto_rubro: custa 15% da vida", Math.abs(v1 / v0 - 0.85) < 0.06, `${v0} > ${v1.toFixed(1)}`);
        const h0 = health(e)!.currentValue;
        s.attack();
        await wait(20);
        check("pacto_rubro: o golpe fere a 7 blocos", (h0 - health(e)!.currentValue) * mul(e) > 1, ((h0 - health(e)!.currentValue) * mul(e)).toFixed(1));
        cinzas5Teste.pacto.clear();
      }
      // ---- corta-flechas: flecha do jogo e tiro do mod voltam ----
      {
        limpa();
        p.removeEffect("resistance");
        health(p)!.resetToMaxValue();
        p.teleport({ x: X + 0.5, y: Y, z: Z - 6 });
        const e = cria(0, 9);
        await wait(8);
        s.lookAtLocation({ x: X + 0.5, y: Y + 1.2, z: Z + 3 });
        await wait(4);
        const vida = health(p)!.currentValue, h0 = health(e)!.currentValue;
        await cinza("corta_flechas");
        await wait(6);
        const a = dim.spawnEntity("minecraft:arrow", { x: X + 0.5, y: Y + 1.4, z: Z + 1 });
        const pr = a.getComponent("minecraft:projectile")!;
        pr.owner = e;
        pr.shoot({ x: 0, y: 0.05, z: -1.6 });
        await wait(14);
        const v1 = (h0 - health(e)!.currentValue) * mul(e);
        let levou = false;
        launch({ dim, pos: { x: X + 0.5, y: Y + 1.2, z: Z + 1 }, vel: { x: 0, y: 0, z: -0.9 }, owner: e, ttl: 40, radius: 0.6, particle: "", hits: "jogadores", onHit: (_q, t) => void (levou = !!t) });
        await wait(18);
        const v2 = (h0 - health(e)!.currentValue) * mul(e);
        check("corta_flechas: a flecha volta e fere o dono", v1 > 1 && !a.isValid, v1.toFixed(1));
        check("corta_flechas: o tiro do mod volta", v2 > v1 + 1 && !levou, v2.toFixed(1));
        check("corta_flechas: o jogador sai ileso", health(p)!.currentValue >= vida, `${vida} > ${health(p)!.currentValue}`);
        firme();
      }
      log("[simkatana] DANO com 20 em tudo:", danos.join(", "));
      void N;
      limpa();
    });
  } catch (e) {
    fails++;
    log("ERRO [simkatana]", String(e), (e as Error).stack ?? "");
  }
  parar();
  try {
    for (const e of dim.getEntities({ tags: ["fendas_teste"], location: { x: X, y: Y, z: Z }, maxDistance: 60 })) e.remove();
    (q as unknown as { disconnect(): void })?.disconnect();
  } catch {}
  log(`===== SIM (katana) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simkatana") void run();
});
