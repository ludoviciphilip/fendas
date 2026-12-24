/** Poderes dos Feéricos: troca, rodas e promessa. scriptevent fendas:simfeerico */
import { system } from "@minecraft/server";
import { getData } from "../core/data";
import { abreNevoa, nevoaTeste, vigiaArena } from "../boss/nevoa";
import { dealDamage, distXZ, health, living, log } from "../core/util";
import { feericoTeste, pontoLivre } from "../races/poderes_feerico";
import { palco, wait } from "./sim_poderes_shadar";

async function run() {
  await palco("feerico", "feerico", 4200, async (T) => {
    const { check, p, amigo, dim } = T;
    const q = amigo.p;
    const zera = () => {
      for (const x of [p, q]) x.setDynamicProperty("fendas:promessa_ate", undefined);
    };
    zera();
    getData(q).race = "herdeiro"; // o Glamour faria um golpe em cada doze errar e o teste oscilar

    // ---- ponto livre ----
    check("ponto livre: chão firme serve", pontoLivre(dim, T.em(0, 0)));
    check("ponto livre: dentro da pedra não", !pontoLivre(dim, T.em(0, 0, -1)));
    check("ponto livre: no ar sobre o vazio não", !pontoLivre(dim, T.em(0, 0, 10), 1.8, 6));

    // ---- Troca Justa ----
    await T.poe(T.eu, 0, 0);
    await T.poe(amigo, 0, 8);
    await T.olha(q);
    let a = { ...p.location }, b = { ...q.location };
    let c = await T.usa("troca_justa");
    T.cobrou("troca", c, 0, 30, 500);
    check("troca: com o amigo, os dois mudam de lugar", distXZ(p.location, b) < 0.6 && distXZ(q.location, a) < 0.6);
    c = await T.usa("troca_justa", true);
    check("troca: recarga segura o segundo uso", c.mp === 0, JSON.stringify(c));
    T.limpa();
    await T.poe(amigo, -12, -12);
    await T.poe(T.eu, 0, 0);
    let e = await T.alvo(0, 8);
    await T.olha(e);
    a = { ...p.location };
    b = { ...e.location };
    await T.usa("troca_justa");
    check("troca: com o inimigo, e ele fica tonto", distXZ(p.location, b) < 0.8 && distXZ(e.location, a) < 0.8 && !!e.getEffect("slowness"));
    T.limpa();
    await T.poe(T.eu, 0, 0);
    let chefe = await T.alvo(0, 8, true);
    await T.olha(chefe);
    a = { ...p.location };
    b = { ...chefe.location };
    c = await T.usa("troca_justa");
    check(
      "troca: chefe não sai do lugar, você recua e ele se atrapalha",
      distXZ(chefe.location, b) < 0.6 && distXZ(p.location, a) > 1.5 && distXZ(p.location, b) > distXZ(a, b) && !!chefe.getEffect("slowness") && c.mp > 25,
      `recuou ${distXZ(p.location, a).toFixed(1)}`,
    );

    // ---- névoa: ninguém é trocado para fora da arena trancada ----
    T.limpa();
    await T.poe(T.eu, 0, 0);
    await T.poe(amigo, 0, 12);
    chefe = await T.alvo(3, 0, true);
    vigiaArena({ siteId: "simfeerico", centro: T.em(0, 0), raio: 7, chefe });
    for (let i = 0; i < 80 && !nevoaTeste.arenas.get("simfeerico")?.fechada; i++) await wait(2);
    check("névoa: a arena de teste fechou", !!nevoaTeste.arenas.get("simfeerico")?.fechada);
    await T.olha(q);
    a = { ...p.location };
    b = { ...q.location };
    c = await T.usa("troca_justa");
    check("névoa: a troca não atravessa a porta", distXZ(p.location, a) < 0.6 && distXZ(q.location, b) < 0.6 && c.mp < 2 && c.cd === 0, JSON.stringify(c));
    abreNevoa("simfeerico", "fim do teste");

    // ---- Roda de Cogumelos ----
    T.limpa();
    await T.poe(amigo, -12, -12);
    await T.poe(T.eu, 0, 0);
    c = await T.usa("roda_cogumelos");
    check("roda: a primeira não cobra nada", c.mp < 1 && c.cd === 0 && feericoTeste.primeiras.has(p.id), JSON.stringify(c));
    await T.poe(T.eu, 0, 14);
    c = await T.usa("roda_cogumelos");
    T.cobrou("roda", c, 0, 40, 1800);
    check("roda: as duas se ligam", feericoTeste.pares.has(p.id) && !feericoTeste.primeiras.size);
    await T.poe(T.eu, 5, 14);
    await T.poe(amigo, 0, 0);
    await wait(40);
    check("roda: o amigo passa de uma para a outra", distXZ(q.location, T.em(0, 14)) < 1.2, distXZ(q.location, T.em(0, 14)).toFixed(1));
    await wait(40);
    check("roda: não fica indo e voltando", distXZ(q.location, T.em(0, 14)) < 1.2);
    feericoTeste.pares.get(p.id)!.ate = system.currentTick;
    await wait(10);
    check("roda: some no fim do tempo", !feericoTeste.pares.size);

    // ---- Promessa ----
    T.limpa();
    zera();
    await T.poe(T.eu, 0, 0);
    await T.poe(amigo, 0, 5);
    e = await T.alvo(8, 8);
    await T.olha(q);
    T.cura();
    const minha = health(p)!.currentValue;
    c = await T.usa("promessa");
    T.cobrou("promessa", c, 0, 50, 6000);
    check("promessa: vale para o amigo na mira", feericoTeste.promessas.has(q.id));
    const mata = async () => {
      await wait(12);
      dealDamage(q, 5000, e, "entityAttack");
      await wait(3);
      return !living(q);
    };
    check("promessa: a morte não acontece", !(await mata()));
    const pago = minha - health(p)!.currentValue;
    check("promessa: quem prometeu paga um quarto da vida", pago > health(p)!.effectiveMax * 0.2 && pago < health(p)!.effectiveMax * 0.35, pago.toFixed(1));
    check("promessa: segura de novo dentro do prazo, sem cobrar duas vezes", !(await mata()) && minha - health(p)!.currentValue <= pago + 0.5);
    feericoTeste.promessas.get(q.id)!.ate = system.currentTick;
    await wait(10);
    c = await T.usa("promessa");
    check("promessa: a mesma pessoa não recebe outra tão cedo", c.mp < 1 && c.cd === 0 && !feericoTeste.promessas.has(q.id), JSON.stringify(c));
    check("promessa: acabado o tempo, a morte vale", await mata());
    await T.renasce(amigo, 0, 5);

    // ---- morte e saída limpam tudo ----
    const planta = async () => {
      zera();
      await T.poe(T.eu, 0, 0);
      await T.usa("roda_cogumelos");
      await T.poe(T.eu, 0, 14);
      await T.usa("roda_cogumelos");
      await T.poe(T.eu, 6, 14);
      await T.usa("roda_cogumelos");
      await T.olha(T.em(0, 30, 20)); // ninguém na mira: promete a si
      await T.usa("promessa");
    };
    const vazio = () => !feericoTeste.pares.size && !feericoTeste.primeiras.size && !feericoTeste.promessas.size;
    await planta();
    check("limpeza: havia o que limpar", feericoTeste.primeiras.size === 1 && feericoTeste.promessas.has(p.id));
    p.kill(); // /kill não é evitado pela promessa
    await wait(5);
    check("limpeza: morte apaga tudo", !living(p) && vazio());
    await T.renasce(T.eu, 0, 0);
    await planta();
    zera();
    T.s.disconnect();
    await wait(10);
    check("limpeza: saída apaga tudo", vazio());
    log("[simfeerico] fim");
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simfeerico") void run();
});
