/** O Experimento solto: cada elemento varia os golpes dele, sem repetir o último nem o mesmo par em seguida; no gelo ele
 *  chega perto e a casca volta. scriptevent fendas:simexpluta (SÓ no mundo de teste) */
import { system, world } from "@minecraft/server";
import { experimentoTeste } from "../boss/experimento";
import { EL, NOME_EL, REPERTORIO, registro } from "../boss/experimento_golpes";
import { TETO, teto } from "../boss/irmas_golpes";
import { health, log } from "../core/util";
import { ate, cura, palco, vesteFerro, wait } from "./experimento_util";

async function run() {
  await palco("expluta", 3900, async ({ s, c, novo, check }) => {
    const p = await novo("Alvo", 0, -6);
    p.getComponent("minecraft:inventory")!.container!.clearAll();
    vesteFerro(p);
    await wait(10);
    const L = experimentoTeste.comeca(s);
    check("a luta começa", typeof L !== "string", String(L));
    if (typeof L === "string") return;
    // se o boneco morrer, o log diz o que bateu nos dois últimos segundos
    const levou: [number, string][] = [];
    world.afterEvents.entityHurt.subscribe((ev) => void (ev.hurtEntity.id === p.id && levou.push([system.currentTick, `${ev.damageSource.cause} ${ev.damage.toFixed(1)}`])));
    world.afterEvents.entityDie.subscribe((ev) => {
      if (ev.deadEntity.id !== p.id) return;
      const t = system.currentTick;
      log("[simexpluta] MORTE por", ev.damageSource.cause, "| levou:", levou.filter((x) => t - x[0] <= 40).map((x) => `${x[1]} há ${t - x[0]}`).join("; "), "| golpes:", registro.filter((x) => t - x[1] <= 60).map((x) => x[0]).join(","), "| onde:", JSON.stringify(ev.deadEntity.location), "centro:", JSON.stringify(c));
    });
    experimentoTeste.pausa = true;
    await ate(() => !L.entrando && system.currentTick > L.intocavelAte, 300);
    experimentoTeste.pausa = false;
    for (const el of [EL.fogo, EL.gelo, EL.raio, EL.misto]) {
      experimentoTeste.define(L, el);
      L.racha = el === EL.misto ? 2 : 1;
      L.recarga = {};
      L.historia = [];
      L.casca = L.cascaEm = 0;
      registro.length = 0;
      // sorteio por peso, e o gelo é lento: menos de 35 s às vezes mostra pouco
      const fim = system.currentTick + 700;
      while (system.currentTick < fim) {
        cura([p]);
        health(L.e)!.resetToMaxValue();
        L.trocaEm = system.currentTick + 100000;
        L.trocaNaVida = 0;
        if (Math.hypot(p.location.x - L.e.location.x, p.location.z - L.e.location.z) > 9) p.teleport({ x: L.e.location.x, y: c.y, z: L.e.location.z - 4 });
        await wait(20);
      }
      const seq = registro.filter((x) => x[0].startsWith("usa:")).map((x) => x[0].slice(4));
      const visto = registro.filter((x) => x[0].startsWith("usa:") || ["hesita", "aviso:casca", "casca:derrete"].includes(x[0])).map((x) => x[0].replace("usa:", "")).join();
      const usados = new Set(seq);
      check(`${NOME_EL[el]}: varia os golpes, só os do estado`, usados.size >= 3 && seq.every((g) => REPERTORIO[el].includes(g) || g === "cadeia"), visto);
      const repete = seq.filter((g, i) => g === seq[i - 1] || (i >= 3 && g === seq[i - 2] && seq[i - 1] === seq[i - 3])).length;
      // o par repetido só passa quando não há outra escolha há 2 s
      check(`${NOME_EL[el]}: não alterna o mesmo par`, repete <= 1, `${repete} em ${seq.length}: ${visto}`);
      if (el === EL.gelo) {
        check("gelo: os dois de longe e um de perto", usados.has("lascas") && usados.has("espinhos") && (usados.has("pisada") || usados.has("mangueira")), visto);
        const cascas = registro.filter((x) => x[0] === "aviso:casca").length;
        check("gelo: a casca volta", cascas >= 2, `${cascas}: ${visto}`);
      }
    }
    check("partículas com teto", teto.maior <= TETO.chamadas, `${teto.maior}`);
    experimentoTeste.acaba(L);
    check("desfeita, nada sobra", !experimentoTeste.lutas.has(s.key) && !L.e.isValid);
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simexpluta") void run();
});
