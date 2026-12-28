/** Sombra Desobediente (magia/sombra.ts). scriptevent fendas:simsombra (SÓ no mundo de teste) */
import { Entity, system, world } from "@minecraft/server";
import { lockTarget, toggleLock } from "../combat/lockon";
import { getData } from "../core/data";
import { dealDamage, health, log } from "../core/util";
import { caminhosDe, defineNivel, escolheVia } from "../magia/maestria";
import { SOMBRA, SOMBRA_ID, TIPO_SOMBRA, encerraSombra, sombraTeste, sorteio } from "../magia/sombra";
import { ficha } from "../ui/ficha";
import { palco, wait } from "./sim_poderes_shadar";
import { bancada } from "./travessas_util";

async function run() {
  await palco("sombra", "herdeiro", 25800, async (T) => {
    const { check, p, C } = T;
    const dim = world.getDimension("overworld");
    const meu = () => sombraTeste.sombras.get(p.id);
    const soltas = () => dim.getEntities({ type: TIPO_SOMBRA, location: C, maxDistance: 60 });
    const B = bancada(T, SOMBRA_ID, encerraSombra, meu);
    const sorteioAntes = sorteio.f;
    const acabou = () => B.ate(() => !meu() && !soltas().length, SOMBRA.dura + 60);
    /** anota o tick de cada troca de clipe da sombra */
    const grava = () => {
      const trocas: { t: number; e: unknown }[] = [];
      const olho = system.runInterval(() => {
        const v = meu()?.e;
        const e = v?.isValid ? v.getProperty("fendas:estado") : undefined;
        if (!trocas.length || trocas[trocas.length - 1].e !== e) trocas.push({ t: system.currentTick, e });
      }, 1);
      const de = (e: number) => trocas.filter((x) => x.e === e);
      return {
        para: () => system.clearRun(olho),
        inicio: (e: number) => de(e)[0]?.t ?? -999,
        ultimo: (e: number) => de(e).at(-1)?.t ?? -999,
        duracao: (e: number) => {
          const i = trocas.findIndex((x) => x.e === e);
          return i < 0 || !trocas[i + 1] ? 0 : trocas[i + 1].t - trocas[i].t;
        },
      };
    };
    const maestria = (via?: "a" | "b") => {
      const d = getData(p);
      d.maestria = undefined;
      d.learned = [SOMBRA_ID];
      if (via) {
        defineNivel(p, SOMBRA_ID, 5);
        escolheVia(p, SOMBRA_ID, via);
      }
    };
    /** o inimigo "golpeia" o amigo, que é curado em seguida */
    const golpeDele = (e: Entity, dano: number) => {
      health(T.amigo.p)!.resetToMaxValue();
      dealDamage(T.amigo.p, dano, e, "entityAttack");
    };
    const lanca = async (e: Entity) => {
      await T.olha(e);
      toggleLock(p);
      B.golpes.delete(e.id);
      return B.lanca();
    };
    try {
      sorteio.f = () => 0.9;
      // ---- sem alvo ----
      await B.limpa();
      maestria();
      const nada = await B.lanca();
      check("sem alvo na mira não sai nem cobra", nada.mana <= 0.5 && !meu() && !soltas().length, `mana ${nada.mana.toFixed(1)}`);

      // ---- parado: socos fracos ----
      await B.limpa();
      const e = await T.alvo(0, 7);
      const c = await lanca(e);
      check("cobra mana e recarga", c.mana > 33 && c.mana <= 46 && c.cd > 560 && c.cd <= 644, `mana ${c.mana.toFixed(1)}, recarga ${c.cd}`);
      check("nasce uma sombra, perto do inimigo", soltas().length === 1 && !!meu() && Math.hypot(meu()!.e.location.x - e.location.x, meu()!.e.location.z - e.location.z) < 2.5, `${soltas().length}`);
      check("com silhueta e tamanho", meu()?.e.getProperty("fendas:forma") === 0 && Number(meu()?.e.getProperty("fendas:porte")) > 0.5);
      await acabou();
      const parados = B.de(e);
      check("parado: socos fracos, com intervalo", parados.length >= 3 && parados.every((g, i) => !i || g.t - parados[i - 1].t >= SOMBRA.cadencia - 1), `${parados.length}: ${parados.map((g) => g.dano.toFixed(2)).join(" ")}`);
      check("o dano é do dono", parados.every((g) => g.de === p.id));
      const fraco = parados[0]?.dano ?? 0;
      log("[simsombra] TABELA parado (o boneco tem dez vezes a vida):", (B.soma(e) * 10).toFixed(0));

      // ---- copiando ----
      await B.limpa();
      const f = await T.alvo(0, 7);
      await lanca(f);
      for (let i = 0; i < 14 && meu(); i++) {
        golpeDele(f, 6);
        await wait(12);
      }
      await acabou();
      const copia = B.de(f);
      check("copia os golpes, mais fortes que o soco", copia.length > parados.length - 2 && Math.max(...copia.map((g) => g.dano)) > fraco * 1.8, copia.map((g) => g.dano.toFixed(2)).join(" "));
      check("não passa da cadência dela", copia.every((g, i) => !i || g.t - copia[i - 1].t >= SOMBRA.cadencia - 1), copia.map((g) => g.t).join(" "));
      log("[simsombra] TABELA copiando (o boneco tem dez vezes a vida):", (B.soma(f) * 10).toFixed(0));

      // ---- teto: golpe enorme ----
      const maiorContra = async (chefe: boolean) => {
        await B.limpa();
        const x = await T.alvo(0, 7, chefe);
        await lanca(x);
        await wait(SOMBRA.surge + 2);
        for (let i = 0; i < 3; i++) {
          golpeDele(x, 12);
          await wait(24);
        }
        const v = meu();
        return { dano: v?.dano ?? 0, maior: Math.max(0, ...B.de(x).map((g) => g.dano)), total: v?.total ?? 0 };
      };
      const comum = await maiorContra(false),
        forte = await maiorContra(true);
      check("teto por golpe", comum.total > 0 && comum.total <= comum.dano * SOMBRA.total.comum + 0.01, `${comum.total.toFixed(1)} de ${comum.dano.toFixed(1)}`);
      check("chefe: teto menor", forte.total > 0 && forte.total < comum.total, `${forte.total.toFixed(1)} x ${comum.total.toFixed(1)}`);

      // ---- desobediência é só visual ----
      await B.limpa();
      sorteio.f = () => 0.05;
      const d = await T.alvo(0, 7);
      await lanca(d);
      const fita = grava();
      await B.ate(() => B.de(d).length > 0, 120);
      await wait(SOMBRA.deboche + 8);
      fita.para();
      const deboche = fita.duracao(3);
      check("debocha e fere do mesmo jeito", deboche > 0 && Math.abs((B.de(d)[0]?.dano ?? 0) - fraco) < fraco * 0.3 + 0.01, `${deboche} ${B.de(d)[0]?.dano}`);
      check("o soco sobe antes do dano e o deboche cabe inteiro", Math.abs(B.de(d)[0].t - fita.inicio(2) - SOMBRA.resposta) <= 2 && deboche >= SOMBRA.deboche - 2, `${B.de(d)[0].t - fita.inicio(2)} ${deboche}`);

      // ---- golpe atrasado: o braço também espera ----
      await B.limpa();
      sorteio.f = () => 0.18;
      const l = await T.alvo(0, 7);
      await lanca(l);
      const tarde = grava();
      await B.ate(() => B.de(l).length > 0, 120);
      tarde.para();
      check("atrasado: o clipe começa 0,4 s antes do dano", Math.abs((B.de(l)[0]?.t ?? 0) - tarde.inicio(2) - SOMBRA.resposta) <= 2, `${(B.de(l)[0]?.t ?? 0) - tarde.inicio(2)}`);
      sorteio.f = () => 0.9;

      // ---- morre o inimigo ----
      const morre = async (via?: "b") => {
        await B.limpa();
        maestria(via);
        const um = await T.alvo(0, 6),
          dois = await T.alvo(3, 6);
        await lanca(um);
        await wait(30);
        B.golpes.clear();
        um.kill();
        await wait(70);
        return { passou: B.de(dois).length, viva: !!meu() };
      };
      const sem = await morre(),
        com = await morre("b");
      check("sem maestria, o alvo morre e ela some", !sem.viva && !sem.passou, JSON.stringify(sem));
      check("Contágio: passa para outro", com.viva && com.passou > 0, JSON.stringify(com));

      // ---- Rancor ----
      const fim = async (via?: "a") => {
        await B.limpa();
        maestria(via);
        const x = await T.alvo(0, 7);
        await lanca(x);
        await wait(SOMBRA.surge + 2);
        golpeDele(x, 12);
        const fita = grava();
        await acabou();
        fita.para();
        const ultimo = B.de(x).at(-1);
        return { dano: ultimo?.dano ?? 0, antes: (ultimo?.t ?? 0) - fita.ultimo(2) };
      };
      const normal = await fim(),
        rancor = await fim("a");
      check("Rancor: o último golpe vale pelo maior dele", rancor.dano > normal.dano * 1.8, `${rancor.dano.toFixed(2)} x ${normal.dano.toFixed(2)}`);
      check("Rancor: o braço sobe antes do dano", Math.abs(rancor.antes - SOMBRA.resposta) <= 2, `${rancor.antes}`);

      // ---- relançar e saídas ----
      await B.limpa();
      maestria();
      const g = await T.alvo(0, 7);
      await lanca(g);
      const primeira = meu();
      await B.lanca(() => !!meu() && meu() !== primeira);
      check("lançar de novo: uma só", !!meu() && meu() !== primeira && soltas().length === 1, `${soltas().length}`);
      check("o inimigo continua um só, e vivo", g.isValid && lockTarget(p)?.id === g.id);
      meu()!.e.remove();
      await wait(4);
      check("sombra removida: encerra", !meu());
      await B.lanca();
      p.addEffect("resistance", 300, { amplifier: 4 });
      p.addEffect("fire_resistance", 300, { amplifier: 4 });
      p.teleport({ x: 0, y: 90, z: 0 }, { dimension: world.getDimension("nether") });
      await wait(20);
      check("dono troca de dimensão: some", !meu() && !soltas().length, `${soltas().length}`);
      p.teleport({ x: C.x, y: C.y, z: C.z }, { dimension: dim });
      await wait(60);
      await B.limpa();
      const h = await T.alvo(0, 7);
      await lanca(h);
      p.kill();
      await wait(6);
      check("dono morre: some", !meu() && !soltas().length, `${soltas().length}`);
      await T.renasce(T.eu, 0, 0);

      getData(p).maestria = undefined;
      check("ficha com frase e caminhos próprios", ficha(p, `skill:${SOMBRA_ID}`).includes("obedece") && caminhosDe(SOMBRA_ID).a.nome === "Rancor", JSON.stringify(ficha(p, `skill:${SOMBRA_ID}`)));
      check("nenhuma sobra", !soltas().length && !sombraTeste.sombras.size, `${soltas().length}`);
    } finally {
      sorteio.f = sorteioAntes;
      B.fecha();
      encerraSombra(p.id);
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simsombra") void run().catch((e) => log("ERRO [simsombra]", String(e), (e as Error).stack ?? ""));
});
