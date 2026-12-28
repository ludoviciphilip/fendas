/** Trinco: o familiar (ombro, voo, volta, bicada, distração, chefe, queda, dimensão, reinício, nunca dois) e o pedido
 *  de Zulmira (três provas e a resposta, com falha e retomada).
 *  scriptevent fendas:simpassaro · fendas:simpassaromissao (SÓ no mundo de teste) */
import { Entity, system, world } from "@minecraft/server";
import { semRequisito } from "../build/memory";
import { getRT, maxMp } from "../combat/state";
import { limpaCorpo } from "../core/camadas";
import { getData } from "../core/data";
import { add, dealDamage, health, log } from "../core/util";
import { REGRA, acerta, cai, chamar, conquista, dispensar, familiaresTeste, impedimento, tem } from "../magia/familiares";
import { PASSARO, TIPO_PASSARO, distraido, ehChefe, noOmbro, passaroTeste } from "../magia/passaro";
import { seguidoresTeste, varreSobras } from "../magia/seguidores";
import { chainState } from "../quests/chains";
import { PEDIDO_TRINCO, conversaTrinco, topicoTrinco, trincoTeste } from "../quests/passaro_missao";
import { palco, wait } from "./sim_poderes_shadar";

async function familiar() {
  await palco("passaro", "herdeiro", 7300, async (T) => {
    const { check, p, amigo, dim, C, em } = T;
    const q = amigo.p;
    const aves = () => dim.getEntities({ type: TIPO_PASSARO, location: C, maxDistance: 60 });
    const meu = () => familiaresTeste.ativos.get(p.id);
    const vida = (e: Entity) => (e.isValid ? (health(e)?.currentValue ?? 0) : 0);
    const ate = async (f: () => boolean, ticks: number) => {
      for (let i = 0; i < ticks && !f(); i += 2) await wait(2);
      return f();
    };
    // nunca dois: a cada tick, ombro + entidades; na troca os dois podem se ver por 2 ticks
    let juntos = 0,
      pior = 0,
      duas = 0;
    const vigia = system.runInterval(() => {
      const n = aves().length;
      if (n > 1) duas++;
      juntos = n + (noOmbro(p) ? 1 : 0) > 1 ? juntos + 1 : 0;
      pior = Math.max(pior, juntos);
    }, 1);
    semRequisito.add(p.id);
    delete getData(p).familiares;
    try {
      await T.poe(amigo, -12, -12);
      T.limpa();
      conquista(p, "passaro");
      getRT(p).mp = maxMp(getData(p));
      check("chamar pousa no ombro, sem entidade", chamar(p, "passaro") && (await ate(() => noOmbro(p) === 1, 10)) && aves().length === 0, `ombro ${noOmbro(p)}, ${aves().length} aves`);
      await T.poe(T.eu, 8, 6);
      await T.olha(em(-5, 0, 1));
      await T.poe(T.eu, 0, 0);
      check("correr e virar: continua no ombro", noOmbro(p) === 1 && aves().length === 0);

      // ---- voa, bica, distrai, volta ----
      const alvo = await T.alvo(0, 6);
      getRT(p).lastCombat = system.currentTick;
      // o boneco tem vida extra: a bicada se vê pelo evento, não pela vida que sobra
      let bicadas = 0;
      const ouve = world.afterEvents.entityHurt.subscribe((ev) => {
        if (ev.hurtEntity.id === alvo.id && ev.damageSource.cause === "magic" && ev.damageSource.damagingEntity?.id === p.id) bicadas++;
      });
      dealDamage(alvo, 1, p, "entityAttack");
      check("quem o dono fere: ele levanta voo", await ate(() => aves().length === 1 && noOmbro(p) === 0, 20), `${aves().length} aves, ombro ${noOmbro(p)}`);
      check("mergulha e bica", await ate(() => bicadas > 0, 80), `${bicadas}`);
      check("o inimigo comum fica distraído", distraido(alvo));
      health(q)!.resetToMaxValue();
      const v0 = vida(q);
      await T.poe(amigo, 1, 7);
      dealDamage(q, 6, alvo, "entityAttack");
      await wait(1);
      check("distraído, ele erra", vida(q) === v0, `${v0} -> ${vida(q)}`);
      await wait(PASSARO.erra + 12);
      health(q)!.resetToMaxValue();
      const v1 = vida(q);
      dealDamage(q, 6, alvo, "entityAttack");
      await wait(1);
      check("passado o instante, acerta de novo", vida(q) < v1, `${v1} -> ${vida(q)}`);
      await T.poe(amigo, -12, -12);
      world.afterEvents.entityHurt.unsubscribe(ouve);
      alvo.remove();
      check("sem alvo, volta ao ombro", await ate(() => noOmbro(p) === 1 && aves().length === 0, 200), `ombro ${noOmbro(p)}, ${aves().length} aves`);

      // ---- chefe: só um atraso mínimo, com espera longa ----
      const chefe = await T.alvo(6, 6, true);
      const ave = meu()!.ave!;
      ave.chefe = 0;
      passaroTeste.distrai(ave, chefe);
      check("chefe não é distraído", ehChefe(chefe) && !distraido(chefe));
      check("o atraso do chefe tem espera longa", ave.chefe - system.currentTick >= PASSARO.chefeEspera - 2, `${ave.chefe - system.currentTick}`);
      chefe.remove();
      passaroTeste.ferido.clear();

      // ---- forma sem ombro: acompanha voando ----
      p.setProperty("fendas:forma", 1);
      check("sem ombro ele voa ao lado", await ate(() => aves().length === 1 && noOmbro(p) === 0, 20), `${aves().length} aves, ombro ${noOmbro(p)}`);
      p.setProperty("fendas:forma", 0);
      check("volta a forma, volta ao ombro", await ate(() => noOmbro(p) === 1 && aves().length === 0, 200));

      // ---- escondido: grasna para o lado dele ----
      const X = Math.floor(C.x),
        Y = Math.floor(C.y),
        Z = Math.floor(C.z);
      const muro = (id: string) => {
        for (let x = -3; x <= 3; x++) for (let y = 0; y <= 4; y++) dim.getBlock({ x: X + x, y: Y + y, z: Z + 4 })!.setType(id);
      };
      muro("minecraft:stone");
      await T.poe(T.eu, 0, 0);
      await T.olha(em(0, 10, 1.6));
      getRT(p).lastCombat = -9999;
      meu()!.ave!.aviso = 0;
      const oculto = await T.alvo(0, 8);
      getRT(p).lastCombat = -9999;
      check("grasna para o inimigo atrás do muro", await ate(() => noOmbro(p) >= 2, 60), `${noOmbro(p)}`);
      check("o grasnido passa e ele volta a descansar", await ate(() => noOmbro(p) === 1, 80));
      muro("minecraft:air");
      meu()!.ave!.aviso = 0;
      meu()!.ave!.ouvidos.clear();
      await wait(50);
      check("à vista, não grasna", noOmbro(p) === 1, `${noOmbro(p)}`);
      oculto.remove();

      // ---- queda e volta ----
      const cheia = maxMp(getData(p));
      const bicho = await T.alvo(0, 6);
      getRT(p).lastCombat = system.currentTick;
      dealDamage(bicho, 1, p, "entityAttack");
      await ate(() => aves().length === 1, 20);
      const voando = aves()[0];
      health(voando)!.setCurrentValue(1);
      dealDamage(voando, 40, bicho, "entityAttack");
      check("abatido no voo, ele cai", await ate(() => !meu(), 20) && noOmbro(p) === 0 && !!getData(p).familiares!.caidos.passaro, `${noOmbro(p)}`);
      bicho.remove();
      passaroTeste.ferido.clear();
      check("a entidade some depois da queda", await ate(() => aves().length === 0, 40));
      check("espera antes de voltar", !!impedimento(p, "passaro"));
      getData(p).familiares!.caidos.passaro = 0;
      getRT(p).mp = cheia;
      chamar(p, "passaro");
      check("voltar prende mana máxima", maxMp(getData(p)) === Math.round(cheia * (1 - REGRA.presa)), `${maxMp(getData(p))} de ${cheia}`);
      check("e ele volta para o ombro", await ate(() => noOmbro(p) === 1, 10));

      // ---- dispensar, dimensão, reinício ----
      check("dispensar limpa o ombro", dispensar(p) && (await ate(() => noOmbro(p) === 0, 10)) && aves().length === 0);
      getRT(p).mp = maxMp(getData(p));
      chamar(p, "passaro");
      await ate(() => noOmbro(p) === 1, 10);
      const nether = world.getDimension("nether");
      p.teleport({ x: 0, y: 100, z: 0 }, { dimension: nether });
      await wait(40);
      check("em outra dimensão vai junto, no ombro", meu()?.k === "passaro" && noOmbro(p) === 1 && aves().length === 0, `${noOmbro(p)}`);
      p.teleport(em(0, 0), { dimension: dim });
      await wait(40);
      check("na volta, um só", noOmbro(p) === 1 && aves().length === 0, `ombro ${noOmbro(p)}, ${aves().length}`);
      // reinício: a memória do script some, a propriedade é zerada na entrada
      familiaresTeste.ativos.delete(p.id);
      limpaCorpo(p);
      await wait(3);
      acerta(p);
      check("depois de reiniciar, volta ao ombro", await ate(() => noOmbro(p) === 1, 10) && aves().length === 0);
      const solto = dim.spawnEntity(TIPO_PASSARO, em(3, 3));
      seguidoresTeste.vivos.delete(solto.id);
      varreSobras();
      await wait(2);
      check("sobra de antes do reinício é limpa", !solto.isValid);
      check("nunca duas entidades", duas === 0, `${duas}`);
      check("nunca ombro e entidade juntos além da troca", pior <= 2, `${pior} ticks`);
    } finally {
      system.clearRun(vigia);
      familiaresTeste.recolhe(p.id);
      delete getData(p).familiares;
      semRequisito.delete(p.id);
    }
  });
}

