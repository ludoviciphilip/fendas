/** Poderes dos Forjados: martelo, canhão, fortaleza e remontar. scriptevent fendas:simforjado */
import { system } from "@minecraft/server";
import { getMarks } from "../combat/combat";
import { getData } from "../core/data";
import { dealDamage, distXZ, health, living, log } from "../core/util";
import { encerraForma, formaDe, golpeDeForma } from "../races/formas";
import { forjadoTeste } from "../races/poderes_forjado";
import { palco, wait } from "./sim_poderes_shadar";

async function run() {
  await palco("forjado", "forjado", 4500, async (T) => {
    const { check, p, amigo } = T;
    const q = amigo.p;
    getData(p).poderesLivres = getData(q).poderesLivres = true;
    const forma = () => formaDe(p)?.def.id ?? "";
    const visual = () => p.getProperty("fendas:forma") as number;

    // ---- Braço Martelo ----
    await T.poe(T.eu, 0, 0);
    await T.poe(amigo, 2, 2);
    let e = await T.alvo(0, 3);
    await T.olha(e);
    let c = await T.usa("braco_martelo");
    T.cobrou("martelo", c, 30, 0, 600);
    check("martelo: o braço muda", forma() === "braco_martelo" && visual() === 6, `${forma()} ${visual()}`);
    let golpes = 0, quebrou = false;
    T.cura();
    const hq = health(q)!.currentValue;
    for (let i = 0; i < 3; i++) {
      e.teleport(T.em(0, 3));
      await T.olha(e);
      const h = T.vida(e);
      golpeDeForma(p, false);
      await wait(18);
      if (T.vida(e) < h) golpes++;
      if (getMarks(e).stunUntil > system.currentTick) quebrou = true;
    }
    check("martelo: os três golpes ferem", golpes === 3, `${golpes}`);
    check("martelo: quebra a postura", quebrou);
    check("martelo: o amigo não sente", health(q)!.currentValue >= hq);
    await wait(10);
    check("martelo: o braço volta depois do terceiro", !forma() && visual() === 0 && !forjadoTeste.martelos.size);

    // ---- Braço Canhão ----
    T.limpa();
    await T.poe(T.eu, 0, 0);
    await T.poe(amigo, 2, 10);
    e = await T.alvo(0, 10);
    await T.olha(e);
    let n0 = forjadoTeste.disparos;
    let h0 = T.vida(e);
    const feriu = await T.ferido(async () => {
      c = await T.usa("braco_canhao");
      T.cobrou("canhão", c, 40, 0, 900);
      check("canhão: carrega antes de disparar", visual() === 7 && forjadoTeste.disparos === n0, `${visual()}`);
      await wait(45);
    });
    check("canhão: dispara uma vez e acerta longe", forjadoTeste.disparos === n0 + 1 && T.vida(e) < h0, `${(h0 - T.vida(e)).toFixed(2)}`);
    check("canhão: a explosão não fere o amigo", feriu === 0);
    check("canhão: o braço volta", !forma() && visual() === 0);
    n0 = forjadoTeste.disparos;
    await T.usa("braco_canhao");
    encerraForma(p, "vontade");
    await wait(45);
    check("canhão: guardado antes da hora, não dispara", forjadoTeste.disparos === n0);

    // ---- Fortaleza ----
    T.limpa();
    await T.poe(T.eu, 0, 0);
    await T.poe(amigo, 0, -2);
    e = await T.alvo(0, 3);
    await T.olha(T.em(0, 10, 1));
    const eu0 = await T.fere(p, e, 10);
    e.teleport(T.em(0, 3));
    const amigo0 = await T.fere(q, e, 10);
    await T.poe(T.eu, 0, 0);
    await T.olha(T.em(0, 10, 1));
    c = await T.usa("fortaleza");
    T.cobrou("fortaleza", c, 30, 0, 1800);
    check("fortaleza: o corpo muda", visual() === 8, `${visual()}`);
    const onde = { ...p.location };
    e.teleport(T.em(0, 3));
    const eu1 = await T.fere(p, e, 10);
    check("fortaleza: quase nada fere", eu0 > 0 && eu1 < eu0 * 0.3, `${eu0.toFixed(2)} -> ${eu1.toFixed(2)}`);
    e.teleport(T.em(0, 3));
    await T.poe(amigo, 0, -2);
    const amigo1 = await T.fere(q, e, 10);
    check("fortaleza: protege quem está atrás", amigo0 > 0 && amigo1 < amigo0 * 0.4, `${amigo0.toFixed(2)} -> ${amigo1.toFixed(2)}`);
    await T.poe(amigo, 3, 1);
    e.teleport(T.em(3, 3));
    const amigo2 = await T.fere(q, e, 10);
    check("fortaleza: ao lado e à frente não há muralha", amigo2 > amigo0 * 0.8, `${amigo2.toFixed(2)}`);
    check("fortaleza: não sai do lugar", distXZ(p.location, onde) < 0.6, distXZ(p.location, onde).toFixed(2));
    await T.poe(amigo, -12, -12);
    e.removeEffect("slowness");
    e.teleport(T.em(0, 8));
    const d0 = distXZ(e.location, p.location);
    await wait(30);
    check("fortaleza: atrai o inimigo comum", distXZ(e.location, p.location) < d0 - 1, `${d0.toFixed(1)} -> ${distXZ(e.location, p.location).toFixed(1)}`);
    await T.usa("fortaleza");
    check("fortaleza: o Emblema levanta antes", !forma() && visual() === 0 && !forjadoTeste.fortalezas.size);

    // ---- Remontar ----
    T.limpa();
    await T.poe(T.eu, 0, 0);
    await T.poe(amigo, -10, -10);
    e = await T.alvo(0, 3);
    forjadoTeste.zera(p);
    c = await T.usa("remontar");
    check("remontar: é automático, o Emblema não gasta nada", c.st === 0 && c.cd === 0, JSON.stringify(c));
    T.cura();
    await wait(12);
    dealDamage(p, 2000, e, "entityAttack");
    await wait(4);
    check("remontar: o golpe fatal só desmonta", living(p) && forma() === "desmontado" && visual() === 9, `${living(p)} ${forma()} ${visual()}`);
    await wait(12);
    const h1 = health(p)!.currentValue;
    dealDamage(p, 2000, e, "entityAttack");
    await wait(2);
    check("remontar: desmontado, nada fere", living(p) && health(p)!.currentValue >= h1);
    await wait(90);
    const h = health(p)!;
    check("remontar: volta de pé com parte da vida", living(p) && !forma() && visual() === 0 && h.currentValue >= h.effectiveMax * 0.35, `${h.currentValue.toFixed(1)}/${h.effectiveMax}`);
    dealDamage(p, 2000, e, "entityAttack");
    await wait(4);
    check("remontar: na recarga, o golpe fatal derruba", !living(p), `${health(p)?.currentValue}`);
    await T.renasce(T.eu, 0, 0);
    forjadoTeste.zera(p);
    check("remontar: nada ficou preso", !forjadoTeste.desmontando.size && visual() === 0);
    log("[simforjado] fim");
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simforjado") void run();
});
