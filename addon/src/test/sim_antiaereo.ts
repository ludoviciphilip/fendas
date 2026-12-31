/** Resposta dos chefes a quem voa: aviso, saída, peso sem queda e nada para quem está no chão. scriptevent fendas:simantiaereo */
import { Vector3, system } from "@minecraft/server";
import { AR, Chefe, GOLPES, antiaereo, arTeste, pesa, saidaDe, voadores, voando } from "../boss/antiaereo";
import { capTeste } from "../boss/capitao";
import { cleTeste } from "../boss/cleriga";
import { devTeste } from "../boss/devorador";
import { guaTeste } from "../boss/guardiao";
import { reiTeste } from "../boss/rei_sitiado";
import { getRT } from "../combat/state";
import { getData } from "../core/data";
import { health, living, log } from "../core/util";
import { encerraForma, formaDe } from "../races/formas";
import { spawnMob } from "../realm/mobs";
import { ENEMY_AI, vermeArTeste } from "../world/enemies";
import { palco, wait } from "./sim_poderes_shadar";

const CHEFES: [Chefe, string, { pausa: boolean }][] = [
  ["rei", "rei_sitiado", reiTeste],
  ["capitao", "capitao_bandido", capTeste],
  ["cleriga", "cleriga_corrompida", cleTeste],
  ["guardiao", "guardiao_gelo", guaTeste],
  ["devorador", "devorador_selva", devTeste],
  ["verme", "verme_dunas", vermeArTeste],
];