async function missao() {
  await palco("passaromissao", "herdeiro", 7400, async (T) => {
    const { check, p, amigo, dim, C, em, s } = T;
    const q = amigo.p;
    const aves = () => dim.getEntities({ type: TIPO_PASSARO, location: C, maxDistance: 60 });
    const passoDe = (x = p) => chainState(x, PEDIDO_TRINCO)?.step;
    const cena = () => [...trincoTeste.cenas.values()].find((c) => c.passo === passoDe());
    const ate = async (f: () => boolean, ticks: number) => {
      for (let i = 0; i < ticks && !f(); i += 2) await wait(2);
      return f();
    };
    const limpa = (x: typeof p) => {
      delete getData(x).familiares;
      const c = getData(x).chains;
      if (c) delete c[PEDIDO_TRINCO];
    };
    const responde = (n: number) => async () => n;
    const reinicia = () => {
      for (const c of trincoTeste.cenas.values()) seguidoresTeste.vivos.delete(c.ave.id);
      trincoTeste.cenas.clear();
      varreSobras();
    };
    const porta = em(0, 0);
    limpa(p);
    limpa(q);
    try {
      await T.poe(T.eu, 0, 0);
      await T.poe(amigo, 1, 1);
      check("Zulmira tem o que contar", !!topicoTrinco(p));
      await conversaTrinco(p, responde(1), porta);
      check("recusar não começa nada", passoDe() === undefined);
      await conversaTrinco(p, responde(0), porta);
      await conversaTrinco(q, responde(0), porta);
      check("aceito pelos dois", passoDe() === 0 && passoDe(q) === 0);

      // ---- 1: achar pelo ouvido ----
      check("o corvo se esconde", await ate(() => aves().length === 1, 40), `${aves().length}`);
      const st = chainState(p, PEDIDO_TRINCO)!;
      const sq = chainState(q, PEDIDO_TRINCO)!;
      st.loc = sq.loc = add(porta, { x: 500, y: 0, z: 0 });
      check("quem vai embora desfaz a cena", await ate(() => aves().length === 0, 20));
      st.loc = sq.loc = porta;
      check("na volta ela se refaz", await ate(() => aves().length === 1, 40));
      reinicia();
      check("depois de reiniciar, um corvo só", await ate(() => aves().length === 1, 40), `${aves().length}`);
      for (let i = 0; i < 3 && passoDe() === 0; i++) {
        const c = cena()!;
        const l = c.ave.location;
        p.teleport({ x: l.x + 1, y: l.y, z: l.z });
        await ate(() => c.n > i || passoDe() !== 0, 30);
        await T.poe(T.eu, 0, 0);
      }
      check("três esconderijos: passo cumprido", passoDe() === 1, `${passoDe()}`);
      check("o amigo perto ganha junto", passoDe(q) === 1, `${passoDe(q)}`);
      delete getData(q).chains![PEDIDO_TRINCO];
      await T.poe(amigo, -12, -12);

      // ---- 2: responder com mesuras ----
      await ate(() => !!cena(), 40);
      const chega = async () => {
        const l = cena()!.ave.location;
        p.teleport({ x: l.x + 2, y: l.y, z: l.z });
        await wait(3);
      };
      await chega();
      const mesura = async (n: number) => {
        for (let i = 0; i < n; i++) {
          p.isSneaking = true;
          await wait(4);
          p.isSneaking = false;
          await wait(4);
        }
      };
      const ouvido = () => ate(() => !!cena() && cena()!.solta === 0 && system.currentTick >= cena()!.ouvindo, 300);
      await ouvido();
      const c1 = cena()!;
      await mesura(c1.pede + 1);
      await wait(60);
      check("resposta errada não conta", passoDe() === 1 && c1.n === 0, `${c1.n}`);
      // morrer no meio: nada se perde do passo
      p.kill();
      await wait(10);
      await T.renasce(T.eu, 0, 0);
      check("morrer não perde o passo", passoDe() === 1);
      await ate(() => !!cena(), 60);
      await chega();
      for (let i = 0; i < 6 && passoDe() === 1; i++) {
        if (!(await ouvido())) break;
        const c = cena()!;
        const antes = c.n;
        await mesura(c.pede);
        await ate(() => passoDe() !== 1 || c.n > antes, 80);
      }
      check("três rodadas certas: passo cumprido", passoDe() === 2, `${passoDe()}`);

      // ---- 3: trazer sem olhar ----
      await T.poe(T.eu, 0, 0);
      await ate(() => !!cena(), 40);
      const c3 = cena()!;
      await T.olha(c3.ave);
      const de = { ...c3.ave.location };
      await wait(30);
      check("olhando, ele não anda", Math.hypot(c3.ave.location.x - de.x, c3.ave.location.z - de.z) < 0.3);
      await wait(80);
      check("encarado demais, recua e continua lá", !!cena() && passoDe() === 2);
      reinicia();
      await ate(() => !!cena(), 40);
      const oposto = () => {
        const a = cena()?.ave.location ?? porta;
        return { x: C.x * 2 - a.x, y: C.y + 1.6, z: C.z * 2 - a.z };
      };
      for (let i = 0; i < 120 && passoDe() === 2; i++) {
        await T.olha(oposto());
      }
      check("sem olhar, ele chega à porta", passoDe() === 3, `${passoDe()}`);
      check("nenhum corvo sobra da cena", await ate(() => aves().length === 0, 20), `${aves().length}`);

      // ---- 4: a resposta ----
      await conversaTrinco(p, responde(-1), porta);
      check("fechar a conversa não conclui", passoDe() === 3 && !tem(p, "passaro"));
      await conversaTrinco(p, responde(1), porta);
      check("o familiar é aprendido", tem(p, "passaro") && !!chainState(p, PEDIDO_TRINCO)!.done);
      check("sem assunto depois de cumprido", topicoTrinco(p) === undefined);
      delete getData(p).familiares;
      await conversaTrinco(p, responde(0), porta);
      check("cumprido e sem o familiar: ele volta", tem(p, "passaro"));
    } finally {
      limpa(p);
      limpa(q);
      reinicia();
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simpassaro") void familiar();
  if (ev.id === "fendas:simpassaromissao") void missao();
});
