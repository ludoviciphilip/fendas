/** O Reitor solto: cada fase varia os golpes dela, sem repetir o último nem o mesmo par em seguida, e pergunta de vez em
 *  quando, nunca duas juntas. No fim, mede (sem reprovar) quanto cada golpe tira de quem tem 16 de vida. scriptevent fendas:simreitorluta (SÓ no mundo de teste) */
import { system, world } from "@minecraft/server";
import { reitorTeste } from "../boss/reitor";
import { EST, GOLPES, REPERTORIO, TETO, particulas, registro } from "../boss/reitor_golpes";
import { setClass } from "../combat/state";
import { foraDeCena, health, living, log } from "../core/util";
import { ate, cura, palco, vesteFerro, wait } from "./reitor_util";

async function run() {
  await palco("reitorluta", 700, async ({ s, c, novo, check, comeca, chefes }) => {
    const p = await novo("Alvo", 0, -2);
    p.getComponent("minecraft:inventory")!.container!.clearAll();
    vesteFerro(p);
    await wait(10);
    const L = (await comeca(p))!;
    check("a luta começa", !!L);
    if (!L) return;
    let mortes = 0;
    const morre = world.afterEvents.entityDie.subscribe((ev) => {
      if (ev.deadEntity.id !== p.id) return;
      mortes++;
      log("[simreitorluta] DIÁRIO: o boneco morreu", ev.damageSource.cause, "de", ev.damageSource.damagingEntity?.typeId ?? "ninguém", "golpe", L.golpe ?? "nenhum");
    });
    system.runTimeout(() => world.afterEvents.entityDie.unsubscribe(morre), 12000);
    // se a luta ficar sem ninguém, diz por quê: onde o boneco está, com quanta vida e quem o tirou de cena
    let avisos = 0;
    const olheiro = system.runInterval(() => {
      if (L.vazioDesde === undefined || L.fim || avisos >= 12) return;
      avisos++;
      try {
        const q = p.location;
        log(`[simreitorluta] VAZIO há ${system.currentTick - L.vazioDesde}: boneco ${p.isValid} em ${(q.x - c.x).toFixed(1)},${(q.y - c.y).toFixed(1)},${(q.z - c.z).toFixed(1)} vida ${health(p)?.currentValue} vivo ${living(p)} fora ${foraDeCena.has(p.id)} modo ${p.getGameMode()} dimensão ${p.dimension.id}; chefe em ${(L.e.location.x - c.x).toFixed(1)},${(L.e.location.z - c.z).toFixed(1)} golpe ${L.golpe ?? "nenhum"}`);
      } catch (x) {
        log("[simreitorluta] VAZIO: não deu para ler o boneco", String(x));
      }
    }, 10);
    system.runTimeout(() => system.clearRun(olheiro), 12000);
    reitorTeste.pausa = true;
    await ate(() => system.currentTick > L.intocavelAte, 120);
    reitorTeste.pausa = false;
    for (const fase of [1, 2, 3]) {
      if (fase > 1) reitorTeste.muda(L, fase);
      L.recarga = {};
      L.historia = [];
      await wait(40);
      registro.length = 0;
      L.perguntaEm = system.currentTick + 200;
      let juntas = 0;
      // sorteio por peso, e o ponteiro é longo: menos de 40 s às vezes mostra pouco
      const fim = system.currentTick + 900;
      while (system.currentTick < fim) {
        cura([p]);
        health(L.e)!.resetToMaxValue();
        if (Math.hypot(p.location.x - L.e.location.x, p.location.z - L.e.location.z) > 7) p.teleport({ x: L.e.location.x, y: c.y, z: Math.max(c.z - 12, L.e.location.z - 4) });
        if (L.pergunta && L.golpe) juntas++;
        // curado a cada dois passos: dois golpes em meio segundo matavam o boneco parado, e a luta se desfazia
        for (let k = 0; k < 5; k++) (await wait(2), living(p) && cura([p]));
      }
      if (mortes) check(`fase ${fase}: o boneco segue de pé`, false, `${mortes} mortes`);
      if (!L.e.isValid) return;
      const seq = registro.filter((x) => x[0].startsWith("usa:")).map((x) => x[0].slice(4));
      const visto = registro.filter((x) => x[0].startsWith("usa:") || x[0].startsWith("pergunta:")).map((x) => x[0].replace("usa:", "")).join();
      const usados = new Set(seq);
      check(`fase ${fase}: varia os golpes, só os da fase`, usados.size >= 3 && seq.every((g) => REPERTORIO[fase].includes(g) || g === "lanterna"), visto);
      const repete = seq.filter((g, i) => g === seq[i - 1] || (i >= 3 && g === seq[i - 2] && seq[i - 1] === seq[i - 3])).length;
      // o par repetido só passa quando não há outra escolha há 2 s
      check(`fase ${fase}: não alterna o mesmo par`, repete <= 1, `${repete} em ${seq.length}: ${visto}`);
      const perguntas = registro.filter((x) => x[0].startsWith("pergunta:"));
      check(`fase ${fase}: pergunta de vez em quando, nunca junto de outra coisa`, perguntas.length >= 1 && perguntas.every((x, i) => !i || x[1] - perguntas[i - 1][1] > 100) && !juntas, `${perguntas.length} perguntas, ${juntas} juntas`);
    }
    // ---- encostado em cada parede (a borda fica a 0,3 do bloco): continua na luta e o chefe o vê ----
    reitorTeste.pausa = true;
    for (const [lado, x, z] of [["norte", 0, -13.7], ["sul", 0, 13.7], ["leste", 12.7, 0], ["oeste", -12.7, 0]] as [string, number, number][]) {
      p.teleport({ x: c.x + x, y: c.y, z: c.z + z });
      await wait(6);
      const q = p.location;
      check(`encostado na parede ${lado}: segue na luta`, L.gente.some((g) => g.id === p.id) && L.vazioDesde === undefined, `em ${(q.x - c.x).toFixed(2)},${(q.z - c.z).toFixed(2)}`);
    }
    reitorTeste.pausa = false;
    // ---- quem só anda em círculo a 10 blocos dele ----
    for (const fase of [1, 2, 3]) {
      reitorTeste.muda(L, fase);
      await wait(50);
      let levou = 0;
      const conta = world.afterEvents.entityHurt.subscribe((ev) => void (ev.hurtEntity.id === p.id && levou++));
      let a = 0;
      for (let t = 0; t < 900; t++) {
        cura([p]);
        health(L.e)!.resetToMaxValue();
        L.perguntaEm = L.cantoEm = system.currentTick + 100000;
        a += 0.216 / 10;
        p.teleport({ x: Math.max(c.x - 12, Math.min(c.x + 12, L.e.location.x + Math.cos(a) * 10)), y: c.y, z: Math.max(c.z - 13, Math.min(c.z + 13, L.e.location.z + Math.sin(a) * 10)) });
        await wait(1);
      }
      world.afterEvents.entityHurt.unsubscribe(conta);
      check(`fase ${fase}: em círculo a 10 blocos ele alcança`, levou >= 3, `${levou} acertos em 45 s`);
    }
    check("partículas com teto, sem aviso cortado", particulas.maior <= TETO.aviso && Object.values(particulas.passos).every((s) => !s.avisos), `${particulas.maior}`);
    // ---- o frágil: 16 de vida (o Mago no começo, sem ponto posto em Vigor) e ferro completo. Só mede, não reprova o dano ----
    reitorTeste.pausa = true;
    setClass(p, "mago");
    vesteFerro(p);
    await wait(20);
    check("o boneco frágil tem 16 de vida", health(p)!.effectiveMax === 16, `${health(p)!.effectiveMax}`);
    let maior = 0,
      soma = 0;
    // curado a cada acerto, para a soma inteira aparecer
    const ouve = world.afterEvents.entityHurt.subscribe((ev) => {
      if (ev.hurtEntity.id !== p.id) return;
      maior = Math.max(maior, ev.damage);
      soma += ev.damage;
      if (living(p)) health(p)!.resetToMaxValue();
    });
    let fase = 0;
    for (const [f, golpes] of Object.entries(REPERTORIO)) {
      for (const g of f === "3" ? [...golpes, "lanterna"] : golpes) {
        if (Number(f) !== fase) {
          reitorTeste.muda(L, (fase = Number(f)));
          await ate(() => L.estado !== EST.muda, 80);
          await wait(10);
        }
        const d = ["reguada", "falsa", "batida", "eco", "chicote", "coroa"].includes(g) ? 2.5 : g === "folheada" || g === "ditado" ? 9 : 7;
        L.pergunta = undefined;
        L.cantoEm = L.perguntaEm = system.currentTick + 100000;
        await ate(() => system.currentTick >= L.ocupadaAte && !L.fila.length, 260);
        L.e.teleport({ x: c.x, y: c.y, z: c.z + 3 });
        p.teleport({ x: c.x + 0.3, y: c.y, z: c.z + 3 - d });
        health(L.e)!.resetToMaxValue();
        cura([p]);
        await wait(12);
        cura([p]);
        await wait(2);
        maior = soma = 0;
        const t0 = system.currentTick;
        reitorTeste.usa(L, g, p);
        await ate(() => system.currentTick >= t0 + GOLPES[g].dura + 2, GOLPES[g].dura + 10);
        log(`[simreitorluta] frágil ${g}: maior ${maior.toFixed(2)}, soma ${soma.toFixed(2)} de 16`);
      }
    }
    world.afterEvents.entityHurt.unsubscribe(ouve);
    check("o frágil foi medido vivo", living(p));
    check("um Reitor só", chefes().length === 1 && reitorTeste.lutas.has(s.key), `${chefes().length}`);
    reitorTeste.acaba(L);
    check("desfeita, nada sobra", !reitorTeste.lutas.has(s.key) && !L.e.isValid);
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simreitorluta") void run();
});
