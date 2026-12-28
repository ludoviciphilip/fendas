/** Nuvem de Estimação (magia/nuvem.ts). scriptevent fendas:simnuvem (SÓ no mundo de teste) */
import { CAJADO } from "../magia/varinhas_dados";
import { BlockVolume, Entity, EquipmentSlot, ItemStack, system, world } from "@minecraft/server";
import { SKILLS } from "../build/memory";
import { castSelected } from "../classes/abilities";
import { lockTarget, toggleLock } from "../combat/lockon";
import { getRT, maxMp, maxSt } from "../combat/state";
import { getData } from "../core/data";
import { health, log, now } from "../core/util";
import { noRitmo, cancela, conjuracaoDe } from "../magia/conjuracao";
import { aplica, limpaEstados, tem } from "../magia/estados";
import { paraEfeitos } from "../magia/formas";
import { defineNivel, escolheVia } from "../magia/maestria";
import { NUVEM, NUVEM_ID, TIPO_NUVEM, encerraNuvem, nuvemTeste } from "../magia/nuvem";
import { ficha } from "../ui/ficha";
import { palco, wait } from "./sim_poderes_shadar";

async function run() {
  await palco("nuvem", "herdeiro", 18000, async (T) => {
    const { check, p, C } = T;
    const dim = world.getDimension("overworld");
    const eq = p.getComponent("minecraft:equippable")!;
    const golpes = new Map<string, { t: number; dano: number; de?: string }[]>();
    const ouve = world.afterEvents.entityHurt.subscribe((ev) => {
      const L = golpes.get(ev.hurtEntity.id) ?? [];
      L.push({ t: system.currentTick, dano: ev.damage, de: ev.damageSource.damagingEntity?.id });
      golpes.set(ev.hurtEntity.id, L);
    });
    const de = (e: Entity) => golpes.get(e.id) ?? [];
    const soma = (L: { dano: number }[]) => L.reduce((s, g) => s + g.dano, 0);
    const nuvens = () => dim.getEntities({ type: TIPO_NUVEM, location: C, maxDistance: 60 });
    const minha = () => nuvemTeste.nuvens.get(p.id);
    const ate = async (f: () => boolean, max: number) => {
      for (let i = 0; i < max; i += 2) {
        if (f()) return true;
        await wait(2);
      }
      return f();
    };
    const limpa = async () => {
      cancela(p, "esquiva");
      encerraNuvem(p.id);
      paraEfeitos();
      if (lockTarget(p)) toggleLock(p);
      limpaEstados(p.id);
      T.limpa();
      await T.poe(T.eu, 0, 0);
      await T.poe(T.amigo, -14, -14);
      await T.olha({ x: C.x, y: C.y + 1.2, z: C.z + 12 });
      await wait(10);
      golpes.clear();
    };
    /** lança pelo caminho de verdade; devolve mana gasta e recarga */
    const lanca = async () => {
      const d = getData(p), r = getRT(p);
      eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:cajado_aprendiz", 1));
      d.learned = [...new Set([...(d.learned ?? []), NUVEM_ID])];
      d.equip = [NUVEM_ID];
      d.abilSel = { ...(d.abilSel ?? {}), cajado: NUVEM_ID };
      r.cd.delete(NUVEM_ID);
      Object.assign(r, { mp: maxMp(d), st: maxSt(d), exhaustedUntil: 0, dodgeUntil: 0, livreEm: 0 });
      const antes = r.mp, velha = minha();
      castSelected(p);
      await ate(() => !!minha() && minha() !== velha, noRitmo(conjuracaoDe(NUVEM_ID).tempo, CAJADO.tempo) + 12);
      return { mana: antes - r.mp, cd: (r.cd.get(NUVEM_ID) ?? 0) - now(), t: now() };
    };
    const acabou = (max = NUVEM.dura + 60) => ate(() => !minha() && !nuvens().length, max);
    /** os golpes grandes são os raios: a chuva é 0,12 deles */
    const raios = (L: { dano: number; t: number }[]) => {
      const topo = Math.max(0, ...L.map((g) => g.dano));
      return L.filter((g) => g.dano > topo * 0.45);
    };
    const resumo = (L: { dano: number; t: number }[], t0: number) => L.map((g) => `${g.t - t0}:${g.dano.toFixed(1)}`).join(" ");

    try {
      // ---- um inimigo, do começo ao fim ----
      await limpa();
      getData(p).maestria = undefined;
      const e = await T.alvo(0, 7);
      // se o boneco sumir no meio do caso, o registro diz quando, onde e como
      const lugar = (x: Entity) => `${(x.location.x - C.x).toFixed(1)},${(x.location.y - C.y).toFixed(1)},${(x.location.z - C.z).toFixed(1)}`;
      const inicio = system.currentTick;
      const rastro: string[] = [];
      let sumiu = "";
      const morreu = world.afterEvents.entityDie.subscribe((ev) => {
        if (ev.deadEntity.id === e.id) sumiu += ` morreu (${ev.damageSource.cause}) no tick ${system.currentTick - inicio}`;
      });
      const saiu = world.beforeEvents.entityRemove.subscribe((ev) => {
        const x = ev.removedEntity;
        if (x.id === e.id) sumiu += ` removido no tick ${system.currentTick - inicio} em ${lugar(x)} vida ${T.vida(x)}`;
      });
      const segue = system.runInterval(() => {
        if (e.isValid) rastro.push(`${system.currentTick - inicio}:${lugar(e)}`);
      }, 20);
      golpes.clear();
      const c = await lanca();
      check("cobra mana e recarga", c.mana > 20 && c.mana <= 31 && c.cd > 330 && c.cd <= 386, `mana ${c.mana.toFixed(1)}, recarga ${c.cd}`);
      check("nasce uma nuvem só", nuvens().length === 1 && !!minha(), `${nuvens().length}`);
      const estados: { t: number; e: number; cansada: boolean }[] = [];
      const olho = system.runInterval(() => {
        const s = minha();
        if (!s?.e.isValid) return;
        const est = Number(s.e.getProperty("fendas:estado")), cansada = s.e.getProperty("fendas:cansada") === true;
        const u = estados[estados.length - 1];
        if (!u || u.e !== est || u.cansada !== cansada) estados.push({ t: now() - c.t, e: est, cansada });
      }, 1);
      check("chega em cima do alvo", await ate(() => minha()?.fase === "chove", 120), `${minha()?.fase}`);
      let s = minha();
      if (s) {
        const q = s.e.location;
        check("paira acima da cabeça", Math.hypot(q.x - e.location.x, q.z - e.location.z) < 1.6 && q.y > e.getHeadLocation().y + 0.5, `dx ${(q.x - e.location.x).toFixed(2)} dz ${(q.z - e.location.z).toFixed(2)} acima ${(q.y - e.getHeadLocation().y).toFixed(2)}`);
      }
      e.removeEffect("slowness");
      // solto só até a próxima gota: sem a lentidão ele sai andando
      await ate(() => e.getEffect("slowness")?.amplifier === 0, NUVEM.cadaChuva + 10);
      check("a chuva molha", tem(e, "molhado"));
      check("e deixa lento de leve", e.getEffect("slowness")?.amplifier === 0, `${e.getEffect("slowness")?.amplifier}`);
      e.addEffect("slowness", 4000, { amplifier: 10, showParticles: false });
      e.teleport(T.em(0, 7));
      check("a nuvem vai embora sozinha", await acabou(), `${nuvens().length}, fase ${minha()?.fase}`);
      system.clearRun(olho);
      system.clearRun(segue);
      world.afterEvents.entityDie.unsubscribe(morreu);
      world.beforeEvents.entityRemove.unsubscribe(saiu);
      check("o boneco fica até o fim", e.isValid, `${sumiu || "sem registro de morte nem de remoção"}; rastro ${rastro.join(" ")}`);
      const L = de(e), R = raios(L);
      check("o dano é do dono", L.length > 0 && L.every((g) => g.de === p.id), `${L.length}`);
      check("dois raios ou mais", R.length >= 2, resumo(L, c.t));
      check("o raio dá a maior parte", soma(R) > soma(L) * 0.55, `raios ${soma(R).toFixed(1)} de ${soma(L).toFixed(1)}: ${resumo(L, c.t)}`);
      const maxima = e.isValid ? (health(e)?.effectiveMax ?? 0) : 0;
      check("vida coerente com os golpes", e.isValid && Math.abs(maxima - T.vida(e) - soma(L)) < 0.6, `${maxima} - ${T.vida(e)} x ${soma(L).toFixed(2)}`);
      check("não põe fogo", !e.getComponent("minecraft:onfire"));
      const ordem = estados.map((x) => x.e).join("");
      check("clipes: surge, parada, chove, incha, raio, some", ordem.startsWith("10") && ordem.includes("234") && ordem.endsWith("5"), ordem);
      const cansou = estados.find((x) => x.cansada);
      check("cansa nos últimos 4 s", !!cansou && cansou.t > NUVEM.dura - NUVEM.cansa - 20 && cansou.t < NUVEM.dura - NUVEM.cansa + 10, JSON.stringify(cansou));
      check("cansada não começa raio", !!cansou && !estados.some((x) => x.t > cansou.t + 1 && x.e === 3), JSON.stringify(estados));
      check("cansada ainda chove", !!cansou && L.some((g) => g.t - c.t > cansou.t + 10), resumo(L, c.t));
      const primeiroSeco = R[0] ? R[0].t - c.t : 999;
      /** metade do menor raio visto: acima disso não é chuva */
      const regua = Math.min(...R.map((g) => g.dano)) * 0.5;

      // ---- molhado de outra magia: o raio vem antes; e a chuva apaga o fogo ----
      await limpa();
      const m = await T.alvo(0, 7);
      aplica(m, "molhado", p, 400);
      golpes.clear();
      const cm = await lanca();
      await ate(() => de(m).some((g) => g.dano > regua), 160);
      const rm = de(m).find((g) => g.dano > regua);
      check("em quem já está molhado o raio vem antes", !!rm && rm.t - cm.t < primeiroSeco - 10, `${rm && rm.t - cm.t} x ${primeiroSeco}`);

      await limpa();
      const f = await T.alvo(0, 6);
      await lanca();
      await ate(() => minha()?.fase === "chove", 120);
      f.setOnFire(8, true);
      await wait(NUVEM.cadaChuva + 6);
      check("a chuva apaga o fogo", !f.getComponent("minecraft:onfire"), `${f.getComponent("minecraft:onfire")?.onFireTicksRemaining}`);

      // ---- morreu: procura outro ----
      await limpa();
      const um = await T.alvo(0, 5), dois = await T.alvo(6, 7);
      await lanca();
      await ate(() => minha()?.fase === "chove", 120);
      check("vai no mais perto", minha()?.alvo?.id === um.id, `${minha()?.alvo?.id} x ${um.id}`);
      um.kill();
      check("o alvo morre: vai para o outro", await ate(() => minha()?.alvo?.id === dois.id && de(dois).length > 0, 120), `${minha()?.alvo?.id} x ${dois.id}, golpes ${de(dois).length}`);

      // ---- travado primeiro ----
      await limpa();
      const perto = await T.alvo(2, 4), longe = await T.alvo(-1, 11);
      await T.olha(longe);
      toggleLock(p);
      check("travou no de longe", lockTarget(p)?.id === longe.id, `${lockTarget(p)?.id} x ${longe.id}`);
      await lanca();
      check("o travado tem prioridade", await ate(() => minha()?.alvo?.id === longe.id, 60), `${minha()?.alvo?.id} x longe ${longe.id}, perto ${perto.id}, mira ${lockTarget(p)?.id}`);

      // ---- teto baixo e cara de quem joga ----
      await limpa();
      const X = Math.floor(C.x), Y = C.y, Z = Math.floor(C.z);
      const teto = new BlockVolume({ x: X - 4, y: Y + 3, z: Z - 3 }, { x: X + 4, y: Y + 3, z: Z + 9 });
      dim.fillBlocks(teto, "minecraft:stone");
      const baixo = await T.alvo(0, 5);
      await lanca();
      await ate(() => minha()?.fase === "chove", 120);
      let alto = 0;
      for (let i = 0; i < 20; i++) {
        await wait(2);
        alto = Math.max(alto, (minha()?.e.location.y ?? 0) - Y);
      }
      check("teto baixo: a nuvem desce", alto > 0 && alto + 0.8 <= 3.01, `altura ${alto.toFixed(2)}`);
      check("teto baixo: ainda chove", de(baixo).length > 0, `${de(baixo).length}`);
      baixo.teleport(T.em(0, 1.1));
      await wait(30);
      s = minha();
      if (s) {
        const q = s.e.location, h = Math.hypot(q.x - p.location.x, q.z - p.location.z), olhoY = p.getHeadLocation().y;
        check("não fica na cara de quem joga", h > 1.5 || q.y > olhoY + 0.7 || q.y + 0.8 < olhoY - 0.5, `distância ${h.toFixed(2)}, base ${(q.y - olhoY).toFixed(2)} do olho`);
      } else check("não fica na cara de quem joga", false, "sem nuvem");
      dim.fillBlocks(teto, "minecraft:air");

      // ---- sem inimigo, relançar e saídas ----
      await limpa();
      await lanca();
      check("sem inimigo: some sozinha", await acabou(160), `${nuvens().length}`);
      await T.alvo(0, 6);
      await lanca();
      const primeira = minha();
      await lanca();
      check("lançar de novo: outra nuvem, uma só", !!minha() && minha() !== primeira && nuvens().length === 1, `${nuvens().length}`);
      minha()!.e.remove();
      await wait(4);
      check("nuvem removida: encerra", !minha(), `${!!minha()}`);
      await lanca();
      for (const ef of ["resistance", "fire_resistance"]) p.addEffect(ef, 300, { amplifier: 4 });
      p.teleport({ x: 0, y: 90, z: 0 }, { dimension: world.getDimension("nether") });
      await wait(20);
      check("dono troca de dimensão: some", !minha() && !nuvens().length, `${nuvens().length}`);
      p.teleport({ x: C.x, y: C.y, z: C.z }, { dimension: dim });
      await wait(60);
      await lanca();
      p.kill();
      await wait(6);
      check("dono morre: some", !minha() && !nuvens().length, `${nuvens().length}`);
      await T.renasce(T.eu, 0, 0);

      // ---- maestria ----
      const salto = async (via?: "a") => {
        await limpa();
        getData(p).maestria = undefined;
        getData(p).learned = [NUVEM_ID];
        if (via) {
          defineNivel(p, NUVEM_ID, 5);
          escolheVia(p, NUVEM_ID, via);
        }
        const a = await T.alvo(0, 6), b = await T.alvo(3.5, 6);
        golpes.clear();
        await lanca();
        for (let i = 0; i < 90; i++) {
          if (b.isValid) aplica(b, "molhado", p, 100);
          await wait(2);
        }
        return { a: raios(de(a)).filter((g) => g.dano > regua).length, b: de(b).filter((g) => g.dano > regua).length, lista: de(b).map((g) => g.dano.toFixed(1)).join() };
      };
      const sem = await salto(), temporal = await salto("a");
      check("sem maestria o raio não salta", sem.b === 0, JSON.stringify(sem));
      check("Temporal: o raio salta para outro molhado", temporal.b >= 1, JSON.stringify(temporal));

      await limpa();
      getData(p).maestria = undefined;
      getData(p).learned = [NUVEM_ID];
      defineNivel(p, NUVEM_ID, 5);
      escolheVia(p, NUVEM_ID, "b");
      const cc = await lanca();
      await wait(100);
      await T.poe(T.eu, 0, -10);
      await wait(60);
      s = minha();
      check("Companhia: sem inimigo, segue o dono", !!s && Math.hypot(s.e.location.x - p.location.x, s.e.location.z - p.location.z) < 3.5, s ? `${Math.hypot(s.e.location.x - p.location.x, s.e.location.z - p.location.z).toFixed(1)}` : "sumiu");
      p.addEffect("fire_resistance", 200, { amplifier: 0, showParticles: false });
      p.setOnFire(8, true);
      await wait(20);
      check("Companhia: apaga o fogo no dono", !p.getComponent("minecraft:onfire"), `${p.getComponent("minecraft:onfire")?.onFireTicksRemaining}`);
      await ate(() => now() - cc.t > NUVEM.dura + 40, NUVEM.dura);
      check("Companhia: dura mais", !!minha(), `${now() - cc.t}`);
      check("Companhia: e acaba", await acabou(NUVEM.duraCompanhia), `${nuvens().length}`);

      await limpa();
      getData(p).maestria = undefined;
      const texto = ficha(p, `skill:${NUVEM_ID}`);
      check("ficha com lore e exigência", texto.includes("Não obedece") && !!SKILLS[NUVEM_ID].req.int, JSON.stringify(texto));
      check("nenhuma nuvem sobra", !nuvens().length && !nuvemTeste.nuvens.size, `${nuvens().length} ${nuvemTeste.nuvens.size}`);
    } finally {
      world.afterEvents.entityHurt.unsubscribe(ouve);
      encerraNuvem(p.id);
      log("[simnuvem] fim dos casos em", C.x);
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simnuvem") void run().catch((e) => log("ERRO [simnuvem]", String(e), (e as Error).stack ?? ""));
});
