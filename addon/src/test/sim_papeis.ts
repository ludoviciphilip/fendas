/** Papéis das origens mágicas (0.15.52): passivas, tetos, magias iniciais e golpe do artefato. scriptevent fendas:simpapeis (SÓ no mundo de teste) */
import { efeitoEm } from "../realm/afinidades";
import { Entity, EquipmentSlot, ItemStack, system, world } from "@minecraft/server";
import { ORIGIN_EXTRA, ORIGIN_SKILL, SKILLS, missingReq, semRequisito } from "../build/memory";
import { ABILITIES, castSelected, custoMana } from "../classes/abilities";
import { CLASSES, CLASS_BY_ID } from "../classes/defs";
import { getMarks } from "../combat/combat";
import { getRT, maxMp, maxSt, setClass } from "../combat/state";
import { ATTR_KEYS, getData } from "../core/data";
import { dealDamage, health, now } from "../core/util";
import { cancela, estaConjurando } from "../magia/conjuracao";
import { artefatoTeste } from "../magia/artefatos";
import { toca } from "../magia/formas";
import { efeitoDe } from "../magia/maestria";
import { PASSIVAS, antesDaMagia, cargaPronta, coroDe, desafina, desafinado, ecoArcano, elementoDe, passivaTeste, seiva } from "../magia/passivas";
import { palco, wait } from "./sim_poderes_shadar";

/** dano por minuto do Guerreiro de nível 1 com espada de ferro, contando o fôlego (docs/MAGIA.md, 0.15.51) */
const GUERREIRO = 617;
const MAGICAS = ["mago", "bruxo", "feiticeiro", "druida", "bardo"];

