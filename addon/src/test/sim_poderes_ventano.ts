/** Poderes dos Ventanos: coluna, muralha, suspensão e olho. scriptevent fendas:simventano */
import { world, Entity, system } from "@minecraft/server";
import { launch } from "../combat/projectiles";
import { distXZ, health, living, log } from "../core/util";
import { ventanoTeste } from "../races/poderes_ventano";
import { palco, wait } from "./sim_poderes_shadar";

async function run() {
  await palco("ventano", "ventano", 4300, async (T) => {
    const { check, p, amigo, dim } = T;
    const q = amigo.p;
    const sobe = async (quem: Entity[], ticks: number) => {
      const y0 = quem.map((x) => x.location.y);
      const alto = quem.map(() => 0);
      for (let k = 0; k < ticks; k++) {
        await wait(1);
        quem.forEach((x, i) => (alto[i] = Math.max(alto[i], x.location.y - y0[i])));
      }
      return alto;
    };

    // ---- Corrente Ascendente ----
    const dores: string[] = [];
    const olho = world.afterEvents.entityHurt.subscribe((ev) => {
      if (ev.hurtEntity.id === q.id || ev.hurtEntity.id === p.id) dores.push(`${ev.hurtEntity.id === q.id ? "amigo" : "eu"} ${ev.damageSource.cause} ${ev.damageSource.damagingEntity?.typeId ?? "-"} ${ev.damage.toFixed(1)} a ${(ev.hurtEntity.location.y - T.C.y).toFixed(1)}`);
    });
    await T.poe(T.eu, 0, 0);
    await T.poe(amigo, 1.5, 0);
    let chefe = await T.alvo(0, 2, true);
    T.cura(); // a vida máxima cresceu com o Vigor do preparo: sem isto o amigo começa ferido
    let c = await T.usa("corrente_ascendente");
    T.cobrou("corrente", c, 30, 0, 800);
    const vidaAntes = health(q)!.currentValue; // compara com ela mesma: a vida máxima muda com o Vigor durante o preparo
    const h = await sobe([p, q], 35);
    check("corrente: ergue você e o amigo", h[0] > 1.5 && h[1] > 2.5, h.map((x) => x.toFixed(1)).join(" / "));
    check("corrente: deixa planar", !!p.getEffect("slow_falling") && !!q.getEffect("slow_falling"));
    check("corrente: chefe não voa, só se desequilibra", chefe.location.y - T.C.y < 0.6 && !!chefe.getEffect("slowness"));
    await wait(200);
    check("corrente: a coluna some e todos pousam inteiros", !ventanoTeste.colunas.size && living(p) && living(q) && !dores.length && health(q)!.currentValue >= vidaAntes - 0.5, `colunas ${ventanoTeste.colunas.size}, vivos ${living(p)} ${living(q)}, vida ${health(q)?.currentValue} de ${health(q)?.effectiveMax}, antes ${vidaAntes}; ${dores.join(" | ")}`);
    world.afterEvents.entityHurt.unsubscribe(olho);

    // ---- Muralha de Vento ----
    T.limpa();
    await T.poe(T.eu, 0, 0);
    await T.poe(amigo, 1, 0);
    let e = await T.alvo(0, 10);
    chefe = await T.alvo(10, 0, true);
    c = await T.usa("muralha_vento");
    T.cobrou("muralha", c, 0, 30, 600);
    T.cura();
    const he = T.vida(e);
    let acertou = false;
    launch({ dim, pos: T.em(0, 8, 1), vel: { x: 0, y: 0, z: -0.8 }, owner: e, ttl: 40, radius: 0.5, particle: "", hits: "jogadores", onHit: (_, t) => void (t && (acertou = true)) });
    await wait(30);
    check("muralha: o tiro não entra e volta em quem atirou", !acertou && T.vida(e) < he, `${(he - T.vida(e)).toFixed(2)}`);
    check("muralha: golpe de longe não chega", (await T.fere(q, e, 5)) === 0);
    const longe = await T.fere(q, chefe, 10);
    e.teleport(T.em(0, 2));
    check("muralha: de perto o golpe vale", (await T.fere(q, e, 10)) > 0);
    chefe.teleport(T.em(2, 0));
    const perto = await T.fere(q, chefe, 10);
    check("muralha: golpe de longe do chefe só enfraquece", longe > 0 && longe < perto, longe.toFixed(1));
    e.teleport(T.em(10, 10)); // fora do caminho da flecha que volta
    chefe.teleport(T.em(10, -10));
    T.cura();
    const flecha = dim.spawnEntity("minecraft:arrow", T.em(0, 7, 1.2));
    flecha.getComponent("minecraft:projectile")!.shoot({ x: 0, y: 0.05, z: -1 });
    const antes = health(p)!.currentValue;
    await wait(20);
    check("muralha: flecha do jogo também não entra", health(p)!.currentValue >= antes - 0.1 && (!flecha.isValid || flecha.location.z > T.C.z + 1), flecha.isValid ? (flecha.location.z - T.C.z).toFixed(1) : "sumiu");
    if (flecha.isValid) flecha.remove();
    await wait(100);
    e.teleport(T.em(0, 10));
    check("muralha: some no fim e o tiro volta a valer", !ventanoTeste.muralhas.size && (await T.fere(q, e, 5)) > 0);

    // ---- Prender no Ar ----
    T.limpa();
    await T.poe(T.eu, 0, 0);
    e = await T.alvo(0, 6);
    await T.olha(e);
    const h0 = T.vida(e);
    c = await T.usa("prender_no_ar");
    T.cobrou("prender", c, 0, 35, 500);
    await wait(10);
    check("prender: o comum fica suspenso", e.location.y - T.C.y > 2.5, (e.location.y - T.C.y).toFixed(1));
    check("prender: suspenso não alcança ninguém", (await T.fere(p, e, 5)) === 0);
    await wait(80);
    check("prender: cai, leva a pancada e é solto", !ventanoTeste.suspensos.size && T.vida(e) < h0 && e.location.y - T.C.y < 0.6);
    T.limpa();
    chefe = await T.alvo(0, 6, true);
    await T.olha(chefe);
    const hc = T.vida(chefe);
    await T.usa("prender_no_ar");
    const [hChefe] = await sobe([chefe], 20);
    check("prender: chefe fica no chão, mas sente", hChefe < 0.6 && !ventanoTeste.suspensos.size && T.vida(chefe) < hc && !!chefe.getEffect("slowness"));

    // ---- Olho da Tempestade ----
    T.limpa();
    await T.poe(T.eu, 0, 0);
    await T.poe(amigo, -2, 0);
    e = await T.alvo(0, 7);
    chefe = await T.alvo(6, 0, true);
    const he2 = T.vida(e), hc2 = T.vida(chefe), onde = { ...chefe.location };
    let menor = 99;
    const n = await T.ferido(async () => {
      c = await T.usa("olho_tempestade");
      for (let i = 0; i < 40; i++) {
        await wait(2);
        menor = Math.min(menor, distXZ(e.location, p.location));
      }
    });
    T.cobrou("olho", c, 50, 0, 4200);
    check("olho: arrasta o comum para a roda", menor < 5 && T.vida(e) < he2, menor.toFixed(1));
    check("olho: chefe não é arrastado (só anda), mas se fere", distXZ(chefe.location, onde) < 4 && T.vida(chefe) < hc2, `andou ${distXZ(chefe.location, onde).toFixed(1)}, vida ${hc2} > ${T.vida(chefe)}, de ${distXZ(onde, p.location).toFixed(1)} para ${distXZ(chefe.location, p.location).toFixed(1)}`);
    check("olho: amigo não sente nada", n === 0 && distXZ(q.location, T.em(-2, 0)) < 0.6);
    await wait(100);
    check("olho: acaba sozinho", !ventanoTeste.olhos.size);

    // ---- morte e saída limpam tudo ----
    const planta = async () => {
      T.limpa();
      await T.poe(T.eu, 0, 0);
      e = await T.alvo(0, 6);
      await T.olha(e);
      await T.usa("prender_no_ar");
      await T.usa("muralha_vento");
      await T.usa("corrente_ascendente");
      await T.usa("olho_tempestade");
    };
    const vazio = () => !ventanoTeste.colunas.size && !ventanoTeste.muralhas.size && !ventanoTeste.suspensos.size && !ventanoTeste.olhos.size;
    await planta();
    check("limpeza: havia o que limpar", !vazio(), `${system.currentTick}`);
    p.kill();
    await wait(5);
    check("limpeza: morte apaga tudo", vazio());
    await T.renasce(T.eu, 0, 0);
    await planta();
    T.s.disconnect();
    await wait(10);
    check("limpeza: saída apaga tudo", vazio());
    log("[simventano] fim");
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simventano") void run();
});
