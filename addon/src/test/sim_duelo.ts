/** Duelo de feixes entre dois jogadores. scriptevent fendas:simduelo (SÓ no mundo de teste) */
import { system } from "@minecraft/server";
import type { SimulatedPlayer } from "@minecraft/server-gametest";
import { ABILITIES } from "../classes/abilities";
import { getRT, maxMp } from "../combat/state";
import { getData } from "../core/data";
import { health, log } from "../core/util";
import { encerraSustentada, sustentando } from "../magia/conjuracao";
import { MAX_TICKS, dueloTeste, emDuelo } from "../magia/duelo";
import { palco, wait } from "./sim_poderes_shadar";

async function run() {
  await palco("duelo", "herdeiro", 9100, async (T) => {
    const { check, p, amigo } = T;
    const q = amigo.p;
    const prepara = async (mp: number, mq: number, longe = 9) => {
      for (const x of [p, q]) encerraSustentada(x);
      T.limpa();
      await T.poe(T.eu, 0, 0);
      await T.poe(amigo, 0, longe);
      await wait(10);
      (p as unknown as SimulatedPlayer).lookAtEntity(q);
      (q as unknown as SimulatedPlayer).lookAtEntity(p);
      await wait(10);
      getRT(p).mp = maxMp(getData(p)) * mp;
      getRT(q).mp = maxMp(getData(q)) * mq;
      for (const x of [p, q]) health(x)!.resetToMaxValue();
    };
    const acende = () => (ABILITIES.get("jato_glacial")!.cast(p), ABILITIES.get("mare")!.cast(q));
    const espera = async () => {
      let n = 0;
      while (n < MAX_TICKS + 20 && emDuelo(p.id)) (await wait(1), n++);
      return n;
    };
    for (const [nome, a, b] of [["cheio contra pouca mana", 1, 0.35], ["pouca mana contra cheio", 0.35, 1]] as const) {
      await prepara(a, b);
      const vp = health(p)!.currentValue, vq = health(q)!.currentValue;
      acende();
      await wait(6);
      check(`${nome}: os feixes travam`, emDuelo(p.id) && emDuelo(q.id), `${dueloTeste.duelos.length} duelos, ${sustentando(p)} x ${sustentando(q)}`);
      const n = await espera();
      await wait(1);
      const [v, d] = a > b ? [p, q] : [q, p];
      check(`${nome}: vence quem tem mais mana`, !!sustentando(v) && !sustentando(d) && n >= 20, `${n} ticks`);
      check(`${nome}: amigos não se ferem`, health(p)!.currentValue >= vp && health(q)!.currentValue >= vq);
    }
    await prepara(1, 1);
    acende();
    await wait(6);
    const travou = emDuelo(p.id);
    encerraSustentada(q);
    await wait(4);
    check("largar o feixe desfaz o duelo", travou && !emDuelo(p.id) && !!sustentando(p) && !dueloTeste.duelos.length);
    await prepara(1, 1);
    (q as unknown as SimulatedPlayer).lookAtLocation({ x: q.location.x + 10, y: q.location.y + 1.6, z: q.location.z });
    await wait(10);
    acende();
    await wait(8);
    check("sem se encarar não há duelo", !emDuelo(p.id));
    for (const x of [p, q]) encerraSustentada(x);
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simduelo") void run().catch((e) => log("ERRO [simduelo]", String(e), (e as Error).stack ?? ""));
});
