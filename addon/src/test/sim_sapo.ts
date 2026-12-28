/** Sapo do Brejo (magia/sapo.ts). scriptevent fendas:simsapo (SÓ no mundo de teste) */
import { CAJADO } from "../magia/varinhas_dados";
import { Entity, EquipmentSlot, ItemStack, system, world } from "@minecraft/server";
import { SKILLS } from "../build/memory";
import { castSelected } from "../classes/abilities";
import { getRT, maxMp, maxSt } from "../combat/state";
import { lockTarget, toggleLock } from "../combat/lockon";
import { getData } from "../core/data";
import { dealDamage, log, now } from "../core/util";
import { noRitmo, cancela, conjuracaoDe } from "../magia/conjuracao";
import { paraEfeitos } from "../magia/formas";
import { defineNivel } from "../magia/maestria";
import { SAPO, SAPO_ID, TIPO_SAPO, encerraSapo, engolivel, sapoTeste } from "../magia/sapo";
import { ficha } from "../ui/ficha";
import { palco, wait } from "./sim_poderes_shadar";

const MARCADO = "fendas_engolido";

async function run() {
  await palco("sapo", "herdeiro", 15400, async (T) => {
    const { check, p, C } = T;
    const dim = world.getDimension("overworld");
    const eq = p.getComponent("minecraft:equippable")!;
    /** golpes recebidos por criatura */
    const golpes = new Map<string, { t: number; dano: number; de?: string }[]>();
    const ouve = world.afterEvents.entityHurt.subscribe((ev) => {
      const L = golpes.get(ev.hurtEntity.id) ?? [];
      L.push({ t: system.currentTick, dano: ev.damage, de: ev.damageSource.damagingEntity?.id });
      golpes.set(ev.hurtEntity.id, L);
    });
    const de = (e: Entity) => golpes.get(e.id) ?? [];
    const soma = (e: Entity) => de(e).reduce((s, g) => s + g.dano, 0);

    const sapos = () => dim.getEntities({ type: TIPO_SAPO, location: C, maxDistance: 60 });
    const meu = () => sapoTeste.sapos.get(p.id);
    const solto = (e: Entity) => e.isValid && !e.hasTag(MARCADO) && !e.getEffect("invisibility") && e.getDynamicProperty("fendas:sapo") === undefined && !sapoTeste.presos.has(e.id);
    const retrato = (e: Entity) => (e.isValid ? `tag=${e.hasTag(MARCADO)} invis=${!!e.getEffect("invisibility")} preso=${sapoTeste.presos.has(e.id)} em ${[e.location.x - C.x, e.location.y - C.y, e.location.z - C.z].map((n) => n.toFixed(1))}` : "entidade inválida");
    const ate = async (f: () => boolean, max: number) => {
      for (let i = 0; i < max; i += 2) {
        if (f()) return true;
        await wait(2);
      }
      return f();
    };
    const limpa = async () => {
      cancela(p, "esquiva");
      encerraSapo(p.id);
      paraEfeitos();
      sapoTeste.lodos.clear();
      sapoTeste.pocas.length = 0;
      if (lockTarget(p)) toggleLock(p);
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
      eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:selo_sagrado", 1));
      d.learned = [...new Set([...(d.learned ?? []), SAPO_ID])];
      d.equip = [SAPO_ID];
      d.abilSel = { ...(d.abilSel ?? {}), selo: SAPO_ID };
      r.cd.delete(SAPO_ID);
      Object.assign(r, { mp: maxMp(d), st: maxSt(d), exhaustedUntil: 0, dodgeUntil: 0, livreEm: 0 });
      const antes = r.mp;
      const velho = meu(); // lançando de novo, o que vale é o sapo novo
      castSelected(p);
      await ate(() => !!meu() && meu() !== velho, noRitmo(conjuracaoDe(SAPO_ID).tempo, CAJADO.tempo) + 12);
      return { mana: antes - r.mp, cd: (r.cd.get(SAPO_ID) ?? 0) - now() };
    };
    const engoliu = (e: Entity) => ate(() => !!sapoTeste.presos.has(e.id) && !!e.getEffect("invisibility"), 160);
    const acabou = () => ate(() => !meu() && !sapos().length, SAPO.teto + 60);

    try {
      // ---- um inimigo ----
      await limpa();
      getData(p).maestria = undefined;
      const e = await T.alvo(0, 7);
      const id = e.id, h0 = T.vida(e);
      golpes.clear();
      const c = await lanca();
      check("cobra mana e recarga", c.mana > 20 && c.cd > 340 && c.cd <= 392, `mana ${c.mana.toFixed(1)}, recarga ${c.cd}`);
      check("o sapo nasce, um só", sapos().length === 1 && !!meu(), `${sapos().length}`);
      check("nível 1: duas abocanhadas", meu()?.max === 2, `${meu()?.max}`);
      check("puxa e engole", await engoliu(e), retrato(e));
      await wait(4);
      const s = meu();
      const perto = s ? Math.hypot(e.location.x - s.e.location.x, e.location.z - s.e.location.z) : 99;
      check("o engolido é a mesma entidade, na boca, sem perder vida", e.isValid && e.id === id && perto < 1.6 && Math.abs(T.vida(e) - h0) < 0.01, `distância ${perto.toFixed(2)}, vida ${h0} -> ${T.vida(e)}`);
      check("cospe e devolve visível e solto", await ate(() => solto(e), 100), retrato(e));
      await wait(4);
      const cuspida = soma(e);
      check("o cuspido leva dano do dono", cuspida > 0 && de(e).every((g) => g.de === p.id), `${cuspida.toFixed(2)} ${JSON.stringify(de(e))}`);
      check("vida coerente com os golpes", Math.abs(h0 - T.vida(e) - soma(e)) < 0.05, `${h0} - ${T.vida(e)} x ${soma(e)}`);
      const lista = () => de(e).map((g) => g.dano.toFixed(2)).join();
      check("o sapo mergulha e não sobra nenhum", await acabou(), `${sapos().length}, fase ${meu()?.fase}`);
      // sem o sapo, o que ainda fere é só o lodo
      const n1 = de(e).length;
      await wait(45);
      check("o lodo fere ao longo do tempo", de(e).length >= n1 + 2, `golpes ${n1} -> ${de(e).length}: ${lista()}`);
      await wait(SAPO.lodoDura + 40);
      const n2 = de(e).length;
      await wait(50);
      check("o lodo acaba", de(e).length === n2 && !sapoTeste.lodos.size, `${n2} -> ${de(e).length}, lodos ${sapoTeste.lodos.size}`);
      check("vida coerente no fim", e.isValid && e.id === id && Math.abs(h0 - T.vida(e) - soma(e)) < 0.05, `${h0} - ${T.vida(e)} x ${soma(e)}`);
      check("no fim: visível e solto", solto(e), retrato(e));

      // ---- em cima dos outros ----
      await limpa();
      const a = await T.alvo(0, 5), b = await T.alvo(1.5, 8), d3 = await T.alvo(-1.5, 8);
      golpes.clear();
      await lanca();
      await ate(() => sapoTeste.presos.size > 0, 120);
      const pego = [a, b, d3].find((x) => sapoTeste.presos.has(x.id));
      check("engole um deles", !!pego);
      if (pego) {
        const outros = [a, b, d3].filter((x) => x !== pego);
        await ate(() => solto(pego), 120);
        await wait(3);
        check("os outros apanham na queda", outros.some((x) => soma(x) > 0), `${outros.map((x) => soma(x).toFixed(2))}, cuspido ${soma(pego).toFixed(2)}`);
        const atingido = outros.find((x) => soma(x) > 0);
        check("quem apanhou leva menos que o cuspido", !!atingido && de(atingido)[0].dano < de(pego)[0].dano, `${atingido && de(atingido)[0].dano} x ${de(pego)[0]?.dano}`);
        check("e não repete o mesmo na abocanhada seguinte", await ate(() => sapoTeste.presos.size > 0 && !sapoTeste.presos.has(pego.id), 160), `presos ${[...sapoTeste.presos.keys()]}`);
      }

      // ---- travado primeiro ----
      await limpa();
      const pertoDele = await T.alvo(2, 4), longeDele = await T.alvo(-1, 10);
      await T.olha(longeDele);
      toggleLock(p);
      check("travou no de longe", lockTarget(p)?.id === longeDele.id, `${lockTarget(p)?.id} x ${longeDele.id}`);
      await lanca();
      await ate(() => sapoTeste.presos.size > 0, 160);
      check("o travado tem prioridade", sapoTeste.presos.has(longeDele.id) && !sapoTeste.presos.has(pertoDele.id), `presos ${[...sapoTeste.presos.keys()]}, longe ${longeDele.id}`);

      // ---- os que só são lambidos ----
      for (const [nome, faz] of [["elite", () => T.alvo(0, 6, true)], ["Nomeado", () => T.alvo(0, 6).then((x) => (x.addTag("fendas_nomeado"), x))], ["ajudante de chefe", () => T.alvo(0, 6).then((x) => (x.addTag("fendas_boss_add"), x))]] as const) {
        await limpa();
        const f = await faz();
        golpes.clear();
        check(`${nome}: não é engolível`, !engolivel(f));
        await lanca();
        let preso = false;
        await ate(() => ((preso ||= sapoTeste.presos.has(f.id)), de(f).length > 0), 140);
        await wait(2);
        preso ||= sapoTeste.presos.has(f.id);
        check(`${nome}: lambido, nunca engolido`, !preso && de(f).length > 0 && solto(f), `preso ${preso}, golpes ${de(f).length}, ${retrato(f)}`);
        check(`${nome}: fica lento`, !!f.getEffect("slowness"), `${f.getEffect("slowness")?.amplifier}`);
      }

      // ---- sem inimigo ----
      await limpa();
      const sem = await lanca();
      const mp = getRT(p).mp;
      check("sem inimigo: some sozinho", await ate(() => !meu() && !sapos().length, 100), `${sapos().length}`);
      check("e não cobra a mais", sem.mana > 20 && getRT(p).mp >= mp - 0.01, `${mp} -> ${getRT(p).mp}`);

      // ---- saídas de emergência ----
      const preparado = async () => {
        await limpa();
        const x = await T.alvo(0, 6);
        await lanca();
        check("(emergência) engoliu", await engoliu(x), retrato(x));
        return x;
      };
      let x = await preparado();
      const primeiro = meu();
      await lanca();
      check("lançar de novo: o sapo é outro", !!meu() && meu() !== primeiro);
      check("lançar de novo: devolve o engolido", solto(x), retrato(x));
      check("lançar de novo: um sapo só", sapos().length === 1, `${sapos().length}`);

      x = await preparado();
      meu()!.e.remove();
      await wait(4);
      check("sapo removido: devolve", solto(x) && !meu(), retrato(x));

      x = await preparado();
      sapoTeste.presos.clear(); // como depois de o servidor cair: só a marca ficou no bicho
      encerraSapo(p.id);
      sapoTeste.varre();
      await wait(4);
      check("servidor reiniciado: a varredura devolve", solto(x), retrato(x));

      x = await preparado();
      for (const ef of ["resistance", "fire_resistance"]) p.addEffect(ef, 300, { amplifier: 4 });
      p.teleport({ x: 0, y: 90, z: 0 }, { dimension: world.getDimension("nether") });
      await wait(20);
      check("dono troca de dimensão: devolve, sem sapo", solto(x) && !meu() && !sapos().length, `${retrato(x)} sapos ${sapos().length}`);
      p.teleport({ x: C.x, y: C.y, z: C.z }, { dimension: dim });
      await wait(60);

      x = await preparado();
      p.kill();
      await wait(6);
      check("dono morre: devolve, sem sapo", solto(x) && !meu() && !sapos().length, `${retrato(x)} sapos ${sapos().length}`);
      await T.renasce(T.eu, 0, 0);

      // ---- morrer na boca ----
      x = await preparado();
      let morte: { quem?: string; invis: boolean } | undefined;
      const mid = x.id;
      const h = world.afterEvents.entityDie.subscribe((ev) => {
        if (ev.deadEntity.id === mid) morte = { quem: ev.damageSource.damagingEntity?.id, invis: !!ev.deadEntity.getEffect("invisibility") };
      });
      await wait(12);
      dealDamage(x, 100000, T.amigo.p, "magic");
      await wait(10);
      world.afterEvents.entityDie.unsubscribe(h);
      check("morre fora da boca, com crédito do dono", !!morte && morte.quem === p.id && !morte.invis && !sapoTeste.presos.has(mid), JSON.stringify(morte));

      // ---- maestria ----
      const caminho = async (via: "a" | "b") => {
        await limpa();
        getData(p).learned = [SAPO_ID];
        defineNivel(p, SAPO_ID, 5);
        getData(p).maestria![SAPO_ID].via = via;
        const y = await T.alvo(0, 6);
        golpes.clear();
        await lanca();
        const info = { max: meu()?.max, gula: meu()?.gula, lodo: meu()?.lodo };
        const t0 = system.currentTick;
        await engoliu(y);
        await ate(() => solto(y), 100);
        return { ...info, ate: system.currentTick - t0, pocas: sapoTeste.pocas.length, lodo: sapoTeste.lodos.get(y.id)?.dano ?? 0 };
      };
      const gula = await caminho("a"), lodo = await caminho("b");
      check("Gula: quatro abocanhadas", gula.max === 4 && !!gula.gula, JSON.stringify(gula));
      check("Gula: engole mais depressa", gula.ate < lodo.ate, `${gula.ate} x ${lodo.ate}`);
      check("Lodo: três abocanhadas, poça e lodo mais forte", lodo.max === 3 && lodo.pocas === 1 && gula.pocas === 0 && lodo.lodo > gula.lodo * 1.3, `${JSON.stringify(gula)} ${JSON.stringify(lodo)}`);

      await limpa();
      getData(p).maestria = undefined;
      const texto = ficha(p, `skill:${SAPO_ID}`);
      check("ficha com lore e exigência", texto.includes("sem querer") && !!SKILLS[SAPO_ID].req.fe, JSON.stringify(texto));
      check("nenhum sapo nem engolido sobra", !sapos().length && !sapoTeste.presos.size && !dim.getEntities({ tags: [MARCADO], location: C, maxDistance: 60 }).length, `${sapos().length} ${sapoTeste.presos.size}`);
    } finally {
      world.afterEvents.entityHurt.unsubscribe(ouve);
      encerraSapo(p.id);
      log("[simsapo] fim dos casos em", C.x);
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simsapo") void run().catch((e) => log("ERRO [simsapo]", String(e), (e as Error).stack ?? ""));
});
