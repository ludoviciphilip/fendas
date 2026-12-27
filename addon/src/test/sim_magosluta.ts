/**
 * Os magos hostis: cada golpe avisa antes de ferir e respeita o teto com ferro completo, a barreira quebra, golpe que
 * tira vida desfaz a conjuração, nada fica no mundo, prêmio por pessoa, tetos de nascimento e lugares pacíficos.
 * scriptevent fendas:simmagosluta
 */
import { BlockVolume, Entity, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { activeProjectiles } from "../combat/projectiles";
import { worldGet, worldSet } from "../core/data";
import { dealDamage, distXZ, log, zonasSemSpawn } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { couracaDe, faixaDe } from "../realm/faixas";
import { spawnMob } from "../realm/mobs";
import { DO_MAGO, EST, GOLPES, Golpe, MAGOS, Mago, TAG_NATURAL, barreiraCheia, barreiraDe, conjura, estadoDe, magoDoBioma, magosTeste, nasceMago, varreMagos } from "../world/magos";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

/** maior perda de vida aceita num golpe só, com ferro completo (de 20) */
const TETO = 13;

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simmagosluta]", n, x ? "— " + x : ""));
  const dim = world.getDimension("overworld");
  // no meio de uma região de nascimento, para o teto dela valer na arena toda
  const meio = (v: number) => Math.floor(v / 512) * 512 + 256;
  const o = { x: meio(TEST_ZONE_X - 6000), y: 200, z: meio(TEST_ZONE_Z + 4200) };
  const meus = new Set<string>();
  const varre = () => {
    for (const x of dim.getEntities({ families: ["monster"], location: o, maxDistance: 70 })) if (!meus.has(x.id)) x.remove();
  };
  const espera = async (t: number) => {
    for (let i = 0; i < t; i += 2) {
      await new Promise<void>((r) => system.runTimeout(() => r(), 2));
      varre();
    }
  };
  const diaAntes = worldGet("magos_dia", { dia: -1, total: 0, regioes: [] as string[] });
  try {
    await withArea(dim, "simmagosluta", { x: o.x - 44, y: 199, z: o.z - 44 }, { x: o.x + 44, y: 206, z: o.z + 44 }, async () => {
      dim.fillBlocks(new BlockVolume({ x: o.x - 44, y: 199, z: o.z - 44 }, { x: o.x + 44, y: 199, z: o.z + 44 }), "minecraft:stone");
      for (const m of MAGOS) dim.getEntities({ type: `fendas:${m}`, location: o, maxDistance: 90 }).forEach((e) => e.remove());
      const boneco = (nome: string, dx: number, dz: number) => spawnSimulatedPlayer({ dimension: dim, x: o.x + dx, y: 200, z: o.z + dz }, nome + (system.currentTick % 1000), GameMode.Survival) as unknown as Player;
      const p = boneco("Duelista", 0.5, 0.5);
      await espera(30);
      const veste = (q: Player) => {
        const eq = q.getComponent("minecraft:equippable")!;
        for (const [s, id] of [[EquipmentSlot.Head, "helmet"], [EquipmentSlot.Chest, "chestplate"], [EquipmentSlot.Legs, "leggings"], [EquipmentSlot.Feet, "boots"]] as const) eq.setEquipment(s, new ItemStack(`minecraft:iron_${id}`, 1));
      };
      veste(p);
      const hp = () => p.getComponent("minecraft:health")?.currentValue ?? 0;
      const cura = () => p.getComponent("minecraft:health")?.resetToMaxValue();
      const poe = async (dx: number, dz = 0.5) => {
        p.teleport({ x: o.x + dx, y: 200, z: o.z + dz });
        await espera(4);
      };
      /** um mago parado no lugar, sem golpe próprio até o teste mandar */
      const novo = async (tipo: Mago, dx: number, dz = 0.5): Promise<Entity> => {
        const e = spawnMob(dim, tipo, { x: o.x + dx, y: 200, z: o.z + dz }, { tag: "fendas_teste" })!;
        meus.add(e.id);
        quieto(e); // antes de qualquer espera: senão ele já dá o passo para trás
        await espera(4);
        return e;
      };
      const quieto = (e: Entity) => {
        const s = estadoDe(e);
        s.prox = s.passoEm = system.currentTick + 100000;
      };
      const some = async (e: Entity) => {
        if (e.isValid) magosTeste.esquece(e.id), e.remove();
        await espera(6);
      };
      const bate = async (e: Entity, n = 30) => {
        dealDamage(e, n, p, "entityAttack");
        await espera(12);
      };
      const vida = (e: Entity) => e.getComponent("minecraft:health")?.currentValue ?? 0;
      const semBarreira = (e: Entity) => {
        e.setDynamicProperty("fendas:barreira", 0);
        e.setDynamicProperty("fendas:barreira_volta", Date.now() + 1e7);
        magosTeste.esquece(e.id);
        quieto(e);
      };

      for (const tipo of MAGOS) {
        const e = await novo(tipo, 9.5);
        const max = e.getComponent("minecraft:health")!.effectiveMax * Number(e.getDynamicProperty("fendas:hpmul"));
        check(`${tipo}: força de elite`, faixaDe(e) === "elite" && couracaDe(e) === 4 && max >= 120, `vida ${max.toFixed(0)}, couraça ${couracaDe(e)}`);
        await some(e);
      }

      // ---- cada golpe: avisa antes, fere, e não passa do teto ----
      const distancia: Record<Golpe, number> = { leque: 6, bola: 8, chao: 8, lancas: 8, sopro: 4, muro: 9, estouro: 2 };
      for (const tipo of MAGOS)
        for (const g of DO_MAGO[tipo]) {
          await poe(0.5);
          const e = await novo(tipo, distancia[g] + 0.5);
          cura();
          await espera(10);
          let antes = hp(), maior = 0, primeiro = -1, gesto = -1;
          const t0 = system.currentTick;
          conjura(e, g, p);
          for (let t = 0; t < 150 && e.isValid; t += 2) {
            await espera(2);
            quieto(e);
            const est = Number(e.getProperty("fendas:estado"));
            if (gesto < 0 && (est === EST.conjura || est === EST.area)) gesto = system.currentTick - t0;
            const h = hp();
            if (h < antes - 0.01) {
              maior = Math.max(maior, antes - h);
              if (primeiro < 0) primeiro = system.currentTick - t0;
            }
            antes = h;
            // o muro só fere quem entra nele
            const muro = magosTeste.perigos().find((q) => q.tipo === "muro");
            if (muro && primeiro < 0) p.teleport({ x: muro.pos.x, y: 200, z: muro.pos.z });
          }
          check(`${tipo} ${g}: aviso antes de ferir`, gesto >= 0 && gesto <= 6 && primeiro >= 14, `gesto em ${gesto}, primeiro dano em ${primeiro}`);
          check(`${tipo} ${g}: fere, sem passar do teto`, maior > 0 && maior <= TETO && hp() > 0, `maior perda ${maior.toFixed(1)}`);
          await some(e);
          check(`${tipo} ${g}: nada fica no mundo`, !magosTeste.perigos().length && !activeProjectiles(), `${magosTeste.perigos().length} avisos, ${activeProjectiles()} tiros`);
        }

      // ---- investida da Brasa quando a barreira cai ----
      {
        await poe(0.5);
        const e = await novo("mago_brasa", 8.5);
        cura();
        let n = 0;
        const passos: string[] = [];
        for (; n < 14 && barreiraDe(e) > 0; n++) {
          const b = barreiraDe(e), d = Math.hypot(e.location.x - p.location.x, e.location.z - p.location.z);
          await bate(e, 7);
          passos.push(`${(b - barreiraDe(e)).toFixed(1)}@${d.toFixed(1)}`);
        }
        log("[simmagosluta] barreira, golpe a golpe (quanto tirou @ distância):", passos.join(" "));
        check("barreira quebra com golpes e abre a janela", n >= 2 && n <= 8 && !passos.some((x) => x.startsWith("-")) && barreiraDe(e) <= 0 && Number(e.getProperty("fendas:estado")) === EST.quebra && couracaDe(e) === 0, `${n} golpes, couraça ${couracaDe(e)}`);
        const antes = hp(), x0 = e.location.x;
        let avisou = false, andou = 0;
        for (let t = 0; t < 130; t += 2) {
          await espera(2);
          const s = estadoDe(e);
          if (s.fase === "aviso") avisou = true;
          andou = Math.max(andou, Math.abs(e.location.x - x0));
        }
        check("depois de tonta, a Brasa avisa e investe", avisou && andou > 4 && hp() < antes && antes - hp() <= TETO, `avançou ${andou.toFixed(1)}, perdeu ${(antes - hp()).toFixed(1)}`);
        e.setDynamicProperty("fendas:barreira_volta", 0);
        await espera(6);
        check("a barreira volta depois de um tempo", Math.abs(barreiraDe(e) - barreiraCheia(e)) < 0.01 && couracaDe(e) === 4);
        await some(e);
      }

      // ---- interromper ----
      {
        await poe(0.5);
        const e = await novo("mago_geada", 8.5);
        cura();
        conjura(e, "lancas", p);
        const v0 = vida(e);
        await bate(e, 8);
        check("com barreira, o golpe não desfaz a conjuração", vida(e) === v0 && estadoDe(e).fase !== "livre", `vida ${v0} -> ${vida(e)}, ${estadoDe(e).fase}`);
        await espera(150);
        semBarreira(e);
        await espera(4);
        cura();
        const h = hp();
        conjura(e, "lancas", p);
        await espera(4);
        await bate(e);
        quieto(e);
        await espera(80);
        check("sem barreira, tomar dano cancela a magia", vida(e) < v0 && estadoDe(e).fase === "livre" && !magosTeste.perigos().length && hp() >= h - 0.01, `vida do mago ${vida(e).toFixed(1)}, boneco ${h.toFixed(1)} -> ${hp().toFixed(1)}`);

        // muro: cobre o mago do que vem de longe
        conjura(e, "muro", p);
        await espera(30);
        const v1 = vida(e);
        await bate(e);
        check("o muro segura o que vem de longe", magosTeste.perigos().some((q) => q.tipo === "muro") && vida(e) === v1, `${v1} -> ${vida(e)}`);
        // reinício: a memória some, a barreira fica como estava e nada fica pela metade
        conjura(e, "sopro", p);
        magosTeste.estados.clear();
        await espera(6);
        check("depois de reiniciar, começa parado e com a barreira de antes", estadoDe(e).fase === "livre" && Number(e.getProperty("fendas:estado")) <= EST.anda && barreiraDe(e) === 0);
        quieto(e);
        conjura(e, "lancas", p);
        await espera(36);
        const tinha = magosTeste.perigos().length;
        e.kill();
        await espera(6);
        check("morrendo no meio, nada fica", tinha > 0 && !magosTeste.perigos().length && !activeProjectiles(), `${tinha} -> ${magosTeste.perigos().length}`);
        await some(e);
      }

      // ---- prêmio por pessoa ----
      const penas = (q: Player) => {
        const c = q.getComponent("minecraft:inventory")!.container;
        let n = 0;
        for (let i = 0; i < c.size; i++) if (c.getItem(i)?.typeId === "fendas:pena_celeste") n += c.getItem(i)!.amount;
        return n;
      };
      {
        const amigo = boneco("Parceiro", -3.5, 3.5);
        await espera(20);
        await poe(0.5);
        const antes = [penas(p), penas(amigo)];
        const e = await novo("mago_brasa", 3.5);
        semBarreira(e);
        await espera(4);
        for (let n = 0; n < 60 && e.isValid && vida(e) > 0; n++) cura(), await bate(e);
        await espera(10);
        check("prêmio para cada um do grupo", penas(p) >= antes[0] + 5 && penas(amigo) >= antes[1] + 5, `${penas(p) - antes[0]} e ${penas(amigo) - antes[1]} penas`);
        const antes2 = penas(p);
        const r = await novo("mago_geada", 5.5);
        r.kill();
        await espera(10);
        check("sem luta dos jogadores não há saque", penas(p) === antes2, `${penas(p) - antes2}`);
        (amigo as unknown as { disconnect(): void }).disconnect();
      }

      // ---- queda: o clipe inteiro, sem golpe nem saque a mais ----
      {
        await poe(0.5);
        const e = await novo("mago_geada", 3.5);
        semBarreira(e);
        await espera(4);
        let ultima = vida(e), tirou = 0, golpes = 0;
        for (; golpes < 60 && e.isValid && !magosTeste.morrendo.has(e.id); golpes++) {
          const v = vida(e);
          cura(), await bate(e);
          if (!magosTeste.morrendo.has(e.id)) tirou = Math.max(tirou, v - vida(e));
          ultima = v;
        }
        // só cai quando o golpe tira mesmo o que resta: já caiu com vida sobrando, por ler a vida com o dano bruto descontado
        check("não cai antes da hora", golpes >= 4 && ultima <= tirou * 1.5 + 0.5, `${golpes} golpes; tinha ${ultima.toFixed(1)}, cada golpe tira até ${tirou.toFixed(1)}`);
        const antes = penas(p);
        const caindo = e.isValid && Number(e.getProperty("fendas:estado")) === EST.morre;
        dealDamage(e, 500, p, "entityAttack");
        await espera(4);
        check("golpe final: cai no clipe e não leva mais golpe", caindo && e.isValid && vida(e) > 0, `estado ${caindo}`);
        await espera(40);
        check("depois de cair, some, sem saque em dobro", !e.isValid && penas(p) === antes && antes > 0, `${penas(p) - antes}`);
        const r = await novo("mago_brasa", 3.5);
        r.setDynamicProperty("fendas:morrendo", true); // como um reinício no meio da queda
        magosTeste.morrendo.delete(r.id);
        await espera(6);
        check("reinício no meio da queda: o corpo não fica", !r.isValid);
      }

      // ---- passo curto ----
      {
        await poe(0.5);
        const e = await novo("mago_brasa", 3.5);
        const x0 = e.location.x;
        estadoDe(e).passoEm = 0;
        let cedo = -1;
        for (let t = 0; t < 30 && estadoDe(e).fase !== "passo"; t += 2) await espera(2);
        cedo = e.location.x - x0;
        for (let t = 0; t < 30 && estadoDe(e).fase === "passo"; t += 2) await espera(2);
        quieto(e);
        check("passo curto: recua só durante o salto do clipe", cedo < 0.1 && e.location.x - x0 >= 3, `antes ${cedo.toFixed(1)}, total ${(e.location.x - x0).toFixed(1)}`);
        await some(e);
      }

      // ---- passagem de 2 blocos de altura ----
      for (const tipo of MAGOS) {
        const caixa = (x1: number, y1: number, z1: number, x2: number, y2: number, z2: number, id: string) =>
          dim.fillBlocks(new BlockVolume({ x: o.x + x1, y: y1, z: o.z + z1 }, { x: o.x + x2, y: y2, z: o.z + z2 }), id);
        // corredor de 2 x 2 entre o mago e o boneco
        caixa(13, 200, -2, 16, 202, -2, "minecraft:stone");
        caixa(13, 200, 1, 16, 202, 1, "minecraft:stone");
        caixa(13, 202, -1, 16, 202, 0, "minecraft:stone");
        await poe(0.5, 0);
        const e = await novo(tipo, 18.5, 0);
        const s = estadoDe(e);
        for (let t = 0; t < 120 && e.location.x > o.x + 12.9; t += 2) {
          s.prox = system.currentTick + 100000;
          await espera(2);
        }
        check(`${tipo}: atravessa passagem de 2 blocos`, e.location.x <= o.x + 12.9, `parou em ${(e.location.x - o.x).toFixed(1)}`);
        await some(e);
        caixa(13, 200, -2, 16, 202, 1, "minecraft:air");
      }

      // ---- os rivais se enfrentam ----
      {
        await poe(-30.5);
        const a = await novo("mago_brasa", 0.5, -6.5), b = await novo("mago_geada", 0.5, 6.5);
        estadoDe(a).prox = estadoDe(b).prox = system.currentTick;
        const soma = () => (a.isValid ? vida(a) + barreiraDe(a) : 0) + (b.isValid ? vida(b) + barreiraDe(b) : 0);
        const antes = soma();
        for (let t = 0; t < 300 && soma() >= antes; t += 10) await espera(10);
        check("os dois rivais lutam entre si", soma() < antes, `${antes.toFixed(1)} -> ${soma().toFixed(1)}`);
        await some(a);
        await some(b);
      }

      // ---- nascimento ----
      {
        await poe(0.5);
        check("cada um na sua terra", magoDoBioma("minecraft:desert")?.tipo === "mago_brasa" && magoDoBioma("minecraft:savanna")?.tipo === "mago_brasa" && magoDoBioma("minecraft:snowy_slopes")?.tipo === "mago_geada" && magoDoBioma("minecraft:frozen_peaks")?.tipo === "mago_geada" && !magoDoBioma("minecraft:ocean"));
        const tenta = () => {
          const l = nasceMago(p, { chance: 1, bioma: "minecraft:desert", duelo: false });
          for (const x of l) meus.add(x.id);
          return l;
        };
        worldSet("magos_dia", { dia: world.getDay(), total: 0, regioes: [] });
        zonasSemSpawn.push(() => true);
        check("longe de vila e de lugar pacífico", !tenta().length);
        zonasSemSpawn.pop();
        let l: Entity[] = [];
        for (let i = 0; i < 10 && !l.length; i++) l = tenta();
        const d = l[0] ? distXZ(l[0].location, p.location) : 0;
        check("nasce um, longe do jogador", l.length === 1 && l[0].typeId === "fendas:mago_brasa" && d >= 24 && l[0].hasTag(TAG_NATURAL), `${l.length} a ${d.toFixed(1)}`);
        check("um só por perto", !tenta().length);
        for (const x of l) await some(x);
        check("teto da região no dia", !tenta().length);
        worldSet("magos_dia", { dia: world.getDay(), total: 2, regioes: [] });
        check("teto do dia no mundo", !tenta().length);
        const solto = spawnMob(dim, "mago_geada", { x: o.x + 5, y: 200, z: o.z + 5 }, { tag: TAG_NATURAL })!;
        meus.add(solto.id);
        varreMagos();
        varreMagos();
        check("perto de alguém ele não se desfaz", solto.isValid);
        await some(solto);
        check("golpes dos dois somam 3 ou 4 de cada", MAGOS.every((m) => DO_MAGO[m].length >= 3 && DO_MAGO[m].every((g) => GOLPES[g])));
      }
      (p as unknown as { disconnect(): void }).disconnect();
    });
  } catch (err) {
    check("sem erro no teste", false, String(err) + " " + ((err as Error).stack ?? ""));
  } finally {
    worldSet("magos_dia", diaAntes);
  }
  log(`===== SIM (magosluta) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simmagosluta") void run();
});
