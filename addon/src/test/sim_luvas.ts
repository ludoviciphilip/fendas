/** Técnicas das luvas e o Soco a Vapor: cada uma faz o que a descrição promete. scriptevent fendas:simluvas */
import { rumo } from "../classes/golpe_util";
import { lockTarget } from "../combat/lockon";
import { capTeste } from "../boss/capitao";
import { Entity, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { castSelected } from "../classes/abilities";
import { luvasTeste } from "../classes/luvas";
import { engrave } from "../build/memory";
import { lastAct } from "../combat/anim";
import { punhoDaLuva } from "../combat/assinatura";
import { getMarks } from "../combat/combat";
import { getRT, maxSt, setClass } from "../combat/state";
import { getData } from "../core/data";
import { dealDamage, distXZ, health, log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const LUVA = "fendas:luvas_ferro", PISTAO = "fendas:luvas_pistao";
async function run() {
  capTeste.pausa = true; // o Capitão aqui é só um alvo pesado: parado
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simluvas]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 1500, 220, TEST_ZONE_Z + 500];
  let q: Player | undefined, g: Player | undefined;
  let parar = () => {};
  try {
    await withArea(dim, "simluvas", { x: X - 16, y: Y - 2, z: Z - 16 }, { x: X + 16, y: Y + 12, z: Z + 16 }, async () => {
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
      for (let x = -15; x <= 15; x++) for (let z = -15; z <= 15; z++) dim.getBlock({ x: X + x, y: Y - 1, z: Z + z })?.setType("minecraft:stone");
      const s = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z - 6 }, "Pugilista" + (system.currentTick % 1000), GameMode.Survival);
      const p = (q = s as unknown as Player);
      await wait(20);
      setClass(p, "guerreiro");
      const d = getData(p);
      const r = getRT(p);
      for (const k of Object.keys(d.attr)) (d.attr as Record<string, number>)[k] = 20;
      const eq = p.getComponent("minecraft:equippable")!;
      const firme = () => p.addEffect("resistance", 600, { amplifier: 4, showParticles: false });
      const limpa = () => {
        for (const e of dim.getEntities({ tags: ["fendas_teste"], location: { x: X, y: Y, z: Z }, maxDistance: 50 })) e.remove();
      };
      // de noite nascem zumbis na plataforma e empurram o boneco
      const varre = system.runInterval(() => {
        for (const e of dim.getEntities({ families: ["monster"], location: { x: X, y: Y, z: Z }, maxDistance: 50 })) if (!e.hasTag("fendas_teste")) e.remove();
      }, 4);
      const impactos = new Set<string>();
      const olho = world.afterEvents.entitySpawn.subscribe((ev) => {
        try {
          if (ev.entity.typeId === "fendas:vfx_luv_impacto") impactos.add(ev.entity.id);
        } catch {}
      });
      parar = () => (system.clearRun(varre), world.afterEvents.entitySpawn.unsubscribe(olho));
      // o vapor da Luva de Pistão nasce no punho que bate, junto do corpo
      for (const act of ["gl_c1", "gl_fin", "gl_heavy", "gl_pistao"]) {
        const t = punhoDaLuva(p, act);
        const d = t ? Math.hypot(t.x - p.location.x, t.z - p.location.z) : 0;
        check(`${act}: vapor no punho`, d > 0.7 && d < 2.2 && t!.y - p.location.y > 0.4 && t!.y - p.location.y < 1.8, `${d.toFixed(2)} à frente`);
      }
      const mul = (e: Entity) => Number(e.getDynamicProperty("fendas:hpmul") ?? 1);
      const vida = (e: Entity) => (e.isValid ? (health(e)?.currentValue ?? 0) : 0);
      /** jogador em (0, pz), olhando para +z, alvos em posições relativas a ele; vida de sobra para o dano não saturar */
      const arma = async (id: string, item: string, onde: [number, number][], pz = -6, chefe = false) => {
        limpa();
        firme();
        const it = new ItemStack(item, 1);
        if (id !== "soco_vapor") engrave(it, id, id);
        eq.setEquipment(EquipmentSlot.Mainhand, it);
        p.teleport({ x: X + 0.5, y: Y, z: Z + pz });
        await wait(3);
        const L = onde.map(([x, z]) => {
          const e = spawnMob(dim, chefe ? "capitao_bandido" : "sentinela", { x: X + 0.5 + x, y: Y, z: Z + pz + z }, { tag: "fendas_teste", hpmul: 10 })!;
          for (const k of ["head", "chest", "legs", "feet"]) e.runCommand(`replaceitem entity @s slot.armor.${k} 0 air`); // nascem com armadura sorteada
          e.addEffect("slowness", 4000, { amplifier: 10, showParticles: false });
          e.addEffect("weakness", 4000, { amplifier: 10, showParticles: false });
          return e;
        });
        await wait(8);
        for (const e of L) e.teleport(e.location, { facingLocation: p.location });
        s.lookAtLocation({ x: X + 0.5, y: Y + 1.4, z: Z + 15 });
        await wait(5);
        health(p)!.resetToMaxValue();
        r.cd.clear();
        Object.assign(r, { st: maxSt(d), exhaustedUntil: 0, livreEm: 0, dodgeUntil: 0 });
        d.abilSel = { ...(d.abilSel ?? {}), arma: id };
        impactos.clear();
        return L;
      };
      /** solta a técnica e acompanha tick a tick */
      const usa = async (id: string, L: Entity[], ticks: number, cada?: (k: number) => void) => {
        const h0 = L.map(vida), m = L.map(mul), de = { ...p.location };
        const p0 = L.map((e) => ({ ...e.location }));
        const golpes = L.map(() => 0), ant = [...h0], alto = L.map(() => 0), longe = L.map(() => 0);
        let vfxs = 0, altoP = 0;
        castSelected(p);
        for (let k = 1; k <= ticks; k++) {
          await wait(1);
          L.forEach((e, i) => {
            if (!e.isValid) return;
            if (vida(e) < ant[i] - 0.01) golpes[i]++;
            ant[i] = vida(e);
            alto[i] = Math.max(alto[i], e.location.y - Y);
            longe[i] = Math.max(longe[i], distXZ(e.location, p0[i]));
          });
          altoP = Math.max(altoP, p.location.y - Y);
          vfxs = Math.max(vfxs, dim.getEntities({ families: ["fendas_vfx"], location: p.location, maxDistance: 40 }).length);
          cada?.(k);
        }
        const foi = L.map((e, i) => (h0[i] - vida(e)) * m[i]);
        check(`${id}: saiu, com clipe e até 12 efeitos`, r.cd.has(id) && vfxs >= 1 && vfxs <= 12, `${vfxs} efeitos, ${lastAct.get(p.id)}`);
        return { foi, golpes, alto, altoP, longe, de, p0 };
      };
      /** um golpe de teste de 4 no alvo, medido */
      const bate = async (e: Entity, espera = 12) => {
        await wait(espera);
        health(e)!.resetToMaxValue();
        getMarks(e).post = 0;
        const h0 = vida(e);
        dealDamage(e, 4, p, "entityAttack");
        await wait(1);
        return (h0 - vida(e)) * mul(e);
      };
      /** quanto o jogador `em` leva de um golpe de `de` */
      const levou = async (de: Entity, v = 5) => {
        p.removeEffect("resistance");
        await wait(11);
        health(p)!.resetToMaxValue();
        const h0 = health(p)!.currentValue;
        dealDamage(p, v, de, "entityAttack");
        await wait(1);
        return h0 - health(p)!.currentValue;
      };

      // ---- rajada ----
      {
        const L = await arma("rajada", LUVA, [[0, 2.6], [0, -3]]);
        const x = await usa("rajada", L, 36);
        check("rajada: fere à frente, não atrás", x.foi[0] > 3.6 * 6 && x.foi[1] === 0, x.foi.map((v) => v.toFixed(1)).join("/"));
        check("rajada: um impacto desenhado por soco e o final", impactos.size >= 7, `${impactos.size} impactos`);
        check("rajada: o final empurra", x.longe[0] > 1.5, x.longe[0].toFixed(1));
        const B = await arma("rajada", LUVA, [[0, 2.6]], -6, true);
        const y = await usa("rajada", B, 36);
        check("rajada: chefe não é empurrado", y.foi[0] > 1 && y.longe[0] < 1.2, `dano ${y.foi[0].toFixed(1)}, andou ${y.longe[0].toFixed(1)}`);
      }
      // ---- gancho do céu ----
      {
        const [e] = await arma("gancho_ceu", LUVA, [[0, 2.4]]);
        const normal = await bate(e);
        getMarks(e).post = 0;
        await wait(12);
        e.teleport({ x: X + 0.5, y: Y, z: Z - 3.6 }); // o golpe de medida empurra
        await wait(2);
        const x = await usa("gancho_ceu", [e], 19);
        check("gancho: levanta os dois uns 3 blocos", x.alto[0] > 2 && x.alto[0] < 4.5 && x.altoP > 2 && x.altoP < 4.2, `inimigo ${x.alto[0].toFixed(1)}, jogador ${x.altoP.toFixed(1)}`);
        const um = await bate(e, 0), dois = await bate(e);
        check("gancho: o próximo golpe causa 40% a mais, e só ele", Math.abs(um / normal - 1.4) < 0.1 && Math.abs(dois / normal - 1) < 0.08, `${normal.toFixed(1)} > ${um.toFixed(1)} > ${dois.toFixed(1)}`);
        await wait(30);
        const [f] = await arma("gancho_ceu", LUVA, [[0, 2.4]]);
        await usa("gancho_ceu", [f], 45);
        const tarde = await bate(f, 0), base = await bate(f); // cada sentinela nasce com armadura diferente
        check("gancho: depois de um segundo e meio o bônus acaba", Math.abs(tarde / base - 1) < 0.08, `${base.toFixed(1)} e ${tarde.toFixed(1)}`);
        health(p)!.resetToMaxValue();
        p.removeEffect("resistance");
        const h0 = health(p)!.currentValue;
        r.cd.clear();
        Object.assign(r, { st: maxSt(d), livreEm: 0, exhaustedUntil: 0 });
        f.remove();
        castSelected(p);
        await wait(45);
        check("gancho: quem sobe não se machuca ao cair", health(p)!.currentValue >= h0, `${h0} > ${health(p)!.currentValue}`);
        const B = await arma("gancho_ceu", LUVA, [[0, 2.4]], -6, true);
        let post = 0;
        const y = await usa("gancho_ceu", B, 20, (k) => k === 9 && (post = getMarks(B[0]).post));
        check("gancho: chefe não sobe e perde muita postura", y.alto[0] < 0.8 && post >= 70, `altura ${y.alto[0].toFixed(1)}, postura ${post.toFixed(0)}`);
      }
      // ---- tremor ----
      {
        const L = await arma("tremor", LUVA, [[0, 6.8], [0, 11], [0, -4]]);
        const x = await usa("tremor", L, 50);
        check("tremor: três ondas até 8 blocos", x.golpes[0] === 3, `${x.golpes[0]} acertos, ${x.foi[0].toFixed(1)}`);
        check("tremor: nada além de 8 blocos nem atrás", x.foi[1] === 0 && x.foi[2] === 0, x.foi.map((v) => v.toFixed(1)).join("/"));
        check("tremor: a última joga para o alto", x.alto[0] > 0.8, x.alto[0].toFixed(1));
      }
      // ---- agarrão ----
      {
        const L = await arma("agarrao", LUVA, [[0, 2.4], [-2.6, -6.8]], 3);
        let preso = 0, pior = 0;
        luvasTeste.fala = true;
        const x = await usa("agarrao", L, 50, (k) => {
          if (k >= 9 && k <= 12 && luvasTeste.agarrados.has(L[0].id)) {
            preso++;
            pior = Math.max(pior, distXZ(L[0].location, p.location), p.location.z - L[0].location.z);
          }
        });
        const fim = distXZ(L[0].location, x.de);
        check("agarrão: fica preso à frente", preso >= 3 && pior < 2.2, `${preso} ticks, no máximo a ${pior.toFixed(1)}`);
        check("agarrão: arremessa uns 9 blocos para trás", fim > 6.5 && fim < 12 && L[0].location.z < x.de.z - 5 && x.foi[0] > 1, `${fim.toFixed(1)} blocos, dano ${x.foi[0].toFixed(1)}`);
        check("agarrão: fere quem está na queda", x.foi[1] > 1, `${x.foi[1].toFixed(1)}; caiu em ${(L[0].location.x - x.de.x).toFixed(1)},${(L[0].location.z - x.de.z).toFixed(1)}, o outro em ${(L[1].location.x - x.de.x).toFixed(1)},${(L[1].location.z - x.de.z).toFixed(1)}, antes em ${(x.p0[1].x - x.de.x).toFixed(1)},${(x.p0[1].z - x.de.z).toFixed(1)}`);
        check("agarrão: termina solto", luvasTeste.agarrados.size === 0);
        // parede atrás: nunca dentro dela nem do outro lado
        const parede = (tipo: string) => {
          for (let i = -5; i <= 4; i++) for (let y = 0; y < 6; y++) dim.getBlock({ x: X + i, y: Y + y, z: Z + 0 })?.setType(tipo);
        };
        const [w] = await arma("agarrao", LUVA, [[0, 2.4]], 3);
        parede("minecraft:stone");
        let dentro = false, atras = false;
        const y = await usa("agarrao", [w], 50, () => {
          if (!w.isValid) return;
          if (w.location.z < Z + 0.9) atras = true;
          const b = dim.getBlock({ x: Math.floor(w.location.x), y: Math.floor(w.location.y + 0.5), z: Math.floor(w.location.z) });
          if (b && !b.isAir && b.typeId === "minecraft:stone") dentro = true;
        });
        parede("minecraft:air");
        check("agarrão: parede não engole nem deixa passar", !dentro && !atras && y.foi[0] > 1, `dentro ${dentro}, passou ${atras}, dano ${y.foi[0].toFixed(1)}`);
        // atordoado solta
        const [a] = await arma("agarrao", LUVA, [[0, 2.4]], 3);
        castSelected(p);
        await wait(10);
        const pegou = luvasTeste.agarrados.has(a.id);
        p.addEffect("slowness", 20, { amplifier: 4, showParticles: false });
        await wait(3);
        check("agarrão: atordoado, solta", pegou && !luvasTeste.agarrados.has(a.id), `pegou ${pegou}`);
        p.removeEffect("slowness");
        await wait(30);
        // quem sai do jogo solta
        const [c] = await arma("agarrao", LUVA, [[0, 2.4]], 3);
        p.teleport({ x: X + 10.5, y: Y, z: Z + 10 });
        const o = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z + 3 }, "Parceiro" + (system.currentTick % 1000), GameMode.Survival);
        const gp = (g = o as unknown as Player);
        await wait(15);
        setClass(gp, "guerreiro");
        const gd = getData(gp);
        for (const k of Object.keys(gd.attr)) (gd.attr as Record<string, number>)[k] = 20;
        const it = new ItemStack(LUVA, 1);
        engrave(it, "agarrao", "agarrao");
        gp.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, it);
        gd.abilSel = { ...(gd.abilSel ?? {}), arma: "agarrao" };
        o.lookAtLocation({ x: X + 0.5, y: Y + 1.4, z: Z + 15 });
        await wait(8);
        Object.assign(getRT(gp), { st: maxSt(gd), exhaustedUntil: 0, livreEm: 0 });
        castSelected(gp);
        await wait(10);
        const pegou2 = luvasTeste.agarrados.has(c.id);
        (o as unknown as { disconnect(): void }).disconnect();
        g = undefined;
        await wait(5);
        check("agarrão: quem segurava saiu, o inimigo fica livre", pegou2 && !luvasTeste.agarrados.has(c.id), `pegou ${pegou2}`);
        const B = await arma("agarrao", LUVA, [[0, 2.4]], -6, true);
        let post = 0, agarrou = false;
        const z = await usa("agarrao", B, 30, (k) => {
          if (k === 9) post = getMarks(B[0]).post;
          agarrou ||= luvasTeste.agarrados.has(B[0].id);
        });
        check("agarrão: chefe só leva a cabeçada", !agarrou && z.longe[0] < 1.2 && z.foi[0] > 1 && post >= 75, `andou ${z.longe[0].toFixed(1)}, postura ${post.toFixed(0)}`);
      }
      // ---- ossos de ferro ----
      {
        const [e] = await arma("ossos_ferro", LUVA, [[0, 3]]);
        const soco = await bate(e);
        const solto = await levou(e);
        r.cd.clear();
        castSelected(p);
        await wait(14);
        const onde = { ...p.location };
        const com = await levou(e);
        await wait(3);
        const saiu = distXZ(p.location, onde);
        check("ossos: sofre 20% menos", Math.abs(com / solto - 0.8) < 0.08, `${solto.toFixed(1)} > ${com.toFixed(1)}`);
        check("ossos: nada tira do lugar", saiu < 0.6, saiu.toFixed(2));
        for (let i = 0; i < 5; i++) await levou(e, 3);
        const um = await bate(e, 1);
        await wait(2);
        const dois = await bate(e);
        check("ossos: o próximo soco chega a +50%, e só ele", Math.abs(um / soco - 1.5) < 0.1 && Math.abs(dois / soco - 1) < 0.08, `${soco.toFixed(1)} > ${um.toFixed(1)} > ${dois.toFixed(1)}`);
        await wait(100);
        const depois_ = await levou(e);
        check("ossos: acaba depois de 8 s", !luvasTeste.ossos.has(p.id) && Math.abs(depois_ / solto - 1) < 0.08, `${depois_.toFixed(1)}`);
        firme();
      }
      // ---- soco a vapor ----
      {
        const L = await arma("soco_vapor", PISTAO, [[0, 3.5], [1.6, 5.8], [0, 9.5], [0, -3]]);
        const passos: string[] = [];
        const x = await usa("soco_vapor", L, 40, (k) => {
          if (k % 2 === 0) passos.push((p.location.z - Z + 6).toFixed(2));
          if (k < 18 || k > 23) return;
          const m = rumo(p);
          log("[simluvas] vapor, escolha:", `k ${k} alvo ${L.findIndex((e) => e.id === m.alvo?.id)} (${m.alvo?.typeId ?? "nenhum"}) trava ${L.findIndex((e) => e.id === lockTarget(p)?.id)} dir ${m.dir.x.toFixed(2)},${m.dir.z.toFixed(2)}`, L.map((e) => (e.isValid ? `${(e.location.x - p.location.x).toFixed(1)},${(e.location.y - p.location.y).toFixed(1)},${(e.location.z - p.location.z).toFixed(1)}` : "-")).join(" | "));
        });
        log("[simluvas] coice, z por passo:", passos.join(" "));
        check("vapor: o principal leva tudo, os outros 60%", x.foi[0] > 20 && Math.abs(x.foi[1] / x.foi[0] - 0.6) < 0.08, x.foi.map((v) => v.toFixed(1)).join("/"));
        check("vapor: cone de 7 blocos, só à frente", x.foi[2] === 0 && x.foi[3] === 0, x.foi.map((v) => v.toFixed(1)).join("/"));
        check("vapor: o coice recua o jogador", Math.min(...passos.map(Number)) < -0.6, passos.join(" "));
        await arma("soco_vapor", PISTAO, []);
        castSelected(p);
        await wait(18);
        const antes = dim.getEntities({ type: "fendas:vfx_luv_engrenagem", location: p.location, maxDistance: 8 }).length;
        check("vapor: a engrenagem gira durante a carga", antes === 1, `${antes}`);
        await wait(30);
      }
      limpa();
    });
  } catch (e) {
    fails++;
    log("ERRO [simluvas]", String(e), (e as Error).stack ?? "");
  }
  parar();
  try {
    for (const e of dim.getEntities({ tags: ["fendas_teste"], location: { x: X, y: Y, z: Z }, maxDistance: 60 })) e.remove();
    (g as unknown as { disconnect(): void } | undefined)?.disconnect();
    (q as unknown as { disconnect(): void } | undefined)?.disconnect();
  } catch {}
  capTeste.pausa = false;
  log(`===== SIM (luvas) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simluvas") void run();
});
