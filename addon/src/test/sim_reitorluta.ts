/** O Reitor solto: cada fase varia os golpes dela, sem repetir o último nem o mesmo par em seguida, e pergunta de vez em
 *  quando, nunca duas juntas. scriptevent fendas:simreitorluta (SÓ no mundo de teste) */
import { system } from "@minecraft/server";
import { reitorTeste } from "../boss/reitor";
import { REPERTORIO, registro } from "../boss/reitor_golpes";
import { TETO, teto } from "../boss/irmas_golpes";
import { health } from "../core/util";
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
        await wait(10);
      }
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
    check("partículas com teto", teto.maior <= TETO.chamadas, `${teto.maior}`);
    check("um Reitor só", chefes().length === 1 && reitorTeste.lutas.has(s.key), `${chefes().length}`);
    reitorTeste.acaba(L);
    check("desfeita, nada sobra", !reitorTeste.lutas.has(s.key) && !L.e.isValid);
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simreitorluta") void run();
});
