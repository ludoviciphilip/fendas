/** O Último Ator solto, 40 s por fase: persegue, varia os golpes sem repetir o último, castiga quem fica longe (no máximo um
 *  a cada 13 s) e alcança quem voa. scriptevent fendas:simatorluta (SÓ no mundo de teste) */
import { system, world } from "@minecraft/server";
import { atorTeste } from "../boss/ator";
import { REPERTORIO, TETO_VIVOS, contagem, registro } from "../boss/ator_golpes";
import { health, living, log } from "../core/util";
import { palco } from "./sim_ator";
import { cura, vesteFerro, wait } from "./reitor_util";

async function run() {
  await palco("atorluta", 700, async ({ c, novo, check, comeca, chefes }) => {
    const p = await novo("Alvo", 0, -4);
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
      log("[simatorluta] DIÁRIO: o boneco morreu, golpe", L.golpe ?? "nenhum", ev.damageSource.cause);
    });
    const vivo = () => {
      if (living(p)) cura([p]);
      if (L.e.isValid) health(L.e)!.resetToMaxValue();
    };
    const dist = () => Math.hypot(p.location.x - L.e.location.x, p.location.z - L.e.location.z);
    /** para de começar golpes e espera o que está em cena acabar */
    const sossega = async () => {
      atorTeste.pausa = true;
      for (let t = 0; t < 300 && (L.golpe || system.currentTick < L.ocupadaAte); t++) (vivo(), await wait(1));
    };
    try {
      for (const fase of [1, 2, 3]) {
        if (fase > 1) atorTeste.muda(L, fase);
        await wait(80);
        // ---- persegue ----
        await sossega();
        L.e.teleport({ x: c.x, y: c.y, z: c.z + 9 });
        p.teleport({ x: c.x, y: c.y, z: c.z - 7 });
        atorTeste.pausa = false;
        L.livreEm = system.currentTick + 100000;
        const d0 = dist();
        for (let t = 0; t < 40; t++) (vivo(), await wait(1));
        check(`fase ${fase}: anda até a pessoa`, d0 - dist() >= [0, 3.5, 2.2, 5][fase], `${d0.toFixed(1)} -> ${dist().toFixed(1)}`);
        // ---- luta livre, 40 s ----
        L.livreEm = 0;
        L.recarga = {};
        L.historia = [];
        registro.length = 0;
        const fim = system.currentTick + 800;
        while (system.currentTick < fim) {
          vivo();
          // quem luta: fica ao alcance, e de vez em quando se afasta
          if (dist() > 9) p.teleport({ x: L.e.location.x, y: c.y, z: Math.max(c.z - 11, L.e.location.z - 4) });
          for (let k = 0; k < 4; k++) (await wait(2), living(p) && cura([p]));
        }
        const seq = registro.filter((x) => x[0].startsWith("usa:")).map((x) => x[0].slice(4));
        const usados = new Set(seq);
        check(`fase ${fase}: varia os golpes, só os da fase`, usados.size >= 3 && seq.every((g) => REPERTORIO[fase].includes(g) || g === "resposta"), seq.join());
        const repete = seq.filter((g, i) => g === seq[i - 1]).length;
        check(`fase ${fase}: quase nunca repete o último`, repete <= 2, `${repete} em ${seq.length}`);
        const pocas = registro.filter((x) => x[0] === "poca").map((x) => x[1]);
        check(`fase ${fase}: nunca duas poças juntas`, pocas.every((t, i) => !i || t - pocas[i - 1] >= 100), `${pocas.length}`);
        // ---- quem fica longe é castigado ----
        await sossega();
        await wait(100);
        registro.length = 0;
        L.castigoEm = 0;
        L.distancias = [];
        L.recarga = {};
        L.historia = [];
        atorTeste.pausa = false;
        let levou = 0;
        const conta = world.afterEvents.entityHurt.subscribe((ev) => void (ev.hurtEntity.id === p.id && levou++));
        for (let t = 0; t < 500; t++) {
          vivo();
          const lado = L.e.location.z > c.z ? -1 : 1;
          // no meio do avanço não se foge: senão o teste tira o alvo de baixo do golpe
          if (dist() < 9 && !L.golpe) p.teleport({ x: c.x, y: c.y, z: c.z + lado * 12 });
          await wait(1);
        }
        world.afterEvents.entityHurt.unsubscribe(conta);
        const castigos = registro.filter((x) => x[0].startsWith("castigo:")).map((x) => x[1]);
        check(`fase ${fase}: castiga quem fica longe`, castigos.length >= 1 && levou >= 1, `${castigos.length} castigos, ${levou} acertos em 25 s`);
        check(`fase ${fase}: no máximo um castigo a cada 13 s`, castigos.every((t, i) => !i || t - castigos[i - 1] >= 260), castigos.join());
        // ---- quem voa ----
        await sossega();
        atorTeste.pausa = false;
        registro.length = 0;
        L.historia = [];
        L.livreEm = 0;
        levou = 0;
        const conta2 = world.afterEvents.entityHurt.subscribe((ev) => void (ev.hurtEntity.id === p.id && levou++));
        for (let t = 0; t < 200; t++) {
          vivo();
          p.teleport({ x: c.x + 3, y: c.y + 6, z: c.z - 3 });
          await wait(1);
        }
        world.afterEvents.entityHurt.unsubscribe(conta2);
        p.teleport({ x: c.x, y: c.y, z: c.z - 4 });
        check(`fase ${fase}: alcança quem voa`, registro.some((x) => x[0] === "usa:arremesso") && levou >= 1, `${levou} acertos em 10 s`);
      }
      check("o boneco segue de pé", mortes === 0, `${mortes} mortes`);
      check("desenhos vivos com teto, nenhum cortado", contagem.maior <= TETO_VIVOS.aviso && !contagem.cortados, `pico ${contagem.maior}, cortados ${contagem.cortados}`);
      check("um ator só", chefes().length === 1, `${chefes().length}`);
      atorTeste.acaba(L);
      check("desfeita, nada sobra", !atorTeste.lutas.size && !L.e.isValid);
    } finally {
      world.afterEvents.entityDie.unsubscribe(morre);
    }
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simatorluta") void run();
});