async function run() {
  await palco("papeis", "herdeiro", 15800, async (T) => {
    const { check, p, amigo, C } = T;
    const q = amigo.p;
    const d = () => getData(p);
    const r = () => getRT(p);
    const eq = () => p.getComponent("minecraft:equippable")!;
    const nasce = (cls: string) => {
      setClass(p, cls);
      Object.assign(d(), { race: "", lvl: 1, maestria: {}, familiares: undefined });
      for (const k of ATTR_KEYS) d().bonus[k] = 0;
    };
    const pronto = async (cls: string) => {
      cancela(p, "item");
      T.limpa();
      await T.poe(T.eu, 0, 0);
      await T.poe(amigo, -18, -18);
      nasce(cls);
      eq().setEquipment(EquipmentSlot.Offhand, undefined);
      Object.assign(r(), { mp: maxMp(d()), st: maxSt(d()), exhaustedUntil: 0, dodgeUntil: 0, livreEm: 0, sustenta: undefined });
      r().cd.clear();
      passivaTeste.cargas.clear();
      passivaTeste.descanso.clear();
      passivaTeste.desafinados.clear();
      await T.olha({ x: C.x, y: C.y + 1.2, z: C.z + 7 });
      await wait(5);
    };
    const perdeu = (e: Entity, de: number) => de - T.vida(e);
    /** inimigo comum, sem couraça nem vida multiplicada */
    const comumEm = async (z: number) => {
      const e = T.dim.spawnEntity("minecraft:husk" as never, T.em(0, z));
      e.addTag("fendas_teste");
      e.addEffect("slowness", 4000, { amplifier: 10, showParticles: false });
      await wait(10);
      return e;
    };
    const lanca = async (id: string, foco: string) => {
      d().learned = [...new Set([...(d().learned ?? []), id])];
      d().equip = [id];
      d().abilSel = { cajado: id, selo: id, instrumento: id };
      eq().setEquipment(EquipmentSlot.Mainhand, new ItemStack(foco, 1));
      r().cd.delete(id);
      const mp = r().mp, t0 = system.currentTick;
      castSelected(p);
      while (estaConjurando(p) && system.currentTick - t0 < 120) await wait(1);
      return mp - r().mp;
    };
    const CAJADO = "fendas:cajado_aprendiz", SELO = "fendas:selo_sagrado", VARINHA = "fendas:varinha_aprendiz", VIOLINO = "fendas:violino_tempestade";

    try {
      // ---- textos e magias iniciais ----
      for (const id of MAGICAS) {
        const c = CLASS_BY_ID.get(id)!;
        nasce(id);
        const magias = [ORIGIN_SKILL[id], ...(ORIGIN_EXTRA[id] ?? [])];
        const falta = magias.filter((m) => missingReq(p, m).length);
        check(`${id}: usa tudo o que sabe no nível 1`, !falta.length, falta.join(", "));
        check(`${id}: passiva curta e sem jargão`, c.passive.includes(": ") && c.passive.length <= 160 && !/tick|buff|debuff|DoT/i.test(c.passive + c.role), `${c.passive.length}`);
      }
      const sabe = (id: string) => [ORIGIN_SKILL[id], ...(ORIGIN_EXTRA[id] ?? [])];
      check("mago começa com o orbe (área)", sabe("mago").includes("orbe"));
      check("bruxo começa com a maldição", sabe("bruxo").includes("maldicao"));
      check("feiticeiro começa com dois elementos diferentes", new Set(sabe("feiticeiro").map(elementoDe).filter(Boolean)).size >= 2, sabe("feiticeiro").join(","));
      check("druida começa com cura em volta", sabe("druida").includes("bosque"));
      check("bardo começa com um reforço e um ataque", sabe("bardo").includes("marcha_trovao") && sabe("bardo").includes("estrondo"));
      check("todas as origens têm magia inicial conhecida", CLASSES.every((c) => !!ABILITIES.get(ORIGIN_SKILL[c.id]) && !!SKILLS[ORIGIN_SKILL[c.id]]));

      // ---- cura e barreira sem desconto; Luz e Bosque desde o começo ----
      for (const id of ["luz", "barreira_arcana", "juramento_luz"]) check(`${id}: força cheia no nível 1`, efeitoDe(id, 1).poder === 1 && efeitoDe(id, 5).poder > 1.15, `${efeitoDe(id, 1).poder}`);
      check("dano segue em 85% no nível 1", efeitoDe("orbe", 1).poder === 0.85);
      for (const [id, teto] of [["luz", 12.5], ["bosque", 14.5]] as const) {
        const um = (ABILITIES.get(id)!.cd * efeitoDe(id, 1).recarga) / 20, cinco = (ABILITIES.get(id)!.cd * efeitoDe(id, 5).recarga) / 20;
        check(`${id}: recarga jogável, e o quinto ainda melhora`, um <= teto && cinco < um && cinco > 8, `${um.toFixed(1)} -> ${cinco.toFixed(1)} s`);
      }

      // ---- Mago: eco e mana ----
      await pronto("mago");
      let a = await T.alvo(0, 6), b = await T.alvo(1.5, 6), fora = await T.alvo(-4.5, 6);
      const eco = async (pegos: Entity[], custo = 20) => {
        Object.assign(r(), { mp: 0, sustenta: "teste" });
        ecoArcano(p, T.dim, a.location, 3, 100, pegos, custo);
        await wait(14);
        return r().mp;
      };
      let [ha, hf] = [T.vida(a), T.vida(fora)];
      let mana = await eco([a, b]);
      check("mago: o eco fere quem estava fora do estouro", perdeu(fora, hf) > 0, `${perdeu(fora, hf)}`);
      check("mago: e não fere de novo quem já levou", perdeu(a, ha) === 0);
      check("mago: três alvos devolvem mana, até metade do custo", mana === Math.min(PASSIVAS.mago.porAlvo * 2, 10), `${mana}`);
      await wait(12);
      mana = await eco([a, b], 6);
      check("mago: teto, nunca mais que metade do que a magia custou", mana === 3, `${mana}`);
      fora.remove();
      await wait(12);
      b.remove();
      mana = await eco([a]);
      check("mago: um alvo só não devolve nada", mana === 0, `${mana}`);
      mana = await eco([]);
      check("mago: sem inimigo, nada", mana === 0, `${mana}`);
      nasce("guerreiro");
      b = await T.alvo(1.5, 6);
      fora = await T.alvo(-4.5, 6);
      hf = T.vida(fora);
      mana = await eco([a, b]);
      check("outra origem não ecoa", mana === 0 && perdeu(fora, hf) === 0, `${mana}`);
      await pronto("mago");
      a = await T.alvo(0, 6);
      b = await T.alvo(1.5, 6);
      await T.olha(a);
      ha = T.vida(a);
      r().sustenta = "teste";
      const custo = custoMana(p, ABILITIES.get("orbe")!);
      await lanca("orbe", CAJADO);
      await wait(40);
      const liquido = maxMp(d()) - r().mp;
      check("mago: orbe em dois devolve parte, nunca tudo", perdeu(a, ha) > 0 && liquido < custo && liquido >= custo * (1 - PASSIVAS.mago.teto) - 0.01, `custou ${custo.toFixed(1)}, saiu ${liquido.toFixed(1)}`);

      // ---- Bruxo: dura mais e pula ----
      for (const cls of ["bruxo", "guerreiro"]) {
        await pronto(cls);
        const L = [await T.alvo(0, 5), await T.alvo(5, 5), await T.alvo(10, 5), await T.alvo(15, 5)];
        await T.olha(L[0]);
        semRequisito.add(p.id);
        await lanca("maldicao", VARINHA);
        semRequisito.delete(p.id);
        Object.assign(r(), { mp: 0, sustenta: "teste" });
        const resta = (e: Entity) => getMarks(e).cursedUntil - now();
        const dura = resta(L[0]);
        const meta = cls === "bruxo" ? 160 * PASSIVAS.bruxo.dura : 160;
        // o Presságio do Bruxo estica um pouco mais por cima
        check(`${cls}: a maldição dura o esperado`, dura > meta - 15 && dura <= meta * 1.1, `${dura}`);
        check(`${cls}: os longe ficam de fora`, resta(L[1]) <= 0);
        const tempos = [dura];
        for (let i = 0; i < 3; i++) {
          if (resta(L[i]) <= 0) break;
          await wait(10);
          L[i].kill();
          await wait(4);
          tempos.push(Math.max(0, resta(L[i + 1])));
        }
        if (cls === "bruxo") {
          check("bruxo: pula para o vizinho, com o tempo que faltava", tempos[1] > 0 && tempos[1] < tempos[0] && tempos[2] > 0 && tempos[2] < tempos[1], tempos.join(" > "));
          check("bruxo: teto de dois pulos", tempos[3] === 0, tempos.join(" > "));
          check("bruxo: teto de mana por maldição", r().mp > 0 && r().mp <= PASSIVAS.bruxo.pote, `${r().mp}`);
        } else check("outra origem: a maldição não pula nem devolve mana", tempos[1] === 0 && r().mp === 0, `${tempos.join(" > ")} ${r().mp}`);
      }

      // ---- Feiticeiro: carga num alvo só ----
      await pronto("feiticeiro");
      a = await T.alvo(0, 6);
      b = await T.alvo(4, 6);
      const toque = async (e: Entity, dominio: "fogo" | "raio", semFoco = false) => {
        await wait(12);
        health(e)!.resetToMaxValue(); // a soma dos toques passava da vida dele
        const h = T.vida(e);
        toca(p, e, { dominio, dano: 100, semElemento: true, semFoco });
        await wait(1);
        return perdeu(e, h);
      };
      // o boneco é morto-vivo, fraco a fogo: cada elemento se compara com a própria base
      const base = await toque(a, "fogo"), baseRaio = await toque(a, "raio");
      const vezes = (x: number, b0 = baseRaio) => x / b0;
      const carregado = (x: number, b0 = baseRaio) => Math.abs(vezes(x, b0) - PASSIVAS.feiticeiro.mult) < 0.05;
      const comum = (x: number) => Math.abs(vezes(x) - 1) < 0.05;
      check("feiticeiro: esperando, está pronta", cargaPronta(p) && base > 0, `${base}`);
      antesDaMagia(p, "lanca_raios");
      check("feiticeiro: golpe de artefato não gasta a carga", comum(await toque(a, "raio", true)));
      const um = await toque(a, "raio");
      check("feiticeiro: a carregada bate mais forte", carregado(um), vezes(um).toFixed(2));
      check("feiticeiro: num alvo só", comum(await toque(b, "raio")));
      antesDaMagia(p, "lanca_raios");
      check("feiticeiro: repetir o elemento sem esperar não carrega", comum(await toque(a, "raio")));
      antesDaMagia(p, "brasa");
      check("feiticeiro: trocar de elemento carrega", carregado(await toque(a, "fogo"), base));
      await wait(PASSIVAS.feiticeiro.espera);
      antesDaMagia(p, "brasa");
      check("feiticeiro: esperar carrega de novo", carregado(await toque(b, "fogo"), base));
      const desfaz = antesDaMagia(p, "lanca_raios");
      desfaz();
      check("feiticeiro: magia que não sai não gasta a carga", passivaTeste.cargas.get(p.id)?.elemento === "fogo");
      check("sustentada, canção e magia de mana não contam", !elementoDe("rajada_fogo") && !elementoDe("estrondo") && !elementoDe("orbe") && elementoDe("lanca_raios") === "raio");
      nasce("mago");
      passivaTeste.cargas.clear();
      antesDaMagia(p, "lanca_raios");
      check("outra origem não carrega", comum(await toque(a, "raio")));
      // pelo lançamento de verdade: a primeira sai carregada, a repetida não
      await pronto("feiticeiro");
      a = await comumEm(6);
      await T.olha(a);
      const raio = async () => {
        await wait(15);
        health(a)!.resetToMaxValue();
        r().mp = maxMp(d());
        // só o primeiro golpe é o raio: a marca dele ainda solta um segundo choque
        let primeiro = 0;
        const ouve = world.afterEvents.entityHurt.subscribe((ev) => void (ev.hurtEntity.id === a.id && (primeiro ||= ev.damage)));
        await lanca("lanca_raios", VARINHA);
        await wait(2);
        world.afterEvents.entityHurt.unsubscribe(ouve);
        return primeiro;
      };
      const r1 = await raio(), r2 = await raio();
      check("lança de raios: carregada e depois comum", r2 > 0 && r1 > r2 * 1.4, `${r1.toFixed(1)} / ${r2.toFixed(1)}`);

      // ---- Druida: a seiva ----
      await pronto("druida");
      await T.poe(amigo, 3, 0);
      const max = health(q)!.effectiveMax;
      const fere = (v: number) => health(q)!.setCurrentValue(max * v);
      const ganho = (id: string) => {
        const h = T.vida(q);
        seiva(p, id);
        return T.vida(q) - h;
      };
      fere(1);
      health(p)!.resetToMaxValue();
      check("druida: ninguém ferido, nada", ganho("bosque") === 0 && !passivaTeste.descanso.size);
      fere(0.4);
      const g = ganho("bosque");
      check("druida: o mais ferido recebe parte da vida", Math.abs(g - max * PASSIVAS.druida.parte) < 0.1, `${g.toFixed(2)} de ${max}`);
      check("druida: teto, um por vez a cada 10 s", ganho("bosque") === 0);
      passivaTeste.descanso.clear();
      check("druida: magia de ataque não sobra nada", ganho("orbe") === 0);
      nasce("guerreiro");
      check("outra origem não tem seiva", ganho("bosque") === 0);
      await pronto("druida");
      await T.poe(amigo, 3, 0);
      fere(0.4);
      const antes = T.vida(q);
      semRequisito.add(p.id);
      await lanca("bosque", SELO);
      semRequisito.delete(p.id);
      await wait(2);
      check("druida: lançar o Bosque já dispara a seiva", T.vida(q) - antes >= max * PASSIVAS.druida.parte - 0.1, `${(T.vida(q) - antes).toFixed(2)}`);

      // ---- Bardo: desafina e dura mais ----
      await pronto("bardo");
      a = await T.alvo(0, 4);
      check("bardo: sozinho, sem ganho", coroDe(p) === 1, `${coroDe(p)} ${d().cls}`);
      await T.poe(amigo, 3, 0);
      check("bardo: um amigo por perto", Math.abs(coroDe(p) - (1 + PASSIVAS.bardo.porAmigo)) < 0.001, `${coroDe(p)}`);
      const apanha = async () => {
        await wait(14);
        health(q)!.resetToMaxValue();
        const h = T.vida(q);
        dealDamage(q, 6, a, "entityAttack");
        await wait(1);
        return h - T.vida(q);
      };
      const cheio = await apanha();
      desafina(p);
      desafina(p);
      const fraco = Math.max(await apanha(), (await wait(12), await apanha())); // a vida que volta sozinha pode cair no meio da medida
      check("bardo: o desafinado fere menos, e não soma", cheio > 0 && Math.abs(fraco / cheio - PASSIVAS.bardo.dano) < 0.03, `${cheio.toFixed(2)} -> ${fraco.toFixed(2)}`);
      passivaTeste.desafinados.clear();
      semRequisito.add(p.id);
      await lanca("estrondo", VIOLINO);
      semRequisito.delete(p.id);
      await wait(3);
      check("bardo: cantar desafina quem está perto", desafinado(a));
      await wait(PASSIVAS.bardo.dura + 5);
      check("bardo: e passa", !desafinado(a));
      nasce("guerreiro");
      desafina(p);
      check("outra origem não desafina", !desafinado(a) && coroDe(p) === 1);

      // ---- golpe do artefato: um minuto clicando num alvo ----
      for (const [nome, item, teto] of [["centelha", "fendas:artefato_arcano", 0.7], ["fogo", "fendas:artefato_fogo", 0.7], ["gelo", "fendas:artefato_gelo", 0.7]] as const) {
        for (const [onde, z] of [["longe", 9], ["perto", 2.5]] as const) {
          await pronto("mago");
          eq().setEquipment(EquipmentSlot.Mainhand, new ItemStack(CAJADO, 1));
          eq().setEquipment(EquipmentSlot.Offhand, new ItemStack(item, 1));
          artefatoTeste.livre.delete(p.id);
          // contra o mesmo que a conta do Guerreiro
          a = await comumEm(z);
          await T.olha(a);
          let soma = 0, ultima = T.vida(a);
          const t0 = system.currentTick;
          while (system.currentTick - t0 < 1200) {
            T.s.attack();
            await wait(2);
            soma += Math.max(0, ultima - T.vida(a));
            a.teleport(T.em(0, z), { keepVelocity: false });
            health(a)!.resetToMaxValue();
            ultima = T.vida(a);
          }
          const dpm = soma / efeitoEm(a, [nome === "fogo" ? "fogo" : nome === "gelo" ? "gelo" : "arcano"]).mult; // sem a fraqueza do boneco
          check(`artefato ${nome} ${onde}: abaixo do Guerreiro, sem ficar inútil`, dpm > GUERREIRO * 0.4 && dpm <= GUERREIRO * teto, `${dpm.toFixed(0)} por minuto (${((100 * dpm) / GUERREIRO).toFixed(0)}%), mana ${r().mp.toFixed(0)}`);
        }
      }
    } finally {
      cancela(p, "item");
      semRequisito.delete(p.id);
      d().maestria = {};
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simpapeis") void run();
});
