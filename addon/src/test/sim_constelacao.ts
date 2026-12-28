/** Constelação (magia/constelacao.ts). scriptevent fendas:simconstelacao (SÓ no mundo de teste) */
import { CAJADO } from "../magia/varinhas_dados";
import { Entity, EquipmentSlot, ItemStack, system, world } from "@minecraft/server";
import { SKILLS } from "../build/memory";
import { castSelected } from "../classes/abilities";
import { getRT, maxMp, maxSt } from "../combat/state";
import { getData } from "../core/data";
import { dealDamage, log, now } from "../core/util";
import { vidaExtra } from "../combat/combat";
import { passa } from "../realm/faixas";
import { noRitmo, cancela, conjuracaoDe, estaConjurando } from "../magia/conjuracao";
import { CONSTELA, CONSTELACAO_ID, apagaDesenho, areaDe, constelaTeste, dentro, figura } from "../magia/constelacao";
import { paraEfeitos } from "../magia/formas";
import { defineNivel, escolheVia } from "../magia/maestria";
import { ficha } from "../ui/ficha";
import { palco, wait } from "./sim_poderes_shadar";

type P = [number, number];

async function run() {
  await palco("constelacao", "herdeiro", 18600, async (T) => {
    const { check, p, amigo, C } = T;
    const dim = world.getDimension("overworld");
    const eq = p.getComponent("minecraft:equippable")!;
    const golpes = new Map<string, { t: number; dano: number; de?: string }[]>();
    const ouve = world.afterEvents.entityHurt.subscribe((ev) => {
      const L = golpes.get(ev.hurtEntity.id) ?? [];
      L.push({ t: system.currentTick, dano: ev.damage, de: ev.damageSource.damagingEntity?.id });
      golpes.set(ev.hurtEntity.id, L);
    });
    const de = (e: Entity) => golpes.get(e.id) ?? [];
    const soma = (e: Entity) => de(e).reduce((s, g) => s + g.dano, 0);
    const meu = () => constelaTeste.desenhos.get(p.id);
    const quantas = () => meu()?.estrelas.length ?? 0;

    /** cada golpe num boneco seguido: onde estava, se dentro, e onde foi parar */
    const segue = (e: Entity) => {
      const v = (meu()?.estrelas ?? []).map((q) => ({ ...q }));
      const ini = { ...e.location };
      const rel = (q: { x: number; z: number }) => `${(q.x - C.x).toFixed(2)},${(q.z - C.z).toFixed(2)}`;
      let longe = 0;
      let antes = { ...e.location };
      const marcha = system.runInterval(() => {
        if (e.isValid) longe = Math.max(longe, Math.hypot(e.location.x - ini.x, e.location.z - ini.z));
      }, 1);
      const h = world.afterEvents.entityHurt.subscribe((ev) => {
        if (ev.hurtEntity.id !== e.id) return;
        const fator = vidaExtra(e), onde = { ...e.location }, veio = antes, t = system.currentTick;
        antes = onde;
        const eraDentro = dentro(v, onde);
        system.runTimeout(() => {
          if (e.isValid) log(`[simconstelacao] golpe t=${t} dano ${ev.damage.toFixed(3)} fator ${fator} real ${(ev.damage * fator).toFixed(1)} antes ${rel(onde)} (dentro ${eraDentro}, desde o anterior ${rel(veio)}) depois ${rel(e.location)} (dentro ${dentro(v, e.location)})`);
        }, 6);
      });
      return () => {
        system.clearRun(marcha);
        world.afterEvents.entityHurt.unsubscribe(h);
        return longe;
      };
    };
    const real = (e: Entity) => soma(e) * vidaExtra(e);
    const limpa = async () => {
      cancela(p, "esquiva");
      apagaDesenho(p.id);
      paraEfeitos();
      T.limpa();
      await T.poe(T.eu, 0, 0);
      await T.poe(amigo, -14, -14);
      await wait(10);
      golpes.clear();
    };
    /** olha um ponto do chão e lança pelo caminho de verdade; devolve a mana gasta */
    const marca = async (x: number, z: number, mana?: number) => {
      const d = getData(p), r = getRT(p);
      eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:cajado_aprendiz", 1));
      d.learned = [...new Set([...(d.learned ?? []), CONSTELACAO_ID])];
      d.equip = [CONSTELACAO_ID];
      d.abilSel = { ...(d.abilSel ?? {}), cajado: CONSTELACAO_ID };
      await T.olha(T.em(x, z));
      r.cd.delete(CONSTELACAO_ID);
      Object.assign(r, { mp: mana ?? maxMp(d), st: maxSt(d), exhaustedUntil: 0, dodgeUntil: 0, livreEm: 0 });
      const antes = r.mp;
      castSelected(p);
      await wait(noRitmo(conjuracaoDe(CONSTELACAO_ID).tempo, CAJADO.tempo) + 5);
      return antes - r.mp;
    };
    const desenha = async (L: P[]) => {
      for (const [x, z] of L) await marca(x, z);
      return quantas();
    };
    const fecha = async (L: P[]) => {
      await marca(L[0][0], L[0][1]);
      await wait(60);
    };
    const onde = () => (meu()?.estrelas ?? []).map((q) => `${(q.x - C.x).toFixed(1)},${(q.y - C.y).toFixed(1)},${(q.z - C.z).toFixed(1)}`).join(" | ");
    const resumo = (e: Entity) => de(e).map((g) => g.dano.toFixed(2)).join();

    try {
      // ---- contas do desenho ----
      const v = (L: P[]) => L.map(([x, z]) => ({ x, y: 0, z }));
      const cruz = v([[0, 0], [4, 4], [4, 0], [0, 4]]);
      check("dentro e fora de um triângulo", dentro(v([[0, 0], [6, 0], [3, 6]]), { x: 3, y: 0, z: 2 }) && !dentro(v([[0, 0], [6, 0], [3, 6]]), { x: 7, y: 0, z: 4 }));
      check("cruzado vale pelo contorno de fora", dentro(cruz, { x: 0.7, y: 0, z: 2 }) && dentro(cruz, { x: 3.3, y: 0, z: 2 }) && !dentro(cruz, { x: 2, y: 0, z: 0.4 }) && areaDe(cruz) === 16, `${areaDe(cruz)}`);
      const penta: P[] = [0, 2, 4, 1, 3].map((k) => [Math.sin((k * 2 * Math.PI) / 5) * 5, Math.cos((k * 2 * Math.PI) / 5) * 5]);
      check("estrela cruzada de cinco: o miolo conta", dentro(v(penta), { x: 0, y: 0, z: 0 }));
      const tri = v([[0, 0], [6, 0], [3, 6]]), rente = { x: 3, y: 0, z: -1.2 };
      check("folga maior só para quem já foi pego", !dentro(tri, rente) && dentro(tri, rente, CONSTELA.preso) && !dentro(tri, { x: 3, y: 0, z: -1.8 }, CONSTELA.preso));
      check("figuras reconhecidas", !!figura(v(penta)) && !!figura(v([[0, 0], [6, 0], [3, 5.2]])) && !!figura(v([[0, 0], [3, 4], [0, 8], [-3, 4]])) && !figura(v([[0, 0], [9, 0], [1, 3]])) && !figura(cruz));

      // ---- três estrelas ----
      await limpa();
      getData(p).maestria = undefined;
      const TRI: P[] = [[-5, 3], [5, 3], [0, 11]];
      const gasto = await marca(TRI[0][0], TRI[0][1]);
      check("uma estrela, mana de uma", quantas() === 1 && gasto > 5 && gasto <= 8.5, `${quantas()} estrelas, mana ${gasto.toFixed(1)}`);
      const q = meu()?.estrelas[0];
      check("no ponto mirado, na altura do peito", !!q && Math.hypot(q.x - (C.x + TRI[0][0]), q.z - (C.z + TRI[0][1])) < 0.6 && Math.abs(q.y - C.y - CONSTELA.altura) < 0.1, onde());
      await marca(TRI[1][0], TRI[1][1]);
      await marca(TRI[1][0] - 0.5, TRI[1][1]);
      check("não empilha estrela", quantas() === 2, `${quantas()} ${onde()}`);
      await marca(TRI[0][0], TRI[0][1]);
      check("com duas não fecha", quantas() === 2, `${quantas()} ${onde()}`);
      await marca(TRI[2][0], TRI[2][1]);
      check("três no ar", quantas() === 3, onde());
      const em = await T.alvo(0, 5.6), fora = await T.alvo(9, 8);
      const h0 = T.vida(em);
      golpes.clear();
      const para = segue(em);
      const c = await marca(TRI[0][0] + 1.4, TRI[0][1] - 1);
      check("mirar perto da primeira fecha, sem cobrar", !meu() && c < 0.5, `estrelas ${quantas()}, mana ${c.toFixed(1)}`);
      await wait(60);
      check("fechar descansa a magia", (getRT(p).cd.get(CONSTELACAO_ID) ?? 0) - now() > 60, `${(getRT(p).cd.get(CONSTELACAO_ID) ?? 0) - now()}`);
      check("quem está dentro queima em três ondas", de(em).length === 3 && de(em).every((g) => g.de === p.id), resumo(em));
      check("quem está fora não", de(fora).length === 0 && de(p).length === 0, `${resumo(fora)} dono ${resumo(p as unknown as Entity)}`);
      check("vida coerente", Math.abs(h0 - T.vida(em) - soma(em)) < 0.6, `${h0} - ${T.vida(em)} x ${soma(em)}`);
      const tres = real(em), andou3 = para();
      check("leva todas as ondas", de(em).length === 3, `${resumo(em)} andou ${andou3.toFixed(2)}`);

      // ---- seis estrelas: mais forte, e não passa de seis ----
      await limpa();
      const SEIS: P[] = [[-4, 3], [4, 3], [6, 7], [4, 11], [-4, 11], [-6, 7]];
      check("seis no ar", (await desenha(SEIS)) === 6, onde());
      await marca(0, 5);
      check("a sétima não sai", quantas() === 6, onde());
      const em6 = await T.alvo(0, 6.6);
      golpes.clear();
      const para6 = segue(em6);
      await fecha(SEIS);
      const andou6 = para6(), seis = real(em6);
      check("mais estrelas, mais forte", de(em6).length === 3 && seis > tres * 1.15, `3 estrelas ${tres.toFixed(1)}, 6 estrelas ${seis.toFixed(1)}, andou ${andou6.toFixed(2)}`);
      log(`[simconstelacao] dano real por alvo sem couraça: 3 estrelas ${tres.toFixed(1)}, 6 estrelas ${seis.toFixed(1)}`);

      // ---- os mesmos desenhos contra couraça de lendário ----
      const couraca = async (L: P[], z: number) => {
        await limpa();
        await desenha(L);
        const x = await T.alvo(0, z);
        x.setDynamicProperty("fendas:couraca", 6);
        golpes.clear();
        await fecha(L);
        return { n: de(x).length, total: real(x) };
      };
      const k3 = await couraca(TRI, 5.6), k6 = await couraca(SEIS, 6.6);
      // magia em ondas fura quase toda a couraça: cada golpe perde um quinto dela
      check("couraça: tira pouco de cada onda", k3.n === 3 && k6.n === 3 && k3.total < tres && k3.total >= 3 * passa(tres / 3, 1.2) - 0.5 && k6.total > k3.total, `${k3.total.toFixed(1)} e ${k6.total.toFixed(1)}`);
      log(`[simconstelacao] dano real por alvo com couraça 6: 3 estrelas ${k3.total.toFixed(1)}, 6 estrelas ${k6.total.toFixed(1)}`);

      // ---- encostado na beirada: nenhuma onda o joga para fora ----
      await limpa();
      await desenha(TRI);
      const beira = await T.alvo(-4, 4);
      golpes.clear();
      const paraB = segue(beira);
      await fecha(TRI);
      const andouB = paraB();
      check("na beirada leva todas as ondas", de(beira).length === 3, `${resumo(beira)} andou ${andouB.toFixed(2)}`);

      // ---- quem nunca foi pego não ganha a folga maior ----
      await limpa();
      await desenha(TRI);
      const rentinho = await T.alvo(0, 1.8);
      golpes.clear();
      await fecha(TRI);
      check("um bloco fora da linha não é pego", de(rentinho).length === 0, resumo(rentinho));

      // ---- mirando na própria estrela, do jeito do controle ----
      await limpa();
      await desenha(TRI);
      const a = meu()!.estrelas[0];
      await T.olha({ x: a.x + 0.4, y: a.y + 0.2, z: a.z });
      getRT(p).cd.delete(CONSTELACAO_ID);
      getRT(p).mp = 0;
      castSelected(p);
      await wait(noRitmo(conjuracaoDe(CONSTELACAO_ID).tempo, CAJADO.tempo) + 5);
      check("olhar a estrela fecha, mesmo sem mana", !meu(), `${quantas()}`);
      await wait(60);

      // ---- não fecha em linha, nem cresce sem limite ----
      await limpa();
      await desenha([[-6, 6], [0, 6], [6, 6]]);
      await marca(-6, 6);
      check("três em linha não cercam nada", quantas() === 3, onde());
      await limpa();
      await desenha([[-10, -10], [10, -10], [10, 10]]);
      check("desenho grande demais é recusado", quantas() === 2 || areaDe(meu()!.estrelas) <= CONSTELA.areaMax, `${quantas()} ${areaDe(meu()?.estrelas ?? [])}`);

      // ---- apagar ----
      await limpa();
      await desenha(TRI);
      dealDamage(p, 4, amigo.p, "entityAttack");
      await wait(10);
      check("tomar dano não apaga", quantas() === 3, `${quantas()}`);
      const paga = meu()!.gasto;
      getRT(p).mp = 0;
      meu()!.ate = now() + 2;
      await wait(8);
      check("apagam sozinhas e devolvem parte da mana", !meu() && getRT(p).mp >= paga * CONSTELA.devolve - 0.1 && getRT(p).mp < paga, `mana ${getRT(p).mp.toFixed(1)} de ${paga.toFixed(1)}`);
      await desenha(TRI);
      const resta = (meu()?.ate ?? 0) - now();
      check("duram uns 12 s sem fechar", resta > CONSTELA.expira - 40 && resta <= CONSTELA.expira, `${resta}`);
      for (const ef of ["resistance", "fire_resistance"]) p.addEffect(ef, 300, { amplifier: 4 });
      p.teleport({ x: 0, y: 90, z: 0 }, { dimension: world.getDimension("nether") });
      await wait(20);
      check("trocar de dimensão apaga", !meu());
      p.teleport({ x: C.x, y: C.y, z: C.z }, { dimension: dim });
      await wait(60);
      await limpa();
      await desenha(TRI);
      p.kill();
      await wait(6);
      check("morrer apaga", !meu() && !estaConjurando(p));
      await T.renasce(T.eu, 0, 0);

      // ---- maestria ----
      const caminho = async (via?: "a" | "b") => {
        await limpa();
        getData(p).maestria = undefined;
        getData(p).learned = [CONSTELACAO_ID];
        if (via) {
          defineNivel(p, CONSTELACAO_ID, 5);
          escolheVia(p, CONSTELACAO_ID, via);
        }
        await desenha(TRI);
        const x = await T.alvo(-3.2, 4);
        await T.poe(amigo, 0, 8);
        const r = getRT(amigo.p);
        r.mp = 0;
        golpes.clear();
        const ini = { ...x.location };
        const centro = T.em(0, 17 / 3);
        const longeDe = (q: { x: number; z: number }) => Math.hypot(q.x - centro.x, q.z - centro.z);
        const para = segue(x);
        await marca(TRI[0][0], TRI[0][1]);
        let ganho = 0;
        // a regeneração do amigo entra junto: conta só os saltos
        for (let i = 0, antes = r.mp; i < 70; i++) {
          await wait(1);
          if (r.mp - antes >= CONSTELA.manaAliado - 0.1) ganho += r.mp - antes;
          antes = r.mp;
        }
        await T.poe(amigo, -14, -14);
        para();
        return { n: de(x).length, ganho, lista: resumo(x), fora: longeDe(x.location) - longeDe(ini) };
      };
      const sem = await caminho(), cadente = await caminho("a"), firma = await caminho("b");
      check("Cadente: a estrela cai no vértice", sem.n === 3 && cadente.n === 4, `${sem.lista} x ${cadente.lista}`);
      check("Cadente: o baque nunca é para fora", cadente.fora < 0.2, `afastou do miolo ${cadente.fora.toFixed(2)}`);
      check("Firmamento: o companheiro dentro recupera mana", firma.ganho >= CONSTELA.manaAliado * 2 && sem.ganho === 0, `${firma.ganho.toFixed(1)} x ${sem.ganho.toFixed(1)}`);

      await limpa();
      getData(p).maestria = undefined;
      const texto = ficha(p, `skill:${CONSTELACAO_ID}`);
      check("ficha com lore e exigência", texto.includes("devagar") && !!SKILLS[CONSTELACAO_ID].req.int, JSON.stringify(texto));
      check("nenhum desenho sobra", !constelaTeste.desenhos.size, `${constelaTeste.desenhos.size}`);
    } finally {
      world.afterEvents.entityHurt.unsubscribe(ouve);
      apagaDesenho(p.id);
      log("[simconstelacao] fim dos casos em", C.x);
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simconstelacao") void run().catch((e) => log("ERRO [simconstelacao]", String(e), (e as Error).stack ?? ""));
});