async function run() {
  const antes = CHEFES.map(([, , t]) => t.pausa);
  CHEFES.forEach(([, , t]) => (t.pausa = true));
  await palco("antiaereo", "mudapele", 4900, async (T) => {
    const { check, p, amigo, dim } = T;
    getData(p).poderesLivres = true;
    // segura o boneco no ar: a queda lenta de verdade o levaria ao chão antes do golpe
    let preso: Vector3 | undefined;
    const segura = system.runInterval(() => {
      if (preso && p.isValid && living(p)) p.teleport(preso, { keepVelocity: false });
    }, 1);
    const voa = async (x: number, z: number) => {
      preso = T.em(x, z, 9);
      p.addEffect("slow_falling", 2000, { amplifier: 0, showParticles: false });
      T.cura();
      await wait(AR.carencia + 12);
    };
    const pousa = async () => {
      preso = undefined;
      arTeste.pesados.delete(p.id);
      p.removeEffect("slow_falling");
      p.teleport(T.em(0, 9), { keepVelocity: false });
      await wait(12);
    };
    const n = (s: string) => arTeste.feitos.filter((x) => x === s).length;
    await T.poe(amigo, -18, -18);

    for (const [chefe, kind, teste] of CHEFES) {
      T.limpa();
      await pousa();
      const e = spawnMob(dim, kind, T.em(0, 0), { tag: "fendas_teste", hpmul: 10 })!;
      await wait(20);
      check(`${chefe}: no chão nada muda`, !voando(p) && !voadores(e).length && antiaereo(e, chefe, { vez: 0 }) === 0);

      if (chefe === "verme") {
        const de = saidaDe(e, GOLPES.verme, T.em(0, 9));
        const d = Math.hypot(de.x - e.location.x, de.z - e.location.z);
        check("verme: a areia sai da boca", Math.abs(d - 1) < 0.01 && Math.abs(de.y - e.location.y - 1.85) < 0.01, `${d.toFixed(2)} à frente, ${(de.y - e.location.y).toFixed(2)} acima`);
        check("verme: o vizinho não muda (mordida)", ENEMY_AI.verme_dunas.moves.length === 1 && ENEMY_AI.verme_dunas.moves[0].dmg === 7 && ENEMY_AI.verme_dunas.moves[0].range === 2.8, JSON.stringify(ENEMY_AI.verme_dunas.moves.map((m) => [m.dmg, m.range])));
      }

      // parado no ar, apanha e desce
      await voa(0, 9);
      check(`${chefe}: reconhece quem voa`, voando(p) && voadores(e).some((x) => x.id === p.id));
      let h = health(p)!.currentValue;
      arTeste.feitos.length = 0;
      const dura = antiaereo(e, chefe, { vez: 0 });
      check(`${chefe}: usa o golpe aéreo`, dura > 0, `${dura}`);
      await wait(AR.aviso - 2);
      check(`${chefe}: o aviso vem antes do golpe`, n("acerto:" + chefe) === 0 && health(p)!.currentValue >= h);
      for (let k = 0; k < 20 && !n("acerto:" + chefe); k++) await wait(1);
      preso = undefined;
      check(`${chefe}: acerta quem não sai da linha`, n("acerto:" + chefe) === 1 && arTeste.pesados.has(p.id), arTeste.feitos.join(","));
      await wait(2);
      h = health(p)!.currentValue;
      const y0 = p.location.y;
      let pior = 0, y = y0;
      p.addEffect("levitation", 40, { amplifier: 3, showParticles: false });
      for (let k = 0; k < 20; k++) {
        await wait(1);
        pior = Math.max(pior, y - p.location.y);
        y = p.location.y;
      }
      check(`${chefe}: desce e não consegue subir`, p.location.y < y0 - 0.8, `${y0.toFixed(1)} -> ${p.location.y.toFixed(1)}`);
      check(`${chefe}: sem despencar`, pior < 0.7, pior.toFixed(2));
      for (let k = 0; k < 200 && !p.isOnGround; k++) await wait(1);
      await wait(8);
      check(`${chefe}: pousa sem dano de queda`, p.isOnGround && health(p)!.currentValue >= h - 0.01 && !arTeste.pesados.has(p.id), `${h.toFixed(1)} -> ${health(p)!.currentValue.toFixed(1)}`);

      // mudar de rumo no ar, depois que a mira trava
      await wait(AR.recarga);
      await voa(0, 9);
      arTeste.feitos.length = 0;
      antiaereo(e, chefe, { vez: 0 });
      await wait(AR.aviso - AR.trava + 2);
      preso = T.em(6, 9, 9);
      await wait(AR.trava + 20);
      check(`${chefe}: sair da linha no ar evita`, n("solta:" + chefe) === 1 && n("acerto:" + chefe) === 0, arTeste.feitos.join(","));

      // esquiva
      await wait(AR.recarga);
      await voa(0, 9);
      arTeste.feitos.length = 0;
      antiaereo(e, chefe, { vez: 0 });
      await wait(AR.aviso);
      getRT(p).dodgeUntil = system.currentTick + 30;
      await wait(20);
      check(`${chefe}: esquivar evita`, n("solta:" + chefe) === 1 && n("acerto:" + chefe) === 0, arTeste.feitos.join(","));
      getRT(p).dodgeUntil = 0;

      // a luta de verdade chega lá sozinha
      await wait(AR.recarga);
      await voa(0, 9);
      arTeste.feitos.length = 0;
      capTeste.feitos.length = 0;
      teste.pausa = false;
      for (let k = 0; k < 60 && !n("usa:" + chefe); k++) {
        await wait(5);
        T.cura();
      }
      teste.pausa = true;
      check(`${chefe}: a luta usa o golpe contra quem voa`, n("usa:" + chefe) > 0, arTeste.feitos.join(","));
      if (chefe === "capitao") check("capitao: o punhal mira em quem voa", capTeste.feitos.includes("usa:punhal"), capTeste.feitos.slice(0, 8).join(","));
      e.remove();
    }

    // as asas de verdade: olhando para cima elas subiriam; o peso não deixa
    T.limpa();
    await pousa();
    await T.olha(T.em(0, 12, 12));
    await T.usa("pele_rapina");
    await wait(30);
    check("asas: sobem", !!formaDe(p) && voando(p), `${(p.location.y - T.C.y).toFixed(1)}`);
    const y0 = p.location.y;
    pesa(p, 60, 0.22);
    await wait(30);
    check("asas: com o peso, descem mesmo querendo subir", p.location.y < y0 - 0.5 || p.isOnGround, `${y0.toFixed(1)} -> ${p.location.y.toFixed(1)}`);
    encerraForma(p, "vontade");
    system.clearRun(segura);
    log("[simantiaereo] fim");
  });
  CHEFES.forEach(([, , t], i) => (t.pausa = antes[i]));
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simantiaereo") void run();
});
